# JSON Schema -hakemisto

Kaikki yhteiset tietosopimukset käyttävät JSON Schema Draft 2020-12 -standardia. Jokaisella itsenäisellä sopimuksella on pysyvä HTTPS-URI-muotoinen `$id`, oma semanttinen versio ja paikalliset suhteelliset `$ref`-viittaukset. URI:n muoto on `https://schemas.aiheseurain/<vastuualue>/<sopimus>.schema.json`. URI on skeeman pysyvä tunniste, ei nouto-osoite; validointi käyttää vain repositorion paikallisia tiedostoja. Tämän ensimmäisen julkaisun skeemat ovat versiossa `1.0.0`.

## Vastuualueet

Yleiskäyttöisyyden määritys- ja tehtäväpyyntömallin suunnitteluratkaisu on dokumentissa [Yleiskäyttöisyyden määritys- ja tehtäväpyyntösopimukset](../docs/yleiskayttoisyyden-maaritys-ja-tehtavapyyntosopimukset.md). Nykyiset skeemat ovat edelleen versioita 1.0.0 ja tukevat tracking-/maintenance-mallia. Uuden production-luokan ja julkaisukohteiden skeemat lisätään vasta erillisissä toteutustiketeissä.



Skeemojen tavoiterakenteessa erotetaan määritysten lisäksi tehtäväpyyntö, toimituksen yhteiset metatiedot, tehtävätyyppikohtaiset tulosaineistot ja julkaisumuotokohtaiset sisällöt. Yleiskäyttöisen tiedonkeruun ja julkaisemisen periaate on kuvattu dokumentissa [Yleiskäyttöinen tiedonkeruu ja julkaiseminen](../docs/yleiskayttoinen-tiedonkeruu-ja-julkaiseminen.md). Nykyiset skeemat kuvaavat nykyistä tracking-/maintenance- ja RSS-painotteista sopimusversiota; tämä tavoiterakenne ei tarkoita, että uusia sopimuksia tai skeemoja olisi jo toteutettu.
- `common/`: vain merkitykseltään ja rajoitteiltaan yhtenevät osarakenteet.
- `configuration/`: tehtävätyypit, profiilit, aiheet, lähderekisteri ja ehdotukset.
- `task/`: tyypitetty tehtäväpyyntö, luokkakohtaiset viittaukset ja asetussnapshotin rakenne. Tehtäväpyynnön käyttö on kuvattu [tietosopimusohjeessa](../docs/task-request.md).
- `delivery/`: tuottajan toimitukset, havainnot ja laaduntarkistukset.
- `receiver/`: vastaanottajan ajotiedot, tapahtumat ja ylläpitotiedot.

Vaiheessa 2 luotu `schemas/definitions/instance.schema.json` säilyy instanssin perustietojen ainoana skeemana; sitä ei kopioida.

## Käyttö ja versiointi

Kun yleiskäyttöisyyden tietosopimuksia toteutetaan, tehtäväpyynnön, toimituksen, tulosaineistojen ja julkaisujen skeemat versioidaan erikseen. Yhteensopimattomat muutokset saavat uuden MAJOR-version. Instanssimääritykset, esimerkit, promptit, validointi ja testit päivitetään saman toteutuskokonaisuuden yhteydessä. Vanhoja toimituksia tai julkaisuja ei muuteta takautuvasti.
Jokainen itsenäinen JSON-tietue validoidaan omaa pääskeemaansa vasten. `resolved_config` validoidaan lisäksi tehtävätyypin ilmoittamaa asetusskeemaa vasten. `events.jsonl` validoidaan rivi kerrallaan. Suhteelliset viittaukset ratkaistaan saman muuttumattoman ohjelmistorevision tiedostoista, ei verkosta tai liikkuvasta haarasta. Rakenteellinen validointi ei korvaa monen tiedoston toiminnallista validointia.

Versiointi on semanttinen: PATCH yhteensopiville korjauksille, MINOR yhteensopiville lisäyksille ja MAJOR yhteensopimattomille muutoksille. Julkaistua MAJOR-versiota ei muuteta hiljaisesti. Tehtäväpyyntö ja toimitusmetatiedot sisältävät oman `schema_version`-kenttänsä.
