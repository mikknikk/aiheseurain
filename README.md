# Aiheseurain

Aiheseurain seuraa määriteltyjä aiheita ja julkaisee ulkoisen raportintuottajan tuottamia raportteja.

## Repositoriot

- **Aiheseurain** (`mikknikk/aiheseurain`): seurantojen rekisteri, tehtäväjono, ohjeet, käsittelyskriptit ja aihekohtaiset rekisterit.
- **Inbox** (`mikknikk/aiheseurain-inbox`): raportintuottajan toimitukset ja tehtävätilannekuvat.
- **Arkisto** (`mikknikk/aiheseurain-archive`): käsitellyt toimitukset ja epäonnistuneiden yritysten auditointitiedot.
- **Julkaisut** (`mikknikk/aiheseurain-publications`): aihe-/tehtävätyyppikohtaiset ja monitorikohtaiset RSS-syötteet sekä syöteindeksi.

GitHub-yhteyksien nimet tarkoittavat yhteyksiä, eivät repositorioita.

## Prosessi

1. `tasks/monitors.json` määrittää seurannat. Tehtäväkierto muodostaa aktiivisista seurannoista jonon ja aktiivisen tehtävän.
2. Tehtäväkierto kopioi `tasks/current-task.json`- ja `tasks/completed-tasks.json`-tilannekuvat Inboxin juureen.
3. Raportintuottaja lukee molemmat tilannekuvat samasta Inbox-commitista sekä tehtäväkohtaiset ohjeet tästä repositoriosta.
4. Raportintuottaja toimittaa tehtäväkansion `/<task_id>/`. `.task.json` sisältää tehtävän tilannekuvan. Onnistunut toimitus merkitään `task-completed)-tiedostolla ja epäonnistunut `task-failed)-tiedostolla.
5. Inbox-workflow käynnistyy marker-tiedoston muutoksesta, 15 minuutin varmistusajastuksesta tai manuaalisesti. Se validoi ja arkistoi toimituksen.
6. Onnistuneen raportin RSS-item julkaistaan. `no-report` on normaali onnistunut tulos: RSS-itemiä ei julkaista, mutta tehtäväkierto voi edetä.
7. Näytös-, TV-esitys- ja bingotoimitukset päivittävät lisäksi tämän repositorion aihekohtaisia JSON-rekistereitä.
8. Tehtäväkierto validoi arkistoidun tehtävän ja päivittää seuranta- ja tehtävätilannekuvat.

## Tehtävätilannekuvat

Avoimen tehtävän lähde on `tasks/current-task.json), valmistumishistoria `tasks/completed-tasks.json), jono `tasks/task-queue.json) ja pysyvät seurannat `tasks/monitors.json). Inboxin juuritason tilannekuvat ovat raportintuottajan lukukopiot; lähdetiedostot säilyvät tässä repositoriossa.

## Julkaisut

Aihe-/tehtävätyyppikohtaiset koontisyötteet ovat Julkaisurepositoriossa polussa `feeds/<topic_id>/<task_type_id>.xml). RSS-itemin `category domain="monitor")-arvo yksilöi seurannan. Julkaisurepositorio muodostaa lisäksi `feeds/monitors/<monitor_id>/feed.xml)-syötteet ja `feeds/index.json)-indeksin.

## Keskeiset skriptit

- `scripts/process_inbox_delivery.py): toimituksen validointi, arkistointi ja RSS-julkaisun valmistelu.
- `scripts/archive.py): arkistopolkujen yhteinen käsittely.
- `scripts/update_task_queue.py`: tehtävän valmistuminen ja jonon täsmäytys.
- `scripts/update_screening_registry.py`, `scripts/update_tv_registry.py), `scripts/update_bingo_registry.py): rekisteripäivitykset.
- `scripts/notification_events.py` ja `scripts/send_notifications.py`: ilmoitusten tunnistus ja lähetys.

Lisätietoja: [ilmoitukset](docs/notifications.md) ja [monitor-tunniste sekä tehtäväkierto](docs/monitor-id-suunnitelma.md).
