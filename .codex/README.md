# Codex — Me.Mo.Ri.A

Avvio Research First: `./memoria-start.ps1`. Risoluzione e preparazione offline
sono deterministiche; nessuna sessione Codex per selezionare il prossimo task.
`./memoria-start.ps1 -Check` verifica il contratto senza scrivere. Per task AI
espliciti usare `-Task`, `-Mode Development` quando pertinente, `-Tier`/`-Reason`
per escalation. `./memoria-status.ps1 -Diagnosis` analizza localmente le ultime
sessioni AI esatte; `-RunId` seleziona la telemetria di un avvio passato.

Unica configurazione nativa `.codex/config.toml`, default Sol/medium per
compatibilità. Il launcher esplicito richiede Luna/low per Economy. Contratto
planner 3.2, agenti, hook, sandbox e permessi invariati. Vedi unico runbook
vigente `memoria-bootstrap/docs/playbooks/agent-operations-v25.md` e policy
`memoria-bootstrap/docs/model-routing-policy.md`. Le versioni v2-v2.4 sono storico,
non istruzioni aggiuntive da interpretare ad ogni avvio.
