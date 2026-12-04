# Tehtäväpyyntö

**Aktiivinen sopimus:** 2.0.0  
**Skeema:** [task-request-v2.schema.json](../schemas/task/task-request-v2.schema.json)

Tehtäväpyyntö on yksi muuttumattomiin ohjelmisto- ja instanssirevisioihin sidottu JSON-tietue, joka kuvaa yhden suorituksen raportintuottajalle. Aiheseurain käyttää samaa sopimusta kaikissa tehtäväluokissa: `tracking`, `production` ja `maintenance`.

## Yhteiset kentät

Jokainen tehtäväpyyntö sisältää sopimusversion, tehtäväluokan, run-tunnisteen, ohjelmisto- ja instanssirevision, luonti- ja määräajan, revisiosidonnaiset syöte- ja ohjeviitteet, ratkaistun asetuskokonaisuuden sekä triggerin.

Tuottaja käsittelee tehtäväpyyntöä sellaisenaan. Se ei valitse aihetta, yhdistä asetuksia tai muuta tehtävän laajuutta.

## Tehtäväluokat

- **tracking:** sisältää `tracking_id`-, `topic_id`- ja `task_type`-tunnisteet, profiiliviitteet ja raportointijakson `period`. `period.to: null` tarkoittaa avointa jaksoa nykyhetkeen asti.
- **production:** sisältää tuotantotehtävän tunnisteen ja tehtävätyypin. Aihe, profiilit ja raportointijakso ovat valinnaisia, jos tehtävä ei niitä tarvitse.
- **maintenance:** sisältää ylläpitotehtävän ja ylläpitotyypin tunnisteet sekä rajatun scopensa.

Tehtäväluokka muuttaa vain luokkakohtaista sisältöä; jonotus, run-tietue, tapahtumat, vastaanotto, arkistointi ja julkaisu ovat yhteisiä.

## Seurantajakson rajat

Tracking-tehtävän pyynnössä avoin `period.to: null` säilyy null-arvona. Tuottaja merkitsee toimituksen `class_result.period.to`-kenttään konkreettisen aikaleiman, joka ilmaisee raportin todellisen tiedonkeruun päättymishetken. Toimitussopimus 2.3.0 edellyttää tätä arvoa.

Seuraavan saman seurannan tehtävän `period.from` on edellisen hyväksytyn toimituksen `class_result.period.to`. Ajon `issued_at`- tai `completed_at`-aikaa ei käytetä raportointijakson rajana.

## Tallennus ja elinkaari

- Aktiivinen tehtävä: `data/producer/tehtava.json`.
- Jonottavat ehdokkaat: `data/producer/tehtavajono/{candidate}.json`.
- Run ja tapahtumat: `data/producer/runs/{run_id}/run.json` ja `events.jsonl`.
- Terminaalitilaan päätynyt tehtävä arkistoidaan `arkisto`-haaran `tasks/{run_id}/task.json`-polkuun yhdessä runin, tapahtumien ja toimitusten kanssa.

Aktiivinen tehtävä on aina yksi vakioniminen tiedosto. Tehtävä vapautetaan vasta, kun terminaaliarkistointi on varmennettu.

## Revisiot

`instance_revision` yksilöi tehtävän käyttämät instanssimääritykset ja ohjeet. Jokainen instanssirepositorion syöte- ja ohjeviite sisältää tämän revision. `software_revision` tallennetaan jäljitettävyyttä varten; yhteinen ohjelmistokoodi, skeemat ja promptit luetaan ohjelmistorepon nykyisestä `main`-haarasta.

Tehtäväpyyntö on muodostamisen jälkeen itsenäinen ja muuttumaton suorituspyyntö. Sen `instance_revision`, `inputs`, `instructions` ja `resolved_config` kuvaavat tehtävän alkuperäisen lähtötilan. Myöhemmät muutokset instanssin nykyiseen `main`-haaraan eivät muuta tai mitätöi jo muodostettua tehtävää. Vastaanottaja ja jonotus validoivat aktiivisen tehtävän sen alkuperäisen instanssirevision sisällöstä muodostettua snapshotia vasten; nykyiset määritykset validoidaan seuraavaa tehtävää varten vasta aktiivisen tehtävän päätyttyä.

## Triggerit

Triggerin tila voi olla `scheduled`, `manual` tai `event`. Trigger sisältää tehtävän muodostamisen syyn ja ajastetun tai tapahtumaperusteisen lähteen. Triggeriä ei voi vaihtaa tehtäväluokan tai tehtävän käynnistyksen yhteydessä.

V2-only-migraation tavoitetila ja hyväksymiskriteerit on kuvattu dokumentissa [V2-only-migraatio](v2-only-migraatio.md).
