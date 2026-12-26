# Sviluppo Me.Mo.Ri.A

Contratto permanente: `../../AGENTS.md`. Obiettivo corrente:
`current-next-increment.md`; roadmap attiva `roadmap/03-research-delivery-roadmap.md`.
Sviluppo con Codex nativo Luna/low; ricerca con CLI `memoria`. Un obiettivo per
sessione, iterazioni interne senza conferme inutili, test offline e ritorno al
caso. Non aprire un nuovo sviluppo se non serve al prodotto.

## Git, branch e workspace

Applichiamo Trunk-Based Development. `main` avanza attraverso PR ed è la
baseline integrata; la chiamiamo certificata solo dopo controlli riusciti sullo
SHA esatto prodotto dall'integrazione. Non lavorare direttamente su `main`.

Per ogni unità di lavoro usa un branch breve e un worktree esclusivo. Un solo
writer modifica una worktree; altri agenti o sessioni lavorano in worktree
distinte. Gli incrementi dipendenti iniziano dopo che il predecessore è stato
integrato e verificato su `main`.

### Preflight e avvio

Prima di modificare file verifica:

```powershell
git status --porcelain=v2 --branch
git branch --show-current
git rev-parse HEAD
git rev-parse origin/main
git diff --cached --stat
git stash list
git worktree list --porcelain
./memoria.ps1 ops status
```

Se i riferimenti remoti non sono aggiornati, conserva prima le modifiche locali
con un recovery snapshot verificato, poi esegui `git fetch origin` e verifica
lo SHA di `origin/main`. Crea il branch/worktree da quello SHA e verifica che
index e working tree siano puliti. Non riutilizzare un workspace sporco o
condiviso. Nel summary AgentOps locale registra il percorso assoluto del
workspace; nella PR pubblica registra branch, ID AgentOps e SHA base, senza
esporre percorsi locali o nomi utente.

Prima dei test verifica anche l'identità del runtime: percorso di `sys.executable`,
entry point `memoria`, e percorso effettivo del modulo CLI. Il codice eseguito
deve provenire dal worktree autorizzato. Se il wrapper locale manca, è possibile
usare una installazione Python già disponibile solo con configurazione di
processo temporanea e verifica esplicita dei percorsi importati; non modificare
wrapper, virtualenv o configurazioni permanenti. Se non è possibile provare la
provenienza, fermarsi.

### Sessione, certificazione e integrazione

Avvia una sessione AgentOps dopo aver fissato branch e workspace. Durante la
sessione non cambiare branch o HEAD e non modificare l'index: niente checkout,
staging, commit, merge o aggiornamento del branch. Al termine dei cambiamenti
esegui i controlli, registra un checkpoint e chiudi la sessione. Solo dopo la
chiusura effettua staging selettivo dei file autorizzati e controlla il diff
staged.

La certificazione identifica lo SHA effettivamente testato e lo SHA base.
Per certificare il candidato locale, esegui i test sul commit candidato esatto
e registra `git rev-parse HEAD`. Un job `pull_request` può testare un merge
sintetico; controlla lo SHA del run e non attribuirgli automaticamente la
certificazione della testa PR. Registra separatamente SHA base, testa PR e SHA
verificato. Ogni modifica al candidato, inclusi merge della base, amend o nuovo
push, invalida la certificazione precedente. La PR pubblica riporta ID AgentOps,
SHA candidato, SHA base, risultati, provenienza del runtime e limiti. Squash
and Merge è la modalità ordinaria. Dopo il merge registra lo SHA della testa PR
e quello integrato; certifica lo SHA integrato prima di dichiarare `main`
baseline certificata o avviare un incremento dipendente. Se la base avanza
prima dell'integrazione, ricertifica il nuovo candidato e la nuova integrazione.

### Recovery, pubblicazione e arresti

Per recuperare modifiche preesistenti crea fuori dal repository uno snapshot
locale privato con HEAD, branch, status, index, inventari Git, patch binarie,
copie selezionate e manifest SHA-256. Verifica le copie e le patch senza
alterare l'originale, poi trasferisci i gruppi selezionati in worktree separati.
Non applicare o cancellare stash come recupero generalizzato. Non usare reset
distruttivi, `clean`, rebase o force push automatici.

Database, Evidence Store, corpus, fonti locali, run, log, profili browser e altri
dati operativi restano fuori dai branch di sviluppo. Non pubblicare credenziali,
`secure/`, log, `local-results/`, snapshot o altri artefatti locali; il solo
`.gitignore` non è un gate di sicurezza. Prima della PR controlla i percorsi
staged e i file aggiunti.

Fermati se il preflight diverge, lo stato AgentOps non è accessibile, esiste un
writer concorrente, la provenienza del runtime è incerta, una patch non è
recuperabile, il candidato cambia dopo la certificazione o un controllo
obbligatorio manca/fallisce. Eccezioni a branch, integrazione o pubblicazione
richiedono approvazione umana esplicita e motivazione registrata nella sessione
AgentOps e nella PR. Un controllo GitHub non letto o non configurato è
`unverified`, non un gate superato.

| Area | Responsabilità |
|---|---|
| memoria-bootstrap | roadmap, decisioni, contratti |
| memoria-engine | CLI, pipeline, store, test |
| memoria-sources | registry a quattro livelli e strategie |
| memoria-rules | provenance, merge, review, contratti LLM |
| memoria-knowledge | conoscenza di dominio |
| memoria-workspace | descriptor/provider; dati esterni |

Vedi `playbooks/online-source-research-review.md` solo per il percorso pertinente.
