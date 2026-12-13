# Codex context budget — AgentOps v2.4

Runbook avvio vigente: `agent-operations-v25.md`; limiti da v2.4. Avvio proporzionale: focus vigente
+ summary una sola volta; poi solo file/locator necessari. Output ordinari
4 KiB, letture 80 righe, `tools/agentops/bounded.py`; eccezioni motivate per
prove, gate e diagnostica. Raggruppare verifiche deterministiche indipendenti.
Mai dump di planner, run, log, corpus o catalogo. Non duplicare parent/worker.
Dopo due tentativi senza progresso fermarsi al gate sicuro. Checkpoint compatto
prima di nuova sessione, senza reset artificiale del budget. Audit e monitor
automatici con `./memoria-start.ps1` e `./memoria-status.ps1`, senza turno LLM. No kill switch, no stime monetarie.
Discovery bibliografica: API/parser, deduplica e ranking deterministico prima
di LLM, budget richieste/byte/retry/deadline. Top-K semantico solo motivato.
Le prove complete restano nel data root; una preview troncata non prova
completezza. Nessun budget elimina provenance o review umana.
