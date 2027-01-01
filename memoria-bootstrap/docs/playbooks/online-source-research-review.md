# Ricerca online e review candidate da CLI

## Percorso ordinario con RCP e host LLM

Per le campagne RCP, Codex interpreta il mandato dell'operatore e conserva il
testo originale esatto nel file di contratto esterno al repository. La
struttura v1 include `authorization_ref` come SHA-256 del testo, obiettivo,
entità, modalità e predecessore di continuazione, budget esplicito, source ID
del registry, permessi per fonte, restrizioni, risultati attesi e condizioni
di stop. Un'interpretazione incerta del budget o delle operazioni non abilita
la rete.

Avviare il ciclo con `memoria research run --host-mandate-json <contratto>`.
Il motore restituisce `EVALUATION_REQUIRED` con digest del contesto, stato
persistito, budget, piste, azioni, capability autorizzate e schema della
risposta. Codex legge ogni richiesta e invia una sola risposta aggiornata con
`--evaluation-response-json`; dopo ogni incremento usa il contesto restituito
dal motore, senza riutilizzare digest o ipotesi precedenti. Il runner RCP
valida la proposta e gestisce dispatcher, prenotazione, ledger, persistenza,
checkpoint e resume. Non affiancare un ledger di budget dell'host e non
invocare runner di ricerca direttamente per una campagna RCP.

Forma dei passaggi, con file e identificativi del workspace autorizzato:

```powershell
memoria research run --host-mandate-json $mandate --database $state --source-registry $registry
memoria research run --host-mandate-json $mandate --database $state --source-registry $registry `
  --campaign-id $campaign --evaluation-response-json $response
```

L'host legge e consulta soltanto con azioni del ciclo (`capability` uguale al
`runner`); la richiesta le descrive in `action_payloads`:

| Runner | Payload | Esito leggibile in `previous_increment` |
|---|---|---|
| `local-corpus-research` | `goal`, `variants` (0..4), `limit` (1..20) | hit con `document_id`, `page_id` e testo |
| `local-corpus-read` | `document_id`, facoltativi `page_id`, `offset`, `limit` (1..5), `char_offset` | testo delle pagine, in ordine; costo 0 |
| `rcp-public-consult` | `source_id`, `url`, facoltativo `pdf_terms` | testo e link ammessi; 1 richiesta |
| `rcp-source-search` | `source_id`, `fields` | candidati `unreviewed` di una ricerca nominativa; 1 richiesta |
| `local-claim-propose` | `claims` (1..8): `profile_id`, `field`, `value`, `document_id`, `page_id`, `quote`, facoltativa `note` | claim verificati `unreviewed`, non ancora nello store; costo 0 |

La ricerca nominativa richiede il permesso `search` per la fonte, che deve essere
abilitata e dichiarare `rcp_search` nel registry: campi che l'host può compilare,
di cui almeno uno di nome, percorsi dei risultati e frasi di assenza. Oggi solo
`partigiani_italia` (`cognome`, `nome`, `nome_batt`, `luogo`, `formazione`). Un
tentativo, una richiesta: nessun login, scheda di dettaglio, cache, documento o
claim. Senza risultati e senza frase di assenza l'esito è `failed`
(`unrecognized_result_page`), mai «non trovato». Due schede con lo stesso nome
restano due candidati. La pagina catturata sta in `risultati/runs/rcp-search/`.
Provato sul sito reale il 1 gennaio 2027 con due richieste: `total_results` viene
dal contatore del portale; si leggono solo le prime 20 schede, in ordine
alfabetico, senza paginazione. Che cosa filtri `luogo` non è verificato.

La consultazione richiede permesso `consult` e `public_consultation` nel
registry: non registra documenti né claim e non mette la pista in attesa di
review. Invia una sola richiesta. Un URL già tentato nella campagna non viene
rinviato né riaddebitato: torna l'esito registrato. Dopo un 401, 403 o 429 la
fonte resta ferma per la campagna.
Una fonte può dichiarare in `public_consultation` l'elemento della pagina che
contiene il testo (`content_element_id`): la consultazione tiene quello, prima
del taglio, e mette per primi i suoi link; `content_cleaning` riporta regola e
caratteri tolti. Se l'elemento manca o non è chiuso resta la pagina intera
(`applied: false`). Prima di aggiungere una regola confrontare testo tenuto e
tolto su pagine catturate. Oggi solo `ci_portano_via`.
Il testo è tagliato a 16.000 caratteri; la cattura completa resta in
`risultati/runs/rcp-consult/`. Leggere non equivale a verificare: le
trascrizioni non riviste restano tali.

La richiesta porta in `recorded_evidence` i claim candidati già presenti
nell'Evidence Store collegato al workspace, per ID esatto di profilo e campo:
valore, `review_status`, decisione di review se registrata, fonte, documento,
frase e `context` (nota o testo circostante registrato col claim, non una frase
verificata; nella vista compatta si omette dopo le frasi, con `context_omitted`). Non c'è abbinamento per nome: arrivano tutti i profili, l'host giudica la
pertinenza e non fonde omonimi. `differing_values` segnala stringhe diverse, anche
solo di formato; la divergenza si stabilisce leggendole. Una decisione di review
accompagna solo la versione rivista; decisioni discordi compaiono tutte in
`review_decisions`. Ogni claim porta `confidence` ed `extraction_method`.
`skipped_record_count` conta i claim illeggibili;
`unapplied_review_record_count` i record di review in formato precedente, che non
vengono collegati né interpretati. Nella vista compatta (`--max-request-chars`)
arriva un `index` di tutti i profili (ID, numero di claim, campi, divergenze,
stati), senza valori; se i profili sono troppi l'indice si accorcia
(`index_reduced`, `omitted_index_count`). Per leggerne uno ripetere il comando senza risposta
aggiungendo `--recorded-profile ID`, un solo profilo per chiamata (due ID diversi
bloccano il comando). Con `--recorded-field NAME`, ripetibile e con nomi esatti,
arrivano solo quei campi (`unrequested_field_count` dice quanti restano fuori): se manca spazio spariscono le frasi una alla volta
(`quote_omitted`), poi i campi senza divergenze e per ultimi quelli divergenti
(`omitted_fields`); `required_chars` indica un limite con cui entrano tutti i campi. Va usato così
com'è: con un limite più alto la vista può elencare più azioni passate e tagliare
di nuovo dei campi, sempre dichiarandoli con un nuovo `required_chars`. Un ID
sconosciuto blocca il comando prima del ciclo. L'attribuzione di un claim a un
profilo non è verificata. Il blocco non entra nel `context_sha256`.

Per un host con contesto piccolo aggiungere `--max-request-chars N` (N = 12000
proposto, da verificare sul modello): l'output diventa JSON compatto entro N
caratteri. È una vista derivata: checkpoint, digest e regole non cambiano, e
senza l'opzione l'output resta completo. Restano `document_id`, `page_id`,
metodo, confidence, qualità OCR e `review_status`, con il riferimento
archivistico una volta per documento in `sources` e il nome del file della
pagina in `page_file`; spariscono coordinate di layout, percorsi
e hash. Il testo arriva a finestre: `next_char_offset` si continua con
`local-corpus-read` o, per il web, ripetendo la consultazione con `char_offset`
(`link_offset` per i link), senza nuova richiesta. Ciò che non entra è
dichiarato (`omitted_hits`, `omitted_actions`, `omitted`). Sotto il minimo
l'output è `BLOCKED` con `request_budget_too_small`: l'incremento già eseguito
resta salvato, ripetere il comando senza risposta con un N maggiore.

Il primo output fornisce l'`evaluation_request`; la risposta dell'host conserva
il suo `context_sha256` come `base_context_sha256`. Dopo il secondo comando,
usare soltanto la nuova richiesta e il nuovo digest restituiti dal RCP. Un
risultato `BLOCKED` o `STALE` non autorizza il retry del vecchio payload: il
motore non ha eseguito la transizione e l'host deve leggere lo stato corrente.

`previous_increment` porta gli esiti dell'ultimo checkpoint. `earlier_outcomes`
riassume quelli precedenti della stessa campagna: pista, azione, runner, stato e
riferimenti (`refs`), senza i testi. Nella vista compatta i tagli sono dichiarati
(`omitted_refs`, `omitted_earlier_outcomes`). La valutazione `stop` usa entrambi.

Una pista resta `awaiting_review` solo per un documento da revisionare (acquisito
o letto). Ricerche bibliografiche e consultazioni non aprono l'attesa: i loro
risultati restano `unreviewed` e non provano fatti.

Dopo la review umana la pista si riapre con
`memoria research track-review --campaign-id ID --track-id ID` (anteprima;
`--apply` scrive). Serve, per ogni documento della pista, una decisione su ogni
claim registrato, importata con la sua receipt e successiva all'inizio
dell'attesa: una review precedente non vale. La pista torna `open`, mai chiusa.
Un documento senza claim, o un'attesa senza documento, resta bloccata.

### Claim proposti dall'host

`local-claim-propose` accetta un claim solo se la frase è nella pagina
dell'indice (possono differire solo spazi e a capo), il testo indicizzato e
l'originale hanno l'hash registrato e `profile_id` è un ID esatto già noto. Per
una persona, un luogo o un evento non registrato il claim porta invece
`new_entity` (`kind`, `name` come scritto nella pagina): la CLI assegna un ID
`<kind>:provisional:<hash>` da documento e nome, quindi lo stesso nome in un
altro documento non è considerato la stessa entità, e un ID provvisorio vale
solo per il documento in cui è nato. Nessuna fusione è automatica. Un
solo claim rifiutato rifiuta l'azione, senza creare nulla. ID, fonte, metodo,
confidence (0,5 convenzionale se la pagina non ha punteggio) e `unreviewed` li
assegna la CLI; `context` dice che il testo non è rivisto. La verifica prova che
il testo esiste, non che sostenga il valore. L'OCR non rivisto è ammesso, con
l'avviso nel claim: la verifica sull'originale spetta alla review. Ogni
decisione deve restare riconducibile alla sorgente: il claim conserva pagina,
file originale, testo indicizzato e i due hash. Dopo un'azione riuscita la pista è
`awaiting_review`, quindi si propone a fine lettura.

Una pagina web entra in questo percorso con `rcp-public-document-acquire`
(`source_id`, `url`, `title`; 1 richiesta), che la registra e la indicizza:
richiede nel mandato il permesso `document_acquisition` e una fonte abilitata
con `document_registration`. La pista va in attesa, ma accetta ancora
`local-corpus-read` e `local-claim-propose`, le sole azioni senza rete ammesse
in attesa. Una pagina solo consultata (`consult`) non è un documento e non
sostiene claim.

`memoria research track-claims --campaign-id ID --track-id ID` mostra i claim e
il file per la review; con `--apply --expected-payload-hash HASH` li importa
come `unreviewed`. Il documento è agganciato solo per ID esatto o per file
identico (SHA-256 dell'originale); se manca, `--apply` lo registra con l'ID del
corpus; con più registrazioni dello stesso file il claim è rifiutato. Poi:
`review claims-preview` sullo store, `claims-wizard` (umano),
`consolidate research-import --receipt`, `research track-review`. Importare
prima di aprire la preview: una scrittura nello store a review in corso la
invalida. `track-review` attende solo i claim proposti, salvo che il documento
sia stato anche letto per intero con `local-evidence-document`.

Le `resource_refs` e `evidence_refs` di una valutazione finale devono essere
riferimenti tipizzati e risolvibili negli esiti persistiti della stessa pista
e del contesto corrente: per esempio `action:<id>`, `url:<URL esatto>`,
`record:<id>`, `candidate:<id>` o `source-document:<id>`. Una motivazione
dell'host non è prova. `resolved` richiede un esito persistito riuscito con un
record, candidato, risorsa o documento; `exhausted` richiede un'azione
persistita `NO_RESULT`; `blocked` richiede un'azione persistita con stato di
blocco o errore. Una proposta non verificabile è respinta senza cambiare lo
stato scientifico e il ciclo restituisce il contesto autorevole corrente.

Una risposta `suspend` include `suspension_reason_code`:
`human_review_pending`, `external_blocker` oppure `host_uncertainty`. I primi
due codici sono accettati soltanto quando il contesto RCP mostra lo stato
corrispondente. Con `host_uncertainty` la motivazione resta una nota non
verificata; il report operativo espone stati, ID, risultati e contatori
persistiti dal RCP e non presenta quella nota come fatto. Non dichiarare una
review pendente, un candidato o un'acquisizione sulla sola parola dell'host.

Per il percorso RCP il ledger del mandato e i checkpoint della CLI sono la
contabilità autorevole; i ledger nativi dei runner restano separati e legati
alle rispettive receipt. Le procedure con rendiconto esterno e dispatch
manuale descritte più avanti valgono per campagne legacy/non-RCP. Il budget
scientifico reale resta quello esplicitamente autorizzato nel nuovo mandato;
questa procedura non autorizza una campagna né nuove richieste.

## Mandato di ricerca e budget (contratto operativo vigente)

Il ciclo di ricerca definito in AGENTS.md usa questo contratto come unica
fonte delle regole di rete, acquisizione e budget. Le sezioni datate sono
storico o istruzioni dei singoli comandi; non richiedono micro-consensi
aggiuntivi per operazioni già comprese in un mandato valido.

- Il prompt «Prosegui la ricerca storica dalla roadmap. Budget: N richieste
  esterne» (N intero positivo) autorizza una nuova campagna delimitata
  dall'obiettivo storico attivo: discovery, query mirate, letture pubbliche
  anonime e acquisizione di copie pubbliche di cui sia documentato il diritto
  di download/conservazione, fuori Git. Fonti: cataloghi, archivi, biblioteche,
  istituti e altre risorse pubbliche pertinenti, entro le policy della fonte.
  Non autorizza login, sessioni private, prestiti, paywall, scraping massivo,
  bypass, pubblicazione, risoluzione di identità o scritture canoniche.
  Un limite più restrittivo esplicito dell'utente o del runtime prevale.
- Derivare e registrare prima del dispatch un piano per ciascun comando:
  riferimento al mandato, obiettivo, fonte/URL/query/attempt esatti,
  operazioni, diritto di accesso/acquisizione, limite, output e stop.
  Il riferimento è il consenso reale di campagna, non un'autorizzazione
  inventata. Nuove piste nello stesso perimetro non richiedono un sì per
  ogni query. Un consenso puntuale precedente non viene ampliato per analogia.
  Se si supera il perimetro, o un workflow richiede un approval specifico
  (ad esempio acquisizione bibliografica nel catalogo o apply), richiederlo
  separatamente; non fabbricare receipt o impostare approved per eludere gate.
- Catalogo fonti: prima riusare i source_id e le policy già dichiarate.
  Per un nuovo URL pubblico pertinente consentito dalla campagna, documentare
  provenienza/diritti e aggiungere solo l'URL HTTPS esatto a
  public_consultation.exact_urls, mantenendo le limitazioni esistenti.
  Per una fonte realmente nuova, usare una dichiarazione manual_only
  circoscritta a URL esatti, solo se schema e controlli esistenti lo accettano;
  non abilitare ricerca automatica, nuovi prefissi, login o trasporti per
  aggirare restrizioni. Validare YAML, policy, piano preview e test mirati
  senza modificare codice o test. Conservare il diff revisionabile e
  distinguerlo dalla registrazione di un SourceDocument. Se manca un
  percorso valido, trattare la fonte come pista e proseguire altrove.
  La suite vigente contiene anche un controllo dell'insieme dei source_id
  con public_consultation: un nuovo ID che lo rompe non è un semplice URL.
  Il runner consult legge il registry della checkout; non presume un
  parametro di registry alternativo. Non sovrascrivere cambi locali altrui.
- CLI First: usare discovery read-only per orientarsi, poi runner CLI
  appropriato e piano effettivamente delimitato. Per errore strumentale,
  cambiare trasporto soltanto secondo le capability e policy applicabili.
  Un errore di validazione locale non è una risposta HTTP. Un diniego,
  autenticazione, rate limit o stop esplicito blocca la fonte anche tra
  piani e canali. Non ripetere tentativi conclusi senza nuova condizione
  documentata. Se la CLI non offre acquisizione pubblica dell'originale
  (es. limite dimensionale), una singola acquisizione esterna è ammessa
  solo se indipendentemente consentita dal mandato e dalla policy della
  fonte, con TLS verificato, URL esatto, nessun bypass di diniego o gate
  e conteggio verificabile entro il budget. Un flag browser_fallback falso
  non autorizza il browser automatizzato di consultazione come ripiego.
  Trattarla come trasporto di
  acquisizione, non come sostituzione del catalogo, della CLI o dei gate.
  Conservare originale, URL, timestamp, hash, tipo/esito e receipt nel
  data root; usare poi i workflow CLI locali di preview e retrieval
  compatibili. Se non è possibile rispettare questi vincoli, cambiare pista.
  Ricerca web nativa non è il motore ordinario; nessun fallback opaco
  con numero di richieste non delimitabile.
- Per campagne legacy/non-RCP il budget è globale per campagna, non per comando
  né per fonte. L'host conserva un rendiconto esterno unico con ID, mandato, limite totale,
  sub-run/piani e ledger, tentativi riservati/consumati, residuo, stop
  per fonte e prossimo passo. I ledger nativi restano immutabili e
  separati per piano: un nuovo piano ha un ledger distinto, collegato
  al rendiconto. Prima di ogni dispatch riservare il massimo costo
  verificabile (incluse richieste secondarie, metadata, retry/redirect
  ammessi e fallback); non superare il residuo. Riconciliare i contatori
  osservati, liberando solo riserve certamente non inviate. Se un comando
  non ha limite/contatore affidabile, usarlo solo se è dimostrabile un
  massimo conservativo; altrimenti non eseguirlo. Tentativi interrotti o
  incerti restano addebitati; preview locale, letture offline e cache
  verificate non consumano rete. Non azzerare il budget alla ripresa o
  dopo un errore, non riusare un ledger con piano modificato. Questo è
  limite applicato dal ledger ai runner CLI delimitati. Le operazioni esterne
  alla CLI restano a carico del rendiconto dell'host.

### Retrieval e ledger cumulativo CLI

I passaggi di ledger cumulativo legacy sotto questa intestazione non si
applicano alle campagne avviate con `--host-mandate-json`: per quelle campagne
il mandato RCP è il ledger autorevole e il contesto successivo espone gli esiti
persistiti.

### Discovery locale obbligatoria

Nel percorso RCP l'host propone il retrieval locale autorizzato quando il
workspace fornisce un indice legato al mandato. I comandi manuali seguenti
restano il percorso legacy e non sostituiscono il dispatch del RCP.

Prima di pianificare nuove piste bibliografiche o richieste online, aggiornare
l'indice derivato con `corpus index --root <data-root> --index <indice>`.
Usare `corpus research --index <indice> --database <evidence.sqlite>
--query "<obiettivo>" --query "<variante>" --campaign <id-mandato>`.
Ripetere le query con varianti motivate da date, luoghi, grafie e lingua.
Esaminare pagine, qualità, provenienza e record già presenti. Un risultato
senza provenienza verificata resta diagnostico. Un esito vuoto vale solo per
la copertura dichiarata. Nessun risultato genera claim automaticamente.
`corpus inventory --index <indice>` mostra la copertura paginata.
`corpus index --root <data-root> --index <indice> --rebuild` ricostruisce
l'indice. I passaggi multipagina conservano gli offset nell'artefatto originale.
Il campo `evidence_memory.records` indica gli identificativi e gli stati dei
record già collegati al documento, da consultare prima della riconciliazione.
I checkpoint successivi dello stesso mandato conservano anche le versioni precedenti.

Nel ciclo RCP l'host può proporre `local-corpus-research` con payload rigoroso
`{"goal":"...","variants":["..."],"limit":10}`. `goal` è obbligatorio;
`variants` è una lista di massimo quattro stringhe; `limit` è facoltativo e va
da 1 a 20 (default 10). Sono accettati solo questi campi, con un eventuale
`index_fingerprint` SHA-256 per fissare l'inventario atteso. Il mandato deve
autorizzare il runner e fissare `memory.local_corpus_index` e
`memory.workspace_root`; la configurazione campagna lega gli stessi valori e
`memory.database` all'Evidence Store del workspace. Il runner usa l'indice
esistente senza rete né scritture canoniche, addebita costo esterno zero e
salva un checkpoint separato per azione. I risultati e la provenance tornano
nel contesto RCP successivo. Risultato vuoto, indice indisponibile e errore
operativo restano esiti distinti; il resume verifica fingerprint e digest
prima di restituire risultati già persistiti.

Il mandato `config.memory.local_corpus_index` indica l'indice. Il dispatch
governato richiede un checkpoint locale aggiornato per lo stesso mandato e
lo stesso Evidence Store. Un'eccezione motivata deve essere registrata nel
mandato come `local_discovery_exception`. Una scansione parziale non soddisfa
il gate. L'indice e i checkpoint restano fuori Git e separati dall'Evidence Store.

## Ciclo RCP con Codex host

L'operatore fornisce obiettivo, budget e fonti autorizzate; non deve indicare
runner, identificativi di pista o passaggi CLI. Al primo ciclo il host usa il
contesto RCP e, se il workspace lo consente, controlla prima corpus locale ed
Evidence Store. Distingue documenti, record collegati, claim e stati di review;
non tratta hit o OCR non revisionato come fatto storico.

Il host formula nuove piste solo quando una lacuna emerge dalle evidenze o da un
risultato. `track_proposals` contiene domanda, lacune, priorità, motivazione e
riferimenti osservati; dopo la registrazione legge il nuovo contesto prima di
proporre azioni sulla pista. Le azioni che dipendono da un'acquisizione o da una
modifica dell'indice vanno in cicli separati: dopo ogni mutazione il host
recupera il contesto e il fingerprint correnti. Un contesto stale è un blocker,
non un motivo per ripresentare la vecchia proposta.

Un risultato vuoto, una fonte limitata o una review pendente non arrestano le
altre piste utili autorizzate. Per un blocker reversibile il host usa
`decision: suspend` con motivazione; una chiamata successiva riprende lo stesso
mandato e budget dal checkpoint. Un'azione riuscita non chiude la pista, che
resta `open` per azioni successive: la chiude solo la valutazione finale
accettata. `decision: stop` è terminale: richiede una
valutazione per ogni pista, con stato `resolved`, `exhausted` o `blocked`,
motivazione, risorse considerate e riferimenti probatori. Non usare stop mentre
una pista attende review o restano azioni attive. Il motore persiste la
valutazione, ma la qualità scientifica delle esclusioni resta verificabile dal
transcript, dal ledger e dalle ricevute; il host non autocertifica un claim.

Un workspace ha un solo ledger di ricerca, quello del suo collegamento:
`bibliography campaign` e l'inizializzazione del ledger rifiutano di crearne un
altro dentro il workspace. Le nuove campagne vanno nel ledger collegato; i
ledger già esistenti restano utilizzabili e i ledger nativi dei runner non
cambiano.

Prima del dispatch usare `consolidate research-retrieve` per gli ID esatti
dei profili o delle identità disponibili. Il comando
`bibliography campaign` registra il mandato nel ledger esistente. Nel campo
`config.memory` indicare database, profiles_index e tracks, mappa delle piste
agli ID canonici. Per eventi e luoghi usare anche la mappa entities dagli ID
ai file JSON-LD. Il comando `bibliography campaign-memory` recupera la
memoria, conserva record e provenienza per pista e ne registra il digest.
Ripeterlo dopo il consolidamento aggiorna il checkpoint mantenendo le versioni.

Il mandato conserva max_requests, allowed_sources, allowed_runners e le
autorizzazioni iniziali. `bibliography campaign-extend` aggiunge un
tentativo e il payload del runner per una pista già registrata. La CLI
verifica il perimetro del mandato. I runner live ricevono
`--campaign-ledger`, `--campaign-id` e `--campaign-attempt`. La riserva
atomica addebita il massimo del runner prima dell'esecuzione. Un tentativo
interrotto resta addebitato. Il ledger nativo resta disponibile per l'audit.
SBN riserva inizializzazione, ricerca, un present per record e chiusura.
I runner senza limite affidabile restano esclusi dal ciclo live.

Per documenti già registrati, `consolidate research-import
--source-associations` prepara una preview con ID, ambito, motivazione e
digest dell'osservazione locale. Il profilo canonico si valida con
`--profiles-index`. L'apply richiede il digest della preview autorizzata.
`research-retrieve` espone le associazioni in associated_sources, distinte
da claim e relazioni. La registrazione di una pista documentale non
costituisce una verifica storica.
- La consultazione testuale non equivale ad acquisizione integrale o
  registrazione. Conservare candidati e copie autorizzate con provenance,
  edizione, locator e hash; usare preview, retrieval e confronti CLI
  dando priorità ai documenti già acquisiti. OCR puntuale locale solo
  attraverso capacità disponibili e autorizzate, con revisione delle
  letture; non riaprire T41. Fermare claim/registrazione/apply se manca
  il relativo gate, non l'intera ricerca. Nessun wizard umano simulato.
  Concludere con evidenze e limiti, piste esaurite/aperte, budget e
  prossimo passo; riferirsi al checkpoint Agent Operations per la ripresa.

### Recupero delle review già firmate

Le decisioni umane stanno nelle ricevute del wizard; lo store delle prove le
conosce solo dopo l'import. Per documenti già nello store:

`consolidate research-import --database STORE --receipt RICEVUTA [--receipt ...]
--run-id ID --output-json PREVIEW`

senza `--reconciliation` né `--document-preview`. L'apply ripete il comando con
`--apply --expected-payload-hash` preso dalla preview autorizzata.

Il comando ripete i controlli della preview di review (claim, coda rigenerata,
file collegati) sullo stesso catalogo, poi confronta ogni documento con lo store.
Ammette solo che il catalogo sia cresciuto: l'hash dell'intero database scritto
nella ricevuta cambia a ogni scrittura. La preview elenca:

- `documents_without_content_verification`: pagine online senza cattura;
- `documents_without_identity_comparison`: code senza titolo e URL, dove si
  confronta solo la fonte;
- `needs_more_evidence_without_note`: note vuote di wizard precedenti;
- `claims_with_multiple_decisions`: più review dello stesso claim nell'invio,
  conservate tutte.

`document_content_verified` dice che il file concorda con il record attuale dello
store: la ricevuta non ha l'hash del documento visto allora. Non prova che la
pagina di origine sia invariata.

Con ricevuta, claim, catalogo o documento mancante o diverso il comando rifiuta
l'intero invio: importare prima di rimuovere i file di origine. Non ricostruire i file mancanti e non modificare le ricevute. L'import
non promuove e non cancella nulla: file e ledger di origine restano.

### Confronto di una copia con lo store

Prima di proporre la rimozione di una copia:

`database compare --database STORE --candidate COPIA`

Non modifica i database; su file in modalità WAL SQLite può creare accanto i
suoi file di servizio. `CONTAINED` significa che ogni riga della copia è anche nello store,
identica; `NOT_CONTAINED` elenca per tabella righe mancanti e diverse. Il
confronto riguarda le righe, non gli indici né i file citati dai record, e non
autorizza da solo la rimozione.

## Consultazione pubblica circoscritta per flussi legacy/non-RCP

La consultazione di URL pubblici esplicitamente autorizzati restituisce testo
e diagnostica. Acquisizione, registrazione di SourceDocument e promozione di
claim restano operazioni distinte con i propri gate. Una pagina consultata
rimane da revisionare. Non avviare ricerche automatiche tramite fonti
`manual_only`.

Preparare un piano JSON esterno al repository con riferimento al consenso
effettivo, URL esatti, fonti e budget. Per esempio, con valori da sostituire
con quelli autorizzati

```json
{
  "authorization": "riferimento-al-consenso",
  "max_requests": 2,
  "allow_browser": false,
  "items": [
    {"source_id": "ci_portano_via", "url": "<URL HTTPS autorizzato>"}
  ]
}
```

```powershell
./memoria.ps1 sources online consult --plan $plan --ledger $ledger
./memoria.ps1 sources online consult --plan $plan --ledger $ledger --execute
```

Il primo comando valida senza rete. Il ledger deve essere esterno al repository
e condiviso per tutti i tentativi dello stesso piano; il rendiconto di campagna
collega i ledger dei diversi piani secondo il contratto sopra. Ogni richiesta viene riservata prima del
dispatch. Un piano modificato non può riusare il ledger. Un tentativo
interrotto resta consumato. Un lock residuo richiede verifica manuale.
Il risultato JSON contiene il testo consultato e il suo hash, mentre il ledger
conserva esiti e hash senza il testo. Gestire l'output fuori da Git.

Il trasporto HTTPS verifica TLS e non segue redirect. Il trasporto esplicito
`curl` è disponibile soltanto se la fonte dichiara `curl_transport: true`;
non è un retry automatico di HTTP. Il runner limita le risposte a 2 MB,
estrae testo PDF (non OCR) e non conserva il file originale. Il browser
Playwright restituisce HTML, non i byte del PDF; non usarlo come downloader.
Il browser Playwright
esistente può essere usato soltanto quando il piano e la fonte lo consentono,
dopo un errore di rete o TLS e con budget residuo. Non sono ammessi login,
risorse secondarie o aggiramenti. HTTP 401, 403 e 429 interrompono la fonte.
Un esito host `tool_error` indica un errore dello strumento senza risposta HTTP
e consente il passaggio a HTTP sul medesimo URL. Diniego, autenticazione,
rate limit e arresto esplicito impediscono il passaggio. Il chiamante deve
riportare l'esito reale e il consenso applicabile.

La roadmap ordina attività tecniche e gate. L'assenza di un candidato tecnico
non dimostra l'esaurimento delle piste storiche. Verificare separatamente il
mandato e il budget di ricerca.

## Confronto di trascrizioni con richiesta esplicita

Usare `memoria review claims-reconcile --input <request.json> --source-documents-db <catalog> --output-dir <dir>`.
La richiesta contiene `profile_ids` esatti e almeno due `inputs`. Ogni input
indica `claims_json`, l'eventuale `quote_verification` e, se necessario,
`transcription_comparisons` con `claim_id`, `transcription_document_id` e
`transcription_receipt`. Per una cattura distinta specificare anche `capture`
con `source_report`, `profile_id` e `source_document_id`. La preview conserva
provenienza e hash. L'identità resta da verificare.

## Tentativi HTTP e German Docs

Le ricerche bibliografiche per titolo riservano ogni tentativo HTTP nel ledger
prima del dispatch, inclusi i retry consentiti. Il budget `max_requests` conta
anche i tentativi di trasporto. Le diagnostiche di eccezione omettono i dettagli
potenzialmente sensibili.

`memoria sources german-docs-research` supporta `--inventory` o
`--collection-term`, `--term` ripetibile, `--catalog-only`, `--max-pages` e
`--start-page`. Specificare un output esterno al repository e `--execute`
solo per il perimetro pubblico autorizzato. Titoli ambigui e pagine non
selezionate non costituiscono evidenza storica validata.

## Ricerca offline in più cataloghi salvati — 2026-12-05

`memoria bibliography route` accetta `catalog_paths` per interrogare
snapshot discovery già raccolti. La richiesta mantiene i percorsi espliciti.

```json
{
  "mode": "external_catalog",
  "query": "variante del titolo",
  "catalog_paths": [
    "P:/.../prima-campagna/catalog.json",
    "P:/.../seconda-campagna/catalog.json"
  ]
}
```

```powershell
memoria bibliography route --input <richiesta.json>
```

Il singolo `catalog_path` resta supportato. Selezionare una sola forma
di input. Liste vuote, percorsi ripetuti o mancanti e snapshot con digest
incoerente vengono rifiutati. I cataloghi sono gli snapshot discovery JSON
generati dai consumer esistenti, con preview, assets e snapshot_sha256.
I report grezzi SBN richiedono un distinto percorso di normalizzazione.

La query cerca per sottostringa, ignorando maiuscole e minuscole, nel titolo
principale e nelle asserzioni di titolo associate allo stesso edition_id.
Ogni risultato conserva `matched_titles`, con valore e asserzioni
originali, `holdings`, con fonte, record, URL e istituzione, e
`metadata_conflicts`. Le asserzioni conservano metodo, confidence
e review status presenti nello snapshot. Gli snapshot legacy privi di
asserzioni restituiscono il titolo principale con `assertions: []`.

`catalogs` elenca gli snapshot consultati, anche quelli senza risultati.
Ogni risultato conserva in `snapshot` percorso assoluto, SHA-256 dei byte
letti e digest del contenuto. I risultati restano distinti per snapshot
consultato, nell'ordine dei percorsi indicati. Un edition_id uguale in
snapshot diversi conserva risultati distinti. Le copie e le divergenze
restano disponibili per la valutazione umana.

Anche `bibliography catalog-query` espone `matches` e `snapshot`,
preservando la lista `editions` già supportata.
La ricerca `external_catalog` è offline. Lo stato dei risultati è
`unreviewed`, con `claim_eligible=false` e `acquired=false`.
Il modo `hybrid` mantiene gli ulteriori gate di autorizzazione live.

## Ricerca autonoma per titolo — 2026-12-05

`memoria bibliography google-books-search` e
`memoria bibliography archive-title-search` accettano titoli espliciti.
La configurazione JSON contiene `authorized: true`, `source_id`
(`google_books` o `internet_archive`), `titles` con uno fino a cinque
titoli distinti e `max_requests` da numero di titoli fino a sette.
Internet Archive accetta anche `max_metadata_requests` da zero a due.
Le letture di metadata consumano lo stesso budget totale delle ricerche.
Titoli per fixture, esempio di configurazione Google Books

```json
{
  "authorized": true,
  "source_id": "google_books",
  "titles": ["Titolo sintetico"],
  "max_requests": 1
}
```

```powershell
memoria bibliography google-books-search --input <config.json> --run-dir <run-esterno>
memoria bibliography archive-title-search --input <config-archive.json> --run-dir <altro-run-esterno>
```

Il runner usa endpoint, trasporto e normalizzazione dei connettori esistenti.
Ogni ricerca restituisce fino a cinque candidati. Internet Archive legge i
metadata solo per corrispondenze normalizzate del titolo, entro il limite
esplicito. `title-search.sqlite` conserva configurazione immutabile,
richieste prenotate prima del dispatch, cache e hash delle risposte.
`title-search-report.json` conserva query, timestamp, esiti e candidati.
Una ripresa riverifica gli hash della cache e riusa anche gli errori salvati.
Un 429 arresta tutte le richieste successive di quel run, comprese le
letture di metadata Archive. L'arresto rimane efficace alla ripresa.
Il CLI restituisce exit
code 2 per esito incompleto. I comandi di follow-up da edizioni Open Library
mantengono il proprio contratto.

Il lock esclusivo rifiuta avvii concorrenti. Dopo arresto forzato del processo,
verificare che il processo sia terminato prima di rimuovere il solo
`.title-search.lock` del run. Le richieste prenotate prive di esito restano
`interrupted` e vengono conservate alla ripresa.
Le disponibilità dichiarate dal provider restano da verificare.
Titoli, file elencati e accessInfo mantengono stato `unreviewed`,
`claim_eligible=false` e `full_text_verified=false`.
Un documento consultabile segue poi il percorso acquisizione, citazione e review.

Il trasporto HTTP condiviso usa un `SSLContext` applicativo TLS client con
certificati di sistema, verifica del certificato e hostname attive. I runner
possono impostare `max_429_retries` (0 o 1, default 0) e
`max_retry_after_seconds` (default 300, massimo 3600). Il retry è limitato a
GET/HEAD, avviene solo se il 429 include un `Retry-After` valido entro il
limite e non si applica ai POST o alla ripresa di run già registrati. I report
distinguono errore TLS locale, errore TLS remoto, rete, HTTP 429, altri errori
HTTP e risposta non valida. `no_results` si registra solo dopo una risposta
riuscita con zero risultati. La diagnostica conserva fase e stack sintetico
sanificato senza query URL, credenziali o identificativi del dispositivo.

## Percorso operativo consolidato — 2026-12-04

Partire da domanda storica e soggetto espliciti, selezionati dall'host nel
mandato di ricerca. Su un documento
bibliografico gia acquisito e registrato il percorso disponibile e il seguente.
Per dati reali conservare input e output nel data root esterno.

1. Usare retrieve-matches e read-pdf-pages per individuare e leggere un passaggio
   pertinente. Conservare receipt di acquisizione, citazione e locator.
2. Usare citation-packet per verificare originale, indice, catalogo e offset.
3. Preparare soggetto per ID esatto, nome, campo, valore e confidence nella
   proposta di citation-prepare. Il launcher conserva la proposta e produce
   un candidato unreviewed con preview. La corrispondenza letterale controlla
   i termini dichiarati; pertinenza e identita richiedono review umana.
4. Con altri candidati pertinenti usare claims-reconcile. Conservare i set
   separati, selezionare profile_ids esatti e indicare le diagnostiche delle
   citazioni disponibili. same_value e different_values sono esiti lessicali.
   L indipendenza delle fonti mantiene il proprio gate.
5. Aprire claims-preview con --reconciliation sul set scelto, poi claims-wizard
   dal manifest v1.5. Il terminale mostra le altre osservazioni e ricontrolla
   gli input alla conferma. La decisione riguarda il candidato e conserva
   il contesto del confronto nella receipt.
6. Da una needs_more_evidence motivata usare feedback actions con claim ID e
   fonti candidate espliciti. L azione conserva il confronto nel JSON e resta
   offline con execution_allowed=false. Il seguito richiede i gate di piano
   e autorizzazione applicabili alla ricerca prevista.

Gli schemi degli input e i comandi completi sono nelle sezioni seguenti.
Le prove del percorso citazione-confronto-feedback di questa sessione usano
fixture sintetiche. Il seguito reale Istoreco su Gerolamo Andreoli è descritto
più avanti; receipt formale e qualificazione editoriale restano aperte.
I reviewer fixture e le
receipt di test sono conservati nelle directory ignorate indicate dalle note.

Per riusare l autorizzazione di acquisizione del dossier reale, consultare
dossier-list/dossier-show con l indice del run istoreco-dossier-catalog-20261204.
I consumer possono selezionare istoreco-cne-pdf-2020 per asset_id esatto e
verificano nuovamente archivio, decisione e scadenza. La gestione di copie
trasportate passa da decision-archive-check e decision-archive-restore.

Il parere dell architetto conclude la milestone archivi e consultazione e
porta la priorita sul ciclo dei claim. L automazione ripristino-indice resta
backlog ergonomico. Il prossimo candidato tecnico da verificare riguarda la
visibilita di candidate_reconciliation nelle viste di memoria e nel Markdown
del feedback. Il JSON conserva le osservazioni; i renderer attuali mostrano
campi selezionati della decisione. Questa verifica resta da selezionare.

## Confronto di candidati bibliografici e di altre fonti — 2026-12-04

`memoria review claims-reconcile` prepara un confronto preview-only da almeno
due input CandidateEvidenceClaimSet e soggetti scelti per ID esatto. Mantiene
gli input separati e riusa i controlli della review, inclusi quelli della
proposta bibliografica. Per dati reali conservare input e output nel data root
esterno. I percorsi nella richiesta devono essere assoluti.

```json
{
  "profile_ids": ["person:fixture:mario-1"],
  "inputs": [
    {"claims_json": "P:/.../bibliographic/candidate_evidence_claims.json"},
    {
      "claims_json": "P:/.../source-report/candidate_evidence_claims.json",
      "quote_verification": "P:/.../source-report/quote-verification.json"
    }
  ]
}
```

```powershell
memoria review claims-reconcile --input <request.json> --source-documents-db <catalog.sqlite> --output-dir <nuovo-run>
```

Ogni input viene verificato tramite la review esistente. Vengono ricontrollate
le referenze SourceReport presenti e le diagnostiche quote_verification
opzionali. Il candidato bibliografico conserva la rigenerazione dalla proposta
e dal packet acquisito. Il confronto verifica presenza dei documenti nel
catalogo, attribuzione della fonte e coerenza degli ID soggetto dichiarati.
La presenza nel catalogo conserva il proprio significato di controllo documentale.
I contenuti e la pertinenza delle asserzioni restano da revisionare.

Gli output sono reconciliation-request.json, copia byte-exact della richiesta,
claim-reconciliation.json e claim-reconciliation.md. La richiesta di lavoro
originaria puo essere rimossa dopo la preparazione. I set candidati, i report
e gli input delle citazioni restano necessari per la riverifica. Retry identici
riusano gli artifact e input diversi richiedono una nuova destinazione.

I gruppi usano esclusivamente coppie profile_id/campo. Gli esiti lessicali sono
single_candidate, same_value e different_values. Vengono conservate tutte le
osservazioni con quote, metodo, confidence e provenienza originali. Una copia
identica dello stesso claim conserva i riferimenti ai due input e conta come
una osservazione. Claim ID uguali con contenuti differenti vengono rifiutati.
L indipendenza delle fonti resta unassessed, l identita unreviewed e i flag di
promozione e scrittura canonica false. La confidence resta quella dei singoli
candidati. Le differenze di valore restano disponibili per la valutazione umana.

Per presentare il confronto mentre si revisiona un input selezionato usare
claims-preview con il nuovo riferimento.

```powershell
memoria review claims-preview --claims-json <input-selezionato.json> --source-documents-db <catalog.sqlite> --reconciliation <run>/claim-reconciliation.json --output-dir <nuova-preview>
memoria review claims-wizard --manifest <nuova-preview>/candidate_claim_review_manifest.json --output <nuova-receipt.json>
```

Ogni claim selezionato deve appartenere al relativo input del confronto.
`--claim-id` permette di limitare la review ai claim scelti. Restano disponibili
quote_verification, confronti con trascrizioni e citazioni esplicite. Il manifest
v1.5 lega il confronto tramite path e hash e il wizard mostra evidenze e valori
degli altri candidati dello stesso gruppo. I manifest v1.1-v1.4 conservano il
loro percorso. La riapertura e la conferma rigenerano il confronto dagli input.
Modifiche ai candidati, report, testi delle diagnostiche o citazioni bloccano
la review. La receipt conserva candidate_reconciliation con entrambe le
osservazioni e il riferimento alla preview.

Il feedback esistente da una needs_more_evidence motivata conserva questo
contesto nella decisione collegata. I test verificano concordanze lessicali,
divergenze, omonimi distinti, duplicati e manomissioni su fixture. E verificata
anche una sessione del launcher in terminale con reviewer fixture e decisione
di test needs_more_evidence. Il feedback contiene una azione offline con due
osservazioni conservate ed execution_allowed=false, catalogo byte-identico.
Percorsi della fixture in `.tmp-tests/reconciliation-launcher-demo.json`, fuori
da Git. Il seguito reale Istoreco su Gerolamo Andreoli mantiene la conferma
in chat e la receipt formale ancora da creare.

## Dalla citazione a un nuovo candidato esplicito — 2026-12-04

`memoria review citation-prepare` prepara un nuovo claim candidato da una
proposta esplicita collegata a una citazione di un documento acquisito e
registrato. Richiede il catalogo esistente e una sola citazione per proposta.
Per dati reali conservare output, ricevuta di acquisizione, originale e indice
nel data root esterno. Sul caso Istoreco il bersaglio scelto è Gerolamo
Andreoli e Case Cattalini, come documentato nel seguito del 5 dicembre.

```powershell
memoria review citation-prepare --input <proposal.json> --source-documents-db <catalog.sqlite> --output-dir <nuovo-run-persistente>
```

La proposta seguente illustra la fixture sintetica usata nei test. Receipt e
offset vanno scelti tramite retrieval e citation-packet sul documento selezionato.

```json
{
  "subject_id": "person:fixture:mario-1",
  "subject_name": "Mario Rossi",
  "field": "birth.date",
  "value": "12 maggio 1920",
  "confidence": 0.5,
  "citation_selection": {
    "items": [{
      "receipt_path": "<run-acquisizione>/acquisition-receipt.json",
      "start": 20,
      "end": 55,
      "expected_quote": "Mario Rossi nato il 12 maggio 1920."
    }]
  }
}
```

Nome e valore devono comparire letteralmente nella citazione, con confini di
parola. Soggetto, campo e valore sono dichiarati dalla proposta. La confidence
numerica finita fra 0 e 1 conserva il metodo explicit_request. E disponibile
normalized_value opzionale, proposto esplicitamente. La corrispondenza letterale
controlla i termini dichiarati. Pertinenza dell asserzione, equivalenze e identita
richiedono la review umana. ID di soggetti distinti producono ID claim distinti
anche per nomi uguali. Il collegamento al soggetto resta unreviewed.

Il launcher riusa citation-packet per controllare originale, indice, catalogo,
citazione e pagina/sezione, e EvidenceClaim per la rappresentazione comune.
Conserva una copia byte-exact della proposta in citation-request.json. Il set
candidate_evidence_claims.json lega questa copia, il packet, locator, hash
originale, source_document_id e metodo explicit_bibliographic_citation_proposal.
La proposta originaria di lavoro puo essere rimossa dopo la preparazione.
Il documento acquisito e le sue evidenze restano necessari per la riverifica.

L output include citation-selection.json e review/ con manifest, coda e Markdown
del percorso claims-preview esistente. Tutti gli artifact restano preview-only,
unreviewed e con scritture canoniche e promozione disabilitate. Il retry su input
identico conserva i file; proposta diversa richiede una nuova destinazione.
Una preparazione parziale dei file di proposta/candidati puo essere completata.
Una preview di review interrotta con artifact incompleti richiede un nuovo output.

```powershell
memoria review claims-wizard --manifest <run>/review/candidate_claim_review_manifest.json --output <nuova-receipt.json>
```

Il wizard richiede un terminale interattivo. La preview e il wizard rigenerano
il candidato dalla copia hash-bound della proposta e dalla citazione acquisita.
La conferma ricontrolla gli input. Modifiche della proposta, del candidato,
dell originale, dell indice o della selezione bloccano il percorso. Il nuovo
set puo essere usato anche con claims-preview ordinario, che conserva questi
controlli. Il packet citato viene mostrato nella coda e nella review.

Una decisione needs_more_evidence confermata con nota puo alimentare il feedback
esistente tramite claim ID e fonti candidate espliciti.

```powershell
memoria feedback actions --claim-review-receipt <receipt.json> --claim-id <claim-id> --suggested-source <source-id> --output-json <actions.json>
```

La verifica del 4 dicembre usa solo fixture sintetiche. Due gate del launcher
confermano che claims-build richiede un report e claims-preview un set di
candidati. Un test dell estrattore esistente conserva il gate claim_eligible.
Il nuovo raccordo riusa i contratti della review e del feedback. Verificata anche
una sessione del launcher in terminale con reviewer fixture, decisione di test
needs_more_evidence e una sola azione offline con execution_allowed=false.
Artifact di test nella directory ignorata indicata da
`.tmp-tests/citation-launcher-demo.json`. La review storica reale resta aperta.

## Dossier conservati selezionabili per asset_id — 2026-12-04

Registrare esplicitamente gli archivi di lavoro verificati in un indice SQLite
dedicato nel data root esterno. Il launcher ricalcola il dossier e controlla
ricevuta, inventario e binding prima di registrare percorso e digest archivio,
asset_id, fonte, titolo e metadati della decisione.

```powershell
memoria bibliography dossier-register --decision-receipt <decision-archive.json> --dossier-catalog <dossiers.sqlite>
memoria bibliography dossier-list --dossier-catalog <dossiers.sqlite>
memoria bibliography dossier-list --dossier-catalog <dossiers.sqlite> --asset-id <asset-id-esatto>
memoria bibliography dossier-show --dossier-catalog <dossiers.sqlite> --asset-id <asset-id-esatto>
```

La prima registrazione crea l indice dedicato. Il retry sullo stesso archivio
restituisce already_registered e conserva i byte dell indice. Registrazioni
concorrenti dello stesso digest convergono su una voce. Un database esistente
con tabelle di altro dominio viene rifiutato. Le letture aprono l indice in
modalita read-only e un indice mancante produce errore.

L elenco restituisce metadati `registered_snapshot` e disponibilita del
percorso. `envelope_matches` indica corrispondenza del digest dell envelope
con quello registrato. `missing`, `changed` e `unreadable_or_invalid` segnalano
problemi del riferimento. Il dettaglio rilegge l archivio completo e verifica
anche gli input. Mostra decisione, nota, revisore dichiarato, scadenza, domande
di review e gli eventuali record indipendenti. Conserva stato unreviewed,
claim_eligible=false e source_document_id nullo.

Se piu archivi hanno lo stesso asset_id, il dettaglio e i consumer richiedono
una scelta esplicita tramite `--archive-sha256 <digest-da-dossier-list>`.
Il confronto di asset_id e esatto. Alias e somiglianze di nome richiedono i
propri gate del dominio. La selezione verifica nuovamente archivio e metadati
prima di passare il percorso ai consumer esistenti.

```powershell
memoria bibliography review-preflight --dossier-catalog <dossiers.sqlite> --asset-id <asset-id-esatto>
memoria bibliography acquire-pdf --dossier-catalog <dossiers.sqlite> --asset-id <asset-id-esatto> --database <catalog.sqlite> --run-dir <run-acquisizione>
```

`--asset-id`, `--decision-receipt` e `--input` sono selezioni mutuamente
esclusive. Nei consumer, `--dossier-catalog` e `--archive-sha256` richiedono
`--asset-id`. Il risultato espone `dossier_selection` con percorso e digest
verificati. Rinvii e scadenze mantengono i propri blocchi. La preview conserva
il catalogo probatorio e l acquisizione richiede `--apply` esplicito.
E possibile aggiungere `--restore-dir` alla selezione per asset_id per creare
una nuova copia persistente dell archivio selezionato. Dopo lo spostamento di
un archivio, ripristinarlo e registrare il nuovo archivio di lavoro. Le voci
pregresse restano visibili con la propria disponibilita.

### Consultazione reale Istoreco verificata

Il 4 dicembre 2026 l indice dedicato e i report sono stati conservati nel run
`P:\Comune\Me.Mo.Ri.a\risultati\runs\istoreco-dossier-catalog-20261204\`.
`dossiers.sqlite` contiene una voce per `istoreco-cne-pdf-2020`, riferita al
solo archivio ripristinato nel run `istoreco-archive-restore-20261204/restored/`.
`registration.json`, `list.json`, `detail.json` e `preflight.json` conservano
gli esiti dei quattro comandi. Il preflight selezionato tramite asset_id e
ready_for_preview con applied=false. Il dettaglio espone quattro domande di
review e il confronto SBN pregresso. Verificati gli hash dell indice e del
wrapper prima/dopo le operazioni di lettura. La decisione originale conserva
la scadenza del 13 dicembre e la review dei contenuti resta aperta.

## Riapertura di archivi trasportati — 2026-12-04

Copiare l intera directory dell archivio, includendo `original-decision.json`,
`decision-archive.json` e `inputs/`. I percorsi registrati possono indicare un
data root precedente. Il launcher verifica la copia presente accanto al file
selezionato e ne prepara una nuova copia di lavoro persistente.

```powershell
memoria bibliography decision-archive-check --decision-receipt <copia>/decision-archive.json
memoria bibliography decision-archive-restore --decision-receipt <copia>/decision-archive.json --run-dir <nuova-directory-persistente>
memoria bibliography review-preflight --decision-receipt <nuova-directory-persistente>/decision-archive.json
```

Il check restituisce `storage_verified` dopo controllo di envelope, ricevuta,
inventario, manifest e hash di tutti gli input presenti nel pacchetto. Verifica
che le dipendenze dichiarate siano contenute nell inventario, inclusi draft,
PDF, snapshot, record indipendenti e input SBN. Usa esclusivamente la copia
trasportata. Riferimenti esterni, percorsi che escono dalla directory, file
mancanti e hash diversi vengono rifiutati.

Il ripristino copia gli input, riscrive i percorsi nel manifest e nel draft,
ricalcola inventario e handoff e verifica il binding alla decisione originaria
prima di pubblicare il nuovo `decision-archive.json`. Conserva i byte della
ricevuta originale e i riferimenti di provenance. Il risultato `verified`
espone anche `restored_from_archive_sha256`, digest dell archivio trasportato.
Il ripristino funziona anche con le directory originarie rimosse e puo essere
ripetuto dopo ulteriori trasporti dell archivio gia ripristinato.

Una destinazione completa per lo stesso digest viene verificata e riusata.
Una destinazione incompleta o associata a un altro archivio viene rifiutata.
Per riprovare un ripristino interrotto scegliere una nuova directory.

Preflight e acquisizione offrono anche il ripristino esplicito integrato.

```powershell
memoria bibliography review-preflight --decision-receipt <copia>/decision-archive.json --restore-dir <nuova-directory-persistente>
memoria bibliography acquire-pdf --decision-receipt <copia>/decision-archive.json --restore-dir <nuova-directory-persistente> --database <catalog.sqlite> --run-dir <run-acquisizione>
```

`--restore-dir` richiede `--decision-receipt`. Il risultato include `restoration`
con il percorso dell archivio di lavoro. Nei comandi successivi quel percorso
puo essere passato direttamente a `--decision-receipt`. La directory persistente
di ripristino viene creata anche in preview se richiesta con `--restore-dir`.
La registrazione del documento richiede sempre `--apply` esplicito. Decisione,
nota, revisore, scadenza e approval_id originari sono verificati e conservati.
Rinvii e autorizzazioni scadute mantengono i rispettivi blocchi.

I test verificano spostamenti di directory su Windows e rimozione delle origini
su fixture sintetiche. Gli archivi di lavoro usano percorsi assoluti e richiedono
un nuovo ripristino dopo uno spostamento. Il trasporto tra sistemi operativi con
sintassi dei percorsi diversa resta da verificare. Per chiamate JSON ai comandi
check e restore usare `{"decision_receipt_path":"<copia>/decision-archive.json"}`
con `--input`; restore richiede anche `--run-dir`.

### Ripristino reale Istoreco verificato

Il 4 dicembre 2026 il run esterno
`P:\Comune\Me.Mo.Ri.a\risultati\runs\istoreco-archive-restore-20261204\`
ha conservato la copia trasportata in `transport/` e quella di lavoro in
`restored/`. `package-check.json` riporta storage_verified su 9 input,
`restore-report.json` verified e `preflight.json` ready_for_preview con
applied=false. Usare `restored/decision-archive.json` per i consumer.
Il digest dell archivio ripristinato e
`958ef90adc55750bf7b1954e78506056db705098f7bcddde1494bdd85ac7b997`.
La receipt resta byte-identica all originale con SHA-256
`3e8a6a51ef27d141cdf8a139a424223771911921d905eaa3a22602e86ee5e46e`.
Il controllo prima/dopo sui file originari e passato. Gli originali reali sono
conservati; la rimozione delle origini e stata provata sulle sole fixture.

## Archiviazione delle ricevute pregresse — 2026-12-04

Per consolidare una decisione esistente scegliere una nuova directory nel
data root esterno ed eseguire il launcher con la ricevuta originale disponibile.

```powershell
memoria bibliography decision-archive --decision-receipt <decision.json> --run-dir <nuova-directory-persistente>
memoria bibliography decision-archive-audit --decision-receipt <directory-persistente>/decision-archive.json
memoria bibliography review-preflight --decision-receipt <directory-persistente>/decision-archive.json
```

Il launcher conserva `original-decision.json` byte per byte e prepara `inputs/`
con manifest persistente, inventario e dipendenze verificate. Il file
`decision-archive.json` collega il digest dei byte della ricevuta, il digest
della decisione e quello dell inventario. La sua pubblicazione avviene dopo
la preparazione. Destinazioni esistenti sono rifiutate e un tentativo interrotto
richiede una nuova destinazione. Gli input originali devono essere disponibili
alla creazione dell archivio.

L audit verifica copia originale, schema, digest e inventario, ricostruisce
l handoff dalle copie e ripristina in memoria i soli percorsi originari per
confrontarlo con il digest della decisione conservata. Questa proiezione serve
al controllo del binding. I consumer usano le copie persistenti. Il rinvio,
il revisore, la nota, la scadenza e il digest della decisione vengono letti
dalla ricevuta originaria. Una decisione scaduta resta consultabile e il
preflight ne blocca l acquisizione.

`review-preflight` e `acquire-pdf --decision-receipt` accettano anche
`decision-archive.json`. Preview e apply conservano l approval_id derivato dal
digest della decisione originaria. Il risultato espone anche digest archivio,
percorso e hash dei byte della ricevuta conservata e digest dell handoff sulle
copie. Per ogni registrazione resta richiesto `--apply` esplicito.
Una volta completato e verificato l archivio, questi consumer funzionano
anche se gli originali temporanei sono assenti. L audit attesta integrita e
binding, con revisore dichiarato e stato contenuti `unreviewed`.

Sono supportate ricevute pregresse e ricevute che hanno gia `dossier_storage`.
Per chiamate JSON, `decision-archive --input` richiede
`{"decision_receipt_path":"<decision.json>"}` e `--run-dir`.
`decision-archive-audit --input` richiede `{"archive_path":"<decision-archive.json>"}`.
Gli archivi conservano percorsi assoluti. Per spostarli usare check e restore
descritti nella sezione di apertura. La verifica della receipt originale continua a
richiedere il suo manifest originario quando si usa direttamente quel file.

## Conservazione persistente dei dossier — 2026-12-04

Per i dati reali scegliere un run nel data root esterno. Il launcher prepara
una copia verificata di PDF, snapshot, draft, dossier, osservazione della fonte,
ledger e packet opzionale. Conserva anche record indipendenti e i tre input
config/report/ledger dei confronti SBN. Il draft copiato punta al PDF e allo
snapshot conservati. Il manifest risultante punta alle copie persistenti.

```powershell
memoria bibliography dossier-prepare --input <manifest-handoff.json> --run-dir <nuova-directory-persistente>
memoria bibliography dossier-audit --input <audit-input.json>
```

L input di audit contiene `{"manifest_path":"<directory-persistente>/manifest.json"}`.
La preparazione restituisce questo percorso, digest inventario, numero di file
e digest handoff ricalcolato. `inventory.json` conserva i percorsi originari,
gli hash delle copie e i digest del manifest e handoff originali. Per il draft
riscritto conserva anche SHA-256 dei byte originari. L inventario viene scritto
per ultimo. Directory gia esistenti vengono rifiutate. Un run interrotto rimane
ispezionabile e richiede una nuova destinazione per riprovare.

`review-wizard` prepara automaticamente una directory sorella dell output,
`<nome-ricevuta>.inputs-<id-univoco>`, prima di presentare il dossier al revisore.
Collocare quindi anche `--output` nel run persistente. Le copie preparate
restano disponibili anche dopo annullamento o EOF, che terminano senza receipt.
Un nuovo avvio usa una directory distinta. Alla conferma il wizard ricontrolla
sia gli originali sia le copie. La nuova receipt conserva il riferimento al
manifest persistente e il digest dell inventario. Preflight, preview e apply
verificano inventario, copie e dossier tramite i consumer esistenti. Dopo
la decisione questi comandi funzionano anche se gli originali vengono rimossi.

Le ricevute pregresse restano leggibili col loro manifest originario. Il nuovo
percorso riguarda le nuove decisioni. Per le ricevute gia emesse usare il percorso `decision-archive` descritto sopra.
Le copie usano percorsi assoluti. Spostare l archivio richiede una gestione
esplicita dei binding. Hash e inventario attestano integrita e legame degli
input, con stato `unreviewed` e `claim_eligible=false`.

## Decisione bibliografica guidata — 2026-12-03

`memoria bibliography review-wizard --input <manifest-handoff.json> --output <decision.json>`
mostra asset, fonte, diritti, hash, ambito e lacune del dossier ricalcolato.
Il revisore sceglie rinvio motivato oppure autorizzazione del preciso asset.
Revisore e nota sono obbligatori. Per autorizzare occorrono presa d atto delle
lacune e scadenza ISO 8601 con fuso orario. La conferma richiede `CONFERMO`.
Il dossier viene ricalcolato prima della pubblicazione atomica della ricevuta.
Annullamento ed EOF terminano senza ricevuta. Un output esistente viene
rifiutato, comprese decisioni apparse in concorrenza. I prompt sono su stderr,
il riepilogo JSON su stdout. Usare un nuovo output per una nuova decisione.
La ricevuta conserva manifest, hash handoff, nota, scadenza e hash del contenuto.
Il revisore e dichiarato e non autenticato. Ricevuta e hash consentono controlli
di integrita e binding, senza autenticazione crittografica del revisore.
L autorizzazione riguarda acquisizione di SourceDocument unreviewed.
Qualificazione della pubblicazione e review dei contenuti conservano i propri gate.

La ricevuta si riutilizza direttamente dal launcher:

```powershell
memoria bibliography review-preflight --decision-receipt <decision.json>
memoria bibliography acquire-pdf --decision-receipt <decision.json> --database <catalog.sqlite> --run-dir <preview-dir>
```

Il preflight legge la nota anche per un rinvio e restituisce `decision_deferred`.
Una ricevuta autorizzativa valida restituisce `ready_for_preview`. Hash della
ricevuta, dossier corrente, ambito e scadenza vengono ricontrollati. Il consumer
prepara in memoria l approval legata all asset e usa la validazione PDF esistente.
La preview restituisce riferimenti alla decisione e preflight, conservando
`publication_scope_status=undetermined` e `claim_eligible=false`. Il database
esistente e la directory di acquisizione restano senza scritture in preview.
`--decision-receipt` e `--input` sono mutuamente esclusivi. Su richiesta
esplicita di registrazione, `acquire-pdf --decision-receipt <decision.json>
--database <catalog.sqlite> --run-dir <run-acquisizione> --apply` riusa
preflight e autorizzazione salvata per registrare lo stesso asset come
SourceDocument unreviewed. Il flag apply e esplicito, la modalita predefinita
resta preview. Vengono ricontrollati scadenza, dossier, diritti e hash prima
della scrittura. Ricevuta di acquisizione, originale e indice testuale sono
salvati nel run esterno, approval_id conserva il digest della decisione.
La qualificazione editoriale resta undetermined e claim_eligible=false.
I percorsi preesistenti `--input <approval.json>` restano supportati.
Per chiamate JSON al preflight e disponibile anche
`{"decision_receipt_path":"<decision.json>"}` come unico campo dell input.

### Archivio reale Istoreco verificato

Il 4 dicembre 2026 `decision-archive`, `decision-archive-audit` e
`review-preflight` hanno completato il consolidamento nel run esterno
`P:\Comune\Me.Mo.Ri.a\risultati\runs\istoreco-decision-archive-20261204\`.
Usare `decision-archive.json` di questo run come `--decision-receipt` per
riusare la decisione attraverso le copie persistenti. Il run conserva
`original-decision.json`, `inputs/`, `archive-report.json`, `audit-report.json`
e `preflight.json`. Audit verified e preflight ready_for_preview, applied=false.
Confronto SHA-256 prima/dopo dell originale e confronto con la copia passati.
La verifica dopo rimozione degli originali e stata eseguita sulle sole fixture.
La review dei contenuti resta aperta e la scadenza resta quella del 13 dicembre.

### Percorso reale verificato e conservazione degli input

Il 3 dicembre 2026 il percorso wizard → ricevuta → preflight → preview →
apply è stato eseguito sul PDF Istoreco. Il run persistente è
`P:\Comune\Me.Mo.Ri.a\risultati\runs\istoreco-bibliographic-human-review-20261203\`.
`decision.json` conserva la decisione umana confermata. `acquisition-apply.json`
conserva l'esito `registered`, con `applied=true`. La sottodirectory
`acquisition/` contiene originale, `text-index.json` e `acquisition-receipt.json`.
Il documento è `bibliography:istoreco_cne:089fef101b4c282b1290`, stato
`unreviewed`, `claim_eligible=false`. Il retrieval successivo ha verificato
il legame fra originale, indice, ricevuta e riga del catalogo. Copertura
testuale 82/82 pagine ed estensione editoriale attestata restano valutazioni
distinte; la qualificazione della pubblicazione resta aperta.

Il manifest della decisione punta ancora a draft, snapshot e PDF
pre-registrazione sotto `memoria-engine/.tmp-tests/`. È una dipendenza
pregressa del manifest originale. Il nuovo archivio conserva copie persistenti.
La sua ricostruzione tramite preflight richiede quegli input. Il retrieval
del documento registrato usa invece ricevuta, originale e indice esterni.
Una pulizia di `.tmp-tests/` potrebbe interrompere la ricostruzione del dossier;
per riusare la decisione dopo tale pulizia usare il nuovo archivio verificato.

### Retrieval mirato e decisioni sui contenuti

Esplicitare persona o tema e lacuna storica prima di chiedere una decisione.
Usare la ricevuta di acquisizione registrata come input dei comandi seguenti.

```powershell
memoria bibliography retrieve-matches --input <acquisition-receipt.json> --database <catalog.sqlite> --query <termine> --limit 10 --whole-word
memoria bibliography read-pdf-pages --input <acquisition-receipt.json> --database <catalog.sqlite> --start-page N --end-page N
memoria bibliography citation-packet --input <citation-selection.json> --database <catalog.sqlite>
```

Il primo comando restituisce occorrenze con locator e segnala `truncated`.
La lettura della pagina permette di valutare il contesto. La selezione per
`citation-packet` contiene `receipt_path`, offset assoluti `start`/`end` ed
`expected_quote`; il launcher ricontrolla la citazione esatta. Conservare
input di selezione e output del launcher nel run esterno. Le pagine PDF
e quelle stampate vanno indicate separatamente quando differiscono.

Il packet resta `unreviewed` e `claim_eligible=false`. Per collegarlo a una
review di claim persona già espliciti, usare `review claims-preview` con
`--citation-claim-id` e `--citation-selection`, quindi `review claims-wizard`.
Per un nuovo candidato esplicito usare review citation-prepare, descritto in apertura.
La conferma dell'acquisizione riguarda l'asset; le decisioni sui contenuti
richiedono una successiva conferma umana nel relativo wizard.

Nel primo retrieval reale, scelto dall'agente dalla lacuna Andreoli/Purocielo,
`Andreoli` ha prodotto una sola occorrenza, che nomina Gerolamo Andreoli,
e `Purocielo` zero occorrenze. La citazione verificata è a pagina PDF 13,
stampata 7, offset 44719–44937. Il collegamento con Dino Andreoli resta
privo di riscontro. Gli esiti valgono per la ricerca testuale eseguita.
Artifact in `risultati/runs/istoreco-content-review-20261203/`, con
`matches-Andreoli.json`, `matches-Purocielo.json`, `page-13.json`,
`citation-selection.json` e `citation-packet.json`.

### Seguito Istoreco/Alberghi del 5 dicembre — consolidato 2026-12-13

L'utente ha scelto Gerolamo Andreoli e Case Cattalini e ha confermato in chat
la lettura del passaggio. Il riferimento all'estate 1944 riguarda l'attività
dell'infermeria nella località. Data di assunzione della direzione e rapporto
fra infermeria e ospedale richiedono riscontro. La receipt formale di review
resta da creare tramite il percorso di dominio, conservando identità e
indipendenza delle fonti da accertare.

Il data root esterno conserva questi run sotto `risultati/runs/`.

- `gerolamo-andreoli-cattalini-20261205/`, piano, report Open Library e
  SBN, ispezione e research-outcome. SBN individua Pietro Alberghi,
  Civago e il territorio circostante durante la Resistenza, 1977,
  pp. 21–60, record `IT\\ICCU\\MOD\\1409117`. Localizzazioni della scheda
  `MO0155 – MODSR`, `MO0215 – MODCC` e `RE0111 – RE2IS`.
- `alberghi-civago-copy-20261205/`, ricerche Open Library e schede SBN
  del volume collettivo di 98 pagine, con varianti di titolo in Emilia/in Italia.
- `alberghi-other-sources-20261205/`, due ricerche BnF completate con
  zero record e audit offline di ledger e risposte.
- `alberghi-autonomous-title-search-20261205/`, cinque ricerche Archive
  completate con zero risultati e tre richieste Google Books HTTP 429.
  research-outcome conserva l'esito indeterminato Google e zero pagine esaminate.

La consultazione delle pp. 21–60 richiede ancora una copia accessibile.
R1 può proseguire con una receipt reale o un rinvio motivato della review.
Nuove ricerche o acquisizioni seguono i gate vigenti. I comandi per titolo
e la ricerca offline multi-snapshot sono descritti in apertura; i relativi
gate su fixture mantengono il proprio valore tecnico.

## Catalogue general BnF SRU — 2026-12-03

`memoria bibliography bnf-search --input <config.json> --run-dir <run-esterno>`
esegue una richiesta al servizio pubblico `https://catalogue.bnf.fr/api/SRU`.
La config richiede `authorized: true`, `source_id: "bnf_catalogue"`, `query`,
`max_requests: 1`, `max_records` da 1 a 10 e `timeout_seconds` da 1 a 20.
La query ammessa e `bib.title all "termini"`, con eventuale aggiunta
`and bib.anywhere all "termini"`. SRU 1.2, startRecord=1, UNIMARC XML.
Il ledger viene creato in modo esclusivo prima dell invio. Redirect e retry
sono disabilitati. Un run interrotto con ledger senza report richiede
intervento, il resume di un report verificato restituisce dati offline.
Un report failed restituisce exit code 2. Le risposte XML sono limitate a 2 MB.

`memoria bibliography bnf-audit --input <manifest.json>` riceve
`{"run_dir":"<run-esterno>"}` con eventuale `publication_manifest` Istoreco.
Verifica config/ledger/URL/report e SHA-256 della risposta, ricalcola campi
UNIMARC, posizioni, identificativi e titoli dall XML. Il confronto esatto dei
titoli normalizzati produce candidati non revisionati. Le risposte SRU con
diagnostic sono errori, distinti da zero risultati. XML, ledger e report
restano esterni. Crediti, pubblicazione ed estensione sono campi attribuiti.
Identita dell edizione e sufficienza storica richiedono review umana.
Documentazione del servizio https://api.bnf.fr/fr/api-sru-catalogue-general.

## Inventario di run e scheda indipendente — 2026-11-30

`memoria bibliography z3950-coverage --input <manifest.json>` legge
`{"run_dirs":["<run1>","<run2>"]}`. Riverifica config, ledger, report e hash
di ogni scheda, poi espone indici osservati, indici non letti, conflitti tra
indici e identificativi duplicati. Gli indici di run distinti possono riferirsi
a result set cambiati: `same_result_set_verified=false` anche quando tutti
gli indici sono osservati. Il comando salva `z3950-inspection.json` in ciascuna
directory del run; per una prova senza scritture negli originali, usare copie
temporanee dei tre artifact Z39.50. `z3950-runs-compare` riceve lo stesso elenco e
`publication_manifest`, confronta i titoli col packet Istoreco ricalcolato e
conserva gli stati irrisolti. Entrambi i comandi operano offline.

`memoria bibliography independent-edition-record --input <manifest.json>`
accetta `source_id`, `source_record_id`, `source_url`, `record_path` e
`expected_sha256` di una scheda testuale fornita dallo storico. Legge i campi
con riga di provenienza. `review-handoff` accetta il medesimo oggetto in
`independent_record_manifest` e mostra la scheda accanto al packet editoriale.
Serve review umana per decidere pertinenza, crediti ed estensione.

`bibliography route` accetta anche `corpus_manifest_path` nelle modalita'
`internal` e `hybrid`, con digest SHA-256 del manifest nell'output. Il file
contiene il consueto elenco esplicito di `receipt_paths`.

## Integrazioni bibliografiche offline — 2026-11-30

`memoria bibliography route --input <request.json>` accetta, nelle modalita'
`internal` e `hybrid`, `corpus_manifest` con `receipt_paths`. `database_path`,
`limit` (1–50) e `whole_word` opzionali sono campi della richiesta `route`.
Riusa la verifica di `search-corpus`,
restituisce piu' passaggi con locator e segnala `internal_results_truncated`.
`internal` e `corpus_manifest` sono alternative nella stessa richiesta.

`memoria review claims-preview` accetta `--citation-claim-id` e
`--citation-selection` per associare un packet di passaggi verificati a un
claim selezionato. La preview e il wizard mostrano le citazioni, con binding
alla selezione e al catalogo. Il packet e' ricalcolato quando la preview viene
riaperta. La citazione resta `unreviewed` e non accetta il claim.

`memoria bibliography review-handoff --input <manifest.json>` puo' ricevere
`z3950_comparison_manifest`, contenente `run_dir` e `publication_manifest`
identico al manifest editoriale. L'handoff ricalcola il confronto e mostra
record attribuiti con indici, identificativi, campi e numero di schede non
lette. La pertinenza dell'edizione e la completezza richiedono review umana.

## OPAC SBN Z39.50 dal launcher — T151

T155: `start_index` opzionale (default 0, massimo 100) seleziona l'indice
assoluto iniziale; `max_records` limita a 1–10 schede. Config, ledger e
report registrano l'offset; gli indici nei record sono assoluti. Il budget
`max_requests: 1` conta la sola operazione Search. Con `presentChunk=1` il
client puo' emettere fino a `max_records` operazioni Present per leggere le
schede: pianificare anche questo costo. Se il report e' `failed`, il launcher
restituisce exit code 2; il ledger impedisce retry sullo stesso run. Due
tentativi distinti sugli indici 10–19 sono terminati per timeout, senza
record. Non inferire assenza dal timeout e non proseguire automaticamente
con gli intervalli restanti.
Le porte 2100 e 3950 sono entrambe raggiungibili via TCP. Il tentativo
diagnostico `t155d` su 2100 e' arrivato a Z39.50 Search ma ha ricevuto un
timeout prima del result set (`error_phase: search`); il client registra ora
fase e tipo della causa. Non ripetere i run falliti. Un nuovo attempt richiede
un piano separato con fonte, query, indice, limite e timeout.

T154: `memoria bibliography z3950-istoreco-compare --input <manifest.json>`
riceve `run_dir` del report SBN e `publication_manifest` del packet Istoreco
(page evidence, ledger, dossier, draft e, se presente, packet salvato).
Ricalcola i due lati offline, confronta solo i titoli propri dei record letti
con entrambe le varianti e scrive `z3950-istoreco-comparison.json` nel run.
Il risultato distingue `records_compared` e `records_unread`; un valore zero
dei candidati nel sottoinsieme non prova assenza nell'intero catalogo.
Descrizione fisica e nomi sono riportati come campi attribuiti, senza
riconciliazione automatica dell'edizione o qualificazione del PDF.

T153: per ispezione senza rete, passare a `memoria bibliography z3950-inspect
--input <manifest.json>` un JSON `{"run_dir":"<run-esterno>"}`. Il comando
verifica config, ledger, report e SHA-256 di ogni record, poi salva
`z3950-inspection.json` nello stesso run. I campi conservano testo e riga
SUTRS di provenienza. L'output non determina l'identita' dell'edizione e
non promuove record catalografici a SourceDocument o claim.

T152 estende `max_records` da 1 a 10: ogni scheda letta ha `index`, testo
SUTRS e SHA-256 in `records`, mentre `record` conserva la prima scheda per
compatibilita'. Una seconda esecuzione sullo stesso run restituisce il report
senza rete; un ledger senza report impedisce retry automatici. Pianificare
prima query, limite e nuovo run esterno. Il run T152 ha letto 10/37 record,
senza un titolo Istoreco nei primi dieci; i 27 restanti non sono stati letti.

Installazione opzionale nel venv del repo:
`python memoria-engine/tools/install_z3950_client.py`; verifica offline:
`python memoria-engine/tools/install_z3950_client.py --check`.
L'installer fissa PyZ3950 a `dd9267189d53231d772b43bd2e4b8bb6a10e36bc`,
installa `ply==3.11` e applica tre correzioni regex al lexer CCL per Python
3.13. Servono Git, pip e accesso al repository GitHub durante l'installazione.

Per un accesso autorizzato, creare un JSON con `authorized: true`,
`source_id: "opac_sbn"`, `host: "opac.sbn.it"`, `port: 2100`,
`database: "nopac"`, `record_syntax: "SUTRS"`, `query_type: "CCL"`,
`query: "ti=\"Dizionario della Resistenza\""`, `max_requests: 1`,
`max_records: 1`, `timeout_seconds: 15`. Usare
`memoria bibliography z3950-search --input <config.json> --run-dir <run-esterno>`.
Il comando scrive config e ledger prima della richiesta, non ripete un tentativo
interrotto, salva al massimo un record SUTRS e non crea SourceDocument o claim.
Un result set non equivale a una scheda pertinente; per passare alla review
servono confronto dei campi dell'edizione e decisione umana.

## Autorizzazione bibliografica aggiornata — 2026-11-29

T146–T150: utente autorizza una ricerca OPAC SBN web per titolo esatto
Istoreco e, solo se pertinente, l'apertura di una scheda d'edizione. Il primo
accesso ha cercato in `Tutti i campi` con `Tutte le parole` e restituito
`Nessun risultato trovato`; nessuna scheda aperta, secondo accesso non usato.
`search-observation.json` e `access-ledger.json` fuori Git conservano URL,
query, data e digest. Non dedurre assenza dell'opera in SBN con altre grafie.
L'utente ha poi autorizzato accessi web e la prova Z39.50. La variante
istituzionale del titolo non ha dato risultati web. Z39.50 su
`opac.sbn.it:2100/nopac` ha risposto a due query pianificate: variante
completa 0 record; titolo corto 37 record. Ne e' stato letto uno, edizione
Einaudi 2006 distinta dal target Istoreco. Config, ledger, osservazioni e
confronto restano nel data root. Gli altri 36 record non sono stati letti;
nessuna collazione/crediti indipendenti per Istoreco. T148–T150 restano
bloccati rispetto alla scheda pertinente. Nessun ulteriore retry automatico,
download, SourceDocument, claim o approval.

T145: su richiesta dell'utente, una sola ripetizione della query Open Library
T140 in `t145-open-library-retry-20261129/`, con config, ledger, report e
audit separati; `max_requests=1`, `max_pages=1`. Il transport ha restituito
`WinError 10054` prima dei metadati. Ledger: una chiamata, zero cache;
audit: `transport_failed`, non assenza dell'opera. Non ripetere il run.
La review architetturale raccomanda una sola scheda di edizione indipendente
con collazione/crediti attribuiti, poi decisione umana; il resolver di
edizione attuale non fornisce da solo quei campi.

T140–T144: campagna Open Library autorizzata dall'eccezione API pubbliche in
`AGENTS.md`, una sola query sul titolo Istoreco, una pagina e una richiesta.
`campaign-run` ha registrato timeout senza cache o record; non ritentare il
medesimo run per inferire assenza. `independent-catalog-audit --input
<independent-catalog-manifest.json>` ricalcola il packet Istoreco e verifica
config, URL nel ledger, report e outcome. L'output reale e'
`transport_failed`, `independent_extent_status=missing`. Anche un match di
titolo a livello opera su fixture non attesta edizione, pagine o crediti.
Il run esterno conserva config, ledger, report, manifest e audit; nessuna
decisione di review o approval e' implicita.

T130–T134: l'utente ha autorizzato un solo accesso in lettura alla pagina
Istoreco gia' presente nel draft T104 per titolo, crediti ed estensione.
L'osservazione web disponibile era cache (crawl indicato circa tre settimane
prima), non una nuova cattura HTML integrale. `page-evidence.json` e
`access-ledger.json` registrano URL, data, due excerpt brevi e linee;
`manifest.json` li collega a draft e dossier. Usare `memoria bibliography
institutional-evidence --input <manifest.json>` e `publication-source-packet
--input <manifest.json>` per la verifica offline. Il packet segnala titolo
diverso non riconciliato e nessuna estensione/crediti dichiarati dalla pagina;
la frase sul PDF scaricabile non prova che il file locale sia l'intera
pubblicazione. Nessun ulteriore accesso o download e' autorizzato da questo
run. Prima di `acquire-pdf --apply` servono prova editoriale aggiuntiva,
riconciliazione umana e approval specifica dell'asset.

T125–T129: `publication-pages --input <draft.json> --pages 2 3 4 5 82`
legge al massimo cinque pagine dal PDF locale gia' vincolato; non registra
documenti. `publication-dossier --input <draft.json> --index-pages 3 4 5 6
--credits-page 2` produce la mappa interna dell'indice, dei crediti e della
paginazione con digest. Sul PDF Istoreco il dossier trova massimo riferimento
76 e ultima pagina numerata 76, con offset candidato di sei pagine; i crediti
del PDF elencano 13 autori candidati contro quattro nella scheda. Questi
elementi non provano da soli la completezza della pubblicazione. Conservare
`pages.json` e `dossier.json` nel data root esterno; confrontare poi con
attestazione editoriale indipendente. Il dossier non concede l'approval di
acquisizione, non crea SourceDocument o claim e non aumenta i contatori T100.

T124: per un PDF Istoreco gia' scaricato, `memoria bibliography
publication-audit --input <approval-draft.json>` verifica solo offline la
bozza T104, lo snapshot e l'hash, e stampa excerpt delle pagine iniziali e
finali con digest. L'output non e' una review umana, non crea
`SourceDocument` e non completa l'approval di acquisizione. Il run reale
conferma titolo e 82/82 pagine con testo, ma la completezza della
pubblicazione resta `undetermined` finche' non si confronta con l'estensione
editoriale attestata. Conservare l'audit nel data root esterno e non sommarlo
alle cinque edizioni T100 senza un identificativo di collegamento.

T120–T123: `memoria bibliography archive-campaign-run --input <config.json>
--run-dir <run-esterno>` richiede `authorized: true`,
`source_id: "internet_archive"`, `edition_report_path`, le cinque
`edition_ids` del campione T112, `max_search_requests: 4` e
`max_metadata_requests: 2`. Quattro query per titolo esatto e al massimo
due letture di metadata item; ledger/cache/report esterni e nessun retry.
L'item con titolo uguale resta candidato da riconciliare manualmente;
un file originale elencato non e' un asset scaricato o un diritto accertato.
Il run del 2026-11-29 ha `numFound=0` in tutte le quattro query, quindi
nessun dettaglio item e' stato aperto. Non interpretarlo come assenza delle
opere in altri cataloghi o con altre grafie.

T116–T119: `memoria bibliography cross-catalog-run --input <config.json>
--run-dir <run-esterno>` legge un report T112 e accetta da una a cinque
`edition_ids` esistenti, `source_id: "google_books"`, `authorized: true`,
`max_requests` 1–5. Il runner deriva una query ISBN o titolo per edizione,
scrive `cross-catalog.sqlite` e `cross-catalog-report.json` fuori Git e non
ritenta un 429 al resume. Un `identifier_match` ISBN e' solo un collegamento
catalografico; `manual_title_review` richiede riconciliazione umana.
`ALL_PAGES`, `publicDomain` o `pdf.isAvailable` sono metadati locali al paese
indicato da Google Books, non prova di file completo, licenza scaricabile o
SourceDocument. Il primo run ha ricevuto 5/5 HTTP 429; non dedurre che i
volumi non esistano e non ripetere il run senza nuova ragione e piano.

T112–T115: `edition-campaign-run` esegue un follow-up circoscritto del report
T100. Preparare config JSON nel data root esterno con `authorized: true`,
`source_id: "open_library"`, `pilot_report_path`, 1–5 `work_ids` presenti nel
report, `max_requests` da 1 a 5 ed `edition_limit` da 1 a 25. Il run-dir
esterno conserva `editions.sqlite` e `edition-report.json`; il resume non
ritenta esiti falliti e una config diversa richiede un nuovo run esplicito.
Nel run del 2026-11-29 il primo ledger registra cinque blocchi del filtro rete;
il secondo registra quattro opere risolte e un timeout, cinque edizioni
candidate e nessun asset identificato. `metadata_only` e un eventuale
`asset_lead_unverified` non sono full text, permesso di download o
SourceDocument. Non usare `acquire-* --apply` da questi soli esiti.

T99: `memoria bibliography route --input <request.json>` distingue `internal`,
`external_catalog`, `external_live`, `hybrid`. Una request live richiede
`execute_live`, `live_authorized`, config campagna con query identica e run-dir.
I risultati catalografici/live sono etichettati metadati non acquisiti;
il retrieval interno usa receipt e DB del SourceDocument TXT/PDF verificato.

T100: il pilota è salvato in `t100-resistance-er-pilot-20261129/` sotto il data
root, con `config.json`, `report.json`, `evaluation.json`. Cinque query, quattro
completate, una fallita per reset connessione, 31 opere uniche. Nessuna edizione
o accesso integrale verificato; target 50 non bloccante. Il report mantiene
la query fallita e non dichiara risolta la lacuna storica.

T101/T102: `edition-resolve` consuma un work ID Open Library e una risposta
editions da fixture; `edition-availability` valuta probe e diritti per una
singola edizione, restando `UNVERIFIED` finché manca prova integrale. Questi
comandi non sono una campagna di download e non attivano OCR.

T98 aggiunge un bridge TXT verificato solo su fixture: `memoria bibliography
acquire-text --input <approval.json> --database <catalog.sqlite> --run-dir
<run> --apply`, seguito da `memoria bibliography retrieve-text --input
<run>/acquisition-receipt.json --database <catalog.sqlite> --query <testo>`.
L'approval nomina fonte, record, edizione, holding, asset, hash originale,
snapshot discovery e scadenza. Per asset reali serve un'approvazione di
acquisizione circoscritta; la precedente autorizzazione alla discovery non
approva automaticamente il download. L'indice e il locator non rendono
il testo un claim revisionato. ALTO non è supportato dal bridge.

T103–T107: `acquire-pdf` usa lo stesso gate T98 su PDF locale con livello
testuale, senza OCR. `acquisition-draft --input <selection.json>` prepara una
bozza `approved=false` da snapshot, holding, asset, file locale e URL della
pagina istituzionale che esplicita i diritti; `pdf-coverage --input
<asset.json>` misura pagine con/senza testo e segnala `complete`, `partial` o
`none`. `retrieve-matches --input <receipt.json> --database <catalog.sqlite>
--query <testo> [--limit N]` trova più passaggi verificati; `search-corpus
--input <manifest.json> --database <catalog.sqlite> --query <testo>
[--limit N]` accetta 1–20 receipt esplicite. Il manifest ha la forma
`{"receipt_paths": ["<path-assoluto-receipt.json>"]}`. Entrambi restituiscono
locator, provenance, `text_coverage_status` e `truncated`; se una receipt del
corpus è alterata l'intera ricerca fallisce. Alla chiusura T103–T107 il PDF
Istoreco era stato scaricato e la copertura 82/82 verificata dal launcher,
con registrazione ancora pendente. Il successivo percorso del 3 dicembre
2026 ha completato la registrazione dopo decisione umana, come documentato
in «Percorso reale verificato e conservazione degli input».

Input minimi: `selection.json` contiene `catalog_snapshot_path`, `holding_id`,
`asset_id`, `local_path`, `rights_basis_url`; `asset.json` contiene `local_path`
ed `expected_sha256`. La bozza restituita richiede ancora approval ID reale,
scadenza e decisione esplicita prima di `acquire-pdf --apply`.

T108–T111: `read-pdf-pages --input <receipt.json> --database
<catalog.sqlite> --start-page N --end-page M` legge 1–5 pagine verificate;
`acquire-epub --input <approval.json> --database <catalog.sqlite> --run-dir
<run> [--apply]` usa lo stesso gate di approval e restituisce locator di
sezione/href, non numeri di pagina inventati. Il contenuto EPUB proviene solo
dallo spine XHTML locale. `retrieve-matches` e `search-corpus` accettano
`--whole-word` per evitare corrispondenze dentro parole più lunghe; nessuna
disambiguazione storica. `citation-packet --input <selection.json> --database
<catalog.sqlite>` riceve `{"items": [{"receipt_path": "...", "start": 0,
"end": 7, "expected_quote": "..."}]}` e stampa un packet di quote esatte con
provenance e digest. Il packet resta `unreviewed` e non genera claim.

L'utente ha rimosso il vincolo offline per completare T94-T97 e proseguire
la discovery bibliografica con API pubbliche entro piani fonte/query/budget
espliciti. `memoria bibliography campaign-run --input <config.json>
--run-dir <run-esterno>` esegue Open Library, con max 3 pagine/query, max 200
richieste/campagna, timeout 20s, deadline persistente 60s, una richiesta/s,
retry 429/timeout limitati, ledger e cache 24h. `authorized: true` registra
questa autorizzazione nella config immutabile; non e' una decisione storica.
Il runner finale è verificato live su `Resistenza Romagna`: 2 richieste, 42
record, 7196 byte; ripresa senza nuove richieste. Run finale nel data root
`t94-t97-openlibrary-20261129-v2/`; il run iniziale resta separato.
La ricerca usa metadati di opere: non conta questi record come edizioni
digitali integrali né come SourceDocument. Nessuna acquisizione o claim.
Le sezioni offline sottostanti documentano anche le precedenti slice.

## Snapshot della progettazione iniziale (2026-11-29)

Le istruzioni di questa sezione descrivono la prima selezione T93a; per i
comandi consegnati dopo T93a seguire l'aggiornamento operativo sopra. Vedere
[contratti discovery](../digital-library-discovery-design.md) e
[inventario delle fonti](../digital-library-source-inventory.md).
Il pilota YAML è un esempio non eseguibile: nessun comando nuovo va dedotto
dal suo contenuto. La consultazione di documentazione tecnica per assessment
non autorizza query storiche, probe degli asset o download.

Eccezione già consegnata: T93a espone `memoria bibliography preview --input
<records.json>`. Lo schema di input ha `schema_version: "1"` e `records`;
ogni record richiede `source_id`, `source_record_id`, `title`, `institution`,
`record_url` e può dichiarare `identifiers` (ISBN/SBN), autori, anno, lingua,
editore e tipo. Il comando stampa JSON su stdout, non contatta fonti o DB,
non crea SourceDocument/claim e non modifica il registry. Le capacità live
e di acquisizione T94-T100 restano progettate.

Slice offline successive: `memoria bibliography adapter-preview|federate|
availability|catalog-query|rank|campaign|campaign-status --input <fixture.json>`.
`availability --catalog`
scrive uno snapshot JSON discovery; `campaign --database --attempt-id` riserva
un attempt nel ledger SQLite separato. Questi comandi consumano fixture locali:
non effettuano richieste HTTP e non autorizzano ricerca o acquisizione reali.
Un probe receipt inserito nella fixture è dato di test, non verifica operativa
di un asset reale. I gate completi T94-T97 restano aperti nella roadmap.
`campaign-plan` genera ID di attempt e stato `needs_authorization`;
`campaign-request --database` addebita una richiesta prima di un futuro
dispatch. Il runner live non è collegato a questi comandi: il solo ledger non
autorizza esecuzione. Una ricerca reale richiede ancora il gate fonte/query/
attempt descritto qui sotto.

Sequenza storica: piano preview -> autorizzazione -> discovery -> verifica
di accesso/diritti -> approval di acquisizione ove richiesto -> originale e
SourceDocument -> testo/recupero verificati -> claim candidati -> review
storica distinta. Per l'autorizzazione di campagna e le copie pubbliche
seguire il contratto vigente all'inizio del playbook. Prestito, preview e scheda
catalografica non provano accesso integrale; VERIFIED tecnico non è claim
verificato. Rispettare budget persistenti anche dopo crash e non ripetere
attempt conclusi o esclusi. Nessun OCR, bypass o dipendenza commerciale obbligatoria.
Lo storage bibliografico/cache resta separato dal DB probatorio; i run reali
mantengono la destinazione esterna descritta sotto.

Questa procedura guida una ricerca reale usando una fonte già dichiarata nel
registry fino alla review umana delle candidate Place o HistoricalEvent. I
risultati restano candidati: non diventano fatti canonici e non vengono
pubblicati automaticamente.

Per menzioni e action collegate a profili persona, applicare anche il
`codex-person-profile-feedback-loop-core.md`: la review di una action e la
risoluzione dell'identità sono decisioni distinte.

Eseguire tutti i comandi di prodotto qui sotto con il launcher Me.Mo.Ri.A
installato (`memoria` o l'eseguibile nella `.venv`), non con `python -m` o
import diretti. Se il launcher non parte, usare un launcher compatibile già
disponibile; altrimenti registrare il limite, proseguire sulle piste
accessibili e rinviare la riparazione a un mandato tecnico distinto.

## Destinazione persistente degli artifact reali

Per ogni ricerca o review reale, creare un nuovo run ID e salvare report,
documenti acquisiti, preview, claim, queue, manifest, receipt e feedback sotto
`P:\Comune\Me.Mo.Ri.a\risultati\runs\<run-id>\`. Organizzare i passaggi in
sottodirectory della stessa run; non sovrascrivere run precedenti. Non usare
`.tmp`, `.tmp-tests` o directory del repository per dati/artifact reali: sono
destinati a fixture sintetiche e smoke test. Se la root persistente non è
accessibile o scrivibile, interrompere il flusso e segnalare il blocco senza
creare un ripiego temporaneo. Nei comandi seguenti `<run-dir>` indica la
directory persistente di quella run, mentre gli input e gli output intermedi
vanno collocati nelle sue sottodirectory. Comunicare all'utente il percorso
effettivo, il contenuto prodotto e il successivo comando CLI.

## 1. Scegliere la fonte e verificare la ricerca

### Connettori e selezione degli attempt

Quando il registry dichiara un connettore per la fonte, usare il launcher
installato `memoria sources online run`. Consultare la strategia e selezionare
gli ID attempt autorizzati con `--attempt-id` ripetibile. Prima di eseguire,
confrontare gli ID del piano con i report dei run precedenti e con gli attempt
esclusi dall'utente. Non rilanciare attempt già eseguiti e non eseguire attempt
esclusi anche se riappaiono nel piano. `--execute-first-planned-attempt`, un
piano `ready_for_review` o una decisione `BUONA` non sostituiscono
l'autorizzazione per fonte e query.

Con `--source` il runner carica dal registry la sola fonte richiesta.
Le voci locali con `query_mode: manual_only` restano fuori dal caricamento
di una ricerca esplicitamente limitata a una fonte online.

**Attenzione:** `--include-search-plan` aggiunge il piano al report, ma non
attiva una modalità preview. Anche senza `--attempt-id`, il comando esegue la
strategia standard della fonte, che può lanciare più query. Prima di invocarlo
controllare gli attempt previsti e già eseguiti; per limitare la ricerca,
passare solo gli ID autorizzati con `--attempt-id`. Non usare questo comando
come ispezione innocua del piano: al momento non è una preview senza rete.

```powershell
memoria sources online run `
  --profiles-index <profiles-index.jsonld> `
  --sources-yaml memoria-sources/registry/camalanca_fonti.yaml `
  --source <source_id> --profile-id <profile_id> --limit 1 `
  --attempt-id <attempt_id> `
  --output-json <run.json> --output-dir <nuova-directory-run> `
  --acquire-documents-root <directory-acquisizione>
```

Aggiungere altri `--attempt-id` solo se autorizzati e non eseguiti. Per fonti
con SPID/CIE, il login resta un handoff manuale: non inserire credenziali,
cookie o token nella CLI. Quando il connettore esiste, non usare un motore web generale come sostituto;
per un limite documentato applicare la regola CLI First del mandato vigente.

1. Leggere `memoria-sources/registry/camalanca_fonti.yaml` e scegliere un
   `source_id` presente in `enabled_sources` e adatto alla domanda. Non inventare
   una fonte o passare a uno scraping ampio per comodità.
2. Eseguire la ricerca e acquisire i risultati tramite il launcher e il
   connettore dichiarato per quella fonte. Non sostituire la ricerca CLI con
   motori web generali; applicare solo i fallback delimitati del mandato vigente. Conservare URL esatto,
   titolo e data di accesso. Una pagina dei risultati è un candidato da
   verificare, non una prova di per sé.
3. Trascrivere solo gli estratti pertinenti, con provenienza. Non dedurre fatti
   da un risultato di ricerca, da un nome simile o da OCR provvisorio.

Se il connettore marca il dettaglio `detail_needs_manual_review` o
`unverified_permalink_manual_review`, non trattare il collegamento costruito
come pagina verificata e non estrarre claim da quel dettaglio. Se il canale CLI
non consente la verifica richiesta, lasciare il documento candidato e
`unreviewed`, descrivere il limite e fermare la generazione di claim; non
aggirare il limite usando un browser o un motore esterno.

## 2. Registrare la pagina nel catalogo operativo

Usare il database operativo già configurato nel workspace. Non crearne uno
scratch quando la richiesta riguarda il catalogo reale e non scrivere nel DB con
script o SQL diretti.

Per un dettaglio gia' acquisito, scegliere il profilo e l'ID del report salvato.
La preview non scrive; verificare il riepilogo prima di ripetere con `--apply`:

```powershell
memoria documents register-online-source `
  --database <database-operativo-esistente> `
  --source-report <report-online-salvato.json> `
  --profile-id <profilo-del-report> `
  --document-id <id-dettaglio-testuale>
```

Il comando verifica report, sidecar, file e digest e registra l'ID originale
con path, provenance e stato `unreviewed`. Per una singola immagine acquisita,
usare il suo ID e `--image` dopo che il parent testuale e' presente nel catalogo;
l'immagine conserva `claim_eligible=false`. Per registrare parent e tutte le
immagini gia' acquisite in una sola transazione, selezionare l'ID del parent e
aggiungere `--include-related-images`. Una collisione o cattura alterata ferma
l'apply senza registrazioni parziali. Non interpretare immagini o risolvere
identita' sulla base della registrazione.

La modalita' seguente resta disponibile per un estratto online inserito
manualmente, senza file catturato:

Prima eseguire il comando in preview:

```powershell
memoria documents register-online-source `
  --database <database-operativo-esistente> `
  --source-id <source_id-abilitato> `
  --document-id <id-univoco> `
  --title <titolo-pagina> `
  --url <url-https> `
  --access-date YYYY-MM-DD
```

Controllare il riepilogo. Se è corretto, ripetere lo stesso comando con
`--apply`. Il comando crea `SearchRun` e `SourceDocument` in modo additivo e
idempotente; la pagina rimane `unreviewed`. `excerpt_only` non significa che
l'intera pagina sia stata archiviata: non dichiarare un archivio completo se
non esiste un file acquisito e verificabile.

Non correggere un record esistente sovrascrivendolo. Nella modalita' manuale,
per la sola correzione intenzionale del titolo è disponibile
`--expected-existing-title`, che richiede
il titolo corrente esatto e verifica anche ID, fonte, URL e data.

### Sidecar acquisiti dal connettore

Il connettore può produrre sidecar `*.document.yaml` con il file acquisito e
metadata annidati. Sono input validi per `memoria documents text-extract` anche
se l'opzione CLI si chiama `--metadata-json`. Passare sidecar espliciti delle
sole schede dettagliate, non immagini o pagine generiche. L'estrazione mantiene
`source_document_id`, URL, titolo e `review_status`, calcola un digest e non
esegue OCR né crea claim. Usare una directory nuova per gli output.

Rispetta anche la valutazione del dettaglio del connettore: stati come
`detail_needs_manual_review` o
`unverified_permalink_manual_review` richiedono verifica manuale della pagina
prima di usarla per estrarre claim. Il fatto che `text-extract` riesca a leggere
il sidecar o che i metadata dicano `claim_eligible` non prova da solo che il
permalink sia stato verificato o che il contenuto supporti un'affermazione.

### Trascrizione manuale revisionabile di immagini gia' acquisite

Il launcher espone un percorso senza OCR/VLM e senza scansione del corpus:

```powershell
memoria documents transcription-wizard `
  --source-report <report-acquisizione-online.json> `
  --document-id <source-document-id-immagine-recto> `
  --document-id <source-document-id-immagine-verso> `
  --output-dir <nuovo-run-esterno> `
  --open-images
```

Il comando accetta gli ID delle **immagini correlate**, non l'ID della scheda
parent. Risolve solo i file espliciti del report e verifica parent, source ID,
sidecar online e SHA-256; non scarica URL e non modifica i flag delle fonti.
`--open-images` apre esclusivamente i file locali verificati con il viewer di
sistema, durante inserimento e review; senza flag stampa i percorsi. Non
attesta che il viewer o il reviewer abbiano identificato correttamente il dato.

Una persona inserisce identificativo trascrittore, porzione/campo, copertura
parziale/intera immagine e testo su una riga; `[i]` indica porzione illeggibile.
Il comando non propone letture e non usa appunti pregressi come precompilazione.
In una fase distinta raccoglie reviewer dichiarato, conferma della lettura,
rifiuto oppure incertezza; una nota e' obbligatoria per rifiuto/incertezza.
Reviewer e trascrittore possono coincidere: le identita' non sono autenticate
e non si dichiara una review indipendente. Una porzione illeggibile non puo'
essere confermata. `[q]`, EOF o mancata conferma finale non salvano receipt.

Solo dopo conferma finale scrive in una directory nuova:

- `transcription-draft.json`: testo manuale originario, ambito e stato unreviewed;
- `image-N.text.json`: ProcessedDocumentText con l'ID della singola immagine,
  metodo `manual_transcription`, confidence non misurata (`null`) e provenance;
- `transcription-manifest.json`: riferimenti e hash di report, immagini,
  sidecar, draft e testi;
- `transcription-review-receipt.json`: decisioni per immagine e porzione,
  reviewer dichiarato e timestamp, legati all'hash del manifest e dei testi.

Gli input sono ricontrollati prima della pubblicazione. Nessun overwrite;
input cambiati o conferma annullata impediscono una receipt completa.
`review_complete=true` significa decisioni definitive sulla lettura delle
porzioni dichiarate (anche respinte); incertezza mantiene `pending`.
Un testo confermato ha `review_status=human_reviewed_transcription`, non e' un
fatto storico verificato. Testi respinti/incerti restano `unreviewed`; porzioni
illeggibili non hanno testo inventato. `claim_eligible`, promozioni e scritture
canoniche restano disabilitati. La receipt non cambia immagini o catalogo.

Queste receipt riguardano la **trascrizione**, non le decisioni su EvidenceClaim:
non sostituiscono `claims-wizard`. Per eventuali claim futuri occorrono i gate
del dominio e l'ID della fonte realmente citata; non verificare un claim del
parent contro la trascrizione di un'immagine con ID diverso.

Il wizard non ha un'opzione per saltare un'immagine gia' selezionata. Se la
persona esclude una faccia, annullare senza scritture e riavviare con i soli
ID voluti, riportando esclusivamente le risposte gia' fornite. Non sostituire
un'esclusione con il marcatore di illeggibilita' o con un testo inventato.
Nella guida in chat, mostrare i file locali indicati dalla CLI e usare parole
semplici: la copertura parziale corrisponde alla scelta di un solo campo.
Il wizard gira nel terminale della sessione; non apre una finestra del form.

Per Bendini, dopo i test sintetici e' stata autorizzata e completata la sola
trascrizione/review del campo Formazione del recto nel run esterno
`bendini-transcription-review-20261124-recto`, senza nota; verso escluso.
Il launcher ha salvato una decisione di lettura, non una nuova EvidenceClaim.
La vecchia scheda fuori procedura resta non validata e non e' un input ammesso.
T41 resta sospeso; non avviare altre review o ricerche senza perimetro autorizzato.

### Confronto della trascrizione durante la review di un claim

`claims-preview` può associare a un claim una porzione trascritta e confermata
dal `transcription-wizard`. Gli input sono i testi e le receipt originali.
Il confronto conserva separatamente gli ID del claim, dell'immagine e del
parent. La scelta del collegamento è esplicita e resta soggetta alla review.

```powershell
memoria review claims-preview `
  --claims-json <CandidateEvidenceClaimSet.json> `
  --source-documents-db <catalogo-esistente.sqlite> `
  --quote-verification <quote-verification.json> `
  --claim-id <claim-da-revisionare> `
  --comparison-claim-id <claim-da-confrontare> `
  --transcription-receipt <transcription-review-receipt.json> `
  --transcription-document-id <source-document-id-immagine-recto> `
  --output-dir <nuova-directory-preview>

memoria review claims-wizard `
  --manifest <nuova-directory-preview/candidate_claim_review_manifest.json> `
  --output <nuova-directory-review/receipt.json>
```

`--claim-id` è ripetibile e limita la coda ai claim selezionati. In sua assenza
la coda comprende tutti i claim dell'input. Il quote-check deve riferirsi
all'intero input originale; la citazione del claim da confrontare deve avere
esito `exact_match`. Le tre opzioni del confronto vanno fornite insieme e
associano una sola immagine a un solo claim nella preview.

Il launcher verifica receipt completa, decisione `accept_transcription`,
manifest, draft, testo, report di acquisizione e binding immagine/parent/sidecar.
Il Markdown e il wizard mostrano entrambe le letture, la porzione coperta e
il riferimento alla receipt. Il testo confermato conserva `claim_eligible=false`.
La receipt dei claim include il contesto di confronto e i relativi hash.
Prima del salvataggio tutti gli input sono ricontrollati; annullamento e input
alterati impediscono una nuova receipt. Le preview precedenti restano supportate.

Per i dati reali usare una nuova directory nel data root e attendere le scelte
del reviewer. La decisione storica resta distinta dalla conferma della lettura.

### Copie locali, lineage e fedelta' delle citazioni

Quando l'utente fornisce una directory di documenti e autorizza l'inventario
ricorsivo, scandire quella radice includendo le sottodirectory; non sostituire
la scansione richiesta con la sola lista del primo livello. Comunicare quanti
file sono stati esaminati, quali formati/file pertinenti sono stati trovati e
ogni limite di accesso. Non estendere l'inventario ad altre radici senza
autorizzazione.

Un'acquisizione locale di una pagina online resta un `SourceDocument`
identificabile separatamente. Se il sidecar dichiara
`original_source_document_id`, conservarlo come provenance esplicita; non
dedurre una relazione da URL simili o hash. Quando entrambi gli ID sono noti,
la CLI consente una preview read-only:

```powershell
memoria review source-lineage-preview `
  --links-json <SourceDocumentLineageRequest.json> `
  --source-documents-db <catalogo-operativo> `
  --output-dir <nuova-directory-run>
```

La richiesta deve esplicitare i due ID, un tipo relazione ammesso, rationale e
riferimento alla provenance. Il comando verifica la presenza nel catalogo e
produce `CandidateSourceDocumentLineageSet` con relazioni `unreviewed`; non
scrive o fonde record. Per dati reali salvare input e output nella directory
persistente della run indicata sopra, mai in `.tmp` o `.tmp-tests` del repository.

Prima di usare una quote di claim, confrontare l'`evidence_span` esatto con il
`ProcessedDocumentText` del medesimo `source_document_id`:

```powershell
memoria review evidence-verify `
  --claims-json <CandidateEvidenceClaimSet.json> `
  --processed-text <ProcessedDocumentText.json> `
  --output-dir <nuova-directory-run>
```

`not_exact` segnala una discrepanza testuale, non decide quale versione sia
corretta. Non riscrivere claim o receipt gia' revisionati: ogni eventuale
correzione richiede una nuova decisione umana. La vista consolidata puo' mostrare
separatamente quote-check e lineage, mantenendo provenance e stati di review:

```powershell
memoria review memory-view `
  --inventory-json <ResearchMemorySessionInventory.json> `
  --lineage <CandidateSourceDocumentLineageSet.json> `
  --quote-verification <CandidateEvidenceQuoteVerification.json> `
  --output-dir <nuova-directory-run>
```

La presenza di due documenti o di due acquisizioni dello stesso URL non prova
due fonti indipendenti. Mantenere visibili lineage e conflitti; non promuovere
claim, non risolvere identita' o date divergenti e non modificare i profili.

## 3. Generare la preview

### Claim persona da una cattura online gia' registrata (T91)

Per un solo dettaglio testuale registrato con T90, il launcher prepara claim e
review queue senza assemblare manualmente gli artifact intermedi:

```powershell
memoria review claims-prepare `
  --report-json <report-online-salvato.json> `
  --profile-id <profilo-del-report> `
  --source-document-id <id-dettaglio-testuale> `
  --source-documents-db <database-operativo-esistente> `
  --output-dir <nuova-directory-handoff> `
  --quote-check
```

`--quote-check` aggiunge estrazione del testo e diagnostica exact/not_exact;
senza il flag restano claim e review queue. Il comando confronta il payload
del catalogo con la cattura verificata, separa gli omonimi e scrive
`review-handoff.json` solo a completamento. Un `not_exact` resta visibile nella
queue e richiede valutazione, senza correzione o decisione automatica.

Per confrontare un solo claim con un'immagine figlia gia' trascritta e
revisionata, aggiungere insieme `--comparison-claim-id <claim-id>`,
`--transcription-receipt <receipt.json>` e
`--transcription-document-id <id-immagine>`. Il comando verifica parent,
catalogo e receipt, poi include il confronto nella queue. Usare il percorso
`review_manifest` stampato per il wizard di review: questo handoff non registra
una decisione umana. In caso di errore dopo una fase di scrittura, gli artifact
intermedi non sono un handoff completo; fare riferimento solo al file finale.

Preparare gli input macchina necessari a partire dall'estratto reale e dalla
provenienza verificata; l'utente non deve crearli o compilarli. Poi eseguire il
comando CLI pertinente:

- `memoria documents place-preview` per candidate Place;
- `memoria documents event-preview` per candidate HistoricalEvent.

Gli input strutturati sono preparati dall'agente o da un comando upstream;
l'utente non li compone e non modifica JSON. Usare una directory di output
dedicata alla run. Le forme dei comandi sono:

```powershell
memoria documents place-preview `
  --segments-dir <segmenti-generati> `
  --candidate-claims-json <claim-candidate-generati> `
  --source-documents-db <database-operativo-esistente> `
  --places-index-json <indice-place> `
  --place-jsonld <place-candidato> `
  --output-dir <nuova-directory-preview>

memoria documents event-preview `
  --segments-dir <segmenti-generati> `
  --candidate-claims-json <claim-candidate-generati> `
  --source-documents-db <database-operativo-esistente> `
  --events-index-json <indice-eventi> `
  --event-jsonld <evento-candidato> `
  --output-dir <nuova-directory-preview>
```

Il CLI valida il catalogo in sola lettura, genera i file di preview e mostra il
manifest, gli ID e i conteggi. Usare il manifest stampato dal comando; non
chiedere all'utente di aprire o modificare gli artifact JSON.

Quando sono già disponibili i tre set di link candidati, la vista tipizzata
comune si compone senza inferenze aggiuntive:

```powershell
memoria documents relationship-preview `
  --person-links-json <candidate-document-person-links> `
  --place-links-json <candidate-document-place-links> `
  --event-links-json <candidate-document-event-links> `
  --output-dir <nuova-directory-preview>
```

La vista distingue `identity_match_candidate` dai link di menzione Place/Event,
conserva provenienza del link e contesto-evidenza e lascia i candidati
`unreviewed`. Gli identificativi del documento non sono verificati nel catalogo
da questo compositore; un link a HistoricalEvent non afferma partecipazione
personale né un fatto storico. Le collisioni restano visibili come candidati
separati.

`CandidateEntityRelationshipManifest` è una vista riepilogativa, non una
receipt di review e non è attualmente accettato da
`documents preview-review-wizard`. Lasciare il set `unreviewed`; per Place/Event
usare il manifest specifico prodotto dai rispettivi preview. Non dichiarare
review completata finché non esiste una receipt riferita agli artifact esatti.

Prima di passare alla review, spiegare in breve cosa è stato generato, dove si
trova la preview e che cosa resta da decidere. Le candidate e i conteggi non
sono conferme storiche; link e aggiornamenti non modificano l'entità canonica.

## 4. Raccogliere le decisioni nel wizard

Avviare il wizard con il manifest della preview e un nuovo percorso per la
receipt:

```powershell
memoria documents preview-review-wizard `
  --manifest <percorso-manifest> `
  --output <percorso-nuova-receipt>
```

Il wizard mostra un candidato alla volta, la corrispondenza e la provenienza
disponibile. Chiede reviewer, decisione, nota facoltativa e conferma finale. Solo
la persona che revisiona sceglie se accettare, respingere o chiedere altre
evidenze. Uscita o mancata conferma non scrivono la receipt. La receipt registra
decisioni e hash per audit; non autentica il reviewer e non applica modifiche
canoniche.

Non usare `preview-review-template`/`preview-review-record` come procedura da
assegnare all'utente e non chiedere decisioni via JSON o testo ambiguo. Se il
wizard non è disponibile, fermare il passaggio di review e delimitare un
incremento CLI per colmare la lacuna; non inventare decisioni.

## 5. Chiudere il passaggio

Riportare il percorso degli artifact, l'esito del wizard e i limiti della
fonte. Se la review è ancora pendente, lasciare le candidate `unreviewed` e
indicare il comando esatto per riprenderla. La chiusura di T48 non autorizza
claim canonici, merge o pubblicazione. T49 resta un percorso separato: fixture
e preview non valgono come ricerca/review reale né come autorizzazione a
eseguire nuove query.

### Decisioni umane: una per volta e con contesto

Quando manca un'autorizzazione o serve scegliere una candidata, presentare una sola decisione per messaggio. Includere il contesto necessario: persona/profilo in esame, fonte abilitata, tentativo e query esatti, cosa è già stato eseguito, risultati candidati già presenti e cosa l'autorizzazione sblocca. Separare la valutazione di utilità dell'action (`BUONA`/`DUBBIA`/`INUTILE`) dall'autorizzazione alla ricerca e dalla risoluzione dell'identità. Registrare il perimetro letterale della risposta: un sì puntuale non si estende per analogia, mentre un mandato di campagna valido consente la selezione delle query e risorse comprese nello scope, come definito all'inizio del playbook. Dopo la decisione, eseguire solo il perimetro autorizzato e comunicare run/artifact e prossimo comando CLI. Se non serve alcuna decisione, proseguire con il prossimo passaggio già autorizzato.

### Aprire la review da un handoff completo

`memoria review claims-wizard --handoff <run>/review-handoff.json --output <nuova-receipt.json>`
apre direttamente la consegna di `claims-prepare`. `--handoff` e `--manifest`
sono alternative esclusive. Il percorso `--manifest` conserva il contratto esistente.
Prima della prima domanda il wizard verifica tipo, versione, flag, riferimenti
SHA-256 obbligatori e opzionali e coerenza con la queue, inclusi catalogo,
profilo, documento, citazioni e confronto con trascrizione. File mancanti,
output intermedi senza handoff finale e artifact alterati bloccano la review.
Alla conferma finale ripete la verifica e conserva nella receipt il riferimento
`review_handoff` con path e hash. Gli hash attestano integrita rispetto alla
consegna locale, senza autenticare autore o correttezza storica.

## Recovery offline del ledger di campagna

Dopo un'interruzione, usare il ledger originale con
`memoria bibliography campaign-audit --database <ledger.sqlite> --campaign-id <id>`.
La verifica controlla integrità SQLite, mandato, versioni del checkpoint e
prenotazioni. Per confrontare i report usare
`memoria bibliography campaign-recover --database <ledger.sqlite> --campaign-id <id> --run-root <run>`.
L'anteprima non modifica il ledger e non autorizza la rete.

Dopo aver verificato che nessun runner sia in esecuzione, aggiungere
`--apply --confirm-quiescent --backup-dir <nuova-directory-esterna-al-run>`.
Il comando salva un backup SQLite e copie degli artefatti verificati prima
di aggiornare gli stati. Conserva tutte le prenotazioni. Un'esecuzione senza
report verificabile resta indeterminata e non può essere ripetuta. Un errore
di integrità o un report incoerente richiede NO-GO. Dopo il recovery verificare
lo stato con `campaign-status` e usare lo stesso mandato e budget per eventuali
nuovi tentativi autorizzati. Non riutilizzare query o URL già prenotati.
