# Agent Operations V2.7

## Baseline operativa V2.7.1

Baseline consolidata localmente. Il ciclo UAT ha verificato ripresa della
sessione, consultazione della roadmap, checkpoint, chiusura protetta e rispetto
delle autorizzazioni. Le evidenze locali già registrate includono 33 test
AgentOps, uno saltato per i symlink Windows. Non sono stati rieseguiti per il
consolidamento documentale.

Restano da verificare la selezione di attività alternative dalla roadmap,
il runtime degli altri profili nativi, la concorrenza effettiva, la governance
e la CI remota, e l'overhead su condizioni operative reali. Il consulto
architect già registrato costituisce evidenza parziale. Nessuna modifica
architetturale o configurazione remota è inclusa nel consolidamento.

## Stato dell'incremento

WP27-02–05 sono implementati localmente. I test offline coprono mutazioni
congiunte, handoff, receipt, scope, index sporco, drift, rollback e idempotenza.
Lo smoke CLI ha percorso start, checkpoint, resume e close ripetuto.
La creazione di symlink Windows non era consentita nell'ambiente di test.
Il consulto nativo dell'architect è riuscito. Gli altri cinque ruoli e la
concorrenza effettiva restano da verificare durante task reali.
Il workflow remoto e le protezioni GitHub non sono stati verificati.

## CLI locale

`./memoria.ps1 ops --help` espone i comandi operativi. `--json` precede il
sottocomando. `--root` indica una checkout esplicita quando la directory
corrente non appartiene al progetto. Il prodotto resta utilizzabile senza
Codex. Le operazioni statiche non invocano modelli o rete.

- `ops status`, `ops doctor`, `ops roadmap status`, `ops roadmap next`
  restituiscono lo stato locale e il candidato senza avviarlo.
- `ops integrity check` verifica il contratto locale. Con `--base SHA`
  confronta i controlli con il contratto di quel commit. Un cambiamento
  protetto restituisce exit 2 e richiede review.
- `ops agents list` distingue configurazione e runtime. `plan` e `invoke`
  richiedono ruolo, task, artifact, stop, test, authorization e reason.
  Ripetere `--read` e `--write` per delimitare i percorsi.
  Economy non consente worker. Standard ed Expert consentono rispettivamente
  uno e due handoff pendenti per obiettivo. L'host deve rispettare il limite
  effettivo e il divieto di delega ricorsiva.
- `invoke` crea un handoff locale in stato pending. L'host deve chiamare il
  proprio tool nativo. `receipt ID --evidence FILE` accetta un JSON con
  `request_id`, `adapter` pari a `host_handoff`, `outcome` pari a completed,
  failed o blocked, e `tool_reference`. Model ed effort sono facoltativi.
  La receipt rimane evidenza parziale fino a verifica indipendente.
- `ops usage --run-id ID --log FILE` legge soltanto il log esplicito con ID
  corrispondente. Contatori mancanti e billing non sono stimati.

## Ricerca e sessioni

Per la ricerca applicare AGENTS.md e il mandato del playbook online, non
il registro delle sole attività tecniche come dispatcher scientifico.
L'host seleziona e concatena incrementi entro il mandato; la CLI continua
a fornire stato, selezione deterministica, checkpoint e chiusura, non
orchestra la ricerca. Il candidato assente è un dato sul registro, non
una condizione di stop scientifica. Conservare nel summary anche il
riferimento al rendiconto esterno di campagna e al prossimo incremento;
non ereditare automaticamente autorizzazioni documentali o live esaurite.
Usare checkpoint dopo ogni incremento, con entries/provenance e next_action.
La ripresa senza ID non assegna allow-document a una nuova sessione; in tal
caso usare updates: {} e conservare lo stato esterno. Non forzare close,
non cambiare HEAD/index per superare la protezione; aggiornare i blocchi
di stato soltanto mediante il gate documentale previsto.

## Sessioni

`ops session start` crea uno stato esterno alla checkout. L'ID restituito
identifica la sessione per status, resume, checkpoint e close. La variabile
di processo `MEMORIA_OPS_STATE_ROOT` può indicare una directory esterna.
Il default usa lo stato locale dell'utente. Nessun transcript viene acquisito.

Checkpoint e close accettano `--summary FILE` oppure `--summary -` da stdin.
La struttura contiene `outcome`, `next_action`, `entries` e `updates`.
Ogni entry contiene `class`, `text` e `provenance`. Le classi ammesse sono
approved_decision, evidence, anomaly, hypothesis, proposal e task.
Gli aggiornamenti sono una mappa da percorso documentale a testo del blocco
di stato. Sono consentiti solo i due documenti dichiarati nel lifecycle e
solo se indicati con `--allow-document` allo start. Una mappa vuota produce
una chiusura del solo checkpoint.

Il close conserva prima la proposta esterna. Blocca documenti sporchi,
variazioni di HEAD/index, drift rilevato, percorsi non autorizzati e reparse
point. Un close fallito rimane unconsolidated. Dopo la verifica della causa,
un checkpoint esplicito apre una nuova revisione dello stesso ID conservando
il tentativo precedente. Un lock lasciato da un processo interrotto richiede
verifica prima della rimozione. Il controllo del filesystem è cooperativo e
non offre una transazione atomica multi-file contro writer esterni.

## Governance esterna

Il workflow PR usa il checker dalla base e richiede review per cambiamenti
protetti. Il primo bootstrap necessita review umana perché la base precedente
non contiene il checker. Il job locale non garantisce da solo enforcement
esterno. Proporre al mantenitore un required workflow/check dalla base
protetta, review obbligatoria per profili, policy, validator, test, baseline e
workflow, invalidazione delle approvazioni dopo nuovi push e divieto di bypass.
Verificare disponibilità e configurazione del piano GitHub prima di dichiarare
la protezione effettiva. Non sono state modificate impostazioni remote.
