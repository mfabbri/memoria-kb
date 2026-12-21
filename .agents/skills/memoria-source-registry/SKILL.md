---
name: memoria-source-registry
description: Gestisce una definizione dichiarativa o un URL pubblico nei limiti del mandato.
---

# Source Registry

Ogni fonte passa dal registry YAML e mantiene separati:

```text
source_profiles
source_strategies
source_result_logic
source_detail_logic
```

La lista risultati può produrre soltanto stati/candidati. `SourceDocument` ed
`EvidenceClaim` possono derivare solo dal dettaglio o da un documento
identificabile. Per nuovi connettori o logica servono fixture e test
deterministici in un
mandato di sviluppo; per URL e dichiarazioni pubbliche circoscritte seguire
il contratto catalogo del playbook online e i controlli esistenti.
Fonti autenticate o dinamiche restano `manual_review` o sessioni
assistite, senza automazione incontrollata.

Per URL pubblici espliciti usare il contratto `sources online consult` nel
playbook online. Il ledger di consultazione non registra documenti o claim.
