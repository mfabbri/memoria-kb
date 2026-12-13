# Model routing — contratto planner 3.2

Il contratto del planner resta 3.2. La selezione della slice dichiarata e le
operazioni deterministiche non richiedono un modello. Il launcher ordinario
risolve il task da dati locali prima di ogni eventuale invocazione LLM.
Il runbook operativo unico è `playbooks/agent-operations-v25.md`.

| Tier | Utilizzo | Parent richiesto |
|---|---|---|
| Deterministic | selezione, parsing, hash, test, inventory, validazione | nessun LLM; archivistica via CLI memoria |
| Economy | default per task AI autorizzati | Luna/low, zero worker |
| Standard | task sostanziale esplicito | Sol/medium, max un worker indipendente |
| Expert | decisione architetturale motivata | Astra/medium, max due worker indipendenti |

Default nativo e launcher Luna/low. Il profilo di budget delivery per G8
non cambia modello: 200k input, 40k non cached, 8k output, 20 update, zero worker;
soglie cooperative, non hard cap. Gli altri tier restano esclusivamente opt-in.
Complex/high e Visual restano percorsi avanzati espliciti già configurati. Il parent non cambia nel turno; niente
fallback, delega ricorsiva, duplicazione o escalation per dati/consenso assenti.
Registry, gate di ricerca/review/apply e divieti archivistici di AGENTS invariati.

L'audit esterno osserva input/cached/output, worker, esito e limiti cooperativi.
Nessun hard cap preventivo garantito per le sessioni Codex esplicite; non
convertire token in quota/euro. Risparmio misurato su task comparabili con
artefatto effettivo. Gli snapshot AgentOps v2.3/v2.4 e le policy precedenti
rimangono consultabili nella storia Git, non sono ulteriori istruzioni vigenti.
