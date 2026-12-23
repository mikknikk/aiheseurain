# Näytösvahti

## 1. Tehtävän tarkoitus

Tehtävän tarkoituksena on etsiä ja koota tehtävän aiheeseen liittyvien elokuvien Suomessa järjestettävät näytökset.

Raportin tulee antaa mahdollisimman kattava ja ajantasainen kuva löydetyistä näytöksistä. Se sisältää sekä tulevat näytökset että hiljattain menneet näytökset, joita ei ole vielä aikaisemmissa raporteissa ilmoitettu.

Tehtävä tuottaa kaksi tiedostoa:

- `item.xml`: RSS-julkaisu, jossa näytökset esitetään helposti luettavana luettelona.
- `screenings.json`: rakenteinen JSON-raportti, jossa jokainen näytös tallennetaan omana tietueenaan myöhempää tietokantaan tallentamista ja jatkokäsittelyä varten. Tiedostoa ei tarvitse toimittaa, jos raportoitavia näytöksiä ei löytynyt.

Tehtävä ei itse ylläpidä yhteistä tietokantaa eikä päivitä aiempien tehtäväkertojen JSON-tiedostoja.

## 2. Alueellinen kattavuus

Seuranta kattaa koko Suomen.

Älä rajoita hakua suuriin kaupunkeihin tai tunnettuihin elokuvateatteriketjuihin. Huomioi myös pienemmät paikkakunnat ja paikalliset tapahtumapaikat.

Näytöspaikkoja voivat olla esimerkiksi:

- elokuvateatterit
- elokuvafestivaalit
- elokuvakerhot
- museot ja kulttuurikeskukset
- ulkoilmanäytökset
- pop-up-näytökset ja muut tilapäiset tapahtumapaikat
- muut julkiset tai yleisölle avoimet näytökset.

Mukaan otetaan myös yksittäiset erikoisnäytökset ja tavallisesta ohjelmistosta poikkeavat näytökset.

Pelkästään verkossa katsottavat elokuvat eivät kuulu tehtävään.

## 3. Lähteet ja tiedonhaku

Käytä useita lähdetyyppejä, jotta näytöksiä ei jää löytymättä.

Ensisijaisia lähteitä ovat:

- elokuvateatterien omat ohjelmisto- ja näytössivut
- festivaalien ja tapahtumien ohjelmistot
- elokuvakerhojen ja muiden järjestäjien sivut
- elokuvien levittäjien ja virallisten edustajien sivut
- näytöspaikkojen omat lipunmyynti- ja varauspalvelut.

Täydennä hakua tarvittaessa seuraavilla lähteillä:

- kolmannen osapuolen elokuvateatteri- ja näytöstietokannat
- lipunmyyntipalvelut
- tapahtumakalenterit
- paikallismediat
- muut elokuvanäytöksiä kokoavat palvelut.

Älä tyydy pelkästään virallisten elokuvateatterien ohjelmistoihin. Kolmannen osapuolen palveluita tulee käyttää myös uusien näytösten löytämiseen.

Varmista löydetty näytös ensisijaisesta lähteestä aina, kun se on mahdollista. Jos näytös löytyy vain kolmannen osapuolen lähteestä, sen voi ottaa mukaan, mutta älä esitä tietoa ensisijaisesta lähteestä varmennettuna.

Suosi suoraa linkkiä yksittäisen näytöksen tietoihin. Jos sellaista ei ole saatavilla, käytä kyseisen elokuvan tai näytöspaikan ohjelmistosivua.

## 4. Näytösten tunnistaminen ja tietosisältö

Jokaisesta näytöksestä pyritään selvittämään seuraavat tiedot:

- elokuvan nimi
- elokuvan alkuperäinen nimi, jos saatavilla
- valmistumisvuosi, jos saatavilla
- elokuvan TMDB-tunniste, jos saatavilla
- elokuvan IMDb-tunniste, jos saatavilla
- näytöksen päivämäärä ja alkamisaika
- paikkakunta
- näytöspaikan nimi
- näytössalin nimi tai numero, jos saatavilla
- näytöspaikan osoite, jos saatavilla
- elokuvan puhekieli
- tekstityskielet
- linkki näytöksen tietoihin
- linkki lipunmyyntiin, jos saatavilla.

Elokuvan tunnisteet tulee selvittää ensisijaisesti seuraavista tietokannoista:

- The Movie Database (TMDB)
- Internet Movie Database (IMDb).

Varmista, että tunnisteet viittaavat juuri kyseiseen elokuvaan. Käytä tunnistamisessa apuna elokuvan alkuperäistä nimeä, valmistumisvuotta ja muita saatavilla olevia tietoja.

Älä sekoita samannimisiä elokuvia keskenään. Älä myöskään käytä esimerkiksi uusintaversion tunnistetta alkuperäisen elokuvan tunnisteena.

Jos oikeaa tunnistetta ei löydy tai sitä ei pystytä luotettavasti varmistamaan, jätä kyseinen tunniste puuttuvaksi eli käytä JSONissa arvoa `null`.

Älä päättele puhe- tai tekstityskieliä elokuvan nimen, alkuperämaan tai muiden epäsuorien tietojen perusteella.

Jos kielitietoa ei löydy, merkitse se puuttuvaksi. Älä arvaa.

Erota toisistaan eri ajankohtina tai eri paikoissa järjestettävät näytökset. Sama elokuva voi siis esiintyä raportissa useita kertoja.

Jos sama näytös löytyy useasta lähteestä, käsittele sitä yhtenä näytöksenä ja yhdistä siihen liittyvät lähdetiedot.

## 5. Ajankohdat ja aikavyöhyke

Esitä kaikki näytösajat Suomen paikallisessa ajassa.

JSON-tiedoston aikaleimoissa käytetään ISO 8601 -muotoa ja Suomen kulloinkin voimassa olevaa UTC-offsetia.

Aikavyöhykkeen tunniste on:

`Europe/Helsinki`

Esimerkiksi:

`2026-12-12T18:30:00+02:00`

Huomioi kesä- ja talviajan vaihtelut. Älä käytä kiinteää UTC-offsetia kaikille vuoden päiville.

Jos näytöksen alkamisaika ei ole tiedossa, älä keksi sitä. Puuttuva tieto tallennetaan JSONiin arvolla `null`.

## 6. Näytösten kielitiedot

Tallenna JSON-raportin kielitiedot ISO 639 -standardin mukaisina kielikoodeina.

Käytä ensisijaisesti kaksikirjaimista ISO 639-1 -koodia. Jos kielellä ei ole ISO 639-1 -koodia, käytä ISO 639-2/T -koodia.

Koodit kirjoitetaan pienillä kirjaimilla.

Esimerkkejä:

| Kieli | Koodi |
|---|---|
| suomi | `fi` |
| ruotsi | `sv` |
| englanti | `en` |
| japani | `ja` |
| saksa | `de` |
| ranska | `fr` |
| italia | `it` |
| espanja | `es` |
| venäjä | `ru` |
| kiina | `zh` |
| hindi | `hi` |
| telugu | `te` |
| tamili | `ta` |

Puhekieli tallennetaan yhtenä kielikoodina tai arvona `null`, jos tieto ei ole saatavilla.

Tekstityskielet tallennetaan kielikoodien taulukkona. Jos tekstityskieliä ei ole tai niitä koskevaa tietoa ei ole saatavilla, käytä tyhjää taulukkoa.

RSS-julkaisussa kielikoodit muunnetaan aina suomenkielisiksi kielten nimiksi. Älä näytä lukijalle ISO-koodeja RSS-sisällössä missään tilanteessa, jossa kieli voidaan tunnistaa.

Muunnos tehdään ennen RSS-sisällön muodostamista erillisellä kielikoodien ja suomenkielisten nimien vastaavuustaulukolla. Tunnista sekä ISO 639-1 -kaksikirjaimiset että ISO 639-2/T -kolmikirjaimiset koodit. Koodit käsitellään kirjainkoosta riippumatta normalisoimalla ne pieniksi kirjaimiksi.

Käytä vähintään seuraavia suomenkielisiä nimiä:

| ISO 639-1 | ISO 639-2/T | Raportissa |
|---|---|---|
| fi | fin | suomi |
| sv | swe | ruotsi |
| en | eng | englanti |
| ja | jpn | japani |
| zh | zho | kiina |
| hi | hin | hindi |
| te | tel | telugu |
| ta | tam | tamili |
| ko | kor | korea |
| th | tha | thai |
| id | ind | indonesia |
| ms | msa | malaiji |
| ar | ara | arabia |
| bn | ben | bengali |
| ur | urd | urdu |
| fa | fas | persia |
| he | heb | heprea |
| tr | tur | turkki |
| ru | rus | venäjä |
| uk | ukr | ukraina |
| pl | pol | puola |
| cs | ces | tšekki |
| sk | slk | slovakki |
| de | deu | saksa |
| fr | fra | ranska |
| it | ita | italia |
| es | spa | espanja |
| pt | por | portugali |
| nl | nld | hollanti |
| da | dan | tanska |
| no | nor | norja |
| is | isl | islanti |
| el | ell | kreikka |
| hu | hun | unkari |
| ro | ron | romania |
| bg | bul | bulgaria |
| hr | hrv | kroatia |
| sr | srp | serbia |
| sl | slv | sloveeni |
| et | est | viro |
| lv | lav | latvia |
| lt | lit | liettua |
| sw | swa | swahili |
| am | amh | amhara |
| ne | nep | nepali |
| si | sin | sinhala |
| my | mya | burma |
| km | khm | khmer |
| mn | mon | mongoli |
| yue | yue | kantoninkiina |

Jos käytetty koodi ei löydy vastaavuustaulukosta, selvitä sen suomenkielinen nimi ISO 639 -koodin perusteella. Jos nimeä ei voida luotettavasti selvittää, säilytä alkuperäinen koodi näkyvissä äläkä jätä kielitietoa pois.

Puhekieli esitetään esimerkiksi muodossa `Puhekieli: japani`. Tekstityskielet esitetään esimerkiksi muodossa `Tekstitys: suomi, ruotsi`. Jos tekstityskieliä on useita, näytä kaikki suomenkieliset nimet pilkuilla eroteltuina. Älä lisää koodia nimen perään sulkeisiin.

JSON-raportin `language.dialogue`- ja `language.subtitles`-kentissä säilytetään edelleen ISO-koodit. Muunnos koskee RSS-julkaisun lukijalle näkyvää esitystapaa, ei rakenteista JSON-aineistoa.

## 7. Hiljattain menneet näytökset

Ota mukaan myös hiljattain menneitä näytöksiä, jos niitä ei ole vielä ilmoitettu aiemmissa raporteissa.

Tämä koskee esimerkiksi tilanteita, joissa:

- näytös löytyy vasta sen järjestämisen jälkeen
- näytöksen tiedot ovat tulleet julkisesti saataville myöhässä
- näytös on jäänyt aiemmassa raportissa huomaamatta.

Näytös voidaan ottaa mukaan, vaikka sen ajankohta olisi ennen tehtävän `period_start`-ajankohtaa, jos kyseessä on uusi, aiemmin raportoimaton löytö.

Tarkoituksena ei ole muodostaa rajatonta historiallista näytösluetteloa. Keskity hiljattain järjestettyihin näytöksiin ja aiemmin ilmoittamatta jääneisiin löydöksiin.

Merkitse JSONissa mennyt näytös tilaan `completed`.

RSS-julkaisussa ilmaise selvästi, että näytös on mennyt, esimerkiksi merkinnällä "Mennyt näytös".

Älä toista jo aiemmin ilmoitettuja menneitä näytöksiä ilman olennaista uutta tietoa tai korjausta.

## 8. Aiemmat julkaisut ja muutokset

Tarkista ennen raportin muodostamista aiemmat julkaisut Julkaisurepositorion (`mikknikk/aiheseurain-publications`) seuraavasta tiedostosta:

`mikknikk/aiheseurain-publications/feeds/{topic_id}/screening-monitor.xml`

Vertaa löydettyjä näytöksiä aikaisemmin julkaistuihin tietoihin.

Tunnista erityisesti:

- kokonaan uudet näytökset
- aiemmin ilmoitettujen näytösten muuttuneet ajat
- uudet näytöspaikat
- peruuntuneet näytökset
- aiemmin ilmoittamatta jääneet menneet näytökset.

Uusi näytösaika on uusi tieto, vaikka sama elokuva olisi jo aiemmin ilmoitettu.

RSS-julkaisun tarkoituksena on esittää ajantasainen tilanne. Poista tulevien näytösten luettelosta jo menneet ja peruuntuneet näytökset. Aiemmin ilmoittamatta jääneet menneet näytökset voidaan kuitenkin julkaista kohdan 7 mukaisesti.

Älä jätä vanhoja tietoja mukaan vain siksi, että ne ovat olleet aikaisemmassa RSS-julkaisussa.

## 9. RSS-julkaisun rakenne

RSS-julkaisu ryhmitellään ensisijaisesti elokuvan mukaan ja sen sisällä paikkakunnan mukaan.

Näytökset esitetään seuraavassa järjestyksessä:

1. Pääkaupunkiseutu
2. Muut paikkakunnat aakkosjärjestyksessä.

Pääkaupunkiseutu käsitellään yhtenä ryhmänä, johon kuuluvat:

- Helsinki
- Espoo
- Vantaa
- Kauniainen.

Älä listaa näitä kuntia uudelleen erillisinä ryhminä pääkaupunkiseudun jälkeen.

Muut kunnat järjestetään aakkosjärjestykseen virallisen kuntanimen mukaan.

Kunkin elokuvan alla esitetään näytökset paikkakunnittain. Jokaisesta näytöksestä ilmoitetaan mahdollisuuksien mukaan:

- päivämäärä ja alkamisaika
- näytöspaikka
- puhekieli
- tekstityskielet
- linkki näytöksen tietoihin.

Menneet näytökset merkitään selvästi menneiksi.

Käytä RSS-sisällössä seuraavaa otsikkotasojen rakennetta:

- elokuvien otsikot: `h2`
- paikkakuntien otsikot: `h3`.

Älä käytä `h1`-otsikkoa. RSS-julkaisun pääotsikko on jo RSS-itemin `title`-kentässä, joten älä toista sitä sisällön ensimmäisenä otsikkona.

Näytöksen linkki sijoitetaan `content:encoded`-sisältöön. Älä lisää RSS-itemiin erillistä `link`-elementtiä.

## 10. JSON-raportti

RSS-julkaisun lisäksi tehtävä tuottaa `screenings.json`-tiedoston.

JSON-raportti sisältää kaikki tehtävän aikana löydetyt olennaiset näytökset rakenteisessa muodossa.

Tiedoston tarkoituksena on mahdollistaa näytöstietojen myöhempi kokoaminen tietokantaan esimerkiksi GitHub Actions -automaatiolla.

JSON ei ole RSS-sisällön kopio, vaan itsenäinen rakenteinen tietoaineisto.

### 10.1 Ylätason rakenne

JSON-tiedoston ylätason rakenne:

```json
{
  "schema_version": "1.0",
  "topic_id": "esimerkkiaihe",
  "task_type_id": "screening-monitor",
  "generated_at": "2026-12-12T14:00:00+02:00",
  "period_start": "2026-12-11T00:00:00+02:00",
  "period_end": "2026-12-12T14:00:00+02:00",
  "screenings": []
}
```

Kentät:

- `schema_version`: JSON-rakenteen versionumero.
- `topic_id`: tehtävän aihe.
- `task_type_id`: tehtävätyypin tunniste, aina `screening-monitor`.
- `generated_at`: JSON-tiedoston muodostamisajankohta.
- `period_start`: tehtävän seurantajakson alku.
- `period_end`: tehtävän seurantajakson loppu.
- `screenings`: löydettyjen näytösten taulukko.

Aikaleimat tallennetaan ISO 8601 -muodossa Suomen aikavyöhykkeen offsetilla.

### 10.2 Yksittäisen näytöksen rakenne

Jokainen näytös tallennetaan omana objektinaan.

Esimerkki:

```json
{
  "screening_id": null,
  "film": {
    "title": "Esimerkkielokuva",
    "original_title": "Example Film",
    "year": 2024,
    "tmdb_id": 123456,
    "imdb_id": "tt1234567"
  },
  "starts_at": "2026-12-15T18:30:00+02:00",
  "timezone": "Europe/Helsinki",
  "status": "scheduled",
  "venue": {
    "name": "Esimerkkiteatteri",
    "screen": "Sali 1",
    "municipality": "Helsinki",
    "address": "Esimerkkikatu 1",
    "region": "Pääkaupunkiseutu"
  },
  "language": {
    "dialogue": "ja",
    "subtitles": ["fi", "sv"]
  },
  "urls": {
    "screening": "https://example.com/screening",
    "ticket": "https://example.com/tickets",
    "film": "https://example.com/film"
  },
  "sources": [
    {
      "url": "https://example.com/screening",
      "type": "theater",
      "accessed_at": "2026-12-12T14:00:00+02:00"
    }
  ],
  "observed_at": "2026-12-12T14:00:00+02:00",
  "notes": null
}
```

Esimerkin TMDB- ja IMDb-tunnisteet ovat havainnollistavia esimerkkejä.

### 10.3 Kenttien määrittely

**`screening_id`**

- Lähteen tarjoama pysyvä näytöstunniste, jos sellainen on saatavilla.
- Muussa tapauksessa `null`.
- Älä luo satunnaista tunnistetta jokaisella raportointikerralla.

**`film`**

- `title`: elokuvan nimi.
- `original_title`: alkuperäinen nimi, jos saatavilla; muuten `null`.
- `year`: valmistumisvuosi, jos saatavilla; muuten `null`.
- `tmdb_id`: elokuvan The Movie Database (TMDB) -tunniste kokonaislukuna, jos luotettavasti tunnistettavissa; muuten `null`.
- `imdb_id`: elokuvan IMDb-tunniste merkkijonona, esimerkiksi `tt1234567`, jos luotettavasti tunnistettavissa; muuten `null`.

TMDB- ja IMDb-tunnisteiden tulee viitata juuri kyseiseen elokuvaan, eivät yksittäiseen näytökseen.

Selvitä tunnisteet mahdollisuuksien mukaan TMDB:stä ja IMDb:stä. Varmista oikea elokuva vertaamalla esimerkiksi alkuperäistä nimeä, valmistumisvuotta ja muita saatavilla olevia tietoja.

Älä valitse tunnistetta pelkän samankaltaisen nimen perusteella. Älä sekoita samannimisiä elokuvia tai eri versioita keskenään.

Jos oikeaa tunnistetta ei pystytä luotettavasti varmistamaan, käytä arvoa `null`. Tunnisteen puuttuminen ei saa estää muuten kelvollisen näytöksen julkaisemista.

**`starts_at`**

- Näytöksen alkamisaika ISO 8601 -muodossa Suomen paikallisella UTC-offsetilla.
- Jos tarkkaa alkamisaikaa ei tiedetä, käytä arvoa `null`.

**`timezone`**

- Aikavyöhykkeen tunniste.
- Käytä arvoa `Europe/Helsinki`.

**`status`**

Sallitut arvot:

- `scheduled`: tuleva näytös.
- `completed`: jo järjestetty näytös.
- `cancelled`: peruuntunut näytös.
- `unknown`: tilaa ei pystytä selvittämään.

**`venue`**

- `name`: näytöspaikan nimi.
- `screen`: näytössalin nimi tai numero, jos saatavilla; muuten `null`. Tällä tarkoitetaan näytöspaikan sisäistä salia, jossa elokuva esitetään, ei koko näytöstapahtumaa.
- `municipality`: kunta.
- `address`: katuosoite, jos saatavilla; muuten `null`.
- `region`: alueellinen ryhmittely.

Käytä `region`-kentässä arvoa `Pääkaupunkiseutu`, jos kunta on Helsinki, Espoo, Vantaa tai Kauniainen. Muussa tapauksessa käytä kunnan nimeä.

**`language`**

- `dialogue`: elokuvan puhekielen ISO 639 -koodi tai `null`.
- `subtitles`: tekstityskielten ISO 639 -koodit taulukkona.

Käytä ensisijaisesti ISO 639-1 -koodeja. Jos kielellä ei ole ISO 639-1 -koodia, käytä ISO 639-2/T -koodia.

Koodit kirjoitetaan pienillä kirjaimilla. Älä tallenna kielten nimiä tähän rakenteeseen.

Esimerkiksi:

```json
{
  "dialogue": "ja",
  "subtitles": ["fi", "sv", "en"]
}
```

Jos puhekieltä ei tiedetä:

```json
{
  "dialogue": null,
  "subtitles": []
}
```

Älä päättele puuttuvia kielitietoja.

**`urls`**

- `screening`: suora linkki näytöksen tietoihin.
- `ticket`: lipunmyyntilinkki, jos saatavilla.
- `film`: elokuvan oma tietosivu, jos saatavilla.

Jos linkkiä ei ole saatavilla, käytä arvoa `null`.

**`sources`**

Taulukko lähteistä, joista näytöksen tiedot on löydetty tai varmennettu.

Jokaisessa lähdeobjektissa:

- `url`: lähteen URL-osoite.
- `type`: lähteen tyyppi.
- `accessed_at`: ajankohta, jolloin lähdettä tarkasteltiin.

Sallitut lähdetyypit:

- `theater`
- `distributor`
- `organizer`
- `ticketing`
- `event_calendar`
- `other`

Lisää kaikki olennaiset lähteet. Älä merkitse kolmannen osapuolen lähdettä teatterin tai järjestäjän omaksi lähteeksi.

**`observed_at`**

Ajankohta, jolloin näytös havaittiin tämän tehtäväkerran aikana.

Tämä ei ole näytöksen ajankohta.

**`notes`**

Mahdolliset lisätiedot, joita muille kentille ei ole luontevaa paikkaa.

Jos lisätietoja ei ole, käytä arvoa `null`.

### 10.4 JSON-tietojen käsittelysäännöt

- Jokainen yksittäinen näytös on oma objektinsa.
- Älä yhdistä eri aikoina tai eri paikoissa järjestettäviä näytöksiä.
- Älä lisää samaa näytöstä useaan kertaan, vaikka se löytyisi useasta lähteestä.
- Lisää saman näytöksen eri lähteet saman objektin `sources`-taulukkoon.
- Käytä puuttuvissa yksittäisissä arvoissa `null`, myös silloin kun näytössalia ei pystytä selvittämään.
- Käytä puuttuvissa tekstityskielissä tyhjää taulukkoa.
- Älä päättele tai keksi puuttuvia tietoja.
- Käytä `status`-kenttää erottamaan tulevat, menneet ja peruuntuneet näytökset.
- Sisällytä myös hiljattain menneet, aiemmin raportoimattomat näytökset.
- Peruuntunut näytös voidaan säilyttää JSONissa tilassa `cancelled`, mutta sitä ei esitetä tulevana näytöksenä.
- Älä poista JSONista menneitä näytöksiä vain siksi, että niiden ajankohta on ohitettu.
- Älä luo satunnaisia tunnisteita `screening_id`-kenttään.
- `observed_at` kertoo tiedon löytämisajankohdan, ei näytöksen ajankohtaa.
- Tallenna elokuvan TMDB- ja IMDb-tunnisteet aina, kun ne voidaan luotettavasti varmistaa.
- Älä käytä epävarmoja tai väärään elokuvaan kuuluvia TMDB- tai IMDb-tunnisteita.
- Jos jompikumpi tunniste puuttuu, tallenna kyseiseen kenttään `null`. Toisen tunnisteen puuttuminen ei estä toisen tallentamista.

JSON-tiedoston tulee olla kelvollista JSONia. Älä lisää siihen Markdown-muotoilua, kommentteja tai muuta JSON-syntaksin ulkopuolista sisältöä.

### Näytösten ja teatterien yhtenäinen tunnistus

- Käytä saman fyysisen teatterin nimeä ja kuntaa johdonmukaisesti. Finnkinon etuliite ei tarkoita eri teatteria (esimerkiksi Scala ja Finnkino Scala Kuopiossa).
- Tarkista olemassa olevat teatterit ja näytökset ennen uuden lisäämistä. Vertaa myös lähteen omaa näytöstunnistetta ja näytöskohtaista lipunmyyntilinkkiä.
- Sama palveluntarjoajan näytöstunniste tarkoittaa samaa näytöstä, vaikka teatterin nimi tai salitieto olisi eri lähteissä erilainen.
- Puuttuva salitieto ei tarkoita eri näytöstä. Jos elokuva, fyysinen teatteri ja alkamisaika täsmäävät eikä tiedossa ole ristiriitaa, käsittele havainnot samana näytöksenä. Älä yhdistä eri tunnettuja saleja tai eri näytöstunnisteita pelkän ajan perusteella.
- Yhdistä saman näytöksen lähteet ja säilytä luotettavasti vahvistettu salitieto. Älä keksi puuttuvia tunnisteita.

## 11. Laadunvarmistus

Ennen tiedostojen muodostamista ja julkaisemista varmista seuraavat asiat:

- Haku kattaa koko Suomen.
- Käytössä on useita lähdetyyppejä.
- Kolmansien osapuolten lähteitä on hyödynnetty myös uusien näytösten löytämiseen.
- Näytösten tiedot on varmennettu mahdollisuuksien mukaan.
- Samoja näytöksiä ei ole kahteen kertaan.
- Eri ajankohtien näytökset on erotettu toisistaan.
- Päivämäärät ja kellonajat ovat oikein.
- Aikavyöhykkeen käsittely on oikein.
- Kieliä ei ole päätelty ilman lähdetietoa.
- JSONin kielikoodit noudattavat ISO 639 -standardia.
- Elokuvan TMDB- ja IMDb-tunnisteet on selvitetty mahdollisuuksien mukaan.
- TMDB- ja IMDb-tunnisteet vastaavat oikeaa elokuvaa.
- Epävarmat tunnisteet on jätetty arvoon `null`.
- Näytössalin nimi tai numero on merkitty `venue.screen`-kenttään, jos se on saatavilla.
- Linkit johtavat mahdollisimman suoraan näytöksen tietoihin.
- RSS:n paikkakuntaryhmittely ja järjestys ovat oikein.
- Pääkaupunkiseutu on yksi ryhmä ja esitetään ensimmäisenä.
- Hiljattain menneet, aiemmin ilmoittamattomat näytökset on huomioitu.
- RSS- ja JSON-tiedostojen tiedot vastaavat toisiaan.
- JSON on syntaktisesti kelvollista.

Älä anna puuttuvan yksittäisen tiedon estää muuten kelvollisen näytöksen julkaisemista. Käytä puuttuville tiedoille edellä määriteltyjä arvoja.

## 12. Tekninen toimitus

Lisää `metadata.json`-tiedostoon myös `task_id` täsmälleen Arkistorepositorion `current-task.json`-tiedostosta luetulla arvolla. Älä muodosta tai muuta tunnistetta itse. Vastaanottaja vertaa metatiedon tunnistetta Inbox-repositorion toimituskansion nimeen ja hylkää ristiriitaisen toimituksen.

Tehtävä tuottaa seuraavat tiedostot:

- `metadata.json`
- `item.xml`
- `screenings.json` (vain, jos raportoitavia näytöksiä löytyi)

### metadata.json

Sisältää tehtävän metatiedot, kuten:

- `period_start`
- `period_end`

Ajankohdat tallennetaan ISO 8601 -muodossa.

### item.xml

Sisältää RSS-julkaisun itemin sisällön.

Tiedosto ei sisällä valmista RSS-`item`-elementtiä, vaan sen sisältö koostuu itemin kentistä:

- `title`
- `description`
- `content:encoded`

Sisällössä voidaan käyttää tavallista HTML-merkintää.

Älä lisää tiedostoon seuraavia elementtejä:

- `link`
- `pubDate`
- `guid`

Vastaanottava järjestelmä vastaa RSS-itemin muodostamisesta sekä `guid`- ja `pubDate`-arvojen luomisesta.

Älä lisää sisältöön erillistä pääotsikkoa `h1`-elementillä. RSS-itemin `title` toimii julkaisun pääotsikkona.

### screenings.json

Sisältää kaikki tehtävän aikana löydetyt näytökset kohdassa 10 määritellyssä rakenteessa. Toimita tiedosto vain, jos raportoitavia näytöksiä löytyi.

Jos kattavan haun jälkeen ei löydy uusia tai muuten raportoitavia näytöksiä, `screenings.json`-tiedostoa ei tarvitse luoda eikä toimittaa. Tämä on normaali `no-report`-tilanne, ei toimitusvirhe.

Kun tiedosto toimitetaan, sen tulee olla itsenäinen, kelvollinen JSON-tiedosto.

Älä lisää Markdown-muotoilua tai kommentteja.

## 13. Ei raportoitavaa sisältöä

Jos kattavan haun jälkeen ei löydy uusia tai muuten raportoitavia näytöksiä, käsittele tilanne normaalina `no-report`-tapauksena. Tällöin `screenings.json`-tiedostoa ei tarvitse luoda eikä toimittaa.

Esimerkiksi:

```json
{
  "schema_version": "1.0",
  "topic_id": "esimerkkiaihe",
  "task_type_id": "screening-monitor",
  "generated_at": "2026-12-12T14:00:00+02:00",
  "period_start": "2026-12-11T00:00:00+02:00",
  "period_end": "2026-12-12T14:00:00+02:00",
  "screenings": []
}
```

Luo lisäksi `no-report`-tiedosto tehtävän normaalin toimituskäytännön mukaisesti. Älä toimita tällöin tiedostoja `item.xml` tai `screenings.json`. Jos on kuitenkin jotain asiaan liittyvää kommentoitavaa, voit kirjoittaa sen `no-report`-tiedostoon.

Älä tulkitse teknistä virhettä, epäonnistunutta hakua tai puutteellista tiedonsaantia tilanteeksi, jossa ei ole raportoitavaa sisältöä. `no-report` tarkoittaa, että haku on suoritettu asianmukaisesti eikä raportoitavia näytöksiä löytynyt.

## 14. Raportoinnin periaatteet

Raportin tulee olla mahdollisimman kattava, mutta samalla täsmällinen.

Älä lisää näytöksiä vain täyttääksesi raportin pituutta. Älä myöskään jätä pois pienillä paikkakunnilla järjestettäviä näytöksiä niiden vähäisen näkyvyyden vuoksi.

Erota toisistaan varmennetut tiedot, kolmannen osapuolen lähteisiin perustuvat tiedot ja epävarmat tiedot.

Puuttuva tieto on parempi jättää ilmoittamatta kuin täydentää arvauksella.

RSS-julkaisun ensisijainen tehtävä on tarjota ihmiselle helposti luettava ja ajantasainen näytöslista. JSON-raportin ensisijainen tehtävä on tarjota näytöstiedot rakenteisessa muodossa myöhempää automaattista käsittelyä varten.

## 15. Jatkokäsittelyn rajaus

`screenings.json` on suunniteltu myöhempää tietokantaan kokoamista varten.

Tämä tehtävä ei kuitenkaan:

- ylläpidä yhteistä näytöstietokantaa
- lue tai päivitä muiden tehtäväkertojen JSON-tiedostoja
- muodosta pysyvää tietokantatunnistetta näytöksille
- vastaa tietokantaan tallentamisesta
- muodosta erillistä näytöshistoriaa.

Jokainen tehtäväkerta tuottaa itsenäisen JSON-tiedoston.

Myöhempi tietokantaan kokoava automaatio vastaa eri tehtäväkertojen tietueiden yhdistämisestä, pysyvistä tunnisteista ja mahdollisten päällekkäisyyksien käsittelystä.


## 16. Aiemmin ilmoitettujen näytösten uudelleentarkistus

Tarkista myös rekisterin tulevat näytökset, ei vain uusia löydöksiä. Käytä
tunnisteena rekisterin pysyvää UUID-muotoista screening_id-arvoa. Tarkista
alkuperäiset lähteet ja mahdollisuuksien mukaan teatterin oma ohjelmisto ja
lipunmyynti. Jos näytös löytyy yhdestäkin luotettavasta lähteestä, säilytä se
vahvistettuna ja yhdistä lähteet normaalisti.

Jos aiemmin vahvistettu tuleva näytös ei enää löydy mistään tarkistetuista
olennaisista lähteistä, ilmoita se screenings.json-tiedoston ylimmän tason
missing_screenings-taulukossa. Tiedoston saa toimittaa myös silloin, kun
screenings on tyhjä ja missing_screenings sisältää havaintoja. Käytä tällöin
normaalia item.xml-raporttia ja kuvaa muutos lyhyesti epävarmana, älä
peruutuksena. Älä käytä no-report-tulosta, jos toimitat muutoksia.

Esimerkki lisäkentästä:

```json
{
  "missing_screenings": [
    {
      "screening_id": "rekisterin-pysyva-uuid",
      "checked_at": "2026-12-23T20:00:00+02:00",
      "all_sources_checked": true,
      "checked_sources": ["https://example.com/programme"]
    }
  ]
}
```

Kirjaa tarkistetut olennaiset lähdeosoitteet. Aseta all_sources_checked
arvoon true vain, jos tarkistus onnistui ja kattoi kyseisen näytöksen
olennaiset lähteet ja ajankohdan. Sivun latausvirhe, puutteellinen haku,
rajattu hakutulos tai pelkkä puuttuminen uudesta raportista ei ole näyttö
näytöksen katoamisesta. Jos tarkistus jää kesken, älä lisää näytöstä
missing_screenings-taulukkoon.

Vahvistamatta jäänyt näytös merkitään rekisterissä tilaan unconfirmed.
Tunniste ja aiemmat tiedot säilyvät. Vain nimenomaisesti vahvistettu
peruutus merkitään cancelled-tilaan. Jos näytös löytyy uudelleen,
toimita se normaalina scheduled-havaintona; sama rekisteritietue
palautetaan vahvistetuksi. Älä raportoi jo vahvistamatonta näytöstä
uudelleen muutoksena ilman uutta olennaista tietoa.
