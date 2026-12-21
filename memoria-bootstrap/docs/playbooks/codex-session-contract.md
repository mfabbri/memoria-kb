# Codex Session Contract

<!-- memoria-roadmap-source-first-20261212: begin -->
## Aggiornamento operativo 2026-12-12

Research Mode default secondo AGENTS.md; Development Mode solo con mandato
tecnico esplicito, anche se emerge un gap riprodotto. Le priorita' datate sotto sono storiche;
restano validi i contratti di dominio e i gate CLI. Non sostituire evidenza reale
con fixture, non autorizzare ricerche/review/apply implicitamente. Per mandato,
prosecuzione, consenso e arresto della ricerca rinviare ad
AGENTS.md e al contratto vigente nel playbook online. OCR/pCloud sospesi.
<!-- memoria-roadmap-source-first-20261212: end -->

> Stato aggiornato 2026-11-28: MVP T29-T33 e sequenza T45-T84 sono storici.
> Corrente: `docs/current-focus.md`; T90a-T90c e T91a-T91c completati;
> T85-T89 restano consegne e lacune documentali pregresse;
> OCR T41 e pCloud T27/T28 sospesi; routing v3.2. I contratti
> storici sotto si aprono solo quando pertinenti.

## Scopo

Contratto minimo per ogni sessione Codex su Me.Mo.Ri.A.

## Principio guida

```text
fonti -> documenti -> evidenze -> riconciliazione -> schede -> revisione umana -> feedback -> pubblicazione approvata
```

Nessun fatto storico diventa pubblicabile senza fonte tracciabile e revisione
umana.

## Architettura da assumere

Workspace multi-repo:

```text
memoria-bootstrap
memoria-engine
memoria-workspace
memoria-knowledge
memoria-rules
memoria-sources
```

Cuore implementativo installabile:

```text
memoria-engine/code/caduti_fonti_report/
```

Flusso concettuale:

```text
PersonResearchProfile JSON-LD
  -> PersonQuery
  -> SourceDefinition / SearchStrategy
  -> SourceResult
  -> SourceDocument / EvidenceClaim
  -> review decision
  -> verified fact preview / profile patch preview
  -> feedback action / new search run
```

## Direzione CLI

La CLI Python installabile `memoria` e' la superficie canonica futura e gia'
fornisce orientamento read-only.

`scripts/memoria.ps1` resta la superficie compatibile per workflow Windows che
scrivono artefatti preview gia' validati. Non introdurre nuova logica di dominio
nei wrapper e non bloccare T29-T33 per completare la migrazione CLI.

### Flusso operativo review post-MVP

La sequenza ordinaria usa esclusivamente la CLI Python e non richiede apertura
o modifica manuale dei JSON operativi:

```text
memoria review discover
  -> memoria review start --preview [--run-id <id>]
  -> memoria review status / work
  -> memoria review targets [--profile-id <id> ...]
  -> memoria review decide --item <numero|item-id> --action <azione> --preview
  -> memoria review decisions
```

Se non esiste una run o una sessione attiva, `discover` individua le run
candidate e `start --preview` seleziona quella raccomandata oppure una run
esplicita. La sessione attiva e la worklist sono artefatti preview-only; non si
deve presumere che l'operatore parta da una run già esistente.

Per più profili si ripete `--profile-id` nella stessa richiesta. Il filtro è
read-only, l'ordine resta deterministico e ogni target conserva `item_id`,
`profile_id`, documento sorgente e provenance. La decisione si registra usando
l'ID o il numero mostrato dalla worklist; il summary viene ricostruito dalla
queue e dal payload compilato, non corretto a mano.

L'editing diretto dei JSON resta limitato a fixture/test, import o migrazioni
controllati ed eccezioni motivate. Se manca un comando operativo, in ricerca
registrare il limite e
usare le alternative già consentite dal playbook online; un cambiamento CLI
richiede un mandato di sviluppo distinto.

## Priorita' corrente

T90a-T90c hanno registrato dal launcher una cattura online gia' salvata,
le immagini correlate e la famiglia atomica, conservando ID e provenance
nel catalogo con gate offline. T91a-T91c hanno preparato dal launcher claim,
quote-check e review queue con confronto opzionale a receipt gia' revisionata.
Per nuovo sviluppo selezionare una milestone
funzionale da un gap verificato. T85-T89 e le analisi di schede non sono il
prossimo backlog ordinario. T53-T84 sono chiusi nello snapshot
del 2026-11-21; T29-T33 costituisce la golden run **gia' chiusa**. Non riaprire
golden run, OCR T41 o pCloud T27/T28 come prerequisiti. Per scope e gate
usare `docs/current-focus.md` e la roadmap tecnica.

## Workspace e dati

Il workspace operativo reale e':

```text
P:\Comune\Me.Mo.Ri.a
```

I repository Git non contengono documenti, run o profili reali destinati
all'operativita'. Usare il data root o input espliciti. Non scrivere run reali
nei repository.

Sorgenti canoniche:

- profili operativi: indice nel data root;
- registry fonti: `memoria-sources/registry/camalanca_fonti.yaml`;
- knowledge: `memoria-knowledge`;
- rules e prompt: `memoria-rules`;
- evidence/review store: workspace `database`, quando disponibile;
- Obsidian: spazio redazionale, non database canonico.

## Guardrail storici

- Una pagina risultati non produce fatti.
- Solo un documento o record identificabile produce claim candidati.
- Seed e search hints sono indizi.
- EvidenceClaim e' un'affermazione documentata, non verita' definitiva.
- Verified facts richiedono decisione approvata e restano preview finche' non
  esiste approvazione editoriale/canonica.
- Il merge multi-fonte mantiene fonti e valori alternativi.
- `no_results` documenta l'esito di una ricerca, non l'inesistenza del fatto.
- ProfilePatch non viene applicata automaticamente.

## Golden run invariants

- un solo `run_id` o una derivazione esplicita e auditabile;
- almeno due fonti eterogenee sullo stesso caso;
- claim, documenti e decisioni collegati;
- almeno una decisione accettata e una incertezza/richiesta di fonti;
- almeno una patch preview;
- almeno un feedback action eseguito a un esito;
- nessun output presentato come pubblicabile senza approvazione.

## Regole operative

- Lavorare per piccoli incrementi testabili.
- Usare il solo `current-next-increment.md` per l’obiettivo corrente; il planner storico non seleziona il lavoro.
- Aggiornare solo i documenti direttamente impattati.
- Per lo sviluppo e i test usare fixture offline, non come evidenza di ricerca.
- Non fare scraping aggressivo.
- Non salvare credenziali.
- Per il catalogo delle fonti pubbliche applicare il playbook online; non
  alterare policy generali o introdurre connettori durante la ricerca.
- Non fare refactor ampi.
- Riportare file, test, rischi e impatto sul caso di ricerca.

### Validazione del planner

Quando si modifica `memoria-bootstrap/planning/current-work.json`, eseguire
`memoria-bootstrap/planning/validate-codex-model-routing.py` con l'interprete
dell'ambiente di sviluppo del repository. `jsonschema>=4.20` e' una dipendenza
dev di `memoria-engine`; se l'ambiente non la contiene, installarla nell'ambiente
attivo (`python -m pip install "jsonschema>=4.20"`) e rieseguire il validator.
Il messaggio `schema validation skipped` indica che il controllo dello schema
non e' stato eseguito e non va registrato come gate superato.

## Checklist di applicazione canonica

Quando un incremento autorizzato deve trasformare un artefatto preview in una
modifica canonica, completare tutti i gate seguenti e conservarne gli artefatti
collegati allo stesso `run_id` o identificativo equivalente:

1. **Revisione umana esplicita**: ogni operazione è stata esaminata e ha una
   decisione tracciabile, con reviewer e stato finale.
2. **Piano, provenance e hash**: il piano dichiara target, operazioni, fonti,
   decisioni, hash degli input e hash attesi dei target prima dell'applicazione.
3. **Dry-run**: il dry-run deterministico conferma conteggi, operazioni,
   collisioni, precondizioni e assenza di scritture canoniche.
4. **Autorizzazione separata**: l'autorizzazione all'applicazione è esplicita,
   riferita al piano e distinta dalla revisione o dalla produzione del dry-run.
5. **Backup**: prima della scrittura esiste un backup verificabile dei target e
   del relativo indice o manifest, con percorso, timestamp e hash.
6. **Applicazione controllata**: si scrive soltanto il set autorizzato e si
   registrano operazioni riuscite, saltate o fallite senza ampliare lo scope.
7. **Audit post-run**: dopo la scrittura si verificano hash, conteggi,
   provenance, stato dei target, backup e assenza di claim promossi
   implicitamente; l'esito viene registrato.
8. **Rollback condizionato agli hash**: si ripristina solo se gli hash correnti
   corrispondono alle condizioni attese e il backup è quello del piano; in caso
   contrario si interrompe e si richiede revisione manuale.

Se un gate manca, l'operazione resta preview/dry-run e non modifica il canonico.
La checklist è un contratto riutilizzabile: non sostituisce la revisione
storica, l'autorizzazione dell'incremento o i contratti specifici del dominio.

## Stop condition

Fermare soltanto l'operazione soggetta a gate e richiedere revisione umana;
non arrestare le altre piste del mandato di ricerca (AGENTS.md):

```text
approvazione claim
verified_facts canonici
merge profili reali
risoluzione conflitti storici
pubblicazione schede
credenziali o sessioni private
scraping massivo
```
