# Inventario iniziale delle fonti e capability matrix

Aggiornamento operativo 2026-11-29: Internet Archive e' ora registrato come
fonte bibliografica. Le quattro ricerche exact-title del campione T100 sono
riuscite, con `numFound=0` ciascuna; nessun item metadata reale e' stato letto.
Il parser dei file lead e' verificato su fixture. La matrice sottostante
conserva la proposta iniziale, corretta da questo aggiornamento.

Aggiornamento operativo 2026-11-29: Google Books ora e' registrato come
seconda fonte bibliografica e testato su fixture. La documentazione ufficiale
consente `volumes.list` per dati pubblici senza autenticazione; nel run reale
del campione T100 tutte le cinque richieste hanno ricevuto HTTP 429. Nessun
volume e' stato collegato e nessun testo e' stato verificato. La riga Google
Books della matrice sottostante conserva l'assessment iniziale, corretto da
questo aggiornamento; non indica una chiave API come requisito dimostrato.

Aggiornamento operativo 2026-11-29: ricerca Open Library verificata dal
launcher sulla query autorizzata `Resistenza Romagna`: 42 record in due
pagine/richieste; resume senza ripetizione. Registry a quattro livelli aggiunto.
Run esterno `t94-t97-openlibrary-20261129-v2`. Asset e testo integrale restano
ACCESS_UNVERIFIED; nessuna acquisizione. La matrice seguente conserva
l'assessment documentale iniziale, precedente al probe di ricerca.

Assessment documentale: 2026-11-29. Nessuna query storica, probe API con
credenziali o acquisizione eseguita. `VERIFIED/doc` significa documentazione
pubblica ufficiale consultata; probe runtime `NOT_RUN` per tutte le righe.
`DEFERRED` significa non verificato in questa sessione, non API inesistente.
`UNSUPPORTED` vale solo per la capacità specificata; `BLOCKED_EXTERNAL` richiede
un ostacolo operativo effettivamente riscontrato, qui non assegnato.
Tutte le integrazioni sono progettate, nessuna nuova fonte attivata nel registry.

| Fonte seed | Assessment / ricerca e paginazione | Metadati e standard | Asset/testo/diritti/auth/limiti | Esito proposto |
|---|---|---|---|---|
| Internet Archive | VERIFIED/doc Advanced Search; runtime 4/4 query esatte completate, `numFound=0` | JSON item e file list [IA] | Metadata item su fixture; accesso/download e diritti da verificare per asset; User-Agent identificativo [IA-B] | Adapter registrato, nessun item del campione trovato |
| Open Library | VERIFIED/doc Search API, page/limit e offset | Opera/edizione, identificativi [OL] | Availability dichiarata non prova download; diritti e rate policy da completare | Primo connettore bibliografico candidato |
| Google Books | VERIFIED/doc ricerca e paginazione; runtime 5/5 HTTP 429 nel campione T100 | Volume JSON [GB] | Dati pubblici senza autenticazione documentata; preview/full-view e download separati [GB-V]; quote/licenze da verificare | Adapter registrato, provider indisponibile nel primo run |
| HathiTrust | VERIFIED/doc lookup per identificativo; keyword search UNSUPPORTED in Bibliographic API | JSON; full response MARC-XML; OAI per harvest [HT] | Diritti/volume in risposta; condizioni terze parti e accesso territoriale da verificare; non promettere testo | Resolver successivo, non keyword search federata |
| Europeana | VERIFIED/doc ricerca paginata [EU-S] | Record aggregati, asset degli istituti | API key, distinzione personale/progetto [EU]; download e diritti per istituto/asset, quote da verificare | Opzionale dopo gestione credenziali |
| WorldCat | VERIFIED/doc Search API | Identificativi e localizzazioni [WC] | Due abbonamenti istituzionali richiesti; accesso locale non verificato | DEFERRED, escluso dalle dipendenze obbligatorie |
| Internet Culturale — <https://www.internetculturale.it/> | DEFERRED | API/OAI/SRU/IIIF non attestati qui | Raggiungibilità, paginazione, formati, testo, licenze, auth e limiti da verificare | Assessment nazionale prima del connettore |
| OPAC SBN — <https://opac.sbn.it/> | VERIFIED/doc e runtime Z39.50 su porta 2100 | `nopac`, UNIMARC/MARC21/SUTRS [SBN-Z]; due query Z39.50: 0 record titolo variante completo, 37 titolo corto | Due ricerche web autorizzate dei due titoli Istoreco: nessun risultato per quelle query; letto un solo record Z39.50 Einaudi 2006 non pertinente, 36 non esaminati | Possibile fonte per descrizione d'edizione; connettore non promesso, nessuna collazione Istoreco attestata |
| Istituto nazionale Ferruccio Parri | VERIFIED/doc portali e raccolte [PAR]; API/paginazione DEFERRED | Aggregatore di progetti distinti | Diritti e protocolli per singolo portale | Non duplicare holdings come fonti indipendenti |
| Stampa clandestina 1943-1945 | VERIFIED/doc ricerca alfabetica/avanzata [SC]; API DEFERRED | Schede bibliografiche e storiche | Formati, testo scaricabile, licenze e limiti non verificati | Corsia periodici, esclusa dal target monografie |
| ANPI e raccolte territoriali | DEFERRED, seed senza singolo endpoint | Inventariare per istituto/raccolta | Tutte le capacità da verificare | Nessun connettore generico «ANPI» |
| OpenParri — <https://openparri.istitutoparri.eu/> | DEFERRED | Non attribuire protocolli dal nome/piattaforma | Tutte le capacità da verificare | Priorità assessment territoriale |
| Istituto storico Parri di Bologna | DEFERRED, endpoint da identificare | Distinto dal nazionale e da OpenParri | Tutte le capacità da verificare | Nessuna equivalenza automatica |
| ISREC Ravenna — <https://www.istoricora.it/> | DEFERRED | API/standard non attestati | Tutte le capacità da verificare | Priorità territoriale |
| Istituto storico Forlì-Cesena — <https://istorecofc.it/> | DEFERRED | API/standard non attestati | Tutte le capacità da verificare | Priorità territoriale |
| ScopriRete | VERIFIED/doc guida e servizi [SR]; API/paginazione DEFERRED | Catalogo di rete | Servizi digitali e prestito non provano download libero | Collegare holdings senza confonderli con asset aperti |
| Biblioteca Manfrediana di Faenza | DEFERRED, endpoint da identificare | Possibile sovrapposizione con rete da verificare | Tutte le capacità da verificare | Conservare istituto detentore |
| Biblioteca Digitale Reggiana | DEFERRED, endpoint da identificare | API/standard non attestati | Tutte le capacità da verificare | Assessment locale |
| Modena Storie Digitali — <https://www.modenastoriedigitali.it/> | DEFERRED | API/standard non attestati | Tutte le capacità da verificare | Assessment locale |
| Biblioteca Assemblea legislativa Emilia-Romagna | DEFERRED, endpoint da identificare | API/standard non attestati | Tutte le capacità da verificare | Assessment locale |
| Fondo CUMER | DEFERRED, fondo senza endpoint attestato | Istituto conservatore/segnature da identificare | Accesso digitale non dimostrato | Collection target, non provider inventato |
| Fondi 28ª e 36ª Brigata Garibaldi | DEFERRED, fondi senza endpoint attestato | Distinguere produttore, conservatore, unità | Accesso digitale non dimostrato | Collection target, non connettori nominali |

Le righe DEFERRED preservano i seed dell'utente; i loro URL non sono attestazioni
di raggiungibilità. L'assenza di API documentata in questa sessione non autorizza
scraping. Prima dell'implementazione compilare per singola capability: endpoint,
versione, evidenza ufficiale datata, auth, quota, termini, campi/filtri/cursor,
formati, text availability, esito probe autorizzato e fixture sintetica.
Servizi esterni indisponibili non bloccano il gate offline dell'incremento.

## Evidenze ufficiali consultate

- [IA — Metadata API Read](https://archive.org/developers/md-read.html).
- [IA-B — Bots, LLMs, and Automated Access](https://archive.org/developers/bots.html).
- [OL — Search API](https://openlibrary.org/dev/docs/api/search).
- [GB — Using the Books API](https://developers.google.com/books/docs/v1/using).
- [GB-V — Volume resource](https://developers.google.com/books/docs/v1/reference/volumes).
- [HT — Bibliographic API](https://www.hathitrust.org/member-libraries/resources-for-librarians/data-resources/bibliographic-api/).
- [EU — Accessing the APIs](https://europeana.atlassian.net/wiki/spaces/EF/pages/2462351393/Accessing+the+APIs).
- [EU-S — Search API documentation](https://europeana.atlassian.net/wiki/spaces/EF/pages/2385739812).
- [WC — WorldCat Search API, eligibility e fine supporto v1](https://www.oclc.org/developer/api/oclc-apis/worldcat-search-api.en.html).
- [SBN-Z — Accesso Z39.50 a OPAC SBN](https://opac.sbn.it/accesso-z39.50-a-opac-sbn).
- [PAR — Fonti e strumenti](https://www.reteparri.it/patrimonio/fonti-e-strumenti/).
- [SC — Banca dati](https://www.stampaclandestina.it/?page_id=626).
- [SR — Guida ScopriRete](https://scoprirete.bibliotecheromagna.it/opac/article/guida-online/guida_online).

Verifica svolta sulla documentazione raggiungibile tramite browser di ricerca;
nessuna garanzia di uptime degli endpoint o di completezza delle collezioni.
