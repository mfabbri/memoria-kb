# Prompt quotidiano Codex — source-first (aggiornato 2026-11-28)

Da Codex aperto nella root con `AGENTS.md`:

```text
Leggi AGENTS.md e memoria-bootstrap/docs/current-focus.md. Esegui
python memoria-bootstrap/planning/current-work-summary.py.

Se c'e' un incremento selected/in_progress coerente con il focus corrente,
riprendi quello. T90a-T90c e T91a-T91c sono completati al 2026-11-28. T85-T89 sono
consegne e lacune documentali storiche, non il prossimo backlog ordinario.
Non riaprire T53-T84.

Per ulteriore sviluppo, seleziona una milestone funzionale da un gap verificato
nei componenti esistenti. La consegna e' un comportamento del launcher
verificato con gate mirati, o un blocker tecnico dimostrato. Non aprire nuove
analisi di schede senza richiesta.
OCR T41, pCloud T27/T28 e una nuova golden run sono esclusi.

Definisci una slice con obiettivo, comportamento osservabile atteso, write set
minimo, test piu' mirato e stop condition. Non aprire la successiva alla
chiusura. Usa skill/contratti on-demand; seleziona model/delega secondo
policy v3.2, verificando disponibilita' con /model. Usa il launcher memoria
per i workflow di prodotto.

Non eseguire ricerche live senza autorizzazione esplicita per source_id,
query/attempt; non simulare review ne' modificare profili canonici. Le fixture
offline sono il banco di verifica dello sviluppo; per affermazioni su casi
reali servono invece gli artifact e i gate del dominio. Se manca un prerequisito
del task, riporta il blocker. Concludi con capacita' verificata, test, limiti
e prossimo passo.
```

Comando breve riutilizzabile:

```text
Leggi memoria-bootstrap/docs/agent-session-prompt.md ed esegui la procedura.
```

Per dettaglio in base al task: `docs/playbooks/online-source-research-review.md`,
`docs/playbooks/codex-person-profile-feedback-loop-core.md`,
`docs/playbooks/codex-session-contract.md` e skill mirate. Le procedure OCR
sono consultabili solo su richiesta esplicita.
