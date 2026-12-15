"""CRM operativo caldaie – backend FastAPI + MongoDB.

Tutte le rotte hanno il prefisso /api (convenzione Emergent).
Il frontend (frontend/public) parla con questo backend tramite frontend/public/shim.js,
che espone la stessa interfaccia "documenti" usata dal prototipo.

Modello di archiviazione: una collezione Mongo `docs` con un documento per ogni record:
    {col: "pratiche", id: "abc", data: {...}, seq: 123, deleted: false}
`seq` cresce a ogni scrittura e alimenta il feed delle modifiche (/api/db/changes).
I permessi per ruolo sono applicati QUI, in lettura e in scrittura.
"""
import asyncio
import os
import secrets
import time
import re
import uuid
from pathlib import Path
from typing import Any, Optional

import bcrypt
import jwt
from fastapi import APIRouter, Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT = Path(__file__).parent
try:
    from dotenv import load_dotenv  # opzionale

    load_dotenv(ROOT / ".env")
except Exception:
    pass

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "caldaie")
JWT_SECRET = os.environ.get("JWT_SECRET") or "cambia-questa-chiave-in-produzione"
UPLOAD_DIR = Path(os.environ.get("UPLOAD_DIR", str(ROOT / "uploads")))
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "1") == "1"
TOKEN_DAYS = 30
MAX_UPLOAD = 32 * 1024 * 1024
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

if os.environ.get("USE_MOCK_DB") == "1":
    from mongomock_motor import AsyncMongoMockClient as _Client
else:
    from motor.motor_asyncio import AsyncIOMotorClient as _Client

client = _Client(MONGO_URL)
db = client[DB_NAME]

app = FastAPI(title="CRM operativo caldaie")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o for o in os.environ.get("CORS_ORIGINS", "").split(",") if o] or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
api = APIRouter(prefix="/api")

# ---------------------------------------------------------------- ruoli
MONEY = {"admin", "ufficio"}
STAFF = {"admin", "ufficio", "supervisor"}
# campi nascosti a chi non vede compensi (e ripristinati in scrittura)
HIDE = {
    "pratiche": ["eco"],
    "tecnici": ["costoOra"],
    "config": ["listino", "costoOra", "kmCosto"],
    "sopralluoghi": ["compenso", "iva", "stato_inc", "data_inc", "fatt"],
    "catalogo": ["costo", "prezzo"],
}
MONEY_ONLY = {"preventivi", "fatture"}  # collezioni visibili solo a chi vede i compensi
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
CONFIG_OPEN_KEYS = {"ddtNext", "confNext", "tr_nome", "tr_piva", "tr_albo", "tr_targa"}


# ---------------------------------------------------------------- utilità
async def next_seq() -> int:
    r = await db.counters.find_one_and_update(
        {"_id": "seq"}, {"$inc": {"v": 1}}, upsert=True, return_document=True
    )
    if r is None:  # alcuni driver restituiscono il documento precedente
        r = await db.counters.find_one({"_id": "seq"})
    return int(r["v"])


def split_path(path: str):
    parts = [p for p in path.strip("/").split("/") if p]
    if len(parts) < 2 or len(parts) % 2:
        raise HTTPException(400, "Percorso documento non valido")
    return "/".join(parts[:-1]), parts[-1]


# ---------------------------------------------------------------- cifratura dei dati personali
# I campi sensibili sono salvati cifrati (Fernet, AES-128 + HMAC) e decifrati solo
# per chi ha diritto a leggerli. Chiave: ENC_KEY (Fernet.generate_key()); in mancanza
# viene derivata da JWT_SECRET (sconsigliato in produzione: cambiando JWT_SECRET i dati
# non sarebbero più leggibili).
import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

_ek = os.environ.get("ENC_KEY") or base64.urlsafe_b64encode(hashlib.sha256(("enc:" + JWT_SECRET).encode()).digest()).decode()
FERNET = Fernet(_ek.encode())
ENC_PREFIX = "enc1:"
SENSITIVE = {"clienti": ("cf", "tel", "email"), "pratiche": ("cf", "tel")}


def enc(col: str, d: Optional[dict]) -> Optional[dict]:
    if not d or col not in SENSITIVE:
        return d
    d = dict(d)
    for k in SENSITIVE[col]:
        v = d.get(k)
        if isinstance(v, str) and v and not v.startswith(ENC_PREFIX):
            d[k] = ENC_PREFIX + FERNET.encrypt(v.encode()).decode()
    return d


def dec(col: str, d: Optional[dict]) -> Optional[dict]:
    if not d or col not in SENSITIVE:
        return d
    d = dict(d)
    for k in SENSITIVE[col]:
        v = d.get(k)
        if isinstance(v, str) and v.startswith(ENC_PREFIX):
            try:
                d[k] = FERNET.decrypt(v[len(ENC_PREFIX):].encode()).decode()
            except InvalidToken:
                d[k] = ""
    return d


async def next_codice() -> str:
    r = await db.counters.find_one_and_update({"_id": "codcli"}, {"$inc": {"v": 1}}, upsert=True, return_document=True)
    if r is None:
        r = await db.counters.find_one({"_id": "codcli"})
    return "CL-%05d" % int(r["v"])


async def get_doc(col: str, did: str) -> Optional[dict]:
    r = await db.docs.find_one({"col": col, "id": did, "deleted": {"$ne": True}})
    return dec(col, r["data"]) if r else None


async def list_docs(col: str, **where) -> list:
    q = {"col": col, "deleted": {"$ne": True}}
    for k, v in where.items():
        q["data." + k] = v
    return [dec(col, r["data"]) async for r in db.docs.find(q)]


async def write_doc(col: str, did: str, data: Optional[dict]):
    seq = await next_seq()
    if data is None:
        await db.docs.update_one(
            {"col": col, "id": did}, {"$set": {"deleted": True, "seq": seq, "data": {}}}, upsert=True
        )
    else:
        await db.docs.update_one(
            {"col": col, "id": did},
            {"$set": {"data": enc(col, data), "seq": seq, "deleted": False, "ts": time.time()}},
            upsert=True,
        )
    return seq


def hash_pw(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()


def check_pw(pw: str, h: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode(), h.encode())
    except Exception:
        return False


def make_token(uid: str) -> str:
    return jwt.encode({"sub": uid, "exp": int(time.time()) + TOKEN_DAYS * 86400}, JWT_SECRET, algorithm="HS256")


def set_cookie(resp: Response, uid: str):
    resp.set_cookie(
        "tk", make_token(uid), httponly=True, samesite="lax", secure=COOKIE_SECURE, max_age=TOKEN_DAYS * 86400
    )


# ---------------------------------------------------------------- contesto utente
class Ctx:
    def __init__(self, uid: str, user: dict):
        self.uid = uid
        self.user = user
        self.ruolo = "admin" if user.get("owner") else user.get("ruolo", "")
        self.tec = user.get("tecnico") or "__none"
        self.az = user.get("azienda") or "__none"
        self._cache: dict = {}

    @property
    def money(self):
        return self.ruolo in MONEY

    @property
    def staff(self):
        return self.ruolo in STAFF

    async def mine(self) -> dict:
        """Insiemi di id visibili a tecnico ed esterno (calcolati una volta per richiesta)."""
        if self._cache:
            return self._cache
        c: dict = {"prat": set(), "cli": set(), "sop": set()}
        if self.ruolo == "tecnico":
            for p in await list_docs("pratiche", tecnico=self.tec):
                c["prat"].add(p.get("id"))
                c["cli"].add(p.get("clienteId"))
            for s in await list_docs("sopralluoghi", tecnico=self.tec):
                c["sop"].add(s.get("id"))
                c["cli"].add(s.get("clienteId"))
            for m in await list_docs("chat"):
                if self.tec in (m.get("tec") or []):
                    c["cli"].add(m.get("cid"))
        elif self.ruolo == "esterno":
            c["cli"] = {x.get("id") for x in await list_docs("clienti", azienda=self.az)}
            for p in await list_docs("pratiche"):
                if p.get("clienteId") in c["cli"]:
                    c["prat"].add(p.get("id"))
            c["sop"] = {x.get("id") for x in await list_docs("sopralluoghi", azienda=self.az)}
        self._cache = c
        return c


async def current(request: Request) -> Ctx:
    tok = request.cookies.get("tk")
    auth = request.headers.get("authorization", "")
    if not tok and auth.lower().startswith("bearer "):
        tok = auth[7:]
    if not tok:
        raise HTTPException(401, "Accesso richiesto")
    try:
        uid = jwt.decode(tok, JWT_SECRET, algorithms=["HS256"])["sub"]
    except Exception:
        raise HTTPException(401, "Sessione scaduta")
    user = await get_doc("utenti", uid)
    if not user or user.get("attivo") is False:
        raise HTTPException(401, "Utente non attivo")
    return Ctx(uid, user)


# ---------------------------------------------------------------- permessi
async def can_read(ctx: Ctx, col: str, d: dict) -> Optional[dict]:
    r = ctx.ruolo
    if col.startswith("data/users/"):
        return d if col == f"data/users/{ctx.uid}" else None
    if col in MONEY_ONLY and not ctx.money:
        return None
    if r == "esterno" and col == "catalogo":
        return None
    if r == "esterno":
        m = await ctx.mine()
        ok = (
            (col == "utenti" and d.get("id") == ctx.uid)
            or col in ("tecnici", "config")
            or (col == "clienti" and d.get("azienda") == ctx.az)
            or (col == "sopralluoghi" and d.get("azienda") == ctx.az)
            or (col == "pratiche" and d.get("id") in m["prat"])
            or (col == "foto" and (d.get("pid") in m["sop"] or d.get("pid") in m["prat"]))
        )
        if not ok:
            return None
        if col == "tecnici":
            d = {k: d.get(k) for k in ("id", "nome", "colore", "squadra")}
        if col == "pratiche":
            d = {k: v for k, v in d.items() if k not in ("eco", "firma")}
        if col == "config":
            d = {k: d.get(k) for k in ("rs", "ind", "piva", "tel")}
        return d
    if r == "tecnico":
        m = await ctx.mine()
        if col == "pratiche" and d.get("id") not in m["prat"]:
            return None
        if col in ("chat",) and d.get("cid") not in m["cli"]:
            return None
        if col == "msg" and d.get("cid") not in m["cli"]:
            return None
        if col == "conferimenti":
            return None
        if col == "foto":
            pid = d.get("pid")
            if pid not in m["prat"] and await get_doc("pratiche", pid):
                return None
    if not ctx.money and col in HIDE:
        d = {k: v for k, v in d.items() if k not in HIDE[col]}
    return d


async def check_write(ctx: Ctx, col: str, did: str, new: Optional[dict], old: Optional[dict]) -> Optional[dict]:
    """Restituisce il documento da salvare (eventualmente corretto) oppure solleva 403."""
    r = ctx.ruolo
    no = HTTPException(403, "Operazione non permessa per il tuo ruolo")
    if col.startswith("data/users/"):
        if col != f"data/users/{ctx.uid}":
            raise no
        return new
    if col == "utenti":
        if r != "admin":
            raise no
        return new
    if col == "conferimenti":
        if not ctx.staff or (new is None and r != "admin"):
            raise no
        return new
    if col in ("tecnici", "assenze") and not ctx.staff:
        raise no
    if col in MONEY_ONLY and not ctx.money:
        raise no
    if col == "catalogo":
        if ctx.staff:
            pass
        elif r == "tecnico" and old and new is not None:  # il tecnico scarica solo la giacenza
            base = dict(old)
            base["giacenza"] = new.get("giacenza", old.get("giacenza"))
            return base
        else:
            raise no
    if col == "config":
        if r == "admin":
            return new
        if new is None or r == "esterno":
            raise no
        base = dict(old or {})
        for k in CONFIG_OPEN_KEYS:
            if k in new:
                base[k] = new[k]
        return base
    if r == "esterno":
        m = await ctx.mine()
        if col == "clienti":
            if old and old.get("azienda") != ctx.az:
                raise no
            if new is not None:
                new["azienda"], new["daEsterno"] = ctx.az, True
        elif col == "sopralluoghi":
            if old and old.get("azienda") != ctx.az:
                raise no
            if new is not None:
                if new.get("clienteId") not in m["cli"]:
                    raise no
                new["azienda"], new["esecutore"] = ctx.az, "esterno"
        elif col == "pratiche":
            if new is None or new.get("clienteId") not in m["cli"]:
                raise no
            if old and old.get("clienteId") not in m["cli"]:
                raise no
            if not old:
                new["tecnico"] = ""
            else:  # l'esterno può solo spostare data/ora/durata dell'incarico
                merged = dict(old)
                for k in ("data", "ora", "durata"):
                    if k in new:
                        merged[k] = new[k]
                new = merged
        elif col == "foto":
            pid = (new or old or {}).get("pid")
            if pid not in m["sop"] and (await get_doc("sopralluoghi", pid) or await get_doc("pratiche", pid)):
                raise no
        elif col in ("chat", "msg"):
            if new is None or (col == "msg" and new.get("tipo") != "sys"):
                raise no
            if (new.get("cid")) not in m["cli"]:
                raise no
        else:
            raise no
    elif r == "tecnico":
        m = await ctx.mine()
        if col == "pratiche":
            if new is None or not old or did not in m["prat"]:
                raise no
            new["tecnico"] = old.get("tecnico")  # il tecnico non riassegna
        if col in ("chat", "msg"):
            cid = (new or old or {}).get("cid")
            if cid not in m["cli"]:
                raise no
            if new is None or (col == "msg" and old and old.get("a") != ctx.uid):
                raise no
        if col == "conferimenti":
            raise no
    # ripristina i campi nascosti a chi non vede i compensi
    if new is not None and old and col in HIDE and not ctx.money and r != "esterno":
        for k in HIDE[col]:
            if k in old:
                new[k] = old[k]
    if new is not None and old and col == "pratiche" and r == "esterno":
        for k in ("eco", "firma"):
            if k in old:
                new[k] = old[k]
    return new


# ---------------------------------------------------------------- auth
class SetupIn(BaseModel):
    nome: str
    email: str
    password: str


class LoginIn(BaseModel):
    email: str
    password: str


class AcceptIn(BaseModel):
    token: str
    password: str


def user_out(uid: str, u: dict) -> dict:
    return {"id": uid, **{k: u.get(k) for k in ("nome", "email", "ruolo", "tecnico", "azienda", "owner", "attivo")}}


@api.get("/auth/state")
async def auth_state():
    n = await db.docs.count_documents({"col": "utenti", "deleted": {"$ne": True}})
    return {"setup_needed": n == 0}


@api.post("/auth/setup")
async def auth_setup(body: SetupIn, response: Response):
    if await db.docs.count_documents({"col": "utenti", "deleted": {"$ne": True}}):
        raise HTTPException(400, "Il gestionale è già configurato")
    if len(body.password) < 8:
        raise HTTPException(400, "La password deve avere almeno 8 caratteri")
    uid = "u_" + uuid.uuid4().hex[:10]
    u = {"id": uid, "nome": body.nome.strip(), "email": body.email.strip().lower(), "ruolo": "admin", "owner": True,
         "attivo": True, "created": int(time.time() * 1000)}
    await write_doc("utenti", uid, u)
    await db.auth.update_one({"_id": uid}, {"$set": {"email": u["email"], "hash": hash_pw(body.password)}}, upsert=True)
    set_cookie(response, uid)
    return user_out(uid, u)


@api.post("/auth/login")
async def auth_login(body: LoginIn, response: Response):
    a = await db.auth.find_one({"email": body.email.strip().lower()})
    if not a or not a.get("hash") or not check_pw(body.password, a["hash"]):
        raise HTTPException(401, "Email o password non corretti")
    u = await get_doc("utenti", a["_id"])
    if not u or u.get("attivo") is False:
        raise HTTPException(401, "Utente non attivo: contatta l'amministratore")
    set_cookie(response, a["_id"])
    return user_out(a["_id"], u)


@api.post("/auth/logout")
async def auth_logout(response: Response):
    response.delete_cookie("tk")
    return {"ok": True}


@api.get("/auth/me")
async def auth_me(ctx: Ctx = Depends(current)):
    return user_out(ctx.uid, ctx.user)


@api.post("/auth/invite/{uid}")
async def auth_invite(uid: str, ctx: Ctx = Depends(current)):
    if ctx.ruolo != "admin":
        raise HTTPException(403, "Solo l'amministratore")
    u = await get_doc("utenti", uid)
    if not u:
        raise HTTPException(404, "Utente non trovato")
    tok = secrets.token_urlsafe(24)
    await db.auth.update_one(
        {"_id": uid}, {"$set": {"email": (u.get("email") or "").lower(), "invite": tok, "invite_ts": time.time()}},
        upsert=True,
    )
    return {"path": f"/?invito={tok}"}


@api.get("/auth/invite-info/{token}")
async def invite_info(token: str):
    a = await db.auth.find_one({"invite": token})
    if not a or time.time() - a.get("invite_ts", 0) > 14 * 86400:
        raise HTTPException(404, "Invito non valido o scaduto")
    u = await get_doc("utenti", a["_id"]) or {}
    return {"nome": u.get("nome"), "email": u.get("email")}


@api.post("/auth/accept")
async def invite_accept(body: AcceptIn, response: Response):
    a = await db.auth.find_one({"invite": body.token})
    if not a or time.time() - a.get("invite_ts", 0) > 14 * 86400:
        raise HTTPException(404, "Invito non valido o scaduto")
    if len(body.password) < 8:
        raise HTTPException(400, "La password deve avere almeno 8 caratteri")
    await db.auth.update_one({"_id": a["_id"]}, {"$set": {"hash": hash_pw(body.password)}, "$unset": {"invite": ""}})
    u = await get_doc("utenti", a["_id"]) or {}
    set_cookie(response, a["_id"])
    return user_out(a["_id"], u)


# ---------------------------------------------------------------- documenti
class DocIn(BaseModel):
    data: dict[str, Any]


@api.get("/db/doc/{path:path}")
async def doc_get(path: str, ctx: Ctx = Depends(current)):
    col, did = split_path(path)
    d = await get_doc(col, did)
    d = await can_read(ctx, col, d) if d is not None else None
    return {"exists": d is not None, "data": d}


@api.put("/db/doc/{path:path}")
async def doc_put(path: str, body: DocIn, ctx: Ctx = Depends(current)):
    col, did = split_path(path)
    old = await get_doc(col, did)
    new = await check_write(ctx, col, did, dict(body.data), old)
    if col == "clienti" and new is not None:
        # codice cliente assegnato dal server, progressivo e non modificabile
        new["codice"] = (old or {}).get("codice") or await next_codice()
    seq = await write_doc(col, did, new)
    if col == "utenti":
        await db.auth.update_one({"_id": did}, {"$set": {"email": (new.get("email") or "").lower()}}, upsert=True)
    return {"ok": True, "seq": seq}


@api.delete("/db/doc/{path:path}")
async def doc_delete(path: str, ctx: Ctx = Depends(current)):
    col, did = split_path(path)
    old = await get_doc(col, did)
    if old is None:
        return {"ok": True}
    await check_write(ctx, col, did, None, old)
    seq = await write_doc(col, did, None)
    if col == "utenti":
        await db.auth.delete_one({"_id": did})
    return {"ok": True, "seq": seq}


@api.get("/db/list/{col:path}")
async def doc_list(col: str, request: Request, ctx: Ctx = Depends(current)):
    q = {"col": col, "deleted": {"$ne": True}}
    for k, v in request.query_params.items():
        if k.startswith("w_"):
            q["data." + k[2:]] = v
    out = []
    async for r in db.docs.find(q):
        d2 = await can_read(ctx, col, dec(col, r["data"]))
        if d2 is not None:
            out.append({"id": r["id"], "data": d2})
    seq = (await db.counters.find_one({"_id": "seq"}) or {}).get("v", 0)
    return {"docs": out, "seq": seq}


@api.get("/db/changes")
async def doc_changes(since: int, cols: str, ctx: Ctx = Depends(current)):
    wanted = [c for c in cols.split(",") if c]
    out, top = [], since
    async for r in db.docs.find({"seq": {"$gt": since}, "col": {"$in": wanted}}).sort("seq", 1).limit(2000):
        top = max(top, r["seq"])
        if r.get("deleted"):
            out.append({"col": r["col"], "id": r["id"], "deleted": True})
            continue
        d = await can_read(ctx, r["col"], dec(r["col"], r["data"]))
        out.append({"col": r["col"], "id": r["id"], "deleted": d is None, "data": d})
    if top == since:
        top = (await db.counters.find_one({"_id": "seq"}) or {}).get("v", since)
    return {"changes": out, "seq": top}


# ---------------------------------------------------------------- file
@api.post("/assets")
async def asset_upload(file: UploadFile = File(...), ctx: Ctx = Depends(current)):
    data = await file.read()
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "File troppo grande (massimo 32 MB)")
    aid = uuid.uuid4().hex
    (UPLOAD_DIR / aid).write_bytes(data)
    ctype = file.content_type or "application/octet-stream"
    await db.files.insert_one({"_id": aid, "ctype": ctype, "size": len(data), "owner": ctx.uid, "name": file.filename,
                               "ts": time.time()})
    return {"id": aid, "url": f"/api/blob/{aid}", "sizeBytes": len(data), "contentType": ctype}


@api.get("/blob/{aid}")
async def asset_get(aid: str, ctx: Ctx = Depends(current)):
    f = await db.files.find_one({"_id": aid})
    p = UPLOAD_DIR / aid
    if not f or not p.exists() or "/" in aid:
        raise HTTPException(404, "File non trovato")
    return FileResponse(p, media_type=f.get("ctype"), filename=f.get("name"))


# ---------------------------------------------------------------- email
SMTP = {k: os.environ.get("SMTP_" + k.upper(), "") for k in ("host", "port", "user", "password", "from")}


def mail_on() -> bool:
    return bool(SMTP["host"] and (SMTP["from"] or SMTP["user"]))


@api.get("/mail/state")
async def mail_state(ctx: Ctx = Depends(current)):
    return {"on": mail_on()}


@api.post("/mail")
async def mail_send(to: str = Form(...), subject: str = Form(...), body: str = Form(""),
                    file: Optional[UploadFile] = File(None), ctx: Ctx = Depends(current)):
    """Invia un documento (Di.Co, DDT, rapporti, preventivi) al cliente o al committente."""
    if ctx.ruolo not in ("admin", "ufficio", "supervisor", "tecnico"):
        raise HTTPException(403, "Non puoi inviare email")
    if not mail_on():
        raise HTTPException(501, "Invio email non configurato sul server (variabili SMTP_*)")
    to = to.strip()
    if not EMAIL_RE.match(to) or "\n" in to or "\r" in to:
        raise HTTPException(400, "Indirizzo email non valido")
    import smtplib
    import ssl
    from email.message import EmailMessage
    from email.utils import formataddr
    from starlette.concurrency import run_in_threadpool

    msg = EmailMessage()
    msg["From"] = SMTP["from"] or SMTP["user"]
    msg["To"] = to
    msg["Subject"] = subject.replace("\n", " ")[:200]
    reply = ctx.user.get("email")
    if reply:
        msg["Reply-To"] = formataddr((ctx.user.get("nome", ""), reply))
    msg.set_content(body)
    if file is not None:
        data = await file.read()
        if len(data) > 20 * 1024 * 1024:
            raise HTTPException(413, "Allegato troppo grande")
        msg.add_attachment(data, maintype="application", subtype="pdf", filename=file.filename or "documento.pdf")

    def _send():
        port = int(SMTP["port"] or 587)
        if port == 465:
            s = smtplib.SMTP_SSL(SMTP["host"], port, context=ssl.create_default_context(), timeout=20)
        else:
            s = smtplib.SMTP(SMTP["host"], port, timeout=20)
            if os.environ.get("SMTP_TLS", "1") == "1":
                s.starttls(context=ssl.create_default_context())
        with s:
            if SMTP["user"]:
                s.login(SMTP["user"], SMTP["password"])
            s.send_message(msg)

    try:
        await run_in_threadpool(_send)
    except Exception:
        raise HTTPException(502, "Il server di posta ha rifiutato l'invio: controlla le impostazioni SMTP")
    return {"ok": True}


# ---------------------------------------------------------------- posizioni (giro del giorno)
GEO_URL = os.environ.get("GEOCODER_URL", "https://nominatim.openstreetmap.org/search")
GEO_UA = os.environ.get("GEOCODER_UA", "crm-caldaie/1.0 (" + (os.environ.get("SMTP_FROM") or "admin@example.com") + ")")


@api.get("/geocode")
async def geocode(q: str, ctx: Ctx = Depends(current)):
    """Indirizzo -> coordinate (OpenStreetMap Nominatim, max 1 richiesta/secondo, risultati in cache)."""
    if ctx.ruolo not in ("admin", "ufficio", "supervisor"):
        raise HTTPException(403, "Non consentito")
    q = q.strip()[:200]
    if not q:
        raise HTTPException(400, "Indirizzo vuoto")
    key = q.lower()
    hit = await db.geocache.find_one({"_id": key})
    if hit:
        return {"pos": hit.get("pos")}
    import json as _json
    import urllib.parse
    import urllib.request
    from starlette.concurrency import run_in_threadpool

    def _get():
        url = GEO_URL + "?" + urllib.parse.urlencode({"q": q, "format": "json", "limit": 1, "countrycodes": "it"})
        req = urllib.request.Request(url, headers={"User-Agent": GEO_UA, "Accept-Language": "it"})
        with urllib.request.urlopen(req, timeout=10) as r:
            return _json.loads(r.read().decode())

    try:
        res = await run_in_threadpool(_get)
        await asyncio.sleep(1)  # rispetto del limite di Nominatim
    except Exception:
        raise HTTPException(502, "Servizio di geolocalizzazione non raggiungibile")
    pos = {"lat": round(float(res[0]["lat"]), 6), "lon": round(float(res[0]["lon"]), 6)} if res else None
    await db.geocache.update_one({"_id": key}, {"$set": {"pos": pos, "ts": time.time()}}, upsert=True)
    return {"pos": pos}


@api.get("/health")
async def health():
    return {"ok": True}


app.include_router(api)


@app.on_event("startup")
async def _indexes():
    try:
        await db.docs.create_index([("col", 1), ("id", 1)], unique=True)
        await db.docs.create_index([("seq", 1)])
        await db.auth.create_index("email")
    except Exception:
        pass
    # migrazione: codice ai clienti che non l'hanno e cifratura dei dati in chiaro
    for col in ("clienti", "pratiche"):
        async for r in db.docs.find({"col": col, "deleted": {"$ne": True}}).sort("data.created", 1):
            d = dec(col, r["data"])
            if col == "clienti" and not d.get("codice"):
                d["codice"] = await next_codice()
            elif enc(col, r["data"]) == r["data"]:
                continue
            await write_doc(col, r["id"], d)


# In locale (o in un unico container) il backend può servire anche il frontend statico.
if os.environ.get("SERVE_FRONTEND", "0") == "1":
    app.mount("/", StaticFiles(directory=str(ROOT.parent / "frontend" / "public"), html=True), name="frontend")
