# AgentOps v2.5 — avvio deterministico, correzione del 13 dicembre

## Interfaccia unica

`./memoria-start.ps1` senza Task usa il dispatcher deterministico, prima di
qualsiasi preflight Codex o accesso al data root. Legge il planner localmente,
non lo invia a un modello. Il contratto dichiarativo
`memoria-bootstrap/planning/research-task-contracts.json` associa candidato,
predecessore, tipo, input e output. Unico tipo attuale: preparazione offline
di piano discovery. Stato sconosciuto, incoerente o contratto assente: stop,
mai fallback automatico a Codex. Nessuna modifica al planner storico.
Se il delivery plan contiene un obiettivo di sviluppo offline autorizzato e
legato al digest della proposta, il launcher verifica prima il gate e poi
può avviare un unico `codex exec` Luna/low. Nessuna ricognizione generica.
Il gate indipendente riesegue test offline e preview CLI; nessun retry automatico.
`-Continue` è riservato a una ripresa deliberata dopo un tentativo incompleto.

R2b: `workflow.py` verifica registry e quattro livelli dichiarativi, campi,
attempt, mapping, budget e gate. Compila un piano con riferimenti e digest
normalizzati dei file testuali, massimo 32 KiB. L'artefatto JSON in planning
è una proposta operativa, non un handoff né un'autorizzazione. Pubblicazione
atomica senza overwrite; rilettura e uguaglianza semantica, idempotenza e stop
su drift. Il resolver ricava lo stato dal piano verificato, senza duplicare
la storia. `-Check` non scrive; `-Diagnosis` su memoria-status.ps1 misura le
ultime tre sessioni AI correlate senza stampare testo o log. Il primo
contatore osservato non è necessariamente il primo prompt. `-RunId` mantiene
il report storico; status ordinario distingue il workflow dal precedente LLM.

## Task AI e CLI

Per AI esplicita, `./memoria-start.ps1 -Task 'obiettivo concreto'` conserva
il percorso v2.5 interattivo, preflight, PATH portabile, monitor e budget.
Default nativo e operativo Luna/low, zero worker. Standard Sol/medium e Expert Astra/medium
richiedono task e motivo espliciti; max uno/due worker, niente ricorsione.
`-Mode Development` solo su richiesta/gap reale. Il preflight verifica il
launcher della venv, configurazione nativa e, per Research esplicito, accesso
ordinario al data root/header SQLite; non attesta la sandbox, schema o review.
Per `-RequireFile` usare path relativi al data root; nessun bypass.
Operazioni archivistiche solo tramite `./memoria.ps1` o memoria.exe; wizard
umano fuori Codex. Niente Python/SQL/raw data come sostituto della CLI.
La CLI è indipendente dall'avvio agente. Config, hook, sandbox e ACL invariati.

## Limiti e diagnosi

Soglie Economy in budget_limits.json invariate (100k input, 10k non cached,
2k output, 10 update, 0 worker). Warning 80%, checkpoint 100%, cooperativo;
non è un hard limit né un kill switch. G8 usa un budget separato `delivery`
(200k input, 40k non cached, 8k output, 20 update, 0 worker), senza cambiare
il modello. La prima osservazione storica ~19k rende insufficiente il limite
Economy 10k per un obiettivo di sviluppo; non è garanzia di costo né hard cap.
Chiudere al confine sicuro, non riavviare
per azzerare artificialmente. Audit automatico UUID / user marker esatto,
parent e worker separati; file esterni a Git, modello osservato solo se presente.
Diagnosi locale separa prima osservazione da incrementi successivi e quantifica
byte JSONL dei tool, non attribuisce token per singolo file/policy. I tre avvii
storici hanno superato il budget senza produrre il piano R2b; non rieseguire
avvii generici per misurare. La riduzione del costo delle future sessioni AI
esplicite richiede ancora verifica empirica; nessuna garanzia di 10k a priori.

R2b resta bloccato per live fino a consenso, diritti e fattibilità del budget
G8. Nessun download, OCR, pCloud, claim o promozione. Feedback R1 separato,
non ripetere review registrate. Le istruzioni v2-v2.4 sono storico.
