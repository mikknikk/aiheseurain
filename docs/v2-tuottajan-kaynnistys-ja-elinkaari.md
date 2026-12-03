# V2-tuottajan käynnistys ja elinkaari

**Versio:** 1.0.1  
**Päiväys:** 3.12.2026  
**Tila:** hyväksytty suunnittelun lähtökohta; toteutustiketit avattu  
**Rajaus:** V2-tuottajan käynnistys ChatGPT:n myöhemmin luotavasta ajoitetusta tehtävästä

## 1. Tavoite

Tämä työpaketti täydentää V2:n jo toteutettua tehtäväjonotusta, vastaanottoa ja julkaisuketjua. Tavoitteena on saada yksi V2-production-tehtävä hallitusti ChatGPT-tuottajan käsiteltäväksi ja viedä sen elinkaari loppuun asti: tehtävän löytäminen, varaaminen, tutkimus-/tuotantotyö, toimitus inboxiin, vastaanotto, arkistointi, julkaisu ja tehtävän päättäminen.

**Tuottaja käynnistyy ChatGPT:n ajoitettuna tehtävänä.** Sitä ajoitettua tehtävää ei ole vielä luotu. Tämä työpaketti suunnittelee ja versioi sille käynnistyspromptin, mutta ei luo ajoitettua tehtävää eikä muuta minkään olemassa olevan tehtävän aikataulua, aikavyöhykettä, asetuksia tai kohdekeskustelua.

## 2. Kaksi eri promptia

Aiheseuraimessa on jo yleiskäyttöinen tuottajaprompti:

- prompt_id: aiheseurain-general-producer, versio 2.0.5
- tiedosto: prompts/producer/aiheseurain-general-producer/v2.0.5.txt
- vastuu: suorittaa tehtäväpyynnön mukainen tutkimus tai tuotantotyö, muodostaa toimituspaketti ja toimittaa se vain raportit-inbox-haaraan.

Tämä ei yksinään ole ChatGPT:n ajoitettuun tehtävään kopioitava käynnistysprompti. Se ei määritä turvallisesti, miten ajoitettu tehtävä löytää aktiivisen runin, varaa sen tai valitsee tehtävän käyttämän tuottajapromptin.

Uusi erillinen käynnistysprompti suunnitellaan promptityypille startup, esimerkiksi tunnisteella aiheseurain-chatgpt-producer-startup. Sen versionhallittu teksti tallennetaan prompts/startup/-hakemistoon ja rekisteröidään prompts/registry.json-tiedostoon. Tarkka tunniste ja versio vahvistetaan toteutustiketissä.

Käynnistyspromptin tehtävä on:
1. lukea tämän promptin ja ohjelmiston versionhallintaan sidotut yleiset ohjeet;
2. löytää instanssin raportit-arkisto-haarasta yksiselitteinen käsiteltävä V2-run;
3. lukea runin viittaama muuttumaton tehtäväsnapshot ja kaikki sen revision-sidonnaiset jatko-ohjeet;
4. tarkistaa, että tehtäväsnapshot nimeää yksiselitteisen tuottajapromptin tunnisteen, version, tiedoston ja ohjelmistorevision;
5. hakea ja noudattaa juuri tätä tuottajapromptin versiota, ei liikkuvan main-haaran uusinta versiota;
6. varata tehtävä ennen varsinaisen työn aloittamista ja kirjata elinkaaritapahtumat sovitulla tavalla;
7. pysähtyä turvallisesti, jos tehtävä, ohje, käyttöoikeus, revisio tai elinkaaritila on epäselvä.

Käynnistysprompti on lyhyt reititys- ja ohjauskerros. Varsinaiset tutkimus-, tuotanto-, toimitus- ja laatukriteerit pysyvät repositoriossa versioituina jatko-ohjeina. Promptiin ei kopioida tehtäväkohtaisia tutkimusohjeita.

## 3. Tehtävän löytäminen ja muuttumattomat lähteet

- Jonotuksen muodostama V2-tehtävä ja sen run-tietue ovat kanonisia raportit-arkisto-haarassa.
- Run-tietueen task_request-viite määrää tehtäväsnapshotin tarkan repositorion, polun ja commit-revision.
- Tuottaja ei etsi tehtävää main-haaran V1-tiedostosta data/tehtava.json, inboxistä eikä vanhoista manuaalipyyntötiedostoista.
- Tehtäväkohtaiset ohjeet, profiilit, lähteet ja tuottajaprompti luetaan täsmälleen tehtäväsnapshotin ilmoittamista revisioista.
- Aktiivisen tehtävän löytämiseen käytetään kanonista run-/event-historiaa ja yhtä yksiselitteistä aktiivista varausta. Jos aktiivisia ehdokkaita on nolla, tuottaja jää odottamaan. Jos niitä on useita tai historia on ristiriitainen, tuottaja ei valitse itse vaan pysähtyy ja raportoi virheen.
- Nykyinen aktiivinen jäkälätutkimuksen run on muodostettu ennen tämän käynnistyssopimuksen toteutusta. Sen snapshot on muuttumaton eikä siihen lisätä jälkikäteen puuttuvaa promptiviittausta. Sen käsittely edellyttää erikseen määriteltyä turvallista yhteensopivuusratkaisua tai uuden tehtäväpyynnön muodostamista nykyisen jonotusmallin kautta.

## 4. Varaus ja elinkaaren tilat

Tuottaja ei saa aloittaa tutkimustyötä pelkästään löydettyään tehtävän. Ensin se varaa tehtävän yksinoikeudella. Varaus on atominen ja kilpailutilanteet ratkaistaan kanonisen arkistotilan revision/CAS-suojauksen avulla. Pelkkä ChatGPT-ajastuksen concurrency tai oletus siitä, ettei ajoja mene päällekkäin, ei riitä.

Elinkaari erottaa vähintään:
- tehtävän elinkaaren (pending, running, completed, failed, expired, tarvittaessa cancelled);
- tuottajan työn (not_started, running, completed, failed);
- vastaanoton ja julkaisun tilat omiksi vaiheikseen.

Tuottajan onnistunut tutkimustyö ja inboxiin toimitettu paketti eivät vielä tarkoita, että vastaanotto, arkistointi tai julkaisu olisi onnistunut. Jokainen vaihe kirjataan erikseen. Tapahtumahistoria on append-only; runin nykytila päivittyy vain sopimuksen sallimilla, atomisilla tilasiirtymillä.

Tehtävä vapautuu seuraavan tehtävän jonotukselle vasta, kun kanoninen elinkaarisääntö toteaa sen päättyneeksi. Aikakatkaisu, hylätty toimitus tai julkaisun epäonnistuminen eivät saa vahingossa vapauttaa tehtävää tai käynnistää rinnakkaista uutta tuotantotyötä.

## 5. ChatGPT-ajastetun tehtävän rooli ja rajat

ChatGPT:n ajoitettu tehtävä on tuottajan käynnistin ja suoritusympäristö. Se ei korvaa Aiheseuraimen kanonisia tietueita eikä saa toimia niiden rinnakkaisena totuuslähteenä.

- Ajoitettu tehtävä tarkistaa, onko käsiteltävää työtä; tyhjä jono on normaali no-op.
- Ajoitetun tehtävän tarkkaa aikataulua, aikavyöhykettä, toistoväliä tai kohdekeskustelua ei päätetä tässä dokumentissa.
- Ajoitettua tehtävää ei luoda eikä sen asetuksia muuteta ennen erillistä käyttäjän nimenomaista käyttöönottohyväksyntää.
- Käynnistysprompti on versionhallittu .txt-tiedosto. Rekisterin kanoninen versio ja ChatGPT-tehtävän asetuksiin tosiasiassa kopioitu versio pidetään erillään ja täsmäytetään ennen käyttöönottoa.
- Tuottaja tarvitsee lukuoikeuden ohjelmisto- ja instanssirepositorion täsmällisiin revisioihin sekä kirjoitusoikeuden vain raportit-inbox-haaraan ja erikseen määritellyn elinkaaren kirjausmekanismin. Käyttöoikeutta ei saa päätellä promptitekstistä.
- Jos käytettävissä oleva GitHub-yhteys ei tue turvallista, atomista varausta tai inbox-kirjoitusta, tuottaja pysähtyy. Oikeusrajaa ei kierretä kirjoittamalla main- tai arkistohaaraan.

Ennen käyttöönottoa testataan nimenomaisesti, mitä GitHub-toimintoja ChatGPT:n ajoitettu tehtävä voi käyttää ja millä identiteetillä. Jos suora turvallinen CAS-kirjaus ei ole mahdollinen, voidaan toteuttaa rajattu GitHub Actions -apuoperaatio varausta tai inbox-toimitusta varten. Tällainen apuoperaatio ei käynnistä tuottajaa eikä muuta ChatGPT-ajastuksen roolia.

## 6. Työpaketin toteutusjärjestys

1. **Tehtäväpaketin ja promptiviitteen sopimus:** määritellään, miten uusi tehtäväsnapshot yksilöi käynnistyspromptin ja varsinaisen tuottajapromptin sekä miten revisiot sidotaan.
2. **ChatGPT-käynnistysprompti:** lisätään uusi startup-prompti, rekisteritietue ja tarkka nouto-/reititysohje. Prompti lukee jatko-ohjeet repositoriosta eikä sisällä tehtäväkohtaisia ohjeita.
3. **Varaus ja tuottajan tilasiirtymät:** toteutetaan yksinoikeudellinen claim, rinnakkaisajon esto, tapahtumat ja palautuminen keskeytyksistä.
4. **Toimituksen elinkaari:** erotetaan tuottajan tulos, inbox-toimitus, vastaanottajan hyväksyntä/hylkäys, arkistointi ja julkaisu.
5. **Päättyminen, timeout ja retry:** määritellään, milloin tehtävä vapautuu, miten myöhäinen toimitus käsitellään ja miten saman runin tekniset uudelleenyritykset erotetaan uudesta tutkimusajosta.
6. **Kokonaisketjun pilotti ja dokumentointi:** ajetaan yksi tehtävä ChatGPT-käynnistyksestä julkiseen varmennettuun julkaisuun ja varmistetaan, että seuraava tehtävä voidaan jonottaa vasta oikean päättymisen jälkeen.

Jokaisen toteutustiketin yhteydessä tehdään ja dokumentoidaan sen muutoksen testit. Kokonaisketjun päästä päähän -testi ja palautumistestit kuuluvat viimeiseen työpaketin vaiheeseen.

## 7. Rajaukset

- Ei luoda vielä ChatGPT:n ajoitettua tehtävää.
- Ei muuteta olemassa olevien ajoitettujen tehtävien aikatauluja, aikavyöhykkeitä, asetuksia tai kohdekeskusteluja.
- Ei muuteta ulkoista Linux-cronia, V2-orkestrointia tai V1:n ajastusta.
- Ei käynnistetä raportintuottajaa ennen kuin prompti, varaaminen, toimitus ja elinkaaren hallinta on toteutettu ja erikseen hyväksytty.
- Ei muuteta nykyistä aktiivista tai arkistoitua tehtäväsnapshotia jälkikäteen.
- Ei aloiteta vaiheen 12 älykästä ylläpitoa (#334) ennen kuin tuottajan elinkaari on todennettu.
- Ei toteuteta Valvomon, Etusivun tai Lukijan käyttöliittymiä tässä työpaketissa.

## 8. Hyväksymiskriteerit

- ChatGPT:n käynnistysprompti on versionhallittu, rekisteröity ja lukee tehtävän jatko-ohjeet täsmällisistä repositoriorevisioista.
- Uusi tehtäväsnapshot sitoo käytettävän tuottajapromptin yksiselitteisesti ja muuttumattomasti.
- Vain yksi tuottaja voi varata aktiivisen tehtävän; rinnakkaiset tai vanhentuneeseen tilaan perustuvat varaukset hylätään.
- Tuottajan onnistuminen, toimituksen vastaanotto, hyväksyntä, arkistointi ja julkaisu näkyvät erillisinä kanonisina tiloina ja tapahtumina.
- Keskeytynyt tuottaja, duplikaattitoimitus, hylätty toimitus, aikakatkaisu ja julkaisun epäonnistuminen käsitellään deterministisesti.
- Seuraavaa tehtävää ei jonoteta aktiivisen tehtävän päälle.
- Yksi todellinen tuotantopilotti päättyy julkisen julkaisun sisältötiivisteen varmennukseen ja kanoniseen päättymistilaan.
- ChatGPT-ajastettu tehtävä luodaan vasta erillisellä käyttäjän hyväksynnällä; tämän työpaketin dokumentointi ja toteutus eivät muuta ajastusta.

## 9. Vakioitu aktiivisen tehtävän manifesti

Käynnistysprompti ei etsi aktiivista tehtävää arkiston run-historiasta. Se lukee aina instanssirepon `main`-haarasta tiedoston `data/producer/active-task.json`.

Manifesti on muuttuva osoitin, ei tehtävän kopio. Se sisältää tilan (`active` tai `none`), tehtäväluokan ja `run_id`:n, muuttumattoman tehtäväsnapshotin tarkan arkistorevision ja polun sekä snapshotin SHA-256-tiivisteen. Se sisältää myös arkistohaaran run-polun ja snapshotin ilmoittaman muuttumattoman producer-promptiviitteen. Manifestin päivitys tapahtuu vasta arkistotietueiden commitoinnin jälkeen ja CAS-suojatusti `main`-haaraan.

Jos tehtäväsnapshotilta puuttuu producer-promptiviite, viite ei täsmää tai manifesti/run/snapshot ovat ristiriidassa, käynnistys estetään. Nykyinen jäkälätehtävä on luotu ennen promptiviitteen käyttöönottoa; sen snapshotia ei muuteta takautuvasti. Manifesti voi osoittaa tehtävään mutta merkitä sen käynnistysvalmiuden estetyksi. Tyhjä jono ilmaistaan saman tiedoston `none`-tilalla; tiedostoa ei poisteta.

Manifesti sijaitsee instanssin `main`-haarassa, kun taas tehtäväsnapshot ja kanoninen run säilyvät `raportit-arkisto`-haarassa. Tämä erottaa muuttuvan löydettävyysosoittimen muuttumattomasta tehtävälähteestä.

## 10. Muutoshistoria

- **1.0.1 – 3.12.2026:** lisättiin vakioitu aktiivisen tehtävän manifesti instanssin `main`-haaraan (`data/producer/active-task.json`), arkistoon osoittavat tarkat snapshot-viitteet, promptiviitteen pakollisuus, tyhjän jonon tila ja CAS-suojattu päivitys (#343).
- **1.0.0 – 3.12.2026:** hyväksyttiin ChatGPT:n ajoitetun tehtävän rooli V2-tuottajan käynnistimenä, erotettiin käynnistysprompti olemassa olevasta yleiskäyttöisestä tuottajapromptista ja määriteltiin tehtäväpaketin, varauksen, toimituksen sekä päättymisen työpaketti.
