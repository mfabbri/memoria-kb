---
name: memoria-model-router
description: Routing di task AI espliciti; avvio Research First deterministico senza LLM.
---
Leggere AGENTS.md. L'avvio ordinario risolve i contratti offline, non sceglie un
modello. Per un task AI concreto, il launcher sceglie il parent prima dell'avvio;
Economy Luna/low, Standard/Expert con task e motivazione espliciti. Nessun fallback.
I limiti e l'audit sono nel runbook vigente agent-operations-v25.md. Non ripetere
la selezione, non usare Python/SQL in sostituzione della CLI archivistica.
