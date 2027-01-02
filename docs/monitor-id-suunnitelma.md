# Monitor-tunniste ja seurantojen tehtäväkierto

Tämä dokumentti kuvaa nykyistä toteutusta (2.1.2027), ei alkuperäistä suunnitelmatilannetta.

## Pysyvä seurantaidentiteetti
- `tasks/monitors.json` on seurantojen määrittelyrekisteri (schema_version 1).
- Jokaisella seurannalla on yksilöllinen `monitor_id`, `topic_id`, `task_type_id`, `display_name`, `profiles` ja `active`.
- Käytössä oleva tunniste muodostetaan muodossa `<topic_id>_<task_type_id>[_<profile_id>...]`. Profiilit liitetään järjestyksessä alaviivoilla; tyhjä lista ei lisää loppualaviivaa.
- Tunniste säilyy näyttönimen tai profiilivalintojen muuttuessa. Rekisterimerkintää ei fyysisesti poisteta eikä tunnistetta kierrätetä.
- Profiileista ei tallenneta versiohistoriaa. Tehtävätilannekuvaan kopioidaan muodostushetken profiiliviittaukset.

## Tehtävät ja jono
- `tasks/current-task.json` sisältää aktiivisen tehtävän, `tasks/task-queue.json` odottavat tehtävät ja `tasks/completed-tasks.json` valmistumishistorian.
- `task_id` muodostetaan monitor-tunnisteesta, Suomen paikallisajan aikaleimasta ja yksilöivästä suffiksista. Uusi kierros saa uuden tunnisteen; saman tehtävän uudelleenyritys säilyttää alkuperäisen tunnisteen.
- Samalle monitorille ei sallita useita keskeneräisiä tehtäviä.
- `scripts/update_task_queue.py` validoi aktiivisen tehtävän, jonon ja monitorirekisterin sekä täsmäyttää jonon aktiivisiin seurantoihin. Aktiiviselle seurannalle muodostetaan yksi jonotehtävä; epäaktiivisen jonotehtävä poistetaan ja tauotetun jakson alku säilytetään `resume_period_start`-kentässä.
- `period_start` kuuluu uutisraporttien jaksotukseen; muille tehtävätyypeille se normalisoidaan arvoon `null`.
- `no-report` on normaali onnistunut tulos, ei virhe. Se voi päättää tehtäväkierroksen ilman RSS-julkaisua.
- Arkistoidun tehtävän identiteetti ja metatiedot tarkistetaan ennen jonon etenemistä.

## Inbox-toimitusketju
- Inboxin toimituskansio on `/<task_id>/`; sen `.task.json` on tehtävän tilannekuva.
- Onnistunut tuottajan toimitus merkitään `task-completed`-tiedostolla. Epäonnistunut toimitus merkitään `task-failed`-tiedostolla.
- Inbox-workflow käynnistyy marker-muutoksesta, 15 minuutin ajastuksesta tai manuaalisesta käynnistyksestä.
- Käsittely validoi toimituksen, arkistoi sen ja luo vakaan julkaisumetatiedon. RSS-item julkaistaan vain, jos toimituksessa on `item.xml`; `no-report`-toimitus käsitellään onnistuneesti ilman RSS-itemiä.
- Epäonnistuneet yritykset arkistoidaan erillisinä auditointitietoina; niitä ei merkitä valmiiksi eikä niiden perusteella edistetä tehtäväjonoa.
- Onnistuneen julkaisun tai `no-report`-käsittelyn jälkeen arkistoon lisätään `task-completed`-merkintä. Inboxista poistetaan vain käsitelty toimituskansio.

## Julkaisut ja rekisterit
- Aihe-/tehtävätyyppikohtainen koontisyöte sijaitsee polussa `feeds/<topic_id>/<task_type_id>.xml`.
- RSS-itemiin lisätään `category domain="monitor"`, jonka arvo on tehtävän `monitor_id`.
- Julkaisurepositorion generointiskripti kokoaa monitorikohtaiset syötteet polkuun `feeds/monitors/<monitor_id>/feed.xml` ja kirjoittaa `feeds/index.json`-indeksin. Myös luonnissa alustetut tyhjät monitorisyötteet säilytetään indeksin perusteella.
- Näytös-, TV-esitys- ja bingotehtävät päivittävät lisäksi Aiheseurain-repositorion aihekohtaisia rekistereitä. TV- ja bingorekistereissä tiedot voidaan erotella monitorin mukaan.

## Valvomo ja ilmoitukset
- Valvomon/API:n monitorihallinta tukee seurannan luontia, näyttönimen ja profiilien muokkausta sekä aktivointia/deaktivointia. Tunnistetta, aihetta tai tehtävätyyppiä ei voi muuttaa luomisen jälkeen; fyysistä poistamista ei tueta.
- API päivittää `tasks/monitors.json`-rekisteriä GitHub Contents API:n kautta. Palvelimen token tarvitsee Contents read/write -oikeuden ydinkoodirepoon.
- Ilmoitussäännöt voidaan rajata `monitor_id`-tunnisteella. RSS-julkaisujen monitor-tunniste luetaan `category domain="monitor"`-arvosta.
- Näytösrekisteri on aihekohtainen, joten se ei erottele saman aiheen useita rinnakkaisia näytösmonitoreita yhtä tarkasti kuin monitorikohtaiset RSS-syötteet.

## Testaus ja ylläpito
Ydinkoodirepositoriossa on automaattisia testejä muun muassa monitor-identiteetille, epäonnistuneen toimituksen uudelleenyritykselle, ilmoitustapahtumille sekä näytös-, TV- ja bingorekistereille. GitHub Actions -workflowt ajavat niihin liittyviä tarkistuksia. Testien läpäisy ja palvelimelle tehdyn deployn onnistuminen ovat erillisiä asioita.

Keskeiset toteutukset ovat `scripts/update_task_queue.py`, `scripts/process_inbox_delivery.py`, `scripts/archive.py`, rekisterien päivitysskriptit sekä ilmoitusskriptit.
