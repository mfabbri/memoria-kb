# ADR-RCP-001 — Persistent Research Orchestration

## Stato
Proposta (2026-12-26), in attesa di review e decisione esplicita. Il merge
documentale non equivale a certificazione di codice né a nuovo mandato live.

## Contesto
Baseline PR #28, 7de9af54fd1a1166b44074b9b7025b843cabb5e0.
Le capacità CLI esistono, ma AGENTS e playbook assegnano all'host intero
coordinamento scientifico. R23 (4/40, exact URL esauriti), R24 (34/36, totale
38/40 riportato), OCR Tozzi recuperato via workflow nativo, runtime e store
non verificati nell'ultima ripresa sono i casi motivanti. Vedi Solution Design.
Non confondere mancanza di coordinamento con indisponibilità locale o policy.

## Decisione proposta
Research Control Plane persistente nello stesso motore Python/CLI, SQLite
fuori Git, modello LLM intercambiabile. Mandato cumulativo, lifecycle,
planner, resolver e dispatcher riusano runner e gate già certificati;
contesto selettivo; checkpoint scientifico non dipendente dal worktree.
Separare AgentOps (sviluppo) da ricerca, Evidence Store da research state.
Nessuna promozione dei claim, modifica canonica o widening della policy.
Adottare i ledger legacy solo dopo riconciliazione e prevenzione verificabile
del dispatch parallelo legacy. Un solo obiettivo di prodotto con incremento
dipendente integrato e verificato secondo developer-playbook; non è una
deroga alle sessioni/branch, ai test protetti o al consenso.

## Alternative

| Alternativa | Esito |
|---|---|
| Più prompt/playbook | scartata: mantiene dipendenza host e token |
| Estendere AgentOps come orchestratore scientifico | scartata: confonde governance e ricerca |
| Framework agentico esterno | differita: aumenta dipendenze prima dei contratti |
| Riscrittura motore/store | scartata: costo e regressioni senza evidenza |
| RCP integrato nella CLI | raccomandata: riuso e controllo deterministico |

## Conseguenze
Benefici: continuità tra modelli, budget cumulativo, meno token procedurali,
azioni idempotenti e limitate per mandato, blocker isolati. Rischi:
duplicazione di funzioni (adapter sottili); doppio addebito/legacy replay
(transazione e cutover verificabili); allargamento URL (policy invarianti);
OCR impropriamente promosso (gate invariati); overengineering (monolite
modulare, slice stretta); ambiente non accessibile (preflight fail-closed);
contesto troppo ridotto (retrieval degli originali e misurazione di qualità).
Prima slice assistita con LLM esterno, non servizio unattended. Compatibilità
additiva e regressioni obbligatorie; non si promette risoluzione di una
questione storica né intervento su sandbox/credenziali.

## Repository coinvolti
mfabbri/memoria-kb; memoria-bootstrap (contratti), memoria-engine (implementazione
futura), memoria-sources (policy preservate). Nessun cambiamento applicativo
nella PR documentale. Dati/ledger/corpus restano fuori Git.

## Collegamenti
- [Solution Design](research-control-plane-design.md)
- [Roadmap](roadmap/04-research-control-plane-roadmap.md)
- [Certificazione](research-control-plane-certification.md)
- [Developer playbook](developer-playbook.md)
