# AgentOps v2.5 — Economy First, CLI first, avvio unico

## Contratto operativo

Prevale per l'avvio quotidiano sulle istruzioni v2.3/v2.4; conserva soglie v2.4,
planner policy 3.2, model ID gia' configurati, autorizzazioni e review umana.
Obiettivo: un solo avvio interattivo con preflight, routing, prompt e audit.
R5 e' il gap ergonomico osservato nel caso R1, non un nuovo workstream storico.

| Modalita' | Interfaccia | Parent richiesto | Stop |
|---|---|---|---|
| Research assistita (default) | `./memoria-start.ps1` | Luna/low | Una slice, consenso, blocker o checkpoint |
| Archivistica ordinaria | `./memoria.ps1 ...` | Nessun LLM | Gate del launcher, decisione umana |
| Development autorizzato | `./memoria-start.ps1 -Mode Development -Task ...` | Luna/low, escalation esplicita | Test mirato e ritorno al caso |

Il launcher richiede `gpt-6-luna` / `low`; per `-Tier Standard` richiede
`gpt-6.2-sol` / `medium`, per `-Tier Expert` `gpt-6.2-astra` / `medium`.
Entrambe le escalation richiedono `-Task` e `-Reason`. Nessun fallback o retry
automatico. Gli ID sono i precedenti del repo e del collaudo utente; non sono
una garanzia di disponibilita' sul client. Il default nativo `.codex/config.toml`
resta Sol/medium per non rompere validator/registrazione agenti esistenti:
`codex` avviato direttamente non usa questa policy di avvio Economy. Complex/high
e Visual restano opt-in avanzati con route.py, fuori dal launcher quotidiano.

## Uso quotidiano (Windows, dalla root)

```powershell
.\memoria-start.ps1 -Check   # preflight senza Codex
.\memoria-start.ps1          # sessione interattiva Economy First
.\memoria-status.ps1         # opzionale, durante o dopo; nessun turno AI
.\memoria.ps1 --help          # CLI archivistica, indipendente da Codex
```

Il processo Codex conserva il terminale originale, non un pipe non interattivo.
Uscire con `/exit` quando il task e' concluso, altrimenti il monitor resta attivo.
Per compito specifico usare `-Task "..."`. Esempio escalation:

```powershell
.\memoria-start.ps1 -Mode Development -Tier Standard `
  -Task 'Correggi il blocker riprodotto del launcher X con test mirati' `
  -Reason 'Economy ha isolato una regressione non banale'
```

Non avviare un'altra sessione soltanto per riesaminare una receipt o i token.
Il preflight verifica root Git, launcher della venv tramite --help, accesso in
lettura al data root, elenco runs e header SQLite in Research Mode; verifica
configurazione agenti come v2.3 e presenza CLI Codex. Non controlla schema,
integrita' catalogo, hash dei documenti o permessi nel sandbox di Codex. Per
file noti specifici usare `-RequireFile` (relativi al data root, no traversal).
Development non richiede data root accessibile, salvo `-RequireFile` esplicito.
Non crea file nel corpus e non cambia ACL, sandbox, hooks o autorizzazioni.
La directory della CLI installata viene anteposta al PATH del solo processo
figlio Codex, senza toccare il PATH globale; il sandbox puo' comunque limitare
l'accesso.
Il runtime interno usa la Python della venv, oppure -PythonExe se necessario;
non invocare Python direttamente per utilizzare il prodotto.

## Review umana esclusivamente nella CLI

Usare `./memoria.ps1` (inoltra all'eseguibile installato) o `memoria.exe` nella
venv. Nessuna installazione automatica, PATH globale, fallback a `python -m`,
lettura raw di manifest o SQL in sostituzione dei comandi archivistici.
Il wizard interattivo deve essere eseguito dall'operatore; l'AI puo' preparare
preview tramite CLI, ma non rispondere al wizard. Non usare bounded.py per wizard.
Se il sandbox non accede al data root, consegnare comando esatto e fermarsi.
Una receipt candidata non e' un fatto verificato o identita' risolta. Se esiste
una receipt, non ricrearla; verificare stato con il flusso di prodotto appropriato.

Caso R1 del 13 dicembre: l'operatore ha confermato entrambe le decisioni
`accept_candidate` (direzione ospedale / attivita' infermeria) tramite wizard.
La seconda e' stata completata con il launcher esterno dopo WinError 5 in Codex.
La verifica del DoD complessivo R1 (feedback o rinvio e riferimenti persistenti)
resta separata. Non rigenerare le review, non promuovere i claim, non partire
con R2 live senza piano e autorizzazione. Vedi nota vigente in current-focus.

## Audit automatico

Ogni avvio crea un UUID e lo inserisce come prima riga del prompt. Il monitor
parte prima del processo Codex e cerca solo un session_meta di parent nel repo,
con avvio recente e un evento utente contenente quel marcatore esatto. Non
seleziona l'ultimo JSONL per mtime, non usa una baseline di sessione precedente.
Se formato non supportato, marcatore assente o due match, report indisponibile
(o ambiguo); non indovinare. `CODEX_HOME` o `~/.codex/sessions` sono le sole
fonti locali; il formato e' un contratto osservato, non API pubblica stabile.
Il monitor usa i contatori cumulativi da zero della nuova sessione, continua
anche dopo checkpoint e fa una lettura finale a uscita. Parent e worker diretti
restano separati, senza somma presunta. ID/effort osservati solo da eventi espliciti;
non confondere il modello richiesto con quello effettivo o con costo/plan quota.
Log tardivi, mancanti, parziali o worker annidati possono ridurre copertura.
Audit locale esterno al repo: `%LOCALAPPDATA%/MeMoRiA/AgentOps/<repo-key>/<run-id>/status.json`.
Contiene stato, contatori, limiti, ID e percorso log; non prompt o testo storico.
`./memoria-status.ps1 -Json` per report completo; `-RunId` per avvio specifico.
Non copiare log/audit nel repository. Rileggere solo il report fuori dal LLM.

## Limiti e stop

Restano le soglie v2.4 (Economy 100k input, 10k non cached, 2k output, 10
update, 0 worker). Warning 80%, checkpoint 100%; l'avviso viene scritto nel
report e stampato sul terminale. La TUI puo' coprire l'avviso: consultare lo
status se necessario. Non e' un kill switch, non invia comandi a Codex, non
interrompe una scrittura atomica. L'operatore esce al confine sicuro, il prompt
istruisce l'agente a fermarsi al risultato/gate. Non usare un riavvio per
azzerare artificialmente il budget. Un cold start puo' superare una soglia in
un solo turno; nessun limite preventivo o garanzia di risparmio. Non cambiare
budget per nascondere sforamenti; misurare su slice comparabili e reali.

Tecnica: `session.py` orchestration, `shell.ps1` wrapper, `budget.py` invariato.
Nessun nuovo hook, server, processo detached o dipendenza; nessun cambio al
planner, engine, registry, corpus o agli agent TOML. `route.py` e i comandi
manuali v2.4 restano per diagnosi esplicite e sessioni non lanciate da v2.5.
