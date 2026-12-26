# Technical Roadmap

## Proposta tecnica Research Control Plane — 2026-12-26

Dopo la PR #28 (T170–T173 integrati secondo roadmap R2/R3):
T174 Research State; T175 Research Orchestration; T176 Scientific Integration;
T177 End-to-End Certification. Tutti proposti, non selezionati, dipendenti
nell'ordine e soggetti a review, mandato tecnico, integrazione e verifica
del predecessore. Contratti e gate in
[roadmap RCP](04-research-control-plane-roadmap.md), [design](../research-control-plane-design.md)
e [certificazione](../research-control-plane-certification.md).
Nessun cambio di stato storico o nuovi task eseguibili da questa sezione.

<!-- memoria-ops:status:start -->
## Stato tecnico — 24 dicembre 2026

### T167 — SourceDocument Acquisition Enrichment (completato; increment indipendente)

Estende il percorso T90 per arricchire un SourceDocument excerpt-only esistente con la cattura T90 già acquisita. La preview lega report, profilo, identità, file e sidecar; l’apply richiede `--expected-preview-sha256`. Conserva lo stesso `document_id`, l’associazione preesistente e la proiezione storica in un record append-only; verifica gli hash e usa compare-and-swap. Collisioni, mismatch e digest di preview non corrispondenti sono rifiutati. L’idoneità claim esistente è preservata e non avviene promozione.

Accettazione reale Bendini: `partigiani_italia:ea088cec48973a14`, run T49. Su copia SHA-256 verificata del database: preview, apply, retrieval e retry `already_enriched`; una associazione candidata preesistente e un record `source_document_acquisition`; `claim_eligible=false`. T90b/T90c continuano a riconoscere il genitore arricchito solo quando il record append-only verifica la transizione.

### T168 — Legacy OCR Evidence Bridge (completato; increment indipendente)

Deriva via CLI un manifest da originali, sidecar, `ProcessedDocumentText` esistenti e `OcrPageEvidence` T36, quindi registra riferimenti diagnostici nel medesimo Evidence Store. Non esegue OCR e non costruisce confidence, geometrie, attestazioni o trascrizioni mancanti. Verifica gli hash, le identità disponibili e la provenienza; segnala incompatibilità e rifiuta collisioni/duplicati. L’apply richiede `--expected-preview-sha256`, registra in transazione e il retry è idempotente. Il retrieval resta diagnostico, non validato e non promuovibile.

Accettazione reale RH 26-305: 108 originali/sidecar, 106 output Tesseract, 35 artefatti diagnostici T36, 107 immagini con almeno un output OCR e una senza; zero incompatibilità. Su copia SHA-256 verificata del database: 106 nuovi SourceDocument, due identità esistenti riusate e 141 record diagnostici; retry senza nuovi record. Retrieval verificato anche per entrambe le identità riusate e per l’immagine senza OCR.

T167 e T168 non hanno dipendenze reciproche nel codice: T167 riusa il binding T90; T168 integra artefatti T46/T36. Sono incrementi fratelli. La regressione indipendente è 55/55 test in sette moduli; i test mirati locali sono 20/20. Dopo il gate T169, l’apply operativo ha restituito T167 `enriched` e retry `already_enriched`; T168 `registered` per 108 SourceDocument, 141 record diagnostici, zero incompatibilità, e retry `already_registered` senza nuovi record. Retrieval finale: Bendini conserva la singola associazione e restituisce il record append-only; RH restituisce 141 record. `canonical_write_allowed`, `claim_promotion_allowed` e `claim_eligible` restano false. Nessuna nuova inferenza OCR. Ricevute T167/T168 e backup persistono fuori Git in `P:\Comune\Me.Mo.Ri.a\risultati\runs\document-lifecycle-live-20261224`; le ricevute di certificazione isolate restano in `P:\Comune\Me.Mo.Ri.a\risultati\runs\document-lifecycle-legacy-ocr-20261224`.

### T169 — Evidence Store Integrity and Verified Backup CLI (completato; autonomo)

Gap verificato il 24 dicembre 2026: il CLI `memoria` non espone un percorso supportato per eseguire integrity check e backup coerente di `evidence.sqlite`; `ops integrity` verifica lo stato AgentOps e `corpus index` opera soltanto sull’indice derivato. L’incremento aggiunge esclusivamente `memoria database integrity` e `memoria database backup`, con database SQLite sorgente non modificato, backup verso destinazione nuova e fuori dal repository, integrità e foreign key verificate, schema/conteggi confrontati e SHA-256 del backup restituito. Non include restore, migrazioni, riparazioni, scritture sullo store o modifiche ai gate T167/T168.

Accettazione superata: 7 test T169 e 27 test complessivi mirati T167/T168/T169; PASS sullo store operativo prima e dopo gli apply, foreign-key check vuoto, schema SHA-256 `271ad8a3cb3da30e01f9e4bb7f728a5039cbbcd19bd93ba1cd72cca6f5046ec3`. Backup online verificato prima degli apply in `P:\Comune\Me.Mo.Ri.a\risultati\runs\document-lifecycle-live-20261224\evidence-before-t167-t168-20261224.sqlite`, SHA-256 `0ece048e5e4c00ce3227be2e711b121b599475c83bd8d44ef1b3ca98e01a53a7`; schema e conteggi corrispondenti. Lo store finale ha 152 SourceDocument e 3.450 record evidenza, integrità PASS. T169 è un prerequisito operativo di sicurezza per gli apply, non una dipendenza funzionale tra T167 e T168. Nessuna riparazione, migrazione o promozione canonica.

### Chiarimento T41/T42 e governance OCR

T41 resta sospeso ed è il percorso di calibrazione OCR con reference e holdout. Il titolo task T42 è il ricalcolo CLI delle traduzioni con glossario versionato; non autorizza inferenza OCR né valida trascrizioni. Le note storiche nella sezione T41 che chiamano “T42” il consumer OCR provisional sono riferite al consumer scoped di soglia provvisoria e non al task T42 di traduzione. Da questo aggiornamento in poi il testo operativo usa “consumer OCR provisional” senza numero task. Ogni inferenza OCR richiede un mandato esplicito separato; discovery diagnostica e bridge riusano soltanto artefatti esistenti; validazione probatoria richiede il workflow e le reference umane previste. Nessuna autorizzazione OCR è ampliata.
<!-- memoria-ops:status:end -->

<!-- memoria-roadmap-source-first-20261212: begin -->
## Priorita' vigente — 2026-12-12

Le milestone tecniche riportate sotto conservano contratti e verifiche storiche.
Il backlog attivo di prodotto e' `03-research-delivery-roadmap.md` e il focus
breve in `../current-focus.md`. Non aprire nuove slice dal solo fatto che un
candidato tecnico e' descritto qui. Development Mode richiede richiesta tecnica
esplicita o gap del launcher riprodotto su caso di ricerca, gate e ritorno al caso.
T41 OCR e T27/T28 pCloud sospesi; niente refactoring generale o nuova golden run.
Il planner del 4 dicembre conserva completed/passed su fixture; non promuovere
fixture a esiti storici. Le sezioni sotto sono snapshot e contratti storici.
<!-- memoria-roadmap-source-first-20261212: end -->

Data di impianto: 2026-07-12; estensione bibliografica progettata il 2026-11-29

## Digital Library & Historical Source Discovery — T93-T100 (progettati)

**Stato corrente 2026-11-29:** T93a e T94–T145 consegnati nei perimetri
descritti sotto. Il follow-up T112–T115 ha cinque edizioni candidate da
quattro opere T100; T116–T119 hanno aggiunto Google Books ma il primo run
ha ricevuto cinque HTTP 429. T120–T123 hanno interrogato Internet Archive:
quattro query esatte completate, zero item trovati. Nessun asset o full text
verificato. T124 verifica offline il PDF Istoreco ma lascia la completezza
indeterminata e non lo collega alla coorte T100. T125–T129 aggiungono il
dossier editoriale interno (indice, crediti, paginazione, handoff); la prova
indipendente di completezza manca ancora. T130–T134 confrontano una pagina
istituzionale autorizzata con il dossier: PDF dichiarato scaricabile, variante
di titolo non risolta, nessuna estensione editoriale. T135–T139 aggiungono
handoff di review hash-bound e preflight dell'approval riferita all'asset:
il caso reale resta bloccato in assenza di decisione specifica, senza
acquisizione o promozione della completezza. T140–T144 registrano un solo
tentativo Open Library sul titolo Istoreco, scaduto per timeout; l'audit
offline distingue il fallimento di trasporto da zero risultati e mantiene
l'estensione indipendente mancante. T145 ha verificato la direzione con
l'architetto e ripetuto una volta la stessa query in un run separato: la
connessione si e' interrotta prima della risposta, ancora nessuna prova
editoriale. Il resto di T93
non e' chiuso. I paragrafi cronologici successivi restano snapshot storici.

Estensione richiesta dall'utente, revisionata con l'architetto il 2026-11-29.

**Stato aggiornato:** T94-T97 consegnati come capacità tecniche v1, con
gate offline e smoke live autorizzato. Primo provider live Open Library;
disponibilità integrale e affidabilità storica restano non verificate.
T98 è consegnato per TXT; T99 è il prossimo candidato, non avviato. Il catalogo conserva i risultati
di ricerca a livello opera senza dichiararli edizioni digitali consultabili.

**Stato successivo, 2026-11-29:** T99 e T100 consegnati; T101 e T102 aggiunti
dal gap osservato nel pilota e consegnati su fixture offline. T100 ha 31 opere
candidate e 0 edizioni digitali integrali verificate. Nessun task ulteriore
selezionato. Le frasi sopra che indicano T99 come candidato sono snapshot.

**Snapshot precedenti (storico, superati dalla consegna sopra):**
T93a è completato nel planner; T93 nel complesso resta aperto. T94-T97 sono
selezionati/in corso con sole slice offline; questa nota è uno snapshot storico.
T92 resta completato. Non avviare il successivo incremento
automaticamente. Non riaprire T41, T27/T28, T53-T89 o golden run.

**Aggiornamento T94-T97, 2026-11-29:** consegnate slice offline via launcher:
`bibliography adapter-preview`, `federate`, `availability`, `catalog-query`,
`rank`, `campaign` e `campaign-status`.
Adapter Open Library su risposte iniettate, federazione limitata a fixture,
snapshot JSON discovery, ranking e ledger SQLite atomico di attempt. Nessun
connettore live o probe esterno eseguito. I gate completi sotto restano aperti:
retry HTTP/429, cursori e budget per pagina/retry, verifica reale di asset e
diritti, piano/report completo di campagna e budget globale delle richieste.
Non qualificare
T94-T97 come milestone completate sulla sola base di queste slice.

Seconda slice offline: l'adapter conta pagine e retry 429/timeout entro un
budget iniettato; `campaign-plan` produce attempt da autorizzare e
`campaign-request` riserva atomicamente ogni richiesta nel ledger, con ID
idempotente. `campaign-status` riporta attempt e richieste consumate. Una
fixture di probe può superare i controlli di URL/MIME, ma l'asset resta
`UNVERIFIED` perché nessuna verifica operativa live è stata eseguita. Il
budget dell'orchestratore federato conta ancora chiamate provider, non le
richieste HTTP interne: collegare il ledger al transport prima di abilitarlo.

Contratti, AS-IS, Mermaid e modello in
[digital-library-discovery-design](../digital-library-discovery-design.md);
[inventario capability](../digital-library-source-inventory.md) e
[campagna pilota non eseguibile](../examples/digital-library-pilot.yaml).
Questa sezione è la sequenza canonica, non un filone di refactor generale.

### T93 — Catalogo bibliografico offline e capability assessment (P1; proposto)

**T93a consegnato 2026-11-29:** `memoria bibliography preview --input`
normalizza JSON locale in edizioni, holdings e assertion per campo. Due schede
con ISBN comune restano una edizione e due copie; titoli discordanti conservati.
Output deterministico su stdout, claim non eleggibili, nessuna rete/DB.
Capability assessment documentale resta nell'inventario; schema completo,
persistenza e assessment operativo restano per slice successive di T93.

- **Obiettivo/scope:** il launcher produce una preview bibliografica da fixture,
  distinguendo opera, edizione, holding e asset; inventario capability datato.
  Prima slice T93a: normalizzare due record sintetici della stessa edizione
  conservando due copie e provenienze, senza query di rete.
- **Dipendenze/componenti:** nessun task aperto obbligatorio; registry canonico,
  loader selettivo, nuovo modello bibliografico opzionale e entry point CLI.
  Set minimo previsto: modello/normalizzatore, comando launcher, fixture/test,
  eventuali campi opzionali nei livelli registry; nessun refactor connettori.
- **Deliverable:** schema versionato, assessment per capacità con evidenza e data,
  export preview deterministico e ID persistibili; catalogo discovery separato
  dal DB probatorio. Nessuna fonte nuova attivata solo perché nel seed.
- **Test/DoD/accettazione:** fixture offline con due record/una edizione/due
  holdings; stessi input stessi ID/output; valori mancanti non inventati;
  provenienza per campo; metadati `claim_eligible=false`; catalogo probatorio
  hash immutato; test loader persona preesistente e subprocess del launcher.
- **Rischi/limiti/stop:** identità bibliografica incompleta rimane candidata;
  stop se servono profili fittizi, API non documentate o cambi distruttivi al
  registry. Endpoint esterni mancanti -> DEFERRED, senza bloccare il gate offline.

### T94 — Contratto bibliografico e primi adapter API (P1; proposto)

Consegna tecnica v1 del 29 novembre: adapter Open Library, risoluzione metadata
con identità vincolata, registry a quattro livelli, timeout/cache/retry/budget.
Internet Archive resta DEFERRED come connettore di ricerca indipendente.

- **Obiettivo/scope:** search/getMetadata/capabilities bibliografici senza
  modificare `SourceConnector.search_person`; Open Library primo candidato,
  Internet Archive dopo assessment di search/paginazione. Il secondo adapter
  non blocca il primo se resta DEFERRED con motivazione.
- **Dipendenze/componenti:** T93, factory/transport e livelli registry esistenti;
  policy per fonte, timeout, cache, budget, errori tipizzati e retry limitati.
- **Deliverable:** interfaccia opzionale, un adapter verificato offline e
  mapping capability; operazioni non supportate esplicite. Nessun fetch implicito.
- **Test/DoD/accettazione:** almeno due pagine simulate, cursor finale, campo
  mancante, 429/Retry-After, timeout e payload invalido; limite retry rispettato,
  zero richieste senza autorizzazione, regressione della ricerca persona.
- **Rischi/limiti/stop:** API drift/auth/quote; stop su termini ignoti o richiesta
  di aggiramento. Probe live separato autorizzato; fixture sufficienti al gate.

### T95 — Ricerca federata, normalizzazione e deduplica (P1; proposto)

Consegna tecnica v1: federazione di provider iniettati con isolamento degli
errori e attribution guard, normalizzazione e deduplica conservativa. Un solo
provider live (Open Library); gli altri provider sono testati con fixture.
Nel runner live ogni pagina/retry passa dal ledger, non dal contatore delle
chiamate provider del comando fixture `federate`.

- **Obiettivo/scope:** piano multisorgente, fan-out limitato e risultati
  normalizzati, query expansion controllata e deduplica per livello.
- **Dipendenze/componenti:** T93-T94, normalizzatore, orchestratore e cache;
  due fonti sintetiche ammesse se secondo provider reale non verificato.
- **Deliverable:** report per fonte/attempt, cluster conservativi, holdings e
  assertion discordanti preservati; ordine e config hash riproducibili.
- **Test/DoD/accettazione:** due provider, uno in timeout e uno con risultati;
  esito parziale; stesso ISBN con due copie, due edizioni da non fondere,
  titolo simile senza ID resta candidato; zero merge di identità storiche;
  cursore ripetuto arrestato e budget globale mai oltrepassato.
- **Rischi/limiti/stop:** filtri diversi dichiarati; stop su perdita di
  provenienza o espansioni oltre budget, non su indisponibilità di una fonte.

### T96 — Disponibilità digitale e catalogo persistente (P1; proposto)

Consegna tecnica v1: snapshot discovery separati, lookup hash-bound,
assessment conservativo e `asset-probe` su domini pubblici ammessi con max
1024 byte, redirect vietati, controllo MIME/prefix. Reachability non equivale
a testo integrale: se mancano prova di completezza/diritti, accesso e permesso
restano ignoti. Nessuna disponibilità reale integrale attestata nel run live.

- **Obiettivo/scope:** distinguere consultabilità, scaricabilità e strato
  testuale; persistere snapshot/assessment in storage discovery esterno separato.
- **Dipendenze/componenti:** T93-T95, resolver asset, policy diritti e probe
  controllato. HathiTrust candidato lookup ID, non keyword search.
- **Deliverable:** access/text/download status distinti, metodo/data/scadenza,
  evidenze di formato e scope geografico; stato tecnico VERIFIED non storico.
- **Test/DoD/accettazione:** metadata-only, preview, prestito, restricted,
  scan-only, text layer, URL rotto e non verificato; 200 HTML non scambiato per
  PDF; redirect fuori allowlist bloccato; cache scaduta non prova accessibilità;
  query catalogo dal launcher e fingerprint del DB probatorio invariato.
- **Rischi/limiti/stop:** diritti sconosciuti impediscono download, HEAD non
  dimostra completezza; stop su probe non autorizzato, nessun OCR o download bulk.

### T97 — Ranking deterministico e campagne riprendibili (P1; proposto)

Consegna tecnica v1: piano, ranking v1 su metadati, ledger persistente con
limiti di richieste e tempo, cache 24h, resume, report JSON con byte/richieste/
record/token e costi ignoti espliciti. Due worker rispettano il budget condiviso.
Live autorizzato da launcher: 42 record in 2 richieste, 7196 byte, ripresa senza
nuove richieste in `t94-t97-openlibrary-20261129-v2` nel data root esterno.

- **Obiettivo/scope:** ordinare rilevanza e novità con motivazioni; campagne
  persistenti con query/attempt ledger, budget e checkpoint, senza LLM di default.
- **Dipendenze/componenti:** T95-T96, riferimenti plan/outcome esistenti dove
  compatibili, nuovo aggregato campagna separato dalle decisioni dello storico.
- **Deliverable:** plan/resume/status/report via launcher, pesi versionati,
  metriche richieste/cache/byte/token/costi; ignoti espliciti.
- **Test/DoD/accettazione:** stesso input stesso ranking; ripresa dopo crash
  senza ripetere conclusi o azzerare costi; budget prenotato prima della rete,
  due worker non superano il limite; stop su deadline/plateau/cursor ciclico;
  token LLM zero nel profilo iniziale. Autorizzazioni per fonte/query/attempt.
- **Rischi/limiti/stop:** live non perfettamente riproducibile, snapshot sì;
  score tematico non è affidabilità storica; stop su budget esaurito o scope
  cambiato, nessuna ricerca aggiuntiva per raggiungere una quota arbitraria.

### T98 — Acquisizione autorizzata e recupero del testo (P1; proposto)

**T98 consegnato (2026-11-29), prima capacità TXT:** `memoria bibliography
acquire-text --input <approval.json> --database <catalog.sqlite> --run-dir
<run> [--apply]` verifica approval, diritti, scadenza, SHA-256 originale e
binding a snapshot discovery hash-bound; registra in transazione SearchRun e
SourceDocument con ID del documento distinto per asset/holding. Conserva i byte
originali, crea indice testuale separato e receipt; `retrieve-text --input
<acquisition-receipt.json> --database <catalog.sqlite> --query <testo>` recupera
il passaggio con offset dopo ricontrollo di originale, indice, catalogo e
provenance. INDEXED solo dopo questi output. Tutti i claim restano non eleggibili;
nessuna review o scrittura canonica. Verificato dal launcher su fixture TXT,
DB temporaneo e consumer `resolve_source_documents`; PDF/EPUB/ALTO restano
DEFERRED per parser dedicati, non inclusi nel gate TXT. Nessun asset reale
acquisito in questa sessione.

- **Obiettivo/scope:** da asset selezionato a originale/SourceDocument e testo
  recuperabile con locator; prima slice TXT, nessun catalog record come contenuto.
- **Dipendenze/componenti:** T96-T97, catalogo documentale e registrazione,
  estrazione testo esistente, adapter compatibile con consumer T90-T92.
  Nessun blocco su review reale precedente; usare fixture e DB temporaneo.
- **Deliverable:** approval e acquisition receipt, SHA-256 dei byte originale e
  derivato separati, record/edizione/holding/asset/document binding. Consumer
  minimo di ricerca testuale se non riusabile; INDEXED solo dopo verifica.
- **Test/DoD/accettazione:** fixture TXT dalla selezione al recupero effettivo di
  un passaggio, source_document_id/hash/locator corretti; rifiuto su manomissione,
  diritti sconosciuti e approval scaduta; retry senza copie duplicate; handoff
  consumer compatibile e claim sempre unreviewed. Nessun profilo persona fittizio.
- **Rischi/limiti/stop:** parser attuale non attesta PDF/EPUB/ALTO; adapter per
  ciascun formato richiede fixture/gate autonomi, altrimenti ACQUIRED/DEFERRED.
  Stop su data root non disponibile, formato inatteso o impossibilità di binding.

### T99 — Routing interno, catalogo, live e ibrido (P1; proposto)

**Consegna 2026-11-29:** `memoria bibliography route --input` espone quattro
modalità con tipi risultato e provenance distinti. Un corpus interno vuoto
propone il live; `external_live` richiede `execute_live`, autorizzazione,
config campagna e query coerente. Test launcher e quattro modalità su fixture.

- **Obiettivo/scope:** quattro modalità esplicite dal launcher, con etichetta
  risultati non acquisiti e proposta live quando il corpus interno è insufficiente.
- **Dipendenze/componenti:** T95-T98; censire entry point effettivi, poi dispatcher
  minimo (nessun router generale già attestato). Aggiornare playbook operativi.
- **Deliverable:** routing osservabile e report per modalità; internal e
  external_catalog senza rete, live/hybrid entro autorizzazione e budget.
- **Test/DoD/accettazione:** quattro percorsi offline simulati, rete default off;
  insufficienza interna -> needs_authorization; metadati non citati come contenuto;
  esito esterno parziale visibile, compatibilità dei comandi esistenti.
- **Rischi/limiti/stop:** non inventare confidenza delle risposte o fallback live;
  stop su perdita di source attribution o attivazione rete implicita.

### T100 — Campagna pilota e valutazione (P2; proposto)

**Consegna 2026-11-29:** cinque query Open Library nel run esterno
`t100-resistance-er-pilot-20261129`: 5 richieste, 31 opere uniche, quattro
query completate e una (`Battaglia di Purocielo`) fallita per reset della
connessione. Report `pilot-evaluate` con 0 edizioni monografiche distinte
e 0 testi integrali verificati; target 50 non bloccante. Periodici/articoli/
archivi restano `unclassified`, non classificati artificialmente a zero.
Il fallimento locale non ha interrotto le altre query. Nessuna acquisizione.

- **Obiettivo/scope:** Resistenza italiana – Emilia-Romagna 1943-1945, target
  indicativo 50 edizioni monografiche distinte integralmente consultabili;
  opere/copie separate, periodici/articoli/archivi in corsie proprie.
- **Dipendenze/componenti:** T97 e gate tecnici; T99 per esercitare anche il
  routing ibrido, T98 per acquisizioni approvate. Fonti/credenziali e singoli
  source/query/attempt approvati; discovery-only non obbliga a scaricare i
  50 risultati e non dipende dal completamento di T98/T99.
- **Deliverable:** config versionata, piano approvabile, report con snapshot,
  consultabilità verificata/ignota, copertura geografica/tematica, metriche e limiti.
- **Test/DoD/accettazione:** dry-run offline prima di rete; report sintetico
  chiudibile anche sotto 50 per budget/query esauriti; zero retry esclusi;
  review umana della selezione distinta dalla review dei claim e dell'utilità.
- **Rischi/limiti/stop:** zero garanzia su numerosità, diritti e disponibilità;
  stop per budget, plateau, query esaurite, cancellazione o policy error.
  Senza autorizzazioni reali resta pianificato/non eseguito, non «pilota riuscito».

Gate comune: nessuna promozione da SourceResult o metadato a fatto; provenance,
confidence e review status espliciti dove applicabili; fonti unavailable non
bloccano incrementi tecnici su fixture. Una approval di acquisizione non accetta
claim. Nessuna implementazione o campagna reale avviata da questo documento.

### T101 — Risoluzione opera → edizione identificabile (P1; nuovo gap pilota)

Gap verificato T100: 31 record Open Library sono opere; nessuna edizione
qualificata può essere contata. `bibliography edition-resolve` consuma un work
ID e una risposta dell'endpoint editions tramite fixture, con limite 1–25,
identità `/books/OL…M`, opera parent e provenienza. Due edizioni della stessa
opera restano distinte; ID mancante respinto; nessun ISBN di una lista work
attribuito automaticamente alla prima edizione. Gate: launcher e test mirati
offline, nessuna rete necessaria per la capacità tecnica. L'uso live per le
31 opere è una campagna distinta e limitata, non eseguita qui.

### T102 — Triage asset per edizione senza falsa disponibilità (P1; nuovo gap pilota)

Gap verificato T100: asset e diritti non sono ancora valutati a livello della
singola edizione. `bibliography edition-availability` collega candidato
edizione, probe e base dei diritti; un prefisso raggiungibile con permesso
concorde resta `UNVERIFIED` per completezza e testo ricercabile. Gate: fixture
con probe/diritti concordi e discordi, launcher, nessun conteggio improprio
nel target 50. T102 prepara la verifica successiva dell'intero asset, non
certifica disponibilità integrale; download e indicizzazione richiedono T98.

### T103 — Acquisizione PDF con livello testuale (P1; completato 2026-11-29)

Gap verificato dopo T98/T102: il bridge accettava soltanto TXT, mentre una
monografia regionale identificata è disponibile come PDF. `memoria bibliography
acquire-pdf` riusa approval, diritti, snapshot e hash di T98, conserva il PDF
originale e registra un SourceDocument non revisionato. `retrieve-text` verifica
di nuovo originale, indice, catalogo e provenance e restituisce pagina PDF e
offset di carattere. Sono supportati solo PDF con livello testuale esistente,
fino a 200 pagine e 30 MB; nessun OCR, claim o scrittura canonica. Gate su
fixture PDF a due pagine, rifiuto del PDF senza testo, manomissione, retry,
compatibilità TXT e registry Istoreco a quattro livelli. Il download reale del
*Dizionario della Resistenza nell'Emilia nord-occidentale* è conservato fuori
da Git con hash; non è stato registrato nel catalogo probatorio senza approval
esplicita riferita all'asset.

### T104 — Draft di acquisizione da asset selezionato (P1; completato 2026-11-29)

`memoria bibliography acquisition-draft --input <selection.json>` verifica
holding, edizione, asset, diritti dichiarati, URL HTTPS, snapshot e file locale;
calcola lo SHA-256 e restituisce una bozza `approved=false`, senza DB o rete.
La base dei diritti deve essere la pagina istituzionale della holding. La bozza
ha approval ID `pending-specific-approval` e non può essere applicata cambiando
soltanto il flag. Gate: launcher su fixture e PDF Istoreco reale; nessuna
registrazione probatoria del volume senza approval specifica.

### T105 — Copertura testuale PDF per pagina (P1; completato 2026-11-29)

`memoria bibliography pdf-coverage --input <asset.json>` verifica hash e PDF
locale, riporta pagine con/senza testo e stato `complete`, `partial` o `none`.
Receipt, indice e risultati conservano `text_coverage_status`; non esegue OCR
né inventa il testo delle pagine vuote. Gate su fixture a due pagine, incluso
PDF senza livello testuale; il volume Istoreco risulta 82/82
pagine con testo, in sola lettura.

### T106 — Occorrenze multiple in un documento (P1; completato 2026-11-29)

`memoria bibliography retrieve-matches --input <receipt.json> --database
<catalog.sqlite> --query <testo> [--limit N]` restituisce fino a 50 passaggi
con locator e pagina PDF dopo la verifica di receipt, originale, indice,
SourceDocument e provenance. Espone `truncated` se restano altre occorrenze.
`retrieve-text` conserva il contratto della prima occorrenza. Gate su TXT e
PDF sintetici con più hit e manomissione.

### T107 — Ricerca su corpus esplicito di documenti acquisiti (P1; completato 2026-11-29)

`memoria bibliography search-corpus --input <manifest.json> --database
<catalog.sqlite> --query <testo> [--limit N]` accetta 1–20 receipt esplicite,
verifica ogni documento e restituisce risultati attribuiti a source, titolo,
URL, `source_document_id`, hash e locator. Rifiuta duplicati e fallisce se
anche una receipt non supera i controlli; limite globale di 50 hit. Nessuna
ricerca live, claim o scrittura canonica. Gate launcher su due documenti e
tampering del secondo.

### T108 — Lettura di pagine PDF acquisite (P1; completato 2026-11-29)

`memoria bibliography read-pdf-pages --input <receipt.json> --database
<catalog.sqlite> --start-page N --end-page M` legge 1–5 pagine dopo verifica
di originale, indice, receipt e SourceDocument. Restituisce testo e SHA-256
per pagina, titolo, URL, source ID e stato della copertura. Un range fuori dal
documento fallisce; nessun OCR o claim. Gate dal launcher su PDF sintetico a
due pagine.

### T109 — Acquisizione EPUB con spine XHTML (P1; completato 2026-11-29)

`memoria bibliography acquire-epub --input <approval.json> --database
<catalog.sqlite> --run-dir <run> [--apply]` riusa il gate di approval T98.
Verifica ZIP/OCF, `mimetype`, `container.xml`, manifest e ordine dello spine,
estrae solo XHTML locale e conserva gli href dei capitoli nel locator. Limiti:
30 MB archivio, 50 MB di contenuto dichiarato, 100 sezioni, 2 MB per XHTML;
EPUB cifrati o spine non XHTML rifiutati. Nessun numero di pagina fittizio,
OCR, claim o nuova fonte live. Gate su EPUB a due capitoli, retry,
manomissione dell'indice e path che esce dal container. L'ordine dello spine
segue [EPUB 3.3](https://www.w3.org/TR/epub-33/).

### T110 — Ricerca con confini di parola (P1; completato 2026-11-29)

`retrieve-matches` e `search-corpus` accettano `--whole-word`; il risultato
indica `match_mode=whole_word` o `substring`. Il controllo evita che `Roma`
trovi `Romagna`, senza stemming, lemmatizzazione o disambiguazione storica.
Gate launcher su entrambi i comandi; il comportamento esistente resta il
default.

### T111 — Packet di passaggi selezionati (P1; completato 2026-11-29)

`memoria bibliography citation-packet --input <selection.json> --database
<catalog.sqlite>` accetta 1–20 passaggi con receipt, offset e quote attesa.
Ricontrolla originale/indice/catalogo e match testuale esatto, rifiuta span
tra pagine o sezioni e produce quote, locator, `source_document_id`, source,
URL, hash e digest del packet. Metodo e confidence restano espliciti;
`review_status=unreviewed`, `claim_eligible=false`. Non è un EvidenceClaim né
una decisione dello storico. Gate su quote esatta, quote discordante e indice
alterato.

### T112–T115 — Follow-up del campione T100 (completati 2026-11-29)

T112 seleziona cinque work ID gia' nel report T100 e usa `memoria bibliography
edition-campaign-run --input <config.json> --run-dir <run-esterno>`. La config
nomina `pilot_report_path`, `work_ids`, `source_id=open_library`,
`authorized=true`, `max_requests` (1–5) e `edition_limit` (1–25). Il runner
vincola IDs al report T100, registra ogni tentativo in SQLite prima della
richiesta, non ritenta automaticamente e rifiuta modifiche a config/report
al resume. T113 conserva per ogni edizione ID, pagina fonte, ISBN candidati,
data osservazione e, se presenti, identificativi Internet Archive come soli
lead. T114 assegna `metadata_only` o `asset_lead_unverified` con stop reason;
nessuno dei due prova diritti, asset completo o testo consultabile. T115
valuta edizioni distinte una sola volta; monografia richiede evidenza di
classificazione e full text richiede anche hash dell'asset completo e diritti
verificati. Il report storico T100 resta immutato.

Run reale: primo tentativo, 5/5 errori del filtro rete locale; secondo run,
5 richieste, 4 work risolti, 1 timeout, 5 edizioni candidate distinte,
0 lead asset e 0 full text verificati. Target 50 non raggiunto, non bloccante.
Nessuna acquisizione o promozione probatoria. Gate: fixture budget/resume,
deduplica, fail-closed, launcher, lint e planner validator.

### T116–T119 — Seconda fonte catalografica (capacita' completate 2026-11-29)

T116 registra Google Books nei quattro livelli del source registry e usa
l'API pubblica dei volumi, senza chiavi o scraping. T117 aggiunge `memoria
bibliography cross-catalog-run --input <config.json> --run-dir <run-esterno>`:
la config nomina `edition_report_path`, 1–5 `edition_ids` presenti nel report
T112, `source_id=google_books`, `authorized=true`, `max_requests` 1–5. Una
query per edizione (ISBN se presente, altrimenti titolo); ledger SQLite e
cache delle risposte, config/report immutabili al resume, nessun retry
automatico. T118 collega solo ISBN esatto come `identifier_match`; titolo
resta `manual_title_review`. `accessInfo` conserva paese, viewability,
publicDomain e disponibilita' dichiarata di PDF/EPUB, senza promuovere
`ALL_PAGES` a full text verificato o permesso di download. T119 produce
valutazione deduplicata dei candidati Google Books e dei motivi di arresto.
Nessun SourceDocument o claim nasce dalla lista volumi.

Run reale: cinque richieste per cinque edizioni T100, tutte HTTP 429 del
provider; zero candidati reali, zero full text. Il resume non ha aggiunto
richieste. Gate su fixture per registry, match, viewability, budget, cache,
resume e launcher. Il limite reale del provider resta aperto: i 429 non
autorizzano a inferire assenza di copie digitali.

### T120–T123 — Internet Archive su campione T100 (capacita' completate 2026-11-29)

T120 aggiunge Internet Archive al registry a quattro livelli e usa Advanced
Search JSON e Metadata API ufficiali. T121 espone `memoria bibliography
archive-campaign-run --input <config.json> --run-dir <run-esterno>`:
cinque `edition_ids` dal report T112, quattro titoli distinti, query
`title:"..." AND mediatype:texts`, cinque risultati massimi per query.
T122 legge al massimo due metadata item con titolo normalizzato uguale e
registra solo file originali PDF/EPUB/TXT come lead, senza scaricarli o
inferire diritti. T123 valuta item e file distinti, conservando gli errori.
Config/report immutabili, ledger e cache nel data root, un GET al secondo,
massimo quattro search e due metadata GET, nessun retry automatico.

Run reale: 4/4 search riuscite e `numFound=0` per ciascuna; nessuna metadata
GET necessaria, 4/6 richieste usate, zero item/file lead e zero full text.
Il risultato e' circoscritto a queste query esatte. La lettura dei metadata
item e' stata verificata solo con fixture. Nessuna acquisizione o promozione
probatoria.

### T124 — Audit bibliografico di una pubblicazione Istoreco (completato 2026-11-29)

Su indicazione della review architetturale, un solo caso territoriale positivo
prende il posto di nuove ricerche generiche. `memoria bibliography
publication-audit --input <approval-draft.json>` ricostruisce il draft dal
catalog snapshot, confronta edizione/holding/asset/hash, riusa `pdf-coverage`
e restituisce excerpt con locator e digest delle pagine iniziali/finali.
Conserva autori dichiarati e presenza nelle pagine iniziali, tipo candidato,
stato identita' e completezza, prova mancante, `source_document_id=null`,
`review_status=unreviewed`, `claim_eligible=false`. Non fa rete o DB write.

Sul PDF Istoreco reale: 82/82 pagine con testo, titolo e quattro autori della
scheda nelle pagine iniziali; la pagina editoriale elenca anche altri
contributori. L'ultima pagina contiene abbreviazioni. Identita' del titolo
corroborata; completezza `undetermined` per mancanza di confronto
indipendente con l'estensione pubblicata. Nessuna edizione integrale
qualificata o modifica ai contatori T100. L'approval di registrazione resta
separata. Gate su fixture titolo, possibile estratto, hash/binding alterati,
launcher reale e assenza di DB write.

### T125–T129 — Dossier editoriale offline Istoreco (completati 2026-11-29)

T125 `memoria bibliography publication-pages --input <draft.json> --pages
N [N...]` legge fino a cinque pagine PDF non registrate dopo verifica di
snapshot, asset e hash; restituisce testo limitato, locator e digest di pagina.
T126 estrae i riferimenti `p.` da 1–6 pagine di indice selezionate. T127
confronta la lista `Autori:` di una pagina crediti con gli autori della
scheda, lasciando `unresolved` una lista non interpretabile. T128 confronta
massimo riferimento dell'indice, numero stampato nell'ultima pagina PDF e
backmatter; `consistent_candidate` e' soltanto concordanza interna. T129
`publication-dossier --input <draft.json> --index-pages N... --credits-page
N` restituisce il dossier con digest, provenance e handoff distinto dalla
coorte T100; `independent_extent_status=missing`, `source_document_id=null`,
`review_status=unreviewed`, nessun conteggio di monografie integrali.

Run reale: 82 pagine PDF con testo; 128 riferimenti nell'indice, massimo 76;
ultima pagina numerata 76, offset preliminare candidato 6; 13 autori candidati
nel PDF, quattro nella scheda sintetica. La completezza esterna e i crediti
editoriali richiedono confronto umano con una fonte istituzionale indipendente.
`pages.json` e `dossier.json` sono nel data root esterno. Nessun download,
registrazione, claim o canonico. Gate su fixture indice coerente/discordante,
crediti mancanti, estratto, hash alterato e launcher reale.

### T130–T134 — Evidenza istituzionale e packet di decisione (completati 2026-11-29)

T130 conserva fuori Git un'osservazione breve della pagina Istoreco e un
ledger di un solo accesso autorizzato; il risultato web era una copia cache
con crawl indicato circa tre settimane prima. `memoria bibliography
institutional-evidence --input <manifest.json>` verifica URL, data,
assertion/locator e digest del ledger senza riaprire la pagina. T131 lega
questa pagina al rights basis del draft, distinguendo l'URL PDF gia' presente
nello snapshot precedente dal link corrente non riverificato. T132 confronta
titolo istituzionale e titolo PDF senza risolvere per somiglianza; la pagina
usa "Emilia occidentale", il PDF "Emilia nord-occidentale". T133 distingue
l'affermazione istituzionale di PDF consultabile/scaricabile dalla prova
dell'estensione: la pagina non dichiara numero di pagine o crediti completi.
T134 `publication-source-packet --input <manifest.json>` lega evidenza,
draft, dossier e hash in un handoff con `approved=false` concettuale,
`source_document_id=null`, `review_status=unreviewed`, nessun conteggio
di monografie complete e nessun collegamento automatico a T100.

Run reale: un solo accesso autorizzato, poi solo confronti offline dal launcher.
`decision-packet.json` conserva titolo diverso non risolto, disponibilita'
dichiarata da copia cache, completezza `undetermined`, approval specifica
ancora assente. Test su variante, estensione dichiarata coerente/discordante,
tampering di pagina/ledger/dossier/draft e launcher. Nessun download,
SourceDocument, claim, review simulata o canonico.

### T140–T144 — Audit catalografico indipendente (completati 2026-11-29)

T140: `campaign-run` Open Library con titolo esatto del PDF Istoreco,
`max_requests=1`, `max_pages=1`, ledger/cache/report fuori Git. Il tentativo
reale e' scaduto per timeout: una richiesta, zero risposte cache, zero record.
T141–T144: `independent-catalog-audit` lega config, richiesta nel ledger,
outcome salvato, packet istituzionale e handoff di review; distingue
`transport_failed`, `no_results_for_query` e lead a livello opera. Anche un
titolo uguale su fixture resta `work_level_unreconciled` e non attesta
estensione o crediti dell'edizione. Il packet reale conserva completezza
`undetermined`, zero monografie integrali qualificate e approval pendente.
Nessun retry, download, SourceDocument, claim o decisione simulata.

### T145 — Review architetturale e retry Open Library (completato 2026-11-29)

L'architetto conferma il contratto source-first: T124–T134 hanno aggiunto
elementi editoriali concreti, T135–T144 soprattutto tracciabilita'. La
completezza indipendente resta ignota; altri audit o handoff dello stesso
packet non la risolveranno. Il retry esplicito Open Library usa un nuovo
ledger e budget di una richiesta/una pagina. La connessione si interrompe
con `WinError 10054`, senza cache o record; `independent-catalog-audit`
conferma `transport_failed`. Nessun retry ulteriore, download, SourceDocument,
claim o approval. Prossima slice solo se emerge una scheda di edizione
indipendente con collazione e crediti attribuiti, altrimenti review umana
sulla lacuna senza qualificare il PDF come pubblicazione completa.

### T146–T150 — Ricerca di scheda SBN (parziale, nessuna edizione pertinente)

T146 verifica la documentazione ufficiale OPAC SBN: Z39.50 su porta 2100/3950,
database `nopac`, record UNIMARC/MARC21/SUTRS; la porta 2100 e' raggiungibile.
T147 usa il primo dei due accessi web inizialmente autorizzati: titolo esatto Istoreco, `Tutti i campi` e
`Tutte le parole`. La pagina mostra `Nessun risultato trovato`; ledger e
osservazione sono nel data root esterno. L'accesso condizionato a
una scheda pertinente non e' stato usato. Dopo nuova autorizzazione utente, la variante istituzionale
`Emilia occidentale` non ha dato risultati via web. Z39.50 ha restituito
zero record per quella variante completa e 37 per il titolo corto
`Dizionario della Resistenza`. Un solo record letto: Einaudi 2006,
`XXVI, 1060 p.`, curatori Collotti/Sandri/Sessi, diverso dall'edizione
Istoreco. Gli altri 36 non sono stati letti. In T146–T150 il client di prova
era fuori Git; l'integrazione nel launcher e' la successiva T151. T148 ha
escluso solo il record letto; T149–T150 non possono confrontare collazione e
crediti dell'edizione Istoreco o chiudere review. Completezza `undetermined`,
zero monografie integrali qualificate, nessun SourceDocument, claim, canonico
o approval.

### T151 — client Z39.50 nel venv e comando bounded (completato)

Il gap era operativo: la prova T146–T150 dipendeva da un client PyZ3950
temporaneo con correzioni Python 3.13. L'installer fissa commit PyZ3950 e PLY
3.11, applica tre correzioni regex CCL e verifica l'import nel venv.
`memoria bibliography z3950-search` vincola host/database/query, un dispatch e
un record SUTRS massimo; salva config, ledger e report nel data root e rifiuta
retry di tentativi interrotti. Fixture e prova live del launcher: la query
`ti="Dizionario della Resistenza"` ha restituito 37 record, uno letto con
una richiesta. Il comando non qualifica un record come SourceDocument o claim;
la scheda dell'edizione Istoreco con collazione e crediti resta da reperire.

### T152 — lettura bounded del result set SBN (completato)

Il launcher legge fino a dieci record di un result set con una richiesta,
conservando posizione e hash di ogni testo SUTRS. Test offline e run live:
37 risultati per il titolo corto, 10 letti, nessun titolo Istoreco nei primi
dieci. I 27 non letti restano ignoti; nessuna promozione probatoria.

### T153 — ispezione offline SUTRS (completato)

Il launcher verifica config, ledger, report, indici e hash delle schede T152,
poi estrae titolo proprio, edizione, pubblicazione, descrizione fisica, nomi
e identificativo con riga di provenienza. Dieci schede ispezionate nel run
T152 senza rete. Il packet non risolve l'identita' Istoreco e non crea claim.

### T154 — confronto SBN/Istoreco circoscritto (completato)

Il launcher ricalcola packet Istoreco e ispezione SUTRS, confronta i titoli
propri delle schede lette con le due varianti attribuite e conserva campi,
righe e hash. Sul run reale: 10 schede confrontate, zero candidati per titolo,
27 non lette. L'esito riguarda solo il sottoinsieme: identita' dell'edizione,
estensione editoriale e completezza del PDF restano irrisolte; nessun claim,
SourceDocument, review o approval.

### T155 — offset Z39.50 bounded (bloccato sul Search SBN)

Il launcher supporta `start_index` e indici assoluti, con fixture offline e
ledger hash-bound. Il limite `max_requests=1` riguarda Search; per leggere
fino a dieci schede il client puo' emettere fino a dieci Present. Due run
separati per gli indici 10–19 hanno raggiunto il timeout prima dei record;
nessun retry automatico. Il CLI segnala il fallimento con exit code 2.
T156–T157, che richiedono gli intervalli residui e la copertura verificata,
non sono avviati. Il blocco e' di trasporto, non evidenza di assenza in SBN.
Nel controllo successivo le porte 2100/3950 risultano raggiungibili via TCP;
un tentativo sulla 3950 scade e quello diagnostico sulla 2100 supera
l'inizializzazione ma scade in fase Search. Il problema e' esterno al parser
di offset; nessun record 10–36 e' stato acquisito. Il client registra la fase
del fallimento per i run futuri. Resta necessario un nuovo result set SBN o
una scheda indipendente fornita dallo storico prima di T156–T157.

## T92 - apertura del wizard da handoff (completato 2026-11-29)

Gap verificato e selezionato su richiesta utente: il wizard richiedeva il manifest
interno di T91. Ora `claims-wizard --handoff` verifica artifact e binding prima
di qualsiasi input umano, riusa il loader della preview e ricontrolla l'handoff
alla conferma. Receipt con riferimento hash-bound, compatibilita `--manifest`.
Gate offline: 7 test handoff, 21 review e 8 confronto, tutti passati.

## T91 — handoff dalla cattura registrata alla review (P0; T91a-T91c completati)

**Gap verificato:** T90 registra nel catalogo testo e immagini, ma il percorso
verso la review richiedeva ancora assemblare separatamente `claims-build`,
`text-extract`, `evidence-verify` e `claims-preview`. Inoltre la preview
ordinaria controlla la presenza dell'ID nel catalogo, non l'identita' completa
del record catturato. L'utente ha autorizzato tre incrementi funzionali.

### T91a — claim e review queue dalla cattura registrata (completato)

`memoria review claims-prepare` riceve report, profilo, ID testuale, catalogo
SQLite e una nuova directory. Verifica che il payload nel catalogo corrisponda
alla cattura T90 selezionata, poi compone i builder esistenti di claim e review
queue. Il solo ID scelto entra nell'handoff; gli omonimi restano separati.
Un estratto manuale con lo stesso ID o un report/file alterato viene rifiutato.

### T91b — diagnostica delle citazioni nello stesso handoff (completato)

Con `--quote-check` il comando estrae il testo dal sidecar gia' verificato,
esegue il controllo esatto delle citazioni e lo collega alla review queue.
`exact_match` e `not_exact` restano diagnostica, non decisioni o correzioni
automatiche. Manifest e riferimenti SHA-256 degli artifact sono nell'handoff.

### T91c — confronto opzionale con trascrizione revisionata (completato)

`--comparison-claim-id`, `--transcription-receipt` e
`--transcription-document-id` selezionano un claim e una immagine figlia.
Il comando verifica parent, record immagine nel catalogo e receipt umana
completa prima di preparare la queue; la citazione del claim deve avere match
esatto per il confronto. Il wizard esistente consuma il manifest risultante;
nessuna nuova review viene registrata dall'handoff.

**Gate e limiti:** 5 test nuovi dal launcher con due dettagli omonimi, quote
esatta/non esatta, ID manuale collidente, report/file alterati, receipt invalida
e immagine di altro parent. 84 test mirati e di regressione passati; test finale
mirato ripetuto dopo il controllo del manifest. Tutto su fixture e DB
temporaneo, senza rete, data root reale o scritture canoniche. Il file finale
`review-handoff.json` viene scritto solo a verifiche riuscite; se una fase
fallisce dopo la generazione dei claim, la directory puo' contenere artifact
intermedi da non trattare come handoff completato.

**Dopo T91:** selezionare altra milestone funzionale solo da un gap verificato
e su richiesta, senza riaprire automaticamente analisi di schede.

## T90 — cattura online registrata nel catalogo (P0; T90a-T90c completati)

**Decisione del 2026-11-28:** riprendere lo sviluppo di una capacita' riusabile,
senza altre analisi di schede. T85-T89 sotto restano consegne e lacune storiche.
L'architetto ha verificato il gap; l'utente ha autorizzato tre incrementi
consecutivi. T90a, T90b e T90c sono consegnati con gate offline dal launcher.

**Gap verificato:** l'acquisizione online conserva ID del dettaglio, file,
sidecar e digest. `register-online-source` oggi registra metadati reinseriti
manualmente come estratto, con `local_path` e `content_hash` vuoti;
`register-local-source` assegna un diverso ID `local-source:…`. `claims-build`
mantiene l'ID del report; claims-preview e feedback-outcome risolvono quell'ID
nel catalogo. Manca quindi un percorso che registri la cattura esistente con
la stessa identita' e la sua provenance verificata. Riusa acquisizione,
registratore, catalogo e consumer presenti; non crea un secondo catalogo.

### T90a — una cattura testuale selezionata da un report salvato (P0; completato)

- **Input:** report di acquisizione gia' salvato, ID esplicito di un solo
  dettaglio testuale, registry/profilo abilitato, file e sidecar della cattura.
- **Scope:** modalita' del registratore online raggiungibile da `memoria`, con
  preview prima dell'apply; verificare legame report/ID/profilo/file/sidecar e
  digest secondo il contratto di acquisizione: il digest testuale e' SHA-256
  del `raw_text.strip()` in UTF-8, mentre il file `.txt` contiene anche una
  terminazione di riga. Verificare il contenuto serializzato senza uno
  `.strip()` libero del file e distinguere SHA-256 dei byte di file, sidecar
  e report nella provenance. Conservare nel record SQLite l'ID originale,
  path, digest, provenance e `unreviewed`. Retry identico
  idempotente; collisioni divergenti, anche con estratti manuali preesistenti,
  rifiutate senza scritture. Il contratto manuale esistente resta valido.
- **Verifica mirata:** fixture offline con due dettagli omonimi, selezione di
  uno solo; preview senza write e apply su DB temporaneo. Quote-check,
  claims-preview e risoluzione dell'ID nel catalogo usano la cattura scelta.
  File, sidecar o digest inattesi bloccano prima della scrittura. Test di retry,
  collisione e compatibilita' manuale; controllo del launcher installato.
  Base di implementazione: `document_analysis/online_source_registration.py`
  e `memoria_cli.py`; acquisitore riusato come contratto. Gate primario in
  `test_online_source_registration.py` e `test_online_source_acquisition.py`,
  regressioni mirate su catalogo, claims e feedback-outcome.
- **Stop:** nessuna rete, registrazione di immagini figlie, disambiguazione
  persone, review umana, promozione claim o modifica canonica. Le immagini
  correlate potranno seguire in una slice distinta, conservando parent e
  `claim_eligible=false`. Nessun caso reale e' prerequisito di T90a.

**Esito T90a:** aggiunta modalita' `--source-report --profile-id --document-id`
al registratore online. Preview, apply e retry usano l'ID originale; collisione
con estratto manuale e alterazioni di testo/sidecar sono rifiutate. SHA logico
del testo e SHA dei byte di file, sidecar e report restano distinti. Il comando
manuale esistente rimane valido.

### T90b — immagine correlata selezionata (P0; completato)

`--image` registra per ID una immagine gia' acquisita, solo se il parent
testuale corrispondente e' registrato nel catalogo. Sidecar, hash dei byte,
URL, profilo e parent vengono verificati. Il record conserva ID originale,
parent e `claim_eligible=false`; preview, apply e retry sono verificati dal
launcher su fixture offline. Nessun OCR, lettura o interpretazione dell'immagine.

### T90c — famiglia testuale e immagini in una transazione (P0; completato)

`--include-related-images` seleziona da un report salvato il dettaglio
testuale e tutte le immagini correlate gia' acquisite. Preview senza write;
apply atomico e idempotente su DB temporaneo. Un file alterato o una collisione
su qualunque ID ferma l'intera famiglia senza registrazioni parziali. Il test
dal launcher con due dettagli omonimi registra solo il parent selezionato e
due immagini; `claims-build`, `text-extract`, `evidence-verify` exact e
`claims-preview` risolvono l'ID originale del testo. 76 test mirati e di
regressione passati; nessun DB reale, ricerca live o review umana eseguiti.

**Dopo T90:** la successiva richiesta dell'utente ha selezionato T91, descritta
sopra. Le lacune storiche T85-T89 restano aperte ma non sono un avvio
automatico di nuove analisi di schede.

## Nuova fase source-first T85-T89 — decisione 2026-11-21

**Stato di partenza storico:** lo snapshot T84 era `completed` il 2026-11-21.
**Stato riscontrato al 2026-11-22:** dossier T86, vista T87, ciclo T88 e report
T89 consegnati; non sono piu' proposte interamente da avviare. Le rispettive
prove e lacune sono distinte sotto. La chiusura di un report o di un attempt
non dimostra automaticamente arricchimento storico o ripetibilita'.

Le sezioni T53-T84 che seguono restano storico implementativo. I criteri
originari T85-T89 sono conservati, senza retro-certificare gate mancanti.
T41 OCR e T27/T28 pCloud restano sospesi; nessuna nuova golden run o promozione
automatica a fatto canonico. Vedi `../current-focus.md` per i run esterni e
la rettifica della scheda fuori procedura e il percorso manuale CLI aggiunto
il 24 novembre (review Bendini non avviata). Verificati 41/41
riferimenti SHA-256 con script ausiliari fra
manifest T89, chiusura T88 e outcome del 22 novembre; non e' una verifica
della verita' storica dei claim.

### T85 — Riallineamento di governance e routing (P0; stato documentale allineato)

**Consegna:** governance/routing v3.2 presenti e stato documentale riallineato
il 22 novembre. La chiusura integrale dei gate originari non e' attestata:
questa sessione non certifica disponibilita' effettiva in `/model` o una
precedente approvazione complessiva della governance. I criteri seguenti
descrivono il perimetro originario del 21 novembre; il vincolo sul planner
riguardava quella patch, non le successive sessioni operative tracciate.

- **Input:** focus T59c non aggiornato, planner T84 completed, skill selector
  T53-T58, routing v3.1 e modello default Luna.
- **Scope:** aggiornare focus, roadmap, prompt, skill/playbook, routing v3.2,
  schema e validatore con compatibilita' delle route storiche. Nessun codice
  di prodotto, dato canonico, run o planner storico modificato.
- **DoD:** prossimo task scelto da T85-T89; `current-work.json` invariato;
  TOML, schema e validator validi; documentazione corrente non indica T53
  come prossimo task. Fallback espliciti sul client se `/model` non supporta
  i nuovi slug. **Stop:** dopo verifica e approvazione della governance,
  senza aprire automaticamente T86.

### T86 — Dossier documentale reale multi-fonte (P0; dossier consegnato)

**Completato:** dossier Bendini composto offline da 3 documenti esistenti,
2 famiglie di portali piu' un DOCX locale, 5 receipt pregresse e 18 decisioni.
T55 conserva i 3/6 exact originari; T52 ha 9/9 exact; T61 ha 3/3 citazioni
corrette esatte. **Aperto:** indipendenza archivistica a monte, conflitti su
identita'/date/formazione e nuove acquisizioni. Le decisioni riusate sono
umane e pregresse: T86 non ha prodotto nuova review o nuova evidenza.

- **Input:** data root operativo, registry fonti, dossier Bendini T55/T59 e/o
  altro soggetto autorizzato. I report di snapshot non sostituiscono la
  verifica degli artifact, quote e source IDs nel data root.
- **Scope:** 3 `SourceDocument` *identificabili*, almeno 2 fonti o famiglie
  indipendenti; claim con quote, `source_document_id`, hash/provenance e stato
  review; almeno un contrasto o contributo complementare. Distinguere
  catture locali dalla fonte online originale: non contare due copie come
  due fonti indipendenti. Verificare i 3/6 mismatch del dossier T55.
- **DoD:** run auditabile nel data root; inventario dei 3 documenti,
  quote-check, dossier riconciliato e almeno una decisione storica tracciata
  **solo se fornita da reviewer umano**. Se la review non e' disponibile,
  classificare `awaiting_human_review`, senza simulare completamento.
- **Stop:** ricerca live solo con source_id, strategia, query/attempt
  autorizzati; senza autorizzazione o data root => blocker dichiarato.

### T87 — Relazioni persona/luogo/evento revisionabili (P0; preview consegnata)

**Completato:** vista con 4 link candidati su 3 documenti, con provenance e
distinzione fra identita', menzioni di luoghi e menzione di evento.
**Aperto:** i link della nuova vista sono `unreviewed`; non sono provate
identita', identificazione dei luoghi o partecipazione alla battaglia.

- **Input:** dossier T86 e preview T56/T59. Evitare nuovo schema se quello
  esistente permette rappresentazioni sufficienti.
- **Scope:** collegare `PersonResearchProfile`, `Place`, `HistoricalEvent`
  tramite evidenze tracciabili; distinguere `mention`, candidate identity
  match, coincidenza toponomastica e partecipazione storica **provata**.
- **DoD:** una vista coerente (preview) con almeno un collegamento per tipo
  utile, fonti, `review_status`, conflitti e lacune. Link senza provenance
  rimangono candidati; nessuna geolocalizzazione o associazione inferita.
- **Stop:** gap modellistico solo se dimostrato da un caso reale; mai
  modifica automatica di profili canonici.

### T88 — Feedback loop reale e memoria di ricerca (P0; un ciclo operativo chiuso)

**Completato:** un feedback umano ha condotto a piano, attempt autorizzato
`memorie_locali` del 21 novembre, esito `no_results`, review utilita' DUBBIA
e memoria recuperabile. La chiusura e' in `utility-review/closure-audit.json`;
l'audit iniziale con stato pending resta storico. **Non dimostrato:** nuova
evidenza utile dal feedback, essendo zero i documenti/claim nuovi.

**Follow-up distinto del 22 novembre:** un attempt autorizzato su
`noi_partigiani`, `nome-completo-wordpress`, `s=Bendini Ateo`, sulla lacuna
formazione: zero hit, documenti/claim nuovi e retry. Esecuzione completata;
le due decisioni T61 `needs_more_evidence` restano aperte. Non trasformare
nessuno dei due esiti vuoti in una soluzione del conflitto storico.

- **Input:** lacuna/conflitto selezionato dallo storico e recepita nel run
  con decisione/handoff tracciato.
- **Scope:** `request_more_sources` -> query/strategia registry -> approvazione
  per attempt -> esecuzione controllata -> `SourceDocument`/claim oppure
  `no_results`, `blocked_or_dynamic`, `needs_manual_review` persistito.
- **DoD:** il profilo research memory e la vista consentono di recuperare
  la catena action-plan-run-outcome; la query gia' eseguita non viene ripetuta
  inconsapevolmente e il nuovo claim torna in review; no retro-attribuzione
  di risultati antecedenti all'action.
- **Stop:** senza decisione umana o autorizzazione live, fermarsi su handoff
  esplicito. Mai trasformare `no_results` in un fatto negativo storico.

### T89 — Estensione misurata a piccolo campione (P1; report completato, replica da dimostrare)

**Completato:** confronto su 4 casi (Bendini, Balboni, Andreoli, Battaglia
di Purocielo), con denominatori, quote-check e decisioni candidate distinte.
La nota storica `completed` del planner riguarda questa consegna.
**Non dimostrato:** ripetibilita' del feedback live su piu' casi e produzione
di nuova evidenza dal feedback. Solo Bendini ha un ciclo live nella coorte;
gli altri casi hanno review o evidenze pregresse, senza nuovi attempt.
Tempi umani comparabili e costi/token non disponibili; nessuna misura di
risparmio o generalizzazione dal campione. Le decisioni sui candidati non
promuovono fatti canonici. Il follow-up del 22 novembre e' esterno al report
della coorte del 21 novembre e non ne aumenta i casi con feedback live.

- **Input:** un T86-T88 completato e verificato su dati reali.
- **Scope:** ripetere su 3-5 profili/casi con famiglie di fonte diverse e un
  caso Place/Event; misurare acquisizioni valide, fonti indipendenti, claim
  exact/non-exact, review pending, conflitti, outcome feedback, retry,
  lavoro umano e costo/token quando disponibile.
- **DoD:** report comparabile per caso con denominatori, evidenze e limiti;
  classificazione chiara di prova live, offline, preview e revisione umana.
- **Stop:** non aggiungere nuove fonti/backend/funzionalita' solo per aumentare
  il numero delle milestone.

### Scheda offline non validata; rianalisi parziale e sblocco tecnico CLI

L'appunto del 22 novembre in
`bendini-formation-gap-offline-20261122/formation-gap-handoff.md`, nel data
root esterno, e' stato prodotto fuori dal launcher con script e `view_image`.
**Non e' validato**: il precedente stato `completed/passed` e' rettificato,
nonostante i controlli di integrita'. Resta immutato come storico, escluso
dagli input validati. Le sue conclusioni su manoscritto, dipendenza delle
fonti e riferimenti archivistici non sono validate dalla nuova rianalisi.

**Parte eseguita con il launcher installato:** nuovi output nel run esterno
`bendini-formation-cli-recheck-20261122`: `documents text-extract` su 3
sidecar (3/3 estratti), `review evidence-verify` con 1/1 exact T61 locale,
1/1 exact T61 online e 9/9 exact nel set T52. Sono controlli letterali sui
testi e claim esistenti, non nuove prove o accertamenti sul manoscritto.

**Blocker rilevato il 22 novembre:** `text-extract` non legge immagini
(`manual_ocr_required`); `ocr-visual-review-audit` audita un ledger gia'
compilato senza attestare la semantica; `ocr-visual-correct` richiede
osservazioni/correzioni esistenti; `ocr-review-scaffold` dipende da un package
OCR; `vlm-crop-evaluate` esegue inferenza live anche in preview e richiede
una coorte. Help e contratto locale verificati, nessuno di questi workflow
OCR/VLM eseguito. Non e' disponibile un percorso CLI verificato eseguibile
per trascrivere il campo manoscritto entro i vincoli correnti.

La rianalisi del 22 novembre resta storicamente `blocked` / `partial`.
Su autorizzazione esplicita dell'utente, il 24 novembre e' stato implementato
il percorso minimo `memoria documents transcription-wizard`, riusando il
builder di trascrizione manuale. Verifica report/ID/parent/file/sidecar/hash,
raccoglie testo e ambito di copertura, poi decisioni umane distinte. Salva
draft, testi per immagine, manifest e receipt solo dopo conferma, in un nuovo
run. Supporta rifiuto, incertezza, porzione illeggibile e annullamento; nessuna
abilitazione claim o modifica agli originali, nessun OCR/VLM.

**Sblocco tecnico verificato solo con fixture sintetiche:** 12 test mirati
(inclusi subprocess del launcher installato), 7 test di registrazione delle
trascrizioni e 7 di estrazione del testo. Questi test non erano review reali.

**Successiva review umana autorizzata e completata il 24 novembre:** l'utente
ha trascritto e confermato solo il campo Formazione del recto, senza nota,
tramite il launcher, fino alla conferma finale di salvataggio. Il verso e'
stato escluso su sua richiesta: nessuna trascrizione o attribuzione della
nota sul verso. Prima sessione su due immagini annullata senza scritture;
nuova sessione sul solo recto salvata nel run esterno
`bendini-transcription-review-20261124-recto`, con draft, testo, manifest e
receipt. Esito del launcher: una `accept_transcription`, `review_complete=true`,
flag di claim/promozione/scrittura canonica/identita' risolta/machine pass falsi.

Questa decisione attesta la lettura della porzione dichiarata; non decide
la correttezza storica dell'attribuzione, non modifica claim o receipt T52/T61
e non valida l'appunto precedente. Prossimo candidato, non avviato:
confronto versionato con il testo del portale per un'eventuale decisione
storica separata. T41 resta sospeso; nessuna ricerca o OCR/VLM eseguiti.
Procedura e limiti nel playbook; stato operativo in `../current-focus.md`.

### Gate anti-loop comune (T85-T89)

Ogni incremento deve dichiarare quale **artifact storico** migliora o quale
blocker operativo rimuove. Dopo due cicli di test/rifinitura privi di nuova
evidenza, fermarsi e rivalutare la slice. Non proporre una terza slice Q2
senza regressione riproducibile che impedisca T86-T88. Non confondere test
offline, run live, review umana e canonizzazione. Routing e budget token:
`../model-routing-policy.md`, policy v3.2.


## Obiettivo tecnico post-migrazione

Rendere l'architettura multi-repo stabile, installabile e verificabile prima di
aggiungere nuova logica applicativa. Ogni milestone deve essere piccola,
verificabile e allineata alla roadmap MVP.


## Stato della sequenza post-MVP - aggiornato 2026-11-14 (storico)

T45-T51 hanno completato le rispettive implementazioni software e i cicli
operativi documentati. T49-E chiude il ciclo auditabile della ricerca Toni
autorizzata e della relativa evaluation; alcuni KPI T49 (attribuzione claim,
conflitti, token/costi e confronto tra sessioni) restano non misurati. T50/T51
forniscono il percorso di review claim e candidate update preview; l'uso ha
rilevato hardening necessario su contesto del wizard, compatibilita' delle queue
e riconciliazione dei campi nome/cognome.

T52a-c sono stati completati il 2026-11-14. Su decisione successiva,
T27/T28 pCloud e T41 OCR sono sospesi. T53-T59c sono completati; nessuna
attivita autorizza canonizzazione o ricerca live.

## Nuova sequenza integrata T53-T58 — decisione 2026-11-14

**Direzione:** priorità al percorso documentale reale, senza nuova golden run.
T41 OCR e T27/T28 pCloud sono sospesi fino a richiesta esplicita dell'utente.
Ogni avanzamento distingue implementazione, test sintetici e prove su data root.
Usare `docs/current-focus.md` per lo stato breve; questa roadmap è il backlog.

### T53 ? Baseline read-only del workspace (P0, completato 2026-11-14)

- **Input:** data root canonico accessibile, indice profili, catalogo SQLite,
  artifact T47 Bendini e T49 Toni, registry attuale. Il repo ZIP non sostituisce
  lo stato del data root dopo la migrazione del 2026-11-08.
- **Azione:** inventario con hash/ID e prova CLI ove pertinente, senza nuovo
  scraping, senza scritture a canonici e senza migrazioni di storage.
- **DoD:** rapporto presente/mancante/non accessibile; esistenza verificata dei
  due documenti potenziali Bendini e del catalogo online Toni, gap per T54/T55.
  Se data root non disponibile, esito `blocked` con prerequisito esatto.

### T54 — Claims-build multi-attempt idempotente (P0, completato 2026-11-14)

- **Input:** comportamento T51/T49 e fixture che replicano due attempt della
  stessa pagina/documento, senza copiare dati personali nel repository.
- **Azione:** distinguere duplicati semanticamente equivalenti dalle collisioni
  di ID non equivalenti. Conservare attempt, fonte, quote, ID e audit di ogni
  provenienza; non raggruppare fonti diverse solo per valore coincidente.
- **DoD:** `memoria review claims-build` produce un set deterministico dal
  doppio attempt equivalente; collisioni incompatibili falliscono con
  diagnosi; test CLI/fixture offline e compatibilità dei manifest passano.

Evidenza di chiusura 2026-11-14: `claims-build` accorpa claim con ID e payload
semantico identici, unisce attempt/matched-attempt e conserva ogni claim e indice
risultato in `attempt_provenance`; collisioni o ripetizioni nello stesso attempt
falliscono prima di creare output. Fixture sintetiche e CLI installata passano;
manifest preesistenti restano leggibili e il formato non richiede migrazione.

### T55 - Dossier Bendini da fonti online e offline (P0, completato 2026-11-15; review-only)

Il DOCX T47 e la cattura testuale gia acquisita di Storia e Memoria sono stati registrati via CLI come due SourceDocument locali con hash; source ID distinti e provenance conservata. L'ID online storico collidente non e stato sovrascritto. Sei claim con quote sono stati revisionati nel wizard da Marco Fabbri, tutti `accept_candidate`; receipt e dossier nel run persistente `t55-bendini-dossier-20261115`. Date divergenti/ambigue e identity match restano irrisolti; nessun fatto canonico o profilo aggiornato. Il PDF T47 resta SearchResult.

Il prerequisito CLI `memoria documents register-local-source` e coperto da 3 test offline: preview/apply, hash, provenance, review unreviewed, retry e collisione divergente. Il dettaglio operativo e in `docs/reports/t55-bendini-pilot-readiness-2026-11-14.md` e nel run sopra.

### T56 — Relazioni candidate fra entità (P1, completato 2026-11-14)

- **Input:** Place, HistoricalEvent, PersonResearchProfile e builder T48.
- **Azione:** definire relazioni candidate tipizzate e provenance source-level
  e evidence-level, separando entity mentions, identity match e fatto storico.
- **DoD:** fixture offline persona-luogo-evento con evidenza e review,
  conflitti mantenuti e CLI di preview (se necessaria) con test di regressione.

Evidenza di chiusura 2026-11-14: `memoria documents relationship-preview`
compone i link candidati espliciti in `CandidateEntityRelationshipSet`, con
relazioni documento-riferimento/persona, luogo ed evento tipizzate, hash del
link-set, riferimenti a mention/chunk/segment/context e stato `unreviewed`.
La relazione persona è classificata come identity-match candidate; Place/Event
restano menzioni. I conflitti restano distinti; catalog verification e fatti
storici/partecipazione non sono asseriti. Gate su fixture e CLI: 43 test e 13
sottocasi PASS, Ruff F-check e diff check PASS.

### T57a - Recupero verificabile delle sessioni (P1, completato 2026-11-15)

`memoria review memory-inventory --receipt <receipt> [--receipt <receipt> ...] --output-dir <new-dir>` verifica SHA-256 di manifest, claims input, queue e review markdown; usa `artifact-relocation-manifest.json` come mapping solo se il digest atteso coincide. Classifica separatamente catalog snapshot corrente, drift e indisponibilita. Non modifica receipt, artifact o catalogo.

Gate: tre test fixture PASS (due sessioni, hash manomesso, file mancante e relocation); CLI installata verificata su receipt T52/T55: 8 artifact verificati, T52 risolto via relocation e catalog drift dichiarato, T55 snapshot corrente verificato. Inventario persistente in `P:\Comune\Me.Mo.Ri.a\risultati\runs\t57-bendini-memory-view-20261115\verified-inventory-v2\`.

### T57b - Vista consolidata di evidenze, decisioni e feedback (P1, completato 2026-11-15)

CLI `memoria review memory-view` ricostruisce la vista dagli inventari T57a, ricontrolla hash delle receipt e conserva ogni decisione, documento e conflitto. Feedback assente e dichiarato `not_provided`. Gate: 2 test fixture PASS e due processi CLI distinti con payload JSON identico (15 decisioni, 3 gruppi di divergenza). Nessun merge canonico; artifact nel run T57 persistente.

### T58a - Certificazione end-to-end di tre famiglie di fonti (P2, completato 2026-11-15)

- **Input:** registry dichiarativo, pilot T55 e T57.
- **Azione:** scegliere tre fonti/famiglie *già configurate*, misurare coverage
  del percorso search/detail/document/claim/review/feedback e stati negativi.
- **DoD:** matrice capabilities con fixture offline, run controllati se
  autorizzati, limiti motivati e almeno un dossier ripetibile. Non assumere che
  18 fonti abilitate siano 18 connettori live completi.

Esito T58a 2026-11-15: matrice offline per `local_docx`, `storia_memoria_bo` e `partigiani_italia`, con differenze search/detail, review/feedback, no_results e stati autenticati non verificati. Gate registry/detail/auth/local intake: 27 PASS; connector fixtures mirate: 5 PASS. Nessuna ricerca live. Limiti e artifact: `docs/reports/t58a-source-family-certification-2026-11-15.md`.

**Regola di selezione:** T53 -> T54 -> T55 -> T56 -> T57a -> T57b -> T58a. La sequenza e chiusa; il candidato successivo va selezionato dai gap misurati, senza pre-selezione. T41 e T27/T28 restano sospesi.

## Incrementi T59a-T59c - Fedelta' delle evidenze e lineage SourceDocument (P1, completati 2026-11-15)

### T59a - Verifica exact-match delle citazioni

`memoria review evidence-verify` confronta `evidence_span` dei claim con
`ProcessedDocumentText` espliciti e hash-bound. Non normalizza o corregge le
quote e non modifica claim/receipt. Sul dossier T55: 3 di 6 quote sono
exact-match, 3 non esatte. Report diagnostico nel run T55; la receipt umana
resta invariata. Due test mirati PASS.

### T59b - Preview di relazioni esplicite tra copie e fonti

`memoria review source-lineage-preview --links-json <request>
--source-documents-db <catalog> --output-dir <dir>` richiede coppie di ID,
relazione allowlisted, rationale e riferimento provenance espliciti. Verifica
entrambi gli ID con catalogo SQLite read-only; missing ID, self-link e link
duplicati falliscono. L'output `CandidateSourceDocumentLineageSet` ha
`review_status: unreviewed`, hash dell'input e snapshot del catalogo. Non
inserisce link nel catalogo e non inferisce l'identita' di copie. Due test
offline PASS; nessun collegamento T55 e' stato applicato.

### T59c - Estensione della research memory view

`memoria review memory-view` accetta `--lineage` e `--quote-verification`
ripetibili. Espone le relazioni ancora unreviewed e gli stati delle verifiche
quote con hash e path degli artifact, distinti da decisioni e conflitti della
review umana. Tre test mirati della vista PASS; promozione claim e scritture
canoniche restano disabilitate.

**Sequenza chiusa:** T53 -> T54 -> T55 -> T56 -> T57a -> T57b -> T58a ->
T59a -> T59b -> T59c. T41 e T27/T28 restano sospesi.

### T60 - Regression della provenance artifact nella memory view (P1, completato 2026-11-15)

La fixture offline di `ResearchMemoryView` verifica che il path risolto e lo
SHA-256 degli artifact lineage e quote-verification siano preservati sia nella
vista restituita sia nel JSON serializzato. Il test conferma inoltre che i
link restano `unreviewed` e che la promozione claim resta disabilitata. Gate:
`test_research_memory_view.py`, 3 PASS; validazione planner con `jsonschema`
e `git diff --check` PASS. Runtime, receipt e dati reali invariati.

T60 chiude solo il gap di regressione della provenance. I tre quote mismatch
diagnosticati in T59a restano candidati non corretti; eventuali cambiamenti
richiedono esatta evidence span e nuova review umana. Prossimo incremento da
ricalcolare dai gap misurati, senza aprire automaticamente una review reale.

### T61 - Follow-up umano dei quote mismatch T55 (P1, completato 2026-11-21; review-only)

Il follow-up ha verificato i tre quote mismatch T55 sui ProcessedDocumentText
hash-bound e raccolto una nuova decisione per claim tramite `claims-wizard`.
Esito: una `accept_candidate` sulla data DOCX e due `needs_more_evidence` sulle
candidature formation. Le quote formation corrette sono risultate exact-match;
claim e receipt T55 originari sono rimasti invariati. Le tre receipt T61 sono
separate e review-only; nessuna promozione, risoluzione identità o scrittura
canonica. Artifact nel run persistente `t61-bendini-quote-review-20261115`.

Il nuovo gap misurato è la mancanza di motivazione nelle decisioni
`needs_more_evidence`: senza nota, il follow-up non chiarisce quale informazione
o fonte serva. T41 OCR e T27/T28 pCloud restano sospesi.

### T62 - Motivazione obbligatoria per needs_more_evidence (P1, completato 2026-11-21)

Il claims wizard ora richiede una nota non vuota quando il reviewer sceglie
`needs_more_evidence`; `accept_candidate` e `reject_candidate` mantengono la
nota facoltativa. Una fixture verifica il retry dopo nota vuota e la
persistenza del motivo in receipt. Gate: `test_candidate_evidence_claim_review.py`,
18 test e 42 sottocasi PASS; launcher help e Ruff mirati PASS. Nessun receipt,
claim, profilo canonico o dato operativo modificato.

### T63 - Preservare la motivazione nella ResearchMemoryView (P1, completato 2026-11-21)

La vista di ricerca conserva ora `note` per ogni decisione dai receipt hash-
verified e mostra la motivazione nel Markdown insieme a claim, decisione e
SourceDocument. I receipt storici senza nota restano vuoti; nessuna motivazione
viene inferita. Gate: `test_research_memory_view.py`, 3 PASS; Ruff mirato e
launcher help PASS. La vista resta deterministica e preview-only.

### T64 - Quote diagnostics nella claims review preview (P1, completato 2026-11-21)

`memoria review claims-preview --quote-verification <report>` accetta un
`CandidateEvidenceQuoteVerification` solo se è hash-bound allo stesso input
CandidateEvidenceClaimSet, ai relativi ProcessedDocumentText e copre ogni claim
esattamente una volta. Queue, manifest v1.3, Markdown e wizard mostrano
`exact_match`/`not_exact` come diagnostica; nessuna quote viene corretta e la
decisione resta umana. I manifest v1.1/v1.2 senza quote-check restano leggibili.
Gate: `test_candidate_evidence_claim_review.py`, 20 test e 47 sottocasi PASS;
launcher subprocess e Ruff mirati PASS. Nessuna scrittura canonica.

### T65 - Regression end-to-end del flusso review (P1, completato 2026-11-21)

Una fixture sintetica attraversa con il launcher `evidence-verify`,
`claims-preview --quote-verification`, `memory-inventory` e `memory-view`; il
wizard riceve input deterministico solo per il claim sintetico. La vista finale
conserva `exact_match` e la nota `needs_more_evidence`, senza promozione o
scrittura canonica; claim input e catalogo fixture restano invariati. Gate:
`test_candidate_evidence_claim_review.py`, 21 test e 47 sottocasi PASS; Ruff
mirato PASS. Nessun dato reale o run operativo usato.

### T66 - Esiti feedback visibili nella ResearchMemoryView (P1, completato 2026-11-21)

Il Markdown ora elenca per ogni `FeedbackLoopOutcome` outcome ID, profilo,
stato, path e SHA-256, oltre allo stato aggregato `present`. Una fixture offline
positiva verifica JSON e Markdown; il test preesistente mantiene esplicito
`not_provided` quando l'outcome manca. Gate: `test_research_memory_view.py`,
4 PASS; Ruff e launcher help mirati PASS. Nessun outcome reale o write canonico.

### T67 - Quote diagnostics completi nel Markdown memory view (P1, completato 2026-11-21)

Ogni riga quote-check nel Markdown ora mostra stato, SourceDocument, campo,
evidence span e path/SHA-256 dell'artifact di verifica. La fixture offline
assertisce questi dati mentre il JSON e i flag preview-only restano invariati.
Gate: `test_research_memory_view.py`, 4 PASS; Ruff e launcher help mirati PASS.
Le quote restano diagnostiche, senza correzioni o decisioni automatiche.

### T68 - Asserzioni Markdown nel flusso end-to-end review (P1, completato 2026-11-21)

La fixture launcher end-to-end ora aggiunge un `FeedbackLoopOutcome` sintetico
e verifica il Markdown finale per outcome/provenance, rationale review e
quote-check (stato, span, SourceDocument e artifact hash-bound). Il JSON, gli
input e il catalogo fixture restano verificati; nessuna promozione o scrittura
canonica. Gate: `test_candidate_evidence_claim_review.py`, 21 test e 47
sottocasi PASS; Ruff mirato PASS. Nessun dato reale usato.

### T69 - Percorso end-to-end per quote non esatte (P1, completato 2026-11-21)

La fixture launcher attraversa ora lo stesso flusso con una citazione esatta e
una assente dal ProcessedDocumentText hash-bound. `not_exact` resta visibile
come diagnostica in verifica, review e ResearchMemoryView; il wizard registra
una decisione umana con motivazione e non avviene promozione. Gate:
`test_candidate_evidence_claim_review.py`, 21 test e 47 sottocasi PASS; Ruff
mirato PASS. Solo dati sintetici temporanei.

### T70 - Diagnostiche di provenienza nel flusso end-to-end (P1, completato 2026-11-21)

La fixture launcher copre ora anche `source_id_mismatch` e
`missing_document_text`, oltre a `exact_match` e `not_exact`. Verifica che tutti
gli stati restino associati ai claim in preview e ResearchMemoryView, mentre le
decisioni `needs_more_evidence` richiedono motivazioni umane e non abilitano
promozione o scritture canoniche. Gate: i moduli
`test_candidate_evidence_claim_review.py` e `test_research_memory_view.py`, 25
test e 47 sottocasi PASS; Ruff mirato PASS. Catalogo e claim fixture invariati.

### T71 - Preservare gli warning feedback nella memory view (P1, completato 2026-11-21)

La ResearchMemoryView mantiene nel JSON e nel Markdown gli warning espliciti
dei `FeedbackLoopOutcome`, compreso `no_results_is_search_memory_not_historical_absence_proof`.
Warning non-lista o non testuali fanno fallire la preview prima di creare output;
warning assenti restano compatibili come lista vuota. Gate: test memory view,
feedback outcome e flusso claims review, 40 test e 63 sottocasi PASS; Ruff
mirato PASS. Nessuna inferenza o scrittura canonica.

### T72 - Provenance distinta per più outcome feedback (P1, completato 2026-11-21)

Una fixture offline fornisce alla memory view due `FeedbackLoopOutcome` distinti:
la vista mantiene ordine d'ingresso, status, warning e path/SHA-256 per ciascun
artifact in JSON e Markdown. L'output conserva anche la caveat `no_results`.
Gate: `test_research_memory_view.py`, 6 test e 3 sottocasi PASS; Ruff mirato
PASS. Nessun runtime o dato reale modificato.

### T73 - Outcome feedback ripetuti via launcher (P1, completato 2026-11-21)

La fixture end-to-end passa due `--feedback-outcome` al launcher memory-view e
verifica outcome ID, status, warning `no_results`, path e digest distinti nel
JSON e nel Markdown finale. La vista resta preview-only e i claim non sono
promossi. Gate: i moduli feedback/review/memory view, 41 test e 63 sottocasi
PASS; Ruff mirato PASS. Solo artifact sintetici temporanei.

### T74 - Outcome generato e consumato via launcher (P1, completato 2026-11-21)

Una fixture sintetica esegue `memoria feedback outcome` da un piano esplicito e
passa il JSON risultante a `memoria review memory-view`. La vista conserva ID,
stato `no_results`, tutti i warning del produttore e provenance path/SHA-256;
nessun profilo o claim viene modificato. Gate: i moduli feedback/review/memory
view, 41 test e 63 sottocasi PASS; Ruff mirato PASS. Nessuna query live.

### T76 - Binding degli outcome ai profili inventory (P1, completato 2026-11-21)

La memory view accetta un feedback outcome soltanto se il profilo esplicito (o
quello nel search-memory preview) è presente nell'inventory. Profili mancanti,
estranei o discordanti tra i due campi falliscono prima dell'output. Fixture
positive e negative offline; gate dei moduli feedback/review/memory view: 42
test e 67 sottocasi PASS; Ruff mirato PASS. Nessuna inferenza identitaria.

### T77 - Binding candidate_results al catalogo SourceDocument (P1, completato 2026-11-21)

`memoria feedback outcome` richiede ora un catalogo SQLite esistente per
`candidate_results` con documenti, risolve ogni ID in sola lettura e conserva
path, SHA-256 e metadata dei documenti risolti nell'outcome e nella preview di
memoria. ID assenti o catalogo invalido falliscono prima dell'output. Gate:
feedback/review/memory view, 62 test e 95 sottocasi PASS; Ruff PASS.

### T78 - Result SourceDocument visibili nella memory view (P1, completato 2026-11-21)

ResearchMemoryView espone per ogni outcome gli ID `SourceDocument` risultato e
lo snapshot esplicito del catalogo verificato (path e SHA-256) in JSON e
Markdown; outcome legacy senza questi campi restano espliciti come assenti.
Gate: feedback/review/memory view, 43 test e 67 sottocasi PASS; Ruff PASS.
Il consumer non riapre né modifica il catalogo.

### T79 - Coerenza interna del binding SourceDocument (P1, completato 2026-11-21)

ResearchMemoryView rifiuta ID risultati duplicati o discordanti tra outcome e
preview annidata; quando ?? presente uno snapshot, verifica forma, SHA-256,
resolved IDs e copertura dei metadata documento prima dell'output. Outcome
legacy con soli result IDs restano leggibili senza snapshot dichiarato. Gate:
feedback/review/memory view, 45 test e 74 sottocasi PASS; Ruff PASS.

### T80 - Binding SourceDocument verificato nel flusso launcher (P1, completato 2026-11-21)

La fixture end-to-end genera `candidate_results` con il launcher `memoria feedback outcome` e lo passa a `memoria review memory-view`. La vista finale conserva result IDs, catalog path/SHA-256 e metadata risolti sia in JSON sia in Markdown; catalogo sintetico byte-identico e scritture/promozioni disabilitate. Gate mirato: 64 test, 102 sottocasi e Ruff PASS. Nessuna ricerca live o modifica canonica.

### T81 - Attribuzione source_id dei risultati candidati (P1, completato 2026-11-21)

Il catalog resolver espone `source_id` quando presente. `memoria feedback outcome` confronta tale valore con la fonte selezionata: un mismatch fallisce prima dell'output, una corrispondenza viene dichiarata e gli schemi legacy senza `source_id` restano `unavailable`. Test offline e launcher: 43 test, 60 sottocasi; Ruff PASS. Nessun catalogo reale o scrittura canonica.

### T82 - Source attribution nella ResearchMemoryView (P1, completato 2026-11-21)

Il consumer valida `source_id_match_status` e, per `matched`, confronta ogni metadata `source_id` con la fonte dell'outcome senza riaprire il catalogo. JSON e Markdown espongono `matched`, `unavailable` o `not_applicable`; gli artifact legacy restano leggibili senza inferire una corrispondenza. Gate: 46 test, 77 sottocasi, Ruff e launcher help PASS.

### T83 - Source attribution end-to-end tra launcher (P1, completato 2026-11-21)

La fixture offline usa entrambi i launcher installati e verifica `source_id_match_status=matched`, metadata SourceDocument, catalog path/hash e rendering nella ResearchMemoryView finale. Il catalogo sintetico resta invariato e scritture/promozioni disabilitate. Gate: 46 test, 77 sottocasi e Ruff PASS.

### T84 - Matrice multi-documento per source attribution (P1, completato 2026-11-21)

Fixture SQLite offline con pi? risultati: attributi `source_id` concordi producono `matched`; attributi parziali legacy restano `unavailable`; un solo ID discordante blocca la generazione prima dell'output. Il catalogo non viene modificato. Gate: 32 test, 30 sottocasi e Ruff PASS.

### T75 - Matrice outcome feedback producer-consumer (P1, completato 2026-11-21)

La fixture launcher genera e passa alla memory view tutti i quattro stati
ammessi: `candidate_results`, `no_results`, `needs_manual_review` e
`blocked_or_dynamic`. Il primo include un SourceDocument sintetico; ogni outcome
mantiene warning e provenance distinti. Gate: moduli feedback/review/memory
view, 41 test e 63 sottocasi PASS; Ruff mirato PASS. Nessuna query live.

### T45 - Quality gate post-MVP e contratto di integrazione (P0, completato 2026-11-01)

**Obiettivo:** rendere riproducibili i test di base e definire un unico contratto
tra OCR revisionabile e registrazione di documenti, senza cambiare la semantica
archivistica.

- Rimuovere rischi di distribuzione credenziali (`.env` fuori da Git/ZIP; se
  accidentalmente esposte, valutare rotazione). Classificare test T31 non
  collezionabile, regressioni batch OCR legacy e dipendenze separatori Windows.
- Mappare il percorso esistente `OcrPageEvidence` / `DocumentStructure` /
  Markdown -> `SourceDocument` e ledger/evidence store; precisare gli ID, URI,
  digest, source definition, access timestamp, review status e idempotenza.
- Dimostrare con fixture offline e test mirato che un artifact OCR provisional
  **non** produce `human_verified` o un claim approvato.
- **Uscita:** un contratto implementabile, baseline test documentata e nessun
  secret nel change set; niente refactor generalizzato.

Avanzamento 2026-11-01: il micro-incremento contrattuale v1.0 è documentato in
`memoria-bootstrap/docs/ocr-source-document-integration-contract.md`; resta
distinto dall'implementazione del bridge T46. `.env` è ignorato da Git, non è
tracciato e non compare nella cronologia Git esaminata; non è stato aperto.
Non risultano archivi ZIP/7z/RAR nel worktree.

Gate mirato: `test_ocr_candidate_assessment` (21),
`test_ocr_provisional_threshold` (9), import evidence store (2), T31 feedback
(2), OCR transform batch (9), Tesseract batch (11) e batch OCR legacy (7)
passano. `test_register_t31_demo_feedback_loop_tool.py` è collezionato sia da
unittest sia da pytest (2 test); non è stato trovato un test T31 non
collezionabile nel worktree. `test_cli_paths.py` è pytest-only, passa 1 test ma
il test è un placeholder (`Path(".").exists()`), non una verifica dei path CLI.
Il caso batch che usa un percorso relativo Windows con backslash passa.

`test_document_ocr_batch.py` inizialmente aveva 2 failure su 7: i fixture legacy
scrivevano un JPEG non decodificabile e restituivano il solo token `OCR`; il
quality gate attuale rifiutava correttamente quel risultato prima della
registrazione/controllo del duplicato. I fixture sono stati aggiornati a JPEG
decodificabili e testo OCR sufficiente, senza cambiare il codice di produzione;
ora passano 7/7. Nessun errore di separatori Windows è emerso nei casi verificati.

Stato del micro-incremento T45: completato il 2026-11-01. Contratto e baseline
mirata sono registrati; la sequenza post-MVP prosegue con T46.

### T46 - Bridge OCR revisionabile -> SourceDocument (P1, completato 2026-11-01)

Dipendenza: T45. Implementato `documents register-ocr-source` con manifest
hash-bound, preview/apply e validazione offline di documento originale, fonte,
ID, pagine/evidence/structure/Markdown e trasformazione raster. `--apply`
registra atomicamente un `SourceDocument` e il run auditabile; retry identico
idempotente, payload divergente rifiutato. Il manifest può mantenere
`provisional_auto_validated`, ma il bridge richiede review `unreviewed` e non
imposta `human_verified`/`machine_pass`, non abilita estrazione claim e non
crea claim. Originali supportati: locali; review e aggiornamento delle derivate
restano fuori dallo scope v1.0.

Gate 2026-11-01: 9 test di registrazione, 27 test CLI e 5 test SQLite passano;
`git diff --check` e validatore routing/planner passano. Fixture sintetiche,
nessuna inferenza OCR/VLM o accesso a documenti reali.

### T47 - Prima run online+offline su un profilo esistente (P1, completato 2026-11-07)

Dipendenza: T46 per il ramo OCR (o un documento offline gia' registrato e
revisionabile); riusare una fonte online gia' nel registry e un documento offline
identificabile. Eseguire prima fixture/parser offline, poi una singola ricerca
live controllata se autorizzata. Due `SourceDocument` identificabili, claim
candidati collegati allo stesso `PersonResearchProfile`, compatibilita'/conflitti
visibili e feedback `no_results`/candidate documentati. Una pagina risultati
non diventa documento o fatto. La canonizzazione resta preview-only.

Esito 2026-11-07: run `t47-bendini-online-offline-20261107` sul profilo
`person:purocielo:bendini-ateo`, salvata nel workspace esterno. CSV e DOCX locali
sono stati identificati con hash SHA-256 corrispondenti agli ID nel descriptor;
una pagina online `storia_memoria_bo` preesistente e' legata allo stesso profilo.
Una ricerca singola, limitata al dominio registrato, ha trovato un PDF candidato
che riporta date di nascita/morte divergenti dalla pagina online acquisita.
Riconciliazione e feedback `needs_manual_review`; claim e risultato nuovo restano
`unreviewed`. Il PDF non e' stato acquisito come SourceDocument, gli ID non sono
righe dell'attuale `evidence.sqlite` e il descriptor attivo/profilo canonico non
sono stati modificati. Test mirati offline 21/21 PASS; artifact JSON e hash del
descriptor verificati.

### T48 - Ricerca e linking su Place / HistoricalEvent (P1)

Dipendenza: T47. Verificare contratti/identita' di `Place` e `HistoricalEvent`
senza inventare equivalenze: alias, provenance, relazioni e conflitti. Applicare
lo stesso ciclo fonte -> documento -> claim -> candidate entity update ->
review, con fixture di un luogo o evento storico e test di regressione su persone.

Esito 2026-11-07: incrementato il ramo Place con guard fail-closed su
`source_document_id` e `source_id` nei link candidati e builder
`CandidatePlaceUpdate` preview-only da claim `unreviewed`. I claim conservano
documento, fonte, URL, evidence span e confidence; valori esistenti/nuovi e
conflitti restano distinguibili, alias e `same_as` richiedono review umana e non
viene scritto il Place canonico. Fixture `places/purocielo.jsonld`; test mirati
37/37 PASS (preview 8, linking 9, modelli 9, pipeline persone 11) e
`git diff --check` PASS. Il builder consuma artifact CandidateEvidenceClaim gia'
prodotto: non aggiunge uno stage CLI/pipeline o una verifica di esistenza del
SourceDocument nel catalogo.

Ulteriore avanzamento 2026-11-07: T48f-h aggiungono il ramo HistoricalEvent su
fixture offline. T48f estrae menzioni da un indice esplicito con label esatta e
indice hash-bound; T48g emette CandidateDocumentEventLink solo per match unico,
con provenance document/segment e stato unreviewed; T48h compone claim e link in
CandidateEventUpdate preview, con allowlist, provenance e revisione umana
obbligatoria. Nessuna scrittura canonica, partecipazione personale o fatto
verificato. Gate: 14 test menzioni, 8 linking e 9 update PASS; py_compile e
`git diff --check` PASS. Il ramo resta callable su artifact ma senza stage
CLI/pipeline o lookup SourceDocument nel catalogo: T48 non e' chiuso a livello
roadmap.
Ulteriore avanzamento 2026-11-07: T48i aggiunge il runner invocabile con
`python -m caduti_fonti_report.document_analysis.event_preview_pipeline`.
Su segmenti, indice evento, HistoricalEvent e CandidateEvidenceClaim espliciti,
compone menzioni, link e CandidateEventUpdate in artifact hash-bound e review-only.
Il retry e' accettato solo se input e artifact sono identici; gli input restano
immutati. Gate: 8 runner, 9 update, 8 linking e 14 mention test PASS; py_compile,
validator JSON Schema e parse TOML PASS. Non estrae claim, non verifica il
catalogo SourceDocument e non e' registrato nel comando root `memoria` o nel
pipeline runner generale; T48 resta aperto.

T48j aggiunge il runner Place `python -m
caduti_fonti_report.document_analysis.place_preview_pipeline`: compone menzioni,
CandidateDocumentPlaceLink e CandidatePlaceUpdate da input espliciti e fixture
offline. Manifest hash-bound, retry verificato, output isolato e review-only;
il Place JSON-LD deve coincidere con il file esplicitamente collegato dall'indice.
Gate T48j: 3 test runner PASS; nessuna scrittura canonica o verifica del catalogo
SourceDocument. T48 resta aperto per eventuale integrazione root/pipeline e lookup.

T48k aggiunge `--source-documents-db` a entrambi i runner. Il database SQLite
deve esistere e viene aperto con `mode=ro`; ogni `source_document_id` citato da
claim o segmenti deve risolversi in `source_documents.document_id`. Il manifest
lega hash del catalogo e ID risolti; ID assenti o schema incompatibile bloccano
la preview. Gate: catalogo 3, HistoricalEvent 10 e Place 4 test PASS, oltre a
py_compile e diff check. Questo verifica l'esistenza dell'identificatore, non
contenuto, provenienza esterna o attendibilita' del documento. T48 resta aperto
per integrazione CLI e review tracciata.

T48l integra i due runner nel comando root `memoria documents` tramite
`place-preview` ed `event-preview`. Tutti i path, incluso il catalogo SQLite,
sono obbligatori; l'output CLI espone soltanto manifest, ID e conteggi, senza
apply o scrittura canonica. Gate: 3 test CLI, 10 runner evento e 4 runner Place
PASS; entrambi gli help CLI e py_compile PASS. Test eseguiti con Python 3.13
di sistema perché la `.venv` locale non carica `PIL._imaging`; il runner root
importa già moduli OCR/VLM in eager mode. T48 resta aperto per review tracciata.

T48m aggiunge `memoria documents preview-review-template` e
`preview-review-record`. Il template deriva link e update dagli artifact
referenziati e hash-verificati nel manifest. La receipt richiede una decisione
univoca per ogni candidato, reviewer, timestamp timezone-aware e provenance
coerente; registra hash di manifest, artifact e decisioni. Non autentica il
reviewer e non applica decisioni a dati canonici. Gate: 5 test review PASS,
inclusi fixture Place/Event, incompletezza, timestamp invalido, tampering,
input invariati e CLI. L'intero percorso software T48 è ora eseguibile su fixture
offline; nessuna review reale o scrittura canonica è avvenuta in questa sessione.

T48n prova il percorso con una pagina pubblica reale da una fonte già catalogata
(`memorie_locali`) e registra il `SourceDocument` nel database operativo.
L'output è una preview con 1 link e 2 aggiornamenti data candidati; il documento
rimane `unreviewed`. T48o aggiunge `register-online-source` con preview/apply
idempotente e `preview-review-wizard`, che mostra contesto ed estratti e crea una
receipt hash-bound solo dopo decisioni e conferma della persona. Le istruzioni
operative sono in `memoria-bootstrap/docs/playbooks/online-source-research-review.md`.
La review umana e' stata completata il 2026-11-08 con il wizard installato: receipt `P:\Comune\Me.Mo.Ri.a\risultati\runs\online-source-purocielo-20261107/review-operational-receipt.json`, hash-bound a manifest e artifact. Sono state accettate tre candidate (un link e due date); il reviewer dichiarato e' `marco`, non autenticato. La receipt non autorizza apply o scrittura canonica; il SourceDocument resta `unreviewed` e il Place/HistoricalEvent canonico e' invariato. T48 e' chiuso sul ciclo di preview e review. T49 puo' essere selezionato come prossimo workstream, usando solo misure effettivamente registrate e mantenendo `unavailable` per token/costi assenti.

### T49 - Review-feedback end-to-end ed evaluation (P2)

Dipendenze: T47, T48. La decisione dello storico puo' richiedere nuove fonti;
tracciare strategia, run, documento nuovo oppure `no_results`, e riconciliare
la memoria di ricerca senza approvazione automatica. KPI: copertura delle fonti,
claim attribuibili, conflitti preservati, tempo di review, failure di retrieval,
confronto costi/token delle sessioni Codex senza inventare risparmi.

Avanzamento 2026-11-07: completate due slice offline. T49a lega l'esito a un
piano, azione, fonte, strategia e run univoci; ambiguita' e provenance mancanti
restano non chiuse. La memoria di ricerca e' una preview append-only, senza write
al profilo. T49b aggiunge un artifact audit-only con coverage per coppia
piano/fonte, distribuzione degli esiti, attribuzione dei claim e metriche
opzionali di conflitti, latenza review e session usage. Gli input sono hash-bound;
gli eventi duplicati o discordanti sono esclusi con motivo. Gate: 22 test
mirati PASS (11 outcome, 3 caller T31, 8 evaluation), `py_compile` e
`git diff --check` PASS.

T49 resta aperto per misure alimentate da sessioni e review effettivamente
registrate: in assenza di tali artifact latenza, conflitti, token e costi sono
`unavailable`. I totali per sessione non dimostrano risparmi o equivalenza dei
task. Gli ID di SourceDocument sono riferimenti dichiarati, non verifiche di
esistenza nel catalogo; non e' avvenuto alcun write canonico. La procedura
operativa per raccogliere outcome, tempi, conflitti e session usage e' in
`memoria-bootstrap/docs/playbooks/codex-person-profile-feedback-loop-core.md`,
sezione "Raccolta delle misure T49".

Ulteriore avanzamento 2026-11-07: T49c aggiunge reviewer e timestamp opzionali
alle tabelle di triage, preserva la compatibilita' legacy e calcola latenza solo
da una coppia timezone-aware valida. T49d collega i tempi di review a un solo
outcome per `action_id` e marca la comparabilita' delle sessioni solo con gruppo,
task hash, modello, ruolo e quality gate espliciti; i record legacy restano utili
per i totali, non per il confronto. T49e produce delta assoluti candidate meno
baseline solo per gruppi con un unico baseline, fingerprint identico e gate
passato; misure mancanti restano `unavailable`, senza claim di risparmio.
Gate finale delle tre slice: 16 test evaluation, 7 test triage, 3 regressioni
T31, `py_compile` e `git diff --check` PASS. Nessuna sessione reale e' stata
misurata in questa sequenza: il completamento roadmap T49 resta aperto.

T49f (2026-11-08) aggiunge `memoria feedback evaluate` al launcher installato, con input espliciti ripetibili, output JSON/Markdown e status KPI. Gate: 17 test evaluation (incluse 26 subtest) PASS; help CLI installato PASS; fixture end-to-end tramite launcher PASS, audit-only e input immutati. Nessuna misura reale e nessun dato canonico scritto.

T49g (2026-11-08) aggiunge `memoria feedback plan` con actions, indice profili, registry e output espliciti. Il piano rimane `unreviewed`, `execution_allowed=false` e `online_search_started=false`. Gate: 7 test plan PASS; smoke via launcher e verifica input invariati PASS. Nessuna ricerca reale o scrittura profilo.

T49h (2026-11-08) aggiunge `memoria feedback outcome`, che richiede action, plan, source, strategy, query, run e stato outcome espliciti; il timestamp e' fornito o catturato all'istante del comando. Gate: 12 test outcome (13 subtest) PASS; help CLI e test subprocess tramite launcher PASS. Fixture preserva binding, input e flag no-profile-write/no-claim-promotion. Nessun run reale creato: T49 resta aperto per dati effettivamente raccolti.

T49i (2026-11-08) espone nel launcher `feedback triage build-table/summarize-table`; summary mantiene binding action_id e classifica timing mancante come `unavailable`. Gate: 8 test (4 subtest) PASS e flusso subprocess da launcher PASS. T49j aggiunge `feedback triage review-wizard`: cattura decisione, reviewer e timestamp per azione e scrive gli artifact solo dopo conferma. Gate: 10 test (4 subtest) PASS, incluso cancel senza output e smoke TTY sintetico tramite launcher; Ruff test e planner/diff gate PASS. Nessuna decisione reale o canonical write.

T49k (2026-11-08) aggiunge il quality gate end-to-end della catena installata triage summary -> outcome -> evaluation. Il fixture lega summary e outcome per `action_id`, misura 60 secondi dai timestamp timezone-aware espliciti e mantiene l'evaluation audit-only; claim/costi/token non forniti restano `unavailable`. Gate: 18 test evaluation (26 subtest) PASS, Ruff test PASS, `git diff --check` e planner validator PASS. Nessuna misura reale e' stata prodotta. Il gate Ruff complessivo del file CLI resta rosso per tre finding gia presenti in HEAD (I001, UP035, F401), non introdotti da T49f.

T49l (2026-11-08) espone `memoria feedback actions`, generando `ResearchFeedbackActionSet` dal launcher installato a partire da `DocumentMentionCandidate`. La preview e' review-only e non promuove menzioni a fatti. Gate: 9 test actions PASS, incluso subprocess launcher; help del comando PASS. Nessun artifact reale generato.

T49m (2026-11-08) lega ogni documento action al SHA-256 del file `DocumentMentionCandidate` consumato (`mentions_sha256`), preservando source/document ID e stato `unreviewed`. Gate: 9 test actions PASS e digest verificato sui byte fixture; nessun input mutato.

T49n (2026-11-08) estende il test d'integrazione via launcher installato da menzioni sintetiche -> actions -> piano profilo/fonte -> tabella triage. `action_id` resta collegato, il piano e' `unreviewed`, `execution_allowed=false` e `online_search_started=false`; gli input sono immutati. Gate: 17 test actions/plan PASS e Ruff mirato PASS. Nessuna decisione umana o ricerca inventata. T49 resta aperto per artifact e misure da una sessione reale.

T49o (2026-11-08) aggiunge `actions_sha256` al `ResearchFeedbackActionReviewSummary`, calcolato sui byte dell’action set letto per il triage. Gate: 10 test e 4 subtest triage PASS; Ruff import check PASS. Decisioni test esclusivamente sintetiche.

T49p (2026-11-08) aggiunge `actions_sha256` al `FeedbackSearchPlanSet`. Gate: 8 test plan PASS, digest verificato sui byte passati al launcher, flag `execution_allowed=false` e `online_search_started=false` invariati.

T49q (2026-11-08) attribuisce l’approvazione del `FeedbackLoopOutcome` solo se plan e review summary contengono lo stesso SHA-256 valido. Digest mancante o discordante mantiene `approved_for_demo=false` e l’esito in attesa di approvazione, con warning esplicita; l’outcome resta registrabile e audit-only. Gate: 50 test e 43 subtest su triage, plan, outcome ed evaluation PASS; Ruff import check PASS. Nessuna ricerca reale eseguita; T49 resta aperta per review, outcome e misure realmente collegati.

T49r (2026-11-08) fa dipendere il KPI review-latency dal binding tra `actions_sha256` del piano e del riepilogo triage. Digest mancante o discordante esclude la durata e registra l’issue esplicita; nessun timestamp e' inferito. Gate: 19 test evaluation (28 subtest) PASS, Ruff import check PASS.

T49s (2026-11-08) rende l’action hash parte della tabella Markdown di triage e invalida una tabella legacy senza hash o compilata su un action set diverso. Gate: 12 test e 4 subtest triage PASS; digest mismatch/missing produce `review_status=invalid` e zero decisioni accettate. Nessuna decisione reale alterata.

T49t (2026-11-08) estende la prova launcher end-to-end da `DocumentMentionCandidate` fino a evaluation: actions -> plan -> triage summary -> outcome -> evaluation. Il fixture verifica hash concordi, decisione e timestamp dichiaratamente sintetici, latenza di review 60 s e flag audit-only. Nessuna ricerca è stata eseguita. Gate complessivo aggiornato: 53 test e 45 subtest su triage, plan, outcome ed evaluation PASS; Ruff import checks PASS.

T49u-w (2026-11-08), tre incrementi sequenziali richiesti dall'utente, completano
il passaggio operativo fino alle action reali senza aprire una ricerca:

- T49u espone `memoria documents text-extract` su sidecar metadata e raw file
  espliciti. Nessuna OCR o scansione ricorsiva; il testo conserva ID e stato
  `unreviewed`. Test mirato e help del launcher PASS.
- T49v espone `memoria documents mention-preview`, componendo chunk, segmenti
  deboli e menzioni da soli `ProcessedDocumentText` selezionati. Manifest con
  digest input/output; claim extraction resta disabilitata. Test mirato, help e
  Ruff test PASS.
- T49w aggiunge a `memoria feedback actions` la selezione per `profile_id` e
  `mention_id` espliciti. Sul DOCX già collegato al run T47 Bendini l'hash raw
  coincide con quello del run; il launcher genera una action per “Bendini
  Walter”, con due date candidate e Imola nello stesso contesto. L'action è
  collegata al profilo soltanto come candidata, resta `unreviewed` e segnala
  identità irrisolta. Gate: 12 test actions PASS, hash menzioni concorde e
  `claim_eligible=false`. Artifact reali in
  `P:\Comune\Me.Mo.Ri.a\risultati\runs\t49w-bendini-existing-run-20261108/`, ignorati da
  Git. Nessuna ricerca, review umana, scrittura database o modifica canonica.

La review umana via wizard è stata completata: summary hash-bound all'action
set, decisione `BUONA`, reviewer dichiarato `marco` e latenza misurata 10 s.
Il plan preview successivo ha restituito `profile_not_found`: l'indice contiene
il profilo, ma il suo `seed.source` è `ricerche\\caduti_purocielo.csv` e il
planner esclude per default i profili legacy seed. Il piano resta
`execution_allowed=false`; nessuna ricerca è partita. T49 resta aperto in attesa
di risolvere l'eleggibilità del profilo o selezionare un profilo/materiale
idoneo. `BUONA` non autorizza la ricerca: prima di qualunque tentativo devono
essere autorizzate esplicitamente action, fonte/strategia e query. Il PDF
candidato del T47 non è stato acquisito né usato in questa slice.

Correzione T49 2026-11-08: i descriptor per entrambi i source ID erano presenti;
il builder derivava la root errata dal path `memoria-sources/registry`. Dopo il
fix e' stato generato il plan Bendini con 5 tentativi: 2 su
`storia_memoria_bo` e 3 su `partigiani_italia`, zero fonti saltate. Il plan
resta `ready_for_review`, `execution_allowed=false` e
`online_search_started=false`. La review `BUONA` classifica l'action, non
conferma l'identita' della mention `Bendini Walter “Ateo”` col profilo
`Bendini Ateo`; le due date di nascita nel DOCX sono alternative. Nessuna query
live e' stata eseguita.

**Priorita' parallele:** Q2 solo come micro-refactor giustificato; T41 gate
statistico OCR separato; T27/T28 cloud solo se necessario al percorso.

Aggiornamento ricerca Bendini 2026-11-08: dopo l'indisponibilita' del browser
locale sono state eseguite quattro varianti autorizzate con un motore web
generale, dopo ulteriore consenso dell'utente. Paese.app indicizza una voce
“Ateo Bendini, 1909, Imola” ([aggregatore](https://paese.app/cognomi/bendini));
e' un candidato esterno, non una conferma d'identita' o un fatto canonico.
Nessuna scheda nominativa dei due archivi e' emersa. Il portale I Partigiani
d'Italia dichiara che l'accesso ai dati e alle riproduzioni delle schede
richiede SPID o CIE ([portale ufficiale](https://partigianiditalia.cultura.gov.it/)).
Non sono stati creati SourceDocument, claim o aggiornamenti profilo; le ricerche
dirette nei siti e la registrazione CLI restano da completare quando il browser
sara' disponibile e senza oltrepassare l'autenticazione.

Rettifica procedurale 2026-11-08: il blocco non e' la disponibilita' del
browser CUA. Esistono `profiles_runner.py`, i connettori Playwright e una
sessione persistente con handoff umano SPID/CIE. Il launcher `memoria` non
espone pero' il runner; il wrapper `run_profiles_meta_search.ps1` usa
`python -m`, non ammesso dalle istruzioni persistenti. Il runner attuale esegue
solo il primo tentativo pianificato e non seleziona un attempt ID arbitrario.
La ripresa richiede una slice del launcher con selezione esplicita dei quattro
tentativi. La ricerca web generale e' stata un ripiego improprio e non ha
prodotto SourceDocument o fatti.

T49u completato 2026-11-08: `memoria sources online run` instrada dal launcher
installato ai connettori esistenti e accetta `--attempt-id` ripetibile. La
validazione del profilo, fonte e ID avviene prima di auth/cache/rete; i template
non selezionati non sono eseguiti. Per Partigiani l'autenticazione SPID/CIE
resta un handoff manuale Playwright. Gate mirato: 34 test e 8 subtest PASS,
launcher subprocess offline PASS, Ruff import check e `git diff --check` PASS.
Nessuna query live e' stata lanciata; le quattro query T49 restano da eseguire
tramite questo comando.

T49v completato 2026-11-08 via launcher e connettori: i due attempt Storia
hanno restituito la stessa pagina persona `Ateo Bendini`; i due attempt
Partigiani hanno restituito una pagina persona `Bendini, Walter Ateo` e una
pagina generica del portale, trattata come risultato non utilizzabile. Due
SourceDocument unici sono registrati in `evidence.sqlite`, entrambi
`unreviewed`/`excerpt_only`; la pagina generica non e' stata registrata. Il
report Partigiani contiene claim candidate non promosse. Gli artifact completi
sono in `P:\Comune\Me.Mo.Ri.a\risultati\runs\t49-bendini-four-searches-20261108\`.
Nessun fatto canonico o profilo e' stato modificato. T49 resta aperto per
revisione umana dell'identita' e delle evidenze.

T49x-z (2026-11-08) proseguono il percorso integrato dai due documenti online
registrati, senza riaprire la ricerca:

- T49x estende `memoria documents text-extract` ai sidecar YAML
  `*.document.yaml` prodotti dai connettori. Mantiene `SourceDocument`, URL,
  titolo, tipo e `review_status`; 7 test mirati PASS. Il launcher ha estratto
  due testi con digest corrispondenti ai contenuti acquisiti.
- T49y genera menzioni dai due testi espliciti: 10 candidate, tutte
  `unreviewed`, claim extraction disabilitata. Sono presenti falsi positivi
  (`Bendini Genere`, `Caduto Commissioni`) e non vanno interpretati come fatti.
- T49z genera un'action candidata `Walter Ateo` collegata al profilo solo come
  `unreviewed_candidate_link`, più un piano con 5 tentativi proposti. Plan e
  action sono hash-bound; `execution_allowed=false` e
  `online_search_started=false`. Il wizard registra la decisione `BUONA`
  (reviewer dichiarato `marco`, latenza misurata 73 s): è giudizio sull'utilità
  dell'action, non sull'identità e non autorizza nuove query. Tra i cinque
  tentativi del piano, quattro erano già stati eseguiti e
  `solo-cognome-contains` resta esplicitamente escluso dall'utente; nessuno è
  stato rilanciato.

Artifact operativi in
`P:\Comune\Me.Mo.Ri.a\risultati\runs\t49-bendini-four-searches-20261108\`.
Nessuna identità, data o claim è stata approvata e nessun profilo canonico è
stato modificato.

Nota T49 del 2026-11-09: nel dialogo con l'utente e' stato confermato il
collegamento d'identita' fra Bendini Ateo/Ateo Bendini. Alcuni valori sono
stati accettati solo come candidati; Walter nel nome, genere e serie archivistica
restano da verificare. Le risposte non sono state convertite retroattivamente
in receipt o timestamp, non promuovono claim a fatti verificati e non modificano
il profilo canonico.

Aggiornamento T49 2026-11-14: due attempt autorizzati su `storia_memoria_bo`
sono convergiti sulla stessa pagina, registrata come SourceDocument
`unreviewed`/`excerpt_only`. La preview menzioni/action e la review `BUONA`
(reviewer dichiarato Marco Fabbri, 26 s) restano candidate-only. `claims-build`
sul report a due risultati ha fallito fail-closed per claim ID duplicati; il
report e rimasto intatto.

Dopo ulteriore autorizzazione esplicita, T49-D ha eseguito un solo attempt
`cognome-nome-contains` su `partigiani_italia` per Toni Teodosio, dopo handoff
SPID/CIE manuale. Il risultato ha acquisito due schede (`Antonioli, Teodosio`
e `Toni, Teodosio`) e 10 immagini correlate. Entrambi i SourceDocument restano
`unreviewed`; nessuna identita o fatto e stato promosso e nessun profilo canonico
e stato modificato. L'outcome/evaluation del follow-up puo ora essere collegato
agli ID reali dopo registrazione nel catalogo operativo.

### T50 - Review auditabile dei claim persona e candidate update (P1, completato 2026-11-09)

Obiettivo: collegare `CandidateEvidenceClaimSet` con riferimenti a
`SourceDocument` a una revisione umana per claim, poi a una
`CandidateProfileUpdate` preview-only. Le decisioni di review non autorizzano
nuove ricerche, non promuovono claim a fatti verificati e non applicano modifiche
canoniche.

T50a (2026-11-09) aggiunge `memoria review claims-preview`: da un set di claim
esplicito genera queue JSON/Markdown e manifest con SHA-256 dell'input e degli
artifact, preservando i payload/provenance e lasciando ogni claim `unreviewed`.
Il comando rifiuta ID o provenance mancanti, claim duplicati e stati gia'
revisionati; retry identico accettato, output divergente rifiutato. Gate: 7 test
e 23 subtest mirati PASS, launcher subprocess PASS, help CLI, Ruff mirato e
`git diff --check` PASS. Il manifest dichiara che l'esistenza dei
`SourceDocument` nel catalogo non e' stata verificata. Nessuna decisione,
receipt, promozione o scrittura canonica.

T50b (2026-11-09) aggiunge `memoria review claims-wizard`: verifica manifest,
queue, Markdown e input, presenta un claim alla volta e raccoglie reviewer,
decisione, nota e timestamp timezone-aware. La receipt hash-binds gli artifact
e viene scritta solo dopo conferma finale; input mutati, cancel, conferma assente
e output gia' esistente falliscono senza sovrascrittura. Gate: 13 test e 36
subtest PASS; help/non-interactive launcher, smoke TTY sintetico, Ruff e diff
check PASS. Nessuna decisione reale replayed, claim promosso o modifica
canonica. L'identita' del reviewer non e' autenticata e l'esistenza del
SourceDocument nel catalogo non e' verificata.

T50c (2026-11-09) aggiunge `memoria review claims-updates-preview`: valida la
receipt completa e i digest del manifest, queue, Markdown e CandidateEvidenceClaimSet
originale; richiede che le decisioni coprano la queue una volta e che il profilo
JSON-LD corrisponda. Solo `accept_candidate` alimenta `CandidateProfileUpdate`
pending; gli altri esiti sono esclusi. Claim, SourceDocument, URL e decisioni
restano collegati, i conflitti sono instradati alla discussione e l'output e'
hash-bound/retry-idempotent. Gate: 13 test e 17 subtest PASS, inclusa regressione
per date complete con stesso mese ma giorno diverso; launcher help/subprocess,
Ruff mirato e diff check PASS. Quattro finding Ruff nel modulo preesistente sono
stati verificati anche su HEAD. Nessun profilo modificato e nessun `verified_fact`
creato.

### T51 - Collegare report di ricerca e review claim persona (P1, completato 2026-11-09)

T51a (2026-11-09) aggiunge `memoria review claims-build`: converte il solo
`profile_id` selezionato da un report fonte esplicito in
`CandidateEvidenceClaimSet`, con manifest hash-bound e Markdown. Richiede
coerenza fra profilo del risultato e `subject_id`, risolve ogni claim su un
unico documento nello stesso risultato e deriva `source_id`, URL e data accesso
dal documento collegato. Preserva quote, confidence, metodo, attempt e contesto;
claim fuori fonte selezionata, ambigui, duplicati o già revisionati falliscono.
Gate: 12 test e 29 subtest PASS, launcher help/success/error e catena
`claims-build` -> `claims-preview` su fixture PASS, Ruff e diff check PASS.
Nessun accesso al catalogo o uso/scrittura degli artifact reali T49.

T51b (2026-11-09) rende `--source-documents-db` obbligatorio in
`memoria review claims-preview`. Il resolver SQLite read-only registra path,
digest combinato, SHA-256 separati database/WAL e l'elenco esatto degli ID
risolti nel manifest e nella queue. Wizard e `claims-updates-preview` ricontrollano
membership e digest; catalogo o WAL cambiati invalidano receipt e consumer.
Output directory che collidono con DB/WAL/SHM sono rifiutate. Gate: 50 test e
97 subtest PASS su review, update, report adapter e resolver, inclusa regressione
Place/Event; launcher subprocess e catena TTY sintetica build -> catalog-bound
preview -> receipt -> update PASS, Ruff mirato e diff check PASS. Nessun DB
operativo reale letto o modificato. I manifest non catalog-bound v1.0 non sono
accettati dalla review operativa v1.1.

### T52 - Hardening del ciclo review persona T50/T51 (P1)

T52a - Rendere il wizard claims review comprensibile e generico: mostrare
proprieta', valore, profilo proposto e provenienza recuperata dal catalogo; non
includere identificativi reali o euristiche specifiche di persone nel codice.
Il catalog membership check non dimostra l'identita'. Gate 2026-11-14: fixture
sintetiche mostrano titolo/URL dal catalogo, campo spiegato e decisione
contestualizzata; rimossi riferimenti reali hardcoded.
22 test e 42 sottocasi su wizard/catalogo PASS; Ruff e diff check PASS.

T52b - Gestire esplicitamente la compatibilita' delle preview quando cambia il
contratto della queue. Artifact precedenti devono restare consumabili se
compatibili oppure essere rifiutati con errore di versione e istruzioni chiare;
mai fallire per campi vuoti aggiunti implicitamente. Gate 2026-11-14: nuove
preview v1.2; manifest/queue v1.1 restano consumabili con forma legacy e hash
verificati. Test di compatibilita' inclusi nei 22 test e 42 sottocasi PASS;
Ruff e diff check PASS.

T52c - Riconciliare i campi `person.given_name` e `person.family_name` con i
valori strutturati gia' presenti nel profilo. Le divergenze devono apparire come
conflitti candidati, senza scrivere il profilo o promuovere fatti. Gate
2026-11-14: `given_name` e `family_name` leggono i campi strutturati;
candidato concorde classificato `confirm_existing`, cognome divergente
`conflict_or_revision`. Profilo resta immutato. Totale gate: 36 test e 60
sottocasi PASS; Ruff F-check e diff check PASS. Ruff completo segnala E501
preesistenti in file/moduli toccati, non introdotti dalle modifiche.

T52a-c completati il 2026-11-14. La sequenza non ha avviato ricerche live,
riusato decisioni chat come receipt o applicato aggiornamenti canonici. La prossima corsia operativa è T53-T58; T41 OCR e T27/T28 pCloud sono
sospesi per decisione successiva dell'utente.

## Confini repository

- `memoria-bootstrap`: documentazione operativa e decisioni.
- `memoria-engine`: package Python, test e CLI installabile.
- `memoria-workspace`: manifest e descrizione del data root esterno.
- `memoria-knowledge`: conoscenza storica e modelli concettuali.
- `memoria-rules`: regole deterministiche e criteri di validazione.
- `memoria-sources`: descrizione e wrapper delle fonti.

## Workspace operativo

Il workspace operativo resta fuori dai repository Git. Il backend locale
compatibile attuale e':

```text
P:\Comune\Me.Mo.Ri.a
```

La risoluzione locale legacy deve continuare a seguire questo ordine finche'
non viene introdotto il manifest provider-aware:

1. parametro `--data-root`;
2. variabile ambiente `MEMORIA_DATA_ROOT`;
3. `../memoria-workspace/manifest.yml`;
4. errore chiaro se non disponibile.

La destinazione architetturale e' un `WorkspaceStorage` pluggable: il motore
deve lavorare su path logici del workspace, mentre il backend puo' essere
`local`, `pcloud` o un provider futuro. `P:\Comune\Me.Mo.Ri.a` resta quindi
backend locale compatibile, non vincolo architetturale permanente.

## Strategia CLI cross-platform

La CLI Python installabile `memoria` e' l'unica autorita' per i workflow
operativi. Deve restare eseguibile come console script su Windows e Linux,
usando path espliciti, `MEMORIA_DATA_ROOT` o manifest per risolvere il data root.

Debito tecnico CLI: `scripts/memoria.ps1` contiene una superficie PowerShell
autonoma che si sovrappone alla CLI Python e non inoltra tutti i comandi. La
coesistenza di dispatcher con lo stesso nome e' una duplicazione di interfaccia
da rimuovere. Inventariare i comandi e i comportamenti PowerShell, migrare nella
CLI Python quelli ancora mancanti e verificare la parita' con test. Subito dopo
la migrazione completa, eliminare l'implementazione autonoma PowerShell: nella
stessa chiusura il percorso `.ps1` puo' restare soltanto come launcher sottile
che inoltra senza filtri ogni argomento alla CLI Python. Non mantenere un
periodo di doppia implementazione o comandi divergenti.

I wrapper OS-specifici sono ammessi esclusivamente come launcher sottili. La
logica di dominio, selezione run, review, fonti e decisioni deve vivere una
sola volta nella CLI Python. Ogni migrazione deve essere incrementale,
behavior-preserving, verificata offline e mantenere provenance, audit e
guardrail. L'MVP finanziatori non giustifica una seconda implementazione CLI:
anche i workflow Windows gia' validati rientrano nell'inventario di parita'.

## Milestone tecniche

### T1 - Baseline multi-repo validabile

Dipendenze: nessuna.

Collegamento MVP: Incremento MVP 0 - Baseline post-migrazione.

Criteri di ingresso:

- workspace multi-repo presente;
- data root esterno noto;
- vincolo di non copiare dati reali confermato.

Criteri di uscita:

- repository sibling verificati;
- `memoria-workspace` confermato descriptor-only;
- data root esterno raggiungibile in sola lettura;
- checklist post-migrazione aggiornata.

Stato: chiusa.

### T2 - CLI diagnostica installabile

Dipendenze: T1.

Collegamento MVP: Incremento MVP 0 - Baseline post-migrazione.

Criteri di ingresso:

- `memoria-engine` installabile o problemi di packaging documentati;
- entry point CLI esistente identificato;
- decisione presa di non creare una seconda CLI.

Criteri di uscita:

- `memoria data-root` funziona;
- `memoria inventory` funziona senza opzioni;
- `memoria doctor` verifica data root e repository sibling;
- `pytest` passa;
- documentazione CLI aggiornata.

Stato: chiusa.

### T3 - Workspace inventory non invasivo

Dipendenze: T2.

Collegamento MVP: Incremento MVP 0 - Baseline post-migrazione, preparazione
leggera per Incremento MVP 1.

Criteri di ingresso:

- CLI diagnostica installabile disponibile;
- data root risolvibile tramite `--data-root`, `MEMORIA_DATA_ROOT` o manifest;
- vincolo read-only sul data root confermato.

Criteri di uscita:

- `memoria inventory` continua a funzionare senza opzioni;
- `memoria inventory --section risultati` produce un riepilogo leggero;
- `memoria inventory --section documenti_processati` produce un riepilogo leggero;
- `memoria inventory --section all` produce riepilogo delle sezioni supportate;
- `memoria inventory --output markdown` produce markdown leggibile;
- nessuna scansione ricorsiva profonda;
- nessun file del data root modificato;
- `pytest` passa.

Stato: chiusa.

### T4 - Procedura agent autonoma

Dipendenze: T3.

Collegamento MVP: supporta tutti gli incrementi MVP evitando salti di milestone.

Criteri di ingresso:

- roadmap master, MVP e tecnica disponibili;
- `current-next-increment.md` presente;
- decision log presente;
- playbook sviluppatore presente.

Criteri di uscita:

- procedura giornaliera agent documentata;
- prompt riutilizzabile per nuove sessioni disponibile;
- `current-next-increment.md` usa sezioni operative standard;
- roadmap tecnica contiene ID, dipendenze, criteri di ingresso e uscita;
- decisioni nuove registrate se necessario.

Stato: chiusa.

### T5 - MVP demo scoping read-only

Dipendenze: T4.

Collegamento MVP: Incremento MVP 1 - Demo review minima.

Criteri di ingresso:

- processo agent autonomo documentato;
- inventario superficiale disponibile;
- vincoli su data root esterno e dati reali confermati.

Criteri di uscita:

- perimetro demo MVP descritto in documentazione;
- criteri di selezione di un set piccolo e controllato definiti;
- nessun documento reale copiato nei repository;
- nessun OCR, extraction, JSON-LD o pipeline lanciato;
- decisioni metodologiche registrate nel decision log se introdotte.

Stato: chiusa.

### T6 - Migrazione catalogo fonti in memoria-sources

Dipendenze: T5.

Collegamento MVP: supporto tecnico a Incremento MVP 1, separando cataloghi
fonte da codice installabile.

Criteri di ingresso:

- perimetro demo MVP read-only documentato;
- residui post-migrazione in `memoria-engine/ricerche` identificati;
- repository `memoria-sources` disponibile.

Criteri di uscita:

- registry e livelli dichiarativi fonte presenti in `memoria-sources`;
- `memoria-engine` risolve `memoria-sources` come catalogo primario;
- fallback legacy su `ricerche` mantenuto per transizione;
- test mirati passano;
- nessun documento reale copiato nei repository;
- nessun OCR, extraction, JSON-LD o pipeline lanciato.

Stato: chiusa.

### T7 - Hardening wrapper e rimozione duplicati source

Dipendenze: T6.

Collegamento MVP: supporto tecnico a Incremento MVP 1.

Criteri di ingresso:

- catalogo fonte primario in `memoria-sources`;
- fallback legacy ancora presente in `memoria-engine/ricerche`;
- script e documentazione con riferimenti legacy identificati.

Criteri di uscita:

- script PowerShell e documentazione puntano al registry in `memoria-sources`;
- test completi o suite mirata estesa passano;
- duplicati legacy `source_*` rimossi o marcati per rimozione con decisione
  esplicita;
- nessun dato reale copiato nei repository;
- nessun OCR, extraction, JSON-LD o pipeline lanciato.

Stato: chiusa.

### T8 - Rimozione duplicati source legacy

Dipendenze: T7.

Collegamento MVP: supporto tecnico a Incremento MVP 1.

Criteri di ingresso:

- wrapper e documentazione puntano a `memoria-sources`;
- duplicati `source_*` marcati come fallback legacy;
- test mirati T7 passanti.

Criteri di uscita:

- duplicati `memoria-engine/ricerche/source_*` rimossi fisicamente;
- resolver Python continua a usare `memoria-sources`;
- eventuali riferimenti legacy rimasti sono solo test espliciti o documentazione
  storica;
- suite estesa passa;
- nessun dato reale copiato nei repository;
- nessun OCR, extraction, JSON-LD o pipeline lanciato.

Stato: chiusa.

### T9 - Classificazione residui knowledge

Dipendenze: T8.

Collegamento MVP: supporto tecnico a Incremento MVP 1.

Criteri di ingresso:

- duplicati source rimossi da `memoria-engine/ricerche`;
- residui non-source ancora presenti in `memoria-engine/ricerche`;
- piano residui post-migrazione disponibile.

Criteri di uscita:

- `places/` e `military_glossaries/` classificati per ownership;
- destinazione `memoria-knowledge` confermata o alternative motivate;
- loader e riferimenti da aggiornare identificati;
- nessun dato reale copiato dal data root esterno;
- nessun OCR, extraction, JSON-LD o pipeline lanciato.

Stato: chiusa.

### T10 - Migrazione knowledge minima

Dipendenze: T9.

Collegamento MVP: supporto tecnico a Incremento MVP 1.

Criteri di ingresso:

- `places/` e `military_glossaries/` classificati come knowledge versionabile;
- destinazioni `memoria-knowledge/places` e
  `memoria-knowledge/glossary/military` confermate;
- loader e wrapper legacy identificati.

Criteri di uscita:

- seed versionabili copiati da `memoria-engine/ricerche/places` a
  `memoria-knowledge/places`;
- glossari militari copiati da `memoria-engine/ricerche/military_glossaries` a
  `memoria-knowledge/glossary/military`;
- loader e wrapper preferiscono `../memoria-knowledge` mantenendo fallback
  legacy espliciti se necessari;
- test mirati place linking, military glossary e runner passano;
- nessun dato reale copiato dal data root esterno;
- nessun OCR, extraction, JSON-LD o pipeline lanciato.

Stato: chiusa.

### T11 - Rimozione legacy knowledge

Dipendenze: T10.

Collegamento MVP: supporto tecnico a Incremento MVP 1.

Criteri di ingresso:

- seed versionabili presenti in `memoria-knowledge`;
- loader e wrapper preferiscono `../memoria-knowledge`;
- fallback legacy `places/` e `military_glossaries/` ancora presenti in
  `memoria-engine/ricerche`.

Criteri di uscita:

- `memoria-engine/ricerche/places` rimosso o marcato come fallback non
  operativo motivato;
- `memoria-engine/ricerche/military_glossaries` rimosso o marcato come fallback
  non operativo motivato;
- riferimenti runtime a `ricerche/places` e `ricerche/military_glossaries`
  assenti o esplicitamente legacy;
- test mirati place linking, military glossary e runner passano;
- nessun dato reale copiato dal data root esterno;
- nessun OCR, extraction, JSON-LD o pipeline lanciato.

Stato: chiusa.

### T12 - Audit profili persona e seed

Dipendenze: T11.

Collegamento MVP: supporto tecnico a Incremento MVP 1.

Criteri di ingresso:

- residui source e knowledge rimossi o migrati;
- `person_profiles/`, `caduti_purocielo.csv` e `mvp/` ancora presenti in
  `memoria-engine/ricerche`;
- vincoli su dati reali e seed legacy confermati.

Criteri di uscita:

- `person_profiles/`, `caduti_purocielo.csv` e `mvp/` classificati per
  ownership, rischio e destinazione;
- riferimenti runtime, wrapper e documentazione da aggiornare identificati;
- eventuale destinazione `memoria-knowledge`, data root esterno o fixture
  sintetiche motivata;
- nessun dato reale copiato dal data root esterno;
- nessun OCR, extraction, JSON-LD o pipeline lanciato.

Stato: chiusa.

### T13 - Hardening default profili persona e seed

Dipendenze: T12.

Collegamento MVP: supporto tecnico a Incremento MVP 1.

Criteri di ingresso:

- `person_profiles/`, `caduti_purocielo.csv` e `mvp/` classificati per
  ownership, rischio e destinazione;
- riferimenti runtime e documentali legacy identificati;
- vincolo di non copiare dati reali nei repository confermato.

Criteri di uscita:

- default runtime che puntano a `memoria-engine/ricerche/person_profiles` resi
  espliciti o sostituiti da risoluzione tramite data root esterno;
- default runtime che puntano a `memoria-engine/ricerche/caduti_purocielo.csv`
  rimossi o bloccati salvo input esplicito;
- riferimenti documentali aggiornati per distinguere profili operativi, preview
  e fixture sintetiche;
- test mirati su profili persona, runner e wrapper passano;
- nessun dato reale copiato dal data root esterno;
- nessun OCR, extraction, JSON-LD o pipeline lanciato.

Stato: chiusa.

### T13b - CLI stato profili e schede da data root

Dipendenze: T13.

Collegamento MVP: supporto tecnico a Incremento MVP 1, rendendo verificabile lo
stato delle schede/profili senza tornare ai wrapper PowerShell con path manuali.

Criteri di ingresso:

- CLI Python diagnostica `memoria` installabile;
- default legacy verso `memoria-engine/ricerche/person_profiles` rimossi;
- data root risolvibile tramite `--data-root`, `MEMORIA_DATA_ROOT` o manifest;
- profili operativi attesi nel data root esterno, non nel package.

Criteri di uscita:

- comando CLI read-only per stato profili/schede disponibile, ad esempio
  `memoria profiles status` o nome equivalente documentato;
- il comando risolve l'indice profili dal data root esterno senza richiedere
  `-ProfilesIndex` nei casi ordinari;
- nessun fallback verso `memoria-engine/ricerche/person_profiles`;
- output sintetico leggibile con conteggi, path risolto e stato review/pubblicazione
  quando disponibile;
- test mirati CLI passano;
- documentazione CLI aggiornata;
- nessun dato reale copiato nei repository;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Stato: chiusa.

### T14 - Prompt e regole operative

Dipendenze: T13b.

Collegamento MVP: supporto tecnico a Incremento MVP 1.

Criteri di ingresso:

- default profili persona e seed hardenizzati;
- `llm_prompts/` ancora presente in `memoria-engine/ricerche`;
- vincoli su dati reali, prompt operativi e regole deterministiche confermati.

Criteri di uscita:

- `llm_prompts/` classificato per ownership, rischio e destinazione;
- destinazione `memoria-rules`, `memoria-bootstrap`, fixture sintetiche o
  mantenimento legacy motivata;
- riferimenti runtime, wrapper e documentazione da aggiornare identificati;
- nessun dato reale copiato dal data root esterno;
- nessun OCR, extraction, JSON-LD o pipeline lanciato.

Stato: chiusa.

### T15 - Migrazione prompt/rules LLM minima

Dipendenze: T14.

Collegamento MVP: supporto tecnico a Incremento MVP 1, mantenendo prompt e
contratti LLM preview-only in un repository di regole invece che nel package
installabile.

Criteri di ingresso:

- `llm_prompts/` classificato per ownership, rischio e destinazione;
- destinazione `memoria-rules/llm_prompts` confermata;
- riferimenti runtime, test e documentazione legacy identificati.

Criteri di uscita:

- prompt e schema chunk classification versionabili presenti in
  `memoria-rules/llm_prompts/chunk_classification/`;
- `memoria-engine` preferisce `../memoria-rules` per contratti LLM se deve
  leggerli da file;
- test mirati `test_llm_chunk_classifier` aggiornati e passanti;
- fallback legacy verso `memoria-engine/ricerche/llm_prompts` mantenuto solo per
  la transizione, poi rimosso in T16;
- nessun dato reale copiato dal data root esterno;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Stato: chiusa.

### T16 - Rimozione legacy llm_prompts

Dipendenze: T15.

Collegamento MVP: supporto tecnico a Incremento MVP 1.

Criteri di ingresso:

- contratti LLM presenti in `memoria-rules`;
- resolver/test preferiscono `../memoria-rules`;
- fallback legacy `memoria-engine/ricerche/llm_prompts` ancora presente.

Criteri di uscita:

- `memoria-engine/ricerche/llm_prompts` rimosso o marcato come fallback non
  operativo motivato;
- riferimenti runtime/documentali al path legacy assenti o esplicitamente
  storici;
- test mirati LLM chunk classifier passanti;
- nessun dato reale copiato dal data root esterno;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Stato: chiusa.

### T17 - Contratto stato editoriale profili/schede

Dipendenze: T13b, T16.

Collegamento MVP: supporto diretto a Incremento MVP 1, rendendo esplicito lo
stato editoriale delle schede revisionabili senza trasformarle in schede
definitive.

Criteri di ingresso:

- `memoria profiles status` disponibile e testato;
- i profili canonici nel data root esterno sono leggibili in sola lettura;
- gap confermato: i profili hanno `review_status` sui singoli `search_hints`,
  ma non campi di stato editoriale di scheda/profilo;
- nessuna modifica diretta ai 57 profili reali autorizzata in questo incremento.

Criteri di uscita:

- contratto minimo documentato per `profile_status`, `review_status` e
  `publication_status`;
- collocazione dei campi decisa e motivata, ad esempio top-level oppure
  `metadata`;
- distinzione documentata tra stato della scheda/profilo e stato dei singoli
  `search_hints`;
- valori iniziali ammessi definiti per profili seed/preview non revisionati;
- piano di migrazione controllata sul data root esterno preparato come
  incremento successivo, con dry-run e backup espliciti;
- test CLI da aggiornare o aggiungere identificati;
- nessun dato reale modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Stato: chiusa.

### T18 - Dry-run inizializzazione stato editoriale

Dipendenze: T17.

Collegamento MVP: supporto diretto a Incremento MVP 1, preparando una
inizializzazione auditabile degli stati editoriali senza scrittura immediata sui
profili canonici.

Criteri di ingresso:

- contratto T17 documentato;
- CLI `memoria profiles status` disponibile;
- data root esterno accessibile in sola lettura;
- nessuna autorizzazione alla scrittura sui 57 profili reali ancora concessa.

Criteri di uscita:

- dry-run read-only sui profili canonici completato;
- numero di profili privi dei campi editoriali riportato;
- piano di patch per i soli campi `metadata.profile_status`,
  `metadata.review_status`, `metadata.publication_status` definito;
- garanzia documentata che `search_hints`, claim e oggetti annidati non vengano
  modificati dal piano;
- strategia di backup e rollback definita per un eventuale incremento
  applicativo successivo;
- test CLI da aggiornare o aggiungere elencati;
- nessun profilo reale modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Stato: chiusa.

### T19 - Piano CLI operativa cross-platform

Dipendenze: T18.

Collegamento MVP: supporta Incremento MVP 1 senza bloccare la demo PowerShell,
preparando la portabilita' Linux e la riduzione della logica nei wrapper.

Criteri di ingresso:

- CLI Python diagnostica `memoria` disponibile e testata;
- `scripts/memoria.ps1` operativo per review, consolidate e sources;
- MVP finanziatori previsto su Windows/PowerShell per praticita';
- esigenza cross-platform Linux esplicitata.

Criteri di uscita:

- decisione documentata: CLI Python `memoria` come superficie canonica futura;
- wrapper PowerShell classificato come compat/Windows e non come destinazione
  architetturale definitiva;
- possibile wrapper Linux classificato come facciata sottile, non duplicazione
  della logica;
- lista prioritaria dei primi workflow da portare o esporre via bridge Python
  definita, ad esempio `review discover/status/start/work`;
- criteri di compatibilita' definiti: output, selezione run, file sessione e
  path data-root invariati rispetto ai workflow PowerShell;
- nessuna migrazione funzionale obbligatoria per l'MVP finanziatori;
- nessun dato reale copiato nei repository;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Stato: chiusa.

### T20 - Bridge CLI Python review read-only

Dipendenze: T19.

Collegamento MVP: supporta Incremento MVP 1 rendendo orientamento e
visualizzazione del lavoro di review accessibili dalla CLI Python canonica,
senza bloccare o sostituire i workflow PowerShell dell'MVP finanziatori.

Criteri di ingresso:

- piano T19 chiuso;
- CLI Python diagnostica `memoria` disponibile;
- workflow PowerShell `review discover/status/work` documentati e testati;
- contratti di sessione review esistenti noti:
  `database/memoria_review_session.active.json`.

Criteri di uscita:

- `memoria review discover` disponibile in sola lettura;
- `memoria review status` disponibile in sola lettura;
- `memoria review work` disponibile in sola lettura su sessione attiva
  esistente;
- nessun comando Python crea o modifica sessioni, decisioni, profili,
  `verified_facts` o artefatti canonici;
- selezione run, conteggi principali e path osservabili restano compatibili con
  il wrapper PowerShell per il primo orientamento operativo;
- test mirati CLI passano;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Stato: chiusa.

### T21 - Bridge CLI Python consolidate read-only

Dipendenze: T20.

Collegamento MVP: supporta Incremento MVP 1 rendendo visibile lo stato degli
artefatti consolidati preview dalla CLI Python canonica, senza sostituire i
comandi PowerShell che generano preview o gestiscono sessioni operative.

Criteri di ingresso:

- T20 chiuso;
- CLI Python `memoria` espone gia' un primo bridge operativo read-only;
- workflow PowerShell `consolidate discover/status` documentati e testati;
- contratto di sessione consolidate esistente noto:
  `database/memoria_consolidate_session.active.json`.

Criteri di uscita:

- `memoria consolidate discover` disponibile in sola lettura;
- `memoria consolidate status` disponibile in sola lettura;
- nessun comando Python crea o modifica sessioni consolidate, ledger,
  `verified_facts`, store o profili JSON-LD;
- selezione run, conteggi principali e path osservabili restano compatibili con
  il wrapper PowerShell per il primo orientamento operativo;
- test mirati CLI passano;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Stato: chiusa.

### T22 - Bridge CLI Python sources read-only

Dipendenze: T21.

Collegamento MVP: supporta Incremento MVP 1 rendendo visibile dalla CLI Python
canonica lo stato delle fonti online/offline e dei candidati di intake, senza
avviare rete, download, browser, OCR o pipeline.

Criteri di ingresso:

- T21 chiuso;
- CLI Python `memoria` espone gia' bridge operativi read-only per review e
  consolidate;
- workflow PowerShell `sources online/offline discover/status` documentati e
  testati;
- contratto di sessione sources online esistente noto:
  `database/memoria_sources_online_session.active.json`.

Criteri di uscita:

- `memoria sources online discover` disponibile in sola lettura;
- `memoria sources online status` disponibile in sola lettura;
- `memoria sources offline discover` disponibile in sola lettura;
- `memoria sources offline status` disponibile in sola lettura;
- nessun comando Python crea o modifica sessioni sources, cartelle intake,
  download, store, run, OCR, pipeline o profili JSON-LD;
- registry fonti da `memoria-sources` con fallback compatibili, indice profili
  pilota, sessione attiva e cartelle offline sono letti superficialmente con
  output compatibile per il primo orientamento operativo;
- test mirati CLI passano;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Stato: chiusa.

### T23 - Decisione cloud workspace pluggable

Dipendenze: T22.

Collegamento MVP: supporta Incremento MVP 1 mantenendo i dati reali fuori da
Git e preparando un workspace condivisibile senza dipendere da un drive Windows
specifico.

Criteri di ingresso:

- T22 chiuso;
- draft architetturale cloud workspace disponibile;
- esigenza esplicitata di accedere a cartelle pCloud esistenti via REST prima di
  migrare o ricreare strutture;
- vincolo confermato: nessun dato reale copiato nei repository e nessuna
  chiamata cloud obbligatoria in questo incremento.

Criteri di uscita:

- decisione architetturale registrata: workspace operativo come risorsa logica
  pluggable;
- `P:\Comune\Me.Mo.Ri.a` riclassificato come backend locale compatibile;
- pCloud scelto come primo backend cloud candidato, con uso iniziale read-only
  per verificare cartelle esistenti via REST;
- sequenza tecnica successiva definita: interfaccia storage, driver local,
  manifest provider-aware, pCloud read-only, pCloud write diagnostico e cache;
- MVP PowerShell/local non bloccato dalla traiettoria cloud;
- nessun driver cloud implementato;
- nessuna chiamata reale a pCloud eseguita;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Stato: chiusa.

### T24 - WorkspaceStorage interface e driver local

Dipendenze: T23.

Collegamento MVP: preserva il comportamento locale esistente mentre introduce il
contratto necessario per backend cloud futuri.

Criteri di ingresso:

- T23 chiuso;
- interfaccia minima definita nei documenti;
- nessuna modifica cloud richiesta.

Criteri di uscita:

- interfaccia Python `WorkspaceStorage` o equivalente disponibile;
- `LocalWorkspaceStorage` implementa `exists`, `list_dir`, `read_bytes`,
  `write_bytes` controllato, `mkdir` controllato e `stat`;
- almeno un comando diagnostico usa il driver local senza cambiare output
  osservabile;
- test unitari offline passano;
- nessun accesso cloud eseguito;
- nessun dato reale copiato nei repository.

Stato: chiusa.

### T25 - Manifest workspace provider-aware

Dipendenze: T24.

Collegamento MVP: permette di selezionare backend locale o cloud senza cambiare
codice applicativo.

Criteri di ingresso:

- T24 chiuso;
- manifest attuale descriptor-only disponibile;
- compatibilita' con `MEMORIA_DATA_ROOT` da preservare.

Criteri di uscita:

- `memoria-workspace/manifest.yml` supporta `workspace.provider`;
- provider `local` mantiene compatibilita' con il path esistente;
- provider `pcloud` puo' essere descritto senza salvare segreti;
- resolver CLI legge il nuovo formato e mantiene fallback legacy;
- test manifest/resolver passano.

Stato: chiusa.

### T26 - PCloudWorkspaceStorage read-only con mock HTTP

Dipendenze: T25.

Collegamento MVP: verifica l'accesso a cartelle cloud esistenti senza scritture
e senza migrazione dati.

Criteri di ingresso:

- T25 chiuso;
- token pCloud gestito solo tramite variabile ambiente o secret manager;
- nessun test live obbligatorio.

Criteri di uscita:

- driver pCloud read-only implementa `exists`, `list_dir`, `read_bytes` o
  download controllato, e `stat`;
- `list_dir` usa `folderid` quando disponibile e `path` solo per bootstrap;
- comando diagnostico read-only mostra `folderid`, path e contenuti sintetici
  di una cartella esistente;
- test con mock HTTP passano;
- test live opzionale disabilitato di default;
- nessuna scrittura cloud eseguita dai test standard.

Stato: chiusa il 2026-09-12 per il perimetro read-only con mock HTTP; l'accesso
live resta in hold finche' l'API pCloud non e' verificata e non viene data
autorizzazione esplicita con credenziali locali.

### T26a - Bridge CLI Python review decisions read-only

Dipendenze: T20, T25.

Collegamento MVP: supporta Incremento MVP 1 rendendo visibile dalla CLI Python
canonica lo stato delle decisioni umane review gia' registrate negli artefatti
preview, senza applicare nuove decisioni e senza dipendere dal backend cloud.

Criteri di ingresso:

- T20 chiuso;
- T26 pCloud in hold o non prioritario per la demo MVP locale;
- sessioni e summary decisioni review preview gia' prodotti dai workflow
  PowerShell o dagli artefatti di run;
- vincolo confermato: nessuna scrittura su sessioni, decisioni, profili,
  `verified_facts`, store o artefatti canonici.

Criteri di uscita:

- `memoria review decisions` disponibile in sola lettura;
- il comando legge la sessione review attiva se esiste, altrimenti usa la run
  candidata consigliata dalla discovery read-only;
- output sintetico con run, path del summary decisioni, conteggi totali,
  decisioni storiche sostanziali e distribuzioni per azione/stato/tipo soggetto;
- nessun comando Python registra decisioni o sostituisce i comandi PowerShell
  decisionali dell'MVP finanziatori;
- test mirati CLI passano;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Stato: chiusa.

### T26b - Bridge CLI Python MVP demo status read-only

Dipendenze: T20, T21, T22, T26a.

Collegamento MVP: supporta Incremento MVP 1 componendo in una sola vista
read-only lo stato del walkthrough demo locale: profili, review, decisioni,
consolidamento e fonti.

Criteri di ingresso:

- T26a chiuso;
- T26 pCloud in hold o non prioritario per la demo MVP locale;
- bridge read-only `profiles`, `review`, `consolidate` e `sources` disponibili;
- vincolo confermato: nessuna generazione di report, run, sessioni, decisioni,
  OCR, pipeline o modifiche al data root.

Criteri di uscita:

- `memoria mvp status` disponibile in sola lettura;
- output sintetico con stato profili, run/sessione review, decisioni review,
  consolidamento, registry fonti e intake offline;
- output con walkthrough dei comandi read-only gia' disponibili per la demo;
- nessuna scrittura su sessioni, decisioni, profili, store, report o artefatti
  canonici;
- test mirati CLI passano;
- nessun dato reale copiato nei repository;
- nessun file del data root esterno modificato;
- nessun OCR, extraction, JSON-LD writer o pipeline lanciato.

Stato: chiusa.

### T27 - PCloudWorkspaceStorage write diagnostico controllato

Dipendenze: T26.

Collegamento MVP: abilita solo una scrittura sintetica e auditabile prima di
qualsiasi run reale su cloud.

Criteri di ingresso:

- T26 chiuso;
- cartella diagnostica remota autorizzata;
- policy segreti e log confermata.

Criteri di uscita:

- `write_bytes` e `mkdir` supportati per file diagnostici sintetici;
- upload usa opzioni anti-sovrascrittura quando adatte;
- comando diagnostico scrive e rilegge un file di test non sensibile;
- test mock passano;
- test live opzionale resta opt-in;
- nessun documento reale caricato.

Stato: rinviato su indicazione utente del 2026-11-14 insieme a T28; non e' il
prossimo incremento selezionato. Se riaperto, definire nel task envelope target
diagnostico remoto e gestione token/log; le prove mock offline non richiedono
accesso reale.

### T28 - Cache locale e manifest provider

Dipendenze: T27.

Collegamento MVP: riduce costo e fragilita' operativa dei backend cloud prima di
run o elaborazioni documentali.

Criteri di ingresso:

- T27 chiuso;
- contratto metadata remoto definito per pCloud.

Criteri di uscita:

- cache locale `.memoria-cache/` fuori dai repository Git o ignorata;
- manifest cache contiene provider, path logico, id remoto, size, hash o
  timestamp/revision disponibili;
- download ripetuti evitati quando il remoto non cambia;
- modalita' read-only supportata;
- test offline e mock passano.

Stato: futuro candidato.

## Corsia prioritaria F - Funding demo golden path

Questa corsia prevale sugli incrementi cloud T26-T28 e sui micro-refactor Q2
finche' T33 non e' chiuso. Cloud e qualita' possono avanzare solo se richiesti
esplicitamente o se rimuovono un blocco diretto della golden run.

Documento di riferimento:

```text
memoria-bootstrap/docs/funding-demo-golden-path.md
```

### T29 - Contratto Funding Demo Golden Path

Dipendenze: T26b.

Collegamento MVP: Incremento MVP 2 - Contratto golden path.

Criteri di ingresso:

- bridge read-only `memoria mvp status` disponibile;
- capacita' preview di review, consolidamento e fonti gia' osservabili;
- materiali e run esistenti disponibili nel data root esterno;
- gap confermati: run frammentate, merge multi-fonte poco evidente e feedback
  loop non ancora chiuso.

Criteri di uscita:

- caso principale e, se utile, caso di contrasto selezionati;
- 2-4 documenti candidati identificati senza copiarli nei repository;
- almeno due fonti/famiglie documentali differenti selezionate;
- criteri di riconciliazione multi-fonte definiti;
- contratto minimo del descrittore golden run definito;
- artifact map e walkthrough di 7-10 minuti definiti;
- feedback trigger candidato identificato;
- gap tecnici puntuali per T30-T32 elencati;
- nessuna pipeline, OCR, rete o modifica ai dati reali eseguita.

Stato: chiusa.

Evidenza: `memoria-bootstrap/docs/funding-demo-t29-contract.md`.

### T30 - Golden run multi-fonte canonica

Dipendenze: T29.

Collegamento MVP: Incremento MVP 3 - Golden run multi-fonte.

Criteri di ingresso:

- contratto T29 approvato;
- profilo e documenti demo selezionati;
- comandi e pipeline esistenti necessari identificati;
- strategia di backup e isolamento della run definita.

Criteri di uscita:

- una sola run canonica contiene o collega in modo auditabile tutti gli
  artefatti della demo;
- descrittore golden run presente nel data root esterno;
- almeno due fonti differenti contribuiscono alla stessa scheda/profilo;
- tabella di riconciliazione mostra claim, fonte, compatibilita' o conflitto;
- review queue ridotta al perimetro demo;
- almeno una decisione sostanziale, un verified fact preview e una profile patch
  preview sono collegati alla stessa catena di provenance;
- report e CLI identificano senza ambiguita' il `run_id` canonico;
- eventuali sidecar di riallineamento manuale/preview, incluso
  `--output-aligned-ledger`, sono marcati come ponte temporaneo T30 e non come
  flusso ordinario di arricchimento schede;
- nessuna patch applicata ai profili canonici;
- test mirati e prova read-only della run passano.

Stato: chiusa.

Evidenza: descrittore attivo
`P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.json`, ledger preview
T30 `mvp_consolidated_review_ledger.t30-preview.json` e tabella
`mvp_demo_reconciliation_table.md` sulla run
`prova-preview-profili-5-reviewed-01-pipeline`. Verifica read-only del
2026-07-14: `memoria mvp demo` conferma `ready_for_internal_demo`; il dry-run
`memoria mvp demo-build --ledger <sidecar T30>` conferma 3 famiglie coperte,
4/4 documenti coperti, 22 righe di riconciliazione, 10 decisioni sostanziali,
8 verified facts preview e 2 ProfilePatch preview. Il sidecar T30 resta ponte
temporaneo preview-only: T32 deve rigenerare lo stesso risultato dal flusso
standard.

### T31 - Feedback loop storico chiuso

Dipendenze: T30.

Collegamento MVP: Incremento MVP 4 - Feedback loop dimostrato.

Criteri di ingresso:

- golden run T30 disponibile;
- almeno una lacuna, incertezza o contraddizione selezionabile;
- workflow feedback e planner fonte-specifico esistenti identificati;
- perimetro della ricerca controllata definito.

Criteri di uscita:

- una decisione dello storico richiede ulteriori fonti o verifica;
- una `ResearchFeedbackAction` o equivalente e' approvata per la demo;
- query e strategia fonte-specifica sono registrate;
- ricerca controllata eseguita oppure sessione manuale tracciata;
- esito registrato come nuovo documento/claim candidato oppure `no_results`,
  `needs_manual_review` o `blocked_or_dynamic` motivato;
- profilo o piano di ricerca preview conserva il collegamento all'esito;
- nessun nuovo claim promosso senza review;
- walkthrough aggiornato per mostrare il ciclo completo.

Stato: chiusa.

Evidenza parziale del 2026-07-15: aggiunto e testato in `memoria-engine` il
builder preview-only `feedback_loop_outcome` per registrare l'esito auditabile
del loop T31 e la `search_memory_update_preview` senza scrivere profili,
promuovere claim o creare verified facts. Questa evidenza ha preparato la
chiusura operativa: mancavano ancora approvazione demo ed esito persistito nel
data root autorizzato della golden run.

Evidenza di chiusura del 2026-07-15: il descrittore attivo
`P:\Comune\Me.Mo.Ri.a\database\memoria_mvp_demo.active.json` punta agli
artefatti T31; `feedback_loop_outcome.t31-demo.json` registra
`closed_with_auditable_outcome` con outcome `needs_manual_review`, azione
`research-feedback-action:7bdbb2060d955baa`, piano
`feedback-search-plan:a19b13e6e3cd8b0d`, profilo Andreoli e
`search_memory_update_preview`. Le safety flag restano preview-only:
nessun claim promosso, nessuna patch applicata e nessun profilo canonico
modificato.

### T32 - Hardening e prova generale demo

Dipendenze: T31.

Collegamento MVP: Incremento MVP 5 - Hardening della demo.

Criteri di ingresso:

- golden run e feedback loop disponibili;
- lista di incoerenze CLI, test, naming e guide prodotta da T29-T31;
- walkthrough completo eseguibile almeno manualmente.

Criteri di uscita:

- `memoria mvp status` identifica correttamente la golden run e i conteggi;
- il risultato ottenuto in T30 tramite sidecar `--output-aligned-ledger` e'
  rigenerato dal flusso standard di arricchimento
  `documenti/CSV/DOCX -> person linking -> candidate_evidence_claims ->
  evidence store -> consolidated ledger`; T32 non puo' avanzare se la demo
  dipende ancora dal sidecar come fonte primaria dei claim T30;
- `--output-aligned-ledger` e gli artefatti derivati restano documentati come
  variazione temporanea preview-only, non come percorso canonico di produzione
  della golden run;
- test path/cross-platform che incidono sulla demo corretti o motivati;
- CLI Python, wrapper PowerShell e guide usano la stessa run selection;
- playbook e roadmap non contengono riferimenti operativi obsoleti;
- naming e sezioni non suggeriscono pubblicabilita' di output non approvati;
- verifica che il pacchetto repository distribuibile non contenga dati reali;
- prova generale di 7-10 minuti completata con checklist;
- nessuna dipendenza da rete live non controllata per il percorso principale.

Stato: chiusa.

Evidenza: `memoria mvp demo` conferma `ready_for_internal_demo` sulla run
`prova-preview-profili-5-reviewed-01-pipeline`, con ledger standard
`mvp_consolidated_review_ledger.json`, 3 famiglie fonte coperte, 4/4 documenti
coperti e safety flag preview-only. Il walkthrough asciutto, il trattamento
sidecar e l'esclusione dei residui operativi legacy dagli archivi distribuibili
sono documentati in:
`memoria-bootstrap/docs/funding-demo-t32-walkthrough-dry-run.md`,
`memoria-bootstrap/docs/funding-demo-t32-sidecar-treatment.md` e
`memoria-bootstrap/docs/funding-demo-t32-distribution-risk.md`.

### T33 - Pacchetto finanziatori

Dipendenze: T32.

Collegamento MVP: Incremento MVP 6 - Pacchetto finanziatori.

Criteri di ingresso:

- golden run pronta per demo interna;
- walkthrough provato;
- limiti e stato preview documentati;
- artefatti principali stabilizzati.

Criteri di uscita:

- una sola golden run canonica con tre casi selezionati, promossa soltanto dopo
  review e validazione della candidata;
- dossier finanziatori breve collegato alla golden run;
- script del walkthrough e comandi di fallback disponibili;
- diagramma del percorso fonti-documenti-evidenze-review-feedback;
- scheda del caso demo con provenance leggibile;
- roadmap dell'uso dei fondi e risultati attesi;
- distinzione esplicita fra capacita' attuali, sviluppo finanziato e visione;
- checklist di readiness approvata per presentazione esterna;
- nessuna affermazione storica non supportata o output preview presentato come
  pubblicabile.

Vincolo di transizione T33: la run precedente resta l'unica attiva mentre si
prepara la candidata. Non e' ammessa una run comparativa usata in parallelo
dalla presentazione; descriptor, dossier, walkthrough e feedback loop devono
convergere sulla candidata prima della promozione.

Stato: **chiuso il 2026-08-29**. La golden run, il pacchetto revisionabile,
la revisione umana del racconto e il layout interno non pubblicabile risultano
completati; non e' autorizzata la pubblicazione o la modifica canonica.

### T34 - Migrazione controllata dei profili legacy

Dipendenze: T33, T17 e T18.

Collegamento MVP: sviluppo della base profili operativi senza perpetuare il
seed storico `caduti_purocielo.csv`.

Priorità: completata il 2026-09-02. T26-T28 cloud restano in hold; Q2 può
proseguire con micro-refactor behavior-preserving.

Criteri di ingresso:

- la lavorazione operativa è organizzata in lotti massimi di 20 profili; ogni
  profilo mantiene candidati, decisioni, backup e audit distinti;

- i 57 profili indicizzati sono censiti e risultano ancora marcati con
  `seed.source = ricerche\\caduti_purocielo.csv`;
- esiste un inventario dei documenti e delle fonti strutturate disponibili per
  ciascun profilo;
- il contratto editoriale `metadata.profile_status`,
  `metadata.review_status` e `metadata.publication_status` resta applicabile;
- il perimetro di scrittura, backup e rollback è definito prima di ogni run.

Fasi obbligatorie:

1. audit read-only dei profili legacy e della copertura documentale;
2. intake locale dei documenti, con hash, sidecar e provenance;
3. generazione di `CandidateProfileUpdate` e `CandidateNewProfile` preview-only;
4. revisione umana dei candidati e delle evidenze, senza promozione automatica;
5. produzione della mappa auditabile profilo legacy → profilo ricostruito;
6. dry-run della migrazione con backup verificato e piano di rollback;
7. applicazione canonica solo per il lotto esplicitamente approvato, con audit
   e verifica post-migrazione.

Criteri di uscita:

- ogni profilo migrato ha provenance verso documenti e fonti strutturate;
- ogni sostituzione è collegata a decisioni di revisione e a un audit;
- backup, manifest, mappa vecchio→nuovo e rollback sono verificati;
- i profili senza copertura sufficiente restano invariati e sono elencati come
  residui legacy;
- nessun claim non revisionato diventa `verified_fact`;
- nessuna migrazione in-place o cancellazione del seed storico senza approvazione
  esplicita e tracciata.

Stato: chiusa il 2026-09-02. La migrazione controllata dei profili legacy è
completata; le evidenze operative restano nel data root esterno.

Correzione verificata il 2026-11-08: la chiusura T34/T34b non aveva rimosso
`seed.source = ricerche\\caduti_purocielo.csv` dai 57 profili legacy. Dopo
approvazione utente, il comando installato
`memoria profiles seed-migration` ha aggiornato tutti e 57 i profili:
associazione e payload CSV sono rimossi dai profili attivi, con 57 backup
byte-exact e audit hash-bound nel data root esterno. I valori storici e i loro
stati di review non sono stati ricostruiti, modificati o promossi. I residui
tecnici di associazione al seed CSV sono zero; la revisione e la ricostruzione
storica restano distinte.

Chiusura operativa 2026-09-02: T34 non lascia un preflight pendente nella fase
di intake/revisione preview. La riconciliazione finale dei residui e
l'eventuale applicazione canonica autorizzata sono ora tracciate separatamente
in T34b.

Aggiornamento operativo 2026-08-31: la revisione T34 e' chiusa in preview-only;
profili canonici invariati. L'applicazione resta un incremento separato.

Aggiornamento operativo 2026-08-30: il lotto T34-2 di 20 profili e' stato
interrogato tramite la CLI del connettore `storia_memoria_bo`. La ricerca ha
prodotto 16 esiti `ok` e 4 `no_results`, ma nessun documento dettagliato
acquisito (`SourceDocument=0`). I 16 esiti restano quindi candidati di ricerca
ambigui e non possono alimentare `CandidateProfileUpdate` senza disambiguazione
e documento identificabile. Nessun profilo canonico e' stato modificato. Il
prossimo gate e' la revisione dei report e l'associazione documentale; i quattro
`no_results` restano residui legacy.

### T34b - Chiusura operativa della migrazione profili legacy

Dipendenze: T34, T17 e T18.

Priorità operativa corrente: T34b precede il post-MVP, Q2 e qualsiasi riapertura
della traiettoria cloud. T34 resta chiusa per intake, generazione candidati e
revisione preview; T34b chiude invece il residuo operativo senza confondere
preview e modifica canonica.

Obiettivo: riconciliare lo stato effettivo dei candidati T34, completare la
revisione umana dei casi ancora pending, preparare il dry-run auditabile e
applicare esclusivamente le operazioni esplicitamente approvate.

Perimetro obbligatorio:

1. riconciliare conteggi, provenance e stato dei `CandidateProfileUpdate` e
   `CandidateNewProfile` tra worklist e run esterne;
2. chiudere, rifiutare o lasciare esplicitamente pending ogni candidato con
   nota motivata e residuo legacy identificato;
3. verificare backup, manifest, mappa legacy → profilo ricostruito, dry-run e
   piano di rollback;
4. applicare solo il lotto autorizzato esplicitamente, con audit post-run;
5. verificare che nessun claim non revisionato diventi `verified_fact` e che i
   profili senza copertura sufficiente restino invariati.

Criteri di uscita:

- i conteggi della coda T34 sono coerenti e riconciliati con gli artefatti
  esterni;
- ogni decisione sostanziale ha provenance, revisore e stato esplicito;
- il dry-run, il backup, il rollback e l'audit post-run sono verificati;
- eventuali `ProfilePatch` applicate corrispondono soltanto ad autorizzazioni
  esplicite e sono tracciate;
- i residui legacy e i casi pending sono elencati senza promozione automatica;
- T34b è chiusa prima di selezionare il primo incremento post-MVP.

Stato: priorità selezionata il 2026-09-10. I gate read-only di riconciliazione
e inventario sono stati eseguiti il 2026-09-10: la coda contiene 51 elementi,
44 hanno una decisione univoca dopo l'esclusione del set `block5d` invalidato,
e i 7 residui hanno ora 4 `accepted` e 3 `rejected`. La revisione umana dei
`CandidateNewProfile` e' completa e T34b e' chiusa operativamente: dry-run,
backup, applicazione autorizzata, rollback condizionato e audit post-run sono
verificati. Nessun claim o `verified_fact` e' stato promosso.

Aggiornamento Gate 6 del 2026-09-11: il contratto
`CandidateNewProfileMaterializationPlan` e' implementato in preview-only con
provenance, hash, manifest, rollback metadata e audit. L'integrazione con gli
artefatti reali e il dry-run operativo restano un incremento separato.

Aggiornamento Gate 8 del 2026-09-11: il piano aggregato e il report dry-run
T34b sono stati scritti nella run esterna in preview-only. Quattro piani sono
verificati con zero scritture canoniche; l'applicazione resta subordinata a
backup, rollback, audit post-run e autorizzazione esplicita.

Aggiornamento Gate 9 del 2026-09-11: applicazione canonica T34b completata con
3 profili nuovi, 1 collegamento esistente, indice 57 -> 60, backup e audit
verificati. T34b e' chiusa; il prossimo incremento torna alla roadmap del
prodotto completo.

## Post-MVP - Intake immagini, OCR strutturato e collegamento ai profili

Obiettivo: consentire di portare un insieme di immagini dalla cartella di
ingresso a trascrizioni revisionabili e candidati collegabili ai profili usando
la CLI Python `memoria`, senza richiedere editing diretto di JSON o wrapper
PowerShell come interfaccia operativa. È una sequenza candidata da selezionare
in micro-incrementi: non implica che tutte le capacità siano già disponibili.

### Requisiti del flusso CLI

1. Discovery e intake: individuare i file supportati in un percorso esplicito,
   mostrare un preflight/preview prima dell'elaborazione e registrare identità
   stabile del documento, hash, percorso relativo e stato. L'originale resta
   immutato; ripetere l'operazione non deve duplicare documenti né sovrascrivere
   silenziosamente risultati precedenti.
2. OCR e risultati: invocare il processamento per lotto dalla CLI e produrre
   artefatti ispezionabili per documento e run. Conservare testo, pagina,
   lingua/configurazione e motore, confidence disponibile, errori e riferimenti
   alle regioni; riportare esplicitamente pagine o porzioni non lette e incerte.
3. Trascrizione Markdown per pagina: produrre un file Markdown per ogni immagine
   o pagina, non soltanto OCR o testo estratto, ricostruendo in forma
   semplificata e verificabile la gerarchia e il layout: pagina, blocchi, titoli,
   paragrafi, colonne e ordine di lettura, liste, didascalie e tabelle quando
   rilevabili. Ogni elemento deve poter rinviare alla regione dell'immagine
   originale (coordinate o identificatore stabile). Distinguere chiaramente
   testo trascritto da struttura inferita; marcare ordine/strutture incerte e
   passaggi da revisionare. Non inventare testo illeggibile: usare un marcatore
   esplicito di illeggibilità/incertezza senza completamenti congetturali.
   Coordinate e confidence, se disponibili, devono restare riconducibili
   all'immagine originale.
4. Tabelle e layout misti: rilevare aree tabellari e, quando supportato,
   ricostruire righe/celle mantenendo ordine, pagina, coordinate e stato di
   verifica. Celle ambigue o mancanti vanno segnalate, non completate per
   supposizione. Criteri di qualità e soglie saranno definiti con fixture
   rappresentative prima di scegliere o fissare un'implementazione.
5. Valutazione comparativa di pipeline e modelli: confrontare approcci OCR e
   rilevamento layout (inclusi pipeline modulari/deterministiche) con LLM locali,
   anche multimodali, come opzioni e non come decisione di stack. Valutare
   fedeltà della gerarchia e del layout/ordine di lettura, copertura delle
   regioni, ricostruzione di tabelle, qualità della trascrizione, costo e
   risorse necessarie, nonché il carico e la necessità di revisione umana.
   Nessun modello o stack viene scelto in questa fase. Un'eventuale opzione
   locale deve funzionare offline, rispettare la privacy, e conservare identità
   e versione del modello, configurazione, provenance degli input/output e
   informazioni sufficienti a riprodurre l'elaborazione.
6. Diagrammi e cartine: trattarli come una classe separata. La ricostruzione
   della pagina descrive blocchi, posizioni e testo visibile, ma non equivale
   all'interpretazione di mappe né alla semantica dei simboli. Il testo OCR di
   etichette e legenda è un indizio, non una lettura semantica della mappa.
   Diagrammi semplici possono conservare testo, didascalie e regioni; relazioni
   grafiche non sono fatti finché non sono verificate. Georeferenziazione,
   controllo punti e interpretazione geografica sono capacità distinte, non
   implicate dall'OCR.
7. Collegamento ai profili: inviare documenti processati alla pipeline offline
   esistente o alla sua evoluzione CLI per generare candidati di associazione e
   claim. Ogni candidato deve rinviare a documento sorgente, hash, pagina e
   regione quando disponibili. CLI di ispezione/review separa proposta, evidenza
   e decisione umana; eventuali patch restano preview-only fino ad audit e
   autorizzazione esplicita. Nessuna modifica canonica automatica.
8. Glossario versionato e revisione traduzioni: la CLI deve poter selezionare
   una risorsa JSON-LD del glossario e la sua versione, ricalcolare le
   traduzioni candidate quando il glossario cambia, mostrare il diff rispetto
   alla versione precedente e conservare nel risultato la versione del
   glossario, gli identificativi delle voci, le fonti e lo stato di revisione.
   La rigenerazione deve essere preview-only, riproducibile e idempotente; non
   deve sovrascrivere silenziosamente traduzioni già revisionate né promuovere
   automaticamente uno scioglimento ambiguo.

### Criteri di accettazione trasversali

- il workflow completo si avvia e si ispeziona con CLI Python installabile;
- test offline con fixture che includano almeno scansione multi-colonna,
  header/footer, tabella, layout misto e testo degradato; verificare per ciascuna
  la copertura delle regioni, la gerarchia/ordine ricostruiti e la corrispondente
  fixture Markdown attesa, inclusi marcatori per inferenze e testo illeggibile;
- confrontare su tali fixture le alternative OCR/layout e le eventuali opzioni
  LLM locali per fedeltà del layout, copertura delle regioni, tabelle,
  qualità/costo/risorse e necessità di revisione umana, senza richiedere un
  benchmark o una selezione di modello in questa fase;
- risultati ripetibili e idempotenti, con errori per file isolati e riepilogo
  per lotto;
- trascrizione, regioni e candidati sono riconducibili all'originale e le
  incertezze non scompaiono nel passaggio Markdown;
- nessuna acquisizione massiva non richiesta, promozione automatica di fatti o
  scrittura di profili canonici.
- una nuova versione del glossario può essere applicata a una pagina già
  processata tramite CLI, producendo un nuovo artefatto di preview e un diff
  provenance-aware senza modificare l'artefatto precedente;
- ogni traduzione candidata riporta l'identificativo/versione della risorsa
  glossario e ogni revisione può essere ripetuta senza duplicare occorrenze.

La ricostruzione Markdown riguarda la struttura visibile della pagina e il suo
ordine di lettura, non l'interpretazione semantica di mappe o simboli. Un testo
degradato o non leggibile resta esplicitamente tale e richiede revisione umana;
non viene ricostruito per supposizione.

### Stato e limiti osservati

Il runner OCR locale attuale usa Tesseract per estrarre testo e diagnostica di
qualità/layout; il testo viene normalizzato e non costituisce una ricostruzione
semantica di tabelle o cartine. Produce artefatti strutturati per il
processamento e report Markdown operativi, ma questi report non sono una
trascrizione Markdown strutturata pagina/regioni. Il catalogo cartografico può
segnalare mappe candidate, ma non interpreta la mappa né la georeferenzia.
Questi limiti sono il punto di partenza per selezionare i successivi
micro-incrementi, non una promessa di accuratezza OCR universale.

Stato: requisiti consolidati il 2026-09-17. Primo passo completato: la CLI
`memoria documents register` offre discovery ricorsiva in preview read-only e
crea sidecar solo con `--apply`, saltando quelli esistenti. Il comando registra
documenti per il successivo processamento ma non avvia OCR; gli altri requisiti
restano da implementare per micro-incrementi.

Passo successivo completato: `memoria documents process` mostra in preview
read-only i candidati OCR e delega al runner batch locale soltanto con
`--apply`. Trascrizione Markdown strutturata, layout e valutazione comparativa
restano da implementare e verificare con fixture dedicate.

Incremento `ocr-line-layout-evidence-v1` in quality gate: il payload OCR
Tesseract conserva righe TSV con identificatori stabili di documento, pagina e
regione, testo, bounding box, confidence media e stato `unreviewed`. L'ordine
derivato dal sorting geometrico top/left è una proposta inferita e riporta la
sua base, senza rappresentare struttura semantica. Le righe restano distinte dai
candidati di nota o riferimento, che rinviano a documento, riga e regione di
origine. In assenza di TSV il formato resta compatibile con una lista di righe
vuota. Nessuna ricostruzione Markdown o inferenza di layout semantico è stata
introdotta.

Incremento `ocr-page-markdown-export-v1` completato: la CLI esporta in preview
read-only, o con `--apply` esplicito, un Markdown per pagina dalle righe OCR
gia' tracciate. Il file conserva provenance, coordinate, confidence, review e
ordine inferito; il testo OCR non fidato e' recintato come letterale. Non sono
state introdotte inferenze di titoli, colonne, tabelle, claim o profili.

Incremento `ocr-quality-gated-retry-v1` completato: prima della registrazione il
runner valuta congiuntamente testo e TSV. Se il risultato e' insufficiente prova
un PSM alternativo e, soltanto allora, una derivata temporanea preprocessata con
il PSM migliore; i tentativi sono al massimo tre e la sintesi resta nel payload
scelto. Nessun JSON OCR viene creato o sovrascritto se nessun candidato supera
il gate; l'export Markdown salta documenti rifiutati e righe senza caratteri
alfanumerici. Le soglie del pilot sono provvisorie: almeno 2 token alfanumerici,
una riga TSV alfanumerica, confidence media >= 35 e non oltre il 75% di token a
confidence bassa. Servono fixture di scansioni reali rappresentative per
calibrarle prima di trattarle come criteri archivistici stabili.
Il gate riguarda esclusivamente il JSON `ProcessedDocumentText`: i file
`*.metadata.json` separati conservano metadati indipendenti e non sono trattati
come output OCR vuoti.

### Valutazione dedicata Qwen locale per OCR

Attivita' candidata, non selezione di stack: valutare Qwen3-VL 8B in esecuzione
locale e le varianti `instruct`/`thinking` effettivamente disponibili. Il pilot
del 2026-09-17 con `qwen3-vl:8b` ha lasciato vuota la risposta finale dopo aver
esaurito il budget nei token di thinking. L'immagine intera ad alta risoluzione
ha saturato il context da 4096 token; anche il crop ridotto con context piu'
ampio ha consumato il budget in thinking senza una trascrizione finale completa.
Questi esiti motivano una valutazione mirata, ma non determinano il modello o
lo stack da adottare.

La valutazione dovra' usare fixture offline con trascrizione di riferimento,
includendo testo degradato e pagine con tabella/layout misto. Le quattro lingue
minime supportate e verificate sono italiano (`ita`), tedesco (`deu`), inglese
(`eng`) e russo (`rus`); il russo richiede copertura esplicita dell'alfabeto
cirillico. Confrontare Tesseract aggiornato e i suoi language pack, PP-OCRv5,
e modelli vision locali disponibili (fra cui Qwen3-VL e GLM-OCR quando
installabili) sugli stessi input e ground truth. Provare prompt di
trascrizione letterale nella lingua sorgente (senza traduzioni o completamenti),
limiti `context`/`num_predict`, modalita' thinking, dimensionamento delle
immagini, crop e tiling. Misurare accuratezza e copertura del testo,
completezza, non-invenzione, fedelta' della struttura e del layout, oltre a
latenza e risorse CPU/GPU. Conservare provenance riproducibile: tag e digest
del modello, versione/runtime e configurazione, hash del prompt e trasformazioni/
crop applicati. I risultati vanno disaggregati per lingua e difficolta'; un
buon punteggio aggregato non deve nascondere il fallimento su una lingua. La
scelta resta aperta fino al confronto riproducibile e alla revisione dei
risultati.

Prova appaiata Qwen/Tesseract completata il 2026-09-18 sui file in
`P:\Comune\Me.Mo.Ri.a\documenti_da_processare\foto\T314 R1275\test`, in sola
lettura e senza registrare `ProcessedDocumentText`. Qwen3-VL 8B e 4B hanno
restituito output vuoto sulle fixture sintetiche e sui due TIFF; Tesseract con
lingue `ita` e `deu` ha prodotto testo sui TIFF, ancora rumoroso. Non essendoci
ground truth umana validata, non sono state calcolate né dichiarate accuratezza.
Il confronto 4B/8B ha usato gli stessi originali, ma gli hash dei PNG inviati
sono diversi e l'identità pixel-level non è stata verificata; non si assume
quindi che i due modelli abbiano ricevuto input pixel-identici. Nessun risultato
costituisce un claim storico o seleziona uno stack OCR.

Calibrazione multimodale locale del 2026-09-19, solo su fixture sintetiche con
ground truth: Ollama 0.33.2 espone `llava-llama3:latest` (digest
`44c161b1f46523301da9c0cc505afa4a4a0cc62f580581d98a430bb21acd46de`). Il tag
`qwen3-vl` non e' installato; `llama3.2-vision:latest` e' presente ma Ollama
rifiuta l'esecuzione per incompatibilita' e propone di riscaricarlo, operazione
non effettuata. Il benchmark conserva prompt esatto/hash, temperatura,
`num_ctx`, `num_predict`, `think`, digest del modello e hash SHA-256 di ogni
risposta, senza salvare le trascrizioni.

Sul manifest `synthetic-ocr-foundation-v1` (SHA-256
`8a48595d3a1e9d2abc09e2dc2e4cf0b314cd67f26ddad0e015e46f6191f05c28`), con
`num_predict=256` e `think=false`, il baseline LLaVA con prompt italiano hash
`04f17ecf2f4bad0f35e24eb34cd74593967434c4e86a7114c33ded07fad85dab`,
`temperature=0` e `num_ctx=4096` ha ottenuto accuratezza testuale aggregata
0.686 e tasso di aggiunte 0.273. Ripetendo la configurazione, gli hash delle
risposte sono rimasti identici per tutte le tre immagini: clean
`303f21ef6cb5cb4dc7999bffa5492e17721affee8450f7538bfe00c5e82b24a3`,
degraded `616658743aa337537e4e64aa81b07e168fca1f1e9c87eb1e219ec894e785e74b`,
mixed `602efe9e1584ecf044965e850e1ded8d26ec8c4b996ec8c51b733e361df438a8`.
Portare solo `num_ctx` a 8192 non ha cambiato hash o metriche. Un prompt
italiano che richiede `[illeggibile]` (hash
`8e08180699e69b9e2f0604a3c7526c3c574e3cfc36de3ff1693c7214ed7a38fd`) con
temperatura 0 ha portato l'accuratezza aggregata a 0.714 e le aggiunte a 0.242,
ma il fixture misto resta a 0.50. Il prompt inglese ha peggiorato il risultato
(0.622 di accuratezza; 0.378 di aggiunte). Temperatura 0.2 non ha migliorato
l'aggregato e ripetendo gli stessi parametri ha prodotto hash diversi: la
temperatura zero e' necessaria per la ripetibilita' osservata, non sufficiente
per accuratezza.

Valutazione LLaVA con prompt selezionato per lingua, completata il
2026-09-19 sulle sei fixture sintetiche: Ollama 0.33.2, modello
`llava-llama3:latest` (digest
`44c161b1f46523301da9c0cc505afa4a4a0cc62f580581d98a430bb21acd46de`), engine
`ollama-vision` su localhost, timeout 120 s, `num_ctx=4096`,
`num_predict=256`, `think=false`, `temperature=0`. Su 66 token di riferimento
ha prodotto 193 token con 38 match: accuratezza 0.196891, copertura 0.575758,
invenzione 0.803109. Metriche per lingua accuracy/coverage/invention:
`ita` 0.657143/0.657143/0.281250 (3 fixture), `deu` 0.363636/0.400000/0.636364,
`eng` 1/1/0 e `rus` 0/0/1 (una fixture ciascuna per le ultime tre lingue).
SHA-256 prompt/risposta e latenza ms per fixture: clean-text
`1f1134efd78479978bbeba3f98a44e04c858d4266c0e14fd841ef4aa9cf16181` /
`1d3ecf83612720e6ef0308c97158bab23a3d4c9983e3098d85e2661f66bf711c` /
23859.808; degraded-text stesso prompt /
`88e05129b8d7c74f0d31f7cf6d04911159d45c32eb400ce6f1ed9246869b5dab` /
12609.975; mixed-table-layout stesso prompt /
`602efe9e1584ecf044965e850e1ded8d26ec8c4b996ec8c51b733e361df438a8` /
11742.573; german-text
`edf845ecb8bde0fb2d047fed411bd95e8853660e118b49a55927adb238f24f83` /
`84e697e4f17ee1c50bbecd736b653ab90382c3387d3edcf22cbd55eece69015b` /
12495.317; english-text
`3aa64c709d67eeef5348b745cb0322312e571a72c7cdba1e0f6189663750524d` /
`bda71f65e5161ca833b61769cb5b64a1f1a86b0d52a2bd1da65a8c698468154e` /
10771.983; russian-text
`f4b0b472bd127b6dca36e552f6fe5461b713c04cb1a1fa1bd4159412165ee27b` /
`ce03d538e7014940483b7ea830f6e08fb047c64ce5041f259150fb91e35eede4` /
55281.920. Code review PASS; nessun test aggiunto o eseguito. Paddle/PaddleOCR
non sono installati; LLaMA 3.2 Vision è installato ma incompatibile con
l'attuale Ollama e non è stato eseguito; Qwen3-VL non è disponibile. Il risultato
non selezionava ancora alcun engine; al 2026-09-19 il prossimo candidato era l'integrazione PP-OCRv5
e dei modelli vision disponibili. Solo fixture sintetiche, nessun claim.

Sul medesimo manifest Tesseract 5.5.0.20241111, lingua `ita`, OEM 1 e PSM 6 ha
ottenuto accuratezza aggregata 0.686: clean 1.00, degraded 0.75 e mixed 0.357.
Il piccolo corpus non dimostra accuratezza su scansioni storiche e non supporta
la selezione di un modello. Tesseract e il suo quality gate costituiscono il
baseline/riferimento corrente del benchmark, in attesa di un confronto
riproducibile e della revisione umana. Questa era la conclusione della fase
esplorativa al 2026-09-19; la decisione del 2026-09-20 riportata piu' sotto
seleziona PP-OCRv5 come recognizer primario del prossimo pilot. Il modello vision
resta una lettura indipendente e nessun engine corregge automaticamente la
trascrizione di un altro.

Sequenza di valutazione: (1) estendere le fixture sintetiche controllate a
italiano, tedesco, inglese e russo e misurare le lingue separatamente -
completato; (2) aggiornare Tesseract e confrontare configurazioni e language
pack - completato con Tesseract 5.5.3.20260724, OEM 1/PSM 6, sulle sei fixture
sintetiche: accuratezza `ita` 0.714286 (3 fixture; baseline 5.5.0 0.685714),
`deu`/`eng`/`rus` 1.0 (una fixture pulita ciascuno), totale 0.848485 su 66
token di riferimento; (3) adapter PP-OCRv5 opt-in/lazy e benchmark runtime
completati sulle stesse sei fixture sintetiche: PaddleOCR 3.7.0, PaddlePaddle
CPU 3.3.0, modelli PP-OCRv5 mobile e `enable_mkldnn=false`. Risultato aggregato
su 66 token di riferimento: 67 output, 65 match, 1 omissione e 2 aggiunte;
accuratezza 0.970149, copertura 0.984848, completezza 1.0 e invenzione
0.029851. Per lingua accuracy/coverage/invention: `ita` 0.944444/0.971429/
0.055556 (35 riferimenti, 36 output, 34 match), `deu` 1/1/0 (10/10/10),
`eng` 1/1/0 (11/11/11), `rus` 1/1/0 (10/10/10). Cinque fixture perfette;
la fixture italiana degradata: accuratezza 0.833333, copertura 0.909091,
invenzione 0.166667. Latenza 1.469-3.959 s per fixture. La ripetizione con
filtraggio dei file `.cache` ha confermato i sei hash di risposta. SHA-256 del
manifest `08a51b197d34400fdc40943ddfa7a681a4a12d4004bc2f348a38ce8346cbf436`;
pesi detector `afa1820cb16c1fd0dad589d0f8b389139061c1ef6d68019685fd07be997dda5b`,
Latin `53cdc8b481a7394bb108f96d0fb3432b0a8f392e22c7d18f06dbb2d42b8b25f9`,
English `3ec8a97ed6cefe8568d3e2ee90bb193299b566a7661aa4fd52d224b96b59f66b`,
East Slavic `f11057b05d8517868bca505271278973d706600d9dcc184cbcf5c4512091c32b`.
La provenance verifica localmente i file attesi e gli hash, non certifica una
firma ufficiale. Il corpus e' sintetico e text-only: non valuta struttura o
layout, non supporta claim su scansioni storiche e non seleziona/promuove uno
stack. (4) prossimo: validare un campione limitato di scansioni rappresentative
con trascrizione umana verificata, mantenendo distinti gli output dei motori.
Riferimenti: [OCR pipeline](https://www.paddleocr.ai/main/en/version3.x/pipeline_usage/OCR.html)
e [modelli PP-OCRv5 multilingue](https://www.paddleocr.ai/latest/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html).
Installer ufficiale Tesseract 5.5.3.20260724:
https://github.com/tesseract-ocr/tesseract/releases/download/5.5.3/tesseract-ocr-w64-setup-5.5.3.20260724.exe,
SHA-256 `BEE9E3434BD94FD65387D9BE28CD467A41F61B1275383B55B0F59A1331270AE4`
(coincide con il manifest ScoopInstaller/Main); certificato Authenticode
scaduto/non verificabile. Modelli `deu`/`rus` da
https://github.com/tesseract-ocr/tessdata_fast (raw `main`), SHA-256
`19D219BBB6672C869D20A9636C6816A81EB9A71796CB93EBE0CB1530E2CDB22D` e
`E16E5E036CCE1D9EC2B00063CF8B54472625B9E14D893A169E2B0DEDEB4DF225`;
staging temporaneo in Temp e `TESSDATA_PREFIX` per la prova. Risultati solo
sintetici: nessuna scansione reale, approvazione di claim o selezione di stack.
Nota storica 2026-09-19: la scelta dello stack era mantenuta aperta fino alla
revisione del confronto. La decisione 2026-09-20 piu' sotto chiude questa fase
esplorativa senza autorizzare correzioni o sovrascritture automatiche fra engine.

Per rendere confrontabili gli input immagine, registrare anche la pipeline
esatta di decode e trasformazione (formato, algoritmo e dimensioni del resize),
l'hash dei byte effettivamente inviati al modello e, quando si dichiara identità
pixel-level tra modelli, un hash canonico dei pixel decodificati o una verifica
equivalente. Un hash PNG diverso non dimostra da solo che i pixel siano diversi;
stessa sorgente e stesse dimensioni non dimostrano da sole che il payload sia
identico. Un output vuoto o a zero token va riportato come nessuna trascrizione,
non come copertura utile. L'accuratezza su immagini reali si valuta solo con
ground truth umana validata.

Confronto offline delle pipeline (candidati, non selezionati):

1. OCR con testo grezzo, token/regione, bounding box e confidence; aggiungere
   analisi layout e struttura tabellare, con un eventuale LLM solo per
   formattazione o proposte di correzione.
2. Conversione documentale diretta da immagine/pagina con un VLM.
3. Pipeline end-to-end di parsing documentale come PaddleOCR PP-StructureV3 o
   Docling. Sono alternative da valutare, non una selezione di stack.

Strategia incrementale preview-only da valutare:

1. OCR e layout creano un pacchetto di evidenze che conserva il testo grezzo,
   regioni/token, coordinate e confidence, hash/configurazione/trasformazioni,
   oltre a ipotesi esplicite di ordine di lettura e celle.
2. Un LLM locale riceve il pacchetto e produce una preview JSON/Markdown con
   riferimenti alle evidenze per ogni elemento. Il testo OCR originale rimane
   invariato; l'incertezza e' marcata e non si completa o corregge testo senza
   confronto visivo con la pagina.
3. La proposta e' revisionata contro la pagina e misurata con metriche testuali
   e strutturali separate. Una reference umana e' necessaria per dichiarare
   accuratezza, non per l'ispezione qualitativa.

Il primo pilot riusa i risultati gia' salvati per la pagina 00028 e un modello
locale gia' installato, senza download e senza servizi remoti. L'output resta
preview-only: non seleziona o promuove uno stack e non modifica la trascrizione
OCR grezza.

Esito del pilot locale su 00028 con `qwen2.5-coder:1.5b` via Ollama: due
risposte estese sono state troncate; una richiesta JSON compatta ha restituito
45/45 region ID una volta ciascuno, ma soltanto un heading e un paragraph con
gli altri 44 ID. Non ha ricostruito la tabella e non consente claim di
accuratezza. Gli output persistenti sono in
`%LOCALAPPDATA%\MeMoRiA\ocr-review\T314-1275-00028-hybrid-reconstruction`.
L'artefatto `markdown\test-images-661d6b0728033fa0\tesseract-page-1.md`
presente nella cartella `P:\Comune\Me.Mo.Ri.a\documenti_da_processare\foto\T314 R1275\test`
e' un Markdown Tesseract `deu`, `unreviewed`, timestamp 2026-09-17, e non il
run GPU. La variante `documenti\_da\_processare` non esiste; nel percorso
esaminato non sono stati identificati nuovi artefatti GPU. Non attribuire a quel
run risultati o output.

Conservare sempre l'output OCR grezzo separato. Ogni testo formattato o corretto
deve rinviare ai token/regione/bounding box di origine, confidence,
motore/modello e trasformazioni applicate; mantenere esplicita l'incertezza e
non completare testo senza evidenza. Valutare separatamente accuratezza e
coverage testuale, struttura delle celle e reading order, invenzioni,
formattazione e latenza/risorse; disaggregare i risultati per lingua e
difficolta' su fixture offline con reference umana.

La geometria OCR da sola non assegna semantica alle celle e non recupera lo
stile tipografico visivo. Markdown e Word sono derivati e non costituiscono una
trascrizione archivistica verificata. Questa conclusione resta valida; la scelta
implementativa viene invece fissata dalla decisione 2026-09-20 seguente.

Riferimenti upstream ufficiali, da usare per descrivere le interfacce e
impostare il confronto, non come evidenza di qualita' o supporto linguistico:
[PaddleOCR PP-StructureV3](https://paddlepaddle.github.io/PaddleOCR/main/en/version3.x/pipeline_usage/PP-StructureV3.html)
documenta la pipeline di parsing; [Docling usage](https://docling-project.github.io/docling/usage/)
documenta la conversione del documento con esportazione Markdown.

## Decisione OCR strutturato 2026-09-20

La fase esplorativa OCR/layout viene chiusa come confronto aperto e passa a una
direzione implementativa selezionata. Documento di riferimento:
`memoria-bootstrap/docs/ocr-structured-evidence-strategy.md`.

Direzione:

```text
immagine
  -> PP-OCRv5 structured regions
  -> OcrPageEvidence
  -> ricostruzione deterministica della struttura
  -> DocumentStructure
  -> Markdown derivato
  -> review
```

PP-OCRv5 e' il recognizer primario del prossimo pilot; Tesseract resta seconda
lettura/fallback e comparatore. La scelta e' relativa alla traiettoria corrente
e non implica accuratezza universale su qualunque scansione storica.
PP-StructureV3 e Docling restano strumenti di confronto, non dipendenze del
critical path. I VLM non ricevono il compito page-level di riscrivere la pagina:
possono essere introdotti soltanto dopo il baseline deterministico e su crop
ambigui, se una misura separata ne dimostra il beneficio.

Il testo piatto normalizzato non e' la sorgente canonica per layout o Markdown.
L'evidenza primaria conserva regioni, geometria, confidence, engine/modello e
trasformazioni; il Markdown e' una view derivata con riferimenti alle regioni.

### T35 - PP-OCRv5 structured evidence contract e adapter

Dipendenze: T34b chiusa; benchmark PP-OCRv5 e pilot OCR/layout del 2026-09-19.

Obiettivo: trasformare l'adapter PP-OCRv5 da benchmark text-only a produttore di
evidenza OCR strutturata engine-neutral.

Criteri di uscita:

- `rec_texts`, `rec_scores` e geometria disponibile (`rec_polys`/`rec_boxes`)
  sono conservati senza perdita nel nuovo contratto;
- ogni regione ha ID stabile, testo, confidence, geometria e provenance;
- gli ID regione derivano dall'ordine dei risultati e non sono ancore persistenti
  da soli; per riusare annotazioni vanno associati all'hash/versione
  dell'artefatto o del run;
- la trasformazione immagine e il riferimento alla pagina sorgente sono
  tracciabili;
- l'import PaddleOCR resta lazy/opt-in;
- Tesseract legacy resta compatibile;
- test offline/injected mirati passano o le failure preesistenti sono separate e
  documentate;
- nessuna inferenza di heading, paragraph, list, table o Markdown in T35.

Stato: **completata il 2026-09-20**. Il contratto strutturato conserva testo,
confidence, geometria neutra polygon/bbox, ID, hash/provenance di trasformazione,
engine e lingua; test offline/injected e review: PASS. Gli ID restano relativi
all'ordine dei risultati e non si dichiara accuratezza su scansioni storiche.

### T36 - High-resolution transform e tiling pilot

Dipendenze: T35.

Obiettivo: evitare che il downscale globale diventi una perdita obbligatoria di
informazione su scansioni degradate. Pilot controllato sui due TIFF guida.

Il pilot rende gli output verificabili insieme all'utente: mostrare
trasformazioni applicate, crop/tile generati, risultati OCR e collegamento alla
pagina sorgente con hash e parametri. Usare le pagine guida `00028` e `00026`;
non avviare un lotto esteso prima della revisione condivisa degli output.

Criteri di uscita:

- trasformazioni nominate e riproducibili con hash/parametri;
- almeno raw/grayscale, contrast enhancement e threshold come varianti separate;
- supporto pilot per crop/tile o bande sovrapposte a risoluzione vicina
  all'originale;
- merge delle regioni con coordinate ricondotte alla pagina sorgente;
- nessuna modifica agli originali e nessun preprocessing distruttivo imposto
  come unico percorso;
- confronto qualitativo documentato su `T314-1275-00026` e `00028`.

Chiusura tecnica 2026-09-20: pilot completato su due TIFF da 3632x6192. Gli hash
dei byte grezzi coincidono con gli originali. Per ciascuna pagina sono state
prodotte quattro varianti full-page (raw, grayscale, contrast, threshold) e sei
tile raw 2400x2400 con overlap 200: 8 output full-page e 12 tile, 20 output OCR
totali. Provenance e geometrie sono state verificate; review tecnica PASS senza
rilievi. Il runtime ha comunque segnalato `max_side_limit=4000` nonostante
`8192` configurato, mentre i tile nativi restano 2400. Il threshold danneggia
in particolare `00026`. Confidence non equivale ad accuratezza; nessuna
accuratezza e' dichiarata. La revisione visiva utente ha preferito
`contrast-x1.8` per entrambe le pagine; per `00028` tutte le varianti sono
risultate ragionevolmente leggibili. Gli overview `visual-review` mostrano solo
la zona alta a sinistra e appaiono ritagliati. Questo e' feedback sugli
artefatti visivi, non validazione OCR.

Stato: **completata il 2026-09-20**; la review visiva non approva trascrizioni
o claim.

### T37 - Deterministic structure reconstruction e Markdown

Dipendenze: T36.

Obiettivo: introdurre il contratto `DocumentStructure` e ricostruire Markdown
senza chiedere a un modello generativo di riscrivere l'intera pagina.

Primi profili documentali:

- `leader_list_report` per sezioni, label, dot leader e valori allineati; caso
  guida `00028`;
- `numbered_report` per titoli, sezioni numerate, paragrafi e continuation line;
  caso guida `00026`.

Criteri di uscita:

- blocchi `heading`, `paragraph`, `key_value`, `list`, `table` o `unknown` con
  `source_region_ids`;
- parser basato prima su geometria, distanze, indentazione e pattern espliciti;
- stato/confidence della struttura distinto dalla confidence OCR;
- renderer Markdown legge `DocumentStructure`, non la stringa OCR normalizzata;
- nessun testo aggiunto senza regione sorgente, salvo marcatori espliciti di
  illeggibilita'/incertezza;
- golden fixture strutturali per i due profili iniziali.

Stato: **completata il 2026-09-20**. Il modulo separato costruisce i due
profili geometry-first solo da fixture OCR sintetiche: i blocchi mantengono
`source_region_ids`, `status` e `structure_confidence` distinti dalla confidence
OCR; il renderer Markdown consuma soltanto `DocumentStructure`. Il materiale
vuoto o non riconosciuto resta esplicitamente incerto. I golden test non usano
immagini o trascrizioni storiche e non producono claim di accuratezza. Sei
test mirati sono passati e la review indipendente conclusiva e' PASS. Il
residuo e' che i profili sono verificati solo su input sintetici: non si
dichiara accuratezza OCR o strutturale su documenti reali. Prossimo candidato
T38, previa disponibilita' di reference umana verificata.

### T38 - Reference umana e metriche OCR/struttura

Dipendenze: T37.

Obiettivo: misurare separatamente fedelta' testuale e ricostruzione della
struttura su un campione piccolo ma verificato.

Reference minima:

- pagina `00028` completa;
- crop rappresentativi di `00026`, inclusi testo leggibile, degradato e
  abbreviazioni difficili.

Metriche minime:

- testo: CER/WER o misura equivalente, coverage e invenzioni;
- struttura: reading order, heading/paragraph, continuation e pairing
  label-valore;
- review: numero di regioni/blocchi che richiedono intervento umano;
- risorse: latenza e trasformazioni usate.

Criteri di uscita:

- nessuna accuratezza su scansioni reali viene dichiarata senza reference;
- il quality gate tecnico viene descritto come processabilita', distinto da
  accuratezza e review;
- threshold per l'eventuale resolver visuale T39 definiti da errori misurati.

Per preparare la scala, costruire poi un campione iniziale complessivo di
30-50 pagine, stratificate per lingua, leggibilita' e tipologia. Il numero e'
esplorativo e non garantisce rappresentativita' statistica. Separare pagine di
calibrazione e holdout prima di fissare soglie o scalare; includere l'intera `00028` e crop
rappresentativi della `00026` nel pilot guida, senza confonderli con un holdout
indipendente. Verificare inoltre casualmente una quota degli output non segnalati
dal triage.

Stato: **contratto ed evaluator offline completati il 2026-09-21**; la
valutazione delle pagine guida resta in attesa di una reference umana verificata.

Il sotto-incremento `t38-human-reference-contract-offline-metrics` introduce
`OcrPageReference` page-scoped e un evaluator per CER/WER, coverage e
invenzioni, ordine e tipi dei blocchi, nonché pairing label-valore. I risultati
conservano la provenance OCR completa e l'anchor stabile alla pagina originale
emesso da T36, distinguendolo da crop e varianti. Le metriche sono eleggibili
per una valutazione reale solo con audit `human_verified`, reference verificata
e identità della pagina corrispondente. Fixture sintetiche verificano soltanto
il determinismo del contratto e dell'evaluator: non è disponibile una
trascrizione/reference umana per le pagine guida e non si dichiara accuratezza
su scansioni reali.

T39 resta condizionale: procedere solo dopo misure su reference verificata che
identifichino errori per cui un resolver visuale possa dimostrare beneficio.

### T38a - Ranking OCR assistito da dizionari

Dipendenze: T38.

Ingresso: T38 deve avere almeno una reference umana page-scoped e un candidato
OCR misurabile; il ranking lessicale non sostituisce la reference e non modifica
il raw OCR.

Obiettivo: usare dizionari offline dichiarati per proporre candidati a token
degradati, includendo tedesco storico/generale e sigle militari come fonti
separate, senza correzione automatica.

Criteri di uscita:

- contratto lessicale con termine, categoria, source_id e versione;
- suggerimenti deterministici basati su distanza edit e soglia esplicita;
- raw OCR, suggerimenti e decisione umana restano campi distinti;
- ogni suggerimento conserva provenance della voce lessicale e stato
  unreviewed;
- metriche T38 confrontano separatamente raw e candidato assistito;
- fixture sintetiche offline; nessun dizionario reale o trascrizione storica
  viene incorporato nel repository;
- se il ranking non riduce gli errori senza aumentare invenzioni, si chiude
  senza promozione del metodo.

Stato: completato il 2026-09-22. Il ranking e' deterministico e review-only;
raw OCR e decisione umana restano separati. I test usano solo fixture
sintetiche e non dimostrano accuratezza su scansioni reali.

### T39 - Selective visual ambiguity resolver

Dipendenze: T38.

Ingresso condizionale: eseguire soltanto se T38 mostra categorie di errore per
le quali un resolver visuale locale puo' aggiungere valore misurabile.

Obiettivo: usare un VLM solo su crop ambigui, mai come page-to-Markdown libero.

Criteri di uscita:

- trigger espliciti, per esempio bassa confidence o discordanza tra recognizer;
- input limitato a crop originale + candidati OCR + provenance;
- output schema-constrained: testo visibile o `[illeggibile]`;
- temperatura zero e nessun completamento congetturale;
- confronto con reference T38 e mantenimento del candidato OCR originale;
- se non emerge un vantaggio misurabile, T39 si chiude senza integrazione VLM.

Stato: contratto preview-only completato il 2026-09-22 con resolver iniettato e
test offline. Nessuna integrazione VLM live o beneficio reale e' stato
dichiarato; l'eventuale adozione resta condizionale a un confronto verificato.

### T40 - Integrazione CLI del flusso OCR validato

Dipendenze: T37 e T38; T39 solo se adottato.

Obiettivo: esporre tramite CLI Python il percorso validato da documento a
trascrizione Markdown revisionabile, senza introdurre una pipeline parallela.

Criteri di uscita:

- `memoria documents process` o comando equivalente usa il contratto strutturato;
- preview/apply, idempotenza, error isolation e provenance restano espliciti;
- raw OCR, `OcrPageEvidence`, `DocumentStructure` e Markdown derivato restano
  distinguibili;
- extraction e claim possono consumare solo artefatti tracciabili secondo le
  regole di review esistenti;
- per ogni lotto registrare throughput, latenza p95, costo per 1000 pagine e
  minuti di revisione umana per 100 pagine; introdurre checkpoint idempotenti,
  retry limitati e isolamento degli errori;
- confidence, disaccordo e processabilita' sono segnali per ordinare la review,
  non attestazioni di correttezza; ogni fatto pubblicabile mantiene fonte
  tracciabile e revisione umana;
- nessuna scrittura canonica di profili o fatti senza workflow autorizzato.

Stato: micro-incrementi CLI preview-first e osservabilita' completati il
2026-09-22 per `documents structure`; il batch completo resta futuro.

Stop condition della traiettoria: non aggiungere un nuovo framework OCR/layout
prima di T35-T37, salvo un difetto misurato che il percorso selezionato non puo'
coprire.

### T41 - Calibrazione OCR su campione reale stratificato

Dipendenze: T38 e T40.

Obiettivo: calibrare il confronto OCR su un campione reale piccolo e
rappresentativo, mantenendo separati output grezzi, reference umane e qualsiasi
decisione successiva.

Protocollo minimo:

- partire da un campione iniziale di 8-10 pagine e solo dopo estenderlo a un
  campione esplorativo di 30-50 pagine;
- stratificare le pagine per leggibilita', lingua e layout, annotando gli strati
  prima del confronto;
- usare reference umane page-scoped esterne al repository, con identita', hash
  e coordinate sufficienti a verificare la corrispondenza, senza copiare testi
  reali nel worktree;
- confrontare Tesseract e PP-OCRv5 su pagina intera, crop e tile, includendo
  trasformazioni dichiarate e mantenendo distinto il raw OCR;
- misurare CER, WER, coverage, omissioni, invenzioni, geometrie, ordine di
  lettura e latenza, con risultati disaggregati per strato e configurazione;
- separare il sottoinsieme di calibrazione dall'holdout prima del campione
  esplorativo e controllare anche output non segnalati dai gate di triage.
- dal 2026-10-31 il limite di qualità per pagina è `material_word_error_count / reference_word_count <= 0.02`;
  un singolo errore su 300 parole vale 0,33% e non blocca da solo la pagina;
- il rischio per l'eventuale auto-validazione e' la quota di pagine auto-
  accettate che superano il limite di qualità del 2%; il limite superiore
  unilaterale al 95% deve essere al massimo 5% sul holdout indipendente e negli
  strati pre-dichiarati.

Vincolo tecnico obbligatorio per ogni run OCR successivo:

- venv/runtime, versioni, pesi, cache, `tessdata`, output di run e manifest
  devono risiedere sotto una root persistente, dichiarata e associata a
  Me.Mo.Ri.A; `Temp` e cache utente implicite non possono essere dipendenze
  operative;
- gli asset grandi o operativi restano fuori dal repository Git, ma la loro
  root, versione, hash e provenance devono essere configurabili e verificabili
  dal manifest del run;
- la root deve distinguere asset condivisi, cache e output di run e non deve
  incorporare dati storici canonici nel repository.

Gate e limiti:

- T41 calibra configurazioni e criteri di revisione, non produce una soglia
  archivistica o una dichiarazione generale di accuratezza;
- nessun engine, trasformazione o lettura viene promosso automaticamente e
  nessuna reference umana viene trattata come claim pubblicabile senza il
  workflow di revisione previsto;
- il campione reale, le reference e gli artefatti di run restano esterni al
  repository; TIFF, profili canonici, claim e fatti verificati non vengono
  modificati.

Stato: formalizzazione documentale chiusa il 2026-09-25. Il campione comprende
reference page-scoped verificate per `T314-1275-00150`, `00415`, `00598` e
`00750`; il testo reale e gli artefatti restano esterni al repository. Per
`00415`, il digest lega la preview v3 alla conferma del 2026-10-03: allineamento
49/49 blocchi e 58/59 regioni, con un carattere isolato soppresso nella preview
approvata; PP-OCRv5 misura CER 0.008187, WER 0.023622, copertura token 0.981627 e
richiamo dell'ordine 0.836735. Per `00598`, reference, audit ed evaluation sono
verificati; il contratto non esprime le relazioni di graffa/cella confermate.

Per `00750`, la conferma page-scoped del 2026-10-13 è legata al candidato
SHA-256 `8b8010b49a46d1d97294c935eeac4a29aa1ce8bf6ae9ac919b55bd7e4dc7fb29` e
alla source TIFF fissata. PP-OCRv5 raw misura CER 0.586381, WER 0.621891 e
copertura token 0.527363; l'attuale struttura `numbered_report` non rappresenta
la griglia e resta diagnostica. Sono risultati page/configuration-scoped: quattro
pagine non bastano per le 8-10 iniziali né per definire una soglia. Holdout e
decisioni archivistiche restano separati.

La policy del pilot, aggiornata il 2026-10-31 su richiesta dell'utente, usa un
limite di qualità per pagina del 2% di parole con errore materiale rispetto alle
parole della reference e un limite di rischio del
5% sulle pagine auto-accettate che superano il 2%. `documents ocr-threshold-audit`
verifica il cutoff di score congelato prima dell'holdout usando solo casi
`human_verified` e `accuracy_eligible`; calcola il limite superiore binomiale
esatto unilaterale al 95% sul totale e limiti per strato con correzione Bonferroni
per copertura simultanea al 95%. Con zero pagine oltre il 2% servono almeno 59
pagine auto-accettate per sostenere il limite aggregato del 5%; il requisito per
strato può essere maggiore. Il gate formale lascia sempre
`auto_validation_enabled=false` e `machine_pass=false` finché non è sostenuto da
holdout sufficiente; questa regola non disabilita il consumer provisional T42
descritto sotto.
L'audit rifiuta dati incompleti o non verificati e non deduce correttezza da
confidence OCR o alert lessicali.

Decisione utente 2026-10-31: per chiudere rapidamente il tuning operativo sono
sufficienti **10 conferme manuali page-level totali**. Questo percorso alternativo
seleziona un cutoff empirico entro il limite pagina del 2%, senza dichiarare la
garanzia formale di false acceptance <=5% al 95% e senza richiedere il holdout
indipendente. Congelare prima la lista di dieci pagine, non rimuovere dal campione
gli esiti oltre il limite e limitare il cutoff a lingue/layout/motori rappresentati.
Una conferma manuale per pagina basta per questo pilot; dubbi irrisolti o punteggi
non separabili producono no-go, senza estendere automaticamente il campione.
Il percorso rigoroso 5%/95% resta separato e invariato. La CLI implementa
`ocr-threshold-provisional-calibrate` su dieci conferme e
`ocr-threshold-provisional-evaluate` per produrre una disposition empirica
scoped; il risultato resta provisional e non attesta accuracy, auto-validation,
`machine_pass` o `human_verified`.

Decisione utente successiva, 2026-11-01: dopo il pilot manuale a dieci pagine,
abilitare `auto_validation_enabled` nel solo consumer provisional quando lo
score è entro cutoff e scope congelati. Questo override operativo non attiva il
gate formale `machine_pass`, non marca `human_verified`, non autorizza claim o
pubblicazione e non sostituisce il target statistico 5%/95%. Per T42 il cutoff
è `1.0` (massimo score): l'auto-accettazione copre quindi tutti gli score validi
nello scope tedesco/PP-OCRv5/`numbered_report` e non discrimina il campione.

Rettifica operativa 2026-11-01: la regola intermedia `0.8333` lasciava 4/10
pagine in review manuale e violava il limite utente del 2-3%. Il cutoff T42 è
quindi `1.0`: tutti i dieci casi in scope sono accettati, con quota manuale
0% nel pilot. È una scelta di copertura operativa, non una soglia discriminante
né una garanzia statistica. Il workflow blocca la richiesta di review se i casi
non scorable/fuori scope superano il 3% del batch.

Chiusura tuning provisional 2026-11-01: 63 eventi di correzione su 11.616
parole candidate stimate (~0,54%); pagina peggiore 10/1.117 (~0,90%). Il cutoff
`1.0` è consumato dal workflow CLI nello scope dichiarato e completa il pilot
con 10/10 provisional accepted. Il tuning è chiuso per questo scope; un cambio
di lingua, motore o profilo richiede una decisione di scope e non eredita questa
disposizione. Il target formale 5%/95% non è dimostrato dal pilot.

Preflight CLI page-level implementato: `memoria documents ocr-review` ricalcola
candidate assessment e audit visuale dal TIFF/frame/crop, poi rivalida il layout
tipizzato e le disposition legate agli stessi digest. Richiede i sidecar
`OcrDocumentLexiconReview`, `OcrPageLayout`, `OcrVisualReviewLedger` e
`OcrLexicalDispositionLedger` già preparati; non rilancia OCR, non genera le
osservazioni o le disposition. Un gate fallito blocca
la sequenza; correzioni proposte richiedono rigenerare la candidata e gli
artefatti dipendenti. Il report distingue `blocked`, `candidate_ready`,
`needs_review` e `correction_required`, deduplica le azioni manuali per unità e
consente di preparare la richiesta soltanto dopo tutti i gate. Questo soddisfa
il preflight necessario prima della review manuale. Il comando non promuove
reference, claim o fatti storici. Nel gate formale `machine_pass` resta
disabilitato finché cutoff e holdout non soddisfano il target statistico; la
disposition provisional T42 è l'eccezione operativa scoped descritta sopra e non
equivale a quel gate. `documents structure --apply` salva
ora il JSON `DocumentStructure` provenance-bound insieme al Markdown derivato;
`documents ocr-review-scaffold` genera la review lessicale, crop verificabili e
template incompleti per ledger, layout e disposition. `documents lexicon-review`,
`documents ocr-review-scaffold` e `documents ocr-review-package` richiedono un
`MilitaryGlossary` esplicito e hash-bound; anche un glossario senza voci deve
essere dichiarato. `documents ocr-visual-correct` applica correzioni esplicite
legate da hash a osservazioni
leggibili, scrive una candidata derivata e ri-audita il ledger; `ocr-review-scaffold`
con `--visual-ledger` conserva le osservazioni complete mentre rigenera i sidecar
lessicali/layout/disposition dai nuovi digest. Il cutoff empirico provisional
non attiva la garanzia formale 5%/95%.

`documents ocr-evidence-compare` espone ora in CLI il confronto regionale
diagnostico tra due `OcrPageEvidence` con stessa identita' pagina, immagine,
frame e trasformazioni e con engine/modello distinti. Il report lega i byte di
entrambi gli input con SHA-256; preview e' read-only e `--apply` scrive solo su
destinazioni nuove. Il comando non produce correzioni, osservazioni visuali o
auto-validazione. T39 resta condizionale a un vantaggio VLM misurato su
reference; il target pilot 5% resta disattivato.

Aggiornamento 2026-11-01: OcrWorkflow v1.4 consuma l'artifact T42 hash-bound
dopo la produzione delle evidence e del package. Calcola feature e score per
pagina, poi instrada i casi provisional_auto_accept al risultato
`completed_provisional_auto_validated`; i casi non scorable o fuori scope
restano in `awaiting_review`. Il percorso non attiva machine_pass,
human_verified, claim o pubblicazione e non dimostra il gate formale 5%/95%.

### T42 - Ricalcolo CLI delle traduzioni con glossario versionato

Dipendenze: T40, T41 e risorsa JSON-LD del glossario militare.

Obiettivo: consentire di rivedere le traduzioni candidate di una pagina quando
una nuova versione del glossario viene resa disponibile, mantenendo confrontabili
le versioni precedenti e separando proposta, evidenza e decisione umana.

Criteri di uscita:

- la CLI scopre o accetta esplicitamente una risorsa JSON-LD e una versione del
  glossario;
- il ricalcolo produce un nuovo preview JSON-LD/Markdown senza sovrascrivere il
  preview precedente;
- il risultato conserva `glossary_resource`, versione/digest, `entry_id`, fonti,
  `source_region_ids` e stato di revisione;
- un comando di diff mostra aggiunte, rimozioni e cambiamenti di traduzione;
- test offline verificano idempotenza, provenance e protezione delle traduzioni
  già revisionate;
- nessun claim, profilo o fatto storico viene promosso automaticamente.

Stato: completata il 2026-09-28. La CLI accetta la risorsa JSON-LD e la
versione del glossario, produce preview distinti e un diff provenance-aware,
preserva versione/digest, `entry_id`, fonti, `source_region_ids` e stato di
revisione, e protegge le traduzioni gia' revisionate. I test offline mirati
sono PASS; nessun claim, profilo o fatto storico viene promosso
automaticamente.

La formalizzazione del vincolo project-local, la migrazione runtime degli
asset OCR e lo smoke test sono chiusi il 2026-09-26. Gli asset operativi sono
stati verificati nella root persistente esterna al repository; non resta da
pre-selezionare un incremento documentale per questa attività.

Il vincolo project-local, la migrazione degli asset OCR e lo smoke test sono
stati completati e verificati il 2026-09-26 in una root persistente esterna al
repository: 52 file copiati con SHA-256 e nessun mismatch, quindi smoke test
project-local PASS con 51 regioni e JSON validi. `rec_boxes` non allineato a
`rec_texts` e' stato escluso fail-safe e registrato nel manifest. T41 dispone
ora di reference page-scoped con confronti metrici verificati per `00150` e
`00415`; il mapping 00598 copre tutte le regioni a livello di blocco tabellare,
ma attende conferma esplicita legata al digest prima di diventare reference
metrica. Due pagine non bastano per calibrare il rischio.

### T43 - Triage lessicale e delle sigle per la revisione OCR

Dipendenze: T40, T42 e `ocr_lexicon_candidates`.

Obiettivo: prima della revisione umana, evidenziare parole OCR non trovate in un
lessico dichiarato per la lingua della pagina e sigle militari non riconosciute
dal glossario versionato, offrendo candidati simili senza correggere il testo.

Criteri di uscita:

- una CLI preview-first accetta una `DocumentStructure`, un lessico linguistico
  versionato e il glossario militare versionato;
- il report distingue corrispondenze esatte, token senza corrispondenza e
  suggerimenti fuzzy, separando parole e abbreviazioni/sigle;
- il report conserva testo OCR, `source_region_ids`, hash/provenance della
  struttura e digest/versioni delle risorse lessicali;
- parole storiche, nomi propri, composti tedeschi e abbreviazioni non presenti
  nelle risorse restano candidati da controllare, mai errori certi;
- `--apply` scrive solo un nuovo report; preview e suggerimenti non modificano
  OCR grezzo, `DocumentStructure`, preview automatica o revisioni umane;
- test offline coprono corrispondenze, suggerimenti, sigle ignote, provenance,
  determinismo e protezione degli input.

La prima implementazione usa risorse esplicite fornite dal workspace/runtime;
non presume installato un dizionario generale e non scarica fonti live. La CLI
preview-first e' stata completata il 2026-10-11 con risorse esplicite,
digest/versione, provenance per blocco/token e test offline. Senza glossario il
report dichiara `abbreviation_check: not_run`. Le lingue prioritarie per le
risorse lessicali seguono quelle gia' configurate nei percorsi OCR: italiano
(`ita`, con variante Tesseract `ita_old`), inglese (`eng`), russo (`rus`) e
tedesco (`deu`). Tesseract elenca anche `osd`, che rileva orientamento/script e
non e' un dizionario linguistico; il routing PP-OCRv5 di benchmark mappa le
quattro lingue a Latin, English ed East Slavic. Questa disponibilita' non
asserisce accuratezza OCR equivalente per lingua.

### T44 - Catalogo lessicale OCR multi-lingua

Dipendenze: T43 e configurazioni lingua OCR gia' supportate.

Obiettivo: alimentare `documents lexicon-review` con dizionari versionati per
italiano, inglese, russo e tedesco, riusando un formato compatibile con
Hunspell dove disponibile e mantenendo glossari storici/sigle separati.

Criteri di uscita:

- un catalogo associa codice lingua OCR e variante ai file lessicali dichiarati;
- ogni risorsa registra upstream, versione/revisione, licenza, digest e variante
  ortografica, senza presumere una licenza comune a tutti i dizionari;
- il caricamento supporta `.dic`/`.aff` tramite adapter Hunspell o dipendenza
  esplicita, con errori chiari per risorse mancanti/incompatibili;
- test offline coprono parole e forme flesse in `ita`, `eng`, `rus`, `deu`,
  inclusi composti e grafie non riconosciute come candidati incerti;
- sigle militari, nomi propri, forme storiche e token non trovati restano
  controlli umani; nessuna correzione OCR automatica;
- l'estensione a nuove lingue avviene aggiungendo risorse al catalogo senza
  cambiare la logica di dominio.

Scelta iniziale: valutare i dizionari Hunspell pubblicati dal progetto
LibreOffice lingua per lingua, registrando le licenze upstream effettive prima
di includere o distribuire i file. L'adozione del formato comune non implica
completezza lessicale o accuratezza uniforme sui documenti storici.

Ricognizione T44 del 2026-10-11: identificati candidati `it_IT` (Italian
Writing Aids, GPL-3.0, versione 5.1.0/2020-10-13), `en_US` (SCOWL 2020-12-07,
con avvisi di copyright/permessi multipli), `ru_RU` (termini BSD-like specifici,
con obbligo di marcare modifiche e clausola di non endorsement) e
`de_DE_frami` (GPLv2/GPLv3, versione 20161207+frami20170109). `ita_old` è
un alias di catalogo esplicito, non una variante storica distinta. Il catalogo
runtime accetterà solo file locali e ne calcolerà i digest; la ricognizione dei
rami upstream non costituisce pin immutabile né autorizza a distribuire i
dizionari. Conservare gli avvisi specifici e verificare una revisione/hash
immutabili prima di qualsiasi bundling.

Chiusura T44 del 2026-10-11: configurato in sola area esterna
`P:\Comune\Me.Mo.Ri.a\risorse_lessicali\hunspell\libreoffice-26.8.0.3\OcrHunspellCatalog.json`
con tag LibreOffice 26.8.0.3/commit
`f635f236d61598d9ea701150bab1829b2d57ed29`, metadata licenza e SHA-256 per ogni
coppia; `ita_old` resta alias esplicito di `it_IT`. Installato `spylls 0.1.7`;
16 test mirati PASS senza skip e smoke CLI preview con risorse reali PASS per
ita, ita_old, eng, rus e deu. I termini di smoke test sono sintetici; non si
dichiara completezza lessicale né accuratezza OCR. I dizionari e i relativi
avvisi non sono inclusi nel repository o nel pacchetto del motore.

## Traccia parallela Q - Qualita' e refactor continuo

Questa traccia puo' avanzare in parallelo agli incrementi T, ma non li sostituisce
e non autorizza refactor ampi. Ogni intervento deve essere piccolo,
verificabile, senza cambio di comportamento e legato a un rischio concreto di
manutenibilita'.

### Q1 - Audit modularita' memoria-engine

Dipendenze: T13b.

Collegamento MVP: supporto trasversale a tutti gli incrementi MVP, riducendo il
rischio che il package Python diventi difficile da modificare e testare.

Criteri di ingresso:

- suite test passante o stato test documentato;
- package Python installabile;
- moduli Python principali identificabili con metriche leggere;
- nessuna urgenza funzionale bloccante sull'incremento T corrente.

Criteri di uscita:

- elenco dei moduli Python piu' grandi o piu' accoppiati;
- responsabilita' principali di ogni modulo critico descritte;
- candidati micro-refactor ordinati per rischio e valore;
- per ogni candidato, test minimi da eseguire identificati;
- nessun codice spostato in questo audit salvo correzioni documentali minime.

Stato: chiusa.

### Q2 - Micro-refactor opportunistici

Dipendenze: Q1.

Collegamento MVP: supporto trasversale.

Criteri di ingresso:

- candidato micro-refactor gia' classificato in Q1 o emerso durante un
  incremento T;
- comportamento atteso coperto da test esistenti o da test mirati aggiunti;
- scope limitato a una responsabilita' chiara.

Criteri di uscita:

- una sola responsabilita' estratta, rinominata o isolata;
- nessun cambio di output, CLI, schema o workflow salvo decisione esplicita;
- test mirati passanti;
- documentazione aggiornata solo se cambia un confine pubblico.

Stato: differita per decisione di priorità del 2026-09-10. I micro-refactor Q2
restano disponibili dopo la chiusura di T34b, ma non devono precedere la
finalizzazione della migrazione profili legacy.

### Q2b - Pulizia delle copie private legacy dei renderer funding package

Dipendenze: Q2 - Isolamento dei renderer Markdown del funding package.

Obiettivo: rimuovere le copie private legacy rimaste in
`mvp_funding_package.py` dopo l'estrazione dei renderer, mantenendo come unica
implementazione autorevole `mvp_funding_package_markdown.py`.

Perimetro:

- eliminare esclusivamente le definizioni private duplicate e non utilizzate;
- mantenere gli export pubblici compatibili e gli alias di retrocompatibilita';
- non modificare output Markdown, builder, CLI, schema o workflow.

Criteri di uscita:

- nessuna copia privata legacy dei renderer resta nel builder;
- import pubblici e nuovo modulo renderer verificati;
- test mirati `tests.test_mvp_funding_package` passanti;
- nessun dato esterno o profilo canonico modificato.

Stato: chiusa il 2026-09-02.

## Criteri tecnici generali

- Prima controllare lo stato del planner e soltanto le sezioni roadmap pertinenti.
- Poi documentare il confine dell'incremento.
- Poi aggiungere test mirati se si modifica codice.
- Poi modificare il minimo necessario.
- Non introdurre dipendenze senza necessita' esplicita.
- Non usare dati reali come fixture.
- Non usare scansioni massive come controllo diagnostico.
- Non saltare milestone senza decisione registrata.
- La traccia Q puo' essere eseguita in parallelo solo come audit o micro-refactor
  con comportamento invariato, test mirati e stop condition esplicita.

## Fuori scope tecnico immediato

- Refactor ampi.
- Nuovi framework CLI.
- Nuovi sottosistemi OCR/extraction senza collegamento alla pipeline esistente.
- Scritture canoniche o API generiche non richieste dal micro-incremento.
- Generazione di schede definitive.

T49-E (2026-11-14) ha registrato nel catalogo operativo i due SourceDocument Partigiani, entrambi `unreviewed`, e ha creato `feedback-loop-outcome:b3317680d6f29e5f` per il solo attempt `cognome-nome-contains` autorizzato. L'evaluation audit-only accetta un outcome senza issue: source coverage 1/2, retrieval `candidate_results` 1/1 e review latency 26 s; claim attribution, conflict preservation, token/costi e session comparison restano `unavailable`. Nessuna identità o claim è stata promossa e non sono state applicate modifiche canoniche. La ricerca è passata dal launcher CLI al connettore dichiarato nel registry, non da una ricerca web libera; le autorizzazioni sono state raccolte in passaggi separati e il piano non ha esteso il perimetro autorizzato. Run e artifact sono in `P:\Comune\Me.Mo.Ri.a\risultati\runs\t49-toni-teodosio-partigiani-cognome-nome-contains-20261114\`. T49 è chiuso sul ciclo auditabile action-review → query autorizzata → outcome/evaluation; la review delle schede resta un passaggio umano separato e ogni nuova query richiede autorizzazione specifica.
