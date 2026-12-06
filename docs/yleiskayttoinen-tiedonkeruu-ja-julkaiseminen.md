# Yleiskäyttöinen tiedonkeruu ja julkaiseminen

**Versio:** 1.0.8  
**Päiväys:** 6.12.2026  
**Tila:** hyväksytty arkkitehtuuriperiaate; V2 on ainoa aktiivinen toimintamalli ja V1:n aktiivinen toteutus on poistettu dokumentin [V2-only-migraatio](v2-only-migraatio.md) mukaisesti  
**Soveltamisala:** ohjelmistorepositorio ja kaikki Aiheseurain-instanssit

## 1. Tarkoitus

Aiheseurain on yleiskäyttöinen, moniaiheinen tiedonkeruu-, käsittely- ja julkaisualusta. Se ei rajoitu uutistiivistelmiin, tapahtumaseurantaan tai RSS-julkaisuihin. Uutiset ja tapahtumat ovat käyttötapauksia muiden joukossa.

Alustalla voidaan kerätä, käsitellä, yhdistää, vertailla ja julkaista esimerkiksi havaintoja, dokumentteja, tutkimustietoa, numeerisia mittauksia, hintoja, ennusteita, historiallisia tietoja, luetteloita ja muita rakenteisia tai toimituksellisia aineistoja. Käyttötapaus voi tuottaa uutiskoosteen lisäksi esimerkiksi tietokannan, hakemiston, aikajanan, vertailun, analyysin, tutkimusmuistion tai teemanumeron.

Yleiskäyttöisyys on arkkitehtuuriperiaate. Se ei tarkoita, että ensimmäisessä versiossa toteutetaan kaikki tietolähteet, tietotyypit tai julkaisumuodot.

## 2. Riippumattomat käsitteet

Aiheseuraimen määrityksissä erotetaan toisistaan neljä käsitettä:

1. **Aihe (topic):** mistä kokonaisuudesta ollaan kiinnostuneita. Aihe voi olla henkilö, ilmiö, tieteenala, tuotejoukko, paikka, kulttuurinen kokonaisuus tai muu rajattu kohde.
2. **Tehtävätyyppi (task type):** mitä tiedolle tehdään. Esimerkkejä ovat uutisten kerääminen, tapahtumien tunnistaminen, hintojen mittaaminen, tietokannan kokoaminen, historiallinen tutkimus, vertailu ja analyysi.
3. **Suoritustapa (execution):** milloin ja millä ehdolla tehtävä suoritetaan. Vähimmäistarpeet ovat kertaluonteinen manuaalinen käynnistys, ajastettu toistuva suoritus ja tapahtumaperusteinen käynnistys. Suoritustapa ei määrää tehtävän sisältöä tai julkaisumuotoa. `production`-tehtävän suoritustapa voi olla manuaalinen kertakäynnistys, ajastettu suoritus tai tapahtumaperusteinen käynnistys.
4. **Julkaisu (publication):** mikä hyväksytystä tuloksesta julkaistaan ja missä muodossa. Yksi suoritus voi tuottaa nolla, yhden tai useita julkaisuja, ja julkaisut voivat käyttää eri muotoja.

Näitä käsitteitä ei sidota toisiinsa tarpeettomasti. Aihetta ei kovakoodata ohjelmistoon. Tehtävätyyppi määrittelee käsittelyn ja sen tarvitsemat asetukset, ei pakota tiettyä julkaisukanavaa. Suoritustapa ei edellytä raportointijaksoa silloin, kun tehtävä ei käsittele aikaväliä. Julkaisumuoto ei määrää kerätyn aineiston tietomallia.

Profiilit säilyvät tehtävätyyppiin sidottuina uudelleenkäytettävinä asetuskokonaisuuksina. Lähderekisteri säilyy erillisenä yhteisenä aineistona. Yleiskäyttöisyys ei edellytä uutta ohjelmistokomponenttia eikä aihekohtaisten repositorioiden perustamista.

## 3. Tehtävien luonne ja suoritus

Tehtäväluokat ovat `tracking`, `production` ja `maintenance`. Niillä on erilliset vastuut:

- `tracking` kuvaa nykyistä aihe–profiili–tehtävätyyppi-yhdistelmään perustuvaa toistuvaa seurantaa.
- `production` kuvaa sisältöä ja aineistoja tuottavia tehtäviä, myös kertaluonteista tutkimusta.
- `maintenance` kuvaa järjestelmän, määritysten ja lähderekisterin ylläpitotehtäviä. Sitä ei käytetä yleisen sisällöntuotannon kiertotienä.

Esimerkkejä `production`-tehtävistä ovat kertaluonteinen tutkimus, hakemiston kokoaminen, historiikin laatiminen ja tiettyyn kysymykseen vastaava vertailu. Tehtävän varsinainen käsittely määritellään erillisellä `task_type`-tunnisteella. `production`-tehtävää ei naamioida tracking- tai maintenance-tehtäväksi.

Kertaluonteinen tehtävä voi sisältää aiheen, tehtävätyypin, profiileja ja aineistoviittauksia, mutta sen ei tarvitse sisältää `tracking_id`-tunnistetta, toistuvaa suoritusväliä, raportointijaksoa tai aiempaa RSS-historiaa. Jos tehtävä käsittelee rajattua ajanjaksoa, ajanjakso määritellään tehtävän syötteenä; sitä ei päätellä suorituksen ajankohdasta. Toistuva tehtävä voi puolestaan käyttää samaa käsittely- ja tulosmallia, mutta sen käynnistys- ja erääntymissäännöt määritellään erikseen.

Yhden käynnistyksen enintään yhden aktiivisen tehtävän ja sarjallisen käsittelyn periaate toteutetaan V2:n yhteisellä tehtäväjonolla kaikille tehtäväluokille. Yleiskäyttöisyys ei edellytä rinnakkaista tai batch-suoritusta.

## 4. Aineistot ja tulokset

Tehtävän tulosta ei määritellä yksinomaan RSS-itemiksi eikä uutishavaintojen listaksi. Yhteinen toimitusmalli sisältää vähintään:

- ajon ja tehtävän tunnisteet sekä käytetyt ohjelmisto- ja instanssirevisiot;
- tehtävän luonteen ja toteutuneet suoritusajat;
- tuottajan tulostilan ja laaduntarkistusten tulokset;
- käytettyjen lähteiden ja muiden syöteaineistojen jäljitettävät viittaukset;
- yhden tai useamman tyypitetyn tulosaineiston;
- nolla tai useampi julkaisuehdotus tai valmis julkaisu.

Aineiston yhteiset metatiedot erotetaan tehtävätyyppikohtaisesta sisällöstä. Varsinaiset tietueet validoidaan niiden tarkoitukseen sopivaa, versioitua skeemaa vasten. Esimerkiksi hinta-aikasarja, tapahtumatietue, henkilösuhde, bibliografinen tietue ja uutishavainto eivät joudu käyttämään samaa sisältörakennetta.

Yhteisen aineistomallin pitää tukea rakenteisia tietueita ja tarvittaessa toimituksellista sisältöä. Vapaamuotoinen JSON ilman tehtävätyyppikohtaista validointia ei ole tavoiteratkaisu. Aineiston alkuperä, lähdeviitteet, keruuajankohta, mahdollinen kohdeajankohta ja versio on voitava säilyttää tarkoituksenmukaisella tasolla.

Tehtävän onnistuminen, tuloksen hyväksyminen ja julkaisun onnistuminen ovat erillisiä asioita. Tehtävä voi onnistua ilman julkaisua, ja yksi tehtävä voi tuottaa useita julkaisuja. Valvomo ei päättele tehtävän onnistumista RSS-itemin olemassaolosta.

## 5. Julkaiseminen

Julkaisu on itsenäinen, ajon tulokseen sidottu kokonaisuus. Julkaisulla on vähintään yksilöllinen tunniste, otsikko tai nimi, sisältömuoto, sisältö tai validoitu artefaktiviittaus, alkuperäinen ajo ja tarvittavat metatiedot.

RSS säilyy yhtenä julkaisumuotona ja nykyisen uutis- ja tapahtumaseurannan julkaisukanavana. Se ei ole yleinen toimitusmuoto eikä kaikkien julkaisujen pakollinen lopputulos.

Yleiskäyttöisyyden todentamiseen tarvitaan RSS:n lisäksi vähintään yksi itsenäinen julkaisumuoto. Suositeltu vähimmäiskokonaisuus on:
- JSON rakenteisen aineiston tallennus- ja siirtomuotona;
- HTML itsenäisenä luettavana julkaisuna;
- RSS adapterina, joka julkaisee valitut sisällöt syötteisiin.

CSV, kuvaajat, aikajanat, ladattavat tiedostot, erilliset tietokantanäkymät ja muut muodot voidaan lisätä myöhemmin omilla adaptereillaan. Niitä ei rakenneta etukäteen ilman todellista käyttötarvetta.

Julkaisuhistoria on jäljitettävä ja muuttumaton. Julkaistua sisältöä ei muuteta huomaamatta. Korjaus, täydennys tai uusi versio tallennetaan uutena jäljitettävänä julkaisuna, joka viittaa tarvittaessa aiempaan julkaisuun. Sama periaate koskee RSS-itemeitä ja muita julkaisuformaatteja.

### 5.1 Production-tuotosten vaiheittainen laajentaminen myöhemmissä ajoissa

Jatkokehityksessä production-tehtävän aiemmin tuotettua ja hyväksyttyä aineistoa voidaan käyttää myöhemmän ajon lähtöaineistona. Näin laajaa tutkimusta, selvitystä, hakemistoa tai muuta tuotosta voidaan kasvattaa useassa erillisessä ajossa ilman, että koko työ aloitetaan joka kerta alusta.

Tavoiteltavat periaatteet:

- Aiempi tuotosaineisto valitaan myöhemmän ajon syötteeksi eksplisiittisesti. Uusi ajo ei saa päätellä tai hakea aiempia tuloksia epäselvästi pelkän aiheen tai samankaltaisuuden perusteella.
- Aiemman aineiston ja uuden ajon välinen yhteys tallennetaan jäljitettävästi. Uuden aineiston ja julkaisun tulee osoittaa, mitä aiempaa aineistoa ne täydentävät (esimerkiksi `derived_from`-viitteillä).
- Uusi ajo voi lisätä uusia lähteitä, havaintoja, tutkimustuloksia, näkökulmia tai aihealueita sekä tarvittaessa korjata aiempia päätelmiä. Täydennyksen laajuus ja suhde aiempaan tuotokseen kuvataan.
- Aiemmin julkaistua versiota ei ylikirjoiteta. Laajennettu kokonaisuus julkaistaan uutena versiona tai erillisenä täydennyksenä, joka viittaa aiempaan julkaisuun. Julkaisuhistoriasta on voitava nähdä versioiden järjestys ja niiden väliset suhteet.
- Tehtävän alkuperäinen tavoite ja rajaus säilyvät lähtökohtana. Jos niitä muutetaan, muutos kuvataan erikseen eikä sitä esitetä pelkkänä aineiston täydennyksenä.
- Uuden ajon on erotettava aidosti uusi tieto aiemmasta toistetusta sisällöstä ja tuotava esiin myös aiempien johtopäätösten mahdolliset muutokset sekä niiden perusteet.

Tämä on jatkokehitykseen kirjattu ominaisuus, ei nykyisen V2-toteutuksen tai käynnissä olevan jäkälätutkimuksen vaatimus. Sen toteutus edellyttää myöhemmin täsmennettävää tehtäväpyynnön syöteviittausten, aineistojen alkuperäketjun, julkaisujen versioinnin ja käyttöliittymien suunnittelua. Ominaisuus on luetteloitu keskitettyyn [Jatkokehitysrekisteriin](jatkokehitysrekisteri.md), joka on myöhempien ominaisuuksien kanoninen luettelo. Tämä periaate ei muuta nykyisiä tehtäväpyyntöjä, automaatioita tai julkaisuja.

Julkiseen Pages-sivustoon viedään vain erikseen muodostettu ja validoitu julkinen julkaisu- ja käyttöliittymäaineisto. Raakoja toimituksia, sisäisiä ajotietoja, lähderekisterin mahdollisesti ei-julkisia tietoja tai muita sisäisiä tiedostoja ei julkaista sellaisinaan. Julkaisun muodostaminen ja tietoturvatarkistus kuuluvat deterministiseen vastaanotto- ja julkaisukerrokseen.

## 6. Käyttöliittymien vastuut

Nykyinen viiden komponentin rakenne säilyy:

- `automaatio` ohjaa tehtävien muodostamista, jonotusta ja suorittamista;
- `valvomo` näyttää tehtävät, ajot, tulosaineistot ja julkaisujen tilat niiden muodosta riippumatta;
- `lukija` eli Lukija näyttää ja lukee Aiheseuraimen tuottamat, julkisiksi lukuaineistoiksi määritellyt julkaisut tiedostomuodosta riippumatta; vähintään RSS, itsenäinen HTML ja erikseen julkiseksi lukuaineistoksi määritelty rakenteinen JSON kuuluvat suunniteltuun tukeen;
- `etusivu` esittelee instanssin julkaisut ja ohjaa niiden lukemiseen;
- `kehitysymparisto` sisältää kehitys- ja testausympäristön.

Valvomon tehtävä- ja ajonäkymät eivät saa olettaa, että kaikki tehtävät ovat toistuvia seurantatehtäviä tai että jokaisesta ajosta syntyy RSS-julkaisu. Julkaisun esikatselu tai avaaminen määräytyy julkaisumuodon perusteella.

V1:ssä ei rakenneta yleistä visuaalista julkaisueditoria eikä kaikkien mahdollisten tiedostomuotojen rajatonta yleislukijaa. Lukija tukee kuitenkin Aiheseuraimen tuottamia ja julkisiksi lukuaineistoiksi määriteltyjä formaatteja laajennettavilla formaattikohtaisilla lukijoilla. Sisäisiä toimituspaketteja ja arkistoaineistoja ei näytetä. Etusivun, Valvomon ja Lukijan yhteinen ohjelmistokoodi ei sisällä yhden aiheen tai julkaisutyypin kovakoodattuja oletuksia.

## 7. Ensimmäisen version rajaus

V1:n on mahdollistettava yleiskäyttöinen arkkitehtuuri, mutta se ei toteuta kaikkia mahdollisia käyttötapauksia.

V1:n rakenteelliset vaatimukset:
- aihe, tehtävätyyppi, suoritustapa, tulosaineisto ja julkaisu erotetaan toisistaan;
- kertaluonteinen sisällöntuotanto voidaan mallintaa ilman keinotekoista seurantajaksoa tai ylläpitotehtävän käyttöä;
- yhteinen toimitus voi sisältää validoituja rakenteisia aineistoja ja nolla tai useita julkaisuja;
- RSS on yksi adapteri muiden rinnalla;
- JSON-aineisto ja itsenäinen HTML-julkaisu tarjoavat vähintään yhden todellisen ei-RSS-käyttötapauksen;
- julkaisujen validointi, jäljitettävyys, muuttumattomuus ja julkisen aineiston rajaus säilyvät.

V1:ssä ei vaadita:
- kaikkien mahdollisten tiedostomuotojen tai julkaisukanavien toteuttamista;
- erillistä tietokantaa tai hakukonetta ilman perusteltua tarvetta;
- rinnakkaisia ajoja tai batch-orkestrointia;
- yleistä visuaalista julkaisueditoria;
- kaikkien sisältötyyppien yhteistä lukijaa;
- automaattista kuvaajien tai infografiikoiden generointia;
- käyttäjien välisiä julkaisuoikeuksia.

## 8. Muutosten hallinta ja yhteensopivuus

Määritysten ja tehtäväpyynnön yksityiskohtainen v1/v2-yhteensopivuus, kenttämatriisi ja vaiheiden 3–5 toteutusjako on määritelty dokumentissa [Yleiskäyttöisyyden määritys- ja tehtäväpyyntösopimukset](yleiskayttoisyyden-maaritys-ja-tehtavapyyntosopimukset.md). Suunnittelutiketti [#308](https://github.com/mikknikk/aiheseurain/issues/308) on ratkaistu; toteutustyö etenee riippuvuuksien mukaisesti issueissa [#309](https://github.com/mikknikk/aiheseurain/issues/309)–[#311](https://github.com/mikknikk/aiheseurain/issues/311).


Nykyiset JSON-skeemat ja tietosopimukset kuvaavat nykyistä RSS- ja tracking-painotteista toteutusvaihetta. Tätä tavoitetta ei saa tulkita niin, että nykyiset sopimukset olisivat jo laajentuneet. Yleiskäyttöisyyden toteuttaminen edellyttää erikseen suunniteltuja, versioituja muutoksia määritysskeemoihin, tehtäväpyyntöön, toimitusmetatietoihin, tulosaineistoihin, julkaisuihin ja niiden validointiin.

Yhteensopimattomat muutokset tehdään hallitusti. Skeemojen ja tietosopimusten versioita nostetaan niiden semanttisen versionhallinnan mukaisesti. Instanssin määritykset, esimerkit, promptit, validointi, testit ja dokumentaatio päivitetään samassa toteutuskokonaisuudessa. Vanhoja julkaisuja tai ajohistoriaa ei migroida muuttamalla niiden alkuperäistä sisältöä.

Ennen toteutusta tarkistetaan erityisesti:
- nykyisten `tracking`- ja `maintenance`-tehtävien säilyvä yhteensopivuus;
- kertaluonteisen sisällöntuotannon tehtäväluokka ja käynnistysmalli;
- `period`- ja `history`-kenttien ehdollisuus;
- tyypitettyjen tulosaineistojen ja artefaktien viittausmalli;
- usean julkaisun ja usean formaatin toimitus;
- RSS-adapterin vastuut sekä HTML-julkaisun turvallinen muodostaminen;
- Valvomon ja etusivun julkisen aineiston rajat.

Tämä dokumentti määrittelee hyväksytyn tavoiteperiaatteen ja v1:n vähimmäisvaatimukset. Se ei itsessään muuta aktiivisia automaatioita, instanssin ajastuksia, promptien käyttöönottoa, tehtäväpyyntöjä tai nykyisiä skeemoja. Toteutus tehdään ohjelmistorepositorion tehtäväkartassa vaiheistettuna työnä suoraan `main`-haaraan sovitun kehityskäytännön mukaisesti.

## 9. Muutoshistoria

- **1.0.7 – 3.12.2026:** nimettiin RSS-lukija uudelleen Lukijaksi ja laajennettiin se lukemaan Aiheseuraimen tuottamat julkisiksi lukuaineistoiksi määritellyt tiedostomuodot. Vähimmäistueksi kirjattiin RSS, itsenäinen HTML ja erikseen julkiseksi lukuaineistoksi määritelty rakenteinen JSON; sisäiset toimituspaketit ja arkistoaineistot rajattiin pois.

- **1.0.6 – 2.12.2026:** linkitettiin production-tuotosten vaiheittaisen laajentamisen yksityiskohtainen periaate keskitettyyn jatkokehitysrekisteriin.

- **1.0.5 – 2.12.2026:** kirjattiin jatkokehitykseen production-tuotosten vaiheittainen laajentaminen myöhemmissä ajoissa, aiempien aineistojen eksplisiittinen syöttäminen, alkuperäketju ja muuttumattomien julkaisujen versiointi.
- **1.0.4 – 1.12.2026:** linkitettiin yleiskäyttöisyyden määritys- ja tehtäväpyyntösopimusten tarkempi suunnitteluratkaisu.
- **1.0.3 – 1.12.2026:** täsmennettiin production-tehtävän käynnistystavat ja poistettiin toistuva tehtäväluokan kuvaus.

- **1.0.2 – 1.12.2026:** täsmennettiin suoritustavan ja tehtäväluokan erillisyys sekä tuotantotehtävien manuaalinen, ajastettu ja tapahtumaperusteinen käynnistys.
- **1.0.1 – 1.12.2026:** täsmennettiin yleiskäyttöisen sisällöntuotannon omaksi `production`-tehtäväluokaksi. Erotettiin tehtäväluokka tehtävätyypistä ja suoritustavasta.
