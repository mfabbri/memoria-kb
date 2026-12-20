# R2/R3 Purocielo — verifica delle schede acquisite

## Esito offline

La discovery CLI `review discover` e l’inventario delle run hanno individuato due testi derivati da pagine di dettaglio di Storia e Memoria, acquisiti il 27 giugno. Sono documenti distinti dal DOCX rielaborato, entrambi `unreviewed`. Il testo estratto e i metadati sono stati confrontati senza nuove richieste di rete.

| Scheda | Provenienza e osservazione | Limite |
|---|---|---|
| [Dino Andreoli](https://www.storiaememoriadibologna.it/archivio/persone/andreoli-dino) | `storia_memoria_bo:e12f29badf406b9d`, testo SHA-256 `23d76f14f4331301fd15fa71cc21d1f583819a88d8854800f056b8eb9feb09b8`. Indica 13 ottobre 1944, Santa Maria di Purocielo, Brisighella. Nascita 17 maggio 1920 a San Lazzaro di Savena, genitori Domenico e Adalgisa Torreggiani. Bibliografia dichiarata Albertazzi, Arbizzani, Onofri. | I dati biografici sono compatibili con la scheda Partigiani d’Italia già esaminata. La data e il luogo differiscono dalla lettura del modulo. La pagina non identifica la segnatura del modulo. |
| [William Balboni](https://www.storiaememoriadibologna.it/archivio/persone/balboni-william) | `storia_memoria_bo:4593e75a842ec67a`, testo SHA-256 `20015c6352c2aaee34988712c35f167965d834a32af46d5d9398774d2c45794d`. Intestazione con luogo di nascita incerto e data 11 ottobre 1944, stato caduto, causa sconosciuta. Indica padre Augusto, 36ª Bianconcini, fonte archivio ANPI Bologna. | La scheda non fornisce luogo di caduta né data e luogo di nascita. Non dimostra che il William dei passaggi attribuiti a Galassi e Montevecchi sia Balboni. Il riferimento ANPI non è una segnatura. |

Run derivate `mvp-process-acquired-andreoli-dino-storia_memoria_bo-20260627-1434-local` e `mvp-process-acquired-balboni-william-storia_memoria_bo-20260627-1434-local`, sotto `P:\Comune\Me.Mo.Ri.a\risultati\runs`. I metadati riportano rispettivamente hash del file acquisito `7435556ecebf195389f01482715e713e5c19bc9ea42a8c6837edb0b74b6bb249` e `0bdde697672bd5ddc5e659c73076b41dfdd05293225049712622add35b3d5e53`.

## Atlante

Le run `mvp-process-acquired-andreoli-dino-atlante_stragi-20260627-1434-local` e `mvp-process-acquired-balboni-william-atlante_stragi-20260627-1434-local` riportano zero file in ingresso e nessun testo derivato. Le run online corrispondenti indicano il seed vuoto. Il nome della run non prova l’acquisizione di una scheda Atlante. La scheda Via Lasie, Imola, 18 ottobre 1944 resta una citazione indiretta del DOCX.

## Prossima verifica

La scheda Atlante originale di Via Lasie può chiarire la sequenza della cattura e l’ubicazione rispetto alla città. Il registro abilita la fonte, ma non autorizza da solo un nuovo tentativo di rete. Occorre consenso specifico a fonte, query, operazioni, limiti e arresto. Per Andreoli e Balboni restano rilevanti le fonti archivistiche citate dalle schede.

Nessun claim, decisione di review, acquisizione live o modifica canonica è stato prodotto.
