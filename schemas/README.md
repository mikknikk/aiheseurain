# JSON Schema -hakemisto

Kaikki yhteiset tietosopimukset käyttävät JSON Schema Draft 2020-12 -standardia. Jokaisella itsenäisellä sopimuksella on pysyvä HTTPS-URI-muotoinen `$id`, oma semanttinen versio ja paikalliset suhteelliset `$ref`-viittaukset. URI:n muoto on `https://schemas.aiheseurain/<vastuualue>/<sopimus>.schema.json`. URI on skeeman pysyvä tunniste, ei nouto-osoite; validointi käyttää vain repositorion paikallisia tiedostoja. Nykyiset tracking-/maintenance-sopimukset säilyvät versiossa `1.0.0`. Määritysten yleiskäyttöiset laajennukset ovat rinnakkaisia sopimuksia: tehtävätyyppi `2.0.0`, tracking-määritys `2.0.0` sekä production-tehtävän ja julkaisukohteen määritykset `1.0.0`.

## Vastuualueet

Yleiskäyttöisyyden määritys- ja tehtäväpyyntömallin suunnitteluratkaisu on dokumentissa [Yleiskäyttöisyyden määritys- ja tehtäväpyyntösopimukset](../docs/yleiskayttoisyyden-maaritys-ja-tehtavapyyntosopimukset.md). Nykyinen tehtäväpyyntöskeema ja toimituksen skeema ovat edelleen versioita 1.0.0; tehtäväpyynnölle on lisätty rinnakkainen 2.0.0-skeema. Määritysskeemoihin on lisätty rinnakkaiset yleiskäyttöiset sopimukset: `task-type-v2.schema.json`, `topic-v2.schema.json`, `production-task.schema.json` ja `publication-target.schema.json`. Tehtäväpyynnön 2.0.0 ja toimitus-/julkaisuskeemat toteutetaan omissa myöhemmissä tiketeissään.



Skeemojen tavoiterakenteessa erotetaan määritysten lisäksi tehtäväpyyntö, toimituksen yhteiset metatiedot, tehtävätyyppikohtaiset tulosaineistot ja julkaisumuotokohtaiset sisällöt. Yleiskäyttöisen tiedonkeruun ja julkaisemisen periaate on kuvattu dokumentissa [Yleiskäyttöinen tiedonkeruu ja julkaiseminen](../docs/yleiskayttoinen-tiedonkeruu-ja-julkaiseminen.md). Nykyiset skeemat kuvaavat nykyistä tracking-/maintenance- ja RSS-painotteista sopimusversiota; tämä tavoiterakenne ei tarkoita, että uusia sopimuksia tai skeemoja olisi jo toteutettu.
- `common/`: vain merkitykseltään ja rajoitteiltaan yhtenevät osarakenteet.
- `configuration/`: v1- ja v2-tehtävätyypit, v1- ja v2-aihemääritykset, production-tehtävät, julkaisukohteet, profiilit, lähderekisteri ja ehdotukset.
- `task/`: tyypitetty tehtäväpyyntö, luokkakohtaiset viittaukset ja asetussnapshotin rakenne. Tehtäväpyynnön käyttö on kuvattu [tietosopimusohjeessa](../docs/task-request.md).
- `delivery/`: tuottajan toimitukset, havainnot ja laaduntarkistukset.
- `receiver/`: vastaanottajan ajotiedot, tapahtumat ja ylläpitotiedot.

Vaiheessa 2 luotu `schemas/definitions/instance.schema.json` säilyy instanssin perustietojen ainoana skeemana; sitä ei kopioida.

## Käyttö ja versiointi

Tehtäväpyynnön 2.0.0 skeema on lisätty rinnakkaisena sopimuksena. Toimituksen, tyypitettyjen tulosaineistojen ja julkaisujen skeemat versioidaan erikseen myöhemmässä vaiheessa. Määritysskeemat käyttävät rinnakkaisia v1- ja v2-tiedostoja, jotta vanhoja instanssimäärityksiä ei tarvitse muuttaa heti. Yhteensopimattomat muutokset saavat uuden MAJOR-version. Instanssimääritykset, esimerkit, promptit, validointi ja testit päivitetään saman toteutuskokonaisuuden yhteydessä. Vanhoja toimituksia tai julkaisuja ei muuteta takautuvasti.
Jokainen itsenäinen JSON-tietue validoidaan omaa pääskeemaansa vasten. `resolved_config` validoidaan lisäksi tehtävätyypin ilmoittamaa asetusskeemaa vasten. `events.jsonl` validoidaan rivi kerrallaan. Suhteelliset viittaukset ratkaistaan saman muuttumattoman ohjelmistorevision tiedostoista, ei verkosta tai liikkuvasta haarasta. Rakenteellinen validointi ei korvaa monen tiedoston toiminnallista validointia.

Versiointi on semanttinen: PATCH yhteensopiville korjauksille, MINOR yhteensopiville lisäyksille ja MAJOR yhteensopimattomille muutoksille. Julkaistua MAJOR-versiota ei muuteta hiljaisesti. Tehtäväpyyntö ja toimitusmetatiedot sisältävät oman `schema_version`-kenttänsä.
