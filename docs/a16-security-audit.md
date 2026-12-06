# A16 – julkisen repositorion ja julkaisuartefaktien tietoturvatarkistus

**Tila:** pakollinen A16-portti on kytketty V2:n Pages-julkaisutyönkulkuun ja se on läpäissyt aidon hyväksytyn V2-julkaisun. Portti tarkistaa jokaisella julkaisukerralla kaikki instanssihaarat, julkisen Git-historian, määritykset, riippuvuudet ja lopulliset julkaisuartefaktit. Haarakohtainen allowlist päivitetään aina, kun instanssin pysyviä tiedostopolkuja lisätään tai muutetaan.

## 1. Tarkistuksen kohteet

A16 kattaa ohjelmistorepositorion `mikknikk/aiheseurain`, julkisen instanssirepositorion `mikknikk/aiheseuranta` sekä julkiseen `main`-haaraan ja GitHub Pagesiin siirtyvät artefaktit.

Instanssirepositorion historiatarkistus kattaa kaikki kolme haaraa:

- `main`
- `inbox`
- `arkisto`

Kaikkien haarojen on oltava mukana. Puuttuva tai ylimääräinen haara, allowlistin ulkopuolinen nykyinen polku tai tarkistamaton Git-objektityyppi estää läpäisyn.

## 2. Git-historia ja julkisten polkujen allowlist

`scripts/scan_public_repository.py` tarkistaa kaikkien kolmen haaran saavutettavan commit-historian ja blob-objektit. Haarakohtainen polkuallowlist on instanssikohtainen määritys, joten se luetaan instanssireposta eikä ohjelmistoreposta. Myös nykyisestä haaran kärjestä poistettu sisältö tarkistetaan, jos se on säilynyt historiassa. Nykyisten haarakärkien tiedostopolut tarkistetaan haarakohtaista allowlistiä vasten:

instanssirepositorion `config/security/instance-public-paths.json`

Arkistohaaran allowlist sisältää muuttumattomat toimituspaketit, tehtävä-/run-arkistot, karanteenin sekä #344:n erilliset `publication-intents/**`- ja `run-archives/**`-tietueet. Main-haaran `data/**` sisältää operatiivista V2-tilaa ja arkistointikuitteja; Pages-rakentaja julkaisee siitä riippumatta vain eksplisiittisesti varmennetut julkaisupolut.

Skannaus tunnistaa muun muassa salaisuuksia, JSON- ja JSONL-aineistojen yksityisiä kenttiä, tarkistussummalla validoitavia suomalaisia henkilötunnuksia, puhelinnumeroita, sähköpostiosoitteita ja yksityisverkon URL-osoitteita. Se estää myös symboliset linkit, alirepositorion viitteet, suoritettavat tiedostot, Git LFS -sisällöt sekä liian suuret tai binääriset tarkistamattomat tiedostot.

Rajattu yhteensopivuuspoikkeus koskee vain virheellistä JSON-syntaksia sisältävää toimitustiedostoa `quarantine/{delivery_id}/{revision}/delivery.json`, kun sama blob on myös arkistoitu kyseiseen quarantine-polkuun. Tällainen jo hylätty toimitus ei yksin estä julkaisua. Raakasisällön salaisuus- ja henkilötietoskannaus tehdään silti normaalisti, ja virheellinen JSON muissa poluissa estää tarkistuksen.

Kriittiset ja korkeat löydökset estävät tarkistuksen. Raportti sisältää löydöksen koodin, vakavuuden, polun ja blob-tunnisteen, ei löydetyn salaisuuden tai henkilötiedon arvoa. Skanneri ei korjaa aineistoa eikä kirjoita Git-historiaa uudelleen.

## 3. Riippuvuudet ja GitHub Actions

`scripts/check_security_configuration.py` tarkistaa molempien repositorioiden riippuvuusmanifestit ja GitHub Actions -työnkulut.

- Pythonin `requirements*.txt`-riippuvuuksien on oltava täsmällisesti versioituja.
- Tuntematon riippuvuusmanifestityyppi pysäyttää tarkistuksen.
- Kolmannen osapuolen Actions- ja reusable workflow -viittaukset on kiinnitettävä 40 merkin commit-SHA:han. Aiheseuraimen oman ohjelmistorepositorion instanssityönkulkujen kutsut saavat käyttää `@main`-viittausta, koska yhteisen ohjelmiston käyttömalli perustuu liikkuvaan `main`-haaraan. Poikkeus koskee vain ohjelmistorepon omia instanssityönkulkuja (`instance-start.yml` ja `*-instance.yml`); yksittäiset Actions-stepit ja ulkoiset reusable workflowt pysyvät SHA-kiinnitettyinä.
- Docker-toimintojen on oltava kiinnitetty SHA-256-digestiin.
- Jokaisella työnkululla on oltava eksplisiittinen oikeuskartta; laajat tai tuntemattomat oikeudet hylätään.
- `pip-audit` tarkistaa löydetyt Python-vaatimusmanifestit tunnettuja haavoittuvuuksia vasten.

Tarkistustyökalujen versiot ovat ohjelmistorepositorion `requirements-security.txt`-tiedostossa.

## 4. Julkaisuketjuun kytketty A16-portti

Pakollinen portti on toteutettu ohjelmistorepositorion uudelleenkäytettävässä työnkulussa `.github/workflows/publish-pages-instance.yml`. Se suoritetaan vain, kun julkaisumanifestissa on julkaistavaa sisältöä; tyhjä jono säilyy no-op-toimintona.

### Ennen julkista main-kirjoitusta

1. Julkaisutyönkulku hakee täsmälliset `main`-, `inbox`- ja `arkisto`-haarojen kärjet.
2. Se skannaa koko instanssirepositorion saavutettavan Git-historian ja nykyiset julkiset polut.
3. Se tarkistaa molempien repositorioiden riippuvuus- ja Actions-määritykset sekä suorittaa `pip-audit`-tarkistukset.
4. Se skannaa jokaisen lopullisen staging-payloadin täsmälliset tavut, tarkistaa payloadin SHA-256-tiivisteen ja varmistaa, että tiedosto on sallitussa julkaisupolussa ja muodossa.
5. Se kirjaa onnistuneen tuloksen kanoniseen `events.jsonl`-historiaan `publication_validated`-tapahtumana, jonka portin vaihe on `pre_main`.
6. Julkaisuaie ja porttitapahtumat tallennetaan ensin arkistohaaraan. Ennen main-kirjoitusta haarojen kärjet tarkistetaan uudelleen; main-kirjoituksen CAS-push estää vanhentuneeseen main-revisioon kirjoittamisen.

### Ennen Pages-deployta

Kun main-kirjoitus ja sen arkistoon kirjaaminen on varmennettu, työnkulku rakentaa Pages-artifaktin. Sen jälkeen se:

1. tarkistaa, että Pages-hakemiston tiedostojoukko vastaa täsmälleen manifestia;
2. tarkistaa jokaisen lopullisen HTML-, HTM- ja XML-tiedoston koon ja SHA-256-tiivisteen;
3. skannaa myös generoidun `index.html`-tiedoston;
4. kirjaa toisen `publication_validated`-tapahtuman vaiheella `pre_pages_deploy`;
5. lataa Pages-artifaktin vasta onnistuneen tarkistuksen ja kanonisen historiakirjauksen jälkeen.

Nykyinen julkisen Pages-artifaktin sallittu tiedostomuotojoukko on `.html`, `.htm` ja `.xml`. JSON-aineistot validoidaan niiden skeemoja ja julkisen repositorion sisältöä tarkistettaessa, mutta JSON-tiedostoja ei nykyinen Pages-rakennin julkaise. Uuden julkisen tiedostomuodon salliminen edellyttää myös sen lisäämistä rakennus- ja tarkistuspolitiikkaan.

### Kanoninen jäljitettävyys

Porttitapahtuma sitoo tarkistuksen:

- julkaisutunnisteeseen, julkaisupyyntöön, toimitukseen ja kohteeseen;
- yksittäisen julkaisun sisältötiivisteeseen ja lopullisen tiedoston SHA-256-tiivisteeseen;
- täsmälliseen ohjelmistorevisioon ja instanssin main-revisioon;
- kaikkien kolmen instanssihaaran tarkistettuihin kärki-SHA-tunnisteisiin;
- Git-historian, määritysten, riippuvuusauditoinnin, julkaisumanifestin ja artefaktitarkistuksen raporttitiivisteisiin.

Kanoniseen historiaan ei tallenneta tarkistusraporttien sisältöä, salaisuuksia tai tarpeettomia henkilötietoja. RSS-syötteen useat samaan polkuun kohdistuvat julkaisut sidotaan lopullisen aggregaattitiedoston tiivisteeseen, ei välivaiheen tiedostoon.

Portti pysähtyy fail-closed-periaatteella, jos jokin raportti puuttuu tai epäonnistuu, haararevisio muuttuu tarkistuksen aikana, tiiviste ei täsmää, Pages-artifaktissa on ylimääräinen tai puuttuva tiedosto tai Pages-vaiheelta puuttuu vastaava saman revisio- ja raporttijoukon `pre_main`-tulos. Uudelleenyritys on idempotentti: samaa porttitapahtumaa ei monisteta, mutta uuden haararevision tai raporttijoukon tarkistus kirjataan uutena tapahtumana.

Portti ohjaa tuetun V2-julkaisutyönkulun tekemiä main-kirjoituksia ja Pages-deployta. Se ei voi estää ylläpitäjää tekemästä erillistä suoraa commitia julkiseen instanssirepositorioon: tällainen commit on julkinen heti syntyessään. Push-käynnisteinen auditointi voi havaita löydöksen ja estää sen etenemisen Pages-julkaisuun, mutta se ei tee commitia jälkikäteen yksityiseksi. Siksi salaisuuksia tai yksityistä aineistoa ei saa koskaan kirjoittaa julkiseen repositorioon.

## 5. Testaus ja varmennus

Testit kattavat muun muassa:

- koko kolmen haaran historian ja haararevisioiden talteenoton;
- historiasta löytyvän poistetun salaisuuden, yksityiset JSON/JSONL-kentät, suomalaisen henkilötunnuksen ja puhelinnumeron;
- lopullisen staging-payloadin salaisuudet, henkilötiedot ja tiiviste-erot;
- Pages-artifaktin täsmällisen tiedostojoukon, tiivisteet ja estävät löydökset;
- puuttuvan tai epäonnistuneen auditointiraportin, vanhentuneen main-revision ja haararevision muuttumisen;
- kanonisen porttitapahtuman skeeman, idempotenssin ja sen, että Pages-vaihe vaatii saman auditoinnin onnistuneen `pre_main`-tuloksen;
- useiden RSS-julkaisujen sitomisen lopullisen aggregaattitiedoston tiivisteeseen;
- julkaisutyönkulun oikean tarkistusjärjestyksen ja sen, ettei main-kirjoitus tai Pages-artifaktin lataus ohita porttia.

Testien salaisuudet ja henkilötiedot ovat synteettisiä. A16:n skanneri- ja asetustarkistukset ovat ohjelmistorepon yksikkö- ja sopimustestien osia; tuotantopolun järjestys varmennetaan erillisellä synteettisellä päästä päähän -testillä. Testien ajantasaiset tulokset löytyvät GitHub Actionsin testaus- ja tietoturvatyönkuluista.
- Instanssirepositorion lopullinen auditointi [46902024955](https://github.com/mikknikk/aiheseuranta/actions/runs/46902024955) tarkisti 679 committia, 17 949 puupolkua ja 335 yksilöllistä blobia; estäviä löydöksiä ei ollut. Molempien repositorioiden Actions- ja riippuvuusmääritykset läpäisivät, eikä pip-audit löytänyt tunnettuja haavoittuvuuksia kummastakaan Python-vaatimusmanifestista.
- Instanssirepon `publish-pages.yml` ja `security-audit.yml` on kiinnitetty ohjelmistorevision `2cef5ef2fd200a2368a7ccd0fb362792717ed275` A16-porttiin ja tarkistustyökaluihin.

Uuteen ohjelmistorevisioon `2cef5ef2fd200a2368a7ccd0fb362792717ed275` kiinnitetty instanssin Pages-työnkulku suoritettiin onnistuneesti [ajossa 46903296922](https://github.com/mikknikk/aiheseuranta/actions/runs/46903296922). Jonotarkistus [46903289577](https://github.com/mikknikk/aiheseuranta/actions/runs/46903289577) palautti `empty_queue` ja `created=false`; Pages-ajo oli onnistunut no-op ja julkaisukohtaiset A16-vaiheet ohitettiin odotetusti.

Portin live-ajo aidolla V2-julkaisulla odottaa edelleen ensimmäistä hyväksyttyä toimitusta. Tyhjä jono ei suorita julkaisukohtaista porttia, joten tämä no-op-ajo ei ole vielä A16-portin päästä päähän -julkaisutesti.

## 6. Rajaukset ja käyttöönotto

A16:n toteutus ei itsessään hyväksy ensimmäistä V2-julkaisua eikä aktivoi tuottajaa tai automaattista vastaanottoa. Portti on kytketty julkaisuun, mutta sen todellinen suoritus aidolla hyväksytyllä V2-toimituksella odottaa ensimmäistä tällaista toimitusta. Tyhjä julkaisujono ei suorita julkaisukohtaista porttia eikä muuta nykyistä sisältöä.

Heuristinen skannaus ei voi todistaa, ettei aineistossa ole mitään henkilötietoa tai luottamuksellista sisältöä. Se täydentää skeema- ja julkaisukohtaisia tarkistuksia eikä korvaa ihmisen tekemää arviointia epäselvissä tapauksissa. Julkiseen Git-historiaan päätynyttä tietoa ei voi tehdä jälkikäteen salaiseksi pelkällä skannauksella.
