---
name: memoria-token-audit
description: Diagnosi esterna dei consumi e telemetria di sessioni AI; nessun turno LLM.
---
`./memoria-status.ps1 -Diagnosis` analizza le ultime tre sessioni AI esatte;
`-RunId` seleziona la telemetria storica. Lo status ordinario separa workflow
corrente e precedente LLM. Non leggere log grezzi nel modello. Prima osservazione
non necessariamente primo prompt; byte tool non sono token. Modello osservato,
parent/worker distinti, copertura mancante = unavailable. Budget cooperativo,
non hard cap; nessuna stima della quota o del costo.
