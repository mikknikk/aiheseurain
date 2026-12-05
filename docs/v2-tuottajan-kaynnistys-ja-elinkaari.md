**Nykyinen käynnistysmalli (5.12.2026):** ChatGPT:n ajoitettuun tehtävään kopioidaan pysyvä käynnistin `prompts/startup/aiheseurain-chatgpt-producer-startup.txt`. Se hakee jokaisella ajolla ohjelmistorepon `main`-haarasta ajantasaisen `current.txt`-toimintakäsikirjan. Ohjeiden muuttuminen ei edellytä ajoitetun tehtävän promptin muuttamista. Käsikirja määrittää aktiivisen tehtävän haun, tuottajapromptin lukemisen, duplikaattitarkistuksen ja atomisen inbox-toimituksen. Tuottaja ei varaa tehtävää eikä odota vastaanottoa, arkistointia tai julkaisua.

# V2-tuottajan käynnistys ja elinkaari

**Versio:** 1.4.0  
**Päiväys:** 5.12.2026  
**Tila:** yhden raportintuottajan malli hyväksytty; claim/lease/heartbeat-mekanismit on poistettu; yleiskäyttöinen tuottajaprompti on yksi muokattava `prompts/producer/current.txt`-tiedosto; pysyvä käynnistin ja muuttuva käynnistysohjekäsikirja on lisätty; ChatGPT:n ajoitettua tehtävää ei ole luotu tai aktivoitu  
**Rajaus:** V2-tuottajan käynnistys ChatGPT:n myöhemmin luotavasta ajoitetusta tehtävästä

## 1. Tavoite

Tavoitteena on saada yksi V2-tehtävä ChatGPT-tuottajan käsiteltäväksi mahdollisimman vähällä koordinoinnilla: tehtävän löytäminen, tutkimus-/tuotantotyö, atominen toimitus inboxiin sekä vastaanottajan erillinen käsittely, arkistointi ja julkaisu. Tuottajan työ päättyy varmennettuun inbox-toimitukseen; se ei odota jatkokäsittelyä.

**Tuottaja käynnistyy ChatGPT:n ajoitettuna tehtävänä.** Sitä ajoitettua tehtävää ei ole vielä luotu. Pysyvä käynnistin ja repositoriosta haettava ajantasainen käynnistysohjekäsikirja on määritelty, mutta ajoitettua tehtävää ei luoda eikä minkään olemassa olevan tehtävän aikataulua, aikavyöhykettä, asetuksia tai kohdekeskustelua muuteta.

## 2. Pysyvä käynnistin ja muuttuvat ohjeet

Aiheseuraimessa on kaksi eri tasoa:

- **Pysyvä ChatGPT-käynnistin:** `prompts/startup/aiheseurain-chatgpt-producer-startup.txt`. Tämä teksti kopioidaan myöhemmin ajoitetun tehtävän promptiksi. Se ei sisällä tehtävänhakua tai toimitusta koskevia toimintayksityiskohtia, vaan hakee aina alla olevan ajantasaisen käsikirjan.
- **Ajantasainen käynnistysohjekäsikirja:** `prompts/startup/aiheseurain-chatgpt-producer-startup/current.txt`. Tämä on ohjelmistorepositoriossa ylläpidettävä toimintamalli, jota voidaan muuttaa ilman ajoitetun tehtävän promptin muuttamista. Käytetty käsikirja yksilöityy sen Git-revisiolla.

Pysyvä käynnistin hakee käsikirjan ohjelmistorepositorion `main`-haarasta jokaisella käynnistyskerralla. Jos tiedostoa ei voi lukea tai ohjeet ovat puutteelliset tai ristiriitaiset, tuottaja pysähtyy. Käynnistin ei sisällä omaa versionumeroa eikä sitä päivitetä tavallisten toimintamallimuutosten yhteydessä.

Yleiskäyttöinen tuottajaprompti on tiedostossa `prompts/producer/current.txt`. Tuottaja lukee sen ohjelmistorepositorion `main`-haarasta jokaisella ajolla. Tehtäväpyyntöön ei tallenneta promptin versiota, polkua, revisiota tai tiivistettä. Promptin muutokset säilyvät tavallisessa Git-historiassa.

Ajoitettua ChatGPT-tehtävää ei ole luotu. Pysyvän käynnistimen kopioiminen ajoitetun tehtävän asetuksiin edellyttää erillistä käyttäjän hyväksyntää. Tämä dokumentti tai promptitiedostojen päivitys ei muuta ajoitusta, aikavyöhykettä, muita asetuksia tai kohdekeskustelua.

## 3. Tehtävän löytäminen ja muuttumattomat lähteet

V2-tuottajan aktiivinen tehtävä on suoraan instanssirepon main-haaran tiedostossa data/producer/tehtava.json. Tiedosto sisältää koko tehtäväpyynnön, ei osoitinta toiseen tehtävätiedostoon. Jos tiedostoa ei ole, aktiivista V2-tehtävää ei ole.

Jonottavat tehtäväehdokkaat ovat data/producer/tehtavajono/-hakemiston erillisissä JSON-tiedostoissa. Tiedostonimi muodostetaan candidate_id-arvon SHA-256-tiivisteestä. Ehdokas sisältää tehtäväluokan, erääntymisajan, kelpoisuustilan ja tehtävän muodostamiseen tarvittavan payloadin. Jonotarkistus päivittää ehdokkaat uudelleen nykyisten määritysten ja triggerien perusteella; vanhentuneet, virheelliset tai jo kulutetut ehdokkaat poistuvat jonosta.

Aktiivisen tehtävän run-tietue on data/producer/runs/{run_id}/run.json ja tapahtumahistoria data/producer/runs/{run_id}/events.jsonl. Run-tietueen task_request.path on aina data/producer/tehtava.json. Sen task_request.revision yksilöi Git-commitin, jossa kyseisen tehtävän muuttumaton sisältö tallennettiin. instance_revision on tästä erillinen määritys- ja ohjerevisio.

Tuottaja lukee aktiivisen tehtävän ja run-tietueen, tarkistaa niiden run_id-tunnisteiden ja viitteiden vastaavuuden ja hakee tarvittaessa tehtävän muuttumattoman sisällön täsmällisestä task_request.revision-revisiosta. Tuottaja lukee yleisen tuottajapromptin ohjelmistorepon `main`-haarasta. Tehtäväkohtaiset ohjeet ja syötteet haetaan tehtäväpyynnön omista repository-, path- ja revision-viitteistä. Se ei etsi tehtävää V1:n data/tehtava.json-tiedostosta, inboxistä tai manuaalipyyntötiedostoista.

Kaikki tehtäväluokat käyttävät samaa V2-polkuavaruutta: aktiivinen tehtävä on data/producer/tehtava.json ja run-/tapahtumatiedot ovat data/producer/runs/-hakemistossa.

## 4. Yhden tuottajan käsittelymalli

Aiheseuraimessa on tässä vaiheessa yksi raportintuottaja. Tehtävää ei varata erikseen, eikä tuottajalle ylläpidetä claim-, lease-, heartbeat-, lukitus- tai omistajuustilaa.

Jonotuskerros huolehtii siitä, että aktiivisena on enintään yksi V2-tehtävä. Ehdokasvalinta käyttää nykyisiä reiluus-, erääntymis-, määräaika- ja triggerisääntöjä. Kun ehdokas valitaan, se poistetaan jonokansiosta ja tehtävä kirjoitetaan vakionimiseen tehtava.json-tiedostoon.

Tehtävän muodostaminen tehdään kahdessa CAS-suojatussa vaiheessa, koska runin on viitattava tehtävän sisältävään täsmälliseen commit-revisioon:

1. Ensimmäinen commit tallentaa tehtava.json-tiedoston, jonokansion muutokset ja valmistelun staging-tietueen.
2. Toinen vaihe viimeistelee run.json- ja events.jsonl-tiedostot, asettaa runin task_request.revision-viitteen ensimmäisen commitin SHA:han ja poistaa staging-tietueen.

Aktiivista tehtävää ei tarjota tuottajalle ennen kuin molemmat vaiheet ovat onnistuneet. Keskeytynyt valmistelu viimeistellään seuraavan jonotarkistuksen alussa.

Tuottajan idempotenssi varmistetaan tarkistamalla ennen tutkimusta, löytyykö sama run_id jo inbox-haarasta. Jos toimitus löytyy, tuottaja päättää ajon tekemättä tutkimusta uudelleen. Muussa tapauksessa se tekee tehtävän mukaisen työn ja muodostaa yhden JSON-siirtokääreen, joka sisältää toimitusmetadatan sekä kaikki artefaktit base64-koodattuina. Kääre kirjoitetaan polkuun `deliveries/{delivery_id}/delivery.json` yhdellä GitHub Contents API -tiedostonluontitoiminnolla. Tämä muodostaa yhden commitin eikä edellytä inbox-haaran nykyisen puun SHA:ta tai Git Data API:n puu-/commit-ketjua. Vastaanotin tarkistaa kääreen ja purkaa sen nykyiseksi sisäiseksi toimituspaketiksi ennen tavallista validointia ja arkistointia. Tuottaja ei muuta tehtava.json-tiedostoa, run-tietuetta tai tapahtumahistoriaa.

## 5. ChatGPT-ajastetun tehtävän rooli ja rajat

Tuottaja käynnistyy myöhemmin ChatGPT:n ajoitettuna tehtävänä. Ajoitettua tehtävää ei ole vielä luotu.

Ajoitettuun tehtävään kopioidaan kerran pysyvä käynnistin prompts/startup/aiheseurain-chatgpt-producer-startup.txt. Se hakee jokaisella käynnistyskerralla ohjelmistorepon main-haarasta ajantasaisen toimintakäsikirjan prompts/startup/aiheseurain-chatgpt-producer-startup/current.txt. Käynnistintä ei tarvitse päivittää, kun tehtäväpolku, jonotusmalli tai muut toimintatapaohjeet muuttuvat.

Yleiskäyttöinen tuottajaprompti on yksi muokattava tiedosto `prompts/producer/current.txt`, joka luetaan ohjelmistorepositorion `main`-haarasta. Tehtäväpyyntöön ei tallenneta promptiversiota eikä promptiviitettä.

Ajoitetun tehtävän aikataulua, toistoväliä, aikavyöhykettä, muita asetuksia tai kohdekeskustelua ei muuteta tämän työn yhteydessä. Käynnistimen käyttöönotto ja ajoitetun tehtävän luominen edellyttävät erillistä käyttäjän hyväksyntää.

## 6. Toteutusjärjestys

Tämän muutoksen ohjelmistototeutus sisältää:

1. aktiivisen tehtävän vakionimisen tiedoston ja jonoehdokkaiden pysyvän hakemiston;
2. jonoehdokkaiden skeeman, tiedostonimien vakauden ja ehdokkaiden päivityksen;
3. tehtävän muodostamisen ja run-/event-tietueiden kaksivaiheisen CAS-tallennuksen;
4. tuottajan, vastaanottajan, julkaisukerroksen ja terminaaliarkistoinnin päivittämisen uuteen tehtäväpolkuun;
5. skeema-, yksikkö-, sopimus- ja arkistointitestien päivittämisen;
6. dokumentaation ja instanssin työnkulkujen päivittämisen.

Instanssin aktiivinen tehtävä migroidaan muuttamatta sen tehtäväsisältöä. Migraatiossa tehtävä kopioidaan vakionimiseen tiedostoon, runin task_request.path ja task_request.revision päivitetään uutta tiedostopaikkaa vastaaviksi, ja vanha manifesti sekä run-kohtainen main-snapshot poistetaan. Tehtävän instance_revision, ohjeviitteet, promptiviite, triggeri ja tehtäväkohtaiset asetukset säilyvät muuttumattomina.

## 7. Rajaukset

- V1:n data/tehtava.json-tiedostoa tai V1:n run-historiaa ei muuteta V2:n tehtäväjonon vuoksi.
- V2:n aktiivinen tehtävä on ainoa data/producer/tehtava.json-tiedosto. Main-haaraan ei muodosteta aktiivisesta tehtävästä run-kohtaista tasks/{run_id}/task.json-kopiota.
- Arkisto sisältää terminaalitilan jälkeen muuttumattoman run-kohtaisen tehtäväkopion polussa tasks/{run_id}/task.json.
- data/producer/tehtavajono/ sisältää vain odottavia ehdokkaita, ei tehtävän run- tai tapahtumatietoja.
- Tuottaja ei kirjoita main- tai arkisto-haaraan eikä käynnistä vastaanottoa tai julkaisua.
- Uusi varsinainen tehtävän suoritus saa uuden run_id-tunnisteen. Tuottajan tutkimustyötä ei käynnistetä uudelleen teknisen vastaanoton retry-mekanismin avulla.

## 8. Hyväksymiskriteerit

- Aktiivisen tehtävän sisältö löytyy yhdestä vakionimisestä data/producer/tehtava.json-tiedostosta.
- Tyhjä jono ilmaistaan sillä, ettei aktiivista tehtävätiedostoa ole; virheellistä tai puuttuvaa tiedostoa ei tulkita virhetilanteessa tyhjäksi jonoksi.
- Jonottavat ehdokkaat ovat erillisiä, skeeman mukaisia JSON-tiedostoja data/producer/tehtavajono/-hakemistossa.
- Valittu ehdokas poistuu jonosta, ja valinnan jälkeen tehtävä, run ja tapahtumat vastaavat toisiaan.
- Tuottajan tehtäväversio voidaan hakea täsmällisestä task_request.revision-revisiosta myös sen jälkeen, kun vakioniminen tiedosto on myöhemmin korvattu uudella tehtävällä.
- Vastaanotto ja julkaisu pystyvät lukemaan aktiivisen tehtävän sekä arkistoidun tehtäväkopion oikeista paikoista.
- Terminaaliarkistointi ei poista aktiivista tehtävää ennen arkistokopion ja tiivisteiden varmennusta.
- V1:n tehtävä- ja ajopolut säilyvät ennallaan.

## 9. V2-tehtävien operatiivinen säilytys ja arkistointi

Jonossa olevat ja käsittelyssä olevat V2-tehtävät säilytetään instanssirepon main-haarassa. Aktiivinen tehtävä on data/producer/tehtava.json; jonottavat ehdokkaat ovat data/producer/tehtavajono/-hakemistossa. Run- ja tapahtumatiedot ovat data/producer/runs/{run_id}/-hakemistossa. Erillistä active-task.json-manifestia tai main-haaran run-kohtaista tehtäväsnapshot-hakemistoa ei ole.

Tehtävän sisältävä commit yksilöidään run-tietueen task_request.revision-kentässä. Aktiivisen tiedoston nimi voi pysyä samana tehtävästä toiseen, mutta Git-revision kautta jokaisen tehtävän sisältö on muuttumaton ja palautettavissa.

Tehtävä siirretään arkisto-haaraan vasta, kun sen koko elinkaari on terminaalitilassa. Arkistointiskripti kopioi tehtävän polkuun tasks/{run_id}/task.json, lopullisen runin ja tapahtumahistorian, lisää arkistoituun tapahtumavirtaan run_archived-tapahtuman ja tallentaa lähde- sekä arkistotiedostojen SHA-256-tiivisteet arkistotietueeseen. Arkistocommit varmennetaan ennen main-haaran tehtava.json- ja run-kopioiden poistoa. Main-haaraan jätetään arkistointikuitti. Keskeytykset palautetaan idempotentisti.

## 10. Vakioitu tehtävä- ja jonorakenne

| Polku | Sisältö ja vastuu |
|---|---|
| data/producer/tehtava.json | Ainoa aktiivinen V2-tehtäväpyyntö |
| data/producer/tehtavajono/{candidate_sha256}.json | Yksi odottava, kelpoisuustarkistettu tehtäväehdokas |
| data/producer/runs/{run_id}/run.json | Muuttuva ajotietue |
| data/producer/runs/{run_id}/events.jsonl | Append-only-tapahtumahistoria |
| data/producer/.queue-staging/{run_id}.json | Väliaikainen valmistelutietue vain kaksivaiheisen CAS-kirjoituksen aikana |
| data/producer/archive-receipts/{run_id}.json | Varmennettu arkistointikuitti |
| arkisto:tasks/{run_id}/task.json | Terminaalitilaan siirretty muuttumaton tehtäväkopio |
| arkisto:runs/{run_id}/run.json | Terminaalinen ajotietue |
| arkisto:runs/{run_id}/events.jsonl | Terminaalinen tapahtumahistoria |

Jonoehdokkaan tiedostonimi on SHA-256-tiiviste sen candidate_id-arvosta, joten tunnisteen erikoismerkit eivät vaikuta tiedostopolkuun. Jonotarkistus muodostaa ehdokastiedostot uudelleen nykyisten määritysten perusteella; se ei käytä vanhentuneita ehdokkaita vain siksi, että ne ovat jääneet tiedostojärjestelmään.

## 11. Muutoshistoria

- **1.4.0 – 5.12.2026:** muutettiin inbox-toimitus yhdeksi JSON-siirtokääretiedostoksi. Tuottaja luo tiedoston Contents API:lla ilman nykyisen Git-puun SHA:ta; vastaanotin purkaa ja validoi sisällön ennen nykyistä käsittelyä.

- **1.3.0 – 4.12.2026:** korvattiin aktiivisen tehtävän manifesti ja run-kohtainen main-snapshot yhdellä data/producer/tehtava.json-tiedostolla. Lisättiin data/producer/tehtavajono/-ehdokasjono. Tuottajan, vastaanottajan, julkaisun ja terminaaliarkistoinnin tehtäväviitteet muutettiin uuteen malliin; V1:n tehtäväpolut säilyivät ennallaan.


- **1.0.10 – 3.12.2026:** täsmennettiin startup-promptin kanoniseksi versioksi 1.0.2 ja yhdenmukaistettiin kuvaus sen rekisteröidyn tiedoston kanssa. Tuottajapromptien versionumerot tarkistetaan nyt myös regressiotestillä.

- **1.0.2 – 3.12.2026:** hyväksyttiin V2:n keskeneräisten tehtävien ja jonotilan säilytys instanssin `main`-haarassa sekä terminaalitilan archive-first-siirto `arkisto`-haaraan (#344). Täsmennettiin manifesti osoittamaan main-haaran V2-operatiivisiin tietueisiin. Dokumenttiin kirjattiin erikseen #333:n nykyinen arkistoon jonottava toteutus ja tavoitemallin vielä toteuttamaton tila.
- **1.0.1 – 3.12.2026:** lisättiin vakioitu aktiivisen tehtävän manifesti instanssin `main`-haaraan (`data/producer/active-task.json`), arkistoon osoittavat tarkat snapshot-viitteet, promptiviitteen pakollisuus, tyhjän jonon tila ja CAS-suojattu päivitys (#343).
- **1.0.0 – 3.12.2026:** hyväksyttiin ChatGPT:n ajoitetun tehtävän rooli V2-tuottajan käynnistimenä, erotettiin käynnistysprompti olemassa olevasta yleiskäyttöisestä tuottajapromptista ja määriteltiin tehtäväpaketin, varauksen, toimituksen sekä päättymisen työpaketti.
- **1.1.0 – 4.12.2026:** poistettiin yhden tuottajan tarpeisiin kuulumattomat claim-, lease-, heartbeat- ja handoff-mekanismit. Tuottaja lukee tehtävän manifestista, tarkistaa inbox-duplikaatin, toimittaa atomisesti ja lopettaa odottamatta vastaanottoa tai julkaisua. Snapshotin ja runin haaraviitteet ratkaistaan erikseen.
