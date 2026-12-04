> **Nykyinen yksinkertaistettu toimintamalli (4.12.2026):** Aiheseuraimessa on yksi raportintuottaja. ChatGPT:n ajoitettuun tehtävään kopioidaan pysyvä käynnistysprompti, joka hakee jokaisella ajolla tämän repositorion `main`-haarasta ajantasaisen käynnistysohjekäsikirjan. Ohjeiden muuttuminen ei edellytä ajoitetun tehtävän promptin muuttamista. Tuottaja lukee aktiivisen tehtävän, tarkistaa inboxista run_id:n duplikaatit ja toimittaa tuloksen atomisesti inbox-haaraan. Se ei varaa tehtävää eikä odota vastaanottoa, arkistointia tai julkaisua.

# Promptien versionhallinta

Tämä hakemisto on Aiheseuraimen käynnistys- ja tuottajapromptien kanoninen, muuttumattomien versioiden säilytyspaikka. `registry.json` on promptien yhteinen rekisteri. Hakemistorakenne määrittelee tulevien promptitiedostojen sijainnit; promptitekstejä ei pidä olettaa olemassa oleviksi ennen kuin ne on lisätty rekisteriin ja hakemistoon.

## Hakemistorakenne

```text
prompts/
  README.md
  registry.json
  startup/
    aiheseurain-chatgpt-producer-startup.txt  # pysyvä käynnistin
    aiheseurain-chatgpt-producer-startup/
      current.txt                           # ajantasaiset, muuttuvat käynnistysohjeet
      v1.2.0.txt                            # vanha versiohistoria
  producer/
    <prompt_id>/
      v2.0.0.txt
      v2.0.1.txt
      ...
```

Promptien tyypit ovat:

- **`startup` – käynnistys:** ChatGPT:n ajoitettuun tehtävään kerran kopioitava pysyvä käynnistin sekä repositoriossa ylläpidettävä ajantasainen käynnistysohjekäsikirja. Käynnistin hakee käsikirjan joka ajolla; käsikirjaa voidaan päivittää ilman ajoitetun tehtävän muuttamista.
- **`producer` – tuottajaprompti:** yhteinen, tehtävästä toiseen sovellettava toimintakehote. Ensimmäinen tällainen on A14:n mukainen raportintuottajan perusprompti.

Jokaisella promptilla on pysyvä `prompt_id`, joka ei riipu sen nimestä tai versiosta. `prompt_id` on eri asia kuin yksittäisen ajastetun tehtävän `task_id` tai seurattavan yhdistelmän `tracking_id`.

Yleiskäyttöisen v2-tuottajapromptin versiot on tallennettu hakemistoon `producer/aiheseurain-general-producer/`. Kanoninen versio on 2.1.2. Se käyttää aktiivisen tehtävän manifestin täsmällisiä repository-, branch-, path- ja revision-viitteitä, tarkistaa inboxista saman `run_id`:n duplikaatin ja toimittaa paketin atomisena commitina `inbox`-haaraan. Se ei käytä tuottajan claim-, lease-, heartbeat- tai handoff-mekanismeja. Aiemmat promptiversiot säilyvät muuttumattomina.

## Tekstitiedostojen säännöt

- Jokainen varsinainen, muuttumaton tuottajapromptiversio tallennetaan omaan UTF-8 `.txt`-tiedostoonsa. Pysyvä käynnistin on yksi erillinen tiedosto. Sen `current.txt`-toimintakäsikirja on tarkoituksella päivitettävä tiedosto, ei muuttumaton promptiversio.
- Muuttumaton promptiversiotiedosto sisältää vain sellaisenaan käytettävän promptitekstin. Älä lisää siihen Markdown-otsikoita, selityksiä, metatietoja tai versionhallinnan kommentteja.
- Julkaistu versiotiedosto on muuttumaton. Uusi versio luodaan aina uutena tiedostona; aiempaa versiota ei ylikirjoiteta eikä versionumeroa käytetä uudelleen.
- Pysyvä käynnistin ei sisällä toimintamallin yksityiskohtia eikä versionumeroa. Se hakee aina `current.txt`-tiedoston; tämän tiedoston Git-revisio yksilöi kullakin ajolla käytetyt ohjeet.
- Käynnistysprompti viittaa automaatioiden hallinnan suojausperiaatteisiin ja kieltää ajastuksen, tehtävän asetusten tai kohdekeskustelun muuttamisen ilman käyttäjän nimenomaista valtuutusta.
- Tuottajaprompti ei sisällä käynnistysmekanismin ohjeita. Se haetaan tehtäväpyynnön ilmoittamasta muuttumattomasta `software_revision`-revisiosta.

## Yhteinen rekisteri

`registry.json` on promptien metatietojen kanoninen rekisteri. Tuottajapromptin `canonical_version` on semanttinen versio. Käynnistyspromptin `canonical_version` on arvo `stable-bootstrap`, koska pysyvää käynnistintä ei versioida ohjekäsikirjan jokaisen muutoksen yhteydessä. Jokaisessa tietueessa ylläpidetään vähintään:

- `prompt_id`: pysyvä promptitunniste;
- `prompt_type`: `startup` tai `producer`;
- `name`: ihmiselle ymmärrettävä nimi;
- `canonical_version`: uusin GitHubissa oleva versio;
- `purpose`: promptin tarkoitus;
- `compatibility`: yhteensopivuustiedot, kuten vaadittu tehtäväpyyntö- tai ohjeversio;
- `status`: promptin elinkaaren tila;
- `notes`: tarvittaessa lyhyt huomio.

Käynnistyspromptin tietueessa ylläpidetään lisäksi:

- `deployed_version`: ChatGPT:n tehtäväasetuksiin kopioitu ja tekstiltään täsmäytetty versio tai `null`;
- `deployment_verified_at`: täsmäytyksen ajankohta tai `null`;
- käyttöönoton tila, joka erottaa luonnoksen, käyttöönottoa odottavan, aktiivisen ja estetyn promptin.

Tuottajapromptin käyttöä ei vahvisteta kopioimalla sitä ajastettuun tehtävään. Sen täsmällinen versio määräytyy tehtävän `software_revision`-arvon sekä tehtäväpyynnön ohjeviittauksen perusteella. Rekisteri kertoo kanonisen version; käytössä olevan ohjelmistorevision tiedosto säilyy muuttumattomana Git-historiassa.

Älä lisää rekisteriin vanhan järjestelmän tehtäviä automaattisesti. Älä keksi tunnisteita tai väitä käynnistyspromptin käyttöönottoa vahvistetuksi ilman tekstin tarkistamista.

## Semanttinen versionumerointi

Käytä muotoa `MAJOR.MINOR.PATCH`:

- **PATCH:** kirjoitusvirheen tai rajatun epäselvyyden korjaus, joka ei muuta toimintaa olennaisesti.
- **MINOR:** yhteensopiva lisäys tai tarkennus, joka ei muuta promptin perusroolia.
- **MAJOR:** yhteensopimaton muutos tai olennainen muutos promptin vastuisiin, suoritusprosessiin tai tulosvaatimuksiin.

## Päivitys ja käyttöönotto

1. Pysyvää käynnistintä ei päivitetä, kun toimintamalli tai tehtävänhakuohje muuttuu.
2. Päivitä tällöin vain `current.txt)-toimintakäsikirja ohjelmistorepositorion `main`-haarassa ja tarkista sen sisältö sekä polku.
3. Tuottajapromptin muutos tehdään uutena versiona ja rekisteröidään normaalisti. Tehtäväpyynnöt käyttävät niihin sidottua täsmällistä tuottajapromptiversiota.
4. Pysyvän käynnistimen kopioiminen ChatGPT:n ajoitettuun tehtävään edellyttää käyttäjän erillistä hyväksyntää. Pelkkä tiedostojen tai dokumentaation päivityspyyntö ei ole lupa luoda tai muuttaa ajoitettua tehtävää.
5. Ajoitetun tehtävän asetuksia, aikataulua, aikavyöhykettä tai kohdekeskustelua ei muuteta käynnistimen käyttöönoton yhteydessä.

Tuottajapromptin käyttö sidotaan `software_revision`-arvoon. Uusi GitHub-versio ei muuta jo käynnissä olevan tai aiemmin muodostetun tehtäväpyynnön käyttämää revisiota.

## Ajon alun tarkistus

Ajo alkaa hakemalla pysyvän käynnistimen osoittama `current.txt` ohjelmistorepon `main`-haarasta. Käynnistin ei tarkista itseään rekisteristä eikä pysähdy siksi, että toimintakäsikirjaa on päivitetty. Käytetty käsikirja yksilöidään ajon alussa luetulla Git-revisiolla.

Varsinainen tuottajaprompti luetaan tehtäväpyynnön ilmoittamasta muuttumattomasta ohjelmistorevisiosta. Tuottaja ei korvaa tehtäväpyynnön ilmoittamaa tuottajapromptia uusimmalla versiolla.

## Palautus aiempaan versioon

Käynnistysohjeiden palautus tehdään palauttamalla `current.txt)-tiedoston aiempi sisältö uudella commitilla. Pysyvä käynnistin säilyy ennallaan. Tuottajapromptin palautus tehdään valitsemalla tehtäväpyynnön yhteensopiva, hyväksytty ohjelmistorevisio; vanhoja promptitiedostoja ei muuteta.

- **1.12.0 – 4.12.2026:** lisättiin yleisprompti 2.1.1 ja käynnistysprompti 1.2.0. Molemmat käyttävät uusia operatiivisia haaranimiä `inbox` ja `arkisto`. Korjattiin yleispromptin tuottajaversion ristiriita sekä HTML-elementtien kirjoitusasut versiossa 2.1.1.

## Muutoshistoria

- **1.13.0 – 4.12.2026:** erotettiin pysyvä ChatGPT-käynnistin muuttuvasta käynnistysohjekäsikirjasta. Ajoitettuun tehtävään kopioitava käynnistin hakee aina `current.txt`-tiedoston, joten toimintamallin muutokset eivät vaadi ajastetun tehtävän promptin päivittämistä. Yleisprompti 2.1.2 täsmentää muuttumattoman tehtäväsnapshotin revision ja muuttuvan run-tietueen SHA-256-viitteen eron.


- **1.10.0 – 4.12.2026:** päivitettiin kanoniset promptiversiot yleispromptiin 2.0.9 ja startup-promptiin 1.2.0. Yhden tuottajan mallissa tuottaja lukee manifestin täsmälliset viitteet, tarkistaa inbox-duplikaatin, toimittaa atomisesti ja lopettaa odottamatta vastaanottotyönkulkua. Claim-/lease-/heartbeat-/handoff-toteutukset ja niitä koskevat testit poistettiin.

- **1.9.0 – 3.12.2026:** startup-prompti päivitettiin versioon 1.0.2. Se käyttää yleiskäyttöisen promptin 2.0.7 atomista inbox-handoffia, odottaa handoff-vastausta ja käyttää complete-operaatiota vain epäonnistuneen tuottajan sulkemiseen. Versio 1.0.1 säilytettiin muuttumattomana.

- **1.8.0 – 3.12.2026:** yleiskäyttöinen tuottajaprompti päivitettiin versioon 2.0.7, jossa inbox-toimitus tehdään yhtenä CAS-suojattuna Git Data API -commitina ja sen jälkeen main-haaraan luodaan varmennettu handoff-pyyntö. Aiempi 2.0.6 säilytettiin muuttumattomana.
- **1.7.0 – 3.12.2026:** yleiskäyttöisen tuottajapromptin kanoninen versio päivitettiin 2.0.6:een main-haaran tehtäväsnapshotin ja `producer_prompt`-viitteen mukaiseksi. Startup-prompti päivitettiin versioon 1.0.1 ja siihen lisättiin claim-pyyntöjen sekä heartbeatien push-triggeröity käsittely. Claim-työnkulun instance-malli lisättiin; prompti pysyy planned-tilassa.
- **1.6.0 – 3.12.2026:** lisättiin tuottajaprompti 2.0.5 ja toimitusskeema 2.2.0. Julkaisupyynnön `publication_id` johdetaan julkaisun nimestä pysyväksi slugiksi; sama tutkimus jatkuu samalla tunnisteella myöhemmissä ajoissa.


- **1.5.0 – 3.12.2026:** lisättiin tuottajaprompti 2.0.4, joka vaatii aiheeseen liittyvissä tuotantotoimituksissa kanonisen `topic_id`-tunnisteen ja toimitusskeeman 2.1.1. Versio 2.0.3 säilytettiin muuttumattomana.

- **1.4.0 – 3.12.2026:** lisättiin yleiskäyttöisen tuottajapromptin v2.0.3, joka vaatii HTML-julkaisukohteisiin HTML-fragmentin eikä kokonaista dokumenttia. Rekisterin kanoninen versio päivitettiin. Muutos ei muuta jo muodostettujen tehtäväpyyntöjen muuttumattomia prompti- tai ohjelmistorevisioita.

- **1.3.0 – 2.12.2026:** lisättiin yleiskäyttöisen tuottajapromptin v2.0.1-versio. Täsmennettiin run-tietueen haku `arkisto`-haarasta, tehtäväpyynnön muuttumaton run-kohtainen polku sekä tehtävätiedoston commit-revision ja instanssimääritysten lähderevision ero. Promptia ei ole otettu käyttöön aktiivisessa tehtävässä.

- **1.2.0 – 2026-12-02:** lisättiin ensimmäinen yleiskäyttöinen v2-tuottajaprompti ja rekisteröitiin sen tehtäväpyyntö-, toimitus- ja run-yhteensopivuus. Promptin tallentaminen ei ota sitä käyttöön.
- **1.1.0 – 2026-11-30:** yhdistetty käynnistys- ja tuottajapromptien versionhallinta yhteiseen rekisteriin. Säilytetty vanhan mallin `.txt`-tiedostomuoto, muuttumattomat versiot, semanttinen versionumerointi ja käyttöönoton tekstintäsmäytys. Erotettu käynnistyspromptien ChatGPT-käyttöönotto tuottajapromptien ohjelmistorevisioon sidotusta käytöstä.
- **1.0.0 – 2026-11-20:** palautettu ajastettujen käynnistyskehotteiden tehtäväkohtainen versionhallinta ja määritelty tiedostorakenne, rekisteri, semanttinen versionumerointi, käyttöönoton vahvistus sekä ajon alun tarkistus.


## ChatGPT-tuottajan käynnistys

- Pysyvä, ajoitettuun tehtävään kopioitava käynnistin on `startup/aiheseurain-chatgpt-producer-startup.txt`.
- Käynnistin hakee jokaisella ajolla ohjelmistorepon `main)-haarasta tiedoston `startup/aiheseurain-chatgpt-producer-startup/current.txt` ja noudattaa sen ajantasaisia ohjeita.
- `current.txt` voi muuttua ilman, että ajoitetun tehtävän promptia tarvitsee päivittää.
- Käynnistimen kopioiminen ChatGPT:n ajoitettuun tehtävään ja itse ajoitetun tehtävän luominen edellyttävät käyttäjän erillistä hyväksyntää. Ajoitettua tehtävää ei ole luotu.
- Yleiskäyttöisen tuottajapromptin kanoninen versio on 2.1.2. Tehtäväkohtainen käyttö sidotaan tehtäväpyynnön ilmoittamaan muuttumattomaan ohjelmistorevisioon.
