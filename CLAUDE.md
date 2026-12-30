@AGENTS.md

# Claude Code: differenze rispetto a Codex

`AGENTS.md` è il contratto comune e prevale su questo file. Dove dice «Codex» o
«host» vale anche per Claude Code: i wizard di review umana restano a Marco, in
un terminale separato. La riga su Luna/low riguarda solo Codex; per Claude vale
la tabella qui sotto. `.codex/` e `.agents/` restano la configurazione di Codex.

## Scelta del modello

La sessione gira sul modello di `.claude/settings.json` e non lo cambia: un
cambio a metà conversazione la fa rileggere tutta senza cache. Un modello
diverso si usa solo tramite un agente, che ha un contesto proprio.

| Lavoro | Dove | Modello |
|---|---|---|
| Dialogo, implementazione, documenti, ricerca, comandi CLI | sessione | sonnet, medium |
| Ricognizione su molti file, log voluminosi, molti test falliti | `mmr-scanner` | haiku, low |
| Trade-off ambigui fra repository, contratti o migrazioni | `mmr-architect` | opus, medium |
| Controprova indipendente di una modifica a rischio | `mmr-test-reviewer` | sonnet, medium |

- Delegare solo nei casi della tabella e solo se il lavoro è più grande della
  delega: uno o due file, un comando o un test mirato si fanno in sessione.
- `mmr-architect` serve per scelte che cambiano un contratto pubblico, lo schema
  dei dati o provenance e review, oppure quando Marco dice «chiedi
  all'architetto». In questo secondo caso registrare anche l'handoff con
  `ops agents invoke` e `ops agents receipt`.
- Al massimo due agenti insieme, nessuna delega ricorsiva. Il prompt contiene
  obiettivo, percorsi, vincoli e forma della risposta.
- Il rapporto di un agente è un dato da verificare, non un'approvazione. Gli
  agenti non decidono, non toccano dati reali e non usano la rete.
- Non impostare `CLAUDE_CODE_EFFORT_LEVEL` né `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`:
  annullano la tabella.

## Risparmio di token

- `memoria-bootstrap/planning/current-work.json` (12 MB) e le sue copie sono
  storico: non aprirli. Per lo stato usare `./memoria.ps1 ops status`.
- File oltre 40 KB: cercare prima titoli o simboli con Grep, poi leggere solo
  l'intervallo utile. Vale per `online-source-research-review.md`,
  `codex-document-analysis-core.md`, `02-technical-roadmap.md`,
  `decision-log.md`, `memoria_cli.py` e i test più grandi.
- `current-next-increment.md`: leggere solo la prima sezione, «Obiettivo
  corrente». Le successive sono storico.
- Test mirati, con output breve: `-q --tb=short` e solo le ultime righe.
- La suite completa si lancia in una shell di background, non con un agente:
  l'attesa non consuma token.
- Non rileggere file già letti e non riportare output integrali.
- Per un compito nuovo e non collegato suggerire `/clear`; prima, se c'è lavoro
  aperto, salvare un checkpoint con la skill `memoria-session`.

## Playbook, solo quando servono

| Quando | Dove |
|---|---|
| Ricerca storica, fonti, budget | skill `memoria-ricerca` |
| Claim, patch dei profili, feedback | skill `memoria-profile-feedback` |
| Applicazione canonica | `codex-session-contract.md`, sezione «Checklist di applicazione canonica» |
| Branch, worktree, certificazione, PR | `memoria-bootstrap/docs/developer-playbook.md` |
| OCR (sospeso) | `codex-document-analysis-core.md`, solo su richiesta esplicita |

I playbook citati per nome sono in `memoria-bootstrap/docs/playbooks/`. In
`codex-session-contract.md` priorità e stato sono datati: valgono i contratti di
dominio, non le priorità.
