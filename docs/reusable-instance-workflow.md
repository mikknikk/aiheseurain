# Instanssin uudelleenkäytettävä käynnistystyönkulku

## Tarkoitus

Ohjelmistorepon `.github/workflows/instance-start.yml` on instanssirepositorioiden kutsuttava GitHub Actions -työnkulku. Se validoi kutsuvan instanssirevision `config/instance.json`-tiedoston ohjelmistorevision mukana tulevalla skeemalla ja tarkistaa instanssin repositoriotiedot GitHub API:sta.

Työnkulku ei julkaise aineistoa, muuta GitHub-asetuksia, kirjoita instanssirepoon eikä kopioi instanssikohtaisia tietoja ohjelmistorepoon.

## Kutsurajapinta

Työnkulku kutsutaan `workflow_call`-rajapinnan kautta. Kutsujan on annettava yksi pakollinen merkkijonosyöte:

| Syöte | Pakollinen | Sisältö |
|---|---|---|
| `software_revision` | Kyllä | Täsmälleen 40 heksadesimaalimerkkiä sisältävä ohjelmistorevision commit-SHA |

Syötteen on oltava sama SHA, johon kutsujan `uses`-viittaus on kiinnitetty ja joka on kirjattu `config/software.json`-tiedoston `software_revision`-kenttään. GitHub Actions ei pysty muodostamaan `uses`-viittausta dynaamisesti JSON-tiedostosta. Siksi sama kanoninen SHA synkronoidaan myös muiden käynnistävien työnkulkujen staattisiin viittauksiin. Kaikki neljä käynnistys-, jonotus-, Pages- ja auditointityönkulkua päivitetään yhdellä yhteisellä työkalulla; katso [Ohjelmistorevision keskitetty hallinta](software-revision-management.md).

Esimerkki kutsusta (SHA on korvattava instanssin kanonisella ohjelmistorevisiolla):

```yaml
jobs:
  start:
    uses: mikknikk/aiheseurain/.github/workflows/instance-start.yml@<SOFTWARE_COMMIT_SHA>
    with:
      software_revision: <SOFTWARE_COMMIT_SHA>
    permissions:
      contents: read
```

Kutsujan tulee määritellä myös käynnistystapa, kuten `push`, `pull_request` tai manuaalinen `workflow_dispatch`, omassa työnkulkutiedostossaan. Uudelleenkäytettävä työnkulku ei luo omaa ajastusta tai käynnistystapahtumaa.

## Revisiot ja tiedostojen haku

- Instanssin `config/instance.json` haetaan kutsuvan repositorion käynnistäneestä commitista (`github.sha`).
- Skeema, validaattori ja riippuvuudet haetaan ohjelmistorepositoriosta syötteessä ilmoitetusta muuttumattomasta commit-SHA:sta.
- Ohjelmistorevision on oltava sama kuin kutsuvan työnkulun `uses`-viittauksen SHA ja instanssin `config/software.json`-tiedoston `software_revision`.
- Liikkuvaa `main`-haaraa tai tagia ei käytetä.
- Instanssirepon sisältöä ei kopioida ohjelmistorepon puolelle.

Kutsurajapinnan ohjelmistorevisiota ei hyväksytä luotettavaksi vain siksi, että se on 40-merkkinen SHA. Instanssirepon oma CI tarkistaa, että se vastaa molempia muita kiinnityksiä.

## Käyttöoikeudet ja tietoturva

Työnkulku pyytää vain `contents: read` -oikeuden. Checkout-toiminnoissa Git-tunnistetietojen pysyvä tallennus poistetaan käytöstä. Työnkulku käyttää GitHub API:n lukemiseen kutsuvan ajon `GITHUB_TOKEN`-tunnistetta; tunnistetta ei tulosteta eikä tallenneta tiedostoihin.

Validointi epäonnistuu, jos:
- perustietotiedosto puuttuu tai ei vastaa skeemaa;
- IANA-aikavyöhyketunniste ei ole käytettävissä;
- repositorion nimi ei vastaa kutsuvaa repositoriota;
- GitHub API ei vastaa tai repositoriotietoa ei voida lukea;
- ilmoitettu näkyvyys ei vastaa GitHubin todellista näkyvyyttä;
- ohjelmistorevision syöte ei ole 40-merkkinen lowercase commit-SHA.

Työnkulku ei muuta repositorion näkyvyysasetusta. `visibility` on ainoastaan tarkistettava metatieto.

## Testaus ja ylläpito

Työnkulun rajapinta, lukuoikeudet, revisioviittaukset ja validointikomennon parametrit tarkistetaan automaattisissa testeissä. Skeeman ja validaattorin päivitys tehdään ohjelmistorepoon; instanssirepo ottaa uuden version käyttöön muuttamalla samassa commitissa `config/software.json`-arvoa, `uses`-viittausta ja kutsun `software_revision`-syötettä.

Käyttöönoton jälkeen instanssirepon CI tarkistaa myös, että `software_repository` osoittaa tähän ohjelmistorepoon ja että `uses`-polku on täsmälleen `.github/workflows/instance-start.yml`.
