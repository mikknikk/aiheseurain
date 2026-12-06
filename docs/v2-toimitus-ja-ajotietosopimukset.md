# Yleiskäyttöiset v2-toimitus- ja ajotietosopimukset

**Versio:** 1.0.65  
**Tila:** aktiivinen yhteinen toimitus- ja ajotietosopimus kaikille tehtäväluokille  
**Päivitetty:** 6.12.2026

## 1. Tavoite

### Pysyvien määritystunnisteiden muoto

Toimitusten `task_ref`-rakenteessa välitetään määrityksen kanoninen tunniste sellaisenaan. Uudet `production_task_id`- ja `maintenance_task_id`-arvot ovat ihmisluettavia, vakaita slug-tunnisteita, eivät UUID-arvoja. Ne kuvaavat pysyvää tehtävämääritystä; yksittäinen ajo, toimitus ja tapahtuma yksilöidään edelleen UUID-tunnisteilla. Aiemmissa arkistoiduissa tehtävissä ja toimituksissa esiintyvät UUID-muotoiset määritystunnisteet hyväksytään edelleen taaksepäin yhteensopivuuden vuoksi, eikä historiallista aineistoa muokata. `tracking_id` säilyy nykyisessä muodossaan.

Tämä dokumentti määrittelee yleiskäyttöisen tiedonkeruu- ja julkaisualustan v2-toimituksen, tulosartefaktit, julkaisupyynnöt, kanonisen ajotietueen ja tapahtumahistorian.

Tehtäväpyyntö- ja run-sopimukset ovat versiota 2.0.0, tapahtumasopimus on versiota 2.0.0 ja toimitussopimus on versiota 2.3.0. Kaikki kolme tehtäväluokkaa käyttävät samaa toimitus- ja ajotietomallia; tehtäväluokka määrää vain luokkakohtaisen tulosrakenteen.

V2:n tarkoitus ei ole tehdä RSS:stä yleisen järjestelmän ydintä. Yksi ajo voi tuottaa rakenteisia aineistoja, dokumentteja, HTML-sivuja, kuvia tai muita tyypitettyjä artefakteja sekä nolla tai useita julkaisuja eri kohteisiin.

## 2. Sitovat suunnitteluperiaatteet

1. **Yksi tehtäväpyyntö, yksi ajo.** Ajon tunniste sitoo tehtäväpyynnön, toimitukset, artefaktit, tapahtumat, hyväksynnät ja julkaisut toisiinsa.
2. **Toimitus, ajotietue ja tapahtumahistoria ovat eri asioita.** Tuottaja ilmoittaa tuloksensa toimituspaketissa. Vastaanottaja ylläpitää kanonista ajotietuetta ja append-only-tapahtumahistoriaa.
3. **Artefaktit ovat yleisiä ja tyypitettyjä.** Yleinen sopimus ei rajoita tuloksia RSS-itemeihin tai uutisraportteihin. Artefaktin semanttinen tyyppi ja MIME-tyyppi ovat erillisiä.
4. **Artefakteja ja julkaisuja voi olla 0..N.** Yksi ajo voi tuottaa useita artefakteja, olla julkaisematta mitään tai pyytää useita erillisiä julkaisuja. Yksi artefakti voi olla usean julkaisun lähde.
5. **Julkaiseminen on vastaanottajan toiminto.** Tuottaja voi ehdottaa julkaisua viittaamalla artefaktiin ja julkaisukohteeseen. Se ei kirjoita suoraan julkiseen julkaisuhaaraan.
6. **Tehtäväluokka määrää tulosobjektin rakenteen.** Tracking-, production- ja maintenance-tulokset ovat toisensa poissulkevia. Luokan kenttiä ei sekoiteta.
7. **Tuottajan tulos ja vastaanottajan tila eivät ole sama asia.** Toimituksen vastaanotto, validointi, hyväksyntä, muutos, julkaisu ja ajon kokonaislopputila tallennetaan erillisinä.
8. **Historia on muuttumaton.** Korjaus tai uusi toimitus ei muuta aiempaa toimitusta, artefaktia, ajotietuetta tai tapahtumaa.
9. **V2 on ainoa aktiivinen sopimus.** V1:n tehtävä-, ajo- ja toimituspolkuja ei ylläpidetä rinnalla. Mahdollinen vanha aineisto säilytetään muuttumattomana historiatietona ilman V1-ajonaikaista lukupolkua.
10. **Salaisuuksia ei toimiteta.** Toimituksiin tai ajotietueisiin ei tallenneta käyttöoikeustunnuksia, salasanoja tai muita salaisuuksia.

## 3. V2-toimituspaketti

### 3.1 Yhteinen ulkokuori

V2-toimituksen yhteiset kentät:

| Kenttä | Merkitys |
|---|---|
| schema_version | 2.0.0 |
| task_class | tracking, production tai maintenance |
| run_id | tehtäväpyynnön ajo |
| delivery_id | toimituksen pysyvä tunniste |
| supersedes_delivery_id | valinnainen aiempi toimitus, jonka tämä nimenomaisesti korvaa |
| software_revision, instance_revision | ohjelmistorevisio on informatiivinen luontitieto; toimituksen instance_revision on vanhoissa toimituksissa valinnainen metatieto |
| task_ref | tehtäväluokkakohtaiset tunnisteet |
| producer | tuottajan tunniste ja versio; mallin ja palveluntarjoajan tiedot ovat valinnaisia |
| result | tuottajan tulos ja aikaleimat |
| artifacts | 0..N artefaktin manifestitietuetta |
| publication_requests | 0..N julkaisupyyntöä, jotka viittaavat artefakteihin ja määrityksen julkaisukohteisiin |
| quality_checks | tehtävätyypin edellyttämät yleiset laadunvarmistustarkistukset |
| class_result | tehtäväluokkakohtainen tulosobjekti |

Yhteinen result-objekti sisältää vähintään luokkakohtaisen status-arvon, started_at- ja completed_at-aikaleimat sekä lyhyen summary-yhteenvedon. Mahdolliset virhe-, rajoite- ja epävarmuustiedot kuvataan tehtäväluokan tulosobjektissa. Tyhjä artifacts-luettelo ei itsessään tarkoita onnistumista; tehtävätyypin tulossopimus määrittää, mitä artefakteja onnistunut tulos edellyttää.

Toimituksen tunnisteet ja revisiot tarkistetaan alkuperäistä tehtäväpyyntöä vasten. Tuottaja säilyttää saman delivery_id-tunnisteen saman toimituksen uudelleenlähetyksissä. Sisällöllinen korjaus muodostaa uuden toimituksen, jolla on uusi delivery_id ja viittaus korvattavaan toimitukseen; aiempaa toimitusta ei muokata.

### 3.2 Artefaktit

Jokainen artefakti kuvataan manifestissa vähintään seuraavilla kentillä:

- artifact_id: toimituksen sisällä yksilöllinen tunniste;
- artifact_type: vapaa, tehtävätyypin sopimuksen mukainen semanttinen tunniste;
- media_type: MIME-tyyppi;
- repository ja path: täsmällinen sijainti toimituspaketin sisällä;
- sha256: sisällön tarkistussumma;
- size_bytes: tiedoston koko;
- valinnaiset title, description, created_at ja derived_from-viittaukset. Johdannaisviittaus osoittaa saman toimituksen toiseen artefaktiin.

Toimituspaketin kanoninen rakenne on:

```text
deliveries/{delivery_id}/
  delivery.json
  artifacts/
    {artifact_id}.{ext}
```

Jokaisen artefaktin `repository` on `instance` ja `path` osoittaa saman toimituspaketin `artifacts/`-hakemistoon. Paketti ei saa sisältää manifestissa ilmoittamattomia tiedostoja, symbolisia linkkejä tai muita tiedostotyyppejä. Vastaanottaja tarkistaa paketin koko sisällön toimituksen vastaanottorevisiosta. Paketin yksilöivä polku ja tiedostoluettelo estävät sen, että samassa commitissa oleva ylimääräinen aineisto jäisi tarkistamatta.

Artefaktin tyyppiä ei rajata yleisessä skeemassa suljettuun luetteloon. Tehtävätyyppi voi määritellä omat sallitut artefaktityyppinsä ja pakolliset tulokset. MIME-tyyppi kuvaa tiedostomuodon; semanttinen tyyppi kuvaa artefaktin tarkoituksen.

Artefaktimanifestin pakolliset `size_bytes`- ja `sha256`-metatiedot muodostetaan ohjelmallisesti lopullisista artefaktitiedostoista työkalulla `scripts/finalize_delivery_manifest.py`. Tämä tuottaa manifestiin vastaanottajan tarvitsemat odotusarvot; se ei ole toimituksen eheysvalidointi. Tuottaja ei suorita työkalun `--check`-tilaa eikä tarkista muodostettua siirtokäärettä tai GitHubiin lähetettyä tiedostoa takaisinlukemalla. Vastaanottaja dekoodaa vastaanotetut tavut ja vertaa niitä manifestin koko- ja SHA-256-arvoihin ennen toimituksen hyväksymistä. Tiivisteitä ei arvioida, päätellä tekstipituudesta tai kirjoiteta käsin.

Artefaktimanifestiin ei tallenneta sen sisältävän commitin SHA:ta, koska commit ei voi sisältää omaa lopullista tunnistettaan ilman itseviittausta. Koko toimituspaketin sisältävän commitin SHA tallennetaan run-tietueen deliveries[].revision-kenttään. Vastaanottaja lukee artefaktien polut tästä revisiosta ja tarkistaa niiden koon sekä SHA-256-summan. software_revision on informatiivinen tehtävän luontirevisio, eikä sitä verrata vastaanottimen tai myöhempien käsittelyvaiheiden ohjelmistorevisioon. instance_revision yksilöi tehtävän instanssimääritysten lähtörevision. Run-tietueen `task_request.revision` osoittaa täsmälliseen arkistohaaran commitiin, jossa kyseinen tehtäväpyyntötiedosto luotiin. `instance_revision` on erillinen instanssimääritysten lähderevisio. Se säilyy tehtäväpyynnössä ja run-tietueessa snapshotin muodostamista varten; toimituksen vastaavaa kenttää ei vaadita eikä sen vastaavuutta tarkisteta. Artefaktin sisältö on muuttumaton. Muutettu sisältö toimitetaan uutena artefaktina. Aiemman artefaktin tunnistetta tai tarkistussummaa ei kirjoiteta uudelleen.

### 3.3 Julkaisupyynnöt ja adapterit

Tuottaja ei julkaise itse. Se voi toimittaa publication_requests-luettelon, jossa kukin pyyntö sisältää:

- publication_request_id;
- target_id, joka viittaa tehtävän määrityksen julkaisukohteeseen;
- artifact_ids, yksi tai useampi artefakti, joita julkaisu käyttää.

Julkaisukohteet ratkaistaan tehtäväpyynnön muuttumattomaan resolved_config.publication_targets-snapshotiin. Jokaisella kohteella on id, format, enabled ja adapterikohtainen settings-objekti. Tuottaja viittaa vain target_id-tunnisteeseen; se ei saa valita formaattia tai ohittaa kohteen asetuksia toimituksessaan. Yksi julkaisu voi käyttää useita artefakteja; yksi artefakti voi olla usean julkaisupyynnön lähde.

Julkaisukerros validoi, että toimitus on hyväksytty, jokainen pyydetty kohde löytyy ja on käytössä, jokainen artefakti kuuluu hyväksyttyyn toimitukseen ja sen polku, koko ja SHA-256 täsmäävät. Adapteri valitaan täsmälleen target.format-arvon perusteella rekisteristä. Puuttuva tai tuntematon adapteri, tuntematon kohde, käytöstä poistettu kohde, puuttuva artefakti tai ristiriitainen aiempi publication_request_id hylätään turvallisesti. Adapteri muodostaa payloadin kirjoittamatta Git-haaroihin; julkaisuaiheen pysyvä tallennus ja Git-kirjoitukset tehdään erillisessä orkestrointivaiheessa.

Adapterin rajapinta saa vain publication_id:n, julkaisupyynnön, kohteen julkiset asetukset ja valittujen artefaktien sisällöt sekä rajatun julkisen metatiedon (artifact_id, artifact_type, media_type, title, description, created_at ja derived_from). Adapterille ei välitetä run- tai task-objektia, toimituksen sisäistä polkua, repositorioviitettä, tarkistussummaa eikä tiedostokokoa. Kohteen asetukset ja adapterin tuottama payload tarkistetaan salaisuuksien varalta; vaaralliset löydökset estävät julkaisun. Julkinen polku ei saa kohdistua instanssin sisäisiin hakemistoihin, kuten config, deliveries, runs, tasks tai schemas. Tyhjä payload hylätään.

Artefaktiskeeman $schema-version on oltava täsmälleen JSON Schema Draft 2020-12. Formaatitarkistimet ovat käytössä. Ulkoiset $ref-viittaukset hylätään, joten skeeman validointi ei hae mitään verkosta.

RSS, HTML ja myöhemmin lisättävät formaatit ovat julkaisukerroksen adaptereita. RSS-itemin olemassaoloa ei vaadita yleisessä toimituksessa. Trackingin no_report-tulos ei sisällä RSS-julkaisupyyntöä. Production voi julkaista HTML-sivun, RSS-itemin tai muun sallitun tuloksen; julkaisematon artefakti voidaan silti arkistoida.

Maintenance-tehtävän julkaisupyyntöjen oletusarvo on tyhjä. Mahdollinen julkaisu sallitaan vain, jos maintenance-tehtävän määritys ja vastaanottajan käyttöoikeusrajat sen nimenomaisesti sallivat.

### 3.4 Tehtäväluokkakohtaiset tulokset

**Tracking**

- task_ref: tracking_id, topic_id ja task_type.
- class_result.period on pakollinen. Tehtäväpyynnön avoin period.to=null ratkaistaan toimituksessa konkreettiseksi päättymisaikaleimaksi, joka kuvaa kyseisen raportin todellista tiedonkeruun päättymishetkeä. Seuraavan saman seurannan tehtävän period.from on edellisen hyväksytyn toimituksen class_result.period.to; ajon issued_at- tai completed_at-aikaa ei käytetä jakson rajana.
- Lähde- ja kanavatarkistukset, havainnot, kategoriayhteenvedot ja laadunvarmistus säilyvät tracking-luokan alla.
- `source_checks[].readability` sallii arvot `readable`, `partial`, `search_excerpt`, `unreadable` ja `not_assessed`. `search_excerpt` tarkoittaa, että lähdesivu ei avautunut mutta hakutuloksen katkelma oli luettavissa; tällöin `open_result` on `failed`. `partial` tarkoittaa avatun lähdesivun osittaista luettavuutta. Tuottajaprompti luettelee sallitut arvot ja niiden käyttötarkoitukset.
- Tulostilat säilyvät: success, partial, no_report ja failed.
- partial on julkaistava tulos: kun käyttökelpoisia raportoitavia havaintoja on, niistä muodostetaan normaali raporttiartefakti ja tehtävän määrityksen mukainen julkaisupyyntö. Raportissa kerrotaan tiedonkeruun kattavuuden rajoitteet. partial ei itsessään estä hyväksyntää tai julkaisua.
- no_report tarkoittaa, ettei raportoitavaa sisältöä syntynyt; siitä ei muodosteta tyhjää raporttia tai julkaisupyyntöä.
- RSS-item on vain yksi mahdollinen artefakti ja julkaisu.

**Production**

- task_ref: production_task_id, task_type ja toimitusskeemasta 2.1.0 alkaen pakollinen topic_id. Toimitusskeema 2.0.0 säilyy taaksepäin yhteensopivana.
- Periodi, lähdetarkistukset, havainnot tai RSS-historia eivät ole yleisesti pakollisia.
- Tulokset kuvataan artefakteina ja tehtävätyypin mahdollisina lisätuloksina.
- Tulostilat: success, partial ja failed. Tyhjä artefaktiluettelo hyväksytään vain, jos tehtävätyypin tulossopimus sallii sen.
- Julkaisupyyntöjä voi olla nolla tai useita.

**Maintenance**

- task_ref: maintenance_task_id, maintenance_type_id, scope ja triggerin tunniste.
- Ei aihe-, tracking-, period- tai RSS-historiavaatimuksia.
- Nykyisen A21-mallin result_status, result_kind, observations, proposals, approval ja changes säilyvät maintenance-luokan alla. Tarkistukset ovat kaikille tehtäväluokille yhteisessä quality_checks-taulukossa, joten niitä ei kopioida class_result-objektiin.
- Tulostilat säilyvät: completed, partial ja failed.
- Maintenance voi tuottaa esimerkiksi analyysin, ehdotuksen tai muutoksen varmennusartefaktin; se ei julkaise niitä oletusarvoisesti.

## 4. Kanoninen v2-ajotietue

V2-run-tietue on vastaanottajan ylläpitämä nykytila yhdelle ajolle. Se ei kopioi toimituksen koko sisältöä, vaan tallentaa tunnisteet, tilat, tarkistustulokset ja viittaukset alkuperäisiin toimituksiin ja artefakteihin.

Yhteiset tietoryhmät:

1. **Identiteetti:** schema_version, run_id, task_class, task_ref ja software_revision. Vanhojen toimitusten instance_revision-kenttä on valinnainen metatieto.
2. **Tehtävän käynnistys:** issued_at, trigger, deadline_at ja alkuperäisen tehtäväpyynnön viite.
3. **Tuottaja ja toimitukset:** tuottajan ilmoittama tulos, toimitusten tunnisteet, toimitusten tilat, hyväksytty toimitus ja yritys-/uudelleenyritystiedot. Run-tietueessa toimitukset ovat deliveries-taulukossa ja accepted_delivery_id osoittaa hyväksytyn toimituksen.
4. **Vastaanotto ja validointi:** vastaanoton tila, tarkistusajot, hyväksyntä/hylkäys ja virheet.
5. **Artefaktit:** hyväksytyn toimituksen artefaktiviitteet sisältävät delivery_id- ja artifact_id-parin; sisältöä ei kopioida run-tietueeseen.
6. **Hyväksyntä ja muutokset:** ehdotukset, päätökset, muutoksen kohderevisiot ja varmennustulokset.
7. **Julkaisut:** nolla tai useita kohdekohtaisia julkaisutiloja. Jokainen julkaisu viittaa toimitukseen, julkaisupyyntöön, kohteeseen ja artefakteihin.
8. **Kokonaislopputila:** ajon lopputulos sekä luonti- ja päivitysaikaleimat.

### 4.1 Tilojen erottelu

- task_lifecycle kuvaa tehtävän elinkaarta: pending, running, waiting_approval, completed, failed, cancelled ja expired.
- producer_status on tuottajan ilmoittama tulos; se ei päättele vastaanoton tai julkaisun onnistumista.
- producer_claim on valinnainen claim/lease-tietue, joka erottaa varauksen tilan tuottajan tuloksesta. Se sisältää claim_id:n, auditointiin käytettävän owner_id:n, yritysnumeron sekä claim-, heartbeat- ja lease-expiry-aikaleimat. owner_id ei ole käyttöoikeusmekanismi; GitHub-kirjoitusoikeus ratkaisee todellisen valtuutuksen.
- receiver_status kuvaa toimituksen vastaanottoa, validointia, hyväksyntää tai hylkäystä.
- approval kuvaa ehdotuksen ihmishyväksyntää.
- change kuvaa muutoksen toteutusta ja varmennusta.
- publications[] kuvaa jokaista julkaisukohdetta erikseen.
- outcome kuvaa ajon kokonaislopputilaa vastaanottajan näkökulmasta.

Tuottajan onnistunut tulos voi johtaa vastaanoton hylkäykseen tai julkaisun epäonnistumiseen. Nämä eivät muuta alkuperäistä tuottajan tulosta.

### 4.2 Julkaisutilat

Jokainen julkaisu on oma tietueensa, jossa on vähintään publication_id, publication_request_id, delivery_id, target_id, artifact_ids ja status sekä mahdollinen julkaistu polku ja osoite, julkaisuhaaran commit-revisio, julkaisu- ja varmennusajat sekä erillinen varmennustulos. Delivery_id sitoo julkaisun yksiselitteisesti siihen toimitukseen, jonka artefakteja julkaistaan. Julkaisun revision tarkoittaa main-haaran commit-SHA:ta, ei toimituksen arkistorevisiota.

Julkaisun tilan ja julkisen saatavuuden varmennus ovat eri asioita. status=pending tarkoittaa, että arkistoon on tallennettu pysyvä julkaisuaie mutta julkista commitia ei ole vielä varmennettu. status=published tarkoittaa, että julkinen sisältö on kirjoitettu main-haaraan ja luettu takaisin; se ei yksin tarkoita, että GitHub Pages olisi jo julkaissut sisällön. verification_status kertoo Pagesin ja julkisen URL:n erillisen varmennuksen (not_run, passed tai failed). Pysyvässä julkaisuvaiheen virheessä status on failed; Pages-virhe ei peru jo tehtyä main-commitia eikä muuta sen sisältöä.

Julkaisun uudelleenyritys käyttää aina samaa publication_id-tunnistetta ja samaa sisältötiivistettä. Uusi publication_id luodaan vain aidolle uudelle julkaisulle, kuten korjaukselle tai täydennykselle.


### 4.3 V2-tehtävän operatiivinen säilytys ja arkistointi

V2:n aktiivinen tehtävä on suoraan instanssirepon main-haaran tiedostossa data/producer/tehtava.json. Tiedosto sisältää tehtäväpyynnön, ei osoitinta toiseen tehtävätiedostoon. Jonottavat ehdokkaat ovat erillisinä JSON-tiedostoina data/producer/tehtavajono/-hakemistossa. Run- ja tapahtumatiedot sijaitsevat data/producer/runs/{run_id}/-hakemistossa.

- data/producer/tehtava.json: ainoa aktiivinen V2-tehtäväpyyntö.
- data/producer/tehtavajono/{candidate_sha256}.json: yksi odottava, kelpoisuustarkistettu ehdokas.
- data/producer/runs/{run_id}/run.json: tehtävän ajantasainen operatiivinen tila.
- data/producer/runs/{run_id}/events.jsonl: append-only-tapahtumahistoria.
- data/producer/.queue-staging/{run_id}.json: väliaikainen valmistelutietue vain kaksivaiheisen CAS-kirjoituksen aikana.
- data/producer/archive-receipts/{run_id}.json: varmennetun terminaaliarkistoinnin kuitti main-haarassa.

Tehtävän muodostaminen tehdään kahdessa CAS-vaiheessa, jotta run voi viitata täsmälliseen tehtäväversioon ilman itseensä viittaavaa commitia. Ensimmäinen commit tallentaa data/producer/tehtava.json-tiedoston, jonokansion muutokset ja staging-tietueen. Toisessa vaiheessa run ja aloitustapahtumat viimeistellään; runin task_request.path on data/producer/tehtava.json ja task_request.revision viittaa ensimmäisen commitin SHA:han. Erillistä active-task.json-manifestia tai main-haaran run-kohtaista tehtäväsnapshot-hakemistoa ei muodosteta.

Tuottaja lukee aktiivisen tehtävän suoraan tehtava.json-tiedostosta, sen run-tietueen run_id-tunnisteen perusteella sekä muuttumattoman tehtäväversion runin task_request.revision-viitteestä. Se toimittaa toimitusmetatiedon ja artefaktit yhtenä atomisena commitina inbox-haaraan. Tuottaja ei kirjoita main- tai arkisto-haaraan eikä muuta tehtävän, runin tai tapahtumahistorian tilaa.

Vastaanottaja käsittelee toimituksen ja päivittää aktiivisen runin main-haarassa. Hyväksytyt tai hylätyt toimituspaketit voidaan arkistoida erillisinä muuttumattomina aineistoina jo käsittelyn aikana; tehtävä, lopullinen run ja tapahtumahistoria arkistoidaan vasta tehtävän terminaalitilassa. Julkaisuintentiot ja julkaisutilat säilyvät nykyisen julkaisusopimuksen mukaisesti.

**Terminaalitilan arkistointi:** arkistointiskripti kopioi tehtävän arkiston polkuun tasks/{run_id}/task.json, lopullisen runin ja tapahtumahistorian; arkistoituun tapahtumavirtaan lisätään run_archived-tapahtuma. Arkistotietue sisältää lähde- ja arkistotiedostojen SHA-256-tiivisteet. Arkistocommit varmennetaan ennen main-haaran tehtava.json- ja run-kopioiden poistoa. Main-haaraan jätetään arkistointikuitti. Keskeytykset palautetaan idempotentisti.

Haarojen välinen siirto ei ole atominen. Arkistokopiointi ja sen CAS-commit tehdään ensin; main-cleanup vasta arkistokopion takaisinluvun ja tiivisteiden varmennuksen jälkeen. Jos arkistocommit onnistuu mutta cleanup epäonnistuu, mainin operatiiviset tietueet säilyvät ja sama arkistointi voidaan varmentaa idempotentisti uudelleen. Vasta onnistunut cleanup vapauttaa jonon seuraavalle tehtävälle.

**Nykytila 6.12.2026:** V2-only-migraatio on tehty ja ChatGPT-tuottajatehtävä sekä ulkoinen cron ovat käytössä. Cron-ajo #322 varmisti JSON-siirtokääreen purkamisen, arkistopaketin ja inboxin tavutarkan vertailun sekä varmennettujen polkujen poiston. Sama ajo julkaisi ja varmisti Pages-sisällön sekä arkistoi terminaalitilaisen Wakaliwood-ajon. Cron-ajo #323 muodosti seuraavan Wakaliwood-tehtävän. Katso [V2-only-migraatio](v2-only-migraatio.md) ja [ulkoinen cron](external-cron-trigger.md).

#### 4.3.1 Haarojen välinen julkaisuprotokolla

Julkaisu toteutetaan pysyvään intentioon perustuvana, eteenpäin palautuvana monivaiheisena protokollana. Kahden haaran välille ei väitetä muodostuvan atomista transaktiota. Uuden main-tallennusmallin tehtävä/run/event-tila pysyy main-haarassa terminaaliarkistointiin asti; arkistohaara sisältää erillisen julkaisuintention ja muuttumattomat toimituspaketit.



1. **Valmistele julkaisu ja arkistoi intentio.** Julkaisuvalmistelu lukee aktiivisen runin ja tapahtumat main-haarasta sekä hyväksytyn toimituspaketin arkistohaarasta. Se tarkistaa hyväksynnän, julkaisukohteen, artefaktiviittaukset, julkisuusrajat ja adapterin. Se muodostaa julkaisuyksikön käyttäen tehtävän instance_revision-määrityssnapshotia sekä tallentaa content_digest-tiivisteen. Ohjelmistokoodi luetaan aina ohjelmistorepon main-haarasta. HTML-julkaisussa yksikkö on koko muuttumaton tiedosto; RSS-julkaisussa se on yksittäinen GUIDilla yksilöity item. Adapteri voi lisäksi palauttaa payload_digest-tiivisteen aggregaattitiedostolle. Runin publication-tila ja `publication_started`-tapahtuma päivitetään main-haarassa. Erillinen intentiotietue `publication-intents/{publication_id}.json` tallennetaan arkistohaaraan ja varmennetaan ennen julkista kirjoitusta. Intentio ei sisällä tehtävän runia tai tapahtumahistoriaa. RSS-adapterissa publication_id luodaan UUIDv4-tunnisteena ja sitä käytetään myös RSS-itemin GUIDina.

2. **Kirjoita julkinen sisältö main-haaraan.** Julkaisutyönkulku lukee uusimman main-HEADin, tarkistaa ettei sama publication_id tai RSS-GUID ole jo julkaistu ja tekee vain julkaisuartefaktit sisältävän commitin. RSS-syötteen päivitys säilyttää aiemmat itemit täsmälleen muuttumattomina; HTML-julkaisu kirjoitetaan publication_id:n yksilöimään polkuun. Kirjoitus tehdään fast-forward/CAS-periaatteella ilman force pushia. Kilpailevan muutoksen jälkeen sisältö muodostetaan uudelleen uusimmasta HEADista.

3. **Varmenna main-commit ja päivitä kanoninen run.** Julkaisutyönkulku lukee main-haarasta täsmällisen commitin ja varmentaa julkaisuyksikön content_digest-tiivisteen. RSS-syötteessä GUIDin on löydyttävä täsmälleen kerran ja itemin sisällön vastattava tiivistettä. Tämän jälkeen runin publication-tila ja `publication_committed`-tapahtuma päivitetään main-haaraan. Julkaisutilan revision saa main-commitin SHA:n. Jos main-kirjoituksen vastaus jää epäselväksi, samaa intentiota jatketaan todellisen main-sisällön perusteella ilman uutta julkista kirjoitusta.

4. **Varmenna Pages erillisenä vaiheena.** Pages-työnkulku rakentaa sivuston vain hyväksytyistä, main-commitissa varmennetuista julkaisuista. Julkisen URL:n tavut tarkistetaan SHA-256-tiivisteellä. Pagesin tulos ja `publication_verified`- tai `publication_failed`-tapahtuma kirjataan aktiivisen runin tapahtumahistoriaan main-haarassa. `verification_status` erottaa Pages-varmennuksen main-commitin onnistumisesta. Pagesin viive tai epäonnistuminen ei peru main-commitia eikä luo uutta publication_id:tä.

5. **Käsittele pysyvät virheet ja korjaukset erillään.** Pysyvä tekninen tai sisältöön liittyvä virhe kirjataan aktiiviseen runiin ja tapahtumahistoriaan. Arkistoitu intentio säilyy muuttumattomana. Sisällöllinen korjaus tai täydennys on uusi julkaisu omalla publication_id:llä ja viittauksella aiempaan julkaisuun.

6. **Arkistoi koko tehtävä vasta terminaalitilassa.** Kun kaikki tehtävätyypin edellyttämät hyväksynnät, muutokset, vastaanotto, julkaisut ja Pages-varmennukset ovat päättyneet, terminaaliarkistointi kopioi tehtäväsnapshotin, lopullisen runin ja tapahtumahistorian arkistohaaraan. Se varmentaa arkistokopion ja poistaa vasta sitten operatiiviset main-kopiot. Julkaisuaie ja toimituspaketit voivat olla arkistossa jo ennen tätä vaihetta.

Jokainen main-haaran run-/tapahtumapäivitys ja manifestin run-tiivisteen päivitys tallennetaan samassa main-commitissa. Julkaisuaie tallennetaan erillisessä arkistohaaran commitissa ennen julkista main-kirjoitusta. Terminaaliarkistointi on erillinen arkisto-first/main-cleanup-vaihe. Kaikki kirjoitukset käyttävät ei-pakottavaa fast-forward/CAS-menettelyä; yhtään tilaa ei päätellä pelkästä työnkulun edellisestä tuloskoodista.

| Häiriökohta | Pysyvä tila | Palautuminen |
|---|---|---|
| Julkaisuaie ei tallennu arkistoon | Julkaisua ei ole aloitettu | Uusi yritys muodostaa intentiotietueen; main-haaraan ei kirjoiteta julkista sisältöä |
| Intentio tallentui, main-commitia ei syntynyt | Main-runin julkaisu odottaa | Sama intentio kirjoitetaan main-haaraan |
| Main-commit syntyi, vastaus jäi epäselväksi | Runin tila ei vielä vahvista commitia | Tarkista mainin tarkka polku, tunniste ja tiiviste; älä tee uutta commitia jos sisältö täsmää |
| Main-commit onnistui, runin tilapäivitys epäonnistui | Intentio arkistossa, run päivittymättä | Lue mainin todellinen tila ja viimeistele runin tapahtumat idempotentisti |
| Pages viivästyy tai epäonnistuu | Main-julkaisu säilyy, verification_status on not_run tai failed | Uusi Pages-rakennus ja URL-varmennus; ei uutta main-julkaisua |
| Terminaaliarkiston commit onnistui, main-cleanup epäonnistui | Arkistokopio varmennettavissa, main-kopiot tallella | Varmista sama arkistokopio uudelleen ja jatka cleanupia |
| Tunniste tai sisältö on ristiriidassa | Käsittely pysähtyy | Älä ylikirjoita; kirjaa ristiriita ja pysäytä julkaisu |

Vastaanoton kokorajat voidaan kiinnittää tehtäväpyynnön `resolved_config.receiver_limits`-objektiin. Tuetut positiiviset kokonaislukukentät ovat `max_files`, `max_file_bytes` ja `max_total_bytes`; puuttuvat arvot käyttävät ohjelmiston teknisiä oletusrajoja ja virheelliset arvot pysäyttävät käsittelyn. Rajat eivät ole aihe- tai liiketoimintakohtaisia oletuksia.

Nykyinen vastaanoton sisältöportti tarkistaa yleiset salaisuus- ja tunnistemallit, yksityiset rakenteiset kentät, vaaralliset URL-skeemat, JSON-muodon sekä XML/SVG-muodon. Se toimii fail-closed-periaatteella. XML:n HTTP-osoitteet tarkistetaan jäsennetystä sisällöstä ja attribuuttiarvoista; XML-nimiavaruuksien tunniste-URI:t eivät ole linkkejä eivätkä aiheuta varoitusta. Varsinaiset HTTP-linkit havaitaan edelleen. Löydökset luokitellaan: critical/high estävät hyväksynnän, warning vaatii ihmisen päätöksen ja note tallennetaan informatiivisena havaintona. A16:n koko julkisen repositorion, Git-historian, riippuvuuksien ja lopullisten julkaisuartefaktien tarkistus on edelleen erillinen julkaisuvaiheen portti vaiheessa 11.

Orkestrointi ja tuottaja ovat käytössä erillisinä prosesseina. Tuottaja toimittaa vain `inbox`-haaraan; ulkoinen cron käynnistää vastaanoton, julkaisun ja terminaaliarkistoinnin.


### 4.3.2 Itsenäinen HTML-julkaisuadapteri

HTML-adapteri muodostaa yhdestä hyväksytystä text/html-artefaktista itsenäisen HTML5-julkaisun. Se ei tarvitse RSS-itemiä tai syötetiedostoa. Julkaisupolku on aina `publications/{topic_id}/{task_type}/{publication_id}/index.html`. Aihe- ja tehtävätyyppitunnisteet tulevat toimituspaketin `task_ref`-objektista; tuotantotoimituksen `topic_id` on pakollinen toimitusskeemassa 2.1.0. Tunnisteet validoidaan turvallisiksi hakemistokomponenteiksi. Täysi publication_id säilyy kanonisessa run-tietueessa ja HTML-metatiedoissa. Toimitusskeemassa 2.2.0 HTML-julkaisun `publication_id` johdetaan tutkimuksen nimestä. Sama tutkimus samassa aihe–tehtävätyyppi-kokonaisuudessa säilyttää saman tunnisteen myös myöhemmissä ajoissa: uusi ajo laajentaa samaa HTML-sivua samaan polkuun. Päivitetty tiedosto kirjoitetaan uutena main-commitina, joten aiemmat versiot säilyvät Git-historiassa ja alkuperäiset toimitusartefaktit arkistossa. Saman ajon retry tarkistaa edelleen julkaisuintention sisältötiivisteen ja hylkää muuttuneen payloadin. HTML-adapteri tarkistaa lisäksi, että slug vastaa julkaisun näkyvää otsikkoa; jos eri otsikot tuottaisivat saman slug-polun, julkaisu pysähtyy törmäysvirheeseen eikä korvaa toista tutkimusta. Vanhojen toimitusskeemaversioiden UUID-julkaisut säilyvät luettavina. RSS-itemit käyttävät erillisiä UUIDv4-publication_id-tunnisteita ja pysyvät append-only; myöhempi tutkimuspäivitys tuottaa uuden RSS-itemin.

Tuottajan HTML-artefakti on fragmentti, ei kokonainen HTML-dokumentti. Adapteri hyväksyy vain koodissa ja testeissä määritellyn semanttisten elementtien ja attribuuttien allowlistin. Scriptit, tyylit, kuvat, SVG, iframe-kehykset, lomakkeet, tapahtumankäsittelijät, tuntemattomat attribuutit ja ulkoiset resurssit hylätään. Linkeissä sallitaan HTTPS, mailto, sivunsisäiset ankkurit ja turvalliset suhteelliset polut; HTTP-, javascript-, data- ja traversal-polut hylätään. Linkillä on oltava näkyvä tekstisisältö. Fragmentissa ei sallita h1-elementtiä. Julkaisija muuntaa ensimmäisen sisältöotsikon h2-tasolle ja tiivistää myöhemmät otsikkotasohypyt enintään yhden tason nousuksi. Otsikkotasohypyt eivät estä julkaisua; muu virheellinen sisäkkäisyys tai sulkematon elementti hylätään.

Adapteri ei korjaa virheellistä HTML:ää hiljaisesti. Se jäsentää fragmentin, tarkistaa rakenteen ja attribuutit, pakenee tekstin ja attribuutit sekä sarjoittaa tuloksen deterministisesti. Se muodostaa turvallisen sivurungon, jossa on kielimääritys, viewport, tiukka Content-Security-Policy, ohita sisältöön -linkki, yksi h1, semanttinen main/article-rakenne, luettava typografia ja taulukoiden perustyylit. Ulkoisia skriptejä, fontteja tai kuvia ei ladata.

Julkaisun metatietoihin sisältyvät otsikko, kuvaus, kieli, luontiaika, publication_id ja artifact_id. Jos aiempi julkaisu on korjauksen tai täydennyksen kohde, orkestrointi ratkaisee supersedes_delivery_id:n perusteella aiemman publication_id:n arkistosta ja välittää sen adapterille; sivu sisältää tällöin supersedes-publication-id-metatiedon. Alkuperäisen runin ja toimituksen sisäiset viitteet säilyvät kanonisessa run-tietueessa eikä niitä vuodateta julkiseen HTML:ään.

Saman publication_id:n uudelleenyritys on idempotentti: jos kohteessa oleva sisältö vastaa täsmälleen muodostettua dokumenttia, sama payload voidaan palauttaa uudelleen; jos sisältö poikkeaa, adapteri pysähtyy ristiriitaan eikä ylikirjoita sitä. Varsinainen main-haaran kirjoitus, Pages-julkaisun valmistumisen tarkistus ja julkisen URL:n varmennus kuuluvat yhteiseen orkestrointiin (#328).


### 4.3.3 RSS 2.0 -julkaisuadapteri

RSS-adapteri muodostaa RSS 2.0 -syötteen tehtäväpyynnön resolved_config.publication_targets-snapshotin perusteella. Kohteen settings sisältää topic_id:n, task_type_id:n sekä kanavan title-, description- ja language-arvot. Aihe- tai tehtävätyyppikohtaisia ohjelmistokoodin haaroja ei ole. Syötetiedoston nimi sisältää molemmat tunnisteet: feeds/{topic_id}/{task_type_id}.xml. Jokaiselle aihe–tehtävätyyppi-yhdistelmälle on oma syöte.

Jokainen RSS-julkaisupyyntö muodostaa yhden RSS-itemin. Item sisältää title-, description-, pubDate-, guid- ja content:encoded-elementit sekä tarvittaessa korjaussuhteen category-metatiedon. RSS 2.0:n `<link>`-elementtiä tai Atomin `atom:link`-elementtiä ei tuoteta missään syötteen kohdassa, ei kanavassa eikä itemissä. Lähdelinkit ovat raportin HTML-sisällössä `<a>`-elementteinä. content:encoded sisältää turvalliseksi validoidun HTML-fragmentin XML-tekstinä enkoodattuna: esimerkiksi HTML:n `<p>` sarjoittuu XML:ssä muotoon `&lt;p&gt;`, ja XML-jäsennin palauttaa sen tekstisisällöksi `<p>`. Tämä ei ole kaksinkertaista enkoodausta eikä CDATA-aluetta. Kanavan metatietoihin lisätään vakioitu generator-arvo Aiheseurain sekä lastBuildDate, joka kuvaa uusimman itemin julkaisuajankohtaa ja päivittyy uuden itemin yhteydessä. Vanhoista syötteistä poistetaan kaikki RSS- ja Atom-linkkielementit seuraavan julkaisukäsittelyn yhteydessä; aiempien itemien sisältö säilyy muuten muuttumattomana. Uusien tehtäväsnapshotien asetuksissa ei ole link- tai self_url-kenttiä. RSS/XML 1.0:ssa kielletyt ohjausmerkit, DTD/entity-määritykset, virheelliset syötteet ja turvattomat asetukset hylätään.

RSS-julkaisupyynnön `publication_id` on UUIDv4. Julkaisuadapteri käyttää täsmälleen tätä arvoa itemin `guid)-elementin sisältönä ja korvaa tuottajan mahdollisesti antaman muun GUID-arvon sillä. Etuliitteitä, slug-tunnisteita tai muita lisäosia ei sallita RSS-GUIDissa. HTML-julkaisun tunniste voi erikseen olla otsikosta johdettu slug; HTML:n ja RSS:n tunnistesäännöt eivät ole samoja.

Uusi item lisätään syötteen alkuun. Aiemmat itemit säilytetään muuttumattomina; niiden GUIDien on oltava yksilöllisiä UUIDv4-tunnisteita eikä niissä saa olla item-tason link-elementtiä. Virheellinen tai ristiriitaisen kanavametatiedon sisältävä syöte hylätään. Sama GUID ja sama item-content_digest on idempotentti uudelleenyritys; sama GUID eri sisällöllä on ristiriita. RSS-itemin content_digest kattaa vain kyseisen itemin, kun taas koko syötetiedoston payload_digest muuttuu lisäysten yhteydessä. CAS-konfliktissa adapteri muodostaa syötteen uudelleen uusimmasta main-sisällöstä ja säilyttää saman UUIDv4-GUIDin sekä item-tiivisteen.

Saman kohteen useat julkaisupyynnöt käsitellään järjestyksessä: RSS-adapteri saa edellisen pyynnön muodostaman syötteen ja lisää seuraavan itemin siihen. Näin viimeinen julkaisuplan sisältää kohteen lopullisen syötteen. Yksilölliset HTML-polut eivät käytä tätä jaettua sisältöketjua vaan existing_content_by_publication-viittausta. Saman toimituksen sama kohde ja sama artefaktijoukko voidaan julkaista vain kerran eri request_id:llä; GUID-tarkistus estää syötteen kaksoisitemit.

Jos delivery ilmoittaa supersedes_delivery_id:n, orkestrointi voi ratkaista arkistosta aiemman publication_id:n ja adapteri lisää siitä korjaussuhteen category-metatiedon. Varsinainen syötteen kirjoitus main-haaraan, Pages-julkaisun valmistumisen tarkistus ja julkisen URL:n varmennus kuuluvat yhteiseen orkestrointiin (#328–#329).


### 4.4 Vastaanoton löydökset, ihmishyväksyntä ja retry

Vastaanoton run-tietueen `validation` erottaa kolme löydösryhmää:

- `errors`: skeema-, viittaus-, eheys- ja critical/high-tietoturvavirheet. Mikä tahansa pakollisen tarkistuksen virhe estää hyväksynnän.
- `warnings`: ei-estävät mutta manuaalista arviointia vaativat havainnot. Varoitustason toimitusta ei merkitä hyväksytyksi ennen ihmisen päätöstä.
- `notes`: informatiiviset havainnot, jotka tallennetaan run-tietueeseen mutta eivät yksin estä hyväksyntää.

Vastaanoton skanneri tunnistaa muun muassa salaisuuksia, yksityisiä rakenteisia kenttiä, vaarallisia URL-skeemoja ja epävarmoja HTTP-linkkejä. XML-tiedostoissa tarkistus kohdistuu jäsennettyihin tekstisisältöihin ja attribuuttiarvoihin, ei XML-nimiavaruuksien tunniste-URI:hin. TODO/FIXME/TBD-tyyppiset paikkamerkkimerkinnät kirjataan note-löydöksiksi. Tarkistuksen epäonnistuminen, puuttuva tulos tai rajojen ylitys käsitellään fail-closed-periaatteella. Epäilyttävää sisältöä ei korjata eikä poisteta automaattisesti.

Jos toimituksessa on warning-löydöksiä, vastaanottaja:
1. tallentaa toimituksen ja validoinnin run-tietueeseen hyväksymättömänä;
2. luo pending-tilaisen approval-ehdotuksen, joka sisältää toimituksen sisältötiivisteen ja inbox-revision;
3. lisää append-only `approval_requested`-tapahtuman;
4. odottaa ihmisen päätöstä.

Ihmispäätös käynnistetään instanssirepon manuaalisesta `approve-v2-warning.yml`-työnkulusta. Päätös on `approve` tai `reject`. Hyväksyntäkomento tarkistaa, että arkistoitu toimitus vastaa ehdotuksen sisältötiivistettä, tallentaa hyväksyjän, ajan ja arkistorevision sekä lisää `approval_granted`- tai `approval_rejected`-tapahtuman. Vasta hyväksyvä päätös asettaa `accepted_delivery_id`-viitteen ja hyväksytyt artefaktit run-tietueeseen.

Lukukelvottomat paketit, puuttuvat manifestit, virheelliset run-viitteet ja puuttuvat tehtäväsnapshotit siirretään alkuperäispaketteineen arkistohaaran `quarantine/`-polkuun. Karanteenin tiedostomäärä- ja kokorajat ovat samat tekniset vastaanottorajat. Symboliset linkit, erikoistiedostot ja rajojen ylitykset pysäyttävät käsittelyn ja säilyttävät inbox-paketin ihmiskäsittelyä varten.

Tekninen retry koskee vain tilapäisiä ja idempotentteja vastaanotto-, validointi- ja arkistointitoimintoja. Yritysrajat, viiveet ja määräajat luetaan muuttumattomasta tehtäväsnapshotista. Retry käyttää samaa `run_id`-tunnistetta ja kirjaa `retry_scheduled`- sekä `retry_started`-tapahtumat. Pysyvä virhe tai täyttynyt yritysraja ei käynnistä uutta yritystä; yritysrajan täyttyminen kirjataan epäonnistuneeksi ajoksi. Jos seuraava yritys ei mahdu määräaikaan, ajo merkitään expired/timed_out-tilaan. Inbox-toimitusta ei poisteta vastaanottovaiheessa. Julkaisuvaihe poistaa toimituksen inboxista vasta sen jälkeen, kun kanoninen run osoittaa toimituksen hyväksytyksi arkistossa, julkaisun commit on nykyisen main-haaran historian esi-isä ja main-haaran tarkka sisältö on luettu takaisin sekä SHA-256-varmennettu. Nykyisen main-HEADin ei tarvitse olla sama commit, jos julkaisutiedosto on edelleen täsmälleen sama. Työkalu `scripts/cleanup_published_inbox.py` tarkistaa lisäksi arkistoidun toimituspaketin ja inbox-kopion tavutasolla ennen poistamista. Jos yksikin tarkistus tai inbox-haaran CAS-kirjoitus epäonnistuu, inbox-kopio säilyy. Pages-julkaisun myöhempi epäonnistuminen ei palauta inbox-kopiota, koska arkisto ja main ovat jo varmennettuja ja julkaisu voidaan uusia niistä.


## 5. Tapahtumahistoria

events.jsonl on append-only ja sisältää yhden JSON-tapahtuman kullakin rivillä. V2 säilyttää yhteiset kentät event_id, run_id, sequence, event_type, occurred_at, actor, references ja details.

V2-tapahtumaskeema määrittelee yhteisen envelope-rakenteen ja ehdolliset viittaukset toimituksiin, artefakteihin, julkaisuihin, hyväksyntöihin, muutoksiin ja uudelleenyrityksiin. Tapahtumaryhmät kattavat vähintään:

- tehtävän luonti, noutovalmius, käynnistys, määräajan ylitys ja päättyminen;
- toimituksen vastaanotto, validointi, hyväksyntä, hylkäys ja korvaava toimitus;
- artefaktien rekisteröinti ja tarkistus;
- julkaisupyynnön vastaanotto, validointi, julkaisu, varmennus ja epäonnistuminen;
- hyväksyntäpyynnön luonti, hyväksyntä ja hylkäys;
- muutoksen soveltaminen, palautus ja varmennus;
- tekninen yritys ja uudelleenyritys.

Tuottajan claim-, lease-, heartbeat- ja handoff-tapahtumia ei käytetä. Tuottajan toimituksesta kirjataan vastaanottajan tapahtumahistoriaan normaali toimituksen vastaanotto (`delivery_received` ja sitä seuraavat validointi-, arkistointi- ja julkaisuvaiheet. Tapahtumat ovat append-only; tuottajan tutkimustyö ei päivitä vastaanottajan run- tai tapahtumatietoja.

## 6. Säilytys ja yhteensopivuus

- V1-toimitusmetatiedot, run-tietueet ja tapahtumat säilyvät muuttumattomina.
- V2-skeemat lisätään erillisinä tiedostoina; toimitusskeeman versiot 2.0.0 ja 2.1.0 säilyvät luettavina, ja 2.2.0 tuo julkaisupyynnölle pakollisen pysyvän `publication_id`-slug-tunnisteen. Olemassa olevia v1-skeemoja ei laajenneta production-kentillä.
- Arkistohaara säilyttää alkuperäiset toimituspaketit ja niiden artefaktit. Run-tietue ja tapahtumahistoria viittaavat niihin.
- **Ratkaistu täsmennys (#322):** `arkisto` on v2:n kanoninen operatiivisen tilan haara. Tehtäväpyyntö, alustava run-tietue ja tapahtumahistoria syntyvät siellä ennen tuottajan käynnistymistä; tarkat polut ja revision-sidonta on määritelty luvussa 4.1. #318–#321:n GitHub-työnkulkuintegraatio toteutetaan tätä mallia vasten.
- `main`-haaran julkiseen julkaisuavaruuteen kirjoitetaan vain hyväksytyn julkaisun lopputulos; inbox-toimituspaketteja tai arkistoitua käsittelyhistoriaa ei julkaista siellä. Nykyinen V2-toteutus ei tallenna tehtävien operatiivista tilaa main-haaraan, mutta hyväksytty tavoitemalli #344 tallentaa keskeneräisten tehtävien tehtäväsnapshotit, runit ja tapahtumat erilliseen ei-julkiseen käyttöpolkuun `data/producer/`. Näitä ohjaustietoja ei sisällytetä Pages-sivuston julkaisuun.
- Vanhat ajot luetaan v1-skeemalla, uudet v2-ajot v2-skeemalla. Automaattista historiatietueiden migraatiota ei tehdä.
- Toimituksen commit-SHA sekä artefaktien polut, koot ja SHA-256-tarkistussummat mahdollistavat sisällön jälkikäteisen todentamisen.
- Korjaukset ja uudelleenjulkaisut lisäävät uusia toimitus-/julkaisutietueita ja tapahtumia; vanhoja tietueita ei muokata.

## 7. Riippuvuudet ja toteutusjärjestys

Nykyinen vaihe 6 on valmis v1-mallin tracking- ja maintenance-tehtäville. Sen v2-laajennus ja production-tehtävien jonotus eivät ole seuraava toteutusaskel: ne tarvitsevat v2-toimitus- ja run-sopimukset, tuottajan v2-ohjeet sekä vastaanottajan kyvyn käsitellä artefaktit ja julkaisut.

| Järjestys | Työ | Riippuvuus |
|---|---|---|
| 1 | V2-toimitusskeema ja luokkakohtaiset tulosobjektit | tämä suunnitteluratkaisu |
| 2 | V2-run- ja tapahtumaskeemat | v2-toimitusskeema |
| 3 | Tuottajan v2-prompti ja ohjeviittaukset | v2-tehtäväpyyntö, toimitus ja run |
| 4 | V2-vastaanotto, artefaktien arkistointi ja tietoturvaportit | v2-toimitus ja run |
| 5 | Julkaisuadapterit ja julkaisun varmennus | v2-artefaktit, run ja vastaanotto |
| 6 | V2-jonotus ja production-tehtävien suoritusohjaus | tuottaja, vastaanotto ja julkaisukerros |

Vaiheet voidaan valmistella osittain rinnakkain, mutta production-tehtävää ei aktivoida ennen kuin koko sen tarvitsema ketju on testattu päästä päähän. Nykyinen v1-jonotus, sen cron-käytäntö ja aktiiviset tehtävät säilyvät ennallaan.

## 8. Muutoshistoria

- **1.0.38 – 4.12.2026:** korjattiin RSS-syötteen polku vastaamaan hyväksyttyä aihe–tehtävätyyppi-hakemistorakennetta `feeds/{topic_id}/{task_type_id}.xml`; syöte on pysyvä eikä julkaisukohtainen.

- **1.0.32 – 3.12.2026:** erotettiin nykyinen #333:n arkistohaaraan jonottava V2-toteutus hyväksytystä tavoitemallista (#344), jossa kaikki keskeneräiset tehtävät ja niiden operatiivinen run-/event-tila säilyvät main-haarassa ja siirretään arkistoon vasta terminaalitilassa. Täsmennettiin archive-first-siirron palautuminen sekä julkaisuvalmistelun yhteensovitus, jotta tehtävää ei arkistoida ennen pakollisen julkaisu- ja varmennusketjun päättymistä.


- **1.0.30 – 3.12.2026:** HTML-adapteri tarkistaa, että nimestä johdettu slug vastaa näkyvää julkaisun otsikkoa, ja estää eri otsikoiden slug-törmäyksen ennen olemassa olevan tutkimussivun päivittämistä. Sama otsikko voi silti laajentua myöhemmässä ajossa samaan polkuun.


- **1.0.29 – 3.12.2026:** toimitusskeema 2.2.0 lisää julkaisupyyntöön pakollisen, julkaisun nimestä johdetun `publication_id`-slugin. Tuottaja muodostaa saman tunnisteen saman aihe–tehtävätyyppi-kokonaisuuden samannimiselle tutkimukselle kaikissa ajoissa. HTML käyttää sitä pysyvänä hakemistona ja RSS GUIDina; vanhat UUID-tunnisteet säilyvät yhteensopivina.


- **1.0.28 – 3.12.2026:** inboxin siivous tarkistaa julkaisun main-commitin olevan nykyisen main-HEADin esi-isä (`git merge-base --is-ancestor` ja varmentaa julkaisutiedoston SHA-256:n. Myöhemmät, julkaisua muuttamattomat main-commitit eivät estä turvallista siivousta.

- **1.0.27 – 3.12.2026:** Pages-varmennustyön arkisto-CAS-kirjoituksen odotettu HEAD luetaan nyt arkistorepositorion työhakemistossa (`git rev-parse origin/arkisto`, ei virheellisesti alihakemiston polulla. Näin julkisen sisällön onnistuneen SHA-256-varmennuksen tulos saadaan kirjattua kanoniseen run- ja tapahtumahistoriaan.

- **1.0.25 – 3.12.2026:** inboxin poisto siirrettiin vastaanotosta julkaisuvaiheeseen. Uusi `cleanup_published_inbox.py` tarkistaa arkiston hyväksytyn toimituksen, kanonisen julkaisutilan, main-haaran täsmällisen commitin ja julkaisutiedoston SHA-256:n sekä arkiston ja inboxin toimitustiedostojen tavutason yhtäpitävyyden. Inbox-commit tehdään CAS-suojatusti vasta kaikkien tarkistusten jälkeen; virheessä inbox säilyy.
- **1.0.26 – 3.12.2026:** korvaavan toimituksen vastaanotto merkitsee aiemmat hyväksytyt toimitukset superseded-tilaan ja niiden keskeneräiset julkaisut superseded-tilaan. Run-viittausten tarkistus sallii nämä arkistoidut historialliset julkaisuviitteet mutta vaatii aktiivisen julkaisun viittaavan nykyiseen hyväksyttyyn toimitukseen. Superseded-tilan skeema ja vastaanottotestit lisättiin.

- **1.0.24 – 3.12.2026:** lisättiin toimitusskeema 2.1.0, jossa aiheeseen liittyvän tuotantotoimituksen `task_ref.topic_id` on pakollinen; 2.0.0 säilyy yhteensopivana. HTML-julkaisupolku palautettiin aihe- ja tehtävätyyppihierarkiaan `publications/{topic_id}/{task_type}/{publication_id}/index.html`. Julkaisija käyttää toimituspaketin aihe- ja tehtävätyyppitunnisteita eikä otsikkoslugia. Tuottajaprompti 2.0.4 ohjeistaa muodostamaan tunnisteen myös silloin, kun vanhasta tehtäväsnapshotista se puuttuu.

- **1.0.17 – 2.12.2026:** ratkaistiin vaiheen 11 eri haarojen julkaisuprotokolla (#324): ensin pysyvä julkaisuaie ja GUID arkistohaaraan, sitten julkinen main-commit, sen takaisinlukutarkistus ja arkiston viimeistely, lopuksi erillinen Pages-varmennus. Määriteltiin CAS-konfliktit, epäselvän commitin tunnistus, osittaisen onnistumisen palautuminen ja julkaisun tilan sekä julkisen saatavuuden erottelu. Julkaisu on idempotentti ja jatkuu samasta publication_id:stä.
- **1.0.23 – 2.12.2026:** valmistui yleiskäyttöinen RSS 2.0 -adapteri (#327): asetuspohjainen aihe–tehtävätyyppi-syötepolku, UUIDv4-GUID, pubDate lähteen aikavyöhykkeellä, content:encoded ilman item-linkkiä, immutable-item-append, GUID-/delivery-duplikaattien esto, korjaussuhteen metatieto ja RSS-aggregaatin idempotentti rebase. Saman syötteen useat julkaisupyynnöt ketjutetaan. 316 yksikkö- ja sopimustestiä sekä instanssin validointi onnistuivat.
- **1.0.22 – 2.12.2026:** valmistui itsenäinen HTML-julkaisuadapteri (#326): tiukka HTML-fragmentin allowlist ja deterministinen sarjoinnin, saavutettava CSP-suojattu HTML5-runko, turvalliset linkit ja näkyvät linkkitekstit, otsikkohierarkian tarkistus, publication_id-kohtainen pysyvä polku, supersedes-publication-id-metatieto sekä idempotentti sama-sisältöretry. HTML ei riipu RSS:stä. 298 yksikkö- ja sopimustestiä sekä instanssin validointi onnistuivat.
- **1.0.20 – 2.12.2026:** täsmennettiin idempotenssin tiivistesemantiikka: HTML:n content_digest kattaa koko muuttumattoman tiedoston, RSS:n content_digest yksittäisen GUID-itemin. Koko RSS-syötteen payload_digest on erillinen ja saa muuttua samanaikaisten lisäysten yhteydessä; CAS-konfliktissa syöte muodostetaan uudelleen uusimmasta HEADista samalla publication_id:llä ja item-tiivisteellä.
- **1.0.21 – 2.12.2026:** valmistui yleinen V2-julkaisukerros (#325): hyväksytyn toimituksen, kohteiden ja artefaktien validointi; adapterirekisteri; tyypitetty JSON-validointi; rajattu adapterikonteksti; pysyvän julkaisuaieen run/event-muodostus; usean julkaisun ja RSS-aggregaatin uudelleenmuodostuksen testit. Yksikkö- ja sopimustestit 284/284 sekä instanssin perustietojen validointi onnistuivat.
- **1.0.19 – 2.12.2026:** täsmennettiin adapterin tietoturvaraja: adapteri ei saa run/task-objekteja tai sisäisiä toimituspolkuja, tarkistussummia ja repositorioviitteitä; vain rajattu julkinen artefaktimetatieto ja sisältö välitetään. Kohdeasetukset ja payload skannataan salaisuuksien varalta, sisäiset julkaisupolut ja tyhjät payloadit hylätään. JSON-skeemaversio lukitaan Draft 2020-12:een ja format-tarkistukset otetaan käyttöön.
- **1.0.18 – 2.12.2026:** dokumentoitiin vaiheen 11 yleisen julkaisukerroksen toteutuksen tietosopimus: resolved_config.publication_targets määrittää adapterireitityksen ja resolved_config.artifact_schemas tyypitettyjen JSON-artefaktien inline-skeemat. Ulkoiset skeemaviittaukset estetään; JSON-artefaktit arkistoidaan mutta niitä ei julkaista ilman eksplisiittistä pyyntöä. Adapterin payload muodostetaan ennen erillistä Git-kirjoitusorkestrointia.
- **1.0.11 – 2.12.2026:** yhdenmukaistettiin v2-toimituspaketin konkreettinen polkurakenne tuottajapromptin ja toimitusesimerkkien kanssa: delivery.json sekä manifestissa luetellut artefaktit saman delivery_id-hakemiston alla. Täsmennettiin, että paketin ylimääräiset tiedostot hylätään. Kirjattiin avoin v2-tehtäväpyynnön ja ennen toimitusta syntyvän kanonisen run-/events-tilan säilytyspaikka (#322), joka on ratkaistava ennen vastaanottotyönkulun Git-integraation viimeistelyä.
- **1.0.10 – 1.12.2026:** täsmennettiin, ettei artefaktimanifesti sisällä oman toimituscommitinsa SHA:ta; toimituscommit yksilöi koko paketin run-tietueessa ja artefaktit varmennetaan polun, koon ja SHA-256-summan avulla.
- **1.0.9 – 1.12.2026:** poistettiin artefaktimanifestin itseviittaava revision-kenttä; koko toimituspaketin SHA yksilöidään run-tietueen deliveries[].revision-kentässä ja artefaktit varmennetaan polun, koon ja SHA-256-summan avulla.
- **1.0.8 – 1.12.2026:** täsmennettiin lähtörevisioiden ristiinvalidointi run-tietueen snapshotiin ja artefaktirevision vertailu toimituscommitin revisioon.
- **1.0.7 – 1.12.2026:** erotettiin tuottajan käyttämät lähtörevisiot toimituscommitin artefaktirevisiosta ja määriteltiin vastaanottajan vertailu run-tietueen delivery revision -arvoon.
- **1.0.6 – 1.12.2026:** kirjattiin v2-run- ja tapahtumaskeemojen #314 valmistuminen sekä run-tietueen toimitus-, artefakti- ja julkaisukytkennät.
- **1.0.5 – 1.12.2026:** täsmennettiin tuottajatietojen pakolliset ja valinnaiset osat sekä saman toimituksen sisäiset johdannaisviittaukset.
- **1.0.4 – 1.12.2026:** kirjattiin v2-toimitusskeeman, luokkakohtaisten esimerkkien ja artefakti-/julkaisupyyntöviittausten tarkistimen #313 valmistuminen.
- **1.0.3 – 1.12.2026:** yhdenmukaistettiin laaduntarkistukset kaikkien tehtäväluokkien yhteiseen quality_checks-kenttään ja poistettiin maintenance-tuloksen päällekkäinen checks-taulukko.
- **1.0.2 – 1.12.2026:** kirjattiin v2-toimitusskeeman #313 valmistuminen ja seuraavaksi riippuvaksi työksi run-/tapahtumaskeema #314.
- **1.0.1 – 1.12.2026:** täsmennettiin yhteisen result-objektin vähimmäiskentät ja tyhjän artefaktiluettelon merkitys; toteutustiketit #313–#314 luotiin.
- **1.0.0 – 1.12.2026:** määriteltiin yleinen v2-toimitus, 0..N-artefaktit ja julkaisut, luokkakohtaiset tulokset, kanoninen run-tietue, tapahtumahistoria sekä v1/v2-yhteensopivuus ja toteutusjärjestys.


## 1.0.40 RSS-kanavan metatiedot ja vanhan tehtäväsnapshotin yhteensopivuus — 5.12.2026

RSS-syötteisiin lisätään atom:link rel="self", generator ja lastBuildDate. Itseosoitteen HTTPS-osoite annetaan uusien tehtäväsnapshotien julkaisukohteen self_url-asetuksessa, jotta jaettava ohjelmisto ei sisällä instanssikohtaista Pages-osoitetta. lastBuildDate vastaa uusimman itemin pubDate-arvoa. Vanha syöte täydennetään seuraavan julkaisun yhteydessä; aiempia item-elementtejä ei muuteta. Jo muodostettu muuttumaton aktiivinen tehtäväsnapshot voi sisältää vanhan kohdeasetuksen ilman self_url-kenttää. Tällainen tehtävä julkaisee ilman atom-itseviittausta, joka tulee mukaan seuraavan uuden määrityssnapshotin julkaisusta.

## 13. Main-haaran operatiivisen tallennuksen toteutustilanne

V2:n aktiivisen tehtävän yksinkertaistettu tallennusmalli on toteutettu ohjelmistorepossa. Aktiivinen tehtävä on suoraan data/producer/tehtava.json-tiedostossa, jonottavat ehdokkaat ovat data/producer/tehtavajono/-hakemistossa ja run-/event-tiedot säilyvät data/producer/runs/-hakemistossa. Tehtävän revision tallennetaan runin task_request.revision-kenttään; erillistä aktiivisen tehtävän manifestia tai main-haaran run-kohtaista snapshot-hakemistoa ei ole. Vastaanotto, julkaisu ja terminaaliarkistointi lukevat nyt tehtävän aktiivisesta tai arkistoidusta sijainnista. Instanssin työnkulut käyttävät ohjelmistorepon `main`-haaraa ilman erillistä ohjelmistokiinnitystä. Tehtävän ja ajon `software_revision` voi säilyä diagnostiikkatietona, mutta sillä ei ole yhteensopivuustarkistuksen roolia.


## 1.0.43 RSS-itemin XML-muotoiluvälien normalisointi — 5.12.2026

RSS-itemin GUID-sisällön tiiviste poistaa `content:encoded`-kentän lopusta XML-sarjoituksen lisäämän rivinvaihdon ja sisennysvälilyönnit ennen vertailua. Nämä eivät ole osa HTML-fragmentin merkityksellistä sisältöä. Normalisointi vaikuttaa vain vertailutiivisteeseen: olemassa olevaa itemiä ei muokata. Saman GUIDin aidosti muuttunut sisältö hylätään edelleen. HTML-entiteettien normalisointi on lisäksi käytössä, mutta se ei ollut tämän tuotantovirheen juurisyy.

## 1.0.44 RSS-itemin HTML-whitespace-normalisointi — 5.12.2026

RSS-itemin GUID-sisältövertailu muodostaa `content:encoded`-kentän HTML-fragmentista normalisoidun tokeniesityksen. Tavallisen tekstin HTML-whitespace (`välilyönti`, tabulaattori, rivinvaihto ja form feed) tiivistetään yhdeksi välilyönniksi. `pre`- ja `textarea`-elementtien sisältö säilytetään täsmälleen. Elementtien nimet, järjestys ja attribuutit osallistuvat vertailuun. Normalisointi koskee vain tiivisteen muodostamista; julkaistua itemiä ei muokata. Saman GUIDin todellinen sisältömuutos hylätään edelleen.


## 1.0.45 Vanhan RSS-julkaisun tiivisteyhteensopivuus — 5.12.2026

Julkaisuhistorian uudelleenkäsittelyssä uusi RSS-HTML-whitespace-normalisointi voi tuottaa aiemmin tallennetusta `content_digest`-arvosta poikkeavan tiivisteen, vaikka GUID-itemin sisältö on sama. Aiemman julkaisun tiivistettä ei muuteta. Ero hyväksytään vain, kun julkaisutietueen tila on `published`, RSS-adapteri löytää saman GUID-itemin olemassa olevasta syötteestä ja varmistaa sen vastaavan nykyistä sisältöä uudella semanttisella vertailulla. Julkaisupolun on pysyttävä samana. Jos itemiä ei löydy tai sisältö ei vastaa, ristiriita hylätään. Uuden julkaisun tiivisteet muodostetaan nykyisellä algoritmilla.


## 1.0.46 RSS-julkaisuaikeen ja syöteaggregaatin tiivisteiden erottaminen — 5.12.2026

RSS-julkaisuaie yksilöi muuttumattoman GUID-itemin, mutta sen valmisteltu payload on koko kumuloituva syöte. Siksi myöhemmät item-lisäykset voivat muuttaa syötteen `payload_sha256`- ja `payload_digest`-arvoja ilman, että aiempi julkaisu muuttuu. Olemassa olevaa RSS-julkaisuaietta verrataan tällöin pysyvän identiteetin, polun ja item-kohtaisen `content_digest`-arvon perusteella; alkuperäistä aietiedostoa ei kirjoiteta uudelleen. HTML-julkaisuissa koko payload pysyy muuttumattomana, joten sen payload-tiivisteiden ristiriita hylätään edelleen.


## 1.0.47 Osittaisten raporttien julkaisu ja XML-nimiavaruuksien URL-tarkistus — 5.12.2026

Tracking-tehtävän käyttökelpoinen `partial`-tulos julkaistaan samalla tavalla kuin `success`-tulos, kun raportoitavia havaintoja ja tehtävän mukainen julkaisukohde on olemassa. Raportissa kuvataan tiedonkeruun rajoitteet. `no_report` tarkoittaa, ettei julkaistavaa sisältöä ole.

Vastaanoton XML-tarkistus ei enää tulkitse nimiavaruuden tunniste-URI:a HTTP-linkiksi. XML:n tekstisisällöt ja attribuuttiarvot tarkistetaan edelleen, joten varsinainen epävarma HTTP-linkki aiheuttaa yhä varoituksen.


## 1.0.49 Yhden JSON-tiedoston atominen inbox-toimitus — 5.12.2026 (olemassa olevan polun käsittely korvattu versiossa 1.0.52)

Tuottaja toimittaa koko paketin yhtenä uutena JSON-tiedostona polkuun `deliveries/{delivery_id}/delivery.json`. Kääre sisältää `envelope_version`-version, alkuperäisen toimitusmetadatan `delivery`-kentässä sekä artefaktien tavut `artifacts`-taulukossa base64-koodattuina. Jokainen artefakti yksilöidään `artifact_id`-arvolla. Kääreen skeema on `schemas/delivery/delivery-envelope-v1.schema.json`.

Artefaktien alkuperäinen media_type säilyy toimitusmetadatassa. Tekstimuotoinen XML (mukaan lukien RSS-itemin `application/xml` kulkee JSON-merkkijonon sisällä base64-koodattuna UTF-8-tavujonona; JSON-kääre ei muuta eikä uudelleenkoodaa artefaktin sisältöä. Myös muut teksti- ja binääriartefaktit kulkevat samoina tavuina. SHA-256 ja size_bytes viittaavat aina dekoodattuihin alkuperäisiin artefaktitavuihin.

Tuottaja luo tiedoston GitHub Contents API:n tiedostonluontitoiminnolla. Yhden uuden tiedoston luonti muodostaa yhden commitin eikä vaadi inbox-haaran nykyisen Git-puun SHA:ta. GitHub säilyttää haaran muut tiedostot. Polku on toimitustunnistekohtainen eikä sitä päivitetä. Alkuperäisessä mallissa tuottaja luki olemassa olevan polun takaisin; tämä toimintatapa poistettiin versiossa 1.0.52. Nykyisessä mallissa olemassa olevaa polkua ei lueta eikä ylikirjoiteta, vaan toimituksen tila jätetään vastaanottajan selvitettäväksi. Tuottaja ei rakenna toimitusta usean blobin, puun ja commitin Git Data API -ketjuna.

Vastaanotin tunnistaa versionoidun kääreen, tarkistaa sen rakenteen, artefaktien yksilöllisyyden, base64-koodauksen, tavukoot ja SHA-256-tiivisteet sekä muodostaa paikalliseen inbox-checkoutiin nykyisen sisäisen toimituspaketin (delivery.json ja artefaktitiedostot). Tämän jälkeen nykyinen toimituksen skeema-, viite-, sisältö-, arkistointi- ja julkaisuprosessi jatkuu ennallaan. Arkistoon tallennetaan vastaanottimen validoima sisäinen toimituspaketti, ei siirtokäärettä. Vanhojen hakemistomuotoisten toimitusten vastaanotto säilyy yhteensopivana.

Yhden JSON-tiedoston commit on atominen: vastaanotin näkee joko koko kääreen tai ei sitä lainkaan. Se ei tarkoita, että usean erillisen tiedoston kirjoittaminen olisi atomista; siksi tuottajan toimituspolku sisältää vain yhden tiedoston.

## 1.0.50 Aiempi tuottajan paikallinen ja etäeheystarkistusmalli — 5.12.2026 (korvattu versiossa 1.0.52)

Alkuperäinen toteutus edellytti tuottajalta paikallisen ja takaisinluetun siirtokääreen tavutason tarkistamista. Tämä toimintamalli on myöhemmin korvattu: tuottaja ei validoi siirtokääreen tai lähetettyjen artefaktien teknistä eheyttä.

Alkuperäinen ohjeistus vaati tuottajaa lukemaan tiedoston takaisin GitHubista sekä vertaamaan JSON- ja artefaktitavuja. Tämä vaatimus on poistettu versiossa 1.0.52. Tuottaja ei tee `artifact-integrity`-tarkistusta eikä merkitse sitä hyväksytyksi; tarkistuksen suorittaa vastaanotin.

Jos vastaanottajan tarkistuksessa payloadin koko tai tiiviste poikkeaa manifestista, vastaanotin hylkää toimituksen. Tuottaja ei tee tätä päätelmää.




## 1.0.48 Tuottajan RSS-item-XML:n hyväksyminen julkaisuadapterissa — 5.12.2026

RSS-tuottaja toimittaa RSS-julkaisua varten yhden itsenäisen `<item>`-elementin artefaktina (`artifact_type: rss_item`, `media_type: application/xml`. Julkaisuadapteri validoi itemin XML-rakenteen, pakolliset kentät, GUID-tunnisteen ja `content:encoded`-HTML-fragmentin sekä lisää validoidun itemin kanoniseen RSS-syötteeseen. Itemissä ei sallita `link`-elementtiä. Julkaisuadapteri vastaa syötteen kanavametatiedoista, aggregoinnista ja idempotentista julkaisusta. Aiempi HTML-artefaktin syöttötapa säilyy yhteensopivana vanhoille toimituksille.


## 1.0.51 Partial-tuloksen kattavuuskynnyksen täsmennys — 5.12.2026

`partial`-tulosta käytetään, kun tehtävän kannalta olennainen osa tiedonkeruusta jäi tosiasiallisesti tekemättä tai kattavuus jäi merkittävästi tehtävän määriteltyä scopea heikommaksi. Yleinen epävarmuus siitä, ettei kaikkien maailman kielten kattavaa hakua voida taata, ei yksinään edellytä `partial`-tilaa. Tavanomaiset haun rajat kuvataan tarvittaessa raportissa tai epävarmuuksissa, ja tulos voi silti olla `success`. `partial` edellyttää konkreettista, tehtävän kannalta olennaista kattavuuspuutetta, kuten merkittävän kieli-, alue-, lähde- tai ajanjakson jäämistä tosiasiassa tutkimatta. Osittainen raportti julkaistaan edelleen normaalisti, kun tehtävän määritys edellyttää julkaisua.


## 1.0.55 Tuottajan eheystarkistusten rajaus — 5.12.2026

Tuottajan `quality_checks`-taulukkoon ei lisätä `artifact-integrity`- eikä `envelope-roundtrip`-tarkistusta. Siirtokääreen ja artefaktien teknisen eheyden tarkistaa vastaanotin.

## 1.0.54 Hylätyn toimituksen korjattu uudelleenlähetys — 5.12.2026 (revisiotarkistuksen osalta korvattu versiossa 1.0.56)

Hylätty toimitus säilytetään muuttumattomana. Jos saman ajon kaikki aiemmat toimitukset on kirjattu hylätyiksi, tehtävän määräaika ei ole umpeutunut eikä inboxissa ole vielä vastaanottamatonta toimitusta, tuottaja saa lähettää korjatun toimituksen samalla `run_id`-tunnisteella mutta uudella `delivery_id`-tunnisteella ja uudella polulla. Vastaanotin säilyttää molemmat toimitusmerkinnät historiassa. `supersedes_delivery_id` asetetaan vain, kun uusi toimitus korvaa aiemmin hyväksytyn toimituksen. Jo vastaanotetun tai hyväksytyn toimituksen jälkeen samaa ajoa ei toimiteta uudelleen.

Toimituksen `instance_revision`-kenttää ei vaadita. Vastaanotin ei vertaa toimituksen revisiometatietoa tehtävän tai run-tietueen arvoihin. Tehtävän muuttumaton sisältö yksilöidään edelleen `run.task_request.revision`-kentällä; tehtävän inputs- ja instructions-viitteiden revision-arvoja käytetään niiden sisältöjen noutamiseen.

## 1.0.53 Tuottajan käynnistysohjeen yhdenmukaistaminen — 5.12.2026 (paikallinen JSON-syntaksitarkistus lisätty versiossa 1.0.61)

Yhteinen käynnistysohje yhdenmukaistettiin yleisen tuottajapromptin kanssa: tuottaja ei validoi siirtokääreen skeemaa tai teknistä eheyttä eikä lue GitHubiin lähetettyä tiedostoa takaisin. Olemassa oleva tai epäselvä toimitus jätetään vastaanottajan selvitettäväksi. Paikallinen JSON-syntaksin tarkistus lisättiin myöhemmin versiossa 1.0.61. Päästä päähän -testin toimituspohjasta poistettiin tuottajalle kuulumatonta `artifact-integrity`-hyväksyntää kuvaava tarkistus.

## 1.0.52 Toimituksen validointivastuu vastaanottajalle — 5.12.2026 (paikallinen JSON-syntaksitarkistus lisätty versiossa 1.0.61)

Tuottaja ei validoi toimituksen teknistä eheyttä eikä lue GitHubiin kirjoitettua JSON-tiedostoa takaisin. Se muodostaa manifestin pakolliset koko- ja SHA-256-metatiedot artefaktien lopullisista tavuista, paketoi artefaktit base64-muodossa ja lähettää yhden JSON-tiedoston GitHub Contents API:n tiedostonluontitoiminnolla. Kääreen muodostustyökalu ei vertaa payloadien kokoja tai tiivisteitä manifestiin. Paikallisen lopullisen JSON-tiedoston syntaksin jäsentäminen lisättiin erikseen versiossa 1.0.61.

Tuottaja ei merkitse `artifact-integrity`-tarkistusta hyväksytyksi. Vastaanotin vastaa koko toimituksen teknisestä validoinnista: se tarkistaa kääreen rakenteen, base64-koodauksen, artefaktien yksilöllisyyden, dekoodatut tavukoot ja SHA-256-tiivisteet sekä toimituksen skeeman, viitteet ja sisällön. Virheellinen toimitus hylätään vastaanotossa. GitHubin onnistunut tiedostonluonti vahvistaa vain lähetyksen, ei toimituksen eheyttä tai hyväksyntää. Jos toimituspolku on jo olemassa tai tiedostonluonnin tulos jää epäselväksi, tuottaja ei lue tai ylikirjoita sitä vaan jättää tilan vastaanottajan selvitettäväksi.


## 1.0.56 Toimituksen instanssirevision tarkistuksen poistaminen — 5.12.2026

Toimituksen `instance_revision` ei enää ole pakollinen eikä sitä verrata tehtäväpyynnön tai run-tietueen arvoihin. Kenttä säilyy valinnaisena, väljänä metatietona vanhojen toimitusten yhteensopivuuden vuoksi. Tuottaja ei kopioi sitä toimitukseen eikä tarkista sen pituutta tai vastaavuutta. Näin yksittäinen kopiointivirhe ei hylkää muuten kelvollista toimitusta. Tehtäväpyynnön `instance_revision` ja syöte-/ohjeviitteiden revision-arvot säilyvät snapshotin noutamista varten; runin `task_request.revision` yksilöi muuttumattoman tehtävätiedoston. Näitä tehtävän muodostamisen ja noutamisen revision-viitteitä ei poistettu.


## 1.0.57 RSS-item-artefaktin tyyppinimen yhteensopivuus — 5.12.2026

RSS-item-XML-artefaktin ensisijainen tyyppinimi on `rss_item`. Julkaisuadapteri hyväksyy yhteensopivuuden vuoksi myös aiemmin toimitetun muodon `rss-item`, koska yleinen artefaktiskeema sallii molemmat tunnisteet. Molemmat muodot käsitellään samalla tavalla, kun media_type on `application/xml`. Tuottajaprompti ohjeistaa käyttämään jatkossa ensisijaista `rss_item`-muotoa. Regressiotesti kattaa myös aiemman yhdysmerkillisen muodon.


## 1.0.58 RSS-itemin GUID on yksinomaan UUIDv4 — 5.12.2026

RSS-itemin `<guid>`-elementin sisältö on täsmälleen julkaisupyynnön `publication_id`-arvo, joka on UUIDv4-merkkijono ilman etuliitettä tai muuta lisäosaa. Nimestä muodostettu slug kuuluu vain HTML-julkaisun tunnisteeksi eikä sitä hyväksytä RSS-itemin GUID-arvoksi. RSS-julkaisuadapteri vaatii julkaisupyynnön tunnisteeksi UUIDv4:n ja asettaa sen itemin GUID-arvoksi myös silloin, kun tuottajan itemissä on virheellinen tai eri GUID. Näin vastaanotin korjaa tuottajan tunnisteen eikä julkaise virheellistä GUID-arvoa. Olemassa olevan syötteen GUID-arvojen on oltava UUIDv4-muotoisia. HTML-julkaisun slug-tunnisteiden tuki säilyy erillisenä. Tuottajaprompti ja regressiotestit vastaavat tätä erottelua.


## 1.0.59 HTML-fragmentin ensimmäinen otsikkotaso — 5.12.2026 (korvattu versiossa 1.0.60)

HTML-julkaisun sisältöfragmentti saa alkaa millä tahansa otsikkotasolla h2–h6. Otsikkotasojen väliin jäävien tasojen tarkistus tehdään vasta ensimmäisen otsikon jälkeen. Näin RSS-itemin tavanomainen h3-alkuinen `content:encoded` hyväksytään, mutta myöhemmät virheelliset tasohypyt estetään edelleen. Lisätty regressiotesti h3-alkuiselle fragmentille.


## 1.0.60 HTML-otsikkohierarkian saavutettavuus ja julkaisun jatkuvuus — 5.12.2026

HTML-tuottajaprompti ohjeistaa tavoittelemaan saavutettavaa semanttista rakennetta, kuvaavia linkkitekstejä ja loogista otsikkohierarkiaa. HTML-julkaisija normalisoi sisältöfragmentin otsikot julkaisusivun h1-otsikon jälkeen alkavaksi hierarkiaksi: ensimmäinen sisältöotsikko muutetaan h2-tasolle ja myöhempi tasohyppy tiivistetään enintään yhden tason nousuksi. Otsikkotasojen hyppy ei siten estä julkaisua. Normalisointi muuttaa vain otsikkoelementtien tasoja; muu sisältö säilyy. HTML:n turvallisuus-, syntaksi- ja rakennetarkistukset ovat edelleen voimassa.


## 1.0.61 Tuottajan JSON-syntaksitarkistus ja karanteenin historiaskannaus — 6.12.2026

Tuottaja validoi valmiin paikallisen yhden tiedoston siirtokääreen JSON-syntaksin ennen GitHubiin lähettämistä. Tarkistus jäsentää täsmälleen lopullisen tiedoston JSON-jäsentimellä. Se ei tarkista kääreen skeemaa tai rakennetta eikä artefaktien base64-sisältöjä, tavukokoja tai SHA-256-tiivisteitä; nämä jäävät vastaanottajan vastuulle. GitHubiin lähetettyä tiedostoa ei lueta takaisin.

A16:n koko Git-historian tietoturvaskannaus säilyttää raakasisällön salaisuus- ja henkilötietoskannauksen myös vastaanottajan karanteeniin siirtämille toimituksille. Jos sama virheellinen `delivery.json`-siirtokääre esiintyy karanteenipolussa, sen JSON-jäsennysvirhe ei yksin estä julkaisua. Muiden JSON- ja JSONL-tiedostojen jäsennysvirheet estävät edelleen tarkistuksen. Karanteenin alkuperäisiä tiedostoja tai Git-historiaa ei muuteta.


## 1.0.62 Inbox-siivous yhden JSON-tiedoston toimitusmallissa — 6.12.2026

Julkaisun jälkeinen inbox-siivous käsittelee nykyisen yhden tiedoston toimitussopimuksen mukaiset toimitukset oikein. Inbox-haarassa oleva `deliveries/{delivery_id}/delivery.json` on JSON-siirtokääre, kun taas arkistossa säilytetään vastaanottimen purkama sisäinen paketti. Ennen sisältövertailua siivous purkaa inboxin kääreen paikalliseen väliaikaiseen checkoutiin samalla vastaanottimen purkutoiminnolla, joka tarkistaa base64-payloadit, koot ja SHA-256-tiivisteet. Sen jälkeen arkiston ja inboxin puretun paketin tiedostot sekä tavut verrataan täsmällisesti.

Vasta tämän vertailun, hyväksytyn toimitustilan, arkistoidun julkaisutilan ja varmennetun julkisen main-revision jälkeen inbox-paketin tiedostot voidaan poistaa. Virheellinen kääre, puuttuva arkistotiedosto, sisältöero tai julkaisuvarmennuksen epäonnistuminen pysäyttää siivouksen turvallisesti eikä poista inbox-toimitusta. Vanha hakemistomuotoinen inbox-toimitus säilyy yhteensopivana. Regressiotestit käyttävät ensisijaisesti nykyistä JSON-kääremuotoa ja kattavat myös virheellisen kääreen sekä arkisto-/inbox-sisältöeron.


## 1.0.63 Nykyisen toimintamallin dokumentaation yhtenäistäminen — 6.12.2026

Täsmennettiin, että V2-toimitus- ja ajotietosopimus on aktiivinen kaikille tehtäväluokille. Päivitettiin käyttöönoton tila vastaamaan käytössä olevaa ChatGPT-tuottajatehtävää ja ulkoista cron-orkestrointia. HTML-julkaisun otsikkotasojen normalisointi kuvataan toteutuksen mukaisesti: tasohypyt normalisoidaan eivätkä ne estä julkaisua. Aiempi rinnakkaisen V1/V2-käyttöönoton kuvaus poistettiin aktiivisesta osuudesta.


## 1.0.64 JSON-kääreen huomioivan inbox-siivouksen tuotantovarmennus — 6.12.2026

Cron-ajo #322 onnistui koko käsittelyketjussa. Inbox-siivous purki yhden tiedoston JSON-kääreen, vertasi purettua sisältöä arkistopakettiin ja poisti täsmälleen varmennetut `delivery.json`- ja artefaktipolut. Sama ajo varmisti Pages-julkaisun ja arkistoi terminaalitilaan päätyneen Wakaliwood-runin. Seuraava cron-ajo #323 muodosti uuden aktiivisen Wakaliwood-seurantatehtävän. Tämä vahvisti 1.0.62:ssa kuvatun siivouskorjauksen todellisessa instanssissa.


## 1.0.65 Lähdekatkelmien luettavuus ja käsiteltyjen inbox-toimitusten siivous — 6.12.2026

Lähdetarkistuksen readability-enumiin lisättiin `search_excerpt`, jotta hakutuloksen katkelmasta luettu mutta avaamatta jäänyt lähdesivu voidaan kuvata täsmällisesti. Tuottajaprompti määrittelee nyt kaikki sallitut arvot ja niiden käytön. Inbox-siivous poistaa myös hylätyt ja karanteeniin arkistoidut toimitukset, mutta vasta kun arkistomerkintä ja alkuperäiset tavut on varmennettu. Hyväksyttyjen toimitusten julkaisun varmennus säilyy ennallaan.
