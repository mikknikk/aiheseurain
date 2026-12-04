# Tuottajapromptin suunnittelun yhteenveto

**Päiväys:** 4.12.2026  
**Tila:** nykyinen toimintamalli; yksityiskohtaiset aiemmat promptirekisteri- ja versiointisuunnitelmat on korvattu tällä yksinkertaistetulla mallilla.

## Nykyinen toteutus

Aiheseurain käyttää yhtä raportintuottajaa ja yhtä yleistä, versionhallittua tuottajapromptia: [prompts/producer/current.txt](../prompts/producer/current.txt). Pysyvä käynnistin lukee tämän tiedoston ohjelmistorepon `main`)-haarasta jokaisella ajolla. Erillistä promptirekisteriä, tehtäväkohtaista promptiversiokiinnitystä, claim-, lease-, heartbeat- tai handoff-mekanismia ei käytetä.

Tuottaja käsittelee kaikkia V2-tehtäväluokkia:
- `tracking`): lähteet, havainnot, raportointijakso ja mahdolliset julkaisut;
- `production`): tehtävätyypin mukaiset tutkimukset ja artefaktit;
- `maintenance`): rajatut analyysit, havainnot ja hyväksyntää odottavat ehdotukset.

Tehtäväpyyntö on 2.0.0, run-tietue 2.0.0 ja aktiivisen tuottajan toimitussopimus 2.3.0. Tuottaja kirjoittaa toimituksen vain instanssin inbox-haaraan. Se ei muuta tehtävää tai run-tietuetta eikä julkaise sisältöä suoraan.

## Seurantajakson päättyminen

Tracking-tehtävän pyynnössä `period.to: null`) tarkoittaa avointa jaksoa. Tuottaja kirjaa toimituksen `class_result.period.to`)-kenttään konkreettisen aikaleiman, joka ilmaisee kyseisen raportin todellisen tiedonkeruun päättymishetken. Seuraavan saman seurannan tehtävän alku johdetaan tästä hyväksytystä toimitusarvosta.

## Käynnistys ja käyttöönotto

Käynnistysohje on [prompts/startup/aiheseurain-chatgpt-producer-startup/current.txt](../prompts/startup/aiheseurain-chatgpt-producer-startup/current.txt). Käynnistimen instanssiasetus on `INSTANCE_REPOSITORY=mikknikk/aiheseuranta`.

V2-only-käyttöönotto ja ensimmäinen todellinen Muumi-seurannan pilotti toteutetaan issueessa [#342](https://github.com/mikknikk/aiheseurain/issues/342). Käyttöönotto alkaa vasta, kun tracking- ja maintenance-tehtävien muodostus, instanssin määritykset ja V2-only-validointi on varmennettu.
