---
name: memoria-roadmap-selector
description: Seleziona la priorita' corrente della roadmap dopo verifica del planner e dei gate del task.
---

# Selector source-first (aggiornato 2026-11-28)

1. Apri `memoria-bootstrap/docs/current-focus.md` + esegui
   `python memoria-bootstrap/planning/current-work-summary.py`.
2. Se il planner contiene lavoro `selected/in_progress`, confronta con il
   focus corrente e riprendi solo la slice coerente. T90a-T90c e T91a-T91c sono completati
   il 2026-11-28; T85-T89 restano storico e lacune documentali.
3. Per nuovo sviluppo, seleziona una milestone funzionale da un gap verificato
   nei componenti esistenti. Le fixture offline possono verificare il
   comportamento del launcher; non avviare altre analisi di schede come
   lavoro ordinario. Un test isolato fine a se stesso non chiude la slice.
4. Prima della selezione registra limiti di accesso a data root, fonti,
   query/attempt, decisioni e requisiti di consenso solo se pertinenti;
   non inventare esiti storici.
5. Output: ID, comportamento atteso, dipendenze, write set minimo, test mirato,
   metrica e stop condition. Crea l'envelope persistente all'avvio o su
   richiesta esplicita dell'utente, distinguendo selezione e implementazione.

T29-T84 sono storico; T41 OCR e T27/T28 pCloud sospesi.
La selezione non autorizza ricerche live, review o apply canonico.
