# Context budget — contratto operativo

Unico runbook vigente: `agent-operations-v25.md`. L'avvio ordinario è
risolto prima del modello; non caricare planner/roadmap per orientamento.
Per task AI espliciti leggere solo file e locator necessari; output 4 KiB,
letture 80 righe salvo gate motivati. `bounded.py` è helper tecnico, non
isolamento o autorizzazione. Non duplicare parent/worker; stop a blocker,
risultato o checkpoint cooperativo. Audit/diagnosi da terminale, non LLM.
Nessun hard cap preventivo garantito per le sessioni AI, nessuna stima di quota.
Discovery: budget richieste/byte/retry/deadline da verificare prima della rete;
se non imponibile, nessuna esecuzione. Provenance e review non negoziabili.
