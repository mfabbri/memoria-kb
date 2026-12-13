---
name: memoria-agent-preflight
description: Controlla ambiente locale, stato Git e disponibilita dei launcher prima di una sessione complessa o dopo errori di setup.
---
# Preflight

Dalla root: `python memoria-bootstrap/tools/agentops/preflight.py --repo-root .`.
Verifica Python, Git, versione Codex, presenza launcher e config. Il tool non
usa rete, non installa nulla e non legge dati storici. `/model` resta manuale.
Se accesso al data root o autorizzazione mancano, fermare il caso reale;
non sostituire il caso con fixture dichiarandolo completato.
