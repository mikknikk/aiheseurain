# Uutisraportoinnin tehtävätyyppi

Tehtävätyyppi määrittelee yleisen uutisraportoinnin käsittelyn. Se ei määritä seurattavaa aihetta, alueellista rajausta, hakusanoja, raportointiväliä eikä julkaisukanavaa; ne kuuluvat aihekohtaiseen määritykseen.

## Ohjeet

Lue mahdolliset vanhat julkaisut repositoriosta `mikknikk/aiheseurain-publications` tiedostosta `/feeds/{topic_id}/news-report.xml`, jotta et toista samaa asiaa uudestaan, ellei siihen ole tullut oleellista muutosta tai päivitystä.
Hae tehtävässä määritellystä alkupäivästä alkaen uutisia tehtävän määrittelyssä annetusta aiheesta ja koosta niistä raportti.
Voit sisällyttää myös ennen alkupäivää tapahtuneita merkittäviä uutisia (mutta ei kuitenkaan vanhempia kuin Aiheseuraimen ensimmäisen raportointijakson alkupäivä 1.12.2026), jos ne ovat jääneet edellisillä raportointijaksoilla raportoimatta.
Hakusanoina ja lähteinä voit käyttää tilanteeseen sopivasti eri kieliä, mutta valmis raportti täytyy koostaa suomeksi.
Raportin ei tarvitse olla lyhyt, mutta älä tee siitä väkisin pitkää, jos raportoitavaa asiaa löytyy vähän.
Painota luotettavia lähteitä, mutta jos niitä ei löydy, voit käyttää myös vähemmän luotettavia, kunhan varoitat asiasta ja merkitset lähteet.
Voit sisällyttää raporttiin myös vahvistamattomia huhuja ja juoruja, kunhan mainitset raportissa tiedon epävarmuudesta.
Jokainen raporttiin tuleva tieto täytyy lähteistää linkillä alkuperäiseen artikkeliin.
Lähdelinkit voidaan laittaa raportoitavan asian yhteyteen tai koostaa raportin loppuun lähdeluetteloksi.

## Tekninen toteutus

- Tee tiedosto `metadata.json`, johon täytät tiedot `period_start` ja `period_end` formaatissa ISO 8601.
- Suorita aihekohtaiset uutishaut ja koosta tulokset saavutettavaksi raportiksi tiedostoon `item.xml`.
  - Aiheseurain tulee sijoittamaan tiedoston sisällön RSS-syötteen `item`-elementtiin. Älä siis ympäröi sisältöä `item`-tageilla, vaan kirjoita ainoastaan sisältö. Käytä seuraavia elementtejä:
    - `title`
    - `description`: Lyhyt tiivistelmä raportista.
    - `content:encoded`: Raportin sisältö tähän.
    - Lisäksi raportin sisällössä saat käyttää tavallisimpia html-elementtejä. Pääotsikon otsikkotaso on `h2`.
  - Älä käytä `link`-elementtejä.
  - Aiheseurain lisää myöhemmin kentät `pubDate` ja `guid`, joten niitäkään ei tarvitse käyttää tässä vaiheessa.
- Jos raportoitavaa sisältöä ei löydy, tee tyhjä tiedosto nimeltä `no-report`.
