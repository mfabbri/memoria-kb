# Research delivery roadmap — 2026-12-12

## Obiettivo

Trasformare le capacita' post-MVP in risultati storici documentati, revisionabili
ed eventualmente consolidabili. Focus iniziale Purocielo / Ca' di Malanca.
Fonte di priorita' vigente: `../current-focus.md`. I codici R sono workstream
orientativi, non ID tecnici T, non task attivi nel planner.

## Gate comuni

Usare launcher `memoria`; controllare data root e catalogo senza inventare esiti.
Ogni documento: ID, fonte, riferimento, data accesso, original/digest, diritti
quando pertinenti, locator. Metadato o search result non e' evidenza.
Claim unreviewed con source_document_id, metodo, confidence e provenance;
identita' e indipendenza fonti da verificare. Review umana esplicita, conflitti
preservati, verified fact/ProfilePatch solo preview; apply canonico separato.
Non copiare corpus, segreti o run in Git. Fixture ≠ caso reale.

## Sequenza di lavoro

| Workstream | Output e DoD | Stop / limite |
|---|---|---|
| R1 P0 Istoreco | Scelta umana del bersaglio; retrieval citato, candidato solo se pertinente; confronto, receipt e feedback oppure rinvio motivato | Non associare Gerolamo a Dino; non forzare claim; scadenza approval distinta dalla review |
| R2 P0 corpus | 10 documenti nuovi utili come target, inventario/diritti, acquisizione autorizzata, retrieval verificato e locator | Stop a budget, restrizione, duplicato, indisponibilita'; non scaricare senza permesso; OCR sospeso |
| R3 P1 Purocielo | 5 profili selezionati su lacune/varieta'; dossier per ciascuno, fonti indipendenti quando disponibili, review e feedback | Nessuna identificazione per nome; no_results tracciato, non prova di assenza |
| R4 P1 entita' | Relazioni candidate tipizzate tra persone/luoghi/eventi/formazioni/documenti, provenance e divergenze, review | Nessuna creazione/merge canonico implicito |
| R5 P1 workflow | Misurare passaggi, tempo review e attriti del launcher; eliminare solo il gap dominante con test e ritorno al caso | Nessuna GUI o nuovo framework senza decisione |
| R6 P1 governance | Focus breve, summary coerente, KPI osservati e confronto costi per esito | Nessuna riscrittura dello storico; no task fittizi |

R1 e R2 sono prioritari, ma il blocco umano di R1 non impedisce di proporre
una campagna R2 indipendente, da autorizzare. Non avviare automaticamente R2.
R3 usa il corpus disponibile; non attendere una quota arbitraria se gia' utile.

## Campagne bounded

Prima di rete/acquisizione, preparare piano con fonte/strategy, query o elenco
finito di attempt, operazioni ammesse (discovery, probe, download distinti),
request/byte/retry/deadline, regola cache, diritti e stop. Conservare approval
esplicita e ledger esterno. L'approvazione di un piano non sostituisce le
validazioni specifiche richieste dal launcher. Non allargare scope senza
consenso; rispettare rate limit, termini e login umano. L'eccezione API pubbliche
29 novembre resta nel suo perimetro originale. Se il runtime non supporta
l'autorizzazione di campagna, non aggirarlo: usare gate attuali oppure proporre
gap minimo da verificare. Review contenuti, identita' e apply sono separati.

## KPI del primo ciclo (target proposti, non gate automatici)

| Indicatore | Target | Definizione |
|---|---:|---|
| Documenti nuovi utili | 10 | SourceDocument unici, acquisizione reale e retrieval verificato, pertinenti a domanda esplicita |
| Famiglie indipendenti | 3 | Indipendenza documentale valutata; unassessed escluso |
| Profili analizzati | 5 | Dossier con esito, non mera query |
| Claim candidati | 30 | ID unici con provenance e review status; non inventare per quota |
| Decisioni storiche | 15 | Receipt reale, no fixture o approval tecnica |
| Cicli feedback | 5 | Richiesta, piano, esecuzione autorizzata, esito persistito |
| Feedback con nuova evidenza | 2 | Nuovo documento o claim pertinente, non duplicato |
| Promozioni non autorizzate | 0 | Vincolo assoluto, non target negoziabile |

Baseline da rilevare sui cataloghi reali prima del ciclo; unknown/non accessibile
non e' zero. Documentare denominatori, fonti, periodo, run ID; non sommare store
sovrapposti. Riportare target non raggiunti senza inventare evidenza. Allocazione
indicativa: 50% ricerca/acquisizione, 25% analisi/review, 15% sviluppo mirato,
10% governance. Token/tempo per documento utile, claim revisionato e dossier;
costi non misurabili = unavailable. Revisione periodica dei target con utente.

## Development Mode

Solo su richiesta tecnica esplicita o blocker reale riprodotto. Definire
comportamento osservabile, write set, test offline, impatto sul caso, stop.
Conservare T/ID tecnici esistenti; assegnare nuovi ID solo alla selezione effettiva.
Dopo gate, riprendere il caso reale previa autorizzazione; non concatenare
hardening. Backlog ergonomico (restore-index, renderer memoria/feedback) resta
non selezionato finche' un caso ne dimostra la necessita'. OCR/pCloud sospesi.
