# Verifica integrata della console A

La #31 verifica la consegna integrata sul codice aggiornato del contributor, partendo dal commit `054f9df`. Riusa le prove delle singole funzionalità e aggiunge il percorso continuo dell'interfaccia e il confronto completo dei CSV dopo riconnessioni e riavvii. Le evidenze delle esecuzioni sono riportate nella PR della consegna. La parent #20 conserva il proprio contenuto e stato.

## Copertura dei criteri

| Garanzia | Prova osservabile |
| --- | --- |
| Aggiornamento con dati preesistenti | `test-registry-upgrade` conserva identità, storico e registro sullo stesso volume durante conversione standalone/replica set e ricreazione. `tests/check_restart.py` verifica vecchi indici, cicli, letture, impostazioni e riserve, includendo il CSV completo dello storico persistito dal browser. |
| Percorso completo della console | `tests/browser/test_console_journey.py` registra due pillole e un dispositivo dall'interfaccia, crea due fermentazioni con la procedura guidata e invia le letture con il bridge reale. Congela il grafico, interrompe il collegamento del browser, modifica la fascia e conclude il ciclo regolato. |
| OFF richiesto e confermato | Lo stesso percorso verifica che la rimozione resti bloccata durante OFF non confermato. Dopo la conferma rinomina e rimuove pillola e dispositivo; riapre il ciclo dall'Archivio e confronta tutte le colonne del CSV con le letture originali HTTP, conservando i nomi storici. L'altro ciclo rimane attivo. |
| Recupero di browser, database e server | `test-recovery assembled` conserva due viste congelate, interrompe rete, MongoDB e applicazione, quindi ricrea i servizi sul volume di test. Controlla stati sconosciuti, errori, cronologia e ripresa. Dopo ogni riconnessione confronta anche il CSV della finestra con le letture originali salvate prima dei guasti. |
| Timeout simmetrico e prenotazioni | Il recupero integrato verifica OFF autonomo degli attuatori, durate e revisioni desiderate/applicate, isteresi persistita e rifiuto di un vecchio ON. Il termine con OFF pendente conserva la prenotazione dopo la ricreazione dei servizi. |
| Archivio ed esportazione dopo recupero | Alla fine del recupero integrato, una pillola e un dispositivo vengono rinominati e rimossi dal registro. Entrambi i cicli regolati vengono riaperti dall'Archivio e ricaricati. Il CSV dell'intera fermentazione viene confrontato campo per campo con le letture HTTP, inclusi precisione, ricezione, identità, validità e accelerazioni. |
| Desktop, telefono e navigazione reale | Il percorso completo viene eseguito a 1440 e 390 pixel, mantiene selezione e serie dopo la riconnessione e verifica l'assenza dei comandi del prototipo. Le prove esistenti di navigazione, focus, cambi rapidi di pagina/periodo, conferme lente e registro restano nella suite completa. |

## Riproduzione

Configurare l'accesso alla sorgente privata del bridge come nella [guida operativa](verification-and-demo.md). Tutti i comandi usano gli strumenti Docker del progetto.

```sh
./scripts/hackbrew test tests/browser/test_console_journey.py
./scripts/hackbrew test tests/browser/test_assembled_monitoring.py
./scripts/hackbrew test-recovery assembled
./scripts/hackbrew check
```

Il primo comando attraversa i flussi della console; il secondo verifica rete e CSV sullo storico congelato. Il terzo esegue le interruzioni reali dei servizi e il recupero sullo stesso volume. `check` aggiunge formato, lint, tipi, tutte le prove HTTP/browser, aggiornamento del registro e persistenza al riavvio.

Le registrazioni e le modifiche passano attraverso interfaccia e API pubbliche; le letture attraversano il decoder reale del bridge con fixture BLE. Gli attuatori sono simulatori HTTP. Preparazione e pulizia dei dataset rimangono confinate ai progetti `hackbrew-tests-*`, al database `hackbrew_test` e ai loro volumi temporanei.

Le acquisizioni `console-journey-{1440,390}.png` e `ripresa-integrata-{prima,guasto,recupero}-{1440,390}.png` vengono generate in `artifacts/`. La [guida di verifica e dimostrazione](verification-and-demo.md) descrive il percorso manuale e le prove successive con hardware reale.
