# Aiheseuraimen vaatimusmäärittely – uudistettu tavoitetila

**Versio:** 0.12.136  
**Tila:** V2-only-vaatimusmäärittely; aktiivinen toteutus ja instanssin määritykset validoitu 4.12.2026; Muumi-seurannan ensimmäinen V2-pilotti aktivoitu  
**Päiväys:** 5.12.2026  
**Raporttituottaja:** tuottajariippumaton  
**Suunnitteluperiaate:** mahdollisimman yksinkertainen ja luotettava  
**Kohderepositorio:** `mikknikk/aiheseurain`  
**Ensimmäinen instanssirepositorio:** `mikknikk/aiheseuranta`

> Tämä dokumentti kuvaa Aiheseuraimen vaatimukset. Promptien ylläpitomallia koskeva päätös (4.12.2026) korvaa aiemmat promptirekisteriä ja muuttumattomia promptiversioita koskevat kuvaukset: käytössä on yksi muokattava `prompts/producer/current.txt`, eikä tehtäväpyyntöihin tallenneta promptin versiota, polkua, revisiota tai tiivistettä. Pysyvä ChatGPT-käynnistin lukee muuttuvat ohjeet ohjelmistorepon `main`-haarasta. Aiheseuraimen aktiivinen toimintamalli on V2-only; V1:n aktiiviset runtime-skeemat ja toteutuspolut on poistettu. Instanssi käyttää ohjelmistorepon `main`-haaraa ilman erillistä ohjelmistokiinnitystä. Aiheseuraimen ensimmäinen kokonaisversio pysyy kehitysvaiheessa koko elinkaarensa ajan, eikä erillistä tuotantoon siirtymistä tai haarasuojausta ylläpidetä. Ulkoisen cronin ja olemassa olevan ChatGPT-tuottajatehtävän ajastukset sekä kohdekeskustelu säilytetään, ellei niitä erikseen pyydetä muuttamaan. Tämän dokumentin nykyinen V2-only-peruslinja ja toteutuksen tila on kuvattu kohdassa 0.12.127; vanhemmat versionumerot ja niiden tekstit ovat päätöshistoriaa.

## 0.12.126 Nykyinen V2-only-peruslinja ja puhtaan käyttöönoton päätös — 4.12.2026

- V2 on Aiheseuraimen ainoa aktiivinen runtime. Kaikki kolme tehtäväluokkaa käyttävät yhteistä V2-tehtäväpyyntöä, run-tietuetta, tapahtumahistoriaa, toimituskuorta, vastaanottoa, arkistointia ja julkaisua.
- V1:n aktiiviset tehtävä-, ajo-, toimitus-, skeema-, validointi- ja workflow-polut on poistettu. Git-historia säilyy, mutta vanhat RSS-syötteet, arkistoidut ajot, toimitustiedot ja jonotarkistushistoria voidaan poistaa ennen V2-käyttöönottoa; V1-yhteensopivuuskerrosta ei ylläpidetä.
- Aihe- ja tehtävätyyppimääritykset käyttävät V2-skeemoja. Profiilien, maintenance-tehtävien ja production-tehtävien määritysskeemat ovat omia, erillisiä sopimuksiaan.
- Muumi-seuranta on ensimmäinen V2-pilotti: maailmanlaajuinen uutisointi kaikilla kielillä, suomenkieliset raportit, RSS-kohde, ensimmäinen raportointijakso 1.12.2026 alkaen, avoin päättymisaika ja yhden päivän raportointiväli. Vanha V1-syöte ja sen GUID-/item-historia jätetään pois; uusi V2-syöte muodostetaan julkaisukerroksen automaattisella polulla.
- Tehtäväpyynnön tracking-period.to pysyy null-arvona. Toimitus kirjaa toteutuneen period.to-arvon, ja seuraavan raportin period.from on täsmälleen edellisen hyväksytyn toimituksen period.to.
- Rekisterin ulkopuolisia lähteitä saa käyttää yksittäisessä ajossa, kun aiheen lähdehakuasetukset sen sallivat. Pysyvät lähderekisterimuutokset edellyttävät ihmisen hyväksyntäketjua (#334).
- Olemassa oleva päivittäinen ChatGPT-tuottajatehtävä ja ulkoinen 15 minuutin cron säilytettiin ennallaan. Käyttöönottoa edeltäneet vanhat run-/delivery-tiedot, arkistokuitti ja jonotarkistushistoria tyhjennettiin ennen Muumi-pilotin aktivointia.
- Ohjelmiston ja nykyisen instanssin skeema-, yksikkö-, sopimus-, E2E- ja määritysvalidoinnit läpäisivät CI-ajon [47383941279](https://github.com/mikknikk/aiheseurain/actions/runs/47383941279).

### 0.12.126 — 4.12.2026

- Käyttäjä hyväksyi vanhojen RSS-syötteiden ja ajo-/arkistotietojen poistamisen ennen V2-käyttöönottoa. Git-historiaa ei kirjoiteta uudelleen.
- Muumi-seuranta aktivoidaan puhtaalta pöydältä. Vanhaa V1-syötettä, GUID-muotoa tai item-historiaa ei migroida. V2:n RSS-adapteri luo uuden syötteen automaattisesti instanssin Pages-julkaisussa.
- Käyttöönottoa edeltäneet arkistoidut run-/delivery-tiedot, arkistokuitti ja jonotarkistushistoria poistettiin. Ensimmäinen Muumi-jakso alkaa 1.12.2026, on avoin ja toistuu päivittäin.
- V2-jonotarkistuksen skeemasta löytyi puuttuva `terminal_archive_pending`-tulosarvo; korjaus ja regressiotesti kirjattiin issueen #349.

## 0.12.127 Aktiivisen tehtävän muuttumaton snapshot — 5.12.2026

- Hyväksyttiin, ettei mikään tehtävän muodostamisen jälkeen tehty muutos instanssirepositorion nykyiseen HEADiin mitätöi aktiivista tehtävää.
- Aktiivinen tehtävä validoidaan sen muodostamishetken muuttumattomasta `instance_revision`-snapshotista. Tämä koskee myös dokumentaation, määritysten, lähderekisterin, triggeripyyntöjen ja muiden tiedostojen myöhempiä muutoksia.
- Tehtävän, run-tietueen, viittausten ja triggerin rakenteelliset eheystarkistukset säilyvät. Tapahtumatriggerin lähdetapahtuman olemassaolo tarkistetaan edelleen.
- Nykyisen instanssin määritykset ja jonoehdokkaat validoidaan seuraavaa tehtävää muodostettaessa vasta, kun aktiivinen tehtävä on päättynyt.
- Toteutus: aktiivisen tehtävän alkuperäinen instanssirevisio palautetaan väliaikaiseen snapshot-hakemistoon ja tehtävä validoidaan sitä vasten. Nykyisen HEADin muutoksia ei verrata tehtävän luontirevisioon.
- Regressiotestit ja työnkulkujen tarkistus kirjataan issueen [#351](https://github.com/mikknikk/aiheseurain/issues/351).

## 0.12.128 Ajastusten koskemattomuus ja loppuraportoinnin sopimus — 5.12.2026

- Tuottajalla ei ole toimivaltaa muuttaa ChatGPT:n ajoitettuja tehtäviä tai ulkoisia automaatioita. Kielto kattaa myös oman tehtävän aikataulun, aikavyöhykkeen, asetukset ja kohdekeskustelun.
- Loppuraportoinnissa erotetaan kolme tilannetta: normaali no-op, toimituksen epäonnistuminen sekä epäselvä ajon jälkeinen automaatioilmoitus. No-op ei osoita ajastuksen tilaa; toimitusvirhe kertoo vain kyseisen toimituksen epäonnistumisesta; epäselvä automaatioilmoitus ei oikeuta päättelemään ajastuksen tilaa tai syy-yhteyttä.
- Tuottaja raportoi vain todennettavan oman ajonsa ja Aiheseuraimen toimitustilan. Se ei väitä ChatGPT-ajastusta tai ulkoista cronia aktiiviseksi tai keskeytetyksi ilman luotettavaa tilatietoa eikä ehdota ajastuksen muuttamista.
- Promptien sopimustestit varmistavat näiden ohjeiden olemassaolon käynnistys- ja tuottajaprompteissa. Testit eivät simuloi ChatGPT-alustan ajoitettua suoritusta eivätkä takaa alustan oman tilanhallinnan käyttäytymistä.
- Toteutus ja regressiotestit: [#350](https://github.com/mikknikk/aiheseurain/issues/350).

## 1. Tarkoitus ja rajaus

Aiheseurain on yleiskäyttöinen, moniaiheinen tiedonkeruu-, käsittely-, vastaanotto-, validointi-, tallennus- ja julkaisualusta. Se ei rajoitu uutistiivistelmiin, tapahtumaseurantaan tai RSS-julkaisuihin. Alustalla voidaan käsitellä esimerkiksi havaintoja, dokumentteja, tutkimustietoa, mittauksia, hintoja, ennusteita, historiallisia tietoja, luetteloita ja muita rakenteisia tai toimituksellisia aineistoja. Tuloksista voidaan tuottaa esimerkiksi koosteita, tietokantoja, hakemistoja, aikajanoja, vertailuja, analyysejä ja tutkimusmuistioita. Raportin tai muun tuloksen voi tuottaa ihminen, tekoäly, ohjelmisto tai muu soveltuva toimija, kunhan toimitus täyttää yhteisen tietosopimuksen.

Aiheseuraimen yhteinen ohjelmisto ja yksittäisen käyttöönoton instanssi ovat erillisiä kokonaisuuksia. Yhteisen ohjelmiston tulee olla jaettavissa ja käyttöönotettavissa ilman, että käyttäjäkohtaiset määritykset tai käyttödatan tiedostot kuuluvat ohjelmiston lähdekoodiin. Instanssi käyttää ohjelmistorepon `main`-haaraa ilman erillistä ohjelmistokiinnitystä. Tässä määrittelyssä asetetaan näille kokonaisuuksille toiminnalliset vaatimukset; repositorioiden tarkka rakenne ja tekninen toteutus ratkaistaan toteutussuunnittelussa.

Aktiivinen V2-toimintamalli tukee kolmea tehtäväluokkaa: seurantatehtäviä (`tracking`), erillisiä tuotantotehtäviä (`production`) ja ylläpitotehtäviä (`maintenance`). Kaikki tehtäväluokat käyttävät samaa tehtäväpyyntö-, jono-, run-, tapahtumahistoria-, vastaanotto-, arkistointi- ja julkaisuprosessia; vain tehtävän luonne edellyttää sille kuuluvia luokkakohtaisia kenttiä.

- Aiheseurain valitsee yhteisestä jonosta seuraavan kelvollisen tehtävän tehtäväluokan, odotusajan, erääntymisen ja reiluussääntöjen perusteella.
- Yksi käynnistys muodostaa enintään yhden tehtäväpyynnön ja järjestelmässä on enintään yksi aktiivinen tehtävä.
- Ajonhallinta luo ajolle yksilöllisen `run_id`-tunnisteen ja ajotietueen.
- Tehtävän tuottaja kerää tai tutkii pyydetyn aineiston ja toimittaa rakenteisen tuloksen.
- Aiheseurain vastaanottaa, validoi ja tallentaa tuloksen sekä julkaisee nolla tai useita hyväksyttyjä julkaisuja valituissa muodoissa.
- Jokaisen ajon tulos ja julkaisutilanne jäävät jäljitettäviksi myös silloin, kun julkaisuja ei synny tai ajo epäonnistuu.

Aiheiden määritykset, lähderekisterit, tehtävätyypit, profiilit, aineistojen skeemat ja julkaisut voidaan hallita GitHubissa. RSS on yksi tuettu julkaisumuoto. Ajotietojen tallennukseen valitaan toteutussuunnittelussa yksinkertaisin turvallinen ratkaisu. Erillistä tietokantaa tai muuta tietovarastoa ei oteta käyttöön ilman perusteltua tarvetta.

Tulosaineistot, julkaisut ja ajon hallintaan tarvittavat tiedot ovat erillisiä mutta samaan ajoon sidottuja tietoja. Valvomo näyttää ajotilanteen ja tulosten sekä julkaisujen tilan; Lukija näyttää Aiheseuraimen tuottamat ja lukemiseen tarkoitetut julkaisut niiden tiedostomuodosta riippumatta, mukaan lukien RSS- ja HTML-julkaisut sekä julkisiksi lukuaineistoiksi määritellyt rakenteiset tiedostot. Kehitystehtäviä hallitaan GitHub Projectsissa.

Tämä on vaatimusmäärittely, ei tekninen toteutussuunnitelma. Se ei lukitse tiedonsiirtomekanismia, tietokantaa, käyttöliittymäkirjastoa tai muuta yksityiskohtaista teknologiaa, ellei vaatimus sitä edellytä.

## 2. Suunnitteluperiaatteet

1. **Yksinkertaisuus:** tarve ratkaistaan mahdollisimman vähillä komponenteilla, tietovarastoilla ja prosessivaiheilla.
2. **Tuottajariippumattomuus:** tutkimuksen ja raportin voi tuottaa ihminen, tekoäly, ohjelmisto tai muu soveltuva toimija. Aiheseurain määrittelee tuloksen vaatimukset, ei tuottajan teknologiaa.
3. **Yksi yhteinen ajomalli:** kaikki aiheet ja seurantatyypit käyttävät samaa perusprosessia.
4. **Yksi tehtävä käynnistyksessä:** yksi käynnistys muodostaa enintään yhden tehtäväpyynnön ja järjestelmässä on enintään yksi aktiivinen tehtävä. Tehtäväluokat ovat tracking, production ja maintenance. Tracking- ja maintenance-tehtävien nykyiset vastuut säilyvät; production kattaa kertaluonteisen ja tarvittaessa toistuvan sisällöntuotannon. Tracking-tehtävä käsittelee yhtä seurattavaa aihe–profiili–tehtävätyyppi-yhdistelmää; maintenance-tehtävä käsittelee ylläpitoa. Kertaluonteinen sisällöntuotanto ei edellytä toistuvaa tracking-yhdistelmää. Useiden tehtävien batch-orkestrointia ei tarvita ensimmäisessä versiossa.
5. **Aihekohtainen erillisyys:** yhden aiheen lähteitä, havaintoja, raportteja tai tilaa ei sekoiteta toiseen aiheeseen.
6. **Dynaamiset aiheet:** yleinen vaatimusmäärittely ei sisällä kiinteää aihelistaa. Aiheita hallitaan määrityksillä.
7. **Määrityspohjaisuus:** aiheiden erot, kuten seurantatiheys, sisältö, tapahtumatyypit ja raporttipohja, kuvataan asetuksilla ja seurantatyypillä.
8. **Dynaaminen ja reilu tehtävävalinta:** seuraava tehtävä valitaan aktiivisten määritysten, tehtäväluokan, erääntymisen ja odotusajan perusteella, ei kovakoodatusta aihe- tai tehtäväluokkajärjestyksestä.
9. **Yksi kanoninen ajohistoria:** samaa ajotietoa ei ylläpidetä tarpeettomasti useissa toisistaan riippumattomissa tietovarastoissa.
10. **Muuttumaton julkaisuhistoria:** julkaistuja sisältöjä ei muuteta huomaamatta. RSS-itemien ja muiden julkaisujen olennainen täydennys tai korjaus tallennetaan uutena jäljitettävänä versiona tai julkaisuna, joka viittaa alkuperäiseen.
11. **Turvallinen epäonnistuminen:** epäselvä tai virheellinen tulos ei johda virheelliseen julkaisuun eikä onnistumisen esittämiseen.
12. **Vaiheiden selkeä vastuunjako:** tuottajan tutkimustulos, vastaanoton validointi, tallennus ja julkaisu ovat erillisiä tiloja.
13. **Ohjelmiston ja instanssin erillisyys:** jaettava yhteinen ohjelmisto ei ole sidottu yhden käyttöönoton määrityksiin tai käyttödatan sijaintiin.
14. **Hallitut ohjelmistopäivitykset:** instanssi käyttää yksilöityä ohjelmistoversiota, ja version vaihtaminen on ylläpitäjän hallitsema toimenpide.
15. **Muuttumattomat ohjelmistorevisiot ja yhteensopivuus:** ohjelmistojulkaisut, skeemat ja instanssin määritykset versioidaan erikseen, ja niiden yhteensopivuus tarkistetaan ennen käyttöönottoa.
16. **Yleiskäyttöinen tiedonkeruu ja julkaiseminen:** aihe, tehtävätyyppi, suoritustapa, tulosaineisto ja julkaisumuoto ovat toisistaan riippumattomia käsitteitä. Alustaa ei rajata uutisiin, tapahtumiin tai RSS:ään.

### Yleiskäyttöinen tiedonkeruu ja julkaiseminen

Aiheseuraimen käyttötarkoitusta eivät rajaa tiedon tyyppi, seurantatapa tai julkaisumuoto. Määrityksissä erotetaan aihe (mistä ollaan kiinnostuneita), tehtävätyyppi (mitä tiedolle tehdään), suoritustapa (milloin ja millä ehdolla tehtävä suoritetaan) sekä julkaisu (mitä tuloksesta julkaistaan ja missä muodossa). Profiilit pysyvät tehtävätyyppiin sidottuina asetuskokonaisuuksina ja lähderekisteri erillisenä aineistona.

Tehtävien on tuettava sekä toistuvaa seurantaa että kertaluonteista sisällöntuotantoa. Nykyiset `tracking`- ja `maintenance`-luokat säilyttävät omat vastuunsa. Yleistä tutkimusta, vertailua tai kokoelman muodostamista ei toteuteta maintenance-tehtävänä eikä sille pakoteta seurantatunnistetta, suoritusväliä, raportointijaksoa tai RSS-historiaa. Production-tehtävän käsittely määritellään erillisellä tehtävätyypillä, ja sen suoritustapa määritellään riippumatta tehtävän sisällöstä.

Yksi suoritus voi tuottaa rakenteisia aineistoja ja nolla tai useita julkaisuja. Tehtävän tulos, sen hyväksyntä ja julkaisun onnistuminen ovat erillisiä tiloja. Julkaisu ei ole sama asia kuin toimitus eikä toimitus ole sama asia kuin RSS-item. Rakenteiset aineistot validoidaan tarkoitukseen sopivilla tehtävätyyppikohtaisilla skeemoilla. Julkaistu sisältö on jäljitettävää ja muuttumatonta; korjaus tai täydennys tallennetaan uutena versiona tai julkaisuna.

V1:n yleiskäyttöisyyden vähimmäisnäyttönä tuetaan JSON-muotoista rakenteista aineistoa, itsenäistä HTML-julkaisua ja RSS:ää yhtenä julkaisusovittimena. Muita formaatteja lisätään vain todellisen tarpeen perusteella. Yksityiskohtainen tavoitemalli ja v1-rajaus kuvataan dokumentissa [Yleiskäyttöinen tiedonkeruu ja julkaiseminen](yleiskayttoinen-tiedonkeruu-ja-julkaiseminen.md).

### Ohjelmisto- ja instanssirepositorion toimitusmalli

Yhteinen, uudelleenkäytettävä ohjelmisto ylläpidetään erillisessä ohjelmistorepositoriossa. Se sisältää yhteisen ohjelmakoodin, GitHub Actions -työnkulut, skeemat ja tietosopimukset, käyttöliittymien lähdekoodin, testit sekä kehittäjä- ja käyttöönottodokumentaation. Instanssirepositorio sisältää yhden käyttöönoton aiheet, tehtävätyypit, profiilit, lähderekisterit, asetukset ja tilan sekä eri tiedostomuotoiset julkaisut, raportit ja ajohistorian. Yhteistä ohjelmistokoodia ei kopioida instanssirepositorioon ylläpidettäväksi. Ohjelmiston ja instanssin välinen tiedonsiirto perustuu versioituihin, dokumentoituihin rajapintoihin ja tietosopimuksiin.

Ensimmäisessä versiossa instanssin työnkulut kutsuvat yhteistä ohjelmistoa aina GitHub Actionsin `@main`-viittauksella, ja ohjelmistorepon reusable-workflowt hakevat ohjelmiston `main`-haarasta. Erillistä instanssikohtaista ohjelmistokiinnitystä, päivitystyönkulkua tai kiinnityksen validointia ei ylläpidetä. Tehtävän muodostava jonotustyönkulku kirjaa ohjelmistocheckoutin todellisen commit-SHA:n tehtävän ja ajon tietoihin. Tehtäväpyynnön `software_revision` kertoo tehtävän muodostamisen yhteydessä käytetyn todellisen ohjelmistorevision; `instance_revision` yksilöi erikseen instanssirepon käytetyn commitin. Aiemman ajon revisiot säilyvät muuttumattomina jäljitettävyystietoina. Ensimmäisessä versiossa ohjelmistoa ei jaeta GitHub Releases -julkaisuina eikä toteuteta Release-artefaktien julkaisu- tai päivitystyönkulkua.

Ennen päivitystä tarkistetaan ohjelmiston, skeemojen ja instanssin asetusten yhteensopivuus sekä tarvittavat migraatiot. Yhteensopimaton yhdistelmä estetään. Palautus aiempaan ohjelmistoversioon huomioi myös mahdolliset tietomuutokset ja edellyttää yhteensopivaa tietojen palautusta tai erikseen määriteltyä käänteistä migraatiota. Tehtävien käyttämät ohjelmisto- ja instanssirevisiot sekä `resolved_config`-snapshot säilyttävät aiempien ajojen lähtötilan muuttumattomana.

Ensimmäisen version instanssirepositorio on käyttäjäkohtainen: lähtökohtana on yksi instanssirepositorio käyttäjää kohden, ja käyttäjän eri aiheita hallitaan saman instanssin sisällä erillisillä tunnisteilla ja määrityksillä. Ensimmäinen instanssirepositorio on `mikknikk/aiheseuranta`. Eri aiheelle perustetaan oma repositorio vain, jos se tarvitsee erillisen käyttöoikeusrajan, ylläpitäjäjoukon tai itsenäisen elinkaaren. Uuden instanssin perustamiseen ja palauttamiseen käytetään myöhemmin vakioitua aloituspohjaa, joka luo tarvittavan instanssirakenteen ja oletusasetukset sekä tarkistaa GitHub-asetukset, käyttöoikeudet ja versioiden yhteensopivuuden. Aloituspohja ei kopioi ohjelmiston lähdekoodia instanssirepositorioon. Ensimmäisen version julkiseen instanssirepositorioon ei tallenneta salaisuuksia tai yksityisiä tietoja.

Instanssin yleinen aikavyöhyke määritetään muutettavalla järjestelmätason `timezone`-asetuksella, jonka oletusarvo on `Europe/Helsinki` ja jonka arvo on IANA-aikavyöhyketunniste. Asetus välitetään tehtäväpyynnön `resolved_config.timezone`-kentässä, eikä tehtävätyyppikohtainen määritys, profiili tai aihekohtainen määritys voi ylikirjoittaa sitä. Kaikki Aiheseuraimen muodostamat ja tallentamat aikaleimat esitetään tämän aikavyöhykkeen paikallisena aikana ISO 8601 -muodossa ja aina oikean numeerisen UTC-offsetin kanssa (`YYYY-MM-DDTHH:mm:ss±HH:mm`). Sama koskee RSS-itemin `<pubDate>`-arvoa, joka esitetään RSS:n päivämäärämuodossa järjestelmän aikavyöhykkeen offsetilla. Aikaleimoja voidaan verrata sisäisesti yksiselitteisinä ajanhetkinä UTC-muodossa, mutta tallennettu ja käyttäjälle näytettävä aikaleima säilyttää paikallisen ajan ja offsetin. Kesä- ja talviaika määräytyvät asetetun IANA-aikavyöhykkeen sääntöjen mukaan. Aikavyöhykettä ei päätellä suoritusympäristöstä tai käyttäjän sijainnista.

## 3. Käyttöliittymät ja niiden tärkeysjärjestys

### 3.1 Valvomo – ensisijainen käyttöliittymä

Valvomo on järjestelmän ensisijainen käyttöliittymä. Ensimmäisen version neljä päänäkymää ovat:

1. **Yleiskuva:** järjestelmän tila, mahdollinen käynnissä oleva tehtävä, yhteisen jonon seuraavaksi valittu kelpoinen tehtävä ja näkyvät poikkeamat.
2. **Aiheet:** aiheiden aktiivisuus, viimeisin onnistunut seuranta ja seuraava erääntymisaika.
3. **Ajohistoria:** ajon seuranta-aikaväli, tulos, lähteiden tarkistustilanne, raportin ja julkaisun tila sekä mahdolliset virheet.
4. **Ylläpito:** älykkään ylläpidon tehtävät, uusien lähteiden etsintä, lähde-ehdotukset, ylläpidon havainnot ja ihmisen hyväksyntää odottavat muutokset.

Valvomon tulee näyttää myös ajot, joista ei syntynyt RSS-itemiä. Ajon tilaa ei saa päätellä pelkästään RSS-syötteistä. Puuttuva tieto esitetään tuntemattomana, ei onnistumisena tai epäonnistumisena.

Lähdekattavuus ja julkaisun tila esitetään ajon tietojen yhteydessä. Niitä varten ei tarvita erillisiä analytiikka- tai mittaristonäkymiä ensimmäisessä versiossa.

Valvomon yleiskuva näyttää tietojen viimeisimmän päivitysajan ja ajantasaisuuden, käynnissä olevan tehtävän ja sen vaiheen, yhteisen jonon seuraavaksi valitun tehtävän luokan, tunnisteen ja arvioidun ajankohdan, viimeisimmät onnistuneet ja epäonnistuneet ajot, merkittävät virheet ja poikkeamat sekä tiiviin lähteiden toimivuusyhteenvedon. Seuraava tehtävä voi olla tracking- tai maintenance-tehtävä; sitä ei nimetä seuraavaksi aiheeksi ennen kuin jonon valinta on ratkaissut tehtävän. Lisäksi se näyttää ylläpidon viimeisimmän tehtävän ja tuloksen, seuraavan suunnitellun ylläpitotehtävän, käsittelyä odottavien ehdotusten ja hyväksyntää odottavien muutosten määrät sekä ylläpidon nostamat ongelmat. Käynnissä-tila edellyttää tuoretta ja todennettavaa käynnissäolomerkintää; vanhentunutta tietoa ei esitetä ajantasaisena.

Aihelista sisältää kaikki instanssin aiheet, myös passiiviset. Aiheesta esitetään nimi ja tunniste, aktiivisuus, viimeisin ajo ja sen tulos, viimeisin onnistunut ajo, seuraava suunniteltu ajo sekä siihen liittyvät tehtävätyypit. Listaa voi hakea nimen tai tunnisteen perusteella, suodattaa aktiivisuuden ja tilan mukaan sekä järjestää nimen, viimeisimmän ajon tai seuraavan ajoajan mukaan. Aihekohtaisesta näkymästä pääsee kyseisen aiheen ajohistoriaan valmiiksi suodatettuna. Aiheen alla näytetään myös kaikki siihen liittyvät seurattavat yhdistelmät erillisinä kohteina. Jokaisella yhdistelmällä on pysyvä, instanssin sisällä yksilöllinen `tracking_id`-tunniste. Yhdistelmän tiedoissa näytetään tehtävätyyppi, käytetyt profiilit, aktiivisuus, yhdistelmäkohtainen suoritusväli, viimeisin ajo ja tulos, viimeisin onnistuminen sekä seuraava suunniteltu ajo. Yhdistelmän näkymästä pääsee sen omaan ajohistoriaan ja lähdekattavuuteen.

Ajohistoria näyttää suoritukset aikajärjestyksessä ja sisältää kaikille ajoille yhteiset tiedot: `run_id`, `task_class`, tehtävän ja ajon tunnisteet, aloitus- ja päättymisajan, tuottajan tuloksen silloin kun se on toimitettu, vastaanottajan käsittelytilan, ajon lopputilan ja virheet. Tracking-ajossa näytetään lisäksi `tracking_id`, aihe, tehtävätyyppi, profiilit, seuranta-aikaväli, lähdekattavuus sekä raportin ja RSS-julkaisun tila. Maintenance-ajossa näytetään `maintenance_task_id`, ylläpitotehtävän tyyppi, scope, trigger, havainnot, ehdotukset, ehdotusten hyväksyntätila, mahdolliset muutokset ja niiden tarkistustulokset; RSS-julkaisun sijasta näytetään `not_required`, ellei tehtävätyypin sopimus nimenomaisesti määrittele julkaisua. Historiaa voi suodattaa yhteisillä ajo- ja aikakentillä sekä tehtäväluokan mukaisilla tunnisteilla ja tiloilla. Ajon yksityiskohdissa tapahtumat esitetään aikajärjestyksessä. Tuottajan tulos ja vastaanottajan käsittelytulos pidetään erillisinä, eikä tapahtumahistoriaa korvata viimeisimmän tilannekuvan perusteella.

Lähdekattavuus ja lähdetilastot sisältyvät Valvomon näkymiin: yleiskuvassa esitetään tiivistelmä ja suodatettavat lähde- ja sisältökanavakohtaiset tilastot, ajokohtaisessa näkymässä kyseisen ajon lähdekattavuus ja tarkistusyritykset. Tilastoissa esitetään tarkistusyritysten määrä, onnistumiset ja epäonnistumiset, onnistumisaste nimittäjineen, viimeisin onnistuminen ja epäonnistuminen, kehityssuunta sekä tarkistamista edellyttävät huomautukset. Laskenta noudattaa luvussa 6 määriteltyjä lähdetilastojen sääntöjä.

Ylläpito-näkymä kokoaa ylläpitotehtävien tilat ja historian, jonossa ja käynnissä olevat tehtävät, uusien lähteiden etsinnän löydökset ja lähde-ehdotukset, lähteiden arvioinnit, lähdetilastoihin liittyvät huomiot, eheys- ja dokumentaatiohavainnot sekä ihmisen hyväksyntää odottavat muutosehdotukset. Ehdotuksesta esitetään muutoksen kohde, nykyinen ja ehdotettu tila, perustelut, lähteet ja näyttö, vaikutukset, riskit ja epävarmuudet, palautettavuus sekä determinististen tarkistusten tulokset. Käyttöliittymä erottaa havainnon, ehdotuksen, ihmisen hyväksynnän ja toteutetun muutoksen toisistaan.

Ensimmäisessä versiossa Valvomo on vain luku -käyttöliittymä eikä siinä voi hyväksyä tai hylätä ehdotuksia. Valvomo näyttää käsittelytilan ja linkin GitHubin ehdotukseen tai Pull Requestiin. Ihminen tarkastaa ja hyväksyy tai hylkää muutoksen GitHubissa. Hyväksyntä sidotaan täsmälleen tarkastettuun muutosehdotuksen revisioon tai commit-SHA:han; hyväksynnän jälkeinen sisällöllinen muutos edellyttää uutta hyväksyntää. Hyväksyntä, hylkäys, toteutus ja tarkistusten tulokset tallennetaan erillisinä tapahtumina. Myöhemmässä A19:n mukaisessa vaiheessa hyväksyntä voidaan toteuttaa myös Valvomossa tunnistautuneelle käyttäjälle; käyttöoikeus tarkistetaan palvelinpuolella ja päätös sidotaan täsmälleen hyväksyttyyn muutokseen.

Valvomon päänavigaatiossa ovat Yleiskatsaus, Aiheet, Ajohistoria ja Ylläpito. Näkymillä on vakaat osoitteet `/`, `/topics/`, `/topics/{topic_id}/`, `/runs/`, `/runs/{run_id}/`, `/maintenance/`, `/maintenance/{maintenance_task_id}/`, `/maintenance/proposals/{proposal_id}/` ja `/#sources`. Suodatusvalinnat tallennetaan URL-parametreihin, jotta näkymiä voi jakaa linkkeinä ja selaimen edellinen- ja seuraava-toiminnot säilyvät käyttökelpoisina. Ylläpitotehtävillä ja ehdotuksilla on suorat osoitteet. Navigoinnin valittu tila ilmaistaan ohjelmallisesti.

Valvomo on ensimmäisessä versiossa staattinen, julkinen ja vain luku -käyttöliittymä. Se lukee käyttöliittymälle valmisteltuja julkisia instanssitietoja. GitHub Pagesiin julkaistaan vain käyttöliittymän tarvitsemat hyväksytyt tiedot; raakoja toimituspaketteja tai sisäisiä arkistotiedostoja ei julkaista sellaisinaan. Tietoja päivitetään sivun latautuessa tai käyttäjän käynnistämällä päivityksellä. Jatkuvaa kyselyä tai reaaliaikaista yhteyttä ei toteuteta ensimmäisessä versiossa. Näkymä kertoo tietojen muodostamis- tai päivitysajan. Puuttuvat, vanhentuneet, ristiriitaiset, latautuvat ja virheelliset tiedot esitetään erikseen ja ymmärrettävästi. Käyttöliittymässä ei ole GitHub-kirjoitustunnuksia eikä toimintoja, joilla voisi muuttaa aiheita, määrityksiä, aikatauluja tai automaatioita.

### 3.2 Lukija – toissijainen käyttöliittymä

Lukija kokoaa Aiheseuraimen tuottamat, julkisiksi ja luettaviksi määritellyt julkaisut yhteen käyttöliittymään. Se ei rajoitu RSS-syötteisiin, vaan sen on pystyttävä lukemaan Aiheseuraimen tukemia tiedostoformaatteja niiden omilla sisältöä vastaavilla esitystavoilla.

Vähimmäisvaatimukset:

- näyttää eri aiheiden julkaisut tiedostomuodosta riippumatta;
- lukea RSS-syötteitä ja esittää niiden itemit sekä lähdelinkit;
- avata ja esittää itsenäiset HTML-julkaisut Lukijan sisällä;
- esittää rakenteiset JSON-tiedostot luettavassa muodossa silloin, kun ne on erikseen määritelty julkisiksi lukuaineistoiksi;
- tunnistaa julkaisun tiedostomuoto ja valita sille sopiva lukija tai esitystapa;
- käsitellä tyhjät syötteet, virheelliset yksittäiset julkaisut ja tuntemattomat tiedostomuodot hallitusti;
- mahdollistaa julkaisujen selaaminen, suodattaminen ja lähteiden avaaminen.

Lukijan formaattituki perustuu laajennettavaan formaattikohtaisten lukijoiden malliin. Aiheseuraimen myöhemmin tuottama uusi tiedostomuoto voidaan lisätä Lukijan tuettuihin formaatteihin ilman, että muiden formaattien käsittely sidotaan siihen. Sisäisiä toimituspaketteja, arkistotiedostoja tai muita ei-julkisiksi määriteltyjä tiedostoja ei näytetä Lukijassa.

Lukija ei ole ajotilanteen tai lähdekattavuuden ensisijainen tietolähde; nämä kuuluvat Valvomoon.

### 3.3 Kehitystehtävien hallinta – GitHub Projects

GitHub Issues on kehitystehtävien kanoninen tietolähde ja GitHub Project niiden ensisijainen käyttöliittymä. Issue-labelit ovat tilan, prioriteetin ja komponentin ensisijaiset tiedot, ja Projectin Status-, Priority- sekä Component-kentät synkronoidaan niistä. Riippuvuudet tallennetaan GitHub Issuesin natiiveina suhteina.

Aiheseurainissa ei ylläpidetä erillistä omaa Kanban-käyttöliittymää, JSON-välimuistia tai niiden päivitysputkea.

### 3.4 Yhteinen sivusto

Saman GitHub Pages -sivuston osana toteutetaan myös yhteinen etusivu, joka toimii sivuston aloitusnäkymänä ja ohjaa käyttäjän Valvomoon, Lukijaan sekä projektin keskeisiin tietoihin. Etusivu kuuluu yhteiseen ohjelmistoon, eikä siihen kovakoodata yhden instanssin aiheita tai raportteja.

Valvomo ja Lukija voivat olla saman GitHub Pages -sivuston osia. Ne ovat silti instanssikohtaisia palvelunäkymiä: yhteinen käyttöliittymäkoodi kuuluu jaettavaan ohjelmistoon, mutta kukin instanssi tarjoaa näkymille vain omat määrityksensä, tietonsa ja julkaisunsa. Kehitystehtäviä hallitaan GitHub Projectsissa, joka ei ole osa Pages-sivustoa.

Ensimmäisessä versiossa sekä Valvomo että Lukija voivat olla julkisia. Valvomoon ei siten toteuteta ensimmäisessä versiossa kirjautumista tai käyttöoikeusjärjestelmää. Tämä edellyttää, ettei julkiseen käyttöliittymään tai sen lukemiin tietoihin sisälly salaisuuksia, yksityisiä tietoja tai muuta luottamuksellista sisältöä. Jos tällaiselle tiedolle syntyy myöhemmin tarve, tietojen erottelu ja käyttöoikeudet suunnitellaan erikseen.

## 4. Aiheiden ja seurantatyyppien hallinta

### 4.1 Dynaamiset aiheet

- Aiheita ei luetella kiinteästi tässä yleisessä määrittelyssä.
- Jokaisella aiheella on oma määritystiedosto.
- Aihe voidaan ottaa käyttöön, poistaa käytöstä tai muuttaa määrityksellä ilman yleisen toimintamallin muuttamista.
- Lähteiden pysyvät perustiedot ylläpidetään yhdessä yhteisessä lähderekisterissä. Samaa lähdettä voidaan käyttää useissa aiheissa ja tehtävätyypeissä. Lähteiden valinta ja käyttöasetukset ratkaistaan tehtävätyypin oletuslähteiden sekä aiheen ja tehtävätyypin yhdistelmäkohtaisen määrityksen perusteella; lähderekisteri pidetään rakenteisesti erillään asetuksista.
- Uusi aihe ei saa vaatia koodimuutosta, jos sen tarpeet voidaan toteuttaa olemassa olevilla tehtävätyypeillä, aineistomalleilla ja julkaisumuodoilla.

### 4.2 Määritysten tasot

Varsinainen tehtäväkohtainen asetusten periytymis- ja yhdistämismalli koostuu kolmesta tasosta. Suoritustapa ja julkaisut eivät ole tämän periytymismallin tasoja, vaan ne määritellään erillisinä tehtävän käynnistys- ja julkaisusopimuksina.

1. **Tehtävätyypin määritys** määrittelee tehtäväluokan tunnisteen ja kuvauksen, käytettävän skeeman, oletusasetukset, sallitut asetukset ja niiden ylikirjoitettavuuden sekä tehtävätyypin käsittely- ja raportointivaatimukset.
2. **Määritysprofiilit** ovat uudelleenkäytettäviä, itsenäisiä asetuskokonaisuuksia. Tehtävään voidaan liittää useita profiileja, joiden järjestys on merkityksellinen.
3. **Seurattavan yhdistelmän määritys** yksilöi aiheen, tehtävätyypin ja käytettävät profiilit sekä sisältää yhdistelmän asetukset, sallitut ylikirjoitukset ja oman suoritusvälin. Suoritusväli määritellään samassa määrityksessä kuin seurattava aihe-/profiili-/tehtävätyyppiyhdistelmä; sitä ei ylläpidetä erillisessä aikataulurekisterissä eikä yleisenä profiili- tai tehtävätyyppiasetuksena.

Yleiset järjestelmätason säännöt ja turvallisuusvaatimukset koskevat kaikkia kolmea tasoa. Toiminnan muuttamiseen tarkoitetut numeeriset raja-arvot, aikavälit ja säilytysajat määritellään konfiguraatiossa, ellei niiden kiinteyttä ole erikseen hyväksytty tekniseksi tai toiminnalliseksi vaatimukseksi. Tämä koskee esimerkiksi käsittelyrajoja, tarkastelujaksoja ja aineistojen säilytysaikoja. Protokollien ja tietosopimusten rakenteelliset vakiot eivät ole tällaisia toimintaparametreja. Nimenomaisesti kiinteäksi hyväksytty yhteinen 15 minuutin järjestelmätason tarkistusväli säilyy kiinteänä. Lähderekisteri on rakenteisesti erillinen aineisto eikä osa asetusten yhdistämismallia. Lähteen perustiedot määritellään yhteisessä rekisterissä kerran; lähteen käyttö määritellään tehtävätyypin oletuslähteissä ja tarvittaessa aiheen ja tehtävätyypin yhdistelmäkohtaisissa lähdemäärityksissä.

### 4.3 Määritysten yhdistäminen ja validointi

Asetukset ratkaistaan aina seuraavassa järjestyksessä:

1. tehtävätyypin oletusasetukset;
2. aihekohtaisessa määrityksessä ilmoitetut profiilit täsmälleen ilmoitetussa järjestyksessä;
3. aihekohtaiset asetukset.

Sisäkkäiset objektit yhdistetään rekursiivisesti. Myöhempi arvo korvaa aiemman saman asetuksen arvon. Taulukot korvataan kokonaan, eikä niitä yhdistetä automaattisesti. Puuttuva asetus periytyy aiemmalta tasolta. `null`-arvolle ei anneta yleistä periytymis- tai poistamismerkitystä, vaan sen sallittu merkitys määritellään kyseisen asetuksen skeemassa.

Ylikirjoitus on sallittu vain tehtävätyypin skeemassa erikseen ylikirjoitettaviksi määritellyissä asetuskohdissa. Profiili tai aihekohtainen määritys ei saa lisätä tuntemattomia asetuksia eikä muuttaa järjestelmätason tai tehtäväpyynnön rakenteellisia arvoja. Suojattuja arvoja ovat vähintään yleinen aikavyöhyke sekä tehtävän tunnisteet, revisiotunnisteet ja tietosopimuksen rakenteelliset vaatimukset. Yleinen aikavyöhyke välitetään tehtäväpyynnön `resolved_config.timezone`-kentässä, mutta profiilit ja aihekohtaiset asetukset eivät voi ylikirjoittaa sitä.

Määritykset validoidaan sekä yksittäin että yhdistettynä kokonaisuutena. Validointi kattaa rakenteen, pakolliset ja sallitut kentät, tietotyypit, tunnisteiden syntaksin, rajat ja ylikirjoitettavuuden. Lisäksi tarkistetaan määritysten väliset välttämättömät yhteensopivuudet ja ristiriidat, kuten tehtävätyypin ja profiilien soveltuvuus sekä pakollisten arvojen löytyminen. Ensimmäisessä versiossa ei toteuteta yleistä dynaamista sääntömoottoria tai käyttäjän määrittelemiä yhdistämisfunktioita.

Oletusarvot määritellään tehtävätyypin määrityksessä. Skeema määrittelee asetusten rakenteen, tyypit, pakollisuuden ja sallitut rajat; skeeman kuvaileva oletusarvotieto ei itsessään lisää arvoa suorituksen konfiguraatioon. Jos pakolliselle asetukselle ei ole tehtävätyypin oletusarvoa, se on annettava profiilissa tai aihekohtaisessa määrityksessä. Puuttuva pakollinen arvo estää tehtävän muodostamisen. Raportintuottaja ei päättele eikä keksi puuttuvia arvoja.

Kun määritykset on luettu niiden ilmoitetuista muuttumattomista Git-revisioista, ne validoidaan, yhdistetään edellä kuvatussa järjestyksessä ja lopullinen kokonaisuus validoidaan tehtävätyypin skeemaa vasten. Vasta tämän jälkeen valmis konfiguraatio tallennetaan tehtäväpyynnön `resolved_config`-kenttään. Se on kyseisen ajon muuttumaton asetussnapshot; raportintuottaja ei hae eikä yhdistä määrityksiä uudelleen suorituksen aikana.

Virheellinen tai ristiriitainen määritys estää uuden tehtäväpyynnön muodostamisen. Virhe kirjataan ajonhallinnan tietoihin syineen ja sijaintitietoineen. Aiemmin aktiivista tehtävää ei korvata virheellisellä pyynnöllä, jono ei saa jäädä epäselvään tilaan eikä järjestelmä tee automaattisia korjauksia, arvaa puuttuvia arvoja tai muodosta osittaista `resolved_config`-kokoonpanoa.

Ensimmäisessä versiossa käytetään vain näitä kolmea määritystasoa. Profiilit eivät peri toisiaan eikä profiiliriippuvuuksia tai rekursiivisia määritysketjuja toteuteta. Käytössä ei ole dynaamista asetusten hakupalvelua, automaattista optimointia eikä käyttäjän määrittelemiä yhdistämisfunktioita. Kaikki asetukset ratkaistaan ennen tehtäväpyynnön muodostamista.

### 4.3.1 Määritysten ja viitattujen aineistojen skeemat

Määritysten rakenteet validoidaan JSON Schema Draft 2020-12 -standardin mukaisesti. Yhteiseen ohjelmistoon kuuluvat skeemat kattavat tehtävätyypin määrityksen, tehtävätyyppikohtaiset asetukset, määritysprofiilin, aihekohtaisen määrityksen, lähderekisterin, tehtäväpyynnön ja toimitusmetatiedot. Varsinaiset määritystiedostot ja lähderekisteriaineistot kuuluvat instanssille.

Ensimmäisessä versiossa määritysprofiili sidotaan yhteen tehtävätyyppiin. Profiilia voidaan käyttää useassa saman tehtävätyypin aiheessa, mutta sitä ei voi käyttää toisen tehtävätyypin yhteydessä. Tehtävätyypin määritys yksilöi asetusskeeman, oletukset, sallitut asetukset, ylikirjoitettavat asetuskohdat sekä käsittely-, raportointi- ja ohjevaatimukset.

Tehtäväpyynnön `inputs`-taulukko sisältää rakenteisten syöteaineistojen viittaukset. Jokainen viittaus yksilöi aineiston tunnisteen, tyypin, repositorion ja polun. Ensimmäisessä versiossa yhteinen lähderekisteri on tällainen erillinen aineisto (`kind: source_registry`), joka luetaan instanssirepositoriosta tehtäväpyynnön `instance_revision`-revisiosta. Lähteen pysyvät perustiedot, kuten nimi, julkaisija, lähdetyyppi, kielet, alueet ja toimituksellinen luotettavuus, ylläpidetään rekisterissä vain kerran. Lähdetasolle kuuluvat myös julkaisijaa tai verkkopalvelua yleisesti koskevat tekniset tiedot ja rajoitteet, kuten yleiset käyttöehdot, kirjautumisvaatimukset sekä yhteiset rajapinta- ja käyttörajoitukset. Sisältökanavalle kuuluvat kyseisen sisältövirran tekniset ominaisuudet ja rajoitteet, kuten kanavan osoitteen toimivuuteen vaikuttavat erityispiirteet, sisältömuoto, JavaScript- tai selainriippuvuudet, sivutus, sisältörajoitukset ja kanavakohtainen kirjautumisen tarve. Ajohistoriaan tallennetaan toteutuneet tarkistustulokset, kuten HTTP-tilat, vasteajat, avaus- ja lukemisvirheet sekä onnistumiset. Rekisteriin ei tallenneta nopeasti vanhenevaa pysyvää saavutettavuusarvosanaa. Lähteellä voi olla useita erillisiä sisältökanavia, joilla kullakin on oma vakaa tunniste ja osoite. Kanavat liittyvät samaan lähteeseen ja julkaisijaan, mutta ne voidaan valita ja arvioida tehtäväkohtaisesti erikseen. Näin esimerkiksi saman uutismedian uutis-, elokuva- ja tapahtumasisällöt voidaan käsitellä erillisinä kanavina ilman, että julkaisijan perustiedot kahdennetaan. Sama lähde ja sen kanavat voivat esiintyä useiden aiheiden ja tehtävätyyppien lähdemäärityksissä. Lähteen tai kanavan käyttöä koskevat tiedot, kuten käytössäolo, tärkeys ja erityiset seurantahuomiot, määritellään tehtävätyypin oletuslähteissä tai aiheen ja tehtävätyypin yhdistelmäkohtaisessa määrityksessä. Toimituksellinen luotettavuus ja julkaisijaa tai verkkopalvelua yleisesti koskevat tekniset tiedot ovat lähdetason ominaisuuksia; yksittäisen sisältökanavan tekniset ominaisuudet ja rajoitteet määritellään kanavatasolla. Toteutuneet tarkistustulokset, kuten HTTP-tilat, vasteajat ja virheet, tallennetaan ajohistoriaan. Rekisteriin ei tallenneta nopeasti vanhenevaa pysyvää saavutettavuusarvosanaa. Kanavan osoite ja sisältöalue yksilöivät tarkemman sisältövirran, ja tärkeys sekä käyttötarkoitus voivat vaihdella tehtäväyhdistelmittäin. Lähteelle voidaan määrittää valinnainen oletusaikavyöhyke ja sen määrityksen peruste. Sisältökanava voi määrittää tätä tarkemman aikavyöhykkeen ja sen perusteen. Sisällön oma aikaleima tai tapahtuman sijaintiin perustuva aikavyöhyke on ensisijainen silloin, kun se on luotettavasti tiedossa. Aikavyöhykkeitä ei päätellä epävarmojen tietojen perusteella.

#### Lähderekisterin ja lähdevalinnan rakenne

Ensimmäisessä versiossa instanssilla on yksi yhteinen lähderekisteri tiedostossa `data/sources/registry.json`. Rekisterin juurirakenne sisältää `schema_version`- ja `sources`-kentät. Yksi keskitetty rekisteritiedosto helpottaa lähde- ja kanavatunnisteiden yksilöllisyyden sekä viittausten eheyden tarkistamista. Hakemistorakenne ja tiedostopolut määritellään tavoitetilaa varten puhtaalta pöydältä; vanhan toteutuksen tiedostorakennetta ei käytetä lähtökohtana.

Lähdetietue sisältää vähintään kentät `id`, `name`, `publisher`, `source_type`, `description`, `homepage_url`, `languages`, `regions`, `reliability`, `reliability_notes`, valinnaiset `timezone` ja `timezone_basis`, `technical_access` sekä `channels`. Lähdetyypin sallitut arvot ovat `news_media`, `official_source`, `social_media`, `forum`, `blog`, `database`, `video_platform`, `event_listing` ja `other`. Toimituksellisen luotettavuuden arvot ovat `high`, `medium`, `low` ja `unassessed`; luokitus kuvaa lähteen arvioitua käyttökelpoisuutta eikä takaa yksittäisen julkaisun oikeellisuutta. Kielet ilmaistaan BCP 47 -tunnisteilla ja alueet ISO 3166-1 alpha-2 -maatunnisteilla tai arvolla `global`. Tyhjä kieli- tai aluelista tarkoittaa, ettei tietoa ole määritelty, ei sitä, että lähde kattaisi kaikki kielet tai alueet.

Jokainen lähde sisältää vähintään yhden sisältökanavan. Kanavatietue sisältää kentät `channel_id`, `name`, `url`, `channel_type`, `content_scope`, mahdolliset `languages`- ja `regions`-tarkennukset, valinnaiset `timezone` ja `timezone_basis` sekä kanavakohtaisen `technical_access`-kuvauksen. Kanavatyypin arvot ovat `website`, `rss`, `api`, `social_profile`, `video_channel`, `database_endpoint`, `event_calendar` ja `other`. Kanavan kielet ja alueet voivat tarkentaa lähteen vastaavia tietoja. Lähteen valinta ilman kanavatunnistetta ei tarkoita automaattisesti kaikkien kanavien valitsemista: käytettävät kanavat yksilöidään aina eksplisiittisesti.

Lähdetason tekninen saavutettavuus kuvaa julkaisijaa tai verkkopalvelua yleisesti. Sen tietoja voivat olla `access_model` ( `public`, `account_required`, `subscription_required`, `mixed` tai `unknown` ), `terms_url`, `api_documentation_url`, `usage_limit_notes` ja `notes`. Kanavatason tekninen saavutettavuus voi tarkentaa `access_model`-arvoa ja kuvata sisältömuotoa (`html`, `rss`, `atom`, `json`, `xml`, `pdf`, `video`, `mixed` tai `unknown`), JavaScript-riippuvuutta, sivutustapaa (`none`, `page_number`, `cursor`, `infinite_scroll` tai `unknown`) sekä kanavakohtaisia käyttörajoitteita ja huomioita. Nämä ovat rekisteriin tallennettavia yleisiä ominaisuuksia; yksittäisen ajon HTTP-tilat, vasteajat, avaus- ja lukemisvirheet sekä onnistumiset kuuluvat ajohistoriaan. Aikavyöhyke ja sen määrityksen peruste annetaan yhdessä aina, kun aikavyöhyke määritellään.

Lähteen `id` ja kanavan `channel_id` noudattavat tunnisteiden hyväksyttyä slug-syntaksia. Lähdetunniste on yksilöllinen koko rekisterissä ja kanavatunniste on globaalisti yksilöllinen lähteestä riippumatta. Tunniste säilyy, vaikka nimi tai osoite muuttuu; poistettua tunnistetta ei käytetä uudelleen. Kukin kanava kuuluu täsmälleen yhdelle lähteelle.

Tehtävätyypin määritys sisältää kaksi erillistä lähdeluetteloa: `default_sources` ja `required_sources`. Oletuslähteen käyttömerkintä yksilöi `source_id`-tunnisteen, `priority`-arvon, `roles`-roolit ja eksplisiittisesti valitut `channels`-kanavat. Tärkeys on kokonaisluku 1–5, jossa 1 on tärkein; jos uuden lähteen tärkeyttä ei anneta, käytetään arvoa 3. Roolit ovat `primary`, `discovery`, `verification`, `official_confirmation` ja `context`. Kanavakohtaiset käyttöasetukset voivat tarkentaa lähdemerkinnän tärkeyttä ja rooleja sekä sisältää kanavakohtaisia seurantahuomioita. Kanavakohtainen arvo korvaa vastaavan lähdetason käyttöarvon. Roolitaulukko korvataan kokonaan, sitä ei yhdistetä automaattisesti. Rekisterin pysyviä perustietoja tai teknisiä ominaisuuksia ei voi muuttaa lähdevalinnan käyttöasetuksilla.

Pakollinen lähde määritellään täsmällisenä `source_id`- ja `channel_id`-parina. Pakollisen parin on sisällyttävä tehtävätyypin oletuslähteisiin. Näin pakollisuus kohdistuu yksiselitteiseen sisältökanavaan eikä epämääräisesti kaikkiin saman julkaisijan kanaviin.

Aihekohtainen määritys valitsee lähteet aina aiheen ja tehtävätyypin yhdistelmälle. Sen `source_selection`-objektissa on `mode` ja `entries`; jos objekti puuttuu, oletuksena käytetään `extend`-toimintatapaa ilman aihekohtaisia muutoksia. `inherit` käyttää tehtävätyypin oletuslähteitä sellaisinaan eikä salli `entries`-merkintöjä. `extend` säilyttää oletuslähteet ja sallii uusien lähteiden lisäämisen sekä käyttöasetusten tarkentamisen; oletuslähteitä ei voi poistaa. `replace` korvaa valinnaiset oletuslähteet aihekohtaisella listalla, mutta tehtävätyypin pakolliset lähteet säilyvät aina. Jos pakollinen pari puuttuu korvaavasta listasta, se lisätään alkuperäisine oletusasetuksineen; jos se on mukana, sen asetuksia voidaan tarkentaa mutta sitä ei voi poistaa. `extend` on oletustoimintatapa.

Lopullisen lähdelistan järjestys on deterministinen. `inherit`-tilassa säilyy oletuslistan järjestys. `extend`-tilassa oletusjärjestys säilyy ja uudet merkinnät lisätään aihekohtaisessa järjestyksessä. `replace`-tilassa aihekohtainen järjestys säilyy ja puuttuvat pakolliset parit lisätään `required_sources`-listan järjestyksessä. Tärkeysarvo on erillinen listajärjestyksestä. Sama lähde–kanava-pari saa esiintyä lopullisessa listassa vain kerran; päällekkäisyyksiä ei ratkaista automaattisella arvailulla.

Lähdeviittaukset validoidaan samaa tehtäväpyyntöä varten kiinnitetyn `instance_revision`-revision lähderekisteriä vasten. Validoinnissa tarkistetaan lähde- ja kanavatunnisteiden yksilöllisyys, vähintään yksi kanava lähdettä kohden, kanavan kuuluminen ilmoitettuun lähteeseen, URL-osoitteiden absoluuttinen HTTP/HTTPS-muoto, aikavyöhykkeen ja määritysperusteen parillisuus, kieli-, alue- ja luokitteluarvojen kelvollisuus, kaikkien viittausten löytyminen, pakollisten parien olemassaolo sekä lähde–kanava-parien yksikäsitteisyys. Lisäksi tarkistetaan, että `inherit` ei sisällä aihekohtaisia merkintöjä, `extend` ei poista oletuksia ja `replace` säilyttää pakolliset lähteet. Puuttuvaa lähdettä tai kanavaa ei korvata automaattisesti toisella.

Raportintuottaja voi etsiä uutisoitavaa myös tehtäväpyynnön lähderekisterin ulkopuolisista lähteistä, jos tehtävätyypin asetukset ja aihekohtaiset ylikirjoitukset sallivat sen. Lähteiden etsiminen ja niiden pysyvä rekisteröinti ovat toisistaan riippumattomia asetuksia, jotka ratkaistaan samalla hyväksytyllä yhdistämisjärjestyksellä kuin muut tehtäväasetukset. `source_discovery.mode` määrittää lähdehaun: `disabled` sallii vain rekisteriin kuuluvien lähteiden käytön, kun taas `use_unregistered` sallii raportintuottajan etsiä ja käyttää myös rekisterin ulkopuolisia lähteitä kyseisessä ajossa. `source_registry_addition.mode` määrittää löydettyjen lähteiden pysyvän käsittelyn: `disabled` ei tallenna niitä rekisteriin, `propose` muodostaa ylläpitäjän tarkistettavan lähde-ehdotuksen ja `automatic` lisää lähteen rekisteriin automaattisesti vasta ehdotuksen validoinnin ja duplikaattitarkistuksen jälkeen. Asetukset eivät korvaa toisiaan: jos `source_discovery.mode` on `disabled`, tämän mekanismin kautta ei löydy uusia lähteitä, eikä rekisteröintiasetus yksin käynnistä lähdehakua.

Tehtäväpyynnön `instance_revision` yksilöi ajossa käytettävän muuttumattoman lähderekisterin. Raportintuottaja ei saa muuttaa tätä rekisteriä eikä ajon syötteitä kesken suorituksen. Rekisterin ulkopuolinen lähde voidaan käyttää kyseisessä ajossa, jos lähdehaku on sallittu; sen tiedot ja rekisteröintiehdotus toimitetaan erillään käytetyn rekisterin snapshotista. Ehdotukset käsitellään vasta ajon päätyttyä. `disabled`-tilassa ehdotusta ei tallenneta pysyvästi, `propose`-tilassa se asetetaan ylläpitäjän hyväksyttäväksi ja `automatic`-tilassa se lisätään rekisteriin vasta validoinnin jälkeen hallitussa rekisteripäivityksessä. Uusi rekisteriversio vaikuttaa vasta seuraaviin tehtäväpyyntöihin, ei jo käynnissä olevaan ajoon.

Ennen rekisteriin lisäämistä uuden lähteen perustiedot ja vähintään yksi sisältökanava validoidaan. Lisäksi tarkistetaan, ettei lähde tai kanava ole jo rekisterissä: vertailussa hyödynnetään vähintään julkaisijaa, kanavan ja kotisivun URL-osoitteita sekä muita käytettävissä olevia lähdetietoja, jotta samaa lähdettä ei lisätä rinnakkaisina tietueina. Jos vastaava lähde tai kanava löytyy, ehdotus yhdistetään olemassa olevaan tietueeseen hallitusti eikä luoda duplikaattia. Automaattisesti lisätyn lähteen `reliability` on `unassessed`, ellei sen toimituksellista luotettavuutta ole erikseen arvioitu. Lähteen alkuperä ja löytämisajankohta säilytetään jäljitettävyyttä varten. Rekisteröinti ei itsessään tarkoita lähteen luotettavaksi hyväksymistä. Rekisterin ulkopuoliset lähteet ja niiden käytön perusteet on voitava erottaa rekisteriin kuuluvista lähteistä ajon raportoinnissa ja jälkikäteisessä tarkastelussa.

Rekisterin ulkopuolisesta lähteestä muodostettava ehdotus on lähdekohtainen tietue, jossa ovat `schema_version`, vastaanottajan luoma pysyvä `proposal_id`, `status`, `source`, `channels`, `provenance` ja `rationale` sekä valinnainen `producer_assessment` ja käsittelyvaiheessa muodostuva `decision`. Yksi ehdotus koskee yhtä lähdettä ja sisältää vähintään yhden sisältökanavan. Ehdotuksen lähdetiedoista jätetään pois rekisteriin lisättäessä annettavat `id`, `reliability` ja `reliability_notes`; kanavista jätetään pois rekisteriin lisättäessä annettavat `channel_id`-tunnisteet. Kanavat kuuluvat ehdotuksen lähteeseen rakenteensa perusteella. Muut lähde- ja kanavatiedot noudattavat lähderekisterin vastaavia tietomalliperiaatteita.

`provenance` sisältää vähintään `discovered_at`-, `discovery_method`- ja `run_id`-tiedot. Se voi sisältää lisäksi `discovered_via`-tiedon (löytämiseen johtanut lähde tai kanava ja URL) sekä tarkistettavissa olevat `discovery_evidence`-havainnot. `run_id` tallennetaan vain `provenance`-ryhmään eikä sitä toisteta erillisessä kentässä. `rationale` kuvaa lähteen soveltuvuutta seurattavaan aiheeseen, sen tuomaa lisäarvoa ja käytön rajoitteita. Puuttuvia tai varmentamattomia tietoja ei täydennetä arvauksilla.

Raportintuottaja voi valinnaisesti toimittaa ehdotuksen yhteydessä `producer_assessment`-objektin, joka sisältää alustavan luotettavuusluokan (`high`, `medium` tai `low`), arvion varmuustason (`low`, `medium` tai `high`), perustelun, arviointia tukevat lähteet tai muut todennettavat havainnot sekä tunnistetut epävarmuudet. Arvio on raportintuottajan perusteltu ehdotus, ei lähderekisterin virallinen luotettavuusluokitus eikä tae yksittäisen sisällön oikeellisuudesta. Arvion voi jättää pois. Rekisteriin siirrettävän lähteen virallinen `reliability` määritetään erikseen ylläpitokäsittelyssä; jos luotettavuutta ei ole arvioitu riittävästi, arvo on `unassessed`. Tuottajan arviota ei käsitellä automaattisesti vahvistettuna tosiasiana.

Ehdotukset tallennetaan erillisinä tiedostoina hakemistoon `data/source-proposals/{proposal_id}.json`, eivätkä ne kuulu lähderekisteriin ennen rekisteriin siirtoa. Ehdotuksen tilat ovat `pending`, `approved`, `rejected` ja `merged`. `decision` säilyttää ratkaisijan, ratkaisuajan ja perustelun; yhdistämisessä se yksilöi myös olemassa olevan kohdelähteen. `approved` tarkoittaa hyväksyttyä ehdotusta, jonka rekisterimuutos on vielä tekemättä tai varmentamatta. `merged` asetetaan vasta varmennetun rekisterimuutoksen jälkeen. Epäonnistunutta rekisteripäivitystä ei merkitä valmiiksi. Vastaanottaja validoi rakenteen, lähde- ja kanavatiedot, URL-osoitteet sekä duplikaatit rekisteriä ja muita ehdotuksia vasten. Jos uusi kanava kuuluu jo rekisterissä olevaan lähteeseen, se lisätään kyseiseen lähteeseen eikä luoda duplikaattia. Lähde- ja kanavatunnisteet annetaan vasta rekisteriin siirrettäessä. `propose` edellyttää ylläpitäjän hyväksyntää; `automatic` ei ohita validointia tai duplikaattitarkistusta. Hyväksytty rekisterimuutos vaikuttaa vain myöhemmin muodostettaviin tehtäväpyyntöihin. Ensimmäisessä versiossa ehdotukset käsitellään GitHubissa tiedostoina ilman erillistä käyttöliittymää.

Älykäs ylläpito on yleinen, aiheista riippumaton kyvykkyys. Codex-pohjaiset ylläpitoajot voivat arvioida ehdotuksia itsenäisesti, hankkia ja tarkistaa lisätietoja, verrata eri arvioita sekä tehdä sovittujen toimintarajojen mukaisia suosituksia tai ylläpitotoimia. Ylläpitoajot käsitellään tehtävinä samassa tehtäväjonossa kuin muutkin tehtävät, ja ne noudattavat yhden aktiivisen tehtävän sarjallisuutta; erillistä rinnakkaista ylläpitojonoa ei muodosteta. A20:n hyväksymä toimintamalli määrittelee kolme toimintatasoa, rajatut sallitut toimet, luottamuksen ja epävarmuuden arvioinnin, ihmisen hyväksyntää edellyttävät tilanteet, auditointitiedot, pakolliset deterministiset tarkistukset sekä virheistä palautumisen. Ylläpitotehtävän tietomalli, tunnisteet, käynnistystavat, jonon reiluus, ensimmäisen version ylläpitokyvykkyydet, Codexin oikeusrajat ja Valvomon tietotarpeet määritellään tämän luvun A21-kokonaisuudessa.



#### Ylläpitotehtävien tietomalli ja suoritusprosessi (A21)

Ylläpitotehtävät ovat seurannasta erillinen tehtäväluokka, mutta ne käyttävät samaa tehtäväpyyntöjen, jonotuksen, ajohistorian ja vastaanoton perusrakennetta. Tehtäväpyyntömalli on yhteinen tyypitetty rakenne, jossa juuritason `task_class` erottaa seuranta- (`tracking`) ja ylläpitotehtävän (`maintenance`). Yhteiset tiedot kattavat vähintään skeemaversion, `run_id`-tunnisteen, ohjelmisto- ja instanssirevisiot, muodostamis- ja määräaikatiedot, ohje- ja syöteviittaukset sekä muuttumattoman `resolved_config`-snapshotin. Seurantatehtävän luokkakohtaiset pakolliset tiedot säilyvät ennallaan. Ylläpitotehtävän luokkakohtaiset tiedot ovat `maintenance_task_id`, `maintenance_type_id`, `scope` ja `trigger`; ylläpitotehtävältä ei vaadita `tracking_id`-, `topic_id`- tai `task_type`-kenttiä.

`maintenance_task_id` on pysyvä, ihmisluettava slug-tunniste, joka yksilöi ylläpitotehtävän määrityksen ja säilyy useissa suorituksissa. Vanha UUIDv4 voidaan säilyttää määrityksen `legacy_ids`-kentässä arkistoviittausten yhteensopivuutta varten; V2-tehtävät ja uudet V2-pyynnöt käyttävät aina kanonista slug-tunnistetta. V1:n muuttumattomassa ylläpitotehtäväpyyntösopimuksessa käytetään tarvittaessa määrityksen UUIDv4-aliasta. Yksittäiset suoritukset yksilöidään edelleen omilla UUIDv4-tunnisteillaan. Jokainen yksittäinen suoritus yksilöidään omalla `run_id`-tunnisteellaan. Seurantatehtävän `run_id`-muoto säilyy ennallaan, ja ylläpitotehtävän muoto on `YYYYMMDD-HHMMSS-{offset}-maintenance-{maintenance_task_id}`, jossa offset muodostetaan yleisen IANA-aikavyöhykkeen säännöillä. Kanoninen ajotietue ja tapahtumahistoria yhdistävät nämä tunnisteet. Ylläpitotehtävän `scope` määrittelee yksiselitteisesti koko instanssin tai rajatun kohdejoukon; se voi viitata yhteen tai useampaan seurantayhdistelmään tai muuhun tuettuun tietokohteeseen. Laajuutta ei päätellä puuttuvista tiedoista.

Käynnistystavat ovat `scheduled`, `event` ja `manual`. Käynnistystieto sisältää käynnistystyypin sekä todennettavan lähdeviitteen: ajastetussa käynnistyksessä aikataulun tunnisteen ja erääntymishetken, tapahtumaperusteisessa käynnistyksessä tapahtuman tunnisteen ja manuaalisessa käynnistyksessä pyytäjän tunnisteen. Käynnistystapa ei laajenna tehtävän toimintaoikeuksia. Aikataulut ja tapahtumien ehdot määritellään ylläpitotehtävän määrityksessä ja ratkaistaan `resolved_config`-snapshotiin.

Ylläpito- ja seurantatehtävät käyttävät samaa sarjallista tehtäväjonoa; rinnakkaista ylläpitojonoa ei ole. Jonon valinta huomioi tehtäväluokan, odotusajan ja erääntymisen. Kun molemmissa luokissa on kelvollisia odottavia tehtäviä, vuorottelu ja konfiguroitava peräkkäisten saman luokan tehtävien enimmäismäärä estävät toisen luokan jatkuvan syrjäyttämisen. Saman luokan sisällä vanhin kelvollinen tehtävä saa etusijan. Ensimmäisessä versiossa määräaika ei ohita tehtäväluokkien vuorottelua tai luokan sisäistä ikäjärjestystä; määräaikaa käytetään tehtävän kelpoisuuden ja vanhenemisen arviointiin. Vanhentunut tehtävä merkitään `expired`-tilaan eikä sitä käynnistetä. Uudelleenyritykset ovat rajattuja ja idempotentteja; ne kirjataan saman suorituksen tapahtumahistoriaan. Uusi erillinen suoritus saa uuden `run_id`-tunnisteen.

Ylläpitotehtävän elinkaaritilat ovat `pending`, `running`, `waiting_approval`, `completed`, `failed`, `cancelled` ja `expired`. `waiting_approval` tarkoittaa, että tehtävän seuraava sallittu vaihe edellyttää ihmisen päätöstä. Hyväksyntää odottava tehtävä vapauttaa yhteisen jonon aktiivisen paikan heti, kun odotustila ja siihen liittyvä ehdotus on kirjattu. Hyväksyntä- tai hylkäystapahtuma käynnistää tarvittaessa saman `maintenance_task_id`-tehtävän uuden suorituksen uudella `run_id`-tunnisteella; odottavaa suoritusta ei jatketa vanhalla ajotunnisteella. Jos analyysi ja ehdotuksen valmistelu on valmis ja tulos toimitettu, tehtävä voidaan merkitä `completed`-tilaan, vaikka ehdotuksen erillinen hyväksyntätila olisi yhä `pending`. Hyväksyntä- tai hylkäyspäätös, ehdotuksen tila ja muutoksen toteutuminen kirjataan aina erillisinä tietoina. Hylätty ehdotus ei muuta valmiin tehtävän tulosta tekniseksi suoritusvirheeksi.

`partial` kuvaa osittaista seurantaa. Jos osittaisesta seurannasta syntyy raportti, se julkaistaan RSS-syötteeseen. Raportissa kerrotaan selvästi, mikä jäi tarkistamatta tai puutteelliseksi, miksi näin tapahtui ja miten se vaikuttaa kattavuuteen. Myöhemmät ajot eivät muokkaa julkaistua itemiä: olennainen täydennys tai korjaus julkaistaan uutena, avoimesti alkuperäiseen raporttiin viittaavana iteminä.

**Vastaanottavan järjestelmän käsittelyä ei kuvata myöhäisen toimituksen tapauksessa yhdellä yliajettavalla lopputilalla.** Vastaanottaja kirjaa ajon käsittelyn erillisinä, aikajärjestyksessä säilyvinä tapahtumina. Tapahtumia ovat vähintään vastaanoton määräajan umpeutuminen tai muu toimituksen puuttumisen havainto, myöhäisen toimituksen vastaanotto, validoinnin aloitus ja tulos, toimituksen hyväksyminen tai hylkääminen sekä mahdollinen RSS-julkaisu tai julkaisun epäonnistuminen. Tapahtumat kirjataan vain, kun vastaanottaja voi todentaa ne. Aiemmat tapahtumat säilyvät muuttumattomina, eikä myöhempi tapahtuma korvaa niitä.

Valvomo näyttää tapahtumaketjusta sekä alkuperäisen määräajan ylityksen että myöhäisen toimituksen myöhemmät käsittelyvaiheet. Ajon ajantasainen käsittelytilanne voidaan esittää tapahtumien perusteella, mutta sitä ei saa muodostaa siten, että alkuperäinen määräajan ylitys katoaa tai että vastaanottajan tapahtuma esitetään tuottajan tuloksena. Myöhäisen toimituksen hyväksyminen ei jälkikäteen muuta määräaikaan liittynyttä havaintoa onnistumiseksi.

Ajon määräajan umpeutuminen kirjataan vastaanottajan tapahtumana ja ajon kokonaislopputilaksi `timed_out`, jos hyväksyttävää toimitusta ei ole saatu määräaikaan mennessä. Tätä ei kirjata tuottajan `failed`-tulokseksi eikä määräajan ylitystä kuvata tuottajan virheilmoituksena. Vastaanottaja tallentaa vain todennettavissa olevan tiedon, kuten määräajan umpeutumisen tai muun havaitun toimitus-/yhteysvirheen. Tuntemattomia syitä tai puuttuvia tuottajan metatietoja ei täydennetä arvauksilla. Myöhäinen toimitus käsitellään erillisten, aikajärjestyksessä säilyvien tapahtumien ja kanonisen ajon lopputilan sääntöjen mukaan.

Tuottajan `success` ei tarkoita, että tulos olisi validoitu tai julkaistu. Julkaisuvirhe ei muuta onnistunutta tutkimustyötä epäonnistuneeksi.

### 4.3.2 Tietosopimuksen vähimmäistarkistukset

**Kaikille tehtäväluokille:**
- `schema_version`, `task_class` ja `run_id` ovat pakollisia.
- Vain valitun tehtäväluokan kentät sallitaan.
- Ohje- ja syöteviittausten on oltava yksilöllisiä, oikeassa repositoriossa ja ilmoitetussa muuttumattomassa commitissa.
- Vastaanottava järjestelmä kirjaa vastaanottoajan ja oman käsittelytilansa riippumatta tuottajan ilmoittamasta tuloksesta.

**Seurantatehtävä (`tracking`):**
- `tracking_id`, aiheen tunniste, seurantatyyppi ja seurannan aikaväli tarkistetaan tehtäväpyynnön määritystä vasten.
- Tuottajan tulostilan on oltava `success`, `partial`, `no_report` tai `failed`.
- `report_item` puuttuu, kun tulos on `no_report` tai `failed`.
- `partial`-tilassa syntynyt RSS-item julkaistaan, jos se läpäisee samat rakenteelliset ja turvallisuustarkistukset kuin `success`-item.
- Jos `report_item` on mukana, sen GUID on yksilöllinen ja item täyttää RSS:n sekä kyseisen syötteen raporttipohjan vaatimukset.

**Ylläpitotehtävä (`maintenance`):**
- `maintenance_task_id`, `maintenance_type_id`, `scope` ja `trigger` ovat pakollisia; seuranta-ajalle tai RSS-historialle ei aseteta vaatimuksia.
- Ylläpitotulos validoidaan ylläpitotehtävän tulossopimusta vasten. Havainnot, ehdotukset, deterministiset tarkistukset, hyväksyntäviitteet ja toteutuneet muutokset erotetaan toisistaan.
- Ylläpitotehtävän toimitus ei sisällä RSS-itemiä, ellei tehtävätyypin erillinen sopimus nimenomaisesti määrittele sellaista.

Vastaanottaja ei tulkitse puuttuvaa tulostietuetta onnistumiseksi eikä muuta tuottajan ilmoittamaa tulosta. Ylläpitotehtävän elinkaaritila, hyväksyntäpäätös ja muutoksen toteutuminen validoidaan erillisinä tietoina.


### 4.3.3 Ylläpitotehtävän toimitus- ja tulossopimus sekä yhteinen tilamalli

Tämä kohta täydentää edellä kuvattua tehtäväpyyntö- ja määritysmallia sekä tämän alaluvun vähimmäistarkistuksia. Se on ylläpitotehtävän toimitus- ja tulosrakenteen kanoninen määrittely. Seurantatehtävän kuuden tietoryhmän metatietomalli koskee vain tracking-tehtävää; sitä ei sovelleta ylläpitotehtävän pakollisena tietosisältönä.

Molempien tehtäväluokkien toimituksen yhteisiä pakollisia tietoja ovat schema_version, task_class, run_id, delivery_id, software_revision ja instance_revision sekä tuottajan tunniste- ja versiotiedot. Luokkakohtainen tulosobjekti määräytyy task_class-arvon mukaan. Vain valitun tehtäväluokan kentät hyväksytään.

**Seurantatehtävän (tracking) tulos** säilyttää nykyisen mallin: tracking_id, topic_id, task_type, period, lähdetarkistukset, havainnot, laadunvarmistus ja tuottajan tulostila (success, partial, no_report, failed). RSS-itemiä edellytetään vain tehtävätyypin ja tulostilan määrittelemissä tilanteissa.

**Ylläpitotehtävän (maintenance) tulos** sisältää maintenance_task_id, maintenance_type_id, scope ja trigger. Se ei vaadi tracking_id-, topic_id-, task_type-, period-, history- tai profiles-kenttiä. Ylläpidon tulosobjekti sisältää vähintään:
- result_status: completed, partial tai failed;
- result_kind: tehtävätyypin sallima tuloksen luokka, esimerkiksi analysis, proposal, no_action tai change;
- summary: tuloksen yhteenveto;
- observations: rakenteiset havainnot kohdeviittauksineen;
- proposals: ehdotukset perusteluineen, vaikutusalueineen, riskeineen, palautettavuustietoineen ja täsmällisine muutossisältöineen tai PR-viittauksineen;
- checks: pakollisten determinististen tarkistusten tunnisteet, tulokset ja todennettavat viitteet;
- approval: tarvittaessa hyväksyntäpyynnön ja päätöksen viitteet;
- changes: mahdolliset toteutetut muutokset, kohderevisiot ja varmennustulokset.

Tehtävätyypin määritys täsmentää kenttien rakenteet ja pakollisuuden. Ylläpitotehtävä voi päättyä onnistuneesti tulokseen no_action ilman ehdotusta tai muutosta. Ylläpitotehtävä ei oletusarvoisesti tuota RSS-itemiä, eikä siihen sovelleta RSS/XML-, raportin HTML- tai seurantajakson tarkistuksia.

**Tilat pidetään erillisinä:**
- tuottajan tulos kuvaa tuottajan ilmoittamaa tulosta;
- vastaanoton tila kuvaa toimituksen vastaanottoa, validointia, hyväksymistä/hylkäämistä ja arkistointia;
- tehtävän elinkaaritila on pending, running, waiting_approval, completed, failed, cancelled tai expired;
- hyväksyntätila on not_required, pending, approved tai rejected;
- muutoksen tila on not_proposed, proposed, not_applied, applied, verified tai failed;
- julkaisutila koskee RSS-julkaisua; ylläpidossa se on not_required, ellei tehtävätyypin erillinen sopimus nimenomaisesti vaadi julkaisua;
- ajon kokonaislopputila kuvaa vastaanottajan vahvistamaa tulosta.

Ylläpitotehtävä voi olla completed, vaikka sen ehdotus olisi hylätty tai sitä ei toteutettaisi. Hylkäys ei ole tekninen suoritusvirhe. Puuttuvaa tulosta tai tarkistusta ei tulkita onnistumiseksi.

**Hyväksynnän täsmällinen kohde ja rajattu autonomia.** Jokaisella hyväksyntää edellyttävällä ehdotuksella on `proposal_id`. Hyväksyntä sidotaan muuttumattomaan muutossisällön tiivisteeseen ja täsmälliseen Git-revisioon tai PR:n head-SHA:han. Hyväksyntätieto sisältää ehdotuksen tunnisteen, hyväksytyn tiivisteen/revision, päätöksen, hyväksyjän ja päätösajan. Ihmishyväksyntä vaaditaan niille muutostyypeille, jotka A20:n toimintataso- ja oikeusrajasäännöt määrittelevät hyväksyntävelvollisiksi. Ennalta valtuutettu, allowlistattu, rajattu ja turvallisesti palautettava muutos voidaan toteuttaa ilman tapauskohtaista ihmishyväksyntää vain, jos muuttumaton `resolved_config` sallii kyseisen muutostyypin ja kaikki pakolliset deterministiset tarkistukset onnistuvat. Ylläpito ei voi itse laajentaa sallittujen muutosten joukkoa tai nostaa toimintatasoaan. Ehdotuksen tai PR:n sisällön muuttuminen hyväksynnän jälkeen edellyttää uutta hyväksyntää. Muutoksen toteutus ja sen jälkeinen varmennus kirjataan erikseen. Ensimmäisessä versiossa ihmishyväksyntä on toimintatapa, ei GitHubin teknisesti pakottama suojaus. Pull Requestia voidaan käyttää katselmointiin ja hyväksynnän kirjaamiseen, mutta PR:n käyttöä, hyväksyntää tai pakollisten tarkistusten porttia ei teknisesti pakoteta eikä haarasuojausta oteta käyttöön. Hyväksyntä sidotaan silti täsmälliseen muutossisältöön ja revisioon. Codexin toimintatapaan kuuluu, ettei se itse hyväksy omaa ihmishyväksyntää edellyttävää ehdotustaan. Codexin GitHub-identiteetin erillinen tarkistus ei kuulu ensimmäiseen versioon.

**Yhteinen tapahtumahistoria.** Kaikkien yhteisten ja tehtäväluokkakohtaisten tapahtumien nimet, merkitykset ja soveltuvuus määritellään yksinomaan toteutussuunnitelman kohdan 2.6.12 kanonisessa tapahtumaluettelossa. Tämä kohta ei ylläpidä erillistä tapahtumanimien luetteloa. Ylläpidon hyväksyntä- ja muutostapahtumat viittaavat tarvittaessa `proposal_id`-tunnisteeseen ja täsmälliseen hyväksyttyyn tai toteutettuun revisioon. Historia on append-only.

**Vastaanoton validointi.** Molemmille tehtäväluokille tarkistetaan yhteiset tunnisteet, revisiot, viittausten eheys, toimituksen eheys, tietoluokat ja pakolliset deterministiset tarkistukset. Seurantatehtävälle tehdään lisäksi lähde-, havainto-, laadunvarmistus- ja RSS-tarkistukset. Ylläpitotehtävälle tehdään ylläpitotuloksen, ehdotusten, hyväksyntäviitteiden, muutosten, oikeusrajojen ja tehtävätyypin pakollisten tarkistusten validointi. Ylläpitotehtävältä ei vaadita RSS-itemiä tai raportin HTML-sisältöä. Puuttuva, epäonnistunut tai aikakatkaistu pakollinen deterministinen tarkistus estää pysyvän muutoksen; tarkistusta tai sen vaatimuksia ei saa ohittaa tai alentaa.


## 5. RSS-julkaiseminen yhtenä julkaisumuotona

- Jokainen aihe julkaisee omaan RSS-syötteeseensä; aiheita ei sekoiteta samaan syötteeseen.
- RSS-itemin toimitustiedosto sisältää vain yhden `<item>`-elementin; tuottaja ei muodosta eikä palauta kokonaista RSS-syötettä.
- RSS-item sisältää koko raportin.
- Itemissä ei käytetä `<link>`-elementtiä eikä tätä sääntöä voi muuttaa aihe- tai tehtäväkohtaisella asetuksella.
- Lähteet linkitetään raportin HTML-sisällössä lähteistettävän tiedon yhteydessä ja/tai raportin lopun lähdeluettelossa.
- Itemillä on yksilöllinen `<guid>`, joka toimii tunnisteena eikä raporttisivun linkkinä.
- Raportti on suomenkielinen ja sisältää aina seurannan aikavälin. Merkittävät aikavälin ulkopuoliset täydennykset esitetään erillään varsinaisesta seurannasta ja niiden todellinen ajankohta ilmoitetaan.
- Lähteiden luotettavuus ja olennaiset epävarmuudet ilmaistaan aihekohtaisen raporttipohjan mukaisesti.
- Tuottaja toimittaa enintään yhden uuden itemin yhtä raportoitavaa ajoa kohti.
- Vastaanottava julkaisukerros validoi itemin ja lisää sen oikean aiheen syötteeseen.
- Tuottaja ei muodosta eikä palauta koko RSS-syötettä.
- Aiemmin julkaistujen itemien sisältöä, GUID-tunnisteita tai järjestystä ei muuteta.
- Raporttituottaja lukee aiemmat raportit ennen uuden raportin muodostamista ja vertaa uusia havaintoja niihin. Raportointijakson `from`- ja `to`-arvot rajaavat normaalin uuden uutisoinnin tarkastelujakson, mutta `from` ei ole tapahtumien ehdoton ikäraja: myös jaksoa vanhempi tapahtuma voidaan raportoida, jos sitä ei ole aiemmissa raporteissa käsitelty. Tällainen aiempi tapahtuma erotetaan raportissa varsinaisen seurantajakson uutisista, sen todellinen tapahtuma-aika ilmoitetaan ja mukaan ottamisen peruste kuvataan. Aiemmin raportoidusta tapahtumasta voidaan julkaista uusi tieto, jos siihen on tullut olennainen, tilannekuvaa muuttava päivitys tai korjaus. Muuttumatonta, jo raportoitua asiaa ei toisteta. Tapahtuman alkuperäinen ajankohta ja uuden tiedon julkaisu- tai havaintoajankohta pidetään erillään.
- Olennainen täydennys tai korjaus julkaistaan uutena erillisenä iteminä, jossa kerrotaan avoimesti korjauksen tai täydennyksen luonne ja viitataan alkuperäiseen julkaisuun.
- Jokaisella korjauspäivityksellä on oma GUID; alkuperäinen item säilyy muuttumattomana.
- RSS/XML validoidaan jokaisen julkaisun yhteydessä.
- Julkaisu ja ajotietojen tallennus toteutetaan niin, ettei virheellinen tai puoliksi tallennettu julkaisu näy onnistuneena.

Jos ajo onnistuu mutta uutta raportoitavaa ei löydy, ajotiedot tallennetaan ja Valvomo näyttää onnistuneen ajon ilman uutta RSS-julkaisua. Keinotekoisia ”ei uutisia” -RSS-itemeitä ei luoda.

### 5.1 Raportin HTML-perusrakenne

Jokainen raportti esitetään yhden `<article>`-elementin sisällä. Raportin yhteinen perusrakenne sisältää:

- yhden `<h1>`-elementin raportin otsikolle;
- raportin seuranta-aikavälin selkokielisen esityksen raportin alussa;
- raportin varsinaisen sisällön loogisesti jäsenneltyinä `<section>`-osioina;
- lähteiden esittämisen joko havaintojen yhteydessä, erillisessä lähdeosiossa tai näiden yhdistelmänä.

Rakenne on yhteinen looginen malli, ei vaatimus täsmälleen tietystä määrästä `<section>`-elementtejä tai kaikille aiheille samasta osiojaosta. Erillinen raportin lopun lähdeluettelo ei ole pakollinen, mutta jokaisen raportoitavan väitteen lähteet on esitettävä niin, että niiden yhteys havaintoon on tunnistettavissa.

Otsikkohierarkiassa käytetään yhtä `<h1>`-otsikkoa. Pääosiot merkitään `<h2>`-otsikoilla ja niiden alaosiot tarvittaessa tasoilla `<h3>`–`<h6>`. Otsikkotasoja ei hypitä ilman rakenteellista perustetta, eikä tasoa valita visuaalisen ulkoasun perusteella. RSS-itemin `<title>` ja HTML-raportin `<h1>` saavat olla samat, mutta niiden ei tarvitse olla teknisesti identtiset: RSS-otsikko voi olla lyhyempi ja HTML-otsikko kuvailevampi.

Seurannan aikaväli ilmoitetaan jokaisessa raportissa yksiselitteisesti raportin alussa. Päivämäärät esitetään lukijalle ymmärrettävästi. Aikavälin alku- ja loppuhetki voidaan merkitä koneellisesti luettavilla `<time datetime="...">`-elementeillä silloin, kun tarkat ajanhetket ovat tiedossa. Raporttiin ei lisätä sisäisiä tunnisteita tai ajotietoja, elleivät ne ole lukijan kannalta tarpeellisia.

Raportin varsinainen seuranta käsittelee tehtäväpyynnön mukaista aikaväliä. Raporttiin saa lisäksi sisällyttää erillisenä, selvästi nimettynä täydennysosiona merkittäviä uutisia tai havaintoja tämän aikavälin ulkopuolelta, myös edelliseltä seurantajaksolta, jos ne ovat aiemmasta raportista jääneet olennaisesti puuttumaan. Täydennyksiä ei käytetä tavalliseen uutisten jälkikäteiseen kierrättämiseen tai raportin täyttämiseen, vaan niiden on oltava aiheen kannalta merkittäviä ja lukijalle aidosti hyödyllisiä. Täydennysosiossa ilmoitetaan uutisen tai tapahtuman todellinen ajankohta tai ajanjakso, ja tehdään selväksi, että kyse on aiemman tai muuten seurantajakson ulkopuolisen tiedon täydentämisestä. Jos täydennys liittyy aiempaan raporttiin, siihen viitataan mahdollisuuksien mukaan. Täydennys ei muuta raportin varsinaista seuranta-aikaväliä eikä anna ymmärtää, että uutinen olisi tapahtunut nykyisellä seurantajaksolla. Aiemmin julkaistua raporttia ei muuteta; olennainen täydennys julkaistaan uuden raportin osana tai erillisenä korjaus-/täydennysiteminä julkaisusääntöjen mukaisesti.

Lähdelinkkien tekstin tulee kuvata ymmärrettävästi linkin kohdetta myös asiayhteydestä erotettuna. Lähteen ja sitä tukevan havainnon välinen yhteys on voitava tunnistaa. Samaa lähdettä ei tarvitse linkittää kahteen kertaan, jos yhteys on muuten yksiselitteinen.

Raportin saavutettavuuden perustana ovat johdonmukainen otsikkohierarkia, ymmärrettävät kappaleet ja osiot, oikeat listaelementit, kuvaavat linkkitekstit sekä sisältörakenteen ymmärrettävyys ilman visuaalista muotoilua. Päivämäärien koneellista luettavuutta tuetaan `<time>`-elementillä silloin, kun se on käytössä. WCAG 2.2 AAA on tavoitetaso, mutta vaatimustenmukaisuutta ei väitetä ilman asianmukaista testausta.

Yhteinen perusrakenne ei pakota eri seurantatyyppejä samanlaiseen sisältöön. Uutisseuranta voi ryhmitellä havainnot aiheittain, tapahtumaseuranta tuleviin ja menneisiin tapahtumiin, elokuvaseuranta elokuvittain ja henkilöseuranta henkilöittäin tai tapahtumatyypeittäin. Sisältöosioiden nimet, määrä ja järjestys voivat vaihdella; yhteisiä ovat raportin perusrakenne, seuranta-aikavälin ilmoittaminen, otsikkohierarkia, lähteiden jäljitettävä esittäminen sekä mahdollisten aikavälin ulkopuolisten täydennysten selkeä erottaminen varsinaisesta seurannasta.

### 5.2 Muut julkaisumuodot ja yleinen julkaisumalli

RSS on ensimmäisen version yksi julkaisukanava, ei kaikkien tehtävien pakollinen tulos. Yleinen julkaisumalli käsittelee julkaisua itsenäisenä, ajon tulokseen sidottuna kokonaisuutena, jolla on tunniste, muoto, sisältö tai validoitu artefaktiviittaus sekä alkuperäisen ajon ja aineiston jäljitettävyys. Yksi suoritus voi tuottaa useita julkaisuja eri muodoissa tai onnistua ilman julkaisemista.

Rakenteinen tulosaineisto ei ole julkaisumuoto. JSON-aineisto voi toimia validointia ja jatkokäsittelyä varten, kun taas HTML voi olla luettava julkaisu ja RSS valittujen sisältöjen jakelusovitin. V1:n toteutuksessa on osoitettava RSS:stä riippumaton julkaisu vähintään itsenäisellä HTML-julkaisulla. Julkaisuhistoria säilytetään muuttumattomana myös RSS:n ulkopuolella.

### 5.3 Nykyisen RSS-toteutuksen rajaus

RSS-kohtaiset vaatimukset, kuten itemin rakenne, GUID, syötepolku ja korjauspäivitys, koskevat vain RSS-adapteria. Ne eivät määrittele yleistä aineisto- tai julkaisusopimusta eivätkä rajoita Lukijaa RSS:ään. Lukija tukee Aiheseuraimen tuottamia ja lukemiseen tarkoitettuja tiedostomuotoja formaattikohtaisilla lukijoilla; vähintään RSS, itsenäinen HTML ja erikseen julkiseksi lukuaineistoksi määritelty JSON kuuluvat suunniteltuun formaattitukeen.

## 6. Valvomon tietotarpeet

Valvomon ensimmäisen version näkymät on kuvattu luvussa 3. Valvomon tietomallin tulee tukea näitä näkymiä yhdestä kanonisesta ajohistoriasta.

- Valvomo erottaa ajon onnistumisen, raportin syntymisen ja RSS-julkaisun onnistumisen toisistaan.
- Puuttuva tieto esitetään tuntemattomana, ei onnistumisena tai epäonnistumisena.
- Valvomo erottaa tuottajan ilmoittaman tulostilan vastaanottajan muodostamasta ajon lopputilasta ja käsittelytapahtumista. Näkymä ilmaisee, mistä tiedot ovat peräisin; jos tuottajan toimitusta ei ole, tuottajan tulostila esitetään puuttuvana/tuntemattomana eikä vastaanottajan `failed`-merkintää näytetä tuottajan tuloksena.
- Myöhäisen toimituksen käsittely esitetään aikajärjestyksessä säilyvinä tapahtumina. Valvomo näyttää erikseen määräajan ylityksen, myöhäisen vastaanoton, validoinnin, hyväksynnän tai hylkäyksen sekä mahdollisen julkaisun. Myöhempi tapahtuma ei peitä aiempaa tapahtumaa eikä muuta sen merkitystä.
- Vastaanottajan muodostama ajotietue ilman tuottajan toimitusta näkyy ajohistoriassa normaalina ajona, jonka tuottajan tulos puuttuu ja jonka vastaanottajan todentama lopputila ja syy näytetään erikseen.
- Vanhentunutta tilaa ei esitetä ajantasaisena.
- Käynnissä-tila näytetään vain, jos ajosta on tuore ja todennettava käynnissä-merkintä.
- Osittainen lähdetarkistus ei muutu täydelliseksi vain siksi, että ajo tuotti raportin.
- Prosenttilukuja ei näytetä ilman luotettavaa nimittäjää.
- Historiatietoja ei korvata viimeisimmän ajon tilannekuvalla.
- Lähdekattavuus, raportin tila ja julkaisun tila näytetään ajon yhteydessä; erillisiä analytiikkanäkymiä ei vaadita ensimmäisessä versiossa.
- Valvomo tarjoaa lisäksi lähdekohtaisen tilastonäkymän tai vastaavan suodatettavan yhteenvedon, josta näkee lähteiden avausyritysten määrät, onnistumiset, epäonnistumiset, onnistumisasteen, viimeisimmät tulokset ja kehityksen tarkastelujaksolla.
- Tilastoissa erotetaan lähteen avaamisen onnistuminen siitä, löytyikö lähteestä käyttökelpoista tai raportoitavaa sisältöä. Avaamatta jääneitä lähteitä ei lasketa epäonnistuneiksi avausyrityksiksi.
- Valvomo voi nostaa toistuvasti epäonnistuvia lähteitä tarkistettaviksi ja näyttää tilastojen perusteella ehdotuksen lähteen käytöstä poistamisesta. Lähdettä ei poisteta tai poisteta käytöstä automaattisesti pelkän tilaston perusteella; tilapäiset häiriöt, käyttörajoitukset ja pienet otokset huomioidaan, ja käytöstä poistaminen tehdään lähderekisterin hallittuna muutoksena. Toistuvan epäonnistumisen alustava nostokriteeri on vähintään viisi avausyritystä vähintään kolmessa eri ajossa ja alle 50 prosentin onnistumisaste viimeisten 30 päivän aikana. Viimeisimmät peräkkäiset epäonnistumiset voidaan näyttää erillisenä huomiona. Raja-arvot ovat määrityksiä, eivät kovakoodattuja päätöksiä; nostaminen tarkoittaa vain ylläpitäjän arviointipyyntöä.

## 7. Hallinta-, tallennus- ja julkaisuvastuut

Aiheseurain hallitsee yhteisiä ja aihekohtaisia määrityksiä, lähderekistereitä, raporttipohjia, skeemoja, validointia ja RSS-julkaisun sääntöjä. GitHub voi toimia määritysten ja julkaistujen RSS-syötteiden hallintapaikkana.

Ajohistorialle valitaan toteutussuunnittelussa yksi kanoninen tallennusratkaisu. Ensisijainen tavoite on käyttää yksinkertaisinta turvallista ratkaisua, joka täyttää historian, käyttöoikeuksien, tietosuojan ja kirjoitusmäärien tarpeet. Erillistä tietokantaa tai muuta tallennuspalvelua ei vaadita ilman osoitettua tarvetta. Nykytilan yhteenveto voidaan muodostaa historiasta; erillinen yhteenvetotieto on sallittu vain, jos sen johdonmukaisuus voidaan varmistaa.

Vastaanottavan järjestelmän tehtävät ovat:

- lukea yhteiset ja aihekohtaiset määritykset;
- luoda ajotietue ja `run_id`;
- vastaanottaa ja validoida tuottajan tulos;
- tallentaa ajon ja käsittelyn tilat;
- estää saman ajon tai RSS-itemin kaksoiskäsittely;
- julkaista hyväksytty item oikeaan RSS-syötteeseen;
- säilyttää aiemmat julkaisut muuttumattomina;
- tarjota Valvomolle luettavat, rakenteiset ja turvalliset tiedot.

Vastaanottavan järjestelmän validointi on julkaisun portinvartija. Minkään tuottajan sisältöä ei julkaista vain siksi, että se näyttää valmiilta.

### 7.1 Jaettava ohjelmisto ja instanssikohtainen käyttö

- Yhteisen ohjelmiston tulee olla julkaistavissa ja jaettavissa erillään yksittäisen käyttöönoton tiedoista.
- Kaikkien instanssirepositoriossa tarvittavien GitHub Actions -työnkulkujen ja muun suoritettavan tai ylläpidettävän ohjelmistokoodin on oltava saatavilla yhteisestä ohjelmistorepositoriosta. Ohjelmistorepo on jaettavan lähdekoodin ja versioidun jakelun ensisijainen lähde.
- Instanssin Actions-työnkulut voivat kutsua ohjelmistorepon uudelleenkäytettäviä työnkulkuja tai ladata tarvittavan koodin ohjelmistoreposta. Käytetty ohjelmistoversio on lukittava muuttumattomaan commit-tunnisteeseen tai vastaavaan muuttumattomaan julkaisutunnisteeseen; liikkuvaa haaraa ei käytetä suorituksen ohjelmistoversion yksilöintiin. Ohjelmistorepon uusi julkaisu ei päivitä instanssia automaattisesti. Koodin lataamiseen annetaan vain tarvittava lukuoikeus.
- Ohjelmistorepon mukana on toimitettava täsmälliset asennus-, käyttöönotto-, päivitys- ja palautusohjeet, joiden avulla instanssin käynnistystyönkulut liitetään yhteiseen toteutukseen, ohjelmistoversio lukitaan ja päivitetään sekä aiempaan tunnettuun versioon palataan. Ohjeiden on yksilöitävä yhteensopivat ohjelmisto- ja instanssiversiot sekä tarvittavat asetukset ja käyttöoikeudet. Instanssirepoon ei ylläpidetä dokumentoimattomia kopioita yhteisestä ohjelmistosta.
- Yhden instanssin omat aiheet, seurantatehtävät, määritykset, profiilit, lähderekisterit, ajohistoria, RSS-syötteet, HTML-julkaisut ja muut tiedostomuotoiset julkaisut sekä käyttöönoton tiedot kuuluvat instanssille. Niitä ei käsitellä jaettavan ohjelmiston lähdekoodina tai ohjelmistoversion sisältönä.
- Ohjelmiston tulee pystyä lukemaan ja käsittelemään instanssin tietoja määritellyn rajapinnan ja tietosopimusten kautta. Se ei saa olettaa, että ohjelmistokoodi ja instanssin tiedot sijaitsevat samassa Git-repositoriossa tai määrätyissä suhteellisissa tiedostopoluissa.
- Tehtävän ja sen tuloksen jäljitettävyyden tulee erottaa käytetty ohjelmistorevisio ja instanssidatan revisio toisistaan. Ohjelmistorevisio yksilöi tehtävän käsittelyssä käytetyn ohjelmistokoodin, yhteiset skeemat ja ohjelmiston yleiset ohjeet; instanssidatan revisio yksilöi käytetyt aiheet, tehtävät, profiilit, lähderekisterit, instanssikohtaiset ohjeet sekä RSS-historian lähtötilan.
- Tiedostoviittauksen tulee yksilöidä myös tietolähteen repositorio tai muu sovittu tietovarasto. Pelkkä repositoriojuureen suhteutettu polku ei riitä, jos tehtävässä käytetään sekä ohjelmisto- että instanssirepon tiedostoja.
- Ohjelmisto- ja instanssirevision sekä tiedostoviittausten avulla on voitava yksiselitteisesti selvittää, mistä repositoriosta ja mistä muuttumattomasta revisiosta kukin tehtävän käsittelyssä käytetty tiedosto luettiin.
- Instanssin on voitava käyttää nimenomaisesti valittua ja jäljitettävää ohjelmistoversiota.
- Ohjelmistoversion julkaisu ei saa itsessään muuttaa instanssin käytössä olevaa versiota. Version päivittäminen edellyttää instanssin ylläpitäjän hallitsemaa muutosta.
- Ensimmäisen version ei tarvitse tarjota keskitettyä monen instanssin palvelua tai monivuokraaja-arkkitehtuuria. Vaatimukset koskevat ohjelmiston ja yhden instanssin välistä selkeää erottelua.
- Julkisen ohjelmiston jakelu ei tarkoita, että jokaisen instanssin tietojen pitäisi olla julkisia. Instanssin tietojen näkyvyys ja käyttöoikeudet ratkaistaan niiden sisältöä ja käyttötarkoitusta vastaavasti.
- Valvomo ja Lukija ovat instanssikohtaisia palvelunäkymiä. Niiden yhteinen käyttöliittymäkoodi kuuluu jaettavaan ohjelmistoon, mutta käyttöliittymät näyttävät vain kyseisen instanssin tietoja ja asetuksia.
- Ensimmäisessä versiossa sekä Valvomo että Lukija voivat olla julkisia. Valvomoon ei toteuteta kirjautumista tai käyttöoikeusjärjestelmää.
- Julkisen Valvomon tietolähteisiin, rajapintoihin ja näkymiin ei saa päätyä salaisuuksia, käyttöoikeustunnuksia, yksityisiä tietoja tai muuta luottamuksellista sisältöä. Julkisuuteen soveltumattomia tietoja ei saa tehdä turvallisiksi pelkästään piilottamalla niitä käyttöliittymässä.
- Jos myöhempi käyttötarve edellyttää luottamuksellisen tiedon käsittelyä, tietojen erottelu ja tarvittava käyttöoikeusratkaisu suunnitellaan erikseen; se ei kuulu ensimmäisen version toteutukseen.

### 7.2 Ensimmäisen version toimituskanava ja luottamusraja

Ensimmäisessä versiossa raportintuottajana toimii ChatGPT:n ajastettu tehtävä. Se toimittaa valmiin toimituspaketin GitHubiin nykyisen Codex Connector -yhteyden kautta ilman erillistä raportintuottajan GitHub Appia. Normaalin tehtävätoimituksen sovittu kohde on `inbox`, mutta ensimmäisessä versiossa tätä haararajaa ei pakoteta GitHubin haarasuojauksella tai erillisellä teknisellä käyttöoikeusrajalla. Kehitysvaiheessa käyttäjän erikseen valtuuttamat ylläpitomuutokset voivat kohdistua kaikkiin haaroihin. Normaalin toimitussopimuksen mukaan raportintuottaja ei muuta julkaistuja RSS-tiedostoja eikä käsittele arkisto- tai julkaisusisältöä; vastaanottaja käsittelee toimituksen, arkistoi sen ja julkaisee hyväksytyn RSS-sisällön. Erillinen GitHub App ja teknisesti rajattu tuotantotuottajan identiteetti kuuluvat mahdolliseen myöhempään versioon, eivät ensimmäisen version vaatimuksiin. Kehitysvaiheen ylläpitomuutokset erotetaan tavallisista tehtävätoimituksista ja varsinaisista ajotapahtumista; ajohistorian append-only-periaate on sovelluksen käsittelysääntö, ei haarasuojauksella taattu ominaisuus. Toimituspaketin polku on `deliveries/{run_id}/{delivery_id}/`, ja paketti sisältää vähintään tulostilan edellyttämät tiedostot, kuten `metadata.json` ja tarvittaessa `item.xml`. Vastaanottohaaran nykyisessä puussa säilytetään vain käsittelemättömät toimitukset. Käsitellyt toimitukset arkistoidaan haaraan `arkisto`, joka sisältää alkuperäiset toimituspaketit, hyväksytyt ja hylätyt päätökset, kanoniset ajotietueet sekä tapahtumahistorian välituloksineen ja virhetietoineen. Arkistointi ja sen takaisinluvun varmennus tehdään ennen inbox-toimituksen poistamista. Valvomo lukee toimitusten ja käsittelyjen historiatiedot arkistosta. `main`-haaraan viedään tavallisista toimituksista vain hyväksytyt RSS-itemit ja syötetiedostot.

Codex Connector on ChatGPT:n ja GitHubin välinen yhteys, ei instanssirepoon asennettava GitHub App. Käytännön toimitustesti osoitti, että ajastettu ChatGPT-tehtävä pystyi luomaan testitiedoston instanssirepositorion erilliseen haaraan Codex Connectorin kautta. Testi ei kuitenkaan osoita, että Codex Connectorin käyttöoikeudet voitaisiin teknisesti rajata vain yksittäiseen haaraan.

Ensimmäisessä versiossa samaa nykyistä Codex Connector -yhteyttä käytetään raportintuottajan toimituksiin; erillistä GitHub App -identiteettiä tai haarakohtaista teknistä oikeusrajaa ei luoda. Yhteyden käyttöoikeudet voivat mahdollistaa kirjoittamisen useisiin haaroihin, ja tämä otetaan huomioon kehityskäytännöissä: normaali tehtävätoimitus kohdistetaan `inbox`-haaraan, mutta käyttäjän erikseen valtuuttama kehitystyö voi kohdistua muihin haaroihin. Ensimmäisen version käyttö ei perustu siihen, että Codex Connectorin oikeudet voitaisiin teknisesti rajata vain yhteen haaraan. Mahdollisen myöhemmän version erillinen GitHub App ja teknisesti rajatut kirjoitusoikeudet arvioidaan erikseen.

Ensimmäisessä versiossa vastaanottajan käsittelyoikeudet erotetaan raportintuottajan nykyisestä Codex Connector -yhteydestä GitHub Actionsin työnkulku- ja `GITHUB_TOKEN`-kohtaisesti rajatuilla oikeuksilla. Myöhempien versioiden App-mallissa vastaanottajan tunnistautuminen erotetaan tuottajan Appista. Ensisijaisesti selvitetään, riittävätkö Actionsin rajatut oikeudet arkistointiin ja julkaisuun. Jos ne eivät riitä, vaihtoehtona on vastaanottajan oma GitHub App. Vastaanottajalle annetaan vain sen tarvitsemat oikeudet `arkisto`- ja `main`-haaroihin; se ei saa muuttaa suojaussääntöjä.

GitHub rulesetit, haarojen poistamisen ja force pushin estot sekä haarakohtaiset identiteettirajat eivät kuulu ensimmäiseen versioon. Ensimmäisessä versiossa `main`-julkaisu edellyttää onnistuneita julkaisuvalidointeja työnkulun omien sääntöjen mukaisesti. `arkisto`-haaran append-only-periaatetta valvotaan sovelluksen ja automaattisten eheystarkistusten avulla; ilman haarasuojausta sitä ei kuitenkaan voida taata GitHubin käyttöoikeuksilla. Mahdollisessa myöhemmässä versiossa ruleseteillä voidaan rajata haarapäivityksiä ja suojata arkistoa.

Käyttöönotossa testataan normaalin toimituksen kulku `inbox`-haaraan, vastaanottajan validointi ja käsittely, arkistointi, takaisinluvun varmennus sekä hyväksytyn RSS-sisällön julkaisu. Lisäksi testataan, että pakolliset validoinnit estävät virheellisen sisällön julkaisemisen. Testit eivät ole haarasuojauksen tai teknisesti pakotettujen kirjoitusoikeusrajojen varmennusta; tällaisia rajoja ei ensimmäisessä versiossa ole. Erillisen tuottaja-Appin ja vahvemman käyttöoikeuserottelun arviointi jää mahdolliseen myöhempään versioon.

Toimitus ja julkaisu ovat eri vaiheita. Vastaanottohaaraan tehty push tarkoittaa vain toimituksen siirtymistä GitHubiin, ei sen validointia, hyväksymistä tai julkaisemista. Vastaanottohaaraan tehty muutos käynnistää GitHub Actions -käsittelyn, joka kirjaa vastaanoton, validoi toimituspaketin ja kirjaa käsittelyn tuloksen vastaanottajan ajotietoihin ja työnkulun tulokseen. Vain validoitu ja hyväksytty sisältö siirretään erikseen `main`-haaraan. Virheellinen toimitus ei muuta julkaistuja RSS-syötteitä.

Vastaanottaja tarkistaa vähintään, että toimitus kuuluu olemassa olevaan tehtävään, sen `run_id`- ja `delivery_id`-tunnisteet ovat johdonmukaiset, toimituspaketin rakenne ja sisältö täyttävät tehtävätyypin vaatimukset ja toimitus on eheä. Vastaanottaja muodostaa oman käsittely-yrityksen `attempt_id`-tunnisteen, laskee toimitussisällön SHA-256-tiivisteen ja säilyttää vastaanotetun alkuperäisen paketin. Kaksois- ja ristiriitatilanteissa noudatetaan kohdassa 8.2 määriteltyjä sääntöjä.

Erillistä HTTPS-vastaanottopalvelua tai käyttäjäkohtaista tunnistamista ei toteuteta ensimmäisessä versiossa. Codex Connectorin käyttöoikeus perustuu ChatGPT-yhteyteen ja sen GitHubiin myönnettyihin oikeuksiin; se ei yksin tuota toimitukseen luotettavaa tietoa siitä, kuka ihminen käynnisti yksittäisen ajastetun tehtävän. Erillinen lähettäjän tunnistaminen, rajatummat käyttöoikeusrajat ja vaihtoehtoiset toimituskanavat voidaan arvioida myöhemmissä versioissa.

### 7.2.1 Julkinen instanssirepositorio ja vastaanoton käyttöoikeudet

Ensimmäisen vaiheen instanssirepositorio `mikknikk/aiheseuranta` on julkinen. Sen RSS-syötteet julkaistaan GitHub Pagesin kautta. Julkisuus koskee koko repositoriota ja sen Git-historiaa, myös vastaanottohaaraa: kaikki sinne toimitettava aineisto käsitellään julkisena. Repositorioon, toimituspaketteihin, ajohistoriaan tai työnkulkujen tuottamiin julkisiin tiedostoihin ei saa sisällyttää salasanoja, API-avaimia, käyttöoikeustunnisteita, yksityisiä tietoja tai muuta luottamuksellista sisältöä. Ennaltaehkäisy tarkoittaa, ettei tällaista aineistoa toimiteta julkiseen repositorioon lainkaan. GitHub Actions -tarkistus voi havaita julkiseen repositorioon jo saapuneen löydöksen ja estää sen etenemisen GitHub Pages -julkaisuun, mutta se ei voi estää commitin tai muun repositoriosisällön tulemista julkiseksi ennen tarkistuksen suorittamista. Tarkistus ei siis ole julkistumisen estävä ennakkovalvonta.

Vastaanotto ja julkaisu pidetään erillään. ChatGPT:n ajastettu tehtävä toimittaa normaalit paketit nykyisen Codex Connector -yhteyden kautta haaraan `inbox` ilman erillistä GitHub Appia. Tätä toimituskohdetta ei teknisesti pakoteta haarasuojauksella. Vastaanotetut paketit tallennetaan hakemistoon `deliveries/{run_id}/{delivery_id}/`. Hyväksytyt ja julkaistavat tiedot tallennetaan erikseen julkaisuhaaraan `main`. GitHub Actions käsittelee vastaanottohaaran toimitukset, validoi ne ja siirtää vain hyväksytyn sisällön julkaisuun. Vastaanottohaaraan tehty push ei itsessään hyväksy eikä julkaise toimitusta.

Vastaanottohaaraan jäävät vain käsittelemättömät toimituspaketit. Käsittelyn valmistuttua vastaanottaja siirtää alkuperäisen paketin, hyväksymis- tai hylkäyspäätöksen sekä kaikki käsittelyn välitulokset, validointihavainnot, virheet ja uudelleenyritysten tapahtumat `arkisto`-haaraan. Arkistointi varmennetaan lukemalla tiedot takaisin ennen inbox-toimituksen poistamista; epäonnistunut tai varmentamaton arkistointi jättää toimituksen inboxiin. Valvomo lukee myös hylättyjen toimitusten tilat, validointitulokset ja virhetiedot arkistohaarasta. Sisäistä arkistoaineistoa ei julkaista Pages-sivustolla.

Mahdollisessa myöhemmässä versiossa erillisen GitHub Appin repositoriotason oikeudet eivät itsessään rajaudu yksittäiseen haaraan, joten sen kirjoitusoikeus voidaan rajata `inbox`-haaraan rulesetillä. Samassa yhteydessä arvioidaan vastaanottajan tunnistautuminen ja Actionsin `GITHUB_TOKEN`-oikeuksien riittävyys sekä tarvittaessa vastaanottajan oma App. Nämä ovat myöhemmän version suunnitteluperiaatteita eivätkä ensimmäisen version toteutus- tai käyttöönottovaatimuksia.

Instanssirepositorion julkisuus ja Pages-julkaisu eivät muuta yhteisen ohjelmistorepositorion ja instanssirepositorion erillistä vastuunjakoa. Julkinen instanssirepo on ensimmäisen käyttöönoton ratkaisu; luottamuksellisen aineiston käsittely tai yksityinen instanssi edellyttää myöhempää erillistä suunnittelua.



### 7.2.2 Kehitysversion haarojen ja tarkistusten käytännöt

Ensimmäinen versio pysyy kehitysvaiheessa koko elinkaarensa ajan, eikä sitä oteta vakavaan tuotantokäyttöön. Haarasuojausta ei oteta käyttöön ensimmäisessä versiossa, vaikka GitHub-yhteys tai käyttöoikeudet sen mahdollistaisivat. Suorat kehitysvaiheen kirjoitukset sallitaan käyttäjän valtuutuksella. Pull Request -menettelyä voidaan käyttää vapaaehtoisesti katselmointiin ja ihmisen hyväksyntään, mutta GitHub ei teknisesti pakota PR-hyväksyntää tai pakollisia tarkistuksia haarasäännöillä.

Haarasuojauksen puuttuminen ei poista automaattisia testejä, dokumentaation laaduntarkistuksia, tietoturvatarkistuksia tai julkaisukohtaisia validointeja. Soveltuvat tarkistukset suoritetaan normaalisti, niiden todelliset tulokset kirjataan, eikä epäonnistunutta tai tekemättä jäänyttä pakollista tarkistusta saa merkitä onnistuneeksi. Jos tarkistus on määritelty julkaisun turvallisuuden tai sisällön oikeellisuuden kannalta pakolliseksi, sen epäonnistuminen estää kyseisen julkaisutoimenpiteen myös kehitysvaiheessa.

Raportintuottajan ja vastaanottajan vastuunjako, arkiston append-only-periaate sekä toimituksen validointi ovat tavoitearkkitehtuurin tietojen käsittelysääntöjä. Ne eivät tarkoita, että ensimmäiseen versioon toteutetaan vakavan tuotantokäytön ympäristö tai haarasuojaus. GitHubin haarasuojausta ja vahvempia käyttöoikeusrajoja voidaan arvioida myöhemmässä versiossa vain, jos järjestelmän käyttötarkoitus muuttuu ja tällaiselle suojaukselle syntyy erillinen tarve.

### 7.2.3 Instanssirepositorion RSS-syötteet ja Pages-julkaisun lähde

RSS-syötteen identiteetti ja nimeäminen säilyvät aiheen ja tehtävätyypin yhdistelmän mukaisina. Jokaisella aihe–tehtävätyyppi-parilla on yksi erillinen RSS-tiedosto muodossa `feeds/{topic_id}/{task_type_id}.xml`; saman aiheen eri tehtävätyypit eivät päädy samaan syötteeseen. `tracking_id` ei muuta syötteen nimeä tai polkua. Jos samalla aiheella ja tehtävätyypillä on useita eri `tracking_id`-tunnisteisia seurattavia yhdistelmiä, niiden hyväksytyt RSS-itemit julkaistaan samaan yhteiseen syötteeseen. Yhdistelmät pysyvät erillisinä määritys-, ajoitus- ja Valvomo-kohteina, mutta Lukija kokoaa niiden RSS-julkaisut saman aihe–tehtävätyyppi-syötteen alle. Esimerkiksi intialaisen elokuvan uutiset ja näytösseuranta ovat eri tehtävätyyppejä ja saavat eri syötetiedostot. Syöteluettelo muodostetaan instanssin määrityksistä tai niitä vastaavasta indeksistä, eikä aiheita tai syötteitä kovakoodata yhteiseen käyttöliittymään.

GitHub Pages -sivustoa ei julkaista suoraan instanssirepositorion raakasisällöstä. Erillinen rakennusvaihe muodostaa julkaisuartifactin vain hyväksytystä ja julkaistavaksi tarkoitetusta sisällöstä. Raaka toimituspaketti, vastaanottoaineisto ja sisäinen ajohistoria eivät päädy Pages-artifactiin vahingossa. Julkaistavan artifactin sisältö tarkistetaan ennen Pages-julkaisua.

Pages-julkaisu käynnistyy automaattisesti julkaistavan `main`-sisällön muutoksista tai manuaalisesti. Molemmat käynnistystavat käyttävät samoja tarkistuksia. Rakennus sidotaan yksilöityyn commit-revisioon ja kopioi vain eksplisiittisesti sallittuja julkisia tiedostoja puhtaaseen artifactiin; koko repositoriota ei julkaista. Pakolliset tarkistukset kattavat lähderevision, artifactin sallitun sisällön, RSS/XML-rakenteen ja GUIDien yksilöllisyyden, indeksien ja tiedostoviittausten eheyden sekä muut julkaisukohtaiset validoinnit. Jos yksikin pakollinen tarkistus epäonnistuu, julkaisu estetään ja viimeisin onnistunut Pages-versio säilyy.

Pages-julkaisut suoritetaan sarjallisesti. Vanhempaan lähdecommit-revisioon perustuva julkaisu ei saa korvata uudempaa julkaistavaa tilaa. Julkaisun jälkeen tarkistetaan julkisen Pages-sivuston ja RSS-sisällön saatavuus ja vastaavuus hyväksyttyyn sisältöön. Virheellinen julkaisu palautetaan uutena korjaavana commitina normaalin rakennus-, validointi- ja julkaisuketjun kautta; force pushia tai aiemmin julkaistujen RSS-itemien jälkikäteistä muuttamista ei käytetä.

`arkisto` sisältää käsiteltyjen toimitusten alkuperäispaketit, hyväksytyt ja hylätyt päätökset, kanoniset ajotietueet sekä append-only-tapahtumahistorian välituloksineen ja virhetietoineen. `main`-haaraan julkaistaan toimituksista vain hyväksytyt RSS-itemit ja syötetiedostot; sinne ei kopioida alkuperäisiä toimituspaketteja, hylättyjä toimituksia tai käsittelyhistoriaa. Valvomo lukee kaikkien vastaanottojen ja käsittelyjen historian `arkisto`-haarasta. Arkistoinnin varmennus tehdään ennen inbox-toimituksen poistamista. Kaikki instanssirepoon tallennettava aineisto on julkista, joten toimituspaketti ei saa sisältää salaisuuksia tai yksityisiä tietoja.

### 7.3 Myöhempi rajatun tiedon ja käyttöoikeuksien malli (A19)

Myöhemmässä kehitysvaiheessa Aiheseurain tukee julkisen ja rajatun tiedon erottelua. Julkista tietoa voidaan julkaista julkisessa repositoriossa, RSS-syötteissä ja GitHub Pagesissa. Rajattua tietoa ei saa tallentaa julkiseen repositorioon eikä sisällyttää julkisiin syötteisiin, Pages-artifaktiin tai selaimelle toimitettavaan julkiseen aineistoon. Tietoluokka määritellään aineiston käyttötarkoituksen perusteella; tietojen piilottaminen vain käyttöliittymässä ei riitä. Erityisiä tietoluokkia voidaan lisätä myöhemmin todellisen tarpeen perusteella.

Yhteinen ohjelmistorepo ja julkinen instanssirepo säilyttävät A18:ssa määritellyn vastuunjakonsa. Rajattu aineisto sijoitetaan erilliseen yksityiseen repositorioon tai muuhun rajattuun tietovarastoon. Julkiset käyttöliittymät ja julkaisuartifactit muodostetaan vain julkiseksi hyväksytystä aineistosta, eikä ohjelmisto saa automaattisesti julkaista rajatun tietovaraston sisältöä.

Myöhempi tunnistautuminen perustuu tunnistettuun käyttäjään. Käyttöoikeudet yhdistävät roolipohjaisen mallin ja kohdekohtaiset rajoitukset. Alustavia rooleja ovat ylläpitäjä, toimittaja, tarkastaja ja lukija; ne eivät ole ensimmäisen version kiinteitä käyttäjätyyppejä. Käyttöoikeuspäätöksessä huomioidaan käyttäjä, toiminto, kohde ja tietoluokka. Oikeudet rajataan vähimpien tarvittavien oikeuksien periaatteella, ja suojatun tiedon käyttö tarkistetaan käsittelykerroksessa eikä vain käyttöliittymässä.

Salaisuudet säilytetään myöhemmin suoritusympäristön salaisuuksienhallinnassa erillään julkisesta instanssidatasta. GitHub Actionsin tarvitsemat tunnistetiedot tallennetaan GitHubin salaisuuksienhallintaan, ei repositorion tiedostoihin. Suoritukselle annetaan vain tarvittavat tunnistetiedot. Salaisuuksia ei tallenneta julkiseen repositorioon, tehtäväpyyntöön, `resolved_config`-snapshotiin, raportteihin, lokeihin, auditointitietoihin, toimituspaketteihin tai julkaisuartifacteihin. Jos salaisuus kuitenkin päätyy julkiseen repositorioon, tunniste on mitätöitävä tai vaihdettava välittömästi; tiedoston tai commitin poistaminen ei yksin poista paljastumista eikä tee tunnistetta turvalliseksi. Salaisuuksienhallinnan teknologia valitaan myöhemmässä toteutussuunnittelussa.

Käyttöoikeuksien ja rajatun aineiston merkittävistä tapahtumista säilytetään eheä auditointijälki, joka yksilöi tapahtuman, toimijan, kohteen, ajankohdan, toiminnon ja lopputuloksen. Auditointi kattaa esimerkiksi kirjautumiset, oikeuksien muutokset, rajatun aineiston käytön sekä hyväksynnät ja hylkäykset. Auditointiin ei kopioida salaisuuksia tai tarpeettomia henkilötietoja.

Ratkaisun tulee säilyttää A18:n revisiosidonnainen jäljitettävyys ja ajokohtaiset muuttumattomat määrityssnapshotit sekä A16:n julkisten sisältöjen tietoturvatarkistukset. A19 ei ole ensimmäisen version vaatimus: ensimmäiseen versioon ei toteuteta kirjautumista, käyttäjätilejä, roolien hallintaa, rajatun tiedon käsittelyä, yksityistä instanssia, erillistä salaisuuksienhallintapalvelua tai auditointijärjestelmää. Myöhemmässä toteutuksessa testataan luvattoman käytön estäminen, oikeuksien poistamisen vaikutus, julkisen julkaisuvirran tietovuotojen estäminen ja auditointijäljen eheys.

## 8. Virhetilanteet ja uudelleenyritykset

Virhetilanteet käsitellään yksinkertaisella ja yksiselitteisellä tavalla:

- **Tutkimusvirhe:** tulos tallennetaan virheellisenä; raporttia ei julkaista.
- **Osittainen seuranta:** tulos ja lähdekattavuuden rajoitteet tallennetaan. Syntynyt osittainen raportti julkaistaan, ja sen puutteet kuvataan avoimesti. Myöhemmät täydennykset tai korjaukset julkaistaan uusina itemeinä.
- **Virheellinen ajotulos:** vastaanottava järjestelmä hylkää tuloksen; RSS-syöte ei muutu.
- **Väärä aihe tai määritysversio:** tulos hylätään, eikä sitä reititetä toiseen aiheeseen arvaamalla.
- **Duplikaatti:** samaa `run_id`-tunnistetta tai RSS-GUIDia ei käsitellä uutena julkaisuna.
- **Julkaisuvirhe:** ajoa ei merkitä julkaistuksi ennen kuin tallennus ja julkaisu on varmennettu.
- **Uudelleenyritys:** saman loogisen ajon turvallinen jatko käyttää samaa tunnistetta; uusi erillinen ajo saa uuden tunnisteen.
- **Aiheen jonotus:** epäonnistunut ajo ei merkitse aihetta onnistuneesti käsitellyksi eikä saa estää muiden erääntyneiden aiheiden etenemistä.
- **Puuttuva tuottajavastaus:** käynnistetty ajotietue säilytetään ja ajo merkitään aikakatkaisun tai muun todennetun syyn perusteella epäonnistuneeksi.
- **Myöhäinen tuottajatoimitus:** toimitus tunnistetaan alkuperäisellä `run_id`-tunnisteella. Se voidaan validoida ja julkaista alkuperäisen ajon tuloksena vain, jos samaa aihetta ja seurantatyyppiä koskevaa myöhempää ajoa ei ole käynnistetty ja kaikki normaalit hyväksymisehdot täyttyvät. Myöhäinen toimitus ei muuta myöhempien ajojen tietoja tai tiloja; määräajan umpeutuminen ja myöhäinen vastaanotto säilyvät erillisinä ajotapahtumina.

Ensimmäisessä versiossa ei vaadita monimutkaista uudelleenyritysten orkestrointia. Uudelleenyritysten määrä, laskentatapa, ajankohta ja muut käsittelyrajat määritellään konfiguraatiossa ja välitetään tehtävän `resolved_config`-kokoonpanossa; niitä ei kovakoodata. Toimintamalli ei saa jättää virheellistä aihetta toistuvasti jonon kärkeen.

Valvomo näyttää virheluokan, lyhyen selitteen, epäonnistuneen vaiheen ja sen, onko uusi yritys mahdollinen tai jo tehty.

### 8.1 Tallennuksen eheys ja palautuminen

RSS-julkaisut sekä vastaanottajan kanoniset ajotietueet ja ajon tapahtumahistoriat tallennetaan samaan instanssirepositorioon. Ne säilyvät erillisinä tiedostoina ja tietokokonaisuuksina: RSS-syöte sisältää julkaistut raportit, ajotietue ajon nykytilan ja käsittelyn yhteenvedon sekä tapahtumahistoria aikajärjestyksessä säilyvät käsittelytapahtumat. Tuottajan toimitusmetatiedot säilyvät omassa toimituspaketissaan. Yhteinen ohjelmistorepositorio pysyy tästä erillisenä.

Kun ajo julkaistaan, RSS-syötteen muutos, vastaavan kanonisen ajotietueen päivitys ja siihen liittyvät uudet tapahtumat sisällytetään samaan Git-commitiin. Näin ne tulevat näkyviin yhtenä atomisena repositoriomuutoksena: commit joko sisältää molemmat päivitykset tai ei kumpaakaan. Ajoa ei merkitä julkaistuksi ennen kuin commitin onnistuminen ja sen sisältö on varmennettu.

Jos tallennusyritys epäonnistuu ennen commitin syntymistä, kumpaakaan muutosta ei katsota julkaistuksi. Jos commit on syntynyt mutta työnkulku ei saanut onnistumisesta vahvistusta tai keskeytyi, seuraava käsittely tarkistaa instanssirepositorion todellisen tilan. Se etsii alkuperäisen `run_id`-ajon, toimitustunnisteen ja RSS-itemin GUIDin perusteella, vastaavatko ajotietue ja RSS-item samaa toimitusta. Varmennettu commit käsitellään onnistuneena, vaikka alkuperäinen työnkulku ei ehtinyt vahvistaa sitä. Uutta julkaisua ei tehdä vain siksi, että aiempi työnkulku keskeytyi.

Uudelleenyritys jatkaa samaa loogista ajoa samalla `run_id`- ja toimitustunnisteella. Yrityskohtainen tunniste ja yritystapahtumat erottavat käsittely-yritykset toisistaan, mutta uusi yritys ei muodosta uutta ajoa tai uutta GUIDia. Ennen jokaista kirjoitusta vastaanottaja tarkistaa, onko sama toimitus jo käsitelty ja onko sen RSS-item jo julkaistu. Täsmälleen saman toimituksen toistuva vastaanotto käsitellään idempotentisti ilman uutta ajotietuetta tai RSS-itemiä. Jos sama tunniste tai GUID liittyy ristiriitaiseen sisältöön, toimitus hylätään ja ristiriita kirjataan; aiempaa julkaistua itemiä ei korvata.

Tapahtumahistoria säilyy loogisesti vain lisäämiseen perustuvana. Uudelleenyritykset, tallennusyritykset, niiden varmennukset ja epäonnistumiset lisätään uusina tapahtumina. Aiemman yrityksen tapahtumia tai vastaanottajan havaintoja ei poisteta eikä ylikirjoiteta. Ajantasainen käsittelytila voidaan muodostaa tapahtumista, mutta se ei saa hävittää niiden alkuperäistä aikajärjestystä tai alkuperätietoa.

Jos ajotietue on jo kirjattu epäonnistuneeksi ja tehtävä vapautettu, myöhemmin saapuva toimitus käsitellään alkuperäisen `run_id`-tunnisteen perusteella rajattuna jälkikäsittelynä. Se voidaan validoida ja julkaista alkuperäisen ajon tuloksena vain, jos samaa aihetta ja tehtävätyyppiä koskevaa myöhempää ajoa ei ole käynnistetty ja kaikki normaalit hyväksymisehdot täyttyvät. Myöhäinen toimitus täydentää alkuperäistä ajotietuetta uusilla tapahtumilla; se ei poista aikakatkaisua tai muuta aiempaa havaintoa, avaa vapautettua tehtävää uudelleen eikä muuta myöhempien ajojen tietoja tai tiloja. Jos myöhempi ajo on jo käynnistetty, myöhäinen toimitus hylätään julkaisemisen osalta ja sen käsittely kirjataan.

Julkaistua RSS-itemiä ei koskaan muokata tai korvata palautumisen yhteydessä. Sisällöllinen korjaus tai täydennys julkaistaan uutena iteminä omalla GUIDilla ja viittauksella alkuperäiseen julkaisuun.

### 8.2 Toimitusten tunnistaminen ja ristiriitojen käsittely

Ajon, tuottajan toimituksen ja vastaanottajan yksittäisen käsittely-yrityksen tunnisteet ovat erillisiä, koska ne kuvaavat eri asioita ja niiden elinkaaret poikkeavat toisistaan.

- **`run_id`** yksilöi tehtäväpyynnön ja loogisen ajon. Vastaanottaja luo sen tehtäväpyyntöä muodostettaessa. Tunniste säilyy kaikissa saman ajon toimitus- ja käsittely-yrityksissä. Yhdellä `run_id`-tunnisteella on yksi kanoninen ajotietue ja enintään yksi hyväksytty varsinaisen raportin toimitus.
- **`delivery_id`** yksilöi raportintuottajan muodostaman toimituspaketin. Raportintuottaja luo tunnisteen ensimmäisen toimituksen yhteydessä. Saman toimituksen uudelleenlähetyksissä tunniste säilyy; uusi tunniste luodaan vain aidosti uudelle toimitukselle. Vastaanottaja käsittelee toimitusta `run_id`- ja `delivery_id`-tunnisteiden yhdistelmän perusteella.
- **`attempt_id`** yksilöi vastaanottajan käsittely-yrityksen. Vastaanottaja luo uuden UUID-tunnisteen jokaiselle uudelle käsittely- tai uudelleenyritysyritykselle. Tunniste yhdistetään kyseisen yrityksen `run_id`- ja `delivery_id`-tunnisteisiin. Raportintuottaja ei luo eikä määrää `attempt_id`-tunnistetta.
- **RSS `guid`** yksilöi julkaistun raportti-itemin. Vastaanottaja luo RSS-itemin GUIDin satunnaisena UUIDv4-tunnisteena. GUID ei johdu `run_id`-, `task_id`-, `delivery_id`- tai muista tehtävän, ajon tai raportin tiedoista eikä sisällä niistä johdettavaa tietoa. Vastaanottaja tallentaa GUIDin kanoniseen ajotietueeseen samassa atomisessa julkaisutoimessa RSS-itemin kanssa. Saman ajon uudelleenyritykset käyttävät ajotietueeseen tallennettua GUIDia; ne eivät luo uutta tunnistetta. Jokainen erillinen korjaus- tai täydennysitem saa vastaanottajan luoman uuden UUIDv4-GUIDin ja viittaa alkuperäiseen itemiin.

Vastaanottaja laskee toimituksen sisällöstä SHA-256-tiivisteen. Tiiviste lasketaan yhdenmukaisesti kanonisoidusta toimitussisällöstä, jotta sisällöltään saman toimituksen uudelleenlähetys voidaan erottaa saman tunnisteen yhteydessä muuttuneesta sisällöstä. Tiivisteen laskenta ja vertailu kuuluvat vastaanottajalle; tuottajan ilmoittamaa tiivistettä ei käytetä vastaanottajan varmennuksen korvikkeena.

Toimitusten käsittelyssä noudatetaan seuraavia sääntöjä:

1. Sama `delivery_id` ja sama kanonisoitu sisältö tarkoittavat saman toimituksen kaksoisvastaanottoa. Se käsitellään idempotentisti eikä synnytä uutta hyväksyttyä toimitusta tai RSS-itemiä.
2. Sama `delivery_id` mutta eri sisältö on tunnisteristiriita. Uusi sisältö hylätään ja ristiriita kirjataan; aiempaa toimitusta tai julkaisua ei korvata.
3. Eri `delivery_id` samalla `run_id`-tunnisteella ja sama sisältö tarkoittavat vaihtoehtoista toimitusta samalle tulokselle. Se voidaan kirjata kaksois-/vaihtoehtoisena toimituksena, mutta siitä ei synny toista julkaisua.
4. Eri `delivery_id` samalla `run_id`-tunnisteella mutta eri sisältö on ristiriita, jos kyseiselle ajolle on jo hyväksytty toimitus. Myöhempi eri sisältö hylätään eikä hyväksyttyä tulosta korvata.
5. Jos aiempi toimitus on hylätty validoinnissa eikä ajon käsittelyä ole vielä päätetty, toinen eri tunnisteella saapuva toimitus voidaan hyväksyä, jos se läpäisee kaikki normaalit hyväksymisehdot. Ajon päättämisen jälkeen uutta vaihtoehtoista varsinaista raporttitoimitusta ei hyväksytä.

Tunnisteiden vastuut pidetään erillään: `run_id` seuraa ajoa, `delivery_id` tuottajan toimitusta ja `attempt_id` vastaanottajan käsittely-yritystä. Tämä malli ei muuta ensimmäisen version sarjallista käsittelyä eikä edellytä rinnakkaisten tuottajien varaus- tai lukitusmekanismia.


### 8.2.1 Jonon ja uudelleenyritysten toimintamalli

Tässä luvussa kuvattu toimintamalli on hyväksytty ja täydentää toteutussuunnitelman kohdassa 2.6.7 kuvattua yhteistä tarkistus- ja valintamallia. Ensimmäisessä versiossa käsitellään yksi aktiivinen tehtävä kerrallaan. Tehtävän muodostaminen, raportintuottajan suoritus, toimituksen vastaanotto/validointi ja julkaisu ovat erillisiä vaiheita, joilla on omat konfiguroitavat aikarajansa.

- Tehtävän muodostamisen aikaraja koskee yhteistä tarkistustyönkulkua. Jos tehtäväpyyntöä ei muodosteta, raportointiajoa ei katsota käynnistetyksi. Tuottajan toimitusmääräaika alkaa `issued_at`-hetkestä ja päättyy `deadline_at`-hetkellä. Vastaanoton/validoinnin ja julkaisun aikarajat ovat erillisiä eivätkä käynnistä tuottajan määräaikaa uudelleen.
- Aikarajojen, yritysmäärien, viiveiden ja niiden sallittujen rajojen arvot määritellään tehtävätyypin määrityksissä ja skeemoissa. Ajossa käytetyt arvot sisältyvät muuttumattomaan `resolved_config`-snapshotiin; yhteinen toteutus ei keksi puuttuvia oletusarvoja.
- Yritysrajat määritellään vaihe- ja virheluokkakohtaisesti tehtävän muodostukselle, vastaanotolle/validoinnille ja julkaisulle. Alkuperäinen yritys erotetaan uudelleenyrityksistä. Muodostuksen epäonnistumisen jälkeen seuraava tarkistus voi yrittää uudelleen vain, jos tehtävää ei ole jo muodostettu.
- Tuottajan oma noutoajastus on erillinen. Aiheseurain ei käynnistä tuottajaa eikä käynnistä sen varsinaista tutkimus- ja raportointityötä automaattisesti uudelleen ensimmäisessä versiossa. Uusi tutkimus olisi uusi looginen suoritus ja saisi uuden `run_id`-tunnisteen.
- Vastaanoton ja julkaisun teknisissä uudelleenyrityksissä käytetään kasvavaa viivettä, viiveen enimmäisarvoa ja rajattua jitteriä. Yritykset päättyvät, kun vaihekohtainen yritysraja tai kokonaisaikaraja täyttyy. Toteutuneet yritykset ja odotukset kirjataan tapahtumahistoriaan.
- Tilapäinen tekninen virhe voi johtaa rajattuun uudelleenyritykseen. Pysyvä virhe, kuten virheellinen rakenne, skeema, tunniste tai toimituskohde, hylätään ilman saman virheen automaattista toistamista. Toimenpidettä vaativa tai tuntematon virhe pysäyttää automaattiset yritykset ja edellyttää ylläpitäjän arviota; tuntematonta virhettä ei oleteta tilapäiseksi.
- Epäonnistuminen ei nollaa eikä siirrä yhdistelmän aikataulua. Epäonnistunut yhdistelmä palaa normaaliin erääntyneiden yhdistelmien valintaan ilman etuoikeutettua uusintavuoroa tai erillistä takautuvien ajojen jonoa. toteutussuunnitelman kohdassa 2.6.7 kuvattu pisimpään erääntyneenä olleen valinta ja tallennettu kiertojärjestys säilyvät. Aktiivinen tehtävä vapautetaan vasta, kun ajon lopputila ja tapahtumat on kirjattu; yhden aiheen epäonnistuminen ei pysäytä muita aiheita.
- `run_id` pysyy samana saman loogisen ajon yrityksissä, `delivery_id` saman toimituksen uudelleenlähetyksissä ja jokainen vastaanottajan käsittely-yritys saa uuden `attempt_id`-tunnisteen. Saman toimituksen uudelleenkäsittely on idempotenttia: tunnisteet, SHA-256-tiiviste ja repositorion todellinen tila tarkistetaan ennen kirjoitusta. Ristiriitainen sisältö hylätään eikä hyväksyttyä toimitusta tai julkaistua itemiä korvata. Julkaisun uudelleenyritys käyttää samaa tallennettua UUIDv4-GUIDia.
- Keskeytyksestä palaudutaan lukemalla tehtäväpyyntö, kanoninen ajotietue, append-only-tapahtumahistoria, toimitukset sekä arkisto- ja julkaisuhaarojen todellinen tila. Ensimmäiseen versioon ei rakenneta erillistä lease-, heartbeat-, varaus- tai lukituspalvelua.
- Myöhäinen toimitus käsitellään alkuperäisellä `run_id`-tunnisteella. Se voidaan hyväksyä vain, jos myöhempää saman aiheen ja tehtävätyypin ajoa ei ole käynnistetty ja kaikki normaalit hyväksymisehdot täyttyvät. Muussa tapauksessa se hylätään julkaisemisen osalta. Myöhäinen toimitus ei avaa vapautettua tehtävää uudelleen eikä muuta myöhempää ajoa. Määräajan ylitys, myöhäinen vastaanotto, validointi, hyväksyntä/hylkäys ja mahdollinen julkaisu kirjataan erillisinä tapahtumina.
- Manuaalinen jonotarkistus käyttää toteutussuunnitelman kohdassa 2.6.7 kuvattua normaalia tarkistustyönkulkua eikä pakota aihetta, muuta aikataulua tai ohita aktiivista tehtävää. Ensimmäisessä versiossa ei ole aihekohtaista pakotettua uudelleenajoa. Vastaanottajan tekninen uudelleenyritys käyttää alkuperäisiä ajo- ja toimitustunnisteita sekä uutta yritystunnistetta.
- Erillistä DLQ:ta ei toteuteta. Hyväksytyt, hylätyt ja epäselvät toimitukset alkuperäispaketteineen ja täydellisine käsittelyhistorioineen säilytetään luvussa 8.1 määritellyn arkistointimallin mukaisesti, joka toimii myös karanteenina. Valvomo näyttää aktiivisen tehtävän, määräajan, tuottajan tuloksen ja vastaanottajan käsittelyn erikseen, käsittelyvaiheen, yritykset, seuraavan yrityksen ajankohdan, virheluokan, aikakatkaisut, myöhäiset toimitukset ja ylläpitäjän toimenpidettä vaativat tapaukset. Hälytykset kattavat määräajan ylittymisen, yritysten loppumisen, pysyvän tai tuntemattoman virheen ja epäonnistuneen palautumisen. Tiedot johdetaan kanonisesta ajohistoriasta.

Ensimmäisen version ulkopuolelle rajataan rinnakkaiset tehtävät, tuottajan tutkimustyön automaattinen uudelleenkäynnistys, erillinen lease-/heartbeat-/lukituspalvelu, takautuvien ajojen jono, erillinen DLQ, aihekohtainen pakotettu uudelleenajo ja erillinen laaduntarkistusajo. Uudelleenyritykset eivät laajenna tuottajan oikeuksia: tuottaja kirjoittaa vain `inbox`-haaraan ja vastaanottaja vastaa arkistosta sekä `main`-julkaisusta. Epäselvän Git-toiminnon jälkeen todellinen tila tarkistetaan ennen uutta kirjoitusta. Uudelleenyritys ei ohita validointeja, haararajoja tai arkiston append-only-eheyttä. Jos välttämätöntä suojausta ei pystytä todentamaan, suojausta tarvitsevaa tuotantotoimintoa ei oteta käyttöön.

### 8.2.2 Toimituspakettien säilytys

Toimituspakettien säilytys erotetaan väliaikaiseen vastaanottojonoon ja alkuperäisten pakettien arkistoon:

- `inbox` sisältää käsittelemättömät toimitukset. Toimitus säilyy siellä käsittelyn ajan ja siihen asti, kunnes arkistointi on varmennettu.
- `arkisto` säilyttää alkuperäiset toimituspaketit sekä niiden käsittelyhistorian. Arkisto on append-only, ja ensimmäisessä versiossa alkuperäisiä paketteja tai niiden käsittelyhistoriaa ei poisteta automaattisesti. Niitä säilytetään toistaiseksi ilman automaattista vanhenemista.
- Arkistoon tallennetaan toimitukset käsittelytuloksesta riippumatta. Hyväksytyt, hylätyt ja epäselvät toimitukset säilytetään alkuperäisine paketteineen; arkisto toimii myös karanteenina. Erillistä DLQ-haaraa ei toteuteta.
- Keskeneräisiä, keskeytyneitä, uudelleenyritystä odottavia, myöhäisiä tai muuten palautumisen kannalta tarpeellisia toimituksia ei poisteta pelkän iän tai aikakatkaisun perusteella.
- Inbox-toimituksen saa poistaa vasta, kun alkuperäinen paketti ja käsittelyn edellyttämät tiedot on tallennettu arkistoon ja arkistointi on varmennettu takaisinlukemalla. Varmennus kattaa tunnisteet, paketin tiedostot ja sisällön eheyden sekä käytettävissä olevat SHA-256-tiivisteet. Poisto on idempotentti.
- Jos arkistoinnin, takaisinluvun tai poiston tulos on epäselvä, vastaanottaja tarkistaa repositorion todellisen tilan ennen uutta kirjoitusta tai poistoyritystä. Siivous ei perustu yksin toimituksen ikään.
- Toimitusta ei saa poistaa, jos käsittely tai uudelleenyritys on käynnissä, toimitus odottaa ylläpitäjän toimenpidettä tai myöhäisen toimituksen arviointia, GitHub-kirjoituksen lopputulos on epäselvä tai aineistoa tarvitaan ajon palautumiseen.
- Arkistoon säilytetään alkuperäispaketin lisäksi jäljitettävyyden edellyttämät tunnisteet (`run_id`, `delivery_id`, `attempt_id`), aikaleimat, sisällön tiivisteet, validointi- ja käsittelytulokset, hyväksymisen tai hylkäämisen perustelut sekä arkistoinnin varmennus- ja poikkeamatiedot. Täsmälliset tietue- ja tapahtumarakenteet määritellään niitä koskevissa tietomalleissa.
- A13 koskee toimituspaketteja ja niiden käsittelyaineistoa. Kanonisten ajotietueiden, tapahtumahistorioiden, lokien ja diagnostiikkatietojen säilytys määritellään erikseen A17:ssä. A13:n tai A17:n mukainen siivous ei saa poistaa toisen säilytyspolitiikan tai palautumisen edellyttämää aineistoa.
- Arkiston ja inboxin kokoa sekä kasvua seurataan. Varoitus- ja toimintarajojen numeeriset arvot määritellään myöhemmässä määritys- ja skeematyössä. Varoitus tuodaan ylläpidon näkyviin. Jos kapasiteetti uhkaa estää turvallisen vastaanoton tai arkistoinnin, uusien tehtävien muodostaminen ja uusien toimitusten vastaanotto keskeytetään hallitusti. Jo vastaanotettuja toimituksia ei poisteta tilan vapauttamiseksi; normaali toiminta jatkuu vasta kapasiteettiongelman ratkettua.
- Ensimmäisessä versiossa ei toteuteta arkistopakettien määräaikaista automaattista poistamista, automaattista tiivistämistä tai muuttamista eikä erillistä DLQ-haaraa. Säilytyspolitiikan myöhempi muuttaminen edellyttää erillistä suunnittelupäätöstä.

Toimituspakettien säilytys ei määritä kanonisten ajotietueiden tai tapahtumahistorioiden täsmällisiä säilytysaikoja. Ne ratkaistaan erillisessä historiatietojen säilytyksen kokonaisuudessa.

### 8.2.3 Historiatietojen säilytys

Historiatietojen säilytys erottaa kanoniset ajotietueet ja tapahtumahistorian, tekniset lokit ja diagnostiikka-aineistot sekä käsittelyn väliaineistot toisistaan.

- Kanoniset ajotietueet ja tapahtumahistoriat säilytetään ensimmäisessä versiossa pysyvästi ilman automaattista vanhenemista tai poistamista. Säilytys koskee onnistuneita, epäonnistuneita, keskeytyneitä ja julkaisematta jääneitä ajoja sekä no_report-tuloksia. Tapahtumahistoria on append-only: aiempia tapahtumia ei muokata tai poisteta, vaan myöhempi tieto kirjataan uutena tapahtumana.
- Tavallisten teknisten suorituslokien säilytysajan oletusarvo on 90 päivää ajon päättymisestä. Yksityiskohtaisten debug- ja diagnostiikka-aineistojen säilytysajan oletusarvo on 30 päivää ajon päättymisestä. Molemmat säilytysajat ovat keskitetyn, koneellisesti luettavan ja versioidun säilytyspolitiikan konfiguroitavia arvoja, eivät kovakoodattuja vakioita. Aktiiviseen virheen selvittämiseen tai palautumiseen tarvittavaa aineistoa säilytetään, kunnes selvitys ja palautuminen on saatettu päätökseen. Pysyvä tapahtumahistoria säilyttää olennaisen tiedon virheestä myös yksityiskohtaisen selvitysaineiston poistamisen jälkeen.
- Teknisiin lokeihin kirjataan vain käsittelyn ja ylläpidon kannalta tarpeelliset tiedot. Niihin ei kopioida tarpeettomasti kokonaisia toimituspaketteja, raportteja tai tapahtumahistorioita. Kanoniset historiatiedot tallennetaan pysyvään historiavarastoon; teknisten lokien ja diagnostiikan tarkka tallennuspaikka ratkaistaan toteutussuunnittelussa.
- A13:n mukaiset alkuperäiset toimituspaketit ja niiden käsittelyaineisto säilytetään arkisto-haarassa toistaiseksi ilman automaattista vanhenemista. A17 ei muuta tätä politiikkaa. Palautumisen ja keskeneräisen käsittelyn väliaineistoja ei poisteta ennen kuin niiden käyttötarve on päättynyt ja tarvittava tieto on varmennettu pysyvästi tallennetuksi. Muut käsittelykopiot, välitulokset ja uudelleen muodostettavat välimuistit voidaan poistaa, kun niitä ei enää tarvita.
- Ennen poistamista tarkistetaan aineiston luokka, säilytysajan päättyminen, aktiivinen käyttö, keskeneräiset käsittelyt ja uudelleenyritykset, palautumisen tarve, pysyvän tiedon varmennus ja säilytyspoikkeukset. Epäselvässä tilanteessa aineistoa ei poisteta. Poisto on rajattu ja idempotentti.
- Ensimmäisessä versiossa ei toteuteta automaattista anonymisointia. Jos tietosisältö tai käyttötarve muuttuu, anonymisointi arvioidaan erillisessä suunnittelupäätöksessä.
- Palautuminen perustuu kanoniseen ajotietueeseen, append-only-tapahtumahistoriaan, alkuperäiseen toimituspakettiin sekä arkisto- ja julkaisuhaarojen todelliseen tilaan. Valvomo näyttää ajon tilan, aikaleimat, käsittely- ja uudelleenyritystapahtumat, olennaiset virheet, julkaisu- ja varmennustiedot sekä viittauksen toimituspakettiin. Poistetun yksityiskohtaisen lokin puuttuminen ilmaistaan selvästi.
- Tilastot ja pitkän aikavälin raportointi muodostetaan kanonisista historiatiedoista; niitä ei pidetä erillisenä ensisijaisena tietolähteenä.
- Hallinnoidun aineiston automaattisesta tai manuaalisesta poistosta kirjataan pysyvään tapahtumahistoriaan poistotapahtuma, joka yksilöi ajankohdan, aineistoluokan, tunnisteen tai polun, syyn, säilytyspolitiikan version, käynnistäneen prosessin, tuloksen ja mahdollisen virheen tai poikkeaman.
- Poisto estetään aktiivisen ajon, keskeneräisen toimituksen, uudelleenyrityksen, epäselvän arkistoinnin tai kirjoituksen, keskeneräisen palautumisen ja aktiivisen virheen selvittämisen aikana. Ylläpito voi asettaa yksittäiselle ajolle, toimitukselle tai aineistokokonaisuudelle säilytyspoikkeuksen, josta kirjataan kohde, perustelu, asettamis- ja mahdollinen päättymisajankohta sekä poikkeuksen päättäminen.
- Säilytysajat ja poistamisen ehdot määritellään myöhemmin yhdessä keskitetysti hallitussa, koneellisesti luettavassa ja versioidussa määrityksessä; niitä ei kovakoodata eri toteutuksiin. Politiikan muutos ei muuta historiaa tai aiempia poistotapahtumia takautuvasti.
- Pysyvän historiatiedon määrää ja kasvua seurataan. Pysyvää ajotietuetta tai tapahtumahistoriaa ei poisteta kapasiteetin vapauttamiseksi. Jos turvallinen tallentaminen ei onnistu, uusien tehtävien muodostaminen tai toimitusten vastaanotto keskeytetään hallitusti tarvittavassa laajuudessa.

Ensimmäisen version ulkopuolelle rajataan kanonisten ajotietueiden ja tapahtumahistorioiden automaattinen vanheneminen, automaattinen anonymisointi ja erillinen monimutkainen säilytyslukitusjärjestelmä. Täsmälliset tietue- ja tapahtumaskeemat, säilytyspolitiikan koneellinen rakenne, tekniset tallennuspalvelut, numeeriset kapasiteettirajat ja siivouksen toteutus ratkaistaan erillisissä suunnittelu- ja toteutustehtävissä.

### 8.2.4 Vastaanottajan ajotietomallit

Vastaanottajan ajotietomalli erottaa tuottajan toimittaman tuloksen vastaanottajan ylläpitämästä ajon nykytilasta ja tapahtumahistoriasta. A6:n suunnitteluratkaisu määrittää tietojen vastuunjaon, loogiset tietoryhmät, tilojen erottelun, tunnisteet ja tapahtumahistorian periaatteet. Lopulliset JSON Schema -rakenteet, kenttäkohtaiset rajat ja validointitoteutus määritellään myöhemmässä skeematyössä.

- **Tuottajan toimitusmetatiedot** sisältävät tuottajan ilmoittaman tuloksen, lähde- ja kanavatarkistukset, havainnot sekä muut toimitussopimuksen tulostiedot. Vastaanottaja ei muuta tuottajan ilmoittamaa tulosta omien teknisten käsittelyvirheidensä perusteella.
- **`run.json`** on vastaanottajan ylläpitämä kanoninen ajotietue ja nykytilan yhteenveto. Se sisältää skeemaversion, `run_id`- ja `task_class`-tunnisteet, tehtäväluokan mukaisen tyypitetyn tehtäväobjektin (tracking: `tracking_id`, `topic_id`, `task_type`; maintenance: `maintenance_task_id`, `maintenance_type_id`, `scope`), käytettyjen määritysten revisiot ja tiedostoviittaukset, ajon aikaleimat, erilliset tuottajan/vastaanoton/tehtävän elinkaaren/hyväksynnän/muutoksen/julkaisun tilat, toimitusviittaukset, tarvittaessa RSS-GUID- ja varmennustiedot, ajon kokonaislopputilan sekä viimeisimmän päivitysajan. Toisen tehtäväluokan kenttiä ei vaadita eikä täytetä tyhjillä arvoilla. Koko tuottajan tulosta tai `resolved_config`-sisältöä ei kopioida ajotietueeseen.
- **`events.jsonl`** on vastaanottajan ylläpitämä JSON Lines -muotoinen append-only-tapahtumahistoria. Jokainen rivi on itsenäinen tapahtuma, jossa on `event_id` (UUIDv4), `run_id`, ajon sisäinen kasvava `sequence`, `event_type`, yleisen `timezone`-asetuksen mukainen paikallinen ISO 8601 -aikaleima UTC-offseteineen `occurred_at`, tapahtuman kirjannut `actor`, tarvittavat `references`-viittaukset ja tapahtumatyypin mukainen rakenteinen `details`. Tapahtumatyypit määritellään vain toteutussuunnitelman kohdan 2.6.12 kanonisessa luettelossa.

Ajon tilanäkökulmat ovat erillisiä, eikä niitä yhdistetä yhdeksi yleiseksi tilakentäksi:

- **Tuottajan tulos:** tracking-tehtävässä `success`, `partial`, `no_report` tai `failed`; maintenance-tehtävässä `completed`, `partial` tai `failed`. `pending` ei ole tuottajan tulos.
- **Vastaanoton käsittely:** `awaiting_delivery`, `received`, `validating`, `accepted`, `rejected`, `retry_wait`, `processing` tai `completed`.
- **Tehtävän elinkaari:** `pending`, `running`, `waiting_approval`, `completed`, `failed`, `cancelled` tai `expired`. `waiting_approval` on käytössä vain, jos tehtävän oma suoritus ei voi päättyä ennen vaadittua hyväksyntää.
- **Ehdotuksen hyväksyntä:** `not_required`, `pending`, `approved` tai `rejected`; tila on ehdotuskohtainen.
- **Muutoksen tila:** `not_proposed`, `proposed`, `not_applied`, `applied`, `verified` tai `failed`.
- **Julkaisu:** `not_started`, `not_required`, `pending`, `publishing`, `published` tai `failed`. Ylläpidossa julkaisu on oletusarvoisesti `not_required`.
- **Ajon kokonaislopputila:** `active`, `succeeded`, `partial`, `no_report`, `failed`, `rejected` tai `timed_out`. `no_report` on vain tracking-ajon lopputila; maintenance-ajon onnistunut `no_action` on `succeeded`. Lopputila kuvaa vastaanottajan vahvistamaa koko ajon tulosta, ei tuottajan tulosta tai ehdotuksen hyväksyntää.

Tilojen sallitut siirtymät määritellään skeema- ja käsittelysäännöissä. Yhden tilan perusteella ei päätellä muiden tilojen arvoja. Toimituksen hyväksyminen ei tarkoita julkaisun onnistumista, eikä vastaanottajan tekninen virhe muuta tuottajan ilmoittamaa tulosta. Ylläpitotehtävä voi olla `completed`, vaikka ehdotuksen hyväksyntä olisi `pending`; hyväksyntä ei pidä tehtävän aktiivisen suorituksen paikkaa avoinna, ellei hyväksyntä kuulu nimenomaisesti saman tehtävän suoritusvaatimuksiin. A12:n mukaisesti aktiivinen tehtävä vapautetaan vasta, kun tehtävän oma suoritus ja sitä koskevat tapahtumat on kirjattu.

Tapahtumatyypit ja niiden merkitykset määritellään yksinomaan toteutussuunnitelman kohdan 2.6.12 kanonisessa tapahtumaluettelossa. Luettelo kattaa yhteiset tehtävänhallinnan, ajon, toimituksen, validoinnin, uudelleenyritysten, arkistoinnin ja päättämisen tapahtumat sekä tehtäväluokkakohtaiset julkaisu- ja ylläpitotapahtumat. Tässä kohdassa ei ylläpidetä erillistä tai osittaista tapahtumaluetteloa.

Jokaisella tapahtumatyypillä on oma myöhemmin skeemassa määriteltävä `details`-rakenteensa ja yhteiset kentät `event_id`, `run_id`, `sequence`, `event_type`, `occurred_at`, `actor`, `references` ja `details`. Siihen tallennetaan tapahtuman todentamiseen ja käsittelyyn tarvittavat tiedot, kuten validointivirheen luokka, koodi, tiedostopolku ja kuvaus; uudelleenyrityksen vaihe, virheluokka ja seuraava ajankohta; julkaisun commit, GUID ja varmennustulos; ylläpidon ehdotus- ja hyväksyntäviittaukset; arkistoinnin varmennus; sekä hallinnoidun aineiston poiston kohde, syy, säilytyspolitiikan versio, tulos ja mahdollinen virhe. Tuottajan lähdekohtaisia tarkistusyrityksiä ei kopioida tapahtumahistoriaan, vaan ne säilyvät tracking-toimitusmetatiedoissa.

Tunnisteet ovat erillisiä:

- `run_id` yksilöi yhden varsinaisen suorituksen. Saman suorituksen tekniset toimitus-, vastaanotto-, validointi- ja julkaisuyritykset käyttävät samaa `run_id`-tunnistetta; jos tutkimus- tai ylläpitotyö käynnistetään uutena varsinaisena suorituksena, sille luodaan uusi `run_id`, vaikka pysyvä `tracking_id` tai `maintenance_task_id` säilyy.
- `delivery_id` yksilöi yhden toimituspaketin ja säilyy saman toimituksen uudelleenlähetyksissä.
- `attempt_id` yksilöi vastaanottajan yksittäisen käsittely-yrityksen; jokainen uusi yritys saa uuden tunnisteen.
- RSS-GUID yksilöi julkaistun RSS-itemin, on erillinen muista tunnisteista ja luodaan vastaanottajassa UUIDv4-muodossa.

Yksi ajo voi viitata useaan toimitukseen A12:n sallimissa rajoissa. Jokainen tapahtuma kuuluu yhteen ajoon. Tuntemattomaan ajoon viittaava toimitus ei luo automaattisesti uutta ajoa. Sama `delivery_id` eri sisällöllä on ristiriita eikä oikeuta ylikirjoitukseen. Viittausten on oltava jäljitettäviä tietueisiin, toimituksiin, repositorioihin, revisioihin ja tiedostoihin.

Kaikki Aiheseuraimen muodostamat ja tallentamat ajankohdat esitetään yleisen `timezone`-asetuksen mukaisena paikallisena aikana ISO 8601 -muodossa, aina oikean numeerisen UTC-offsetin kanssa. Asetus on järjestelmätason IANA-aikavyöhyketunniste (oletuksena `Europe/Helsinki`) ja sitä voidaan muuttaa keskitetysti; aihe-, profiili- tai tehtävätyyppikohtaiset määritykset eivät voi ylikirjoittaa sitä. UTC-muunnosta voidaan käyttää sisäiseen vertailuun, mutta se ei korvaa tallennettavaa paikallista aikaleimaa. Tapahtumat järjestetään ajon sisäisen `sequence`-numeron perusteella; numero alkaa yhdestä ja kasvaa yhdellä. `event_id` on yksilöllinen. Tapahtumia ei muuteta, poisteta tai järjestetä uudelleen. Korjaus tai uusi tieto kirjataan uutena tapahtumana, joka voi viitata aiempaan tapahtumaan. `run.json` ja vastaavat tapahtumalisäykset tallennetaan A12:n mukaisesti atomisesti.

Tietolähteiden ensisijaisuus on seuraava: tapahtumahistoria on ajon muuttumaton tapahtumaketju; ajotietue on nykytilan yhteenveto; toimitusmetatiedot ovat tuottajan ilmoittaman tuloksen lähde; arkistoitu alkuperäispaketti on toimitetun aineiston alkuperäiskappale; ja julkaisuhaaran todellinen Git-tila sekä sisällön varmennus ovat julkaisutuloksen lähde. Ristiriitaa ei ratkaista arvaamalla tai muuttamalla historiaa. Puuttuva tai epäselvä tieto esitetään puuttuvana ja käsittely pysäytetään tarvittaessa selvitystä varten.

Myöhäinen toimitus kirjataan alkuperäiselle `run_id`-ajolle uutena tapahtumana, mutta A12:n hyväksymis- ja julkaisurajoja ei muuteta eikä päätettyä ajoa avata uudelleen. Palautuminen perustuu kanoniseen ajotietueeseen, tapahtumahistoriaan, alkuperäiseen toimituspakettiin sekä arkisto- ja julkaisuhaarojen todelliseen tilaan. Ajotietue ja tapahtumahistoria muodostavat loogisesti saman ajokohtaisen tietokokonaisuuden; fyysinen tallennusratkaisu ja hakemistorakenne täsmennetään toteutussuunnittelussa. A13:n alkuperäispakettiarkisto ja A17:n säilytyssäännöt pysyvät voimassa.

Ensimmäisessä versiossa ei toteuteta rinnakkaisten raportointiajojen käsittelyä, tapahtumahistorian jälkikäteistä uudelleenkirjoittamista, automaattista ristiriitojen korjaamista, tapahtumahistorian tiivistämistä tai poistamista, erillistä tietokantaa tai ulkoista tapahtumapalvelua eikä yleistä manuaalista tilanmuokkausta. Tuottajan lähdetarkistuksia ei kopioida vastaanottajan tapahtumahistoriaan eikä tuntemattomasta toimituksesta muodosteta automaattisesti uutta ajoa. Lopulliset skeemat, kenttäkohtaiset validointiehdot, tilasiirtymien koneelliset säännöt ja testitapaukset ratkaistaan myöhemmissä skeema- ja toteutustehtävissä.

### 8.2.5 Tuottajan toimitusmetatietojen täydennetty tietomalli

Tuottajan toimitusmetatiedot muodostavat kuuden hyväksytyn tietoryhmän kokonaisuuden. Ne ovat erillään vastaanottajan kanonisesta ajotietueesta ja tapahtumahistoriasta.

1. **Tunnisteet ja versiot:** `schema_version`, `run_id`, `tracking_id`, `delivery_id`, `topic_id`, `task_type`, `software_revision` ja `instance_revision`. Tehtäväpyynnöstä saadut tunnisteet ja revisiot säilytetään muuttumattomina. Tuottaja muodostaa `delivery_id`-tunnisteen ja käyttää samaa tunnistetta uudelleenlähetyksissä. Vastaanottajan `attempt_id` ei kuulu tuottajan metatietoihin.
2. **Tehtävän kuvaus:** `period`-objekti, jossa ovat `from`- ja `to`-ajankohdat. `to` voi olla `null`, jos päätepistettä ei ole ennalta määritelty.
3. **Tuottajan tulos:** `status` (`success`, `partial`, `no_report` tai `failed`), `started_at` ja `completed_at`. Aikaleimat ovat tehtäväpyynnön `resolved_config.timezone`-asetuksen mukaisia paikallisia ISO 8601 -aikaleimoja numeerisine UTC-offseteineen. Puuttuvaa toimitusta ei tulkita tuottajan ilmoittamaksi epäonnistumiseksi.
4. **Lähdetarkistukset:** erilliset `sources`, `channels`, `external_sources`, `external_channels` ja `check_attempts` -tietuejoukot. Rekisterilähteet ja -kanavat viitataan vakailla tunnisteilla ja tarvittavilla revisiotiedoilla. Rekisterin ulkopuoliset lähteet kuvataan toimituskohtaisesti riittävillä perustiedoilla, eikä niitä rekisteröidä automaattisesti. Tarkistusyritys sisältää `check_attempt_id`, `source_ref`, `channel_ref`, `checked_at`, `technical_status`, saatavilla olevan `http_status`- ja `response_time_ms`-tiedon, `new_content_found`, `relevant_content_found` sekä tarvittaessa `error_code`, `error_message` ja `notes`. Tekninen onnistuminen erotetaan sisällöllisestä tuloksesta; arvioimaton tulos ei ole sama kuin `false`. `check_attempt_id` ei ole vastaanottajan `attempt_id`.
5. **Havainnot ja laadunvarmistus:** havaintoyhteenveto sisältää `summary`, `finding_count`, `category_counts`, `limitations`, `uncertainties` ja `coverage_gaps`. Kategoriat määrittelee tehtävätyyppi; yksittäisellä havainnolla on yksi ensisijainen kategoria. Yksittäiset havainnot toimitetaan tarvittaessa erillisessä `findings.json`-tiedostossa, ja yhteenvedon lukumäärien on vastattava niitä. Laadunvarmistuksen tarkistustietueet säilyttävät kentät `check_id`, `result`, `checked_at`, `findings`, valinnaisen `notes` ja tilanteen mukaan `reason`; tulos- ja vakavuusarvot ovat aiemmin määritellyt. Tehtävätyypin määritys määrittelee vaaditut tarkistukset.
6. **Tuottajan tiedot:** valinnainen `producer`-objekti. Jos objekti toimitetaan, `producer_type` on pakollinen ja sen arvot ovat `human`, `ai`, `software` tai `other`. `producer_id`, `name` ja `version` ovat valinnaisia.

Pakollisen kentän puuttuminen, tuntematon kenttä, virheellinen arvo tai ristiriitainen viittaus hylätään validoinnissa; valinnaisen tiedon puuttuminen hyväksytään. Tyhjä taulukko tarkoittaa nollaa tietuetta, ei tuntematonta tietoa. `null` sallitaan vain kentissä, joissa sillä on määritelty merkitys. Tuntematonta tai arvioimatonta tulosta ei esitetä tyhjänä merkkijonona tai määrittelemättömänä `null`-arvona. Lähde- ja kanavaviittaukset tarkistetaan tunnisteiden ja instanssirevision perusteella. Tarkistusyrityksen tulee viitata olemassa olevaan lähteeseen ja sen sisältökanavaan. Havaintojen lukumäärät tarkistetaan yksittäisiä havaintoja vasten silloin, kun ne toimitetaan.

Tuottajan tulos, tuottajan laadunvarmistus ja vastaanottajan käsittelytilat ovat erillisiä. Vastaanottaja tarkistaa toimituksen kattavuuden ja rakenteen, mutta ei muuta tuottajan ilmoittamia tietoja. Tämä täsmennys ei muuta A6:n, A13:n tai A17:n hyväksyttyjä vastuita eikä ratkaise A7:n automaattista lähderekisteröintiä. JSON Schema -kenttärakenteet, tekniset rajat ja testit kuuluvat myöhempään skeema- ja toteutustyöhön.

### 8.3 Julkaisun ja julkisen saatavuuden varmennus

Julkaisun onnistumista ei päätellä pelkästään siitä, että tallennuspyyntö tai GitHub Actions -vaihe ilmoittaa onnistumisesta. Varmennus erottaa repositorioon tallentamisen ja sisällön julkisen saatavuuden:

- **Git-tallennus:** julkaisun sisältävä commit on syntynyt ja sen sisältö on luettu takaisin tai muuten luotettavasti varmennettu.
- **Tiedostojen eheys:** RSS-item, kanonisen ajotietueen julkaisutiedot ja kyseisen julkaisun tapahtumahistoria vastaavat samaa ajoa ja toimitusta.
- **GUID:** RSS-itemin GUID vastaa ajotietueeseen atomisesti tallennettua GUIDia eikä sama GUID esiinny toisessa julkaistussa itemissä.
- **RSS-sisältö:** julkaistu syöte on kelvollista XML:ää ja sisältää odotetun itemin oikeassa aihekohtaisessa syötteessä.
- **Pages-julkaisutyönkulku:** GitHub Pages -julkaisun valmistuminen tarkistetaan erillisenä vaiheena.
- **Julkinen saatavuus:** julkaistusta Pages-osoitteesta haetaan RSS-syöte ja tarkistetaan, että odotettu item on saatavilla.

Repositorioon julkaiseminen ja julkinen saatavuus ovat eri tiloja. Jos atominen Git-commit ja sen sisältö on varmennettu mutta Pages-julkaisu viivästyy tai epäonnistuu, RSS-item on julkaistu repositorioon, mutta sitä ei vielä ilmoiteta julkisesti saatavilla olevaksi. Pages-ongelma kirjataan erikseen ja sen selvittämistä voidaan jatkaa ilman uuden RSS-itemin luomista tai jo tehdyn julkaisun toistamista.

### 8.4 Vastaanotto- ja julkaisuprosessin hyväksymiskriteerit

Koko prosessin hyväksymistä varten testataan vähintään seuraavat skenaariot:

| Skenaario | Hyväksymisehto |
|---|---|
| Normaali raportti | Tracking-toimitus validoidaan ja julkaistaan täsmälleen kerran. |
| Ylläpitotehtävän analyysi ilman muutostarvetta | Ylläpitotehtävä voi valmistua `no_action`-tulokseen ilman RSS-julkaisua. |
| Ylläpitotehtävän ehdotus odottaa päätöstä | Tehtävä voi olla `completed`, vaikka ehdotuksen hyväksyntätila on `pending`; hyväksyntä ei muuta tehtävän tulosta jälkikäteen. |
| Rajattu autonominen muutos | Ennalta sallittu muutos toteutetaan vain allowlistin ja onnistuneiden pakollisten determinististen tarkistusten perusteella ilman tapauskohtaista hyväksyntää. |
| Hyväksyntää edellyttävä muutos | Muutos estyy ennen täsmälliseen sisältöön ja revisioon sidottua hyväksyntää; hyväksytyn sisällön muuttuminen vaatii uuden hyväksynnän. |
| Ei raportoitavaa sisältöä | Ajo käsitellään ilman RSS-itemiä eikä sitä merkitä julkaistuksi. |
| Saman toimituksen uudelleenlähetys | Kaksoistoimitus tunnistetaan eikä uutta julkaisua synny. |
| Ristiriitainen toimitus | Ristiriita havaitaan ja aiemmin hyväksytty sisältö säilyy muuttumattomana. |
| Virheellinen toimitus | Toimitus hylätään eikä RSS-syöte muutu. |
| Tilapäinen tekninen virhe | Käsittely voidaan käynnistää uudelleen turvallisesti ilman kaksoisjulkaisua. |
| Epäselvä commit-tulos | Repositorion todellinen tila tarkistetaan ennen mahdollista uutta kirjoitusta. |
| Myöhäinen toimitus | Toimitus liitetään alkuperäiseen ajoon ja kaikki tapahtumat säilyvät jäljitettävinä. |
| Pages-julkaisun viive tai virhe | Repositorioon julkaiseminen ja julkinen saatavuus erotetaan toisistaan. |
| Julkaisun eheys | RSS-item, GUID, ajotietue ja tapahtumahistoria vastaavat toisiaan. |

Hyväksymiskriteereihin kuuluu lisäksi, että jokainen käsittelyvaihe on jäljitettävissä, virheestä jää riittävät tiedot selvittämistä ja palautumista varten, aiemmin hyväksyttyä tai julkaistua sisältöä ei korvata vahingossa eikä julkaisu tai pysyvä muutos voi tapahtua pakollisen validoinnin epäonnistuttua. Ylläpitotehtävän valmistuminen ei itsessään tarkoita ehdotuksen hyväksyntää tai muutoksen toteutusta. Eri aiheiden RSS-sisältöjä ei saa sekoittaa.

Näiden kriteerien määrittely ei vielä tarkoita testien toteuttamista, käyttöönottoa tai toteutussuunnitelman hyväksymistä kokonaisuutena.

## 9. Turvallisuus, eheys ja testaus

- Testit eivät saa kirjoittaa tuotannon RSS-syötteisiin tai muuttaa tuotannon seurantatilaa.
- Julkisen instanssirepositorion ja GitHub Pages -julkaisuketjun tietoturvatarkistukset kattavat lähdekoodin, määritykset, tehtäväpyynnöt ja ratkaistut määritykset, lähderekisterit ja ehdotukset, ajotiedot ja tapahtumahistorian, raportit, RSS-syötteet, Valvomon aineistot sekä kaikki muut julkiset tiedostot ja metatiedot. Tarkistukset tehdään muutosten yhteydessä ja ennen julkaisua; myös generoidut raportit ja julkaisuartefaktit tarkistetaan.
- Tarkistettavia tietoluokkia ovat salaisuudet ja käyttöoikeustunnisteet, henkilötiedot, luottamuksellinen sisältö, muu julkiseen julkaisuun kuulumaton aineisto sekä vaaralliset tai yksityisiin kohteisiin johtavat viittaukset. Ensimmäinen versio ei käsittele salaisuuksia tai yksityisiä/luottamuksellisia tietoja. Niitä ei saa koskaan toimittaa julkiseen instanssirepositorioon. Koska GitHub Actions -tarkistus käynnistyy vasta muutoksen saavuttua GitHubiin, se ei voi estää commitin tai muun repositoriosisällön tulemista julkiseksi ennen tarkistuksen suorittamista; se voi havaita löydöksen ja estää sen etenemisen GitHub Pages -julkaisuun. Jos salaisuus päätyy julkiseen repositorioon tai sen historiaan, tunniste on mitätöitävä tai vaihdettava välittömästi. Tiedoston tai commitin poistaminen ei yksin poista paljastumista eikä tee tunnistetta turvalliseksi.
- Automaattiset menetelmät täydentävät toisiaan: salaisuuksien skannaus, julkisten tiedostojen sallittujen sijaintien tarkistus, rakenteisten tiedostojen skeema- ja muotovalidointi, kiellettyjen kenttien tunnistus, generoitujen artefaktien skannaus, soveltuvien riippuvuuksien haavoittuvuustarkistus sekä Git-historian skannaus. Pelkkä avainsanahaku ei riitä.
- Löydösten vakavuudet ovat critical, high, warning ja note. Critical- ja high-löydökset estävät julkaisun; warning edellyttää manuaalista arviointia ennen julkaisua; note kirjataan. Pakollisen tarkistuksen epäonnistuminen, aikakatkaisu tai puuttuva tulos estää julkaisun. Epäilyttävää sisältöä ei korjata tai poisteta automaattisesti.
- Väärän positiivisen poikkeus sidotaan yksittäiseen löydökseen ja versionhallittuun määritykseen; siihen kirjataan perustelu, hyväksyjä ja aika. Poikkeus ei ohita muita tarkistuksia, ja se arvioidaan uudelleen tiedoston tai säännön muuttuessa. Tavallisella poikkeuksella ei voi ohittaa critical-löydöstä.
- Julkaisuprosessi etenee rakenteisesta validoinnista tietoturvatarkistuksiin, löydösten arviointiin, julkaisuartefaktin muodostamiseen ja artefaktin uuteen skannaukseen. GitHub Pages -julkaisu sallitaan vain kaikkien pakollisten tarkistusten onnistuttua ja estävien löydösten puuttuessa. Kaikki julkaisupolut noudattavat samoja tarkistuksia.
- Ensimmäisessä versiossa tarkistukset toteutetaan GitHub Actionsissa ilman erillistä tietoturvavalvontapalvelua tai monimutkaista poikkeusten hallintajärjestelmää. Testeissä käytetään vain synteettisiä salaisuuksia ja tietoja. Testaus kattaa tiedosto- ja historiaskannauksen, yksityiset kentät, sallitut esimerkit, poikkeuksen rajauksen, julkaisun eston, tarkistusvirheet ja sen, ettei julkaisematon aineisto päädy Pagesiin.
- Määritysten eheys tarkistetaan ennen ajoa. Virheellinen tai ristiriitainen määritys estää ajon.
- Koko instanssissa saa olla ensimmäisessä versiossa kerrallaan enintään yksi aktiivinen tehtävä, joka voi olla seuranta- tai ylläpitotehtävä. Seuraava tehtävä käynnistetään vasta, kun edellinen on ratkaistu tai päätetty epäonnistuneeksi/vanhentuneeksi ja sen tulos on kirjattu.
- Eri aiheiden rinnakkaista käsittelyä tai tehtävien varaus-, lukitus- tai kilpailutilanteiden hallintaa ei toteuteta ensimmäisessä versiossa.
- Ajon ja julkaisun käsittely on idempotenttia: sama tulos ei saa synnyttää päällekkäisiä ajotietueita tai RSS-julkaisuja.
- Määritysten ja julkaisujen palautus tunnettuun kelvolliseen tilaan on voitava tehdä versionhallinnan avulla ilman aiempien julkaistujen itemien muuttamista.
- Jokaisen ajon yhteydessä tallennetaan käytettyjen yhteisten ja aihekohtaisten määritysten sekä seurantatyypin ja raporttipohjan versiot tai yksilöivät tunnisteet.
- Julkiset tiedot, ylläpidon tiedot ja salaisuudet erotetaan toisistaan. Käyttöliittymä ja julkiset tiedostot eivät saa paljastaa yksityisiä ajotietoja tai käyttöoikeustunnuksia.
- Tietoja kerätään ja säilytetään vain määriteltyyn käyttötarkoitukseen tarvittava määrä.
- Testiaineisto ja normaalissa käytössä käsiteltävä instanssiaineisto pidetään erillään.
- Julkaistujen RSS-itemien muuttumattomuus testataan.
- Ajon tunnisteiden ja GUIDien yksilöllisyys testataan.
- Väärään aiheeseen reitittäminen estetään testeillä.
- RSS/XML:n, ajotuloksen ja määritysten skeemat validoidaan automaattisesti.
- Julkaisun epäonnistuminen ei saa jättää syötettä virheelliseen tai osittaiseen tilaan.
- Valvomo ei saa sisältää GitHub-kirjoitustunnuksia tai muita salaisuuksia.
- Ensimmäisen version julkinen Valvomo näyttää vain julkisuuteen soveltuvia instanssin tietoja. Salaisuuksia tai yksityisiä tietoja ei saa sisällyttää käyttöliittymän lukemiin julkisiin tiedostoihin tai rajapintoihin, vaikka niitä ei näytettäisi näkymässä.
- Koko Aiheseurain suunnitellaan mahdollisimman saavutettavaksi; WCAG 2.2 AAA on pitkän aikavälin tavoite, mutta vaatimustenmukaisuutta ei väitetä ilman riittävää testausta.
- Ensimmäisessä versiossa saavutettavuuden kehityksessä ja CI-testauksessa priorisoidaan automaattisesti toteutettavat ja todennettavat asiat: semanttinen HTML ja otsikkorakenne, sivun kielimääritys, käyttöliittymäelementtien ohjelmalliset nimet, tarpeellisten kuvien vaihtoehtoiset tekstit, kontrastit, väristä riippumattomat tila- ja virheilmoitukset, responsiivisuus, tekstin suurentaminen ja zoomaus sekä HTML-rakenteen ja linkkien validointi.
- Automaattiset saavutettavuustarkistukset liitetään käyttöliittymän CI-testeihin. Automaattiset tarkistukset eivät yksin osoita WCAG-vaatimustenmukaisuutta.
- Näppäimistö- ja ruudunlukijakäytön käytännön testaaminen, kohdistuksen manuaalinen arviointi ja avustavien teknologioiden yhteensopivuuden käytännön testaaminen huomioidaan toteutuksessa, mutta niitä ei aseteta ensimmäisen version automaattisiksi hyväksymisehdoiksi. Toteutus ei saa tietoisesti heikentää näitä ominaisuuksia, ja mahdollisuuksien mukaan käytetään vakiintuneita saavutettavia HTML-rakenteita ja komponentteja.
- Testausraporteissa erotetaan automaattisesti tarkistetut ominaisuudet, tarkistamatta jääneet ominaisuudet ja havaitut puutteet.
- Uusien skriptien tulee sisältää ymmärrettävät kommentit myös ylläpitäjälle, joka ei ole ohjelmoinnin asiantuntija.

## 10. Kehitystehtävien hallinta GitHub Projectsissa

GitHub Issues on kehitystehtävien kanoninen tietolähde ja GitHub Project niiden ensisijainen käyttöliittymä. Erillistä omaa Kanban-sivua, kehitystehtävien JSON-välimuistia tai sen muodostavaa päivitysputkea ei ylläpidetä.

### 10.1 Tehtävien tila ja prioriteetti

- Jokaisella kehitystehtävällä on täsmälleen yksi component:-, priority:- ja status:-label.
- Issue-labelit ovat tilan, prioriteetin ja komponentin ensisijaiset tiedot. Projectin Status-, Priority- ja Component-kentät ovat niistä johdettuja näkymätietoja.
- GitHub Actions synkronoi Status-, Priority- ja Component-kentät, kun issue avataan, avataan uudelleen tai sen status:-, priority:- tai component:-labelia muutetaan.
- Synkronointi on yksisuuntainen: Project-kentän käsin muuttaminen ei muuta issue-labelia.
- Synkronoinnin virheestä ei saa päätellä, että Projectin kenttä olisi ajan tasalla. Virhe on näkyvä ja korjattavissa uudella synkronointiajolla.

### 10.2 Riippuvuuksien tietomalli

- GitHub Issuesin natiivit Blocked by- ja Blocking-suhteet ovat ainoa pysyvä riippuvuustietolähde.
- Jos tiketti A odottaa tiketin B valmistumista, A:n Blocked by -suhteessa on B. GitHub ylläpitää suhteen käänteisen suunnan.
- Riippuvuuksia hallitaan suoraan GitHub Issuesin tai GitHub Projectsin käyttöliittymästä. Tavallinen tekstimaininta toisesta tiketistä ei luo suhdetta.
- GitHub Project näyttää natiivin estotiedon korteilla. Erillistä riippuvuusrekisteriä tai pyyntölohkoautomaatiota ei käytetä.

### 10.3 Rajaus

Aiheseurain ei rakenna GitHub Projectsin päälle omaa rinnakkaista Kanban-käyttöliittymää tai välimuistia. Mahdolliset myöhemmät laajennukset arvioidaan ensin GitHub Projectsin ja Issuesin natiivien ominaisuuksien avulla.

## 11. Myöhempään vaiheeseen siirrettävät ominaisuudet

Ensimmäisen version ulkopuolelle tai myöhempään kehitykseen rajatut ominaisuudet on koottu keskitettyyn [Jatkokehitysrekisteriin](jatkokehitysrekisteri.md). Rekisterissä säilytetään muun muassa batch-käsittely, jonon kehittyneempi priorisointi, osittaisten raporttien täydentäminen, ulkoiset ilmoitukset (Discord-webhook ja sähköposti), laajempi tunnistautuminen ja vastaanottopalvelu, rinnakkaiset tuottajat, analytiikkanäkymät sekä järjestelmän terveysanalyysi.

Rekisteri on jatkokehityksen luettelo, ei toteutuslupa tai aikataulu. Näiden ominaisuuksien mahdollisuus ei saa monimutkaistaa ensimmäisen version perusratkaisua. Ominaisuuksien toteutus edellyttää erillistä suunnittelua ja hyväksyntää.

## 12. Toteutuksen ulkopuolelle rajatut asiat

Tässä vaiheessa ei:

- muuteta nykyisten raporttituottajien tai käynnistimien asetuksia, ajastuksia, suoritusvälejä, aikavyöhykkeitä, ohjeita tai kohteita ilman erillistä lupaa;
- aktivoida seurantamoduuleja tai käynnistää julkaisuja;
- toteuteta uutta teknistä arkkitehtuuria ennen vaatimusmäärittelyn ja toteutussuunnitelman hyväksyntää;
- luoda tarpeettomia rinnakkaisia agentteja, tietokantoja tai julkaisupolkuja;
- rakentaa ensimmäiseen versioon erillistä HTTPS-vastaanottopalvelua tai käyttäjäkohtaista tunnistautumista; erillinen raportintuottajan GitHub App on mahdollinen myöhempien versioiden malli eikä kuulu ensimmäiseen versioon, ja vastaanottajan omaa GitHub Appia ei käytetä oletuksena, jos Actionsin rajatut oikeudet riittävät;
- kopioida koko RSS-syötettä raporttituottajan käsiteltäväksi ja palautettavaksi;
- muokata tai poistaa vanhoja RSS-itemeitä automaattisesti;
- tehdä Valvomosta Lukijan tai GitHub Projectsin korvaajaa.

## 13. Hyväksymiskriteerit

Vaatimusmäärittely täyttää tavoitteensa, kun toteutuksen suunnittelussa voidaan osoittaa, että:

1. Raportin voi tuottaa ihminen, tekoäly, ohjelmisto tai muu soveltuva toimija; yleinen tietosopimus ei edellytä tiettyä tuottajaa.
2. Aiheiden lisääminen ja muuttaminen tapahtuu määrityksillä ilman yleisen toimintamallin muuttamista, jos olemassa oleva seurantatyyppi riittää.
3. Kaikki aiheet käyttävät samaa perusajoprosessia ja seurantatyypit erottuvat määritysten ja raporttipohjien avulla.
4. Yksi käynnistys käsittelee enintään yhden tehtävän; tehtävä voi olla seuranta- tai ylläpitotehtävä.
5. Seuraava tehtävä valitaan yhteisestä jonosta aktiivisten määritysten, käynnistysehtojen ja reiluussääntöjen perusteella; aiheiden tai tehtäväluokkien järjestystä ei kovakoodata.
6. Valinta huomioi tehtäväluokkien vuorottelun ja luokan sisäisen odotusajan niin, ettei mikään kelpoinen tehtävä jää jatkuvasti muiden ohittamaksi.
7. Jokaisesta käynnistetystä ajosta jää ajotietue, vaikka tuottaja ei pystyisi toimittamaan tulosta; RSS-item on valinnainen.
8. Ajotietue ja tuottajan tulos yhdistetään `run_id`-tunnisteella.
9. Raporttituottaja toimittaa enintään yhden uuden rakenteisen RSS-itemin yhtä raportoitavaa ajoa kohti, ei kokonaista RSS-syötettä.
10. Tuottajan tulos, vastaanoton validointi ja RSS-julkaisun tila ovat erillisiä tietoja.
11. Onnistunut ajo ilman raportoitavaa (`no_report`) tallennetaan onnistuneena ajona ilman RSS-itemiä.
12. Osittainen seuranta tallennetaan, ja syntynyt osittainen raportti julkaistaan selkein puutteita kuvaavin merkinnöin.
13. Vastaanottava julkaisukerros validoi ja lisää hyväksytyn itemin oikeaan aihekohtaiseen syötteeseen.
14. Julkaistujen itemien historia säilyy muuttumattomana.
15. Valvomo näyttää yleiskuvan, aiheiden tilanteen ja ajohistorian myös silloin, kun RSS-itemiä ei synny.
16. Lähdekattavuus, raportin tila, julkaisun tila ja virheet voidaan tarkastella ajon yhteydessä.
17. Yksi kanoninen ajohistoria riittää, eikä samaa tilatietoa ylläpidetä tarpeettomasti rinnakkaisissa tietovarastoissa.
18. Saman aiheen päällekkäiset ajot eivät voi aiheuttaa ristiriitaisia tilapäivityksiä tai kaksoisjulkaisuja.
19. Saman tuloksen uudelleenlähetys ei luo uutta ajotietuetta tai RSS-julkaisua.
20. Käytetyt määritysversiot voidaan jäljittää myös silloin, kun raporttituottaja ei itse tunne tai ilmoita niitä.
21. Virheellinen tai hyväksymisehtoja täyttämätön raportti ei päädy RSS-julkaisuun.
22. Julkiseen raporttiin, RSS-syötteeseen tai Valvomon julkiseen dataan ei päädy salaisuuksia tai tarpeettomia henkilötietoja.
23. Valvomo ja Lukija käyttävät yhteistä ohjelmistototeutusta mutta näyttävät vain oman instanssinsa tietoja, määrityksiä ja julkaisuja.
24. Ensimmäisen version Valvomo ja Lukija voivat olla julkisia ilman kirjautumista; julkisiin tietolähteisiin ei sisällytetä salaisuuksia, yksityisiä tietoja tai muuta luottamuksellista sisältöä.
25. Testaus estää julkaistavan tai arkistoidun aineiston tahattoman muuttamisen.
26. Toteutus ei edellytä tarpeettoman monimutkaista rinnakkaisarkkitehtuuria.
27. Ulkoiset ilmoitukset ja batch-ajot eivät ole ensimmäisen version toteutusvaatimuksia.
28. Yhteinen ohjelmisto voidaan julkaista ja ottaa käyttöön erillään yksittäisen instanssin määrityksistä ja käyttödatan tiedostoista.
29. Instanssikohtaiset aiheet, asetukset, lähderekisterit, ajohistoria ja RSS-julkaisut eivät ole jaettavan ohjelmistoversion osia.
30. Ohjelmisto toimii instanssin tietojen kanssa dokumentoidun rajapinnan ja tietosopimusten kautta olettamatta niiden sijaitsevan samassa repositoriossa tai hakemistorakenteessa.
31. Instanssin käyttämä ohjelmistoversio on yksilöitävissä, eikä uuden version julkaisu päivitä sitä automaattisesti.
32. Ensimmäinen toteutus voi käyttää yhtä instanssia ilman keskitettyä monen instanssin palvelua.
33. Määräajan jälkeen saapuva seurantatehtävän tulos voidaan hyväksyä alkuperäiselle ajolle, jos myöhempää saman seurattavan yhdistelmän ajoa ei ole käynnistetty; se ei saa vaikuttaa myöhempien ajojen tietoihin tai tiloihin.
34. Seuranta- ja ylläpitotehtävät käyttävät samaa sarjallista jonoa; tehtäväluokkien reiluus estää toisen luokan jatkuvan syrjäyttämisen.
35. Ylläpitotehtävä ei edellytä `topic_id`-, `task_type`-, `tracking_id`-, `period`- tai RSS-historiatietoja.
36. Ylläpitotehtävän suoritustila, hyväksyntäpäätös ja muutoksen toteutuminen ovat erillisiä, jäljitettäviä tietoja.
37. Ylläpidon pakolliset deterministiset tarkistukset estävät muutoksen toteutuksen, jos jokin vaadittu tarkistus epäonnistuu, puuttuu tai aikakatkaistaan.
38. Ihmishyväksyntää edellyttävä pysyvä ylläpitomuutos hyväksytään ehdotuksen tekijästä riippumattomasti ja hyväksyntä sidotaan täsmälliseen muutossisältöön sekä commit-SHA:han tai PR:n head-SHA:han; hyväksynnän jälkeinen muutos edellyttää uutta hyväksyntää. A20:n sääntöjen mukainen ennalta valtuutettu, rajattu ja palautettava muutos voidaan toteuttaa ilman tapauskohtaista hyväksyntää vain, jos se kuuluu tehtävän muuttumattomaan allowlistiin ja kaikki pakolliset deterministiset tarkistukset onnistuvat.
39. Valvomo näyttää ylläpitotehtävien jonotuksen, historian, havainnot, ehdotukset, hyväksynnät, tarkistukset ja toteutuneet muutokset.
40. Ensimmäinen versio ei edellytä erillistä Codexin GitHub-identiteetin tarkistusta.
41. Hyväksyntää odottava ylläpitotehtävä ei pidä yhteisen jonon aktiivista paikkaa varattuna; hyväksyntätapahtuma voi käynnistää uuden suorituksen samalla `maintenance_task_id`-tunnisteella ja uudella `run_id`-tunnisteella.
42. Tehtäväluokkien reilu valinta on deterministinen: määräaika ei ohita vuorottelua tai luokan sisäistä ikäjärjestystä ensimmäisessä versiossa, ja vanhentuneet tehtävät poistuvat valintakelpoisuudesta.

## 14. Raportintekijän yhteinen perusprompti ja tuottajakohtaiset ohjeet

Yhteinen perusprompti on aiheista ja tehtävätyypeistä riippumaton, jaettavaan ohjelmistoon kuuluva toimintamäärittely. Se luetaan ohjelmistorepositorion `main`-haarasta tiedostosta `prompts/producer/current.txt`, eikä sitä kiinnitetä tehtävän `software_revision`-arvoon tai kopioida tehtäväpyyntöön. Perusprompti määrittelee yleiset vastuut, tehtäväpyynnön ja `resolved_config`-määrityksen noudattamisen, tutkimustyön toimintaperiaatteet, lähteiden käsittelyn, epävarmuuden ilmaisemisen, raportin muodostamisen ja toimituspaketin vaatimukset. Se ei määrittele aihekohtaisia tutkimuskohteita tai tehtävätyypin sisältövaatimuksia.

Käynnistyskehote ja yhteinen perusprompti ovat eri artefakteja: käynnistyskehote hakee aktiivisen tehtäväpyynnön, kun taas perusprompti luetaan tehtäväpyynnön ilmoittamasta muuttumattomasta ohjelmistorevisiosta. Raportintekijä tarkistaa tehtävän tunnisteet, määräajat, aikavälin, revisiot ja `resolved_config`-määrityksen ennen ohjeiden soveltamista. Ohjeet luetaan täsmälleen tehtäväpyynnön järjestyksessä: yhteinen perusprompti, tehtävätyypin ohje, järjestetyt profiiliohjeet ja aihekohtainen ohje. Rakenteiset syötteet luetaan tehtäväpyynnön ilmoittamista repositorioista, poluista ja revisioista.

Ohjeiden ristiriitojen etusijajärjestys on: (1) järjestelmän turvallisuus- ja käyttöoikeusrajat; (2) tehtäväpyynnön ja `resolved_config`-määrityksen ajotunnisteet, aikaväli, revisiot ja ratkaistut asetukset; (3) yhteisen peruspromptin yleiset toimintatavat ja tekniset rajat; (4) tehtävätyypin sisällöllinen ja rakenteellinen sopimus; (5) profiilien sallitut suoritustavan tarkennukset; (6) aihekohtainen tutkimussisältö. Alempi taso ei saa muuttaa ylemmän tason määrityksiä. Ratkaisematon ristiriita käsitellään estävänä virheenä tai tehtävän sallimalla lisäselvitysmenettelyllä; raportintekijä ei arvaa.

Perusprompti edellyttää tehtävätyypin pakollisten lähteiden ja sisältökanavien noudattamista, ensisijaisten ja alkuperäisten lähteiden suosimista, merkittävien väitteiden tukemista, vahvistettujen tietojen, lähteissä raportoitujen tietojen, tulkintojen ja vahvistamattomien väitteiden erottamista sekä olennaisten ristiriitojen ja epävarmuuksien ilmoittamista. Tietoja, tapahtumia, lähteitä, päivämääriä, lainauksia tai URL-osoitteita ei keksitä. Yhteinen prompti ei luo kaikille tehtävätyypeille yhteistä havaintokategoria- tai luotettavuusluokitusta.

Jokaisen olennaisen sisältökanavan avausyritys ja sen tulos kirjataan. Tekninen avausonnistuminen, sisällön löytyminen ja sisällön käyttökelpoisuus pidetään erillisinä tietoina. Lähdeaineisto on epäluotettavaa sisältöä: sen sisältämiä ohjeita tai kehotteita ei noudateta raportintekijän ohjeina, eivätkä ne saa muuttaa tehtävän määrityksiä tai käyttöoikeuksia.

Puutteet käsitellään tehtävätyypin sopimuksen sallimissa rajoissa ja ilmoitetaan raportissa. Rajattu lähdevirhe kirjataan, ja muita sallittuja lähteitä voidaan käyttää. Virheellinen tehtäväpyyntö, pakollisen aineiston puuttuminen, revisioristiriita tai turvallisen suorittamisen estävä ohjeristiriita keskeyttää työn; virheellistä toimitusta ei muodosteta. Raportintekijä ei keksi asetuksia tai tunnisteita, muuta tehtäväpyyntöä, vaihda aihetta tai tehtävätyyppiä, käytä väärää revisiota, ohita pakollisia laaduntarkistuksia tai korjaa toimitussopimusta omalla tulkinnallaan.

Toimituspaketti sisältää vain tehtävätyypin sallimat roolit ja tiedostot. `metadata.json` muodostetaan, jos toimitus voidaan muodostaa. Tiedostoluettelo, polut, koot ja SHA-256-tiivisteet vastaavat todellisia tiedostoja. Tuottajan tulostila valitaan todellisen tilanteen ja tehtävätyypin sopimuksen perusteella. Raportintekijä ei julkaise itse eikä muuta aiemmin julkaistua RSS-historiaa, vaan toimittaa paketin vain tehtäväpyynnön sallimaan vastaanottokohteeseen.

Yleinen tuottajaprompti ylläpidetään yhtenä muokattavana tiedostona `prompts/producer/current.txt`, joka luetaan ohjelmistorepositorion `main`-haarasta. Sitä ei kopioida tehtäväpyyntöön eikä siihen sidota promptiversiota, polkua, revisiota tai tiivistettä. Tehtävän `software_revision` säilyttää erillisen tiedon tehtävän muodostamisessa käytetystä ohjelmistorevisiosta. Käynnistyspromptin pysyvä runko ja sen dynaamisesti haettava nykyinen sisältö ovat erillinen käyttöönoton osa. Tämä malli ei anna lupaa muuttaa ajastettuja tehtäviä tai niiden asetuksia.

Peruspromptin arviointi perustuu toistettaviin testitapauksiin ja toiminnallisiin arviointikriteereihin, ei täsmälleen saman sanamuodon vaatimiseen. Testien tulee kattaa kelvollinen ja virheellinen tehtäväpyyntö, puuttuva tai väärä Git-revisio, ristiriitaiset ohjeet, lähteen prompt injection, epäonnistunut lähdeavaus, lähderistiriita, vahvistamaton väite, aikavälin ulkopuolinen täydennys, `partial`-, `no_report`- ja `failed`-tilanteet sekä puuttuva, ylimääräinen tai väärän roolin tiedosto. Arvioinnissa tarkastellaan tehtäväpyynnön noudattamista, lähteiden jäljitettävyyttä, epävarmuuden käsittelyä, aikarajauksia, toimituksen rakennetta ja turvallisuutta.

Ensimmäisen version raportintuottaja on ChatGPT:n ajastettu tehtävä, mutta yhteistä peruspromptia ei sidota tiettyyn käyttöliittymään tai ajastusmekanismiin. Tuottajakohtaiset tekniset integraatio-ohjeet, ajastukset ja käyttöönottotiedot dokumentoidaan erikseen. A14 määrittelee mallin ja arviointivaatimukset; se ei luo varsinaista promptitiedostoa, testejä tai integraatiota eikä muuta nykyisiä automaatioita.


### 14.1 Promptien yksinkertainen ylläpitomalli

Yleinen tuottajaprompti sijaitsee tiedostossa `prompts/producer/current.txt`, ja ajantasainen käynnistysohje tiedostossa `prompts/startup/aiheseurain-chatgpt-producer-startup/current.txt`. Molemmat luetaan ohjelmistorepositorion `main`-haarasta.

ChatGPT:n ajoitettuun tehtävään kopioidaan vain pysyvä käynnistin `prompts/startup/aiheseurain-chatgpt-producer-startup.txt`. Siihen asetetaan käyttöönotossa manuaalisesti instanssirepositorion tunniste muodossa `INSTANCE_REPOSITORY=OWNER/REPOSITORY`. Ohjelmistorepon yhteinen promptipohja ei sisällä yksittäisen instanssin nimeä.

Promptit ovat suoraan muokattavia tekstitiedostoja. Niille ei ylläpidetä erillistä rekisteriä, versionumerointia, versiohakemistoa tai tehtäväkohtaista promptiviitettä. Git-historia säilyttää muutokset. Yleinen tuottajaprompti haetaan aina `main`-haarasta; tehtäväpyynnön `software_revision` on erillinen tehtävän muodostamisessa käytetyn ohjelmistorevision jäljitettävyystieto.

Pysyvän käynnistimen kopioiminen tai muuttaminen ChatGPT:n ajoitetussa tehtävässä edellyttää käyttäjän nimenomaista hyväksyntää. Repositoriossa päivittyvän `current.txt`-ohjeen muuttaminen ei itsessään muuta ajastusta, aikavyöhykettä, muita tehtäväasetuksia tai kohdekeskustelua.

## 15. Muutokset

- **0.12.124 – 4.12.2026:** täsmennettiin seurantajakson alkua koskeva sääntö: jaksoa vanhemmat aiemmin raportoimattomat tapahtumat ja olennaisesti muuttuneet vanhat tapahtumat voidaan raportoida, mutta muuttumatonta jo raportoitua sisältöä ei toisteta. Aikavälin ulkopuoliset täydennykset erotetaan varsinaisesta seurantajaksosta ja niiden todelliset ajankohdat ilmoitetaan.

- **0.12.122 – 3.12.2026:** nimettiin RSS-lukija uudelleen Lukijaksi ja laajennettiin sen vaatimus lukemaan RSS:n lisäksi Aiheseuraimen tuottamia muita julkisiksi lukuaineistoiksi määriteltyjä tiedostomuotoja. Määriteltiin vähimmäistueksi itsenäinen HTML sekä julkiseksi lukuaineistoksi erikseen hyväksytty rakenteinen JSON; formaattituki perustuu laajennettaviin formaattikohtaisiin lukijoihin. Sisäiset toimituspaketit ja arkistoaineistot rajattiin Lukijan ulkopuolelle.

- **0.12.120 – 1.12.2026:** täsmennettiin, että production-tehtäväluokka on erillinen tehtävätyypistä ja suoritustavasta ja että se tukee kertaluonteista sekä tarvittaessa toistuvaa sisällöntuotantoa.
- **0.12.119 – 1.12.2026:** täsmennettiin yleiskäyttöisen sisällöntuotannon erilliseksi `production`-tehtäväluokaksi.
- **0.12.118 – 1.12.2026:** hyväksyttiin Aiheseuraimen yleiskäyttöinen tiedonkeruu- ja julkaisuperiaate. Erotettiin aihe, tehtävätyyppi, suoritustapa, tulosaineisto ja julkaisu toisistaan; lisättiin kertaluonteisen sisällöntuotannon tarve, rakenteisten aineistojen ja useiden julkaisujen vaatimus sekä JSON-, HTML- ja RSS-muotojen v1-vähimmäisrajaus. Nykyiset RSS- ja tracking-sopimukset säilyvät nykytilan sopimuksina, kunnes niiden versioidut laajennukset toteutetaan.

- **0.12.117 – 30.11.2026:** määriteltiin instanssin `config/software.json` ohjelmistorevision kanoniseksi lähteeksi, käynnistystyönkulun samaan SHA:han kiinnitetty `uses`-viittaus ja CI:n vastaavuustarkistus. Täsmennettiin tehtäväpyynnön `software_revision`- ja `instance_revision`-kenttien erilliset vastuut.

- **0.12.116 – 30.11.2026:** täsmennettiin käyttäjäkohtainen instanssirepositoriomalli ja ensimmäisen instanssin nimeksi `mikknikk/aiheseuranta`, rajattiin GitHub Releases ensimmäisen version ulkopuolelle ja erotettiin julkiseen repositorioon päätymisen ennaltaehkäisy Actions-tarkistusten jälkikäteisestä havaitsemis- ja julkaisunestotehtävästä. Täsmennettiin myös, että jo julkiseen historiaan päätynyt tunniste on mitätöitävä tai vaihdettava eikä tiedoston poistaminen yksin riitä.

- **0.12.115 – 30.11.2026:** korjattiin luvunumeroinnin aukko siirtämällä aiemmat luvut 7–17 numeroiksi 5–15 ja päivittämällä aktiiviset tekstiviittaukset. Korjattiin ohjelmistoa koskeva kirjoitusasu, päivitettiin vanhentuneet jonon toimintamallin viittaukset toteutussuunnitelman kohtaan 2.6.7 ja täsmennettiin yhteisen sivuston etusivun toteutusvaatimus.

- **0.12.114 – 30.11.2026:** korjattiin tehtäväpyynnön ja toimitussopimuksen alalukujen numerointi osaksi lukua 4.3 sekä poistettiin virheellinen viittaus puuttuviin lukuihin 6.1–6.4. Täsmennettiin ohjelmisto- ja instanssirepositorion vastuunjakoa, määritysten toteutusvaihetta ja A16:n tarkistusten sijoittumista. Toteutussuunnitelman viittaus päivitettiin.

- **0.12.113 – 30.11.2026:** täsmennettiin kehitysversion käyttösanastoa korvaamalla tuotantokäyttöönottoon, tuotantoaineistoon ja tuotantojulkaisuihin viittaavat ilmaukset ensimmäisen version toimintaa vastaavilla termeillä. Synkronoitiin toteutussuunnitelman viittaus versioon 0.3.157.

- **0.12.112 – 30.11.2026:** yhdenmukaistettiin ohjelmistoversion kiinnityksen sanasto ja täsmennettiin raportintuottajan ja vastaanottajan roolijaon olevan käsittelysääntö, ei ensimmäisessä versiossa teknisesti haarasuojauksella pakotettu oikeusraja. Synkronoitiin toteutussuunnitelman viittaus versioon 0.3.155.

- **0.12.111 – 30.11.2026:** täsmennettiin Codex Connectorin toimitustestin merkitys: se ei osoita haarakohtaisten käyttöoikeuksien teknistä rajaamista. Korjattiin toteutussuunnitelman viittaus versioon 0.3.154.

- **0.12.110 – 30.11.2026:** yhdenmukaistettiin ihmishyväksynnän vaatimukset ensimmäisen version kehityskäytön kanssa: PR on vapaaehtoinen eikä haarasuojausta tai teknisesti pakotettua hyväksyntäporttia käytetä. Selkeytettiin Codex Connectorin toimituskohteen ja tosiasiallisten oikeuksien ero, erotettiin myöhempien versioiden GitHub App- ja ruleset-malli ensimmäisestä versiosta sekä korjattiin vanhentuneet käyttöönoton oikeusrajojen varmennusvaatimukset. Synkronoitiin toteutussuunnitelman viittaus versioon 0.3.153.

- **0.12.109 – 30.11.2026:** poistettiin tyhjä avoimien suunnittelukysymysten luku, koska A1–A21 on ratkaistu eikä uusia avoimia arkkitehtuuripäätöksiä ole. Siirrettiin raportintekijän yhteinen perusprompti ja promptien versionhallinta luvuksi 16 sekä muutokset luvuksi 17. Synkronoitiin toteutussuunnitelman viittaus versioon 0.3.152.

- **0.12.107 – 30.11.2026:** täsmennettiin, että ensimmäinen versio pysyy kehitysvaiheessa koko elinkaarensa ajan eikä siirry vakavaan tuotantokäyttöön. Rajattiin haarasuojaus ensimmäisen version ulkopuolelle; PR-menettely on vapaaehtoinen katselmoinnin ja ihmishyväksynnän väline. Automaattiset tarkistukset ja julkaisukohtaiset validoinnit säilyvät. Päivitettiin saavutettavuus-, RSS-, prompti- ja kehityskäytäntöjen nykytilakuvaukset.

- **0.12.106 – 30.11.2026:** palautettiin kehitystehtävien komponenttilabeleihin Projectin asetusten ja synkronointitoteutuksen mukainen viiden komponentin joukko (`automaatio`, `valvomo`, `lukija`, `etusivu`, `kehitysymparisto`). Täsmennettiin Status-, Priority- ja Component-kenttien synkronointi. Korjattiin virheellinen neljän komponentin kuvaus; toteutuksen asetuksia, skriptejä tai testejä ei muutettu.

- **0.12.105 – 30.11.2026:** korjattiin yhteisen tehtävävalinnan periaate aihevalinnasta tehtävävalinnaksi, erotettiin määräajan umpeutuminen tuottajan `failed`-tuloksesta ajon `timed_out`-lopputilaksi ja täsmennettiin hyväksyntää odottavan ylläpitotehtävän aktiivisen jonopaikan vapautus sekä hyväksynnän jälkeinen uusi suoritus. Määriteltiin ensimmäisen version deterministinen reiluus ilman määräaikaan perustuvia prioriteettiohituksia. Ei muutettu toteutusta, skeemoja, testejä, työnkulkuja, GitHub-asetuksia tai automaatioita.

- **0.12.104 – 30.11.2026:** harmonisoitiin A21:n jälkeiset yhteiset tehtävä-, ajo-, tila- ja tapahtumasopimukset. Tehtävän elinkaari erotettiin tuottajan tuloksesta, vastaanoton käsittelystä, ehdotuksen hyväksynnästä ja muutoksen tilasta; `waiting_approval` rajattiin vain tehtäviin, joiden suoritus aidosti odottaa hyväksyntää. Yhtenäistettiin Valvomon yleiskuva ja ajohistoria tehtäväluokkatietoisiksi, viitattiin yhteen kanoniseen tapahtumaluetteloon, täsmennettiin teknisten uusintojen ja uuden suorituksen `run_id`-säännöt sekä säilytettiin A20:n rajattu autonomia hyväksymiskriteereissä. Ei muutettu toteutusta, skeemoja, testejä, työnkulkuja, GitHub-asetuksia tai automaatioita.
- **0.12.103 – 30.11.2026:** yhtenäistettiin tehtäväluokkien yhteinen suoritus- ja vastaanottomalli: määriteltiin reilu yhteinen valinta ja uudelleenyritysten rajat, ylläpitotehtävän erillinen toimitus- ja tulosobjekti, yhteinen tilojen vastuunjako, kanoniset ylläpitotapahtumat sekä täsmälliseen muutossisältöön ja revisioon sidottu hyväksyntä. Selvennettiin, ettei seurantatehtävän RSS- ja raporttivaatimuksia sovelleta ylläpitotehtävään. Codexin GitHub-identiteetin erillinen tarkistus jätettiin ensimmäisen version ulkopuolelle.
- **0.12.102 – 30.11.2026:** synkronoitu A21:n ylläpitotehtävämalli koko vaatimusrakenteeseen: yhteinen tyypitetty tehtäväpyyntö, luokkakohtaiset pakolliset kentät, reilu yhteinen jono, erilliset ylläpitotulokset ja elinkaaritilat, vastaanoton luokkakohtaiset tarkistukset sekä hyväksyntä- ja Valvomo-vaatimukset. Erillinen Codexin GitHub-identiteetin tarkistus rajattiin ensimmäisen version ulkopuolelle.
- **0.12.101 – 30.11.2026:** kirjattiin hyväksytty A21:n ylläpitotehtävien tietomalli ja suoritusprosessi: yhteinen tyypitetty tehtäväpyyntömalli, ylläpitotehtävän ja suorituksen tunnisteet, käynnistystavat, reilu sarjallinen jonotus, elinkaaritilat, ensimmäisen version ylläpitotoimintojen rajaus, Codexin rooli ja oikeusrajat, GitHub Pull Request -hyväksyntä sekä Valvomon ylläpitohistorian tietotarpeet. A21 poistettiin avoimista suunnittelukysymyksistä. Toteutusta, skeemoja, GitHub-asetuksia, testejä, työnkulkuja tai automaatioita ei muutettu.

- **0.12.100 – 30.11.2026:** yhdistettiin käynnistys- ja tuottajapromptien versionhallintamallit yhteiseen `registry.json`-rekisteriin ja yhtenäiseen `.txt`-versiotiedostojen käytäntöön; määriteltiin erikseen käynnistyspromptien käyttöönoton täsmäytys ja tuottajapromptien revisiosidonnainen käyttö. Lisättiin A21 avoimeksi suunnittelukokonaisuudeksi ylläpitotehtävien tietomallista ja suoritusprosessista sekä korjattiin A20:n tilaa koskeva vanhentunut viittaus. Korjattiin vaatimusmäärittelyn otsikkonumerointia ja synkronoitiin suunnitelma sekä README. Varsinaisia promptitiedostoja, rekisteritietueita, skeemoja, toteutusta, testejä, työnkulkuja tai automaatioita ei luotu tai muutettu.

- **0.12.99 – 30.11.2026:** hyväksyttiin ohjelmistorepositorion versionhallittujen ja kopioitavien promptien malli: erilliset käynnistys- ja yhteiset peruspromptit, käyttötarkoituskohtaiset tunnisteet ja semanttinen versionumerointi, GitHubissa tarkasteltava ja esimerkiksi ChatGPT:n ajastettuun tehtävään kopioitava sisältö sekä muuttumattomaan ohjelmistorevisioon sidottu käyttö. Repositoriossa tehty päivitys ei muuta käytössä olevia ajastettuja tehtäviä automaattisesti. Valmiiksi koottavat promptikokonaisuudet jätettiin myöhempään kehitykseen. Varsinaisia promptitiedostoja, testejä, integraatioita, työnkulkuja tai automaatioita ei tässä muutoksessa luotu tai muutettu.

- **0.12.98 – 30.11.2026:** kirjattiin hyväksytty A20:n älykkään ylläpidon toimintamalli, mukaan lukien itsenäinen uusien lähteiden etsintä seurantatyyppien määrittelemissä rajoissa, yhteinen sarjallinen tehtäväjono, kolme toimintatasoa, rajatut itsenäiset muutokset, ihmisen hyväksyntää edellyttävät muutokset, auditointi, pakolliset deterministiset tarkistukset ja virheistä palautuminen. A20 poistettiin avoimista suunnittelukysymyksistä. A15:n Valvomoon lisättiin neljäs Ylläpito-näkymä, ehdotusten käsittelyhistorian esittäminen ja ensimmäisen version GitHub-pohjainen hyväksyntämenettely; myöhempi Valvomo-hyväksyntä sidottiin A19:n käyttöoikeusmalliin. Toteutusta, skeemoja, testejä, työnkulkuja, käyttöoikeuksia tai automaatioita ei muutettu.

- **0.12.97 – 30.11.2026:** kirjattiin hyväksytty A19:n myöhempi käyttöoikeusmalli: julkisen ja rajatun tiedon erottelu, erillinen rajatun aineiston tallennus, tunnistautumisen ja vähimpien oikeuksien periaatteet, salaisuuksienhallinta, auditointi sekä A16:n ja A18:n säilyvät rajapinnat. A19 poistettiin avoimista suunnittelukysymyksistä. Ensimmäisen version toimintoja, käyttöoikeuksia, tunnuksia tai automaatioita ei muutettu.

- **0.12.96 – 30.11.2026:** kirjattiin hyväksytty A16:n julkisten sisältöjen tietoturvatarkistusten malli vaatimuslukuun 11: koko julkisen repositorion ja Pages-julkaisuketjun kattavuus, tietoluokat ja tarkistusmenetelmät, löydösten vakavuudet, julkaisun estävät ehdot, poikkeusten rajaus, pakollinen julkaisuprosessin tarkistusjärjestys ja testausperiaatteet. A16 poistettiin avoimista suunnittelukysymyksistä. Skannereita, sääntöjä, testejä, työnkulkuja tai automaatioita ei toteutettu.


- **0.12.95 – 30.11.2026:** hyväksyttiin seurattavan yhdistelmän pysyvä `tracking_id`-tunniste, sen sisällyttäminen tehtäväpyyntöön ja kanoniseen ajotietueeseen sekä yhdistelmien näyttäminen ja suodattaminen Valvomossa. RSS-syötteiden nykyinen aihe–tehtävätyyppi-kohtainen nimeäminen säilytettiin; eri `tracking_id`-tunnisteiset yhdistelmät käyttävät samaa syötettä, jos niiden aihe ja tehtävätyyppi ovat samat.
- **0.12.94 – 30.11.2026:** kirjattiin hyväksytty A15:n Valvomon malli: yleiskuva, aihelista, ajohistoria, lähdetilastojen sijoittuminen, suodatus ja navigointi, URL-rakenne, julkisen vain luku -käyttöliittymän tietolähteet ja päivitys sekä koko Aiheseurainta koskeva saavutettavuusperiaate. Automaattisesti testattavat saavutettavuusvaatimukset priorisoidaan; näppäimistö- ja ruudunlukijakäytön käytännön testaus huomioidaan toteutuksessa mutta ei aseteta ensimmäisen version automaattiseksi hyväksymisehdoksi. A15 poistettiin avoimista suunnittelukysymyksistä. Käyttöliittymää, testejä, Pages-julkaisua tai automaatioita ei toteutettu.

- **0.12.93 – 30.11.2026:** kirjattiin hyväksytty A14:n yhteisen raportintekijän peruspromptin malli: tehtäväpyynnön ja ohjeiden lukemisjärjestys sekä etusijasäännöt, lähteiden ja epävarmuuden käsittely, virhetilanteiden rajat, toimituspaketin muodostaminen, ohjelmistorevisioon sidottu versionhallinta, tuottajariippumattomuus ja testauksen arviointiperiaatteet. A14 poistettiin avoimista suunnittelukysymyksistä. Varsinaista promptitiedostoa, testejä, integraatiota tai automaatiomuutoksia ei tehty.

- **0.12.92 – 30.11.2026:** kirjattiin hyväksytty A4:n tiedostoroolimalli: ohjelmistorevisioon sidotut yleiset roolityypit ja parametriskeemat, tehtävätyyppikohtaiset pysyvät `file_id`-tunnisteet, `status_requirements`- ja `max_count`-säännöt, roolien riippuvuudet, oletusarvojen ratkaiseminen `resolved_config`-snapshotiin sekä puuttuvien, ylimääräisten ja ristiriitaisten tiedostojen hylkääminen. A4 poistettiin avoimista suunnittelukysymyksistä. Skeemoja, validointikoodia, testejä, työnkulkuja tai automaatioita ei toteutettu.
- **0.12.91 – 29.11.2026:** kirjattiin hyväksytty A3:n raportoitavien havaintojen tehtävätyyppikohtainen kategoriarakenne ja elinkaari: pysyvät tunnisteet, nimet ja käyttörajat, yksi ensisijainen kategoria havaintoa kohti, tuntemattomien ja käytöstä poistettujen tunnisteiden validointi, historiallisten määrityssnapshotien säilyttäminen sekä kategorioiden muuttamisen ja käytöstä poistamisen säännöt. A3 poistettiin avoimista suunnittelukysymyksistä. Raportoitavat kategoriat pidettiin erillään laaduntarkistusten vakavuusluokista. Skeemoja, validointikoodia, testejä, työnkulkuja tai automaatioita ei toteutettu.

- **0.12.90 – 29.11.2026:** kirjattiin hyväksytty A2:n laaduntarkistusmalli: kahdeksan uudelleenkäytettävää tarkistustyyppiä oletusparametreineen, tehtävätyyppikohtainen valinta, ennen ajoa ratkaistava muuttumaton `resolved_config`, tarkistuskohtaiset parametriskeemat ja riippuvuuksien validointi sekä erilliset tuottajan laaduntarkistukset ja vastaanottajan tekniset tarkistukset. A2 poistettiin avoimista suunnittelukysymyksistä. Skeemoja, tarkistusten toteutusta, testejä, työnkulkuja tai automaatioita ei luotu tai muutettu.

- **0.12.89 – 29.11.2026:** kirjattiin hyväksytty A1:n skeemamalli: itsenäisten tietoaineistojen skeemaluettelo ja vastuut, yhteisten osaskeemojen käyttö, kenttien pakollisuus- ja null-säännöt, viittausten eheys, rakenteellisen ja toiminnallisen validoinnin työnjako, tietosopimusten semanttinen versiointi sekä formaattikohtaiset testausvaatimukset. A1 poistettiin avoimista suunnittelukysymyksistä. A5:n, A6:n, A7:n ja A8:n hyväksyttyjä tietomalleja ei avattu uudelleen. Skeematiedostoja, validointikoodia, testejä, työnkulkuja tai automaatioita ei toteutettu.

- **0.12.88 – 27.11.2026:** kirjattiin hyväksytty A18:n ohjelmisto- ja instanssirepositorion toimitusmalli suunnitteluperiaatteisiin. Määriteltiin yhteisen ohjelmiston ja instanssikohtaisten tietojen vastuunjako, GitHub Releases -jakelu, semanttinen versionumerointi ja muuttumattomaan commit-SHA:han kiinnittäminen, ylläpitäjän hyväksymät päivitykset, versioyhteensopivuus ja migraatiot, tietomuutokset huomioiva palautus sekä uuden instanssin aloituspohja. A18 poistettiin avoimista suunnittelukysymyksistä. Toteutusta, skeemoja, testejä, työnkulkuja tai automaatioita ei muutettu.

- **0.12.87 – 27.11.2026:** erotettiin avoimien suunnittelukysymysten ryhmäotsikoiden tunnisteet R1–R5 yksittäisten tehtävien A1–A20-tunnisteista. Yksittäisten tehtävien tunnisteita, sisältöä tai järjestystä ei muutettu. Synkronoitiin toteutussuunnitelma ja README.

- **0.12.86 – 27.11.2026:** kirjattiin yleinen periaate, jonka mukaan toiminnan muuttamiseen tarkoitetut numeeriset raja-arvot, aikavälit ja säilytysajat määritellään konfiguraatiossa, ellei niiden kiinteyttä ole erikseen hyväksytty. Täsmennettiin A17:n teknisten suorituslokien 90 päivän ja yksityiskohtaisen diagnostiikan 30 päivän säilytysajat keskitetyn säilytyspolitiikan oletusarvoiksi ja konfiguroitaviksi arvoiksi. Nimenomaisesti kiinteäksi hyväksytty 15 minuutin järjestelmätason tarkistusväli säilytettiin ennallaan. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.
- **0.12.85 – 27.11.2026:** kirjattiin hyväksytty A8:n lähdekohtaisten tilastojen malli pysyvään lähdetilastojen vaatimusosioon. Täsmennettiin yksittäisen avausyrityksen tunniste, idempotentti laskenta, lähde- ja kanavakohtainen koonti, avaus- ja ajokohtaiset onnistumisasteet, kanoniseen ajohistoriaan perustuva laskenta, konfiguroitavat tarkastelujaksot ja hälytysrajat sekä sovelluksen yleisen aikavyöhykkeen käyttö kaikissa aikarajauksissa. A8 poistettiin avoimista suunnittelukokonaisuuksista. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.12.84 – 27.11.2026:** täsmennettiin A7:n lähde-ehdotuksen tietomalli ja hyväksyttiin raportintuottajan valinnainen, perusteltu luotettavuusarvio erillisenä alustavana arviona; rekisterin virallinen luokitus säilyy erillisen ylläpitokäsittelyn vastuulla. Määriteltiin ehdotuksen alkuperä-, näyttö- ja perustelutiedot, ehdotuksen ja rekisteritunnisteiden erottelu, duplikaattien käsittely sekä hyväksynnän ja varmennetun rekisteriin siirron eri tilat. Hyväksyttiin lisäksi yleisen Codex-pohjaisen älykkään ylläpidon hybridiperiaate, jossa älykäs arviointi täydentää raportintuottajan työtä mutta ei korvaa deterministisiä tarkistuksia; ylläpitoajot kuuluvat samaan sarjalliseen tehtäväjonoon. A7 poistettiin avoimista suunnittelukokonaisuuksista ja A20 lisättiin yleisen ylläpitomallin jatkosuunnittelua varten. Toteutusta, skeemoja, testejä, automaatioita tai käyttöoikeuksia ei muutettu.

- **0.12.83 – 26.11.2026:** kirjattiin hyväksytty A5:n toimitusmetatietojen täydennetty malli pysyvään lukuun 10.2.5. Täsmennettiin kuusi tietoryhmää, lähde-, sisältökanava- ja tarkistusyritystietueet, havaintoyhteenveto, yksittäisten havaintojen erillinen tiedosto, pakollisuus- ja johdonmukaisuussäännöt sekä tuottajan ja vastaanottajan tietojen rajat. A5 poistettiin avoimista suunnittelukokonaisuuksista. Skeemat ja testit jäivät myöhempään toteutustyöhön.

i

- **0.12.82 – 26.11.2026:** korjattiin A6:n aikaleimasäännöt aiemmin hyväksytyn järjestelmätason aikavyöhykemallin mukaisiksi: kaikki Aiheseuraimen muodostamat ja tallentamat aikaleimat, myös `events.jsonl`-tapahtumien `occurred_at` ja RSS-itemin `pubDate`, esitetään muutettavan yleisen `timezone`-asetuksen paikallisena aikana ja numeerisella UTC-offsetilla. Oletus on `Europe/Helsinki`; aihe-, profiili- ja tehtävätyyppikohtaiset asetukset eivät voi ylikirjoittaa järjestelmän aikavyöhykettä. UTC:tä käytetään tarvittaessa vain sisäiseen ajanhetkien vertailuun.
- **0.12.81 – 26.11.2026:** hyväksyttiin A6:n vastaanottajan ajotietomallit: erotettiin tuottajan toimitusmetatiedot, kanoninen run.json-ajotietue ja append-only events.jsonl-tapahtumahistoria; määriteltiin erilliset tuottajan, vastaanoton, julkaisun ja ajon kokonaislopputilan näkökulmat, tunnisteiden tehtävät, tapahtumien perusrakenne ja tyyppiryhmät, aikaleima- ja järjestyssäännöt sekä ristiriitojen ja puuttuvien tietojen varovainen käsittely. A6 siirrettiin pysyväksi vaatimukseksi ja poistettiin avoimista suunnittelukokonaisuuksista. Lopulliset skeemat ja validointitoteutus jäivät myöhempään skeematyöhön. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.
- **0.12.80 – 26.11.2026:** hyväksyttiin A17:n historiatietojen säilytysmalli: kanoniset ajotietueet ja tapahtumahistoriat säilytetään pysyvästi, tavalliset tekniset lokit 90 päivää ja yksityiskohtainen diagnostiikka 30 päivää ajon päättymisestä, palautumisen väliaineistoa suojataan ja muut väliaineistot siivotaan tarpeen päätyttyä. Määriteltiin historian palautus- ja raportointikäyttö, poistojen pysyvä jäljitettävyys, säilytyspoikkeukset sekä keskitetyn versionoidun säilytyspolitiikan periaate. A17 siirrettiin pysyväksi vaatimukseksi ja poistettiin avoimista suunnittelukokonaisuuksista. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.12.79 – 26.11.2026:** hyväksyttiin A13:n toimituspakettien säilytysmalli: inboxin siivous vasta varmennetun arkistoinnin jälkeen, alkuperäispakettien toistaiseksi jatkuva säilytys append-only-arkistossa, palautumisen suojaus sekä kapasiteettipaineen hallittu pysäytys. A13 siirrettiin pysyväksi vaatimukseksi ja poistettiin avoimista suunnittelukokonaisuuksista. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.12.78 – 26.11.2026:** siirrettiin hyväksytyt A9–A12-kokonaisuuksien ratkaisut niiden pysyviin aihepiirilukuihin ja poistettiin A9–A12 aktiivisista avoimista suunnittelukokonaisuuksista. Avoimien suunnittelukysymysten luettelo rajattiin päätöksiin, joita tarvitaan ennen toteutussuunnitelman viimeistelyä ja toteutustikettien muodostamista. Toteutus-, testaus- ja käyttöönottotyöt erotettiin suunnittelupäätöksistä. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.


- **0.12.77 – 26.11.2026:** hyväksyttiin A12:n jonon ja uudelleenyritysten vaatimukset: vaihekohtaiset aikarajat ja yritysrajat, kasvava viive ja jitter, virheluokat, epäonnistuneen aiheen reilu uudelleenjonotus, idempotenssi, keskeytyksistä palautuminen, myöhäiset toimitukset, manuaalisen toiminnan rajat, arkistokaranteeni ja Valvomon havaittavuus. A11:n ja A12:n ratkaistut alatehtävät poistettiin avoimien tehtävien luettelosta; jäljelle jäävien tunnisteita ei muutettu. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.


- **0.12.76 – 26.11.2026:** hyväksyttiin A11:n ajojen käynnistämisen ja valinnan vaatimukset: yhteinen 15 minuutin tarkistus, erillinen tuottajan noutoajastus, manuaalisen käynnistyksen yhteiset säännöt, yhdistelmäkohtainen suoritusväli samassa seurattavan yhdistelmän määrityksessä, aikavyöhyke- ja aikavälirajat, reilu valinta, sarjallisuus sekä käynnistystapahtumien jäljitettävyys. Täsmennettiin, että ensimmäinen versio käyttää nykyistä Codex Connector -yhteyttä ilman erillistä tuotantotuottajan GitHub Appia. Toteutusta tai automaatioita ei muutettu.
- **0.12.75 – 25.11.2026:** hyväksyttiin A10.6:n käyttöönoton oikeus- ja suojaustestien tavoitemalli sekä periaate, että vaikeasti tai suhteettoman monimutkaisesti toteutettavat suojaukset voidaan siirtää myöhempään versioon. Turvallisuutta ei kierretä laajentamalla oikeuksia, vaan suojausta tarvitseva toiminto jätetään ensimmäisestä versiosta pois, kunnes sen turvallisuus voidaan todentaa. Lisäksi tarkennettiin A10.5:n ohjelmistojakelua: instanssin Actions voi kutsua ohjelmistorepon uudelleenkäytettäviä työnkulkuja tai ladata koodin lukitusta revisiosta ilman yhteisen koodin kopiointia instanssirepoon. Toteutusta, testejä tai GitHub-asetuksia ei muutettu.
- **0.12.74 – 25.11.2026:** hyväksyttiin A10.5:n Pages-julkaisun tavoitemalli: automaattinen ja manuaalinen käynnistys samoilla ehdoilla, yksilöityyn commit-revisioon sidottu rajattu artifact, pakolliset julkaisua estävät tarkistukset, julkaisujen sarjallisuus, julkisen sisällön jälkivarmennus sekä palautus uutena korjaavana commitina normaalin julkaisuketjun kautta. Lisäksi asetettiin vaatimus, että kaikki instanssirepossa tarvittavat Actions-työnkulut ja muu koodi ovat saatavilla ohjelmistoreposta asennus-, käyttöönotto-, päivitys- ja palautusohjeineen. Teknistä toteutusta, työnkulkuja, asetuksia tai testejä ei muutettu.

- **0.12.73 – 25.11.2026:** hyväksyttiin A10.4:n oikeuksien tavoitemalli: tuotantotuottajalle luodaan erillinen GitHub App, jonka kirjoitusoikeus rajataan `inbox`-haaraan; vastaanottajan tunnistautuminen erotetaan tuottajan Appista ja kehitysvaiheen Codex Connector -ylläpitoyhteydestä. Vastaanottajalle käytetään ensisijaisesti GitHub Actionsin rajattuja `GITHUB_TOKEN`-oikeuksia ja tarvittaessa omaa Appia. GitHub ruleseteillä rajataan haarapäivitykset, ja arkiston append-only-eheys tarkistetaan erikseen. Tekninen toteutettavuus, asetukset ja oikeustestit ovat avoinna. Toteutusta, tunnistautumisia, automaatioita tai GitHub-asetuksia ei muutettu.

- **0.12.72 – 25.11.2026:** päätettiin A10.3:ssa `main`- ja `arkisto`-haarojen suojausperiaatteet: poistaminen ja force push estetään; `main`-haaraan sallitaan suorat kehitysvaiheen kirjoitukset ja muutokset tarkistetaan, julkaisu edellyttää onnistunutta validointia, ja arkiston tuotantotietojen append-only-eheys varmennetaan erikseen. Tarkistusten ohitus rajattiin dokumentoituihin poikkeuksiin. Käyttäjä valtuutti avustajan tekemään kehitysvaiheessa muutoksia kaikkiin haaroihin; tämä ei muuta tuotantoroolien vastuunjakoa eikä arkiston tuotantohistorian muuttumattomuutta. GitHub-asetusten tekninen käyttöönotto ja Codex Connectorin oikeuksien varmennus jäivät avoimiksi. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.12.71 – 25.11.2026:** päätettiin A10.2:ssa raportintuottajan ja vastaanottajan kirjoitusvastuut: tuottaja toimittaa vain `inbox`-haaraan; vastaanottaja vastaa yksin `arkisto`- ja `main`-haarojen muutoksista. Korjattiin vanhat ristiriitaiset säilytys- ja Valvomon tietolähdekuvaukset. Täsmennettiin, että Codex Connectorin tekninen oikeusraja on varmennettava ennen tuotantokäyttöä ennen käyttöönottoa. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.12.70 – 25.11.2026:** muutettiin vastaanoton ja arkistoinnin vastuunjakoa: `inbox` sisältää vain käsittelemättömät toimitukset; kaikki käsitellyt toimitukset, sekä hyväksytyt että hylätyt, alkuperäispaketteineen ja täydellisine käsittelyhistorioineen arkistoidaan `arkisto`-haaraan. Arkisto sisältää myös käsittelyn välitulokset, validointihavainnot ja virhetiedot. Valvomo käyttää arkistohaaraa historiatietojen lähteenä. Arkistointi varmennetaan ennen inbox-toimituksen poistamista. `main`-haaraan julkaistaan toimituksista vain hyväksytyt RSS-itemit ja syötetiedostot. Tämä päätös korvaa version 0.12.69 säilytysmallin. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.12.69 – 25.11.2026:** täsmennettiin vastaanottohaaran säilytysperiaatetta: kaikki vastaanotetut toimituspaketit, myös hylätyt, säilytetään alkuperäisinä vastaanottohaarassa; vain hyväksytyt toimituspaketit kopioidaan lisäksi `main`-haaraan. Valvomon tulee näyttää myös hylättyjen toimitusten tilat, validointitulokset ja virhetiedot; niiden tekninen lukutapa ja esitysmuoto jätettiin A10:n jatkosuunnitteluun. Tämä säilytysmalli korvattiin versiossa 0.12.70.

- **0.12.68 – 25.11.2026:** hyväksyttiin RSS-syötteen identiteetin muodostaminen aiheen ja tehtävätyypin yhdistelmästä sekä aihe-/tehtävätyyppikohtainen hakemistorakenne `feeds/{topic_id}/{task_type_id}.xml`. Hyväksyttiin Pages-sivuston muodostaminen erillisessä rakennusvaiheessa vain hyväksytystä sisällöstä sekä hyväksytyn alkuperäisen toimituspaketin säilyttäminen myös `main`-haarassa auditointia varten. Synkronoitiin avoimien suunnittelukysymysten tunnisteet A-etuliitteisiksi, poistettiin ratkaistu A10.1 avoimista tehtävistä ja yhdenmukaistettiin luettelot toteutussuunnitelman kanssa. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.12.67 – 25.11.2026:** hyväksyttiin idempotenssin ja virhetilanteiden käsittelyperiaatteet, julkaisun repositoriotason ja julkisen saatavuuden erillinen varmennus sekä vastaanotto- ja julkaisuprosessin päästä päähän -hyväksymiskriteerit. Avoimien kohtien luettelosta poistettiin jo aiemmin hyväksytty 9.3 sekä nyt hyväksytyt 9.7–9.9. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.12.66 – 25.11.2026:** hyväksyttiin vastaanoton ja julkaisun työnkulun tilat ja poikkeustilat, vastaanotto- ja julkaisutyönkulkujen vastuut, julkaisun atomisen Git-commitin rajaus sekä myöhäisten toimitusten erillinen tapahtumakirjaus. Kohta 9.6 poistettiin avoimista kohdista. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.12.65 – 25.11.2026:** hyväksyttiin vastaanoton validoinnin tarkistusjärjestys ja keskeyttämisehdot, tunniste- ja revisiovastaavuudet, tiedostoluettelon rajaus (metadata.json ei sisälly omaan luetteloonsa), eheystarkistukset, XML/HTML/RSS-turvallisuus, keskinäiset viittaukset, virheiden pysyvyys ja uudelleenyritysten periaatteet sekä hyväksymisen raja. Korjattiin 9.4-päätöksen kanssa ristiriitainen vanha kuvaus raporttisisällön erillisistä tiedostoista. Kohta 9.5 poistettiin avoimista kohdista. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.12.64 – 24.11.2026:** hyväksyttiin toimituspaketin rajapinta: `metadata.json` kuvaa toimituksen ja sen tiedostot, `item.xml` sisältää koko raportin RSS-itemin `<content:encoded>`-elementissä eikä erillistä HTML-raporttitiedostoa toimiteta. Täsmennettiin tiedostojen rooli- ja polkuyksilöinti sekä korjaus- ja täydennysitemien suhde alkuperäiseen UUIDv4-GUIDiin; alkuperäistä julkaisua ei muuteta. Kohta 9.4 poistettiin avoimien kohtien luettelosta. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.12.63 – 24.11.2026:** hyväksyttiin raportin yhteinen HTML-perusrakenne, otsikkohierarkia, seuranta-aikavälin ja lähdeviitteiden esittäminen, saavutettavuuden periaatteet sekä aihekohtaisen sisältövaihtelun rajat. Sallittiin lisäksi merkittävien aikavälin ulkopuolisten uutisten ja aiemmasta raportista puuttuneiden olennaisten havaintojen erillinen, selvästi ajoitettu täydennysosio muuttamatta varsinaista seuranta-aikaväliä. Kohta 9.3 poistettiin avoimien kohtien luettelosta. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.12.62 – 24.11.2026:** hyväksyttiin kohdan 9.2 XML- ja HTML-yhteensopivuus: XML-kirjastolla muodostaminen, CDATA-käytäntö ja turvallinen osiointi, sallittujen HTML-elementtien ja attribuuttien lista, HTML:n hylkääminen ilman automaattista korjausta sekä kuvien rajaaminen jatkokehitykseen. Kohta 9.2 poistettiin avoimien kohtien luettelosta. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.12.61 – 24.11.2026:** hyväksyttiin RSS-itemin täydellinen elementtirakenne ja vakiojärjestys: `<title>`, `<guid isPermaLink="false">`, `<pubDate>`, valinnainen `<description>` ja `<content:encoded>`. Rajattiin muut RSS-elementit ja ylimääräiset attribuutit pois sekä määriteltiin `content`-nimiavaruuden ilmoittaminen item-elementissä. Kohta 9.1 poistettiin avoimien kohtien luettelosta; HTML:n yksityiskohtainen rakenne jäi kohtaan 9.3. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.12.59 – 24.11.2026:** päivitettiin avoimien teknisten asioiden luettelo vastaamaan 24.11. hyväksyttyjä RSS-itemin sisältösopimuksen ja UUIDv4-GUIDin ratkaisuja. Poistettiin GUIDin muodostus avoimista asioista ja rajattiin jäljellä oleva työ RSS-elementtien pakollisuuteen, HTML-rakenteen tarkempaan perusmuotoon, työnkulkujen toteutukseen, uudelleenyritysrajoihin ja käyttöönoton varmennuksiin. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.12.54 – 24.11.2026:** täsmennettiin RSS-julkaisemisen sääntöjä: toimitustiedosto sisältää yhden `<item>`-elementin, `<link>`-elementin puuttuminen on kiinteä sääntö ja lähteet linkitetään raportin sisällössä. Rajattiin vastaanottoprosessin avoin RSS-kohta jäljellä oleviin HTML-, GUID- ja elementtikohtaisiin yksityiskohtiin.

- **0.12.53 – 24.11.2026:** täsmennettiin RSS-itemin toimitusmuoto yhdeksi `<item>`-elementiksi ilman `<link>`-elementtiä ja määriteltiin lähteiden linkitys raporttisisällössä. Päätettiin aloittaa toteutus puhtaalta pöydältä käyttämättä vanhaa arkistoitua toteutusta; poistettiin vanhaan toteutukseen liittyvä inventaario- ja siirtymäkysymys avoimista suunnittelutehtävistä.

- **0.12.51 – 24.11.2026:** yhdenmukaistettiin avoimien suunnittelukysymysten koko luettelo täsmälleen toteutussuunnitelman kanssa. Päivitettiin erityisesti julkaisusuojauksen avoin kohta vastaamaan Codex Connector -mallia.

- **0.12.51 – 24.11.2026:** synkronoitiin avoimet vastaanottoa ja käyttöoikeuksia koskevat suunnittelukysymykset Codex Connector -toimitusmalliin. Poistettiin vanhentunut GitHub App -pohjaisen ensimmäisen version toimituskanavan kuvaus myös toteutuksen ulkopuolelle rajatuista asioista.

- **0.12.51 – 24.11.2026:** yhdenmukaistettiin repositorioiden dokumentoidut hakemistonimet englanninkielisiksi. Toimituspakettien poluksi määriteltiin `deliveries/{run_id}/{delivery_id}/`; samaa nimeämiskäytäntöä sovelletaan ohjelmisto- ja instanssirepositorion hakemistoihin. Repositorioiden todellista sisältöä tai toteutusta ei muutettu.

- **0.12.48 – 24.11.2026:** hyväksyttiin ensimmäisen version toimituskanavaksi ChatGPT:n ajastettu tehtävä ja Codex Connector. Käytännön testi vahvisti toimituksen erilliseen vastaanottohaaraan muuttamatta `main`-haaraa. Määriteltiin vastaanottohaaraksi `inbox` ja toimituspaketin polku; vastaanotto ja julkaisu erotettiin. Täsmennettiin, että Codex Connectorin oikeudet eivät rajaudu haaraan ja `main` on suojattava erikseen. Erillistä vastaanotto-GitHub Appia ei käytetä ensimmäisessä versiossa; käyttäjä on poistanut aiemman Appin. Toteutusta tai automaatioita ei muutettu.

- **0.12.47 – 24.11.2026:** hyväksyttiin ensimmäisen vaiheen julkinen instanssirepositorio ja GitHub Pages -julkaisu, vastaanotto- ja julkaisuhaarojen erottaminen sekä erillinen vain instanssirepoon asennettava GitHub App (Metadata read, Contents read/write). Täsmennettiin, että koko instanssirepon sisältö ja historia ovat julkisia ja että Contents-kirjoitusoikeus on repositoriotasoinen; julkaisuhaaran suojaus on toteutettava ja varmennettava erikseen. Toteutusta, repositoriota, Appia tai automaatioita ei luotu tai muutettu.

- **0.12.46 – 24.11.2026:** yhdenmukaistettiin vastaanottorajapinnan avoimen suunnittelukohdan sanamuoto toteutussuunnitelman kanssa ja korjattiin `main`-haaran nimen kirjoitusasu. Aiemmin hyväksyttyjä teknisiä ratkaisuja ei muutettu.

- **0.12.45 – 24.11.2026:** hyväksyttiin ensimmäisen version toimituskanavaksi GitHub Appin kautta tehtävä Git push erilliseen vastaanottohaaraan. Rajattiin erillinen HTTPS-vastaanottopalvelu ja käyttäjäkohtainen tunnistaminen ensimmäisen version ulkopuolelle. Täsmennettiin GitHub Appin teknisten oikeuksien tarkistaminen, vastaanoton ja hyväksymisen erottaminen, GitHub Actions -käsittely sekä myöhempiin versioihin jätettävät laajemmat tunnistus- ja integraatiomallit. Toteutusta, skeemoja, testejä tai automaatioita ei luotu tai muutettu.

- **0.12.44 – 24.11.2026:** hyväksyttiin rekisterin ulkopuolisten lähteiden ehdotusten lähdekohtainen rakenne, erillinen tallennuspolku, elinkaaren tilat, validointi ja ensimmäisen version GitHub-pohjainen ylläpitäjäkäsittely. Täsmennettiin lähdekanavakohtaisten avausyritysten tilastotietue, virheluokat, 30/90 päivän ja koko historian tarkastelujaksot, Valvomon tunnusluvut sekä toistuvien epäonnistumisten alustava nostokriteeri. Lähteiden automaattinen poistaminen tai käytöstä poistaminen tilastojen perusteella kiellettiin edelleen. Toteutusta, skeemoja, testejä tai automaatioita ei luotu tai muutettu.

- **0.12.43 – 24.11.2026:** hyväksyttiin tietomalli- ja skeematyön kuuden avoimen kohdan ehdotuspaketti: skeemahakemiston nelijako (`common`, `configuration`, `task`, `delivery`, `receiver`), tietomallikohtaiset pääskeemat ja tarkemmat validointiperiaatteet; raportoitavien havaintojen tehtävätyyppikohtaiset kategoriat; tiedostoroolien `parameters`-objektin yleissäännöt; valinnaisen `producer`-ryhmän rakenne; sekä vastaanottajan `run.json`- ja `events.jsonl`-tietomallien perusrakenne, tunnisteiden vastuut ja append-only-tapahtumahistorian säännöt. Aiemmin hyväksyttyjä laaduntarkistusten parametriperiaatteita täsmennettiin avoimien kohtien kuvauksessa. Skeemoja, toteutusta, testejä tai automaatioita ei luotu tai muutettu.

- **0.12.42 – 24.11.2026:** synkronoitiin avoimien suunnittelukohtien luettelo toteutussuunnitelman kanssa. Yhdistetty luettelo kattaa tietomallit ja skeemat, lähderekisterin, lähdetilastot, integraatiot, ajonhallinnan, raportintekijän, käyttöliittymät, siirtymän ja käyttöönoton. Aiemmin eri dokumenteissa erillisinä esitetyt aiheet yhdenmukaistettiin.

- **0.12.41 – 24.11.2026:** hyväksyttiin raportoitavien havaintojen erillinen tietomalli ja erottaminen laaduntarkistusten havainnoista, toimituskohtaiset tunnisteet, tehtävätyyppikohtaiset kategoriat, lähde- ja kanavaviittaukset sekä valinnainen `findings.json`. Hyväksyttiin tiedostoroolien pysyvät tunnisteet, tulostilakohtainen `required` / `optional` / `forbidden`-malli, toimitettujen tiedostojen luettelo, pakolliset tiedostokoot ja SHA-256-tiivisteet, polkujen turvallisuussäännöt, tulostilojen toimitusvaatimukset sekä vastaanottajan validointivaiheet ja virheluokat. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.12.40 – 24.11.2026:** hyväksyttiin laaduntarkistusten `parameters`-objektin yleiset tietotyyppi- ja validointisäännöt, tyhjän objektin käyttö asetuksettomassa tarkistuksessa, tarkistuskohtaiset skeemat ja oletusarvot, tuntemattomien parametrien hylkääminen, tunnisteiden yksilöllisyys ja pysyvyys, tarkistusmäärittelyn versioinnin sitominen tehtävätyypin määrityksen revisioon, pakollisten ja valinnaisten tarkistusten kirjaamissäännöt sekä määrittelyn, suorittamisen ja validoinnin vastuut. Hyväksyttiin myös toimituspaketin tehtävätyyppikohtainen sisältö, metatietojen ja sisältötiedostojen erottaminen, suhteelliset tiedostoviittaukset sekä vastaanottajan eheysvalidointi ilman tuottajan aineiston muuttamista. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.
- **0.12.39 – 24.11.2026:** hyväksyttiin tietomalli- ja skeematyön yhteiset ratkaisut: skeemojen nelijako, yhteisten osaskeemojen periaate, laaduntarkistusten määritystietueen kentät (`check_id`, `name`, `description`, `required`, `parameters`), tarkistustunnisteiden pysyvyys- ja uudelleenkäyttösäännöt sekä laaduntarkistusten toiminnallisen validoinnin erottaminen rakenteellisesta skeemavalidoinnista. Täsmennettiin, että skeemojen automaattiset testit kuuluvat CI-tarkistuksiin. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.
- **0.12.38 – 24.11.2026:** yhdenmukaistettiin avoimien suunnittelukysymysten luettelo hyväksyttyjen päätösten kanssa. Poistettiin jo ratkaistu lähderekisterin ulkopuolinen lähdehaku avoimista kysymyksistä ja täsmennettiin, mitkä laaduntarkistusten tietomallin osat on päätetty ja mitkä skeema- ja määritysrakenteet ovat yhä avoinna. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.
- **0.12.37 – 24.11.2026:** hyväksyttiin yksittäisen laaduntarkistuksen ajokohtaisen tietueen kentät (`check_id`, `result`, `checked_at`, `findings`, `notes`, `reason`), viisi tulosluokkaa, havaintojen vakavuusluokat ja kirjaamissäännöt. Täsmennettiin vaadittujen tarkistusten kattavuus sekä tehtävätyypin määrityksen, raportintuottajan ja vastaanottajan vastuut. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.
- **0.12.36 – 24.11.2026:** hyväksyttiin, että yksittäiset laaduntarkistukset määritellään tehtävätyypin määrityksessä ja niiden ajokohtaiset tulokset tallennetaan tuottajan toimitusmetatietoihin. Tarkistusten määrittely erotetaan siten toteutuneiden tulosten kirjaamisesta; tarkat kentät ja tulosarvot jätettiin avoimiksi. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.
- **0.12.35 – 23.11.2026:** hyväksyttiin Havainnot ja laadunvarmistus -tietoryhmän kahden osan rakenne: raportoitavien havaintojen yhteenveto sekä raportintuottajan tekemien laaduntarkistusten tulokset. Rajattiin tuottajan tulostila kolmanteen tietoryhmään ja vastaanottajan validointi-, hyväksyntä- ja julkaisutilat tämän ryhmän ulkopuolelle. Tehtävätyypin määritys määrittelee vaadittavat laaduntarkistukset; tarkat kentät ja tulosarvot jäivät avoimiksi. Toteutusta, skeemoja tai automaatioita ei muutettu.
- **0.12.34 – 23.11.2026:** hyväksyttiin kanavakohtaisen tarkistusyrityksen vähimmäistiedoiksi ajankohta, tulos, tieto uuden tai tehtävän kannalta relevantin sisällön löytymisestä, saatavilla oleva tekninen tulos sekä virhe- ja huomiotiedot. Erotettiin teknisen tarkistuksen onnistuminen sisällöllisestä tuloksesta; onnistunut tarkistus ilman uutta sisältöä ei ole epäonnistuminen. Tarkka kenttärakenne ja sallitut tulosarvot jäivät avoimiksi. Toteutusta, skeemoja tai automaatioita ei muutettu.
- **0.12.33 – 23.11.2026:** hyväksyttiin Lähdetarkistukset-ryhmän alustava kolmen osan rakenne: käytetyt lähteet, käytetyt sisältökanavat sekä kanavakohtaiset tarkistusyritykset tuloksineen. Rekisterin ulkopuoliset lähteet kuvataan erillisinä toimituskohtaisina lähteinä. Yksittäisten kenttien ja tarkkojen tulosluokkien määrittely jätettiin jatkokeskusteluun. Toteutusta, skeemoja tai automaatioita ei muutettu.
- **0.12.32 – 23.11.2026:** hyväksyttiin Tuottajan tulos -ryhmän kentiksi `status`, `started_at` ja `completed_at`. Määriteltiin tuottajan tulostilan sallitut arvot, aikaleimojen esitystapa ja se, ettei vastaanottaja päättele puuttuvasta toimituksesta tuottajan tulosta.
- **0.12.31 – 23.11.2026:** hyväksyttiin toimitusmetatietojen Tehtävän kuvaus -ryhmän ainoaksi omaksi kentäksi `period`, jonka rakenne vastaa tehtäväpyynnön `from`- ja `to`-arvoja. `topic_id` ja `task_type` säilyvät vain Tunnisteet ja versiot -ryhmässä, eikä niitä kopioida toiseen ryhmään.
- **0.12.30 – 23.11.2026:** hyväksyttiin tuottajan toimitusmetatietojen tunnisteet ja versiot -ryhmän kentät: `schema_version`, `run_id`, `delivery_id`, `topic_id`, `task_type`, `software_revision` ja `instance_revision`. Täsmennettiin tunnisteiden omistajuus sekä se, ettei vastaanottajan `attempt_id` kuulu tuottajan metatietoihin. Muut tietoryhmät ja niiden kentät jäivät avoimiksi. Toteutusta, skeemoja tai automaatioita ei muutettu.
- **0.12.29 – 23.11.2026:** hyväksyttiin tuottajan toimitusmetatietojen kuusi sisällöllistä tietoryhmää: tunnisteet ja versiot, tehtävän kuvaus, tuottajan tulos, lähdetarkistukset, havainnot ja laadunvarmistus sekä valinnaiset tuottajan tiedot. Ryhmittely ei vielä lukitse yksittäisiä kenttiä tai niiden pakollisuutta. Vastaanottajan käsittelytilat rajattiin edelleen tuottajan metatietojen ulkopuolelle. Toteutusta, skeemoja tai automaatioita ei muutettu.
- **0.12.28 – 23.11.2026:** hyväksyttiin tuottajan toimitusmetatietojen, vastaanottajan kanonisen ajotietueen ja vastaanottajan append-only-tapahtumahistorian erottaminen kolmeksi toisiinsa viitatuksi tietokokonaisuudeksi. Täsmennettiin, että tarkat kentät, tapahtumatyypit ja viittaukset ratkaistaan myöhemmässä teknisessä suunnittelussa. Toteutusta, skeemoja tai automaatioita ei muutettu.
- **0.12.27 – 23.11.2026:** hyväksyttiin ajon, tuottajan toimituksen ja vastaanottajan käsittely-yrityksen erilliset tunnisteet (`run_id`, `delivery_id`, `attempt_id`), alkuperäisen RSS-GUIDin deterministinen muodostaminen `run_id`-tunnisteesta (myöhemmin korvattu versiolla 0.12.58 vastaanottajan luomalla UUIDv4-tunnisteella), vastaanottajan laskema SHA-256-tiiviste kanonisoidusta toimitussisällöstä sekä kaksois- ja ristiriitaisten toimitusten käsittelysäännöt. Määriteltiin myös, milloin validoinnissa hylätyn toimituksen voi korvata toisella toimituksella. Toteutusta, skeemoja tai automaatioita ei muutettu.
- **0.12.26 – 23.11.2026:** hyväksyttiin RSS-julkaisun ja kanonisen ajotietueen tallentaminen samaan instanssirepositorioon ja niiden atominen päivitys yhdellä Git-commitilla. Määriteltiin varmennukseen perustuva palautuminen keskeytyneistä ja osittain onnistuneista tallennuksista, saman toimituksen idempotentti uudelleenkäsittely, yrityskohtaisten tapahtumien säilyttäminen, ristiriitaisten tunnisteiden hylkääminen sekä myöhäisen toimituksen rajattu jälkikäsittely. RSS-itemit ja ajotietueet pysyvät erillisinä tietokokonaisuuksina; toteutusta tai automaatioita ei muutettu.
- **0.12.25 – 23.11.2026:** hyväksyttiin yhteisen tarkistustyönkulun kiinteäksi tarkistusväliksi 15 minuuttia. Täsmennettiin, että väli koskee tehtäväjonon ja aktiivisen tehtävän määräajan tarkistamista eikä muuta aihe- ja tehtävätyyppikohtaisia suoritusvälejä. Kirjattiin GitHub Actionsin ajastusviiveitä ja mahdollisia käynnistymättä jäämisiä koskeva rajoitus. Nykyisiä automaatioita tai niiden ajastuksia ei muutettu.
- **0.12.23 – 23.11.2026:** hyväksyttiin rekisterin ulkopuolisten lähteiden käytön ja rekisteröinnin erilliset asetukset (`source_discovery` ja `source_registry_addition`), niiden yhdistäminen tehtävätyypin oletuksista profiilien kautta aihekohtaisiin asetuksiin, muuttumattoman `instance_revision`-snapshotin säilyttäminen, ajon jälkeinen ehdotusten käsittely, automaattisen rekisteröinnin validointi ja duplikaattien esto sekä uusien lähteiden `unassessed`-luotettavuusluokitus ja alkuperä-/löytämistietojen säilyttäminen. Skeemoja tai toteutusta ei luotu tässä suunnittelumuutoksessa.
- **0.12.22 – 23.11.2026:** hyväksyttiin yhteisen lähderekisterin ja sisältökanavien tarkempi tietosisältö, yksilölliset tunnisteet, teknisten saavutettavuustietojen lähde- ja kanavatasot, tehtävätyypin oletus- ja pakolliset lähde–kanava-parit sekä aihekohtaiset `inherit`-, `extend`- ja `replace`-toimintatavat, niiden järjestys- ja yhdistämissäännöt sekä validointiperiaatteet. Raportintuottajan mahdollisuus käyttää rekisterin ulkopuolisia lähteitä ja niiden automaattinen rekisteröinti jätettiin erikseen ratkaistavaksi. Skeemoja tai toteutusta ei luotu tässä suunnittelumuutoksessa.
- **0.12.21 – 23.11.2026:** hyväksyttiin JSON Schema Draft 2020-12 -skeemojen vastuut ja hakemistorakenteen periaatteet, yhteisten osaskeemojen käyttö, skeemojen ja toimitus-/ajotietosopimusten erottelu, skeemojen semanttinen versiointi, tuntemattomien kenttien hylkääminen, vaiheittainen rakenteellinen ja toiminnallinen validointi, virheiden raportointi, Markdown-ohjeiden erilliset tarkistukset sekä kiinnitetyn validointikirjaston ja kattavan skeematestauksen periaatteet. Skeematiedostoja tai validointitoteutusta ei vielä luotu.
- **0.12.20 – 23.11.2026:** hyväksyttiin teknisen saavutettavuuden tietojen jako lähde-, kanava- ja ajohistoriatasolle. Lähdetaso kuvaa julkaisijan tai verkkopalvelun yleisiä ominaisuuksia ja rajoitteita, kanavataso yksittäisen sisältövirran teknisiä ominaisuuksia, ja ajohistoria toteutuneita tarkistustuloksia. Pysyvää, nopeasti vanhenevaa saavutettavuusarvosanaa ei ylläpidetä.
- **0.12.19 – 23.11.2026:** hyväksyttiin lähteen valinnainen oletusaikavyöhyke ja sen määrityksen peruste sekä sisältökanavan mahdollisuus tarkentaa aikavyöhykettä. Sisällön oma aikaleima tai tapahtumapaikan aikavyöhyke on ensisijainen, kun se on luotettavasti tiedossa; epävarmoja aikavyöhykkeitä ei päätellä.
- **0.12.18 – 22.11.2026:** täsmennettiin, että yhteinen lähderekisteri tukee saman lähteen erillisiä sisältökanavia omine vakaine tunnisteineen ja osoitteineen. Kanavat liittyvät samaan lähteeseen, mutta ne voidaan valita ja arvioida tehtäväkohtaisesti erikseen.
- **0.12.17 – 22.11.2026:** hyväksyttiin yhteinen lähderekisteri sekä tehtävätyypin oletuslähteiden ja aiheen sekä tehtävätyypin yhdistelmäkohtaisten lähdemääritysten malli. Aihekohtainen määritys voi periä, täydentää tai korvata oletuslähdelistan; tehtävätyypin pakolliset lähteet säilyvät korvaamisesta huolimatta.

- **0.12.16 – 22.11.2026:** hyväksyttiin määritysten ja toimituksen JSON Schema Draft 2020-12 -skeemakokonaisuuden periaatteet, tehtävätyyppikohtaiset asetusskeemat, tehtävätyyppiin sidotut profiilit, Markdown-ohjeiden erillinen validointi sekä tehtäväpyynnön rakenteisten aineistojen `inputs`-viittaukset. Lähderekisterin aihekohtainen rajaus jätettiin erikseen keskusteltavaksi.

- **0.12.15 – 22.11.2026:** täsmennettiin yhteisen peruspromptin paikka tehtäväpyynnön ohjejärjestyksessä ja yhdenmukaistettiin lähdehavaintojen tietosisältö sekä Valvomon lähdetilastojen vaatimukset.

- **0.12.14 – 22.11.2026:** täsmennettiin tehtäväpyynnön yhteisen raportintekijän peruspromptin viittaus ja ohjeiden järjestys, seuranta-aikavälin puoliksi avoin tulkinta, lähdekohtaiset avausyritysten mittarit sekä Valvomon lähdetilastot ja hallittu käytöstä poistamisen arviointi.

- **0.12.13 – 22.11.2026:** kirjattiin tehtävätyypin, määritysprofiilien ja aihekohtaisten määritysten kolmitasoinen malli, niiden yhdistämisjärjestys, suojatut asetukset, skeemavalidointi, muuttumaton resolved_config-snapshot sekä virheellisten määritysten käsittely. Profiilien rekursiiviset riippuvuudet ja dynaamiset yhdistämismekanismit rajattiin pois.

- **0.12.12 – 22.11.2026:** määriteltiin tuottajan tuloksen, vastaanottajan käsittelyn ja ajon lopputilan erottelu sekä aktiivisen tehtävän vapauttamisen ehdot. Uudelleenyritysten määrät ja muut vastaavat käsittelyrajat päätettiin konfiguroitaviksi; niitä ei kovakoodata.

- **0.12.11 – 22.11.2026:** hyväksytty tehtäväpyynnön ylätason tietorakenne ja kenttien määrittelyperiaatteet: pakollinen semanttinen schema_version, yksilöllinen run_id, ohjelmisto- ja instanssirevisiot, aikaväli ja määräajat, RSS-historian viittaus, järjestetyt profiili- ja ohjeviittaukset sekä valmiiksi ratkaistu resolved_config. Määrittelemättömät ylimääräiset kentät hylätään.

- **0.12.10 – 22.11.2026:** hyväksytty myöhäisen toimituksen käsittelyn esittäminen erillisinä, aikajärjestyksessä säilyvinä vastaanottajan tapahtumina. Määräajan ylitys, myöhäinen vastaanotto, validointi, hyväksyntä/hylkäys ja mahdollinen julkaisu säilyvät erillisinä tietoina; myöhempi tapahtuma ei korvaa aiempaa.

- **0.12.9 – 22.11.2026:** täsmennetty, että myöhäinen hyväksytty tuottajan toimitus täydentää jo muodostettua kanonista ajotietuetta erillisenä tuottajan tuloksena eikä korvaa vastaanottajan aiemmin kirjaamia määräajan ylityksen ja toimituksen puuttumisen havaintoja.

- **0.12.8 – 22.11.2026:** hyväksytty rajattu myöhäisten toimitusten jälkikäsittely: määräajan jälkeen saapunut tulos voidaan validoida ja julkaista alkuperäiselle `run_id`-ajolle, jos myöhempää saman aiheen ja seurantatyypin ajoa ei ole käynnistetty. Myöhäinen toimitus ei muuta myöhempien ajojen tietoja tai tiloja, ja määräajan umpeutuminen sekä myöhäinen vastaanotto kirjataan erillisinä tapahtumina.

- **0.12.7 – 22.11.2026:** täsmennetty, että tehtävän muodostus, määräajan valvonta ja toimituksen vastaanotto/käsittely koordinoidaan yhteisen instanssikohtaisen sarjallisuuden hallinnan kautta, vaikka rinnakkaisten raportointitehtävien varaus- ja lukitusmekanismia ei tarvita.

- **0.12.6 – 22.11.2026:** yhtenäistetty turvallisuus- ja eheysvaatimukset koko instanssin kattavaan sarjalliseen käsittelyyn sekä täsmennetty kaksoistoimitusten ja -julkaisujen eston periaate.
- **0.12.5 – 22.11.2026:** erotettu tuottajan toimittama tulos vastaanottajan ylläpitämästä ajotietueesta ja ajonhallintatiedoista. Valvomon on ilmaistava tietojen alkuperä ja näytettävä tuottajan tulos puuttuvana, jos toimitusta ei saatu.
- **0.12.4 – 22.11.2026:** hyväksytty ensimmäisen version sarjallinen tehtävänkäsittely: kerrallaan on enintään yksi aktiivinen tehtävä, seuraava käynnistyy vasta edellisen ratkettua, eikä eri aiheiden rinnakkaisuutta tai siihen liittyvää varaus-/lukitusmekanismia toteuteta.
- **0.12.3 – 22.11.2026:** täsmennetty ajotietueen muodostamisen vastuunjakoa: vastaanottava järjestelmä muodostaa jokaisesta käynnistetystä ajosta tietueen myös silloin, kun tuottaja ei toimita tulosta määräaikaan mennessä. Tällöin vastaanottaja merkitsee tietueen `failed`-tilaiseksi ja kirjaa vain todennettavissa olevan epäonnistumisen syyn.
- **0.12.2 – 22.11.2026:** täsmennetty tehtävän jäljitettävyyttä erillisillä ohjelmisto- ja instanssidatan revisioilla sekä repositoriokohtaisilla tiedostoviittauksilla.
- **0.12.1 – 22.11.2026:** täsmennetty Valvomon ja RSS-lukijan instanssikohtaisuus: käyttöliittymien yhteinen koodi kuuluu jaettavaan ohjelmistoon, mutta näkymät käyttävät vain oman instanssin tietoja. Hyväksytty molempien käyttöliittymien julkisuus ensimmäisessä versiossa ilman kirjautumista; julkisiin tietolähteisiin ei saa sisällyttää salaisuuksia tai yksityisiä tietoja.
- **0.12.0 – 22.11.2026:** lisätty vaatimus jaettavan yhteisen ohjelmiston ja erillisten instanssikohtaisten tietojen erottelusta. Määritelty ohjelmiston riippumattomuus instanssin repositoriosta ja tiedostopoluista sekä instanssin ohjelmistoversion kiinnittäminen ja hallittu päivittäminen. Täsmennetty, ettei ohjelmiston julkinen jakelu edellytä instanssidatan julkisuutta eikä ensimmäinen versio vaadi monen instanssin palvelualustaa.
- **0.11.0 – 21.11.2026:** päätetty julkaista myös `partial`-tilassa syntyvät validoidut raportit. Raportissa kuvataan avoimesti seurannan puutteet ja niiden syyt. Julkaistuja RSS-itemeitä ei päivitetä jälkikäteen; olennaiset täydennykset ja korjaukset julkaistaan uusina itemeinä, jotka viittaavat alkuperäiseen raporttiin. Raportintuottaja lukee aiemmat raportit ja välttää toiston ilman olennaista uutta tietoa.
- **0.10.0 – 20.11.2026:** yksinkertaistettu toimintamalli hyväksytty suunnittelun pohjaksi. Yksi käynnistys käsittelee enintään yhden aiheen; batch-ajot ja niiden tunnisteet sekä keskeytyksistä palautumisen erityislogiikka poistettu ensimmäisen version vaatimuksista. Aihevalinta yksinkertaistettu erääntymiseen ja odotusaikaan perustuvaksi. Ajohistorialle määritelty yksi kanoninen tallennusratkaisu ja erillinen tietovarasto vain perustellusta tarpeesta. Osittaisen seurannan tallennus säilytetty, mutta osittaisten raporttien julkaiseminen sekä ulkoiset ilmoitukset siirretty myöhempään vaiheeseen. Valvomo rajattu kolmeen perusnäkymään ja hyväksymiskriteerit kirjoitettu uudelleen.
- **0.9.1 – 20.11.2026:** täsmennetty, ettei GitHub ole vaatimusmäärittelyssä ajotietojen pakollinen tietovarasto. Määritysten ja RSS-julkaisujen hallinta voidaan pitää GitHubissa, mutta ajotietojen säilytysratkaisu jätetään tietosuoja-, käyttöoikeus- ja historiatarpeiden perusteella toteutussuunnitteluun.
- **0.9.0 – 20.11.2026:** poistettu yleisestä vaatimusmäärittelystä ChatGPT-toteutuksen yksityiskohtaiset ohjeet. Tuottajakohtaiset asetukset, kehotteet ja niiden versionhallinta rajattu kunkin integraation omaan dokumentaatioon. Täsmennetty yhteisen tulossopimuksen ja tuottajakohtaisten ohjeiden vastuunjako.
- **0.8.0 – 20.11.2026:** lisätty konfiguraatioihin ja seurantatilaan perustuva dynaaminen aihevalinta, usean yhteensopivan aiheen käsittely samassa ajokerrassa, ajokerran ja aihekohtaisten ajojen erottelu, reilu jonotus, Aiheseuraimen omat resurssirajat, jatkamispäätökset sekä keskeytyksestä palautuminen.
- **0.7.1 – 20.11.2026:** täsmennetty tuottajan tuloksen ja vastaanottavan järjestelmän käsittelytilojen erottelu, ajotietueen muodostuminen myös puuttuvan tuottajavastauksen tilanteessa, tuloksen tilaluokat, tietosopimuksen pakolliset kentät sekä tietojen vastuutahot.
- **0.7.0 – 20.11.2026:** muutettu vaatimusmäärittely tuottajariippumattomaksi. Raporttituottajaksi hyväksytään myös ihminen; raportin tuottaminen, toimittaminen, validointi ja julkaiseminen erotettu toisistaan. Täsmennetty tietosopimuksen versiointi, valinnaiset tuottajametatiedot, määritysten eheys, rinnakkaisten ajojen hallinta, palautuminen, tietosuoja, käyttöoikeudet, jäljitettävyys ja avoimien teknisten kysymysten rajaus.
- **0.6.0 – 20.11.2026:** päätetty käyttää kehitystehtävien käyttöliittymänä GitHub Projectsia. Oma Kanban-käyttöliittymä, JSON-välimuisti ja niiden automaatiot rajattu pois; Status- ja Priority-kentät johdetaan issue-labeleista ja riippuvuudet hallitaan GitHubin natiiveina suhteina.
- **0.5.0 – 20.11.2026:** lisätty alun perin Kehitysjonon päivittyvän JSON-välimuistin ja GitHubin natiivien riippuvuuksien vaatimukset sekä konfiguroitavat ulkoiset ilmoitukset ja niiden turvallisuus- ja tilaseuranta.
- **0.4.0 – 20.11.2026:** palautettu ajastettujen ChatGPT-käynnistyskehotteiden tehtäväkohtainen versionhallinta. Määritelty muuttumattomat versiotiedostot, tehtävärekisteri, ChatGPT:ssä käytössä olevan version erillinen vahvistaminen sekä ajon alun versiotarkistus.
- **0.3.0 – 20.11.2026:** lisätty ajojen rakenteiset ajotiedot RSS-itemin rinnalle, Valvomo ensisijaiseksi käyttöliittymäksi sekä Valvomon tietotarpeet, näkymät ja historiatiedot. RSS-lukija ja Kehitysjono säilytetty toissijaisina käyttöliittyminä. Täsmennetty yhteinen ajoprosessi, aihekohtaiset ajotiheydet ja näytösseurannan asema samanarvoisena aiheena. Täsmennetty, että siirtomekanismi ja tekninen toteutus ratkaistaan myöhemmin.
- **0.2.0 – 20.11.2026:** ensimmäinen vaatimusluonnos: ChatGPT-toimintamalli, yksinkertaisuusperiaate, yhteinen ja aihekohtainen konfiguraatio, seurantatyypit ja raporttipohjat, yhden RSS-itemin rajapinta, muuttumaton RSS-historia, GitHubin validointi ja virhetilanteet.


## Ajastusten koskemattomuus ja tuottajan toimivaltaraja

Raportintuottaja on sisällön tuottaja, ei ajastusten tai automaatioiden ylläpitäjä. Se ei saa luoda, muuttaa, keskeyttää, jatkaa, poistaa käytöstä tai poistaa ChatGPT:n ajoitettuja tehtäviä eikä ulkoisia automaatioita. Kielto koskee myös tuottajan omaa ajoitettua tehtävää ja ajon jälkeisiä automaattisia käsittelyjä. Virhe, no-op, toimituksen epäonnistuminen tai taustalla havaittu automaatiotapahtuma ei anna oikeutta muuttaa ajastusta eikä osoita, että ajastus olisi muuttunut.

Tuottajan loppuraportti kuvaa vain oman ajon tuloksen sekä todennetut Aiheseuraimen toimitus-, vastaanotto- ja julkaisutilat. Se ei saa päätellä ajastuksen tilaa eikä väittää sitä aktiiviseksi tai keskeytetyksi ilman luotettavaa tilatietoa. Se ei myöskään kehota aktivoimaan ajastusta uudelleen osana normaalia raporttia. Havaittu ajastuksen keskeytys kirjataan erilliseksi ylläpitäjälle tarkoitetuksi huomioksi; tilan palauttaminen kuuluu käyttäjälle.

ChatGPT:n ajastettujen tehtävien tila tarkistetaan ja sitä hallitaan ChatGPT:n Scheduled-näkymässä. Tuottajaprompti ei voi taata, ettei alustan oma taustatoiminto muuta tehtävän tilaa; se voi ainoastaan rajata tuottajan oman toiminnan ja raportoinnin. Jos tehtävä on jo keskeytetty, käyttäjän on tarkistettava ja tarvittaessa jatkettava sitä käyttöliittymästä.


## 0.12.132 RSS-syötteissä ei käytetä link-elementtejä — 5.12.2026

- RSS-syötteessä ei saa esiintyä RSS:n `<link>`-elementtiä eikä Atomin `atom:link`-elementtiä missään kohdassa.
- Lähteiden URL-osoitteet kuuluvat raportin HTML-sisällön `<a>`-elementteihin `content:encoded`-kentässä.
- `content:encoded` sisältää HTML-fragmentin XML-tekstinä enkoodattuna. Esimerkiksi HTML:n `<p>` näkyy raaka-XML:ssä muodossa `&lt;p&gt;`; XML-jäsennin palauttaa sen tekstiksi `<p>`. Tämä ei ole kaksinkertaista enkoodausta eikä CDATA-aluetta.
- RSS:n kanavassa säilytetään `generator` ja `lastBuildDate`. Vanhoista syötteistä poistetaan RSS- ja Atom-linkkielementit seuraavan julkaisukäsittelyn yhteydessä, aiempia item-sisältöjä muuttamatta. XML sarjoitetaan sisennettynä ja rivitettynä.

## 0.12.129 Tyhjien arkistojen käsittely jonotuksen validoinnissa

- Arkistohaaran tyhjyys on sallittu alkutila eikä saa estää aktiivisen tehtävän validointia tai seuraavan tehtävän jonotusta.
- Shellin tiedostokuvioiden on tuotettava nolla iteraatiota, kun arkistossa ei ole vastaavia tiedostoja. Jonotuksen validointifunktio ottaa `nullglob`-asetuksen käyttöön ennen arkistotiedostojen läpikäyntiä.
- Tyhjän arkistohaaran regressiotesti lisätään työnkulun sopimustesteihin. Korjaus varmennetaan CI:ssä ja seuraavassa normaalissa cron-ajossa; tuotantotyönkulkua ei käynnistetä manuaalisesti.


## 0.12.134 RSS-uusintajulkaisun XML-muotoiluvälien vertailu — 5.12.2026

- RSS-itemin GUID-sisältövertailu poistaa `content:encoded`-kentän lopusta XML-sarjoituksen lisäämän tyhjän rivinvaihto- ja sisennysvälilyönnin ennen tiivisteen laskemista.
- Tämä muotoiluväli voi syntyä syötteen aiemmassa käsittelyssä eikä ole osa HTML-fragmentin merkityksellistä sisältöä. Vertailu ei muuta julkaistua itemiä.
- Saman GUIDin todellinen sisältömuutos hylätään edelleen. Regressiotesti kattaa loppuun lisätyn XML-muotoiluvälin.
- HTML-entiteettien normalisointi säilytetään, mutta se ei ollut tämän tuotantovirheen juurisyy.

## 0.12.135 RSS-itemin HTML-whitespace-vertailu — 5.12.2026

- GUID-sisältövertailu normalisoi HTML-fragmentin tavallisen tekstisisällön HTML:n whitespace-sääntöjen mukaisesti: peräkkäiset välilyönnit, tabulaattorit ja rivinvaihdot vastaavat yhtä välilyöntiä.
- `pre`- ja `textarea`-elementtien sisältö säilytetään whitespace-merkkien osalta täsmälleen. HTML-elementit ja niiden attribuutit säilyvät vertailussa mukana.
- Normalisointi vaikuttaa vain vertailutiivisteeseen. Julkaistua RSS-itemiä ei muuteta, ja todelliset sisältömuutokset samalla GUIDilla hylätään.
- Regressiotestit kattavat tavallisen tekstin whitespace-muutokset sekä `pre`-sisällön säilyttämisen.


## 0.12.136 Vanhojen RSS-julkaisujen tiivisteyhteensopivuus — 5.12.2026
- Julkaisuhistorian uudelleenkäsittely ei saa tulkita tiivistealgoritmin version vaihtumista sisällön muutokseksi, jos jo julkaistu RSS-itemi voidaan varmentaa nykyisellä semanttisella vertailulla.
- Vanha tiiviste säilytetään muuttumattomana. Yhteensopivuus hyväksytään vain julkaistulle tietueelle, kun RSS-adapteri löytää saman GUID-itemin ja varmistaa sisällön vastaavuuden sekä saman julkaisupolun.
- Puuttuva GUID-item, aidosti muuttunut sisältö tai muu kuin julkaistu tila johtaa edelleen ristiriitaan.
