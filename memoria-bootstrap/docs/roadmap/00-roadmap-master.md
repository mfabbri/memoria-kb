# Roadmap Master Post-Migrazione

## Proposta Research Control Plane — 2026-12-26

Obiettivo di prodotto: autonomia scientifica multi-incremento, non nuova
piattaforma AgentOps. [Roadmap RCP-0–RCP-4](04-research-control-plane-roadmap.md),
[Solution Design](../research-control-plane-design.md),
[ADR-RCP-001](../adr-rcp-001.md) e
[certificazione](../research-control-plane-certification.md) in review.
T174–T177 proposti dopo T170–T173, non automaticamente selezionati.
R2/R3 resta l'obiettivo scientifico, nessun nuovo mandato live o sviluppo
implicito; restano in vigore governance e sospensioni.

<!-- memoria-roadmap-source-first-20261212: begin -->
## Aggiornamento di direzione — 2026-12-12

La roadmap operativa vigente e' `03-research-delivery-roadmap.md`, con sintesi
in `../current-focus.md`. Research Mode predefinito; Development Mode solo da
richiesta tecnica o gap verificato. Priorita': documenti reali, claim con
provenance, review e feedback; non numero di slice. T29-T33 chiusi, T41 e
T27/T28 sospesi. Le sezioni precedenti restano storico tecnico, inclusi i dati
T100: non usarle come backlog automaticamente. Il PDF Istoreco e' stato
registrato il 3 dicembre; consultare il focus per limiti e review partial.
<!-- memoria-roadmap-source-first-20261212: end -->

Data di impianto: 2026-07-18; priorita' aggiornata al 2026-11-28

Scope: architettura multi-repo Me.Mo.Ri.A in `D:\CaDiMalanca\me.mo.ri.a-kb`.

## Estensione Digital Library & Historical Source Discovery — progettata 2026-11-29

**Stato corrente 2026-11-29:** T93a e T94–T134 sono stati consegnati nelle
slice documentate dalla roadmap tecnica. Il follow-up T112–T115 ha identificato
cinque edizioni candidate da quattro opere T100; nessun asset integrale e'
verificato e il target di 50 resta non raggiunto. Il percorso di acquisizione
TXT/PDF/EPUB e' verificato su fixture; nessun volume reale e' registrato nel
catalogo probatorio. Il follow-up Google Books T116–T119 ha incontrato cinque
HTTP 429: la capacita' e' verificata su fixture, senza candidati reali da quel
provider. T120–T123 hanno completato quattro query esatte su Internet Archive
senza item trovati e senza leggere metadata item reali. T124 ha verificato
offline il PDF Istoreco; T125–T129 ne hanno prodotto il dossier interno di
indice, crediti e paginazione. La completezza resta indeterminata senza
attestazione editoriale indipendente e nessun documento probatorio e'
registrato. T130–T134 attestano che la pagina Istoreco dichiara il PDF
scaricabile, ma non la sua estensione; la variante del titolo resta da
riconciliare. I paragrafi seguenti conservano lo
stato di progettazione iniziale e gli snapshot intermedi.

Aggiornamento: T98 TXT e T99-T100 consegnati; T101-T102 aggiunti e verificati
su fixture come risoluzione edizioni e triage conservativo asset. Pilota T100:
31 opere, 0 edizioni e 0 full text verificati. Dettagli nella roadmap tecnica.

La proposta utente, valutata con l'architetto, estende la roadmap unica con
T93-T100: catalogo bibliografico/capability, adapter API, federazione/deduplica,
disponibilità, ranking/campagne, acquisizione/recupero testo, routing e pilota.
Dettagli e gate nella [roadmap tecnica](02-technical-roadmap.md); contratti e
diagramma nel [progetto](../digital-library-discovery-design.md).
T92 e la prima slice T93a sono completati; il resto di T93 non è selezionato.
La preview T93a è l'unico componente nuovo implementato. Registry unico, storage discovery separato
dal DB probatorio; autorizzazione live per fonte/query/attempt. OCR/pCloud
restano sospesi. Il target pilota di 50 monografie digitali non è bloccante.

## Milestone funzionale T91 — completata il 2026-11-28

Il launcher `memoria review claims-prepare` prepara una review queue da un
dettaglio online gia' acquisito e registrato con T90. T91a verifica il payload
del catalogo e compone claim/queue; T91b aggiunge diagnostica exact/not_exact
delle citazioni; T91c collega una trascrizione revisionata di immagine figlia
con parent e catalogo verificati. Gate solo offline, senza nuova review o
scritture canoniche. Dettagli in `02-technical-roadmap.md` e `../current-focus.md`.

## Milestone funzionale T90 — completata il 2026-11-28

L'architetto ha verificato un gap fra catture online gia' salvate e catalogo:
l'ID e la provenance del dettaglio non passano nel record registrato. Sviluppare
T90a, selezione di una cattura testuale da un report salvato e registrazione
tramite launcher con lo stesso ID, path, digest e provenance verificati. Il
primo gate usa fixture offline e un DB temporaneo, senza analisi di nuove
schede o ricerche live. T90a registra il testo selezionato, T90b una immagine
legata al parent, T90c la famiglia testo/immagini in modo atomico. I tre
incrementi sono completati; il successivo sviluppo T91 e' descritto sopra.
Un nuovo sviluppo resta da selezionare su richiesta e gap verificato.
Scope, test e stop in `02-technical-roadmap.md` e
`../current-focus.md`.

## Decisione source-first post-T84 — snapshot storico al 2026-11-24

Stato storico di partenza: T84 `completed` al 2026-11-21;
T53-T84 non vanno scelti di nuovo come backlog ordinario. Il valore atteso
e' acquisire **documenti identificabili, claim con provenance, revisioni e
feedback persistente** su persone, luoghi ed eventi. Lavoro OCR T41 e pCloud
T27/T28 sospesi senza data. Nessuna nuova golden run. Qualita' tecnica solo
se sblocca un caso reale, non come filone autonomo.

**Consegne riscontrate:** T85 stato documentale riallineato (chiusura integrale
originaria non attestata); T86 dossier da 3 documenti esistenti con review
pregresse; T87 vista con 4 link candidati; T88 un ciclo live chiuso con
`no_results` e utilita' DUBBIA; T89 report comparativo su 4 casi completato.
**Da dimostrare:** indipendenza archivistica a monte, risoluzione delle lacune
storiche, nuova evidenza dal feedback e ripetibilita' live su piu' casi.
Il solo caso con feedback live nella coorte e' Bendini. Il follow-up Bendini
del 22 novembre ha anch'esso zero documenti/claim nuovi e resta distinto dal
ciclo T88 del 21 novembre. I task chiusi non promuovono candidati a fatti.

Scheda offline Bianconcini/Bonvicini **fuori procedura e non validata** nel
run `bendini-formation-gap-offline-20261122`; precedente `completed/passed`
rettificato. Rianalisi tramite `memoria` nel run esterno
`bendini-formation-cli-recheck-20261122`: 3 testi estratti e quote-check
1/1, 1/1 e 9/9 exact sui set esistenti. **Analisi complessiva bloccata**:
lettura del manoscritto non validata nella rianalisi del 22 novembre.
Il 24 novembre, su autorizzazione esplicita, aggiunto `transcription-wizard`
al launcher: trascrizione manuale con provenance e review umana, verificata
solo su fixture sintetiche (12 test mirati e 14 di compatibilita'). Blocker
tecnico rimosso. Successiva sessione umana autorizzata: salvati trascrizione
del solo campo Formazione del recto e receipt nel run
`bendini-transcription-review-20261124-recto`; una `accept_transcription`,
`review_complete=true`, senza nota. Verso escluso, vecchia scheda ancora non
validata; nessuna accettazione di claim o scrittura canonica. Prossimo
candidato: confronto con il testo del portale per una decisione storica
distinta, non avviato. Nessuna riattivazione T41 o promozione automatica.
Gate originari, prove e limiti in `02-technical-roadmap.md`; input e stop in
`../current-focus.md`. Nessuna nuova ricerca autorizzata; OCR/pCloud e golden
run restano fuori dal prossimo passo. Le sezioni sotto conservano i criteri
e il contesto storico, non sono nuovi task da avviare automaticamente.


## Architettura di riferimento

La workspace e' organizzata in repository separati:

- `memoria-bootstrap`: metodo operativo, playbook, roadmap, decisioni e contratti;
- `memoria-engine`: codice installabile e testabile, inclusa la CLI Python `memoria`;
- `memoria-workspace`: descrittore della workspace, senza dati reali versionati;
- `memoria-knowledge`: conoscenza di dominio, glossari, criteri e modelli;
- `memoria-rules`: regole deterministiche di provenance, merge, review e validazione;
- `memoria-sources`: cataloghi, wrapper e metadata delle fonti.

Il workspace operativo reale resta esterno ai repository Git. Il backend locale
compatibile e':

```text
P:\Comune\Me.Mo.Ri.a
```

La destinazione architetturale non e' un drive specifico: il workspace e' una
risorsa logica con backend configurabile. Il backend locale resta la superficie
pratica per l'MVP; provider cloud futuri non devono bloccare la demo.

## Principio MVP

L'MVP non e' produzione automatica di schede pubblicabili definitive.

L'MVP deve dimostrare un percorso verificabile:

```text
documenti grezzi e fonti eterogenee
  -> documenti identificabili
  -> evidenze con provenance
  -> riconciliazione multi-fonte
  -> decisione dello storico
  -> scheda/profilo revisionabile e patch preview
  -> feedback di ricerca
  -> nuova interrogazione o esito documentato
```

Ogni output deve distinguere evidenza, proposta automatica, decisione umana e
stato di pubblicabilita'.

## Criteri obbligatori per l'MVP finanziatori

La demo e' finanziabile solo quando mostra nello stesso caso di studio:

1. almeno due documenti provenienti da fonti o famiglie documentali differenti;
2. una vista unica che mantiene provenance, divergenze e incertezze;
3. almeno una decisione storica esplicita su un claim;
4. almeno un `verified_fact` o equivalente esclusivamente preview;
5. almeno una `ProfilePatch` preview collegata a documento, claim e decisione;
6. almeno un feedback loop chiuso, dalla richiesta di nuova ricerca all'esito;
7. una sola run canonica e ripetibile usata da tutti gli artefatti della demo.

Il merge multi-fonte non significa appiattire le fonti. Significa ricondurre
claim compatibili o conflittuali allo stesso soggetto, conservando sempre il
contributo specifico di ciascun documento.

Il feedback loop non e' dimostrato dalla sola generazione di centinaia di query.
Deve esistere almeno un percorso auditabile:

```text
gap o conflitto
  -> decisione dello storico `request_more_sources` o equivalente
  -> piano di ricerca fonte-specifico
  -> esecuzione controllata
  -> nuovo documento/evidenza oppure `no_results` documentato
  -> aggiornamento della memoria di ricerca del profilo
```

## Decisione di direzione post-MVP — 2026-11-01

**Funding MVP concluso**: T29-T33 (golden run e pacchetto finanziatori) e
T34/T34b (migrazione profili) sono chiusi. T35-T40, T42, T43 e T44 forniscono
la base OCR/review; T41 resta distinto tra pilot empirico chiuso e gate
statistico formale non dimostrato. Le righe storiche sotto descrivono le
priorita' al tempo delle decisioni e non riaprono la golden run.

La sequenza T45-T52 ha completato il software e i percorsi documentati.
**Decisione successiva del 2026-11-14 (prevale sulle precedenti):**
T27/T28 pCloud e T41 OCR sono **sospesi**, senza avvio automatico. La nuova
sequenza di prodotto proposta è T53-T58: baseline del workspace operativo,
deduplicazione multi-attempt, dossier multi-fonte reale, relazioni tipizzate
Person/Place/HistoricalEvent, memoria incrementale e certificazione fonti.
Vedi `docs/current-focus.md` e roadmap tecnica per priorità, dipendenze e gate.
I KPI T49 incompleti si misurano su futuri run reali, non con fixture inventate.
Ogni modifica ai profili canonici resta soggetta a preview, review e audit.
Il gate statistico OCR resta distinto e rinviato; Q2 solo opportunistico.

Non confondere `provisional_auto_validated` con `human_verified` o un fatto
storico. Il cutoff T42 1.0 e' non discriminante; nessuna inferenza sul tasso
futuro di errori. Il data root reale e' esterno a Git.

## Sequenza roadmap aggiornata (storico fino al 2026-09)

1. Stabilizzare il perimetro post-migrazione. **Completato**.
2. Rendere `memoria-engine` installabile, testabile e diagnosticabile.
   **Completato**.
3. Separare codice, workspace, knowledge, rules e sources. **Completato**.
4. Esporre orientamento read-only tramite CLI Python. **Completato per il
   perimetro attuale**.
5. Definire il contratto della golden run finanziatori. **T29, prioritario**.
6. Produrre una run canonica con merge multi-fonte e artefatti coerenti. **T30**.
7. Chiudere almeno un feedback loop storico. **T31**.
8. Correggere incoerenze, test e presentazione della demo. **T32**.
9. Preparare il pacchetto finanziatori e il walkthrough. **T33**.
10. Ricostruire e migrare in modo controllato i 57 profili ancora marcati come
    legacy. **T34, nuova priorità**.
11. Chiudere operativamente la migrazione residua con revisione, dry-run,
    backup, rollback e audit. **T34b, completato**.
12. Riprendere il flusso del prodotto completo: post-MVP/Q2 secondo selezione
    roadmap; storage cloud e nuove fonti restano subordinati alle priorita'.
13. Rendere il flusso di acquisizione immagini, OCR e revisione dei candidati
    utilizzabile dalla CLI Python. La direzione e' ora T35-T40: evidenza
    strutturata PP-OCRv5, high-resolution tiling, struttura deterministica,
    Markdown derivato, reference/metriche, eventuale VLM selettivo e integrazione
    CLI.

Aggiornamento operativo 2026-09-11: T34b ha completato applicazione canonica,
backup, rollback metadata e audit post-run. La migrazione profili e' chiusa;
si puo' riprendere il flusso del prodotto completo.

## Direzione CLI

La superficie canonica futura e' il console script Python installabile
`memoria`, utilizzabile su Windows e Linux. I wrapper OS-specifici devono
progressivamente diventare facciate sottili.

Regola operativa: le modifiche agli artefatti e ai dati JSON operativi devono
passare dalla CLI o da un workflow CLI approvato, non dall'editing manuale dei
file. Fixture, test, import/migrazioni controllati ed eccezioni motivate sono
gli unici casi ammessi, sempre con validazione e audit.

Direzione generale post-MVP: la CLI Python installabile `memoria` deve diventare
l'unica superficie operativa per discovery, raccolta fonti, processazione,
review, consolidamento e produzione degli artefatti preview. I wrapper
PowerShell restano solo un ponte compatibile durante la migrazione; ogni nuovo
workflow va aggiunto alla CLI Python e i wrapper esistenti vanno sostituiti per
micro-incrementi verificabili.

Il flusso per immagini e documenti con elementi grafici deve distinguere
intake e tracciamento dei file, OCR, ricostruzione della struttura e
interpretazione. L'OCR attuale produce testo e diagnostica; un report Markdown
di stato non equivale a una trascrizione Markdown strutturata. Tabelle,
diagrammi e cartine richiedono capacità e verifiche dedicate. L'output può
proporre collegamenti e claim candidati, ma non promuovere fatti né modificare
profili canonici senza revisione umana.

Per l'MVP finanziatori, i workflow PowerShell gia' validati possono restare la
superficie operativa per le azioni preview che scrivono artefatti. La CLI Python
fornisce orientamento e stato read-only. La migrazione completa dei workflow non
deve ritardare T29-T33.

## Direzione OCR strutturato selezionata - 2026-09-20

Dopo i pilot Tesseract, PP-OCRv5, Qwen, PP-StructureV3 e Docling, il post-MVP
non prosegue aggiungendo framework in parallelo. La traiettoria scelta e':

```text
immagine
  -> PP-OCRv5 con regioni/geometria/confidence
  -> OcrPageEvidence
  -> struttura deterministica
  -> DocumentStructure
  -> Markdown derivato e revisionabile
```

Tesseract resta fallback/comparatore. VLM solo su crop ambigui e soltanto dopo
metriche con reference umana. PP-StructureV3 e Docling restano fuori dal
critical path. Il documento autorevole e'
`memoria-bootstrap/docs/ocr-structured-evidence-strategy.md`; la sequenza tecnica e' T35-T42.

## Stato corrente al 2026-11-14

- MVP finanziatori T29-T33 e migrazione legacy T34/T34b chiusi secondo gli
  artifact e il planner; la run canonica reale va comunque verificata sul data
  root esterno quando la si riesegue.
- OCR T35-T40, T42-T44: capacità implementate; T41 pilot provisional chiuso,
  gate formale 5%/95% aperto con campioni e holdout insufficienti.
- T45-T51: software e cicli operativi documentati completati; T49 conserva KPI
  non misurati (claim attribution, conflitti, token/costi, confronto sessioni).
- T52a-c completati. La priorità successiva è T53-T58 (vedi focus operativo).
  T27/T28 pCloud e T41 OCR sospesi; KPI T49 e Q2 non bloccano i pilot reali.
- I 18 profili fonte nel registry sono configurazioni: non equivalgono a 18
  fonti live verificate. Evitare ulteriori adapter legacy.
- Per i nuovi task usare la policy Codex 3.1 e il planner `current-work.json`.

## Fuori scope per la golden run

- produzione massiva di schede;
- pubblicazione automatica;
- risoluzione automatica dei conflitti storici;
- migrazione cloud massiva;
- nuove acquisizioni indiscriminate;
- modifica canonica dei profili reali senza backup, decisione e audit;
- presentazione di output preview come fatti pubblicabili.
