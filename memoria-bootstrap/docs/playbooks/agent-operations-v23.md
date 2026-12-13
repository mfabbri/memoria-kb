## Routing esecutivo AgentOps v2.3 (vigente)

Avvio roadmap e coordinamento: GPT-6.2 Sol / medium. Per ogni nuovo lavoro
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

## Launcher
Da root, Python 3.11+: `python memoria-bootstrap/tools/agentops/route.py --task "Trova il file del registry"`.
Preview default, niente rete o scritture. `--run` avvia una sessione interattiva
con model/effort selezionati; non richiede una nuova scelta manuale; verificare i modelli in /model una volta.
`--confirm-model` e' un guard opzionale. `--kind startup|economy|standard|complex|expert|visual|deterministic|auto`
per envelope noto; complex/expert/visual richiedono --reason. Deterministic non invoca Codex: esegue soltanto `git diff --check` o `riepilogo planner` (allowlist); per altre operazioni usare CLI memoria.
Non passare segreti nel prompt. Nessuna autorizzazione di ricerca implicita.
Su Windows, se Codex e' installato via npm, il launcher cerca il JS ufficiale
accanto a codex.cmd e lo avvia con node.exe; altrimenti serve codex.exe.
Log opzionale --receipt-dir fuori dal repo: route richiesta, exit code, tempo,
non prompt o token; modello effettivo non attestato dal solo avvio. Usare
/hooks e /subagents per verifica runtime, usage.py e observed.py su JSONL espliciti.
Confrontare 3-5 task simili, includendo costo del parent e dei worker senza
doppio conteggio; non stimare risparmio senza dati.
Fonti: https://learn.chatgpt.com/docs/agent-configuration/subagents
https://learn.chatgpt.com/docs/developer-commands?surface=cli

## Successore v2.4
Per context management, budget, numero di worker per task e audit esterno
prevale `agent-operations-v24.md`. Route e configurazione invariati.

## Successore v2.5
Avvio quotidiano Economy First: `./memoria-start.ps1`, non route.py startup.
Vedi `agent-operations-v25.md`. Config e route storiche conservate.
