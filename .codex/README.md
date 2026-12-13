# Codex — Me.Mo.Ri.A AgentOps 2026-12-12

Unica configurazione root `.codex/config.toml`. Config e agent TOML invariati
in questa release: default Sol/medium, delega opzionale; verificare modello e
chiavi supportati sul client (`/model`, versione Codex). Luna/low per lavoro
meccanico, Sol/high per blocco motivato, Astra per trade-off complessi.
Il planner continua a registrare `policy_version: "3.2"`.

```powershell
python .\memoria-bootstrap\tools\agentops\preflight.py --repo-root .
python .\memoria-bootstrap\planning\current-work-summary.py
& .\memoria-engine\.venv\Scripts\python.exe .\memoria-bootstrap\planning\validate-codex-model-routing.py
git diff --check
```

Se jsonschema manca non dichiarare schema PASS. `/hooks` solo se trusted;
audit runtime puo' non contenere model ID. Nessun hook nuovo, permesso o
sandbox modificato. Read-only nelle istruzioni non e' isolamento tecnico.
Policy: `memoria-bootstrap/docs/model-routing-policy.md`; runbook
`memoria-bootstrap/docs/playbooks/agent-operations-v2.md`.

## AgentOps v2.3
Routing vigente: `memoria-bootstrap/docs/model-routing-policy.md`.
Gli agenti mmr_* esistenti implementano i tier nativi; non aggiungere alias
che rompano il validator. Per task nuovi usare `python memoria-bootstrap/tools/agentops/route.py --task "..."` (preview), poi `--run` dopo verifica /model.
Per avvio roadmap usare `--kind startup`. Vedi runbook `agent-operations-v23.md`.

## AgentOps v2.4
Budget e context management: `memoria-bootstrap/docs/playbooks/agent-operations-v24.md`.
`budget.py` (list/start/watch/check/inspect) dal terminale esterno;
`bounded.py` per letture/output limitati. Config, hook e sandbox invariati;
nessun arresto forzato e nessuna quota Codex inferita.

## AgentOps v2.5 (avvio quotidiano vigente)
Dalla root: `./memoria-start.ps1 -Check`, poi `./memoria-start.ps1` (Luna/low).
`./memoria-status.ps1` opzionale durante/dopo, audit esterno automatico.
`./memoria.ps1 --help` per prodotto; wizard interattivi in terminale umano.
Non usare i comandi manuali sopra per l'avvio ordinario. La configurazione
nativa rimane Sol/medium; nessuna modifica a hook, sandbox o policy 3.2.
Vedi `memoria-bootstrap/docs/playbooks/agent-operations-v25.md`.
