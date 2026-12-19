# Trasporto HTTP/TLS e diagnosi Google Books

## Diagnosi verificata il 19 dicembre 2026

Me.Mo.Ri.A. usa `memoria-engine/.venv/Scripts/python.exe`, Python 3.13.17
con OpenSSL 3.5.9. Nel processo sandboxato `SSLKEYLOGFILE` punta al device
`\\.\aswMonFltProxy\<identificatore>`. Python 3.13 `ssl.create_default_context()`
legge questa variabile e assegna il valore a `SSLContext.keylog_filename`.
L'assegnazione ha sollevato `PermissionError` durante la costruzione del
contesto, prima dell'handshake e della richiesta HTTP. Il runner bibliografico
ha registrato il tipo e il messaggio dell'errore, senza uno stack trace.

`curl.exe`, che usa Schannel, ha raggiunto Google con HTTP 200 e l'endpoint
Google Books con HTTP 429. La stessa inizializzazione SSL Python, ripetuta
fuori sandbox con approvazione della singola operazione e senza modificare
l'ambiente, è riuscita; la richiesta diagnostica all'endpoint Books ha
ricevuto HTTP 429. Queste prove distinguono il blocco locale sul device di
key logging dalla connettività HTTPS e dalla risposta di rate limit del
servizio. Il 429 non è una ricerca senza risultati.

## Trasporto comune

`memoria-engine/code/caduti_fonti_report/http_utils.py` era già un helper per
fetch HTML e parsing, ma non centralizzava TLS. I call site `urllib` usavano
opener e contesti predefiniti indipendenti. L'helper ora crea il contesto
client esplicito, costruisce opener sicuri e fornisce l'apertura comune delle
richieste. Cookie, POST e handler anti-redirect restano responsabilità dei
connettori che li richiedono.

Il contesto usa `ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)`, carica i certificati
trusted dal sistema con `load_default_certs(ssl.Purpose.SERVER_AUTH)` e
mantiene `CERT_REQUIRED` e `check_hostname=True`. Non imposta `CERT_NONE`, non
disabilita la verifica, non modifica `SSLKEYLOGFILE` e non cambia la sandbox o
Avast. Non abilita key logging applicativo. La documentazione Python 3.13
specifica che `PROTOCOL_TLS_CLIENT` abilita la verifica del certificato e del
nome host, e che `create_default_context()` abilita il key logging quando
`SSLKEYLOGFILE` è impostata.

Riferimento: [documentazione ufficiale Python 3.13 `ssl`](https://docs.python.org/3.13/library/ssl.html).

## Classificazione ed errori

- `local_tls_error` segnala un errore nella costruzione/configurazione locale
  del contesto, prima della rete.
- `tls_error` segnala un errore TLS durante handshake o verifica del peer.
- `network_error` segnala timeout, DNS, connessione o altro errore di rete.
- `http_429` identifica una risposta HTTP 429 ricevuta dal server.
- `http_error` distingue le altre risposte HTTP non riuscite.
- `no_results` si usa solo dopo una risposta valida del provider con conteggio
  zero. Un errore non viene mai convertito in assenza di risultati.

Il trasporto consente al massimo un retry 429, solo per GET/HEAD, solo quando
il server invia `Retry-After` valido e il ritardo rientra nel limite
configurato. Il valore può essere delta-seconds o HTTP-date. Il default è zero
retry; il chiamante deve abilitare esplicitamente il retry nel piano bounded.
POST e richieste senza `Retry-After` non vengono ripetute. Le prenotazioni
ledger di una query restano distinte dal numero di tentativi di trasporto.

I report bibliografici conservano fase, categoria, tipo eccezione e frame
sanificati con file-base, funzione e riga. Non serializzano variabili locali,
codice sorgente, token, query values o identificatori del device TLS. Una
prenotazione fallita resta immutabile e non si ripete alla ripresa.

## Verifica

I test offline verificano il contesto TLS e i certificati di sistema, le
classificazioni, la redazione delle informazioni sensibili, le forme
`Retry-After`, il retry singolo per GET, il mancato retry senza header e il
divieto di retry su POST. I test usano opener e risposte simulate, senza rete.

## Limite operativo

La query Google Books del 19 dicembre è fallita nella sandbox prima della
risposta HTTP. La verifica diagnostica fuori sandbox ha poi raggiunto l'API ma
ha ricevuto 429. La query bibliografica non ha prodotto candidati e non viene
descritta come `no_results`. Per ricerche successive, usare il trasporto
comune nella sandbox e le fonti alternative autorizzate; non ripetere
attempt già contabilizzati.
