---
name: memoria-model-router
description: Economy First v2.5; CLI archivistica, escalation esplicita e budget.
---
# Router AgentOps v2.5
Avvio quotidiano `./memoria-start.ps1`: Luna/low, zero worker. CLI memoria per
operazioni archivistiche, wizard umano fuori Codex; non aggirare la CLI con
Python diretto/SQL/raw data. A blocker di accesso consegna il comando e fermati.
Standard Sol/medium o Expert Astra/medium solo con task e motivo espliciti;
normalmente zero worker, Standard max uno, Expert max due, niente ricorsione.
Non cambiare parent in turno o fare fallback. Contratti e gate immutati.
Applica `memoria-bootstrap/docs/playbooks/agent-operations-v25.md` e limiti
v2.4: output compatti, handoff <=12 righe, no riletture/duplicazioni/audit LLM.
