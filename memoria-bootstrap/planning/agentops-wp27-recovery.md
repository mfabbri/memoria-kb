# Agent Operations V2.7 — WP27-00 e WP27-01

Mandato dell’utente del 20 dicembre 2026, specifica Agent Operations V2.7 e
Codex Handoff allegati. Questa nota registra il recupero locale. L’obiettivo
di ricerca rimane in `docs/current-next-increment.md`.

## WP27-00

HEAD iniziale `d53fb3456aa10ef3ecf32d998d0b361539cc4b35`; riferimento
storico `d59641208512d4e068c5e216a269a68ec68451cf`. Il working tree conteneva
già una modifica parziale di config/README, il profilo architect non tracciato,
un report di ricerca modificato e file temporanei, backup e directory locali
non tracciati. Sono stati preservati. Nessun dato di corpus è stato aperto.

Il contratto `agentops-capabilities.json` deriva dalla specifica e dal
riferimento storico. Distingue capacità da implementazioni sostituibili.
I test indicati come WP futuri restano da realizzare. I rischi di runtime,
governance e lifecycle rimangono aperti.

Perimetro di scrittura del recupero locale: profili e registrazioni Codex,
contratto e validatore locali, test offline e manifest. Artefatti attesi sono
sei profili coerenti e controlli riproducibili. Stop dopo i test locali e
l’identificazione degli esiti runtime non verificabili. Nessuna modifica a
policy sandbox, permessi, dati, prodotto o risultati di ricerca.

## WP27-01

| Capacità | Configurazione | Runtime osservato |
|---|---|---|
| scanner | Luna/low | non verificato |
| docs reviewer | Luna/low | non verificato |
| docs editor | Luna/low | non verificato |
| implementer | Sol/medium | non verificato |
| test reviewer | Sol/medium | non verificato |
| architect | Astra/medium | consulto nativo riuscito nell’host prima del recupero |

Il consulto `mmr_architect` ha restituito una review in sola lettura
dell’accoppiamento fra profili e validatore. L’host esponeva il ruolo nativo
architect. Questo non prova che l’host abbia caricato la nuova configurazione,
né che i modelli degli altri cinque profili siano disponibili nell’account.
Il limite di concorrenza 2 è configurato, il suo enforcement non è misurato.

Il validatore controlla registrazioni, profili, modello/effort, default,
sandbox e approval, e conserva la verifica dello schema del planner storico.
I test `test_agentops_routing.py` esercitano configurazione valida e
mutazioni negative su copie temporanee. Eseguire con Python 3.11+ e
`jsonschema` per il validatore completo. Il controllo è locale e modificabile
insieme ai profili. La protezione esterna resta WP27-02.
