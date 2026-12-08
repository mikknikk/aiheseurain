# Aiheseurain

Aiheseuraimella seurataan aiheita ja julkaistaan niistä ulkoisen raportintuottajan tuottamia raportteja.

## Prosessi

1. Määritetään mitä aiheita halutaan seurata ja millä tavalla.
2. Aiheseuran muodostaa avoimen tehtäväpyynnön tiettyyn tiedostoon.
3. Raportintuottaja lukee seuraavan tehtävän ja siihen liittyvät ohjeet.
4. Raportintuottaja toimittaa valmiin raportin metatietoineen inboxiin.
5. Aiheseurain käsittelee valmiin toimituksen, tekee mahdolliset rekisterimuutokset ja julkaisut sekä siirtää toimituksen inboxista arkistoon.
6. Kun tehtävä on käsitelty, Aiheseurain siirtää tehtävän tehtäväjonon perälle, valitsee jonon ensimmäisen tehtävän seuraavaksi tehtäväksi ja jää odottamaan seuraavaa raporttia.

## Rakenne

Aiheseuraimen repositoriot
- `aiheseurain-inbox`: raportintuottaja toimittaa tänne valmiit raportit
- `aiheseurain-archive`: raportit arkistoidaan tänne käsittelyn jälkeen
- `aiheseurain-publications`: raporteista kootut RSS-syötteet
- `aiheseurain`: sisältää kaiken muun

Avoin tehtävä on aiheseurain-repositorion tiedostossa `/tasks/current-task.json`.
Se sisältää `task_id`:n, `topic_id`:n ja `task_type_id`:n.
Aiheseurain-inboxissa on `/<task_id>/item.xml`, joka sisältää RSS-itemin sisällön.
Syöte on aiheseurain-publicationsissa tiedostossa `/feeds/<topic_id>/<task_type_id>.xml`.

GitHub Actions workflow aktivoituu, kun `aiheseurain-inbox`in kansioon `/<task_id>` tallennetaan tiedosto `task-completed`:
1. Kopioidaan `aiheseurain-inbox`issa oleva RSS item oikeaan syötteeseen uudeksi itemiksi.
2. Kopioidaan `aiheseurain-inbox`ista kansio `<task_id>` `aiheseurain-archive`en.
3. Poistetaan kansio `<task_id>` `aiheseurain-inbox`ista.
