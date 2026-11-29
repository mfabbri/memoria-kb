# Codex context budget — euristiche v3.2

**Obiettivo: costo totale per ciclo storico completato**, non il minor numero
di token in una singola risposta. Non imporre quote arbitrarie di file/tokens.

1. Avvio: `AGENTS.md`, focus e summary planner (non JSON storico).
2. Ricerca: `rg --files`, `rg -n 'simbolo|heading'` e righe pertinenti; no dump.
3. Solo se cambia comportamento: modulo target + contratto + test prossimo.
4. Solo se necessario: playbook verticale specifico. Non aprire OCR, roadmap
   da 160 KB, decision log intero o 12 MB di planner per un task ordinario.
5. Delega una sola review indipendente per rischio; no parallelismo rituale.
6. Stop al rework: se due iterazioni non aumentano evidenza o non sbloccano
   il caso, documenta blocker; non generare il terzo micro-test automaticamente.
7. Checkpoint prima di compaction: obiettivo, artifact, decisioni, file, test,
   stato. Le evidenze restano persistenti fuori dal contesto del modello.
8. Misura su task omogenei: input/cached/output/reasoning se disponibili,
   retry, subagent, tempo e gate superati. Non assumere riduzioni percentuali.

Codex `/model` non implica accesso all'API con lo stesso slug; non confondere
prompt cache API e cache client. Vedi `../model-routing-policy.md`.

## Discovery bibliografica — specifica T93-T100, non implementata

API/parser deterministici, cache persistente e deduplica precedono il ranking.
Usare metadati compatti; niente invio di interi documenti nella discovery.
Ranking iniziale senza LLM; eventuale top-K semantico richiede budget esplicito
e modelli effettivamente disponibili, senza eccezioni alla policy v3.2.
Il pilota progettato ha budget LLM zero. Budget globali includono richieste,
retry, probe, redirect, byte e deadline; checkpoint non azzera il consumo.
Conservare metriche cache hit, candidati unici, documenti utili, token e costi
osservati; dati mancanti restano unavailable. Nessun risparmio stimato senza
misure comparabili. Cursori ciclici, plateau e budget esauriti arrestano la
ricerca. Contratti in `../digital-library-discovery-design.md`.
