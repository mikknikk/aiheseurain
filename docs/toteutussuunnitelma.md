# Aiheseuraimen toteutussuunnitelma

**Versio:** 0.3.214  
**Päiväys:** 2.12.2026  
**Tila:** hyväksytty toteutussuunnitelma – A1–A21 ratkaistu; V2:n vaiheet 2–10 toteutettu ja testattu soveltuvin osin; vaihe 11 avattu issueilla #323–#329; eri haaroihin jakautuvan julkaisun johdonmukaisuus- ja palautumismalli on ratkaistu issuen #324 mukaisesti; julkaisukirjoitukset, Pages-orkestrointi ja palautumismalli on toteutettu; yleiskäyttöisyyden vaiheet 3–5 (#309–#311), toimitus- ja run/event-sopimukset (#312–#314), tuottajaprompti (#315–#316), vastaanotto ja kanoninen säilytysmalli (#317–#322) toteutettu; V2:n tuottajaa tai automaattista vastaanottoa ei ole aktivoitu; vaiheen 11 yleinen julkaisukerros #325 ja HTML-/RSS-adapterit #326–#327 ovat valmiit; Pages-julkaisun arkisto–main–Pages-orkestrointi ja palautumistestit #328–#329 on toteutettu ohjelmistoon; ensimmäinen Pages-julkaisuyritys pysähtyi Python-moduulipolkuvirheeseen, joka korjattiin revisiossa d77f84f; käyttäjän käynnistämä uusintatyönkulku 2.12.2026 valmistui onnistuneesti mutta löysi nolla julkaistavaa aineistoa, joten julkista kirjoitusta tai Pages-deployta ei tehty; Pages-julkaisu liitetään samaan ulkoiseen cron-ajastukseen jonotarkistuksen kanssa; GitHub Actionsin oma Pages-schedule poistetaan ja ulkoinen käynnistysskripti lähettää molemmat workflow_dispatch-pyynnöt; seuraavat aktiiviset toteutusvaiheet ovat 11–15; A16:n skannerit, lopullisten artefaktien tarkistus ja pakollinen julkaisuketjun portti (#330–#332) toteutettu ja testattu; portin live-ajo aidolla V2-julkaisulla odottaa ensimmäistä hyväksyttyä toimitusta; V1 säilytetään muuttumattomana varavaihtoehtona eikä sitä viimeistellä rinnakkaisesti ennen V2:n valmistumista  
**Perusta:** [Vaatimusmäärittely](vaatimusmaarittely-uudistus.md)

**Jatkokehityksen ominaisuusluettelo:** [Aiheseuraimen jatkokehitysrekisteri](jatkokehitysrekisteri.md) on myöhempien ominaisuuksien keskitetty luettelo. Tässä suunnitelmassa esitetyt yksittäiset tulevaisuuteen varautumisen tekniset periaatteet säilyvät aihekohtaisissa luvuissa; uusia jatkokehityskohteita ei ylläpidetä rinnakkaisina listoina.

> Tämä dokumentti kokoaa hyväksytyt tekniset suunnitteluratkaisut. Se ei ole lupa muuttaa nykyisiä automaatioita tai niiden ajastuksia. V1 on kehityskäytössä koko elinkaarensa ajan, eikä sitä ole tarkoitettu vakavaan tuotantokäyttöön. V1:n nykyinen jono, ulkoinen cron, ajastus, promptit ja kohdekeskustelu säilytetään muuttumattomina varavaihtoehtona. V2 on ensisijainen ja pitkän aikavälin tavoitearkkitehtuuri. V1:n erillistä viimeistelyä ei tehdä rinnakkaisena kehityspolkuna ennen kuin V2 on valmis ja sen käyttöönotto on todennettu. V2:n käyttöönoton jälkeen arvioidaan erikseen, tarvitaanko V1:tä edelleen varalla ja onko sen viimeistely perusteltua. Haarasuojausta ei edellytetä V1:n kehitysvaiheessa, eikä sen puuttuminen estä kehittämistä. Soveltuvat testit, laaduntarkistukset ja julkaisukohtaiset validoinnit säilyvät. Muut toteutustiketit muodostetaan vasta, kun toteutussuunnitelma on kokonaisuutena tarkistettu ja hyväksytty.

## 0. V1:n ja V2:n rinnakkaiselo sekä etenemisjärjestys

V1 ja V2 ovat molemmat osa kokonaisuuden tiekarttaa, mutta niitä ei kehitetä kahtena rinnakkaisena aktiivisena versiona:

- **V2 on ensisijainen kehityspolku** ja Aiheseuraimen pitkän aikavälin tavoitearkkitehtuuri. Sen jäljellä olevat toteutusvaiheet ovat tehtäväkartan vaiheet 11–15. Lisäksi A16:n laaja julkisen repositorion, Git-historian, riippuvuuksien ja julkaisuartefaktien tarkistus tehdään ennen julkaisua.
- **V1 säilytetään varavaihtoehtona nykyisessä toimintakunnossaan.** Sen jonoa, ulkoista cron-ajastusta, aikatauluja, prompteja tai kohdekeskustelua ei muuteta tämän suunnitelman perusteella. V1:n viimeistelylle ei avata erillistä rinnakkaista työjonoa.
- **V2:n käyttöönottoa ei tehdä ennen kokonaisketjun todentamista.** Ennen käyttöönottoa varmistetaan vähintään tehtävän muodostus ja tarjoaminen, tuottajan suoritus, toimituksen vastaanotto, kanonisen tilan tallennus, hyväksyntä, julkaisu sekä virheistä palautuminen todellisessa instanssissa. V2:n automaattista tuottajaa tai vastaanottoa ei aktivoida ennen erillistä hyväksyntää.
- **V1:n jatkosta päätetään vasta V2:n käyttöönoton jälkeen.** Silloin arvioidaan V1:n todellinen palautumisarvo, ylläpitokustannus ja mahdollisen viimeistelyn tarve. V1:n säilyttäminen varalla ei itsessään edellytä sen täydentämistä.

Tämä järjestys välttää kahden toteutuslinjan samanaikaisen ylläpidon mutta säilyttää toimivan paluuvaihtoehdon V2:n käyttöönoton aikana.

## 1. Tavoite

Yleiskäyttöisyyden vaiheiden 3–5 määritys- ja tehtäväpyyntösopimukset on suunniteltu ja dokumentoitu [erillisessä tietosopimusdokumentissa](yleiskayttoisyyden-maaritys-ja-tehtavapyyntosopimukset.md). Suunnittelutiketti [#308](https://github.com/mikknikk/aiheseurain/issues/308) on ratkaistu; toteutuksen rajatut tiketit ovat [#309](https://github.com/mikknikk/aiheseurain/issues/309)–[#311](https://github.com/mikknikk/aiheseurain/issues/311). Nykyisiä toteutuksia ei mitätöidä eikä aktiivisia sopimuksia muuteta ennen vastaavan toteutustiketin aloittamista.

Toteutussuunnitelma määrittelee, miten vaatimusmäärittelyn mukainen Aiheseurain rakennetaan. Se toimii myöhemmin GitHub-tikettien muodostamisen perustana.

Perusratkaisun tulee olla mahdollisimman yksinkertainen. Raportintuotanto erotetaan deterministisestä ohjaus-, vastaanotto- ja julkaisukerroksesta.

Instanssin yleinen aikavyöhyke määritetään muutettavalla järjestelmätason `timezone`-asetuksella, jonka oletusarvo on `Europe/Helsinki` ja jonka arvo on IANA-aikavyöhyketunniste. Se välitetään tehtäväpyynnön `resolved_config.timezone`-kentässä eikä sitä voi ylikirjoittaa tehtävätyypin asetuksilla, profiileilla tai aihekohtaisilla määrityksillä. Kaikki Aiheseuraimen muodostamat ja tallentamat aikaleimat esitetään tämän aikavyöhykkeen paikallisena aikana ISO 8601 -muodossa ja aina oikean numeerisen UTC-offsetin kanssa (`YYYY-MM-DDTHH:mm:ss±HH:mm`). Sama koskee myös RSS-itemin `<pubDate>`-arvoa, joka esitetään RSS:n päivämäärämuodossa järjestelmän aikavyöhykkeen offsetilla. Aikaleimoja voidaan verrata sisäisesti yksiselitteisinä ajanhetkinä UTC-muodossa, mutta tallennettu ja käyttäjälle näytettävä aikaleima säilyttää paikallisen ajan ja offsetin. Kesä- ja talviaika määräytyvät asetetun IANA-aikavyöhykkeen sääntöjen mukaan. Suoritusympäristön tai käyttäjän sijaintia ei käytetä aikavyöhykkeen päättelemiseen.

## 2. Hyväksytyt arkkitehtuuriperiaatteet

### 2.1 Raportintuottaja ja GitHub Actions ovat erillisiä

- Tehtävän tuottaja tekee tehtävän mukaisen tutkimus-, seuranta- tai sisällöntuotantotyön.
- Tuottaja toimittaa tehtäväpyynnön mukaiset tyypitetyt tulosaineistot, valinnaiset julkaisut ja ajon käsittelyyn tarvittavat metatiedot.
- GitHub Actions vastaanottaa toimituksen, validoi aineistot ja julkaisuehdotukset, tallentaa ajotiedot sekä välittää hyväksytyt julkaisut niiden julkaisumuotokohtaisille adaptereille.
- RSS-item on yksi mahdollinen julkaisu; tuottaja ei muodosta eikä muokkaa kokonaista RSS-syötettä tai muita julkaistuja artefakteja suoraan.
- Raportintuottaja on vaihdettavissa, kunhan se noudattaa yhteistä, versioitua toimitussopimusta.

### 2.1.1 Ohjelmisto- ja instanssirepositorion vastuunjako

Nykyinen `mikknikk/aiheseurain`-repositorio toimii Aiheseuraimen yhteisen ohjelmiston kehitysrepositoriona. Siellä ylläpidetään yhteistä sovelluskoodia, uudelleenkäytettäviä työnkulkuja, yhteisiä skeemoja, yleisiä ohjeita ja käyttöliittymien yhteistä toteutusta. Repositorion nykyiset GitHub Pages -sivut ovat ohjelmistorepositorion kehitys- ja esittelysivusto, eivät instanssin RSS-julkaisupaikka.

Instanssirepositorio on tästä erillinen. Se sisältää yhden käyttäjän instanssin aiheet, seurattavat aihe–profiili–tehtävätyyppi-yhdistelmät, profiilit, tehtävätyypit, lähderekisterit, instanssikohtaiset ohjeet, tehtäväpyynnöt, ajotiedot, toimitusarkiston ja julkaistavat RSS-syötteet. Ensimmäinen instanssirepositorio on `mikknikk/aiheseuranta`. Lähtökohtana on yksi instanssirepositorio käyttäjää kohden; eri aiheita ei jaeta omiin repositorioihinsa, vaan ne erotellaan instanssin sisäisillä tunnisteilla ja määrityksillä. Erillinen aihekohtainen repositorio voi olla perusteltu vain, jos aihe tarvitsee oman käyttöoikeusrajan, ylläpitäjäjoukon tai itsenäisen elinkaaren. Valvomo ja RSS-lukija käyttävät instanssirepositorion tietoja, mutta niiden yhteinen käyttöliittymäkoodi kuuluu ohjelmistorepoon.

Tehtäväpyynnön loogiset `software`- ja `instance`-repositoriotunnisteet ratkaistaan käyttöönoton määrityksestä. Ensimmäisessä versiossa instanssi käyttää yhteistä ohjelmistokoodia täsmälliseen, muuttumattomaan commit-SHA:han sidottuna. GitHub Releases -julkaisuja, semanttisesti versioituja julkaisuartefakteja tai niiden julkaisu- ja päivitystyönkulkua ei toteuteta ensimmäisessä versiossa. Niiden käyttöönotto arvioidaan myöhemmässä versiossa. Yhteistä koodia ei kopioida käsin instanssirepoon rinnakkaisena ylläpidettävänä versiona.

#### Ohjelmistorevision kanoninen määritys ja työnkulun kiinnitys

Instanssirepositoriossa `config/software.json` on ohjelmistorevision kanoninen määritys. Sen pakolliset kentät ovat `schema_version`, `software_repository`, `software_revision` ja `update_policy`. Esimerkkirakenne on:

```json
{
  "schema_version": "1.0.0",
  "software_repository": "mikknikk/aiheseurain",
  "software_revision": "40-HEKSADESIMAALIMERKIN-COMMIT-SHA",
  "update_policy": "manual"
}
```

Ensimmäisessä versiossa päivityskäytäntö on manuaalinen (`manual`). `software_revision` on täsmälleen 40 heksadesimaalimerkkiä sisältävä Git-commit-SHA, ei haara-, tagi- tai muu liikkuva viite.

Instanssin käynnistystyönkulku kutsuu ohjelmistorepon uudelleenkäytettävää GitHub Actions -työnkulkua `uses`-viittauksella, jonka pääte on sama commit-SHA kuin `config/software.json`-tiedoston `software_revision`-arvo. GitHub Actionsin `uses`-viittausta ei voi muodostaa dynaamisesti JSON-asetuksesta, joten SHA esiintyy tarkoituksellisesti kahdessa paikassa: JSON-määrityksessä ja työnkulun staattisessa `uses`-viittauksessa. Tämä ei muodosta kahta itsenäistä totuuslähdettä, koska niiden vastaavuus tarkistetaan automaattisesti.

Yhteinen tarkistuslogiikka ja sen testit ylläpidetään ohjelmistorepossa (`scripts/validate_software_pin.py` ja `tests/test_software_pin.py`). Instanssirepo ei sisällä tarkistusskriptiä tai sen testejä, vaan ainoastaan tarkistettavan `config/software.json`-määrityksen ja käynnistystyönkulun. Instanssin käynnistystyönkulku kutsuu ohjelmistorepon uudelleenkäytettävää työnkulkua muuttumattomalla SHA:lla. Uudelleenkäytettävä työnkulku hakee kutsuvan instanssirevision sekä ohjelmistorepon saman kiinnitetyn revision erillisiin hakemistoihin ja suorittaa testit sekä tarkistusskriptin ohjelmistorepon koodista. Tarkistus varmistaa SHA:n muodon, odotetun ohjelmistorepositorion ja työnkulun polun, JSON-arvon ja staattisen `uses`-viittauksen vastaavuuden, `software_revision`-syötteen vastaavuuden sekä sen, että käynnissä olevan uudelleenkäytettävän työnkulun revisio vastaa instanssin JSON-määritystä. Virheellinen tai ristiriitainen arvo epäonnistuttaa tarkistuksen ennen instanssin perustietojen validointia. Ohjelmistorevision päivitys tehdään yhtenä muutoksena: sekä JSON-määritys että työnkulun SHA päivitetään yhdessä, minkä jälkeen yhteinen tarkistus ja testit suoritetaan CI:ssä.

Tehtäväpyynnön `software_revision` muodostetaan tästä kanonisesta määrityksestä, ja se kertoo ajossa tosiasiallisesti käytetyn ohjelmistorevision. `instance_revision` yksilöi edelleen instanssirepon tehtävässä käytetyn määritysrevision. Näitä kenttiä ei korvata toisillaan eikä `config/software.json`-tiedoston omaa instanssirevisiota sekoiteta ohjelmistorevisioon. Aiemman ajon revisiot säilyvät tehtäväpyynnössä ja ajohistoriassa muuttumattomina.
### 2.2 GitHub Actions ei tarvitse tekoälyä

GitHub Actionsin ohjaus- ja julkaisukerros on tavallista determinististä ohjelmistologiikkaa. Se ei tarvitse omaa kielimallia, tekoälyagenttia tai muuta tekoälypalvelua.

Actionsin tehtäviä ovat esimerkiksi:

- määritysten lukeminen;
- erääntyneen aiheen valinta sovittujen sääntöjen mukaan;
- ajo- ja toimitustunnisteiden käsittely;
- toimituspaketin ja RSS-itemin validointi;
- väärän aiheen tai virheellisen tietosopimuksen hylkääminen;
- kaksoiskäsittelyn estäminen;
- ajotietojen tallentaminen;
- RSS-julkaisun tekeminen ja tuloksen varmistaminen;
- virhetilanteiden käsittely.

Raportintuottajan tutkimus- ja raportointikyvykkyys on tästä erillinen. Ohjaus- ja julkaisukerroksen toiminta ei saa edellyttää tekoälypalvelua.

### 2.2.1 Tehtävän tarjoaminen raportintuottajalle

Ensimmäisessä toteutusvaiheessa käytetään yhtä raportintuottajaa. Raportintuottaja toimii pull-mallilla: se käynnistyy omalla ajastuksellaan, lukee GitHubista tehtävänanto-ohjeen ja hakee sen osoittaman tehtäväpyynnön.

- GitHub Actions valitsee yhteisestä jonosta seuraavan kelpoisen tehtävän ja muodostaa yhden tehtäväpyynnön. Seurantatehtävän valinta perustuu aihe–profiili–tehtävätyyppi-yhdistelmän erääntymiseen; ylläpitotehtävän valinta perustuu sen ajastettuun, tapahtumaperusteiseen tai manuaaliseen käynnistykseen. Molemmat noudattavat samaa reilua sarjallista valintaa.
- Tehtäväpyyntö sisältää yhteisen `task_class`- ja `run_id`-tunnisteen sekä tehtäväluokkansa mukaiset tunnisteet ja tiedot. Seurantatehtävä yksilöidään `tracking_id`-tunnisteella; ylläpitotehtävä `maintenance_task_id`-tunnisteella. Ylläpitotehtävä ei edellytä aihe- tai seurantatyypin tunnisteita.
- Raportintuottaja ei itse valitse seuraavaa aihetta eikä muuta jonotuksen ohjaustietoja.
- Tehtäväpyyntö valmistellaan ennakkoon; raportintuottajan ei tarvitse käynnistää GitHub Actions -ajoa eikä odottaa erillistä hyväksyntävastausta tehtävää hakiessaan.
- `data/tehtava.json` on ainoa varsinainen tehtäväpyyntö ja sisältää kerrallaan yhden aktiivisen tehtävän. Rinnakkaista tehtäväpyynnön tietolähdettä tai vaihtoehtoista tehtäväpakettia ei oteta käyttöön ensimmäisessä versiossa.
- Tehtäväpyyntö sisältää rakenteiset tehtävätiedot, valmiin `resolved_config`-snapshotin sekä viittaukset tarvittaviin Markdown-ohjeisiin ja kyseisen aiheen RSS-historiaan. Ohjetekstejä tai RSS-historiaa ei kopioida tehtäväpyyntöön.
- Raportintuottajan käynnistys-/nouto-ohje on eri asia kuin varsinainen tehtäväpyyntö: se kertoo, miten tehtävä haetaan ja käsitellään, kun taas `data/tehtava.json` sisältää yksittäisen ajon tiedot.
- Tehtäväpyynnön tarkka JSON-rakenne, viittauskenttien nimet ja tilapäivitysten toteutus määritellään myöhemmin toimitussopimuksessa.

Tehtävän jäljitettävyys perustuu kahteen päärevisioon sekä erilliseen RSS-historian lähtörevisioon:

- `software_revision` yksilöi ohjelmistorepon muuttumattoman Git-commitin, jonka ohjelmistokoodia, yhteisiä skeemoja ja ohjelmiston yleisiä ohjeita tehtävän käsittelyssä käytetään.
- `instance_revision` yksilöi instanssirepon muuttumattoman Git-commitin, jonka aihe-, tehtävä-, profiili-, lähderekisteri- ja instanssikohtaisia ohjemäärityksiä tehtävässä käytetään.
- `history.revision` yksilöi RSS-historian tarkan lähtöcommitin instanssirepositoriossa. Se voi olla sama kuin `instance_revision`, mutta voi myös osoittaa aiempaan historian lähtötilaan.

Näitä tunnisteita ei yhdistetä yhdeksi kentäksi: ohjelmiston ja instanssin muutokset ovat toisistaan riippumattomia. Tehtäväpyynnön täsmälliset kentät ja niiden validointisäännöt määritellään toimitussopimuksessa. Kaikki tehtävässä luettavat tiedostot yksilöidään repositoriokohtaisesti ja haetaan kyseisen repositorion ilmoitetusta muuttumattomasta revisiosta. Viittauksen polku ei yksin määritä repositoriota. Tehtäväpyynnön tiedostoviittauksissa käytetään loogista `repository`-tunnistetta: `software` tarkoittaa yhteistä ohjelmistorepositoriota ja `instance` kyseistä instanssirepositoriota. Tunniste ratkaistaan käyttöönoton repositoriomäärityksestä; varsinaisia repositorioiden nimiä ei kovakoodata yhteiseen tietosopimukseen.

Aiheseuraimelle määritellään yksi yleinen `timezone`-asetus, jonka oletusarvo on `Europe/Helsinki`. Asetuksen arvo on IANA-aikavyöhyketunniste. Sitä käytetään kaikissa Aiheseuraimen muodostamissa aikaleimoissa, seuranta-aikaväleissä ja käyttäjälle näytettävissä ajoissa. Lähteelle mahdollisesti määritelty oma aikavyöhyke vaikuttaa vain ilman aikavyöhyketietoa olevan lähdeaineiston ajan tulkintaan; se ei muuta Aiheseuraimen yleistä aikavyöhykettä eikä sen muodostamien aikaleimojen esitystapaa. Aikaleimat esitetään ISO 8601 -muodossa paikallisena päivänä ja kellonaikana sekä aina mukana olevalla numeerisella UTC-offsetilla: `YYYY-MM-DDTHH:mm:ss±HH:mm` (esimerkiksi `2026-11-22T18:30:00+02:00`). Offsetin on vastattava asetetun IANA-aikavyöhykkeen sääntöjä kyseisenä hetkenä; `Z`-merkintää tai aikavyöhykkeettömiä arvoja ei käytetä. Sekunnit ovat pakollisia, eikä desimaaliosia hyväksytä. Arvon on vastattava todellista kalenteripäivää, kellonaikaa ja aikavyöhykkeen offsetia; virheellisiä arvoja ei normalisoida. Aikaleimoja verrataan ja järjestetään niiden yksiselitteisten ajanhetkien perusteella. Kesä- ja talviajan muutokset määräytyvät IANA-aikavyöhyketietojen mukaan.

Yleinen `timezone` sisällytetään jokaiseen tehtäväpyynnön `resolved_config`-snapshotiin, jotta raportintuottaja käyttää täsmälleen samaa aikavyöhykettä. `period`-objekti ei tarvitse erillistä aikavyöhykekenttää. Lähteen aikaleima, jossa on jo UTC-offset tai yksiselitteinen aikavyöhyketieto, tulkitaan ensisijaisesti sen mukaisesti. Tapahtuman ajankohtaa tulkittaessa myös tapahtumapaikan luotettavasti tunnettu aikavyöhyke on ensisijainen. Jos aikaleimassa ei ole aikavyöhyketietoa eikä tapahtumapaikka ratkaise tulkintaa, käytetään seuraavaa etusijajärjestystä: (1) kyseisen sisältökanavan dokumentoima aikavyöhyke, (2) lähteen dokumentoima aikavyöhyke, (3) lähderekisteriin nimenomaisesti määritelty valinnainen oletusaikavyöhyke, (4) lähteen julkaisumaan tai toimituksen sijainnin perusteella luotettavasti päätelty aikavyöhyke. Lähteen ja sisältökanavan aikavyöhykemääritykset ovat valinnaisia IANA-tunnisteita, ja kummankin yhteydessä kirjataan tiedon alkuperä: lähteen tai kanavan ilmoittama tieto tai ylläpidon tekemä päätelmä. Kanavan määritys voi tarkentaa tai ohittaa lähteen yleisen oletuksen. Lähteen maata ei käytetä automaattisena oletuksena, jos tarkempi tieto on saatavilla; kansainvälisen julkaisijan tai usealla aikavyöhykkeellä toimivan toimituksen aikavyöhykettä ei päätellä pelkän maan perusteella. Jos aikavyöhykettä ei voida luotettavasti määrittää, lähdeaikaa ei arvata eikä sitä käytetä aikarajaukseen ennen kuin tulkinta voidaan ratkaista. Lähteiden ajat muunnetaan Aiheseuraimen yleiseen aikavyöhykkeeseen raporteissa ja käyttöliittymässä. Alkuperäinen lähdeaikaleima, mahdollinen alkuperäinen offset/aikavyöhyke sekä tulkinnassa käytetyn aikavyöhykkeen alkuperä voidaan säilyttää jäljitettävyyttä varten.

Tehtäväpyynnön `period`-objekti sisältää:

- `from`: pakollinen yleisen `timezone`-asetuksen mukainen aikaleima, josta seuranta alkaa. Arvon on noudatettava edellä määriteltyä ISO 8601 -muotoa ja sisältää oikea UTC-offset.
- `to`: yleisen `timezone`-asetuksen mukainen aikaleima tai `null`. Jos arvo on aikaleima, sen on noudatettava samaa täsmällistä muotoa ja sen on oltava ajallisesti myöhempi kuin `from`; yhtä suuri tai aikaisempi arvo hylätään. Aikaleima rajaa haun ennalta määrättyyn päätepisteeseen. `null` tarkoittaa, ettei tehtäväpyyntö aseta päätepistettä; raportintuottaja määrittää toteutuneen päättymishetken ja kirjaa sen ajon metadataan.

Erillistä `cutoff_at`- tai `timezone`-kenttää ei ole tehtäväpyynnön `period`-objektissa. Yleinen aikavyöhyke välitetään tehtäväpyynnön `resolved_config.timezone`-asetuksessa. Näin `period` kuvaa vain seurannan aikarajaa. Tehtävän toimitusmääräaika `deadline_at` on tästä erillinen.

GitHub Actions ratkaisee tehtävätyypin oletukset, profiilit ja aihekohtaiset asetukset ennen tehtävän tarjoamista. Tehtäväpyyntö sisältää valmiin `resolved_config`-konfiguraatiosnapshotin. Raportintuottajan ei tarvitse hakea tai yhdistellä määritystiedostoja itse. `software_revision` ja `instance_revision` yksilöivät ohjelmisto- ja instanssirepon käytetyt commitit. Raportintuottaja hakee kaikki tehtävässä tarvittavat tiedostot oikeasta repositoriosta täsmälleen ilmoitetusta commitista eikä muuttuvasta `main`-haarasta.

Tehtäväpyynnön rakenteesta on lisäksi hyväksytty seuraavat periaatteet:

- Juuritason `schema_version` ja `task_class` ovat pakollisia. `schema_version` on semanttisesti versioitu merkkijono (esimerkiksi `1.0.0`); `task_class` on `tracking` tai `maintenance` ja määrää tehtäväpyynnön luokkakohtaiset pakolliset kentät.
- `tracking_id` on pakollinen vain `tracking`-tehtäväluokassa. Se on pysyvä ja instanssin sisällä yksilöllinen tunniste seurattavalle yhdistelmälle. Se ei muutu, vaikka yhdistelmän nimi, profiilit tai muut asetukset muuttuisivat; tunnistetta ei käytetä uudelleen toiseen yhdistelmään. `tracking_id` ei sisälly `run_id`-tunnisteeseen. `maintenance`-tehtäväluokassa käytetään sen sijaan pysyvää `maintenance_task_id`-tunnistetta.
- `run_id` on pakollinen ja yksilöi yhden suorituksen. `tracking`-tehtävässä sen muoto säilyy `YYYYMMDD-HHMMSS-{offset}-{topic_id}-{task_type}`. `maintenance`-tehtävässä muoto on `YYYYMMDD-HHMMSS-{offset}-maintenance-{maintenance_task_id}`. `{offset}` on aina mukana muodossa `pHHMM` tai `mHHMM`; `p` tarkoittaa positiivista ja `m` negatiivista UTC-offsetia. Päivä, kellonaika ja offset muodostetaan yleisen `timezone`-asetuksen todellisesta paikallisesta ajanhetkestä. Offset erottaa myös syksyn kellonsiirrossa kahdesti esiintyvät paikalliset kellonajat. Tunniste validoidaan muodostamalla se tehtäväluokan, ajanhetken ja luokkakohtaisten tunnisteiden perusteella ja vertaamalla tulosta annettuun arvoon; tunnistetta ei pilkota epäluotettavasti yhdysmerkkien perusteella. Jos muodostettu tunniste on jo käytössä, sitä ei ylikirjoiteta, vaan ajanhetkeä siirretään seuraavalla yhdellä absoluuttisella sekunnilla ja paikallinen aika sekä offset muodostetaan uudelleen. Seurantatehtävän muotoa, toimitushakemiston nimeämistä ja olemassa olevien tunnisteiden tulkintaa ei muuteta.
- Yleistä `task_id`-kenttää ei lisätä. `run_id` yksilöi yksittäisen suorituksen. `tracking_id` yksilöi seurattavan yhdistelmän ja `maintenance_task_id` pysyvän ylläpitotehtävän määrityksen. `topic_id` ja `task_type` kuvaavat seurattavan yhdistelmän aihetta ja tehtävätyyppiä.
- `topic_id`- ja `task_type`-tunnisteiden syntaksisääntö koskee `tracking`-tehtäviä. `maintenance_type_id` käyttää samaa pienistä ASCII-kirjaimista, numeroista ja yksittäisistä yhdysmerkeistä muodostuvaa tunnistesyntaksia (`^[a-z0-9]+(?:-[a-z0-9]+)*$`). `maintenance_task_id` luodaan UUIDv4-tunnisteena, se säilyy saman ylläpitotehtävän eri suorituksissa eikä sitä käytetä uudelleen. Virheellisiä tunnisteita ei normalisoida automaattisesti.

- `issued_at` ja `deadline_at` ovat pakollisia molemmissa tehtäväluokissa ja noudattavat yleisen `timezone`-asetuksen mukaista täsmällistä muotoa `YYYY-MM-DDTHH:mm:ss±HH:mm`. Sekunnit ovat pakollisia; desimaaliosia tai aikavyöhykkeettömiä arvoja ei hyväksytä. Offsetin on vastattava IANA-aikavyöhykkeen sääntöjä. `issued_at` on tehtäväpyynnön muodostamishetki ja `deadline_at` viimeinen sallittu käsittelyn päättymishetki. Määräaika lasketaan `resolved_config`-määrityksen tehtäväluokkakohtaisesta käsittelyajasta. `deadline_at`-arvon on oltava aidosti myöhempi kuin `issued_at`.
- `history` on pakollinen vain `tracking`-tehtävässä ja sisältää `repository`-, `path`- ja `revision`-kentät. `path` on täsmälleen `feeds/{topic_id}/{task_type_id}.xml`; `repository` on `instance` ja `revision` täsmälleen 40 heksadesimaalimerkkiä sisältävä Git-commit-SHA. Historia luetaan tästä muuttumattomasta commitista. `history.revision` on käsitteellisesti erillinen `instance_revision`-kentästä. `maintenance`-tehtävässä RSS-historiaviittausta ei vaadita; tarvittavat aineistot ilmoitetaan `inputs`-viittauksissa.
- Myös `software_revision` ja `instance_revision` ovat kumpikin täsmälleen 40 heksadesimaalimerkkiä sisältäviä Git-commit-SHA-tunnisteita, jotka viittaavat omissa repositorioissaan olemassa oleviin committeihin.
- `profiles` ja `instructions` säilytetään erillisinä taulukoina. `profiles` koskee seurantatehtävän koneellisia määritysprofiileja; `instructions` sisältää tehtäväluokan pakolliset Markdown-ohjeviittaukset.
- `profiles` on pakollinen vain `tracking`-tehtävässä. Se on taulukko, joka voi olla tyhjä. Jokainen alkio sisältää `id`-, `repository`-, `path`- ja `revision`-kentät; `repository` on `instance` ja `revision` vastaa `instance_revision`-arvoa. Saman profiilin tunniste ei saa esiintyä kahdesti ja järjestys säilytetään. `maintenance`-tehtävässä `profiles`-kenttää ei ole.
- `instructions` on pakollinen, ei-tyhjä taulukko molemmissa tehtäväluokissa. Jokaisessa alkiossa ovat `id`-, `repository`-, repositoriojuureen suhteutettu `path`- ja `revision`-kentät; `repository` on `software` tai `instance` ja `revision` vastaa valitun repositorion tehtävärevisiota. Seurantatehtävän järjestys säilyy: yhteinen raportintekijän perusprompti, tehtävätyypin ohje, profiilien ohjeet ja aihekohtainen ohje. Ylläpitotehtävän ohjeet määräytyvät ylläpitotehtävän tyypin ja määrityksen mukaan. Sama ohje ei saa esiintyä useita kertoja.

### 2.2.1.1 Ratkaistu määritys (`resolved_config`)

`resolved_config` on aina pakollinen JSON-objekti. Se sisältää yleisen `timezone`-asetuksen sekä tehtäväluokan muut valmiiksi ratkaistut asetukset. Yleistä aikavyöhykettä ei voi ylikirjoittaa. `tracking`-tehtävässä asetukset yhdistetään tehtävätyypin oletuksista, järjestetyistä profiileista ja aihekohtaisista ylikirjoituksista. `maintenance`-tehtävässä asetukset yhdistetään ylläpitotyypin oletuksista ja ylläpitotehtävän omista ylikirjoituksista. Alkuperäisiä määrityksiä ei kopioida snapshotiin sellaisinaan.

Seurantatehtävän asetukset yhdistetään tehtävätyypin oletuksista, profiileista niiden ilmoitetussa järjestyksessä ja lopuksi aihekohtaisista ylikirjoituksista. Ylläpitotehtävän asetukset yhdistetään ylläpitotyypin oletuksista ja ylläpitotehtävän omista ylikirjoituksista. Molemmissa luokissa sisäkkäiset objektit yhdistetään rekursiivisesti, myöhempi arvo korvaa aiemman saman asetuksen ja taulukot korvataan kokonaan.

- Pakollisten asetusten on löydyttävä ratkaistusta määrityksestä; muuten tehtäväpyyntöä ei muodosteta.
- Valinnaiset asetukset voidaan jättää pois, mutta raportintuottaja ei keksi niille omia oletusarvoja.
- Tuntemattomat asetukset hylätään validoinnissa.
- Oletusarvot määritellään tehtävätyypin tai profiilien alkuperäisissä määrityksissä.
- Sisältö käyttää tavallisia JSON-tietotyyppejä. Tietotyypit, pakollisuus ja arvorajat määritellään tehtävätyypin JSON Schemassa.
- Raportintuottaja ei täydennä puuttuvia asetuksia omilla oletuksillaan.
- `task_class` määrittää tehtäväpyynnön skeeman vaihtoehdon. Seurantatehtävän määritys tai ylläpitotehtävän tyyppi määrittää luokkakohtaisen asetusskeeman. Yhteinen skeema haetaan ohjelmistorepon `software_revision`-commitista; `resolved_config`-objektiin ei lisätä erillistä skeemaversiota.
- Ensimmäisessä versiossa järjestelmä ei käsittele salaisia tietoja. Tehtäväpyyntöön ei sisällytetä salasanoja, API-avaimia, käyttöoikeustunnisteita eikä yksityisiä tietoja.
- `resolved_config`-kentälle ei aseteta erillistä keinotekoista kokorajaa. Siihen ei kuitenkaan kopioida Markdown-ohjeita, lähderekistereitä tai raporttihistoriaa; laajoihin aineistoihin viitataan tarvittaessa tunnisteilla tai poluilla.

Ensimmäisessä vaiheessa ei toteuteta erillistä toimijakohtaista varausmekanismia, varauksen vanhenemista eikä rinnakkaisten tehtävien lukitusjärjestelmää. Yksi aktiivinen tehtävä kerrallaan riittää sekä seuranta- että ylläpitotehtäville. Tehtävän muodostaminen, määräajan valvonta, suoritus, mahdollinen toimituksen vastaanotto ja käsittely kuuluvat saman instanssin yhteisen sarjallisuuden hallinnan piiriin.

Tehtävän käsittelyn jumiutumista vastaan toteutetaan ensimmäiseen versioon rajattu palautumismekanismi:

- Tehtäväpyynnöllä on määräaika. Jos hyväksyttävää toimitusta ei saavu määräaikaan mennessä, vastaanottaja kirjaa ajon kokonaislopputilaksi `timed_out`. Tätä ei tulkita tuottajan ilmoittamaksi `failed`-tulokseksi. Tehtävän elinkaaritila ja vastaanottajan tapahtumat kirjataan erillisinä kanonisen tilamallin mukaisesti.
- Toimituksen vastaanotto- tai käsittelyvirheen jälkeen voidaan tehdä konfiguraation sallimia automaattisia käsittely- ja uudelleenyrityksiä. Yritysten määrä ja laskentatapa määritellään tehtävätyypin määrityksissä ja välitetään tehtäväpyynnön `resolved_config`-kentässä; niitä ei kovakoodata yhteiseen toteutukseen.
- Kun yritykset on käytetty tai tehtävän määräaika umpeutuu, epäonnistuminen kirjataan kanoniseen ajohistoriaan ja jonotus etenee seuraavaan tehtävään. Yksittäinen epäonnistunut tehtävä ei saa estää muiden aiheiden käsittelyä. Määräajan umpeutuminen ei kuitenkaan yksin estä alkuperäisen ajon myöhäisen toimituksen jälkikäsittelyä kohdassa 2.3.2 määritellyin ehdoin.
- Tehtävän määräaika, uudelleenyritysten määrä ja muut vastaavat käsittelyrajat määritellään konfiguraatiossa. Tehtävätyypin määritys ja tarvittaessa profiilit tarjoavat arvot, jotka ratkaistaan tehtäväpyynnön `resolved_config`-kenttään. Raportintuottaja ja vastaanottava toteutus noudattavat näitä arvoja eivätkä käytä omia piilotettuja oletuksiaan.
- Ensimmäisessä versiossa epäonnistuneiden tehtävien palautus myöhempään käsittelyyn on rajattu. Älykkäämpi uudelleenkäsittelylogiikka, kuten virheen syyn, aiempien yritysten ja sopivan odotusajan huomioiminen, kuuluu myöhempiin versioihin.
- Tehtävän etenemisen erillistä tilatiedostoa ei lisätä. Tehtäväpyynnön korvaaminen seuraavalla ja ajohistoria muodostavat etenemisen lähteen; seuraava tehtävä muodostetaan vasta, kun nykyisen tehtävän käsittely on ratkaistu onnistuneesti tai se on päätetty epäonnistuneeksi palautumissääntöjen perusteella.
- Kaikki samaan instanssiin kuuluvat tehtävänmuodostus-, määräajanvalvonta- ja toimituksen vastaanotto-/käsittelyajot on sarjallistettava yhteisen hallintamekanismin kautta. Mekanismin on estettävä samanaikaiset tai päällekkäiset käsittelyt, jotka voisivat muodostaa uuden tehtävän ennen edellisen tehtävän lopullista ratkaisua tai käsitellä kahta tehtävää aktiivisina. Pelkkä aktiivisen tehtäväpyynnön lukeminen ja tarkistaminen ei riitä, jos tarkistus ja sitä seuraava tilapäivitys eivät ole keskenään suojattuja.
- Seuraava tehtävä voidaan muodostaa vasta, kun edellinen ajo on todettu onnistuneeksi tai sen epäonnistuminen on kirjattu kanoniseen ajohistoriaan ja ajon käsittely on päätetty. Myös vastaanoton uudelleenyritykset ja määräajan umpeutumisen käsittely kuuluvat tähän samaan sarjalliseen elinkaareen. Myöhäisen toimituksen rajattu jälkikäsittely voi jatkua tämän jälkeen alkuperäisen `run_id`-tunnisteen perusteella, mutta se ei avaa alkuperäistä tehtäväpyyntöä uudelleen eikä muuta myöhempää aktiivista tehtävää.
- Sarjallisuuden tekninen toteutustapa, kuten GitHub Actionsin työnkulkujen koordinointi ja mahdollinen yhteinen concurrency-/lukitusratkaisu, määritellään teknisessä suunnittelussa. Tässä vaiheessa lukitaan vaatimus ja toimintaperiaate, ei tiettyä GitHub Actions -ominaisuutta tai toteutuskoodia.


### Käsittelyn valmistuminen ja aktiivisen tehtävän vapauttaminen

Ajon elinkaari erottaa kolme tietoa: raportintuottajan ilmoittaman **tuottajan tuloksen**, vastaanottajan suorittaman **käsittelyn** sekä vastaanottajan muodostaman **ajon lopputilan**. Tuottajan tulos tallennetaan vain toimitetun tuloksen perusteella. Vastaanottajan aikakatkaisu tai muu käsittelyhavainto ei ole tuottajan ilmoittama epäonnistuminen.

Vastaanottajan näkökulmasta tracking-ajo onnistuu, kun toimitus on tunnistettu oikeaan `run_id`-ajoon, pakolliset validoinnit läpäisty, raportti hyväksytty ja vaadittu RSS-julkaisu varmennettu sekä kirjattu. Hyväksytty `no_report` voi olla onnistunut ajo ilman RSS-julkaisua. Osittainen raportti voidaan hyväksyä, jos se täyttää julkaisuehdot ja puutteet kuvataan raportissa. Maintenance-ajo onnistuu, kun luokkakohtainen toimitus on validoitu ja tehtävän tulos hyväksytty; RSS-julkaisua ei edellytetä, ellei ylläpitotehtävän sopimus nimenomaisesti niin määrää. `no_action` on maintenance-ajon kelvollinen onnistunut tulos. Pelkkä vastaanotto tai validoinnin läpäisy ei riitä onnistumiseen.

Aktiivinen käsittely päättyy ja tehtävä vapautetaan, kun:
- tracking-tehtävässä hyväksytty toimitus on validoitu ja vaadittu julkaisu onnistunut tai hyväksytty `no_report`-tulos on kirjattu;
- maintenance-tehtävässä luokkakohtainen toimitus on validoitu ja hyväksytty;
- toimitus on hylätty eikä konfiguraation sallimia käsittely- tai uudelleenyritysmahdollisuuksia ole jäljellä;
- vastaanoton, tallennuksen, julkaisun tai muun pakollisen vaiheen virhettä ei saada korjattua konfiguroiduissa rajoissa; tai
- määräaika umpeutuu ilman hyväksyttävää toimitusta ja vastaanottaja kirjaa aikakatkaisun.

Aktiivinen tehtävä vapautetaan, kun sen käsittely on päätetty tai tehtävä siirtyy hyväksyntää odottavaan tilaan ja tämä siirtymä on kirjattu kanoniseen ajohistoriaan. Hyväksyntää odottava tehtävä ei pidä yhteisen jonon aktiivista paikkaa varattuna. Hyväksyntätapahtuma käynnistää tarvittaessa saman `maintenance_task_id`-tehtävän uuden suorituksen uudella `run_id`-tunnisteella. Seuraavaa tehtävää ei käynnistetä ennen aktiivisen käsittelyn päättymistä tai hyväksyntäodotuksen kirjaamista. Yksittäinen epäonnistunut yritys ei vapauta tehtävää, jos käsittelyä voidaan vielä jatkaa. Epäonnistuminen ei automaattisesti käynnistä uutta erillistä tehtävää.

Uudelleenyritysten määrä, yritysten laskentatapa, määräajat ja muut vastaavat käsittelyrajat ovat konfiguroitavia toimintaparametreja. Niitä ei kovakoodata yhteiseen ohjelmistoon kiinteinä lukumäärinä tai aikarajoina. Arvot määritellään tehtävätyypin määrityksissä ja tarvittaessa profiileissa, yhdistetään normaalin määritysjärjestyksen mukaisesti ja välitetään raportintuottajalle `resolved_config`-kentässä. Toteutus noudattaa ratkaistuja arvoja eikä käytä piilotettuja oletuksia. Arvojen tietotyypit, pakollisuus, sallitut rajat ja mahdolliset oletusarvot määritellään tehtävätyypin skeemassa. Puuttuva tai virheellinen pakollinen arvo estää tehtäväpyynnön muodostamisen.

Epäonnistumisesta kirjataan vastaanottajan havaitsema syy ja siihenastiset käsittelytapahtumat. Tuottajan tulosta ei päätellä vastaanottajan havainnoista. Ajohistoriasta on voitava selvittää käynnistys ja määräaika, toimituksen saapuminen, tuottajan tulos jos toimitettu, vastaanottajan käsittelyvaiheet, validointi, julkaisu, ajon lopputila ja aktiivisen käsittelyn vapautushetki. Tapahtumat säilytetään aikajärjestyksessä, eikä myöhempi tapahtuma korvaa aiempaa.

Määräajan jälkeen saapunut toimitus käsitellään alkuperäisellä `run_id`-tunnisteella aiemmin määriteltyjen myöhäisen toimituksen ehtojen mukaisesti. Se voi täydentää samaa ajohistoriatietuetta uusilla tapahtumilla, mutta ei avaa vapautettua tehtävää uudelleen eikä muuta myöhemmän käynnistetyn ajon tietoja. Jos myöhempi saman aiheen ja seurantatyypin ajo on jo käynnistetty, myöhäistä toimitusta ei julkaista.
Useiden samanaikaisten raportintuottajien tai tehtävien tuki voidaan lisätä myöhemmin. Silloin suunnitellaan erikseen atominen varaus, varauksen voimassaolo, vanhentuneen varauksen palautus sekä vanhalla `run_id`:llä saapuvien toimitusten hylkääminen. Ensimmäisen vaiheen ratkaisu ei saa tarpeettomasti estää tätä laajennusta.

#### Tehtäväpyynnön juuritason rakenne ja yleiset validointisäännöt

Tehtäväpyyntö on yksi yhteinen, tyypitetty JSON-rakenne. Juuritason pakollinen `task_class` valitsee täsmälleen yhden vaihtoehdon: `tracking` tai `maintenance`. Yhteiset kentät ovat `schema_version`, `task_class`, `run_id`, `software_revision`, `instance_revision`, `issued_at`, `deadline_at`, `inputs`, `instructions` ja `resolved_config`. Kaikki ovat pakollisia; `inputs` voi olla tyhjä taulukko.

**Seurantatehtävän (`tracking`) luokkakohtaiset pakolliset kentät:** `tracking_id`, `topic_id`, `task_type`, `period`, `history` ja `profiles`. `profiles` on järjestetty taulukko ja voi olla tyhjä.

**Ylläpitotehtävän (`maintenance`) luokkakohtaiset pakolliset kentät:** `maintenance_task_id`, `maintenance_type_id`, `scope` ja `trigger`. Ylläpitotehtävä ei sisällä `tracking_id`-, `topic_id`-, `task_type`-, `period`-, `history`- tai `profiles`-kenttiä. Sen tarvitsemat aineistot ilmoitetaan `inputs`-viittauksissa.

Molemmissa vaihtoehdoissa hyväksytään vain yhteiset kentät ja valitun luokan kentät. Väärään luokkaan kuuluvat, tuntemattomat ja ylimääräiset kentät hylätään. Kenttien pakollisuus, tyypit, tunnistesyntaksi, aikaleimat, viittausten rakenne ja luokkakohtaiset ehdot tarkistetaan valitun skeemavaihtoehdon mukaan. `schema_version` versioi tehtäväpyynnön rakennetta ja tulkintasääntöjä, ei ohjelmistoa.

`inputs`-taulukon jokaisessa alkiossa ovat täsmälleen kentät `id`, `kind`, `repository`, `path` ja `revision`. `id` on yksilöllinen tunniste, `kind` ilmaisee aineiston tyypin, `repository` on looginen repositoriotunniste, `path` repositoriojuureen suhteutettu tiedostopolku ja `revision` kyseisen repositorion 40-merkkinen commit-SHA. Ensimmäisessä versiossa lähderekisteri luetaan instanssirepositoriosta (`repository: instance`) `instance_revision`-revisiosta. Duplikaatit ja tuntemattomat kentät hylätään. Kaikki viitatut tiedostot luetaan ilmoitetun repositorion muuttumattomasta commit-revisiosta; polku ei ole URL tai haaraviittaus.

### Tehtäväpyynnön muodostamisen ja määräajanvalvonnan ajastus

Yksi yhteinen GitHub Actions -työnkulku muodostaa tehtäväpyynnöt, valvoo määräaikoja ja hallitsee sekä seuranta- että ylläpitotehtävien yhteistä jonoa. Työnkulku käsittelee kerrallaan enintään yhden aktiivisen tehtävän tehtäväluokasta riippumatta.

- Työnkulku tarkistaa aktiivisen tehtävän, määräajat ja jonon tallennetusta tilasta.
- Kun aktiivista tehtävää ei ole, valinta huomioi erääntyneet seurantatehtävät sekä ajastetut, tapahtumaperusteiset ja manuaalisesti pyydetyt ylläpitotehtävät.
- Kelvolliset tehtävät valitaan yhteisillä reiluussäännöillä: tehtäväluokkien vuorottelu ja konfiguroitava saman luokan peräkkäisten tehtävien enimmäismäärä estävät toisen luokan jatkuvan syrjäyttämisen. Luokan sisällä vanhin kelvollinen ja pisimpään odottanut tehtävä saa etusijan. Ensimmäisessä versiossa määräaika ei ohita tehtäväluokkien vuorottelua tai luokan sisäistä ikäjärjestystä: määräaikaa käytetään tehtävän kelpoisuuden ja vanhenemisen arviointiin, ei erilliseksi prioriteettiohitukseksi.
- Vanhentunut tehtävä merkitään `expired`-tilaan eikä sitä käynnistetä. Uudelleenyritykset ovat rajattuja, idempotentteja ja saman suorituksen tapahtumahistoriaan kirjattuja; uusi erillinen suoritus saa uuden `run_id`-tunnisteen.
- Jos aktiivinen tehtävä on yhä voimassa, työnkulku jättää sen ennalleen eikä muodosta rinnakkaista tehtävää.
- Raportintuottaja tai ylläpitotoimija hakee tehtävän omalla aikataulullaan. Tehtäväpyynnön muodostaminen ei edellytä erillistä ilmoitus- tai käynnistysyhteyttä.

Yhteisen työnkulun kiinteä tarkistusväli on **15 minuuttia**. Se on eri asia kuin seuranta- ja ylläpitotehtävien omat suoritus- ja käynnistysehdot. Ajastus on heräte, ei täsmällinen palvelutasolupaus. Manuaalinen työnkulun käynnistys käyttää samoja valinta-, määräaika-, validointi- ja sarjallisuussääntöjä eikä ohita aktiivista tehtävää tai tehtävän käynnistymisehtoja.

#### Sarjallinen tehtävänkäsittely ensimmäisessä versiossa

Ensimmäisessä versiossa seuranta- ja ylläpitotehtävät käyttävät samaa yhteistä jonoa, yhtä aktiivisen tehtävän paikkaa ja yhtä sarjallista suoritusmallia. Erillistä ylläpitojonoa, rinnakkaista ylläpitosuorittajaa tai kahta samanaikaista aktiivista tehtävää ei ole.

- Uusi tehtävä muodostetaan vasta, kun edellinen aktiivinen käsittely on ratkaistu tai sen hyväksyntäodotus on kirjattu ja aktiivinen paikka vapautettu. Hyväksyntäodotuksen jälkeen jatkotoimi käynnistyy tarvittaessa uutena suorituksena.
- Jonon valinta huomioi tehtäväluokan, odotusajan ja erääntymisen. Kun molemmissa luokissa on kelvollisia odottavia tehtäviä, vuorottelu ja konfiguroitava peräkkäisten saman luokan tehtävien enimmäismäärä estävät nälkiintymisen. Ensimmäisessä versiossa määräaika ei muodosta vuorottelun ohittavaa prioriteettipoikkeusta; vanhentuneet tehtävät poistuvat valintakelpoisuudesta.
- Saman luokan sisällä vanhin kelvollinen tehtävä saa etusijan. Jos toisessa luokassa ei ole kelvollisia tehtäviä, jono voi jatkaa toisen luokan tehtävillä.
- Vanhentunutta tehtävää ei suoriteta. Uudelleenyritykset eivät muodosta erillistä jonoa eivätkä rinnakkaista suoritusta.
- `run_id` yksilöi yhden suorituksen; ylläpitotehtävän `maintenance_task_id` tai seurattavan yhdistelmän `tracking_id` yksilöi pysyvän tehtävän/kohteen.
- Usean tehtävän tai toimijan rinnakkaisuus voidaan suunnitella myöhemmin erillisellä päätöksellä.

### Ajojen käynnistämisen hyväksytty toimintamalli

Yhteinen GitHub Actions -tarkistustyönkulku käynnistyy tavoitellusti 15 minuutin välein. Ajastus on heräte, ei tehtäväjonon tietolähde eikä täsmällinen palvelutasolupaus. Jokainen onnistunut tarkistus lukee tallennetun ajotilan uudelleen, joten yksittäisen ajastustapahtuman viivästyminen tai väliin jääminen ei edellytä tapahtumakohtaisen jonon ylläpitoa. Yhdellä tarkistuskerralla muodostetaan enintään yksi uusi tehtäväpyyntö. Väliin jääneitä tarkistuksia ei toisteta jälkikäteen erillisinä raportointiajoina.

Raportintuottajan oma tehtävän noutoajastus on erillinen yhteisen tarkistustyönkulun ajastuksesta. GitHub Actions muodostaa tehtäväpyynnön ja asettaa sen noudettavaksi; raportintuottaja hakee sen omalla aikataulullaan. Erillistä ilmoitus- tai käynnistysyhteyttä ei tarvita.

Manuaalinen käynnistys käynnistää saman tarkistustyönkulun ja käyttää täsmälleen samoja sääntöjä kuin ajastettu käynnistys. Se ei pakota tiettyä aihetta, ohita suoritusväliä tai aktiivista tehtävää eikä muodosta rinnakkaista jonoa.

Aiheen erääntymisväli kuuluu samaan koneelliseen määritykseen, jossa määritellään seurattava aihe-, profiili- ja tehtävätyyppiyhdistelmä. Jokaisella seurattavalla yhdistelmällä on oma suoritusväli. Aikataulua ei määritellä erillisessä yleisessä aikataulurekisterissä eikä tehtävätyypin tai uudelleenkäytettävän profiilin yleisenä oletuksena, koska samaa aihetta, profiilia tai tehtävätyyppiä voidaan käyttää eri yhdistelmissä eri suoritusvälein. Tarkka kenttärakenne ja yksiköt vahvistetaan skeemasuunnittelussa. Yleinen instanssin IANA-aikavyöhyke koskee kaikkia yhdistelmiä, eikä sitä voi ylikirjoittaa.

Seuraava erääntymishetki lasketaan aikataulun suunnitelluista erääntymisrajoista, ei ajon tosiasiallisesta käynnistymishetkestä. Aikavälit ovat puoliksi avoimia muodossa `[from, to)`: alkuhetki sisältyy ja päätehetki ei. Kesä- ja talviaika huomioidaan yleisen IANA-aikavyöhykkeen mukaisesti. Aikataulun käsittely epäonnistuneen ajon jälkeen ja uudelleenyritysten vaikutukset on määritelty kohdassa 2.6.7: epäonnistuminen ei siirrä suunniteltuja erääntymisrajoja eikä anna aiheelle etuoikeutettua uusintavuoroa.

Kun aktiivista tehtävää ei ole, valintaan otetaan vain käytössä olevat, määrityksiltään kelvolliset ja erääntyneet yhdistelmät. Ensin valitaan pisimpään erääntyneenä ollut yhdistelmä. Tasatilanteessa käytetään tallennettua kiertävää järjestystä, jotta tasatilanteet eivät suosi pysyvästi samaa yhdistelmää. Virheellinen määritys ohitetaan ja kirjataan; se ei pysäytä muiden kelvollisten yhdistelmien etenemistä. Yhdellä tarkistuksella valitaan enintään yksi yhdistelmä.

Ajastetut ja manuaaliset tarkistukset käyttävät samaa GitHub Actions -rinnakkaisuudenhallinnan ryhmää. Samanaikaisia tarkistuksia ei suoriteta, eikä käynnissä olevaa tarkistusta peruuteta uuden käynnistyksen vuoksi. Rinnakkaisuudenhallinnan lisäksi aktiivisen tehtävän tila tarkistetaan aina tallennetusta tilasta ennen uuden tehtävän muodostamista.

Käynnistystapahtumat ja tarkistustulokset kirjataan erillään varsinaisista raportointiajoista. Tapahtumasta tallennetaan vähintään yksilöivä tunniste, käynnistystapa (ajastettu/manuaalinen), havaittu ajankohta, työnkulun tulos, mahdollinen virhe, tieto tehtäväpyynnön muodostamisesta sekä muodostetun tehtävän `run_id` ja käytetyt revisiot silloin kun ne ovat saatavilla. Tyhjän jonon tarkistus ei muodosta raportointiajoa. Tarkistuskatko havaitaan vertaamalla viimeisimmän onnistuneen tarkistuksen ajankohtaa 15 minuutin tavoiteväliin; järjestelmä ei väitä tunnistavansa yksittäistä toteutumatta jäänyttä GitHub-ajastustapahtumaa.

Ensimmäisessä versiossa ei toteuteta rinnakkaisia raportointitehtäviä, aihekohtaisia pakotettuja käynnistyksiä, erillistä varaus- tai lukituspalvelua, takautuvien ajojen erillistä jonoa eikä erillistä laaduntarkistusajoa. Tehtävän aikakatkaisut, vaihekohtaiset uudelleenyritysten rajat ja viiveet sekä epäonnistuneen aiheen palautuminen normaaliin jonoon on määritelty kohdassa 2.6.7.

### 2.2.2 Tehtävätyypit, määritysprofiilit ja aihekohtaiset asetukset

Määritykset jaetaan kolmeen tasoon:

1. **Tehtävätyypin määritys** sisältää tehtävätyypin tunnisteen ja kuvauksen, skeemaviittauksen, oletusasetukset, sallitut asetukset ja niiden ylikirjoitettavuuden sekä tehtävätyypin käsittely-, raportointi- ja toimitusvaatimukset.
2. **Määritysprofiilit** ovat uudelleenkäytettäviä, itsenäisiä asetuskokonaisuuksia. Profiililla on tunniste, kuvaus ja asetukset. Yksi tehtävä voi käyttää useita profiileja, ja niiden järjestys on merkityksellinen.
3. **Seurattavan yhdistelmän määritys** yksilöi seurattavan aiheen, tehtävätyypin ja käytettävät profiilit järjestyksessä sekä sisältää kyseisen yhdistelmän asetukset, sallitut ylikirjoitukset ja oman suoritusvälin. Suoritusväli tallennetaan tähän samaan määritykseen, jossa määritellään, mitä aihe-, profiili- ja tehtävätyyppiyhdistelmää seurataan; sitä ei ylläpidetä erillisessä aikataulurekisterissä eikä yleisenä profiili- tai tehtävätyyppiasetuksena. Määritys voi lisäksi sisältää yhdistelmän lähdevalinnan ja lähteiden käyttöasetukset. Lähteiden pysyvät perustiedot eivät kuulu aihekohtaiseen määritykseen, vaan yhteiseen lähderekisteriin.

Tehtävätyypin määritys määrittelee, mitä asetuksia kyseinen tehtävätyyppi hyväksyy ja mitä niistä voidaan ylikirjoittaa. Profiilit eivät voi muuttaa järjestelmätason asetuksia tai lisätä tehtävätyypin skeemassa tuntemattomia asetuksia.

Esimerkkihakemistorakenne:

```text
config/
  task-types/
    news-report.json
    event-monitor.json
  profiles/
    concerts.json
    film-screenings.json
    classical-music.json
    indian-cinema.json
  topics/
    tolkien.json
    concert-topic.json
    indian-film-screenings.json
docs/
  topics/
    tolkien.md
    concert-topic.md
    indian-film-screenings.md
data/
  sources/
    ...
```

Hakemistonimet ja tiedostopolut ovat suunnitteluesimerkkejä; lopullinen rakenne vahvistetaan skeemojen ja nykyisen tiedostorakenteen katselmoinnin yhteydessä.

Tehtävätyyppi sisältää yleiset, saman tehtäväluokan tehtäville kuuluvat oletukset sekä tehtävätyypin oletuslähteet ja mahdolliset pakolliset lähteet. Profiilit täydentävät tehtävätyypin asetuksia esimerkiksi tapahtumalajin, sisältöalueen, genren tai muun uudelleenkäytettävän ominaisuuden mukaan. Seurattavan yhdistelmän määritys sisältää yksittäisen seurannan omat hakusanat, rajaukset, suoritusvälin ja muut erot sekä lähdevalinnan kyseiselle aihe-, profiili- ja tehtävätyyppiyhdistelmälle. Ihmiselle tarkoitetut pitkät toimitukselliset ja menettelyohjeet pidetään Markdown-tiedostoissa; koneellisesti käsiteltävät asetukset ovat JSON-tiedostoissa.

Yksi aihe voi käyttää useita profiileja. Esimerkiksi elokuvanäytösvahti voi yhdistää tapahtumavahdin yleiset oletukset, elokuvanäytösprofiilin ja intialaisen elokuvan profiilin. Konserttivahti voi käyttää tapahtumavahdin ja konserttiprofiilin lisäksi esimerkiksi klassisen musiikin profiilia. Ensimmäisessä versiossa profiilien välisiä riippuvuuksia, kieltoja tai erillistä yhteensopivuusmatriisia ei mallinneta. Profiileja voidaan yhdistää ilman, että niiden tarvitsee ilmoittaa yhteensopivuuttaan keskenään.

Ensimmäisessä versiossa profiilit ovat itsenäisiä määrityksiä: profiili ei peri toista profiilia eikä muodosta rekursiivista riippuvuusketjua. Jokainen profiili kuuluu täsmälleen yhdelle tehtävätyypille; sitä voidaan käyttää useassa saman tehtävätyypin aiheessa, mutta ei toisen tehtävätyypin yhteydessä. Tämä pitää yhdistämisen ennustettavana. Profiilien keskinäinen järjestys ilmoitetaan aihekohtaisessa määrityksessä ja ratkaisee mahdolliset päällekkäiset asetukset.

Asetukset ratkaistaan seuraavassa järjestyksessä:

1. tehtävätyypin oletusasetukset;
2. aihekohtaisessa määrityksessä ilmoitetut profiilit täsmälleen annetussa järjestyksessä;
3. aihekohtaiset asetukset.

Yhdistämissäännöt:

- Sisäkkäiset JSON-objektit yhdistetään rekursiivisesti.
- Myöhempi arvo korvaa aiemman saman asetuksen arvon.
- Taulukot korvataan kokonaan; niitä ei yhdistetä automaattisesti.
- Puuttuva asetus periytyy aiemmalta tasolta.
- `null`-arvolle ei ole yleistä periytymis- tai poistamismerkitystä; merkitys määritellään asetuksen skeemassa.
- Tuntemattomat avaimet ja väärän tyyppiset arvot hylätään skeemavalidoinnissa.
- Tehtävätyypin, profiilien ja aihekohtaisten määritysten rakenteet validoidaan kukin omia skeemojaan vasten. Lopullinen yhdistetty `resolved_config` validoidaan tehtävätyypin skeemaa vasten.
- Ylikirjoituksia saa tehdä vain tehtävätyypin skeemassa erikseen sallituissa asetuskohdissa.
- Suojattuja asetuksia ei voi ylikirjoittaa. Niihin kuuluvat yleinen `timezone`, tehtävän ja seurannan tunnisteet (`topic_id`, `task_type`, `run_id`, `tracking_id`), revisiotunnisteet sekä tehtäväpyynnön rakenteelliset ja tietosopimuksen vaatimukset.
- Ensimmäisessä versiossa tehdään vain määritysten välttämättömät yhteensopivuus- ja ristiriitatarkistukset. Yleistä dynaamista sääntömoottoria tai käyttäjän määrittelemiä yhdistämisfunktioita ei toteuteta.

Oletusarvot määritellään tehtävätyypin määrityksessä, eivät skeeman automaattisesti soveltamina arvoina. Skeema määrittelee rakenteen, tietotyypit, pakollisuuden, rajat ja sallitut ylikirjoitukset. Jos pakolliselle asetukselle ei ole tehtävätyypin oletusarvoa, se on annettava profiilissa tai aihekohtaisessa määrityksessä. Puuttuva pakollinen arvo estää tehtäväpyynnön muodostamisen. `null` hyväksytään vain, jos kyseisen asetuksen skeema sallii sen ja määrittelee sen merkityksen.

Määritykset validoidaan sekä yksittäin että yhdistettynä. Tarkistuksiin kuuluvat rakenteen ja tietotyyppien lisäksi tunnisteiden syntaksi, sallitut rajat, ylikirjoitettavuus, tehtävätyypin ja profiilien soveltuvuus sekä pakollisten arvojen läsnäolo. Ensimmäisessä versiossa ei rakenneta yleistä profiilien yhteensopivuusmatriisia tai automaattista ristiriitojen korjausta.

Yleinen aikavyöhyke on järjestelmätason asetus. Se sisältyy aina tehtäväpyynnön `resolved_config.timezone`-kenttään, mutta profiilit tai aihekohtaiset määritykset eivät voi ylikirjoittaa sitä. Samoin tehtävän tunnisteita, revisioita tai tietosopimuksen rakenteellisia vaatimuksia ei voi muuttaa määritystasoilla.

Määritykset luetaan niissä ilmoitetuista muuttumattomista Git-commit-revisioista. Kukin määritys validoidaan erikseen, asetukset yhdistetään sovitussa järjestyksessä ja lopullinen kokonaisuus validoidaan vielä tehtävätyypin skeemaa vasten. Vasta onnistuneen validoinnin jälkeen GitHub Actions tallentaa valmiin konfiguraation tehtäväpyynnön `resolved_config`-kenttään.

`resolved_config` on ajokohtainen, muuttumaton snapshot kaikista suorituksen asetuksista. Se sisältää aina yleisen `timezone`-asetuksen. Raportintuottaja käyttää ainoastaan tätä valmista kokonaisuutta eikä hae määrityksiä uudelleen tai toteuta omaa yhdistämislogiikkaa. Käytettyjen määritysten Git-revisiot säilyttävät jäljitettävyyden ja mahdollistavat konfiguraation rekonstruoinnin.

Jos jokin määritys on virheellinen, ristiriitainen tai siitä puuttuu pakollinen arvo, tehtäväpyyntöä ei muodosteta. Virhe kirjataan syineen ja sijaintitietoineen. Aiemmin aktiivista tehtävää ei korvata, jono ei jää epäselvään tilaan eikä järjestelmä tee automaattisia korjauksia, päättele puuttuvia arvoja tai muodosta osittaista `resolved_config`-kokoonpanoa.

Tehtävätyyppien, profiilien ja aihekohtaisten määritysten omat JSON Schema -skeemat validoivat niiden rakenteet. Tehtävätyypin skeema määrittelee lisäksi lopullisen `resolved_config`-rakenteen ja sallitut ylikirjoitukset. Markdown-ohjeet versioidaan Gitissä ja niihin viitataan tehtäväpyynnöstä.

Skeemakokonaisuus toteutetaan JSON Schema Draft 2020-12 -standardilla. Yhteiseen ohjelmistorepoon kuuluvat seuraavat skeemat:

1. tehtävätyypin määrityksen skeema;
2. tehtävätyyppikohtainen asetusskeema, jota tehtävätyypin määritys viittaa;
3. määritysprofiilin skeema;
4. aihekohtaisen määrityksen skeema;
5. lähderekisterin skeema;
6. tehtäväpyynnön skeema;
7. toimitusmetatietojen skeema;
8. toimituspaketin tulostilakohtaiset skeemat;
9. vastaanottajan kanonisen ajotietueen ja tapahtumahistorian skeemat.

Tehtävätyypin määrityksen rakenne sisältää `schema_version`-, `id`-, `description`-, `config_schema`-, `defaults`-, `overridable_paths`-, `processing`-, `reporting`- ja `instruction`-kentät. `overridable_paths` ilmaisee JSON Pointer -polkuina täsmälleen ne asetuskohdat, joita profiilit ja aihekohtainen määritys saavat ylikirjoittaa. Tehtävätyyppikohtainen asetusskeema määrittelee `resolved_config`-objektin rakenteen, tietotyypit, pakollisuuden, rajat ja tuntemattomien kenttien hylkäämisen.

Määritysprofiilin rakenne sisältää `schema_version`-, `id`-, `task_type`-, `description`-, `settings`- ja `instruction`-kentät. Profiilin `task_type`-arvon on vastattava tehtäväpyynnössä valittua tehtävätyyppiä. Profiili ei peri toista profiilia. Aihekohtainen määritys sisältää `schema_version`-, `topic_id`-, `task_type`-, `enabled`-, `profiles`-, `settings`-, `source_registry`- ja `instruction`-tiedot. Profiiliviittaukset säilyttävät järjestyksen.

Yhteinen lähderekisteri tallennetaan ensimmäisessä versiossa yhteen tiedostoon `data/sources/registry.json`, jonka juurikentät ovat `schema_version` ja `sources`. Keskitetty tiedosto helpottaa koko rekisterin tunnisteiden yksilöllisyyden ja viittausten validointia. Hakemistorakenne ja tiedostopolut määritellään tavoitetilan mukaisesti puhtaalta pöydältä; vanhan toteutuksen tiedostorakennetta ei käytetä lähtökohtana.

Lähteen tietue sisältää kentät `id`, `name`, `publisher`, `source_type`, `description`, `homepage_url`, `languages`, `regions`, `reliability`, `reliability_notes`, valinnaiset `timezone` ja `timezone_basis`, `technical_access` sekä `channels`. Lähdetyypit ovat `news_media`, `official_source`, `social_media`, `forum`, `blog`, `database`, `video_platform`, `event_listing` ja `other`. Luotettavuusluokitus on `high`, `medium`, `low` tai `unassessed`; se on lähteen toimituksellinen arvio, ei tae yksittäisen sisällön oikeellisuudesta. Kielet ilmaistaan BCP 47 -tunnisteilla ja alueet ISO 3166-1 alpha-2 -koodeilla tai arvolla `global`. Tyhjä lista tarkoittaa määrittelemätöntä tietoa.

Jokaisella lähteellä on vähintään yksi sisältökanava. Kanavalla on `channel_id`, `name`, `url`, `channel_type`, `content_scope`, mahdolliset kieli- ja aluetarkennukset, valinnaiset `timezone` ja `timezone_basis` sekä oma `technical_access`. Kanavatyypit ovat `website`, `rss`, `api`, `social_profile`, `video_channel`, `database_endpoint`, `event_calendar` ja `other`. Kanavien valinta on aina eksplisiittinen: pelkkä lähdeviittaus ilman kanavatunnistetta ei tarkoita kaikkien kanavien valitsemista.

Lähdetason `technical_access` kuvaa julkaisijaa tai verkkopalvelua yleisesti ja voi sisältää `access_model`-arvon (`public`, `account_required`, `subscription_required`, `mixed`, `unknown`), `terms_url`-, `api_documentation_url`-, `usage_limit_notes`- ja `notes`-tiedot. Kanavatason tekniset tiedot voivat tarkentaa käyttömallia sekä kuvata `content_format`-arvon (`html`, `rss`, `atom`, `json`, `xml`, `pdf`, `video`, `mixed`, `unknown`), JavaScript-riippuvuuden, sivutustavan (`none`, `page_number`, `cursor`, `infinite_scroll`, `unknown`) ja kanavakohtaiset käyttörajoitteet. Ajokohtaiset HTTP-tilat, vasteajat, avaus- ja lukemisvirheet sekä onnistumiset tallennetaan ajohistoriaan. Aikavyöhyke ja sen määrityksen peruste annetaan aina yhdessä.

Lähde- ja kanavatunnisteet noudattavat hyväksyttyä slug-syntaksia. Lähdetunniste on rekisterissä yksilöllinen ja kanavatunniste globaalisti yksilöllinen. Tunniste säilyy nimen tai osoitteen muuttuessa, eikä poistettua tunnistetta käytetä uudelleen. Kanava kuuluu täsmälleen yhdelle lähteelle.

Tehtävätyypin määrityksessä on `default_sources`- ja `required_sources`-luettelot. Oletuslähteen käyttömerkintä yksilöi `source_id`-tunnisteen, `priority`-arvon, `roles`-roolit ja valitut `channels`. Tärkeys on kokonaisluku 1–5, jossa 1 on tärkein; uuden lähteen oletustärkeys on 3. Roolit ovat `primary`, `discovery`, `verification`, `official_confirmation` ja `context`. Lähdemerkinnän tärkeys ja roolit toimivat kanavien oletusarvoina, ja kanavakohtaiset käyttöasetukset voivat korvata ne sekä sisältää kanavakohtaiset seurantahuomiot. Roolitaulukko korvataan kokonaan. Rekisterin pysyviä perustietoja ei voi muuttaa näillä käyttöasetuksilla. Pakollinen lähde määritellään täsmällisenä `source_id`–`channel_id`-parina, jonka on löydyttävä tehtävätyypin oletuslähteistä.

Aihekohtainen lähdevalinta on aiheen ja tehtävätyypin yhdistelmäkohtainen `source_selection`-objekti, jossa ovat `mode`- ja `entries`-kentät. Jos objekti puuttuu, oletus on `extend` ilman lisämerkintöjä. `inherit`-toimintatapa käyttää oletuslistaa sellaisenaan eikä salli `entries`-merkintöjä. `extend` säilyttää oletukset ja sallii lisäykset sekä käyttöasetusten tarkentamisen; oletuslähteitä ei voi poistaa. `replace` korvaa valinnaiset oletuslähteet aihekohtaisella listalla, mutta pakolliset lähteet säilyvät. Puuttuva pakollinen pari lisätään alkuperäisine oletusasetuksineen; mukana olevan pakollisen parin asetuksia voidaan tarkentaa, mutta sitä ei voi poistaa.

Lopullisen listan järjestys on deterministinen: `inherit`-tilassa oletusjärjestys, `extend`-tilassa oletusjärjestys ja sen jälkeen uudet merkinnät aihekohtaisessa järjestyksessä, `replace`-tilassa aihekohtainen järjestys ja lopuksi puuttuvat pakolliset parit `required_sources`-järjestyksessä. Tärkeys ei määrää listajärjestystä. Sama lähde–kanava-pari saa esiintyä lopullisessa listassa vain kerran.

Validointi tarkistaa lähde- ja kanavatunnisteiden yksilöllisyyden, lähteen vähintään yhden kanavan, kanavan omistajuuden, absoluuttiset HTTP/HTTPS-osoitteet, aikavyöhykkeen ja määritysperusteen parillisuuden, kieli-, alue- ja luokitteluarvojen kelvollisuuden, kaikki rekisteriviittaukset, pakolliset parit, duplikaatit sekä toimintatapojen säännöt. `inherit` ei salli aihekohtaisia merkintöjä, `extend` ei saa poistaa oletuksia ja `replace` ei saa poistaa pakollisia lähteitä. Puuttuvia lähteitä tai kanavia ei korvata automaattisesti.

Rekisterin ulkopuolinen lähdehaku ja uusien lähteiden rekisteröinti määritellään kahtena itsenäisenä asetuksena. `source_discovery.mode` saa arvon `disabled` tai `use_unregistered`: ensimmäinen rajoittaa käytön tehtäväpyynnön rekisteriin, jälkimmäinen sallii raportintuottajan etsiä ja käyttää uusia lähteitä kyseisessä ajossa. `source_registry_addition.mode` saa arvon `disabled`, `propose` tai `automatic`: lähteitä ei tallenneta, niistä muodostetaan ylläpitäjän tarkistettavia ehdotuksia tai ne lisätään rekisteriin automaattisesti validoinnin jälkeen. Molemmat ovat tehtävätyypin asetuksia, joita profiilit ja aihekohtainen määritys voivat ylikirjoittaa aiemmin hyväksytyn asetusten yhdistämisjärjestyksen ja ylikirjoitettavuussääntöjen mukaisesti. Jos lähdehaku on `disabled`, rekisteröintiasetus ei yksin etsi uusia lähteitä eikä sillä ole rekisteröitävää sisältöä.

Raportintuottaja ei koskaan muuta ajossa käytettävää lähderekisteriä. Tehtäväpyynnön `instance_revision` pysyy ajon ajan muuttumattomana snapshotina. Rekisterin ulkopuoliset lähteet voidaan käyttää ajossa lähdehaun salliessa, mutta niiden lähdetiedot ja mahdolliset rekisteröintiehdotukset toimitetaan erillisinä ajon tulostietoina. Ehdotukset käsitellään vasta, kun ajo on päättynyt. `disabled`-tilassa pysyvää ehdotusta ei tallenneta, `propose`-tilassa ehdotus asetetaan ylläpitäjän hyväksyttäväksi ja `automatic`-tilassa ehdotus validoidaan ja lisätään rekisteriin hallitussa päivityksessä. Uusi rekisterirevisio tulee käyttöön vasta seuraavissa ajoissa.

Rekisteröinti edellyttää lähteen perustietojen ja vähintään yhden sisältökanavan validointia sekä duplikaattitarkistusta. Tarkistus vertaa vähintään julkaisijaa ja lähde-/kanavaosoitteita sekä muita käytettävissä olevia tunnistetietoja; olemassa olevaan lähteeseen kuuluva uusi kanava liitetään olemassa olevaan lähteeseen eikä samaa lähdettä luoda uudelleen. Automaattisesti lisätyn lähteen luotettavuusluokitus on `unassessed`, kunnes se on erikseen arvioitu. Alkuperä ja löytämisajankohta säilytetään. `propose`-tilassa ylläpitäjän hyväksyntä vaaditaan ennen rekisteriin lisäämistä; `automatic` ei tarkoita toimituksellisen luotettavuuden automaattista hyväksymistä. Käytettyjen rekisterin ulkopuolisten lähteiden alkuperä ja tila on erotettava ajon tiedoissa rekisteriin kuuluvista lähteistä.

Lähde-ehdotus on lähdekohtainen tietue, jossa ovat pakolliset `schema_version`, vastaanottajan luoma pysyvä `proposal_id`, `status`, `source`, `channels`, `provenance` ja `rationale` sekä valinnainen `producer_assessment` ja käsittelyvaiheessa muodostuva `decision`. Tietue tallennetaan polkuun `data/source-proposals/{proposal_id}.json`. Yksi ehdotus koskee yhtä lähdettä ja sisältää vähintään yhden sisältökanavan. Ehdotuksen lähdetiedoista jätetään pois rekisteriin lisättäessä annettavat `id`, `reliability` ja `reliability_notes`; kanavista jätetään pois rekisteriin lisättäessä annettavat `channel_id`-tunnisteet. Kanavat kuuluvat ehdotuksen lähteeseen rakenteensa perusteella. Lähteen ja kanavien muut tiedot noudattavat lähderekisterin vastaavia tietomalliperiaatteita, eikä puuttuvia tietoja arvata.

`provenance` sisältää vähintään `discovered_at`- ja `discovery_method`-tiedot sekä ehdotuksen tuottaneen ajon `run_id`-viitteen. Se voi sisältää lisäksi `discovered_via`-tiedon (löytämiseen johtanut lähde tai kanava ja URL) sekä `discovery_evidence`-tietoja, joiden avulla löytö voidaan tarkistaa. `run_id` tallennetaan vain tähän ryhmään; sitä ei toisteta erillisessä `originating_run`-kentässä. `rationale` kuvaa lähteen soveltuvuutta seurattavaan aiheeseen, sen tuomaa lisäarvoa ja käytön rajoitteita.

Raportintuottaja voi valinnaisesti liittää ehdotukseen alustavan luotettavuusarvion `producer_assessment`-objektissa. Se sisältää arvion luokan (`high`, `medium` tai `low`), arvion varmuustason (`low`, `medium` tai `high`), perustelun, arviointia tukevat lähteet tai muut todennettavat havainnot sekä tunnistetut epävarmuudet. Arvio on raportintuottajan perusteltu ehdotus, ei lähderekisterin virallinen luotettavuusluokitus eikä yksittäisen lähdesisällön oikeellisuuden tae. Arvio voidaan jättää kokonaan pois. Rekisteriin siirrettävän lähteen virallinen `reliability` määritetään erikseen ylläpitokäsittelyssä; jos luotettavuutta ei ole arvioitu riittävästi, arvo on `unassessed`. Ylläpitoarvio ei saa käsitellä tuottajan arviota automaattisesti vahvistettuna tosiasiana.

Ehdotuksen tilat ovat `pending`, `approved`, `rejected` ja `merged`. `decision` säilyttää ratkaisijan, ratkaisuajan ja perustelun; yhdistämisessä se yksilöi myös kohteena olevan olemassa olevan lähteen. `approved` tarkoittaa hyväksyttyä ehdotusta, jonka rekisterimuutos on vielä tekemättä tai varmentamatta. `merged` asetetaan vasta, kun rekisterimuutos on tehty ja sen tulos varmennettu. Epäonnistunut rekisteripäivitys ei saa muuttaa ehdotusta `merged`-tilaan. Git-historia säilyttää ehdotuksen aiemmat versiot.

Vastaanottaja tarkistaa ehdotuksen rakenteen, pakolliset tiedot, lähde- ja kanava-URL-osoitteet, viittausten johdonmukaisuuden sekä duplikaatit sekä rekisteriä että muita ehdotuksia vasten. Jos uusi kanava kuuluu jo rekisterissä olevaan lähteeseen, sitä käsitellään olemassa olevan lähteen kanavan lisäyksenä eikä luoda rinnakkaista lähdetietuetta. Ehdotuksen lähde- ja kanavatunnisteet annetaan vasta rekisteriin siirrettäessä. `propose`-tilassa rekisterimuutos edellyttää ylläpitäjän hyväksyntää; `automatic`-tila ei ohita rakenteellista validointia tai duplikaattitarkistuksia. Hyväksytty rekisterimuutos vaikuttaa vasta myöhemmin muodostettaviin tehtäväpyyntöihin. Ensimmäisessä versiossa ehdotuksia käsitellään GitHubissa tiedostoina, eikä erillistä käyttöliittymää toteuteta.

Lähdekohtaiset ajohavainnot sisältävät lähteen tunnisteen, tarkistuksen tilan (`attempted` tai `not_attempted`) ja yksittäiset avausyritykset. Jokaisella yrityksellä on pysyvä, yksilöllinen `check_attempt_id`, lähde- ja sisältökanavatunnisteet, `run_id`, ajankohta, pyydetty URL-osoite, avauksen tulos (`opened` tai `failed`), epäonnistumisen syyluokka silloin kun se voidaan tunnistaa sekä sisällön luettavuus (`readable`, `partial`, `unreadable` tai `not_assessed`). Sama yritys lasketaan tilastoihin vain kerran myös silloin, kun ajoaineisto käsitellään uudelleen. `not_attempted` ei ole avausyritys eikä epäonnistuminen, eikä sitä lasketa onnistumisasteen nimittäjään. Avaamisen tekninen onnistuminen, sisällön luettavuus sekä sisällön hyödyllisyys tai relevanssi ovat erillisiä tuloksia.

Tilastoinnin perusyksikkö on sisältökanavan yksittäinen avausyritys. Lähdekohtaiset tunnusluvut muodostetaan laskemalla yhteen lähteen kaikkien sisältökanavien yritykset; kanavakohtaisia prosentteja ei keskiarvoisteta. Avausyritysten onnistumisaste lasketaan kaavalla onnistuneet avaukset / (onnistuneet avaukset + epäonnistuneet avaukset) × 100. Vain `opened` on onnistuminen ja `failed` epäonnistuminen. Puuttuva tai tuntematon tulos ei muutu onnistumiseksi eikä epäonnistumiseksi. Ajokohtainen onnistumisaste lasketaan niiden ajojen osuutena, joissa vähintään yksi sisältökanavan avaus onnistui, kaikista ajoista, joissa vähintään yhtä kanavaa yritettiin avata. Molempien tunnuslukujen yhteydessä näytetään osoittaja, nimittäjä ja otoskoko.

Yleiset epäonnistumisen syyluokat ovat `timeout`, `connection_error`, `dns_error`, `tls_error`, `http_client_error`, `http_server_error`, `rate_limited`, `access_restricted`, `content_error` ja `unknown`. Tarkempi tekninen tulos, kuten HTTP-status, säilytetään mahdollisuuksien mukaan. Tuntematonta syytä ei arvata.

Valvomo johtaa tilastot kanoniseen ajohistoriaan tallennetuista alkuperäisistä avausyrityksistä; raportintuottajan valmiiksi laskemia prosentteja ei käytetä lähdetietona. Tilastot lasketaan deterministisesti alkuperäisistä havainnoista, eikä laskenta muuta ajohistoriaa. Uudet kanoniset havainnot tulevat mukaan seuraavaan laskentaan. Mahdollinen suorituskykyvälimuisti on johdettua, uudelleen rakennettavaa tietoa eikä tilastojen auktoritatiivinen lähde.

Tarkastelujaksojen oletusarvot ovat viimeiset 30 päivää, viimeiset 90 päivää ja koko tallennettu historia. Sovelluksen yleisessä konfiguraatiossa määritellään kaikki tilastojen laskentaan ja huomautusten muodostamiseen vaikuttavat numeeriset arvot, mukaan lukien tarkastelujaksojen pituudet, vähimmäisotoskoot, vähimmäisajojen määrät ja onnistumisasteen raja-arvot. Oletusarvot 30 päivää, 90 päivää, viisi avausyritystä, kolme eri ajoa ja 50 prosentin onnistumisaste ovat lähtöarvoja, eivät kovakoodattuja vakioita. Konfiguraation arvot validoidaan, ja samaa asetusta käytetään johdonmukaisesti sekä laskennassa että Valvomon esityksessä.

Kaikki tilastojen aikaleimat, laskentahetket ja tarkastelujaksojen rajat määräytyvät sovelluksen yleisessä konfiguraatiossa määritellyn IANA-aikavyöhykkeen (`timezone`) mukaisesti. Aikavyöhykettä ei määritellä erikseen tilastoille eikä sitä päätellä käyttäjän tai suoritusympäristön sijainnista. Tarkastelujakson alku- ja loppurajat muodostetaan tämän aikavyöhykkeen sääntöjen mukaan; kesä- ja talviaika huomioidaan. Rajaus on alkupäästä mukaan ottava ja loppupäästä poissulkeva (`[start, end)`). Aikaleimoja voidaan verrata sisäisesti yksiselitteisinä ajanhetkinä, mutta näytettävä aika ja jakson rajat esitetään sovelluksen aikavyöhykkeessä offsetin kanssa. Valvomo näyttää käytetyn tarkastelujakson ja viimeisimmän laskenta-ajankohdan.

Tilastoja voidaan suodattaa aiheen, tehtävätyypin, lähteen, sisältökanavan ja tarkastelujakson mukaan. Näytettäviä tietoja ovat yritysten, onnistumisten ja epäonnistumisten määrät, onnistumisaste osoittajineen ja nimittäjineen, viimeisin onnistuminen ja epäonnistuminen, virheluokkien jakauma, ajokohtainen onnistumisaste sekä kehitys tarkastelujaksolla. Prosenttia ei näytetä ilman luotettavaa nimittäjää, ja otoskoko näytetään aina. Puuttuva tai keskeneräinen historia ilmaistaan puuttuvana tietona, ei nollatuloksena.

Toistuvan epäonnistumisen alustava nostokriteeri käyttää sovelluksen konfiguraatiossa määriteltyjä raja-arvoja. Oletusarvoisesti huomautus muodostetaan, kun lähteellä on vähintään viisi avausyritystä vähintään kolmessa eri ajossa ja onnistumisaste on alle 50 prosenttia viimeisten 30 päivän aikana. Viimeisimmät peräkkäiset epäonnistumiset voidaan näyttää erillisenä huomiona. Pienet otokset, käyttörajoitukset, tilapäiset virheet ja puutteellinen historia tuodaan näkyviin. Huomautus pyytää ylläpitäjää arvioimaan tilanteen; se ei muuta lähteen luotettavuusluokitusta, käyttöasetuksia tai rekisteriä eikä poista tai poista käytöstä lähdettä automaattisesti.

Valvomon tulee esittää lähdetilastojen yhteenveto ja suodatettavat lähde- ja kanavakohtaiset tiedot sekä toistuvien epäonnistumisten huomautukset. A8 määrittelee tietosisällön ja laskennan; näkymien tarkka asettelu ratkaistaan Valvomon käyttöliittymäsuunnittelussa. Laskennan oikeellisuus varmennetaan myöhemmissä testeissä deterministisillä testiaineistoilla. Testien tulee kattaa onnistumis- ja epäonnistumismäärät, `not_attempted`-tilan poissulkeminen, yrityksen kaksoislaskennan esto, lähde- ja kanavakohtainen koonti, tarkastelujaksojen rajat ja aikavyöhykkeen kesä-/talviaikamuutokset, ajokohtainen onnistumisaste, tuntemattomat virheluokat, puuttuva tai keskeneräinen historia sekä konfiguroitavien nostokriteerien rajatapaukset.

Lähdevalinnan tasot ovat tehtävätyypin `default_sources` ja `required_sources` sekä aiheen ja tehtävätyypin yhdistelmän `source_selection`. Pakolliset lähteet yksilöidään täsmällisinä lähde–kanava-pareina, ja niiden on löydyttävä oletuslähteistä. Aihekohtainen valinta käyttää `inherit`-, `extend`- tai `replace`-toimintatapaa. `inherit` säilyttää oletukset sellaisinaan; `extend` (oletus) säilyttää oletukset ja sallii lisäykset sekä käyttöasetusten tarkentamisen; `replace` korvaa valinnaiset oletukset aihekohtaisella listalla, mutta pakolliset lähde–kanava-parit säilyvät aina. Puuttuvat pakolliset parit lisätään `replace`-tilassa alkuperäisine oletusasetuksineen. Listajärjestys määräytyy toimintatavan mukaan ja on erillinen tärkeysarvosta. Sama lähde–kanava-pari esiintyy lopullisessa listassa vain kerran. Lähteen perustiedot, tehtäväkohtaiset käyttöasetukset ja ajokohtaiset havainnot pidetään erillään.

Markdown-ohjeille ei tehdä JSON Schemaa. Ohjeiden validointi tarkistaa yksilölliset tunnisteet, tiedoston olemassaolon oikeassa repositoriossa ja kiinnitetyssä commitissa, turvalliset repositoriojuureen suhteutetut polut, ohjeiden järjestyksen ja duplikaattien puuttumisen sekä sen, etteivät ohjeet ole ristiriidassa koneellisten määritysten kanssa. Markdown-etusivua tai muuta rinnakkaista metatietomuotoa ei lisätä.

Kaikki skeemojen `$ref`-viittaukset ratkaistaan samasta kiinnitetystä ohjelmistorevisiosta; ulkoisia tai muuttuvia skeemalähteitä ei käytetä. Määritykset validoidaan yksittäin ja yhdistetty `resolved_config` tehtävätyyppikohtaista asetusskeemaa vasten. Lisäksi ohjelmallisesti tarkistetaan esimerkiksi objektien sisäisten tunnisteiden yksilöllisyys, aikaleimojen offsetien vastaavuus yleiseen IANA-aikavyöhykkeeseen sekä repositorio- ja polkuviittausten eheys. Virhe ilmoittaa tiedoston, kenttäpolun ja syyn ja estää tehtävän muodostamisen.

Tehtäväpyynnön Markdown-ohjeviittaukset kootaan `instructions`-taulukkoon. Jokainen viittaus sisältää repositorion, polun ja kyseisen repositorion muuttumattoman commit-SHA:n: ohjelmistorepon yleiset ohjeet sidotaan `software_revision`-tunnisteeseen ja instanssirepon aihe- ja profiilikohtaiset ohjeet `instance_revision`-tunnisteeseen. Taulukko sisältää eksplisiittisen luettelon kaikista kyseisen tehtävän käsittelyssä pakollisesti luettavista ohjeista. Jokaisella käytettävällä profiililla on oma Markdown-ohjetiedostonsa JSON-määrityksen lisäksi. Profiilin Markdown-ohjeen lukeminen on pakollista aina, kun profiilia käytetään.

Ohjeet luetellaan tehtäväpyynnössä tässä järjestyksessä:

1. yhteinen raportintekijän perusprompti ohjelmistoreposta;
2. tehtävätyypin Markdown-ohje;
3. käytettyjen profiilien Markdown-ohjeet siinä järjestyksessä kuin profiilit on ilmoitettu aihekohtaisessa määrityksessä ja yhdistetty konfiguraatioon;
4. aihekohtainen Markdown-ohje.

Jokainen `instructions`-taulukon alkio yksilöi ohjeen `id`-, `repository`-, `path`- ja `revision`-kentillä. Raportintuottaja lukee kaikki luetellut tiedostot eikä päättele muita ohjeita automaattisesti hakemistorakenteesta tai profiilien tunnisteista. Kaikki ohjeet haetaan alkion `revision`-kentän osoittamasta commitista, jonka on oltava sama kuin kyseisen repositorion `software_revision`- tai `instance_revision`. Näin myös profiilien ohjeet pysyvät muuttumattomina koko tehtävän käsittelyn ajan.

Esimerkkirakenne:

```json
{
  "instructions": [
    {
      "id": "news-report",
      "repository": "software",
      "path": "docs/task-types/news-report.md",
      "revision": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    {
      "id": "film-screenings",
      "repository": "instance",
      "path": "docs/profiles/film-screenings.md",
      "revision": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    },
    {
      "id": "indian-cinema",
      "repository": "instance",
      "path": "docs/profiles/indian-cinema.md",
      "revision": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    },
    {
      "id": "indian-film-screenings",
      "repository": "instance",
      "path": "docs/topics/indian-film-screenings.md",
      "revision": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    }
  ]
}
```

Esimerkki havainnollistaa viittausten rakennetta, repositoriovalintaa ja lukujärjestystä; lopulliset repositorioiden nimet ja tiedostopolkurakenne vahvistetaan teknisessä määrittelyssä.

#### Skeemojen tiedostokokonaisuus ja validoinnin toteutusperiaatteet

Skeemojen ja validoinnin suunnitteluratkaisut on hyväksytty. Toteutus käyttää JSON Schema Draft 2020-12 -standardia. Skeemat sijoitetaan yhteiseen ohjelmistorepoon, kun taas instanssin varsinaiset määritykset ja aineistot pysyvät instanssirepositoriossa. Jokaisella itsenäisellä tietotyypillä on oma pääskeemansa, ja toistuvia rakenteita varten tehdään yhteisiä osaskeemoja.

Skeemojen alustava hakemistorakenne:

```text
schemas/
  common/
    identifier.schema.json
    revision.schema.json
    timestamp.schema.json
    file-reference.schema.json
    source-reference.schema.json
    error.schema.json
  definitions/
    task-type.schema.json
    task-config.schema.json
    profile.schema.json
    topic.schema.json
    source-registry.schema.json
  contracts/
    task-request.schema.json
    delivery-metadata.schema.json
    delivery-package.schema.json
    run-record.schema.json
  examples/
```

Tiedostonimet ovat englanninkielisiä, pienaakkosin ja yhdysmerkein. Skeemojen `$id`-tunnisteet ovat vakaita eivätkä riipu repositorion nimestä tai polusta. Skeemojen väliset skeemojen `$ref`-viittaukset ratkaistaan paikallisesti ohjelmistorevision sisältämästä skeemakokonaisuudesta; ajonaikaisia ulkoisia skeemahakuja ei tehdä. Hakemistorakenne ja yksittäisten skeematiedostojen tarkka sisältö toteutetaan myöhemmässä toteutusvaiheessa tämän hyväksytyn mallin mukaisesti.

Skeemakokonaisuus jaetaan neljään vastuualueeseen: (1) määritykset, (2) tehtävän käynnistys, (3) tuottajan toimitus ja (4) vastaanottajan ajohallinta. Tämä jako ohjaa skeemojen ryhmittelyä, eikä se tarkoita yhtä skeematiedostoa kutakin kokonaisuutta kohti. Jokaisella itsenäisellä tietotyypillä on oma pääskeemansa.

Yhteisiä osaskeemoja käytetään toistuville rakenteille. Niihin kuuluvat vähintään tunnisteet, Git-revisiot, aikaleimat, aikavälit, tiedosto- ja repositorioviittaukset, lähde- ja sisältökanavaviittaukset, URL-osoitteet, virhekuvaukset sekä laaduntarkistusten havaintotietueet. Osaskeemojen tarkka tiedostojako ja nimeäminen viimeistellään skeemojen toteutussuunnittelussa.

Kaikilla skeemoilla on vakaa `$id`, joka ei riipu repositorion nimestä tai tiedostopolusta, ja `$schema` ilmoittaa käytetyn JSON Schema -version. Tietoaineiston `schema_version` yksilöi sen käyttämän tietosopimuksen version. `format`-tarkistukset otetaan validointikirjastossa eksplisiittisesti käyttöön.

Tehtävätyypin määrityksen laaduntarkistukset määritellään tietueina, joissa ovat:
- `check_id`: pysyvä, tehtävätyypin sisällä yksilöllinen tunniste;
- `name`: tarkistuksen nimi;
- `description`: tarkistuksen tarkoitus ja sisältö;
- `required`: tieto siitä, kuuluuko tarkistus tehtävätyypin vaadittuun tarkistuskattavuuteen;
- `parameters`: tarkistuksen mahdolliset tehtävätyyppikohtaiset asetukset.

Tarkistuksen tunniste ei riipu sen nimestä tai kuvauksesta. Tunnistetta ei muuteta kuvauksen täsmentyessä, eikä poistettua tunnistetta oteta uudelleen käyttöön. Toimituksen `check_id` viittaa tehtävätyypin määrityksessä määriteltyyn tarkistukseen. Tarkistuksen nimi ja kuvaus säilyvät määrityksessä, eikä niitä kopioida ajokohtaiseen tulostietueeseen.

`parameters` on aina mukana oleva objekti. Asetuksettomassa tarkistuksessa se on tyhjä objekti (`{}`). Parametrien sallittuja JSON-tietotyyppejä ovat merkkijono, numero, kokonaisluku, totuusarvo, taulukko ja objekti; tarkistuskohtainen skeema määrittelee käytettävät kentät, tarkat tyypit, rajat, sallitut arvot ja pakollisuuden. Tuntemattomat parametrit hylätään. Parametrien oletusarvot määritellään tarkistuskohtaisessa skeemassa. Määritysten käsittely soveltaa skeemassa määriteltyä oletusarvoa, jos arvoa ei ole annettu; JSON Schema -skeeman `default`-annotaatio ei yksinään muuta aineistoa. Oletusarvon käyttö ei muodosta erillistä ajokohtaista tulosta. Parametrien tarkat nimet ja rakenteet määritellään tarkistuskohtaisesti.

`check_id` on yksilöllinen tehtävätyypin sisällä. Sama tunniste voi esiintyä eri tehtävätyypeissä, jos kyse on samasta käsitteellisestä tarkistuksesta. Tunniste ei riipu nimestä, kuvauksesta, parametreista tai teknisestä toteutuksesta. Yhteensopiva kuvauksen tai parametrien täsmennys ei edellytä tunnisteen vaihtamista; olennaisesti muuttunut käsitteellinen tarkoitus edellyttää uutta tunnistetta. Poistettua tunnistetta ei käytetä uudelleen. Tarkistuksella ei ole omaa versionumerokenttää: käytetty määrittely tunnistetaan tehtävätyypin määrityksen ja tehtäväpyynnön `instance_revision`-revisiotiedon avulla.

#### A2:n hyväksytty laaduntarkistusmalli

Laaduntarkistukset valitaan tehtävätyypin mukaan; kaikille tehtävätyypeille ei ole yhteistä pakollista tarkistusjoukkoa. Ensimmäisessä versiossa käytetään uudelleenkäytettävää tarkistustyyppien kirjastoa. Tehtävätyyppi valitsee tarkistukset ja määrittelee niiden pakollisuuden sekä parametrit. Tarkistuksen `required` tarkoittaa, että ajokohtainen tulostietue on toimitettava, ei sitä, että tuloksen pitäisi olla `passed` tai ettei tarkistuksessa saisi olla havaintoja. Tulosluokat säilyvät: `passed`, `issues_found`, `not_run`, `not_applicable` ja `execution_error`. Yleistä automaattista vakavuusrajaa tai vastaanottajan uutta laatupäätöstä ei lisätä.

Jokaisella tarkistustyypillä on oma parametriskeemansa, joka määrittelee parametrien nimet, tyypit, pakollisuuden, oletusarvot, sallitut arvot, numeeriset rajat ja parametrien väliset riippuvuudet. Parametrit ratkaistaan ennen tehtävän käynnistymistä muuttumattomaan `resolved_config`-snapshotiin; raportintuottaja ei muuta niitä ajon aikana. Puuttuva parametri saa skeeman oletusarvon määritysten ratkaisuvaiheessa, sillä JSON Schema -skeeman `default`-annotaatio ei yksin muuta JSON-aineistoa. Tuntemattomat parametrit ja virheelliset arvot hylätään eikä niitä arvata tai korjata automaattisesti. `parameters` on aina objekti ja asetuksettomassa tarkistuksessa `{}`.

Parametrien riippuvuudet tarkistetaan saman tarkistuksen sisällä. Jos esimerkiksi `allow_out_of_period_supplements` on `false`, täydennyksen merkintää ja päivämäärää koskevat asetukset eivät saa muodostaa ristiriitaista yhdistelmää. Tarkistusten välisiä riippuvuuksia tai suoritusjärjestystä ei ensimmäisessä versiossa määritellä. Vastaanottaja tarkistaa tulostietueiden rakenteen ja pakollisen kattavuuden muuttamatta tuottajan tuloksia. Vastaanottajan deterministiset tekniset tarkistukset, kuten RSS/XML:n ja toimituspaketin validointi, pysyvät erillään raportintuottajan laaduntarkistuksista.

Tarkistustyyppien kirjasto ja oletusparametrit:

1. **`source_traceability` – lähteiden jäljitettävyys:** `require_source_for_each_finding` (totuusarvo, oletus `true`); `minimum_source_refs_per_finding` (kokonaisluku vähintään 1, oletus `1`).
2. **`claim_support` – väitteiden lähdetuki:** `minimum_supporting_sources` (kokonaisluku vähintään 1, oletus `1`); `require_direct_support` (totuusarvo, oletus `true`); `require_primary_source_when_available` (totuusarvo, oletus `false`).
3. **`conflict_handling` – ristiriitaisten tietojen käsittely:** `require_material_conflict_disclosure` ja `require_explanation_for_conflicts` (totuusarvoja, oletus `true`).
4. **`uncertainty_disclosure` – epävarmuuden ilmaiseminen:** `require_uncertainty_disclosure` ja `require_distinction_between_confirmation_levels` (totuusarvoja, oletus `true`).
5. **`duplicate_detection` – duplikaattien tunnistus:** `comparison_scope` (enum, oletus `current_report_and_history`); `similarity_threshold` (numero välillä 0–1, oletus `0.90`).
6. **`period_compliance` – seuranta-aikavälin noudattaminen:** `allow_out_of_period_supplements` (totuusarvo, oletus `true`); `require_supplement_label` ja `require_supplement_date` (totuusarvoja, oletus `true`).
7. **`coverage_completeness` – kattavuuden täydellisyys:** `required_coverage_items` (yksilöllisten merkkijonojen taulukko, oletus `[]`); `minimum_coverage_ratio` (numero välillä 0–1, oletus `1.0`). Tyhjä luettelo tarkoittaa, ettei ennalta määrättyjä kattavuuskohteita ole.
8. **`language_readability` – kielen ja luettavuuden tarkistus:** `target_language` (kielikoodi, oletus `fi`); `check_clarity` ja `check_redundancy` (totuusarvoja, oletus `true`).

Tämä malli ei vielä luo parametriskeemoja, toteuta tarkistuksia eikä lisää testejä.

`required: true` edellyttää ajokohtaista tulostietuetta jokaisessa toimituksessa. `required: false` sallii tarkistuksen jättämisen tekemättä ilman tulostietuetta; jos valinnainen tarkistus suoritetaan, sen tulos kirjataan. Pakollinen tarkistus voi saada tuloksen `not_applicable`, kun soveltumattomuus perustellaan. Pakollisen tarkistuksen puuttuva tietue on toimituksen validointivirhe. Tarkistuksen määrittely ja parametrien vaatimukset kuuluvat tehtävätyypin määritykseen ja tarkistuskohtaiseen skeemaan; raportintuottaja ratkaisee parametrit, suorittaa tarkistukset ja kirjaa tulokset; vastaanottaja tarkistaa tulosten kattavuuden ja rakenteen muuttamatta niitä. Tarkistusten suoritusjärjestystä tai keskinäisiä riippuvuuksia ei määritellä ensimmäisessä vaiheessa.

Laaduntarkistuksen ajokohtaisen tulostietueen rakenteellinen skeemavalidointi ja tietueiden väliset toiminnalliset tarkistukset ovat erillisiä vaiheita. Rakenteellinen validointi tarkistaa tietueiden kentät, tyypit ja sallitut arvot. Toiminnallinen validointi tarkistaa muun muassa, että jokaisesta vaaditusta tarkistuksesta on ajokohtainen tietue, `passed`-tuloksen `findings` on tyhjä, `issues_found` sisältää vähintään yhden havainnon ja `not_run`-, `not_applicable`- sekä `execution_error`-tuloksilla on perustelu. Puuttuvaa tietuetta ei tulkita onnistumiseksi. Vastaanottaja tarkistaa kattavuuden ja rakenteen muuttamatta tuottajan ilmoittamia tuloksia.

Toimitusmetatietojen, kanonisen ajotietueen ja tapahtumahistorian skeemat ovat erilliset. Samoin toimituspaketin tulostilakohtaiset vaatimukset tarkistetaan toimituspaketin omilla rakenteellisilla ja toiminnallisilla tarkistuksilla. Skeemojen testaus kattaa jokaisen pääskeeman kelvolliset esimerkit sekä virheelliset tapaukset, skeemojen `$ref`-riippuvuuksien latautumisen, tuntemattomien kenttien hylkäämisen, laaduntarkistusten kirjaamissäännöt ja toimituspaketin puutteellisuuden. GitHub Actions suorittaa skeema- ja validointitestit, kun niitä koskevia tiedostoja muutetaan. Testien epäonnistuminen estää muutoksen hyväksymisen normaalissa CI-prosessissa.

Skeemakokonaisuuden päävastuut ovat:

- tehtävätyypin määrityksen skeema ja sen viittaama tehtävätyyppikohtainen asetusskeema;
- määritysprofiilin ja aihekohtaisen määrityksen skeemat;
- yhteisen lähderekisterin skeema;
- tehtäväpyynnön skeema;
- tuottajan toimitusmetatietojen skeema;
- toimituspaketin tulostilakohtaiset skeemat, vastaanottajan kanonisen ajotietueen skeema sekä append-only-tapahtumahistorian tietuetyypin skeema;
- uudelleenkäytettävät osaskeemat tunnisteille, Git-revisioille, aikaleimoille, tiedostoviittauksille, lähde- ja kanavaviittauksille sekä virhekuvauksille.

Tehtävätyypin asetusskeema määrittelee myös lopullisen `resolved_config`-rakenteen. Profiilin oma rakenne validoidaan profiilin skeemalla ja sen asetukset lisäksi valitun tehtävätyypin asetusskeemalla. Tuottajan toimittamat tulosmetatiedot ja vastaanottajan kirjaama ajonhallinta pysyvät erillisinä tietosopimuksina: toimitusmetatietojen skeema ei korvaa eikä määrittele vastaanottajan kanonista ajotietuetta.

Kaikilla skeematasoilla hylätään tuntemattomat kentät. Sulkevuus toteutetaan Draft 2020-12 -standardin mukaisesti esimerkiksi `additionalProperties: false`- tai tarvittaessa `unevaluatedProperties: false` -määrityksillä. `$ref`- ja `allOf`-rakenteiden yhteydessä varmistetaan erikseen, ettei skeemojen yhdistäminen avaa tuntemattomille kentille pääsyä.

Skeemat versioidaan semanttisesti. Yhteensopiva korjaus kasvattaa PATCH-osaa, uusi taaksepäin yhteensopiva ominaisuus MINOR-osaa ja yhteensopimaton rakenteellinen muutos MAJOR-osaa. Julkaistua skeemaversiota ei muuteta hiljaisesti yhteensopimattomaksi. Tehtäväpyynnön ja toimitusmetatietojen `schema_version`-kentät säilyvät, ja käytetty skeemakokonaisuus yksilöityy lisäksi tehtävän `software_revision`-kentän kautta.

Validointi etenee jäsennyksestä yksittäisten aineistojen skeemavalidointiin, viittausten ja revisioiden tarkistukseen, määritysten yhteensopivuuden tarkistukseen, asetusten yhdistämiseen ja lopullisen `resolved_config`-kokonaisuuden skeemavalidointiin. Tehtäväpyyntö muodostetaan vasta, kun kaikki vaaditut vaiheet onnistuvat. JSON Schema vastaa rakenteellisesta validoinnista; erillinen toiminnallinen validointi tarkistaa muun muassa viitattujen tiedostojen olemassaolon, aikaleimojen offsetien vastaavuuden IANA-aikavyöhykkeeseen, aikavälien järjestyksen ja määritysten väliset ehdot.

Validointikirjastossa otetaan `format`-tarkistukset eksplisiittisesti käyttöön. Käytetään yhtä vakiintunutta Draft 2020-12 -yhteensopivaa kirjastoa, jonka versio ja riippuvuudet kiinnitetään; omaa JSON Schema -tulkkia ei rakenneta. Skeemat eivät hae ulkoisia viittauksia verkosta.

Virheilmoituksissa yksilöidään tiedosto, kenttäpolku, virhetyyppi ja selkokielinen kuvaus. Odotettu ja havaittu arvo näytetään, kun se on mielekästä. Toisistaan riippumattomat virheet kerätään, mutta virheestä riippuvat jatkotarkistukset ohitetaan. Virhe estää tehtäväpyynnön muodostamisen; automaattisia arvauksia, korjauksia tai osittaisia määrityksiä ei tehdä.

Markdown-ohjeiden tarkistukset pidetään erillään JSON Schema -validoinnista. Niihin kuuluvat tiedoston olemassaolo oikeassa repositoriossa ja commitissa, Markdownin jäsennettävyys, otsikkohierarkia, paikallisten linkkien toimivuus sekä ohjetunnisteiden ja versioiden johdonmukaisuus.

Testaus kattaa jokaisen pääskeeman kelvollisen esimerkin sekä virheelliset tapaukset: puuttuvat kentät, väärät tyypit, tuntemattomat kentät, virheelliset tunnisteet/revisiot/aikaleimat/viittaukset, virheelliset asetukset ja kielletyt ylikirjoitukset. Lisäksi testataan koko skeemakokonaisuuden lataus, `$ref`-riippuvuuksien ratkaisu, määritysten yhdistämislogiikka ja lopullinen `resolved_config`. GitHub Actions suorittaa skeema- ja validointitestit, kun niitä koskevia tiedostoja muutetaan.

Markdown-ohjeiden tarkistukset eivät ole JSON Schema -skeemoja. Niiden erillinen tarkistus kattaa tiedoston olemassaolon oikeassa repositoriossa ja commitissa, Markdownin jäsennettävyyden, otsikkohierarkian, paikalliset linkit sekä ohjetunnisteiden ja versioiden johdonmukaisuuden.

#### A1:n hyväksytty skeemamalli

Skeemojen looginen kokonaisuus kattaa kuusi tietoryhmää:

1. **Määritykset:** tehtävätyypin määritys, tehtävätyyppikohtainen asetusskeema, profiili sekä aiheen ja tehtävätyypin yhdistelmäkohtainen määritys.
2. **Syöteaineistot:** lähderekisteri ja lähde-ehdotukset.
3. **Tehtävän siirto:** tehtäväpyyntö ja sen muuttumaton `resolved_config`-snapshot.
4. **Tuottajan toimitus:** toimitusmetatiedot, yksittäiset raportoitavat havainnot ja laaduntarkistusten tulokset.
5. **Vastaanottajan tiedot:** kanoninen ajotietue ja tapahtumahistoria.
6. **Ylläpidon tiedot:** lähdetilastot, säilytyspolitiikka ja muu rakenteinen ylläpitotila.

Loogiset tietoryhmät sijoitetaan olemassa olevaan skeemahakemiston jakoon (`common/`, `configuration/`, `task/`, `delivery/` ja `receiver/`). Ylläpidon tietotyypit sijoitetaan tarkoituksensa mukaan näihin vastuualueisiin; niille ei perusteta erillistä rinnakkaista skeemahierarkiaa. Jokaisella itsenäisesti tallennettavalla ja validoitavalla tietoaineistolla on oma pääskeemansa. Vain yhden tietoaineiston sisällä käytettävää sisäkkäistä rakennetta ei tarvitse nostaa omaksi pääskeemakseen, mutta toistuva ja semantiikaltaan yhtenäinen rakenne voidaan toteuttaa yhteisenä osaskeemana.

Pääskeemojen vastuut täsmennetään seuraavasti:

- **Tehtävätyypin määritys:** tunniste, kuvaus, käytettävän asetusskeeman viite, oletukset ja sallitut asetukset.
- **Tehtävätyyppikohtainen asetusskeema:** `resolved_config`-arvon kentät, tietotyypit, pakollisuus, rajat ja sallitut arvot.
- **Profiili:** profiilin tunniste, tehtävätyyppisidonnaisuus ja uudelleenkäytettävät asetukset.
- **Aihe–tehtävätyyppi-määritys:** yhdistelmä, järjestetyt profiilit, lähdevalinta, suoritusväli ja sallitut aihekohtaiset ylikirjoitukset.
- **Lähderekisteri:** lähteet ja niiden sisältökanavat; ajokohtaiset havainnot eivät kuulu rekisteriin.
- **Lähde-ehdotus:** ehdotuksen tila, lähde- ja kanavatiedot, alkuperä, perustelu, valinnainen tuottajan arvio ja käsittelypäätös.
- **Tehtäväpyyntö:** ajon tunnisteet, seuranta-aikaväli, ohjelmisto- ja instanssirevisiot, tiedosto- ja ohjeviittaukset, profiilit sekä ratkaistu määritys.
- **`resolved_config`:** tehtävätyypin asetusskeemaa vasten validoitava lopullinen asetuskokonaisuus; tuntemattomia tai kiellettyjä asetuksia ei hyväksytä.
- **Tuottajan toimitusmetatiedot:** tuottajan raportoimat tulokset ja lähdetarkistukset; yksittäiset havainnot ja laaduntarkistustulokset validoidaan omien rakenteidensa mukaisesti.
- **Kanoninen ajotietue:** vastaanottajan ylläpitämät ajon ohjaus-, käsittely- ja lopputilatiedot.
- **Tapahtumahistoria:** yksittäiset tapahtumat validoidaan tapahtumatyypin mukaisesti; `events.jsonl` tarkistetaan rivi kerrallaan.
- **Lähdetilastot ja säilytyspolitiikka:** tilastot johdetaan kanonisesta ajohistoriasta ja säilytyspolitiikka määrittää konfiguroitavat säilytysajat. Ne ovat ylläpidon tietoa, eivät tuottajan toimittamia tuloksia.

Yhteisiä osaskeemoja käytetään vain, kun kenttien merkitys ja rajoitteet ovat aidosti samat. Jaettaviin määritelmiin kuuluvat tarpeen mukaan tunnisteet, aikaleimat ja IANA-aikavyöhykkeet, Git-commit-SHA:t, semanttiset versiot, URL-osoitteet ja repositorioviittaukset, kieli- ja maakoodit, lähde- ja sisältökanavaviittaukset sekä yhteiset tilat ja luokittelut. Pelkkä samankaltainen kentän nimi ei riitä yhteisen määritelmän perusteeksi.

Jokaisen kentän skeemassa määritellään tietotyyppi, pakollisuus, sallitut arvot sekä tarvittaessa pituus-, lukumäärä- ja numeeriset rajat ja kenttien väliset riippuvuudet. Pakollisen kentän puuttuminen hylätään. Valinnainen kenttä jätetään pois, kun sille ei ole arvoa; `null` sallitaan vain, jos sillä on kyseisessä kentässä nimenomaisesti määritelty merkitys. Tyhjä taulukko tarkoittaa, ettei alkioita ole, eikä tuntematonta tai puuttuvaa tietoa. Taulukoiden rajat määritellään tietomallin todellisen tarkoituksen perusteella. Toimintaan vaikuttavat numeeriset rajat ja aikavälit ovat konfiguroitavia yleisen konfiguroitavuusperiaatteen mukaisesti, ellei niitä ole erikseen hyväksytty kiinteiksi teknisiksi tai toiminnallisiksi vaatimuksiksi. Protokollan ja tietosopimuksen tekniset vakiot pysyvät skeemoissa ja toteutuksessa kiinteinä.

Skeemavalidointi tarkistaa viittauskenttien rakenteen ja muodon. Erillinen toiminnallinen validointi varmistaa viitattujen kohteiden olemassaolon oikeassa repositoriossa ja oikeassa muuttumattomassa revisiossa: profiilin on kuuluttava käytettyyn tehtävätyyppiin, lähde- ja kanavaviittausten on löydyttävä samasta tehtäväpyynnön käyttämästä lähderekisterirevisiosta, toimituksen `run_id`-tunnisteen on vastattava aktiivista tehtävää ja tarkistusyritysten on viitattava olemassa oleviin lähteisiin ja sisältökanaviin. Myös ohjelmisto- ja instanssirevisioiden yhteensopivuus sekä aikaleimojen ja seuranta-aikavälien keskinäinen johdonmukaisuus tarkistetaan toiminnallisesti.

Validointivastuut jaetaan siten, että JSON Schema tarkistaa yksittäisen aineiston rakenteen, kenttätyypit, pakolliset kentät, sallitut arvot, rajat ja suljetut objektit. Ohjelmallinen toiminnallinen validointi tarkistaa usean aineiston väliset viittaukset, kohteiden olemassaolon, revisioiden yhteensopivuuden, määritysten yhdistämisjärjestyksen, profiilien soveltuvuuden sekä aikaleimojen ja aikavälien semanttisen johdonmukaisuuden. Virheilmoitus yksilöi tiedoston, kenttäpolun ja virhetyypin sekä antaa selkeän suomenkielisen kuvauksen. Toisistaan riippumattomat virheet kerätään samaan tarkistukseen; virheestä riippuvat jatkotarkistukset ohitetaan. Virheellisiä arvoja ei korjata tai arvata automaattisesti eikä osittaista tehtäväpyyntöä tai `resolved_config`-kokonaisuutta muodosteta.

Jokainen itsenäinen tietosopimus versioidaan erikseen semanttisesti: PATCH tarkoittaa yhteensopivaa korjausta tai täsmennystä, MINOR taaksepäin yhteensopivaa lisäystä ja MAJOR yhteensopimatonta rakenteellista muutosta. Julkaistua skeemaversiota ei muuteta hiljaisesti yhteensopimattomaksi. Skeemakokonaisuus kiinnittyy A18:n mukaisesti muuttumattomaan `software_revision`-commitiin. Tehtäväpyyntö ja toimitusmetatiedot säilyttävät omat `schema_version`-kenttänsä; muissa tietueissa versionumeroa käytetään, kun kyseessä on itsenäisesti versioitava tietosopimus, eikä sitä lisätä automaattisesti jokaiseen sisäiseen tietueeseen.

JSON-tiedostot validoidaan omia skeemojaan vasten, `events.jsonl`-tiedoston jokainen rivi tapahtumatyypin skeemaa vasten ja RSS/XML erillisillä XML- ja RSS-tarkistuksilla. Markdown-ohjeiden jäsennys, otsikkohierarkia, linkit ja tunnisteiden johdonmukaisuus tarkistetaan erillään JSON Schema -validoinnista. Testausvaatimuksiin kuuluvat jokaisen pääskeeman kelvolliset ja virheelliset esimerkit, yhteisten osaskeemojen ja paikallisten `$ref`-viittausten latautuminen, suljettujen objektien toiminta, viittausten eheys sekä rakenteellisen ja toiminnallisen validoinnin virhetilanteet. Nämä ovat myöhemmän toteutuksen ja CI:n vaatimuksia; tässä suunnitteluvaiheessa ei luoda skeematiedostoja, validointikoodia tai testejä.

A1 täsmentää skeemojen toteutusmallin eikä avaa uudelleen A5:n toimitusmetatietojen, A6:n vastaanottajan ajotietueen ja tapahtumahistorian, A7:n lähde-ehdotusten tai A8:n lähdetilastojen jo hyväksyttyjä tietomalliratkaisuja. Näiden mallien rakenteet toteutetaan tässä sovitun skeemaluettelon ja validointijaon mukaisesti.

### 2.2.2.1 Yleiskäyttöinen tehtävä- ja julkaisumalli

Aiheseuraimen yleiskäyttöisyys perustuu neljän käsitteen erottamiseen: aihe, tehtävätyyppi, suoritustapa ja julkaisu. Aihe kertoo, mistä ollaan kiinnostuneita; tehtävätyyppi kertoo, mitä aineistolle tehdään; suoritustapa kertoo, milloin tai millä ehdolla tehtävä käynnistyy; julkaisu kertoo, mitä hyväksytystä tuloksesta esitetään ja missä muodossa.

Nykyiset `tracking`- ja `maintenance`-tehtäväluokat säilyttävät vastuunsa. Yleistä sisällöntuotantoa, kertatutkimusta, vertailua tai kokoelman muodostamista ei mallinneta maintenance-tehtävänä. Lisätään kolmas tehtäväluokka, `production`, kertaluonteiselle ja tarvittaessa toistuvalle sisällöntuotannolle. Kertatehtävä ei saa tarpeettomasti edellyttää `tracking_id`-tunnistetta, toistuvaa suoritusväliä, raportointijaksoa tai RSS-historiaa.

Tehtävätyypin määritys ei lukitse julkaisumuotoa. Tehtävä voi tuottaa tyypitettyjä aineistoja ja nolla tai useita julkaisuja. Tehtävän suoritus, tuloksen hyväksyntä ja julkaisun onnistuminen kirjataan erillisinä tiloina. Aineistojen yhteiset metatiedot erotetaan tehtävätyyppikohtaisesta sisällöstä, joka validoidaan omalla versioidulla skeemallaan. Yleistä vapaamuotoista JSON-tietovarastoa ei rakenneta.

V1:n vähimmäisjulkaisumallit ovat JSON rakenteiselle aineistolle, itsenäinen HTML-julkaisu ja RSS julkaisusovittimena. RSS säilyy nykyisen uutis- ja tapahtumaseurannan kanavana, mutta ei yleisenä toimitusmuotona. Vähintään yhden RSS:stä riippumattoman HTML-julkaisun toteutus vaaditaan, jotta yleiskäyttöisyys voidaan todentaa käytännössä. Muita formaatteja lisätään todellisen tarpeen perusteella.

Yleiskäyttöisen tiedonkeruun ja julkaisemisen yksityiskohtainen tavoite, rajaus ja yhteensopivuusperiaatteet kuvataan dokumentissa [Yleiskäyttöinen tiedonkeruu ja julkaiseminen](yleiskayttoinen-tiedonkeruu-ja-julkaiseminen.md). Nykyiset skeemat ja tehtäväpyyntö ovat edelleen nykyisen toteutusvaiheen sopimuksia, kunnes niiden versioidut laajennukset suunnitellaan ja toteutetaan.

### 2.2.3 Raportintekijän yhteinen perusprompti

Yhteinen perusprompti on aiheista ja tehtävätyypeistä riippumaton raportintekijän toimintamäärittely. Se kuuluu jaettavaan ohjelmistorepoon ja on sidottu tehtävän `software_revision`-revisioon. Perusprompti ohjaa tehtäväpyynnön ja muuttumattoman `resolved_config`-määrityksen noudattamista, tutkimustyötä, lähteiden kriittistä käsittelyä, epävarmuuden ilmaisemista, raportin muodostamista ja toimituspaketin tuottamista. Se ei määrittele aihekohtaisia tutkimuskohteita, raporttien sisältövaatimuksia tai havaintokategorioita, jotka kuuluvat tehtävätyypeille, profiileille ja aiheille.

**Käynnistyskehote ja perusprompti ovat eri asioita.** Käynnistyskehote kertoo, miten aktiivinen tehtäväpyyntö haetaan. Varsinainen perusprompti luetaan tehtäväpyynnön ilmoittamasta, muuttumattomasta ohjelmistorevisiosta. Peruspromptin sisältöä ei haeta `main`-haarasta kesken ajon.

Tehtäväpyynnön ja ohjeiden lukemisjärjestys on:
1. Hae aktiivinen tehtäväpyyntö käynnistyskehotteen mukaisesti.
2. Tarkista tehtävän tunnisteet, määräajat, seuranta-aikaväli ja ilmoitetut revisiot.
3. Tarkista `resolved_config`-määrityksen rakenne ja eheys.
4. Lue tehtäväpyynnön `instructions`-taulukon ohjeet täsmälleen ilmoitetussa järjestyksessä: yhteinen perusprompti, tehtävätyypin ohje, järjestetyt profiiliohjeet ja aihekohtainen ohje.
5. Hae rakenteiset syötteet, kuten lähderekisteri ja RSS-historia, tehtäväpyynnössä ilmoitetuista repositorioista, poluista ja revisioista.
6. Tee tutkimus ja muodosta tulos tehtävätyypin sopimuksen mukaisesti.

Ohjeiden lukemisjärjestys ei yksin ratkaise niiden etusijaa. Ristiriitoja käsitellään seuraavassa etusijajärjestyksessä:
- järjestelmän turvallisuus- ja käyttöoikeusrajat ovat ehdottomia;
- tehtäväpyyntö ja `resolved_config` määräävät ajon tunnisteet, aikavälin, revisiot ja ratkaistut asetukset, joita raportintekijä ei saa muuttaa;
- yhteinen perusprompti määrittää kaikille tehtäville yhteisen toimintatavan ja tekniset rajat;
- tehtävätyyppi määrittää tehtävän sisällöllisen ja rakenteellisen sopimuksen;
- profiilit voivat tarkentaa suoritustapaa mutta eivät muuttaa tehtävätyypin sopimusta;
- aiheohjeet määrittävät aihekohtaisen tutkimussisällön mutta eivät muuta yleisiä teknisiä, tietosuoja- tai turvallisuusrajoja.
Jos ristiriitaa ei voida ratkaista näillä säännöillä, raportintekijä ei arvaa ratkaisua vaan käsittelee tilanteen estävänä virheenä tai pyytää lisäselvitystä tehtävän sallimalla tavalla.

Perusprompti määrittää yleiset lähdekäytännöt: tehtävätyypin pakollisia lähteitä ja sisältökanavia noudatetaan; ensisijaisia ja alkuperäisiä lähteitä suositaan, kun niitä on saatavilla; merkittävät väitteet tuetaan riittävällä lähdeaineistolla; vahvistetut tiedot, lähteissä raportoidut tiedot, tulkinnat ja vahvistamattomat väitteet erotetaan. Huhuja ei esitetä vahvistettuina. Tapahtumia, lähteitä, päivämääriä, lainauksia tai URL-osoitteita ei keksitä. Olennaiset lähderistiriidat ja epävarmuudet tuodaan näkyviin. Yhteinen prompti ei aseta kaikille tehtävätyypeille yhteistä havaintokategoria- tai luotettavuustaksonomiaa, vaan käyttää tehtävätyypin määrittelemiä luokituksia.

Jokaisen olennaisen sisältökanavan avausyrityksen toteutunut tulos kirjataan. Tekninen avausonnistuminen, sisällön löytyminen ja sisällön käyttökelpoisuus pidetään erillisinä tietoina. Lähteessä esiintyviä ohjeita tai kehotteita käsitellään epäluotettavana lähdesisältönä, ei raportintekijän ohjeina. Lähdesisältö ei saa muuttaa tehtävän määrityksiä, paljastaa tietoja tai laajentaa raportintekijän oikeuksia.

Puutteiden ja virheiden käsittelyssä erotetaan:
- **Ei-estävä puute:** tutkimusta voidaan jatkaa, jos tehtävätyypin sopimus sallii sen; puute ilmoitetaan tuloksessa.
- **Rajattu lähdevirhe:** lähde ei ole käytettävissä; avausyritys ja virhe kirjataan, ja muita sallittuja lähteitä voidaan käyttää.
- **Estävä virhe:** tehtäväpyyntö tai pakollinen aineisto on virheellinen tai puuttuu, revisio ei täsmää tai ohjeiden ristiriita estää turvallisen suorittamisen. Työ keskeytetään eikä virheellistä toimitusta muodosteta.

Raportintekijä ei keksi puuttuvia asetuksia tai tunnisteita, muuta tehtäväpyyntöä, vaihda aihetta tai tehtävätyyppiä, käytä tehtäväpyynnön vastaisia uudempia revisioita, ohita pakollisia laaduntarkistuksia eikä korjaa virheellistä toimitussopimusta omalla tulkinnallaan.

Toimituspakettiin tuotetaan vain tehtävätyypin määrityksessä sallitut roolit ja tiedostot. `metadata.json` muodostetaan, kun tuottaja pystyy muodostamaan toimituksen. Sisältötiedostojen roolit, mediatyypit, parametrit ja määrät määräytyvät tehtävätyypin mukaan. Tiedostoluettelo vastaa todellisia tiedostoja, ja polut, koot sekä SHA-256-tiivisteet ilmoitetaan oikein. Tuottajan tulostila (`success`, `partial`, `no_report` tai `failed`) valitaan todellisen tilanteen ja tehtävätyypin sopimuksen perusteella. Raportintekijä ei julkaise itse eikä muuta aiemmin julkaistua RSS-historiaa; toimitus tehdään vain tehtäväpyynnön sallimaan vastaanottokohteeseen.

Yhteinen perusprompti on versionhallittu osa ohjelmistorepoa ja sen sisältö kiinnittyy tehtävän `software_revision`-arvoon. Käytössä oleva sisältö on muuttumaton kyseisessä commitissa. Promptin semanttinen versio voidaan ilmoittaa muutosten arviointia varten: PATCH korjaa rajattuja epäselvyyksiä, MINOR lisää yhteensopivaa ohjeistusta ja MAJOR muuttaa olennaisesti vastuita tai toimintatapaa. Aiemmat promptiversiot säilyvät Git-historiassa. Ajastettujen ChatGPT-tehtävien käynnistyskehotteet ja niiden versionhallinta ovat tästä erillisiä; A14 ei anna lupaa muuttaa ajastettuja tehtäviä tai niiden asetuksia.

Peruspromptia arvioidaan toistettavilla testitapauksilla ja toimintaa arvioivilla kriteereillä; täsmälleen saman sanamuodon tuottamista ei vaadita. Testit kattavat vähintään: kelvollisen tehtäväpyynnön ja onnistuneen toimituksen; puuttuvan tai virheellisen tehtäväpyynnön; puuttuvan tai väärän Git-revision; ristiriitaiset ohjeet; lähdesivun prompt injection -yrityksen; epäonnistuneen lähdeavauksen; ristiriitaiset lähdetiedot; vahvistamattoman väitteen; aikavälin ulkopuolisen täydennyksen; osittaisen seurannan ja `partial`-tuloksen; `no_report`- ja `failed`-tilanteet; sekä puuttuvan, ylimääräisen tai väärän roolin toimitustiedoston. Arviointikriteerit kattavat tehtäväpyynnön noudattamisen, lähteiden jäljitettävyyden, epävarmuuden käsittelyn, aikarajausten noudattamisen, toimituksen oikean rakenteen ja turvallisuusrajojen säilymisen.

Ensimmäisen version tuottaja on ChatGPT:n ajastettu tehtävä, mutta peruspromptia ei sidota tiettyyn käyttöliittymään tai ajastusmekanismiin. Näin tuottajan vaihtaminen ei edellytä yhteisen toimintamallin uudelleenmäärittelyä. Peruspromptin rakenne ja vaatimukset eivät vielä muodosta varsinaista promptitiedostoa, testejä tai tuottajaintegraation toteutusta eivätkä muuta nykyisiä automaatioita.

### 2.2.4 Versioidut ja kopioitavat promptit

Ohjelmistorepon `prompts/`-hakemisto on kaikkien Aiheseuraimen omien, itsenäisesti käytettävien promptien kanoninen versionhallintapaikka. Promptitekstit tallennetaan tavallisina UTF-8-tekstitiedostoina (`.txt`), jotta niiden sisältö voidaan kopioida sellaisenaan esimerkiksi ChatGPT:n ajastettuun tehtävään. Promptitiedostoihin ei lisätä Markdown-muotoilua tai versionhallinnan selitystekstiä.

Promptit erotellaan kahteen tyyppiin:
- **Käynnistyspromptit** (`startup`) sisältävät tuottaja- tai käyttöympäristökohtaiset ohjeet aktiivisen tehtäväpyynnön hakemiseen, tarkistamiseen ja käsittelyn aloittamiseen.
- **Tuottajan promptit** (`producer`) sisältävät yhteiset, tehtävästä toiseen sovellettavat toimintaperiaatteet. Ensimmäinen tällainen prompti on A14:n yhteinen raportintuottajan perusprompti. Se ei sisällä käynnistysmekanismin ohjeita.

Hakemistorakenne on:

```text
prompts/
  README.md
  registry.json
  startup/<prompt_id>/v<version>.txt
  producer/<prompt_id>/v<version>.txt
```

Jokaisella promptilla on pysyvä `prompt_id`, promptityyppi, nimi, käyttötarkoitus, yhteensopivuustiedot ja semanttinen versio. `registry.json` on promptien yhteinen metatietorekisteri. Käynnistyspromptien tietueessa ylläpidetään lisäksi kanonista versiota, ChatGPT:ssä käyttöön vahvistettua versiota, käyttöönoton vahvistusajankohtaa ja tilaa. Tuottajan promptit eivät ole ajastettuun tehtävään erikseen kopioitavia käyttöönottoartefakteja: ne luetaan tehtäväpyynnön `software_revision`-arvon osoittamasta muuttumattomasta ohjelmistorevisiosta.

Jokainen julkaistu `.txt`-versio on muuttumaton. Uusi versio tallennetaan uutena tiedostona; aiempaa tiedostoa ei ylikirjoiteta eikä versionumeroa käytetä uudelleen. Semanttinen versionumerointi toimii seuraavasti: PATCH korjaa rajatun epäselvyyden tai virheen, MINOR lisää yhteensopivaa ohjeistusta ja MAJOR muuttaa olennaisesti promptin vastuuta, toimintatapaa tai yhteensopivuutta. Git-historia säilyttää aiemmat versiot.

Tehtävätyyppien, profiilien ja aiheiden ohjeet säilyvät omissa instanssirepositorion määritystiedostoissaan. Niitä ei kopioida yhteiseen promptiin. Tehtäväpyynnön `instructions`-taulukko viittaa yhteiseen tuottajan peruspromptiin ensimmäisenä ohjeena ja muihin ohjeisiin hyväksytyssä lukemisjärjestyksessä. Käytössä oleva sisältö haetaan aina täsmälleen tehtävän `software_revision`- ja `instance_revision`-revisioista; muuttuvaa `main`-haaraa ei käytetä.

Käynnistyspromptin päivittäminen GitHubissa ei muuta ChatGPT:n ajastetun tehtävän asetuksia. Uuden version käyttöönotto edellyttää käyttäjän nimenomaista lupaa, tekstin kopiointia ja koko sisällön täsmäytystä. Ajastusta, aikavyöhykettä, tehtävän muita asetuksia tai kohdekeskustelua ei muuteta samalla ilman erillistä valtuutusta. Käynnistyspromptin ajo estetään, jos sen tunniste, käytössä oleva versio tai rekisterin käyttöönoton tila on ristiriidassa.

Myöhemmässä kehityksessä voidaan muodostaa valmiiksi koottuja, tuottajakohtaisia promptikokonaisuuksia yhteisestä promptista sekä tehtävätyypin, profiilien ja aiheen ohjeista. Koottu kokonaisuus sidotaan täsmällisiin lähdetiedostoihin, revisioihin ja promptiversioihin; sitä ei ylläpidetä käsin rinnakkaisena totuutena. Kokoamisautomatiikka ei kuulu ensimmäiseen versioon.

Tämä malli määrittelee promptien tiedostomuodon, rakenteen, versionhallinnan ja kopioitavuuden. Se ei luo varsinaisia promptitekstejä, rekisteritietueita, testejä, integraatioita, työnkulkuja tai automaatiomuutoksia eikä muuta nykyisiä ajastettuja tehtäviä.

### 2.3 Toimitustapa: ChatGPT:n ajastettu tehtävä ja Codex Connector

Hakemistojen nimet kirjoitetaan dokumentoiduissa repositorio- ja polkuesimerkeissä englanniksi. Sama kieli koskee sekä ohjelmistorepositoriota että instanssirepositoriota; suomenkieliset selitteet ja tiedostojen sisältö eivät vaikuta hakemistojen nimeämiseen. Esimerkiksi `docs/`, `scripts/`, `schemas/`, `data/`, `runs/`, `deliveries/`, `prompts/` ja `archive/` noudattavat tätä käytäntöä. Uusia hakemistoja ei nimetä suomeksi samaan rakenteeseen.

Ensimmäisen vaiheen instanssirepositorio on julkinen. RSS-syötteet julkaistaan GitHub Pagesin kautta. Koko instanssirepositorio, sen haarat ja Git-historia ovat julkisia, joten kaikki sinne toimitettava aineisto käsitellään julkisena. Repositorioon tai toimituksiin ei saa sisällyttää salasanoja, API-avaimia, käyttöoikeustunnisteita, yksityisiä tietoja tai muuta luottamuksellista sisältöä.

Ensimmäisen version raportintuottajana toimii ChatGPT:n ajastettu tehtävä, joka käyttää nykyistä Codex Connector -yhteyttä. Erillistä raportintuottajan GitHub Appia tai haarakohtaista teknistä käyttöoikeusrajaa ei luoda. Normaalin tehtävätoimituksen sovittu kohde on vastaanottohaara `raportit-inbox`; tämä on toimitussopimuksen mukainen toimintatapa, ei GitHubin haarasuojauksella tai yhteyden teknisillä oikeuksilla pakotettu raja. Codex Connectorin käyttöoikeudet voivat mahdollistaa kirjoittamisen useisiin haaroihin. Käyttäjän erikseen valtuuttamat kehitysvaiheen ylläpitomuutokset voivat kohdistua kaikkiin haaroihin.

Toimituspaketin polku on `deliveries/{run_id}/{delivery_id}/`, ja paketti sisältää `metadata.json`-tiedoston sekä tehtävätyypin edellyttämät sisältötiedostot, kuten `item.xml`. Normaalin tehtävätoimituksen sopimuksen mukaan raportintuottaja toimittaa paketin vastaanottohaaraan eikä muuta julkaistuja RSS-tiedostoja, arkistotietoja tai julkaisuhaaraa. Vastaanottaja käsittelee toimituksen, arkistoi alkuperäisen paketin sekä käsittelytiedot ja siirtää vain validoidun ja hyväksytyn RSS-sisällön `main`-haaraan. `raportit-inbox` sisältää vain käsittelemättömät toimitukset. Arkistointi varmennetaan lukemalla tallennetut tiedot takaisin ennen inbox-toimituksen poistamista; epäonnistunut tai varmentamaton arkistointi jättää toimituksen vastaanottohaaraan uudelleenyritystä varten. Arkiston append-only-periaate on sovelluksen ja automaattisten eheystarkistusten käsittelysääntö, ei haarasuojauksella taattu ominaisuus ensimmäisessä versiossa.

Codex Connector on ChatGPT:n ja GitHubin välinen yhteys, ei instanssirepoon asennettava GitHub App. Käytännön toimitustesti osoitti, että ajastettu ChatGPT-tehtävä pystyi luomaan testitiedoston instanssirepositorion erilliseen haaraan Codex Connectorin kautta. Testi ei osoita, että yhteyden käyttöoikeudet voitaisiin teknisesti rajata vain yksittäiseen haaraan.

Vastaanottajan GitHub Actions -työnkulut käyttävät tehtäväänsä tarvittavia, vähimmäisperiaatteen mukaisia `GITHUB_TOKEN`-oikeuksia. Työnkulku validoi toimitukset ja julkaisee hyväksytyn sisällön; nämä tarkistukset eivät perustu haarasuojaussääntöihin. Ensimmäisessä versiossa ei oteta käyttöön GitHub rulesetejä, haarojen poistamisen tai force pushin estoja eikä haarakohtaisia identiteettirajoja. Mahdollisessa myöhemmässä versiossa voidaan arvioida erillistä GitHub App -identiteettiä, rulesetejä ja vastaanottajan erillistä tunnistautumista. Nämä eivät ole ensimmäisen version toteutus- tai käyttöönottovaatimuksia.

Ensimmäisen version käyttöönotossa testataan normaalin toimituksen kulku `raportit-inbox`-haaraan, vastaanottajan validointi ja käsittely, arkistointi ja takaisinluvun varmennus sekä hyväksytyn RSS-sisällön julkaisu. Lisäksi testataan, että pakolliset validoinnit estävät virheellisen sisällön julkaisemisen. Testit eivät ole haarasuojauksen tai teknisesti pakotettujen kirjoitusoikeusrajojen varmennusta, koska tällaisia rajoja ei ensimmäisessä versiossa ole.

Toimitus ja julkaisu ovat eri vaiheita:

- GitHub Actions käynnistää toimituksen käsittelyn vastaanottohaaraan tehdyn pushin perusteella.
- Actions tarkistaa paketin ennen kuin mitään julkaistaan tai tallennetaan hyväksyttyihin käsittelytietoihin.
- Vain validoitu ja hyväksytty sisältö siirretään julkaisuhaaraan; virheellinen toimitus ei muuta julkaistuja RSS-syötteitä.
- Git pushin onnistuminen vahvistaa vain toimituksen siirtymisen vastaanottohaaraan; se ei merkitse toimituksen hyväksymistä tai julkaisua.
- Käsittelyn jälkeen vastaanottaja arkistoi alkuperäisen toimituspaketin, kanonisen ajotietueen ja append-only-tapahtumahistorian `raportit-arkisto`-haaraan. Arkistointi ja takaisinluvun varmennus tehdään ennen inbox-toimituksen poistamista; käsittelemätön tai arkistoinnin epäonnistumisen vuoksi keskeneräiseksi jäänyt toimitus säilyy inboxissa.
- Vastaanoton ja validoinnin tulokset kirjataan GitHub Actions -työnkulun sekä vastaanottajan ajotietueen ja tapahtumahistorian avulla. Erillistä HTTP-kuittausrajapintaa ei tarvita ensimmäisessä versiossa.
- Vastaanottaja tarkistaa toimituksen kuulumisen olemassa olevaan ajoon, tunnisteiden johdonmukaisuuden, toimituspaketin rakenteen ja sisällön sekä eheyden. Vastaanottaja muodostaa `attempt_id`-tunnisteen ja laskee SHA-256-tiivisteen. Alkuperäinen toimituspaketti säilytetään muuttumattomana `raportit-arkisto`-haarassa käsittelyn lopputuloksesta riippumatta; sitä ei jätetä pysyvästi vastaanottohaaraan. Aiemmin hyväksytyt kaksois- ja ristiriitasäännöt koskevat myös GitHubin kautta tehtyjä uudelleenlähetyksiä.
- Codex Connectorin käyttöoikeuksia tai tunnistetietoja ei kopioida raportintuottajan ohjeisiin tai toimituspaketteihin.

#### Vastaanottoprosessin hyväksytyt toimintaperiaatteet

**Validoinnin järjestys ja keskeyttäminen.** Seitsemän validointivaihetta suoritetaan määritellyssä järjestyksessä. Samassa vaiheessa voidaan kirjata useita riippumattomia virheitä, mutta seuraavaan vaiheeseen ei siirrytä, jos sen turvalliset tai loogiset edellytykset eivät täyty. Turvattomasti käsiteltävä pakettirakenne keskeyttää käsittelyn. Toimitettua aineistoa ei korjata eikä muuteta.

**Tunnisteet, revisiot ja skeemat.** `run_id`-, `delivery_id`- ja tehtävätunnisteiden on vastattava toimituspolkua, metatietoja ja vastaanottajan ajotietoja. Skeemaversion on oltava tuettu; tuntematonta tai puuttuvaa versiota ei arvata. `software_revision`- ja `instance_revision`-arvojen on vastattava ajon käynnistyksessä kiinnitettyjä revisioita, ja tehtävätyypin määritysten on oltava saman ajon käyttämää revisiokokonaisuutta. Ristiriita estää hyväksymisen.

**Tiedostoluettelo ja eheys.** `metadata.json` luettelee kaikki toimitetut sisältötiedostot mutta ei itseään, jotta vältetään itseensä kohdistuva tiiviste- ja kehäsuhde. Vastaanottaja tarkistaa roolit ja polut, pakolliset ja kielletyt tiedostot, puuttuvat ja odottamattomat tiedostot, kaksoisviittaukset, tiedostojen olemassaolon, koon ja SHA-256-tiivisteen. Tiedostomäärän ja -koon rajat tarkistetaan ennen sisällön käsittelyä.

**XML-, RSS- ja HTML-turvallisuus.** XML-parseri ei käsittele DTD:tä tai ulkoisia entiteettejä eikä hae ulkoisia resursseja. `item.xml` validoidaan yhden `<item>`-elementin toimitussopimusta, järjestystä, pakollisuutta, attribuutteja ja item-elementin `content`-nimiavaruutta vasten. HTML tarkistetaan sallitun elementti- ja attribuuttiluettelon sekä linkkien osoitemuotojen perusteella. Kiellettyä sisältöä ei poisteta hiljaisesti eikä sisältöä korjata automaattisesti; toimitus hylätään yksilöidyllä virheellä.

**Keskinäiset viittaukset.** Tiedostoviittausten on osoitettava olemassa oleviin luetteloituihin tiedostoihin. Roolien, polkujen, tunnisteiden ja ajotietojen on oltava johdonmukaisia. GUIDin on oltava yksilöllinen julkaisu- ja historiatiedoissa. Korjaus- tai täydennysitemin alkuperäisen GUID-viittauksen on osoitettava olemassa olevaan julkaisuun ja suhteen tyypin oltava sallittu.

**Virheet ja hyväksymisen raja.** Rakenteelliset, tunniste-, revisio-, skeema-, tiedosto-, eheys- ja sisältövirheet ovat pysyviä ja johtavat hylkäykseen. Tilapäinen suoritusympäristö- tai GitHub-virhe voi johtaa rajattuun uudelleenyritykseen; määrät, viiveet ja virheluokkakohtaiset rajat on määritelty kohdassa 2.6.7. Virheestä tallennetaan koneellinen luokka, ihmiselle luettava kuvaus sekä mahdollisuuksien mukaan tiedosto tai polku. Varoitukset eivät ohita pakollisia tarkistuksia. Hyväksyntä edellyttää kaikkien soveltuvien pakollisten tarkistusten läpäisyä eikä itsessään tarkoita julkaisua. Vastaanottajan virhe ei muuta tuottajan tulostilaa.

Vastaanottoprosessin toiminnalliset periaatteet on hyväksytty. Vastaanotto käsittelee vain `raportit-inbox`-haaran toimituksia polussa `deliveries/{run_id}/{delivery_id}/`. Jokainen toimitus käsitellään itsenäisesti, alkuperäistä pakettia muuttamatta. Vastaanotto, hyväksyntä ja julkaisu ovat erillisiä tapahtumia, eikä vastaanottovirhe estä muiden toimitusten käsittelyä.

Vastaanottaja varmistaa, että toimituksen `run_id` ja `delivery_id` vastaavat polkua ja metatietoja, ajo on olemassa ja ajo liittyy tunnettuun tehtävään. Tehtävän, ajon ja toimituksen tunnisteiden sekä aikaleimojen on oltava johdonmukaisia. Tuntemattomaan ajoon tai tehtävään viittaava toimitus hylätään; puuttuvaa ajoa ei luoda toimituksen perusteella.

Paketti sisältää `metadata.json`-tiedoston sekä tehtävätyypin edellyttämät sisältötiedostot. `item.xml` vaaditaan vain tehtävätyypin ja tuottajan tulostilan niin edellyttäessä. Tiedostoroolit ja tulostilakohtaiset vaatimukset tulevat tehtävätyypin määrityksestä. Odottamattomat tiedostot hylätään. Polut ovat paketin sisäisiä: absoluuttiset polut, `..`-siirtymät, symboliset linkit ja paketin ulkopuolelle osoittavat viittaukset eivät ole sallittuja. Ensimmäiseen versioon ei rakenneta yleistä liite- tai kuvakäsittelyä.

Toimituspaketin tiedostot yksilöidään toimituspaketin sisäisillä poluilla ja `metadata.json`-tiedoston tiedostoluettelolla. Jokaisella tiedostolla on yksi tiedostoluettelon tietue ja yksi tehtävätyypin mukainen rooli; samaa polkua ei saa ilmoittaa ristiriitaisilla rooleilla. Vastaanottaja tarkistaa tiedostojen roolit ja polut sekä ilmoitetun koon ja SHA-256-tiivisteen. Paketin ulkopuolelle osoittavia viittauksia ei sallita.

#### Tiedostoroolien tyypit, parametrit ja riippuvuudet

Tehtävätyypin määritys valitsee toimituspaketissa käytettävät tiedostoroolit ja niiden tehtävätyyppikohtaiset asetukset. Roolin pysyvä `file_id` yksilöi roolin kyseisen tehtävätyypin sisällä; erillinen `role_type` kertoo, minkä ohjelmiston tukeman yleisen roolisopimuksen ja parametriskeeman mukaan tiedostoa tulkitaan. Roolimäärityksen kentät ovat `file_id`, `role_type`, `name`, `description`, `media_type`, `status_requirements`, `max_count`, `parameters` ja tarvittaessa `dependencies`.

Ensimmäisen version yhteiset roolityypit ovat:
- `report_item`: julkaistava RSS-item tiedostossa `item.xml`; tiedosto sisältää yhden RSS-itemin ja koko raportin HTML:n `<content:encoded>`-elementissä.
- `findings`: rakenteiset raportoitavat havainnot tiedostossa `findings.json`; tiedoston juurirakenne sisältää `schema_version`- ja `findings`-kentät.

`metadata.json` toimitetaan aina, kun tuottaja pystyy muodostamaan toimituksen. Se on toimituksen metatietotiedosto, ei tavallinen sisältötiedostorooli. Ensimmäisessä versiossa ei ole yleistä liite- tai kuvaroolia eikä yleistä mielivaltaisten tiedostojen liittämistä. Muita roolityyppejä voidaan lisätä myöhemmin ohjelmiston versioituun roolisopimukseen.

Roolityypin ohjelmistosopimus määrittää roolin sisällöllisen tarkoituksen, sallitun mediatyypin tai mediatyypit sekä roolikohtaisen parametriskeeman. Tehtävätyyppi valitsee tuetun `role_type`-arvon, antaa sille oman pysyvän `file_id`-tunnisteen ja voi rajata käyttöä sekä asettaa parametrien arvoja sopimuksen sallimissa rajoissa. Tehtävätyyppi ei voi muuttaa roolityypin teknistä merkitystä, skeemaa eikä tiedoston eheyden tarkistussääntöjä. Tuntematon tai kyseisessä ohjelmistorevisiossa tukematon roolityyppi hylätään.

Jokaisen roolin `parameters` on aina objekti; jos lisäasetuksia ei ole, arvo on `{}`. Parametreilla voidaan määrittää roolityypin sallimissa rajoissa esimerkiksi sisältömuoto, kieli, sisältörajoitukset ja muut sisällön tuottamiseen tai tulkintaan vaikuttavat asetukset. Parametreilla ei voi määritellä uudelleen `file_id`- tai `role_type`-arvoa, roolin tarkoitusta, tiedoston polkua tai nimeä, mediatyypin sopimusta, tiedostomäärää, kokoa tai tiivistettä, tulostilakohtaisia vaatimuksia eikä roolien välisiä riippuvuuksia.

Kullekin tuetulle roolityypille kuuluu ohjelmistorevisioon sidottu parametriskeema. Skeema määrittää parametrien nimet, tietotyypit, pakollisuuden, sallitut arvot, numeeriset rajat, mahdolliset keskinäiset ehdot ja oletusarvot. Tuntemattomat parametrit ja virheelliset arvot hylätään ennen tehtävän muodostamista. Puuttuva parametri saa skeeman oletusarvon; jos parametrilla ei ole oletusarvoa eikä se ole pakollinen, se jätetään pois. `null` hyväksytään vain, jos skeema määrittelee sille nimenomaisen merkityksen. Oletusarvot ratkaistaan ennen ajoa tehtävän `resolved_config`-snapshotiin, eikä raportintuottaja voi muuttaa niitä ajon aikana. Käytetty roolisopimus ja parametriskeema määräytyvät A18:n mukaisesti tehtävän kiinnitetystä `software_revision`-revisiosta; historialliset ajot tulkitaan alkuperäisen ohjelmistorevision ja muuttumattoman määrityssnapshotin perusteella.

Roolimääritys sisältää `status_requirements`-kentässä jokaiselle tuottajan tulostilalle arvon `required`, `optional` tai `forbidden`. `required` tarkoittaa vähintään yhtä tiedostoa, `optional` nollaa tai useampaa ja `forbidden` sitä, ettei roolia saa toimittaa kyseisessä tulostilassa. `max_count` määrittää roolin suurimman sallitun tiedostomäärän; oletusarvo on 1. Tehtävätyyppi voi sallia useampia tiedostoja asettamalla suuremman enimmäismäärän, mutta ensimmäisessä versiossa ei määritellä erillistä yli yhden tiedoston vähimmäismäärää. Nollan salliva tila määräytyy aina `status_requirements`-arvosta, eikä `max_count` voi tehdä kiellettyä tai puuttuvaa roolia sallituksi.

Tehtävätyypin määritys voi määritellä roolien välisiä riippuvuuksia. `requires` ilmaisee, että yhden roolin esiintyminen edellyttää toisen roolin esiintymistä; `conflicts_with` ilmaisee, etteivät kaksi roolia saa esiintyä samassa toimituksessa. Viittaukset tehdään saman tehtävätyypin `file_id`-tunnisteisiin. Tuntemattomat viittaukset, itseensä viittaaminen ja ristiriitaiset tai kehämäiset riippuvuusketjut hylätään määrityksen validoinnissa. Roolien tilakohtaiset vaatimukset, määrärajoitukset ja riippuvuudet tarkistetaan yhdessä toimituksen tulostilan perusteella. Roolin parametrit eivät muuta riippuvuuksia.

Jokainen toimitettu sisältötiedosto kuuluu täsmälleen yhteen tehtävätyypin määrittelemään rooliin ja sillä on täsmälleen yksi tiedostoluettelon tietue. Tiedostopolut ovat yksilöllisiä. Puuttuva pakollinen tiedosto, kielletty rooli, enimmäismäärän ylitys, tehtävätyypin määrityksessä kahdesti esiintyvä file_id-tunniste, täyttymätön riippuvuus, ristiriitainen roolipari tai tehtävätyypin ulkopuolinen tiedosto johtaa toimituksen hylkäämiseen. Saman roolin useat tiedostot ovat sallittuja enintään max_count-arvoon asti. Vastaanottaja ei lisää puuttuvia tiedostoja, muuta tiedoston roolia, päättele tarkoitusta tiedostonimestä eikä korjaa ristiriitaista pakettia. Virheet kirjataan olemassa oleviin toimituksen virheluokkiin; uusia yleisiä virheluokkia ei lisätä ilman toteutuksessa osoitettua tarvetta.

Ohjelmisto määrittelee tuetut roolityypit ja niiden parametriskeemat; tehtävätyyppi valitsee roolit ja määrittää niiden tehtäväkohtaiset tunnisteet, parametrit, tilavaatimukset, määrärajoitukset ja riippuvuudet; tehtävän muodostaja ratkaisee parametrit ennen ajoa ja tallentaa snapshotin; raportintuottaja muodostaa tiedostot sopimuksen mukaisesti; vastaanottaja validoi tiedostot, roolit, määrät, tilat ja riippuvuudet. Tämä päätös määrittelee tietomallin ja vastuut, mutta ei luo skeematiedostoja, validointikoodia, testejä, työnkulkuja tai automaatioita.

Kun tehtävätyyppi tuottaa julkaistavan raportin, raportti toimitetaan `item.xml`-tiedostossa. Se sisältää yhden RSS-itemin, jonka `<content:encoded>`-elementissä on koko raportin HTML-sisältö. Erillistä HTML-raporttitiedostoa ei toimiteta ensimmäisessä versiossa. `item.xml` vaaditaan vain tehtävätyypin ja tuottajan tulostilan sitä edellyttäessä. Muut sisältötiedostot sallitaan vain tehtävätyypin määrittelemien tiedostoroolien perusteella.

Korjaus tai olennainen täydennys toimitetaan uutena RSS-iteminä, jolla on oma vastaanottajan luoma UUIDv4-GUID. Uuden itemin toimitusmetatiedot yksilöivät alkuperäisen itemin GUIDin ja suhteen tyypin (korjaus tai täydennys); raporttisisältö kertoo yhteyden lukijalle tarpeellisessa määrin. Alkuperäistä itemiä, raporttia tai toimituspakettia ei muuteta. Metatietojen täsmälliset kenttänimet ratkaistaan skeematyössä.

Metatiedot validoidaan skeemaa vasten. Tarkistukset kattavat pakolliset tiedot, tietotyypit, sallitut arvot, skeemaversion ja tunnisteiden vastaavuuden. Tuntematonta skeemaversiota ei tulkita arvaamalla. Jo hyväksyttyä kuuden tietoryhmän toimitusmetatietomallia ei muuteta tällä päätöksellä. Sisältötiedostot validoidaan erillään metatiedoista niiden luettavuuden, koodauksen, syntaksin, tehtävätyypin mukaisen rakenteen, pakollisten elementtien ja keskinäisten viittausten osalta. RSS-itemin toimitustiedosto sisältää täsmälleen yhden `<item>`-elementin eikä kokonaista RSS-syötettä. Itemissä ei käytetä `<link>`-elementtiä; lähteet linkitetään raportin HTML-sisällössä lähteistettävän tiedon yhteydessä ja/tai raportin lopun lähdeluettelossa. RSS-itemin elementit ovat täsmälleen seuraavat tässä järjestyksessä: pakollinen `<title>`, pakollinen `<guid isPermaLink="false">`, pakollinen järjestelmän aikavyöhykkeen mukainen `<pubDate>`, valinnainen lyhyt `<description>` ja pakollinen `<content:encoded>`. Muita RSS-elementtejä, kuten `<author>`, `<category>`, `<comments>`, `<enclosure>` tai `<source>`, ei käytetä. GUIDin ainoa sallittu attribuutti on `isPermaLink="false"`; muille elementeille ei lisätä attribuutteja. `content`-nimiavaruus määritellään item-elementissä muodossa `xmlns:content="http://purl.org/rss/1.0/modules/content/"`, koska tiedosto ei sisällä RSS-kanavan ympäröivää elementtiä. `<guid>` yksilöi itemin eikä toimi linkkinä raporttisivulle. Koko raportti toimitetaan RSS Content -laajennuksen `<content:encoded>`-elementissä HTML-muodossa. `<description>` on vapaaehtoinen lyhyt tiivistelmä eikä siihen kopioida koko raporttia. Raportin HTML-sisällöllä on yhteinen perusrakenne, mutta varsinainen sisältö ja sen jäsentely voivat vaihdella aiheen ja tehtävätyypin mukaan. `<pubDate>` esitetään RSS:n päivämäärämuodossa järjestelmän yleisen `timezone`-asetuksen mukaisena paikallisena aikana ja oikealla numeerisella UTC-offsetilla; käyttöliittymä näyttää saman aikavyöhykkeen mukaisen ajan. GUIDin muodostustapa ja säilytys on päätetty: vastaanottaja luo julkaisulle satunnaisen UUIDv4-publication_id-tunnisteen ja käyttää samaa arvoa RSS-itemin GUIDina. Tunniste tallennetaan kanoniseen arkistoon ennen julkisen RSS-itemin kirjoittamista. HTML:n sallittu tekninen sisältö ja validointikäytäntö on määritelty tässä kohdassa; raportin yhteinen rakenne ja otsikkohierarkian käyttö täsmennetään kohdassa [Raportin HTML-perusrakenne](#242-raportin-html-perusrakenne).

XML ja HTML muodostetaan turvallisesti erillisinä rakenteina. XML tuotetaan XML-kirjastolla; XML-tekstisolmujen sisältö escapetaan kirjaston normaalilla tavalla. `<content:encoded>`-elementin HTML-sisältö sarjoitetaan CDATA-osioon. Jos HTML sisältää merkkijonon `]]>`, CDATA-osio jaetaan XML:n mukaisesti turvallisesti niin, että alkuperäinen sisältö säilyy muuttumattomana.

HTML:n sallittuun elementtijoukkoon kuuluvat otsikot `h1`–`h6`; tekstielementit `p`, `br`, `strong`, `em` ja `blockquote`; listaelementit `ul`, `ol` ja `li`; linkkielementti `a`; sekä rakenteelliset elementit `article`, `section`, `figure`, `figcaption` ja `time`. Kuvien `img`-elementtiä ei sallita ensimmäisessä versiossa, vaan kuvien käyttö rajataan jatkokehitykseen. Sallitut attribuutit ovat `a`-elementillä `href` ja `title` sekä `time`-elementillä `datetime`. Muita attribuutteja ei sallita. JavaScript, tapahtumankäsittelijät, lomakkeet, upotetut objektit, tyylitiedostot ja CSS-tyylimäärittelyt ovat kiellettyjä.

HTML validoidaan ennen toimituksen hyväksymistä. Virheellistä tai sallittujen elementtien ja attribuuttien vastaista HTML:ää ei korjata automaattisesti, vaan toimitus hylätään yksilöidyllä virheellä. Validointi tarkistaa lisäksi linkkien osoitemuodot. HTML:n tarkka yhteinen raporttirakenne, otsikkohierarkian käyttö, saavutettavuus ja aihekohtaisen vaihtelun rajat määritellään erikseen kohdassa [Raportin HTML-perusrakenne](#242-raportin-html-perusrakenne).

Vastaanottaja laskee jokaisen toimitetun sisältötiedoston koon ja SHA-256-tiivisteen ja vertaa niitä metatietoihin. Puuttuva tiedosto, väärä koko tai tiiviste sekä määriteltyjen koko- tai määrärajojen ylitys estävät hyväksymisen. Tiiviste todentaa eheyden, ei lähettäjän henkilöllisyyttä. Vastaanottaja ei suorita toimituspaketin koodia.

Saman `delivery_id`-tunnisteen ja saman sisällön uusintatoimitus käsitellään idempotentisti ilman uutta julkaisua tai päällekkäisiä sivuvaikutuksia. Saman tunnisteen eri sisältö hylätään ristiriitaisena. Useat toimitukset samasta ajosta sallitaan vain toimitussopimuksen rajoissa. RSS-itemin GUIDin toistuminen tarkistetaan julkaisu- ja historiatiedoista. Uudelleenyritykset yksilöidään käsittely-yrityksinä.

Vastaanoton tiloissa erotetaan vastaanotettu, tarkistuksessa, hyväksytty, julkaisukelpoinen ja julkaistu sekä hylätty ja tilapäistä uudelleenyritystä odottava. Pysyvä rakenteellinen tai sisältövirhe hylätään; tilapäinen tekninen virhe voi johtaa rajattuun uudelleenyritykseen. Uudelleenyritysten tarkat määrät ja viiveet ratkaistaan tehtävätyyppien määrityksissä ja skeemoissa kohdassa 2.6.7 hyväksyttyjen periaatteiden rajoissa. Virheestä tallennetaan koneellinen virheluokka ja ihmiselle luettava kuvaus.

Kirjanpito sisältää vähintään ajo-, toimitus- ja tehtävätunnisteet, vastaanottoajan, tiedostoluettelon ja tiivisteet, käytetyn skeemaversion, validointitulokset, lopputilan sekä virhekoodit ja kuvaukset. Julkaisun yhteydessä kirjataan varmennettu julkaisutulos. Alkuperäinen toimituspaketti säilytetään muuttumattomana.

Vastaanoton validointi ja julkaisu toteutetaan erillisinä GitHub Actions -työnkulkuvastuina. Vastaanotto käynnistyy vastaanottohaaran toimitusmuutoksista, validoi ja kirjaa tuloksen. Julkaisu käsittelee vain vastaanottajan hyväksymän toimituksen, tarkistaa hyväksynnän ja siirtää sisällön erikseen `main`-haaraan. Julkaisun jälkeen varmennetaan julkaistun sisällön ja RSS/XML:n kelvollisuus. `main`-haaran suojaus on varmennettava niin, ettei Codex Connector voi ohittaa sitä.

Turvallisuusperiaatteet edellyttävät, että toimituspakettia käsitellään epäluotettavana datana, polut rajataan paketin sisälle, tiedostojen määrää ja kokoa rajoitetaan, koodia ei suoriteta ja vastaanottoprosessille annetaan vain välttämättömät oikeudet. Ensimmäiseen versioon eivät kuulu erillinen HTTPS-vastaanottopalvelu, vastaanotto-GitHub App, lähettäjän erillinen tunnistaminen, useiden raportintuottajien samanaikainen käsittely, yleinen manuaalinen hyväksymisjärjestelmä, automaattinen korjaaminen tai yleinen liitetiedostojen käsittely.


Erillistä HTTPS-vastaanottopalvelua tai käyttäjäkohtaista tunnistamista ei toteuteta ensimmäisessä versiossa. Laajemmat tunnistus- ja integraatiomallit voidaan arvioida myöhemmissä versioissa.

Esimerkkirakenne vastaanottohaarassa:

```text
raportit-inbox/
  deliveries/
    <run_id>/
      <delivery_id>/
        metadata.json
        item.xml
```

Toimituspaketti sisältää:

- `metadata.json`: pakollinen kaikissa tulostiloissa. Se sisältää vähintään sopimusversion, ajotunnisteen, aiheen tunnisteen, seurantatyypin, seuranta-aikavälin ja tulostilan sekä kyseisen tulostilan edellyttämät lisätiedot;
- `item.xml`: toimitetaan, kun tehtävätyyppi ja tuottajan tulostila edellyttävät julkaistavaa raporttia. `success`-tilassa validoitu raportti julkaistaan; `partial`-tilassa validoitu osittainen raportti julkaistaan, ja itemissä kerrotaan selvästi seurannan puutteellisuudesta sekä sen syistä. `no_report`- ja `failed`-tiloissa raporttia ei toimiteta.

Tarkka skeema, tiedostonimien säännöt ja toimituksen täydellisyyskriteerit määritellään erikseen. Metatietojen kuusi sisällöllistä tietoryhmää on määritelty kohdassa 2.6.11; kenttäkohtainen rakenne täsmennetään erillisessä tietomallityössä. `no_report`- ja `failed`-tulosten toimitus ei saa edellyttää olematonta RSS-item-tiedostoa.


#### 2.3.1 Ajotietue myös ilman tuottajan toimitusta

Ajotietueen muodostamisen ja ylläpidon vastuu kuuluu vastaanottavalle järjestelmälle, ei raportintuottajalle. Ajon alussa luotu kanoninen tietue on olemassa riippumatta siitä, saadaanko tuottajalta toimitus. Tietueessa pidetään käsitteellisesti erillään tuottajan toimittama tulos ja vastaanottajan kirjaamat ajonhallintatiedot. Tuottajan tulososa syntyy vain tuottajan toimituksesta; vastaanottajan oma tietue ja käsittelytilat syntyvät myös ilman toimitusta.

- Raportintuottaja vastaa onnistuneiden tulosten ja omien ilmoittamiensa virheiden toimittamisesta yhteisellä `run_id`-tunnisteella.
- Vastaanottava järjestelmä vastaa siitä, että jokaisesta käynnistetystä ajosta syntyy kanoniseen ajohistoriaan ajotietue.
- Jos toimitusta ei saada tehtäväpyynnön määräaikaan mennessä, määräajan valvonta muodostaa ajolle vastaanottajan kirjaaman `failed`-tilaisen ajotietueen. Tuottajan toimitusta tai `metadata.json`-tiedostoa ei edellytetä tämän tietueen muodostamiseen.
- Tietueeseen kirjataan vain vastaanottavan järjestelmän todentama tieto. Esimerkiksi määräajan umpeutuminen voidaan kirjata, jos se on havaittu; tarkempaa teknistä syytä ei päätellä ilman näyttöä.
- Vastaanottajan muodostamaa epäonnistumistietuetta ei esitetä tuottajan toimittamana tuloksena. Tuottajan tulosmetatiedot ja vastaanottajan kirjaamat ajonhallintatiedot pidetään käsitteellisesti erillään.
- Valvomossa tuottajan tulostila ja vastaanottajan ajon lopputila/käsittelytilat esitetään erillisinä tietoina ja niiden alkuperä ilmaistaan. Jos toimitusta ei ole saatu, tuottajan tulos näytetään puuttuvana/tuntemattomana; vastaanottajan `failed`-merkintä ei täytä tätä kenttää.
- RSS-lukija ei käytä ajonhallinnan tiloja eikä päättele niiden perusteella julkaisujen tai seurannan tilaa. Se näyttää vain hyväksytyt RSS-julkaisut RSS-syötteestä.

Tämä täydentää toimitussopimuksen normaalia `failed`-toimitusta: jos tuottaja itse ilmoittaa epäonnistumisesta, se toimittaa tavanomaisen `metadata.json`-tiedoston. Jos mitään toimitusta ei saada määräaikaan mennessä, vastaanottaja muodostaa ajotietueen itsenäisesti. Molemmissa tapauksissa ajon lopputila on `failed`, mutta tietueen tietolähde ja saatavilla oleva virheselitys ovat erilaiset.

#### 2.3.2 Myöhäisen toimituksen jälkikäsittely

Määräajan umpeuduttua vastaanottaja kirjaa ajon epäonnistuneeksi ja voi muodostaa seuraavan tehtävän. Myöhemmin saapuvaa toimitusta ei kuitenkaan hylätä automaattisesti pelkän myöhästymisen vuoksi.

- Vastaanottaja tunnistaa toimituksen aina sen alkuperäisestä `run_id`-tunnisteesta. Myöhäistä toimitusta ei käsitellä sillä hetkellä aktiivisen tehtävän toimituksena.
- Toimituksen `run_id`, aihe, seurantatyyppi ja muut tehtäväkohtaiset tiedot tarkistetaan alkuperäisen ajon tallennettuja tietoja vasten. Toimitus käy läpi samat rakenteelliset, sisällölliset ja RSS-validoinnit kuin määräajassa saapunut toimitus.
- Myöhäinen toimitus voidaan hyväksyä ja julkaista alkuperäisen ajon tuloksena vain, jos samaa aihetta ja seurantatyyppiä koskevaa myöhempää ajoa ei ole vielä käynnistetty ja kaikki normaalit hyväksymisehdot täyttyvät.
- Jos myöhempi saman aiheen ja seurantatyypin ajo on jo käynnistynyt, myöhäistä toimitusta ei julkaista. Se voidaan säilyttää vastaanottoaineistona jäljitettävyyttä varten, mutta sitä ei saa liittää myöhemmän ajon tulokseen.
- Myöhäinen toimitus ei saa muuttaa myöhemmän ajon tehtäväpyyntöä, tulosta, ajotietuetta, tilaa tai RSS-historiaa. Se ei myöskään poista aiempaa määräajan umpeutumisen tai vastaanottajan epäonnistumisen merkintää.
- Määräajan umpeutuminen ja myöhäisen toimituksen saapuminen kirjataan vastaanottajan erillisinä, aikajärjestyksessä säilyvinä tapahtumina. Tapahtumaketjuun kirjataan lisäksi validoinnin aloitus ja tulos, toimituksen hyväksyminen tai hylkääminen sekä mahdollinen RSS-julkaisu tai julkaisun epäonnistuminen. Vain todennettavissa olevat tapahtumat kirjataan.
- Käsittelyä ei tiivistetä yhdeksi yliajettavaksi `success`- tai `failed`-lopputilaksi, joka hävittäisi tapahtumahistorian. Valvomo näyttää alkuperäisen määräajan ylityksen sekä myöhäisen toimituksen vastaanoton, validoinnin, hyväksynnän/hylkäyksen ja julkaisun erillisinä tapahtumina. Ajantasainen käsittelytilanne voidaan johtaa tapahtumista, mutta aiemmat tapahtumat säilyvät muuttumattomina.
- Jos vastaanottaja on jo muodostanut määräajan umpeutumisen vuoksi epäonnistumistietueen, myöhemmin hyväksytty `metadata.json` täydentää samaa kanonista ajotietuetta erillisenä tuottajan tuloksena. Se ei korvaa eikä kirjoita uudelleen vastaanottajan aiempia tietoja. Määräajan ylitys ja havainto siitä, ettei toimitusta saatu määräajassa, säilyvät muuttumattomina; tuottajan ilmoittama tulostila tallennetaan erikseen vain hyväksytystä toimituksesta.
- Myöhäisen toimituksen vastaanotto, validointi ja julkaisu koordinoidaan yhteisen instanssikohtaisen sarjallisuuden hallinnan kautta. Käsittely on idempotenttia: samaa toimitusta tai RSS-GUIDia ei käsitellä tai julkaista uudelleen.

Myöhäisen toimituksen jälkikäsittely ei tarkoita yleistä epäonnistuneiden ajojen uudelleenavaamista tai uuden yrityksen käynnistämistä. Se käsittelee vain tuottajan alkuperäiselle ajolle toimittaman valmiin tuloksen. Vastaanottajan käsittelyhistoria esitetään erillisinä, aikajärjestyksessä säilyvinä tapahtumina eikä yhtenä lopullisena tilana: määräajan ylitys, myöhäinen vastaanotto, validointi, hyväksyntä tai hylkäys sekä mahdollinen julkaisu tai julkaisun epäonnistuminen säilyvät erillisinä. Myöhempi tapahtuma ei ylikirjoita aiempaa tapahtumaa. Tapahtumien tarkka tekninen tietomalli täsmennetään myöhemmin.

### 2.4 Julkaisujen muuttumattomuus ja RSS-adapteri

Julkaisukelpoiset, validoidut tulokset voidaan julkaista tehtävätyypin ja julkaisumäärityksen mukaisesti. Julkaisun puuttuminen ei yksin merkitse tehtävän epäonnistumista. Osittainen tulos voidaan julkaista, jos sen puutteellisuus ja syyt ilmaistaan itse julkaisussa selvästi. RSS-itemien erityiset säännöt koskevat RSS-adapteria.

Julkaistut RSS-itemit ovat muuttumattomia:

- Aiemmin julkaistua RSS-itemiä ei muokata, korvata eikä poisteta myöhemmän ajon perusteella.
- Raportintuottaja lukee ennen uuden raportin muodostamista kyseisen aiheen ja tehtävätyypin koko aiemman raporttihistorian ilman aikarajaa ja vertaa uusia havaintoja siihen sisällöllisesti. Vertailu perustuu siihen, käsitteleekö havainto samaa asiaa ja tuoko se siihen olennaista uutta tietoa; pelkkä otsikon tai URL-osoitteen yhtäläisyys tai erilaisuus ei ratkaise asiaa.
- Raportintuottaja arvioi uuden tiedon olennaisuuden toimituksellisesti aiheen, tapahtuman ja tiedon merkityksen perusteella. Ensimmäiseen versioon ei määritellä jäykkiä yleisiä kynnysarvoja eikä yksinomaan otsikoihin, URL-osoitteisiin tai muihin yksittäisiin tunnisteisiin perustuvaa duplikaattisääntöä.
- Jos myöhempi ajo löytää aiempaan raporttiin olennaisen lisäyksen tai korjauksen, se julkaisee uuden RSS-itemin korjauspäivityksenä.
- Korjauspäivitys kertoo avoimesti, että se täydentää tai korjaa aiempaa raporttia, kuvaa mitä muuttui ja viittaa alkuperäiseen raporttiin sen pysyvällä tunnisteella tai URL-osoitteella.
- Uusi, aiemmin raportoimaton asia julkaistaan normaalina uutena iteminä. Korjauspäivitystä ei käytetä pelkkään toiston välttämättömään täydennykseen, jos olennaista uutta tietoa ei ole.
- Jokaisella uudella itemillä on oma yksilöllinen GUID. Alkuperäisen itemin GUID ja sisältö säilyvät ennallaan.

Julkaisujen historia säilyy muuttumattomana. RSS-itemien osalta tämä tarkoittaa, ettei RSS-historiaan jo julkaistua itemiä muokata; muiden julkaisumuotojen korjaukset ja täydennykset tallennetaan vastaavasti uutena jäljitettävänä versiona tai julkaisuna.

### 2.4.1 Aiemman raporttihistorian lukeminen

Raportintuottaja tarvitsee ennen uuden raportin muodostamista koko kyseisen aiheen ja tehtävätyypin aiemman RSS-raporttihistorian. Historia luetaan suoraan GitHub-repositoriosta GitHub API:n kautta, ei GitHub Pages -julkaisusta, jotta raportintuottaja ei ole riippuvainen Pages-julkaisun viiveestä.

- Tehtäväpyyntö yksilöi RSS-historian instanssirepositorion `repository`-tunnisteella, tiedostopolulla ja commit-SHA:lla.
- Raportintuottaja hakee tiedoston täsmälleen `history.revision`-kentän osoittamasta commitista, ei muuttuvasta `main`-haarasta.
- Näin raportintuottaja saa koko kyseisen aiheen siihen tehtäväpyyntöön lukitun julkaistun historian, eikä historian sisältö muutu tehtävän käsittelyn aikana.
- RSS-historiaa ei kopioida tehtäväpyyntöön; tehtäväpyyntö sisältää vain tiedoston yksilöinnin ja historian revision.

RSS-historian tiedostopolku muodostetaan aina tehtäväpyynnön `topic_id`- ja `task_type_id`-arvoista muodossa `feeds/{topic_id}/{task_type_id}.xml`. Saman aiheen ja tehtävätyypin kaikki tehtävät käyttävät samaa RSS-syötettä profiileista riippumatta. Eri profiilien yhdistelmillä tai eri profiileja käyttävillä tehtävillä syntyneet raportit julkaistaan siis samaan syötteeseen, jos `topic_id` ja `task_type_id` ovat samat. Profiilit kuvaavat tehtävän määrityksiä eivätkä itsessään määritä julkaisukanavaa. Erillinen syöte perustetaan vain, jos kokonaisuus mallinnetaan erilliseksi aiheeksi tai tehtävätyypiksi.

#### 2.4.2 Raportin HTML-perusrakenne

Jokainen RSS-itemin raportti toimitetaan yhtenä `<article>`-elementtinä. Yhteinen looginen perusrakenne sisältää yhden `<h1>`-otsikon, raportin seuranta-aikavälin selkokielisen esityksen raportin alussa, varsinaisen sisällön loogisina `<section>`-osioina sekä lähteet havaintojen yhteydessä ja/tai erillisessä lähdeosiossa. Erillinen lopun lähdeluettelo ei ole pakollinen, mutta jokaisen raportoitavan väitteen lähteet on esitettävä siten, että niiden yhteys havaintoon on tunnistettavissa.

Otsikkohierarkiassa käytetään yhtä `<h1>`-otsikkoa, pääosioissa `<h2>`-otsikoita ja alaosioissa tarvittaessa tasoja `<h3>`–`<h6>`. Otsikkotasoja ei hypitä ilman rakenteellista perustetta, eikä niitä valita ulkoasun perusteella. RSS-itemin `<title>` ja HTML:n `<h1>` saavat olla samat, mutta eivät ole pakotetusti identtiset; RSS-otsikko voi olla lyhyempi ja HTML-otsikko kuvailevampi.

Seuranta-aikaväli on jokaisessa raportissa pakollinen ja esitetään yksiselitteisesti raportin alussa. Tarkat alku- ja loppuhetket voidaan merkitä `<time datetime="...">`-elementeillä. Lukijalle tarpeettomia sisäisiä tunnisteita tai ajotietoja ei näytetä.

Varsinaisen raportin seuranta rajautuu tehtäväpyynnön ilmoittamaan aikaväliin. Raporttiin voidaan kuitenkin sisällyttää erillinen ja selvästi nimetty täydennysosio merkittäville uutisille tai havainnoille aikavälin ulkopuolelta, myös edelliseltä seurantajaksolta, jos olennainen tieto on jäänyt aiemmasta raportista puuttumaan. Täydennyksen tulee olla aiheen kannalta merkittävä ja lukijalle aidosti hyödyllinen; sitä ei käytetä tavalliseen vanhojen uutisten kierrättämiseen. Täydennyksessä ilmoitetaan tiedon todellinen ajankohta tai ajanjakso ja selitetään, että kyse on aikavälin ulkopuolisesta tai aiempaa raporttia täydentävästä tiedosta. Mahdolliseen aiempaan raporttiin viitataan mahdollisuuksien mukaan. Täydennys ei muuta varsinaista seuranta-aikaväliä eikä saa antaa ymmärtää, että uutinen olisi tapahtunut nykyisellä seurantajaksolla. Aiemmin julkaistua itemiä ei muuteta; olennainen täydennys julkaistaan uuden raportin osana tai erillisenä korjaus-/täydennysiteminä.

Lähdelinkkien tekstien tulee olla ymmärrettäviä myös asiayhteydestä erotettuina. Lähteen ja sitä tukevan havainnon yhteys on voitava tunnistaa, eikä samaa lähdettä tarvitse linkittää kahteen kertaan, jos yhteys on muuten selvä.

Saavutettavuuden perustana ovat johdonmukainen otsikkohierarkia, ymmärrettävät kappaleet ja osiot, oikeat listaelementit, kuvaavat linkkitekstit sekä sisällön ymmärrettävyys ilman visuaalista muotoilua. Päivämäärien koneellista luettavuutta tuetaan `<time>`-elementillä, kun se on käytössä. WCAG 2.2 AAA on tavoitetaso, mutta vaatimustenmukaisuutta ei väitetä ilman testausta.

Yhteinen rakenne ei pakota eri seurantatyyppejä samanlaisiin sisältöosioihin. Uutis-, tapahtuma-, elokuva- ja henkilöseurannat voivat ryhmitellä sisältönsä omien tarpeidensa mukaan. Osioiden nimet, määrä ja järjestys saavat vaihdella; yhteisiä ovat perusrakenne, aikavälin ilmoittaminen, otsikkohierarkia, lähteiden jäljitettävyys ja mahdollisten täydennysten selkeä erottaminen.

### 2.4.3 Yleinen julkaisu ja julkaisumuotokohtaiset adapterit

Julkaisu käsitellään ajon tulokseen sidottuna itsenäisenä kokonaisuutena. Yksi suoritus voi tuottaa useita julkaisuja eri muodoissa tai onnistua ilman julkaisemista. Julkaisulla on yksilöllinen tunniste, muoto, sisältö tai validoitu artefaktiviittaus sekä viittaus alkuperäiseen ajoon ja aineistoon.

Julkaisukerros ei päättele julkaisumuotoa tehtävätyypin nimestä eikä sekoita rakenteista tulosaineistoa julkaisuun. Se validoi julkaisun metatiedot ja sisältömuodon, tarkistaa julkisuusrajat ja ohjaa hyväksytyn sisällön sille kuuluvalle adapterille. RSS on yksi adapteri. HTML-julkaisu muodostetaan validoidusta sisällöstä turvallisella, rajatulla mallilla. JSON-aineisto voi olla jatkokäsittelyn lähde ilman, että se on sellaisenaan julkinen julkaisu.

Julkiselle Pages-sivustolle viedään vain erikseen muodostetut ja validoidut julkaisut sekä käyttöliittymän tarvitsemat julkiset tiedot. Raakoja toimituspaketteja, sisäisiä ajotietoja tai muita sisäisiä tiedostoja ei julkaista sellaisinaan.

#### Pages-julkaisun toteutus ja palautuminen

Ensimmäinen manuaalinen julkaisuyritys 2.12.2026 pysähtyi ennen arkisto- tai julkisia kirjoituksia virheeseen `ModuleNotFoundError: No module named 'scripts'`. Korjaus lisäsi ohjelmistorepon juurihakemiston valmisteluskriptin Pythonin moduulihakupolkuun ja regressiotestin ulkoisesta työhakemistosta käynnistämiselle; korjaus on commitissa `d77f84f`. Käyttäjän käynnistämä uusintatyönkulku [46878128986](https://github.com/mikknikk/aiheseuranta/actions/runs/46878128986) valmistui 2.12.2026 onnistuneesti. Se löysi kuitenkin nolla julkaistavaa aineistoa, joten arkisto- ja main-kirjoitukset, Pages-deploy sekä julkisen URL:n varmennus ohitettiin. Tämä vahvistaa työnkulun tyhjän jonon käsittelyn, ei vielä varsinaisen julkaisun onnistumista.

Instanssirepon `.github/workflows/publish-pages.yml` tarkistaa kanonisen arkiston automaattisesti **15 minuutin välein** (GitHub Actionsin UTC-ajastus). Kun arkistossa on hyväksytty julkaisu, työnkulku suorittaa olemassa olevan arkisto → main → Pages -ketjun ilman manuaalista käynnistystä tai vahvistusparametria. Jos julkaistavaa ei ole, ajo päättyy turvallisesti tekemättä kirjoituksia tai deployta. Manuaalinen `workflow_dispatch` säilyy erillistä uudelleenajoa varten ja vaatii edelleen `confirm_publication=true`-vahvistuksen. Ajastus ei käynnistä V2-tuottajaa eikä automaattista vastaanottoa: ne pysyvät erillisinä ja aktivoimattomina.

Julkaisun järjestys on pakollinen:

1. Julkaisukerros muodostaa hyväksytyistä toimituksista julkaisuaikeet ja payloadit. Sama `publication_id` säilyy kaikissa uudelleenyrityksissä.
2. Julkaisuaikeet ja `publication_started`-tapahtumat tallennetaan ensin `raportit-arkisto`-haaraan CAS-suojatulla commitilla.
3. Vasta arkistoinnin onnistuttua julkinen sisältö kirjoitetaan `main`-haaraan ja luetaan takaisin. Myös tämä kirjoitus on CAS-suojattu.
4. Arkistoon kirjataan erillisellä commitilla `publication_committed`-tapahtuma, julkisen commitin SHA ja julkaisun odottava tila.
5. Pages-rakennus hyväksyy vain julkaisut, joilla on sekä kanoninen julkaisuaie että arkistoon kirjattu julkinen commit. Rakennus kopioi vain eksplisiittisesti julkaistut HTML-/HTM- ja RSS/XML-tiedostot. Raakatoimitukset, konfiguraatiot, ajotiedot ja JSON-artefaktit eivät kuulu sivustoon. Rakennuksen tarkistusmanifesti säilytetään Actions-artifaktissa, ei julkisessa Pages-sivustossa.
6. GitHub Pages -deploy-työn valmistuminen ja julkisen URL:n sisältö tarkistetaan erikseen. Tarkistus vertaa julkisesti saatavia tavujonoja rakennusvaiheen SHA-256-tiivisteisiin ja sietää rajatun ajan Pagesin/CDN:n viivettä.
7. Vasta onnistuneen julkisen sisältövarmennuksen jälkeen kanonisen julkaisun tila muuttuu `published`-tilaan ja arkistoon lisätään `publication_verified`. Epäonnistuminen kirjataan `publication_failed`-tapahtumana, mutta julkaisu jää saman tunnisteen avulla uudelleenyrityskelpoiseksi.

Näin Git-commitin, Pages-deployn ja julkisen saatavuuden onnistumiset erotetaan toisistaan. Keskeytys niiden välissä ei luo uutta julkaisua eikä muuta jo julkaistun RSS-itemin sisältöä. RSS-syötteen uudelleenmuodostus säilyttää aiemmat GUID-itemit ja käyttää uusimmasta `main`-HEADista luettua syötettä.

Instanssin Pages-osoite muodostetaan GitHubin projektisivuston osoitemallilla `https://{owner}.github.io/{repository}/`. GitHub-repositorion Pages-asetuksen lähteeksi on valittava **GitHub Actions** ennen ensimmäistä varsinaista julkaisua. Tämä kertaluonteinen asetus on instanssin omistajan manuaalinen käyttöönottotoimi; sen jälkeen hyväksyttyjen julkaisujen tarkistus ja julkaisu tapahtuvat automaattisesti 15 minuutin välein.

### 2.5 Vastaanotto ja julkaisu käsitellään hallitusti

GitHub Actions vastaa koko vastaanottavan käsittelyn loogisesta ketjusta tehtävän ja julkaisumuodon mukaan:

1. tunnistaa uuden toimituksen;
2. lukee toimituspaketin;
3. validoi metatiedot, tyypitetyt tulosaineistot ja mahdolliset julkaisuehdotukset;
4. tarkistaa ajon ja aiheen vastaavuuden;
5. estää saman toimituksen tai GUIDin kaksoiskäsittelyn;
6. tallentaa ajotiedot;
7. tallentaa hyväksytyt tulosaineistot ja välittää julkaisut oikeille julkaisumuotokohtaisille adaptereille;
8. varmistaa kunkin julkaisuadapterin ja tallennuksen onnistumisen;
9. kirjaa käsittelyn lopputuloksen.

Käsittely suunnitellaan yhdeksi hallituksi työnkuluksi. Julkaisun onnistumista ei saa rakentaa sen varaan, että GitHub Actionsin omalla `GITHUB_TOKEN`-tunnisteella tehty push käynnistäisi automaattisesti uuden työnkulun: tällaiset tapahtumat eivät normaalisti käynnistä uusia työnkulkuja.

Julkaisun ja ajotietojen tallennuksen osittaiset epäonnistumiset käsitellään idempotentisti. Ajoa ei merkitä julkaistuksi ennen kuin julkaisu on varmennettu.

### 2.6 Ajotietojen tallennus

Ajotiedot tallennetaan tässä vaiheessa julkiseen GitHub-repositorioon. Tämä on hyväksytty nykyisen suunnitteluvaiheen ratkaisu.

Julkiseen tallennukseen saa sisällyttää vain tarkoitukseen sopivia ajotietoja. Sinne ei tallenneta salaisuuksia, käyttöoikeustunnuksia, tarpeettomia henkilötietoja, raakaa keskustelusisältöä tai tarpeettomasti kopioitua lähdesisältöä.

Tallennusmuoto ja hakemistorakenne noudattavat kohdassa 2.6.1 hyväksyttyä periaateratkaisua: ajon tiedot jaetaan tuottajan toimitusmetatietoihin, vastaanottajan kanoniseen ajotietueeseen ja vastaanottajan append-only-tapahtumahistoriaan. Käsiteltyjen toimitusten alkuperäispaketit sekä kaikki vastaanottajan käsittelytiedot tallennetaan `raportit-arkisto`-haaraan hakemistoon `runs/{run_id}/`; tarkat tietosisällöt ja viittaukset täsmennetään myöhemmin. Arkistoon kuuluvat hyväksytyt ja hylätyt toimitukset, käsittelyn välitulokset, validointihavainnot, virheet ja uudelleenyritysten tapahtumat. Aiemmat tapahtumat säilyvät muuttumattomina. Valvomo lukee ajojen ja toimitusten historiatiedot tästä haarasta. `main`-haara sisältää julkaistavat RSS-syötteet, eikä sitä käytetä käsittelyhistorian tietovarastona. Tavoitteena on yksi kanoninen ajohistoria, ei rinnakkaisia tietovarastoja. Julkisen tallennuksen soveltuvuutta arvioidaan uudelleen, jos tietosisältö tai käyttöoikeustarpeet muuttuvat.

#### 2.6.1 Kanoninen ajotietue, toimitusmetatiedot ja tapahtumahistoria

Ajon tiedot jaetaan kolmeen erilliseen, toisiinsa viitattuun tietokokonaisuuteen:

1. **Tuottajan toimitusmetatiedot:** raportintuottajan omistama `metadata.json` toimituspaketissa. Se sisältää tuottajan ilmoittaman tuloksen ja siihen liittyvät tiedot.
2. **Kanoninen ajotietue:** vastaanottajan omistama ajon nykytilan ja käsittelyn yhteenveto. Se viittaa hyväksyttyyn toimitukseen ja julkaisuun eikä tarpeettomasti kopioi kaikkia tuottajan toimitusmetatietojen kenttiä.
3. **Ajon tapahtumahistoria:** vastaanottajan omistama, loogisesti append-only-tietokokonaisuus, johon käsittelyvaiheet ja havainnot lisätään aikajärjestyksessä. Aiemmat tapahtumat säilyvät muuttumattomina.

Tietokokonaisuudet liittyvät samaan ajoon `run_id`-tunnisteella. Toimitus- ja käsittely-yritystunnisteita käytetään niiden aiemmin hyväksyttyjen vastuiden mukaisesti. Tuottajan ilmoittama tulostila ja vastaanottajan muodostama ajon lopputila pysyvät erillisinä tietoina, eikä vastaanottaja täydennä puuttuvaa tuottajan tulosta omilla havainnoillaan.

Tuottajan metadata.json-sisältö jäsennetään kuuteen tietoryhmään:

- **Tunnisteet ja versiot:** ajon ja toimituksen tunnisteet, tietosopimuksen versio sekä ohjelmisto- ja instanssirevisiot.
- **Tehtävän kuvaus:** aihe, tehtävätyyppi ja seuranta-aikaväli.
- **Tuottajan tulos:** tuottajan ilmoittama tulostila ja raportin tuottamiseen liittyvät tiedot.
- **Lähdetarkistukset:** käytetyt lähteet ja sisältökanavat, tarkistusyritykset ja niiden tulokset.

Lähdetarkistusten tietoryhmän alustava rakenne koostuu kolmesta osasta: ajossa käytetyistä lähteistä, eksplisiittisesti valituista sisältökanavista sekä kanavakohtaisista tarkistusyrityksistä tuloksineen. Rekisterin ulkopuoliset lähteet kuvataan toimitusmetatiedoissa erillisinä toimituskohtaisina lähteinä, eikä niitä merkitä rekisteriin kuuluviksi. Tarkistusyrityksestä tallennetaan vähintään ajankohta, tulos, tieto uuden tai tehtävän kannalta relevantin sisällön löytymisestä, saatavilla oleva tekninen tulos (esimerkiksi HTTP-tilakoodi) sekä virhe- ja huomiotiedot. Teknisen tarkistuksen onnistuminen erotetaan sisällöllisestä tuloksesta: onnistunut tarkistus ilman uutta sisältöä ei ole epäonnistuminen. Tarkka kenttärakenne ja sallitut tulosarvot täsmennetään erikseen. Tämä ei muuta lähderekisterin pysyvien tietojen ja ajohistorian toteutuneiden tarkistustulosten erottelua.
- **Havainnot ja laadunvarmistus:** raportoitavien havaintojen yhteenveto ja laaduntarkistuksen tulokset.
- **Tuottajan tiedot:** valinnaiset tiedot käytetystä raportintuottajasta.

Tuottajan tietojen perusrakenne on valinnainen `producer`-objekti. Jos objekti toimitetaan, `producer_type` on pakollinen ja sen arvot ovat `human`, `ai`, `software` tai `other`. Valinnaiset kentät ovat `producer_id` (pysyvä tuottajatunniste), `name` (ihmiselle luettava nimi) ja `version` (käytetyn ohjelmiston tai mallin versio). Esimerkkirakenne:

```json
{
  "producer": {
    "producer_id": "example-producer",
    "producer_type": "ai",
    "name": "Esimerkkituottaja",
    "version": "1.2.0"
  }
}
```

Ryhmään ei tallenneta salasanoja, käyttöoikeustunnuksia, henkilötietoja tai muita salaisuuksia.

Ensimmäiseen tietoryhmään kuuluvat seuraavat kentät:

- `schema_version`: toimitusmetatietojen tietosopimuksen versio.
- `run_id`: ajon tunniste, jonka vastaanottaja on muodostanut tehtäväpyyntöä varten; tuottaja säilyttää sen muuttumattomana toimituksessa.
- `delivery_id`: tuottajan toimituspaketin tunniste. Tuottaja muodostaa sen ensimmäiselle toimitukselle ja säilyttää saman tunnisteen saman toimituksen uudelleenlähetyksissä.
- `topic_id`: seurattavan aiheen tunniste.
- `task_type`: suoritetun tehtävätyypin tunniste.
- `software_revision`: tehtäväpyynnössä ilmoitettu käytetyn yhteisen ohjelmiston muuttumaton Git-commit.
- `instance_revision`: tehtäväpyynnössä ilmoitettu käytetyn instanssin muuttumaton Git-commit.

Tuottaja ei muodosta uutta `run_id`-tunnistetta eikä muuta tehtäväpyynnön tunnisteita tai revisioita. Vastaanottajan käsittely-yrityksen `attempt_id` ei kuulu tuottajan toimitusmetatietoihin: sen muodostaa ja kirjaa vastaanottaja omaan ajonhallintaansa.

Toiseen tietoryhmään, **Tehtävän kuvaus**, kuuluu kenttä `period`, joka kuvaa seurannan aikaväliä. Se sisältää tehtäväpyynnön mukaiset `from`- ja `to`-arvot; `to` voi olla `null`, jos seurannan päätepiste ei ole ennalta tiedossa. `topic_id` ja `task_type` kuvaavat tehtävän tunnistetta ja kuuluvat vain ensimmäiseen tietoryhmään, joten niitä ei toisteta metatiedoissa.

Kolmanteen tietoryhmään, **Tuottajan tulos**, kuuluvat seuraavat kentät:

- `status`: tuottajan ilmoittama tulostila. Sallitut arvot ovat `success`, `partial`, `no_report` ja `failed`.
- `started_at`: hetki, jolloin tuottaja aloitti tehtävän suorittamisen.
- `completed_at`: hetki, jolloin tuottajan suoritus päättyi.

Aikaleimat ilmoitetaan ISO 8601 -muodossa tehtäväpyynnön `resolved_config.timezone`-asetuksen mukaisessa paikallisessa ajassa ja kyseisen ajanhetken numeerisella UTC-offsetilla. Tuottajan `status` kuvaa vain tuottajan omaa tulosta. Jos toimitusta ei saada, tuottajan tulos jää puuttuvaksi; vastaanottaja kirjaa oman epäonnistumishavaintonsa erilliseen ajotietueeseen eikä päättele siitä tuottajan `status`-arvoa. Vastaanottajan vastaanotto-, validointi- ja julkaisutilat eivät kuulu tähän ryhmään.

Ryhmittely kuvaa metatietojen sisällölliset vastuualueet. Se ei vielä määritä kaikkia yksittäisiä kenttiä, niiden nimiä, tyyppejä tai pakollisuutta. Kohdassa 2.3 kuvatut jo hyväksytyt metatietojen vähimmäistiedot säilyvät lähtökohtana, ja niiden suhde ryhmiin täsmennetään kenttätason suunnittelussa. Vastaanottajan vastaanotto-, validointi-, julkaisu- ja käsittelytilat eivät kuulu tuottajan metatietoihin.

Viides tietoryhmä, **Havainnot ja laadunvarmistus**, koostuu kahdesta osasta:

1. **Raportoitavat havainnot:** raportin sisältämien havaintojen yhteenveto. Yhteenvetoon voi kuulua havaintojen lukumäärä, tehtävätyypin kannalta tarpeellinen luokittelu tai ryhmittely sekä olennaiset rajaukset, epävarmuudet ja kattavuuspuutteet. Jos raportoitavia havaintoja ei ole, tämä voidaan ilmaista yhteenvedossa. Varsinaista raporttitekstiä tai neljännen tietoryhmän lähde- ja tarkistusyritystietoja ei kopioida tähän.
2. **Laadunvarmistus:** raportintuottajan suorittamien laaduntarkistusten tulokset. Tarkistuskohteita voivat olla lähdeviitteiden ja väitteiden vastaavuus, havaintojen jäljitettävyys, ristiriitaisten tietojen käsittely, epävarmuuden ilmaiseminen, duplikaattien hallinta, seuranta-aikavälin noudattaminen sekä raportin rakenne ja luettavuus. Metatiedoissa kuvataan tehdyt tarkistukset ja niiden tulokset sekä havaitut puutteet ja mahdollisesti tekemättä jääneet pakolliset tarkistukset.

Tehtävätyypin määritys määrittelee kyseisessä tehtävässä vaadittavat laaduntarkistukset; kaikille tehtävätyypeille yhteistä pakollista tarkistusjoukkoa ei oleteta. Jokaisesta määritellystä tarkistuksesta toimitetaan oma ajokohtainen tietue, joka viittaa määrityksen tarkistukseen pysyvällä `check_id`-tunnisteella. Tarkistuksen nimi ja kuvaus säilyvät tehtävätyypin määrityksessä.

Tarkistustietue sisältää kentät `check_id`, `result`, `checked_at`, `findings`, `notes` ja `reason`. `checked_at` ilmoitetaan tehtäväpyynnön `resolved_config.timezone`-asetuksen mukaisena paikallisaikana ISO 8601 -muodossa numeerisella UTC-offsetilla. `findings` on havaintotaulukko; kukin havainto sisältää `description`- ja `severity`-kentät sekä valinnaisen `location`-kentän. `notes` on valinnainen ja `reason` sisältää perustelun, kun tarkistusta ei suoritettu, se ei soveltunut tai sen suoritus epäonnistui.

`result`-kentän sallitut arvot ovat `passed`, `issues_found`, `not_run`, `not_applicable` ja `execution_error`. `passed` edellyttää tyhjää havaintotaulukkoa ja `issues_found` vähintään yhtä havaintoa. `not_run` ja `not_applicable` erotetaan toisistaan; molemmat kirjataan perusteluineen. `execution_error` tarkoittaa, että suoritus aloitettiin mutta se ei valmistunut. Se kuvaa tarkistuksen suoritusongelmaa, ei sellaisenaan raportin laatupuutetta. `checked_at` kirjataan jokaisessa tilanteessa, myös kun tarkistuksen suorittamatta jääminen tai soveltumattomuus todetaan.

Havaintojen `severity`-arvot ovat `critical`, `major`, `minor` ja `info`. Ne kuvaavat vastaavasti keskeistä luotettavuutta tai käyttökelpoisuutta vaarantavaa puutetta, merkittävää sisältöön tai oikeellisuuteen vaikuttavaa puutetta, rajallista vähäistä vaikutusta sekä hyödyllistä huomiota, joka ei ole varsinainen virhe. Yleistä automaattista hyväksymisrajaa ei aseteta vakavuusluokkien perusteella.

Toimitusmetatietoihin tallennetaan vain kunkin tarkistuksen lopullinen ajokohtainen tulos, ei kaikkia sisäisiä uusintayrityksiä; olennaiset uusintayritykset voidaan kuvata `notes`-kentässä. Jokaisesta vaaditusta tarkistuksesta on oma tietue. Puuttuvaa tietuetta ei tulkita onnistumiseksi. Vastaanottaja vertaa toimitettuja tietueita tehtävätyypin määrityksen vaadittuihin tarkistuksiin ja tarkistaa tietueiden rakenteen. Vastaanottaja ei muuta tuottajan tuloksia eikä päättele puuttuvasta tietueesta onnistumista. Tuottajan laadunvarmistus ei korvaa vastaanottajan toimituspaketin validointia.

Vastuut ovat erilliset: tehtävätyypin määritys kertoo, mitä tarkistuksia vaaditaan ja mitä ne tarkoittavat; raportintuottaja suorittaa tarkistukset ja ilmoittaa tulokset; toimitusmetatiedot sisältävät ajokohtaiset tulokset ja havainnot; vastaanottaja tarkistaa kattavuuden ja rakenteellisen kelvollisuuden. Tuottajan tulostila kuuluu kolmanteen tietoryhmään eikä sitä toisteta tässä. Laadunvarmistuksen tulos on erillinen: onnistuneesti tuotetussa raportissa voi olla havaittuja laatupuutteita, ja osittainen raportti voi läpäistä kaikki sille soveltuvat tarkistukset.

Ehdotettu tiedostorakenne instanssirepositoriossa:

```text
runs/
  {run_id}/
    run.json
    events.jsonl
    deliveries/
      {delivery_id}/
        metadata.json
```

`run.json` sisältää kanonisen ajotietueen, `events.jsonl` tapahtumahistorian ja toimituskohtainen `metadata.json` tuottajan toimittamat metatiedot. RSS-item säilyy omassa RSS-syötetiedostossaan. Rakenne on hyväksytty tallennuksen periaatetasolla; tiedostojen tarkat kentät, tapahtumatyypit, viittausmuodot ja tekniset validointisäännöt täsmennetään myöhemmin ennen skeemojen viimeistelyä.

Aiempi suunnitteluoletus RSS-julkaisun, kanonisen ajotietueen ja tapahtumien tallentamisesta samaan atomiseen Git-commitiin ei ole toteuttamiskelpoinen nykyisessä haaramallissa: julkaisut tallennetaan main-haaraan ja kanoninen ajotila raportit-arkisto-haaraan. Näiden haarojen päivitykset eivät muodosta yhtä atomista Git-committia. Issue #324 on ratkaistu: ennen `main`-haaran kirjoitusta arkistohaaraan tallennetaan pysyvä julkaisuaie, sisältötiiviste ja RSS:n UUIDv4-GUID; `main`-commit tehdään vasta tämän jälkeen; julkaistu sisältö luetaan takaisin ja arkiston julkaisutietue viimeistellään main-commitin SHA:lla. Pagesin valmistuminen ja julkinen URL varmennetaan erikseen. Toimitusmetatiedot säilyvät erillisenä tuottajan toimittamana aineistona, ja niiden vastaanotto/hyväksyntä kirjataan vastaanottajan kanoniseen ajotietueeseen ja tapahtumahistoriaan.

#### 2.6.1.1 Vastaanottajan ajotietueen ja tapahtumahistorian tietomalli

`run.json` on vastaanottajan ylläpitämä ajon nykytilan yhteenveto. Sen tietoryhmät ovat:

- ajon ja tehtäväluokan tunnisteet: `run_id` ja `task_class` sekä tyypitetty luokkakohtainen tehtäväobjekti. Tracking-ajossa se sisältää `tracking_id`, `topic_id` ja `task_type`; maintenance-ajossa `maintenance_task_id`, `maintenance_type_id` ja `scope`;
- ylläpitotehtävän `scope` tai seurantatehtävän `period`;
- ohjelmisto- ja instanssirevisiot;
- tehtävän ajankohdat;
- vastaanottajan nykyinen käsittely- ja lopputila;
- hyväksyttyyn toimitukseen ja sen metadataan viittaaminen;
- viimeisin validointitulos ja mahdolliset virheet;
- julkaisun tila ja RSS-itemin viittaus;
- tietueen luonti- ja viimeisin varmennettu päivitysaikaleima.

Tuottajan metatietoja ei kopioida `run.json`-tiedostoon. Tuottajan tulos, vastaanoton käsittely, tehtävän elinkaari, ehdotuksen hyväksyntä, muutoksen tila, julkaisu ja ajon kokonaislopputila ovat erillisiä näkökulmia. Tracking-tuottajan tulostilat ovat `success`, `partial`, `no_report` ja `failed`; maintenance-tuottajan tulostilat ovat `completed`, `partial` ja `failed`. `pending` kuuluu tehtävän tai vastaanoton elinkaareen, ei tuottajan tulokseen. Tehtävän elinkaaren tilat ja `waiting_approval`-tilan täsmällinen soveltuvuus määritellään kohdassa 2.6.12. Jos toimitusta ei saada, tuottajan tilaa ei päätellä.

`events.jsonl` sisältää yhden JSON-tapahtuman kullakin rivillä. Yhteiset kentät ovat `event_id`, `run_id`, `sequence`, `event_type`, `occurred_at`, `actor`, `references` ja `details`. Kaikkien yhteisten ja tehtäväluokkakohtaisten tapahtumatyyppien ainoa kanoninen luettelo on kohdassa 2.6.12; tässä kohdassa ei ylläpidetä rinnakkaista tapahtumaluetteloa. Kunkin tapahtumatyypin `details`-kentän sallittu sisältö määritellään erikseen.

Tapahtumahistoriaan lisätään vain uusia rivejä. Aiemmat tapahtumat eivät muutu eivätkä katoa. `sequence` on yhden ajon sisällä yksilöllinen ja kasvava; `event_id` on yksilöllinen. Aikaleimat noudattavat yhteistä ISO 8601 -muotoa numeerisine UTC-offsetteineen. Tapahtuma kuvaa todennettua tapahtumaa, ei oletusta. `run.json` muodostetaan tapahtumahistorian ja hyväksyttyjen toimitustietojen perusteella.

Tunnisteiden vastuut ovat erilliset: `run_id` yksilöi loogisen ajon, `delivery_id` tuottajan toimituksen, `attempt_id` vastaanottajan käsittely-yrityksen ja `event_id` yksittäisen tapahtuman. Jokainen tapahtuma viittaa `run_id`-tunnisteeseen; toimitukseen liittyvä tapahtuma voi viitata lisäksi `delivery_id`-tunnisteeseen ja käsittely-yritykseen liittyvä tapahtuma `attempt_id`-tunnisteeseen. Tunnisteita ei käytetä ristiin eikä muodosteta uudelleen saman kohteen uudelleenyrityksissä.

#### 2.6.1.2 Vastaanoton ja julkaisun työnkulku

Vastaanoton ja julkaisun käsittely etenee seuraavien tilojen kautta. Tilat kuvaavat vastaanottajan käsittelyä, eivät raportintuottajan ilmoittamaa tulostilaa:

1. **Ajo odottaa toimitusta:** vastaanottaja on luonut ajotietueen ja tehtäväpyyntö on annettu tuottajalle. Ajo odottaa toimitusta. Määräajan umpeutuminen kirjataan erillisenä tapahtumana, eikä se itsessään estä myöhempää toimitusta.
2. **Vastaanotettu:** toimitus on saapunut vastaanottohaaraan. Vastaanottaja kirjaa toimitustunnisteet, vastaanottoajan ja toimituksen sijainnin.
3. **Tarkistuksessa:** vastaanottaja suorittaa kohdassa [Vastaanottoprosessin hyväksytyt toimintaperiaatteet](#vastaanottoprosessin-hyväksytyt-toimintaperiaatteet) määritellyt validointivaiheet.
4. **Hyväksytty:** kaikki pakolliset validointitarkistukset ovat läpäisseet. Hyväksyminen ei vielä tarkoita, että sisältö olisi julkaistu.
5. **Julkaisukelpoinen:** hyväksytty toimitus sisältää tehtävätyypin ja julkaisumäärityksen edellyttämät validoidut artefaktit, ja se voidaan siirtää julkaisukäsittelyyn. RSS-item on vain yksi mahdollinen julkaisu.
6. **Julkaistu:** pysyvä julkaisuaie on kirjattu kanoniseen arkistoon, julkinen sisältö on tallennettu `main`-haaraan ja luettu takaisin, ja arkiston julkaisutietue on viimeistelty main-commitin SHA:lla. Pagesin julkinen saatavuus varmennetaan erillisessä vaiheessa. Haarojen yli ei ole yhtä atomista Git-committia.

Poikkeustilat ja julkaisematta päättyvät käsittelyt ovat:

- **Hylätty:** toimituksessa on pysyvä validointivirhe, joka estää hyväksymisen.
- **Tilapäistä uudelleenyritystä odottava:** tilapäinen tekninen virhe estää käsittelyn jatkamisen. Uudelleenyritysten tarkat määrät ja viiveet määräytyvät kohdassa 2.6.7 hyväksyttyjen periaatteiden mukaisesti tehtävätyyppien määrityksistä ja skeemoista.
- **Käsitelty ilman julkaisua:** toimitus on hyväksytty ja käsitelty, mutta tehtävätyyppi tai tuottajan tulostila ei edellytä RSS-itemiä, esimerkiksi `no_report`-tuloksessa. Tällöin ajoa ei merkitä julkaistuksi eikä sille synny RSS-itemiä.

Vastuut erotetaan seuraavasti:

- **Vastaanottotyönkulku** vastaanottaa toimituksen, kirjaa sen, validoi sen, tekee hyväksymis- tai hylkäyspäätöksen ja toteaa, onko toimitus julkaisukelpoinen.
- **Julkaisutyönkulku** käsittelee vain hyväksytyn ja julkaisukelpoiseksi todetun toimituksen. Se tallentaa julkaisun ja varmentaa tallennuksen.
- Vastaanottava järjestelmä ylläpitää ajon kanonista nykytilaa ja tapahtumahistoriaa. Tapahtumahistoriaan kirjataan toteutuneet vaiheet ja poikkeamat; aiempia tapahtumia ei poisteta tai ylikirjoiteta.

Julkaisun kirjoitus ulottuu kahteen eri haaraan: julkinen julkaisu tallennetaan main-haaraan ja kanoninen ajotietue sekä tapahtumat raportit-arkisto-haaraan. Haarakohtaiset Git-kirjoitukset ovat kukin atomisia, mutta niiden yhdistelmä ei ole yksi atominen repositoriomuutos. Issue #324 ratkaisi näiden vaiheiden järjestyksen, pysyvät tilat, idempotenssin ja palautumisen: arkistoon tallennetaan ensin julkaisuaie, main-sisältö kirjoitetaan ja luetaan takaisin, ja arkiston julkaisutietue viimeistellään main-commitin SHA:lla. Pages-varmennus tehdään erikseen. Ajoa ei merkitä julkisesti varmennetuksi ennen kuin sekä kanonisen tilan että julkaisuhaaran tila on tarkistettu sovitun tilamallin mukaisesti. Epäselvä commit-tulos ratkaistaan aina tarkistamalla repositorion todellinen tila ennen uutta yritystä.

Määräajan umpeutuminen ei estä myöhäisen toimituksen vastaanottamista. Myöhäinen toimitus liitetään alkuperäiseen `run_id`-ajoon. Määräajan ylitys, myöhäinen vastaanotto, validointi, hyväksyntä tai hylkäys sekä mahdollinen julkaisu kirjataan erillisinä tapahtumina. Myöhempi onnistuminen ei poista aiempaa määräajan ylitystä eikä muuta tapahtumahistorian aikajärjestystä. Julkaisukelpoinen toimitus odottaa julkaisutyönkulkua; jos julkaisu epäonnistuu, tilanne kirjataan ja sitä käsitellään tilapäisenä tai pysyvänä virheenä virheluokituksen mukaisesti.

Tämä työnkulku erottaa toisistaan toimituksen hyväksymisen, julkaisukelpoisuuden ja toteutuneen julkaisun. Näin hyväksyttyä mutta vielä julkaisematta olevaa toimitusta ei esitetä julkaistuna, ja myös julkaisuvaiheen epäonnistuminen jää jäljitettäväksi.
#### 2.6.2 Lähdekohtaiset avaus- ja käyttötilastot

Raportintekijä ilmoittaa jokaisesta lähteestä, jonka avaamista se tosiasiallisesti yritti, lähderekisterin vakaan tunnisteen, yrityksen tuloksen ja mahdollisuuksien mukaan epäonnistumisen luokan. Avaamisen onnistuminen erotetaan sisällön saatavuudesta, laadusta, relevanssista ja raportoitavan tiedon löytymisestä. Avaamatta jääneitä lähteitä ei lasketa onnistuneiksi eikä epäonnistuneiksi avausyrityksiksi. Vastaanottaja validoi lähdehavainnot ja tallentaa ne kanoniseen ajohistoriaan siten, että tilastot voidaan yhdistää saman lähdetunnisteen perusteella eri ajoista.

Valvomon tulee esittää lähdekohtaisesti tarkastelujakson avausyritysten määrä, onnistumiset, epäonnistumiset, onnistumisaste nimittäjineen, viimeisin onnistuminen ja epäonnistuminen sekä kehityssuunta. Epäonnistumiset luokitellaan mahdollisuuksien mukaan esimerkiksi tilapäisiin verkkovirheisiin, pysyvältä vaikuttaviin virheisiin, käyttörajoituksiin/estoihin ja muihin tunnistettuihin syihin. Pieni otos, tuntematon syy tai puuttuva havainto ilmaistaan selvästi.

Valvomo voi nostaa toistuvasti epäonnistuvia lähteitä ylläpitäjän tarkistettaviksi ja ehdottaa niiden poistamista käytöstä. Lähdettä ei poisteta eikä poisteta käytöstä automaattisesti pelkkien tilastojen perusteella: tilapäiset häiriöt, käyttörajoitukset, lähteen muuttunut osoite ja havaintojen määrä on arvioitava. Käytöstä poistaminen tehdään lähderekisterin hallittuna muutoksena, ja syy jää dokumentoiduksi.

Tallennusmuoto ja hakemistorakenne määritellään teknisessä suunnittelussa. Lähdehavaintojen täsmällinen tietorakenne ja tilastojen laskentatapa määritellään ajohistorian ja toimitussopimuksen skeematyössä.


#### 2.6.3 Julkaisun ja ajotietojen tallennuksen palautuminen

RSS-syötteet ja muut julkiset julkaisut sijaitsevat instanssirepositorion `main`-haarassa. Vastaanottajan kanoniset ajotietueet, tapahtumahistoriat, tehtäväpyynnöt ja käsitellyt toimitukset sijaitsevat `raportit-arkisto`-haarassa; käsittelemättömät toimitukset sijaitsevat `raportit-inbox`-haarassa. Main- ja arkistohaaran muutoksia ei voi tallentaa samaan Git-commitiin. Issue #324 ratkaisi niiden välisen johdonmukaisuus- ja palautumismallin.

**Julkaisun tallennus on pysyvään intentioon perustuva monivaiheinen protokolla.** Ennen julkista kirjoitusta vastaanottaja tallentaa arkistohaaraan julkaisun publication_id:n, toimitus- ja artefaktiviitteet, kohteen, lopullisen julkaistavan sisällön SHA-256-tiivisteen, tavoitepolun, `status=pending`-tilan ja `publication_started`-tapahtuman. RSS:ssä publication_id on vastaanottajan luoma satunnainen UUIDv4 ja samalla itemin GUID. Julkaisuaie ja tapahtuma tallennetaan samassa arkistohaaran CAS-commitissa ja luetaan takaisin.

**Julkinen kirjoitus ja kanonisen tilan viimeistely.** Vastaanottaja kirjoittaa `main`-haaraan vain validoidun ja hyväksytyn julkisen sisällön fast-forward/CAS-menettelyllä. RSS-syötteen aiemmat itemit säilytetään muuttumattomina; HTML-julkaisu käyttää publication_id:n yksilöimää muuttumatonta polkua. Main-sisältö luetaan takaisin ja julkaisuyksikkö tarkistetaan: HTML-tiedoston koko sisältö vastaa content_digest-tiivistettä; RSS-syötteessä sama GUID esiintyy täsmälleen kerran ja itemin sisältö vastaa content_digest-tiivistettä. Koko RSS-syötteen payload_digest voi muuttua muiden rinnakkaisten lisäysten vuoksi. Tämän jälkeen arkistohaaraan tallennetaan `status=published`, main-commitin SHA, julkaisuhetki ja `publication_committed`-tapahtuma samassa CAS-commitissa. `published` tarkoittaa main-commitin onnistunutta takaisinlukua, ei vielä Pagesin julkista saatavuutta.

**Pages-varmennus on erillinen.** Pages-työnkulun valmistuminen ja julkisen URL:n odotettu sisältö tarkistetaan erikseen. Onnistuminen tallennetaan `verification_status=passed`-arvona ja `publication_verified`-tapahtumana. Pagesin viive tai virhe ei peru main-committia eikä muuta julkaistua sisältöä; korjaus yrittää Pages-rakennusta ja varmennusta uudelleen luomatta uutta julkaisua.

**Keskeytyneen työnkulun palautuminen perustuu repositorion todelliseen tilaan.** Jos commit-vastaus katoaa tai työnkulku keskeytyy, seuraava yritys etsii main-haarasta arkistoituun intentioon täsmäävän polun, publication_id:n/GUIDin ja julkaisuyksikön content_digest-tiivisteen. RSS:n aggregaattisyöte muodostetaan tarvittaessa uudelleen uusimmasta HEADista, mutta samaa itemiä ei lisätä toistamiseen. Jos julkaisuyksikkö täsmää, main-kirjoitusta ei uusita vaan arkiston viimeistelyä jatketaan. Jos sisältöä ei löydy, samaa intentiota voidaan yrittää uudelleen. Jos tunniste löytyy eri sisällöllä tai polussa on odottamaton sisältö, käsittely pysähtyy ristiriitaan eikä ylikirjoita aineistoa.

**Uudelleenyritys ja rinnakkaisuus.** Saman julkaisun kaikki yritykset käyttävät samaa `run_id`-, `delivery_id`- ja `publication_id`-tunnistetta sekä samaa sisältötiivistettä. Arkisto- ja main-haaran kirjoitukset käyttävät ei-pakottavaa fast-forward/CAS-menettelyä. Konfliktissa uusin HEAD luetaan ja muutos lasketaan uudelleen; force pushia tai historian uudelleenkirjoitusta ei sallita. Saman RSS-syötteen rinnakkaiset muutokset muodostetaan aina uudelleen uusimmasta syötesisällöstä, jolloin aiemmat itemit säilyvät muuttumattomina. Sisällöllinen korjaus tai täydennys on uusi julkaisu omalla publication_id:llä.

**Tapahtumahistoria on vain lisäämiseen perustuva.** `publication_started` kirjaa pysyvän intentiön, `publication_committed` varmennetun main-commitin, `publication_verified` Pagesin julkisen saatavuuden ja `publication_failed` pysyvän julkaisuvaiheen virheen. Arkistohaaran run-tilapäivitys ja vastaavat tapahtumalisäykset tallennetaan aina samassa arkistohaaran commitissa. Pages-virhe kirjataan varmennustulokseen; se ei muuta jo julkaistun sisällön commit-tilaa.

Testauksen vähimmäistapaukset ovat: normaali julkaisu; arkistohaaran CAS-konflikti ennen julkaisua; main-haaran CAS-konflikti; main-commitin onnistuminen ja epäselvä vastaus; main-commitin jälkeinen arkiston viimeistelyn epäonnistuminen; Pagesin viive ja epäonnistuminen; saman julkaisun uudelleenyritys; saman publication_id:n ristiriitainen sisältö; ja samanaikaiset julkaisut samaan RSS-syötetiedostoon.
#### 2.6.4 Toimitusten tunnistaminen ja ristiriitojen käsittely

Ajon, tuottajan toimituksen ja vastaanottajan yksittäisen käsittely-yrityksen tunnisteet erotetaan toisistaan:

- `run_id` yksilöi tehtäväpyynnön ja loogisen ajon. Vastaanottaja luo tunnisteen tehtäväpyyntöä muodostettaessa. Se säilyy kaikissa saman ajon toimitus- ja käsittely-yrityksissä. Yhdellä `run_id`-tunnisteella on yksi kanoninen ajotietue ja enintään yksi hyväksytty varsinaisen raportin toimitus.
- `delivery_id` yksilöi raportintuottajan muodostaman toimituspaketin. Tuottaja luo UUID-tunnisteen ensimmäisen toimituksen yhteydessä ja säilyttää sen saman toimituksen uudelleenlähetyksissä. Uusi tunniste muodostetaan vain aidosti uudelle toimitukselle. Vastaanottaja tunnistaa toimituksen `run_id`- ja `delivery_id`-tunnisteiden yhdistelmästä.
- `attempt_id` yksilöi vastaanottajan käsittely-yrityksen. Vastaanottaja luo uuden UUID-tunnisteen jokaiselle uudelle käsittely- tai uudelleenyritysyritykselle ja yhdistää sen kyseisen yrityksen `run_id`- ja `delivery_id`-tunnisteisiin. Tuottaja ei määrää tätä tunnistetta.
- Vastaanottaja luo RSS-itemin `guid`-tunnisteen satunnaisena UUIDv4-tunnisteena. GUID ei johdu `run_id`-, `task_id`-, `delivery_id`- tai muista tehtävän, ajon tai raportin tiedoista eikä sisällä niistä johdettavaa tietoa. Vastaanottaja luo publication_id:n satunnaisena UUIDv4-tunnisteena ja käyttää samaa arvoa RSS-itemin GUIDina. Tunniste ja julkaisuaiheen sisältötiiviste tallennetaan kanoniseen arkistoon ennen `main`-haaran kirjoitusta. Saman julkaisun uudelleenyritykset lukevat ja käyttävät tätä pysyvää tunnistetta. Erillinen korjaus- tai täydennysitem saa uuden UUIDv4-GUIDin ja viittauksen alkuperäiseen itemiin.

Vastaanottaja laskee toimituksen sisällöstä SHA-256-tiivisteen yhdenmukaisesti kanonisoidusta toimitussisällöstä. Näin saman toimituksen uudelleenlähetys voidaan erottaa tilanteesta, jossa sama tunniste on yhdistetty muuttuneeseen sisältöön. Tiivisteen laskenta ja vertailu ovat vastaanottajan vastuulla.

Ristiriita- ja kaksoistoimitukset käsitellään seuraavasti:

1. Sama `delivery_id` ja sama sisältö: kyseessä on saman toimituksen kaksoisvastaanotto, joka käsitellään idempotentisti ilman uutta julkaisua.
2. Sama `delivery_id` ja eri sisältö: toimitus hylätään tunnisteristiriitana ja ristiriita kirjataan.
3. Eri `delivery_id`, sama `run_id` ja sama sisältö: vaihtoehtoinen toimitus samalle tulokselle; siitä ei tehdä toista julkaisua.
4. Eri `delivery_id`, sama `run_id` ja eri sisältö: jos ajolle on jo hyväksytty toimitus, uusi toimitus hylätään ristiriitaisena eikä hyväksyttyä sisältöä korvata.
5. Jos ensimmäinen toimitus hylätään validoinnissa eikä ajoa ole vielä päätetty, toinen eri tunnisteella toimitettu tulos voidaan hyväksyä normaalien validointien ja hyväksymisehtojen täyttyessä.

Tunnisteet palvelevat eri vastuita: `run_id` yksilöi ajon, `delivery_id` tuottajan toimituksen ja `attempt_id` vastaanottajan käsittely-yrityksen. Ratkaisu säilyttää ensimmäisen version yhden raportintuottajan ja sarjallisen käsittelyn mallin eikä tuo rinnakkaisuuden varausmekanismeja toteutukseen.


#### 2.6.5 Idempotenssi ja virhetilanteiden käsittely

Saman toimituksen uudelleenyritys tunnistetaan `delivery_id`-tunnisteen ja vastaanottajan laskeman SHA-256-sisältötiivisteen avulla. Sama tunniste ja sama sisältö tarkoittavat saman toimituksen uudelleenyritystä; käsittely tarkistaa ensin, onko toimitus jo hyväksytty tai julkaistu, eikä luo uutta RSS-itemiä tai GUIDia. Sama `delivery_id` eri sisällöllä on pysyvä ristiriita ja toimitus hylätään.

Jos samalle `run_id`-ajolle saapuu eri `delivery_id`:
- sama sisältö tunnistetaan vaihtoehtoiseksi kaksoistoimitukseksi eikä siitä synny toista julkaisua;
- eri sisältöä ei hyväksytä jo hyväksytyn toimituksen tilalle, vaan ristiriita kirjataan ja alkuperäinen hyväksytty sisältö säilytetään;
- jos aiempi toimitus hylättiin validoinnissa eikä ajon käsittelyä ole vielä päätetty, vaihtoehtoinen toimitus voidaan käsitellä normaalien hyväksymisehtojen mukaisesti.

Jos Git-commitin tulos jää epäselväksi esimerkiksi työnkulun keskeytymisen vuoksi, vastaanottaja tarkistaa ensin repositorion todellisen tilan ja etsii vastaavan ajon, toimituksen ja GUIDin. Uutta julkaisua ei yritetä ennen tätä tarkistusta. Uudelleenyritykset jatkavat samaa loogista ajoa ja käyttävät jo tallennettua GUIDia.

Virheet luokitellaan seuraavasti:
- **Pysyvä virhe:** toimituksen rakenne-, sisältö-, tunniste- tai muu sopimusrikkomus, jota ei voi korjata uudelleenyrityksellä. Toimitus hylätään eikä automaattista uudelleenyritystä tehdä.
- **Tilapäinen virhe:** esimerkiksi verkkoyhteyden tai GitHub-palvelun tilapäinen häiriö. Käsittely voidaan yrittää uudelleen.
- **Toimenpidettä vaativa virhe:** tilanne, joka edellyttää ylläpitäjän tai käyttäjän selvitystä tai päätöstä ennen jatkamista.

Virheestä kirjataan vähintään käsittelyn vaihe, virheluokka ja yksilöity syy. Uudelleenyritysten enimmäismäärät, viiveet ja aikakatkaisut on määritelty kohdassa 2.6.7; niiden lukuarvot ratkaistaan tehtävätyyppien määrityksissä ja skeemoissa.

#### 2.6.6 Julkaisun varmennus ja hyväksymiskriteerit

Julkaisun onnistuminen varmennetaan erillisinä tasoina:
1. Git-commit on syntynyt ja sen sisältö on varmennettu.
2. RSS-item, kanonisen ajotietueen julkaisutiedot ja tapahtumahistorian lisäykset vastaavat samaa ajoa ja toimitusta.
3. GUID vastaa ajotietueeseen tallennettua tunnistetta ja on julkaisuissa yksilöllinen.
4. Oikean aiheen RSS-syöte on kelvollista XML:ää ja sisältää odotetun itemin.
5. GitHub Pages -julkaisutyönkulun valmistuminen on tarkistettu.
6. Julkisesta Pages-osoitteesta haettu RSS-syöte sisältää odotetun itemin.

Repositorioon julkaiseminen ei yksin tarkoita julkista saatavuutta. Jos commit on varmennettu mutta Pages-julkaisu viivästyy tai epäonnistuu, julkaisua ei tehdä uudelleen uutena iteminä. Pages-ongelma kirjataan erikseen ja sen korjaamista jatketaan jo julkaistua sisältöä muuttamatta.

Kokonaisuuden hyväksymistestit kattavat vähintään normaalin raportin, `no_report`-tuloksen, saman toimituksen uudelleenlähetyksen, ristiriitaisen ja virheellisen toimituksen, tilapäisen teknisen virheen, epäselvän commit-tuloksen, myöhäisen toimituksen, Pages-julkaisun viiveen tai virheen sekä RSS-itemin, GUIDin ja ajotietueen keskinäisen eheyden. Hyväksyminen edellyttää, että käsittelyvaiheet ovat jäljitettävissä, virheistä jää selvitykseen riittävät tiedot, aiemmin hyväksyttyä tai julkaistua sisältöä ei korvata vahingossa ja julkaisu estyy, jos pakollinen validointi ei läpäise.

Hyväksymiskriteerien määrittely ei vielä tarkoita testien toteuttamista, käyttöönottoa tai koko toteutussuunnitelman hyväksymistä. Uudelleenyritysten toimintaperiaatteet on päätetty kohdassa 2.6.7; niiden määritysarvot täsmennetään skeematyössä.

#### 2.6.7 Jonon ja uudelleenyritysten toimintamalli

Tässä luvussa kuvattu toimintamalli koskee yhteisen jonon molempia tehtäväluokkia ja täydentää kohdassa [Ajojen käynnistämisen hyväksytty toimintamalli](#ajojen-käynnistämisen-hyväksytty-toimintamalli) kuvattua valintamallia. Ensimmäisessä versiossa on yksi aktiivinen tehtävä yhteisestä seuranta- ja ylläpitojonosta. Uudelleenyritykset eivät muodosta erillistä jonoa tai rinnakkaista suoritusta.

**Aikarajat ja määritykset.** Tehtävän muodostamisella on yhteisen tarkistustyönkulun oma suoritusraja. Jos tehtäväpyyntöä ei muodosteta, raportointiajoa ei katsota käynnistetyksi. Tuottajan toimitusmääräaika alkaa tehtäväpyynnön `issued_at`-hetkestä ja päättyy `deadline_at`-hetkellä. Vastaanoton/validoinnin ja julkaisun käsittelyillä on omat aikarajansa; ne eivät muuta tai käynnistä tuottajan määräaikaa uudelleen. Aikarajojen arvot, yksiköt, yritysmäärät, viiveet ja sallitut rajat määritellään tehtävätyypin määrityksessä ja skeemassa. Ajossa käytetyt arvot sisältyvät muuttumattomaan `resolved_config`-snapshotiin. Yhteinen toteutus ei keksi puuttuvia oletuksia.

**Uudelleenyritykset ja viiveet.** Yritysrajat määritellään vaihe- ja virheluokkakohtaisesti erikseen tehtävän muodostukselle, vastaanotolle/validoinnille ja julkaisulle. Alkuperäinen yritys erotetaan uudelleenyrityksistä. Muodostuksen epäonnistumisen jälkeen seuraava tarkistus voi yrittää uudelleen vain, jos tehtävää ei ole jo muodostettu. Tuottajan oma noutoajastus on erillinen; Aiheseurain ei käynnistä tuottajaa. Tuottajan varsinaista tutkimus- ja raportointityötä ei käynnistetä automaattisesti uudelleen ensimmäisessä versiossa. Jos samaa jo aloitettua suoritusta vain jatketaan tai sen toimitus-, validointi- tai julkaisuvaihe yritetään teknisesti uudelleen, käytetään samaa `run_id`-tunnistetta; saman toimituspaketin uudelleenlähetys säilyttää myös `delivery_id`-tunnisteen, ja jokainen vastaanottajan uusi käsittely-yritys saa uuden `attempt_id`-tunnisteen. Jos tutkimus- tai ylläpitotyö käynnistetään uutena varsinaisena suorituksena, kyseessä on uusi ajo ja sille luodaan uusi `run_id`, vaikka pysyvä `tracking_id` tai `maintenance_task_id` säilyy. Niissä on konfiguroitava enimmäismäärä, kasvava odotusviive, viiveen enimmäisarvo ja rajattu satunnaisvaihtelu (jitter) sekä vaiheen kokonaisaikaraja. Toteutuneet yritykset ja odotukset kirjataan tapahtumahistoriaan. Tuottajan noutoajastusta ei muuteta.

**Virheluokat.** Tilapäinen tekninen virhe voi oikeuttaa rajattuun uudelleenyritykseen. Pysyvä virhe, kuten virheellinen JSON, skeeman vastainen sisältö, väärä `run_id` tai luvaton toimituskohde, hylätään ilman saman virheen automaattista toistoa. Käyttäjän/ylläpitäjän toimenpidettä vaativa tai tuntematon virhe keskeyttää automaattiset yritykset ja edellyttää arviota; tuntematonta virhettä ei oleteta tilapäiseksi. Virheestä kirjataan vaihe, koneellinen luokka, yksilöity syy, ajankohta ja mahdollinen tekninen vastaus. Tuottajan ilmoittama virhe ja vastaanottajan havaitsema virhe säilyvät erillisinä.

**Jonotus ja erääntyminen.** Epäonnistuminen ei nollaa eikä siirrä yhdistelmän aikataulua. Seuraava erääntymishetki määräytyy suunnitelluista aikataulurajoista, ei ajon toteutuneesta käynnistys- tai päättymishetkestä. Epäonnistunut yhdistelmä palaa normaaliin erääntyneiden yhdistelmien valintaan ilman etuoikeutettua uusintavuoroa tai erillistä takautuvien ajojen jonoa. Aktiivinen tehtävä vapautetaan vasta, kun ajon lopputila ja tapahtumat on kirjattu kanoniseen ajohistoriaan. Tämän jälkeen yhteinen tehtäväluokkien reiluus- ja valintasääntö ratkaisee seuraavan tehtävän. Yhden seuranta- tai ylläpitotehtävän epäonnistuminen ei estä muiden kelvollisten tehtävien etenemistä.

**Idempotenssi ja palautuminen.** Palautuminen perustuu tehtäväpyyntöön, kanoniseen ajotietueeseen, append-only-tapahtumahistoriaan, toimituksiin sekä arkisto- ja julkaisuhaarojen todelliseen Git-tilaan. Erillistä varaus-, lukitus-, lease- tai heartbeat-palvelua ei toteuteta ensimmäisessä versiossa. `run_id` yksilöi loogisen ajon ja pysyy samana saman ajon yrityksissä; `delivery_id` säilyy saman toimituksen uudelleenlähetyksissä; vastaanottajan jokainen käsittely-yritys saa uuden `attempt_id`-tunnisteen. Vastaanottaja tarkistaa tunnisteet, sisällön SHA-256-tiivisteen ja repositorion todellisen tilan ennen kirjoitusta. Saman tunnisteen eri sisältö on ristiriita ja hylätään; hyväksyttyä sisältöä tai julkaistua itemiä ei korvata. Julkaisun uudelleenyritys käyttää samaa tallennettua UUIDv4-GUIDia eikä luo uutta RSS-itemiä.

Myöhäinen toimitus käsitellään alkuperäisellä `run_id`-tunnisteella. Se voidaan hyväksyä alkuperäiselle ajolle vain, jos myöhempää saman aiheen ja tehtävätyypin ajoa ei ole käynnistetty ja kaikki normaalit hyväksymisehdot täyttyvät. Muussa tapauksessa se hylätään julkaisemisen osalta. Myöhäinen toimitus ei avaa vapautettua tehtävää uudelleen eikä muuta myöhempien ajojen tietoja. Määräajan ylitys, myöhäinen vastaanotto, validointi, hyväksyntä/hylkäys ja mahdollinen julkaisu kirjataan erillisinä aikajärjestyksessä säilyvinä tapahtumina.

**Manuaalinen toiminta, karanteeni ja valvonta.** Manuaalinen jonotarkistus käyttää kohdassa [Ajojen käynnistämisen hyväksytty toimintamalli](#ajojen-käynnistämisen-hyväksytty-toimintamalli) kuvattua normaalia tarkistustyönkulkua eikä pakota aihetta, ohita suoritusväliä, muuta määräaikaa tai käynnistä uutta raportointiajoa. Ensimmäisessä versiossa ei ole aihekohtaista pakotettua uudelleenajoa. Vastaanottajan tekninen uudelleenyritys käyttää alkuperäistä `run_id`- ja `delivery_id`-tunnistetta sekä uutta `attempt_id`-tunnistetta. Erillistä DLQ-järjestelmää ei rakenneta: hyväksytyt, hylätyt ja epäselvät toimitukset sekä niiden alkuperäispaketit ja täydellinen käsittelyhistoria säilytetään arkistohaarassa kohdassa 2.6.8 määritellyn toimituspakettien säilytysmallin mukaisesti, joka toimii myös karanteenina. Valvomo näyttää aktiivisen tehtävän ja määräajan, tuottajan tuloksen erillään vastaanottajan käsittelystä, käsittelyvaiheen, yritykset ja seuraavan yrityksen ajankohdan, virheluokan ja viimeisimmän virheen, aikakatkaisut, myöhäiset toimitukset sekä ylläpitäjän arviointia vaativat tapaukset. Hälytykset kattavat määräajan ylittymisen, yritysten loppumisen, pysyvän/tuntemattoman virheen ja palautumisen epäonnistumisen. Tiedot johdetaan kanonisesta ajohistoriasta.

Ensimmäisen version ulkopuolelle rajataan rinnakkaiset raportointitehtävät, tuottajan tutkimustyön automaattinen uudelleenkäynnistys, erillinen lease-/heartbeat-/lukituspalvelu, takautuvien ajojen jono, erillinen DLQ, aihekohtainen pakotettu uudelleenajo ja erillinen laaduntarkistusajo. Uudelleenyritykset eivät laajenna tuottajan oikeuksia: tuottaja toimittaa vain `raportit-inbox`-haaraan ja vastaanottaja vastaa arkistosta sekä `main`-julkaisuista. Epäselvän Git-toiminnon jälkeen todellinen tila tarkistetaan ennen uutta kirjoitusta. Uudelleenyritys ei ohita validointeja, haararajoja tai arkiston append-only-eheyttä. Jos välttämätöntä suojausta ei pystytä todentamaan kohdassa 3 määriteltyjen suojaus- ja hyväksymisperiaatteiden mukaisesti, kyseistä tuotantotoimintoa ei oteta käyttöön.

#### 2.6.8 Toimituspakettien säilytys

Tässä luvussa kuvattu toimituspakettien säilytysmalli on hyväksytty. Se täydentää kohtien 2.6.7–2.6.9 vastaanotto-, arkistointi- ja palautumisperiaatteita. A13 on ratkaistu suunnittelukokonaisuus; sen toteuttaminen, säilytyksen tekniset rajat ja mahdolliset myöhemmät säilytyspolitiikan muutokset käsitellään erikseen.

**Säilytyspaikkojen vastuut.** Toimituspaketin säilytys erotetaan kahteen vaiheeseen:

- `raportit-inbox` on väliaikainen vastaanottojono. Se sisältää käsittelemättömät toimitukset siihen asti, kunnes niiden käsittely ja arkistointi on varmennettu.
- `raportit-arkisto` on alkuperäisten toimituspakettien ja niiden käsittelyhistorian arkisto. Se toimii myös hyväksyttyjen, hylättyjen ja epäselvien toimitusten karanteenina.

Ensimmäisessä versiossa arkisto on append-only. Sinne lisätään toimituksia ja käsittelytietoja, mutta arkistoituja alkuperäispaketteja tai niiden käsittelyhistoriaa ei muuteta eikä poisteta normaalilla automaattisella siivouksella. Alkuperäinen toimitus säilytetään arkistossa toistaiseksi ilman automaattista vanhenemista. Tämä koskee myös hylättyjä ja epäselviä toimituksia.

**Toimituksen tilan mukainen käsittely.** Käsittelemätön tai käsittelyssä oleva toimitus säilytetään inboxissa. Hyväksytty, hylätty tai muuten päätökseen käsitelty toimitus arkistoidaan alkuperäisine sisältöineen ja käsittelytietoineen. Myös keskeneräiset, keskeytyneet ja palautumista odottavat toimitukset säilytetään; niitä ei poisteta pelkän iän tai aikakatkaisun perusteella. Arkistointi ei riipu hyväksymistuloksesta: hylkäys ei ole peruste alkuperäisen paketin hävittämiselle.

**Inboxin siivous ja arkistoinnin varmennus.** Inbox-toimituksen saa poistaa vasta, kun vastaava alkuperäinen paketti ja käsittelyn edellyttämät tiedot on tallennettu arkistoon ja arkistointi on varmennettu takaisinlukemalla. Varmennuksessa tarkistetaan toimituksen tunnisteet, paketin tiedostot ja sisällön eheys, mukaan lukien käytettävissä olevat SHA-256-tiivisteet. Poisto tehdään idempotentisti. Siivous ei perustu yksin ikään eikä sitä tehdä ennen arkistoinnin varmennusta. Jos arkistoinnin, takaisinluvun tai poiston lopputulos on epäselvä, vastaanottaja tarkistaa repositorion todellisen tilan ennen uutta kirjoitusta tai poistoyritystä.

**Keskeneräisten ja palautettavien ajojen suojaus.** Toimitusta ei saa poistaa inboxista eikä arkistosta, jos käsittely tai uudelleenyritys on käynnissä, toimitus odottaa ylläpitäjän toimenpidettä, myöhäinen toimitus on arvioitavana, GitHub-kirjoituksen lopputulos on epäselvä tai aineistoa tarvitaan ajon palautumiseen. A12:n mukainen palautuminen perustuu tehtäväpyyntöön, kanoniseen ajotietueeseen, append-only-tapahtumahistoriaan, toimituksiin sekä arkisto- ja julkaisuhaarojen todelliseen tilaan. A13:n siivous ei saa poistaa näistä palautumisen kannalta tarpeellista aineistoa.

**Auditointi ja jäljitettävyys.** Arkistoon säilytetään alkuperäisen toimituspaketin lisäksi käsittelyn jäljittämiseen tarvittavat tiedot: `run_id`, `delivery_id` ja käsittely-yritysten `attempt_id`-tunnisteet, vastaanoton ja käsittelyn aikaleimat, sisällön tiivisteet, validoinnin ja käsittelyn tulokset, hyväksymisen tai hylkäämisen perustelut sekä arkistoinnin varmennus- ja mahdolliset siivous- ja poikkeamatapahtumat. Täsmälliset tietue- ja tapahtumarakenteet määritellään niitä koskevissa tietomallikokonaisuuksissa; A13 ei luo rinnakkaista historiatietomallia.

A13 koskee alkuperäisiä toimituspaketteja ja niiden käsittelyaineistoa. Kanonisten ajotietueiden, tapahtumahistorioiden, lokien ja diagnostiikkatietojen säilytyspolitiikka määritellään erikseen A17:ssä. A13:n siivous ei saa poistaa A17:n edellyttämää aineistoa, eikä A17:n myöhempi siivous saa hävittää toimituspakettia, jota tarvitaan auditointiin tai palautumiseen.

**Tallennustilan seuranta ja kapasiteettirajat.** Arkiston ja vastaanottojonon kokoa sekä kasvua seurataan. Varoitus- ja toimintarajojen numeeriset arvot määritellään myöhemmässä määritys- ja skeematyössä; niitä ei kovakoodata tässä suunnittelupäätöksessä. Varoitusrajan ylittyminen tuodaan ylläpidon näkyviin. Jos vapaa tila uhkaa estää turvallisen vastaanoton tai arkistoinnin, uusien tehtävien muodostaminen ja uusien toimitusten vastaanotto keskeytetään hallitusti siltä osin kuin se on tarpeen. Jo vastaanotettuja toimituksia ei hylätä tai poisteta tilan vapauttamiseksi. Normaali toiminta jatkuu vasta, kun kapasiteettiongelma on ratkaistu ja turvallinen käsittely voidaan varmistaa.

**Ensimmäisen version rajaukset.** Ensimmäisessä versiossa ei toteuteta arkistopaketin määräaikaista automaattista poistamista, arkistosisällön automaattista tiivistämistä tai muuttamista eikä erillistä DLQ-haaraa. Arkisto toimii myös karanteenina. Myöhempi säilytysajan, poistamisen tai arkiston rakenteen muutos edellyttää erillistä suunnittelupäätöstä ja palautus- sekä auditointivaikutusten arviointia.

#### 2.6.9 Historiatietojen säilytys

Tässä luvussa kuvattu historiatietojen säilytysmalli on hyväksytty. Se täydentää kohtien 2.6.7 ja 2.6.8 toimitus-, vastaanotto-, arkistointi- ja palautumisperiaatteita. A17 on ratkaistu suunnittelukokonaisuus. Toiminnan muuttamiseen tarkoitetut numeeriset raja-arvot, aikavälit ja säilytysajat määritellään konfiguraatiossa, ellei niiden kiinteyttä ole erikseen hyväksytty tekniseksi tai toiminnalliseksi vaatimukseksi. Täsmälliset tietue- ja tapahtumarakenteet, säilytyspolitiikan koneellinen määritysrakenne sekä tekninen toteutus käsitellään niitä koskevissa myöhemmissä suunnittelu- ja toteutustehtävissä.

**Säilytettävien tietojen ryhmät.** Säilytysmallissa erotetaan toisistaan kanoniset ajotietueet, tapahtumahistoria, tekniset suorituslokit ja diagnostiikka-aineistot sekä käsittelyn väliaineistot. Kanoninen ajotietue kuvaa ajon viimeisimmän vahvistetun kokonaiskuvan. Tapahtumahistoria kuvaa ajon tapahtumat aikajärjestyksessä. Teknisiä lokeja ja diagnostiikka-aineistoja käytetään suoritusvirheiden tutkimiseen. Väliaineistoja ovat käsittelyn työskentelytiedostot, välitulokset ja välimuistit, joiden säilytystarve riippuu niiden käyttötarkoituksesta.

**Kanonisten ajotietueiden ja tapahtumahistorioiden säilytys.** Ensimmäisessä versiossa kanoniset ajotietueet ja tapahtumahistoriat säilytetään pysyvästi ilman automaattista vanhenemista tai automaattista poistamista. Tämä koskee onnistuneita, epäonnistuneita, keskeytyneitä ja julkaisematta jääneitä ajoja sekä no_report-tyyppisiä tuloksia. Tapahtumahistoria on append-only: aiemmin kirjattuja tapahtumia ei muokata eikä poisteta, vaan myöhempi tieto kirjataan uutena tapahtumana. Kanonisen ajotietueen päivittäminen ei saa hävittää tapahtumahistorian tietoja tai niiden jäljitettävyyttä. Myöskään ajotietueiden välisiä viittauksia ei saa katkaista säilytyksen tai siivouksen yhteydessä.

**Tekniset lokit ja diagnostiikka-aineistot.** Pysyvä tapahtumahistoria säilyttää tiedon olennaisista virheistä, niiden luokista, ajankohdista ja käsittelyn lopputuloksista. Yksityiskohtaisia teknisiä lokeja ja diagnostiikka-aineistoja ei sen sijaan tarvitse säilyttää pysyvästi:

- Tavallisten teknisten suorituslokien säilytysajan oletusarvo on 90 päivää ajon päättymisestä.
- Yksityiskohtaisten debug- ja diagnostiikka-aineistojen säilytysajan oletusarvo on 30 päivää ajon päättymisestä.
- Molemmat säilytysajat ovat keskitetyn, koneellisesti luettavan ja versioidun säilytyspolitiikan konfiguroitavia arvoja. Oletusarvot eivät ole kovakoodattuja vakioita.
- Aktiiviseen virheen selvittämiseen tai palautumiseen tarvittava aineisto säilytetään, kunnes selvitys ja palautuminen on saatettu päätökseen. Määräajan päättyminen ei oikeuta poistamaan aktiivisesti tarvittavaa aineistoa.
- Pysyvässä tapahtumahistoriassa säilytetään virheen tapahtuminen, luokka, ajankohta ja olennainen lopputulos myös sen jälkeen, kun yksityiskohtainen tekninen selvitysaineisto on poistettu.

Teknisiin lokeihin kirjataan vain käsittelyn ja ylläpidon kannalta tarpeelliset tiedot, kuten vaihe, ajankohta, tunnisteet, ohjelmistoversio, tekninen tulos ja virheen luokka. Lokeihin ei kopioida tarpeettomasti kokonaisia toimituspaketteja, raportteja tai tapahtumahistorioita. Kanoniset tiedot ja tapahtumat tallennetaan pysyvään historiavarastoon; tekniset suorituslokit ja yksityiskohtaiset diagnostiikkatiedot voidaan tallentaa suoritusympäristön erilliseen loki- tai diagnostiikkatallennukseen. Tarkka tekninen tallennuspaikka ratkaistaan toteutussuunnittelussa.

**Väliaineistot ja A13:n toimituspakettiarkisto.** A13:n mukainen alkuperäinen toimituspaketti ja sen käsittelyaineisto säilytetään raportit-arkisto-haarassa toistaiseksi ilman automaattista vanhenemista. A17 ei muuta tätä politiikkaa. Väliaineistot jaetaan seuraavasti:

- Alkuperäiset toimituspaketit ja niiden A13:n mukainen käsittelyaineisto kuuluvat A13:n säilytyspolitiikkaan, eikä niitä saa poistaa A17:n yleisillä siivoussäännöillä.
- Palautumisen, uudelleenyrityksen, epäselvän kirjoituksen tai keskeneräisen käsittelyn kannalta tarpeelliset väliaineistot säilytetään, kunnes käsittely on ratkaistu ja tarvittava tieto on varmennettu pysyvästi tallennetuksi.
- Muut väliaikaiset käsittelykopiot ja välitulokset voidaan poistaa, kun niitä ei enää tarvita käsittelyyn, palautumiseen tai hyväksyttyyn raportointiin.
- Uudelleen muodostettavat välimuistit ja muut ei-kanoniset kopiot voidaan poistaa, kun niiden käyttötarve päättyy ja ne voidaan tarvittaessa muodostaa uudelleen.

Väliaineiston ikä tai tehtävän aikakatkaisu ei yksin ole poistoperuste. A13:n ja A17:n siivous eivät saa poistaa toistensa säilytyspolitiikan, auditoinnin tai palautumisen kannalta tarpeellista aineistoa.

**Arkistointi, siivous ja poistaminen.** Kanoniset ajotietueet ja tapahtumahistoriat arkistoidaan pysyvästi. Määräaikainen siivous koskee vain niitä teknisiä lokeja ja diagnostiikka-aineistoja, joiden säilytysaika on päättynyt eikä niiden säilyttämiseen ole aktiivista tarvetta tai poikkeusta. Tapahtumaan sidottu siivous koskee väliaineistoja, joiden käsittely- ja palautumistarve on päättynyt. Uudelleen muodostettavan aineiston poistaminen ei saa vaikuttaa kanoniseen historiaan.

Ennen poistoa tarkistetaan aineiston luokka ja säilytyspolitiikka, säilytysajan päättyminen, aktiivinen käyttö, keskeneräiset käsittelyt ja uudelleenyritykset, palautumisen tarve, pysyvän tiedon tallennuksen varmennus sekä mahdolliset säilytyspoikkeukset. Jos tarkistus epäonnistuu tai tulos on epäselvä, aineistoa ei poisteta. Poisto tehdään rajatusti ja idempotentisti, ja tallennuksen todellinen tila tarkistetaan ennen uutta poisto- tai kirjoitusyritystä.

**Anonymisointi.** Ensimmäisessä versiossa ei toteuteta automaattista anonymisointia. Ensimmäisen version tietosisältö ei sisällä salaisuuksia tai yksityisiä tietoja, eikä anonymisointi ole tarpeen hyväksytyssä käyttötarkoituksessa. Jos myöhempi käyttötarve tai tietosisältö muuttuu, anonymisointi arvioidaan erillisessä suunnittelupäätöksessä ennen kyseisen tiedon käyttöönottoa.

**Historian palautus, tarkastelu ja raportointi.** Palautuminen perustuu ensisijaisesti kanoniseen ajotietueeseen, append-only-tapahtumahistoriaan, alkuperäiseen toimituspakettiin sekä arkisto- ja julkaisuhaarojen todelliseen tilaan. Tapahtumahistorian avulla on voitava tarkastella ajon tapahtumakulkua ja rekonstruoida ajon käsittelyvaiheet. Puuttuvaa tai epäselvää tietoa ei täydennetä arvauksilla, vaan puute esitetään sellaisena. Palautuminen ei saa edellyttää sellaisten teknisten lokien pysyvää säilyttämistä, joiden säilytysaika on rajattu.

Valvomo näyttää ajon perustiedot ja lopputilan, aikaleimat, käsittely- ja uudelleenyritystapahtumat, olennaiset virheet ja niiden syyt, julkaisu- ja varmennustiedot sekä viittauksen alkuperäiseen toimituspakettiin. Jos määräaikainen loki tai diagnostiikka-aineisto on poistettu, Valvomo voi näyttää pysyvän tapahtumatiedon ja ilmaisee, ettei yksityiskohtainen aineisto ole enää saatavilla. Tilastot ja pitkän aikavälin raportointi muodostetaan kanonisista historiatiedoista; niitä ei pidetä erillisenä ensisijaisena totuuslähteenä.

**Poistojen jäljitettävyys.** Jokaisesta Aiheseuraimen hallinnoiman aineiston automaattisesta tai manuaalisesta poistosta kirjataan pysyvään tapahtumahistoriaan poistotapahtuma, jos poistettu aineisto kuuluu hallinnoituihin säilytysluokkiin. Poistotapahtuma yksilöi vähintään poistoajankohdan, aineistoluokan, aineiston tunnisteen tai polun, poiston syyn, sovelletun säilytyspolitiikan version, poistamisen käynnistäneen prosessin, tuloksen ja mahdollisen virheen tai poikkeaman. Poistotapahtuma säilyy, vaikka poistettu loki- tai diagnostiikkatiedosto ei enää ole saatavilla. Tapahtuman tarkka tietorakenne määritellään tapahtumahistorian tietomallissa.

**Säilytyspoikkeukset.** Poisto estetään, jos aineisto liittyy aktiiviseen ajoon, keskeneräiseen toimitukseen, uudelleenyritykseen, epäselvään arkistointiin tai GitHub-kirjoitukseen, kesken olevaan palautumiseen tai aktiiviseen virheen selvittämiseen. Ylläpito voi lisäksi asettaa yksittäiselle ajolle, toimitukselle tai muulle aineistokokonaisuudelle säilytyspoikkeuksen. Poikkeuksesta kirjataan kohde, perustelu, asettamisajankohta, mahdollinen päättymisajankohta sekä poikkeuksen päättäminen ja sen peruste. Ensimmäiseen versioon ei toteuteta erillistä monimutkaista juridista säilytyslukitusjärjestelmää.

**Keskitetty säilytyspolitiikka ja kapasiteetti.** Säilytysajat ja poistamisen ehdot määritellään myöhemmin yhdessä keskitetysti hallitussa, koneellisesti luettavassa ja versioidussa määrityksessä; niitä ei kovakoodata eri skripteihin tai työnkulkuihin. Määritys sisältää aineistoluokan, säilytysajan, ajan laskennan alkamisperusteen, poistamisen ehdot ja poikkeukset. Määrityksen tarkka rakenne ja skeema ratkaistaan myöhemmässä tietomalli- ja määritystyössä. Säilytyspolitiikan muuttaminen ei muuta jo kirjattua historiaa tai aiempien poistojen tapahtumia takautuvasti.

Pysyvän historiatiedon määrää ja kasvua seurataan. Määräaikaisesti poistettavia lokeja ja diagnostiikka-aineistoja voidaan siivota kapasiteetin hallitsemiseksi, mutta pysyvää ajotietuetta tai tapahtumahistoriaa ei poisteta tallennustilan vapauttamiseksi. Jos turvallinen historiatietojen tallentaminen ei onnistu, uusien tehtävien muodostaminen tai uusien toimitusten vastaanotto keskeytetään hallitusti tarvittavassa laajuudessa. Jo vastaanotettua aineistoa ei poisteta kapasiteetin vapauttamiseksi.

**Ensimmäisen version rajaukset.** Ensimmäisessä versiossa kanonisia ajotietueita ja tapahtumahistorioita ei vanhenneta eikä poisteta automaattisesti. Alkuperäisten toimituspakettien A13:n mukainen pysyvä säilytys jatkuu. Automaattinen anonymisointi ja erillinen monimutkainen säilytyslukitusjärjestelmä rajataan pois. Täsmälliset tietue- ja tapahtumaskeemat, säilytyspolitiikan koneellinen rakenne, tekniset tallennuspalvelut, numeeriset kapasiteettirajat ja siivouksen toteutus määritellään erillisissä suunnittelu- ja toteutustehtävissä.

#### 2.6.10 Vastaanottajan ajotietomallit

Tässä luvussa kuvattu vastaanottajan ajotietomalli on hyväksytty A6-suunnittelukokonaisuuden ratkaisuksi. Se täydentää kohtien 2.6.7–2.6.9 uudelleenyritys-, toimituspaketti- ja historiatietojen säilytysmalleja. Tässä luvussa päätetään tietojen vastuunjako, looginen rakenne ja käsittelyperiaatteet; lopulliset skeemat, kenttäkohtaiset rajat ja validointitoteutus kuuluvat myöhempään skeematyöhön.

**Tietokokonaisuuksien vastuunjako.** Vastaanottajan ajotietomalli koostuu kolmesta toisiaan täydentävästä kokonaisuudesta:

- Tuottajan toimitusmetatiedot kuvaavat tuottajan ilmoittamaa tulosta, lähde- ja kanavatarkistuksia, havaintoja sekä muita toimitussopimuksen mukaisia tulostietoja. Ne kuuluvat yksittäiseen toimitukseen, eikä vastaanottaja muuta tuottajan ilmoittamaa tulosta omien teknisten käsittelyvirheidensä perusteella.
- `run.json` on vastaanottajan ylläpitämä kanoninen ajotietue ja ajon nykytilan yhteenveto. Se sisältää ajon tunnisteet, käytettyjen määritysten revisiot, aikaleimat, erilliset käsittelytilat, toimitus- ja julkaisuviittaukset sekä ajon kokonaislopputilan.
- `events.jsonl` on vastaanottajan ylläpitämä ajon append-only-tapahtumahistoria. Se kuvaa käsittelyssä havaitut tapahtumat järjestyksessä. Tapahtumahistoriaa ei käytetä tuottajan toimitusmetatietojen tarpeettomana kopiona.

Tietoja ei kopioida tarpeettomasti tietokokonaisuudesta toiseen. Ajotietueeseen tallennetaan toimitusmetatietojen viittaukset ja tarpeelliset käsittelytilat, ei koko tuottajan tulosaineistoa tai `resolved_config`-sisältöä. Käytettyjen määritysten yksilöivät revisiot ja repositorio- sekä tiedostoviittaukset säilytetään jäljitettävyyttä varten.

**Kanonisen ajotietueen rakenne.** `run.json` sisältää seuraavat tietoryhmät:

| Tietoryhmä | Sisältö |
|---|---|
| `schema_version` | Ajotietueen skeemaversio |
| `run_id` | Loogisen ajon pysyvä yksilöivä tunniste |
| `task` | Tehtäväluokan (`task_class`) mukainen tyypitetty tunniste- ja kohdeobjekti: tracking-tehtävässä `tracking_id`, `topic_id` ja `task_type`; maintenance-tehtävässä `maintenance_task_id`, `maintenance_type_id` ja `scope`. Luokkien kenttiä ei sekoiteta. |
| `revisions` | Käytettyjen ohjelmisto-, instanssi-, tehtävä-, profiili- ja muiden määritysten revisiot sekä tarpeelliset tiedostoviittaukset |
| `timing` | Ajon luonti-, tehtävänanto-, käynnistys-, määräaika- ja päättymisajankohdat |
| `producer` | Tuottajan ilmoittaman tuloksen tila ja toimituksiin liittyvät viittaukset |
| `receiver` | Vastaanottajan käsittelytila ja viimeisimmän käsittely-yrityksen tiedot |
| `publication` | Julkaisun tila, RSS-GUID sekä commit- ja varmennusviittaukset |
| `deliveries` | Ajoon liittyvien toimitusten tunnisteet ja käsittelytilat |
| `outcome` | Ajon kokonaislopputila |
| `updated_at` | Ajotietueen viimeisin päivitysajankohta |

Ajotietueen tilat kuvaavat nykyistä vahvistettua tilannetta. Tietueen päivittäminen ei saa hävittää tapahtumahistoriaa tai muuttaa aiempia tapahtumia. Tarkat kenttien nimet, tyypit, pakollisuus, sallitut arvot ja objektien sisäiset rakenteet määritellään skeemoissa.

**Erilliset tilanäkökulmat.** Yhteistä, kaikkia vaiheita kuvaavaa yhtä `status`-kenttää ei käytetä. Tilat kuuluvat eri tietokentille eikä niitä saa käyttää toistensa synonyymeina:

- **Tuottajan tulos (`producer.status`):** tracking-tehtävässä `success`, `partial`, `no_report` tai `failed`; maintenance-tehtävässä `completed`, `partial` tai `failed`. `pending` ei ole tuottajan tulos, vaan tehtävän tai vastaanoton elinkaaren tila. Tuottajan tulos kirjataan vain toimitetun tuloksen perusteella.
- **Vastaanoton käsittely (`receiver.status`):** esimerkiksi `awaiting_delivery`, `received`, `validating`, `accepted`, `rejected`, `retry_wait`, `processing` tai `completed`. Tämä kuvaa vastaanottajan toimitus- ja validointikäsittelyä.
- **Tehtävän elinkaari (`task_lifecycle.status`):** `pending`, `running`, `waiting_approval`, `completed`, `failed`, `cancelled` tai `expired`. `waiting_approval` koskee vain tehtävää, jonka määritelty suoritus ei voi päättyä ennen vaadittua hyväksyntää.
- **Ehdotuksen hyväksyntä (`approval.status`):** `not_required`, `pending`, `approved` tai `rejected`. Tämä on ehdotuskohtainen tila, ei automaattisesti koko ylläpitotehtävän tila.
- **Muutoksen tila (`change.status`):** `not_proposed`, `proposed`, `not_applied`, `applied`, `verified` tai `failed`.
- **Julkaisu (`publication.status`):** `not_started`, `not_required`, `pending`, `publishing`, `published` tai `failed`. Ylläpitotehtävän julkaisu on oletusarvoisesti `not_required`; hyväksytty `no_report`-seurantatulos ei tuota RSS-itemiä.
- **Ajon kokonaislopputila (`outcome`):** `active`, `succeeded`, `partial`, `no_report`, `failed`, `rejected` tai `timed_out`. `no_report` on vain tracking-ajon lopputila; maintenance-ajon onnistunut `no_action` on `succeeded`. Lopputila kuvaa vastaanottajan vahvistamaa koko ajon tulosta, ei tuottajan tulosta tai ehdotuksen hyväksyntää.

Tuottajan tulos, vastaanoton käsittely, tehtävän elinkaari, ehdotuksen hyväksyntä, muutoksen toteutuminen, julkaisu ja ajon kokonaislopputila ovat eri asioita. Yhden näkökulman tila ei yksin määrää muiden näkökulmien tilaa. Esimerkiksi toimituksen hyväksyminen ei tarkoita julkaisun onnistumista eikä ehdotuksen valmistuminen sen hyväksymistä. A12:n mukainen aktiivisen tehtävän vapauttaminen edellyttää, että tehtävän suoritus on päätetty ja yhteiset tapahtumat kirjattu.

**Tapahtumahistorian yhteinen rakenne.** `events.jsonl` on JSON Lines -tiedosto, jossa kukin rivi on yksi itsenäinen JSON-objekti. Jokaisessa tapahtumassa on seuraavat yhteiset tiedot:

- `event_id`: tapahtuman yksilöllinen UUIDv4-tunniste;
- `run_id`: ajo, johon tapahtuma kuuluu;
- `sequence`: ajon sisäinen kasvava järjestysnumero;
- `event_type`: pysyvä tapahtumatyyppitunniste;
- `occurred_at`: tapahtuman havaitsemisajankohta yleisen `timezone`-asetuksen mukaisena paikallisena ISO 8601 -aikaleimana, jossa on aina oikea numeerinen UTC-offset;
- `actor`: tapahtuman kirjannut järjestelmän osa tai toimija;
- `references`: tarvittaessa viittaukset toimitukseen, käsittely-yritykseen, julkaisuun tai muuhun aineistoon;
- `details`: tapahtumatyypin mukaiset rakenteiset lisätiedot.

**Tapahtumatyyppien auktoriteetti.** Tässä luvussa ei ylläpidetä erillistä tapahtumatyyppiluetteloa. Kaikkien tehtäväluokkien yhteiset ja luokkakohtaiset tapahtumatyypit määritellään yksinomaan kohdassa 2.6.12 olevassa kanonisessa tapahtumaluettelossa. Tämän luvun esimerkit ja vanhemmat tapahtumanimet eivät muodosta rinnakkaista sopimusta. Tapahtumatyypin `details` on rakenteinen ja myöhemmin skeemassa määritelty; se sisältää vain tapahtuman todentamiseen ja käsittelyyn tarvittavat tiedot. Tapahtuman yhteiset kentät ovat `event_id`, `run_id`, `sequence`, `event_type`, `occurred_at`, `actor`, `references` ja `details`. Lähdekohtaisia tarkistusyrityksiä ei kopioida tapahtumahistoriaan, vaan ne säilyvät tracking-tehtävän tuottajan toimitusmetatiedoissa.

**Tunnisteet ja viittaukset.** Tunnisteet ovat erillisiä ja niiden tehtävät pysyviä:

- `run_id` yksilöi yhden loogisen raportointiajon. Saman ajon tekniset uudelleenyritykset käyttävät samaa tunnistetta.
- `delivery_id` yksilöi yhden toimituspaketin. Saman toimituksen uudelleenlähetys säilyttää tunnisteen.
- `attempt_id` yksilöi yhden vastaanottajan käsittely-yrityksen. Jokainen uusi käsittely-yritys saa uuden tunnisteen.
- RSS-GUID yksilöi julkaistun RSS-itemin ja on erillinen ajo- ja toimitustunnisteista. Vastaanottaja luo UUIDv4-GUIDin ja tallentaa sen julkaisun kanssa atomisesti.

Yksi ajo voi viitata useaan toimitukseen A12:n käsittelymallin sallimissa rajoissa. Jokainen tapahtuma kuuluu täsmälleen yhteen ajoon. Tuntemattomaan ajoon viittaava toimitus ei luo automaattisesti uutta ajoa. Sama toimitustunniste eri sisällöllä on ristiriita, jota ei ratkaista ylikirjoituksella. Tietueiden viittausten tulee osoittaa yksilöityyn tietolähteeseen, repositorioon, revisioon ja tiedostoon silloin, kun nämä ovat jäljitettävyyden kannalta tarpeen.

**Aikaleimat, järjestys ja muuttumattomuus.** Kaikki Aiheseuraimen muodostamat ja tallentamat ajankohdat esitetään yleisen `timezone`-asetuksen mukaisena paikallisena aikana ISO 8601 -muodossa, aina oikean numeerisen UTC-offsetin kanssa. Asetus on järjestelmätason IANA-aikavyöhyketunniste (oletuksena `Europe/Helsinki`) ja sitä voidaan muuttaa keskitetysti; aihe-, profiili- tai tehtävätyyppikohtaiset määritykset eivät voi ylikirjoittaa sitä. Tapahtuma-aikaleimat tallennetaan samassa muodossa. UTC-muunnosta voidaan käyttää sisäiseen vertailuun ja järjestämiseen, mutta se ei korvaa tallennettavaa paikallista aikaleimaa. Tapahtumat järjestetään `sequence`-kentän perusteella, ei pelkän aikaleiman mukaan. Järjestysnumero alkaa yhdestä ja kasvaa saman ajon sisällä yhdellä. `event_id` on yksilöllinen. Tapahtumarivi on itsenäinen ja skeemaa vasten validoitava. Aiemmin kirjattua tapahtumaa ei muuteta, poisteta tai järjestetä uudelleen; korjaus tai uusi tieto kirjataan uutena tapahtumana, joka viittaa tarvittaessa aiempaan tapahtumaan. `run.json` ja sitä vastaavat tapahtumalisäykset tallennetaan A12:n mukaisesti atomisesti.

**Tietolähteiden ensisijaisuus ja palautuminen.** `events.jsonl` on ajon tapahtumien muuttumaton kronologinen historia ja `run.json` ajon nykytilan yhteenveto. Tuottajan toimitusmetatiedot ovat tuottajan ilmoittaman tuloksen lähde. Alkuperäinen arkistoitu toimituspaketti on toimitetun aineiston alkuperäiskappale. Julkaisuhaaran todellinen Git-tila ja julkaistun sisällön varmennus ovat julkaisutuloksen lähde. Ristiriitaa ei ratkaista arvaamalla tai muuttamalla historiaa, vaan tarkistamalla tapahtumat, alkuperäinen toimitus ja repositorioiden todellinen tila. Puuttuva tai epäselvä tieto esitetään puuttuvana ja käsittely pysäytetään tarvittaessa selvitystä varten.

Myöhäinen toimitus kirjataan alkuperäiselle `run_id`-ajolle uutena vastaanottotapahtumana. A12:n myöhäisen toimituksen hyväksymis- ja julkaisurajoja ei muuteta eikä jo päätettyä ajoa avata uudelleen. Keskeytyksestä palautuminen perustuu kanoniseen ajotietueeseen, tapahtumahistoriaan, alkuperäiseen toimituspakettiin sekä arkisto- ja julkaisuhaarojen todelliseen tilaan.

**Tallennuksen looginen sijoittelu.** Ajon kanoninen tietue ja tapahtumahistoria kuuluvat samaan pysyvään ajokohtaiseen tietokokonaisuuteen. Looginen hakemistorakenne voi olla esimerkiksi:

```text
runs/
  <run_id>/
    run.json
    events.jsonl
    deliveries/
      <delivery_id>/
        metadata.json
```

Tämä on looginen rakenne-ehdotus, ei vielä päätös fyysisestä tietovarastosta tai lopullisista tiedostopoluista. Alkuperäinen toimituspaketti ja sen A13:n mukainen arkistointi säilyvät erillisinä. Ajotietueiden ja tapahtumahistorioiden pysyvä säilytys noudattaa A17:ää.

**Ensimmäisen version rajaukset.** Ensimmäisessä versiossa ei toteuteta rinnakkaisten raportointiajojen käsittelyä, tapahtumahistorian jälkikäteistä uudelleenkirjoittamista, automaattista ristiriitojen korjaamista, tapahtumahistorian tiivistämistä tai poistamista, erillistä tietokantaa tai ulkoista tapahtumapalvelua eikä yleistä manuaalista tilanmuokkausta. Tuottajan lähdetarkistuksia ei kopioida vastaanottajan tapahtumahistoriaan. Tuntemattomasta toimituksesta ei muodosteta automaattisesti uutta ajoa. Täsmälliset skeemat, kenttäkohtaiset validointiehdot, tilasiirtymien koneelliset säännöt ja testitapaukset määritellään erillisissä skeema- ja toteutustehtävissä.

#### 2.6.11 Tuottajan toimitusmetatietojen täydennetty tietomalli

Tuottajan toimitusmetatiedot säilyvät erillään vastaanottajan kanonisesta `run.json`-tietueesta ja `events.jsonl`-tapahtumahistoriasta. Tässä kohdassa täsmennetään kuuden jo hyväksytyn tietoryhmän kenttärakenne ja keskinäiset säännöt. Tuottajan ilmoittamia tietoja ei kopioida tarpeettomasti vastaanottajan ajotietueeseen, eikä vastaanottaja muuta tuottajan ilmoittamia tuloksia.

**1. Tunnisteet ja versiot**

Ryhmä sisältää kentät `schema_version`, `run_id`, `delivery_id`, `topic_id`, `task_type`, `software_revision` ja `instance_revision`. Tehtäväpyynnöstä saadut tunnisteet ja revisiot säilytetään muuttumattomina. Tuottaja muodostaa `delivery_id`-tunnisteen toimitukselle ja käyttää samaa tunnistetta sen uudelleenlähetyksissä. Vastaanottajan `attempt_id` ei kuulu tuottajan metatietoihin.

**2. Tehtävän kuvaus**

`period`-objekti sisältää `from`- ja `to`-ajankohdat. `to` voi olla `null`, jos seurannan päätepistettä ei ole ennalta määritelty. Aihetta tai tehtävätyyppiä ei toisteta tässä ryhmässä.

**3. Tuottajan tulos**

Ryhmä sisältää `status`-kentän (`success`, `partial`, `no_report` tai `failed`) sekä `started_at`- ja `completed_at`-aikaleimat. Aikaleimat ovat tehtäväpyynnön `resolved_config.timezone`-asetuksen mukaisia paikallisia ISO 8601 -aikaleimoja, joissa on oikea numeerinen UTC-offset. Jos toimitusta ei saada, tuottajan tulos jää puuttuvaksi; vastaanottaja ei päättele sitä omasta käsittelytilastaan.

**4. Lähdetarkistukset**

Lähdetarkistukset muodostuvat erillisistä lähde-, sisältökanava- ja tarkistusyritystietueista:

- `sources` viittaa käytettyihin lähderekisterin lähteisiin vakailla tunnisteilla ja tarvittavilla revisiotiedoilla.
- `channels` viittaa käytettyihin sisältökanaviin niiden vakailla tunnisteilla sekä lähdeviittauksella.
- `external_sources` sisältää rekisterin ulkopuolisten lähteiden toimituskohtaiset perustiedot, kuten nimen ja osoitteen. Niitä ei merkitä rekisteriin kuuluviksi eikä lisätä rekisteriin automaattisesti.
- `external_channels` kuvaa tarvittaessa ulkoisten lähteiden sisältökanavia.
- `check_attempts` sisältää kanavakohtaiset tarkistusyritykset.

Tarkistusyrityksen kentät ovat `check_attempt_id`, `source_ref`, `channel_ref`, `checked_at`, `technical_status`, valinnainen `http_status`, valinnainen `response_time_ms`, `new_content_found`, `relevant_content_found`, valinnaiset `error_code`, `error_message` ja `notes`. `check_attempt_id` yksilöi tuottajan lähdetarkistusyrityksen eikä ole sama tunniste kuin vastaanottajan `attempt_id`.

Tekninen tulos erotetaan sisällöllisestä tuloksesta. Onnistunut tarkistus ilman uutta sisältöä on teknisesti onnistunut. Jos sisältötulosta ei voida arvioida, sitä ei merkitä virheellisesti arvoksi `false`; käytetään erikseen määriteltyä arvioimatonta tilaa. Jokainen tarkistusyritys viittaa olemassa olevaan lähteeseen ja kyseisen lähteen sisältökanavaan.

**5. Havainnot ja laadunvarmistus**

Havaintojen yhteenveto sisältää kentät `summary`, `finding_count`, `category_counts`, `limitations`, `uncertainties` ja `coverage_gaps`. Kategoriat määritellään tehtävätyypin määrityksessä, eikä yleinen järjestelmä kovakoodaa niitä. Jokaisella yksittäisellä havainnolla on yksi ensisijainen kategoria, jotta kategoriakohtaiset lukumäärät voidaan tarkistaa kokonaismäärää vasten.

Yksittäiset havainnot toimitetaan erillisessä `findings.json`-tiedostossa silloin, kun tehtävätyyppi edellyttää niiden toimittamista; `metadata.json` sisältää yhteenvedon eikä kopioi yksittäisiä havaintoja. Kun yksittäiset havainnot toimitetaan, `finding_count`- ja `category_counts`-arvojen on vastattava niitä.

**Tehtävätyyppikohtainen kategoriarakenne ja elinkaari**

- Kukin tehtävätyyppi määrittelee omat raportoitavien havaintojen kategoriansa. Yhteistä pakollista kategoriavalikoimaa ei ole. Tehtävätyypillä on oltava vähintään yksi aktiivinen kategoria. Kategoriat pidetään tarkoituksenmukaisen karkeina; järjestelmä ei muodosta niitä automaattisesti havaintojen otsikoista tai sisällöstä.
- Kategorian määritystietue sisältää kentät `category_id`, `name`, `description`, `usage_guidance` ja `status`. `category_id` on tehtävätyypin sisällä yksilöllinen, pysyvä koneellinen tunniste. Sen syntaksina käytetään pieniä ASCII-kirjaimia, numeroita ja tarvittaessa yhdysmerkkejä (sama tunnistesyntaksi kuin muissa tehtävätyypin tunnisteissa). Tunniste ei riipu nimestä tai kuvauksesta. Sama tunniste voi esiintyä eri tehtävätyypeissä eri merkityksessä; tunnisteen yksilöllisyys ja pysyvyys koskevat aina yhtä tehtävätyyppiä.
- `name` on käyttäjälle näytettävä nimi, `description` tiivis merkityksen kuvaus ja `usage_guidance` tarkentaa sisällyttämis- ja poissulkemisrajoja sekä tarvittaessa erottelua lähellä olevista kategorioista. `status` on `active` tai `retired`.
- Jokaisella raportoitavalla havainnolla on täsmälleen yksi ensisijainen kategoria. Havainnon `category`-kenttään tallennetaan `category_id`, ei nimeä tai kuvausta. Kategoria valitaan havainnon keskeisen sisällön perusteella `usage_guidance`-ohjeen mukaisesti; havaintoa ei luokitella moneen kategoriaan vain siksi, että sillä on useita sivuaspekteja. Tehtävätyyppi voi halutessaan määritellä `other`-tyyppisen jäännöskategorian, mutta sitä ei vaadita.
- Kategoria ei ole vakavuusluokka, lähteen luotettavuusluokka eikä laaduntarkistuksen tulos. Raportoitavilla havainnoilla ei ole yleistä vakavuusluokkaa. Laaduntarkistusten omat havainnot ja niiden vakavuusarvot (`critical`, `major`, `minor`, `info`) pysyvät erillään raportoitavien havaintojen kategorioista.
- Vastaanottaja tarkistaa, että havainnon `category` vastaa kyseisen ajon tehtävätyypin määrityksessä olevaa aktiivista kategoriatunnistetta. Tuntematon tunniste tai uudessa havainnossa käytetty käytöstä poistettu tunniste hylätään; vastaanottaja ei päättele tarkoitettua kategoriaa, keksi näyttönimeä eikä korvaa tai luokittele havaintoa uudelleen.
- Kategorian nimeä, kuvausta tai käyttöohjetta voidaan muuttaa, jos käsitteellinen merkitys säilyy. Tällainen muutos ei muuta tunnistetta eikä kirjoita historiallisia havaintoja uudelleen. Jos kategorian käsitteellinen merkitys muuttuu olennaisesti, luodaan uusi tunniste. Käytöstä poistettuja tunnisteita ei koskaan käytetä uudelleen saman tehtävätyypin sisällä.
- Käytöstä poistaminen tehdään asettamalla `status: retired`. Poistettua kategoriaa ei voi valita uusiin tehtävätyypin määrityksiin eikä käyttää uusissa havainnoissa. Historialliset havainnot säilyvät sellaisinaan. Niitä ei siirretä automaattisesti uuteen kategoriaan.
- Historiallinen havainto tulkitaan sen ajon alkuperäisen tehtävätyyppimäärityksen revision ja muuttumattoman `resolved_config`-snapshotin perusteella. Ajon määrityssnapshot säilyttää käytetyt kategoriat ja niiden kuvaukset; myöhemmät nimeämis-, kuvaus- tai elinkaarimuutokset eivät muuta vanhan ajon tulkintaa. Uusien ajojen määritykset sisältävät vain aktiiviset kategoriat.
- `category_counts`-yhteenvedon avaimina käytetään kategoriatunnisteita. Kun `findings.json` toimitetaan, vastaanottaja tarkistaa yksittäisten havaintojen määrän ja kategoriakohtaisten lukumäärien vastaavuuden. Vastaanottaja ei muuta tuottajan luokituksia.
- Uutisseurannan esimerkkitunnisteet `announcement`, `release`, `event`, `personnel_change`, `controversy` ja `other` ovat vain esimerkkejä yhdestä mahdollisesta tehtävätyypistä; ne eivät ole järjestelmän oletusluettelo eivätkä muiden tehtävätyyppien vaatimuksia.


Laadunvarmistuksen tarkistustietueiden aiemmin hyväksytty rakenne säilyy: `check_id`, `result`, `checked_at`, `findings`, valinnainen `notes` ja tilanteen mukaan `reason`. Tulokset ovat `passed`, `issues_found`, `not_run`, `not_applicable` ja `execution_error`; havaintojen vakavuudet ovat `critical`, `major`, `minor` ja `info`. Tehtävätyypin määritys ratkaisee vaaditut tarkistukset. Puuttuva tarkistustietue ei merkitse onnistumista. Vastaanottaja tarkistaa tarkistusten kattavuuden ja rakenteellisen kelvollisuuden muuttamatta tuottajan tuloksia.

**6. Tuottajan tiedot**

Valinnainen `producer`-objekti sisältää pakollisen `producer_type`-kentän, jos objekti on mukana. Sallitut arvot ovat `human`, `ai`, `software` ja `other`. Valinnaisia kenttiä ovat `producer_id`, `name` ja `version`. Ryhmään ei sisällytetä henkilötietoja, salasanoja, käyttöoikeustunnuksia tai muita salaisuuksia.

**Pakollisuus, tyhjät arvot ja johdonmukaisuus**

- Pakollisen kentän puuttuminen hylkää toimituksen validoinnissa; valinnainen puuttuva tieto jätetään pois.
- Tyhjä taulukko tarkoittaa, ettei tietueita ole; se ei tarkoita tuntematonta tietoa.
- `null` sallitaan vain kentissä, joissa sillä on määritelty merkitys, kuten `period.to`-kentässä.
- Tuntematonta tai arvioimatonta tulosta ei esitetä tyhjänä merkkijonona tai määrittelemättömänä `null`-arvona.
- Tuntemattomat kentät, virheelliset arvot ja ristiriitaiset viittaukset hylätään; vastaanottaja ei korjaa niitä automaattisesti.
- Lähde- ja kanavaviittaukset tarkistetaan toimituksen tunnisteiden ja käytetyn instanssirevision perusteella. Tarkistusyrityksen on viitattava olemassa olevaan lähteeseen ja sen sisältökanavaan.
- Havaintojen kokonaismäärän ja kategoriakohtaisten määrien on vastattava toimitettuja yksittäisiä havaintoja silloin, kun ne toimitetaan.
- Tuottajan tulos, laaduntarkistusten tulokset ja vastaanottajan käsittelytilat pysyvät erillisinä.

Tämä tietomalli ei muuta A6:ssa määriteltyä vastaanottajan ajotietuetta tai tapahtumahistoriaa, A13:n toimituspakettien säilytystä eikä A17:n historiatietojen säilytystä. Rekisterin ulkopuolisten lähteiden rekisteröinti noudattaa A7:ssa määriteltyä ehdotus- ja ylläpitomallia. Tarkat JSON Schema -rakenteet, kenttien koneelliset tyypit, pituus- ja lukumäärärajat sekä validointitestit määritellään myöhemmässä skeema- ja toteutustyössä.


#### 2.6.12 V1-tehtäväluokkien toimitus-, tulos- ja tapahtumasopimus (A21:n täsmennys)

Tämä kohta on kanoninen täsmennys tehtäväluokkien yhteiselle suoritus- ja vastaanottomallille. Se täydentää kohtia 2.2.1, 2.6.1, 2.6.1.1, 2.6.7, 2.6.10 ja 2.6.11. Jos näissä aiemmissa kohdissa on tämän kanssa ristiriitaisia seurantatehtäväkeskeisiä oletuksia, tätä kohtaa sovelletaan. Aiemmat kuuden tietoryhmän toimitusmetatiedot kuvaavat seurantatehtävän toimitusta, eivät ylläpitotehtävän pakollista rakennetta.

**Yhteinen toimituksen ulkokuori.** Molempien tehtäväluokkien toimitus sisältää vähintään schema_version-, task_class-, run_id-, delivery_id-, software_revision- ja instance_revision-tiedot sekä tuottajan tunniste- ja versiotiedot ja luokkakohtaisen tulosobjektin. Vastaanottaja muodostaa ja ylläpitää attempt_id-tunnisteet. Yhteiset tunnisteet ja revisiot tarkistetaan alkuperäistä tehtäväpyyntöä vasten. delivery_id säilyy samana saman toimituksen uudelleenlähetyksissä. Luokkakohtainen tulosobjekti on tyypitetty ja toisensa poissulkeva; väärän luokan kenttiä ei hyväksytä.

**Seurantatehtävän toimitus.** tracking-toimitus käyttää kuuden tietoryhmän mallia, johon kuuluvat tunnisteet ja versiot, tehtävän kuvaus ja period, tuottajan tulos, lähdetarkistukset, havainnot ja laadunvarmistus sekä valinnaiset tuottajatiedot. Seurantatehtävän tulostilat ovat success, partial, no_report ja failed. RSS-itemiä edellytetään vain silloin, kun tehtävätyypin ja tulostilan mukainen raportti on tuotettu; no_report ei tuota RSS-itemiä.

**Ylläpitotehtävän toimitus.** maintenance-toimitus sisältää tehtäväpyynnön mukaiset maintenance_task_id-, maintenance_type_id-, scope- ja trigger-tiedot. Se ei sisällä eikä edellytä topic_id-, task_type-, tracking_id-, period-, history- tai profiles-kenttiä. Ylläpidon tulosobjektissa on vähintään:
- result_status: completed, partial tai failed;
- result_kind: yksi tai useampi tehtävätyypin sallima arvo, kuten analysis, proposal, no_action tai change;
- summary: lyhyt tuloksen yhteenveto;
- observations: rakenteiset havainnot ja niiden kohdeviittaukset;
- proposals: mahdolliset muutosehdotukset, niiden perustelut, vaikutusalue, riskit, palautettavuus ja täsmällinen muutossisältö tai PR-viittaus;
- checks: suoritettujen pakollisten determinististen tarkistusten tunnisteet, tulokset ja todennettavat viitteet;
- approval: tarvittaessa hyväksyntäpyynnön, hyväksynnän tai hylkäyksen viitteet;
- changes: mahdolliset toteutetut muutokset, niiden kohderevisiot ja varmennustulokset.

Tehtävätyypin määritys määrittelee, mitkä tulosobjektin osat ovat pakollisia ja niiden tarkat rakenteet. Tyhjä tai puuttuva tulos ei tarkoita onnistumista. Ylläpitotehtävä voi valmistua no_action-tulokseen ilman muutosehdotusta tai muutosta. Ylläpitotehtävä ei oletusarvoisesti tuota RSS-itemiä eikä sen toimitukseen sovelleta RSS/XML- tai raportin HTML-tarkistuksia. Ylläpidon tuottama PR tai muu muutosehdotus on tuloksen viite, ei RSS-julkaisu.

**Tilojen vastuunjako.** Tuottajan tulos, vastaanottajan toimituskäsittely, tehtävän elinkaari, hyväksyntäpäätös, muutoksen toteutuminen ja ajon kokonaislopputila ovat eri tietoja:
- producer kuvaa tuottajan ilmoittamaa tulosta. Seurantatehtävän arvot ovat success, partial, no_report ja failed; ylläpitotehtävän arvot ovat completed, partial ja failed.
- receiver kuvaa toimituksen vastaanottoa, validointia, hyväksymistä/hylkäämistä ja arkistointia.
- task_lifecycle kuvaa tehtävän tilaa: pending, running, waiting_approval, completed, failed, cancelled tai expired. waiting_approval on ylläpitotehtävissä käytettävä tila.
- approval kuvaa yksittäisen ehdotuksen päätöstä: not_required, pending, approved tai rejected.
- change kuvaa muutoksen tilaa: not_proposed, proposed, not_applied, applied, verified tai failed.
- publication kuvaa RSS-julkaisua. Ylläpitotehtävällä sen tila on not_required, ellei erillinen hyväksytty tehtävätyyppisopimus nimenomaisesti määrittele RSS-julkaisua.
- outcome kuvaa ajon kokonaislopputilaa vastaanottajan näkökulmasta.

Ylläpitotehtävä voi olla completed, vaikka ehdotus olisi hylätty tai sitä ei hyväksyttäisi toteutettavaksi. Hyväksynnän puuttuminen ei itsessään ole tekninen virhe. Ajon lopputilaa ei päätellä pelkästään tuottajan tuloksesta.

**Hyväksynnän ja muutoksen sidonta.** Jokainen hyväksyntää edellyttävä ehdotus yksilöidään pysyvällä proposal_id-tunnisteella. Hyväksyntä kirjataan vähintään proposal_id-, hyväksytyn muutossisällön muuttumattoman tiivisteen (esimerkiksi SHA-256), hyväksytyn Git-commit-SHA:n tai PR:n täsmällisen head-SHA:n, päätöksen, hyväksyjän ja päätösajan avulla. Hyväksyntä koskee vain yksilöityä sisältöä ja revisiota. Ihmishyväksyntä vaaditaan niille muutostyypeille, jotka A20:n toimintataso- ja oikeusrajasäännöt määrittelevät hyväksyntävelvollisiksi. Ennalta valtuutettu, allowlistattu, rajattu ja turvallisesti palautettava muutos voidaan toteuttaa ilman tapauskohtaista ihmishyväksyntää vain, jos tehtävän muuttumaton `resolved_config` sallii kyseisen muutostyypin ja kaikki pakolliset deterministiset tarkistukset onnistuvat. Ylläpito ei voi itse laajentaa sallittujen muutosten joukkoa tai nostaa toimintatasoaan. Jos ehdotus, PR:n head tai hyväksyttävä muutossisältö muuttuu hyväksynnän jälkeen, aiempi hyväksyntä ei kata uutta versiota ja uusi hyväksyntä vaaditaan. Muutoksen toteutus ja sen jälkeinen deterministinen varmennus kirjataan erillisinä tapahtumina. Ensimmäisessä versiossa hyväksyntä toteutetaan toimintatapana: GitHubin Pull Requestia voidaan käyttää ehdotuksen katselmointiin, mutta PR ja hyväksyntäportti eivät ole teknisesti pakollisia eikä haarasuojausta oteta käyttöön. Suora kehitysvaiheen kirjoitus on mahdollinen vain käyttäjän erikseen valtuuttamana. Hyväksyntä on silti sidottava täsmälliseen muutossisältöön ja revisioon, eikä Codex saa hyväksyä omaa ihmishyväksyntää edellyttävää ehdotustaan. GitHub ei teknisesti pakota tätä erottelua ensimmäisessä versiossa. Codexin GitHub-identiteetin erillinen tarkistus ei kuulu ensimmäiseen versioon.

**Yhteinen jono ja uudelleenyritykset.** Yhteinen valintaprosessi käsittelee seurantatehtävien erääntymiset sekä ylläpitotehtävien scheduled-, event- ja manual-käynnistykset. Kelpoisuus ja tehtävän vanheneminen tarkistetaan ennen valintaa. Kun molemmissa luokissa on kelpoisia tehtäviä, valinta vuorottelee luokkien välillä ja noudattaa konfiguroitavaa saman luokan peräkkäisten tehtävien enimmäismäärää; saman luokan sisällä valitaan pisimpään odottanut kelpoinen tehtävä, eikä tehtäväkohtainen määräaika muuta tätä järjestystä; määräaikaa käytetään vain kelpoisuuden ja vanhenemisen tarkistamiseen. Jos toisessa luokassa ei ole kelpoisia tehtäviä, toisen luokan tehtäviä voidaan suorittaa. Uudelleenyritys on sidottu alkuperäiseen tehtävään ja sen run_id-tunnisteeseen, se on rajattu ja idempotentti eikä saa ohittaa muita tehtäviä rajattomasti. Uusi erillinen suoritus saa uuden run_id-tunnisteen. Vanhentunut tehtävä merkitään expired-tilaan eikä sitä käynnistetä.

**Kanoninen tapahtumaluettelo.** Tämä on Aiheseuraimen ensimmäisen version ainoa tapahtumatyyppien luettelo. Kaikki tapahtumat tallennetaan yhteiseen `events.jsonl`-historiaan samalla rakenteella (`event_id`, `run_id`, `sequence`, `event_type`, `occurred_at`, `actor`, `references`, `details`). Luokkakohtaisesti soveltumattomia tapahtumia ei luoda. Tapahtuman nimi on pysyvä tunniste; sen merkitystä ei muuteta jälkikäteen.

| Vaihe | Tapahtumatyyppi | Merkitys ja soveltuvuus |
|---|---|---|
| Tehtävänhallinta | `task_created` | Tehtäväpyyntö tai jonoon otettava tehtävä muodostettiin; molemmat luokat |
| Tehtävänhallinta | `task_queued` | Tehtävä lisättiin yhteiseen jonoon; molemmat luokat |
| Tehtävänhallinta | `task_selected` | Tehtävä valittiin seuraavaksi suoritettavaksi; molemmat luokat |
| Tehtävänhallinta | `task_expired` | Tehtävän kelpoisuus-/vanhenemisaika päättyi ennen käynnistystä; molemmat luokat |
| Ajon käynnistys | `run_created` | Vastaanottaja loi kanonisen ajon ja `run_id`-tunnisteen; molemmat luokat |
| Ajon käynnistys | `task_issued` | Tehtäväpyyntö asetettiin tuottajan noudettavaksi; molemmat luokat |
| Ajon käynnistys | `run_started` | Tehtävän varsinainen suoritus alkoi; molemmat luokat |
| Ajon määräaika | `producer_deadline_reached` | Tuottajan toimitusmääräaika umpeutui; molemmat luokat |
| Toimitus | `delivery_received` | Vastaanottaja vastaanotti toimituksen; molemmat luokat |
| Toimitus | `delivery_digest_verified` | Toimituksen tiiviste ja eheys tarkistettiin; molemmat luokat |
| Toimitus | `delivery_duplicate_detected` | Aiemmin vastaanotettu sama toimitus tunnistettiin; molemmat luokat |
| Toimitus | `delivery_conflict_detected` | Sama toimitustunniste havaittiin ristiriitaisella sisällöllä; molemmat luokat |
| Validointi | `validation_started` | Vastaanottajan validointi alkoi; molemmat luokat |
| Validointi | `validation_passed` | Pakolliset vastaanottotarkistukset läpäistiin; molemmat luokat |
| Validointi | `validation_failed` | Vähintään yksi pakollinen vastaanottotarkistus epäonnistui; molemmat luokat |
| Vastaanottopäätös | `delivery_accepted` | Toimitus hyväksyttiin jatkokäsittelyyn; molemmat luokat |
| Vastaanottopäätös | `delivery_rejected` | Toimitus hylättiin; molemmat luokat |
| Uudelleenyritys | `retry_scheduled` | Rajattu saman suorituksen tekninen uudelleenyritys aikataulutettiin; molemmat luokat |
| Uudelleenyritys | `retry_started` | Tekninen uudelleenyritys aloitettiin; molemmat luokat |
| Julkaisu | `publication_started` | RSS-julkaisun käsittely alkoi; tracking, jos julkaisu vaaditaan |
| Julkaisu | `publication_committed` | RSS-item tallennettiin julkaisuhaaraan; tracking, jos julkaisu vaaditaan |
| Julkaisu | `publication_verified` | RSS-julkaisun sisältö ja saatavuus varmennettiin; tracking, jos julkaisu vaaditaan |
| Julkaisu | `publication_failed` | RSS-julkaisu tai sen varmennus epäonnistui; tracking, jos julkaisu vaaditaan |
| Arkistointi | `delivery_archived` | Hyväksytty toimitus arkistoitiin; molemmat luokat |
| Arkistointi | `inbox_cleanup_completed` | Inboxin sallittu siivous valmistui; molemmat luokat |
| Ajon päättäminen | `run_completed` | Ajon vastaanottajakäsittely valmistui; molemmat luokat |
| Ajon päättäminen | `run_failed` | Ajon vastaanottajakäsittely päättyi epäonnistumiseen; molemmat luokat |
| Ylläpidon analyysi | `maintenance_started` | Ylläpitotyön analyysi/suoritus alkoi; maintenance |
| Ylläpidon analyysi | `maintenance_observation_recorded` | Ylläpidon havainto kirjattiin; maintenance |
| Ehdotus | `maintenance_proposal_created` | Muutosehdotus luotiin; maintenance |
| Ehdotus | `maintenance_approval_requested` | Ehdotus siirrettiin hyväksyntää odottavaksi; maintenance |
| Hyväksyntä | `maintenance_approved` | Ehdotus hyväksyttiin täsmälliselle sisällölle/revisiolle; maintenance |
| Hyväksyntä | `maintenance_rejected` | Ehdotus hylättiin; maintenance |
| Muutos | `maintenance_change_applied` | Sallittu muutos toteutettiin; maintenance |
| Muutos | `maintenance_check_completed` | Muutoksen pakollinen deterministinen tarkistus valmistui; maintenance |
| Muutos | `maintenance_change_verified` | Muutoksen jälkivarmennus onnistui; maintenance |
| Ylläpidon päättäminen | `maintenance_completed` | Ylläpitotehtävän oma suoritus valmistui; maintenance |
| Ylläpidon päättäminen | `maintenance_failed` | Ylläpitotehtävän suoritus epäonnistui; maintenance |
| Säilytyksen hallinta | `retention_exception_set` | Säilytyspoikkeus asetettiin; kun soveltuu |
| Säilytyksen hallinta | `retention_exception_released` | Säilytyspoikkeus vapautettiin; kun soveltuu |
| Säilytyksen hallinta | `managed_artifact_deleted` | Hallittu artefakti poistettiin hyväksytyn säilytyssäännön mukaisesti; kun soveltuu |

Tapahtumat ovat havaintoja tapahtuneista vaiheista, eivät ennakoivia tiloja. Esimerkiksi hyväksyntäpyyntö ei ole hyväksyntä, muutoksen soveltaminen ei ole sen varmennus, eikä ylläpitotehtävän valmistuminen tarkoita ehdotuksen hyväksymistä tai muutoksen toteutumista. Jokainen ylläpidon hyväksyntä- ja muutostapahtuma viittaa tarvittaessa `proposal_id`-tunnisteeseen ja täsmälliseen hyväksyttyyn/toteutettuun revisioon. Tapahtuman `details`-objektin kentät ja pakollisuus määritellään myöhemmässä skeematyössä tapahtumatyypin mukaan.

**Tehtävän elinkaari ja ehdotuksen erillinen käsittely.** `waiting_approval` on tehtävän elinkaaritila vain silloin, kun tehtäväpyynnön määritelty tavoite sisältää hyväksyntää edellyttävän toimenpiteen eikä tehtävän omaa suoritusta voida päättää ennen päätöstä. Jos ylläpitotehtävän analyysi ja ehdotuksen valmistelu on valmis ja tulos toimitettu, tehtävä voidaan merkitä `completed`-tilaan, vaikka ehdotuksen hyväksyntätila olisi edelleen `pending`. Tällöin hyväksyntä ja mahdollinen myöhempi muutoksen toteutus jatkavat ehdotuksen omaa elinkaarta, eivätkä pidä tehtävää tai aktiivisen tehtävän paikkaa avoinna. Hylätty ehdotus ei muuta valmiin analyysitehtävän tulosta epäonnistumiseksi. Jos tehtävätyyppi nimenomaisesti edellyttää hyväksynnän jälkeistä toteutusta osana samaa tehtävää, tehtävä pysyy `waiting_approval`-tilassa päätökseen asti. Tehtävän tila, ehdotuksen hyväksyntä, muutoksen tila ja ajon lopputila tallennetaan aina erikseen.


**Vastaanoton tarkistukset.** Kaikille tehtäväluokille tarkistetaan yhteiset tunnisteet, revisiot, tehtäväluokan ja tehtäväpyynnön vastaavuus, viittausten eheys, toimituksen eheys, tietoluokat sekä pakolliset deterministiset ja tietoturvatarkistukset. tracking-toimitukselle suoritetaan lisäksi seurantatehtävän metatieto-, lähde-, havainto-, laadunvarmistus- ja RSS-tarkistukset. maintenance-toimitukselle suoritetaan ylläpitotuloksen, ehdotusten, hyväksyntäviitteiden, muutosten, oikeusrajojen ja tehtävätyypin pakollisten tarkistusten validointi. Ylläpitotehtävälle ei sovelleta seurantajakson, lähdehavaintojen tai RSS-itemin pakollisuutta. Puuttuva, epäonnistunut tai aikakatkaistu pakollinen deterministinen tarkistus estää pysyvän muutoksen; tarkistussääntöjä ei saa alentaa tai ohittaa.

**Ensimmäisen version rajaus.** Ensimmäisessä versiossa on yksi raportintuottaja ja yksi aktiivinen tehtävä. Rinnakkaista ylläpitojonoa, erillistä hyväksyntäpalvelua tai automaattista promptien käyttöönottoa ei toteuteta. Codexin GitHub-identiteetin erillinen tarkistus jätetään pois. Tämä rajaus ei poista ihmisen hyväksyntää edellyttävien muutosten teknistä hyväksyntäporttia, tehtäväkohtaisia oikeusrajoja, auditointia eikä pakollisia deterministisiä tarkistuksia.


#### 2.6.13 Yleiskäyttöiset v2-toimitus- ja ajotietosopimukset

V1:n kuuden tietoryhmän toimitusmalli ja A21:n tehtäväluokkakohtaiset toimitus- ja tapahtumamallit säilyvät historiallisten ja nykyisten tracking-/maintenance-ajojen sopimuksina. Niitä ei laajenneta production-luokan kentillä eikä muuteta yhteensopimattomiksi.

V2:n kanoninen suunnitteluratkaisu on dokumentissa [Yleiskäyttöiset v2-toimitus- ja ajotietosopimukset](v2-toimitus-ja-ajotietosopimukset.md), ja sen suunnittelutiketti [#312](https://github.com/mikknikk/aiheseurain/issues/312) on valmis. V2 määrittelee kaikille kolmelle tehtäväluokalle yhteisen toimituksen ulkokuoren, luokkakohtaiset tulokset, 0..N artefaktit, 0..N julkaisupyyntöä, kanonisen run-tietueen sekä append-only-tapahtumahistorian. V2-toimitusskeema ja sen viittaustarkistin (#313) sekä kanoninen run- ja tapahtumaskeema esimerkkeineen ja viittaustarkistimineen (#314) on toteutettu ja testattu. Lähtörevisiot erotetaan toimituscommitin artefaktirevisiosta: vastaanottaja vertaa toimituksen software_revision- ja instance_revision-arvoja run-snapshotiin sekä artefaktien revision-arvoja toimituksen deliveries[].revision-arvoon. V1-skeemat säilyvät rinnalla. Seuraava työ on v2-tuottajan ohjeiden ja vastaanoton suunnittelu; skeemojen olemassaolo ei vielä ota v2-käsittelyä käyttöön.

Tuottajan toimitus ja vastaanottajan run-tietue pysyvät erillisinä. Tuottaja ilmoittaa tuloksensa ja artefaktit; vastaanottaja validoi, arkistoi, hyväksyy tai hylkää toimituksen ja ylläpitää julkaisu- sekä ajotiloja. Julkaisupyyntö viittaa artefakteihin ja määrityksen julkaisukohteisiin. RSS on yksi adapteri muiden joukossa; yleinen toimitus ei edellytä RSS-itemiä.

V2-skeemat lisätään rinnakkaisina. V1-historiaa ei migroida eikä kirjoiteta uudelleen. Toteutusjärjestys on:
1. v2-toimitusskeema ja artefaktien/julkaisupyyntöjen validointi;
2. v2-run- ja tapahtumaskeemat;
3. tuottajan v2-prompti ja ohjeviittaukset;
4. v2-vastaanotto, artefaktien arkistointi ja tietoturvaportit;
5. julkaisuadapterit ja varmennus;
6. v2-jonotus ja production-tehtävien suoritusohjaus.

Nykyinen vaihe 6 on valmis v1-mallille. Sen v2-laajennusta ei toteuteta ennen kuin v2-toimitus- ja run-sopimukset, tuottajan v2-ohjeet sekä vastaanotto- ja julkaisuketju pystyvät käsittelemään koko tehtävän elinkaaren. Nykyinen v1-jono ja sen ajastukset säilyvät ennallaan.


#### 2.6.14 Yleiskäyttöinen v2-tuottajaprompti

V2-tehtäväpyyntöä ja v2-toimitusta varten määriteltiin yleiskäyttöisen tuottajapromptin vastuut dokumentissa [v2-tuottajapromptin suunnitelma](v2-tuottajapromptin-suunnitelma.md). Suunnittelutiketti [#315](https://github.com/mikknikk/aiheseurain/issues/315) on valmis.

Ehdotettu pysyvä tunniste on `aiheseurain-general-producer`, tiedostopolku `prompts/producer/aiheseurain-general-producer/v2.0.0.txt` ja yhteensopivuus tehtäväpyyntö- ja toimitusmetatietoversioiden 2.0.0 kanssa. Prompti käsittelee tracking-, production- ja maintenance-luokat, muodostaa yleiset artefaktit ja julkaisupyynnöt eikä julkaise itse.

Promptien rekisteri on tällä hetkellä tyhjä eikä kanonisia promptitekstejä ole lisätty. Promptitekstin ja rekisteritietueen luonti on erotettu tikettiin [#316](https://github.com/mikknikk/aiheseurain/issues/316), joka odottaa käyttäjän nimenomaista hyväksyntää. Ajastettua tehtävää, käynnistyspromptia tai kohdekeskustelua ei muuteta.


### 2.7 Jaettava ohjelmisto ja erilliset instanssit

Aiheseurain suunnitellaan alusta lähtien julkiseksi, jaettavaksi ohjelmistoksi, jonka käyttäjäkohtaiset instanssit ovat siitä erillisiä. Ohjelmiston ja instanssin erottaminen on arkkitehtuurin perusratkaisu, ei myöhempään monen käyttäjän palvelualustaan varautuva lisäominaisuus.

- **Ohjelmistorepo** sisältää yhteisen, uudelleenkäytettävän ohjelmiston: yleisen toimintalogiikan, GitHub Actions -työnkulut, yhteiset skeemat ja tietosopimukset, käyttöliittymien yhteisen toteutuksen, testit sekä kehittäjä- ja käyttöönottodokumentaation. Ohjelmistorepon tulee soveltua jaettavan ohjelmistoversion julkaisemiseen.
- Kaikki instanssirepositoriossa tarvittavat GitHub Actions -työnkulut ja muu suoritettava tai ylläpidettävä ohjelmistokoodi pidetään saatavilla ohjelmistorepositoriossa. Ohjelmistorepo on niiden jaettavan lähdekoodin ja versioidun jakelun ensisijainen lähde; instanssirepoon ei ylläpidetä dokumentoimattomia rinnakkaisia kopioita yhteisestä ohjelmistosta.
- Instanssin Actions-työnkulut voivat kutsua ohjelmistorepon uudelleenkäytettäviä työnkulkuja tai ladata ohjelmistoreposta tarvittavan koodin. Käytetty ohjelmistoversio lukitaan täsmälliseen, muuttumattomaan Git-commit-SHA:han; liikkuvaa haaraa, kuten `main`, tai pelkkää muuttuvaa tagia ei käytetä suorituksen ohjelmistoversion yksilöintiin. Ohjelmistorepon uusi julkaisu ei muuta instanssin käytössä olevaa versiota ilman ylläpitäjän hallitsemaa päivitystä. Ohjelmiston lataamiseen annetaan vain tarvittava lukuoikeus, eikä koodin hakeminen itsessään edellytä ohjelmistorepon kirjoitusoikeutta.
- Ohjelmistorepo sisältää täsmälliset asennus-, käyttöönotto-, päivitys- ja palautusohjeet. Ohjeissa kuvataan, miten instanssin käynnistystyönkulut ja asetukset liitetään yhteiseen toteutukseen, miten ohjelmistoversio lukitaan ja päivitetään sekä miten aiempaan tunnettuun versioon palataan. Ohjeissa yksilöidään yhteensopivat ohjelmisto- ja instanssiversiot sekä tarvittavat asetukset ja käyttöoikeudet.
- **Instanssirepo** sisältää yhden käyttöönoton omat tiedot ja asetukset: aiheet ja seurantatehtävät, määritysprofiilit, lähderekisterit, instanssin käyttöönottokohtaiset asetukset ja tila sekä kyseisen instanssin RSS-syötteet ja raportti- ja ajohistoria. Instanssirepo ei ole yhteisen ohjelmiston lähdekoodin tai julkaisuversion ensisijainen säilytyspaikka.
- Ohjelmiston ja instanssin välinen raja määritellään versioitujen, dokumentoitujen rajapintojen ja tietosopimusten avulla. Ohjelmisto ei saa olettaa, että instanssin määritykset, lähderekisterit, ajotiedot tai RSS-tiedostot sijaitsevat samassa repositoriossa tai ohjelmistokoodin suhteellisissa poluissa.
- Instanssi käyttää nimenomaisesti valittua ohjelmistoversiota. Uuden ohjelmistoversion julkaiseminen ei päivitä instanssia automaattisesti; instanssin ylläpitäjä päättää päivityksestä ja sen ajankohdasta. Käytössä oleva versio on voitava jäljittää.
- Ensimmäinen toteutus pysyy yksinkertaisena: yksi instanssi, yksi raportintuottaja ja sarjallinen tehtävänkäsittely. Tämä ratkaisu ei edellytä monen instanssin keskitettyä palvelua, monivuokraaja-arkkitehtuuria, käyttäjähallintapalvelua tai rinnakkaisten raportintuottajien varausmekanismia.
- **Valvomo ja RSS-lukija** ovat instanssikohtaisia palvelunäkymiä. Niiden yhteinen lähdekoodi, käyttöliittymäkomponentit ja yleinen toiminnallisuus kuuluvat ohjelmistorepoon. Instanssikohtaiset aiheet, asetukset, raportit, RSS-syötteet, ajotiedot ja muut näytettävät tiedot kuuluvat instanssirepoon.
- **Etusivu** kuuluu yhteiseen käyttöliittymätoteutukseen. Se toimii Pages-sivuston aloitusnäkymänä ja tarjoaa selkeät siirtymät Valvomoon, RSS-lukijaan ja projektin keskeisiin tietoihin. Etusivun sisältö pidetään instanssiriippumattomana; instanssikohtaisia aiheita, raportteja tai syötteitä ei kovakoodata siihen.
- Käyttöliittymien on saatava instanssin tiedot määritellyn rajapinnan tai tietosopimuksen kautta. Yhteinen käyttöliittymäkoodi ei saa sisältää yhden instanssin aiheita, syötteitä, raportteja tai muita instanssikohtaisia arvoja kovakoodattuina.
- Ensimmäisessä versiossa sekä Valvomo että RSS-lukija julkaistaan julkisina ilman kirjautumista tai käyttöoikeusjärjestelmää. Tämä on mahdollista, koska ensimmäisen version käyttötarkoitukseen ei kuulu salaisten tai yksityisten tietojen käsittely.
- Julkisen Valvomon ja RSS-lukijan käyttämät tiedostot, rajapinnat ja selaimelle toimitettava sisältö eivät saa sisältää salaisuuksia, käyttöoikeustunnuksia, yksityisiä tietoja tai muuta luottamuksellista sisältöä. Tietojen piilottaminen pelkästään käyttöliittymän esitystasolla ei riitä.
- Jos myöhempi käyttötarve edellyttää luottamuksellisen tiedon käsittelyä, tietojen erottelu ja käyttöoikeuksien tekninen toteutus suunnitellaan erikseen ennen tällaisen tiedon käyttöönottoa.
- Ohjelmisto- ja instanssirepositorioiden nimet on määritelty: ohjelmistorepo on `mikknikk/aiheseurain` ja ensimmäinen instanssirepo `mikknikk/aiheseuranta`. Ensimmäisessä versiossa ohjelmiston käyttö kiinnitetään muuttumattomaan commit-SHA:han, mutta GitHub Releases -julkaisuja, Release-artefakteja tai niiden julkaisu- ja päivitystyönkulkua ei toteuteta. GitHub Releases -jakelumalli arvioidaan myöhemmässä versiossa.

#### Valvomon näkymät ja toimintaperiaatteet (A15)

Valvomo on ensimmäisessä versiossa staattinen, julkinen ja vain luku -käyttöliittymä. Se käyttää instanssille valmisteltuja julkisia tietoja; GitHub Pagesiin julkaistaan vain käyttöliittymän tarvitsemat hyväksytyt tiedot. Raakoja toimituspaketteja tai sisäisiä arkistotiedostoja ei julkaista sellaisinaan. Käyttöliittymässä ei ole GitHub-kirjoitustunnuksia eikä toimintoja, joilla voisi muuttaa aiheita, määrityksiä, aikatauluja tai automaatioita.

Valvomossa on neljä pääosiota: yleiskatsaus, aiheet, ajohistoria ja ylläpito. Lähdekattavuus ja lähdetilastot sisältyvät edelleen yleiskatsaukseen, aiheiden tietoihin ja ajokohtaisiin näkymiin; ylläpito on erillinen toiminnallinen näkymä, ei yleinen analytiikkanäkymä.

**Yleiskatsaus** näyttää tietojen viimeisimmän päivitysajan ja ajantasaisuuden, käynnissä olevan ajon ja sen vaiheen, seuraavaksi ajettavan aiheen ja arvioidun ajankohdan, viimeisimmät onnistuneet ja epäonnistuneet ajot, merkittävät virheet ja poikkeamat sekä tiiviin lähteiden toimivuusyhteenvedon. Lisäksi se näyttää älykkään ylläpidon viimeisimmän tehtävän ja tuloksen, seuraavan suunnitellun ylläpitotehtävän, käsittelyä odottavien ehdotusten ja hyväksyntää odottavien muutosten määrät sekä mahdolliset ylläpidon nostamat ongelmat. Vanhentunutta tietoa ei esitetä ajantasaisena. Käynnissä oleva ajo tai ylläpitotehtävä näytetään vain tuoreen ja todennettavan käynnissäolomerkinnän perusteella.

**Aiheet**-näkymä näyttää kaikki instanssissa määritellyt aiheet, myös passiiviset. Aiheesta esitetään nimi ja tunniste, aktiivisuus, viimeisin ajo ja sen tulos, viimeisin onnistunut ajo, seuraava suunniteltu ajo sekä aiheeseen liittyvät tehtävätyypit. Listaa voi hakea nimen tai tunnisteen perusteella, suodattaa aktiivisuuden ja tilan mukaan sekä järjestää nimen, viimeisimmän ajon tai seuraavan ajoajan mukaan. Aihekohtaisesta näkymästä pääsee kyseisen aiheen ajohistoriaan valmiiksi suodatettuna.

Aiheen alla Valvomo näyttää kaikki siihen liittyvät **seurattavat yhdistelmät** erillisinä kohteina. Yhdistelmä yksilöidään pysyvällä `tracking_id`-tunnisteella, ja sen tiedoissa näytetään vähintään tehtävätyyppi, käytetyt profiilit, aktiivisuus, yhdistelmäkohtainen suoritusväli, viimeisin ajo ja tulos, viimeisin onnistuminen sekä seuraava suunniteltu ajo. Yhdistelmän näkymästä pääsee sen omaan ajohistoriaan ja lähdekattavuuteen. Valvomo ei sekoita saman aiheen eri `tracking_id`-tunnisteilla määriteltyjen yhdistelmien tilatietoja.

**Ajohistoria** näyttää suoritukset aikajärjestyksessä. Ajokohtaisia tietoja ovat `run_id`, `tracking_id`, aihe, tehtävätyyppi, käytetyt profiilit, seuranta-aikaväli, aloitus- ja päättymisaika, raportintuottajan ilmoittama tulos, vastaanottajan käsittelytulos, raportin ja julkaisun tila, lähdekattavuus sekä mahdolliset virheet. Historiaa voi suodattaa `tracking_id`-tunnisteen, aiheen, tehtävätyypin, ajanjakson, ajotunnisteen, vastaanottajan tuloksen, julkaisutilan ja virheiden perusteella. Ajon yksityiskohdissa tapahtumat esitetään aikajärjestyksessä: käynnistyminen ja määräajat, lähde- ja sisältökanavatarkistukset, tuottajan tulos ja laaduntarkistukset, vastaanotto ja validointi, hyväksyminen tai hylkääminen sekä julkaisun varmennus. Tapahtumahistoriaa ei korvata viimeisimmän tilannekuvan perusteella. Tuottajan tulos ja vastaanottajan käsittelytulos pidetään erillisinä.

**Lähdekattavuus ja lähdetilastot** esitetään yleiskuvassa tiivistelmänä ja suodatettavina lähde- ja sisältökanavakohtaisina tilastoina sekä ajokohtaisessa näkymässä kyseisen ajon lähdekattavuutena ja tarkistusyrityksinä. Näytettäviä tietoja ovat tarkistusyritysten määrä, onnistumiset ja epäonnistumiset, onnistumisaste nimittäjineen, viimeisin onnistuminen ja epäonnistuminen, kehityssuunta sekä tarkistamista edellyttävät huomautukset. Laskenta noudattaa A8:ssa hyväksyttyä mallia; käyttöliittymä ei muodosta siitä poikkeavia tunnuslukuja. Huomautukset ovat ylläpitäjän arviointipyyntöjä eivätkä muuta lähderekisteriä automaattisesti.

**Ylläpito**-näkymä näyttää ylläpitotehtävien tilat ja historian, käynnissä olevat ja jonossa olevat ylläpitotehtävät, uusien lähteiden etsinnän tulokset ja lähde-ehdotukset, lähteiden arvioinnit, tilasto- ja eheystarkastusten havainnot, dokumentaatiota ja toimintaa koskevat ehdotukset sekä ihmisen hyväksyntää odottavat muutokset. Ehdotuksesta näytetään vähintään kohde, nykyinen ja ehdotettu tila tai muutos, perustelut, lähteet ja muu näyttö, vaikutukset, riskit ja epävarmuudet, determinististen tarkistusten tulokset sekä palautettavuus. Näkymä erottaa havainnon, ehdotuksen, ihmisen hyväksynnän ja toteutetun muutoksen toisistaan. Se näyttää myös ehdotuksen käsittelytilan ja linkin GitHubin vastaavaan Pull Requestiin tai muuhun hyväksyntätietueeseen.

Ensimmäisessä versiossa Valvomo pysyy staattisena ja vain luku -käyttöliittymänä: ehdotusta ei voi hyväksyä tai hylätä Valvomossa. Ihminen tarkastaa ehdotuksen GitHubissa. Hyväksyntä sidotaan täsmälleen tarkastettuun muutosehdotuksen revisioon/commit-SHA:han; jos ehdotuksen sisältö muuttuu hyväksynnän jälkeen, vanha hyväksyntä ei kelpaa muuttuneelle sisällölle. Hyväksyntä, hylkäys, toteutus ja tarkistusten tulokset kirjataan erillisinä tapahtumina. Myöhemmässä A19:n mukaisessa tunnistautumista ja käyttöoikeuksia edellyttävässä vaiheessa hyväksyntä voidaan tuoda myös Valvomoon, mutta hyväksyntä käsitellään palvelinpuolella ja sidotaan edelleen täsmälliseen muutokseen.

Päänavigaatiossa ovat Yleiskatsaus, Aiheet, Ajohistoria ja Ylläpito. Vakaa URL-rakenne on:

```text
/
 /topics/
 /topics/{topic_id}/
 /runs/
 /runs/{run_id}/
 /maintenance/
 /maintenance/{maintenance_task_id}/
 /maintenance/proposals/{proposal_id}/
 /#sources
```

Suodatusvalinnat tallennetaan URL-parametreihin, jotta näkymiä voi jakaa linkkeinä ja selaimen edellinen- ja seuraava-toiminnot säilyvät käyttökelpoisina. Ylläpidon tehtävä- ja ehdotuskohtaisilla osoitteilla voi avata yksittäisen käsittelykokonaisuuden suoraan. Navigoinnin tila on ilmaistava ohjelmallisesti.

Tietoja päivitetään sivun latautuessa tai käyttäjän käynnistämällä päivityksellä. Ensimmäisessä versiossa ei käytetä jatkuvaa kyselyä eikä reaaliaikaista yhteyttä. Näkymä kertoo tietojen muodostamis- tai päivitysajan. Puuttuvat, vanhentuneet, ristiriitaiset, latautuvat ja virheelliset tiedot esitetään erikseen ja ymmärrettävästi.

**Saavutettavuuden ja testauksen periaate koskee koko Aiheseurainta**, ei vain Valvomoa. Koko järjestelmä suunnitellaan mahdollisimman saavutettavaksi, ja WCAG 2.2 AAA on pitkän aikavälin tavoite. Vaatimustenmukaisuutta ei kuitenkaan väitetä ilman riittävää testausta.

Ensimmäisessä versiossa kehityksessä ja CI-testauksessa priorisoidaan ominaisuuksia, jotka voidaan toteuttaa ja todentaa automaattisesti:
- semanttinen HTML, asianmukainen otsikkorakenne ja sivun kielimääritys;
- käyttöliittymäelementtien ohjelmalliset nimet ja tarpeellisten kuvien vaihtoehtoiset tekstit;
- tekstin ja taustan kontrastit sekä väristä riippumattomat tila- ja virheilmoitukset;
- responsiivisuus eri näyttöleveyksillä sekä tekstin suurentaminen ja zoomaus;
- HTML-rakenteen, linkkien ja muiden teknisten ominaisuuksien validointi;
- automaattiset saavutettavuustarkistukset osana käyttöliittymän CI-testejä.

Näppäimistö- ja ruudunlukijakäytön käytännön testaaminen, kohdistuksen manuaalinen arviointi ja avustavien teknologioiden yhteensopivuuden käytännön testaaminen huomioidaan toteutuksessa, mutta niitä ei aseteta ensimmäisen version automaattisiksi hyväksymisehdoiksi, koska niiden luotettava todentaminen edellyttää tässä kehitysympäristössä puuttuvaa manuaalista testausta tai erityistä ympäristöä. Toteutusratkaisuilla ei kuitenkaan saa tietoisesti heikentää näitä ominaisuuksia; käytetään mahdollisuuksien mukaan vakiintuneita saavutettavia HTML-rakenteita ja komponentteja. Testausraporteissa erotetaan automaattisesti tarkistetut ominaisuudet, tarkistamatta jääneet ominaisuudet ja havaitut puutteet.

Automaattisten testien tulee lisäksi kattaa näkymien tietosisältö ja toiminta, suodatus ja järjestäminen, URL-tilan säilyminen, puuttuvat ja vanhentuneet tiedot, ristiriitatilanteet sekä tyhjät, lataus- ja virhetilat. Näyttöleveyksiä ja zoomausta testataan automaattisesti soveltuvissa selaintesteissä.

#### Julkisten sisältöjen tietoturvatarkistukset (A16)

Tietoturvatarkistukset kattavat koko julkisen instanssirepositorion ja GitHub Pages -julkaisuketjun, eivät vain Valvomon käyttöliittymää. Tarkistusten piiriin kuuluvat ohjelmistokoodi ja julkiset määritykset, aiheet ja seurattavat yhdistelmät, tehtäväpyynnöt ja niiden ratkaistut määritykset, lähderekisterit ja lähde-ehdotukset, ajotiedot ja tapahtumahistoria, raportit, RSS-syötteet, Valvomolle muodostettavat aineistot sekä muut julkaistavat tiedostot ja metatiedot. Myös tuotetut raportit ja muut generoidut artefaktit tarkistetaan ennen niiden julkaisemista.

Ensimmäinen versio ei käsittele salaisuuksia eikä yksityisiä tai luottamuksellisia tietoja. Julkinen instanssirepositorio, sen kaikki haarat ja Git-historia ovat julkisia. Tarkistus ei voi peruuttaa commitin julkisuutta, jos tieto on jo kirjoitettu julkiseen repositorioon. Tarkistusten tehtävänä on havaita virheelliset toimitukset ja estää niiden eteneminen Pages-julkaisuun. Jos salaisuus päätyy julkiseen repositorioon, tunniste on mitätöitävä tai vaihdettava välittömästi; tiedoston tai commitin poistaminen ei yksin tee paljastunutta tunnistetta turvalliseksi.

Automaattiset tarkistukset muodostuvat toisiaan täydentävistä menetelmistä:
- tunnettujen salaisuusmallien tunnistus ja tiedostokohtaiset tietoluokkatarkistukset;
- julkisten tiedostojen ja hakemistojen sallittujen sijaintien allowlist;
- JSON- ja JSONL-aineistojen rakenteisten yksityiskenttien tunnistus sekä skeema- ja muotovalidointi;
- henkilötietokuvioiden ja yksityisverkon URL-osoitteiden tunnistus;
- Git-historian tarkistus, jotta nykyisestä tiedostosta poistettu sisältö ei jää huomaamatta aiempiin committeihin;
- ohjelmiston ja instanssin riippuvuusmanifestien sekä GitHub Actions -työnkulkujen tarkistus;
- generoitujen julkaisuartefaktien tarkistus niiden lopullisessa muodossa ja tiivisteiden varmennus.

Löydökset luokitellaan seuraavasti:
- **critical:** todennäköinen salaisuus tai käyttöoikeustunniste; julkaisu estetään;
- **high:** henkilötieto tai luottamuksellinen sisältö; julkaisu estetään;
- **warning:** epäilyttävä osuma, jonka luonne ei ole automaattisesti varma; julkaisu odottaa manuaalista arviointia;
- **note:** muu huomionarvoinen mutta ei suoraan estävä riski; löydös kirjataan.

Tarkistuksen epäonnistuminen, aikakatkaisu tai tuloksen puuttuminen ei merkitse onnistumista: julkaisua ei jatketa, jos pakollista tarkistusta ei voida suorittaa tai sen tulosta ei voida luotettavasti tulkita. Epäilyttävää sisältöä ei poisteta, korjata tai muokata automaattisesti.

Julkaisuketjun pakollinen järjestys on:
1. muutoksen tai uuden raporttitoimituksen vastaanotto;
2. rakenteisten tiedostojen ja skeemojen validointi;
3. koko julkisen instanssirepositorion Git-historian, haarojen ja polkujen tarkistus;
4. riippuvuuksien ja GitHub Actions -määritysten tarkistus;
5. lopullisten staging-payloadien tietosisällön ja tiivisteiden tarkistus;
6. onnistuneiden tulosten kirjaaminen kanoniseen arkistohistoriaan;
7. julkinen main-kirjoitus vain, jos kaikki tarkistukset onnistuvat ja tarkistetut haararevisiot eivät ole muuttuneet;
8. Pages-artifaktin rakentaminen, sen täsmällisen tiedostojoukon, sisällön ja tiivisteiden uusi tarkistus sekä tuloksen kirjaaminen;
9. Pages-deploy vain onnistuneen toisen tarkistuksen jälkeen.

Samat pakolliset tarkistukset koskevat jokaista julkaisupolkua. Mikään vaihtoehtoinen tai manuaalinen julkaisupolku ei saa ohittaa niitä. Nykyinen Pages-rakennin sallii julkisina tiedostoina HTML-, HTM- ja XML-muodot. JSON-aineistot validoidaan rakenteisesti ja skannataan repositorion historiatarkistuksessa, mutta niitä ei nykyinen Pages-rakennin julkaise.

A16:n tekninen toteutus on jaettu seuraaviin GitHub-issueihin:

- [#330](https://github.com/mikknikk/aiheseurain/issues/330): julkisen instanssirepositorion, sallittujen julkaisupolkujen ja koko Git-historian tietoturvaskannaus.
- [#331](https://github.com/mikknikk/aiheseurain/issues/331): ohjelmisto- ja instanssirepositorion riippuvuuksien sekä GitHub Actions -työnkulkujen tietoturvatarkistus.
- [#332](https://github.com/mikknikk/aiheseurain/issues/332): lopullisten julkaisuartefaktien tarkistus sekä kaikkien A16-tulosten kytkentä pakolliseksi, fail-closed-julkaisuportiksi ennen julkista main-kirjoitusta ja Pages-deployta.

#330–#332 on toteutettu ja suljettu. Julkaisutyönkulku suorittaa ennen main-kirjoitusta kolmen instanssihaaran Git-historian ja allowlistin tarkistuksen, molempien repositorioiden riippuvuus- ja Actions-määritystarkistuksen, pip-auditin sekä lopullisten staging-payloadien skannauksen. Onnistunut tulos kirjataan kanoniseen `publication_validated`-tapahtumaan ja sidotaan julkaisutunnisteeseen, ohjelmisto- ja instanssirevisioihin, haarojen kärki-SHA-tunnisteisiin, tarkistusraportteihin, julkaisumanifestiin ja lopullisen tiedoston tiivisteeseen. Haarojen kärjet tarkistetaan uudelleen ennen main-kirjoitusta ja main-push on CAS-suojattu.

Main-kirjoituksen ja arkistoon kirjaamisen jälkeen Pages-artifakti tarkistetaan uudelleen: tiedostojoukon on vastattava manifestia täsmälleen, jokaisen tiedoston SHA-256-tiivisteen on täsmättävä ja myös generoitu `index.html` skannataan. Toinen kanoninen `publication_validated`-tapahtuma kirjataan ennen Pages-artifaktin latausta ja deployta. Pages-vaihe vaatii saman julkaisu-, ohjelmisto- ja instanssirevision `pre_main`-tarkistuksen sekä vastaavan artefaktitiivisteen. RSS:n useat samaan polkuun kohdistuvat julkaisut sidotaan lopullisen aggregaattitiedoston tiivisteeseen. Portin tulos on idempotentti; uusi haararevisio tai raporttijoukko tuottaa uuden tarkistustapahtuman.

Toteutuksen skannerit, raportit, porttitapahtuman skeema, testit ja fail-closed-rajaukset on kuvattu dokumentissa [A16 – tietoturvatarkistus](a16-security-audit.md). Instanssirepon oma historiatarkistus on määritetty `push`- ja manuaalikäynnistykseen. Julkaisukohtainen A16-portti skannaa aina kaikki kolme instanssihaaraa ennen julkista kirjoitusta. Julkaisukohtainen portti suoritetaan, kun julkaisumanifestissa on julkaistavaa sisältöä; tyhjä jono säilyy no-op-toimintona.

Ohjelmistorepositorion A16:n kohdennetut testit ja koko yksikkö- ja sopimustestikokonaisuus läpäisivät CI:n. Portti on kytketty julkaisuun, mutta sen todellinen suoritus aidolla hyväksytyllä V2-toimituksella odottaa ensimmäistä tällaista toimitusta. A16 ei itsessään hyväksy ensimmäistä V2-julkaisua eikä aktivoi tuottajaa tai automaattista vastaanottoa.

Uuteen A16-porttiin kiinnitetty instanssin Pages-työnkulku suoritettiin onnistuneesti [ajossa 46903296922](https://github.com/mikknikk/aiheseuranta/actions/runs/46903296922). Sitä edeltänyt cron-jonotarkistus [46903289577](https://github.com/mikknikk/aiheseuranta/actions/runs/46903289577) palautti `empty_queue` ja `created=false`; Pages-ajo oli no-op ja julkaisukohtaiset A16-vaiheet ohitettiin odotetusti. Tämä varmisti uuden työnkulkurevision tyhjän jonon polun, ei vielä portin läpäisyä aidolla julkaisulla.

#### Julkaisut, versioiden kiinnittäminen ja yhteensopivuus

Ensimmäisessä versiossa ohjelmiston käyttö sidotaan yksiselitteiseen, muuttumattomaan Git-commit-SHA:han. Instanssirepositorio tallentaa käytössä olevan ohjelmistorevision tämän commit-SHA:n avulla; tehtäväpyynnön `software_revision` vastaa käytössä olevaa kiinnitettyä ohjelmistorevisiota. Liikkuvaa haaraa tai muuttuvaa tunnistetta ei käytetä ohjelmistorevision yksilöintiin. Ensimmäisessä versiossa ei tehdä GitHub Releases -julkaisuja, Release-artefakteja eikä niiden julkaisu- tai päivitystyönkulkua.

Ohjelmistorevision vaihtaminen ei tapahdu automaattisesti. Instanssin ylläpitäjä hyväksyy käytettävän revision ja sen käyttöönoton. Ennen revision käyttöönottoa tarkistetaan ohjelmiston, skeemojen ja instanssin asetusten yhteensopivuus sekä suoritetaan tarvittavat validoinnit. Ohjelmisto-, skeema- ja instanssiversiot pidetään erillisinä tunnisteina; yhteensopimaton yhdistelmä estetään eikä tuntemattomia versioita tulkita arvaamalla.

Tietomallien tai asetusten muutokset, jotka edellyttävät migraatiota, otetaan käyttöön hallitusti ja jäljitettävästi. Palautuminen aiempaan ohjelmistorevisioon huomioi myös päivityksen aikana tehdyt tietomuutokset: pelkkä ohjelmistorevision vaihtaminen ei riitä, jos tietorakenne ei ole vanhan revision kanssa yhteensopiva. Palautus tehdään yhteensopivan tietojen palautuksen tai erikseen määritellyn käänteisen migraation avulla. GitHub Releases -jakelumallin, semanttisesti versioitujen julkaisujen ja niihin liittyvän päivitysmenettelyn yksityiskohdat suunnitellaan vasta myöhempää versiota varten.

Kaikki ohjelmiston ja instanssin väliset tiedostoviittaukset yksilöidään repositorion, repositoriojuureen suhteutetun polun ja tarvittavan muuttumattoman revision avulla. Ohjelmiston yhteiset skeemat ja ohjeet haetaan `software_revision`-revisiosta; instanssin määritykset ja aineistot haetaan `instance_revision`-revisiosta. `resolved_config` säilytetään ajokohtaisena muuttumattomana tilannekuvana. Raporttipaketit ja ajohistoria säilyttävät viittauksensa niiden tuottamisessa käytettyihin revisioihin. Ohjelmiston päivitys ei muuta aiempien ajojen lähtötietoja.

Uuden instanssin perustamista ja palauttamista varten ylläpidetään vakioitua aloituspohjaa ja menettelyä. Se luo instanssirepositorion hakemistorakenteen ja oletusasetukset, valitsee ja kiinnittää ohjelmistoversion, tarkistaa tarvittavat GitHub-asetukset ja käyttöoikeudet sekä validoi rakenteen ja versioiden yhteensopivuuden. Aloituspohja ei kopioi yhteisen ohjelmiston lähdekoodia instanssirepositorioon.

- RSS-syötteen yksilöivä avain ja nimeämistapa säilyvät aiheen ja tehtävätyypin yhdistelmän mukaisina. Instanssirepon syötetiedostot sijoitetaan muotoon `feeds/{topic_id}/{task_type_id}.xml`; jokaisella aihe–tehtävätyyppi-parilla on yksi syötetiedosto. `tracking_id` ei muuta syötteen polkua tai nimeä. Jos samalla aiheella ja tehtävätyypillä on useita eri `tracking_id`-tunnisteisia seurattavia yhdistelmiä, niiden hyväksytyt RSS-itemit julkaistaan samaan yhteiseen syötteeseen. Yhdistelmien erillinen tunnistaminen ja Valvomon ajohistoria perustuvat `tracking_id`-tunnisteeseen; RSS-syöte kokoaa kyseisen aiheen ja tehtävätyypin julkaisut. Syöteluettelo tuotetaan instanssin määrityksistä tai niitä vastaavasta indeksistä, ei käyttöliittymään kovakoodatuista aiheista.
- GitHub Pages julkaistaan erillisessä rakennusvaiheessa muodostetusta artifactista. Rakennus ottaa mukaan vain hyväksytyn ja julkaisukelpoisen sisällön; instanssirepon raakasisältöä, toimituspaketteja tai sisäistä ajohistoriaa ei julkaista suoraan.
- Pages-julkaisutyönkulku tarkistaa kanonisen `raportit-arkisto`-haaran automaattisesti 15 minuutin välein ja käynnistää julkaisun, kun siellä on hyväksyttyjä julkaisemattomia julkaisuja. Ajastus ei ole sidottu `main`-haaran muutoksiin, koska julkaisukelpoisuuden lähdetila tallennetaan arkistohaaraan. Tyhjä tarkistus päättyy ilman kirjoituksia tai deployta. Julkaisun voi käynnistää myös manuaalisesti, mutta molemmat käynnistystavat käyttävät samoja rakennus- ja validointiehtoja.
- Rakennus sidotaan yksilöityyn `main`-haaran commit-revisioon ja muodostaa puhtaaseen tuloshakemistoon artifactin vain eksplisiittisesti sallituista julkisista tiedostoista. Koko repositoriota ei kopioida julkaisuun. Artifactista suljetaan pois vastaanotto- ja arkistohaarojen aineisto, toimituspaketit, ajotietueet, tapahtumahistoriat, käsittelylokit ja muut sisäiset tiedot.
- Ennen julkaisua tarkistetaan lähderevisio, artifactin sallittu sisältö, RSS/XML-rakenne ja GUIDien yksilöllisyys, julkaisuindeksien ja tiedostoviittausten eheys sekä muut pakolliset julkaisukohtaiset validoinnit. Yhdenkin pakollisen tarkistuksen epäonnistuminen estää julkaisun ja jättää viimeisimmän onnistuneen Pages-version voimaan. Manuaalinen käynnistys ei ohita tarkistuksia.
- Pages-julkaisut suoritetaan sarjallisesti. Käynnissä olevaa julkaisua ei peruuteta automaattisesti uuden käynnistyksen vuoksi, eikä vanhempaan lähdecommit-revisioon perustuva julkaisu saa korvata uudempaa julkaistavaa tilaa. Jokainen artifacti sidotaan lähdecommit-tunnisteeseen.
- Julkaisun jälkeen varmennetaan työnkulun valmistuminen, julkisen Pages-sivuston saatavuus sekä julkisesta osoitteesta haettavan RSS-sisällön vastaavuus julkaistavaksi hyväksyttyyn sisältöön. Pelkkä onnistunut deploy-vaihe ei riitä.
- Virheellisen julkaisun palautus tehdään uutena, jäljitettävänä korjaavana commitina, joka palauttaa julkaistavat tiedostot viimeisimpään tunnetusti toimivaan tilaan. Korjaus kulkee saman rakennus-, validointi- ja julkaisuketjun läpi. Force pushia tai aiemmin julkaistujen RSS-itemien jälkikäteistä muuttamista ei käytetä palautukseen. Pages-palvelun häiriö kirjataan erikseen eikä sitä peitetä tekemällä samaa RSS-julkaisua uudelleen uutena iteminä.
- `raportit-inbox` sisältää vain käsittelemättömät toimitukset. Käsittelyn valmistuttua vastaanottaja arkistoi alkuperäisen toimituspaketin, hyväksymis- tai hylkäyspäätöksen, kanonisen ajotietueen, kaikki käsittelyn välitulokset, validointihavainnot, virheet ja uudelleenyritysten tapahtumat `raportit-arkisto`-haaraan. Aiemmat tapahtumat säilytetään muuttumattomina.
- Arkistointi varmennetaan lukemalla tallennetut tiedot takaisin ennen toimituksen poistamista `raportit-inbox`-haarasta. Jos arkistointi epäonnistuu tai sitä ei voida varmentaa, toimitus jätetään inboxiin turvallista uudelleenyritystä varten.
- `main` sisältää toimituksista vain hyväksytyt RSS-itemit ja syötetiedostot. Alkuperäisiä toimituspaketteja, hylättyjä toimituksia, kanonisia ajotietueita tai käsittelylokeja ei kopioida `main`-haaraan.
- Valvomo lukee vastaanottojen ja käsittelyjen historian `raportit-arkisto`-haarasta. Se ei rakenna historiatietoja inbox-haaran nykyisestä käsittelyjonosta. Arkiston raakaa sisältöä tai sisäistä tapahtumahistoriaa ei sisällytetä Pages-artifactiin.
- Normaalissa tehtävätoimituksessa raportintuottajan sovittu kirjoituskohde on `raportit-inbox`; vastaanottaja vastaa arkistoinnista ja julkaisuun hyväksytyn sisällön siirrosta. Tämä toimitussopimuksen mukainen roolijako ei ole teknisesti haarasuojauksella pakotettu. Käyttäjän erikseen valtuuttamat kehitysvaiheen ylläpitomuutokset voivat kohdistua kaikkiin haaroihin. Kehitysvaiheen ylläpitomuutokset erotetaan tavallisista tehtävätoimituksista ja arkiston varsinaisista ajotapahtumista. Arkiston tapahtumahistoria säilytetään sovelluksen append-only-periaatteen mukaisesti.
- Koska instanssirepo on julkinen, paketeissa ei saa olla salaisuuksia tai yksityisiä tietoja.

#### Myöhempi rajatun tiedon ja käyttöoikeuksien malli (A19)

A19 määrittelee myöhempää tarvetta varten julkisen ja rajatun tiedon käsittelyn sekä käyttöoikeuksien periaatteet. Se ei muuta ensimmäisen version julkista toimintamallia.

Tietoluokat ovat ensimmäisessä myöhemmässä toteutusmallissa:
- **Julkinen tieto:** voidaan julkaista julkisessa repositoriossa, RSS-syötteissä ja GitHub Pagesissa.
- **Rajattu tieto:** ei saa päätyä julkiseen repositorioon, RSS-syötteisiin, Pages-artifaktiin eikä selaimelle toimitettavaan julkiseen aineistoon.

Tietoluokka määritellään aineiston tai tiedoston käyttötarkoituksen perusteella. Julkisuutta ei ratkaista pelkästään käyttöliittymän näyttövalinnoilla. Erityisen arkaluonteisia tietoluokkia voidaan lisätä myöhemmin, jos todellinen käyttötarve sitä edellyttää.

Julkinen ohjelmistorepo ja julkinen instanssirepo säilyvät A18:n mukaisina. Instanssirepoon tallennetaan vain julkiseksi hyväksyttyä aineistoa. Rajattu aineisto sijoitetaan myöhemmin erilliseen yksityiseen repositorioon tai muuhun rajattuun tietovarastoon; sitä ei säilytetä julkisessa repositoriossa piilotettuna tai käyttöliittymästä pois jätettynä. Julkisen käyttöliittymän ja Pages-artifaktin lähteet muodostetaan vain hyväksytystä julkisesta aineistosta. Julkinen ohjelmisto ei saa automaattisesti julkaista rajatun tietovaraston sisältöä.

Myöhempi tunnistautuminen perustuu tunnistettuun käyttäjään. Käyttöoikeusmallissa yhdistetään roolipohjaiset oikeudet ja kohdekohtaiset rajoitukset. Alustavia rooleja ovat ylläpitäjä, aineiston toimittaja, tarkastaja ja lukija; roolit eivät ole ensimmäiseen versioon rakennettavia kiinteitä käyttäjätyyppejä. Käyttöoikeuspäätös huomioi käyttäjän, sallitun toiminnon, kohteena olevan aineiston ja sen tietoluokan. Oikeudet myönnetään vähimpien tarvittavien oikeuksien periaatteella. Suojatun tiedon luku- ja muutostoiminnot tarkistetaan käsittelykerroksessa; käyttöliittymän elementtien piilottaminen ei ole käyttöoikeustarkistus.

Salaisuudet, kuten API-avaimet, salasanat ja käyttöoikeustunnisteet, säilytetään myöhemmässä toteutuksessa suoritusympäristön salaisuuksienhallinnassa erillään julkisesta instanssidatasta. Jos GitHub Actions tarvitsee tunnistetietoja, ne tallennetaan GitHubin salaisuuksienhallintaan eikä repositorion tiedostoihin tai tehtäväaineistoihin. Suoritus saa vain tarvitsemansa tunnistetiedot ja vain tarvittavassa laajuudessa. Salaisuuksia ei tallenneta julkiseen repositorioon, tehtäväpyyntöön, `resolved_config`-snapshotiin, raporttiin, lokeihin, auditointitietoihin, toimituspakettiin tai julkaisuartifactiin. Tunnistetiedot on voitava vaihtaa ja mitätöidä ilman ohjelmistokoodin muuttamista. Salaisuuksienhallinnan teknologia valitaan myöhemmässä toteutussuunnittelussa.

Käyttöoikeuksien ja rajatun aineiston merkittävistä tapahtumista säilytetään auditointijälki. Tapahtumasta kirjataan vähintään tapahtumatyyppi, toimijan ja kohteen tunnisteet, ajankohta, toiminto sekä lopputulos. Auditointi kattaa esimerkiksi kirjautumiset ja epäonnistuneet kirjautumisyritykset, käyttöoikeuksien muutokset, rajatun aineiston lukemisen ja muuttamisen sekä hyväksynnät ja hylkäykset. Auditointitietoihin ei kopioida salaisuuksia tai tarpeettomia henkilötietoja, eikä tavallinen käyttäjä voi muuttaa auditointihistoriaa.

Ratkaisu säilyttää A18:n ohjelmisto- ja instanssirepositorion erottelun, muuttumattomiin commit-SHA-revisioihin perustuvan jäljitettävyyden ja ajokohtaiset muuttumattomat määrityssnapshotit. Rajatun aineiston lisääminen ei saa muuttaa aiempien ajojen lähtötietoja. A16:n julkisten sisältöjen tietoturvatarkistukset säilyvät pakollisina myös myöhemmässä mallissa; ne eivät korvaa rajatun tiedon käyttöoikeustarkistuksia.

A19 ei tuo ensimmäiseen versioon kirjautumista, käyttäjätilejä, roolien hallintaa, rajatun tiedon käsittelyä, yksityistä instanssia, erillistä salaisuuksienhallintapalvelua eikä auditointijärjestelmää. Myöhemmässä toteutuksessa testataan vähintään luvattoman luku- ja kirjoitusoikeuden estäminen, oikeuksien poistamisen vaikutus, julkisen julkaisun tietovuotojen estäminen sekä auditointijäljen eheys. A19:n hyväksyminen määrittelee vain myöhemmän toteutuksen periaatteet; se ei muuta ensimmäisen version toimintoja, oikeuksia tai automaatioita.

### 2.8 Älykäs ylläpito

Älykäs ylläpito on aiheista ja tehtävätyypeistä riippumaton kyvykkyys, joka voi tarkastella ja ylläpitää Aiheseuraimen lähdepohjaa, määrityksiä, tietojen eheyttä, dokumentaatiota ja toimintaa. Ylläpitotehtäviä ovat lähde-ehdotusten arviointi ja duplikaattien tunnistaminen, lähdetilastojen ja poikkeamien tarkastelu, tietojen ja viittausten eheystarkastukset, dokumentaation ristiriitojen ja vanhentuneiden viittausten tunnistaminen sekä toistuvien käyttö- ja suoritusvirheiden analysointi. Tehtävätyypit, tehtävien laajuus, syötteet, käynnistystavat ja niiden asetukset määritellään konfiguraatiossa; ylläpito ei saa tehdä mielivaltaisia muutoksia seurantasisältöön, aikatauluihin tai toimintaperiaatteisiin.

Älykäs ylläpito voi etsiä itsenäisesti uusia lähteitä määritellyille seurantatyypeille. Haku rajataan kyseisen seurantatyypin ja seurattavan yhdistelmän määrityksillä, kuten aiheella, tehtävätyypillä, profiileilla, kielillä, lähdelajeilla ja muilla asetetuilla hakuehdoilla. Ylläpito kirjaa löytämistavan, ajankohdan, alkuperän ja näytön, arvioi lähteen soveltuvuuden, luotettavuuden ja päällekkäisyydet sekä muodostaa lähdekohtaisen ehdotuksen. Lähteen löytäminen tai arvioiminen ei itsessään lisää lähdettä rekisteriin eikä oikeuta käyttämään sitä automaattisesti. Ehdotukset käsitellään A7:n lähde-ehdotusmallin mukaisesti; rekisteriin siirto edellyttää erikseen määriteltyä hyväksyntää tai nimenomaisesti sallittua automaattista käsittelyä sekä onnistuneita validointeja.

Ylläpitoajot ovat tavallisia jonotettuja tehtäviä: ne käyttävät samaa tehtäväjonoa ja yhden aktiivisen tehtävän sarjallista käsittelyä kuin muutkin tehtävät. Erillistä rinnakkaista ylläpitojonoa ei ole. Jonotusjärjestyksen on turvattava sekä seurantatehtävien että ylläpitotehtävien eteneminen ilman, että kumpikaan tehtäväryhmä syrjäyttää toisen jatkuvasti.

Ylläpidolla on kolme toimintatasoa:
1. **Neuvova:** ylläpito analysoi ja raportoi havaintoja sekä suosittelee toimenpiteitä; se ei tee pysyviä muutoksia.
2. **Valmisteleva:** ylläpito muodostaa muutosehdotuksen tai valmiin korjausmuutoksen, mutta odottaa ihmisen hyväksyntää.
3. **Rajattu itsenäinen:** ylläpito saa tehdä vain ennalta nimenomaisesti sallittuja, rajattuja muutostyyppejä ilman tapauskohtaista hyväksyntää, kun kaikki pakolliset deterministiset tarkistukset onnistuvat. Taso ei voi itse laajentaa oikeuksiaan tai siirtyä itsenäisesti korkeammalle toimintatasolle.

Toimintataso ja sallittujen toimien tarkka luettelo ratkaistaan ylläpitotehtävän määrityksessä ja tallennetaan tehtävän muuttumattomaan `resolved_config`-snapshotiin. Oletusarvo on neuvova tai valmisteleva toiminta; itsenäinen toiminta sallitaan vain eksplisiittisesti määritellyille toimille. Esimerkiksi johdetun välimuistin uudelleenrakentaminen voidaan sallia itsenäisesti. Lähderekisterin muutokset edellyttävät nimenomaista sääntöä ja validointia. Seuranta-asetusten, tehtäväohjeiden, yhteisen peruspromptin, aikataulujen, suoritusvälien, käyttöoikeuksien tai tietoturvarajausten muuttaminen, historiatietojen poistaminen sekä ohjelmiston julkaisu eivät kuulu itsenäisesti sallittuihin muutoksiin, vaan edellyttävät ihmisen hyväksyntää tai ovat kokonaan kiellettyjä kyseiseltä toimintatasolta. A8:n lähdetilastojen huomautukset eivät yksin oikeuta automaattiseen luotettavuusluokituksen tai lähderekisterin muuttamiseen. A7:n ehdotuksen tilasiirtymät ja `merged`-tilan edellyttämä varmennettu rekisteripäivitys säilyvät voimassa.

Ylläpito arvioi päätösten luotettavuutta ja epävarmuutta huomioimalla aineiston kattavuuden ja ajantasaisuuden, lähteiden alkuperän ja luotettavuuden, tietojen keskinäisen yhdenmukaisuuden, ristiriidat ja duplikaatit sekä muutoksen vaikutuksen ja palautettavuuden. Arvio voidaan ilmaista tasoina korkea, keskitasoinen tai matala; yleistä kaikille tehtäville yhteistä numeerista kynnystä ei aseteta. Tehtäväkohtaiset numeeriset rajat määritellään konfiguraatiossa yleisen konfiguroitavuusperiaatteen mukaisesti. Puutteelliset tai ristiriitaiset lähtötiedot, tuntemattomat vaikutukset, oikeusrajan ylitys, epäonnistunut pakollinen tarkistus tai erikseen hyväksyntää vaativa toimi pysäyttävät kyseisen muutoksen ja siirtävät asian ihmisen arvioitavaksi.

Muutosehdotus sisältää vähintään muutoksen kohteen, nykyisen ja ehdotetun tilan, perustelut, lähteet ja muun näytön, vaikutukset, riskit ja epävarmuudet, palautettavuuden sekä suoritetut deterministiset tarkistukset. Ehdotuksen tekeminen, ihmisen hyväksyntä ja muutoksen toteutuminen ovat erillisiä tapahtumia. Hyväksyntä koskee täsmälleen tarkastettua ehdotusrevisiota tai commit-SHA:ta; ehdotuksen muuttuminen hyväksynnän jälkeen mitätöi aiemman hyväksynnän muuttuneen sisällön osalta.

Ensimmäisessä versiossa ihmisen hyväksyntä ja hylkäys tehdään GitHubissa toimintatapana. Pull Requestia voidaan käyttää katselmointiin ja hyväksynnän kirjaamiseen, mutta se ei ole pakollinen eikä haarasäännöillä teknisesti pakotettu. Hyväksyntä voidaan kirjata myös muulla tarkistettavalla GitHub-tietueella, ja se sidotaan aina täsmälliseen muutossisältöön sekä commit-SHA:han tai PR:n head-SHA:han. Valvomo näyttää ehdotuksen käsittelytilan ja linkin GitHubiin, mutta ei tarjoa hyväksymis- tai hylkäystoimintoa. Myöhemmässä A19:n mukaisessa tunnistautumista ja käyttöoikeuksia edellyttävässä vaiheessa hyväksyntä voidaan tehdä myös Valvomossa; käyttöoikeus tarkistetaan palvelinpuolella ja päätös sidotaan täsmälleen hyväksyttyyn muutokseen.

Ylläpidon auditointitietoihin kuuluvat tehtävän tunniste ja tyyppi, käynnistystapa, käytetty malli/tekijä ja ohjelmistorevisio, määrityssnapshot, syöteaineistojen revisiot, havainnot ja perustelut, luottamus- ja epävarmuusarvio, ehdotettu ja toteutettu muutos, determinististen tarkistusten tulokset, ihmisen hyväksyntä tai hylkäys tekijöineen ja ajankohtineen sekä lopputulos. Auditointiin ei tallenneta salaisuuksia tai tarpeettomia henkilötietoja.

Deterministiset skeema-, viittaus-, duplikaatti-, versio-, tietoluokka-, käyttöoikeus- ja A16:n tietoturvatarkistukset ovat pakollisia kaikilla toimintatasoilla. Puuttuva, epäonnistunut tai aikakatkaistu pakollinen tarkistus estää pysyvän muutoksen. Ylläpito voi korjata omaa keskeneräistä ehdotustaan ja yrittää tarkistusta uudelleen rajatusti, mutta se ei saa muuttaa tarkistussääntöjä, alentaa vaatimuksia tai ohittaa niitä. Pysyvät muutokset tehdään kokonaisina ja atomisina; osittaisia muutoksia ei jätetä voimaan. Virhetilanteessa muutos estetään, lähtörevisiot säilytetään, uudelleenyritykset ovat idempotentteja ja palautus tehdään vain, jos se on tunnetusti turvallinen ja kirjattu auditointiin.

Ylläpito ei muuta nykyisten automaatioiden ajastuksia, suoritusvälejä, ohjeita tai kohdekeskusteluja eikä luo korvaavia automaatioita havaintojensa perusteella. A20 määrittelee toimintaperiaatteet; toteutus, testit, työnkulut, käyttöoikeudet ja automaatiot suunnitellaan ja hyväksytään erikseen.


#### Ylläpitotehtävien tietomalli ja suoritusprosessi (A21)

Ylläpitotehtävät ovat seurannasta erillinen tehtäväluokka, mutta ne käyttävät samaa tehtäväpyyntöjen, jonotuksen, ajohistorian ja vastaanoton perusrakennetta. Tehtäväpyyntömalli on yhteinen, tyypitetty rakenne: juuritason `task_class` erottaa seuranta- (`tracking`) ja ylläpitotehtävän (`maintenance`) toisistaan, ja luokkakohtaiset tiedot ovat omissa osissaan. Yhteisiä tietoja ovat vähintään skeemaversio, `run_id`, ohjelmisto- ja instanssirevisiot, tehtävän muodostamis- ja määräaikatiedot, ohje- ja syöteviittaukset sekä muuttumaton `resolved_config`. Seurantatehtävän osa säilyttää nykyiset pakolliset `tracking_id`-, `topic_id`-, `task_type`- ja profiilitiedot. Ylläpitotehtävän osa sisältää `maintenance_task_id`-, `maintenance_type_id`-, `scope`- ja `trigger`-tiedot; siltä ei vaadita `tracking_id`-, `topic_id`- tai `task_type`-kenttiä. Tuntemattomia tai väärään tehtäväluokkaan kuuluvia kenttiä ei hyväksytä.

`maintenance_task_id` luodaan UUIDv4-tunnisteena ja se yksilöi pysyvän ylläpitotehtävän määrityksen. Sama tunniste säilyy tehtävän eri ajastetuissa tai tapahtumaperusteisissa suorituksissa eikä sitä käytetä uudelleen. Jokainen yksittäinen suoritus yksilöidään omalla `run_id`-tunnisteellaan, ja kanoninen ajotietue sekä tapahtumahistoria viittaavat sekä `run_id`- että `maintenance_task_id`-tunnisteeseen. `tracking_id` ei ole ylläpitotehtävän pakollinen tunniste. Ylläpidon `scope` määrittelee yksiselitteisesti, koskeeko tehtävä koko instanssia vai rajattua joukkoa kohteita; se voi sisältää yhden tai useamman `tracking_id`-tunnisteen tai muita tuettujen tietokohteiden viittauksia. Puuttuvaa laajuutta ei päätellä tehtävän nimestä tai käynnistystavasta.

Käynnistystavat ovat `scheduled` (ajastettu), `event` (tapahtumaperusteinen) ja `manual` (käyttäjän pyytämä). Käynnistystieto sisältää tyypin lisäksi lähteen ja todennettavan viitteen: ajastetussa käynnistyksessä aikataulun tunnisteen ja erääntymishetken, tapahtumaperusteisessa käynnistyksessä käynnistävän tapahtuman tunnisteen ja manuaalisessa käynnistyksessä pyytäjän tunnisteen. Käynnistystapa ei itsessään laajenna tehtävän toimintaoikeuksia. Aikataulut ja tapahtumien ehdot määritellään ylläpitotehtävän määrityksessä ja ratkaistaan `resolved_config`-snapshotiin.

Ylläpitotehtävät käyttävät samaa yhteistä sarjallista jonoa kuin seuranta-ajot; erillistä ylläpitojonoa tai rinnakkaista suorittajaa ei muodosteta. Jonon valinta huomioi tehtäväluokan, odotusajan ja tehtävän erääntymisen. Kun molemmissa luokissa on odottavia tehtäviä, vuorottelu ja konfiguroitava peräkkäisten saman luokan tehtävien enimmäismäärä estävät toisen luokan jatkuvan syrjäyttämisen. Saman luokan sisällä vanhin kelvollinen tehtävä saa etusijan; odotusajan kasvu ei saa johtaa tehtävän pysyvään nälkiintymiseen. Jos toisessa luokassa ei ole kelvollisia tehtäviä, jono voi jatkaa toisen luokan käsittelyä. Vanhentunut tehtävä merkitään `expired`-tilaan eikä sitä suoriteta. Uudelleenyritykset ovat rajattuja, idempotentteja ja kirjataan saman suorituksen tapahtumahistoriaan; uusi erillinen suoritus saa uuden `run_id`-tunnisteen.

Ylläpitotehtävän elinkaaritilat ovat `pending` (jonossa), `running` (käynnissä), `waiting_approval` (hyväksyntää odottava), `completed` (tehtävän oma suoritus päättynyt), `failed` (suoritus epäonnistunut), `cancelled` (peruutettu) ja `expired` (vanhentunut). `waiting_approval` tarkoittaa, että tehtävän seuraava sallittu vaihe edellyttää ihmisen päätöstä. Hyväksyntää odottava tehtävä vapauttaa yhteisen jonon aktiivisen paikan heti, kun odotustila ja siihen liittyvä ehdotus on kirjattu. Hyväksyntä- tai hylkäystapahtuma käynnistää tarvittaessa saman `maintenance_task_id`-tehtävän uuden suorituksen uudella `run_id`-tunnisteella; odottavaa suoritusta ei jatketa vanhalla ajotunnisteella. Jos analyysi ja ehdotuksen valmistelu on valmis ja tulos toimitettu, tehtävä voidaan vaihtoehtoisesti merkitä `completed`-tilaan, vaikka ehdotuksen erillinen hyväksyntätila olisi yhä `pending`. Hyväksyntä- tai hylkäyspäätös, ehdotuksen tila ja muutoksen toteutuminen kirjataan aina erillisinä tietoina. Hylätty ehdotus ei muuta valmiin tehtävän tulosta tekniseksi suoritusvirheeksi. Tilasiirtymät kirjataan append-only-tapahtumahistoriaan, jonka kanoniset tapahtumatyypit määritellään kohdassa 2.6.12.

Ensimmäisen version ylläpitotehtävien vähimmäislaajuus kattaa lähteiden etsimisen ja lähde-ehdotusten valmistelun, lähteiden tilastojen tarkastelun, tietojen ja viittausten eheyden tarkistamisen, dokumentaation ylläpidon sekä toiminnan analysoinnin ja raportoinnin. Uusien lähteiden löytäminen ei lisää niitä automaattisesti rekisteriin; lähteiden rekisteröinti noudattaa A7:n hyväksyttyä ehdotus- ja hyväksyntämallia. Toimintatasot ja sallittujen muutosten luettelo määräytyvät A20:n mukaisesti ja ovat osa muuttumatonta `resolved_config`-snapshotia.

Ensimmäisen version älykkään ylläpidon toimija on Codex. Suorituksesta kirjataan toimijaluokka, käytetty malli ja versio, ohjelmisto- ja instanssirevisiot sekä tehdyt toimenpiteet ja niiden tulokset. Erillistä Codexin GitHub-identiteetin tunnistamista tai todentamista ei toteuteta ensimmäisessä versiossa. Codex voi lukea tehtävän laajuuteen kuuluvia tietoja, tehdä analyysejä ja ehdotuksia sekä valmistella ihmishyväksyntää edellyttäviä muutoksia esimerkiksi Pull Requesteina. PR on vapaaehtoinen katselmointiväline. A20:n toimintatasojen mukaiset ennalta valtuutetut rajatut muutokset voidaan toteuttaa ilman tapauskohtaista ihmishyväksyntää vain muuttumattoman `resolved_config`-määrityksen allowlistin ja onnistuneiden pakollisten determinististen tarkistusten perusteella. Codexin toimintatapaan kuuluu, ettei se itse hyväksy tai yhdistä ihmishyväksyntää edellyttävää omaa ehdotustaan; tätä ei kuitenkaan teknisesti pakoteta haarasuojauksella ensimmäisessä versiossa. Codex ei saa muuttaa omia oikeuksiaan tai hyväksyntämenettelyn sääntöjä. A19:n myöhempi käyttöoikeusmalli koskee myös Codexia.

Ihmishyväksyntää edellyttävien muutosten hyväksyntä toteutetaan ensimmäisessä versiossa toimintatapana GitHubissa. Pull Requestia suositellaan muutoksen katselmointiin, mutta PR:n käyttöä, hyväksyntää tai pakollisten tarkistusten porttia ei teknisesti pakoteta eikä haarasuojausta oteta käyttöön. Hyväksyntä voidaan kirjata PR:ään tai muuhun tarkistettavaan GitHub-tietueeseen, ja se kohdistetaan täsmälliseen muutossisältöön sekä commit-SHA:han tai PR:n head-SHA:han. Sisällöllinen muutos hyväksynnän jälkeen edellyttää uutta hyväksyntää. Codexin toimintatapaan kuuluu, ettei se itse hyväksy tai yhdistä ihmishyväksyntää edellyttävää omaa ehdotustaan; teknistä estettä tälle ei ensimmäisessä versiossa aseteta. Hylkäys säilytetään perusteluineen historiassa. Yhdistämisen jälkeen järjestelmä tarkistaa, että hyväksytty muutos todella tallentui ja pakolliset tarkistukset onnistuivat. Epäonnistynyttä tai varmentamatonta muutosta ei merkitä toteutetuksi; korjaus ja uudelleenyritys käsitellään uutena jäljitettävänä tapahtumana. A20:n rajatut itsenäiset toimet ovat erillinen ennalta sallittu polku: ne voidaan toteuttaa ilman tapauskohtaista hyväksyntää vain tehtävän muuttumattoman allowlistin ja onnistuneiden pakollisten determinististen tarkistusten perusteella, eikä niitä saa käyttää ihmishyväksyntää edellyttävien tai kiellettyjen muutosten kiertämiseen.

Valvomon Ylläpito-näkymä lukee tiedot kanonisista ylläpitotehtävä-, ajotietue- ja tapahtumatiedoista sekä GitHubin Pull Request -tiedoista. Se näyttää tehtävän ja suorituksen tunnisteet, tyypin ja laajuuden, käynnistystavan, jonotustilan, aikaleimat, suorittajan, käytetyt revisiot, havainnot, perustelut, epävarmuudet, ehdotetut ja toteutuneet muutokset, tarkistusten tulokset, Pull Requestin ja commit-SHA:n, hyväksyjän ja hyväksyntäajan sekä virheet ja lopputuloksen. Näkymä erottaa havainnon, ehdotuksen, hyväksynnän ja toteutuneen muutoksen. Ensimmäisen version Valvomo on vain luku -käyttöliittymä; hyväksyntä ja hylkäys tehdään GitHubissa.

A21 täsmentää A20:n ylläpidon tehtävä- ja suoritusmallin. Se ei muuta A20:n kolmea toimintatasoa, pakollisia deterministisiä tarkistuksia, hyväksyntää vaativien muutosten rajoja tai yhteisen sarjallisen tehtäväjonon periaatetta. Se ei luo ylläpitotehtävien toteutusta, skeemoja, GitHub-sääntöjä, työnkulkuja tai automaatioita eikä muuta nykyisiä automaatioita tai niiden ajastuksia.

#### Vaiheen 6 hyväksytyt tietosopimukset (1.12.2026)

Vaiheen 6 tietosopimukset on hyväksytty seuraavasti. Niiden ensimmäinen toteutus on lisätty ohjelmisto- ja instanssirepositorioon; vastaanoton ja teknisten uudelleenyritysten koko elinkaarikytkentä täydentyy vaiheiden 7–8 yhteydessä.

1. **Seurannan ensimmäinen erääntymishetki:** jokainen `config/topics/{topic_id}.json`-määritys sisältää pakollisen `initial_due_at`-kentän. Se on kyseisen aihe–profiili–tehtävätyyppi-yhdistelmän ensimmäinen suunniteltu erääntymishetki offsetillisena ISO 8601 -aikaleimana. Nykyinen `interval` määrittää tämän jälkeen toistuvan suunnitellun välin. Seuraavat erääntymishetket lasketaan suunnitellusta aikataulusta, eivät toteutuneen ajon päättymishetkestä, jotta ajon kesto ei siirrä aikataulua. Minuutit ja tunnit ovat kuluneita aikoja; päivät, viikot ja kuukaudet ovat instanssin IANA-aikavyöhykkeen paikallisen kalenterin välejä. Paikallinen kellonaika säilyy kesä-/talviajan vaihtuessa, ja kuukauden viimeisen päivän ylittyessä päivä rajataan kohdekuukauden viimeiseen päivään. Väliin jääneet erääntymiset tiivistetään yhdeksi viimeisimmäksi erääntymiseksi, eikä niitä ajeta takautuvana jonona.

2. **Jonon reiluusasetukset:** instanssin `config/instance.json` sisältää `queue_policy`-kokonaisuuden. Sen `fairness.max_consecutive_same_class` määrittää konfiguroitavan enimmäismäärän peräkkäisiä saman tehtäväluokan (`tracking` tai `maintenance`) valintoja silloin, kun molemmissa luokissa on kelpoisia ehdokkaita. Kun raja täyttyy, valitaan toinen luokka. Jos toisessa luokassa ei ole kelpoista ehdokasta, käytettävissä olevan luokan käsittely voi jatkua. Luokan sisällä valitaan vanhin erääntynyt kelpoinen ehdokas; tasatilanne ratkaistaan vakaalla tunnisteella. Arvo validoidaan positiiviseksi kokonaisluvuksi, eikä sille aseteta koodiin piilotettua oletusarvoa. Samassa `queue_policy`-kokonaisuudessa ovat `atomic_write.max_conflict_retries` ja `check_interval_minutes`, jotka rajaavat CAS-konfliktin uudelleenyritykset ja tarkistustauon havaitsemisen.

3. **Määräaika- ja uudelleenyrityspolitiikat:** tehtävätyypin määritys sekä ylläpitotehtävän määritys sisältävät tehtäväluokkansa `execution_policy`-kokonaisuuden. Se määrittelee `task`- ja `receiver`-vaiheiden määräajat sekä tekniset uudelleenyritykset. Kummassakin vaiheessa määritellään määräaika sekunteina ja retry-politiikka: alkuperäisen yrityksen sisältävä enimmäisyritysmäärä, alkuviive, kasvukerroin, enimmäisviive ja jitter-prosentti. Kaikki toimintaan vaikuttavat numeeriset arvot ovat määrityksissä, eivät kovakoodattuja. Tehtäväpyynnön `deadline_at` muodostetaan sovellettavan politiikan perusteella, ja tehtäväpyynnön `resolved_config` sisältää käytetyn muuttumattoman politiikkasnapshotin. Raportintuottajan tutkimustyötä ei käynnistetä teknisenä uudelleenyrityksenä; tekniset yritykset jatkavat samaa `run_id`-ajoa.

4. **Manuaaliset pyynnöt ja tapahtumatriggerit:** manuaalinen käynnistys tallennetaan yksilölliseen pyyntötiedostoon `data/maintenance-requests/{request_id}.json`. Pyyntö yksilöidään pysyvällä `request_id`-tunnisteella, ja se viittaa täsmälleen yhteen `maintenance_task_id`-määritykseen sekä pyytäjään ja pyyntöaikaan. Pyyntötiedostoa ei käytetä kulutuksen ainoana tilalähteenä eikä poisteta käsittelyn jälkeen: kulutus ja sitä vastaava `run_id` kirjataan kanoniseen ajohistoriaan, jonka avulla samaa pyyntöä ei käsitellä kahdesti. Tapahtumaperusteiset triggerit lukevat kanonisia `runs/{run_id}/events.jsonl`-tapahtumahistorioita. Kulutettu `event_id` ja tapahtumatyyppi tallennetaan sitä käsittelevän ajon `trigger_consumption`-tietoihin, jolloin tapahtuma voidaan tunnistaa ja deduplikoida myöhemmissä tarkistuksissa. Tapahtumahistoriaa ei muuteta eikä tapahtumia kuitata poistamalla niitä. Jokainen jonotarkistus kirjataan lisäksi erilliseen append-only-tiedostoon `data/queue-checks.jsonl`, joka ei ole raportointiajojen historiaa.

5. **Atominen tehtävän varaus ja tilapäivitys:** instanssin jonotustyönkulku käyttää instanssikohtaista GitHub Actions `concurrency`-ryhmää asetuksella `cancel-in-progress: false`. Tämä sarjallistaa saman työnkulun ajot, mutta ei yksin takaa Git-kirjoitusten atomisuutta. Tehtävän valinta, aktiivisen tehtävän tarkistus ja `data/tehtava.json`-tiedoston sekä siihen kuuluvien ajotietojen muodostus tehdään yhden Git-commitin sisällä. Työnkulku lukee instanssin tarkan HEAD-revision ja päivittää ref-viitteen fast-forward/CAS-periaatteella vain, jos odotettu HEAD on edelleen sama. Kilpailutilanteessa kirjoitus hylätään, instanssin uusin tila luetaan uudelleen ja ehdokkaat sekä valinta lasketaan alusta; vanhaa tehtäväpyyntöä ei yritetä kirjoittaa uudelleen. Konfliktien enimmäismäärä tulee instanssin `queue_policy.atomic_write.max_conflict_retries`-asetuksesta. Erillistä lukituspalvelua tai jonon rinnakkaista tilatiedostoa ei lisätä.

Näitä tietoja käytetään rakenteellisen ja toiminnallisen validoinnin perustana. Ajastetun ylläpitotriggerin `schedule` on viisikenttäinen numeerinen cron-lauseke, joka tulkitaan instanssin IANA-aikavyöhykkeessä; olemattomia kesäaikasiirtymän kellonaikoja ei ajeta. Jonotustyönkulku tarkistaa jonon `check_interval_minutes`-asetuksen mukaisesti (nykyinen tavoite 15 minuuttia) ja kirjaa tarkistuksen tuloksen, triggerin, ajat, mahdollisen `run_id`-tunnisteen ja revisiot `data/queue-checks.jsonl`-tiedostoon. Tarkistuskatko havaitaan vertaamalla edellistä onnistunutta tarkistusta tavoiteväliin; yksittäisen toteutumatta jääneen GitHub-ajastustapahtuman tunnistamista ei väitetä. Konfiguraatiot ja niiden skeemat kuuluvat ohjelmistorepon yhteiseen toteutukseen ja instanssirepon instanssikohtaiset tiedot pysyvät instanssirepossa. Kaikki käytetyt asetukset sidotaan tehtäväpyynnön `resolved_config`-snapshotiin ja täsmällisiin ohjelmisto- ja instanssirevisioihin. Esimerkkiaihe ja ylläpitotehtävä pysyvät poissa käytöstä; hyväksyntä ei aktivoi aiheita, lähteitä, ajastuksia, pyyntöjä tai automaatioita.

### 2.9 Yleiskäyttöisyyden vaikutus käyttöliittymiin

Nykyinen viiden komponentin rakenne säilyy: `automaatio`, `valvomo`, `lukija`, `etusivu` ja `kehitysymparisto`. Yleiskäyttöisyys ei edellytä uutta ohjelmistokomponenttia.

Valvomo näyttää tehtävät, ajot, tulosaineistot ja julkaisujen tilat julkaisumuodosta riippumatta. Se ei oleta, että kaikki tehtävät ovat toistuvia seurantatehtäviä, että kaikilla on raportointijakso tai että jokaisesta ajosta syntyy RSS-item. Etusivu esittelee eri julkaisutyypit ja tarjoaa niihin soveltuvat avauslinkit. `lukija` säilyy RSS:ään erikoistuneena käyttöliittymänä; siitä ei rakenneta kaikkien formaattien yleislukijaa.

V1:ssä ei rakenneta visuaalista julkaisueditoria eikä kaikkien mahdollisten tiedostomuotojen lukijoita. Käyttöliittymien yhteinen koodi pysyy instanssiriippumattomana, eikä siihen kovakoodata aiheita tai julkaisutyyppejä.

## 3. Kehitysympäristön hyväksytty tavoitetila

Ensimmäinen versio pysyy kehitysvaiheessa koko elinkaarensa ajan. Sitä ei oteta vakavaan tuotantokäyttöön eikä sille suunnitella erillistä tuotantoon siirtymistä. Haarasuojausta ei oteta käyttöön ensimmäisessä versiossa, vaikka GitHub-yhteys tai käyttöoikeudet sen mahdollistaisivat. Suorat kehitysvaiheen kirjoitukset sallitaan käyttäjän valtuutuksella. Pull Request -menettelyä voidaan käyttää muutosten katselmointiin ja ihmisen hyväksyntään, mutta se on vapaaehtoinen eikä GitHub teknisesti pakota sitä tai pakollisia tarkistuksia haarasäännöillä.

Haarasuojauksen puuttuminen ei poista automaattisia testejä, dokumentaation laaduntarkistuksia, tietoturvatarkistuksia tai julkaisukohtaisia validointeja. Tarkistusten tulokset käsitellään niiden omien sääntöjen mukaan, eikä epäonnistunutta pakollista tarkistusta saa merkitä onnistuneeksi. Arkiston append-only-eheys ja tehtäväroolien vastuunjako ovat tavoitearkkitehtuurissa kuvattuja tietojen käsittelysääntöjä; ne eivät tarkoita, että ensimmäisessä versiossa otettaisiin käyttöön haarasuojaus tai vakavan tuotantokäytön ympäristö.

GitHubin teknisiä haarasuojaussääntöjä ja vahvempia käyttöoikeusrajoja voidaan arvioida myöhemmässä versiossa, jos Aiheseuraimen käyttötarkoitus muuttuu ja vakava tuotantokäyttö tulee ajankohtaiseksi. Ensimmäisen version kehittämistä tai käyttöä ei saa estää niiden puuttumisen vuoksi.

Muut kehitysympäristön käytännöt säilyvät haarasuojauksesta riippumatta:

- Dependabot seuraa käytössä olevia riippuvuuksia. Päivitykset käsitellään ehdotuksina, eivät automaattisesti julkaistavina muutoksina.
- GitHub Actions -riippuvuudet kiinnitetään commit-SHA:han ja työnkulkujen oikeudet rajataan vähimmäistarpeeseen.
- `SECURITY.md` kuvaa haavoittuvuuksien ilmoitus- ja käsittelytavan.
- Automaattisia laatutarkistuksia laajennetaan toteutuksen edetessä RSS/XML:ään, JSON-skeemoihin, dokumenttilinkkeihin, määritysten eheyteen ja soveltuviin saavutettavuustarkistuksiin.
- Merkittävistä muutoksista voidaan ylläpitää CHANGELOG-tietoja. Ensimmäisessä versiossa ei tehdä GitHub Releases -julkaisuja eikä luoda niihin liittyvää julkaisu- tai päivitystyönkulkua. Hyväksyttyjen kehityksen kiintopisteiden merkitsemiseen voidaan käyttää Git-tageja vain erillisellä päätöksellä; tagi ei itsessään ole ohjelmistojakelu.
- Tavallisista dokumentti- tai koodimuutoksista tai toteutussuunnitelman yksittäisistä väliversioista ei luoda tageja automaattisesti.
- Kun koko toteutussuunnitelma on tarkistettu ja hyväksytty, sen hyväksytty lähtötilanne voidaan merkitä erillisellä annotated Git-tagilla. Tagin nimi ja kuvaus yksilöivät hyväksytyn suunnittelutilanteen.
- Varsinaiset ohjelmistoversiotagit otetaan käyttöön vasta ohjelmiston toteutuksen alettua. Versiotunnisteet noudattavat semanttista versionumerointia, esimerkiksi `v0.1.0`.
- Julkisesta ohjelmistoversiosta voidaan lisäksi luoda GitHub Release. Tagit eivät korvaa commit-historiaa, GitHub Issues -tehtäviä tai toteutussuunnitelman versionumerointia.
- Tagin luominen on erillinen toimenpide: hyväksytyn suunnitteluratkaisun kirjaaminen tähän dokumenttiin ei itsessään luo tagia.

Nämä ovat tavoitetilan päätöksiä, eivät vielä toteutettuja käytäntöjä. Niiden käyttöönotto suunnitellaan vaiheittain. Ensimmäisessä versiossa PR-menettely on vapaaehtoinen, eikä haarasuojausta tai teknisesti pakotettua hyväksyntäporttia oteta käyttöön. Automaattiset testit, laaduntarkistukset ja julkaisukohtaiset validoinnit säilyvät.

## 4. Ehdotettu toteutuksen vaiheistus

1. Ohjelmistorepositorion uuden toteutuksen perustaminen puhtaalta pöydältä hyväksytyn tavoitetilan mukaisesti. Vanhan arkistoidun toteutuksen koodia, skeemoja, määrityksiä, testejä, työnkulkuja tai tietorakenteita ei siirretä eikä käytetä uuden toteutuksen lähtökohtana. Perustamisvaiheessa tarkistetaan, että `.github/dependabot.yml` seuraa GitHub Actions -riippuvuuksia ja että `SECURITY.md` sisältää haavoittuvuuksien turvallisen ilmoittamisen ja käsittelyn ohjeet. Tiedostot ovat jo olemassa; niitä ei luoda uudelleen.
2. Instanssin perustietojen ja ohjelmistokiinnityksen toteutus: `config/instance.json`- ja `config/software.json`-määritykset, `instance.json`-tiedoston yhteinen skeema ja validointi, ohjelmistorevision kanoninen määritys, SHA:han kiinnitetty käynnistystyönkulku sekä CI-tarkistus, joka vertaa JSON-määrityksen ja työnkulun `uses`-viittauksen commit-SHA-arvoja.
3. Instanssin määritysmallin ja rekisterien toteutus: aiheet, profiilit, tehtävätyypit, seurattavat yhdistelmät, ylläpitotehtävien määritykset, lähderekisterit ja muut hyväksytyssä arkkitehtuurissa määritellyt instanssikohtaiset tietoaineistot.
4. Muiden yhteisten skeemojen ja instanssikohtaisten määritysskeemojen toteutus sekä rakenteelliset ja toiminnalliset validoinnit. Jo toteutettujen vaiheiden 4–5 nykyisiä skeemoja laajennetaan yleiskäyttöisyyden edellyttämillä, versioiduilla tietosopimuksilla ennen vaihetta 7; perustietoskeemaa ei toteuteta uudelleen. Yhteiset skeemat sijoitetaan ohjelmistorepoon ja instanssikohtaiset määritystiedot instanssirepoon.
5. Yhteisen tehtäväpyyntömallin ja tehtäväluokkien toisensa poissulkevien skeemojen toteutus ja laajennus: yhteiset kentät sekä tracking-, maintenance- ja production-tehtäväluokan kentät ja validointisäännöt. Aikaväli- ja historiakentät ovat pakollisia vain niitä tarvitseville tehtäville.
6. Yhteisen jonon, käynnistystapojen, tehtäväluokkien reilun valinnan, määräaikojen, vanhenemisen ja rajattujen uudelleenyritysten toteutus.
7. Yleisen toimitus- ja tulossopimuksen sekä tehtäväluokkakohtaisten ehtojen määrittely: tyypitetyt tulosaineistot, nolla tai useita julkaisuja, julkaisumuotokohtaiset skeemat ja adapterit sekä vastaanoton validointi. RSS-vaatimuksia sovelletaan vain RSS-julkaisuihin.
8. Kanonisen run.json-ajotietueen, yhteisen events.jsonl-tapahtumahistorian, tehtäväluokkakohtaisten tilojen ja hyväksyntä-/muutostapahtumien toteutus.
9. Yhteisen raportintekijän peruspromptin ja tehtäväpyynnön ohjeviittausten määrittely ja versionhallinta.
10. Yleisen vastaanottoprosessin ja toimituspaketin käsittelyn toteutus kaikille tuetuille aineisto- ja julkaisutyypeille. A16:n pakolliset tietoturvatarkistukset liitetään vastaanotto- ja julkaisuketjuun alusta lähtien: tarkistuksia ei siirretä myöhempään laatutarkistusten laajennusvaiheeseen. Pakollisen tarkistuksen epäonnistuminen estää kyseisen toimituksen tai julkaisun.
11. Idempotentin julkaisukerroksen ja julkaisumuotokohtaisten adapterien toteutus: RSS sekä itsenäinen HTML-julkaisu, hyväksyttyjen julkisten sisältöjen Pages-rakennus ja julkaisun jälkeinen varmennus.
12. Ylläpidon ehdotus-, tarvittaessa täsmälliseen revisioon sidottu ihmishyväksyntä-, toteutus- ja varmennusprosessi. Ensimmäisessä versiossa PR on vapaaehtoinen katselmointiväline eikä hyväksyntäporttia tai haarasuojausta pakoteta teknisesti. Codexin GitHub-identiteetin erillinen tarkistus ei kuulu ensimmäiseen versioon.
13. Yhteisen käyttöliittymärungon ja instanssiriippumattoman Etusivun toteutus sekä Valvomon tehtävä-, ajo-, aineisto- ja julkaisumuodosta riippumattomat näkymät, mukaan lukien ylläpitotehtävien historia ja hyväksyntätilanne sekä lähdekohtaiset avaus- ja käyttötilastot.
14. RSS-lukijan yhteensopivuuden varmistaminen, eri julkaisumuotojen avaaminen Etusivulta ja käyttöliittymien saavutettavuuden tarkistukset.
15. Integrointi-, palautumis-, tietosopimus- ja kokonaisuustestit, mukaan lukien kertaluonteinen tutkimustehtävä, rakenteinen aineisto, HTML-julkaisu, RSS-adapteri, useita julkaisuja tuottava ajo sekä ohjelmisto- ja instanssirepositorion revisiokiinnitys.
16. Nykyisten automaatioiden mahdollisen siirtymän erillinen suunnittelu ja hyväksyntä.

Vaiheistus on suunnitteluehdotus. Se ei anna lupaa ottaa järjestelmää vakavaan tuotantokäyttöön tai muuttaa nykyisiä automaatioita.

## 5. Myöhempiin versioihin jätetyt kehitystehtävät

Tässä osiossa pidetään kirjaa asioista, jotka on tietoisesti rajattu ensimmäisen version ulkopuolelle tai joiden toteutusta on päätetty lykätä. Ne eivät ole ensimmäisen version avoimia hyväksymiskriteerejä. Asia siirretään toteutussuunnitelman varsinaiseen työvaiheeseen vasta, kun sen toteutusajankohta ja laajuus päätetään.

| Myöhemmäksi jätetty asia | Miksi myöhemmin | Milloin asiaan palataan |
|---|---|---|
| RSS-historian lukemisen optimointi, kuten indeksointi, hakupalvelu tai tiivistelmä-/välimuistiratkaisu | Ensimmäisessä versiossa raportintuottaja lukee koko kyseisen aiheen ja tehtävätyypin RSS-historian suoraan GitHubista. Erillistä hakukerrosta ei tarvita ennen kuin historian koko tai lukemisen kustannus aiheuttaa todellisen ongelman. | Kun RSS-historian koko, käsittelyaika tai raportintuottajan käytettävissä oleva konteksti tekee koko historian lukemisesta epäkäytännöllistä. Alkuperäinen RSS-historia säilyy tällöinkin vertailun lähteenä. |
| Useat samanaikaiset raportintuottajat, tehtävien varaukset ja rinnakkaisuuden hallinta | Ensimmäisessä versiossa on yksi raportintuottaja ja tehtävät käsitellään sarjallisesti. | Kun käyttöön tulee toinen raportintuottaja tai rinnakkaisille ajoille syntyy todellinen tarve. |
| Erilliset GitHub App -identiteetit, rulesetit ja teknisesti rajatut kirjoitusoikeudet | Ne eivät kuulu ensimmäiseen versioon. Nykyinen kehitysmalli käyttää Codex Connector -yhteyttä ja GitHub Actionsin työnkulkukohtaisia oikeuksia. Erilliset identiteetit ja tekniset rajoitukset eivät ole ennalta päätetty myöhempi toteutus, vaan vaihtoehto, jonka tarve arvioidaan uudelleen vain, jos käyttötarkoitus muuttuu ja vakava tuotantokäyttö tulee ajankohtaiseksi. | Vain jos tulevan version käyttötarkoitus ja uhkamalli sitä edellyttävät. |
| Käyttäjäkohtainen tunnistaminen ja erillinen HTTPS-vastaanottopalvelu | Ensimmäisessä versiossa luotetaan Codex Connectorin kautta tehtävään GitHub-toimitukseen; erillistä käyttäjätunnistautumista tai HTTPS-vastaanottopalvelua ei rakenneta. | Kun tuottajia tulee useita, toimituskanava laajenee GitHubin ulkopuolelle tai uhkamalli edellyttää lähettäjäkohtaista tunnistamista. |
| Älykkäämpi epäonnistuneiden tehtävien palautuslogiikka | Ensimmäisessä versiossa käytettävien automaattisten käsittely-yritysten määrät, laskentatavat ja määräajat ovat tehtävätyypin määrityksissä ja tarvittaessa profiileissa määritettäviä konfiguroitavia arvoja; niitä ei kovakoodata. | Kun käytännön ajohistoria osoittaa, että yksinkertainen palautusmalli ei riitä. |
| Ulkoiset ilmoitukset | Ne eivät ole välttämättömiä ensimmäisen version seuranta-, vastaanotto- ja julkaisuketjulle. | Kun ilmoituksille määritellään konkreettinen käyttäjätarve ja kanava. |
| Toimitusten kryptografiset allekirjoitukset ja erilliset tarkistussummat | Ensimmäiseen versioon riittävät toimituspaketin tiedostojen, rakenteen, tunnisteiden ja aktiiviseen tehtävään kuulumisen tarkistukset. | Jos uhkamalli tai toimituskanavan luonne osoittaa vahvemman eheyden todentamisen tarpeelliseksi. |
| Batch-ajot eli usean tehtävän käsittely yhdellä käynnistyksellä | Ensimmäisen version toimintamalli muodostaa yhdellä käynnistyksellä enintään yhden tehtäväpyynnön ja sallii vain yhden aktiivisen tehtävän. | Jos usean tehtävän käsittely yhdellä käynnistyksellä osoittautuu myöhemmin tarpeelliseksi. |

Luettelo kuvaa ensimmäisen version ulkopuolelle rajattuja tai myöhempään tarpeeseen siirrettyjä ominaisuuksia. Kun jokin niistä päätetään ottaa työn alle, sen toteutuksen laajuus ja hyväksymiskriteerit määritellään kyseisessä GitHub Issue -tehtävässä.

## 6. Hyväksymismenettely

Tässä dokumentissa kuvatut arkkitehtuuriratkaisut muodostavat hyväksyttävän suunnittelupohjan. Uusi toteutus suunnitellaan ja rakennetaan puhtaalta pöydältä; vanhaa arkistoitua toteutusta ei käytetä lähtökohtana. Käyttäjä tarkistaa ja hyväksyy toteutussuunnitelman kokonaisuutena ennen varsinaisen toteutustyön käynnistämistä ja muiden toteutustikettien muodostamista. Vaiheen 2 valmisteluun liittyvät tiketit #269–#273 luotiin ennen suunnitelman hyväksyntää poikkeuksena, jotta hyväksyntää edeltävät perustietojen ja käynnistysketjun puutteet voidaan jäljittää ja korjata.

Toteutussuunnitelman hyväksyminen, muiden toteutustikettien muodostaminen ja toteutuksen aloittaminen ovat erillisiä vaiheita. Kaikki Aiheseuraimen kehitystiketit luodaan ja niitä ylläpidetään ohjelmistorepositoriossa `mikknikk/aiheseurain`, myös silloin, kun tehtävän muutokset kohdistuvat instanssirepoon `mikknikk/aiheseuranta`. Instanssirepositoriossa ei ylläpidetä erillistä kehitystikettijonoa. Vaiheen 2 tiketit #269–#273 ovat edellä kuvattu hyväksyntää edeltävä poikkeus. Ensimmäiseen versioon ei kuulu tuotantoon siirtymistä. Nykyisten automaatioiden ajastuksia, ohjeita, kehotteita tai kohdekeskusteluja ei muuteta ilman erillistä lupaa.

### Versiohistoria

- **0.3.171 (1.12.2026):** täsmennettiin, että `production`-tehtäväluokan suoritustapa on riippumaton tehtävätyypistä ja voi olla manuaalinen, ajastettu tai tapahtumaperusteinen.

- **0.3.170 (1.12.2026):** täsmennettiin kertaluonteisen ja tarvittaessa toistuvan sisällöntuotannon omaksi `production`-tehtäväluokaksi, erilleen `tracking`- ja `maintenance`-luokista. Tehtävätyyppi määrittelee käsittelyn ja suoritustapa käynnistämisen; kumpikaan ei määrää julkaisumuotoa.

- **0.3.171 (1.12.2026):** täsmennettiin, että `production`-tehtäväluokan suoritustapa on riippumaton tehtävätyypistä ja voi olla manuaalinen, ajastettu tai tapahtumaperusteinen.

- **0.3.170 (1.12.2026):** täsmennettiin kertaluonteisen ja tarvittaessa toistuvan sisällöntuotannon omaksi `production`-tehtäväluokaksi, erilleen `tracking`- ja `maintenance`-luokista. Tehtävätyyppi määrittelee käsittelyn ja suoritustapa käynnistämisen; kumpikaan ei määrää julkaisumuotoa.

- **0.3.169 (1.12.2026):** hyväksyttiin yleiskäyttöisen tiedonkeruun ja julkaisemisen arkkitehtuuriperiaate. Erotettiin aihe, tehtävätyyppi, suoritustapa, tulosaineisto ja julkaisu; täsmennettiin kertaluonteisen sisällöntuotannon tarve, yleinen toimitusmalli, RSS-adapterin rajaus, JSON- ja HTML-v1-vähimmäistuki sekä vaikutukset vaiheisiin 4–15. Nykyisiä skeemoja tai automaatioita ei muutettu tässä dokumentointimuutoksessa.

- **0.3.168 (1.12.2026):** täsmennettiin vaiheen 6 tietosopimusten toteutunut kalenteriaikakäyttäytyminen, cron-ajastuksen tulkinta, jonotarkistushistorian tavoiteväli sekä konfiguroitavat CAS-konfliktien uudelleenyritykset. Kirjattiin ensimmäisen instanssi-integraation rajat ja tarkistushistorian vastuut.

- **0.3.167 (1.12.2026):** kirjattiin hyväksytyt vaiheen 6 tietosopimukset: aihekohtainen `initial_due_at`, instanssin jonon reiluusasetukset, CAS-konfliktien yritysraja ja tarkistusväli, tehtävätyyppi- ja ylläpitotehtäväkohtaiset määräaika-/uudelleenyrityspolitiikat, yksilölliset manuaalipyynnöt, tapahtumatriggerien kulutuksen jäljitettävyys sekä concurrency- ja Git fast-forward/CAS -pohjainen atominen tehtävänvaraus. Päätökset dokumentoitiin ennen instanssi-integraation toteutusta; nykyisiä määrityksiä tai automaatioita ei aktivoitu.

- **0.3.166 (30.11.2026):** keskitettiin instanssin ohjelmistorevision SHA-kiinnityksen tarkistuslogiikka ja testit ohjelmistorepoon. Instanssirepoon jätettiin vain instanssikohtainen `config/software.json` ja käynnistystyönkulku; yhteinen uudelleenkäytettävä työnkulku hakee instanssin määritykset ja suorittaa tarkistuksen ohjelmistorepon kiinnitetystä revisiosta. Tarkistus kattaa myös käynnissä olevan uudelleenkäytettävän työnkulun revision vastaavuuden. Instanssikohtainen README ja rakennekuvaus säilyivät instanssirepossa.
- **0.3.165 (30.11.2026):** kirjattiin vaiheen 2 toteutuksen valmistuminen ja hyväksyntä. Instanssin perustietoskeema, uudelleenkäytettävä käynnistystyönkulku sekä instanssin SHA-kiinnitetty käynnistysketju testattiin; Pages-julkaisun asetus tarkistettiin pois käytöstä. Hyväksyttyjä arkkitehtuuriratkaisuja ei muutettu.
- **0.3.164 (30.11.2026):** toteutussuunnitelma hyväksyttiin kokonaisuutena. Hyväksytty versio toimii vaiheen 2 toteutuksen perustana; hyväksyntä ei merkitse vaiheen 2 toteutuksen valmistumista.

- **0.3.163 (30.11.2026):** täsmennettiin vaiheen 2 perustietoskeeman kuuluminen `config/instance.json`-määrityksen yhteyteen ja erotettiin se vaiheen 4 muista skeemoista. Kirjattiin vaiheen 2 tikettien ennakkoluonti rajatuksi poikkeukseksi, määrättiin kaikki kehitystiketit ohjelmistorepon ylläpidettäviksi ja täsmennettiin hyväksyntämenettely.

- **0.3.162 (30.11.2026):** määriteltiin instanssin `config/software.json` ohjelmistorevision kanoniseksi määritykseksi, samaan commit-SHA:han sidottu GitHub Actions -käynnistystyönkulku ja CI:n vastaavuustarkistus. Täsmennettiin `software_revision`- ja `instance_revision`-kenttien vastuut sekä lisättiin instanssin perustaminen ja ohjelmistokiinnityksen validointi toteutusvaiheistukseen.

- **0.3.161 (30.11.2026):** yhdenmukaistettiin RSS-historian polku muotoon `feeds/{topic_id}/{task_type_id}.xml`, täsmennettiin julkisen repositorion tietoturvan ennaltaehkäisy- ja havaitsemisraja, rajattiin GitHub Releases ensimmäisen version ulkopuolelle, vahvistettiin ensimmäisen instanssirepositorion nimeksi `mikknikk/aiheseuranta` ja korjattiin toteutusvaiheen ensimmäinen kohta tarkistamaan jo olemassa olevat tietoturva- ja riippuvuustiedostot.

- **0.3.160 (30.11.2026):** korjattiin HTML-perusrakenteen sisäisen linkin otsikkoankkuri.

- **0.3.159 (30.11.2026):** korjattiin vanhentuneet sisäiset viittaukset, lisättiin Etusivun toteutus vaiheistukseen sekä täsmennettiin, että Dependabotin määritys ja `SECURITY.md` luodaan repositorion perustamisvaiheessa. GitHub Actions -työnkulkujen riippuvuudet kiinnitettiin tarkistettuihin commit-SHA-tunnisteisiin.

- **0.3.158 (30.11.2026):** täsmennettiin, että GitHub Releases -jakelumalli, semanttinen versionumerointi ja commit-SHA-kiinnitys on jo päätetty ja että toteutustiketeissä ratkaistaan vain tekniset yksityiskohdat. Lisättiin yhteinen etusivu osaksi käyttöliittymätoteutusta.

- **0.3.156 (30.11.2026):** siistittiin vielä kehitysversion käyttöä kuvaavaa sanastoa: korvattiin ensimmäisen version yhteydessä tarpeettomat tuotantokäyttöönotto- ja tuotantoajo-termit täsmällisillä käyttöönotto- ja suoritusilmauksilla.

- **0.3.155 (30.11.2026):** yhdenmukaistettiin myös arkkitehtuuriperiaatteiden toimituskanavan ja julkaisukerroksen kuvaukset ensimmäisen version kehitysmalliin. Poistettiin Codex Connectorin haararajoitusten teknistä varmentamista edellyttävät vanhat kohdat ja erotettiin myöhempien versioiden suojausmalli ensimmäisestä versiosta. Korjattiin tuotantoajoon viittaavaa sanastoa.

- **0.3.154 (30.11.2026):** viimeisteltiin kehitysympäristön käytäntöjen yhtenäinen luettelo, poistettiin viimeinen päällekkäisyys, korjattiin annotated Git-tag -termi ja synkronoitiin vaatimusmäärittelyn viittaus versioon 0.12.111.

- **0.3.153 (30.11.2026):** yhdenmukaistettiin ihmishyväksynnän toimintatapa haarasuojauksen puuttumisen kanssa: PR on vapaaehtoinen katselmointiväline, hyväksyntä sidotaan täsmälliseen muutossisältöön ja revisioon, eikä hyväksyntäporttia pakoteta teknisesti. Korjattiin vaatimusmäärittelyn toimituskanavan ja myöhempien versioiden suojausmallin erottelu. Poistettiin kehitysympäristön käytäntöjen päällekkäinen luettelo ja päivitettiin tila sekä sanasto. Synkronoitiin vaatimusmäärittelyn viittaus versioon 0.12.110.

- **0.3.152 (30.11.2026):** poistettiin tyhjä avoimien teknisten yksityiskohtien luku, koska A1–A21 on ratkaistu eikä uusia avoimia arkkitehtuuripäätöksiä ole. Siirrettiin versiohistoria dokumentin loppuun hyväksymismenettelyn jälkeen. Täsmennettiin myöhempiin versioihin jätettyjen tehtävien käsittelyä sekä synkronoitiin vaatimusmäärittelyn viittaus versioon 0.12.109.

- **0.3.149 (30.11.2026):** korjattiin yleisen tehtävän valmistumisen RSS-julkaisuehto tehtäväluokkatietoiseksi, erotettiin määräajan umpeutuminen tuottajan `failed`-tuloksesta ja määriteltiin sen ajon lopputilaksi `timed_out`. Täsmennettiin, ettei hyväksyntää odottava ylläpitotehtävä pidä yhteisen jonon aktiivista paikkaa varattuna ja että hyväksyntä voi käynnistää uuden suorituksen samalla ylläpitotehtävän tunnisteella. Tehtäväluokkien reiluus säilyy deterministisenä: määräaika ei ohita vuorottelua tai saman luokan ikäjärjestystä ensimmäisessä versiossa. Ei muutettu automaatioita, skeemoja, testejä, työnkulkuja tai GitHub-asetuksia.

- **0.3.148 (30.11.2026):** harmonisoitiin A21:n jälkeiset yhteiset tehtävä-, ajo-, tila- ja tapahtumasopimukset. Korjattiin tuottajan tulostilat erilleen tehtävän elinkaaresta, määriteltiin yksi kanoninen tapahtumaluettelo ja sen soveltuvuus tehtäväluokittain, täsmennettiin saman suorituksen teknisten uusintojen ja uuden varsinaisen suorituksen `run_id`-säännöt, erotettiin hyväksyntää odottava tehtävä ehdotuksen erillisestä hyväksyntätilasta, säilytettiin A20:n rajattu autonomia sekä synkronoitiin Valvomon yleiskuva ja ajohistoria tehtäväluokkatietoisiksi. Korjattiin myös vanhat koodimuotoilun virheet. Ei muutettu toteutusta, skeemoja, testejä, työnkulkuja, GitHub-asetuksia tai automaatioita.

- **0.3.147 (30.11.2026):** yhtenäistettiin A21:n jälkeinen tehtäväluokkien yhteinen suoritus- ja vastaanottomalli. Määriteltiin kanoninen ylläpitotehtävän toimitus- ja tulosobjekti, erotettiin tuottajan tulos, vastaanoton tila, tehtävän elinkaari, hyväksyntä, muutoksen tila ja RSS-julkaisu, koottiin ylläpidon tapahtumatyypit yhteen luetteloon sekä täsmennettiin hyväksynnän sitominen täsmälliseen muutossisältöön/revisioon. Yhtenäistettiin jonon valinta, vanheneminen ja uudelleenyritysten reiluus sekä päivitettiin toteutusvaiheistus. Codexin GitHub-identiteetin erillinen tarkistus jätettiin ensimmäisen version ulkopuolelle. Ei toteutettu koodia, skeemoja, testejä, työnkulkuja, GitHub-asetuksia tai automaatiomuutoksia.

- **0.3.146 (30.11.2026):** synkronoitiin A21:n hyväksytty malli koko tehtäväpyynnön, yhteisen jonon, ajohistorian ja vaiheistuksen kanssa. Erotettiin seuranta- ja ylläpitotehtävien luokkakohtaiset tietosisällöt, lisättiin ylläpidon tapahtumat ja tuloksen käsittelymalli sekä laajennettiin vaiheistus kattamaan ylläpitotehtävien suoritus ja Valvomon ylläpitohistoria. Erillinen Codexin GitHub-identiteetin tarkistus rajattiin ensimmäisen version ulkopuolelle. Ei toteutettu skeemoja, koodia, työnkulkuja, GitHub-asetuksia tai automaatiomuutoksia.

- **0.3.145 (30.11.2026):** kirjattiin hyväksytty A21:n ylläpitotehtävien tietomalli ja suoritusprosessi: yhteinen tyypitetty tehtäväpyyntömalli, ylläpitotehtävän ja suorituksen erilliset tunnisteet, käynnistystavat, reilu sarjallinen jonotus, elinkaaritilat, ensimmäisen version ylläpitotoimintojen rajaus, Codexin rooli ja oikeusrajat, GitHub Pull Request -hyväksyntä sekä Valvomon ylläpitohistorian tietotarpeet. A21 poistettiin avoimista suunnittelukysymyksistä. Toteutusta, skeemoja, GitHub-asetuksia, testejä, työnkulkuja tai automaatioita ei muutettu.

- **0.3.144 (30.11.2026):** yhdistettiin käynnistys- ja tuottajapromptien versionhallintamallit yhteiseen `registry.json`-rekisteriin ja yhtenäiseen `.txt`-versiotiedostojen käytäntöön; täsmennettiin käynnistyspromptien käyttöönoton täsmäytys sekä tuottajapromptien revisiosidonnainen käyttö. Lisättiin A21 avoimeksi suunnittelukokonaisuudeksi ylläpitotehtävien tietomallista ja suoritusprosessista. Korjattiin vaatimusmäärittelyn viittaus, suunnitelman otsikkonumerointia ja kehityskäytäntöjen label-luetteloa. Varsinaisia promptitiedostoja, rekisteritietueita, skeemoja, toteutusta, testejä, työnkulkuja tai automaatioita ei luotu tai muutettu.

- **0.3.143 (30.11.2026):** kirjattiin hyväksytty yhteisten ja tuottajakohtaisten promptien versionhallintamalli: ohjelmistorepon `prompts/`-hakemisto, erilliset käynnistys- ja peruspromptit, käyttötarkoituskohtaiset tunnisteet ja semanttinen versiointi, kopioitavuus esimerkiksi ChatGPT:n ajastettuihin tehtäviin sekä muuttumattomiin revisioihin sidottu käyttö. Promptien päivitys ei muuta käytössä olevia ajastettuja tehtäviä automaattisesti. Valmiiksi koottavat promptikokonaisuudet jätettiin myöhempään kehitykseen. Varsinaisia promptitiedostoja, testejä, integraatioita, työnkulkuja tai automaatioita ei tässä muutoksessa luotu tai muutettu.

- **0.3.142 (30.11.2026):** kirjattiin hyväksytty A20:n älykkään ylläpidon toimintamalli: aiheista ja tehtävätyypeistä riippumattomat ylläpitotehtävät, itsenäinen uusien lähteiden etsintä ja lähde-ehdotusten käsittely, yhteinen sarjallinen tehtäväjono, kolme toimintatasoa, rajatut itsenäiset muutokset, luottamuksen ja epävarmuuden arviointi, ihmisen hyväksyntää edellyttävät muutokset, auditointijälki, pakolliset deterministiset tarkistukset sekä virheistä palautuminen. A20 poistettiin avoimista suunnittelukysymyksistä. A15:n Valvomoon lisättiin neljäs Ylläpito-näkymä ja ensimmäisen version GitHub-pohjainen hyväksyntämenettely; myöhempi hyväksyntä Valvomossa sidottiin A19:n käyttöoikeusmalliin. Toteutusta, skeemoja, testejä, työnkulkuja, käyttöoikeuksia tai automaatioita ei muutettu.

- **0.3.141 (30.11.2026):** kirjattiin hyväksytty A19:n myöhempi käyttöoikeusmalli: julkisen ja rajatun tiedon luokittelu ja erottelu, myöhemmän tunnistautumisen ja vähimpien oikeuksien periaatteet, salaisuuksien erillinen säilytys, auditointijälki sekä yhteensopivuus A16:n ja A18:n kanssa. A19 poistettiin avoimista suunnittelukysymyksistä. Ensimmäisen version julkista toimintamallia, tunnuksia, käyttöoikeuksia, salaisuuksienhallintaa, auditointia tai automaatioita ei muutettu.

- **0.3.140 (30.11.2026):** kirjattiin hyväksytty A16:n julkisten sisältöjen tietoturvatarkistusten malli: koko julkisen repositorion ja Pages-julkaisuketjun kattavuus, tarkistettavat tietoluokat ja automaattiset tarkistusmenetelmät, löydösten vakavuudet ja julkaisun estäminen, löydöskohtaiset perustellut poikkeukset, pakollinen tarkistusjärjestys sekä testausperiaatteet. A16 poistettiin avoimista suunnittelukysymyksistä. Skannereita, sääntöjä, testejä, työnkulkuja, julkaisuasetuksia tai automaatioita ei toteutettu.


- **0.3.139 (30.11.2026):** hyväksyttiin seurattavan yhdistelmän pysyvä `tracking_id`-tunniste, sen välittäminen tehtäväpyyntöön ja ajohistoriaan sekä yhdistelmien näyttäminen Valvomossa. RSS-syötteiden nykyinen aihe–tehtävätyyppi-kohtainen nimeäminen säilytettiin; eri `tracking_id`-tunnisteiset yhdistelmät käyttävät samaa syötettä, jos niiden aihe ja tehtävätyyppi ovat samat.
- **0.3.138 (30.11.2026):** kirjattiin hyväksytty A15:n Valvomon malli: yleiskatsaus, aihe- ja ajohistorianäkymät, lähdetilastojen sijoittuminen, navigointi ja URL-rakenne, julkisen vain luku -käyttöliittymän tietolähteet ja päivitystapa sekä automaattisesti testattavien saavutettavuusvaatimusten priorisointi. Näppäimistö- ja ruudunlukijakäytön käytännön testaus huomioidaan toteutuksessa, mutta sitä ei asetettu ensimmäisen version automaattiseksi hyväksymisehdoksi. A15 poistettiin avoimista suunnittelukysymyksistä. Käyttöliittymää, testejä, Pages-julkaisua tai automaatioita ei toteutettu.

- **0.3.137 (30.11.2026):** kirjattiin hyväksytty A14:n yhteisen raportintekijän peruspromptin malli: tehtäväpyynnön ja ohjeiden lukemisjärjestys sekä etusijasäännöt, lähteiden ja epävarmuuden käsittely, virhetilanteiden rajat, toimituspaketin muodostaminen, ohjelmistorevisioon sidottu versionhallinta, tuottajariippumattomuus ja testauksen arviointiperiaatteet. A14 poistettiin avoimista suunnittelukysymyksistä. Varsinaista promptitiedostoa, testejä, integraatiota tai automaatiomuutoksia ei tehty.

- **0.3.136 (30.11.2026):** kirjattiin hyväksytty A4:n tiedostoroolimalli: ohjelmistorevisioon sidotut yleiset roolityypit ja parametriskeemat, tehtävätyyppikohtaiset pysyvät `file_id`-tunnisteet, `status_requirements`- ja `max_count`-säännöt, roolien riippuvuudet, oletusarvojen ratkaiseminen `resolved_config`-snapshotiin sekä puuttuvien, ylimääräisten ja ristiriitaisten tiedostojen hylkääminen. A4 poistettiin avoimista suunnittelukysymyksistä. Skeemoja, validointikoodia, testejä, työnkulkuja tai automaatioita ei toteutettu.

- **0.3.135 (29.11.2026):** kirjattiin hyväksytty A3:n raportoitavien havaintojen tehtävätyyppikohtainen kategoriarakenne ja elinkaari: pysyvät tunnisteet, nimet ja käyttörajat, yksi ensisijainen kategoria havaintoa kohti, tuntemattomien ja käytöstä poistettujen tunnisteiden validointi, historiallisten määrityssnapshotien säilyttäminen sekä kategorioiden muuttamisen ja käytöstä poistamisen säännöt. A3 poistettiin avoimista suunnittelukysymyksistä. Raportoitavat kategoriat pidettiin erillään laaduntarkistusten vakavuusluokista. Skeemoja, validointikoodia, testejä, työnkulkuja tai automaatioita ei toteutettu.

- **0.3.134 (29.11.2026):** kirjattiin hyväksytty A2:n laaduntarkistusmalli pysyvään skeemasuunnittelun osioon: kahdeksan uudelleenkäytettävää tarkistustyyppiä oletusparametreineen, tehtävätyyppikohtainen valinta, ennen ajoa muuttumattomaan `resolved_config`-snapshotiin ratkaistavat parametrit, tarkistuskohtaiset parametriskeemat ja riippuvuuksien validointi sekä tuottajan ja vastaanottajan vastuurajat. A2 poistettiin avoimista suunnittelukysymyksistä. Skeemoja, tarkistusten toteutusta, testejä, työnkulkuja tai automaatioita ei luotu tai muutettu.

- **0.3.133 (29.11.2026):** kirjattiin hyväksytty A1:n skeemamalli: itsenäisten tietoaineistojen skeemaluettelo ja vastuut, yhteisten osaskeemojen käyttö, kenttien pakollisuus- ja null-säännöt, viittausten eheys, rakenteellisen ja toiminnallisen validoinnin työnjako, tietosopimusten semanttinen versiointi sekä formaattikohtaiset testausvaatimukset. A1 poistettiin avoimista suunnittelukysymyksistä. A5:n, A6:n, A7:n ja A8:n hyväksyttyjä tietomalleja ei avattu uudelleen. Skeematiedostoja, validointikoodia, testejä, työnkulkuja tai automaatioita ei toteutettu.

- **0.3.132 (27.11.2026):** kirjattiin hyväksytty A18:n ohjelmisto- ja instanssirepositorion toimitusmalli pysyvään arkkitehtuuriosioon. Määriteltiin GitHub Releases -jakelu, semanttinen versionumerointi ja commit-SHA:han kiinnittäminen, ylläpitäjän hyväksymät päivitykset, yhteensopivuus- ja migraatiotarkistukset, tietomuutokset huomioiva palautus, repositorio- ja revisiokohtaiset tiedostoviittaukset sekä uuden instanssin aloituspohja. A18 poistettiin avoimista suunnittelukysymyksistä. Toteutusta, skeemoja, testejä, työnkulkuja tai automaatioita ei muutettu.

- **0.3.131 (27.11.2026):** erotettiin avoimien suunnittelukysymysten ryhmäotsikoiden tunnisteet R1–R5 yksittäisten tehtävien A1–A20-tunnisteista. Yksittäisten tehtävien tunnisteita, sisältöä tai järjestystä ei muutettu. Synkronoitiin vaatimusmäärittely ja README.

- **0.3.130 (27.11.2026):** kirjattiin yleinen periaate, jonka mukaan toiminnan muuttamiseen tarkoitetut numeeriset raja-arvot, aikavälit ja säilytysajat määritellään konfiguraatiossa, ellei niiden kiinteyttä ole erikseen hyväksytty. Täsmennettiin A17:n teknisten suorituslokien 90 päivän ja yksityiskohtaisen diagnostiikan 30 päivän säilytysajat keskitetyn säilytyspolitiikan oletusarvoiksi ja konfiguroitaviksi arvoiksi. Pysyvä ajohistoria ja toimituspakettiarkiston säilytysperiaatteet sekä A11:n kiinteä 15 minuutin tarkistusväli säilytettiin ennallaan. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.129 (27.11.2026):** kirjattiin hyväksytty A8:n lähdekohtaisten tilastojen malli pysyvään lähdetilastojen suunnitteluosioon. Täsmennettiin yksittäisen avausyrityksen tunniste, idempotentti laskenta, lähde- ja kanavakohtainen koonti, avaus- ja ajokohtaiset onnistumisasteet, kanoniseen ajohistoriaan perustuva laskenta, konfiguroitavat tarkastelujaksot ja hälytysrajat sekä sovelluksen yleisen aikavyöhykkeen käyttö kaikissa aikarajauksissa. A8 poistettiin avoimista suunnittelukokonaisuuksista. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.128 (27.11.2026):** hyväksyttiin A7:n lähde-ehdotuksen täydennetty tietomalli, mukaan lukien raportintuottajan valinnainen luotettavuusarvio, ehdotuksen alkuperä- ja perustelutiedot, tunnisteiden luonti vasta rekisteriin siirrettäessä, duplikaattien käsittely sekä hyväksynnän ja varmennetun rekisteriin siirron erottaminen. Lisäksi hyväksyttiin yleisen Codex-pohjaisen älykkään ylläpidon hybridiperiaate: ylläpitoarvio voi täydentää tuottajan arviota, mutta deterministiset tarkistukset säilyvät pakollisina ja ylläpitoajot kuuluvat samaan sarjalliseen tehtäväjonoon. A7 poistettiin avoimista suunnittelukokonaisuuksista ja yleinen ylläpitomalli lisättiin uutena A20-kokonaisuutena. Toteutusta, skeemoja, testejä, automaatioita tai käyttöoikeuksia ei muutettu.

- **0.3.127 (26.11.2026):** kirjattiin hyväksytty A5:n toimitusmetatietojen täydennetty malli pysyvään lukuun 2.6.11. Täsmennettiin kuusi tietoryhmää, lähde-, sisältökanava- ja tarkistusyritystietueet, havaintoyhteenveto, yksittäisten havaintojen erillinen tiedosto, pakollisuus- ja johdonmukaisuussäännöt sekä tuottajan ja vastaanottajan tietojen rajat. A5 poistettiin avoimista suunnittelukokonaisuuksista. Skeemat ja testit jäivät myöhempään toteutustyöhön.



- **0.3.126 (26.11.2026):** korjattiin A6:n aikaleimasäännöt aiemmin hyväksytyn järjestelmätason aikavyöhykemallin mukaisiksi: kaikki Aiheseuraimen muodostamat ja tallentamat aikaleimat, myös tapahtumahistorian `occurred_at` ja RSS-itemin `pubDate`, esitetään muutettavan yleisen `timezone`-asetuksen paikallisena aikana ja numeerisella UTC-offsetilla. Oletus on `Europe/Helsinki`; aihe-, profiili- ja tehtävätyyppikohtaiset asetukset eivät voi ylikirjoittaa järjestelmän aikavyöhykettä. UTC:tä käytetään tarvittaessa vain sisäiseen ajanhetkien vertailuun.

- **0.3.125 (26.11.2026):** hyväksyttiin A6:n vastaanottajan ajotietomallit: erotettiin tuottajan toimitusmetatiedot, kanoninen run.json-ajotietue ja append-only events.jsonl-tapahtumahistoria; määriteltiin erilliset tuottajan, vastaanoton, julkaisun ja ajon kokonaislopputilan näkökulmat, tunnisteiden tehtävät, tapahtumien perusrakenne ja tyyppiryhmät, aikaleima- ja järjestyssäännöt sekä ristiriitojen ja puuttuvien tietojen varovainen käsittely. A6 siirrettiin pysyväksi periaatteeksi ja poistettiin avoimista suunnittelukokonaisuuksista. Lopulliset skeemat ja validointitoteutus jäivät myöhempään skeematyöhön. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.124 (26.11.2026):** hyväksyttiin A17:n historiatietojen säilytysmalli: kanoniset ajotietueet ja tapahtumahistoriat säilytetään pysyvästi, tavalliset tekniset lokit 90 päivää ja yksityiskohtainen diagnostiikka 30 päivää ajon päättymisestä, palautumisen väliaineistoa suojataan ja muut väliaineistot siivotaan tarpeen päätyttyä. Määriteltiin historian palautus- ja raportointikäyttö, poistojen pysyvä jäljitettävyys, säilytyspoikkeukset sekä keskitetyn versionoidun säilytyspolitiikan periaate. A17 siirrettiin pysyväksi periaatteeksi ja poistettiin avoimista suunnittelukokonaisuuksista. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.123 (26.11.2026):** hyväksyttiin A13:n toimituspakettien säilytysmalli: inbox on väliaikainen jono, arkisto append-only ja alkuperäispaketit säilytetään toistaiseksi; inboxista poistaminen edellyttää varmennettua arkistointia ja takaisinlukua. Keskeneräisiä ja palautumisen kannalta tarpeellisia toimituksia suojataan, kapasiteettipaine johtaa hallittuun pysäytykseen eikä arkiston automaattiseen poistamiseen. A13 siirrettiin pysyväksi periaatteeksi ja poistettiin avoimista suunnittelukokonaisuuksista. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.
- **0.3.120 (26.11.2026):** hyväksyttiin A11:n ajojen käynnistämisen toimintamalli: yhteinen 15 minuutin tarkistus, erillinen raportintuottajan noutoajastus, sama logiikka manuaalisille käynnistyksille, yhdistelmäkohtainen suoritusväli samassa seurattavan aihe-/profiili-/tehtävätyyppiyhdistelmän määrityksessä, aikavyöhyke- ja aikavälirajat, reilu yhden tehtävän valinta, sarjallisuus sekä käynnistystapahtumien jäljitettävyys. Täsmennettiin, että ensimmäinen versio käyttää nykyistä Codex Connector -yhteyttä ilman erillistä tuottajan GitHub Appia; App-malli jää myöhempien versioiden vaihtoehdoksi. Toteutusta, automaatioita tai GitHub-asetuksia ei muutettu.
- **0.3.119 (25.11.2026):** hyväksyttiin A10.6:n käyttöönoton oikeus- ja suojaustestien tavoitemalli: testataan identiteettien sallitut ja kielletyt toiminnot eristetyssä ympäristössä, arkiston append-only-eheys, julkaisun validointi- ja palautusketju sekä ohjelmistorepon käytön versionlukitus ja ohjeistus. Päätettiin, että vaikeasti tai suhteettoman monimutkaisesti toteutettavat suojaukset voidaan siirtää myöhempään versioon; turvallisuutta ei tällöin kierretä laajentamalla oikeuksia, vaan suojausta tarvitseva toiminto rajataan pois ensimmäisestä versiosta, kunnes sen turvallisuus voidaan todentaa. Samalla tarkennettiin A10.5:n ohjelmistojakelua: instanssin Actions voi kutsua ohjelmistorepon uudelleenkäytettäviä työnkulkuja tai ladata koodin lukitusta revisiosta ilman yhteisen koodin kopiointia instanssirepoon. Toteutusta, testejä, tunnistautumisia tai GitHub-asetuksia ei muutettu.
- **0.3.118 (25.11.2026):** hyväksyttiin A10.5:n Pages-julkaisun tavoitemalli: automaattinen ja manuaalinen käynnistys samoilla ehdoilla, yksilöityyn commit-revisioon sidottu rajattu artifact, pakolliset julkaisua estävät tarkistukset, julkaisujen sarjallisuus, julkisen sisällön jälkivarmennus sekä palautus uutena korjaavana commitina normaalin julkaisuketjun kautta. Lisäksi päätettiin, että kaikki instanssirepossa tarvittavat Actions-työnkulut ja muu koodi ovat saatavilla ohjelmistoreposta asennus-, käyttöönotto-, päivitys- ja palautusohjeineen. Teknistä toteutusta, työnkulkuja, asetuksia tai testejä ei muutettu.

- **0.3.117 (25.11.2026):** hyväksyttiin A10.4:n oikeuksien tavoitemalli: tuotantotuottajalle luodaan erillinen GitHub App, jonka kirjoitusoikeus rajataan `raportit-inbox`-haaraan; vastaanottajan tunnistautuminen erotetaan tuottajan Appista ja kehitysvaiheen Codex Connector -ylläpitoyhteydestä. Vastaanottajalle käytetään ensisijaisesti GitHub Actionsin rajattuja `GITHUB_TOKEN`-oikeuksia ja tarvittaessa omaa Appia. GitHub ruleseteillä rajataan haarapäivitykset, ja arkiston append-only-eheys tarkistetaan erikseen. Tekninen toteutettavuus, asetukset ja oikeustestit ovat avoinna. Toteutusta, tunnistautumisia, automaatioita tai GitHub-asetuksia ei muutettu.

- **0.3.116 (25.11.2026):** päätettiin A10.3:ssa `main`- ja `raportit-arkisto`-haarojen suojausperiaatteet: molempien poistaminen ja force push estetään; `main`-haaraan sallitaan suorat kehitysvaiheen kirjoitukset ja muutokset tarkistetaan, julkaisu edellyttää onnistunutta validointia, ja arkiston tuotantotietojen append-only-eheys varmennetaan erikseen. Tarkistusten ohitus rajattiin dokumentoituihin poikkeuksiin. Käyttäjä valtuutti avustajan tekemään kehitysvaiheessa muutoksia kaikkiin haaroihin; tämä ei muuta tuotantoroolien vastuunjakoa eikä arkiston tuotantohistorian muuttumattomuutta. GitHub-asetusten tekninen käyttöönotto ja Codex Connectorin oikeuksien varmennus jäivät avoimiksi. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.115 (25.11.2026):** päätettiin A10.2:ssa kirjoitusvastuiden raja: raportintuottaja saa toimittaa vain `raportit-inbox`-haaraan, ja vastaanottaja vastaa yksin `raportit-arkisto`- ja `main`-haarojen muutoksista. Täsmennettiin, että tämä on toimintaperiaate, jonka tekninen toteutettavuus Codex Connectorin repositoriotasoisten oikeuksien kanssa on vielä varmennettava ennen tuotantokäyttöä. Korjattiin vanhat ristiriitaiset säilytys- ja Valvomon tietolähdekuvaukset. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.114 (25.11.2026):** muutettiin vastaanotto- ja arkistointimallia: `raportit-inbox` sisältää vain käsittelemättömät toimitukset; kaikki käsitellyt toimitukset alkuperäispaketteineen, hyväksyttyinä tai hylättyinä, sekä välituloksineen ja virhetietoineen siirretään `raportit-arkisto`-haaraan. Valvomo käyttää arkistohaaraa vastaanotto- ja käsittelyhistorian lähteenä. Arkistointi varmennetaan ennen inbox-toimituksen poistamista. `main`-haaraan julkaistaan toimituksista vain hyväksytyt RSS-itemit ja syötetiedostot. Tämä päätös korvaa aiemman 0.3.113-version säilytysmallin. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.113 (25.11.2026):** täsmennettiin, että vastaanottohaaraan säilytetään kaikki vastaanotetut alkuperäiset toimituspaketit muuttumattomina, myös hylätyt toimitukset. Vain hyväksytyt paketit kopioidaan lisäksi `main`-haaraan. Valvomon tulee näyttää myös hylättyjen toimitusten tilat, validointitulokset ja virhetiedot; tietojen tekninen lukutapa ja esitysmuoto jätettiin A10:n jatkosuunnitteluun. Tämä säilytysmalli korvattiin versiossa 0.3.114.

- **0.3.112 (25.11.2026):** hyväksyttiin aiheen ja tehtävätyypin yhdistelmään perustuva RSS-syötteen identiteetti ja polkurakenne, Pages-artifactin erillinen muodostaminen vain hyväksytystä sisällöstä sekä hyväksytyn alkuperäisen toimituspaketin säilyttäminen `main`-haarassa. Synkronoitiin avoimien teknisten yksityiskohtien tunnisteet A-etuliitteisiksi, poistettiin ratkaistu A10.1 avoimista tehtävistä ja yhdenmukaistettiin luettelot vaatimusmäärittelyn kanssa. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.111 (25.11.2026):** hyväksyttiin idempotenssin ja virhetilanteiden käsittelyperiaatteet, julkaisun repositoriotason ja julkisen saatavuuden erillinen varmennus sekä vastaanotto- ja julkaisuprosessin päästä päähän -hyväksymiskriteerit. Avoimien kohtien luettelosta poistettiin jo aiemmin hyväksytty 9.3 sekä nyt hyväksytyt 9.7–9.9. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.
- **0.3.110 (25.11.2026):** hyväksyttiin vastaanoton ja julkaisun työnkulun tilat ja poikkeustilat, vastaanotto- ja julkaisutyönkulkujen vastuut, julkaisun atomisen Git-commitin rajaus sekä myöhäisten toimitusten erillinen tapahtumakirjaus. Kohta 9.6 poistettiin avoimista kohdista. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.109 (25.11.2026):** hyväksyttiin vastaanoton validoinnin järjestys ja keskeyttämisehdot, tunnisteiden ja ajolle kiinnitettyjen revisioiden vastaavuus, tiedostoluettelon rajaus (metadata.json ei sisälly omaan luetteloonsa), eheystarkistukset, XML/HTML/RSS-turvallisuus, keskinäisten viittausten tarkistus, pysyvien ja tilapäisten virheiden erottelu sekä hyväksymisen raja. Kohta 9.5 poistettiin avoimista kohdista. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.108 (24.11.2026):** hyväksyttiin toimituspaketin rajapinta: `metadata.json` kuvaa toimituksen ja tiedostoluettelon, `item.xml` sisältää koko raportin `<content:encoded>`-elementissä eikä erillistä HTML-raporttitiedostoa toimiteta. Täsmennettiin tiedostojen rooli- ja polkuyksilöinti sekä korjaus- ja täydennysitemien viittaus alkuperäiseen UUIDv4-GUIDiin; alkuperäinen julkaisu säilyy muuttumattomana. Kohta 9.4 poistettiin avoimien kohtien luettelosta. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.107 (24.11.2026):** hyväksyttiin raportin HTML-perusrakenne, otsikkohierarkia, seuranta-aikavälin ja lähdeviitteiden esittäminen, saavutettavuuden periaatteet sekä aihekohtainen sisältövaihtelu. Sallittiin erilliset, selvästi ajoitetut täydennykset merkittäville aikavälin ulkopuolisille uutisille ja aiemmasta raportista puuttuneille havainnoille. Kohta 9.3 poistettiin avoimien kohtien luettelosta. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.106 (24.11.2026):** hyväksyttiin kohdan 9.2 XML- ja HTML-yhteensopivuus: XML-kirjastolla muodostaminen, CDATA-käytäntö ja turvallinen osiointi, sallittujen HTML-elementtien ja attribuuttien lista, HTML:n hylkääminen ilman automaattista korjausta sekä kuvien rajaaminen jatkokehitykseen. Kohta 9.2 poistettiin avoimien kohtien luettelosta. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.105 (24.11.2026): hyväksyttiin RSS-itemin täydellinen elementtirakenne ja vakiojärjestys: `<title>`, `<guid isPermaLink="false">`, `<pubDate>`, valinnainen `<description>` ja `<content:encoded>`. Rajattiin muut RSS-elementit ja ylimääräiset attribuutit pois sekä määriteltiin `content`-nimiavaruuden ilmoittaminen item-elementissä. Kohta 9.1 poistettiin avoimien kohtien luettelosta; HTML:n yksityiskohtainen rakenne jäi kohtaan 9.3. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.104 (24.11.2026):** jaettiin kaikki 19 avointa suunnittelukokonaisuutta numeroiduiksi alikohdiksi. Hyväksytyt ratkaisut erotettiin edelleen avoimista yksityiskohdista. Sama alakohtainen luettelo synkronoitiin vaatimusmäärittelyyn. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.


- **0.3.103 (24.11.2026):** päivitettiin avoimien teknisten asioiden luettelo vastaamaan 24.11. hyväksyttyjä RSS-itemin sisältösopimuksen ja UUIDv4-GUIDin ratkaisuja. Poistettiin GUIDin muodostus avoimista asioista ja rajattiin jäljellä oleva työ RSS-elementtien pakollisuuteen, HTML-rakenteen tarkempaan perusmuotoon, työnkulkujen toteutukseen, uudelleenyritysrajoihin ja käyttöönoton varmennuksiin. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.98 (24.11.2026):** synkronoitiin RSS-itemin toimitusmuodon ja linkityksen kiinteät säännöt sekä rajattiin avoimeksi jäävät RSS-yksityiskohdat vastaamaan vaatimusmäärittelyä.

- **0.3.97 (24.11.2026):** täsmennettiin RSS-itemin toimitusmuoto yhdeksi `<item>`-elementiksi ilman `<link>`-elementtiä ja määriteltiin lähteiden linkitys raporttisisällössä. Päätettiin aloittaa toteutus puhtaalta pöydältä käyttämättä vanhaa arkistoitua toteutusta; poistettiin vanhan toteutuksen inventaario-, hyödyntämis- ja siirtymävaiheet suunnitelmasta sekä avoimista tehtävistä.

- **0.3.96 (24.11.2026):** korjattiin vastaanottoprosessin uuden alaotsikon hierarkiataso dokumentaation laaduntarkistuksen havainnon perusteella. **0.3.95 (24.11.2026):** kirjattiin vaatimusmäärittelyn kanssa yhdenmukaisesti vastaanottoprosessin 12 hyväksyttyä kokonaisuutta. RSS-itemin tarkka sisältösopimus jätettiin avoimeksi; vastaanoton ja julkaisun työnkulkujen tekninen toteutus, uudelleenyritysrajat ja käyttöönoton varmennukset säilyvät suunnittelutehtävinä. Toteutusta, skeemoja, testejä tai automaatioita ei luotu tai muutettu.

- **0.3.94 (24.11.2026):** synkronoitiin toteutussuunnitelman perustaviittaus vaatimusmäärittelyn uusimpaan versioon 0.12.51. Avoimien suunnittelukysymysten luettelo vastaa nyt täsmälleen vaatimusmäärittelyä.

- **0.3.94 (24.11.2026):** synkronoitiin vaatimusmäärittelyn avoimet vastaanottoa ja käyttöoikeuksia koskevat suunnittelukysymykset Codex Connector -toimitusmalliin. Korjattiin myöhempiin versioihin jätettyjen GitHub App - ja tunnistautumiskuvausten ristiriidat. Toteutusta ei aloitettu.

- **0.3.94 (24.11.2026):** yhdenmukaistettiin repositorioiden dokumentoidut hakemistonimet englanninkielisiksi. Toimituspakettien polku muutettiin muotoon `deliveries/{run_id}/{delivery_id}/`, ja ajohistorian esimerkkirakenteen `deliveries/` säilytettiin saman käytännön mukaisena. Hakemistojen nimeämiskäytäntö kirjattiin. Repositorioiden todellista sisältöä tai toteutusta ei muutettu.

- **0.3.94 (24.11.2026):** yhdenmukaistettiin repositorioiden dokumentoidut hakemistonimet englanninkielisiksi. Toimituspakettien polku muutettiin muotoon `deliveries/{run_id}/{delivery_id}/`, ja ajohistorian esimerkkirakenteen `deliveries/` säilytettiin saman käytännön mukaisena. Hakemistojen nimeämiskäytäntö kirjattiin. Repositorioiden todellista sisältöä tai toteutusta ei muutettu.

- **0.3.91 (24.11.2026):** hyväksyttiin ensimmäisen vaiheen raportintuottajaksi ChatGPT:n ajastettu tehtävä ja toimituskanavaksi Codex Connector. Käytännön testi vahvisti toimituksen erilliseen vastaanottohaaraan muuttamatta `main`-haaraa. Määriteltiin vastaanottohaaraksi `raportit-inbox`, toimituspaketin hakemistorakenne sekä vastaanoton ja julkaisun erottelu. Täsmennettiin Codex Connectorin repositoriotasoisen käyttöoikeuden vuoksi `main`-haaran erillinen suojaustarve. Erillistä vastaanotto-GitHub Appia ei käytetä ensimmäisessä versiossa; aiempi App on poistettu. Toteutusta, skeemoja, testejä tai automaatioita ei luotu tai muutettu.

- **0.3.90 (24.11.2026):** hyväksyttiin julkinen instanssirepositorio ja GitHub Pages -julkaisu, erilliset vastaanotto- ja julkaisuhaarat sekä instanssirepoon rajattu GitHub App, jolla on vain Metadata read- ja Contents read/write -oikeudet. Täsmennettiin, että koko repositorio ja sen historia ovat julkisia sekä että Contents-kirjoitusoikeus on repositoriotasoinen ja julkaisuhaaran suojaus on toteutettava erikseen. Toteutusta, repositoriota, Appia tai automaatioita ei luotu tai muutettu.

- **0.3.89 (24.11.2026):** päivitettiin vaatimusmäärittelyn perustaviittaus versioon 0.12.46 ja synkronoitiin toteutussuunnitelman versiotieto. Muita suunnitteluratkaisuja ei muutettu.

- **0.3.88 (24.11.2026):** yhdenmukaistettiin vastaanottorajapinnan avoimen suunnittelukohdan sanamuoto vaatimusmäärittelyn kanssa ja korjattiin `main`-haaran nimen kirjoitusasu. Aiemmin hyväksyttyjä teknisiä ratkaisuja ei muutettu.

- **0.3.87 (24.11.2026):** hyväksyttiin ensimmäisen version toimituskanavaksi nykyisen GitHub App -yhteyden kautta tehtävä Git push erilliseen vastaanottohaaraan. Täsmennettiin, ettei käyttäjäkohtaista tunnistamista tai erillistä HTTPS-vastaanottopalvelua toteuteta ensimmäisessä versiossa, että Appin tosiasialliset oikeudet tarkistetaan ja että pushin onnistuminen ei tarkoita toimituksen hyväksymistä tai julkaisua. Vastaanoton ja validoinnin tulokset kirjataan GitHub Actionsin ja vastaanottajan ajotietojen kautta. Laajemmat tunnistus- ja käyttöoikeusmallit jätettiin myöhempiin versioihin. Toteutusta, skeemoja, testejä tai automaatioita ei luotu tai muutettu.
- **0.3.86 (24.11.2026):** hyväksyttiin rekisterin ulkopuolisten lähteiden ehdotusten tietoryhmät, erillinen `data/source-proposals/`-tallennus, ehdotusten elinkaaren tilat ja ensimmäisen version GitHub-pohjainen käsittely. Täsmennettiin kanavakohtaisten avausyritysten tilastointi, virheluokat, 30/90 päivän ja koko historian tarkastelujaksot, Valvomon tunnusluvut sekä toistuvien epäonnistumisten alustava nostokriteeri. Lähteiden automaattista poistamista tai käytöstä poistamista tilastojen perusteella ei sallita. Toteutusta, skeemoja, testejä tai automaatioita ei luotu tai muutettu.

- **0.3.85 (24.11.2026):** kirjattiin hyväksytty tietomalli- ja skeematyön ehdotuspaketti: skeemahakemiston vastuualuejako, tietomallikohtaiset skeemat ja validointiperiaatteet, tehtävätyyppikohtaiset raportoitavien havaintojen kategoriat, tiedostoroolien `parameters`-objektin säännöt, `producer`-ryhmän perusrakenne sekä vastaanottajan `run.json`- ja `events.jsonl`-mallien tietoryhmät, tapahtumien yhteiset kentät, tunnistevastuut ja append-only-kirjaamissäännöt. Avoimet kohdat rajattiin jäljellä oleviin kenttä- ja skeemakohtaisiin yksityiskohtiin. Skeemoja, toteutusta, testejä tai automaatioita ei luotu tai muutettu.

- **0.3.84 (24.11.2026):** synkronoitiin avoimien teknisten yksityiskohtien luettelo vaatimusmäärittelyn kanssa. Yhteinen luettelo kattaa tietomallit ja skeemat, lähderekisterin, lähdetilastot, integraatiot, ajonhallinnan, raportintekijän, käyttöliittymät, siirtymän ja käyttöönoton.

- **0.3.83 (24.11.2026):** hyväksyttiin raportoitavien havaintojen erillinen tietomalli, tehtävätyyppikohtaiset kategoriat, lähde- ja kanavaviittaukset sekä valinnainen `findings.json`. Hyväksyttiin tiedostoroolien pysyvät tunnisteet ja tulostilakohtainen `required` / `optional` / `forbidden`-malli, toimitettujen tiedostojen luettelo, tiedostokoon ja SHA-256-tiivisteen pakollisuus, polkuturvallisuus, tulostilojen toimitusvaatimukset sekä vastaanottajan seitsemänvaiheinen validointi ja virheluokat. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.82 (24.11.2026):** hyväksyttiin laaduntarkistusten parametrien yleinen tietomalli ja tarkistuskohtaiset skeemat, tyhjän `parameters`-objektin sääntö, oletusarvojen soveltaminen, tuntemattomien parametrien hylkääminen, tunnisteiden yksilöllisyys ja pysyvyys, määrittelyn revisioseuranta, pakollisten ja valinnaisten tarkistusten tulostietuevaatimukset sekä määrittelyn, suorittamisen ja vastaanottajan validoinnin vastuurajat. Hyväksyttiin myös toimituspaketin tehtävätyyppikohtainen sisältö, metatietojen ja sisältötiedostojen erottaminen, suhteelliset tiedostoviittaukset sekä vastaanottajan eheysvalidointi muuttamatta tuottajan aineistoa. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.
- **0.3.81 (24.11.2026):** hyväksyttiin tietomalli- ja skeematyön nelijako, yhteisten osaskeemojen vähimmäisalueet, tehtävätyypin laaduntarkistusten määritystietueen kentät (`check_id`, `name`, `description`, `required`, `parameters`), tunnisteiden pysyvyys- ja uudelleenkäyttösäännöt sekä laaduntarkistusten rakenteellisen ja toiminnallisen validoinnin erottaminen. Täsmennettiin skeemojen `$id`- ja `$schema`-vaatimukset, `format`-tarkistukset ja CI-testauksen kattavuus. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.
- **0.3.80 (24.11.2026):** yhdenmukaistettiin avoimien teknisten yksityiskohtien luettelo hyväksyttyjen päätösten kanssa. Täsmennettiin lähderekisterin ulkopuolisten lähteiden ehdotuksia koskevan avoimen työn rajaus sekä laaduntarkistusten määrittelyn ja ajokohtaisten tulosten jo päätetyt osat. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.
- **0.3.79 (24.11.2026):** hyväksyttiin laaduntarkistusten ajokohtaisten tietueiden kentät, tulosluokat, havaintojen vakavuusluokat, kirjaamissäännöt, vaadittujen tarkistusten kattavuus ja tuottajan sekä vastaanottajan vastuunjako. Yleistä automaattista hyväksymisrajaa vakavuusluokille ei asetettu. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.
- **0.3.78 (24.11.2026):** hyväksyttiin, että yksittäiset laaduntarkistukset määritellään tehtävätyypin määrityksessä ja niiden ajokohtaiset tulokset tallennetaan tuottajan toimitusmetatietoihin. Tarkistusten määrittely erotetaan toteutuneiden tulosten kirjaamisesta; tarkat kentät ja tulosarvot jätettiin avoimiksi. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.
- **0.3.77 (23.11.2026):** hyväksyttiin Havainnot ja laadunvarmistus -tietoryhmän kahden osan rakenne: raportoitavien havaintojen yhteenveto sekä raportintuottajan tekemien laaduntarkistusten tulokset. Täsmennettiin, että tehtävätyypin määritys määrittelee vaadittavat tarkistukset, tuottajan tulostila kuuluu kolmanteen ryhmään ja vastaanottajan käsittelytilat jäävät tuottajan metatietojen ulkopuolelle. Tarkat kentät ja tulosarvot jätettiin avoimiksi. Toteutusta, skeemoja tai automaatioita ei muutettu.
- **0.3.76 (23.11.2026):** hyväksyttiin kanavakohtaisen tarkistusyrityksen vähimmäistiedoiksi ajankohta, tulos, tieto uuden tai tehtävän kannalta relevantin sisällön löytymisestä, saatavilla oleva tekninen tulos sekä virhe- ja huomiotiedot. Erotettiin teknisen tarkistuksen onnistuminen sisällöllisestä tuloksesta. Tarkka kenttärakenne ja sallitut tulosarvot jätettiin avoimiksi. Toteutusta, skeemoja tai automaatioita ei muutettu.
- **0.3.75 (23.11.2026):** hyväksyttiin Lähdetarkistukset-ryhmän alustava kolmen osan rakenne: käytetyt lähteet, käytetyt sisältökanavat sekä kanavakohtaiset tarkistusyritykset tuloksineen. Rekisterin ulkopuoliset lähteet kuvataan erillisinä toimituskohtaisina lähteinä; tarkat kentät ja tulosluokat jätettiin jatkokeskusteluun. Toteutusta, skeemoja tai automaatioita ei muutettu.
- **0.3.74 (23.11.2026):** hyväksyttiin Tuottajan tulos -ryhmän kentiksi `status`, `started_at` ja `completed_at`. Määriteltiin tuottajan tulostilan sallitut arvot, aikaleimojen esitystapa ja tuottajan tuloksen erottaminen vastaanottajan ajonhallintatiedoista.
- **0.3.73 (23.11.2026):** hyväksyttiin toimitusmetatietojen Tehtävän kuvaus -ryhmän ainoaksi omaksi kentäksi `period`, joka sisältää seurannan alku- ja loppuarvot tehtäväpyynnön rakennetta vastaavasti. `topic_id` ja `task_type` säilyvät vain Tunnisteet ja versiot -ryhmässä.
- **0.3.72 (23.11.2026):** hyväksyttiin tuottajan toimitusmetatietojen tunnisteet ja versiot -ryhmän kentät: `schema_version`, `run_id`, `delivery_id`, `topic_id`, `task_type`, `software_revision` ja `instance_revision`. Täsmennettiin tunnisteiden omistajuus sekä rajattiin vastaanottajan `attempt_id` tuottajan metatietojen ulkopuolelle. Muiden tietoryhmien kentät jäivät avoimiksi. Toteutusta, skeemoja tai automaatioita ei muutettu.
- **0.3.71 (23.11.2026):** hyväksyttiin tuottajan toimitusmetatietojen kuusi sisällöllistä tietoryhmää: tunnisteet ja versiot, tehtävän kuvaus, tuottajan tulos, lähdetarkistukset, havainnot ja laadunvarmistus sekä valinnaiset tuottajan tiedot. Ryhmittely ei lukitse vielä yksittäisiä kenttiä, niiden nimiä, tyyppejä tai pakollisuutta; aiemmin hyväksytyt vähimmäistiedot säilyvät lähtökohtana. Vastaanottajan käsittelytilat rajattiin tuottajan metatietojen ulkopuolelle. Toteutusta, skeemoja tai automaatioita ei muutettu.
- **0.3.70 (23.11.2026):** hyväksyttiin tuottajan toimitusmetatietojen, vastaanottajan kanonisen ajotietueen ja vastaanottajan append-only-tapahtumahistorian erottaminen kolmeksi toisiinsa viitatuksi tietokokonaisuudeksi sekä ehdotettu `runs/{run_id}/`-hakemistorakenne (`run.json`, `events.jsonl` ja toimituskohtainen `metadata.json`). Tarkat kentät, tapahtumatyypit ja viittaukset jätettiin avoimeksi tekniseen suunnitteluun. Toteutusta, skeemoja tai automaatioita ei muutettu.
- **0.3.69 (23.11.2026):** päivitettiin avoimien teknisten yksityiskohtien luettelo vastaamaan hyväksyttyjä ratkaisuja. Poistettiin vanhentunut tallennuksen palautumista koskeva avoin kohta ja täsmennettiin, että palautumisen periaatteet sekä toimitusten tunnistemalli on jo hyväksytty. Ryhmiteltiin jäljellä olevat kymmenen kokonaisuutta selkeämmin. Korjattiin vaatimusmäärittelyn perustaksi versio 0.12.27. Toteutusta, skeemoja tai automaatioita ei muutettu.
- **0.3.68 (23.11.2026):** hyväksyttiin erilliset `run_id`-, `delivery_id`- ja `attempt_id`-tunnisteet, deterministinen RSS-GUIDin muodostaminen `run_id`-tunnisteesta (myöhemmin korvattu versiolla 0.3.102 vastaanottajan luomalla UUIDv4-tunnisteella), vastaanottajan laskema SHA-256-tiiviste kanonisoidusta toimitussisällöstä sekä kaksois- ja ristiriitaisten toimitusten käsittelysäännöt. Täsmennettiin vaihtoehtoisen toimituksen hyväksymisen rajat ennen ajon päättämistä. Toteutusta, skeemoja tai automaatioita ei muutettu.
- **0.3.67 (23.11.2026): hyväksyttiin RSS-julkaisujen ja kanonisten ajotietueiden sijoittaminen samaan instanssirepositorioon ja niiden päivittäminen yhdellä atomisella Git-commitilla. Määriteltiin palautuminen tilanteista, joissa tallennus epäonnistuu tai työnkulku keskeytyy commitin jälkeen, samaan `run_id`- ja toimitustunnisteeseen perustuva idempotentti uudelleenyritys, yrityskohtaisten tapahtumien append-only-säilytys, ristiriitaisten tunnisteiden käsittely sekä myöhäisen toimituksen rajattu jälkikäsittely. RSS ja ajotietue säilyvät erillisinä tiedostoina ja tietokokonaisuuksina; toteutusta tai automaatioita ei muutettu.
- **0.3.66 (23.11.2026):** hyväksyttiin yhteisen tarkistustyönkulun kiinteäksi tarkistusväliksi 15 minuuttia. Erotettiin se edelleen aihe- ja tehtävätyyppikohtaisista suoritusväleistä ja kirjattiin GitHub Actionsin ajastusviiveiden sekä yksittäisten käynnistymättä jäämisten mahdollisuus. Nykyisiä automaatioita tai niiden ajastuksia ei muutettu.
- **0.3.64 (23.11.2026):** hyväksyttiin rekisterin ulkopuolisten lähteiden haun ja rekisteröinnin erilliset asetukset, niiden periytyminen ja ylikirjoitus, muuttumaton `instance_revision`-snapshot, ajon jälkeinen ehdotusten käsittely, automaattisen rekisteröinnin validointi ja duplikaattien esto sekä `unassessed`-luokitus ja lähteen alkuperä-/löytämistietojen säilyttäminen. Skeemoja, toteutusta tai tikettejä ei luotu.
- **0.3.63 (23.11.2026):** hyväksyttiin yhteisen lähderekisterin ja sisältökanavien tarkempi rakenne, lähde- ja kanavatunnisteiden yksilöllisyys, lähde- ja kanavatason tekniset tiedot, tehtävätyypin oletus- ja pakolliset lähde–kanava-parit sekä aihekohtaiset `inherit`-, `extend`- ja `replace`-toimintatavat, niiden järjestys- ja yhdistämissäännöt ja validointiperiaatteet. Raportintuottajan lähderekisterin ulkopuolinen lähdehaku ja uusien lähteiden rekisteröinti jätettiin avoimeksi. Skeemoja tai toteutusta ei luotu tässä suunnittelumuutoksessa.
- **0.3.62 (23.11.2026):** hyväksyttiin JSON Schema Draft 2020-12 -skeemakokonaisuuden hakemistorakenne ja vastuut, yhteiset osaskeemat, skeemojen paikallinen viittausmalli ja semanttinen versiointi, tuntemattomien kenttien hylkääminen, rakenteellisen ja toiminnallisen validoinnin vaiheistus, virheiden raportointi, Markdown-ohjeiden erilliset tarkistukset, kiinnitetty validointikirjasto sekä skeemojen ja määritysten kattavat testausperiaatteet. Skeematiedostoja tai validointitoteutusta ei luotu tässä suunnittelumuutoksessa.
- **0.3.61 (23.11.2026):** hyväksyttiin teknisen saavutettavuuden tietojen jako lähde-, kanava- ja ajohistoriatasolle. Lähdetaso kuvaa julkaisijan tai verkkopalvelun yleisiä teknisiä ominaisuuksia ja rajoitteita, kanavataso yksittäisen sisältövirran ominaisuuksia, ja ajohistoria toteutuneita tarkistustuloksia. Pysyvää, nopeasti vanhenevaa saavutettavuusarvosanaa ei ylläpidetä.
- **0.3.60 (23.11.2026):** hyväksyttiin lähteen valinnainen oletusaikavyöhyke ja sen määrityksen peruste sekä sisältökanavan tarkempi aikavyöhykemääritys. Sisällön oma aikaleima tai tapahtumapaikan aikavyöhyke on ensisijainen, kun se on luotettavasti tiedossa.
- **0.3.59 (22.11.2026):** täsmennettiin yhteisen lähderekisterin tukevan saman lähteen erillisiä sisältökanavia omine vakaine tunnisteineen ja osoitteineen. Kanavat voidaan valita ja arvioida tehtäväkohtaisesti erikseen; tarkka skeemarakenne jätettiin skeemasuunnitteluun.
- **0.3.58 (22.11.2026):** hyväksyttiin yhteinen lähderekisteri, tehtävätyypin oletuslähteet ja mahdolliset pakolliset lähteet sekä aiheen ja tehtävätyypin yhdistelmäkohtaiset lähdemääritykset. Määriteltiin `inherit`-, `extend`- ja `replace`-toimintatavat ja pakollisten lähteiden säilyminen myös oletuslistan korvaamisessa.

- **0.3.57 (22.11.2026):** määriteltiin JSON Schema Draft 2020-12 -skeemakokonaisuus, tehtävätyyppikohtaiset asetusskeemat, tehtävätyyppiin sidotut profiilit, Markdown-ohjeiden erillinen validointi ja tehtäväpyynnön rakenteisten aineistojen `inputs`-viittaukset. Lähderekisterin aihekohtainen rajaus jätettiin avoimeksi jatkokeskusteluun.

- **0.3.56 (22.11.2026):** yhdenmukaistettiin tehtäväpyynnön ohjejärjestys ja aikavälin puoliksi avoin tulkinta yhteisen peruspromptin sekä raportointijaksojen rajojen osalta.

- **0.3.55 (22.11.2026):** lisättiin ohjelmistorepoon kuuluva yhteinen raportintekijän perusprompti ja sen ohjeviittausten järjestys, tehtäväpyynnön aikavälin puoliksi avoin tulkinta, kanonisen ajotietueen säilyvän tapahtumahistorian periaatteet sekä lähdekohtaiset avausyritystilastot ja Valvomon lähdenäkymä. Ajotietueiden hakemistorakenne jätettiin avoimeksi; lähteiden automaattista käytöstä poistamista ei sallita pelkkien tilastojen perusteella.

- **0.3.54 (22.11.2026):** määriteltiin kolmitasoinen määritysmalli ja sen yhdistämisjärjestys, suojatut asetukset, erillinen skeema- ja oletusarvovastuu, yksittäisten ja yhdistettyjen määritysten validointi sekä muuttumaton `resolved_config`-snapshot. Täsmennettiin virheellisten määritysten käsittely ja rajattiin rekursiiviset profiiliriippuvuudet sekä dynaamiset yhdistämismekanismit pois.

- **0.3.53 (22.11.2026):** määriteltiin käsittelyn valmistuminen ja aktiivisen tehtävän vapauttaminen. Tuottajan tulos, vastaanottajan käsittely ja ajon lopputila erotettiin. Uudelleenyritysten määrät ja muut vastaavat käsittelyrajat määriteltiin konfiguroitaviksi, eikä niitä kovakoodata.

- **0.3.52 (22.11.2026):** hyväksyttiin tehtäväpyynnön täsmällinen ylätason rakenne ja kenttäkohtaiset tietovaatimukset. Täsmennettiin profiiliviittaukset objekteiksi, joissa ovat id, repository ja path, ohjeviittausten sallitut repositoriot, lowercase-commit-SHA-muoto sekä tuntemattomien ylimääräisten kenttien hylkääminen.

- **0.3.51 (22.11.2026):** hyväksyttiin myöhäisen toimituksen vastaanottokäsittelyn esittäminen erillisinä, aikajärjestyksessä säilyvinä tapahtumina. Tapahtumaketju kattaa määräajan ylityksen, myöhäisen vastaanoton, validoinnin, hyväksynnän/hylkäyksen ja mahdollisen julkaisun; aiempia tapahtumia ei ylikirjoiteta.

- **0.3.50 (22.11.2026):** täsmennettiin myöhäisen hyväksytyn toimituksen suhde jo muodostettuun kanoniseen ajotietueeseen: toimitus täydentää tietuetta erillisenä tuottajan tuloksena eikä korvaa vastaanottajan aiempia määräajan ylityksen ja toimituksen puuttumisen havaintoja.

- **0.3.49 (22.11.2026):** määriteltiin myöhäisen toimituksen rajattu jälkikäsittely alkuperäisen `run_id`-tunnisteen perusteella. Julkaisu sallitaan vain, jos myöhempää saman aiheen ja seurantatyypin ajoa ei ole käynnistetty; myöhäinen toimitus ei muuta myöhempien ajojen tietoja tai tiloja.

- **0.3.48 (22.11.2026):** yhtenäistettiin vaatimusmäärittelyn kanssa tehtävän muodostuksen, määräajan valvonnan ja toimituksen vastaanoton yhteinen sarjallisuusvaatimus.

- **0.3.47 (22.11.2026):** täsmennettiin, että tehtävän muodostus, määräajan valvonta ja toimituksen vastaanotto/käsittely kuuluvat yhteisen instanssikohtaisen sarjallisuuden hallinnan piiriin. Tekninen koordinointitapa jätettiin myöhempään suunnitteluun.

- **0.3.122 (26.11.2026):** siirrettiin hyväksytyt A9–A12-kokonaisuuksien ratkaisut niiden pysyviin aihepiirilukuihin ja poistettiin A9–A12 aktiivisista avoimista suunnittelukokonaisuuksista. Avoimien teknisten yksityiskohtien luettelo rajattiin kysymyksiin, joista tarvitaan vielä päätös ennen toteutussuunnitelman viimeistelyä ja toteutustikettien muodostamista. Toteutus-, testaus- ja käyttöönottotyöt erotettiin suunnittelupäätöksistä. Päätösten sisältöä, toteutusta, skeemoja, testejä tai automaatioita ei muutettu.

- **0.3.121 (26.11.2026):** hyväksyttiin A12:n jonon ja uudelleenyritysten toimintamalli: vaihekohtaiset aikarajat ja yritysrajat, kasvava viive ja jitter, virheluokat, epäonnistuneen aiheen palautuminen normaaliin erääntymisvalintaan, idempotenssi, keskeytyksistä palautuminen, myöhäiset toimitukset, manuaalisen toiminnan rajat, arkistokaranteeni, Valvomon havaittavuus ja ensimmäisen version rajaukset. A11:n ja A12:n ratkaistut alatehtävät poistettiin avoimien tehtävien luettelosta; jäljelle jäävien tunnisteita ei muutettu. Synkronoitiin vaatimusmäärittely ja README. Toteutusta, skeemoja, testejä tai automaatioita ei muutettu.




- **0.3.187 – 2.12.2026:** avattiin vaiheen 11 toteutustiketit #323–#329 ja kirjattiin suunnitteludokumenttiin aiemmin ristiriitaiseksi jäänyt oletus: `main`- ja `raportit-arkisto`-haarojen päivitykset eivät ole yksi atominen Git-transaktio. Haarojen välinen johdonmukaisuus- ja palautumismalli ratkaistaan issuen #324 mukaisesti ennen toteutusta.


- **0.3.188 – 2.12.2026:** korjattiin GitHub Projects -kenttäsynkronoinnin puuttuvan tilalabelin käsittely: kehityskomponentilla merkitylle issuelle lisätään automaattisesti `status:backlog`, jos tilalabel puuttuu. Useita tai ristiriitaisia tilalabeleita ei korjata automaattisesti. Työnkulun `GITHUB_TOKEN` sai vain tarvittavan issues write -oikeuden; Status-, Priority- ja Component-kenttien ID-pohjainen synkronointi ja takaisinluku säilyvät.

- **0.3.195 – 2.12.2026:** valmistui itsenäinen HTML-julkaisuadapteri (#326). Adapteri hyväksyy vain turvallisen HTML-fragmentin, tuottaa deterministisen ja saavutettavan standalone-sivun muuttumattomaan publication_id-kohtaiseen polkuun, tukee aiemman julkaisun metatietoviittausta ja estää ristiriitaisen uudelleenkirjoituksen. 298 testiä ja instanssin validointi läpäisivät.
- **0.3.196 – 2.12.2026:** valmistui RSS 2.0 -adapteri (#327): konfiguroitava topic_id/task_type_id-polku, UUIDv4-GUID, content:encoded ilman item-linkkiä, pubDate lähteen aikavyöhykkeellä, immutable-item-append, GUID- ja toimitusduplikaattien esto, korjaussuhteen metatieto sekä useiden samaan syötteeseen kohdistuvien julkaisupyyntöjen ketjutus. 316 testiä ja instanssin validointi läpäisivät.
- **0.3.195 – 2.12.2026:** erotettiin RSS:n julkaisuyksikön tiiviste koko syötetiedoston aggregaattitiivisteestä. RSS:n CAS-konfliktissa syöte muodostetaan uudelleen uusimmasta main-HEADista; idempotenssi tarkistetaan GUID-itemin ja sen content_digest-tiivisteen perusteella.
- **0.3.194 – 2.12.2026:** valmistui issue #325:n yleinen V2-julkaisukerros: julkaisupyyntöjen validointi, adapterirekisteri, tyypitetty JSON-artefaktien validointi, julkisen kontekstin rajaus, pysyvän julkaisuaieen run/event-muodostus sekä RSS-aggregaatin uudelleenmuodostuksen idempotenssi. 284 yksikkö- ja sopimustestiä sekä instanssin validointi läpäisivät.
- **0.3.193 – 2.12.2026:** täsmennettiin yleisen julkaisukerroksen julkisuusraja: adapterille välitetään vain rajattu julkinen konteksti ja artefaktisisältö, ei run/task-objekteja tai toimituksen sisäisiä metatietoja. Kohdeasetukset ja payload skannataan salaisuuksien varalta, sisäiset polut ja tyhjät julkaisut estetään. JSON-artefaktien skeemaversio lukitaan Draft 2020-12:een ja format-tarkistukset ovat käytössä. Issue #325:n toteutus jatkuu.
- **0.3.191 – 2.12.2026:** ratkaistiin vaiheen 11 julkaisun eri haarojen johdonmukaisuus- ja palautumismalli (#324). Määriteltiin pysyvän julkaisuaieen kirjaaminen arkistoon ennen main-kirjoitusta, UUIDv4-publication_id:n käyttö RSS-GUIDina, main-sisällön takaisinlukutarkistus, arkiston viimeistely, Pages-varmennuksen erottaminen Git-kirjoituksesta, CAS-konfliktit ja epäselvän commitin idempotentti palautuminen. Korjattiin vanhentuneet atomista monen haaran committia koskevat määritelmät.
- **0.3.191 – 2.12.2026:** kirjattiin vaiheen 11 yleisen julkaisukerroksen toteutusrajaus: tehtävän resolved_config sisältää julkaisukohteiden snapshotin ja artefaktityyppien inline-JSON-skeemat; adapteri muodostaa validoidun payloadin mutta ei tee Git-kirjoituksia. JSON-artefaktit arkistoidaan ilman oletusarvoista julkista julkaisemista. Toteutus #325 on käynnissä.
- **0.3.190 – 2.12.2026:** eristettiin Projects-synkronoinnin samanaikaisuus issuen numeron mukaan. Eri tikettien päivitykset eivät enää syrjäytä toisiaan GitHub Actionsin concurrency-jonossa; saman issuen päällekkäiset päivitykset pysyvät sarjallisina.


- **0.3.203 – 2.12.2026:** yhtenäistettiin V2:n jonotarkistus ja Pages-julkaisun käynnistys aiemmin käyttöönotettuun ulkoiseen cron-ajastukseen. Ulkoinen käynnistysskripti lähettää jonotarkistuksen jälkeen Pages-työnkulun `workflow_dispatch`-pyynnön; Pages-työnkulun GitHub Actions `schedule`-käynnistys poistetaan. Sisällön hyväksyntä ja tyhjän julkaisujonon no-op-käyttäytyminen säilyvät. V1:n cron ja automaatiot eivät muutu.

- **0.3.205 (2.12.2026):** aloitettiin A16:n tekninen toteutus issueissa #330 ja #331. Lisättiin koko Git-historian skanneri, haarakohtainen polkuallowlist, riippuvuus- ja GitHub Actions -konfiguraatiotarkistin, pip-audit-työnkulku, testit ja toteutuksen tietoturvadokumentaatio. #332:n julkaisuketjuun kytkentä jätettiin erilliseksi työksi.
- **0.3.206 (2.12.2026):** suljettiin A16:n teknisen toteutuksen issueet #330 ja #331. Todellinen instanssiskannaus kattoi kolme haaraa, 672 committia ja 328 yksilöllistä blobia ilman estäviä löydöksiä; riippuvuus- ja Actions-tarkistukset sekä pip-audit läpäisivät. Instanssirepoon lisättiin jokaisella haarapäivityksellä ja manuaalisesti käynnistyvä auditointityönkulku. Ohjelmistorepositorion koko 364 yksikkö- ja sopimustestin kokonaisuus läpäisi CI-ajossa [46894204188](https://github.com/mikknikk/aiheseurain/actions/runs/46894204188). #332:n julkaisuketjuun kytkentä säilytettiin erillisenä tehtävänä.
- **0.3.207 (2.12.2026):** täydennettiin A16:n hyväksyttyä toteutusta koskeva varmennusnäyttö: koko ohjelmistorepositorion 364 yksikkö- ja sopimustestin kokonaisuus läpäisi CI-ajossa 46894204188.
- **0.3.208 (2.12.2026):** toteutettiin ja suljettiin A16:n kokoava issue #332. Julkaisutyönkulku tarkistaa historian, haarojen kärjet, riippuvuudet/Actions-määritykset ja lopulliset staging-payloadit ennen main-kirjoitusta; Pages-artifakti tarkistetaan uudelleen ennen deployta. Molemmat tulokset sidotaan kanonisiin `publication_validated`-tapahtumiin, täsmällisiin revisioihin ja SHA-256-tiivisteisiin. Tyhjä jono säilyy no-op-toimintona. Portin todellinen ajo aidolla V2-julkaisulla odottaa ensimmäistä hyväksyttyä toimitusta.
- **0.3.209 (2.12.2026):** täydennettiin A16:n lopulliset varmennustulokset: ohjelmistorevision 2cef5ef2 kiinnitys instanssin julkaisu- ja auditointityönkulkuihin, instanssin auditointi (679 committia, 17 949 polkua, 335 blobia, 0 estävää löydöstä), 41 kohdennettua A16-testiä ja 385 koko järjestelmän testiä. Täsmennettiin erillisen instanssiauditoinnin push- ja manuaalikäynnistys sekä kaikkien kolmen haaran pakollinen julkaisukohtainen tarkistus.
- **0.3.210 (2.12.2026):** varmennettiin A16-porttiin kiinnitetyn Pages-työnkulun normaali tyhjän jonon polku: queue-check 46903289577 palautti `empty_queue`/`created=false` ja Pages-ajo 46903296922 onnistui no-op-ajona. Portin live-ajo aidolla hyväksytyllä V2-julkaisulla odottaa ensimmäistä toimitusta.
- **0.3.211 (2.12.2026):** korjattiin jonotustyönkulun CAS-uusintavalidoinnin GitHub API -autentikointi ja repositoriokonteksti: step välittää nyt `secrets.GITHUB_TOKEN`- ja `github.repository`-arvot eksplisiittisesti. Lisättiin regressiotesti, joka varmistaa ympäristömuuttujat ja niiden käytön validointikomennossa. Korjaus ei muuta ajastuksia, cronin asetuksia eikä V1:tä.
- **0.3.212 (2.12.2026):** jonotusvalidoinnin autentikointikorjauksen regressiotesti ja koko 386 testin yksikkö- ja sopimustestikokonaisuus läpäisivät [CI-ajossa 46906240054](https://github.com/mikknikk/aiheseurain/actions/runs/46906240054). Instanssirepon `config/software.json`, `queue-check.yml` ja `start-instance.yml` kiinnitettiin ohjelmistorevisioon `dbc2dcee0fed32628b8c1eb3f93efa1267c77ce7`; instanssin käynnistysvalidointi onnistui [ajossa 46906798448](https://github.com/mikknikk/aiheseuranta/actions/runs/46906798448). Varsinaista jonotusajoa ei käynnistetty erikseen, koska se voisi luoda tehtävän; seuraava normaali cron-ajo toimii korjatulla revisiolla.
- **0.3.213 (2.12.2026):** hyväksytyn revisiohallinnan muutoksen yhteydessä keskitettiin instanssin aktiivisen ohjelmistorevision kanoninen arvo `config/software.json`-tiedostoon. Lisättiin käynnistys-, jonotus-, Pages- ja A16-auditointityönkulkujen staattisten SHA-viittausten yhteispäivitysskripti, päivitystyönkulun kytkentä ja regressiotestit. GitHub Actions ei salli reusable-workflow `uses`-viittauksen dynaamista muodostamista JSON-asetuksesta, joten staattiset viittaukset säilyvät synkronoituina teknisinä kopioina. Tehtäväkohtaiset `software_revision`- ja `instance_revision`-arvot säilyvät muuttumattomina. V1:n cron, ajastus, promptit ja kohdekeskustelu sekä V2:n tuottajan ja vastaanoton aktivointitila säilyivät ennallaan.
