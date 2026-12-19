# HackBrew

Dashboard web per registrare pillole Bluetooth e monitorare più fermentazioni della birra contemporaneamente. La pagina **Dispositivi** mostra la diagnostica live di ciascuna pillola e tutte le misure ricevute. Il monitoraggio permette di scegliere una pillola disponibile, avviare una fermentazione con un nome e terminarla manualmente, registrandone le letture in MongoDB. Le card riassumono attive e concluse e aprono il dettaglio del ciclo scelto. È sempre possibile consultare anche la diagnostica delle pillole.

Frontend Vue 3 con TypeScript e Vite, grafici Chart.js, backend Python/FastAPI e MongoDB. Il frontend viene compilato in Docker e servito da FastAPI. Il gateway Bluetooth è esterno al progetto. La [nuova specifica](https://github.com/LucaPalumbo/HackBrew/issues/8) estende l'[MVP](https://github.com/LucaPalumbo/HackBrew/issues/1): sono disponibili [registro e letture identificate](https://github.com/LucaPalumbo/HackBrew/issues/9), [fermentazioni parallele con card e dettaglio](https://github.com/LucaPalumbo/HackBrew/issues/10) e [registrazione e verifica dei dispositivi termici](https://github.com/LucaPalumbo/HackBrew/issues/14). Il [grafico unico a linee](https://github.com/LucaPalumbo/HackBrew/issues/12) mostra tutte le misure; il riscaldamento automatico con timeout e termine definitivo è disponibile con la [#16](https://github.com/LucaPalumbo/HackBrew/issues/16). Raffreddamento e combinazioni sono disponibili con la #17; la navigazione temporale con zoom è disponibile con la #13.

## Pagine e navigazione

La **Home** mostra tutte le fermentazioni attive con le rispettive ultime letture e lo stato di comunicazione. Il banner **Controlla** apre la fermentazione con regolazione sospesa o con un timeout della pillola confermato. Se non ci sono attive propone le tre concluse più recenti, con periodo di avvio e termine e senza batteria. Al primo avvio mostra i collegamenti per registrare i dispositivi e iniziare un ciclo. Se il collegamento si interrompe, le card conservano i valori ricevuti e segnalano quando l’ultima comunicazione confermata supera il timeout; alla riconnessione si aggiornano dallo stato del server.

La navigazione laterale su computer e inferiore sul telefono porta a **Home**, **Archivio**, **Dispositivi** e **Impostazioni**. **Nuova fermentazione** apre la procedura dedicata in tre passaggi; dopo l'avvio si apre l'**Andamento** del ciclo creato. L'**Archivio** contiene soltanto le fermentazioni concluse, con ricerca per nome, ordinamento per data o per nome e paginazione. Ricerca, ordinamento e pagina vengono conservati nel collegamento, anche tornando indietro dal dettaglio. Le card delle concluse mostrano avvio, termine e ultime misure, senza batteria.

Ogni card apre un dettaglio distinto. **Andamento** è la scheda iniziale, con grafico e navigazione temporale e riepilogo delle ultime misure: laterale sul computer e sopra il grafico sul telefono. **Dati grezzi e CSV**, nell’intestazione del dettaglio, apre la tabella su richiesta, in una finestra sovrapposta su desktop e a schermo intero su telefono. **Gestione** mostra le associazioni scelte all'avvio, la regolazione e, per i cicli regolati, soglie e cronologia revisionata. Le schede funzionano anche con frecce, Home e Fine; cambiarle conserva il periodo del grafico e le modifiche non ancora salvate delle soglie.

Per concludere un ciclo aprire **Gestione → Termina fermentazione → Conferma termine**. Annulla o Esc lasciano il ciclo attivo. La conclusione è definitiva; lo spegnimento richiesto e quello confermato sono distinti, e ogni dispositivo resta riservato fino alla conferma OFF. Le concluse restano consultabili in entrambe le schede, senza modifiche delle soglie o delle associazioni. Il solo monitoraggio non richiede impostazioni termiche.

Destinazioni raggiungibili anche direttamente:

| Pagina | Indirizzo locale |
| --- | --- |
| Home | `http://localhost:8080/` |
| Archivio | `http://localhost:8080/?page=archive` |
| Nuova fermentazione | `http://localhost:8080/?page=new` |
| Dispositivi | `http://localhost:8080/?page=devices` |
| Impostazioni | `http://localhost:8080/?page=settings` |
| Diagnostica delle pillole | `http://localhost:8080/?page=diagnostics` |

La diagnostica è accessibile anche da Dispositivi e permette di scegliere una pillola e aggiornare l'ultima lettura senza avviare un ciclo. I collegamenti esistenti `?fermentation=<id>` aprono l'Andamento; `?fermentation=<id>&tab=management` apre Gestione. Ricaricamento e Indietro/Avanti del browser mantengono la scheda. Una fermentazione inesistente è distinta da un errore di rete e offre collegamenti per uscire. Il passaggio alla nuova navigazione conserva il volume e non richiede un reset dei dati.

## Avviare una fermentazione

Apri **Nuova fermentazione** e segui i tre passaggi:

1. **Nome e pillola**: inserisci un nome e scegli una pillola libera registrata in Dispositivi.
2. **Regolazione**: scegli solo monitoraggio, riscaldamento, raffreddamento, due dispositivi separati oppure un dispositivo combinato. Compaiono solo i dispositivi compatibili disponibili e le soglie necessarie. L'isteresi deve essere positiva e può essere uguale all'intera fascia tra minimo e massimo. Solo monitoraggio non invia dispositivi né soglie.
3. **Riepilogo**: controlla le scelte e premi **Avvia fermentazione**. Solo questa conferma crea il ciclo e riserva pillola e dispositivi. Si apre l'Andamento del ciclo restituito dal server, inizialmente in attesa della prima lettura; la diagnostica precedente resta separata.

**Indietro** conserva le scelte durante la procedura. **Annulla** torna alla Home senza creare cicli o riserve; una nuova procedura parte vuota, senza bozze persistenti. Il server ricontrolla disponibilità e vincoli all'avvio. Un conflitto conserva i dati inseriti: torna ai passaggi precedenti per scegliere risorse libere e conferma nuovamente. Durante l'invio i comandi sono disabilitati. Se la risposta non arriva, il messaggio invita a controllare la Home prima di riprovare: l'assenza di conferma non dimostra che il server non abbia creato il ciclo.

Screenshot dalla suite browser: [riepilogo desktop](docs/screenshots/creation-wizard-desktop.png) e [nome e pillola su telefono](docs/screenshots/creation-wizard-mobile.png).

## Deploy di sviluppo su Zima e Coolify

La branch `dev` è destinata all'istanza di sviluppo. `compose.coolify.yaml`
definisce l'applicazione e un database dedicato, con la porta HTTP `25003`
(configurabile con `HACKBREW_PORT`). Il database non pubblica porte sull'host
e usa un volume persistente del solo progetto: non usare `down --volumes` per
un normale deploy o riavvio.

Il processore dello Zima non supporta AVX: questa configurazione usa l'immagine
ufficiale MongoDB 4.4.22, l'ultima serie compatibile con quel processore. MongoDB
4.4 è fuori supporto: il database resta nella rete Docker privata e il suo
aggiornamento richiede una piattaforma o una distribuzione compatibile. Il
Compose locale ordinario continua a usare MongoDB 8. La compatibilità della
versione Zima viene verificata nei test della pipeline.

In Coolify creare un'applicazione Docker Compose dal repository pubblico,
branch `dev`, file `/compose.coolify.yaml`, e abilitare **Preserve repository
during deployment**. Assegnare al servizio `app` il dominio desiderato e la
porta interna 8000. Se Cloudflare Tunnel inoltra HTTP al proxy e termina HTTPS
sul bordo Cloudflare, disabilitare il redirect HTTP→HTTPS in Coolify e il
certificate resolver dell'app. Il collegamento pubblico va protetto secondo la
modalità di accesso scelta: l'applicazione può inviare comandi ai dispositivi
termici e non aggiunge una schermata di login propria.

Per la scheda CasaOS impostare in Coolify la variabile runtime `COMPOSE_FILE`
al percorso assoluto di `casaos.compose.yaml` nella directory preservata
dell'applicazione. Il file include `docker-compose.yaml` generato da Coolify e
aggiunge soltanto i metadati della scheda. Se si cambia `HACKBREW_PORT`,
aggiornare anche `port_map` nel wrapper.

Il workflow `.github/workflows/dev.yml` esegue lint, typecheck e test API con
MongoDB 4.4 isolato e simulatori termici, poi invoca il webhook Coolify dopo un
push su `dev`. Configurare i segreti GitHub `COOLIFY_HACKBREW_DEPLOY_WEBHOOK`,
`COOLIFY_HACKBREW_TOKEN`, `CF_ACCESS_CLIENT_ID` e `CF_ACCESS_CLIENT_SECRET`;
il token Coolify deve poter distribuire solo questa risorsa. Una richiesta
accettata accoda il deploy, non ne verifica la conclusione: controllare lo
stato in Coolify. La pipeline verifica la punta di `dev` prima del webhook,
ma un push concorrente prima del checkout può ancora cambiare la revisione
distribuita. La suite completa con browser e bridge privato resta separata e
richiede l'accesso alla repository del bridge descritta più avanti.


## Requisiti e avvio

Servono Docker Engine e Docker Compose. Node, Python, MongoDB e i browser di test vengono gestiti nei container. I comandi seguenti usano una shell POSIX.

```sh
./scripts/hackbrew up
```

Apri **http://localhost:8080**. Il primo avvio scarica le immagini e costruisce l'applicazione. MongoDB non pubblica una porta sull'host e conserva i dati nel volume del progetto.

MongoDB usa un replica set a nodo singolo per le transazioni che coordinano registro delle pillole e avvio delle fermentazioni. Compose inizializza il set una sola volta e attende che il nodo sia primario prima di avviare l'applicazione. Un volume esistente viene mantenuto durante il passaggio da standalone, seguendo la [conversione prevista da MongoDB](https://www.mongodb.com/docs/manual/tutorial/convert-standalone-to-replica-set/): basta il normale `./scripts/hackbrew up`. Non è necessario eliminare o ricreare i dati. Anche i test usano questa configurazione nel proprio volume isolato.

Per fermare l'applicazione mantenendo le letture:

```sh
./scripts/hackbrew down
```

Un nuovo avvio recupera l'ultima lettura dal volume esistente.

Per un riavvio con conservazione dei dati, usa `./scripts/hackbrew down` seguito da `./scripts/hackbrew up`: avvio, termine, letture e ultima misura diagnostica restano nel volume MongoDB. Anche la ricostruzione dell'immagine con `up` mantiene quel volume. Questi comandi non richiedono di ricreare le fermentazioni.

## Passaggio deliberato dal dataset MVP

I dati della versione precedente non contengono l'identità della pillola. È stato concordato di eliminarli al passaggio a questa versione, senza migrazione. **Solo per questo passaggio**, usando lo stesso progetto Compose e la stessa configurazione dell'MVP:

```sh
./scripts/hackbrew down --volumes
./scripts/hackbrew up
```

Il primo comando elimina intenzionalmente il volume MongoDB dichiarato del progetto selezionato, quindi tutte le vecchie fermentazioni e letture. Non usare `--volumes` nei normali riavvii. La procedura non usa prune o rimozioni globali di volumi Docker. Un database nuovo non richiede questo reset; l'applicazione non cancella dati all'avvio e rifiuta il vecchio indice delle misure con un messaggio che rimanda a questa procedura.

**Se usi già la versione della #9, non eseguire un altro reset.** `./scripts/hackbrew up` aggiorna automaticamente il solo vincolo da una fermentazione attiva globale a una per pillola. Registrazioni, identificatori, cicli e letture vengono mantenuti.

## Registrare e controllare le pillole

Apri **Dispositivi → Pillole → Aggiungi pillola** e inserisci **Nome della pillola** e **MAC Bluetooth**. L'editor compare accanto alle card sul computer e sopra l'elenco sul telefono. Sono accettati `AA:BB:CC:DD:EE:FF`, `aa-bb-cc-dd-ee-ff` e `aabbccddeeff`: identificano la stessa pillola e vengono conservati nel formato con due punti maiuscolo. Un MAC già operativo restituisce un conflitto, anche con registrazioni concorrenti.

Le card mostrano disponibilità, ciclo associato, densità SG, temperatura °C, batteria % e ultima comunicazione. Il collegamento della fermentazione apre il suo dettaglio. Su una pillola libera **Esplora letture** apre il grafico interattivo della pillola con selezione del periodo, serie attivabili e dati grezzi esportabili in CSV. Il grafico presenta fino a 200 campioni del ciclo a cui appartiene l’ultima lettura. Quando l’ultima lettura è stata acquisita fuori da un ciclo, viene mostrato quel solo campione. Sotto il grafico sono disponibili la velocità della densità in punti SG/giorno e le accelerazioni X/Y/Z, con unità degli accelerometri non specificata. La velocità non valida è segnalata mantenendo visibile il valore ricevuto; le misure opzionali assenti restano non disponibili. Restano distinti acquisizione, prima ricezione della lettura e ultima comunicazione: un invio ripetuto rinnova il contatto senza cambiare la prima ricezione del campione. Le letture si aggiornano senza ricaricare la pagina.

**Rinomina** apre l'editor per una pillola libera: il nome si può modificare, il MAC resta in sola lettura. **Rimuovi** apre la conferma nella card. **Conferma rimozione** esclude la pillola dal registro operativo e dal bridge; **Annulla** o Esc lasciano il registro invariato. I comandi sono disabilitati per le pillole assegnate e durante il salvataggio. Un conflitto o un errore mantiene editor/conferma e dati inseriti, senza una falsa conferma di successo. Le schede Pillole e Dispositivi termici supportano tastiera, ricaricamento e cronologia del browser; `?page=devices&tab=thermal` apre direttamente la scheda termica, `?page=diagnostics&pill=<id>` la diagnostica scelta.

| Operazione | Risultato |
| --- | --- |
| `POST /api/pills` con `{"name":"Pillola IPA","mac":"AA:BB:CC:DD:EE:FF"}` | Registra una pillola; HTTP 201 con `pill` e identificatore stabile. |
| `GET /api/pills` | Elenca `pills`, con identificatore, nome, MAC normalizzato, `available` e `active_fermentation_id`. |
| `GET /api/pills/{id}/readings` | Restituisce le letture disponibili per il grafico diagnostico, in ordine di acquisizione. |
| `PATCH /api/pills/{id}` con `{"name":"Nuovo nome"}` | Rinomina una pillola libera; HTTP 200 con `pill`. Il MAC non è modificabile. |
| `DELETE /api/pills/{id}` | Rimuove una pillola libera dal registro operativo; HTTP 204. Letture, cicli e identità storiche rimangono conservati. |
| `GET /api/readings/latest?pill_id=<id>` | Restituisce l'ultima lettura della pillola richiesta; HTTP 404 per identità sconosciuta o rimossa. |

Rinomina e rimozione restituiscono HTTP 409 se la pillola è assegnata a un ciclo attivo, HTTP 404 se assente e HTTP 422 per input non valido. Il controllo avviene anche sul server, nella stessa transazione che coordina il registro con l'avvio del ciclo. Nomi e MAC delle vecchie fermentazioni sono istantanee e non vengono riscritti.

La rimozione è logica. Una nuova registrazione esplicita dello stesso MAC recupera l'identificatore originale con il nome indicato, preservando storico e ultima lettura diagnostica; un MAC già operativo continua a restituire HTTP 409. Un invio di telemetria, anche proveniente da un vecchio elenco del bridge, non registra né ripristina una pillola rimossa.

Screenshot dalla suite browser: [editor desktop](docs/screenshots/pill-editor-desktop.png) e [registro sul telefono](docs/screenshots/pill-registry-mobile.png).

Il [bridge reale aggiornato](https://github.com/LucaPalumbo/RaptPillGateway-ble-http) acquisisce tutte le pillole dal registro HTTP: inserire nome e MAC in questa pagina è sufficiente, senza un secondo elenco manuale sul gateway. Recupera le aggiunte periodicamente (30 secondi predefiniti) e include `pill_mac` in ogni invio. La [guida di integrazione](docs/integrations/rapt-gateway.md) descrive configurazione, protocollo, prove senza hardware e verifica con pillole vere.

| Operazione bridge | Risultato |
| --- | --- |
| `GET /api/bridge/pills` | Snapshot con `revision` opaca e `pills`: identità stabile, nome e MAC normalizzato di ogni registrazione. Non rinnova il contatto delle pillole. |

## Configurazione

### Dispositivi termici

La scheda **Dispositivi → Dispositivi termici** permette di registrare nome, funzioni (**Riscaldamento**, **Raffreddamento** o entrambe) e indirizzo HTTP(S) dei dispositivi termici. L'indirizzo deve essere raggiungibile dal backend, senza credenziali, query o frammenti. **Verifica collegamento** legge lo stato effettivo, capacità e timeout/revisione applicati; un errore mostra **Stato sconosciuto**, conservando separatamente l'ultima conferma precedente. Registrazione e verifica non inviano comandi di accensione.

Premi **Aggiungi dispositivo termico** per aprire il modulo. Le card mostrano disponibilità, indirizzo, funzioni e conferme osservate. Se riservato, il dispositivo offre il collegamento alla fermentazione associata, anche quando è conclusa ma attende ancora lo spegnimento.

**Modifica** permette di cambiare nome e indirizzo soltanto quando il dispositivo è libero; le funzioni restano immutabili. Un indirizzo equivalente, dopo normalizzazione, conserva le conferme; un indirizzo diverso mantiene l'identità ma azzera verifica e conferme del vecchio collegamento, compresa la sincronizzazione del timeout. Una risposta lenta del precedente collegamento non può ripristinarle. Il salvataggio conferma la modifica del registro: usa **Verifica collegamento** per osservare il nuovo dispositivo.

**Rimuovi** apre la conferma nella card ed è disponibile quando il dispositivo è libero e non ci sono spegnimenti pendenti. La rimozione archivia la registrazione: cicli, letture e istantanee di nome, funzioni e indirizzo rimangono consultabili in **Gestione**. L'indirizzo torna registrabile con una nuova identità. Il server controlla i vincoli anche quando cambiano dopo il caricamento del modulo; un conflitto conserva la bozza e permette di riprovare quando il dispositivo torna libero.

| API registro termico | Risultato |
| --- | --- |
| `GET/POST /api/thermal-devices` | Elenca o registra i dispositivi operativi. |
| `PATCH /api/thermal-devices/{id}` con `{"name":"Fascia IPA","base_url":"http://fascia.local"}` | Modifica uno o entrambi i campi di un dispositivo libero; restituisce il dispositivo aggiornato. Non cambia le funzioni. |
| `DELETE /api/thermal-devices/{id}` | Archivia un dispositivo libero; HTTP 204 dopo la conferma del server. |
| `POST /api/thermal-devices/{id}/check` | Verifica il collegamento senza comandi di accensione. |

Le modifiche restituiscono HTTP 422 per input non valido, HTTP 409 per indirizzo duplicato o dispositivo riservato, HTTP 404 per identità assente/rimossa. L'indice degli indirizzi e i record precedenti si aggiornano automaticamente all'avvio, mantenendo il volume. La [guida dei dispositivi termici](docs/integrations/thermal-devices.md) definisce il contratto provvisorio e le conferme. Il timeout globale parte da tre ore ed è configurabile nella pagina **Impostazioni**. La [regolazione termica](docs/integrations/thermal-regulation.md) è disponibile alla creazione della fermentazione.

Screenshot dalla suite browser: [editor termico desktop](docs/screenshots/thermal-editor-desktop.png) e [editor sul telefono](docs/screenshots/thermal-editor-mobile.png).

Per provare la pagina con un dispositivo simulato opzionale:

```sh
./scripts/hackbrew simulator
```

Registra **`http://thermal-simulator:8000`** come indirizzo del dispositivo, con entrambe le funzioni. L'API del simulatore è disponibile sull'host a `http://localhost:8081`; `down` lo arresta. Non è un servizio obbligatorio per l'applicazione. Le prove del simulatore non certificano hardware reale e non implementano firmware.

### Timeout globale

Apri **Impostazioni** (`http://localhost:8080/?page=settings`), inserisci il timeout in **ore** o **secondi** e premi **Salva impostazioni**. Il valore iniziale è **10.800 secondi (tre ore)**, comune a tutte le fermentazioni. Sono accettate durate positive e finite, anche frazionarie; zero, valori negativi e input malformati sono rifiutati. La modifica è persistita in MongoDB e vale senza riavvio. Salvare lo stesso valore non aumenta la revisione.

Il modulo riunisce i due controlli di sicurezza. Le conferme dei dispositivi sono riportate sotto. L’API riceve e conserva il valore in secondi. Gli aggiornamenti delle conferme non sostituiscono una bozza in modifica. Un errore iniziale offre **Riprova impostazioni**; un salvataggio non confermato conserva il valore inserito per correggere o riprovare.

La pagina distingue il valore desiderato dalla revisione e durata effettivamente confermate da ciascun dispositivo. **Sincronizzazione in attesa** e **Errore di sincronizzazione** non significano aggiornamento riuscito: l'ultima conferma precedente rimane indicata separatamente. Il server ritenta in background anche senza browser aperto; al ritorno del dispositivo riconcilia la revisione corrente. Configurazione, revisione e comandi in sospeso sopravvivono al riavvio.

La durata è simmetrica, con due origini distinte: sul server decorre dall'ultima **ricezione HTTP valida della pillola**, sul dispositivo dall'ultimo **comando di controllo valido**. Letture di stato, polling del bridge e sincronizzazioni della configurazione non rinnovano quei contatti. La configurazione usa un'operazione dedicata che preserva il modo del dispositivo; può anticipare la scadenza di un comando già ricevuto, ma non riattivare un dispositivo spento per timeout. Per le fermentazioni con regolazione termica, l'assenza dati sospende la regolazione e richiede OFF senza concludere il ciclo.

| API HackBrew | Risultato |
| --- | --- |
| `GET /api/settings` | `communication_timeout_seconds`, `revision`, `updated_at` e `devices` con durata/revisione desiderate, stato `pending`, `confirmed` o `error`, ultima durata/revisione confermate, orari ed errore. |
| `PATCH /api/settings` con `{"communication_timeout_seconds":10800}` | Salva il valore globale e restituisce lo snapshot corrente. HTTP 200 conferma la persistenza, non l'applicazione fisica. HTTP 422 per input non valido, HTTP 503 se MongoDB non è disponibile. |

La vecchia variabile `HACKBREW_FRESHNESS_SECONDS` non è più usata: il timeout si modifica tramite questa pagina o API, senza soglie per i gap del grafico.

### Impostazioni locali

Le impostazioni predefinite funzionano senza un file di configurazione locale. Per cambiarle, copia `.env.example` in `.env` e modifica i valori:

| Variabile | Valore predefinito | Significato |
| --- | --- | --- |
| `HACKBREW_BIND_ADDRESS` | `127.0.0.1` | Indirizzo host su cui pubblicare l'applicazione. |
| `HACKBREW_PORT` | `8080` | Porta dell'applicazione. |
| `HACKBREW_FRONTEND_PORT` | `5173` | Porta Vite in sviluppo. |
| `MONGODB_DATABASE` | `hackbrew` | Database dell'applicazione. |
| `HACKBREW_SIMULATOR_PORT` | `8081` | Porta host del simulatore opzionale, pubblicata solo su loopback. |
| `HACKBREW_SIMULATOR_CAPABILITY` | `both` | Funzioni del simulatore opzionale: `heating`, `cooling` o `both`. |

Dopo aver modificato `.env`, esegui nuovamente `./scripts/hackbrew up` per applicare la configurazione.

Per applicare modifiche alle sole impostazioni del simulatore usa `./scripts/hackbrew simulator`.

Il gateway deve inviare le letture all'indirizzo raggiungibile del computer che esegue HackBrew, usando l'operazione `POST /telemetry`. Se gira sullo stesso computer, la destinazione predefinita è `http://localhost:8080/telemetry`. Per un gateway su un altro computer della rete locale, configura indirizzo di ascolto e destinazione in modo coerente.

Questa consegna riguarda l'esecuzione locale; autenticazione e pubblicazione su Internet saranno affrontate separatamente. `.env` e i dati runtime sono esclusi da Git.

## Contratto delle letture

Ogni messaggio deve contenere il MAC Bluetooth di una pillola già registrata; non sono richieste intestazioni di autenticazione:

```json
{
  "pill_mac": "AA:BB:CC:DD:EE:FF",
  "valid": false,
  "gravity_velocity": 0,
  "temperature": 19.6875,
  "specific_gravity": 1050.125,
  "accel_x": 0,
  "accel_y": 0,
  "accel_z": 0,
  "battery": 63.2734375,
  "timestamp": 1700000000.123456
}
```

- Densità: il valore del gateway viene diviso per 1000; nell'esempio diventa SG `1.050125` e il display mostra `1.050`.
- Temperatura: già espressa in °C. Batteria: percentuale da 0 a 100.
- `timestamp`: secondi Unix, inclusa la frazione, all'acquisizione sul gateway. La ricezione HTTP è registrata separatamente.
- `valid`: validità della velocità di variazione della densità; il valore `false` non invalida le altre misure.
- Tutte le quantità e il flag di qualità sono conservati. Le quattro misure necessarie restano temperatura, densità, batteria e timestamp, insieme all'identità della sorgente; i campi opzionali omessi sono restituiti come `null`.
- Valori più vecchi o dello stesso istante non sostituiscono l'ultima lettura della stessa pillola. Viene conservata una sola ultima lettura diagnostica per pillola, non uno storico di prove.

Per una prova su un database vuoto, se `curl` è disponibile, registra prima la pillola:

```sh
curl --fail-with-body http://localhost:8080/api/pills \
  --header 'Content-Type: application/json' \
  --data '{"name":"Pillola di prova","mac":"AA:BB:CC:DD:EE:FF"}'

curl --fail-with-body http://localhost:8080/telemetry \
  --header 'Content-Type: application/json' \
  --data '{"pill_mac":"AA:BB:CC:DD:EE:FF","valid":false,"gravity_velocity":0,"temperature":19.6875,"specific_gravity":1050.125,"accel_x":0,"accel_y":0,"accel_z":0,"battery":63.2734375,"timestamp":1700000000.123456}'
```

Il timestamp dell'esempio è storico: il gateway reale deve usare il proprio orario di acquisizione. Una prova più vecchia dell'ultima lettura già salvata non la sostituisce.

| Operazione | Risultato |
| --- | --- |
| `POST /telemetry` | Salva atomicamente la lettura se è più recente e restituisce l'ultima disponibile. |
| `GET /api/readings/latest` | Snapshot con `reading` e `pill_id` diagnostici, `pills` con disponibilità, `last_received_at` e `communication_status` (`never_received`, `receiving`, `timed_out`), e `active_fermentations` con i riepiloghi di tutte le attive. I campi singolari `fermentation`/`fermentation_reading` si riferiscono alla pillola filtrata oppure all'unica attiva; senza una scelta univoca sono `null`. In diagnostica il valore predefinito è la prima pillola per nome e identificatore. Include `communication_timeout_seconds`, `settings_revision`, `last_received_at` della pillola selezionata e `server_time`. |
| `GET /api/readings/events` | Stream SSE: invia subito lo stato persistito e poi le variazioni dell'ultima lettura, con eventi `reading`. |
| `GET /api/health` | Verifica che l'applicazione possa raggiungere MongoDB. |

Un messaggio non valido restituisce HTTP 422; una sorgente ben formata ma non registrata restituisce HTTP 404. Questi messaggi non modificano letture o ultima comunicazione. Se l'archivio non è disponibile, l'applicazione restituisce HTTP 503 invece di confermare un salvataggio inesistente. La documentazione interattiva delle API è disponibile all'indirizzo `/docs`.

## Avviare e terminare una fermentazione

Inserisci un nome nel campo **Nome della fermentazione**, scegli esplicitamente una **Pillola della fermentazione** disponibile e premi **Avvia fermentazione**. Il nome non può essere vuoto o contenere soltanto spazi. Puoi avviare altri cicli scegliendo pillole diverse: quelle già assegnate sono indicate come occupate e non sono selezionabili. La scelta della pillola rimane fissa durante il ciclo. La modalità **Solo monitoraggio** non richiede attuatori, limiti di temperatura o isteresi.

Scegli **Riscaldamento** per assegnare un dispositivo di solo riscaldamento e inserire minimo, massimo e isteresi in °C. Con 18–22 °C e isteresi 0,5, il heater parte a temperatura ≤ 18 e si spegne a temperatura ≥ 18,5; nella banda intermedia mantiene lo stato confermato. Senza dati utilizzabili resta OFF. Il controllo gira sul server e rinnova i comandi senza richiedere un browser aperto. Sono disponibili anche Raffreddamento, Riscaldamento e raffreddamento separati e Dispositivo combinato; le assegnazioni sono fisse. Prima della funzione opposta viene confermato OFF. La [guida](docs/integrations/thermal-regulation.md) documenta validazione, contratto di creazione, sospensione e ripresa.

Nel dettaglio di un ciclo regolato attivo, **Impostazioni termiche** permette di salvare insieme minimo, massimo e isteresi. La cronologia riporta configurazione iniziale, revisioni e date; resta consultabile dopo il termine. **Carica impostazioni salvate** aggiorna la bozza se un'altra scheda ha modificato i valori. I conflitti vengono segnalati senza sovrascrivere revisioni più recenti. Il salvataggio non rinnova il timer dei dati: conferma fisica, timeout e interblocchi continuano a comparire nello stato di regolazione. Solo monitoraggio non mostra questi campi.

Le API `PATCH /api/fermentations/{id}/thermal-settings` e `GET /api/fermentations/{id}/thermal-settings/history` sono descritte nella [guida alla regolazione](docs/integrations/thermal-regulation.md#modificare-fascia-e-isteresi). Prove mirate: `./scripts/hackbrew test tests/integration/test_thermal_settings.py tests/browser/test_thermal_settings_dashboard.py`. Le schermate desktop e telefono sono salvate in `artifacts/impostazioni-termiche-{1440,390}.png`.

Le card mostrano nome, stato, pillola, ultima temperatura, densità SG, batteria, orario della misura e stato di monitoraggio. Le attive sono evidenziate e precedono le concluse; ricerca per nome e paginazione permettono di consultare l'elenco completo. Ogni card apre `?fermentation=<id>`, con stato, assegnazione, istanti e letture del ciclo. Indietro/Avanti, reload e collegamenti diretti mantengono la scelta. Le letture di altri cicli aggiornano le loro card senza cambiare il dettaglio selezionato. Un ciclo nuovo mostra un'attesa esplicita, anche se la pillola aveva già dati diagnostici.

Apri una card attiva e premi **Termina fermentazione** per concludere soltanto quel ciclo: un messaggio conferma l'operazione, mentre nome, identificatore, avvio, termine e letture rimangono salvati. La pillola torna disponibile e le altre fermentazioni continuano. Il termine è definitivo e ripeterlo restituisce la stessa conclusione senza cambiare l'istante. Un nuovo ciclo non eredita letture precedenti. Le operazioni fallite mostrano un errore e permettono di riprovare; anche le altre schede del browser ricevono lo stato corrente.

Per ogni ciclo con regolazione termica, il termine persiste subito la conclusione e richiede OFF a tutti. Anche con il dispositivo irraggiungibile il ciclo rimane concluso: ogni dispositivo con OFF non confermato resta riservato, con **Spegnimento in attesa di conferma**, finché lo spegnimento non è confermato. Il server ritenta anche dopo un riavvio. Card e dettaglio distinguono modo richiesto, effettivo o sconosciuto; non deducono lo stato fisico dal solo invio del comando. `GET /api/thermal-devices` espone `available` e `reserved_fermentation_id`.

| Operazione | Risultato |
| --- | --- |
| `POST /api/fermentations` con `{"name":"Prima IPA","pill_id":"<id registrato>"}` | Crea e avvia la fermentazione; HTTP 201 con `fermentation` e identità della pillola scelta. |
| `GET /api/fermentations/active` | Restituisce `fermentations`, l'elenco di tutte le attive. Il campo compatibile `fermentation` contiene l'unica attiva se è una sola, altrimenti `null`. |
| `GET /api/fermentations?q=IPA&limit=20&offset=0` | Elenco di attive e concluse con attive prima, ricerca letterale per nome e paginazione. Ogni riepilogo include `latest_reading`, `reading_count` e `control_mode: monitor_only`. Il filtro opzionale `status=active` o `status=concluded` restringe l'elenco. Restituisce `fermentations`, `next_offset` e `total` per il filtro applicato. Usa `sort=name` per ordinare alfabeticamente. Limite da 1 a 50, predefinito 20. |
| `GET /api/fermentations/{id}` | Recupera nome, pillola, stato `active`/`concluded`, modalità e istanti UTC. La risposta include anche ultima lettura del ciclo e conteggio. |
| `GET /api/fermentations/{id}/readings?limit=200` | Recupera la finestra più recente dell'intervallo in ordine di acquisizione, anche dopo il termine. Restituisce `readings` e `next_before`; limite da 1 a 200, predefinito 200. |
| `POST /api/fermentations/{id}/end` | Conclude la fermentazione; HTTP 200 con lo stato aggiornato. |

Un avvio che riutilizza una pillola già occupata restituisce HTTP 409 con una spiegazione; pillole diverse possono avviarsi contemporaneamente. Un identificatore sconosciuto restituisce HTTP 404 e input non validi HTTP 422. Un indice univoco parziale MongoDB su `pill_id` per i documenti attivi impone il vincolo anche con richieste concorrenti, senza prenotazioni parziali. [Riferimento MongoDB sugli indici parziali univoci](https://www.mongodb.com/docs/manual/core/index-partial/).

Le letture sono associate per **pillola e timestamp di acquisizione: avvio incluso, termine escluso**. Gli estremi dell'intervallo sono conservati come secondi Unix UTC e restituiti dalle API come date ISO 8601. I campioni sono documenti separati, associati all'identificatore della fermentazione. Fuori dagli intervalli conosciuti viene mantenuta soltanto l'ultima lettura diagnostica di ogni pillola.

## Invii ripetuti e letture in ritardo

Una lettura viene riconosciuta da pillola, timestamp, valori completi di tutte le misure e flag `valid`. Una consegna identica conserva un solo campione, il suo primo orario di ricezione e il suo identificatore interno, anche con richieste simultanee o dopo un riavvio. Cambiare accelerazioni, velocità o flag di qualità produce un campione distinto, senza arrotondamenti. Un indice univoco MongoDB e un inserimento condizionale persistente impongono il vincolo. [Riferimento MongoDB sugli upsert e indici univoci](https://www.mongodb.com/docs/manual/reference/method/db.collection.updateOne/).

Una lettura consegnata in ritardo viene salvata nell'intervallo in cui è stata acquisita, anche se quella fermentazione è già conclusa e ne è iniziata un'altra. Una lettura più vecchia arricchisce lo storico senza sostituire quella corrente. I campioni distinti con lo stesso timestamp rimangono separati: i valori non sono arrotondati per riconoscere i duplicati. Il riepilogo della fermentazione segue lo stesso ordinamento dello storico, per acquisizione e poi ordine di persistenza; la lettura diagnostica non viene sostituita da consegne con timestamp uguale o più vecchio. I messaggi rifiutati dalla validazione non modificano lo storico.

Non è prevista una migrazione dal vecchio schema senza identità: il passaggio deliberato descritto sopra parte da un dataset pulito. Gli avvii ordinari del nuovo schema preservano registrazioni, campioni e indici.

## Grafico e storico

Il dettaglio e l'andamento live mostrano **un unico grafico grande a linee**, caricato dalle letture persistite. Inizialmente sono visibili temperatura °C e densità SG. Dalla legenda puoi attivare batteria %, velocità della densità in punti SG/giorno e accelerazioni X/Y/Z; la selezione rimane durante gli aggiornamenti live. Gli assi degli accelerometri condividono la stessa scala, con **unità non specificata**; le altre unità usano scale indipendenti. [Documentazione Chart.js: grafici a linee](https://www.chartjs.org/docs/latest/charts/line.html).

La legenda usa pulsanti colorati con **✓** per le serie attive e **+** per quelle disponibili. Rimane sempre almeno una serie visibile. Toccare o passare sul grafico mostra i valori di un singolo campione originale, con unità e istante di acquisizione.

L'asse orizzontale usa il timestamp di acquisizione. Le linee collegano i campioni disponibili anche quando distanti nel tempo o quando mancano quantità opzionali intermedie: non ci sono interruzioni automatiche, evidenziazioni dei gap o nuovi campioni sintetici. Le curve smussano i passaggi tra i punti reali usando interpolazione monotona, senza superare gli estremi dei campioni adiacenti. `valid=false` rende indisponibile soltanto la velocità della densità, conservando gli altri valori. Le quantità mancanti non diventano zero.

Apri la tabella dal pulsante **Dati grezzi e CSV** nel dettaglio della fermentazione. All’apertura l’ambito è il **Intervallo del grafico**; si può passare a **Intera fermentazione** e percorrere tutte le pagine, senza cambiare zoom, periodo o serie del grafico. **Scarica CSV** esporta tutte le letture dell’ambito scelto, comprese le pagine successive, con i valori originali. Per l’**Intervallo del grafico** restano i limiti catturati all’apertura della finestra. Per l’**Intera fermentazione** il limite superiore viene fissato quando premi **Scarica CSV**, quindi include anche le letture già disponibili arrivate dopo l’apertura della finestra, mentre quelle successive non spostano più l’esportazione. L’esportazione legge tutte le pagine dell’API entro quei limiti e avvia il download solo a recupero completato. Se una pagina fallisce, la finestra mostra un errore e permette di riprovare. Escape o **Chiudi** riportano il focus al pulsante di apertura; Tab e Maiusc+Tab restano nella finestra. La finestra usa le letture già caricate nel grafico e conserva la selezione presente all’apertura.

La tabella mostra le sette quantità originali in pagine da dieci letture. Il CSV include anche timestamp Unix di acquisizione completo, ricezione, validità, identificativo e MAC della pillola. La densità mantiene almeno tre decimali senza eliminarne quelli ulteriori. La velocità non valida mantiene il proprio valore originale, con indicatore di validità separato; nel grafico resta esclusa. I campi mancanti sono indicati da un trattino, distinto da zero. La validità non dichiarata resta vuota nel CSV. La tabella scorre nel proprio riquadro, anche da tastiera, senza allargare la pagina. I riepiloghi delle card possono continuare a usare valori arrotondati. Contesto esterno del grafico e dati di altre pillole non entrano nell’ambito richiesto.

Prove mirate della finestra: `./scripts/hackbrew test tests/browser/test_raw_readings.py`.

Nel riquadro **Le tue fermentazioni**, cerca un nome o apri una card attiva o conclusa. Il dettaglio mostra stato, pillola, istanti di avvio e termine, grafici e valori di quella fermentazione. Gli aggiornamenti degli altri cicli non cambiano la scelta. La selezione è salvata nell'indirizzo `?fermentation=<id>`, quindi funziona anche dopo un reload, con Indietro/Avanti o riaprendo il collegamento dopo un riavvio dell'applicazione. **Monitoraggio attuale** torna alla panoramica e alla diagnostica; con un'unica attiva mostra anche il suo andamento. Una fermentazione senza dati ha uno stato esplicito; un caricamento fallito mostra un errore con possibilità di riprovare.

Usa **Successiva** e **Precedente** per cambiare pagina. La tabella e il CSV usano i campioni originali, ordinati per acquisizione. Il live aggiorna la finestra più recente dell'attiva; mentre consulti una finestra precedente questa rimane ferma. Le serie selezionate sono mantenute durante aggiornamenti live e cambi di finestra; aprire un'altra fermentazione riparte da temperatura e densità visibili. Le liste delle concluse mostrano 20 voci per pagina e permettono di caricarne altre.

Per le API, passa il valore opaco `next_before` come parametro `before` alla richiesta successiva, mantenendo lo stesso identificatore di fermentazione. Il cursore distingue anche campioni con lo stesso timestamp; ogni pagina è ordinata per acquisizione e conserva i valori originali. `next_before: null` indica la fine dello storico. Un cursore o un limite non valido restituisce HTTP 422. Le risposte dell'endpoint delle letture sono ora paginate: per recuperare uno storico intero occorre seguire i cursori.

## Aggiornamenti live e comunicazione

Sopra il grafico, l’anteprima mostra la densità dell’intera fermentazione. Le due maniglie modificano gli estremi e la fascia azzurra sposta il periodo a durata invariata. **1h**, **6h**, **24h** e **Tutto** seguono l’ultima acquisizione. **Seleziona per zoom** permette di disegnare un intervallo sul grafico. **Sposta** lo fa scorrere. La rotella ingrandisce o riduce attorno al puntatore. Su touch, un dito sposta e due dita eseguono il pinch. Le frecce, Pagina su/giù, Home e Fine agiscono su maniglie e fascia. I gesti manuali passano in **Esplorazione**. **Torna al live** riaggancia l’ultima acquisizione mantenendo la durata scelta.

Il grafico carica tutte le pagine della fermentazione e aggiorna la finestra localmente durante i gesti. L’API conserva la paginazione fino a 200 righe per richiesta. Le richieste `GET /api/fermentations/{id}/readings` accettano `from_timestamp` e `to_timestamp` in secondi Unix, estremi inclusivi, sempre entro i confini del ciclo (termine escluso). Riutilizzare gli stessi limiti con `next_before` consente di percorrere timestamp uguali senza perdere campioni. Intervalli invertiti, valori non finiti e cursori fuori intervallo ricevono HTTP 422. Nessuna media o interruzione per gap viene aggiunta al grafico.

Per i client che recuperano soltanto una finestra, l’API espone `GET /api/fermentations/{id}/chart-context?from_timestamp=<inizio>&to_timestamp=<fine>`. I due estremi sono obbligatori, finiti e non negativi; un intervallo invertito riceve HTTP 422, un ciclo assente HTTP 404. La risposta `context` contiene per ciascuna delle sette misure (`temperature`, `specific_gravity`, `battery`, `gravity_velocity`, `accel_x/y/z`) i campioni originali `before` e `after`, oppure `null`. Sono i più vicini strettamente esterni alla finestra e realmente utilizzabili per quella misura, sempre della stessa pillola e fermentazione. Opzionali assenti e velocità esplicitamente non valide vengono saltati separatamente per serie.

Questo contesto prolunga i segmenti fino ai bordi quando esistono dati su entrambi i lati, anche senza acquisizioni interne. Le scale si adattano ai valori della sola curva visibile, compresi i bordi; non estrapolano oltre i campioni esistenti. I valori interpolati servono soltanto alla geometria della linea e al calcolo delle scale: non diventano letture, punti nei tooltip o righe ordinarie/esportabili. Le pagine dello storico mantengono il contratto precedente e il tooltip continua a mostrare un singolo campione originale.

Prove mirate: `./scripts/hackbrew test tests/integration/test_time_window.py tests/browser/test_time_window_dashboard.py`.

La dashboard distingue **Nessuna lettura**, **Lettura disponibile** e **Timeout di comunicazione superato**. Il tempo decorre dall'ultima ricezione della pillola sul server, usando il timeout globale delle Impostazioni e l'orario del server come riferimento. Una lettura con acquisizione antica appena ricevuta conferma il contatto corrente; l'orario di acquisizione originale resta visibile. Al superamento del timeout vengono conservati misure e orari reali. Non sono introdotte soglie né interruzioni per i gap del grafico.

Il collegamento live ha uno stato separato. Se si interrompe, la pagina conserva i valori e segnala la riconnessione automatica. Alla ripresa riceve un nuovo stato completo da MongoDB, recuperando anche le letture perse durante l'interruzione. Il recupero HTTP fornisce anche timeout, ultima ricezione e orario del server, così lo stato di comunicazione viene valutato anche quando il live non è ancora disponibile.

Con risposte lente, gli aggiornamenti automatici di card e dettaglio attendono il caricamento già in corso e accodano un solo recupero successivo. Cambiare ricerca, pagina o fermentazione sostituisce invece la richiesta precedente. La navigazione resta utilizzabile e un errore non viene trasformato in un elenco vuoto mentre si attende una nuova risposta valida.

Ogni connessione SSE legge MongoDB all'apertura e controlla le variazioni ogni secondo. Non usa notifiche in memoria come archivio. Gli eventi `reading` contengono lo stesso snapshot di `GET /api/readings/latest`, inclusi fermentazione e relativa lettura, soglia e `server_time` (secondi Unix). Il metadato `fermentation_reading_count`, ricavato dai campioni persistiti dell'attiva, permette di notificare anche una lettura precedente all'ultima: i grafici si aggiornano mentre i valori correnti restano corretti. La finestra dei dati grezzi conserva i campioni e i limiti disponibili all’apertura, indipendentemente dal live. I duplicati non aumentano il conteggio. Il browser usa il riferimento del server e il tempo trascorso per aggiornare lo stato anche senza nuovi eventi. Alla riconnessione viene sempre inviato lo stato persistito corrente, anche con `Last-Event-ID`: non è uno stream dello storico. Se MongoDB diventa irraggiungibile, lo stream invia `unavailable` e si chiude per consentire un nuovo tentativo; le connessioni inattive ricevono commenti di mantenimento.

Lo snapshot include anche `registry_revision`: le modifiche persistite al registro e gli avvii/termini dei cicli fanno riconciliare il browser anche quando avvengono fra due controlli live e il contenuto finale torna uguale al precedente. Una risposta HTTP intermedia non può così lasciare una pillola indicata come occupata dopo il termine. Il contratto del bridge conserva la propria revisione opaca basata sul contenuto operativo.

## Indisponibilità e ripresa

Quando MongoDB non è disponibile, letture, avvio e termine restituiscono HTTP 503 con una spiegazione. Un invio non salvato non viene confermato come riuscito e lo stream non invia una lettura inventata. La dashboard conserva gli eventuali valori già caricati con il loro vero istante di acquisizione; l'età continua a essere valutata senza trasformare un caricamento fallito in una nuova misura. Se non ha ancora ricevuto uno stato valido, indica che il monitoraggio non è disponibile e attende i dati prima di proporre l'avvio di una fermentazione.

Quando il collegamento live riprende, la pagina rilegge anche l'elenco delle concluse e lo storico selezionato, mantenendo fermentazione scelta e finestra delle letture. Un caricamento storico fallito può essere ritentato anche con il pulsante **Riprova storico**. Le operazioni di avvio o termine fallite non vengono eseguite automaticamente alla riconnessione: lo stato salvato rimane visibile e l'operazione può essere riprovata.

Ripristina i servizi con `./scripts/hackbrew up` se erano stati fermati. Dopo il ritorno di MongoDB, una nuova acquisizione valida riprende il monitoraggio sullo stesso volume. Il gateway esterno attuale può eliminare un messaggio dopo un invio fallito: HackBrew non ricostruisce quelle letture e non aggiunge buffer o ritrasmissioni al gateway.

Per osservare il protocollo, in un terminale separato:

```sh
curl --no-buffer http://localhost:8080/api/readings/events
```

## Sviluppo

```sh
./scripts/hackbrew dev
```

Apri **http://localhost:5173** per l'interfaccia con ricaricamento automatico. FastAPI resta disponibile sulla porta 8080 e viene ricaricato quando cambia il codice Python. Vite inoltra le richieste all'API attraverso la rete Docker.

## Build e controlli

```sh
./scripts/hackbrew build
./scripts/hackbrew format
./scripts/hackbrew format-check
./scripts/hackbrew lint
./scripts/hackbrew typecheck
./scripts/hackbrew test
./scripts/hackbrew test-recovery
```

`format` applica Ruff e Prettier ai file di codice. `lint` usa Ruff ed ESLint. `typecheck` usa mypy e vue-tsc. Ogni strumento viene eseguito in Docker.

Le immagini di base e di MongoDB sono fissate tramite digest. Le dipendenze npm sono risolte nel lockfile; le dipendenze Python, incluse quelle transitive, sono fissate nei file `requirements.lock` e `requirements-dev.lock`. Quando si aggiornano le dipendenze dirette, vanno rigenerati e verificati anche i rispettivi lockfile in Docker.

Il lockfile npm include una versione corretta di `minimatch` tramite override per [GHSA-g3hv-75wg-m249](https://github.com/advisories/GHSA-g3hv-75wg-m249), in attesa che i pacchetti di lint aggiornino i propri intervalli di dipendenza.

Per eseguire tutti i controlli:

```sh
./scripts/hackbrew check
```

Per un solo file o un singolo caso:

```sh
./scripts/hackbrew test tests/integration/test_readings.py
./scripts/hackbrew test tests/integration/test_readings.py -k older
./scripts/hackbrew test tests/browser/test_navigation_dashboard.py
./scripts/hackbrew test tests/browser/test_archive_detail.py
./scripts/hackbrew test tests/browser/test_creation_wizard.py
./scripts/hackbrew test tests/browser/test_dashboard.py
./scripts/hackbrew test tests/integration/test_live_readings.py
./scripts/hackbrew test tests/browser/test_live_dashboard.py
./scripts/hackbrew test tests/integration/test_fermentations.py
./scripts/hackbrew test tests/browser/test_fermentation_dashboard.py
./scripts/hackbrew test tests/integration/test_history.py
./scripts/hackbrew test tests/browser/test_history_dashboard.py
./scripts/hackbrew test tests/browser/test_history_pages.py
./scripts/hackbrew test tests/integration/test_chart_readings.py tests/browser/test_combined_chart.py
./scripts/hackbrew test tests/integration/test_delivery.py
./scripts/hackbrew test tests/browser/test_delivery_dashboard.py
./scripts/hackbrew test tests/integration/test_pills.py
./scripts/hackbrew test tests/browser/test_pills_dashboard.py
./scripts/hackbrew test tests/integration/test_pill_management.py tests/browser/test_pill_management_dashboard.py
./scripts/hackbrew test-registry-upgrade
./scripts/hackbrew test tests/integration/test_parallel_fermentations.py
./scripts/hackbrew test tests/browser/test_parallel_dashboard.py
./scripts/hackbrew test tests/integration/test_bridge.py tests/browser/test_bridge_dashboard.py
./scripts/hackbrew test tests/integration/test_thermal_devices.py tests/integration/test_thermal_contract.py
./scripts/hackbrew test tests/browser/test_thermal_devices_dashboard.py
./scripts/hackbrew test tests/integration/test_settings.py tests/integration/test_timeout_configuration.py
./scripts/hackbrew test tests/browser/test_settings_dashboard.py
./scripts/hackbrew test tests/integration/test_heating.py
./scripts/hackbrew test tests/browser/test_heating_dashboard.py
./scripts/hackbrew test tests/integration/test_thermal_regulation.py
./scripts/hackbrew test tests/browser/test_thermal_regulation_dashboard.py
```

La suite invia messaggi HTTP all'applicazione reale, usa MongoDB reale e verifica la dashboard con Chromium tramite Playwright. I test configurano timeout brevi tramite l'API pubblica; il test browser avanza il tempo per verificare la scadenza senza attese reali. I test delle impostazioni coprono monitoraggi attivi, salvataggio fallito, revisioni concorrenti, conferme discordanti o ritardate, indisponibilità e recupero. I test live verificano anche la riconnessione dopo un'interruzione di rete. I test dello storico creano fermentazioni distinguibili, verificano selezione e reload e percorrono oltre 200 campioni senza perderne i valori. I test di consegna coprono invii ripetuti e concorrenti, valori distinti allo stesso timestamp, letture fuori ordine e confini tra due fermentazioni.

Le prove del bridge avviano il vero eseguibile del gateway con input BLE deterministici, attraverso lo stesso ricevitore e parser usato con l'adattatore. Verificano HTTP reale, sincronizzazione automatica, due pillole visibili nel browser, duplicati separati, accelerazioni con segno, qualità della velocità e consegne fallite senza retry. Il gateway non diventa un servizio applicativo obbligatorio.

**La repository del gateway è privata.** Prima di `test`, `test-recovery`, `test-registry-upgrade` o `check`, scegli una delle modalità: usa una checkout a cui hai accesso con `export HACKBREW_GATEWAY_SOURCE=/percorso/assoluto/RaptPillGateway-ble-http` (per riprodurre la consegna, commit `de4cd6395b67b97f154fe0ed6f5cd8fa82a35e90`), oppure esporta `HACKBREW_GATEWAY_TOKEN` con una credenziale GitHub autorizzata alla lettura della repository. Con GitHub CLI già autenticata puoi usare `export HACKBREW_GATEWAY_TOKEN="$(gh auth token)"`. Questa seconda modalità scarica il commit fissato in Compose e passa il token solo come secret di build, senza salvarlo nell'immagine o nella configurazione dei servizi. Non inserire credenziali negli URL. `up`, `dev`, build applicativa, lint e typecheck non richiedono il gateway. La [guida](docs/integrations/rapt-gateway.md) dettaglia entrambe le opzioni.

Il controllo `./scripts/hackbrew test-registry-upgrade`, incluso anche in `test` senza argomenti e `check`, prepara un database standalone con record del formato precedente, lo converte a replica set sullo stesso volume, applica rinomina/rimozione e crea un ciclo con le nuove transazioni. Ricrea poi i container mantenendo il volume e verifica attraverso HTTP identità, storico, diagnostica, bridge e recupero esplicito di un MAC rimosso. La preparazione del solo formato precedente avviene nel database di test; le asserzioni osservano esclusivamente le API. La prova usa un progetto Compose temporaneo dedicato e rimuove solo il proprio volume.

La stessa prova include il precedente registro termico e l'indice univoco degli indirizzi: verifica l'aggiornamento delle istantanee storiche, rinomina/cambio indirizzo, rimozione persistente e riuso di un indirizzo archiviato con una nuova identità. Per le sole modifiche termiche usa `./scripts/hackbrew test tests/integration/test_thermal_management.py tests/browser/test_thermal_management_dashboard.py`.

Il controllo completo conserva fuori dall'applicazione snapshot JSON e riavvia realmente l'applicazione sullo stesso volume di test in due scenari. Il primo prepara il vincolo globale della #9 e verifica la sua sostituzione con quello per pillola, senza perdere registrazioni, ciclo o letture. Il secondo salva due fermentazioni attive e una conclusa, verificando dopo il riavvio assegnazioni, misure, deduplicazione concorrente, storico e download CSV in Chromium e vincoli di riuso per pillola. Tutte le asserzioni osservano API e browser; la preparazione degli indici precedenti è confinata al solo database di test.

La stessa prova di riavvio conserva il timeout globale modificato e una configurazione termica ancora in attesa: il recupero conferma lo stesso comando persistito, senza comandi di modo, con identica durata su tutti e tre i simulatori. La prova di guasto reale a MongoDB include lettura e modifica delle impostazioni, elenchi del registro/bridge e modifiche/rimozioni delle pillole, che devono restituire HTTP 503.

Il controllo completo esegue inoltre le prove operative disponibili separatamente con `./scripts/hackbrew test-recovery`. Oltre ai recuperi dei singoli comportamenti, lo scenario completo mantiene due fermentazioni regolate e una in solo monitoraggio, un vero bridge con input BLE deterministici e due browser aperti su intervalli storici fissi. Interrompe rete, MongoDB e server, ricrea i container sullo stesso volume e verifica indipendenza, isteresi, cronologia, revisioni del timeout, OFF pendenti e conclusioni definitive. I messaggi rifiutati durante i guasti non vengono ritrasmessi. `./scripts/hackbrew test-recovery assembled` esegue soltanto questo scenario; `./scripts/hackbrew test tests/browser/test_assembled_monitoring.py` verifica le riconnessioni di rete su desktop e telefono.

La [matrice di accettazione della console A](docs/operations/issue-31-acceptance.md) riporta la copertura integrata di aggiornamento, registro, creazione, bridge, recupero, Archivio e CSV.

La [guida alla verifica e dimostrazione](docs/operations/verification-and-demo.md) descrive le fasi automatiche, le schermate `ripresa-integrata-{prima,guasto,recupero}-{1440,390}.png` e un percorso dal primo avvio in un progetto Docker separato fino a registrazione, bridge, grafico, impostazioni, termine e recupero. Distingue i risultati software dalle future prove con hardware reale.

La procedura usa soltanto progetti `hackbrew-tests-*` e i rispettivi volumi isolati. Un coordinatore esterno interrompe e ripristina i servizi mentre il browser rimane aperto nel container dei test; il container applicativo non espone controlli speciali per i test. Non servono credenziali applicative, hardware o dati di produzione; per la sorgente privata del bridge valgono le modalità di accesso descritte sopra. `./scripts/hackbrew test <file o argomenti pytest>` esegue soltanto i casi selezionati, mentre `test` senza argomenti e `check` includono anche riavvio e prova di indisponibilità.

Ogni esecuzione crea un progetto Compose distinto con database e volume di test isolati. La pulizia tra i casi rimuove i documenti mantenendo gli indici dell'applicazione; al termine vengono rimossi soltanto i container e il volume di quella esecuzione. I test non richiedono una pillola, un gateway fisico o l'accesso al volume dell'applicazione. Le prove usano il codice reale del gateway privato: la modalità checkout locale non richiede credenziali durante il build.

Le prove browser salvano schermate desktop/telefono in `artifacts/`, esclusa da Git. Le immagini `pillole-1440.png` e `pillole-390.png` mostrano il registro; `fermentazioni-parallele-1440.png` e `fermentazioni-parallele-390.png` mostrano card e dettaglio di cicli indipendenti.

Le immagini `impostazioni-timeout-{1440,390}.png` mostrano impostazioni globali e conferme dei dispositivi.

Le immagini `riscaldamento-{1440,390}.png` mostrano la regolazione del riscaldamento. I relativi test coprono soglie e uguaglianze, isteresi, avvii concorrenti, rinnovi, scadenze, guasti, fine definitiva, prenotazione fino alla conferma OFF e recupero; usano soltanto API pubbliche, browser, MongoDB e simulatori HTTP. Le prove operative Docker arrestano realmente il server durante il riscaldamento e verificano lo spegnimento autonomo e il recupero di un termine con OFF pendente.

Le immagini `termoregolazione-{cooling,heating_cooling,combined}-{1440,390}.png` mostrano i nuovi assetti. I test coprono commutazione con OFF confermato, guasto di un solo dispositivo, rilascio parziale e riuso, oltre al riavvio reale con due dispositivi. Il controllo operativo prepara il precedente formato della #16 nel solo database di test e ne verifica l'aggiornamento tramite API e simulatore. I nuovi dati non vengono azzerati durante l'aggiornamento.

Le prove del grafico usano API HTTP e browser per verificare tutte le quantità, precisione, flag di qualità, valori mancanti, timestamp uguali, invii fuori ordine e aggiornamenti di fermentazioni diverse. La legenda conserva la scelta durante il live; il tooltip riporta un campione coerente. `grafico-combinato-{1440,390}.png` mostra le sette serie e `linea-campioni-distanti-{1440,390}.png` isola il tracciato tra due letture distanti tre giorni. Il test controlla il bitmap realmente disegnato nella zona fra i campioni: soli marcatori non soddisfano la verifica. Non ispeziona gli oggetti interni di Chart.js.

## Struttura

```text
src/hackbrew/          Applicazione FastAPI e gestione delle letture
src/frontend/         Applicazione Vue, configurazione e lockfile npm
tests/integration/    Verifiche attraverso l'API HTTP
tests/browser/        Verifiche della dashboard nel browser
tests/check_restart.py Verifica operativa di persistenza al riavvio
tests/check_recovery.py Verifica operativa HTTP/browser delle indisponibilità
scripts/hackbrew      Comandi di progetto eseguiti tramite Docker
scripts/check-recovery Coordinamento dei guasti nel solo progetto di test
docs/                 Specifica, glossario operativo e piano dei ticket
compose.yaml          Applicazione e strumenti
compose.dev.yaml      Configurazione di sviluppo
compose.test.yaml     Ambiente di test isolato
Dockerfile            Build multi-stage e immagini di sviluppo e test
```

La terminologia è definita in [GLOSSARY.md](GLOSSARY.md); il formato del gateway e le fonti sono descritti nella [documentazione dell'integrazione](docs/integrations/rapt-gateway.md).
