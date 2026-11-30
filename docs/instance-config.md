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

Ohjelmistorevision kanoninen arvo on instanssin `config/software.json`-tiedoston `software_revision`. Instanssin kutsuvan työnkulun staattisen `uses`-viittauksen SHA-osan on oltava täsmälleen sama arvo. Instanssirepon CI tarkistaa vastaavuuden ennen käynnistystyönkulun käyttöä. Skeemaa ei haeta liikkuvasta `main`-haarasta eikä ulkoisesta URL-osoitteesta.

## Esimerkit ja testaus

- Kelvollinen esimerkki: `schemas/examples/instance-valid.json`.
- Virheellinen esimerkki: `schemas/examples/instance-invalid-unknown-field.json`.
- Automaattiset kenttäkohtaiset positiiviset ja negatiiviset testit: `tests/test_instance_schema.py`.
- Paikallinen tarkistus: `python -m pip install -r requirements.txt` ja `python scripts/validate_instance.py`.

IANA-aikavyöhykkeen olemassaolo tarkistetaan skeeman lisäksi Pythonin `zoneinfo`-tietokannasta. GitHubiin kohdistuva käynnistystarkistus vertaa repositorio- ja näkyvyystiedot todelliseen GitHub API -vastaukseen.

## Ylläpito

Jos tietosopimusta muutetaan yhteensopimattomasti, skeeman ja `schema_version`-arvon versio nostetaan hallitusti. Päivitä samalla esimerkit, testit ja tämä dokumentti. Instanssin `config/instance.json` päivitetään samaan aikaan, kun uusi tietosopimus otetaan käyttöön.
