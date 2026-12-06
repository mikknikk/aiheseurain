# V2 ainoaksi toimintamalliksi

**Päiväys:** 6.12.2026  
**Tila:** V2-only-migraatio valmis; Muumi- ja Wakaliwood-julkaisuketju sekä JSON-kääreen inbox-siivous varmennettu cron-ajossa #322; seuraava Wakaliwood-tehtävä muodostettu ja aktiivinen cron-ajossa #323  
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

V1:n poistaminen ei tarkoittanut Git-historian uudelleenkirjoittamista. Aiemmat commitit säilyvät, mutta vanhat RSS-syötteet, arkistoidut ajot, toimitustiedot ja jonotarkistushistoria voidaan poistaa ennen käyttöönottoa. Käyttäjän luvalla käyttöönottoa edeltäneet run-/delivery-tiedot, arkistokuitti ja jonotarkistushistoria tyhjennettiin 4.12.2026. Aktiivisista ohjelmisto- ja instanssipoluista on poistettu V1-skeemat ja runtime-polut.

## Migraation järjestys

1. **Dokumentaatio ja sopimukset:** valmis. Kanoniset V2-only-ohjeet ja tehtäväkartta on päivitetty.
2. **Tehtävän muodostus ja jono:** valmis. Tracking-, production- ja maintenance-tehtävät käyttävät yhteistä V2-tehtäväpyyntöä, run-tietuetta, tapahtumahistoriaa ja jonon elinkaarta.
3. **Määritykset ja validointi:** valmis. Aktiiviset aiheet ja tehtävätyypit käyttävät V2-skeemoja; muut määritykset käyttävät omia ajantasaisia skeemojaan.
4. **Tuottaja, vastaanotto ja julkaisu:** valmis. Kaikki tehtäväluokat käyttävät samaa V2-toimitus-, vastaanotto-, arkistointi- ja julkaisuketjua.
5. **Instanssin migraatio ja käyttöönotto:** valmis. Instanssin määritykset ovat V2-only-mallissa. Ulkoisen cronin 15 minuutin rytmi ja ChatGPT-tuottajan nykyinen noin klo 18 ajastus sekä kohdekeskustelu säilytettiin.
6. **V1:n poisto:** valmis. V1:n runtime-skeemat, esimerkit ja aktiiviset toteutuspolut on poistettu. Testit varmistavat, ettei V1-runtime-skeemoja ole.
7. **Kokonaisvarmennus ja pilotti:** automaattiset skeema-, yksikkö-, sopimus-, päästä päähän -testit sekä nykyisen instanssin määritysten ja V2-viittausten validointi läpäisivät käyttöönoton CI-ajon [47383941279](https://github.com/mikknikk/aiheseurain/actions/runs/47383941279). Cron-ajo #322 [onnistui kokonaan](https://github.com/mikknikk/aiheseuranta/actions/runs/47620638367): se vastaanotti ja arkistoi toimitukset, julkaisi hyväksytyt aineistot, varmisti Pages-sisällön, poisti inboxista täsmälleen varmennetun JSON-kääreen ja sen artefaktipolut sekä arkistoi terminaalitilaan päätyneen Wakaliwood-ajon. Siivouslokissa poistetut polut olivat `deliveries/8d4a0a13-3b4e-4c8f-9a2d-6e7f1b3c5d90/delivery.json` ja sen `artifacts/item.xml`. Seuraava cron-ajo #323 [onnistui](https://github.com/mikknikk/aiheseuranta/actions/runs/47621912802) ja muodosti uuden Wakaliwood-seurantatehtävän, jonka aktiivinen run on `20261206-091546-p0200-wakaliwood-news-report`. Nykyinen tehtävä odottaa raportintuottajaa. Muumi-syötteen kanoninen osoite on `https://mikknikk.github.io/aiheseuranta/feeds/muumit/news-report.xml`.

## Käyttöönoton turvallisuusrajat

- V2:n käyttöönotto on nyt hyväksytty. Se ei kuitenkaan oikeuta muuttamaan muita kuin Aiheseuraimen V1→V2-migraatioon kuuluvia asetuksia.
- Nykyisen ulkoisen cronin väliä, palvelimen aikavyöhykettä, tunnuksia tai käynnistysskriptin asennusta ei muuteta, ellei migraatiotesti osoita siihen välttämätöntä syytä.
- ChatGPT:n tuottajatehtävän kohdekeskustelu ja päivittäinen ajastus säilytetään nykyisen hyväksytyn käyttötarkoituksen mukaisina; mitään muuta ajoitettua tehtävää ei muuteta.
- Ajoitettu tuottajatehtävä säilyy käytössä. Se toimii no-opina, jos aktiivista tehtävää ei ole. Muumi-aihe on aktivoitu vasta vanhan RSS- ja ajohistorian tyhjentämisen jälkeen; kaikki tehtäväluokat muodostavat ja validoivat V2-tehtäväpyynnön, V2-runin ja toimituksen.
- Vanhat RSS-syötteet ja ajo-/arkistotiedot voidaan poistaa ennen käyttöönottoa; V2:n ensimmäinen raportti luo uuden syötteen puhtaasti. Git-historia säilyy muuttumattomana.

## Hyväksymiskriteerit

- Kaikki aktiiviset tehtäväluokat muodostavat vain V2-tehtäväpyyntöjä, V2-run-tietueita, V2-tapahtumia ja V2-toimituksia.
- Yksi tehtäväjono ja yksi aktiivisen tehtävän polku palvelevat tracking-, production- ja maintenance-tehtäviä.
- Instanssin kaikki aktiiviset aiheet ja tehtävätyypit validoituvat V2-skeemoilla; muut määritykset validoituvat omilla ajantasaisilla skeemoillaan.
- Tuottajan käynnistin, vastaanotto, arkistointi, RSS/HTML-julkaisu ja terminaaliarkistointi toimivat kaikille soveltuville tehtäväluokille.
- V1:n aktiivisia työnkulkuja, koodipolkuja, skeemoja tai konfiguraatioita ei ole jäljellä.
- Aiempi Git-historia ja julkaistut sisällöt säilyvät muuttumattomina.
- Ulkoisen cronin nykyinen käynnistysrytmi säilyy.
- Cron-ajo #322 varmisti Muumi-pilotin toimituksen vastaanoton, julkaisun, Pages-sisällön varmennuksen ja terminaaliarkistoinnin. Issue #342 on tämän näytön perusteella valmis suljettavaksi.
