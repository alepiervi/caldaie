# Modello dati

Nomi dei campi come nel prototipo (`prototipo/index.html`). Date in formato `AAAA-MM-GG`, ore `HH:MM`, timestamp in millisecondi.

## utenti
| Campo | Tipo | Note |
|---|---|---|
| id | string | |
| nome, email, tel | string | email univoca, usata per il login |
| ruolo | enum | `admin` · `ufficio` (Amministrazione) · `supervisor` · `tecnico` · `esterno` |
| tecnico | ref tecnici | solo ruolo tecnico |
| azienda | string | solo ruolo esterno (nome azienda committente) |
| attivo | bool | |

## tecnici
`id, nome, squadra, tel, colore (#hex), costoOra (€/h)`

## clienti
`id, nome, cf, tel, email, indirizzo, comune, prov, uso (destinazione d'uso), note, azienda, daEsterno (bool), created`
- Alla creazione → crea `chat` + messaggio di sistema.
- `azienda` valorizzato se creato da un utente esterno: l'esterno vede solo i clienti della propria azienda.

## sopralluoghi
| Gruppo | Campi |
|---|---|
| Base | `id, clienteId, data, esecutore ('interno'|'esterno'), tecnico (se interno), azienda, referente, rif` |
| Compenso esterno | `compenso (€), iva ('22'|'10'|'0'), stato_inc ('da_incassare'|'incassato'), data_inc, fatt` |
| Intervento concordato | `int_data, int_ora, int_dur (ore)` → crea/aggiorna pratica |
| Esistente | `v_marca, v_modello, v_anno, v_alim, v_tipo, pos, fumi, intub, lfumi, cond, gas, ele` |
| Proposta | `tipo, kw, esito ('ok'|'adeg'|'no'), ore, extra, note` |
| Link | `praticaId` |

## pratiche (interventi / incarichi)
| Gruppo | Campi |
|---|---|
| Cliente (copia) | `clienteId, cliente, cf, tel, indirizzo, comune, prov, uso` |
| Incarico | `committente, ordine, ricevuto (data), tipo ('cond_metano'|'cond_gpl'|'ibrido'|'biomassa'), intervento, sopralluogoId` |
| Appuntamento | `tecnico ('' = da assegnare), data, ora, durata (ore)` |
| Stato | `done[] (chiavi step completati), skip{step: motivo}, statoM ('' |'attesa_materiale'|'sospesa'|'riprogrammare'|'annullata'), statoNota, chiusa (data)` |
| Dati tecnici `dati{}` | vecchia: `noRitiro, v_marca, v_modello, v_matr, v_anno, v_peso, v_alim` · nuova: `n_marca, n_modello, n_matr, n_kw, n_scarico, n_pos, n_cat` · collaudo: `chk[] (indici checklist), co, rend, press, note` |
| Firma | `firma` (immagine PNG) |
| Documenti | `ddtNum, ddtData` (DDT di ritiro), `dicoOk, fattOk` (date spunte), `conf` (ref conferimento), `raeeOk` (data conferimento) |
| Economia `eco{}` | `ricavo, materiali, ore, costoOra, km, smalt, esterno, altri` |

Stato calcolato: `annullata` se statoM=annullata → `completata` se tutti i 6 step in `done` → `statoM` se presente → `in_corso` se almeno uno step → `da_fare`.

Step: `prima, smontaggio, installazione, collaudo, dopo, firma`.

## foto
`id, pid (pratica o sopralluogo), step ('prima'|…|'sopralluogo'), label, data (immagine), ts`

## conferimenti (DDT di conferimento RAEE)
`id, num ('C1/2026'), data, ora, created, tr{nome, piva, albo, targa}, dest{nome, ind, aut}, cer, raggr, note, items[{pid, cliente, comune, marca, modello, matr, anno, peso, alim, ddt}], pesoTot`

Magazzino = pratiche con `ddtNum`, senza `noRitiro`, senza `conf`, non annullate.

## chat
`cid (= clienteId), tec[] (tecnici partecipanti), n, created, last{t, tipo, a, ts}`

## msg
`id, cid, a (autore id | 'sys'), r (ruolo autore), e (email), ts, tipo ('testo'|'img'|'video'|'file'|'audio'|'sys'), t (testo), asset/d (file), nome, size, rq{id, n, t} (citazione), del (eliminato)`

## letture (per utente)
`{ [clienteId]: timestamp ultima lettura }`

## config (impostazioni)
`rs, ind, piva, cciaa, rt, tel, sm_nome, sm_ind, sm_aut, cer, raggr, ddtNext, mag_ind, confNext, tr_nome, tr_piva, tr_albo, tr_targa, costoOra, kmCosto, ggPag, firmaRT, firmaTit, listino{committente:{tipo: €}}, commMail{committente: email}`

## assenze
`id, tecnico, tipo ('Ferie'|'Malattia'|'Permesso'|'Formazione'|'Altro'), dal, al, note`

## tecnici (campo aggiunto)
`zone` — sigle di provincia separate da virgola (es. "LT, RM")

## pratiche (campi aggiunti)
`importato` (nome file di importazione), `invii[]{doc ('dico'|'ddt'|'foto'|'rapp'), canale, a, ts, da}`

## preventivi (campo aggiunto)
`invii[]` come sopra

## promemoria (per utente: data/users/{uid}/promemoria)
`items[]{id, t, ts, link (id pratica), fatto}`

## clienti (campo aggiunto)
`codice` — CL-00001, progressivo assegnato dal server (contatore `counters/codcli`), non modificabile. `cf`, `tel`, `email` salvati cifrati nel database (prefisso `enc1:`), restituiti in chiaro dalle API.

## pratiche — categoria sopralluogo
`categoria: 'sopralluogo'`, `soprId` (scheda creata alla chiusura). Dati dello step in `dati.sp_*`: v_marca, v_modello, v_anno, v_alim, pos, fumi, gas, cond, ele, esito ('ok'|'adeg'|'no'), tipo, kw, ore, extra, note.

## posizioni
`clienti.pos`, `pratiche.pos` = `{lat, lon}`; `config.sedePos` e `tecnici.partenza` = testo (coordinate o link Google Maps).

## pratiche.tempi[] (inizio e fine lavoro)
`{id, tec, in (ms), out (ms|assente se in corso), da, gps{lat, lon, acc}}`
