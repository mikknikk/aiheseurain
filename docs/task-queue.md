**Nykyinen yksinkertaistettu toimintamalli (4.12.2026):** Aiheseurain käyttää yhtä raportintuottajaa. Tuottaja lukee aktiivisen tehtävän suoraan main-haaran manifestista, tarkistaa inboxista run_id:n duplikaatit ja toimittaa tuloksen atomisesti raportit-inbox-haaraan. Erillistä varausta, claimia, leasea tai heartbeatia ei ole. Tuottaja ei odota Actions-vastaanottoa, arkistointia tai julkaisua; inbox-push käynnistää vastaanoton itsenäisesti. Tämän päätöksen jälkeen vanhat claim-/lease-kuvaukset ovat historiallisia eivätkä kuvaa nykyistä toteutusta.

# Yhteisen tehtäväjonon suoritusmalli

## Vastuu ja nykyinen toteutusraja

V1:n tracking- ja maintenance-tehtävät säilyttävät nykyisen v1-jononsa. V2:n production-tehtävät liitetään saman valintaperiaatteen mukaiseen sarjalliseen jonoon; ne eivät kuitenkaan saa käyttää v1:n aktiivisen tehtävän tiedostoa. `scripts/task_queue.py` sisältää deterministiset valinta-, cron-, aikaväli-, määräaika- ja uudelleenyrityssäännöt. `scripts/instance_scheduler.py` lukee instanssin määritykset ja molempien haarojen ajohistorian, muodostaa kelpoiset ehdokkaat ja luo tehtäväpyynnön. V1:n aktiivinen tehtävä, run ja tapahtumat kirjataan `main`-haaraan yhdessä commitissa. **Nykyinen V2-toteutus (#333)** kirjoittaa V2-tehtävän arkistohaaraan ja viimeistelee siellä run-/event-tietueet kahdessa CAS-vaiheessa; `scripts/finalize_v2_queue.py` palauttaa keskeytyneen kaksivaiheisen kirjoituksen seuraavan cron-ajon alussa. **Hyväksytty tavoitemalli (#344)** säilyttää V2:n jonossa ja käsittelyssä olevan tehtävän, runin ja tapahtumat `main`-haarassa. Tehtäväsnapshot ja sen revision SHA kirjoitetaan ensimmäisessä CAS-commitissa; run, tapahtumat ja manifesti toisessa CAS-commitissa. Tehtävä aktivoituu vasta jälkimmäisen vaiheen jälkeen. Arkistointi tapahtuu vasta terminaalitilassa. `scripts/git_cas_push.py` varmistaa fast-forward-edellytyksen ja toteuttaa odotettuun HEADiin sidotun compare-and-swap-pushin.

Nykyinen v1-jono käyttää kanonisena aktiivisena tehtävänä instanssin `main`-haaran `data/tehtava.json`-tiedostoa. V1:n run- ja tapahtumatiedot säilyvät `main`-haaran `runs/{run_id}/run.json`- ja `runs/{run_id}/events.jsonl`-tiedostoissa. V2:n production-tehtäväpyynnöt tallennetaan nykyisessä toteutuksessa muuttumattomina `raportit-arkisto`-haaran `tasks/{run_id}/task.json`-polkuun ja niiden run-/events-tila samaan haaraan. Tavoitemallissa uudet ja keskeneräiset V2-tietueet sijaitsevat `main`-haaran erillisessä `data/producer/`-polkuavaruudessa; `raportit-arkisto` saa tehtävän lopullisen tilan ja historian vasta sen päätyttyä. V2:n production-tehtäväpyyntöjen muodostus ja V1:n aktiivisen tehtävän erillisyys on toteutettu issueessa #333. V2:n revision-ero on kuvattu [tehtäväpyynnön tietosopimuksessa](task-request.md).

## Tunnistekäytäntö

Jonon pysyviin määrityksiin viitataan ihmisluettavilla slug-tunnisteilla: `production_task_id` ja `maintenance_task_id` ilmaisevat tehtävän tarkoituksen ja vastaavat määritystiedoston nimeä. Tunniste pysyy vakaana tehtävän asetusten ja ohjeiden muuttuessa. Yksittäisten pyyntöjen ja suoritusten (`request_id`, `run_id`, `delivery_id`, `event_id`, yritystunnisteet) yksilöinti säilyy UUIDv4-tunnisteilla. `tracking_id` ei muutu tässä uudistuksessa. Historiallisten arkistojen UUID-muotoiset määritystunnisteet säilytetään yhteensopivuuden vuoksi; niitä ei kirjoiteta uudelleen. V1:n ylläpitotehtäväpyyntöjen UUID-sopimus säilyy ennallaan: V1 käyttää määrityksen ensimmäistä `legacy_ids`-UUID-aliasta, kun taas V2 käyttää kanonista slug-tunnistetta.

## Hyväksytyt instanssi- ja käynnistystietosopimukset

Seuraavat sopimukset on hyväksytty 1.12.2026 ja niiden ensimmäinen instanssi-integraatio on toteutettu:

- Tracking-määrityksen `initial_due_at` on ensimmäinen suunniteltu erääntymishetki, jonka UTC-offsetin on vastattava instanssin IANA-aikavyöhykettä. `interval` määrittää seuraavat erääntymiset ankkurista: minuutit ja tunnit ovat kuluneita aikoja, päivät, viikot ja kuukaudet paikallisen kalenterin välejä. Päivä- ja kuukausivälit säilyttävät paikallisen kellonajan kesä-/talviajan vaihtuessa; kuukauden viimeinen päivä rajataan tarvittaessa kohdekuukauden viimeiseen päivään. Ajon kesto ei siirrä aikataulua. Väliin jääneet erääntymiset tiivistetään yhdeksi viimeisimmäksi erääntymiseksi, eikä niitä ajeta takautuvana jonona.
- `config/instance.json` sisältää jonon reiluusasetuksen `queue_policy.fairness.max_consecutive_same_class` sekä atomisen kirjoituksen konfliktirajan `queue_policy.atomic_write.max_conflict_retries`. Reiluusraja määrittää saman luokan peräkkäisten valintojen enimmäismäärän, kun useammassa kuin yhdessä luokassa on kelpoisia ehdokkaita. Luokan sisällä järjestys on vanhin `due_at` ensin ja tasatilanteessa vakaa tunniste. Molemmat arvot ovat instanssin konfiguraatiossa.
- Tehtävätyypin ja ylläpitotehtävän määrityksissä on suoritusvaiheittainen `execution_policy`, joka määrittää määräajat ja teknisten, idempotenttien uudelleenyritysten rajat sekä viiveet. Arvot ovat konfiguroitavia. Sovellettava politiikka tallennetaan tehtäväpyynnön `resolved_config`-snapshotiin.
- Manuaalinen ylläpitopyyntö validoidaan skeemaa `schemas/receiver/maintenance-request.schema.json` vasten ja tallennetaan omaksi yksilölliseksi tiedostokseen `data/maintenance-requests/{request_id}.json`. Manuaalinen V2-production-pyyntö tallennetaan erilliseen `data/production-requests/{request_id}.json`-tiedostoon skeemaa `schemas/queue/production-request.schema.json` vasten. Pyyntö viittaa käytössä olevaan `execution.mode=manual`-määritykseen, sisältää pyytäjän, ajankohdan ja perustelun eikä muuta tehtävän asetuksia. Pyyntöä ei poisteta kulutuksen jälkeen; sen `request_id`, `requester_id` ja `reason` kopioidaan V2-runin `trigger`-rakenteeseen (`request_reason`), jolloin sama pyyntö voidaan todentaa ja sitä ei käsitellä kahdesti.
- Event-triggerit lukevat V1:ssä `main`-haaran `runs/{run_id}/events.jsonl`-tapahtumahistoriaa ja nykyisessä V2-toteutuksessa `raportit-arkisto`-haaran tapahtumahistoriaa. Tavoitemallissa keskeneräisten V2-ajojen tapahtumat luetaan `main`-haarasta; päättyneiden ajojen tapahtumat löytyvät arkistosta. Kulutettu `event_id`, tapahtumatyyppi ja lähdeajon `source_run_id` tallennetaan käsittelevän ajon `trigger_consumption`-tietoihin ja deduplikoidaan myöhemmissä valinnoissa. Käynnistysvalidointi varmistaa, että lähdeajon tapahtumatiedosto on säilynyt muuttumattomana tehtäväpyynnön lähtörevision jälkeen.
- Instanssirepon `queue-check.yml` käynnistetään ulkoisella cronilla 15 minuutin välein ja tarvittaessa manuaalisesti `workflow_dispatch`-tapahtumalla. Työnkulussa ei ole GitHub Actions `schedule`-käynnistystä. Ulkoisen cronin välin tulee vastata `queue_policy.check_interval_minutes`-asetusta. Työnkulku käyttää instanssikohtaista Actions concurrency -ryhmää (`cancel-in-progress: false`). Varsinainen tilanvaraus tehdään Git fast-forward/CAS -päivityksellä odotettua HEAD-revisiota vasten. Konfliktin jälkeen luetaan uusi tila ja lasketaan valinta uudelleen konfiguroitujen yritysrajojen puitteissa.

`data/tehtava.json` säilyy ainoana aktiivisen V1-tehtävän lähteenä. Instanssin nykyisessä V2-runtimessa aktiivinen ajo päätellään `raportit-arkisto`-haaran run-tietueista, koska software pin on ennallaan. #344:n kehitystoteutuksessa V2:n jonossa ja käsittelyssä oleva tehtävä, run ja tapahtumat ovat `main`-haaran `data/producer/`-polkuavaruudessa, ja `data/producer/active-task.json` osoittaa aktiivisen tehtävän. V1:n tiedosto ja historia pysyvät erillisinä. Manuaalipyyntöjä ei poisteta käsittelyn jälkeen. Erillinen aktiivisen V2-tehtävän osoitin ei korvaa yksittäisiä tehtävä- ja run-tietueita.

#339:n kehitystoteutuksessa ChatGPT-tuottajan claim/heartbeat/complete-toiminnot tehdään muuttumattomilla pyynnöillä `data/producer/claim-requests/{request_id}.json`. Push-triggeröity instanssityönkulku käsittelee vastaamattomat pyynnöt ja tallentaa vastauksen `data/producer/claim-responses/{request_id}.json`-polkuun. Ohjelmistorepon uudelleenkäytettävä työnkulku ja kopioitava instanssimalli ovat olemassa; mallia ei ole vielä asennettu instanssirepoon. Claim/lease-tilasiirtymät päivittävät runin, tapahtumat ja aktiivisen manifestin tiivisteen yhdessä main-commitissa. Esimerkkiaihe ja esimerkin ylläpitotehtävä pysyvät poissa käytöstä; työnkulun ajastus ei itsessään aktivoi niitä.

## Kelpoisuus ja reilu valinta

Ehdokas normalisoidaan ohjauskerroksessa seuraaviin kenttiin:

| Kenttä | Merkitys |
|---|---|
| `candidate_id` | Vakaa tunniste valintaa ja testattavuutta varten |
| `task_class` | `tracking`, `production` tai `maintenance` |
| `due_at` | Suunniteltu erääntymishetki offsetillisena ISO 8601 -aikana |
| `expires_at` | Valinnainen viimeinen kelpoisuushetki |
| `eligible` | Määritysten ja triggerin jälkeen laskettu kelpoisuus |

Vanhentuneet ehdokkaat palautetaan erillään valittavasta tehtävästä eikä niitä käynnistetä. Tulevaisuudessa erääntyvät ja kelvottomat ehdokkaat ohitetaan. Yksittäisen aihe-, ylläpitotehtävä- tai manuaalipyyntötiedoston validointivirhe ohittaa vain kyseisen ehdokkaan; tiedostopolku ja virheen syy tallennetaan jonotarkistuksen `rejected_candidates`-kenttään. Yleiset virheet, kuten lähderekisterin, jonopolitiikan tai kanonisen ajohistorian eheysvirheet, pysäyttävät valinnan turvallisesti.

Kun useammassa kuin yhdessä tehtäväluokassa on kelpoisia ehdokkaita, saman luokan peräkkäisten tehtävien enimmäismäärä on konfiguroitava. Kun raja täyttyy, valitaan jokin muu käytettävissä oleva luokka vanhimman erääntymishetken perusteella. Jos toisessa luokassa ei ole kelpoisia ehdokkaita, käytettävissä olevan luokan tehtävät voivat jatkua. Luokan sisällä valitaan vanhin `due_at`; tasatilanne ratkaistaan vakaalla tunnisteella. Tehtävän määräaika ei ohita luokkien reiluussääntöä. Jos aktiivisen tehtävän määräaika saavutetaan, ajotietueen `task_lifecycle` merkitään `expired`, vastaanottajan `receiver_status` ja ajon `outcome` merkitään `timed_out`, `task_expired`-tapahtuma lisätään ja aktiivinen tehtävä vapautetaan.

## Production-triggerit (#333)

Production-määrityksen `execution.mode` määrää, millainen käynnistys on sallittu. `manual`-tehtävä voidaan lisätä jonoon vain erillisellä käyttäjän tallentamalla production-pyynnöllä; `scheduled`-tehtävän erääntymisen laskee ulkoisen cronin käynnistämä jonotarkistus; `event`-tehtävä edellyttää kanonisesta V2-ajohistoriasta löytyvää, vielä kuluttamatonta tapahtumaa. Manuaalipyyntö ei muuta tehtävän ajastusasetuksia eikä käynnistä raportintuottajaa suoraan.

Jos production-määrityksessä on `topic_id`, sen on viitattava olemassa olevaan aiheeseen ja aiheen tehtävätyypin on vastattava production-tehtävän `task_type`-arvoa. Kun tarkoituksena on laajentaa aiempaa tutkimusta, `topic_id` on annettava nimenomaisesti; aiempaa tutkimusta ei päätellä otsikon tai samankaltaisuuden perusteella. Aiheeton kertaluonteinen production-tehtävä on edelleen sallittu, kun se ei väitä laajentavansa aiempaa aihekohtaista tutkimusta.

Ihmiskäyttäjä luo pyynnön ohjelmistorepon komentorivityökalulla:

```bash
python scripts/create_production_request.py \
  --instance-root /polku/aiheseuranta \
  --production-task-id 3b1a2c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d \
  --requester-id oma-tunniste \
  --reason "Tutkimuksen uusi laajennus"
```

Työkalu hyväksyy vain käytössä olevan manuaalikäynnisteisen production-määrityksen, luo UUIDv4-pyynnön oikealla instanssin aikavyöhykkeellä ja validoi sen skeemaa vasten. `requester_id` on auditointiin tarkoitettu tunniste; varsinainen kirjoitusoikeus määräytyy instanssirepositorion GitHub-oikeuksista ja commitin tekijästä. Tämän jälkeen pyyntötiedosto lisätään ja commitoidaan instanssin `main`-haaraan. Seuraava normaali cron-käynnisteinen jonotarkistus voi valita pyynnön; työkalu ei käynnistä tuottajaa eikä muuta tehtävän määritystä.

Manuaalinen production-pyyntö yksilöidään UUIDv4-`request_id`-tunnisteella. Pyyntö säilyy muuttumattomana myös kulutuksen jälkeen, ja sen tunniste tallennetaan runin triggeriin. Sama pyyntö tai tapahtuma voidaan kuluttaa vain kerran. Nykyinen toteutus luo tehtäväpyynnön ja runin V2:n `raportit-arkisto`-haaraan kahdessa CAS-suojatussa vaiheessa; `scripts/finalize_v2_queue.py` viimeistelee keskeytyneen staging-tietueen. Tämä on #333:n toteutustapa. Tavoitemallissa tehtävä, run, aloitustapahtumat ja manifesti syntyvät yhtenä CAS-suojattuna `main`-haaran operatiivisena päivityksenä. Arkistointi tapahtuu vasta tehtävän terminaalitilassa.

## Maintenance-triggerit

- `scheduled`: ylläpitomäärityksen `schedule` on viisikenttäinen numeerinen cron-lauseke. Tuetut kenttämuodot ovat yksittäiset arvot, `*`, pilkuilla erotetut listat, välit ja askelvälit. Viikonpäivissä 0 ja 7 tarkoittavat sunnuntaita. Jos sekä kuukauden päivä että viikonpäivä on rajattu, käytetään cronin OR-sääntöä. Lauseke tulkitaan instanssin IANA-aikavyöhykkeessä; olemattomia kesäaikasiirtymän kellonaikoja ei ajeta. Viimeisin erääntynyt slotti käsitellään kerran, eikä väliin jääneitä ajastuksia toisteta.
- `event`: vaatii täsmäävän `event_type`- ja yksilöivän `event_id`-tapahtuman. Jo kulutettu tapahtumatunniste hylätään duplikaattina.
- `manual`: vaatii skeeman mukaisen manuaalipyynnön, yksilöllisen `request_id`-tunnisteen, oikean `maintenance_task_id`-tunnisteen, pyytäjän tunnisteen ja perustelun. Pyytäjää ei lukita ylläpitotehtävän määritykseen, vaan se tallennetaan pyyntöön.

Ylläpidon ja production-tehtävien manuaalipyyntöjen tiedostomuodot, cron-tulkinta ja tapahtumatriggerien kanoninen lähde on toteutettu ja testattu. Ulkoinen cron käynnistää jonotarkistuksen tavoitellusti 15 minuutin välein; ajastuksen viivästyminen ei muodosta takautuvaa tehtäväjonoa. Instanssissa ei ole aktivoitu esimerkkiaihetta tai esimerkin ylläpitotehtävää eikä luotu manuaalipyyntöjä.

## Määräajat ja uudelleenyritykset

Määräaika on offsetillinen aikaleima. Sen täyttyminen on inklusiivinen: hetkellä `now >= deadline_at` tila on `timed_out`. Timeout on vastaanottajan havainto, ei tuottajan `failed`-tulos.

Tehtävätyypin ja ylläpitotehtävän määritysten `execution_policy` sisältää erilliset `task`- ja `receiver`-vaiheiden määräajat sekä retry-politiikat. Tehtäväpyynnön `deadline_at` lasketaan `task.deadline_seconds`-arvosta ja koko käytetty politiikka tallennetaan `resolved_config.execution_policy`-snapshotiin. `retry_from_task_policy` lukee yritysrajat snapshotista ja laskee sallitun seuraavan yrityksen sekä viiveen. Tekninen uudelleenyritys on sallittu vain tilapäiselle virheelle, kun toistettava toimenpide on idempotentti ja yritysraja ei ole täyttynyt. **Raja:** retry-päätösfunktio ja politiikan snapshot ovat toteutettuja, mutta retry-yritysten pysyvä tilakone, `retry_scheduled`-/`retry_started`-tapahtumat ja vastaanoton todellinen uudelleenajo eivät ole vielä kytkettynä jonotyönkulkuun. Tämä jää vaiheen 6 issueen #305 ja toimitus-/vastaanottoketjun integraatioon. `max_attempts` sisältää alkuperäisen yrityksen. Viive kasvaa konfiguroidulla kertoimella, rajataan enimmäisviiveeseen ja jitter lasketaan deterministisesti `run_id`-, `attempt_id`- ja yritysnumeron perusteella. Jos seuraava yritys osuisi määräajan päälle tai sen jälkeen, yritystä ei ajoiteta.

Tämä tekninen retry koskee saman ajon toimituksen/vastaanoton/validoinnin/julkaisun jatkamista samalla `run_id`-tunnisteella. `schedule_retry` tallentaa seuraavan yrityksen retry_state-tilaan ja muodostaa retry_scheduled-tapahtuman; `start_scheduled_retry` siirtää erääntyneen yrityksen running-tilaan ja muodostaa retry_started-tapahtuman. Run- ja event-skeemat määrittävät nämä tiedot. Nämä ovat nyt testattuja tilasiirtymärajapintoja, mutta niitä ei ole vielä kytketty vastaanottajan varsinaiseen työnkulkuun. Raportintuottajan tutkimustyötä ei käynnistetä uudelleen automaattisesti. Uusi varsinainen tehtävän suoritus saa uuden `run_id`-tunnisteen.

## Sarjallisuus ja atomisuus

Instanssirepon `queue-check.yml` käyttää ulkoisen cronin välittämää `workflow_dispatch`-käynnistystä sekä manuaalista käynnistystä, instanssikohtaista `concurrency`-ryhmää ja `cancel-in-progress: false`-asetusta. Ulkoisen cronin 15 minuutin väli vastaa `queue_policy.check_interval_minutes`-asetusta; GitHub Actions `schedule` ei ole käytössä. Reiluuden peräkkäislaskuri johdetaan kanonisesta ajohistoriasta. V2:n aktiivisen tehtävän vakioitu osoitin on `data/producer/active-task.json`; tavoitemallin yksittäiset jonotietueet säilytetään erillisinä `main`-haaran V2-polkuavaruudessa. Työnkulku validoi kutsuvan instanssirevision ja varmistaa ennen valintaa, ettei käytetty määritys-, ohje-, lähde-, pyyntö- tai ajohistoria ole muuttunut validoinnin jälkeen. Se lukee instanssin HEADin ja ajaa `instance_scheduler.py`-skriptin. V1:n aktiivisen tehtävän, run-tietueen, aloitustapahtumat ja jonotarkistuksen tietueen muutokset tehdään yhdessä `main`-commitissa. Nykyinen V2-productionin tehtäväsnapshot ja run-/event-tietueet kirjataan `raportit-arkisto`-haaraan kahdessa CAS-suojatussa commitissa. Tavoitemallissa tehtävä ja alustava run/event-tila kirjoitetaan `main`-haaraan yhdessä CAS-commitissa; `task_request.revision` viittaa tähän tehtäväsnapshotin sisältävään täsmälliseen main-commit-SHA:han. Terminaalitilan arkistointi on erillinen archive-first-siirto, jonka jälkeen main-kopio poistetaan vasta takaisinluvun ja tiivistevertailun onnistuttua. `git_cas_push.py` tarkistaa, että commit jatkaa odotettua HEADia, ja työntää sen `--force-with-lease`-ehdolla. Jos HEAD muuttuu, työ noutaa uuden tilan, validoi uusimman määrityksen, tehtävän, run- ja tapahtumahistorian sekä jonotarkistushistorian uudelleen ja laskee valinnan vasta sen jälkeen uudelleen. Tämä koskee myös concurrency-ryhmässä odottanutta ajoa, jonka alkuperäinen GITHUB_SHA voi olla vanhentunut. Konfliktien enimmäismäärä on `queue_policy.atomic_write.max_conflict_retries`.

Git-commitin atomisuus suojaa tiedostojen keskinäistä päivitystä, mutta ei korvaa työnkulkujen käyttöoikeuksien rajaamista. Ennen live-integraatiota on varmistettava, että jonotustyönkulku on ainoa aktiivisen tehtävän kirjoittaja ja että myöhemmät vastaanotto-/käsittelytyönkulut noudattavat samaa sarjallisuutta.

## Testaus

Suorita:

```bash
python -m unittest tests.test_task_queue tests.test_instance_scheduler -v
python scripts/validate_schemas.py --queue-checks-jsonl data/queue-checks.jsonl
```

Testit kattavat luokkien peräkkäisrajan, luokan sisäisen ikäjärjestyksen, tulevat ja vanhentuneet ehdokkaat, virheellisen ehdokkaan ohittamisen, vakaat tasatilanteet, cron- ja kalenterivälit, kesä-/talviajan, maintenance-triggerien kertakulutuksen, tehtäväpyynnön ja run-tietueen muodostuksen, aktiivisen tehtävän määräajan, retry-rajojen snapshot-sidonnaisuuden, deterministisen jitterin, retry_state-tilasiirtymät ja retry-määräajan ylityksen sekä Git CAS -pushin onnistumisen, kilpailevan kirjoituksen hylkäämisen ja fast-forward-tarkistuksen.


## V2-production-jonon rajaukset

**Toteutuksen ja instanssin runtime-tilan ero:** instanssi käyttää edelleen #333:n arkistomallia, koska sen software pin on ennallaan. #344:n kehitystoteutuksessa uusi V2-tehtävä tallennetaan main-haaraan; vastaanotto, hyväksynnät, A16 ja Pages päivittävät main-runia ja manifestin tiivistettä. Toimituspaketit ja julkaisuintentiot arkistoidaan erikseen. Terminaaliarkistoinnin archive-first-skripti ja orkestrointivaihe on lisätty, mutta koko testaus ja instanssiin käyttöönotto ovat vielä kesken.

- V1:n `data/tehtava.json`-tiedosto, V1-ajohistoria ja niiden validointisäännöt säilyvät ennallaan.
- V2-production-tehtävä ei koskaan kirjoitu `main`-haaran `data/tehtava.json`-tiedostoon.
- Yksi aktiivinen tehtävä kerrallaan koskee myös V2-production-ajoa; jonotarkistus ei saa muodostaa uutta ajoa, jos V1- tai V2-ajossa on aktiivinen varaus.
- Jonotarkistus muodostaa vain tehtäväpyynnön ja kanoniset run-/event-tietueet. Se ei käynnistä raportintuottajaa.
- `manual` ei tarkoita automaattista käynnistystä cronissa: ilman erillistä manuaalipyyntöä tehtävä ei ole ehdokas.
- `scheduled`-käynnistysten aikataulu luetaan tehtävän määrityksestä. Cronin väliä, palvelinskriptiä, aikavyöhykettä tai V1-ajastusta ei muuteta tämän jonotuksen vuoksi.
