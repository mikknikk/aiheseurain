# Aiheseuraimen promptit

Promptien ylläpito on tarkoituksella yksinkertainen:

- `startup/aiheseurain-chatgpt-producer-startup.txt` on kaikille instansseille yhteinen käynnistinmalli, joka kopioidaan ajoitettuun ChatGPT-tehtävään kerran. Kopioitaessa siihen asetetaan vain kyseisen instanssin `INSTANCE_REPOSITORY=OWNER/REPOSITORY`-arvo.
- `startup/aiheseurain-chatgpt-producer-startup/current.txt` sisältää käynnistimen ajantasaiset toimintaohjeet.
- `producer/current.txt` on raportintuottajan ainoa yleisprompti.

## Ylläpito

Muokkaa promptia suoraan sen `current.txt`-tiedostossa. Älä luo promptiversioita, versionumerorekisteriä tai tehtäväkohtaisia promptiviitteitä. Uusi ajo lukee aina nykyisen sisällön ohjelmistorepositorion `main`-haarasta.

Tehtäväpyyntöön ei tallenneta promptin versionumeroa, tiedostopolkua, Git-revisiota eikä tiivistettä. Tehtävän oma muuttumaton snapshot ja sen ohjeviitteet säilyvät erillisinä: `run.task_request.revision` yksilöi tehtäväpyynnön, ja tehtävän `instructions`-viitteet yksilöivät tehtäväkohtaiset ohjeet.

Yleispromptin sisältömuutokset eivät edellytä rekisterin, tehtävämääritysten tai tehtäväpyyntöjen päivittämistä. Gitin commit-historia säilyttää muutokset ja mahdollistaa palauttamisen. Ohjelmistorepo ei sisällä instanssirepon nimeä eikä etsi instansseja. Ainoa instanssikohtainen asetus on ajoitetun tehtävän omassa käynnistyspromptissa oleva `INSTANCE_REPOSITORY`; se asetetaan erikseen kullekin instanssille. Promptin käyttöönotto ajoitettuun tehtävään on edelleen erillinen käyttäjän hyväksymä toimi.

## Rajat

Prompti ei saa muuttaa ajoitetun tehtävän aikataulua, aikavyöhykettä, muita asetuksia tai kohdekeskustelua. Se ei myöskään saa muuttaa aktiivista tehtävää tai run-tietuetta. Tuottaja tekee vain tehtävän mukaisen työn ja atomisen toimituksen inbox-haaraan.
