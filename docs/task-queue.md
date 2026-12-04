# Tehtäväjono

**Tila:** V2-only-toimintamalli. Kaikki tehtäväluokat käyttävät samaa jonoa ja aktiivisen tehtävän polkua.

## Tehtäväluokat ja ehdokkaat

Jono käsittelee `tracking`-, `production`- ja `maintenance`)-ehdokkaita. Ehdokkaat validoidaan niiden V2-määrityksiä ja triggeriä vasten ennen valintaa. Valintapolitiikka huomioi kelpoisuuden, erääntymisen, tehtäväluokkien reiluuden ja jo kulutetut triggerit.

- Tracking-ehdokas muodostetaan aiheen `interval`)- ja `initial_due_at`)-määrityksistä.
- Production-ehdokas voi tulla manuaalisesta pyynnöstä tai pysyvästä tuotantotehtävän ajastuksesta/tapahtumasta.
- Maintenance-ehdokas voi tulla manuaalisesta pyynnöstä, ajastuksesta tai lähdeajon tapahtumasta.

Aktiivinen tehtävä voi olla vain yksi kerrallaan.

## Kanoniset polut

- Aktiivinen tehtäväpyyntö: `data/producer/tehtava.json`.
- Jonoehdokkaat: `data/producer/tehtavajono/{candidate_sha256}.json`.
- Run: `data/producer/runs/{run_id}/run.json`.
- Append-only-tapahtumat: `data/producer/runs/{run_id}/events.jsonl`.
- Väliaikainen CAS-valmistelu: `data/producer/.queue-staging/{run_id}.json`.
- Terminaaliarkistoinnin kuitti: `data/producer/archive-receipts/{run_id}.json`.
- Arkistohaara sisältää terminaalitilaan päätyneet runit, tapahtumat, tehtäväsnapshotit ja toimitukset.

V1:n `data/tehtava.json)- tai `runs/)-polkua ei käytetä aktiivisena lähteenä.

## Tehtävän muodostaminen

Kaikki tehtäväluokat muodostavat tehtäväpyynnön 2.0.0 ja run-tietueen 2.0.0. Tehtäväluokan mukainen sisältö tallennetaan `task_ref`)- ja tehtäväpyyntöön kuuluviin luokkakohtaisiin kenttiin. Trigger tallennetaan samaan muotoon tehtäväpyyntöön ja run-tietueeseen.

Tracking-jakson `period.from`) on aiheen aloitusraja ensimmäisessä raportissa ja edellisen hyväksytyn raportin toimituksen toteutunut `class_result.period.to`) myöhemmissä raporteissa. Tehtäväpyynnön avoin `period.to: null`) ratkaistaan toimituksessa konkreettiseksi päättymishetkeksi. Ajon `issued_at`)- tai `completed_at`)-aikaa ei käytetä jakson rajana.

## Kirjoitus ja vapautus

Tehtävän muodostus käyttää kaksivaiheista CAS-kirjoitusta:
1. kirjoittaa aktiivisen tehtäväpyynnön ja väliaikaisen staging-tietueen;
2. viimeistelee runin ja aloitustapahtumat tehtävän commit-revision perusteella.

Aktiivinen tehtävä vapautetaan vasta, kun vastaanotto, julkaisu ja terminaaliarkistointi ovat päättyneet ja arkistoinnin tarkka sisältö on varmennettu. Keskeneräinen tai terminaaliarkistointia odottava ajo estää uuden tehtävän muodostamisen.

## Historia

Jonon historia luetaan V2:n aktiivisista run-tietueista ja arkistohaaran V2-runeista. Vanha arkistoitu aineisto säilyy muuttumattomana, mutta sitä ei lueta aktiivisen jonon lähteeksi eikä V1-yhteensopivuuskerrosta ylläpidetä.

## Aktiivisen tehtävän muuttumaton käsittely

Aktiivinen tehtävä käsitellään aina sen muodostamishetken `instance_revision`-snapshotin perusteella. Jonotus palauttaa tämän revision Git-sisällön ja validoi tehtävän, run-tietueen sekä tehtävän viittaamat määritykset ja ohjeet kyseisessä snapshotissa. Tehtävän muodostamisen jälkeen tehdyt muutokset nykyiseen `main`-haaraan eivät mitätöi aktiivista tehtävää: tämä koskee dokumentaatiota, aihe- ja profiilimäärityksiä, lähderekisteriä, triggeripyyntöjä sekä muita tiedostoja.

Aktiivisen tehtävän käsittelyssä ei verrata nykyistä HEADia tehtävän luontirevisioon eikä hylätä tehtävää myöhempien muutosten perusteella. Tehtävän sisäinen snapshot ja sen viittaukset validoidaan edelleen, ja tapahtumatriggerin lähdetapahtuman olemassaolo tarkistetaan. Nykyisen instanssin määritykset ja jonoehdokkaat validoidaan seuraavan tehtävän muodostamisen yhteydessä vasta, kun aktiivista tehtävää ei enää ole. Näin muutokset vaikuttavat seuraaviin tehtäviin, eivät jo muodostettuun tehtävään.
