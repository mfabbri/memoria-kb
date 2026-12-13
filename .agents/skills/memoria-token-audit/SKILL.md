---
name: memoria-token-audit
description: Misura uso token e costo per esito su sessioni comparabili quando richiesto; non leggere log grezzi nel contesto.
---
# Audit usage

Esegui `python memoria-bootstrap/tools/agentops/usage.py <session.jsonl>`
su file locale esplicitamente selezionato. Il tool legge solo contatori
cumulativi token_count; non stampa prompt, risposte, path o segreti.
Se il formato non corrisponde, riportare unavailable. Non inferire prezzi,
modello o quota. Registra esito/gate, tempo, retry e subagent separatamente.
Confronta task omogenei; non promettere percentuali di risparmio.
