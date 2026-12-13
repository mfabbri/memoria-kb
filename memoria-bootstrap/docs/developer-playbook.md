# Developer Playbook — 2026-12-12

## Entry point

La roadmap di prodotto e' `current-focus.md` / `roadmap/03-research-delivery-roadmap.md`.
Research Mode default. Development Mode su richiesta tecnica esplicita o gap
riprodotto del launcher che blocca un caso reale. Per fix puntuale non aprire
planner/roadmap inutilmente. Per task guidati: AGENTS, focus, summary.

## Repository map

| Area | Responsabilita' |
|---|---|
| memoria-bootstrap | roadmap, planner, contratti, playbook |
| memoria-engine | Python, CLI, pipeline, store, test |
| memoria-workspace | descriptor/provider, dati reali esterni |
| memoria-knowledge | conoscenza di dominio e terminologia |
| memoria-rules | provenance, merge, review, contratti LLM |
| memoria-sources | registry a quattro livelli e strategie |

Data root compatibile `P:\Comune\Me.Mo.Ri.a`, non obbligo architetturale.
Registry dichiarativo source of truth; separare ricerca live e parsing offline.

## Workflow sviluppo

Riprodurre gap e comportamento osservabile, definire write set minimo,
riusare componenti e launcher, test offline mirato e regressione se motivata.
Documentare solo touchpoint cambiati, verificare provenance e gate preview/apply,
ritornare al caso reale. Nessuna riscrittura estesa, niente nuovo connettore legacy.
Policy modelli canonica `model-routing-policy.md` v3.2; delega on demand.

## Safety

Corpus/segreti fuori Git; scritture reali solo autorizzate con audit/backup
pertinenti. No scraping aggressivo, no review simulata o merge/pubblicazione
impliciti. `no_results` non prova assenza storica. OCR e pCloud sospesi.
