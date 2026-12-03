# Tehtäväpyynnön tietosopimus

## Tarkoitus

**V1-sopimus:** tämä dokumentti kuvaa edelleen käytössä olevan tehtäväpyyntösopimuksen versiota `1.0.0`, jonka tehtäväluokat ovat `tracking` ja `maintenance`. Sen rakenne ja skeema säilyvät muuttumattomina.

Yleiskäyttöisen tavoitemallin tehtäväpyynnön MAJOR-versio `2.0.0` on lisätty rinnakkaiseksi skeemaksi `schemas/task/task-request-v2.schema.json`. Se tukee tracking-, production- ja maintenance-luokkia. V2-skeema, luokkakohtaiset esimerkit ja instanssin toiminnallinen validointi on toteutettu. Käynnistystyönkulku valitsee skeeman `schema_version`-arvon perusteella. V1:n aktiivisen tehtävän polku ja V1-logiikka käsittelevät vain 1.0.0-pyyntöjä; V2-production käyttää erillistä V2-jonotus- ja run-polkuansa (#333). V2-production-pyyntöjen muodostus ja jonotus on toteutettu issueessa #333 erillään V1:n aktiivisen tehtävän polusta. #333:n nykyinen instanssitoteutus kirjoittaa V2-tehtävän ja runin arkistohaaraan jo jonotuksessa; instanssin software pin on edelleen ennallaan. #344:n main-haaran kehitystoteutus sisältää nyt kaksivaiheisen jonotuksen, vastaanoton main-run-päivitykset, julkaisun main-run-päivitykset, erilliset arkistoidut julkaisuintentiot sekä archive-first-terminaaliarkistoinnin työnkulun. Koko tehtäväelinkaaren testaus ja instanssiin käyttöönotto ovat vielä kesken. Siksi instanssin käytössä oleva toteutus noudattaa edelleen #333:n arkistomallia. V1:n sopimus ja `data/tehtava.json` säilyvät muuttumattomina.

Tehtäväpyyntö on yksi muuttumattomiin ohjelmisto- ja instanssirevisioihin sidottu JSON-tietue. Se kuvaa yhden suorituksen raportintuottajalle. Tehtäväpyynnön muodostus ja valmiiden asetusten ratkaiseminen kuuluvat ohjauskerrokselle; raportintuottaja käsittelee annettua tietuetta eikä valitse aihetta tai yhdistä määrityksiä.

Rakenteellinen nykyinen pääskeema on [`schemas/task/task-request.schema.json`](../schemas/task/task-request.schema.json). Se käyttää JSON Schema Draft 2020-12 -standardia ja tietosopimuksen versiota `1.0.0`.

## V2-sopimus 2.0.0

V2-skeema ja sen luokkakohtaiset esimerkit:
- [V2-skeema](../schemas/task/task-request-v2.schema.json)
- [Tracking-esimerkki](../schemas/examples/task-tracking-v2-example.json)
- [Production-esimerkki](../schemas/examples/task-production-v2-example.json)
- [Maintenance-esimerkki](../schemas/examples/task-maintenance-v2-example.json)

V2:n yhteiset juuritason kentät ovat `schema_version`, `task_class`, `run_id`, `software_revision`, `instance_revision`, `issued_at`, `deadline_at`, `inputs`, `instructions`, `resolved_config` ja `trigger`. Yhteiset revisioviittaukset sidotaan täsmällisiin commit-SHA-arvoihin. `inputs` on aina mukana ja voi olla tyhjä. `instructions` on ei-tyhjä luettelo. `resolved_config` sisältää aikavyöhykkeen ja suorituspolitiikan snapshotin. V2:ssa se voi lisäksi sisältää `receiver_limits`-objektin, jonka sallitut positiiviset kokonaislukukentät ovat `max_files`, `max_file_bytes` ja `max_total_bytes`; tuntemattomat kentät hylätään.


### V2:n muuttumaton tehtäväpyyntö ja operatiivinen säilytys

V2-tehtäväpyynnön muodostus ei käytä V1:n aktiivisen tehtävän polkua. **Nykyinen toteutus (#333):** tehtävä tallennetaan muuttumattomana instanssirepositorion `raportit-arkisto`-haaraan polkuun `tasks/{run_id}/task.json`; run ja tapahtumat sijaitsevat saman haaran poluissa `runs/{run_id}/run.json` ja `runs/{run_id}/events.jsonl`. Runin `task_request`-viite osoittaa tehtävätiedoston sisältävään täsmälliseen arkistocommit-SHA:han.

**Hyväksytty tavoitemalli (#344):** jonossa ja käsittelyssä oleva V2-tehtäväsnapshot, run ja tapahtumat sijaitsevat instanssin `main`-haarassa erillisessä V2-operatiivisessa polkuavaruudessa. Tehtäväsnapshot tallennetaan ensin omaan CAS-commitiinsa; sen SHA asetetaan `task_request.revision`-arvoksi. Erillisessä toisessa CAS-commitissa tallennetaan run, alkuperäiset tapahtumat ja aktiivisen tehtävän manifesti. Tehtävä ei ole varattavissa ennen jälkimmäisen vaiheen valmistumista. Keskeytynyt ensimmäinen vaihe viimeistellään idempotentisti seuraavassa ohjausajossa. Kun tehtävä saavuttaa terminaalitilan, tehtäväsnapshot, lopullinen run ja tapahtumat kopioidaan `raportit-arkisto`-haaraan ja varmennetaan ennen main-kopion poistamista.

Instanssin nykyisessä #333-runtime-toteutuksessa `task_request.revision` on tehtävätiedoston sisältävän arkistocommitin SHA. #344:n kehitystoteutuksessa uusien tehtävien revision on tehtäväsnapshotin sisältävän `main`-commitin SHA. Molemmissa malleissa `instance_revision` on erillinen instanssimääritysten lähderevisio, johon tehtävän `inputs`-, `instructions`- ja muut instanssiviittaukset sidotaan. Tehtäväpyynnön ja run-tietueen `instance_revision`-arvojen on vastattava toisiaan, mutta `task_request.revision` ei ole sama asia eikä sitä verrata siihen. Tämä erotus mahdollistaa tehtävätiedoston täsmällisen lukemisen ilman itseensä viittaavaa commitia.

`raportit-inbox` sisältää vain tuottajan toimittamat käsittelemättömät paketit. Tuottaja kirjoittaa sinne toimituspaketin, ei tehtävän operatiivista tilaa tai arkistoa. Instanssin nykyinen vastaanottototeutus arkistoi toimitukset ja päivittää run-tilaa `raportit-arkisto`-haarassa. #344:n kehitystoteutuksessa toimituspaketti arkistoidaan erikseen ja aktiivisen tehtävän operatiivinen run/event-tila säilyy `main`-haarassa vastaanoton ja julkaisun ajan. Hyväksytyt tai hylätyt toimituspaketit voidaan arkistoida erillisinä muuttumattomina aineistoina jo käsittelyn aikana; tehtäväsnapshot, lopullinen run ja tapahtumahistoria arkistoidaan vasta tehtävän terminaalitilassa. Inbox-paketti poistetaan vasta onnistuneen arkistoinnin ja takaisinluvun varmennuksen jälkeen. V2-tehtävien muodostus on erotettava tuottajan käynnistämisestä: jonotus ei käynnistä raportintuottajaa. Tuottajan erillinen aktivointi säilyy erillisenä päätöksenä.

### V2:n revisioiden elinkaari vastaanotossa

Tehtäväpyynnön `software_revision` ja `instance_revision` ovat tehtävän muodostamishetken alkuperärevisioita. Ne eivät tarkoita vastaanottimen sillä hetkellä käytössä olevaa ohjelmistorevisiota. Vastaanotin voi olla tehtävää uudempi.

Vastaanoton ainoa tehtävän, run-tietueen ja toimituksen välinen revisiovertailu varmistaa, että kaikki kolme ilmoittavat samat alkuperärevisiot. Vertailu tehdään yhdessä paikassa vastaanoton yhdistetyssä validoinnissa. Toimituksen sisäisten artefakti- ja julkaisupyyntöviittausten tarkistus ei toista tätä vertailua. Tehtävän omat tiedosto- ja ohjeviittaukset ratkaistaan edelleen täsmällisistä lähderevisioista.

### V2 Tracking

Tracking sisältää lisäksi `tracking_id`, `topic_id`, `task_type`, `period` ja järjestetyn `profiles`-luettelon. `period` on pakollinen. `trigger.mode` on aina `scheduled`; `schedule`, `scheduled_at` ja `observed_at` tallentavat ajastuksen ja sen havaitsemisen. V1:n `scheduled_due_at` siirtyy v2:ssa triggerin `scheduled_at`-kenttään.

Tracking-tehtävän julkaisukohteet määritellään aihemäärityksen `publication_targets`-taulukossa ja kopioidaan sellaisinaan tehtäväpyynnön `resolved_config.publication_targets`-snapshotiin. Toiminnallinen validointi varmistaa, että tuottajan käyttämä snapshot vastaa täsmälleen aihemääritystä.

V2:ssa ei ole yleistä `history`-kenttää. RSS-adapterin tarvitsema aiempi tila välitetään tarvittaessa `inputs`-luettelon tyypitettynä viittauksena (esimerkiksi `kind: rss_adapter_state`). Näin RSS-historia ei ole muiden julkaisumuotojen eikä production-tehtävien pakollinen riippuvuus.

### Määritystunnisteiden käytäntö

Pysyvät määritykset käyttävät ihmisluettavia, vakaita slug-tunnisteita. `production_task_id` ja `maintenance_task_id` ovat määritystunnisteita, eivät yksittäisten suoritusten tunnisteita; niiden tulee kuvata tehtävän tarkoitusta ja pysyä samoina, vaikka tehtävän asetuksia tai ohjeita päivitetään. Uudet tunnisteet ovat pienaakkosista, numeroista ja yhdysmerkeistä muodostuvia slug-arvoja. Määrityksen valinnainen `legacy_ids` sisältää vain aiempia UUIDv4-tunnisteita, joilla vanhat arkistoidut pyynnöt ja ajot voidaan yhdistää nykyiseen määritykseen. Uusi V2-pyyntö käyttää aina kanonista slug-tunnistetta. V1:n muuttumattomassa ylläpitotehtäväpyyntösopimuksessa käytetään tarvittaessa määrityksen ensimmäistä UUIDv4-aliasta, kunnes ylläpidon suoritus siirtyy V2-sopimukseen. Vanhoissa arkistoiduissa tehtäväpyynnöissä, ajoissa ja toimituksissa esiintyvät UUID-muotoiset tunnisteet säilytetään luettavina muuttumattomina historiatietoina. `request_id`, `run_id`, `delivery_id`, `event_id` ja yritystunnisteet yksilöivät yksittäisiä tapahtumia tai suorituksia ja säilyvät UUID-tunnisteina. `tracking_id` jätetään tässä käytännössä UUID-muotoiseksi.

### V2 Production

Production sisältää `production_task_id`, `task_type` ja `profiles`-luettelon. `topic_id` ja `profiles` ovat valinnaisia; jos profiileja ei valita, `profiles` voidaan jättää pois. `period` on valinnainen; tehtävätyypin `period_requirement`-arvon mukainen pakollisuus tarkistetaan toiminnallisessa validoinnissa vaiheessa 5. Production ei käytä `tracking_id`- eikä RSS-`history`-kenttää.

Production-tehtävän julkaisukohteet määritellään instanssin pysyvän tehtävämäärityksen `publication_targets`-taulukossa. Sama taulukko kopioidaan sellaisenaan tehtäväpyynnön `resolved_config.publication_targets`-snapshotiin. Toiminnallinen validointi vertaa snapshotia määritykseen; raportintuottaja ei saa muuttaa julkaisumuotoa, kohteen tunnistetta, käytössäoloa tai kohdeasetuksia. Myös tyhjä taulukko sisällytetään snapshotiin, kun pysyvä production-määritys on käytössä. Näin julkaisuvalinnat pysyvät sidottuina tehtävän instanssirevisioon.

#### Production-tehtävän manuaalinen jonopyyntö

Ihmiskäyttäjän manuaalinen pyyntö on eri tietue kuin pysyvä `config/production-tasks/{id}.json`-määritys. Pyyntö tallennetaan instanssin `data/production-requests/{request_id}.json`-polkuun, ja sen vähimmäiskentät ovat `schema_version`, `request_id`, `production_task_id`, `requester_id`, `requested_at` ja `reason`. `request_id` on UUIDv4 ja tiedostonimen on vastattava sitä. Pyyntö ei sisällä tehtävän asetusten kopioita eikä voi muuttaa pysyvää määritystä; tehtäväpyynnön `resolved_config` ratkaistaan aina määritysten perusteella.

Jonotus hyväksyy pyynnön vain, jos viitattu production-määritys on käytössä ja sen `execution.mode` on `manual`. Pyyntö säilytetään muuttumattomana, ja kulutus kirjataan run-tietueen triggeriin. Sama `request_id` ei voi muodostaa kahta ajoa. Käyttäjän käynnistys ei ohita aktiivisen tehtävän estettä, määritysten validointia, topic-/task_type-yhteensopivuutta eikä jonon reiluussääntöjä.

### V2 Maintenance

Maintenance säilyttää `maintenance_task_id`, `maintenance_type_id` ja `scope`-kentät. Se ei sisällä aihetta, tehtävätyyppiä, profiileja eikä aikaväliä.

### Yhteinen trigger

Kaikissa luokissa on yksi yhteinen `trigger`-rakenne:
- `manual`: `request_id`, `requester_id` ja `observed_at`;
- `scheduled`: `schedule`, `scheduled_at` ja `observed_at`;
- `event`: `event_type`, `event_id`, `source_run_id` ja `observed_at`.

Luokkakohtaiset ehdot ovat skeemassa: tracking sallii vain scheduled-triggerin, production kaikki kolme ja maintenance kaikki kolme. Eri käynnistystapojen kenttiä ei saa sekoittaa.

V2-skeeman käyttöönotto ei muuta V1:n aktiivista tehtäväpyyntöä tai ajastuksia. Issue #333 toteutti V2-production-pyyntöjen muodostuksen arkistomalliin. #344:n kehitystoteutus siirtää uudet operatiiviset tietueet main-haaraan ja arkistoi tehtävän vasta terminaalitilassa; sitä ei ole vielä otettu käyttöön instanssissa. Muutos ei muuta V1:n tehtäväpyyntösopimusta eikä itsessään käynnistä raportintuottajaa.
## V1-sopimuksen yhteiset juuritason kentät

| Kenttä | Pakollinen | Merkitys |
|---|---:|---|
| `schema_version` | Kyllä | Tehtäväpyynnön tietosopimuksen versio, `1.0.0` |
| `task_class` | Kyllä | Täsmälleen `tracking` tai `maintenance`; valitsee luokan kentät |
| `run_id` | Kyllä | Yksittäisen suorituksen yksilöivä tunniste |
| `software_revision` | Kyllä | Ohjelmistorepon 40-merkkinen commit-SHA |
| `instance_revision` | Kyllä | Instanssirepon 40-merkkinen commit-SHA |
| `issued_at` | Kyllä | Tehtäväpyynnön muodostamishetki |
| `deadline_at` | Kyllä | Käsittelyn viimeinen sallittu päättymishetki |
| `inputs` | Kyllä | Nolla tai useampi revisioitu aineistoviittaus |
| `instructions` | Kyllä | Ei-tyhjä luettelo revisioiduista Markdown-ohjeviittauksista |
| `resolved_config` | Kyllä | Valmiiksi ratkaistu asetussnapshot; sisältää IANA-`timezone`-asetuksen |

Aikaleimoissa käytetään muotoa `YYYY-MM-DDTHH:mm:ss±HH:mm`. Sekunnit ja numeerinen UTC-offset ovat pakollisia; aikavyöhykkeettömät arvot ja `Z`-merkintä eivät kelpaa. Offsetin on vastattava instanssin IANA-aikavyöhykkeen sääntöjä kyseisenä hetkenä.

## V1 Tracking-luokka

Tracking-tehtävä sisältää yhteisten kenttien lisäksi `tracking_id`-, `topic_id`-, `task_type`-, `period`-, `history`-, `profiles`- ja `scheduled_due_at`-kentät. Kaikki ovat nykyisessä sopimuksessa pakollisia. `profiles` voi olla tyhjä luettelo. `history` viittaa RSS-historian tiedostoon ja sen lähtörevisioon.

## V1 Maintenance-luokka

Maintenance-tehtävä sisältää yhteisten kenttien lisäksi `maintenance_task_id`-, `maintenance_type_id`-, `scope`- ja `trigger`-kentät. Maintenance ei käytä tracking-luokan kenttiä.

## V1:n revisioidut tiedosto- ja ohjeviittaukset

Jokainen `inputs`-, `instructions`- ja `profiles`-viittaus sisältää `repository`-, `path`- ja `revision`-kentät. Revisio on 40-merkkinen Git commit-SHA, ei haaran nimi, tagi tai liikkuva viittaus. Jokaisessa viittauksessa on yksilöllinen `id`. `inputs`-viittaus sisältää myös `kind`-kentän.

- `software_revision` rajaa ohjelmistorepon yhteisen koodin, skeemat ja ohjelmisto-ohjeet.
- `instance_revision` rajaa instanssin määritykset, profiilit, lähderekisterin ja instanssiohjeet.
- Viittauksen `revision` on oltava sama kuin kyseisen repositorion tehtäväpyynnössä ilmoitettu revisio.
- `history.revision` on poikkeuksellisesti oma instanssirevision historiapisteensä.

## Asetussnapshot ja vastuut

`resolved_config` sisältää kaikki suorituksessa tarvittavat ratkaistut asetukset. Se ei sisällä omaa skeemaversiota, ohjetekstejä, lähderekisteriä tai RSS-historiaa. `timezone` on pakollinen instanssin konfiguraation IANA-aikavyöhyketunniste; sitä ei voi ylikirjoittaa tehtävätyypillä, profiililla tai aiheella.

Tracking-snapshot muodostetaan tehtävätyypin oletuksista, profiileista ilmoitetussa järjestyksessä ja lopuksi aiheen asetuksista. Maintenance-snapshot muodostetaan ylläpitotehtävän omista asetuksista ja suojatusta aikavyöhykkeestä. Raportintuottaja ei hae lähdemäärityksiä eikä täydennä puuttuvia arvoja itse.

## Määräaika- ja uudelleenyrityspolitiikan snapshot

Tehtävätyypin tai ylläpitotehtävän määrityksen `execution_policy` sisältää `task`- ja `receiver`-vaiheiden politiikat. Tehtäväpyynnön `deadline_at` muodostetaan `task.deadline_seconds`-arvosta. Sovellettava politiikka sisällytetään `resolved_config.execution_policy`-snapshotiin. Uudelleenyritys on tekninen jatkoyritys saman `run_id`-ajon sisällä; uusi varsinainen suoritus saa uuden `run_id`-tunnisteen.

## Tehtäväpyynnön muodostamisen revisioraja

Jonotustyönkulku lukee instanssin tarkan HEAD-revision ennen tehtävän muodostamista. Tehtäväpyynnön `instance_revision` ja kaikki sen instanssiviittaukset sidotaan tähän lähtörevisioon. `data/tehtava.json`, `runs/{run_id}/run.json` ja `runs/{run_id}/events.jsonl` kirjoitetaan tämän jälkeen yhteen uuteen commit-pakettiin. Näin tehtäväpyyntö ei viittaa itseensä sisältävään commit-SHA:han.

Käynnistysvalidointi varmistaa, että tehtäväpyynnön instanssirevisio on nykyisen HEADin esi-isä ja että sen jälkeen ei ole muutettu tehtävän käyttämiä `config/`-, `docs/`- tai `data/sources/`-sisältöjä. Jos jokin niistä on muuttunut, aktiivisen tehtävän käsittely estetään ja tehtävä on muodostettava uudelleen hyväksytyistä määrityksistä.

## Esimerkit ja testaus

- [V1 Tracking-esimerkki](../schemas/examples/task-tracking-example.json)
- [V1 Maintenance-esimerkki](../schemas/examples/task-maintenance-example.json)

Esimerkkien SHA-arvot ja tunnisteet ovat testiarvoja. Esimerkit eivät ole aktiivisia tehtäviä eivätkä käynnistä mitään ajoa. V1-skeeman positiiviset ja negatiiviset testit suoritetaan ohjelmistorepon CI:ssä.
