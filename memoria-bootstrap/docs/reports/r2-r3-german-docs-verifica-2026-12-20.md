# R2/R3 Purocielo — tre incrementi German Docs

## 1. Ricerca e pagine CLI

`sources german-docs-research` supporta `--catalog-only` per ottenere tutte le corrispondenze dei titoli senza scaricare scansioni e `--start-page` per selezionare la pagina iniziale. Il limite di acquisizione resta di tre pagine. Il filtro considera tutti i collegamenti rilevati, anche oltre i primi 200 descritti nel manifest. La ricerca resta lessicale.

## 2. Ricerca pubblica

Nell’inventario 12475 la query `Имола` ha restituito un solo fascicolo, 191. La query `итальянских партизан` ha restituito il fascicolo 30, datato nel catalogo 16–31 agosto 1944. Nell’inventario 12497 la query `Итал` ha restituito un titolo del 1936, estraneo al periodo. Questi esiti riguardano i titoli esposti e non il testo integrale.

I manifest sono in `P:\Comune\Me.Mo.Ri.a\risultati` nelle directory `r2-r3-german-docs-imola-catalog-20261220`, `r2-r3-german-docs-partisans-catalog-20261220` e `r2-r3-german-docs-12497-italy-20261220`.

## 3. Lettura visuale

Nel [Delo 191](https://wwii.germandocsinrussia.org/ru/nodes/15252-delo-191-dokumenty-operativnogo-otdela-komandovaniya-14-y-armii-kodirovannaya-karta-rayona-imola-po-sostoyaniyu-na-16-12-1944-g-m-1-100-000-c-prilozheniem-zakodirovannyh-koordinat) sono state acquisite e lette le tre immagini digitali. La copertina russa riporta fondo 500, inventario 12475, fascicolo 191, scatola 625, un foglio e date 26 settembre 1944–10 febbraio 1945. La seconda immagine è una carta tedesca con intestazioni Bologna e Imola. La terza è una copia datata 16 dicembre 1944 con intestazione *Armeeoberkommando 10*. Il catalogo indica invece la 14ª armata. La discrepanza richiede verifica della descrizione e della relazione fra i documenti del fascicolo. Le immagini non attestano la cattura o l’uccisione di Bassi e Boschi.

La pagina 2 del [Delo 30](https://wwii.germandocsinrussia.org/ru/nodes/21261-delo-30-dokumentatsiya-ia-departamenta-generalnogo-komandovaniya-xiv-go-tankovogo-korpusa-prilozheniya-k-zhurnalu-boevyh-deystviy-ot-16-31-08-1944-g-donesenie-ob-obstanovke-podchinennyh-soedineniy-instruktsii-po-borbe-protiv-italyanskih-partizan-i-t-d) mostra una comunicazione con annotazioni manoscritte e riferimenti al XIV corpo. La lettura non ha stabilito un legame con Purocielo. Il titolo di catalogo cita i partigiani italiani in agosto. Evitare attribuzioni a eventi di ottobre.

Le pagine 2 e 3 del fascicolo 191 sono conservate in `r2-r3-german-docs-imola-pages23-20261220`, la pagina 2 del fascicolo 30 in `r2-r3-german-docs-delo30-p2-20261220`. Gli hash SHA-256 sono stati verificati contro i manifest. Tutte le acquisizioni restano `unreviewed` e non eleggibili a claim.

## Verifica e seguito

17 test mirati superati, Ruff e `git diff --check` positivi. Nessun dato canonico modificato. La prossima pista è cercare titoli con riferimenti geografici alternativi e date di ottobre, oppure consultare gli originali italiani già individuati. La lettura delle scansioni tedesche non ha risolto le discrepanze storiche.
