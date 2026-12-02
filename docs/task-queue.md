# Yhteisen tehtäväjonon suoritusmalli

## Vastuu ja nykyinen toteutusraja

Seuranta- ja ylläpitotehtävät käyttävät yhtä yhteistä sarjallista jonoa. `scripts/task_queue.py` sisältää deterministiset valinta-, cron-, aikaväli-, määräaika- ja uudelleenyrityssäännöt. `scripts/instance_scheduler.py` lukee instanssin määritykset ja ajohistorian, muodostaa kelpoiset ehdokkaat, luo tehtäväpyynnön sekä kanonisen ajotietueen ja tapahtumahistorian. Skripti ei tee Git-kirjoituksia: ne tekee instanssirepon työnkulku atomisella commitilla. `scripts/git_cas_push.py` varmistaa fast-forward-edellytyksen ja toteuttaa odotettuun HEADiin sidotun compare-and-swap-pushin.

Nykyinen v1-jono käyttää kanonisena aktiivisena tehtävänä instanssin `main`-haaran `data/tehtava.json`-tiedostoa. V1:n run- ja tapahtumatiedot säilyvät `main`-haaran `runs/{run_id}/run.json`- ja `runs/{run_id}/events.jsonl`-tiedostoissa. V2:n tehtäväpyyntöjen muodostus ei ole osa tätä jonotusta: v2-tehtävät tallennetaan muuttumattomina `raportit-arkisto`-haaran `tasks/{run_id}/task.json`-polkuun ja niiden run-/events-tila samaan haaraan. V2:n revision-ero on kuvattu [tehtäväpyynnön tietosopimuksessa](task-request.md).

## Hyväksytyt instanssi- ja käynnistystietosopimukset

Seuraavat sopimukset on hyväksytty 1.12.2026 ja niiden ensimmäinen instanssi-integraatio on toteutettu:

- Tracking-määrityksen `initial_due_at` on ensimmäinen suunniteltu erääntymishetki, jonka UTC-offsetin on vastattava instanssin IANA-aikavyöhykettä. `interval` määrittää seuraavat erääntymiset ankkurista: minuutit ja tunnit ovat kuluneita aikoja, päivät, viikot ja kuukaudet paikallisen kalenterin välejä. Päivä- ja kuukausivälit säilyttävät paikallisen kellonajan kesä-/talviajan vaihtuessa; kuukauden viimeinen päivä rajataan tarvittaessa kohdekuukauden viimeiseen päivään. Ajon kesto ei siirrä aikataulua. Väliin jääneet erääntymiset tiivistetään yhdeksi viimeisimmäksi erääntymiseksi, eikä niitä ajeta takautuvana jonona.
- `config/instance.json` sisältää jonon reiluusasetuksen `queue_policy.fairness.max_consecutive_same_class` sekä atomisen kirjoituksen konfliktirajan `queue_policy.atomic_write.max_conflict_retries`. Reiluusraja määrittää saman luokan peräkkäisten valintojen enimmäismäärän, kun molemmissa luokissa on kelpoisia ehdokkaita. Luokan sisällä järjestys on vanhin `due_at` ensin ja tasatilanteessa vakaa tunniste. Molemmat arvot ovat instanssin konfiguraatiossa.
- Tehtävätyypin ja ylläpitotehtävän määrityksissä on suoritusvaiheittainen `execution_policy`, joka määrittää määräajat ja teknisten, idempotenttien uudelleenyritysten rajat sekä viiveet. Arvot ovat konfiguroitavia. Sovellettava politiikka tallennetaan tehtäväpyynnön `resolved_config`-snapshotiin.
- Manuaalinen ylläpitopyyntö validoidaan skeemaa `schemas/receiver/maintenance-request.schema.json` vasten ja tallennetaan omaksi yksilölliseksi tiedostokseen `data/maintenance-requests/{request_id}.json`. Pyyntöä ei poisteta kulutuksen jälkeen; sen `request_id` kirjataan käsittelevän ajon `trigger_consumption`-tietoihin, jolloin samaa pyyntöä ei käsitellä kahdesti.
- Event-triggerit lukevat kanonista `runs/{run_id}/events.jsonl`-tapahtumahistoriaa. Kulutettu `event_id`, tapahtumatyyppi ja lähdeajon `source_run_id` tallennetaan käsittelevän ajon `trigger_consumption`-tietoihin ja deduplikoidaan myöhemmissä valinnoissa. Käynnistysvalidointi varmistaa, että lähdeajon tapahtumatiedosto on säilynyt muuttumattomana tehtäväpyynnön lähtörevision jälkeen.
- Instanssirepon `queue-check.yml` käynnistetään ulkoisella cronilla 15 minuutin välein ja tarvittaessa manuaalisesti `workflow_dispatch`-tapahtumalla. Työnkulussa ei ole GitHub Actions `schedule`-käynnistystä. Ulkoisen cronin välin tulee vastata `queue_policy.check_interval_minutes`-asetusta. Työnkulku käyttää instanssikohtaista Actions concurrency -ryhmää (`cancel-in-progress: false`). Varsinainen tilanvaraus tehdään Git fast-forward/CAS -päivityksellä odotettua HEAD-revisiota vasten. Konfliktin jälkeen luetaan uusi tila ja lasketaan valinta uudelleen konfiguroitujen yritysrajojen puitteissa.

`data/tehtava.json` säilyy ainoana aktiivisen v1-tehtävän lähteenä. `runs/{run_id}/run.json` sisältää tehtävän elinkaaren ja kulutetun triggerin. `runs/{run_id}/events.jsonl` säilyttää tapahtumat. Manuaalipyyntöjä ei poisteta käsittelyn jälkeen. Erillistä jonon tai lukituksen tilatiedostoa ei lisätä. Esimerkkiaihe ja esimerkin ylläpitotehtävä pysyvät poissa käytöstä; työnkulun ajastus ei itsessään aktivoi niitä.

## Kelpoisuus ja reilu valinta

Ehdokas normalisoidaan ohjauskerroksessa seuraaviin kenttiin:

| Kenttä | Merkitys |
|---|---|
| `candidate_id` | Vakaa tunniste valintaa ja testattavuutta varten |
| `task_class` | `tracking` tai `maintenance` |
| `due_at` | Suunniteltu erääntymishetki offsetillisena ISO 8601 -aikana |
| `expires_at` | Valinnainen viimeinen kelpoisuushetki |
| `eligible` | Määritysten ja triggerin jälkeen laskettu kelpoisuus |

Vanhentuneet ehdokkaat palautetaan erillään valittavasta tehtävästä eikä niitä käynnistetä. Tulevaisuudessa erääntyvät ja kelvottomat ehdokkaat ohitetaan. Yksittäisen aihe-, ylläpitotehtävä- tai manuaalipyyntötiedoston validointivirhe ohittaa vain kyseisen ehdokkaan; tiedostopolku ja virheen syy tallennetaan jonotarkistuksen `rejected_candidates`-kenttään. Yleiset virheet, kuten lähderekisterin, jonopolitiikan tai kanonisen ajohistorian eheysvirheet, pysäyttävät valinnan turvallisesti.

Kun molemmissa luokissa on kelpoisia ehdokkaita, saman luokan peräkkäisten tehtävien enimmäismäärä on konfiguroitava. Kun raja täyttyy, valitaan toinen luokka. Jos toisessa luokassa ei ole kelpoisia ehdokkaita, käytettävissä olevan luokan tehtävät voivat jatkua. Luokan sisällä valitaan vanhin `due_at`; tasatilanne ratkaistaan vakaalla tunnisteella. Tehtävän määräaika ei ohita luokkien reiluussääntöä. Jos aktiivisen tehtävän määräaika saavutetaan, ajotietueen `task_lifecycle` merkitään `expired`, vastaanottajan `receiver_status` ja ajon `outcome` merkitään `timed_out`, `task_expired`-tapahtuma lisätään ja aktiivinen tehtävä vapautetaan.

## Maintenance-triggerit

- `scheduled`: ylläpitomäärityksen `schedule` on viisikenttäinen numeerinen cron-lauseke. Tuetut kenttämuodot ovat yksittäiset arvot, `*`, pilkuilla erotetut listat, välit ja askelvälit. Viikonpäivissä 0 ja 7 tarkoittavat sunnuntaita. Jos sekä kuukauden päivä että viikonpäivä on rajattu, käytetään cronin OR-sääntöä. Lauseke tulkitaan instanssin IANA-aikavyöhykkeessä; olemattomia kesäaikasiirtymän kellonaikoja ei ajeta. Viimeisin erääntynyt slotti käsitellään kerran, eikä väliin jääneitä ajastuksia toisteta.
- `event`: vaatii täsmäävän `event_type`- ja yksilöivän `event_id`-tapahtuman. Jo kulutettu tapahtumatunniste hylätään duplikaattina.
- `manual`: vaatii skeeman mukaisen manuaalipyynnön, yksilöllisen `request_id`-tunnisteen, oikean `maintenance_task_id`-tunnisteen, pyytäjän tunnisteen ja perustelun. Pyytäjää ei lukita ylläpitotehtävän määritykseen, vaan se tallennetaan pyyntöön.

Manuaalisten pyyntöjen tiedostomuoto, cron-tulkinta ja tapahtumatriggerien kanoninen lähde on toteutettu ja testattu. Ulkoinen cron käynnistää jonotarkistuksen tavoitellusti 15 minuutin välein; ajastuksen viivästyminen ei muodosta takautuvaa tehtäväjonoa. Instanssissa ei ole aktivoitu esimerkkiaihetta tai esimerkin ylläpitotehtävää eikä luotu manuaalipyyntöjä.

## Määräajat ja uudelleenyritykset

Määräaika on offsetillinen aikaleima. Sen täyttyminen on inklusiivinen: hetkellä `now >= deadline_at` tila on `timed_out`. Timeout on vastaanottajan havainto, ei tuottajan `failed`-tulos.

Tehtävätyypin ja ylläpitotehtävän määritysten `execution_policy` sisältää erilliset `task`- ja `receiver`-vaiheiden määräajat sekä retry-politiikat. Tehtäväpyynnön `deadline_at` lasketaan `task.deadline_seconds`-arvosta ja koko käytetty politiikka tallennetaan `resolved_config.execution_policy`-snapshotiin. `retry_from_task_policy` lukee yritysrajat snapshotista ja laskee sallitun seuraavan yrityksen sekä viiveen. Tekninen uudelleenyritys on sallittu vain tilapäiselle virheelle, kun toistettava toimenpide on idempotentti ja yritysraja ei ole täyttynyt. **Raja:** retry-päätösfunktio ja politiikan snapshot ovat toteutettuja, mutta retry-yritysten pysyvä tilakone, `retry_scheduled`-/`retry_started`-tapahtumat ja vastaanoton todellinen uudelleenajo eivät ole vielä kytkettynä jonotyönkulkuun. Tämä jää vaiheen 6 issueen #305 ja toimitus-/vastaanottoketjun integraatioon. `max_attempts` sisältää alkuperäisen yrityksen. Viive kasvaa konfiguroidulla kertoimella, rajataan enimmäisviiveeseen ja jitter lasketaan deterministisesti `run_id`-, `attempt_id`- ja yritysnumeron perusteella. Jos seuraava yritys osuisi määräajan päälle tai sen jälkeen, yritystä ei ajoiteta.

Tämä tekninen retry koskee saman ajon toimituksen/vastaanoton/validoinnin/julkaisun jatkamista samalla `run_id`-tunnisteella. `schedule_retry` tallentaa seuraavan yrityksen retry_state-tilaan ja muodostaa retry_scheduled-tapahtuman; `start_scheduled_retry` siirtää erääntyneen yrityksen running-tilaan ja muodostaa retry_started-tapahtuman. Run- ja event-skeemat määrittävät nämä tiedot. Nämä ovat nyt testattuja tilasiirtymärajapintoja, mutta niitä ei ole vielä kytketty vastaanottajan varsinaiseen työnkulkuun. Raportintuottajan tutkimustyötä ei käynnistetä uudelleen automaattisesti. Uusi varsinainen tehtävän suoritus saa uuden `run_id`-tunnisteen.

## Sarjallisuus ja atomisuus

Instanssirepon `queue-check.yml` käyttää ulkoisen cronin välittämää `workflow_dispatch`-käynnistystä sekä manuaalista käynnistystä, instanssikohtaista `concurrency`-ryhmää ja `cancel-in-progress: false`-asetusta. Ulkoisen cronin 15 minuutin väli vastaa `queue_policy.check_interval_minutes`-asetusta; GitHub Actions `schedule` ei ole käytössä. Reiluuden peräkkäislaskuri johdetaan kanonisesta ajohistoriasta; erillistä jonon tilatiedostoa ei lisätä. Työnkulku validoi kutsuvan instanssirevision ja varmistaa ennen valintaa, ettei käytetty määritys-, ohje-, lähde-, pyyntö- tai ajohistoria ole muuttunut validoinnin jälkeen. Se lukee instanssin HEADin, ajaa `instance_scheduler.py`-skriptin ja tekee kaikki aktiivisen tehtävän, run-tietueen, aloitustapahtumien ja jonotarkistuksen tietueen muutokset yhdessä commitissa. `git_cas_push.py` tarkistaa, että commit jatkaa odotettua HEADia, ja työntää sen `--force-with-lease`-ehdolla. Jos HEAD muuttuu, työ noutaa uuden tilan, validoi uusimman määrityksen, tehtävän, run- ja tapahtumahistorian sekä jonotarkistushistorian uudelleen ja laskee valinnan vasta sen jälkeen uudelleen. Tämä koskee myös concurrency-ryhmässä odottanutta ajoa, jonka alkuperäinen GITHUB_SHA voi olla vanhentunut. Konfliktien enimmäismäärä on `queue_policy.atomic_write.max_conflict_retries`.

Git-commitin atomisuus suojaa tiedostojen keskinäistä päivitystä, mutta ei korvaa työnkulkujen käyttöoikeuksien rajaamista. Ennen live-integraatiota on varmistettava, että jonotustyönkulku on ainoa aktiivisen tehtävän kirjoittaja ja että myöhemmät vastaanotto-/käsittelytyönkulut noudattavat samaa sarjallisuutta.

## Testaus

Suorita:

```bash
python -m unittest tests.test_task_queue tests.test_instance_scheduler -v
python scripts/validate_schemas.py --queue-checks-jsonl data/queue-checks.jsonl
```

Testit kattavat luokkien peräkkäisrajan, luokan sisäisen ikäjärjestyksen, tulevat ja vanhentuneet ehdokkaat, virheellisen ehdokkaan ohittamisen, vakaat tasatilanteet, cron- ja kalenterivälit, kesä-/talviajan, maintenance-triggerien kertakulutuksen, tehtäväpyynnön ja run-tietueen muodostuksen, aktiivisen tehtävän määräajan, retry-rajojen snapshot-sidonnaisuuden, deterministisen jitterin, retry_state-tilasiirtymät ja retry-määräajan ylityksen sekä Git CAS -pushin onnistumisen, kilpailevan kirjoituksen hylkäämisen ja fast-forward-tarkistuksen.
