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

Yleiskäyttöisen v2-tuottajapromptin versiot 2.0.0–2.0.9 on tallennettu hakemistoon `producer/aiheseurain-general-producer/`. Kanoninen versio on 2.0.9. Se käyttää aktiivisen tehtävän manifestin täsmällisiä repository-, branch-, path- ja revision-viitteitä, tarkistaa inboxista saman `run_id`:n duplikaatin ja toimittaa paketin atomisena commitina `inbox`-haaraan. Se ei käytä tuottajan claim-, lease-, heartbeat- tai handoff-mekanismeja. Aiemmat promptiversiot säilyvät muuttumattomina.

## Tekstitiedostojen säännöt

- Jokainen versio tallennetaan omaan UTF-8 `.txt`-tiedostoonsa.
- Tiedosto sisältää vain sellaisenaan käytettävän promptitekstin. Älä lisää Markdown-otsikoita, selityksiä, metatietoja tai versionhallinnan kommentteja.
- Julkaistu versiotiedosto on muuttumaton. Uusi versio luodaan aina uutena tiedostona; aiempaa versiota ei ylikirjoiteta eikä versionumeroa käytetä uudelleen.
- Pysyvä käynnistin ei sisällä toimintamallin yksityiskohtia eikä versionumeroa. Se hakee aina `current.txt`-tiedoston; tämän tiedoston Git-revisio yksilöi kullakin ajolla käytetyt ohjeet.
- Käynnistysprompti viittaa automaatioiden hallinnan suojausperiaatteisiin ja kieltää ajastuksen, tehtävän asetusten tai kohdekeskustelun muuttamisen ilman käyttäjän nimenomaista valtuutusta.
- Tuottajaprompti ei sisällä käynnistysmekanismin ohjeita. Se haetaan tehtäväpyynnön ilmoittamasta muuttumattomasta `software_revision`-revisiosta.

## Yhteinen rekisteri

`registry.json` on molempien promptityyppien metatietojen kanoninen rekisteri. Jokaisessa tietueessa ylläpidetään vähintään:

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

1. Tarkista promptin tunniste, tyyppi, nykyinen kanoninen versio ja yhteensopivuustiedot.
2. Luo uusi `.txt`-versiotiedosto muuttamatta aiempaa versiota.
3. Päivitä `registry.json` kanonisen version ja tilan osalta.
4. Tarkista promptitekstin sisältö, ohjeviittaukset ja yhteensopivuus.
5. Käynnistyspromptin ChatGPT-käyttöönottoon pyydä käyttäjältä erillinen lupa. Pelkkä GitHub-dokumentaation tai promptitiedoston päivityspyyntö ei ole lupa muuttaa ajastettua tehtävää.
6. Käyttäjän luvalla kopioi uusi käynnistysprompti tehtävän asetuksiin muuttamatta ajastusta, aikavyöhykettä, muita asetuksia tai kohdekeskustelua.
7. Vertaa tehtävän asetuksiin tallennettua koko tekstiä kanoniseen tiedostoon.
8. Vasta onnistuneen täsmäytyksen jälkeen päivitä `deployed_version`, `deployment_verified_at` ja tila aktiiviseksi.
9. Jos asetuksia ei voida tarkistaa tai teksti ei täsmää, älä merkitse käyttöönottoa vahvistetuksi.

Tuottajapromptin käyttö sidotaan `software_revision`-arvoon. Uusi GitHub-versio ei muuta jo käynnissä olevan tai aiemmin muodostetun tehtäväpyynnön käyttämää revisiota.

## Ajon alun tarkistus

Ajo alkaa hakemalla pysyvän käynnistimen osoittama `current.txt` ohjelmistorepon `main`-haarasta. Käynnistin ei tarkista itseään rekisteristä eikä pysähdy siksi, että toimintakäsikirjaa on päivitetty. Käytetty käsikirja yksilöidään ajon alussa luetulla Git-revisiolla.

Varsinainen tuottajaprompti luetaan tehtäväpyynnön ilmoittamasta muuttumattomasta ohjelmistorevisiosta. Tuottaja ei korvaa tehtäväpyynnön ilmoittamaa tuottajapromptia uusimmalla versiolla.

## Palautus aiempaan versioon

Aiemman version palauttaminen tehdään uutena hallittuna version käyttöönottona. Vanhaa tiedostoa ei muuteta eikä historiaa poisteta. Käynnistyspromptien rekisterissä kanoninen ja käyttöönotossa vahvistettu versio pidetään erillisinä. Tuottajapromptin palautus tapahtuu valitsemalla hyväksytty ohjelmistorevisio, jossa kyseinen promptiversio on mukana.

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


## ChatGPT startup prompt

- `startup/aiheseurain-chatgpt-producer-startup/v1.2.0.txt` is the simplified startup prompt for the future ChatGPT Scheduled Task.
- Its registry status is `planned`; the user must separately approve creating or changing the scheduled task. The prompt does not use a reservation service or wait for Actions.
- The producer reads the active task and its exact referenced revisions, checks for an existing inbox delivery, performs the research and writes one atomic delivery commit. A push to `inbox` starts the receiver independently. The producer does not wait for the receiver.
- Claim/lease/heartbeat request schemas, scripts, tests, reusable workflow and instance template were removed because they served only multi-producer coordination, which is not needed with one producer.
