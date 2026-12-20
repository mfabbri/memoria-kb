# R2/R3 — dossier incrementale Purocielo, 2026-12-16

## Fonte locale esaminata

La CLI `memoria` ha riletto il testo del run esterno
`P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-purocielo-testuale-20261213` con
`documents text-extract`, producendo
`P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-purocielo-text-reextract-20261216`.
Il documento resta `local_docx:4c2ad1d2ab937913`, testo di 122.056 caratteri,
SHA-256 testo `4784b3e2406014c91de014737ed0681be68dee6b7f724259d3c069bb727b1836`,
`unreviewed`, `claim_eligible=false`. È una rielaborazione locale con
provenienza archivistica originaria non chiarita. Le righe attribuite a Galassi
e Montevecchi sono citazioni riportate da quel DOCX, non consultazioni dirette
delle opere.

La CLI `documents mention-preview` ha generato 30 chunk e 679 segmenti deboli,
con estrazione claim disabilitata. La registrazione in catalogo tramite
`documents register-local-source` è stata provata in preview e ha restituito
`WinError 5 Access denied` sul DOCX nel run esterno. Non è stato applicato alcun
record e non sono stati creati claim.

## Nuovi passaggi e confronto con il dossier del 13 dicembre

Tutti i locator seguenti sono offset di caratteri nel `ProcessedDocumentText`
con lo SHA-256 sopra indicato. Gli estremi finali sono esclusivi. Le citazioni
sono qui riassunte, mantenendo la formulazione completa nell'artifact di testo
esterno e indicando pagine attribuite dal DOCX.

| Locator nel DOCX | Attribuzione riportata | Contenuto utile | Confronto / incertezza |
|---|---|---|---|
| 4095–4615 | Montevecchi, *La battaglia di Purocielo*, p. 55, 11 ottobre, Monte Colombo | Un gruppo isolato scende verso la strada Faentina; a Ripa di Sopra incontra una pattuglia tedesca. Il brano riferisce catture e uccisioni, inclusi due partigiani sovietici, e la chiusura di altri in un capanno a Ca’ di Monte Colombo. | Integra il passaggio Galassi p. 353 già nel dossier preliminare. Galassi identifica chi sfugge alla cattura e descrive la fuga verso il rio S. Eufemia; Montevecchi riporta anche catture e destini successivi. La divergenza va verificata sui due volumi, senza unire i gruppi o risolvere i nomi per somiglianza. |
| 7135–7434 | Galassi, *Partigiani nella linea gotica*, p. 336, 10 ottobre, Ca’ di Malanca | Il DOCX attribuisce a Galassi il mancato rientro di Sergio Panov e Carlo Sadavich, poi trovati morti sul sentiero di Poggio Corneto. | È un passaggio nuovo rispetto al brano p. 335 già raccolto. |
| 7434–7733 | Montevecchi, *La battaglia di Purocielo*, p. 34, 10 ottobre, Ca’ di Malanca | Riferisce che all’appello mancavano Sergio della compagnia di Amato e Carlo del comando, trovati morti giorni dopo sul sentiero del Poggio, presso la Scamigna. | Concorda sul mancato rientro e sul ritrovamento, ma il DOCX riporta diversa specificità per Sergio e una diversa denominazione del sentiero. Conservare “Sergio Panov” e “Sergio della compagnia di Amato” come asserzioni attribuite distinte. |
| 11217–11777 | “12 ottobre, Poggio Termine di Sopra”, p. 361; attribuzione al contesto Galassi da verificare sull’edizione | Descrive l’evacuazione dei feriti su barelle improvvisate, la morte di “Deliano” durante il trasporto, Mao lasciato perché intrasportabile e il successivo trasferimento verso Cavina. | Estende la cronologia del dossier oltre gli scontri del 10–11 ottobre. Il frammento isolato non espone in modo sufficiente l’intestazione d’autore: p. 361 va controllata direttamente. |
| 32631–33249 | Galassi, *Partigiani nella linea gotica*, p. 364, 12 ottobre, adunata presso Monte Giornetto/Cavina | Il DOCX riferisce che una parte dei partigiani depose le armi e riporta il caso di Dino Boschi e Giancarlo Bassi, catturati e uccisi in via Lasie. | Aggiunge un esito posteriore alla battaglia, riportato come attribuzione bibliografica del DOCX. |
| 33249–33669 | Montevecchi, *La battaglia di Purocielo*, p. 76 | Riporta la morte di Chicone presso Casetto di Vespignano e la cattura di Dino e Gianni vicino a Imola, seguita dalla fucilazione in via Lasie. | Il DOCX attribuisce alla stessa area due versioni con differenze nei nomi associati e nell’orientamento “a nord” (Galassi) / “a sud” (Montevecchi) della via Lasie. Da sottoporre allo storico e verificare sulle edizioni. |

Altri riferimenti Montevecchi già presenti nel DOCX mappano le pp. 31, 39,
49, 55–58, 72 e 76. I riferimenti p. 72 e successivi riguardano il 14 ottobre
e richiedono una decisione sullo scope cronologico prima di includerli nel
dossier dei combattimenti 10–12 ottobre. La p. 49 è citata per Ca’ di Marcone
l’11 ottobre e descrive esaurimento delle munizioni e caduti durante il
ripiegamento; la p. 39 è citata per Ca’ di Gostino e la situazione del comando.
Sono piste bibliografiche nel DOCX, non evidenza indipendente.

## Riconciliazione prudente

- Il dossier del 13 dicembre conteneva cinque estratti, inclusi Galassi p. 335,
  Galassi p. 353, Montevecchi p. 31 e i passaggi sul trasferimento/fucilazione
  del 16–18 ottobre. Le nuove porzioni ampliano la comparazione al 10 ottobre
  p. 336/p. 34, al combattimento di Monte Colombo p. 55 e all’evacuazione e
  agli esiti del 12 ottobre p. 361/p. 364/p. 76.
- I brani derivano da un unico DOCX rielaborato. Non sono fonti indipendenti e
  non verificano le citazioni originali. Le divergenze su Sergio, Carlo
  Sadavich, gli esiti a Monte Colombo e i fatti di via Lasie restano aperte.
- Nessun EvidenceClaim è stato creato. Mancano origine archivistica chiarita,
  consultazione delle pagine originali e registrazione del DOCX nel catalogo.

## Bibliografia già autorizzata, senza nuovi tentativi

I report esterni esistenti sono stati riletti senza rilanciare query:

- Google Books: piano di due titoli, ma la sola query inviata per Galassi ha
  ricevuto HTTP 429; il consumer ha interrotto il run prima della query
  Montevecchi. Nessun retry né inferenza di assenza.
- Internet Archive: query esatte per Galassi e *La battaglia di Purocielo*,
  entrambe completate con zero record.
- Open Library: query esatta *La battaglia di Purocielo* con zero record; i due
  record presenti riguardano l’opera di Galassi e restano accesso non verificato.
- Non sono state inviate nuove query live in questa sessione. Una nuova ricerca
  per il titolo Montevecchi richiede un attempt distinto, perché l’attempt
  Google Books si è arrestato al 429 prima di quella query.

## Dipendenze e richieste

### Richiesta pronta per la Biblioteca Istoreco — non inviata

**Destinatario:** biblioteca@istoreco.re.it  
**Oggetto:** Consultazione o riproduzione parziale di pagine — Galassi, *Partigiani nella linea gotica*

Buongiorno,

sto svolgendo una ricerca storica sui combattimenti di Purocielo e Ca’ di
Malanca dell’ottobre 1944. Vorrei consultare il volume di Nazario Galassi,
*Partigiani nella linea gotica* (University Press Bologna, 1998, ISBN
88-86946-18-X), che risulta nel catalogo della Biblioteca Ettore Borghi con
inventario 1098.

Mi interessano in particolare le pagine 335–336, 353, 356, 361 e 364. È
possibile consultare il volume in sede oppure ottenere la riproduzione di
queste sole pagine per uso di studio, nel rispetto delle condizioni e dei
limiti di diritto d’autore? Vi chiedo inoltre di indicarmi modalità di accesso,
eventuali costi e tempi.

Grazie per l’attenzione.

Cordiali saluti

La bozza non è stata inviata. La scheda locale RE0111 osservata nella sessione
precedente indicava una copia disponibile, inventario 1098. L’accesso al testo
resta una dipendenza esterna.

### Confronto offline fra i record SBN e i riferimenti di pagina nel DOCX

È stato confrontato il report SBN già acquisito con le citazioni riportate nel
DOCX (senza consultare nuovamente la rete). I record CFI 0261559 (1993, terza
ristampa) e CFI 0106963 (stampa 1987) descrivono entrambi 109 pagine e quattro
tavole. Le pagine attribuite dal DOCX a Montevecchi — 31, 34, 39–40, 49, 55–58
e 76 — rientrano nella paginazione descritta da entrambi. Pertanto la sola
compatibilità della numerazione non identifica quale edizione sia stata usata
nel DOCX e non conferma le citazioni.

Il record del 1993 attribuisce la cura al Centro residenziale Ca' di Malanca e
riporta MO0155 tra le localizzazioni; il record del 1987 attribuisce la cura
all'A.N.P.I. Il record RAV 2202563 del 2025 descrive 105 pagine e non compare
fra i candidati identificati da questa ricerca come edizione citata nel DOCX.
La descrizione del 2025 non consente comunque di escluderlo sulla sola base
delle pagine, che restano entro 105. Tutti e tre i record sono bibliografici,
non copie consultate. Nei record letti, gli artefatti SUTRS impediscono di
usare i caratteri iniziali del titolo come criterio editoriale affidabile.

**Conclusione limitata:** i metadati rendono compatibili almeno le edizioni
1987 e 1993 con la numerazione citata; non determinano l'esemplare né
l'edizione del testo locale. L'attribuzione dei singoli passaggi resta quella
riportata dal DOCX e non è stata verificata sulle opere. Il dato localizzativo
MO0155 non prova disponibilità attuale. Per discriminare le edizioni occorrono
frontespizio/colophon o conferma del possessore; per verificare la storia
servono le pagine originali e confronto umano dei passaggi e delle divergenze
sui caduti del 10–12 ottobre.
### Richiesta pronta per il Centro residenziale Ca' di Malanca — non inviata

**Destinatario:** da individuare sul canale istituzionale del Centro, senza invio
in questa sessione  
**Oggetto:** Verifica bibliografica e consultazione parziale — Ferruccio Montevecchi,
*La battaglia di Purocielo*

Buongiorno,

sto svolgendo una ricerca storica sui combattimenti di Purocielo e Ca' di
Malanca dell'ottobre 1944. Una ricerca nel catalogo SBN ha restituito record
attribuiti a Ferruccio Montevecchi per *La battaglia di Purocielo*: una
ristampa del 1993, a cura del Centro residenziale Ca' di Malanca (ICCU CFI
0261559), e un'edizione stampata nel 1987 a cura dell'A.N.P.I. (ICCU CFI
0106963). La trascrizione catalografica presenta caratteri corrotti, quindi
vorrei verificare quale edizione corrisponde alla copia eventualmente
consultabile.

Nel dossier locale sono presenti riferimenti attribuiti alle pagine 31, 34,
39–40, 49, 55–58 e 76. Sarebbe possibile confermare i dati editoriali e le
pagine pertinenti, consultare il volume in sede o ottenere riproduzioni limitate
per uso di studio, nel rispetto delle condizioni e del diritto d'autore? In
particolare, vorrei confrontare i passaggi sulle giornate del 10–12 ottobre
1944 e le differenze di attribuzione già rilevate nel dossier. Vi chiedo anche
modalità, eventuali costi e tempi.

Grazie per l'attenzione.

Cordiali saluti

La bozza è preparatoria e non è stata inviata. Non è stato individuato un
indirizzo di destinazione verificato. L'accesso a una copia e la conferma
delle pagine restano dipendenze esterne.
### Punti per lo storico

1. Verificare su Galassi pp. 336, 361 e 364 le attribuzioni e le sequenze
   riportate dal DOCX, inclusa l’intestazione della p. 361.
2. Confrontare Galassi p. 353 con Montevecchi pp. 55–58 sui gruppi a Monte
   Colombo, le catture e le uccisioni.
3. Chiarire se il “Gianni” di Montevecchi p. 76 corrisponde a Giancarlo Bassi
   citato nel DOCX sotto Galassi p. 364, e risolvere la discrepanza
   nord/sud di via Lasie solo tramite le opere o fonti indipendenti.
4. Decidere se estendere il perimetro cronologico al 13–14 ottobre prima di
   usare le citazioni Montevecchi pp. 39, 49 e 72.

## Stato operativo

R2/R3 prosegue in modalità offline. Nuovi passaggi sono stati individuati nel
DOCX locale e confrontati con il dossier preliminare, ma non costituiscono
nuove fonti documentarie indipendenti. Il volume Galassi è localizzato presso
MO0155 e RE0111, con consultazione/riproduzione ancora da ottenere. Il volume
Montevecchi non è stato identificato come copia accessibile. L’obiettivo non è
chiuso.

## Continuazione offline — verifica CLI successiva

La CLI `sources offline status` ha confermato 30 cartelle processate e 8
cartelle candidate da processare, senza file rilevati al livello inventariato.
Tra queste compare `mvp_purocielo`, che resta una pista da esaminare tramite
una route CLI esplicita. La CLI `inventory --section all` ha mostrato le
directory principali dei risultati, senza inventariare ricorsivamente i loro
contenuti.

È stato tentato `bibliography retrieve-matches` sul testo rielaborato per
“Purocielo” e “Montevecchi”. Entrambi i tentativi sono falliti perché il path
esplicito al JSON passato al comando non esiste. Il percorso della directory
di run è presente, ma il nome del file usato nel comando non è stato verificato
prima dell'invocazione. Non si considera quindi questo un risultato negativo
della ricerca testuale. La query `bibliography dossier-list` per ISBN non ha
potuto aprire il catalogo indicato (`unable to open database file`). Nessun
accesso diretto o sostitutivo al database è stato effettuato.

Non sono stati acquisiti nuovi passaggi in questa continuazione e non sono
state rilanciate ricerche live. Restano utilizzabili come risultati solo i
locator già descritti in questo dossier. Percorsi indipendenti ancora da
provare tramite CLI sono l'esame esplicito dei documenti della cartella
`mvp_purocielo` e la ripetizione mirata di `retrieve-matches` dopo aver
individuato il nome corretto dell'artifact con un inventario CLI supportato.
L'accesso ai volumi e la provenienza del DOCX restano dipendenze esterne.

## Percorso candidato e proposta circoscritta

La preview CLI di `documents register` sulla cartella
`P:\Comune\Me.Mo.Ri.a\documenti_da_processare\mvp_purocielo` ha trovato sei
immagini con sidecar già esistenti, senza creare o aggiornare sidecar. La
preview di `documents process` ha identificato i sei file come pagine di profili
di `partigiani_italia` per Andreoli Dino e Balboni William e li ha classificati
tutti `would_process`; nessuno ha testo OCR già presente. Poiché OCR T41 è
sospeso, non è stato eseguito. Questi materiali potrebbero essere pertinenti
solo dopo un'estrazione autorizzata e una verifica del contenuto. Non sono
nuove evidenze per il dossier allo stato attuale.

Il profilo Google Books prevede una query per edizione, al massimo una
richiesta e nessun retry automatico. Il precedente run autorizzato per due
titoli si è arrestato con HTTP 429 dopo la query Galassi, prima di inviare la
query Montevecchi. Proposta, non eseguita: fonte Google Books public volume
metadata; query esatta `intitle:"La battaglia di Purocielo"`; un solo attempt
nuovo, una richiesta, soli metadati e nessun accesso o download dell'opera;
stop immediato in caso di 429, errore o risposta non interpretabile. L'esito
potrà fornire candidati bibliografici, non testo né claim. Serve autorizzazione
specifica per questo nuovo attempt, poiché non è un retry del precedente
tentativo concluso.

## Nuovi passaggi emersi dalla preview CLI

Una nuova esecuzione `documents mention-preview` sul JSON testuale esplicito
ha rigenerato in un run separato 30 chunk, 679 segmenti deboli e 1.085
menzioni, con `claim_extraction_allowed: false`. La preview ha permesso di
selezionare altri due passaggi attribuiti a Montevecchi nel medesimo DOCX
rielaborato. I locator sono offset assoluti nel testo associato allo
`source_document_id` già indicato, con estremi finali esclusivi.

| Locator | Attribuzione riportata | Passaggio | Confronto e limite |
|---|---|---|---|
| 92189–93046 | Montevecchi, *La battaglia di Purocielo*, pp. 39–40, 11 ottobre, Ca’ di Gostino | Il DOCX descrive allarme e panico al comando, con circa trenta persone presenti; riferisce poi che un gruppo di anziani partigiani deviò verso la vigna e che i tedeschi spararono, causando caduti e feriti mortalmente tra persone indicate con nomi o soprannomi. | Specifica il quadro del comando dell’11 ottobre rispetto ai passaggi di Galassi già nel dossier preliminare, ma non stabilisce identità e sequenza dei gruppi. La formulazione e la numerazione delle pagine vanno verificate sull’opera. |
| 23281–23622 | Montevecchi, *La battaglia di Purocielo*, p. 49, 11 ottobre, Ca’ di Marcone | Riferisce scarsità di munizioni e rischio di accerchiamento; dopo un ordine attribuito a Tito, i partigiani abbandonarono la posizione e si ritirarono lungo il sentiero. | Aggiunge un punto di confronto per il ripiegamento rispetto ai passaggi già raccolti. Il testo locale non consente di collegare con certezza questo gruppo a nomi o ad altri episodi descritti nel dossier. |

Questi segmenti sono output di ricerca nel testo, non nuove fonti. La
provenienza del DOCX resta non chiarita e l'indicizzazione nel catalogo
probatorio non è riuscita: `bibliography retrieve-matches` restituisce
`Receipt is not indexed in this catalog`. I segmenti restano quindi indizi
documentali attribuiti, senza SourceDocument registrato e senza claim.

## Tentativo bibliografico e fallback OCR — 2026-12-19

È stato eseguito un singolo attempt isolato Google Books per
`intitle:"La battaglia di Purocielo"`, con budget una richiesta e soli
metadati. Il runner ha consumato una richiesta ma ha registrato un
`PermissionError` locale sul proxy di rete (`aswMonFltProxy`), senza status
HTTP e senza risultati. Report e ledger sono conservati in
`P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-google-books-montevecchi-20261219`.
Il report è stato salvato come `title-search-report.json` dopo un errore
strumentale di rinomina atomica del runner; la richiesta non è stata rilanciata.
Il vecchio run Galassi è rimasto a una richiesta e al suo 429.

Poiché il tentativo Google Books non ha restituito metadati, su autorizzazione
esplicita dell'utente la CLI `documents process --apply` ha eseguito OCR delle
sei immagini già presenti nella route `mvp_purocielo`, lingua `ita+deu+rus`, un
worker. Run esterno
`P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-mvp-purocielo-ocr-20261219`.
Esito: sei immagini processate, zero errori. La successiva `documents
mention-preview` ha prodotto sei chunk, sei segmenti e dodici menzioni,
`claim_extraction_allowed: false`. Tutti e sei i testi OCR risultano
`low_confidence`; nessun testo OCR automatico è stato promosso a trascrizione.

### Passaggio documentario visivamente leggibile

È stata aperta l'immagine `andreoli-dino-b6e486aa0bb5-image-1.jpg`, SHA-256
`a946c183922d3c14b2c1175e6eaeab5b060b40a5abdf504a31a4371253d19c4a`, derivata
dalla scheda Partigiani d'Italia `Andreoli, Dino`, acquisita il 2026-06-07.
Il record padre è `partigiani_italia:b6b3c9e526723a27`, `stored`, `unreviewed`,
`claim_eligible: true`; il documento immagine derivato è
`partigiani_italia:b6b3c9e526723a27:image:1`, `unreviewed`,
`claim_eligible: false`. La provenance del sidecar è
`online_source_acquisition`; la segnatura archivistica originaria del modulo
non è valorizzata.

Lettura visiva preliminare della scheda intitolata “Caduto Bologna — Scheda
personale”: nome Dino Andreoli; il campo di morte appare come “12-10-44 a Cà
di Malanca in combattimento”. La formulazione manoscritta è leggibile
nell'immagine, mentre l'OCR della stessa pagina ha confidence media 43,96 e
non l'ha recuperata correttamente. Questo è un passaggio nuovo rispetto al
dossier del 13 dicembre e alla rielaborazione DOCX, che non nomina Andreoli
come caduto a Ca' di Malanca. Va mantenuto come attestazione della scheda
digitale, da controllare da un revisore sulla scansione e da ricondurre al
fondo/modulo originale. Non ho creato EvidenceClaim: il documento immagine ha
`claim_eligible: false` e lo stato è `unreviewed`.


## Cinque incrementi di verifica visiva delle immagini già acquisite — 2026-12-19

Le immagini sono state controllate una per una in visualizzazione diretta. Si
tratta di esame preliminare non sostitutivo della review archivistica. Gli OCR
esistenti restano `low_confidence`; i derivati immagine restano
`claim_eligible=false` e `unreviewed`.

1. **Scheda di caduta Dino Andreoli** — derivato
   `partigiani_italia:b6b3c9e526723a27:image:1`, SHA-256
   `a946c183922d3c14b2c1175e6eaeab5b060b40a5abdf504a31a4371253d19c4a`.
   La grafia del campo è leggibile come “Caduto il 12-10-44 a Cà di Malanca
   in combattimento”. Conferma visivamente il contenuto riferito nella nota
   precedente. Non chiarisce l'ora, il contesto dello scontro né la segnatura
   del modulo originale.
2. **Retro/annotazioni della scheda Andreoli** — derivato
   `partigiani_italia:b6b3c9e526723a27:image:2`, testo OCR SHA-256
   `9f647bc5b06fe42b206f5ece5890b7000df4d21b4b6b674076a69380cc672e8a`.
   La pagina annota la residenza a S. Lazzaro di Savena, Bologna. Non aggiunge
   dettagli sull'evento o sulla causa della morte.
3. **Scheda CLNAI associata al profilo Andreoli** — derivato
   `partigiani_italia:b45553cd6b1673d8:image:1`, immagine SHA-256
   `ed09344530f228e482b61fb5db9bbb9ed092f6d74709a3811db9402a3051a16b`.
   L'immagine mostra il nominativo Dino Andreoli e il nome di battaglia
   “Sondrio = Samolaco”, in una tessera del Corpo Volontari della Libertà,
   Comando Regionale Lombardo. Non riporta il fatto di Ca' di Malanca né una
   data di morte. Pur essendo associata al medesimo profilo digitale, questa
   scheda non va usata da sola per risolvere identità o divergenze tra i
   moduli.
4. **Scheda Balboni William** — derivato
   `partigiani_italia:dadc75fad9db03ae:image:1`, immagine SHA-256
   `a14f33af7e4d7833dea3c92d742c86198e6933b9fc5cdc7db1efc89e5092faca`.
   Il modulo riporta il nominativo William Balboni e la voce manoscritta
   “Disperso” nel campo “Caduto il”. Il ciclo operativo termina l'11-10-44,
   dato di servizio che da solo non prova la data o il luogo della morte.
5. **Annotazioni della scheda Balboni** — derivato
   `partigiani_italia:dadc75fad9db03ae:image:2`, testo OCR SHA-256
   `caec113c7ebcde8d6f4e64192eb08b6a1f986a8a5879af557065da3ced1ff1c2`.
   La pagina riporta una residenza indicata come Codigoro, via Comunale 27,
   Ferrara; non fornisce un passaggio sull'evento di Purocielo. Non viene
   utilizzata come evidenza dell'11 ottobre.

**Risultato dei cinque controlli:** un'attestazione visivamente leggibile
sulla scheda digitale di Andreoli, una nota di residenza, una scheda CLNAI
senza dato di morte, una scheda Balboni con annotazione ‘Disperso’ e una nota di residenza Balboni. Solo il primo controllo aggiunge o
rafforza un passaggio pertinente al 12 ottobre. Le altre quattro verifiche
circoscrivono i limiti e prevengono inferenze improprie. Nessun EvidenceClaim
è stato creato e la segnatura/fondo originario delle schede resta ignota.

## Cinque incrementi di confronto con le righe locali Storia e Memoria — 2026-12-19

La CLI `documents text-extract` ha estratto quattro righe già conservate nella
route offline `mvp_purocielo`. La CLI `documents mention-preview` ha poi
prodotto 4 chunk, 7 segmenti e 13 menzioni, con `claim_extraction_allowed:
false`. Le righe di tabella restano `unreviewed`; la preview segnala anche
falsi positivi come “Riga Excel” come menzione persona, perciò non è stata
usata per inferire identità.

1. **Andreoli, riga Bologna 336.** `storia-memoria-bo-excel-andreoli-dino-
   bologna-336-ebc49cb85ca8`, testo SHA-256
   `63b87b995808169571e45a7b59a039155dfcaf2a80a724eff9e432e8df61d2a8`.
   La riga riporta nato a S. Lazzaro di Savena il 17 maggio 1920, 36ª
   Bianconcini Garibaldi e “Cadde in combattimento a Brisighella (RA) il
   13.10.44”. È in conflitto con la scheda manoscritta Andreoli, che riporta
   12-10-44 a Cà di Malanca in combattimento. Si conservano entrambe le
   attestazioni con fonte, data e luogo distinti; nessuna delle due viene
   corretta o preferita in questa fase.
2. **Andreoli, riga Ravenna 178.**
   `storia-memoria-bo-excel-andreoli-dino-ravenna-178-d4c15557d98f`, testo
   SHA-256 `6bc29bd456fb8f2d3988437a0f76fa66afa7ff99f0676b302f7d267fb31b0d0e`.
   Riporta nascita a Cesena il 20 settembre 1921 e appartenenza alla 28ª
   Brigata Garibaldi “Mario Gordini”, senza un evento di morte. Nome uguale e
   stessa associazione di profilo non bastano a identificarlo con l'Andreoli
   della riga 336 o della scheda di Ca' di Malanca; nascita e formazione
   differiscono. Trattare come possibile omonimia/collisione di profilo.
3. **Balboni, riga Bologna 738.**
   `storia-memoria-bo-excel-balboni-william-bologna-738-c10195d755a5`, testo
   SHA-256 `cd4ce108697d37939879941ec8132e1eba6b636d0385ad4d97c2dc29171db66f`.
   Riporta la 36ª Bianconcini Garibaldi e nessun dato sull'evento o sullo
   stato finale. Non costituisce conferma indipendente del luogo di Puro Cielo.
4. **Balboni, riga Ferrara 149.**
   `storia-memoria-bo-excel-balboni-william-ferrara-149-abe9c5d13cd9`, testo
   SHA-256 `9ff0759d3ef90a598dd2dafc5e45165458bfe6cfd172e3fd0cc37e5f4e10e2bd`.
   Riporta nascita a Ferrara il 9 maggio 1922, 36ª Bianconcini e “Disperso
   dopo un combattimento a Puro Cielo nei pressi di Brisighella (RA)”. È
   coerente sullo stato “Disperso” con il campo visivamente leggibile della
   scheda Balboni e aggiunge il riferimento geografico, ma non dà la data del
   combattimento. La relazione fra la riga locale e il modulo digitale, e la
   loro indipendenza documentaria, non sono accertate.
5. **Confronto visivo/testuale Balboni.** La scheda
   `partigiani_italia:dadc75fad9db03ae:image:1` (immagine SHA-256
   `a14f33af7e4d7833dea3c92d742c86198e6933b9fc5cdc7db1efc89e5092faca`)
   reca chiaramente “Disperso” nel campo “Caduto il”; la riga Ferrara 149
   riporta la medesima condizione e Puro Cielo, vicino a Brisighella. Questo
   confronto rafforza la candidatura di una corrispondenza tra i record, ma
   non dimostra l'identità archivistica o l'indipendenza delle due attestazioni.
   La scheda riporta inoltre nascita a Codigoro (Ferrara), 9 maggio 1922, e
   formazione 36 Bianconcini, coerenti con la riga Ferrara 149. Non fornisce
   una data di morte e la fine del ciclo operativo all'11 ottobre non va
   convertita in data dell'evento.

**Esito:** nuova discrepanza da sottoporre allo storico per Andreoli
(12 ottobre/Ca' di Malanca contro 13 ottobre/Brisighella); nuova pista su
Balboni come disperso dopo un combattimento a Puro Cielo, senza data precisa.
Nessun claim registrato. Le quattro righe sono estratti di record locali
indicizzati, non nuove acquisizioni delle schede originarie; provenienza e
indipendenza richiedono verifica.

## Cinque incrementi offline successivi — 2026-12-19

1. **Riconferma del perimetro locale.** `memoria sources offline status`
   eseguito sul data root corretto `P:\Comune\Me.Mo.Ri.a` conferma 8 cartelle
   candidate e 30 cartelle processate. È discovery read-only, non prova del
   contenuto di tutte le cartelle. La route `mvp_purocielo` resta la fonte dei
   materiali esaminati.
2. **Conflitto Andreoli.** La riga Storia e Memoria Bologna 336 riporta 13
   ottobre 1944 a Brisighella; la scansione `partigiani_italia:b6b3c9e526723a27:image:1`
   riporta 12 ottobre a Cà di Malanca. Entrambi gli estratti sono associati al
   candidato profilo Dino Andreoli, ma sono attestazioni discordanti e non è
   determinato se descrivano lo stesso evento o registrazioni corrette.
3. **Possibile omonimia Andreoli.** La riga Ravenna 178, associata nel sidecar
   allo stesso profilo candidato, indica nascita a Cesena nel 1921 e 28ª Brigata
   “Mario Gordini”; la riga Bologna 336 e la scheda di Ca' di Malanca indicano
   dati biografici e formazione diversi. Trattare l'associazione automatica
   come conflitto di profilo da review, senza fondere le persone.
4. **Riga Balboni Bologna 738.** Conferma solo l'appartenenza alla 36ª
   Bianconcini Garibaldi. Non aggiunge data, luogo o stato e non risolve il
   record Ferrara 149.
5. **Balboni Ferrara 149 confrontato con la scansione.** La riga dice
   “Disperso dopo un combattimento a Puro Cielo nei pressi di Brisighella”.
   Il modulo visivo Balboni legge “Disperso”; riporta inoltre nascita a
   Codigoro/Ferrara il 9 maggio 1922 e formazione 36 Bianconcini, compatibili
   con la riga Ferrara. La convergenza di campi sostiene l'associazione come
   candidata, ma non prova che i due artifact abbiano provenienza indipendente
   né fissa la data del combattimento.

La CLI `documents mention-preview` sui quattro estratti ha prodotto 4 documenti,
7 segmenti e 13 menzioni; claim extraction era disabilitata e alcune menzioni
sono falsi positivi, inclusa “Riga Excel”. Non è stata usata per l'identità.
Un tentativo CLI `documents text-extract` sul CSV legacy ha restituito
`raw_file_missing`, benché il file CSV sia presente nel percorso indicato come
`original_path`: il sidecar del pilot non fornisce il binding `raw_file`
richiesto. Il CSV è inoltre marcato `claim_eligible: false` e il codice lo
classifica come seed legacy dismesso; non è stato aggirato il contratto con
letture dirette o modifiche al sidecar.

Artifact CLI esterni: `P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-storia-memoria-rows-text-20261219`,
`P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-storia-memoria-rows-mentions-20261219` e
`P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-caduti-csv-text-20261219`. Non sono stati
creati EvidenceClaim o SourceDocument e non è stata lanciata ricerca live.
Domande per lo storico: verificare la lettura del nome e del campo di morte
sull'immagine; identificare il modulo e la sua segnatura/fondo; confrontare la
data del 12 ottobre con Galassi p. 364 e con le cronologie del dossier,
distinguendo l'attestazione della scheda dalla ricostruzione narrativa.

### Trascrizione manuale Andreoli — 2026-12-19

La ricerca del report originale ha trovato
`P:\Comune\Me.Mo.Ri.a\risultati\runs\andreoli-partigiani-cognome-nome-20261128\run.json`.
Il report contiene una sola occorrenza dell'immagine
`partigiani_italia:b6b3c9e526723a27:image:1`, legata al documento padre
`partigiani_italia:b6b3c9e526723a27`. L'hash SHA-256 del file immagine verificato
contro il report è `a946c183922d3c14b2c1175e6eaeab5b060b40a5abdf504a31a4371253d19c4a`.

Il wizard ufficiale `memoria documents transcription-wizard` è stato completato
dall'utente. Receipt
`P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-andreoli-transcription-review\transcription-review-receipt.json`,
hash manifest `d58cdc0c418dd28e34005c6276d9e29868e0b623bff48897d1e524fea760d573`;
ProcessedDocumentText `image-1.text.json`, hash `c4b4481b64b6b57f8ce7f9d8b4aa4411cdf9c07942a263ff96ab6612ac3d000c`.
Esito `accept_transcription`, copertura `partial`, review completa. La receipt
attesta consultazione dell'immagine, ma le identità di trascrittore e revisore
non sono autenticate. Il testo resta `claim_eligible: false`, senza promozione,
scrittura canonica, risoluzione d'identità o machine pass.

La trascrizione registrata comprende la frase «caduto il 12-10-44 a cà di
malanca in combatttimento» e ripete quindi il dato già letto sulla stessa
scheda, senza costituire conferma da fonte indipendente. Il testo completo è
lungo 351 caratteri e contiene anche forme dubbie o apparentemente corrotte.
La receipt dichiara come ambito «nato il 17-5-1920, caduto il 12-10-44», mentre
il testo trascritto è più ampio. Mantenere visibile questa differenza e
sottoporla allo storico, senza correggere la trascrizione già hash-bound.

Il comando `memoria review discover` non trova la receipt perché cerca run
review candidate sotto `risultati/runs`, mentre il wizard ha scritto la cartella
direttamente sotto `risultati`. È un limite di discovery delle run, non un
fallimento del wizard. Il blocco iniziale derivava dall'uso del pilot JSON come
report d'acquisizione; il report conforme è stato poi reperito. Nessun nuovo
EvidenceClaim o SourceDocument è stato creato.

### Confronto orientativo trascrizione/immagine — 2026-12-19

Confronto visivo svolto in questa sessione per individuare divergenze, senza
emettere una nuova receipt né sostituire la review umana. Nell'immagine sono
leggibili la nascita `17-5-1920` e la riga di morte `12-10-44 a Cà di Malanca
in combattimento`, coerenti col passaggio centrale della trascrizione. Nel
campo del ciclo operativo l'immagine sembra riportare `18-6-44` e `12-10-44`,
mentre il testo hash-bound riporta `18-6-144` e `12-10-33`. L'utente conferma
che la data iniziale della qualifica gerarchica è chiaramente `31-6-44`.
Mantenere la lettura letterale, annotando che è una data di calendario
impossibile, senza normalizzarla o sostituirla. `combatttimento` nel testo appare un
refuso rispetto alla parola leggibile nell'immagine. Non correggere il testo o
la receipt già pubblicati; richiedere una nuova trascrizione manuale per i
campi dubbi. Questa osservazione visiva dell'agente non è una decisione
archivistica e non crea una fonte indipendente o un claim.

### Receipt correttiva del ciclo operativo — 2026-12-19

L'utente ha completato una seconda sessione con il transcription-wizard,
limitata al campo `ciclo operativo` e a copertura parziale. Receipt
`P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-andreoli-transcription-review-cycle-correction-20261219\transcription-review-receipt.json`,
con manifest SHA-256 `9170ab2da31c56f46a832d19f6ea0f672513028c7bbd66e3b7b335ee63ff7cd4`.
ProcessedDocumentText `image-1.text.json`, hash
`955892f053b825e0533d70f739db2acd7b4ca24d91ef1b04e12bfe25584ac644`, registra
`dal 18-6-44 al 12-10-44`, decisione `accept_transcription` e stato
`human_reviewed_transcription`. Le identità dichiarate non sono autenticate;
`claim_eligible`, promozione e scrittura canonica restano false.

Questa receipt aggiunge una trascrizione parziale separata, legata allo stesso
documento immagine e allo stesso hash della fonte. Non modifica né sana la
prima receipt, che conserva gli errori nei campi del ciclo operativo. Per la
qualifica, l'utente conferma la lettura letterale `31-6-44`; conservarla come
compare nel documento e annotare l'impossibilità calendaria, senza normalizzarla.
Non sono stati creati SourceDocument o EvidenceClaim.

Procedura operativa verificata: per ogni immagine usare il report originale
`P:\Comune\Me.Mo.Ri.a\risultati\runs\andreoli-partigiani-cognome-nome-20261128\run.json`
e il suo `source_document_id` figlio esatto. L'`output-dir` deve essere nuovo,
perché il wizard rifiuta directory già esistenti. Nel wizard l'ambito è una
descrizione dei campi, la copertura distingue porzione (`p`) da intera immagine
(`f`), e il prompt successivo richiede il testo letterale. `i` marca il campo
come illeggibile e `q` annulla senza pubblicare. Dopo la trascrizione, un
revisore umano confronta il testo con l'immagine e conferma, respinge o marca
incerta la lettura; la receipt viene pubblicata solo con conferma finale.
Trascrittore e revisore sono identificativi dichiarati, non autenticati. Una
correzione crea una nuova receipt hash-bound e non sovrascrive quella precedente.
In questa sessione l'assistente aveva confuso il prompt dell'ambito per il
testo e aveva suggerito di lasciare vuoto il prompt obbligatorio successivo.
L'indicazione era errata; la distinzione è stata chiarita e i prompt CLI resi
espliciti con test di regressione.
Test dei prompt aggiornati eseguiti offline con
`python -m unittest discover -s memoria-engine/tests -p test_document_transcription_review.py -v`:
12 test passati nel virtualenv del progetto.

Il primo insuccesso derivava dall'aver passato `ricerche\mvp\pilot_documents.json`,
un elenco pilot privo di `acquired_documents_summary.items`. La lettura sandbox
ha inoltre negato l'accesso a `P:` prima della validazione del contenuto. La
ricerca limitata inizialmente a cartelle di processing non aveva incluso tutti
i run. Una ricerca estesa per l'ID immagine esatto nel workspace ha individuato
il report valido in `risultati\runs\andreoli-partigiani-cognome-nome-20261128\run.json`.
Questi sono due problemi separati: permesso di lettura sul percorso esterno e
scelta dell'input. Non è stato necessario ricostruire il report né modificare
la configurazione sandbox.

`memoria review discover` individua run candidate del workflow review sotto
`risultati/runs`; non cerca report d'acquisizione e non indicizza le receipt di
trascrizione salvate direttamente in una cartella figlia di `risultati`.
L'assenza di risultati in quel comando non invalida una receipt prodotta dal
transcription-wizard.

### Scheda per la prossima review umana

| Oggetto | Verifica richiesta | Stato e limite |
|---|---|---|
| Dino Andreoli | Verificare segnatura e fondo della scheda e confrontare il 12 ottobre a Cà di Malanca con il 13 ottobre a Brisighella della riga Bologna 336. | Due receipt della stessa scheda, la seconda limitata al ciclo operativo. Conservare entrambe le letture; nessuna decisione storica acquisita. |
| Andreoli, riga Ravenna 178 | Verificare nascita e formazione contro documenti identificabili. | Possibile omonimia, identità non risolta. |
| William Balboni | Verificare origine della scheda e dipendenza della riga Ferrara dalla stessa fonte. | «Disperso» nella scheda; la riga riferisce il combattimento a Puro Cielo senza provare indipendenza. |
| Galassi e Montevecchi | Consultare frontespizio, colophon e pagine citate nelle richieste predisposte. | Edizione Montevecchi non determinata; le citazioni del DOCX restano indirette. |
| DOCX locale | Chiedere al detentore autore, data, origine e catena di trasmissione della rielaborazione. | Provenienza archivistica non chiarita; registrazione non applicata. |

Per ciascun punto il revisore può restituire riferimento consultato, esito e
motivazione, oppure rinvio motivato. La scheda non registra decisioni di review.
