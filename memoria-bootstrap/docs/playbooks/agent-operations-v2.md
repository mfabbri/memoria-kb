# Agent Operations v2 — 2026-12-12

Questo runbook riguarda il costo operativo degli agenti, non la priorita'
storica (quella e' in `../current-focus.md`).

1. Classifica la richiesta: puntuale read-only, operazione deterministica,
   analisi/dossier, implementazione o review ad alto rischio.
2. Se serve, esegui il preflight; scegli il tier dal model-routing-policy.
3. Scrivi un envelope minimo per lavori sostanziali: obiettivo, output/gate,
   read/write set, autorizzazioni, test, stop. Nessun planner per typo o audit
   read-only. Usa il launcher installato `memoria` per il prodotto.
4. Raccogli output compatti e riusa artifact; non delegare per principio.
5. Chiudi con esito reale/fixture esplicito, provenance, test, blocker, costo
   osservato se disponibile. Nessun nuovo task automatico a fine sessione.

## Misura

`python memoria-bootstrap/tools/agentops/usage.py C:\path\session.jsonl`
legge l'ultimo snapshot cumulativo disponibile per file (formato Codex
`event_msg` / `token_count` / `info.total_token_usage`); non somma tutti gli
snapshot. Un file per sessione; evitare duplicati e subagent sovrapposti.
Il contatore puo' essere incompleto e non prova costo effettivo. Non copiare
log runtime in Git. Confrontare 3-5 task simili con esiti verificabili.

Preflight: `python memoria-bootstrap/tools/agentops/preflight.py --repo-root .`.
Nessuno script seleziona modelli, abilita hook, invoca rete o modifica il planner.
Per configurazione, vedere `.codex/README.md` e verificare `/model` sul client.
