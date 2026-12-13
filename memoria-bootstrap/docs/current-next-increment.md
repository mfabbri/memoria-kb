# Obiettivo corrente — R2: primo documento utile

**Modalità: ricerca, non sviluppo.** MVP chiuso; OCR e pCloud sospesi.
G8 torna nel backlog: nessun executor universale è prerequisito per R2/R3.

Domanda iniziale: quali documenti testuali aiutano a ricostruire gli eventi
a Purocielo e Ca' di Malanca nell'ottobre 1944 e i collegamenti con le
formazioni partigiane? Selezionare una sola fonte/route già supportata,
evitando documenti già in catalogo.
Usare le acquisizioni e i report esistenti per scegliere una lacuna concreta;
non ripetere l'inventario delle directory o le review Istoreco R1.
Preferire un documento testuale già disponibile o un percorso fonte-specifico
esistente. Se si necessita di ricerca live, prima presentare fonte, query o
attempt finiti, operazione, limiti effettivamente supportati, condizioni di
accesso e stop; ottenere consenso specifico. Il vecchio piano R2b multi-fonte
non è autorizzato e non va eseguito. Nessun ripiego fuori dai gate esistenti.

**Risultato:** un SourceDocument pertinente, nuovo rispetto al catalogo,
con ID, origine, data di accesso, integrità, locator e retrieval verificabile;
oppure un esito negativo tracciato e una fonte alternativa motivata. Non
forzare claim e non registrare un risultato generico come documento.
Se il corpus già disponibile consente un dossier R3, procedere senza attendere
la quota di dieci documenti, mantenendo i gate di review e feedback.

**Limiti:** nessuna rete, acquisizione nuova, apply o decisione storica è
implicitamente autorizzata. R1 due accept_candidate già registrate; feedback
o rinvio motivato ancora aperto. Nessun cambiamento a Engine per questo
obiettivo salvo un blocker reale riprodotto e autorizzazione tecnica.

Percorso operativo: `playbooks/online-source-research-review.md` (solo sezione
pertinente). CLI prodotto `./memoria.ps1`; Codex solo per sviluppo/analisi che
richiede AI. Storage operativo locale esterno `P:\Comune\Me.Mo.Ri.a`;
provider locale esplicito se necessario. La roadmap di prodotto è
`roadmap/03-research-delivery-roadmap.md`.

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

**Prossimo passo:** verificare con un referente/catalogo locale la consultazione
di Galassi attraverso le localizzazioni SBN già osservate. Per Montevecchi,
definire prima una variante bibliografica finita e ottenere consenso specifico
per una nuova query/fonte. Poi decidere se registrare il DOCX locale dopo averne
chiarito la provenienza. Non ripetere Google Books 429, query Internet Archive
concluse o il tentativo SBN; non inferire assenza dai risultati zero.
