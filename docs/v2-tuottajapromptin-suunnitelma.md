**Nykyinen yksinkertaistettu toimintamalli (4.12.2026):** Aiheseurain käyttää yhtä raportintuottajaa. Tuottaja lukee aktiivisen tehtävän suoraan main-haaran manifestista, tarkistaa inboxista run_id:n duplikaatit ja toimittaa tuloksen atomisesti inbox-haaraan. Erillistä varausta, claimia, leasea tai heartbeatia ei ole. Tuottaja ei odota Actions-vastaanottoa, arkistointia tai julkaisua; inbox-push käynnistää vastaanoton itsenäisesti. Tämän päätöksen jälkeen vanhat claim-/lease-kuvaukset ovat historiallisia eivätkä kuvaa nykyistä toteutusta.

# Yleiskäyttöisen v2-tuottajapromptin suunnitelma

**Versio:** 1.0.12  
**Tila:** yleiskäyttöinen tuottajaprompti 2.1.2 on rekisteröity; pysyvä ChatGPT-käynnistin hakee ajantasaiset käynnistysohjeet repositoriosta. Yhden tuottajan mallista on poistettu claim-, lease-, heartbeat- ja handoff-mekanismit. Instanssin ohjelmistokiinnityksen validointi ja koko elinkaaren integraatiotestaus ovat vielä kesken. Startup-prompti pysyy planned-tilassa eikä tuottajaa tai ajoitettua tehtävää ole aktivoitu.  
**Päivitetty:** 4.12.2026

## 1. Tavoite

Määritellään Aiheseuraimen ensimmäinen yleiskäyttöinen tuottajaprompti, joka käsittelee tehtäväpyynnön 2.0.0 ja tuottaa toimitusmetatiedot 2.2.0. Prompti ei saa olettaa, että kaikki tehtävät ovat uutisraportteja tai että jokainen tulos julkaistaan RSS-syötteeseen.

Tämä dokumentti määrittelee promptin vastuut, tehtäväluokkakohtaisen toimintamallin, tiedostopolun, rekisteritietueen ja turvallisuusrajat. Varsinainen suoraan käytettävä promptiteksti on versionhallinnassa tiedostossa `prompts/producer/aiheseurain-general-producer/v2.1.2.txt`.

## 2. Promptin identiteetti ja versio

Pysyvä tunniste ja tiedostopolku:

- prompt_id: aiheseurain-general-producer
- prompt_type: producer
- nimi: Yleiskäyttöinen tuottaja
- kanoninen versio: 2.1.2
- tiedosto: `prompts/producer/aiheseurain-general-producer/v2.1.2.txt`

Versio 2.1.2 erottaa tehtäväsnapshotin muuttumattoman revision run-tietueen muuttuvasta operatiivisesta tilasta. Snapshot luetaan manifestin ilmoittamasta repository-, branch-, path- ja revision-viitteestä. Run luetaan erillisestä repository-, branch- ja path-viitteestä ja sen sisältö tarkistetaan manifestin ilmoittamaa SHA-256-tiivistettä vasten. Run-viitteen sisältötiivistettä ei käsitellä tehtäväsnapshotin revisiona. Aiemmat promptiversiot säilyvät muuttumattomina.

Promptin tunniste ei sisällä versiota. Uudet yhteensopimattomat muutokset saavat uuden MAJOR-version ja uuden tiedoston. Aiemmat promptitiedostot säilyvät muuttumattomina.

Promptin rekisteritietueen yhteensopivuus:
- task_request_schema_version: 2.0.0
- delivery_schema_version: 2.2.0
- run_schema_version: 2.0.0

Run-skeema on tuottajalle taustatieto; tuottaja ei kirjoita run-tietuetta eikä tapahtumahistoriaa.

## 3. Tehtäväpyynnön ja ohjeiden lukeminen

Tuottaja:

1. lukee `main`-haaran `data/producer/active-task.json`-manifestin ja hakee tehtäväsnapshotin sekä run-tietueen manifestin omista repository-, branch-, path- ja revision-viitteistä;
2. lukee tehtäväpyynnön täsmälleen run-tietueen `task_request`-viitteen mukaisesta repositoriosta, haarasta, polusta ja commit-revisiosta;
3. tarkistaa schema_version-arvon ja validoi tehtäväpyynnön sitä vastaavalla skeemalla;
4. käyttää vain tehtäväpyynnön ilmoittamia software_revision- ja instance_revision-arvoja;
5. lukee kaikki inputs- ja instructions-viittaukset täsmälleen ilmoitetuista revisioista;
6. käyttää resolved_config-snapshotia sellaisenaan eikä rakenna määrityksiä uudelleen muuttuvasta main-haarasta;
7. pysäyttää suorituksen, jos tehtäväpyyntö, viittaus, revisio tai pakollinen määritys puuttuu tai on ristiriidassa.

Tehtäväpyynnön instructions-viittaus käyttää rakennetta id, repository, path ja revision. Tuottajapromptin id on aiheseurain-general-producer; versio ja tiedostopolku sidotaan muuttumattomaan ohjelmistorevisioon. Tehtäväsnapshotin tarkka tuottajapromptiviite määritellään erillisessä V2-tuottajan käynnistys- ja elinkaarityössä.

## 4. Tehtäväluokkien toimintamalli

| Tehtäväluokka | Tuottajan vastuu | Ei saa olettaa |
|---|---|---|
| tracking | Tarkistaa periodin, lähteet, havainnot ja tehtävätyypin laadunvarmistuksen; tuottaa tarvittavat artefaktit ja mahdolliset julkaisupyynnöt | Että jokainen ajo tuottaa raportin tai RSS-itemin |
| production | Tuottaa tehtävätyypin mukaiset aineistot, analyysit, dokumentit tai muut artefaktit; voi tehdä kertaluonteisen tai toistuvan työn | Periodia, tracking-historiaa, profiileja tai RSS-julkaisua, ellei tehtäväpyyntö niitä vaadi |
| maintenance | Tuottaa analyysin, havainnot, ehdotukset, tarkistukset ja mahdolliset hyväksyntää odottavat muutostiedot | Aihetta, tracking-periodia tai julkista julkaisua |

Tehtävätyypin määritys ratkaisee, mitkä artefaktit ja laadunvarmistustarkistukset ovat pakollisia. Prompti ei lisää kovakoodattuja lähde-, yritys- tai tulosmääriä.

## 5. V2-toimituspaketin muodostaminen

Tuottaja muodostaa yhden delivery-paketin yhtä run_id-arvoa kohti.

Toimituksen yhteinen ulkokuori sisältää:
- schema_version 2.2.0 ja task_class;
- run_id ja uusi delivery_id;
- alkuperäiset software_revision- ja instance_revision-lähtörevisiot;
- producer-tunnisteen ja version;
- result-objektin aloitus- ja valmistumisajoilla sekä yhteenvedolla;
- task_ref- ja class_result-objektit;
- 0..N artefaktia;
- 0..N publication_requests-pyyntöä;
- yhteiset quality_checks-tarkistukset.

Artefaktimanifestissa on artifact_id, artifact_type, media_type, repository, path, sha256 ja size_bytes sekä tarvittaessa kuvaus ja derived_from-viittaukset. Artefaktin sisältävän commitin SHA:ta ei kirjoiteta artefaktimanifestiin. Toimitusmetatieto ja artefaktit sisällytetään samaan inbox-commit-pakettiin; vastaanottaja tallentaa commit-SHA:n run-tietueen deliveries[].revision-kenttään ja tarkistaa artefaktien polut, koot ja SHA-256-summat tästä revisiosta.

Julkaisupyyntö sisältää publication_request_id-, target_id- ja artifact_ids-kentät. Julkaisukohteen formaatti ja asetukset luetaan tehtävän määrityksestä. Tuottaja ei tee julkaisua itse.

Artefaktien lopullisten tiedostojen kirjoittamisen jälkeen tuottaja käyttää scripts/finalize_delivery_manifest.py-työkalua sha256- ja size_bytes-arvojen laskemiseen ja suorittaa sen --check-tilassa. Vasta onnistunut tarkistus oikeuttaa merkitsemään artifact-integrity-quality_checkin passed-tilaan. Käsin arvioituja tiivisteitä ei hyväksytä.

Saman toimituksen uudelleenlähetys käyttää samaa delivery_id-tunnistetta. Sisällöllinen korjaus muodostaa uuden delivery_id-tunnisteen ja viittaa aiempaan supersedes_delivery_id-kentässä.

## 6. Toimituksen sijoitus ja vastuunjako

Tuottajan toimituspaketti ja artefaktit toimitetaan vain instanssin vastaanottajan määrittelemään inbox-haaraan, jonka nykyinen nimi on inbox.

Ehdotettu pakettipolku:
- toimitusmetatieto: deliveries/{delivery_id}/delivery.json
- artefaktit: deliveries/{delivery_id}/artifacts/{artifact_id}.{ext}

Tuottaja ei:
- kirjoita instanssin main-haaraan;
- kirjoita arkistohaaraan arkisto;
- muuta tehtäväpyyntöä, run-tietuetta tai events.jsonl-tapahtumahistoriaa;
- julkaise suoraan RSS:ää, HTML-sivuja tai muita julkisia tiedostoja;
- muuta aikatauluja, aikavyöhykettä, promptien käyttöönottoa tai kohdekeskusteluja.

Vastaanottaja validoi ja arkistoi toimituksen. Julkaisukerros käsittelee hyväksytyt publication_requests-pyynnöt ja julkaisee vain sallitut artefaktit.

## 7. Virhetilanteet ja turvallisuus

- Virheellinen tehtäväpyyntö tai muuttunut/missing revision-pinned input pysäyttää suorituksen.
- Osittainen tulos, epävarmuus ja kattavuusrajoite ilmoitetaan eksplisiittisesti.
- Trackingin no_report ei tarkoita tuotantotehtävän tyhjää onnistumista.
- Productionin tyhjä artefaktiluettelo hyväksytään vain, jos tehtävätyypin tulossopimus sen sallii.
- Maintenance-ehdotusta ei toteuteta ilman tehtävän ja hyväksyntäkäytännön nimenomaista valtuutusta.
- Toimitukseen ei tallenneta salaisuuksia.
- Tuottaja ei keksi lähteitä, tuloksia, tarkistuksia tai julkaisuosoitteita.

## 8. Käyttöönoton riippuvuudet

Yleiskäyttöinen tuottajaprompti ja käynnistysprompti on luotu ja rekisteröity ohjelmistorepoon, mutta niitä ei vielä käytetä tuotantotehtävissä. Käyttöönotto edellyttää tehtäväpyynnön ja manifestin viitteiden toimivuuden validointia, turvallisen inbox-kirjoituksen testaamista, vastaanoton ja julkaisun integraatiotestejä sekä erillistä käyttäjän hyväksyntää ajoitetun tehtävän luomiselle.

ChatGPT:n ajoitettua tehtävää ei ole vielä luotu. Startup-prompti 1.1.1 lukee manifestin, tarkistaa inbox-duplikaatin, käynnistää varsinaisen tutkimustyön ja lopettaa varmennetun inbox-commitin jälkeen. Se ei tee claim-/handoff-pyyntöä eikä odota Actions-työnkulkua. Ajoitettua tehtävää ei luoda eikä sen asetuksia muuteta ilman erillistä käyttäjän hyväksyntää.

## 10. Erottelu käynnistyspromptista

Käynnistysprompti ja yleiskäyttöinen tuottajaprompti ovat eri asioita:

- **startup-prompti** käynnistää ChatGPT-ajon, etsii aktiivisen tehtävän, lukee tehtäväsnapshotin ja reitittää suorituksen täsmälliseen tuottajapromptin versioon;
- **producer-prompti** ohjaa varsinaisen tutkimus-/tuotantotyön, toimituspaketin muodostamisen ja inbox-toimituksen.

Startup-promptin tulee lukea tehtäväkohtaiset jatko-ohjeet repositoriosta. Sille ei kopioida aihekohtaisia tutkimusohjeita eikä producer-promptin sisältöä. Tuottajaprompti haetaan tehtäväsnapshotin ilmoittamasta muuttumattomasta ohjelmistorevisiosta.

## 9. Aktiivisen tehtävän manifesti

ChatGPT-käynnistysprompti lukee instanssirepon `main`-haarasta aina samasta polusta `data/producer/active-task.json`. Manifesti on muuttuva osoitin; se ei ole tehtäväsnapshotin kopio eikä arkistohistorian lähde. Kaikki jonossa ja käsittelyssä olevat V2-tehtävät säilytetään omissa operatiivisissa tietueissaan; manifesti ei korvaa niitä.

Manifestin vastuut:
- `status` ilmaisee, onko aktiivinen tehtävä (`active`) vai onko jono tyhjä (`none`). Mahdollinen `readiness`/`blockers` estää käynnistymisen, jos tehtävän turvallinen suoritus ei ole vielä mahdollinen.
- `task_snapshot` osoittaa muuttumattomaan tehtäväsnapshotiin ja täsmälliseen commit-revisioon; `run` osoittaa ajon run-tietueeseen. Kummankin viitteen repository, branch, path ja revision ratkaistaan erikseen.
- `producer_prompt` tulee tehtäväsnapshotin eksplisiittisestä, revision-pinned promptiviitteestä. Jos viite puuttuu, on ristiriitainen tai ei vastaa rekisteröityä promptiversiota, käynnistysprompti pysähtyy. Oletusversiota ei saa arvata.
- Jono tyhjänä manifesti säilyy samassa polussa tilassa `none`; tiedostoa ei poisteta.

Jonotus päivittää tehtäväsnapshotin, run-tietueen, tapahtumat ja osoittimen yhdessä CAS-suojatussa `main`-commitissa. Terminaalitilan jälkeen archive-first-siirto kopioi lopulliset tietueet arkistoon, varmentaa ne ja poistaa vasta sen jälkeen main-kopiot. Keskeneräinen arkistointi ei saa vaihtaa osoitinta, eikä CAS-konflikti saa ylikirjoittaa uudempaa osoitinta. Vanha aktiivinen tehtävä pysyy osoitettuna, kunnes sen elinkaari päättyy ja seuraava tehtävä on valittu tai jono todetaan tyhjäksi. Startup-prompti ei etsi tehtäviä selaamalla arkiston hakemistoja.

Nykyinen aktiivinen jäkälätutkimuksen tehtävä luotiin ennen tehtäväsnapshotin promptiviitteen käyttöönottoa ja nykyinen instanssi säilyttää sen arkistohaarassa. Sitä ei siirretä takautuvasti eikä muuteta. Manifesti osoittaa siihen estetyssä yhteensopivuustilassa; tuottaja ilmoittaa esteen eikä jää odottamaan.

## 11. Muutoshistoria

- **1.0.10 – 3.12.2026:** yhdenmukaistettiin käynnistys- ja yleispromptien tiedosto-otsakkeet rekisterin kanonisten versioiden kanssa (startup 1.0.2 ja yleisprompti 2.0.7). Lisättiin regressiotesti, joka varmistaa rekisterin ja promptitiedostojen versionumerot. Täsmennettiin toimitusskeeman nykyinen versio 2.2.0.

- **1.0.5 – 3.12.2026:** päivitettiin tuottajapromptin suunnitelma vastaamaan hyväksyttyä säilytysmallia: kaikki keskeneräiset V2-tehtävät ja niiden ajotila ovat `main`-haarassa, manifesti osoittaa main-haaran tietueisiin ja terminaalitilan aineisto arkistoidaan vasta tehtävän päätyttyä (#344). Nykyisen v2.0.5-promptin arkistopolut kirjattiin nykyiseksi toteutukseksi, joka on päivitettävä ennen käyttöönottoa.
- **1.0.4 – 3.12.2026:** määriteltiin ChatGPT-käynnistyspromptin vakioitu aktiivisen tehtävän manifesti instanssirepon `main`-haaraan (`data/producer/active-task.json`), arkistoon osoittavat revision-pinned tehtäväviitteet, tyhjän jonon tila sekä CAS-suojattu päivitys. Käynnistyminen estetään puuttuvan promptiviitteen tai muun ristiriidan yhteydessä; startup-prompti ei selaa arkistoa tehtävän löytämiseksi.
- **1.0.3 – 3.12.2026:** täsmennettiin yleiskäyttöisen tuottajapromptin ja erillisen ChatGPT-käynnistyspromptin vastuunjako sekä linkitettiin käynnistys- ja elinkaarityöhön #336–#342.
- **1.0.2 – 2.12.2026:** toteutettiin prompti ja rekisteritietue tiketin #316 mukaisesti. Lisättiin tehtäväluokkien toimintamalli, revisioiden tarkka lukeminen, v2-toimituspaketin muodostus, laadunvarmistus ja vastaanottajan sekä tuottajan vastuunjako. Promptia ei aktivoitu.
- **1.0.1 – 1.12.2026:** kirjattiin suunnittelutiketin #315 valmistuminen ja erillinen hyväksyntää odottava toteutustiketti #316.
- **1.0.0 – 1.12.2026:** määriteltiin yleiskäyttöisen v2-tuottajapromptin identiteetti, tehtäväluokat, toimituspaketti, inbox-vastuunjako, revisioiden käsittely ja käyttöönoton riippuvuudet.
- **1.0.12 – 4.12.2026:** päivitettiin promptiversiot arvoihin 2.0.9 ja 1.1.1. Poistettiin yhden tuottajan mallista claim-/lease-/heartbeat-/handoff-vaiheet ja täsmennettiin, että tuottaja käyttää manifestin erillisiä haaraviitteitä eikä odota vastaanottoa tai julkaisua.
