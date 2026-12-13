---
name: memoria-session
description: Apre o chiude lavori sostanziali con envelope minimo e distingue ricerca reale da sviluppo tecnico.
---
# Session envelope — 2026-12-12

Task puntuali/read-only non richiedono planner. Per lavoro roadmap: AGENTS,
focus vigente, summary; solo contratti pertinenti.

```yaml
operating_mode: research | development
objective: risultato verificabile
repositories: []
read_set: []
write_set: []
authorization_scope: non concessa dal template
expected_artifact: ""
test_command: ""
stop_conditions: []
```

`operating_mode` e' una scelta operativa, non un nuovo enum nel planner.
Usa il suo task_envelope.mode esistente (es. feature-slice) secondo schema.
Research default; se sviluppo richiesta tecnica o gap riprodotto, fixture/test
e ritorno al caso. Route/delega on demand, planner solo se stato persistente cambia.
Stop prima di review simulata, apply canonico, risoluzione conflitti, pubblicazione,
credenziali o rete fuori scope. OCR T41 sospeso; T42 storico, nessuna estensione.
Chiudi con esito, provenance, test, blocker e autorizzazioni reali.
