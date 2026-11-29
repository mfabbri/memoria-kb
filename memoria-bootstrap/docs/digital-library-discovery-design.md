# Digital Library & Historical Source Discovery

Data: 2026-11-29. Stato: contratto architetturale iniziale. Per lo stato
implementato aggiornato vedere `roadmap/02-technical-roadmap.md`: T93a e
T94–T134 sono consegnati nel perimetro specificato, con cinque edizioni
candidate nel follow-up T100 e zero full text verificati. Le sezioni AS-IS
sottostanti fotografano la valutazione iniziale, non lo stato corrente.
Review architetturale svolta con l'agent `mmr_architect` (GPT-6.2 Astra/medium).
Provenance: proposta utente «Roadmap Extension: Digital Library & Historical
Source Discovery», confrontata con codice e documentazione del workspace.
La sequenza di sviluppo resta nella [roadmap tecnica](roadmap/02-technical-roadmap.md),
T93-T100; questo documento specifica i contratti, non crea una seconda roadmap.

## Perimetro della sessione

Mode `architecture-review`; obiettivo: integrare la proposta nella roadmap con
gap verificabili, contratti e gate. Read set: focus/summary, sezioni recenti della
roadmap, interfacce connettori, acquisizione/catalogo e playbook pertinenti.
Write set: documentazione, inventario e configurazione pilota di esempio.
Evidenza attesa: AS-IS riferito a simboli, TO-BE distinto dall'implementato,
incrementi misurabili. Gate: link locali, parsing YAML, coerenza di ID/stati,
validator planner/routing e `git diff --check`. Stop: nessun codice applicativo,
ricerca storica live, acquisizione, review umana simulata o modifica canonica.
Il planner T92 resta completato: questa valutazione non seleziona T93.

## AS-IS e riuso

| Componente verificato | Riuso e limite |
|---|---|
| `memoria-sources/registry/camalanca_fonti.yaml` e livelli `source_profiles`, `source_strategies`, `source_result_logic`, `source_detail_logic` | Unica autorità delle fonti. Estendere campi opzionali; non creare un registro operativo concorrente. |
| `connectors/interface.py::SourceConnector` e `connectors/registry.py::create_source_connector` | Contratto `search_person`, `fetch_detail`, `extract_evidence`; non supporta direttamente query bibliografiche generiche. |
| `source_definitions.py`, `search_strategy_planner.py`, `planned_search_attempts.py` | Riusare caricamento selettivo e identità degli attempt, preservando i consumer persona. |
| `document_analysis/online_source_acquisition.py::acquire_online_source_document` | Richiede profilo, normalizza testo e lo rende claim-eligible; non usarlo direttamente per cataloghi bibliografici. Digest del testo normalizzato distinto dall'hash dei byte originali. |
| `document_analysis/text_extraction.py`, `document_duplicates.py`, `document_chunking.py` | Estrarre testo esistente e riusare deduplica fisica/chunking dove compatibili; non equivalgono a identità opera/edizione o a un indice bibliografico. |
| T90 registrazione, T91 `memoria review claims-prepare`, T92 `claims-wizard --handoff` | Riusare binding, sidecar, catalogo e handoff tramite adapter verificato. I report attuali sono specifici per catture online: compatibilità diretta ancora da dimostrare. |
| Feedback plan/outcome e memoria di ricerca | Riusare riferimenti e audit; una campagna multisorgente con checkpoint e budget globale è un nuovo aggregato. |
| `memoria-engine/src/memoria_engine/ingestion/__init__.py` | Namespace presente ma vuoto: non presentarlo come pipeline di ingestion generica già disponibile. |
| `document_analysis/source_document_catalog.py::resolve_source_documents`, `sqlite_store.py::SQLiteEvidenceStore` | Lookup ID e persistenza, non ricerca full-text. Fingerprint del DB e WAL: cache/catalogo bibliografico separati nel data root per non invalidare binding probatori. |
| `document_analysis/manual_registration.py::register_manual_document` | Hash dei byte e sidecar riusabili; non attribuire `manual_upload` a download remoti. |

I path dei moduli della tabella sono relativi a
`memoria-engine/code/caduti_fonti_report/`, salvo quelli completi.
Non è attestato un retrieval router generale già esposto dal launcher: T99 deve
prima censire i veri entry point e aggiungere il minimo routing necessario.
Non trasformare il nome di un package in prova di capacità operativa.

## Decisioni architetturali

1. Aggiungere una capacità bibliografica opzionale al framework esistente.
   `BibliographicQuery` non è `PersonQuery`; nessun profilo persona fittizio.
   Metadati e risultati restano `claim_eligible=false`, senza EvidenceClaim.
2. Separare catalogo bibliografico persistente e catalogo SourceDocument. La
   relazione è esplicita solo dopo consultazione/acquisizione di un asset
   identificabile; una scheda può documentare i propri metadati catalografici,
   mai il contenuto storico di un volume non consultato.
3. Riutilizzare il registry canonico con campi opzionali versionati in
   `source_profiles` (capability/access policy), strategie bibliografiche e
   mapping risultato/dettaglio nei livelli esistenti. Loader persona invariato;
   test di compatibilità prima di ogni estensione. L'inventario allegato è
   assessment documentale, non configurazione attiva.
4. `VERIFIED` riguarda una capacità tecnica con evidenza e data, mai una verità
   storica. Ogni capacità ha stato proprio: `VERIFIED`, `UNSUPPORTED`,
   `DEFERRED`, `BLOCKED_EXTERNAL`. Separare verifica documentale e probe operativo.
5. Verifica dell'accesso, autorizzazione al download e review dei claim sono
   decisioni distinte. Una fonte accreditata non rende affidabile ogni contenuto.
6. L'autonomia riguarda piani, cache, checkpoint e resume entro autorizzazioni
   esplicite. Insufficienza interna può proporre una ricerca esterna; non la
   esegue. Una policy automatica futura dovrà vincolare fonte/query/attempt,
   asset e budget e conservare una receipt; nessun consenso implicito globale.
7. Nessuna dipendenza commerciale obbligatoria, OCR, pCloud o scraping esteso.
   IIIF descrive/presenta asset, OAI-PMH raccoglie metadati: non promettere che
   tutti i protocolli offrano keyword search o testo integrale.

```mermaid
flowchart TD
    Q[Obiettivo e query bibliografica] --> P[Piano preview e budget]
    R[Registry canonico e capability] --> P
    P --> G{Fonte query attempt autorizzati?}
    G -->|no| S[Attesa autorizzazione]
    G -->|si| F[Adapter API e ricerca federata limitata]
    F --> C[Cache e snapshot metadati]
    C --> B[Opera edizione copia digitale]
    B --> D[Deduplica conservativa e ranking deterministico]
    D --> V[Verifica asset diritti accesso testo]
    V --> A{Acquisizione approvata?}
    A -->|no| M[Catalogo bibliografico senza claim]
    A -->|si| O[Originale byte hash e derivati separati]
    O --> SD[SourceDocument identificabile e registrato]
    SD --> T[Testo esistente e indicizzazione]
    T --> E[EvidenceClaim candidate con provenance]
    E --> H[Review umana e feedback]
    H --> P
    M --> U[Retrieval metadati esterni etichettati]
    T --> I[Retrieval interno documentale]
```

## Contratto comune dei connettori (specifica proposta)

Contratto bibliografico aggiuntivo, senza cambiare la firma di `SourceConnector`.
Ogni chiamata riceve un `ExecutionContext` con registry/config hash, source ID,
campaign/run/query/attempt ID, authorization reference, deadline, budget residuo,
transport controllato, cache policy e cancellation token.

| Metodo logico | Input | Output e vincolo |
|---|---|---|
| `getCapabilities` | Source ID | CapabilityReport per operazione, evidenza, data e versione; nessuna rete implicita. |
| `search` | BibliographicQuery, cursor | ResultPage di record grezzi normalizzabili, next_cursor, total opzionale; cursori opachi, ordinamento documentato. |
| `getMetadata` | Identificativo qualificato | MetadataSnapshot con payload digest, URL e timestamp, valori mancanti espliciti. |
| `resolveDigitalAsset` | Record/edition ID | Lista DigitalAssetCandidate; nessun download o prova di accessibilità implicita. |
| `checkAvailability` | Asset ID e policy | AccessAssessment con evidenza tecnica, area geografica/session scope e scadenza. |
| `fetchAllowedContent` | Asset ID e approval reference | AcquisitionReceipt con original byte SHA-256, dimensioni/MIME, path esterno; fail-closed su diritti/policy sconosciuti. |
| `healthCheck` | Fonte e budget probe esplicito | Stato endpoint; non esegue ricerche nascoste né rinnova automaticamente l'approval. |

`BibliographicQuery`: titolo, autori, luogo, intervallo storico, organizzazioni,
formazioni, persone, eventi, keyword, identificativi qualificati, lingua e tipo
documentale; preserva testo originale, filtri supportati e mapping della fonte.
Filtro non supportato: diagnostica esplicita, mai ignorato silenziosamente.
Varianti e pseudonimi hanno provenance e stato review; usarli come espansioni
non risolve identità. Nessuna generazione ricorsiva illimitata di sinonimi.

Envelope comune: `operation_id`, `source_id`, `status`, `items`, `warnings`,
`errors`, `provenance`, `metrics`, `next_cursor`. Errori tipizzati:
`UNSUPPORTED`, `AUTH_REQUIRED`, `RATE_LIMITED`, `TIMEOUT`, `ACCESS_DENIED`,
`NOT_FOUND`, `INVALID_PAYLOAD`, `BUDGET_EXHAUSTED`, `CANCELLED`.
Fallimento di una fonte produce esito parziale delle altre. Retry solo per
errori transitori, massimo configurato, backoff con jitter e `Retry-After`;
401/403 non generano tentativi di aggiramento. Ogni richiesta, inclusi retry,
redirect e probe, consuma il budget globale persistente prima dell'invio.

Cache key: fonte + endpoint/versione + query canonica + filtri/cursor + scope
accesso, senza segreti. TTL/ETag per policy, errori temporanei con TTL breve;
cache di disponibilità separata e più breve dei metadati. Risposte raw minime
hash-bound fuori Git; timestamp della cache distinto dall'ultima verifica.
Download: solo HTTPS/HTTP autorizzati, host ammessi anche dopo redirect, blocco
reti private/locali, size/decompression/time limits, MIME e magic bytes reali.
Non eseguire contenuti acquisiti. Nessun endpoint/API key dedotto da un URL UI.

## Modello bibliografico normalizzato (specifica proposta)

Schema versionato e additivo; UUID/ID stabili persistiti, non rigenerati dal
solo titolo. Record incompleto ammesso con livello noto, senza inventare edizioni.

| Oggetto | Campi essenziali |
|---|---|
| `BibliographicWork` | internal_id, external_ids qualificati, title/subtitle, contributors con ruoli, document_type, description, subjects/entity mentions, historical_period, geographic_coverage |
| `BibliographicEdition` | edition_id, work_id opzionale, edition_statement, publication_year/date originale e intervallo normalizzato, publisher, languages, ISBN/SBN/OCLC/ISSN qualificati, volume/issue |
| `DigitalHolding` | holding_id, edition_id opzionale, repository/institution, collection/fonds/archival_reference, record_url, source_record_id, asset_ids |
| `DigitalAsset` | asset_id, holding_id, digital_url, format dichiarato/rilevato, bytes/hash se acquisito, rights/license, access_assessment, text_assessment, acquisition_state, source_document_id opzionale |
| `MetadataAssertion` | field_path, value originale/normalizzato, source_id, source_record_id, snapshot hash/URL, retrieved_at, method, confidence e sua base, review_status |

Conservare assertion discordanti senza sovrascriverle. L'ultimo controllo
(`last_checked_at`) appartiene all'assessment pertinente; confidence assente
rimane `unknown`, nessun punteggio di affidabilità storica inventato. Stato
review iniziale `unreviewed`. Distinguere data di pubblicazione e periodo trattato:
una memoria del dopoguerra può riguardare il 1943-1945.

La lista piatta proposta mescola dimensioni. Normalizzare così:

- `access_status`: `METADATA_ONLY`, `FULL_TEXT_AVAILABLE`, `PARTIAL_PREVIEW`,
  `BORROW_REQUIRED`, `RESTRICTED_ACCESS`, `ACCESS_UNVERIFIED`, `UNAVAILABLE`;
- `text_status`: `UNKNOWN`, `SCAN_ONLY`, `TEXT_LAYER_AVAILABLE`;
- `verification_status`: `UNVERIFIED`, `VERIFIED`, `FAILED`, con metodo,
  checked_at, expires_at, URL finale, MIME e scope geografico/sessione;
- `download_permission`: `ALLOWED`, `DENIED`, `UNKNOWN`, con base documentata.

Un asset può essere FULL_TEXT_AVAILABLE e SCAN_ONLY; un testo indicizzato
dal fornitore non prova la presenza di un file testuale scaricabile. Probe
limitati controllano formato e contenuto quando consentito; HEAD da solo non
prova completezza. Ispezione di pagine campione non certifica tutto il PDF.
Nessun OCR per SCAN_ONLY. Prestito/preview non contano come monografia integrale.

## Identità, ranking e ciclo di vita

Deduplica per livello: identificativi qualificati coerenti per edizione;
segnatura + istituto + fondo per unità archivistica; SHA-256 dei byte per file.
ISBN non identifica la singola copia; hash uguale non risolve l'autore o la
persona menzionata. Titolo/autore/anno generano cluster candidati, senza merge
irreversibile. Preservare ogni holding, snapshot e provenienza; revisione dei
conflitti bibliografici distinta dalla risoluzione di entità storiche.

Ranking v1 riproducibile: pesi configurati e contributi visibili per geografia,
periodo, entity mentions, tema, disponibilità, testo e novità. Mancanti espliciti,
tie-break su ID stabile, config hash nell'esito. Separare relevance_score,
metadata_confidence e historical_review_status. Prima deduplica, poi eventuale
LLM su top-K di metadati compatti: disattivato nel pilota iniziale; nessun
documento integrale o inference di affidabilità storica.

`DISCOVERED -> VERIFIED -> REVIEWED -> APPROVED -> ACQUIRED -> INDEXED` descrive
solo l'acquisizione bibliografica. VERIFIED = verifica tecnica; REVIEWED =
review umana della selezione; APPROVED = permesso di acquisizione circoscritto,
nessuno dei tre accetta claim. Aggiungere `REJECTED`, `BLOCKED`, `DEFERRED` e
ragioni; expiry o cambiamento asset/diritti invalida approval/verifica.
ACQUIRED richiede originale, hash e receipt; INDEXED richiede esito del consumer
e versione dell'indice, mai un semplice flag impostato dal downloader.
Per file senza testo INDEXED testuale resta non raggiunto. Dopo l'acquisizione
segue separatamente il ciclo EvidenceClaim/review/feedback esistente.

Bridge T98: conservare byte originali e hash derivato separati, binding
record/edizione/holding/asset/SourceDocument; nessun profilo obbligatorio fittizio.
Adapter verso catalogo e report T90-T92 con fixture del producer e consumer.
Il percorso `extract_document_text` verificato supporta testo/HTML/CSV/DOCX,
non PDF/EPUB/ALTO: partire da TXT, con `weak_document_segmentation.py` come
possibile consumer. PDF/EPUB/ALTO richiedono adapter e fixture dedicati; fino
ad allora restano ACQUIRED o DEFERRED senza indicizzazione dichiarata. Citazione
con pagina solo se mapping reale, altrimenti chunk/offset con limite dichiarato.
Riutilizzare indicizzazione solo se attestata da un percorso launcher; altrimenti
implementare un consumer minimo nella slice, senza dichiararla già esistente.

Routing T99: `internal`, `external_catalog`, `external_live`, `hybrid`;
un live non autorizzato restituisce piano/needs_authorization. Hybrid conserva
risultati separati, etichette accesso/acquisizione e provenance. Solo contenuto
consultato può sostenere citazioni; l'assenza di evidenza interna non prova
l'esistenza o l'affidabilità di una nuova fonte esterna.

## Inventario e campagna

L'[inventario capability](digital-library-source-inventory.md) distingue le
capacità documentate dalle verifiche operative non eseguite. Prima di ogni
connettore: raggiungibilità endpoint, protocolli, paginazione, metadata mapping,
diritti, credenziali, rate limit, testo e formati verificati con evidenze datate.
API documentata non implica connettore implementato o disponibilità del volume.

La [configurazione pilota](examples/digital-library-pilot.yaml) è solo un
esempio progettuale: il launcher oggi non la interpreta. Scopo Resistenza
italiana, Emilia-Romagna 1943-1945, incluse memorie successive. Target 50
monografie integrali di edizioni distinte, multiple copie contate una volta;
periodici/articoli/archivi in conteggi separati. Non è una garanzia né un gate
bloccante: fine per budget esaurito, query esaurite, plateau o intervento umano.
Il report finale registra copertura e limiti anche con meno di 50 risultati.
Campagne con config immutabile/versionata, query ledger, cursor per fonte,
budget atomico e checkpoint. Resume non ripete attempt conclusi; aggiornare
una fonte scaduta crea un nuovo attempt autorizzato. Un crash dopo invio non
annulla il costo consumato né autorizza automaticamente un retry. Niente promessa di
riproducibilità del contenuto live: si riproducono piano e snapshot acquisiti.

Errori/cursori ciclici locali fermano fonte o attempt, lasciando proseguire le
altre fonti; solo budget/deadline/policy globali o cancellazione fermano tutta
la campagna. Il pilota discovery-only dipende da T97; acquisizione T98 e routing
T99 sono percorsi aggiuntivi, non prerequisiti della sola discovery.

## Costi e limiti

Richieste, retry, cache hit, byte, candidati unici, full text verificati, token
input/output, costo osservato e tempo umano hanno metriche separate. Costi e
token sconosciuti restano unavailable. Nessun risparmio dichiarato senza coppie
comparabili. Arresti persistenti impediscono reset del budget dopo un crash,
cursori ciclici, retry senza limite e verifica ricorsiva di aggregatori.
Fonti regionali sono prioritarie per pertinenza, ma protocolli non attestati
restano DEFERRED; una libreria generica non sostituisce il loro assessment.
