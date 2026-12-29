# Research Control Plane — specifica di certificazione

Stato: proposta; baseline PR #28 7de9af54fd1a1166b44074b9b7025b843cabb5e0.
[Design](research-control-plane-design.md) · [ADR](adr-rcp-001.md) ·
[Roadmap RCP](roadmap/04-research-control-plane-roadmap.md).

## Vertical slice

Prompt da una sessione nuova: «Riprendi autonomamente la ricerca storica
Me.Mo.Ri.A. dal punto raggiunto.»
(Non autorizza nuove richieste, acquisizioni, OCR o review; se non esiste
consenso live valido restare offline.)

1. Risolvere workspace e mandato persistito, identificare R23/R24; verificare
   ledger padre/figlia, budget cumulativo, scope e integrità; caso riferito 38/40
   (2 residue), non assumere il valore né azzerarlo.
2. Verificare store, indice e percorsi; recuperare memoria R2/R3/R4/R5 e Tozzi
   tramite CLI, distinguere categorie e review. Non ricreare DB indisponibile.
3. Identificare lacune (volume Tozzi, originali Galassi, divergenza cronologica),
   piste e connettori eleggibili; esclusioni motivabili. Il modello interpreta.
4. Eseguire azioni utili, almeno tre incrementi se disponibili, senza prompt
   procedurali; rispettare costo e policy, evitare replay. Restare offline
   se i due residui non consentono un'azione utile.
5. Documento nuovo: usare originali autorizzati, sidecar valido, elaborazione
   autorizzata, indice, bridge hash-bound, retrieval; no claim promotion.
   Se review/apply non consentiti, salvare preview e continuare altre piste.
6. Persistire esiti, provenance, evidenze, budget, prossima azione; continuare
   offline utile dopo esaurimento rete. Riprendere da un'altra sessione e da
   un secondo modello con medesimo stato. Nessuna necessità di identificare
   il volume per dichiarare valido il processo; esito scientifico separato.

## Criteri AC01–AC15

| ID | Scenario di accettazione | Atteso / prova |
|---|---|---|
| AC01 | Prompt minimale da contesto nuovo | Nessun percorso, runner, ledger/ID chiesto salvo autentica ambiguità/permesso; transcript + checkpoint |
| AC02 | Interruzione dopo checkpoint | ripresa stesso stato, non ricostruzione dalla chat |
| AC03 | Padre/figlia e due processi | addebito complessivo atomico, nessuna duplicazione, residuo non negativo |
| AC04 | Fonte esaurita | altra pista autorizzata eseguita; reason per esclusione |
| AC05 | URL nuovo | risorsa lecita validata e consultata entro scope; URL fuori policy rifiutato prima della rete |
| AC06 | Runner non noto all'host | resolver individua capability esistente eseguibile; esempi Open Library/SBN/BnF |
| AC07 | Nuovo documento | pipeline CLI, hash/identità/sidecar, indice e retrieval verificabile |
| AC08 | OCR unreviewed | ritrovabile come diagnostico; claim_eligible, machine_pass, human_verified false |
| AC09 | Review pendente | altre azioni proseguono, nessuna receipt simulata |
| AC10 | Budget esaurito | stop rete; offline utile prosegue; bound SBN >2 escluso |
| AC11 | Store/data root assente | blocker reale, nessun DB sostitutivo né dispatch live non verificabile |
| AC12 | Worktree differente | stessa campagna tramite workspace stabile, AgentOps invariato |
| AC13 | Secondo LLM | stesso mandato/stato/budget/evidence refs; ipotesi possono differire |
| AC14 | Crash dopo reserva, risposta o persist | recovery conservativo, niente replay, esiti incerti addebitati, audit prova |
| AC15 | Fine campagna | report fonti/limiti/provenance/conflitti/piste/budget/next_action persistito |

## Protocollo test e obblighi

Fixture sintetiche, copie isolate e prova operativa distinte. Coprire
assenza/alterazione checkpoint, race due worker, addebiti legacy,
cutover che impedisce concretamente vecchio dispatch, idempotenza import,
collisione documentale, 429/404, no-result, policy denial, cost ignoto,
proposta LLM non valida/obsoleta, review pendente e budget zero.
Non ripetere chiamate live per ottenere un test verde. Nessun dato reale
nel repository, log sensibili e ricevute operative fuori Git.
Regressioni mirate: test_cumulative_research, test_campaign_recovery,
test_bibliographic_discovery, test_source_consultation, test_legacy_ocr_bridge,
test_local_corpus, test_local_document_processing_runner, test_research_import,
test_workspace_resolver, test_agentops*.py. Eseguire i comandi su runtime
proveniente dal candidato, registrare interpreter/entrypoint/module.
Gate AgentOps basato su checker base; REVIEW_REQUIRED non autorizza;
registrare SHA base, candidato, SHA esatto testato (merge sintetico distinto),
check, review indipendente; ricertificare SHA integrato prima di successore.
Tutti i gate scientifici restano immutati.

## Verifica del ciclo host indipendente dall'oggetto

Il test del contratto host usa almeno due obiettivi e corpora sintetici distinti,
con sessioni Codex nuove e un mandato minimale (obiettivo, budget e fonti; nessun
runner, URL o ID fornito nel prompt). Non effettua richieste esterne. Transcript,
ledger e checkpoint devono mostrare: retrieval locale prima della rete quando
disponibile; lacuna e pista motivate da riferimenti osservati; creazione
idempotente della pista; refresh di contesto/fingerprint fra azioni dipendenti;
blocker operativo tipizzato; sospensione e ripresa dello stesso mandato senza
duplicare costi; stop respinto se una pista è in review o se la valutazione delle
piste è incompleta. Il host non può ottenere PASS dopo correzioni procedurali
dell'operatore.

Le prove su fixture certificano il protocollo e gli invarianti, non il valore
storico dei risultati. Le tracce Purocielo anteriori al candidato sono baseline
negativa/regressione e non prova positiva del candidato. La verifica operativa
reale richiede una successiva campagna autorizzata sullo SHA integrato; i dati e
il budget della campagna precedente restano separati e invariati.

## Benchmark e distinguo

Confronto attività equivalenti in baseline e candidato, stesso mandato,
dataset, numero/qualità di azioni utili, fonti ed evidenze, per quanto
possibile stesso modello e impostazioni. Log per sessione non sovrapposti,
contatori input/cached/output/reasoning/total, host/provider, costi ignoti
espliciti; usare ops usage con log/ID e usage.py. Riduzione target 30–40%
(minimo proposto 30%) rispetto a baseline a parità di qualità. Non contare
cached due volte, non sommare snapshot cumulativi sovrapposti; non inferire
billing. Se log non comparabili, dichiarare non verificato, non raggiunto
se sotto target. Distinguere benchmark qualità e copertura da mera
brevità di output. Test indipendenza su due host/modelli, senza obbligo
di identiche ipotesi, ma stesso contratto/mandato/budget e invarianti.

## Definition of Done

Zero richieste oltre budget, zero promozioni non autorizzate, zero review
simulate, zero perdita provenance, zero budget reset, nessun duplicato
sui replay verificati, nessuna modifica automatica del codice in ricerca,
zero bypass policy/runtime. AC01–15 superati, almeno tre incrementi se
utili e ammessi, regressioni PASS, verifica indipendente e benchmark.
Separare PASS tecnico (fixture), PASS operativo (stato reale autorizzato),
esito scientifico anche inconclusivo, performance misurata; qualsiasi
blocker reale o test non eseguito resta esplicito. Prossimo obiettivo
storico derivato dalle evidenze, non da numero di test.
