# JSON Schema -hakemisto

Kaikki yhteiset tietosopimukset käyttävät JSON Schema Draft 2020-12 -standardia. Jokaisella itsenäisellä sopimuksella on pysyvä HTTPS-URI-muotoinen `$id`, oma semanttinen versio ja paikalliset suhteelliset `$ref`-viittaukset. URI:n muoto on `https://schemas.aiheseurain/<vastuualue>/<sopimus>.schema.json`. URI on skeeman pysyvä tunniste, ei nouto-osoite; validointi käyttää vain repositorion paikallisia tiedostoja. Nykyiset tracking-/maintenance-sopimukset säilyvät versiossa `1.0.0`. Tehtäväpyynnöstä ja toimitusmetatiedoista on rinnakkaiset v2-skeemat. Määritysten yleiskäyttöiset laajennukset ovat rinnakkaisia sopimuksia: tehtävätyyppi `2.0.0`, tracking-määritys `2.0.0` sekä production-tehtävän ja julkaisukohteen määritykset `1.0.0`.

## Vastuualueet

Yleiskäyttöisyyden määritys- ja tehtäväpyyntömallin suunnitteluratkaisu on dokumentissa [Yleiskäyttöisyyden määritys- ja tehtäväpyyntösopimukset](../docs/yleiskayttoisyyden-maaritys-ja-tehtavapyyntosopimukset.md). V1-tehtäväpyyntö- ja toimitusskeemat säilyvät muuttumattomina. Niiden rinnalla ovat tehtäväpyynnön 2.0.0- ja toimitusmetatietojen 2.0.0-skeemat. Määritysskeemoihin on lisätty rinnakkaiset yleiskäyttöiset sopimukset: `task-type-v2.schema.json`, `topic-v2.schema.json`, `production-task.schema.json` ja `publication-target.schema.json`. Tehtäväpyynnön 2.0.0, toimitusmetatietojen 2.0.0 sekä kanonisen run- ja tapahtumaskeemojen 2.0.0 versiot on toteutettu. Vastaanoton, arkistoinnin ja julkaisujen suorittavat käsittelypolut toteutetaan erillisissä tiketeissä.



Skeemojen tavoiterakenteessa erotetaan määritysten lisäksi tehtäväpyyntö, toimituksen yhteiset metatiedot, tehtävätyyppikohtaiset tulosaineistot ja julkaisumuotokohtaiset sisällöt. Yleiskäyttöisen tiedonkeruun ja julkaisemisen periaate on kuvattu dokumentissa [Yleiskäyttöinen tiedonkeruu ja julkaiseminen](../docs/yleiskayttoinen-tiedonkeruu-ja-julkaiseminen.md). V1-skeemat kuvaavat nykyistä tracking-/maintenance- ja RSS-painotteista sopimusversiota. V2-tehtäväpyyntö ja v2-toimitusmetatiedot tukevat yleistä tehtäväluokkamallia ja artefakteja; run-, vastaanotto- ja julkaisukerros eivät vielä käsittele v2-toimituksia.
- `common/`: vain merkitykseltään ja rajoitteiltaan yhtenevät osarakenteet.
- `configuration/`: v1- ja v2-tehtävätyypit, v1- ja v2-aihemääritykset, production-tehtävät, julkaisukohteet, profiilit, lähderekisteri ja ehdotukset.
- `task/`: tyypitetty tehtäväpyyntö, luokkakohtaiset viittaukset ja asetussnapshotin rakenne. Tehtäväpyynnön käyttö on kuvattu [tietosopimusohjeessa](../docs/task-request.md).
- `delivery/`: v1-toimitusmetatiedot sekä v2:n yleinen toimitus, artefaktimanifestit, julkaisupyynnöt, havainnot ja laaduntarkistukset. V2:n pääskeema on `delivery-metadata-v2.schema.json`; esimerkit ovat `delivery-tracking-v2-example.json`, `delivery-production-v2-example.json` ja `delivery-maintenance-v2-example.json`.
- `receiver/`: v1- ja v2-kanoniset ajotiedot ja tapahtumat sekä ylläpitotiedot. V2-pääskeemat ovat `run-v2.schema.json` ja `event-v2.schema.json`; esimerkit ovat `run-tracking-v2-example.json`, `run-production-v2-example.json`, `run-maintenance-v2-example.json` sekä kolme `event-*-v2-example.json`-tiedostoa.

Vaiheessa 2 luotu `schemas/definitions/instance.schema.json` säilyy instanssin perustietojen ainoana skeemana; sitä ei kopioida.

## Käyttö ja versiointi

Tehtäväpyynnön 2.0.0 ja toimitusmetatietojen 2.0.0 skeemat ovat rinnakkaisia sopimuksia. V2-run- ja tapahtumaskeemat on lisätty rinnakkaisina; vastaanoton ja julkaisujen suoritus- ja tilaskeemat versioidaan erikseen. Määritysskeemat käyttävät rinnakkaisia v1- ja v2-tiedostoja, jotta vanhoja instanssimäärityksiä ei tarvitse muuttaa heti. Yhteensopimattomat muutokset saavat uuden MAJOR-version. Instanssimääritykset, esimerkit, promptit, validointi ja testit päivitetään saman toteutuskokonaisuuden yhteydessä. Vanhoja toimituksia tai julkaisuja ei muuteta takautuvasti.
Jokainen itsenäinen JSON-tietue validoidaan omaa pääskeemaansa vasten. `resolved_config` validoidaan lisäksi tehtävätyypin ilmoittamaa asetusskeemaa vasten. `events.jsonl` validoidaan rivi kerrallaan. Suhteelliset viittaukset ratkaistaan saman muuttumattoman ohjelmistorevision tiedostoista, ei verkosta tai liikkuvasta haarasta. Rakenteellinen validointi ei korvaa monen tiedoston toiminnallista validointia. V2-toimituksen sisäiset artefakti- ja julkaisupyyntöviittaukset tarkistetaan funktiolla `scripts/validate_delivery.py::validate_delivery_references`; run-tietueiden toimitus-, artefakti- ja julkaisukytkennät sekä tapahtumavirran järjestys tarkistetaan funktioilla `scripts/validate_run.py::validate_run_references` ja `validate_event_stream`.

Versiointi on semanttinen: PATCH yhteensopiville korjauksille, MINOR yhteensopiville lisäyksille ja MAJOR yhteensopimattomille muutoksille. Julkaistua MAJOR-versiota ei muuteta hiljaisesti. Tehtäväpyyntö ja toimitusmetatiedot sisältävät oman `schema_version`-kenttänsä.
