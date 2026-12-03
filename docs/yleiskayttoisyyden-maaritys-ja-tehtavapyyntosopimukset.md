# Yleiskäyttöisyyden määritys- ja tehtäväpyyntösopimukset

**Versio:** 1.0.7  
**Päiväys:** 3.12.2026  
**Tila:** määritys- ja tehtäväpyyntösopimukset sekä ihmisluettavat määritystunnisteet toteutettu issueessa #335; V1:n muuttumaton ylläpitopyyntösopimus säilyttää UUIDv4-aliassillan  
**Liittyvä arkkitehtuuriperiaate:** [Yleiskäyttöinen tiedonkeruu ja julkaiseminen](yleiskayttoinen-tiedonkeruu-ja-julkaiseminen.md)  
**Suunnittelutiketti:** [#308](https://github.com/mikknikk/aiheseurain/issues/308)

## 1. Tarkoitus ja rajaus

Tämä dokumentti määrittelee yleiskäyttöisyyden edellyttämät määritys- ja tehtäväpyyntösopimusten muutokset toteutussuunnitelman vaiheisiin 3–5. Se täsmentää nykyisten tracking- ja maintenance-sopimusten säilyttämisen sekä uuden production-tehtäväluokan.

Tämä dokumentti kuvaa hyväksyttyä määritys- ja tehtäväpyyntösopimusten suunnitteluratkaisua sekä sen toteutuksen perustaa. Tunnistekäytännön täsmennys ja yhteensopivuus toteutetaan erillisessä issueessa #335 suoraan ohjelmistorepositorion `main`-haaraan.

Tavoitteena ei ole muuttaa kaikkea yhdeksi yleiseksi, heikosti validoiduksi JSON-objektiksi. Jokaisella käsitteellä ja aineistolla on oma vastuunsa, skeemansa ja versionhallintansa.

## 2. Keskeiset ratkaisut

### Pysyvien määritystunnisteiden muoto

`production_task_id` ja `maintenance_task_id` ovat pysyvien tehtävämääritysten ihmisluettavia slug-tunnisteita. Ne vastaavat määritystiedoston nimeä ilman `.json`-päätettä ja säilyvät vakaina, vaikka asetuksia tai ohjeita päivitetään. Historiallinen UUIDv4 voidaan säilyttää määrityksen `legacy_ids`-kentässä, jotta aiemmat arkistoidut pyynnöt, ajot ja toimitukset voidaan edelleen yhdistää oikeaan määritykseen. V2-pyynnöt ja tehtävät käyttävät aina kanonista slug-tunnistetta. V1:n muuttumattomassa ylläpitotehtäväpyyntösopimuksessa käytetään tarvittaessa ensimmäistä UUIDv4-aliasta. Yksittäisten pyyntöjen, ajojen, toimitusten ja tapahtumien tunnisteet pysyvät UUIDv4-muodossa. `tracking_id` säilyy tässä muutoksessa nykyisessä UUIDv4-muodossaan.


1. **Tehtäväluokka, tehtävätyyppi ja suoritustapa ovat eri asioita.**
   - `task_class` määrää tehtävän ohjaus- ja elinkaarisäännöt: `tracking`, `production` tai `maintenance`.
   - `task_type` kertoo, mitä aineistolle tehdään. Se ei määrää tehtäväluokkaa, aikataulua eikä julkaisumuotoa.
   - Käynnistystapa (`manual`, `scheduled`, `event`) kuvaa, miksi suoritus käynnistyi. Se ei määrää käsittelyä eikä tulosmuotoa.

2. **Aihe ei ole tehtävän pakollinen tunniste.**
   - Tracking-tehtävässä `topic_id` ja `tracking_id` ovat pakollisia.
   - Production-tehtävässä `topic_id` on valinnainen. Tehtävä voi käsitellä aihetta, mutta myös yksittäistä kysymystä, aineistoa, vertailua tai toimituksellista kokonaisuutta.
   - Maintenance-tehtävän kohde kuvataan nykyisellä `scope`-rakenteella.

3. **Profiilit ovat valinnaisia, tehtävätyyppiin sidottuja asetuskokonaisuuksia.**
   - Tracking säilyttää nykyisen profiililistan ja sen järjestyksen.
   - Production voi käyttää nollaa tai useita profiileja. Profiilit täydentävät tehtävätyypin asetuksia, mutta eivät ole yksittäisen tuotantotehtävän pakollinen ehto.
   - Maintenance ei käytä tracking-/production-profiileja.

4. **Aikaväli ja historia ovat tehtävän luonteen mukaisia, eivät yhteisiä pakollisia kenttiä.**
   - Tracking säilyttää pakollisen `period`-kentän ja RSS-historian nykyisessä sopimusversiossa.
   - Production käyttää `period`-kenttää vain, jos tehtävän syöte tai tehtävätyypin käsittely sitä edellyttää. Aikaväli ei ole sama asia kuin ajastus.
   - Maintenance ei käytä `period`- eikä RSS-`history`-kenttää.
   - Yleismallin tehtäväpyynnössä aiemman julkaisun tai adapterin tilatieto välitetään jatkossa tyypitettynä syöte-/tilaviittauksena. RSS-historian tiedostopolku ei ole kaikkien tracking-tehtävien eikä tuotantotehtävien yleinen vaatimus.

5. **Julkaiseminen irrotetaan tehtävätyypistä.**
   - Tehtävätyypin määritys kuvaa käsittelyn ja asetusten validoinnin, ei RSS-, HTML- tai muuta julkaisumuotoa.
   - Julkaisukohteet määritellään tehtävän tai seurattavan yhdistelmän yhteydessä.
   - Yksi suoritus voi tuottaa useita tyypitettyjä aineistoja ja nolla tai useita julkaisuja. Julkaisukohteen puuttuminen ei tee onnistuneesta aineiston tuottamisesta epäonnistunutta.

6. **Käynnistyksen syy kuvataan yhtenäisellä trigger-rakenteella.**
   - Uudessa tehtäväpyynnössä kaikilla tehtäväluokilla on yhteinen käynnistystiedon rakenne.
   - Tracking-tehtävä käynnistyy nykyisessä mallissa ajastetusti; production voi käynnistyä manuaalisesti, ajastetusti tai tapahtumasta; maintenance säilyttää nykyiset vaihtoehtonsa.
   - Triggerin toteutunut lähde ja ajankohta tallennetaan tehtäväpyyntöön. Jonon valitsema erääntymishetki ei ole sama asia kuin pyynnön muodostamishetki.

7. **Nykyinen sarjallinen suoritusmalli säilyy.**
   - Yksi aktiivinen tehtävä kerrallaan.
   - Tehtäväpyynnön skeemamuutos ei itsessään ota käyttöön uutta rinnakkaisuutta, ajastusta tai automaattista käynnistystä.

## 3. Määritysmalli

### 3.1 Tehtävätyyppi

Tehtävätyyppi säilyy yhteisenä, uudelleenkäytettävänä käsittelyn määrittelynä. Sen vastuut ovat:
- tunniste ja kuvaus;
- asetusskeema, oletusasetukset ja sallitut ylikirjoitukset;
- käsittelyn tarkoitus ja syötteiden vaatimukset;
- lähteiden oletus- ja pakollisuusvaatimukset silloin kun niitä tarvitaan;
- ohjeviittaus;
- tehtävän ja vastaanoton tekninen suorituspolitiikka.

Tehtävätyyppi ei määritä julkaisukanavaa. Nykyisen tehtävätyyppiskeeman `reporting`-lohko (`delivery_format`, `include_full_report`, `rss_link_element`) poistuu uuden määritysversion tavoitemallista ja sen vastuu siirtyy julkaisukohteille.

Nykyinen `processing.period_required` korvataan uudessa määrityksessä yksiselitteisemmällä `period_requirement`-arvolla:
- `required`: tehtävätyyppi edellyttää käsiteltävää aikaväliä;
- `optional`: aikaväli voidaan antaa, mutta sitä ei vaadita;
- `not_used`: käsittely ei käytä aikaväliä.

Tämä määrittelee käsittelyn syötevaatimuksen. Se ei määrittele tehtävän toistumisväliä tai suorituksen aikataulua.

### 3.2 Tracking-määritys

Nykyinen aihekohtainen tracking-määritys säilyy nykyisenä käsitteenä: yksi tiedosto kuvaa aihe–tehtävätyyppi-yhdistelmän ja sen profiilit, asetukset, lähdevalinnan ja suoritusvälin. Nykyinen `tracking_id` säilyy tämän yhdistelmän pysyvänä tunnisteena.

Uuteen määritysversioon lisätään julkaisukohteet erillisenä valinnaisena luettelona. RSS-kohde siirtää nykyisen tehtävätyypin raportointiasetuksen omaksi adapteriasetuksekseen. Tämä mahdollistaa esimerkiksi saman käsittelyn aineiston julkaisemisen HTML-muodossa ja valikoituna RSS-syötteenä ilman, että käsittelytyyppi muuttuu.

### 3.3 Production-tehtävän määritys

Production-tehtävälle lisätään oma instanssimäärityksen tyyppi. Se ei ole aihe–tehtävätyyppi-yhdistelmä eikä saa `tracking_id`-tunnistetta.

Määrityksen tavoitekentät:
- `schema_version`: määrityksen sopimusversio;
- `production_task_id`: pysyvä, ihmisluettava slug-tunniste;
- `task_type`: käsittelyn määrittävä tehtävätyyppi;
- `topic_id`: valinnainen aiheviittaus;
- `profiles`: valinnainen, järjestetty profiililista;
- `settings`: tehtäväkohtaiset asetukset;
- `inputs`: valinnaiset revisioidut syöteaineistoviittaukset;
- `source_registry` ja `source_selection`: valinnaiset lähteiden käyttöä ohjaavat viittaukset ja rajaukset;
- `publication_targets`: nolla tai useampi julkaisukohde;
- `instruction`: tehtävän ohjeviittaus;
- `execution`: suoritustavan määritys;
- `execution_policy`: nykyisen kaltainen määräaika- ja retry-politiikka.

Production-tehtävän määritys voi olla kertaluonteinen tai toistuva. Kertaluonteinen manuaalinen pyyntö ei edellytä ennalta luotua pysyvää tehtävämääritystä: pyyntö voi sisältää saman rakenteen mukaiset tehtäväkohtaiset arvot ja viitata tehtävätyypin määritykseen. Uudelleenkäytettävä tai ajastettu tuotantotehtävä voidaan tallentaa instanssin `config/production-tasks/`-hakemistoon. Manuaalinen pyyntö ja toistuvan tehtävän määrittely ovat eri aineistoja; niitä ei pidä sekoittaa toisiinsa.

### 3.4 Suoritustapa ja ajastus

Suoritustapa kuvataan tehtävän määrityksessä `execution`-rakenteella:
- `mode`: `manual`, `scheduled` tai `event`;
- `schedule`: ajastetun suorituksen aikataulutunniste tai aikataulukuvaus;
- `event_type`: tapahtumaperusteisen käynnistyksen tapahtumatyyppi.

Ehdollisuus:
- `manual`: ei vaadi ajastus- eikä tapahtumakenttiä;
- `scheduled`: edellyttää ajastusmääritystä;
- `event`: edellyttää tapahtumatyyppiä.

Tehtäväpyynnön `trigger` tallentaa toteutuneen käynnistyksen:
- manual: `request_id`, `requester_id`, `observed_at`;
- scheduled: `schedule`, `scheduled_at`, `observed_at`;
- event: `event_type`, `event_id`, `source_run_id`, `observed_at`.

Ajastuksen toteutus kuuluu yhteiseen jonotarkistukseen: ulkoinen cron käynnistää jonotarkistuksen, joka laskee `scheduled`-määritysten erääntymiset. GitHub Actions `schedule`-triggeriä tai ulkoisen cronin aikataulua ei muuteta. Tapahtumalähteenä käytetään kanonista V2-ajohistoriaa. Toteutus ja palautumissäännöt on toteutettu issueessa #333.

### 3.5 Ihmiskäyttäjän manuaalinen production-pyyntö

Manuaalinen käynnistys tehdään erillisellä pyyntötietueella, ei muuttamalla pysyvää production-määritystä eikä asettamalla `execution.mode`-arvoa automaattisesti. Instanssirepositorion `data/production-requests/{request_id}.json` sisältää `schema_version`, UUIDv4-`request_id`, `production_task_id`, `requester_id`, offsetillisen `requested_at`-aikaleiman ja perustelun `reason`.

Jonotarkistus varmistaa, että tehtävämääritys on käytössä ja sen `execution.mode` on `manual`. Pyyntö on muuttumaton, se voidaan kuluttaa vain kerran, ja sen tunniste sekä pyytäjä kirjataan tehtäväpyynnön `trigger`-rakenteeseen. Pyyntö ei kopioi eikä ylikirjoita tehtävän `settings`-arvoja. Tehtäväpyynnön snapshot muodostetaan aina kiinnitetyistä tehtävätyyppi-, profiili-, aihe- ja production-määrityksistä.

Jos production-tehtävä viittaa aiheeseen, `topic_id` tarkistetaan olemassa olevaksi ja tehtävätyypin kanssa yhteensopivaksi. Kun tehtävän tarkoitus on laajentaa aiempaa aihekohtaista tutkimusta, aiheviittaus annetaan eksplisiittisesti. Pelkkä samankaltainen otsikko ei luo tai valitse aiempaa tutkimusidentiteettiä.

## 4. Tehtäväpyyntö 2.0.0 -tavoitemalli

### 4.1 Versiointi

Nykyinen `task-request.schema.json` ja tehtäväpyyntöversio `1.0.0` säilytetään muuttumattomana tracking- ja maintenance-tehtävien historiallisena sopimuksena. Yleiskäyttöinen tehtäväpyyntö otetaan käyttöön uutena MAJOR-versiona `2.0.0`, omalla skeematiedostolla ja pysyvällä `$id`-tunnisteella. Vanhaa skeemaa ei ylikirjoiteta eikä vanhoja tehtäväpyyntöjä migroida muuttamalla niiden sisältöä.

Uuden sopimuksen on hyväksyttävä vanhat luokat selkeästi määritellyllä v2-esityksellä. V1:n ja v2:n rakenteita ei sekoiteta samaan tietueeseen eikä versio päätellä puuttuvista kentistä.

### 4.2 Yhteiset kentät

V2:n yhteiset kentät:
- `schema_version`: `2.0.0`;
- `task_class`: `tracking`, `production` tai `maintenance`;
- `run_id`: yksittäisen suorituksen tunniste;
- `software_revision` ja `instance_revision`: muuttumattomat Git-revisiot;
- `issued_at` ja `deadline_at`: tehtäväpyynnön muodostamishetki ja määräaika;
- `inputs`: nolla tai useampi tyypitetty ja revisioitu syöteviittaus;
- `instructions`: revisioidut ohjeviittaukset;
- `resolved_config`: tehtävän suoritukseen ratkaistut asetukset, mukaan lukien suojattu IANA-aikavyöhyke ja suorituspolitiikka;
- `trigger`: toteutuneen käynnistyksen lähde ja ajankohta.

Yhteisten kenttien merkitys pysyy samana tehtäväluokasta riippumatta. `inputs` voi olla tyhjä, mutta kenttä on aina mukana. `instructions` säilyy vähintään yhden ohjeviittauksen luettelona. Asetussnapshot ei sisällä salaisuuksia.

### 4.3 Tehtäväluokkakohtainen kenttämatriisi

| Kenttä | Tracking | Production | Maintenance |
|---|---|---|---|
| `topic_id` | Pakollinen | Valinnainen | Ei käytössä |
| `task_type` | Pakollinen | Pakollinen | Ei käytössä; käyttää `maintenance_type_id` |
| `tracking_id` | Pakollinen | Ei käytössä | Ei käytössä |
| `production_task_id` | Ei käytössä | Pakollinen | Ei käytössä |
| `maintenance_task_id` | Ei käytössä | Ei käytössä | Pakollinen |
| `maintenance_type_id` | Ei käytössä | Ei käytössä | Pakollinen |
| `profiles` | Pakollinen luettelo, voi olla tyhjä | Valinnainen luettelo | Ei käytössä |
| `period` | Pakollinen | Tehtävätyypin `period_requirement`-arvon mukaan | Ei käytössä |
| `history` (RSS-historia) | V1:ssä pakollinen; V2:ssa vain adapterin tilana/tyypitettynä viittauksena, jos tarpeen | Ei yleinen vaatimus | Ei käytössä |
| `scope` | Ei käytössä | Ei käytössä | Pakollinen |
| `trigger` | Pakollinen, nykyisessä mallissa scheduled | Pakollinen, mikä tahansa kolmesta tilasta | Pakollinen, nykyiset kolme tilaa |

`profiles`-kentän puuttuminen ja tyhjä luettelo eivät ole sama asia. Tracking-tehtäväpyynnössä kenttä on aina pakollinen; production-tehtäväpyynnössä kentän voi jättää pois, kun profiileja ei valita. Tämä vastaa production-määrityksen valinnaista profiililuetteloa.

### 4.4 Aikavälin ehdollisuus

`period` on tehtäväpyynnön syöte, ei ajastus:
- Tracking: aina pakollinen nykyisen semantiikan mukaisesti.
- Production: mukana vain, jos `task_type.processing.period_requirement` on `required` tai käyttäjä on antanut valinnaisen aikavälin. `required` estää pyynnön muodostamisen ilman aikaväliä.
- Maintenance: kielletty.

Ajanjakso esitetään nykyisellä `from`- ja `to`-rakenteella; `to: null` säilyy avoimen loppuhetken merkityksenä. Aikaväliä ei päätellä ajon alkamisajasta.

### 4.5 Historia- ja tilaviittaukset

Nykyinen `history` on RSS-syötteen aiemman tiedoston revision osoittava tracking-spesifi kenttä. Sitä ei laajenneta yleiseksi historiakäsitteeksi. V2:ssa RSS-adapterin tarvitsema aiempi tila ilmoitetaan tyypitettynä `inputs`-viittauksena tai erillisen adapteritilan viittauksena, jonka tarkoitus ja formaatti ovat eksplisiittiset. Tehtäväpyynnön yleinen skeema ei sisällä oletusta polusta `feeds/{topic_id}/{task_type}.xml`.

Kaikki syöte- ja tilaviittaukset sidotaan täsmälliseen repositorioon, polkuun ja commit-SHA:han. Aiemman julkaisun sisältöä ei muokata.

## 5. Aineistojen ja julkaisujen skeemavastuut

Tässä suunnittelussa vahvistetaan seuraava skeemajako; varsinaiset toimitus- ja julkaisuskeemat toteutetaan toteutussuunnitelman vaiheessa 7 ja sen jälkeisissä vaiheissa:

| Vastuu | Skeemaperhe | Sisältö |
|---|---|---|
| Instanssin määritykset | `configuration/` | Aihe-, tehtävätyyppi-, profiili-, tuotantotehtävä- ja lähdemääritykset |
| Tehtäväpyyntö | `task/` | Tehtäväluokka, yhteiset kentät, luokkakohtaiset kentät, käynnistystieto, syöte- ja ohjeviittaukset |
| Toimituksen metatiedot | `delivery/` | Ajo, tuottaja, revisiot, tulostila ja laaduntarkistusten yhteenveto |
| Tyypitetyt tulosaineistot | tehtävätyyppikohtaiset skeemat | Varsinaiset tietueet ja aineistot; yksi suoritus voi tuottaa useita aineistoja |
| Julkaisut | `publication/` | Julkaisun identiteetti, versio, alkuperäinen ajo, formaatti ja sisältö-/artefaktiviittaus |
| Julkaisuadapterin asetukset | `publication/` tai `configuration/publication-target.schema.json` | RSS-, HTML- ja myöhemmät adapteriasetukset |

Toimituksen metatiedot eivät sisällä kaikkien tehtävätyyppien varsinaisia tietueita yhtenä geneerisenä rakenteena. Toimitus viittaa yhteen tai useampaan tyypitettyyn aineistoon ja nolla tai useampaan julkaisuun. Julkaisu voi sisältää tekstin tai viitata validoituun artefaktiin. Julkaisun formaatti ei muuta alkuperäisen tulosaineiston skeemaa.

Julkiseen Pages-aineistoon vietävä sisältö muodostetaan erikseen validoiduista julkaisuista. Raakoja toimituksia tai sisäisiä ajotietoja ei julkaista sellaisinaan. Julkaisuskeeman ja HTML:n turvallisen muodostamisen yksityiskohdat ratkaistaan vaiheessa 7/11, ei tehtäväpyynnön skeemassa.

## 6. Kenttäkohtainen yhteensopivuus ja migraatio

| Nykyinen sopimus/aineisto | Säilyvä nykyinen merkitys | Tavoitemallin muutos |
|---|---|---|
| `topic_id` | Trackingin aihetunniste | Pakollinen trackingissä, valinnainen productionissa |
| `tracking_id` | Aihe–profiili–tehtävätyyppi-yhdistelmän UUID | Säilyy vain trackingissä |
| `task_type` | Käsittelytyypin tunniste | Säilyy käsittelyn määrittäjänä, ei julkaisukanavan määrittäjänä |
| `reporting` tehtävätyypissä | Nykyinen RSS-raportointiasetus | Siirretään erilliseen julkaisukohteen määritykseen |
| `processing.period_required` | Nykyinen boolean | Korvataan v2:ssa `period_requirement`-enumilla |
| `profiles` | Trackingin järjestetty lista | Säilyy trackingissä; valinnainen productionissa |
| `interval` | Tracking-yhdistelmän toistumisväli | Säilyy vain trackingin aikataulutietona |
| `initial_due_at` | Trackingin ensimmäinen erääntymishetki | Säilyy trackingin jonotusmallissa; ei productionin pakolliseksi kentäksi |
| `source_registry` ja `source_selection` | Trackingin lähdevalinta | Säilyvät trackingissä; production voi käyttää vastaavia valinnaisia viittauksia |
| `history` | RSS-historian polku ja lähtörevisio | Ei yleinen kenttä; RSS-adapterin tila välitetään tyypitettynä viittauksena |
| `maintenance_task_id`, `maintenance_type_id`, `scope`, `trigger` | Maintenance-tehtävän tunnisteet, kohde ja käynnistys | Säilyvät merkitykseltään; triggerin rakenne yhdenmukaistetaan V2:ssa |
| `resolved_config` | Suoritukseen ratkaistut asetukset | Säilyy; sisältää tehtäväluokkakohtaisen asetussnapshotin, ei julkaisuhistoriaa |
| `inputs` | Revisioidut aineistoviittaukset | Säilyy yhteisenä; tukee myös tuotantotehtävän käyttäjän toimittamia syötteitä |

Migraatioperiaatteet:
- Nykyisiä skeematiedostoja ja `1.0.0`-tehtäväpyyntöjä ei muuteta jälkikäteen.
- Uusi tehtäväpyyntösopimus on `2.0.0` ja sillä on oma skeematiedosto ja `$id`.
- Uudet määrityssopimukset saavat omat uudet versiot. Yhteensopimattomia kenttämuutoksia ei tehdä PATCH- tai MINOR-version sisällä.
- Vanhoja instanssimäärityksiä ei pakoteta muuttamaan yhdellä kertaa. Validointi tunnistaa selvästi, minkä sopimusversion aineistoa käsitellään.
- Migraatio tehdään tarvittaessa rinnakkaisena lukutukena ja hallittuna uuden määrityksen käyttöönottona. Vanhoja ajoja, toimituksia, RSS-itemeitä tai julkaisuja ei kirjoiteta uudelleen.
- Instanssin aktiivinen tehtäväpyyntö sidotaan edelleen muuttumattomiin ohjelmisto- ja instanssirevisioihin. Salaisuuksia ei lisätä määrityksiin tai snapshotiin.

## 7. Toteutuksen vaiheistus ja tikettijako

Suunnittelun perusteella työ jaetaan seuraaviin erillisiin kokonaisuuksiin. Jokainen toteutustiketti sisältää oman muutoksen positiiviset ja negatiiviset testit, esimerkit ja dokumentaatiopäivitykset. Tiketit toteutetaan järjestyksessä ja suoraan `main`-haaraan.

- Vaihe 3: [#309 – Production-tehtävän ja julkaisukohteiden määritysmalli](https://github.com/mikknikk/aiheseurain/issues/309).
- Vaihe 4: [#310 – Tehtäväpyynnön 2.0.0 skeema](https://github.com/mikknikk/aiheseurain/issues/310).
- Vaihe 5: [#311 – Tehtäväpyynnön 2.0.0 instanssikäyttö ja yhteensopivuus](https://github.com/mikknikk/aiheseurain/issues/311).

1. **Vaihe 3 – Määrityssopimukset**
   - Lisää tuotantotehtävän määritysskeema ja tuotantotehtävien instanssirakenne.
   - Irrota julkaisukohteiden määritys tehtävätyypistä ja määritä julkaisukohteet tracking-/production-tehtävän yhteyteen.
   - Lisää tehtävätyypin uusi määritysversio, jossa käsittelyn periodivaatimus on yksiselitteinen eikä julkaisumuotoa ole kovakoodattu.
   - Säilytä vanhat määritykset ja dokumentoi migraatiopolku.

2. **Vaihe 4 – Uudet skeemat ja validointi**
   - Lisää tehtäväpyynnön v2-skeema ja luokkakohtaiset tuotantotehtävän kentät.
   - Lisää tuotantotehtävän, uuden tehtävätyypin ja julkaisukohteiden skeemat.
   - Päivitä skeemojen viittausten, versioiden ja esimerkkien tarkistus.
   - Toimituksen, tulosaineistojen ja julkaisujen täydet skeemat toteutetaan vaiheessa 7 tämän dokumentin määrittelemän vastuujaon mukaisesti.

3. **Vaihe 5 – Tehtäväpyynnön sopimus ja kanoninen aineisto**
   - Päivitä tehtäväpyynnön dokumentaatio ja v2-esimerkit.
   - Määrittele tehtäväpyynnön muodostamisen ja luokkakohtaisen validoinnin rajat.
   - Säilytä v1:n tracking- ja maintenance-esimerkit sekä niiden validointi.
   - Varmista, että production-tehtävä ei tarvitse tracking-tunnistetta, RSS-historiaa eikä toistuvaa aikaväliä.

4. **Myöhempi vaihe 6 – Jonotus ja suoritusohjaus**
   - Lisää production-tehtävien manuaalinen, ajastettu ja tapahtumaperusteinen valinta ja jonotus.
   - Säilytä yksi aktiivinen tehtävä kerrallaan ja sarjallinen käsittely.
   - Tätä ei toteuteta vaiheiden 3–5 sopimustiketeissä.

## 8. Toteutuksen eteneminen

| Kokonaisuus | Tila | Toteutus |
|---|---|---|
| Vaihe 3: tehtävätyyppien, tracking-määritysten, production-tehtävien ja julkaisukohteiden määritykset | Valmis | [#309](https://github.com/mikknikk/aiheseurain/issues/309) |
| Vaihe 4: tehtäväpyynnön 2.0.0 ja määritysten skeemojen laajennukset | Valmis | [#310](https://github.com/mikknikk/aiheseurain/issues/310) |
| Vaihe 5: tehtäväpyynnön v2:n instanssikäyttö ja yhteensopivuus | Valmis | [#311](https://github.com/mikknikk/aiheseurain/issues/311) |

Vaiheen 3 toteutuksessa lisättiin rinnakkaiset v2-tehtävätyyppi- ja tracking-määritysskeemat, production-tehtävän ja julkaisukohteen skeemat, asetusten ja viittausten toiminnallinen validointi sekä passiiviset esimerkit. Nykyiset v1-määritykset säilyivät muuttumattomina. Instanssirepon ohjelmistokiinnitys päivitettiin vasta, kun ohjelmistorepon testit olivat onnistuneet; myös instanssin käynnistysvalidointi onnistui. Production-esimerkki, v2-aihe-esimerkki ja niiden julkaisukohteet ovat pois käytöstä.

Vaiheen 4 toteutuksessa lisättiin tehtäväpyynnön rinnakkainen 2.0.0-skeema ja tracking-, production- ja maintenance-luokkien esimerkit. Skeema erottaa tehtäväluokat toisistaan, yhdenmukaistaa trigger-rakenteen, tekee trackingin aikavälistä pakollisen, sallii productionin valinnaisen aikavälin ja poistaa yleisen RSS-historiakentän. Productionin aihe- ja profiiliviittaukset ovat valinnaisia. V1-skeema ja sen esimerkit säilyivät muuttumattomina. Skeema- ja yksikkötestit onnistuivat.

Vaiheen 5 toteutuksessa instanssin toiminnallinen validointi tarkistaa v2:n tracking-, production- ja maintenance-pyynnöt, niiden revisioidut viittaukset, profiilit, syötteet, aikavälit, triggerit ja asetussnapshotit. Käynnistystyönkulku valitsee v1- tai v2-skeeman schema_version-arvon perusteella. V2-production-tehtävien manuaalinen, ajastettu ja tapahtumaperusteinen jonotus toteutettiin myöhemmin issueessa #333; nykyinen toteutus kirjoittaa V2-tehtävän ja runin arkistohaaraan jonotuksen yhteydessä. Käyttäjä hyväksyi 3.12.2026 tavoitemallin (#344), jossa kaikki jonossa ja käsittelyssä olevat V2-tehtävät sekä niiden operatiivinen run/event-tila säilytetään main-haarassa ja arkistoidaan vasta terminaalitilassa. Tämä säilytysmallin muutos ei kuulu vaiheiden 3–5 alkuperäiseen toteutukseen, eikä sitä ole vielä toteutettu. Instanssin V1-käyttö ja ajastukset säilyivät ennallaan. Ohjelmisto- ja instanssivalidoinnit onnistuivat.

## 9. Myöhemmässä julkaisukerroksessa täsmennettävät asiat

Vaiheiden 3–5 sopimukset ja instanssivalidointi ovat valmiit. Seuraavat yksityiskohdat kuuluvat myöhempään julkaisu- ja suorituskerrokseen, eivätkä estä v2-skeeman tai nykyisen v1-instanssin käyttöä:

- Julkaisukohteiden adapterikohtaiset `settings`-kentät, tulosaineistojen kohdepolut, HTML-sisällön sanitointi ja julkaisumanifesti määritellään vaiheessa 7 adapterien tarpeiden perusteella. Nykyinen yhteinen julkaisukohdeskeema sallii RSS- ja HTML-formaatit mutta ei lukitse adapterien sisäisiä asetuksia.
- Manuaalisen production-pyynnön yksilöi `trigger.request_id`; pyyntökohtainen sisältö ja ratkaistut asetukset ovat tehtäväpyynnön `resolved_config`-snapshotissa. Erillistä pysyvää ajastusmääritystä ei tarvita kertapyynnölle. Mahdollinen laajempi pyyntöjen auditointihistoria voidaan lisätä myöhemmin ajotapahtumiin.
- RSS-adapterin aiempi tila välitetään tarvittaessa tyypitettynä `inputs`-viittauksena, esimerkiksi `kind: rss_adapter_state`. Adapterikohtainen polku ja säilytysmuoto vahvistetaan julkaisukerroksen toteutuksessa.

V2-tehtäväpyynnön muodostus ja jonotus on toteutettu production-luokalle issueessa #333. Nykyinen tallennusmalli säilyttää tehtävän arkistohaarassa jo jonotuksessa; keskeneräisten tehtävien main-haaran operatiivinen säilytys ja terminaalitilan arkistointi toteutetaan erikseen issueessa #344. V1:n tehtäväpyyntösopimus säilyy muuttumattomana.

## 10. Muutoshistoria

- **1.0.7 – 3.12.2026:** päivitettiin vaiheen 5 ja V2-jonotuksen nykytilakuvaus #333:n toteutuksen mukaiseksi sekä erotettiin siitä käyttäjän hyväksymä mutta vielä toteuttamaton main-haaran operatiivisen säilytyksen tavoitemalli (#344).

- **1.0.4 – 1.12.2026:** kirjattiin vaiheen 5 instanssivalidointi, v1/v2-skeeman valinta, jonotuksen v2-suojaraja sekä vaiheiden 3–5 valmistuminen.
- **1.0.3 – 1.12.2026:** kirjattiin tehtäväpyynnön 2.0.0 skeeman ja kolmen tehtäväluokan esimerkkien toteutus sekä vaiheiden 3–4 valmistuminen.
- **1.0.2 – 1.12.2026:** täsmennettiin production-tehtäväpyynnön profiiliviittausten valinnaisuus: profiileja ei tarvitse ilmoittaa, kun niitä ei käytetä.
- **1.0.1 – 1.12.2026:** päivitettiin toteutuksen eteneminen: vaiheen 3 määritysmalli (#309) toteutettu ja validoitu; tehtäväpyynnön 2.0.0 skeema ja instanssikäyttö jatkavat issueissa #310–#311.
- **1.0.0 – 1.12.2026:** määriteltiin yleiskäyttöisen määritys- ja tehtäväpyyntömallin periaatteet, production-tehtävän määritys, tehtävätyypin ja julkaisukohteen erottaminen, tehtäväpyynnön v2-runko, kenttäkohtainen yhteensopivuus sekä toteutuksen vaiheistus.
