# Yhteisen tehtäväjonon suoritusmalli

## Vastuu ja nykyinen toteutusraja

Seuranta- ja ylläpitotehtävät käyttävät yhtä yhteistä sarjallista jonoa. Tässä vaiheessa toteutettu `scripts/task_queue.py` sisältää puhtaasti deterministiset valinta-, trigger-, määräaika- ja uudelleenyrityssäännöt. Se ei tee GitHub-kirjoituksia, muodosta tehtäväpyyntöä eikä muuta instanssin määrityksiä. Tämä erottelu mahdollistaa sääntöjen testaamisen ennen kuin instanssin tilan atominen päivitys otetaan käyttöön.

Kanoninen aktiivinen tehtävä pysyy instanssin `data/tehtava.json`-tiedostossa. Erillistä tehtävän etenemisen, jonon tai lukituksen tilatiedostoa ei lisätä. Ajohistoria ja tapahtumat säilyvät suunnitelman mukaisissa `runs/{run_id}/run.json`- ja `events.jsonl`-tiedostoissa.

## Hyväksytyt instanssi- ja käynnistystietosopimukset

Seuraavat sopimukset on hyväksytty 1.12.2026, mutta niiden instanssi-integraatio on vielä toteuttamatta:

- Tracking-määrityksen `initial_due_at` on ensimmäinen suunniteltu erääntymishetki. `interval` määrittää seuraavat erääntymiset suunnitellun aikataulun perusteella; toteutuneen ajon kesto ei siirrä seuraavaa erääntymistä.
- `config/instance.json` sisältää jonon reiluusasetuksen `queue_policy.fairness.max_consecutive_same_class`. Se määrittää saman luokan peräkkäisten valintojen enimmäismäärän, kun molemmissa luokissa on kelpoisia ehdokkaita. Luokan sisällä järjestys on `due_at` nousevasti ja tasatilanteessa vakaa tunniste.
- Tehtävätyypin ja ylläpitotehtävän määrityksissä on suoritusvaiheittainen `execution_policy`, joka määrittää määräajat ja teknisten, idempotenttien uudelleenyritysten rajat sekä viiveet. Arvot ovat konfiguroitavia. Sovellettava politiikka tallennetaan tehtäväpyynnön `resolved_config`-snapshotiin.
- Manuaalinen ylläpitopyyntö tallennetaan omaksi yksilölliseksi tiedostokseen `data/maintenance-requests/{request_id}.json`. Pyyntöä ei poisteta kulutuksen jälkeen; sen `request_id` ja käsittelyn `run_id` kirjataan ajohistoriaan kaksoiskäsittelyn estämiseksi.
- Event-triggerit lukevat kanonista `events.jsonl`-historiaa. Kulutettu `event_id` tallennetaan käsittelevän ajon tietoihin ja deduplikoidaan myöhemmissä valinnoissa.
- Jonotustyönkulku käyttää instanssikohtaista Actions concurrency -ryhmää (`cancel-in-progress: false`). Varsinainen tilanvaraus tehdään Git fast-forward/CAS -päivityksellä odotettua HEAD-revisiota vasten. Kilpailutilanteessa luetaan uusi tila ja lasketaan valinta uudelleen.

`data/tehtava.json` säilyy ainoana aktiivisen tehtävän lähteenä. Erillistä jonon tai lukituksen tilatiedostoa ei lisätä. Aiheiden, ylläpitotehtävien, lähteiden tai ajastusten aktivointi ei sisälly näihin päätöksiin.

## Kelpoisuus ja reilu valinta

Ehdokas normalisoidaan ohjauskerroksessa seuraaviin kenttiin:

| Kenttä | Merkitys |
|---|---|
| `candidate_id` | Vakaa tunniste valintaa ja testattavuutta varten |
| `task_class` | `tracking` tai `maintenance` |
| `due_at` | Suunniteltu erääntymishetki offsetillisena ISO 8601 -aikana |
| `expires_at` | Valinnainen viimeinen kelpoisuushetki |
| `eligible` | Määritysten ja triggerin jälkeen laskettu kelpoisuus |

Vanhentuneet ehdokkaat palautetaan erillään valittavasta tehtävästä eikä niitä käynnistetä. Tulevaisuudessa erääntyvät ja kelvottomat ehdokkaat ohitetaan. Virheelliset ehdokkaat raportoidaan erikseen eivätkä ne estä muiden valintaa.

Kun molemmissa luokissa on kelpoisia ehdokkaita, saman luokan peräkkäisten tehtävien enimmäismäärä on konfiguroitava. Kun raja täyttyy, valitaan toinen luokka. Jos toisessa luokassa ei ole kelpoisia ehdokkaita, käytettävissä olevan luokan tehtävät voivat jatkua. Luokan sisällä valitaan vanhin `due_at`; tasatilanne ratkaistaan vakaalla tunnisteella. Tehtävän määräaika ei ohita luokkien reiluussääntöä.

## Maintenance-triggerit

- `scheduled`: ehdokas kelpaa vain, kun ajastuksen tulkinnut kutsuva ohjauskerros antaa `scheduled_due=true`. Tämä moduuli ei tulkitse cron-syntaksia eikä oleta ajastuksen toteutuneen.
- `event`: vaatii täsmäävän `event_type`- ja yksilöivän `event_id`-tapahtuman. Jo kulutettu tapahtumatunniste hylätään duplikaattina.
- `manual`: vaatii eksplisiittisen `request_id`-pyynnön, oikean `maintenance_task_id`-tunnisteen ja määrityksessä nimetyn `requester_id`-tunnisteen. Pelkkä käytössä oleva maintenance-määritys ei muodosta manuaalista käynnistystä.

Manuaalisten pyyntöjen tiedostomuoto ja tapahtumatriggerien kanoninen lähde sekä kulutettujen tunnisteiden jäljitettävyys on nyt hyväksytty. Ajastuksen tulkinta, cron-syntaksin sallittu osajoukko ja sen kytkentä GitHub Actions -käynnistykseen toteutetaan ja testataan erikseen. Tällä hetkellä instanssin esimerkkitehtävä on poissa käytöstä, eikä manuaalisia tai tapahtumapyyntöjä ole luotu.

## Määräajat ja uudelleenyritykset

Määräaika on offsetillinen aikaleima. Sen täyttyminen on inklusiivinen: hetkellä `now >= deadline_at` tila on `timed_out`. Timeout on vastaanottajan havainto, ei tuottajan `failed`-tulos.

Tekninen uudelleenyritys on sallittu vain tilapäiselle virheelle, kun toistettava toimenpide on idempotentti ja yritysraja ei ole täyttynyt. `max_attempts` sisältää alkuperäisen yrityksen. Viive kasvaa konfiguroidulla kertoimella, rajataan enimmäisviiveeseen ja jitter lasketaan deterministisesti `run_id`-, `attempt_id`- ja yritysnumeron perusteella. Jos seuraava yritys osuisi määräajan päälle tai sen jälkeen, yritystä ei ajoiteta.

Tämä tekninen retry koskee saman ajon toimituksen/vastaanoton/validoinnin/julkaisun jatkamista samalla `run_id`-tunnisteella. Raportintuottajan tutkimustyötä ei käynnistetä uudelleen automaattisesti. Uusi varsinainen tehtävän suoritus saa uuden `run_id`-tunnisteen.

## Sarjallisuus ja atomisuus

GitHub Actionsin instanssikohtainen `concurrency`-ryhmä estää saman jonotustyönkulun rinnakkaiset ajot ja käyttää `cancel-in-progress: false`-asetusta. Reiluuden peräkkäislaskuri voidaan johtaa kanonisesta ajohistoriasta; erillistä jonon tilatiedostoa ei lisätä. Tämä concurrency ei yksin suojaa muilta työnkuluilta tehtyjä Git-kirjoituksia. Kanonisen tehtävän muodostamisen on siksi käytettävä Gitin fast-forward/CAS-käyttäytymistä: lue instanssin tarkka HEAD, validoi aktiivinen tehtävä ja historia, muodosta muutokset samaan commit-pakettiin ja työnnä commit vain, jos odotettu HEAD on edelleen sama. Jos push hylätään HEAD-kilpailun vuoksi, lue uusi tila ja laske valinta uudelleen; älä yritä kirjoittaa vanhaa tehtäväpyyntöä uudelleen.

Git-commitin atomisuus suojaa tiedostojen keskinäistä päivitystä, mutta ei korvaa työnkulkujen käyttöoikeuksien rajaamista. Ennen live-integraatiota on varmistettava, että jonotustyönkulku on ainoa aktiivisen tehtävän kirjoittaja ja että myöhemmät vastaanotto-/käsittelytyönkulut noudattavat samaa sarjallisuutta.

## Testaus

Suorita:

```bash
python -m unittest tests.test_task_queue -v
```

Testit kattavat luokkien peräkkäisrajan, luokan sisäisen ikäjärjestyksen, tulevat ja vanhentuneet ehdokkaat, virheelliset ehdokkaat, tasatilanteet, maintenance-triggerit, määräajan sekä retry-rajojen ja deterministisen jitterin.
