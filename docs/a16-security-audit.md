# A16 – julkisen repositorion ja riippuvuuksien tietoturvatarkistus

**Tila:** tekniset skannerit toteutettu; julkaisuketjuun kytkentä odottaa issuea #332.

## 1. Tarkistuksen kohteet

A16:n tarkistus kattaa ohjelmistorepositorion mikknikk/aiheseurain ja julkisen instanssirepositorion mikknikk/aiheseuranta.

Instanssirepositorion tarkistus kohdistuu kaikkiin kolmeen määriteltyyn haaraan:

- main
- raportit-inbox
- raportit-arkisto

Skanneri edellyttää, että kaikki määritellyt haarat ovat mukana tarkistuksessa. Puuttuva haara tai uusi, allowlististä puuttuva haara pysäyttää tarkistuksen.

## 2. Git-historia ja polkujen allowlist

scripts/scan_public_repository.py tarkistaa kaikkien määriteltyjen haarojen jokaisen saavutettavan commitin. Se tarkistaa lisäksi kaikista Git-viitteistä saavutettavat blob-objektit, joten nykyisestä työpuusta poistettu sisältö ei katoa tarkistuksen piiristä.

Nykyisten haarojen tiedostopolut tarkistetaan eksplisiittistä allowlistiä vasten:

config/security/instance-public-paths.json

Allowlist on haarakohtainen. main sisältää instanssin määritykset, ohjeet, datan ja julkiset julkaisutiedostot. Inbox-haara sallii vain vastaanottamattomien toimitusten polut. Arkistohaara sallii kanonisen ajo-, toimitus-, tehtävä- ja julkaisuhistorian polut. Uusi tiedostopolku tai haara edellyttää allowlistin tietoista päivitystä.

Historiallisten commitien polkuja ei verrata nykyiseen allowlistiin, koska poistettuja tai uudelleenjärjestettyjä tiedostopolkuja voi olla historiassa. Niiden sisältö skannataan silti.

## 3. Tunnistettavat löydökset

Skannaus käyttää vastaanottokerroksen salaisuustunnistuksen sääntöjä ja täydentää niitä seuraavilla tarkistuksilla:

- yksityiset avaimet, GitHub- ja pilvipalvelutunnisteet sekä tunnistetietojen sijoittaminen tiedostoihin;
- JSON-aineistojen yksityiset kentät, kuten sähköposti, puhelin, osoite, syntymäaika, henkilötunniste ja salaisuudet;
- suomalaisen henkilötunnuksen ja puhelinnumeron kaltaiset korkean varmuuden henkilötietokuviot;
- yksityisiin verkko-osoitteisiin ja paikallisiin palveluihin osoittavat URL-osoitteet;
- symboliset linkit, liian suuret tai binääriset tarkistamattomat tiedostot.

Kriittiset ja korkeat löydökset estävät tarkistuksen. Varoitukset ja huomautukset raportoidaan, mutta ne eivät yksin estä läpäisyä. Raportti sisältää löydöksen koodin, vakavuuden, polun ja blob-tunnisteen; löydettyä salaisuutta tai henkilötiedon arvoa ei tulosteta.

Skanneri ei korjaa tiedostoja eikä kirjoita Git-historiaa uudelleen. Historiasta löytynyt salaisuus vaatii erillisen korjaus- ja tarvittaessa tunnisteen mitätöintimenettelyn.

## 4. Riippuvuudet ja GitHub Actions

scripts/check_security_configuration.py tarkistaa molempien repositorioiden riippuvuusmääritykset ja GitHub Actions -työnkulut.

- Pythonin requirements*.txt-riippuvuuksien on oltava täsmällisesti versioituja ==-kiinnityksiä.
- Tunnistamattomat riippuvuusmanifestit pysäyttävät tarkistuksen, kunnes niille lisätään asianmukainen tarkistus.
- GitHub Actions -toimintojen ja ulkoisten uudelleenkäytettävien työnkulkujen on oltava kiinnitetty 40 merkin commit-SHA:han. Paikalliset uudelleenkäytettävät työnkulut sallitaan.
- Docker-toimintojen on oltava kiinnitettyjä SHA-256-digestiin.
- Jokaisella työnkululla on oltava eksplisiittinen oikeuskartta. write-all, read-all, tuntemattomat oikeusalueet ja virheelliset oikeusarvot hylätään.
- pip-audit tarkistaa kaikki löydetyt Python-vaatimusmanifestit tunnettuja haavoittuvuuksia vasten.

Tarkistustyökalun oma versio on kiinnitetty tiedostossa requirements-security.txt.

## 5. Fail-closed ja testaus

Uudelleenkäytettävä työnkulku .github/workflows/security-audit-instance.yml ottaa vastaan instanssin ja ohjelmiston täsmälliset commit-SHA:t, hakee instanssin koko historian ja suorittaa skannerit. Sen käyttöoikeus on vain contents: read.

Skannerien yksikkötestit kattavat muun muassa:
- puhtaan kolmen haaran repositorion;
- salaisuuden, joka on poistettu nykyisestä haaran kärjestä mutta säilyy historiassa;
- allowlistin ulkopuolisen polun;
- puuttuvan pakollisen haaran;
- yksityisen JSON-kentän;
- täsmällisesti kiinnitetyt ja kiinnittämättömät riippuvuudet;
- kiinnittämättömän GitHub Actionin ja liian laajat työnkulkuoikeudet.

Testien salaisuudet ja henkilötiedot muodostetaan synteettisesti testin suorituksen aikana. Ne eivät ole tallennettuina testitiedostoihin.

test-security-tools.yml ajaa koko Python-testikokonaisuuden ja ohjelmistorepositorion tietoturvamääritysten tarkistuksen muutosten yhteydessä.

## 6. Rajaus ja jäljellä oleva työ

Tässä toteutuksessa ei vielä kytketä A16-tarkistusta julkaisun kirjoitusjärjestykseen. Se tehdään issueissa #332 ja #328. Ennen tätä kytkentää skannerien olemassaolo ei yksin estä julkaisutyönkulkua.

Heuristinen skannaus ei voi todistaa, ettei aineistossa ole mitään henkilötietoa tai luottamuksellista sisältöä. Se täydentää skeema- ja julkaisukohtaisia tarkistuksia eikä korvaa ihmisen tekemää arviointia epäselvissä tapauksissa. Jo julkiseen Git-historiaan päätynyttä aineistoa ei voi tehdä jälkikäteen salaiseksi pelkällä skannauksella.
