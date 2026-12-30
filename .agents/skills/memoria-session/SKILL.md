---
name: memoria-session
description: Gestisce checkpoint e chiusura protetta.
---

# memoria-session

Per «Riprendiamo Me.Mo.Ri.A.» usa ops status e ops session resume senza ID.
La CLI riusa la sessione pertinente o crea una sessione collegata all'ultimo
checkpoint chiuso. Senza checkpoint parte dalla roadmap. Riporta ID, origine,
evidenze, decisioni, dipendenze e prossimo passo. Se lo stato non è accessibile
segnala il problema di accesso. Con più sessioni vive usa l'ID esplicito.
Per Salva un checkpoint usa session checkpoint con summary strutturata fornita
dall'host. Per Chiudi la sessione usa checkpoint e close con lo stesso ID e
summary, poi verifica status. Non autorizzare documenti sporchi. Conserva le
proposte non consolidate.

Prima di chiudere esegui `memoria database snapshot --destination <cartella>`, con la
cartella indicata dall'operatore fuori da pCloud, e riporta l'esito. Senza cartella
nota chiedila; un `NO-GO` va riferito e non autorizza altri rimedi.
