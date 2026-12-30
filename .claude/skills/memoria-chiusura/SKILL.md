---
name: memoria-chiusura
description: Consolida la sessione sul repository (documentazione, test, commit, PR, merge con gh). La avvia solo Marco.
disable-model-invocation: true
effort: medium
---

# memoria-chiusura

Porta su `main` il lavoro della sessione, con le regole di
`memoria-bootstrap/docs/developer-playbook.md` (sezioni «Sessione, certificazione
e integrazione» e «Recovery, pubblicazione e arresti»), che prevalgono su questo
file. Per il solo salvataggio senza pubblicazione usa `memoria-session`.

Al primo controllo fallito fermati, riporta l'output e non aggirarlo.

## 1. Inventario
- `git worktree list`, poi `git status --short --branch` in ogni worktree usato
  nella sessione; `gh pr list`; `./memoria.ps1 ops status`.
- Un'unità di lavoro = un branch = una PR. Se ce ne sono più d'una, elencale e
  trattale una alla volta. Non toccare worktree e branch di altre sessioni.

## 2. Rilettura della sessione
Raccogli dalla conversazione ciò che non è già in codice, test o Git, e
assegna ogni voce a una sola destinazione:

| Contenuto | Destinazione |
|---|---|
| Obiettivo e prossimo passo | `current-next-increment.md`, roadmap attiva |
| Esiti di ricerca, con `source_document_id`, locator e review status | `memoria-bootstrap/docs/reports/` |
| Lacune tecniche e limiti osservati | backlog della roadmap |
| Procedure nuove o cambiate | playbook o guida CLI pertinente |
| Preferenze di Marco sul modo di lavorare | memoria di Claude, non il repository |

Distingui osservato, riferito e ipotesi. Non promuovere nulla a fatto storico.
Se non hai la conversazione completa, dichiaralo e chiedi cosa manca.

Il repository è **pubblico**: niente corpus, testi estesi di opere protette,
dati operativi, segreti, log o nomi utente. Dei percorsi operativi scrivi solo
la parte relativa al data root.

## 3. Test sul candidato
- Verifica la provenienza del runtime: con un worktree imposta `PYTHONPATH` al suo
  `memoria-engine/code` e controlla il percorso del modulo importato.
- Suite completa: `python -m pytest tests -q --tb=short` in `memoria-engine` con
  il `.venv` del progetto, e
  `python -m unittest discover -s memoria-bootstrap/planning -p 'test_agentops*.py'`.
  Lanciala in una shell di background con l'output su file e leggi solo le
  ultime righe; non fare polling. Delega a `mmr-scanner` solo l'analisi di molti
  fallimenti o di log voluminosi.
- Un fallimento si confronta con la stessa suite su `origin/main`. Se è nuovo,
  blocca. Se esiste già sulla base, riportalo e prosegui solo con il sì di Marco.
- Persistenza, ledger, budget, provenance, identità o review: controprova con
  `mmr-test-reviewer`.

## 4. Conferma unica
Mostra: file da pubblicare per PR, esito dei test, voci consolidate, anomalie e
titolo della PR. Chiedi un solo sì per commit, push, PR e merge. Senza risposta
esplicita non pubblicare.

## 5. Chiusura AgentOps e commit
1. `ops session checkpoint` e `close`; i documenti con blocco
   `memoria-ops:status` passano da `updates`. Se il close fallisce, fermati.
2. Staging selettivo per percorso (mai `git add -A` o `.`), poi
   `git diff --cached --stat` e controllo dei file aggiunti.
3. Commit. Registra `git rev-parse HEAD` e ripeti la suite su quello SHA.

## 6. PR e merge
1. `git fetch origin`. Se `origin/main` è avanzato, integra la base e ripeti il
   passo 3; niente rebase o force push.
2. `git push -u origin <branch>`, poi `gh pr create --base main` con ID AgentOps,
   SHA candidato, SHA base, test eseguiti, runtime e limiti.
3. `gh pr checks <n> --watch`. Un controllo assente o non letto è `unverified`,
   non superato. La CI copre solo i test AgentOps: la suite completa è quella
   locale.
4. `gh pr merge <n> --squash --match-head-commit <SHA testato>`. Mai `--admin`
   né `--auto`: la protezione di `main` richiede solo il check `agentops`, la
   suite completa resta a carico di questa procedura.

## 7. Dopo il merge
- `git pull --ff-only` su `main`, ripeti la suite sullo SHA integrato e
  registralo nella PR con `gh pr comment`. Solo allora `main` è certificato.
- Non cancellare branch, worktree o dati di run senza chiedere: elencali.
- Riporta: PR, SHA testato e integrato, test, ciò che resta aperto.
