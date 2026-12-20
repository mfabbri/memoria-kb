# R2/R3 Purocielo — prova German Docs in Russia

## Prova live tramite CLI

Il 20 dicembre è stato eseguito `./memoria.ps1 sources online run` con fonte `german_docs_in_russia_wwii`, profilo esistente Bassi Giancarlo, limite 1 e tentativo `browse-fond-500`, con acquisizione abilitata. Il run è conservato in `P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-german-docs-qualification-20261220`.

La CLI ha restituito exit code 0 e `archival_hierarchy_candidates_truncated`. Il report registra 25 acquisizioni testuali, zero immagini correlate. Sono descrizioni di nodi della gerarchia, non 25 fascicoli primari pertinenti a Bassi. Il nodo iniziale comprende inventari generici. Nessun documento del caso Purocielo è stato identificato con questa prova.

Il tentativo `browse-opis-12475` è stato rifiutato come non applicabile al profilo selezionato, prima della ricerca. Le condizioni `has_italy_or_apennine_context`, `has_unit_or_place_context` e `has_intelligence_or_partisan_context` presenti nella strategia non sono implementate nel valutatore di condizioni esaminato. Il profilo nominativo non fornisce inoltre un soggetto archivistico di luogo o reparto.

## Valutazione tecnica

L'esecutore consulta un URL gerarchico. Nel percorso esaminato non è stata dimostrata la selezione automatica di un inventario pertinente, del fascicolo e della pagina. Il downloader di immagini esiste come componente separato e richiede URL e segnatura espliciti. La sola acquisizione testuale del report non prova l'acquisizione delle scansioni.

I metadati generati riportano `unreviewed` e `claim_eligible=True` anche per le descrizioni. Tale flag tecnico non attesta pertinenza o validità storica. Nessun claim è stato promosso o registrato nel catalogo probatorio in questa prova.

## Prossimo incremento proposto

Serve un percorso CLI delimitato che accetti una domanda per luogo o formazione, selezioni nodi pertinenti nella gerarchia e acquisisca pagine consentite con segnatura, URL, data e hash. Verificare separatamente risultati assenti, candidati ambigui e accesso bloccato. Il riferimento a XIV Panzerkorps nell'inventario dichiarato è una pista da verificare, non un'attribuzione del caso. Prima di qualificare il connettore occorre una prova su un fascicolo pertinente con riapertura offline. La modifica tecnica resta da autorizzare. Nessuna modifica al connettore o alla configurazione è stata effettuata.
