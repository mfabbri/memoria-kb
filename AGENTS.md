# AGENTS.md — Me.Mo.Ri.A (source-first, 2026-12-12)

## Contratto storico (sempre)

`fonti -> documenti identificabili -> EvidenceClaim -> riconciliazione ->
revisione umana -> feedback -> nuova ricerca`. Un `SourceResult` generico
non prova fatti. Ogni claim conserva `source_document_id`, provenance, metodo,
confidence e review status; un claim non revisionato non e' verificato.
Conflitti e alias non si risolvono per somiglianza di nome. Mai scrivere
profili canonici, accettare claim, simulare una decisione dello storico o
pubblicare senza i gate espliciti del dominio.

Dati reali, segreti, corpus OCR e run pesanti restano fuori da Git. Registry
fonte di verita': `memoria-sources/registry/camalanca_fonti.yaml`, con
`source_profiles`, `source_strategies`, `source_result_logic`,
`source_detail_logic`. Solo dettaglio/documento identificabile puo' diventare
`SourceDocument` e produrre claim candidati. Per operazioni di prodotto usare
il launcher installato `memoria`, non chiamate Python interne.

## Priorita' e selezione

Per task puntuali leggere solo target e contratti necessari. Per roadmap leggere
`memoria-bootstrap/docs/current-focus.md` (blocco vigente) e l'output breve di
`python memoria-bootstrap/planning/current-work-summary.py`.
Default Research Mode: domanda storica, fonti e documenti reali, claim, confronto,
review e feedback. Sviluppo solo su richiesta tecnica o gap verificato del
launcher, con write set minimo, test, stop e ritorno al caso reale.
Se selected/in_progress verificare coerenza con focus; completed/recalculate
non e' autorizzazione ad aprire una micro-feature. Proporre prossimo candidato
R1-R6 da roadmap di prodotto; se manca review/data root dichiarare blocker,
non sostituire il risultato storico con fixture. Non aprire task successivi
automaticamente. Planner scritto solo all'avvio o chiusura effettivi.
T29-T33 completati; T41 OCR e T27/T28 pCloud sospesi; non riaprire storico.

## Autorizzazioni

Per dati reali/run online usare
`memoria-bootstrap/docs/playbooks/online-source-research-review.md`; chiedere
consenso esplicito per fonte, query/attempt, operazioni, limiti e stop. Un piano
bounded puo' essere approvato anticipatamente se i gate runtime lo permettono;
non aggirare gate piu' restrittivi. Nessuna ricerca autonoma non autorizzata.
Eccezione utente 2026-11-29: per T94-T97 e discovery bibliografica sono consentite
ricerche live API pubbliche con fonte/query/budget espliciti nel piano, senza
nuova conferma per ogni query. Conservare ledger/cache/report esterni e rispettare
termini/rate limit/stop. Non estendere a download ristretti, identita', claim o
pubblicazione. Preview non e' review; acquisizione non e' validazione storica.

## Codex: modelli e contesto

Policy v3.2: `memoria-bootstrap/docs/model-routing-policy.md`. Default Sol/medium
per lavori sostanziali; Luna/low per meccanici; Astra per trade-off complessi.
Usare CLI/script per operazioni deterministiche; verificare `/model`, registrare
route reale/fallback. Delega solo indipendente; skill on-demand e output brevi.
Non aprire planner/roadmap integrali o run ZIP per avvio normale. Per sessioni
sostanziali: `$memoria-session`. Niente risparmi token senza misure comparabili.

## Chiusura

Riporta documento/candidato/review/feedback ottenuto o blocker specifico;
se sviluppo, comportamento launcher, test e ritorno al caso. File cambiati,
provenance, confini autorizzazione, limiti e prossimo candidato non selezionato.
