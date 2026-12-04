# Aiheseuraimen testausohje

Tämä dokumentti on testauksen hakemisto. Se kertoo käytössä olevat testikokonaisuudet, niiden suorittamisen ja rajaukset. Testauksen tavoitteet ja järjestelmätason hyväksymisperiaatteet määritellään [toteutussuunnitelmassa](toteutussuunnitelma.md). Tämä ohje ei ole erillinen testaussuunnitelma eikä korvaa toteutussuunnitelmaa.

## Testausperiaate

- Jokaisen toteutusmuutoksen yhteydessä tehdään ja dokumentoidaan muutoksen kannalta olennaiset testit.
- Laajat järjestelmätason testikokonaisuudet pidetään erillisinä, kun ne testaavat eri riskejä tai integraatiorajoja.
- Testin olemassaolo ei yksin todista koko järjestelmän toimivuutta. Testin rajaukset on ilmoitettava.
- Testit käyttävät tuotantokoodia aina kun se on tarkoituksenmukaista. Ulkoiset palvelut ja oikeat instanssit pidetään erillään paikallisista ja synteettisistä testeistä.
- Testitulokset raportoidaan vaiheittain, kun se auttaa paikantamaan epäonnistumisen.

## Testikokonaisuudet

| Kokonaisuus | Tarkoitus | Suoritus |
|---|---|---|
| Yksikkö- ja sopimustestit | Moduulien toiminta, tietosopimukset ja rajatapaukset | `python -m unittest discover -s tests -v` |
| Raportintuotannon E2E-testi | Tehtävänantopyynnöstä toimituksen vastaanottoon, arkistointiin ja Pages-build-aineistoon | `python -m unittest tests.test_production_e2e -v` |
| Skeemojen validointi | JSON Schema -tiedostojen ja viittausten rakenteellinen eheys | `python scripts/validate_schemas.py` |
| Jonon ja ajoituksen testit | Ehdokkaiden valinta, reiluus, aikavyöhykkeet, triggerit ja CAS-kirjoitukset | `python -m unittest tests.test_task_queue tests.test_instance_scheduler -v` |
| Instanssin määritysten validointi | Instanssin määritysten rakenteellinen ja toiminnallinen eheys | Katso [instanssin validointiohje](instance-config.md) |
| Dokumentaation laaduntarkistus | Markdown-rakenne ja dokumentaation automaattiset laatutarkistukset | Katso [dokumentaation laaduntarkistus](dokumentaation-laaduntarkistus.md) |
| Tietoturvan tarkistukset | Julkisen sisällön, riippuvuuksien ja julkaisuketjun tietoturvaportit | GitHub Actions; katso toteutussuunnitelman A16-osuus |

Testien lähdekoodi ja CI-työnkulut ovat täsmällinen lähde sille, mitä kullakin hetkellä suoritetaan. Taulukon komennot ovat testikokonaisuuksien lähtökomentoja; yksittäisen työnkulun lisäasetukset kuvataan sen omassa tiedostossa.

## Raportintuotannon päästä päähän -testi

E2E-testin testiaineisto, vaiheet, tarkistuspisteet ja rajaukset on kuvattu [E2E-testin dokumentaatiossa](production-e2e-tests.md). Testi käyttää synteettistä testiaihetta, tehtävätyyppiä, profiilia, tehtävänantopyyntöä, raporttia ja lähde-/väiterekisteriä.

Suorita:

```bash
python -m unittest tests.test_production_e2e -v
```

Testi suoritetaan paikallisissa väliaikaisissa Git-repositorioissa. Se ei kirjoita oikeaan instanssirepositorioon, tee ulkoisia HTTP-pyyntöjä eikä deployaa testiraporttia julkiseen Pages-sivustoon. Onnistunut tulos todentaa paikallisen ohjelmistopolun ja build-aineiston muodostamisen, ei ulkoisen cronin, ChatGPT-ajastuksen tai todellisen GitHub Pages -deployn toimintaa.

## CI ja testien suorittaminen

GitHub Actions suorittaa testejä muutosten yhteydessä niiden työnkulkujen käynnistysehtojen mukaisesti. Paikallinen testiajo ei korvaa kyseisen muutoksen CI-tulosten tarkistamista.

Ennen muutoksen päättämistä:
1. suorita muutettuun toiminnallisuuteen liittyvät kohdennetut testit;
2. suorita tarvittaessa koko yksikkö- ja sopimustestikokonaisuus;
3. tarkista asiaankuuluvien GitHub Actions -työnkulkujen tulokset;
4. päivitä tätä ohjetta tai tarkempaa testidokumenttia, jos suorituskomento, kattavuus tai rajaus muuttui.

## Kattavuuden rajat ja avoimet todentamistarpeet

Paikallinen E2E-testi ei yksin varmista seuraavia ulkoisia tai ympäristöriippuvaisia asioita:
- ChatGPT:n ajoitetun tuottajatehtävän todellinen käynnistyminen ja promptin noudattaminen;
- ulkoisen cronin ja GitHub Actionsin todellinen yhteistoiminta;
- instanssirepositorion oikeiden haarojen ja käyttöoikeuksien toiminta päästä päähän;
- todellisen GitHub Pages -deployn onnistuminen ja julkisen URL:n saavutettavuus;
- kaikki virheistä palautumisen, uudelleenyritysten ja rinnakkaisten kirjoitusten tilanteet;
- tuotetun tutkimuksen sisällöllinen laatu ja lähteiden luotettavuus.

Näitä varmennetaan erillisillä integraatio-, palautumis-, tietoturva- ja käyttöönoton tarkistuksilla sitä mukaa kuin vastaavat ympäristöt ja toteutusvaiheet ovat käytettävissä. Tarkistamatta olevaa ominaisuutta ei merkitä testatuksi.

## Liittyvät ohjeet

- [Raportintuotannon päästä päähän -testi](production-e2e-tests.md)
- [Instanssin määritysten validointi](instance-config.md)
- [Dokumentaation laaduntarkistus](dokumentaation-laaduntarkistus.md)
- [Toteutussuunnitelma](toteutussuunnitelma.md)
- [Tehtäväjono](task-queue.md)