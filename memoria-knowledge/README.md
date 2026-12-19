# memoria-knowledge

Base di conoscenza storica e metodologica per Me.Mo.Ri.A.

Qui vivono glossari, ontologie, criteri storiografici, modelli di estrazione e linee guida di revisione. Non contiene documenti grezzi del dataset.

## Ownership post-migrazione

Residui knowledge prima collocati in `memoria-engine/ricerche` sono classificati
per migrazione controllata verso questo repository:

- luoghi operativi e alias: `places/`;
- glossari militari: `glossary/military/`.

La classificazione T9 e' documentata in
`memoria-bootstrap/docs/knowledge-residuals-classification.md`. La migrazione
minima T10 ha portato qui i seed versionabili; la rimozione dei fallback legacy
in `memoria-engine/ricerche` resta in un incremento dedicato.

## Note tecniche

- [Trasporto HTTP/TLS e diagnosi Google Books](engineering/http-tls-transport.md)
