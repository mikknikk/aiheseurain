# Aiheseuraimen koko toteutuksen tehtäväkartta

**Versio:** 0.1.16  
**Päiväys:** 1.12.2026  
**Tila:** tehtäväkartta; vaiheet 2–5 toteutettu ja hyväksytty 1.12.2026; vaiheen 6 tiketit muodostettu ja suoritusohjauksen tietosopimukset hyväksytty 1.12.2026  
**Perusta:** [Toteutussuunnitelma](toteutussuunnitelma.md)

## 1. Tarkoitus ja asema

Tämä tehtäväkartta jäsentää hyväksytyn toteutussuunnitelman koko ensimmäisen version toteutustyön hallittaviksi työpaketeiksi. Se auttaa hahmottamaan työn laajuuden, vaiheiden väliset riippuvuudet, keskeiset tuotokset ja myöhemmin muodostettavat GitHub Issues -tehtävät.

Tehtäväkartta ei korvaa toteutussuunnitelmaa, vaatimusmäärittelyä, teknisiä tietosopimuksia eikä yksittäisten GitHub-issueiden hyväksymiskriteerejä. Se ei myöskään muuta hyväksyttyjä arkkitehtuuriratkaisuja tai anna lupaa nykyisten automaatioiden muuttamiseen.

### 1.1 GitHub-tikettien muodostamisen periaate

- Kaikki kehitystiketit luodaan ja niitä ylläpidetään ohjelmistorepositoriossa `mikknikk/aiheseurain`, myös silloin, kun toteutus kohdistuu instanssirepoon `mikknikk/aiheseuranta`.
- Kaikkia myöhempien vaiheiden tikettejä ei luoda etukäteen. Kunkin vaiheen yksityiskohtaiset tiketit muodostetaan ennen kyseisen vaiheen aloittamista, kun edeltävien vaiheiden tulokset ja opit ovat tiedossa.
- Ennen uuden vaiheen tikettien luontia tarkistetaan tämän kartan työpaketit, toteutussuunnitelman vastaava kohta, riippuvuudet ja jo olemassa olevat tiketit. Päällekkäisiä tikettejä ei luoda.
- Yksittäiseen issueen kirjataan rajattu toteutettava tulos, repositoriokohde, riippuvuudet, soveltuvat testit ja todennettavat hyväksymiskriteerit. Toteutustikettiin kuuluvat aina kyseisen muutoksen edellyttämät testit: niitä ei pilkota erillisiksi tiketeiksi. Tikettiä ei suljeta ennen testien suorittamista ja tulosten tarkistamista. Testien epäonnistumiset korjataan ensisijaisesti alkuperäisessä toteutustiketissä; erillinen tiketti tehdään vain, jos korjaus osoittautuu itsenäiseksi työksi. Issue merkitään kehityskäytäntöjen mukaisilla yhdellä komponentti-, prioriteetti- ja tilalabelilla.
- Työpakettien sisäinen tehtäväjako on alustava. Toteutuksen aikana voidaan jakaa tai yhdistää tikettejä, kunhan hyväksytyn suunnitelman sisältö, riippuvuudet ja hyväksymisrajat säilyvät.

### 1.2 Nykyinen etenemistilanne

Vaihe 2 on toteutettu, tarkistettu ja hyväksytty 30.11.2026. Sen ennakkoon luodut tiketit ovat:

| Issue | Aihe | Tila |
|---|---|---|
| #269 | Instanssin perustietojen tietosopimus ja skeema | Done |
| #270 | Uudelleenkäytettävä instanssin käynnistystyönkulku | Done |
| #273 | Instanssin käynnistystyönkulku ja ohjelmistorevision SHA-tarkistus | Done |
| #272 | Vaiheen 2 kokoava tehtävä | Done |
| #271 | Vaiheen 2 valmistumisen hyväksyntä ja dokumentointi | Done |

Tämä kartta ei muuta näiden issueiden sisältöä tai riippuvuuksia. Vaihe 2:n tekninen toteutus, CI-varmennus ja hyväksyntä ovat valmiit. Vaihe 3:n tiketit #280–#286 on muodostettu hyväksytyn toteutussuunnitelman perusteella. Repositorioissa on edelleen kaksi yhdistettyä mutta poistamatonta työhaaraa: ohjelmistorepossa `centralize-instance-pin-validation` ja instanssirepossa `remove-instance-local-validation`. Ne eivät sisällä yhdistämätöntä toteutusta, mutta niiden poistaminen on vielä tekemättä GitHub-yhteyden käyttöoikeusrajoituksen vuoksi.

## 2. Työpaketit vaiheittain

Alla olevat työpaketit vastaavat hyväksytyn toteutussuunnitelman vaiheita 1–16. Kunkin työpaketin alatehtävät ovat tikettien muodostamista ohjaavia kokonaisuuksia, eivät vielä GitHub-issueita.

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

### Vaihe 2 – Instanssin perustiedot ja ohjelmistokiinnitys

**Tavoite:** toteuttaa instanssin tunnistaminen ja yhteisen ohjelmiston täsmälliseen commit-revisioon kiinnittäminen.

Mahdolliset tehtäväkokonaisuudet:
- `config/instance.json`-tietosopimus ja yhteinen skeema;
- instanssin perustietojen validointi;
- ohjelmistorevision kanoninen `config/software.json`-määritys;
- ohjelmistorepon uudelleenkäytettävä käynnistystyönkulku;
- instanssin käynnistystyönkulun SHA-kiinnitys;
- JSON-määrityksen ja Actions-`uses`-viittauksen vastaavuuden CI-tarkistus;
- instanssin käynnistyksen ja virhetilanteiden testaus.

**Tuotokset:** validoitavat instanssin perustiedot ja todennettava ohjelmistorevision kiinnitys.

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

**Tavoite:** toteuttaa tehtävien muodostaminen, valinta, määräajat ja hallitut uudelleenyritykset. Tracking- ja maintenance-tehtävät käyttävät samaa reilua sarjallista valintaa, ja instanssissa on kerrallaan enintään yksi aktiivinen tehtäväpyyntö.

Vaiheen GitHub-issuekokonaisuus:

| Issue | Aihe | Riippuvuus |
|---|---|---|
| [#301](https://github.com/mikknikk/aiheseurain/issues/301) | Vaiheen 6 kokoava seurantatiketti | Vaiheet 3–5 |
| [#302](https://github.com/mikknikk/aiheseurain/issues/302) | Kelpoisten tehtävien muodostus, erääntyminen ja reilu valinta | Vaiheet 3–5 |
| [#303](https://github.com/mikknikk/aiheseurain/issues/303) | Ylläpitotehtävien ajastetut, tapahtuma- ja manuaaliset käynnistystavat | Vaiheet 3–5; rinnakkain #302:n kanssa |
| [#304](https://github.com/mikknikk/aiheseurain/issues/304) | Yhteinen sarjallisuus ja aktiivisen tehtävän atominen hallinta | #302–#303 |
| [#305](https://github.com/mikknikk/aiheseurain/issues/305) | Määräajat, aikakatkaisut ja rajatut uudelleenyritykset | #304 |
| [#306](https://github.com/mikknikk/aiheseurain/issues/306) | Suoritusohjauksen integraatio ja käynnistystapahtumien jälki | #302–#305 |

**Hyväksytyt tietosopimukset (1.12.2026):**

- Aihe–tehtävätyyppi-yhdistelmän määritykseen lisätään pakollinen offsetillinen `initial_due_at`, joka ankkuroi ensimmäisen suunnitellun ajon. `interval` määrittää seuraavat suunnitellut erääntymiset; aikataulu ei siirry toteutuneen ajon päättymishetken perusteella.
- `config/instance.json` sisältää `queue_policy.fairness.max_consecutive_same_class`-asetuksen. Se rajoittaa saman tehtäväluokan peräkkäisiä valintoja silloin, kun molemmissa luokissa on kelpoisia ehdokkaita. Luokan sisäinen järjestys on vanhin erääntymishetki ensin ja vakaa tunniste tasatilanteessa.
- Tehtävätyypin ja ylläpitotehtävän määritykset sisältävät `execution_policy`-kokonaisuuden, jossa määräajat ja tekniset uudelleenyritykset määritellään suoritusvaiheittain. Numeeriset rajat ja viiveet ovat konfiguroitavia. Käytetty politiikka sisältyy `resolved_config`-snapshotiin.
- Manuaaliset ylläpitopyynnöt tallennetaan yksilöllisinä tiedostoina polkuun `data/maintenance-requests/{request_id}.json`. Kulutus ja `run_id` kirjataan ajohistoriaan. Tapahtumatriggerit lukevat `events.jsonl`-tapahtumahistoriaa, ja kulutetut `event_id`-tunnisteet kirjataan niitä käsittelevien ajojen tietoihin.
- Tehtävän valinta ja aktiivisen tehtävän kirjoitus suojataan instanssikohtaisella GitHub Actions concurrency -ryhmällä sekä Git fast-forward/CAS -päivityksellä. Kilpailevan HEAD-muutoksen jälkeen tila luetaan uudelleen ja valinta lasketaan alusta; vanhaa tehtäväpyyntöä ei kirjoiteta uudelleen.

Nämä ovat hyväksyttyjä suunnitteluratkaisuja, eivät vielä toteutettuja ominaisuuksia. Skeemat, validointi, instanssi-integraatio ja niiden testit toteutetaan vaiheiden #302–#306 hyväksymiskriteerien mukaisesti.

**Toteutuksen rajaus:**

- #302 toteuttaa kelpoisten tracking- ja maintenance-ehdokkaiden muodostamisen sekä yhteisen valinnan. Tracking-ehdokas perustuu käytössä olevaan, kelvolliseen ja erääntyneeseen aihe–profiili–tehtävätyyppi-yhdistelmään, jonka ensimmäinen erääntymishetki ankkuroidaan `initial_due_at`-kenttään. Tracking- ja maintenance-luokkien välillä noudatetaan konfiguroitavaa saman luokan peräkkäisten valintojen enimmäismäärää; luokan sisällä valitaan vanhin erääntynyt ehdokas ja tasatilanne ratkaistaan vakaalla tunnisteella. Yhdellä tarkistuksella valitaan enintään yksi ehdokas. Virheellinen määritys ohitetaan ja kirjataan pysäyttämättä muita kelvollisia ehdokkaita.
- #303 toteuttaa maintenance-tehtävien scheduled-, event- ja manual-käynnistystapojen kelpoisuustarkistukset ja jäljitettävyyden. Tapahtumakäynnistys sidotaan yksilöivään tapahtumaan ja manuaalinen käynnistys eksplisiittiseen pyyntöön. Duplikaattitapahtuma ei saa muodostaa kahta ehdokasta.
- #304 toteuttaa instanssin yhteisen sarjallisuuden. Tehtävävalinnan, aktiivisen tehtävän tarkistuksen ja `data/tehtava.json`-tiedoston muodostamisen on muodostettava turvallisesti suojattu kokonaisuus. Sama hallintamekanismi koordinoi tehtävänmuodostuksen, määräajanvalvonnan sekä myöhemmän vastaanotto-/käsittelyketjun. Pelkkä GitHub Actions concurrency -ryhmä ei riitä, jos tilan tarkistus ja kirjoitus eivät ole atomisia. Erillistä lukituspalvelua, rinnakkaisia raportointiajoja tai tehtävän etenemisen erillistä tilatiedostoa ei lisätä.
- #305 toteuttaa määräajan valvonnan ja määrityksissä/resolved_configissa määritellyt rajatut käsittely- ja uudelleenyritykset. Yritysrajat, laskentatapa ja viiveet ovat konfiguroitavia, eivät kovakoodattuja. Timeout kirjataan vastaanottajan lopputilana `timed_out`, ei tuottajan `failed`-tuloksena. Myöhäinen toimitus voidaan käsitellä vain hyväksytyn alkuperäiseen `run_id`-ajoon sidotun mallin rajoissa.
- #306 yhdistää valinnan, triggerit, sarjallisuuden ja määräaikojen hallinnan suoritusohjaukseksi. Käynnistystarkistusten historia pidetään erillään raportointiajoista. Tyhjä jono ei muodosta raportointiajoa. Tarkistuskatko havaitaan vertaamalla viimeisimmän onnistuneen tarkistuksen ajankohtaa 15 minuutin tavoiteväliin; yksittäistä toteutumatta jäänyttä GitHub-ajastustapahtumaa ei väitetä tunnistettavan.
- Vaiheessa ei toteuteta raportintuottajan käynnistämistä tai sen ajastuksen muuttamista, toimituksen täyttä vastaanottoa, RSS-julkaisua, älykästä ylläpitotoimintaa eikä Valvomon käyttöliittymää. Ne kuuluvat myöhempiin vaiheisiin.
- Nykyisiä aiheita, maintenance-määrityksiä, lähderekisteriä, ajastuksia tai automaatioita ei aktivoida tai muuteta.

**Tuotokset:** deterministinen tehtäväehdokkaiden valinta, yhteinen sarjallinen suoritusohjaus, yhden aktiivisen tehtävän hallinta, määräaikojen ja rajattujen uudelleenyritysten käsittely sekä käynnistystapahtumien jäljitettävyys.

**Testaus:** jokaisen toteutustiketin yhteydessä testataan sen muutoksen laajuuteen kuuluvat valinta-, trigger-, rinnakkaisuus-, aikaraja-, virhe- ja palautumistapaukset. Vaiheen 15 järjestelmätason päästä päähän - ja laajat palautumistestit säilyvät erillisinä. Testitulokset kirjataan toteutustiketteihin ennen niiden sulkemista.

**Riippuvuudet:** vaiheet 3–5 on toteutettu ja hyväksytty. #302 ja #303 voidaan toteuttaa rinnakkain; #304 riippuu molemmista, #305 riippuu #304:stä ja #306 koko toteutusketjusta.

**Toteutuksen välivaihe 1.12.2026:** ohjelmistorepoon lisättiin `scripts/task_queue.py`, `tests/test_task_queue.py` ja `docs/task-queue.md`. Ne toteuttavat ja testaavat normalisoitujen ehdokkaiden deterministisen valinnan, vanhenemisen, maintenance-triggerien kelpoisuussäännöt, määräajan umpeutumisen sekä konfiguroitavan ja idempotentin teknisen uudelleenyrityksen. CI-ajossa #46604887159 kaikki 111 Python-testiä läpäisivät. Dokumentaation laaduntarkistus #46604750369 onnistui.

**Toteutuksen rajat:** tämä välivaihe ei vielä muodosta ehdokkaita instanssin konfiguraatiosta, laske cron-ajastuksia, lue tapahtuma-/manuaalipyyntöjen lähteitä, rakenna tehtäväpyyntöä, päivitä kanonista aktiivista tehtävää tai suorita atomista Git-commit/CAS-kirjoitusta. Se ei myöskään lisää instanssiin ajastettua työnkulkua. Näiden tietojen tietosopimukset hyväksyttiin 1.12.2026 ja kirjattiin toteutussuunnitelmaan sekä aihekohtaisiin teknisiin ohjeisiin. Ne eivät ole vielä skeemoissa tai instanssissa toteutettuja: seuraavaksi lisätään kentät ja rakenteet skeemoihin, instanssin määrityksiin, toiminnalliseen validointiin ja muutoksen laajuuden testeihin ennen kuin suoritusohjaus otetaan käyttöön. Nykyisessä instanssissa ei ole käytössä olevia aiheita tai ylläpitotehtäviä, joten mitään tehtävää ei muodostettu.

**Nykytila:** tiketit #301–#306 ovat edelleen avoimia ja keskeneräisiä. Ensimmäinen yhteisten suorituslogiikan sääntöjen toteutus on tehty; instanssikohtainen ehdokkaiden muodostus, triggerien lähteet, atominen tehtäväpyynnön kirjoitus ja 15 minuutin suoritusohjaus ovat jäljellä. Vaiheen 15 järjestelmätason testejä ei ole aloitettu.

### Vaihe 7 – Toimitus- ja tulossopimukset

**Tavoite:** määritellä ja validoida seuranta- ja ylläpitotehtävien erilliset toimitusmuodot.

Mahdolliset tehtäväkokonaisuudet:
- tracking-tehtävän toimituspaketin rakenne ja tulossopimus;
- maintenance-tehtävän toimituspaketin rakenne ja tulossopimus;
- yhteiset toimituksen tunnisteet ja tehtäväpyyntöön sitominen;
- tehtäväluokkakohtaiset pakolliset ja kielletyt kentät;
- toimituspakettien validointi ja virhepalautteet;
- tehtäväluokkien välisten tietojen sekoittumisen estävät testit.

**Tuotokset:** erilliset toimitussopimukset ja vastaanoton käyttöön soveltuvat validoijat.

**Riippuvuudet:** vaiheet 5 ja 6. Seurantatehtävän RSS-vaatimuksia ei sovelleta ylläpitotehtävään.

### Vaihe 8 – Kanoniset ajotiedot ja tapahtumahistoria

**Tavoite:** toteuttaa ajon pysyvä tietue, muuttumaton tapahtumahistoria ja tehtäväluokkakohtaiset tilat.

Mahdolliset tehtäväkokonaisuudet:
- kanonisen `run.json`-ajotietueen rakenne ja elinkaari;
- yhteisen `events.jsonl`-tapahtumahistorian rakenne;
- tracking- ja maintenance-ajojen tilamallit;
- tapahtumien järjestyksen, jäljitettävyyden ja append-only-periaatteen toteutus;
- hyväksyntä-, hylkäys-, korjaus- ja myöhäisen toimituksen tapahtumat;
- ajotietojen validointi ja palautumistestit;
- arkistoinnin ja tietueiden välisen viittauseheyden tarkistus.

**Tuotokset:** luotettava ajohistoria ja tapahtumaketju.

**Riippuvuudet:** vaiheet 5–7.

### Vaihe 9 – Raportintekijän perusprompti ja ohjeviittaukset

**Tavoite:** versioida yhteinen raportintekijän perusprompti ja tehtäväpyynnön ohjeviittaukset.

Mahdolliset tehtäväkokonaisuudet:
- yhteisen peruspromptin sisältö ja vastuurajat;
- tehtäväpyynnön ohjeviittausten rakenne ja noutoperiaate;
- ohjelmisto- ja instanssirepon ohjeiden erottelu;
- promptien rekisteröinti ja version eheyden tarkistus;
- promptin ja tehtäväpyynnön yhteensopivuustestit;
- esimerkkitehtävän läpikäynti ilman tuotantokäyttöön siirtymistä.

**Tuotokset:** versionhallittu raportintekijän perusohje ja täsmälliset ohjeviittaukset.

**Riippuvuudet:** vaiheet 3–5. Promptien versionhallinnassa noudatetaan `prompts/README.md`-ohjetta.

### Vaihe 10 – Toimituksen vastaanotto ja tietoturvaportti

**Tavoite:** toteuttaa deterministinen toimituksen vastaanotto, validointi ja hyväksyntä/hylkäys.

Mahdolliset tehtäväkokonaisuudet:
- toimituksen yhdistäminen aktiiviseen tehtäväpyyntöön;
- toimituspaketin tiedostojen ja rakenteen validointi;
- tunnisteiden, revisioiden ja tehtäväluokan vastaavuuden tarkistus;
- kaksoistoimitusten ja virheellisten toimitusten käsittely;
- A16:n pakolliset tietoturvatarkistukset vastaanottoketjuun;
- tarkistusten epäonnistumisen vaikutus hyväksyntään ja julkaisuun;
- vastaanottotapahtumien ja virhetilanteiden kirjaaminen;
- hyväksytyn ja hylätyn toimituksen päästä päähän -testit.

**Tuotokset:** toimituksen hallittu vastaanotto ja pakolliset tietoturvaportit.

**Riippuvuudet:** vaiheet 7–9. Pakollisia tietoturvatarkistuksia ei siirretä myöhempään laatutarkistusvaiheeseen.

### Vaihe 11 – Idempotentti RSS-julkaisu

**Tavoite:** julkaista vain hyväksytyt seurantatulokset oikeaan RSS-syötteeseen ja varmistaa julkaisun onnistuminen.

Mahdolliset tehtäväkokonaisuudet:
- hyväksytyn RSS-itemin muodostus ja oikean syötepolun ratkaisu;
- RSS/XML-skeeman ja sisältövaatimusten validointi;
- idempotenssi, GUID-yksilöllisyys ja kaksoisjulkaisun esto;
- korjauspäivitysten ja historian säilyttämisen säännöt;
- GitHub Pages -rakennuksen ja julkaisun toteutus;
- julkaisun jälkeinen tiedoston ja sisällön varmennus;
- julkaisun epäonnistumisen ja uudelleenyrityksen käsittely;
- RSS-julkaisun integraatio- ja palautumistestit.

**Tuotokset:** validoitu, idempotentti ja varmennettu RSS-julkaisuketju.

**Riippuvuudet:** vaiheet 8 ja 10.

### Vaihe 12 – Älykäs ylläpito ja ihmisen hyväksyntä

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

### Vaihe 13 – Etusivu ja Valvomo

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

**Riippuvuudet:** käyttöliittymän tietotarpeiden osalta vaiheet 3, 8, 10 ja 12. Toteutus voidaan jakaa näkymäkohtaisiin tiketteihin, mutta yhteinen runko ja tietosopimukset on sovittava ensin.

### Vaihe 14 – RSS-lukija ja saavutettavuus

**Tavoite:** varmistaa RSS-lukijan yhteensopivuus ja käyttöliittymien saavutettavuus.

Mahdolliset tehtäväkokonaisuudet:
- julkaistujen syötteiden ja RSS-lukijan yhteensopivuuden testaus;
- RSS-lukijan syötteiden löytämisen ja sisällön esittämisen toimivuus;
- pitkien raporttien, lähdelinkkien ja metatietojen esitystapa;
- käyttöliittymien semanttinen rakenne ja otsikkohierarkia;
- näppäimistökäyttö, näkyvä fokus, kontrastit ja tekstivastineet;
- responsiivisuus ja zoomaus;
- automaattiset saavutettavuustarkistukset sekä soveltuvat manuaaliset testit;
- testaamatta jäävien manuaalisten tarkistusten kirjaaminen erillisiin backlog-tehtäviin.

**Tuotokset:** toimiva RSS-lukijan yhteensopivuus ja dokumentoidut saavutettavuustarkistukset.

**Riippuvuudet:** RSS:n osalta vaihe 11; käyttöliittymien osalta vaihe 13. WCAG-tasoa ei väitetä saavutetuksi ilman asianmukaista testausta.

### Vaihe 15 – Integraatio-, palautumis- ja kokonaisuustestit

**Tavoite:** todentaa koko ohjelmiston toiminta yhdessä ohjelmisto- ja instanssirepositorion kanssa.

Mahdolliset tehtäväkokonaisuudet:
- päästä päähän -testit tehtävän valinnasta julkaisuun;
- tracking- ja maintenance-tehtäväluokkien erilliset sekä yhteiset integraatiotestit;
- virheellisten, myöhäisten, toistuvien ja keskeytyneiden toimitusten testit;
- jonon, määräaikojen ja uudelleenyritysten palautumistestit;
- RSS-historian, ajotietojen ja tapahtumahistorian eheyden testit;
- ohjelmisto- ja instanssirevision kiinnityksen testaus;
- GitHub Actions -oikeuksien, riippuvuuksien ja tietoturvaporttien tarkistus;
- dokumentaation, skeemojen, linkkien ja määritysten kokonaisjohdonmukaisuuden katselmointi;
- käyttöliittymien selaimessa tehtävä tarkistus soveltuvin osin.

**Tuotokset:** dokumentoitu näyttö ensimmäisen version hyväksyttyjen toimintojen yhteentoimivuudesta ja palautumisesta.

**Riippuvuudet:** vaiheet 2–14. Yksittäisten toteutusten yksikkö-, muutoksen laajuiset integraatio-, negatiiviset ja regressiotestit tehdään niiden omien toteutustikettien yhteydessä. Vaiheen 15 erilliset tiketit kattavat järjestelmätason testikokonaisuudet, kuten päästä päähän -testauksen, laajan palautumis- ja tietoturvavarmennuksen sekä kokonaisuuden integraatiotestauksen. Tässä vaiheessa ei paikata aiemmista toteutustiketeistä puuttuvia perustason testejä.

### Vaihe 16 – Nykyisten automaatioiden mahdollisen siirtymän erillinen suunnittelu

**Tavoite:** arvioida mahdollinen siirtymä nykyisistä automaatioista uuteen järjestelmään erillisenä päätöksenä.

Mahdolliset tehtäväkokonaisuudet:
- siirtymän tarpeen ja rajauksen arviointi;
- nykyisten automaatioiden, ajastusten, ohjeiden ja tietojen kartoitus;
- aihe- ja tehtäväkohtaisten vastaavuuksien suunnittelu;
- tietojen säilyttämisen ja mahdollisen historian siirron arviointi;
- siirtymän riskit, palautumissuunnitelma ja hyväksymiskriteerit;
- käyttäjän erillinen päätös siitä, toteutetaanko siirtymä.

**Tuotokset:** siirtymäsuunnitelma ja erillinen hyväksymispäätös tai perusteltu päätös olla siirtymättä.

**Riippuvuudet:** uuden järjestelmän kokonaisuuden arviointi vaiheen 15 jälkeen. Tämä vaihe ei ole lupa muuttaa nykyisiä automaatioita, ajastuksia, ohjeita tai kohdekeskusteluja.

## 3. Vaiheiden väliset riippuvuudet ja rinnakkaisuus

Pääasiallinen etenemispolku on:

1. Perustan varmistaminen.
2. Instanssin perustiedot ja ohjelmistokiinnitys.
3. Instanssin määritykset ja rekisterit.
4. Skeemat ja validoinnit.
5. Tehtäväpyynnön tietosopimus.
6. Jono ja suoritusohjaus.
7. Toimitus- ja tulossopimukset.
8. Ajotiedot ja tapahtumahistoria.
9. Raportintekijän perusprompti ja ohjeviittaukset.
10. Vastaanotto ja tietoturvaportti.
11. RSS-julkaisu.
12. Älykäs ylläpito.
13. Etusivu ja Valvomo.
14. RSS-lukija ja saavutettavuus.
15. Integraatio- ja kokonaisuustestit.
16. Mahdollisen siirtymän erillinen suunnittelu.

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

## 6. Rajaukset

Tämä tehtäväkartta ei:
- muuta hyväksytyn toteutussuunnitelman sisältöä tai vaiheiden järjestystä;
- luo automaattisesti GitHub-issueita myöhemmistä vaiheista;
- käynnistä vaihetta 3 ennen vaiheen 2 hyväksyntää;
- oikeuta nykyisten automaatioiden, ajastusten, ohjeiden tai kohdekeskustelujen muuttamiseen;
- ota käyttöön haarasuojausta, pakollista PR-hyväksyntää tai vakavan tuotantokäytön menettelyjä;
- muuta myöhempiin versioihin rajattuja ominaisuuksia ensimmäisen version vaatimuksiksi.

## 7. Muutoshistoria

- **0.1.16 (1.12.2026):** kirjattiin vaiheen 6 hyväksytyt tietosopimukset: `initial_due_at`, instanssin reiluusasetukset, tehtävätyyppi- ja ylläpitotehtäväkohtaiset suorituspolitiikat, yksilölliset manuaalipyynnöt, tapahtumatriggerien kulutuksen jäljitettävyys sekä concurrency- ja Git fast-forward/CAS -pohjainen atominen tehtävänvaraus. Täsmennettiin vaiheen 6 ehdokkaiden valinta vastaamaan hyväksyttyä tehtäväluokkien reiluusmallia.\n\n- **0.1.15 (1.12.2026):** lisättiin yhteisen tehtäväjonon ensimmäinen testattu sääntömoottori (`scripts/task_queue.py`), 15 yksikkötestiä sekä `docs/task-queue.md`. CI:n kaikki 111 Python-testiä ja dokumentaation laaduntarkistus onnistuivat. Täsmennettiin, että instanssikohtainen ehdokkaiden muodostus, triggerien syötelähteet, aktiivisen tehtävän atominen kirjoitus ja ajastettu suoritusohjaus ovat edelleen keskeneräisiä; vaiheen 6 tikettejä ei suljettu.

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
