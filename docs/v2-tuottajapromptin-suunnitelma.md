# Yleiskäyttöisen v2-tuottajapromptin suunnitelma

**Versio:** 1.0.2  
**Tila:** suunnitteluratkaisu valmis (#315); prompti ja rekisteritietue toteutettu (#316). Promptia ei ole otettu käyttöön  
**Päivitetty:** 2.12.2026

## 1. Tavoite

Määritellään Aiheseuraimen ensimmäinen yleiskäyttöinen tuottajaprompti, joka käsittelee tehtäväpyynnön 2.0.0 ja tuottaa toimitusmetatiedot 2.0.0. Prompti ei saa olettaa, että kaikki tehtävät ovat uutisraportteja tai että jokainen tulos julkaistaan RSS-syötteeseen.

Tämä dokumentti määrittelee promptin vastuut, tehtäväluokkakohtaisen toimintamallin, tiedostopolun, rekisteritietueen ja turvallisuusrajat. Varsinainen suoraan käytettävä promptiteksti on versionhallinnassa tiedostossa `prompts/producer/aiheseurain-general-producer/v2.0.0.txt`.

## 2. Promptin identiteetti ja versio

Pysyvä tunniste ja tiedostopolku:

- prompt_id: `aiheseurain-general-producer`
- prompt_type: `producer`
- nimi: Yleiskäyttöinen tuottaja
- kanoninen versio: `2.0.0`
- tiedosto: `prompts/producer/aiheseurain-general-producer/v2.0.0.txt`

Promptin tunniste ei sisällä versiota. Uudet yhteensopimattomat muutokset saavat uuden MAJOR-version ja uuden tiedoston. Aiemmat promptitiedostot säilyvät muuttumattomina.

Promptin rekisteritietueen yhteensopivuus:
- task_request_schema_version: `2.0.0`
- delivery_schema_version: `2.0.0`
- run_schema_version: `2.0.0`

Run-skeema on tuottajalle taustatieto; tuottaja ei kirjoita run-tietuetta eikä tapahtumahistoriaa.

## 3. Tehtäväpyynnön ja ohjeiden lukeminen

Tuottaja:

1. lukee ainoan kanonisen tehtäväpyynnön instanssin ilmoittamasta polusta;
2. tarkistaa schema_version-arvon ja validoi tehtäväpyynnön sitä vastaavalla skeemalla;
3. käyttää vain tehtäväpyynnön ilmoittamia software_revision- ja instance_revision-arvoja;
4. lukee kaikki inputs- ja instructions-viittaukset täsmälleen ilmoitetuista revisioista;
5. käyttää resolved_config-snapshotia sellaisenaan eikä rakenna määrityksiä uudelleen muuttuvasta main-haarasta;
6. pysäyttää suorituksen, jos tehtäväpyyntö, viittaus, revisio tai pakollinen määritys puuttuu tai on ristiriidassa.

Tehtäväpyynnön instructions-viittaus käyttää nykyistä rakennetta: id, repository, path ja revision. Tuottajapromptin id on aiheseurain-general-producer; versio ja tiedostopolku sidotaan muuttumattomaan ohjelmistorevisioon.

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
- schema_version 2.0.0 ja task_class;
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

Artefaktien lopullisten tiedostojen kirjoittamisen jälkeen tuottaja käyttää `scripts/finalize_delivery_manifest.py`-työkalua `sha256`- ja `size_bytes`-arvojen laskemiseen ja suorittaa sen `--check`-tilassa. Vasta onnistunut tarkistus oikeuttaa merkitsemään `artifact-integrity`-quality_checkin passed-tilaan. Käsin arvioituja tiivisteitä ei hyväksytä.

Saman toimituksen uudelleenlähetys käyttää samaa delivery_id-tunnistetta. Sisällöllinen korjaus muodostaa uuden delivery_id-tunnisteen ja viittaa aiempaan supersedes_delivery_id-kentässä.

## 6. Toimituksen sijoitus ja vastuunjako

Tuottajan toimituspaketti ja artefaktit toimitetaan vain instanssin vastaanottajan määrittelemään inbox-haaraan, jonka nykyinen nimi on `raportit-inbox`.

Ehdotettu pakettipolku:
- toimitusmetatieto: `deliveries/{delivery_id}/delivery.json`
- artefaktit: `deliveries/{delivery_id}/artifacts/{artifact_id}.{ext}`

Tuottaja ei:
- kirjoita instanssin main-haaraan;
- kirjoita arkistohaaraan `raportit-arkisto`;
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

Promptitiedosto on luotu ja rekisteröity ohjelmistorepoon, mutta sitä ei vielä käytetä tuotantotehtävissä. Käyttöönotto edellyttää lisäksi:
1. v2-vastaanottoa, joka lukee inbox-paketin, tarkistaa revisiot ja arkistoi toimituksen;
2. julkaisuadaptereita ja niiden varmennusta;
3. v2-jonotusta ja tuotantotehtävien suoritusohjausta;
4. päästä päähän -testejä koko ketjulle.

Promptin luonti ja rekisteröinti on toteutettu tiketin #316 yhteydessä. ChatGPT:n ajastettua tehtävää, käynnistyspromptia tai kohdekeskustelua ei muuteta tämän työn yhteydessä.

## 9. Muutoshistoria

- **1.0.2 – 2.12.2026:** toteutettiin prompti ja rekisteritietue tiketin #316 mukaisesti. Lisättiin tehtäväluokkien toimintamalli, revisioiden tarkka lukeminen, v2-toimituspaketin muodostus, laadunvarmistus ja vastaanottajan sekä tuottajan vastuunjako. Promptia ei aktivoitu.
- **1.0.1 – 1.12.2026:** kirjattiin suunnittelutiketin #315 valmistuminen ja erillinen hyväksyntää odottava toteutustiketti #316.
- **1.0.0 – 1.12.2026:** määriteltiin yleiskäyttöisen v2-tuottajapromptin identiteetti, tehtäväluokat, toimituspaketti, inbox-vastuunjako, revisioiden käsittely ja käyttöönoton riippuvuudet.
