# Aiheseuraimen vaatimusmäärittely

**Päivitetty:** 6.12.2026  
**Tila:** nykyisen V2-only-toimintamallin toiminnalliset ja laadulliset vaatimukset.

## 1. Tarkoitus

Aiheseurain on henkilökohtainen, moniaiheinen tiedonkeruu- ja seurantapalvelu. Se kerää, käsittelee, tallentaa ja julkaisee tehtävän mukaisia aineistoja. Käyttö ei rajoitu uutisiin, tapahtumiin tai RSS-syötteisiin. Tuloksia voivat olla esimerkiksi raportit, tutkimukset, luettelot, vertailut, aikajanat ja rakenteiset aineistot.

Raportin tai muun tuloksen voi tuottaa ihminen, tekoäly tai ohjelmisto, kunhan toimitus täyttää yhteisen tietosopimuksen.

## 2. Suunnitteluperiaatteet

1. **Yksinkertaisuus:** ratkaise tarve mahdollisimman vähillä komponenteilla ja tietovarastoilla.
2. **Yleiskäyttöisyys:** aihe, tehtävätyyppi, suoritustapa, tulos ja julkaisumuoto ovat erillisiä käsitteitä.
3. **Määrityspohjaisuus:** aiheet, profiilit, tehtävätyypit ja lähteet määritellään instanssissa; aiheita ei kovakoodata ohjelmistoon.
4. **Yksi tehtäväelinkaari:** kaikki tehtäväluokat käyttävät samaa jonoa, tehtäväpyyntöä, run-tietuetta, tapahtumahistoriaa, vastaanottoa, arkistointia ja julkaisua.
5. **Muuttumaton historia:** toimituksia, hyväksyttyjä artefakteja, julkaisuja ja tapahtumia ei muuteta huomaamatta. Korjaus muodostaa uuden jäljitettävän tietueen.
6. **Turvallinen epäonnistuminen:** virheellinen tai epäselvä aineisto ei etene julkaisuun eikä epäonnistumista esitetä onnistumisena.
7. **Selkeä vastuunjako:** tuottajan tulos, vastaanoton validointi, arkistointi ja julkaisu ovat erillisiä vaiheita.
8. **Ohjelmiston ja instanssin erillisyys:** yhteinen ohjelmisto ei sisällä instanssikohtaisia aiheita tai käyttötietoja.

## 3. Tehtäväluokat

Aktiivisia tehtäväluokkia on kolme:

- **`tracking`:** toistuva aihekohtainen seuranta.
- **`production`:** erillinen tutkimus- tai sisällöntuotantotehtävä. Se voi olla kertaluonteinen tai määrityksen mukaisesti toistuva.
- **`maintenance`:** järjestelmän, määritysten ja lähderekisterin rajattu ylläpitotehtävä.

Tehtäväluokan valinta määrää luokkakohtaisen tulosrakenteen. Yleinen sisällöntuotanto ei ole maintenance-tehtävä eikä sille pakoteta tracking-tunnistetta tai raportointijaksoa.

## 4. Määritykset ja tehtävän muodostaminen

Instanssin määritykset erottavat aiheen, tehtävätyypin, profiilin, lähderekisterin, production-tehtävän ja maintenance-tehtävän. Niiden väliset suhteet määritellään tunnisteilla ja validoiduilla viitteillä.

Jonotus muodostaa kaikille tehtäväluokille saman tehtäväpyynnön ja run-tietueen. Kerrallaan on enintään yksi aktiivinen tehtävä. Tehtäväpyyntö sisältää ratkaistut asetukset ja muuttumattomiin instanssirevisioihin sidotut syöte- ja ohjeviitteet. Lähdehaku voi käyttää lähderekisterin ulkopuolisia lähteitä, jos tehtävän asetukset sen sallivat. Pysyvät lähderekisterimuutokset edellyttävät erillistä ihmisen hyväksyntää; tuottaja ei muuta rekisteriä automaattisesti.

Aktiivisen tehtävän muodostamisen jälkeen tehdyt muutokset nykyiseen instanssihaaraan eivät muuta jo muodostettua tehtävää. Muutokset vaikuttavat seuraaviin tehtäviin.

## 5. Ohjelmisto- ja instanssirepositorio

- Ohjelmistorepositorio `mikknikk/aiheseurain` sisältää yhteisen koodin, skeemat, testit, promptit, käyttöliittymät ja uudelleenkäytettävät työnkulut.
- Instanssirepositorio `mikknikk/aiheseuranta` sisältää kyseisen instanssin määritykset, tehtävät, toimitukset, ajohistorian ja julkaisut.
- Instanssin työnkulut käyttävät ohjelmistorepon `main)-haaraa `@main)-viittauksella. Käytetty ohjelmistorevisio kirjataan tehtävän muodostamisen yhteydessä.
- Instanssikohtaista repositorion nimeä ei tallenneta yhteisiin ohjelmistopromptteihin; tuottajan käynnistimessä käytetään yhtä `INSTANCE_REPOSITORY`-asetusta.

## 6. Tuottaja ja toimitus

ChatGPT:n ajoitettu tehtävä toimii nykyisenä raportintuottajana. Tuottaja lukee aktiivisen tehtävän, tekee tehtävän mukaisen työn ja toimittaa koko tuloksen yhtenä JSON-tiedostona instanssin `inbox`-haaraan.

Tuottajan vastuut:
- tehtävän laajuuden ja asetusten noudattaminen;
- lähteiden, havaintojen, epävarmuuksien ja kattavuusrajojen asianmukainen kuvaaminen;
- artefaktien ja toimitusmetadatan muodostaminen;
- valmiin paikallisen JSON-siirtokääreen syntaksin tarkistaminen ennen lähetystä.

Vastaanottajan vastuut:
- JSON-kääreen rakenteen ja skeeman tarkistaminen;
- base64-sisällön purkaminen sekä artefaktien tavukokojen ja SHA-256-tiivisteiden tarkistaminen;
- tehtävä-, viite-, sisältö- ja tietoturvavalidointi;
- toimituksen hyväksyminen tai hylkääminen sekä arkistointi.

Tuottaja ei lue GitHubiin lähetettyä tiedostoa takaisin, validoi sen teknistä eheyttä, kirjoita `main)- tai `arkisto)-haaraan eikä käynnistä vastaanottoa tai julkaisua.

## 7. Orkestrointi

Instanssin ulkoinen Linux-cron käynnistää orkestroinnin 15 minuutin välein lähettämällä `workflow_dispatch)-pyynnön instanssin `orchestrate-v2.yml)-työnkululle. GitHub Actionsin omaa `schedule)-ajastusta ei käytetä Aiheseuraimen käsittelykierrokseen.

Orkestrointi suorittaa tässä järjestyksessä:
1. tehtäväjonon tarkistuksen ja tarvittaessa seuraavan tehtävän muodostamisen;
2. inbox-toimitusten vastaanoton, validoinnin ja arkistoinnin;
3. hyväksyttyjen artefaktien julkaisun ja julkisen sisällön varmennuksen;
4. terminaalitilaan päätyneiden ajojen arkistoinnin ja aktiivisen tehtävän vapauttamisen.

Virhe pysäyttää myöhemmät vaiheet. Seuraava normaali cron-kerta jatkaa tallennetusta tilasta idempotenttien käsittelysääntöjen mukaisesti.

## 8. Julkaiseminen

Julkaisu on vastaanottajan toiminto. Yksi ajo voi tuottaa nolla tai useita julkaisuja eri kohteisiin. Julkaisematon artefakti voidaan silti arkistoida.

RSS on yksi julkaisumuoto:
- RSS-itemin `guid`-elementin sisältö on täsmälleen UUIDv4-julkaisun tunniste ilman etuliitettä tai muuta lisäosaa.
- RSS-item ei sisällä `link`-elementtiä; lähdelinkit sisällytetään itemin sisältöön.
- Itemin HTML-sisältö tallennetaan `content:encoded`-kenttään.
- Aiemmat itemit säilyvät muuttumattomina. Korjaus tai täydennys julkaistaan uutena iteminä.

HTML-julkaisun sisältö tarkistetaan turvallisen semanttisen rakenteen varmistamiseksi. Otsikkotasohypyt normalisoidaan julkaisussa eivätkä ne yksin estä julkaisemista.

## 9. Aika, saavutettavuus ja tietoturva

Aikaleimat ovat aikavyöhyketietoisia. Instanssin aikavyöhyke määritellään asetuksissa; oletusarvo on `Europe/Helsinki`. Aikaleimoissa säilytetään paikallinen aika ja oikea UTC-offset.

Julkaisut ja käyttöliittymät pyritään toteuttamaan mahdollisimman saavutettavasti: käytetään semanttista rakennetta, kuvaavia linkkejä, loogista otsikkohierarkiaa ja ymmärrettävää kieltä. WCAG-vaatimusten täyttymistä ei väitetä ilman asianmukaista testausta.

Julkiseen instanssirepositorioon tai julkaistavaan aineistoon ei tallenneta salaisuuksia, tunnuksia tai tarpeettomia henkilötietoja. A16-tietoturvaportti tarkistaa julkisen Git-historian, määritykset, riippuvuudet ja julkaisuartefaktit.

## 10. Kehitysvaiheen rajat ja testaus

Aiheseuraimen ensimmäinen kehitysversio pysyy kehitysvaiheessa koko elinkaarensa ajan, eikä sitä ole tarkoitettu vakavaan tuotantokäyttöön. Haarasuojausta tai erillistä PR-prosessia ei edellytetä nykyisessä kehitysvaiheessa.

Jokaisen toteutusmuutoksen yhteydessä tehdään ja dokumentoidaan muutoksen kannalta olennaiset testit. Laajat järjestelmätason testikokonaisuudet ja ympäristöriippuvaiset näppäimistö- tai ruudunlukijatestit eivät ole yksittäisten toteutustikettien automaattisia hyväksymisesteitä.

## 11. Jatkokehitys

Ensimmäisen kehitysversion ulkopuolelle rajatut ominaisuudet kootaan [jatkokehitysrekisteriin](jatkokehitysrekisteri.md). Rekisterimerkintä ei itsessään anna toteutuslupaa.

## Tarkemmat sopimukset

- [Yleiskäyttöinen tiedonkeruu ja julkaiseminen](yleiskayttoinen-tiedonkeruu-ja-julkaiseminen.md)
- [Instanssin määritykset](instance-config.md)
- [Tehtäväpyyntö](task-request.md)
- [Tehtäväjono](task-queue.md)
- [V2-toimitus- ja ajotietosopimukset](v2-toimitus-ja-ajotietosopimukset.md)
- [V2-only-migraatio](v2-only-migraatio.md)
- [Ulkoinen cron](external-cron-trigger.md)
- [Tuottajan käynnistys ja elinkaari](v2-tuottajan-kaynnistys-ja-elinkaari.md)
- [Testausohje](testaus.md)
- [Saavutettavuus](saavutettavuus.md)
