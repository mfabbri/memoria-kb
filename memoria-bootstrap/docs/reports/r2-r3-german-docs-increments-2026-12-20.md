# R2/R3 Purocielo — German Docs, due incrementi

## 1. Percorso CLI

`./memoria.ps1 sources german-docs-research` ricerca nel fondo 500 tramite inventario esplicito o termine di raccolta. Nel secondo caso visita fino a tre inventari corrispondenti. Filtra i titoli dei fascicoli con tutti i termini forniti. In caso di ambiguità si arresta senza scaricare pagine. Il limite è da una a tre pagine. `--execute` autorizza la richiesta pubblica e `--output` indica una nuova directory esterna al repository.

Il manifest conserva URL visitati, candidati, riferimenti, hash e stato `unreviewed`. Le pagine sono registrate localmente con `claim_eligible=false`. Il trasporto verifica TLS, limita i redirect al dominio previsto e accetta solo risposte JPEG entro il limite di dimensione. Non vengono effettuati OCR o promozioni.

## 2. Verifica e ricerca live

Sono passati 15 test mirati, inclusi selezione fra inventari, acquisizione simulata, ambiguità e limite di inventari. Ruff ha restituito esito positivo sui file modificati. La prova live per raccolta ha restituito correttamente `file_ambiguous` per tre fascicoli, senza acquisizioni. Una prova di controllo su Delo 21 ha acquisito una pagina con hash verificato.

Una ricerca successiva nell’inventario 12475 ha individuato nella descrizione del [Delo 191](https://wwii.germandocsinrussia.org/ru/nodes/15252-delo-191-dokumenty-operativnogo-otdela-komandovaniya-14-y-armii-kodirovannaya-karta-rayona-imola-po-sostoyaniyu-na-16-12-1944-g-m-1-100-000-c-prilozheniem-zakodirovannyh-koordinat) una carta dell’area di Imola datata 16 dicembre 1944. La CLI ha acquisito una pagina, ID 1006648, SHA-256 `b64e125a2ef87e55df813df0717f120ff45e52a78fe57016bcd4a8342d9a0e24`. L’hash del file coincide con il manifest. La descrizione riguarda la 14ª armata. Non identifica gli esecutori di via Lasie né documenta direttamente gli eventi di ottobre.

Run esterno `P:\Comune\Me.Mo.Ri.a\risultati\r2-r3-german-docs-imola-20261220`. La lettura della scansione e la verifica della sua pertinenza restano aperte. La ricerca precedente su 12483 non ha trovato titoli con entrambi i termini Italia e 1944. L’assenza di corrispondenze lessicali non esclude altri fascicoli pertinenti.

## Limiti e seguito

La ricerca richiede termini nella lingua del catalogo. Non traduce automaticamente la domanda e non esamina il testo delle scansioni per selezionare i fascicoli. Il manifest conserva al massimo 200 descrizioni per inventario, mentre il filtro esamina tutti i collegamenti rilevati nella pagina. Il fascicolo 30 del medesimo inventario cita i partigiani italiani e agosto 1944 nella descrizione. È una pista di contesto da verificare. Cercare descrizioni relative a Imola e al periodo di ottobre prima di attribuire eventi o responsabilità.
