# Model routing, token efficiency e audit — v3.2 / AgentOps 2026-12-12

Policy operativa aggiornata; `policy_version: "3.2"` rimane il contratto del
planner/validator, senza migrazione di schema o riscrittura dello storico.
Il routing nativo delega durante la sessione; il launcher seleziona il parent prima dell'avvio.
Verificare `/model` e la versione del client; nomi API != disponibilita' Codex.

| Tier | Quando | Route proposta |
|---|---|---|
| Deterministic | Hash, deduplica, SQL, parsing, test, inventory | CLI/script, nessuna nuova chiamata LLM |
| Economy | Edit meccanici, ricerca per path, docs brevi | GPT-6 Luna / low, se disponibile |
| Standard | Integrazione, dossier e analisi multi-fonte | GPT-6.2 Sol / medium |
| Complex | Debug non risolto, rischio di provenance, regressione | Sol / high, solo con evidenza del blocco |
| Expert | Trade-off multi-repo o contratti ambigui ad alto impatto | GPT-6.2 Astra / medium |
| Visual | Immagini/UI quando il tool ordinario non basta | Terra / medium se disponibile, non OCR libero |

Default nativo Sol/medium invariato per compatibilita'; avvio quotidiano v2.5 Economy Luna/low tramite `./memoria-start.ps1`. Se il tier non e' disponibile,
registrare modello/effort effettivi e motivo; niente fallback silenzioso.
Non alzare effort per compensare documenti mancanti o decisioni umane.
Non cambiare modello in una sessione lunga solo per risparmiare un turno:
valutare costo del nuovo contesto, cache e regressione. Nessun subagent per operazioni minime; delega lavoro indipendente secondo la tabella vigente, con read/write set disgiunti,
output breve e stop esplicito. Read-only nel prompt non e' isolamento tecnico.

## Routing esecutivo AgentOps v2.3 (compatibilita' tecnica; avvio quotidiano superato da v2.5)

Route storica `startup`: GPT-6.2 Sol / medium; avvio v2.5: Luna/low. Per ogni nuovo lavoro
classificare una volta prima di leggere il contesto esteso. Se il task e'
deterministico usare CLI/script direttamente; nessun nuovo agente. Per task
indipendenti e realmente separabili applicare la seguente delega nativa senza
chiedere conferma sul solo routing (non modifica autorizzazioni operative).

| Classe | Agente nativo | Modello / effort |
|---|---|---|
| Economy read-only | mmr_scanner, mmr_docs_reviewer | GPT-6 Luna / low |
| Economy edit circoscritto | mmr_docs_editor | GPT-6 Luna / low |
| Implementation | mmr_implementer | GPT-6.2 Sol / medium |
| Review tecnica indipendente | mmr_test_reviewer | GPT-6.2 Sol / medium |
| Expert | mmr_architect | GPT-6.2 Astra / medium |

Non delegare per una singola lettura/comando: esegui direttamente. Una sola
delega economy per lavoro circoscritto con sufficiente volume; non ripetere
la ricognizione del worker. Al massimo due worker contemporanei; nessuna
delega ricorsiva, un solo writer, handoff compatto con path/ID/gate/stop.
Il parent non cambia modello durante il turno. Per evitare il costo del parent
Sol, avviare un nuovo task tramite `route.py`, che sceglie il modello prima
dell'avvio Codex. Classificazione locale conservativa, senza chiamata LLM;
non equivale a comprensione semantica universale. Task ambiguo -> Sol/medium.
High/Expert/Visual richiedono motivazione e selezione esplicita, senza retry
automatico, fallback silenzioso o escalation per dati/consenso mancanti.
Terra rimane medium per visuale; nessuna riattivazione OCR. Verificare /model.
Il contratto planner resta v3.2: usare solo route ammesse dal validator;
route Sol/high o altre non rappresentabili restano telemetria operativa,
non falsificare il planner. Le decisioni storiche e i permessi non cambiano.

## Contesto e costo per risultato

- Per task puntuale leggere AGENTS e i soli file target. Per task roadmap:
  focus corrente + `python memoria-bootstrap/planning/current-work-summary.py`.
- Cercare path/simbolo/heading prima di leggere; non caricare planner integrale,
  intera roadmap, corpus, log, base64 o immagini inutili. Usare CLI e locator.
- Skills progressive disclosure: descrizione breve, una skill verticale quando
  necessaria; niente duplicazione di policy e prompt. Handoff per path/ID/hash,
  non copie del contenuto. Preferire test mirati con output breve.
- Budget preventivo per task: obiettivo, gate, limite richieste/byte/tempo
  dove applicabile; riesaminare dopo due tentativi senza nuova evidenza.
  Nessun limite token arbitrario che comprometta il gate storico.
- Prima di compaction: checkpoint breve con obiettivo, file, ID artefatti,
  autorizzazioni, decisioni reali, test e blocker. Non salvare segreti o CoT.
- Misurare su task comparabili: modello/effort reali, input/cached/output/
  reasoning token se disponibili, subagent, retry, tempo, esito e review.
  Rapporto per documento utile, claim revisionato o gate funzionale superato.
  Token non equivalgono a euro o quota Codex; assenti = unavailable.

## Codex versus API

`/model` e `/hooks` sono controlli del client, non API. Non aggiungere al TOML
chiavi Responses API o supporre che ogni opzione sia supportata. Gli agenti nativi esistenti sono riutilizzati e verificati dal preflight v2.3.
Per eventuale integrazione Responses API: prefisso stabile nel primo messaggio
`developer`, misurare cache read e input non cached; GPT-6.2 puo' perdere
reasoning items dopo edit del prefisso/cambi modello. TTL e breakpoint solo
se supportati. Non attribuire automaticamente questo comportamento a Codex.

## Fonti OpenAI consultate 2026-12-12

- https://developers.openai.com/api/docs/guides/model-selection
- https://developers.openai.com/api/docs/guides/latest-model
- https://developers.openai.com/api/docs/guides/prompt-caching
- https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex
- https://developers.openai.com/blog/eval-skills

Runbook: `playbooks/agent-operations-v2.md`; helper read-only in
`memoria-bootstrap/tools/agentops/`. Nessuna modifica a hook o permessi.

## AgentOps v2.4 — limiti operativi prevalenti

Restano invariati modello, effort, agenti e schema 3.2. Per costo/contesto
applicare `playbooks/agent-operations-v24.md`: Economy zero worker; Standard
normalmente zero, al massimo uno per task; Expert max due. Soglie osservate
tramite budget.py esterno; warning 80%, checkpoint 100%. Nessuna delega o
verifica ripetuta per il solo rispetto di una tabella. Audit fuori dal LLM.
Limiti morbidi: nessun kill switch; non saltare gate storici o scritture atomiche.

## AgentOps v2.5 — avvio e separazione delle modalita'

Per avvio quotidiano prevale `playbooks/agent-operations-v25.md`: `./memoria-start.ps1`
richiede Luna/low, zero worker; Standard/Expert solo task e motivo espliciti.
CLI `memoria`/`./memoria.ps1` per operazioni archivistiche, wizard umani fuori
Codex; no Python diretto, SQL o raw data come sostituto della CLI. Config nativa,
validator e policy 3.2 invariati. Audit automatico correlato al nuovo avvio.
