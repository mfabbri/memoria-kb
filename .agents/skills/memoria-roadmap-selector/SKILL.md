---
name: memoria-roadmap-selector
description: Verifica il lavoro Research First risolto deterministicamente dal planner.
---
Il launcher ordinario seleziona un contratto offline da planner e research plan.
Non delegare la selezione a un LLM, non proporre sempre R1, non scegliere task da
snapshot storici. Se contratto assente o stato incoerente, segnalare blocker.
Un candidato non è un task autorizzato; non aprire rete, review o apply. Per
consultazione manuale usare focus vigente e summary compatta del planner.
