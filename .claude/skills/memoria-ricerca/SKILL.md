---
name: memoria-ricerca
description: Conduce o riprende una campagna di ricerca storica Me.Mo.Ri.A con il Research Control Plane, entro mandato e budget. Usala per «Prosegui la ricerca storica», «Budget N richieste», nuove piste o consultazione di fonti.
effort: medium
---

# memoria-ricerca

Contratto unico: `memoria-bootstrap/docs/playbooks/online-source-research-review.md`.
È lungo circa 107 KB: trova i titoli con Grep `^##` e leggi solo le sezioni utili.

| Serve | Sezione |
|---|---|
| Sempre, all'avvio | «Percorso ordinario con RCP e host LLM» |
| Sempre, prima di usare la rete | «Mandato di ricerca e budget» |
| Scelta delle piste e delle azioni | «Ciclo RCP con Codex host» (l'host sei tu) |
| Corpus locale | «Discovery locale obbligatoria» |
| Ledger danneggiato o incoerente | «Recovery offline del ledger di campagna» |

Le sezioni con una data nel titolo sono storico o istruzioni di singoli comandi:
aprile solo se usi quel comando.

1. Leggi la prima sezione di `memoria-bootstrap/docs/current-next-increment.md`,
   compreso ciò che dice sulla prontezza live.
2. Senza un mandato di Marco con budget esplicito resta offline. Il budget si
   ricava dalle sue parole, mai da roadmap, playbook o campagne precedenti.
3. Usa solo la CLI `./memoria.ps1`. Niente SQL, accesso diretto ai database o
   ricerca web nativa al posto del motore.
4. Per ogni valutazione usa il contesto e il digest appena restituiti. `STALE` e
   `BLOCKED` richiedono di rileggere lo stato, non di ripetere la richiesta.
5. Esegui un'azione alla volta sullo stesso ledger, mai due in parallelo.
6. Riporta evidenze, limiti, budget usato e residuo, piste aperte. Una lista di
   risultati non prova un fatto e nessuna review va simulata.
