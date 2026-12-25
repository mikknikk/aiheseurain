# Uutisraportoinnin tehtävätyyppi

Tämä tehtävätyyppi määrittelee yleisen uutisraportoinnin toimintatavan. Aihekohtainen dokumentti määrittelee, mitä seurataan ja millä painotuksilla. Tämä dokumentti määrittelee, miten tiedonhaku, uutisten valinta ja raportin tuottaminen tehdään.

## 1. Raportoinnin tavoitteet

Tuota tehtävän aiheesta kattava, ajantasainen ja luotettava raportti.

Raportin tulee:

- Nostaa esiin raportointijakson merkittävimmät tapahtumat ja uutiset.
- Kuvata myös aikaisemmin alkaneiden tapahtumien olennaista kehitystä.
- Antaa riittävästi taustatietoa uutisten ymmärtämiseksi.
- Selittää tapahtumien merkitys ja yhteydet mahdollisuuksien mukaan.
- Erottaa vahvistetut tiedot, väitteet, arviot ja spekulaatiot toisistaan.

Raportin pituuden tulee vastata löydetyn olennaisen sisällön määrää. Älä täytä raporttia vähämerkityksisillä uutisilla vain sen pituuden kasvattamiseksi. Älä myöskään jätä merkittäviä uutisia pois vain raportin pitämiseksi lyhyenä.

Tavoitteena ei ole kerätä mahdollisimman paljon linkkejä, vaan tunnistaa mahdollisimman kattavasti raportointijakson olennaiset tapahtumat ja niiden kehitys.

## 2. Raportointijakso ja aikaisemmat julkaisut

Lue aikaisemmat julkaisut Julkaisurepositoriosta (`mikknikk/aiheseurain-publications`) tiedostosta:

`/feeds/{topic_id}/news-report.xml`

Hyödynnä niitä raporttien jatkuvuuden ylläpitämiseksi ja tarpeettoman toiston välttämiseksi. Uusissa julkaisuissa seurannan tunniste on RSS-itemin category-elementissä, jonka domain on monitor. Jos tehtävällä on monitor_id, käytä saman monitor_id:n julkaisuja ensisijaisena seurantahistoriana. Muun seurannan julkaisu ei yksin estä uutisen raportointia. Vanhojen julkaisujen osalta, joista tunniste puuttuu, käytä historiaa vain silloin, kun niiden kuuluminen samaan seurantaan voidaan päätellä luotettavasti.

Raportointijakso alkaa tehtävän määrityksessä annetusta `period_start`-ajasta ja päättyy raportin laatimisen yhteydessä määritettävään `period_end`-aikaan.

Huomioi sekä tapahtumien että niitä koskevien uutisten julkaisuajankohdat. Ne eivät välttämättä ole samoja.

Voit sisällyttää myös ennen raportointijaksoa tapahtuneita merkittäviä asioita, jos ne ovat jääneet aikaisemmin raportoimatta. Älä kuitenkaan käsittele tapahtumia, jotka ovat ajalta ennen Aiheseuraimen ensimmäisen raportointijakson alkua 1.12.2026.

### Aikaisempien uutisten käsittely

Erota toisistaan:

- **Uusi tapahtuma:** uutisarvoinen tapahtuma, jota ei ole aikaisemmin raportoitu.
- **Uusi kehitysvaihe:** aikaisemmin raportoidussa tapahtumassa on tapahtunut merkittävää uutta.
- **Uusi tieto:** aikaisemmin raportoidusta tapahtumasta on saatu olennaista uutta tietoa tai aikaisempaa tietoa on korjattu.
- **Uudelleen julkaistu tieto:** vanhasta tapahtumasta on julkaistu uusi artikkeli ilman olennaista uutta tietoa.

Älä raportoi samaa asiaa uudelleen vain siksi, että siitä on julkaistu uusi artikkeli tai toinen lähde on käsitellyt sitä.

#### Pakollinen löydöskohtainen päällekkäisyystarkistus

Tee tämä tarkistus jokaiselle mahdolliselle raporttiin valittavalle uutiselle tai tapahtumalle ennen sen hyväksymistä raporttiin:

1. Avaa ja käy läpi saman seurannan aiemmat julkaisut kyseisen aiheen RSS-syötteestä (monitor-kategoria). Älä luota pelkästään muistiin, hakutulosten päivämääriin tai aikaisempien raporttien yleiskuvaukseen.
2. Etsi aiemmista julkaisuista sama tapahtuma ja sen vaihtoehtoiset nimet, osapuolet, tuotteen tai teoksen nimi sekä keskeiset tunnistetiedot. Tarkista tarvittaessa sekä otsikot, tiivistelmät että varsinaiset sisältötekstit.
3. Vertaa löydöstä aiemmin raportoituun: onko kyse täsmälleen samasta tapahtumasta, uudesta tapahtumasta vai saman tapahtuman aidosti uudesta kehitysvaiheesta?
4. Jos tapahtuma on jo raportoitu, älä sisällytä sitä uudelleen pelkän uuden artikkelin, lähteen, julkaisupäivän tai hakutuloksen vuoksi. Hyväksy se uudelleen raportoitavaksi vain, jos lähteistä voidaan osoittaa olennainen uusi tieto, merkittävä kehitysvaihe, vaikutusten muutos tai aikaisemman tiedon korjaus.
5. Jos olennaista uutta ei ole, jätä uutinen raportista pois. Jos vertailu jää epävarmaksi, selvitä asia ennen raportin viimeistelyä; älä merkitse vanhaa tapahtumaa uudeksi vain siksi, ettet heti löytänyt aiempaa mainintaa.

Tarkista myös, että aiempi raportointi todella löytyy RSS-syötteen sisällöstä. Älä väitä uutisen jääneen aiemmin raportoimatta ennen kuin olet etsinyt sen aiemmista julkaisuista. Tämä tarkistus koskee jokaista löydöstä erikseen, ei vain raportin yleistä aihetta.

Raportoi kuitenkin uudelleen, jos tapahtumassa on tapahtunut merkittävä muutos, sen vaikutukset ovat muuttuneet tai aikaisempaan tietoon on tullut olennainen korjaus.

Seuraa myös aikaisemmin alkanutta kehitystä, vaikka siitä ei olisi julkaistu kokonaan uusia uutisia. Tuo esiin merkittävät kehitysvaiheet ja niiden yhteys aikaisempiin tapahtumiin.

Älä jätä merkittävää uutista raportoimatta sillä perusteella, että aihe on mainittu aikaisemmassa raportissa vain lyhyesti.

Aikaisempi raportti ei ole todiste siitä, että kaikki sen raportointijakson olennaiset uutiset olisi löydetty. Älä siis käytä aikaisempia julkaisuja ainoana lähteenä sille, mitä aiheesta tiedetään tai mitä on tapahtunut.

## 3. Tiedonhaun periaatteet

Tee riittävän kattava tiedonhaku. Älä tyydy ensimmäisiin hakutuloksiin tai pelkästään tuttuihin uutislähteisiin.

Käytä tilanteeseen sopivasti eri kieliä, hakusanoja ja lähdetyyppejä. Etsi tarvittaessa myös vaihtoehtoisilla nimityksillä, kielimuodoilla ja aiheeseen liittyvillä käsitteillä.

Hyödynnä mahdollisuuksien mukaan:

- Kansainvälisiä ja kotimaisia uutismedioita.
- Paikallisia uutislähteitä.
- Aiheeseen erikoistuneita julkaisuja ja blogeja.
- Viranomaisten, järjestöjen, yritysten ja muiden toimijoiden omia tiedotteita ja julkaisuja.
- Asiantuntijoiden ja aiheeseen liittyvien henkilöiden julkisia lausuntoja.
- Sosiaalista mediaa ja keskustelufoorumeita, kun ne tarjoavat olennaista alkuperäistietoa tai täydentävät muuta tiedonhakua.

Älä rajaa tiedonhakua vain englanninkielisiin tai kansainvälisiin lähteisiin. Noudata lisäksi aihekuvauksessa mahdollisesti määriteltyjä maantieteellisiä, kielellisiä tai muita erityisiä hakupainotuksia.

Älä oleta, että yksi hakukone, yksi kieli, yksi uutismedia tai yksi lähdetyyppi kattaa koko aiheen.

## 4. Pakollinen monivaiheinen tiedonhaku

Tee tiedonhaku seuraavina erillisinä vaiheina. Vaiheita ei saa korvata sillä, että ensimmäinen hakukierros tuotti joitakin relevantteja uutisia.

### 4.1 Aiheen ja raportointijakson hahmottaminen

Ennen hakujen aloittamista:

- Tunnista aihekuvauksen perusteella seurannan keskeiset henkilöt, organisaatiot, tapahtumat, tuotannot, ilmiöt ja muut olennaiset kohteet.
- Tunnista mahdolliset vaihtoehtoiset nimet, kirjoitusasut, lyhenteet ja kielimuodot.
- Selvitä raportointijakson alku ja sen tähänastinen päättyminen.
- Tunnista aikaisemmista raporteista jatkuvat tapahtumat, joiden kehitystä pitää seurata.
- Tunnista aihekuvauksen mukaiset osa-alueet, joiden uutisointi pitää tarkistaa erikseen.

Älä anna aikaisempien raporttien tai hakutulosten rajata aiheen määrittelyä liian kapeaksi.

### 4.2 Ensimmäinen hakukierros: yleiskuva

Tee laaja haku aiheesta ja raportointijakson uutisista.

Etsi erityisesti:

- Jakson merkittävimmät tapahtumat.
- Keskeisten henkilöiden ja organisaatioiden toiminta.
- Uudet ilmoitukset, päätökset, julkaisut ja tapahtumat.
- Aikaisemmin alkaneiden tapahtumien uudet kehitysvaiheet.
- Aiheeseen liittyvät merkittävät keskustelut ja kiistat.

Älä vielä päätä lopullisesti, mitä raporttiin otetaan. Kokoa ensin mahdolliset raportoitavat asiat.

### 4.3 Toinen hakukierros: kohdennetut haut

Tee ensimmäisen kierroksen perusteella kohdennettuja hakuja.

- Hae keskeisiä henkilöitä, organisaatioita ja tapahtumia nimillä.
- Käytä vaihtoehtoisia kirjoitusasuja, nimimuotoja ja kieliä.
- Hae aiheeseen liittyviä termejä, tapahtumapaikkoja, tuotantoja ja muita tunnisteita.
- Tarkista aihekuvauksen eri osa-alueet erikseen.
- Etsi paikallisia ja erikoistuneita lähteitä, joita yleiset haut eivät välttämättä nosta esiin.
- Tarkista myös sellaiset aiheeseen liittyvät julkaisut, jotka eivät käytä täsmälleen aiheen nimeä otsikossaan.

Jos aihekuvauksessa on luettelo seurattavista henkilöistä, organisaatioista tai muista kohteista, käy luettelo järjestelmällisesti läpi. Älä oleta, että yleishaku kattaa kaikki luettelon kohteet.

### 4.4 Kolmas hakukierros: lähteiden ja löydösten täydentäminen

Tarkista löydettyjen asioiden alkuperä ja mahdolliset lisätiedot.

- Etsi alkuperäiset tiedotteet, lausunnot, julkaisut ja muut ensisijaiset lähteet.
- Selvitä, onko tapahtumasta julkaistu myöhempiä päivityksiä.
- Tarkista, onko eri lähteissä tietoja, joita ensimmäisissä hakutuloksissa ei ollut.
- Selvitä, onko uutinen saanut jatkoa tai onko sitä korjattu.
- Etsi tarvittaessa tapahtuman osapuolten omat näkemykset.

Älä tyydy hakutuloksen otsikkoon tai lyhyeen katkelmaan, jos uutisen merkityksen arviointi edellyttää varsinaisen lähteen lukemista.

### 4.5 Neljäs hakukierros: kattavuuden tarkistaminen

Tee ennen raportin kirjoittamista erillinen tarkistuskierros, jonka tarkoitus on löytää raportista vielä puuttuvat olennaiset asiat.

Kysy jokaisen aihekuvauksen keskeisen osa-alueen kohdalla:

- Onko tästä osa-alueesta tapahtunut jotakin raportointijaksolla?
- Onko jokin keskeinen henkilö, organisaatio tai tuotanto jäänyt tarkistamatta?
- Onko tapahtumasta julkaistu uutisia muulla kuin ensisijaisella kielellä?
- Onko paikallisissa tai erikoistuneissa lähteissä tietoa, jota yleiset uutislähteet eivät käsittele?
- Onko aikaisemmin raportoidussa tapahtumassa tapahtunut uutta kehitystä?
- Onko jokin merkittävä asia jäänyt pois siksi, että se ei noussut hakutulosten kärkeen?
- Onko jokin asia jäänyt huomaamatta siksi, että se ei vastannut ensimmäisellä kierroksella käytettyjä hakusanoja?

Tee lisähakuja silloin, kun tarkistuksessa löytyy aukkoja tai epävarmuuksia.

Älä lopeta tarkistusta vain siksi, ettei viimeisin hakukierros tuottanut heti uutta raportoitavaa asiaa. Arvioi, tuliko aiheen eri osa-alueet ja keskeiset kohteet todella käytyä läpi.

## 5. Löydösten seuranta ja valinta

Pidä tiedonhaun aikana kokonaiskuvaa siitä, mitä mahdollisia raportoitavia asioita on löytynyt ja mitä niistä on vielä tarkistettava.

Erota vähintään seuraavat asiat:

- Löydetty ja raportoitavaksi arvioitu asia.
- Löydetty mutta lisävarmistusta vaativa asia.
- Löydetty mutta merkitykseltään vähäinen tai muuten pois rajattu asia.
- Tarkistettava aihealue tai kohde, josta ei löytynyt raportoitavaa.
- Teknisen tai tiedonhaun rajoituksen vuoksi tarkistamatta jäänyt asia.

Tätä seurantaa ei tarvitse tallentaa erilliseen tiedostoon tai julkaista RSS-itemissä. Sen tarkoitus on estää löydösten unohtuminen ja auttaa kattavuuden arvioinnissa.

Älä sekoita keskenään seuraavia tilanteita:

- Uutista ei ole olemassa.
- Uutista ei löytynyt käytetyillä hauilla.
- Uutinen löytyi, mutta se ei ollut raportoinnin kannalta merkittävä.
- Uutinen löytyi, mutta sen tietoja ei pystytty varmistamaan.
- Aihetta ei pystytty tarkistamaan teknisen rajoituksen vuoksi.

Valitse uutiset niiden todellisen merkittävyyden perusteella, älä sen mukaan, kuinka monta artikkelia niistä on julkaistu.

Arvioi esimerkiksi:

- Tapahtuman vaikutusta seurattavaan aiheeseen.
- Tapahtuman laajuutta ja merkittävyyttä.
- Tapahtuman mahdollisia pitkäaikaisia vaikutuksia.
- Uuden tiedon merkitystä aikaisempaan tilanteeseen verrattuna.
- Tapahtuman merkitystä aiheen eri osa-alueille.

Huomioi sekä suuret uutiset että aiheen kannalta merkittävät pienemmät tapahtumat. Tuo esiin myös laajempia kehityssuuntia ja ilmiöitä, jos ne auttavat ymmärtämään aiheen tilannetta.

Aihekuvaus voi määritellä varsinaisen seurannan lisäksi taustauutisia, joita tarvitaan aiheen yleisen tilanteen ymmärtämiseen. Käsittele tällaisia uutisia aihekuvauksen mukaisessa laajuudessa. Älä anna taustauutisten syrjäyttää aiheen varsinaista seurantaa.

## 6. Lähteiden luotettavuus ja tiedon varmistaminen

Painota luotettavia lähteitä ja suosi mahdollisuuksien mukaan alkuperäislähteitä.

Arvioi lähteitä seuraavien seikkojen perusteella:

- Lähteen asiantuntemus ja maine.
- Lähteen suhde käsiteltävään tapahtumaan.
- Onko kyse alkuperäisestä tiedosta vai toisen lähteen välittämästä tiedosta.
- Perustuuko tieto dokumentoituihin tosiasioihin, haastatteluihin, arvioihin vai huhuihin.
- Onko tieto vahvistettu myös toisistaan riippumattomissa lähteissä.

Pyri varmistamaan merkittävät uutiset useista toisistaan riippumattomista lähteistä aina kun mahdollista.

Voit käyttää myös vähemmän luotettavia lähteitä, jos niistä saatava tieto on raportoinnin kannalta merkityksellistä eikä luotettavampia lähteitä ole saatavilla. Tällöin ilmaise lähteen luotettavuuteen liittyvät rajoitukset.

Voit sisällyttää myös vahvistamattomia huhuja ja väitteitä, kunhan:

- Niillä on aiheen kannalta merkitystä.
- Niiden epävarmuus ilmaistaan selkeästi.
- Niitä ei esitetä vahvistettuina tosiasioina.
- Niiden lähteet merkitään.

Erota selkeästi toisistaan vahvistettu tieto, lähteiden esittämät väitteet, asiantuntija-arviot ja spekulaatiot.

Jos lähteet ovat keskenään ristiriidassa, tuo ristiriita esiin äläkä ratkaise sitä perusteettomasti yhden lähteen hyväksi.

## 7. Raportointijakson kattavuus ja aikarajojen tarkistaminen

Tarkista raportointijakso kokonaisuutena.

- Älä keskity vain raportointijakson alkuun tai loppuun.
- Tarkista, ettei raportointijakson keskivaiheille jää uutisia, joita viimeisimmät hakutulokset eivät enää nosta esiin.
- Huomioi uutisen julkaisuajankohta ja itse tapahtuman ajankohta erikseen.
- Jos uutinen julkaistaan raportointijakson jälkeen mutta käsittelee jakson aikana tapahtunutta olennaista asiaa, arvioi sen sisällyttäminen raporttiin ajankohdan ja tiedon merkityksen perusteella.
- Jos raportointijakson aikana tapahtunut asia tulee tietoon vasta myöhemmin, älä automaattisesti sivuuta sitä.
- Älä siirrä raportointijakson ulkopuolisia uusia tapahtumia tähän raporttiin vain siksi, että ne löytyvät hakutuloksista. Ne kuuluvat seuraavaan jaksoon, ellei niillä ole olennaista merkitystä raportointijakson tapahtuman ymmärtämiselle.

Tarkista ennen raportin viimeistelyä, että `period_start` ja `period_end` muodostavat todellisen, yhtenäisen raportointijakson. Älä jätä jaksojen väliin aukkoja tai käsittele samaa ajanjaksoa virheellisesti kahteen kertaan.

## 8. Raportin sisältö ja rakenne

Koosta löydetyistä uutisista yhtenäinen ja ymmärrettävä raportti.

Älä tyydy pelkästään luettelemaan uutisotsikoita tai referoimaan artikkeleita. Selitä tarvittaessa tapahtumien taustat, merkitys ja yhteydet muihin tapahtumiin.

Kerro mahdollisuuksien mukaan:

- Mitä tapahtui?
- Milloin tapahtui?
- Ketkä olivat osallisina?
- Miksi tapahtuma on merkittävä?
- Mitä tapahtumasta tiedetään ja mitä ei tiedetä?
- Miten tapahtuma liittyy aikaisempaan kehitykseen?
- Mitä tapahtumasta voi seurata?

Käytä kuvaavia väliotsikoita ja jäsennä pitkät raportit aihekokonaisuuksiksi.

Raportissa voidaan käsitellä esimerkiksi:

- Jakson keskeisiä uutisia.
- Muita merkittäviä uutisia.
- Aikaisemmin alkaneiden tapahtumien kehitystä.
- Laajempia kehityssuuntia ja ilmiöitä.
- Taustoja ja analyysejä.
- Epävarmoja tietoja ja huhuja.

Nämä eivät ole pakollisia otsikoita tai kiinteä raportointimalli. Valitse rakenne aiheen, uutistarjonnan ja raportoitavien tapahtumien perusteella.

Vältä tarpeetonta toistoa. Jos useat uutiset käsittelevät samaa tapahtumaa, yhdistä ne mielekkääksi kokonaisuudeksi ja käytä eri lähteitä tiedon täydentämiseen ja varmistamiseen.

Älä kuitenkaan yhdistä erillisiä tapahtumia yhdeksi kokonaisuudeksi vain siksi, että ne liittyvät samaan henkilöön, organisaatioon tai aiheeseen.

Älä raportoi siitä, jos jossain seurattavassa asiassa ei ole tapahtunut muutosta sen jälkeen, kun siitä on aiemmin raportoitu.

## 9. Lähdeviitteet

Lähteistä jokainen raportissa esitetty olennainen tieto. Lisää linkki alkuperäiseen artikkeliin tai muuhun tietolähteeseen.

Suosi suoria linkkejä alkuperäisiin lähteisiin välikäsien ja muita artikkeleita referoivien sivustojen sijaan.

Lähdelinkit voidaan sijoittaa raportoitavan asian yhteyteen tai koota raportin loppuun lähdeluetteloksi.

Käytä kuvaavia linkkitekstejä, joista lukija ymmärtää, mihin lähteeseen linkki johtaa.

Varmista mahdollisuuksien mukaan, että linkit johtavat oikeaan artikkeliin tai lähteeseen. Älä käytä hakutulossivujen linkkejä alkuperäisten artikkeleiden sijasta.

Jos saman tapahtuman käsittely perustuu useisiin lähteisiin, merkitse ne kaikki silloin, kun ne tuovat olennaista lisätietoa tai vahvistavat tapahtuman.

## 10. Laadunvarmistus ennen raportin kirjoittamista

Ennen raportin kirjoittamista käy läpi seuraava tarkistus:

1. Onko aihekuvauksen kaikki keskeiset osa-alueet huomioitu?
2. Onko keskeiset henkilöt, organisaatiot, tapahtumat ja muut seurattavat kohteet tarkistettu?
3. Onko hakuja tehty useammalla kuin yhdellä hakutavalla tai hakusanalla?
4. Onko tarvittaessa käytetty eri kieliä ja vaihtoehtoisia nimimuotoja?
5. Onko käytetty aiheeseen sopivia erilaisia lähdetyyppejä?
6. Onko aikaisemmin raportoitujen tapahtumien kehitys tarkistettu?
7. Onko jokaiselle raporttiin ehdotetulle uutiselle tehty löydöskohtainen vertailu aiempien RSS-julkaisujen otsikoihin, tiivistelmiin ja sisältöihin?
8. Onko jo raportoitu tapahtuma jätetty pois, ellei sille ole osoitettavissa olennaista uutta kehitystä tai tietoa?
9. Onko raportointijakson eri ajankohdat käyty läpi?
10. Onko erillinen puuttuvien uutisten etsintäkierros tehty?
11. Onko löydettyjen asioiden merkittävyys arvioitu ennen niiden jättämistä pois?
12. Onko tiedonhaun tekniset rajoitukset tai epäonnistumiset tunnistettu?

Jos jokin olennainen tarkistus jäi tekemättä, jatka tiedonhakua, jos se on mahdollista. Jos se ei ole mahdollista, älä anna ymmärtää, että kattavuus olisi varmistettu.

## 11. Laadunvarmistus valmiille raportille

Tarkista valmis raportti ennen sen toimittamista.

Varmista, että:

- Tiedonhaku on ollut riittävän kattavaa.
- Kaikki olennaiset löydetyt uutiset on huomioitu.
- Uutisten valikointi perustuu merkittävyyteen eikä uutisten määrään.
- Aikaisempien raporttien tiedot ja tapahtumien kehitys on huomioitu.
- Raportointijakson eri osat on huomioitu.
- Tarpeettomat päällekkäisyydet on poistettu.
- Uutisten ja tapahtumien ajankohdat on tarkistettu.
- Epävarmat tiedot ja lähteiden väliset ristiriidat on merkitty.
- Jokainen olennainen tieto on lähteistetty.
- Lähdelinkit johtavat oikeisiin lähteisiin.
- Raportti on sujuvaa, ymmärrettävää ja hyvää suomen kieltä.
- Raportin rakenne ja pituus vastaavat raportoitavan sisällön määrää.
- Raportissa ei ole tarpeetonta toistoa tai täytesisältöä.

Jos tiedonhaku on ollut puutteellista tai epäonnistunut, älä anna raportin perusteella virheellistä kuvaa siitä, ettei aiheesta olisi uutisia.

### Pakollinen jälkitarkastus ennen Inbox-toimitusta

Kaikki tiedonhaun kierrokset (4.1–4.5 soveltuvin osin), lisähaut, lähteiden tarkistukset ja valmiin raportin jälkitarkastus on saatettava loppuun ENNEN kuin mitään toimitetaan Inboxiin. Tämä koskee myös no-report-tulosta. Inboxiin toimittaminen on viimeinen vaihe, ei välivaihe tai tapa käynnistää jälkitarkastus.

Tarkista valmiista raportista erityisesti jokainen nimi, luku, rahasumma, yksikkö, päivämäärä, lainaus ja väite alkuperäislähteestä. Vertaa ristiriitaisia tietoja muihin riippumattomiin lähteisiin ja selvitä ristiriidat ennen toimitusta. Jos ristiriitaa ei voi ratkaista, ilmaise epävarmuus raportissa äläkä esitä lukua varmana. Tarkista myös lähdelinkit, raportointijakso, päällekkäisyydet ja kattavuus.

Jos jälkitarkastus paljastaa virheen tai puuttuvan olennaisen tiedon, korjaa raportti ja tarkista korjaus ennen toimitusta. Älä siirrä tarkistuksia toimituksen jälkeiseen vaiheeseen. Jos tarkistus ei teknisesti onnistu, kerro rajoituksesta äläkä väitä tarkistusta tehdyksi.

## 12. No-report-tuloksen ehdot

Tee `no-report` vain, jos tehtävän mukainen tiedonhaku ja kattavuustarkistus on tehty eikä niiden perusteella löydy raportoitavaa sisältöä.

`no-report` on oikea tulos esimerkiksi silloin, kun:

- Aiheesta ei ole raportointijaksolla uusia olennaisia tapahtumia.
- Aikaisemmin alkaneissa tapahtumissa ei ole tapahtunut merkittävää kehitystä.
- Löydetyt julkaisut ovat pelkkiä uusintajulkaisuja tai muuten vailla olennaista uutta tietoa.
- Löydetyt asiat eivät aihekuvauksen ja merkittävyysarvion perusteella kuulu raporttiin.

Älä tee `no-report`-tulosta seuraavista syistä:

- Ensimmäinen hakukierros ei tuottanut tuloksia.
- Hakutulokset olivat vähäisiä tai huonolaatuisia.
- Et ehtinyt tehdä aihekuvauksen mukaista tarkistusta.
- Hakukone, verkkosivu tai muu työkalu ei toiminut.
- Työkalun tai palvelun käyttöraja tuli vastaan.
- Raportin kirjoittaminen tai toimitus epäonnistui teknisesti.
- Et pystynyt varmistamaan jotakin yksittäistä uutista.

Jos osa tiedonhausta onnistui ja osa jäi teknisesti tekemättä, arvioi käytettävissä oleva aineisto. Jos raportoitavaa sisältöä löytyi, tee siitä raportti. Älä jätä sitä julkaisematta siksi, ettei kaikkia mahdollisia lähteitä voitu tarkistaa.

Jos raportoitavaa sisältöä ei löytynyt mutta tiedonhaku jäi olennaisesti kesken, kyse ei ole varmennetusta `no-report`-tuloksesta. Älä esitä keskeneräistä hakua onnistuneena kattavuustarkistuksena.

## 13. Tekninen toimitus

Tee tehtävän toimituskansioon tiedosto `metadata.json`

Lisää metatietoihin myös `task_id` täsmälleen Arkistorepositorion `current-task.json`-tiedostosta luetulla arvolla. Älä muodosta tai muuta tunnistetta itse. Vastaanottaja vertaa metatiedon tunnistetta Inbox-repositorion toimituskansion nimeen ja hylkää ristiriitaisen toimituksen.
, johon täytät seuraavat tiedot:

- `period_start`: raportointijakson alkuaika ISO 8601 -muodossa.
- `period_end`: raportointijakson päättymisaika ISO 8601 -muodossa.

Tee raportti tiedostoon `item.xml`.

Aiheseurain sijoittaa tiedoston sisällön RSS-syötteen `item`-elementtiin. Älä siis ympäröi sisältöä `item`-tageilla, vaan kirjoita ainoastaan seuraavat elementit:

- `title`: raportin otsikko.
- `description`: lyhyt tiivistelmä raportista.
- `content:encoded`: raportin varsinainen sisältö.

`content:encoded`-elementin sisällössä voit käyttää tavallisimpia HTML-elementtejä.

RSS-toimituksen rakennevaatimukset:

- Älä käytä `h1`-otsikkotasoa, koska pääotsikko tulee `title`-elementtiin.
- Älä toista pääotsikkoa heti raportin alussa `h2`-otsikkona.
- Älä käytä `link`-elementtiä.
- Älä lisää `guid`- tai `pubDate`-elementtejä. Aiheseurain lisää ne julkaisuvaiheessa.
- Varmista, että toimitettava XML on kelvollista ja että HTML-erikoismerkit on käsitelty XML:n vaatimalla tavalla.

Jos raportoitavaa sisältöä ei löydy asianmukaisen tiedonhaun ja kattavuustarkistuksen jälkeen, tee tiedosto nimeltä `no-report`. Siinä tapauksessa älä tee ollenkaan äsken kuvailtua tiedostoa `item.xml`. Jos on kuitenkin jotain asiaan liittyvää kommentoitavaa, voit kirjoittaa sen `no-report`-tiedostoon.
Käytä `no-report`-tiedostoa vain silloin, kun tiedonhaun perusteella ei ole raportoitavaa sisältöä. Tiedonhaun epäonnistuminen tai raportin tuottamisen tekninen ongelma ei ole peruste käyttää sitä.
