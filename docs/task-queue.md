**Nykyinen toimintamalli (4.12.2026):** V2:n seuraava tehtävä on suoraan `data/producer/tehtava.json`-tiedostossa. Jonottavat ehdokkaat ovat `data/producer/tehtavajono/`-hakemiston erillisissä JSON-tiedostoissa. Tuottaja lukee aktiivisen tehtävän ja sitä vastaavan run-tietueen, tarkistaa inboxista `run_id`-duplikaatin ja toimittaa tuloksen atomisesti `inbox`-haaraan. Erillistä aktiivisen tehtävän manifestia tai main-haaran run-kohtaista tehtäväsnapshot-hakemistoa ei ole. Tuottaja ei käytä claim-, lease- tai heartbeat-mekanismeja eikä odota vastaanottoa, arkistointia tai julkaisua.

# Yhteisen tehtäväjonon suoritusmalli

## Vastuu ja nykyinen toteutusraja

V1:n tracking- ja maintenance-tehtävät säilyttävät nykyisen v1-jononsa. V2:n production-tehtävät liitetään saman valintaperiaatteen mukaiseen sarjalliseen jonoon. `scripts/task_queue.py` sisältää deterministiset valinta-, cron-, aikaväli-, määräaika- ja uudelleenyrityssäännöt. `scripts/instance_scheduler.py` lukee määritykset ja ajohistorian, muodostaa kelpoiset ehdokkaat ja päivittää pysyvän ehdokasjonon. V2:n valittu tehtävä kirjoitetaan suoraan `data/producer/tehtava.json`-tiedostoon; `run.json` ja `events.jsonl` viimeistellään erillisessä CAS-vaiheessa. `task_request.revision` viittaa tehtävätiedoston sisältävään commit-SHA:han. Tehtävää ei aktivoida ennen kuin run ja aloitustapahtumat on tallennettu. `scripts/git_cas_push.py` varmistaa odotettuun HEADiin sidotun compare-and-swap-päivityksen.

Nykyinen v1-jono käyttää kanonisena aktiivisena tehtävänä instanssin `main`-haaran `data/tehtava.json`-tiedostoa. V1:n run- ja tapahtumatiedot säilyvät `main`-haaran `runs/{run_id}/run.json`- ja `runs/{run_id}/events.jsonl`-tiedostoissa. V2:n production-tehtäväpyynnöt säilyvät käsittelyn aikana `main`-haaran vakionimisessä `data/producer/tehtava.json`-tiedostossa, ja jonottavat ehdokkaat ovat `data/producer/tehtavajono/`-hakemistossa. V2:n run- ja tapahtumatiedot ovat `data/producer/runs/{run_id}/`-hakemistossa. Tehtävän valmistuttua arkisto sisältää run-kohtaisen muuttumattoman kopion polussa `tasks/{run_id}/task.json` sekä run- ja tapahtumahistorian.

## Tunnistekäytäntö

Jonon pysyviin määrityksiin viitataan ihmisluettavilla slug-tunnisteilla: `production_task_id` ja `maintenance_task_id` ilmaisevat tehtävän tarkoituksen ja vastaavat määritystiedoston nimeä. Tunniste pysyy vakaana tehtävän asetusten ja ohjeiden muuttuessa. Yksittäisten pyyntöjen ja suoritusten (`request_id`, `run_id`, `delivery_id`, `event_id`, yritystunnisteet) yksilöinti säilyy UUIDv4-tunnisteilla. `tracking_id` ei muutu tässä uudistuksessa. Historiallisten arkistojen UUID-muotoiset määritystunnisteet säilytetään yhteensopivuuden vuoksi; niitä ei kirjoiteta uudelleen. V1:n ylläpitotehtäväpyyntöjen UUID-sopimus säilyy ennallaan: V1 käyttää määrityksen ensimmäistä `legacy_ids`-UUID-aliasta, kun taas V2 käyttää kanonista slug-tunnistetta.

## Hyväksytyt instanssi- ja käynnistystietosopimukset

Seuraavat sopimukset on hyväksytty 1.12.2026 ja niiden ensimmäinen instanssi-integraatio on toteutettu:

- Tracking-määrityksen `initial_due_at` on ensimmäinen suunniteltu erääntymishetki, jonka UTC-offsetin on vastattava instanssin IANA-aikavyöhykettä. `interval` määrittää seuraavat erääntymiset ankkurista: minuutit ja tunnit ovat kuluneita aikoja, päivät, viikot ja kuukaudet paikallisen kalenterin välejä. Päivä- ja kuukausivälit säilyttävät paikallisen kellonajan kesä-/talviajan vaihtuessa; kuukauden viimeinen päivä rajataan tarvittaessa kohdekuukauden viimeiseen päivään. Ajon kesto ei siirrä aikataulua. Väliin jääneet erääntymiset tiivistetään yhdeksi viimeisimmäksi erääntymiseksi, eikä niitä ajeta takautuvana jonona.
- `config/instance.json` sisältää jonon reiluusasetuksen `queue_policy.fairness.max_consecutive_same_class` sekä atomisen kirjoituksen konfliktirajan `queue_policy.atomic_write.max_conflict_retries`. Reiluusraja määrittää saman luokan peräkkäisten valintojen enimmäismäärän, kun useammassa kuin yhdessä luokassa on kelpoisia ehdokkaita. Luokan sisällä järjestys on vanhin `due_at` ensin ja tasatilanteessa vakaa tunniste. Molemmat arvot ovat instanssin konfiguraatiossa.
- Tehtävätyypin ja ylläpitotehtävän määrityksissä on suoritusvaiheittainen `execution_policy`, joka määrittää määräajat ja teknisten, idempotenttien uudelleenyritysten rajat sekä viiveet. Arvot ovat konfiguroitavia. Sovellettava politiikka tallennetaan tehtäväpyynnön `resolved_config`-snapshotiin.
- Manuaalinen ylläpitopyyntö validoidaan skeemaa `schemas/receiver/maintenance-request.schema.json` vasten ja tallennetaan omaksi yksilölliseksi tiedostokseen `data/maintenance-requests/{request_id}.json`. Manuaalinen V2-production-pyyntö tallennetaan erilliseen `data/production-requests/{request_id}.json`-tiedostoon skeemaa `schemas/queue/production-request.schema.json` vasten. Pyyntö viittaa käytössä olevaan `execution.mode=manual`-määritykseen, sisältää pyytäjän, ajankohdan ja perustelun eikä muuta tehtävän asetuksia. Pyyntöä ei poisteta kulutuksen jälkeen; sen `request_id`, `requester_id` ja `reason` kopioidaan V2-runin `trigger`-rakenteeseen (`request_reason`), jolloin sama pyyntö voidaan todentaa ja sitä ei käsitellä kahdesti.
- Event-triggerit lukevat V1:ssä `main`-haaran `runs/{run_id}/events.jsonl`-tapahtumahistoriaa ja nykyisessä V2-toteutuksessa `arkisto`-haaran tapahtumahistoriaa. Tavoitemallissa keskeneräisten V2-ajojen tapahtumat luetaan `main`-haarasta; päättyneiden ajojen tapahtumat löytyvät arkistosta. Kulutettu `event_id`, tapahtumatyyppi ja lähdeajon `source_run_id` tallennetaan käsittelevän ajon `trigger_consumption`-tietoihin ja deduplikoidaan myöhemmissä valinnoissa. Käynnistysvalidointi varmistaa, että lähdeajon tapahtumatiedosto on säilynyt muuttumattomana tehtäväpyynnön lähtörevision jälkeen.
- Instanssirepon `queue-check.yml` on ulkoisen cronin käyttämä `workflow_dispatch`-käynnistyspiste; hakemistomuutokset tai `push`-tapahtumat eivät käynnistä jonotusta. Ulkoisen cronin välin tulee vastata `queue_policy.check_interval_minutes`-asetusta. Nykyisessä Actions-toteutuksessa työnkulku käyttää instanssikohtaista concurrency-ryhmää (`cancel-in-progress: false`). Varsinainen tilanvaraus tehdään Git fast-forward/CAS -päivityksellä odotettua HEAD-revisiota vasten. Konfliktin jälkeen luetaan uusi tila ja lasketaan valinta uudelleen konfiguroitujen yritysrajojen puitteissa. `workflow_dispatch` säilyy myös rajattua manuaalista diagnostiikkaa varten, mutta normaali tuotantokäsittely etenee ulkoisen cronin kautta.

`data/tehtava.json` säilyy ainoana aktiivisen V1-tehtävän lähteenä. V2:n aktiivinen tehtävä on suoraan `data/producer/tehtava.json`; sitä ei osoiteta erillisellä manifestilla. Jonottavat ehdokkaat ovat `data/producer/tehtavajono/`-hakemistossa. Run- ja tapahtumatiedot säilyvät `data/producer/runs/{run_id}/`-hakemistossa. Manuaalipyyntöjä ei poisteta käsittelyn jälkeen. `tehtava.json` korvataan vasta, kun edellinen tehtävä on arkistoitu ja sen main-kopio varmennetusti poistettu.

Yhden tuottajan mallissa tuottajan claim-, heartbeat- ja complete-pyyntöjä ei ole. Tuottaja lukee suoraan `data/producer/tehtava.json`-tiedoston ja sen `run_id`:tä vastaavan run-tietueen. `run.task_request.revision` yksilöi tehtävätiedoston muuttumattoman version. Tuottaja tarkistaa inbox-duplikaatin ja toimittaa tuloksen atomisesti `inbox`-haaraan. Se ei muuta tehtävän, runin tai tapahtumahistorian tilaa.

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

Manuaalinen production-pyyntö yksilöidään UUIDv4-`request_id`-tunnisteella. Pyyntö säilyy muuttumattomana myös kulutuksen jälkeen, ja sen tunniste tallennetaan runin triggeriin. Sama pyyntö tai tapahtuma voidaan kuluttaa vain kerran. Jonotarkistus muodostaa valitun tehtävän suoraan `data/producer/tehtava.json`-tiedostoon ja tallentaa runin sekä aloitustapahtumat staging-tietueeseen. Ensimmäinen CAS-commit tallentaa tehtävän ja jonon muutokset; `scripts/finalize_v2_queue.py` viimeistelee toisessa CAS-commitissa run- ja event-tietueet sekä poistaa staging-tietueen. Erillistä aktiivisen tehtävän manifestia ei muodosteta. Arkistointi tapahtuu vasta tehtävän terminaalitilassa.

## Maintenance-triggerit

- `scheduled`: ylläpitomäärityksen `schedule` on viisikenttäinen numeerinen cron-lauseke. Tuetut kenttämuodot ovat yksittäiset arvot, `*`, pilkuilla erotetut listat, välit ja askelvälit. Viikonpäivissä 0 ja 7 tarkoittavat sunnuntaita. Jos sekä kuukauden päivä että viikonpäivä on rajattu, käytetään cronin OR-sääntöä. Lauseke tulkitaan instanssin IANA-aikavyöhykkeessä; olemattomia kesäaikasiirtymän kellonaikoja ei ajeta. Viimeisin erääntynyt slotti käsitellään kerran, eikä väliin jääneitä ajastuksia toisteta.
- `event`: vaatii täsmäävän `event_type`- ja yksilöivän `event_id`-tapahtuman. Jo kulutettu tapahtumatunniste hylätään duplikaattina.
- `manual`: vaatii skeeman mukaisen manuaalipyynnön, yksilöllisen `request_id`-tunnisteen, oikean `maintenance_task_id`-tunnisteen, pyytäjän tunnisteen ja perustelun. Pyytäjää ei lukita ylläpitotehtävän määritykseen, vaan se tallennetaan pyyntöön.

Ylläpidon ja production-tehtävien manuaalipyyntöjen tiedostomuodot, cron-tulkinta ja tapahtumatriggerien kanoninen lähde on toteutettu ja testattu. Ulkoinen cron käynnistää jonotarkistuksen 15 minuutin välein; ajastuksen viivästyminen ei muodosta takautuvaa tehtäväjonoa. Esimerkkiaihetta tai esimerkin ylläpitotehtävää ei ole aktivoitu. Yksi manuaalinen jäkälätutkimuksen production-pyyntö on muodostettu ja sen tehtävä on aktiivisessa V2-elinkaaressa.

## Määräajat ja uudelleenyritykset

Määräaika on offsetillinen aikaleima. Sen täyttyminen on inklusiivinen: hetkellä `now >= deadline_at` tila on `timed_out`. Timeout on vastaanottajan havainto, ei tuottajan `failed`-tulos.

Tehtävätyypin ja ylläpitotehtävän määritysten `execution_policy` sisältää erilliset `task`- ja `receiver`-vaiheiden määräajat sekä retry-politiikat. Tehtäväpyynnön `deadline_at` lasketaan `task.deadline_seconds`-arvosta ja koko käytetty politiikka tallennetaan `resolved_config.execution_policy`-snapshotiin. `retry_from_task_policy` lukee yritysrajat snapshotista ja laskee sallitun seuraavan yrityksen sekä viiveen. Tekninen uudelleenyritys on sallittu vain tilapäiselle virheelle, kun toistettava toimenpide on idempotentti ja yritysraja ei ole täyttynyt. **Raja:** retry-päätösfunktio ja politiikan snapshot ovat toteutettuja, mutta retry-yritysten pysyvä tilakone, `retry_scheduled`-/`retry_started`-tapahtumat ja vastaanoton todellinen uudelleenajo eivät ole vielä kytkettynä jonotyönkulkuun. Tämä jää vaiheen 6 issueen #305 ja toimitus-/vastaanottoketjun integraatioon. `max_attempts` sisältää alkuperäisen yrityksen. Viive kasvaa konfiguroidulla kertoimella, rajataan enimmäisviiveeseen ja jitter lasketaan deterministisesti `run_id`-, `attempt_id`- ja yritysnumeron perusteella. Jos seuraava yritys osuisi määräajan päälle tai sen jälkeen, yritystä ei ajoiteta.

Tämä tekninen retry koskee saman ajon toimituksen/vastaanoton/validoinnin/julkaisun jatkamista samalla `run_id`-tunnisteella. `schedule_retry` tallentaa seuraavan yrityksen retry_state-tilaan ja muodostaa retry_scheduled-tapahtuman; `start_scheduled_retry` siirtää erääntyneen yrityksen running-tilaan ja muodostaa retry_started-tapahtuman. Run- ja event-skeemat määrittävät nämä tiedot. Nämä ovat nyt testattuja tilasiirtymärajapintoja, mutta niitä ei ole vielä kytketty vastaanottajan varsinaiseen työnkulkuun. Raportintuottajan tutkimustyötä ei käynnistetä uudelleen automaattisesti. Uusi varsinainen tehtävän suoritus saa uuden `run_id`-tunnisteen.

## Sarjallisuus ja atomisuus

Instanssirepon `queue-check.yml` käyttää ulkoisen cronin välittämää `workflow_dispatch`-käynnistystä. `push`- ja hakemistomuutostriggereitä ei ole, eikä GitHub Actions `schedule` ole käytössä. Manuaalinen `workflow_dispatch` säilyy rajattua diagnostiikkaa varten. Ulkoisen cronin 15 minuutin väli vastaa `queue_policy.check_interval_minutes`-asetusta; nykyisessä Actions-suoritusympäristössä käytetään lisäksi instanssikohtaista `concurrency`-ryhmää ja `cancel-in-progress: false`-asetusta. Reiluuden peräkkäislaskuri johdetaan kanonisesta ajohistoriasta. Jonotarkistus päivittää `data/producer/tehtavajono/`-ehdokkaat uusimpien määritysten perusteella, valitsee yhden ja kirjoittaa V2-production-tehtävän `data/producer/tehtava.json`-tiedostoon. V1:n aktiivisen tehtävän ja run-/event-tietueiden kirjoitus säilyy ennallaan. V2:n ensimmäinen CAS-commit tallentaa tehtävän ja ehdokasjonon muutokset; toinen viimeistelee runin ja tapahtumat. Terminaalitilan arkistointi on erillinen archive-first-siirto: arkistokopiot ja tiivisteet varmennetaan ennen `tehtava.json`- ja main-run-kopioiden poistoa. Konfliktin jälkeen työ noutaa uuden HEADin, validoi uusimman tilan ja laskee valinnan uudelleen konfiguroitujen yritysrajojen puitteissa.

Git-commitin atomisuus suojaa tiedostojen keskinäistä päivitystä, mutta ei korvaa työnkulkujen käyttöoikeuksien rajaamista. Ennen live-integraatiota on varmistettava, että jonotustyönkulku on ainoa aktiivisen tehtävän kirjoittaja ja että myöhemmät vastaanotto-/käsittelytyönkulut noudattavat samaa sarjallisuutta.

## Testaus

Suorita:

```bash
python -m unittest tests.test_task_queue tests.test_instance_scheduler -v
python scripts/validate_schemas.py --queue-checks-jsonl data/queue-checks.jsonl
```

Testit kattavat luokkien peräkkäisrajan, luokan sisäisen ikäjärjestyksen, tulevat ja vanhentuneet ehdokkaat, virheellisen ehdokkaan ohittamisen, vakaat tasatilanteet, cron- ja kalenterivälit, kesä-/talviajan, maintenance-triggerien kertakulutuksen, tehtäväpyynnön ja run-tietueen muodostuksen, aktiivisen tehtävän määräajan, retry-rajojen snapshot-sidonnaisuuden, deterministisen jitterin, retry_state-tilasiirtymät ja retry-määräajan ylityksen sekä Git CAS -pushin onnistumisen, kilpailevan kirjoituksen hylkäämisen ja fast-forward-tarkistuksen. Koko production-polku tehtävänantopyynnöstä HTML-raportin vastaanottoon, arkistointiin, julkaisucommitin tiivistevarmennukseen ja Pages-build-artifaktiin testataan lisäksi komennolla `python -m unittest tests.test_production_e2e -v`; testiaineisto ja vaiheraportti on kuvattu dokumentissa `docs/production-e2e-tests.md`.


## V2-production-jonon rajaukset

**Toteutuksen tila:** V2:n tehtäväjonon yksinkertaistettu malli on toteutettu ohjelmistorepossa. Aktiivinen tehtävä on `data/producer/tehtava.json`, ehdokasjono on `data/producer/tehtavajono/`, ja run-/event-tiedot säilyvät run-kohtaisesti `data/producer/runs/`-hakemistossa. Terminaaliarkistointi kopioi tehtävän polkuun `tasks/{run_id}/task.json` ja poistaa vakionimisen aktiivisen tehtävätiedoston vasta arkiston varmennuksen jälkeen. Instanssin käyttöönotto edellyttää ohjelmistokiinnityksen päivittämistä ja nykyisen aktiivisen tehtävän migrointia.

- V1:n `data/tehtava.json`-tiedosto, V1-ajohistoria ja niiden validointisäännöt säilyvät ennallaan.
- V2-production-tehtävä ei koskaan kirjoitu V1:n `main`-haaran `data/tehtava.json`-tiedostoon; sen aktiivinen tiedosto on `data/producer/tehtava.json`.
- Yksi aktiivinen tehtävä kerrallaan koskee myös V2-production-ajoa; jonotarkistus ei saa muodostaa uutta ajoa, jos V1- tai V2-ajossa on aktiivinen varaus.
- Jonotarkistus muodostaa vain tehtäväpyynnön ja kanoniset run-/event-tietueet. Se ei käynnistä raportintuottajaa.
- `manual` ei tarkoita automaattista käynnistystä cronissa: ilman erillistä manuaalipyyntöä tehtävä ei ole ehdokas.
- `scheduled`-käynnistysten aikataulu luetaan tehtävän määrityksestä. Cronin väliä, palvelinskriptiä, aikavyöhykettä tai V1-ajastusta ei muuteta tämän jonotuksen vuoksi.
