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
- Tehtävän ja ajon `software_revision` voidaan säilyttää informatiivisena luontirevisiona; sitä ei verrata myöhempien ajojen käyttämään ohjelmistorevisioon.
- Pages-julkaisun varmennus lukee oman ohjelmistorevisionsa ja kirjaa sen turvallisuusportin tietoihin.
- Ohjelmiston `main`-haaran muutokset tulevat käyttöön seuraavissa käsittelyvaiheissa. Aiemman tehtävän ohjelmistorevisio ei ole yhteensopivuusraja eikä estä sen jatkokäsittelyä.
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

Työnkulun kutsurajapinta, lukuoikeudet, instanssin revisiohaku ja validointikomennot tarkistetaan automaattisissa testeissä. Yhteisen ohjelmiston muutokset tulevat käyttöön seuraavissa ajoissa `main`-haaran kautta. Ohjelmistorevision kirjaaminen on vain diagnostiikkaa; tehtävän ja nykyisen ohjelmiston välistä revisiovertailua ei tehdä.
