# Research delivery roadmap — consolidamento 2026-12-13

Priorità: documenti reali, claim con provenance, riconciliazione, review umana
e feedback. MVP T29-T33 chiuso; T41 OCR e T27/T28 pCloud sospesi.
Il solo obiettivo corrente è `../current-next-increment.md`. Nessun task è
selezionato automaticamente; nessun consenso deriva dalla roadmap.

| Workstream | Risultato atteso | Stato |
|---|---|---|
| R1 Istoreco | Passaggi, claim, review, feedback o rinvio motivato | Incremento review concluso; feedback residuo aperto |
| R2 corpus | 10 nuovi SourceDocument utili con retrieval verificato; tre famiglie indipendenti come target | Primo dossier testuale preparato da DOCX locale; provenienza e registrazione SourceDocument ancora aperte |
| R3 Purocielo | Cinque profili, dossier, lacune, review e feedback | Dossier preliminare su ottobre 1944 prodotto; fonti originali Galassi/Montevecchi e review restano aperte |
| R4 entità | Relazioni candidate persone/luoghi/eventi/formazioni/documenti | Dopo primi dossier, provenance e divergenze preservate |
| R5 workflow | Eliminare il gap dominante osservato su casi reali | Nessun nuovo framework preventivo |
| R6 governance | KPI per documento utile, claim revisionato e dossier | Misure osservate, nessuna riscrittura dello storico |

## Baseline verificata e riferimenti

R1: `r1-istoreco-human-review-20261213` completed/passed nel planner storico.
Run esterno `istoreco-r1-human-review-20261213`: `receipt-direzione-ospedale.json`
e `receipt-attivita-infermeria.json`, due `accept_candidate` con hash conformi
secondo l'operatore. Documento `bibliography:istoreco_cne:089fef101b4c282b1290`,
PDF p.13 (stampata 7), offset 44719–44937. Nessuna promozione, risoluzione di
identità o scrittura canonica; Gerolamo non equivale a Dino Andreoli. Data di
assunzione direzione e rapporto ospedale/infermeria aperti. Feedback o rinvio
motivato da registrare separatamente; non ripetere le review. Non riusare
implicitamente l'approvazione Istoreco scaduta/limitata.

R2a: ricognizione preliminare con CLI, catalogo `database/evidence.sqlite`
13.291.520 byte; intake 8 directory, processati 30; zero file al primo livello
non significa corpus vuoto. SourceDocument unici, duplicati, testo e review
per fonte: unknown. Partigiani d'Italia, documenti militari tedeschi, Ca' di
Malanca, Istoreco, Lemmes, dataset Storia e Memoria Bologna e dossier Andreoli/
Balboni già individuati per nome; non assumere contenuto, indipendenza o
registrazione. Dati riportati dall'operatore, non audit diretto del corpus.

R2/R3 sessione 2026-12-13: run e artifact esterni sono documentati in
`../current-next-increment.md` sotto «Esito verificabile della sessione».
Una copia hash-identica del DOCX locale è stata estratta in run isolato e
indicizzata in un dossier preliminare con cinque locator verificati; resta
`unreviewed`, non eleggibile a claim e con provenienza originaria ignota.
La discovery per Galassi ha trovato record Open Library e una scheda SBN
concordanti su autore, titolo e ISBN (SBN `IT\\ICCU\\RAV\\0327893`), senza
verifica del testo o della disponibilità. Internet Archive ha restituito zero
record per i due titoli esatti; Google Books ha risposto 429 e il consumer ha
fermato quel run. Il titolo Montevecchi resta senza copia identificata.
Nessun SourceDocument operativo, claim, decisione di review, feedback o
modifica canonica è stato creato. Prossimo: verificare accesso locale a Galassi,
poi definire eventuale query mirata per Montevecchi con consenso specifico.

R2b precedente: proposta offline 7 query, 3 fonti (memorie_locali, atlante_stragi,
storia_memoria_bo), 60 tentativi, 10 MiB, 10 candidati, 1800 s, zero retry.
Windows ha validato il piano a zero invocazioni AI/rete. Nessun enforcement
multi-fonte dimostrato e nessuna autorizzazione live. Il piano e i contratti
sono conservati nel commit `d596412` (link sotto); non sono runtime attivo.
G8 è rinviato: usare route supportate e gate esistenti; non aggirarli e non
imporre una campagna universale per iniziare R2/R3. PR #3 non integrata: preview
e gate negativo, nessun executor positivo dimostrato. Il gate precedente
ha dato falso positivo con tre test, non va usato come evidenza di completamento.

## Backlog misurato (non selezionato)

| Gap | Trattamento |
|---|---|
| G1 | Inventario SourceDocument unici/testo/duplicati/review: solo se necessario sul caso reale; verificare CLI esistente |
| G2 | Provider esplicito locale; pCloud sospeso, nessuna rete implicita |
| G3 | Startup precedente 185.648 input+output, 85.759 non cached in tre sessioni, zero worker; prima osservazione ~19.260 non cached; non attribuire causalità per componente. Sviluppo nativo Luna/low, costi da osservare solo su lavoro utile |
| G4 | Nessun LLM per operazioni deterministiche; CLI indipendente |
| G5 | Review R1 riconciliata nel planner storico; nessun secondo stato di esecuzione |
| G6 | PowerShell portabile già verificato; mantenere PATH temporaneo, non allentare sandbox |
| G7 | Staging selettivo; preservare log/segreti/corpus esterni |
| G8 | Budget trasversale, accesso/diritti e query territoriali; estendere solo quando necessario per una fonte concreta |

## Gate e metriche

Per rete/acquisizione rispettare il playbook `../playbooks/online-source-research-review.md`,
registry, strategie, diritto d'accesso, perimetro/limiti effettivi e consenso
specifico. Discovery, acquisizione, review e apply sono distinti; nessun risultato
generico diventa fatto. `no_results` non prova assenza. Run esterni, documenti
identificabili, claim unreviewed con provenance, decisione umana, preview
verificabile, niente apply implicito. Fixture non equivalgono a risultati reali.
Target del primo ciclo: 10 documenti utili, 3 famiglie indipendenti, 5 profili,
30 claim candidati, 15 decisioni umane, 5 feedback (2 con nuova evidenza),
zero promozioni non autorizzate. Target non sono quote da forzare. Baseline
unknown non equivale a zero. Misurare costo per risultato reale, non PR.

Lo storico integrale, inclusi i piani e la diagnostica AgentOps, resta in
Git: https://github.com/mfabbri/memoria-kb/tree/d59641208512d4e068c5e216a269a68ec68451cf/memoria-bootstrap. Le roadmap 00–02 sono storico tecnico.
