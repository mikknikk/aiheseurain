**Nykyinen yksinkertaistettu toimintamalli (4.12.2026):** Aiheseurain käyttää yhtä raportintuottajaa. Tuottaja lukee aktiivisen tehtävän suoraan main-haaran manifestista, tarkistaa inboxista run_id:n duplikaatit ja toimittaa tuloksen atomisesti raportit-inbox-haaraan. Erillistä varausta, claimia, leasea tai heartbeatia ei ole. Tuottaja ei odota Actions-vastaanottoa, arkistointia tai julkaisua; inbox-push käynnistää vastaanoton itsenäisesti. Tämän päätöksen jälkeen vanhat claim-/lease-kuvaukset ovat historiallisia eivätkä kuvaa nykyistä toteutusta.

# V2-tuottajan käynnistys ja elinkaari

**Versio:** 1.1.0  
**Päiväys:** 4.12.2026  
**Tila:** yhden raportintuottajan yksinkertaistettu malli hyväksytty; ohjelmistoreposta on poistettu claim/lease/heartbeat-työnkulku, skeemat ja testit; tuottajapromptit 2.0.9 ja 1.1.1 on rekisteröity; instanssin ohjelmistokiinnityksen validointi ja koko elinkaaren integraatiotestaus ovat vielä kesken; ChatGPT:n ajoitettua tehtävää ei ole luotu tai aktivoitu  
**Rajaus:** V2-tuottajan käynnistys ChatGPT:n myöhemmin luotavasta ajoitetusta tehtävästä

## 1. Tavoite

Tavoitteena on saada yksi V2-tehtävä ChatGPT-tuottajan käsiteltäväksi mahdollisimman vähällä koordinoinnilla: tehtävän löytäminen, tutkimus-/tuotantotyö, atominen toimitus inboxiin sekä vastaanottajan erillinen käsittely, arkistointi ja julkaisu. Tuottajan työ päättyy varmennettuun inbox-toimitukseen; se ei odota jatkokäsittelyä.

**Tuottaja käynnistyy ChatGPT:n ajoitettuna tehtävänä.** Sitä ajoitettua tehtävää ei ole vielä luotu. Tämä työpaketti suunnittelee ja versioi sille käynnistyspromptin, mutta ei luo ajoitettua tehtävää eikä muuta minkään olemassa olevan tehtävän aikataulua, aikavyöhykettä, asetuksia tai kohdekeskustelua.

## 2. Kaksi eri promptia

Aiheseuraimessa on jo yleiskäyttöinen tuottajaprompti:

- prompt_id: aiheseurain-general-producer, versio 2.0.5
- tiedosto: prompts/producer/aiheseurain-general-producer/v2.0.5.txt
- vastuu: suorittaa tehtäväpyynnön mukainen tutkimus tai tuotantotyö, muodostaa toimituspaketti ja toimittaa se vain raportit-inbox-haaraan.

Tämä ei yksinään ole ChatGPT:n ajoitettuun tehtävään kopioitava käynnistysprompti. Se ei määritä turvallisesti, miten ajoitettu tehtävä löytää aktiivisen runin, varaa sen tai valitsee tehtävän käyttämän tuottajapromptin.

Käynnistysprompti on `aiheseurain-chatgpt-producer-startup`, versio `1.1.1`, tiedostossa `prompts/startup/aiheseurain-chatgpt-producer-startup/v1.1.1.txt`. Se on rekisteröity tilalla `planned`. Yleiskäyttöinen tuottajaprompti 2.0.9 ohjaa tutkimustyön ja toimituksen. Kumpikaan prompti ei käytä claim-, lease-, heartbeat- tai handoff-pyyntöjä. Ajoitettua tehtävää ei luoda ilman erillistä käyttöönottohyväksyntää.

Käynnistyspromptin tehtävä on:
1. lukea tämän promptin ja ohjelmiston versionhallintaan sidotut yleiset ohjeet;
2. lukea instanssirepon `main`-haarasta vakioitu manifesti `data/producer/active-task.json`;
3. jos manifesti osoittaa aktiiviseen tehtävään, lukea tehtäväsnapshot ja run-tietue niiden täsmällisistä main-haaran operatiivisista poluista ja revisioista;
4. lukea kaikki tehtävän revision-sidonnaiset jatko-ohjeet;
5. tarkistaa, että tehtäväsnapshot nimeää yksiselitteisen tuottajapromptin tunnisteen, version, tiedoston ja ohjelmistorevision;
6. hakea ja noudattaa juuri tätä tuottajapromptin versiota, ei liikkuvan ohjelmistorevision uusinta versiota;
7. tarkistaa inboxista, ettei samaa `run_id`-toimitusta ole jo tehty;
8. tehdä tutkimus ja toimittaa valmis paketti yhtenä atomisena commitina `raportit-inbox`-haaraan;
9. lopettaa heti, kun inbox-commit on varmennettu, odottamatta Actions-vastaanottoa, arkistointia tai julkaisua.

Käynnistysprompti on lyhyt reititys- ja ohjauskerros. Varsinaiset tutkimus-, tuotanto-, toimitus- ja laatukriteerit pysyvät repositoriossa versioituina jatko-ohjeina. Promptiin ei kopioida tehtäväkohtaisia tutkimusohjeita.

## 3. Tehtävän löytäminen ja muuttumattomat lähteet

- **Instanssin nykyinen runtime (#333):** V2-tehtävä ja run-tietue tallennetaan edelleen `raportit-arkisto`-haaraan, koska software pin on ennallaan.
- **Ohjelmistorepon kehitystoteutus (#344):** uusi tehtävä, run ja tapahtumat tallennetaan instanssin `main`-haaran erilliseen `data/producer/`-polkuavaruuteen. Vastaanotto, hyväksynnät ja julkaisut päivittävät main-runia; toimituspaketit ja julkaisuintentiot arkistoidaan erikseen. Terminaalitilassa tehtäväsnapshot, lopullinen run ja tapahtumat kopioidaan archive-first-periaatteella arkistoon ja main-kopiot poistetaan vasta varmennuksen jälkeen.
- Tuottaja ei etsi tehtävää main-haaran V1-tiedostosta data/tehtava.json, inboxistä eikä vanhoista manuaalipyyntötiedostoista.
- Tehtäväkohtaiset ohjeet, profiilit, lähteet ja tuottajaprompti luetaan täsmälleen tehtäväsnapshotin ilmoittamista revisioista. Tehtäväsnapshotin oma revision muodostetaan kaksivaiheisesti: snapshot ja valmistelutietue tallennetaan ensin CAS-commitissa, jonka SHA sidotaan `task_request.revision`-kenttään; toisessa CAS-commitissa tallennetaan run, tapahtumat ja aktiivisen tehtävän manifesti. Tuottaja voi varata tehtävän vasta jälkimmäisen vaiheen jälkeen.
- Aktiivisen tehtävän löytämiseen käytetään `main`-haaran `data/producer/active-task.json`-manifestia. Jos manifestin tila on `none`, tuottaja päättää ajon no-op-suorituksena. Jos readiness ei ole `ready`, tuottaja ilmoittaa esteen ja lopettaa; se ei odota manifestin muuttumista. Tehtäväsnapshot ja run luetaan manifestin omista repository-, branch-, path- ja revision-viitteistä, eikä niiden oleteta olevan samassa haarassa.
- Nykyinen aktiivinen jäkälätutkimuksen run on muodostettu ennen tämän käynnistyssopimuksen toteutusta. Sen snapshot on muuttumaton eikä siihen lisätä jälkikäteen puuttuvaa promptiviittausta. Sen käsittely edellyttää erikseen määriteltyä turvallista yhteensopivuusratkaisua tai uuden tehtäväpyynnön muodostamista nykyisen jonotusmallin kautta.

## 4. Yhden tuottajan käsittelymalli

Aiheseuraimessa on tässä vaiheessa yksi raportintuottaja. Tehtävää ei varata erikseen, eikä tuottajalle ylläpidetä claim-, lease-, heartbeat-, lukitus- tai omistajuustilaa. Näitä tarvittaisiin vasta, jos järjestelmään lisättäisiin useita rinnakkaisia tuottajia tai todellinen kilpailutilanne.

Jonotuskerros huolehtii siitä, että aktiivisena on enintään yksi käsiteltävä tehtävä. Tuottaja lukee aktiivisen tehtävän manifestista ja sen osoittamista muuttumattomista tietueista. Se ei kirjoita tehtävän, runin tai tapahtumahistorian tilaa `main`- tai arkistohaaraan.

Tuottajan idempotenssi varmistetaan tarkistamalla ennen tutkimusta, löytyykö sama `run_id` jo `raportit-inbox`-haarasta. Jos toimitus löytyy, tuottaja päättää ajon tekemättä tutkimusta uudelleen. Jos toimitusta ei löydy, tuottaja tekee työn ja kirjoittaa toimitusmetatiedon sekä artefaktit yhtenä atomisena inbox-commitina.

Tehtävän määräaika ja jonon vapautuminen kuuluvat Aiheseuraimen ohjaus- ja vastaanottokerrokselle, eivät tuottajan varausmekanismille. Määräajan umpeutuminen sulkee tehtävän normaalina ajon elinkaaritapahtumana; se ei mitätöi tuottajan leasea eikä vaadi heartbeat-tietoja.

Tuottajan onnistunut inbox-toimitus ei tarkoita, että vastaanotto, arkistointi tai julkaisu olisi onnistunut. Nämä ovat vastaanottajan vastuulla olevia erillisiä vaiheita. Tuottaja ei odota niiden tuloksia.
## 5. ChatGPT-ajastetun tehtävän rooli ja rajat

ChatGPT:n ajoitettu tehtävä käynnistää ainoan raportintuottajan. Sen tehtävä on lukea aktiivinen työ, tehdä tutkimus ja toimittaa tulos. Se ei koordinoi muita tuottajia eikä osallistu Aiheseuraimen sisäiseen tilanhallintaan.

- Ajoitettu tehtävä tarkistaa manifestin. Tyhjä jono on normaali no-op; estynyt tai ristiriitainen tehtävä ilmoitetaan ja ajo päätetään.
- Tuottaja lukee tehtäväsnapshotin, run-tietueen, ohjeet, syötteet ja tuottajapromptin täsmälleen manifestin ja tehtäväpyynnön ilmoittamista revisioista.
- Tuottaja tarkistaa `raportit-inbox`-haarasta saman `run_id`:n duplikaatin ennen tutkimustyötä.
- Tuottaja kirjoittaa vain `raportit-inbox`-haaraan. Se ei kirjoita `main`- tai `raportit-arkisto`-haaraan.
- Inbox-haaran push käynnistää vastaanottotyönkulun itsenäisesti. Tuottaja ei käynnistä sitä erikseen eikä odota sen valmistumista.
- Jos GitHub-yhteys ei tue turvallista inbox-toimitusta, tuottaja pysähtyy ja ilmoittaa esteen. Se ei korvaa puuttuvaa oikeutta lisätyillä Actions-kutsuilla tai kirjoittamalla toisiin haaroihin.
- Ajoitetun tehtävän tarkkaa aikataulua, aikavyöhykettä, toistoväliä tai kohdekeskustelua ei päätetä tässä dokumentissa.
- Ajoitettua tehtävää ei luoda eikä sen asetuksia muuteta ennen erillistä käyttäjän nimenomaista käyttöönottohyväksyntää.
- Käynnistysprompti on versionhallittu .txt-tiedosto. Rekisterin kanoninen versio ja ChatGPT-tehtävän asetuksiin tosiasiassa kopioitu versio pidetään erillään ja täsmäytetään ennen käyttöönottoa.
## 6. Työpaketin toteutusjärjestys

1. **Tehtäväpaketin ja promptiviitteen sopimus:** määritellään, miten uusi tehtäväsnapshot yksilöi käynnistyspromptin ja varsinaisen tuottajapromptin sekä miten revisiot sidotaan.
2. **ChatGPT-käynnistysprompti:** lisätään uusi startup-prompti, rekisteritietue ja tarkka nouto-/reititysohje. Prompti lukee jatko-ohjeet repositoriosta eikä sisällä tehtäväkohtaisia ohjeita.
3. **Inbox-toimitus:** varmennetaan atominen toimitus ja saman `run_id`:n duplikaattien käsittely.
4. **Vastaanoton ja julkaisun elinkaari:** pidetään tuottajan toimitus, vastaanottajan hyväksyntä/hylkäys, arkistointi ja julkaisu erillisinä vaiheina.
5. **Kokonaisketjun pilotti ja dokumentointi:** testataan yksi tehtävä manifestin luvusta inbox-toimitukseen ja vastaanoton itsenäiseen käynnistymiseen. Tuottajan suoritus päättyy inbox-commitin jälkeen.

Jokaisen toteutustiketin yhteydessä tehdään ja dokumentoidaan sen muutoksen testit. Kokonaisketjun päästä päähän -testi ja palautumistestit kuuluvat viimeiseen työpaketin vaiheeseen.

## 7. Rajaukset

- Ei luoda vielä ChatGPT:n ajoitettua tehtävää.
- Ei muuteta olemassa olevien ajoitettujen tehtävien aikatauluja, aikavyöhykkeitä, asetuksia tai kohdekeskusteluja.
- Ei muuteta ulkoista Linux-cronia, V2-orkestrointia tai V1:n ajastusta.
- Ei luoda tai aktivoida ChatGPT:n ajoitettua tehtävää ennen erillistä käyttöönottohyväksyntää.
- Ei muuteta nykyistä aktiivista tai arkistoitua tehtäväsnapshotia jälkikäteen.
- Ei aloiteta vaiheen 12 älykästä ylläpitoa (#334) ennen kuin tuottajan elinkaari on todennettu.
- Ei toteuteta Valvomon, Etusivun tai Lukijan käyttöliittymiä tässä työpaketissa.

## 8. Hyväksymiskriteerit

- ChatGPT:n käynnistysprompti on versionhallittu, rekisteröity ja lukee tehtävän jatko-ohjeet täsmällisistä repositoriorevisioista.
- Uusi tehtäväsnapshot sitoo käytettävän tuottajapromptin yksiselitteisesti ja muuttumattomasti.
- Järjestelmässä on yksi raportintuottaja eikä tuottajalle toteuteta varausmekanismia.
- Tuottajan onnistuminen, toimituksen vastaanotto, hyväksyntä, arkistointi ja julkaisu näkyvät erillisinä kanonisina tiloina ja tapahtumina.
- Saman `run_id`:n inbox-duplikaatti ohitetaan, ja tuottaja päättää työn varmennetun inbox-commitin jälkeen odottamatta vastaanottoa tai julkaisua.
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

Jos tehtäväsnapshotilta puuttuu producer-promptiviite, viite ei täsmää tai manifesti/run/snapshot ovat ristiriidassa, käynnistys estetään. Nykyinen jäkälätehtävä on luotu ennen promptiviitteen käyttöönottoa ja tallennettu nykyisen toteutuksen mukaisesti arkistohaaraan; sen snapshotia ei muuteta takautuvasti. Nykyinen manifesti osoittaa tähän vanhaan arkistosnapshotiin estetyssä yhteensopivuustilassa. Tuottaja ei odota yhteensopivuuden korjaantumista, vaan päättää kyseisen ajon ja ilmoittaa esteen.

## 11. Muutoshistoria

- **1.0.10 – 3.12.2026:** täsmennettiin startup-promptin kanoniseksi versioksi 1.0.2 ja yhdenmukaistettiin kuvaus sen rekisteröidyn tiedoston kanssa. Tuottajapromptien versionumerot tarkistetaan nyt myös regressiotestillä.

- **1.0.2 – 3.12.2026:** hyväksyttiin V2:n keskeneräisten tehtävien ja jonotilan säilytys instanssin `main`-haarassa sekä terminaalitilan archive-first-siirto `raportit-arkisto`-haaraan (#344). Täsmennettiin manifesti osoittamaan main-haaran V2-operatiivisiin tietueisiin. Dokumenttiin kirjattiin erikseen #333:n nykyinen arkistoon jonottava toteutus ja tavoitemallin vielä toteuttamaton tila.
- **1.0.1 – 3.12.2026:** lisättiin vakioitu aktiivisen tehtävän manifesti instanssin `main`-haaraan (`data/producer/active-task.json`), arkistoon osoittavat tarkat snapshot-viitteet, promptiviitteen pakollisuus, tyhjän jonon tila ja CAS-suojattu päivitys (#343).
- **1.0.0 – 3.12.2026:** hyväksyttiin ChatGPT:n ajoitetun tehtävän rooli V2-tuottajan käynnistimenä, erotettiin käynnistysprompti olemassa olevasta yleiskäyttöisestä tuottajapromptista ja määriteltiin tehtäväpaketin, varauksen, toimituksen sekä päättymisen työpaketti.
- **1.1.0 – 4.12.2026:** poistettiin yhden tuottajan tarpeisiin kuulumattomat claim-, lease-, heartbeat- ja handoff-mekanismit. Tuottaja lukee tehtävän manifestista, tarkistaa inbox-duplikaatin, toimittaa atomisesti ja lopettaa odottamatta vastaanottoa tai julkaisua. Snapshotin ja runin haaraviitteet ratkaistaan erikseen.
