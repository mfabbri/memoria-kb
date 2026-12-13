---
name: memoria-model-router
description: Seleziona un tier di costo/qualita quando il task richiede LLM o escalation; evita delega rituale.
---
# Routing v3.2 — AgentOps 2026-12-12

Apri solo la tabella in `memoria-bootstrap/docs/model-routing-policy.md`.
Se il lavoro e' deterministico, usa CLI/script senza nuova chiamata LLM.
Economy Luna/low per micro-edit; standard Sol/medium per lavoro sostanziale;
complex Sol/high solo con blocco provato; expert Astra/medium (high motivato)
per trade-off ad alto impatto. Visuale solo quando indispensabile.
Verifica `/model` sul client; non inventare disponibilita' o switch.
Default parent, delega solo indipendente. Registra route reale, fallback e
motivazione. `policy_version: "3.2"` invariato per compatibilita' del planner.
