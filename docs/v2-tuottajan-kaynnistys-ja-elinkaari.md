# V2-tuottajan käynnistys ja elinkaari

**Tila:** käytössä oleva yhden ChatGPT-tuottajan toimintamalli  
**Päivitetty:** 6.12.2026

## Roolit

Aiheseuraimessa on kaksi erillistä automaatiota:

- **ChatGPT-tuottajatehtävä** käynnistyy päivittäin käyttäjän määrittämällä ajastuksella. Se lukee yhden aktiivisen tehtävän, tekee tutkimus- tai tuotantotyön ja toimittaa tuloksen instanssirepositorion `inbox`-haaraan.
- **Ulkoinen Linux-cron** käynnistää instanssin orkestroinnin 15 minuutin välein. Se ei käynnistä ChatGPT-tuottajaa eikä tee tutkimustyötä.

GitHub Actionsin omaa `schedule`-ajastusta ei käytetä Aiheseuraimen käsittelykierroksen käynnistämiseen. Cron lähettää yhden `workflow_dispatch`-pyynnön instanssin `.github/workflows/orchestrate-v2.yml`-työnkululle.

## Kolmen promptitiedoston tehtävät

- `prompts/startup/aiheseurain-chatgpt-producer-startup.txt` on pysyvä käynnistin. Se kopioidaan ajoitetun ChatGPT-tehtävän promptiin kerran. Siihen asetetaan vain instanssin `INSTANCE_REPOSITORY=OWNER/REPOSITORY`.
- `prompts/startup/aiheseurain-chatgpt-producer-startup/current.txt` on käynnistyksen ajantasainen toimintakäsikirja. Pysyvä käynnistin hakee sen ohjelmistorepon `main)-haarasta jokaisella käynnistyskerralla.
- `prompts/producer/current.txt` on yleinen tutkimus- ja raportointiprompti. Tuottaja hakee sen ohjelmistorepon `main)-haarasta jokaisella ajolla.

Käynnistimen ja promptien sisältöä ylläpidetään repositoriossa. Niiden päivittäminen ei muuta ChatGPT-tehtävän ajastusta, aikavyöhykettä, muita asetuksia tai kohdekeskustelua.

## Tehtävän käsittely

1. Tuottaja lukee instanssirepon `main)-haarasta aktiivisen tehtävän `data/producer/tehtava.json`.
2. Se lukee tehtävän `run_id)-tunnistetta vastaavan run-tietueen ja hakee tehtävän muuttumattoman sisällön sen `task_request.revision)-viitteestä. Tehtävän syötteet ja ohjeet haetaan omista täsmällisistä repository-, path- ja revision-viitteistään.
3. Ennen tutkimusta tuottaja tarkistaa saman ajon toimitustilanteen `inbox)-haarasta ja run-tietueesta. Jo toimitettua tai vastaanottoa odottavaa työtä ei tehdä uudelleen.
4. Tuottaja tekee tehtäväpyynnön mukaisen tutkimus- tai tuotantotyön ja muodostaa toimitusmetadatan sekä artefaktit.
5. Tuottaja muodostaa koko toimituksesta yhden JSON-siirtokääreen polkuun `deliveries/{delivery_id}/delivery.json`. Se tarkistaa valmiin paikallisen tiedoston JSON-syntaksin JSON-jäsentimellä ja luo GitHub Contents API:lla yhden uuden tiedoston.
6. Tuottajan työ päättyy, kun GitHub on vahvistanut tiedoston luonnin. Tuottaja ei käynnistä vastaanottoa, arkistointia tai julkaisua eikä odota niiden valmistumista.

## Vastuunjako

**Tuottaja vastaa** tutkimuksen ja raportin tehtävänmukaisuudesta, lähteiden ja epävarmuuksien asianmukaisesta kuvaamisesta, toimituksen muodostamisesta sekä lopullisen JSON-tiedoston syntaksin tarkistamisesta.

**Vastaanottaja vastaa** JSON-kääreen rakenteen ja skeeman tarkistamisesta, base64-sisällön purkamisesta, artefaktien tavukokojen ja SHA-256-tiivisteiden varmentamisesta, tehtävä- ja sisältövalidoinnista sekä toimituksen hyväksymisestä tai hylkäämisestä. Julkaisukerros julkaisee vain hyväksytyt artefaktit.

Tuottaja ei lue GitHubiin lähetettyä tiedostoa takaisin eikä tee toimituksen teknistä eheysvalidointia. GitHubin onnistunut tiedostonluonti vahvistaa vain lähetyksen, ei vastaanoton hyväksyntää tai julkaisua.

Tuottaja ei kirjoita instanssin `main)- tai `arkisto)-haaraan, muuta tehtävää tai run-tietuetta, käytä claim-, lease- tai heartbeat-mekanismeja eikä käynnistä GitHub Actions -työnkulkuja itse. Erillistä GitHub App -identiteettiä ei käytetä tuottajan toimituksiin.

## Orkestroinnin vaiheet

Ulkoinen cron käynnistää yhden orkestrointikierroksen, joka suorittaa järjestyksessä:

1. jonotarkistuksen ja tarvittaessa seuraavan tehtävän muodostamisen;
2. inbox-toimitusten vastaanoton, validoinnin ja arkistoinnin;
3. hyväksyttyjen artefaktien julkaisun ja julkisen sisällön varmennuksen;
4. terminaalitilaan päätyneiden ajojen arkistoinnin ja aktiivisen tehtävän vapauttamisen.

Virhe pysäyttää myöhemmät vaiheet. Seuraava normaali cron-kerta jatkaa tallennetusta tilasta idempotenttien käsittelysääntöjen mukaisesti.

## Tarkemmat sopimukset ja testaus

- [Pysyvä käynnistin](../prompts/startup/aiheseurain-chatgpt-producer-startup.txt)
- [Käynnistysohjekäsikirja](../prompts/startup/aiheseurain-chatgpt-producer-startup/current.txt)
- [Tuottajaprompti](../prompts/producer/current.txt)
- [Tehtäväpyyntö](task-request.md)
- [Tehtäväjono](task-queue.md)
- [Toimitus- ja ajotietosopimukset](v2-toimitus-ja-ajotietosopimukset.md)
- [Ulkoinen cron](external-cron-trigger.md)
- [Testausohje](testaus.md)
