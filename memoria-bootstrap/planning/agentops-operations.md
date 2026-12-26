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
di stato. Sono consentiti solo i percorsi nell'allowlist `DOCUMENTS` di
`memoria_ops_session.py` e solo se indicati con `--allow-document` allo start.
Il documento deve essere pulito allo start e non deve cambiare prima del close.
Una mappa vuota produce una chiusura del solo checkpoint.

Il close conserva prima la proposta esterna. Blocca documenti sporchi,
variazioni di HEAD/index, drift rilevato, percorsi non autorizzati e reparse
point. Un close fallito rimane unconsolidated. Dopo la verifica della causa,
un checkpoint esplicito apre una nuova revisione dello stesso ID conservando
il tentativo precedente. Un lock lasciato da un processo interrotto richiede
verifica prima della rimozione. Il controllo del filesystem è cooperativo e
non offre una transazione atomica multi-file contro writer esterni.

## Confine Git della sessione

La sessione è legata al digest del percorso assoluto della checkout. Una
worktree con percorso diverso ha uno stato AgentOps distinto; la CLI non
coordina sessioni o writer tra worktree. Il lock serializza le scritture dello
stato, ma `session start` non impedisce più sessioni vive nella stessa worktree.
Prima di iniziare, l'operatore controlla `ops status` e mantiene un solo writer
e una sola sessione attiva per workspace.

Lo snapshot confronta HEAD, digest dello status e digest dell'index. Il digest
dello status deriva da `git status --porcelain` per i percorsi esclusi i quattro
documenti nell'allowlist `DOCUMENTS`; per questi conserva hash separati. Per
gli altri file non calcola un digest del contenuto: una modifica ai byte di un
file già marcato `M` può lasciare invariato il porcelain. Il close confronta lo
snapshot corrente con l'ultimo checkpoint, oppure con lo start se non esistono
checkpoint, e confronta sempre HEAD/index con lo start. Non rileva ogni
mutazione transitoria o ogni writer esterno. Il branch non è un campo dello
snapshot; perciò la policy vieta anche cambi branch che la CLI potrebbe non
rilevare. Qualunque staging cambia l'index; commit o avanzamento del branch
checkout cambiano HEAD e il close li rifiuta. Un fetch può aggiornare
remote-tracking refs senza cambiare HEAD/index e fuori dallo snapshot: eseguirlo
prima della sessione o dopo il close. La sequenza supportata è: fissare
base/branch/worktree, avviare AgentOps, modificare e verificare, checkpoint,
close, poi staging e commit. Gli aggiornamenti gestiti da `close` sono solo
quelli autorizzati allo start, in documenti puliti e senza modifiche
preesistenti; negli altri casi usare `updates: {}`.

La chiusura precede la commit, quindi non può attestare uno SHA di commit che
ancora non esiste. Il candidato è legato in seguito alla PR e ai check per
quello SHA. Se il candidato cambia, la certificazione non vale più. La squash
crea uno SHA integrato distinto: registrare entrambi e verificare lo SHA
integrato prima di considerare `main` certificata. Una verifica post-merge che
deve comparire nello stato AgentOps usa una nuova sessione sullo SHA integrato.

## Provenienza runtime e limiti esterni

Per test e CLI registrare l'eseguibile Python, l'entry point e i percorsi dei
moduli importati. Un wrapper che manca in un worktree non va riparato in questa
procedura; un'installazione esistente è utilizzabile solo se una configurazione
di processo temporanea dimostra che il codice importato proviene dal worktree.
La provenance non è dimostrata da `runtime: not_verified`: la CLI non può
osservare l'esecuzione dello strumento host. Una receipt di handoff resta
parziale e non sostituisce test o review indipendente.

## Governance esterna

La policy locale è operativa subito; GitHub la applica soltanto se ruleset,
branch protection e check richiesti sono stati letti e configurati. Rilevazione
del 2026-12-26: il ruleset `Protect main` richiede PR e risoluzione dei thread,
non richiede approvazioni o check e consente merge, squash e rebase. La branch
protection classica non era leggibile dall'integrazione. Il workflow
`AgentOps checks` parte su PR, ma non è richiesto dal ruleset e non certifica i
test di prodotto. Fino a nuova verifica, l'enforcement esterno resta
`unverified`; non presentare una regola osservata come gate effettivo.

Per modifiche a `AGENTS.md` o `memoria-bootstrap/planning/`, il checker della
base restituisce `review_required`; il workflow `.github/workflows/agentops.yml`
termina allora con esito non-zero. Una review umana ordinaria non cambia da sola
il risultato del job. È possibile aprire una PR autorizzata per ottenere review,
ma non dichiarare il gate superato né fare merge finché il check resta rosso o
la sua risoluzione non è supportata e verificata. Non aggirare il job né
interpretare il ruleset attuale come se imponesse approvazioni o check.
