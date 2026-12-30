# Galassi p.350 — verifica sulle immagini e riscontro su Bergonzoni, 30 dicembre 2026

## Mandato e limiti

Verifica offline sulle immagini delle pagine Galassi e budget di 10 richieste
esterne. Nessun claim, identità risolta, SourceDocument nuovo o scrittura
canonica. Tutto il materiale resta `unreviewed`.

Integra i [riscontri sulle pagine](galassi-riscontri-pagine-2026-12-30.md), che
non vengono riscritti.

## Percorso seguito

La prima ricerca non ha usato `research run` e non valida il flusso RCP; la prova
condotta poi nel ciclo è descritta più sotto. Immagini,
testi OCR (Galassi e Campanelli), elenco compilato e pagine consultate sono
stati letti dai file del data root, con script per convertire ed estrarre:
accesso fuori dalla CLI, che il contratto non ammette. Gli originali non sono
stati modificati. La rete è passata da `sources online consult` (percorso non
RCP), con ledger di campagna.

## Letture sulle immagini

Controllate le pp.335, 336, 345, 346, 348–350, 353, 354, 361 e 365. Gli hash
sono i primi 16 caratteri dello SHA-256 dell'immagine.

| p. | Hash | Lettura |
|---|---|---|
| 335 | `cd2cb78f7597d8c1` | Confermato: Deliano Poli ferito al ventre |
| 336 | `a9f5dc0b3a5e79f3` | Si legge «Sergio Panof», non «Panot»; con Carlo Sadavich fu trovato morto giorni dopo sul sentiero di Poggio Corneto |
| 345 | `1e09f75e268af3a8` | Si apre il capitolo «Il Piano di Sopra»: mattino dell'11 ottobre, narrato in prima persona |
| 350 | `573f84a0ea1658be` | Dino, Saetta e William abbattuti a Ca' di Marcone; nota 41: Dino Andreoli, Guido Bergonzoni, William Balboni (il luogo manca nell'OCR: vedi il riscontro nel corpus) |
| 353 | `d0be8d0f85d4fc47` | Confermata la dispersione dalla cima di Monte Colombo |
| 354 | `a246150118d81596` | «Ancora quell'11 ottobre»: la data chiude l'episodio |
| 361 | `b35605408f3e44a7` | Deliano muore durante il trasporto; la nota 59 riporta «Paolo Poli di Monterenzio» |
| 365 | `ef9a38c68824e836` | Elenco dei fucilati al Poligono il 18 ottobre: Bergonzoni non compare |

La p.350 non riporta la data. L'11 ottobre si ricava dal capitolo che la
contiene. Il nome di p.335 (Deliano Poli) e quello della nota 59 (Paolo Poli)
non sono stati unificati.

## Campanelli

Letto il testo OCR salvato il 21 dicembre (run
`r2-r3-correlazioni-20261221`, PDF pp.2–6), non ricontrollato sulle immagini.
Sotto l'11 ottobre scrive che a Ca' di Marcone «sono morti due di Ettore» e
Tonio fu ferito. Non dà i loro nomi. Galassi (nota 35) usa questo diario come
fonte principale dell'episodio: le due narrazioni non sono indipendenti.

## Bergonzoni: divergenza

| Attestazione | Origine | review_status |
|---|---|---|
| Abbattuto a Ca' di Marcone nell'episodio dell'11 ottobre | Galassi p.350 | unreviewed |
| «Saetta», ferito; arrestato il 14 ottobre a Sant'Eufemia di Brisighella; fucilato il 20 ottobre al Poligono di tiro di Bologna | [Ci Portano Via](https://www.ciportanovia.it/le-fucilazioni/al-poligono-di-tiro/bergonzoni-guido), consultata il 30 dicembre | unreviewed |

La scheda indica nato il 3 novembre 1924 ad Argelato e cita il Dizionario
biografico degli Antifascisti di Bologna e i registri matricola del carcere di
San Giovanni in Monte (matricola 12093, ingresso 18 ottobre). La lista
compilata `caduti_purocielo.csv` riporta la stessa versione; è un derivato e
non conta come seconda fonte. Il registro non è stato visto in originale.

Da decidere in review: se Galassi p.350 confonda la persona o il nome di
battaglia. I due «di Ettore» di Campanelli sono compatibili con la morte a Ca'
di Marcone di due soli fra i tre, ma non dicono quali.

Andreoli e Balboni: nessuna nuova attestazione in rete.

## Richieste esterne

Campagna `galassi-marcone-20261230-b10`, artefatti nel data root sotto
`risultati/runs/`. Addebitate 7 su 10, residue 3; partite 5.

| Richiesta | Esito |
|---|---|
| Storia e Memoria, `persone/bergonzoni-guido` | HTTP 404 |
| Storia e Memoria, `persone/andreoli-dino` | processo fermato dopo oltre 10 minuti; esito indeterminato |
| Stesso piano, altre 2 URL | non partite, addebitate dal ledger |
| Ci Portano Via: indice, Poligono di tiro, scheda Bergonzoni | 3 riuscite |

Per le richieste a Storia e Memoria erano stati aggiunti al registry tre URL
esatti; non avendo prodotto contenuto, l'aggiunta è stata rimossa.

## Prova del caso con sola `research run`

Campagna `campaign:mandate:a82db1d89b388207c47bb776`, budget 5, 3 richieste
inviate e addebitate, chiusa con `suspend` (`host_uncertainty`). Scambi in
`risultati/runs/rcp-bergonzoni-20261230/`. Nessun claim, review o scrittura
canonica.

Esiti letti dal ciclo, tutti non rivisti:

- Galassi p.350 e nota: dal corpus locale, «Dino, Saetta e William» e i nomi
  Dino Andreoli, Guido Bergonzoni di Argelato e William Balboni.
- Ci Portano Via, scheda Bergonzoni: ferito; arrestato il 14 ottobre a
  Sant'Eufemia; incarcerato il 18 (matricola 12093); fucilato il 20.
- Stesso sito, prima pagina (1 di 8) dell'elenco dei fucilati al Poligono:
  c'è Bergonzoni; Andreoli e Balboni, che in ordine alfabetico vi
  rientrerebbero, non ci sono. L'ordine alfabetico è osservato, non
  dichiarato; l'assenza non prova la morte altrove.
- Il PDF di Galassi ammesso dal registry è un estratto di 2 pagine
  (testimonianza, pp. 206-208 di «Epopea partigiana»), non il volume.

Punti di attrito del ciclo, osservati:

- la CLI scrive in cp1252 su Windows: il primo scambio con una lettera
  accentata è fallito finché non si è forzato UTF-8 (G14);
- un output scritto su pCloud è risultato di 11,9 MB, con 186 KB di JSON
  valido e il resto binario; riscritto su disco locale;
- la ricerca ha restituito 3 volte la stessa pagina; 3 risultati pesano
  181.562 caratteri, di cui il testo è circa l'11% (G12);
- il testo consultato include menu e informativa cookie; le pagine successive
  dell'elenco sono fuori policy;
- la versione di Ci Portano Via non ha un percorso verso documento, claim e
  review: resta nel checkpoint e nella cattura.

## Riscontro di luogo e data nel corpus

Campagna `campaign:mandate:8100cde17eb1d434df78b6fa`, offline, budget 0,
nessuna richiesta esterna, chiusa con `suspend` (`host_uncertainty`). Solo
`research run` con vista compatta. Scambi in
`risultati/runs/rcp-luogo-data-20261230/`. Nessun claim, review o scrittura
canonica.

Trascrizioni `tesseract` non riviste, qualità `low_confidence`; per queste
pagine non sono state ricontrollate le immagini durante la campagna.

| Pagina | `document_id` e file | Testo letto | Che cosa sostiene |
|---|---|---|---|
| p.345 | `memorie-locali:1e09f75e268af3a8`, `d74f68a297e2-p0023.tif` | «6. Il Piano di Sopra», «quel mattino dell'11 ottobre» | data dell'episodio |
| p.349 | `memorie-locali:f24b7d6a7b20c5ea`, `f06e2d4276e2-p0002.tif` | Tito, raggiunto «a Ca di Marcone», manda a ordinare la ritirata dal Piano di Sopra | il gruppo si trova a Ca' di Marcone |
| p.350 | `memorie-locali:573f84a0ea1658be`, `f06e2d4276e2-p0003.tif` | inizio pagina illeggibile; «Intrappolati nella vigna sopra la casa»; «Dino, Saetta e William»; nota con i tre nomi | chi cadde |

**Precisazione sulla p.350.** Marco ha controllato l'immagine il 30 dicembre:
nella quarta riga si legge «a Ca' di Marcone, fra il grandinare delle
pallottole…». La p.350 attesta quindi il luogo, come nella lettura sopra. La
trascrizione OCR non contiene «Marcone»: in quel punto restituisce frammenti
illeggibili. Chi lavora sul solo corpus ricava il luogo soltanto dalla
continuità con la p.349. Il controllo riguarda la lettura del testo, non è una
review del fatto né di un claim.

Il numero 349 è stampato nella pagina; che la successiva sia la 350 segue
dall'ordine dei file.

Limiti: ricerca non cieca (termini e pagine scelti conoscendo già questo
rapporto), quindi non dimostra che un host senza quel contesto ci arrivi. Il
ciclo non offre «pagina precedente/successiva»: la p.349 è stata letta perché
la ricerca l'aveva restituita. Fra i risultati esclusi per spazio una pagina
compariva due volte.

## Prossimi passi

1. Review storica della divergenza su Bergonzoni.
2. Vedere il registro matricola di San Giovanni in Monte e la voce del
   Dizionario biografico.
3. Cercare per Andreoli e Balboni fonti che non derivino da Galassi o
   Campanelli.
