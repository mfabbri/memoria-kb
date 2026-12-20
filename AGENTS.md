# Me.Mo.Ri.A — contratto operativo

## Prodotto e sicurezza
Fonti -> documenti identificabili -> EvidenceClaim -> riconciliazione -> review
umana -> feedback -> nuova ricerca. Una lista risultati non prova fatti; ogni
claim conserva source_document_id, metodo, confidence, provenance e review_status.
Conflitti e alias non si risolvono per somiglianza di nome. Nessuna review
simulata, promozione, pubblicazione o modifica canonica implicita. Dati reali,
segreti, corpus e run fuori Git; Obsidian non è database canonico.
Registry `memoria-sources/registry/camalanca_fonti.yaml` e quattro livelli
(source_profiles, source_strategies, source_result_logic, source_detail_logic).
Operazioni archivistiche solo tramite CLI `memoria` / `./memoria.ps1`, senza
SQL, moduli Python o accesso raw sostitutivo. La consultazione pubblica autorizzata
segue piano e ledger del playbook online. Consultare non autorizza acquisizione,
registrazione o promozione. Wizard umani fuori Codex.
Per rete/dati reali leggere soltanto il contratto pertinente in
`memoria-bootstrap/docs/playbooks/online-source-research-review.md`:
consenso specifico fonte/query/attempt/operazioni/limiti/stop; rispettare diritti,
rate limit, restrizioni e gate del runtime. Eccezione 29 novembre: soltanto
T94-T97 e discovery bibliografica API pubbliche entro piano esplicito, ledger
/cache esterni, non estesa a download ristretti, identità, claim o pubblicazione.
Non aggirare sandbox, permessi, credenziali o connettori limitati.

## Sviluppo
Leggere `memoria-bootstrap/docs/current-next-increment.md` per l'obiettivo
corrente; per task puntuali leggere i soli target e contratti necessari.
`memoria-bootstrap/docs/roadmap/03-research-delivery-roadmap.md` è la roadmap
attiva di prodotto. Il planner JSON precedente è storico, non un dispatcher.
Un obiettivo concreto per sessione; autonomia nei passaggi tecnici interni,
non micro-approvazioni. Riutilizzare CLI e componenti esistenti, test offline
positivi e negativi, diff minimo. Per il recupero AgentOps V2.7 autorizzato
consultare `memoria-bootstrap/planning/agentops-wp27-recovery.md`.
La guida CLI corrente è `memoria-bootstrap/docs/agentops-quickstart.md`.
Per stato e ripresa usare `./memoria.ps1 ops status` e
`./memoria.ps1 ops session resume ID`. Per richieste di architect usare
`ops agents plan/invoke` con envelope delimitato e il tool nativo dell'host
se disponibile. Per la chiusura usare `ops session checkpoint/close` con
summary strutturata fornita dall'host. La chiusura non autorizza modifiche
di policy, codice o configurazione.
Per «Riprendiamo» consulta status e usa `ops session resume` senza ID.
La CLI riusa la sessione pertinente o ne crea una collegata all'ultimo
checkpoint chiuso. Senza checkpoint usa la roadmap corrente.
Per «A che punto siamo?» usa status. Per «Chiudi la sessione» prepara una
summary con evidenze e limiti, poi checkpoint/close per l'ID corrente.
Per «Chiedi all'architetto» delimita il task, usa invoke e passa il handoff
al tool nativo se disponibile. Registra solo evidenza effettivamente osservata.
Non aprire altri obiettivi senza mandato esplicito.
Luna/low è il default nativo, nessuna delega o cambio modello automatici.
Non aprire Codex per parsing, test, hash, inventory o altre operazioni deterministiche.
Fermarsi a risultato verificabile, decisione umana, blocker reale o esaurimento
risorse; nessun retry automatico. Riportare test, esiti e limiti senza chiamare
una fixture risultato storico. Aggiornare solo obiettivo attivo e roadmap se
necessario. Non fare commit/push/merge senza autorizzazione alla pubblicazione;
staging selettivo, mai corpus o segreti. MVP T29-T33 chiuso; OCR T41 e pCloud
T27/T28 sospesi. Nessuna nuova ricerca live deriva da questo contratto.
