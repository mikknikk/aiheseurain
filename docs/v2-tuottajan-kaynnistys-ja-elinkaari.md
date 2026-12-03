**Nykyinen yksinkertaistettu toimintamalli (4.12.2026):** Aiheseurain käyttää yhtä raportintuottajaa. Tuottaja lukee aktiivisen tehtävän suoraan main-haaran manifestista, tarkistaa inboxista run_id:n duplikaatit ja toimittaa tuloksen atomisesti raportit-inbox-haaraan. Erillistä varausta, claimia, leasea tai heartbeatia ei ole. Tuottaja ei odota Actions-vastaanottoa, arkistointia tai julkaisua; inbox-push käynnistää vastaanoton itsenäisesti. Tämän päätöksen jälkeen vanhat claim-/lease-kuvaukset ovat historiallisia eivätkä kuvaa nykyistä toteutusta.

# V2-tuottajan käynnistys ja elinkaari

**Versio:** 1.0.11  
**Päiväys:** 3.12.2026  
**Tila:** hyväksytty suunnittelun lähtökohta; #337, #338 ja #340 on toteutettu ja suljettu ohjelmistorepossa; #339 on uudelleenavattu claim-asetusten konfiguroinnin ja määräajan yhteydessä tehtävän varauksen mitätöinnin viimeistelyyn; #343:n manifestiskeema ja validointi ovat kehityskoodissa, mutta instanssisiirtymä odottaa #344:ää; #344:n main-tallennus, vastaanotto, julkaisu ja terminaaliarkistointi ovat osittain tehty; #341–#342 ja koko elinkaaren integraatiotestaus ovat kesken; instanssin claim-workflowta tai ChatGPT-tuottajaa ei ole aktivoitu  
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

Uusi erillinen käynnistysprompti on luotu promptityypille startup: `aiheseurain-chatgpt-producer-startup`, versio `1.0.2`, tiedosto `prompts/startup/aiheseurain-chatgpt-producer-startup/v1.0.2.txt`. Se on rekisteröity `prompts/registry.json`-tiedostoon tilalla `planned`. Versio 1.0.2 käyttää main-haaran claim-pyyntö- ja vastaustiedostoja sekä erillistä push-triggeröityä claim-työnkulkua. Yleiskäyttöinen tuottajaprompti 2.0.7 määrittelee inbox-paketin atomisen Git Data API -commitin ja handoff-pyynnön, jossa claim-työnkulku varmentaa täsmällisen inbox-revision sekä artefaktit. Prompti ei ole käyttöönotettavissa ennen #340–#342:n handoff-, integraatio- ja palautumismekanismeja, instanssin workflow-mallin asentamista ja erillistä käyttöönottohyväksyntää.

Käynnistyspromptin tehtävä on:
1. lukea tämän promptin ja ohjelmiston versionhallintaan sidotut yleiset ohjeet;
2. lukea instanssirepon `main`-haarasta vakioitu manifesti `data/producer/active-task.json`;
3. jos manifesti osoittaa aktiiviseen tehtävään, lukea tehtäväsnapshot ja run-tietue niiden täsmällisistä main-haaran operatiivisista poluista ja revisioista;
4. lukea kaikki tehtävän revision-sidonnaiset jatko-ohjeet;
5. tarkistaa, että tehtäväsnapshot nimeää yksiselitteisen tuottajapromptin tunnisteen, version, tiedoston ja ohjelmistorevision;
6. hakea ja noudattaa juuri tätä tuottajapromptin versiota, ei liikkuvan ohjelmistorevision uusinta versiota;
7. varata tehtävä ennen varsinaisen työn aloittamista ja kirjata elinkaaritapahtumat `main`-haaran operatiiviseen tilaan sovitulla tavalla;
8. pysähtyä turvallisesti, jos tehtävä, ohje, käyttöoikeus, revisio tai elinkaaritila on epäselvä.

Käynnistysprompti on lyhyt reititys- ja ohjauskerros. Varsinaiset tutkimus-, tuotanto-, toimitus- ja laatukriteerit pysyvät repositoriossa versioituina jatko-ohjeina. Promptiin ei kopioida tehtäväkohtaisia tutkimusohjeita.

## 3. Tehtävän löytäminen ja muuttumattomat lähteet

- **Instanssin nykyinen runtime (#333):** V2-tehtävä ja run-tietue tallennetaan edelleen `raportit-arkisto`-haaraan, koska software pin on ennallaan.
- **Ohjelmistorepon kehitystoteutus (#344):** uusi tehtävä, run ja tapahtumat tallennetaan instanssin `main`-haaran erilliseen `data/producer/`-polkuavaruuteen. Vastaanotto, hyväksynnät ja julkaisut päivittävät main-runia; toimituspaketit ja julkaisuintentiot arkistoidaan erikseen. Terminaalitilassa tehtäväsnapshot, lopullinen run ja tapahtumat kopioidaan archive-first-periaatteella arkistoon ja main-kopiot poistetaan vasta varmennuksen jälkeen.
- Tuottaja ei etsi tehtävää main-haaran V1-tiedostosta data/tehtava.json, inboxistä eikä vanhoista manuaalipyyntötiedostoista.
- Tehtäväkohtaiset ohjeet, profiilit, lähteet ja tuottajaprompti luetaan täsmälleen tehtäväsnapshotin ilmoittamista revisioista. Tehtäväsnapshotin oma revision muodostetaan kaksivaiheisesti: snapshot ja valmistelutietue tallennetaan ensin CAS-commitissa, jonka SHA sidotaan `task_request.revision`-kenttään; toisessa CAS-commitissa tallennetaan run, tapahtumat ja aktiivisen tehtävän manifesti. Tuottaja voi varata tehtävän vasta jälkimmäisen vaiheen jälkeen.
- Aktiivisen tehtävän löytämiseen käytetään `main`-haaran `data/producer/active-task.json`-manifestia; tehtäväjonon yksittäiset tietueet säilyvät myös main-haarassa. Jos manifestin tila on `none`, tuottaja jää odottamaan. Jos manifesti tai sen osoittamat tietueet ovat ristiriidassa, tuottaja pysähtyy.
- Nykyinen aktiivinen jäkälätutkimuksen run on muodostettu ennen tämän käynnistyssopimuksen toteutusta. Sen snapshot on muuttumaton eikä siihen lisätä jälkikäteen puuttuvaa promptiviittausta. Sen käsittely edellyttää erikseen määriteltyä turvallista yhteensopivuusratkaisua tai uuden tehtäväpyynnön muodostamista nykyisen jonotusmallin kautta.

## 4. Varaus ja elinkaaren tilat

Tuottaja ei saa aloittaa tutkimustyötä pelkästään löydettyään tehtävän. Ensin se varaa tehtävän yksinoikeudella. Varaus on atominen ja kilpailutilanteet ratkaistaan `main`-haaran kanonisen operatiivisen tilan revision/CAS-suojauksen avulla. #339:n kehitystoteutus tallentaa claimin runiin `producer_claim`-kenttänä, lisää append-only-tapahtuman ja päivittää manifestin run-tiivisteen. Lease, heartbeat-väli ja enimmäisyritykset luetaan tehtäväsnapshotin `resolved_config.execution_policy.task`-asetuksista. Uuden V2-production-tehtävän määritys vaatii nämä kolme arvoa; skeema ja instanssivalidointi pysäyttävät puutteellisen määrityksen ennen jonotusta. Vanhojen snapshotien lukuyhteensopivuuden vuoksi snapshot-skeeman kentät pysyvät valinnaisina. Tehtävän määräajan umpeutuessa scheduler mitätöi aktiivisen claimin, asettaa producer-tilan epäonnistuneeksi ja kirjaa `producer_lease_expired`- sekä `task_expired`-tapahtumat samassa CAS-päivityksessä. Pelkkä ChatGPT-ajastuksen concurrency tai oletus siitä, ettei ajoja mene päällekkäin, ei riitä.

Elinkaari erottaa vähintään:
- tehtävän elinkaaren (pending, running, completed, failed, expired, tarvittaessa cancelled);
- tuottajan työn (not_started, running, completed, failed);
- vastaanoton ja julkaisun tilat omiksi vaiheikseen.

Tuottajan onnistunut tutkimustyö ja inboxiin toimitettu paketti eivät vielä tarkoita, että vastaanotto, arkistointi tai julkaisu olisi onnistunut. Jokainen vaihe kirjataan erikseen. Tapahtumahistoria on append-only; runin nykytila päivittyy vain sopimuksen sallimilla, atomisilla tilasiirtymillä.

Tehtävä vapautuu seuraavan tehtävän jonotukselle vasta, kun kanoninen elinkaarisääntö toteaa sen päättyneeksi. Aikakatkaisu, hylätty toimitus tai julkaisun epäonnistuminen eivät saa vahingossa vapauttaa tehtävää tai käynnistää rinnakkaista uutta tuotantotyötä.

## 5. ChatGPT-ajastetun tehtävän rooli ja rajat

ChatGPT:n ajoitettu tehtävä on tuottajan käynnistin ja suoritusympäristö. Se ei korvaa Aiheseuraimen kanonisia tietueita eikä saa toimia niiden rinnakkaisena totuuslähteenä.

- Ajoitettu tehtävä tarkistaa, onko käsiteltävää työtä; tyhjä jono on normaali no-op.
- Claim-pyyntö luodaan instanssin `main`-haaraan tiedostona `data/producer/claim-requests/{request_id}.json`. Instanssin `producer-claim.yml`-malli käynnistää ohjelmistorepon uudelleenkäytettävän työnkulun, joka käsittelee vastaamattomat pyynnöt sarjallisesti ja tallentaa vastauksen `data/producer/claim-responses/{request_id}.json`-polkuun. Malli sijaitsee `templates/instance-workflows/producer-claim.yml`; sitä ei ole vielä asennettu instanssirepoon.
- Claim-pyynnön `owner_id` on auditointitieto, ei käyttöoikeusmekanismi. Käytössä on nykyisen GitHub-yhteyden käyttöoikeus; erillistä GitHub App -identiteettiä ei tarvita.
- Ajoitetun tehtävän tarkkaa aikataulua, aikavyöhykettä, toistoväliä tai kohdekeskustelua ei päätetä tässä dokumentissa.
- Ajoitettua tehtävää ei luoda eikä sen asetuksia muuteta ennen erillistä käyttäjän nimenomaista käyttöönottohyväksyntää.
- Käynnistysprompti on versionhallittu .txt-tiedosto. Rekisterin kanoninen versio ja ChatGPT-tehtävän asetuksiin tosiasiassa kopioitu versio pidetään erillään ja täsmäytetään ennen käyttöönottoa.
- Tuottaja tarvitsee lukuoikeuden ohjelmisto- ja instanssirepositorion täsmällisiin revisioihin, kirjoitusoikeuden `raportit-inbox`-haaraan sekä rajatun, CAS-suojatun elinkaaren kirjausmekanismin `main`-haaran V2-operatiiviseen polkuavaruuteen. Tuottaja ei saa muokata tehtäväsnapshotia eikä kirjoittaa arkistohaaraan; terminaaliarkistoinnin suorittaa ohjaus-/vastaanottokerros. Käyttöoikeutta ei saa päätellä promptitekstistä.
- Jos käytettävissä oleva GitHub-yhteys ei tue turvallista claim-pyynnön luontia, claim-vastauksen lukua tai inbox-kirjoitusta, tuottaja pysähtyy. Oikeusrajaa ei kierretä kirjoittamalla suoraan mainin run-/event-tietueita tai arkistohaaraa.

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

## 9. V2-tehtävien operatiivinen säilytys ja arkistointi

Jonossa olevat ja käsittelyssä olevat V2-tehtävät säilytetään instanssirepon `main`-haarassa. Ne käyttävät V1:n `data/tehtava.json`- ja `runs/`-poluista erillistä V2-operatiivista polkuavaruutta. Jokaisella tehtävällä on muuttumaton tehtäväsnapshot sekä ajantasainen run- ja append-only-tapahtumahistoria. Jonotuksen tehtävävalinta, snapshot, run, aloitustapahtumat ja aktiivisen tehtävän manifesti päivitetään CAS-suojatusti `main`-haarassa.

`data/producer/active-task.json` on vakioitu osoitin seuraavaan tuottajalle tarjottavaan tehtävään; se ei ole jonon tietueiden ainoa säilytyspaikka. Kaikki jonossa olevat tehtävät ja niiden tila säilyvät omissa V2-operatiivisissa tietueissaan `main`-haarassa. Manifesti osoittaa aktiivisen tehtävän täsmälliseen snapshotiin ja run-tietueeseen.

Tehtävä siirretään `raportit-arkisto`-haaraan vasta, kun sen koko elinkaari on terminaalitilassa. Kehitystoteutuksen arkistointiskripti kopioi tehtäväsnapshotin, lopullisen runin ja tapahtumahistorian, lisää arkistoituun tapahtumavirtaan `run_archived`-tapahtuman ja tallentaa lähde- sekä arkistotiedostojen SHA-256-tiivisteet arkistotietueeseen. Arkistocommit varmennetaan ennen main-kopioiden poistoa. Main-haaraan jätetään arkistointikuitti ja manifesti asetetaan `none`-tilaan. Haarojen välinen siirto ei ole atominen; jokainen keskeytyskohta palautetaan idempotentisti.

**Instanssin nykyinen runtime:** #333 tallentaa V2-tehtävän, runin ja tapahtumat arkistohaaraan jo jonotuksessa, koska instanssin software pin on ennallaan. **Ohjelmistorepon #344-kehitystoteutus:** uusi tehtävä tallentuu main-haaran V2-polkuavaruuteen; vastaanotto, hyväksynnät ja julkaisut päivittävät main-runia ja manifestin tiivistettä; toimituspaketit ja julkaisuintentiot arkistoidaan erikseen. Terminaaliarkistoinnin archive-first-skripti ja orkestrointivaihe on lisätty, mutta testit ovat kesken eikä toteutusta ole kiinnitetty instanssiin. Aiemmin arkistoidut ajot säilyvät muuttumattomina; nykyistä jäkälätehtävää ei siirretä takautuvasti.

## 10. Vakioitu aktiivisen tehtävän manifesti

Käynnistysprompti lukee aina instanssirepon `main`-haarasta tiedoston `data/producer/active-task.json`. Se ei etsi aktiivista tehtävää arkiston run-historiasta eikä selaa tehtävähakemistoja manifestin ohittamiseksi.

Manifesti on muuttuva osoitin, ei tehtävän kopio. Se sisältää tilan (`active` tai `none`), tehtäväluokan ja `run_id`:n, muuttumattoman tehtäväsnapshotin tarkan main-haaran revision ja polun sekä snapshotin SHA-256-tiivisteen. Se sisältää myös main-haaran run-polun ja snapshotin ilmoittaman muuttumattoman producer-promptiviitteen. Manifestin päivitys tehdään samassa CAS-suojatussa main-commitissa kuin jonotuksen tehtävä- ja run-tilan päivitys. Tyhjä jono ilmaistaan saman tiedoston `none`-tilalla; tiedostoa ei poisteta.

Jos tehtäväsnapshotilta puuttuu producer-promptiviite, viite ei täsmää tai manifesti/run/snapshot ovat ristiriidassa, käynnistys estetään. Nykyinen jäkälätehtävä on luotu ennen promptiviitteen käyttöönottoa ja tallennettu nykyisen toteutuksen mukaisesti arkistohaaraan; sen snapshotia ei muuteta takautuvasti. Nykyinen manifesti osoittaa tähän vanhaan arkistosnapshotiin estetyssä yhteensopivuustilassa, kunnes #337 ja #344 ratkaisevat sen turvallisen käsittelyn.

## 11. Muutoshistoria

- **1.0.10 – 3.12.2026:** täsmennettiin startup-promptin kanoniseksi versioksi 1.0.2 ja yhdenmukaistettiin kuvaus sen rekisteröidyn tiedoston kanssa. Tuottajapromptien versionumerot tarkistetaan nyt myös regressiotestillä.

- **1.0.2 – 3.12.2026:** hyväksyttiin V2:n keskeneräisten tehtävien ja jonotilan säilytys instanssin `main`-haarassa sekä terminaalitilan archive-first-siirto `raportit-arkisto`-haaraan (#344). Täsmennettiin manifesti osoittamaan main-haaran V2-operatiivisiin tietueisiin. Dokumenttiin kirjattiin erikseen #333:n nykyinen arkistoon jonottava toteutus ja tavoitemallin vielä toteuttamaton tila.
- **1.0.1 – 3.12.2026:** lisättiin vakioitu aktiivisen tehtävän manifesti instanssin `main`-haaraan (`data/producer/active-task.json`), arkistoon osoittavat tarkat snapshot-viitteet, promptiviitteen pakollisuus, tyhjän jonon tila ja CAS-suojattu päivitys (#343).
- **1.0.0 – 3.12.2026:** hyväksyttiin ChatGPT:n ajoitetun tehtävän rooli V2-tuottajan käynnistimenä, erotettiin käynnistysprompti olemassa olevasta yleiskäyttöisestä tuottajapromptista ja määriteltiin tehtäväpaketin, varauksen, toimituksen sekä päättymisen työpaketti.
- **1.0.11 – 3.12.2026:** päivitettiin toteutustila ja täsmennettiin production-määrityksen pakolliset claim/lease-asetukset sekä tehtävän aikakatkaisussa tehtävä aktiivisen claimin mitätöinti. V1:n ja vanhojen V2-snapshotien yhteensopivuus säilyy.
