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
SQL, moduli Python o accesso raw sostitutivo. Wizard umani fuori Codex.
Per rete/dati reali seguire il contratto unico in
`memoria-bootstrap/docs/playbooks/online-source-research-review.md`
(sezione Mandato di ricerca e budget): scope, autorizzazioni distinte,
catalogo, fallback, ledger e arresti. Nessun bypass di sandbox, permessi,
credenziali, restrizioni della fonte o gate di review.

## Ricerca (modalità ordinaria)
«Prosegui la ricerca storica dalla roadmap. Budget: N richieste esterne»
è il mandato di campagna definito dal playbook online; senza budget o
consenso live valido restare offline. Leggere obiettivo attivo, roadmap e
checkpoint; usare la CLI per ricognizione e selezione delle piste.
L'host sceglie e completa più incrementi scientifici indipendenti entro
lo stesso mandato, privilegiando originali, retrieval, confronti e lacune
ad alto valore rispetto a discovery ripetuta o aggiornamenti di stato.
Un candidato tecnico assente, un singolo errore o una review pendente non
arrestano le altre piste autorizzate. Dopo ogni incremento salvare esito,
provenance, stato dei tentativi, budget e prossimo passo; riprendere dal
checkpoint, non richiedere un nuovo prompt. Arrestare la campagna quando
l'obiettivo è raggiunto, non resta lavoro utile autorizzato, il limite
effettivo impedisce di continuare o serve una decisione non differibile.
Terminata la rete, completare il lavoro offline utile. Nessun refactoring
durante la ricerca; annotare i gap tecnici e proseguire dove possibile.
Per retrieval iniziale, checkpoint cumulativi e prenotazioni CLI seguire
la sezione dedicata nel playbook online.

## Sviluppo
Leggere `memoria-bootstrap/docs/current-next-increment.md` per l'obiettivo
corrente; per task puntuali leggere i soli target e contratti necessari.
`memoria-bootstrap/docs/roadmap/03-research-delivery-roadmap.md` è la roadmap
attiva di prodotto. Il planner JSON precedente è storico, non un dispatcher.
Un obiettivo concreto di sviluppo per sessione; autonomia nei passaggi tecnici
interni, non micro-approvazioni. Me.Mo.Ri.A. è un progetto di ricerca storica,
non una piattaforma AgentOps: ogni incremento tecnico deve rispondere a una
necessità scientifica, operativa o di integrità concretamente riscontrata.
Usare Trunk-Based Development: `main` è la
baseline integrata e viene dichiarata certificata solo dopo i controlli sullo
SHA integrato. Ogni unità di lavoro ha un branch breve e un worktree esclusivo,
con un solo writer. Eseguire il preflight e creare il branch da `origin/main`
aggiornato prima di avviare AgentOps. Durante una sessione AgentOps non cambiare
branch o HEAD e non modificare l'index; chiudere la sessione prima dello staging
e del commit. Usare staging selettivo e Squash and Merge come modalità ordinaria.
Le regole e la procedura di recovery sono in
`memoria-bootstrap/docs/developer-playbook.md`; i limiti tecnici AgentOps sono in
`memoria-bootstrap/planning/agentops-operations.md`.
Riutilizzare CLI e componenti esistenti, test offline positivi e negativi,
diff minimo. Per il recupero AgentOps V2.7 autorizzato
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
Non aprire altri obiettivi di prodotto senza mandato esplicito; gli incrementi
scientifici dello stesso mandato seguono la sezione Ricerca.
Luna/low è il default nativo, nessuna delega o cambio modello automatici.
Non aprire Codex per parsing, test, hash, inventory o altre operazioni deterministiche.
Per lo sviluppo fermarsi a risultato verificabile, decisione umana, blocker
reale o esaurimento risorse; per la ricerca applicare le condizioni sopra.
Nessun retry indiscriminato. Riportare test, esiti e limiti senza chiamare
una fixture risultato storico. Aggiornare solo obiettivo attivo e roadmap se
necessario. Non fare commit/push/merge senza autorizzazione alla pubblicazione;
staging selettivo, mai corpus, dati operativi o segreti. MVP T29-T33 chiuso; OCR T41 e pCloud
T27/T28 sospesi. Nessuna nuova ricerca live deriva dal solo contratto o dalla roadmap.
