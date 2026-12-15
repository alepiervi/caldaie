/*
 * shim.js – collega il gestionale (index.html) al backend FastAPI.
 *
 * Il gestionale è nato come artifact su Claude e chiede i servizi con
 *   const db = await window.claude.use('db' | 'assets' | 'user' | 'downloads' | 'dictation')
 * Questo file fornisce gli stessi servizi parlando con /api, così la stessa pagina gira
 * sia su Claude sia come applicazione indipendente (Emergent / server proprio).
 * Mostra anche le schermate di accesso: primo avvio, login, invito.
 */
(function () {
  if (window.claude) return; // dentro Claude i servizi esistono già

  const API = (window.API_BASE || '') + '/api';
  window.APP_MODE = true;
  window.BLOB_PREFIX = API + '/blob/';

  /* ------------------------------------------------ memoria locale (IndexedDB) per lavorare senza rete */
  const idb = (() => {
    let p = null;
    const open = () => p || (p = new Promise((res, rej) => { const r = indexedDB.open('caldaie', 1); r.onupgradeneeded = () => r.result.createObjectStore('kv'); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); }));
    const tx = (mode, fn) => open().then(d => new Promise((res, rej) => { const t = d.transaction('kv', mode); const s = t.objectStore('kv'); const q = fn(s); t.oncomplete = () => res(q && q.result); t.onerror = () => rej(t.error); }));
    return { get: k => tx('readonly', s => s.get(k)).catch(() => undefined), set: (k, v) => tx('readwrite', s => s.put(v, k)).catch(() => {}) };
  })();
  let offline = false, queue = [];
  const isNet = e => e && (e.code === 'net');
  function badge() {
    let b = document.getElementById('netb');
    if (!offline && !queue.length) { if (b) b.remove(); return; }
    if (!b) { b = document.createElement('div'); b.id = 'netb'; document.body.append(b); }
    b.className = offline ? 'off' : 'sync';
    b.textContent = offline ? 'Senza rete' + (queue.length ? ' · ' + queue.length + (queue.length === 1 ? ' modifica' : ' modifiche') + ' da inviare' : ' · i dati si aggiornano quando torna la connessione') : 'Invio di ' + queue.length + ' modifiche…';
  }
  function setOffline(v) { if (offline !== v) { offline = v; badge(); if (!v) flush(); } }
  async function flush() {
    while (queue.length) {
      const q = queue[0];
      try { await j(q.m, q.url, q.body, true); }
      catch (e) { if (isNet(e)) { setOffline(true); return; } console.warn('Modifica scartata dal server', q, e.message); }
      queue.shift(); await idb.set('queue', queue); badge();
    }
  }
  window.addEventListener('online', () => setOffline(false));
  window.addEventListener('offline', () => setOffline(true));

  async function j(method, url, body, raw) {
    const isForm = body instanceof FormData;
    let r;
    try { r = await fetch(API + url, {
      method, credentials: 'include',
      headers: body && !isForm ? { 'Content-Type': 'application/json' } : {},
      body: isForm ? body : body ? JSON.stringify(body) : undefined,
    }); } catch (x) { const e = new Error('Connessione assente'); e.code = 'net'; throw e; }
    if (!raw && offline) setOffline(false);
    const t = await r.json().catch(() => ({}));
    if (r.status === 401 && !url.startsWith('/auth/')) { showAuth('login', 'Sessione scaduta: accedi di nuovo.'); }
    if (!r.ok) { const e = new Error(t.detail || ('Errore ' + r.status)); e.code = r.status; throw e; }
    return t;
  }

  /* ------------------------------------------------ documenti (stessa interfaccia del prototipo) */
  const cache = {};          // col -> Map(id -> data)
  const full = new Set();    // collezioni caricate per intero
  const subs = [];           // {col, where, cb, err}
  let seq = 0, timer = null;

  const enc = p => p.split('/').map(encodeURIComponent).join('/');
  const splitPath = p => { const a = p.split('/').filter(Boolean); return [a.slice(0, -1).join('/'), a[a.length - 1]]; };
  const snap = (id, d) => ({ id, exists: d != null, data: () => d });
  function query(col, where) {
    const m = cache[col] || new Map();
    let a = [...m.entries()];
    if (where) a = a.filter(([, d]) => d && String(d[where[0]]) === String(where[1]));
    return { docs: a.map(([id, d]) => snap(id, d)), metadata: { fromCache: false } };
  }
  function notify(col) {
    subs.filter(s => s.col === col && s.ready).forEach(s => { try { s.cb(query(col, s.where)); } catch (e) { console.error(e); } });
  }
  let saveT = null;
  function persist() { clearTimeout(saveT); saveT = setTimeout(() => { const o = {}; full.forEach(c => { o[c] = [...(cache[c] || new Map()).entries()]; }); idb.set('cache', { o, seq }); }, 800); }
  function put(col, id, d) { (cache[col] ||= new Map()); d == null ? cache[col].delete(id) : cache[col].set(id, d); persist(); }
  let restored = null;
  async function restore() { if (restored) return restored; const c = await idb.get('cache'); restored = c || { o: {}, seq: 0 }; return restored; }
  async function load(col, where) {
    const qs = where ? '?w_' + encodeURIComponent(where[0]) + '=' + encodeURIComponent(where[1]) : '';
    let r;
    try { r = await j('GET', '/db/list/' + enc(col) + qs); }
    catch (e) {
      if (!isNet(e)) throw e;
      setOffline(true); const c = await restore();
      if (c.o[col]) { cache[col] = new Map(c.o[col]); full.add(col); }
      else if (!cache[col]) cache[col] = new Map();
      if (!seq) seq = c.seq || 0; return;
    }
    if (!where) { cache[col] = new Map(); full.add(col); }
    r.docs.forEach(x => put(col, x.id, x.data));
    if (!seq) seq = r.seq;
  }
  async function poll() {
    const cols = [...new Set(subs.map(s => s.col))];
    if (!cols.length || document.hidden) return;
    try {
      const r = await j('GET', '/db/changes?since=' + seq + '&cols=' + cols.map(encodeURIComponent).join(','));
      const touched = new Set();
      r.changes.forEach(c => { put(c.col, c.id, c.deleted ? null : c.data); touched.add(c.col); });
      seq = r.seq;
      touched.forEach(notify);
      if (queue.length) flush();
    } catch (e) { if (isNet(e)) setOffline(true); }
  }
  function startPoll() { if (!timer) { timer = setInterval(poll, 2500); document.addEventListener('visibilitychange', () => !document.hidden && poll()); } }
  function subscribe(col, where, cb, err) {
    const s = { col, where, cb, err, ready: false };
    subs.push(s); startPoll();
    (where || full.has(col) ? (where ? load(col, where) : Promise.resolve()) : load(col))
      .then(() => { s.ready = true; cb(query(col, where)); })
      .catch(e => err && err(e));
    return () => { const i = subs.indexOf(s); if (i >= 0) subs.splice(i, 1); };
  }
  async function send(m, url, body) {
    if (offline || queue.length) { queue.push({ m, url, body }); await idb.set('queue', queue); badge(); if (!offline) flush(); return; }
    try { await j(m, url, body); }
    catch (e) { if (!isNet(e)) throw e; setOffline(true); queue.push({ m, url, body }); await idb.set('queue', queue); badge(); }
  }
  const coll = (col, where) => ({
    onSnapshot: (cb, err) => subscribe(col, where, cb, err),
    get: async () => { await load(col, where); return query(col, where); },
    where: (k, op, v) => coll(col, [k, v]),
  });
  const dbApi = {
    doc(path) {
      const [col, id] = splitPath(path);
      return {
        get: async () => {
          try { const r = await j('GET', '/db/doc/' + enc(path)); return snap(id, r.exists ? r.data : null); }
          catch (e) { if (!isNet(e)) throw e; setOffline(true); const c = await restore(); const m = cache[col] || (c.o[col] ? new Map(c.o[col]) : new Map()); return snap(id, m.get(id) ?? null); }
        },
        set: async data => { const d = JSON.parse(JSON.stringify(data)); await send('PUT', '/db/doc/' + enc(path), { data: d }); put(col, id, d); setTimeout(() => notify(col)); },
        delete: async () => { await send('DELETE', '/db/doc/' + enc(path)); put(col, id, null); setTimeout(() => notify(col)); },
      };
    },
    collection: col => coll(col, null),
  };

  /* ------------------------------------------------ utente */
  let me = null;
  const userApi = {
    id: async () => me.id,
    isOwner: async () => !!me.owner,
    canEdit: async () => me.ruolo === 'admin' || !!me.owner,
    me: async () => ({ id: me.id, name: me.nome, email: me.email }),
    profiles: async ids => {
      if (!full.has('utenti')) { try { await load('utenti'); } catch (e) {} }
      const m = cache.utenti || new Map(), o = {};
      ids.forEach(i => { const u = m.get(i); o[i] = { id: i, name: u ? u.nome || '' : '', email: u ? u.email || '' : '' }; });
      return o;
    },
    search: async () => [],
  };

  /* ------------------------------------------------ file, download, dettatura */
  const assetsApi = {
    upload: async blob => {
      if (offline) { const e = new Error('Senza rete non si possono inviare file: riprova quando torna la connessione'); e.code = 'net'; throw e; }
      const fd = new FormData(); fd.append('file', blob, blob.name || 'file'); return j('POST', '/assets', fd);
    },
  };
  const downloadsApi = {
    save: async ({ filename, data }) => {
      const url = URL.createObjectURL(data instanceof Blob ? data : new Blob([data]));
      const a = document.createElement('a'); a.href = url; a.download = filename; document.body.append(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 4000);
    },
  };
  function makeDictation() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return null;
    let rec = null; const cb = { p: [], f: [], s: [] };
    const emit = (k, v) => cb[k].forEach(f => { try { f(v); } catch (e) {} });
    return {
      start() {
        rec = new SR(); rec.lang = 'it-IT'; rec.continuous = true; rec.interimResults = true;
        rec.onresult = e => { for (let i = e.resultIndex; i < e.results.length; i++) { const r = e.results[i]; emit(r.isFinal ? 'f' : 'p', { text: r[0].transcript.trim() }); } };
        rec.onend = () => emit('s', { state: 'idle', reason: 'stopped' });
        rec.onerror = e => emit('s', { state: 'idle', reason: e.error });
        rec.start(); emit('s', { state: 'listening' }); return Promise.resolve();
      },
      stop() { if (rec) rec.stop(); return Promise.resolve(); },
      onPartial: f => cb.p.push(f), onFinal: f => cb.f.push(f), onState: f => cb.s.push(f),
    };
  }

  /* ------------------------------------------------ accesso */
  let resolveReady; const ready = new Promise(r => (resolveReady = r));
  window.APP_INVITE = async uid => location.origin + (await j('POST', '/auth/invite/' + encodeURIComponent(uid))).path;
  window.APP_GEOCODE = async q => (await j('GET', '/geocode?q=' + encodeURIComponent(q))).pos;
  window.APP_MAIL_ON = false;
  ready.then(() => j('GET', '/mail/state').then(r => { window.APP_MAIL_ON = !!r.on; }).catch(() => {}));
  window.APP_MAIL = async ({ to, subject, body, blob, name }) => {
    const fd = new FormData(); fd.append('to', to); fd.append('subject', subject); fd.append('body', body || '');
    if (blob) fd.append('file', blob, name || 'documento.pdf');
    const r = await fetch(API + '/mail', { method: 'POST', body: fd, credentials: 'include' });
    if (!r.ok) { let m = 'Email non inviata'; try { m = (await r.json()).detail || m; } catch (e) {} throw new Error(m); }
    return r.json();
  };
  window.APP_LOGOUT = async () => { try { await j('POST', '/auth/logout'); } catch (e) {} await idb.set('me', null); await idb.set('cache', null); location.replace('/'); };

  function showAuth(mode, msg, extra) {
    let box = document.getElementById('auth');
    if (!box) { box = document.createElement('div'); box.id = 'auth'; document.body.append(box); }
    const T = {
      login: ['Accedi', 'Entra con la tua email e la password.', 'Accedi'],
      setup: ['Primo avvio', 'Crea l\'account dell\'amministratore: sarà il proprietario del gestionale.', 'Crea amministratore'],
      invite: ['Benvenuto' + (extra && extra.nome ? ', ' + extra.nome : ''), 'Scegli la password per entrare nel gestionale' + (extra && extra.email ? ' con ' + extra.email : '') + '.', 'Imposta password ed entra'],
    }[mode];
    box.innerHTML = `<form class="authc" id="authF"><div class="authb"><b>⌁</b><span>Gestione caldaie<small>CRM operativo</small></span></div>
      <h1>${T[0]}</h1><p>${T[1]}</p>
      ${mode === 'setup' ? '<label>Nome e cognome<input id="aN" required autocomplete="name"></label>' : ''}
      ${mode !== 'invite' ? '<label>Email<input id="aE" type="email" required autocomplete="email"></label>' : ''}
      <label>Password<input id="aP" type="password" required minlength="${mode === 'login' ? 1 : 8}" autocomplete="${mode === 'login' ? 'current-password' : 'new-password'}"></label>
      ${mode !== 'login' ? '<label>Ripeti password<input id="aP2" type="password" required minlength="8" autocomplete="new-password"></label><small>Almeno 8 caratteri.</small>' : ''}
      <p class="aerr" id="aErr">${msg || ''}</p>
      <button class="pri" type="submit">${T[2]}</button></form>`;
    const f = document.getElementById('authF');
    f.onsubmit = async e => {
      e.preventDefault(); const err = document.getElementById('aErr'); err.textContent = '';
      const v = id => (document.getElementById(id) || {}).value || '';
      if (mode !== 'login' && v('aP') !== v('aP2')) { err.textContent = 'Le due password non coincidono.'; return; }
      const btn = f.querySelector('button'); btn.disabled = true;
      try {
        if (mode === 'login') await j('POST', '/auth/login', { email: v('aE'), password: v('aP') });
        if (mode === 'setup') await j('POST', '/auth/setup', { nome: v('aN'), email: v('aE'), password: v('aP') });
        if (mode === 'invite') await j('POST', '/auth/accept', { token: extra.token, password: v('aP') });
        location.replace('/');
      } catch (x) { err.textContent = x.message; btn.disabled = false; }
    };
    (f.querySelector('input') || {}).focus && f.querySelector('input').focus();
  }

  async function boot() {
    const inv = new URLSearchParams(location.search).get('invito');
    if (inv) {
      try { const info = await j('GET', '/auth/invite-info/' + encodeURIComponent(inv)); return showAuth('invite', '', { ...info, token: inv }); }
      catch (e) { return showAuth('login', 'Invito non valido o scaduto: chiedi all\'amministratore un nuovo link.'); }
    }
    queue = (await idb.get('queue')) || [];
    try { me = await j('GET', '/auth/me'); await idb.set('me', me); resolveReady(); if (queue.length) flush(); }
    catch (e) {
      if (isNet(e)) { const m = await idb.get('me'); if (m) { me = m; setOffline(true); resolveReady(); return; } }
      let st = {}; try { st = await j('GET', '/auth/state'); } catch (x) {}
      showAuth(st.setup_needed ? 'setup' : 'login');
    }
  }

  const css = document.createElement('style');
  css.textContent = `#auth{position:fixed;inset:0;z-index:100;display:grid;place-items:center;padding:20px;background:linear-gradient(160deg,#00917e,#1c2125)}
  .authc{width:min(100%,420px);background:var(--card,#fff);color:var(--ink,#0f172a);border-radius:22px;padding:28px;display:grid;gap:12px;box-shadow:0 30px 60px -20px #0008}
  .authb{display:flex;gap:10px;align-items:center;margin-bottom:6px}.authb b{display:grid;place-items:center;width:40px;height:40px;border-radius:12px;background:#00917e;color:#fff}
  .authb span{font-weight:800}.authb small{display:block;font-weight:500;color:var(--mut,#5b6478);font-size:13px}
  .authc h1{font-size:28px;margin:4px 0 0}.authc p{margin:0;color:var(--mut,#5b6478)}.authc label{display:grid;gap:4px;font-size:13px;font-weight:600;color:var(--mut,#5b6478)}
  .authc small{color:var(--mut,#5b6478)}.aerr{color:#e5484d!important;font-weight:600;min-height:1em}.authc button{min-height:48px;font-size:16px}
  #netb{position:fixed;left:50%;transform:translateX(-50%);bottom:16px;z-index:60;padding:8px 16px;border-radius:99px;font-size:14px;font-weight:700;box-shadow:0 10px 24px -10px #0008;color:#fff;background:#e5484d;max-width:calc(100% - 20px);text-align:center}
  #netb.sync{background:#007d6b}@media(max-width:600px){#netb{bottom:calc(84px + env(safe-area-inset-bottom))}}`;
  document.head.append(css);

  window.claude = {
    use: async name => {
      await ready;
      return { db: dbApi, user: userApi, assets: assetsApi, downloads: downloadsApi, dictation: makeDictation() }[name] || null;
    },
  };
  document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', boot) : boot();
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});
})();
