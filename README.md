# CRM operativo caldaie

Gestionale operativo per un'impresa che **installa caldaie per conto di committenti** (anche in subappalto da aziende esterne): pratiche, agenda dei tecnici, flusso guidato con foto, Di.Co, DDT di ritiro e magazzino RAEE, chat per cliente, commesse e analytics.

L'applicazione è **già funzionante**: backend con login, ruoli e permessi applicati ai dati, frontend completo. Struttura compatibile con Emergent (FastAPI + MongoDB, rotte sotto `/api`).

## Guida per gli utenti

Vedi `docs/GUIDA_UTENTE.md` (la stessa guida è dentro il programma, sezione **Guida**).

## Struttura

| Percorso | Contenuto |
|---|---|
| `backend/server.py` | API FastAPI + MongoDB: accesso (primo avvio, login, inviti), documenti con **permessi per ruolo lato server**, feed modifiche, upload file |
| `backend/tests/test_permessi.py` | Verifica automatica dei permessi per ruolo (database finto in memoria) |
| `frontend/public/index.html` | Il gestionale (interfaccia completa) |
| `frontend/public/shim.js` | Collega il gestionale al backend `/api` e mostra le schermate di accesso |
| `prototipo/index.html` | Stessa interfaccia, versione che gira dentro Claude (artifact) o in modalità prova |
| `tools/sync_frontend.py` | Rigenera `frontend/public/index.html` da `prototipo/index.html` |
| `docs/` | Specifiche, modello dati, istruzioni per Emergent |

## Avvio in locale

Serve MongoDB (o `USE_MOCK_DB=1` per provare senza, i dati restano in memoria).

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env          # imposta MONGO_URL, DB_NAME, JWT_SECRET
SERVE_FRONTEND=1 COOKIE_SECURE=0 uvicorn server:app --port 8001
# apri http://localhost:8001  → "Primo avvio": crea l'amministratore
```

Con `SERVE_FRONTEND=1` il backend serve anche il frontend: un solo processo, un solo indirizzo.
In alternativa il frontend gira da solo (`cd frontend && yarn && yarn start`, porta 3000) e le chiamate `/api` vanno instradate al backend sulla porta 8001 (come fa Emergent).

## Variabili d'ambiente (backend)

| Variabile | Default | Note |
|---|---|---|
| `MONGO_URL` | `mongodb://localhost:27017` | |
| `DB_NAME` | `caldaie` | |
| `JWT_SECRET` | — | **obbligatoria in produzione**, stringa lunga e casuale |
| `ENC_KEY` | derivata da JWT_SECRET | chiave Fernet per cifrare CF, telefono ed email dei clienti. **Generala una volta e non cambiarla** (vedi `.env.example`) |
| `COOKIE_SECURE` | `1` | `0` solo in locale senza https |
| `UPLOAD_DIR` | `backend/uploads` | cartella dei file caricati (foto, PDF, audio) |
| `SERVE_FRONTEND` | `0` | `1` per servire anche `frontend/public` |
| `CORS_ORIGINS` | tutti | elenco separato da virgole |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | — | facoltative: invio email dei documenti con allegato (porta 465 = SSL, altrimenti STARTTLS; `SMTP_TLS=0` per disattivarlo) |

## Accesso e utenti

1. Al primo avvio si crea l'**amministratore** (proprietario).
2. In **Utenti** l'amministratore crea le persone (nome, email, ruolo) e riceve un **link di invito** personale (valido 14 giorni) da mandare su WhatsApp o email.
3. La persona apre il link, sceglie la password ed entra. Ruoli: Amministratore, Amministrazione, Supervisor, Tecnico/installatore, Azienda esterna.
4. "Esci" in fondo al menu.

I permessi sono applicati **dal server**: il tecnico riceve solo i propri interventi e le chat dei propri clienti; tecnici e supervisor non ricevono compensi, margini e listino; l'azienda esterna riceve solo i propri clienti, sopralluoghi e interventi.

## Aggiornare l'interfaccia

L'interfaccia si modifica in `prototipo/index.html` (è anche quella pubblicata su Claude), poi:

```bash
python tools/sync_frontend.py
```
