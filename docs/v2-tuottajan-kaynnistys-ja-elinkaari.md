**Nykyinen käynnistysmalli (4.12.2026):** ChatGPT:n ajoitettuun tehtävään kopioidaan pysyvä käynnistin `prompts/startup/aiheseurain-chatgpt-producer-startup.txt`. Se hakee jokaisella ajolla ohjelmistorepon `main`-haarasta ajantasaisen `current.txt`-toimintakäsikirjan. Ohjeiden muuttuminen ei edellytä ajoitetun tehtävän promptin muuttamista. Käsikirja määrittää aktiivisen tehtävän haun, tuottajapromptin lukemisen, duplikaattitarkistuksen ja atomisen inbox-toimituksen. Tuottaja ei varaa tehtävää eikä odota vastaanottoa, arkistointia tai julkaisua.

# V2-tuottajan käynnistys ja elinkaari

**Versio:** 1.2.0  
**Päiväys:** 4.12.2026  
**Tila:** yhden raportintuottajan malli hyväksytty; claim/lease/heartbeat-mekanismit on poistettu; yleiskäyttöinen tuottajaprompti 2.1.2 on rekisteröity; pysyvä käynnistin ja muuttuva käynnistysohjekäsikirja on lisätty; ChatGPT:n ajoitettua tehtävää ei ole luotu tai aktivoitu  
**Rajaus:** V2-tuottajan käynnistys ChatGPT:n myöhemmin luotavasta ajoitetusta tehtävästä

## 1. Tavoite

Tavoitteena on saada yksi V2-tehtävä ChatGPT-tuottajan käsiteltäväksi mahdollisimman vähällä koordinoinnilla: tehtävän löytäminen, tutkimus-/tuotantotyö, atominen toimitus inboxiin sekä vastaanottajan erillinen käsittely, arkistointi ja julkaisu. Tuottajan työ päättyy varmennettuun inbox-toimitukseen; se ei odota jatkokäsittelyä.

**Tuottaja käynnistyy ChatGPT:n ajoitettuna tehtävänä.** Sitä ajoitettua tehtävää ei ole vielä luotu. Pysyvä käynnistin ja repositoriosta haettava ajantasainen käynnistysohjekäsikirja on määritelty, mutta ajoitettua tehtävää ei luoda eikä minkään olemassa olevan tehtävän aikataulua, aikavyöhykettä, asetuksia tai kohdekeskustelua muuteta.

## 2. Pysyvä käynnistin ja muuttuvat ohjeet

Aiheseuraimessa on kaksi eri tasoa:

- **Pysyvä ChatGPT-käynnistin:** `prompts/startup/aiheseurain-chatgpt-producer-startup.txt`. Tämä teksti kopioidaan myöhemmin ajoitetun tehtävän promptiksi. Se ei sisällä tehtävänhakua tai toimitusta koskevia toimintayksityiskohtia, vaan hakee aina alla olevan ajantasaisen käsikirjan.
- **Ajantasainen käynnistysohjekäsikirja:** `prompts/startup/aiheseurain-chatgpt-producer-startup/current.txt`. Tämä on ohjelmistorepositoriossa ylläpidettävä toimintamalli, jota voidaan muuttaa ilman ajoitetun tehtävän promptin muuttamista. Käytetty käsikirja yksilöityy sen Git-revisiolla.

Pysyvä käynnistin hakee käsikirjan ohjelmistorepositorion `main`-haarasta jokaisella käynnistyskerralla. Jos tiedostoa ei voi lukea tai ohjeet ovat puutteelliset tai ristiriitaiset, tuottaja pysähtyy. Käynnistin ei sisällä omaa versionumeroa eikä sitä päivitetä tavallisten toimintamallimuutosten yhteydessä.

Yleiskäyttöinen tuottajaprompti on `aiheseurain-general-producer`, kanoninen versio 2.1.2 tiedostossa `prompts/producer/aiheseurain-general-producer/v2.1.2.txt`. Tehtäväpyyntö sitoo käytettävän tuottajapromptin täsmälliseen ohjelmistorevisioon. Jo muodostetun tehtäväpyynnön promptiviitettä ei vaihdeta lennossa.

Ajoitettua ChatGPT-tehtävää ei ole luotu. Pysyvän käynnistimen kopioiminen ajoitetun tehtävän asetuksiin edellyttää erillistä käyttäjän hyväksyntää. Tämä dokumentti tai promptitiedostojen päivitys ei muuta ajoitusta, aikavyöhykettä, muita asetuksia tai kohdekeskustelua.

## 3. Tehtävän löytäminen ja muuttumattomat lähteet

- **Instanssin nykyinen runtime (#333):** V2-tehtävä ja run-tietue tallennetaan edelleen `arkisto`-haaraan, koska software pin on ennallaan.
- **Ohjelmistorepon kehitystoteutus (#344):** uusi tehtävä, run ja tapahtumat tallennetaan instanssin `main`-haaran erilliseen `data/producer/`-polkuavaruuteen. Vastaanotto, hyväksynnät ja julkaisut päivittävät main-runia; toimituspaketit ja julkaisuintentiot arkistoidaan erikseen. Terminaalitilassa tehtäväsnapshot, lopullinen run ja tapahtumat kopioidaan archive-first-periaatteella arkistoon ja main-kopiot poistetaan vasta varmennuksen jälkeen.
- Tuottaja ei etsi tehtävää main-haaran V1-tiedostosta data/tehtava.json, inboxistä eikä vanhoista manuaalipyyntötiedostoista.
- Tehtäväkohtaiset ohjeet, profiilit, lähteet ja tuottajaprompti luetaan täsmälleen tehtäväsnapshotin ilmoittamista revisioista. Tehtäväsnapshotin revision yksilöi muuttumattoman snapshotin. Run-tietue on muuttuva operatiivinen tila, jonka sisältö tarkistetaan manifestin ilmoittamaa SHA-256-tiivistettä vasten; run-tietueen viitettä tai sisältötiivistettä ei sekoiteta snapshotin revisioon. Snapshot ja run voivat sijaita eri haaroissa.
- Nykyisessä käynnistyskäsikirjassa aktiivinen tehtävä haetaan `main`-haaran `data/producer/active-task.json`-manifestista. Jos manifestin tila on `none`, tuottaja päättää ajon no-op-suorituksena. Jos readiness ei ole `ready`, tuottaja ilmoittaa esteen ja lopettaa; se ei odota manifestin muuttumista. Käynnistyskäsikirjaa voidaan myöhemmin päivittää, jos tehtävän aktiivisen määrityksen tiedostopolku muuttuu; pysyvää käynnistintä ei tarvitse muuttaa.
- Nykyinen aktiivinen jäkälätutkimuksen run on muodostettu ennen tämän käynnistyssopimuksen toteutusta. Sen snapshot on muuttumaton eikä siihen lisätä jälkikäteen puuttuvaa promptiviittausta. Sen käsittely edellyttää erikseen määriteltyä turvallista yhteensopivuusratkaisua tai uuden tehtäväpyynnön muodostamista nykyisen jonotusmallin kautta.

## 4. Yhden tuottajan käsittelymalli

Aiheseuraimessa on tässä vaiheessa yksi raportintuottaja. Tehtävää ei varata erikseen, eikä tuottajalle ylläpidetä claim-, lease-, heartbeat-, lukitus- tai omistajuustilaa. Näitä tarvittaisiin vasta, jos järjestelmään lisättäisiin useita rinnakkaisia tuottajia tai todellinen kilpailutilanne.

Jonotuskerros huolehtii siitä, että aktiivisena on enintään yksi käsiteltävä tehtävä. Tuottaja lukee aktiivisen tehtävän manifestista ja sen osoittamista muuttumattomista tietueista. Se ei kirjoita tehtävän, runin tai tapahtumahistorian tilaa `main`- tai arkistohaaraan.

Tuottajan idempotenssi varmistetaan tarkistamalla ennen tutkimusta, löytyykö sama `run_id` jo `inbox`-haarasta. Jos toimitus löytyy, tuottaja päättää ajon tekemättä tutkimusta uudelleen. Jos toimitusta ei löydy, tuottaja tekee työn ja kirjoittaa toimitusmetatiedon sekä artefaktit yhtenä atomisena inbox-commitina.

Tehtävän määräaika ja jonon vapautuminen kuuluvat Aiheseuraimen ohjaus- ja vastaanottokerrokselle, eivät tuottajan varausmekanismille. Määräajan umpeutuminen sulkee tehtävän normaalina ajon elinkaaritapahtumana; se ei mitätöi tuottajan leasea eikä vaadi heartbeat-tietoja.

Tuottajan onnistunut inbox-toimitus ei tarkoita, että vastaanotto, arkistointi tai julkaisu olisi onnistunut. Nämä ovat vastaanottajan vastuulla olevia erillisiä vaiheita. Tuottaja ei odota niiden tuloksia.
## 5. ChatGPT-ajastetun tehtävän rooli ja rajat

ChatGPT:n ajoitettu tehtävä käynnistää ainoan raportintuottajan. Sen tehtävä on lukea aktiivinen työ, tehdä tutkimus ja toimittaa tulos. Se ei koordinoi muita tuottajia eikä osallistu Aiheseuraimen sisäiseen tilanhallintaan.

- Ajantasainen käynnistysohjekäsikirja tarkistaa manifestin. Tyhjä jono on normaali no-op; estynyt tai ristiriitainen tehtävä ilmoitetaan ja ajo päätetään.
- Tuottaja lukee tehtäväsnapshotin, run-tietueen, ohjeet, syötteet ja tuottajapromptin täsmälleen manifestin ja tehtäväpyynnön ilmoittamista revisioista.
- Tuottaja tarkistaa `inbox`-haarasta saman `run_id`:n duplikaatin ennen tutkimustyötä.
- Tuottaja kirjoittaa vain `inbox`-haaraan. Se ei kirjoita `main`- tai `arkisto`-haaraan.
- Inbox-haaran pushin ei oleteta käynnistävän vastaanottoa. Vastaanotto käynnistetään erillisellä, inbox-haarasta riippumattomalla ajastus- tai orkestrointimekanismilla. Tuottaja ei käynnistä sitä erikseen eikä odota sen valmistumista.
- Jos GitHub-yhteys ei tue turvallista inbox-toimitusta, tuottaja pysähtyy ja ilmoittaa esteen. Se ei korvaa puuttuvaa oikeutta lisätyillä Actions-kutsuilla tai kirjoittamalla toisiin haaroihin.
- Ajoitetun tehtävän tarkkaa aikataulua, aikavyöhykettä, toistoväliä tai kohdekeskustelua ei päätetä tässä dokumentissa.
- Ajoitettua tehtävää ei luoda eikä sen asetuksia muuteta ennen erillistä käyttäjän nimenomaista käyttöönottohyväksyntää.
- Pysyvä käynnistin on erillinen .txt-tiedosto. Se hakee ajantasaisen `current.txt`-käsikirjan jokaisella ajolla; käsikirjan päivitys ei vaadi ChatGPT-tehtävän asetusten muuttamista.
## 6. Työpaketin toteutusjärjestys

1. **Tehtäväpaketin ja promptiviitteen sopimus:** määritellään, miten uusi tehtäväsnapshot yksilöi käynnistyspromptin ja varsinaisen tuottajapromptin sekä miten revisiot sidotaan.
2. **ChatGPT-käynnistys:** pysyvä käynnistin ja sen hakema ajantasainen `current.txt`-käsikirja ovat lisätty. Varmennetaan niiden nouto, sisältö ja yhteensopivuus; käsikirjan jatkopäivitykset eivät vaadi ajoitetun tehtävän promptin muuttamista.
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

- ChatGPT:n ajoitettuun tehtävään kopioitava pysyvä käynnistin hakee jokaisella ajolla ajantasaisen käynnistysohjekäsikirjan vakaasta tiedostopolusta. Ohjeiden muutokset eivät vaadi ajoitetun tehtävän promptin päivittämistä.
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

Tehtävä siirretään `arkisto`-haaraan vasta, kun sen koko elinkaari on terminaalitilassa. Kehitystoteutuksen arkistointiskripti kopioi tehtäväsnapshotin, lopullisen runin ja tapahtumahistorian, lisää arkistoituun tapahtumavirtaan `run_archived`-tapahtuman ja tallentaa lähde- sekä arkistotiedostojen SHA-256-tiivisteet arkistotietueeseen. Arkistocommit varmennetaan ennen main-kopioiden poistoa. Main-haaraan jätetään arkistointikuitti ja manifesti asetetaan `none`-tilaan. Haarojen välinen siirto ei ole atominen; jokainen keskeytyskohta palautetaan idempotentisti.

**Instanssin nykyinen runtime:** #333 tallentaa V2-tehtävän, runin ja tapahtumat arkistohaaraan jo jonotuksessa, koska instanssin software pin on ennallaan. **Ohjelmistorepon #344-kehitystoteutus:** uusi tehtävä tallentuu main-haaran V2-polkuavaruuteen; vastaanotto, hyväksynnät ja julkaisut päivittävät main-runia ja manifestin tiivistettä; toimituspaketit ja julkaisuintentiot arkistoidaan erikseen. Terminaaliarkistoinnin archive-first-skripti ja orkestrointivaihe on lisätty, mutta testit ovat kesken eikä toteutusta ole kiinnitetty instanssiin. Aiemmin arkistoidut ajot säilyvät muuttumattomina; nykyistä jäkälätehtävää ei siirretä takautuvasti.

## 10. Vakioitu aktiivisen tehtävän manifesti

Käynnistysprompti lukee aina instanssirepon `main`-haarasta tiedoston `data/producer/active-task.json`. Se ei etsi aktiivista tehtävää arkiston run-historiasta eikä selaa tehtävähakemistoja manifestin ohittamiseksi.

Manifesti on muuttuva osoitin, ei tehtävän kopio. Se sisältää tilan (`active` tai `none`), tehtäväluokan ja `run_id`:n, muuttumattoman tehtäväsnapshotin tarkan main-haaran revision ja polun sekä snapshotin SHA-256-tiivisteen. Se sisältää myös main-haaran run-polun ja snapshotin ilmoittaman muuttumattoman producer-promptiviitteen. Manifestin päivitys tehdään samassa CAS-suojatussa main-commitissa kuin jonotuksen tehtävä- ja run-tilan päivitys. Tyhjä jono ilmaistaan saman tiedoston `none`-tilalla; tiedostoa ei poisteta.

Jos tehtäväsnapshotilta puuttuu producer-promptiviite, viite ei täsmää tai manifesti/run/snapshot ovat ristiriidassa, käynnistys estetään. Nykyinen jäkälätehtävä on luotu ennen promptiviitteen käyttöönottoa ja tallennettu nykyisen toteutuksen mukaisesti arkistohaaraan; sen snapshotia ei muuteta takautuvasti. Nykyinen manifesti osoittaa tähän vanhaan arkistosnapshotiin estetyssä yhteensopivuustilassa. Tuottaja ei odota yhteensopivuuden korjaantumista, vaan päättää kyseisen ajon ja ilmoittaa esteen.

## 11. Muutoshistoria

- **1.0.10 – 3.12.2026:** täsmennettiin startup-promptin kanoniseksi versioksi 1.0.2 ja yhdenmukaistettiin kuvaus sen rekisteröidyn tiedoston kanssa. Tuottajapromptien versionumerot tarkistetaan nyt myös regressiotestillä.

- **1.0.2 – 3.12.2026:** hyväksyttiin V2:n keskeneräisten tehtävien ja jonotilan säilytys instanssin `main`-haarassa sekä terminaalitilan archive-first-siirto `arkisto`-haaraan (#344). Täsmennettiin manifesti osoittamaan main-haaran V2-operatiivisiin tietueisiin. Dokumenttiin kirjattiin erikseen #333:n nykyinen arkistoon jonottava toteutus ja tavoitemallin vielä toteuttamaton tila.
- **1.0.1 – 3.12.2026:** lisättiin vakioitu aktiivisen tehtävän manifesti instanssin `main`-haaraan (`data/producer/active-task.json`), arkistoon osoittavat tarkat snapshot-viitteet, promptiviitteen pakollisuus, tyhjän jonon tila ja CAS-suojattu päivitys (#343).
- **1.0.0 – 3.12.2026:** hyväksyttiin ChatGPT:n ajoitetun tehtävän rooli V2-tuottajan käynnistimenä, erotettiin käynnistysprompti olemassa olevasta yleiskäyttöisestä tuottajapromptista ja määriteltiin tehtäväpaketin, varauksen, toimituksen sekä päättymisen työpaketti.
- **1.1.0 – 4.12.2026:** poistettiin yhden tuottajan tarpeisiin kuulumattomat claim-, lease-, heartbeat- ja handoff-mekanismit. Tuottaja lukee tehtävän manifestista, tarkistaa inbox-duplikaatin, toimittaa atomisesti ja lopettaa odottamatta vastaanottoa tai julkaisua. Snapshotin ja runin haaraviitteet ratkaistaan erikseen.
