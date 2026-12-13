# Research delivery roadmap — 2026-12-12

<!-- memoria-g8-delivery-20261213: begin -->
## G8 / R2b.2 — sviluppo autonomo verso la prima campagna reale

Collaudo locale riportato dall'operatore: proposal_validated_live_blocked,
7 query, 3 fonti, digest f2fd1905fedea5b5026ab3975c734ad3f18168a445aa704942b9f66bef35c839,
9170 byte, 0 invocazioni modello, 0 richieste. Il resume deterministico è
verificato su Windows; G3 costo delle attività AI non è chiuso.
L'utente autorizza una tranche G8 offline con Luna/low fisso, senza micro-task
e cambi modello manuali. Il contratto è nel delivery plan, legato al digest
R2b. Unico obiettivo: CLI campaign-preview/run, riuso trasporti e gate, budget
multi-fonte, ledger/cache/stop, fixture e regressioni. Il gate indipendente
richiede test offline e preview non autorizzata. Se una fonte è incompatibile
con enforcement/diritti, resta bloccata; nessun ampliamento o live implicito.
Non modificare la storia del planner, nessuna nuova attività AgentOps.
Esito tranche 2026-12-13: preview CLI JSON pura implementata (7 query, 3 fonti,
`network_authorized=false`, `execution_ready=false`); il run valida i binding
di approval e si arresta prima della rete e delle scritture se manca enforcement.
Nessuna delle tre route ha ancora enforcement HTTP/byte/deadline dimostrato;
Atlante e Storia e Memoria restano bloccate, e memorie_locali non è abilitata.
I test aggiunti coprono preview e gate negativo, ma non soddisfano il requisito
di trasporto simulato end-to-end, ledger/cache e budget. G8/R2b.2 resta aperto:
serve una tranche tecnica ulteriore e distinta prima di valutare diritti e
autorizzazione live.
<!-- memoria-g8-delivery-20261213: end -->

<!-- memoria-deterministic-resume-20261213: begin -->
## G3/G4 — correzione dell'avvio e piano R2b, 2026-12-13

Terzo avvio generico Luna/low: input 103.391, cached 59.904, non cached
43.487, output 1.067, zero worker, checkpoint, nessun piano concreto.
Somma delle tre sessioni: 185.648 input+output, 85.759 input non cached.
Il monitor è reattivo; il prompt affidava la risoluzione al modello e le
istruzioni attive erano stratificate. Attribuzione quantitativa per componente
ancora non dimostrata; diagnosi locale sui log già prodotti, non nuovi avvii.

Contratto di lavoro dichiarativo `../../planning/research-task-contracts.json`,
resolver e compilatore `workflow.py`: selezione senza AI, verifica input,
output persistito/validato, stop a drift o gate. Prima campagna R2b in
`../../planning/r2b-campaign-plan.json`: sette query finite, tre fonti,
60 tentativi massimi, 10 MiB, 10 candidati, 30 min, zero retry (limiti proposti,
non attestazione di enforcement). Nessuna rete o autorizzazione. I nomi e i
valori del form sono parametri di ricerca, non fatti. Il runner profili espone
source, profile, attempt, limit, ma non un budget HTTP/byte/deadline trasversale;
G8 impedisce live fino a percorso verificato e consenso. Il DoD del piano
proposto non chiude R2 né il feedback R1. Il precedente perimetro R2b resta
storico della proposta; il JSON compilato è il piano operativo da verificare.

G3/G4: percorso automatico corretto senza LLM; validare su Windows. Costo dei
task AI espliciti e limite 10k non cached ancora da collaudare, senza nuove
sessioni di sola ricognizione. Il dispatcher non esegue altri tipi di task
senza contratto verificato. Nessuna nuova feature archivistica o promozione.

### Diagnosi locale dei tre avvii precedenti

| Sessione (più recente prima) | Prima osservazione input/non cached | Dopo prima osservazione input/non cached | Tool output (byte JSONL) | Output prima della 1a osservazione |
|---|---:|---:|---:|---:|
| 1 | 19257 / 19257 | 84134 / 24230 | 15736 | 1 |
| 2 | 19266 / 19266 | 22162 / 3090 | 11094 | 1 |
| 3 | 19261 / 19261 | 19727 / 655 | 1521 | 1 |

Contatori riconciliati con la telemetria originale quando disponibile. La prima
osservazione non equivale necessariamente al primo prompt; i byte dei tool
non sono token. Nessuna attribuzione per singola policy, nessun log in Git.
<!-- memoria-deterministic-resume-20261213: end -->

<!-- memoria-r2-progress-20261213: begin -->
## Stato operativo e baseline — 2026-12-13

**Priorita' vigente: R2b, piano bounded da approvare.** Il commit locale
`9998749` ha consolidato AgentOps v2.5 e la riconciliazione del planner.
L'incremento `r1-istoreco-human-review-20261213` e' completed/passed. Nel run
esterno `istoreco-r1-human-review-20261213` sono presenti le receipt
`receipt-direzione-ospedale.json` e `receipt-attivita-infermeria.json`, entrambe
`accept_candidate`; review complete, hash manifest/claim conformi e promozione
/canonical write false secondo gli output dell'operatore. Documento Istoreco
`bibliography:istoreco_cne:089fef101b4c282b1290`, PDF p. 13 (stampata 7),
offset 44719-44937. Identita' e indipendenza documentale non risolte; nessun
collegamento automatico Gerolamo/Dino Andreoli. Data di assunzione della
direzione e rapporto ospedale/infermeria restano aperti. Il feedback R1 o
rinvio motivato resta da documentare; non ripetere le due review, non riusare
implicitamente l'approvazione Istoreco limitata/scaduta. R2 rimane proposta,
non autorizzata. Non si dichiara completato l'intero workstream R1.

### R2a — inventario preliminare

Ricognizione CLI nel data root locale (P:/Comune/Me.Mo.Ri.a). Catalogo corrente
`database/evidence.sqlite`, 13.291.520 byte; snapshot e backup esclusi dai
conteggi. Intake 8 cartelle, processati 30 cartelle; zero file al solo primo
livello in entrambe le radici. Conteggio SourceDocument unici, copertura
testuale, duplicati e review per fonte: **unknown**, non zero. Le famiglie
seguenti sono dedotte dai nomi delle directory/file; non attestano contenuto,
provenance, stato di registrazione, indipendenza o disponibilita' del testo.

| Materiale gia' individuato | Riscontro preliminare |
|---|---|
| Partigiani d'Italia | Due directory di intake verified; processati presenti |
| Archivi militari tedeschi | RH 26 (4 PDF: 305, 334, 44, 715), RH 20 (2 JPG), German Documents in Russia e RH 20 processati |
| Ca' di Malanca | 3 JPG Lisa Tozzi, DOCX schede caduti, HTML e DOCX locali |
| Pubblicazioni | Working Paper Lemmes PDF; Istoreco da precedente acquisizione |
| Storia e Memoria di Bologna | Dataset Excel nei processati |
| Dossier personali | Andreoli Dino e Balboni William, directory processate |
| Legacy/MVP | CSV caduti Purocielo (45.854 byte), DOCX testuali, fonti online, HTML, profili pilota, scansioni |

Intake `documenti`: 11 file complessivi; altre directory non ispezionate in
profondita'. Non duplicare acquisizioni e non contare materiale gia' posseduto
nel target di 10 nuovi documenti R2. Priorita' al testo disponibile, OCR sospeso.
R2a e' concluso come orientamento preliminare, non come inventario archivistico
completo o nuovo incremento formalmente selezionato nel planner.

### R2b — proposta campagna discovery-only, non autorizzata

Obiettivo: individuare documenti pertinenti a Purocielo, Ca' di Malanca,
luoghi/eventi, vittime e formazioni, con URL/ID, fonte, query, pertinenza,
provenance, condizioni di accesso e acquisizione. Registry da verificare
localmente prima dell'esecuzione:

| Source ID | Scopo proposto | Limiti noti dal registry |
|---|---|---|
| `memorie_locali` | Resistenza Mappe: luoghi ed eventi | Pubblico manuale; automazione limitata; no estrazione massiva |
| `atlante_stragi` | Eventi, vittime, riferimenti archivistici/bibliografici | Ricerca avanzata; automazione limitata; no estrazione massiva |
| `storia_memoria_bo` | Schede personali e formazioni; evitare duplicati | Playwright; automazione limitata; no estrazione massiva |

Perimetro proposto: massimo 5 ricerche/fonte (15), 60 tentativi HTTP complessivi
inclusi retry, 10 documenti candidati, 30 minuti. Prima fase solo discovery,
nessun download integrale, OCR o modifica canonica. Prima del consenso:
definire query finite, byte budget, regole cache/retry/deadline/stop, diritti,
ledger e output esterno, verificare gate e strategy esistenti. Se i limiti
non sono imponibili, ridurre lo scope o usare un percorso manuale esplicito;
non aggirare i gate. Non presumere tre famiglie indipendenti da tre portali.
Eventuale secondo ciclo Ravenna e Forli'-Cesena, pubblicazioni digitalizzate,
da censire e approvare separatamente. R2c acquisizione autorizzata e R2d
retrieval/pertinenza sono separati; target R2: 10 nuovi SourceDocument utili,
non quota obbligatoria. Nessuna autorizzazione di rete derivante da questo testo.

### R5/R6 — backlog di gap misurati (non selezionato)

| ID | Gap ed evidenza | Trattamento / criterio di accettazione |
|---|---|---|
| G1 | Nessun inventario generale SourceDocument trovato nella CLI esaminata; listing superficiale richiede molti passi | R5: inventario read-only, ID unici per fonte/tipo/review, disponibilita' testo, duplicati distinti, unknown esplicito; report persistibile. Verificare capacita' esistenti prima di implementare |
| G2 | `--data-root` non forza locale; pCloud listfolder 2095 | Workaround sessione: `MEMORIA_WORKSPACE_PROVIDER=local`. In futuro scelta provider esplicita, fail-closed, test offline, nessuna rete implicita; pCloud sospeso |
| G3 | Due startup Luna Low: input non cached 19.916/22.356 vs 10.000, 81.190 token complessivi, zero worker, nessuna nuova evidenza | Misurare e ridurre contesto iniziale e costo per risultato; non alzare soglie per mascherare il problema. Checkpoint cooperativo, non hard limit |
| G4 | Codex ha suggerito help generico e inizialmente path errato/attesa di review gia' effettuata | CLI deterministica fuori AI; comandi esatti, path/receipt verificati, operatore solo per decisione/consenso; verifiche idempotenti |
| G5 | Planner R1 rimasto blocked dopo review CLI, poi riallineato manualmente | Riconciliazione esplicita review-planner, storico e receipt preservati, nessuna chiusura automatica del workstream o promozione |
| G6 | Sandbox WindowsApps pwsh WinError 5; PowerShell portabile PASS | Workaround PATH temporaneo committato; preflight esterno non attesta accesso interno al P:. Verificare prerequisito portabile solo se necessario, non indebolire sandbox |
| G7 | Sette runtime AgentOps inizialmente ignorati, poi versionati; untracked logs/secure/tmp/backup | Eccezione Git mirata gia' corretta. Staging selettivo sempre; valutare ignore mirati senza leggere segreti o cancellare corpus |
| G8 | Budget trasversale e condizioni di acquisizione delle tre fonti R2 non attestati | Verifica al piano R2b; gate espliciti, nessuna rete senza consenso/controllo adeguato; niente connettori preventivi |

Nessun gap selezionato come task tecnico automatico; R5/R6 solo per attrito
misurato e blocker reale o richiesta esplicita. AgentOps v2.5 routing e monitor
verificati (exact_user_marker, Luna Low); avvio corretto provato con PATH
portabile temporaneo, non rieseguito end-to-end dopo il commit. Nessun nuovo
hardening. Le operazioni CLI di R2a non hanno usato Codex. Evidenze di questa
sezione: output CLI, Git, receipt e controlli riportati dall'operatore nella
sessione del 13 dicembre; ChatGPT non ha letto direttamente il data root.
<!-- memoria-r2-progress-20261213: end -->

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
