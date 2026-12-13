# Current Next Increment (entry point storico)

<!-- memoria-g8-delivery-20261213: begin -->
## Obiettivo attivo — G8 / R2b.2

`./memoria-start.ps1`: valida R2b e risolve l'obiettivo offline autorizzato in
`../planning/research-delivery-plan.json`. Luna/low fisso, esecuzione non
interattiva, test indipendente. Nessun prompt manuale, nessuna escalation o
ricerca live. Fermarsi solo a gate finale, blocker concreto o decisione umana.
Il piano R2b e il planner storico restano immutati.
<!-- memoria-g8-delivery-20261213: end -->

<!-- memoria-deterministic-resume-20261213: begin -->
## Entry point operativo — correzione G3/G4

`./memoria-start.ps1` risolve il contratto R2b offline e valida il piano
`../planning/r2b-campaign-plan.json`; non apre Codex. Il prossimo gate è la
fattibilità del budget G8, accesso/diritti e approvazione specifica, non una
nuova ricognizione o un'altra proposta di preparare il piano. Nessuna rete
implicita. Lo stato storico del planner resta intatto.
<!-- memoria-deterministic-resume-20261213: end -->

<!-- memoria-r2-progress-20261213: begin -->
## Entry point vigente — 2026-12-13

Leggere il blocco vigente in `current-focus.md`. Per la ripresa, usare la
sezione R2b e i gap G1-G8 in `roadmap/03-research-delivery-roadmap.md`.
R1 incremento review concluso; feedback residuo da valutare senza ripetere
le decisioni. R2a inventario preliminare concluso; prossimo candidato R2b,
preparazione del piano bounded, non avvio live. Usare la CLI archivistica
nel terminale ordinario; nessun Codex necessario per la sola ripresa.
R2 non selezionato ne' autorizzato. Il planner conserva lo storico, le
decisioni umane e le scritture canoniche restano gate distinti. OCR/pCloud
sospesi, MVP concluso. Le sezioni seguenti sono snapshot storici.
<!-- memoria-r2-progress-20261213: end -->

<!-- memoria-roadmap-source-first-20261212: begin -->
## Entry point vigente — 2026-12-12

Non selezionare task da questo storico. Leggere il blocco vigente in
`current-focus.md` e lanciare `python memoria-bootstrap/planning/current-work-summary.py`.
Default Research Mode; prossimo candidato R1 (review contenuti Istoreco) solo
con bersaglio/consenso umano. Se bloccato, dichiarare blocker e proporre R2,
non sviluppo tecnico sostitutivo. Il planner conserva lo storico; un candidato
non e' un task avviato. OCR/pCloud sospesi, MVP concluso.

---

Tutto cio' che segue e' storico e non determina le priorita' correnti.
<!-- memoria-roadmap-source-first-20261212: end -->

## Stato corrente — 2026-11-24

**Non usare le sezioni storiche sotto per aprire automaticamente un task.**
Lo snapshot T84 e' storico; leggere la summary del planner per il task attuale.
T85: stato documentale allineato, chiusura integrale originaria non attestata.
T86 dossier e T87 preview consegnati; T88 un ciclo live chiuso con `no_results`;
T89 report su 4 casi completato, con un solo caso di feedback live.
Nuova evidenza dal feedback e ripetibilita' multi-caso restano da dimostrare.
Anche il follow-up Bendini del 22 novembre ha zero documenti/claim nuovi;
il completamento dell'attempt non chiude la lacuna sulla formazione.
Scheda offline Bianconcini/Bonvicini **fuori procedura, non validata** nel run
`bendini-formation-gap-offline-20261122`; precedente `completed/passed`
rettificato. Nuovo run `bendini-formation-cli-recheck-20261122`, solo `memoria`:
3 testi estratti; quote-check 1/1, 1/1 e 9/9 exact sui claim esistenti.
Rianalisi del 22 novembre **blocked** / **partial** sul manoscritto.
Il 24 novembre implementato `memoria documents transcription-wizard`, su
autorizzazione esplicita: trascrizione manuale con immagini hash-bound e
review separata, senza OCR/VLM; 12 test sintetici mirati e 14 di compatibilita'.
Blocker tecnico rimosso. Successiva sessione umana autorizzata e salvata nel
run `bendini-transcription-review-20261124-recto`: solo campo Formazione del
recto, senza nota, una `accept_transcription`, `review_complete=true`.
Verso escluso dall'utente; nessuna nuova EvidenceClaim o modifica canonica.
Prossimo candidato, non avviato: confronto versionato con il testo del portale
per eventuale decisione storica distinta; le receipt T52/T61 restano immutate.
Non riusare la scheda precedente o la lettura diretta come prova validata.
Input, evidenze e stop in `current-focus.md` e nella sezione T85-T89 di
`roadmap/02-technical-roadmap.md`. Non riavviare T53-T84 o le consegne concluse.
OCR T41, pCloud T27/T28 e nuova golden run sospesi/non richiesti.
La selezione non autorizza ricerca online, review storica, scrittura canonica.
Non caricare le migliaia di righe sottostanti nella sessione quotidiana.

---

## Contesto storico: stato al 2026-11-08

**T48: percorso CLI e review umana reale completati il 2026-11-08.** Il percorso usa una fonte abilitata nel registry, registra il SourceDocument nel database operativo con CLI, genera preview Place/Event e raccoglie le decisioni con il wizard terminale. Nessun utente deve compilare JSON; il CLI crea gli artifact e la receipt. La review non applica modifiche canoniche e non autentica il reviewer.

### Aggiornamento 2026-11-09: T50 e T51 completati

Il launcher ora copre il percorso dagli artifact di ricerca fino alla proposta
profilo review-only:

```text
memoria review claims-build --report-json <report> --profile-id <id> --source-document-id <record-persona-o-luogo> --output-dir <claims-dir>
memoria review claims-preview --claims-json <claims-dir/candidate_evidence_claims.json> --source-documents-db <database-operativo/evidence.sqlite> --output-dir <review-dir>
memoria review claims-wizard --manifest <review-dir/candidate_claim_review_manifest.json> --output <nuova-receipt.json>
memoria review claims-updates-preview --receipt <nuova-receipt.json> --profile-jsonld <profilo.jsonld> --output-dir <updates-dir>
```

Il builder richiede la selezione esplicita dei SourceDocument che rappresentano
il record della persona o del luogo; claim legati agli altri documenti sono
esclusi e gli ID selezionati/esclusi restano nel manifest. Conserva provenance
e stato `unreviewed`; il preview richiede il
catalogo SQLite esistente e in sola lettura; queue, receipt e candidate update
sono legati ai digest del report, claim, manifest, DB/WAL e agli ID
`SourceDocument` risolti. Solo `accept_candidate` genera proposte `pending`.
La presenza del documento nel catalogo non verifica il contenuto della scheda o
l'identità. Nessun profilo canonico o `verified_fact` è stato modificato.

### Aggiornamento 2026-11-14: nuova ricerca T49-A per Toni Teodosio

Eseguiti con il launcher `memoria` i due attempt autorizzati di
`storia_memoria_bo`: `nome-cognome` (`nom=Teodosio`, `cog=Toni`) e
`testo-libero-nome-completo` (`s="Teodosio Toni"`). Entrambi hanno restituito
la stessa pagina persona, acquisita una volta come SourceDocument
`storia_memoria_bo:1117a0ce1ca95846` (`unreviewed`). Report, scheda e sidecar
sono nella run persistente
`P:\Comune\Me.Mo.Ri.a\risultati\runs\t49-toni-teodosio-storia-memoria-20261114\`.
Nessuna decisione di review o modifica canonica; il prossimo passo consiste nel
registrare il documento nel catalogo operativo e preparare la queue umana.

### Aggiornamento 2026-11-14: T49-B registration e action preview

Il SourceDocument e stato registrato via CLI nel catalogo operativo con stato
`unreviewed` e capture `excerpt_only`. `text-extract` ha processato il solo
sidecar acquisito; `mention-preview` ha prodotto 21 menzioni unreviewed con
claim extraction disabilitata. `feedback actions` ha generato una action
preview-only collegata al profilo solo come `unreviewed_candidate_link`, con
source document e digest delle menzioni verificati.

Il tentativo T50 `claims-build` sul report completo ha fallito fail-closed per
ID claim duplicati nei risultati dei due attempt. Nessun report e stato
modificato e nessuna claim receipt e stata creata. T49-C prepara la review
umana dell'action e il piano; non lancia query aggiuntive.

T49-C ha registrato via wizard la decisione `BUONA` per l'action
`research-feedback-action:638e31da875f05bd`, reviewer dichiarato `Marco Fabbri`,
con latenza misurata di 26 s. Il piano hash-bound propone 2 attempt Storia e
Memoria (gia eseguiti) e 3 attempt Partigiani, ma resta
`execution_allowed=false`; al termine di T49-C nessun nuovo attempt era autorizzato.
La review non risolve l'identita e il SourceDocument resta `unreviewed`.

### Aggiornamento 2026-11-14: T49-D follow-up Partigiani

Dopo una nuova autorizzazione esplicita, il launcher ha eseguito solo
`cognome-nome-contains` su `partigiani_italia` per Toni Teodosio, con handoff
SPID/CIE manuale. La ricerca ha restituito due schede candidate:
`Antonioli, Teodosio` (`partigiani_italia:12a8376577fdb443`) e
`Toni, Teodosio` (`partigiani_italia:6597e748c120fc78`), piu 10 immagini
correlate. Report, testo e sidecar sono nella run persistente
`P:\Comune\Me.Mo.Ri.a\risultati\runs\t49-toni-teodosio-partigiani-cognome-nome-contains-20261114\`.
Entrambe le schede restano `unreviewed`; la somiglianza dei nomi non risolve
l'identita e non modifica il profilo canonico.


T49-E (2026-11-14) ha chiuso il ciclo auditabile per il run Toni autorizzato;
claim attribution, conflitti, token/costi e confronto sessioni restano non misurati. Le decisioni Bendini raccolte in chat non sono state convertite in
receipt; il wizard registra una review con timestamp al momento, senza
retrodatazione. I quattro attempt risultano già eseguiti e quello solo-cognome
è escluso: non riavviarli. Qualsiasi nuova query richiede autorizzazione
separata per action, fonte e strategia/query.

### Correzione 2026-11-08: seed CSV profili migrati

La migrazione canonica dei 57 seed CSV e' stata applicata con approvazione
utente. I profili attivi non contengono piu' riferimenti o payload
`caduti_purocielo.csv`; backup byte-exact e audit sono in
`P:\\Comune\\Me.Mo.Ri.a\\risultati\\runs\\profile-seed-migration-20261108`.
Contenuti biografici, stati editoriali e review non sono stati promossi o
modificati. Un fix T49 ha corretto la root del catalogo source: il launcher
genera ora il plan Bendini con 5 tentativi dichiarativi per `storia_memoria_bo`
e `partigiani_italia`, 0 fonti saltate e nessuna ricerca avviata. L'action
riporta `Bendini Walter “Ateo”`, mentre il profilo canonico e' `Bendini Ateo`;
la mention resta un collegamento non revisionato e il DOCX riporta due date di
nascita alternative. Il plan e' pronto per review/autorizzazione, ma non
eseguibile. Il paragrafo T49 qui sotto descrive la preview precedente alla
migrazione e al fix della root.

La prova reale usa `memorie_locali` e la pagina Resistenza mAPPe su Purocielo. Il SourceDocument operativo e' `unreviewed`; la preview ha prodotto 1 link e 2 aggiornamenti data candidati. Gli artifact sono in `P:\Comune\Me.Mo.Ri.a\risultati\runs\online-source-purocielo-20261107/preview-operational-catalog/`.

La receipt `P:\Comune\Me.Mo.Ri.a\risultati\runs\online-source-purocielo-20261107/review-operational-receipt.json` registra tre decisioni `accept_candidate`: un link all'evento e due date (1944-10-10 e 1944-10-12). Il reviewer dichiarato e' `marco`; la receipt e' legata al manifest e agli hash degli artifact. La review non autentica il reviewer, non cambia lo stato `unreviewed` del SourceDocument e non applica modifiche all'evento canonico. T48 e' chiuso. T49f-t hanno aggiunto al launcher installato valutazione, piano, outcome, triage e generazione action da menzioni; l’hash dell’action set si propaga e viene verificato da table, summary, outcome ed evaluation. T49u-v espongono estrazione testuale selettiva e preparazione delle menzioni dal launcher. T49w ha generato una action reale per Bendini dal DOCX collegato al T47; l'identità resta un collegamento candidato `unreviewed`. La review via wizard è stata completata con decisione `BUONA`, reviewer dichiarato `marco` e latenza misurata 10 s; receipt e tabella sono in `P:\Comune\Me.Mo.Ri.a\risultati\runs\t49w-bendini-existing-run-20261108/`. La preview del piano è stata saltata (`profile_not_found`): l'indice contiene il profilo, ma il suo seed è il CSV legacy `ricerche\\caduti_purocielo.csv`, escluso dal planner per default. `execution_allowed=false`; nessuna ricerca è partita. T49 resta aperto per risolvere l'eleggibilità del profilo o selezionare materiale idoneo. `BUONA` non autorizza una ricerca: action, fonte/strategia e query devono essere autorizzate esplicitamente. I comandi e i limiti sono descritti in `docs/playbooks/codex-person-profile-feedback-loop-core.md` e `docs/playbooks/online-source-research-review.md`.

La slice T48j aggiunge il runner Place offline
`python -m caduti_fonti_report.document_analysis.place_preview_pipeline`.
Compone menzioni, link Place e CandidatePlaceUpdate da path espliciti con
manifest hash-bound e guard sull'associazione indice/file. Gate mirato: 3 test
PASS, con retry immutabile, output isolato e input invariati. Nessun claim viene
estratto e il catalogo SourceDocument non viene consultato; T48 resta aperto per
integrazione root/pipeline e catalog lookup.

T48k ora richiede nei due runner `--source-documents-db`, SQLite esistente e
sola lettura. Ogni ID citato dai claim o segmenti deve esistere in
`source_documents.document_id`; il manifest lega hash catalogo e ID risolti.
Gate: 3 test resolver, 10 runner evento e 4 runner Place PASS. Verifica solo
l'esistenza dell'ID, non la validita' del contenuto o della fonte. Le lacune
di integrazione e tracciamento review sono chiuse nei passi T48l e T48m.

T48l ha aggiunto `memoria documents place-preview` e `event-preview`, con path
espliciti per segmenti, indice, entità, claim, catalogo SQLite e output. I
comandi mostrano manifest e conteggi; nessun apply o write canonico. Gate: 3 test
CLI, 10 runner evento e 4 runner Place PASS; help e py_compile PASS. Per questi
test è stato usato Python 3.13 di sistema, perché la `.venv` non importa
`PIL._imaging` già richiesto dal modulo CLI. Il tracciamento della review è
completato dal successivo T48m.

T48m aggiunge `memoria documents preview-review-template` e
`preview-review-record`: decisioni complete, reviewer e timestamp timezone-aware
sono richiesti per ogni link/update. Gate: 5 test review PASS su fixture Place ed
Event; incompletezza, timestamp senza timezone e artifact alterato falliscono.
La receipt non autentica l'identita' e non modifica dati canonici. T49 resta
aperto per misure reali comparabili; non e' stato avviato in questa sequenza.

T49a-e coprono outcome tracciati, tempi di review dichiarati, readiness delle
sessioni e delta assoluti candidate-baseline su task hash uguali con quality gate
passato. Il gate recente passa 16 evaluation, 7 triage e 3 test T31; T49 resta
aperto finche' non sono disponibili misure reali comparabili. Latenza, conflitti,
token e costi assenti restano `unavailable`; i delta di fixture non attestano
risparmi.

Esito ricerca Bendini 2026-11-08: le quattro varianti autorizzate sono state
inviate a un motore web generale; Paese.app indicizza “Ateo Bendini, 1909,
Imola” solo come candidato esterno. Non e' emersa una scheda nominativa dei due
archivi. Questa non ha eseguito i connettori locali: `profiles_runner.py` e i
connettori esistono, incluso l'handoff Playwright SPID/CIE a login umano, ma il
launcher `memoria` non li espone e il wrapper storico invoca `python -m`.
Inoltre `profiles_runner` seleziona solo il primo tentativo pianificato, senza
selettore di attempt ID. Nessun SourceDocument, claim o modifica profilo. Il
prossimo prerequisito e aggiungere al launcher l'invocazione dei connettori e la
selezione esplicita dei quattro tentativi; poi completare la ricerca e la
registrazione con i passaggi umani previsti per SPID/CIE.

T49u ora colma quel prerequisito: `memoria sources online run` accetta gli
attempt ID dichiarati per una fonte e un profilo, prevalidandoli prima di
browser, cache o rete. I tentativi non selezionati restano esclusi; il login
SPID/CIE resta manuale. Gate: 34 test/8 subtest, launcher subprocess offline,
Ruff import check e `git diff --check` PASS. Le quattro ricerche reali non sono
ancora state lanciate; prossimo passo: eseguirle con i quattro ID autorizzati,
registrando solo pagine di dettaglio identificabili e consultabili.

T49v completato tramite `memoria sources online run`: i due attempt Storia
convergono sulla pagina persona `Ateo Bendini`; per Partigiani il primo ha
restituito la scheda `Bendini, Walter Ateo`, il secondo una pagina generica del
portale senza dettaglio persona. Sono registrati due SourceDocument unici in
`P:\Comune\Me.Mo.Ri.a\database\evidence.sqlite`, entrambi `unreviewed` e
`excerpt_only`; la scheda generica non e' stata registrata. Gli output e i
documenti acquisiti sono in
`P:\Comune\Me.Mo.Ri.a\risultati\runs\t49-bendini-four-searches-20261108\`.
Il report contiene claim candidate non promosse; nessun fatto o profilo
canonico e' stato modificato. La review umana T49 resta un passaggio separato.

T49x-z (2026-11-08) proseguono il percorso sui due SourceDocument, senza
riaprire la ricerca. T49x aggiunge il supporto ai sidecar online YAML in
`memoria documents text-extract`: 7 test mirati PASS; i due testi estratti
mantengono ID, URL, titolo, tipo, stato `unreviewed` e digest. T49y compone
10 menzioni candidate dai due testi, con claim extraction disabilitata; sono
presenti falsi positivi e nessuna menzione equivale a identità. T49z produce
una action `Walter Ateo` collegata al profilo solo come candidata e una
review-only plan hash-bound. Il wizard ha registrato `BUONA` con reviewer
dichiarato `marco` e latenza misurata 73 s; la decisione valuta l'utilità
dell'action, non l'identità né l'autorizzazione alla ricerca. Il piano elenca
anche `solo-cognome-contains`, già escluso dall'utente: non va eseguito. I
quattro attempt autorizzati sono già stati consumati; nessuna nuova query è
partita. Artifact in `t49x-text-extract-v2/`, `t49y-mention-preview/` e
`t49z-feedback-preview/`; nessun claim o profilo canonico è stato modificato.

La run T47 `t47-bendini-online-offline-20261107` e' auditata nel workspace
esterno. CSV e DOCX locali sono hash-bound ai rispettivi ID; una pagina
`storia_memoria_bo` gia' acquisita e' collegata allo stesso profilo. Una ricerca
limitata al dominio ha trovato un PDF candidato con date divergenti: il PDF non
e' stato acquisito come SourceDocument e tutte le letture restano `unreviewed`.
Feedback `needs_manual_review`; nessuna modifica al profilo canonico o al
descriptor attivo. Gli ID citati non sono righe dell'attuale `evidence.sqlite`.

Il contratto e l'esito T46 v1.1 sono in
`docs/ocr-source-document-integration-contract.md`. Il gate mirato passa: 9
test del bridge, 27 test CLI e 5 test SQLite, oltre alle verifiche T45 di
non-promozione, import candidate-only, T31, batch T36 e Tesseract. Il test T31
è collezionato sia da unittest sia da pytest; il file
`test_cli_paths.py` è pytest-only e il suo unico test è un placeholder, non una
verifica dei path CLI. Il caso batch con `raw_file` Windows e backslash passa.
I due fixture legacy di `test_document_ocr_batch.py` sono stati aggiornati con
JPEG valido e output OCR sufficiente; la suite passa 7/7.

Il pilot OCR provisional T42 e' **chiuso nel suo scope**, ma cutoff 1.0 e'
non discriminante e non prova accuratezza o gate formale T41 (5%/95%). Non
bloccare il nuovo percorso storico in attesa del gate statistico; non usare
provisional come approvazione di claim. La storia OCR sotto resta archivio di
decisioni, non istruzioni correnti da rileggere integralmente.

Per nuove sessioni Codex, routing v3.1, parent diretto per task brevi, skill OCR
solo su richiesta e scelta del prossimo task dalla roadmap; non riaprire T29-T34.

---


## Consumo end-to-end della soglia T42 - 2026-11-01

**Stato: tuning provisional chiuso** per il solo scope tedesco/PP-OCRv5/
`numbered_report`, dopo dieci review manuali. Riaprire il tuning soltanto se
cambia lo scope o se una decisione utente richiede di sostituire la policy.

OcrWorkflow v1.4 accetta `provisional_threshold: {path, sha256}` nel manifest.
Dopo T36/T37, Tesseract e la composizione del package, calcola per ogni pagina
candidate assessment, risk features, score e decisione contro l'artifact congelato.
Le pagine accepted terminano come `completed_provisional_auto_validated`; pagine
non scorable, fuori scope o oltre cutoff restano nella coda manuale. Il report
workflow espone gli esiti per pagina e il nuovo stage e' hash-bound/resumable.
`machine_pass`, `human_verified` e claim restano disabilitati. Col cutoff T42
`1.0`: tutti i 10 score T42 in scope sono accepted, quindi la quota manuale del
pilot è 0%. Il cutoff non discrimina il dominio dello score; è mantenuto per
rispettare il limite operativo di review manuale, fissato al massimo al 3%.
Se i casi non scorable o fuori scope superano quel limite, il workflow blocca
la richiesta di review e segnala `manual_review_cap_exceeded`. Il gate formale
5%/95% resta distinto.

## Decisione operativa T41: chiusura con 10 conferme - 2026-10-31

Su indicazione esplicita dell'utente, il tuning operativo potrà chiudersi dopo
**10 conferme manuali page-level totali**; non sono richieste 80 conferme per
strato né un holdout per questo percorso rapido. Questa è una policy pragmatica
per scegliere un cutoff empirico e non dimostra il precedente target del 5% di
false acceptance al 95%. Non riportare quel target come soddisfatto.

Le dieci pagine devono essere distinte, con immagine, candidata OCR/struttura,
reference, evaluation materiale e score legati ai rispettivi hash. Congelare la
lista prima delle conferme; mantenere nel conteggio anche gli esiti oltre il
limite. Il limite per singola pagina resta il 2%. Il cutoff provvisorio è il
più alto score che non accetta nessun caso sopra quel limite, includendo tutti
i casi a pari score. Se nessun cutoff separa gli esiti, il campione di dieci
chiude comunque la decisione con esito no-go, senza raccogliere casi aggiuntivi
automaticamente.

Il cutoff vale soltanto per i profili di lingua, layout e motore rappresentati
nelle dieci pagine; non generalizzarlo agli strati assenti o sottorappresentati.
Questa modalità non è l'audit statistico formale e non va chiamata holdout. Il
percorso rigoroso 5%/95% resta disponibile come opzione distinta. La CLI offre
ora `ocr-threshold-provisional-calibrate` per congelare l'artifact empirico dopo
esattamente dieci conferme e `ocr-threshold-provisional-evaluate` per emettere
una disposition scoped da `OcrRiskScore`. `ocr-threshold-provisional-dataset`
converte il modulo compilato in dataset verificando gli hash di sample, package,
candidata, feature e score. Se una pagina è stata verificata ma non è
accuracy-eligible, le dieci review si chiudono comunque con no-go e senza
richiedere altri casi. La disposition abilita `auto_validation_enabled` solo
per `provisional_auto_accept` nel cutoff e scope congelati. Non imposta
`machine_pass`, `human_verified` o estrazione claim; non prova una garanzia
5%/95% e lascia in review manuale i casi fuori scope, sopra cutoff o non
adjudicabili. Il percorso rigoroso resta invariato.

### Esito del pilot T42 a dieci review - 2026-11-01

Le dieci pagine sono state revisionate una per volta in conversazione, senza
richiedere all'utente di compilare il modulo JSON. Le correzioni e le note sono
state legate alla scheda di conferma; TIFF e candidata OCR originale sono
rimasti invariati. Il CLI ha costruito il dataset hash-bound e congelato il
cutoff provisional: 10/10 casi eleggibili, 0 breach del limite operativo per
pagina, cutoff `1.0`, stato `provisional_cutoff_frozen`. Il consumer ha restituito
`provisional_auto_accept` per tutti i dieci score nel solo scope tedesco,
PP-OCRv5, `numbered_report`. Una correzione intermedia aveva abbassato il cutoff
a `0.8333`, lasciando 4/10 pagine in review manuale. Su richiesta utente di non
superare il 2-3% di review manuali, il cutoff è stato riportato a `1.0`: i 10
casi osservati sono accepted e score 1.0 non viene escluso.

La review conversazionale ha registrato correzioni e problemi di struttura; i
denominatori sono le stime precompilate di parole candidate e i conteggi errore
sono conteggi operativi degli eventi di correzione, non un confronto con una
reference gold parola per parola. Il risultato e' quindi una decisione
pragmatica per il pilot: non dimostra un tasso formale di errore o il target
5%/95%. Il cutoff massimo `1.0` non discrimina gli score all'interno del campione;
non generalizzarlo fuori dallo scope dichiarato.

Quantificazione del pilot: 63 eventi di correzione su 11.616 parole candidate
stimate (~0,54% aggregato); la pagina col tasso osservato piu' alto ha 10 eventi
su 1.117 parole (~0,90%). Tutte le dieci pagine restano sotto il limite
operativo per pagina del 2%. La regola seleziona il massimo score osservato
senza accettare pagine oltre il 2%; sui dati disponibili questo restituisce
`1.0` e 0/10 pagine manuali. E' evidenza empirica del pilot, non una stima
statistica della quota d'errore futura.

Decisione utente 2026-11-01: attivare l'auto-validazione **solo nel ramo
provisional** per le decisioni accepted e mantenere la quota manuale sotto il
3%. T42 usa cutoff `1.0`, accetta tutti gli score validi nello scope e non
discrimina; la disposizione resta provisional e non equivale a `machine_pass`
formale, attestazione umana o autorizzazione a pubblicare fatti/claim.

Chiusura: il pilot è concluso con 63 eventi di correzione su 11.616 parole
candidate stimate (~0,54%) e massimo page-level 10/1.117 (~0,90%). Il CLI
consuma l'artifact in `documents process`; se la quota non accettata supera il
3%, blocca il batch invece di proseguire con una quota manuale oltre il limite.
Non sono richieste altre review per chiudere questo tuning operativo.

### Stato copertura protocollo OCR nel CLI - 2026-10-31

Con l'incremento T41, `ocr-lexicon-review`, `ocr-review-scaffold` e
`ocr-review-package` richiedono ora un `MilitaryGlossary` esplicito, versionato e
hash-bound; il glossario vuoto va dichiarato come `entries: []`. Il comando
`ocr-visual-correct` applica soltanto correzioni esplicite legate a osservazioni
visuali leggibili, produce una nuova struttura e Markdown e ri-audita il ledger.
`ocr-review-scaffold` accetta `--visual-ledger` per conservare osservazioni
complete e ri-auditate, mentre ricalcola il lessico e rigenera i template
layout/disposition legati ai nuovi hash.

Sequenza CLI verificata: `ocr-transform-batch` -> `ocr-transform-structure` ->
`tesseract-evidence-batch` -> `ocr-evidence-compare` -> `ocr-review-scaffold`
(include crop e template visuali) -> `hunspell-lexicon`/`lexicon-review`
con glossario esplicito -> `ocr-visual-review-audit`/`ocr-visual-correct` ->
`ocr-layout-audit`/`ocr-alert-dispositions-audit` -> `ocr-review` ->
`ocr-review-batch` -> `ocr-review-finalize`. Il percorso threshold è
`ocr-risk-features` -> `ocr-risk-score` -> `ocr-threshold-provisional-dataset`
-> `ocr-threshold-provisional-calibrate` -> `ocr-threshold-provisional-evaluate`;
il gate formale resta nei comandi
`ocr-threshold-calibration`/`ocr-threshold-audit`.

La catena già presente copre T36/T37, confronto PP-OCR/Tesseract, crop, struttura
Markdown, controlli di copertura/ordine/righe/celle, review residua raggruppata,
finalizer e audit batch. Il gate rigoroso 5%/95% resta separato dal cutoff
provisional. Il run reale T314 R1275 ha completato PP-OCRv5, Tesseract,
lessico/Hunspell, confronto e score CLI per 10 pagine. Il package hash-bound è
in `ocr-runs/t42-provisional-threshold-ten-pages-3800px-20261031/output/review-final`;
le 10 conferme umane sono state raccolte interattivamente e il cutoff è stato
calcolato. Il ciclo manuale e la calibrazione provisional sono conclusi; nessun
ulteriore campione è richiesto per questa decisione operativa.

## Aggiornamento policy T41 - 2026-10-31

Su richiesta dell'utente, il limite di errore materiale per pagina passa dall'1%
al **2%**: `material_word_error_count / reference_word_count <= 0.02`. Il
limite del rischio di false acceptance resta 5% con confidenza unilaterale 95%.
Il report readiness dello stesso giorno conserva i calcoli del rischio di
sistema, ma il suo giudizio di breach per pagina va ricalcolato con il nuovo
limite. Questa tolleranza non e' un cutoff OCR e non abilita l'auto-validazione.

## Numeri riconciliati dagli artifact esistenti - 2026-10-31

| Pagina/configurazione | Reference e metriche esistenti | Conteggio materiale adjudicato | Score T41 legato ai byte |
|---|---|---:|---|
| `00598` PP-OCRv5 | Reference verificata; 263 parole | 1/263 = **0,38%**, entro il 2% (massimo 5 parole intere) | assente (`risk_score: null`) |
| `00150` PP-OCRv5 | Reference verificata; 50 edit WER su 394 parole (**12,69%**) | non adjudicato materialmente | assente |
| `00150` Tesseract | Stessa pagina/reference; 152 edit WER su 394 (**38,58%**) | non adjudicato materialmente | assente |
| `00415` PP-OCRv5 | Reference verificata; 9 edit WER su 381 parole (**2,36%**) | non adjudicato materialmente | assente |
| `00007` PP-OCRv5 | Reference verificata; 31 edit WER su 341 parole (**9,09%**) | non adjudicato materialmente | assente |

WER/CER sono metriche descrittive e non sostituiscono il conteggio di errori
materiali. Le due configurazioni di `00150` sono una pagina/un documento, non
due osservazioni indipendenti. Il risultato verificabile è **1 pagina con
conteggio materiale adjudicato e 0 casi con score di rischio T41 associato**;
non esiste quindi alcuna coppia score/label eleggibile per selezionare un
cutoff. `00312` e `01000` hanno review parziali, `00750` è un candidato non
verificato, e non entrano nel conteggio. Il precedente artifact readiness resta
valido per i requisiti statistici e per il gap di frame, ma il suo giudizio per
pagina è basato sull'1% allora in vigore.

SHA-256 dei report letti: proposal `00598`
`2861fe2b996af81bebb83c8cd2c65d876aa8f164ba952ff84cf6b6e80d78a80f`;
comparison `00150` `30e3a6a909decd17dd8bc1f3415af22048f379882ed0e8354265a35710e9b7e1`;
evaluation `00415` `e57e152bd15b462263e3e2f41bce5265e20c3bdbf1bc0d7d5f737e1bae9b4878`;
evaluation `00007` `80164b3a1723776c9863fc14348a95a17c060d7c9d8215d97c9a39c2923d0b6c`.

## Esito del gate readiness aggiornato al 2% - 2026-10-31

| Gate | Dato attuale | Requisito | Esito |
|---|---:|---:|---|
| Pagine con conteggio materiale adjudicato | 1 (`00598`), 0 sopra il 2% | Etichette verificate accoppiate a score per calibration | insufficiente |
| Casi calibration con score T41 provenance-bound | 0 | 80 accettati per ciascuno dei 3 strati, con 0 breach | no-go |
| Holdout indipendente | non consultato | 80 accettati per strato dopo freeze, con limite superiore entro il 5% | da tenere chiuso |
| Accettati complessivi a zero breach | 0 eleggibili con score | 480 (80 x 3 strati x 2 partizioni) | gap 480 |
| Frame TIFF classificato corrente | prose 187; tabella 437; manoscritto-low 7 | almeno 160 raw per strato solo assumendo 100% acceptance | gap di 153 raw handwritten-low |
| Nuovi candidati immagine | 13.298 metadati; 0 accuracy-eligible | classificazione e reference verificata | non utilizzabili ancora |

Conclusione: il **limite di qualità per pagina è fissato al 2%**, ma i dati non
supportano alcun cutoff di score. Il ricalcolo documentato qui lascia
`score_cutoff: null`, `machine_pass: false` e `auto_validation_enabled: false`;
il JSON sorgente resta il report storico con la policy dell'1%. L'1/1
page-label osservata entro il 2% non
stima il rischio di false acceptance. Il gate 5% con confidenza 95% resta
invariato; il minimo 80 per strato/partizione non cambia alzando il limite di
errore della singola pagina.

**Decisione:** chiusa la scelta del limite pagina; tuning del cutoff e
auto-accettazione restano no-go. Gli **80 non bastano da soli** a chiudere
l'automazione: sono il minimo teorico per ciascuno strato in calibration e, dopo
il freeze del cutoff, in un holdout indipendente nuovo, assumendo zero breach.
Una o più pagine oltre il 2% possono richiedere più casi; decide il limite
superiore binomiale, non il solo conteggio.

Per chiudere la validazione statistica servono quindi: 80 casi accettati in
ciascuno dei tre strati calibration e cutoff congelato; poi 80 casi accettati
per strato nell'holdout separato; bound unilaterale al 95% non superiore al 5%
sia in ogni strato sia sul totale. Il dataset deve riconciliare tutte le pagine
preregistrate e legare reference, score e immagini agli stessi hash. Anche un
esito holdout positivo oggi non attiva l'automazione: `ocr_threshold_audit`
restituisce `pilot_activation_eligible`, ma imposta comunque
`machine_pass: false` e `auto_validation_enabled: false`; serve un successivo
passaggio implementativo e operativo per consumare tale esito.

Nessun holdout è stato letto in questa fase.
Il readiness di base è `t41-threshold-readiness-20261031/threshold-readiness.json`
(SHA-256 `b51c2fae20eb90abb759206e0c8baed304a63598d4dd1c300a020d18fb8cc97c`).

## Audit del percorso OCR-to-transcription - 2026-10-31

**Non posso attestare che il protocollo OCR→trascrizione sia stato completato
sulla pagina 00598.** Il run T41
`t41-real-cli-inference-00598-20261018` ha completato T36, T37, Tesseract e la
costruzione del review package, ma si ferma a `awaiting_review`. In
`ocr_workflow.py` lo stage `review=completed` indica che il builder ha creato il
package; non indica che la revisione sia terminata. Il package T41 è
`template_incomplete`/`unreviewed` e lascia aperte le verifiche lessicali,
visuali e di layout.

La revisione più completa trovata è il batch T40
`ocr-review-batch-00598-20261017-final.json`, che lega una candidata corretta
distinta dagli output grezzi. Il batch passa gli 8 stage, riporta 46 alert
confermati visualmente, zero irrisolti e zero azioni manuali; il controllo
visuale è `complete_for_declared_units` e layout/dispositions sono
`complete_model_assisted`. Questo attesta una candidata pronta (`candidate_ready`),
non una trascrizione validata dall'utente: `human_verified=false`,
`review_status=unreviewed` e `semantic_accuracy_status=not_attested`.
Il report lessicale elenca 166 match esatti, 49 `not_found` e 20 fuzzy dal
lexicon Hunspell precedente; questi sono alert da verificare, non correzioni
automatiche né prova di copertura del dizionario completo.

| Passaggio definito | Evidenza T40/T41 | Stato audit |
|---|---|---|
| T36 PP-OCR → T37 evidence, struttura e Markdown | Eseguiti; gli hash grezzi T37 e le evidence di pagina coincidono tra i run | completato per generazione, non per accuratezza |
| Tesseract diagnostico e confronto | Evidence Tesseract presente e con hash coincidente | completato come seconda lettura |
| Package, crop/regioni e review visuale/layout | T40 lega una candidata corretta; batch visuale completo per le unità dichiarate, layout assistito dal modello | candidato pronto; manca attestazione umana dell'intera candidata |
| Hunspell, glossario e abbreviazioni | Lexicon Hunspell precedente; nessun glossario dichiarato; `abbreviation_check=not_run` | incompleto |
| Gate finale | Batch gate presente; nessun report `OcrReviewFinalization` trovato | finalizzazione non attestata |

La candidata T40 ha `candidate-structure.json` SHA-256
`60134c34f3a3e51bbbb7420b7b5704277c28a344809e51f74556612071df5b65` e
`candidate.md` SHA-256
`234ed17fb2cb33970dcef0fe49d25c6ec825a32771ea1b691c3d75effd1dfaea`.
Questi non sono gli hash della struttura e del Markdown grezzi T41. Le evidence
di input corrispondono, quindi si può ripartire dalla candidata T40 solo
ricollegando esplicitamente package e gate a questi hash; non si può trasferire
il suo esito agli output grezzi T41. Il manifest del package conserva
`template_incomplete` e va letto insieme al batch report, che lega gli input di
review completati.

**Conclusione operativa:** il flusso è stato eseguito fino a una candidata
corretta e a un batch gate, ma non fino a una trascrizione finale con verifica
lessicale completa, attestazione umana hash-bound e finalizer. Questo audit non
ha eseguito OCR, aperto immagini o consultato il holdout. I gap da chiudere per
00598 sono il controllo lessicale secondo la procedura corrente (inclusi
glossario/abbreviazioni), l'attestazione umana della candidata esatta e il
finalizer. Gli 80 casi restano il minimo statistico per strato in calibration
e, separatamente, nel nuovo holdout; non sostituiscono nessuno di questi
passaggi né attivano da soli l'auto-validazione.

### Regola di chiusura

Per il pilot rapido scelto dall'utente, fermarsi a dieci conferme manuali e
congelare il cutoff empirico (o registrare no-go se i punteggi non separano i
casi oltre il 2%). Non presentare questo risultato come garanzia di rischio.
Il limite del 2% resta la tolleranza materiale per pagina.

La chiusura statistica formale è distinta: il precedente gate richiede 80
pagine accettate per strato in calibration, cutoff congelato, poi 80 per strato
in un nuovo holdout indipendente, con zero breach per il minimo di 480 e limite
superiore unilaterale al 95% non oltre il 5%. Questo percorso non è necessario
per chiudere il pilot operativo a dieci casi, ma nessuna sua garanzia si
trasferisce al pilot rapido.

## Direzione confermata nella sessione - 2026-10-25

Il risultato OCR richiesto per ogni pagina è la trascrizione nella lingua
originale insieme alla sua `DocumentStructure` e al Markdown derivato. Il
percorso primario resta PP-OCRv5 T36 → T37; Tesseract è una seconda lettura
diagnostica per confronto, non sostituisce la trascrizione primaria né alimenta
T37. L'uso di un LLM/VLM è opzionale: si valuta solo se un dubbio misurato lo
giustifica, senza renderlo prerequisito del flusso.

L'obiettivo di ridurre a zero la revisione manuale resta condizionato a una
soglia dimostrata su reference adjudicate e holdout indipendente. Non è ancora
raggiunto: gli output reali disponibili restano esplorativi/unreviewed e la
soglia 2%/5% non è calibrata. I pochi token del precedente Tesseract grezzo non
sono un motivo per ricominciare il tuning: nel pilot JPG documentato T36
PP-OCRv5 ha riconosciuto 98 e 343 token sulle stesse due pagine che Tesseract
grezzo aveva reso con 3 e 8; il confronto è diagnostico e non prova accuratezza.
La successiva versione v1.3 è stata verificata solo offline con fixture e
runner iniettati, non ancora validata su un corpus reale.

Riprendere dal gate di qualificazione visuale e lessicale della candidata
coorte JPG, verificando prima gli artifact già disponibili e i dubbi effettivi.
Non ripetere la classificazione visiva dei 995 TIFF né il pilot esplorativo di
10 JPG; quelle attività non sono necessarie per integrare il workflow v1.3 o
stabilire il prossimo gate.

## Esito review esplorativa JPG e gate soglia - 2026-10-30

La candidata visuale/lessicale dei due JPG esistenti e' stata salvata fuori dal
repository in `D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t43-jpg-review-20261030`.
Tutte le 51/59 regioni hanno copertura unica nelle rispettive strutture; le
candidate restano `unverified_model_assisted`, senza promozione a reference gold.
Hunspell `de_DE-frami-modern` (LibreOffice dictionaries 26.8.0.3, spylls 0.1.7)
e i due glossari tedeschi espliciti sono stati applicati ai testi candidati
esatti. I report lessicali e la classificazione per forma/occorrenza sono nei
sidecar runtime. `not_found` e fuzzy restano alert, non correzioni; la firma
della pagina 0051 resta illeggibile.

Il gate T41 e' **no-go**: cinque reference storiche human-verified non sono
dimostrate come membri della calibration corrente e non forniscono adjudication
completa delle parole materialmente errate; non esiste uno score/cutoff
calibrato e congelato. Nessun holdout e' stato consultato. `machine_pass` e
auto-validation restano disabilitati; occorre completare reference e calibration
prima di congelare score/cutoff e valutare un holdout indipendente.

La review calibration-only di `T314-1275-00598` ha prodotto una proposta
preview-only in `ocr-runs/t41-00598-material-error-review-20261030`. I tre diff
originari sono stati riconciliati con immagine, struttura revisionata e Tesseract;
la verifica ha inoltre rilevato una possibile discrepanza condivisa tra immagine,
PP-OCR e reference umana. Dopo l'adjudication dell'utente, la proposta registra
un errore materiale: 1/263 = 0,38%, entro il limite per-pagina dell'1%. La
reference originale resta invariata. Il risultato rispetta anche il limite
aggiornato al 2%. Riguarda una sola pagina e
non calibra score/cutoff né abilita l'autovalidazione; il holdout non e' stato
consultato.

### Inventario candidati per estendere il frame T41 - 2026-10-30

Creato fuori dal repository un inventario metadati di 13.298 immagini candidate
nelle famiglie locali `RH 20-10_199` (87), `RH 20-14_46` (912),
`RH 26-305_28_305 div_5-12-44_8-4-45` (108), `T311 R8` (37), file immagine
alla radice (80), `T314 R1275` non presenti nel catalogo (4) e
`wwii.germandocsinrussia.org` (12.070). Il catalogo visuale dei 995 TIFF
esistenti e' stato riusato senza rileggere i byte; il digest canonico del nuovo
inventario e' `0008db13fc61b5062c9c39e2954e850f7bbb5b0a8227b6d18b8b4bd47ce6e77e`.
Zero errori di metadati e zero percorsi duplicati. Non sono state lette immagini,
eseguiti OCR, consultate reference/holdout o create label: questi file sono
candidati, non ancora un frame classificato o una coorte. Gli SHA-256 dei byte
verranno fissati soltanto per i candidati selezionati prima della review.

### Screening visuale delle famiglie candidate - 2026-10-30

Un campione casuale con seed `20261030` ha esaminato 5 immagini per ciascuna
delle 6 famiglie non-T314 (30 in totale), legate a sorgente e preview con
SHA-256. I contact sheet mostrano famiglie eterogenee e perlopiù dattiloscritte,
con moduli, tabelle, pagine a basso contrasto e annotazioni; compare una scheda
breve manoscritta, ma nessuna evidenza sufficiente di uno strato
`deu-handwritten-low` rappresentativo. Le osservazioni sono screening
esplorativo dell'assistente, non label gold e non stime di prevalenza. Non sono
stati eseguiti OCR o inferenza Qwen, né consultati reference o holdout. Il
preflight Ollama WSL ha restituito `0.34.2` e i tag vision Qwen3-VL 4B/8B; non
esiste ancora un benchmark page-classification task-matched per usare il modello
come triage affidabile.

Il cutoff resta **no-go**: i 13.298 candidati non sono classificati né
accuracy-eligible, mentre il frame visuale corrente ha solo 7 pagine
`deu-handwritten-low`. Per sostenere il gate statistico servono almeno 80
pagine accettate per strato nella calibration e 80 nell'holdout indipendente;
prima servono una classificazione riproducibile del frame, reference
human-verified e score legati agli stessi byte. La singola pagina 00598 non
stima il rischio di false acceptance e non consente di congelare una soglia.

### Audit readiness soglia T41 - 2026-10-31

Il report calibration-only
`ocr-runs/t41-threshold-readiness-20261031/threshold-readiness.json` conclude
`no_go_no_supported_cutoff` usando la policy allora vigente dell'1% per pagina.
La pagina 00598 conta 1 errore materiale su 263 parole (0,38%), entro anche il
limite aggiornato al 2%, ma non ha uno score calibration
congelabile e non stima il rischio di false acceptance. Il pacchetto 00150 resta
`diagnostic-only`/`unreviewed`; nei soli input verificati non c'e' un dataset
`OcrAutoValidationCalibration` completo con score e label accuracy-eligible.

Con i tre strati pre-dichiarati (`deu-prose-medium`, `deu-table-medium`,
`deu-handwritten-low`), il bound Clopper-Pearson unilaterale al 95% con
correzione Bonferroni richiede almeno 80 pagine accettate per strato in ciascuna
partizione: almeno 480 casi accettati complessivi tra calibration e holdout se
non ci sono breach. Il frame attuale ha 187 prose-medium, 437 table-medium e
solo 7 handwritten-low; quest'ultimo richiede almeno 153 pagine grezze in piu'
prima di eventuali rifiuti. I 13.298 file aggiunti sono metadati candidati e il
campione visuale di 30 pagine e' esplorativo: nessuno dei due fornisce label
accuracy-eligible. Cutoff null, `machine_pass=false`,
`auto_validation_enabled=false`; nessun holdout e' stato consultato. Il tuning
OCR resta aperto finche' non esistono classi/score verificati e reference
sufficienti in tutti gli strati.

## Orchestrazione OCR nativa TIFF/JPEG v1.3 - 2026-10-22

OcrWorkflow v1.3 compone T36/T37, Tesseract raw-native v1.1 e preparazione
del package di review su TIFF/JPEG. Conserva i campi e i lessici espliciti
v1.2; v1.1/v1.2 rimangono TIFF-only. I raw restano byte-identici, i crop
derivano dalle coordinate originali e i locator JPEG dichiarano `image/jpeg`.
I retry Tesseract cambiano soltanto PSM sullo stesso file; un diagnostico
non confrontabile produce `partial_unreviewed` e blocca evidence/review.
Preview e preflight non avviano inferenza; apply e resume mantengono request,
checkpoint e inventari hash, senza ripetere inferenza sugli stage completi.

Verifica esclusivamente offline con immagini sintetiche e runner iniettati:
JPG/JPEG validi, batch misto TIFF/JPEG, input malformati/EXIF non ammessi,
request o sorgenti modificati e diagnostici insufficienti.
Gate mirato: 37 test workflow e 8 test dispatcher CLI superati;
`git diff --check` pulito. Nessuna OCR sul
corpus, accesso a holdout o riclassificazione dei 995 TIFF. Il workflow termina
`awaiting_review` soltanto per la preparazione degli artifact: non misura
accuratezza e non chiude il gate visuale JPEG o la calibrazione T41.
`machine_pass` e `auto_validation_enabled` restano false.

## Workflow OCR v1.0 nativo per JPG/JPEG - 2026-10-21

Il batch T36 e OcrWorkflow v1.0 ora accettano JPG/JPEG nativi, preservano
l'hash byte-level del sorgente e le coordinate del raster, e rifiutano JPEG con
orientamento EXIF diverso da 1. I rami v1.1/v1.2 con Tesseract/review restano
TIFF-only. T37 produce evidence JSON, DocumentStructure JSON e Markdown
dall'output OCR full-page dichiarato; non fonde i tile.

Verifica offline: 72 test mirati passati tra workflow, batch, pilot, struttura
e dispatcher CLI; quality review indipendente: altri 8 test passati.

Prova reale isolata T36->T37 su due JPG gia classificati nel pilot esplorativo:
RH_26_305_28_0051 (lista) e RH_26_305_28_0067 (prosa numerata). T36 ha
completato 18 target OCR in 647,24 s, senza errori o riusi. T37 ha prodotto per
entrambi evidence, struttura e Markdown: rispettivamente 51 regioni/38 blocchi
e 59 regioni/59 blocchi. Gli hash di raw.jpg coincidono con quelli dei JPG
sorgente. La lettura PP-OCRv5 raw contiene rispettivamente 98 e 343 token
riconosciuti, contro i 3 e 8 del precedente Tesseract grezzo: questo conferma
che il pilot precedente usava il percorso sbagliato, ma non misura accuratezza.
Il run termina completed_unreviewed; machine_pass e
auto_validation_enabled restano false.

Run: `D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t43-jpg-t36-t37-20261021`.
La classificazione dei 995 TIFF non e' stata ripetuta. Il cutoff 1%/5% resta
non calibrato: la prova JPG e' esplorativa e non sostituisce reference adjudicate
o holdout indipendente.

## Secondo motore Tesseract raw-native per TIFF/JPEG - 2026-10-22

Il batch Tesseract accetta ora `TesseractPageBatchManifest` v1.1 con `raw_image`
per TIFF/JPEG nativi; il contratto v1.0 `raw_tiff` resta invariato. Il path
valida formato reale, frame singolo, EXIF JPEG assente/1, dimensioni e hash prima
dell'inferenza. I retry possono cambiare PSM ma non alterare i pixel; un caso che
richiede preprocessing resta `diagnostic_insufficient` e non entra nel confronto.

Gate offline: 62 test mirati superati e review indipendente di 12 test senza
blocchi; `git diff --check` pulito. Fixture JPEG arrivano a
`OcrPageEvidence` con byte sorgente invariati e nessuna conversione TIFF.
Nessuna OCR sul corpus, nessuna reference/holdout letta, nessuna classificazione
dei 995 TIFF ripetuta; machine pass e auto-validazione restano false.

Inventario di disponibilita' (solo percorsi/estensioni): il data root contiene
999 TIFF (995 nel catalogo esistente, due unici fuori catalogo e due copie) e
13.240 JPG piu' 65 JPEG. Il catalogo resta riutilizzabile; nessuna etichetta di
layout o indipendenza e' inferita dal nome file. Review package/scaffold e
workflow nativo sono ora disponibili come preparazione; restano da estendere
i gate visuali JPEG prima di selezionare una coorte. Le 10 pagine del pilot
restano fuori dal futuro holdout.

## Inferenza OCR reale dal CLI - 2026-10-18

Per verificare l'inferenza end-to-end, `documents process --workflow-manifest`
e' stato eseguito con `--apply` su una nuova destinazione runtime isolata, per la
sola pagina reale `T314-1275-00598`. La preview indicava una pagina pending e
zero riusi. Il run ha eseguito T36 PP-OCRv5 (10 chiamate OCR, una pagina
completata, zero fallimenti e zero riusi), T37 raw e Tesseract (un successo,
zero errori), poi ha prodotto evidence diagnostiche e package di review. T36 ha
richiesto 385,15 secondi di elaborazione. Il workflow termina correttamente con
`awaiting_review`; il package resta `template_incomplete`/`unreviewed`.

Run esterno:
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-real-cli-inference-00598-20261018`.
Il nuovo manifest riporta `reused_page_count=0` e Tesseract `reused=false`:
l'output precedente non e' stato usato come risultato dell'inferenza. Questo
dimostra che il CLI esegue il riconoscimento reale, non l'accuratezza OCR.
`machine_pass` e `auto_validation_enabled` restano false. Il run e' uno smoke
isolato e non entra nel campione statistico; nessun holdout e' stato aperto.

## Audit degli ID della coorte calibration - 2026-10-18

L'utente ha confermato che, per questa coorte, ogni TIFF selezionato e' un
documento autonomo per ora. Gli ID esistenti `leaf:<page_id>` identificano quindi
le unita' indipendenti dichiarate per questo ciclo; non si deducono collegamenti
tra pagine dalla somiglianza dei nomi. Non serve un ulteriore registro per
questo assunto. L'inventario Tiff rimane il binding autorevole di page ID,
percorso e hash immagine.

La coorte resta `prepared` e non e' stata modificata o congelata. Il disegno
non copre tutti gli strati richiesti in entrambe le partizioni:
`deu-handwritten-prose-low` non compare nel holdout; la selezione e' purposive e
la numerosita' non sostiene ancora l'inferenza della soglia. Non avviare OCR
batch finche' il disegno preregistrato non e' completo e congelato. Il prossimo
passo e' espandere il campione calibration/holdout, conservando l'unita' singola
per pagina dichiarata dall'utente e senza usare risultati OCR per la selezione.

Screen TIFF-only: `T314-1275-00362` e' stato escluso per layout tabellare. In
seguito sono state create anteprime locali per tutti i 995 TIFF eleggibili del
frame completo, senza errori di lettura e senza eseguire OCR. La revisione dei
10 fogli di contatto mostra un solo caso chiaramente classificabile come prosa
manoscritta a bassa leggibilita': `T314-1275-00361`, gia' in calibration; non
emerge un caso indipendente da assegnare al holdout di questo strato. E' un
segnale di insufficienza della coorte, non una stima certificata di prevalenza.
Non aggiungere `deu-handwritten-prose-low` al perimetro di auto-validazione
senza un frame piu' ampio; mantenere queste pagine fuori dall'auto-accept e nel
flusso di review manuale. Nessuna pagina e' stata aggiunta alla coorte.

## Correzione di direzione: stato reale del processo OCR - 2026-10-18

La decisione di non ampliare la coorte riportata nel testo storico qui sotto e'
superata dall'audit aggiornato nella sezione precedente: il campione va ampliato
e preregistrato prima di avviare il batch di calibrazione.

Il censimento ha identificato e hashato 995 TIFF eleggibili; non ha eseguito OCR,
estratto trascrizioni o traduzioni, né verificato la struttura delle 995 pagine.
La coorte da 30 pagine è stata classificata visivamente per layout e leggibilità,
ma non processata OCR e le sue strutture non sono state confermate.

Nel CLI è implementata l'orchestrazione T36→T37→Tesseract con preparazione del
package di review visuale/lessicale. La prova reale documentata è una sola pagina,
`T314-1275-00598`: il workflow ha prodotto gli artefatti e si è fermato a
`awaiting_review`/`unreviewed`. Una precedente struttura della stessa scansione
era stata revisionata, ma quella conferma non chiude la review del nuovo run.
Esiste inoltre una bozza di traduzione italiana per `00150`, separata dal run OCR
e non approvata; la coorte corrente non ha traduzioni.

Inventario e coorte sono prerequisiti, non avanzamento del trattamento OCR. La
prossima priorità è riprendere il workflow concreto e completare il percorso CLI
dalla scansione alla preparazione e chiusura della review visuale/lessicale,
registrando gli artefatti e gli eventuali soli dubbi residui. Non ampliare ancora
il censimento o la coorte. Non dichiarare il processo OCR completato finché un
run reale non attraversa il flusso orchestrato e i suoi gate di review; lo smoke
test dimostra integrazione tecnica, non accuratezza né completamento sul corpus.

## Orchestrazione T36-T37 con ramo Tesseract - 2026-10-17

`documents process --workflow-manifest` supporta ora OcrWorkflow v1.0 e v1.1.
v1.0 mantiene il flusso T36→T37; v1.1 aggiunge Tesseract page-scoped come stage
diagnostico indipendente. T37 continua a consumare esclusivamente l'evidence
PP-OCRv5 di T36; il manifest Tesseract viene derivato dopo T36 e lega il digest
del manifest effettivamente prodotto.

Il preview v1.1 valida prima di ogni inferenza tutti i binding di TIFF, sidecar,
metadata, identita' e destinazioni, senza scrivere o inizializzare i runtime.
Apply esegue T36, poi T37 e Tesseract, con checkpoint e inventory distinti.
Resume riusa stage completi senza rilanciare i runtime; stage Tesseract partial
resta immutabile e i crash gap pubblicati senza checkpoint falliscono chiusi.
Gli output restano `diagnostic_only` e `unreviewed`; T36 partial blocca entrambi
gli stage successivi. Nessuna OCR reale e' stata eseguita.

Verifica offline: 15 test workflow, 4 test CLI e 12 test page-batch passano con
fixture sintetiche e runner finti. La prova concreta successiva e' registrata
piu' sotto.

### Smoke concreto del workflow v1.1 - 2026-10-17

Su richiesta dell'utente, il CLI ha eseguito il ciclo T36→T37→Tesseract sulla
sola pagina di calibrazione `T314-1275-00598`, esclusivamente per verificare
l'integrazione. La preview ha validato tutti i binding prima dell'inferenza.
L'apply ha completato tutti e tre gli stage; il resume successivo li ha riusati
senza rilanciare i runtime. T36 ha elaborato 10 target OCR in 412,14 secondi;
Tesseract ha registrato 1 successo e 0 errori. L'hash del TIFF sorgente e'
rimasto `2bbf335032236ebad42afae52c832ba2da301566a467fb765848619df0b0fd28`.

Run esterno: `D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t40-workflow-integration-smoke-00598-20261017`.
Il risultato resta `completed_unreviewed`: nessuna accuratezza e' stata
valutata, nessun confronto con reference e' stato svolto e non sono avvenute
review, promozioni o scritture canoniche. I manifest usati per il resume sono
in `C:\Users\info\AppData\Local\Temp\memoria-t40-workflow-smoke-00598`.

## OcrWorkflow v1.2: preparazione review nello stesso processo - 2026-10-17

`documents process --workflow-manifest` supporta v1.2 con una sezione `review`
che lega per ogni `page_id` un `OcrLanguageLexicon` e, facoltativamente, un
`MilitaryGlossary`, ciascuno con path e SHA-256. Il preflight controlla mappa,
contenuto, lingua, digest e collisioni con l'output prima di inizializzare i
runtime. Per mantenere le coordinate originali richieste dal ledger, v1.2 usa
T37 `raw`, Tesseract nella stessa lingua di T36 (accettando i codici equivalenti
come PP-OCR `de` e Tesseract `deu`), e disabilita preprocessing e
OCR per regione.

Quando aggiunge il locator `frame_index` alle copie evidence e structure, il
package rigenera il Markdown dalla struttura aggiornata. Così il gate di
candidate assessment vede riferimenti coerenti prima di bloccare sui template
visuali e lessicali ancora incompleti.

Dopo T36/T37/Tesseract, il workflow collega i testi Tesseract alle pagine T36
come evidence diagnostiche, poi produce `review/package-manifest.json`, crop,
review lessicale e template per ledger visuale, layout e disposition. Il package
è hash-bound e resta `template_incomplete`/`unreviewed`; il workflow termina con
`awaiting_review`. Il builder mantiene il proprio T37 nel package, distinto
dallo stage T37 del workflow, senza rilanciare OCR.

Preview non scrive e non invoca i runtime. Resume verifica i checkpoint e riusa
gli stage completi; i crash gap, package alterati e binding divergenti falliscono
chiusi. Dopo la compilazione dei sidecar di review, `documents ocr-review-finalize
--manifest <review/package-manifest.json> --final-manifest
<review/finalized-package-manifest.json> --output <review-batch-report.json>
--apply` ricalcola il gate in un'unica invocazione. Il finalizer rinfresca gli
hash solo per `lexicon_review`, `layout`, `ledger` e `dispositions`, scrivendo
un manifest derivato; ogni mutazione a TIFF, evidence, struttura, Markdown,
comparison o altri output blocca la finalizzazione. La preview esegue gli stessi
gate senza scrivere. Il manifest package originale resta immutato; dopo aver
editato template o finalizzato, non riprendere il workflow OCR originale. Nessun
esito attesta accuratezza, abilita auto-validation o promuove candidati.

I test v1.2 usano fixture e runtime finti: 24 test workflow e 6 test CLI
coprono preflight lessicale, preview, creazione package, ripresa senza OCR,
crash gap e rifiuto di artifact alterati. Nessuna OCR reale o osservazione
visuale viene simulata.

## Runner T36 manifest-driven con checkpoint per pagina - 2026-10-17

Il nuovo comando `documents ocr-transform-batch` legge un manifest v1.0 con
`page_id`, path TIFF esplicito e SHA-256. Il path relativo e' risolto dalla
directory del manifest; schema, ID unici case-insensitive, hash degli input e
destinazione vengono validati prima del runtime. La preview non scrive e non
inizializza Paddle.

Con `--apply`, ogni pagina viene elaborata in isolamento e riceve un checkpoint
atomico legato alla richiesta e all'inventario hash degli artifact. `--resume`
riusa solo pagine complete verificate; riprocessa pagine mancanti, interrotte o
fallite conservando l'audit dei tentativi precedenti. I checkpoint completi
alterati e le richieste divergenti falliscono chiusi. Il manifest batch resta
compatibile `OcrTransformPilot` v1.0; un run partial conserva le pagine fallite
senza varianti, e T37/Tesseract rifiutano il lotto incompleto. Output
`unreviewed`, senza machine pass o auto-validation.

I test usano tre TIFF sintetici e runner iniettato: 9 test core e 4 CLI passano;
8 regressioni del pilot CLI, 21 test pilot core, 5 test T37, 13 del bridge
Tesseract, help CLI, validator planner e `git diff --check` passano. Nessuna OCR
reale eseguita. Il pilot guida `ocr-transform-pilot` resta limitato a due TIFF;
Tesseract non e' ancora orchestrato nella stessa invocazione batch.

## Confine architetturale T40: T36-T37 e ramo Tesseract - 2026-10-17

La review dei writer e consumer conferma due rami distinti:

```text
T36 batch ───────────────────────→ T37 → DocumentStructure + Markdown
    └─ + ProcessedDocumentText ──→ bridge Tesseract → evidence diagnostiche
```

T37 deriva direttamente dalle evidence PP-OCRv5 del manifest T36; non consuma
l'evidence prodotta dal bridge Tesseract, che alimenta il confronto successivo.
Quindi il prossimo incremento CLI compone soltanto T36→T37 e aggiunge una
modalita' `documents process --workflow-manifest` alternativa alla discovery
per root, lasciando invariato il comando `documents process` esistente. Il wrapper
possiede request e stato workflow; i writer T36/T37 mantengono ownership esclusiva
dei rispettivi artifact e checkpoint. T37 richiede variante e profilo espliciti
per ogni pagina e resta atomico come lotto. T36 partial blocca T37 e produce un
workflow partial; resume verifica e riusa gli stage completi senza riscriverli.

Non invocare T36 in resume per ricostruire uno stage T37 gia' completo: il runner
T36 puo' aggiornare le metriche del manifest aggregato e cambiarne il digest. Un
manifest/stato stage discordante fallisce chiuso. L'orchestratore non ricostruisce
evidence e non richiama i comandi tramite subprocess.

L'incremento CLI T40 e' implementato: `documents process` accetta
`--workflow-manifest` al posto di `--root`, con manifest `OcrWorkflow` v1.0 che
lega hash del batch T36, modello/runtime locali, variante T37 e mappa esatta
`page_id=profile`. Preview non crea directory e non inizializza Paddle; `--apply`
compone i writer batch T36 e struttura T37 via API Python. T36 partial blocca
T37; resume verifica request e inventory, riusa gli stage completi senza
riscriverli e rifiuta crash gap o artifact alterati. Il percorso root storico
resta coperto dai test di regressione. Test core e CLI usano TIFF sintetici e
runner finti; nessuna OCR reale e' stata eseguita.

Il ramo Tesseract conserva il percorso legacy `documents process --root`. Per il
percorso page-scoped e' stato aggiunto `documents ocr-tesseract-page-batch`, che
usa un manifest dedicato legato dal digest al manifest T36. Il batch adatta ed
esegue OCR per TIFF raw dichiarati, senza comporre ancora T36, Tesseract e T37
nella stessa invocazione.

Review del contratto Tesseract page/document (2026-10-17): `page_id` T36 e
`source_document_id` restano identita' distinte; il bridge lega il testo
all'anchor T36 e rifiuta mismatch di TIFF/hash/frame. La registrazione attuale
scrive `ProcessedDocumentText` in `<source_id>/<source_document_id>.text.json`;
due pagine dello stesso documento collidono e la ricerca metadata per il solo
document ID puo' scegliere una fonte errata prima del controllo sidecar. Inoltre
un metadata mancante avvia estrazione sull'intera root.

Il micro-incremento metadata espliciti e' implementato: `register_document_transcription`
e `run_document_ocr` accettano il percorso opzionale hash-bound `metadata_path`,
`metadata_sha256` e `sidecar_sha256`. Il percorso esplicito valida classe, identita'
source/document, riferimenti a TIFF e sidecar e hash dell'immagine prima di
invocare Tesseract; metadata, TIFF e sidecar vengono ricontrollati dopo l'OCR e
prima della registrazione. Evita lookup ricorsivo ed estrazione globale; il
percorso legacy resta invariato. I test mirati passano: 7 di registrazione e 31
Tesseract; nessuna OCR reale e' stata eseguita. La provenance non viene promossa
ad `adapter_ready`.

Il runner page-scoped Tesseract e' implementato. Il manifest v1 copre esattamente
le pagine T36 completate e lega, per ciascun `page_id`, path/hash del TIFF raw,
sidecar YAML e metadata processato. Preflight verifica identita' source/document,
classe `image_scan`, riferimenti raw/sidecar, TIFF single-frame e digest prima di
qualsiasi inferenza; rifiuta tuple documentali duplicate e collisioni di input,
output o alias dopo normalizzazione Windows. JSON/YAML con chiavi duplicate,
manifest T36 partial e destinazioni nel repository falliscono chiusi.

Il comando `documents ocr-tesseract-page-batch` espone preview/apply e inoltra
lingua, eseguibile, PSM, OEM, DPI, preprocessing e OCR per regione al runner
esistente. Preview non scrive e non invoca Tesseract. Apply registra un
`ProcessedDocumentText` diagnostico e `unreviewed` per pagina; gli errori runtime
sono isolati, gli output sono esclusivi e il report conserva configurazione,
identita' e hash. 12 test sintetici con runner fake e i 31 test del runner OCR
passano; nessuna OCR reale e' stata eseguita.

Restano fuori da questa slice la composizione T36-Tesseract-T37, resume/checkpoint,
rollback globale del lotto e supporto a piu' pagine con la stessa tupla
source/document. Il preprocessing automatico puo' selezionare una variante
trasformata anche quando il flag esplicito e' false: la provenance originale viene
conservata e non si forza `adapter_ready`.

## Retry limitato e isolamento errori per pagina T36 - 2026-10-17

Il pilot `documents ocr-transform-pilot` accetta `--retry-limit 0|1` (default
`1`) e ritenta soltanto eccezioni del runner/materializzazione Paddle. Errori
deterministici di input o validazione non vengono ritentati. Se una pagina resta
in errore, i suoi artifact parziali sono rimossi, viene registrata come `failed`
e la seconda pagina continua. Il manifest e il checkpoint diventano `partial`,
il comando termina con exit 1 e il resume rifiuta quel lotto. T37 e il bridge
Tesseract falliscono chiusi sulle pagine incomplete.

La fingerprint include il limite retry. Audit e report registrano tentativi,
errori e tempi; nessun esito cambia lo stato `unreviewed`. Il pilot resta a due
TIFF: il runner manifest-driven multi-pagina e l'orchestrazione tra PP-OCRv5 e
Tesseract sono ancora da implementare.

## Checkpoint e metriche runtime del pilot T36 - 2026-10-17

`memoria documents ocr-transform-pilot --resume` ora riusa un run completato
solo se gli hash di input/modelli, lingua, tiling e opzioni coincidono con il
fingerprint registrato. Verifica checkpoint, manifest e inventario completo di
output senza inizializzare Paddle, scrivere o rilanciare inferenza. Run legacy,
parziali, alterati o con file aggiunti vengono rifiutati senza sovrascrittura.

Il manifest aggrega durata di processing, throughput per pagina e target e p95
nearest-rank della latenza target, includendo la materializzazione dell'output
Paddle. Inizializzazione runtime e serializzazione finale non rientrano nella
durata; costo e tempo di review restano `null`, non misurati. Restano fuori da
questa slice la ripresa parziale, retry e isolamento per pagina, e il pilot
continua ad accettare esattamente due TIFF.

## Evidence Tesseract dai run T36 - 2026-10-17

`memoria documents ocr-tesseract-from-t36` collega i `ProcessedDocumentText`
gia' prodotti da Tesseract alle pagine raw/full-page di un manifest T36 tramite
una mappa esplicita `page_id=path`. Verifica frame singolo, identita' byte per
byte col TIFF, digest e provenance, quindi crea nuove `OcrPageEvidence`
Tesseract diagnostiche e un `run-manifest.json` con input/output hash-bound.
Preview e' read-only; `--apply` pubblica atomicamente in una directory nuova.
Il comando non esegue OCR e non promuove risultati.

Resta da orchestrare in un'unica invocazione i runner OCR e i checkpoint/metriche
batch T40; la review umana e i gate finali restano separati.

## Gate batch finale OCR per pagina - 2026-10-17

`memoria documents ocr-review-batch` consuma `OcrReviewPackage` e ricalcola il
preflight finale per ogni pagina usando i dieci ruoli `review_inputs` con path e
SHA-256. Errori di package/digest bloccano prima del gate; una pagina bloccata
resta isolata e le altre vengono comunque valutate. Preview e' read-only;
`--apply` scrive solo un nuovo report aggregato, senza modificare package o
sidecar. Status, coda umana e diagnosi restano per pagina; nessun esito viene
promosso e `machine_pass`/auto-validation restano false.

Questo completa il preflight batch dei sidecar già compilati. `documents
ocr-review-finalize` collega il refresh hash consentito al gate batch senza
richiedere l'editing manuale del manifest. L'esecuzione PP-OCRv5/Tesseract resta
nel precedente `documents process --workflow-manifest`; la review usa i sidecar
mirati prodotti e compilati dopo quel run.

## Package CLI per T36/T37 e preparazione review - 2026-10-17

`memoria documents ocr-review-package` compone T37, confronto PP-OCRv5/Tesseract,
lessico e scaffold page-level da mappe esplicite. La slice supporta soltanto la
variante T36 `raw`: controlla manifest, digest e uguaglianza byte per byte col TIFF
e richiede un TIFF single-frame. Solo le copie distaccate per la review ricevono
`frame_index=0`; gli artifact T36/T37 originali mantengono la provenance. Preview
pulisce lo staging; `--apply` pubblica atomicamente in una directory nuova. Il
package resta incompleto e `unreviewed`; nessuna OCR o decisione umana/automatica
viene prodotta.

La CLI e lo scaffold rifiutano identita', input, mappe o frame incoerenti. Test
offline coprono byte-copy, frame singolo, confronto e hash degli artifact finali.
Il gate batch finale descritto sopra consuma il manifest generato dal package.

## Scaffold vincolato al confronto Tesseract - 2026-10-17

`memoria documents ocr-review-scaffold` ora richiede evidence Tesseract e report
`ocr-evidence-compare` correnti. Riusa la validazione del preflight per
verificare digest, path, engine, identita' pagina/TIFF e risultato ricalcolato
prima di creare lessico, crop e ledger incompleti. `scaffold-manifest.json`
registra path e digest del confronto e dell'evidence Tesseract insieme agli
input T37. Preview e' read-only; `--apply` crea solo artefatti nuovi e
incompleti. Nessuna OCR, selezione testuale o autorizzazione automatica.

I test usano fixture sintetiche. T36/T37, il confronto Tesseract e la review
umana restano fasi distinte; il preflight finale `ocr-review` continua a
ricalcolare i propri gate prima di preparare un'eventuale coda manuale.

## Gate Tesseract nel preflight page-level - 2026-10-17

`memoria documents ocr-review` richiede ora il report `ocr-evidence-compare` e
l'evidence Tesseract della stessa pagina. Il preflight verifica engine
`paddle-ocr-v5`/`tesseract`, identita' pagina e TIFF, percorsi e SHA-256 dei due
input, quindi ricalcola il confronto prima degli altri gate. Input assenti,
obsoleti o incoerenti bloccano la coda manuale. Un confronto valido resta
diagnostico: non attesta accuratezza, non seleziona il testo e non abilita
`machine_pass` o auto-validazione.

Test mirati usano solo fixture sintetiche. Restano distinti l'esecuzione dei
passaggi OCR/lessicali che producono gli artefatti richiesti e la review visuale
umana; questo gate non li esegue e non modifica raw OCR, reference o holdout.

## CLI T37 da pacchetto T36 - 2026-10-16

`memoria documents ocr-transform-structure` consuma un manifest T36 esistente,
accetta una variante full-page e il profilo per ogni pagina in modo esplicito,
verifica gli hash della scansione e della variante, poi genera sidecar
`OcrPageEvidence`, `DocumentStructure`, Markdown e un manifest di run legati al
digest d'ingresso. Preview read-only; `--apply` scrive in una directory nuova
esterna al repository.

Il report conserva gli output come `unreviewed` e mostra ancora pending il
confronto Tesseract, il controllo lessicale, copertura visuale, audit layout,
disposition degli alert e review page-level. Non abilita machine pass. Il package
CLI del 2026-10-17 collega T36/T37, confronto, lessico e scaffold; la review
umana e i gate finali restano separati e obbligatori.

## CLI per il pilot OCR T36 - 2026-10-16

`memoria documents ocr-transform-pilot` espone il pilot T36 PP-OCRv5 alla CLI
Python canonica: accetta i due TIFF guida espliciti, modelli locali dichiarati
e directory runtime nuova. La preview non carica Paddle, non inferisce e non
scrive; `--apply` produce trasformazioni, tile raw, evidence con coordinate e
provenance e un report. I risultati restano `unreviewed`; il comando non attesta
accuratezza e non abilita machine pass o auto-validation.

Questa e' la prima slice eseguibile del percorso CLI e non ancora l'orchestratore
end-to-end. Il prossimo incremento deve collegare evidence a struttura/Markdown,
confronto Tesseract, lessico e gate di review page-level, mantenendo ogni fase
obbligatoria fail-closed. VLM e soglia 5% restano fuori dal percorso.

## T41 doppia soglia CLI per qualità pagina e rischio di falsa accettazione - 2026-10-18

`documents ocr-threshold-audit` applica due soglie distinte. La qualità di una
pagina è misurata come `material_word_error_count / reference_word_count` e deve
restare entro l'1%. Un errore su 300 parole vale circa 0,33% e non fa fallire da
solo la pagina; quattro errori su 300 superano invece l'1%. Il conteggio usa
l'allineamento della candidata esatta alla reference verificata e comprende
sostituzioni, omissioni e aggiunte adjudicate come materiali.

La soglia di sistema resta il 5%: tra le pagine che lo score congelato avrebbe
auto-accettato, al massimo il 5% può superare il limite d'errore dell'1% per
pagina. L'audit calcola il limite superiore binomiale esatto unilaterale al 95%
per il campione aggregato e applica Bonferroni ai limiti per strato. Con zero
pagine oltre il limite servono almeno 59 pagine auto-accettate per sostenere il
target aggregato; gli strati possono richiederne di più.

Il codice di calibrazione applica anch'esso il bound per strato: con zero breach
servono almeno 86 pagine accettate in calibration e altre 86 in holdout per
ciascuno dei quattro strati attuali (688 casi accettati complessivi); con tre
strati il minimo e' 80 per partizione e strato. Qualunque breach richiede
campioni piu' grandi. Il feature bundle corrente non produce ancora uno score:
`risk_score` e `cutoff` restano null, quindi prima di calibrare va definita e
implementata una formula deterministica versionata.

Il dataset `OcrAutoValidationHoldout` v1.2 registra in `policy`
`max_page_material_word_error_rate: 0.01`,
`target_false_accept_page_rate: 0.05` e `confidence_level: 0.95`. Ogni caso
`human_verified`/`accuracy_eligible` riporta `material_word_error_count`,
`reference_word_count`, le categorie materiali, score e digest della reference
evaluation. Identità e digest della coorte restano verificati contro il manifest
holdout preregistrato v1.1. `schema_version` v1.1 non è compatibile con la nuova
unità di misura e non può sostenere questo audit.

Il report espone separatamente le pagine oltre l'1% e la loro quota tra le
auto-accettate. `auto_validation_enabled` e `machine_pass` restano `false`: le
soglie diventano operative solo dopo una calibrazione e un holdout indipendente
sufficienti per lingua e strato. La review è richiesta ai campioni di
calibrazione/audit e ai casi stimati sopra soglia o incerti, non a ogni scansione.

La review visuale T41 01000 resta incompleta e distinta da questo incremento:
189/189 regioni OCR sono collegate, ma mancano ancora confronto riproducibile
per blocco, controlli deterministici di ordine/righe/celle, classificazione
completa degli alert e report runtime integro. Non chiedere conferma umana né
promuovere la candidata 01000 finché tali passaggi non sono completati.

### Contratto di preregistrazione della coorte T41 - 2026-10-18

Il manifest `OcrAutoValidationHoldoutCohort` passa alla versione 1.1. L'audit
richiede frame e metodo di campionamento, unità di indipendenza a livello di
documento, definizioni esplicite degli strati per lingua/leggibilità/layout e
per ogni pagina motivazione di selezione, esposizione precedente ai motori e
trasformazioni applicate. I descrittori devono concordare con lo strato; hash
TIFF o documenti ripetuti vengono rifiutati per non trattare scansioni correlate
come prove indipendenti. Questa regola riduce la pseudoreplicazione entro lo
stesso documento, ma non dimostra indipendenza statistica tra documenti della
stessa serie, unità archivistica o processo di acquisizione.

Questo è il contratto e il suo controllo sintetico, non una coorte reale
congelata: non sono stati consultati output OCR o reference holdout e non è
stato prodotto uno score/cutoff calibrato. I due casi riservati 00072/00900
restano insufficienti per validare il target. Il holdout dovrà contenere un
numero adeguato di documenti indipendenti per ogni strato e una registrazione
separata della partizione di calibrazione. Le soglie 1%/5% e
`machine_pass=false` restano invariate.

### Feature OCR hash-bound per la calibrazione T41 - 2026-10-18

Il CLI `documents ocr-risk-features` ricalcola l'assessment candidato e il
confronto tra evidence usando i file esatti e ne verifica path, digest e identità
di pagina, frame e immagine. L'hash TIFF è ricalcolato dai byte sorgente e deve
corrispondere a tutte le evidence. Il bundle `OcrRiskFeatureBundle` v1.2
riporta diagnostiche numeriche versionate: issue e blocchi candidati, alert
lessicali, copertura delle regioni OCR già rilevate, accordi/disaccordi
one-to-one, componenti ambigue e regioni non abbinate. Report obsoleti, artefatti
modificati o destinazioni che collidono con gli input falliscono chiusi.
L'evidence PP-OCR T36 non sempre incorpora l'identificativo archivistico. Nei
workflow v1.1+ `ocr-tesseract-from-t36` ora trasferisce `source_document_id`
dalla pagina Tesseract già legata a sidecar, metadata e hash raster. In
`ocr-risk-features` l'identificativo viene ereditato dall'evidence Tesseract
destra solo se candidata e Tesseract hanno lo stesso `page_id` e hash immagine;
eventuali identificativi presenti ma discordanti sono rifiutati. Il bundle
registra ruolo, digest dell'evidence che fornisce l'identità e hash immagine.
Il bundle v1.2 aggiunge statistiche di confidence separate per lato
(media, mediana, p10 nearest-rank, minimo, massimo e copertura), conservando la
scala nativa e pesando ogni regione allo stesso modo (non per parole).
Scale mancanti o miste e valori invalidi non producono statistiche aggregate;
confidence assente è dichiarata `not_exposed`. Le confidence dei due motori non
vengono normalizzate né confrontate direttamente.

Queste sono feature descrittive, non uno score di rischio: `risk_score` e
`cutoff` restano null, `score_status=not_calibrated`, `machine_pass=false`.
Copertura e accordo tra motori non rilevano omissioni condivise e non attestano
accuratezza; le statistiche di confidence sono descrittive e non calibrate. Il
comando non lancia OCR o VLM e non legge reference/label; i test usano
esclusivamente TIFF sintetici. Prima di stimare pesi o cutoff servono conteggi
di errori materiali adjudicati sulle sole pagine di calibrazione.

### Baseline CLI dello score di rischio OCR - 2026-10-18

`documents ocr-risk-score --bundle <features.json> --output <score.json>`
calcola la baseline candidata `ocr-coverage-disagreement-max-v1` dal solo
`OcrRiskFeatureBundle` hash-bound. Definisce `D` come quota di disaccordi nei
match uno-a-uno e `C` come
uno meno la copertura delle regioni rilevate rappresentate nella candidata; lo
score è `max(D,C)`, con direzione `lower_is_safer`. La quota di regioni non
abbinate resta nel bundle ma non entra in questa versione. Il risultato lega
digest della formula e dei byte esatti del bundle e conserva identità e
componenti. Il comando verifica conteggi e rapporti; feature mancanti, issue di
assessment, denominatori zero o processo bloccato
producono `not_scorable`, mai score zero. `--apply` scrive un nuovo sidecar in
modo esclusivo e idempotente.

È un indice diagnostico non calibrato, non una probabilità di errore. `C` misura
solo copertura interna delle regioni già rilevate; non verifica la pagina e lo
score non rileva omissioni condivise dai due motori. Non usa reference,
confidence o label. I test sintetici verificano formula, provenienza, controlli
di coerenza e fail-closed; non costituiscono una calibrazione su OCR reale.
Cutoff resta null e `machine_pass`/
`auto_validation_enabled` restano false. Prima di collegarlo alla calibrazione
occorre verificare la separazione degli errori materiali adjudicati e congelare
il legame fra score-spec e ogni caso; se gli errori materiali con score zero
sono troppi, questa baseline non supporta l'auto-accettazione.

Per preparare l'adjudication dei campioni di calibrazione, `documents
ocr-material-error-draft --reference <reference.json> --evidence <evidence.json>
--structure <structure.json> --image <page.tif> --output <draft.json>` allinea
token reference ed evidence, ricalcola la struttura e lega TIFF, reference,
evidence e struttura con SHA-256. Le differenze sono localizzate a
`region_id`/bounding box; `material_word_error_count` e categoria restano null
finché non sono verificate visivamente sul TIFF/crop e rispetto agli output OCR
persistenti. La bozza è esterna al repository, preview read-only per default e
non certifica pagine senza differenze testuali come prive di errori strutturali.
Il campione documentato resta insufficiente per calibrare score o cutoff: le
cinque metriche reference non hanno label materiali e solo `00007` ha uno strato
attestato come preregistrato. Nessun holdout è stato consultato.

### Prova del CLI su OCR reale 00598 - 2026-10-18

Usati gli output PP-OCRv5 e Tesseract persistiti per `T314-1275-00598`, senza
rilanciare OCR. `documents ocr-material-error-draft` ha inizialmente rifiutato
una struttura non allineata; rieseguito con evidence e struttura T37 corrispondenti,
ha prodotto il sidecar esterno
`ocr-runs/t41-00598-ocr-structure-20261003/material-error-draft-calibration-20261018.json`
(SHA-256 `672be28bcb499fb490cbbacde83da3315cdfe4beabeffd393bdeb84ce6728eb`).
La bozza segnala tre differenze, tutte `pending_visual_adjudication`; conteggio e
categorie di errori materiali restano null. Il confronto visuale mirato mostra
che la regione `8` cade su una macchia chiara e che la regione `T` si sovrappone
alla prima lettera di `Teilnehmer`; queste osservazioni non sono state convertite
in label. Il package v1.2 denominato `reviewed` risulta invece
`template_incomplete/unreviewed`, con review lessicale, visuale e strutturale
ancora scaffold.

`candidate-assessment` reale riporta copertura delle regioni OCR 54/54, 46 alert
lessicali e preparazione review incompleta. `ocr-risk-features` ha fallito chiuso:
le tre evidence non portano `source_document_id` concorde, richiesto dal contratto.
L'identità non è stata derivata dal filename; non sono stati prodotti feature
bundle, score reale o cutoff. Nessun holdout è stato aperto. Prima della
calibrazione servono identity binding da manifest autorevole, review completa e
label materiali adjudicate per la sola partizione calibration.

La coorte esplorativa T41 30-page è in stato `prepared`. `T314-1275-00598` non
appartiene alla sua partizione calibration, quindi quei document ID non possono
essere riusati per colmare il campo mancante del caso storico. L'utente ha poi
confermato l'unità singolo TIFF=documento per la coorte selezionata; resta da
completare il disegno e congelare il manifest prima del batch OCR.

### Calibrazione CLI del cutoff OCR - 2026-10-18

`documents ocr-threshold-calibration --dataset <calibration.json> --output
<calibration-artifact.json>` seleziona, in preview per default, il cutoff più
alto fra gli score osservati per cui il limite superiore binomiale esatto
unilaterale al 95%, con correzione Bonferroni per strato, resta al massimo 5%
nei casi di calibrazione accettati. I tie score restano indivisibili. L'input
`OcrAutoValidationCalibration` v1.0 richiede partizione `calibration`, score
numerici lower-is-safer, label materiali complete e adjudicate, reference
accuracy-eligible, identità e hash distinti per pagina, documento e immagine,
strati dichiarati e `holdout_not_opened=true`. L'artefatto lega il digest esatto
del dataset e presenta un threshold compatibile con
`documents ocr-threshold-audit`; `--apply` scrive solo un nuovo file ed è
idempotente.

Il comando seleziona un cutoff per score già calcolati: non addestra né valida
la formula dello score. Il bound sui dati di calibrazione è un criterio di
selezione e non prova generalizzazione. Il cutoff resta inutilizzabile in
produzione finché il punteggio non è definito e congelato e un holdout
indipendente, non consultato durante il tuning, non sostiene il target per il
totale e per ciascuno strato richiesto. `machine_pass` e
`auto_validation_enabled` restano sempre `false`; il campione T41 attuale non ha
ancora label materiali sufficienti e non produce una soglia reale.

## T41 provenance, adapter Tesseract e confronto 00598 - 2026-10-13

Le nuove registrazioni `ProcessedDocumentText` includono `ocr_run_provenance`
versione 1.0: hash sorgente prima/dopo il run, hash e tipo dell'input
effettivamente selezionato, probe di dimensioni/frame, pagine TSV e dimensioni,
configurazione e preprocessing. Se i byte sorgente o l'input selezionato cambiano
durante l'OCR, la registrazione viene annullata. I frame multipli, i probe
mancanti, le dimensioni/pagine incoerenti o una trasformazione sconosciuta
mantengono `adapter_ready=false`; non sono stati adattati output storici.

Test mirati con runner finti: 27/27 passati. L'adapter
`ocr_tesseract_evidence_adapter.py` e' stato aggiunto per nuove registrazioni
`adapter_ready=true`: verifica gli hash prima/dopo e dell'input originale, il
frame singolo, la lingua, la geometria TSV e l'ancora dell'evidence PP-OCRv5.
Rifiuta output storici, preprocessing fotometrico, pagine/crop non compatibili e
provenienza incompleta. I suoi test mirati: 7/7 passati; comparatore: 14/14.
Run fresco `T314-1275-00598`, source SHA-256
`2bbf335032236ebad42afae52c832ba2da301566a467fb765848619df0b0fd28`, completato
nella root runtime persistente
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-00598-tesseract-adapter-20261013`.
Tutti i controlli d'identita' con la
reference human-verified passano. PP-OCRv5 ha 54 regioni e Tesseract 46 righe;
il comparatore trova 3 accordi uno-a-uno, 5 disaccordi, 6 componenti ambigue,
46 regioni PP-OCRv5 e 38 Tesseract senza overlap diretto. Il numero alto di
non-abbinati riflette anche la diversa segmentazione e non equivale a omissioni
visive.

Esempi: PP-OCRv5/reference `Bigheriger Besitzer:` contro Tesseract
`Bisheriger Besitzer:`; PP-OCRv5/reference `Name, Dienstgrad` contro Tesseract
`ame, Dienstgrad`. In questo campione la lettura linguisticamente plausibile di
Tesseract e' comunque diversa dalla reference confermata.

Il runtime registra Tesseract `5.5.3.20260724`, OEM 1/PSM 6 e SHA-256 del
traineddata `deu.traineddata`
`19d219bbb6672c869d20a9636c6816a81eb9a71796cb93ebe0cb1530e2cdb22d`; il
manifest ambiente e' `tesseract-runtime-environment.json` nella stessa root.

Metriche testuali rispetto alla reference: Tesseract CER `0.134582`, WER
`0.288973`, copertura token `0.870722` (34 omissioni, 75 aggiunte); PP-OCRv5
sulla stessa pagina: CER `0.004681`, WER `0.011407`, copertura `0.996198`.
Questo run ha superato il gate confidence Tesseract ma resta molto meno vicino
alla reference: il gate esistente non e' una soglia di correttezza. Il risultato
e' diagnostico e non abilita `machine_pass`; le metriche strutturali e la
copertura visuale indipendente non sono state valutate. Il tentativo `00750` si
e' fermato prima della registrazione per confidence insufficiente; `00150` non
ha un frame compatibile con il comparatore. I JSON di run, evidence e confronto
sono conservati nella root runtime indicata.

L'adapter e' per ora una funzione Python pura, non ancora un comando batch. Per
processare decine di pagine serve prima un runner pilotato da manifest che
produca rapporti per pagina e mantenga i casi non compatibili in stato bloccato;
restano poi necessari il controllo visuale indipendente e la calibrazione.

## T41 confronto geometrico delle letture OCR - 2026-10-13

Implementato `compare_ocr_page_evidence` per confrontare due evidence della
stessa pagina originale. Il comparatore richiede identita' coerente di pagina,
hash, source page/crop, lingua e trasformazione; engine o modello devono
distinguere le letture. Allinea bounding box/poligoni con overlap positivo,
senza soglia: associazioni uno-a-uno sono confrontate testualmente, mentre
split/merge e componenti ambigue restano in coda; le regioni non abbinate sono
conservate con i rispettivi ID.

L'output e' diagnostico, non corregge e non cambia routing. Accordo tra modelli
diversi non prova indipendenza o correttezza. Il comparatore non vede l'immagine
e non intercetta omissioni condivise. L'adapter Tesseract verso
`OcrPageEvidence` accetta solo run nuovi con provenienza completa sul frame
originale e una evidence PP-OCRv5 full-page/raw; conserva ID TSV, confidence e
provenienza del run. Output storici e input preprocessati restano esclusi.
Test mirati: adapter 7/7 e comparatore 14/14 passati. Il confronto reale
00598 e' completato e descritto sopra; il prossimo lavoro e' la verifica visuale
indipendente della copertura, necessaria per le omissioni comuni.

## T41 copertura delle regioni OCR nella candidata - 2026-10-14

Incremento completato: `documents candidate-assessment` confronta le regioni
in `OcrPageEvidence` con l'unione dei `source_region_ids` della
`DocumentStructure`. Il report mostra totale, rappresentate, mancanti e
rapporto di copertura; regioni OCR perse nella candidata bloccano il routing.
Zero regioni produce copertura `null`. Il controllo non dimostra che l'OCR copra
l'intera pagina originale: omissioni condivise dai motori richiedono una
successiva verifica visuale indipendente.

Test mirato: 17/17 in `test_ocr_candidate_assessment.py` passano. Nessuna soglia
di auto-pass, modifica ai raw/gold/holdout o richiesta umana fa parte di questo
incremento. Il confronto regionale successivo e' registrato nella sezione
precedente; resta separata la verifica visuale di copertura, necessaria per le
omissioni condivise dai motori.

## T41 runner batch Tesseract evidence da manifest - 2026-10-14

Implementato il comando `documents tesseract-evidence-batch` per un manifest
JSON `TesseractEvidenceBatchManifest` versione 1.0. Ogni caso lega un
`ProcessedDocumentText`, l'evidence PP-OCRv5 e l'ancora della pagina originale;
i percorsi sono risolti dalla directory del manifest. L'adapter viene invocato
per caso e il rapporto conserva stato ed errore individuale, digest degli input
e riferimenti ai soli output nuovi.

La preview non scrive file. `--apply` richiede directory output e rapporto
espliciti; collisioni con file esistenti o input vengono rifiutate prima di
iniziare, e le scritture sono esclusive. L'evidence prodotta resta
`diagnostic_only`, con `machine_pass_allowed=false` e
`visual_coverage_verified=false`. Nessuna OCR, reference o immagine sorgente e'
stata modificata.

Pilot controllato 00598 completato il 2026-10-14 nella root runtime esterna
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-00598-tesseract-batch-pilot-20261014`.
Un caso ha avuto esito success, zero errori, 46 regioni adattate e anchor originale
coerente. SHA-256 del manifest:
`092b0b7b2cd21f6bd31f4fd7d3d0e0a2efd697e25d9aed735698ce750e9d7085`; evidence:
`42f13c778486ca075dbb58f8c4a6b10520d52b7cdc28e9a1159e930d23836898`; report:
`4f1c62c1e234e83545b2c59221a3c9ddeaf6d7f3f484407d9e6a5b7859583665`.
Gli hash SHA-256 del ProcessedDocumentText
(`88c69c13e5218a13463b736b50c0cf40b880d299fe2142d47b18fb17385660ec`),
evidence PP-OCRv5 normalizzata
(`502203a8476cc5715c789cd11e7fcda36db601745815276da55be332bf500550`) e TIFF
(`2bbf335032236ebad42afae52c832ba2da301566a467fb765848619df0b0fd28`) sono
rimasti invariati. La revisione indipendente non ha rilevato discrepanze.

Report ed evidence del pilot batch mantengono `diagnostic_only=true`,
`machine_pass_allowed=false` e `visual_coverage_verified=false`.

### T41 verifica visuale indipendente 00598 - 2026-10-14

La pagina TIFF originale e i crop delle aree stampate sono stati confrontati
con tutti gli output OCR persistenti, senza eseguire una nuova OCR. Le 54
regioni PP-OCRv5 coprono tutto il testo stampato visibile; tutte sono mappate
una sola volta nella candidata (52 blocchi, 54 riferimenti). Tesseract copre la
maggior parte delle righe, manca il contatore superiore e produce quattro
rilevamenti sulla ferramenta dello scanner.

La candidata corregge, dove sostenuto dai crop, `0100593` in `000593`,
`Bigheriger` in `Bisheriger`, `1o/Nr.` in `10/Nr.`, `erscrgung` in
`Versorgung`, `meiden` in `melden`, `1o.9.44` in `10.9.44` e `big` in `bis`.
Il successivo confronto ravvicinato ha aggiunto tre correzioni sostenute
dall'immagine: `HvBl.` in `HVBl.`, `Kf.-techn.D-Vorschriften` in
`Kf.-techn. D-Vorschriften` e `Mot/Gruppe` in `Mot./Gruppe`.
I due segni marginali `T./` restano annotazioni fuori dal flusso del testo; la
regione parziale `T` è unita a `Teilnehmer`; l'OCR isolato `8` e il trattino
spurio sono esclusi in base all'immagine e alla precedente conferma dell'utente.

Il controllo lessicale è stato rigenerato sulla struttura esatta della
candidata UTF-8. Risultati: 169 match esatti, 42 token non trovati, 20 con
suggerimenti fuzzy e 31 token non lessicali; le forme non trovate sono alert
diagnostici, nessun suggerimento è stato applicato automaticamente. Gli
artefatti, inclusi report e provenienza, sono nella cartella runtime del pilot
batch `t41-00598-tesseract-batch-pilot-20261014` con prefisso
`t41-00598-visual-review-`.
La classificazione finale ha raggruppato i token lessicali in 35 forme uniche
e 42 occorrenze associate alle regioni sorgente: zero dubbi residui e zero
decisioni manuali richieste. I conteggi grezzi Hunspell non indicano azioni da
chiedere all'utente.

La candidata resta `unverified_model_assisted`; nessun claim è approvato e
`machine_pass_allowed=false`. La copertura visuale verificata riguarda solo
questa pagina e non costituisce calibrazione gold/holdout. Il prossimo passo
candidato è selezionare un'altra pagina T41 per replicare il controllo prima
della calibrazione.

## Decisione architetturale OCR a review minima - 2026-10-13

La decisione e' registrata in
[`ocr-low-manual-review-architecture.md`](ocr-low-manual-review-architecture.md).
Il primo gate disponibile e' `documents candidate-assessment`: controlla
coerenza e hash tra `DocumentStructure`, Markdown generato, `OcrPageEvidence` e
review lessicale; raggruppa gli alert per blocco. `not_found` resta una
segnalazione, non una richiesta di intervento. Senza calibrazione il routing e'
`not_calibrated`, `manual_action_count` e' `null` e `machine_pass` e' sempre
falso. Il gate accetta solo Markdown prodotto dal renderer strutturato; non e'
retroattivamente applicabile alla bozza libera di `00312` senza convertirla in
una candidata strutturata verificabile.

Per usarlo: `memoria documents candidate-assessment --structure <DocumentStructure.json>
--markdown <derived.md> --evidence <OcrPageEvidence.json> --lexicon-review
<OcrDocumentLexiconReview.json> --output <assessment.json>`; la preview e'
read-only e la scrittura richiede `--apply`. Test e limiti sono descritti nella
decisione architetturale.

## T41 nuova pagina 00312 - 2026-10-13

Selezionata `T314-1275-00312` per preparare una trascrizione candidata
completa con confronto visuale del TIFF, della preview PP-OCRv5 e del testo
Tesseract persistenti. Il TIFF SHA-256 è
`dc07ad4b397945a03909e2af8278ea110e0d5c6cc8ae021dcb519ac6f75f84f2`; la
pagina contiene testo dattiloscritto, con contatore e firma esclusi dalla
trascrizione. La revisione visiva di pagina e crop ingranditi è completata. Il
candidato completo ha SHA-256
`ce96b704ba949f65a3f2da3370c7f5d3df1f79bbe80baf90095fad5a3013efde`;
è persistito nella root runtime come
`t41-00312-ocr-structure-20261003/visual-review-candidate-00312-20261013.md`;
lo SHA-256 del file persistito coincide. La richiesta di conferma è stata
sospesa dopo aver chiarito che i crop delle 82 regioni non erano stati
controllati singolarmente. Un crop a risoluzione nativa mostra `A 1o`, mentre
la bozza normalizzava in `A 10`: rivedere le forme ambigue e fissare una
versione corretta prima di richiedere conferma. Il file resta non verificato;
nessuna metrica o soglia è inferita. Il confronto non convalida struttura e
associazioni cronologiche.

Prima della prossima richiesta umana è stato completato il controllo lessicale
della candidata, che in precedenza avevo omesso di consultare. Hunspell
`de_DE-frami-modern` (catalogo LibreOffice 26.8.0.3; dizionario
`de_DE_frami` 20161207+frami20170109; backend spylls 0.1.7) ha controllato 121
forme uniche: 81 accettate e 40 non trovate. Il sidecar della candidata
`ocr-language-lexicon-candidate-00312-20261013.json`, SHA-256
`93c52d6df6c3eb345dbd13556259ab20377d5532abf88328beff71b0b3d4a9b3`, registra
l'esito; la lista dei termini ha SHA-256
`e40c38de43fb0af66edac965a0b96f03ce5b65a5f3ea5a8324b1e2ea7c1a64aa`.
Il riesame con il glossario militare esplicito ha dato 147 match esatti, 55
termini non trovati, 13 con suggerimenti fuzzy e 127 token non lessicali
(punteggiatura, numeri e simili). Il glossario disponibile copre `Div.` e
`Btl.`, ma non `DVL`, `Uffz.`, `IIb`, `Id-Monatsmeldung`, `LI.Geb.A.K.` o
`Jnf.Div.`. Il solo suggerimento lessicale pertinente individuato è
`Diiziplin` → `Disziplin`; la candidata già usa `Disziplin`. I suggerimenti
per `DVL` e `IIb` sono deboli e quelli su `Korpsstabes` non giustificano una
correzione della forma flessa. I non trovati compatibili con nomi propri,
composti storici e sigle restano candidati, non errori automatici. I risultati
non risolvono la discrepanza visiva `A 1o`/`A 10`.

La procedura obbligatoria è stata aggiornata in
`playbooks/codex-document-analysis-core.md` e `agent-session-prompt.md`: prima
di coinvolgere l'utente, verificare la trascrizione candidata con dizionario
locale versionato e glossario esplicito, classificare i non trovati e
registrare hash/esiti; riusare T43/T44 solo dopo aver controllato la copertura
delle forme della candidata. La richiesta di conferma per `00312` resta
sospesa finché la candidata non viene riallineata alla lettura della pagina e
il controllo lessicale completato non è registrato sul candidato esatto.

Precisazione sulla provenance dei conteggi di `00312`: 147 `exact_match`, 55
`not_found`, 13 fuzzy e 127 `non_word` provengono dal riesame dei blocchi della
struttura OCR grezza, interrogato con il lexicon sidecar candidato. Non sono
conteggi di forme o ambiguita' estratte dal Markdown candidato. L'unico
conteggio sulla candidata esatta e' Hunspell: 121 forme, 81 accettate e 40 non
trovate; queste 40 vanno ancora classificate prima di stimare il carico manuale.

## Processo OCR per ripresa tra sessioni - 2026-10-13

Per non ricominciare da zero, la sequenza operativa e' ora nel playbook
`playbooks/codex-document-analysis-core.md#sequenza-end-to-end-e-controllo-del-markdown`
e nel `agent-session-prompt.md`. In breve: verificare TIFF/hash; riusare gli
OCR persistenti; mantenere una mappa di regioni con ID, coordinate, tipo e
ordine; comporre il Markdown da tale mappa; eseguire Hunspell/glossario sulla
candidata esatta; verificare automaticamente copertura, ordine e griglia delle
tabelle; inviare all'utente una sola richiesta con le decisioni realmente
irrisolte.

Il modello visuale e' facoltativo e va invocato solo tramite il percorso Ollama
WSL gia' documentato, verificando runtime e compatibilita' del modello. La prova
T41 misura soltanto la configurazione `llava-llama3` testata su fixture
sintetiche (accuracy 0.196891, invention 0.803109); non e' una conclusione sui
VLM in generale. Una richiesta read-only all'API Ollama WSL il 2026-10-13 ha
restituito versione 0.33.2 e installati `llava-llama3` e `llama3.2-vision` come
modelli con capability `vision`, digest rispettivamente
`44c161b1f46523301da9c0cc505afa4a4a0cc62f580581d98a430bb21acd46de` e
`38107a0cd11910a31c300fcfd1e9a107b2928e56ebabd14598702170b004773e`; il test
storico registra incompatibilita' del secondo con quella versione. Qwen3-VL,
GLM-OCR e Gemma 3 non erano installati e non sono stati testati in questo
runtime; Qwen3-VL aveva inoltre restituito output vuoti nel test precedente con
altra configurazione. Sono candidati per una valutazione controllata, non
alternative gia' convalidate. L'installazione Windows non identifica ne'
sostituisce il runtime WSL del progetto.

Le segnalazioni lexicali non sono dubbi: per `00312` i 40 Hunspell `not_found`
non sono ancora stati tutti deduplicati/classificati, quindi non e' corretto
dichiarare che l'unica verifica manuale sia `A 1o`/`A 10`. La richiesta pagina
resta sospesa e il candidato resta non verificato. Nessuna soglia di auto-
accettazione e' fissata: si calibra su reference gold per lingua e tipo di
documento, con holdout separati.

## T41 selezione review umana 00750 - 2026-10-12

Il ricalcolo della roadmap seleziona la review guidata della pagina `00750`:
la candidata visiva esistente è esplicitamente `unverified_model_assisted` e il
gold verificato resta sotto il campione iniziale di 8-10 pagine. Il TIFF è
disponibile e il suo SHA-256 coincide con quello fissato nel sidecar
(`260f7c3a190885f6ab063c73a426aa9ed422b6752df1e91cdd0ad3adb76a66bc`).

La review procederà per gruppi piccoli, iniziando dalle etichette della prima
tabella. Nessuna lettura del modello o plausibilità lessicale sarà trattata
come conferma umana; nessuna reference o metrica sarà creata prima della
conferma esplicita dell'intera pagina. TIFF, OCR e coda restano invariati.

Controllando l'intero TIFF e crop ingranditi, ho trascritto 22 coppie numeriche
delle due tabelle e il testo delle quattro note. La cifra precedentemente
segnalata come `5/6` in `tl.[5/6]18` è leggibile come `6`; restano zero dubbi
visivi irrisolti. Il sidecar esterno
`t41-00750-ocr-structure-20261006/visual-review-candidate-00750-20261012.md`,
SHA-256 `8b8010b49a46d1d97294c935eeac4a29aa1ce8bf6ae9ac919b55bd7e4dc7fb29`,
resta `unverified_model_assisted`: nessuna reference o metrica è stata
promossa. La prossima pagina candidata è `01000`, riprendendo dal checkpoint
già aperto e chiedendo intervento solo sui punti non risolvibili dal TIFF.

## T41 review parziale pagina 01000 - 2026-10-13

Ripresa la review dal checkpoint utente del 2026-10-11. Il TIFF mantiene lo
SHA-256 fissato (`df8110f3b444a1ebed9bcff7c59d2b686f00c983987252067614e4c1d04552e3`).
Un crop a piena risoluzione sostiene le letture proposte dall'utente
`vernichten`, `Es`, `Decknamen` e `sein`; l'utente ha confermato anche
`Führungs-Abt.` per la sigla OCR `Nhrungg-Abt.`. Il triage T43 non trova
quest'ultima nel lessico e non dà suggerimenti: la lettura deriva dalla
conferma visiva dell'utente, non dal triage.

Il sidecar esterno
`t41-01000-ocr-structure-20261006/visual-review-candidate-01000-20261013.md`,
SHA-256 `9147c640d0f5eeb94c83263918d3ef4740604500b607d46c52d4541bf1afc9bd`,
lega cinque letture ai rispettivi `source_region_ids` e alle provenance di
TIFF, OCR e triage. È una review parziale: la pagina resta incompleta, non è
una reference gold e non alimenta metriche. TIFF, OCR grezzo, struttura, coda
e inventario gold sono rimasti invariati. Prima di qualsiasi richiesta manuale,
completare il confronto assistito previsto in
`playbooks/codex-document-analysis-core.md#verifica-visuale-assistita-e-richieste-di-review`:
controllare insieme pagina/crop, regioni, PP-OCRv5, Tesseract e triage lessicale;
registrare le letture leggibili come candidate non verificate e presentare in
un'unica richiesta soltanto i dubbi che l'immagine non risolve. Il conteggio
delle regioni non rappresenta il carico di azioni manuali. Se restano molti
dubbi, migliorare crop o segmentazione prima di passare la review all'utente.

Il confronto sistematico ha ora copertura esatta dei 189 `source_region_ids`.
Il sidecar esterno
`t41-01000-ocr-structure-20261006/visual-review-candidate-01000-systematic-20261013.md`,
SHA-256 `ca378b554a54799847e3c958d3c33ad0069e01a0a6af40168227329814621c04`,
registra candidati visuali non verificati, conserva i cinque testi già confermati
dall'utente e distingue i tredici mapping del checkpoint precedente. L'utente ha
confermato `Klick-schuete` per il nome di copertura dell'item 34, mappato sulle
regioni `ocr-region-47cea57309967aea27c6cf3a` e
`ocr-region-4f4fd6f2087a4563801f4c93`; non restano dubbi contenutistici da
questa passata. La firma è annotata come autografa e non trascritta. TIFF, OCR,
struttura e coda non sono stati modificati. Il candidato non è una reference
gold e non alimenta metriche o soglie automatiche.

## T41 reference page-scoped 00750 - 2026-10-13

L'utente ha confermato con un'unica decisione la trascrizione completa della
pagina `T314-1275-00750`, candidata visuale SHA-256
`8b8010b49a46d1d97294c935eeac4a29aa1ce8bf6ae9ac919b55bd7e4dc7fb29`. La
conferma esclude il contatore dello scanner e la firma autografa. Audit esterno
`user-confirmation-audit-00750-20261013.json`, SHA-256
`6ce9b05abad163b638239a35bc9cd37b071c975d65df7787757a56fcfc054d74`, legato
alla source TIFF `260f7c3a190885f6ab063c73a426aa9ed422b6752df1e91cdd0ad3adb76a66bc`.

La reference `ocr-page-reference-00750-20261013.json`, SHA-256
`3908c688342a9203392c562bb10a63914fe1cee4a134d98d0467dd6f8ff56d2c`, è
validata come `human_verified/verified` e tutti i controlli d'identità con
l'evidence PP-OCRv5 passano. Adapter pass-through
`ppocr-evidence-adapter-00750-20261013.json` SHA-256
`d9433f4df98ec9bf12691fddec7155c1f9dac63a258a8a2a0f5bc8583d379283`; report
`ocr-page-reference-evaluation-00750-20261013.json` SHA-256
`99279b65059415a59e0d5237babfc070cd9b8f89e5cb4bd8ac362edfb692cb5c`.
Sul confronto raw, PP-OCRv5 misura CER 0,586381, WER 0,621891,
copertura token 0,527363, 95 omissioni e 100 aggiunte su 201 token di reference.
La struttura `numbered_report` non rappresenta la griglia della tabella; le
metriche strutturali sono diagnostiche e non eleggibili come accuratezza.
Questo dato mostra una pagina debole per l'OCR, non una soglia di accettazione.

Audit, reference, adapter pass-through dell'evidence e report sono conservati
nella directory runtime `t41-00750-ocr-structure-20261006`. L'adapter aggiunge
solo l'ancora `original_page` ricostruita dal manifest/TIFF verificato; il raw
OCR e il TIFF sono invariati. Il campione verificato sale a quattro pagine, ma
resta sotto le 8-10 previste da T41. Gli holdout `00072` e `00900` restano
esclusi; nessuna soglia automatica è stata derivata.

## T41 prova diagnostica di normalizzazione - 2026-10-11

Ho confrontato le tre pagine gold già fissate (`00150`, `00415`, `00598`)
applicando in memoria la stessa normalizzazione a reference, PP-OCRv5 e
trascrizione visiva, poi ricalcolando l'allineamento deterministico. Gli
originali e la coda non sono stati modificati.

| Variante | Token reference | Segnalazioni | Errori PP-OCRv5 | Intercettati | Superflui | Mancati | Precisione | Recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Base | 1.038 | 166 | 53 | 46 | 120 | 7 | 27,7% | 86,8% |
| Unione lettere isolate (L) | 989 | 159 | 54 | 47 | 112 | 7 | 29,6% | 87,0% |
| De-trattinazione a capo (H) | 1.037 | 168 | 53 | 46 | 122 | 7 | 27,4% | 86,8% |
| Caso `Verän=\nderungsmeldung` (D) | 1.037 | 164 | 53 | 46 | 118 | 7 | 28,0% | 86,8% |
| L + D | 988 | 157 | 54 | 47 | 110 | 7 | 29,9% | 87,0% |

L unisce almeno tre lettere alfabetiche singole separate da spazi o tab; non
attraversa righe o punteggiatura. Su `00415` porta il riferimento da 381 a 332
token, per esempio `K r e l` → `Krel`; nomi parzialmente corrotti possono
diventare parole spurie (`e h o` → `eho`). Gli errori PP-OCRv5 misurati passano
da 9 a 10 per effetto della segmentazione, non di una modifica dell'OCR. H
unisce frammenti separati da trattino e fine riga, ma peggiora il risultato:
interpreta `Berlin-` a capo `Wilmersdorf` come una sola parola, mentre la
trascrizione visiva mantiene il trattino.

D corregge solo nel confronto il caso già osservato a pagina `00598` e non
introduce una regola generale sulla punteggiatura. La combinazione L+D è la
migliore in questo campione: 9 segnalazioni in meno rispetto alla base (5,4%)
e 10 segnalazioni superflue in meno; mantiene invariati i 7 errori comuni non
segnalati. Il guadagno è limitato, dipende da una trasformazione specifica al
campione e cambia l'unità di conteggio. Non giustifica ancora una soglia o una
riduzione automatica della coda. Le reference restano il riferimento approvato,
non una nuova adjudicazione dei glifi.

Tabella completa per pagina e variante, definizioni, esempi e provenance sono
nel runtime diagnostico `t41-blind-visual-benchmark-20261011/normalization-diagnostic.json`,
SHA-256 `f6f44e4a31e5360c016b5c276a12fd9f5f43309e46dd9dc1bdb51455f498e7c5`.

## T41 disaccordo OCR-visivo e carico di review - 2026-10-11

Allineate le trascrizioni del benchmark cieco e PP-OCRv5 alle stesse tre
reference gold. L'unità segnalata è una posizione di token della reference o un
gap con inserimenti; un'unità entra nella coda candidata quando i due output
allineati differiscono.

| Pagina | Unità segnalate | Errori PP-OCRv5 | Errori intercettati | Segnalazioni non necessarie* | Precisione review |
|---|---:|---:|---:|---:|---:|
| `00150` | 44 | 41 | 35 (85,4%) | 9 (20,5%) | 79,5% |
| `00415` | 101 | 9 | 9 (100%) | 92 (91,1%) | 8,9% |
| `00598` | 21 | 3 | 2 (66,7%) | 19 (90,5%) | 9,5% |
| Totale | 166 | 53 | 46 (86,8%) | 120 (72,3%) | 27,7% |

*“Non necessaria” significa che PP-OCRv5 coincide con la reference in quella
posizione; non è una nuova verifica visiva del carattere.

La coda contiene 142 posizioni token su 1.038 (13,7%) e 24 gap. Intercetta 46
dei 53 errori PP-OCRv5, ma 120 dei 166 controlli indicati riguardano posizioni
già conformi alla reference e 7 errori comuni restano invisibili perché i due
sistemi concordano. Quindi il disaccordo può prioritizzare alcuni controlli,
ma sul campione produce più unità da rivedere degli errori PP-OCRv5 rilevati
(166 contro 53) e non dimostra una riduzione sicura della coda.

Il confronto non si può sottrarre ai 252 alert lessicali citati in precedenza:
quelli hanno unità e pagine diverse. Inoltre le reference `00415` e `00598`
conservano stringhe approvate ma dubbie, tra cui `00041n`, `gur`, `ilhelm`,
`Grd`, `0100593`, `Bigheriger` e parole spezzate. “Corretto” qui significa
conforme alla reference fissata, non verificato di nuovo sui glifi.

Analisi riproducibile nel runtime esterno
`t41-blind-visual-benchmark-20261011/disagreement-analysis.json`, SHA-256
`fa392c0a686a5f2311a984d7bf62c722442621e402b6d09b935cfda608f8067e`. Nessun
token è stato promosso o rimosso dalla coda; gold invariato a tre pagine e
nessuna soglia automatica definita.

## T41 benchmark cieco di trascrizione visiva - 2026-10-11

Completata una trascrizione visiva indipendente delle sole scansioni `00150`,
`00415` e `00598`. Il revisore non ha ricevuto OCR, preview o reference; ha
restituito tutte e tre le trascrizioni prima che il confronto venisse eseguito.
I digest delle scansioni e delle tre reference umane verificate sono registrati
nel benchmark esterno
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-blind-visual-benchmark-20261011\benchmark.json`,
SHA-256 `f46e0695b141f676f267cc9b3563ecfc300e911a58a7658ce0d8b88f1e0de1f3`.

Confronto deterministico page-scoped tra la trascrizione visiva e PP-OCRv5:

| Pagina | CER visivo | WER visivo | CER PP-OCRv5 | WER PP-OCRv5 |
|---|---:|---:|---:|---:|
| `00150` | 9,57% | 6,35% | 14,54% | 12,69% |
| `00415` | 9,24% | 29,92% | 0,82% | 2,36% |
| `00598` | 4,97% | 7,60% | 0,47% | 1,14% |

La lettura visiva migliora PP-OCRv5 solo su `00150`; sulle altre due pagine
PP-OCRv5 è nettamente più preciso. Su `00415` la trascrizione visiva ha 83
token omessi e 113 aggiunti; su `00150` ne omette 11 e ne aggiunge 16, mentre
su `00598` ne omette 19 e ne aggiunge 13. È un segnale concreto che la lettura
del modello può aiutare una review mirata, ma non è affidabile come trascrizione
automatica uniforme. Tre pagine non calibrano una soglia.

Le metriche testuali non valutano regioni, colonne o impaginazione. Il campione
gold resta di tre pagine; nessuna reference o decisione umana è stata modificata
e `00750` resta esclusa. Le trascrizioni, le incertezze e le metriche ricalcolate
sono conservati nell'artefatto runtime citato sopra.

## T41 avvio ampliamento campione: pagina 00750 - 2026-10-11

Selezionata `T314-1275-00750` come prossimo contributo al sottoinsieme di
calibrazione: è non revisionata, mentre `00072` e `00900` restano holdout.
Sono già disponibili TIFF e OCR persistenti; il run non è stato ripetuto e gli
originali non sono stati modificati.

La scansione mostra un foglio dattiloscritto con due gruppi di valori e note a
destra. La preview OCR automatica frammenta la lettura: 72 gruppi di regioni,
16 senza testo riconosciuto. Tesseract esistente è molto rumoroso e non viene
usato per correggere PP-OCRv5. Hunspell/glossario ha 27 termini unici accettati
su 54, ma questi conteggi non sono trascrizioni verificate.

Creato nel runtime esterno il sidecar
`t41-00750-ocr-structure-20261006/review-preview-00750-20261011.md`, SHA-256
`9c9559a1ec544edf1b62cda4bcc859bca1768c3fa1d65b0a05ff967dc833031e`. È una
proposta derivata iniziale con dubbi espliciti su `114.Jg.Div.`,
`Korplager/Korpelager` e due abbreviazioni tra parentesi. Il successivo
controllo visuale automatizzato è descritto sotto. La preview rimane unverified:
non sono state create reference né metriche e il campione metrico resta di tre
pagine; nessuna soglia è definita.

### Esito del controllo visuale automatizzato

È stata eseguita una seconda lettura senza intervento dell'utente: scansione a
pagina intera, crop mirati, output PP-OCRv5 esistente e nuove letture Tesseract
`deu` PSM 6/11 sul crop. PSM 6 recupera parte della struttura e dei valori;
PSM 11 frammenta ulteriormente il testo. Nessuno dei due output Tesseract è
stato trattato come riferimento.

La lettura visuale sostiene `Korpelager`, `114.Jg.Div.` e
`Gesteinsbohr-Kp.38`; il dato finale dopo `tl.` nella prima nota resta ambiguo
tra `518` e `618`. PP-OCRv5 concorda su `Korpelager` ma diverge sulle due sigle
di reparto. Le etichette di confidenza nel sidecar sono qualitative, non
probabilità calibrate.

Il risultato persistito è
`visual-review-candidate-00750-20261011.json`, SHA-256
`b16b858f4d0af1b991bdcedd3041e1d9c27027c198195673c186241818c2872b`. È una
trascrizione candidata assistita dal modello, marcata non verificata e non
idonea a metriche di accuratezza. Il gold umano resta di tre pagine; la pagina
00750 non è stata aggiunta all'inventario né alla coda di calibrazione. Questo
controllo riduce i dubbi da sottoporre a review, ma non dimostra da solo che una
validazione automatica sia affidabile su tutte le pagine.

## T41 layout confermato e preview derivata 00598 - 2026-10-11

L'utente ha confermato il testo della preview sorgente con SHA-256
`3678bda24220c9ed99f2460374989c72dd70bff2de24361f29db3bb63c6ed190`. In
risposta alla proposta visiva, ha poi confermato l'opzione A. Sono quindi
confermate le relazioni: tre etichette separate sopra le opzioni; elenco
verticale `erbeutet`, `beschlagnahmt`, `angekauft` raccolto dalla graffa a destra;
`am ...` alla quota della prima opzione e `durch Feldpost Nr. ...` alla quota
della terza. La tabella originale, con intestazioni editoriali e griglia
regolare, resta invariata perché non riproduce la scansione.

La conferma riguarda solo queste relazioni spaziali. Non assegna le etichette a
singole opzioni, celle o colonne e non richiede all'utente di verificare gli ID
OCR. Creata una preview derivata che conserva il testo confermato e cambia solo
la resa di questo modulo. L'utente ha confermato anche il digest esatto della
preview derivata `0ca86b581c9a08ad65b4de41a2afd08e1f05ce27d60b55576aff7b743a5deeea`;
la review dell'artefatto è quindi completa.

Gli otto match OCR e la copertura candidata 54/54 restano un mapping tecnico al
blocco intero, non un mapping a celle/colonne. I sidecar
`table-block-mapping-00598-draft-20261011.json` e
`human-confirmation-packet-00598-20261011.json` restano
`pending_user_confirmation`; da soli non creano reference o metriche. La
conferma visiva è registrata separatamente in
`human-reviewed-structure-audit-00598-draft-20261011.json`. La nuova preview è
`human-reviewed-structure-preview-00598-draft-20261011.md`, SHA-256
`0ca86b581c9a08ad65b4de41a2afd08e1f05ce27d60b55576aff7b743a5deeea`; l'audit
`exact-preview-confirmation-00598-20261011.json` lega il secondo assenso a quel
digest.

La reference `ocr-page-reference-00598-20261011.json` supera
`load_page_reference`; il report `ocr-page-reference-evaluation-00598-20261011.json`
è riproducibile dall'adapter `normalized-ppocr-evidence-00598-20261011.json`.
PP-OCRv5 su questa pagina: CER 0.004681, WER 0.011407; reference 263 token,
output 264, 262 match, 1 omissione, 2 aggiunte; copertura 0.996198 e
invention rate 0.007576. Tutti e cinque i controlli d'identità passano.

Il report non pubblica un punteggio di reading-order o struttura: il contratto
attuale rappresenta solo tipo/testo dei blocchi, non la graffa e gli
allineamenti confermati senza inventare celle o colonne. I vecchi mapping draft
restano sidecar separati e non entrano nel calcolo. Reference SHA-256
`5df7b6f3e1d0075393379db04b6aa542f349d0ddb838d1db8158c912aa19f8d4`; report
`9701e75f1f40f4d36c4dea8310ed57fb1630866fde24d09cb0c2a0c90b08a3c8`; adapter
evidence `502203a8476cc5715c789cd11e7fcda36db601745815276da55be332bf500550`.
Il campione con reference testuale verificata è ora di tre pagine (`00150`,
`00415`, `00598`): resta insufficiente per stabilire una soglia o scalare
l'accettazione automatica. Prossimo passo candidato: ampliare il campione
stratificato verso 8-10 pagine.

## T41 preview umane allineate e confronto 00415 - 2026-10-11

Creati cinque artefatti derivati nel runtime esterno: allineamenti delle preview
`00415` e `00598`, reference verificata e adapter evidence normalizzato per
`00415`, e relativo report metriche. Hash sorgente controllati; la reference
supera `load_page_reference`; il report ricalcolato dall'adapter persistito ha
tutti i controlli d'identita' positivi. Le preview, gli OCR originali e i TIFF
sono rimasti invariati.

Per `00415`, tutti i 49 blocchi visibili sono legati a 58 delle 59 regioni raw.
La regione esclusa e' il carattere isolato soppresso nella preview approvata.
Il confronto PP-OCRv5 produce CER 0.008187, WER 0.023622, copertura token
0.981627 (381 token reference, 382 output: 374 match, 7 omissioni, 8 aggiunte).
Il richiamo dell'ordine blocchi e' 0.836735 e la struttura non e' un exact match.
Sono metriche di questa pagina e configurazione; non definiscono accuratezza
generale o una soglia.

Per `00598`, il mapping draft collega al blocco del modulo le altre otto regioni
con match testuali univoci (copertura candidata 54/54) ma non assegna proprietà
a celle o colonne. La preview derivata e la reference sono ora verificate
separatamente, con metriche testuali page-scoped; la struttura relazionale resta
non valutabile dal contratto corrente. Con tre pagine il campione non stima
ancora una soglia; va ampliato in modo stratificato verso 8-10 pagine.

## T41 deduplicazione auditata della coda 00312 - 2026-10-11

Derivata una nuova coda in
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-selected-sample-hunspell-triage-20261011\manual-review-block-queue-deduplicated-20261011.csv`
dal `manual-review-block-queue.csv` originale, senza modificarlo. Il confronto
con `t41-00312-ocr-structure-20261003/human-review-audit.json` ha escluso quattro
alert esplicitamente corretti o respinti e legati agli stessi `source_region_ids`:
`x3` (H02), `o.1944` (H03), `BII.A` (H05) e `I.O.A` (H09).

La coda passa da 252 a 248 blocchi: calibrazione 143→139, holdout invariato a
109; `00312` passa da 38 a 34. Gli alert `Abt.III`/`DVL` (H04) e `Diiziplin`
(H08) restano, perché il token è ancora presente nel testo approvato e il
checkpoint documenta una modifica strutturale, non la sua correzione lessicale.
I checkpoint `01000` restano in coda perché non esiste un audit persistito con
legame alle regioni e la lettura deve ancora essere verificata sul TIFF.

Il sidecar esterno
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-selected-sample-hunspell-triage-20261011\manual-review-block-queue-dedup-audit-00312-20261011.json`
conserva hash degli input/output, change ID, regola e conteggi. Sono quattro
unità di coda in meno (2,8% dei 143 blocchi di calibrazione), non quattro errori
OCR accertati né una riduzione generalizzabile: la coda operativa resta ampia e
non supporta una soglia. Prossimo passo: formalizzare e allineare le preview
accettate `00415` e `00598` per ampliare il gold riproducibile.

## T41 riconciliazione metrica reference 00150 - 2026-10-11

Corretto il backtracking di `_token_counts`: omissioni e aggiunte vengono
conteggiate solo quando la transizione appartiene a un cammino ottimo. Il
nuovo report esterno `t41-00150-human-reference-20261001/ocr-comparison-report-reconciled.json`
e' legato all'inventario gold con hash e provenance. Su 00150: 394 token di
reference, 400 di output, 363 match, 31 omissioni, 37 aggiunte, distanza di
edit 50 (18 sostituzioni), WER 0.126904 e copertura 0.921320. Le identita'
dei conteggi tornano; input e report originale sono rimasti invariati.

Una sola pagina con metriche riconciliate non basta per calibrare il rischio o
fissare una soglia di auto-accettazione. La coda di 480 righe non e' stata
ricalcolata e resta solo un artefatto diagnostico. L'allineamento successivo ha
formalizzato `00415`; `00598` resta fuori dalle metriche finche' la conferma non
e' legata a un digest verificabile. Il passo corrente e' ampliare il gold
stratificato prima di valutare il rischio.

## T41 audit di copertura del gold set - 2026-10-11

Completato l'inventario delle evidenze umane per le nove pagine candidate nel
report esterno `gold-set-readiness.md` e nel JSON `gold-page-inventory.json`.
Al momento dell'audit, il prospetto precedente descriveva erroneamente `00150`
come priva di reference page-scoped e le sue metriche attendevano ancora la
riconciliazione. La reference esiste; il fix descritto nella sezione precedente
ha poi riconciliato i conteggi (394 token di reference, 400 di output, 363
match, copertura 0.921320 e WER 0.126904). Una sola pagina non basta per
calibrare il rischio o fissare una soglia.

`00415` ha una conferma esplicita dell'intera preview v3; gli audit registrano
le correzioni specifiche, mentre il documento finale attesta la conferma
complessiva. `00598` ha una conferma dell'intera preview nel diario di review,
ma non una reference testuale separata o un audit con hash della versione
approvata. Sono label di accettazione a livello pagina, con provenance diversa;
non vanno confuse con etichette di errore per ogni regione. `00007` non ha una
reference completa persistita, benché esistano note di verifica e un precedente
confronto non recuperabile come artefatto gold. `00312` e `01000` restano
parziali; `00750` non revisionata; `00072` e `00900` holdout.

L'incremento successivo ha formalizzato `00415` come reference page-scoped e ne
ha verificato il confronto. `00598` conserva la conferma umana, ma senza legame
del digest non e' ancora una reference metrica; `00007` resta fuori dal gold
riproducibile finche' non si recupera la reference completa. Due pagine con
metriche non bastano per stimare il rischio di falso passaggio o fissare una
soglia.

## T41 prospetto pagina/blocco e prova LLM - 2026-10-11

Completato il riepilogo dei nove OCR esistenti nel report esterno
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-selected-sample-hunspell-triage-20261011\page-block-triage-analysis.md`;
la coda blocchi associata e'
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-selected-sample-hunspell-triage-20261011\manual-review-block-queue.csv`.

La coda precedente contiene 480 righe pagina-token. Raggruppando i candidati
lessicali, 372 blocchi sono segnalati su 1019; i match lessicali non confermano
la lettura. Tre pagine hanno evidenza page-level persistita: `00150` ha una
reference page-scoped; al momento di questo prospetto le metriche non erano
ancora state riconciliate. `00415` e `00598` avevano preview confermate,
candidate dopo allineamento. `00007` era conteggiata come coperta da note
pregresse ma non ha reference completa persistita, quindi non e' gold
riproducibile. Sulle tre pagine aperte/parziali della coda restano 143 blocchi
da 164 righe token; i due holdout restano separati con 109 blocchi. La coda
non e' stata ricalcolata in questo audit.

Una prova multimodale su pochi blocchi di `01000` e `00750` mostra che il modello
puo' dare priorita' a correzioni OCR plausibili e ridimensionare alert su
abbreviazioni note. Il campione e' illustrativo, riusa casi gia' visti
dall'utente e non stima precisione/recall. Le confidence PP-OCRv5 restano valori
grezzi del motore, non probabilita' calibrate; per `00007` non sono presenti nel
sidecar selezionato.

Prossimo incremento candidato: costruire un insieme gold stratificato da
reference e review umane complete, quindi valutare un rischio pagina usando
confidence OCR, quota di regioni deboli, accordo tra motori selettivo, segnali
di layout, lessico e triage multimodale sui soli blocchi dubbi. La soglia va
scelta dopo avere misurato il tasso di pagine errate che passerebbero senza
review, con audit casuale delle pagine auto-accettate. Non riprendere la coda
da 480 token come piano operativo.

## T41 precontrollo lessicale del campione - 2026-10-11

Completato il triage diagnostico sulle nove pagine testuali selezionate:
`00007`, `00072`, `00150`, `00312`, `00415`, `00598`, `00750`, `00900` e
`01000`. Il run e tutti i sidecar sono nella root runtime esterna:
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-selected-sample-hunspell-triage-20261011\`.

I run persistenti sono stati riutilizzati per sei pagine; per `00007` è stata
derivata una sequenza piatta di regioni dall'evidence già persistente, senza
modificare l'OCR. `00072` e `00900` sono stati elaborati con PP-OCRv5 locale e
modelli espliciti: latenza rispettivamente 86.952 ms e 52.646 ms. I manifest
registrano identità/hash dei TIFF, parametri, modelli, digest e output. I TIFF
sono rimasti invariati.

Per ogni pagina sono stati creati `OcrLanguageLexicon`, review lessicale e
riepilogo. Il controllo include `de.basic` e `de.ww2.wehrmacht-sourced`, entrambi
ancora `unreviewed`; abbreviazioni e forme non trovate non sono conferme o
correzioni automatiche. `00072` e `00900` restano holdout e fuori da ogni
calibrazione. Tutti i risultati sono `unreviewed`, con estrazione claim
disabilitata.

La coda [manual-review-queue.csv](<D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-selected-sample-hunspell-triage-20261011\manual-review-queue.csv>)
contiene 480 righe pagina-token uniche per confronto col TIFF, con conteggio
occorrenze e `source_region_ids`. Le review JSON-LD di ciascuna pagina
conservano raw token, blocchi, regioni, risorse e provenance. Questa coda
riduce il confronto da fare, ma non dimostra che i token abbinati siano letti
correttamente: anche quelli riconosciuti vanno confrontati visivamente quando
la review della pagina lo richiede.

Questo precontrollo e' stato seguito dal prospetto pagina/blocco sopra; la coda
pagina-token non e' il piano operativo corrente. La review umana di `01000`
resta parziale e potra' riprendere dopo la definizione del gate di rischio.

## T43 completato - triage lessicale OCR

È disponibile `documents lexicon-review`, preview diagnostica di una
`DocumentStructure` JSON. Confronta token con una risorsa linguistica dichiarata
e, se fornito, le sigle con il glossario militare; conserva testo OCR,
`source_region_ids`, provenance e digest delle risorse. Le mancate
corrispondenze e i suggerimenti fuzzy restano candidati incerti. Nessuna
correzione automatica; il sidecar viene scritto solo con `--apply` e non
sovrascrive un output diverso.

Esempio:

```powershell
$env:PYTHONPATH = 'memoria-engine\code'
.\memoria-engine\.venv\Scripts\python.exe -m caduti_fonti_report.memoria_cli documents lexicon-review `
  --structure "P:\path\DocumentStructure.json" `
  --lexicon "P:\path\OcrLanguageLexicon.json" `
  --glossary "P:\path\MilitaryGlossary.jsonld" `
  --output "P:\path\lexicon-review.jsonld"
```

Il lessico linguistico usa `@type: OcrLanguageLexicon`, `schema_version: 1.0`,
`@id`, `language`, `version` e `entries` con `term` e `category: word`. Senza
glossario, `abbreviation_check` è `not_run`. Il repository non include ancora
dizionari generali: la copertura dipende dalle risorse esplicite e non viene
dichiarata completa. Le lingue OCR prioritarie del catalogo sono
italiano (`ita`, anche `ita_old` in Tesseract), inglese (`eng`), russo (`rus`)
e tedesco (`deu`). T44 aggiunge un catalogo/adattatore per coppie Hunspell
locali, senza includere dizionari generali; provenance, licenza, versione e
digest sono registrati per risorsa. Glossari storici e sigle restano separati.
La revisione T41 01000 resta parziale e riprenderà separatamente.

## Catalogo lessicale OCR T44

La roadmap registra come lingue prioritarie italiano (`ita`, con variante
Tesseract `ita_old`), inglese (`eng`), russo (`rus`) e tedesco (`deu`). Il
catalogo/adapter T44 carica coppie Hunspell locali e crea un
`OcrLanguageLexicon` campionato compatibile con `documents lexicon-review`.
I glossari storici/sigle restano separati; nessuna parola non trovata viene
considerata errore certo e nessun testo OCR viene corretto automaticamente.

### Ricognizione iniziale delle risorse - 2026-10-11

I candidati upstream sono stati verificati lingua per lingua; i file restano
esterni e non vengono vendorizzati. Le revisioni indicate sotto sono quelle
riportate dai rispettivi file upstream, non un pin immutabile del repository:

| Lingua/codice OCR | Candidato Hunspell | Revisione dichiarata | Licenza/provenienza osservata |
|---|---|---|---|
| Italiano `ita` | [`it_IT.aff`](https://github.com/LibreOffice/dictionaries/blob/master/it_IT/it_IT.aff) | 5.1.0, 13-10-2020 | Il file dichiara GNU GPL-3.0; parte dell'estensione Italian Writing Aids. |
| Inglese `eng` | [`en_US` README](https://raw.githubusercontent.com/LibreOffice/dictionaries/master/en/README_en_US.txt) | 2020-12-07; derivato da SCOWL | Permessi e copyright multipli per wordlist/affix e fonti; non ridurre a una singola licenza senza preservare e verificare gli avvisi inclusi. |
| Russo `rus` | [`ru_RU` README](https://raw.githubusercontent.com/LibreOffice/dictionaries/master/ru_RU/README_ru_RU.txt) | fonti 1997-2008; modifica affix annotata 24-08-2012 | Condizioni BSD-like specifiche: conservare avvisi, marcare modifiche e non usare il nome dell'autore per endorsement. |
| Tedesco `deu` | [`de_DE_frami.aff`](https://github.com/LibreOffice/dictionaries/blob/master/de/de_DE_frami.aff) | 20161207+frami20170109 | Il file dichiara GPLv2/GPLv3; variante `frami` contemporanea, distinta dalla grafia storica `de_DE-1901`. |

La variante Tesseract `ita_old` può puntare alla stessa risorsa italiana solo
come alias esplicito di catalogo; non rappresenta un dizionario storico
separato. Prima di distribuire o incorporare file reali serviranno revisione
immutabile dell'upstream, hash dei file `.dic` e `.aff` e conservazione dei
rispettivi avvisi/licenze. La CLI T44 accetta quindi percorsi locali e calcola
digest propri; questa ricognizione non dichiara una selezione di distribuzione
né completezza linguistica.

Il file catalogo `OcrHunspellCatalog` richiede per ogni risorsa `@id`,
`language`, `variant`, `upstream`, `revision`, `license` e i percorsi locali
`dic`/`aff`; `dic_digest` e `aff_digest` opzionali fissano hash attesi. La CLI
controlla solo le forme passate in un array JSON e aggiunge al
`OcrLanguageLexicon` quelle accettate dall'adapter. `not_found_terms` resta una
lista di candidati incerti. Esempio d'uso:

```powershell
$env:PYTHONPATH = 'memoria-engine\code'
.\memoria-engine\.venv\Scripts\python.exe -m caduti_fonti_report.memoria_cli documents hunspell-lexicon `
  --catalog "P:\path\OcrHunspellCatalog.json" --language deu --variant de-DE-frami `
  --terms "P:\path\ocr-forms.json" --output "P:\path\OcrLanguageLexicon.json"
```

Usare `--apply` solo per creare il nuovo sidecar. Il catalogo operativo è stato
configurato fuori dal repository in
`P:\Comune\Me.Mo.Ri.a\risorse_lessicali\hunspell\libreoffice-26.8.0.3\OcrHunspellCatalog.json`.
Usa il tag LibreOffice 26.8.0.3, commit
`f635f236d61598d9ea701150bab1829b2d57ed29`; contiene quattro dizionari e
l'alias esplicito `ita_old`, con SHA-256 di `.dic`/`.aff`, metadata licenza e
avvisi conservati nella stessa directory. Nessun dizionario reale è nel
repository. Il backend opzionale `spylls 0.1.7` è installato nel virtualenv:
16 test mirati PASS senza skip e CLI preview reale PASS per tutte e cinque le
voci usando forme campione sintetiche, non trascrizioni storiche. I test
producono `ResourceWarning` per reader non chiusi da spylls al teardown; il
CLI one-shot termina correttamente, ma un eventuale uso persistente va
rivalutato.

## Riconciliazione inventario T41 - 2026-10-06

Le pagine con esiti umani documentati sono più di una e hanno granularità
diverse: `00312` ha una revisione parziale auditata; `00415` ha la revisione
conclusa dall'utente con conferma della v3; `00598` ha la preview strutturale
revisionata integralmente e confermata. Separatamente, `00007` e `00150`
dispongono di reference page-scoped verificate e confronti metrici formali.
Quindi revisione umana, reference formalizzata e confronto metrico sono stati
distinti nel planner; non serve richiedere una nuova reference come prerequisito
generale. Il prossimo incremento va riselezionato dalla roadmap usando questo
inventario, evitando review già chiuse e senza generalizzare le metriche.

## Run T41 diagnostico 00750 - 2026-10-06

Completato il run della sola pagina `T314-1275-00750.tif` nella root runtime
persistente `D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-00750-ocr-structure-20261006\`.
Il TIFF originale (3472x6096, grayscale) è invariato; SHA-256
`260f7c3a190885f6ab063c73a426aa9ed422b6752df1e91cdd0ad3adb76a66bc`.
PP-OCRv5 3.7.0 / Paddle 3.3.0, CPU, ha prodotto 74 regioni in 25.832 ms;
Tesseract 5.5.3.20260724, `deu`, OEM 1/PSM 6, ha completato in 1.492 ms.
La preview `numbered_report` contiene 72 blocchi. PaddleOCR ha ridimensionato
internamente l'input al limite di 4000 px; nessun preprocessing applicativo.

Gli otto output (raw, evidence, struttura, preview e artefatti Tesseract) e i
sette asset sono verificati tramite SHA-256; JSON, copertura di tutti i
`source_region_ids` e determinismo della struttura sono PASS. SHA-256 manifest:
`67336a35493394a1072b77ef18b0aad182b0a4fcb9a81ff0692fd80112af74ba`.
Output `unreviewed`/`diagnostic-only`; nessuna metrica, claim o fatto promosso.
La pagina `01000` resta candidata per proseguire la copertura di calibrazione;
`00072` e `00900` restano holdout.

## Run T41 diagnostico 01000 - 2026-10-06

Completato il run della sola pagina `T314-1275-01000.tif` nella root runtime
persistente `D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-01000-ocr-structure-20261006\`.
Il TIFF originale (3616x6176, grayscale) è invariato; SHA-256
`df8110f3b444a1ebed9bcff7c59d2b686f00c983987252067614e4c1d04552e3`.
PP-OCRv5 3.7.0 / Paddle 3.3.0, CPU, ha prodotto 189 regioni in 50.963 ms;
Tesseract 5.5.3.20260724, `deu`, OEM 1/PSM 6, ha completato in 1.987 ms.
La preview `numbered_report` contiene 187 blocchi. PaddleOCR ha ridimensionato
internamente l'input al limite di 4000 px; nessun preprocessing applicativo.

Gli otto output e i sette asset sono verificati tramite SHA-256; JSON, copertura
di tutti i `source_region_ids` e determinismo della struttura sono PASS.
SHA-256 manifest: `af0eafeb95b8d535c5bc17c80a724517aa28e3f1291b3b5e9ddcf38a2a225693`.
Output `unreviewed`/`diagnostic-only`; nessuna metrica, claim o fatto promosso.
Checkpoint revisione parziale: l'utente conferma contatore `000995` e intestazione
`305. Infanterie-Division`. Nel primo gruppo conferma `Abt.Ia/1`, corregge la
lettura adiacente `Wr.848/44geb` in `geh`, indica `An2` "a posto" e legge `Gsf`
nella voce datata; conferma `LIGeb.A.K.`, `Nachr. Führer`, la data `Eing.
23. AUG. 1944`, la nota `1305744 geh`, il titolo `Decknamenliste` e
l'intestazione `305.Infanterie-Division, gültig ab 1.9.44, 0000 Uhr`; la nota
manoscritta nel timbro è `16.00 R`. Riprendere dal prossimo gruppo di circa dieci
elementi insieme all'utente. Nessuna correzione è stata ancora scritta in un
derivato auditato; mantenere la preview automatica `unreviewed` fino alla
conclusione e conferma della review. `00072` e `00900` restano holdout.

## Revisione umana parziale T41 00415 - 2026-10-03

Applicate le tre correzioni esplicite dell'utente in derivati auditati nella
cartella run persistente 00415:
`human-reviewed-structure-preview.md` e `human-review-audit.json`; la nota e'
registrata anche in `review.md`. Correzioni: rimozione dello zero isolato,
`K r e 1` → `K r e l`, composizione della riga `c/ vermisst: . / .` con i
relativi `source_region_ids`. SHA-256 preview derivata
`4e868f8f464a538e0ed1d6800f6679a8dc2ef957bf8447ea72df085ff806ed20`; SHA-256
audit `59ede9c323bdc66ca72c9a04560dd220717318c971effb0df8f1dd7a039013e3`.
Raw OCR, evidence, struttura e preview automatica restano invariati; la review
copre solo i tre punti indicati e il resto della pagina resta non revisionato.
Il marcatore di claim extraction rimane disabilitato.

### Secondo passaggio di revisione parziale - 2026-10-03

Applicate in `human-reviewed-structure-preview-v2.md` altre quattro modifiche
esplicite, con audit delta in `human-review-audit-v2.json`: composizione della
label `d/ verwundet` e rimozione del blocco `a/` separato; unione di `Zugf.`
alla voce Korkiseh; correzione `B. 10.1944` in `8.10.1944`; correzione
`Lt.deR.` in `Lt.d.R.` nella voce Pfeffenbergeri. SHA-256 preview v2
`ab15aa52a61d3d93cbddc52b2a4f9bbe322eb9ee5826ed65125c23189c09d984`.
Audit v2 registra gli hash d'ingresso, il collegamento alla v1 e la
preservazione degli output automatici. La v1, i raw, evidence, struttura,
preview automatica e TIFF non sono stati modificati. La review resta parziale;
il testo residuo non e' verificato e `claim_extraction` resta `false`.

### Terzo passaggio di revisione parziale - 2026-10-03

Applicate in `human-reviewed-structure-preview-v3.md` altre due correzioni
esplicite, con audit delta in `human-review-audit-v3.json`: la data
`12.10.1944,` e' stata composta con `Veretauchung des l.Beines durch`,
rimuovendo i blocchi spurii `[illeggibile]` e `## O`; `2/ erkrenkt:` e'
diventato `f/ erkrenkt:`. SHA-256 preview v3
`93f154727a902e9f93c9f250302e099bd770b5642277a54e790cf436336f5bfa`.
La v1, v2 e gli output OCR originali restano invariati. L'utente ha poi
confermato la v3 e dichiarato terminata la revisione della pagina; stato
registrato come `human_reviewed` in `human-review-finalization.json`.
`claim_extraction` resta `false`.

## Run T41 diagnostico 00415 - 2026-10-03

Completato il run della sola pagina `T314-1275-00415.tif` nella cartella
runtime persistente
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-00415-ocr-structure-20261003\`.
Il TIFF sorgente (22.705.764 byte, SHA-256
`bf53d3656b845655aa1c4e370e554894b10b86da5c4f8c85dbce3101e2e965e8`) e' stato
processato invariato. PP-OCRv5 ha prodotto 59 regioni; il profilo
`numbered_report` ha generato 56 blocchi. Tesseract `deu` ha prodotto TXT e TSV.
Il manifest ha SHA-256
`c0d2fefa6e7b2dd3fa73ad9a9693a6ea9ca9ede44430976360736323c0774dd4`.
Verificati quattro JSON, hash di nove output e sette asset, provenance e
risoluzione completa dei `source_region_ids`. TIFF, codice, asset e run 00312
sono rimasti invariati. Output `unreviewed`/`diagnostic-only`: la struttura
densa e le righe tabellari richiedono revisione umana; nessuna metrica o claim.

Per la revisione aprire `review.md` e `structure-preview.md` nella cartella run
indicata e confrontare la preview con il TIFF. Il holdout `00072`/`00900` resta
riservato.

## Revisione parziale T41 00312 - 2026-10-03

Le correzioni puntuali fornite dall'utente sono state applicate in copie
derivate nella cartella run persistente
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-00312-ocr-structure-20261003\`:
`human-reviewed-tesseract.txt`, `human-reviewed-structure-preview.md` e
`human-review-audit.json`. La review copre esclusivamente gli elementi indicati;
il resto della pagina rimane non revisionato. Raw, evidence, struttura e
preview automatica sono invariati. Hash del TIFF, TSV raw e derivati verificati;
l'audit conserva l'hash di `review.md` allo stato d'ingresso, prima della nota
aggiunta per registrare questa revisione. Non sono state calcolate metriche né
promossi claim. Eventuali ulteriori correzioni dell'utente richiedono un nuovo
passaggio auditato; altrimenti selezionare il prossimo micro-incremento T41
secondo la roadmap.

## Stato T41 aggiornato - revisione 00312

Il campione iniziale e' stato consolidato e il run della pagina `00312` e'
completato. La revisione utente ha confermato correzioni puntuali, registrate
nei derivati e nell'audit descritti sopra; la pagina resta solo parzialmente
revisionata. Il holdout `00072`/`00900` resta riservato e non va usato per
ulteriori tarature; entrambe le pagine erano gia' state processate da Tesseract
nel pilot precedente.

## Handoff storico T41 - campione iniziale OCR

La pagina `T314-1275-00598` e' stata processata e l'intera preview
`structure-preview.md` e' stata confermata corretta dall'utente il 2026-10-03.
Non riproporla per una nuova revisione. `T314-1275-00024` e' una cartina:
escluderla dal campione OCR testuale e trattarla con un percorso cartografico
distinto.

Prossimo passo candidato: selezionare un campione iniziale complessivo di 8-10
pagine testuali rappresentative per leggibilita', lingua e layout, annotando
gli strati prima del confronto. Inventariare i run e le revisioni gia'
disponibili (incluse `00007`, `00150` e `00598`) per evitare rielaborazioni e
stabilire quali possano contribuire al campione; verificare gli input mancanti. Per
ogni pagina conservare raw PP-OCRv5/Tesseract e preview strutturata con
provenance; raccogliere la revisione umana dell'output OCR prodotto, senza
richiedere una trascrizione indipendente completa. Tenere separato un holdout
prima di estendere il campione esplorativo a 30-50 pagine. Una sola pagina
revisionata non calibra soglie autonome: misurare errori, omissioni, invenzioni,
coverage e struttura per strato; i casi incerti devono restare da revisionare.

### Inventario campione T41 - 2026-10-03

Il pilot documentato il 2026-09-26 aveva selezionato dieci pagine:
`00007`, `00024`, `00072`, `00150`, `00312`, `00415`, `00598`, `00750`,
`00900`, `01000`. Esclusa `00024` perché cartina, restano nove candidate
testuali nel range previsto. I TIFF delle altre nove sono presenti nella
directory sorgente dichiarata.

Output riusabili verificati nella root runtime: `00007` ha raw prediction ed
evidence PP-OCRv5 nei bundle smoke project-local e una reference/confronto
page-scoped già revisionati; il Tesseract del pilot 2026-09-26 risulta invece
registrato solo sotto Temp e non viene dato per persistente. `00150` ha
calibrazione, structure/evidence, raw PP-OCRv5, Tesseract e reference verificata
con confronto page-scoped. `00598` ha raw PP-OCRv5/Tesseract, evidence,
struttura e preview confermata dall'utente. Per `00072`, `00312`, `00415`,
`00750`, `00900` e `01000` sono stati verificati i TIFF, ma non un pacchetto
PP-OCRv5 persistente nella root dei run.

La selezione originaria era descritta come stratificata, ma non conservava
l'assegnazione pagina per pagina a leggibilità, lingua e layout. Le etichette
esplicite sono ora registrate qui sotto; l'holdout è separato e non va usato
per ulteriori tarature. Non riprocessare `00007`, `00150` o `00598` senza una
lacuna specifica di provenance o output.

Classificazione visiva preliminare del contatto pagina. La lingua appare
tedesca in tutte le nove scansioni; leggibilita' e layout sono etichette
descrittive da rivedere durante la correzione umana, non misure OCR.

| Pagina | Lingua | Leggibilita' preliminare | Layout osservato |
|---|---|---|---|
| `00007` | tedesco | alta | prosa dattiloscritta, paragrafi continui |
| `00072` | tedesco | bassa | registro a griglia con annotazioni manoscritte |
| `00150` | tedesco | media | elenco amministrativo denso, piu' colonne |
| `00312` | tedesco | alta | elenco cronologico dattiloscritto, una colonna |
| `00415` | tedesco | medio-bassa | rapporto denso con sezioni e righe tabellari |
| `00598` | tedesco | media | testo dattiloscritto a paragrafi numerati |
| `00750` | tedesco | bassa | modulo/registro nella parte bassa, ampia area vuota |
| `00900` | tedesco | bassa | tabella ruotata, testo minuto |
| `01000` | tedesco | media | elenco a due colonne con timbri e note manoscritte |

Suddivisione operativa: calibrazione `00007`, `00150`, `00312`, `00415`,
`00598`, `00750`, `01000`; holdout riservato `00072`, `00900`, scelti per
layout tabellare difficile e leggibilita' bassa. Tutte le dieci pagine del pilot
originario, inclusa la cartina esclusa, erano state processate con Tesseract
`deu` il 2026-09-26 in una directory Temp. Di conseguenza questo holdout non e'
mai-visto per Tesseract; va tenuto fuori da ulteriori tarature e usato solo
come controllo riservato, dichiarando la precedente esposizione.

Nessun nuovo OCR e' stato eseguito per questa classificazione.

## T41 OCR e struttura 00312 - 2026-10-03

Run completato sulla sola pagina `T314-1275-00312.tif` con input invariato,
SHA-256 `dc07ad4b397945a03909e2af8278ea110e0d5c6cc8ae021dcb519ac6f75f84f2`,
dimensioni 3632x6208, 22.548.068 byte. Output nella root runtime persistente:
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-00312-ocr-structure-20261003\`.

PP-OCRv5 ha prodotto 82 regioni in circa 41.986 ms; Tesseract 5.5.3.20260724,
lingua `deu`, OEM 1/PSM 6, ha prodotto TXT e TSV in circa 2.136 ms. La preview
usa il profilo disponibile `numbered_report` e contiene 61 blocchi. Il profilo
non interpreta la cronologia né associa date ed eventi; questi aspetti sono
esplicitamente lasciati alla revisione umana.

La pagina è stata passata intera e senza preprocessing applicativo, crop o
tile. PaddleOCR ha ridimensionato internamente la detection a
`max_side_limit=4000`; input, parametri, versioni, sette hash asset, latenze,
hash output e provenance sono nel `manifest.json`. SHA-256 del manifest:
`9f7ee6fecba7b6b0e2408548eb731538a8fa9b6e3d4831a7c3e8251e9c16586c`.
La verifica indipendente ha confermato i nove hash output, i quattro JSON e la
risoluzione/copertura di tutti gli 82 `source_region_ids`.

Tutti gli output sono `unreviewed`/`diagnostic-only`; non sono state calcolate
accuracy, CER o WER e non è stata prodotta una traduzione. Per la revisione
aprire `review.md` e confrontare `structure-preview.md` con il TIFF originale.

## T41 OCR e struttura testuale 00598 - 2026-10-03

Su indicazione dell'utente, `T314-1275-00024` è esclusa dal flusso OCR
testuale perché è una cartina e richiede un trattamento distinto. Tra le pagine
del campione T41 non ancora processate, `T314-1275-00598` è stata selezionata
dopo una verifica visiva: è una scansione dattiloscritta con paragrafi numerati.
Il run PP-OCRv5/Tesseract sulla sola pagina `00598` è completato. Ha prodotto
54 regioni PP-OCRv5, 52 blocchi `numbered_report` e output Tesseract testo/TSV
nella cartella esterna
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-00598-ocr-structure-20261003\`.
Lo SHA-256 della TIFF è
`2bbf335032236ebad42afae52c832ba2da301566a467fb765848619df0b0fd28`; hash di
originale, asset e output, JSON e provenance `source_region_ids` verificati.
Il 2026-10-03 l'utente ha revisionato l'intera `structure-preview.md` e ne ha
confermato la correttezza, incluse le correzioni di allineamento del modulo e
la rimozione dei due marcatori/segni spurii. La preview è quindi revisionata
umanamente; raw OCR ed evidence restano output diagnostici originali e invariati.
Nessuna metrica di accuratezza è stata calcolata. `00024` resta esclusa dal
flusso OCR testuale perché è una cartina e richiede un trattamento distinto.

## T41 primo OCR e struttura 00024 - 2026-10-02

Il TIFF `T314-1275-00024.tif` e' stato identificato (5680 x 6096, 34,625,988
byte, SHA-256 `59b11bc76cd0cff02a705703e45151e5298003f615f767f2387f9aae36b06623`).
Su autorizzazione dell'utente e' stato usato `memoria-engine/.venv` con Paddle
3.3.0/PaddleOCR 3.7.0, pesi PP-OCRv5 locali e Tesseract 5.5.3.20260724.
Il pacchetto non revisionato e' in
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-00024-ocr-structure-20261002\`:
76 regioni PP-OCRv5, 73 blocchi nella bozza strutturale `numbered_report` e una
trascrizione Tesseract `deu` di 611 caratteri. La preview conserva gli ID delle
regioni sorgente. PaddleOCR ha ridimensionato la pagina al limite massimo di
4000 px; il risultato e' solo una bozza da correggere, senza metriche di
accuratezza. Hash e dimensioni della TIFF sopra riportati sono stati verificati
e l'originale non e' stato modificato. Punto di revisione: `review.md` e
`structure-preview.md` nella cartella runtime indicata.

Aggiornamento del 2026-10-02: il confronto Tesseract/PP-OCRv5 su `00150` e'
stato completato il 2026-10-01. Le metriche page-scoped sono PP-OCRv5 CER
`0.145366`, WER `0.126904`; Tesseract CER `0.324046`, WER `0.385787`.
Questo corregge la nota sottostante che indicava Tesseract come non disponibile.
Il campione iniziale T41 resta incompleto: serve una reference verificabile per
ciascuna delle altre pagine selezionate.

## T41 reference umana e confronto 00150 - 2026-10-01

La conferma dell'utente su testo e struttura è stata formalizzata come
`OcrPageReference` esterna con `origin: human_verified`, `review_status:
verified`, audit e identità completa della pagina. Il confronto PP-OCRv5 sulla
stessa pagina è eleggibile secondo il contratto T38: CER `0.145366`, WER
`0.126904`, coverage token `0.215736`, invention rate `0.7875`.

Il risultato è limitato a `T314-1275-00150` e alla configurazione PP-OCRv5
project-local; non è una dichiarazione di accuratezza generale. La struttura
OCR presenta ancora divergenze rispetto ai 27 blocchi della ricostruzione umana
(76 blocchi OCR) e non è disponibile un output Tesseract comparabile.

## Revisione umana glossario 00150 - 2026-10-01

L'utente ha confermato come `human_verified` gli scioglimenti degli acronimi e
delle abbreviazioni presenti nella preview della pagina `T314-1275-00150`.
Sono stati creati nuovi derivati esterni, senza sovrascrivere quelli candidati:
`t41-00150-human-verified-20261001/acronym-mentions-00150-human-verified.jsonld`,
`layout-translation-glossary-human-verified.md` e `human-review-audit.json`.
Le 62 occorrenze conservano pagina, regioni, fonti e hash; restano false le
autorizzazioni per estrazione di claim e presenza territoriale. Il glossario
sorgente, l'OCR grezzo e i TIFF non sono stati modificati.

## T41 calibrazione page-scoped 00150 - 2026-10-01

Selezionata `T314-1275-00150.tif` perché combina testo, tabelle, colonne e
acronimi militari. È stato creato il pacchetto esterno
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-00150-calibration-20261001\`
con manifest, report diagnostico e registro di 102 regioni. Lo SHA-256 della
pagina è `f30fff601f1969426b66f77676c4878f3e5b09f230e5cb1a0a6c3443eb6fb7c7`.

Le coordinate sono derivate deterministicamente dai `rec_polys` preservati;
`rec_boxes` è stato escluso fail-safe perché non allineato a `rec_texts`.
L'ordine registrato è solo quello dell'array sorgente e non implica ordine di
lettura semantico. Il pacchetto è `unreviewed`/`diagnostic-only`: CER, WER e
accuracy non sono stati calcolati perché manca una reference umana verificata.
Nessun TIFF, file del repository, claim o fatto verificato è stato modificato.

## Chiusura riallineamento documentale T41-T42 - 2026-10-01

T42 e' completata secondo i criteri di uscita verificati: `documents
glossary-preview` e `documents glossary-diff` producono preview/diff distinti,
con versione e digest del glossario, provenance e protezione delle traduzioni
gia' revisionate. I 3 test offline mirati sono PASS; nessun claim, profilo o
fatto storico e' stato promosso.

Sono inoltre completate la migrazione degli asset OCR nella root project-local
esterna al repository (52 file verificati con SHA-256, mismatch 0) e il relativo
smoke test (51 regioni, manifest/raw/structured evidence JSON validi). Il campo
`rec_boxes` non allineato a `rec_texts` e' stato escluso fail-safe e registrato.

T41 resta bloccata per completare la calibrazione del campione stratificato:
al momento e' verificata una sola reference page-scoped, per `00150`. Non sono
stati modificati TIFF, profili canonici, claim o fatti verificati. Il prossimo
passo e' acquisire reference verificabili per le altre pagine selezionate;
quindi riprendere i confronti page-scoped.

## Chiusura T42 diff glossario versionato - 2026-09-28

Completato il comando `memoria documents glossary-diff`, che confronta due
preview `CandidateMilitaryGlossaryMentionSet` e produce un diff derivato con
versioni, digest dei preview, identificativi delle menzioni e provenance già
presente nelle evidenze. Le traduzioni con `review_status` diverso da
`unreviewed` sono protette: la revisione precedente resta il valore effettivo e
la nuova traduzione è esposta solo come proposta. L'output è preview-first,
creazione esclusiva e idempotente con `--apply`; nessun claim o fatto storico è
promosso. Test mirati: 3/3 PASS. Questo completa T42; non resta un diff da
implementare.

Il diff non riconcilia automaticamente menzioni con identificativi cambiati e
non sostituisce la revisione umana; questi restano rischi/limiti espliciti.
Il prossimo passo va ricalcolato dalla roadmap, senza pre-selezionare un nuovo
incremento in questa nota.

## T42 CLI glossario versionato - 2026-09-28

Implementato il comando preview-first `documents glossary-preview`.
Riceve esplicitamente un `DocumentStructure` e una risorsa JSON-LD
`MilitaryGlossary`, calcola versione e digest SHA-256, conserva gli ID delle
voci e delle regioni sorgente e produce un `CandidateMilitaryGlossaryMentionSet`.
Senza `--apply` non scrive; con `--apply` crea un nuovo output e una seconda
esecuzione identica viene riconosciuta come `skipped_existing`. Un output già
esistente ma diverso viene rifiutato. Il diff tra versioni e la gestione delle
revisioni umane sono ora completati come parte di T42; nessuna promozione
canonica automatica e' stata introdotta.

## Verifica documentale della sessione - 2026-09-28

Il playbook `codex-document-analysis-core.md` ora formalizza il glossario
militare come risorsa JSON-LD versionata, il comando CLI preview-first, la
provenance obbligatoria e il confine tra menzione candidata e fatto storico.
La ricostruzione manuale delle sigle spezzate resta limitata a copie di
lettura; non e' stata aggiunta alcuna promozione automatica o nuova fonte.

## Estensione glossario e anteprima 00150 - 2026-09-28

La risorsa JSON-LD è stata estesa alle forme composte e specialistiche
(`U'Arzt`, `U'Vet.`, `O'Vet.`, `St.Vet.`, `Geb.Art.Sch.`, `Fhr.Res.`,
`Gen.Kdo.`, `Gen St d H`, `Gen Qu`, `Lehrg.`, `Bttr.-Fhr.`, `Abt.Arzt` e
`Abt.Vet.`). Le occorrenze candidate sono ora 62 su 26 voci. L'anteprima
Markdown è stata rigenerata; le sigle spezzate dalla disposizione tabellare sono
annotate manualmente solo nella copia di lettura.

## Anteprima leggibile con glossario 00150 - 2026-09-28

Creata la copia esterna
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-00150-structure-draft-20260928\layout-translation-glossary-preview.md`.
Applica gli scioglimenti candidati tra parentesi quadre senza modificare la
forma originale e senza sovrapporre annotazioni. La bozza strutturale originale
resta disponibile separatamente.

## Occorrenze glossario 00150 - 2026-09-28

Generato l'artefatto JSON-LD esterno
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-00150-structure-draft-20260928\acronym-mentions-00150.jsonld`.
Collega 42 occorrenze a 13 voci del glossario con `source_region_ids`, hash
della pagina e contesto OCR. Tutte le occorrenze restano `unreviewed` e non
abilitano estrazione di claim o risoluzione di unità.

## Risorsa JSON-LD glossario Wehrmacht - 2026-09-28

Aggiunta `memoria-knowledge/glossary/military/de.ww2.wehrmacht-sourced.jsonld`.
La risorsa contiene 13 voci comuni con `source_references` URL, stato
`unreviewed` e separazione tra termini, abbreviazioni e traduzioni. Il loader
militare esistente la legge automaticamente insieme a `de.basic.jsonld`.
Le sigle dipendenti dal contesto della pagina 00150 non sono state sciolte in
questa prima alimentazione.

## Glossario acronimi 00150 - 2026-09-28

È stato preparato il glossario esterno candidato
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-00150-structure-draft-20260928\acronym-glossary-candidate.md`.
Le espansioni sono separate in certo, probabile e da verificare; la trascrizione
mantiene sempre la forma originale. Le fonti consultate includono il
Bundesarchiv e repertori di abbreviazioni della Wehrmacht.

## Ricostruzione struttura originale 00150 - 2026-09-28

La bozza strutturale piatta è stata sostituita da
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-00150-structure-draft-20260928\layout-translation-draft.md`.
La pagina è stata ricostruita come: intestazione, tabella a due colonne per le
categorie a–f, tabella delle assegnazioni g), tabella dei comandi h) e tabella
finale i). Nei derivati la correzione utente `3o5` → `305` è stata applicata;
`structured-evidence.json` resta intatto come evidenza OCR grezza.

## Traduzione candidata 00150 - 2026-09-28

È stata preparata nella root runtime la bozza esterna
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-00150-structure-draft-20260928\translation-draft.md`.
Contiene 76 blocchi, gli ID delle regioni e una traduzione italiana preliminare.
Gli acronimi militari restano non espansi; le righe dubbie sono marcate per la
verifica umana. Non è una traduzione approvata né un output canonico.

## Correzione marker Markdown 00150 - 2026-09-28

La bozza conserva ora il testo OCR anche quando il blocco ha status
`unrecognized`: il marker diventa `[struttura non riconosciuta]`, non
`[illeggibile]`. Il marker `[illeggibile]` resta riservato ai blocchi senza
testo OCR. La bozza esterna è stata rigenerata con 76 blocchi; per esempio la
regione `ocr-region-ea22db57e397714969a603bf` riporta `Geb.Art.Sch.Dachstein
vom` come testo riconosciuto.

## Struttura Markdown 00150 - 2026-09-28

Il parser ora usa i poligoni OCR già presenti per derivare coordinate di
ordinamento quando `rec_boxes` è scartato per disallineamento. Il test mirato
aggiunto e la suite T38/T41 eseguono 17 test con esito PASS. La bozza esterna
è in `D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-00150-structure-draft-20260928\structure-draft.md`;
i blocchi non riconosciuti restano `unknown` e gli acronimi non vengono
espansi automaticamente.

## Run OCR T41 su 00150 - 2026-09-28

La pagina `T314-1275-00150.tif` è stata processata in sola lettura. PP-OCRv5
ha prodotto 102 regioni; `rec_boxes` è stato escluso fail-safe perché non
allineato a `rec_texts`. Tesseract `deu` (`--psm 6`, `--oem 1`) ha prodotto
una seconda lettura in stdout. La pagina contiene numerosi acronimi militari:
la trascrizione candidata dovrà conservarli letteralmente e separare ogni
espansione come ipotesi non verificata. Nessuna reference umana, traduzione,
claim o output canonico è stato scritto.

## Chiusura sessione 2026-09-27

T41 sulla pagina `00007` è chiuso: reference umana verificata, identità/hash
coerenti e confronto read-only completato. La pagina candidata successiva è
`00024`, ma non è stata avviata; richiede una nuova reference page-scoped
umana. Nessun TIFF, output persistente, profilo, claim o fatto verificato è
stato modificato.

## Chiusura confronto T41 con reference verificata - 2026-09-27

La reference di `T314-1275-00007` è stata corretta e confermata dall'utente;
la trascrizione resta esterna al repository. Identità pagina, hash e anchor
originale coincidono per entrambi gli engine. Risultato finale in memoria:
PP-OCRv5 CER `0.167296`, WER `0.238095`; Tesseract CER `0.887210`, WER
`1.693878`. Il confronto è eleggibile secondo T38 e mostra un vantaggio netto
di PP-OCRv5 su questa pagina; non costituisce una soglia generale né una
promozione automatica per l'intero corpus.

## Normalizzazione diacritici T41 - 2026-09-27

Rimuovendo soltanto i diacritici dalla reference e dagli output, PP-OCRv5
raggiunge CER `0.184524` e WER `0.311864`; Tesseract raggiunge CER `0.892316`
e WER `1.705085`. La normalizzazione isola il limite della tastiera, ma la
reference resta `draft`: i valori sono diagnostici e non costituiscono accuracy.

## Review mirata T41 - 2026-09-27

Il confronto visivo/testuale iniziale mostra PP-OCRv5 più vicino alla
trascrizione fornita nella prima sezione (`Tätigkeitsbericht`, periodo e
apertura del paragrafo); Tesseract è molto più rumoroso. Questa è una
osservazione di triage, non una misura di accuracy. Il prossimo passo è
confermare manualmente le parole divergenti e completare, se necessario, la
trascrizione page-scoped.

## Confronto diagnostico con reference utente draft - 2026-09-27

La trascrizione fornita per `T314-1275-00007` è stata usata soltanto in
memoria come reference umana `draft`, senza salvarne il testo nel repository.
L'identità della pagina e l'hash coincidono con entrambe le evidenze. Metriche
diagnostiche: PP-OCRv5 CER `0.203243`, WER `0.416949`, coverage `0.013559`;
Tesseract CER `0.895135`, WER `1.722034`, coverage `0.00339`. Questi valori non
sono accuracy: la reference non è ancora verificata e la trascrizione è
parziale/normalizzata senza caratteri tedeschi.

## Run confronto grezzo T41 - 2026-09-27

Su `T314-1275-00007.tif` il confronto read-only ha appaiato l'evidenza
PP-OCRv5 project-local già presente con una nuova lettura Tesseract `deu`
(`--psm 6`, `--oem 1`). PP-OCRv5 ha prodotto 51 regioni e 358 token;
Tesseract 585 token. L'overlap lessicale su token distinti è `0.197248`.
Questo è un indicatore di disaccordo tra engine, non una misura di accuratezza:
non essendoci reference umana page-scoped, CER/WER e accuracy restano sospesi.
Nessun TIFF, output persistente, profilo, claim o fatto verificato è stato
modificato.

## Chiusura micro-slice codice T41 - 2026-09-26 18:45

Implementato `ocr_comparison.py`: il runner legge un manifest esplicito,
ricostruisce `DocumentStructure` dall'evidenza e delega le metriche al
contratto T38. Il report è deterministico e read-only; input, raw OCR, TIFF e
output canonici non vengono modificati. I 2 test mirati passano su fixture
sintetiche. La reference reale resta necessaria prima di qualsiasi metrica di
accuratezza o confronto operativo Tesseract/PP-OCRv5.

## Preflight reference T41 - 2026-09-26 18:15

La ricerca read-only nella root runtime project-local e nella cartella del
campione TIFF non ha trovato file di reference umana, ground-truth o
annotazione verificabile. Il confronto Tesseract/PP-OCRv5 resta sospeso:
non vengono calcolate CER/WER, non si dichiara accuratezza e non si modificano
output OCR, TIFF o dati canonici.

## Selezione sessione 2026-09-26 - T41 reference page-scoped

È stato selezionato il micro-incremento operativo T41 per confrontare
Tesseract e PP-OCRv5 usando solo la root project-local e artefatti con
provenance verificabile. Il preflight read-only conferma 996 TIFF disponibili,
ma non trova reference umane page-scoped con identità della pagina, hash e
coordinate sufficienti. CER/WER, accuracy e promozioni restano quindi sospesi;
non sono stati modificati TIFF, output OCR, profili, claim o fatti verificati.

Il prossimo passo è rendere disponibile una reference esterna verificabile per
un sottoinsieme del campione, quindi ripetere il preflight prima di eseguire
qualsiasi confronto.

## Nota di riuso della documentazione OCR - 2026-09-26

Le sezioni storiche sottostanti che citano `%TEMP%` o cache utente descrivono
run già eseguiti e non sono istruzioni riutilizzabili. La procedura corrente è
nel playbook `playbooks/codex-document-analysis-core.md` e richiede la root
project-local `D:\CaDiMalanca\me.mo.ri.a-kb-runtime\`, directory modello
esplicite, manifest e hash verificati.

## Chiusura smoke test dalla root project-local - 2026-09-26

Il runner PP-OCRv5 è stato eseguito usando esclusivamente:

- asset: `D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-assets\`;
- cache: `D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-cache\`;
- output: `D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs\t41-project-local-smoke-20260926\`.

Lo smoke test su `00007` è riuscito con 51 regioni e latenza `44231.912 ms`.
Manifest, raw prediction e structured evidence sono JSON validi e dichiarano
`cache_policy: project_local_only`. Durante la normalizzazione il campo
opzionale `rec_boxes` è risultato non allineato a `rec_texts` ed è stato
escluso fail-safe; l'evento è registrato nel manifest. Nessuna accuracy,
CER/WER o promozione è stata calcolata.

Il prossimo passo è raccogliere reference page-scoped esterne e confrontare
PP-OCRv5 project-local con Tesseract.

## Chiusura migrazione asset OCR project-local - 2026-09-26

È stata creata la root persistente fuori dal repository:
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\`.

Sono stati copiati `PP-OCRv5_mobile_det_infer`,
`latin_PP-OCRv5_mobile_rec_infer`, `tessdata` e i tre artefatti dello smoke
test T41. Il controllo ha verificato 52 file con SHA-256, senza mismatch. Il
manifest di migrazione è
`D:\CaDiMalanca\me.mo.ri.a-kb-runtime\migration-manifest.json`.

Le sorgenti sotto `C:\Users\info\AppData\Local\MeMoRiA\` sono state
conservate e nessun TIFF o file del repository è stato modificato. Il prossimo
passo è configurare il runner per usare esclusivamente la nuova root e
rieseguire uno smoke test, prima del confronto con reference page-scoped.

## Chiusura requisito root project-local OCR - 2026-09-26

È stato formalizzato il vincolo che venv/runtime, versioni, pesi, cache,
`tessdata`, output di run e manifest OCR siano locali al progetto, sotto una
root persistente dichiarata e associata a Me.Mo.Ri.A. `Temp` e cache utente
implicite non sono dipendenze operative ammesse.

Gli asset grandi o operativi restano fuori dal repository Git; root, versioni,
hash e provenance devono essere configurabili e verificabili. In questo
micro-incremento non sono stati spostati o scaricati file e non sono stati
modificati TIFF, dati storici canonici, profili o claim.

Il prossimo incremento runtime separato dovrà migrare e verificare gli asset
attuali da `C:\Users\info\AppData\Local\MeMoRiA\ocr-assets` e
`C:\Users\info\AppData\Local\MeMoRiA\ocr-runs` verso la root dichiarata,
preservando versioni, hash e provenance. Dovrà inoltre eliminare ogni
dipendenza operativa residua da `Temp` o cache utente implicite.

## Chiusura smoke test PP-OCRv5 - 2026-09-26

I pesi PP-OCRv5 erano già installati nella posizione persistente
`C:\Users\info\AppData\Local\MeMoRiA\ocr-assets\`; il controllo precedente
aveva considerato soltanto la cache temporanea. Lo smoke test su
`T314-1275-00007.tif` è riuscito con PaddlePaddle `3.3.0`, PaddleOCR `3.7.0`,
CPU e `enable_mkldnn=false`.

Il run ha prodotto 51 regioni in `41925.245 ms` e ha scritto manifest, raw
prediction e structured evidence in
`C:\Users\info\AppData\Local\MeMoRiA\ocr-runs\t41-ppocrv5-smoke-20260926`.
Gli hash di sorgente, modelli e output sono nel manifest. PaddleOCR ha
ridimensionato internamente la pagina al limite effettivo `max_side_limit=4000`;
non sono state calcolate accuracy, CER/WER né claim storici.

Il prossimo passo è raccogliere reference page-scoped esterne per un
sottoinsieme del campione T41 e confrontare PP-OCRv5 con Tesseract.

## Chiusura preflight runtime PP-OCRv5 - 2026-09-26

Il preflight iniziale aveva verificato solo la cache temporanea e aveva quindi
segnalato erroneamente l'assenza dei pesi. Una ricerca successiva ha trovato
le directory persistenti nella cartella Me.Mo.Ri.A; il runtime locale importa
PaddlePaddle `3.3.0` e PaddleOCR `3.7.0`.

`C:\Users\info\AppData\Local\Temp\memoria-ppocr-v5-20260919\models\PP-OCRv5_mobile_det_infer`

`C:\Users\info\AppData\Local\Temp\memoria-ppocr-v5-20260919\models\latin_PP-OCRv5_mobile_rec_infer`

Il runner PP-OCRv5 può quindi essere avviato usando i pesi persistenti. Non
sono stati eseguiti download o installazioni; lo smoke test successivo ha
confermato l'inferenza su `00007`. Restano da raccogliere reference
page-scoped per il confronto con Tesseract.

## Chiusura T41 pilot OCR su 10 pagine - 2026-09-26

Dal percorso corretto `P:\Comune\Me.Mo.Ri.a\documenti_da_processare\foto\T314 R1275`
sono state selezionate 10 pagine stratificate: `00007`, `00024`, `00072`,
`00150`, `00312`, `00415`, `00598`, `00750`, `00900`, `01000`. Le pagine
`00026` e `00028` sono state escluse perché già analizzate.

La delega custom si è interrotta prima dell'avvio, senza output; il fallback
delimitato ha completato Tesseract `deu` su 10/10 TIFF e ha prodotto TSV raw
solo nella directory temporanea esterna
`C:\Users\info\AppData\Local\Temp\memoria-t41-ocr-calibration-20260926`.
Non sono stati modificati TIFF o repository. PP-OCRv5 non è stato eseguito in
questo pilot; non sono state calcolate accuracy, CER/WER o promozioni senza
reference page-scoped.

Il prossimo passo candidato è raccogliere reference page-scoped esterne per
un sottoinsieme del campione e ripristinare/verificare il runtime PP-OCRv5
prima di un confronto tra engine, crop o trasformazioni.

## Preflight T41 - disponibilita' campione OCR - 2026-09-26

Il percorso esterno dichiarato contiene due sole pagine TIFF reali (`00026` e
`00028`), i due sidecar e output OCR/Markdown derivati. Non e' quindi
disponibile il campione minimo di 8-10 pagine richiesto dalla calibrazione T41.

Il preflight e' stato read-only: nessuna immagine e' stata modificata, nessun
nuovo run OCR e' stato avviato e la riga 5 di `00026` non viene ripetuta. Per
avviare T41 servono almeno altre 6-8 pagine reali, con identita', hash e
reference page-scoped esterna al repository per il sottoinsieme di calibrazione.

## Chiusura T41 - calibrazione OCR stratificata - 2026-09-25

La roadmap ora delimita un protocollo in due fasi: 8-10 pagine iniziali e,
solo dopo, 30-50 pagine esplorative stratificate per leggibilita', lingua e
layout. Il confronto previsto copre Tesseract, PP-OCRv5, crop/tile e
trasformazioni, con reference umane page-scoped mantenute fuori dal repository.
CER/WER, coverage, omissioni, invenzioni, geometrie, ordine e latenza restano
metriche di calibrazione; calibrazione e holdout vanno separati prima
dell'estensione. Nessuna promozione automatica o claim di accuratezza e' stato
introdotto e nessun testo reale e' stato copiato.

## Chiusura T40 checkpoint structured persistente - 2026-09-25

Il batch `documents structure` ora preflighta un manifest
`StructuredMarkdownCheckpoint` versione `1.0`, con root, profilo,
`checkpoint_id` e numero di evidenze. La preview espone il manifest che sarebbe
creato senza scrivere file; `--apply` lo crea in modo esclusivo e un rerun con lo
stesso batch lo riconosce come compatibile. Un manifest esistente con root,
profilo, digest o conteggio diversi viene diagnosticato e blocca l'apply senza
sovrascriverlo o produrre Markdown aggiuntivo.

I 5 test offline di `tests.test_document_structure_cli` sono PASS. Le fixture
sono esclusivamente sintetiche; sono rimasti invariati contratto OCR, Markdown
derivato, TIFF, profili, claim e fatti verificati. Il manifest non introduce
resume parziale o batch massivo.

## Chiusura sessione 2026-09-22 - stato OCR corretto

Confermato che la riga 5 del crop `00026` non e' lavoro pendente: reference
umana, confronto T38 e metriche sono gia' stati completati. Il candidato OCR
resta non approvato, ma l'analisi non va ripetuta.

La sessione si chiude senza modifiche runtime. Il planner mantiene selezionato
il prossimo micro-incremento T40 sul manifest persistente del checkpoint
structured, con `next_action: resume`; la delega verra' avviata solo nella
sessione di implementazione.

## Selezione sessione 2026-09-22 - prossimo incremento T40

Ricalcolato il prossimo micro-incremento dopo la chiusura del checkpoint
in-memory: manifest persistente del checkpoint structured, con preflight,
apply esplicito, creazione esclusiva, rerun idempotente e diagnosi dei mismatch
senza sovrascrittura. Il manifest non abilita ancora resume parziale, retry OCR o
batch massivi.

Il routing intenzionale e' `medium / mmr_implementer / gpt-5.6-terra / medium`.
Gli strumenti di delega sono disponibili; la precedente voce "Nessuna delega
custom disponibile" resta nella traccia storica e non descrive questo candidato.

# Chiusura sessione 2026-09-22 - checkpoint batch structured T40

Il report di `documents structure` ora espone `checkpoint_id` SHA-256 e
`checkpoint_item_count`. Il digest deriva dai path relativi ordinati e dai byte
delle evidenze `*.evidence.json`; resta in-memory, non scrive un file checkpoint
e non cambia preview/apply, idempotenza, error isolation o provenance.

I 4 test mirati passano. Il test dedicato verifica che il checkpoint resti
stabile tra preview/apply/rerun e cambi quando cambia un'evidenza. Sono state
usate solo fixture sintetiche; nessun documento reale, profilo, claim o fatto
verificato è stato modificato.

## Selezione sessione 2026-09-22 - T39 resolver visuale preview-only

Il risultato T38 sulla riga ambigua di `00026` soddisfa l'ingresso condizionale
di T39: esiste un errore misurato, ma non ancora un beneficio dimostrato di un
resolver visuale. Il micro-incremento corrente definisce solo il contratto
preview-only e il test con resolver iniettato; non effettua chiamate live e non
promuove o corregge automaticamente il candidato OCR.

Il contratto T39 e' completato: il resolver riceve crop, candidato OCR e
provenance page-scoped e puo' restituire solo testo o `[illeggibile]`. I 4 test
mirati passano. L'integrazione con un VLM reale resta fuori scope e non e'
giustificata finche' un confronto verificato non dimostra beneficio.

### Sessione 2026-10-16 - valutazione VLM e CLI di coorte

Il pilot live sul crop ambiguo adjudicato della pagina `00007` ha verificato
Ollama WSL 0.34.2 e i modelli `qwen3-vl:4b`, `qwen3-vl:8b`, `gemma3:4b`.
Nessuna delle tre risposte testuali e' stata esatta: Qwen ha restituito campi
`response` vuoti con generazione terminata per `length`; Gemma ha prodotto una
stringa non corrispondente alla reference `vorzustoßen`. Il campione di un solo
crop non dimostra beneficio, affidabilita' generale o il target pilot 5%; non
sono stati consultati holdout e auto-validation resta disattivata.

Per rendere ripetibile la prova, `documents vlm-crop-evaluate` esegue una coorte
esterna di crop da immagine sorgente, bbox e reference `OcrPageReference`
hash-bound e human-verified. Verifica tutti gli input prima del runtime,
confronta output e reference senza inviare la reference al modello e registra
digest, prompt, output, stato di generazione, latenze e metriche per coorte.
Su Windows chiama `curl` da WSL; non usa un Ollama Windows. Preview esegue
comunque inferenza live; `--apply` scrive esclusivamente il report nuovo. Test e
fixture sono sintetici e offline.

## Chiusura T40 CLI strutturata - 2026-09-22

Il comando `documents structure` consuma solo `OcrPageEvidence`, ricostruisce
`DocumentStructure` e produce Markdown derivato. La modalita' predefinita e'
preview read-only; `--apply` crea output mancanti in modo esclusivo e il run
ripetuto li salta. I 3 test mirati passano su fixture sintetiche.

Il report ora include conteggi per stato, `duration_ms` e
`throughput_items_per_second`, mantenendo error isolation e provenance senza
scritture implicite.

## Selezione sessione 2026-09-22 - intake reference 00026

T38 e T38a runtime sono completati. La reference umana della riga 5 di
`T314-1275-00026` è già stata valutata e confermata insieme all'operatore,
usando un crop prodotto dal pilot T36. Il manifest registra pagina originale,
hash, variante e bbox; il testo umano non viene copiato nel repository.

La reference resta separata da OCR e suggerimenti. Il confronto T38 già
registrato sulla riga restituisce CER `0.825`, WER `1.0`, coverage `0.0` e
invention rate `1.0`; il candidato resta non approvato. T39 rimane condizionale.

## Selezione sessione 2026-09-22

Il prossimo micro-incremento è la raccolta page-scoped della reference umana
per un solo crop rappresentativo di `00026`, seguita dalla valutazione offline
T38. Il testo umano non viene copiato nel repository: servono conferma,
coordinate, hash e identità della pagina originale. T39 resta condizionale a
errori misurati; T40 non viene anticipato.

La reference umana della riga 5 del crop è stata confermata in conversazione;
il testo non viene copiato nel repository. Il report T38 è già stato verificato;
il prossimo passo è mantenere questa provenance nel passaggio successivo.

T38a è ora formalizzato nella roadmap: ranking lessicale offline, raw OCR
immutato, suggerimenti provenance-safe e decisione umana separata. I dizionari
reali restano input esterni; le fixture del motore sono sintetiche.

## Chiusura T38a 2026-09-22 - ranking lessicale offline

Il contratto `LexiconEntry` e `rank_ocr_candidates` producono suggerimenti
deterministici per token, con distanza edit, soglia esplicita, provenance della
voce (`category`, `source_id`, `version`) e stato `unreviewed`. Il raw OCR non
viene modificato e nessun candidato viene promosso automaticamente.

I 3 test mirati passano; JSON planner e `git diff --check` sono PASS. Le fixture
sono sintetiche: non sono state usate trascrizioni o dizionari storici reali e
non si dichiara accuratezza OCR. Il prossimo passo resta la reference
page-scoped di un crop `00026`; T39 resta condizionale a errori misurati.

## Strategia accettata 2026-09-20 - qualità OCR su larga scala

Strategia approvata dall'utente: iniziare con T36 sui TIFF guida `00028` (pagina
intera) e `00026` (crop rappresentativi), esponendo output, crop e provenance
per la revisione condivisa. Proseguire con T37 (struttura/Markdown deterministici),
T38 (reference stratificata e metriche), T39 (VLM condizionale su crop ambigui,
solo se il confronto con reference dimostra beneficio) e T40 (CLI e batch
progressivo).

Per la calibrazione su scala, il campione iniziale di 30-50 pagine è esplorativo,
non una garanzia statistica; separare calibrazione e holdout e controllare
casualmente anche output non segnalati. Confidence, disaccordo e processabilità
servono solo al triage. Il batch deve mantenere provenance, checkpoint
idempotenti, retry limitati ed error isolation; monitorare throughput, p95,
costo per 1000 pagine e minuti di review per 100. Nessuna soglia numerica o
accuratezza sulle scansioni reali è dichiarata. I fatti pubblicabili richiedono
sempre fonte tracciabile e revisione umana.

## Chiusura T36 2026-09-20 - pilot trasformazioni e tile OCR

Pilot tecnico sui due TIFF guida (3632x6192): byte hash raw uguali agli
originali, prova della fedelta' della copia TIFF ma non della correttezza della
trascrizione; per pagina, quattro varianti full-page (raw/grayscale/contrast/
threshold) e sei tile raw 2400x2400 con overlap 200. Totale: 8 output full-page,
12 tile e 20 output OCR. Provenance e geometrie verificate; review tecnica PASS,
senza rilievi. Il runtime segnala `max_side_limit=4000` anche con 8192
configurato; i tile restano a 2400. Il threshold danneggia soprattutto 00026.
Full-page e tile divergono su parole ambigue, incluso il caso "Vecohis"/"Boden":
non si sceglie ne' promuove una lettura. Confidence piu' alta dopo contrast non
prova accuratezza. Tesseract, LLM o VLM non correggono automaticamente e in
silenzio il testo; un VLM sara' valutato solo condizionalmente su crop ambigui,
dopo una reference umana e se una prova mostra beneficio. Gli output sono in
`%TEMP%\memoria-t36-ocr-transform-pilot-20260920-final` e restano `unreviewed`.
La review visiva utente ha preferito `contrast-x1.8` per entrambe le pagine;
per `00028` le varianti sono tutte ragionevolmente leggibili. Gli overview
`visual-review` mostrano solo la parte alta a sinistra e appaiono ritagliati.
Questa e' una segnalazione sugli artefatti visivi, non una validazione OCR.

## Chiusura T37 2026-09-20 - struttura deterministica e Markdown

Stato: **completato il 2026-09-20**. Sei test mirati T37 sono passati; il
controllo `python -m json.tool` sul planner e `git diff --check` sono PASS. La
review indipendente finale e' PASS.

`DocumentStructure` e' stato introdotto come derivato page-scoped di
`OcrPageEvidence`. I profili espliciti `leader_list_report` e `numbered_report`
usano geometria, ordine verticale, indentazione e pattern semplici. Ogni blocco
mantiene `source_region_ids`; `status` e `structure_confidence` descrivono la
regola strutturale e restano distinti dalla confidence OCR. Il Markdown deriva
solo da questa struttura e annota ogni blocco con la provenance. Materiale
vuoto o non riconosciuto diventa `[illeggibile]` o `unknown`, senza completare
testo. I golden test usano soltanto OCR sintetico: non sono state processate
immagini reali e non e' dichiarata accuratezza. La revisione visiva T36 ha
preferito `contrast-x1.8` per entrambe le pagine; le varianti `00028` sono
state giudicate abbastanza leggibili, mentre gli overview mostravano solo la
parte alta a sinistra e apparivano ritagliati. Questo feedback riguarda gli
artefatti visivi e non verifica il testo OCR o la sua accuratezza. Il rischio
residuo T37 resta limitato a profili verificati con fixture sintetiche, senza
claim di accuratezza su documenti reali. Prossimo candidato: T38, subordinato
alla disponibilita' di una reference umana verificata.

## Chiusura sotto-incremento T38 2026-09-21 - contratto reference e metriche offline

Il micro-incremento `t38-human-reference-contract-offline-metrics` è
completato. `OcrPageReference` lega testo e annotazioni strutturali a una
pagina originale tramite identità stabile; l'evaluator confronta CER/WER,
coverage e invenzioni, ordine/tipo dei blocchi e pairing label-valore. I
risultati mantengono la provenance OCR completa e distinguono la pagina
originale da crop e varianti. L'eleggibilità per misure reali richiede audit
`human_verified`, reference verificata e identità pagina corrispondente.

I 17 test mirati e la review indipendente conclusiva sono PASS; la fixture JSON
è sintetica e valida solo il comportamento deterministico. In seguito alla
chiusura del micro-incremento, l'utente ha fornito e confermato la trascrizione
umana della pagina 00028; il testo non viene copiato nel repository e non sono
ancora state misurate scansioni reali. Alla prossima sessione riprendere dai
crop rappresentativi della 00026, uno alla volta. T39 resta subordinato a
errori misurati su reference verificata.

## Chiusura 2026-09-20 - T35 PP-OCRv5 structured evidence

Stato: **completato il 2026-09-20**.

### Chiusura 2026-09-20

Il contratto conserva per regione testo, confidence, geometria neutra
polygon/bbox, ID stabili, hash e provenance della trasformazione, engine/modello
e lingua. I test offline/injected sono passati e la review è PASS. La stabilità
degli ID è relativa all'ordine dei risultati; non è stata dichiarata accuratezza
OCR su scansioni storiche.

Decisione di riferimento:
`memoria-bootstrap/docs/ocr-structured-evidence-strategy.md`.

### Obiettivo

Portare PP-OCRv5 dal ruolo di adapter benchmark text-only a sorgente di evidenza
OCR strutturata e tracciabile. Il nuovo contratto deve conservare per regione
`text`, `confidence`, `polygon`/`bbox`, lingua, engine/modello, trasformazione e
identificatore stabile. Non deve ancora inferire titoli, paragrafi, tabelle o
Markdown semantico.

### Motivazione

Il benchmark corrente conserva `rec_texts` ma scarta dal contratto applicativo
`rec_scores`, `rec_polys` e `rec_boxes`. Questa perdita impedisce di usare
PP-OCRv5 come base della ricostruzione strutturale. I pilot PP-StructureV3,
Docling e Qwen page-level non hanno dimostrato un vantaggio sufficiente da
giustificare un altro framework nel critical path.

### Write set atteso

- `memoria-engine/code/caduti_fonti_report/document_analysis/` per contratto e
  adapter PP-OCRv5;
- test OCR dedicati sotto `memoria-engine/tests/`;
- documentazione solo se il contratto pubblico cambia.

### Non obiettivi

- nessun VLM/LLM;
- nessuna ricostruzione Markdown;
- nessuna classificazione semantica di layout;
- nessuna modifica ai TIFF originali o al data root;
- nessuna promozione automatica di PP-OCRv5 a verita' archivistica;
- nessuna rimozione del percorso Tesseract legacy.

### Criteri di accettazione

- un payload engine-neutral conserva testo, score e geometria PP-OCRv5 senza
  ridurli a una sola stringa;
- region ID stabili e provenance permettono di risalire alla pagina e alla
  trasformazione applicata;
- il contratto tollera polygon/bbox secondo quanto disponibile dal motore;
- l'import PaddleOCR resta lazy/opt-in e non diventa dipendenza obbligatoria dei
  test standard;
- test offline/injected verificano mapping, ordine e perdita zero dei campi
  strutturali rilevanti;
- nessun renderer Markdown o parser semantico viene aggiunto in T35.

### Validazione minima

Baseline verificata il 2026-09-20:
`python -m pytest -q tests/test_document_ocr_batch.py tests/test_document_ocr_tesseract.py tests/test_ocr_markdown.py`
restituisce `31 passed, 2 failed`. Le due failure sono preesistenti nei fixture
batch che usano il token singolo `OCR` contro il gate a due token. T35 deve
separare chiaramente eventuali regressioni nuove da questa baseline e, se tocca
il gate, correggere test/semantica in un micro-incremento esplicito.

### Stop condition

Chiudere T35 quando l'evidenza PP-OCRv5 e' conservata in modo strutturato e
testabile. Il passo successivo e' T36, dedicato a crop/tiling e trasformazioni
ad alta risoluzione sui due TIFF guida; non anticipare T37-T40.

## Nota operativa 2026-09-19 - ambiente locale PP-OCRv5

Per riprodurre il setup Python su Windows, dalla cartella
`D:\CaDiMalanca\me.mo.ri.a-kb\memoria-engine` usare il venv esistente:
verificare `.venv\Scripts\python.exe`, installare `paddlepaddle==3.3.0` con
l'indice CPU ufficiale `https://www.paddlepaddle.org.cn/packages/stable/cpu/`,
installare `paddleocr==3.7.0` e verificare versioni/import con lo stesso
interprete. Prima dell'invocazione del runner impostare `$env:PYTHONPATH =
'code'`. La sequenza PowerShell copiabile è nel playbook
`playbooks/codex-document-analysis-core.md`.

I pesi non facevano parte dell'installazione dei pacchetti: erano già scaricati
ed estratti sotto `%TEMP%\memoria-ppocr-v5-20260919\models`. Le directory usate
erano detection `PP-OCRv5_mobile_det_infer` e recognition
`latin_PP-OCRv5_mobile_rec_infer`, `en_PP-OCRv5_mobile_rec_infer` e
`eslav_PP-OCRv5_mobile_rec_infer`. Il primo tentativo fallì perché presumeva
percorsi annidati `en\PP-OCRv5_mobile_rec_infer` ed
`eslav\PP-OCRv5_mobile_rec_infer`; verificare i percorsi effettivi. Non è
stato ricostruito un comando affidabile per scaricare i pesi. Non installare
pacchetti nel Python globale e non conservare i modelli nei repository.

## Chiusura 2026-09-19 - benchmark runtime PP-OCRv5

Completato il benchmark runtime sulle sei fixture sintetiche multilingue con
PaddleOCR 3.7.0, PaddlePaddle CPU 3.3.0 e PP-OCRv5 mobile; inferenza CPU con
`enable_mkldnn=false`. Su 66 token di riferimento, output 67, match 65,
omissioni 1 e aggiunte 2: accuratezza `0.970149`, copertura `0.984848`,
completezza `1.0`, invenzione `0.029851`. Metriche per lingua
accuracy/coverage/invention: `ita` `0.944444/0.971429/0.055556` (35 token di
riferimento, 36 output, 34 match); `deu`, `eng` e `rus` `1/1/0` (10/10/10,
11/11/11 e 10/10/10 rispettivamente). Cinque fixture sono perfette; la
fixture italiana degradata ha accuratezza `0.833333`, copertura `0.909091` e
invenzione `0.166667`. Latenze: 1.469-3.959 secondi per fixture. La seconda
esecuzione, con i file `.cache` esclusi dalla provenance dei modelli, ha
restituito gli stessi sei hash di risposta della prima esecuzione valida.

Provenance: SHA-256 manifest
`08a51b197d34400fdc40943ddfa7a681a4a12d4004bc2f348a38ce8346cbf436`;
hash dei pesi rilevatore `afa1820cb16c1fd0dad589d0f8b389139061c1ef6d68019685fd07be997dda5b`,
Latin `53cdc8b481a7394bb108f96d0fb3432b0a8f392e22c7d18f06dbb2d42b8b25f9`,
English `3ec8a97ed6cefe8568d3e2ee90bb193299b566a7661aa4fd52d224b96b59f66b` ed
East Slavic `f11057b05d8517868bca505271278973d706600d9dcc184cbcf5c4512091c32b`.
La verifica locale registra file attesi e hash, non autentica una firma
ufficiale del modello. Corpus solo sintetico e text-only: non sostiene claim
sull'OCR di scansioni storiche, non misura struttura/layout e non seleziona o
promuove uno stack. Prossimo passo candidato: validare un campione limitato di
scansioni rappresentative con trascrizione umana verificata, mantenendo separati
gli output dei motori.

## Chiusura 2026-09-19 - adapter benchmark PP-OCRv5

Completato l'adapter opt-in PP-OCRv5: l'import del runtime PaddleOCR è lazy e
non introduce dipendenze obbligatorie. L'esecuzione richiede directory di
modello locali con `inference.json`, `inference.pdiparams` e `inference.yml`;
la selezione linguistica mappa `ita`/`deu` a Latin, `eng` a English e `rus` a
East Slavic. Il report registra hash degli asset e versioni Paddle/PaddleOCR.
Le immagini sono lette dalle fixture locali; output e report restano in memoria,
senza scritture. L'interfaccia injected e' stata verificata dal benchmark
runtime, completato nella nota soprastante. Non ne deriva una selezione o
promozione dello stack.

## Chiusura 2026-09-19 - LLaVA con prompt per lingua

Completata la valutazione di `llava-llama3:latest` su sei fixture
sintetiche, con Ollama 0.33.2 (digest
`44c161b1f46523301da9c0cc505afa4a4a0cc62f580581d98a430bb21acd46de`), engine
`ollama-vision` su localhost, timeout 120 s, `num_ctx=4096`,
`num_predict=256`, `think=false`, `temperature=0`. Riferimenti/output/match:
66/193/38; accuratezza 0.196891, copertura 0.575758, invenzione 0.803109.
Per lingua: `ita` 0.657143/0.657143/0.281250 (3 fixture: accuracy/coverage/
invention); `deu` 0.363636/0.400000/0.636364; `eng` 1/1/0; `rus` 0/0/1 (una
fixture ciascuno per `deu`, `eng`, `rus`). Prompt per fixture registrati via
SHA-256: clean-text `1f1134efd78479978bbeba3f98a44e04c858d4266c0e14fd841ef4aa9cf16181`,
risposta `1d3ecf83612720e6ef0308c97158bab23a3d4c9983e3098d85e2661f66bf711c`,
23859.808 ms; degraded-text stesso prompt, risposta
`88e05129b8d7c74f0d31f7cf6d04911159d45c32eb400ce6f1ed9246869b5dab`,
12609.975 ms; mixed-table-layout stesso prompt, risposta
`602efe9e1584ecf044965e850e1ded8d26ec8c4b996ec8c51b733e361df438a8`,
11742.573 ms; german-text prompt
`edf845ecb8bde0fb2d047fed411bd95e8853660e118b49a55927adb238f24f83`, risposta
`84e697e4f17ee1c50bbecd736b653ab90382c3387d3edcf22cbd55eece69015b`,
12495.317 ms; english-text prompt
`3aa64c709d67eeef5348b745cb0322312e571a72c7cdba1e0f6189663750524d`, risposta
`bda71f65e5161ca833b61769cb5b64a1f1a86b0d52a2bd1da65a8c698468154e`,
10771.983 ms; russian-text prompt
`f4b0b472bd127b6dca36e552f6fe5461b713c04cb1a1fa1bd4159412165ee27b`, risposta
`ce03d538e7014940483b7ea830f6e08fb047c64ce5041f259150fb91e35eede4`,
55281.920 ms.

Il code review è PASS; per istruzione non sono stati aggiunti o eseguiti test.
Paddle/PaddleOCR non è installato; LLaMA 3.2 Vision è installato ma
incompatibile con Ollama in uso e non è stato eseguito; Qwen3-VL non è
disponibile. Valutazione solo sintetica: nessuna scansione reale, claim o
selezione/promozione di engine. Prossimo candidato: integrazione PP-OCRv5 e
modelli vision disponibili nel benchmark.

## Chiusura 2026-09-19 - confronto Tesseract 5.5.3

Completato il confronto offline del corpus di sei fixture sintetiche con
Tesseract 5.5.3.20260724, OEM 1 e PSM 6. Accuratezza testuale: `ita` 0.714286
(3 fixture; baseline Tesseract 5.5.0: 0.685714), `deu` 1.0, `eng` 1.0 e
`rus` 1.0 (una fixture pulita ciascuna); totale 0.848485 su 66 token di
riferimento. I language pack `deu` e `rus` provengono dal repository ufficiale
`tessdata_fast` (`main`), con SHA-256 rispettivamente
`19D219BBB6672C869D20A9636C6816A81EB9A71796CB93EBE0CB1530E2CDB22D` e
`E16E5E036CCE1D9EC2B00063CF8B54472625B9E14D893A169E2B0DEDEB4DF225`; i pack
sono stati staged in Temp e la prova ha usato `TESSDATA_PREFIX`. Installer del
rilascio ufficiale:
https://github.com/tesseract-ocr/tesseract/releases/download/5.5.3/tesseract-ocr-w64-setup-5.5.3.20260724.exe,
SHA-256 `BEE9E3434BD94FD65387D9BE28CD467A41F61B1275383B55B0F59A1331270AE4`
(corrispondente al manifest ScoopInstaller/Main). Il certificato del
firmatario risultava scaduto/non verificabile: questo caveat di provenance
resta esplicito.

Valutazione limitata a fixture sintetiche: nessuna scansione reale, claim
approvato o stack OCR selezionato/promosso. Il punto 2 della sequenza roadmap
è chiuso; prossimo candidato: punto 3, integrare PP-OCRv5 e i modelli vision
disponibili nel benchmark offline.

## Nota di sessione 2026-09-19 - fixture OCR multilingue

Il benchmark offline ora dichiara lingua e metriche separate per italiano
(`ita`), tedesco (`deu`), inglese (`eng`) e russo (`rus`), con una fixture
cirillica sintetica. Il report conserva lingua, hash della fixture e, quando
Tesseract usa la selezione automatica, la lingua effettiva per ogni comando.
Sul baseline locale Tesseract 5.5.0.20241111, OEM 1 e PSM 6: `deu`, `eng` e
`rus` sono 1.00 sui rispettivi casi puliti; i tre casi italiani restano 0.686
aggregati, incluso testo degradato e tabella. Sono risultati di sole fixture
sintetiche, non una selezione di engine né una stima per le scansioni reali.

Il confronto Tesseract 5.5.3 è stato completato nell'incremento successivo;
il prossimo candidato è integrare PP-OCRv5 e i modelli vision disponibili sul
medesimo corpus multilingue.

## Nota di sessione 2026-09-19 - sweep OCR LLM locale

Calibrato LLaVA (`llava-llama3:latest`, Ollama 0.33.2) sui tre fixture
sintetici: baseline `temperature=0`, `num_ctx=4096`, `num_predict=256`, prompt
italiano = 0.686 accuratezza; la ripetizione ha restituito gli stessi hash.
`num_ctx=8192` non ha cambiato output. Il prompt italiano con marker
`[illeggibile]` ha raggiunto 0.714, ma il fixture misto resta a 0.50; il prompt
inglese scende a 0.622. `temperature=0.2` non migliora l'aggregato e non e'
ripetibile a parita' di parametri. Tesseract 5.5.0, ita/OEM 1/PSM 6 ottiene
0.686 (clean 1.00, degradato 0.75, misto 0.357). Llama 3.2 Vision e' installato
ma incompatibile con Ollama 0.33.2; Qwen3-VL non e' installato. Risultati solo
sintetici: nessun modello vision e' promosso per scansioni reali. Tesseract e il
quality gate restano il percorso primario; il VLM e' una seconda lettura da
tenere separata. Prossimo passo: confronto su pagine con trascrizione umana
verificata, poi valutazione di crop/tiling.

## Nota di sessione 2026-09-19 - marker per testo OCR non disponibile

L'export Markdown per pagina conserva ora le righe OCR senza testo alfanumerico
con il marker letterale `OCR text unavailable`, mantenendo ID riga/regione e
bounding box senza esporre punteggiatura o valori nulli come trascrizioni. Il
report aggiunge `unavailable_text_lines` e mantiene `skipped_empty_lines` a 0
per compatibilità. Test OCR Markdown: 9/9; quality review indipendente PASS;
planner JSON valido e `git diff --check` pulito. Nessun runtime OCR, soglia o
contenuto storico è stato modificato.

## Nota di sessione 2026-09-18 - valutazione Qwen e confronto appaiato

Aggiornamento: il tag `qwen3-vl:4b` era già installato; nessun download è
stato eseguito. Con Ollama 0.34.2, digest
`1343d82ebee38e26a4dd6b0180b915eb91550184e67c505dea97509571c8f683`, lo
stesso prompt (SHA-256
`04f17ecf2f4bad0f35e24eb34cd74593967434c4e86a7114c33ded07fad85dab`),
`num_ctx=8192`, `num_predict=128` e `think=false`, Qwen 4B ha restituito output
vuoti su tutte e tre le fixture sintetiche: 0/35 token, metriche aggregate
0.0, latenze 67,671 secondi, 56,684 secondi e 56,133 secondi. Sugli stessi TIFF diretti canonici
`T314-1275-00026.tif` e `T314-1275-00028.tif` ha restituito 0 caratteri in
43,995 secondi e 43,693 secondi. I TIFF originali misurano 3632×6192 pixel e
22.489.956 byte; applicando a entrambi la procedura dichiarata di conversione
RGB e ridimensionamento in memoria al massimo lato 1600, i payload PNG 939×1600
sono rispettivamente 908.614 byte (SHA-256
`4b0c3ac7eff4ea9d6a56954cf5c470c1aeda983fa0517a5a12cbf0bf0b39fde5`) e
849.905 byte (SHA-256
`8ebb1177ea906ed7b8f6993ded0c575b4971090910480402e6535fba0cf053df`).
La conversione Pillow ha decodificato/caricato le immagini, convertito in RGB,
ridimensionato con dimensione arrotondata e codificato PNG in `BytesIO`; nessuna
scrittura è stata eseguita. Il confronto con Qwen 8B riguarda gli stessi TIFF
originali; non è stata verificata l'equivalenza pixel-level dei payload inviati
ai due modelli, quindi non si afferma un confronto sugli stessi payload. Le
differenze di codifica possono spiegare hash diversi, ma non provano da sole
l'equivalenza delle immagini. L'esito qualitativo osservato è uguale a Qwen 8B;
senza ground truth umana validata non si dichiara accuratezza sui TIFF.

Completato `ocr-qwen-offline-benchmark-runner-v1`: l'adapter usa le fixture sintetiche del manifest, invia immagini in memoria a Ollama locale e conserva provenance. Con `qwen3-vl:8b` (digest `901cae73216286ea8c5aba8b46d307ff7188f737285ec500c795a12f05225d28`), Ollama 0.34.2, prompt SHA-256 `04f17ecf2f4bad0f35e24eb34cd74593967434c4e86a7114c33ded07fad85dab`, `num_ctx=8192`, `num_predict=128`, `think=false`, tutti e tre gli output sintetici sono vuoti: 0/35 token di riferimento, con latenze 89,7 s, 81,8 s e 107,9 s. Test mirati 13/13 e quality review indipendente PASS.

Subito dopo e' stata eseguita la prova richiesta con entrambi gli engine sui due TIFF presenti nella directory canonica `P:\Comune\Me.Mo.Ri.a\documenti_da_processare\foto\T314 R1275\test`. Il percorso letterale fornito (`documenti\_da\_processare`) non esisteva; sono stati usati soltanto i due TIFF diretti della directory canonica. Gli originali misurano 3632x6192 pixel e 22.489.956 byte ciascuno; per Qwen sono stati convertiti in memoria in PNG RGB ridimensionati a 939x1600, senza scrivere file. SHA-256 originali: `00026`: `9a150b91cb1793d5c4b014546d73d90c642b4c5d0714f5a3ced1c6dea0ac03af`, `00028`: `661d6b0728033fa0526dcb83b9f4451b237a5fe52d986fc9d7a4f62d1779cab8`. SHA-256 PNG inviati a Qwen: `00026`: `ebeb3aef856fc89604f1f9d3a5afe4c652cb0963fda660c653122ea2bcfcc059`, `00028`: `f9555e62c4d0ac848904764db02a4f310689c18faf98ad3cb7314abc23e99c36`.

Tesseract 5.5.0.20241111 con `ita`, OEM 1 e PSM 6 ha prodotto rispettivamente 1250 caratteri in 3916 ms e 994 caratteri in 2208 ms. Con la lingua `deu` disponibile, sugli stessi file ha prodotto 1054 caratteri in 1417 ms (`00026`) e 922 caratteri in 1517 ms (`00028`). Il campione `00028` appare piu' coerente con il testo tedesco, ma resta rumoroso. Qwen ha restituito output vuoti, rispettivamente in 179230 ms e 66396 ms. Non era disponibile una trascrizione validata da una persona: non si riportano metriche di accuratezza. Il testo prodotto da Tesseract resta rumoroso e non sostiene affermazioni sui fatti. Nessun file sorgente o di output e' stato scritto. Prima di concludere sull'accuratezza, valutare una diversa strategia di input immagini per Qwen o un diverso modello/runtime.

## Nota di sessione 2026-09-18 - runner benchmark Tesseract offline

Completato `ocr-tesseract-offline-benchmark-runner-v1`: l'adapter esegue OCR
sui soli PNG sintetici, valuta il testo e riporta versione, lingua, OEM, PSM e
comandi, senza registrare `ProcessedDocumentText` o scrivere file operativi.
Con Tesseract v5.5.0.20241111, lingua `ita`, OEM 1 e PSM 6, l'accuratezza
testuale è stata 1.00 sul caso pulito, 0.75 sul degradato e 0.36 sul tabellare
(0.69 aggregata). Suite simulata 9/9 e quality review indipendente PASS. Sono
risultati su sole fixture sintetiche; le metriche non misurano layout/struttura
e non calibrano le soglie su scansioni reali. Nessun modello Qwen è stato usato.

## Nota di sessione 2026-09-18 - input raster per benchmark OCR

Completato `ocr-visual-fixtures-provenance-v1`: aggiunti tre PNG sintetici
1200×1600 con testo pulito, degradato e tabella con glifi nelle celle. Il
manifest registra file, dimensioni e trasformazioni; il report conserva SHA-256
delle immagini. La validazione indipendente dei PNG controlla chunk, CRC,
decompressione, dimensioni e filtri; containment fail-closed per traversal e
symlink. Test mirati 6/6 e review indipendente PASS. Nessun OCR/modello invocato;
le metriche restano text-only e non valutano la fedeltà strutturale.

## Nota di sessione 2026-09-18 - fondazione benchmark OCR offline

Completato `ocr-offline-benchmark-foundation-v1`: aggiunti tre casi sintetici
con trascrizione attesa e valutatore deterministico per accuratezza testuale,
copertura, completezza, omissioni e aggiunte, con hash SHA-256 e provenance.
Test mirati 5/5 e quality review indipendente PASS. Manifest e output mancanti
o sconosciuti e ground truth esterni alla directory vengono rifiutati. Il caso
tabella/layout misura soltanto il testo, non fedeltà strutturale o ordine di
lettura. Nessun OCR o modello è stato invocato; le soglie quality gate non sono
state calibrate con fixture sintetiche.

Data: 2026-09-02

## Nota di sessione 2026-09-15 - verified facts preview via CLI

Implementato `memoria review verified-facts --preview`: usa la sessione attiva
oppure la run review raccomandata, legge lo evidence store in sola lettura e
genera `verified_facts.preview.json` e Markdown nella run. Supporta filtri
multi-profilo e output espliciti; non modifica profili canonici, verified facts
definitivi o evidence store. Suite CLI: 20 test passati.

## Nota di sessione 2026-09-15 - prossimo incremento verified facts CLI

Selezionato `review-verified-facts-cli-preview-v1`: portare nella CLI Python
la generazione di `verified_facts.preview.json` a partire da queue e decisioni
compilate. Il comando sarà preview-only, manterrà provenance e revisione umana
obbligatoria e non modificherà profili canonici o evidence store.

## Nota di sessione 2026-09-15 - consolidamento documentale

Consolidate nei playbook e nel decision log le regole riutilizzabili emerse
nella sessione: CLI Python come superficie operativa, percorso esplicito con o
senza run preesistente, e review multi-profilo basata su filtri, ID e
provenance. Nessun codice runtime o dato reale modificato.

## Nota di sessione 2026-09-15 - summary decisioni via CLI

Selezionato `review-decision-summary-cli-v1`: dopo `memoria review decide
--preview`, aggiornare tramite CLI anche `review_decisions_summary.json`,
allineando conteggi e decisioni al payload compilato. Il micro-incremento resta
preview-only e non modifica profili canonici, verified facts o evidence store.

Chiusura: `memoria review decide --preview` ricostruisce ora il summary dalla
queue e da `review_decisions.compilato.json`, mantenendo conteggi, stato,
provenance e validazione coerenti. Coperti conferma, `uncertain`, azione non
ammessa e assenza di scritture canoniche; 25 test mirati/combinati passano.

## Nota di sessione 2026-09-15 - direzione CLI unica

Decisione generale: la destinazione post-MVP è usare solo la CLI Python
installabile `memoria` per discovery, raccolta fonti, processazione, review,
consolidamento e artefatti preview. I wrapper PowerShell restano un ponte
transitorio compatibile; la loro sostituzione avverrà per micro-incrementi
verificabili, senza editing diretto dei JSON operativi.

## Nota di sessione 2026-09-15 - avvio sessione review via CLI

Selezionato `review-start-cli-preview-v1`: introdurre `memoria review start
--preview` per creare la sessione review attiva sulla run raccomandata,
preparando worklist e percorsi coerenti con il workflow esistente. Il comando
scriverà solo artefatti preview della sessione; decisioni, profili canonici,
verified facts ed evidence store restano fuori scope.

Chiusura: implementato `memoria review start --preview` con selezione della run
raccomandata, worklist coerente e comportamento idempotente su sessione già
attiva. I 24 test mirati, help CLI, compilazione Python, JSON planner e
`git diff --check` passano. Nessun profilo, decisione o evidence store è stato
modificato.

## Nota di sessione 2026-09-15 - prossimo incremento CLI operativo

Selezionato `review-decision-cli-preview-v1`: introdurre `memoria review
decide --preview` per registrare una decisione sulla sessione review attiva,
usando numero o ID della worklist e validando le azioni ammesse. Il comando
aggiornerà solo gli artefatti preview previsti dal workflow; profili canonici,
verified facts ed evidence store restano fuori scope. Questo incremento applica
la regola metodologica di evitare l'editing diretto dei JSON operativi.

Chiusura: implementato `memoria review decide --preview` con aggiornamento via
CLI degli artefatti preview di decisione e della sessione attiva. Validazione
item/azione, rifiuto delle azioni non ammesse e assenza di sessione sono coperti
da test; 21 test mirati, compilazione Python, JSON planner e `git diff --check`
passano. Nessun profilo canonico o evidence store è stato modificato.

## Nota di sessione 2026-09-15 - regola operativa CLI

Decisione metodologica: evitare l'editing diretto dei JSON operativi. Le
prossime modifiche dovranno usare la CLI `memoria` o un workflow CLI approvato;
se il comando non esiste, va introdotto prima in un micro-incremento delimitato.
Fixture, test, import/migrazioni controllati ed eccezioni motivate restano i
soli casi ammessi per editing diretto, con validazione e audit.

## Nota di sessione 2026-09-15 - selezione post-MVP

Selezionato il micro-incremento `review-targets-cli-json-output-v1`: aggiungere
un formato JSON esplicito a `memoria review targets`, mantenendo il testo come
default, i filtri multi-profilo, l'ordine deterministico, la provenance e il
confine preview-only/read-only. Il formato strutturato serve a rendere la
coda consumabile da integrazioni e report futuri senza introdurre scritture.
La verifica prevista copre JSON senza filtro, filtro su uno o piu' profili,
nessun match e invariance dell'output testuale.

Implementazione avviata: `memoria review targets --format json` espone il
payload filtrato senza banner testuale; `text` resta il default. Il caso senza
run produce un payload JSON vuoto preview-only, senza scritture.

Chiusura: incremento completato. I 19 test mirati, la compilazione Python, la
validazione JSON del planner e `git diff --check` passano. Nessun file operativo,
profilo canonico, decisione o store è stato modificato.

## Nota di sessione 2026-09-12 - review-targets-cli-profile-filter

Chiuso il filtro CLI `--profile-id` ripetibile per `memoria review targets`.
La vista può ora essere concentrata su uno o più profili senza alterare il
builder, il bilanciamento predefinito o la provenance. Il caso senza match è
gestito come lista vuota, sempre read-only/preview-only. I 16 test della suite
CLI e target passano; pCloud resta in hold.

## Nota di sessione 2026-09-12 - review-targets-cli-read-only-bridge

Chiuso il bridge CLI Python `memoria review targets`: legge la sessione attiva
o la run review consigliata e mostra i target storici con limite e provenance
essenziale. Il comando gestisce anche l'assenza di run senza scrivere artefatti,
creare decisioni o modificare profili/store. Suite CLI e test mirati passano;
pCloud resta in hold.

## Nota di sessione 2026-09-12 - review-targets-multi-profile-balance

Chiuso il secondo micro-incremento del prodotto finale: i batch queue-mode
bilanciano in modo deterministico i target pending tra i profili preferiti e
quelli scoperti nella coda. Gli item gia' decisi restano esclusi; provenance,
limite e output preview-only sono invariati. Test mirati e suite review
correlate passano; pCloud resta in hold.

## Nota di sessione 2026-09-12 - review-targets-idempotent-batches

Chiuso il primo micro-incremento del prodotto finale: la selezione dei target
storici in batch esclude gli item gia' decisi quando la review queue viene
riesportata con stato aggiornato. Il confine resta preview-only, con provenance
invariata e nessuna modifica allo evidence store o ai profili canonici.
Test mirati e suite review correlate passano; il prossimo incremento va
selezionato per estendere il workflow su piu' profili.

## Nota di sessione 2026-09-12 - mvp-narrative-dry-run

La prova asciutta della presentazione finanziatori in sei schermate e' stata
verificata come completata: tutti i blocchi narrativi passano, i guardrail
preview-only restano espliciti e non sono state eseguite scritture o
pubblicazioni. Il gate MVP tecnico e' chiuso; resta una revisione umana del
racconto prima di qualsiasi presentazione esterna. Il prossimo incremento va
selezionato dalla roadmap del prodotto finale.

## Nota di sessione 2026-09-12 - t26-pcloud-read-only-mock-contract

La procedura di sessione ha verificato che il driver pCloud read-only, il
resolver provider-aware e i test mock HTTP sono gia' presenti nel checkout.
T26 e' quindi riconciliata come chiusa per il perimetro offline/mock; l'accesso
live resta in hold e richiede autorizzazione esplicita e credenziali locali.
Nessuna chiamata cloud, scrittura remota o modifica runtime e' stata eseguita.

## Nota di sessione 2026-09-11 - memoria-cli-command-groups

Incremento chiuso nel confine approvato: estratto il solo wiring argparse
`sources` in un leaf dedicato, con handler, patch point, output, formatter,
wrapper PowerShell e comportamento read-only invariati. Il test parser copre i
quattro namespace `sources` e i default compatibili; 43 test diagnostici, 6
test CLI, compilazione Python, JSON e `git diff --check` sono passati. Nessun
dato esterno e' stato coinvolto.

## Nota di sessione 2026-09-10 - priorità roadmap aggiornata

Su richiesta dell'utente, la roadmap assegna priorità a `T34b - Chiusura
operativa della migrazione profili legacy` prima del post-MVP, di Q2 e della
traiettoria cloud. T34 resta chiusa per la fase preview, ma i conteggi dei
candidati, i residui pending, il dry-run, il backup, il rollback e l'eventuale
applicazione canonica autorizzata devono essere riconciliati in un gate
separato. Non sono stati modificati profili canonici né dati esterni.

## Incremento corrente

T34b - Chiusura operativa della migrazione profili legacy.

Obiettivo: riconciliare la coda T34, completare la revisione umana dei casi
pending, verificare dry-run, backup, rollback e audit, quindi applicare soltanto
le operazioni esplicitamente autorizzate.

Gate 3 T34b del 2026-09-10: l'utente ha deciso `1 pending, 2 reject, 3
pending, 4 pending, 5 pending, 6 reject, 7 reject`. La decisione e' stata
registrata nel set esterno `review_decisions_block5e.json` con 4
`needs_review` e 3 `rejected`; `preview_only=true` e
`canonical_profiles_modified=false`. Nessun nuovo profilo e' stato creato e
nessuna patch canonica e' stata applicata.

Gate 4 T34b del 2026-09-11: l'utente ha accettato tutti i 4 casi residui. Le
decisioni sono registrate nel set esterno `review_decisions_block5f.json` con
4 `accepted`; `preview_only=true` e `canonical_profiles_modified=false`.
Nessun profilo canonico e' stato creato.

La revisione dei `CandidateNewProfile` e' completa e T34b e' stata chiusa
operativamente con il Gate 9 dell'11 settembre 2026. Dry-run, backup, audit e
rollback condizionato sono verificati; l'applicazione canonica autorizzata ha
creato soltanto i tre profili previsti e collegato il caso gia' esistente.

Gate 5 T34b del 2026-09-11: il preflight read-only ha verificato che
`memoria-engine` applica `ProfilePatch` a profili JSON-LD esistenti, ma non
fornisce un percorso di materializzazione canonica per i `CandidateNewProfile`
accettati. Sono stati trovati profili esistenti per Bergonzoni Guido, Marciatori
Francesco e Saba Mario; non e' stato trovato un profilo canonico per Tacconi
Rosa. Nessuna scrittura e' stata eseguita.

Questo e' un blocker di contratto/migrazione: prima del dry-run applicativo
serve definire il contratto di creazione dei nuovi profili, la mappa
legacy/source-to-target, il manifest, il backup e il rollback. I quattro
`accepted` restano quindi preview-only.

Gate 6 T34b del 2026-09-11: implementato in `memoria-engine` il contratto
`CandidateNewProfileMaterializationPlan` come artefatto immutabile e
preview-only. Il piano richiede provenance completa, target canonico,
risoluzione `create_new`/`link_existing`/`blocked_collision`, hash, manifest,
rollback metadata e audit. I test coprono i quattro casi T34b: tre
`create_new` e Saba Mario `link_existing`, senza scrittura canonica.

Il prossimo incremento dovra' integrare il piano con gli artefatti reali e il
dry-run operativo. Restano fuori scope la CLI, l'applicazione canonica,
`apply_profile_patch.py`, l'indice e i profili esterni.

Gate 7 T34b del 2026-09-11: il preflight in-memory ha letto la coda reale e
`review_decisions_block5f.json` senza scrivere file. Ha prodotto 4 piani
deterministici: `Marciatori Adriano`, `Tacconi Rosa` e `Bergonzoni Lino` in
`create_new`, `Saba Mario` in `link_existing`. Esito aggregato:
`preview_only=true`, `canonical_profiles_modified=false`,
`canonical_write_count=0`.

I 13 test mirati, `py_compile` e `git diff --check` sono passati. Il prossimo
incremento puo' scrivere soltanto l'artefatto preview e produrre il dry-run
operativo; l'applicazione canonica resta esclusa.

Gate 8 T34b del 2026-09-11: scritti nella run esterna gli artefatti
`candidate_new_profile_materialization_t34b.preview.json` e
`candidate_new_profile_materialization_t34b.dry-run.json`. La verifica ha
confermato 4 piani, `preview_only=true`, `canonical_profiles_modified=false`,
`canonical_write_count=0` e risultato
`ready_for_explicit_canonical_authorization`. Le risoluzioni sono 3
`create_new` e 1 `link_existing`.

Il dry-run e' pronto, ma non autorizza la scrittura canonica: backup, rollback
effettivo e audit post-run restano da eseguire soltanto in un incremento
applicativo esplicito.

Gate 9 T34b del 2026-09-11: applicazione canonica autorizzata completata. Sono
stati creati `Marciatori Adriano`, `Tacconi Rosa` e `Bergonzoni Lino` come
profili minimali `accepted/unpublished`; `Saba Mario` e' stato collegato al
profilo esistente senza scrittura. L'indice e' passato da 57 a 60 profili.
Backup dell'indice, audit JSON/Markdown e rollback condizionato agli hash sono
stati generati. Nessun claim o `verified_fact` e' stato creato.

T34b e' chiusa operativamente. Il prossimo incremento puo' essere selezionato
dalla roadmap del prodotto completo; non sono richieste ulteriori modifiche
canoniche per questi quattro casi.

Stato: priorità selezionata il 2026-09-10; l'implementazione non è ancora
La revisione umana è registrata in `review_decisions_block5e.json` come
T34b chiusa operativamente il 2026-09-11; revisione, piano, dry-run, backup,
applicazione e audit post-run sono registrati negli artefatti esterni.

## Ripresa roadmap prodotto - 2026-09-11

Con T34b chiusa, la roadmap torna alla corsia Q2. I renderer già estratti e i
micro-refactor precedenti risultano chiusi; il candidato successivo è
`memoria-cli-command-groups`, da delimitare con review architetturale prima di
modificare la superficie CLI pubblica. pCloud, nuove fonti e ulteriori
migrazioni restano fuori scope.

Restano fuori scope: Q2, pCloud T26-T28, apertura post-MVP, nuove fonti,
promozione automatica di claim e modifiche canoniche non autorizzate.

Chiusura Q2 del 2026-09-11: `q2-cli-sources-offline-renderer-v1` ha estratto il
renderer diagnostico read-only di `sources offline` nel formatter condiviso.
La CLI delega il rendering senza modificare handler, parser, output, return
code o comportamento read-only; i due file di test CLI (42 test ciascuno), la
compilazione Python, il JSON del planner e `git diff --check` passano.

Gate 1 T34b del 2026-09-10: l'artefatto esterno
`intake-t34-manual-review-queue-20260831/manual_review_queue.t34.preview.json`
contiene 51 elementi preview-only (38 `CandidateNewProfile` e 13
`CandidateProfileUpdate`) e dichiara `canonical_profiles_modified=false`.
I decision set `block5a`-`block5d` e `t34_final` si sovrappongono e non possono
essere sommati senza deduplicazione; le note storiche riportano inoltre 61
update e 38 nuovi profili. Il gate ha quindi prodotto una riconciliazione
read-only, ma non autorizza ancora revisione ulteriore o applicazione canonica.

Gate 2 T34b del 2026-09-10: la deduplicazione per identificativo ha verificato
che i 51 ID della coda hanno corrispondenza nei decision set grezzi. Il file
`review_decisions_block5d.correction.json` dichiara però invalido il riepilogo
`block5d`; usando solo i set validi e il set finale successivo risultano 44
decisioni univoche: 24 `accepted`, 18 `rejected` e 2 `needs_review`. Restavano 7
`CandidateNewProfile` senza decisione valida, da sottoporre a revisione; il
successivo Gate 3 ha registrato le decisioni umane su quei 7 residui. Questo
è un inventario meccanico, non una risoluzione storica e non genera patch.

## Nota di sessione 2026-09-06 - selezione e chiusura

La procedura agent-session ha verificato che lo stato precedente era chiuso e
ha selezionato `mvp-pilot-claim-funnel-diagnostics-v1` dalla corsia Q2. La
diagnostica pura del claim funnel è stata estratta in
`mvp_pilot_claim_funnel.py`; `mvp_pilot_summary.py` conserva payload,
diagnostica e workflow invariati. I test offline coprono contesto di segmento,
claim chunk-only, skip con o senza profili candidati e stati vuoti. I 12 test
mirati, `py_compile`, JSON e `git diff --check` sono passati; nessun dato reale,
claim o profilo canonico è stato modificato. La prossima sessione deve
ricalcolare un solo candidato Q2.

## Nota di sessione 2026-09-03 - nuova selezione e chiusura

La procedura agent-session ha verificato che lo stato precedente era chiuso e
ha selezionato `mvp-pilot-signal-blockers-v1` dalla corsia Q2. Il calcolo puro
dei blocker diagnostici dei segnali è stato estratto in
`mvp_pilot_signal_blockers.py`; il summary conserva payload, diagnostica e
workflow invariati. Il test offline copre duplicati, match nominali deboli,
profili senza claim e il caso di segnale leggibile. I 10 test mirati,
`py_compile`, JSON e `git diff --check` sono passati; nessun dato reale, claim
o profilo canonico è stato modificato. La prossima sessione deve ricalcolare
un solo candidato Q2.

## Nota di sessione 2026-09-03 - nuova selezione e chiusura

La procedura agent-session ha verificato che lo stato precedente era chiuso e
ha selezionato `mvp-pilot-document-intake-blockers-v1` dalla corsia Q2. Il
calcolo puro dei blocker dell'intake documentale è stato estratto in
`mvp_pilot_document_intake.py`; il summary conserva payload, blocker,
diagnostica e workflow invariati. Il test offline copre OCR, PDF, revisione
manuale, errori OCR e documenti MVP assenti. I 9 test mirati, `py_compile`,
JSON e `git diff --check` sono passati; nessun dato reale, claim o profilo
canonico è stato modificato. La prossima sessione deve ricalcolare un solo
candidato Q2.

## Nota di sessione 2026-09-03 - nuova selezione e chiusura

La procedura agent-session ha verificato che lo stato precedente era chiuso e
ha selezionato `mvp-pilot-image-ocr-readiness-v1` dalla corsia Q2. La
classificazione pura degli asset `image_ocr_required` è stata estratta in
`mvp_pilot_image_ocr_readiness.py`; il summary conserva payload, blocker,
diagnostica e workflow invariati. Il test offline copre immagini bloccanti,
di supporto e con metadata mancanti. Test mirato, `py_compile`, JSON e
`git diff --check` sono passati; nessun dato reale, claim o profilo canonico è
stato modificato. La prossima sessione deve ricalcolare un solo candidato Q2.

## Nota di sessione 2026-09-03 - nuova selezione

La procedura agent-session ha verificato che lo stato precedente era chiuso e
che i candidati Q2 gia' classificati risultano coperti nel checkout. E' stato
selezionato `mvp-demo-readiness-helper-v1`: isolare il calcolo puro della
readiness da `mvp_demo_descriptor.py`, mantenendo invariati payload, status,
diagnostica e workflow. Implementazione e test offline condividono lo stesso
confine; il routing intenzionale e' `medium/mmr_implementer` con modello
`gpt-5.6-terra`. Chiusura sessione: il leaf
`mvp_demo_descriptor_readiness.py` e' stato estratto, con payload, status,
diagnostica, provenance e workflow invariati. Gli 8 test mirati, `py_compile`,
JSON e `git diff --check` sono passati; nessun dato reale, claim o profilo
canonico e' stato modificato. Il prompt e il task router vietano ora di
chiudere un task runtime eseguibile con solo planning o documentazione.

## Nota di sessione 2026-09-03 - selezione corrente

Il planner ha selezionato `local-processing-progress-reporter-v1` dalla
traccia Q2: il throttling e il parsing del progresso del runner locale saranno
isolati in un leaf dedicato, con test offline sullo stesso confine. L'obiettivo
e' behavior-preserving: manifest, sequenza degli step, callback e output
restano invariati. Il fallback diretto del parent e' registrato nel planner
per assenza di un subagent callable. Chiusura sessione 2026-09-03: estratto
`local_processing_progress.py` e mantenuti invariati callback, frequenze,
manifest e sequenza degli step. I 19 test mirati, `py_compile`, JSON e
`git diff --check` sono passati; nessun dato reale o profilo canonico e' stato
modificato. La prossima sessione deve ricalcolare un solo candidato Q2.

## Nota di sessione 2026-09-03

Il precedente incremento dei golden test diagnostici CLI è chiuso. È stato
selezionato e delegato il micro-incremento Q2
`q2-diagnostic-formatters-extraction-v1`: estrarre i formatter diagnostici in
un leaf di sola stampa, accorpando implementazione e test perché condividono
confine e quality gate. Il planner è stato chiuso dopo la restituzione
dell’implementazione e la verifica dei test; nessun dato reale, claim o
profilo canonico è coinvolto.

Correzione di processo: il prompt e il playbook del router ora stabiliscono che
la delega non è un risultato. Il parent deve attendere la restituzione,
verificare diff/status nel worktree condiviso, eseguire il quality gate e
aggiornare il planner prima di rispondere; un diff runtime vuoto lascia la
sessione aperta o bloccata.

Chiusura sessione 2026-09-03: il leaf diagnostico è stato estratto in
`memoria_cli_diagnostic_formatters.py`; `memoria_cli.py` conserva gli alias
pubblici compatibili. I 42 test diagnostici, `py_compile`, JSON e `git diff
--check` sono passati. Nessun dato reale o profilo canonico è stato modificato.

## Incremento storico - Q2 Golden test dei formatter diagnostici CLI

Q2 - Golden test dei formatter diagnostici CLI.

Obiettivo operativo corrente: aggiungere test offline con confronto esatto di
stdout, stderr e return code per il gruppo di formatter diagnostici già
delimitato dalla review architetturale, senza modificare runtime o output.

Stato corrente: completato il 2026-09-03 come prerequisito verificabile per la
futura estrazione di `memoria_cli_diagnostic_formatters.py`.

Perimetro: cinque casi mirati per status line, inventory text/Markdown e
profiles status text/Markdown, usando fixture temporanee già previste dalla
suite. Restano fuori estrazione del modulo, parser, handler, resolver, schema,
workflow, dati esterni, claim, profili canonici e pubblicazione.

Stop condition corrente: soddisfatta; confronti golden stabili aggiunti e test
mirati passanti, senza modificare contratti runtime o output di produzione.

Chiusura sessione 2026-09-03: aggiunti cinque confronti integrali di stdout,
stderr vuoto e return code in `test_memoria_diagnostic_cli.py`; il gate
combinato conta 48 test passanti. La review architetturale del 2026-09-02
resta il vincolo per la sessione successiva: il modulo futuro sarà un leaf di
sola stampa e gli helper condivisi non saranno duplicati.

## Incremento storico - Q2 Isolamento del renderer Markdown dei profili candidati

Obiettivo operativo corrente: estrarre il solo rendering Markdown da
`candidate_person_profiles.py` in un modulo dedicato, mantenendo invariati
payload, estrazione, CLI, schema, workflow e import pubblico esistente.

Stato storico: selezionato il 2026-09-02. T34 era allora considerata chiusa;
la priorità T34b è stata introdotta il 2026-09-10 prima della ripresa di Q2,
con fixture offline e test mirati.

Stop condition corrente: renderer unico isolato, output invariato e test
`tests.test_candidate_person_profiles_from_documents` passanti; nessun dato esterno o profilo
canonico modificato.

Chiusura sessione 2026-09-02: renderer estratto in
`candidate_person_profiles_markdown.py`; `candidate_person_profiles.py` conserva
l'import pubblico. I sei test mirati passano e non risultano modifiche a
payload, ledger, readiness, CLI, schema, workflow, dati esterni o profili
canonici. La prossima sessione deve ricalcolare un solo candidato Q2 dall'audit
Q1.

## Chiusura T34

T34 - Migrazione controllata dei profili legacy: chiusa il 2026-09-02. Le
evidenze operative della migrazione restano nel data root esterno; la roadmap
non mantiene ulteriori preflight o applicazioni canoniche pendenti.

## Incremento chiuso precedente

Q2b - Pulizia delle copie private legacy dei renderer funding package.

Obiettivo operativo della sessione precedente: rimuovere le copie private duplicate dei renderer
da `mvp_funding_package.py`, mantenendo `mvp_funding_package_markdown.py` come
unica implementazione autorevole e preservando output, import, CLI, schema e
workflow.

Stato corrente: selezionato il 2026-09-01. L'estrazione precedente e' verificata;
resta da rimuovere il codice privato legacy duplicato. La policy di fallback del
controller e' attiva per questo micro-slice `medium` delimitato.

Perimetro corrente: due responsabilita' pure di rendering, test mirati offline e nessun
dato esterno, profilo canonico, nuova fonte o pubblicazione.

Stop condition corrente: responsabilita' estratta, test mirati passanti e
contratti pubblici invariati — verificata.

Chiusura sessione 2026-09-02: rimosse da `mvp_funding_package.py` le due copie
private legacy dei renderer Markdown. Il modulo
`mvp_funding_package_markdown.py` resta l'implementazione autorevole; gli
import/alias pubblici, l'output e il workflow restano invariati. Test mirato,
validazione JSON e `git diff --check` completati.

## Nota storica - Q1 audit di modularita'

Obiettivo operativo: ricostruire l'artefatto audit Q1 mancante usando soltanto
evidenze versionate e metriche leggere del repository, così da rendere
verificabile la successiva selezione di un solo candidato Q2.

Stato: selezionato il 2026-09-01 dopo la verifica del blocco Q2.

Perimetro: sola discovery/documentazione; nessuna modifica runtime, nessun
refactor, nessun dato esterno e nessuna decisione storica.

Chiusura audit Q1 2026-09-01: ricostruito e verificato
`memoria-engine-modularity-audit.md` con metriche leggere, responsabilità,
rischi, quattro candidati e test minimi. È stato selezionato come prossimo Q2
`mvp-demo-reconciliation-renderer`, limitato al rendering Markdown della
riconciliazione in `mvp_demo_descriptor.py`; l'implementazione è rinviata alla
sessione successiva.

Esito sessione 2026-09-01: discovery Q2 non verificabile. Il riferimento
`memoria-engine-modularity-audit.md`, dichiarato presente nell'evidenza Q1,
non esiste nel checkout e non risulta nella storia Git; senza quell'artefatto
non e' possibile selezionare responsabilita', rischio e test minimi di un solo
candidato senza introdurre un'ipotesi non auditabile. Nessun codice runtime,
dato esterno, profilo canonico o decisione storica e' stato modificato. Il
prossimo passo e' ripristinare/verificare l'audit Q1 e ricalcolare la selezione.

## Incremento precedente - T34 - Revisione residui

T34 - Revisione residui: confronti di date del lotto 2.

Obiettivo: preparare il confronto documentale dei 16 `CandidateProfileUpdate`
pending relativi alle date del lotto T34-2, mantenendo provenance e decisioni
separate per profilo. Gli altri 46 update pending e i 38
`CandidateNewProfile` restano fuori scope. Nessuna ProfilePatch verra' applicata
e nessun profilo canonico verra' modificato.

Selezione sessione 2026-08-31: T34 resta la priorita' immediata secondo la
roadmap tecnica e il decision log. Il lotto 2 e' chiuso come intake; la coda
successiva e' la revisione dei 16 confronti di date, con esito accettato,
rifiutato o pending motivato soltanto dopo verifica della provenance.

Chiusura revisione date T34-2 2026-08-31: verificati i 16 casi presenti negli
artefatti, con 15 decisioni `accepted` per compatibilita' documentale e 1 caso
`pending` motivato per il conflitto Bonfanti sulla data di morte. Generate 15
operazioni di `ProfilePatch` preview in 9 run isolate; nessuna patch canonica,
fusione o modifica ai profili reali e' stata eseguita. Restano 45
`CandidateProfileUpdate` pending e 38 `CandidateNewProfile`.

Worklist manuale T34 2026-08-31: generata nel data root esterno la coda
`intake-t34-manual-review-queue-20260831`, con 84 elementi (46
`CandidateProfileUpdate` e 38 `CandidateNewProfile`). La worklist contiene
provenance, documento, claim, valore candidato, valore legacy e campi vuoti per
decisione e nota; non registra decisioni e non modifica profili canonici. Il
prossimo lavoro e' compilarla manualmente per blocchi, lasciando pending i
conflitti non risolti.

Blocco 1 revisione T34 2026-08-31: accettate esplicitamente 10 date compatibili
su 8 profili, con 10 operazioni `ProfilePatch` preview generate. Nessuna patch
canonica e' stata applicata. Il prossimo blocco riguarda le date di morte con
contesto incompleto o conflittuale, da sottoporre singolarmente all'utente.

Blocco 2 revisione T34 2026-08-31: registrate 7 decisioni esplicite sulle date
di morte; 5 hanno prodotto operazioni `ProfilePatch` preview e 2 hanno
mantenuto il valore legacy senza operazioni (Mereu e Poletti). Nessuna patch
canonica e' stata applicata. Il prossimo blocco riguarda le date di nascita
compatibili residue.

Blocco 3 revisione T34 2026-08-31: accettate esplicitamente 3 date di nascita
compatibili (Ottonelli, Poletti e Poli), con 3 operazioni `ProfilePatch`
preview. Nessuna patch canonica e' stata applicata. Il prossimo blocco riguarda
formazioni/ruoli e alias residui.

Blocco 4A revisione T34 2026-08-31: registrate 8 decisioni su
formazioni/ruoli. Accettate 2 aggiunte di ruolo (Marciatori e Minozzi),
mantenute 5 formazioni senza modifica e lasciato pending Guerra; Terzi e'
stato mantenuto sulla 36a Brigata. Generate 2 operazioni `ProfilePatch`
preview; nessuna patch canonica applicata.

Blocco 4B revisione T34 2026-08-31: accettati esplicitamente 6 alias
documentati, con 6 operazioni `ProfilePatch` preview additive su
`/identity/aliases/-`. I nomi canonici restano invariati e nessuna patch
canonica e' stata applicata. Il prossimo blocco riguarda i 38
`CandidateNewProfile` e i conflitti residui.

Blocco 5A revisione T34 2026-08-31: dei primi 10 `CandidateNewProfile`,
7 sono stati scartati come frammenti/luoghi spurii e 3 sono stati mantenuti
`needs_review` come possibili persone. Nessun nuovo profilo e' stato creato;
il prossimo blocco e' la revisione dei successivi 10 candidati.

Blocco 5C revisione T34 2026-08-31: dei successivi 10 `CandidateNewProfile`,
2 sono stati accettati in modalita preview (`Venzi Ernesto` e `Bagni Desildo`)
e 8 sono stati rifiutati come duplicati, luoghi, alias o frammenti. Nessuna
creazione canonica; il prossimo blocco riguarda gli ultimi 8 candidati.

Blocco 5B revisione T34 2026-08-31: dei successivi 10 `CandidateNewProfile`,
9 sono stati accettati in modalita preview e 1 (`Livio Brisighella`) e' stato
rifiutato. Generato il preview di 9 nuovi profili, senza creazione canonica;
il prossimo blocco e' la revisione dei successivi 10 candidati.

Blocco 5D revisione T34 2026-08-31: sugli ultimi 8 `CandidateNewProfile`,
3 sono stati accettati in modalita preview (`Saba Mario`, `Tacconi Rosa` e
`Bergonzoni Lino`), 4 sono stati rifiutati e 1 (`Rosina Forli`) e' stato
mantenuto `needs_review`. Il registro iniziale errato e' stato invalidato e
corretto; nessuna creazione canonica e' stata eseguita.

Checklist finale T34 2026-08-31: verificata la copertura della worklist tramite
ID stabili, registrati i conteggi finali (`accepted`, `rejected`,
`needs_review`), conservata la provenance delle decisioni accettate e validati
JSON e diff. La correzione del mapping errato del primo Blocco 5D e' stata
registrata senza cancellare l'artefatto originale. La chiusura resta
preview-only: nessuna patch canonica, creazione profilo o pubblicazione.

Avvio T34 Bassi del 2026-08-30: eseguita una ricerca dettagliata isolata per
`person:purocielo:bassi-giancarlo`. Il connettore ha restituito un hit nominale
singolo con contenuto biografico, ma l'acquisizione ha prodotto `0 SourceDocument`
e nessun file/sidecar. Il risultato resta quindi candidato di ricerca e non
alimenta ancora `CandidateProfileUpdate`; il profilo canonico Bassi e' invariato.

Chiusura batch T34 lotto 2 del 2026-08-30: completate 20 invocazioni isolate
orchestrate in un unico batch, con 16 esiti `ok` e 4 `no_results`. Gli esiti
`ok` hanno prodotto 0 `SourceDocument` acquisiti; i 4 `no_results` sono Panov
Sergio, Sadavich Carlo, Il Toscano e Bonfanti Adolfo. Sono stati mantenuti
output e provenance separati per profilo. Nessun CandidateProfileUpdate,
ProfilePatch o profilo canonico e' stato modificato.

Esito verifica del 2026-08-30: le 20 run finali sono presenti nel data root
esterno. I 16 esiti `ok` non contengono `SourceDocument`: 9 sono corrispondenze
nominali singole candidate (Bagni, Bassi, Bergonzoni, Bianchi, Bordini, Boschi,
Comi, Costa e Gherardi), mentre 7 restano ambigui (Brini duplicato; Gianni,
Giorgio, Michele, Nicola e Stefano con più hit; Willi con risultato William).
I 4 `no_results` sono Panov Sergio, Sadavich Carlo, Il Toscano e Bonfanti Adolfo.
Tutti gli esiti restano candidati di ricerca o residui legacy: nessun claim,
CandidateProfileUpdate, ProfilePatch o profilo canonico è stato modificato.

## Stato

**Chiuso il 2026-08-29: la golden run canonica a tre casi e' promossa come demo
revisionabile/non pubblicabile; la revisione umana del racconto ha prodotto
verdetto `approved_for_layout` e l'entrypoint e' stato allineato ai testi
approvati dei blocchi 3 e 5. Il prossimo gate e' il layout interno non
pubblicabile, senza bando, importo o pubblicazione. Il brief e il wireframe
interni sono stati prodotti e verificati; T33 e' quindi chiuso senza
pubblicazione, dati copiati o modifiche canoniche.**

Il prossimo micro-incremento selezionato dopo la chiusura di T33 e del
precedente Q2 e' un refactor behavior-preserving limitato a una sola
responsabilita'. L'implementazione resta da delegare; non cambia output, CLI,
schema, workflow o dati esterni.

Esito review del 2026-07-18: il pacchetto precedente e' risultato troppo
tecnico e il perimetro Andreoli/Balboni troppo ridotto per rappresentare la
potenza del motore. La golden run resta valida come prova tecnica interna. La
presentazione viene ricostruita come oggetto separato, usando la coorte pilota
di 5 profili e il patrimonio disponibile di 57 profili senza presentarli come
schede complete. Entrypoint T33b:
`memoria-bootstrap/docs/funding-demo-t33-presentation-entrypoint.md`.

Riallineamento T33 del 2026-07-18: la proposta di run comparativa e' fermata.
Andreoli, Balboni e Bendini devono confluire in una sola candidata alla nuova
golden run canonica. La run attuale resta l'unica attiva durante review e
validazione; la presentazione non puo' usare la candidata prima della promozione.
Comandi, backup, stop condition e gate sono documentati in
`memoria-bootstrap/docs/funding-demo-t33-three-case-runbook.md`. Nessuna run e'
stata eseguita e nessun file del data root esterno e' stato modificato in questo
sotto-incremento documentale.

Validazione del riallineamento: il dry-run read-only di `memoria mvp demo-build`
sulla run attuale con il nuovo perimetro conferma 1 profilo principale, 2
complementari, 5/5 documenti, 3 famiglie fonte, readiness
`ready_for_internal_demo`, zero errori e zero warning. Il tool T31 accetta ora
descriptor e backup espliciti, cosi' puo' completare la candidata senza toccare
il descriptor attivo; 15 test mirati risultano passanti. Il preflight reale
conferma sorgenti, indice profili, descriptor e summary presenti, candidata
assente e action/plan T31 disponibili.

Correzione operativa del 2026-07-18: il primo tentativo della fase 1 si e'
fermato prima di review queue ed evidence import perche' la run canonica T32 non
conserva il file separato `document_analysis/research_feedback_actions.json`
richiesto dal wrapper `ReportsOnly`. Il runbook usa ora come sorgente la pipeline
pilota originaria `mvp-expand-pilot-preview-profiles-v1-pipeline`, che contiene
il file, gli stessi tre profili, l'action e il piano T31. La directory candidata
parziale non contiene file operativi e puo' essere rigenerata con lo stesso
`RunId`; descriptor attivo ed evidence store restano invariati.

Seconda correzione operativa del 2026-07-18: il passaggio di `$Profiles` come
array attraverso il processo esterno `pwsh.exe` espandeva i profili successivi
come argomenti posizionali; `person:...` veniva quindi interpretato come
`InputRootDir`. Le invocazioni esterne del runbook usano ora
`-ProfileId ($Profiles -join ",")`; il wrapper ricostruisce l'array tramite la
normalizzazione CSV gia' esistente. Anche questo tentativo si e' fermato prima
di creare file candidati, review queue o evidence import.

Fase 1 completata il 2026-07-18: la run
`funding-demo-golden-3cases-v1-pipeline` e' terminata con stato `completed` in
modalita' `ReportsOnly`, `SkipOnline` e `SkipEvidenceImport`. La verifica
read-only conferma 3 profili `ready_for_review`, 83 item di review, package
`ready_for_demo` ma `unreviewed`, evidence import `skipped` e descriptor attivo
ancora puntato a `prova-preview-profili-5-reviewed-01-pipeline`. Il prossimo
passo e' produrre cards e copia compilabile, quindi fermarsi al Gate 1 per
approvazione umana.

Avanzamento Gate 1 del 2026-07-19: prodotte le viste per la review storica
della candidata a tre casi:
`P:\Comune\Me.Mo.Ri.a\risultati\runs\funding-demo-golden-3cases-v1-pipeline\historian_review\review_requests.three_cases.cards.md`
e
`P:\Comune\Me.Mo.Ri.a\risultati\runs\funding-demo-golden-3cases-v1-pipeline\historian_review\review_focus_decisions_table.compilato.md`.
Il builder segnala 15 item focus e i file risultano presenti e leggibili. La
candidata resta al Gate 1: non sono state eseguite conversione, validazione,
fase 2, evidence import, modifica del descriptor attivo o promozione canonica.
Il prossimo passo e' approvazione committente, compilazione storica dei soli
campi ammessi e successiva conversione/validazione secondo runbook.

Riconferma Gate 1 del 2026-07-19: verifica read-only dei materiali conferma
cards e copia compilabile presenti, stato `pending_historian_review` e assenza
degli artefatti di conversione `review_decisions.compilato.json` e
`review_focus_conversion_summary.*`. Il lavoro resta bloccato su approvazione
committente e restituzione della tabella compilata dagli storici.

Tentativo di avvio conversione del 2026-07-19: dopo approvazione committente
dichiarata, il preflight read-only sulla tabella compilabile ha confermato che
`review_focus_decisions_table.compilato.md` contiene ancora tutte le righe con
`selected_action`, `reviewer`, `reviewed_at` e `note` vuoti. La conversione non
e' stata eseguita. Il Gate 1 resta bloccato finche' la tabella non viene
compilata dagli storici almeno con una decisione sostanziale valida per ciascuno
dei tre profili.

Conversione e validazione Gate 1 completate il 2026-07-19: dopo il salvataggio
della tabella compilata, prodotti
`review_decisions.compilato.json`, `review_focus_conversion_summary.json`,
`review_focus_conversion_summary.md`, `review_decisions.validation.json` e
`review_decisions.validation.md` nella run candidata. La validazione riporta
stato `partial_review`, 15 decisioni accettate, 68 pending, 0 invalidi e 0
errori; ciascuno dei tre profili ha 5 decisioni accettate e 0 invalidi. Nessuna
fase 2, evidence import, modifica del descriptor attivo, ProfilePatch o
promozione canonica e' stata eseguita.

Fase 2 T33 completata il 2026-07-19: creato backup
`P:\Comune\Me.Mo.Ri.a\database\evidence.before-funding-demo-golden-3cases-v1-20260719-134908.sqlite`
con WAL assente, quindi rigenerata la stessa candidata
`funding-demo-golden-3cases-v1-pipeline` in modalita' `ReportsOnly` e
`SkipOnline` usando `review_decisions.compilato.json`. L'import evidence
append-only ha letto 248 record, inserito 238 record e riconosciuto 10 gia'
presenti; il riepilogo decisioni resta `partial_review`, 15 accepted, 68
pending, 0 invalidi e 0 errori. Prodotti `verified_facts.preview.*` con 1 fatto
preview e `profile_patch.preview.*` con 1 patch preview; `mvp_package_readiness`
riporta `ready_for_demo` con 0 output mancanti. Il descriptor attivo resta
puntato a `prova-preview-profili-5-reviewed-01-pipeline`; non sono state
eseguite fase 3, fase 4, promozione canonica, applicazione ProfilePatch o
modifiche ai profili canonici.

Fase 3 T33 completata il 2026-07-19: costruito il descriptor candidato
`P:\Comune\Me.Mo.Ri.a\risultati\runs\funding-demo-golden-3cases-v1-pipeline\memoria_mvp_demo.candidate.json`
e la riconciliazione candidata
`P:\Comune\Me.Mo.Ri.a\risultati\runs\funding-demo-golden-3cases-v1-pipeline\mvp_demo_reconciliation_table.md`.
`memoria mvp demo-build` riporta `ready_for_internal_demo`, 1 profilo
principale, 2 complementari, 5/5 documenti coperti, 3 famiglie fonte, 15
decisioni sostanziali, 1 verified fact preview e 1 ProfilePatch preview.
Rigenerato il feedback loop T31 dentro la stessa run e aggiornato solo il
descriptor candidato, con backup
`memoria_mvp_demo.candidate.before-t31-feedback-loop.json`; il loop risulta
`closed_with_auditable_outcome` con outcome `needs_manual_review`. La verifica
`memoria mvp demo --descriptor <candidate>` conferma JSON valido, artefatti
presenti e safety flag `preview_only=true`, `publication_ready=false`,
`applies_profile_patch=false`, `creates_canonical_verified_facts=false` e
`modifies_canonical_profiles=false`. Il descriptor attivo resta puntato a
`prova-preview-profili-5-reviewed-01-pipeline`; non sono state eseguite fase 4,
fase 5, promozione canonica, applicazione ProfilePatch o modifiche ai profili
canonici.

Fase 4 T33 completata il 2026-07-19: rigenerato il pacchetto unico sulla
candidata usando `memoria_mvp_demo.candidate.json` come descriptor demo. Il
primo passaggio del builder ha evidenziato un gate obsoleto ancora tarato sul
perimetro precedente; il controllo e il test `tests.test_mvp_funding_package`
sono stati aggiornati al perimetro T33 a 3 profili e 5 documenti. Dopo la
rigenerazione, `mvp_go_no_go_checklist.*` e `funding_package_index.md`
riportano `go_with_review_blockers`, quality gate `passed`, 3 profili, 5
documenti, 3 famiglie fonte, 0 blocker tecnici e 1 review blocker dovuto alle
68 decisioni pending. Il pacchetto e' pronto per gate finale umano come demo
revisionabile, non pubblicabile. Il descriptor attivo resta puntato a
`prova-preview-profili-5-reviewed-01-pipeline`; non sono state eseguite fase 5,
promozione canonica, applicazione ProfilePatch o modifiche ai profili canonici.

Verifica gate finale T33 del 2026-08-09: aggiunto il comando read-only
`memoria mvp final-gate`, che controlla descriptor candidato, descriptor attivo
opzionale, perimetro 3 profili/5 documenti, copertura multi-fonte, safety flag,
artifact preview e pacchetto go/no-go. L'esito `ready_for_human_approval`
significa solo che il materiale puo' essere portato al gate umano; il report non
autorizza promozione, non modifica `memoria_mvp_demo.active.json`, non applica
ProfilePatch e non crea verified facts canonici. Coperti i casi offline di
candidata pronta, safety flag bloccante e artifact fuori run candidata; test
mirati passanti con 40 test OK.

Promozione canonica T33 autorizzata e completata il 2026-08-09: dopo
approvazione esplicita del gate umano come demo revisionabile/non pubblicabile,
il descriptor candidato a tre casi e' stato copiato su
`P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.json`, con backup
preventivo
`P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.before-funding-demo-golden-3cases-v1-20260809-170417.json`.
Le verifiche read-only `memoria mvp demo --data-root "P:\Comune\Me.Mo.Ri.a"` e
`memoria mvp status --data-root "P:\Comune\Me.Mo.Ri.a"` confermano la nuova run
canonica `funding-demo-golden-3cases-v1-pipeline`, 1 profilo principale, 2
profili complementari, 5 documenti, 3 famiglie fonte, 12/12 artefatti presenti,
ledger attivo a 3 profili e safety flag `preview_only=true`,
`publication_ready=false`, `applies_profile_patch=false`,
`creates_canonical_verified_facts=false` e `modifies_canonical_profiles=false`.
Nessuna ProfilePatch e' stata applicata, nessun verified fact canonico e' stato
creato e nessun profilo canonico e' stato modificato.

Nota operativa corrente T33: lo stato semplice della demo attiva, i comandi
minimi di verifica e il percorso consigliato per eventuali nuove run candidate
sono raccolti in
`memoria-bootstrap/docs/funding-demo-t33-current-state-operator-note.md`.

Riallineamento documentale T33 del 2026-08-09: gli entrypoint della
presentazione e del pacchetto tecnico sono stati aggiornati per indicare
`funding-demo-golden-3cases-v1-pipeline` come run canonica attiva. La run
precedente resta storica e non deve essere usata come seconda demo attiva.
Nessuna scrittura nel data root esterno, nessuna ProfilePatch applicata, nessun
verified fact canonico creato e nessun profilo canonico modificato.

Riallineamento materiali di supporto T33 del 2026-08-09: checklist readiness,
brief editoriale, scheda casi e roadmap uso fondi indicano ora la golden run
canonica `funding-demo-golden-3cases-v1-pipeline`, con 3 profili, 5 documenti e
review parziale. I conteggi e i percorsi operativi della precedente run a due
casi sono mantenuti solo dove esplicitamente storici. La presentazione esterna
non e' approvata: il prossimo gate resta la prova asciutta del racconto in sei
schermate e la successiva revisione umana. Nessuna scrittura nel data root
esterno e nessuna modifica canonica sono state eseguite.

Correzione identita' e residui T33 del 2026-08-09: una verifica read-only del
descriptor attivo ha confermato il terzo profilo come
`person:purocielo:bendini-ateo`; package entrypoint e scheda casi sono stati
corretti da `bendini-primo`. Il diagramma evidenziale descrive ora 5/5
documenti, 15 decisioni accettate, 68 pending, 1 verified fact preview e 1
ProfilePatch preview non applicata. Il runbook della promozione a tre casi e'
marcato come procedura storica completata e non va rieseguito sulla demo attiva.
Nessun file del data root esterno e' stato modificato.

Prova asciutta presentazione T33 del 2026-08-09: creato
`memoria-bootstrap/docs/funding-demo-t33-presentation-dry-run.md` e riallineato
l'entrypoint della presentazione per distinguere meglio conteggi della coorte
pilota e conteggi della golden run a tre casi. Le sei schermate hanno verdetto
`pass` o `pass con cautela`; la presentazione e' pronta per revisione umana del
racconto, non per uso esterno finale. Nessun bando, importo o finanziatore e'
stato introdotto; nessun file del data root esterno e' stato modificato.

Verifica caso concreto T33 del 2026-08-25: una lettura read-only degli artefatti della golden run ha individuato Andreoli come candidato utilizzabile per il racconto, limitatamente ai collegamenti persona-documento confermati e ai limiti documentati. I dettagli restano negli artefatti esterni della run; nessun fatto storico e stato promosso o copiato nel repository.

Revisioni narrative T33 del 2026-08-25: recepite nella bozza le osservazioni della revisione umana. Il racconto ora include persone, luoghi, eventi e documenti, sostituisce il glossario tecnico con cinque storie e usa Andreoli come unico esempio concreto, limitato a collegamenti confermati e divergenze documentate. La presentazione resta non pubblicabile.

Selezione visuale T33 del 2026-08-26: eseguita lettura read-only dei materiali del caso concreto. Sono state selezionate tre tracce documentali per il futuro layout interno; la seconda scheda istituzionale resta una domanda aperta. Nessuna immagine o dato storico e stato copiato nel repository e la presentazione resta non pubblicabile.

Scaletta visuale T33 del 2026-08-26: creato memoria-bootstrap/docs/funding-demo-t33-andreoli-visual-layout.md per comporre internamente la schermata Andreoli con tre tracce documentali e una domanda aperta. Immagini ed estratti restano nel data root esterno; nessun dato storico e stato copiato nel repository e la presentazione resta non pubblicabile.

Handoff revisione umana T33 del 2026-08-25: creato
`memoria-bootstrap/docs/funding-demo-t33-human-review-handoff.md` come traccia
documentale per la revisione umana del racconto in sei schermate. L'handoff
elenca materiali da leggere, domande per blocco narrativo, esiti ammessi e
blocchi da non superare. Non approva la presentazione, non introduce bando,
importo o finanziatore, non scrive nel data root esterno e non modifica
ProfilePatch, verified facts canonici o profili canonici.

Avanzamento T26 del 2026-07-29: introdotto il backend
`PCloudWorkspaceStorage` in modalita' read-only con HTTP iniettabile e test mock.
Il workspace e' ora risolvibile come provider logico `local` o `pcloud` tramite
manifest e override da `.env`: `MEMORIA_WORKSPACE_PROVIDER`,
`MEMORIA_PCLOUD_APP_NAME`, `MEMORIA_PCLOUD_CLIENT_ID`,
`MEMORIA_PCLOUD_CLIENT_SECRET`, `MEMORIA_PCLOUD_ACCESS_TOKEN`,
`MEMORIA_PCLOUD_API_HOST`, `MEMORIA_PCLOUD_ROOT`, `MEMORIA_PCLOUD_FOLDER_ID` e
ref override dedicati. Il comando `memoria workspace status` mostra il provider
selezionato, host/root/folderid e quali segreti sono configurati, senza stampare
valori sensibili; `memoria workspace pcloud-auth-url` genera l'URL OAuth code
flow per l'app `MemoriaStorage`. Il token richiesto dalle API read-only e'
ottenuto dopo approvazione utente e scambio `oauth2_token`, non coincide con
client id/secret. L'opzione `--list` permette una verifica read-only esplicita.
I test standard restano offline e non eseguono chiamate live pCloud. Nessuna
scrittura cloud, migrazione dati, modifica a dati reali o salvataggio di
credenziali nei repository e' stata eseguita.

Verifica live T26 del 2026-07-29: il codice OAuth approvato dall'utente e'
stato scambiato con successo tramite `oauth2_token`; il bearer e l'host
restituito sono stati salvati soltanto nel `.env` locale, senza stamparli.
`memoria workspace status --list .` conferma l'accesso read-only a
`api.pcloud.com`. La root pCloud e' attualmente vuota ed e' configurata come
path `/`, `folderid 0`. Nessuna cartella o file remoto e' stato creato.

T32 e' chiuso: la golden run e' pronta per demo interna, usa il ledger standard
`mvp_consolidated_review_ledger.json`, non dipende piu' dal sidecar T30 come
ledger attivo, e il rischio del pacchetto repository distribuibile e' trattato
da esclusioni `export-ignore` testate.

Avanzamento T33 del 2026-07-16: creato l'entrypoint documentale del pacchetto
finanziatori in
`memoria-bootstrap/docs/funding-demo-t33-package-entrypoint.md`. L'artefatto
definisce golden run, reading order, walkthrough 7-10 minuti, comandi fallback,
guardrail editoriali e checklist T33, senza copiare dati reali e senza scrivere
nel data root esterno. La verifica read-only `memoria mvp demo --data-root
"P:\Comune\Me.Mo.Ri.a"` conferma `ready_for_internal_demo` e safety flag
preview-only.

Avanzamento T33 del 2026-07-16: creato il diagramma documentale
`memoria-bootstrap/docs/funding-demo-t33-evidence-flow-diagram.md`, collegato
all'entrypoint T33. Il diagramma mostra il percorso
`fonti -> documenti -> evidenze -> riconciliazione -> review -> verified facts
preview -> ProfilePatch preview -> feedback outcome -> pacchetto finanziatori`
usando solo ID e riferimenti ad artefatti, senza copiare dati reali e senza
scrivere nel data root esterno.

Avanzamento operativo T33 del 2026-07-16: autorizzata la scrittura nel data root
esterno per il solo pacchetto finanziatori. Rigenerati nella run canonica
`mvp_funding_dossier.json`, `mvp_funding_dossier.md`,
`mvp_go_no_go_checklist.json`, `mvp_go_no_go_checklist.md` e
`funding_package_index.md`. Il builder del pacchetto e' ora descriptor-aware:
quando riceve `memoria_mvp_demo.active.json` usa il perimetro T33 reale
1 profilo primario, 4 documenti e 3 famiglie fonte, e non i vecchi criteri del
pilota a 3-5 schede. Esito checklist: `go_with_review_blockers`, quindi
finanziabile come demo revisionabile ma non pubblicabile.

Avanzamento T33 del 2026-07-16: creata la scheda caso demo
`memoria-bootstrap/docs/funding-demo-t33-demo-case-card.md` e collegata
all'entrypoint T33. La scheda rende leggibile il caso Andreoli/Balboni con
provenance, 3 famiglie fonte, 4/4 documenti coperti, stati di riconciliazione,
decisione storica, verified facts preview, ProfilePatch preview e feedback
outcome T31, senza scrivere nel data root esterno e senza presentare alcun
output come pubblicabile.

Avanzamento T33 del 2026-07-16: creata la roadmap uso fondi
`memoria-bootstrap/docs/funding-demo-t33-funding-roadmap.md` e collegata
all'entrypoint T33. La roadmap distingue capacita' attuali, sviluppo finanziato
e visione di piattaforma, definisce risultati attesi a 1-2, 3-6 e 6-12 mesi e
mantiene esplicito che il finanziamento scala un metodo con provenance, review
storica e guardrail preview-only, non una pubblicazione automatica.

Avanzamento T33 del 2026-07-16: creata la checklist di readiness esterna
`memoria-bootstrap/docs/funding-demo-t33-external-readiness-checklist.md` e
collegata all'entrypoint T33. La prima versione classificava la presentazione
come `approvabile_con_guardrail` e manteneva bloccata la pubblicazione storica.
La review umana del 2026-07-18 ha superato quel verdetto: la presentazione
esterna e' ora `not_ready_for_external_presentation`, mentre restano invariati
i blocker su decisioni pending, output preview e feedback outcome
`needs_manual_review`. Nessuna scrittura nel data root esterno e nessuna
promozione canonica.

Avanzamento T33 del 2026-07-16: creato il brief editoriale esterno
`memoria-bootstrap/docs/funding-demo-t33-external-brief.md` e collegato
all'entrypoint T33. Il brief completa la rifinitura del dossier per presentazione
esterna con messaggio in 60 secondi, apertura, chiusura, cosa mostrare e cosa
non dire, mantenendo `go_with_review_blockers`, `publication_ready=false` e
`preview_only=true`. Nessuna scrittura nel data root esterno e nessuna
promozione canonica.

Revalidazione T33 del 2026-07-17: eseguita verifica read-only
`memoria mvp demo --data-root "P:\Comune\Me.Mo.Ri.a"` dalla CLI Python. Il
descriptor e' presente e JSON valido, la run resta
`ready_for_internal_demo`, 1 profilo principale, 1 profilo di contrasto,
4 documenti e 3 famiglie fonte sono dichiarati, gli artefatti T30/T31/T33
risultano presenti e i safety flag restano:
`preview_only=true`, `publication_ready=false`,
`applies_profile_patch=false`, `creates_canonical_verified_facts=false` e
`modifies_canonical_profiles=false`. Nessuna scrittura nel data root esterno,
nessuna patch applicata, nessun fatto canonico creato.

Descrittore:

```text
P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.json
```

Run canonica storica T32:

```text
prova-preview-profili-5-reviewed-01-pipeline
```

Chiusura T32 del 2026-07-16:

- `memoria mvp demo` conferma `ready_for_internal_demo`, artefatti T30/T31
  presenti e safety flag preview-only;
- il walkthrough asciutto e' documentato in
  `memoria-bootstrap/docs/funding-demo-t32-walkthrough-dry-run.md`;
- il trattamento sidecar e' chiuso in
  `memoria-bootstrap/docs/funding-demo-t32-sidecar-treatment.md`;
- il rischio distribuibile e' chiuso con `.gitattributes`, che esclude dagli
  archivi `memoria-engine/ricerche/person_profiles/**`,
  `memoria-engine/ricerche/caduti_purocielo.csv` e
  `memoria-engine/ricerche/mvp/**`;
- `tests.test_packaging` verifica che queste esclusioni restino presenti;
- nessun profilo canonico e' stato modificato, nessuna patch e' stata
  applicata, nessun verified fact canonico e' stato creato.

## Motivazione

T33 deve trasformare la golden run pronta per demo interna in un pacchetto breve
e presentabile a finanziatori, senza presentare output preview come schede
pubblicabili e senza allargare il perimetro storico.

```text
fonti eterogenee
  -> evidenze tracciabili
  -> riconciliazione multi-fonte
  -> decisione dello storico
  -> verified fact e patch preview
  -> feedback per nuova ricerca
  -> esito tracciato
```

I gap metodologici obbligatori sono coperti in modalita' preview-only:

- **merge multi-fonte**, con provenance e divergenze visibili;
- **feedback loop chiuso**, non limitato alla generazione di query candidate;
- **rientro dell'esito nella memoria di ricerca**, senza promozione automatica
  a fatto storico.

## Scope T33

T33 deve:

- preparare un dossier finanziatori breve collegato alla golden run;
- preparare script del walkthrough e comandi di fallback;
- produrre un diagramma del percorso fonti-documenti-evidenze-review-feedback;
- preparare una scheda del caso demo con provenance leggibile e stato preview;
- dichiarare limiti, capacita' attuali, sviluppo finanziato e visione;
- mantenere esplicita la distinzione fra preview, decisione e pubblicazione.

## Fuori scope T33

- nessun OCR o scansione massiva;
- nessuna chiamata live a fonti non controllata;
- nessuna rigenerazione massiva di pipeline;
- nessuna patch applicata ai profili canonici;
- nessun driver pCloud;
- nessun Q2 salvo blocco diretto del pacchetto finanziatori;
- nessuna espansione oltre il perimetro demo.

## Criteri di uscita

- dossier finanziatori breve collegato alla golden run: **completato per
  preview con dossier generato e brief editoriale esterno**;
- script del walkthrough e comandi di fallback disponibili: **completato**;
- diagramma del percorso fonti-documenti-evidenze-review-feedback:
  **completato**;
- scheda del caso demo con provenance leggibile: **completata per preview**;
- roadmap dell'uso dei fondi e risultati attesi: **completata per preview**;
- distinzione esplicita fra capacita' attuali, sviluppo finanziato e visione:
  **completata per preview**;
- checklist di readiness approvata per presentazione esterna:
  **non soddisfatta dopo la prima review umana**; T33b e' aperto, mentre
  `go_with_review_blockers` resta invariato per la pubblicazione storica;
- nessuna affermazione storica non supportata o output preview presentato come
  pubblicabile.

## Stato T33b

La parte tecnica T33 e' completa per preview:

- entrypoint del pacchetto collegato alla golden run;
- dossier generato nel data root autorizzato;
- diagramma fonti-documenti-evidenze-review-feedback;
- scheda caso demo con provenance leggibile;
- roadmap uso fondi e distinzione attuale/finanziato/visione;
- checklist readiness esterna;
- brief editoriale esterno;
- validazione read-only `memoria mvp demo`, riconfermata il 2026-07-17.

La prima approvazione umana non e' stata concessa. T33b ha ora prodotto il
contratto iniziale della presentazione in sei schermate e la separazione
esplicita fra prova tecnica e racconto finanziatori. Restano da svolgere
impaginazione e nuova prova umana. I blocker storici restano attivi:
`go_with_review_blockers`, `publication_ready=false`, `preview_only=true`.

## Priorita' degli incrementi successivi

Da T33:

1. T26-T28 cloud solo se richiesti o se diventano necessari per la fase
   successiva.
2. Q2 solo come micro-refactor behavior-preserving con rischio concreto.

T26-T28 cloud restano in hold fino alla chiusura del pacchetto finanziatori.

## Documenti autorevoli

- `roadmap/00-roadmap-master.md`;
- `roadmap/01-mvp-roadmap.md`;
- `roadmap/02-technical-roadmap.md`;
- `funding-demo-golden-path.md`;
- `decision-log.md`.

## Evidenza di chiusura

Avanzamento T30:

- autorizzato ed eseguito incremento operativo T30 con scrittura limitata nel
  data root esterno ai soli artefatti preview della golden run;
- aggiunto a `memoria mvp demo-build` il supporto a
  `--output-aligned-ledger`, che crea un sidecar preview del ledger consolidato
  riallineato al perimetro T30 senza modificare il ledger originale, profili
  canonici, raw documenti, OCR o fonti originali;
- nota metodologica vincolante: `--output-aligned-ledger` e' una variazione
  temporanea T30 per sbloccare la demo interna, non il flusso ordinario di
  arricchimento schede; T32 non puo' avanzare finche' lo stesso risultato non
  viene rigenerato dal percorso standard
  `documenti/CSV/DOCX -> person linking -> candidate_evidence_claims ->
  evidence store -> consolidated ledger`;
- creato il sidecar autorizzato:
  `P:\Comune\Me.Mo.Ri.a\risultati\runs\prova-preview-profili-5-reviewed-01-pipeline\mvp_consolidated_review_ledger.t30-preview.json`;
- il sidecar aggiunge 2 claim candidati `unreviewed` e marcati
  `t30_preview_candidate`: uno da `legacy_csv:a4ac96061a2381b5` tramite
  `t30_preview_alignment_from_candidate_document_person_link`, uno da
  `local_docx:4c2ad1d2ab937913` tramite
  `t30_preview_alignment_from_existing_claim`;
- creati/aggiornati gli artefatti autorizzati:
  `P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.json` e
  `P:\Comune\Me.Mo.Ri.a\risultati\runs\prova-preview-profili-5-reviewed-01-pipeline\mvp_demo_reconciliation_table.md`;
- `memoria mvp demo-build` sulla run canonica con sidecar T30 conferma
  `Readiness: ready_for_internal_demo`, `Readiness errors: 0`,
  `Readiness warnings: 0`, famiglie coperte
  `legacy_csv`, `local_docx`, `partigiani_italia` e documenti coperti `4/4`;
- `memoria mvp demo` legge ora il descrittore attivo con
  `Status: ready_for_internal_demo`, artefatti presenti e safety flag:
  `preview_only=true`, `applies_profile_patch=false`,
  `creates_canonical_verified_facts=false`,
  `modifies_canonical_profiles=false`;
- la tabella di riconciliazione preview contiene 22 righe, mantiene le
  divergenze visibili e mostra contributi da `legacy_csv`, `local_docx` e
  `partigiani_italia`;
- test mirati passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_demo_descriptor tests.test_memoria_diagnostic_cli`
  (`38 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- aggiunto alla readiness T30 di `memoria mvp demo-build` il campo
  `alignment_plan`, derivato dalla diagnostica per-documento e limitato a passi
  preview-only verso il ledger consolidato;
- il piano distingue ora i prossimi riallineamenti operativi senza applicarli:
  `produce_candidate_claims`, `attach_existing_claims_to_demo_profile`,
  `attach_document_to_demo_profile` e fallback `add_reconciliation_row`;
- `memoria mvp demo-build` stampa righe `ALIGNMENT_STEP`, e la tabella
  Markdown di riconciliazione preview include la sezione
  `Piano riallineamento preview`;
- prova read-only reale sulla run candidata conferma due passi T30:
  `ALIGNMENT_STEP 1` produce claim candidati per
  `legacy_csv:a4ac96061a2381b5`; `ALIGNMENT_STEP 2` riconduce al profilo demo i
  claim esistenti per `local_docx:4c2ad1d2ab937913`;
- test mirati passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_demo_descriptor tests.test_memoria_diagnostic_cli`
  (`37 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- verificato in sola lettura che restano assenti
  `P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.json` e
  `P:\Comune\Me.Mo.Ri.a\risultati\runs\prova-preview-profili-5-reviewed-01-pipeline\mvp_demo_reconciliation_table.md`;
- aggiunta alla diagnostica T30 di `memoria mvp demo-build` la causa sintetica
  `blocking_reason` per ciascun documento e ciascuna famiglia fonte T29;
- `FAMILY_STATUS` e `DOCUMENT_STATUS` mostrano ora `blocked_by`, distinguendo
  blocchi operativi diversi senza dover aprire il JSON: claim candidati
  mancanti, claim esistenti fuori perimetro demo, documenti fuori perimetro o
  righe di riconciliazione mancanti;
- la tabella Markdown di riconciliazione preview include la colonna `Blocco`
  nelle sezioni `Famiglie T29` e `Documenti T29`;
- prova read-only reale sulla run candidata conferma il blocco T30 attuale:
  `legacy_csv` e' `blocked_by=candidate_claims_missing`,
  `local_docx` e' `blocked_by=claims_outside_demo_scope`,
  `partigiani_italia` e' `blocked_by=covered`;
- test mirati passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_demo_descriptor tests.test_memoria_diagnostic_cli`
  (`37 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- verificato in sola lettura che restano assenti
  `P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.json` e
  `P:\Comune\Me.Mo.Ri.a\risultati\runs\prova-preview-profili-5-reviewed-01-pipeline\mvp_demo_reconciliation_table.md`;
- aggiunta al payload T30 di `memoria mvp demo-build` la diagnostica
  `source_family_diagnostics`, che riepiloga per ciascuna famiglia T29 lo stato
  di copertura, il numero di documenti selezionati, coperti e mancanti;
- `memoria mvp demo-build` stampa ora righe `FAMILY_STATUS` prima delle righe
  `DOCUMENT_STATUS`, rendendo immediato il blocco di merge multi-fonte senza
  dover leggere tutto il JSON;
- la tabella Markdown di riconciliazione preview include ora anche la sezione
  `Famiglie T29`; corretto il rendering Markdown delle celle numeriche per
  preservare il valore `0` invece di mostrarlo come cella vuota;
- prova read-only reale sulla run candidata conferma il quadro per famiglia:
  `legacy_csv` e `local_docx` sono `coverage=missing_reconciliation` con un
  documento selezionato e zero documenti coperti ciascuna; `partigiani_italia`
  e' `coverage=covered` con due documenti selezionati e due coperti;
- test mirati passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_demo_descriptor tests.test_memoria_diagnostic_cli`
  (`37 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- verificato in sola lettura che restano assenti
  `P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.json` e
  `P:\Comune\Me.Mo.Ri.a\risultati\runs\prova-preview-profili-5-reviewed-01-pipeline\mvp_demo_reconciliation_table.md`;
- aggiunta al payload T30 di `memoria mvp demo-build` la diagnostica
  per-documento `document_diagnostics`, con famiglia fonte, stato di
  riconciliazione, presenza nel perimetro profili demo e stato dei claim
  candidati;
- `memoria mvp demo-build` stampa ora righe `DOCUMENT_STATUS` per ciascun
  documento T29, evitando di incrociare manualmente le liste di documenti
  coperti, mancanti, senza claim o con claim fuori perimetro;
- la tabella Markdown di riconciliazione preview include la sezione
  `Documenti T29` quando la readiness espone errori o warning;
- prova read-only reale sulla run candidata conferma il quadro operativo T30:
  `legacy_csv:a4ac96061a2381b5` ha
  `reconciliation=missing_reconciliation_row`, e'
  `present_in_selected_profiles` ma ha `claims=no_candidate_claims`;
  `local_docx:4c2ad1d2ab937913` ha
  `reconciliation=missing_reconciliation_row`, e'
  `present_in_selected_profiles` ma ha
  `claims=claims_outside_selected_profiles`; i due documenti
  `partigiani_italia` sono `covered` con claim nel perimetro selezionato;
- test mirati passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_demo_descriptor tests.test_memoria_diagnostic_cli`
  (`37 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- verificato in sola lettura che restano assenti
  `P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.json` e
  `P:\Comune\Me.Mo.Ri.a\risultati\runs\prova-preview-profili-5-reviewed-01-pipeline\mvp_demo_reconciliation_table.md`;
- arricchita la readiness T30 di `memoria mvp demo-build` con
  `next_actions` diagnostiche calcolate dal blocco corrente, esposte nel
  payload del descrittore preview, nella tabella Markdown di riconciliazione e
  nell'output CLI;
- le azioni distinguono ora il prossimo riallineamento operativo: aggiungere
  claim dalle famiglie fonte mancanti, produrre claim per documenti selezionati
  senza claim, ricondurre al profilo demo claim gia' presenti fuori perimetro,
  oppure collegare documenti T29 assenti dal perimetro;
- prova read-only reale sulla run candidata conferma `Readiness:
  blocked_for_internal_demo` e suggerisce esplicitamente: aggiungere claim da
  `legacy_csv` e `local_docx`, produrre claim per
  `legacy_csv:a4ac96061a2381b5`, ricondurre al profilo demo i claim gia'
  presenti fuori perimetro per `local_docx:4c2ad1d2ab937913`;
- test mirati passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_demo_descriptor tests.test_memoria_diagnostic_cli`
  (`37 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- nessun output scritto nel data root esterno; `memoria mvp demo-build` e'
  stato eseguito senza `--output-descriptor` e senza
  `--output-reconciliation`;
- arricchita la diagnostica T30 di `memoria mvp demo-build` distinguendo i
  documenti selezionati mancanti dalla riconciliazione in:
  presenti nei profili demo selezionati, assenti dai profili demo selezionati,
  senza claim candidati nel ledger, oppure con claim solo fuori dai profili demo;
- la prova read-only reale sulla run candidata conferma il blocco operativo:
  `legacy_csv:a4ac96061a2381b5` e' presente nei profili demo selezionati ma
  non ha claim candidati nel ledger, mentre `local_docx:4c2ad1d2ab937913` e'
  presente nei profili demo selezionati ma i claim candidati esistenti sono
  fuori dal perimetro Andreoli/Balboni;
- la stessa prova reale resta correttamente bloccata con
  `Readiness: blocked_for_internal_demo`, copertura documenti `2/4`, famiglie
  coperte `partigiani_italia` e famiglie mancanti `legacy_csv`, `local_docx`;
- test mirati passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_demo_descriptor tests.test_memoria_diagnostic_cli`
  (`37 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- verificato in sola lettura che restano assenti
  `P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.json` e
  `P:\Comune\Me.Mo.Ri.a\risultati\runs\prova-preview-profili-5-reviewed-01-pipeline\mvp_demo_reconciliation_table.md`;
- reso simmetrico l'output di `memoria mvp demo-build`: oltre ai
  `MISSING_DOCUMENT`, ora stampa anche i `COVERED_DOCUMENT`;
- la prova read-only reale mostra ora esplicitamente che i due documenti coperti
  sono `partigiani_italia:b45553cd6b1673d8` e
  `partigiani_italia:b6b3c9e526723a27`, mentre restano mancanti
  `legacy_csv:a4ac96061a2381b5` e `local_docx:4c2ad1d2ab937913`;
- test CLI passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_memoria_diagnostic_cli`
  (`32 tests`, `OK`);
- test builder passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_demo_descriptor`
  (`4 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- corretto `memoria mvp demo-build`: una run con readiness
  `blocked_for_internal_demo` ora termina con exit code `1`;
- il comando valuta la readiness prima di scrivere e non crea
  `--output-descriptor` o `--output-reconciliation` quando il gate e' bloccato;
- rinominata nell'output CLI la voce ambigua `Famiglie fonte` in
  `Famiglie coperte nel descriptor`, per distinguere copertura reale e
  perimetro selezionato;
- aggiunto test CLI che passa output espliciti a una run bloccata e verifica
  che nessun file venga scritto;
- test CLI passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_memoria_diagnostic_cli`
  (`32 tests`, `OK`);
- test builder passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_demo_descriptor`
  (`4 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- prova read-only reale ripetuta: `memoria mvp demo-build` sulla run candidata
  ora esce con codice `1`, stampa `Readiness: blocked_for_internal_demo` e
  conferma `nessun output e' stato scritto`;
- verificato in sola lettura che restano assenti
  `P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.json` e
  `P:\Comune\Me.Mo.Ri.a\risultati\runs\prova-preview-profili-5-reviewed-01-pipeline\mvp_demo_reconciliation_table.md`;
- arricchito il gate `readiness` con famiglie fonte selezionate, famiglie
  coperte, famiglie mancanti, documenti sorgente coperti e documenti sorgente
  mancanti;
- `memoria mvp demo-build` stampa ora gli ID mancanti utili a riallineare la
  run canonica senza aprire il JSON;
- test builder passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_demo_descriptor`
  (`4 tests`, `OK`);
- test CLI passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_memoria_diagnostic_cli`
  (`31 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- prova read-only reale ripetuta:
  `.\.venv\Scripts\memoria.exe mvp demo-build --data-root "P:\Comune\Me.Mo.Ri.a" --run-id "prova-preview-profili-5-reviewed-01-pipeline"`;
- risultato della prova reale dettagliato: famiglie selezionate
  `legacy_csv`, `local_docx`, `partigiani_italia`; famiglie coperte
  `partigiani_italia`; famiglie mancanti `legacy_csv`, `local_docx`;
- documenti T29 mancanti nella riconciliazione della run candidata:
  `legacy_csv:a4ac96061a2381b5` e `local_docx:4c2ad1d2ab937913`;
- documenti T29 coperti nella riconciliazione della run candidata: `2/4`;
- verificato in sola lettura che il dry-run non ha creato
  `P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.json` ne'
  `P:\Comune\Me.Mo.Ri.a\risultati\runs\prova-preview-profili-5-reviewed-01-pipeline\mvp_demo_reconciliation_table.md`;
- aggiunto gate `readiness` al builder `mvp_demo_descriptor`;
- il descriptor ora distingue una run `ready_for_internal_demo` da una
  `blocked_for_internal_demo` in base ai criteri minimi T30 osservabili nella
  riconciliazione;
- errori bloccanti rilevati: nessuna riga di riconciliazione nel perimetro,
  meno di due famiglie fonte riconciliate, profilo principale senza righe;
- warning rilevati: documenti selezionati T29 senza righe di riconciliazione;
- `memoria mvp demo-build` stampa `Readiness`, errori e warning nel dry-run;
- test builder passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_demo_descriptor`
  (`4 tests`, `OK`);
- test CLI passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_memoria_diagnostic_cli`
  (`31 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- prova read-only reale ripetuta:
  `.\.venv\Scripts\memoria.exe mvp demo-build --data-root "P:\Comune\Me.Mo.Ri.a" --run-id "prova-preview-profili-5-reviewed-01-pipeline"`;
- risultato della prova reale aggiornato: `Readiness:
  blocked_for_internal_demo`, errore
  `multi_source_reconciliation_requires_at_least_two_source_families`, warning
  `selected_documents_without_reconciliation_rows`;
- verificato in sola lettura che il dry-run non ha creato
  `P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.json` ne'
  `P:\Comune\Me.Mo.Ri.a\risultati\runs\prova-preview-profili-5-reviewed-01-pipeline\mvp_demo_reconciliation_table.md`;
- aggiunto comando CLI preview-only `memoria mvp demo-build`;
- `demo-build` legge una run esistente e prepara il payload del descrittore
  demo e la sintesi di riconciliazione usando il builder
  `mvp_demo_descriptor`, ma non scrive nulla se non sono passati
  `--output-descriptor` e/o `--output-reconciliation`;
- `memoria mvp status` include ora il dry-run `memoria mvp demo-build` nel
  walkthrough operativo;
- test mirato CLI passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_memoria_diagnostic_cli`
  (`31 tests`, `OK`);
- test builder passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_demo_descriptor`
  (`3 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- prova help installabile passante:
  `.\.venv\Scripts\memoria.exe mvp demo-build --help`;
- prova read-only sul data root esterno eseguita senza output path:
  `.\.venv\Scripts\memoria.exe mvp demo-build --data-root "P:\Comune\Me.Mo.Ri.a" --run-id "prova-preview-profili-5-reviewed-01-pipeline"`;
- risultato della prova reale: `20` righe di riconciliazione, `10` decisioni
  sostanziali, `8` verified facts preview e `2` ProfilePatch preview letti
  dalla run candidata;
- la stessa prova evidenzia il blocco T30 ancora aperto: con il perimetro
  documentale T29, la run candidata espone solo `partigiani_italia` come
  famiglia fonte nella riconciliazione, quindi il merge multi-fonte
  `legacy_csv`/`local_docx`/`partigiani_italia` non e' ancora soddisfatto;
- verificato in sola lettura che
  `P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.json` e
  `P:\Comune\Me.Mo.Ri.a\risultati\runs\prova-preview-profili-5-reviewed-01-pipeline\mvp_demo_reconciliation_table.md`
  non sono stati creati da questo dry-run;
- aggiunto builder preview-only
  `caduti_fonti_report.document_analysis.mvp_demo_descriptor`;
- il builder prepara `MemoriaMvpDemoDescriptor` e
  `mvp_demo_reconciliation_table.md` da una sola run canonica gia' esistente,
  leggendo il ledger consolidato e gli artefatti `historian_review`;
- il builder seleziona il perimetro T29/T30:
  `person:purocielo:andreoli-dino`, contrasto
  `person:purocielo:balboni-william`, e i quattro documenti candidati;
- la tabella di riconciliazione espone `claim`, `fonte`, `metodo`,
  `review_status` e compatibilita' (`corroborated`, `divergent`,
  `single_source`);
- il payload mantiene safety flags espliciti:
  `preview_only=true`, nessuna decisione applicata, nessun verified fact
  canonico creato, nessuna ProfilePatch applicata e nessuna modifica ai
  profili canonici;
- se non vengono passati output path, il builder restituisce solo il payload e
  non crea `memoria_mvp_demo.active.json` ne' la tabella markdown;
- test mirato passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_demo_descriptor`
  (`3 tests`, `OK`);
- regressione diagnostica passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_memoria_diagnostic_cli`
  (`30 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- nessuna scrittura nel data root esterno eseguita in questo incremento;
- `memoria mvp demo` disponibile nella CLI Python installabile;
- il comando legge in sola lettura il descrittore
  `<data-root>/database/memoria_mvp_demo.active.json`;
- se il descrittore manca, il comando segnala il path atteso senza crearlo;
- se il descrittore esiste, mostra `contract_version`, `status`,
  `preview_only`, `publication_status`, `run_id`, `run_dir`, profili,
  documenti, famiglie fonte, artefatti e safety flags;
- `memoria mvp status` include `memoria mvp demo` nel walkthrough read-only;
- test mirati passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_memoria_diagnostic_cli`
  (`30 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- prova read-only sul data root esterno eseguita:
  `.\.venv\Scripts\memoria.exe mvp demo`;
- risultato della prova reale: descrittore non ancora presente in
  `P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.json`, nessun file
  creato o modificato;
- T30 resta aperto: mancano ancora creazione/riallineamento della run canonica,
  descrittore reale nel data root e tabella di riconciliazione multi-fonte.

Evidenza T29:

- `funding-demo-t29-contract.md` presente;
- caso principale selezionato: `person:purocielo:andreoli-dino`;
- caso di contrasto leggero selezionato: `person:purocielo:balboni-william`;
- documenti candidati identificati per ID senza copiarli nei repository:
  `legacy_csv:a4ac96061a2381b5`, `local_docx:4c2ad1d2ab937913`,
  `partigiani_italia:b45553cd6b1673d8`,
  `partigiani_italia:b6b3c9e526723a27`;
- famiglie fonte selezionate: `legacy_csv`, `local_docx`,
  `partigiani_italia`;
- criterio di riconciliazione multi-fonte definito;
- contratto del descrittore
  `<data-root>/database/memoria_mvp_demo.active.json` definito;
- artifact map e walkthrough 7-10 minuti definiti;
- feedback trigger candidato identificato per T31;
- gap tecnici puntuali T30-T32 elencati;
- validazioni read-only T29 eseguite:
  `memoria mvp status`, `memoria review status`,
  `memoria review decisions`, `memoria review work`,
  `memoria consolidate status`;
- nessuna pipeline, OCR, ricerca live o scrittura nel data root eseguita.

Evidenze baseline gia' disponibili:

- `memoria data-root` funziona;
- `memoria inventory` funziona senza opzioni;
- `memoria doctor` conferma data root e repository sibling;
- `memoria inventory --section risultati` produce un riepilogo leggero;
- `memoria inventory --section documenti_processati` produce un riepilogo
  leggero;
- `memoria inventory --section all` produce riepilogo delle sezioni supportate;
- `memoria inventory --output markdown` produce markdown leggibile;
- `pytest` passa nelle validazioni precedenti;
- il data root esterno resta esterno:

```text
P:\Comune\Me.Mo.Ri.a
```

- nessun dato reale e' stato copiato nei repository Git.

Evidenza T4:

- `daily-agent-procedure.md` presente;
- `agent-session-prompt.md` presente;
- `current-next-increment.md` trasformato in documento operativo;
- `02-technical-roadmap.md` con milestone ID, dipendenze, criteri di ingresso e
  criteri di uscita.

Evidenza T5:

- `mvp-demo-scoping-read-only.md` presente;
- perimetro demo MVP read-only descritto;
- criteri di selezione di un set piccolo e controllato definiti;
- decisione metodologica registrata nel decision log.

Evidenza T6:

- `memoria-sources/registry/camalanca_fonti.yaml` presente;
- `memoria-sources/source_profiles/` presente;
- `memoria-sources/source_strategies/` presente;
- `memoria-sources/source_result_logic/` presente;
- `memoria-sources/source_detail_logic/` presente;
- `memoria-engine` risolve il catalogo fonti da `../memoria-sources` come
  posizione primaria;
- fallback legacy su `memoria-engine/ricerche` mantenuto;
- piano residui post-migrazione documentato.

Evidenza T7:

- wrapper PowerShell principali puntano a
  `..\memoria-sources\registry\camalanca_fonti.yaml`;
- `scripts/memoria.ps1` cerca `memoria-sources` prima dei fallback legacy;
- registry e strategie in `memoria-sources` usano path relativi al nuovo
  catalogo;
- `memoria-engine/ricerche/SOURCE_CATALOG_LEGACY.md` marca i duplicati
  `source_*` come fallback transitorio;
- documentazione operativa aggiornata sui path source;
- test mirati e validazioni registry passano.

Evidenza T8:

- `memoria-engine/ricerche/source_profiles` rimosso;
- `memoria-engine/ricerche/source_strategies` rimosso;
- `memoria-engine/ricerche/source_result_logic` rimosso;
- `memoria-engine/ricerche/source_detail_logic` rimosso;
- test e loader aggiornati per usare `memoria-sources`;
- `SOURCE_CATALOG_LEGACY.md` aggiornato come marker di rimozione;
- scansione `ricerche/source_*` senza risultati;
- suite estesa T8 passante.

Evidenza T9:

- `knowledge-residuals-classification.md` presente;
- `places/` classificato come knowledge di dominio versionabile;
- `military_glossaries/` classificato come glossario di dominio versionabile;
- destinazioni `memoria-knowledge/places/` e
  `memoria-knowledge/glossary/military/` confermate;
- loader, wrapper e test da aggiornare identificati;
- decisione di ownership registrata nel decision log.

Evidenza T10:

- `memoria-knowledge/places/places.index.jsonld` presente;
- `memoria-knowledge/places/ca-di-malanca.jsonld` presente;
- `memoria-knowledge/places/purocielo.jsonld` presente;
- `memoria-knowledge/glossary/military/de.basic.jsonld` presente;
- `memoria-engine` risolve i default knowledge per luoghi e glossari militari
  da `../memoria-knowledge`;
- wrapper diretti aggiornati sui default knowledge;
- fallback legacy mantenuto solo fino alla rimozione T11;
- test mirati T10 passanti.

Evidenza T11:

- `memoria-engine/ricerche/places` rimosso;
- `memoria-engine/ricerche/military_glossaries` rimosso;
- `memoria-engine/ricerche` non contiene piu' i residui knowledge migrati;
- riferimenti runtime legacy a `ricerche/places` e
  `ricerche/military_glossaries` assenti;
- documentazione operativa aggiornata: i cataloghi vivono in
  `memoria-knowledge`;
- test mirati T11 passanti.

Evidenza T12:

- `person-profile-seed-audit.md` presente;
- `person_profiles/` classificato come profili reali/preview, non fixture
  sintetica e non knowledge generica;
- `caduti_purocielo.csv` classificato come seed legacy reale, dismesso per
  nuovi profili operativi;
- `mvp/` classificato come perimetro MVP preview-only: metodo in bootstrap,
  artefatti operativi nel data root esterno;
- riferimenti runtime e documentali da aggiornare identificati;
- decisione di ownership registrata nel decision log;
- nessuna migrazione fisica dei file eseguita in T12.

Evidenza T13:

- `profile-seed-default-hardening.md` presente;
- CLI Python principali richiedono `--csv` o `--profiles-index` espliciti;
- `person_profiles.py` richiede `--output-dir` esplicito;
- wrapper PowerShell principali richiedono `-ProfilesIndex` esplicito;
- `run_caduti_fonti_report.ps1` richiede `-Csv` esplicito;
- `scripts/memoria.ps1` non ricade piu' su
  `memoria-engine\ricerche\person_profiles`;
- scansioni mirate senza default runtime legacy residui;
- test mirati T13 passanti: `46 tests`, `OK`.

Evidenza T13b:

- `memoria profiles status` disponibile nella CLI Python diagnostica;
- il comando risolve l'indice profili ordinario da
  `<data-root>\ricerche\person_profiles\purocielo.index.jsonld`;
- nessun fallback verso `memoria-engine\ricerche\person_profiles`;
- output con path risolto, conteggi profili, file mancanti e distribuzione di
  `profile_status`, `review_status`, `publication_status`;
- `profile-status-cli.md` presente;
- `cli-discovery-report.md` aggiornato;
- verifica read-only sul data root esterno passante:
  `57` profili indicizzati, `57` caricati, `0` file mancanti;
- suite mirata CLI/profili passante: `64 tests`, `OK`;
- suite completa `pytest` passante: `649 passed`.

Evidenza T14:

- `llm-prompts-classification.md` presente;
- `llm_prompts/` classificato come contratti e regole operative LLM
  preview-only;
- ownership primaria proposta: `memoria-rules`;
- destinazione proposta:
  `memoria-rules/llm_prompts/chunk_classification/`;
- riferimenti runtime, test, wrapper e documentazione da aggiornare identificati;
- decisione metodologica registrata nel decision log;
- nessuna migrazione fisica eseguita in T14;
- nessun dato reale copiato nei repository;
- nessun OCR, extraction, JSON-LD o pipeline lanciato.

Evidenza T15:

- `memoria-rules/llm_prompts/chunk_classification/README.md` presente;
- `memoria-rules/llm_prompts/chunk_classification/chunk_classification.gemma3-4b.prompt.md`
  presente;
- `memoria-rules/llm_prompts/chunk_classification/chunk_classification.schema.json`
  presente;
- `memoria-engine` espone un resolver per contratti LLM chunk classification che
  preferisce `../memoria-rules`;
- fallback legacy verso `memoria-engine\ricerche\llm_prompts` mantenuto solo per
  la transizione e rimosso in T16;
- `tests.test_llm_chunk_classifier` aggiornato sul resolver e passante:
  `15 tests`, `OK`;
- nessun dato reale copiato nei repository;
- nessun OCR, extraction, JSON-LD o pipeline lanciato.

Evidenza T16:

- `memoria-engine/ricerche/llm_prompts` rimosso;
- `llm_chunk_classifier.py` risolve i contratti LLM solo da
  `../memoria-rules/llm_prompts/chunk_classification/`;
- `tests.test_llm_chunk_classifier` verifica che lo schema non provenga da
  `ricerche`;
- riferimenti runtime/documentali al path legacy assenti o esplicitamente
  storici;
- test mirati LLM chunk classifier passanti: `15 tests`, `OK`;
- nessun dato reale copiato nei repository;
- nessun OCR, extraction, JSON-LD o pipeline lanciato.

Evidenza T17:

- `profile-editorial-status-contract.md` presente;
- collocazione canonica dei campi decisa: `metadata.profile_status`,
  `metadata.review_status`, `metadata.publication_status`;
- distinzione tra stato scheda/profilo e `search_hints[].review_status`
  documentata;
- valori iniziali per profili seed/preview non revisionati definiti;
- T18 preparato come dry-run read-only prima di qualunque scrittura sui profili
  reali;
- nessun profilo reale modificato;
- nessun OCR, extraction, JSON-LD o pipeline lanciato.

Evidenza T18:

- `profile-editorial-status-dry-run.md` presente;
- dry-run read-only sui profili canonici completato tramite
  `memoria profiles status`;
- indice profili canonico risolto da
  `<data-root>\ricerche\person_profiles\purocielo.index.jsonld`;
- profili indicizzati: `57`;
- profili caricati: `57`;
- file profilo mancanti: `0`;
- profili privi di `metadata.profile_status`: `57`;
- profili privi di `metadata.review_status`: `57`;
- profili privi di `metadata.publication_status`: `57`;
- profili privi di tutti e tre i campi editoriali canonici: `57`;
- oggetto `metadata` presente in tutti i profili caricati;
- campi `search_hints[].review_status` osservati: `279`, documentati come
  fuori dal piano di patch;
- piano di patch limitato a `metadata` documentato;
- strategia di backup e rollback per eventuale incremento applicativo
  successivo documentata;
- test CLI da aggiornare o aggiungere elencati;
- nessun profilo reale modificato;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q1:

- `memoria-engine-modularity-audit.md` presente;
- moduli Python piu' grandi elencati per righe;
- peso per area documentato:
  `document_analysis` `25455` righe, root package `12008` righe,
  `connectors` `7414` righe;
- responsabilita' principali dei moduli critici documentate;
- rischi principali dei moduli critici documentati;
- candidati micro-refactor ordinati per rischio e valore;
- test minimi identificati per ogni candidato;
- primo Q2 consigliato: estrarre parser Markdown table/card da
  `document_analysis/mvp_review_focus_table.py`;
- nessun codice spostato;
- nessun comportamento esterno modificato;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `mvp_review_focus_table`:

- helper interno `mvp_review_markdown.py` creato;
- parsing Markdown table/card isolato fuori da
  `document_analysis/mvp_review_focus_table.py`;
- `mvp_review_focus_table.py` mantiene funzioni pubbliche e CLI invariate;
- output Markdown e conversione decisioni preservati dai test mirati;
- test baseline pre-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_review_focus_table`;
- test post-refactor passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_review_focus_table`
  (`11 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `mvp_pilot_summary` rendering diagnostico:

- helper interno `mvp_pilot_summary_markdown.py` creato;
- rendering di scorecard pacchetto MVP, stato ingest documentale e diagnostica
  segnale MVP isolato fuori da
  `document_analysis/mvp_pilot_summary.py`;
- `mvp_pilot_summary.py` mantiene payload `MvpPilotSummary`, funzione pubblica
  `render_mvp_pilot_summary_markdown`, builder e CLI invariati;
- test mirato nuovo `tests.test_mvp_pilot_summary_rendering` aggiunto per
  proteggere i blocchi diagnostici renderizzati;
- test baseline pre-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_document_research_pipeline`
  (`11 tests`, `OK`);
- test post-refactor passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_pilot_summary_rendering tests.test_document_research_pipeline`
  (`12 tests`, `OK`);
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `local_processing_runner` manifest/log:

- helper interno `local_processing_manifest.py` creato;
- costruzione dei record step manifest, record skipped, rendering
  `run_summary.md` e calcolo durata isolati fuori da
  `document_analysis/local_processing_runner.py`;
- `local_processing_runner.py` mantiene API pubblica, sequenza step, nomi step,
  stati, path manifest/log e righe log osservabili invariati;
- test mirato nuovo `tests.test_local_processing_manifest` aggiunto per
  proteggere shape dei record manifest e linee summary osservabili;
- test baseline pre-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_local_document_processing_runner`
  (`16 tests`, `OK`);
- test post-refactor passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_local_processing_manifest tests.test_local_document_processing_runner`
  (`19 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `export_obsidian_vault` rendering MVP vault:

- helper interno `export_obsidian_vault_markdown.py` creato;
- rendering Markdown del vault MVP pilota isolato fuori da
  `caduti_fonti_report.export_obsidian_vault`;
- `export_obsidian_vault.py` mantiene CLI, API pubbliche, selezione profili,
  scrittura file, preservazione note editoriali e shape del vault invariati;
- test mirato nuovo `tests.test_export_obsidian_vault_markdown` aggiunto per
  proteggere shape Markdown osservabile del renderer MVP documenti;
- test baseline pre-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_export_obsidian_vault`
  (`8 tests`, `OK`);
- test post-refactor passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_export_obsidian_vault_markdown tests.test_export_obsidian_vault`
  (`9 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`654 passed`);
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `bundesarchiv_invenio_executor` parser PrimeFaces/tree:

- helper interno `bundesarchiv_invenio_parsing.py` creato;
- dataclass `InvenioCandidate`, parsing JSF update, parsing nodi
  PrimeFaces/tree, fallback pannelli Treffer e deduplica semantica isolati fuori
  da `connectors/bundesarchiv_invenio_executor.py`;
- `bundesarchiv_invenio_executor.py` mantiene API pubblica, wrapper
  `_extract_tree_node_candidates`, wrapper `_extract_panel_hit_candidates`,
  raccolta response da page/debug, scrittura diagnostica, selettori, timing e
  richieste Ajax invariati;
- test mirato esteso `tests.test_bundesarchiv_invenio_executor` per proteggere
  il helper di parsing senza Playwright;
- test baseline pre-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_bundesarchiv_invenio_executor`
  (`2 tests`, `OK`);
- test post-refactor passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_bundesarchiv_invenio_executor`
  (`3 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`655 passed`);
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza T19:

- `cli-operativa-cross-platform-plan.md` presente;
- CLI Python `memoria` confermata come superficie canonica futura
  cross-platform;
- `scripts/memoria.ps1` classificato come wrapper compat/Windows e superficie
  pratica per l'MVP finanziatori, non come destinazione architetturale
  definitiva;
- futuro wrapper Linux classificato come facciata sottile, senza duplicazione
  della logica operativa;
- confine dei wrapper sottili documentato;
- priorita' dei primi workflow da portare o esporre via bridge Python
  documentata: review read-only, review decisioni preview, consolidamento
  preview, sources online/offline, wrapper MVP workspace;
- criteri di compatibilita' definiti per output, selezione run, file sessione,
  data-root, flag operativi ed exit code;
- contratti di sessione da preservare documentati:
  `memoria_review_session.active.json`,
  `memoria_consolidate_session.active.json` e
  `memoria_sources_online_session.active.json`;
- nessuna migrazione funzionale richiesta per l'MVP finanziatori;
- `cli-discovery-report.md` aggiornato con rimando al piano T19;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `candidate_claims` diagnostica/skipped claim:

- helper interno `candidate_claim_diagnostics.py` creato;
- diagnostica funnel claim isolata fuori da
  `document_analysis/candidate_claims.py`;
- `candidate_claims.py` mantiene API pubbliche, CLI, costruzione claim,
  skipped claim, deduplica e rendering Markdown invariati;
- test mirato nuovo aggiunto in `tests.test_document_candidate_claims` per
  proteggere conteggi di contesto, motivi skip, azioni consigliate e stati
  editoriali della diagnostica;
- test baseline pre-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_document_candidate_claims`
  (`11 tests`, `OK`);
- test post-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_document_candidate_claims`
  (`12 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`656 passed`);
- nessun cambio a `claim_id`, `review_status`, motivi di skip o payload
  diagnostici;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `candidate_claims` skipped claim helper:

- helper interno `candidate_claim_skips.py` creato;
- costruzione degli skipped claim e degli skipped structured document isolata
  fuori da `document_analysis/candidate_claims.py`;
- selezione dei candidate link per skipped entity e raccomandazione next action
  isolate nello stesso helper puro;
- `candidate_claims.py` mantiene API pubbliche, CLI, costruzione claim,
  deduplica, diagnostica funnel e rendering Markdown invariati;
- test mirato nuovo aggiunto in `tests.test_document_candidate_claims` per
  proteggere candidate profile ids, candidate link ids, identificativi skipped,
  azioni consigliate e stati editoriali;
- test baseline pre-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_document_candidate_claims`
  (`12 tests`, `OK`);
- test post-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_document_candidate_claims`
  (`13 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`657 passed`);
- nessun cambio a motivi di skip, candidate profile ids, candidate link ids,
  `review_status`, `publication_status` o identificativi skipped;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `german_docs_downloader` rendering manifest:

- helper interno `german_docs_manifest.py` creato;
- rendering Markdown del manifest German Docs isolato fuori da
  `document_analysis/german_docs_downloader.py`;
- `german_docs_downloader.py` mantiene download, Playwright, registrazione
  sidecar, manifest JSON, CLI e path output invariati;
- test mirato nuovo aggiunto in `tests.test_german_docs_downloader` per
  proteggere rendering del contesto archivistico, nodi Delo, documenti ed
  excerpt lunghi;
- test baseline pre-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_german_docs_downloader`
  (`7 tests`, `OK`);
- test post-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_german_docs_downloader`
  (`8 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`658 passed`);
- nessun cambio a download, Playwright, registrazione sidecar, manifest JSON,
  CLI, path output o output Markdown osservabile;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `mvp_consolidated_review_ledger` rendering Markdown:

- helper interno `mvp_consolidated_review_ledger_markdown.py` creato;
- rendering Markdown del Consolidated Review Ledger MVP isolato fuori da
  `document_analysis/mvp_consolidated_review_ledger.py`;
- `mvp_consolidated_review_ledger.py` mantiene consolidamento summary,
  lettura evidence store, scrittura JSON/Markdown, CLI e path output invariati;
- test mirato nuovo aggiunto in `tests.test_mvp_consolidated_review_ledger`
  per proteggere front matter, sezioni vuote e warning del renderer;
- test baseline pre-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_consolidated_review_ledger`
  (`8 tests`, `OK`);
- test post-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_consolidated_review_ledger`
  (`9 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`659 passed`);
- nessun cambio a consolidamento ledger, evidence store, CLI, path output,
  JSON prodotto o output Markdown osservabile;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `mvp_review_dashboard` rendering Markdown:

- helper interno `mvp_review_dashboard_markdown.py` creato;
- rendering Markdown della Review Dashboard MVP isolato fuori da
  `document_analysis/mvp_review_dashboard.py`;
- `mvp_review_dashboard.py` mantiene build dashboard, caricamento input,
  sintesi verified facts/profile patch/sandbox, scrittura JSON/Markdown, CLI e
  path output invariati;
- test mirato nuovo aggiunto in `tests.test_mvp_review_dashboard` per
  proteggere front matter, file di lavoro, conteggi oggetti e warning del
  renderer;
- test baseline pre-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_review_dashboard`
  (`5 tests`, `OK`);
- test post-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_review_dashboard`
  (`6 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`660 passed`);
- nessun cambio a build dashboard, sintesi preview, CLI, path output, JSON
  prodotto o output Markdown osservabile;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `mvp_historical_review_targets` rendering Markdown:

- helper interno `mvp_historical_review_targets_markdown.py` creato;
- rendering Markdown dei Target storici revisionabili MVP isolato fuori da
  `document_analysis/mvp_historical_review_targets.py`;
- `mvp_historical_review_targets.py` mantiene selezione target da review queue,
  lettura evidence store read-only, match decisioni storiche, scrittura
  JSON/Markdown, CLI e path output invariati;
- test mirato nuovo aggiunto in `tests.test_mvp_historical_review_targets` per
  proteggere front matter, run store, azioni ammesse, contesto, provenance e
  stato vuoto del renderer;
- test baseline pre-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_historical_review_targets`
  (`4 tests`, `OK`);
- test post-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_historical_review_targets`
  (`5 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`661 passed`);
- nessun cambio a selezione target, evidence store read-only, decision matching,
  CLI, path output, JSON prodotto o output Markdown osservabile;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `mvp_review_session` rendering Markdown:

- helper interno `mvp_review_session_markdown.py` creato;
- rendering Markdown della Sessione revisione MVP isolato fuori da
  `document_analysis/mvp_review_session.py`;
- `mvp_review_session.py` mantiene build sessione, calcolo stati profilo,
  focus review, template decisioni, copertura ledger/evidence store, scrittura
  JSON/Markdown, CLI e path output invariati;
- test mirato nuovo aggiunto in `tests.test_mvp_review_session` per proteggere
  front matter, warning, stato vuoto e copertura ledger del renderer;
- test baseline pre-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_review_session`
  (`5 tests`, `OK`);
- test post-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_review_session`
  (`6 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`662 passed`);
- nessun cambio a build sessione, focus review, template decisioni, copertura
  ledger/evidence store, CLI, path output, JSON prodotto o output Markdown
  osservabile;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `mvp_review_decisions` rendering Markdown:

- helper interno `mvp_review_decisions_markdown.py` creato;
- rendering Markdown del riepilogo Decisioni review queue MVP isolato fuori da
  `document_analysis/mvp_review_decisions.py`;
- `mvp_review_decisions.py` mantiene validazione decisioni, copertura file
  decisioni, sintesi sessione storici, conteggi, scrittura JSON/Markdown, CLI e
  path output invariati;
- test mirato nuovo aggiunto in `tests.test_mvp_review_decisions` per
  proteggere copertura file decisioni, candidate, contesto, vincoli e stati
  vuoti del renderer;
- test baseline pre-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_review_decisions`
  (`5 tests`, `OK`);
- test post-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_review_decisions`
  (`6 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`663 passed`);
- nessun cambio a validazione decisioni, copertura file decisioni, sintesi
  sessione storici, CLI, path output, JSON prodotto o output Markdown
  osservabile;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `mvp_review_queue` rendering Markdown:

- helper interno `mvp_review_queue_markdown.py` creato;
- rendering Markdown della Review queue MVP isolato fuori da
  `document_analysis/mvp_review_queue.py`;
- `mvp_review_queue.py` mantiene build queue, template decisioni, scrittura
  JSON/Markdown, CLI e path output invariati;
- test mirato nuovo aggiunto in `tests.test_mvp_review_queue` per proteggere
  dettagli documento, contesto, motivi, vincoli e stati vuoti del renderer;
- test baseline pre-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_review_queue`
  (`2 tests`, `OK`);
- test post-refactor passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_mvp_review_queue`
  (`3 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`664 passed`);
- nessun cambio a build queue, template decisioni, CLI, path output, JSON
  prodotto o output Markdown osservabile;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza T20:

- `memoria review discover` disponibile nella CLI Python installabile;
- `memoria review status` disponibile nella CLI Python installabile;
- `memoria review work` disponibile nella CLI Python installabile;
- i tre comandi sono read-only: non creano sessioni, non applicano decisioni,
  non creano `verified_facts` e non modificano profili JSON-LD;
- `review discover` legge superficialmente `<data-root>\risultati\runs` e
  seleziona le run candidate usando artefatti review gia' esistenti;
- `review status` mostra la sessione attiva se
  `<data-root>\database\memoria_review_session.active.json` esiste, altrimenti
  ricade su discovery read-only;
- `review work` mostra la worklist della sessione attiva esistente e rimanda ai
  comandi PowerShell per le decisioni preview;
- test mirati CLI passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_memoria_diagnostic_cli`
  (`21 tests`, `OK`);
- help CLI verificato:
  `.\.venv\Scripts\memoria.exe review --help`;
- help comando verificato:
  `.\.venv\Scripts\memoria.exe review discover --help`;
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`667 passed`);
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza T21:

- `memoria consolidate discover` disponibile nella CLI Python installabile;
- `memoria consolidate status` disponibile nella CLI Python installabile;
- i due comandi sono read-only: non creano sessioni consolidate, non rigenerano
  ledger, non scrivono nello store, non creano `verified_facts` e non modificano
  profili JSON-LD;
- `consolidate discover` legge superficialmente `<data-root>\risultati\runs` e
  seleziona le run consolidabili usando artefatti preview gia' esistenti;
- `consolidate status` mostra la sessione attiva se
  `<data-root>\database\memoria_consolidate_session.active.json` esiste,
  altrimenti ricade su discovery read-only;
- test mirati CLI passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_memoria_diagnostic_cli`
  (`24 tests`, `OK`);
- help CLI verificato:
  `.\.venv\Scripts\memoria.exe consolidate --help`;
- help comando verificato:
  `.\.venv\Scripts\memoria.exe consolidate discover --help`;
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`670 passed`);
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza T22:

- `memoria sources online discover` disponibile nella CLI Python installabile;
- `memoria sources online status` disponibile nella CLI Python installabile;
- `memoria sources offline discover` disponibile nella CLI Python installabile;
- `memoria sources offline status` disponibile nella CLI Python installabile;
- i quattro comandi sono read-only: non creano sessioni sources, cartelle
  intake, run, download, store, OCR, pipeline o modifiche ai profili JSON-LD;
- `sources online discover` legge superficialmente il registry fonti da
  `memoria-sources` con fallback compatibili, l'indice profili pilota dal data
  root e mostra fonti candidate;
- `sources online status` mostra la sessione attiva se
  `<data-root>\database\memoria_sources_online_session.active.json` esiste,
  altrimenti ricade su discovery read-only;
- `sources offline discover/status` mostrano un riepilogo superficiale di
  `documenti_da_processare` e `documenti_processati` senza scansione profonda;
- test mirati CLI passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_memoria_diagnostic_cli`
  (`27 tests`, `OK`);
- help CLI verificato:
  `.\.venv\Scripts\memoria.exe sources --help`;
- help comandi verificati:
  `.\.venv\Scripts\memoria.exe sources online discover --help` e
  `.\.venv\Scripts\memoria.exe sources offline discover --help`;
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`673 passed`);
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza T23:

- `scelta-architetturale-cloud-workspace.md` allineato alla roadmap tecnica;
- roadmap master aggiornata: il workspace operativo resta fuori dai repository
  Git, ma il path `P:\Comune\Me.Mo.Ri.a` e' ora backend locale compatibile, non
  vincolo architetturale unico;
- roadmap MVP aggiornata: il backend puo' essere locale o cloud purche' i dati
  reali restino fuori da Git;
- roadmap tecnica aggiornata con sequenza T23-T28:
  decisione cloud workspace pluggable, `WorkspaceStorage` locale, manifest
  provider-aware, pCloud read-only, pCloud write diagnostico e cache;
- decision log aggiornato con la scelta `WorkspaceStorage` pluggable;
- pCloud classificato come primo backend cloud candidato;
- la prima verifica pCloud prevista e' read-only via REST su cartelle esistenti,
  usando `listfolder` e salvando `folderid` dove utile;
- nessun driver cloud implementato;
- nessuna chiamata reale a pCloud eseguita;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza T24:

- `memoria-engine/code/caduti_fonti_report/workspace_storage.py` presente;
- interfaccia Python `WorkspaceStorage` disponibile;
- `LocalWorkspaceStorage` implementa `exists`, `list_dir`, `read_bytes`,
  `write_bytes`, `mkdir` e `stat`;
- `memoria doctor` usa `LocalWorkspaceStorage` per verificare data root,
  cartelle richieste e repository sibling senza cambiare output osservabile;
- test unitari offline del driver local presenti in
  `memoria-engine/tests/test_workspace_storage.py`;
- test CLI mirati confermano `doctor` e i comandi diagnostici esistenti;
- test mirati passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_workspace_storage tests.test_memoria_diagnostic_cli`
  (`31 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`677 passed`);
- nessun driver pCloud implementato;
- nessuna chiamata cloud eseguita;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza T25:

- `memoria-workspace/manifest.yml` supporta `workspace.provider`;
- il provider attivo e' `local`, con `workspace.root` sul backend locale
  compatibile `P:\Comune\Me.Mo.Ri.a`;
- il manifest descrive `providers.pcloud` come candidato read-only bloccato da
  supporto API, usando `credentials_ref` e senza salvare segreti;
- `resolve_data_root` legge il nuovo formato provider-aware;
- `--data-root` e `MEMORIA_DATA_ROOT` restano prioritari;
- il fallback legacy `data_root.windows_path` resta supportato;
- `memoria-workspace/EXTERNAL_DATA_ROOT.md` documenta il nuovo ordine di
  risoluzione;
- test mirati passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_memoria_diagnostic_cli`
  (`30 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- verifica read-only del resolver passante:
  `.\.venv\Scripts\memoria.exe data-root`;
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`679 passed`);
- nessun driver pCloud implementato;
- nessuna chiamata cloud eseguita;
- nessun segreto salvato nel manifest;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza T26a:

- `memoria review decisions` disponibile nella CLI Python installabile;
- il comando e' read-only: non crea sessioni, non registra decisioni, non
  modifica profili, `verified_facts`, store o artefatti canonici;
- se esiste una sessione review attiva, legge il summary decisioni collegato
  alla sessione;
- se non esiste una sessione attiva, usa la run candidata consigliata dalla
  discovery review read-only;
- output sintetico con run, path del summary decisioni, conteggio decisioni,
  decisioni storiche sostanziali e distribuzioni per `selected_action`,
  `decision_status` e `subject_kind`;
- help comando verificato:
  `.\.venv\Scripts\memoria.exe review decisions --help`;
- test mirati CLI passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_memoria_diagnostic_cli`
  (`27 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`684 passed`);
- nessun driver pCloud implementato;
- nessuna chiamata cloud eseguita;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza T26b:

- `memoria mvp status` disponibile nella CLI Python installabile;
- il comando compone una vista read-only del walkthrough MVP demo locale;
- output sintetico con stato profili, review, decisioni review,
  consolidamento, registry fonti e intake offline;
- output con i comandi read-only gia' disponibili:
  `profiles status`, `review discover/status/work/decisions`,
  `consolidate status`, `sources online/offline status`;
- il comando non genera report, non crea run, non crea sessioni, non registra
  decisioni, non avvia OCR/pipeline e non modifica il data root;
- help comando verificato:
  `.\.venv\Scripts\memoria.exe mvp status --help`;
- test mirati CLI passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_memoria_diagnostic_cli`
  (`28 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`685 passed`);
- nessun driver pCloud implementato;
- nessuna chiamata cloud eseguita;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `memoria_cli` resolver data-root/manifest:

- helper interno `memoria-engine/code/caduti_fonti_report/workspace_resolver.py`
  creato;
- `DataRootResolution`, `DataRootResolutionError` e `resolve_data_root` isolati
  fuori da `memoria_cli.py`;
- `memoria_cli.py` mantiene re-export/import compatibile di `resolve_data_root`
  per i test e gli usi esistenti;
- risoluzione `--data-root`, `MEMORIA_DATA_ROOT`, manifest provider-aware e
  fallback legacy preservata;
- nessun cambio a comandi, output CLI, exit code, schema o workflow;
- test mirati passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_memoria_diagnostic_cli`
  (`30 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`679 passed`);
- nessun driver pCloud implementato;
- nessuna chiamata cloud eseguita;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `workspace_resolver` test dedicati:

- `memoria-engine/tests/test_workspace_resolver.py` creato;
- i test diretti di `resolve_data_root` sono stati spostati fuori da
  `tests.test_memoria_diagnostic_cli`;
- `tests.test_memoria_diagnostic_cli` resta focalizzato sui comandi CLI e sui
  bridge read-only;
- nessun codice runtime modificato;
- nessun cambio a comandi, output CLI, exit code, schema o workflow;
- test mirati passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_workspace_resolver tests.test_memoria_diagnostic_cli`
  (`30 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`679 passed`);
- nessun driver pCloud implementato;
- nessuna chiamata cloud eseguita;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `LocalWorkspaceStorage` path boundary:

- `memoria-engine/tests/test_workspace_storage.py` esteso con copertura sui
  path assoluti;
- path assoluti interni al workspace root accettati e normalizzati;
- path assoluti esterni al workspace root rigettati senza scritture;
- nessun codice runtime modificato;
- nessun cambio a comandi, output CLI, exit code, schema o workflow;
- test mirato passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_workspace_storage`
  (`5 tests`, `OK`);
- test mirati di contorno passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_workspace_storage tests.test_workspace_resolver tests.test_memoria_diagnostic_cli`
  (`35 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`681 passed`);
- nessun driver pCloud implementato;
- nessuna chiamata cloud eseguita;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Evidenza Q2 `LocalWorkspaceStorage` directory entries:

- `memoria-engine/tests/test_workspace_storage.py` esteso con copertura sugli
  entry directory restituiti da `list_dir`;
- verificati path logico, flag `is_dir`/`is_file` e `size` assente per le
  cartelle;
- nessun codice runtime modificato;
- nessun cambio a comandi, output CLI, exit code, schema o workflow;
- test mirato passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_workspace_storage`
  (`6 tests`, `OK`);
- test mirati di contorno passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_workspace_storage tests.test_workspace_resolver tests.test_memoria_diagnostic_cli`
  (`36 tests`, `OK`);
- test packaging passante:
  `.\.venv\Scripts\python.exe -m unittest tests.test_packaging`
  (`18 tests`, `OK`);
- suite completa passante:
  `.\.venv\Scripts\python.exe -m pytest`
  (`682 passed`);
- nessun driver pCloud implementato;
- nessuna chiamata cloud eseguita;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

## Prossimo incremento candidato

T33 è chiuso. La golden run a tre casi
`funding-demo-golden-3cases-v1-pipeline` e' ora il descriptor demo attivo, come
demo revisionabile e non pubblicabile. La prova asciutta della presentazione in
sei schermate e' completata e l'handoff di revisione umana e' pronto; il
prossimo sotto-incremento candidato e' la revisione umana effettiva del racconto
e dei blocchi narrativi, mantenendo separati coorte pilota, tre casi e
patrimonio disponibile e senza introdurre bando, importo, finanziatore o
pubblicazione.

Possibili candidati successivi, da non avviare in questa sessione:

- verifica live read-only T26 su una cartella pCloud esistente, solo con
  credenziali nel `.env` locale e autorizzazione esplicita;
- T27 scrittura diagnostica pCloud solo dopo esito soddisfacente del read-only
  e con cartella diagnostica remota autorizzata;
- implementazione del candidato Q2 selezionato, solo dopo validazione dello
  scope e con comportamento invariato.

## Traccia parallela qualita'

La roadmap tecnica ora include la traccia Q - Qualita' e refactor continuo.

Questa traccia puo' procedere in parallelo agli incrementi T solo per audit
modulari o micro-refactor behavior-preserving, con test mirati e stop condition
esplicita. Non autorizza refactor ampi o cambi di CLI, schemi, workflow o
pipeline senza decisione dedicata.

Discovery Q2 del 2026-08-29: dopo la chiusura del refactor sui duplicati
documentali è stato selezionato un solo candidato tecnico residuo, da validare
prima dell'implementazione: isolare `_pilot_package_status_and_action` da
`memoria-engine/code/caduti_fonti_report/document_analysis/mvp_pilot_summary.py`
in un helper puro dedicato. I test minimi sono
`tests.test_mvp_pilot_summary_rendering`, con casi per documenti assenti, link
mancanti, segnali da revisionare e stato pronto. Il candidato deve mantenere
invariati `status`, `next_action`, scorecard, payload, Markdown, CLI, schema e
workflow. La discovery è stata read-only; nessun codice runtime o dato esterno
è stato modificato.

## Evidenza T31

Preflight read-only del 2026-07-14:

- azione candidata selezionata per la demo:
  `research-feedback-action:7bdbb2060d955baa`;
- profilo collegato dal piano:
  `person:purocielo:andreoli-dino`;
- documento trigger:
  `legacy_csv:a4ac96061a2381b5`;
- valore/trigger:
  `ANDREOLI DINO`, da `intestazione_pdf`, con indizi collegati a nome,
  formazione, luoghi e date;
- fonti suggerite dall'azione:
  `storia_memoria_bo`, `partigiani_italia`;
- piano fonte-specifico gia' presente nel summary preview:
  `feedback-search-plan:a19b13e6e3cd8b0d`;
- stato del piano:
  `ready_for_review`, `execution_allowed=false`,
  `online_search_started=false`, `manual_review_required=true`;
- tentativi pianificati:
  `storia_memoria_bo` con `nome-cognome` e
  `testo-libero-nome-completo`; `partigiani_italia` con
  `cognome-nome-contains` e `solo-cognome-contains`;
- triage feedback attuale:
  `856` azioni pending, `0` accettate, quindi questa azione non e' ancora una
  decisione storica approvata;
- nessun outcome T31 trovato nella run canonica:
  restano presenti solo `research_feedback_actions_review_table` e
  `research_feedback_actions_review_summary`;
- nessun file del data root esterno modificato e nessuna ricerca avviata.

Avanzamento T31 repository-only del 2026-07-15:

- aggiunto in `memoria-engine` il builder preview-only
  `caduti_fonti_report.document_analysis.feedback_loop_outcome`;
- il builder registra un `FeedbackLoopOutcome` auditabile a partire da
  `FeedbackSearchPlan` e summary di triage storico, con stati ammessi
  `candidate_results`, `no_results`, `needs_manual_review` e
  `blocked_or_dynamic`;
- il loop viene marcato `closed_with_auditable_outcome` solo se l'azione
  risulta approvata per la demo da una decisione di triage `BUONA` o `DUBBIA`
  e l'esito e' registrabile; senza approvazione resta
  `pending_historian_approval`;
- l'artefatto produce una `search_memory_update_preview` collegata a profilo,
  action, piano, fonte, query/esito e run, ma mantiene
  `profile_write_allowed=false`, `claim_promotion_allowed=false`,
  `creates_verified_facts=false` e `applies_profile_patch=false`;
- coperti i casi sintetici `no_results`, mancanza di approvazione storica e
  `candidate_results` senza documento candidato;
- test mirati passanti:
  `.\.venv\Scripts\python.exe -m unittest tests.test_feedback_loop_outcome tests.test_feedback_search_plan tests.test_research_feedback_triage`
  (`13 tests`, `OK`);
- nessun file del data root esterno modificato, nessuna ricerca avviata,
  nessun nuovo claim promosso e nessuna patch applicata.

Chiusura T31 operativa del 2026-07-15:

- aggiunto il tool ripetibile
  `memoria-engine/tools/register_t31_demo_feedback_loop.py`;
- eseguito il tool sul data root autorizzato
  `P:\Comune\Me.Mo.Ri.a`, limitando le scritture agli artefatti preview/audit
  della run canonica;
- creata una tabella triage T31 ridotta alla singola azione
  `research-feedback-action:7bdbb2060d955baa`, marcata `BUONA` per la demo e
  audit-only;
- creato il piano fonte-specifico T31:
  `P:\Comune\Me.Mo.Ri.a\risultati\runs\prova-preview-profili-5-reviewed-01-pipeline\document_analysis\feedback_search_plan.t31-demo.json`;
- registrato l'esito:
  `P:\Comune\Me.Mo.Ri.a\risultati\runs\prova-preview-profili-5-reviewed-01-pipeline\historian_review\feedback_loop_outcome.t31-demo.json`;
- stato esito: `closed_with_auditable_outcome`;
- outcome: `needs_manual_review`, con `execution_mode=manual_review_session`;
- query/sessione: `nome-cognome; nom="Dino"; cog="Andreoli"` e
  `testo-libero-nome-completo; s="Dino Andreoli"`;
- il descrittore attivo
  `P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.json` punta ora agli
  artefatti T31 e contiene `t31_feedback_loop`;
- backup descrittore creato:
  `P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.before-t31-feedback-loop.json`;
- verifica read-only `memoria mvp demo --data-root "P:\Comune\Me.Mo.Ri.a"`
  conferma la presenza degli artefatti T31 e le safety flag:
  `applies_profile_patch=false`, `creates_canonical_verified_facts=false`,
  `modifies_canonical_profiles=false`;
- nessun claim promosso, nessuna patch applicata, nessun profilo canonico
  modificato, nessun dato reale copiato nei repository Git.

Nota storica: dopo T31 il prossimo passo era T32. T32 e' ora chiuso; T33 e'
l'incremento corrente.

## Motivazione rispetto alla roadmap

T12 ha seguito:

- roadmap master: stabilizzare la baseline post-migrazione prima di nuovi task
  funzionali;
- roadmap MVP: preparare una demo minima tracciabile senza trasformarla in
  pipeline massiva;
- roadmap tecnica: audit dei residui persona/seed prima di qualunque migrazione
  fisica o cambio runtime.

T13 ha ridotto il rischio residuo sui default legacy verso profili e CSV reali,
ma l'esperienza utente non deve regredire verso wrapper con path espliciti. Il
recupero T13b ristabilisce l'intento della CLI `memoria`: risolvere il data root
e offrire controlli read-only semplici. T14 ha proseguito la rimozione
controllata dei residui in `memoria-engine/ricerche` classificando
`llm_prompts`. T15 sposta i contratti LLM versionabili in `memoria-rules`
mantenendo comportamento invariato e fallback legacy controllato. T16 puo'
chiudere il ciclo rimuovendo o rendendo non operativo il residuo legacy
`llm_prompts`. I test CLI hanno poi evidenziato un gap: la CLI puo' mostrare lo
stato editoriale quando presente, ma i profili canonici attuali non espongono
ancora campi di stato scheda/profilo. T17 colma questo gap di contratto prima di
qualunque modifica ai dati reali. T18 ha completato il dry-run di
inizializzazione senza scrivere nel data root. Q1 ha individuato i moduli piu'
grandi e ha raccomandato un primo Q2 circoscritto sui parser Markdown di
`mvp_review_focus_table`, completato con comportamento invariato. I Q2
successivi hanno isolato il rendering diagnostico di `mvp_pilot_summary`, i
record manifest/log di `local_processing_runner`, il rendering MVP vault di
`export_obsidian_vault` e i parser PrimeFaces/tree di
`bundesarchiv_invenio_executor`, sempre con helper interni e test mirati. T19 ha
chiuso la pianificazione cross-platform: la direzione e' `memoria` Python come
superficie canonica futura, con PowerShell mantenuto per l'MVP finanziatori e
wrapper Linux futuro come facciata sottile. In assenza di una nuova decisione
funzionale esplicita, questa sessione prosegue con la traccia Q2 gia'
autorizzata, scegliendo un micro-refactor behavior-preserving su
`candidate_claims.py`, ultimo candidato rilevante rimasto dall'audit Q1. Il
micro-refactor ha isolato la diagnostica funnel claim in un helper puro,
mantenendo invariati output e workflow. Questa sessione completa lo stesso
confine Q2 su `candidate_claims.py` isolando la costruzione degli skipped claim,
seconda responsabilita' pura indicata dall'audit Q1.
Questa sessione prosegue la traccia Q2 con un micro-refactor altrettanto
limitato su `german_docs_downloader.py`, isolando solo il rendering Markdown del
manifest, gia' coperto dai test del downloader.
Questa sessione prosegue la stessa traccia Q2 su
`mvp_consolidated_review_ledger.py`, isolando solo il rendering Markdown del
ledger in un helper dedicato e mantenendo invariati consolidamento, CLI e output
osservabile.
Questa sessione prosegue la stessa traccia Q2 su `mvp_review_dashboard.py`,
isolando solo il rendering Markdown della dashboard in un helper dedicato e
mantenendo invariati build, CLI, JSON e output Markdown osservabile.
Questa sessione prosegue la stessa traccia Q2 su
`mvp_historical_review_targets.py`, isolando solo il rendering Markdown dei
target storici revisionabili in un helper dedicato e mantenendo invariati build,
lettura evidence store, CLI, JSON e output Markdown osservabile.
Questa sessione prosegue la stessa traccia Q2 su `mvp_review_session.py`,
isolando solo il rendering Markdown della sessione review in un helper dedicato
e mantenendo invariati build, focus review, template decisioni, CLI, JSON e
output Markdown osservabile.
Questa sessione prosegue la stessa traccia Q2 su `mvp_review_decisions.py`,
isolando solo il rendering Markdown del riepilogo decisioni in un helper
dedicato e mantenendo invariati validazione, sintesi sessione storici, CLI, JSON
e output Markdown osservabile.
Questa sessione prosegue la stessa traccia Q2 su `mvp_review_queue.py`,
isolando solo il rendering Markdown della review queue in un helper dedicato e
mantenendo invariati build queue, template decisioni, CLI, JSON e output
Markdown osservabile.
Questa sessione apre e chiude T20, primo bridge operativo read-only previsto da
T19: `memoria` Python espone ora `review discover/status/work` per orientarsi
sulle run e sulla worklist MVP senza sostituire i comandi PowerShell
decisionali usati per l'MVP finanziatori.
Questa sessione apre e chiude T21, secondo bridge operativo read-only previsto
da T19: `memoria` Python espone ora `consolidate discover/status` per
orientarsi sugli artefatti consolidati preview senza rigenerare ledger, scrivere
nello store o sostituire i comandi PowerShell preview usati per l'MVP
finanziatori.
Questa sessione apre e chiude T22, terzo bridge operativo read-only previsto da
T19: `memoria` Python espone ora `sources online/offline discover/status` per
orientarsi su registry fonti, sessione sources online e intake offline senza
avviare rete, download, OCR, pipeline o scritture nel data root.
Questa sessione apre e chiude T23: il workspace operativo viene riclassificato
come risorsa logica pluggable. `P:\Comune\Me.Mo.Ri.a` resta backend locale
compatibile per MVP e workflow validati, mentre pCloud diventa il primo backend
cloud candidato, da introdurre solo con incrementi read-only/mock prima di
qualunque scrittura o migrazione reale.
Questa sessione apre e chiude T24: il motore espone ora un contratto
`WorkspaceStorage` e un driver `LocalWorkspaceStorage`; `memoria doctor` usa il
driver local per le verifiche diagnostiche mantenendo invariato il comportamento
osservabile. pCloud resta in attesa della risoluzione del problema API aperto
con il supporto.
Questa sessione apre e chiude T25: il manifest workspace diventa
provider-aware, con provider attivo `local`, descrizione pCloud senza segreti e
resolver CLI aggiornato. Il backend pCloud resta non implementato e in hold
finche' l'accesso API non viene chiarito.
Questa sessione apre e chiude un Q2 behavior-preserving su `memoria_cli.py`:
la risoluzione data-root/manifest viene spostata in `workspace_resolver.py`,
riducendo la responsabilita' della CLI senza cambiare API pubblica, output o
workflow.
Questa sessione apre e chiude un Q2 test-only su `workspace_resolver`: i test
del resolver vengono isolati dal test della CLI diagnostica, migliorando la
tracciabilita' del confine introdotto senza toccare runtime o comportamento.
Questa sessione apre e chiude un Q2 test-only su `LocalWorkspaceStorage`:
rafforza la garanzia che il driver locale resti confinato al workspace root
anche quando riceve path assoluti, senza anticipare T26 o introdurre accessi
cloud.
Questa sessione apre e chiude un Q2 test-only su
`LocalWorkspaceStorage.list_dir`: rende esplicito nei test il contratto degli
entry directory locali, utile per mantenere stabile la diagnostica del workspace
e confrontare in futuro backend alternativi senza introdurre pCloud ora.
Questa sessione apre e chiude T26a, scelto esplicitamente come avanzamento MVP
non-cloud mentre T26 resta in hold: `memoria review decisions` rende visibile
dalla CLI Python lo stato delle decisioni umane review gia' registrate negli
artefatti preview, senza applicare nuove decisioni e senza spostare il workflow
decisionale PowerShell usato per la demo finanziatori.
Questa sessione apre e chiude T26b, secondo avanzamento MVP non-cloud:
`memoria mvp status` compone una vista unica e read-only del walkthrough demo
locale, rendendo provabile il percorso profili -> review -> decisioni ->
consolidamento -> fonti senza generare nuovi artefatti e senza attendere T26
pCloud.

## Vincoli

- Per workflow operativi sui dati reali, il perimetro massimo autorizzato e'
  `P:\Comune\Me.Mo.Ri.a` con le sue sotto-cartelle.
- Scrivere nel data root esterno solo quando serve all'incremento corrente
  documentato, riportando file toccati, validazioni e impatto.
- Non scrivere dati reali fuori da `P:\Comune\Me.Mo.Ri.a`.
- Non cancellare o sovrascrivere massivamente, modificare profili canonici,
  applicare patch o promuovere fatti canonici senza incremento dedicato,
  backup e audit trail.
- Non copiare dati reali nei repository Git.
- Non lanciare OCR.
- Non elaborare JSON-LD.
- Non generare schede.
- Non fare pipeline end-to-end.
- Non fare refactor ampio senza decisione nel decision log.
- Per refactor continuo usare `playbooks/09-continuous-refactor.md` e la traccia
  Q della roadmap tecnica.
- Eseguire un solo incremento piccolo e verificabile per sessione.

## Comandi di validazione

Per incrementi solo documentali:

```powershell
Get-Content memoria-bootstrap\docs\current-next-increment.md
Get-Content memoria-bootstrap\docs\roadmap\02-technical-roadmap.md
Get-Content memoria-bootstrap\docs\funding-demo-golden-path.md
Get-Content memoria-bootstrap\docs\funding-demo-t29-contract.md
Get-Content memoria-bootstrap\docs\decision-log.md
```

Per incrementi che modificano `memoria-engine`:

```powershell
cd memoria-engine
.\.venv\Scripts\python.exe -m pytest
```

Per incrementi mirati sui profili persona:

```powershell
cd memoria-engine
.\.venv\Scripts\python.exe -m unittest tests.test_packaging tests.test_person_profiles tests.test_profiles_runner tests.test_feedback_search_plan tests.test_mvp_document_intake_preflight
```

Per verifiche read-only della CLI:

```powershell
cd memoria-engine
$env:MEMORIA_DATA_ROOT = "P:\Comune\Me.Mo.Ri.a"
.\.venv\Scripts\memoria.exe data-root
.\.venv\Scripts\memoria.exe inventory
.\.venv\Scripts\memoria.exe doctor
.\.venv\Scripts\memoria.exe profiles status
.\.venv\Scripts\memoria.exe mvp demo
```

Per verifiche T31/T32 mirate:

```powershell
cd memoria-engine
.\.venv\Scripts\python.exe -m py_compile tools\register_t31_demo_feedback_loop.py
.\.venv\Scripts\python.exe -m unittest tests.test_feedback_loop_outcome tests.test_feedback_search_plan tests.test_research_feedback_triage tests.test_packaging
.\.venv\Scripts\memoria.exe mvp demo --data-root "P:\Comune\Me.Mo.Ri.a"
```

## Criteri di accettazione del prossimo incremento

- `memoria mvp demo` mostra la run canonica e tutti gli artefatti T30/T31
  presenti;
- i safety flag restano preview-only e non pubblicabili;
- CLI Python, wrapper PowerShell e guide non puntano a run diverse;
- i riferimenti operativi obsoleti, inclusi vecchi vincoli di autorizzazione
  non piu' coerenti con il decision log, sono allineati;
- il walkthrough 7-10 minuti e' verificato almeno in asciutto;
- il pacchetto repository distribuibile non contiene dati reali;
- il sidecar T30 resta dichiarato come ponte temporaneo preview-only da
  sostituire con il flusso standard, senza bloccare la prova interna.

## Aggiornamenti da fare a fine incremento

- Aggiornare questa sezione `Stato` quando l'incremento cambia o viene chiuso.
- Spostare il prossimo candidato nella sezione `Incremento corrente`.
- Registrare in `decision-log.md` solo le decisioni architetturali o
  metodologiche nuove.
- Aggiornare roadmap o playbook solo se cambia il processo operativo.
- Riportare nel riepilogo finale i file modificati e le validazioni eseguite.

Template verbale revisione umana T33 del 2026-08-26: creato memoria-bootstrap/docs/funding-demo-t33-human-review-response-template.md e collegato all'handoff. Il template raccoglie esito, blocchi narrativi, correzioni richieste e conferme di guardrail, ma non registra alcuna decisione reale, non approva la presentazione, non introduce bando/importo/finanziatore e non modifica artefatti canonici.

Preflight revisione umana T33 del 2026-08-28: creato memoria-bootstrap/docs/funding-demo-t33-human-review-preflight.md e collegato a handoff e template. Il preflight verifica materiali, sei blocchi narrativi, esiti ammessi e guardrail prima della revisione umana effettiva; non registra verdetti reali, non approva layout o pubblicazione, non introduce bando/importo/finanziatore e non modifica artefatti canonici.

Revisione umana effettiva T33 del 2026-08-28: Marco Fabbri (Author) ha approvato i sei blocchi narrativi e confermato i guardrail, con verdetto approved_for_layout. I blocchi Cinque storie e Limiti hanno ricevuto formulazioni aggiornate registrate nel verbale datato; il prossimo candidato e' allineare meccanicamente l'entrypoint ai due testi approvati, ripetere una breve prova asciutta e poi preparare il layout interno non pubblicabile. Il verdetto non autorizza pubblicazione, bando, importo, finanziatore o modifiche canoniche.
Allineamento entrypoint T33 del 2026-08-29: recepiti meccanicamente in `funding-demo-t33-presentation-entrypoint.md` i testi approvati dal verbale umano per i blocchi 3, Cinque storie, e 5, Limiti e non pubblicabilita'. La prova asciutta breve `funding-demo-t33-presentation-alignment-dry-run-2026-08-29.md` conferma coerenza narrativa e guardrail: presentazione non pubblicabile, nessun bando/importo/finanziatore, nessuna nuova fonte, nessuna scrittura nel data root esterno e nessuna modifica canonica. Il prossimo candidato e' preparare il layout interno non pubblicabile.

Semplificazione procedura agent Windows del 2026-08-29: rimossa la guida
dedicata e concentrate in `AGENTS.md` cinque regole essenziali su patch, retry,
escalation e JSON. La priorita' T33 e il prossimo candidato restano invariati.

Brief layout interno T33 del 2026-08-29: creato funding-demo-t33-internal-layout-brief.md con ordine delle sei schermate, composizione Andreoli e preflight. Il brief resta interno, revisionabile e non pubblicabile; non introduce dati reali, bando, importo, finanziatore o modifiche canoniche.

Verifica brief layout interno T33 del 2026-08-29: confermati collegamento dall'entrypoint, coerenza con la scaletta Andreoli e il verbale `approved_for_layout`, presenza dei testi approvati dei blocchi 3 e 5 e guardrail di non pubblicabilita'. Incremento chiuso senza dati reali, scritture nel data root esterno, approvazione di claim o modifiche canoniche.

Wireframe layout interno T33 del 2026-08-29: prodotto `funding-demo-t33-internal-layout-wireframe.md` con sei schermate, gerarchia testuale, composizione Andreoli a tre tracce, domanda aperta e checklist. L'artefatto e' una base interna di impaginazione, non una slide finale e non pubblicabile; verifiche JSON, riferimenti/guardrail e diff passate.

Q2 memoria-engine del 2026-08-29: isolata in `mvp_pilot_summary.py` la costruzione delle piste documentali revisionabili per profilo in un helper puro. Ordine, deduplicazione, filtri e output restano invariati; 16 test mirati e 3 test downstream della review queue passano. Nessun dato reale o data root esterno modificato.

Q2 memoria-engine del 2026-08-29: isolata in `mvp_pilot_summary.py` la diagnostica pura dei duplicati documentali, inclusa la priorita' della chiave di identita', il raggruppamento e i conteggi derivati. Payload, blocker, Markdown, CLI, schema e workflow restano invariati; nessun dato reale o data root esterno modificato.

T26 pCloud del 2026-08-29: verifica live read-only riuscita con provider `pcloud`, host `api.pcloud.com`, token configurato e modalita' `read_only`. La root `/` restituisce nessun contenuto e non ha `folderid` esplicito; nessuna scrittura cloud e' stata eseguita. Per completare T26 serve un path o `folderid` di una cartella remota esistente.
T26 pCloud HOLD del 2026-08-29: l'app `MemoriaStorage` risulta vincolata a `Specific app folder`; il campo `Folder access` e' disabilitato. Il supporto pCloud deve convertire l'app a `All folders` o fornire una nuova app equivalente. In attesa della risposta non si eseguono altre operazioni cloud.

Chiusura complessiva T33 del 2026-08-29: completati golden run, dossier, walkthrough,
diagramma evidenziale, scheda caso, roadmap uso fondi, checklist readiness,
revisione umana, allineamento narrativo, brief e wireframe del layout interno.
Il materiale resta revisionabile e non pubblicabile. Il prossimo incremento va
ricalcolato dalla roadmap; T26/pCloud resta separato e in HOLD.

Q2 memoria-engine del 2026-08-29: estratta la decisione pura di stato e prossima
azione del pacchetto pilota in `mvp_pilot_package_status.py`, mantenendo alias,
output, scorecard, payload, Markdown, CLI, schema e workflow invariati. Aggiunti
test mirati per documenti assenti, segnali da revisionare e stato pronto; 5 test
passano. Nessun dato reale o data root esterno modificato.

Q2 memoria-engine del 2026-08-29: estratta la decisione pura di readiness e
prossima azione del profilo pilota in `mvp_pilot_readiness.py`, mantenendo
status, payload, Markdown, CLI, schema e workflow invariati. Aggiunti test
mirati per documenti assenti, link mancanti, segnali da revisionare, claim
assenti e stato pronto; 17 test mirati e downstream passano. Nessun dato reale
o data root esterno modificato.

Selezione Q2 del 2026-08-29: il prossimo micro-incremento e' isolare la
costruzione della readiness per profilo in `mvp_pilot_profile_readiness.py`.
Il perimetro resta behavior-preserving, preview-only e limitato a codice,
test, planner e questa nota; nessun dato reale o data root esterno sara'
modificato.

Discovery fonti online del 2026-08-29: la cartella esterna autorizzata
`P:\Comune\Me.Mo.Ri.a\documenti_da_processare\fonti_online` contiene 30 file
(12 TXT, 3 JPG, 15 sidecar YAML), per circa 364 KB. I file effettivi sono nei
gruppi `storia_memoria_bo_excel`, `partigiani_italia` e `storia_memoria_bo`;
`atlante_stragi` e `fondazione_fossoli` risultano vuoti. I sidecar espongono
identificativi, titoli e URL; nessun OCR, download, import o modifica canonica
e' stato eseguito. Il primo lotto di intake resta da scegliere insieme.

Chiusura Q2 del 2026-08-29: `q2-pilot-profile-readiness-builder` ha estratto
la costruzione della readiness per profilo in un helper puro. I 7 test mirati,
la validazione JSON e il diff check sono passati; output, CLI, schema,
workflow e dati esterni sono rimasti invariati.

Intake operativo `intake-balboni-online-v1` del 2026-08-29: run locale e run
documentale completate nel data root esterno con 13 documenti, OCR/rete/import
store disabilitati. Prodotti 3 link candidati, 2 claim grezzi e 61 entita'; il
profilo canonico Balboni e' stato escluso per seed legacy. Nessuna modifica
canonica eseguita; la run resta da revisionare.

Priorità roadmap del 2026-08-29: su richiesta dell'utente, T34 diventa il
prossimo percorso operativo per ricostruire e migrare in modo controllato tutti
i 57 profili legacy. La priorità non autorizza ancora modifiche canoniche:
prima servono audit di copertura, candidati preview, revisione umana, mappa
vecchio→nuovo, dry-run, backup e audit di applicazione.

T34 fase 1 del 2026-08-29: audit read-only dell'indice profili e della cartella
`fonti_online` completato. Tutti i 57 profili risultano legacy; 5 hanno una
directory soggetto con documenti disponibili (Andreoli, Balboni, Bendini,
Guazzaloca e Pasciuti), mentre 52 non hanno copertura nella cartella esaminata.
Nessun candidato, profilo canonico o dato operativo è stato modificato.

T34 lotto 1 del 2026-08-29: per Balboni sono stati generati 2
`CandidateProfileUpdate` preview-only e `pending`, collegati a claim
documentali e al documento di Partigiani d'Italia. Entrambe le proposte sono
Revisione T34 lotto 1: l'utente conferma 36a Brigata Bianconcini Garibaldi;
si genera solo ProfilePatch preview con provenance, senza modifica canonica.
Applicazione Balboni completata dopo dry-run: una formazione aggiunta al profilo
canonico, backup e audit presenti nella run; nessun conflitto o salto.
T34 Andreoli: con il matching dei profili legacy e dei nomi invertiti, l'intake
circoscritto ha prodotto 1 link documento-persona e 18 `CandidateProfileUpdate`
pending, tutti collegati al documento `storia_memoria_bo:e12f29badf406b9d`.
Nessuna ProfilePatch o modifica canonica è stata eseguita.
Revisione Andreoli completata: l'utente ha confermato nascita, morte e
formazione. Il dry-run ha dato 3 operazioni applicabili; la patch è stata
applicata con backup e audit, senza conflitti né salti.
Bendini: intake circoscritto e linker legacy completati; generate 14
`CandidateProfileUpdate` pending con provenance. Le tre varianti della formazione
e i valori compositi legacy di nascita/morte richiedono revisione umana prima
di generare una ProfilePatch.
Bendini: registrate le tre conferme utente su nascita, morte e formazione;
generata la ProfilePatch preview e completato il dry-run con 3 operazioni
applicabili, 0 conflitti e 0 salti. L'applicazione canonica resta separata.
Bendini applicato: le tre decisioni confermate sono state scritte nel profilo
canonico con backup e audit; nessun conflitto o salto.
Guazzaloca: intake circoscritto e linker disambiguato completati; generate 11
proposte pending. Le proposte principali riguardano nascita, morte e formazione;
tre estrazioni spurie sulla formazione sono da escludere in revisione.
Guazzaloca: confermati dall'utente nascita, morte e formazione; generate le
decisioni e la ProfilePatch preview. Dry-run passato con 3 operazioni applicabili,
0 conflitti e 0 salti; applicazione canonica ancora separata.
Guazzaloca applicata: le tre decisioni confermate sono state scritte nel profilo
canonico con backup e audit; nessun conflitto o salto.
Decisione operativa T34: i prossimi profili saranno lavorati in lotti massimi di
20; intake e candidati saranno batch, mentre revisione, backup, audit e patch
resteranno separati e revisionabili per profilo.

Chiusura sessione 2026-08-30 - T34 lotto 2: la CLI `run_profiles_meta_search.ps1`
ha interrogato tutti i 20 profili legacy selezionati sulla fonte `Storia e
Memoria di Bologna`, con un run separato per profilo e acquisizione esplicita
abilitata. Esito: 16 risultati `ok`, 4 `no_results` (Panov Sergio, Sadavich
Carlo, Il Toscano, Bonfanti Adolfo), 0 documenti dettagliati acquisiti. I
risultati `ok` sono ricerche preliminari: diversi nomi legacy sono generici e
le pagine restituite non sono ancora associate con certezza alla persona. Per
questo non sono stati generati aggiornamenti candidati ne' applicate modifiche
canoniche. Il lotto resta aperto al gate di disambiguazione e revisione umana;
il seed legacy non viene cancellato o riscritto.

Lezioni operative T34 da riusare nei prossimi lotti:

- la CLI richiede l'ID completo del profilo, ad esempio
  `person:purocielo:panov-sergio`, non il solo slug;
- la ricerca live esplicita richiede `-ExecuteFirstPlannedAttempt`;
- `run_mvp_workspace_pipeline.ps1` non accetta `ResultsDir` e determina in
  autonomia la cartella `risultati`;
- i job PowerShell isolati non ereditano la directory corrente: usare percorsi
  assoluti per gli script;
- una ricerca `ok` non equivale a un documento acquisito: con nomi generici
  possono restare risultati ambigui e `SourceDocument=0`;
- le cartelle profilo devono esistere prima dell'acquisizione;
- l'esecuzione parallela va mantenuta separata per profilo, per preservare
  provenance, revisione e audit distinti.
T34 Andreoli: intake circoscritto completato, ma il documento risulta
`claim_allowed=false` e il link al profilo non è stato risolto; nessuna proposta
o modifica canonica viene generata prima della revisione manuale.
`formation.name` con azione `conflict_or_revision`; il profilo canonico resta
invariato e il lotto è fermo al gate di revisione umana.

Chiusura micro-incremento 2026-08-30 - T34 fix runner: il runner calcolava
`registry` come repository root quando riceveva
`memoria-sources/registry/camalanca_fonti.yaml`; questo attivava il fallback
legacy e lasciava i report con `SourceDocument=0`. Il calcolo ora riconosce il
registry condiviso e risolve `memoria-engine`, mantenendo attivi detail logic e
claim candidati. Verifica live su Bassi Giancarlo: 1 risultato, 1
`SourceDocument`, 11 claim candidati, 1 documento acquisito; tutto resta
`unreviewed` e non sono state applicate modifiche canoniche.

Prossimo passo candidato T34: rilanciare il lotto già definito di 20 profili
con il root corretto, conservando output e provenance separati per profilo; poi
triage umano dei candidati, senza `ProfilePatch` automatico.

Chiusura lotto T34-2 2026-08-30: rilancio completato in 20 run isolate con il
root corretto. Esito: 11 profili con `candidate_results`, 9 `no_results`, 20
SourceDocument di report (11 dettagli con claim e 9 riferimenti senza claim),
119 claim candidati totali e 20 artefatti acquisiti. Tutti i claim restano
`unreviewed`; nessuna ProfilePatch, fusione o modifica canonica è stata
eseguita.

Chiusura candidate preview T34-2 2026-08-30: generati 20 file separati
`CandidateProfileUpdate` dai report del lotto, con 119 proposte complessive e
6 anteprime `CandidateNewProfile`. Le proposte restano pending/unreviewed;
non è stato generato né applicato alcun `ProfilePatch`.

Inventario review T34-2: 91 proposte nel bucket `da_accettare_facilmente`, 16
`da_confrontare` e 12 `da_discutere`; tutte dispongono di document ID e URL.
I 12 conflitti includono date di nascita/morte discordanti, ordine o alias del
nome e appartenenze a brigate non equivalenti. Le 6 `CandidateNewProfile`
(persone menzionate nei documenti) restano soltanto suggerimenti da verificare.
Nessuna decisione `accepted` o `rejected` è stata registrata.

Revisione esplicita T34-2: su autorizzazione dell'utente sono state registrate
91 decisioni `accepted` per il solo bucket `da_accettare_facilmente`. Sono state
generate 20 `ProfilePatch` preview separate, con 36 operazioni complessive,
ma nessuna patch è stata applicata ai profili canonici. Restano da esaminare
16 proposte `da_confrontare`, 12 `da_discutere` e 6 `CandidateNewProfile`.

Primo caso non facile - Bonfanti Adolfo: il documento dettagliato conferma la
nascita del 17 settembre 1907, già presente nel profilo ma con una nota di
incertezza; la morte è invece 14 ottobre 1944 nella fonte contro 12 ottobre
1944 nel profilo legacy. Proposta: accettare soltanto la normalizzazione della
data di nascita e mantenere la data di morte come conflitto da confrontare,
senza applicare patch.

Decisioni review T34-3: accettate esplicitamente le precisazioni della morte
per Mazzanti Ivo (`11 ottobre 1944`, mantenendo il luogo legacy) e Minozzi
Sergio (`20 ottobre 1944, Bologna`). Le rispettive ProfilePatch restano
preview-only. Mereu Antonio e Poletti Livio restano pending per conflitto di
data.

Revisione facile T34-3: accettate 109 proposte `da_accettare_facilmente` con
decisioni `user-explicit`. Generate 20 `ProfilePatch` preview separate con 45
operazioni complessive; nessuna patch è stata applicata. Restano 17 proposte
`da_confrontare`, 18 `da_discutere` e 17 `CandidateNewProfile`.

Chiusura lotto T34-3 2026-08-30: processati 20 profili in run isolate sulla
fonte `storia_memoria_bo`. Esito: 14 `candidate_results`, 6 `no_results`, 20
documenti acquisiti, 144 `CandidateProfileUpdate` e 17 `CandidateNewProfile`
preview. Tutti i candidati restano `pending/unreviewed`; nessuna ProfilePatch o
modifica canonica è stata applicata.
Chiusura lotto finale T34-4: processati i 13 profili residui in run isolate.
Generate 108 CandidateProfileUpdate e 15 CandidateNewProfile preview, distribuiti in 78 proposte facili, 11 da confrontare e 19 da discutere. Le decisioni facili sono state registrate con revisore user-explicit e hanno prodotto 30 operazioni di ProfilePatch preview; tutto resta pending/unreviewed e nessuna patch o modifica canonica e stata applicata.

Coda decisionale T34-4: i 11 casi `da_confrontare` sono compatibilita' di data
con luogo o contesto gia' presente nel legacy; la regola operativa proposta e'
preservare il valore completo, senza sostituirlo con la sola data. I 19 casi
`da_discutere` includono date discordanti, alias e appartenenze; nessuna decisione
e' stata registrata per questi casi e i 15 CandidateNewProfile restano sospesi.

Decisione T34-4 sui confronti: confermata dall'utente la preservazione del valore
legacy completo per tutti gli 11 casi compatibili. Registrate 11 decisioni
`accepted` con `target_value` uguale al valore corrente e generate le rispettive
ProfilePatch preview; nessuna modifica canonica applicata.

Coda T34-4 dei casi da discutere: 6 alias/nominativi aggiuntivi, 6 appartenenze
o funzioni di brigata e 7 date non conciliabili o insufficientemente dettagliate.
Gli alias possono essere valutati come aggiunta mantenendo il nome canonico; le
appartenenze richiedono scelta tra integrazione e mantenimento; le date richiedono
conferma puntuale. Nessuna decisione e' stata registrata in questa fase.

Confronto T34-4: i 6 alias hanno confidenza 0.95 e citazione diretta; le 6
appartenenze hanno confidenza 0.8 ma in alcuni casi competono con ruolo o brigata
gia' presenti; le 7 date hanno confidenza 0.9, con 4 valori legacy assenti o
incompleti e 3 conflitti espliciti (Ungania nascita, Ungania morte, Vignuzzi morte).
Il confronto non ha promosso alcun candidato a fatto canonico.

Decisione alias T34-4: accettati i 6 nominativi aggiuntivi come alias con
operazione `add` su `/identity/aliases/-`; il nome canonico legacy resta invariato.
Generate sei ProfilePatch preview separate, senza applicazione canonica.

Confronto appartenenze T34-4: Serotti, Toni e Villa ripetono la 36a Brigata gia'
presente nel legacy e non giustificano una sostituzione. Proni aggiunge una
funzione diversa (vice comandante rispetto a motorista); Vignuzzi aggiunge la
funzione di ispettore di battaglione; Terzi presenta il conflitto 66a Jacchia
contro 36a Brigata. Nessuna decisione e' stata registrata per questi sei casi.

Decisione ruoli T34-4: accettate le aggiunte per Proni (vice comandante di
compagnia) e Vignuzzi (ispettore di battaglione), con operazioni additive su
`/formations/-`. I valori legacy restano invariati; Serotti, Toni, Villa e Terzi
restano senza decisione.

Decisione duplicati T34-4: per Serotti, Toni e Villa registrata la scelta
`rejected`/nessuna modifica, poiche' la 36a Brigata e' gia' presente nei valori
legacy. Le preview risultano prive di operazioni; Terzi resta pending per il
conflitto tra 66a Jacchia e 36a Brigata.

Riapertura date T34-4: cinque casi sono candidati a integrazione preservando il
contesto legacy: Serotti nascita (valore legacy illeggibile), Saba morte (giorno
non reperito), Soldati morte (data da aggiungere mantenendo il luogo), Ungania
morte (data non reperita) e Villa morte (dettaglio cronologico non reperito).
Restano due conflitti da non risolvere automaticamente: Ungania nascita
(`21 giugno 1920` contro `1 marzo 1925`) e Vignuzzi morte (`12 dicembre 1944`
contro `ottobre 1944, Brisighella`).

Decisione date T34-4: confermati i cinque casi integrativi. Generate cinque
ProfilePatch preview con date accettate; per Soldati il target conserva anche
`Fornazzano/Casola Valsenio`. Ungania nascita e Vignuzzi morte restano pending.

Confronto conflitti duri T34-4: Ungania nascita propone `21 giugno 1920` con
confidenza 0.9 contro `1 marzo 1925, Palazzuolo sul Senio` proveniente da fonte
biografica derivata. Vignuzzi morte propone `12 dicembre 1944` con confidenza
0.9 contro `ottobre 1944, Brisighella` nel legacy. In entrambi i casi la scelta
richiede esplicita sostituzione, mantenimento oppure registrazione del conflitto;
nessuna patch e' stata generata.

Decisione conflitti duri T34-4: l'utente ha scelto la fonte per entrambi i casi.
Generate due ProfilePatch preview con sostituzione delle date legacy; le fonti,
i claim e le decisioni restano tracciati e nessuna modifica canonica e' stata
applicata.

Inventario residui T34: restano 27 CandidateProfileUpdate pending nel lotto 2,
33 nel lotto 3 e 1 nel lotto 4 (Terzi, appartenenza 66a/36a). Nel lotto 2 la
coda comprende 15 confronti di date e 12 casi da discutere; nel lotto 3 15
confronti di date e 18 casi da discutere. Restano inoltre 38 CandidateNewProfile
senza decisione. Il prossimo lavoro deve procedere per coda di revisione, senza
applicare patch canoniche.

Stato migrazione T34 salvato a fine sessione 2026-08-30: i 57 profili legacy
sono stati sottoposti a intake/ricerca in lotti da massimo 20. Sono stati
prodotti 371 `CandidateProfileUpdate` e 38 `CandidateNewProfile`. Le decisioni
registrate sono 307 `accepted` e 3 `rejected` senza modifica; restano 61 update
pending e 38 nuovi profili da valutare. Le patch preview generate sono auditabili
per run e profilo, ma nessuna modifica canonica e' stata applicata.

Decisioni di questa sessione: alias aggiunti in modo non sostitutivo; ruoli
aggiuntivi separati dai valori legacy; duplicati chiusi senza operazioni; cinque
date integrate preservando il contesto; due conflitti di data risolti a favore
della fonte esplicita. Resta pending il conflitto di Terzi tra 66a Jacchia e
36a Brigata. Prima della pubblicazione restano revisione dei residui, decisione
sui nuovi profili, backup, dry-run, audit e applicazione esplicita delle patch.
migrazione T34 chiusa in preview-only 2026-08-31: tutte le decisioni della
worklist sono state classificate. Generati i registri finali e una raccolta di
10 operazioni `ProfilePatch` preview; restano 2 conflitti `needs_review`
(Brini Adelmo e Bagni Alfonso). Nessuna modifica canonica o pubblicazione e'
stata eseguita.
## Nota roadmap 2026-09-17 - intake immagini e OCR strutturato

Sono stati consolidati nella roadmap tecnica i requisiti post-MVP per un
workflow CLI Python end-to-end: discovery/intake idempotente, OCR per lotto,
trascrizione Markdown strutturata con provenance di pagina/regione, trattamento
distinto di tabelle, diagrammi e cartine, quindi candidati per review e possibile
arricchimento dei profili. L'OCR e i report Markdown attuali non ricostruiscono
ancora semanticamente tabelle o mappe. Restano obbligatori incertezza esplicita,
revisione umana e preview-only: nessuna promozione automatica o modifica canonica.

Riferimento: `memoria-bootstrap/docs/roadmap/02-technical-roadmap.md`, sezione
"Post-MVP - Intake immagini, OCR strutturato e collegamento ai profili".
L'implementazione va selezionata come un singolo micro-incremento successivo;
questo aggiornamento registra requisiti, non introduce capacità runtime.

## Nota di sessione 2026-09-17 - intake immagini CLI preview-first

Implementato `memoria documents register --root ... --source-id ...
--archival-reference ...`: la modalità predefinita scansiona ricorsivamente le
immagini supportate e mostra cosa registrerebbe senza scrivere file. Solo
`--apply` crea i sidecar mancanti; quelli già presenti sono saltati e gli
originali restano invariati. I test coprono preview read-only, applicazione,
input vuoto/inesistente e rerun idempotente (28 test mirati passati). Questo
passo non esegue OCR: il prossimo incremento dovrà collegare il processamento
OCR alla CLI, mantenendo output e limiti dichiarati nella roadmap.

## Nota di sessione 2026-09-17 - OCR batch dalla CLI

Implementato `memoria documents process --root ... --output-dir ...`: senza
`--apply` il comando mostra in sola lettura immagini registrate, output OCR
attesi e motivi di salto, senza avviare Tesseract o scrivere file. Con `--apply`
delega al runner OCR batch locale esistente e riporta risultati o errori per
documento. I test offline coprono preview, delega esplicita e root inesistente;
non sono stati modificati runner, dipendenze, profili, claim o dati esterni.

## Integrazione requisiti roadmap 2026-09-17 - Markdown con layout di pagina

Il deliverable futuro non è limitato a OCR o testo estratto: per ogni immagine
o pagina dovrà essere prodotto un Markdown che ricostruisce in modo
semplificato pagine, blocchi, titoli, paragrafi, colonne/ordine di lettura,
liste, didascalie e tabelle quando rilevabili, con riferimenti alle regioni
originali. Strutture inferite e incertezze vanno marcate; il testo illeggibile
non va inventato. La ricostruzione della pagina non interpreta mappe né la
semantica dei simboli.

La roadmap richiede inoltre una valutazione comparativa di pipeline OCR/layout
e LLM locali, anche multimodali, come opzioni senza selezionare ora modello o
stack. Le opzioni locali dovranno poter operare offline, tutelare la privacy e
registrare modello/versione/configurazione, provenance e dati per la
riproducibilità. Il confronto considera fedeltà del layout, copertura delle
regioni, tabelle, qualità, costo/risorse e revisione umana; i criteri offline
includono fixture con scansioni multi-colonna, header/footer, tabelle, layout
misto e testo degradato, con Markdown atteso. È un aggiornamento di requisiti:
nessun benchmark o cambiamento runtime è stato eseguito.

## Nota di sessione 2026-09-17 - evidenze layout line-level OCR

Completato `ocr-line-layout-evidence-v1`: `ProcessedDocumentText` conserva in
`ocr_layout_lines` le righe estratte dal TSV Tesseract, con ID stabili di riga,
pagina e regione, testo, coordinate, confidence media e `review_status:
unreviewed`. I candidati di nota e riferimento restano output separati e
collegano la riga/regione che li ha originati. TSV assente o fallito produce una
lista vuota e mantiene i metadati OCR compatibili.

Correzione quality gate in corso: le righe e i candidati riportano anche
`source_document_id`; `read_order` è marcato `inferred` con base
`page_top_then_left_then_tsv_hierarchy`, quindi non dichiara un ordine di lettura
verificato né una struttura semantica. La suite OCR e la compilazione passano;
il planner resta `in_progress` fino al secondo gate indipendente.

## Nota di sessione 2026-09-17 - export Markdown OCR per pagina

Completato `ocr-page-markdown-export-v1`: `memoria documents markdown --root
... --output-dir ...` mostra i file candidati in preview read-only e scrive
solo con `--apply`. L'export crea un file per pagina nel percorso sanificato
`source_document_id/page_id.md`, conserva documento e file sorgente, motore,
lingua, regione, bounding box, confidence, revisione e ordine inferito con la
sua base. Il testo OCR resta letterale in fence sicure e non viene interpretato
come Markdown, titolo, tabella o claim. JSON non validi, layout vuoti,
collisioni e output esistenti sono riportati per documento senza sovrascrittura.

Correzione quality gate: la scrittura in apply usa creazione esclusiva. Se un
file compare tra il preflight e l'apertura, l'export lo segnala come esistente e
ne conserva il contenuto; il planner resta in attesa del secondo gate.

## Nota di sessione 2026-09-17 - quality gate OCR e retry limitati

Completato `ocr-quality-gated-retry-v1`: il runner controlla testo e TSV prima
di registrare `ProcessedDocumentText`. Un candidato degradato puo' attivare al
massimo un PSM alternativo e una derivata temporanea preprocessata con il PSM
piu' promettente. Se nessun candidato passa, restituisce un errore prima della
scrittura e conserva gli output esistenti. Il payload scelto registra una sintesi
di `ocr_fallback_attempts`; il Markdown salta documenti gia' rifiutati e righe
senza testo alfanumerico. Nel pilot le soglie sono: almeno 2 token alfanumerici,
una riga TSV alfanumerica, confidence media >= 35 e quota low-confidence <= 75%.
Sono euristiche tecniche, non giudizi archivistici: vanno calibrate con fixture
di scansioni rappresentative prima di fissarle.
Il gate decide soltanto la registrazione del JSON OCR `ProcessedDocumentText`;
un `*.metadata.json` separato conserva metadati indipendenti e non costituisce
un output OCR vuoto.

## Nota di sessione 2026-09-17 - valutazione Qwen locale per OCR

Inserita in roadmap una valutazione dedicata di Qwen3-VL 8B locale e delle
varianti `instruct`/`thinking`, senza selezione preventiva dello stack. Il pilot
con `qwen3-vl:8b` ha saturato il context 4096 sull'immagine intera ad alta
risoluzione; con crop ridotto e context piu' ampio il budget e' stato comunque
consumato dai token di thinking e la risposta finale e' rimasta vuota o
incompleta. Prossimo lavoro candidato: benchmark offline contro Tesseract su
fixture con riferimento, testo degradato e tabella/layout misto; valutare
prompt letterali nella lingua sorgente, budget e modalita' thinking,
dimensionamento/crop/tiling, accuratezza, copertura, completezza,
non-invenzione, struttura e risorse/latency CPU-GPU. Registrare tag/digest,
versione/configurazione Ollama, hash del prompt e trasformazioni per rendere i
risultati riproducibili.

## Debito tecnico CLI - dispatcher PowerShell duplicato

La roadmap tecnica registra come debito la coesistenza della CLI Python
installabile `memoria` e dell'implementazione autonoma `scripts/memoria.ps1`,
che non inoltra tutti i comandi. La CLI Python deve diventare l'unica autorita'
dei comandi. Dopo aver inventariato e migrato i comportamenti PowerShell mancanti
e verificato la parita' con test, l'implementazione autonoma PowerShell va
rimossa immediatamente; l'eventuale `.ps1` residuo e' soltanto un launcher
sottile che inoltra ogni argomento alla CLI Python. Nessun periodo di doppia
implementazione e' ammesso.

## Nota di sessione 2026-09-19 - preflight campione OCR bloccato

Preflight eseguito solo sui nomi nella cartella
`P:\Comune\Me.Mo.Ri.a\documenti_da_processare\foto\T314 R1275\test`:
risultano due TIFF e due sidecar `.document.yaml`. Nessuna scansione e' stata
aperta o elaborata e nessun contenuto dei sidecar e' stato inferito. Non e'
stata individuata una trascrizione umana verificata; prima di proseguire e'
stato chiesto all'utente di indicare il file o percorso del riferimento umano.

## Nota di sessione 2026-09-19 - run Tesseract su due immagini

Su chiarimento dell'utente, la trascrizione umana non e' un prerequisito per la
revisione qualitativa degli output. Run batch completato con Tesseract 5.5.3,
lingua `ita`: 2 immagini processate, 0 errori. Report `ocr_batch_report.json`,
`ocr_batch_report.md` e log `ocr_batch.log` sono esclusivamente in
`C:\Users\info\AppData\Local\Temp\memoria-ocr-review-20260919`.

Entrambi gli output hanno `ocr_quality_status=low_confidence`. `00028`: 425
caratteri, 65 parole, confidence 62.80 e 22 parole low-confidence; propone
etichette tedesche ma contiene caratteri corrotti. `00026`: 3.111 caratteri,
1.002 parole, confidence 36.99 e 691 parole low-confidence; il testo e' quasi
tutto rumore. Per `00026` i retry default e PSM12 sono stati rifiutati;
`temporary_preprocessed` PSM12 e' stato selezionato ma resta `low_confidence`.
Il gate `accepted` nel report non indica qualita' attendibile. Tesseract ha
solo `eng`, `ita`, `ita_old` e `osd`, non `deu`. Originali e sidecar sono
rimasti intatti; nessun output e' stato scritto su `P:`. Non sono stati usati
LLM o claim, non sono state calcolate metriche di accuratezza e non sono stati
eseguiti test. Prossimo passo: review condivisa degli output; valutare in
seguito OCR con modello multilingue senza pre-caricare un'implementazione.

## Nota di sessione 2026-09-19 - confronto Tesseract deu e PP-OCRv5

Tesseract 5.5.3 e' stato eseguito con `deu`, OEM1, PSM6 e `tessdata-dir` sotto
Temp. Il runner quality-gated ha riportato 0 processati e 2 errori dopo 3
retry, per `no_alphanumeric_tsv_lines`, bassa confidence e low-confidence
diffusa. I raw text sono comunque disponibili in
`%TEMP%\memoria-ocr-review-20260919-tesseract-deu\raw\T314-1275-00026.txt`
e `...00028.txt`: `00028` ha righe tedesche leggibili, `00026` e' rumoroso.

PP-OCRv5 e' stato eseguito su CPU con MKLDNN=false, detector mobile,
recognition Latin e auto-resize del lato massimo da 6192 a 4000. `00026`:
49 righe, 2289 caratteri, score medio 0.723182, 48.646 s. `00028`: 59 righe,
531 caratteri, score medio 0.843398, 29.299 s. Il report
`%TEMP%\memoria-ocr-review-20260919-ppocrv5\ppocrv5_report.json` conserva testi,
score per riga, hash delle immagini e hash del manifest dei pesi.

Il setup dell'adapter ha richiesto di correggere il nome interno del modello:
`inference.yml` non corrispondeva al nome della directory. Il rilancio e'
riuscito senza download. Gli output sono candidati per revisione e non misurano
accuratezza. Originali e sidecar sono rimasti intatti; nessuna modifica runtime,
claim o test. Prossimo passo: review condivisa dei due engine; valutare in
seguito OCR multilingue senza pre-caricare un'implementazione.

## Nota di sessione 2026-09-19 - asset OCR in percorsi persistenti

Installati sotto `C:\Users\info\AppData\Local\MeMoRiA\ocr-assets\` il
detector PP-OCRv5 e i recognizer Latin, English ed East Slavic come directory
modello dirette. La directory `tessdata` contiene `deu`, `eng`, `ita`,
`ita_old`, `osd` e `rus`. `TESSDATA_PREFIX` e' stato persistito per l'utente
con `setx` e verificato; `tesseract --list-langs` elenca tutte e sei le lingue.
Gli hash SHA-256 sorgente/destinazione coincidono per i quattro modelli
PP-OCRv5 e i traineddata staged.

Program Files ha negato la scrittura, quindi l'installazione e' stata completata
nel percorso per-utente senza privilegi amministrativi. Dopo la rimozione del
venv temporaneo, `memoria-engine/.venv` continua a importare Paddle 3.3.0 e
PaddleOCR 3.7.0. Rimosse da Temp solo `memoria-ppocr-v5-20260919` (venv, cache
e modelli duplicati) e `tesseract-5.5.3-language-data`; le cartelle Temp con i
report OCR sono rimaste. Non e' stato scaricato nulla e non sono state aggiunte
dipendenze runtime o riportati testi OCR reali.

## Nota di sessione 2026-09-19 - review geometrica OCR affiancata

Tesseract 5.5.3 `deu` ha usato gli asset persistenti e prodotto TSV/hOCR con
token, bounding box e confidence. PP-OCRv5 ha usato i modelli persistenti; il
report JSON e' in
`%TEMP%\memoria-ocr-review-20260919-persistent-layout\ppocrv5\ppocrv5_layout_report.json`.
Lato massimo ridimensionato da 6192 a 4000. `00026`: 49 linee, score medio
0.723182, 46.681 s; output confuso con box larghi e inclinati. `00028`: 59
linee, score medio 0.843398, 28.012 s; etichette circa tra x=694 e 1622 e
valori tra x=2296 e 2816 in fasce successive.

Senza reference umana validata non e' stata misurata accuratezza. I bounding
box OCR non equivalgono a celle tabellari e non preservano gli stili tipografici.
Nessun nuovo modello o test e' stato eseguito; immagini e sidecar sono intatti.

## Nota di sessione 2026-09-19 - pipeline OCR/layout e parsing documentale

Aggiornata la sezione roadmap con tre candidati di confronto offline, senza
selezione: OCR con geometria/layout ed eventuale LLM per formattazione o
correzioni; conversione documentale VLM diretta; parsing end-to-end PP-StructureV3
o Docling. Ogni proposta formattata/corretta deve restare collegata all'OCR
grezzo e alla provenance di token/regione, confidence, motore/modello e
trasformazioni; incertezza esplicita e nessun completamento senza evidenza.
Richieste metriche distinte per accuratezza/coverage, celle/reading order,
invenzioni, formattazione e risorse/latency, disaggregate per lingua e difficolta'
su fixture con reference umana. Specificato che i bbox non attribuiscono
semantica alle celle o recuperano lo stile tipografico; Markdown/Word sono
derivati, non trascrizioni archivistiche verificate. Aggiunti riferimenti alle
documentazioni upstream ufficiali PaddleOCR PP-StructureV3 e Docling senza claim
su qualita' o lingue. Nessun runtime o test applicativo modificato/eseguito.

## Nota di sessione 2026-09-19 - confronto PP-StructureV3 e Docling su 00028

Confronto completato su `T314-1275-00028.tif` (SHA-256
`661d6b0728033fa0526dcb83b9f4451b237a5fe52d986fc9d7a4f62d1779cab8`). Output
permanenti sotto
`C:\Users\info\AppData\Local\MeMoRiA\ocr-review\T314-1275-00028-structure-compare`:
Docling `docling_native.json/.md`; PP-StructureV3
`T314-1275-00028-longedge-2400_0_res.json/.md` e la derivata
`T314-1275-00028-longedge-2400.tif` (1408x2400); sintesi `comparison.md` e
provenance per engine nelle rispettive cartelle.

Docling ha rilevato una tabella 1x1 usando OCR `tesseract-cli` in lingua `deu`
in circa 75 secondi. PP-StructureV3 ha restituito 45 regioni di testo OCR e 2
blocchi di layout con MKL-DNN disabilitato; ha rilevato titolo/corpo e dot
leaders, ma nessuna griglia di celle, con corruzioni di umlaut/caratteri
sostitutivi. Il run a piena risoluzione ha incontrato un bug OneDNN; il risultato
PP riportato usa la derivata ridimensionata. Non e' disponibile una reference
umana, quindi non e' stata dichiarata accuratezza. Originale e sidecar intatti.

## Nota di sessione 2026-09-19 - pilot OCR + LLM locale su 00028

La roadmap ora formalizza il flusso OCR/layout -> pacchetto di evidenze -> LLM
locale -> proposta preview-only tracciabile. Pilot eseguito sul pacchetto
persistente di 00028 con `qwen2.5-coder:1.5b` via Ollama locale, senza download
né servizi remoti. Due risposte estese sono state troncate; la richiesta
compatta ha restituito JSON valido con tutti i 45 ID delle regioni, ciascuno
presente una volta. La struttura proposta è però debole: un solo ID è marcato
heading e i restanti 44 sono raggruppati in un unico paragraph; non ricostruisce
le sezioni né la tabella. Nessuna correzione OCR, accuratezza dichiarata o
test applicativo. Input, risposta grezza, proposta e verifica sono in
`%LOCALAPPDATA%\MeMoRiA\ocr-review\T314-1275-00028-hybrid-reconstruction`.
Audit del percorso sorgente: in `P:\Comune\Me.Mo.Ri.a\documenti_da_processare\foto\T314 R1275\test`
esiste `markdown\test-images-661d6b0728033fa0\tesseract-page-1.md`, output
Tesseract `deu` con stato `unreviewed` e timestamp 2026-09-17; non e' il run GPU.
La variante `documenti\_da\_processare` non esiste e nel percorso verificato
non risultano nuovi artefatti GPU. Nessun output e' attribuito a quel run.
Prossimo passo candidato: rivedere il risultato e restringere il task strutturale
per righe/colonne usando le coordinate OCR come evidenza, poi confrontare la
proposta con l'immagine senza richiedere una trascrizione umana preventiva.

## Chiusura review OCR 00598 e audit soglia T41 - 2026-10-14

Ripetuta la sequenza completa senza rilanciare OCR: identita' TIFF/hash e output
persistenti verificati; pagina intera e crop confrontati con mappa regioni, PP-OCR,
Tesseract e candidata Markdown; copertura PP-OCR 54/54 e nessun testo stampato
visibile non rappresentato. Il confronto lessicale sulla candidata esatta usa
Hunspell tedesco e glossario versionato: 35 forme uniche in 42 occorrenze sono
state classificate per forma e regione. Sono alert diagnostici (abbreviazioni,
identificatori, forme storiche/tecniche e spezzature di riga), non 35 decisioni
manuali. La verifica immagine ha sostenuto tre correzioni nella candidata:
`HvBl.` -> `HVBl.`, `Kf.-techn.D-Vorschriften` ->
`Kf.-techn. D-Vorschriften` e `Mot/Gruppe` -> `Mot./Gruppe`. Dubbi residui e
decisioni da chiedere: zero.
La candidata resta `unverified_model_assisted`; questa review non crea una nuova
reference umana.

Audit T41: esistono quattro reference verificate (00150, 00415, 00598, 00750).
Non si fissa una soglia: il manifest attuale non stratifica per leggibilita',
lingua e layout; il gold inventory e' obsoleto; le metriche PP-OCR 00150 vanno
prese dal report reconciled (coverage 0.921320, non 0.215736); il confronto
Tesseract 00150 va ricalcolato prima di usarlo quantitativamente; 00750 non e'
strutturalmente eleggibile. Le candidate 00007, 00312 e 01000 non sono reference
complete; 00024 e' fuori manifest senza split, quindi non si conteggiano come
gold. I due holdout 00072/00900 restano esclusi dal tuning. Prossimo passo: audit
e completamento delle reference di calibrazione mancanti, stratificazione esplicita,
metriche riconciliate e holdout protetto prima di proporre una soglia. Il comando
unico `memoria documents ocr-review` e' stato aggiunto alla roadmap soltanto;
nessuna implementazione CLI in questo incremento.

## Review visuale T41 00312 - 2026-10-15

Completata la comparazione della candidata con il TIFF intero, i crop mirati,
PP-OCRv5, Tesseract `deu` e l'audit umano parziale. Nessun OCR e' stato rilanciato.
La candidata corregge `10.Armee` in `1o.Armee`, rispettando la lettura letterale
gia' confermata dall'utente nell'item H01. `Jmola` e' mantenuto con la J visibile.
Il preview umano derivato non viene trattato come riferimento completo.

Restano **2 decisioni visive raggruppate** per l'utente: (1) la data della riga
Korps-Auffangstelle Jmola, `15.10.1944` in PP-OCRv5 contro `16.10.1944` in
Tesseract e nella candidata; il `14.10.1944` del precedente derivato non e'
supportato da una decisione nell'audit; (2) la parola sovrastampata nel titolo
sulla disciplina (`Diiziplin` in PP-OCRv5, `Däsziplin` in Tesseract,
`Disziplin` nella candidata). Regione/data:
`ocr-region-1a50734caace18e3b4f3791f`, bbox `[412,3627,805,3697]`; regione/parola:
`ocr-region-d507654851d4cd65ced0e9f6`, bbox `[891,2708,3170,2803]`.

Il lessico Hunspell `de_DE-frami-modern` e' stato rigenerato sulle 121 forme
della candidata aggiornata: 40 forme restano `not_found`. Sono alert diagnostici,
non 40 richieste di revisione; non sono conteggiati come dubbi visivi. Candidata,
sidecar lessicale e report page-level sono salvati nel runtime esterno in
`t41-00312-ocr-structure-20261003/` con data `20261015`. Il report conserva gli
hash degli input e degli output e classifica i due dubbi sopra.

Esito: `00312` resta `unverified_model_assisted`, non e' promossa a reference e
non entra nel calcolo di soglia. Le date non confermate non vanno attribuite alle
righe e la relocation a Vedrana resta senza data. T41 continua a non avere
campione sufficiente per fissare una soglia automatica; prossimo passo immediato:
risolvere i due dubbi e confermare la copertura testuale completa della candidata.

### Correzione dell'esito 00312 dopo allineamento del crop - 2026-10-15

La prima lettura del crop aveva usato il ritaglio della riga Bologna per
attribuire la data alla riga Jmola. Verificata la fascia orizzontale completa
`[350,3430,3100,3950]`: `14.10.1944` e' sulla stessa riga di `Stabsbefehl Nr.
16`; `16.10.1944` e' sulla stessa riga di `Wochenmeldung der Korps-Auffangstelle
Jmola`. La candidata resta quindi `16.10.1944`. PP-OCRv5 aveva riconosciuto la
data Jmola come `15.10.1944` e la struttura derivata aveva accoppiato `14.10`
alla riga Jmola; il testo Tesseract e l'allineamento visivo confermano `16.10`.

Il triage esatto della candidata e' ora collegato a ogni forma Hunspell non
trovata: 40 forme uniche, 68 occorrenze, zero forme senza locator; i locatori
sono `source_region_ids` quando il raggruppamento coincide e coordinate TSV
Tesseract quando il raggruppamento PP-OCR disallinea le righe. Le date numeriche,
sigle, abbreviazioni, nomi propri, composti di dominio e punteggiatura sono
classificati come alert lessicali attesi, non come dubbi manuali.

Esito aggiornato: delle due ambiguita' riportate inizialmente resta un solo dubbio
visivo, la parola sovrastampata nel titolo dell'8.10 (`Disziplin` candidata;
letture OCR discordanti). La pagina resta non verificata e non e' ancora usata
per la calibrazione. Per promuovere la candidata a reference serve la decisione
sulla parola e la conferma page-level del resto della trascrizione.

### Decisione utente e chiusura review 00312 - 2026-10-15

L'utente accetta `Disziplin` con ragionevole sicurezza per corrispondenza con la
parola tedesca, pur riconoscendo che la sovrastampa non consente certezza visiva
completa. La lettura va registrata come accettata con riserva e il residuo come
una parola incerta, zero decisioni manuali ancora richieste. Una singola parola
residua non impedisce di classificare la review della pagina come conclusa, se
copertura, correzioni, provenance e struttura sono state controllate e il residuo
resta esplicito e localizzato. La pagina 00312 e' quindi `review_complete_with_residual_uncertainty`;
non e' una trascrizione priva di incertezza ne' una reference gold verificata.

Questa chiusura page-level e' distinta dalla soglia di validazione automatica OCR.
La soglia non deve pretendere zero caratteri incerti per classificare una review
umana conclusa; la validazione automatica resta pero' `no-go` finche' non e'
calibrata con reference idonee, strati dichiarati e holdout separato. Il campione
attuale non consente ancora di stimare quella soglia.

## Audit reference e metriche T41 - 2026-10-15

Riconciliati i record page-scoped delle quattro pagine conteggiate come
`human_verified`: `00150`, `00415`, `00598` e `00750`. In tutte le valutazioni
PP-OCRv5 page ID e SHA-256 della pagina coincidono fra reference ed evidence; le
metriche testuali risultano eleggibili. Questo non rende automaticamente
eleggibile la valutazione strutturale, che dipende dal contratto di layout.

| Pagina | CER | WER | Copertura token reference | Tasso invenzioni | Esito struttura |
|---|---:|---:|---:|---:|---|
| `00150` | 0.145366 | 0.126904 | 0.921320 | 0.092500 | Metriche del report reconciled; non usare la copia precedente |
| `00415` | 0.008187 | 0.023622 | 0.981627 | 0.020942 | Metriche disponibili; exact match falso, recall ordine 0.836735 |
| `00598` | 0.004681 | 0.011407 | 0.996198 | 0.007576 | Non valutabile: il contratto non esprime graffe/relazioni posizionali confermate |
| `00750` | 0.586381 | 0.621891 | 0.527363 | 0.485437 | Non eleggibile: griglia tabellare non modellata; 72 blocchi contro 8 reference |

Per `00150`, il `ocr-comparison-report-reconciled.json` è la versione corrente:
il vecchio `ocr-comparison-report.json` riporta coverage 0.215736 e conteggi di
omissioni/aggiunte discordanti, pur mantenendo CER/WER uguali. Il confronto
Tesseract 00150 resta escluso dalla calibrazione finché non viene ricalcolato e
riconciliato. Le metriche strutturali di pagine con layout/contratti diversi non
vanno aggregate in un unico punteggio.

L'audit conferma quindi quattro reference testuali, ma non un campione sufficiente
per il passaggio automatico: i WER osservati vanno dall'1.14% al 62.19%; solo due
pagine sono sotto il 3%, e copertura, invenzioni e struttura non hanno un esito
uniforme. Questa distribuzione non autorizza a scegliere una soglia ex post. Le
metriche CER/WER sono esiti su reference note, non segnali disponibili per una
pagina nuova; una policy automatica deve prima associare segnali runtime (inclusa
copertura visiva e struttura) agli errori osservati su un campione stratificato,
poi misurare i falsi passaggi su holdout separato. Restano esclusi dal tuning gli
holdout `00072` e `00900`; `00312` conclusa con riserva non è una reference gold.
Esito soglia: `no-go`, nessun `machine_pass` abilitato.

Prossimo incremento candidato: preparare la matrice di calibrazione per lingua,
leggibilità e layout, ricalcolare il confronto Tesseract 00150 con provenance
verificata e associare i segnali di confidence/coverage ai risultati gold; non
toccare gli holdout e non impostare ancora il cutoff di produzione.

### Ricalcolo Tesseract su 00150 - 2026-10-15

Ricalcolato il comparison manifest esistente con l'evaluator corrente, senza
rilanciare Tesseract o PP-OCRv5 e senza sovrascrivere i report precedenti. Il
manifest lega la reference `t41-00150-human-verified-20261001`, con origine
`human_verified`/`verified`, al TIFF SHA-256
`f30fff601f1969426b66f77676c4878f3e5b09f230e5cb1a0a6c3443eb6fb7c7`; tutte le
identity checks di entrambi i casi passano. Il run-summary storico documenta che
il path dichiarato allora per la reference mancava e che fu risolto al record
identico nella directory `human-reference`; il confronto e' stato ricostruito
ora usando il manifest e il file effettivamente persistiti.

Il report nuovo e' `t41-00150-engine-reference-comparison-20261001/ocr-comparison-report-recalculated-20261015.json`
nella root runtime esterna, SHA-256
`30e3a6a909decd17dd8bc1f3415af22048f379882ed0e8354265a35710e9b7e1`.
Sono registrati e verificati 9 hash di input/codice (manifest, reference, due
evidence, report e run-summary precedenti, `ocr_comparison.py`,
`ocr_reference_metrics.py`, `document_structure.py`). Il report contiene due
casi con reference ed evidence eleggibili e page/hash coerenti.

Il ricalcolo PP-OCRv5 conferma il report reconciled: CER `0.145366`, WER
`0.126904`, coverage `0.921320`, invention rate `0.092500`. Per Tesseract OEM 1 /
PSM 6 conferma CER `0.324046` e WER `0.385787`, ma aggiorna i conteggi di
allineamento: 261 token esatti, 133 omissioni, 94 aggiunte, coverage `0.662437`
e invention rate `0.264789`. Il report precedente aveva lo stesso CER/WER, ma
124 match, 270 omissioni, 231 aggiunte, coverage `0.314721` e invention rate
`0.650704`. Il report storico non registra il digest dell'evaluator, quindi non
attribuisco la differenza a input o OCR: i conteggi del vecchio report non sono
riproducibili con il codice attuale. Per CER/WER i risultati restano invariati,
mentre coverage e invention rate vanno presi dal nuovo report riproducibile. La
struttura Tesseract resta non exact-match (51 blocchi contro 27 reference).

Il ricalcolo rende il confronto Tesseract 00150 tracciabile e utilizzabile come
esito diagnostico page-scoped; non calibra un cutoff runtime da solo e non cambia
il `no-go` della soglia automatica. Holdout e reference restano invariati.
Prossimo passo: selezionare una nuova pagina che copra uno strato mancante, dopo
aver dichiarato leggibilita' e layout prima di vedere le sue metriche.

### Selezione pagina T41 per nuovo riferimento - 2026-10-15

Selezionata `T314-1275-00007` come prossima pagina per creare una reference
page-level persistente. Lo strato e' stato fissato prima di consultare metriche:
tedesco, leggibilita' preliminare alta, prosa dattiloscritta continua. Questo
completa il campione rispetto a `00312` (elenco cronologico a una colonna) e alle
reference attuali `00150`, `00415`, `00598`, `00750`, senza usare i risultati OCR
per scegliere la difficolta'.

L'inventario runtime T41 del 2026-10-11 assegna a `00007` SHA-256 TIFF
`223342a21043258387338f63bdccc2f0ce91d1d825dc132d0c319fb0bacf3243` e la
classifica come `historical_reference_not_persisted`: le note storiche citano
una review, ma non e' stata trovata una trascrizione completa riutilizzabile.
Esistono struttura/evidence PP-OCRv5 e triage lessicale persistenti; non risultano
una reference gold completa ne' metriche eleggibili. Percio' la pagina e' una
nuova reference da verificare, non una nuova scansione e non un gold gia'
disponibile.

Prossimo micro-incremento: controllare identita' e copertura dell'evidence
persistita di `00007`, confrontarla visivamente con TIFF intero e crop, applicare
solo correzioni sostenute dall'immagine e preparare una singola richiesta per gli
eventuali dubbi residui. Mantenere la reference in stato non verificato finche'
la review page-level non e' confermata. `00072` e `00900` restano holdout esclusi;
nessuna soglia o `machine_pass` e' autorizzata da questa selezione.

### Review visuale completa T41 00007 - 2026-10-15

Il TIFF `T314-1275-00007` (SHA-256
`223342a21043258387338f63bdccc2f0ce91d1d825dc132d0c319fb0bacf3243`) e' stato
confrontato per intero e tramite crop con tutti i 51 region ID PP-OCRv5. La
copertura del corpo e l'ordine di lettura sono completi; nessuna riga e' stata
omessa o duplicata. Il contatore scansione e i frammenti marginali/non testuali
sono stati esclusi con motivazione; il footer stampato `- 2 -` e' conservato.
Una review indipendente ha confermato copertura ed esiti visuali.

Correzioni visivamente supportate nella candidata: `kan` -> `kam`; ricomposizione
dei tre frammenti `der` + `G` + `fegner` in `der Gegner`; `in adriatischen` ->
`im adriatischen`; `an eigenen` -> `am eigenen`; `Stra3e` -> `Straße`. Le forme
storiche e i nomi stampati (`norden`, `Strassen`, `Aufklärungsvorstössen`,
`I.Kings`) non sono stati modernizzati. Resta un solo dubbio grafico: il carattere
prima di `toßen` in `vorzu[s/e]toßen`; la lettura lessicalmente e contestualmente
più plausibile e' `vorzustoßen`, ma il glifo non e' abbastanza netto per
registrarlo come certezza visiva.

La review lessicale e' stata rilanciata sulla candidata ricomposta, con il lessico
tedesco locale e glossario T41 versione `2026-10-11`: 244 token exact, 38 non
trovati, 7 con suggerimenti fuzzy e 34 non-word (numeri di occorrenze, non azioni
manuali). Le segnalazioni residue sono state ricondotte a sigle militari, nomi
propri/toponimi, ortografia storica, forme non coperte dal lessico e frammenti
tipografici; nessuna aggiunge una review umana oltre al glifo dubbio gia'
indicato. La candidata e' quindi completa con una sola incertezza localizzata;
non e' una reference `human_verified` finche' non viene confermata come trascrizione
di pagina. Struttura candidata, trascrizione, sidecar lessicale e report sono
persistiti in `D:/CaDiMalanca/me.mo.ri.a-kb-runtime/ocr-runs/t41-00007-visual-review-20261015/`.
SHA-256: struttura `d33ba029ad491b76cc2d6d3fbf9ea1a207ccbf261b19777e8a4b061f8ab671ab`,
trascrizione `9a7848742b503ac9aa326c9ba47efb9d0d9c4ecf2d925087935700d1be03a58e`,
sidecar lessicale `6257c7a9a612d9a671ba3c19e4dd8e063e206bedfb7e7451f3352f262c7ef3ff`.
I raw OCR e il TIFF non sono stati modificati. Non sono state calcolate CER/WER e
non si propone ancora una soglia automatica sulla base di una sola pagina.

### Conferma umana e confronto PP-OCRv5 T41 00007 - 2026-10-15

L'utente ha confermato la trascrizione candidata completa, compresa la lettura
`vorzustoßen`. La forma e' tedesca: Duden registra `vorstoßen` come verbo forte
con il significato di avanzare/spingersi in avanti e riporta `vorzustoßen` nella
coniugazione ([Duden: coniugazione di vorstoßen](https://www.duden.de/konjugation/vorstoszen)).
La conferma e' legata al digest della candidata e al TIFF originale; la pagina
puo' essere registrata come reference `human_verified/verified`.

Il carico umano residuo prima della conferma era una sola decisione localizzata,
il glifo `s/e` in `vorzu[s/e]toßen`; dopo la conferma della candidata completa
non restano decisioni manuali aperte. I conteggi Hunspell/glossario (244 exact,
38 not-found, 7 fuzzy e 34 occorrenze non-word) restano diagnostici e non sono
conteggi di azioni o correzioni automatiche.

Valutazione diagnostica PP-OCRv5 sul testo confermato: CER `0.026440`, WER
`0.090909`, coverage token `0.958944`, invention rate `0.086592`; 341 token di
reference, 358 di output, 14 omissioni e 31 aggiunte. Tutti i cinque controlli
d'identita' pagina/TIFF/evidence passano e il confronto e' eleggibile come
misura page-scoped. Non interpretare i numeri strutturali del profilo
`leader_list_report`: e' un profilo non adatto alla prosa continua e il dato
strutturale non entra nella calibrazione.

Artefatti runtime: audit utente SHA-256
`fbd488d38abf210bd99270010b30aa6320187a1cd9402093814a6dc6ec25ca1c`;
reference `e5dd7db7c9504d3aa4ca23b8104905b9325ae461e81acb7b69f1d56ddc578193`;
adapter evidence `538dc6e3edcff7b86befb4d65358f16ee442738493b40ace99016e18d6f8f013`;
evaluation `80164b3a1723776c9863fc14348a95a17c060d7c9d8215d97c9a39c2923d0b6c`.

Questa e' la quinta pagina T41 con reference confermata tra `00150`, `00415`,
`00598`, `00750` e `00007`; resta un campione ridotto rispetto alle 8-10 pagine
stratificate previste. Il singolo WER non definisce una soglia di accettazione;
il prossimo passo e' aggiungere pagine di altri strati e valutare anche gli
errori visivi/strutturali prima di proporre un cutoff. Reference, adapter
diagnostico ed evaluation restano nella directory runtime esterna
`t41-00007-visual-review-20261015`; OCR grezzo e TIFF sono invariati.

## Review T41 01000: audit procedurale incompleto - 2026-10-16

Riprendere il checkpoint umano della pagina `T314-1275-01000`, già avviato e
annotato nel planner, per ampliare il campione con il suo layout distinto. Prima
della review applicare il playbook di analisi documentale: verificare identità e
provenance, confrontare immagine/crop con tutti gli output OCR persistenti,
completare la candidata dalla mappa di regioni e ricontrollarne il lessico con
Hunspell/glossario espliciti. Non rilanciare OCR se gli output persistenti sono
validi.

La preparazione ha verificato 8/8 hash degli output OCR, identità del TIFF e
copertura univoca di 189/189 regioni; Hunspell/glossario sono stati eseguiti
sulla candidata esatta e l'OCR non è stato rilanciato. È stato aggiunto al
pacchetto runtime `legacy-tsv-spatial-comparison.json`: confronta per overlap
positivo i bbox PP-OCRv5 con le parole del TSV Tesseract persistente. Tutti i
controlli d'identità e gli hash degli input passano; risultano overlap per
60/189 regioni PP-OCRv5 e 256/335 parole Tesseract, con 129 regioni e 79 parole
senza overlap.

Il TSV storico non ha `ProcessedDocumentText` né
`TesseractRunProvenance.adapter_ready` v1: il sidecar è diagnostico, non un
`OcrPageEvidenceComparison`, non prova copertura o accuratezza e non può
alimentare una soglia. Il report UTF-8 è stato rigenerato senza caratteri di
escape alterati e il manifest ora include il sidecar; tutti gli hash del
pacchetto passano. Il sidecar runtime `ocr-layout-map.json` tipizza tutte le
189/189 regioni e localizza le 45 righe nel crop completo: 1-25 a sinistra,
26-45 a destra. I ruoli cella sono geometrici, conservano i box che attraversano
più celle e non modificano la candidata strutturale. La verifica visuale ha
individuato discrepanze materiali nelle voci 39 (indice assente e testo
frammentario), 41 (numero OCR `47.` e testo non rilevato) e 45 (riga visibile
senza regioni OCR); letture provvisorie sono annotate nel sidecar solo per la
review. Il report e il manifest includono il sidecar e tutti i 12 hash output
passano. Il pacchetto è predisposto per una sola conferma page-level; non è
ancora una reference né un campione valido per la calibrazione. Nessuna
promozione gold, metrica o `machine_pass`; `00072` e `00900` restano holdout.

## Matrice descrittiva dei segnali OCR T41 - 2026-10-16

Riconciliazione read-only dei cinque riferimenti page-level confermati. Tutte le
cinque evaluation sono `accuracy_eligible=true`, con 5/5 identity checks veri.
I valori CER/WER sono diagnostici per pagina; non sono label di errore materiale
e non autorizzano una soglia. Confidence PP-OCRv5 e' la media aritmetica non
pesata dei punteggi di regione; il numero di regioni sotto 0.50 e' un conteggio
descrittivo. Questi punteggi non sono calibrati come probabilita' di correttezza
per pagina. Le metriche PP-OCRv5 e Tesseract sono mantenute separate.

| Pagina | Descrittori disponibili | Engine / regioni | Confidence raw | CER / WER | Coverage / invention | Struttura |
|---|---|---:|---:|---:|---:|---|
| `00150` | tedesco; elenco amministrativo denso a piu' colonne; strato non attestato come pre-dichiarato | PP-OCRv5 / 102 | media 0.957842; min 0.119933; 2 <0.50 | 0.145366 / 0.126904 | 0.921320 / 0.092500 | non exact; confronto disponibile ma con forte disallineamento blocchi/ordine |
| `00415` | tedesco; rapporto denso con sezioni e righe tabellari; strato non attestato come pre-dichiarato | PP-OCRv5 / 59 | media 0.870700; min 0; 3 <0.50 | 0.008187 / 0.023622 | 0.981627 / 0.020942 | non exact; order recall 0.836735 |
| `00598` | tedesco; testo dattiloscritto a paragrafi numerati; strato non attestato come pre-dichiarato | PP-OCRv5 / 54 | media 0.922549; min 0; 2 <0.50 | 0.004681 / 0.011407 | 0.996198 / 0.007576 | non eleggibile: reference non codifica relazioni di parentesi/graffe e posizioni |
| `00750` | tedesco; bassa leggibilita', modulo/registro e area vuota; strato non attestato come pre-dichiarato | PP-OCRv5 / 74 | media 0.750617; min 0; 18 <0.50 | 0.586381 / 0.621891 | 0.527363 / 0.485437 | non exact; struttura/grid non eleggibile per questo confronto |
| `00007` | tedesco; alta leggibilita', prosa dattiloscritta continua; strato dichiarato prima delle metriche | PP-OCRv5 / 51 | media 0.880917; min 0; 7 <0.50 | 0.026440 / 0.090909 | 0.958944 / 0.086592 | esclusa: `leader_list_report` non applicabile alla prosa continua |

Il confronto Tesseract disponibile per `00150` e' riportato separatamente:
51 regioni, confidence media 65.2504 e min 7.1552 sulla scala 0-100; CER
0.324046, WER 0.385787, coverage 0.662437, invention 0.264789; 261 token
abbinati, 133 omessi, 94 aggiunti. La diversa scala di confidence e la diversa
segmentazione impediscono il confronto diretto con la confidence PP-OCRv5.

Provenienza runtime (root `D:\CaDiMalanca\me.mo.ri.a-kb-runtime\ocr-runs`):

- `00150`: `t41-00150-engine-reference-comparison-20261001/ocr-comparison-report-recalculated-20261015.json`, SHA-256
  `30e3a6a909decd17dd8bc1f3415af22048f379882ed0e8354265a35710e9b7e1`;
  `t41-00150-calibration-20261001/region-register.json`, SHA-256
  `e4830035b079624e14667228b889b1270ae62a9f1505f5c5746c297c33e3b400`.
- `00415`: `t41-00415-ocr-structure-20261003/ocr-page-reference-evaluation-00415-20261011.json`, SHA-256
  `e57e152bd15b462263e3e2f41bce5265e20c3bdbf1bc0d7d5f737e1bae9b4878`;
  `t41-00415-ocr-structure-20261003/normalized-ppocr-evidence-00415-20261011.json`, SHA-256
  `f2f08430e3ffaa43d5ae9f2e46ff073422c4c1037992f395c87ba08dc482e7c9`.
- `00598`: `t41-00598-ocr-structure-20261003/ocr-page-reference-evaluation-00598-20261011.json`, SHA-256
  `9701e75f1f40f4d36c4dea8310ed57fb1630866fde24d09cb0c2a0c90b08a3c8`;
  `t41-00598-ocr-structure-20261003/normalized-ppocr-evidence-00598-20261011.json`, SHA-256
  `502203a8476cc5715c789cd11e7fcda36db601745815276da55be332bf500550`.
- `00750`: `t41-00750-ocr-structure-20261006/ocr-page-reference-evaluation-00750-20261013.json`, SHA-256
  `99279b65059415a59e0d5237babfc070cd9b8f89e5cb4bd8ac362edfb692cb5c`;
  `t41-00750-ocr-structure-20261006/ppocr-evidence-adapter-00750-20261013.json`, SHA-256
  `d9433f4df98ec9bf12691fddec7155c1f9dac63a258a8a2a0f5bc8583d379283`.
- `00007`: `t41-00007-visual-review-20261015/ocr-page-reference-evaluation.json`, SHA-256
  `80164b3a1723776c9863fc14348a95a17c060d7c9d8215d97c9a39c2923d0b6c`;
  `t41-00007-visual-review-20261015/ppocr-evidence-original-anchor.json`, SHA-256
  `538dc6e3edcff7b86befb4d65358f16ee442738493b40ace99016e18d6f8f013`.

Quattro descrittori di pagina sono documentati nel contatto visivo del
2026-10-03, ma non e' dimostrabile che siano stati congelati prima di consultare
metriche o confidence; non vanno trattati come strata preregistrati. Solo lo
strato di `00007` e' registrato prima della sua selezione e valutazione. Il
campione di cinque pagine e' piccolo, non copre adeguatamente gli strati e non
ha adjudication page-level degli errori materiali. La confidence elevata di
`00150` coesiste con errori testuali, mentre `00007` e `00415` hanno segnali di
confidence medi piu' bassi ma metriche testuali migliori: non emerge un cutoff
difendibile da questi dati.

Esito: descrizione utile per scegliere e preregistrare nuovi casi di
calibrazione, non validazione del target 5%. Mantenere `auto_validation_enabled`
e `machine_pass` false. Non consultare o etichettare gli holdout `00072` e
`00900` finche' definizione dell'errore materiale, score e cutoff non sono
congelati; dopo la calibrazione, verificare su un holdout indipendente e
rappresentativo prima di collegare il gate al flusso `ocr-review`.

## Rubrica di adjudication e preregistrazione T41 - 2026-10-16

Il playbook ora definisce `material_error=true` a livello di pagina quando almeno
una discrepanza confermata tra candidata esatta, reference verificata e TIFF
altera significato, informazione leggibile o associazione strutturale. Le label
usano solo le categorie CLI `text`, `omission`, `number_or_name` e `structure`;
CER/WER, confidence e alert lessicali orientano il controllo ma non determinano
l'esito. Un caso non adjudicabile blocca il pilot e non diventa una label falsa.

La selezione futura registra prima di leggere output OCR: ID, hash TIFF,
motivazione/frame di campionamento, lingua, leggibilita', layout, strato,
partizione, esposizione precedente, trasformazioni e responsabile. La coorte
holdout resta sigillata fino al congelamento e digest di score, cutoff e set di
calibrazione. Le label del holdout sono cieche allo score/cutoff e devono essere
riconciliate con tutti gli ID preregistrati.

Incremento CLI 2026-10-16: `ocr-threshold-audit` richiede un manifest holdout
esterno legato dal digest del dataset e confronta ID e identita' pagina/documento/
TIFF/strato. Casi mancanti, extra, duplicati o divergenti falliscono chiuso. I
test usano solo manifest sintetici; nessun holdout reale e' stato aperto. Il
digest dimostra che dataset e manifest forniti corrispondono, ma non certifica
da solo la data di congelamento: conservare una copia esterna immutabile prima di
consultare il holdout. I cinque gold e la matrice restano invariati; `00312` non
e' gold e `01000` ha ancora un audit procedurale incompleto. `00072` e `00900`
non sono stati aperti o etichettati.

Nessuna pagina reale e' stata etichettata in questo incremento. Prossimo passo:
selezionare ulteriori pagine di calibrazione sulla base dei soli TIFF, completare
le reference page-level e misurare gli errori materiali con la rubrica. Il target
resta 5%; cutoff e `machine_pass` restano disabilitati fino a holdout indipendente
sufficiente.

## Validatore preregistrazione coorte T41 - 2026-10-18

`documents ocr-cohort-preregistration --manifest <cohort.json> --output
<report.json> [--freeze-receipt <receipt.json>] [--apply]` valida un manifesto
esterno `OcrCohortPreregistration` v1.0 con partizioni `calibration` e
`holdout`. Controlla strati predefiniti (lingua, leggibilita', layout),
descrittori coerenti, SHA-256 dichiarati, motivazione/responsabile, esposizione
pregressa e trasformazioni. Rifiuta ID o TIFF duplicati e piu' pagine dello
stesso documento, dentro o fra partizioni.

Lo stato `prepared` puo' avere strati ancora incompleti. `frozen` richiede tutti
gli strati in entrambe le partizioni e una ricevuta esterna legata ai byte esatti
del manifest; la ricevuta deve essere successiva al timestamp di congelamento.
L'hash verifica solo il binding manifest-ricevuta: non prova immutabilita'
dell'archivio, indipendenza statistica o adeguatezza della numerosita'. Il
validatore non apre i TIFF, ne' OCR, reference, evaluation o label; legge i soli
metadati preregistrati di entrambe le partizioni e verifica soltanto il formato
dei digest dichiarati, non i file immagine.

Campi extra sono rifiutati, inclusi contenuti testuali OCR/reference/label.
Preview e' read-only; `--apply` scrive un report esterno con conteggi e digest,
senza righe pagina o contenuti sorgente. Non seleziona pagine reali, non assegna
label, non calcola score/cutoff e lascia `machine_pass`/auto-validation
disabilitati. Test offline sintetici coprono partizioni sovrapposte, strati,
ricevuta, input vietati e scrittura idempotente; nessun dato reale o runtime OCR
e' stato consultato.

### Coorte T41 preparata dai soli TIFF - 2026-10-18

La prima coorte concreta e' stata registrata come `prepared` nel runtime
esterno `ocr-runs/t41-cohort-preregistration-20261018`: 8 pagine calibration
(3 prosa, 3 tabella, 2 moduli manoscritti) e 2 holdout provvisori (1 prosa,
1 tabella). La selezione e gli strati derivano da anteprime visive TIFF-only;
nessun OCR, reference, evaluation, metrica o label e' stato letto. Il report CLI
e' `valid_preregistration`, ma lascia `machine_pass`, auto-validazione,
indipendenza e adeguatezza statistica non certificate.

Il censimento ha trovato 997 TIFF con nome esatto prima delle esclusioni; il
playbook esclude `00026` e `00028`, lasciando 995 eleggibili. L'hashing
integrale e' stato completato: tutti i 995 TIFF hanno un SHA-256, non ci sono
hash duplicati (22.394.133.944 byte eleggibili) e il digest aggregato del frame e'
`03d94db81b777a74728426d0429244bcce3ec2733ba3b5609c1318a8869d5e5d`. Il manifest
aggiornato e' legato all'inventario completo; il report CLI versionato conferma
`valid_preregistration`. L'applicazione ha preservato il report precedente,
legato al digest del manifest iniziale. Gli artefatti aggiornati sono
`tiff-frame-inventory.json`, `cohort-preregistration.json` e
`validation-report-frame-inventory-complete.json` nel runtime. Il manifest dichiara
anche esposizione precedente dei motori `unknown` e ID documento `leaf` ancora
provvisori. Non e' una coorte frozen: lo strato manoscritto e' assente dal
holdout, le partizioni sono purposive e troppo piccole per inferenza di soglia.

Prossimo passo: verificare i raggruppamenti documentali e ampliare
calibration/holdout in tutti gli strati prima di congelare la coorte o
processare le pagine selezionate per la calibrazione.

### Espansione esplorativa e controllo dei gruppi - 2026-10-18

Il controllo visivo dei candidati e dei TIFF vicini ha portato la coorte a 30
pagine: 19 calibration e 11 holdout. Il manifest resta `prepared`; il report
`validation-report-cohort-30-tiff-only.json` è `valid_preregistration` e lega
SHA-256 `d8d3571c727511348b3ac4aeda13c89e737697e1ce3cb1adf7bafdfbad29ae06`.
La distribuzione è:

| Strato | Calibration | Holdout |
|---|---:|---:|
| `deu-prose-medium` | 7 | 3 |
| `deu-table-medium` | 6 | 7 |
| `deu-handwritten-low` | 5 | 1 |
| `deu-handwritten-prose-low` | 1 | 0 |

La lettura dei soli TIFF ha individuato possibili sovrapposizioni: `00701` è
stato rimosso per la vicinanza a `00700`; `00201` non è stato aggiunto accanto
al simile `00200`. `00510` e `00550` potrebbero avere un legame più ampio non
verificabile dalle immagini locali; sono entrambi in calibration. Le identità
`leaf` restano provvisorie dove il confine del documento fisico non è sostenuto
dall'immagine. `00361`, nota manoscritta su righe, usa uno strato distinto che
non è presente nel holdout.

Gli SHA-256 delle 30 pagine sono stati riconciliati con l'inventario completo;
la validazione CLI ha confermato 30 ID/documenti distinti nel manifest, ma non
certifica l'indipendenza statistica delle unità provvisorie. Nessun OCR,
reference, evaluation, metrica o label è stato aperto. `machine_pass`,
auto-validazione, immutabilità e indipendenza restano false/non certificate; il
campione non consente di validare il target di errore materiale dell'1% o il
limite del 5% di false accettazioni.

Prossimo passo: consolidare le unità documentali e ampliare il holdout
indipendente, compreso lo strato handwritten prose, prima di un eventuale freeze
o di qualunque valutazione OCR.

### Aggiornamento 2026-11-14: T49-E outcome ed evaluation

La ricerca è stata orchestrata con il launcher `memoria` e il connettore della fonte abilitata nel registry; non è stata una ricerca web libera né navigazione manuale del browser. La prima autorizzazione copriva due attempt `storia_memoria_bo` (`nome-cognome` e `testo-libero-nome-completo`). Dopo review action `BUONA`, non era stata autorizzata alcuna query aggiuntiva. In seguito l’utente ha autorizzato un solo attempt `partigiani_italia`: `cognome-nome-contains`, con `cognome=Toni` e `nome=Teodosio` entrambi in modalità `contains`; i due altri attempt del piano non sono stati eseguiti. L’eventuale handoff SPID/CIE è stato manuale.

Via CLI sono stati registrati nel catalogo operativo i due detail SourceDocument: `partigiani_italia:12a8376577fdb443` (Antonioli, Teodosio) e `partigiani_italia:6597e748c120fc78` (Toni, Teodosio). Entrambi restano `unreviewed`; le 10 immagini correlate non sono state registrate come documenti autonomi.

Il solo attempt autorizzato ha prodotto `FeedbackLoopOutcome` `feedback-loop-outcome:b3317680d6f29e5f`, stato `candidate_results`; la evaluation audit-only accetta un outcome e non segnala issue. Copertura fonte 1/2, retrieval `candidate_results` 1/1 e latenza review 26 s. Attribuzione claim, conflitti, token, costi e confronto sessioni sono `unavailable`. L’outcome non verifica identità o fatti e non consente modifiche al profilo o promozioni claim. Gli artifact sono nella run persistente `P:\Comune\Me.Mo.Ri.a\risultati\runs\t49-toni-teodosio-partigiani-cognome-nome-contains-20261114\`.

T49-E chiude il ciclo auditabile action-review → singolo attempt autorizzato → outcome/evaluation. Prossimo passo: sottoporre una scheda candidata alla volta a review umana; nessuna nuova ricerca è autorizzata.

### Retrospettiva sessione T55/T59 - 2026-11-15

T55 resta review-only: il wizard ha registrato sei `accept_candidate`, ma le
date di nascita e di morte divergenti e l'identita' non sono state risolte; la
receipt non equivale a canonizzazione. La verifica exact-span T59a sul testo
acquisito ha trovato 3 quote esatte e 3 non esatte. Il report persistente e'
`P:\Comune\Me.Mo.Ri.a\risultati\runs\t55-bendini-dossier-20261115\quote-verification-t59a-v2\quote-verification.json`.
Questi mismatch sono diagnostici: non alterare retroattivamente claim o receipt;
un'eventuale correzione deve tornare a review umana.

Il sidecar della cattura locale Storia e Memoria esplicita
`original_source_document_id=storia_memoria_bo:e07e90deee3e6b6b` e conserva
l'ID locale `local-source:e46ff1f6ae603469ba147cb9b91c85f61f3ea64f9d2efab7de7d59aa2ce5ad02`,
lo stesso `source_id` e l'URL della pagina. T59b ha verificato entrambi gli ID
nel catalogo e prodotto una preview `local_capture_of` ancora `unreviewed`; il
catalog hash e' rimasto invariato. Il legame non e' stato applicato e due copie
non vanno conteggiate come fonti indipendenti.

T59c ha ricomposto inventory T57, lineage e quote-check T59a: 1 legame e 6
esiti (3 `exact_match`, 3 `not_exact`), con canonical write disabilitato. Le
prove CLI T59b/T59c sono state smoke temporanei; non e' stato creato un nuovo
run persistente per tali output. Per prossime sessioni con dati reali, creare
prima la directory persistente della run e non lasciare artifact reali in
`.tmp-tests` o nel repository.

Lezione di processo: quando l'utente indica una cartella e autorizza la ricerca
ricorsiva, l'inventario deve coprire quella radice e tutte le sottocartelle;
una lista del primo livello non basta. Se manca un input o una scelta, chiedere
esattamente quale dato/decisione serve e quale passaggio sblocca, senza fermarsi
a elencare blocker generici. Documentare la copertura e poi procedere entro il
perimetro autorizzato.

## T60 - Regression della provenance artifact nella memory view (2026-11-15)

La fixture offline di `ResearchMemoryView` ora verifica che path risolto e SHA-256 degli artifact lineage e quote-verification restino nella vista restituita e nel JSON persistito. Il test mirato ha dato 3 PASS; il validator planner con `jsonschema` e `git diff --check` hanno passato. Nessun runtime, receipt o dato reale modificato.

T60 chiude soltanto il gap di copertura della provenance. I tre quote mismatch T59a restano diagnostici e non corretti; qualsiasi correzione richiede verifica della citazione esatta nel SourceDocument e nuova review umana. Prossimo candidato: ricalcolare dai gap misurati senza aprire automaticamente una review reale.

## T61 - Follow-up umano dei quote mismatch T55 (2026-11-21)

Le tre citazioni sono state riverificate sul testo acquisito identificato e hash-bound; ogni decisione è stata raccolta una alla volta via launcher. La data DOCX ha ricevuto `accept_candidate`; le due candidature di formazione hanno ricevuto `needs_more_evidence`. Le citazioni corrette per i due claim formation sono risultate `exact_match`. Le receipt e i claim T55 originali non sono stati modificati; le nuove receipt T61 sono review-only e non promuovono fatti. Nessuna ricerca live o scrittura canonica.

## T62 - Motivazione obbligatoria per needs_more_evidence (2026-11-21)

Il gap misurato nelle receipt T61 è che `needs_more_evidence` senza nota non specifica cosa serva per il follow-up. Il claims wizard ora richiede una motivazione non vuota solo per questa decisione; le note restano facoltative per `accept_candidate` e `reject_candidate`. Gate offline: 18 test e 42 sottocasi, launcher help e Ruff mirati PASS. Runtime e receipt reali invariati.

## T63 - Preservare la motivazione nella ResearchMemoryView (2026-11-21)

ResearchMemoryView ora mantiene il campo `note` già registrato nei receipt dentro `claim_decisions` e lo espone anche nel Markdown per ogni decisione. I receipt precedenti senza nota restano tali; non si inferisce una motivazione. Test mirati: 3 PASS; Ruff e launcher help PASS. La vista resta read-only e non promuove claim.

## T64 - Quote diagnostics nella claims review preview (2026-11-21)

`claims-preview --quote-verification` collega la verifica exact-match al digest del CandidateEvidenceClaimSet e ai ProcessedDocumentText hash-bound. La copertura deve includere ogni claim una sola volta. Queue e wizard mostrano `exact_match` o `not_exact` solo come diagnostica; i manifest legacy restano compatibili e nessuna decisione è automatizzata. Test offline: 20 PASS e 47 sottocasi; launcher subprocess e Ruff mirati PASS. Nessuna ricerca live o scrittura canonica.

## T65 - Regression end-to-end del flusso review (2026-11-21)

Una fixture sintetica usa i launcher `evidence-verify`, `claims-preview`, `memory-inventory` e `memory-view`, con input deterministico iniettato solo nel wizard del claim fixture. Exact-match e nota `needs_more_evidence` sono conservati nella ResearchMemoryView; promozione e scrittura canonica restano disabilitate. 21 test e 47 sottocasi PASS; nessun dato reale usato.

## T66 - Esiti feedback visibili nella ResearchMemoryView (2026-11-21)

Il Markdown della memory view ora espone outcome ID, profilo, stato, path e SHA-256 per gli outcome espliciti; mantiene il riepilogo `present`/`not_provided`. Fixture positiva offline: 4 test PASS complessivi nel modulo; Ruff e launcher help PASS. Nessun outcome reale modificato.

## T67 - Quote diagnostics completi nel Markdown memory view (2026-11-21)

Il Markdown mostra per ciascun quote-check stato, SourceDocument, campo, evidence span e provenance path/SHA-256 del report. La fixture offline asserisce i dettagli; quote e decisioni restano immutate. Quattro test mirati, Ruff e launcher help PASS.

## T68 - Asserzioni Markdown nel flusso end-to-end review (2026-11-21)

La fixture launcher T65 include ora un feedback outcome sintetico e verifica il Markdown finale per outcome/provenance, nota `needs_more_evidence` e quote status/span/SourceDocument/path/hash. Suite mirata: 21 test e 47 sottocasi PASS; Ruff PASS. Solo fixture temporanee.

## T69 - Percorso end-to-end per quote non esatte (2026-11-21)

La fixture launcher conserva due casi hash-bound, `exact_match` e `not_exact`,
attraverso verifica, preview, decisione umana, inventory e ResearchMemoryView.
La citazione non esatta resta diagnostica, con motivazione umana esplicita e
senza promozione o scrittura canonica. Test mirati: 21 test e 47 sottocasi
PASS; Ruff PASS. Solo fixture temporanee.

## T70 - Diagnostiche di provenienza nel flusso end-to-end (2026-11-21)

Lo stesso flusso launcher verifica `exact_match`, `not_exact`,
`source_id_mismatch` e `missing_document_text` dalla verifica alla
ResearchMemoryView. Ogni esito resta diagnostico; le decisioni richiedono
motivazioni umane e non promuovono claim. Gate: 25 test e 47 sottocasi PASS nei
moduli claim review e memory view; Ruff PASS. Gli input e il catalogo sintetici
restano immutati.

## T71 - Preservare gli warning feedback nella memory view (2026-11-21)

ResearchMemoryView conserva warning espliciti degli outcome feedback in JSON e
Markdown. Il caso `no_results` mantiene l'avvertenza che non prova assenza
storica; forme warning non valide falliscono prima dell'output. Gli outcome
legacy senza warning restano compatibili. Gate: 40 test, 63 sottocasi e Ruff
PASS. Nessuna ricerca live o scrittura canonica.

## T72 - Provenance distinta per più outcome feedback (2026-11-21)

La fixture passa due outcome sintetici in un'unica vista; JSON e Markdown
mantengono l'ordine d'ingresso, gli status, il warning `no_results` e path/SHA-256
separati. Gate: 6 test e 3 sottocasi nel modulo memory view; Ruff PASS. Nessun
runtime o dato reale modificato.

## T73 - Outcome feedback ripetuti via launcher (2026-11-21)

La fixture end-to-end usa due argomenti `--feedback-outcome` ripetibili. La
ResearchMemoryView finale conserva entrambi gli esiti e la caveat `no_results`
con provenance path/SHA-256 separata. Gate: 41 test e 63 sottocasi nei moduli
feedback, review e memory view; Ruff PASS. Solo artifact sintetici temporanei.

## T74 - Outcome generato e consumato via launcher (2026-11-21)

Il test genera `FeedbackLoopOutcome` con `memoria feedback outcome` usando un
piano sintetico, poi passa l'artifact al launcher `memoria review memory-view`.
ID, status, warning, path e SHA-256 arrivano alla vista finale; i flag di
promozione e scrittura profilo restano disattivati. Gate: 41 test, 63 sottocasi
e Ruff PASS. Nessuna query live o modifica canonica.

## T75 - Matrice outcome feedback producer-consumer (2026-11-21)

Il test passa attraverso i launcher tutti gli stati supportati di
`FeedbackLoopOutcome`; la memory view conserva per ciascuno status, warning e
provenance. `candidate_results` include il SourceDocument della fixture, mentre
`no_results` mantiene la caveat sull'assenza storica. Gate: 41 test, 63
sottocasi e Ruff PASS. Solo input sintetici.

## T76 - Binding degli outcome ai profili inventory (2026-11-21)

ResearchMemoryView rifiuta feedback outcome senza un profilo coerente con
l'inventory, compresi i casi di ID assente, profilo esterno o conflitto tra
profilo top-level e search-memory preview. I casi validi e le integrazioni T74/T75
restano verdi. Gate: 42 test, 67 sottocasi e Ruff PASS; nessuna identità inferita
né scrittura canonica.

## T77 - Binding candidate_results al catalogo SourceDocument (2026-11-21)

Il generatore outcome richiede il catalogo esistente per gli ID risultato di
`candidate_results`, li verifica senza scrivere e allega path, SHA-256 e
metadata risolti. Il launcher ha `--source-documents-db`; ID mancanti sono
rifiutati prima di creare l'outcome. Gate: 62 test, 95 sottocasi e Ruff PASS;
catalogo fixture invariato.

## T78 - Result SourceDocument visibili nella memory view (2026-11-21)

La memory view conserva gli ID risultato e il catalog snapshot dichiarato da
ogni FeedbackLoopOutcome, mostrandone path e digest in JSON e Markdown. Per gli
outcome legacy i dati non presenti restano espliciti, senza verifica inferita.
Gate: 43 test, 67 sottocasi e Ruff PASS; nessun accesso o write al catalogo.

## T79 - Coerenza interna del binding SourceDocument (2026-11-21)

La vista controlla che result IDs, catalog snapshot e metadata dei documenti
concordino fra outcome e search-memory preview. Incongruenze falliscono prima
dell'output; gli outcome legacy senza snapshot restano leggibili e non verificati.
Gate: 45 test, 74 sottocasi e Ruff PASS. Nessun catalogo viene aperto.


## T80 - Binding SourceDocument verificato nel flusso launcher (2026-11-21)

La fixture end-to-end genera `candidate_results` con il launcher `memoria feedback outcome` e lo passa a `memoria review memory-view`. La vista finale conserva result IDs, catalog path/SHA-256 e metadata risolti in JSON e Markdown; catalogo sintetico byte-identico e scritture/promozioni disabilitate. Gate: 64 test, 102 sottocasi e Ruff PASS. Nessuna ricerca live o modifica canonica. Prossimo passo: ricalcolare il candidato dai gap misurati, senza aprire automaticamente un'altra slice.


## T81 - Attribuzione source_id dei risultati candidati (2026-11-21)

Il catalog resolver espone `source_id` quando presente. `memoria feedback outcome` confronta tale valore con la fonte selezionata: un mismatch fallisce prima dell'output, una corrispondenza viene dichiarata e gli schemi legacy senza `source_id` restano `unavailable`. Gate: 43 test, 60 sottocasi, Ruff e launcher help PASS. Nessun catalogo reale o scrittura canonica. Prossimo gap: ResearchMemoryView JSON conserva il dettaglio, ma il Markdown non mostra lo stato di attribuzione per ogni risultato.


## T82 - Source attribution nella ResearchMemoryView (2026-11-21)

Il consumer valida `source_id_match_status` e, per `matched`, confronta ogni metadata `source_id` con la fonte dell'outcome senza riaprire il catalogo. JSON e Markdown espongono `matched`, `unavailable` o `not_applicable`; gli artifact legacy restano leggibili senza inferire una corrispondenza. Gate: 46 test, 77 sottocasi, Ruff e launcher help PASS. Prossimo gap: manca una fixture che eserciti entrambi i launcher e verifichi l'attribuzione nell'output finale.


## T83 - Source attribution end-to-end tra launcher (2026-11-21)

La fixture offline usa entrambi i launcher installati e verifica `source_id_match_status=matched`, metadata SourceDocument, catalog path/hash e rendering nella ResearchMemoryView finale. Il catalogo sintetico resta invariato e scritture/promozioni disabilitate. Gate: 46 test, 77 sottocasi e Ruff PASS. Prossimo gap: copertura di outcome multi-documento con attribuzione completa, parziale e discordante.


## T84 - Matrice multi-documento per source attribution (2026-11-21)

Fixture SQLite offline con pi? risultati: attributi `source_id` concordi producono `matched`; attributi parziali legacy restano `unavailable`; un solo ID discordante blocca la generazione prima dell'output. Il catalogo non viene modificato. Gate: 32 test, 30 sottocasi e Ruff PASS. T81-T84 completano la verifica dell'attribuzione dalla generazione alla ResearchMemoryView. Prossimo passo: ricalcolare il candidato dai gap residui nel passaggio documento-review.
