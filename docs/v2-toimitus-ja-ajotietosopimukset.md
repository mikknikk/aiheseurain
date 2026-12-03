# Yleiskäyttöiset v2-toimitus- ja ajotietosopimukset

**Versio:** 1.0.33  
**Tila:** hyväksytty suunnitteluratkaisu; v2-toimitus-, run- ja tapahtumaskeemat sekä niiden esimerkit ja viittaustarkistimet #313–#314 valmiit; vaiheen 10 vastaanoton tietoturvaportti, karanteeni, manuaalinen varoitushyväksyntä ja tekninen retry-handoff toteutettu ja testattu; vaiheen 11 eri haarojen julkaisuprotokolla ratkaistu issuen #324 mukaisesti ja yleinen julkaisukerros #325 sekä HTML- ja RSS-adapterit #326–#327 toteutettu ja testattu  
**Päivitetty:** 3.12.2026

## 1. Tavoite

### Pysyvien määritystunnisteiden muoto

Toimitusten `task_ref`-rakenteessa välitetään määrityksen kanoninen tunniste sellaisenaan. Uudet `production_task_id`- ja `maintenance_task_id`-arvot ovat ihmisluettavia, vakaita slug-tunnisteita, eivät UUID-arvoja. Ne kuvaavat pysyvää tehtävämääritystä; yksittäinen ajo, toimitus ja tapahtuma yksilöidään edelleen UUID-tunnisteilla. Aiemmissa arkistoiduissa tehtävissä ja toimituksissa esiintyvät UUID-muotoiset määritystunnisteet hyväksytään edelleen taaksepäin yhteensopivuuden vuoksi, eikä historiallista aineistoa muokata. `tracking_id` säilyy nykyisessä muodossaan.

Tämä dokumentti määrittelee yleiskäyttöisen tiedonkeruu- ja julkaisualustan v2-toimituksen, tulosartefaktit, julkaisupyynnöt, kanonisen ajotietueen ja tapahtumahistorian.

Tehtäväpyynnön v2 (#310–#311) erottaa jo tracking-, production- ja maintenance-tehtäväluokat. Nykyiset toimitus- ja ajotietosopimukset ovat kuitenkin v1-mallia, jossa tracking ja maintenance ovat erikseen kuvattuja mutta production-luokkaa ei voida esittää täydellisesti.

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
9. **V1 säilyy rinnalla.** Historiallisia v1-tietueita ei muunneta eikä ylikirjoiteta. V2 lisätään rinnakkaisina skeemoina ja lukupolku valitsee version schema_version-kentän perusteella.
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
| software_revision, instance_revision | tuottajan käyttämien ohjelmisto- ja instanssiasetusten täsmälliset lähtörevisiot |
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

Tuottajan on laskettava artefaktin `size_bytes` ja `sha256` lopullisesta tiedostosta ohjelmallisesti. Ohjelmistorepon `scripts/finalize_delivery_manifest.py` viimeistelee manifestin tiedostojen todellisista tavuista ja `--check`-tila varmistaa arvot muuttamatta tiedostoja. Toimitusta ei saa merkitä eheystarkistuksen osalta hyväksytyksi eikä lähettää ennen kuin molemmat vaiheet onnistuvat. Tiivisteitä ei saa arvioida, päätellä tekstipituudesta tai kirjoittaa käsin.

Artefaktimanifestiin ei tallenneta sen sisältävän commitin SHA:ta, koska commit ei voi sisältää omaa lopullista tunnistettaan ilman itseviittausta. Koko toimituspaketin sisältävän commitin SHA tallennetaan run-tietueen deliveries[].revision-kenttään. Vastaanottaja lukee artefaktien polut tästä revisiosta ja tarkistaa niiden koon sekä SHA-256-summan. software_revision ja instance_revision kuvaavat erikseen tuottajan käyttämiä lähtörevisioita. Run-tietueen `task_request.revision` osoittaa täsmälliseen arkistohaaran commitiin, jossa kyseinen tehtäväpyyntötiedosto luotiin. `instance_revision` on erillinen instanssimääritysten lähderevisio, ja sen on vastattava tehtäväpyynnön sekä toimituksen `instance_revision`-arvoa. Artefaktin sisältö on muuttumaton. Muutettu sisältö toimitetaan uutena artefaktina. Aiemman artefaktin tunnistetta tai tarkistussummaa ei kirjoiteta uudelleen.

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
- class_result.period on pakollinen.
- Nykyisen v1-mallin lähde- ja kanavatarkistukset, havainnot, kategoriayhteenvedot ja laadunvarmistus säilyvät tracking-luokan alla.
- Tulostilat säilyvät: success, partial, no_report ja failed.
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

1. **Identiteetti:** schema_version, run_id, task_class, task_ref, software_revision ja instance_revision.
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

**Nykyinen toteutus (#333):** V2:n tehtäväsnapshot, run-tietue ja tapahtumahistoria tallennetaan `raportit-arkisto`-haaraan jo jonotuksessa. Arkistohaara toimii nykyisessä toteutuksessa operatiivisena tilalähteenä ennen tuottajan käynnistymistä ja koko käsittelyn ajan. Tämä on toteutunut koodikäyttäytyminen, ei enää hyväksytty tavoitemalli.

**Hyväksytty tavoitemalli (#344, ei vielä toteutettu):** `main` on V2:n jonossa olevien ja käsittelyssä olevien tehtävien operatiivinen tietovarasto. V2 käyttää V1:n `data/tehtava.json`- ja `runs/`-rakenteista erillistä polkuavaruutta. Toteutuksen lähtökohtainen rakenne on:

- `data/producer/tasks/{run_id}/task.json`: tehtävän muodostamishetkellä muuttumaton V2-tehtäväsnapshot.
- `data/producer/runs/{run_id}/run.json`: tehtävän ajantasainen operatiivinen tila.
- `data/producer/runs/{run_id}/events.jsonl`: append-only-tapahtumahistoria.
- `data/producer/active-task.json`: vakioitu osoitin seuraavaan tuottajalle tarjottavaan tehtävään; ei tehtäväsnapshotin kopio eikä jonotietueiden korvike.
- `data/producer/queue/`: mahdollinen erillinen jonon apuindeksi vain, jos toteutus osoittaa sen tarpeelliseksi; yksittäiset tehtävät ja runit ovat joka tapauksessa kanonisia tietueita omissa poluissaan.

Jonotuksen tehtävävalinta, tehtäväsnapshot, runin aloitustila, aloitustapahtumat ja aktiivisen tehtävän manifesti tallennetaan yhdessä CAS-suojatussa `main`-commitissa. Tehtävän `task_request.revision` viittaa siihen täsmälliseen main-commit-SHA:han, jossa muuttumaton tehtäväsnapshot luotiin. Myöhemmät run- ja tapahtumapäivitykset eivät muuta tehtäväsnapshotia tai sen lähderevisiota.

Tehtävän elinkaaren ajan operatiivinen run- ja tapahtumatila säilyy main-haarassa. Inbox-toimitukset, validointi, hyväksyntä, hylkäys, mahdolliset ihmishyväksynnät ja julkaisut päivittävät tätä operatiivista tilaa määriteltyjen CAS-suojattujen siirtymien mukaisesti. Hyväksytyt tai hylätyt toimituspaketit voidaan kopioida arkistoon jo käsittelyn aikana muuttumattomina auditointi- ja julkaisulähteinä; tämä ei siirrä tehtävää, runia tai tapahtumahistoriaa arkistoon eikä päätä tehtävän elinkaarta. Tehtävä saavuttaa terminaalitilan vasta, kun kaikki sen tehtävätyypin edellyttämät käsittelyvaiheet ovat päättyneet; esimerkiksi hyväksyntää tai pakollista julkaisua odottava tehtävä ei ole vielä arkistointivalmis.

**Terminaalitilan arkistointi:** kun tehtävä saavuttaa sopimuksen mukaisen terminaalitilan (esimerkiksi `completed`, `failed`, `expired`, `cancelled` tai lopullisesti hylätty), arkistointikerros kopioi `raportit-arkisto`-haaraan tehtäväsnapshotin, lopullisen run-tietueen ja koko tapahtumahistorian sekä varmistaa, että kaikki käsitellyt toimitukset ja tarvittavat validointi-/julkaisutiedot ovat arkistossa ja viitattu oikein. Toimituspaketit voivat olla arkistossa jo ennen tehtävän terminaalitilaa. Arkistokopio luetaan takaisin ja tarkistetaan SHA-256-tiivisteiden, polkujen ja viittausten avulla. Vasta onnistuneen varmennuksen jälkeen V2:n operatiiviset kopiot poistetaan `main`-haarasta ja aktiivisen tehtävän manifesti siirtyy seuraavaan tehtävään tai `none`-tilaan.

Haarojen välinen siirto ei ole atominen. Arkistokopiointi tehdään ensin ja main-cleanup vasta sen jälkeen. Jos arkistocommit onnistuu mutta cleanup epäonnistuu, mainin operatiiviset tietueet säilyvät ja sama arkistointi voidaan varmentaa idempotentisti uudelleen; arkistokopiota ei poisteta. Jos cleanupin vastaus jää epäselväksi, seuraava ajo lukee molemmat haarat ja jatkaa todellisen sisällön perusteella. Aiemmin #333:n nykyisellä mallilla arkistoidut tehtävät säilyvät muuttumattomina; niitä ei siirretä takautuvasti.

`raportit-inbox` sisältää vain tuottajan toimittamat käsittelemättömät paketit poluissa `deliveries/{delivery_id}/delivery.json` ja niiden artefaktit. Tuottaja kirjoittaa inboxiin, ei tehtävän operatiivisiin tietueisiin eikä arkistohaaraan. Vastaanottaja validoi paketin ja päivittää aktiivisen ajon tilan main-haarassa tavoitemallin mukaisesti. Inbox-paketti poistetaan vasta, kun toimituksen säilytys ja takaisinluvun varmennus ovat onnistuneet.

**Julkaisuketjun yhteensovitus on osa #344:ää.** Nykyinen julkaisuvalmistelu lukee hyväksytyt toimitukset ja kanoniset runit arkistohaarasta. Tavoitemallissa tehtävä/run ei saa siirtyä arkistoon ennen kuin tehtävä on terminaalitilassa. Hyväksytty toimitus voidaan kuitenkin arkistoida erillisenä muuttumattomana aineistona julkaisua varten. Julkaisuvalmistelun on luettava aktiivisen ajon tila main-haarasta ja yhdistettävä se arkistoituun toimitukseen ilman, että koko tehtävä arkistoidaan ennenaikaisesti. Julkaisuaikeiden pysyvä arkistointi ja Pages-varmennus sovitetaan tähän järjestykseen; terminaaliarkistointi viimeistelee lopullisen tehtävähistorian. #344:n toteutus ratkaisee täsmällisen väliaikaisen julkaisuaineiston ja arkistointirajan.

#### 4.3.1 Haarojen välinen julkaisuprotokolla

Julkaisu toteutetaan pysyvään intentioon perustuvana, eteenpäin palautuvana monivaiheisena protokollana. Kahden haaran välille ei väitetä muodostuvan atomista transaktiota. Nykyisessä julkaisuprotokollassa kanoninen run-tila pysyy `raportit-arkisto`-haarassa. #344:n tavoitemallissa keskeneräisen tehtävän operatiivinen tila pysyy `main`-haarassa; julkaisuvalmistelu sovitetaan lukemaan sitä ja arkistoimaan koko tehtävä vasta terminaalitilassa.

1. **Valmistele ja kirjaa julkaisuaie arkistoon.** Vastaanottaja tarkistaa hyväksynnän, julkaisukohteen, artefaktiviittaukset, julkisuusrajat ja adapterin. Se muodostaa julkaisuyksikön käyttäen tehtävän software_revision- ja instance_revision-revisioita sekä tallentaa sen SHA-256-content_digest-tiivisteen. HTML-julkaisussa yksikkö on koko muuttumaton tiedosto; RSS-julkaisussa se on yksittäinen GUIDilla yksilöity item, ei koko muuttuva syötetiedosto. Adapteri voi lisäksi palauttaa payload_digest-tiivisteen juuri sillä hetkellä muodostetulle aggregaattitiedostolle. Yhdessä arkistohaaran CAS-commitissa run-tietueeseen lisätään pysyvä publication_id, toimitus- ja artefaktiviitteet, kohde, status=pending ja verification_status=not_run; tapahtumahistoriaan lisätään publication_started, jonka details.content_digest ja details.path yksilöivät sisällön ja tavoitepolun. Commitin on oltava luettavissa takaisin ennen kuin julkista haaraa muutetaan. RSS-adapterissa publication_id luodaan satunnaisena UUIDv4-tunnisteena ja sitä käytetään myös RSS-itemin GUIDina; sama GUID on siten tallessa kanonisessa arkistossa ennen RSS-itemin kirjoittamista. HTML-julkaisu käyttää muuttumatonta, publication_id:n yksilöimää polkua.

2. **Kirjoita julkinen sisältö main-haaraan.** Vastaanottaja lukee uusimman main-HEADin, tarkistaa ettei sama publication_id tai sama RSS-GUID ole jo julkaistu ja tekee vain julkaisuartefaktit sisältävän commitin. RSS-syötteen päivitys säilyttää aiemmat itemit täsmälleen muuttumattomina; HTML-julkaisu lisätään uutena yksilöitynä tiedostona. Kirjoitus tehdään fast-forward/CAS-periaatteella ilman force pushia. Kilpailevan muutoksen jälkeen sisältö muodostetaan uudelleen uusimmasta HEADista ja tarkistetaan ennen uutta yritystä.

3. **Varmenna main-commit ja viimeistele kanoninen tila.** Vastaanottaja lukee main-haarasta tavoitepolun ja varmentaa julkaisuyksikön: HTML-tiedoston koko sisältö vastaa content_digest-tiivistettä; RSS-syötteessä publication_id/GUID löytyy täsmälleen kerran ja kyseisen itemin sisältö vastaa content_digest-tiivistettä. RSS:n koko aggregaattitiedoston payload_digest voi muuttua muiden samanaikaisten julkaisujen vuoksi, eikä sen muuttuminen yksin ole ristiriita. Vasta tämän jälkeen arkistohaaraan tehdään uusi CAS-commit: julkaisun status muuttuu arvoon published, revision saa main-commitin SHA:n, julkaisuhetki tallennetaan ja tapahtumahistoriaan lisätään publication_committed. Jos arkistopäivitys epäonnistuu, julkaisuaie säilyy pending-tilassa ja palautuminen viimeistelee sen todellisen main-sisällön perusteella.

4. **Varmenna Pages erillisenä vaiheena.** Pages-työnkulun valmistuminen ja julkisen URL:n sisältö tarkistetaan erikseen. Onnistuminen päivittää arkiston varmennustiedot ja lisää publication_verified-tapahtuman. Pagesin viive tai epäonnistuminen jättää main-commitin ja julkaisun ennalleen; uudelleenyritys käynnistää tai tarkistaa Pages-julkaisun uudelleen eikä kirjoita samaa sisältöä uudelleen eikä luo uutta publication_id:tä.

5. **Käsittele epäselvät tulokset repositorion todellisen tilan perusteella.** Jos GitHubin commit-vastaus katoaa tai työnkulku keskeytyy, seuraava yritys etsii main-haarasta saman publication_id:n/GUIDin, tavoitepolun ja julkaisuyksikön content_digest-tiivisteen. RSS:n aggregaattisyöte voidaan muodostaa uudelleen uusimmasta main-HEADista, kunhan sama item pysyy muuttumattomana. Täsmäävä julkaisu tarkoittaa, että main-commit onnistui; arkiston viimeistelyä jatketaan ilman uutta julkista kirjoitusta. Jos sama tunniste löytyy eri sisällöllä tai tavoitepolussa on odottamaton sisältö, käsittely pysähtyy ristiriitaan eikä ylikirjoita aineistoa. Jos sisältöä ei löydy, samaa aiemmin arkistoitua intentiota voidaan yrittää uudelleen.

6. **Käsittele pysyvät virheet ja korjaukset erillään.** Julkaisun tekninen tai sisältöön liittyvä pysyvä virhe kirjataan arkistoon publication_failed-tapahtumana ja status arvoksi failed. Jo tehtyä main-commitia ei poisteta tai muokata Pages-virheen vuoksi. Sisällöllinen korjaus tai täydennys on uusi julkaisu omalla publication_id:llä ja viittauksella aiempaan julkaisuun.

Jokainen arkistohaaran tilasiirtymä ja siihen kuuluva tapahtumalisäys tallennetaan samassa arkistohaaran commitissa. Arkisto- ja main-haaran kirjoitukset ovat kumpikin atomisia vain oman haaransa sisällä. Kaikki kirjoitukset käyttävät ei-pakottavaa fast-forward/CAS-menettelyä; samanaikaiset julkaisut tai saman RSS-syötteen muutokset käsitellään lukemalla uusi HEAD ja laskemalla muutos uudelleen. Yhtään tilaa ei päätellä pelkästä työnkulun edellisestä tuloskoodista.

| Häiriökohta | Pysyvä tila | Palautuminen |
|---|---|---|
| Julkaisuaie ei tallennu arkistoon | Julkaisua ei ole aloitettu | Uusi yritys muodostaa aikeen; main-haaraan ei kirjoiteta |
| Arkistoaie tallentui, main-commitia ei syntynyt | pending | Sama intentio kirjoitetaan main-haaraan |
| Main-commit syntyi, vastaus jäi epäselväksi | pending | Tarkista polku, tunniste ja tiiviste; älä tee uutta commitia jos sisältö täsmää |
| Main-commit onnistui, arkiston viimeistely epäonnistui | pending | Lue mainin todellinen tila ja viimeistele run/events arkistossa |
| Arkisto viimeistelty, Pages viivästyy tai epäonnistuu | published, varmennus not_run tai failed | Uusi Pages-rakennus ja URL-varmennus; ei uutta main-kirjoitusta |
| Tunniste tai sisältö on ristiriidassa | failed tai manuaalista selvitystä odottava tila | Älä ylikirjoita; kirjaa ristiriita ja pysäytä julkaisu |


Vastaanoton kokorajat voidaan kiinnittää tehtäväpyynnön `resolved_config.receiver_limits`-objektiin. Tuetut positiiviset kokonaislukukentät ovat `max_files`, `max_file_bytes` ja `max_total_bytes`; puuttuvat arvot käyttävät ohjelmiston teknisiä oletusrajoja ja virheelliset arvot pysäyttävät käsittelyn. Rajat eivät ole aihe- tai liiketoimintakohtaisia oletuksia.

Nykyinen vastaanoton sisältöportti tarkistaa yleiset salaisuus- ja tunnistemallit, yksityiset rakenteiset kentät, vaaralliset URL-skeemat, JSON-muodon sekä XML/SVG-muodon. Se toimii fail-closed-periaatteella. Löydökset luokitellaan: critical/high estävät hyväksynnän, warning vaatii ihmisen päätöksen ja note tallennetaan informatiivisena havaintona. A16:n koko julkisen repositorion, Git-historian, riippuvuuksien ja lopullisten julkaisuartefaktien tarkistus on edelleen erillinen julkaisuvaiheen portti vaiheessa 11.

Tämä malli ei aktivoi v2-tehtäväjonoa tai tuottajaa eikä muuta v1:n `main`-haaran tehtäväpyyntöä, ajastuksia tai promptteja.


### 4.3.2 Itsenäinen HTML-julkaisuadapteri

HTML-adapteri muodostaa yhdestä hyväksytystä text/html-artefaktista itsenäisen HTML5-julkaisun. Se ei tarvitse RSS-itemiä tai syötetiedostoa. Julkaisupolku on aina `publications/{topic_id}/{task_type}/{publication_id}/index.html`. Aihe- ja tehtävätyyppitunnisteet tulevat toimituspaketin `task_ref`-objektista; tuotantotoimituksen `topic_id` on pakollinen toimitusskeemassa 2.1.0. Tunnisteet validoidaan turvallisiksi hakemistokomponenteiksi. Täysi publication_id säilyy kanonisessa run-tietueessa ja HTML-metatiedoissa. Toimitusskeemassa 2.2.0 HTML-julkaisun `publication_id` johdetaan tutkimuksen nimestä. Sama tutkimus samassa aihe–tehtävätyyppi-kokonaisuudessa säilyttää saman tunnisteen myös myöhemmissä ajoissa: uusi ajo laajentaa samaa HTML-sivua samaan polkuun. Päivitetty tiedosto kirjoitetaan uutena main-commitina, joten aiemmat versiot säilyvät Git-historiassa ja alkuperäiset toimitusartefaktit arkistossa. Saman ajon retry tarkistaa edelleen julkaisuintention sisältötiivisteen ja hylkää muuttuneen payloadin. HTML-adapteri tarkistaa lisäksi, että slug vastaa julkaisun näkyvää otsikkoa; jos eri otsikot tuottaisivat saman slug-polun, julkaisu pysähtyy törmäysvirheeseen eikä korvaa toista tutkimusta. Vanhojen toimitusskeemaversioiden UUID-julkaisut säilyvät luettavina. RSS-itemit käyttävät erillisiä UUIDv4-publication_id-tunnisteita ja pysyvät append-only; myöhempi tutkimuspäivitys tuottaa uuden RSS-itemin.

Tuottajan HTML-artefakti on fragmentti, ei kokonainen HTML-dokumentti. Adapteri hyväksyy vain koodissa ja testeissä määritellyn semanttisten elementtien ja attribuuttien allowlistin. Scriptit, tyylit, kuvat, SVG, iframe-kehykset, lomakkeet, tapahtumankäsittelijät, tuntemattomat attribuutit ja ulkoiset resurssit hylätään. Linkeissä sallitaan HTTPS, mailto, sivunsisäiset ankkurit ja turvalliset suhteelliset polut; HTTP-, javascript-, data- ja traversal-polut hylätään. Linkillä on oltava näkyvä tekstisisältö. Otsikkotasoja ei saa hypätä, fragmentissa ei sallita h1-elementtiä, ja virheellinen sisäkkäisyys tai sulkematon elementti hylätään.

Adapteri ei korjaa virheellistä HTML:ää hiljaisesti. Se jäsentää fragmentin, tarkistaa rakenteen ja attribuutit, pakenee tekstin ja attribuutit sekä sarjoittaa tuloksen deterministisesti. Se muodostaa turvallisen sivurungon, jossa on kielimääritys, viewport, tiukka Content-Security-Policy, ohita sisältöön -linkki, yksi h1, semanttinen main/article-rakenne, luettava typografia ja taulukoiden perustyylit. Ulkoisia skriptejä, fontteja tai kuvia ei ladata.

Julkaisun metatietoihin sisältyvät otsikko, kuvaus, kieli, luontiaika, publication_id ja artifact_id. Jos aiempi julkaisu on korjauksen tai täydennyksen kohde, orkestrointi ratkaisee supersedes_delivery_id:n perusteella aiemman publication_id:n arkistosta ja välittää sen adapterille; sivu sisältää tällöin supersedes-publication-id-metatiedon. Alkuperäisen runin ja toimituksen sisäiset viitteet säilyvät kanonisessa run-tietueessa eikä niitä vuodateta julkiseen HTML:ään.

Saman publication_id:n uudelleenyritys on idempotentti: jos kohteessa oleva sisältö vastaa täsmälleen muodostettua dokumenttia, sama payload voidaan palauttaa uudelleen; jos sisältö poikkeaa, adapteri pysähtyy ristiriitaan eikä ylikirjoita sitä. Varsinainen main-haaran kirjoitus, Pages-julkaisun valmistumisen tarkistus ja julkisen URL:n varmennus kuuluvat yhteiseen orkestrointiin (#328).


### 4.3.3 RSS 2.0 -julkaisuadapteri

RSS-adapteri muodostaa RSS 2.0 -syötteen tehtäväpyynnön resolved_config.publication_targets-snapshotin perusteella. Kohteen settings sisältää topic_id:n, task_type_id:n, kanavan title-, link-, description- ja language-arvot. Aihe- tai tehtävätyyppikohtaisia ohjelmistokoodin haaroja ei ole. Syötetiedoston nimi sisältää molemmat tunnisteet: feeds/{topic_id}-{task_type_id}.xml. Jokaiselle aihe–tehtävätyyppi-yhdistelmälle on oma syöte.

Jokainen RSS-julkaisupyyntö muodostaa yhden RSS-itemin. Item sisältää title-, description-, pubDate-, guid- ja content:encoded-elementit sekä tarvittaessa korjaussuhteen category-metatiedon. Item-tason link-elementtiä ei tuoteta; lähdelinkit ovat HTML-sisällössä. content:encoded sisältää turvalliseksi validoidun HTML-fragmentin. RSS-kanavan link on HTTPS-osoite. RSS/XML 1.0:ssa kielletyt ohjausmerkit, DTD/entity-määritykset, virheelliset syötteet ja turvattomat asetukset hylätään.

Toimitusskeemassa 2.2.0 tuottaja antaa julkaisupyynnössä pakollisen `publication_id`-tunnisteen. Se muodostetaan julkaisun nimestä deterministiseksi ASCII-slugiksi ilman päivämäärää, ajo- tai toimitustunnistetta. Sama tutkimus samassa aihe–tehtävätyyppi-kokonaisuudessa käyttää kaikissa myöhemmissä ajoissa samaa tunnistetta, jolloin uusi ajo laajentaa aiempaa tutkimusta. UUIDv4 säilyy vanhojen toimitusskeemaversioiden ja vanhojen julkaisujen yhteensopivana tunnisteena; uudet 2.2.0-julkaisut käyttävät slugia sekä HTML-polussa että RSS-GUIDissa.

Uusi item lisätään syötteen alkuun. Aiemmat itemit säilytetään muuttumattomina; niiden GUIDien on oltava yksilöllisiä publication_id-tunnisteita (vanhoissa syötteissä UUIDv4, uusissa 2.2.0-toimituksissa nimestä johdettu slug) eikä niissä saa olla item-tason link-elementtiä. Virheellinen tai ristiriitaisen kanavametatiedon sisältävä syöte hylätään. Sama GUID ja sama item-content_digest on idempotentti uudelleenyritys; sama GUID eri sisällöllä on ristiriita. RSS-itemin content_digest kattaa vain kyseisen itemin, kun taas koko syötetiedoston payload_digest muuttuu lisäysten yhteydessä. CAS-konfliktissa adapteri muodostaa syötteen uudelleen uusimmasta main-sisällöstä ja säilyttää saman GUIDin sekä item-tiivisteen.

Saman kohteen useat julkaisupyynnöt käsitellään järjestyksessä: RSS-adapteri saa edellisen pyynnön muodostaman syötteen ja lisää seuraavan itemin siihen. Näin viimeinen julkaisuplan sisältää kohteen lopullisen syötteen. Yksilölliset HTML-polut eivät käytä tätä jaettua sisältöketjua vaan existing_content_by_publication-viittausta. Saman toimituksen sama kohde ja sama artefaktijoukko voidaan julkaista vain kerran eri request_id:llä; GUID-tarkistus estää syötteen kaksoisitemit.

Jos delivery ilmoittaa supersedes_delivery_id:n, orkestrointi voi ratkaista arkistosta aiemman publication_id:n ja adapteri lisää siitä korjaussuhteen category-metatiedon. Varsinainen syötteen kirjoitus main-haaraan, Pages-julkaisun valmistumisen tarkistus ja julkisen URL:n varmennus kuuluvat yhteiseen orkestrointiin (#328–#329).


### 4.4 Vastaanoton löydökset, ihmishyväksyntä ja retry

Vastaanoton run-tietueen `validation` erottaa kolme löydösryhmää:

- `errors`: skeema-, viittaus-, eheys- ja critical/high-tietoturvavirheet. Mikä tahansa pakollisen tarkistuksen virhe estää hyväksynnän.
- `warnings`: ei-estävät mutta manuaalista arviointia vaativat havainnot. Varoitustason toimitusta ei merkitä hyväksytyksi ennen ihmisen päätöstä.
- `notes`: informatiiviset havainnot, jotka tallennetaan run-tietueeseen mutta eivät yksin estä hyväksyntää.

Vastaanoton skanneri tunnistaa muun muassa salaisuuksia, yksityisiä rakenteisia kenttiä, vaarallisia URL-skeemoja ja epävarmoja HTTP-linkkejä. TODO/FIXME/TBD-tyyppiset paikkamerkkimerkinnät kirjataan note-löydöksiksi. Tarkistuksen epäonnistuminen, puuttuva tulos tai rajojen ylitys käsitellään fail-closed-periaatteella. Epäilyttävää sisältöä ei korjata eikä poisteta automaattisesti.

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

Tapahtumatyyppien täsmällinen luettelo ja details-kenttien skeemat määritellään toteutusskeemoissa. Tässä dokumentissa päätetään tapahtumaryhmät ja vastuunjako, ei ylläpidetä rinnakkaista yksityiskohtaista tapahtumaluetteloa.

## 6. Säilytys ja yhteensopivuus

- V1-toimitusmetatiedot, run-tietueet ja tapahtumat säilyvät muuttumattomina.
- V2-skeemat lisätään erillisinä tiedostoina; toimitusskeeman versiot 2.0.0 ja 2.1.0 säilyvät luettavina, ja 2.2.0 tuo julkaisupyynnölle pakollisen pysyvän `publication_id`-slug-tunnisteen. Olemassa olevia v1-skeemoja ei laajenneta production-kentillä.
- Arkistohaara säilyttää alkuperäiset toimituspaketit ja niiden artefaktit. Run-tietue ja tapahtumahistoria viittaavat niihin.
- **Ratkaistu täsmennys (#322):** `raportit-arkisto` on v2:n kanoninen operatiivisen tilan haara. Tehtäväpyyntö, alustava run-tietue ja tapahtumahistoria syntyvät siellä ennen tuottajan käynnistymistä; tarkat polut ja revision-sidonta on määritelty luvussa 4.1. #318–#321:n GitHub-työnkulkuintegraatio toteutetaan tätä mallia vasten.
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

- **1.0.32 – 3.12.2026:** erotettiin nykyinen #333:n arkistohaaraan jonottava V2-toteutus hyväksytystä tavoitemallista (#344), jossa kaikki keskeneräiset tehtävät ja niiden operatiivinen run-/event-tila säilyvät main-haarassa ja siirretään arkistoon vasta terminaalitilassa. Täsmennettiin archive-first-siirron palautuminen sekä julkaisuvalmistelun yhteensovitus, jotta tehtävää ei arkistoida ennen pakollisen julkaisu- ja varmennusketjun päättymistä.


- **1.0.30 – 3.12.2026:** HTML-adapteri tarkistaa, että nimestä johdettu slug vastaa näkyvää julkaisun otsikkoa, ja estää eri otsikoiden slug-törmäyksen ennen olemassa olevan tutkimussivun päivittämistä. Sama otsikko voi silti laajentua myöhemmässä ajossa samaan polkuun.


- **1.0.29 – 3.12.2026:** toimitusskeema 2.2.0 lisää julkaisupyyntöön pakollisen, julkaisun nimestä johdetun `publication_id`-slugin. Tuottaja muodostaa saman tunnisteen saman aihe–tehtävätyyppi-kokonaisuuden samannimiselle tutkimukselle kaikissa ajoissa. HTML käyttää sitä pysyvänä hakemistona ja RSS GUIDina; vanhat UUID-tunnisteet säilyvät yhteensopivina.


- **1.0.28 – 3.12.2026:** inboxin siivous tarkistaa julkaisun main-commitin olevan nykyisen main-HEADin esi-isä (`git merge-base --is-ancestor`) ja varmentaa julkaisutiedoston SHA-256:n. Myöhemmät, julkaisua muuttamattomat main-commitit eivät estä turvallista siivousta.

- **1.0.27 – 3.12.2026:** Pages-varmennustyön arkisto-CAS-kirjoituksen odotettu HEAD luetaan nyt arkistorepositorion työhakemistossa (`git rev-parse origin/raportit-arkisto`), ei virheellisesti alihakemiston polulla. Näin julkisen sisällön onnistuneen SHA-256-varmennuksen tulos saadaan kirjattua kanoniseen run- ja tapahtumahistoriaan.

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


## 13. Main-haaran operatiivisen tallennuksen toteutustilanne

#344:n kaksivaiheinen tallennusratkaisu on hyväksytty. Ohjelmistorepon kehityshaaraan on toteutettu V2-production-tehtävän snapshotin valmistelu `data/producer/tasks/`-polkuun, promptiviitteen muodostus, main-haaran run/event-historian luku ja kaksivaiheisen viimeistelyn perusta. Jonotuksen työnkulku on muutettu tekemään snapshot-commit ja sen jälkeen run/event/manifest-commit sekä palauttamaan keskeytynyt valmistelu seuraavalla ajolla. Terminaalitilaan päättynyt main-tehtävä estää uuden tehtävän valinnan, kunnes arkistointi on valmis.

Tämä on keskeneräinen ohjelmistorepon kehitystoteutus, ei vielä instanssin käytössä oleva toimintamalli. Vastaanotto kirjoittaa edelleen run-/event-tietoja arkistoon, julkaisuketju lukee arkisto-runia ja terminaaliarkistoinnin archive-first/verify/cleanup-mekanismi puuttuu. Instanssin ohjelmistorevisiokiinnitystä ei ole muutettu. Uutta toteutusta ei saa ottaa käyttöön ennen näiden osien mukautusta, regressio- ja palautumistestejä sekä instanssin käynnistysvalidointia.
