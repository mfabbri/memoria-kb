---
name: memoria-planner
description: Gestisci il planner persistente all'avvio/chiusura di una slice, con backup, validazione e conservazione delle note storiche.
---

# Planner persistente

## Lettura e selezione

- Usa `python memoria-bootstrap/planning/current-work-summary.py` per la lettura
  quotidiana. Apri il JSON completo **solo quando devi aggiornarlo** oppure
  verificare una nota specifica: contiene molte sessioni storiche.
- Se stato `selected/in_progress`, valida dipendenze e stop condition;
  altrimenti seleziona una slice dalla priorita' corrente di
  `docs/current-focus.md` e della roadmap tecnica. T90a-T90c e T91a-T91c sono completati
  al 2026-11-28; non selezionarli di nuovo senza regressione.
- Non inferire la chiusura da `status`: controlla test e artefatti.
- Registra increment, roadmap_basis, routing v3.2, scope, out_of_scope, files,
  test, stop condition e next_action all'avvio o su richiesta esplicita
  dell'utente. Una selezione richiesta ma non implementata resta `selected`
  con verifica `pending`.

## Scrittura sicura

1. Preserva `current-work.json` e le note pregresse: prima crea backup byte-exact
   fuori da Git o in cartella ignorata. Mai rigenerare il planner dalla summary.
2. Su Windows PowerShell 5.1 imposta `$ErrorActionPreference = 'Stop'` e verifica
   parsing e forma prima di qualsiasi write (non usare `-AsHashtable`).
3. Serializza in un temporaneo, riparsalo e valida lo schema JSON, routing e
   campi prima di sostituire in modo controllato il file corrente.
4. Non cancellare `session_notes` o record routing preesistenti. Aggiungi una
   sola nota breve con evidenze/paths, non lunghe trascrizioni di sessione.
5. Dopo la sostituzione esegui
   `memoria-bootstrap/planning/validate-codex-model-routing.py` con `jsonschema`
   installato. Se la validazione è skipped, non considerarla riuscita.
6. Controlla il diff del planner dopo la sostituzione: devono cambiare solo
   campi della slice corrente e la nuova nota. Mantieni indentazione e
   codifica esistenti; se la riserializzazione riformatta lo storico, riparti
   dal backup byte-exact e applica una patch più circoscritta.

## Chiusura

- `completed` + `recalculate` se il gate è passato;
- `in_progress` + `resume` per un task non concluso ma valido;
- `blocked` + `review`/`recalculate` con blocker verificabile;
- `superseded` + `recalculate` solo con decisione aggiornata esplicita.

Non aprire automaticamente il task successivo a fine sessione. Una richiesta
esplicita dell'utente puo' selezionare la prossima slice. Non creare task di
solo hardening; lo storico T84 resta immutato.
