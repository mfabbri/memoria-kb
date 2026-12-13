# Focus operativo Me.Mo.Ri.A — 2026-12-13

<!-- memoria-g8-delivery-20261213: begin -->
## Obiettivo di consegna G8 — autonomia offline, 2026-12-13

Su richiesta dell'utente, il collaudo Windows del resume è positivo: 7 query,
3 fonti, 9170 byte compilati, zero invocazioni AI e zero richieste. G3/G4
risolti per il resume deterministico, costo delle attività AI ancora da misurare.
Il prossimo lavoro è l'obiettivo G8 nel delivery plan, autorizzato per solo
sviluppo offline fino al gate finale. Default Luna/low, una sessione, zero
worker; nessuna escalation automatica. `./memoria-start.ps1` verifica e avvia
solo se necessario; niente live, acquisizione, review o scrittura canonica.
Il risultato richiesto è un executor CLI discovery verificato su fixture.
R2b resta non autorizzato live e R1 non va ripetuto. Non aprire altri task.

Esito tranche: `memoria sources campaign-preview` implementata con output JSON
puro, 7 query, 3 fonti e gate non autorizzato. `campaign-run` verifica binding
approval/piano, scadenza, diritti e path esterno, poi resta fail-closed perché
nessuna route dimostra enforcement HTTP/byte/deadline. Atlante e Storia e
Memoria sono bloccate; memorie_locali resta bloccata fino a route e diritti
verificati. Test CLI offline mirati aggiunti; non è una campagna eseguibile né
una tranche discovery completa. Prossimo gate: sviluppo autorizzato del
trasporto comune controllabile e fixture end-to-end, mantenendo le fonti
incompatibili bloccate.
<!-- memoria-g8-delivery-20261213: end -->

<!-- memoria-deterministic-resume-20261213: begin -->
## Correzione orchestrazione G3/G4 — 2026-12-13

Avvio ordinario deterministico: `./memoria-start.ps1`. Nessun avvio Codex per
selezionare R2b. La proposta R2b è compilata e verificata in
`../planning/r2b-campaign-plan.json`, con input dichiarati e gate fail-closed;
se manca il contratto o i riferimenti divergono, il launcher si ferma.
Il piano R2b è preparato offline, ma non autorizzato né eseguibile live finché
non sono verificati G8, diritti e consenso. Non cambiare R1/R2 nel planner,
non riaprire review R1; nessuna promozione. Audit delle sessioni storiche con
`./memoria-status.ps1 -Diagnosis`, nessun nuovo turno LLM. Task AI espliciti
con `-Task` e monitor esistente; budget cooperativo non garantisce il limite.
Questo blocco prevale sui precedenti riferimenti all'avvio AgentOps generico.
<!-- memoria-deterministic-resume-20261213: end -->

<!-- memoria-r2-progress-20261213: begin -->
## Stato operativo vigente — 2026-12-13 (R2b, proposta non autorizzata)

Questo blocco prevale sugli snapshot precedenti, incluso il blocco AgentOps v2.5
sulla review R1. Research Mode resta il default. Il planner locale ha chiuso
`r1-istoreco-human-review-20261213` con `completed/passed` e R2 e' il prossimo
candidato non selezionato. Due `accept_candidate` nel wizard CLI, con hash dei
manifest e dei claim conformi secondo i controlli dell'operatore; nessuna
promozione, risoluzione di identita' o scrittura canonica. Non ripetere R1;
feedback o rinvio motivato R1 restano aperti, separati dal piano R2.

R2a: ricognizione preliminare completata; conteggio dei SourceDocument unici,
duplicati, copertura testuale e review per fonte non ancora determinati. Non
ripetere le esplorazioni manuali di directory. La baseline, la proposta R2b e
i gap misurati G1-G8 sono nella `roadmap/03-research-delivery-roadmap.md`.
Prossima azione: preparare un piano bounded R2b con query finite, gate, budget,
ledger e condizioni di arresto; chiedere approvazione specifica prima della
rete. R2c acquisizione e R2d retrieval/review sono passaggi distinti.

Operazioni archivistiche solo tramite `./memoria.ps1` o launcher `memoria`;
provider locale (`$env:MEMORIA_WORKSPACE_PROVIDER = 'local'`), run esterni al
repository. ChatGPT per strategia e pertinenza; Codex solo per gap reale e
intervento tecnico autorizzato. AgentOps v2.5 consolidato in `9998749`, routing
e monitor verificati ma budget startup superato. Nessun nuovo hardening,
OCR, pCloud o golden run automatici. Nessun consenso implicito nel planner.
<!-- memoria-r2-progress-20261213: end -->

<!-- memoria-agentops-v2.5-20261213: begin -->
## Handoff R1 — 2026-12-13 (precedenza sullo snapshot seguente)

L'operatore ha riportato due decisioni umane `accept_candidate` completate dal
wizard CLI per `istoreco-r1-human-review-20261213`: direzione ospedale e attivita'
infermeria. Per l'infermeria, il primo tentativo si e' arrestato con WinError 5
leggendo il candidato della direzione ospedale; dopo la correzione del percorso,
l'operatore ha riportato la receipt `receipt-attivita-infermeria.json` come
completata. La receipt della direzione e' `receipt-direzione-ospedale.json`.
Non ripetere le review. Nessuna promozione, risoluzione di identita' o modifica
canonica e' stata eseguita. La nota registra esiti riportati, senza nuova
validazione degli hash o chiusura del planner. Il testo sottostante che dice
che le receipt restano da creare e' uno snapshot precedente.

Verificare il DoD R1 residuo (feedback o rinvio motivato, esito persistito) con
la CLI esistente; nessun accesso raw in sostituzione della CLI. Se il data root
non e' accessibile da Codex, consegnare il comando all'operatore e fermarsi.
R2 solo piano bounded su fonti territoriali, da autorizzare separatamente;
nessun avvio live implicito. OCR/pCloud sospesi, nessun altro hardening automatico.
<!-- memoria-agentops-v2.5-20261213: end -->


<!-- memoria-roadmap-source-first-20261212: begin -->
## Direzione operativa vigente — 2026-12-12 (source-first)

Decisione utente: usare la capacita' gia' costruita per far crescere la conoscenza
storica. Il presente blocco prevale sugli snapshot sottostanti e sul candidato
tecnico non selezionato del planner del 4 dicembre. Nessuna ricerca o review e'
autorizzata dalla sola modifica di roadmap. MVP T29-T33 chiuso; OCR T41 e
pCloud T27/T28 sospesi; no nuova golden run o refactor generalizzato.

**Research Mode e' il default** per lavoro guidato dalla roadmap: domanda reale,
corpus interno e fonti online autorizzate, documento identificabile, candidato
con provenance, confronto, review umana, feedback. Priorita' alle fonti
specialistiche territoriali e al materiale gia' digitalizzato con testo.
**Development Mode** solo su richiesta tecnica esplicita o gap riproducibile
che blocca un caso reale: comportamento launcher, fixture offline, gate mirato,
ritorno al caso originario. Nessun hardening sostitutivo di una review mancante.

Stato documentato al 4 dicembre (da verificare sul data root): PDF Istoreco
`bibliography:istoreco_cne:089fef101b4c282b1290` registrato, 82 pagine con testo,
review contenuti partial; Gerolamo Andreoli non equivale a Dino; qualificazione
editoriale aperta. Decisione di acquisizione scade 2026-12-13 23:59 Europe/Rome;
verificare preflight/scadenza per operazioni che la riusano, senza retrodatare.
Il catalogo della sessione 3 dicembre aveva 14 documenti e zero claim; non
estendere il dato a tutti gli store. T100: 31 opere, 5 edizioni candidate nel
follow-up, zero integrali verificati nella coorte. Confronto multi-fonte e
feedback verificati su fixture; non sono nuova evidenza storica.

### Raccordo con la sessione del 5 dicembre — riletto 2026-12-13

Il bersaglio R1 è stato scelto dall'utente, Gerolamo Andreoli e il piccolo
ospedale di Case Cattalini di Civago. L'utente ha confermato in chat la
lettura del passaggio a pagina PDF 13, stampata 7, offset 44719–44937.
Il testo attribuisce la direzione ad Andreoli insieme a Pasquale Marconi
e riferisce all'estate 1944 l'attività di un'infermeria nella località.
Data di assunzione della direzione e rapporto fra le strutture restano aperti.
La conferma in chat è documentata; la receipt formale di review resta da creare.

Il seguito ha individuato in SBN il contributo di Pietro Alberghi, 1977,
pp. 21–60, con copie in biblioteca. Le ricerche registrate non hanno individuato
una copia digitale consultabile. Cinque query Internet Archive completate
hanno zero risultati; tre richieste Google Books hanno esito indeterminato
per HTTP 429. Le pagine richieste restano da esaminare.
Provenance e locator dei run sono nella sezione di seguito del playbook
`playbooks/online-source-research-review.md`.

Il parere architetturale ha motivato l'arresto delle prove live ripetitive
e cinque incrementi tecnici autorizzati, ora completed/passed nel planner.
Ricerca varianti e routing multi-snapshot sono verificati su fixture,
con 41 test e 15 subtest registrati nella sessione. R1 resta il prossimo
candidato operativo, receipt reale o rinvio motivato della review.
La lettura odierna verifica i report salvati e aggiorna la documentazione;
lo stato operativo del catalogo reale richiede una verifica distinta.

Ordine proposto e approvato nella direzione, non selezione automatica:

1. R1/P0: chiudere o motivare il rinvio della review Istoreco; bersaglio scelto
   dallo storico, citazione e riconciliazione se pertinente, receipt reale.
2. R2/P0: primo corpus di 10 documenti utili, diritti e integrita' verificati;
   priorita' istituti locali e fonti testuali. Target di discovery 50 non bloccante.
3. R3/P1: cinque profili Purocielo su 57 seed, scelti per lacune e varietà;
   ricerca interna/esterna, dossier, review, feedback e esito per profilo.
4. R4/P1: relazioni candidate persone/luoghi/eventi/formazioni/documenti con
   ID, conflitti, attribuzione e review; nessun merge automatico.
5. R5/P1: semplificare workflow dello storico solo su attrito misurato;
   riusare launcher, nessuna GUI general-purpose ora.
6. R6/P1: mantenere focus/summary/playbook coerenti, audit costi e risultati.

I dettagli, gate e KPI sono in `roadmap/03-research-delivery-roadmap.md`.
Il piano dichiarativo `../planning/research-delivery-plan.json` e' backlog
orientativo, non stato di lavoro. `current-work.json` conserva le sessioni reali;
non riscriverlo durante l'installazione. Se selected/in_progress verificare
coerenza con il focus prima di riprendere; se completed/recalculate, proporre R1
(o blocker documentato e R2 da autorizzare). Nessun task avviato automaticamente.

### Confine di autorizzazione

Autorizzazione preventiva a una campagna circoscritta e' il modello desiderato:
fonte, query/attempt o regola finita, operazioni, budget, deadline, stop e output
esterni. Richiede consenso e compatibilita' con i gate esistenti; non abilita
fetch/download extra, aggiramento di termini/SPID o review automatica. Conservare
l'eccezione API pubbliche del 29 novembre nel suo scope originale. Tutte le
review storiche e le scritture canoniche restano decisioni distinte ed esplicite.

---

## Snapshot precedenti (storico, non priorita' attiva)
<!-- memoria-roadmap-source-first-20261212: end -->


## Ricerca offline nei cataloghi raccolti — 2026-12-05

Cinque incrementi autorizzati attuano il parere dell'architetto.
Lo stop 429 Archive copre ora anche il passaggio dalla ricerca ai metadata
e l'arresto fra due letture di metadata, conservando l'esito alla ripresa.
catalog-query cerca nelle varianti di titolo e conserva le asserzioni
originali, le copie e le divergenze.

bibliography route accetta catalog_paths per interrogare più snapshot
discovery in una sola richiesta. Conserva gli snapshot separati con percorso,
digest e hash dei byte. Ogni risultato riporta valore trovato, scheda
d'origine e istituzioni associate. Il singolo catalog_path resta supportato.
La normalizzazione dei report SBN grezzi resta una capacità distinta.

La prova dal launcher su due snapshot sintetici trova la variante presente
solo nel secondo. Restituisce una edizione con due holdings e conflitto
sul titolo, con la scheda che attesta la variante. Ripetizione byte-identica
e hash degli input invariati. Evidenza in
`.tmp-tests/catalog-federation-launcher-h32csfc5/`, fuori Git.

La ricerca Alberghi resta al punto documentale già registrato.
Le pagine 21-60 attendono una copia consultabile. La lettura Istoreco
è confermata in chat e la receipt formale resta da creare.
La selezione delle prossime feature richiede un nuovo gap dimostrato.
Gate complessivo, 41 test e 15 subtest passati su fixture offline.
Inclusi i contratti preview/campaign, i runner precedenti, lo stop 429,
le varianti, i cataloghi legacy e il routing dal launcher. Ruff mirato
e git diff --check passati. Schema e routing del planner validati.

## Ricerca autonoma per titolo e seguito Alberghi — 2026-12-05

Su richiesta utente, il launcher espone google-books-search e
archive-title-search senza report Open Library. I comandi riusano
trasporti e normalizzazione esistenti, con budget, ledger/cache SQLite,
hash e resume. Internet Archive consente fino a due letture di metadata
per titoli corrispondenti. L'esito incompleto produce exit code 2.
Un HTTP 429 arresta le query successive del run.

L'utente ha scelto Gerolamo Andreoli e Case Cattalini e ha confermato
in chat la lettura del passaggio Istoreco. La receipt formale di review
resta da creare. La data di assunzione della direzione e il rapporto
fra infermeria e ospedale restano aperti.

SBN ha individuato Pietro Alberghi, Civago e il territorio circostante
durante la Resistenza, 1977, pp. 21-60, record IT\\ICCU\\MOD\\1409117.
Il volume collettivo di 98 pagine presenta varianti in Emilia e in Italia.
Le successive ricerche Open Library e BnF sono senza record per le query
registrate. Nuovo run esterno alberghi-autonomous-title-search-20261205,
cinque ricerche Internet Archive completate con zero risultati.
Tre richieste Google Books hanno ricevuto HTTP 429, esito indeterminato.
Il controllo di arresto al primo 429 è stato aggiunto dopo questo attempt.
Nessuna copia consultabile individuata, pagine 21-60 ancora da esaminare.
Gate tecnico, 18 test e 8 subtest passati su fixture offline, inclusi
resume, lock concorrente, cache alterata, interruzione, arresto al 429,
budget e invocazioni dei due comandi dal launcher. I test includono
compatibilità con i runner precedenti. Riprese reali con ledger byte-identici.
Ruff sui file nuovi verde, I001/UP035 preesistenti nella CLI.

## Confronto visibile nella memoria e nel feedback — 2026-12-05

Su fixture offline, `memoria review memory-view` conserva il confronto
completo della receipt nel JSON, accanto alla decisione che lo documenta.
Il Markdown della vista e quello di `memoria feedback actions` mostrano
entrambe le osservazioni, fonte, SourceDocument, metodo, confidence,
stato di revisione, estratto e riferimento hash-bound alla preview.
I locator bibliografici compaiono sulle osservazioni che li riportano.
Il caso con due date candidate conserva una sola decisione. L'indipendenza
delle fonti resta `unassessed` e la revisione dell'identità `unreviewed`.
Il launcher ha riusato il JSON del feedback pregresso byte per byte.
Receipt e catalogo sintetici sono rimasti invariati.

La review Istoreco resta `partial` in attesa del bersaglio umano.
Il collegamento fra ripristino e indice resta un candidato da rivalutare
in presenza di un impedimento operativo dimostrato.

## Sintesi della sessione e priorita confermata — 2026-12-04

Il parere dell architetto conferma l allineamento al contratto source-first.
I sedici incrementi su conservazione, archivi, ripristino e indice hanno chiuso
la dipendenza operativa del dossier da input temporanei. La priorita successiva
e avanzare nel percorso documento identificabile, nuovo candidato, confronto,
review umana e feedback. Il collegamento automatico ripristino-indice resta
backlog ergonomico, da anticipare davanti a un impedimento operativo dimostrato.

Il launcher completa ora su fixture il percorso citation-packet,
citation-prepare, claims-reconcile, claims-preview con reconciliation,
claims-wizard e feedback actions. Le proposte esplicite restano unreviewed.
La riconciliazione confronta valori letterali per ID soggetto e campo esatti,
conserva divergenze e provenance e mantiene l indipendenza delle fonti
unassessed. Le sessioni interattive con reviewer fixture e needs_more_evidence
sono prove tecniche su dati sintetici. I gate registrati sono descritti nelle
sezioni seguenti; le suite successive includono controlli gia eseguiti.

Sul caso reale Istoreco il PDF e registrato come SourceDocument
`bibliography:istoreco_cne:089fef101b4c282b1290`, unreviewed. Il run esterno
`risultati/runs/istoreco-dossier-catalog-20261204/` conserva indice e report di
consultazione per `istoreco-cne-pdf-2020`. L archivio di lavoro e
`risultati/runs/istoreco-archive-restore-20261204/restored/decision-archive.json`.
La decisione originaria conserva la scadenza del 13 dicembre 2026 e il preflight
la ricontrolla a ogni uso. La review contenuti resta partial, in attesa del
bersaglio umano. Il passaggio disponibile nomina Gerolamo Andreoli; il legame
con Dino resta privo di riscontro. Qualificazione editoriale ancora aperta.

Il 4 dicembre, la priorità tecnica successiva era esporre
`candidate_reconciliation` nelle viste di memoria e nel feedback leggibile.
L'esito della verifica sui consumer è riportato nella sezione di apertura.

## Candidati bibliografici confrontati con altre fonti — 2026-12-04

Quattro incrementi autorizzati verificano su fixture il gap multi-input,
aggiungono review claims-reconcile, integrano il contesto nella review e
conservano il confronto nel feedback. Le preview singole funzionano; la
fusione diretta in un set bibliografico viene rifiutata dal binding originario.
La nuova preview conserva gli input separati e raggruppa osservazioni per
profile_id e campo esatti. Mantiene citazioni, locator bibliografici, metodi,
confidence e riferimenti ai report. Catalogo e attribuzione di fonte sono
ricontrollati. Diagnostiche citazioni opzionali conservate e riverificate.

Esiti lessicali single_candidate, same_value e different_values. Le copie
identiche dello stesso claim conservano riferimenti multipli e contano una
volta; ID uguali con contenuti diversi vengono rifiutati. Omonimi con ID
distinti restano separati. Indipendenza delle fonti unassessed, identita e
contenuti unreviewed. Il confronto mantiene le differenze per la review umana.

claims-preview --reconciliation genera manifest v1.5. Il wizard mostra anche
valore ed evidenza degli altri candidati e rigenera il confronto alla conferma.
La receipt e il feedback conservano entrambe le osservazioni. Restano supportati
i manifest v1.1-v1.4. La richiesta e copiata byte per byte nell output.

13 nuovi test e 63 di compatibilita, con 102 subtest complessivi, passati su
fixture offline. Inclusi quote diagnostics e claim selection in v1.5, fonte o
soggetto incoerenti, peer alterato alla conferma, copia richiesta riapribile,
concordanze, divergenze, omonimi e duplicati. Ruff mirato verde; I001/UP035 CLI
preesistenti. Verificato launcher in terminale su fixture Mario Rossi con due
date proposte, reviewer fixture, decisione di test needs_more_evidence e una
azione di feedback offline, execution_allowed=false, catalogo byte-identico.
Percorsi sintetici in .tmp-tests/reconciliation-launcher-demo.json, fuori Git.

Nessuna nuova ricerca, review reale o modifica canonica. Review Istoreco
partial e bersaglio umano atteso. Prossimo candidato tecnico non selezionato,
esporre il nuovo contesto di confronto nelle viste di memoria e nel feedback
leggibile, verificando prima i consumer esistenti.


## Dalla citazione al nuovo candidato e feedback su fixture — 2026-12-04

Su richiesta utente dopo parere architetto, quattro incrementi verificano il
gap su fixture, aggiungono review citation-prepare, integrano la riverifica
nella review e dimostrano il seguito wizard/feedback offline. Filone archivi
concluso; il collegamento ripristino-indice resta backlog ergonomico.

Le fixture del launcher mostrano che citation-packet e disponibile, claims-build
richiede un report e claims-preview un candidato gia preparato. L estrattore
esistente mantiene il gate claim_eligible. Il nuovo raccordo riceve soggetto
per ID esatto, nome, campo, valore, confidence e una sola citazione. Controlla
presenza letterale di nome/valore, riusa il packet e il modello EvidenceClaim,
produce CandidateEvidenceClaimSet e preview standard. La proposta e copiata
byte per byte nell output. Il suo originale di lavoro puo essere rimosso.
Claim, citazione, locator, hash originale e soggetto restano legati e unreviewed.
La presenza letterale controlla i termini. Pertinenza dell asserzione e identita
restano soggette alla review umana. Omonimi con ID distinti restano distinti.

15 test nuovi e 62 di compatibilita, con 73 subtest complessivi, passati su
fixture offline. Inclusi proposta/candidato alterati, citazione discordante,
originale cambiato alla conferma, copia proposta riapribile, retry, catalogo
byte-identico e feedback con citazione conservata. Ruff mirato verde;
I001/UP035 della CLI preesistenti. Verificato launcher in terminale interattivo
su candidato sintetico Mario Rossi, reviewer fixture, decisione di test
needs_more_evidence e feedback actions con una azione, execution_allowed=false.
Percorsi della fixture in .tmp-tests/citation-launcher-demo.json, fuori da Git.

Nessuna nuova ricerca, review reale o modifica canonica. Review Istoreco partial,
bersaglio umano ancora atteso. Prossimo candidato tecnico non selezionato,
verificare su fixture l integrazione dei nuovi candidati bibliografici nella
riconciliazione con candidati di altre fonti, mantenendo soggetti per ID esatto.


## Dossier selezionabili per asset_id — 2026-12-04

Quattro incrementi completano registrazione verificata in indice SQLite
dedicato, elenco/dettaglio per asset_id esatto, selezione nei consumer e
prova reale Istoreco. dossier-register conserva digest archivio e decisione,
asset_id, titolo, fonte e percorso. Retry identico e concorrenza producono una
voce. dossier-list espone snapshot registrati e disponibilita dell envelope.
dossier-show rilegge l archivio completo e presenta nota, revisore dichiarato,
scadenza, domande e record indipendenti. Preflight e acquire-pdf accettano
asset-id con dossier-catalog. Piu corrispondenze richiedono archive-sha256
esplicito. La selezione ricalcola il dossier e verifica i metadati registrati.

13 nuovi test e 54 di compatibilita, con 10 subtest complessivi, passati su
fixture offline. Coperti retry, concorrenza, ricerca esatta, ambiguita fra
rinvio e autorizzazione, metadata e input alterati, percorsi mancanti,
scadenza, preview/apply/retry e conservazione dei byte nelle letture.
Ruff mirato verde, CLI I001/UP035 preesistenti. Nel run esterno
risultati/runs/istoreco-dossier-catalog-20261204/ sono conservati dossiers.sqlite,
registration.json, list.json, detail.json e preflight.json. Registrato il solo
archivio ripristinato 958ef90adc55750bf7b1954e78506056db705098f7bcddde1494bdd85ac7b997
per asset istoreco-cne-pdf-2020. Elenco una voce, dettaglio quattro domande e
confronto SBN conservato; preflight per asset ready_for_preview, applied=false.
Hash di indice e wrapper invariati dopo elenco/dettaglio/preflight.
Nessuna nuova ricerca, decisione o acquisizione reale apply. Review contenuti
Istoreco partial in attesa di bersaglio umano. L indice contiene archivi
registrati esplicitamente e le copie multiple richiedono il digest scelto.
Prossimo candidato funzionale non selezionato, collegare ripristino e
registrazione nell indice per gestire riferimenti divenuti mancanti.


## Archivi riaperti dopo trasporto — 2026-12-04

Quattro incrementi completano check del pacchetto trasportato, ripristino in
nuova directory persistente, opzione restore-dir dei consumer e prova reale.
decision-archive-check verifica esclusivamente copia e inventario locali.
decision-archive-restore riscrive percorsi di manifest e draft nelle copie,
verifica l handoff originario prima della pubblicazione e conserva receipt,
nota, revisore, scadenza e approval_id. Preflight e acquire-pdf possono usare
restore-dir esplicito, con retry sullo stesso archivio completato. Una
destinazione incompleta o associata a un altro digest viene rifiutata.

13 nuovi test e 41 di compatibilita, con 7 subtest, passati su fixture offline.
Coperti origine rimossa, secondo trasporto/ripristino, SBN e record indipendenti,
preview/apply/retry, scadenza, rinvio, riferimenti esterni e traversal.
Ruff mirato verde, CLI I001/UP035 preesistenti. Sul caso reale il pacchetto e
stato copiato nel run esterno risultati/runs/istoreco-archive-restore-20261204/.
package-check.json registra storage_verified su 9 file; restore-report.json
registra verified; preflight.json ready_for_preview, applied=false.
Usare restored/decision-archive.json per i consumer sulla copia ripristinata.
Digest nuovo archivio 958ef90adc55750bf7b1954e78506056db705098f7bcddde1494bdd85ac7b997,
legato al precedente 9ca6d6405721c1140a3ba3edcc6757d56630368e1c7efe0e0dfcdd5bc9120e27.
Confronti hash di wrapper e receipt originari prima/dopo e copia receipt passati.
Originali reali conservati, nessuna nuova ricerca, decisione o acquisizione apply.
La rimozione dell origine e provata sulle fixture. Review contenuti Istoreco
ancora partial e bersaglio umano atteso. Gli archivi di lavoro usano percorsi
assoluti e richiedono un nuovo ripristino a ogni spostamento. Trasporto fra
sistemi operativi con sintassi diversa ancora da verificare.
La successiva selezione per asset_id dal launcher e descritta nella sezione
di apertura.


## Ricevute pregresse consolidate — 2026-12-04

Quattro incrementi autorizzati completano creazione archivio dal launcher,
audit del binding originario, integrazione nei consumer e consolidamento reale
Istoreco. decision-archive conserva la ricevuta byte per byte e le dipendenze
in inputs/. decision-archive-audit ricostruisce l handoff sulle copie e verifica
il digest originario ripristinando in memoria i soli percorsi originali.
Preflight e acquire-pdf accettano decision-archive.json e conservano decisione,
revisore, nota, scadenza e approval_id originari. Rinvii e scadenze restano efficaci.

11 test nuovi e 30 di compatibilita, con 7 subtest, passati su fixture offline,
inclusi rimozione originali, SBN, record indipendenti, preview/apply e retry.
Ruff mirato verde, CLI I001/UP035 preesistenti. Archivio reale nel data root
esterno risultati/runs/istoreco-decision-archive-20261204/, con archive-report,
audit-report e preflight. Audit verified, preflight ready_for_preview,
applied=false. Receipt originale e copia SHA-256
3e8a6a51ef27d141cdf8a139a424223771911921d905eaa3a22602e86ee5e46e,
digest decisione f51709ca21196b9d30a1d783e6951f690ab36606df0e1351f01d27540f8f351e.
Per riusare l autorizzazione conservata usare il decision-archive.json del
nuovo run. Contenuti unreviewed e review Istoreco partial in attesa del bersaglio
umano. Originali reali conservati, nessuna nuova ricerca o acquisizione apply.
La successiva riapertura dopo trasporto e descritta nella sezione di apertura.


## Dossier persistenti dal launcher — 2026-12-04

Su richiesta utente dopo consultazione architetto, quattro incrementi
implementano preparazione persistente, audit inventario/hash, preparazione
automatica nel wizard e verifica nei consumer receipt. dossier-prepare conserva
tutte le dipendenze del manifest supportato, inclusi record indipendenti e SBN.
Il wizard crea copie accanto alla nuova receipt nel run scelto. Per dati reali
scegliere sempre il data root esterno. L inventario conserva provenance e hash.
Preflight, preview e apply sulle nuove receipt verificano le copie e funzionano
anche dopo rimozione degli originali temporanei. Gate su fixture offline.
La review Istoreco resta partial in attesa del bersaglio umano. La ricevuta
reale pregressa mantiene i riferimenti originari. Il consolidamento successivo
tramite archivio e descritto nella sezione di apertura.


## Retrieval Istoreco e review ancora aperta — 2026-12-03

Dopo la registrazione, il launcher ha eseguito retrieve-matches sui termini
Andreoli e Purocielo, con limite dieci e whole-word, nel solo PDF registrato.
Andreoli produce una occorrenza che nomina Gerolamo Andreoli; Purocielo zero.
La lettura della pagina PDF 13 (stampata 7) e citation-packet verificano
il passaggio agli offset 44719–44937, con attribuzione testuale a Daniela Morsia.
La scelta iniziale del bersaglio Dino Andreoli deriva dall'agente e dalla
lacuna pregressa. Il collegamento resta privo di riscontro. La review è
in_progress/partial, in attesa della scelta del bersaglio da parte dell'utente.
Nessuna decisione sui contenuti accettata. Artifact nel run esterno
`risultati/runs/istoreco-content-review-20261203/`.

La review architetturale ha indirizzato lo sviluppo verso il percorso
funzionale dossier → decisione umana → preflight → acquisizione, ora verificato
anche sul caso reale. Ulteriori ricerche catalografiche vanno motivate dalla
lacuna storica; nuovi sviluppi richiedono un gap osservabile del launcher.
La qualificazione editoriale resta aperta. Il dossier di autorizzazione
conserva inoltre riferimenti pregressi a input in `.tmp-tests/`, da consolidare
in storage persistente; originale registrato, indice e ricevuta sono esterni.
Procedura e limiti nel playbook online-source-research-review.

## PDF Istoreco registrato come documento non revisionato — 2026-12-03

Su richiesta esplicita, acquire-pdf --decision-receipt --apply ha riusato
l autorizzazione salvata e registrato il documento
`bibliography:istoreco_cne:089fef101b4c282b1290` nel catalogo reale.
Stato unreviewed, claim_eligible=false, 82 pagine con testo, indexed=true.
Il consumer receipt supporta ora apply esplicito dopo gli stessi controlli
di preflight; il backend di acquisizione e quello esistente. Preview resta
default. 16 test mirati passati, incluso retry su fixture already_registered.

Originale, text-index.json e acquisition-receipt.json sono nel data root
esterno `risultati/runs/istoreco-bibliographic-human-review-20261203/acquisition/`.
Il run padre conserva report apply, retrieval-check e manifest di sei hash.
Verificati riga SQLite, approval_id legato al digest della decisione e SHA-256
del PDF. Il retrieval del launcher passa la verifica originale/indice/receipt/
catalogo. Documenti da 13 a 14, zero claim nel catalogo.
Identita editoriale, crediti, estensione e link corrente restano irrisolti.
Prossimo candidato non selezionato: retrieval mirato e review umana dei
contenuti identificabili, con i gate del dominio.

## Review bibliografica reale Istoreco — 2026-12-03

Il launcher review-wizard ha salvato una decisione umana authorize dopo
CONFERMO esplicito, con revisore dichiarato, presa d atto delle lacune
su titolo/crediti/estensione/link corrente e scadenza 13 dicembre 2026
alle 23:59 Europe/Rome. Ricevuta nel data root esterno
`risultati/runs/istoreco-bibliographic-human-review-20261203/decision.json`.
Lo stesso run conserva preflight.json e acquisition-preview.json prodotti
con review-preflight e acquire-pdf --decision-receipt. Entrambi exit 0,
preflight ready_for_preview, preview applied=false, 82 pagine con testo.
Verificati digest della ricevuta e binding al PDF. La directory di
acquisizione e assente; l ID documento della preview e prospettico.
La registrazione resta allo stadio preview. Qualificazione editoriale,
identita/crediti/estensione e review dei contenuti restano aperte.

## T165–T166 decisione bibliografica guidata — 2026-12-03

Su richiesta utente dopo review architetto, il launcher completa il percorso
dal dossier alla decisione umana riutilizzabile. `bibliography review-wizard`
mostra asset, fonte, diritti, hash e lacune. Il revisore puo rinviare con una
motivazione oppure autorizzare il preciso asset con presa d atto delle lacune
e scadenza. La conferma esplicita ricalcola il dossier e pubblica una nuova
ricevuta atomica con manifest, handoff digest, nota e revisore dichiarato.
Annullamento ed EOF terminano senza receipt. Output preesistenti e collisioni
in concorrenza sono rifiutati.

`review-preflight --decision-receipt <file>` espone rinvio e nota oppure
verifica l autorizzazione. `acquire-pdf --decision-receipt <file> --database
<catalogo> --run-dir <dir>` usa la ricevuta direttamente per la preview.
Il consumer ricontrolla digest, dossier e scadenza e riusa acquire_pdf
esistente. I percorsi approval JSON pregressi restano supportati.
Il percorso receipt consente preview; apply conserva il proprio workflow.
Qualificazione editoriale e contenuti restano soggetti ai rispettivi gate.

36 test mirati passati, incluse sessioni stdin del launcher per entrambe
le decisioni e preview su database temporaneo byte-identico dopo il comando,
con directory di acquisizione assente. Coperti annullamento, EOF, scadenza,
manomissioni, dossier cambiato e collisioni di pubblicazione. Ruff verde sul
codice mirato, I001/UP035 della CLI presenti nella baseline HEAD.
Fixture sintetiche, nessuna nuova ricerca live o decisione storica reale.
Il revisore e dichiarato e non autenticato; gli hash verificano integrita e
binding, senza firma digitale. Guida nel playbook online-source-research-review.
Prossimo candidato storico non avviato: percorso reale con lo storico sul
dossier Istoreco. Identita, crediti ed estensione restano irrisolti.

## T162–T164 Catalogue general BnF — 2026-12-03

Su richiesta dei prossimi tre incrementi, selezionato il catalogo nazionale
BnF come ulteriore fonte bibliotecaria. T162 usa la query SRU
`bib.title all "Dizionario Resistenza Emilia"`, T163 usa
`bib.title all "Dizionario Resistenza" and bib.anywhere all "Istoreco"`.
Una richiesta per run, massimo dieci schede, timeout 20s, zero retry.
Entrambe completate con zero risultati. Gli esiti riguardano le query.

Il launcher dispone ora di `bibliography bnf-search` e `bnf-audit`, fonte
`bnf_catalogue` nel registry con profilo/strategia/result/detail distinti.
Ledger esclusivo prima dell invio, XML bounded e hash-bound, errori SRU
separati da zero risultati, recupero report offline e stop sui run interrotti.
T164 verifica config, ledger, URL, XML, report e packet Istoreco ricalcolato.
28 test mirati BnF/SBN passati, inclusi percorsi positivi sintetici dal
launcher. Ruff verde sul nuovo codice; I001/UP035 della CLI presenti anche
nella baseline HEAD. Verificati 20 hash e digest degli audit.
Run nel data root esterno `risultati/runs/t162-bnf-istoreco-20261203/`,
`t163-bnf-istoreco-20261203/` e `t164-bnf-istoreco-20261203/`.
Identita dell edizione, estensione e crediti restano irrisolti.
Nessuna review, claim o acquisizione di opere. Prossimo candidato non
selezionato: catalogo territoriale emiliano con interfaccia documentata,
oppure scheda editoriale indipendente fornita dallo storico.

## T159–T161 ricerca indipendente e audit — 2026-12-03

T159 ricerca Open Library col titolo PDF esatto
`Dizionario della Resistenza nell'Emilia nord-occidentale`, nuovo attempt
dopo il timeout storico T140. T160 usa la variante istituzionale
`Dizionario della Resistenza nell’Emilia occidentale`. Una richiesta per
run, una pagina, massimo 25 record, timeout 20s. Entrambi completati con
un solo record, `/works/OL16795802W`, dal titolo
`il cielo è sempre più blu saggistica`, diverso dai titoli target.

T161 esegue independent-catalog-audit su T159 e review-handoff col
confronto SBN T158. I due comandi terminano con exit 0. L audit conserva
`different_title` e `work_level_unreconciled`. Verificati config, query,
limite, ledger SQLite, cache, report e digest. Handoff e audit sono artifact
distinti. Conservati 19 SHA-256 e ledger-verification.json. Run esterni
`risultati/runs/t159-istoreco-openlibrary-pdf-20261203/`,
`risultati/runs/t160-istoreco-openlibrary-page-20261203/` e
`risultati/runs/t161-istoreco-independent-review-20261203/`.
Identita dell edizione irrisolta, crediti ed estensione indipendenti mancanti.
Nessuna review storica o claim. Prossimo candidato non selezionato:
ricerca in un ulteriore catalogo bibliotecario con piano specifico o scheda
editoriale indipendente fornita dallo storico.

## Ricerca catalografica mirata T158 — 2026-12-03

Su autorizzazione utente, query SBN CCL `ti="Dizionario Resistenza Emilia"`
sui termini comuni delle varianti Istoreco, opac.sbn.it:2100/nopac.
Budget una Search, massimo dieci Present dagli indici 0–9, timeout 30s,
zero retry. Esito completato con zero risultati e nessuna Present.
Search, ispezione e confronto offline dal launcher terminano con exit 0.
Ledger con un attempt, binding config/report e sette SHA-256 verificati.
Piano, ledger, report e manifest di integrita nel data root esterno
`risultati/runs/t158-istoreco-targeted-sbn-20261203/`.
L esito riguarda la query eseguita; identita dell edizione, crediti ed
estensione restano irrisolti. Nessuna review o claim. Prossimo candidato
non selezionato: ricerca in catalogo indipendente con piano specifico
oppure scheda editoriale fornita dallo storico.

## T156a, T156b e T157 completati — 2026-12-03

Su richiesta dei prossimi tre incrementi, due nuovi run SBN hanno letto
rispettivamente gli indici 20–29 (dieci schede) e 30–36 (sette schede).
Ciascuno usa una Search, query `ti="Dizionario della Resistenza"`, timeout
30 secondi e zero retry. Il launcher e le ispezioni offline passano con
exit code 0, indici e SHA-256 verificati. Run esterni
`risultati/runs/t156a-z3950-20-29-20261203/` e
`risultati/runs/t156b-z3950-30-36-20261203/`.

T157 verifica quattro run incluso T152 e T155e e confronta 37 righe col
packet Istoreco ricalcolato. Zero candidati per titolo, tutti gli indici
0–36 osservati, zero conflitti allo stesso indice. Lo stesso identificativo
`IT\ICCU\BVE\0470062` compare agli indici 9 (T152) e 10 (T155e).
`same_result_set_verified=false`: la completezza di un unico result set
resta irrisolta. Identita dell edizione e qualificazione del PDF restano
irrisolte, zero monografie integrali qualificate. Report nel run esterno
`risultati/runs/t157-sbn-istoreco-compare-20261203/`.
Il primo output offline ha incontrato un errore cp1252, risolto impostando
stdout UTF-8 e ripetendo il solo comando offline. Nessuna review o claim.
Prossimo candidato non selezionato: ricerca catalografica mirata da definire
per l edizione Istoreco oppure scheda indipendente con crediti ed estensione.

## T155e eseguito e verificato — 2026-12-03

Autorizzato dall utente anche senza conferma esterna del ripristino. Una sola
Search su opac.sbn.it:2100/nopac, query `ti="Dizionario della Resistenza"`,
37 risultati, dieci schede lette agli indici 10–19, zero retry. Search e
`z3950-inspect` dal launcher terminano con exit code 0. Config, ledger,
indici e hash verificati offline. Artifact nel data root esterno
`risultati/runs/t155e-z3950-offset-20261130/`. T155 completato.
Le schede restano unreviewed e claim_eligible=false. Prossimo candidato
non selezionato: confronto offline col packet Istoreco. I run distinti
non attestano la stabilita del result set o la copertura cumulativa.

## Quattro capacita' bibliografiche offline — 2026-11-30

Il launcher verifica un inventario di piu' run SBN (`z3950-coverage`) e
confronta offline le schede verificate col packet Istoreco
(`z3950-runs-compare`). Riporta indici non letti e conflitti, mantenendo
`same_result_set_verified=false` per ricerche distinte. Una scheda testuale
fornita dallo storico puo' essere ispezionata con digest e provenance
(`independent-edition-record`) e inclusa in `review-handoff`. `route` accetta
un manifest di corpus su file con SHA-256 nell'output. Fixture del launcher
verificano i quattro percorsi. Nessuna scheda Istoreco pertinente e' stata
fornita, nessuna nuova ricerca SBN e' stata inviata, nessuna review o claim
e' stata accettata. T155e resta condizionato al ripristino di Search.

## Integrazioni del launcher — 2026-11-30

`bibliography route` puo' usare un corpus esplicito di receipt per restituire
piu' passaggi verificati, con locator e segnalazione del limite. `review
claims-preview` associa un packet di citazioni bibliografiche verificate a un
claim selezionato e il wizard lo mostra al reviewer. `bibliography
review-handoff` puo' includere le schede SBN ricalcolate dal confronto, con
identificativi, campi attribuiti e conteggio delle schede non lette. Le tre
capacita' passano fixture offline dal launcher. Nessun claim accettato,
SourceDocument creato o profilo canonico modificato.

T155e resta pianificato con una Search, al massimo dieci Present, indici
10–19 e query `ti="Dizionario della Resistenza"`. Una verifica delle pagine
ufficiali ICCU non ha confermato il ripristino di Z39.50 Search dopo i
timeout documentati. Nessun nuovo attempt e' stato inviato.

## Estensione bibliografica progettata — 2026-11-29

T155 (bloccato sul Search SBN): il launcher accetta `start_index`
0–100 e legge un intervallo di massimo dieci schede con indici assoluti;
config, ledger e report vincolano l'offset. Test offline verdi. Due run
distinti, pianificati per gli indici 10–19 e la query
`ti="Dizionario della Resistenza"`, sono terminati per timeout a 15 e 30
secondi, senza record restituiti; nessun retry sullo stesso run. Artefatti
esterni `t155-z3950-offset-20261130/` e `t155b-z3950-offset-20261130/`.
T156–T157 non sono stati selezionati: mancano ancora 27 record da leggere
prima di dichiarare la copertura del result set. `max_requests=1` limita
l'operazione Search; ogni scheda puo' richiedere un'operazione Present,
limitata da `max_records` (massimo 10). Il CLI ora segnala status failed con
exit code 2. Nessun nuovo accesso automatico.
Una ripresa autorizzata ha verificato che le porte 2100 e 3950 accettano
connessioni TCP. Un tentativo Z39.50 su 3950 e' scaduto; un ultimo tentativo
diagnostico su 2100 (una scheda, indice 10) ha superato l'inizializzazione
ma e' scaduto nella fase `search`. Run esterni
`t155c-z3950-offset-20261130/` e `t155d-z3950-diagnostic-20261130/`.
Il blocco riguarda la risposta alla query, non prova assenza di schede.
Per avanzare subito serve una scheda indipendente dell'edizione Istoreco
fornita dallo storico; altrimenti attendere il ripristino della risposta SBN
e pianificare un nuovo attempt. Nessun claim, SourceDocument o review.

T154: `memoria bibliography z3950-istoreco-compare` confronta offline il
titolo proprio delle schede SBN ispezionate con i titoli PDF e pagina
istituzionale del packet Istoreco, ricalcolato e vincolato ai sorgenti.
Sul run T152: 10 schede confrontate, 0 candidati per titolo, 27 schede non
lette. `no_title_candidate_in_inspected_subset` non significa assenza in SBN.
Il report esterno conserva titoli, crediti e descrizioni fisiche attribuite;
identita' dell'edizione e completezza restano irrisolte, zero monografie
integrali qualificate, nessun claim o review. Prossimo candidato non
selezionato: ricerca mirata o lettura bounded dei record residui solo con
fonte, query e budget espliciti, oppure scheda indipendente fornita dallo
storico.

T153: `memoria bibliography z3950-inspect` verifica offline config, ledger,
report, indici e hash dei record T152 e produce campi editoriali con numero
di riga: titolo proprio, edizione, pubblicazione, descrizione fisica, nomi e
codice identificativo. Dieci schede ispezionate nel run T152, zero rete;
`z3950-inspection.json` resta nel data root. L'output e' non revisionato.

T152: `z3950-search` puo' leggere 1–10 record indicizzati da un solo result
set, con hash per scheda e ledger che registra il limite. Un run live SBN con
`ti="Dizionario della Resistenza"` ha eseguito una query Search, 37 risultati,
10 schede lette; nessuna delle prime dieci mostra il titolo Istoreco.
Le altre 27 non sono state lette. Report nel run esterno
`t152-z3950-bounded-records-20261129/`; nessun claim o review.

T151: client PyZ3950 al commit `dd9267189d53231d772b43bd2e4b8bb6a10e36bc`
e PLY 3.11 installati nel venv del repo con tre correzioni al lexer CCL
necessarie per Python 3.13. `memoria bibliography z3950-search` esegue una
query OPAC SBN autorizzata con ledger scritto prima dell'invio, senza retry,
e legge al massimo un record SUTRS. La prova live del launcher nel run esterno
`t151-z3950-venv-launcher-20261129/` ha usato
`ti="Dizionario della Resistenza"`: 1 richiesta, 37 record nel result set,
1 letto. L'output e' bibliografico non revisionato (`claim_eligible=false`),
non attesta l'edizione Istoreco ne' la completezza del PDF. Il blocco storico
di T146–T150 rimane: serve una scheda d'edizione pertinente con pagine e
crediti, poi riconciliazione e review umana.

T146–T150 (parziale, bloccato; ripreso dopo nuova autorizzazione): l'utente ha autorizzato una ricerca OPAC SBN
via web sul titolo esatto Istoreco e l'apertura di una sola scheda pertinente.
La ricerca effettiva era `Tutti i campi` / `Tutte le parole` e il catalogo
ha mostrato `Nessun risultato trovato`; nessuna scheda e' stata aperta.
Osservazione e ledger di un solo search attempt in
`t146-t150-sbn-edition-evidence-20261129/` fuori Git. Il risultato non prova
assenza in SBN con altre grafie/campi e non attesta collazione o crediti.
L'utente ha poi autorizzato nuovi accessi web e la prova Z39.50. Una ricerca
web sulla variante istituzionale `Emilia occidentale` non ha trovato risultati.
Il server pubblico Z39.50 (porta 2100, `nopac`) ha risposto: zero record per
la variante completa; 37 record per `Dizionario della Resistenza`. Del secondo
result set e' stato letto un solo record: Einaudi 2006, curatori Collotti,
Sandri e Sessi, `XXVI, 1060 p.`, identificativo `IT\\ICCU\\VEA\\0204403`.
E' distinto dall'edizione Istoreco; gli altri 36 record non sono stati
esaminati. Config, ledger, risposta SUTRS e confronto sono fuori Git nello
stesso run. Il client PyZ3950 di quella prova era temporaneo; T151 lo ha
integrato nel venv e nel launcher. T148–T150 non hanno una scheda d'edizione pertinente:
completezza Istoreco `undetermined`, zero monografie integrali qualificate,
nessuna review umana, acquisition approval o SourceDocument. Prossimo passo
richiede una scheda di edizione fornita dallo storico o un nuovo piano di
ricerca specifico; evitare altri handoff sui medesimi dati.

T145: review read-only dell'architetto: rotta source-first e gate probatori
rispettati, ma T135–T144 hanno migliorato soprattutto la tracciabilita'
senza nuova attestazione editoriale. Il retry Open Library richiesto dall'utente
ha usato la stessa query in un nuovo run, una richiesta/una pagina: connessione
interrotta (`WinError 10054`) prima dei metadati. Audit `transport_failed`,
zero cache e lead; non equivale a zero risultati del catalogo. Nessun altro
retry automatico. La pista Istoreco resta `undetermined`, distinta da T100.
Prossimo candidato non selezionato: una sola scheda indipendente di edizione
con collazione/crediti attribuiti; se non disponibile, consegnare allo storico
la domanda di review gia' preparata. Evitare altri handoff sugli stessi dati.

T140–T144: una query Open Library sul titolo del PDF Istoreco, budget una
richiesta/una pagina, ha esaurito il tempo senza risposta. Il ledger registra
1 attempt, 0 cache, 0 record; e' `transport_failed`, non prova che il libro
manchi dal catalogo. `memoria bibliography independent-catalog-audit` verifica
offline config, ledger, report e packet Istoreco; classifica candidati a
livello opera su fixture, mantenendo edizione/estensione/crediti non attestati.
Audit e ledger nel run esterno `t140-t144-istoreco-independent-catalog-20261129/`.
Nessun retry, nuova pagina Istoreco, download, SourceDocument, claim o approval.
Prossimo candidato non selezionato: fonte catalografica indipendente accessibile
con un nuovo piano e budget, poi review umana di titolo/crediti/estensione.

T135–T139: `memoria bibliography review-handoff` ricalcola il packet Istoreco
da pagina, ledger, draft, dossier e PDF, verifica il packet salvato e produce
quattro questioni di review e una richiesta di acquisizione riferita ad asset,
snapshot e hash esatti. `review-preflight` verifica una richiesta compilata
senza applicarla: manca l'approval specifica sul caso reale, quindi il gate
resta `blocked`. Anche un preflight positivo su fixture e' solo una preview.
La richiesta riconosce titolo, crediti, estensione e link corrente irrisolti;
non qualifica la monografia come completa. Nessuna nuova rete, download,
SourceDocument, claim o decisione dello storico. Prossimo candidato non
selezionato: attestazione editoriale indipendente e decisione umana esplicita;
solo dopo un'approval specifica considerare `acquire-pdf --apply`.

T130–T134: dopo autorizzazione esplicita per un accesso in lettura alla pagina
Istoreco gia' indicata nel draft, e' stata osservata una copia cache del
risultato web (indicata come acquisita circa tre settimane prima). La pagina
istituzionale dice che il Dizionario e' consultabile e scaricabile in PDF,
ma non dichiara pagine o crediti completi; usa "Emilia occidentale" mentre
il PDF/dossier riporta "Emilia nord-occidentale". Snapshot breve e ledger
di un tentativo fuori Git in `t130-t134-istoreco-source-evidence-20261129/`.
Il launcher `institutional-evidence` verifica snapshot/ledger e
`publication-source-packet` confronta pagina, draft e dossier hash-bound:
variante titolo `different_titles_unresolved`, accesso PDF dichiarato da
copia cache, link PDF corrente non riverificato, estensione `not_stated_on_page`,
completezza `undetermined`, 0 monografie integrali qualificate. Il packet
prepara handoff senza simulare review o concedere approval; nessun nuovo
download, SourceDocument, claim, canonico o modifica T100. Prossimo candidato
non selezionato: prova editoriale indipendente dell'estensione e decisione
umana sulla variante di titolo prima di qualsiasi approval specifica.

T125–T129: dal launcher si leggono 1–5 pagine del PDF Istoreco non acquisito
(`publication-pages`) e si genera `publication-dossier` vincolato a draft,
snapshot e hash. Il dossier reale in `t125-t129-istoreco-dossier-20261129/`
registra 128 riferimenti di pagina nell'indice (massimo 76), ultima pagina
PDF numerata 76 e offset preliminare candidato di 6 pagine su 82. La pagina
crediti elenca 13 autori candidati, nove piu' dei quattro nella scheda
sintetica; l'ultima pagina contiene abbreviazioni. Struttura interna
`consistent_candidate`, estensione editoriale indipendente `missing`:
completezza della pubblicazione ancora `undetermined`, zero monografie
integrali qualificate e nessuna modifica alla coorte T100. Handoff richiede
confronto istituzionale dei crediti/pagine e approval specifica prima di
registrare il PDF. Nessuna rete, SourceDocument, claim, review o canonico.
Prossimo candidato non selezionato: reperire un'attestazione editoriale
indipendente e confrontarla col dossier, senza simulare decisioni umane.

T124: review architetturale conferma la rotta source-first ma segnala deriva
verso provider senza copia verificata. `memoria bibliography publication-audit`
verifica offline il draft Istoreco, snapshot, edition/holding/asset e hash del
PDF, poi produce un packet attribuito di pagine iniziali/finali e lacune.
Sul file reale: SHA-256 `19556be03a417219480169aa4ab66e1565e19dac8952c15acba1e86694665e24`,
82/82 pagine con testo, titolo della scheda presente nelle pagine iniziali;
i quattro autori della scheda compaiono, ma la pagina editoriale elenca anche
altri contributori. L'ultima pagina contiene abbreviazioni; senza confronto
indipendente con l'estensione della pubblicazione, la completezza resta
`undetermined`. Audit esterno in `t124-istoreco-publication-audit-20261129/`.
Zero edizioni integrali qualificate; nessun legame attestato ai cinque T100,
SourceDocument, claim, review o canonico. L'approval specifica per registrare
il PDF non e' stata concessa. Prossimo candidato non selezionato: confronto
editoriale/istituzionale mirato sulla completezza, poi eventuale approval.

T120–T123: Internet Archive registrato nei quattro livelli del registry;
`archive-campaign-run` cerca quattro titoli distinti delle cinque edizioni
T100, conserva ledger/cache/report e puo' leggere al massimo due metadata
item per identificare file lead senza download. Il run reale
`t120-t123-internet-archive-20261129/` ha completato 4/4 ricerche esatte,
con `numFound=0` ciascuna; nessun item da ispezionare, 4 richieste su 6,
zero asset e full text verificati. La capacita' di metadata item e' verificata
su fixture, non su un item reale del campione. Nessun SourceDocument, claim,
review o canonico. Prossimo candidato non selezionato: riformulare query o
consultare cataloghi territoriali solo con un nuovo piano; il risultato
zero vale per le quattro query esatte, non per l'esistenza delle opere.

T116–T119: seconda fonte catalografica Google Books registrata nei quattro
livelli del registry e consultabile dal launcher su cinque edizioni T100
identificate. Il runner `cross-catalog-run` usa ISBN o titolo, massimo cinque
richieste, ledger/cache/report esterni, match ISBN forte e titolo soggetto a
riconciliazione manuale. `accessInfo` resta una dichiarazione del provider,
non prova un asset completo. Nel run `t116-t119-google-books-20261129/`
Google Books ha risposto 429 a tutte le cinque richieste: zero volumi candidati
reali e zero full text verificati. Il resume non ha emesso nuove richieste.
Capacita' tecnica verificata su fixture; lacuna di accesso al provider ancora
aperta. Nessun download, SourceDocument, claim, review o canonico. Prossimo
candidato non selezionato: fonte catalografica alternativa o accesso API
regolare, con nuovo piano, senza retry automatico dei 429.

T112–T115: follow-up bounded del pilota T100 su cinque work ID Open Library,
dal launcher con ledger immutabile e massimo cinque richieste per run.
Il primo run e' stato bloccato dal filtro di rete locale (5 tentativi
registrati); il secondo ha risolto quattro opere, una e' fallita per timeout.
Sono emerse cinque edizioni candidate distinte, tutte `metadata_only`:
zero identificativi di asset, zero edizioni monografiche qualificate e zero
full text verificati. Target 50 ancora non raggiunto e non bloccante. Report
e configurazioni fuori Git in `t112-t115-edition-followup-20261129[-v2]/`.
Nessun download, SourceDocument, claim, review o canonico. Prossimo candidato
non selezionato: verificare un'altra fonte/holding per queste edizioni con
nuovo piano esplicito, evitando di rieseguire il timeout senza nuova evidenza.

T108–T111 aggiungono dal launcher lettura di 1–5 pagine di PDF acquisiti,
acquisizione EPUB con testo XHTML nello spine e locator di sezione, ricerca
opzionale per parola intera e packet di passaggi selezionati verificati.
Sono capacità su fixture offline: nessun EPUB reale acquisito, nessuna nuova
ricerca live, claim, review o canonico. Il PDF Istoreco scaricato resta fuori
dal catalogo probatorio finché manca l'approval specifica. Prossimo candidato
non selezionato.

T104–T107 consegnati come capacità offline dal launcher: draft hash-bound
`approved=false` da asset selezionato; copertura testuale PDF per pagina;
occorrenze multiple in un SourceDocument; ricerca su un manifest esplicito
di receipt con provenance e locator. Il PDF Istoreco reale ha copertura 82/82
ma resta non registrato senza approval specifica. I test su fixture verificano
il percorso di acquisizione/recupero e il fail-closed su tampering. Nessun
claim, review, canonico o nuova ricerca live. Prossimo candidato non selezionato.

T103 aggiunge l'acquisizione PDF dal launcher con estrazione del solo livello
testuale e locator di pagina, su fixture e con gate T98 invariati. Scaricato
il PDF Istoreco *Dizionario della Resistenza nell'Emilia nord-occidentale*
(82 pagine, 2.254.264 byte, SHA-256
`19556be03a417219480169aa4ab66e1565e19dac8952c15acba1e86694665e24`)
in `memoria-engine/.tmp-tests/` ignorata da Git. Tutte le pagine hanno testo
estraibile; nessuna registrazione probatoria, review, claim o canonico senza
approval specifica dell'asset. Prossimo candidato non selezionato.

T99–T102 consegnati nel perimetro documentato in roadmap: routing esplicito
interno/catalogo/live/ibrido; pilota Open Library con 31 opere uniche da
5 richieste (4 query completate, 1 errore esterno); risoluzione di edizioni
identificabili su fixture e triage conservativo degli asset. Il pilota conta
0 edizioni e 0 full text verificati, senza raggiungere il target non bloccante
di 50. Artifact reali esterni in `t100-resistance-er-pilot-20261129/`, report
ed evaluation separati. T101/T102 sono capacità tecniche su fixture; nessun
download, claim, review o canonico. Prossimo candidato da selezionare su gap
verificato dopo T102, non aperto automaticamente.

T98 consegnato su fixture TXT: approval/diritti/hash/snapshot verificati,
originale registrato come SourceDocument, indice separato e recupero di un
passaggio con locator dal launcher. Nessun asset reale, claim o fatto canonico.
PDF/EPUB/ALTO richiedono parser dedicati; prossimo candidato T99 non avviato.

Aggiornamento corrente: T94-T97 consegnati come capacità tecniche v1, con
runner live Open Library, ledger/cache/report e probe conservativo di asset.
L'utente ha autorizzato discovery live con piani e budget espliciti (vedi AGENTS).
Smoke finale: `Resistenza Romagna`, 2 richieste, 42 record, 7196 byte; resume
senza nuove richieste. Nessun documento integrale acquisito o claim generato.
Run esterno `t94-t97-openlibrary-20261129-v2`. Prossimo candidato T98, non avviato.

Le note qui sotto descrivono le precedenti slice offline e restano storiche.

Su richiesta utente avviate T94-T97: slice offline per adapter Open Library con
transport iniettato, federazione su fixture, snapshot disponibilità, ranking
deterministico e checkpoint campagna. Sono capacità del launcher con test
offline; T94-T97 restano aperti per i gate completi della roadmap. Nessuna
fonte interrogata, nessun asset verificato online o acquisito.

T93a avviato su richiesta utente e consegnato: preview offline via launcher da
fixture JSON, con edizione/copie/provenance, senza rete o DB. T93 nel suo
complesso resta aperto per schema completo, catalogo persistente e assessment
operativo. Il planner contiene lo stato della slice T93a. Non avviare T93b
automaticamente.

Proposta Digital Library & Historical Source Discovery valutata con l'architetto
e integrata come T93-T100 nella roadmap tecnica. È progettazione documentale,
non implementazione. Primo candidato T93: preview bibliografica offline con
opera/edizione/copie e provenance, registry unico, DB probatorio invariato.
T93a è la prima slice selezionata dopo T92.
Contratti, inventario capability e pilota non eseguibile in
`digital-library-discovery-design.md`. Nessuna campagna live autorizzata;
T41 e T27/T28 restano sospesi. Se si avvia sviluppo, selezionare prima la slice
effettiva con file, test e stop, senza assumere implementati T93-T100.

## T92 consegnato (2026-11-29)

`claims-wizard --handoff` apre `review-handoff.json` dopo controllo dei
riferimenti e della queue, prima della prima domanda. Alla conferma ricontrolla
l'handoff e ne conserva path/hash nella receipt. Gate offline di 36 test passati,
inclusi compatibilita manifest e confronto trascrizione. Nessuna review reale.
Il prossimo incremento resta da selezionare.

## Stato precedente: T91a-T91c consegnati

Su richiesta dell'utente sono stati completati altri tre incrementi funzionali.
Il launcher `memoria review claims-prepare` prepara una review queue a partire
da un solo dettaglio online gia' registrato con T90, verificando che il record
del catalogo corrisponda integralmente alla cattura del report.

- **T91a:** report + profilo + ID testuale + catalogo producono claim candidati
  e review queue senza assemblare file intermedi a mano; omonimi separati.
- **T91b:** `--quote-check` estrae il testo acquisito e collega gli stati
  `exact_match`/`not_exact` alla queue come diagnostica.
- **T91c:** il confronto opzionale con una receipt di trascrizione gia'
  revisionata richiede claim, immagine figlia e parent/catalogo coerenti.

Gate offline dal launcher su due dettagli omonimi: 5 test nuovi e 84 test
mirati/regressione passati. La queue prodotta e' consumabile dal wizard;
nessuna decisione umana, rete, DB reale o modifica canonica in questa sessione.
`review-handoff.json` segnala il completamento; in caso di errore dopo una fase
di scrittura, gli artifact intermedi non costituiscono un handoff valido.
La prossima milestone funzionale non e' ancora selezionata. Per scope e limiti
vedere `roadmap/02-technical-roadmap.md`.

## Consegna precedente: T90a-T90c

Su richiesta dell'utente, riprendere lo sviluppo senza altre analisi di schede.
L'architetto ha verificato il gap fra acquisizione e catalogo: la cattura online
ha ID del dettaglio, file, sidecar e digest, mentre `register-online-source`
registra oggi un estratto manuale senza path/digest e `register-local-source`
genera un ID diverso. Claims e feedback cercano nel catalogo l'ID del report.
La milestone T90 registra una cattura online selezionata conservandone
identita' e provenance. **T90a, T90b e T90c sono completati** su fixture offline.

T90a registra dal launcher un solo dettaglio testuale gia' acquisito con ID,
path, digest e provenance originali verificati. Distingue SHA-256 logico di
`raw_text.strip()` dallo SHA dei byte di file, sidecar e report; controlla
anche la serializzazione del `.txt`, comprese le terminazioni Windows.
T90b registra una singola immagine selezionata, legata al parent gia' presente
nel catalogo, con `claim_eligible=false`. T90c registra parent e immagini
acquisite in una transazione, senza selezionare a mano ogni file.

Gate: due dettagli omonimi sintetici, un solo parent scelto, due immagini,
preview senza write, apply/retry idempotente su SQLite temporaneo, tampering e
collisione senza scritture parziali. Dal launcher `claims-build`, estrazione
testo, quote-check exact e `claims-preview` risolvono l'ID del parent. 76 test
mirati e di regressione passati. Il comando manuale conserva il suo contratto.
Non sono stati usati data root reale, rete, OCR, review o profili canonici.
Per scope, file e limiti vedere `roadmap/02-technical-roadmap.md`.

La sessione Andreoli del 28 novembre resta documentata sotto. Le sue lacune
storiche non sono prerequisiti di un prossimo sviluppo e non vanno riprese
automaticamente. Dopo T90 e' stata selezionata e consegnata T91, descritta sopra.

## Decisione di prodotto al 2026-11-24 (snapshot storico)

**MVP T29-T33 completato; T53-T84 sono storico implementativo.** Dopo T84
sono stati consegnati dossier, viste e report T86-T89. Il problema aperto e'
dimostrare nuova evidenza utile e cicli ripetibili su piu' casi reali.
Un incremento `completed` puo' chiudere una consegna o un attempt senza
risolvere il problema storico. Lo stato del task corrente va letto dalla
summary del planner, non dedotto dal vecchio snapshot T84.
T41 OCR e T27/T28 pCloud restano **sospesi senza data**. Non proporre
scansioni/OCR, nuovi backend cloud o nuove golden run come prerequisiti.

**P0 dello snapshot:** applicare un criterio di uscita per *risultato storico*, non numero
di test, CLI, fixture, adapter o task chiusi. Non riaprire T53-T84 salvo
regressione reale che impedisce il nuovo percorso.

## T85-T89: consegne e prove residue al 2026-11-22 (storico)

| ID | Priorita' | Consegna riscontrata | Cosa resta da dimostrare |
|---|---|---|---|
| T85 | P0 | Governance/routing v3.2 presenti; allineamento documentale dello stato completato il 22 novembre | Chiusura integrale dei gate originari non attestata da questa sessione; configurazione e validator non provano disponibilita' effettiva in `/model` |
| T86 | P0 | Dossier Bendini: 3 documenti esistenti, 2 famiglie di portali e DOCX locale; 5 receipt pregresse, 18 decisioni; 3 quote corrette T61 esatte | Indipendenza archivistica a monte, identita', date e formazione restano aperte; consolidamento offline, nessuna nuova acquisizione T86 |
| T87 | P0 | Vista consegnata con 4 link candidati persona/luoghi/evento, su 3 documenti | I link della nuova vista sono `unreviewed`; identita', identificazione dei luoghi e partecipazione storica non dimostrate |
| T88 | P0 | Un ciclo live chiuso: feedback umano -> piano -> attempt autorizzato -> `no_results` -> review utilita' DUBBIA -> memoria recuperabile | Zero documenti/claim nuovi; lacuna storica aperta. Il ciclo operativo e' provato anche con esito vuoto, l'arricchimento no |
| T89 | P1 | Report completato su 4 casi, con quote-check e review candidate distinte per caso | Un solo caso con feedback live nella coorte; ripetibilita' multi-caso e nuova evidenza da feedback non dimostrate; tempi umani/costi token comparabili non disponibili |

T86-T89 non sono piu' backlog interamente da avviare. Le note di completamento
del planner restano storiche: non equivalgono a fatti verificati o a tutte le
capacita' dimostrate. I criteri originari e i limiti attuali sono nella sezione
T85-T89 di `roadmap/02-technical-roadmap.md`; non servono nuovi layer tecnici
finche' il launcher esistente consente il caso reale.

## Evidenze e ultimo esito

Riferimenti nel data root esterno `P:\Comune\Me.Mo.Ri.a\risultati\runs\`:

- `t86-bendini-dossier-20261121/dossier.md`: 3 documenti e review pregresse;
  T55 resta 3/6 exact nella versione originaria, T61 conserva 3/3 correzioni
  esatte senza sovrascrivere le vecchie receipt.
- `t87-bendini-purocielo-relations-20261121/review-notes.md`: link candidati.
- `t88-bendini-feedback-handoff-20261121/utility-review/closure-audit.json`:
  chiusura del ciclo; l'audit iniziale con review pending resta storico.
- `t89-purocielo-cohort-baseline-20261121/cohort-baseline.md`: Bendini,
  Balboni, Andreoli e Battaglia di Purocielo; completato il confronto, non la
  replica di un feedback live su tutti i casi.
- `bendini-noi-partigiani-formazione-20261122/outcome-audit.json`: follow-up
  del 22 novembre sulla formazione, fonte `noi_partigiani`, attempt
  `nome-completo-wordpress`, query `s=Bendini Ateo`. Un attempt autorizzato,
  zero retry, hit, documenti nuovi e claim nuovi; le due richieste T61 di
  ulteriore evidenza restano aperte. Non e' il ciclo T88 del 21 novembre.
- `bendini-formation-gap-offline-20261122/formation-gap-handoff.md`: scheda
  **fuori procedura, non validata**: prodotta con script diretti e lettura
  `view_image`, non con `memoria`. Conservata come appunto storico, esclusa
  dagli input validati. Il precedente `completed/passed` e' rettificato sotto.
- `bendini-formation-cli-recheck-20261122/`: nuovi output prodotti solo dal
  launcher installato: `text/`, `quote-check-local/`, `quote-check-online/`,
  `quote-check-partigiani/`. Validano i controlli testuali, non la vecchia scheda.
- `bendini-transcription-review-20261124-recto/`: trascrizione manuale del solo
  campo Formazione del recto e receipt, salvate da `memoria` dopo decisione e
  conferma finale dell'utente. Una `accept_transcription`, `review_complete=true`;
  verso escluso, nessuna nuova EvidenceClaim o applicazione canonica.

Verifica mirata del 22 novembre: 41/41 riferimenti SHA-256 corrispondenti fra
manifest T89 (29), chiusura T88 (5) e ultimo outcome (7). Questo controllo
attesta l'integrita' dei riferimenti, non la correttezza storica dei contenuti.
Era un controllo ausiliario con script: non equivale a rianalisi documentale
tramite CLI e non sana il metodo della scheda fuori procedura.

## Rettifica procedurale e rianalisi CLI — 2026-11-22

**Bendini: scheda di riscontro sulla formazione Bianconcini/Bonvicini.**

- **Parte rifatta via CLI:** `memoria documents text-extract` sui tre sidecar
  esistenti: 3/3 documenti estratti. `memoria review evidence-verify` sui claim
  T61 locali (1/1 exact), T61 online (1/1 exact) e set T52 (9/9 exact).
  Il set T52 contiene nove claim: non sono nove prove nuove sulla formazione.
- **Limite:** questi output verificano testo e citazioni; non interpretano
  il manoscritto, non validano dipendenza delle fonti o segnatura archivistica
  e non rendono conforme l'appunto precedente. Nessuna lettura dell'immagine
  viene confermata o riproposta come risultato validato.
- **Blocker rilevato il 22 novembre:** mancava un percorso CLI di trascrizione
  manuale con review; `text-extract` non legge immagini e i workflow OCR/VLM
  esistenti non erano eseguibili nel perimetro autorizzato.
- **Stato della rianalisi del 22 novembre:** `blocked`, verifica `partial`; il vecchio
  `completed/passed` non vale come validazione documentale. Nuovi output CLI
  preservati separatamente; nessuna rete, OCR/VLM, nuova EvidenceClaim,
  decisione umana o modifica canonica.

## Percorso manuale disponibile — 2026-11-24

Su autorizzazione esplicita, implementato `memoria documents transcription-wizard`:
report di acquisizione e ID delle immagini espliciti, verifica di hash/parent/
sidecar, testo inserito da una persona, poi decisione e conferma del reviewer.
Riusato il builder di trascrizione; nessuna scansione o inferenza OCR/VLM.
Draft, ProcessedDocumentText, manifest e receipt sono versionati in un nuovo
run; ID immagine e flag degli originali restano preservati. Una conferma
attesta soltanto la lettura della porzione dichiarata, non un fatto storico.

**Consegna tecnica completata:** 12 test mirati, con subprocess del launcher
su fixture sintetiche, e 14 test di compatibilita' dei contratti esistenti.
Rimosso il blocker di disponibilita' CLI; quella consegna era solo tecnica.
La successiva sessione umana e il suo perimetro sono descritti sotto.
L'appunto fuori procedura resta non validato, escluso dagli input del wizard.

## Review umana della trascrizione del recto completata — 2026-11-24

Sessione guidata esclusivamente tramite `memoria documents transcription-wizard`.
L'utente ha fornito testo e identificativi, confermato la lettura e autorizzato
il salvataggio finale senza nota. Copertura parziale: solo campo Formazione
del recto; reviewer e trascrittore dichiarati coincidono, non autenticati.
Il verso e' escluso su richiesta dell'utente, senza trascrizione o attribuzione
della sua annotazione. La prima sessione su due immagini e' stata annullata
senza scritture; la sessione sul solo recto e' stata salvata nel nuovo run.

Artifact: `image-1.text.json`, `transcription-draft.json`,
`transcription-manifest.json`, `transcription-review-receipt.json` nel run
esterno sopra indicato. Il launcher ha verificato i binding/hash degli input
e restituito `review_complete=true`, una decisione, flag claim/promozione/
scrittura canonica/identita' risolta/machine pass tutti falsi. Non e' una
decisione storica di accettazione del claim, ne' una validazione retroattiva
della scheda fuori procedura o una soluzione dei conflitti T52/T61.

## Confronto documentale sulla formazione — 2026-11-28

Il confronto versionato è disponibile nel data root esterno in
`bendini-formation-comparison-20261128-v1/formation-comparison.json`.
Collega il testo del recto alla receipt umana e conserva ID e hash delle
attestazioni testuali. Il recto confermato e la copia acquisita di Storia e
Memoria di Bologna riportano «Bianconcini». La scheda testuale di I Partigiani
d’Italia riporta «Bonvicini». `memoria review evidence-verify` ha confermato
1/1 citazioni del portale e 9/9 del set I Partigiani, inclusa Formazione.

**Rettifica procedurale del 28 novembre:** il JSON di confronto è stato
composto con PowerShell fuori dal launcher ed è un appunto non validato,
escluso dagli input probatori. I due quote-check prodotti con `memoria`
restano controlli letterali validi sui rispettivi testi. La verifica della
slice è `partial`; il precedente `completed/passed` è rettificato.

La trascrizione riguarda il solo campo Formazione del recto e non attesta
il periodo. Le due decisioni T61 `needs_more_evidence` restano aperte,
così come l’indipendenza archivistica delle fonti. La review architetturale
ha individuato un gap nel percorso: il wizard dei claim non consuma la
receipt di trascrizione per presentare il confronto allo storico.
## Confronto integrato nella review dei claim — 2026-11-28

Su richiesta dell'utente, `claims-preview` e `claims-wizard` ora consumano
una receipt di trascrizione completa per presentare la lettura confermata
accanto alla citazione esatta di un claim selezionato. La preview conserva
copertura, porzione, ID dell'immagine e del parent e riferimenti hash-bound.
La receipt della decisione conserva entrambe le fonti. Le preview pregresse
restano supportate; `--claim-id` permette una review limitata ai claim scelti.
La trascrizione mantiene `claim_eligible=false`.

Verifica tecnica eseguita con fixture sintetiche dal launcher installato,
inclusa sessione interattiva completa nel terminale. Test su manomissione,
binding, verso escluso, annullamento e compatibilità con i consumer esistenti.
La review storica reale del confronto resta da svolgere con il reviewer.
L'appunto PowerShell precedente rimane non validato. Procedura e opzioni nel
playbook `online-source-research-review.md`.

## Decisioni needs_more_evidence collegate al feedback — 2026-11-28

Su richiesta dell'utente, `memoria feedback actions --claim-review-receipt`
ora converte le decisioni selezionate in `ResearchFeedbackActionSet`, con
nota del reviewer obbligatoria e fonti candidate esplicite. Il comando
`memoria feedback plan` riusa il planner esistente, mantenendo receipt,
claim, nota, profilo per ID esatto e contesto documentale del confronto.

Action ID e plan ID sono stabili al riavvio. Output identici sono recuperati,
pubblicazioni parziali sono completabili e contenuti diversi vengono respinti.
I test dal launcher coprono selezione, retry, concorrenza, manomissioni e
compatibilità con i workflow precedenti. Le verifiche usano fixture sintetiche.
Il piano è preview, con esecuzione disabilitata; la ricerca reale richiede
fonte, query e attempt autorizzati. Procedura nel playbook
`codex-person-profile-feedback-loop-core.md`.

## Verifica su un secondo caso della coorte — 2026-11-28

Selezionato Dino Andreoli, claim
`claim:t89:andreoli:storia-memoria:death-place`, dalla receipt T89 esistente.
`memoria review memory-inventory` ha verificato una receipt, una decisione,
quattro riferimenti agli artifact e lo snapshot corrente del catalogo.
Output nel nuovo run esterno
`t89-andreoli-feedback-path-check-20261128/inventory/`.

`memoria feedback actions --claim-review-receipt` ha restituito exit code 1
con errore `Selected decisions must request more evidence with a nonempty
reviewer note.` La decisione pregressa è `accept_candidate`, con nota di
accettazione del luogo della morte. Il log originale del launcher è
`t89-andreoli-feedback-path-check-20261128/feedback-actions.log`.

Esito `blocked` / verifica `partial`. Azioni e piani prodotti zero; il piano
non ha un'azione valida da consumare. Il prerequisito mancante è una lacuna
selezionata dallo storico e una nuova decisione motivata `needs_more_evidence`.
Il gate del feedback ha fermato correttamente il percorso. La verifica usa
artifact reali preesistenti dal launcher; la replica completa su un secondo
caso resta da dimostrare. La baseline T89 e le decisioni pregresse restano
storiche. Nessuna nuova ricerca o decisione dello storico registrata.

## Andreoli: review, azione e piano offline completati — 2026-11-28

Nel nuovo run esterno `andreoli-human-feedback-review-20261128/` il launcher
ha salvato `review-receipt.json` dopo decisione e conferma finale dell'utente.
Reviewer dichiarato Marco Fabbri, una `needs_more_evidence`, con nota letterale
confermata che richiede riscontro documentale indipendente sul luogo della
morte e chiarimento del rapporto cronologico con la battaglia citata.
L'identificativo del reviewer è dichiarato e non autenticato.

Da questa receipt, `memoria feedback actions` ha prodotto una sola azione in
`feedback/actions.json`. Fonte candidata scelta dall'agente `partigiani_italia`,
con indipendenza archivistica ancora da accertare. Il piano valido è
`feedback/plan-selected-sources.json`, stato `ready_for_review`, tre tentativi
proposti e zero azioni saltate. Receipt SHA-256
`a4a3b58167d7c34f74df6bb0b7f46e4e6fd64f2c2c08f2c84b71ad0f2ff4d490`;
action ID `research-feedback-action:813006d33f7123bfcfdf73b8ef4d56312d5195081bff673012d872e3fb3d3ec4`;
plan ID `feedback-search-plan:d8a5189e8ea33a34`. Inventario della nuova receipt
in `inventory/`, prodotto dal launcher.

Blocco concreto rimosso durante la prova: il caricamento completo del registry
falliva sulla voce locale `manual_only` e il planner segnalava erroneamente
`source_not_registered` per la fonte online. Ora carica le sole fonti suggerite,
con opzione di filtro compatibile nel loader. Il primo `feedback/plan.json`
rimane un esito diagnostico `skipped`; il piano corretto ha un percorso nuovo.
31 test mirati passati, inclusa regressione dal launcher col registry modulare.
Retry reali di azione e piano hanno conservato gli hash di receipt e quattro
output. Verifiche ausiliarie SHA-256 misurano l'integrità dei file.

Dimostrato il percorso reale review umana → azione → piano su un secondo caso,
con artifact generati dal launcher. Il ciclo live T88/T89 rimane da replicare
su questo caso. `execution_allowed=false`, `online_search_started=false`,
piano `unreviewed`; nessun nuovo documento, claim o fatto canonico prodotto.
Prossimo candidato, non avviato: review del piano e selezione esplicita di fonte,
query e attempt per un eventuale seguito autorizzato.

## Andreoli: attempt live autorizzato eseguito — 2026-11-28

Dopo autorizzazione esplicita alla fonte, query e attempt e successivo ordine
di esecuzione, il launcher ha interrogato `partigiani_italia` per
`person:purocielo:andreoli-dino`, solo `cognome-nome-contains`, con cognome
Andreoli e nome Dino e operatori `contains`. Un profilo, una fonte e un solo
attempt selezionato; il report registra `matched` sulla query autorizzata.
Run esterno `andreoli-partigiani-cognome-nome-20261128/`, con `run.json`,
`report.md`, `reports/` e `acquired/`.

Esito runner `candidate_results`, due schede omonime negli schedari Emilia
Romagna e Lombardia. Acquisiti due testi e quattro immagini correlate con
sidecar. Il report contiene 16 claim candidati `unreviewed`; identità e
contenuti delle immagini richiedono review. Gli ID dei dettagli sono
`partigiani_italia:b6b3c9e526723a27` e `partigiani_italia:b45553cd6b1673d8`.
Questi documenti acquisiti restano da registrare nel catalogo operativo.
La lacuna storica su luogo/data non è dichiarata risolta.

Blocco tecnico rimosso prima del contatto con la fonte: anche il runner online
caricava la voce locale `manual_only` e falliva. Ora usa il filtro sulla fonte
esplicita del loader esistente. Primo avvio pre-rete conservato in
`launch-1.log`, esecuzione successiva in `launch-2.log`. La sessione autenticata
è stata rilevata dal connettore. 29 test mirati passati, incluso subprocess
offline del launcher con fonte manuale non selezionata nel registry.

`memoria feedback outcome` ha salvato `feedback-outcome.json` e Markdown,
outcome `feedback-loop-outcome:f4018e015558d6c6`, collegati all'action e al
piano precedenti, query effettiva e timestamp del report. Stato
`needs_manual_review`, loop `pending_historian_approval`; review di utilità
ancora da raccogliere. Nessun documento dichiarato registrato nell'outcome.
`memoria review memory-view` conserva il nuovo outcome in `memory-view/`.
Controlli SHA-256 ausiliari corrispondenti sul contenuto dei due testi secondo
il contratto di acquisizione e sui byte delle quattro immagini, sidecar presenti.

L'attempt autorizzato è ora eseguito. I due attempt esclusi restano esclusi.
La consegna esecuzione/esiti è completata; il ciclo storico resta in attesa
di disambiguazione, review documentale e valutazione umana dell'utilità.
Nessuna modifica canonica o decisione storica automatica. Prossimo candidato
storico, non avviato: review dei due documenti e delle immagini, con ID
distinti. Lo sviluppo T90a-T90c descritto sopra e' ora completato.

## Avvio quotidiano (solo 3 passi)

1. Leggi questo file e `AGENTS.md`.
2. Esegui `python memoria-bootstrap/planning/current-work-summary.py`.
3. T90a-T90c e T91a-T91c sono completati. Se l'utente chiede ulteriore sviluppo, seleziona
   una nuova milestone funzionale da un gap verificato, con file, gate e stop.
   Non aprire analisi di schede come lavoro successivo ordinario.

Per ricerche reali, leggere `docs/playbooks/online-source-research-review.md`.
Per il feedback, `docs/playbooks/codex-person-profile-feedback-loop-core.md`.
Per modello/delega, `docs/model-routing-policy.md` (v3.2).

## Stop non negoziabili

Nessuna ricerca live prima di autorizzazione per fonte/query/attempt; nessuna
review fittizia; nessuna promozione automatica da search result a documento o
claim; nessuna canonizzazione, risoluzione conflitti o pubblicazione autonoma.
Per sviluppo offline usa fixture e DB temporaneo: i gate su data root, review e
autorizzazione valgono quando si agisce su casi reali. Un prerequisito tecnico
mancante va riportato con prova del blocco e prossimo passo eseguibile.
