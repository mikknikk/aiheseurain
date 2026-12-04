# Raportintuotannon päästä päähän -testi

Tämä on yksityiskohtainen testikuvaus. Kaikkien testikokonaisuuksien yleiset suoritusohjeet löytyvät [testausohjeesta](testaus.md).

Ohjelmistorepon `tests/test_production_e2e.py` simuloi tuotantotehtävän koko paikallisen elinkaaren. Testi käyttää samoja tuotantokoodin funktioita kuin varsinaiset työnkulut; se ei korvaa niitä mockeilla.

## Testiaineisto

Aineisto on hakemistossa `tests/fixtures/production-e2e/`:

- `instance/config/topics/test-topic.json`: testiaihe
- `instance/config/task-types/test-research.json`: tutkimustehtävätyyppi
- `instance/config/profiles/test-profile.json`: tehtäväprofiili
- `instance/config/production-tasks/test-report.json`: manuaalisesti käynnistettävä testituotantotehtävä
- `instance/data/production-requests/`: testin tehtävänantopyyntö
- `delivery/report.html` ja `delivery/evidence.json`: synteettinen testiraportti ja lähde-/väiterekisteri
- `delivery/delivery-template.json`: toimitusmanifestin pohja, jonka testi täydentää ajon tunnisteilla, revisioilla ja tiivisteillä

Testiaihe on olemassa, mutta poissa normaalista tracking-ajosta (`enabled: false`). Testituotantotehtävä viittaa siihen nimenomaisesti. Testi kopioi aineiston väliaikaiseen hakemistoon eikä kirjoita varsinaiseen instanssirepositorioon.

## Testattava prosessi

Testi käy vaiheet järjestyksessä ja merkitsee kunkin erikseen onnistuneeksi tai epäonnistuneeksi:

1. Testimääritysten ja sisäisten viittausten validointi.
2. Manuaalisen production-pyynnön lukeminen ja jonoehdokkaan muodostaminen.
3. Aktiivisen tehtävän kirjoittaminen `data/producer/tehtava.json`-tiedostoon sekä runin ja aloitustapahtumien viimeistely.
4. Synteettisen raportin ja toimitusmanifestin muodostaminen `inbox`-haaran rakennetta vastaavaan testihakemistoon.
5. Varsinaisen vastaanottajan suoritus: tehtäväsnapshotin lukeminen täsmällisestä Git-revisiosta, skeema-, sisältö-, viite- ja eheystarkistukset sekä hyväksytyn toimituksen arkistointi.
6. Varsinaisen HTML-julkaisuadapterin suoritus ja muuttumattoman julkaisuaikeen tallentaminen.
7. Julkaisupayloadin kirjoittaminen testin `main`-haaraan ja commitin sisältötiivisteen tarkistaminen.
8. GitHub Pages -aineiston rakentaminen ja julkaistun HTML:n sekä sen tiivisteen paikallinen todentaminen.
9. Terminaalisen tehtävän, runin ja tapahtumahistorian arkistointi sekä aktiivisen tehtävän poistaminen vasta arkistokuitin jälkeen.

Onnistuneen testin tulosteessa on `E2E_STAGE_REPORT`-JSON, jossa kaikkien 13 tarkistuspisteen tilana on `passed`; tarkistuspisteet ryhmittyvät yhdeksään prosessivaiheeseen. Epäonnistuminen nimeää ensimmäisen pysähtyneen vaiheen.

## Rajaus

Testi käyttää väliaikaisia paikallisia Git-repositorioita ja tuotannon julkaisu-/arkistointifunktioita. Se todentaa julkiseen `main`-haaraan vietävän payloadin sekä GitHub Pages -build-artifaktin. Se **ei** deployaa testiraporttia GitHub Pagesiin, tee ulkoista HTTP-pyyntöä eikä muuta `mikknikk/aiheseuranta`-instanssia.

Aja erikseen:

```bash
python -m unittest tests.test_production_e2e -v
```

Koko ohjelmiston yksikkö- ja sopimustestit ajetaan tavallisen `.github/workflows/test-instance-schema.yml`-työnkulun yhteydessä.
