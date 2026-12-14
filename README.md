# CRM operativo caldaie

Gestionale operativo per un'impresa che **installa caldaie per conto di committenti** (anche in subappalto da aziende esterne): pratiche, agenda dei tecnici, flusso guidato con foto, Di.Co, DDT di ritiro e magazzino RAEE, chat per cliente, commesse e analytics.

Questo repository contiene:

| Cartella | Contenuto |
|---|---|
| `prototipo/index.html` | Prototipo funzionante (un solo file HTML). Si apre nel browser e gira in **modalità prova** (dati in memoria). È il riferimento visivo e funzionale. |
| `docs/SPECIFICHE.md` | Specifiche funzionali complete: sezioni, flussi, ruoli e permessi, documenti PDF. |
| `docs/MODELLO_DATI.md` | Entità, campi e relazioni da implementare nel database. |
| `docs/PROMPT_EMERGENT.md` | Prompt pronto da incollare su Emergent per far partire lo sviluppo della versione definitiva. |

## Come vedere il prototipo

Scarica `prototipo/index.html` e aprilo con Chrome. Senza backend parte in modalità prova: puoi creare tecnici, clienti, pratiche e provare tutti i flussi, ma i dati spariscono quando chiudi la pagina.

Il prototipo è nato come artifact su Claude, dove usa i servizi della piattaforma (`window.claude.use('db' | 'assets' | 'user' | 'downloads' | 'dictation')`) per salvataggio condiviso, file, utenti e download. Nella versione definitiva questi vanno sostituiti da un backend vero: vedi `docs/SPECIFICHE.md` → *Da prototipo a prodotto*.

## Stato

- [x] Prototipo funzionante con tutti i flussi principali
- [ ] Sviluppo versione definitiva (Emergent): backend, login, ruoli con permessi lato server, notifiche push, storage file
