# Istruzioni per Emergent

L'applicazione è già sviluppata in questo repository (`alepiervi/caldaie`). Il lavoro su Emergent è **importarla, configurarla, pubblicarla** e aggiungere le poche cose che richiedono servizi esterni.

Incolla il testo qui sotto su Emergent.

---

Importa il repository GitHub **alepiervi/caldaie**. È un'applicazione già funzionante: **non riscriverla**, mantieni interfaccia, flussi e API così come sono. Leggi prima `README.md`, `docs/SPECIFICHE.md` e `docs/MODELLO_DATI.md`.

Struttura:
- `backend/server.py`: FastAPI + MongoDB (motor), tutte le rotte sotto `/api`, porta 8001. Dipendenze in `backend/requirements.txt`. Variabili: `MONGO_URL`, `DB_NAME`, `JWT_SECRET`, `UPLOAD_DIR`, `COOKIE_SECURE`.
- `frontend/public/index.html` + `frontend/public/shim.js`: frontend statico (HTML/JS, nessuna build React). `frontend/package.json` lo serve sulla porta 3000 con `serve`. Le chiamate vanno a `/api` sullo stesso dominio.

Compiti, in ordine:
1. **Avvio**: configura backend e frontend nell'ambiente Emergent (backend 8001, frontend 3000, `/api` instradato al backend). Imposta `JWT_SECRET` casuale e `UPLOAD_DIR` su un percorso persistente. Verifica: primo avvio → creazione amministratore → login.
2. **Test**: esegui `cd backend && python tests/test_permessi.py` (deve passare tutto). Poi prova i flussi: creazione utente e invito, cliente, sopralluogo, pratica con i 6 step e foto, chat con foto e nota vocale, Di.Co e DDT in PDF, magazzino RAEE con DDT di conferimento.
3. **Email di invito**: oggi il link di invito (`POST /api/auth/invite/{uid}` → `/?invito=TOKEN`) viene mostrato all'amministratore da copiare. Aggiungi l'invio automatico via email (Resend o SendGrid), lasciando anche la copia manuale. Aggiungi "Password dimenticata".
4. **Notifiche push** (Web Push / PWA): nuovo messaggio in chat, intervento assegnato al tecnico, nuovo intervento "Da assegnare", cambio di stato. Rendi l'app installabile su telefono (manifest + service worker).
5. **Storage file**: se l'ambiente non ha disco persistente, sposta l'upload (`/api/assets`, `/api/blob/{id}`) su object storage (S3 compatibile) mantenendo le stesse rotte.
6. **Tempo reale (facoltativo)**: il frontend si aggiorna con polling ogni 2,5 s su `/api/db/changes`. Se serve, aggiungi un WebSocket che segnala nuove modifiche, lasciando invariato il formato.
7. **Pubblicazione** su dominio dell'azienda con https.

Non cambiare il modello dati né i permessi senza chiedermelo.
