---
name: memoria-session
description: Esegue e chiude un task AI concreto entro scope, gate e artefatto atteso.
---
Non avviare sessioni LLM per orientamento deterministico. Per task sostanziale
esplicito definire objective, read/write set, expected_artifact, test e stop;
conservare task_envelope dello schema esistente, non aggiungere enum. Leggere
solo contratti pertinenti, produrre l'artefatto o un blocker specifico. Planner
solo per avvio/chiusura effettivi. Research default; sviluppo su richiesta/gap
riprodotto. Nessuna review, apply, rete o risoluzione di identità implicita.
