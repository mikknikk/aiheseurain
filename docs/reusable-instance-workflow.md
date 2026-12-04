# Instanssin uudelleenkäytettävä käynnistystyönkulku

## Tarkoitus

Ohjelmistorepon `.github/workflows/instance-start.yml` on instanssirepositorioiden kutsuttava GitHub Actions -työnkulku. Se validoi kutsuvan instanssirevision `config/instance.json`-tiedoston ohjelmistorepon `main`-haarasta haettavalla skeemalla ja tarkistaa instanssin repositoriotiedot GitHub API:sta.

Työnkulku ei julkaise aineistoa, muuta GitHub-asetuksia, kirjoita instanssirepoon eikä kopioi instanssikohtaisia tietoja ohjelmistorepoon.

Tämä on nykyisen GitHub-suoritusympäristön sovitin, ei Aiheseuraimen käsittelylogiikan omistaja. Varsinaiset jonotus-, vastaanotto-, arkistointi- ja julkaisusäännöt toteutetaan ohjelmistorepon testattavissa ohjelmissa. Operatiiviset tilamuutokset käynnistetään normaalisti ulkoisen cronin orkestrointikierroksella; hakemistomuutokset eivät käynnistä niitä. Erilliselle palvelimelle siirtyminen edellyttää Actions-työnkulkujen korvaamista suoritusajurilla, ei liiketoimintasääntöjen uudelleentoteutusta.

## Kutsurajapinta

Työnkulku kutsutaan `workflow_call`-rajapinnan kautta ilman ohjelmistoversiota koskevia syötteitä. Instanssirepon kutsu käyttää yhteisen ohjelmiston `main`-haaraa:

```yaml
jobs:
  start:
    uses: mikknikk/aiheseurain/.github/workflows/instance-start.yml@main
    permissions:
      contents: read
```

Kutsujan tulee määritellä käynnistystapa, kuten `push`, `pull_request` tai manuaalinen `workflow_dispatch`, omassa työnkulkutiedostossaan. Uudelleenkäytettävä työnkulku ei luo omaa ajastusta tai käynnistystapahtumaa.

## Revisiot ja tiedostojen haku

- Instanssin `config/instance.json` haetaan kutsuvan repositorion käynnistäneestä commitista (`github.sha`).
- Skeema, validaattori ja riippuvuudet haetaan ohjelmistorepositorion `main`-haarasta.
- Tehtävän muodostava jonotustyönkulku lukee ohjelmistocheckoutin todellisen commitin `git rev-parse HEAD` -komennolla ja kirjaa SHA:n tehtävän ja ajon `software_revision`-arvoksi.
- Pages-julkaisun varmennus lukee oman ohjelmistorevisionsa ja kirjaa sen turvallisuusportin tietoihin.
- Tehtäväpyynnön `software_revision` tarkoittaa tehtävän muodostamisen yhteydessä käytettyä ohjelmistorevisiota. Se on jäljitettävyystieto, ei instanssin ohjelmistokiinnitys.
- Instanssirepon sisältöä ei kopioida ohjelmistorepon puolelle.

Ohjelmiston `main` voi muuttua kahden ajon välillä. Tämä on V1:n yksinkertaistettu kehitysmalli; yksittäisen ajon käyttämä tarkka revisio säilyy silti jäljitettävänä.

## Käyttöoikeudet ja tietoturva

Työnkulku pyytää vain `contents: read` -oikeuden. Checkout-toiminnoissa Git-tunnistetietojen pysyvä tallennus poistetaan käytöstä. Työnkulku käyttää GitHub API:n lukemiseen kutsuvan ajon `GITHUB_TOKEN`-tunnistetta; tunnistetta ei tulosteta eikä tallenneta tiedostoihin.

Validointi epäonnistuu, jos:
- perustietotiedosto puuttuu tai ei vastaa skeemaa;
- IANA-aikavyöhyketunniste ei ole käytettävissä;
- repositorion nimi ei vastaa kutsuvaa repositoriota;
- GitHub API ei vastaa tai repositoriotietoa ei voida lukea;
- ilmoitettu näkyvyys ei vastaa GitHubin todellista näkyvyyttä.

Työnkulku ei muuta repositorion näkyvyysasetusta. `visibility` on ainoastaan tarkistettava metatieto.

## Testaus ja ylläpito

Työnkulun kutsurajapinta, lukuoikeudet, instanssin revisiohaku ja validointikomennot tarkistetaan automaattisissa testeissä. Yhteisen ohjelmiston muutokset tulevat käyttöön seuraavissa ajoissa `main`-haaran kautta. Todellisen käytetyn ohjelmistorevision automaattinen kirjaaminen säilytetään.
