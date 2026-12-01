# Tehtäväpyynnön tietosopimus

## Tarkoitus

**Nykyinen sopimus:** tämä dokumentti kuvaa edelleen käytössä olevan tehtäväpyyntösopimuksen versiota `1.0.0`, jonka tehtäväluokat ovat `tracking` ja `maintenance`. Sen rakenne ja skeema säilyvät muuttumattomina.

Yleiskäyttöisen tavoitemallin tehtäväpyynnön versio on suunniteltu erillisessä dokumentissa [Yleiskäyttöisyyden määritys- ja tehtäväpyyntösopimukset](yleiskayttoisyyden-maaritys-ja-tehtavapyyntosopimukset.md). Tavoitteessa on lisäksi `production`-tehtäväluokka. Tavoitemalli erottaa tehtäväluokan, tehtävätyypin, aiheen ja käynnistystavan sekä tekee aikavälistä, profiileista ja aiheen viittauksesta luokkakohtaisia. Uusi sopimus on tarkoitus ottaa käyttöön MAJOR-versiona `2.0.0`; sitä ei ole vielä toteutettu.

Tehtäväpyyntö on yksi muuttumattomiin ohjelmisto- ja instanssirevisioihin sidottu JSON-tietue. Se kuvaa yhden suorituksen raportintuottajalle. Tehtäväpyynnön muodostus ja valmiiden asetusten ratkaiseminen kuuluvat ohjauskerrokselle; raportintuottaja käsittelee annettua tietuetta eikä valitse aihetta tai yhdistä määrityksiä.

Rakenteellinen nykyinen pääskeema on [`schemas/task/task-request.schema.json`](../schemas/task/task-request.schema.json`. Se käyttää JSON Schema Draft 2020-12 -standardia ja tietosopimuksen versiota `1.0.0`.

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
