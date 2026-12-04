# Instanssin määritykset

Aiheseurain käyttää yhtä V2-määritysmallia. Aktiiviset aiheet ja tehtävätyypit validoidaan V2-skeemoilla; tuotanto- ja ylläpitotehtävien omat määritysskeemat sekä profiilien skeema ovat erillisiä määrityssopimuksia, eivät vaihtoehtoisia järjestelmäversioita.

## Hakemistot

- `config/instance.json`: instanssin tunniste, nimi, aikavyöhyke ja jonopolitiikka.
- `config/task-types/{id}.json`: tehtävätyypin oletukset, asetusskeema, ylikirjoituspolut, käsittelyvaatimukset, lähdevaatimukset, ohje ja suorituskäytäntö. Käytä `task-type-v2.schema.json`)-skeemaa ja `schema_version: 2.0.0`.
- `config/profiles/{id}.json`: yhden tehtävätyypin uudelleenkäytettävä profiili.
- `config/topics/{topic_id}.json`: aiheen tracking-asetukset, profiilit, aikaväli, lähdevalinta, ohje ja julkaisukohteet. Käytä `topic-v2.schema.json`)-skeemaa ja `schema_version: 2.0.0`.
- `config/maintenance-tasks/{id}.json`: ylläpitotehtävän tyyppi, scope, trigger, asetukset ja suorituskäytäntö.
- `config/production-tasks/{id}.json`: erillisen tuotantotehtävän asetukset, syötteet, julkaisukohteet ja käynnistystapa.
- `data/sources/registry.json`: yhteinen lähderekisteri.

## Määritysten vastuut

Aihe kertoo mitä seurataan. Tehtävätyyppi kertoo miten kyseisenlaista työtä käsitellään. Profiili antaa tehtävätyypille uudelleenkäytettävän näkökulman. Lähderekisteri on yhteinen, ja aihekohtainen lähdevalinta perii tai tarkentaa tehtävätyypin lähdevalintoja.

Kaikki kolme tehtäväluokkaa muodostavat saman V2-tehtäväpyynnön. Tehtäväluokkakohtaisia jonoja tai aktiivisen tehtävän polkuja ei ole.

## Validointi

Instanssin käynnistys ja jonotus validoivat:
1. instanssin perustiedot;
2. kaikki aihe-, tehtävätyyppi-, profiili-, lähde-, tuotanto- ja ylläpitomääritykset;
3. manuaalisten pyyntöjen skeemat;
4. aktiivisen V2-tehtäväpyynnön ja run-tietueen;
5. revisiosidonnaisten viittausten ja triggerien eheyden.

V2-only-migraation eteneminen on kuvattu [pääissuessa #345](https://github.com/mikknikk/aiheseurain/issues/345).
