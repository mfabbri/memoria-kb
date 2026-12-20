# Source Access Resilience

## Baseline e intervento

HEAD locale `c699dbcf`. Il working tree conteneva già modifiche non committate
per `sources online consult`, il relativo test e i rapporti della ricerca
precedente. Il comando è stato esteso a un piano con ledger condiviso. La forma
precedente con singolo URL è sostituita da `--plan` e `--ledger`.

Il connettore uniforme conserva la diagnostica prodotta dagli executor di
trasporto aggiornati. Il dettaglio Storia e Memoria usa il fallback esistente
solo per errori di rete o TLS. Le due nuove fonti sono manuali, con quattro
livelli di definizione e nessuna estrazione automatica di claim.

Il piano governa URL, consenso, browser e budget. Il ledger esterno riserva
ogni tentativo prima della richiesta e conserva hash ed esito. Gli arresti
401, 403 e 429 bloccano la fonte. La consultazione non registra SourceDocument,
non acquisisce file nel catalogo e non promuove claim. Le istruzioni e le skill
rimandano al contratto nel playbook.

## Verifiche

58 test mirati superati, compresi fallback, 403, 429, budget, risultati
parziali, registry e connettori. Ruff e `git diff --check` superati.
Il primo controllo del registry ha rilevato un valore di livello non valido,
corretto a `manual_review_only` prima della verifica finale.

La preview CLI ha validato i quattro URL già consultati senza rete e senza
creare il ledger. La precedente consultazione aveva restituito HTTP 200 per
Bassi, Boschi, elenco e Wikisource tramite PowerShell. Non è documentato un
budget residuo per ripetere quelle letture. Nessuna nuova richiesta live è
stata eseguita in questo incremento.

La roadmap mantiene R2/R3 aperti. Il comando di stato non seleziona un task
tecnico eseguibile. Restano le pagine originali, le segnature e la provenienza
del DOCX. La configurazione locale AgentOps risulta valida, con enforcement
esterno e runtime non verificati dalla CLI.
