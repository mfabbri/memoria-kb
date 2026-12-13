# MVP Roadmap

<!-- memoria-roadmap-source-first-20261212: begin -->
## Aggiornamento — 2026-12-12

MVP concluso: questo documento conserva criteri e milestone storici, non e'
il backlog attivo. Per uso produttivo seguire `03-research-delivery-roadmap.md`
e `../current-focus.md`. Nessuna nuova golden run, OCR o pCloud richiesti.
<!-- memoria-roadmap-source-first-20261212: end -->

Data di impianto: 2026-07-18; priorita' post-MVP aggiornata al 2026-11-28

## Milestone post-MVP T91 — completata il 2026-11-28

Da una cattura online registrata con T90, `memoria review claims-prepare`
produce claim e queue con verifica del catalogo (T91a), diagnostica delle
citazioni (T91b) e confronto opzionale con trascrizione revisionata (T91c).
Il gate usa fixture offline e database temporaneo; nessuna decisione umana
o scrittura canonica. Dettagli in `02-technical-roadmap.md`.

## Milestone post-MVP T90 — completata il 2026-11-28

Il prossimo sviluppo funzionale e' T90a: dal launcher, selezionare una cattura
testuale di un report online gia' salvato e registrarla nel catalogo con ID,
file, digest e provenance originali verificati. Gate su fixture offline e DB
temporaneo. T90a, T90b e T90c sono completati, inclusa registrazione atomica
del dettaglio e delle immagini correlate. Analisi di nuove schede e ricerche
live non sono state richieste. La prossima milestone funzionale richiede
selezione da un gap verificato. Dettagli in `02-technical-roadmap.md`;
l'MVP T29-T33 resta completato.

## Stato formale — 2026-11-01 (storico, superato dalle priorita' del 2026-11-21)

**MVP finanziatori completato** secondo T29-T33, con run canonica, tre casi,
cinque documenti, riconciliazione multi-fonte, review, patch preview e ciclo
feedback documentati. La prova reale dipende dagli artifact nel data root
esterno, non ricostruibili dal solo repository. Le sezioni sotto costituiscono
**criteri storici di accettazione**, non backlog da riaprire. T45-T52 hanno introdotto queste capacità post-MVP; il lavoro di prodotto
allora previsto era T53-T58: usare fonti già disponibili per dossier multi-fonte reali,
collegare persone/luoghi/eventi e conservare feedback e provenance. T27/T28
pCloud e T41 OCR restano sospesi. Vedi `docs/current-focus.md`.

## Decisione source-first post-T84 — snapshot storico al 2026-11-24

Stato storico di partenza: T84 `completed` al 2026-11-21;
T53-T84 non vanno scelti di nuovo come backlog ordinario. Il valore atteso
e' acquisire **documenti identificabili, claim con provenance, revisioni e
feedback persistente** su persone, luoghi ed eventi. Lavoro OCR T41 e pCloud
T27/T28 sospesi senza data. Nessuna nuova golden run. Qualita' tecnica solo
se sblocca un caso reale, non come filone autonomo.

**Consegne riscontrate:** T85 stato documentale riallineato (chiusura integrale
originaria non attestata); T86 dossier da 3 documenti esistenti con review
pregresse; T87 vista con 4 link candidati; T88 un ciclo live chiuso con
`no_results` e utilita' DUBBIA; T89 report comparativo su 4 casi completato.
**Da dimostrare:** indipendenza archivistica a monte, risoluzione delle lacune
storiche, nuova evidenza dal feedback e ripetibilita' live su piu' casi.
Il solo caso con feedback live nella coorte e' Bendini. Il follow-up Bendini
del 22 novembre ha anch'esso zero documenti/claim nuovi e resta distinto dal
ciclo T88 del 21 novembre. I task chiusi non promuovono candidati a fatti.

Scheda offline Bianconcini/Bonvicini **fuori procedura e non validata** nel
run `bendini-formation-gap-offline-20261122`; precedente `completed/passed`
rettificato. Rianalisi tramite `memoria` nel run esterno
`bendini-formation-cli-recheck-20261122`: 3 testi estratti e quote-check
1/1, 1/1 e 9/9 exact sui set esistenti. **Analisi complessiva bloccata**:
lettura del manoscritto non validata nella rianalisi del 22 novembre.
Il 24 novembre, su autorizzazione esplicita, aggiunto `transcription-wizard`
al launcher: trascrizione manuale con provenance e review umana, verificata
solo su fixture sintetiche (12 test mirati e 14 di compatibilita'). Blocker
tecnico rimosso. Successiva sessione umana autorizzata: salvati trascrizione
del solo campo Formazione del recto e receipt nel run
`bendini-transcription-review-20261124-recto`; una `accept_transcription`,
`review_complete=true`, senza nota. Verso escluso, vecchia scheda ancora non
validata; nessuna accettazione di claim o scrittura canonica. Prossimo
candidato: confronto con il testo del portale per una decisione storica
distinta, non avviato. Nessuna riattivazione T41 o promozione automatica.
Gate originari, prove e limiti in `02-technical-roadmap.md`; input e stop in
`../current-focus.md`. Nessuna nuova ricerca autorizzata; OCR/pCloud e golden
run restano fuori dal prossimo passo. Le sezioni sotto conservano i criteri
e il contesto storico, non sono nuovi task da avviare automaticamente.


## Definizione MVP

L'MVP di Me.Mo.Ri.A e' una dimostrazione controllata del percorso:

```text
documenti grezzi e fonti eterogenee
  -> evidenze estratte e tracciabili
  -> riconciliazione multi-fonte
  -> proposta di scheda/profilo
  -> revisione storica
  -> patch preview
  -> nuova ricerca guidata dal feedback
```

La finalita' e' mostrare a storici e finanziatori il valore operativo del
metodo. L'MVP non produce automaticamente schede pubblicabili.

## Tesi da dimostrare

La demo deve rendere evidente che Me.Mo.Ri.A:

- cerca e registra fonti offline e online disomogenee;
- riconduce documenti differenti alla stessa persona, evento o luogo;
- mantiene separati i contributi di ogni fonte;
- espone contraddizioni, lacune e livelli di confidenza;
- consente allo storico di confermare, rigettare o lasciare incerto un claim;
- trasforma solo decisioni approvate in fatti verificati preview;
- propone una patch revisionabile al profilo senza merge automatico;
- usa la review per generare una nuova ricerca e registrarne l'esito.

## Definition of Done dell'MVP finanziatori

L'MVP e' pronto per una presentazione esterna quando esiste una sola golden run
che soddisfa tutti i criteri seguenti.

### Casi storici

- 3 profili intenzionalmente selezionati: 1 caso principale e 2 casi
  complementari;
- 5 documenti sorgente complessivi, senza scansione massiva;
- almeno due fonti o famiglie documentali differenti;
- almeno un campo complementare, divergente o incerto utile alla review.

### Riconciliazione multi-fonte

- i documenti sono collegati allo stesso soggetto con provenance visibile;
- la vista consolidata mostra quale fonte sostiene ogni claim;
- eventuali valori discordanti restano entrambi visibili;
- nessun risultato generico o pagina lista e' promosso a evidenza;
- almeno un fatto e' supportato da piu' fonti oppure la scheda unifica contributi
  complementari provenienti da fonti differenti.

### Decisione e patch

- almeno una decisione storica sostanziale e' registrata;
- ogni profilo selezionato ha almeno una decisione sostanziale oppure un esito
  esplicito di incertezza o richiesta fonti;
- almeno un fatto verificato resta marcato preview/non pubblicabile;
- almeno una patch del profilo e' collegata a source document, claim, decisione,
  reviewer e run;
- nessuna patch e' applicata automaticamente al profilo canonico.

### Feedback loop chiuso

- una lacuna, incertezza o contraddizione e' selezionata dallo storico;
- viene registrata una richiesta di nuova ricerca;
- il planner produce una query e una strategia fonte-specifica;
- la ricerca e' eseguita in modo controllato;
- l'esito e' un nuovo documento/evidenza oppure un `no_results` tracciato;
- il profilo conserva l'esito come memoria della ricerca successiva.

### Presentazione

- tutti i report puntano allo stesso `run_id` canonico;
- il walkthrough e' ripetibile senza scansioni massive o rete non controllata;
- ogni schermata distingue automatico, revisionato e pubblicabile;
- il dossier dichiara cosa funziona oggi e cosa richiede finanziamento.

## Perimetro dati

I dati reali restano fuori dai repository Git. Il backend locale compatibile e':

```text
P:\Comune\Me.Mo.Ri.a
```

La golden run referenzia i materiali nel workspace operativo. Nei repository
restano codice, regole, documentazione e fixture sintetiche.

## Incrementi MVP

### Incremento 0 - Baseline post-migrazione

Stato: **completato**.

Risultati:

- architettura multi-repo;
- package e test;
- data root risolvibile;
- CLI diagnostica e viste read-only;
- separazione fra engine, sources, knowledge, rules e workspace.

### Incremento 1 - Capacita' preview di review e consolidamento

Stato: **sostanzialmente disponibile, ma distribuito fra run differenti**.

Sono gia' presenti nel sistema documenti, claim, decisioni, verified facts
preview, patch preview e piani di feedback. Non costituiscono ancora una demo
esterna coerente perche' non sono congelati in una sola golden run.

### Incremento 2 - Contratto golden path

Collegamento tecnico: **T29**.

Scopo:

- scegliere il caso principale;
- definire fonti e documenti minimi;
- definire il contratto della run canonica;
- stabilire criteri misurabili per merge multi-fonte e feedback loop;
- fissare il walkthrough atteso prima di eseguire nuove pipeline.

### Incremento 3 - Golden run multi-fonte

Collegamento tecnico: **T30**.

Scopo:

- produrre o rigenerare una sola run;
- allineare profili, documenti, store, review, decisioni, patch e report;
- dimostrare la convergenza di fonti differenti nella stessa scheda di lavoro;
- ridurre il rumore della review al solo caso demo.

### Incremento 4 - Feedback loop dimostrato

Collegamento tecnico: **T31**.

Scopo:

- selezionare una domanda aperta reale;
- registrare il feedback dello storico;
- rilanciare una ricerca controllata;
- importare o registrare l'esito;
- mostrare l'effetto sulla memoria di ricerca e sulla scheda preview.

### Incremento 5 - Hardening della demo

Collegamento tecnico: **T32**.

Scopo:

- correggere incoerenze CLI e test cross-platform che incidono sulla demo;
- allineare playbook, guide e run selection;
- eliminare ambiguita' fra artefatti pubblicabili e preview;
- verificare ripetibilita' e assenza di dati reali nei repository distribuibili.

### Incremento 6 - Pacchetto finanziatori

Collegamento tecnico: **T33**.

Scopo:

- preparare walkthrough di 7-10 minuti;
- produrre un dossier breve e coerente con la golden run;
- mostrare problema, valore, prova tecnica, ruolo dello storico e uso dei fondi;
- distinguere MVP attuale, sviluppo finanziato e visione di piattaforma.

## Regola di priorita' (storica, valida prima della chiusura T33)

Fino alla chiusura di T33:

1. lavorare sull'incremento corrente T29-T33;
2. eseguire fix o micro-refactor solo se bloccano direttamente la demo;
3. non scegliere pCloud, nuove fonti o ampliamenti massivi come prossimo passo;
4. non aumentare il numero di profili prima di rendere convincente il caso
   principale; l'espansione T33 a tre casi e' il solo ampliamento controllato
   autorizzato e deve confluire in una nuova golden run unica.

## Fuori scope MVP iniziale

- produzione massiva di schede;
- pubblicazione automatica;
- merge automatico dei profili canonici;
- risoluzione automatica dei conflitti;
- estensione indiscriminata a nuove fonti;
- migrazione cloud massiva;
- dashboard general-purpose prima della stabilizzazione della golden run.

## Direzione post-MVP OCR dopo la golden run

Aggiornamento 2026-09-20: questa sezione non modifica il contratto della golden
run finanziatori gia' completata. Definisce il percorso del prodotto completo
per trasformare nuove scansioni in materiale revisionabile.

La pipeline OCR non deve produrre direttamente fatti o schede. La sequenza
selezionata e':

```text
scansione
  -> evidenza OCR strutturata
  -> struttura di pagina derivata
  -> Markdown revisionabile
  -> extraction/candidate claim
  -> review storica
```

Il recognizer primario del prossimo pilot e' PP-OCRv5, mantenendo Tesseract come
seconda lettura. Layout e Markdown vengono ricostruiti con regole deterministiche
prima di introdurre un VLM. Ogni elemento derivato mantiene provenance verso le
regioni dell'immagine.

La sequenza tecnica T35-T40 e il contratto dettagliato sono definiti in
`02-technical-roadmap.md` e `../ocr-structured-evidence-strategy.md`.
