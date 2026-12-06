# Yleiskäyttöinen tiedonkeruu ja julkaiseminen

**Päivitetty:** 6.12.2026  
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

Ensimmäisessä kehitysversiossa ei rakenneta yleistä visuaalista julkaisueditoria eikä kaikkien mahdollisten tiedostomuotojen rajatonta yleislukijaa. Lukija tukee kuitenkin Aiheseuraimen tuottamia ja julkisiksi lukuaineistoiksi määriteltyjä formaatteja laajennettavilla formaattikohtaisilla lukijoilla. Sisäisiä toimituspaketteja ja arkistoaineistoja ei näytetä. Etusivun, Valvomon ja Lukijan yhteinen ohjelmistokoodi ei sisällä yhden aiheen tai julkaisutyypin kovakoodattuja oletuksia.

## 7. Ensimmäisen kehitysversion rajaus

Ensimmäinen kehitysversio toteuttaa yleiskäyttöisen perusrakenteen, mutta ei kaikkia mahdollisia käyttötapauksia.

Vaatimukset:
- aihe, tehtävätyyppi, suoritustapa, tulosaineisto ja julkaisu erotetaan toisistaan;
- `tracking`-, `production`- ja `maintenance)-tehtävät käyttävät samaa tehtäväelinkaarta;
- kertaluonteinen sisällöntuotanto voidaan mallintaa ilman keinotekoista seurantajaksoa tai ylläpitotehtävän käyttöä;
- yhteinen toimitus voi sisältää tyypitettyjä aineistoja ja nolla tai useita julkaisuja;
- RSS, itsenäinen HTML ja tarkoitukseen määritelty rakenteinen JSON ovat tuettuja aineisto- tai julkaisumuotoja;
- validointi, jäljitettävyys, muuttumaton historia ja julkisen aineiston rajaus säilyvät.

Ensimmäisessä kehitysversiossa ei vaadita:
- kaikkien mahdollisten tiedostomuotojen tai julkaisukanavien toteuttamista;
- erillistä tietokantaa tai hakukonetta ilman perusteltua tarvetta;
- rinnakkaisia ajoja tai batch-orkestrointia;
- yleistä visuaalista julkaisueditoria;
- kaikkien sisältötyyppien yhteistä lukijaa;
- automaattista kuvaajien tai infografiikoiden generointia;
- käyttäjien välisiä julkaisuoikeuksia.

## 8. Muutosten hallinta ja yhteensopivuus

V2 on Aiheseuraimen ainoa aktiivinen runtime. Tehtäväpyynnön, run-tietueen, tapahtumahistorian ja toimituksen ajantasaiset sopimukset kuvataan niiden kanonisissa dokumenteissa:
- [Instanssin määritykset](instance-config.md);
- [Tehtäväpyyntö](task-request.md);
- [Tehtäväjono](task-queue.md);
- [Toimitus- ja ajotietosopimukset](v2-toimitus-ja-ajotietosopimukset.md).

Kaikki tehtäväluokat käyttävät samaa V2-tehtäväelinkaarta. Luokkakohtaiset erot määritellään tehtäväpyynnön ja toimituksen tietosopimuksissa, ei erillisissä rinnakkaisissa runtime-polkuissa.

Skeemaan tai tietosopimukseen tehtävä muutos päivitetään samassa kokonaisuudessa esimerkkeihin, validointiin, testeihin, promptteihin ja dokumentaatioon. Muutoksen yhteydessä varmistetaan myös nykyisen instanssin yhteensopivuus. Julkaistuja sisältöjä, hyväksyttyjä artefakteja tai ajohistoriaa ei muuteta takautuvasti; korjaus muodostaa uuden jäljitettävän tietueen.

Aiheseuraimen ensimmäinen kehitysversio pysyy kehitysvaiheessa koko elinkaarensa ajan. Se ei ole vakavaan tuotantokäyttöön tarkoitettu eikä edellytä haarasuojausta tai erillistä PR-prosessia nykyisessä kehitysvaiheessa.

