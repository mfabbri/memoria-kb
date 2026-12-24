# R2/R3 Purocielo — campagna bibliografica del 22 dicembre

## Mandato e budget

Mandato utente di 40 richieste pubbliche. Il ledger principale
`r23-20261222-b40` registra 36 operazioni prenotate; il sotto-run CIDRA
collegato ne registra 1. Totale prudenziale 37/40, residuo 3. I limiti
SBN includono inizializzazione, ricerca, presentazione e chiusura; il primo
run Google Books ha ricevuto 429 e la fonte è stata arrestata. Il costo
prenotato comprende anche la seconda query Google non inviata. Non resta
una sessione SBN eseguibile entro il residuo.

Piani, output e ledger sono nel data root, in
`risultati/r23-20261222-b40`; `campaign-checkpoint.json` collega i due
ledger. Le prenotazioni sono limiti conservativi, non un conteggio esatto
dei pacchetti di rete.

## Riscontri

- SBN: Nazario Galassi, *Imola dal fascismo alla liberazione: 1930-1945*,
  University Press Bologna, 1995, IT\\ICCU\\CFI\\0297570. La localizzazione
  BO0199 compare tra le biblioteche; CIDRA associa il codice UBOBC al
  proprio catalogo nella [pagina biblioteca](https://www.cidra.it/biblioteca/).
- SBN: Guglielmo Cenni, *Imola sotto il terrore della guerra: 25 luglio
  1943-14 aprile 1945*, 1948, IT\\ICCU\\UBO\\0252388; ristampa anastatica
  2002, IT\\ICCU\\UBO\\1914662. Entrambi i record letti riportano
  BO0199. I due record descrivono edizioni distinte; le pagine non sono
  state consultate.
- BnF conferma i metadati del dizionario di Albertazzi, Arbizzani e
  Onofri; SBN restituisce record aggregati. Il volume II citato per via
  Lasie resta da leggere. Il catalogo di *La Resistenza a Bologna* indica
  cinque volumi; la seconda scheda letta è un estratto del volume V.
- Le ricerche Internet Archive per Cenni, il dizionario, *I contadini di
  Purocielo*, *La Resistenza a Bologna* e *S. Maria di Purocelo* non hanno
  restituito risultati nelle query esatte. La ricerca SBN e BnF del titolo
  del contributo Galassi non ha restituito record. Non ne segue che i
  testi siano assenti dalle raccolte.

## Confronto e seguito

La convergenza di localizzazione rende CIDRA il primo punto di
consultazione per Galassi p. 355 e Cenni pp. 75–76. La pagina della
biblioteca indica circa 12.000 volumi, 10.005 inseriti nell'OPAC Sebina;
non attesta disponibilità attuale o diritto di riproduzione. Verificare
frontespizio e pagine prima di confrontare le attribuzioni su via Lasie.
Il repertorio biografico e l'Atlante possono dipendere dalla stessa fonte.
Restano aperte le segnature individuali, le identità e la provenienza del
DOCX. Le schede catalografiche sono indizi bibliografici, non prove della
dinamica dell'episodio.

Nessuna registrazione di SourceDocument, creazione di claim, review o
modifica canonica. Tutti i risultati restano da revisionare.

## Rendiconto del consolidamento offline

### Conoscenza recuperata prima della ricerca

Il checkpoint `memory.json` conserva i profili canonici, i suggerimenti di
ricerca, i record disponibili, i claim e le relazioni candidate. Il digest
del checkpoint principale è
`8ef3c62557fe64ad56547dbe2a15effadf54ba90ee9fc0e0946355af8c2aff68`.
Il sotto-run CIDRA conserva un secondo checkpoint in `cidra-memory.json`.

| Profilo | Record nel checkpoint | Claim candidati | Relazioni candidate |
|---|---:|---:|---:|
| `person:purocielo:andreoli-dino` | 628 | 120 | 6 |
| `person:purocielo:balboni-william` | 495 | 78 | 6 |
| `person:purocielo:bassi-giancarlo` | 37 | 0 | 0 |
| `person:purocielo:boschi-dino` | 0 | 0 | 0 |

I conteggi dei record comprendono le diverse categorie restituite dalla
CLI. I claim di Andreoli e Balboni provengono da `partigiani_italia` e
restano `unreviewed`. Riguardano nomi, formazione, riconoscimento e dati
archivistici, con dati di nascita anche per Balboni. I profili conservano
indicazioni di morte e formazione che richiedono confronto con le fonti.
Il profilo Boschi contiene suggerimenti di ricerca anche in assenza di
record restituiti.

### Selezione delle piste

I piani `*-extend.json` collegano le query alle piste del checkpoint.
La pista `via_lasie`, associata a Bassi e Boschi, ha guidato la ricerca
di Cenni, Galassi, del dizionario biografico e delle testimonianze, oltre
alla consultazione della biblioteca CIDRA. La pista `andreoli` ha
guidato la ricerca del contributo di Galassi in *Epopea partigiana*.
Balboni è stato recuperato nel checkpoint, ma non ha una query dedicata
in questa campagna. Le query bibliografiche non risolvono le identità.

### Persistenza e recupero

Sono stati salvati rapporti bibliografici SBN e BnF, esiti Internet Archive,
il rapporto Google Books incompleto e il testo HTML della consultazione
CIDRA con hash e ledger. I risultati SBN comprendono sette record letti
in totale e quelli BnF otto record. Alcuni descrivono opere già note o
insiemi di volumi. I cinque tentativi Internet Archive non restituiscono
risultati per le query usate.

Nessun nuovo `SourceDocument`, associazione documentale o claim è stato
inserito nel catalogo durante questa campagna. I rapporti locali restano
consultabili nella cartella della campagna. Il collegamento alla biblioteca
CIDRA nel registry abilita la consultazione della pagina pubblica.

Il 22 dicembre la verifica offline con `consolidate research-retrieve`
ha restituito zero record per entrambi gli ID di campagna
`r23-20261222-b40` e `r23-20261222-b40-cidra`. Per i quattro profili
la CLI ha restituito rispettivamente 628, 495, 37 e 0 ID, coincidenti con
gli ID del checkpoint iniziale. I nuovi metadati bibliografici non sono
quindi recuperabili dal catalogo tramite quei due ID.

### Budget osservato

| Fonte | Prenotato | Evidenza nei rapporti |
|---|---:|---|
| SBN | 24 | 5 ricerche, 7 record letti |
| BnF | 5 | 5 richieste dichiarate |
| Internet Archive | 5 | 5 tentativi di trasporto |
| Google Books | 2 | 1 tentativo di trasporto, HTTP 429 |
| CIDRA | 1 | 1 richiesta dichiarata |
| Totale | 37 | 17 richieste o ricerche dichiarate, 7 record SBN letti |

Il protocollo SBN non misura separatamente inizializzazione, presentazioni
e chiusura. I sette record letti non equivalgono a sette richieste
misurate. Il limite SBN prenotato include fino a dieci operazioni di
inizializzazione e chiusura e due presentazioni non necessarie. Google
aveva una seconda query prenotata, rimasta ineseguita dopo il 429.
Il consumo effettivo complessivo non è misurabile con precisione dai
rapporti disponibili. Il residuo prudenziale è di 3 su 40 richieste.
Il ledger principale registra 36 prenotazioni e quello CIDRA una.

Il consolidamento comprende il confronto dei record e il recupero CLI.
Restano da verificare le pagine originali, le segnature individuali e
la provenienza del DOCX. Nessuna decisione di review è stata simulata.
