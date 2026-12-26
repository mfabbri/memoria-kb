# Research Control Plane — roadmap implementativa RCP-0–RCP-4

Stato: proposta documentale, non selezionata/eseguibile fino ad approvazione
e mandato tecnico esplicito. Baseline PR #28 7de9af54fd1a1166b44074b9b7025b843cabb5e0.
[Design](../research-control-plane-design.md) · [ADR](../adr-rcp-001.md) ·
[Certificazione](../research-control-plane-certification.md).

## Numerazione e governance

La roadmap tecnica conserva T167–T169; la roadmap attiva e obiettivo
Galassi registrano T170–T173 integrati con PR #28. T174–T177 sono proposti
come prossimi identificativi per i quattro incrementi dipendenti, non
ridenominano task preesistenti. RCP-0 e RCP-n.x sono attività logiche,
non ulteriori task selezionabili. Il planner storico non è dispatcher.
Verificare eventuali nuove assegnazioni prima della pubblicazione.
Non attivare il registro machine-readable o sostituire l'obiettivo R2/R3
con un mandato di sviluppo implicito. Dopo approvazione, una sola
autorizzazione di prodotto può delimitare l'obiettivo; le unità dipendenti
rispettano developer-playbook (branch/worktree esclusivo, preflight,
AgentOps start/checkpoint/close prima di staging, PR, integrazione e
certificazione SHA integrato prima del successore). No deroga per comprimere
tutti gli incrementi dipendenti in una PR; numero di PR dipende dal confine
effettivo e dalle regole vigenti. Nessuna micro-approvazione per operazioni
interne già autorizzate; niente merge o pubblicazione impliciti.
L'host deve verificare il candidato e il runtime, non simulare receipt.

## Sequenza e effort

| RCP | ID proposto | Dipendenza | Stima ore agente (indicativa) |
|---|---|---|---|
| RCP-0 Architecture baseline | documentale | PR28 | 0,5–1 |
| RCP-1 Research State | T174 | RCP-0 approvato + mandato | 2–4 |
| RCP-2 Research Orchestration | T175 | T174 integrato/certificato | 3–6 |
| RCP-3 Scientific Integration | T176 | T175 integrato/certificato | 2–4 |
| RCP-4 Certification | T177 | T176 integrato/certificato | 3–6 |

Stima 10,5–21 ore agente / 2–3 giorni come obiettivo, non impegno; 11–17
giornate/persona di effort convenzionale, 22–32 per estensione complessiva
(inclusiva); incertezza sui gate, regressioni, accesso operativo.

### RCP-0 — Architecture baseline
- RCP-0.1 Design persistito; 0.2 ADR proposto per approvazione; 0.3 roadmap
  e mapping T174–177; 0.4 matrice P1–P9/AC01–15.
- Deliverable: soli documenti, link interni, baseline e limiti. Gate:
  review esplicita, nessun codice o nuovo consenso. La proposta non dichiara
  le attività completate né seleziona il prossimo task.

### T174 — Research State (RCP-1; proposto)
- 1.1 Mandato persistito/revisionabile P2; 1.2 budget cumulativo atomico P2/P8;
  1.3 workspace ID stabile P7/P9; 1.4 piste/azioni/checkpoint P1/P3;
  1.5 preflight/recovery P7/P9; 1.6 adozione legacy verificata P7/P8.
- Componenti: bibliographic_discovery, campaign_recovery, workspace_resolver,
  schema additivo e binding; T169 integrity/backup.
- Deliverable: state + transazioni + audit, API read/preview e compatibilità.
- DoD: due processi condividono il limite, replay e crash non rinnovano
  budget; ledger legacy originali conservati, nessun dispatch parallelo;
  stessa campagna su due workspace; file assente non viene ricreato.
  AC02,03,11,12,14 su fixture. Stop su integrità/costo non verificabile.

### T175 — Research Orchestration (RCP-2; proposto)
- 2.1 macchina a stati P1/P3; 2.2 planner P3/P8; 2.3 capability resolver P4;
  2.4 dispatcher P1/P4; 2.5 blocker tipizzati P3/P9; 2.6 loop multi-incremento P1/P3.
- Riuso feedback_search_plan/outcome, bibliography router, runner/cost/guard.
- Deliverable: almeno un ciclo multi-azione deterministico su fixture,
  esito, checkpoint, dedup e stop separati da semantica LLM.
- DoD: tre incrementi utili disponibili senza prompt intermedi; fonte fallita
  non arresta altre piste; review pendente non arresta offline; budget finito
  blocca rete soltanto; AC04,06,09,10. Nessun fallback opaco.

### T176 — Scientific Integration (RCP-3; proposto)
- 3.1 discovery multi-connettore P4/P8; 3.2 risorse dinamiche policy-bound P2/P4;
  3.3 document lifecycle P5; 3.4 retrieval memoria P5/P6; 3.5 context/LLM P6/P7;
  3.6 CLI research e bootstrap minimale P1/P6/P7.
- Riuso corpus T170–T173, T167/T168, documents register/process,
  research_import, source_consultation, bibliography campaign-run.
- Deliverable: adapter sottili e CLI, contratti JSON, gate espliciti.
- DoD: query/URL nuovi secondo policy, nuovi sidecar genuini e OCR se
  autorizzato; bridge hash-bound e retrieval senza claim promossi;
  context paginato/delta, rifiuto proposta obsoleta. AC01,05,07,08,13.
  Aggiornamento policy/playbook solo se review approvata; se URL non
  autorizzabile mantenere pista, non allargare policy. T41 resta sospeso.

### T177 — End-to-End Certification (RCP-4; proposto)
- 4.1 regressioni; 4.2 concorrenza/replay/recovery; 4.3 vertical slice
  Purocielo–Tozzi; 4.4 ripresa sessione; 4.5 due LLM; 4.6 benchmark token;
  4.7 review/certificazione indipendente.
- Dipendenze T174–176 integrate e testate su SHA esatto. Test offline
  positivi/negativi prima di prova reale; dati reali mai fixture.
- DoD: AC01–15 obbligatori, zero violazioni sicurezza, report distinto
  esito scientifico, limite e prossimo passo; target token misurato oppure
  esplicito non raggiunto/non verificato (gate performance non PASS).
  Nessuna certificazione su fixture spacciata per scoperta storica.
  R23/R24: solo budget residuo verificato e consenso operativo preesistente
  valido; senza accesso non simulare, separare certificazione tecnica e
  operativa. Dopo prova e review, allineare AGENTS/playbook al comportamento
  effettivamente disponibile, con gate protetti e review umana.

## Fuori scope
Riscrittura AgentOps/Evidence Store, refactor generali, nuova golden run,
nuovi connettori/OCR non necessari, provider LLM diretti obbligatori,
sandbox/credential helper/Git config, claim canonici, nuova autorizzazione
scientifica. Il ritorno alla ricerca R2/R3 è l'obiettivo, non un nuovo
programma permanente di sviluppo.
