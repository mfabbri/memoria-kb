# AGENTS.md — Me.Mo.Ri.A, Research First

## Contratto archivistico (sempre)
Fonti -> documenti identificabili -> EvidenceClaim -> riconciliazione -> review
umana -> feedback -> ricerca. Una lista risultati non prova fatti. Claim con
source_document_id, metodo, confidence, provenance e review_status; identità,
alias e conflitti non si risolvono per somiglianza di nome. Nessuna review
simulata, promozione, pubblicazione o modifica canonica implicita. Dati reali,
segreti, corpus e run fuori Git. Registry `memoria-sources/registry/camalanca_fonti.yaml`
e quattro livelli dichiarativi; solo dettaglio/documento può produrre claim.
Operazioni archivistiche solo con CLI `memoria` / `./memoria.ps1`; niente SQL,
Python interno o accesso raw come sostituto. Wizard umano fuori Codex.

## Avvio e selezione
`./memoria-start.ps1` risolve deterministicamente il lavoro dichiarato e i gate.
Non aprire Codex per orientamento, inventory, hash, parsing, test o audit.
Un obiettivo di sviluppo offline già autorizzato nel delivery plan può essere
eseguito fino al gate finale in un solo run Luna/low; niente conferme per ogni
slice interna. Test e validazione esterni, nessuna autorizzazione live implicita.
Research First default; sviluppo solo su richiesta o gap riprodotto. Task
esplicito: leggere soltanto file target e contratti necessari. Non ripetere
selezione/ricognizione già risolta. Se serve la roadmap, leggere il blocco
vigente di `memoria-bootstrap/docs/current-focus.md` e la summary del planner,
non lo storico integrale. Se stato/gate incoerenti: stop con blocker verificabile.
Planner scritto solo all'avvio o chiusura effettivi con storico preservato;
nessuna selezione automatica di task successivi. T29-T33 chiusi, T41 e T27/T28
sospesi. Fixture non equivalgono a evidenze reali.

## Consenso e sicurezza
Per rete/dati reali: `memoria-bootstrap/docs/playbooks/online-source-research-review.md`.
Consenso specifico fonte/query/attempt/operazioni/budget/stop; rispettare gate
runtime, diritti, rate limit e login umano. Eccezione 29 novembre: soltanto
T94-T97 e discovery bibliografica API pubbliche entro piano esplicito, ledger e
cache esterni; non estendere a download ristretti, identità, claim o pubblicazione.
Nessun cambio di sandbox, permessi, credenziali o fallback per superare blocchi.

## LLM solo per task concreto
Unico runbook vigente: `memoria-bootstrap/docs/playbooks/agent-operations-v25.md`.
Default fisso Luna/low, zero worker; `-Task` solo per eccezioni. Standard Sol/medium
max uno e Expert Astra/medium max due solo con task e motivazione espliciti.
Nessun cambio parent, fallback o ricorsione. Policy planner 3.2 invariata;
route e modello osservati, non inferiti. Output ordinario 4 KiB, letture 80 righe
salvo gate motivati, niente riletture/duplicazione. Checkpoint cooperativo, non
hard limit. Monitor e diagnosi fuori LLM; mai caricare log grezzi. Se manca
accesso CLI, stop e indica comando esatto. Concludere con artefatto validabile,
esito/test, provenance, autorizzazioni e blocker; non solo proposta generica.
