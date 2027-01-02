# Obiettivo corrente — non perdere e far vedere ciò che è già in archivio

Ordine confermato da Marco il 2 gennaio 2027 dopo la revisione indipendente del
flusso di ricerca; passi e criteri nella
[roadmap 03](roadmap/03-research-delivery-roadmap.md). Lo store delle prove è
`database/evidence.sqlite` nel data root (`./memoria.ps1 data-root`). Nessuna
nuova richiesta di rete prima della chiusura dei passi 2 e 3.

Fatto il 2 gennaio: integrità dello store superata e copia con lo stesso
contenuto riga per riga, in `D:/CaDiMalanca/backup/memoria-20270102-115604`. La
copia non comprende i file originali né i risultati.

**Prossimo passo:** completare il passo 1 (G41) copiando fuori da pCloud i file
originali dei documenti registrati, con hash verificati; poi il passo 2 (G61).

La ricerca reale del 2 gennaio ha usato 10 richieste su 10, è sospesa e non ha
identificato nessuno. La frase di Campanelli su Rico e Tonio era già trascritta
dal 21 dicembre (`risultati/r2-r3-correlazioni-20261221/pagine-ocr`), dove la
pagina 6 li nomina di nuovo. I tre claim di Campanelli già nello store hanno una
decisione di Marco del 22 dicembre.

# Obiettivo precedente — connettori delle fonti nel ciclo (G57)

Chiesto da Marco il 1 gennaio 2027. Primo incremento fatto: azione
`rcp-source-search` su Partigiani d'Italia, anche per nome di battaglia, descritta
nel [playbook](playbooks/online-source-research-review.md). Controprova
indipendente eseguita e correzione applicata. Prova reale con le due richieste
autorizzate: «Rico» 125 schede (lette le prime 20), «Rico» con luogo «Imola» zero;
l'ultima è registrata nella campagna come fallita perché il contatore del portale
non era ancora letto. Campagna `campaign:mandate:7650388e7a43b41af8779d1b`
(scambi in `risultati/runs/rcp-source-search-g51-20270101`), budget esaurito.
Nessun claim; Rico non identificato. Seguiti in G57 della
[roadmap 03](roadmap/03-research-delivery-roadmap.md); nuove richieste di rete
richiedono un nuovo budget. Dettaglio nel
[rapporto](reports/rcp-g51-soprannomi-e-partigiani-2027-01-01.md). In `main` con
le PR #82 e #83.

Il 2 gennaio il login fatto da Marco al Bundesarchiv è rimasto valido a browser
chiuso (durata non misurata). Lo script di login va in errore sul registry
canonico (`query_mode` `manual_only` di `cidra`). Il connettore riprende dopo la
sequenza del 2 gennaio.

# Obiettivo precedente — review dei claim leggibile da riga di comando

Chiesto da Marco il 1 gennaio 2027: nel `claims-wizard` ogni claim era un blocco
unico in cui non si capivano contesto e decisione. La scheda ora è divisa in
sezioni e chiude con la domanda e le scelte. Cambia solo la visualizzazione:
decisioni, ricevuta e controlli sono invariati. Da confermare alla prossima
review di Marco.

Prova sui soprannomi, campagna `campaign:mandate:6a2d42f43043e71ca4740a9e`
(scambi in `risultati/runs/rcp-g51-host-isolato-20270101`): review di Marco
importata e pista riaperta. Candidati «Bob» e il ruolo di Luigi Tinti;
`needs_more_evidence` la presenza di Bruno (cercare altre connessioni del nome
in quel contesto) e il ferimento di Rico (manca la corrispondenza col vero
nome). La campagna resta aperta. Difetti emersi in
G28, G55 e G56 della [roadmap 03](roadmap/03-research-delivery-roadmap.md);
il legame fra soprannome e persona è G54.

# Obiettivo precedente — dagli esiti delle ricerche ai claim da rivedere (G23)

Passo 3 della sequenza confermata il 31 dicembre, in testa alla
[roadmap 03](roadmap/03-research-delivery-roadmap.md). Implementato il 1 gennaio
2027 su fixture: l'host propone claim (`local-claim-propose`), la CLI verifica
frase e hash, `research track-claims --apply` li registra `unreviewed`, dopo la
review `track-review` riapre la pista. Il percorso è descritto nel
[playbook](playbooks/online-source-research-review.md).

Decisioni di Marco: aggancio al documento per ID o file identico, registrando
solo i mancanti; OCR non rivisto ammesso con avviso, purché da ogni decisione si
risalga alla sorgente; confidence 0,5 dichiarata se manca il punteggio; persone,
luoghi ed eventi nuovi con ID provvisorio per documento, fusione in G45.

Provato il 1 gennaio 2027 sul caso reale, budget 0, sullo store attivo, campagna
`campaign:mandate:c68da42c9994868e40ae786a` (scambi in
`risultati/runs/rcp-g23-20270101`, fuori Git). Dalla p.349 di Galassi quattro
claim, tre su entità provvisorie: il documento è stato agganciato per hash al
record già presente, senza registrazioni. Review di Marco: candidati il
ferimento di Rico e l'ordine di Tito a Rico; `needs_more_evidence` il luogo
«Ca di Marcone» e l'aggiramento del Piano di Sopra. Ricevuta importata, pista
riaperta, 112 claim nello store, integrità `ok`. La campagna resta aperta.
Nessuna promozione. Osservati G44 (8 claim contati per 4) e G47 (il toponimo
risulta un luogo nuovo).

G20, il 1 gennaio 2027 su fixture: una pagina acquisita si può leggere e
proporre come claim sulla pista che la attende. Restano la prova sul caso reale,
che richiede un budget di rete autorizzato, e la scelta sulle fonti solo
consultabili. Limiti e seguiti in G45–G53; completamento della migrazione in G50.
Dettaglio della prova di G23 nel
[rapporto](reports/rcp-g23-caso-reale-2027-01-01.md).

Prossimo passo: il 4, prova con un host isolato su un caso reale, budget 0. Caso
proposto e non ancora confermato da Marco: i soprannomi di G51. Importazione e
review dei claim richiedono un sì distinto.

# Obiettivo precedente — chiusura delle piste dopo la review (G16, G17)

Provato il 1 gennaio 2027 sul caso reale, budget 0, campagna
`campaign:mandate:376c10b0e82bbcf2639eee82` (scambi in
`risultati/runs/rcp-g17-20270101`, fuori Git). La ricerca sul corpus fatta per
prima è rimasta valutabile dopo la lettura di p.349; la pista si è fermata,
`track-review` l'ha rifiutata senza decisioni e l'ha riaperta dopo la review di
Marco; lo `stop` ha concluso la campagna. Review sul luogo Ca' di Marcone:
accettato per Andreoli e Balboni, `needs_more_evidence` per Bergonzoni
(identificazione con «Saetta»). Nessuna promozione.

Restano: sblocco delle piste già ferme per una vecchia ricerca; G43 e G44.

# Obiettivo precedente — scelta dei campi (G36) e contesto dei claim (G35)

Mandato del 31 dicembre, in `main` con le PR #72 e #73. `recorded_evidence`
porta `context`; `--recorded-field` chiede i soli campi voluti di un profilo.
Sul caso reale (copia dello store, budget 0, `risultati/runs/rcp-g35-20261231`)
a 12.000 caratteri arrivano frasi e note su data e luogo di morte delle tre
persone; senza la scelta dei campi Andreoli e Balboni perdono quelle note.
Nessuna prova con un host isolato. Nessun claim o fatto storico nuovo.

# Obiettivo precedente — consolidare i risultati in un unico store

Mandato del 31 dicembre: unico storage, pulizia degli altri database e
migrazione documentata senza riferimenti orfani. Fatto e integrato: import dalle
ricevute di review (55 decisioni su 64 nello store), inventario dei database,
blocco dei nuovi ledger, `database compare`, prime quattro copie dello store
spostate in un archivio locale. Registro e inventario stanno fuori da Git, in
`risultati/runs/recupero-review-20261231`.

La migrazione non è completa. I 31 record di review in formato precedente (G37)
sono elencabili con `consolidate research-retrieve --unapplied-reviews`: tutti
«confirm», firmati Marco o Marco Fabbri, del giugno-luglio 2026, in tre run di
prova o dimostrazione (21 collegamenti persona-documento, 9 campi, 1 contesto),
nessuno su data o luogo di morte. Marco le ha confermate il 31 dicembre come
sue decisioni valide; restano senza collegamento a una versione di claim.
Restano 9 decisioni senza file di origine, cinque copie con versioni
precedenti di alcune righe, i mandati nel ledger attivo non ispezionati (G23) e
il rischio dello store su cartella sincronizzata (G41). Nessuna cancellazione
senza autorizzazione sull'elenco esatto; ledger e registri dei runner restano.

# Obiettivo precedente — G24 provato sul caso reale, rilievi aperti

Prova del 31 dicembre, budget 0, host Claude Sonnet senza contesto del
repository, con i tre nomi e il solo comando del ciclo. L'host ha ricevuto le
versioni registrate prima di ogni ricerca, ha chiesto un profilo per volta e ha
riportato per Andreoli entrambe le versioni su data e luogo; poi ha cercato nel
corpus per verificarle. Trascrizione in
`risultati/runs/rcp-g24-host-isolato-20261231`, fuori Git.

Rilievi: la frase registrata per «Ca' di Marcone» (p.349) riguarda Tito e la
retroguardia e da sola non prova il luogo della morte; il collegamento e la
lettura di p.350 stanno nel `context` del claim, che l'host non riceve (G35).
Serve la review umana del claim. A 12.000 caratteri il ciclo non è bastato
(G36). Lo `stop` è stato rifiutato (G17, G29): campagna sospesa per incertezza
dell'host. Un modello piccolo non è provato (G26). Prossimo passo da decidere;
candidato: G35.

# Obiettivo precedente — prove già raccolte nella richiesta RCP (G24)

Mandato del 31 dicembre: proseguire la roadmap dal blocco «consolidare e
riusare». La richiesta di `research run` porta i claim candidati già registrati:
indice dei profili e, con `--recorded-profile`, il dettaglio di uno per
chiamata, come descritto nel
[playbook](playbooks/online-source-research-review.md).

# Obiettivo precedente — pulizia per fonte nella consultazione RCP

Mandato tecnico del 30 dicembre: togliere menu e informative dal testo
consultato, partendo da Ci Portano Via. Regola nel registry, descritta nel
[playbook](playbooks/online-source-research-review.md). Sulle due pagine
catturate il testo passa da 17.949 a 2.623 e da 20.650 a 4.381 caratteri;
nessuna richiesta di rete. Gli esiti già registrati restano non puliti. Prossimo
passo proposto: G16. Altre fonti solo quando usate in una ricerca.

# Obiettivo precedente — vista compatta della richiesta RCP (G12)

Mandato tecnico esplicito del 30 dicembre: passare le informazioni a un host con
contesto piccolo. Aggiunta `research run --max-request-chars`, descritta nel
[playbook](playbooks/online-source-research-review.md). Verifiche offline su
fixture; sugli scambi registrati della prova Bergonzoni la richiesta maggiore
passa da circa 93.500 a meno di 12.000 caratteri. Nessuna prova con un modello
locale, nessuna rete, nessuna scrittura sui dati reali. Prossimo passo proposto:
storico della campagna nella richiesta (G16); oggi arriva solo l'ultimo
incremento e una proposta di pista lo azzera.

# Obiettivo precedente — ricerca storica: morti di Ca' di Marcone

Galassi p.350 colloca la morte di Andreoli, Bergonzoni e Balboni a Ca' di
Marcone l'11 ottobre. Per Bergonzoni, Ci Portano Via riporta invece la
fucilazione a Bologna il 20 ottobre, con rinvio ai registri del carcere. Il
[rapporto del 30 dicembre](reports/galassi-verifica-bergonzoni-2026-12-30.md)
ha letture, divergenza e limiti. Nessun claim né scrittura canonica.

Campagna `galassi-marcone-20261230-b10`: 7 richieste addebitate su 10.
La prova con sola `research run` è fatta: 3 richieste su 5, campagna sospesa;
esiti e attriti nel rapporto. Prossimo passo: decidere con Marco fra review
storica della divergenza e i fix per peso della richiesta (G12) e percorso dalla
consultazione alla review.

# Obiettivo precedente — lettura e consultazione dal ciclo RCP (G11)

Mandato tecnico esplicito del 30 dicembre: l'host deve poter leggere e
consultare usando solo `research run`. Aggiunte le azioni `local-corpus-read` e
`rcp-public-consult`, descritte nel
[playbook](playbooks/online-source-research-review.md). Verifiche offline su
fixture con un host scriptato; nessuna rete, nessun dato reale o canonico.
La conduzione su un caso reale non è ancora verificata. Prossimo passo: rifare
il caso Bergonzoni con sola `research run`, con un budget autorizzato a parte.

# Obiettivo precedente — attesa di review delle piste RCP (G15)

Mandato tecnico esplicito del 30 dicembre: l'esito di un ciclo non deve togliere
l'attesa di review. Corretto: un'azione rifiutata o un budget esaurito non
cambiano una pista `awaiting_review`, `resolved`, `exhausted` o `blocked`.
Verifiche offline su fixture: due test nuovi, falliti prima della correzione e
passati dopo; Ruff passa.

Limite emerso (G17): il RCP non ha un comando che chiuda l'attesa dopo la review
umana; finora la pista tornava `open` solo per questo difetto. Restano aperti
anche G16 e le piste già riaperte in ledger esistenti, non modificate. Nessuna
rete, nessun dato reale o canonico toccato. Prossimo passo proposto: G17.

# Obiettivo precedente — chiusura delle piste RCP (G10)

Mandato tecnico esplicito del 30 dicembre: un'azione riuscita non deve chiudere
la pista. Corretto: la pista resta `open` e accetta azioni successive; lo stato
`resolved`, `exhausted` o `blocked` viene applicato solo da una valutazione
`stop` accettata e salvata nel checkpoint. Uno `stop` in anteprima, rifiutato o
stale non cambia alcuna pista. Verifiche offline su fixture: due test nuovi,
falliti prima della correzione e passati dopo; Ruff passa.

Limiti emersi e non corretti, in [roadmap](roadmap/03-research-delivery-roadmap.md)
come G15 e G16: un'azione rifiutata riapre una pista in attesa di review;
lo `stop` accetta riferimenti solo dall'ultimo incremento. Le piste già segnate
`resolved` in ledger esistenti non vengono modificate. Nessuna rete, nessun dato
reale o canonico toccato. Prossimo passo proposto: G15, perché riguarda il gate
di review.

# Obiettivo precedente — contratto host RCP

Mandato tecnico esplicito: completare il contratto provider-neutral tra host
LLM e Research Control Plane e verificarne il ciclo offline, senza rete,
modifiche ai dati storici o scritture canoniche. Implementato `research run
--host-mandate-json`: conserva testo originale e interpretazione versionata,
lega consenso e resume all'identità esatta, applica scope e budget persistenti
e richiede risposte di valutazione legate al digest del contesto. Query
adattive restano entro le fonti autorizzate; i mandati di continuazione hanno
budget proprio e lineage separata. Il ramo `--prompt` resta compatibilità
legacy. Verifiche mirate: 82 test e 10 sottotest passano; Ruff passa.

Stato: pass offline; prontezza live NON CERTIFICATA. Il contratto usa il ciclo
RCP esistente, ma il playbook online non è stato aggiornato perché escluso
dall'allowlist documentale della sessione AgentOps. Prima di dichiarare la
prontezza live occorre riallineare quel playbook e completare una review finale
del cambiamento. Nessuna richiesta esterna o accesso a ledger operativi.

# Obiettivo precedente — consolidamento documenti Galassi

L'obiettivo attivo è consolidare offline i documenti locali attribuiti a
Galassi, mantenendo OCR, divergenze e attribuzioni come materiale non
revisionato. Il riepilogo delle evidenze e dei limiti è nel
[rapporto Galassi](reports/galassi-documenti-consolidamento-offline-2026-12-26.md).
Il recupero selettivo T170–T173 aggiunge un indice locale derivato e
ricostruibile, discovery confrontabile con l'Evidence Store in sola lettura,
conservazione esplicita dell'OCR diagnostico a bassa confidenza e aggiornamento
dell'indice solo su richiesta esplicita. Nessun dato operativo o claim è stato
applicato; nessun budget di rete è attivo. Prossimo passo: usare, quando i file
sono disponibili nel contesto autorizzato, l'indice sul solo perimetro Galassi
e verificare gli originali indicati nel rapporto.
I [riscontri sulle pagine del 30 dicembre](reports/galassi-riscontri-pagine-2026-12-30.md)
registrano passaggi e divergenze ancora non revisionati, fra cui la località di
morte indicata a p.350.

# Obiettivo precedente — dossier storico R2/R3 Purocielo

## Secondo mandato del 22 dicembre

Il [rapporto della nuova campagna](reports/r2-r3-purocielo-campagna-2026-12-22-b40-02.md)
documenta 26/40 richieste prenotate in via prudenziale. Il confronto tra
SBN e il frontespizio locale suggerisce di riesaminare l'edizione attribuita
alla copia di *Epopea partigiana*. La ristampa del 2005 risulta localizzata
presso CIDRA. Restano aperti il confronto delle pagine originali, le
segnature individuali e la provenienza del DOCX.

## Campagna bibliografica del 22 dicembre — mandato 40

Il [rapporto](reports/r2-r3-purocielo-campagna-2026-12-22-b40.md) localizza
in SBN Galassi 1995 e Cenni 1948 e 2002 presso BO0199, codice associato
da CIDRA al proprio catalogo. Ledger collegati nel data root:
`risultati/r23-20261222-b40`, 37/40 operazioni prenotate in via prudenziale.
Restano da consultare le pagine originali, verificare i fascicoli individuali
e chiarire la provenienza del DOCX. Nessun claim o dato canonico modificato.

## Incremento tecnico R2/R3 — ciclo cumulativo

Il checkpoint tecnico usa il ledger di campagna, `campaign-memory` e
`campaign-extend` descritti nel [playbook](playbooks/online-source-research-review.md).
Il retrieval conserva versioni per pista e distingue associazioni documentali,
claim e relazioni candidate. L'apply autorizzato delle otto associazioni del
22 dicembre ha inserito 8 record; la ripetizione ne ha inseriti 0.
Il retrieval CLI indipendente conferma tutte le fonti nell'ambito
`research:purocielo:campagna-20261222`, con stati unreviewed ed excerpt_only.
I 55 record Purocielo, i 56 R4/R5 e i 60 profili canonici sono invariati.
Nessun claim, relazione storica o promozione canonica aggiunti. Restano aperte
le verifiche delle fonti originali e delle identità già indicate sotto.

<!-- memoria-ops:status:start -->
**Obiettivo attivo — Galassi, 26 dicembre 2026.** Il rapporto
[consolidamento offline](reports/galassi-documenti-consolidamento-offline-2026-12-26.md)
registra i passaggi già annotati e le divergenze aperte. Le scansioni restano
attribuite dalla cartella, senza edizione verificata; OCR non revisionato.
Nessun file reale o database è stato aperto in questo worktree, nessuna query
esterna eseguita, nessun dato canonico scritto. Prossimo passo: indicizzazione
esplicita e verifica degli originali nel contesto autorizzato.

**Campagna del 22 dicembre:** [rapporto R2/R3](reports/r2-r3-purocielo-campagna-2026-12-22.md). Identificati fondi CIDRA e nuove edizioni bibliografiche. Rete arrestata dopo uno scostamento prudenziale di 5 operazioni dal limite di 40. Prossimo passo consultare inventari individuali e originali di Galassi e Cenni con accesso legittimo. Nessuna promozione canonica.

**Riesame del 22 dicembre:** [correlazioni offline](reports/r2-r3-purocielo-riesame-2026-12-22.md) completate. Cronologia per fasi e identità restano distinte. Priorità alle pagine 355 di Galassi (1995), 75–76 di Cenni e alle segnature individuali. Nessun nuovo budget di rete comunicato, nessuna promozione canonica.
**Prossimo passo:** verificare gli inventari individuali CIDRA dei fondi
1, 15, 16, 21, 28 e 31 e le pagine originali di Galassi 1995 e Cenni.
Distinguere le edizioni di Montevecchi e verificare la provenienza del DOCX.
Rete arrestata dopo lo scostamento prudenziale documentato. Ogni nuova
campagna richiede un budget esplicito.

**T167/T168/T169, integrazione operativa 24 dicembre 2026.** T169 ha aggiunto `memoria database integrity` e `memoria database backup`; 7 test dedicati e 27 test mirati complessivi passano. Lo store operativo ha superato integrity e foreign-key check prima e dopo l’applicazione. Backup verificato persistito fuori Git con SHA-256 `0ece048e5e4c00ce3227be2e711b121b599475c83bd8d44ef1b3ca98e01a53a7`. T167 su Bendini/T49: `enriched`, retrieval della stessa identità e associazione, retry `already_enriched`. T168 su RH 26-305: 108 SourceDocument, 106 nuovi, 141 record OCR diagnostici, zero incompatibilità; retrieval completo e retry `already_registered` senza nuovi record. Nessun claim promosso; OCR diagnostico non validato, T41 sospeso. Ricevute operative persistenti in `P:\Comune\Me.Mo.Ri.a\risultati\runs\document-lifecycle-live-20261224`; certificazioni su copie isolate in `P:\Comune\Me.Mo.Ri.a\risultati\runs\document-lifecycle-legacy-ocr-20261224`.

L’indice corpus già aggiornato non è stato ricostruito: gli input OCR non sono cambiati. La discovery offline persistita segnala la pagina T36 `rh26-305-0107` come pista diagnostica sul riferimento a Radio London, colonne di veicoli e aree tra Parma e Bologna; trascrizione rumorosa, date e letture non validate. Prossimo passo per questa pista: verifica visuale dell’originale e provenienza della pagina prima di qualsiasi evidenza candidata.
<!-- memoria-ops:status:end -->

Le note datate successive sono storico dei singoli incrementi; i budget
esauriti e i gate citati riguardano quei run, non un nuovo mandato di campagna.

## Correlazioni documentali del 21 dicembre

Il [rapporto](reports/r2-r3-purocielo-correlazioni-2026-12-21.md) registra
16 candidati da revisionare. Restano aperte le identità dei nominativi russi
e la sequenza di via Lasie. R2/R3 rimane aperto.


## Secondo ciclo archivi pubblici

Il [rapporto archivi](reports/r2-r3-ricerca-archivi-2026-12-21.md) registra
40/40 tentativi. Individuati WO 170/381 come pista di diario per ottobre e
Galassi 1947, pp. 143–145, come alternativa bibliografica. Nessun diario o
testo originale Galassi letto. Priorità alla consultazione pubblica del testo
Galassi e alla verifica della segnatura WO 170/381 nel catalogo TNA.
Le serie Bundesarchiv restano piste senza fascicolo pertinente verificato.

## Ricerca pubblica del 21 dicembre — budget esaurito

Il [rapporto online](reports/r2-r3-ricerca-online-2026-12-21.md) documenta
40/40 tentativi, inclusa l'apertura fallita dell'indice DHI. Nessuna pagina
originale di Galassi o Cenni letta. Nuove piste bibliografiche per i rapporti
alleati WO 204/WO 170 e indicazioni Bundesarchiv RH 2-KART, RH 26-305.
Prossimo obiettivo selezionato — cercare nei cataloghi britannici i rapporti
Area 6 nell'ottobre 1944. Occorre un nuovo budget autorizzato per la rete.
R2/R3 resta aperto. Codice, configurazioni e catalogo canonico invariati.

## Cinque verifiche del 21 dicembre

Il [rapporto incrementale](reports/r2-r3-purocielo-cinque-incrementi-2026-12-21.md)
confronta Panov/Sadavich, Monte Colombo, evacuazione, via Lasie e identità.
Sono verifiche analitiche offline su rapporti preesistenti. Nessuna nuova fonte
primaria consultata. Resta prioritario verificare Galassi p. 355 e Cenni pp. 75–76.

## Valutazione scientifica del 21 dicembre

Il [confronto offline](reports/r2-r3-purocielo-valutazione-2026-12-21.md)
separa le fasi di via Lasie e le dipendenze fra sintesi. Il 18 ottobre è meglio
sostenuto del 28 nelle fonti già consultate. Restano aperte dinamica, identità
individuali e provenienza del DOCX. Prossimo obiettivo selezionato: verificare
Galassi, *Imola dal fascismo alla liberazione*, p. 355, per attribuzione e luogo.
Serve un perimetro di consultazione specifico se non è disponibile una copia
già autorizzata. Nessun claim o dato canonico modificato.

## Source Access Resilience

Il [rapporto dell’incremento](reports/source-access-resilience-2026-12-20.md)
documenta la consultazione pubblica con piano, ledger e budget condiviso nella CLI.
Ci portano via e Wikisource sono fonti manuali per URL espliciti. Le pagine
Bassi, Boschi, elenco e Wikisource erano già state consultate nel precedente
incremento. Nessun nuovo tentativo è stato autorizzato per ripeterle. R2/R3
resta aperto per le fonti originali e la provenienza del DOCX.

## Ripristino della consultazione

Il [fallback verificato](reports/r2-r3-fallback-consultazione-2026-12-20.md) ha recuperato tramite HTTP le pagine Bassi, Boschi, elenco e Wikisource. Le schede indicano il 18 ottobre, l’elenco il 28. Il comando CLI circoscritto ha incontrato un errore TLS su Wikisource, mentre il client PowerShell ha restituito 200. R2/R3 resta aperto per le pagine originali, la provenienza del DOCX e le segnature individuali. Il runtime esterno resta non verificato.

## Tre verifiche successive

Il [confronto in tre incrementi](reports/r2-r3-purocielo-tre-incrementi-2026-12-20.md) delimita le versioni su Andreoli, i toponimi del monumento e gli identificatori di Balboni. Non risolve le identità o le responsabilità. Nessun connettore estero è stato necessario per queste verifiche. La pista German Docs già percorsa riguarda dicembre e un nuovo tentativo richiede un perimetro specifico. Restano prioritarie le pagine di Cenni e Galassi e le segnature individuali CIDRA/ANPI.

## Verifica dell’opuscolo di Ozzano

La [verifica pubblica](reports/r2-r3-purocielo-ozzano-2026-12-20.md) distingue i dati biografici di Boschi dalla dinamica di via Lasie. La bibliografia generale dell’opuscolo indica l’Archivio ANPI Ozzano, senza una segnatura per la voce. Restano da verificare la provenienza della biografia, le pagine di Cenni e Galassi e la provenienza del DOCX. Nessuna identità o attribuzione è stata risolta automaticamente.

## Aggiornamento documentale — 2026-12-20

Le [tre verifiche successive](reports/r2-r3-purocielo-tre-verifiche-2026-12-20.md) aggiungono il calendario ANPI, la trascrizione del monumento e una ricerca testuale nel volume IV di *La Resistenza a Bologna*. L’attribuzione resta controversa e le pagine di Cenni e Galassi restano da consultare.

I [due incrementi su date e fondi](reports/r2-r3-purocielo-date-fondi-2026-12-20.md) rilevano una discordanza 18/28 ottobre nell’indice di Ci portano via e identificano il fondo Galassi presso CIDRA. Restano da consultare le pagine originali di Cenni e Galassi.

Il [riscontro pubblico di Montevecchi](reports/r2-r3-purocielo-montevecchi-fonte-pubblica-2026-12-20.md) riproduce il passo del DOCX sui soli nomi Dino e Gianni, sulla cattura da parte di militi fascisti e sul campo a sud di Imola. Restano da verificare identità, data e responsabilità della fucilazione. La ricerca catalografica German Docs sul gruppo d’armate C non ha trovato un inventario corrispondente alla query. Nessuna promozione canonica.

**Verifica successiva** — I [tre incrementi German Docs](reports/r2-r3-german-docs-verifica-2026-12-20.md) hanno aggiunto ricerca solo catalografica e selezione delle pagine. La lettura del fascicolo 191 conferma la carta Bologna–Imola e rileva una discordanza fra l’intestazione della copia e la 14ª armata indicata dal catalogo. Il fascicolo 30 riguarda agosto. Nessun riscontro diretto su via Lasie.

**Esito successivo** — I [due incrementi German Docs](reports/r2-r3-german-docs-increments-2026-12-20.md) hanno aggiunto ricerca gerarchica e acquisizione circoscritta dalla CLI. La prova live ha acquisito una pagina del Delo 191, descritto come carta dell’area di Imola del 16 dicembre 1944. Hash verificato, lettura e pertinenza storica ancora da verificare. Nessuna attribuzione su via Lasie. La prova iniziale riportata sotto documenta il limite precedente.

La [prova live German Docs](reports/r2-r3-german-docs-qualification-2026-12-20.md) ha acquisito 25 descrizioni gerarchiche e zero immagini. Non ha identificato un fascicolo pertinente a Purocielo. Il connettore richiede un incremento per selezionare e acquisire autonomamente documenti pertinenti dalla CLI. Il relativo intervento tecnico resta da autorizzare.

La [ricerca live sulle testimonianze](reports/r2-r3-purocielo-testimonianze-2026-12-20.md) ha raggiunto il volume V di *La Resistenza a Bologna*, le schede museali originali di Bassi e Boschi e la trascrizione del monumento di Ca’ di Malanca. Il racconto di Ghioiev associa Andreoli e Torreggiani a Ca’ di Gostino senza precisare la data individuale. Le fonti divergono su data e luogo. Per Balboni è emerso un candidato William, ancora da identificare. Restano aperte la responsabilità per via Lasie e la verifica delle pagine di Cenni e Galassi. Nessuna evidenza è stata promossa a dato canonico.

Il [confronto delle attribuzioni](reports/r2-r3-purocielo-confronto-attribuzioni-2026-12-20.md) e la [verifica delle schede acquisite](reports/r2-r3-purocielo-schede-2026-12-20.md) distinguono i dati di Storia e Memoria dalla rielaborazione locale. Il [tentativo autorizzato sull’Atlante](reports/r2-r3-purocielo-atlante-via-lasie-2026-12-20.md) ha consentito la lettura del PDF Via Lasie, con bibliografia e divergenza sulle responsabilità. La scheda non risolve Andreoli e Balboni e non costituisce un verbale coevo.

Restano aperte la verifica delle pagine originali, la provenienza del DOCX e la review storica. La CLI non seleziona un incremento eseguibile; le bozze restano non inviate. Nessun claim è stato promosso.

**Modalità dell'incremento precedente:** consolidare evidenze documentali già disponibili e mantenere
separate le provenienze. Il trasporto HTTP/TLS è stato corretto e documentato;
nessuna nuova ricerca live è inclusa in questo incremento. Non inviare bozze,
non creare claim o promuovere documenti senza review autorizzata.

**Stato:** record OPAC SBN per Montevecchi confrontati offline con i riferimenti
di pagina del DOCX; almeno le edizioni 1987 e 1993 sono entrambe compatibili,
quindi l'edizione usata dalla rielaborazione non è identificata. Cinque
controlli visivi sulle sei immagini Partigiani d'Italia già processate hanno
confermato una scheda di Dino Andreoli con annotazione di morte a Ca' di
Malanca il 12-10-1944, ma non ne hanno chiarito la segnatura originaria. Le
righe locali Storia e Memoria aggiungono una discrepanza per Andreoli fra
12 ottobre/Ca' di Malanca e 13 ottobre/Brisighella, e una voce Balboni
‘Disperso dopo un combattimento a Puro Cielo’. Omonimie e indipendenza delle
registrazioni restano da verificare. Una trascrizione manuale parziale della
prima immagine è stata accettata via CLI; una seconda receipt separata corregge
il campo del ciclo operativo. Entrambe restano review-only e legate alla stessa
scheda, senza produrre fonte indipendente o claim. La lettura `31-6-44` per la
qualifica è conservata letteralmente e annotata come anomalia calendaria.

**Prossimi gate:** valutazione storica delle letture Andreoli e identificazione
del modulo/fondo; consultazione delle pagine originali Galassi e Montevecchi;
chiarimento della provenienza del DOCX. Le bozze alle biblioteche/ente restano
non inviate. Non ripetere le query Google Books, IA/Open Library o SBN già
eseguite.
## Esito verificabile della sessione — 2026-12-13

Il corpus operativo contiene il DOCX locale `rielaborazione_schede_caduti_camalanca-prima_parte.docx`.
L'intake originario usa `mvp-intake:multi:rielaborazione_schede_caduti_camalanca_prima_parte`,
`claim_eligible: false` e campi non riconosciuti dall'inventario; gli artifact
storici usano l'ID basato sull'hash. Per evitare di correggere dati sorgente,
una copia byte-identica è stata processata in un run isolato con sidecar
normalizzato. SourceDocument ID locale di lavoro `local_docx:4c2ad1d2ab937913`,
SHA-256 DOCX `4c2ad1d2ab937913c1ac0342b4f64dbb750a1a3e96f8d823c884f96e5819f788`;
testo estratto 122.056 caratteri, SHA-256
`4784b3e2406014c91de014737ed0681be68dee6b7f724259d3c069bb727b1836`.
Il sidecar del run mantiene `unreviewed` e `claim_eligible: false`.

Run esterno `P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-purocielo-testuale-20261213`:
`dossier-r3-preliminare.md`, `passages.json`, `metadata-summary.json` e
`text-extraction-summary.json`. Cinque estratti hanno locator a offset di
caratteri verificati contro il testo. Coprono l'inquadramento 10–12 ottobre,
passaggi del 10 e 11 ottobre e il trasferimento/esecuzione del 16–18 ottobre.
È una rielaborazione locale che cita Galassi e Montevecchi; origine archivistica
originaria e testi delle opere citate non sono presenti. Divergenze interne
restano non riconciliate. Non sono stati prodotti claim o decisioni di review.

Discovery bibliografica live autorizzata, solo metadati, nessun download:

- Google Books, due titoli pianificati, run
  `P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-titoli-google-books-20261213`:
  la prima query su Galassi ha ricevuto HTTP 429; il consumer ha interrotto il
  run prima della seconda query. Nessuna assenza dedotta e nessun retry.
- Internet Archive, due query esatte, run finale
  `P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-titoli-internet-archive-escalated-20261213`:
  entrambe completate con zero record. Il primo tentativo sandbox ha incontrato
  un PermissionError del filtro locale; fuori sandbox la ricerca è riuscita.
- Open Library, due query, una pagina ciascuna, run
  `P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-titoli-open-library-20261213`:
  due record di opera per `Partigiani nella linea gotica`, entrambi attribuiti
  a Nazario Galassi e con candidati ISBN `888694618X` / `9788886946186`;
  accesso non verificato e possibili duplicati non riconciliati. Query esatta
  `La battaglia di Purocielo`: zero record, non prova di assenza.
- OPAC SBN Z39.50, un tentativo autorizzato per
  `ti="Partigiani nella linea gotica"`, un record letto su sei, run
  `P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-titolo-galassi-sbn-20261213`:
  scheda `IT\\ICCU\\RAV\\0327893`, Galassi, Imola, 1998, University Press
  Bologna, ISBN `88-86946-18-X`; concorda con i metadati Open Library. Tra le
  localizzazioni lette figurano `MO0155` e `RE0111`; disponibilità e testo non
  verificati. La scheda è metadato `unreviewed`, non SourceDocument.

**Stato:** risultato di ricerca documentale e dossier preliminare ottenuti;
R2 non è chiuso. La copia locale non è stata registrata nel catalogo operativo
e non deve essere presentata come provenienza archivistica identificata.
Nessun documento integrale delle opere citate è stato acquisito; nessun claim,
review, feedback o modifica canonica è stato scritto.

**Prossimo passo:** sottoporre allo storico le discrepanze puntuali elencate
nel dossier e usare le bozze non inviate per chiedere consultazione o
riproduzione delle pagine originali di Galassi e Montevecchi. La ricerca SBN
ha identificato record candidati per Montevecchi ma non una copia accessibile;
non attestare il contenuto delle opere sulla base del DOCX locale. Chiarire la
provenienza del DOCX prima di valutarne la registrazione. Non ripetere Google
Books, IA/Open Library o query SBN già svolte.
## Aggiornamento obiettivo e dossier incrementale — 2026-12-16

Localizzazione Galassi presso MO0155 e RE0111 conclusa nella sessione
precedente; non ripetere le ricerche di catalogo. Preparata senza invio una
richiesta a Biblioteca Istoreco per consultazione o riproduzione parziale delle
pp. 335–336, 353, 356, 361 e 364 di *Partigiani nella linea gotica*. L’accesso
al volume resta dipendenza esterna. Il posseduto bibliografico non è prova di
consultazione.

Percorso offline effettivamente svolto: `memoria documents text-extract` ha
riletto il testo del DOCX già processato nel run del 13 dicembre e ha
confermato lo stesso `source_document_id`, 122.056 caratteri e SHA-256 testo
`4784b3e2406014c91de014737ed0681be68dee6b7f724259d3c069bb727b1836`.
`memoria documents mention-preview` ha prodotto 30 chunk e 679 segmenti deboli,
con claim extraction disabilitata. Nel testo sono stati individuati ulteriori
passaggi attribuiti a Galassi p. 336, Montevecchi pp. 34 e 55, un brano p. 361
con attribuzione da verificare, Galassi p. 364 e Montevecchi p. 76. I locator,
le divergenze, le richieste allo storico e il testo della bozza non inviata
sono nel dossier
[`r2-r3-purocielo-increment-2026-12-16.md`](reports/r2-r3-purocielo-increment-2026-12-16.md).
Le citazioni sono nel DOCX rielaborato e non costituiscono verifica indipendente
delle opere.

Tentata in modalità preview la registrazione locale con
`memoria documents register-local-source`; il comando ha restituito
`WinError 5 Access denied` sul DOCX nel run esterno. Nessun record è stato
applicato. Nessun EvidenceClaim è stato creato: provenienza originaria del DOCX
non chiarita e contenuti delle opere ancora da consultare.

I report bibliografici autorizzati sono stati consultati offline senza nuove
query. Open Library e Internet Archive hanno zero record per il titolo
Montevecchi nelle query esatte già eseguite. Google Books si è arrestato al
429 prima della query Montevecchi; non è stato ripreso né ritentato. Una nuova
ricerca live per *La battaglia di Purocielo* richiede un attempt separato e
circoscritto. Le pagine citate nel DOCX per Montevecchi includono 31, 34, 39,
49, 55–58, 72 e 76; il volume non è stato identificato come copia accessibile.

**Stato corrente:** dossier incrementale prodotto da materiale locale già
disponibile. Sono stati aggiunti passaggi Montevecchi pp. 39–40 e 49 e una
lettura preliminare della scheda digitale per Dino Andreoli. L'attempt Google
Books autorizzato è fallito per un errore locale del proxy. Sei immagini sono
state processate via OCR su esplicita autorizzazione, ma i testi risultano
low-confidence. Nessun EvidenceClaim, review, apply o canonizzazione è stato
creato. Il retrieval del DOCX resta bloccato perché il documento non è
indicizzato nel catalogo. R2/R3 resta aperto. Prossimi passi: review umana
della scheda Andreoli, individuazione della segnatura/fondo originale,
chiarimento della provenienza del DOCX e accesso ai volumi.

### Verifica di prosecuzione — 2026-12-16

`memoria sources offline status` conferma 30 cartelle processate e otto
candidate da processare; `mvp_purocielo` è presente tra queste. L'inventario
CLI non ha rilevato file al livello controllato e non esegue scansioni
ricorsive. Un tentativo CLI `bibliography retrieve-matches` è fallito perché
il JSON indicato non esiste al path esplicito usato; non è un esito di ricerca
negativo. `bibliography dossier-list` non ha aperto il catalogo indicato.
Nessun database è stato consultato direttamente e nessuna nuova evidenza o
claim è stata creata. Il JSON testuale corretto è stato localizzato nella
sottocartella `local_docx` del run di riestrazione. La ricerca CLI è stata
ripetuta e ha restituito `Receipt is not indexed in this catalog`, che impedisce
il retrieval dal catalogo senza escludere occorrenze nel testo. Restano
pendenti la consultazione dei volumi e la chiarificazione della provenienza del
DOCX.

Ulteriore percorso offline provato in preview: `documents register` ha
individuato sei immagini con sidecar già presenti nella route `mvp_purocielo`.
`documents process` le identifica come sei immagini di profili Partigiani
d'Italia per Andreoli Dino e Balboni William, tutte da processare. Nessun OCR è
stato eseguito, in coerenza con la sospensione T41. Non costituiscono ancora
testo o evidenza storica utilizzabile.

Proposta circoscritta formulata il 16 dicembre per Montevecchi: un solo attempt
Google Books con query esatta `intitle:"La battaglia di Purocielo"`, una
richiesta e soli metadati. L'utente l'ha autorizzata il 19 dicembre. L'esito
effettivo è registrato nella sezione successiva.

### Nuovo incremento testuale offline

La CLI `documents mention-preview` è stata eseguita di nuovo sul testo locale
esplicito. Ha prodotto 30 chunk, 679 segmenti deboli e 1.085 menzioni, sempre
con estrazione claim disabilitata. Sono emersi due passaggi citati come
Montevecchi, *La battaglia di Purocielo*, pp. 39–40 e p. 49, rispettivamente
su Ca’ di Gostino e Ca’ di Marcone l’11 ottobre. Locator e confronto prudente
sono registrati nel dossier incrementale. La route `retrieve-matches` resta
bloccata dal fatto che il testo non è indicizzato nel catalogo (`Receipt is not
indexed in this catalog`). Le nuove porzioni provengono dallo stesso DOCX di
origine archivistica non chiarita, quindi non sono nuove fonti indipendenti e
non sono state registrate come claim.

### Attempt Google Books e nuova scheda digitale — 2026-12-19

Su autorizzazione specifica è stato eseguito un nuovo attempt Google Books
per `intitle:"La battaglia di Purocielo"`, una richiesta, soli metadati.
L'operazione è fallita per `PermissionError` locale sul proxy di rete, senza
status HTTP. La richiesta è contabilizzata nel ledger e non è stata ritentata.
Il report si trova nel run esterno
`P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-google-books-montevecchi-20261219`.

Come fallback autorizzato, `documents process --apply` ha processato via OCR
le sei immagini Partigiani d'Italia Andreoli/Balboni. Nessun errore tecnico,
ma tutti i testi sono `low_confidence`; nessuna lettura OCR automatica è stata
usata come evidenza. La verifica visiva di una scheda per Dino Andreoli mostra
il campo “Caduto il 12-10-44 a Cà di Malanca in combattimento”. Il record
padre `partigiani_italia:b6b3c9e526723a27` è già `stored` e `unreviewed`; il
documento immagine derivato ha `claim_eligible: false`. Locator, hash,
provenienza e domande di verifica sono registrati nel dossier incrementale.
Nessun claim è stato creato. Prossimo gate: review umana della lettura e
identificazione della segnatura/fondo del modulo prima di qualsiasi claim.

### Fallback bibliografico SBN — 2026-12-19

Dopo il fallimento locale Google Books e senza ripetere le query esatte già
concluse su Internet Archive/Open Library, è stata eseguita tramite CLI una
singola ricerca OPAC SBN Z39.50, `ti="La battaglia di Purocielo"`, con budget
una Search, massimo tre record letti e timeout 15 secondi. Run esterno
`P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-titolo-montevecchi-sbn-20261219`;
report e ispezione offline conservano hash e provenance della risposta.

Il server ha dichiarato cinque record, tre dei quali letti. Tra questi figurano
un record attribuito a Ferruccio Montevecchi, ristampa 1993, 109 pagine e
quattro tavole, a cura del Centro residenziale Ca' di Malanca, ICCU CFI 0261559;
un record del 1987, 109 pagine e quattro tavole, ICCU CFI 0106963; e un record
2025, RAV 2202563. Il record 1993 elenca la localizzazione MO0155, che resta
un dato del catalogo, senza verifica di posseduto o disponibilità attuale.
L'estrazione SUTRS ha artefatti di codifica nel titolo e nei caratteri speciali.
Questi sono candidati bibliografici unreviewed, non confermano che l'edizione
citata nel DOCX sia quella consultabile o che ne siano verificati i passi.

Non sono stati creati SourceDocument o EvidenceClaim. Resta necessario
confrontare gli identificativi e l'edizione con il referente bibliotecario,
poi consultare le pagine citate nel DOCX (in particolare pp. 39–40 e 49).
Aggiornamento operativo 2026-12-19: aggiunta al dossier una bozza non inviata
al Centro residenziale Ca' di Malanca per confermare l'edizione Montevecchi e
chiedere consultazione/riproduzione limitata. Il run SBN riporta la localizzazione
MO0155 sul record 1993, ma questa indicazione non è una verifica attuale di
possesso o disponibilità. Non sono state inviate comunicazioni né create
registrazioni archivistiche o claim. Le divergenze da sottoporre allo storico
sono elencate nel dossier incrementale.
### Incremento di cinque verifiche visive — 2026-12-19

Esaminate visivamente le sei immagini già elaborate, con cinque esiti documentali distinti registrati nel dossier R2/R3. Un solo derivato immagine contiene un'attestazione leggibile pertinente al 12 ottobre 1944; le altre quattro verifiche delimitano informazioni biografiche, campi illeggibili e assenza di contenuto pertinente. Nessun nuovo SourceDocument o EvidenceClaim è stato creato. Le immagini restano unreviewed e i derivati non claim-eligible.

### Incremento di cinque confronti offline — 2026-12-19

La CLI ha estratto quattro righe Storia e Memoria già presenti nel dossier locale e generato preview di menzioni (4 documenti, 7 segmenti, 13 menzioni, claim extraction disabilitata). Risultano: una discrepanza di data/luogo per Dino Andreoli; una seconda riga Andreoli con nascita/formazione incompatibili, possibile omonimia; una riga Balboni che riporta solo la formazione; una riga Balboni Ferrara che lo indica disperso dopo combattimento a Puro Cielo presso Brisighella; confronto con il modulo visivamente leggibile “Disperso”. I dettagli, gli ID e gli hash sono nel dossier incrementale. Nessun claim creato.
### Cinque incrementi offline — estrazione e confronto dei profili — 2026-12-19

La verifica CLI del data root ha trovato otto cartelle candidate e trenta già processate. Quattro righe locali Storia e Memoria, estratte via CLI, hanno prodotto una divergenza Andreoli (12 ottobre a Cà di Malanca nella scheda contro 13 ottobre a Brisighella nella riga Bologna 336), una possibile omonimia Andreoli (nascita/formazione diverse nella riga Ravenna 178), un record Balboni Bologna privo di dettagli evento, e un record Balboni Ferrara che lo indica disperso dopo un combattimento a Puro Cielo. Il confronto visivo della scheda Balboni conferma la parola “Disperso” e dati biografici compatibili, senza data dell'evento o prova d'indipendenza documentaria. La preview CLI ha prodotto 4 documenti, 7 segmenti e 13 menzioni, senza estrazione claim.

Il tentativo di estrarre il CSV legacy con la CLI è fallito con `raw_file_missing`: il file è presente, ma il sidecar non lega il file tramite `raw_file`; il CSV è escluso da claim e marcato seed legacy dismesso. Nessuna lettura sostitutiva o modifica al sidecar. Nessun claim creato. Prossimi gate: review dello storico sulla divergenza Andreoli e sulla possibile omonimia; verifica della provenienza e dipendenza tra le schede Balboni; reperimento delle pagine originali dei volumi.
### Verifica della review CLI — 2026-12-19

Cercati nel workspace gli ID immagine Andreoli/Balboni e i report che li legano a file e sidecar. È stato trovato `P:\Comune\Me.Mo.Ri.a\ricerche\mvp\pilot_documents.json`, che elenca le immagini ma non è un report di acquisizione. Il `documents transcription-wizard` l'ha rifiutato con `Report has no acquired_documents_summary.items`; il primo accesso sandboxato aveva restituito accesso negato. Il passaggio read-only singolo con approvazione nativa ha confermato il formato non compatibile, senza creare output. `memoria review discover` non ha trovato run di review. Nessuna receipt o decisione è stata scritta. Per la review manuale delle scansioni serve il report di acquisizione originale con `acquired_documents_summary.items` e il legame hash-bound delle immagini. Le decisioni devono essere inserite dal revisore nel wizard.
Retest CLI sandbox — 2026-12-19: ripetuto `documents transcription-wizard` sullo stesso `pilot_documents.json`. In sandbox il processo CLI fallisce alla lettura con `WinError 5 Accesso negato`; con approvazione nativa per la singola operazione supera l'accesso e fallisce poi la validazione funzionale (`Report has no acquired_documents_summary.items`). In entrambi i casi `EXIT=1` e nessuna output directory è stata creata. Diagnosi: il sandbox causa il diniego filesystem, ma non è l'unico ostacolo; il file scelto non è un report d'acquisizione valido. Nessuna review avviata.

Aggiornamento 2026-12-19 — report d'acquisizione trovato e trascrizione manuale
completata. La ricerca estesa ha individuato il report originale
`P:\Comune\Me.Mo.Ri.a\risultati\runs\andreoli-partigiani-cognome-nome-20261128\run.json`.
L'ID `partigiani_italia:b6b3c9e526723a27:image:1` vi compare una volta come
documento correlato al padre `partigiani_italia:b6b3c9e526723a27`; l'hash del
file immagine coincide con quello dichiarato nel report
(`a946c183922d3c14b2c1175e6eaeab5b060b40a5abdf504a31a4371253d19c4a`). Il
wizard CLI è stato eseguito dall'utente e ha prodotto la receipt esterna
`P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-andreoli-transcription-review\transcription-review-receipt.json`.
La receipt registra `accept_transcription`, copertura parziale e review
completata; trascrizione e revisore sono dichiarati ma non autenticati. Restano
falsi `claim_eligible`, `claim_promotion_allowed`, `canonical_write_allowed` e
`machine_pass`. Il testo manuale contiene 351 caratteri e ripete il passaggio
sul 12-10-44 a Cà di Malanca in combattimento. È lo stesso documento già
esaminato visivamente, quindi non una fonte indipendente; alcuni segmenti
trascritti appaiono incerti o corrotti. La receipt indica come ambito le date
di nascita e morte, mentre il testo registrato è più esteso: non reinterpretare
questa discrepanza senza consulto umano.

`memoria review discover` non elenca questa receipt perché cerca run review
candidate sotto `risultati/runs`; il wizard l'ha salvata direttamente in una
cartella `risultati/r2-r3-andreoli-transcription-review`. Il comando non
segnala errore e questo esito non invalida la receipt. Il problema iniziale era
il file pilot passato al wizard, non un difetto dello schema richiesto dal CLI;
il diniego di lettura sandbox su `P:` resta una condizione d'accesso separata.
I prompt CLI sono stati chiariti e coperti da test di regressione; la receipt
prodotta in precedenza non è stata modificata. Nessun EvidenceClaim o
SourceDocument nuovo.

Confronto visivo orientativo della receipt con l'immagine, svolto il 2026-12-19
senza modificare o sostituire la review umana: risultano leggibili la nascita
17-5-1920 e la caduta 12-10-44 a Cà di Malanca in combattimento. La trascrizione
registrata riporta invece per il ciclo operativo `18-6-144` e `12-10-33`, mentre
l'immagine sembra mostrare `18-6-44` e `12-10-44`. L'utente conferma che la data
iniziale della qualifica gerarchica è chiaramente `31-6-44`; si conserva questa
lettura letterale, pur essendo una data di calendario impossibile. Anche
`combatttimento` appare un
refuso di trascrizione. La receipt resta immutata e non è stata usata per claim.
La correzione del ciclo operativo è stata poi registrata in una seconda receipt
manuale, separata e hash-bound, descritta nell'aggiornamento seguente.

Aggiornamento dopo la correzione manuale — 2026-12-19. L'utente ha completato
una seconda sessione CLI limitata al campo `ciclo operativo`, copertura parziale.
Receipt
`P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-andreoli-transcription-review-cycle-correction-20261219\transcription-review-receipt.json`,
manifest SHA-256 `9170ab2da31c56f46a832d19f6ea0f672513028c7bbd66e3b7b335ee63ff7cd4`;
ProcessedDocumentText hash `955892f053b825e0533d70f739db2acd7b4ca24d91ef1b04e12bfe25584ac644`.
Testo accettato: `dal 18-6-44 al 12-10-44`. La receipt è completa e review-only;
le identità restano non autenticate e ogni flag di claim/promozione/canonizzazione
è falso. La prima receipt non è stata modificata. Il dato `31-6-44` resta nella
trascrizione precedente come lettura letterale confermata dall'utente, con
anomalia calendaria esplicita. Nessun SourceDocument o EvidenceClaim creato.

Procedura verificata per una trascrizione successiva: usare il report originale
`andreoli-partigiani-cognome-nome-20261128\run.json`, selezionare l'ID esatto
dell'immagine, e specificare una nuova cartella di output inesistente. Nel
wizard `ambito` descrive i campi da trascrivere; `copertura` indica parte
(`p`) o tutto il testo leggibile dell'immagine (`f`); il prompt successivo
raccoglie il testo letterale e non può essere vuoto. In questa sessione
l'assistente aveva confuso l'ambito col testo e aveva consigliato di lasciare
vuoto il prompt successivo. Il chiarimento è stato poi corretto e i prompt CLI
sono stati resi espliciti. `i` marca il contenuto dell'ambito come
illeggibile, `q` annulla. La fase separata di review richiede il confronto
umano con l'immagine e la conferma finale prima di scrivere la receipt. Le
identità dichiarate non vengono autenticate e la receipt non promuove claim.
Per correggere una trascrizione già pubblicata, produrre un nuovo artifact
hash-bound in una cartella nuova, senza sovrascrivere quello precedente.
Regressione offline dei prompt: `python -m unittest discover -s
memoria-engine/tests -p test_document_transcription_review.py -v`, 12 test
passati nel virtualenv del progetto.
