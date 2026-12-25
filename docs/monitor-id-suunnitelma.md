# Pysyvä monitor_id Aiheseuraimeen

## Tila ja tavoite

Tämä dokumentti toimii sekä suunnitelmana että toteutuksen seurantalistana. Toteutus on osittain valmis; alla oleva tavoite on edelleen mahdollistaa saman aiheen ja tehtävätyypin rinnakkaiset seurannat eri profiileilla ja itsenäisillä seurantajaksoilla. Esimerkiksi Euroopan ja Aasian uutisseurannat voivat molemmat käyttää uutiset-aihetta ja news-report-tehtävätyyppiä.

### Toteutuksen tilanne 25.12.2026

Valmis:
- Pysyvä `monitor_id` välitetään tehtäväjonossa, tehtävätilannekuvassa, Inboxin toimituksessa, arkistossa, RSS-julkaisussa, Valvomon tehtävälistassa ja ilmoitussäännöissä.
- Uusien tehtäväkierrosten `task_id` sisältää monitor_id:n, Suomen paikallisajan aikaleiman ja satunnaisen yksilöivän suffixin. Vanhoja tunnisteita ei muuteta.
- Tehtäväjonossa estetään useampi keskeneräinen tehtävä samalle monitor_id:lle.
- Arkistoidun julkaisun ja tehtävän monitor-identiteetti tarkistetaan; aktiivisen tehtävän Inbox-tilannekuvan monitor_id, profiilit ja period_start tarkistetaan ennen toimituksen hyväksymistä.
- Vanhan valmistumishistorian monitor_id täydennetään yhteensopivalla topic_id-task_type_id-tunnisteella silloin, kun molemmat kentät ovat käytettävissä. Epätäydellisiä tai jo yksilöityjä rivejä ei arvata uudelleen.
- Lukijassa ja Valvomossa on monitor-suodatus. Lukijan feedinavigaatio on kolmitasoinen: aiheen kaikki julkaisut, aiheen tehtävätyypit ja valitun tehtävätyypin monitorit. Monitoritaso näytetään myös silloin, kun tehtävätyypillä on vain yksi monitori. Ilmoitussäännön voi rajata monitor_id:llä.

Kesken:
- Pysyvä seurantojen määrittelyrekisteri (`tasks/monitors.json`) on alustettu nykyisistä seurannoista; tehtäväjonon eteneminen validoi aktiivisen tehtävän ja kaikki jonotehtävät rekisteriä vasten.
- Rekisterin rakenteelle, monitor_id-yksilöllisyydelle, aktiivisuudelle sekä tehtävän profiili-/aihe-/tehtävätyyppivastaavuudelle on automaattiset testit.
- Valvomon ja API:n monitor-hallinnan perustoiminnot on nyt toteutettu koodissa: seurannan luonti, näyttönimen/profiilien muokkaus, aktivointi ja deaktivointi. Fyysistä poistamista ei tueta.
- API lukee palvelimella olevan rekisterin ja tekee muutokset GitHub Contents API:n kautta `aiheseurain`-repositorion `main`-haaraan. Tämä edellyttää palvelimen `api/config.local.php`-tiedostoon rajattua fine-grained GitHub-tokenia (`Contents: read/write`). Ilman tokenia hallintanäkymä on vain luku -tilassa.
- Valvomon ajastustilan hallinta on kesken. Profiileja ei versioida: tehtävälle kopioidaan sen muodostushetkellä käytetyt profiiliviittaukset, mutta profiilien sisältöjä tai vanhoja versioita ei säilytetä erikseen. Jonon täsmäytys rekisteriin tehdään kierroksen vaihtuessa; tauotetun seurannan jatkojakso säilytetään rekisterissä.
- Näytösrekisterin 44 olemassa olevaa näytöstietuetta on kohdistettu tunnisteeseen `intialaiset-elokuvat_screening-monitor`. Näytösten `screening_id`-arvot ovat yksilöllisiä ja niiden elokuva- sekä teatteriviittaukset ovat ehjiä. Näytöksille ei lisätty keinotekoisia `task_id`-arvoja, koska alkuperäistä tehtäväkohtaista yhteyttä ei ole tallennettu.
- Valmistumishistorian 445 tietuetta ja arkiston 445 onnistuneesti valmistunutta tehtäväkansiota täsmäävät. Kaikkien tietueiden `monitor_id` vastaa valmistumishistoriaa ja seurantarekisteriä.
- Monitor-hallinnan automaattiset selain-/API-toimintatestit sekä kokonaisketjun migraatio- ja palautustestit ovat kesken.

Toteutuksen workflow-testit ajetaan jokaisen muutoksen jälkeen. Testin onnistuminen ja palvelinjulkaisun onnistuminen tarkistetaan erikseen.

## 1. Tunnisteet ja suositeltu muoto

| Kenttä | Merkitys |
|---|---|
| topic_id | Aiheen pysyvä tunniste |
| task_type_id | Tehtävätyypin tunniste |
| monitor_id | Yksittäisen seurannan pysyvä, järjestelmänlaajuisesti yksilöllinen tunniste |
| task_id | Yksittäisen tehtäväkierroksen yksilöllinen tunniste |

Suositus: ihmisen luettava, pienaakkosista, numeroista ja yhdysmerkeistä koostuva slug, esimerkiksi `uutiset-eurooppa`, `uutiset-aasia` ja `tokusatsu-arvostelu`. Käytä ASCII-merkkejä (ä → a, ö → o), ei välilyöntejä, alaviivoja tai peräkkäisiä yhdysmerkkejä. Sallitun muodon esimerkkisääntö: `^[a-z0-9]+(?:-[a-z0-9]+)*$`. Sopiva enimmäispituus esimerkiksi 80 merkkiä; päätä ja dokumentoi raja ennen toteutusta. Nimen ei tarvitse sisältää tehtävätyyppiä, jos se on muuten yksilöllinen; jos samasta aiheesta on eri tehtävätyyppejä, lisää tarvittaessa erottava osa, esim. `tokusatsu-review`. Älä käytä muuttuvaa profiilin nimeä pakollisena identiteetin osana.

Tunniste annetaan seurannan luonnissa ja säilytetään profiilin tai näyttönimen muuttuessa. Erillinen näyttönimi voidaan muuttaa vapaasti. Tunnisteita ei kierrätetä poistamisen jälkeen. Tarkista yksilöllisyys rekisterissä; ehdota tarvittaessa vapaata nimeä. UUID olisi vaihtoehto, mutta slug on helpompi lukea tiedostoissa ja käyttöliittymässä.

### task_id

Muodosta task_id monitor_id:stä ja yksilöllisestä kierrostunnisteesta, esimerkiksi `uutiset-aasia--20261225T180000+0200`. Kaksinkertainen yhdysmerkki erottaa osat yksiselitteisesti, koska monitor_id ei saa sisältää sitä. Aikaleima muodostetaan Suomen paikallisajassa aikavyöhykkeellä Europe/Helsinki, muodossa YYYYMMDDTHHMMSS±HHMM (talvella +0200, kesällä +0300). UTC-poikkeama erottaa myös kesäajan päättymisen toistuvan tunnin. Pelkkä sekuntitarkkuus ei takaa yksilöllisyyttä: varmista atominen varaus ja lisää tarvittaessa satunnainen tai kasvava suffix. Vaihtoehtoisesti käytä UUID:ta kierrososana. Valitse yksi formaatti ja yhteinen muodostusfunktio. Uudelleenyritys säilyttää saman task_id:n, uusi kierros saa uuden. Älä pura monitor_id:tä task_id:stä; välitä se aina omana kenttänään. Vanhoja task_id-arvoja ei muuteta.

## 2. Seurantarekisteri ja profiilit

- Määrittele seurannan sijainti ja tietomalli: monitor_id, topic_id, task_type_id, näyttönimi, profiiliviittaukset, aktiivisuus ja seurantakohtainen tila.
- Salli useita seurantoja samalla topic_id/task_type_id-parilla. Profiileja voi olla useita, ja sama profiili voi olla useassa seurannassa.
- Profiilien muokkaus ei muuta monitor_id:tä eikä aiempaa historiaa. Tehtävälle kopioidaan muodostushetkellä käytetty profiiliviittausten lista; profiilien sisältöjä tai versioita ei arkistoida erikseen. Vanhojen tehtävien täsmällistä profiilisisältöä ei tarvitse voida palauttaa.
- Määrittele luonti, deaktivointi, uudelleenaktivointi ja poistaminen; säilytä historia ja estä tunnisteen uudelleenkäyttö.

## 2.1 Seurantarekisterin ensimmäinen tietomalli

Rekisteri sijaitsee tiedostossa `tasks/monitors.json`. Versio 1 sisältää juuritason `schema_version`-kentän ja `monitors`-taulukon. Jokaisessa seurannassa ovat:

- `monitor_id`: muuttumaton yksilöllinen tunniste.
- `topic_id` ja `task_type_id`: tehtävän luokittelu.
- `display_name`: käyttöliittymässä näytettävä nimi.
- `profiles`: järjestyksellinen lista profiiliviittauksista.
- `active`: sallitaanko seurannasta uusia tehtäviä.

Seurantajakson `period_start` ei ole tässä rekisteriversiossa rinnakkaisena kopiona: se säilyy tehtäväjonossa ja aktiivisen tehtävän tilannekuvassa. Näin vältetään kaksi toisistaan poikkeavaa ajastustilan lähdettä. Rekisterin muutokset eivät muuta jo käynnissä olevan tehtävän profiilitilannekuvaa. Seuraavan kierroksen profiilit luetaan rekisteristä. Uudet aktiiviset seurannat lisätään jonon loppuun; epäaktiiviset poistetaan jonosta. Tauotetun seurannan jakson alku säilytetään kentässä `resume_period_start`. Uuden seurannan ensimmäinen jakso voidaan antaa kentässä `initial_period_start`. Käynnissä oleva tehtävä saa valmistua myös seurannan deaktivoinnin jälkeen. Valvomon hallintanäkymä ja API on toteutettu; kirjoitus vaatii palvelimen GitHub-tokenin, jolla API päivittää rekisterin versionhallittua lähdettä. Profiileista ylläpidetään vain nykyisiä viittauksia, ei erillistä versiohistoriaa.

Tehtäväjonon eteneminen tarkistaa, että aktiivinen tehtävä ja jonotehtävät viittaavat olemassa olevaan aktiiviseen rekisterimerkintään ja että niiden aihe, tehtävätyyppi ja profiilit vastaavat rekisteriä. Rekisteristä poistamista ei tueta: tunnisteet ovat pysyviä eikä niitä saa kierrättää. Jos kaikki seurannat ovat epäaktiivisia, jonon eteneminen pysähtyy ja nykyinen tilannekuva säilyy. Valvomon rekisterin perushallintatoiminnot ovat toteutettu, mutta ajastustilan hallinta on vielä kesken. Profiiliversiointia ei toteuteta.

## 3. Tehtäväjono ja seurantajaksot

- Tarkista tasks/task-queue.json, tasks/current-task.json, tasks/completed-tasks.json ja kaikki niitä käsittelevät skriptit.
- Muodosta seuraava tehtävä, varaa se raportintuottajalle ja käsittele valmistuminen monitor_id:n perusteella. Säilytä task_id yksittäisen suorituksen avaimena.
- Seuraavan period_start-arvon lähde on saman monitor_id:n edellisen tehtävän period_end (nykyinen varasääntö tarvittaessa säilyttäen). Älä käytä pelkkää topic_id/task_type_id-paria.
- Tarkista samanaikaiset varaukset, uudelleenyritykset, epäonnistumiset, no-report sekä päällekkäisten tehtävien esto. no-report on normaali tulos.
- Päätä, sallitaanko useita keskeneräisiä kierroksia samalle seurannalle; suositus on enintään yksi.

## 4. Raportintuottaja ja toimitusketju

- Päivitä prompts/instructions.md ja tehtävätyyppikohtaiset ohjeet.
- Välitä monitor_id tehtävädatassa, Inboxin .task.json-tiedostossa, item.xml:ssä, raportin metadatassa, valmistumismerkinnässä ja tarvittaessa .failure.json:ssa.
- Raportintuottaja kopioi tunnisteet tehtävästä sellaisinaan, ei päättele niitä otsikosta tai profiilista.
- Tarkista raportin yhdistäminen tehtävään, virhetilanteet ja toimituksen idempotenssi. Inboxin tehtävätilannekuva pysyy tehtävän lähteenä raportintuottajalle.

## 5. Päällekkäisyyksien esto

- Erota saman tehtävän tai raportin kaksoistoimitus saman havainnon uudelleenraportoinnista.
- Seurantakohtainen havaintohistoria ja deduplikointi monitor_id:n perusteella.
- Eri seurantojen sama havainto voi olla sallittu (esim. maailman ja Euroopan uutiset). Päätä erikseen mahdolliset globaalit estot.
- Tarkista erityisesti arvostelujen ja näytöshavaintojen pysyvät tunnisteet.

## 6. Julkaisut ja arkisto

- Tarkista XML-metadata, GUID:t, syötteet, feeds/index.json, arkistopolut, tiedostonimet ja URL:t.
- Säilytä vanhat GUID:t ja URL:t. Nykyinen /feeds/<topic_id>/<task_type_id>.xml voi jatkua koontisyötteenä; päätä tarvitaanko lisäksi monitorikohtaiset syötteet.
- Varmista, etteivät saman aiheen ja tehtävätyypin eri seurannat ylikirjoita toistensa julkaisuja tai arkistoa.

## 7. Valvomo

- Seurantojen luonti, näyttönimen/profiilien muokkaus, aktivointi ja deaktivointi on toteutettu Valvomossa/API:ssa. Tunniste, aihe ja tehtävätyyppi ovat luomisen jälkeen muuttumattomia; poistaminen ei ole sallittua.
- API:n kirjoitus käyttää GitHub Contents API:a ja edellyttää palvelimen `api/config.local.php`-asetuksiin rajattua `github_token`-arvoa sekä `github_repository`-asetusta.
- Ajastustilan hallinta puuttuu. Profiilien versiointia ei toteuteta; tehtävä säilyttää vain käytettyjen profiilien tunnisteet.
- Näytä seurannan nimi ja monitor_id, seurantajakso, jonot, valmistuneet ja epäonnistuneet tehtävät.
- Lisää seurannan suodatus ja varmista URL-parametrit. Nykyiset aihe- ja tehtävätyyppisuodattimet säilyvät.

## 8. Lukija

- Lue monitor_id julkaisumetadatasta ja mahdollista seurantakohtainen suodatus ja tarvittaessa näyttönimi.
- Näytä vasemmassa feedinavigaatiossa hierarkia aihe → tehtävätyyppi → monitori. Tehtävätyypin monitorit avautuvat kolmannelle tasolle myös yhden monitorin tapauksessa; valinta säilyttää topic-, type- ja monitor-parametrit URL:ssa.
- Tarkista URL-parametrit, lukutilan ja kirjanmerkkien synkronointi sekä julkaisujen pysyvät tunnisteet.
- Älä muuta vanhojen julkaisujen identiteettiä.

## 9. Ilmoitukset

- Lisää mahdollisuus rajata ilmoitussääntö monitor_id:llä; säilytä aihe- ja tehtävätyyppikohtaiset säännöt.
- Tarkista tietomalli, lähetysjono, lähetystiedot, esikatselu, Discord-viestit ja näytösvahtien havainnot.
- Estä eri seurantojen tilojen sekoittuminen; säilytä testilähetysten ja webhook-vaihdosten nykyinen toiminta.

## 10. Tietokanta ja API

- SQLite-skeema, migraatiot, indeksit, yksilöllisyysrajoitteet ja vanhojen tietojen täydennys.
- API-pyynnöt ja -vastaukset, suodatus, validointi ja dokumentaatio.
- Huomioi käytössä oleva SQLite-versio 3.7.17 ja vältä tarpeettomia kirjoituksia tai migraatioita jokaisella pyynnöllä.

## 11. Repositorioiden inventaario

Käy läpi kaikki koodi, konfiguraatiot, esimerkit, testit ja GitHub Actions -workflowt:
- aiheseurain: tehtäväjono, skriptit, ohjeet, tehtävien muodostus.
- aiheseurain-inbox: toimitus ja käsittely, tilannekuvat.
- aiheseurain-archive: arkistointi ja historia.
- aiheseurain-publications: julkaisut, syötteet ja indeksit.
- aiheseurain-ui: Lukija, Valvomo, API, tietokanta ja ilmoitukset.

Etsi kaikki topic_id-, task_type_id- ja task_id-käyttökohdat sekä niiden johdannaiset. Selvitä erityisesti kohdat, joissa topic_id/task_type_id-paria käytetään seurannan identiteettinä. Älä korvaa kaikkia tunnisteita automaattisesti: aihe- ja tehtävätyyppitason ryhmittely säilyy.

## 12. Dokumentaatio

Päivitä arkkitehtuuri, tietomallit, tunnisteiden muodostus, raportintuottajan ohjeet, tehtävätyyppiohjeet, profiilit, API, JSON/XML-esimerkit sekä käyttöönotto- ja migraatio-ohjeet. Dokumentoi myös yhteensopivuus ja virhetilanteet.

## 13. Migraatio

- Luo nykyisille seurannoille pysyvät monitor_id:t ja yksiselitteinen vastaavuustaulukko vanhoihin aihe/tehtävätyyppipareihin.
- Vanhojen tehtävien monitor-kohdistus on varmennettu: 445/445 valmistumishistorian tietuetta täsmää arkiston onnistuneesti valmistuneeseen tehtäväkansioon. Myös no-report-tehtävät huomioidaan: neljän vanhan no-report-kansion identiteetti luetaan `.publication.json`-tiedostosta, kun `metadata.json` puuttuu. Älä arvaa epäselviä tapauksia.
- Näytösrekisterin 44 historiallista tietuetta on kohdistettu nykyiseen ainoaan `screening-monitor`-seurantaan. `screening_id`-tunnisteet säilyivät muuttumattomina; puuttuvia tehtäväkohtaisia tunnisteita ei keksitty.
- Säilytä vanhat task_id:t, GUID:t, URL:t, lukutilat, kirjanmerkit ja ilmoitusten lähetystiedot.
- Huomioi käyttöönottohetkellä kesken olevat tehtävät ja yhteensopivuus vanhanmuotoisten toimitusten kanssa.
- Suunnittele varmuuskopiointi, käyttöönottojärjestys ja palautusmenettely.

## 14. Automaattiset testit

- Kaksi saman aiheen ja tehtävätyypin seurantaa eri profiileilla ja itsenäisillä jaksoilla.
- Profiilin muutos ilman identiteetin tai historian vaihtumista.
- Tunnisteiden muodon ja yksilöllisyyden tarkistus, myös samanaikainen luonti.
- Uudelleenyritys samalla task_id:llä ja uusi kierros uudella task_id:llä.
- no-report, epäonnistunut toimitus ja kaksoistoimitus.
- Seurannan deaktivointi ja uudelleenaktivointi.
- Vanhanmallinen tehtävä siirtymävaiheessa.
- Seurantakohtaiset ilmoitukset, syötteet ja lukutilat.

## 15. Toteutusjärjestys

1. Päätä tietomalli ja tunnisteiden muodot.
2. Inventoi tunnisteiden käyttökohdat kaikissa repositorioissa.
3. Suunnittele migraatio ja taaksepäinyhteensopivuus.
4. Muuta tehtäväjono ja tehtävien muodostus.
5. Päivitä raportintuottajan ohjeet ja toimitusketju.
6. Päivitä julkaiseminen ja arkistointi.
7. Päivitä Valvomo, Lukija ja ilmoitukset.
8. Aja automaattiset testit ja kokonaisketjun testaus.

Tämä dokumentti on suunnitelma. Toteutus tehdään erikseen inventaarion ja päätösten perusteella.

## 16. Palautuspiste ennen monitor_id-muutosta

Seuraavat main-haarojen commit-SHA:t on tarkistettu 25.12.2026 ennen toteutusmuutoksia. Ne ovat palautuspiste, eivät takuu siitä, että kaikki workflowt tai palvelinympäristö ovat toimivia. Päärepositorion SHA sisältää tämän suunnitelmadokumentin mutta ei monitor_id-toteutusta.

| Repositorio | Commit SHA |
|---|---|
| aiheseurain | `3e3a7c5f09d0aecb13eec9d03b734e14c3e5439c` |
| aiheseurain-inbox | `4d48fad042dc79ef9734e92bc71c2a47e0872bea` |
| aiheseurain-archive | `57491547bf43bfb1e0d9b6b6e5b9494cca1efe2f` |
| aiheseurain-publications | `eb08de89631a184d8f4814b157b1f6e22a8f8905` |
| aiheseurain-ui | `70c01139d272a864699e15d983eb1fcd04d2b63a` |

### Palautuksen huomioita

- Ota ennen toteutusta erillinen varmuuskopio palvelimen SQLite-tietokannasta ja tarvittavista paikallisista asetuksista; Git-commitit eivät sisällä niitä.
- Pysäytä tai hallitse samanaikaiset automaatiot palautuksen ajaksi ja huomioi palautuspisteen jälkeen syntyneet raportit, tehtävät ja ilmoitukset.
- Palauta repositoriot yhteensopivaan kokonaisuuteen mieluiten palautuscommiteilla; älä ylikirjoita myöhempiä muutoksia sokkona.
- Tarkista tietokantamigraatioiden palautettavuus sekä palvelimen julkaisu ja workflowt erikseen.

## 17. Toteutuksen käytännöt

- Uusien task_id-arvojen muoto on `<monitor_id>--YYYYMMDDTHHMMSS±HHMM-<8 satunnaista heksamerkkiä>`. Aika on Europe/Helsinki. Vanhoja tunnisteita ei muuteta.
- Nykyisten seurantojen oletustunniste on `<topic_id>-<task_type_id>`. Uudet rinnakkaiset seurannat tarvitsevat omat, yksilölliset monitor_id-arvonsa.
- RSS-julkaisun seuranta merkitään category-elementtiin, jonka domain on monitor. Koontisyötteen osoite ja GUID säilyvät ennallaan.
- Vanha aktiivinen tehtävä voi olla jo toimituksessa: puuttuva monitor_id tulkitaan yhteensopivuussyistä aiheen ja tehtävätyypin yhdistelmäksi. Vanhoja toimituksia ei nimetä uudelleen.
- Käyttöönoton jälkeen tarkista erityisesti Valvomon seurantasuodatus, ilmoitussäännöt ja historiallisten julkaisujen kohdistus. Näiden käyttöliittymä- ja tietokantamuutokset on tehtävä erikseen, jos niitä ei vielä ole toteutettu.

## 18. Nykyisten tunnisteiden uudelleennimeäminen

Nykyisten seurantojen monitor_id on `<topic_id>_<task_type_id>[_<profile_id>...]`. Profiilit liitetään listan järjestyksessä alaviivoilla; tyhjä lista ei lisää loppualaviivaa. Profiilien myöhemmät muutokset eivät muuta pysyvää tunnistetta. Vanhoja task_id-arvoja ei muuteta. Historiallisten tietojen puuttuvat profiilit eivät osoita varmasti alkuperäistä profiilia; nykyisen yksikäsitteisen aihe–tehtävätyyppi-parin perusteella täydennetty tunniste on yhteensopivuuskohdistus. Vanhanmuotoiset tunnisteet hyväksytään kesken olevan toimituksen vertailussa.

| Vanha | Uusi |
|---|---|
| `striimauskulttuuri-news-report` | `striimauskulttuuri_news-report_striimaajat-ja-aiheet` |
| `euroviisut-news-report` | `euroviisut_news-report` |
| `tokusatsu-review` | `tokusatsu_review` |
| `taylor-swift-news-report` | `taylor-swift_news-report` |
| `gurmeet-ram-rahim-news-report` | `gurmeet-ram-rahim_news-report` |
| `avaruus-news-report` | `avaruus_news-report` |
| `tolkien-news-report` | `tolkien_news-report` |
| `ohjelmoitava-elektroniikka-practical-guide` | `ohjelmoitava-elektroniikka_practical-guide` |
| `muumit-news-report` | `muumit_news-report` |
| `intialaiset-elokuvat-news-report` | `intialaiset-elokuvat_news-report_intialaiset-elokuvantekijat` |
| `intialaiset-elokuvat-screening-monitor` | `intialaiset-elokuvat_screening-monitor` |
| `wakaliwood-news-report` | `wakaliwood_news-report` |
| `muumit-event-monitor` | `muumit_event-monitor` |
| `shakkidraamat-news-report` | `shakkidraamat_news-report` |
| `uutiset-news-report` | `uutiset_news-report` |
| `tokusatsu-news-report` | `tokusatsu_news-report` |


### Historiallisen migraation auditointi (25.12.2026)

- `tasks/completed-tasks.json` sisältää 445 tietuetta, joista jokaisella on `monitor_id` ja tunniste vastaa rekisterin aihetta ja tehtävätyyppiä.
- `data/intialaiset-elokuvat/screenings.json` sisältää 44 näytöstä; jokaiselle on asetettu `intialaiset-elokuvat_screening-monitor`. Näytösten 44 `screening_id`-arvoa ovat yksilöllisiä, ja kaikki `film_id`- sekä `venue_id`-viittaukset ovat olemassa.
- Koko arkiston automaattinen migraatioauditointi onnistui 25.12.2026 (GitHub Actions run 51847318163, commit `0f9ccb2ac94aeedf7a8b548121d5fc55ef475d05`). Tulokset: 16 seurantaa, 445 valmistumishistorian tietuetta, 445 onnistuneesti valmistunutta arkistokansiota, 442 `metadata.json`-tiedostoa, 149 no-report-merkintää, yksi erillinen epäonnistunut tehtäväkansio, 44 näytöstä ja 16 monitorikohtaista RSS-syötettä; virheitä 0.
- Auditointi käsittelee no-report-merkinnän onnistuneena tehtävän lopputilana eikä vaadi siltä `metadata.json`-tiedostoa, jos `.publication.json` sisältää tehtävän tunnisteet. Erillinen `task-failed`-kansio tarkistetaan `.failure.json`-tiedoston perusteella eikä sitä lasketa valmistumishistoriaan. Kyseinen virheellinen toimitus dokumentoi inboxin task_id-ristiriidan (`...07-00-12` vs. odotettu `...07-00-14`); oikea odotettu tehtävä löytyy valmistumishistoriasta.
- Tarkistusskripti: `tests/validate_monitor_migration.py`; automaattinen workflow: `.github/workflows/monitor-migration-audit.yml`. Workflow käynnistyy myös olennaisten tiedostojen muutoksista ja sen voi ajaa käsin.
