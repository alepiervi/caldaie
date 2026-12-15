# Specifiche funzionali – CRM operativo caldaie

Riferimento visivo e di comportamento: `prototipo/index.html`. Dove queste specifiche e il prototipo divergono, valgono le specifiche.

## 1. Contesto

L'impresa installa caldaie (condensazione metano/GPL, sistemi ibridi con pompa di calore, biomassa/pellet) **per conto di committenti** (es. Energy Solution/Edison, Watt Store, AGN, D10S, Energia Italia, Fotovoltora, Innovalux, Pado Group, Tech Solution) e anche **in subappalto da aziende esterne**, che fanno il sopralluogo e passano il lavoro. Lavora con più squadre di installatori su tutta Italia.

## 2. Ruoli e permessi

I permessi vanno applicati **lato server** (nel prototipo sono solo nell'interfaccia).

| Ruolo | Vede / fa | Non vede |
|---|---|---|
| **Amministratore** | Tutto: Dashboard, Messaggi, Agenda, Clienti, Pratiche, Commesse, Tecnici, Documenti, Magazzino RAEE, Analytics, Utenti, Impostazioni | — |
| **Amministrazione** (ufficio) | Dashboard, Messaggi, Agenda, Clienti, Pratiche, Commesse, Tecnici, Documenti, Magazzino RAEE. Vede compensi e scheda Economia | Analytics, Utenti, Impostazioni |
| **Supervisor** | Come Amministrazione (coordina le squadre, vede tutte le agende e tutte le chat) | Compensi, margini, importi, scheda Economia |
| **Tecnico / installatore** | Schermata **Oggi**, Messaggi (solo chat dei propri clienti), Agenda (solo propri interventi), Pratiche (solo proprie), Clienti (per fare sopralluoghi) | Compensi, margini, interventi altrui, Commesse, Magazzino |
| **Azienda esterna** (responsabile dell'azienda che subappalta) | Solo **"I miei clienti"**: crea anagrafica dei propri clienti e il sopralluogo (importo, data e ora intervento). Vede lo stato dei lavori dei propri clienti | Agenda, chat, altri clienti, incassi, fatture, margini, tecnici |

- Il **proprietario** è sempre Amministratore.
- Ogni utente ha: nome, email, telefono, ruolo, attivo sì/no; il tecnico è collegato a una **scheda tecnico**; l'azienda esterna a un **nome azienda**.
- Gli utenti si creano dalla sezione **Utenti** (nome, email, ruolo). Nella versione definitiva: invito via email con link per impostare la password (o login con Google).

## 3. Navigazione e layout

- Menu laterale a sinistra (sfumatura blu → viola), sezione attiva evidenziata con barra arancione. Tra 600 e 860 px diventa una colonna di sole icone; **sotto 600 px** (telefono) diventa una **barra in basso** con 4 voci + "Altro".
- Barra in alto fissa con titolo, sottotitolo, **ricerca globale** (clienti, pratiche per n. ordine/matricola/n. DDT, sopralluoghi, tecnici) e azioni della pagina.
- Stile: carattere Plus Jakarta Sans, schede bianche con angoli arrotondati e ombra leggera, contatori a colori pieni, icone SVG uniformi (nessuna emoji).

## 4. Sezioni

### 4.1 Dashboard (ufficio)
- Contatori: interventi oggi, in corso, cose da fare, chat da leggere, margine del mese (solo chi vede i compensi).
- Interventi di **oggi** e di **domani** (barra col colore del tecnico).
- **Da fare / scadenze** (ordinate per gravità):
  - intervento da assegnare
  - intervento non chiuso (data passata)
  - da riprogrammare, in attesa materiale, sospeso (con nota)
  - Di.Co da consegnare (pratica completata senza spunta "Di.Co consegnata")
  - da fatturare (completata senza spunta "Fatturato")
  - sopralluogo con esito positivo non ancora trasformato in pratica
  - incasso da azienda esterna scaduto o in scadenza entro 7 giorni
  - caldaie nel magazzino RAEE da conferire (quante, kg, la più vecchia)
- Chat da leggere; carico dei prossimi 7 giorni per tecnico.

### 4.2 Oggi (tecnico)
Una scheda grande per intervento: ora, cliente, indirizzo, tipo caldaia, avanzamento step, pulsanti **Inizia/Continua intervento**, **Naviga** (Google Maps con percorso), **Chiama**, **Chat**. Sezioni: da chiudere dai giorni scorsi, oggi, prossimi.

### 4.3 Agenda
- Viste: **Giorno**, **Per tecnico** (colonne affiancate per tecnico, un giorno), **Settimana** (lun–sab), **Mese**. Orari 7–20.
- Ogni intervento ha il **colore del suo tecnico**; legenda cliccabile per nascondere/mostrare un tecnico.
- Interventi **da assegnare**: grigi, righe diagonali, bordo tratteggiato, scritta rossa "Da assegnare", pulsante rosso **Assegna** (sceglie l'installatore da un elenco). Filtro "Da assegnare (n)" in legenda.
- Su ogni intervento: tasti **Scheda**, **Chat**, **Naviga** con scritta (nelle colonne strette solo testo).
- Ufficio: **trascina** per spostare giorno/ora (passo 30 min); trascina tra le colonne della vista Per tecnico per **riassegnare**; tira il bordo inferiore per cambiare la **durata**. Click su spazio vuoto → nuova pratica con data/ora precompilate.
- Interventi sovrapposti affiancati solo dove si sovrappongono.
- Stati visibili: annullata (barrata, trasparente), da riprogrammare (bordo rosso tratteggiato), in attesa materiale/sospesa (righe arancioni).

### 4.4 Clienti
- Elenco con ricerca; colonne: cliente (etichetta "da [azienda]" se creato da un'azienda esterna), comune, telefono, ultimo sopralluogo (esito), n. interventi, ultimo intervento.
- **Scheda cliente** con schede *Sopralluoghi*, *Interventi*, *Anagrafica*; contatori; pulsanti Chat, + Sopralluogo, + Pratica.
- **Alla creazione del cliente si crea automaticamente la sua chat.**

### 4.5 Sopralluogo (modulo a passaggi)
Passaggi (stepper in alto, Avanti/Indietro, si può salvare a metà):
1. **Chi l'ha fatto**: nostro tecnico (selezione) oppure azienda esterna (nome azienda, referente, n. scheda).
2. **Compenso dall'azienda esterna** (solo se esterna, solo ruoli con compensi o azienda esterna): importo che ci pagherà per l'installazione, IVA (22/10/esente), stato incasso (da incassare/incassato), data incasso/scadenza, n. nostra fattura. Totale IVA calcolato.
3. **Intervento concordato** (solo se esterna): data, ora, durata prevista. **Al salvataggio crea in automatico la pratica "Da assegnare"** in agenda (committente = azienda esterna, ricavo = importo, dati caldaia vecchia copiati), con messaggio di sistema in chat. Se data/ora cambiano, la pratica si sposta.
4. **Situazione esistente**: caldaia esistente (marca, modello, anno, alimentazione, tipo B/C), posizione, scarico fumi, canna da intubare, lunghezza scarico, scarico condensa, tubazione gas, alimentazione elettrica.
5. **Proposta ed esito**: caldaia proposta (tipo), potenza kW, esito (Fattibile / Fattibile con adeguamenti / Non fattibile), ore stimate, lavori/materiali extra, note.
6. **Foto e scheda** (anche foto della scheda cartacea dell'azienda esterna).

Pulsante **"Crea pratica da questo sopralluogo"** (per sopralluoghi interni) con dati precompilati.

### 4.6 Pratiche (interventi)
- Elenco con ricerca, filtri per stato e tecnico, barra di avanzamento.
- **Nuova pratica a passaggi**: 1) Cliente (scelta da archivio o nuovo → crea scheda cliente e chat), 2) Appuntamento (tecnico, data, ora, durata), 3) Intervento (committente, n. ordine, data ricezione incarico, tipo caldaia, tipo intervento).
- **Stati**: Da fare, In corso, Completata (automatici dagli step) + manuali **In attesa materiale, Sospesa, Da riprogrammare, Annullata** con nota. Ogni cambio di stato scrive un messaggio di sistema nella chat del cliente.
- Schede della pratica: **Riepilogo**, **Intervento tecnico**, **Documenti**, **Foto**, **Economia** (solo ruoli con compensi).

#### Flusso del tecnico (6 step, **in qualsiasi ordine**)
| Step | Requisiti per "Completa step" |
|---|---|
| 1. Foto prima dell'intervento | ≥ 3 foto (locale tecnico, vecchia caldaia, targhetta, scarico fumi, attacchi) |
| 2. Smontaggio e ritiro vecchia caldaia | marca, matricola, peso + ≥ 1 foto; oppure "nessuna caldaia da ritirare". **Al completamento: numero DDT di ritiro e la caldaia entra nel magazzino RAEE** |
| 3. Installazione nuova caldaia | marca, modello, matricola, potenza + ≥ 2 foto (targa dati, etichetta energetica) |
| 4. Collaudo | checklist (almeno 7 su 9 voci) + CO ppm; rendimento %, pressione bar, note |
| 5. Foto installazione completata | ≥ 3 foto |
| 6. Firma cliente | firma a dito su schermo |

- Sotto ogni step si vede cosa manca ("Manca: 2 foto, matricola").
- **"Completa comunque"**: chiude lo step senza requisiti con **motivo obbligatorio**, che resta visibile.
- A tutti gli step fatti: pratica completata, data di chiusura, messaggio in chat "documenti pronti".

### 4.7 Documenti (PDF)
- **Di.Co** (D.M. 37/2008, modello Allegato I) generata **in base al tipo di caldaia**: lettere dell'impianto (a/c/e), norme (UNI 7129, 7131, 11528, 10389-1, 8065, 10683, EN 15502, 303-5, 14511, 13384-1, CEI 64-8, Reg. UE 2024/573 F-gas, D.P.R. 74/2013…), relazione materiali, allegati obbligatori; per apparecchi a gas con portata > 34,8 kW indica "progetto" invece di "schema". Include controlli di collaudo e valori analisi fumi. Bozza da verificare col responsabile tecnico.
- **DDT di ritiro** dal cliente al nostro magazzino RAEE (uno per pratica).
- **Rapporto fotografico** (foto per step, 2 per riga).
- **Chiusura amministrativa** nella pratica: spunte "Di.Co firmata e consegnata", "Fatturato" (con data); stato del conferimento RAEE.
- Sezione **Documenti**: registro di tutte le pratiche con documenti, pulsanti di download.

### 4.8 Magazzino RAEE
- Ogni caldaia ritirata (step 2) entra in magazzino.
- Elenco: data ritiro (giorni di giacenza), cliente, marca/modello, matricola, anno, peso, n. DDT ritiro. Selezione **singola o "Tutte"**, con totale caldaie e kg selezionati.
- **"Crea DDT di conferimento"**: data/ora, trasportatore (nome, P.IVA, iscrizione Albo gestori ambientali, targa), destinatario (centro di raccolta, indirizzo, autorizzazione), codice EER, raggruppamento, note. Numerazione propria **C1/2026, C2/2026…**
- Un **unico PDF** con mittente (magazzino), trasportatore, destinatario, tabella caldaie (descrizione+cliente, matricola, anno, rif. DDT ritiro, peso), totale colli e peso, firme.
- Le caldaie conferite escono dal magazzino e la pratica mostra "Conferita con DDT Cx del …". Storico conferimenti con ri-download; l'Amministratore può annullare un conferimento (le caldaie tornano in magazzino).
- Trasportatore usato l'ultima volta proposto di default.

### 4.9 Commesse
- Raggruppa gli incarichi per **azienda committente**. Filtro periodo (mese, anno, tutto).
- Panoramica: aziende committenti, incarichi ricevuti, aperti, da assegnare, valore; una scheda per azienda con barra completati/in corso/da assegnare e importo da fatturare.
- Dettaglio azienda: elenco incarichi (data ricezione, cliente, n. ordine, caldaia, data intervento, installatore, stato, importo), filtro stato, **"Nuovo incarico"** con committente preimpostato.

### 4.10 Messaggi (chat stile WhatsApp)
- **Una chat per ogni cliente**, creata automaticamente alla creazione del cliente.
- Partecipanti: tutti gli utenti Amministratore/Amministrazione/Supervisor + i tecnici assegnati a interventi o sopralluoghi di quel cliente (aggiunti in automatico con messaggio di sistema).
- Elenco conversazioni con anteprima, ora, pallino non letti; badge nel menu.
- Messaggi con nome e ruolo dell'autore (colore per ruolo), separatori per giorno, risposta citata, eliminazione dei propri messaggi, link cliccabili.
- Allegati: foto/video, scatta foto, PDF, **note vocali**; trascinamento file; foto ingrandibili. Dettatura vocale.
- Messaggi di sistema automatici (chat creata, tecnico aggiunto, cambio stato, intervento completato, intervento da assegnare).
- Lettura per utente (non letti).

### 4.11 Tecnici
Schede con nome, squadra (1–4), telefono, **colore in agenda** (10 colori + personalizzato), costo orario; contatori aperte/completate; pulsante Agenda filtrata.

### 4.12 Analytics (solo Amministratore)
- Ogni pratica ha la scheda **Economia**: compenso dal committente (proposto dal listino o dal sopralluogo esterno), materiali, ore × costo orario, km × €/km, smaltimento RAEE, costi esterni, altri costi → margine e % (avviso se in perdita).
- Analytics: periodo (mese, 3 mesi, anno, tutto), solo completati sì/no; ricavi, costi, margine, margine medio; margine per mese (barre, rosso se negativo); per committente, per tecnico, per tipo caldaia; composizione costi; **lavori da aziende esterne** (da incassare/incassati, elenco per scadenza); 10 interventi con margine più basso.

### 4.13 Impostazioni (solo Amministratore)
- Dati impresa (ragione sociale, sede, P.IVA, CCIAA/REA, responsabile tecnico, contatti) per intestazione documenti.
- RAEE: centro di raccolta (nome, indirizzo, autorizzazione), codice EER predefinito, raggruppamento, numerazione DDT ritiro, indirizzo magazzino, numerazione DDT conferimento, trasportatore abituale.
- Costi: costo orario predefinito, €/km.
- **Listino**: compenso per committente × tipo caldaia.

### 4.14 Menu
Nove gruppi con sottosezioni: Home (Oggi, Dashboard), Chat, Agenda, Clienti, Lavori (Pratiche, Commesse, Manutenzioni), Amministrazione (Preventivi, Fatture, Documenti, Magazzino RAEE, Catalogo), Squadre (Tecnici, Assenze), Analisi, Impostazioni (Impostazioni, Utenti, Importa incarichi). Ogni ruolo vede solo i gruppi a cui ha accesso.

### 4.15 Assenze, conflitti e zone
- Assenze dei tecnici (ferie, malattia, permesso, formazione) con periodo; mostrate in agenda (intestazione del giorno/tecnico).
- Conflitti segnalati in nuova pratica, assegnazione e trascinamento in agenda: tecnico assente, sovrapposizione di orario, comune fuori dalle zone del tecnico. Gli eventi in conflitto hanno il bordo rosso; la Dashboard li elenca.
- Zone del tecnico = sigle di provincia; i tecnici in zona sono proposti per primi.

### 4.16 Importazione incarichi
File Excel (.xlsx/.xls, letto con SheetJS) o CSV (; o ,). Abbinamento automatico delle colonne con correzione manuale, committente unico per tutto il file, anteprima con errori, scarto dei duplicati (stesso n. ordine e committente). Crea i clienti mancanti (con la loro chat) e le pratiche "Da assegnare". Modello CSV scaricabile.

### 4.17 Promemoria e avvisi
Campanella in alto: promemoria personali (testo, data e ora, collegamento alla pratica aperta), scadenze importanti, notifiche del browser quando un promemoria scade.

### 4.18 Invio documenti
Di.Co, DDT, rapporti e preventivi si inviano dalla scheda: destinatario cliente, committente (email in Impostazioni › Contatti committenti) o altro. Canali: condivisione del PDF dal telefono (WhatsApp, email…), WhatsApp (link con testo pronto), email. Nell'app con server l'email parte dal server con il PDF allegato (variabili `SMTP_*`); senza SMTP si apre il programma di posta. Ogni invio è registrato nella pratica (sezione Invii).

### 4.19 Codice cliente e dati riservati
- Ogni cliente ha un **codice cliente** progressivo (CL-00001), assegnato dal server alla creazione e non modificabile; i clienti già presenti lo ricevono all'avvio. Si vede in elenco, scheda, ricerca, pratica e nei PDF (Di.Co, DDT, rapporti); si può cercare per codice.
- Codice fiscale/P.IVA, telefono ed email sono **oscurati nelle anteprime** (elenco clienti, scheda, riepilogo pratica): si vedono toccando il valore, per 20 secondi. Il tecnico chiama il cliente con il pulsante "Chiama" senza vedere il numero in chiaro.
- Sul server gli stessi campi (clienti: cf, tel, email; pratiche: cf, tel) sono **salvati cifrati** (Fernet) con la chiave `ENC_KEY` e decifrati solo per chi ha diritto a leggerli.

### 4.20 Apertura rapida (sopralluogo o intervento)
Una sola schermata con 4 scelte: **cosa** (Sopralluogo, Installazione, Manutenzione, Guasto — per il guasto una riga "cosa non funziona"), **cliente** (ricerca per nome/codice/telefono/comune oppure cliente nuovo con soli nome, telefono, indirizzo, comune), **quando** (pulsanti Oggi, Domani, prossimi giorni e orari, oppure data/ora libere), **chi** (tecnici con indicazione in zona/occupato/assente, oppure "Decido dopo"). Durata predefinita per tipo (1/4/1/2 ore). Committente, ordine, tipo caldaia, durata, priorità e note sono in "Altri dettagli". La modifica di una pratica esistente usa ancora il modulo completo.

Il **sopralluogo interno** è una pratica di categoria `sopralluogo` (va in agenda, in "Oggi", si assegna come gli interventi) con 3 step: foto del posto (locale tecnico e caldaia esistente obbligatorie), cosa hai trovato (tutto facoltativo), esito e proposta (esito obbligatorio). Alla chiusura crea la scheda in `sopralluoghi` (collegata con `praticaSop`) e nella scheda Documenti propone "Crea preventivo" e "Programma installazione". Il sopralluogo dell'azienda esterna resta come prima.

### 4.21 Periodo Da/A ed esportazione Excel
- **Analytics**, **Clienti** e **Documenti** hanno il filtro a calendario **Da / A** (più scorciatoie: Questo mese, Ultimi 3 mesi, Anno corrente, Anno precedente, Tutto). Clienti: criterio "con sopralluoghi o interventi nel periodo" oppure "creati nel periodo". Analytics: grafico mensile sul periodo scelto (massimo 24 mesi); i sopralluoghi non entrano nei margini.
- **Scarica Excel** (.xlsx, SheetJS 0.18.5 caricato al bisogno), con filtri automatici, date e importi in formato Excel:
  - Clienti (lista filtrata): codice, anagrafica completa, sopralluoghi, interventi, ultimo intervento.
  - DDT (da Documenti, rispetta il periodo; da Magazzino RAEE, tutto): fogli DDT ritiro, DDT conferimento, Caldaie conferite.
  - Analytics: Riepilogo, Interventi con tutte le voci di costo, Per committente, Per tecnico, Per tipo caldaia, Aziende esterne.
- Non disponibile per tecnici e aziende esterne.

### 4.22 Semafori operativi del cliente
Nell'elenco clienti (colonna "Stato lavori"), nella scheda cliente e nell'Excel, tre icone colorate:
- **Sopralluogo**: verde fatto e fattibile (anche con adeguamenti); arancione programmato; rosso in ritardo o non fattibile; grigio nessuno.
- **Installazione** (l'ultima del cliente): verde completata; arancione programmata, in corso, in attesa di materiale, oppure sopralluogo fatto e installazione ancora da programmare; rosso data passata senza chiusura, sospesa o da riprogrammare; grigio nessuna.
- **Di.Co**: verde consegnata (spunta "Di.Co firmata e consegnata"); arancione pronta da consegnare; rosso da consegnare da più di 7 giorni; grigio nessuna installazione chiusa.
Filtri rapidi "Con un rosso" / "Con un arancione". Le pratiche annullate non contano.

### 4.23 Giro del giorno
Agenda › Giro del giorno: per tecnico e giorno, mappa con gli interventi numerati e l'ordine con meno chilometri (tutte le permutazioni fino a 8 tappe, oltre vicino più prossimo + 2-opt; distanza in linea d'aria +30%, 45 km/h). Mostra km, tempo di guida e risparmio rispetto all'ordine attuale; "Apri il giro in Google Maps" con tutte le tappe; "Usa questo ordine in agenda" riscrive gli orari (durata + viaggio, arrotondati al quarto d'ora). Partenza: posizione della sede (Impostazioni) o del tecnico (scheda tecnico). Posizione dei clienti: campo "Posizione" (coordinate o link Google Maps), automatica con "Inizia lavoro" (GPS, solo app), oppure dagli indirizzi con `GET /api/geocode` (OpenStreetMap Nominatim, in cache). Nel prototipo la mappa è disegnata senza sfondo cartografico; nell'app usa Leaflet + OpenStreetMap.

### 4.24 Inizio e fine lavoro
Pulsante grande "Inizia lavoro" / "Fine lavoro" su Oggi e nella pratica: sessioni in `pratiche.tempi[]` (più giorni possibili, "Riprendi lavoro"). Avviso in chat al cliente. Un lavoro rimasto aperto si chiude quando il tecnico ne inizia un altro. Le ore reali entrano nell'Economia se il campo ore non è stato scritto a mano; l'ufficio corregge le sessioni nella scheda Economia. Dashboard: riquadro "Al lavoro adesso".

### 4.25 Guide
Sezione Guida per tutti i ruoli: 21 guide filtrate per ruolo, ricerca, avanzamento (letta/non letta), "Mostrami nel programma" con evidenziazione degli elementi sulle schermate reali, pulsante "?" in ogni pagina che apre la guida pertinente, invito "Nuovo qui?" al primo accesso. Testo completo in `docs/GUIDA_UTENTE.md` (generato con `node tools/genera_guida.js`).

## 5. Stato dello sviluppo

**Già fatto in questo repository**
- Backend FastAPI + MongoDB con API documenti, feed delle modifiche (aggiornamento ogni 2,5 s), upload file.
- Login con email e password, primo avvio (creazione amministratore), inviti con link personale valido 14 giorni, utenti disattivabili, uscita.
- Permessi per ruolo **applicati dal server** in lettura e scrittura (vedi `backend/tests/test_permessi.py`).
- Foto, PDF e note vocali salvati come file; **note vocali registrate direttamente nella chat**; dettatura vocale (Chrome).
- Download dei PDF (Di.Co, DDT, conferimento RAEE, rapporto foto) generati nel browser con jsPDF 2.5.1.

**Da fare su Emergent** (vedi `docs/PROMPT_EMERGENT.md`)
1. Invio automatico dell'email di invito (il server SMTP per i documenti c'è già) e "password dimenticata".
2. Notifiche push e app installabile (PWA).
3. Storage file su object storage se il disco non è persistente.
4. WebSocket per il tempo reale (facoltativo).
5. Pubblicazione su dominio con https.
