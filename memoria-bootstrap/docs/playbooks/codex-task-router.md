# Codex task router — AgentOps 2026-12-12

Fonte canonica: `../model-routing-policy.md`. Deterministico: CLI/script;
economy Luna/low; standard Sol/medium; complex Sol/high con blocco dimostrato;
expert Astra/medium; visuale Terra solo se indispensabile.
Verifica `/model`, registra route effettiva e fallback; schema v3.2 invariato.
Default un parent. Delega solo indipendente, read/write set separati.

Per scegliere cosa fare (non quale modello) usare `../current-focus.md`
e la skill roadmap-selector. Non confondere fixture passate con risultato
storico. Prima di scrivere runtime, identificare un gap concreto del launcher.

## AgentOps v2.3
Routing vigente: `memoria-bootstrap/docs/model-routing-policy.md`.
Gli agenti mmr_* esistenti implementano i tier nativi; non aggiungere alias
che rompano il validator. Per task nuovi usare `python memoria-bootstrap/tools/agentops/route.py --task "..."` (preview), poi `--run` dopo verifica /model.
Per avvio roadmap usare `--kind startup`. Vedi runbook `agent-operations-v23.md`.
