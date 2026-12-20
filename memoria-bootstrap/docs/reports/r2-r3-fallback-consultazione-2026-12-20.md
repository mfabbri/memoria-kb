# R2/R3 — ripristino della consultazione

## Causa e correzione

L’host ha interpretato l’errore interno dello strumento web come termine della consultazione. Non era disponibile uno stato HTTP. Il router Luna First riguarda la delega ai modelli. Il trasporto CLI classificava solo richieste effettivamente inviate. La baseline attiva è V2.7.1, con V2.5 consultabile nella storia Git.

`sources online consult` collega l’esito dichiarato dall’host al trasporto HTTPS esistente. Solo `tool_error` con URL esatto autorizzato e budget disponibile attiva una richiesta. Successo, diniego, autenticazione, rate limit e arresto non attivano il fallback. Il comando limita gli host alle due fonti pubbliche di questo intervento, rifiuta redirect e non ritenta HTTP 429. Il chiamante host deve fornire l’esito e il budget. Il comando non intercetta automaticamente `web.run` nella chat.

Il parere nativo `mmr_architect` è stato ricevuto e la receipt CLI correlata alla richiesta `c69a4cc424cb4aa38c06034c24b81814` è stata registrata come evidenza parziale. Il runtime esterno resta non verificato.

## Consultazione effettiva

Un tentativo HTTP per ciascuna pagina pubblica tramite il client PowerShell ha restituito HTTP 200 per [Bassi](https://www.ciportanovia.it/le-fucilazioni/nell-imolese/bassi-giancarlo), [Boschi](https://www.ciportanovia.it/le-fucilazioni/nell-imolese/boschi-dino), [elenco per data](https://www.ciportanovia.it/index.php?path=103_108&route=product%2Fcategory) e [Wikisource](https://it.wikisource.org/wiki/Donne_e_Uomini_della_Resistenza/Dino_Boschi).

Le due schede individuali indicano il 18 ottobre 1944 a via Lasie. L’elenco indica il 28 per entrambi. Bassi risulta nato a Bologna e Boschi a Ozzano. La narrazione delle due schede attribuisce la fucilazione ai tedeschi dopo l’interrogatorio fascista e cita Atlante e dizionario. Le due narrazioni non sono attestazioni indipendenti. Wikisource attribuisce ad ANPI 2010 una biografia di Boschi che indica morte in combattimento a Imola il 18 ottobre e professione di fontaniere.

La verifica reale del nuovo comando su Wikisource ha prodotto `tls_error`, senza stato HTTP, in un tentativo. Il client PowerShell aveva restituito 200. La causa specifica dell’errore TLS della CLI non è stata accertata. Non sono stati disabilitati i controlli TLS. Le osservazioni sono riportate qui senza deposito nel catalogo o promozione di claim.

## Verifica e stato

I 14 test mirati di consultazione e trasporto sono passati con Python 3.13. Coprono fallback sullo stesso URL, arresti, budget, classificazione HTTP e rete e assenza di retry 429. Il comando di test iniziale con Python 3.10 non era compatibile con `datetime.UTC`.

R2/R3 resta aperto. Le pagine di Cenni e Galassi, la provenienza del DOCX e le segnature individuali restano da verificare. Nessuna review o modifica canonica è stata effettuata.
