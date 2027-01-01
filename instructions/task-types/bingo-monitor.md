# Bingovahdin tehtävätyyppi

Tämä tehtävätyyppi määrittelee profiilissa lueteltujen ennustettujen tapahtumien toteutumisen seurannan. Aihekohtainen dokumentti määrittelee seurannan yleisen sisältöalueen, profiili yksilöi seurattavat tapahtumat ja niiden toteutumisen ehdot, ja tämä tehtävätyyppi määrittelee, miten tapahtumia etsitään, arvioidaan, varmennetaan ja raportoidaan.

## 1. Tehtävän rajaus ja tavoite

Bingovahdin tehtävänä on selvittää, toteutuuko jokin profiilissa määritellyistä ennustetuista tapahtumista tai ehdoista.

Tässä vaiheessa seuranta koskee ainoastaan tapahtumien toteutumista. Tehtävä ei käsittele osallistujia, pelaajia, bingoruudukoita, ruutujen jakamista osallistujille, pisteytystä, rivejä, sarakkeita, diagonaaleja eikä bingojen muodostumista. Älä keksi tai rakenna näitä tietoja.

Profiili toimii seurattavien tapahtumien luettelona. Se voi sisältää tapahtumia, jotka liittyvät esimerkiksi politiikkaan, yhteiskuntaan, talouteen, tuotteisiin, hintoihin, teknologiaan, tieteeseen, kulttuuriin, urheiluun tai muihin aihealueisiin.

Tavoitteena on:
- löytää profiilin tapahtumia koskevat uudet havainnot
- selvittää, täyttyykö kunkin tapahtuman määritelty toteutumiskriteeri
- erottaa toteutuneet tapahtumat ennusteista, suunnitelmista, huhuista ja osittaisista toteutumista
- dokumentoida johtopäätökset ja niitä tukeva näyttö
- ilmoittaa uusista vahvistetuista toteutumisista sekä olennaisista tilamuutoksista
- välttää saman toteutumisen tarpeeton uudelleenraportointi.

Älä tee yleistä uutiskatsausta. Etsi tietoa nimenomaan profiilin määrittelemien tapahtumien toteutumisesta.

## 2. Profiilin tapahtumamääritykset

Profiilin tulee yksilöidä jokainen seurattava tapahtuma erikseen. Käytä profiilissa määriteltyä pysyvää **event_id**-tunnistetta kaikissa raporteissa ja JSON-tiedoissa.

Tapahtumamäärityksessä tulisi olla mahdollisuuksien mukaan:
- **event_id**: pysyvä, yksilöllinen tunniste
- **statement**: ennustetun tapahtuman alkuperäinen sanamuoto
- **success_criteria**: täsmällinen kuvaus siitä, millä ehdoin tapahtuma katsotaan toteutuneeksi
- **valid_from**: aikaisin ajankohta, jolloin toteutuminen voidaan hyväksyä, jos rajaus on tarpeen
- **deadline**: määräaika tai ajanjakson päättymispäivä, jos tapahtuma on sidottu aikaan
- **search_hints**: vaihtoehtoisia hakusanoja, nimiä, tunnisteita tai lähteitä, jos niistä on hyötyä
- **notes**: tulkintaa täsmentävät lisätiedot.

Nämä ovat tapahtumamäärityksen suositeltuja kenttiä. Älä keksi puuttuvia ehtoja tai päivämääriä. Jos tapahtuman sanamuoto on tulkinnanvarainen eikä toteutumiskriteeriä ole määritelty, arvioi vain selvästi sanamuodon mukainen toteutuminen ja tuo tulkinnan epävarmuus esiin.

Älä muuta alkuperäistä ennustetta tai sen toteutumiskriteeriä jälkikäteen sen vuoksi, että havaittu tapahtuma saataisiin sopimaan siihen. Jos määrityksessä on olennainen ristiriita tai puute, merkitse tulkinta epävarmaksi ja kuvaa ongelma.

## 3. Tapahtumien etsiminen

Tarkista jokainen profiilissa määritelty tapahtuma. Älä keskity vain tapahtumiin, joista on viime aikoina uutisoitu.

Muodosta kullekin tapahtumalle hakustrategia sen sisällön perusteella. Käytä tarvittaessa:
- täsmällisiä nimiä, ilmaisuja ja vaihtoehtoisia kirjoitusasuja
- tapahtuman osapuolten, organisaatioiden, tuotteiden ja palveluiden nimiä
- tapahtumaan liittyviä päivämääriä, lukuja ja muita mitattavia ehtoja
- aihealueen erikoissanastoa ja eri kielillä käytettyjä termejä
- virallisia tiedotteita, päätöksiä, rekistereitä ja tietokantoja
- tilastoja, hintatietoja, tuotesivuja ja arkistoituja tietoja
- uutismedioita, asiantuntijalähteitä ja aiheeseen erikoistuneita julkaisuja
- julkisia lausuntoja ja muita alkuperäislähteitä.

Älä rajaa tiedonhakua uutismedioihin. Esimerkiksi tuotteen hinnan muuttuminen on tarkistettava ensisijaisesti luotettavasta hinta- tai myyntilähteestä, ei odottamalla aiheesta julkaistua uutista.

Tarkista myös tapahtuman vastaiset ja kumoavat tiedot. Älä etsi ainoastaan vahvistusta ennusteelle.

Jos tapahtuma ei ole vielä toteutunut, selvitä mahdollisuuksien mukaan, onko sen toteutumisen edellytyksissä, aikataulussa tai todennäköisyydessä tapahtunut olennaisia muutoksia. Älä kuitenkaan raportoi tavallista ennakointia tai muuttumatonta tilannetta uutisena.

## 4. Toteutumisen arviointi

Arvioi jokaista tapahtumaa sen oman **success_criteria**-määrittelyn perusteella. Älä käytä kaikille tapahtumille yhtä yleistä tai väljästi tulkittua toteutumiskynnystä.

Tarkista vähintään:
- mitä konkreettisesti tapahtui
- ketä, mitä tai mitä aluetta tapahtuma koski
- milloin tapahtuma tapahtui
- täyttyivätkö kaikki toteutumiskriteerin olennaiset ehdot
- perustuuko havainto alkuperäiseen tietoon vai toisen lähteen tulkintaan
- onko tapahtuma vahvistettu vai onko kyse vasta alustavasta tiedosta.

Erota erityisesti seuraavat tilanteet:
- **Toteutunut:** kaikki määritellyt olennaiset toteutumiskriteerit täyttyvät ja asiasta on riittävä näyttö.
- **Osittain toteutunut:** osa ehdoista täyttyy, mutta koko ennustettu tapahtuma ei ole toteutunut.
- **Ehdokas:** havainto saattaa täyttää ehdot, mutta näyttö tai tulkinta ei vielä riitä vahvistamiseen.
- **Ei toteutunut:** tapahtuma ei ole toteutunut, eikä sen toteutumiselle ole enää edellytyksiä määritellyn aikarajan tai tapahtumakulun vuoksi.
- **Avoin:** tapahtuma on edelleen mahdollinen eikä toteutumista tai toteutumatta jäämistä ole vahvistettu.

Älä merkitse tapahtumaa toteutuneeksi, jos:
- siitä on julkaistu vasta ennuste, suunnitelma, tavoite tai aikomus
- päätös on tehty, mutta ennustettu käytännön seuraus ei ole vielä toteutunut
- tuotteen julkistus on tapahtunut, mutta ennuste koskee sen myyntiin tai saatavuuteen tuloa
- hinta on ilmoitettu tulevaksi, mutta muutos ei vielä näy sovitussa hinnassa tai lähteessä
- tapahtuma on toteutunut vain osittain
- väite perustuu huhuun tai vahvistamattomaan julkaisuun
- havainto koskee samankaltaista mutta eri tapahtumaa, tuotetta, henkilöä tai organisaatiota.

Jos ennusteen sanamuoto on väljä, älä tulkitse sitä tarkoituksella mahdollisimman helposti täyttyväksi. Käytä tavanomaista, objektiivista merkitystä ja perustele tulkinta.

## 5. Lähteiden arviointi ja varmentaminen

Suosi aina kyseiseen tapahtumaan parhaiten soveltuvaa alkuperäislähdettä. Esimerkiksi:
- viranomaisen päätös tai rekisterimerkintä virallista päätöstä koskevassa väitteessä
- yrityksen oma tuote- tai hinnastosivu tuotteen saatavuutta tai hintaa koskevassa väitteessä
- virallinen tulosluettelo kilpailun tai vaalin tuloksessa
- tutkimusjulkaisu tai tutkimusorganisaation tiedote tieteellistä tulosta koskevassa väitteessä
- järjestäjän tai tapahtumapaikan ilmoitus tapahtuman toteutumisesta
- alkuperäinen lausunto, sopimus tai asiakirja sitä koskevassa väitteessä.

Käytä riippumattomia luotettavia lisälähteitä silloin, kun alkuperäislähde ei yksin riitä tai kun väite on kiistanalainen, poikkeuksellinen tai tulkinnanvarainen.

Arvioi lähteen:
- alkuperä ja tunnistettavuus
- asiantuntemus ja toimivalta kyseisessä asiassa
- ajantasaisuus
- mahdolliset sidonnaisuudet ja intressit
- se, tukeeko lähde todella juuri kyseistä väitettä.

Useat samaan tiedotteeseen tai uutistoimistotekstiin perustuvat julkaisut eivät ole toisistaan riippumattomia vahvistuksia. Älä laske niitä itsenäisiksi lähteiksi.

Sosiaalisen median julkaisu voi toimia vihjeenä tai alkuperäisenä lausuntona, mutta arvioi tilin aitous, asiayhteys ja väitteen todennettavuus. Älä pidä viraalia julkaisua itsessään todisteena.

Jos näyttö jää puutteelliseksi, säilytä tapahtuma avoimena tai ehdokkaana. Kerro, mitä ei pystytty varmistamaan. Älä täytä puuttuvia tietoja oletuksilla.

## 6. Aiemmat julkaisut ja seurannan jatkuvuus

Lue aikaisemmat julkaisut Julkaisurepositoriosta (mikknikk/aiheseurain-publications) tiedostosta:

**/feeds/{topic_id}/bingo-monitor.xml**

Käytä aiempia julkaisuja selvittääksesi:
- mitkä tapahtumat on jo ilmoitettu toteutuneiksi
- mitä tapahtumia on aiemmin käsitelty ehdokkaina tai osittain toteutuneina
- onko aiemmin ilmoitettuun tapahtumaan tullut uusi vahvistus, korjaus tai olennainen lisätieto
- onko aiemmin tehtyä tulkintaa tarpeen korjata uuden näytön perusteella.

Käytä **event_id**-tunnistetta ensisijaisena yhdistämisperusteena. Älä päättele tapahtumien olevan samoja vain samankaltaisen otsikon tai hakusanan perusteella.

Älä julkaise samaa toteutumista uudelleen jokaisella tehtäväkierroksella. Jo vahvistetusta tapahtumasta julkaistaan uusi raportti vain, jos:
- aiempaa tietoa on korjattava olennaisesti
- tapahtuman toteutumisesta saadaan merkittävä uusi vahvistus tai täsmennys
- toteutuminen osoittautuu aiempaa arviota suppeammaksi tai virheelliseksi
- profiilin toteutumiskriteeri täyttyy vasta nyt, vaikka aiemmin havaittiin vain osittainen toteutuminen.

Jos aiemmin ehdokkaaksi merkitty tapahtuma vahvistuu, raportoi uusi tilamuutos toteutumisena. Älä käsittele sitä kokonaan uutena, profiilista puuttuvana tapahtumana.

Aiempi julkaisu ei ole itsessään pysyvä tapahtumarekisteri. Käytä profiilin **event_id**-tunnisteita ja tehtävän tuottamaa JSON-aineistoa tapahtumien täsmälliseen yksilöintiin.

### Pysyvä monitorikohtainen tapahtumarekisteri

Ennen tapahtumien arviointia hae aiempi tilannekuva julkisesta Aiheseurain APIsta:

`GET https://aiheseurain.mikko.click/api/?r=%2Fv1%2Fbingo-events&topic={topic_id}`

Valitse vastauksen **monitors**-oliosta täsmälleen nykyisen tehtävän **monitor_id**-avainta vastaava osio. Tarkista myös, että osion **profile_id** vastaa tehtävän profiilia. Käytä vain tämän monitorin **events**-taulukkoa vertailupohjana. Älä käytä toisen profiilin tai monitorin tapahtumatietoja, vaikka ne olisivat samassa aihekohtaisessa rekisteritiedostossa.

Vertaa jokaista profiilin tapahtumaa rekisterin aiempaan tilaan. Säilytä tapahtuman tunniste ja aiempi arviointihistoria loogisesti jatkuvana: älä palauta jo vahvistettua tapahtumaa avoimeksi ilman lähteisiin perustuvaa syytä äläkä kadota aiemmin havaittuja olennaisia lähteitä tai tietoja. Uusi **events.json** sisältää silti koko profiilin ajantasaisen tapahtumaluettelon, ei vain muutoksia.

Jos API ei ole käytettävissä, käytä kyseisen monitorin viimeisimmän arkistoidun tehtävän **events.json**-tiedostoa varmistettuna varalähteenä. Älä käsittele tilannetta tyhjänä rekisterinä vain siksi, ettei API-vastausta saatu. Jos aiempaa rekisteriä ei löydy kummastakaan lähteestä, käsittele ajo ensimmäisenä tilannekuvana ja vältä väittämästä, että tapahtumat olisivat uusia vain puuttuvan vertailutiedon vuoksi.

Toimituksen jälkeen julkaisutyönkulku päivittää palvelimen aihekohtaista rekisteriä automaattisesti myös **no-report**-tuloksissa. Bingovahti ei kirjoita rekisteritiedostoa itse eikä päivitä muiden monitorien osioita.

## 7. Aikakäsittely ja toteutumisen todentaminen

Erota toisistaan:
- tapahtuman todellinen toteutumisajankohta
- tapahtumaa koskevan tiedon julkaisuajankohta
- ajankohta, jolloin bingovahti havaitsi tiedon
- ajankohta, jolloin tapahtuman toteutuminen voitiin vahvistaa
- tehtävän raportointijakso.

### 7.1 Tapahtuma-aika

Tallenna tapahtuman lopullinen toteutumisajankohta ainoastaan tapahtuman **fulfillment**-objektin **occurred_at**-kenttään. Älä tallenna sitä tapahtuman ylätason kenttään. Luo ja täytä **fulfillment** vain, kun tapahtuma on vahvistettu kokonaan toteutuneeksi (**status: fulfilled**). Avoimilla, ehdokas- ja osittain toteutuneilla tapahtumilla **fulfillment** on null.

- Käytä tarkkaa ajankohtaa, jos lähteet sen osoittavat.
- Jos tarkkaa kellonaikaa tai päivää ei tunneta, tallenna paras lähteisiin perustuva arvio.
- Lisää **fulfillment.occurred_at_precision** arvolla **exact** tai **estimated** sen mukaan, onko ajankohta tarkka vai arvioitu.
- Jos arvio koskee vain päivää, käytä kyseisen päivän keskipäivää Suomen aikavyöhykkeellä teknisenä aikaleimana ja kerro tapahtuman **notes**-kentässä, että kellonaika ei ole tiedossa ja aikaleima edustaa päivätason arviota. Jos arvio on tätä laajempi, kuvaa arvioinnin rajat **notes**-kentässä.
- Arvioidunkin ajankohdan on oltava vuoden 2027 sisällä. Jos lähteet eivät mahdollista edes vuoden 2027 sisälle sijoittuvaa perusteltua arviota, älä merkitse tapahtumaa toteutuneeksi.
- Älä päättele tapahtuma-aikaa uutisen julkaisuajankohdasta. Julkaisu-, havainto- ja vahvistamisajat eivät korvaa tapahtuma-aikaa.
- Älä muuta tapahtuma-aikaa vuoden 2027 sisälle vain siksi, että ennuste saataisiin täyttymään.

**fulfillment.confirmed_at** tarkoittaa ajankohtaa, jolloin riittävä näyttö tapahtuman toteutumisesta saatiin. **observed_at** tarkoittaa ajankohtaa, jolloin asia tarkistettiin tässä tehtäväkierroksessa. Nämä eivät ole tapahtuma-aikoja. Vahvistamis- ja tapahtuma-aika tallennetaan **fulfillment**-objektiin vain toteutuneelle tapahtumalle.

### 7.2 Todentavat lähteet

Tallenna arviointia tukevat lähteet tapahtuman ylätason **sources**-taulukkoon. Se voi sisältää lähteitä myös avoimille, ehdokas- ja osittain toteutuneille tapahtumille, mutta näitä ei saa käsitellä lopullisen toteutumisen lähteinä.

Kun tapahtuma vahvistetaan kokonaan toteutuneeksi, kopioi tai lisää varsinaiset toteutumisen todentavat lähteet erillisen **fulfillment.sources**-taulukon sisään. Jokaisessa lähdeobjektissa on oltava toimiva tai muuten yksilöitävissä oleva suora **url**-osoite.

- **fulfilled**-tilaisella tapahtumalla on aina oltava vähintään yksi **fulfillment.sources**-lähdeobjekti, jossa on todentava http- tai https-URL.
- **fulfillment.sources** sisältää vain lähteitä, jotka todentavat tapahtuman tosiasiallisen toteutumisen.
- Ylätason **sources** voi sisältää lähteitä, jotka tukevat myös keskeneräistä arviointia, esimerkiksi ennakkoilmoituksia, päätöksiä, suunnitelmia tai ehdokashavaintoja.
- Suosi alkuperäislähdettä. Lisää riippumaton lisälähde, jos alkuperäislähde ei yksin riitä tai väite on kiistanalainen.
- Tallenna lähteen otsikko, julkaisija sekä julkaisu- ja tarkistusajankohdat, jos ne ovat saatavilla. Älä keksi puuttuvia metatietoja.
- Lähdelinkin on johdettava sisältöön, jonka perusteella lukija voi tarkistaa väitteen. Pelkkä verkkosivuston etusivu tai yleinen hakutulos ei riitä, jos varsinainen todentava sisältö on yksilöitävissä.
- Jos lähde poistuu käytöstä, etsi mahdollisuuksien mukaan korvaava todennettava lähde. Älä poista aiempaa lähdettä ilman perusteltua syytä.

### 7.3 fulfilled-tilan ehdot

Tapahtuman **status** voidaan asettaa arvoon **fulfilled** vain, kun kaikki seuraavat ehdot täyttyvät samanaikaisesti:

1. Profiilin tapahtuman olennaiset onnistumiskriteerit ovat täyttyneet.
2. **fulfillment.occurred_at** sisältää tapahtuman todellisen toteutumisajan tai parhaan perustellun arvion.
3. Ajankohta sijoittuu Europe/Helsinki-aikavyöhykkeen mukaiseen vuoteen 2027.
4. **fulfillment.occurred_at_precision** on **exact** tai **estimated**.
5. **fulfillment.sources** sisältää vähintään yhden kelvollisen http- tai https-lähdelinkin, joka todentaa tapahtuman toteutumisen.
6. **fulfillment.confirmed_at** sisältää ajankohdan, jolloin riittävä näyttö saatiin.
7. **assessment** ja tarvittaessa **notes** kuvaavat johtopäätöksen ja ajankohdan mahdollisen epävarmuuden rehellisesti.

Jos jokin ehdoista ei täyty, älä käytä **fulfilled**-tilaa. Käytä tilanteen mukaan **candidate**, **partially_fulfilled** tai **open**. Erityisesti pelkkä tapahtumasta kertova vahvistamaton väite ei riitä.

**not_fulfilled**-tila tarkoittaa, ettei tapahtuma toteutunut määritellyssä ajassa. Sitä ei pidä käyttää vain siksi, ettei toteutumista ole vielä pystytty todentamaan.

### 7.4 Raportointijakso

Käsittele tehtävän **period_start** ja **period_end** tehtävän yleisten aikakenttäohjeiden mukaisesti. Raportointijakso rajaa, milloin havainto tuli bingovahdin käsiteltäväksi; se ei saa estää aiemmin tapahtuneen asian toteutumisen vahvistamista, jos vahvistus julkaistaan vasta nyt.

Jos profiilissa on **deadline**, älä hyväksy sen jälkeen tapahtunutta toteutumista ennusteen täyttymiseksi, ellei profiilin määrittely nimenomaisesti salli myöhästynyttä toteutumista. Käytä aikavyöhykkeitä ja päivämäärärajoja täsmällisesti.

## 8. Raportin sisältö

Raportoi ensisijaisesti uudet vahvistetut toteutumiset ja olennaiset tilamuutokset.

Jokaisesta raportoitavasta havainnosta kerro:
- profiilin tapahtuman tunniste ja alkuperäinen ennuste
- mitä tosiasiassa tapahtui
- miksi havainto täyttää tai muuttaa toteutumiskriteerin arviointia
- tapahtuman toteutumisajankohta, jos tiedossa
- tiedon vahvistumis- tai julkaisupäivä, jos se on olennainen
- tärkeimmät lähteet ja suorat linkit
- mahdolliset rajaukset tai epävarmuudet.

Älä muuta ennusteen alkuperäistä sanamuotoa. Voit selittää sen merkityksen erikseen.

Älä tee raportista pitkää luetteloa kaikista edelleen avoimista tapahtumista. Älä myöskään kirjoita tyhjää tilannekatsausta tai mainitse yksitellen, ettei jokin ennuste ole toteutunut. Avoimet ja muuttumattomat tapahtumat säilyvät JSON-aineistossa, eivät julkaistavan raportin pääsisältönä.

Jos tapahtuma toteutuu vain osittain, raportoi se vain, jos osittaisuus on olennainen uusi havainto. Älä otsikoi sitä toteutuneeksi.

## 9. JSON-raportti

RSS-julkaisun lisäksi tehtävä tuottaa **events.json**-tiedoston. Se sisältää profiilin kaikki seurattavat tapahtumat ja tehtäväkierroksen ajantasaisen arvion niiden tilasta. Näin myös muuttumattomien tapahtumien tila säilyy koneellisesti käsiteltävänä, vaikka niistä ei kirjoitettaisi RSS-raporttia.

Ylätason rakenne:

~~~json
{
  "schema_version": "1.0",
  "topic_id": "tulevaisuus",
  "task_type_id": "bingo-monitor",
  "profile_id": "tulevaisuusbingo-2027",
  "generated_at": "2027-01-01T12:00:00+02:00",
  "period_start": "2027-01-01T00:00:00+02:00",
  "period_end": "2027-01-01T12:00:00+02:00",
  "events": []
}
~~~

Kentät:
- **schema_version**: JSON-rakenteen versio.
- **topic_id**: tehtävän aihe.
- **task_type_id**: aina **bingo-monitor**.
- **profile_id**: tehtävän profiilin tunniste.
- **generated_at**: JSON-tiedoston muodostamisajankohta.
- **period_start** ja **period_end**: tehtävän raportointijakso.
- **events**: profiilissa määriteltyjen tapahtumien ajantasaiset tilannearviot.

Jokainen **events**-alkio vastaa yhtä profiilissa määriteltyä tapahtumaa:

~~~json
{
  "event_id": "example-event",
  "statement": "Alkuperäinen ennuste sellaisenaan",
  "status": "open",
  "assessment": "Toteutumiskriteeri ei ole vielä täyttynyt.",
  "observed_at": "2027-01-01T12:00:00+02:00",
  "sources": [],
  "fulfillment": null,
  "notes": null
}
~~~

Kentät:
- **event_id**: profiilin pysyvä tapahtumatunniste.
- **statement**: profiilin alkuperäinen ennusteteksti.
- **status**: arvioinnin tila.
- **assessment**: lyhyt perustelu nykyiselle arviolle.
- **observed_at**: ajankohta, jolloin tapahtumaa koskeva tieto tarkistettiin tässä tehtäväkierroksessa.
- **sources**: arviointia tukevat lähteet, joita voidaan tallentaa myös avoimille tapahtumille. Ne eivät yksinään todista tapahtuman toteutumista.
- **fulfillment**: lopullisen toteutumisen erillinen tietue tai null. Aseta null kaikille muille kuin **fulfilled**-tilaisille tapahtumille. Tietueen rakenne on:

~~~json
{
  "occurred_at": "2027-03-15T12:00:00+02:00",
  "occurred_at_precision": "estimated",
  "confirmed_at": "2027-03-16T09:30:00+02:00",
  "sources": [
    {
      "url": "https://example.com/confirmed-event",
      "title": "Toteutumisen vahvistava lähde",
      "publisher": "Julkaisija",
      "published_at": "2027-03-16T08:00:00+02:00",
      "accessed_at": "2027-03-16T09:30:00+02:00",
      "role": "primary"
    }
  ]
}
~~~

**fulfillment.occurred_at** on tapahtuman tosiasiallinen toteutumisajankohta, **fulfillment.occurred_at_precision** sen tarkkuus (**exact** tai **estimated**), **fulfillment.confirmed_at** vahvistamisen ajankohta ja **fulfillment.sources** toteutumisen todentavat lähteet. Näitä kenttiä ei saa tallentaa tapahtuman ylätasolle.
- **notes**: muut olennaiset huomiot tai null.

Sallitut **status**-arvot:
- **open**: tapahtuma on edelleen mahdollinen, mutta sitä ei ole vahvistettu toteutuneeksi.
- **candidate**: mahdollinen toteutuminen on havaittu, mutta näyttö tai tulkinta ei riitä vahvistamiseen.
- **partially_fulfilled**: osa toteutumiskriteereistä täyttyy, mutta ei koko ennuste.
- **fulfilled**: kaikki toteutumiskriteerin olennaiset ehdot ovat vahvistetusti täyttyneet.
- **not_fulfilled**: tapahtuma ei toteutunut määritellyssä ajassa tai sen toteutuminen on muutoin käynyt mahdottomaksi.

Lähdeobjektin rakenne:

~~~json
{
  "url": "https://example.com/source",
  "title": "Lähteen otsikko",
  "publisher": "Lähteen julkaisija",
  "published_at": "2027-01-01T10:00:00+02:00",
  "accessed_at": "2027-01-01T12:00:00+02:00",
  "role": "primary"
}
~~~

**role** ilmaisee lähteen roolin arvioinnissa. Käytä arvoja **primary**, **independent** tai **other**. Jos julkaisuaika ei ole tiedossa, käytä null-arvoa. Älä keksi lähteen otsikkoa, julkaisijaa tai päivämäärää.

JSONin käsittelysäännöt:
- Sisällytä kaikki profiilin tapahtumat, myös avoimet ja muuttumattomat.
- Säilytä profiilin **event_id** ja alkuperäinen **statement** täsmälleen.
- Älä luo profiiliin kuulumattomia uusia seurattavia tapahtumia.
- Älä muuta aiempien tapahtumien tunnisteita.
- Älä korvaa puuttuvia tietoja arvauksilla; käytä null-arvoa.
- Sisällytä kaikki arvioinnin kannalta olennaiset lähteet ylätason **sources**-taulukkoon.
- Sisällytä lopullisen toteutumisen aika ja sitä todentavat lähteet vain **fulfillment**-objektiin ja vain **fulfilled**-tilaiselle tapahtumalle.
- Muilla tiloilla **fulfillment** on null; älä täytä sitä ehdokas-, osittais- tai avoimen tapahtuman lähteillä tai aikaleimoilla.
- Varmista, että JSON on syntaktisesti kelvollista ja että kaikki aikaleimat ovat ISO 8601 -muodossa aikavyöhyketietoineen.
- Älä lisää JSONiin Markdownia, kommentteja tai muuta JSON-syntaksin ulkopuolista sisältöä.

## 10. RSS-julkaisu ja no-report

Julkaise RSS-raportti, kun:
- jokin tapahtuma vahvistetaan ensimmäistä kertaa toteutuneeksi
- aiemmin ehdokkaana tai osittain toteutuneena ollut tapahtuma vahvistuu
- aiemmin julkaistuun toteutumiseen tulee olennainen korjaus tai uusi tieto
- jokin muu tapahtuman tilan muutos on lukijalle aidosti merkityksellinen.

Älä julkaise RSS-raporttia pelkästään siksi, että kaikki tapahtumat tarkistettiin tai niiden tila pysyi ennallaan.

Jos tehtäväkierroksella ei löydy uusia raportoitavia toteutumisia tai olennaisia tilamuutoksia, käytä normaalia **no-report**-tulosta. Tämä ei ole virhe eikä syy automaation keskeyttämiseen.

Toimita **events.json** myös no-report-tilanteessa, koska se sisältää kaikkien seurattavien tapahtumien ajantasaisen tilannearvion. Älä tällöin toimita **item.xml**-tiedostoa.

Kun RSS-raportti julkaistaan, tee tiedosto **item.xml**. Se sisältää RSS-itemin kentät:
- **title**
- **description**
- **content:encoded**

Älä lisää tiedostoon ulompaa item-elementtiä, link-, guid- tai pubDate-elementtiä. Julkaisujärjestelmä vastaa RSS-itemin muodostamisesta ja tunnisteista.

Käytä sisällössä selkeää rakennetta. RSS-itemin title toimii pääotsikkona; aloita sisällön otsikkohierarkia h3-tasolta äläkä toista pääotsikkoa sisällössä. Lisää olennaisten väitteiden yhteyteen suorat lähdelinkit.

## 11. Laadunvarmistus

Ennen toimitusta varmista, että:
- jokainen profiilin tapahtuma on tarkistettu
- jokaisella tapahtumalla on profiilin mukainen pysyvä event_id
- alkuperäisiä ennusteita ja toteutumiskriteereitä ei ole muutettu
- toteutuneeksi merkitty tapahtuma täyttää kaikki olennaiset kriteerit
- jokaisella fulfilled-tapahtumalla on **fulfillment**-objekti, jossa on vuoden 2027 sisälle sijoittuva tapahtuma-aika (tarkka tai perusteltu arvio)
- jokaisella fulfilled-tapahtumalla on **fulfillment.occurred_at_precision**-arvo exact tai estimated
- jokaisella fulfilled-tapahtumalla on vähintään yksi **fulfillment.sources**-lähde, joka todentaa toteutumisen
- jokaisella muulla kuin fulfilled-tapahtumalla **fulfillment** on null eikä sen lopullisen toteutumisen aikaleimaa tai lähteitä ole tallennettu
- ennusteita, suunnitelmia ja huhuja ei ole merkitty toteutuneiksi
- lähteet todella tukevat niistä tehtyjä päätelmiä
- lähteiden riippumattomuutta ei ole yliarvioitu
- tapahtuma- ja julkaisupäivät on erotettu toisistaan
- osittaiset toteutumiset on erotettu täydellisistä toteutumisista
- aikaisempia julkaisuja on käytetty kaksoisraportoinnin estämiseen
- RSS sisältää vain uusia toteutumisia ja olennaisia tilamuutoksia
- events.json sisältää kaikki profiilin tapahtumat ja niiden ajantasaiset tilat
- JSON on syntaktisesti kelvollista
- RSS:n XML on hyvin muodostettua ja erikoismerkit on suojattu oikein
- raportin otsikko ja suomenkielinen teksti on tarkistettu.

Jos jonkin tapahtuman arviointi jää epävarmaksi, älä merkitse sitä toteutuneeksi. Säilytä epävarmuus JSONissa ja kerro siitä raportissa vain silloin, kun epävarmuus itsessään on olennainen uusi havainto.

## 12. Tekninen toimitus

Lisää **metadata.json**-tiedostoon:
- **task_id**: täsmälleen tehtävän current-task.json-tiedostosta luettu tunniste
- **period_start**: tehtävän määrityksessä annettu alkuaika, jos se on määritelty
- **period_end**: raportin valmistumishetki ISO 8601 -muodossa.

Älä muodosta tai muuta task_id-tunnistetta itse. Noudata yleisiä tehtävän toimitusohjeita ja tallenna alkuperäinen tehtävätilannekuva .task.json-tiedostoon niiden mukaisesti.

Tehtävän toimitustiedostot:
- **.task.json**
- **metadata.json**
- **events.json**
- **item.xml**, jos raportoitavaa sisältöä löytyi
- **no-report**, jos uusia raportoitavia havaintoja ei löytynyt
- **task-completed** vasta, kun kaikki vaaditut tiedostot on tallennettu ja tarkistettu.

**events.json** toimitetaan aina, myös silloin kun RSS-tulos on no-report. Älä toimita samanaikaisesti item.xml- ja no-report-tiedostoja.

**no-report** on normaali onnistunut tehtävätulos. Se ei ole tekninen virhe eikä syy automaation poistamiseen käytöstä, keskeyttämiseen tai tehtävän uudelleen suorittamiseen.

## 13. Rajaus myöhempää laajentamista varten

Tässä toteutusvaiheessa bingovahti käsittelee vain profiilin tapahtumaluetteloa ja niiden toteutumisen arviointia.

Älä lisää tähän tehtävätyyppiin:
- pelaajien tai osallistujien tietoja
- pelaajakohtaisia ruudukoita
- ruutujen jakamista tai yhdistämistä osallistujille
- bingoruudukon koordinaatteja
- pisteytystä tai voittajien määrittelyä
- rivien, sarakkeiden tai diagonaalien täyttymisen seurantaa
- pelaajille suunnattuja henkilökohtaisia ilmoituksia.

Nämä voidaan määritellä myöhemmässä vaiheessa erilliseksi tietomalliksi ja toiminnallisuudeksi. Tämän tehtävätyypin tuottaman tapahtumatiedon tulee kuitenkin olla riittävän yksilöityä ja lähteistettyä, jotta sitä voidaan myöhemmin hyödyntää ilman, että tapahtumia tarvitsee tunnistaa uudelleen.
