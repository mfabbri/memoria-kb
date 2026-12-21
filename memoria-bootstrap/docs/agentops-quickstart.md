# Guida rapida Agent Operations V2.7.1

La baseline è consolidata localmente dopo UAT di ripresa, roadmap, checkpoint,
chiusura protetta e autorizzazioni. Per le verifiche residue consultare la
roadmap e `memoria-bootstrap/planning/agentops-operations.md`.

La CLI si usa dalla checkout con `./memoria.ps1`. Il linguaggio naturale è
interpretato dall'host tramite le skill operative. La CLI resta deterministica.
`--json` e `--root` precedono il sottocomando di `ops`.

| Richiesta | Percorso operativo |
|---|---|
| Riprendiamo Me.Mo.Ri.A. | `ops status`, poi `ops session resume` per riusare o collegare una nuova sessione |
| A che punto siamo? | `ops status` e `ops roadmap status` |
| Prosegui la ricerca storica dalla roadmap. Budget: N richieste esterne | `ops status`, `ops session resume`, roadmap e ciclo di ricerca in AGENTS.md; mandato e budget nel playbook online |
| Procedi con il prossimo incremento autorizzato | `ops roadmap next`; l'host verifica il mandato, esegue l'azione eleggibile e ne verifica l'esito |
| Chiedi all'architetto | `ops agents invoke mmr_architect` con envelope, tool nativo dell'host, poi `ops agents receipt` |
| Salva un checkpoint | `ops session checkpoint ID --summary FILE` |
| Chiudi la sessione | `ops session checkpoint ID --summary FILE`, poi `ops session close ID --summary FILE` e `ops session status ID` |

La ripresa senza ID restituisce la sessione pertinente. In assenza di sessioni
vive crea un nuovo ID collegato al checkpoint chiuso, con digest e summary
storici. Senza checkpoint usa la roadmap. Le autorizzazioni documentali non
sono ereditate. Con più sessioni vive usare l'ID esplicito. Uno stato non
accessibile produce un errore, senza essere interpretato come stato vuoto.
Con `LOCALAPPDATA` virtualizzato dalla sandbox, la CLI richiede accesso
autorizzato allo stato operativo. Per i soli test usare uno stato temporaneo
esplicito tramite `MEMORIA_OPS_STATE_ROOT`.

`ops roadmap status` distingue progetto, focus, completati, eseguibili,
dipendenze esterne, sospesi e verifiche residue. Il registro nella roadmap
ordina i candidati. Servono autorizzazione esplicita, gate aperto e dipendenze
completate. Senza candidati tecnici riportare i gate; in modalità ricerca proseguire sulle
piste autorizzate secondo AGENTS.md. Il mandato corrente resta
necessario per eseguire un'azione. Lo stato da solo non costituisce un incremento.

```powershell
./memoria.ps1 ops --help
./memoria.ps1 ops --json status
./memoria.ps1 ops doctor
./memoria.ps1 ops agents list
./memoria.ps1 ops roadmap next
./memoria.ps1 ops session resume
./memoria.ps1 ops session start --task "Incremento autorizzato" --reason "Mandato" --tier standard
./memoria.ps1 ops session resume $id
./memoria.ps1 ops session checkpoint $id --summary $summaryFile
./memoria.ps1 ops session close $id --summary $summaryFile
./memoria.ps1 ops session status $id
```

Il summary JSON contiene `outcome`, `next_action`, `entries` e `updates`.
Ogni entry contiene `class`, `text`, `provenance`. Usare `updates: {}` per
chiudere solo lo stato esterno. Le scritture documentali richiedono
`--allow-document` allo start e documenti puliti.

```powershell
./memoria.ps1 ops agents invoke mmr_architect --task "Review scope" --artifact "Parere" --stop "Parere restituito" --test "Read-only" --authorization "Richiesta utente" --reason "Trade-off" --tier standard
./memoria.ps1 ops agents receipt $requestId --evidence $receiptFile
```

L'host esegue il tool nativo tra i due comandi. Una receipt fornita
dall'host rimane evidenza parziale. Il file contiene request_id, adapter
host_handoff, outcome e tool_reference.

## Confronto documentale

`review claims-reconcile --help` mostra la forma guidata. Ripetere
`--candidate CLAIMS QUOTES` per ogni input e `--profile-id ID` per i profili
selezionati. Usare `-` per una verifica citazioni assente.
`--comparison CLAIMS CLAIM RECEIPT IMAGE REPORT PROFILE PARENT` seleziona
esplicitamente la catena della trascrizione. Il claim richiede una citazione
esatta verificata. Percorsi e catalogo devono essere già autorizzati.

```powershell
./memoria.ps1 review claims-reconcile --profile-id $profile --candidate $claimsA $quotesA --candidate $claimsB $quotesB --comparison $claimsA $claim $receipt $image $report $captureProfile $parent --source-documents-db $catalog --output-dir $newComparison
./memoria.ps1 review claims-preview --claims-json $claimsA --source-documents-db $catalog --reconciliation $comparisonFile --output-dir $newPreview
./memoria.ps1 review claims-wizard --manifest $manifest --output $newReceipt
```

Il wizard richiede un revisore umano fuori da Codex. Il confronto non
stabilisce identità o indipendenza delle fonti e non promuove claim.
## Consultazione pubblica

`./memoria.ps1 sources online consult` valida un piano con `--plan` e
`--ledger`. Aggiungere `--execute` per la consultazione autorizzata. Il contratto
e gli arresti sono descritti nel playbook online. L’host comunica l’esito reale
dello strumento e conserva il perimetro del consenso.
