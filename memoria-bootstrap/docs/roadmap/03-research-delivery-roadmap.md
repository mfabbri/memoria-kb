# Research delivery roadmap — consolidamento 2026-12-13

## Obiettivo attivo — contratto host RCP (mandato tecnico esplicito)

Implementazione offline del contratto provider-neutral host/RCP completata
nel worktree `feat/rcp-host-contract-operational-readiness`: input JSON
versionato con mandato originale, autorizzazione, interpretazione strutturata,
scope fonti, restrizioni e budget; risposte LLM vincolate al digest del
contesto; resume esatto e lineage di continuazione senza trasferimento budget.
Verifiche mirate: 82 test e 10 sottotest passano; Ruff passa. Non sono state
effettuate richieste live né scritture canoniche.

La certificazione live resta sospesa: il playbook
`playbooks/online-source-research-review.md` descrive ancora il ledger host
esterno e non è incluso nell'allowlist documentale AgentOps di questo
incremento. Allinearlo e completare la review finale prima di dichiarare
operativa la procedura live. La proposta RCP sottostante è quindi superata
per il perimetro del contratto host, ma non costituisce certificazione del
percorso di ricerca online.

## Proposta di abilitazione R2/R3 — Research Control Plane

RCP-0–RCP-4 (T174–T177 proposti) mira alla ripresa autonoma della
ricerca Purocielo/Galassi/Tozzi con memoria, mandato, budget e checkpoint
persistenti. [Roadmap di implementazione](04-research-control-plane-roadmap.md)
e [criteri di certificazione](../research-control-plane-certification.md).
La domanda scientifica resta aperta; non si cambia l'obiettivo attivo né
il registro machine-readable, non si autorizza rete/OCR/apply. R23/R24
38/40 è rendiconto riferito da verificare sui ledger operativi; nessun esito
storico aggiunto. La proposta non modifica il contratto operativo vigente.

## Obiettivo attivo — documenti Galassi, 26 dicembre 2026

Il [rapporto offline](../reports/galassi-documenti-consolidamento-offline-2026-12-26.md)
separa i passaggi già registrati dalle lacune bibliografiche e cronologiche.
T170–T173 recupera selettivamente il codice locale di discovery OCR, conserva
le letture diagnostiche non vuote senza promuoverle, confronta i risultati con
lo Evidence Store in sola lettura e richiede un checkpoint locale prima di un
dispatch esterno governato. L'indice derivato si aggiorna soltanto su comando
esplicito. Nessuna scansione o scrittura sul corpus operativo è stata eseguita
in questo worktree; nessun claim canonico è stato creato. Prossimo passo:
verificare gli originali Galassi e completare l'identificazione dell'edizione
nel perimetro di ricerca autorizzato, senza nuove richieste di rete finché non
è fornito un budget.

## Incremento tecnico — discovery locale delle trascrizioni

Mandato utente del 23 dicembre 2026. Implementati inventario cumulativo,
indice derivato FTS5 con ranking BM25, discovery per obiettivo e confronto
con Evidence Store in sola lettura. Il dispatch governato richiede un
checkpoint locale aggiornato oppure un'eccezione motivata nel mandato.
Nessuna promozione canonica o nuova OCR.

Certificazione automatica a scatola nera sul corpus locale completata.
La scansione ha trovato 117 trascrizioni e 35 varianti o segmenti da un
manifest pilota, per 115 identità documentali indicizzate. Il secondo
aggiornamento ha restituito 0 aggiunte, 0 modifiche e 0 rimozioni. La ricerca
«Purocielo, ottobre 1944» ha restituito 0 passaggi. «305 Infanterie, marzo
1945» ha restituito 14 passaggi con hash degli originali verificato, assenti
dall'Evidence Store. I risultati restano candidati da verificare. La copertura
riguarda il testo disponibile e riconosciuto dai contratti locali, con varianti
pilota che possono duplicare la stessa pagina. Nessuna conclusione storica
negativa deriva dall'esito Purocielo.

La procedura CLI è nel playbook di ricerca online. Il gate verifica il
checkpoint del dispatch governato, mentre la pertinenza delle query e la review
restano responsabilità della ricerca. I mandati devono indicare
`memory.local_corpus_index` per abilitare il dispatch dopo la discovery.
La revisione indipendente in sola lettura ha superato 15 test mirati.
Il gate copre il dispatch governato con costo positivo e verifica il
fingerprint del checkpoint. La pertinenza delle query e la discovery
bibliografica offline restano affidate al playbook. Date e luoghi non sono
filtri strutturati in questo incremento.

<!-- memoria-ops:status:start -->
**R2/R3, ricerca locale del 23 dicembre 2026.** Inventario CLI di 2.077 immagini, comprese 912 nella cartella RH 20-14_46 e 108 in RH 26-305_28_305. La verifica visiva di RH 20-14/46, immagine 0031, pagina 2, ha individuato un riferimento contestuale alla 334.I.D. del 27 settembre. Fonte locale registrata e riletta, senza claim o promozioni. Nessun OCR eseguito. Copertura dei PDF e delle trascrizioni ancora da accertare.

Prossimo obiettivo storico è verificare sugli originali i movimenti e i riferimenti territoriali delle unità tra il 9 e il 18 ottobre 1944. Privilegiare le trascrizioni esistenti eleggibili e riconciliare soltanto i passaggi pertinenti con Andreoli e Balboni. T41 resta sospeso. Nessuna acquisizione online autorizzata per questa campagna.

**T167/T168 — capacità documentali indipendenti, applicate allo store operativo.** Acquisition Enrichment riusa T90 per collegare la cattura T49 a Bendini mantenendone identità e associazione. Legacy OCR Evidence Bridge ha integrato i 108 originali RH 26-305 e gli artefatti diagnostici preesistenti: 106 nuovi SourceDocument, 141 record OCR, zero incompatibilità. Dopo il gate T169, i retry hanno restituito `already_enriched` e `already_registered` senza duplicati. Retrieval finale conferma 1 associazione e 2 record per Bendini e 141 record diagnostici RH; nessuna scrittura canonica, nessuna promozione e nessuna nuova inferenza OCR. Le prove isolate indipendenti restano in `P:\Comune\Me.Mo.Ri.a\risultati\runs\document-lifecycle-legacy-ocr-20261224`; ricevute live e backup in `P:\Comune\Me.Mo.Ri.a\risultati\runs\document-lifecycle-live-20261224`.

**T169 — integrity e backup verificato.** Il gap del CLI è stato chiuso con `memoria database integrity` e `memoria database backup`: controlli read-only, online backup in nuova destinazione fuori dal repository, integrità, foreign key, schema, conteggi e hash verificati. 7 test dedicati e 27 test mirati totali passano; store operativo PASS prima e dopo gli apply. Backup pre-apply SHA-256 `0ece048e5e4c00ce3227be2e711b121b599475c83bd8d44ef1b3ca98e01a53a7`. T169 è gate operativo di sicurezza, non dipendenza funzionale fra T167 e T168.

La discovery offline già persistita non richiedeva reindicizzazione perché gli input OCR sono invariati. La pagina T36 RH 26-305-0107 resta una pista diagnostica: OCR rumoroso con riferimenti possibili a Radio London, colonne di veicoli e aree tra Parma e Bologna. Verificare visivamente originale, data e letture prima di creare evidenza candidata; nessun claim è consolidato.

Il mandato `P:\Comune\Me.Mo.Ri.a\risultati\r23-20261224-b37\mandate.json` conserva il percorso dell’indice corpus `P:\Comune\Me.Mo.Ri.a\derived_indexes\ocr-search.sqlite`. La verifica read-only `memoria corpus inventory` riporta scope full e fingerprint `82191b137da7e6da6b8a3b69b0b52ea91755d521d54322ebb36a4bd58369ee1c`; il percorso è recuperabile dal checkpoint senza ricostruire o aggiornare l’indice.
<!-- memoria-ops:status:end -->

## Stato operativo e attività

Agent Operations V2.7.1 è la baseline operativa locale consolidata.
Restano verifiche di selezione di attività alternative, runtime degli altri
profili nativi, concorrenza effettiva, governance e CI remota, e overhead
in condizioni operative reali. Queste verifiche non selezionano attività
automaticamente e non cambiano la priorità di ricerca R2/R3.

Il registro seguente ordina le attività per priorità. Solo uno stato
`executable` con autorizzazione esplicita, gate aperto e dipendenze completate
è selezionabile dal selettore tecnico. Il mandato della conversazione resta
necessario; per la selezione scientifica delle piste seguire AGENTS.md.
I gate R2/R3 di accesso e review bloccano le singole operazioni, non il
workstream intero.

## Sequenza di lavoro confermata — 2 gennaio 2027

Confermata da Marco dopo la revisione indipendente dell'intero flusso di ricerca.
Regola di Marco: lo storage è comune (il data root su pCloud) e il lavoro non
deve dipendere da un singolo computer.

È l'unica sequenza attiva: prevale sulla tabella del 31 dicembre e sugli ordini
proposti altrove in questo documento. Bastano interventi mirati: store, indice e
registro delle campagne restano e si collegano. La migrazione resta prioritaria;
i passi 2-4 la precedono per fermare la dispersione e provarne il metodo su un
caso.

| Passo | Contenuto | Si chiude quando |
|---|---|---|
| 1 | Sicurezza dello store (G41) | fatto il 2 gennaio: integrità superata, copia con lo stesso contenuto riga per riga |
| 2 | La consultazione non scarta più (G61) | test: di un PDF di 6 pagine restano il file e il testo di tutte le pagine, leggibili dall'host |
| 3 | Il ciclo vede ciò che è già in archivio (G58, G59) | a budget 0 «Rico e Tonio» trova le pagine 4 e 6 di Campanelli sullo stesso `source_document_id`; l'URL già noto dà un avviso; test negativo su un omonimo |
| 4 | Claim su Rico, Tonio e Bruno, budget 0 | claim `unreviewed` con frase, pagina e hash, poi review di Marco |
| 5 | Migrazione estesa ai testi sparsi e reperibilità dei dati (G50, G60) | ogni voce collegata, archiviata o dichiarata irrecuperabile; un comando dice dove sta ogni tipo di dato; nessun dato di ricerca necessario sta solo su un computer |
| 6 | Connettori (G57), Bundesarchiv per primo | una ricerca reale arriva a un documento registrato e a un claim |

Nessuna nuova richiesta di rete prima della chiusura dei passi 2 e 3. Finché il
passo 5 non è chiuso, non cancellare `tmp/` nel repository: alcuni claim citano
quei percorsi. I due PDF hanno copie identiche nel data root, in
`raw/online/r2-r3-20261221`.

Proposto dalla revisione e ancora da confermare: sospendere le verifiche
AgentOps aperte, l'host locale (G26) e le rifiniture della vista compatta.

La ricerca reale del 2 gennaio (passo 5 della tabella del 31 dicembre) è
riuscita solo in parte: ciclo in più passi eseguito da un host assistito, ricerca
per nome su una sola fonte, pagine lette dalle catture (G56), archivio non
riusato, nessun claim proposto. Rapporto fuori Git in
`risultati/runs/rcp-real-20270102`.

## Sequenza di lavoro confermata — 31 dicembre 2026

Confermata da Marco. Scopo: tornare a fare ricerca storica in modo quasi
autonomo. Questa tabella prevale sugli ordini proposti più sotto.

| Passo | Contenuto | Stato |
|---|---|---|
| 1 | Scelta dei campi di un profilo (G36), a completamento di G35 | fatto, provato a budget 0 |
| 2 | Chiusura delle piste dopo la review e memoria di ciò che l'host ha letto (G17, G16) | fatto, provato a budget 0 |
| 3 | Dagli esiti delle ricerche ai claim da rivedere (G23, poi G20) | G23 fatto, provato a budget 0; G20 su fixture per le pagine conservabili, caso reale da provare |
| 4 | Prova con un host isolato su un caso reale, budget 0 | fatto il 1 gennaio 2027 (soprannomi, G51); difetti in G28, G55, G56 |
| 5 | Ricerca reale con il budget autorizzato | eseguita il 2 gennaio 2027, riuscita in parte |
| 6 | Fonti con login (G25), poi host sostituibile (G26, G27) | da fare |
| 7 | Completamento della migrazione a un unico store (G50) | da fare; passo 4 della sequenza del 2 gennaio |

<!-- memoria-ops:work:start -->
```json
{
  "project_status": "R1 review conclusa con feedback residuo; R2/R3 aperti, R4–R6 successivi. MVP T29–T33 chiuso.",
  "current_focus": "R2/R3 Purocielo",
  "tasks": [
    {"id":"AO-270","state":"completed","gate":"closed","action":"V2.7 WP27-00–05 implementati localmente; UAT iniziale eseguito"},
    {"id":"AO-271","state":"completed","gate":"closed","authorization":"Mandato utente V2.7.1","action":"Continuità, selezione e contratti corretti; 33 test AgentOps, uno saltato per symlink Windows. Consulto architect 3a6680df49be44b9957c6f50a7b18d53"},
    {"id":"R1-feedback","state":"external","gate":"human","action":"Feedback o rinvio motivato dopo review Istoreco"},
    {"id":"R2-R3-review","state":"external","gate":"human","action":"Review storica delle divergenze Andreoli e Balboni e della provenienza"},
    {"id":"R2-R3-volumi","state":"external","gate":"access","action":"Consultazione delle pagine originali Galassi e Montevecchi"},
    {"id":"T41","state":"suspended","gate":"consent","action":"OCR"},
    {"id":"T27-T28","state":"suspended","gate":"consent","action":"pCloud"},
    {"id":"AO-runtime","state":"verification","gate":"host","action":"Verificare gli altri profili nativi su task autorizzati"},
    {"id":"AO-governance","state":"verification","gate":"maintainer","action":"Verificare protezioni remote e CI dalla base protetta"},
    {"id":"AO-selection","state":"verification","gate":"authorized_task","action":"Verificare selezione di attività alternative dalla roadmap"},
    {"id":"AO-concurrency","state":"verification","gate":"host","action":"Misurare la concorrenza effettiva su lavoro autorizzato"},
    {"id":"AO-overhead","state":"verification","gate":"operational_evidence","action":"Misurare overhead in condizioni operative reali"}
  ]
}
```
<!-- memoria-ops:work:end -->

Priorità: documenti reali, claim con provenance, riconciliazione, review umana
e feedback. MVP T29-T33 chiuso; T41 OCR e T27/T28 pCloud sospesi.
Il solo obiettivo corrente è `../current-next-increment.md`. Nessun task è
selezionato automaticamente; nessun consenso deriva dalla roadmap.

| Workstream | Risultato atteso | Stato |
|---|---|---|
| R1 Istoreco | Passaggi, claim, review, feedback o rinvio motivato | Incremento review concluso; feedback residuo aperto |
| R2 corpus | 10 nuovi SourceDocument utili con retrieval verificato; tre famiglie indipendenti come target | Dossier incrementato con passaggi del DOCX locale e lettura preliminare di una scheda Partigiani d'Italia già registrata; review della scheda e segnatura originaria aperte |
| R3 Purocielo | Cinque profili, dossier, lacune, review e feedback | Dossier ampliato; trascrizione manuale parziale della scheda Andreoli accettata via CLI, senza claim o promozione; segnatura/fondo, divergenze ed edizioni originali ancora da verificare |
| R4 entità | Relazioni candidate persone/luoghi/eventi/formazioni/documenti | Persistenza e retrieval delle relazioni candidate verificati sul caso Purocielo; identità e review restano aperte |
| R5 workflow | Eliminare il gap dominante osservato su casi reali | Import semantico atomico e retrieval integrato verificati sullo store operativo; review scientifica ancora aperta |
| R6 governance | KPI per documento utile, claim revisionato e dossier | Misure osservate, nessuna riscrittura dello storico |

Il collaudo operativo R4/R5 ha confermato 29 aggiornamenti candidati,
12 relazioni, 2 patch conservate come artefatti e 13 originali o manifest.
La ripetizione ha inserito zero record. I 55 record Purocielo preesistenti
conservano ID e hash; i 60 profili dell’indice sono rimasti invariati.
Quattro riferimenti documentali restano irrisolti. Backup verificato prima
dell’importazione. Nessuna promozione o applicazione canonica.

### Integrazione operativa R2/R3 — memoria cumulativa

Il collaudo offline del ciclo cumulativo è completato. Sullo store operativo
sono state inserite 8 associazioni documentali candidate per
`research:purocielo:campagna-20261222`. Retrieval CLI indipendente e ripetizione
dell'apply confermano 8 fonti recuperabili, 0 nuovi inserimenti alla ripetizione
e stati unreviewed ed excerpt_only. I 55 record Purocielo e i 56 R4/R5 conservano
gli hash; i 60 profili e l'indice restano invariati. Nessun claim o relazione
storica aggiunti. R2/R3 scientifico resta aperto per le verifiche già indicate.

## Baseline verificata e riferimenti

R1: `r1-istoreco-human-review-20261213` completed/passed nel planner storico.
Run esterno `istoreco-r1-human-review-20261213`: `receipt-direzione-ospedale.json`
e `receipt-attivita-infermeria.json`, due `accept_candidate` con hash conformi
secondo l'operatore. Documento `bibliography:istoreco_cne:089fef101b4c282b1290`,
PDF p.13 (stampata 7), offset 44719–44937. Nessuna promozione, risoluzione di
identità o scrittura canonica; Gerolamo non equivale a Dino Andreoli. Data di
assunzione direzione e rapporto ospedale/infermeria aperti. Feedback o rinvio
motivato da registrare separatamente; non ripetere le review. Non riusare
implicitamente l'approvazione Istoreco scaduta/limitata.

R2a: ricognizione preliminare con CLI, catalogo `database/evidence.sqlite`
13.291.520 byte; intake 8 directory, processati 30; zero file al primo livello
non significa corpus vuoto. SourceDocument unici, duplicati, testo e review
per fonte: unknown. Partigiani d'Italia, documenti militari tedeschi, Ca' di
Malanca, Istoreco, Lemmes, dataset Storia e Memoria Bologna e dossier Andreoli/
Balboni già individuati per nome; non assumere contenuto, indipendenza o
registrazione. Dati riportati dall'operatore, non audit diretto del corpus.

R2/R3 sessione 2026-12-13: run e artifact esterni sono documentati in
`../current-next-increment.md` sotto «Esito verificabile della sessione».
Una copia hash-identica del DOCX locale è stata estratta in run isolato e
indicizzata in un dossier preliminare con cinque locator verificati; resta
`unreviewed`, non eleggibile a claim e con provenienza originaria ignota.
La discovery per Galassi ha trovato record Open Library e una scheda SBN
concordanti su autore, titolo e ISBN (SBN `IT\\ICCU\\RAV\\0327893`), senza
verifica del testo o della disponibilità. Internet Archive ha restituito zero
record per i due titoli esatti; Google Books ha risposto 429 e il consumer ha
fermato quel run. Il titolo Montevecchi resta senza copia identificata.
Nessun SourceDocument operativo, claim, decisione di review, feedback o
modifica canonica è stato creato. Prossimo: verificare accesso locale a Galassi,
poi definire eventuale query mirata per Montevecchi con consenso specifico.

Verifica e ricerca richiesta 2026-12-16 — Galassi, ISBN `88-86946-18-X`,
localizzazioni SBN `MO0155` e `RE0111`. Il riuso è stato verificato
staticamente tramite il launcher `memoria` e il codice esistente.
`memoria sources online run` usa `profiles_runner.py` e connettori per i
profili archivistici; `playwright_form_executor.py` e
`authenticated_session.py` sono integrati nel connettore uniforme, non nel
sottosistema bibliografico Z39.50. `memoria bibliography z3950-search` è la
route già implementata per OPAC SBN, con host/database vincolati a
`opac.sbn.it`/`nopac`, una Search per run e Present limitato da `max_records`.
Il registry non dichiara profili per i cataloghi locali MO0155/RE0111.

Verifica interattiva read-only dei cataloghi pubblici, query ISBN esatta:

- BiblioMo ha restituito la scheda `MOD00329265`, *Partigiani nella linea
  gotica*, Nazario Galassi, University Press Bologna, 1998. Nella scheda,
  selezionando `MODENA-Istituto Storico Resistenza` (MO0155), sono comparsi due
  esemplari entrambi `Documento disponibile`: inventari `10430` e `15600`,
  collocazioni rispettivamente `945.091 6 GALA 23` e `945.091 6 GALA`.
- La pagina ufficiale della Biblioteca Istoreco rimanda al catalogo del
  Sistema Bibliotecario Reggiano. Una prima verifica sul vecchio host
  `opacrea.bsre.it` non era conclusiva: il suo selettore non esponeva Istoreco.
  Ripresa la ricerca sul catalogo corretto `opac.provincia.re.it`, l'ISBN ha
  aperto la scheda `RE202245900`, *Partigiani nella linea gotica*, Galassi,
  University Press Bologna, 1998. La localizzazione è “REGGIO EMILIA,
  BIBLIOTECA ISTORECO”; la pagina mostra 1 copia per prestito, 1 disponibile,
  inventario `1098`, collocazione `RES-IT GALASSI 1998`, nota `1 v.`.

Esito: ricerca del posseduto completata per entrambe le localizzazioni. MO0155
ha due copie disponibili (inventari `10430`, `15600`); RE0111 ha una copia
disponibile (inventario `1098`). La precedente dicitura di blocker per RE0111
derivava dall'uso del vecchio endpoint ed è superata dal controllo nel catalogo
corretto. La route browser bibliografica esistente non è integrata nella CLI
`memoria`; per questa verifica limitata è stata usata la navigazione read-only.
Non è stato eseguito un nuovo attempt Z39.50; nessun componente nuovo, download,
SourceDocument o claim prodotto.

Aggiornamento ricerca R2/R3 2026-12-16: il dossier incrementale è in
`../reports/r2-r3-purocielo-increment-2026-12-16.md`; l'obiettivo corrente è
descritto in `../current-next-increment.md`. `memoria documents text-extract`
ha riletto il testo del DOCX nel run esterno del 13 dicembre e confermato ID,
lunghezza 122.056 e digest testo già registrati. `memoria documents
mention-preview` ha prodotto 30 chunk e 679 segmenti, claim extraction
disabilitata. Sono stati individuati passaggi attribuiti a Galassi p. 336,
Montevecchi pp. 34 e 55, p. 361 con attribuzione da verificare, Galassi p. 364
e Montevecchi p. 76, con locator e divergenze registrati nel dossier. Sono
citazioni di una rielaborazione locale, non evidenze indipendenti delle opere.
`register-local-source` in preview ha restituito `WinError 5 Access denied`
sull'input DOCX; nessuna registrazione o claim è stata applicata. I report
Open Library/Internet Archive/Google Books autorizzati sono stati consultati
senza nuove query. Google Books si era arrestato a HTTP 429 prima della query
Montevecchi. Nessuna nuova fonte primaria, review o decisione canonica. Galassi
resta dipendenza esterna per consultazione/riproduzione delle pagine; bozza
indirizzata alla Biblioteca Istoreco preparata ma non inviata.

Continuazione R2/R3 offline: la preview CLI della route `mvp_purocielo` ha
identificato sei immagini di profili Partigiani d'Italia per Andreoli Dino e
Balboni William, tutte senza testo processato. OCR T41 resta sospeso e non è
stato eseguito. Una nuova `documents mention-preview` sul testo DOCX esistente
ha individuato ulteriori passaggi attribuiti a Montevecchi pp. 39–40 e 49
(Ca' di Gostino e Ca' di Marcone, 11 ottobre), riportati nel dossier
incrementale con locator. `retrieve-matches` ha raggiunto il JSON corretto ma
si è fermato perché la receipt non è indicizzata nel catalogo. Il dossier
resta un insieme di citazioni da rielaborazione locale non indipendente;
nessun nuovo SourceDocument o claim è stato registrato. È stata predisposta
una proposta di un solo attempt Google Books su Montevecchi, non eseguita in
attesa di autorizzazione specifica.

Aggiornamento 2026-12-19: il nuovo attempt Google Books autorizzato per il
titolo Montevecchi ha consumato una richiesta e fallito con PermissionError
locale del proxy, senza risposta HTTP; nessun retry. Su autorizzazione
condizionale dell'utente, il batch OCR CLI ha processato sei immagini
Andreoli/Balboni, zero errori tecnici; i sei testi automatici sono tutti
low_confidence. La lettura visiva preliminare di una scheda per Dino Andreoli
riporta caduta il 12-10-1944 a Cà di Malanca in combattimento. È un nuovo
passaggio documentario attribuito a una scheda Partigiani d'Italia già stored
ma unreviewed; il documento immagine derivato ha claim_eligible=false. Non è
stato creato EvidenceClaim. Dossier incrementale aggiornato con hash e ID,
dipendenza dalla review umana e ricerca della segnatura originaria.

Aggiornamento tecnico e bibliografico 2026-12-19: documentata in
`memoria-knowledge/engineering/http-tls-transport.md` la root cause del
fallimento TLS locale. Verificato l'helper HTTP condiviso e centralizzato il
trasporto urllib con SSLContext client applicativo, certificati di sistema,
hostname e certificato verificati, diagnostica fase/stack sanificata e retry
429 opt-in limitato a un solo GET/HEAD con `Retry-After`. I test mirati
passano (18 test e 10 subtest). La suite completa non raccoglie 17 moduli per
import tra test non risolti e Pillow privo di `_imaging`; questi errori di
ambiente sono fuori dal perimetro dei test di trasporto.

Come fallback bibliografico già previsto, una sola query OPAC SBN Z39.50
`ti="La battaglia di Purocielo"` ha completato il run
`P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-titolo-montevecchi-sbn-20261219`.
Un record trovato su cinque, tre letti: ristampa 1993 identificativo ICCU
CFI 0261559, edizione 1987 identificativo CFI 0106963 e record 2025 RAV
2202563. I record del 1993 e 1987 riportano 109 pagine e quattro tavole; il
primo attribuisce il volume a Ferruccio Montevecchi e cita il Centro
residenziale Ca' di Malanca. La trascrizione SUTRS presenta artefatti di
codifica nei caratteri accentati e nell'iniziale del titolo. Le localizzazioni
sono metadati di catalogo, non prova di disponibilità o accesso al testo.
Run e ispezione restano unreviewed e `claim_eligible=false`; nessun documento
o claim creato. Google Books e le ricerche esatte IA/Open Library non sono
state ripetute.
R2b precedente: proposta offline 7 query, 3 fonti (memorie_locali, atlante_stragi,
storia_memoria_bo), 60 tentativi, 10 MiB, 10 candidati, 1800 s, zero retry.
Windows ha validato il piano a zero invocazioni AI/rete. Nessun enforcement
multi-fonte dimostrato e nessuna autorizzazione live. Il piano e i contratti
sono conservati nel commit `d596412` (link sotto); non sono runtime attivo.
G8 è rinviato: usare route supportate e gate esistenti; non aggirarli e non
imporre una campagna universale per iniziare R2/R3. PR #3 non integrata: preview
e gate negativo, nessun executor positivo dimostrato. Il gate precedente
ha dato falso positivo con tre test, non va usato come evidenza di completamento.

## Backlog misurato (non selezionato)

| Gap | Trattamento |
|---|---|
| G1 | Inventario SourceDocument unici/testo/duplicati/review: solo se necessario sul caso reale; verificare CLI esistente |
| G2 | Provider esplicito locale; pCloud sospeso, nessuna rete implicita |
| G3 | Startup precedente 185.648 input+output, 85.759 non cached in tre sessioni, zero worker; prima osservazione ~19.260 non cached; non attribuire causalità per componente. Sviluppo nativo Luna/low, costi da osservare solo su lavoro utile |
| G4 | Nessun LLM per operazioni deterministiche; CLI indipendente |
| G5 | Review R1 riconciliata nel planner storico; nessun secondo stato di esecuzione |
| G6 | PowerShell portabile già verificato; mantenere PATH temporaneo, non allentare sandbox |
| G7 | Staging selettivo; preservare log/segreti/corpus esterni |
| G8 | Budget trasversale, accesso/diritti e query territoriali; estendere solo quando necessario per una fonte concreta |
| G9 | `documents text-extract` salta i PDF immagine (`skipped_unsupported_media_type`) lasciando `claim_eligible: true` con testo vuoto: verificare il flag prima di usare questi output |
| G10 | Corretto il 30 dicembre: le azioni riuscite lasciano la pista `open`; la chiude solo una valutazione `stop` persistita |
| G11 | Corretto il 30 dicembre per il testo: `local-corpus-read` e `rcp-public-consult` lo restituiscono all'host; `local-evidence-document` ed `evidence-context` continuano a dare solo ID e hash |
| G12 | RCP: ridotto il 30 dicembre con `research run --max-request-chars` (vista compatta); non provato con un modello locale. Il peso senza l'opzione resta |
| G13 | RCP: `action_payloads` descrive ricerca, lettura e consultazione; gli altri runner restano senza schema del `payload` |
| G14 | Workspace isolato: un indice clonato con altra radice è rifiutato, serve reindicizzare; output CLI non UTF-8 su Windows |
| G15 | Corretto il 30 dicembre: l'esito di un ciclo non toglie l'attesa di review e non riapre piste chiuse |
| G16 | Corretto il 1 gennaio 2027 su fixture (`earlier_outcomes`). Rilievo originario: RCP: richiesta e `stop` vedono solo gli esiti dell'ultimo checkpoint, e una proposta di pista non ne porta: l'host perde ciò che ha letto e le piste lavorate prima non sono valutabili |
| G17 | Implementato il 1 gennaio 2027 su fixture (`research track-review`; le ricerche non aprono l'attesa). Rilievo originario: RCP: nessun comando chiude l'attesa di review di una pista; dopo la review umana resta `awaiting_review` e blocca lo `stop`. Priorità 1 |
| G18 | RCP: `local-corpus-read` non offre la pagina precedente o successiva; il 30 dicembre la p.349 di Galassi è stata letta solo perché la ricerca l'aveva restituita |
| G19 | Corpus: l'OCR può perdere parole senza indicare dove (p.350: «Ca' di Marcone», letto sull'immagine e assente dal testo); una ricerca per quel nome non trova la pagina |
| G20 | RCP: le pagine acquisite (`rcp-public-document-acquire`) possono sostenere claim e review anche sulla pista in attesa (1 gennaio 2027, su fixture; solo `cidra` e `istituto_parri`). Le pagine solo consultate restano senza percorso: conservarle richiede il permesso di acquisizione della fonte |
| G21 | Test intermittente `test_concurrent_action_retries_publish_one_request` (`PermissionError`); visto di nuovo il 31 dicembre in una suite completa e nella controprova, passa rieseguendo il file; ricomparso nella suite completa del candidato G35 (PR #72), superata al secondo giro; causa non indagata, riguarda l'unicità della richiesta |
| G22 | Vista compatta: fra i risultati esclusi per spazio la stessa pagina può comparire due volte |
| G23 | Consolidamento: l'esito di una campagna RCP non diventa claim candidati `unreviewed`; per il corpus non c'è un'azione del ciclo che li produca (web: G20) |
| G24 | Chiuso il 31 dicembre per la consegna: un host isolato ha ricevuto i claim registrati prima di ogni ricerca (`recorded_evidence`, indice più `--recorded-profile`). Documenti e letture senza claim restano fuori (G16, G23) |
| G25 | Fonti con login: il ciclo rifiuta ricerca e acquisizione su fonti con `auth` (`partigiani_italia`, `bundesarchiv_invenio`, `tna_wo417`, `tna_hs9`); fuori dal ciclo il comando esiste (`memoria sources online run --ensure-authenticated-session`, precisato il 1 gennaio 2027; sessione non riprovata): i connettori del runner profili non sono collegati alle azioni RCP |
| G26 | Host intercambiabile: solo host Claude provati il 30 dicembre; l'uso del ciclo si apprende dal playbook e non dalla sola richiesta; adattatore Ollama sul branch `feat/rcp-local-host-adapter` (`42be25d`), non integrato |
| G27 | Conclusioni dell'host: nulla richiede la frase che sostiene una conclusione né quelle contrarie; nella prova cieca il luogo è risultato sbagliato con il passo corretto consegnato |
| G28 | Prova cieca: `local-corpus-research` `BLOCKED` (`local_corpus_checkpoint_invalid`, `OperationalError`) rimasta `READY` fra le azioni; un primo invio senza output; causa non indagata; ricomparso il 1 gennaio 2027: tre ricerche su quattro fallite quando proposte nella stessa risposta, da sole riuscite (ipotesi da verificare: accesso contemporaneo all'indice) |
| G29 | Prova cieca: `stop` rifiutato tre volte (`track_assessment_evidence_unresolved`), chiusura con `suspend`; ipotesi non verificata: G16 |
| G30 | Riferito dall'host della prova cieca: fuori dalla radice del repository la CLI dà `Data root non configurato` |
| G31 | Riferito dall'host della prova cieca: una vista di 12.593 caratteri oltre il limite di 12.000 (`request_budget_too_small`) |
| G32 | Aperto per i claim senza review: `consolidate research-import` accetta solo documenti da file locale registrato: un documento online (`register-online-source`) non può sostenere un claim importato; la scheda Andreoli è stata registrata di nuovo con un secondo ID. Per le ricevute di review vedi G39 |
| G33 | `ci_portano_via` non è fra le `enabled_sources` del registry: la sua versione su Bergonzoni (fucilato il 20 ottobre) non è registrata come claim, solo annotata nel contesto |
| G34 | `consolidate research-retrieve` su Windows fallisce in cp1252 (profili Andreoli e Balboni) senza `PYTHONUTF8=1` |
| G35 | Consegna aggiunta il 31 dicembre: completa sul caso reale a 20.000 caratteri; a 12.000 Andreoli e Balboni perdono ancora le note sulla morte (G36). Rilievo originario: `recorded_evidence` non porta il `context` del claim: nella prova isolata l'host non ha ricevuto la nota che spiega il collegamento fra frase e luogo, né la lettura sull'immagine, e ha concluso diversamente per inferenza propria |
| G36 | `--recorded-field`: sul caso reale a 12.000 caratteri arrivano frasi e note su data e luogo di morte delle tre persone. Resta il rilievo sul limite insufficiente dopo le letture del corpus (`request_budget_too_small`, richiesti 13.613) |
| G37 | 31 record di review in formato precedente sono solo contati (`unapplied_review_record_count`). Elencabili con `research-retrieve --unapplied-reviews`: conferme firmate Marco in run di prova, nessuna su data o luogo di morte; confermate valide da Marco il 31 dicembre, non collegate a un claim |
| G38 | `required_chars` vale per quel limite esatto: con uno più alto e azioni passate i campi possono tornare omessi, sempre dichiarandolo |
| G39 | Chiuso il 31 dicembre: `research-import --receipt` importa le ricevute anche se lo store è cresciuto. Recuperate 39 decisioni (55 su 64 nello store); 9 restano fuori perché mancano file dei claim e manifest. Più decisioni sullo stesso claim o luogo restano tutte, da sciogliere con una nuova review |
| G40 | Aperto: unico store deciso. Fatti inventario (96 database), blocco dei nuovi ledger, `database compare` e archivio di quattro copie contenute. Restano cinque copie con versioni precedenti di righe e l'eventuale rimozione; ledger e registri dei runner consigliati in archivio |
| G41 | Lo store attivo sta su una cartella sincronizzata: dopo un apply del 31 dicembre un controllo ha dato `database disk image is malformed`, poi integrità superata due volte; esiste anche un file `.malformed` di giugno. Causa non accertata |
| G42 | In un workspace nuovo la prima chiamata con `--recorded-profile` risponde `recorded_profile_unknown`: il collegamento allo store nasce solo al primo giro senza l'opzione |
| G43 | RCP: `stop` non ha una disposizione per una ricerca riuscita che non trova la prova: resta `resolved` con la riserva scritta solo nella motivazione |
| G44 | `track-review` conta in `claim_count` i record, non i claim distinti (6 per 3 claim dopo la review); il riferimento di un'azione nelle `refs` è `action:action:<id>` |
| G51 | Soprannomi senza nome reale (Rico, Tito, Bob, Bruno nella p.349 di Galassi): pista di ricerca aperta dalle note di review del 1 gennaio 2027 |
| G52 | Un documento del corpus ha due registrazioni come fonte locale nello store (osservato il 1 gennaio 2027): capire quale resta valida senza perdere i riferimenti |
| G53 | La suite completa si raccoglie solo con `memoria-engine/code` e `memoria-engine/tests` in `PYTHONPATH`; con il solo `code`, come indica la skill di chiusura, quattro moduli non si importano (1 gennaio 2027) |
| G54 | Soprannomi di guerra: si registrano come claim, ma non c'è un legame candidato «soprannome in un documento → persona», con contesto (formazione, periodo) e prove, confermato solo dalla review; l'aggancio dei nomi scarta quelli di una sola parola, nessuno dei 60 profili ha alias e `nome_di_battaglia` è un campo libero. Mai collegare per sola uguaglianza del nome. Legato a G45 |
| G55 | RCP: `local-claim-propose` cerca il registry delle fonti a partire dalla cartella corrente quando il documento non è nello store; fuori dal repository il claim è rifiutato (il 1 gennaio 2027 quello su Tito). Vicino a G30 |
| G56 | RCP: nella vista compatta lo storico ripetuto cresce a ogni giro e il testo delle pagine si riduce (circa 500 caratteri nella prova del 1 gennaio 2027); 12.000 caratteri non bastano, l'host è salito a 29.000. Ostacolo per un host piccolo (G26); vicino a G31 e G36 |
| G57 | Connettori nel ciclo (chiesto da Marco il 1 gennaio 2027, anticipato rispetto al passo 6; interessano soprattutto i portali stranieri). Fatto per Partigiani d'Italia: `rcp-source-search`, provato sul sito reale (125 schede per il nome di battaglia «Rico»). Mancano: paginazione oltre le prime 20 schede, valori del filtro formazione e significato di `luogo`. Poi, in ordine: Bundesarchiv (prima provare se il login resta valido a browser chiuso; contare le richieste interne; nessuna apertura automatica del login), German Docs in Russia e ÖStA (pubblici; il primo naviga inventari), TNA (il connettore generico non fa login), OBD Memorial, Pamyat Naroda, CICR e Kriegsarchiv (la ricerca è da costruire). Dalla controprova, non bloccanti: un redirect o una pagina non riconosciuta non fermano la fonte; nella vista compatta i candidati oltre il limite non sono leggibili |
| G45 | Fusione dei doppioni di persone, luoghi ed eventi provvisori: proporre i possibili duplicati fra documenti e lasciare la decisione alla review; nessuna fusione automatica né per sola somiglianza di nome (deciso da Marco il 1 gennaio 2027) |
| G46 | Un claim proposto che non si verifica più prima dell'importazione lascia la pista in attesa: manca un comando per ritirarlo |
| G47 | Manca un indice di luoghi ed eventi noti: quelli senza claim risultano nuovi |
| G48 | I claim conservano percorso e hash dell'originale; se il file viene spostato il percorso non si aggiorna |
| G49 | `local-claim-propose` rifiuta i documenti con più immagini OCR non registrati: l'hash di una pagina non identifica il documento |
| G50 | Completare la migrazione a un unico store (chiesto da Marco il 1 gennaio 2027). Restano: cinque copie con versioni precedenti di righe (G40); 31 review non collegate a un claim (G37); 9 decisioni senza file di origine (G39); mandati nel ledger di ricerca attivo non ispezionati; rischio dello store su cartella sincronizzata (G41). Chiusura: ogni voce risolta o dichiarata non recuperabile con motivazione, inventario rifatto, nessuna nuova copia; cancellazioni solo con autorizzazione sull'elenco esatto. Ledger e registri dei runner restano separati. Da decidere anche quante copie di sicurezza datate conservare in `backup`: il 1 gennaio 2027 le cartelle erano 15 (344 MB), di varia origine; fino alla decisione al massimo una copia per sessione |
| G58 | RCP: un documento già nello store può restare invisibile (caso Campanelli, 2 gennaio 2027: riscaricato e dato per mancante). La ricerca locale interroga l'indice dei testi e non lo store; l'indice dei claim registrati non mostra fonte né documento; prima di una consultazione si controllano solo gli URL della stessa campagna. Attesi: elenco compatto dei documenti registrati (ID, titolo, fonte, URL, testo disponibile) e avviso, non blocco, se l'URL è già presente. I documenti registrati come file locale possono non avere URL: il confronto deve usare anche l'URL citato dai claim e, dopo il download, l'hash. Cause lette nel codice, da riprodurre con un test |
| G59 | I PDF registrati non hanno testo indicizzato e la ricerca locale non li trova. Rendere cercabile il testo legato al `source_document_id` esistente, a partire da Campanelli; contare quanti altri documenti sono nello stesso stato |
| G60 | Reperibilità dei dati (chiesto da Marco il 2 gennaio 2027): non si deve cercare fra le cartelle di pCloud per sapere dove stanno database, documenti e risultati. Attesi: la CLI risolve lo store attivo senza percorso scritto a mano e un solo comando o documento elenca dove sta ogni tipo di dato |
| G61 | La consultazione di un PDF conserva solo la prima pagina e al massimo quattro con i termini cercati, e scarta il file (`source_consultation.py`). Nella prova del 2 gennaio è rimasta fuori la pagina 6 di Campanelli, che nomina Rico e Tonio fra gli scomparsi. Conservare file e testo intero, verificando le condizioni della fonte |

G10–G14 vengono dalla prova offline RCP del 30 dicembre su Galassi p.350
(budget 0, workspace isolato, nessun claim). Budget, scope, checkpoint e
sospensione per review hanno tenuto; la conduzione autonoma non è verificata.
G15 e G16 sono stati riprodotti su fixture durante la correzione di G10; G17 è
emerso dalla lettura del codice durante la correzione di G15.

### Prova alla cieca e considerazioni del 30 dicembre

Scopo confermato da Marco: coordinare la ricerca con un modello più piccolo ed
eseguibile in modi diversi (Codex, Gemini, modello locale). La CLI non deve
ragionare da sola; host e CLI insieme devono reggere la sostituzione dell'host.

Prova: host Sonnet senza contesto, mandato con i soli tre nomi (Andreoli,
Bergonzoni, Balboni), solo `research run`, budget 0, nessun claim o review.
Scambi in `risultati/runs/rcp-cieca-20261230/`. 16 risposte, circa 15 minuti.

- Data corretta (11 ottobre 1944); luogo errato: Piano di Sopra invece di Ca'
  di Marcone, benché la p.349 fosse stata consegnata per intero.
- Cecità parziale: l'host vedeva indice di memoria e titoli dei commit (p.350,
  «Bergonzoni divergence», «Galassi case»). La prossima prova va isolata.
- Nessun testo letto dall'host collega «Saetta» a Bergonzoni: lo ha dedotto
  dall'ordine dei nomi.
- Ha riportato per Andreoli la scheda «12-10-44 a Cà di Malanca». Non è nuova:
  gli incrementi del 19 dicembre qui sotto la registrano, con una terza versione
  (Storia e Memoria, 13-10 a Brisighella). Il ciclo non le ha passato quel
  lavoro (G24).

Considerazioni da non perdere, ordine di lavoro ancora da decidere con Marco,
che ha altre preoccupazioni da discutere prima di sostituire Claude come host:

1. Consolidare (G23, G24, G20, G17): claim candidati `unreviewed` con
   documento, pagina e frase verificata dalla CLI; restituirli all'host per
   persona con divergenze e stato di review, senza attendere la review; la
   review umana aggiorna stato e pista. La verifica della frase non scopre un
   errore di interpretazione come quello della prova: serve la review.
2. Fonti autenticate (G25), proposta iniziale `partigiani_italia`: login fatto
   dall'operatore in un terminale separato; il ciclo usa solo la sessione
   aperta e l'host non vede credenziali o cookie; autorizzazione per fonte nel
   mandato e richieste nel budget; sessione scaduta = blocco senza retry;
   verificare prima le condizioni d'uso; le schede trovate vanno conservate
   come documenti identificabili. Accesso odierno non provato.
3. Host intercambiabile (G26, G27): la prova cieca come riferimento per ogni
   host (turni, risposte respinte, pagine trovate, errori di interpretazione),
   istruzioni uguali per tutti, poi adattatore Ollama e prova con un 14B.

Primo incremento proposto, non autorizzato: punto 1 sul caso della prova; riesce
se una seconda campagna riceve le versioni su Andreoli senza cercarle di nuovo.

## Gate e metriche

Per rete/acquisizione rispettare il playbook `../playbooks/online-source-research-review.md`,
registry, strategie, diritto d'accesso, perimetro/limiti effettivi e consenso
di campagna o puntuale secondo il contratto vigente. Discovery, acquisizione, review e apply sono distinti; nessun risultato
generico diventa fatto. `no_results` non prova assenza. Run esterni, documenti
identificabili, claim unreviewed con provenance, decisione umana, preview
verificabile, niente apply implicito. Fixture non equivalgono a risultati reali.
Target del primo ciclo: 10 documenti utili, 3 famiglie indipendenti, 5 profili,
30 claim candidati, 15 decisioni umane, 5 feedback (2 con nuova evidenza),
zero promozioni non autorizzate. Target non sono quote da forzare. Baseline
unknown non equivale a zero. Misurare costo per risultato reale, non PR.

Lo storico integrale, inclusi i piani e la diagnostica AgentOps, resta in
Git: https://github.com/mfabbri/memoria-kb/tree/d59641208512d4e068c5e216a269a68ec68451cf/memoria-bootstrap. Le roadmap 00–02 sono storico tecnico.

Stato R2/R3 al 2026-12-19: dossier aggiornato con fallback SBN e bozza non inviata al Centro Ca' di Malanca. Il confronto offline ha stabilito che le edizioni SBN 1987 e 1993 sono entrambe compatibili con le pagine citate e non individua quale sia nel DOCX. Prossimo gate: verifica umana dell'edizione (frontespizio/colophon), dei passaggi citati e accesso alle pagine originali; nessun claim è stato registrato.

Incremento R2/R3 successivo: svolti cinque controlli visivi sugli artifact immagine già acquisiti, registrati nel dossier incrementale. La scheda digitale Andreoli riporta chiaramente 12-10-1944 a Cà di Malanca in combattimento; gli altri controlli non producono nuovi passaggi sull'evento. OCR resta low_confidence, immagini unreviewed, nessun claim. Il prossimo gate è review umana e reperimento della segnatura/fondo, oltre all'accesso alle pagine originali.

Incremento offline successivo: estratte via CLI quattro righe Storia e Memoria già incluse nella route locale. La riga Andreoli Bologna 336 riporta 13-10-1944 a Brisighella, in divergenza dalla scheda manoscritta che riporta 12-10 a Ca' di Malanca. Una riga Andreoli Ravenna 178 ha nascita e formazione discordanti e va trattata come possibile omonimia. La riga Balboni Ferrara 149 riporta disperso dopo combattimento a Puro Cielo presso Brisighella, in coerenza parziale con la scheda che reca “Disperso”; l'indipendenza delle fonti non è accertata. CLI mention-preview: 4 documenti, 7 segmenti, 13 menzioni; claim extraction disabilitata. Nessun claim o promozione.

Aggiornamento R2/R3 2026-12-19: individuato il report d'acquisizione originale nel run `andreoli-partigiani-cognome-nome-20261128`; l'utente ha completato il transcription-wizard per la prima immagine Andreoli. Receipt review-only accettata, parziale e con identità non autenticate; claim e scrittura canonica restano disabilitati. La trascrizione ripete il dato del 12-10-44 a Cà di Malanca della medesima scheda, quindi non aggiunge una fonte indipendente. La receipt riporta un ambito più ristretto del testo prodotto e richiede cautela interpretativa. I prompt CLI sono stati chiariti e coperti da test offline. Nessun SourceDocument/EvidenceClaim aggiunto; segnatura/fondo e divergenze storiche restano aperti.
Incremento R2/R3: confronto CLI offline di quattro righe Storia e Memoria e schede digitali. Dossier ora distingue la divergenza Andreoli (12-10 Ca' di Malanca contro 13-10 Brisighella), possibile omonimia nella riga Ravenna, assenza di dettagli evento nella riga Bologna Balboni e attestazione di Balboni disperso dopo combattimento a Puro Cielo nella riga Ferrara, confrontata con la scheda visiva “Disperso”. Provenienza e indipendenza restano non verificate. `documents mention-preview` 4 documenti, 7 segmenti, 13 menzioni, claim extraction disabilitata. `text-extract` del CSV legacy si arresta su `raw_file_missing`; il file esiste, ma il sidecar non lega `raw_file` e il CSV è seed legacy non eleggibile a claim. Nessun SourceDocument o claim aggiunto. Serve decisione umana e accesso alle fonti originarie.
Esito dei primi tentativi CLI, poi superati: `pilot_documents.json` era un elenco pilot senza `acquired_documents_summary.items`. La lettura sandbox del percorso `P:` falliva con `WinError 5`; l'esecuzione autorizzata superava il problema di accesso e mostrava il successivo errore di formato. Una ricerca mirata iniziale nei soli run di processing non aveva trovato il report. La ricerca estesa per ID immagine nel workspace ha individuato il report conforme `risultati\runs\andreoli-partigiani-cognome-nome-20261128\run.json`; l'utente ha poi completato il wizard. Sono due condizioni distinte, accesso al percorso e input scelto. Nessuna configurazione di sicurezza è stata modificata.

Follow-up R2/R3 2026-12-19: l'utente ha completato una seconda receipt CLI, parziale e review-only, per il ciclo operativo, con testo `dal 18-6-44 al 12-10-44`. La prima receipt resta immutata. L'utente conferma la qualifica iniziale `31-6-44`, da conservare letteralmente e annotare come data calendariamente impossibile. Procedura e semantica dei prompt sono documentate nel dossier; il test offline `test_document_transcription_review.py` ha superato 12 casi. Nessun claim o nuovo SourceDocument.

Aggiornamento R2/R3 2026-12-19: individuato il report d'acquisizione originale nel run `andreoli-partigiani-cognome-nome-20261128`; l'utente ha completato il transcription-wizard per la prima immagine Andreoli. Receipt review-only accettata, parziale e con identità non autenticate; claim e scrittura canonica restano disabilitati. Il confronto visivo orientativo mostra leggibili nascita 17-5-1920, morte 12-10-44 e Cà di Malanca. La receipt iniziale conteneva errori nelle date del ciclo operativo, poi corrette in una seconda receipt parziale e separata. L'utente conferma chiaramente 31-6-44 per la data iniziale della qualifica, da conservare letteralmente pur essendo impossibile nel calendario. Nessun SourceDocument/EvidenceClaim aggiunto; segnatura/fondo e divergenze storiche restano aperti.

### Resilienza del ledger di ricerca

La CLI dispone di audit e recovery offline delle finalizzazioni interrotte.
Il gate di ripresa richiede integrità SQLite, coerenza dei checkpoint e
riconciliazione dei report con le prenotazioni. Gli stati indeterminati
mantengono il debito. Procedura e limiti nel playbook di ricerca online.
