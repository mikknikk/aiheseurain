# V2 ainoaksi toimintamalliksi

**Päiväys:** 4.12.2026  
**Tila:** hyväksytty tavoitetila; migraatio ja V1:n poistaminen toteutetaan tämän dokumentin mukaisissa tiketeissä  
**Soveltamisala:** ohjelmistorepositorio ja kaikki Aiheseurain-instanssit

## Tavoite

Aiheseurain käyttää jatkossa vain V2-toimintamallia. V1:n rinnakkaista tehtäväjonoa, tehtäväpyyntöä, ajotietuetta, toimitussopimusta, validointipolkua tai automaatiota ei ylläpidetä. Kaikki tehtäväluokat — `tracking`, `production` ja `maintenance` — kulkevat saman V2-tehtäväelinkaaren kautta.

Tehtäväpyyntö- ja run-sopimus ovat 2.0.0, tapahtumasopimus 2.0.0 ja aktiivinen toimitussopimus 2.3.0. Ne ovat aktiivisen järjestelmän ainoat runtime-sopimukset. V2:n nimiä käytetään vain teknisissä versio- ja polkutunnisteissa; käyttäjälle järjestelmä on Aiheseurain, ei rinnakkaisten versioiden valitsin.

## Kanoninen toimintamalli

- Aihe- ja tehtävätyyppimääritykset validoidaan V2-skeemoilla. Profiilien, ylläpitotehtävien ja tuotantotehtävien omat määritysskeemat säilyvät itsenäisinä sopimuksina; niiden 1.0.0-skeemaversio ei tarkoita V1-runtimea.
- Kaikki tehtäväluokat muodostavat V2-tehtäväpyynnön ja V2-run-tietueen. Tehtäväluokka vaikuttaa luokkakohtaiseen sisältöön, ei tehtävän elinkaaren tai tallennuksen versioon.
- Jonossa on enintään yksi aktiivinen tehtävä. Aktiivinen tehtävä on `data/producer/tehtava.json`; ehdokkaat ovat `data/producer/tehtavajono/`-hakemistossa; keskeneräisten ajojen run- ja tapahtumatiedot ovat `data/producer/runs/{run_id}/`-hakemistossa.
- Tuottaja lukee tehtävän, toimittaa muuttumattoman toimituspaketin `inbox`-haaraan, vastaanotto validoi ja arkistoi sen, julkaisukerros julkaisee hyväksytyt artefaktit ja terminaaliarkistointi vapauttaa tehtävän.
- Kaikki tehtäväluokat käyttävät samaa tuottajan käynnistintä ja samaa yleistä tuottajapromptia. Tehtäväkohtaiset erot tulevat tehtäväpyynnöstä ja sen revisiosidotuista ohjeista.
- Ulkoinen cron käynnistää yhden instanssikohtaisen orkestroinnin. Se ei sisällä tehtäväluokkakohtaisia V1/V2-haaroja.

## V1:n poistamisen rajaus

Poistetaan aktiivisesta järjestelmästä:

- V1:n `data/tehtava.json`-tehtäväpolku ja `runs/{run_id}/`-ajotietopolku;
- V1:n tehtäväpyyntö-, toimitus-, run- ja tapahtumaskeemat sekä niiden versiohaarautuva validointi;
- V1:n topic- ja task-type-skeemat sekä niitä käyttävät esimerkit ja konfiguraatiot;
- V1:n jonotus-, tehtävänmuodostus-, vastaanotto-, raportointi- ja validointikoodit;
- V1:n GitHub Actions -työnkulut, testit ja dokumentaation ohjeet;
- V1:n promptit, käynnistysreitit ja instanssikohtaiset asetukset.

V1:n poistaminen ei tarkoita Git-historian uudelleenkirjoittamista. Aiemmat commitit säilyvät historiassa. Migraation aikana löytyvät mahdolliset vanhat ajot ja toimitukset säilytetään muuttumattomina arkistotietona, mutta niitä ei lueta aktiivisen jonon, tilan, raporttien tai käyttöliittymien lähteeksi eikä niille ylläpidetä V1-ajonaikaista yhteensopivuuskerrosta. Nykyisen instanssin 4.12.2026 nollauksen jälkeen aktiivisissa haaroissa ei ole tunnistettu V1-tehtävää tai V1-ajohistoriaa; tämä varmennetaan vielä migraation alussa.

## Migraation järjestys

1. **Dokumentaatio ja sopimukset:** tämä tavoitetila tehdään kanoniseksi; kaikki rinnakkaista V1-käyttöä kuvaavat dokumentit korjataan. Määritellään V2-sopimukset kaikille kolmelle tehtäväluokalle.
2. **Tehtävän muodostus ja jono:** siirretään tracking- ja maintenance-tehtävien muodostus kokonaan V2-tehtäväpyyntöön ja V2-run-tietueeseen. Jonon historia lukee vain V2-ajoja ja V2-arkistoa. Aktiivisen tehtävän tarkistus ja vapautus käyttävät yhtä polkua.
3. **Määritykset ja validointi:** kaikki aktiiviset aiheet ja tehtävätyypit käyttävät V2-skeemoja. Profiilien, ylläpitotehtävien ja tuotantotehtävien omat määritysskeemat säilyvät erillisinä. Poistetaan vanhat topic- ja task-type-skeemat, runtime-sopimusversiohaarat ja käyttämättömät esimerkkimääritykset.
4. **Tuottaja, vastaanotto ja julkaisu:** varmistetaan, että kaikki tehtäväluokat tuottavat saman V2-toimituskuoren ja käyttävät samaa vastaanotto-, arkistointi- ja julkaisuketjua. RSS säilyy julkaisumuotona, ei erillisenä V1-toimintatapana.
5. **Instanssin migraatio ja käyttöönotto:** päivitetään instanssin määritykset ja työnkulut V2-only-malliin. Nykyinen ulkoinen cron ja sen 15 minuutin tarkistusväli säilytetään; cronin aikataulua tai aikavyöhykettä ei muuteta. ChatGPT:n päivittäinen tuottajatehtävä on jo käytössä. Säilytetään sen nykyinen noin klo 18 ajastus ja kohdekeskustelu; tarkistetaan, että käynnistin ja yleinen tuottajaprompti noudattavat V2-sopimuksia, eikä luoda rinnakkaista ajastettua tehtävää.
6. **V1:n poisto:** poistetaan käyttämättömät V1-tiedostot, koodi, skeemat, testit ja dokumentaatioviittaukset. Varmistetaan, ettei aktiivisessa koodissa, työnkuluissa tai instanssimäärityksissä ole V1-polkuja.
7. **Kokonaisvarmennus:** ajetaan skeema-, yksikkö-, integraatio-, tietoturva- ja päästä päähän -testit sekä yksi rajattu todellinen V2-seurantapilotti. Pilotti käyttää olemassa olevaa Muumi-seurannan tarvetta, jos sen määritykset täyttävät V2-sopimukset.

## Käyttöönoton turvallisuusrajat

- V2:n käyttöönotto on nyt hyväksytty. Se ei kuitenkaan oikeuta muuttamaan muita kuin Aiheseuraimen V1→V2-migraatioon kuuluvia asetuksia.
- Nykyisen ulkoisen cronin väliä, palvelimen aikavyöhykettä, tunnuksia tai käynnistysskriptin asennusta ei muuteta, ellei migraatiotesti osoita siihen välttämätöntä syytä.
- ChatGPT:n tuottajatehtävän kohdekeskustelu ja päivittäinen ajastus säilytetään nykyisen hyväksytyn käyttötarkoituksen mukaisina; mitään muuta ajoitettua tehtävää ei muuteta.
- Ajoitettu tuottajatehtävä säilyy käytössä. Se toimii no-opina, jos aktiivista tehtävää ei ole. Varsinaista Muumi-pilottia ei käynnistetä ennen kuin kaikki tehtäväluokat muodostavat ja validoivat V2-tehtäväpyynnön, V2-runin ja toimituksen.
- Migraatio ei poista tai muokkaa aiemmin julkaistuja RSS-itemeitä tai julkaisuja. Uudet julkaisut jatkavat samoissa julkaisukohteissa ja muuttumattomuussääntöjen mukaisesti.

## Hyväksymiskriteerit

- Kaikki aktiiviset tehtäväluokat muodostavat vain V2-tehtäväpyyntöjä, V2-run-tietueita, V2-tapahtumia ja V2-toimituksia.
- Yksi tehtäväjono ja yksi aktiivisen tehtävän polku palvelevat tracking-, production- ja maintenance-tehtäviä.
- Instanssin kaikki aktiiviset aiheet ja tehtävätyypit validoituvat V2-skeemoilla; muut määritykset validoituvat omilla ajantasaisilla skeemoillaan.
- Tuottajan käynnistin, vastaanotto, arkistointi, RSS/HTML-julkaisu ja terminaaliarkistointi toimivat kaikille soveltuville tehtäväluokille.
- V1:n aktiivisia työnkulkuja, koodipolkuja, skeemoja tai konfiguraatioita ei ole jäljellä.
- Aiempi Git-historia ja julkaistut sisällöt säilyvät muuttumattomina.
- Ulkoisen cronin nykyinen käynnistysrytmi säilyy.
- Testit osoittavat koko ketjun toiminnan; todellinen pilotti on dokumentoitu.
