# Tehtäväpyynnön tietosopimus

## Tarkoitus

**Sopimuksen rajaus:** tämä dokumentti kuvaa nykyisen tehtäväpyyntösopimuksen versiota `1.0.0`, jossa tehtäväluokat ovat `tracking` ja `maintenance`. Se ei vielä toteuta yleiskäyttöisen alustan tavoitemallia. Tavoitteessa tuetaan myös `production`-tehtäväluokkaa, joka kattaa kertaluonteisen ja tarvittaessa toistuvan sisällöntuotannon. Sen suoritustapa (manuaalinen, ajastettu tai tapahtumaperusteinen) on riippumaton tehtävätyypistä. `tracking_id`, toistuva suoritusväli, raportointijakso tai RSS-historia eivät ole production-tehtävälle automaattisesti pakollisia. Nykyisiä kenttiä ei tulkita yleispäteviksi kaikille tehtävätyypeille. Laajennus suunnitellaan ja toteutetaan uutena yhteensopivana tai tarvittaessa MAJOR-versiona; nykyistä skeemaa tai aktiivista tehtävää ei muuteta tämän tavoitekirjauksen perusteella.

Tehtäväpyyntö on yksi muuttumattomiin ohjelmisto- ja instanssirevisioihin sidottu JSON-tietue. Se kuvaa yhden suorituksen raportintuottajalle. Tehtäväpyynnön muodostus ja valmiiden asetusten ratkaiseminen kuuluvat ohjauskerrokselle; raportintuottaja käsittelee annettua tietuetta eikä valitse aihetta tai yhdistä määrityksiä.

Rakenteellinen pääskeema on [`schemas/task/task-request.schema.json`](../schemas/task/task-request.schema.json). Se käyttää JSON Schema Draft 2020-12 -standardia ja tietosopimuksen versiota `1.0.0`.

## Yhteiset juuritason kentät

| Kenttä | Pakollinen | Merkitys |
|---|---:|---|
| `schema_version` | Kyllä | Tehtäväpyynnön tietosopimuksen versio, nyt `1.0.0` |
| `task_class` | Kyllä | Täsmälleen `tracking` tai `maintenance`; valitsee luokan kentät |
| `run_id` | Kyllä | Yksittäisen suorituksen yksilöivä tunniste; muodostetaan paikallisesta käynnistysajasta, offsetista ja luokkakohtaisista tunnisteista |
| `software_revision` | Kyllä | Ohjelmistorepon 40-merkkinen commit-SHA |
| `instance_revision` | Kyllä | Instanssirepon 40-merkkinen commit-SHA |
| `issued_at` | Kyllä | Tehtäväpyynnön muodostamishetki |
| `deadline_at` | Kyllä | Käsittelyn viimeinen sallittu päättymishetki; aidosti myöhempi kuin `issued_at` |
| `inputs` | Kyllä | Nolla tai useampi revisioitu aineistoviittaus |
| `instructions` | Kyllä | Ei-tyhjä luettelo revisioiduista Markdown-ohjeviittauksista |
| `resolved_config` | Kyllä | Valmiiksi ratkaistu asetussnapshot; sisältää aina IANA-`timezone`-asetuksen |

Aikaleimoissa käytetään muotoa `YYYY-MM-DDTHH:mm:ss±HH:mm`. Sekunnit ja numeerinen UTC-offset ovat pakollisia; aikavyöhykkeettömät arvot ja `Z`-merkintä eivät kelpaa. Offsetin on vastattava instanssin IANA-aikavyöhykkeen sääntöjä kyseisenä hetkenä.

## Tracking-luokka

Tracking-tehtävä sisältää yhteisten kenttien lisäksi:

| Kenttä | Pakollinen | Merkitys |
|---|---:|---|
| `tracking_id` | Kyllä | Seurattavan aihe–profiili–tehtävätyyppi-yhdistelmän pysyvä UUIDv4 |
| `topic_id` | Kyllä | Aiheen tunniste |
| `task_type` | Kyllä | Tehtävätyypin tunniste |
| `period` | Kyllä | `from`-alku ja `to`-loppu; `to: null` tarkoittaa avointa loppua |
| `history` | Kyllä | RSS-historian `repository`, `path` ja lähtöcommitin `revision` |
| `profiles` | Kyllä | Järjestetty lista profiilien tunnisteista ja revisioiduista tiedostoviittauksista; voi olla tyhjä |
| `scheduled_due_at` | Kyllä | Tracking-tehtävän suunniteltu erääntymishetki, jonka jonotustyö valitsi |

`history.repository` on aina `instance` ja polku on täsmälleen `feeds/{topic_id}/{task_type}.xml`. `history.revision` on erillinen instanssirevisioon nähden ja voi osoittaa aiempaan historian lähtötilaan.

`run_id` muodostetaan muodossa `YYYYMMDD-HHMMSS-{offset}-{topic_id}-{task_type}`, jossa offset on `pHHMM` tai `mHHMM`. Tunniste tarkistetaan muodostamalla odotettu arvo aikaleimasta ja luokkakohtaisista tunnisteista.

## Maintenance-luokka

Maintenance-tehtävä sisältää yhteisten kenttien lisäksi:

| Kenttä | Pakollinen | Merkitys |
|---|---:|---|
| `maintenance_task_id` | Kyllä | Ylläpitotehtävän pysyvä UUIDv4 |
| `maintenance_type_id` | Kyllä | Pienistä ASCII-kirjaimista, numeroista ja yhdysmerkeistä muodostuva tyyppitunniste |
| `scope` | Kyllä | `instance`, `topic`, `source` tai `repository` sekä kohteet |
| `trigger` | Kyllä | Käynnistystapa ja sen toteutunut lähde: manual sisältää `request_id`- ja `requester_id`-tiedot, scheduled `schedule`- ja `scheduled_at`-tiedot, event `event_type`-, `event_id`- ja `source_run_id`-tiedot. Kaikissa on `observed_at`. |

Maintenance-tehtävässä ei ole tracking-luokan kenttiä. Sen tarvitsemat aineistot ilmoitetaan `inputs`-viittauksissa. `run_id` muodostetaan muodossa `YYYYMMDD-HHMMSS-{offset}-maintenance-{maintenance_task_id}`.

## Revisioidut tiedosto- ja ohjeviittaukset

Jokainen `inputs`-, `instructions`- ja `profiles`-viittaus sisältää `repository`-, `path`- ja `revision`-kentät. Revisio on 40-merkkinen Git commit-SHA, ei haaran nimi, tagi tai liikkuva viittaus. Kaikissa viittauksissa on lisäksi yksilöllinen `id`. `inputs`-viittaus sisältää myös `kind`-kentän, joka kertoo aineiston tarkoituksen, esimerkiksi `source_registry` tai `topic_config`.

- `software_revision` rajaa ohjelmistorepon yhteisen koodin, skeemat ja ohjelmisto-ohjeet.
- `instance_revision` rajaa instanssin määritykset, profiilit, lähderekisterin ja instanssiohjeet.
- Viittauksen `revision` on oltava sama kuin kyseisen repositorion tehtäväpyynnössä ilmoitettu revisio.
- `history.revision` on poikkeuksellisesti oma instanssirevision historiapisteensä. Se ei korvaa `instance_revision`-kenttää eikä sitä kopioida tehtäväpyyntöön RSS-sisältönä.

Polku ratkaistaan aina ilmoitetun repositorion juuresta. Sama polku voi esiintyä molemmissa repositorioissa, joten polku yksin ei koskaan yksilöi tiedostoa.

## Asetussnapshot ja vastuut

`resolved_config` sisältää kaikki suorituksessa tarvittavat ratkaistut asetukset. Se ei sisällä omaa skeemaversiota, ohjetekstejä, lähderekisteriä tai RSS-historiaa. `timezone` on pakollinen instanssin konfiguraation IANA-aikavyöhyketunniste; sitä ei voi ylikirjoittaa tehtävätyypillä, profiililla tai aiheella. Tracking-tehtävän `scheduled_due_at` on valittu suunniteltu erääntymishetki. Se erotetaan `issued_at`-ajasta, eikä toteutuneen ajon kesto siirrä seuraavaa aikataulua.

Tracking-snapshot muodostetaan tehtävätyypin oletuksista, profiileista ilmoitetussa järjestyksessä ja lopuksi aiheen asetuksista. Sisäkkäiset objektit yhdistetään rekursiivisesti, myöhempi saman avaimen arvo korvaa aiemman ja taulukot korvataan kokonaan. Maintenance-snapshot muodostetaan ylläpitotehtävän tyypin käytettävissä olevista oletuksista ja tehtävän omista asetuksista; nykyisessä instanssimallissa ylläpitotehtävän `settings` on tämän yhdistämisen instanssikohtainen lähde. Molemmissa tapauksissa `timezone` lisätään suojattuna järjestelmäasetuksena.

Tehtävätyypin asetusskeema validoi snapshotin tehtäväkohtaiset asetukset ilman järjestelmän `timezone`-kenttää. Toiminnallinen validointi tarkistaa lisäksi, että snapshot vastaa lähdemääritysten yhdistämistulosta. Raportintuottaja ei hae lähdemäärityksiä eikä täydennä puuttuvia arvoja itse.

## Määräaika- ja uudelleenyrityspolitiikan snapshot

Tehtävätyypin tai ylläpitotehtävän määrityksen `execution_policy` sisältää `task`- ja `receiver`-vaiheiden politiikat. Kummassakin on `deadline_seconds` sekä `retry`-objekti, jonka kentät ovat `max_attempts`, `initial_delay_seconds`, `multiplier`, `max_delay_seconds` ja `jitter_percent`. Tehtäväpyynnön `deadline_at` muodostetaan `task.deadline_seconds`-arvosta. Sovellettava koko politiikka sisällytetään `resolved_config.execution_policy`-snapshotiin, jotta ajoa voidaan myöhemmin tulkita täsmälleen niillä rajoilla, joilla se käynnistettiin. Vastaanottovaiheen määräaika lasketaan vastaanoton alkaessa sen omasta `receiver.deadline_seconds`-arvosta. Muuttuneet määritykset eivät muuta jo muodostetun tehtäväpyynnön käytäntöä.

Uudelleenyritys on tekninen jatkoyritys saman `run_id`-ajon sisällä, ja se sallitaan vain politiikassa määritellyille tilapäisille virheille, kun toiminto on idempotentti. `max_attempts` sisältää alkuperäisen yrityksen. Uusi varsinainen tehtävän suoritus saa uuden `run_id`-tunnisteen. Kaikki yritysrajat, määräajat ja viiveet ovat konfiguroitavia; raportintuottajan tutkimustyötä ei käynnistetä automaattisesti uudelleen teknisenä retry-toimena.


## Tehtäväpyynnön muodostamisen revisioraja

Jonotustyönkulku lukee instanssin tarkan HEAD-revision ennen tehtävän muodostamista. Tehtäväpyynnön `instance_revision` ja kaikki sen instanssiviittaukset sidotaan tähän lähtörevisioon. `data/tehtava.json`, `runs/{run_id}/run.json` ja `runs/{run_id}/events.jsonl` kirjoitetaan tämän jälkeen yhteen uuteen commit-pakettiin. Näin tehtäväpyyntö ei yritä viitata itseensä sisältävään commit-SHA:han, mikä olisi itseensä viittaava mahdoton rakenne.

Käynnistysvalidointi varmistaa, että tehtäväpyynnön instanssirevisio on nykyisen HEADin esi-isä ja että sen jälkeen ei ole muutettu tehtävän käyttämiä `config/`-, `docs/`- tai `data/sources/`-sisältöjä. Jos jokin niistä on muuttunut, aktiivisen tehtävän käsittely estetään ja tehtävä on muodostettava uudelleen hyväksytyistä määrityksistä.

## Esimerkit ja testaus

- [Tracking-esimerkki](../schemas/examples/task-tracking-example.json)
- [Maintenance-esimerkki](../schemas/examples/task-maintenance-example.json)

Esimerkkien SHA-arvot ja tunnisteet ovat testiarvoja. Esimerkit eivät ole aktiivisia tehtäviä eivätkä käynnistä mitään ajoa. Skeeman positiiviset ja negatiiviset testit suoritetaan ohjelmistorepon CI:ssä.
