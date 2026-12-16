# Aiheseurain

Aiheseurain seuraa määriteltyjä aiheita ja julkaisee niistä ulkoisen raportintuottajan tuottamia raportteja.

## Repositoriot

Aiheseurain-järjestelmä koostuu neljästä repositoriosta:

- **Aiheseurain-repositorio** (`mikknikk/aiheseurain`): tehtäväjono, tehtäväasetukset, aiheet, tehtävätyypit, profiilit, ohjeet ja järjestelmän käsittelyskriptit.
- **Inbox-repositorio** (`mikknikk/aiheseurain-inbox`): raportintuottajan keskeneräiset ja valmiit toimitukset.
- **Arkistorepositorio** (`mikknikk/aiheseurain-archive`): käsitellyt toimitukset sekä raportintuottajan käyttämät tehtävätilannekuvat.
- **Julkaisurepositorio** (`mikknikk/aiheseurain-publications`): julkaistut RSS-syötteet.

Näitä nimiä käytetään dokumentaatiossa johdonmukaisesti. GitHub-yhteyksien nimet, kuten `aiheseurain` ja `aiheseurain-raportintuottaja`, tarkoittavat GitHub-yhteyksiä, eivät repositorioita.

## Prosessi

1. Aiheseurain-repositoriossa määritetään seurattavat aiheet ja tehtävät.
2. Tehtäväkierto muodostaa avoimen tehtäväpyynnön Aiheseurain-repositorioon.
3. Raportintuottaja lukee tehtävän tilannekuvan Inbox-repositoriosta ja siihen liittyvät ohjeet Aiheseurain-repositoriosta.
4. Raportintuottaja toimittaa valmiin raportin metatietoineen Inbox-repositorioon.
5. Vastaanottava automaatio käsittelee toimituksen, tekee mahdolliset rekisterimuutokset ja julkaisut sekä siirtää toimituksen Inbox-repositoriosta Arkistorepositorioon.
6. Kun tehtävä on käsitelty, Aiheseurain-repositorion tehtäväkierto siirtää tehtävän tehtäväjonon perälle, valitsee jonon ensimmäisen tehtävän seuraavaksi tehtäväksi ja odottaa seuraavaa raporttia.

## Tehtävätilannekuvat

Avoimen tehtävän alkuperäinen lähdetiedosto on Aiheseurain-repositorion `/tasks/current-task.json`. Valmistumishistoria on `/tasks/completed-tasks.json`.

Tehtäväkierron workflow kopioi molemmat tiedostot aina tehtävätilan päivittyessä Inbox-repositorion juureen samoilla tiedostonimillä:

- `/current-task.json`
- `/completed-tasks.json`

Raportintuottaja lukee nämä tilatiedostot Inbox-repositoriosta. Se ei hae niitä Aiheseurain- tai Arkistorepositoriosta.

## Toimitus ja julkaiseminen

Inbox-repositoriossa toimituksen `/<task_id>/item.xml` sisältää RSS-itemin sisällön. Julkaistu syöte sijaitsee Julkaisurepositoriossa tiedostossa `/feeds/<topic_id>/<task_type_id>.xml`.

Inbox-repositorio käynnistää GitHub Actions -työnkulun, kun toimituskansioon `/<task_id>` tallennetaan tiedosto `task-completed`:

1. RSS-item lisätään Julkaisurepositorion oikeaan syötetiedostoon.
2. Toimituskansio `<task_id>` siirretään Inbox-repositoriosta Arkistorepositorioon.
3. Toimituskansio poistetaan Inbox-repositoriosta.
