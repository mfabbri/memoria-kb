---
name: memoria-token-audit
description: Audit automatico esterno v2.5; mai un turno LLM per i token.
---
# Audit usage v2.5
Usare `./memoria-status.ps1` fuori Codex; il launcher v2.5 correla il log della
nuova sessione e conserva report. Non leggere log grezzi nel modello. Sessioni
non v2.5: budget.py/observed.py solo su log espliciti, diagnostica avanzata.
Modello richiesto != osservato; parent/worker separati; no stime di quota/costo.
Copertura mancante/ambigua = unavailable; checkpoint cooperativo, non kill.
