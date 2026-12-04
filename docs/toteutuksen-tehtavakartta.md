# Aiheseuraimen koko toteutuksen tehtäväkartta

**Versio:** 0.1.131  
**Päiväys:** 4.12.2026

**Uusi päätös:** V2 on Aiheseuraimen ainoa toimintamalli. V1:n rinnakkaiset sopimukset, jonotus, validointi, työnkulut ja toteutus poistetaan vaiheistetusti. Migraation tavoitetila ja hyväksymiskriteerit ovat dokumentissa [V2-only-migraatio](v2-only-migraatio.md).

**Uusin tunnistekäytäntö:** pysyvien production- ja maintenance-määritysten tunnisteet ovat ihmisluettavia slugeja; tapahtuma- ja suoritustunnisteet säilyvät UUIDv4-muodossa. Toteutus #335 on valmis ja testattu; production- ja maintenance-määritykset käyttävät ihmisluettavia slugeja, tapahtuma- ja suoritustunnisteet säilyvät UUIDv4-muodossa.  
**Tila:** vaiheet 2–11 on toteutettu ja testattu soveltuvin osin; vaihe 11:n yleinen julkaisukerros, HTML-/RSS-adapterit, Pages-orkestrointi ja aito V2-julkaisu ovat valmiit; V2-production-tehtävien manuaalinen, ajastettu ja tapahtumaperusteinen jonotus on toteutettu (#333); A16:n skannerit ja julkaisuketjun tietoturvaportti (#330–#332) sekä tunnisteiden yksinkertaistus (#335) on toteutettu; vaiheessa 12 pysyvä ChatGPT-käynnistin ja ajantasaiset `current.txt`-ohjeet on määritelty; yleinen tuottajaprompti on yksi muokattava tiedosto ilman promptirekisteriä tai tehtäväkohtaista versiokiinnitystä; V2:n aktiivinen tehtävä on nyt suoraan data/producer/tehtava.json-tiedostossa ja odottavat ehdokkaat data/producer/tehtavajono/-hakemistossa, erillinen aktiivisen tehtävän manifesti ja main-haaran run-kohtaiset tehtäväsnapshotit on poistettu; vastaanotto, julkaisu, run-tilan päivitys ja terminaaliarkistointi on mukautettu uuteen tehtäväpolkuun; ohjelmistorepon E2E- ja sopimustestit ovat läpäisseet; instanssin ohjelmistokiinnitys on poistettu ja työnkulut käyttävät ohjelmistorepon `main`-haaraa; tehtävä- ja ajotietojen todelliset ohjelmistorevisiot kirjataan automaattisesti; ChatGPT:n ajoitettua tehtävää ei ole luotu; V1:n poistaminen on hyväksytty; sen rinnakkaista ylläpitoa tai käyttöönottovalmiutta ei enää tavoitella.
**Cron-orkestroinnin päivitys 2.12.2026:** palvelimen cron lähettää jatkossa vain yhden käynnistyspyynnön instanssin `orchestrate-v2.yml`-työnkululle. Ohjelmistorepon uudelleenkäytettävä orkestroija suorittaa jonotuksen, V2-inbox-vastaanoton ja Pages-julkaisun järjestyksessä; myöhempi vaihe käynnistyy vain edellisen onnistuttua. Kaikki kuusi instanssin käynnistävää työnkulkua ovat keskitetyn ohjelmistorevisiovalidoinnin ja päivitystyökalun piirissä. Palvelimen nykyinen cron-väli, ympäristötiedosto ja V1-ajastus säilyvät. Aiempi Pages-ajo [46972962418](https://github.com/mikknikk/aiheseuranta/actions/runs/46972962418) ja orkestrointiajo [46985578310](https://github.com/mikknikk/aiheseuranta/actions/runs/46985578310) epäonnistuivat ennen julkaisun A16-vaiheita virheeseen `artifact_schema_missing_or_invalid`. Virheen syy oli, että julkaisuvalmistelu vaati skeeman myös julkaisemattomalta JSON-tausta-aineistolta. Korjaus tehtiin ohjelmiston revisiossa `3d1615c`; kaikkien artefaktien eheystarkistukset säilyvät ja skeemavalidointi kohdistuu julkaisupyynnön valitsemiin JSON-artefakteihin. Korjauksen jälkeinen aito Pages-julkaisu on vielä ajettava ja varmennettava. Orkestrointi ei vielä suorita V2-tuottajaa automaattisesti.
**Ajastusten yhtenäistäminen 2.12.2026:** tarkistus vahvisti, ettei instanssin tai ohjelmiston Aiheseurain-ajoketjussa ole aktiivista GitHub Actions `schedule`-triggeriä. Jonotustyönkulun validointi muutettiin hylkäämään sellainen myös jatkossa; kaikki tehtävien ja ylläpitotoimien `scheduled`-käynnistykset kulkevat ulkoisen cronin käynnistämän orkestroijan jonotarkistuksen kautta. Dependabotin viikoittainen riippuvuuspäivitysten tarkistus jää erilliseksi ohjelmiston ylläpitotoiminnoksi.
**Orkestroinnin nimen täsmennys 3.12.2026:** instanssin ulkoisen cronin käynnistämän workflow'n näkyväksi nimeksi asetettiin `Aiheseurain V2 orchestration`. Tiedosto `orchestrate-v2.yml`, ulkoisen skriptin nykyinen rajapinta ja sisäisten vaiheiden nimet säilyvät ennallaan. Palvelimen skriptiä tai cron-asetuksia ei muutettu.
**Julkaisuketjun ja HTML-polkujen korjaus 3.12.2026:** Pages-julkaisun tuloksen kirjaaja käynnistettiin Actionsissa tiedostopolulla, jolloin ohjelmistorepon juurihakemisto ei ollut Pythonin moduulihakupolussa. `record_pages_result.py` lisää nyt oman repositorionsa juuren `sys.path`-polkuun ennen sisäisten `scripts`-moduulien tuontia; regressiotesti suorittaa skriptin `--help`-tilassa kokonaan erillisestä työhakemistosta ilman `PYTHONPATH`-asetusta. HTML-julkaisujen uudet hakemistot nimetään otsikosta muodostetulla ASCII-slugilla, artefaktin luontipäivällä ja publication_id:n kahdeksalla ensimmäisellä merkillä. Täysi UUID säilyy arkistossa ja sivun metatiedoissa; sama publication_id tuottaa aina saman polun. Ennen nimeämismuutosta luodun julkaisuintention alkuperäinen UUID-polku säilytetään uudelleenyrityksissä, jotta jo `main`-haaraan kirjoitettua jäkäläraporttia ei siirretä. Ohjelmiston revisiossa `2e6990517e5b145fb01e72b2c44f931c0795b18f` kaikki 420 testiä ja instanssin esimerkkivalidointi onnistuivat [CI-ajossa](https://github.com/mikknikk/aiheseurain/actions/runs/47042223044). Instanssin kaikki kuusi kutsuvaa työnkulkua ja `config/software.json` kiinnitettiin tähän revisioon; instanssin käynnistysvalidointi onnistui [ajossa](https://github.com/mikknikk/aiheseuranta/actions/runs/47042753949). A16-auditointi onnistui [ajossa](https://github.com/mikknikk/aiheseuranta/actions/runs/47042753946); ensimmäisen aidon julkaisun julkinen Pages-varmennus odottaa seuraavaa normaalia cron-orkestrointia. 5.30 UTC:n orkestrointi läpäisi jonotuksen, vastaanoton, julkaisun A16-portin ja main-commitin kirjaamisen, mutta Pages-sivuston rakentaja pysähtyi omaan puuttuvaan Python-moduulipolkuun. `build_pages.py` korjattiin samalla `sys.path`-käynnistysmallilla ja sille lisättiin erillisestä työhakemistosta käynnistettävä regressiotesti. Ohjelmistorevision `3f46dcaa3010ce5941f291eb7ca919747c9053c8` kaikki 421 testiä läpäisivät [CI-ajossa](https://github.com/mikknikk/aiheseurain/actions/runs/47043355994), ja instanssin käynnistysvalidointi onnistui [ajossa](https://github.com/mikknikk/aiheseuranta/actions/runs/47043916881). Kaikki kuusi instanssin kutsuvaa työnkulkua ja `config/software.json` on päivitetty tähän revisioon. Uuden revision A16-auditointi onnistui [ajossa](https://github.com/mikknikk/aiheseuranta/actions/runs/47043916856); seuraava normaali cron-ajo testaa Pages-rakennuksen ja julkisen varmennuksen.
**Pysyvän tutkimusidentiteetin toteutus 3.12.2026:** toimitusskeema 2.2.0 vaatii julkaisupyynnöltä `publication_id`-tunnisteen. HTML-julkaisussa se johdetaan tutkimuksen nimestä ASCII-slugiksi ilman päivämäärää tai ajo-/toimitustunnistetta; sama nimi saman aiheen ja tehtävätyypin sisällä käyttää samaa polkua myöhemmissä ajoissa. HTML-adapteri sallii uuden ajon laajentaa olemassa olevaa sivua; se tarkistaa otsikon ja estää eri nimien slug-törmäykset; saman ajon retry on edelleen sisältötiivisteellä suojattu. Ohjelmiston 436 yksikkö- ja sopimustestiä sekä skeemavalidointi läpäisivät. RSS käyttää erillisiä UUIDv4-GUIDeja, joten vanhat RSS-itemit pysyvät muuttumattomina. Tuottajaprompti 2.0.5 ja rekisteri päivitettiin; 2.0.4 ja toimitusskeemat 2.0.0–2.1.0 säilyvät yhteensopivina. Nykyistä testivaiheen UUID-polulla julkaistua jäkäläsivua ei muuteta takautuvasti. Jo hyväksytty 2.1.0-toimitus `62c404db-1056-47d8-a4cc-65d6216f0e32` säilyttää vanhan sopimuksensa ja julkaistaan retryssä UUID-polulla; vasta seuraava 2.2.0-toimitus käyttää nimestä johdettua slugia.
**Korvaavien toimitusten viittaushistorian korjaus 3.12.2026:** run-skeema ja viittaustarkistus tukevat nyt aiempien toimitusten `superseded`-tilaa. Kun uusi hyväksytty toimitus korvaa aiemman, kaikki saman runin aiemmat hyväksytyt toimitukset merkitään historiallisiksi ja niiden julkaisut superseded-tilaan; aktiivinen julkaisu viittaa uuteen hyväksyttyyn toimitukseen. Julkaisupyyntö saa uuden yksilöllisen tunnisteen, ja `supersedes_delivery_id` säilyttää yhteyden alkuperäiseen julkaisuun. Inboxin main-varmennettu siivous poistaa myös samassa runissa olevat arkistoidut superseded-toimitukset, jos niiden inbox- ja arkistotiedostot täsmäävät tavutasolla. Korvaavan toimituksen regressiotestit lisättiin. Julkaisu `4eef77d7-8a26-45e7-9696-9a2a8f358a78` päätyi main-haaraan commitissa `4d33bffb8096a0b08f36f2f3e310d7d95c6bad43` polkuun `publications/jakalat/research/4eef77d7-8a26-45e7-9696-9a2a8f358a78/index.html`; Pages-työnkulun julkisen sisällön SHA-256-varmennus onnistui. Varmennustuloksen arkistoon kirjaaminen epäonnistui vielä samassa ajossa, koska verify-jobin CAS-komento käytti väärää suhteellista git-polkuosoitetta. Työnkulku korjattiin ja sille lisättiin regressiotesti; korjatun ohjelmistorevision `5dfb9c73b459d9170625106d9fd615f5aaa81f6d` 429 testiä läpäisivät [CI-ajossa](https://github.com/mikknikk/aiheseurain/actions/runs/47058879358). Instanssin kaikki kuusi työnkulkua ja `config/software.json` päivitettiin tähän revisioon. Uuden pinin A16-auditointi onnistui [ajossa](https://github.com/mikknikk/aiheseuranta/actions/runs/47059553986), ja dokumentaation laaduntarkistus onnistui [ajossa](https://github.com/mikknikk/aiheseurain/actions/runs/47059673732). Seuraava normaali cron-ajo [47060496372](https://github.com/mikknikk/aiheseuranta/actions/runs/47060496372) toisti Pages-varmennuksen onnistuneesti, mutta inbox-siivous pysähtyi turvallisesti, koska julkaisun arkistoon kirjattu commit ei ollut nykyinen main-HEAD. Ehto oli liian tiukka: nykyinen main voi sisältää julkaisun ja myöhempiä muutoksia. Siivous tarkistaa nyt, että kirjattu julkaisucommit on nykyisen main-HEADin esi-isä ja että julkaisun SHA-256 täsmää. Uusi regressiotesti kattaa myöhemmän main-commitin ja epäolennaisen commitin hylkäämisen; Ohjelmistorevisiossa `424b1277b8eb418c7adb3b070822740181bcc342` kaikki 431 testiä läpäisivät [CI-ajossa](https://github.com/mikknikk/aiheseurain/actions/runs/47060943162). Instanssin kuusi työnkulkua ja `config/software.json` päivitettiin tähän revisioon; uuden pinin A16-auditointi onnistui [ajossa](https://github.com/mikknikk/aiheseuranta/actions/runs/47061491512). Seuraava normaali cron-ajo uusii Pages-varmennuksen ja kirjaa lopputuloksen kanoniseen historiaan.
**Inboxin ennenaikaisen tyhjennyksen esto ja toimitusskeeman 2.1.0 käyttöönotto 3.12.2026:** vastaanottotyönkulun inbox-poistovaihe poistettiin; toimitus jää inboxiin arkistoinnin jälkeen, kunnes main-commitin vastaava julkaisutiedosto on varmennettu. Julkaisutyönkulkuun lisättiin post-main-poistovaihe ja `scripts/cleanup_published_inbox.py`, joka poistaa vain toimitukset, joiden hyväksyntä arkistossa, main-commit ja täsmällinen SHA-256-takaisinluku täsmäävät; inboxin päivitys tehdään CAS-suojatusti. Jos tarkistus tai CAS epäonnistuu, inbox-kopio säilyy. Ensimmäinen uusi jäkäläpaketti `1fa8c317-ce17-451e-86da-f5890dd17238` ehti ulkoisen cronin käsiteltäväksi vanhalla ohjelmistopinnillä ja hylättiin skeemaversion 2.1.0 sekä uuden topic_id-kentän vuoksi; toimitus arkistoitiin ja poistui vanhan työnkulun siivouksessa. Toimitus `e412d5a4-3582-4056-96b3-2cb7c3d4c1e5` hyväksyttiin, mutta julkaisun valmistelu paljasti vanhan julkaisutilan viittausristiriidan. Korjaava toimitus `62c404db-1056-47d8-a4cc-65d6216f0e32` luotiin yksilöllisellä julkaisupyyntötunnisteella `lichen-research-html-publication-v2`; sen `topic_id` on `jakalat` ja `supersedes_delivery_id` viittaa alkuperäiseen hyväksyttyyn toimitukseen. Instanssin kuusi työnkulkua ja `config/software.json` on nyt pinattu revisioon `7948742015a75171434d80d20d1b1a80519f12a3`. A16-auditoinnin ensimmäinen ajo löysi arkiston `quarantine/**`-tiedostot puuttuvasta allowlististä; ohjelmiston tietoturvapolitiikkaan lisättiin tämä arkiston yksityinen polku. Korjatun ohjelmistorevision A16-auditointi onnistui aiemmalla pinillä [ajossa](https://github.com/mikknikk/aiheseuranta/actions/runs/47055053664); uuden pinin A16-auditointi on käynnissä. Ohjelmiston A16-scannerien testit ja tietoturvakokoonpanon tarkistus onnistuivat [ajossa](https://github.com/mikknikk/aiheseurain/actions/runs/47054970385). 
**Toimituksen aihe- ja julkaisupolkusopimuksen korjaus 3.12.2026:** tuotantotoimituksen `task_ref.topic_id` lisättiin pakolliseksi uudessa toimitusskeemassa 2.1.0; aiemmat 2.0.0-toimitukset säilyvät luettavina. Vastaanottaja vertaa edelleen kaikkia tehtäväsnapshotissa olevia tunnisteita, mutta toimituksen aihe-ID tulee toimituspaketista silloin kun vanhasta snapshotista se puuttuu. HTML-julkaisupolku palautettiin yhtenäiseen rakenteeseen `publications/{topic_id}/{task_type}/{publication_id}/index.html`; otsikkoslugipolku ja sitä varten tehty vanhan UUID-polun säilytyspoikkeus poistettiin. Tuottajaprompti 2.0.4 ohjeistaa antamaan kanonisen aihe-ID:n, suomenkielisille aiheille suomenkielisen tunnisteen. Jäkälätoimituksen tunnisteeksi määritettiin `jakalat`. Inboxin tyhjennysjärjestys ja julkaisun päästä päähän -varmennus ovat edelleen erillisiä keskeneräisiä tarkistuksia.
**Julkaisun artefaktiskeeman korjaus 3.12.2026:** julkaisuvalmistelu tarkisti aiemmin jokaisen JSON-artefaktin tehtäväkohtaisella skeemalla, vaikka osa artefakteista oli vain arkistoitavaa tausta-aineistoa eikä niitä pyydetty julkaistavaksi. Tämä pysäytti jäkäläraportin HTML-julkaisun, koska vanhan muuttumattoman tehtäväsnapshotin `resolved_config` ei sisältänyt JSON-aineiston skeemaa. Korjaus säilyttää kaikkien toimitusartefaktien polku-, koko- ja SHA-256-eheystarkistukset, mutta vaatii tehtäväsnapshotin JSON-skeeman vain niille JSON-artefakteille, jotka julkaisupyyntö nimenomaisesti valitsee. Julkaistavaksi valittu JSON validoidaan edelleen tiukasti; valitsematon JSON-aineisto ei päädy julkiseen julkaisuun. Regressiotestit kattavat molemmat tapaukset.
**Perusta:** [Toteutussuunnitelma](toteutussuunnitelma.md)

## V2-only-migraatio 4.12.2026

V2 on koko järjestelmän ainoa toimintamalli. V1:n aktiiviset tehtävä-, ajo-, toimitus-, skeema-, validointi- ja workflow-polut poistetaan; Git-historia ja julkaistu aineisto säilyvät muuttumattomina.

- Pääissue: [#345](https://github.com/mikknikk/aiheseurain/issues/345).
- Tracking- ja maintenance-tehtävien yhteinen V2-muodostus: [#346](https://github.com/mikknikk/aiheseurain/issues/346).
- Instanssin V2-only-määritykset: [#347](https://github.com/mikknikk/aiheseurain/issues/347).
- V1-runtime-, skeema-, workflow- ja testipolkujen poisto: [#348](https://github.com/mikknikk/aiheseurain/issues/348).
- V2-tuottajan käyttöönotto ja Muumi-seurannan todellinen pilotti: [#342](https://github.com/mikknikk/aiheseurain/issues/342), riippuu migraation valmistumisesta.

Ulkoisen cronin nykyinen 15 minuutin rytmi ja aikavyöhyke säilyvät. V2:n orchestrate-työnkulku on jo cronin käynnistämä; migraation aikana varmistetaan, että kaikki tehtäväluokat kulkevat saman V2-tehtäväjonon ja toimitusketjun kautta. Dokumentaation tavoitetila on [V2-only-migraatio](v2-only-migraatio.md).

## 1. Tarkoitus ja asema

Tämä tehtäväkartta jäsentää Aiheseuraimen hyväksytyn toteutussuunnitelman ja molempien toteutusversioiden tilanteen hallittaviksi työpaketeiksi. V2 on ensisijainen ja pitkän aikavälin tavoitearkkitehtuuri. V1:n poistaminen on hyväksytty. Rinnakkaista V1-ylläpitoa tai varajärjestelmän käyttöönottovalmiutta ei enää tavoitella; V2-only-migraatio ja poistaminen toteutetaan issueiden #345–#348 mukaisesti. Kartta auttaa hahmottamaan työn laajuuden, riippuvuudet, tuotokset ja GitHub Issues -tehtävät.

Tehtäväkartta ei korvaa toteutussuunnitelmaa, vaatimusmäärittelyä, teknisiä tietosopimuksia eikä yksittäisten GitHub-issueiden hyväksymiskriteerejä. Se ei myöskään muuta hyväksyttyjä arkkitehtuuriratkaisuja tai anna lupaa nykyisten automaatioiden muuttamiseen.

### 1.3 V2-toimitusmanifestin eheystiivisteiden muodostaminen

Tuottajan artefaktien SHA-256- ja tavukokoarvot viimeistellään ohjelmistorepon `scripts/finalize_delivery_manifest.py`-työkalulla vasta sen jälkeen, kun artefaktit on kirjoitettu lopullisina tiedostoina toimituspaketin polkuihin. Työkalu laskee arvot tiedostojen todellisista tavuista, kirjoittaa manifestin atomisesti ja tarjoaa erillisen `--check`-tilan. Tarkistus hylkää virheelliset polut, toimituspaketin ulkopuoliset artefaktit, symboliset linkit sekä päällekkäiset artefaktitunnisteet/polut. Tuottajaprompti 2.0.2 velvoittaa käyttämään molempia vaiheita eikä salli tiivisteiden käsin arviointia.

Regressiotestit kattavat monibyte-UTF-8-sisällön, tarkistustilan muuttamattomuuden, virheelliset tiivisteet, polkujen ylitykset, symboliset linkit sekä päällekkäiset tunnisteet. Korjattu toimitus on uusi delivery_id; aiemmin hylätty toimitus ja sen arkistotiedot säilyvät muuttumattomina.

### 1.2 Revisioiden jäljitettävyyden ja tehtäväketjun eheyden tarkistus

Instanssirepon kaikki seitsemän yhteistä ohjelmistotyönkulkua kutsutaan `@main`-viittauksella, ja ohjelmistorepon reusable-workflowt checkouttaavat `main`-haaran. Erillistä ohjelmistokiinnitystä, päivitystyönkulkua tai kiinnityksen validointia ei ylläpidetä. Tehtävän muodostava jonotustyönkulku lukee ohjelmistocheckoutin todellisen commit-SHA:n ja tallentaa sen tehtävän ja ajon `software_revision`-arvoksi; Pages-julkaisun varmennus tallentaa oman ohjelmistorevisionsa turvallisuusportin tietoihin. A16 sallii `@main`-viittauksen vain Aiheseuraimen omille reusable-workflowille; kolmannen osapuolen Actions- ja reusable workflow -viittaukset pysyvät SHA-kiinnitettyinä. Jonotustyönkulun erilliset trigger-, concurrency- ja käyttöoikeustarkistukset säilyvät.

V2-vastaanotossa tehtävän, run-tietueen ja toimituksen alkuperärevisioiden yhtäpitävyys tarkistetaan yhdessä paikassa. Toimituksen sisäisten viittausten tarkistus ei toista sitä. Historiallista tehtävän ohjelmistorevisiota ei verrata vastaanottimen nykyiseen ohjelmistorevisioon; vanhojen tehtävien vastaanotto uudemmalla koodilla on sallittua, kun tehtävä/run/toimitus-ketjun alkuperärevisiot ja tehtävän omat lähdeviittaukset täsmäävät. V1:n aktiivisen tehtävän varovainen muutostarkistus jätetään ennalleen.

Toteutuksen testit kattavat ohjelmiston `main`-checkoutin ja todellisen SHA:n automaattisen kirjaamisen, historiallisten V2-tehtävärevisioiden hyväksymisen sekä tehtävä/run/toimitus-revisioristiriidan hylkäämisen. A16 varmistaa, että vain Aiheseuraimen omat reusable-workflowt voivat käyttää `@main`-viittausta ja että ulkoiset riippuvuudet pysyvät SHA-kiinnitettyinä.

### 1.1 GitHub-tikettien muodostamisen periaate

- Kaikki kehitystiketit luodaan ja niitä ylläpidetään ohjelmistorepositoriossa `mikknikk/aiheseurain`, myös silloin, kun toteutus kohdistuu instanssirepoon `mikknikk/aiheseuranta`.
- Kaikkia myöhempien vaiheiden tikettejä ei luoda etukäteen. Kunkin vaiheen yksityiskohtaiset tiketit muodostetaan ennen kyseisen vaiheen aloittamista, kun edeltävien vaiheiden tulokset ja opit ovat tiedossa.
- Ennen uuden vaiheen tikettien luontia tarkistetaan tämän kartan työpaketit, toteutussuunnitelman vastaava kohta, riippuvuudet ja jo olemassa olevat tiketit. Päällekkäisiä tikettejä ei luoda.
- Yksittäiseen issueen kirjataan rajattu toteutettava tulos, repositoriokohde, riippuvuudet, soveltuvat testit ja todennettavat hyväksymiskriteerit. Toteutustikettiin kuuluvat aina kyseisen muutoksen edellyttämät testit: niitä ei pilkota erillisiksi tiketeiksi. Tikettiä ei suljeta ennen testien suorittamista ja tulosten tarkistamista. Testien epäonnistumiset korjataan ensisijaisesti alkuperäisessä toteutustiketissä; erillinen tiketti tehdään vain, jos korjaus osoittautuu itsenäiseksi työksi. Issue merkitään kehityskäytäntöjen mukaisilla yhdellä komponentti-, prioriteetti- ja tilalabelilla.
- Työpakettien sisäinen tehtäväjako on alustava. Toteutuksen aikana voidaan jakaa tai yhdistää tikettejä, kunhan hyväksytyn suunnitelman sisältö, riippuvuudet ja hyväksymisrajat säilyvät.

### 1.2 Nykyinen etenemistilanne

**Päivitys 2.12.2026:** GitHub Projects -synkronointi täydentää nyt kehitystiketiltä puuttuvan tilalabelin automaattisesti arvolla `status:backlog`; eri issueiden synkronoinnit eivät syrjäytä toisiaan; useat ristiriitaiset tilalabelit aiheuttavat edelleen virheen. V2:n vaiheet 2–10 on toteutettu ja testattu soveltuvin osin. Vaiheen 10 vastaanotto, validointi, tietoturvaportti, karanteeni, arkistointi, manuaalinen varoitushyväksyntä ja tekninen retry-handoff (#317–#322) ovat valmiit. V2-tuottaja pysyy aktivoimatta; vastaanotto käynnistyy orkestroinnin osana. Vaihe 11 on avattu kokoavalla issuellä #323 ja alitehtävillä #324–#329; #324–#327 ovat valmiit. #328:n arkisto → main → Pages -julkaisuketju ja julkisen URL:n SHA-256-varmennus on toteutettu; erillisessä testissä sivun julkaisu (HTTP 200) ja poistuminen (HTTP 404) varmennettiin. Ulkoinen cron käynnisti 2.12.2026 jonotarkistuksen ja sitä seuranneen Pages-no-op-tarkistuksen oikeassa järjestyksessä. Myöhempi cron-jonotarkistus [46900408530](https://github.com/mikknikk/aiheseuranta/actions/runs/46900408530) epäonnistui GitHub API:n HTTP 403 rate limit -rajoitukseen; epäonnistuminen kirjattiin jonohistoriaan eikä tehtävää annettu. Sitä seurannut Pages-ajo [46900415032](https://github.com/mikknikk/aiheseuranta/actions/runs/46900415032) valmistui onnistuneena no-op-ajona. Seuraava cron-jonotarkistus [46903289577](https://github.com/mikknikk/aiheseuranta/actions/runs/46903289577) onnistui ja palautti `empty_queue`, `created=false`; sitä seurannut uuteen A16-porttiin kiinnitetty Pages-ajo [46903296922](https://github.com/mikknikk/aiheseuranta/actions/runs/46903296922) onnistui no-op-ajona. Julkaisukohtaiset A16-vaiheet ohitettiin, koska hyväksyttyjä julkaisuja ei ollut. Aiempi API-rajoitustilanne oli erillinen ja palautui seuraavalla cron-ajolla. #329:n CI-ajossa kaikki 348 testiä, skeematarkistus ja instanssin validointi onnistuivat. #328 ja #329 sekä kokoava #323 pidetään kuitenkin avoimina, kunnes ensimmäinen aito, arkistossa hyväksytty V2-julkaisu on varmennettu julkisesta Pages-osoitteesta; hyväksyntähistoriaa ei luoda testejä varten keinotekoisesti. V2:n jonotus, vastaanotto ja Pages-julkaisu käynnistyvät samalla ulkoisella 15 minuutin cron-ajastuksella yhden `orchestrate-v2.yml`-dispatch-pyynnön kautta; instanssin komponenteissa ei käytetä GitHubin schedule-ajastusta. A16:n laaja julkisen repositorion, Git-historian, riippuvuuksien ja julkaisuartefaktien tarkistus tehdään ennen julkaisua. Ulkoisen cronin nykyinen 15 minuutin rytmi säilyy ja käynnistää vain V2-orkestrointia. V1:n erillistä viimeistelyä ei tehdä.

Vaihe 2 on toteutettu, tarkistettu ja hyväksytty 30.11.2026. Sen ennakkoon luodut tiketit ovat:

| Issue | Aihe | Tila |
|---|---|---|
| #269 | Instanssin perustietojen tietosopimus ja skeema | Done |
| #270 | Uudelleenkäytettävä instanssin käynnistystyönkulku | Done |
| #273 | Instanssin käynnistystyönkulku ja ohjelmistorevision SHA-tarkistus | Done |
| #272 | Vaiheen 2 kokoava tehtävä | Done |
| #271 | Vaiheen 2 valmistumisen hyväksyntä ja dokumentointi | Done |

Tämä kartta ei muuta näiden issueiden sisältöä tai riippuvuuksia. Vaihe 2:n tekninen toteutus, CI-varmennus ja hyväksyntä ovat valmiit. Vaihe 3:n tiketit #280–#286 on muodostettu hyväksytyn toteutussuunnitelman perusteella. Molempien repositorioiden haarat tarkistettiin 1.12.2026: ohjelmistorepositoriossa ja instanssirepositoriossa on kummassakin vain `main`. Aiemmin yhdistetyt työhaarat on poistettu, eikä ylimääräisiä kehityshaaroja ole jäänyt avoimiksi.

## 2. Työpaketit vaiheittain

### 2.0 Yleiskäyttöisyyden läpileikkaava suunnittelumuutos

Aiheseurain määritellään yleiskäyttöiseksi tiedonkeruu-, käsittely- ja julkaisualustaksi. Aihe, tehtävätyyppi, suoritustapa, tulosaineisto ja julkaisu ovat toisistaan riippumattomia käsitteitä. Yksityiskohtainen tavoite ja v1-rajaus ovat dokumentissa [Yleiskäyttöinen tiedonkeruu ja julkaiseminen](yleiskayttoinen-tiedonkeruu-ja-julkaiseminen.md).

Tämä muutos laajentaa jo toteutettujen vaiheiden 3–5 tietomallia; se ei mitätöi niiden nykyistä toteutusta tai testituloksia. Nykyiset skeemat ja tehtäväpyyntö kuvaavat nykyistä tracking-/maintenance- ja RSS-painotteista sopimusversiota. Niitä ei pidä käyttää yleiskäyttöisen tavoitemallin valmiina toteutuksena.

Ennen vaiheen 7 toimitussopimusten toteutusta muodostetaan ja toteutetaan tarvittavat jatkotyöt. Suunnittelukokonaisuus [#308](https://github.com/mikknikk/aiheseurain/issues/308) on ratkaistu dokumentissa [Yleiskäyttöisyyden määritys- ja tehtäväpyyntösopimukset](yleiskayttoisyyden-maaritys-ja-tehtavapyyntosopimukset.md). Vaiheen 3 määritysmalli toteutettiin issueissa [#309](https://github.com/mikknikk/aiheseurain/issues/309); rinnakkaiset v1/v2-sopimukset, production-määritys ja julkaisukohteet ovat nyt validoitavissa. Tehtäväpyynnön 2.0.0 skeema ja luokkakohtaiset esimerkit toteutettiin issueissa [#310](https://github.com/mikknikk/aiheseurain/issues/310). Seuraava ja viimeinen vaihe on [#311](https://github.com/mikknikk/aiheseurain/issues/311) (instanssikäyttö ja yhteensopivuus).
- **Vaihe 3:** tehtävätyypin, aiheen ja profiilien määritysten laajennus siten, ettei tehtävätyyppi lukitse julkaisumuotoa ja että `production`-tehtäväluokka voidaan määritellä ilman toistuvaa tracking-yhdistelmää.
- **Vaihe 4:** yhteisten skeemojen ja instanssikohtaisten määritysskeemojen versioitu laajennus; tehtäväpyynnön, tulosaineistojen ja julkaisujen skeemojen vastuiden erottaminen.
- **Vaihe 5:** tehtäväpyynnön laajennus `production`-tehtäväluokalle sekä ehdollisille aikaväli- ja historiaviittauksille. Nykyiset tracking- ja maintenance-sopimukset säilytetään yhteensopivina.
- **Vaihe 6:** jonotus ja käynnistystavat laajennetaan tukemaan `production`-tehtävän manuaalista, ajastettua ja tapahtumaperusteista käynnistystä; V1:n aktiivisen tehtävän polku säilyy muuttumattomana. #333:n nykyinen toteutus tallentaa V2-tehtävän arkistoon jo jonotuksessa; hyväksytty tavoitemalli #344 tallentaa aktiivisen tehtävän suoraan main-haaran vakionimiseen tehtavatiedostoon ja jonoehdokkaat erilliseen tehtäväjonon kansioon, ja arkistoi tehtävän vasta terminaalitilassa. #333 on toteutettu ja suljettu, #344 on avoin toteutustiketti.
- **Vaiheet 7–10:** yleinen toimitus- ja tulossopimus, tyypitetyt aineistot, useat julkaisut sekä niiden vastaanoton, validoinnin ja tietoturvan hallinta.
- **Vaihe 11:** yleinen julkaisukerros ja formaattiadapterit; RSS, itsenäinen HTML-julkaisu ja rakenteisen JSON-aineiston käsittely.
- **Vaihe 12:** ChatGPT:n ajoitetusta tehtävästä käynnistyvä V2-tuottaja, pysyvä käynnistysprompti ja muuttuvat `current.txt`-käynnistysohjeet, main-haaran jonossa olevat tehtävät, vakioniminen aktiivinen tehtävätiedosto, erillinen ehdokasjono, inbox-toimitus, vastaanotto, terminaaliarkistointi ja koko tehtäväelinkaari (#336–#342, #344).
- **Vaihe 13:** älykkään ylläpidon ehdotus-, hyväksyntä-, toteutus- ja varmennusketju.
- **Vaihe 14:** Valvomo ja Etusivu esittävät eri tehtävä- ja julkaisutyypit ilman RSS-oletusta.
- **Vaihe 15:** Lukija lukee RSS:n lisäksi Aiheseuraimen tuottamia HTML- ja muita julkisiksi lukuaineistoiksi määriteltyjä tiedostomuotoja.
- **Vaihe 16:** integraatiotestit kattavat vähintään kertaluonteisen tutkimustehtävän, rakenteisen aineiston, HTML-julkaisun, RSS-adapterin ja useita julkaisuja tuottavan ajon.
- **Vaihe 17:** arvioidaan V1:n jatko vasta V2:n käyttöönoton ja seurannan jälkeen.

Vaiheiden 4 ja 5 alkuperäiset toteutukset ovat valmiita nykyiselle sopimusversiolle. Yleiskäyttöisyyden edellyttämät laajennukset ovat erillistä toteutustyötä, eivät peruste merkitä aiempia valmiita töitä keskeneräisiksi tai muuttaa niiden alkuperäisiä hyväksymistuloksia. Kunkin laajennuksen testit kuuluvat kyseiseen toteutustikettiin. Uusia GitHub-tikettejä ei luoda ennen kuin laajennusten tarkka rajaus, riippuvuudet ja hyväksymiskriteerit on tarkistettu.

Alla olevat työpaketit vastaavat hyväksytyn toteutussuunnitelman vaiheita 1–17. Kunkin työpaketin alatehtävät ovat tikettien muodostamista ohjaavia kokonaisuuksia, eivät vielä GitHub-issueita.

### Vaihe 1 – Ohjelmistorepositorion perustan varmistaminen

**Tavoite:** varmistaa uuden toteutuksen puhdas lähtökohta ja kehitysympäristön vähimmäisedellytykset.

Mahdolliset tehtäväkokonaisuudet:
- repositorion rakenteen ja aktiivisen tiedostopuun tarkistus;
- vanhan toteutuksen erottamisen ja arkistoinnin varmistus;
- Dependabot-määrityksen ja GitHub Actions -riippuvuuksien seurannan tarkistus;
- SECURITY.md-ohjeen sisällön ja ilmoituskanavan tarkistus;
- kehityksen dokumentaatio-, testi- ja validointikäytäntöjen lähtötason varmistus.

**Tuotokset:** selkeä ohjelmistorepo, dokumentoidut kehityskäytännöt ja käytössä olevat perustason tietoturva- ja laatumääritykset.

**Riippuvuudet:** toteutussuunnitelman hyväksyntä.  
**Nykytila:** perustaa on jo toteutettu ja tarkistettu aiemmissa muutoksissa. Uusia tikettejä luodaan vain, jos tarkistuksessa löytyy konkreettinen puute.

### Vaihe 2 – Instanssin perustiedot ja yhteisen ohjelmiston käyttö

**Tavoite:** toteuttaa instanssin tunnistaminen ja yhteisen ohjelmiston käyttö ohjelmistorepon `main`-haarasta.

Mahdolliset tehtäväkokonaisuudet:
- `config/instance.json`-tietosopimus ja yhteinen skeema;
- instanssin perustietojen validointi;
- ohjelmistorepon uudelleenkäytettävä käynnistystyönkulku `@main`-viittauksella;
- ohjelmistocheckoutin todellisen SHA:n automaattinen kirjaaminen tehtävän ja ajon `software_revision`-arvoksi;
- kolmannen osapuolen Actions-viittausten SHA-kiinnitysten ja A16-tietoturvaportin säilyttäminen;
- instanssin käynnistyksen ja virhetilanteiden testaus.

**Tuotokset:** validoitavat instanssin perustiedot, yksinkertainen `@main`-käyttömalli ja automaattisesti jäljitettävä ohjelmistorevisio.

**Riippuvuudet:** vaihe 1.  
**Nykytila:** valmis ja hyväksytty 30.11.2026; issueiden #269–#273 sekä kokoavan ja hyväksymisissueiden #271–#272 tila on Done.

### Vaihe 3 – Instanssin määritysmalli ja rekisterit

**Tavoite:** toteuttaa instanssikohtaiset seuranta- ja ylläpitomääritykset hyväksytyn määritysmallin mukaisesti.

Työ on jaettu seuraaviin GitHub-issueihin:

| Issue | Aihe | Riippuvuus |
|---|---|---|
| [#280](https://github.com/mikknikk/aiheseurain/issues/280) | Vaiheen 3 kokoava seurantatiketti | Vaihe 2 |
| [#281](https://github.com/mikknikk/aiheseurain/issues/281) | Tehtävätyyppien määritykset | Vaihe 2 |
| [#282](https://github.com/mikknikk/aiheseurain/issues/282) | Uudelleenkäytettävät profiilit ja ohjeet | #281 |
| [#283](https://github.com/mikknikk/aiheseurain/issues/283) | Aihekohtaiset määritykset ja tracking_id-tunnisteet | #281–#282 |
| [#284](https://github.com/mikknikk/aiheseurain/issues/284) | Ylläpitotehtävien määritykset | #281 |
| [#285](https://github.com/mikknikk/aiheseurain/issues/285) | Yhteinen lähderekisteri ja sisältökanavat | Vaihe 2; voidaan toteuttaa rinnakkain #281:n kanssa |
| [#286](https://github.com/mikknikk/aiheseurain/issues/286) | Määritysten kokonaisuus ja viittausten eheys | #281–#285 |

**Tuotokset:** instanssissa tarvittavat koneellisesti luettavat määritykset ja rekisterit.

**Riippuvuudet:** vaihe 2. JSON Schema -skeemat ja yleinen skeemavalidointi kuuluvat vaiheeseen 4.  
**Nykytila:** valmis ja hyväksytty 30.11.2026; kokoava issue #280 ja kaikki toteutus- ja hyväksymisissuut #281–#286 on suljettu Done-tilassa. Ohjelmistorepon testit, dokumentaation laaduntarkistus ja instanssin käynnistystarkistus onnistuivat.

### Vaihe 4 – Yhteiset ja instanssikohtaiset skeemat

**Tila: valmis ja hyväksytty 30.11.2026.**

**Tavoite:** toteuttaa JSON Schema Draft 2020-12 -skeemat, yleinen rakenteellinen validointikerros sekä erillinen usean aineiston toiminnallinen validointi hyväksytyn A1-mallin mukaisesti.

Vaiheen GitHub-issuekokonaisuus:

| Issue | Aihe | Lopputulos |
|---|---|---|
| [#294](https://github.com/mikknikk/aiheseurain/issues/294) | Vaiheen 4 kokoava seurantatiketti | Suljettu Done |
| [#288](https://github.com/mikknikk/aiheseurain/issues/288) | Yhteiset JSON Schema -määritelmät ja skeemahakemiston rakenne | Suljettu Done |
| [#289](https://github.com/mikknikk/aiheseurain/issues/289) | Instanssin määritysten JSON Schema -pääskeemat | Suljettu Done |
| [#290](https://github.com/mikknikk/aiheseurain/issues/290) | Tehtäväpyynnön JSON Schema -skeemat | Suljettu Done |
| [#291](https://github.com/mikknikk/aiheseurain/issues/291) | Tuottajan toimituksen JSON Schema -skeemat | Suljettu Done |
| [#292](https://github.com/mikknikk/aiheseurain/issues/292) | Vastaanottajan ajotietueiden ja ylläpitotietojen JSON Schema -skeemat | Suljettu Done |
| [#293](https://github.com/mikknikk/aiheseurain/issues/293) | Yhteinen skeemavalidointikirjasto ja CI-tarkistukset | Suljettu Done |
| [#295](https://github.com/mikknikk/aiheseurain/issues/295) | Määritysten ja tietoaineistojen välinen toiminnallinen validointi | Suljettu Done |

**Toteutus:**

- `schemas/common/` sisältää yhteiset perustyypit sekä lähde- ja sisältökanavarakenteet. `schemas/configuration/`, `schemas/task/`, `schemas/delivery/` ja `schemas/receiver/` sisältävät vastuualueidensa pääskeemat. Kaikki skeemat käyttävät Draft 2020-12 -standardia, pysyviä hierarkkisia URI-tunnisteita ja paikallisesti ratkaistavia viittauksia.
- Määritysskeemat kattavat tehtävätyypit ja niiden asetusskeemat, profiilit, aihe–tehtävätyyppi-yhdistelmät, lähderekisterin ja lähde-ehdotukset. Lähde-ehdotuksen kanavat eivät sisällä rekisteriin lisättäviä tunnisteita ennen hyväksyttyä rekisteröintiä.
- Tehtäväpyynnön skeema erottaa toisensa poissulkevilla `oneOf`-vaihtoehdoilla tracking- ja maintenance-luokat. Tuottajan toimitusskeema erottaa samoin luokkakohtaiset tulokset, havainnot, lähdetarkistukset ja laaduntarkistukset.
- Vastaanottajan skeemat kattavat kanonisen ajotietueen, A21:n kanonisen tapahtumatyypistön mukaiset tapahtumarivit ja tapahtumakohtaiset viite-/details-vaatimukset, lähdetilastot sekä säilytyspolitiikan ja -poikkeukset. Lähdetilastojen tarkastelujakso on rakenteeltaan konfiguroitava eikä skeema kovakoodaa 30 tai 90 päivän jaksoja.
- Vaiheen 2 `schemas/definitions/instance.schema.json` säilytettiin ennallaan eikä sitä kopioitu. Instanssirepositorion tehtävätyyppimääritysten asetusskeemaviittaukset päivitettiin vastaamaan uutta `schemas/configuration/task-type-config/`-sijaintia.
- `scripts/validate_schemas.py` tarkistaa skeemojen rakenteen ja kaikki paikalliset viittaukset, validoi JSON-tiedostoja pääskeemoja vasten ja tarkistaa `events.jsonl`-tiedoston rivi kerrallaan. Virheet raportoidaan tiedoston, kenttäpolun, virhetyypin ja suomenkielisen selityksen kanssa.
- `scripts/validate_instance_functional.py` tarkistaa usean tiedoston väliset viittaukset, profiilien soveltuvuuden ja järjestyksen, lähde- ja kanavaviittaukset, repositorio- ja revisioviittaukset, tiedostopolkujen rajat, määritysten yhdistämisjärjestyksen, suojatut ylikirjoitukset, `resolved_config`-snapshotin sekä tehtäväpyynnön, toimituksen ja ajotietueen keskinäisen johdonmukaisuuden.
- Instanssin käynnistystyönkulku suorittaa sekä rakenteellisen että toiminnallisen tarkistuksen muuttumattomilla ohjelmisto- ja instanssirevisioilla. Ohjelmiston ja instanssin kiinnitykset ovat samat kuin tarkistuksessa käytetyt commitit.

**Testaus ja varmennus:**

- Ohjelmistorepon CI:n koko testikokonaisuus: 71 testiä, kaikki hyväksytty. Työnkulku [#46517036187](https://github.com/mikknikk/aiheseurain/actions/runs/46517036187) onnistui commitissa `eb802f3c52459838035d039b9b188e0626c0dca9`. Tämän jälkeen tehty dokumentaatiopäivitys ei muuttanut testattua koodia.
- Instanssin lopullinen käynnistysvalidointi: kaikki perustietojen, vaiheen 3 määritysten, ohjelmistokiinnityksen ja vaiheen 4 toiminnallisen validoinnin vaiheet onnistuivat. Työnkulku [#46517219162](https://github.com/mikknikk/aiheseuranta/actions/runs/46517219162) onnistui instanssirevisiossa `eda756dfc6b48d4c51f23b15532f9bf8646b1155`, joka käyttää ohjelmistorevisiota `494a656a36d075ce144093f0427275570404e572`. Instanssin `config/software.json` ja käynnistystyönkulun SHA-kiinnitykset vastaavat toisiaan ja ohjelmistorepon nykyistä `main`-revisiota.
- Muutoksen laajuiset positiiviset, negatiiviset, viittausten ratkaisu-, luokkien erottelu-, polku-, revisio- ja määritysten yhdistämistestit kuuluvat ohjelmistorepon testikokonaisuuteen.
- Rakenteellinen ja toiminnallinen validointi on erotettu toisistaan. Markdown-ohjeiden laaduntarkistus säilyy omana CI-tarkistuksenaan.

**Tuotokset:** versioidut skeemat, yhteiset osaskeemat, rakenteellinen validointikirjasto, toiminnallinen validointityökalu, CI-tarkistukset ja niitä todentavat testit.

**Riippuvuudet:** vaiheet 2 ja 3. Vaihe 5 voi hyödyntää skeemaperustaa vaiheen 4 hyväksynnän jälkeen.

### Vaihe 5 – Tehtäväpyynnön tietosopimus

**Tavoite:** viimeistellä vaiheessa 4 luodun tehtäväpyynnön perusskeeman pohjalta yhteinen tietosopimus tracking- ja maintenance-tehtäville sekä määritellä sen kanoninen käyttö instanssissa. Vaihe 5 ei rakenna vaiheessa 4 jo toteutettuja perusskeemoja uudelleen.

Vaiheen GitHub-issuekokonaisuus:

| Issue | Aihe | Riippuvuus |
|---|---|---|
| [#300](https://github.com/mikknikk/aiheseurain/issues/300) | Vaiheen 5 kokoava seurantatiketti | Vaiheet 3 ja 4 |
| [#296](https://github.com/mikknikk/aiheseurain/issues/296) | Tehtäväpyynnön yhteinen tietosopimus ja tehtäväluokat | Vaiheet 3 ja 4 |
| [#297](https://github.com/mikknikk/aiheseurain/issues/297) | `resolved_config`- ja `period`-snapshotit | #296 |
| [#298](https://github.com/mikknikk/aiheseurain/issues/298) | Tiedosto-, ohje- ja historiaviittausten revisiot | #296 |
| [#299](https://github.com/mikknikk/aiheseurain/issues/299) | Instanssin kanoninen yhden aktiivisen tehtäväpyynnön aineisto | #296–#298 |

**Toteutuksen rajaus:**

- #296 viimeistelee yhteiset juuritason kentät sekä tracking- ja maintenance-luokkien toisensa poissulkevat kentät.
- #297 määrittelee valmiin `resolved_config`-snapshotin, asetusten yhdistämisjärjestyksen, järjestelmätason aikavyöhykkeen ja tracking-tehtävän aikavälin. Nykyisessä vaiheen 3 instanssimallissa ei ole erillistä maintenance-tyyppien oletusrekisteriä, joten maintenance-snapshot muodostetaan ylläpitotehtävän omista `settings`-arvoista ja suojatusta aikavyöhykkeestä; uutta rekisteriä ei lisätty tämän vaiheen yhteydessä.
- #298 täsmentää ohjelmisto-, instanssi- ja historiaversion sekä tiedosto-, profiili- ja ohjeviittausten repositorio- ja revisiotarkkuuden.
- #299 määrittelee instanssin `data/tehtava.json`-tiedoston ainoaksi aktiivisen tehtävän lähteeksi, erottaa nouto-ohjeen varsinaisesta tehtäväpyynnöstä ja lisää passiiviset esimerkit.
- Kaikkien toteutustikettien muutoksen laajuiset positiiviset ja negatiiviset testit kuuluvat kyseisiin tiketteihin.

**Tuotokset:** täydellinen tehtäväpyynnön tietosopimus, täsmennetyt skeemat ja validoinnit, revisioidut aineistoviittaukset sekä dokumentoitu kanoninen tehtäväpyyntöaineisto.

**Rajaus:** vaiheessa ei muodosteta tai valita tehtäviä, toteuteta yhteistä jonoa, varata aktiivista tehtävää, hallita määräaikoja tai uudelleenyrityksiä eikä käynnistetä raportintuottajaa. Nykyisiä aiheita, ylläpitotehtäviä, lähderekisteriä, ajastuksia tai automaatioita ei aktivoida tai muuteta.

**Testaus ja varmennus:**

- Ohjelmistorepon CI:n koko testikokonaisuus: 95 testiä, kaikki hyväksytty. [Työnkulku 46564912261](https://github.com/mikknikk/aiheseurain/actions/runs/46564912261) onnistui commitissa `dd222d47f78afd4a4af882a69bae7044c7c79661`.
- Dokumentaation laaduntarkistus on onnistunut tehtäväkartan päivityksen jälkeen.
- Instanssin käynnistysvalidointi on onnistunut; ohjelmistorevisio kiinnitetään vielä tämän tehtäväkarttaversion lopulliseen commitiin ja tarkistus suoritetaan sen jälkeen uudelleen.

**Nykytila:** vaiheen 5 toteutuskoodi, skeemat, testit ja dokumentaatio on toteutettu. Instanssissa ei ole aktiivista tehtäväpyyntöä. Aiheita, ylläpitotehtäviä, lähderekisteriä, ajastuksia tai raportintuottajan ajoa ei aktivoitu.

**Riippuvuudet:** vaiheet 3 ja 4 on toteutettu ja hyväksytty. Vaihe 6 riippuu vaiheen 5 hyväksytystä tietosopimuksesta.

### Vaihe 6 – Yhteinen tehtäväjono ja suoritusohjaus

**Tila: valmis ja hyväksytty.**

**Rajaus ja jatkotäsmennys 3.12.2026:** vaiheen 6 toteutettu jono käsittelee seuranta- ja ylläpitotehtäviä. Production-tehtävien ehdokasvalinta ja tehtäväpyynnön muodostus puuttuvat edelleen; tämä ei ole cronin käynnistysvika vaan toteutusaukko, joka kirjattiin issueen [#333](https://github.com/mikknikk/aiheseurain/issues/333). Vaiheen 6 aiempi hyväksyntä koskee sen alkuperäistä seuranta- ja ylläpitorajausta. Kokoava issue #301 sekä toteutusissuet #302–#306 on suljettu. Ulkoisen cronin kymmenen peräkkäistä live-ajoa onnistui; tyhjän jonon tarkistus ja instanssin käynnistysvalidointi on todennettu.

Toteutus sisältää yhteiset skeemat, initial_due_at-ajoankkurin, instanssin queue_policy-asetukset, vaihekohtaiset execution_policy-politiikat, cron-/event-/manual-triggerit, tehtäväpyynnön ja run-tietueen muodostuksen, aktiivisen tehtävän määräajan ja vapautuksen, CAS-suojatun GitHub Actions -työnkulun sekä erillisen data/queue-checks.jsonl-tarkistushistorian. Yksittäiset virheelliset aihe-, ylläpitotehtävä- ja manuaalipyyntötiedostot ohitetaan ja kirjataan rejected_candidates-kenttään; yleiset eheysvirheet pysäyttävät jonon.

scripts/task_queue.py ja scripts/instance_scheduler.py toteuttavat yhteisen ehdokasvalinnan ja instanssi-integraation. scripts/git_cas_push.py toteuttaa fast-forward/CAS-kirjoituksen ja sen testit simuloivat onnistuneen päivityksen, kilpailevan commitin ja ei-fast-forward-historian. Ulkoinen cron käynnistää instanssirepon orchestrate-v2.yml-työnkulun workflow_dispatch-tapahtumalla 15 minuutin välein. Orkestrointi kutsuu jonotuksen osana samaa käsittelykierrosta; queue-check.yml on vain manuaalinen diagnostiikkatyönkulku. GitHub Actions schedule ei ole käytössä. Työnkulku käyttää instanssikohtaista concurrency-ryhmää; se tarkistaa myös, ettei käsiteltävä määritys-, ohje-, lähde-, pyyntö- tai ajohistoria ole muuttunut validoinnin jälkeen. Käynnistysvalidointi tarkistaa jonotustyönkulun YAML-rakenteen, triggerit, pinin ja concurrency-asetukset.

Määräajan saavuttanut tehtävä merkitään task_lifecycle=expired-tilaan ja receiver_status/outcome=timed_out-tilaan, minkä jälkeen aktiivinen tehtävä vapautetaan. Käytetty suorituspolitiikka tallennetaan resolved_config-snapshotiin. Retry-päätös, pysyvä retry_state-sopimus, retry_scheduled-/retry_started-tapahtumat ja määräajan ylittävä retry-expiry-tilasiirtymä ovat nyt skeemoitettuja ja testattuja. Vaihe 6 kattaa jonon ja schedulerin retry-tilasiirtymät; vastaanottajan todellinen retry-handoff ja myöhäisen toimituksen elinkaari kuuluvat vaiheeseen 10 (Toimituksen vastaanotto ja tietoturvaportti), eivät vaiheisiin 7–8.

**Jäljellä:** vain vaiheiden 10 ja myöhempien riippuvuuksien toteutus. Vastaanottajan retry-handoff ja myöhäisen toimituksen elinkaarikäsittely kuuluvat vaiheeseen 10. Vaiheen 6 live-hyväksyntä on todennettu issueiden #301–#306 toteutusmerkinnöissä; ulkoisen cronin kymmenen peräkkäistä ajoa onnistui. Tyhjä jono ei tuottanut tehtäväpyyntöä eikä raportointiajoa, eikä raportintuottajaa aktivoitu.

Viimeisin varmennettu täysi CI-ajo: **149 testiä läpäisi** (#46625993346). Testit kattavat myös yksittäisen virheellisen ehdokkaan ohittamisen, maintenance-triggerien kertakulutuksen, Git CAS -pushin onnistumisen, kilpailevan kirjoituksen hylkäämisen, fast-forward-tarkistuksen, retry_state-tilasiirtymät ja retry-määräajan ylityksen.

Esimerkkiaihe, esimerkin ylläpitotehtävä, lähteet ja manuaalipyynnöt pysyvät poissa käytöstä. Raportintuottajaa tai sen ajastusta ei muuteta tässä vaiheessa.

### Vaihe 7 – Yleiset v2-toimitus- ja tulossopimukset

**Tavoite:** määritellä ja validoida tracking-, production- ja maintenance-tehtävien yhteinen toimituksen ulkokuori, luokkakohtaiset tulokset sekä yleiset artefakti- ja julkaisupyynnöt.

V1:n tracking- ja maintenance-toimitukset säilyvät muuttumattomina. V2:n toimitusskeema #313 sekä run- ja tapahtumaskeemat #314 ovat valmiit ja testatut. Lähtörevisiot validoidaan run-snapshotia vasten; toimituscommitin SHA tallennetaan run-tietueeseen ja artefaktit varmennetaan polun, koon ja SHA-256-summan avulla. V2-sopimukset kattavat kaikki kolme tehtäväluokkaa, artefaktit, useat julkaisut ja append-only-tapahtumahistorian. Vastaanotto ja julkaisu ovat edelleen erillisiä toteutusvaiheita.

**Toteutettu:** yhteinen v2-toimitusskeema, kolme tehtäväluokkakohtaista tulosmallia, yleiset artefaktimanifestit, useat julkaisupyynnöt, toiminnallinen viittaustarkistin sekä positiiviset ja negatiiviset testit.

**Tila: valmis ja hyväksytty.** Suunnittelutiketti #312 sekä toteutustiketit #313–#314 on suljettu. Skeema- ja dokumentaatiotarkistukset onnistuivat.

**Tuotokset:** yleinen v2-toimitussopimus, luokkakohtaiset tulokset, artefakti- ja julkaisupyyntömanifestit sekä vastaanoton käyttöön soveltuvat validoijat.

**Riippuvuudet:** vaiheet 5–6 sekä v2-suunnittelutiketti #312. Seurantatehtävän RSS-vaatimuksia ei sovelleta production- tai maintenance-tehtävään.

### Vaihe 8 – Yleiskäyttöiset kanoniset ajotiedot ja tapahtumahistoria

**Tavoite:** toteuttaa v2-ajon pysyvä tietue, muuttumaton tapahtumahistoria ja kaikkien kolmen tehtäväluokan tilat sekä artefakti- ja julkaisutilat.

V1-run-tietueet säilyvät muuttumattomina. V2-malli erottaa tuottajan tuloksen, vastaanoton, hyväksynnän, muutokset, julkaisut ja ajon kokonaislopputilan; tarkempi malli on dokumentissa [v2-toimitus- ja ajotietosopimukset](v2-toimitus-ja-ajotietosopimukset.md).

**Toteutettu:** v2-run- ja event-skeemat, tracking-, production- ja maintenance-esimerkit, tilojen ja viittausten validointi sekä positiiviset ja negatiiviset testit.

**Tila: valmis ja hyväksytty.** Issue #314 on suljettu; CI:n v2-skeema- ja dokumentaatiotarkistukset onnistuivat.

**Tuotokset:** luotettava v2-ajohistoria, tapahtumaketju sekä artefakti- ja julkaisutilojen jäljitettävyys.

**Riippuvuudet:** vaiheet 5–7 ja v2-toimitussopimus.

### Vaihe 9 – Yleiskäyttöinen tuottajaprompti ja ohjeviittaukset

**Tavoite:** versioida yhteinen tuottajaprompti ja tehtäväpyynnön ohjeviittaukset kaikille kolmelle tehtäväluokalle.

**Toteutettu:** `aiheseurain-general-producer`-prompti versiossa 2.0.0, rekisteritietue `prompts/registry.json`-tiedostoon, promptien versionhallintaohjeen päivitys sekä tehtäväluokkien, revision-pinned syötteiden, v2-toimituspaketin ja laadunvarmistuksen toimintamalli.

**Tila: valmis.** Suunnittelutiketti #315 ja toteutustiketti #316 on suljettu. Prompti on tallennettu ja rekisteröity, mutta sitä ei ole aktivoitu. V1-promptia, ajastusta, käynnistyspromptia tai kohdekeskustelua ei muutettu. Promptin testauksen yhteydessä olemassa olevien esimerkkitestien sisältö tarkistettiin, mutta erillistä testiajoa ei vahvistettu.

**Tuotokset:** yksi muokattava yleinen tuottajaprompti ja tehtäväkohtaisten ohjeiden täsmälliset revisioviittaukset.

**Riippuvuudet:** v2-prompti perustuu vaiheiden 7–8 sopimuksiin. Promptien versionhallinnassa noudatetaan `prompts/README.md`-ohjetta. Ajastettuja tehtäviä tai kohdekeskusteluja ei muuteta.

### Vaihe 10 – Toimituksen vastaanotto ja tietoturvaportti

**Tila: toteutettu ja testattu.** Toteutustiketit #318–#321 sekä kokoava tiketti #317 on suljettu. Kanoninen säilytysmalli ratkaistiin issue [#322](https://github.com/mikknikk/aiheseurain/issues/322): `arkisto` on operatiivisen tilan kanoninen haara ja `inbox` sisältää käsittelemättömät paketit. Molemmat haarat on luotu instanssirepoon. V2-vastaanotto ja varoitusten hyväksyntä ovat manuaalisesti käynnistettäviä; v2-tuottajaa tai automaattista vastaanottoa ei ole aktivoitu.

Vaiheen GitHub-issuekokonaisuus:

| Issue | Aihe | Tila |
|---|---|---|
| [#317](https://github.com/mikknikk/aiheseurain/issues/317) | Vaiheen 10 kokoava seurantatiketti | Suljettu |
| [#318](https://github.com/mikknikk/aiheseurain/issues/318) | V2-vastaanoton orkestrointi ja ajotietueen tilasiirtymät | Suljettu; sisältyy 273 testin onnistuneeseen CI-ajoon |
| [#319](https://github.com/mikknikk/aiheseurain/issues/319) | Toimituspaketin eheysvalidointi ja tietoturvaportti | Suljettu; severity-luokitus, warning-hyväksyntä ja note-kirjaus toteutettu |
| [#320](https://github.com/mikknikk/aiheseurain/issues/320) | Käsiteltyjen toimitusten arkistointi ja inboxin tyhjennys | Suljettu; atominen arkistointi, takaisinluvun varmennus ja karanteeni toteutettu |
| [#321](https://github.com/mikknikk/aiheseurain/issues/321) | Retry-handoff ja myöhäisten toimitusten elinkaari | Suljettu; todellinen idempotentti retry, yritysraja ja määräaika kytketty vastaanottoon |
| [#322](https://github.com/mikknikk/aiheseurain/issues/322) | V2-tehtäväpyynnön ja kanonisen ajotilan säilytyspaikka | Ratkaistu ja suljettu |

**Ohjelmistorepoon lisätty ja viimeistelty:**
- `scripts/v2_receiver.py`: skeema- ja viittaustarkistus, lähtörevisioiden ja tehtäväluokan vastaavuus, paketin täydellisyys, artefaktien polku-/koko-/SHA-256-tarkistus, salaisuus- ja yksityiskenttien tunnistus, vaarallisten URL-skeemojen esto, JSON/XML/SVG-tarkistukset, löydösten vakavuusluokitus, ihmishyväksyntätilat, append-only-tapahtumat, retry-/myöhäisen toimituksen käsittely, atominen arkistointi ja takaisinluvun varmennus.
- `scripts/process_v2_inbox.py`: inbox-pakettien yhdistäminen täsmälliseen arkistohaaran run- ja tehtäväpyyntösnapshotiin, lukukelvottomien tai puutteellisten pakettien karanteeni, konfiguroitu idempotentti retry ja varmennettujen inbox-polkujen tyhjennys.
  - Checkout-juuret normalisoidaan absoluuttisiksi ennen polkuvertailuja, jotta GitHub Actionsin suhteelliset `inbox`- ja `archive`-hakemistot toimivat `safe_path`-tarkistuksen kanssa.
- `scripts/approve_v2_warning.py`: ihmisen approve/reject-päätöksen tarkistus ja tallennus kanoniseen run-tietueeseen ja tapahtumahistoriaan.
- `.github/workflows/receive-v2-instance.yml`: manuaalinen, uudelleenkäytettävä vastaanottotyönkulku; arkisto päivitetään CAS-suojatusti ennen inboxin tyhjennystä.
- `.github/workflows/approve-v2-warning-instance.yml`: manuaalinen varoitushyväksynnän uudelleenkäytettävä työnkulku; päätös julkaistaan arkistohaaraan CAS-suojatusti.
- `tests/test_v2_receiver.py`, `tests/test_run_event_v2.py`, `tests/test_schemas.py` ja `tests/test_reusable_workflow.py`: vastaanoton, löydösten, hyväksynnän, hylkäyksen, arkistoinnin, karanteenin, CAS-järjestyksen, retry-yritysten, määräajan, pysyvän virheen ja myöhäisten toimitusten testit.

**Instanssirepoon lisätty:**
- `.github/workflows/receive-v2.yml`: manuaalinen `workflow_dispatch`-käynnistyspiste, joka käyttää täsmälliseen ohjelmistorevisioon kiinnitettyä vastaanottotyönkulkua.
- `.github/workflows/approve-v2-warning.yml`: manuaalinen approve/reject-käynnistyspiste, joka tallentaa päätöksen alkuperäiseen ajoon.
- Molemmat työnkulut ovat manuaalisia; niissä ei ole `push`- tai `schedule`-triggeriä.

**Toteutuksen rajat ja toimintaperiaatteet:**
- Critical/high-löydökset estävät hyväksynnän. Warning-löydös jättää toimituksen vastaanotetuksi mutta hyväksymättömäksi, luo `approval_requested`-tapahtuman ja vaatii ihmisen päätöksen. Note kirjataan run-tietueeseen eikä se yksin estä hyväksyntää.
- Ihmispäätös tarkistaa toimituksen sisältötiivisteen ja tallentaa hyväksyjän, ajan, revision sekä append-only `approval_granted`- tai `approval_rejected`-tapahtuman. Hylättyä toimitusta ei merkitä hyväksytyksi.
- Lukukelvoton metadata, puuttuva manifesti, puuttuva/virheellinen run-viite tai puuttuva tehtäväsnapshot arkistoidaan `quarantine/`-polkuun alkuperäispaketin kanssa. Karanteenin koko- ja tiedostorajat noudattavat vastaanoton rajoja. Symbolinen linkki tai rajan ylitys pysäyttää käsittelyn ja jättää inboxin koskemattomaksi.
- Arkistointi kirjoitetaan atomisesti, luetaan takaisin ja varmennetaan. Inboxista poistetaan vain varmennetut polut ja vasta arkistohaaran CAS-pushin jälkeen. Arkistoinnin osittainen epäonnistuminen, readback-virhe tai CAS-konflikti ei tyhjennä inboxia.
- Retry koskee vain tilapäisiä ja idempotentteja vastaanotto-/validointi-/arkistointitoimintoja. Yritysrajat, viiveet ja määräajat luetaan tehtävän snapshotista. Retry käyttää samaa `run_id`-tunnistetta; yritysrajan täyttyminen kirjataan epäonnistuneeksi ajoksi ja määräajan ylitys timeout-tilaksi. Pysyvä virhe ei käynnistä retryä eikä inbox-pakettia poisteta.
- Myöhäisen toimituksen hyväksyntä alkuperäiselle ajolle säilyttää aiemmat timeout-/expired-tapahtumat eikä liitä tulosta uudempaan ajoon. Uudempi saman seuranta-yhdistelmän ajo estää vanhan toimituksen liittämisen.
- A16:n koko julkisen repositorion, Git-historian, riippuvuuksien ja lopullisten julkaisuartefaktien kattava tarkistus on edelleen pakollinen ennen julkaisua vaiheessa 11. Vaiheen 10 toimituspaketin sisältöportti ei korvaa sitä.
- V1:n nykyinen jono, ulkoinen cron, ajastus, v1-promptit ja kohdekeskustelu pysyvät muuttumattomina. V2-tuottajapromptia ei ole otettu käyttöön. `main`-haaraan ei tässä vaiheessa julkaista toimituspaketteja tai run-historiaa.

**Testaus ja varmennus:** ohjelmistorepon GitHub Actions -ajo [#46827665248](https://github.com/mikknikk/aiheseurain/actions/runs/46827665248) commitissa `c69a463b9e70c09375563759aee13530e5023bb5` onnistui: 273 yksikkö- ja sopimustestiä läpäisi, JSON Schema -tarkistus onnistui ja instanssin perustietojen validointi onnistui. Tikettien muutoksen laajuiset testit sisältyvät samaan CI-kokonaisuuteen; testejä ei siirretty erillisiksi toteutustiketeiksi.

**Riippuvuudet:** vaiheet 7–9 sekä vaiheen 6 retry-sopimus (#305). Kanonisen tilan säilytysmalli #322 on ratkaistu ja suljettu. A16:n julkaisuvaiheen kokonaisportti kuuluu vaiheeseen 11.

#### A16 – Julkaisua edeltävän tietoturvaportin toteutus

A16 on hyväksytty tietoturvamalli, ei uusi numeroitu toteutusvaihe. Sen tekninen toteutus on erotettu kolmelle issueille, ja se on pakollinen portti ennen ensimmäistä todellista V2-julkaisua:

| Issue | Aihe | Riippuvuus |
|---|---|---|
| [#330](https://github.com/mikknikk/aiheseurain/issues/330) | Julkisen instanssirepositorion ja koko Git-historian skannaus, julkisten polkujen allowlist sekä tietoluokkien tunnistus | A16:n hyväksytty suunnittelumalli |
| [#331](https://github.com/mikknikk/aiheseurain/issues/331) | Ohjelmisto- ja instanssirepositorion riippuvuuksien sekä GitHub Actions -työnkulkujen tietoturvatarkistus | A16:n hyväksytty suunnittelumalli; voidaan toteuttaa rinnakkain #330:n kanssa |
| [#332](https://github.com/mikknikk/aiheseurain/issues/332) | Lopullisten julkaisuartefaktien tarkistus ja kaikkien A16-tarkistusten kytkentä julkaisua estäväksi portiksi | #330, #331 ja vaiheen 11 julkaisuketju (#328) |

#330 ja #331 on toteutettu ja suljettu. Viimeisin todellinen instanssiauditointi [46902024955](https://github.com/mikknikk/aiheseuranta/actions/runs/46902024955) tarkisti kaikki kolme instanssihaaraa: 679 committia, 17 949 puupolkua ja 335 yksilöllistä blobia; estäviä löydöksiä ei ollut. Molempien repositorioiden riippuvuus- ja Actions-määritystarkistus läpäisi, eikä pip-audit löytänyt tunnettuja haavoittuvuuksia kummastakaan Python-vaatimusmanifestista. Instanssirepon `publish-pages.yml` ja `security-audit.yml` on kiinnitetty ohjelmistorevision `2cef5ef2fd200a2368a7ccd0fb362792717ed275` toteutukseen. A16:n 41 kohdennettua testiä läpäisi ajossa [46901423261](https://github.com/mikknikk/aiheseurain/actions/runs/46901423261), ja koko ohjelmistorepositorion 385 yksikkö- ja sopimustestiä läpäisi ajossa [46901423444](https://github.com/mikknikk/aiheseurain/actions/runs/46901423444). Toteutus, testit ja rajaukset on kuvattu dokumentissa [A16 – tietoturvatarkistus](a16-security-audit.md).

#332 on toteutettu ja suljettu. Julkaisutyönkulku suorittaa ennen main-kirjoitusta koko kolmen instanssihaaran Git-historian skannauksen, molempien repositorioiden riippuvuus- ja Actions-määritystarkistukset, pip-auditin sekä lopullisten staging-payloadien tiiviste- ja sisältötarkistukset. Onnistunut tulos kirjataan kanoniseen `publication_validated`-tapahtumaan ja sidotaan julkaisutunnisteeseen, ohjelmisto- ja instanssirevisioihin, haarojen kärki-SHA-tunnisteisiin, tarkistusraportteihin ja lopulliseen tiedostotiivisteeseen. Haarojen muutokset tarkistetaan ennen main-kirjoitusta, ja CAS estää vanhentuneeseen main-revisioon kirjoittamisen. Pages-artifakti tarkistetaan uudelleen täsmällisen tiedostojoukon ja SHA-256-tiivisteiden avulla; tulos kirjataan ennen Pages-artifaktin latausta ja deployta. RSS:n useat samaan polkuun kohdistuvat julkaisut sidotaan lopullisen aggregaattitiedoston tiivisteeseen. Toteutus ja rajaukset on kuvattu dokumentissa [A16 – tietoturvatarkistus](a16-security-audit.md).

A16-portin toteutus ei itsessään hyväksy ensimmäistä V2-julkaisua eikä aktivoi tuottajaa tai automaattista vastaanottoa. Portti on kytketty työnkulkuun, mutta sen todellinen suoritus aidolla hyväksytyllä V2-toimituksella odottaa ensimmäistä tällaista toimitusta. #323 sekä #328–#329 pysyvät avoimina, kunnes ensimmäinen aito arkistossa hyväksytty V2-julkaisu on varmennettu julkisesta Pages-osoitteesta. V1:n jonoa, cronia, ajastuksia, prompteja tai kohdekeskustelua ei muutettu.

### Vaihe 11 – Yleinen julkaisukerros ja formaattiadapterit

**Tila: valmis ja hyväksytty 3.12.2026.** Kokoava issue #323 sekä #328 ja #329 on suljettu aidon arkistossa hyväksytyn V2-julkaisun julkisen Pages-varmennuksen ja järjestelmätason testinäytön perusteella.

**Tavoite:** julkaista vain hyväksytyt artefaktit tehtävän eksplisiittisten julkaisupyyntöjen ja instanssin julkaisukohteiden mukaisesti. Julkaisumuoto ei määräydy tehtävätyypin nimestä. V1:n vähimmäismallit ovat tyypitetty JSON-aineisto, itsenäinen HTML-julkaisu ja RSS-adapteri; JSON-aineisto ei ole automaattisesti julkinen julkaisu.

Vaiheen kokoava issue on [#323](https://github.com/mikknikk/aiheseurain/issues/323). Sen alitehtävät ovat:
- [#324](https://github.com/mikknikk/aiheseurain/issues/324): eri haaroihin jakautuvan julkaisun johdonmukaisuus- ja palautumismalli;
- [#325](https://github.com/mikknikk/aiheseurain/issues/325): yleinen julkaisukerros, julkaisutietue, adapterien reititys ja JSON-artefaktien käsittely;
- [#326](https://github.com/mikknikk/aiheseurain/issues/326): itsenäinen HTML-julkaisuadapteri;
- [#327](https://github.com/mikknikk/aiheseurain/issues/327): RSS-julkaisuadapteri ja muuttumaton syötehistoria;
- [#328](https://github.com/mikknikk/aiheseurain/issues/328): GitHub Pages -julkaisun orkestrointi ja julkisen sisällön varmennus;
- [#329](https://github.com/mikknikk/aiheseurain/issues/329): vaihe 11 kattavat integraatio-, idempotenssi- ja palautumistestit.

Keskeiset tehtäväkokonaisuudet:
- yleinen adapterirajapinta ja julkaisupyynnön yhdistäminen artefakteihin ja kohdemääritykseen;
- usean artefaktin ja usean julkaisukohteen käsittely;
- tyypitettyjen JSON-artefaktien validointi ja säilytys ilman oletusarvoista julkista julkaisemista;
- HTML- ja RSS-julkaisujen muodostus sekä formaattikohtainen validointi;
- idempotenssi, GUID-yksilöllisyys, kaksoisjulkaisun esto ja muuttumaton julkaisuhistoria;
- korjauspäivitysten ja historian säilyttämisen säännöt;
- GitHub Pages -rakennuksen, julkaisun ja julkisen sisällön varmennus;
- julkaisun epäonnistumisen, osittaisen onnistumisen ja uudelleenyrityksen käsittely.

**Yleinen julkaisukerros (#325), HTML-adapteri (#326) ja RSS-adapteri (#327) valmiit:** tehtäväpyynnön resolved_config sisältää julkaisukohteiden snapshotin ja artefaktityyppien inline-JSON-skeemat. Julkaisukerros validoi hyväksytyn toimituksen, kohteet ja artefaktiviittaukset, tarkistaa JSON-artefaktit tyypitettyä skeemaa vasten ja reitittää pyynnöt adapterirekisterin kautta. Adapteri saa vain rajatun julkisen kontekstin ja valittujen artefaktien sisällöt, ei run/task-objekteja tai toimituksen sisäisiä polkuja. Kohdeasetukset ja payload skannataan salaisuuksien varalta, sisäiset polut ja tyhjät payloadit hylätään. Julkaisuyksikön content_digest erotetaan aggregaattitiedoston payload_digest-arvosta, jotta RSS-syötteen rinnakkaiset lisäykset voidaan yhdistää uudelleen samalla GUIDilla. Adapteri muodostaa payloadin, mutta ei kirjoita Git-haaroihin; pysyvän julkaisuaieen tallennus ja haarojen orkestrointi pysyvät erillisinä. JSON-artefaktit eivät ole julkisia ilman eksplisiittistä julkaisupyyntöä.

**Arkkitehtuurin ennakkoehto ratkaistu (#324):** kanoninen ajotila säilyy arkisto-haarassa, käsittelemättömät toimitukset inbox-haarassa ja julkiset julkaisut main-haarassa. Julkaisuaie, sisältötiiviste ja RSS:n UUIDv4-GUID kirjataan ensin arkistoon; sen jälkeen main-sisältö kirjoitetaan ja luetaan takaisin; lopuksi arkiston julkaisutietue viimeistellään main-commitin SHA:lla. Pagesin valmistuminen ja julkinen URL varmennetaan erikseen. Molempien haarojen kirjoitukset ovat atomisia vain haarakohtaisesti. CAS-konfliktit, epäselvät commit-vastaukset, osittainen onnistuminen ja saman julkaisun idempotentti palautuminen on määritelty toteutussuunnitelmassa ja v2-sopimuksessa.

**Pages-orkestrointi (#328) ja automaattinen käynnistys:** ulkoinen Linux-cron käynnistää 15 minuutin välein vain instanssin `orchestrate-v2.yml`-työnkulun. Orkestroija suorittaa jonotarkistuksen, vastaanoton ja Pages-julkaisun järjestyksessä; myöhempi vaihe käynnistyy vain edellisen onnistuttua. Tyhjä julkaisujono päättyy ilman julkisia kirjoituksia tai Pages-deployta. GitHub Actionsin omaa `schedule`-triggeriä ei käytetä. Erillinen manuaalinen Pages-työnkulku säilyy vahvistettuna palautumisreittinä. Julkaisuketju tallentaa intentiot ensin arkistoon, kirjoittaa julkiset payloadit vasta tämän jälkeen `main`-haaraan, kirjaa main-commitin SHA:n arkistoon, rakentaa sallitun sisältölistan ja julkaisee Pagesiin. Julkinen sivusto ei sisällä yksityistä tarkistusmanifestia. Julkaisun tila merkitään valmiiksi vasta julkisen URL:n SHA-256-varmennuksen jälkeen. Epäonnistunut Pages-yritys jättää saman julkaisun uudelleenyrityskelpoiseksi. V2-tuottajaa ei vielä käynnistetä orkestroinnista.

**Ensimmäisen julkaisuyrityksen havainto ja korjaus:** 2.12.2026 käynnistetty ajo epäonnistui valmisteluvaiheessa, koska `prepare_v2_publications.py` ei löytänyt `scripts`-pakettia suorituksen työhakemiston vuoksi. Ohjelmistorepon commit `d77f84f` korjasi moduulihakupolun ja lisäsi ulkoisesta työhakemistosta käynnistämisen regressiotestin. Käyttäjän käynnistämä uusintatyönkulku [46878128986](https://github.com/mikknikk/aiheseuranta/actions/runs/46878128986) valmistui onnistuneesti, mutta julkaistavaa aineistoa ei löytynyt; siksi julkista kirjoitusta tai Pages-deployta ei tehty. Varsinainen julkaisusisällön ja julkisen URL:n varmennus odottaa ensimmäistä hyväksyttyä julkaisupyyntöä.

**Käyttöönottotoimi:** ennen ensimmäistä todellista Pages-julkaisua instanssirepon omistajan on asetettava GitHub-repositorion Settings → Pages → Build and deployment → Source -arvoksi **GitHub Actions**. Asetus on kertaluonteinen. Sen jälkeen julkaisu käynnistyy automaattisesti 15 minuutin välein, kun arkistossa on hyväksytty julkaisu. Tämä ei käynnistä V2-tuottajaa eikä automaattista vastaanottoa.

**Tuotokset:** validoitu, idempotentti, palautuva ja varmennettu yleinen julkaisuketju sekä ensimmäiset formaattiadapterit.

**Riippuvuudet:** vaiheet 7, 8 ja 10. A16:n laaja julkisen repositorion, Git-historian, riippuvuuksien ja lopullisten julkaisuartefaktien tarkistus on erillinen ennen julkaisua suoritettava portti.

### Vaihe 12 – ChatGPT-tuottajan käynnistys ja tehtävän elinkaari

**Tila: V2-tuottajan käynnistysmalli, tehtäväjono, vastaanotto, julkaisu ja terminaaliarkistointi on toteutettu ohjelmistorepossa ja automatisoidusti testattu.** Pysyvä ChatGPT-käynnistin hakee jokaisella ajolla repositorion ajantasaisen käynnistysohjekäsikirjan, joten ohjeiden muutokset eivät vaadi ajoitetun tehtävän promptin päivittämistä. Yleinen tuottajaprompti luetaan ohjelmistorepon `prompts/producer/current.txt`-tiedostosta `main`-haarasta; se ohjaa lukemaan aktiivisen tehtävän suoraan `data/producer/tehtava.json`-tiedostosta. Jonottavat ehdokkaat säilytetään data/producer/tehtavajono/-hakemistossa. Runin task_request.revision yksilöi tehtävän muuttumattoman Git-version.

Aiempi aktiivisen tehtävän manifesti ja main-haaran run-kohtainen tehtäväsnapshot-hakemisto on poistettu uudesta toteutusmallista. Tehtävän arkistointi säilyttää run-kohtaisen kopion polussa tasks/{run_id}/task.json vasta terminaalitilassa. Vastaanotto, julkaisukerros, operatiivisen tilan päivitys ja archive-first-arkistointi lukevat aktiivisen tehtävän vakionimisestä tiedostosta tai terminaalisen tehtävän arkistosta. Jonotuksen kahden CAS-vaiheen palautus säilyy, koska runin täytyy viitata tehtävän sisältävään commit-revisioon.

Automaattinen päästä päähän -testi käy synteettisellä testitehtävällä läpi tehtävän luonnin, inbox-toimituksen, vastaanoton, HTML-julkaisun, Pages-buildin ja terminaaliarkistoinnin 13 tarkistuspisteessä. Vastaanoton, retryjen, duplikaattien, konfliktien, hylkäysten ja arkistoinnin palautumisen erilliset testit täydentävät sitä. Testit ja CI ovat läpäisseet. Instanssin työnkulut käyttävät nyt ohjelmistorepon `main`-haaraa; erillinen ohjelmistokiinnitys ja sen ylläpitomekanismit on poistettu. Tehtävä- ja ajotietojen `software_revision` säilyy automaattisena jäljitettävyystietona. ChatGPT:n ajoitetun tehtävän luonti ja todellinen tuotantopilotti siirretään myöhempään, erikseen hyväksyttävään V2-käyttöönottoon. Jäkälätehtävää ei tarvita tämänhetkisen automaattisen testauksen aineistoksi.

**Tavoite:** käynnistää V2-tuottaja ChatGPT:n ajoitetusta tehtävästä ja viedä yksittäisen tehtävän elinkaari turvallisesti tehtävän löytämisestä tuotantotyöhön, inbox-toimitukseen, vastaanottoon, arkistointiin, julkaisuun ja kanoniseen päättymiseen.

Keskeiset tehtäväkokonaisuudet:
- pysyvä ChatGPT-käynnistin, joka hakee muuttuvat käynnistysohjeet repositoriosta;
- yleinen tuottajaprompti `prompts/producer/current.txt`, jota ei kiinnitetä tehtäväkohtaiseen ohjelmistorevisioon;
- aktiivisen tehtävän vakioniminen tiedosto data/producer/tehtava.json;
- pysyvä jonoehdokashakemisto data/producer/tehtavajono/ ja sen skeema;
- run-/event-tilan kaksivaiheinen CAS-tallennus ilman aktiivisen tehtävän manifestia;
- tuottajan, inbox-toimituksen, vastaanoton, arkistoinnin ja julkaisun erilliset tilat ja append-only-tapahtumat;
- keskeytysten, rinnakkaisajojen, duplikaattien, aikakatkaisujen, hylkäysten ja teknisten retryjen turvallinen käsittely;
- yksi todellinen päästä päähän -pilotti julkisen sisällön SHA-256-varmennukseen ja tehtävän kanoniseen päättymiseen asti.

**Tärkeä toimintaraja:** tuottajan käynnistää ChatGPT:n ajoitettu tehtävä, jota ei ole vielä luotu. Tämä vaihe ei luo ajastettua tehtävää eikä muuta minkään olemassa olevan ajastuksen aikataulua, aikavyöhykettä, asetuksia tai kohdekeskustelua.

**Tuotokset:** pysyvä ChatGPT-käynnistin ja `main`-haarasta haettavat käynnistysohjeet, yksi muokattava yleinen tuottajaprompti, vakioniminen aktiivinen tehtävätiedosto, pysyvä ehdokasjono, turvallinen vastaanotto- ja arkistointiketju sekä varmennettu tuotantopilotti.

**Riippuvuudet:** vaiheet 5–11, erityisesti tehtäväpyyntö-, run/event-, toimitus-, vastaanotto- ja julkaisusopimukset. Vaihe on edellytys älykkään ylläpidon vaiheelle 13.

### Vaihe 13 – Älykäs ylläpito ja ihmisen hyväksyntä

**Tavoite:** toteuttaa ylläpitotehtävien ehdotus-, hyväksyntä-, toteutus- ja varmennusketju.

Mahdolliset tehtäväkokonaisuudet:
- ylläpitotehtävien käynnistys ja ehdotusten tietomalli;
- ehdotuksen kohdistaminen täsmälliseen revisioon;
- ihmisen hyväksyntää vaativien muutosten tunnistaminen ja odotustila;
- hyväksytyn muutoksen toteutus ja tuloksen varmennus;
- hylkäyksen, vanhentuneen ehdotuksen ja epäonnistumisen käsittely;
- ylläpitotehtävien tapahtumahistoria ja Valvomon tarvitsemat tiedot;
- automaattisten ja hyväksyntää vaativien toimien erottavat testit.

**Tuotokset:** jäljitettävä ylläpidon työnkulku, jossa hyväksyntää vaativat muutokset eivät siirry käyttöön ilman ihmisen päätöstä.

**Riippuvuudet:** vaiheet 6–10. Ensimmäisessä versiossa PR on vapaaehtoinen katselmointiväline; haarasuojausta tai teknisesti pakotettua hyväksyntäporttia ei toteuteta. Codexin GitHub-identiteetin erillinen tarkistus ei kuulu ensimmäiseen versioon.

### Vaihe 14 – Etusivu ja Valvomo

**Tavoite:** toteuttaa yhteinen käyttöliittymärunko, instanssiriippumaton Etusivu ja Valvomon näkymät.

Mahdolliset tehtäväkokonaisuudet:
- käyttöliittymän yhteinen rakenne, navigaatio ja saavutettavat peruskomponentit;
- instanssiriippumaton Etusivu;
- Valvomon tehtävä- ja seurantakokonaisuuksien näkymä;
- ajojen, tilojen ja tapahtumahistorian näkymä;
- jonon, määräaikojen ja virhetilanteiden näkymä;
- lähderekisterin sekä lähdekohtaisten avaus- ja käyttötilastojen näkymä;
- ylläpitotehtävien historian ja hyväksyntätilanteen näkymä;
- lataus-, tyhjä-, virhe- ja osittaisen tiedon tilat;
- responsiivisuus-, näppäimistö- ja käyttöliittymätestit.

**Tuotokset:** dokumentoitua tietoa käyttävä Etusivu ja Valvomo.

**Riippuvuudet:** käyttöliittymän tietotarpeiden osalta vaiheet 3, 8, 10 ja 13. Toteutus voidaan jakaa näkymäkohtaisiin tiketteihin, mutta yhteinen runko ja tietosopimukset on sovittava ensin.

### Vaihe 15 – Lukija ja saavutettavuus

**Tavoite:** toteuttaa Lukija, joka pystyy lukemaan Aiheseuraimen tuottamat ja julkisiksi lukuaineistoiksi määritellyt julkaisut tiedostomuodosta riippumatta, sekä varmistaa käyttöliittymien saavutettavuus.

Mahdolliset tehtäväkokonaisuudet:
- RSS-syötteiden ja RSS-itemien yhteensopivuuden testaus;
- itsenäisten HTML-julkaisujen avaaminen ja esittäminen Lukijan sisällä;
- rakenteisen JSONin esittäminen luettavana sisältönä silloin, kun se on määritelty julkiseksi lukuaineistoksi;
- formaatin tunnistaminen ja formaattikohtaisten lukijoiden/adapterien laajennettava rakenne;
- muiden Aiheseuraimen tuottamien tiedostomuotojen tuen lisääminen niiden tullessa käyttöön;
- sisäisten toimituspakettien ja arkistoaineistojen rajaaminen Lukijan ulkopuolelle;
- pitkien raporttien, lähdelinkkien ja metatietojen esitystapa;
- käyttöliittymien semanttinen rakenne ja otsikkohierarkia;
- näppäimistökäyttö, näkyvä fokus, kontrastit ja tekstivastineet;
- responsiivisuus ja zoomaus;
- automaattiset saavutettavuustarkistukset sekä soveltuvat manuaaliset testit;
- testaamatta jäävien manuaalisten tarkistusten kirjaaminen erillisiin backlog-tehtäviin.

**Tuotokset:** toimiva monimuotoinen Lukija ja dokumentoidut saavutettavuustarkistukset.

**Riippuvuudet:** julkaisumuotojen osalta vaihe 11; käyttöliittymien osalta vaihe 14. WCAG-tasoa ei väitetä saavutetuksi ilman asianmukaista testausta.

### Vaihe 16 – Integraatio-, palautumis- ja kokonaisuustestit

**Tavoite:** todentaa koko ohjelmiston toiminta yhdessä ohjelmisto- ja instanssirepositorion kanssa.

Mahdolliset tehtäväkokonaisuudet:
- päästä päähän -testit tehtävän valinnasta julkaisuun;
- tracking-, production- ja maintenance-tehtäväluokkien erilliset sekä yhteiset integraatiotestit;
- virheellisten, myöhäisten, toistuvien ja keskeytyneiden toimitusten testit;
- jonon, määräaikojen ja uudelleenyritysten palautumistestit;
- RSS-historian, ajotietojen ja tapahtumahistorian eheyden testit;
- ohjelmisto- ja instanssirevision kiinnityksen testaus;
- GitHub Actions -oikeuksien, riippuvuuksien ja tietoturvaporttien tarkistus;
- dokumentaation, skeemojen, linkkien ja määritysten kokonaisjohdonmukaisuuden katselmointi;
- käyttöliittymien selaimessa tehtävä tarkistus soveltuvin osin.

**Tuotokset:** dokumentoitu näyttö ensimmäisen version hyväksyttyjen toimintojen yhteentoimivuudesta ja palautumisesta.

**Riippuvuudet:** vaiheet 2–15. Yksittäisten toteutusten yksikkö-, muutoksen laajuiset integraatio-, negatiiviset ja regressiotestit tehdään niiden omien toteutustikettien yhteydessä. Vaiheen 15 erilliset tiketit kattavat järjestelmätason testikokonaisuudet, kuten päästä päähän -testauksen, laajan palautumis- ja tietoturvavarmennuksen sekä kokonaisuuden integraatiotestauksen. Tässä vaiheessa ei paikata aiemmista toteutustiketeistä puuttuvia perustason testejä.

### Vaihe 17 – V1:n jatkon arviointi V2:n käyttöönoton jälkeen

**Tavoite:** tehdä vasta V2:n kokonaisvaltaisen testauksen ja todellisen instanssikäyttöönoton jälkeen perusteltu päätös V1:n varalla pitämisestä, mahdollisesta viimeistelystä tai käytöstä poistamisesta.

Mahdolliset tehtäväkokonaisuudet:
- V1:n todellisen toimintakunnon, riippuvuuksien ja palautumiskyvyn arviointi;
- V1:n varalla pitämisen hyötyjen ja ylläpitokustannusten vertailu;
- tarvittaessa V1:n rajatun viimeistelyn tarpeen ja hyväksymiskriteerien määrittely;
- mahdollisen siirtymän, historian säilyttämisen ja palautumissuunnitelman arviointi;
- käyttäjän erillinen päätös jatkotoimista ennen V1:n muuttamista tai käytöstä poistamista.

**Tuotokset:** dokumentoitu päätös V1:n jatkosta. Siirtymäsuunnitelma tai V1:n viimeistelytyöt laaditaan vain, jos niille on erillinen hyväksyntä.

**Riippuvuudet:** V2:n vaihe 16, A16:n julkaisua edeltävä tarkistus sekä V2:n todellinen instanssikäyttöönotto ja sen toiminnan seuranta. Tämä vaihe ei ole lupa muuttaa V1:n automaatioita, ajastuksia, ohjeita tai kohdekeskusteluja.

## 3. Vaiheiden väliset riippuvuudet ja rinnakkaisuus

Pääasiallinen etenemispolku on:

1. Perustan varmistaminen.
2. Instanssin perustiedot ja yhteisen ohjelmiston käyttö.
3. Instanssin määritykset ja rekisterit.
4. Skeemat ja validoinnit.
5. Tehtäväpyynnön tietosopimus.
6. Jono ja suoritusohjaus.
7. Toimitus- ja tulossopimukset.
8. Ajotiedot ja tapahtumahistoria.
9. Raportintekijän perusprompti ja ohjeviittaukset.
10. Vastaanotto ja tietoturvaportti.
11. Yleinen julkaisukerros ja formaattiadapterit.
12. ChatGPT-tuottajan käynnistys ja tehtävän elinkaari.
13. Älykäs ylläpito.
14. Etusivu ja Valvomo.
15. Lukija ja saavutettavuus.
16. Integraatio-, palautumis- ja kokonaisuustestit.
17. V1:n jatkon arviointi V2:n käyttöönoton jälkeen.

Luettelo kuvaa riippuvuuksien päälinjaa, ei sitä, että kaikki vaiheet olisivat täysin peräkkäisiä. Esimerkiksi promptien valmistelua voidaan tehdä rinnakkain muiden tietosopimuksiin perustuvien töiden kanssa, ja käyttöliittymän runkoa voidaan valmistella ennen kaikkien näkymien taustatietojen valmistumista. Rinnakkaisuus sallitaan vain, kun työn tarvitsemat tietosopimukset ja riippuvuudet ovat riittävän vakaat.

Vaiheiden väliset rajapinnat tarkistetaan ennen rinnakkaisten töiden aloittamista. Jos toteutus paljastaa hyväksyttyyn arkkitehtuuriin vaikuttavan ristiriidan, työ keskeytetään kyseisen päätöksen osalta ja suunnitteluratkaisu käsitellään ennen tikettien tai toteutuksen muuttamista.

## 4. Kaikkia vaiheita koskevat läpileikkaavat vaatimukset

Seuraavat asiat eivät ole yksi erillinen loppuvaiheen työpaketti, vaan ne huomioidaan jokaisessa soveltuvassa vaiheessa:

- **Tietosopimukset ja skeemat:** rakenteet, versiot, validointi, viittausten eheys ja virhetilanteet.
- **Testaus:** jokaisen toteutustiketin yhteydessä suunnitellaan, toteutetaan ja suoritetaan muutoksen edellyttämät yksikkö-, integraatio-, negatiiviset, palautumis- ja regressiotestit. Testit ja niiden tulokset kuuluvat toteutustiketin hyväksymiskriteereihin. Laajat järjestelmätason testikokonaisuudet käsitellään erillisinä tiketteinä.
- **Tietoturva:** vähimmät tarvittavat oikeudet, SHA-kiinnitykset, salaisuuksien käsittely ja pakolliset vastaanottotarkistukset.
- **Jäljitettävyys:** ohjelmisto-, instanssi-, tehtävä- ja ajorevisiot sekä muuttumaton tapahtumahistoria.
- **Aikavyöhykkeet:** instanssin yleinen IANA-aikavyöhyke, paikallinen ISO 8601 -esitystapa ja oikeat UTC-offsetit.
- **Saavutettavuus:** selkeä suomenkielinen sisältö, semanttinen rakenne, näppäimistökäyttö ja soveltuvat automaattiset sekä manuaaliset tarkistukset.
- **Dokumentaatio:** toteutuksen ja dokumentaation pitäminen samassa muutoksessa; linkkien, esimerkkien ja ristiviittausten tarkistus.
- **Ylläpidettävyys:** uudet skriptit kommentoidaan suomeksi kehityskäytäntöjen mukaisesti, ja ylläpitäjälle vaikeat ratkaisut selitetään.
- **Kehitysympäristön rajaus:** ensimmäinen versio pysyy kehitysvaiheessa; haarasuojausta tai vakavan tuotantokäytön julkaisuprosessia ei lisätä tämän kartan perusteella.

## 5. Milloin työpaketista muodostetaan GitHub-tiketit?

Ennen kunkin vaiheen tikettien luontia tehdään seuraava tarkistus:

1. Varmistetaan, että kaikki edeltävän vaiheen hyväksymiskriteerit täyttyvät.
2. Luetaan toteutussuunnitelman kyseinen osio ja siihen liittyvät tietosopimus- ja ohjedokumentit.
3. Tarkistetaan, mitä työpaketin osia on jo toteutettu tai katettu olemassa olevilla issueilla.
4. Jaetaan jäljellä oleva työ itsenäisesti toteutettaviin ja testattaviin kokonaisuuksiin.
5. Määritellään issueiden väliset riippuvuudet ja mahdolliset rinnakkaiset työt.
6. Kirjataan jokaiselle issuelle konkreettinen lopputulos ja todennettavat hyväksymiskriteerit.
7. Valitaan yksi komponentti-, prioriteetti- ja tilalabel kehityskäytäntöjen mukaisesti.
8. Luodaan tiketit ohjelmistorepoon ja tarkistetaan, että GitHub Projectin synkronointi välittää niiden labelit oikein.

Vaihetta ei aloiteta ennen kuin sen toteuttamiseen tarvittavat tiketit ja riippuvuudet ovat riittävän täsmällisiä. Koko myöhempien vaiheiden tikettijonoa ei kuitenkaan lukita etukäteen.

## 6. Jatkokehityksen keskitetty rekisteri

Kaikki myöhempään kehitykseen siirretyt ominaisuudet ja niiden tila kootaan dokumenttiin [Aiheseuraimen jatkokehitysrekisteri](jatkokehitysrekisteri.md). Tehtäväkartassa ei ylläpidetä rinnakkaista ominaisuusluetteloa. Yksittäisen ominaisuuden yksityiskohtaiset arkkitehtuuriperiaatteet voivat edelleen olla aihekohtaisissa suunnitteludokumenteissa, joihin rekisteri linkittää.

Rekisterin kohteet eivät ole automaattisesti toteutusvaiheita tai GitHub-issueita. Toteutuksen valmistelu, priorisointi, hyväksyntä ja tikettien muodostaminen tehdään erikseen kyseisen työn tullessa ajankohtaiseksi.

## 7. Rajaukset

Tämä tehtäväkartta ei:
- muuta hyväksytyn toteutussuunnitelman sisältöä tai vaiheiden järjestystä;
- luo automaattisesti GitHub-issueita myöhemmistä vaiheista;
- käynnistä vaihetta 3 ennen vaiheen 2 hyväksyntää;
- oikeuta nykyisten automaatioiden, ajastusten, ohjeiden tai kohdekeskustelujen muuttamiseen;
- ota käyttöön haarasuojausta, pakollista PR-hyväksyntää tai vakavan tuotantokäytön menettelyjä;
- muuta myöhempiin versioihin rajattuja ominaisuuksia ensimmäisen version vaatimuksiksi.

- **0.1.93 – 3.12.2026:** korjattiin jäkälätutkimuksen hyväksytyn toimituksen HTML-esitysmuoto. Alkuperäinen arkistoitu toimitus säilytettiin muuttumattomana; uusi toimitus `7e6a4b91-2d38-4f75-9c10-8a2b6d4e5f70` sisältää saman raporttisisällön HTML-fragmenttina sekä alkuperäisen lähde- ja väiteaineiston. Uusi toimitus viittaa korvaamaansa toimitukseen `a4f0e2d1-7b6c-4a9e-8d3f-5c1b2a7e9f40` ja odottaa automaattisen vastaanotto- ja julkaisuketjun käsittelyä. Yleiskäyttöisen tuottajapromptin v2.0.3 lisäsi HTML-julkaisujen fragmenttimuodon ja turvalliset elementtirajat; rekisterin kanoninen versio päivitettiin. Aiemman tehtävän muuttumatonta promptisnapshotia tai V1:n ajastusta ei muutettu.

## 8. Muutoshistoria

- **0.1.121 – 3.12.2026:** täsmennettiin vaiheen 12 V2-tehtävien säilytysmalli: jonossa ja käsittelyssä olevat tehtävät, runit ja tapahtumat kuuluvat `main`-haaran V2-operatiiviseen polkuavaruuteen; terminaalitilassa ne arkistoidaan varmennuksen jälkeen `arkisto`-haaraan (#344). Kirjattiin näkyviin ero #333:n nykyisen arkistoon jonottavan toteutuksen ja hyväksytyn mutta vielä toteuttamattoman tavoitemallin välillä. Vaiheen 12 työpaketti kattaa nyt #336–#344.


- **0.1.120 – 3.12.2026:** täsmennettiin vaiheen 12 käynnistysmalli: aktiivisen V2-tehtävän vakioitu manifesti sijaitsee instanssirepon `main`-haarassa polussa `data/producer/active-task.json`; manifesti osoittaa arkistohaaran muuttumattomaan tehtäväsnapshotiin, run-tietueeseen ja snapshotin promptiviitteeseen. Tyhjä jono ilmaistaan samassa tiedostossa. CAS-suojattu päivitys ja validointi tiketoitiin issueen #343; ChatGPT-ajastusta tai tuottajaa ei aktivoitu.


- **0.1.119 – 3.12.2026:** lisättiin vaihe 12 V2-tuottajan ChatGPT-käynnistykselle ja koko tehtäväelinkaarelle (#336–#342); erotettiin ajoitetun tehtävän startup-prompti varsinaisesta tuottajapromptista; siirrettiin älykäs ylläpito vaiheeseen 13 ja myöhemmät vaiheet yhdellä eteenpäin. Dokumentoitiin, ettei ChatGPT:n ajoitettua tehtävää ole vielä luotu eikä olemassa olevia ajastuksia muuteta.

- **0.1.85 – 2.12.2026:** keskitettiin myöhemmän kehityksen ominaisuusluettelo jatkokehitysrekisteriin ja poistettiin tehtäväkartasta rinnakkainen yksittäisen ominaisuuden kuvaus.

- **0.1.84 – 2.12.2026:** kirjattiin jatkokehitykseen production-tuotosten vaiheittainen laajentaminen myöhemmissä ajoissa ja sen riippuvuus aiempien aineistojen jäljitettävistä syöteviitteistä sekä muuttumattomista julkaisuversioista.
- **0.1.73 – 2.12.2026:** muodostettiin A16:n teknisen toteutuksen issuekokonaisuus #330–#332: julkisen instanssirepositorion ja Git-historian skannaus, riippuvuuksien ja Actions-työnkulkujen tarkistus sekä lopullisten artefaktien tarkistus ja julkaisua estävä integraatioportti. A16 säilytettiin erillisenä ennen ensimmäistä todellista V2-julkaisua suoritettavana porttina; toteutusta tai automaatioita ei tässä muutoksessa käynnistetty.

- **0.1.53 – 2.12.2026:** täsmennettiin vaiheen 10 issueiden toteutustilanne, lisättiin uudelleenkäytettävän vastaanottotyönkulun testauskuvaus ja korjattiin v1:n `data/tehtava.json`-polun dokumentointi v2:n run-kohtaisista tehtävätiedostoista erilliseksi. Vahvistettiin instanssirepon operatiivisten haarojen olemassaolo.

- **0.1.52 – 2.12.2026:** korjattiin vaiheen 10 toteutuksen rajat vastaamaan nykytilaa: manuaalinen uudelleenkäytettävä GitHub-vastaanottotyönkulku ja molemmat operatiiviset haarat on luotu. Täsmennettiin turvallisen pysäytyksen rajat, lisättiin vastaanottotyönkulun ja revision-erottelun testitiedostot sekä korjattiin testiluettelon ja #322-riippuvuuden vanhentuneet tiedot.

- **0.1.51 – 2.12.2026:** lisättiin v2-tehtäväpyynnön skeemaan rajattu `resolved_config.receiver_limits`-objekti ja tuntemattomien raja-asetusten hylkäys. Vastaanoton oletusrajat voidaan nyt ylikirjoittaa tehtäväsnapshotissa. Lisättiin skeema- ja käsittelijätestit; CI-tulosta ei ole vahvistettu.

- **0.1.50 – 2.12.2026:** laajennettiin v2-vastaanoton tietoturvatarkistuksia vaarallisiin URL-skeemoihin ja XML/SVG-muodon validointiin sekä lisättiin tehtäväsnapshotista luettavat konfiguroitavat tiedosto-, määrä- ja kokonaiskokorajat. Lisättiin vastaavat testit. Warning-löydösten ihmishyväksyntä ja A16:n koko julkaisuvaiheen tarkistus ovat yhä kesken; testituloksia ei ole vahvistettu.

- **0.1.49 – 2.12.2026:** erotettiin v2-tehtävätiedoston commit-revisio instanssimääritysten lähderevisiosta; siirrettiin v2-tehtävät run-kohtaisiin muuttumattomiin `tasks/{run_id}/task.json`-tiedostoihin ja päivitettiin run-validointi sekä esimerkit. Lisättiin tuottajapromptin käyttöönottoa odottava v2.0.1-versio, joka lukee tehtävän `arkisto`-haarasta. Täsmennettiin v1:n `data/tehtava.json`-polun ja v2:n arkistomallin ero.

- **0.1.48 – 2.12.2026:** lisättiin v2-inboxin paikallinen käsittelyorkestrointi sekä ohjelmistorepon uudelleenkäytettävä ja instanssirepon manuaalinen vastaanottotyönkulku. Työnkulku käyttää erillisiä inbox- ja archive-checkouteja, arkistoi ja tekee CAS-pushin ennen varmennettujen inbox-tiedostojen poistamista ja inboxin CAS-pushia. Tehtäväpyynnön tiedostorevisio erotettiin instanssimääritysten lähderevisiosta; v2-esimerkit ja validointi päivitettiin. Lisättiin konfliktitoimitusten erillinen arkistopolku ja idempotentti konfliktin uudelleenkäsittely. Testit lisättiin, mutta niiden onnistumista ei voitu vahvistaa; #318–#321 jätettiin avoimiksi puuttuvien testitulosten, kattavan tietoturvaportin ja retry-handoffin vuoksi.

- **0.1.47 – 2.12.2026:** merkitty issue #322 ratkaistuksi ja suljetuksi käyttäjän hyväksyttyä `arkisto`-haaran v2:n kanoniseksi operatiivisen tilan haaraksi. Luotiin instanssirepon tyhjät `inbox`- ja `arkisto`-haarat. Korjattiin vaiheen 10 tilakuvaus: haaraintegraatio, kattava tietoturvaportti ja testien suoritus ovat yhä kesken.

- **0.1.46 – 2.12.2026:** hyväksyttiin issue #322:ssa `arkisto` v2:n kanoniseksi operatiivisen tilan haaraksi. Määriteltiin tehtäväpyynnön, alustavan run-tietueen, tapahtumahistorian ja arkistoitujen toimitusten täsmälliset polut; `inbox` sisältää vain käsittelemättömät toimitukset. Luotiin instanssirepon molemmat operatiiviset haarat nykyisestä `main`-haarasta. V2:n GitHub-vastaanottotyönkulun integraatio ja testaus ovat edelleen viimeisteltäviä; v2:ta ei aktivoitu.

- **0.1.45 – 2.12.2026:** lisättiin v2-vastaanoton ohjelmistotason perusmoduuli ja testitiedosto, toimituspaketin täydellisyyden ja artefaktien eheyden tarkistukset, retry-/myöhäisen toimituksen peruslogiikka sekä arkistoinnin takaisinlukutarkistus. Tarkistuksessa havaittiin puuttuva v2-tehtäväpyynnön ja ennen toimitusta syntyvän kanonisen run-/events-tilan säilytyspaikan määrittely; lisättiin estävä issue #322 ja rajattiin haaraintegraatio sen ratkaisun jälkeiseksi. Testejä ei vielä suoritettu eikä v2:ta aktivoitu.
- **0.1.44 – 2.12.2026:** muodostettiin vaiheen 10 kokoava issue #317 ja toteutustiketit #318–#321. Jaettiin vastaanoton orkestrointi, toimituspaketin eheys- ja tietoturvaportti, arkistointi sekä retry-handoff ja myöhäisten toimitusten elinkaari erillisiksi, riippuviksi töiksi. Täsmennettiin, ettei v1-jonotusta tai nykyisiä automaatioita muuteta eikä v2-tuottajaa aktivoida.
- **0.1.43 – 2.12.2026:** päivitettiin vaiheet 6–9 toteutuneiden issueiden #301–#316 mukaisiksi. Vaihe 6 merkitty kokonaan hyväksytyksi; vaiheet 7–8 v2-sopimuksineen ja vaihe 9 yleiskäyttöisine tuottajapromptteineen merkitty valmiiksi. Seuraavaksi vaihe 10: v2-vastaanotto, arkistointi, tietoturvaportti, retry-handoff ja myöhäisen toimituksen käsittely. Korjattiin vanhentuneet viittaukset avoimiin issueihin ja hyväksyntää odottavaan promptiin.
- **0.1.42 – 1.12.2026:** kirjattiin v2-tuottajapromptin suunnittelun #315 valmistuminen ja promptitiedoston luonnin #316 hyväksyntäeste.
- **0.1.41 – 1.12.2026:** täsmennettiin toimituscommitin tunnisteen ja artefaktien sisällön varmennuksen malli.
- **0.1.40 – 1.12.2026:** täsmennettiin toimituksen lähtörevisioiden ja artefaktien toimitusrevision erottelu ja validointi.
- **0.1.39 – 1.12.2026:** kirjattiin v2-run- ja tapahtumaskeemojen #314 valmistuminen ja vaiheiden 7–8 skeematyön valmistuminen.
- **0.1.38 – 1.12.2026:** kirjattiin v2-toimitusskeeman #313 testattu valmistuminen.
- **0.1.37 – 1.12.2026:** kirjattiin v2-toimitusskeeman #313 valmistuminen, esimerkit ja artefakti-/julkaisupyyntöviittausten testit.
- **0.1.36 – 1.12.2026:** kirjattiin v2-toimitusskeeman #313 valmistuminen ja tarkennettiin vaiheen 8 seuraava työ #314.
- **0.1.35 – 1.12.2026:** kytkettiin vaiheet 7–8 toteutustiketteihin #313–#314 ja laajennettiin vaihe 11 yleiseksi julkaisuadapterikerrokseksi, jossa RSS on yksi formaatti.

- **0.1.34 – 1.12.2026:** laajennettiin vaiheiden 7–8 tavoite kattamaan production-luokka, yleiset artefaktit ja useat julkaisut; kirjattiin v2-sopimusten riippuvuusketju ja issue #312.

- **0.1.33 – 1.12.2026:** viimeisteltiin yleiskäyttöisyyden vaiheet 3–5 (#309–#311): v2-tehtäväpyynnön toiminnallinen validointi, version perusteella valittava käynnistysvalidointi ja v2-jonotuksen turvallinen esto ennen vaiheen 6 toteutusta.

- **0.1.32 – 1.12.2026:** toteutettiin tehtäväpyynnön 2.0.0 skeema, kolme luokkakohtaista esimerkkiä sekä positiiviset ja negatiiviset skeematestit. #310 suljettiin onnistuneen CI-ajon jälkeen.

- **0.1.31 – 1.12.2026:** toteutettiin vaiheen 3 yleiskäyttöiset määrityssopimukset: tehtävätyypin v2, tracking-määrityksen v2, production-tehtävän ja julkaisukohteen skeemat; laajennettiin validointi ja lisättiin passiiviset instanssiesimerkit. #309 suljettiin onnistuneiden ohjelmisto- ja instanssitestien jälkeen.

- **0.1.30 – 1.12.2026:** viimeisteltiin vaiheiden 3–5 yleiskäyttöisyyden tietosopimussuunnittelu, lisättiin dokumentti kenttäkohtaisine yhteensopivuus- ja migraatiomäärityksineen sekä muodostettiin toteutustiketit #309–#311.

- **0.1.28 – 1.12.2026:** täsmennettiin `production`-tehtäväluokan käynnistysmalli sekä sen manuaalinen, ajastettu ja tapahtumaperusteinen suoritus.
- **0.1.27 – 1.12.2026:** täsmennettiin sisällöntuotannon erilliseksi `production`-tehtäväluokaksi sekä sen tehtävätyypin ja suoritustavan riippumattomuus.
- **0.1.26 – 1.12.2026:** lisättiin yleiskäyttöisen tiedonkeruun ja julkaisemisen periaatteen edellyttämät laajennukset vaiheisiin 3–15. Erotettiin aiemmin valmiiden vaiheiden 4–5 alkuperäinen toteutus niiden tulevista sopimuslaajennuksista; määriteltiin kertaluonteisen sisällöntuotannon, tyypitettyjen aineistojen, useiden julkaisujen, HTML-julkaisun ja RSS-adapterin vaikutukset. Toteutustikettejä ei luotu tässä dokumentointimuutoksessa.

- **0.1.23 (1.12.2026):** kirjattiin lopullisen ohjelmistopin 8868e00ad3b5d6f8fc79230f8b58ff1803c90af7 onnistunut instanssin käynnistysvalidointi. Todettiin, ettei ajastettu queue-check-ajo ole vielä ilmestynyt ajohistoriaan, joten live-tarkistus pidettiin avoinna.

- **0.1.17 (1.12.2026):** päivitettiin vaiheen 6 tehtäväkartta ensimmäisen instanssi-integraation mukaiseksi: ajoankkurit, jonon reiluus- ja CAS-asetukset, suorituspolitiikat, maintenance-triggerit, atominen tehtäväpyyntö ja jonotarkistushistoria. Kirjattiin jäljellä oleva vastaanoton retry-integraatio ja epäonnistuneiden tarkistusten pysyvän historian työ.

- **0.1.16 (1.12.2026):** kirjattiin vaiheen 6 hyväksytyt tietosopimukset: `initial_due_at`, instanssin reiluusasetukset, tehtävätyyppi- ja ylläpitotehtäväkohtaiset suorituspolitiikat, yksilölliset manuaalipyynnöt, tapahtumatriggerien kulutuksen jäljitettävyys sekä concurrency- ja Git fast-forward/CAS -pohjainen atominen tehtävänvaraus. Täsmennettiin vaiheen 6 ehdokkaiden valinta vastaamaan hyväksyttyä tehtäväluokkien reiluusmallia.

- **0.1.15 (1.12.2026):** lisättiin yhteisen tehtäväjonon ensimmäinen testattu sääntömoottori (`scripts/task_queue.py`), 15 yksikkötestiä sekä `docs/task-queue.md`. CI:n kaikki 111 Python-testiä ja dokumentaation laaduntarkistus onnistuivat. Täsmennettiin, että instanssikohtainen ehdokkaiden muodostus, triggerien syötelähteet, aktiivisen tehtävän atominen kirjoitus ja ajastettu suoritusohjaus ovat edelleen keskeneräisiä; vaiheen 6 tikettejä ei suljettu.

- **0.1.14 (1.12.2026):** muodostettiin vaiheen 6 yhteisen tehtäväjonon ja suoritusohjauksen tiketit #301–#306. Täsmennettiin ehdokkaiden reilu valinta, maintenance-triggerit, atominen sarjallisuus, määräajat, uudelleenyritykset ja käynnistystapahtumien jäljitettävyys. Vaihetta ei aloitettu eikä instanssin aiheita, ylläpitotehtäviä, ajastuksia tai automaatioita aktivoitu.

- **0.1.13 (1.12.2026):** viimeisteltiin vaiheen 5 dokumentaatio ja testaus. Ohjelmistorepon 95 testiä läpäisi CI:n. Täsmennettiin myös nykyisen maintenance-asetusmallin rajaus: erillistä ylläpitotyyppien oletusrekisteriä ei ole, joten snapshot käyttää ylläpitotehtävän omia asetuksia.

- **0.1.10 (30.11.2026):** täsmennettiin tapahtumatyyppikohtaiset tapahtumaviitteet ja lähdetilastojen konfiguroitavat tarkastelujaksot. Päivitettiin vaiheen 4 testimäärä 71:een ja kirjattiin lopullinen ohjelmisto- ja instanssirevisio sekä onnistunut käynnistysvalidointi.

- **0.1.9 (30.11.2026):** merkittiin vaihe 4 valmiiksi ja hyväksytyksi. Dokumentoitiin yhteiset ja pääskeemat, rakenteellinen sekä toiminnallinen validointi, CI-testien tulokset ja instanssin onnistunut käynnistysvalidointi.

- **0.1.8 (30.11.2026):** lisättiin erillinen issue #295 määritysten ja tietoaineistojen väliselle toiminnalliselle validoinnille. Täsmennettiin vaiheen 4 seitsemän tiketin kokonaisuus ja riippuvuudet.

- **0.1.7 (30.11.2026):** muodostettiin vaiheen 4 kokoava issue #294 ja toteutustiketit #288–#293. Täsmennettiin skeemojen vastuualueet, JSON Schema -validoinnin ja toiminnallisen validoinnin raja sekä riippuvuudet.

- **0.1.6 (30.11.2026):** vahvistettiin vaiheen 3 hyväksyntä ja kaikkien issueiden #280–#286 Done-tila onnistuneiden ohjelmistotestien, dokumentaation laaduntarkistuksen ja instanssin käynnistysvalidoinnin jälkeen.
- **0.1.5 (30.11.2026):** kirjattiin vaiheen 3 valmistuminen ja hyväksyntä, instanssin tehtävätyyppi-, profiili-, aihe-, ylläpito- ja lähderekisterimääritysten toteutus sekä ohjelmistorepon viittausten eheystarkistin ja testit. Dokumentoitiin myös kolmen yhdistetyn työhaaran poistamisen odottava tila.
- **0.1.4 (30.11.2026):** täsmennettiin testauskäytäntö: muutoksen testit kuuluvat toteutustikettiin, kun taas laajat järjestelmätason testikokonaisuudet käsitellään erillisinä tiketteinä. Täsmennettiin myös vaiheen 15 rajaus.
- **0.1.3 (30.11.2026):** päivitettiin vaiheen 2 valmistumistilanne ja lisättiin vaiheen 3 tikettijako sekä riippuvuudet.
- **0.1.0 (30.11.2026):** luotiin koko hyväksytyn toteutussuunnitelman kattava alustava tehtäväkartta. Jäsenneltiin vaiheet 1–16 työpaketeiksi, kirjattiin keskeiset alatehtävät, riippuvuudet, läpileikkaavat vaatimukset ja vaihekohtaisten GitHub-tikettien muodostamisen menettely. Vaiheen 2 olemassa olevat tiketit #269–#273 säilytettiin ennallaan.

- **0.1.56 – 2.12.2026:** avattiin vaiheen 11 kokoava issue #323 ja alitehtävät #324–#329. Täsmennettiin tyypitetyn JSON-aineiston rooli, itsenäinen HTML- ja RSS-adapteri, Pages-julkaisun varmennus sekä eri haaroihin jakautuvan julkaisun palautumismallin pakollinen ennakkoratkaisu. V1 säilyy muuttumattomana varavaihtoehtona eikä V2:n automaattista tuottajaa tai vastaanottoa aktivoida.


**Muutoshistoria:**

- **0.1.118 – 3.12.2026:** toteutettiin issue #335. `production_task_id` ja `maintenance_task_id` muutettiin pysyviksi ihmisluettaviksi slug-tunnisteiksi; määritysten `legacy_ids` säilyttää vanhat UUIDv4-viittaukset muuttumattomien arkistoitujen tehtävien ja pyyntöjen yhteensopivuutta varten. V2-tehtäväpyynnöt, runit ja toimitukset hyväksyvät uuden slug-muodon sekä vanhan UUID-muodon. V1:n ylläpitotehtäväpyyntösopimus säilyi muuttumattomana ja käyttää tarvittaessa ensimmäistä UUIDv4-aliasta. `tracking_id`, `request_id`, `run_id`, `delivery_id` ja tapahtumatunnisteet eivät muuttuneet. Jäkälätutkimuksen uusi tunniste on `lichen-nutrition-research`; jo kulutettu pyyntö ja arkistoitu ajo säilyivät muuttumattomina. Ohjelmiston 447 yksikkö- ja sopimustestiä läpäisivät [CI-ajossa 47116477127](https://github.com/mikknikk/aiheseurain/actions/runs/47116477127), ja dokumentaation laaduntarkistus läpäisi [ajossa 47116894527](https://github.com/mikknikk/aiheseurain/actions/runs/47116894527). Instanssin lopullinen ohjelmistokiinnitys ja käynnistysvalidointi varmennetaan erikseen.

- **0.1.113 – 3.12.2026:** hyväksyttiin vaihe 11 aidon V2-julkaisun ja julkisen Pages-varmennuksen jälkeen; suljettiin #323, #328 ja #329. Täsmennettiin vaiheen 6 rajaus: nykyinen jono käsittelee seuranta- ja ylläpitotehtäviä, mutta ei production-tehtäviä. Juurisyyksi todettiin, että instanssin scheduler ei lue `config/production-tasks/`-määrityksiä, jonon tehtäväluokat ovat vain `tracking` ja `maintenance`, eikä tuotantotehtävälle ole ehdokasvalintaa tai run-/task-pyyntömuodostusta. Jäkälätehtävä on lisäksi `manual`-tilassa, siitä puuttuu `topic_id=jakalat`, eikä aktiivista `jakalat`-aihemääritystä ole. Jatkotyö kirjattiin issueen [#333](https://github.com/mikknikk/aiheseurain/issues/333); nykyistä cron-aikataulua, V1:tä tai tuotantotehtävän aktivointia ei muutettu.


- **0.1.90 – 3.12.2026:** täsmennettiin ulkoisen cronin käynnistämän V2-orkestroinnin GitHub Actions -näkyvä nimi muotoon `Aiheseurain V2 orchestration`. Työnkulkutiedoston nimi `orchestrate-v2.yml`, ulkoisen skriptin rajapinta, cron-asetukset ja sisäisten vaiheiden nimet säilyivät ennallaan.


- **0.1.70 – 2.12.2026:** automatisoitiin Pages-julkaisun käynnistys instanssirepon 15 minuutin välein tehtävällä arkiston tarkistuksella. Tyhjä tarkistus ei tee kirjoituksia; manuaalinen vahvistettu uudelleenajo säilytettiin. Dokumentoitiin onnistunut mutta tyhjän julkaisujonon käsitellyt uusintatyönkulku #46878128986. V2-tuottaja ja automaattinen vastaanotto pysyvät aktivoimatta.

- **0.1.57 – 2.12.2026:** täsmennettiin GitHub Projects -synkronoinnin automaattinen `status:backlog`-oletus uusille ja muuten tilalabelittömille kehitystiketeille sekä ristiriitaisten tilalabelien hylkäys.

- **0.1.59 – 2.12.2026:** ratkaistiin vaiheen 11 pakollinen julkaisun eri haarojen palautumismalli (#324). Julkaisuaie tallennetaan ensin arkistohaaraan; julkinen sisältö kirjoitetaan main-haaraan ja luetaan takaisin; arkiston julkaisutietue viimeistellään commit-SHA:lla; Pages-varmennus tehdään erikseen. Määriteltiin CAS-konfliktien, epäselvän commitin ja osittaisen onnistumisen idempotentti palautuminen.
- **0.1.62 – 2.12.2026:** dokumentoitiin RSS:n idempotenssin tiivistesemantiikka: GUID-itemin content_digest pysyy samana, vaikka koko syötetiedoston payload_digest muuttuu rinnakkaisten lisäysten yhteydessä.
- **0.1.65 – 2.12.2026:** RSS-adapteri #327 valmistui: asetuspohjainen aihe–tehtävätyyppi-syötepolku, UUIDv4-GUID, item-tason linkin esto, content:encoded, item-kohtainen idempotenssitiiviste, immutable-item-append ja useiden samaan syötteeseen kohdistuvien pyyntöjen ketjutus. 316 testiä ja instanssin validointi onnistuivat.
- **0.1.64 – 2.12.2026:** HTML-adapteri #326 valmistui: turvallinen fragmentin validointi, saavutettava standalone-HTML, muuttumaton publication_id-polku, korjaussuhteen metatieto ja idempotentti retry. 298 testiä ja instanssin validointi onnistuivat.
- **0.1.63 – 2.12.2026:** issue #325:n yleinen julkaisukerros valmistui ja 284 yksikkö-/sopimustestiä sekä instanssin validointi läpäisivät. Seuraavaksi toteutetaan HTML- ja RSS-adapterit (#326–#327).
- **0.1.61 – 2.12.2026:** täsmennettiin issue #325:n tietoturvarajaus: formaattiadapterille ei anneta run/task-objekteja tai sisäisiä toimitusmetatietoja; payloadin salaisuustarkistus ja julkisen polun rajoitukset ovat osa yleistä kerrosta.
- **0.1.60 – 2.12.2026:** kirjattiin issue #325:n toteutuksen rajaus: tehtäväkohtaiset julkaisukohteet ja inline-JSON-skeemat ovat tehtäväpyynnön snapshotissa; yleinen kerros validoi artefaktit ja reitittää julkaisut formaattiadaptereille ilman Git-kirjoituksia.
- **0.1.59 – 2.12.2026:** täsmennettiin Projects-synkronoinnin issuekohtainen samanaikaisuuden hallinta, jotta eri tikettien tapahtumat käsitellään itsenäisesti.


- **0.1.71 – 2.12.2026:** yhdistettiin Pages-julkaisun automaattinen käynnistys jo käytössä olevaan ulkoiseen cron-ajastukseen. Ohjelmistorepon käynnistysskripti käynnistää jonotarkistuksen ja Pages-julkaisun peräkkäin; instanssirepon Pages-työnkulun oma `schedule` poistetaan. Palvelimelle on asennettava päivitetty käynnistysskripti ennen kuin uusi kaksoiskäynnistys on käytössä. Dokumentoitiin myös, ettei palvelimen tokenia, ympäristötiedostoa tai cron-riviä tarvitse muuttaa.

- **0.1.72 – 2.12.2026:** kirjattiin Pages-testijulkaisun ja testisivun poiston julkinen varmennus, ulkoisen cronin todellinen jonotarkistus + Pages-no-op -ajopari sekä ohjelmistorepon 348 testin onnistunut CI-tulos. Täsmennettiin, että #328–#329 ja kokoava #323 pysyvät avoimina ensimmäiseen aitoon arkistossa hyväksyttyyn ja julkisesta Pages-osoitteesta varmennettuun V2-julkaisuun asti. Korjattiin ajastuksen nykytilakuvaus ulkoiseen croniin perustuvaksi.

- **0.1.74 – 2.12.2026:** aloitettiin A16:n issueiden #330 ja #331 toteutus: lisättiin koko Git-historian skanneri ja haarakohtainen polkuallowlist, riippuvuus- ja Actions-työnkulkujen tarkistin, uudelleenkäytettävä instanssin tietoturvatyönkulku sekä yksikkötestit ja testien CI-ajo. #332:n julkaisuketjuun kytkentä jätettiin erilliseksi työksi.
- **0.1.75 – 2.12.2026:** suljettiin A16:n issueet #330 ja #331 onnistuneen todellisen instanssiskannauksen, molempien repositorioiden Actions- ja riippuvuusmääritysten tarkistuksen sekä pip-audit-tulosten perusteella. Ensimmäinen ajo tarkisti kolme haaraa, 672 committia ja 328 yksilöllistä blobia ilman estäviä löydöksiä. Ohjelmistorepositorion koko 364 yksikkö- ja sopimustestin kokonaisuus läpäisi CI-ajossa [46894204188](https://github.com/mikknikk/aiheseurain/actions/runs/46894204188). #332:n julkaisuketjuun kytkentä jää erilliseksi työksi.
- **0.1.76 – 2.12.2026:** täydennettiin A16:n varmennusnäyttö: ohjelmistorepositorion kaikki 364 yksikkö- ja sopimustestiä läpäisivät CI-ajossa 46894204188.
- **0.1.77 – 2.12.2026:** toteutettiin ja testattiin #332: A16-portti suoritetaan ennen main-kirjoitusta ja uudelleen ennen Pages-deployta. Kanoninen `publication_validated`-tapahtuma sitoo tarkistustulokset täsmällisiin revisioihin ja artefaktitiivisteisiin. Työnkulku pysäyttää julkaisun puuttuvasta tai vanhentuneesta tarkistuksesta. Portin live-ajo aidolla V2-julkaisulla jää odottamaan ensimmäistä hyväksyttyä toimitusta; #323/#328/#329 pysyvät siksi avoimina.
- **0.1.78 – 2.12.2026:** täydennettiin A16:n lopulliset varmennustulokset: ohjelmistorevision 2cef5ef2 kiinnitys instanssin julkaisu- ja auditointityönkulkuihin, instanssin uusi auditointi (679 committia, 17 949 polkua, 335 blobia, 0 estävää löydöstä), 41 kohdennettua A16-testiä ja 385 koko järjestelmän testiä. Kirjattiin lisäksi erillinen ulkoisen cronin jonotarkistuksen HTTP 403 rate limit -epäonnistuminen ja sitä seurannut Pages-no-op.
- **0.1.79 – 2.12.2026:** täsmennettiin A16-auditointityönkulun käynnistyskuvaus: erillinen instanssiauditointi on määritetty push- ja manuaalikäynnistykseen, ja jokaisen julkaisun A16-portti skannaa kaikki kolme instanssihaaraa.
- **0.1.80 – 2.12.2026:** varmennettiin myös uuteen A16-porttiin kiinnitetyn Pages-työnkulun normaali tyhjän jonon polku: queue-check 46903289577 palautti `empty_queue`/`created=false` ja Pages-ajo 46903296922 onnistui no-op-ajona. Julkaisukohtaiset A16-vaiheet ohitettiin oikein, koska hyväksyttyä julkaisua ei ollut.
- **0.1.81 – 2.12.2026:** korjattiin jonotuksen CAS-uusintavalidoinnin puuttuneet GitHub API -ympäristömuuttujat. Jonotusstep välittää nyt eksplisiittisesti `GITHUB_TOKEN)- ja `EXPECTED_REPOSITORY)-arvot; lisättiin regressiotesti, joka tarkistaa sekä YAML-ympäristömääritykset että validointikomennon käytön. V1:n aikatauluun tai ulkoisen cronin asetuksiin ei tehty muutoksia.
- **0.1.82 – 2.12.2026:** jonotusvalidoinnin autentikointikorjauksen regressiotesti ja koko 386 testin yksikkö- ja sopimustestikokonaisuus läpäisivät [CI-ajossa 46906240054](https://github.com/mikknikk/aiheseurain/actions/runs/46906240054). Instanssirepon ohjelmistokiinnitys ja sekä queue-check- että start-instance-työnkulut päivitettiin revisioon `dbc2dcee0fed32628b8c1eb3f93efa1267c77ce7`. Instanssin käynnistysvalidointi läpäisi [ajossa 46906798448](https://github.com/mikknikk/aiheseuranta/actions/runs/46906798448), jossa tarkistettiin myös ohjelmistorevision ja instanssirevision yhteensopivuus. Jonotusajoa ei käynnistetty manuaalisesti, jotta korjaustesti ei voisi muodostaa uutta tehtävää; seuraava normaali cron-ajo käyttää uutta kiinnitystä.
- **0.1.83 – 2.12.2026:** keskitettiin instanssin aktiivisen ohjelmistorevision kanoninen arvo `config/software.json`-tiedostoon ja lisättiin kaikkien neljän reusable-workflow-viittauksen yhteispäivitys sekä fail-closed-testit. GitHub Actionsin staattisia `uses`-viittauksia ei poistettu, koska niitä ei voi muodostaa ajon aikana JSON-asetuksesta. Tehtäväkohtaiset muuttumattomat revisiot säilyvät. V1:n ajastusta ja V2:n aktivointitilaa ei muutettu.


- **0.1.114 – 3.12.2026:** dokumentoitiin ihmiskäyttäjän manuaalisen V2-production-pyynnön tietosopimus ja arkistointi ennen toteutusta.
- **0.1.115 – 3.12.2026:** toteutettiin issue #333. Yhteinen jono käsittelee production-luokan manual-, scheduled- ja event-triggerit tracking- ja maintenance-luokkien rinnalla; tuotantotehtävän snapshot ja run-/event-historia kirjoitetaan CAS-suojatusti `arkisto`-haaraan, mukaan lukien keskeytyneen kaksivaiheisen kirjoituksen palautuminen. Manuaalipyyntö luodaan ohjelmistorepon `scripts/create_production_request.py`-työkalulla ja commitoidaan instanssin `main`-haaran `data/production-requests/`-hakemistoon. Ohjelmiston yksikkö- ja sopimustestit läpäisivät [CI-ajossa 47098899820](https://github.com/mikknikk/aiheseurain/actions/runs/47098899820); instanssin kiinnitys ja käynnistysvalidointi läpäisivät [ajossa 47101457774](https://github.com/mikknikk/aiheseuranta/actions/runs/47101457774). Cron-käynnisteisen jonotuksen integraatioajo [47101279317](https://github.com/mikknikk/aiheseuranta/actions/runs/47101279317) validoi instanssin ja ajoi jonotuksen onnistuneesti; jono oli tyhjä, joten uutta tehtävää ei muodostettu. Raportintuottajaa ei aktivoitu; V1:n ajastus ja ulkoinen cron säilyivät ennallaan.
- **0.1.126 – 3.12.2026:** päivitettiin vaiheen 12 tilanne toteutuneen kehityskoodin mukaiseksi: #339:n claim/lease ja #340:n inbox-handoff ovat toteutuksessa, #341:n vastaanotto-/julkaisuelinkaaren yhdistäminen ja #342:n päästä päähän -palautumispilotti ovat kesken. Korjattiin startup-promptin (1.0.2) ja yleispromptin (2.0.7) tiedosto-otsakkeet vastaamaan rekisteriä ja lisättiin versionumerotarkistuksen regressiotesti. CI-varmennus uusimmille muutoksille on vielä käynnissä; instanssin software pin, claim-workflow-asennus, ChatGPT-ajastettu tehtävä, ulkoinen cron ja V1 säilyvät ennallaan.
- **0.1.127 – 3.12.2026:** päivitettiin vaiheen 12 tilanne issueiden #337–#344 todellisen tilan mukaiseksi. Lisättiin tuotantotehtävän pakolliset claim/lease-asetukset ja aikakatkaisussa tehtävän claimin mitätöinti; viimeisimmän CI-varmennuksen tulos odottaa.
