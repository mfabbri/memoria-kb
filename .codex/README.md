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
