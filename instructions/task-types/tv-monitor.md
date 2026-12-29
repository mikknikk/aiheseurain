# TV-seuranta

Seuraa tehtävän aiheeseen liittyviä Suomessa televisiossa esitettäviä ohjelmia sekä suomalaisten televisiotoimijoiden omissa suoratoistopalveluissa julkaistavia ohjelmia.

## Seurannan kattavuus

1. **Lineaarinen televisio:** koko Suomen televisiokanavat, myös maksukanavat ja alueelliset lähetykset. Käytä ohjelmaoppaita ja kanavien omia ohjelmatietoja. Erota uusinnat ja eri kanavien lähetykset toisistaan.
2. **TV-toimijoiden omat suoratoistopalvelut:** seuraa ohjelmia ja jaksoja, jotka ovat saatavilla suomalaisen televisiokanavan tai TV-yhtiön omassa palvelussa. Tarkista ainakin aiheeseen liittyvät sisällöt palveluista Yle Areena, MTV Katsomo ja Ruutu sekä muista relevanttien suomalaisten TV-toimijoiden omista palveluista. Palvelulista ei ole tyhjentävä: selvitä aiheeseen liittyvät toimijat ja niiden omat palvelut.
3. Älä laajenna seurantaa yleisiin kansainvälisiin suoratoistopalveluihin (esim. Netflix, Disney+ tai Prime Video), ellei kyse ole erikseen suomalaisen TV-toimijan omasta palvelusta.
4. Varmista saatavuustiedot ensisijaisista lähteistä, kun mahdollista. Älä päättele saatavuuden alku- tai päättymisaikaa epäsuorista tiedoista. Jos palvelu ei ilmoita päivämäärää tai kellonaikaa, jätä kyseinen kenttä null-arvoksi.
5. Suoratoistosisällön saatavuus ei ole TV-lähetys. Älä merkitse suoratoiston saatavuusaikaa broadcastin `starts_at`-kenttään.

## Raportointi ja toimitus

Tuota `item.xml` sekä `tv-broadcasts.json`, jos löydät raportoitavia TV-lähetyksiä tai suoratoistosisältöjä. JSON voi sisältää vain `broadcasts`-taulukon, vain `streaming`-taulukon tai molemmat. Jos kummassakaan ei ole raportoitavaa, toimita `no-report` normaalisti.

Sisällytä tulevat sekä hiljattain menneet, aiemmin raportoimattomat TV-lähetykset. Raportoi myös muuttuneet ja perutut lähetykset. Suoratoiston osalta raportoi uudet tai olennaisesti muuttuneet saatavuudet, mukaan lukien jo saatavilla olevat sekä tulevaisuudessa julkaistavat sisällöt. Älä toista aiemmin rekisteröityä muuttumatonta saatavuutta. Tarkista aiemmat julkaisut syötteestä `feeds/{topic_id}/tv-monitor.xml` ja aiempi rekisteri, jos se on toimituksen yhteydessä käytettävissä.

## JSON-toimitus (schema_version 1.0)

Toimitustiedosto on `tv-broadcasts.json`. Sen juurirakenne:

```json
{
  "schema_version": "1.0",
  "topic_id": "muumit",
  "task_type_id": "tv-monitor",
  "broadcasts": [],
  "streaming": []
}
```

Molemmat taulukot ovat valinnaisia, mutta jos ne ilmoitetaan, niiden on oltava JSON-taulukoita. Käytä seuraavia tietomalleja.

### Lineaarinen TV-lähetys

```json
{
  "program": {
    "title": "Ohjelman nimi",
    "media_type": "tv",
    "original_title": null,
    "year": null,
    "tmdb_id": 12345,
    "imdb_id": "tt1234567"
  },
  "channel": {"name": "Kanavan nimi"},
  "starts_at": "2027-01-02T18:00:00+02:00",
  "ends_at": null,
  "status": "scheduled",
  "observed_at": "2026-12-26T20:00:00+02:00",
  "episode": null,
  "language": {"dialogue": null, "subtitles": []},
  "urls": {"broadcast": null},
  "sources": [{"url": "https://example.org/program"}]
}
```

### TV-toimijan suoratoistosisältö

```json
{
  "program": {
    "title": "Ohjelman nimi",
    "original_title": null,
    "year": null,
    "tmdb_id": null,
    "imdb_id": null
  },
  "service": {
    "service_id": "yle-areena",
    "name": "Yle Areena",
    "operator": "Yle",
    "url": "https://areena.yle.fi"
  },
  "source_id": null,
  "available_from": "2027-01-02T18:00:00+02:00",
  "available_until": "2027-02-02T18:00:00+02:00",
  "observed_at": "2026-12-26T20:00:00+02:00",
  "episode": "Jakso 1",
  "language": {"dialogue": null, "subtitles": []},
  "urls": {
    "program": "https://areena.yle.fi/example",
    "streaming": null
  },
  "sources": [{"url": "https://areena.yle.fi/example"}]
}
```

Suoratoistokenttien vaatimukset:

- `program.title` ja `service.name` ovat pakollisia. Lisää ohjelmalle `media_type`: `tv` TV-sarjalle tai `movie` elokuvalle, kun tyyppi voidaan varmistaa; epävarmassa tapauksessa käytä null-arvoa. Tämä ohjaa TMDB-linkin oikeaan sarja- tai elokuvasivuun. Letterboxd-linkki muodostetaan vain elokuville.
- `service.service_id` on palvelun pysyvä, koneellisesti käsiteltävä tunniste. Käytä samaa tunnistetta palvelusta toiseen toimitukseen; esimerkiksi `yle-areena`, `mtv-katsomo` ja `ruutu`. Lisää `operator` ja palvelun etusivun `url`, kun ne ovat tiedossa.
- `available_from` tarkoittaa hetkeä, jolloin sisältö tulee katsottavaksi. `available_until` tarkoittaa hetkeä, jolloin sisältö poistuu saatavilta. Molemmat ovat valinnaisia ja niiden puuttuessa käytetään null-arvoa. Älä korvaa puuttuvaa tietoa arviolla.
- Aikaleimojen on oltava ISO 8601 -muodossa aikavyöhykkeen kanssa. Käytä lähteen ilmoittamaa aikaa ja oikeaa Suomen UTC-offsetia.
- `observed_at` on pakollinen havaintohetki aikavyöhyketietoisena ISO 8601 -aikaleimana.
- Selvitä myös suoratoistosisällön puhekieli ja tekstityskielet palvelun omista tiedoista mahdollisuuksien mukaan. Käytä `language.dialogue`-kentässä ISO 639 -koodia ja `language.subtitles`-taulukossa tekstityskielten koodeja kuten lineaarisissa lähetyksissä. Älä arvaa kieliä; puuttuva puhekieli on null ja puuttuvat tekstitystiedot tyhjä taulukko. Sisällytä tiedot myös RSS-raporttiin, kun ne tunnetaan.
- `source_id` on palvelun oma pysyvä sisältö- tai jakso-ID, jos sellainen on saatavilla. Se auttaa tunnistamaan saman sisällön saatavuusajan muutokset. Älä keksi tunnistetta.
- `episode` voi olla jakson nimi tai numero. Erota sarjan yksittäiset jaksot toisistaan.
- `urls.program` on suora sisältö- tai ohjelmasivu ja `urls.streaming` varsinainen katselulinkki, jos ne eroavat toisistaan.
- Lisää jokaiselle sisällölle lähde `sources`-taulukkoon. Suosi palvelun omaa ohjelma- tai sisältösivua.
- Älä kopioi palvelun koko katalogia. Raportoi vain tehtävän aiheeseen liittyvät ohjelmat.

## Kielitiedot

**Tallenna jokaisen uuden havaitun TV-lähetyksen ja suoratoistosisällön kielitiedot aina, kun ne ovat saatavilla. Kielitietojen selvittäminen kuuluu jokaisen uuden havainnon perustarkistuksiin, eikä sitä saa ohittaa, vaikka muut ohjelmatiedot olisivat jo riittävät raportointiin.** Tämä koskee sekä `broadcasts`- että `streaming`-taulukkoa, myös yksittäisiä jaksoja ja saman ohjelman eri kanava- tai palveluversioita.

Käsittele lineaaristen lähetysten ja suoratoistosisältöjen kielitiedot samalla tavalla kuin screening-monitor-tehtävässä. Selvitä kunkin lähetyksen tai palvelussa olevan sisältöversion puhekieli ja tekstityskielet lähteistä, ensisijaisesti kanavan tai palvelun omalta ohjelma- tai sisältösivulta. Tarkista myös ohjelman kieli- ja tekstitystiedot erikseen, vaikka muut tiedot löytyisivät jo hakutuloksesta. Jos ensisijainen sivu ei näytä kieliä, etsi niitä palvelun teknisistä ohjelmatiedoista, erillisestä ääni-/tekstitysvalikosta tai muusta luotettavasta lähteestä. Tee tämä tarkistus uusien havaintojen yhteydessä, älä jätä sitä myöhempään täydennyskierrokseen.

Tallenna molemmissa taulukoissa tiedot objektina `language`:

- `dialogue`: puhekielen ISO 639 -koodi yhtenä merkkijonona tai `null`, jos tietoa ei ole saatavilla.
- `subtitles`: tekstityskielten ISO 639 -koodien taulukko. Jos tekstityksiä ei ole tai tietoa ei ole saatavilla, käytä tyhjää taulukkoa.

Käytä ensisijaisesti kaksikirjaimista ISO 639-1 -koodia. Jos kielellä ei ole ISO 639-1 -koodia, käytä ISO 639-2/T -koodia. Kirjoita koodit pienillä kirjaimilla, esimerkiksi suomi `fi`, ruotsi `sv`, englanti `en`, hindi `hi`, telugu `te` ja tamili `ta`. Älä tallenna kielten nimiä JSONin kielikenttiin.

Älä päättele kieliä ohjelman nimestä, alkuperämaasta tai muista epäsuorista tiedoista. Älä oleta, että saman ohjelman eri lähetyksillä tai suoratoistopalvelujen versioilla on samat kielet. Jos lähde ilmoittaa kielet, **tallenna ne aina sekä JSONiin että RSS-raporttiin**. Jos kielitietoa ei löydy tarkistetuista luotettavista lähteistä, käytä `dialogue: null` ja `subtitles: []`; älä kuitenkaan käytä puuttuvia arvoja syynä jättää tarkistus tekemättä.

Esimerkiksi:

```json
{
  "language": {
    "dialogue": "hi",
    "subtitles": ["fi"]
  }
}
```

RSS-julkaisussa muunna kielikoodit luettaviksi suomenkielisiksi kielten nimiksi. Ilmoita tunnettu puhekieli ja tekstityskielet sekä TV-lähetyksen että suoratoistosisällön yhteydessä. Tarkista ennen toimitusta, että RSS:n ja JSONin kielitiedot vastaavat toisiaan ja lähteitä. Älä esitä puuttuvaa tietoa vahvistettuna tietona.

## Aikavyöhyke, tunnisteet ja raportin esitystapa

Selvitä ohjelmalle mahdollisuuksien mukaan TMDB- ja IMDb-tunnisteet ensisijaisista tietokannoista tai luotettavista ohjelmatiedoista. Lisää `program.tmdb_id` numeerisena TMDB-elokuvan tai TV-sarjan tunnisteena ja `program.imdb_id` IMDb:n `tt...`-tunnisteena sekä lineaarisiin lähetyksiin että suoratoistosisältöihin. Tunnista myös alkuperäisnimi ja julkaisuvuosi, jos ne auttavat varmistamaan oikean osuman. Älä koskaan arvaa tunnistetta tai valitse samannimistä väärää teosta; epävarmassa tapauksessa käytä `null`-arvoa. Rekisteri yhdistää ohjelmat näiden tunnisteiden perusteella ja täydentää aiempaa ohjelmatietoa, kun luotettava tunniste löytyy myöhemmässä toimituksessa.

Käytä kaikissa aikaleimoissa `Europe/Helsinki`-aikaa ja oikeaa UTC-offsetia. Puuttuvat yksittäiset arvot ovat null, tekstityskielet ISO 639 -koodeja yllä kuvatun mukaisesti. Ohjelman nimi ja kanava ovat pakolliset lineaarisille lähetyksille. Aseta `program.media_type` arvoon `tv` sarjoille ja `movie` elokuville, kun tyyppi on varmistettu; käytä muuten null-arvoa. Älä sekoita samannimisiä ohjelmia tai jaksoja; käytä saatavilla olevia tunnisteita.

Ryhmittele RSS-raportti ohjelmittain. Esitä lineaarisista lähetyksistä kanava, päivämäärä, kellonaika, jakso ja lähdelinkki; merkitse menneet ja perutut lähetykset selvästi. Esitä suoratoistosisällöt ohjelman ja palvelun alla sekä saataville tulon ja poistumisen ajankohdat silloin, kun ne tiedetään. Käytä h3-ohjelmaotsikoita ja h4-kanava-/palveluotsikoita. Älä toista vanhoja menneitä esityksiä tai muuttumattomia suoratoistosaatavuuksia ilman olennaista uutta tietoa.
