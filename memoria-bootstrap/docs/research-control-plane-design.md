# Research Control Plane — Solution Design

Data: 2026-12-26. Stato: proposta per review; non implementato.
Baseline: PR #28 integrata, commit 7de9af54fd1a1166b44074b9b7025b843cabb5e0, tree f64cff97a5e51f8d18718c7e58f14b3fa7855457.
Decisione: [ADR-RCP-001](adr-rcp-001.md). Piano: [roadmap RCP](roadmap/04-research-control-plane-roadmap.md). Gate: [certificazione](research-control-plane-certification.md).

## Problema, contesto e confini

AGENTS.md, planning/agentops-operations.md e il playbook online assegnano oggi
all'host la concatenazione degli incrementi scientifici e il rendiconto tra
ledger. Il codice della PR #28 fornisce già discovery locale, checkpoint
derivato e OCR diagnostico; non è un orchestratore persistente. RCP sposta
il controllo di esecuzione nel motore, lasciando ipotesi e interpretazione
storica al ricercatore/LLM. CLI First; niente nuove dipendenze obbligatorie
da provider LLM, server, framework agentici, motori OCR o riscritture di store.
AgentOps resta governance tecnica, non dispatcher scientifico.

Caso osservato (resoconti utente, non verifica del database operativo):
R23 r23-galassi-via-lasie-20261226-b40 si è arrestata con 4/40 addebiti,
quattro URL esatti consultati/esauriti; le scansioni Tozzi pp. 164–166
richiedevano sidecar compatibili. Il successivo workflow nativo ha elaborato
cinque immagini, indicizzato 124 documenti e 161 artefatti, registrato cinque
record diagnostici recuperabili, tutti unreviewed e non claim-eligible.
R24 r24-galassi-tozzi-bibliography-20261226-b36 ha utilizzato 34/36
prenotazioni prudenziali; totale dichiarato 38/40, residuo 2. Discovery
SBN/BnF/Archive/Google Books non ha identificato il volume; 429 e validazione
PDF fallita non equivalgono a zero risultati. L'ultima ripresa riportava
percorso Evidence Store indisponibile, checkpoint AgentOps in errore,
runtime gate non verificato. Queste anomalie locali non sono diagnosticate
dal solo repository. Nessun nuovo mandato, budget, retry o OCR è autorizzato
da questo documento; T41 e T27/T28 restano sospesi.

## Architettura e responsabilità

```mermaid
flowchart TD
  U[Ricercatore / mandato] --> H[Host LLM intercambiabile]
  H <-->|Context / Proposal versionati| R[Research Control Plane - CLI]
  R --> S[(Research State e ledger cumulativo)]
  R --> D[Dispatcher e capability resolver]
  D --> C[Corpus, OCR e lifecycle documentale]
  D --> B[Runner bibliografici e consultazione]
  D --> E[Retrieval, feedback e consolidamento]
  C --> ES[(Evidence Store esistente)]
  E --> ES
  A[AgentOps: governance tecnica] -.- R
```

Package logico nel runtime Python e CLI esistenti, persistenza SQLite fuori
Git. I componenti logici non impongono tanti moduli o servizi fisici.

| Responsabilità | Contratto proposto | Riuso dimostrato nella baseline |
|---|---|---|
| Mandate Manager | create/resolve/validate_scope/revise/revoke; consenso verificabile | bibliographic_discovery.py campaign_checkpoint, extend_campaign |
| Lifecycle | resume/next/run/checkpoint/suspend e condizioni di arresto | campaign_memory, campaign_status |
| Planner | piste e azioni deduplicate, dipendenze, priorità e gain motivato | campaign_plan, rank_editions, feedback_search_plan, feedback_loop_outcome |
| Capability resolver | elenca operazioni, runner, input, policy, costo, stato esclusione | bibliographic_router, bibliographic_campaign, registry |
| Dispatcher | prepare/estimate/execute/reconcile/recover con esiti tipizzati | guarded_dispatch, bounded_runner_cost, reserve_campaign_cost, campaign_recovery |
| Document lifecycle | riconoscimento, registrazione, OCR autorizzato, indice, bridge, retrieval | T167–T173, documents register/process, local_corpus, legacy_ocr_bridge |
| Context Broker | delta, pagination, riferimenti, estratti mirati | campaign_memory, research_import, corpus retrieval |
| Workspace/recovery | binding risorse, preflight, audit e recupero | workspace_resolver, T169 integrity/backup, campaign_recovery |

L'LLM formula ipotesi, varianti, query e valuta le fonti; il motore convalida
scope, disponibilità e input, deduplica, determina il costo, prenota, esegue,
riconcilia, persiste e decide se restano azioni. L'LLM non può autocertificare
l'esito, autorizzarsi, promuovere claim o attestare una review. L'autonomia
iniziale è assistita da host intercambiabile, non unattended con provider
integrato. Senza LLM il motore continua il lavoro deterministico disponibile.

## Modello dati e invarianti

Nomi logici, da mappare sulle strutture esistenti (evitare duplicazioni).
Persistenza di controllo separata dall'Evidence Store e dagli artefatti.

| Entità | Campi essenziali |
|---|---|
| ResearchWorkspace | workspace_id stabile, binding data root/store/indice/ledger, schema/versione minima |
| ResearchMandate | mandate_id, objective_ref, consent_ref, scope/capability, limite, revision, status |
| ResearchCampaign | campaign_id, mandate_id, parent_id, checkpoint, status, scientific_outcome |
| ResearchTrack | track_id, campaign_id, domanda, identità canoniche, priorità, lacune, status |
| ResearchAction | action_id, track_id, capability, input versionato/hash, key dedup, max_cost, status, motivazione |
| ResearchAttempt | attempt_id, action_id, reservation_id, costo, esito, native ledger/artefatti |
| DiscoveredResource | ID, source_id, URL/record, provenance, motivo, access_state, policy_ref |
| ResearchCheckpoint | version, digest, predecessor, riferimenti alle piste/azioni/memoria |
| ResearchDecision | ID, motivazione, actor, evidence_refs, timestamp |

Mandato 1:N campagne, campagna 1:N piste, pista 1:N azioni, azione 1:N
tentativi controllati. Identità e riferimenti probatori sono quelli esistenti;
non creare un'identità canonica parallela. Registro append-only per revisioni,
decisioni e checkpoint; transizioni atomiche con controllo versione.
Una revisione del mandato non riscrive il consenso precedente né azzera
addebiti. Mutazioni del perimetro richiedono consenso reale. Un mandato
puntuale non si espande per analogia.

Riutilizzare/addizionare campaigns, campaign_mandates, attempts, requests,
dispatch_keys, campaign_dispatches, campaign_memory e versions. Nuovo ledger
autorevole per mandato con campagne collegate nella stessa transazione SQLite.
Evidence Store resta autorevole per SourceDocument, SearchRun, EvidenceClaim,
candidate claims, associazioni, conflitti, revisioni e OCR diagnostico.
Indice corpus derivato ricostruibile, non autorevole.

## Lifecycle

Campagna: CREATED -> PREFLIGHT -> HYDRATING -> ACTIVE -> CHECKPOINTED
-> ACTIVE, oppure SUSPENDED, BLOCKED o COMPLETED. Resume da checkpoint
ripete preflight, non la rete. COMPLETED distingue scientific_outcome
resolved, partially_resolved, inconclusive, not_resolved.
Pista: open, ready, running, awaiting_review, blocked, exhausted, resolved.
Azione: PROPOSED -> VALIDATED -> READY -> RESERVED (rete) -> EXECUTING
-> RECONCILING -> SUCCEEDED; alternative NO_RESULT (risposta valida vuota),
FAILED, DENIED, INDETERMINATE, SKIPPED. Scope/policy e blocker precedono dispatch.
Dopo ogni incremento salvare stato, provenance, budget e next_action.
Fermarsi solo a obiettivo raggiunto, lavoro utile autorizzato esaurito,
blocco effettivamente globale, decisione non differibile o sospensione utente.
Un errore/429/review pendente blocca la fonte/azione secondo policy, non
automaticamente tutte le piste; finita la rete continuare offline utile.
Evitiamo loop infiniti con dedup, progress/outcome e motivazione di nuove piste.

## Budget, risorse e dispatch

Invariante per mandato: addebitato + max_cost <= limite autorizzato.
BEGIN IMMEDIATE per controllo, dedup globale del mandato, binding azione,
inserimento prenotazione e addebito nella stessa transazione. Riusare
reserve_campaign_cost e bounded_runner_cost; nessuna lettura del residuo
seguita da un addebito non atomico, nessuna doppia contabilizzazione del ledger
nativo. Bound comprende tutte le operazioni secondarie, retry/redirect
consentiti; SBN 3+max_records, BnF 1, asset probe 1. R23+R24=38/40 è dato
riportato da riconciliare prima di qualsiasi dispatch; con residuo 2 SBN non
è eseguibile. Costi ignoti escludono live. Validazione locale prima della
riserva: zero addebiti; 404/429 e incerti già riservati restano addebitati;
cache interamente offline verificata e replay escluso non generano rete.
Prima slice conserva addebito prudenziale del massimo, senza rimborsi
automatici. Fallback esterni opachi esclusi; trasporti nativi già permessi
restano sotto policy e budget. Non sostituire runner con scraping o web search.

Source Registry = identità, policy, restrizioni e profili a quattro livelli;
Capability Catalog = operazioni implementate realmente; DiscoveredResource =
risultato candidato; AuthorizedResource = risorsa specifica eleggibile.
Il resolver calcola intersezione capability, mandato, policy e runtime.
source_consultation valida exact_urls/url_prefixes del registry in checkout:
non è un motore di discovery universale. Proposta di risorse dinamiche
persistenti fuori Git solo per fonte nota, URL HTTPS esatto, provenance,
diritti e policy compatibili, secondo procedura equivalente al playbook.
Mai estendere domini/prefissi o abilitare login, automatismi, retry, trasporti
o acquisizioni non consentiti. Se non c'è procedura equivalente approvata,
conservare come pista; nuovo source_id/nuova policy segue governance esistente.
La futura modifica circoscritta al playbook necessita review prima dell'uso.
Open Library già disponibile via bibliography campaign-run; non reinventare
il connettore. Non inferire capacità live dal solo catalogo.

## Document lifecycle e memoria

Discovery mirata nel data root autorizzato -> identità/hash/provenance
-> sidecar valido (nessun sidecar fittizio) -> processing autorizzato
-> corpus index esplicito orchestrato -> legacy OCR bridge preview e apply
con digest/consenso richiesti -> retrieval delle identità risolte.
L'OCR diagnostico conserva diagnostic_only=true, review_status=unreviewed,
machine_pass=false, human_verified=false, claim_eligible=false.
Il bridge usa source/path/hash, rifiuta collisioni e non effettua OCR.
Se inferenza OCR richiede mandato specifico, fermare quello step, non
ricerca bibliografica o altro lavoro offline. T41 resta sospeso.
L'indice può essere ricostruito esclusivamente in area prevista.
Corpus research non muta Evidence Store. Usare bind ID esatto del bridge
per trovare record, non duplicare ID. Distinguere record_kind: zero
EvidenceClaim formali non dimostra zero candidate claims, associazioni
o conoscenza; test_research_import verifica conservazione dei tipi.
Nessuna nuova promozione o scrittura canonica.

## Runtime, recovery e compatibilità

Preflight prima delle azioni: CLI/schema, workspace identity, data root,
identità e integrità del database esistente (T169), ledger/audit, indice
e checkpoint, policy/capability e accesso reale. Non creare un DB vuoto
sostitutivo; non dichiarare runtime verificato se non osservabile; nessun
bypass della virtualizzazione. Workspace scientifico stabile fuori Git,
indipendente da checkout, worktree e host; non cambiare AgentOps session
identity, close o stato tecnico.

Crash prima di riserva: rivalidare; dopo riserva/dispatch: indeterminato
addebitato, non replay automatico; dopo risposta: verificare artefatti/hash;
dopo persist prima del checkpoint: ricostruire da record idempotenti.
Ledger, corpus e store sono transazioni distinte: riconciliazione verificabile
e stati intermedi, non falsa atomicità distribuita. Lock/lease per writer
concorrenti; utilizzare recovery esistente. R23/R24: adottare solo dopo
audit di ledger originali, parent/mandato, digest e addebiti; non ricavare
stato da report conversazionale, non modificare originali. Se incompleti,
blocco live e lavoro offline compatibile.
Compatibilità additiva; nessuna migrazione distruttiva. Per campagna adottata
disabilitare il dispatch legacy su ledger originali attraverso cutover
verificabile/archiviazione in sola lettura/access control e nuovo binding.
Un flag di versione nel nuovo client da solo non blocca un vecchio client:
testare la prevenzione concreta del dispatch concorrente legacy, altrimenti
non ammettere adozione live. Comandi legacy restano disponibili per campagne
non adottate, non come bypass di budget globale. Backup verificato prima di apply.

## Contratti CLI e LLM (proposti, non disponibili ora)

Gruppo memoria research: start (consenso esplicito), status (read-only),
resume (risolve un solo mandato attivo, ambiguità -> scelta), next (prossima
azione o necessità di contesto), run (loop deterministico delimitato),
propose (valida proposta strutturata), context (retrieval selettivo),
audit, suspend, report. Accorpabili nella slice purché semantica preservata.
JSON versionato, tipi ed errori documentati; status non crea stato.
CLI non presume provider LLM specifico e non richiede percorsi manuali
quando il workspace configurato è disponibile. Consenso live non inferito
dal solo prompt di ripresa.

Input modello, esempio sintetico:
```json
{"schema_version":1,"task_type":"evaluate_research_tracks","context_id":"context:fixture","checkpoint_version":19,"objective":"Identificare il volume Tozzi","evidence_refs":["evidence:fixture"],"unresolved_questions":["Titolo ed edizione"],"eligible_capabilities":["bibliographic_search","local_corpus_retrieval"],"remaining_budget":2}
```
Output:
```json
{"schema_version":1,"context_id":"context:fixture","proposals":[{"track_id":"track:fixture","action_type":"bibliographic_search","query":"Lisa Tozzi Ca di Malanca","rationale":"Nominativo e luogo","evidence_refs":["evidence:fixture"],"expected_gain":"edition_identification"}]}
```
Input schema e contesto obsoleto invalidati prima di ogni esecuzione; un
LLM output non è mandato, receipt o esito. Payload completi su disco,
al modello riferimenti/hash, delta, paginazione, estratti pertinenti e
coverage; drilldown alle fonti. Target benchmark 30–40% token in meno a
parità di lavoro utile e qualità, non risultato misurato; report input,
cached, output, reasoning e total senza doppio conteggio; budget di token
distinto dal budget di rete. Nessun provider integration obbligatoria.

## Impact, tracciabilità e riferimenti baseline

| Gap | Causa / classificazione | Intervento |
|---|---|---|
| P1 orchestration host | contratto attuale, gap implementativo | Lifecycle/dispatcher |
| P2 mandato frammentato | policy legittima + scope rigido | mandato cumulativo e validazione |
| P3 multi-incremento | manca coordinamento persistente | state machine/stop |
| P4 discovery registry | policy exact URLs; capability non utilizzate | resolver/risorse circoscritte |
| P5 document lifecycle | sidecar/binding e workflow non concatenati | riuso T167–T173 |
| P6 token | snapshot completi e host procedural | context broker |
| P7 continuity | AgentOps è per checkout; non identità scientifica | workspace/checkpoint |
| P8 strategia/budget | ranking/feedback e ledger già esistono; coordinamento host | planner e ledger mandato |
| P9 runtime | percorsi, sandbox, checkpoint error; causa locale non dimostrata | preflight/recovery; conservare gate |

File nel package memoria-engine/code/caduti_fonti_report/: memoria_cli.py
(nuovo gruppo, medio; review protetta), document_analysis/bibliographic_discovery.py
L234–277,351–465,522–625 (budget, medio-alto), campaign_recovery.py (medio),
bibliographic_router.py e bibliographic_campaign.py L52–143 (adapter bassi),
source_consultation.py L31–73 (medio), workspace_resolver.py L64–92
(binding, medio), memoria_ops_session.py L41–48 e memoria_cli_ops.py L176–205
(solamente confine da preservare), document_analysis/local_corpus.py L784–849
e legacy_ocr_bridge.py L265–307 (bassi), research_import.py,
feedback_search_plan.py, feedback_loop_outcome.py (riuso basso).
AGENTS.md e playbook online contratti operativi da allineare solo dopo
certificazione, non in PR documentale corrente. Governance protetta preservata.
Riferimenti di policy: AGENTS.md L21–39; memoria-bootstrap/planning/agentops-operations.md
L53–66; memoria-bootstrap/docs/playbooks/online-source-research-review.md
L10–77,83–138. Suite mirate: test_cumulative_research, test_campaign_recovery,
test_bibliographic_discovery, test_source_consultation, test_legacy_ocr_bridge,
test_local_corpus, test_local_document_processing_runner, test_research_import,
test_workspace_resolver. Test letti nell'assessment, non eseguiti. Baseline
verificabile tramite percorso + SHA sopra; nessuna nuova attestazione storica.

Alternative, rischi, roadmap e criteri dettagliati nei documenti collegati.
