# Prompt per Emergent

Incolla il testo qui sotto su Emergent. Allega (o indica il link a) questo repository: `prototipo/index.html`, `docs/SPECIFICHE.md`, `docs/MODELLO_DATI.md`.

---

Costruisci un'applicazione web completa, in italiano, chiamata **"Gestione caldaie – CRM operativo"** per un'impresa che installa caldaie per conto di committenti e in subappalto da aziende esterne.

**Riferimenti obbligatori** (nel repository GitHub `alepiervi/caldaie`):
- `prototipo/index.html`: prototipo funzionante. Riproduci **layout, colori, componenti e flussi** il più fedelmente possibile.
- `docs/SPECIFICHE.md`: specifiche funzionali (sezioni, flussi, ruoli, documenti).
- `docs/MODELLO_DATI.md`: entità e campi del database.

**Stack**: React (frontend responsive, installabile come PWA per i tecnici), FastAPI (backend), MongoDB. Storage per file (foto, PDF, audio).

**Requisiti chiave**:
1. **Login** con email e password (e opzionale Google). L'amministratore crea gli utenti dalla sezione Utenti (nome, email, telefono, ruolo) e il sistema invia un invito via email per impostare la password.
2. **Ruoli con permessi applicati lato server**: Amministratore, Amministrazione, Supervisor, Tecnico/installatore, Azienda esterna (vedi tabella in SPECIFICHE §2). Tecnici e Supervisor non devono ricevere dal server compensi, margini e importi; l'azienda esterna riceve solo i propri clienti.
3. Sezioni: Oggi (tecnico), Dashboard con scadenze, Messaggi, Agenda (giorno / per tecnico / settimana / mese, drag & drop, ridimensionamento, colori per tecnico, interventi "Da assegnare" grigi con pulsante Assegna, tasti Scheda-Chat-Naviga), Clienti con sopralluoghi, Pratiche con flusso a 6 step (foto obbligatorie, "completa comunque" con motivo), Commesse per azienda committente, Tecnici, Documenti, Magazzino RAEE con DDT di conferimento cumulativo, Analytics, Utenti, Impostazioni.
4. **Moduli a passaggi** (stepper) per nuova pratica e sopralluogo.
5. **Sopralluogo da azienda esterna**: importo dell'installazione + data/ora intervento → crea automaticamente la pratica "Da assegnare" in agenda.
6. **PDF**: Di.Co per tipo di caldaia (D.M. 37/2008), DDT di ritiro, DDT di conferimento RAEE con più caldaie, rapporto fotografico.
7. **Chat in tempo reale per ogni cliente** (WebSocket), creata alla creazione del cliente, con partecipanti automatici, foto, video, PDF, **note vocali registrate nell'app**, risposte citate, messaggi di sistema, non letti.
8. **Notifiche push** a tecnici e ufficio: nuovo messaggio, intervento assegnato, intervento da assegnare, cambio stato.
9. Firma del cliente su schermo; foto dalla fotocamera del telefono, compresse prima dell'upload.
10. Ricerca globale (clienti, pratiche per n. ordine / matricola / n. DDT, sopralluoghi, tecnici).

Procedi per fasi: prima autenticazione, ruoli e modello dati; poi Clienti, Sopralluoghi, Pratiche e Agenda; poi Documenti PDF e Magazzino RAEE; poi Chat e notifiche; infine Commesse, Analytics e Impostazioni. Alla fine di ogni fase mostrami il risultato.
