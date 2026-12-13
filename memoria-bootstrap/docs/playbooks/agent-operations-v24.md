# AgentOps v2.4 — budget e context amplification

Soglie e regole lean vigenti; avvio e audit quotidiani sostituiti da `agent-operations-v25.md`.
Routing tecnico v2.3 e planner policy 3.2 invariati.
Research First, autorizzazioni, review umana, provenance e CLI memoria restano
invariati. Nessun budget autorizza a saltare un gate o ad accettare un claim.

## Ciclo lean

1. Un obiettivo, output osservabile e stop. Per roadmap: focus vigente + summary
   una volta; per ripresa: checkpoint breve e solo file cambiati. Non ripetere
   inventory, letture o test gia' validi. Un solo artefatto di handoff per fase.
2. Usare CLI memoria per operazioni archivistiche; script tecnici solo per preflight, test e audit. Raggruppare
   operazioni indipendenti in una chiamata deterministica quando conveniente;
   non concatenare operazioni che richiedono review o consenso intermedio.
3. Output tool ordinario <= 4 KiB, letture <= 80 righe; eccezioni motivate per
   citazioni, errori, gate o contratti. Usare `bounded.py` (sotto); non leggere
   log, planner JSON integrale, file raw, dump catalogo o manifest grandi.
   Conservare output completo necessario alla provenance con CLI di dominio
   nel data root; l'anteprima troncata non e' una prova di completezza.
4. Nessun worker per economy o per una singola ricerca breve. Standard:
   normalmente zero, massimo uno per task, solo se indipendente e il lavoro
   supera il costo del nuovo contesto. Expert: al massimo due. Non duplicare
   l'inventory del worker; restituzione per ID/locator/hash/stato, <= 12 righe
   salvo gate. Non avviare worker ricorsivi. Nessun cambio dei permessi.
5. Dopo due tentativi senza progresso, fermarsi al gate sicuro e riferire il
   blocker; niente hardening o ulteriore review rituale. Se il budget arriva
   a checkpoint, concludere l'operazione atomica gia' iniziata, persistendo
   artefatti/risultato attraverso il flusso previsto; non iniziare altro lavoro.
   La decisione di proseguire/ripartire e' dell'operatore.
6. A fine task chiudere. Non fare l'audit dei token chiedendo un altro turno a
   Codex: usare il monitor esterno. Nuova sessione solo a confine funzionale,
   se il contesto accumulato non serve; riusare route.py v2.3 per selezione del
   parent. Nessun reset del budget dello stesso task per eludere una soglia.

## Budget osservativo (non quota e non kill switch)

| Tier | Input | Non cached | Output | Update positivi | Worker |
|---|---:|---:|---:|---:|---:|
| Economy | 100000 | 10000 | 2000 | 10 | 0 |
| Standard | 500000 | 40000 | 8000 | 20 | 1 |
| Expert | 1000000 | 100000 | 20000 | 40 | 2 |

Soglie iniziali configurabili in `tools/agentops/budget_limits.json`. Warning
80%, checkpoint 100% (worker: superamento del limite). Conta incrementi
positivi delle snapshot cumulative, NON chiamate LLM esatte. Input cached e'
parte dell'input, reasoning e' parte dell'output; niente doppio conteggio.
Valori non disponibili restano tali. `budget.py` legge solo JSONL locali,
non usa rete, non invia prompt o contenuti. In watch esegue tail incrementale.
Per sessioni non avviate da v2.5, selezionare il parent esatto in un secondo terminale, armare a
sessione inattiva prima del prompt; per una nuova sessione dedicata usare
`--from-start` quando compare il log. Monitorare con `watch` e fermare
cooperativamente Codex quando segnala checkpoint. Nessuna terminazione
forzata, hook obbligatorio o modifica sandbox. Se un'operazione e' in corso,
attendere il confine sicuro, non cancellare/forzare processi.

I worker diretti si associano solo tramite metadata con parent_thread_id e
orario di avvio nel perimetro del task; nessuna associazione per vicinanza
temporale. Log mancanti, formato diverso, worker annidati o eventi tardivi
possono rendere la copertura incompleta. `--sum-disjoint` e' opt-in quando
l'operatore ha verificato che i contatori parent non includono i worker.
Altrimenti il budget standard vale per il parent, quello economy per worker,
e il numero di worker rilevati e' verificato; nessun totale inventato.
Il monitor non verifica l'avvenuta applicazione della policy nel client.
Il profiler mostra le tre maggiori variazioni di input osservate, non una
attribuzione causale a un comando. Nessuna lettura dei contenuti nel modello.

## Comandi manuali avanzati (non uso quotidiano; dalla root, Python 3.11+)

```powershell
$py = 'C:\Python313\python.exe'
$b = '.\memoria-bootstrap\tools\agentops\budget.py'
& $py $b list
# Scegli il log parent esatto (parent=null), non semplicemente l'ultimo file.
& $py $b start --parent '<path JSONL>' --state "$env:TEMP\memoria-R2-01.json" --tier standard
& $py $b watch --state "$env:TEMP\memoria-R2-01.json" --compact
# Report completo, quando necessario, sempre fuori da Codex:
& $py $b check --state "$env:TEMP\memoria-R2-01.json"
# Sessione gia' terminata (cumulativo, NON delta task):
& $py $b inspect --parent '<path JSONL>'
# Output limitato (non usare per wizard interattivi, output binari o prova documentale):
& $py .\memoria-bootstrap\tools\agentops\bounded.py read AGENTS.md --start 1 --lines 50
& $py .\memoria-bootstrap\tools\agentops\bounded.py run -- git diff --stat
```

Exit: 0 ok/warning, 3 checkpoint, 2 dati non disponibili/parziali/timeout,
130 monitor interrotto. Nessuno di questi termina Codex. Stato baseline
creato esclusivamente fuori repo, non sovrascritto; per un task nuovo usare
un nome nuovo, non per azzerare il budget di quello corrente. Nessun token
budget e' una stima del costo monetario o del limite del piano Codex.

## Checkpoint minimo e collaudo

Obiettivo; scope/consensi; source_document_id e locator; artifact path/ID/hash;
ultimo gate verificato; review ancora richiesta; blocker; prossimo comando.
Max 12 righe salvo esigenza archivistica. Non ripetere il corpus o trascrizioni.
Per confronto R1: baseline osservata 1.677.513 input, 1.583.872 cached,
93.641 uncached, 16.520 output, parent+worker riportati separatamente;
1.694.033 input+output assumendo disgiunzione. Non confrontare una query con
una campagna di dieci documenti. Misurare 3-5 slice simili per gate e qualita',
con percentuale cached e worker. Target sperimentale 250-500k input+output
per slice comparabile R1, non promessa di risparmio. Se non raggiunto, analizzare
amplificazione, numero di update e output tool; non abbassare il tier a caso.
