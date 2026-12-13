# Model routing, token efficiency e audit — v3.2 / AgentOps 2026-12-12

Policy operativa aggiornata; `policy_version: "3.2"` rimane il contratto del
planner/validator, senza migrazione di schema o riscrittura dello storico.
Il routing e' una decisione dell'operatore/parent, non uno switch automatico.
Verificare `/model` e la versione del client; nomi API != disponibilita' Codex.

| Tier | Quando | Route proposta |
|---|---|---|
| Deterministic | Hash, deduplica, SQL, parsing, test, inventory | CLI/script, nessuna nuova chiamata LLM |
| Economy | Edit meccanici, ricerca per path, docs brevi | GPT-6 Luna / low, se disponibile |
| Standard | Integrazione, dossier e analisi multi-fonte | GPT-6.2 Sol / medium |
| Complex | Debug non risolto, rischio di provenance, regressione | Sol / high, solo con evidenza del blocco |
| Expert | Trade-off multi-repo o contratti ambigui ad alto impatto | GPT-6.2 Astra / medium, high solo se motivato |
| Visual | Immagini/UI quando il tool ordinario non basta | Terra / medium se disponibile, non OCR libero |

Default interattivo Sol/medium invariato. Se il tier non e' disponibile,
registrare modello/effort effettivi e motivo; niente fallback silenzioso.
Non alzare effort per compensare documenti mancanti o decisioni umane.
Non cambiare modello in una sessione lunga solo per risparmiare un turno:
valutare costo del nuovo contesto, cache e regressione. Nessun subagent di
default; delega solo lavoro indipendente, con read/write set disgiunti,
output breve e stop esplicito. Read-only nel prompt non e' isolamento tecnico.

## Contesto e costo per risultato

- Per task puntuale leggere AGENTS e i soli file target. Per task roadmap:
  focus corrente + `python memoria-bootstrap/planning/current-work-summary.py`.
- Cercare path/simbolo/heading prima di leggere; non caricare planner integrale,
  intera roadmap, corpus, log, base64 o immagini inutili. Usare CLI e locator.
- Skills progressive disclosure: descrizione breve, una skill verticale quando
  necessaria; niente duplicazione di policy e prompt. Handoff per path/ID/hash,
  non copie del contenuto. Preferire test mirati con output breve.
- Budget preventivo per task: obiettivo, gate, limite richieste/byte/tempo
  dove applicabile; riesaminare dopo due tentativi senza nuova evidenza.
  Nessun limite token arbitrario che comprometta il gate storico.
- Prima di compaction: checkpoint breve con obiettivo, file, ID artefatti,
  autorizzazioni, decisioni reali, test e blocker. Non salvare segreti o CoT.
- Misurare su task comparabili: modello/effort reali, input/cached/output/
  reasoning token se disponibili, subagent, retry, tempo, esito e review.
  Rapporto per documento utile, claim revisionato o gate funzionale superato.
  Token non equivalgono a euro o quota Codex; assenti = unavailable.

## Codex versus API

`/model` e `/hooks` sono controlli del client, non API. Non aggiungere al TOML
chiavi Responses API o supporre che ogni opzione sia supportata. Config e
agenti esistenti restano invariati finche' non sono verificati sul laptop.
Per eventuale integrazione Responses API: prefisso stabile nel primo messaggio
`developer`, misurare cache read e input non cached; GPT-6.2 puo' perdere
reasoning items dopo edit del prefisso/cambi modello. TTL e breakpoint solo
se supportati. Non attribuire automaticamente questo comportamento a Codex.

## Fonti OpenAI consultate 2026-12-12

- https://developers.openai.com/api/docs/guides/model-selection
- https://developers.openai.com/api/docs/guides/latest-model
- https://developers.openai.com/api/docs/guides/prompt-caching
- https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex
- https://developers.openai.com/blog/eval-skills

Runbook: `playbooks/agent-operations-v2.md`; helper read-only in
`memoria-bootstrap/tools/agentops/`. Nessuna modifica a hook o permessi.
