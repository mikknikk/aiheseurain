# Instanssin perustietojen tietosopimus

## Tarkoitus

Instanssirepositorion `config/instance.json` tunnistaa instanssin ja kertoo sen nimen, repositorion, aikavyöhykkeen sekä GitHub-näkyvyyden. Tiedoston tietosopimus on ohjelmistorepon skeemassa `schemas/definitions/instance.schema.json`.

Skeema käyttää JSON Schema Draft 2020-12 -standardia. Sen vakaa tunniste on `urn:aiheseurain:schema:instance:1.0.0`, ja tietoaineiston `schema_version` on `1.0.0`.

## Kentät

| Kenttä | Pakollinen | Muoto ja rajat | Merkitys |
|---|---|---|---|
| `schema_version` | Kyllä | Täsmälleen `1.0.0` | Tietosopimuksen versio |
| `instance_id` | Kyllä | UUIDv4 | Instanssin pysyvä tunniste; ei muutu repositorion nimen tai commitin muuttuessa |
| `name` | Kyllä | 1–100 merkkiä, ei pelkkää tyhjää tilaa | Ihmiselle näytettävä nimi |
| `repository` | Kyllä | GitHubin `owner/name` | Instanssirepositorion kanoninen tunniste |
| `timezone` | Kyllä | Olemassa oleva IANA-aikavyöhyketunniste | Instanssin yleinen aikavyöhyke |
| `visibility` | Kyllä | `public`, `private` tai `internal` | Repositorion todellista näkyvyyttä kuvaava metatieto |

Tuntemattomat kentät hylätään. Arvoja ei korjata tai normalisoida automaattisesti.

## Näkyvyyden merkitys

`visibility` on kuvailevaa metatietoa, ei GitHub-asetusten muutoskäsky. Käynnistysvalidointi vertaa arvoa GitHub API:n palauttamaan repositorion todelliseen näkyvyyteen. Puuttuva, ristiriitainen tai API:sta varmistamatta jäävä tieto estää käynnistysvalidoinnin. GitHubin näkyvyysasetusta muutetaan vain GitHubin omilla hallintatoiminnoilla.

Samalla tarkistetaan, että `repository` vastaa käynnissä olevan repositorion kanonista `owner/name`-tunnistetta. Näin perustietotiedosto ei voi ilmoittaa toista repositoriota kuin sitä, josta työnkulku käynnistyi.

## Skeeman käyttö instanssirepositoriossa

Instanssirepositorio ei ylläpidä omaa kopiota yhteisestä skeemasta. Se kutsuu ohjelmistorepon uudelleenkäytettävää käynnistystyönkulkua täsmälliseen commit-SHA:han kiinnitettynä. Työnkulku hakee skeeman samasta ohjelmistorevisiosta, jossa itse työnkulku sijaitsee, ja validoi sillä instanssin `config/instance.json`-tiedoston.

Ohjelmistorevision kanoninen arvo on instanssin `config/software.json`-tiedoston `software_revision`. Sama arvo synkronoidaan neljän käynnistävän työnkulun staattisiin `uses`-viittauksiin ja `software_revision`-syötteisiin (käynnistys, jonotus, Pages-julkaisu ja A16-auditointi). GitHub Actions ei salli näiden `uses`-viittausten muodostamista dynaamisesti JSON-asetuksesta. Siksi staattiset arvot ovat teknisiä kopioita, eivät erillisiä versionlähteitä. Kaikki viittaukset päivitetään yhdellä komennolla; katso [Ohjelmistorevision keskitetty hallinta](software-revision-management.md). Käynnistysvalidointi tarkistaa käynnistys- ja jonotusviittaukset, ja yhteispäivitysskripti tarkistaa lisäksi julkaisu- ja auditointiviittaukset ennen kirjoituksia. Skeemaa ei haeta liikkuvasta `main`-haarasta eikä ulkoisesta URL-osoitteesta.

## Esimerkit ja testaus

- Kelvollinen esimerkki: `schemas/examples/instance-valid.json`.
- Virheellinen esimerkki: `schemas/examples/instance-invalid-unknown-field.json`.
- Automaattiset kenttäkohtaiset positiiviset ja negatiiviset testit: `tests/test_instance_schema.py`.
- Paikallinen tarkistus: `python -m pip install -r requirements.txt` ja `python scripts/validate_instance.py`.

IANA-aikavyöhykkeen olemassaolo tarkistetaan skeeman lisäksi Pythonin `zoneinfo`-tietokannasta. GitHubiin kohdistuva käynnistystarkistus vertaa repositorio- ja näkyvyystiedot todelliseen GitHub API -vastaukseen.

## Ylläpito

Jos tietosopimusta muutetaan yhteensopimattomasti, skeeman ja `schema_version`-arvon versio nostetaan hallitusti. Päivitä samalla esimerkit, testit ja tämä dokumentti. Instanssin `config/instance.json` päivitetään samaan aikaan, kun uusi tietosopimus otetaan käyttöön.


## Vaiheen 3 instanssimääritykset

Instanssikohtaiset tehtävätyypit, profiilit, aiheet, ylläpitotehtävät ja lähderekisteri sijaitsevat instanssirepositoriossa. Yhteiset tarkistus- ja testitoteutukset sijaitsevat tässä ohjelmistorepositoriossa. Instanssirepo ei sisällä yhteisiä Python-skriptejä tai testejä.

Määritysten kanoniset sijainnit ovat:

- `config/task-types/{id}.json`: tehtävätyypin oletukset, asetusskeeman viite, sallitut ylikirjoituspolut, käsittely- ja lähdevaatimukset. V1-määritys sisältää nykyisen RSS-raportointilohkon; v2-määritys erottaa käsittelyn julkaisukohteista ja käyttää `period_requirement`-arvoa.
- `config/profiles/{id}.json`: uudelleenkäytettävä profiili, joka kuuluu täsmälleen yhdelle tehtävätyypille.
- `config/topics/{topic_id}.json`: aihe ja seurattava aihe–profiili–tehtävätyyppi-yhdistelmä. Pysyvä `tracking_id` yksilöi yhdistelmän; suoritusväli kuuluu tähän samaan tiedostoon. V2-määritys sisältää lisäksi erilliset julkaisukohteet.
- `config/production-tasks/{id}.json`: erillinen production-tehtävän määritys, jonka aihe ja profiilit ovat valinnaisia ja joka sisältää suoritustavan sekä nolla tai useita julkaisukohteita. `production_task_id` on vakaa, ihmisluettava slug, joka kertoo tehtävän tarkoituksen. Valinnainen `legacy_ids` säilyttää vanhat UUIDv4-viittaukset arkistoyhteensopivuutta varten.
- `config/maintenance-tasks/{id}.json`: pysyvä, ihmisluettava slug-`maintenance_task_id`, `maintenance_type_id`, eksplisiittinen scope, trigger, toimintataso ja sallittujen toimien allowlist. Valinnainen `legacy_ids` säilyttää vanhat UUIDv4-viittaukset arkistoyhteensopivuutta varten. Nykyinen V1-ylläpitotehtäväpyyntö käyttää ensimmäistä UUIDv4-aliasta, koska V1-sopimus säilyy muuttumattomana; V2 käyttää kanonista slug-tunnistetta.

Määritysten pysyvät tunnisteet (`production_task_id`, `maintenance_task_id`, `topic_id`, tehtävätyyppi- ja profiilitunnisteet) ovat pienaakkosista, numeroista ja yhdysmerkeistä muodostuvia ihmisluettavia slugeja. Tunniste ei ole muuttuva otsikko: se säilyy samana, vaikka kuvausta, asetuksia tai ohjeita päivitetään. Yksittäisten pyyntöjen, ajojen, toimitusten ja tapahtumien tunnisteet (esimerkiksi `request_id`, `run_id`, `delivery_id` ja `event_id`) säilyvät UUIDv4-tunnisteina. `tracking_id` säilyy toistaiseksi UUIDv4-tunnisteena.
- `data/production-requests/{request_id}.json`: ihmiskäyttäjän pysyvä manuaalinen pyyntö jonottaa käytössä oleva `manual`-production-määritys; pyyntö on erillinen määrityksestä eikä muuta sen asetuksia. `scripts/create_production_request.py` luo ja validoi pyynnön.
- `data/sources/registry.json`: yksi yhteinen lähderekisteri lähteineen ja sisältökanavineen.

Ihmiselle tarkoitetut pitkät tehtävä-, profiili- ja aiheohjeet ovat erillisissä Markdown-tiedostoissa, joihin JSON-määritykset viittaavat. Koneelliset asetukset eivät kopioidu ohjetiedostoihin.

### Vaiheiden 3 ja 4 raja

Vaiheessa 3 luodaan instanssikohtaiset JSON-määritykset ja niiden väliset viittaukset sekä tarkistetaan pysyvät tunnisteet, ohjetiedostojen olemassaolo ja keskeinen viittausten eheys. V1-määritykset säilyvät rinnalla; v2-tehtävätyyppi ja v2-aihemääritys irrottavat julkaisukohteet käsittelytyypistä. Production-tehtävän määritys ei edellytä tracking-yhdistelmää.

Vaiheessa 4 lisätään JSON Schema Draft 2020-12 -skeemat ja yleinen skeemavalidointikerros. Vaiheen 3 tarkistin ei väitä korvaavansa myöhempää rakenteellista skeemavalidointia. Se tarkistaa tunnisteiden yksilöllisyyden, lähde- ja kanavaviittaukset, ohjetiedostojen olemassaolon, Markdownin paikalliset linkit sekä suojattujen asetusten rajat. Se estää tunnettujen tunniste- ja viittausvirheiden päätymisen instanssin käynnistystarkistuksesta läpi.

Esimerkkimääritykset pidetään pois käytöstä, kunnes käyttäjä hyväksyy niiden käyttöönoton. Esimerkkiaihe ei saa aktivoitua, eikä tyhjä lähderekisteri tarkoita, että lähdevalinta olisi hyväksytty.


## Vaiheen 4 skeemat ja validointi

Ohjelmistorepon `schemas/`-hakemisto sisältää Draft 2020-12 -skeemat seuraaville aineistoryhmille:

- `common/`: yhteiset perustyypit sekä lähde- ja sisältökanavarakenteet;
- `configuration/`: v1- ja v2-tehtävätyypit, tehtävätyyppikohtaiset asetusskeemat, profiilit, v1- ja v2-aihemääritykset, production-tehtävät, julkaisukohteet, lähderekisteri ja lähde-ehdotukset;
- `task/`: tehtäväpyyntö v1 (tracking/maintenance) ja tehtäväpyyntö v2 (tracking/production/maintenance);
- `delivery/`: molempien tehtäväluokkien toimitusmetatiedot, havainnot, lähdetarkistukset ja laaduntarkistukset;
- `receiver/`: kanoninen ajotietue, tapahtumat, lähdetilastot ja säilytystiedot.

Jokaisella skeemalla on pysyvä URI-tunniste. Suhteelliset `$ref`-viittaukset ja yhteisten osaskeemojen URI-viittaukset ratkaistaan saman ohjelmistorevision paikallisista tiedostoista. Skeemoja ei haeta verkosta tai liikkuvasta haarasta. Vaiheen 2 `schemas/definitions/instance.schema.json` säilyy erillisenä instanssin perustietojen skeemana.

### Rakenteellinen validointi

Yhteinen tarkistin on `scripts/validate_schemas.py`. Se tarkistaa skeemojen Draft 2020-12 -rakenteen ja viittausten ratkaistavuuden, validoi JSON-tiedostoja valittua pääskeemaa vasten sekä tarkistaa `events.jsonl`-tiedoston rivi kerrallaan.

Esimerkkejä:

```bash
python scripts/validate_schemas.py --check-schemas
python scripts/validate_schemas.py --schema schemas/configuration/topic.schema.json config/topics/example-topic.json
python scripts/validate_schemas.py --events-jsonl runs/example-run/events.jsonl
```

Virheraportti kertoo tiedoston, kenttäpolun, virhetyypin ja suomenkielisen selityksen. Tarkistin ei muuta eikä normalisoi lähdeaineistoa. Riippumattomat virheet raportoidaan samalla ajolla.

### Toiminnallinen validointi

Rakenteellinen skeema ei voi yksin todistaa, että toiseen tiedostoon viitattu profiili, tehtävätyyppi, lähde tai sisältökanava todella on olemassa oikeassa repositoriossa ja oikeassa commit-revisiossa. Tätä varten on erillinen `scripts/validate_instance_functional.py`.

Toiminnallinen tarkistin varmistaa muun muassa:

- profiilien olemassaolon, tehtävätyyppisidonnaisuuden ja järjestyksen;
- lähde- ja sisältökanavaviittausten löytymisen instanssin samasta lähderekisteristä;
- tehtävätyyppien asetusskeemojen löytymisen kiinnitetystä ohjelmistorevisiosta;
- ohjetiedostojen ja muiden polkuviittausten pysymisen oikean repositorion sisällä;
- oletusten, profiilien ja aiheen asetusten yhdistämisjärjestyksen sekä sallitut ylikirjoituspolut;
- `resolved_config`-arvon kelpoisuuden tehtävätyypin asetusskeemaa vasten;
- tehtäväpyynnön, toimituksen ja ajotietueen tunnisteiden ja revisioiden vastaavuuden silloin, kun kyseiset tietueet annetaan tarkistettaviksi;
- aikaleimojen ja seurantajakson keskinäisen järjestyksen.

Käynnistystyönkulku antaa tarkistimelle täsmälliset ohjelmisto- ja instanssirevisiot. Tarkistin ei hae liikkuvaa haaraa eikä korjaa puuttuvia viittauksia.

```bash
python scripts/validate_instance_functional.py \
  --instance-root ../aiheseuranta \
  --software-root . \
  --revisions /path/to/aiheseurain-revisions.json
```

Molemmat tarkistukset suoritetaan GitHub Actionsissa. Rakenteelliset skeematestit, positiiviset ja negatiiviset tapaukset sekä toiminnallisen validoinnin regressiotestit kuuluvat ohjelmistorepoon; instanssirepoon ei kopioida yhteisiä skriptejä tai testejä.


## Vaiheen 5 tehtäväpyyntö

Tehtäväpyynnön 1.0.0-sopimus säilyy V1-jonon käyttämänä muotona. Rinnakkainen 2.0.0-skeema ja instanssin toiminnallinen validointi tukevat tracking-, production- ja maintenance-luokkia. Instanssin käynnistystyönkulku valitsee skeeman `schema_version`-kentän perusteella. V2-production-tehtävien manuaalinen, ajastettu ja tapahtumaperusteinen jonotus on toteutettu issueessa #333, mutta sen nykyinen tallennusmalli kirjoittaa tehtävät arkistohaaraan; tavoitemallin main-haaran operatiivinen säilytys toteutetaan issueessa #344. Katso [Tehtäväpyynnön tietosopimus](task-request.md). V1-jonon aktiivisen tehtäväpyynnön ainoa sallittu sijainti on `main`-haaran `data/tehtava.json`; tiedoston puuttuminen tarkoittaa, ettei aktiivista V1-tehtävää ole. V2-production-tehtävien muodostus ja jonotus on toteutettu (#333): nykyinen toteutus tallentaa tehtäväsnapshotin, runin ja tapahtumat `raportit-arkisto`-haaraan. Hyväksytty tavoitemalli (#344, ei vielä toteutettu) siirtää jonossa ja käsittelyssä olevat V2-tehtävät `main`-haaran `data/producer/`-polkuavaruuteen ja arkistoi ne vasta terminaalitilassa. V1:n ja V2:n polut pysyvät erillisinä. Tehtävän nouto-ohje on erillinen tästä JSON-tietueesta.

Instanssin käynnistysvalidointi tarkistaa V1:n kanonisen tiedoston rakenteen ja sen viittausten eheyden. Nykyinen V2-toteutus validoi V2:n run-kohtaiset tehtäväpolut ja arkistohaaran vastaanoton erillisissä työnkuluissa. Tavoitemallin mukainen main-haaran operatiivisen tehtävätilan validointi lisätään #344:n toteutuksessa. Passiiviset tracking- ja maintenance-esimerkit sijaitsevat ohjelmistorepon `schemas/examples/`-hakemistossa, eivät aktiivisen tehtävän lähteessä.


## Vaiheen 6 jonon hallinta-asetukset

`config/instance.json` sisältää nyt `queue_policy`-kokonaisuuden. Sen rakenne on:

| Polku | Muoto | Merkitys |
|---|---|---|
| `queue_policy.fairness.max_consecutive_same_class` | Positiivinen kokonaisluku | Saman tehtäväluokan peräkkäisten valintojen enimmäismäärä, kun tracking- ja maintenance-luokassa on molemmissa kelpoisia ehdokkaita |
| `queue_policy.atomic_write.max_conflict_retries` | Positiivinen kokonaisluku | Enimmäismäärä, jonka jonotustyönkulku yrittää muodostaa uuden valinnan uudelleen Git HEAD -kilpailutilanteen jälkeen |
| `queue_policy.check_interval_minutes` | Positiivinen kokonaisluku | Tarkistustyönkulun tavoiteväli, jota vasten tarkistuskatko tunnistetaan |

Asetuksille ei ole piilotettuja ohjelmistokoodin oletusarvoja: instanssi määrittää ne eksplisiittisesti. Käytössä olevassa esimerkkikonfiguraatiossa arvot ovat `2`, `3` ja `15`; ne ovat konfiguraatioarvoja, eivät yleisiä kovakoodattuja sääntöjä. Yhteinen skeema on `schemas/definitions/instance.schema.json`, ja se hylkää puuttuvat tai virheelliset arvot. `check_interval_minutes` vastaa instanssirepon `queue-check.yml`-työnkulun ajastusväliä; nykyinen tavoite on 15 minuuttia.

## Vaiheen 6 aihe- ja tehtäväkohtaiset asetukset

Aihekohtainen ensimmäinen erääntymishetki tallennetaan kunkin `config/topics/{topic_id}.json`-tiedoston pakolliseen `initial_due_at`-kenttään. Se on offsetillinen ISO 8601 -aikaleima, jonka UTC-offsetin on vastattava instanssin IANA-aikavyöhykettä. `interval` määrittää seuraavat erääntymiset alkuperäisestä ankkurista.

Tehtävätyypin ja ylläpitotehtävän määritykset sisältävät `execution_policy`-kokonaisuuden. Sen `task`- ja `receiver`-vaiheissa määritellään määräajat ja teknisten uudelleenyritysten rajat. Kaikki yritysmäärät, aikarajat ja viiveet tallennetaan määrityksiin, ja käytetty kokonaisuus kopioidaan tehtäväpyynnön `resolved_config.execution_policy`-snapshotiin.

ChatGPT-tuottajan claim/lease-asetukset määritellään production-tehtävän `execution_policy.task`-osassa ja kopioidaan muuttumattomina tehtäväsnapshotin `resolved_config.execution_policy.task`-osaan: `claim_lease_seconds` (vähintään 30 sekuntia), `heartbeat_interval_seconds` (vähintään 10 sekuntia ja lyhyempi kuin lease) sekä `max_claim_attempts` (vähintään 1). Uuden V2-production-tehtävän määritys vaatii kaikki kolme arvoa; skeema- ja instanssivalidointi pysäyttävät puutteellisen määrityksen jo ennen jonotusta. Vanhojen arkistosnapshotien lukuyhteensopivuuden vuoksi tehtäväsnapshotin skeemassa kentät säilyvät valinnaisina. Arvoja ei kovakoodata ohjelmistoon.

Instanssin claim-triggeri asennetaan kopioimalla ohjelmistorepon `templates/instance-workflows/producer-claim.yml` instanssirepon `.github/workflows/producer-claim.yml`-polkuun ja korvaamalla siinä molemmat `<PINNED_SOFTWARE_REVISION>`-paikkamerkit täsmällisellä ohjelmistorevisiolla. Työnkulku käynnistyy vain, kun `data/producer/claim-requests/**`-polkuun lisätään pyyntö; se ei käytä GitHub Actions `schedule`-triggeriä. Mallia ei ole vielä asennettu instanssirepoon.

Instanssin yleinen `queue_policy` vastaa ainoastaan tehtäväluokkien välisestä reiluudesta ja atomisen kirjoituksen konfliktirajasta. Aiheen ajoankkuri ja tehtäväkohtainen suorituspolitiikka kuuluvat niiden omiin määrityksiin. Esimerkkiaihe ja esimerkin ylläpitotehtävä pysyvät poissa käytöstä.
