> **Nykyinen yksinkertaistettu toimintamalli (4.12.2026):** Aiheseuraimessa on yksi raportintuottaja. Tuottaja lukee aktiivisen tehtävän suoraan main-haaran manifestista, tarkistaa inboxista run_id:n duplikaatit ja toimittaa tuloksen atomisesti raportit-inbox-haaraan. Tuottaja ei varaa tehtävää, käytä claim/lease/heartbeat-mekanismeja eikä odota Actions-vastaanottoa, arkistointia tai julkaisua. Inbox-push käynnistää vastaanoton itsenäisesti. Alla olevat aiemmat claim-/lease-kuvaukset ovat historiallista suunnittelua, eivät nykyinen toimintamalli.

# Aiheseurain

Aiheseurain on raporttituottajariippumaton, yleiskäyttöinen tiedonkeruu-, käsittely-, vastaanotto-, validointi- ja julkaisualusta. Se ei rajoitu uutis- tai tapahtumaseurantaan eikä RSS:ään: tehtävät voivat tuottaa rakenteisia aineistoja ja erilaisia julkaisuja. Raportin tai muun tuloksen voi tuottaa ihminen, tekoäly tai ohjelmisto.

## Suunnittelu ja toteutus

- [Uudistettu vaatimusmäärittely](docs/vaatimusmaarittely-uudistus.md) kuvaa järjestelmän toiminnalliset ja laadulliset vaatimukset.
- [Toteutussuunnitelma](docs/toteutussuunnitelma.md) kokoaa hyväksytyt arkkitehtuuriratkaisut ja ehdotetun toteutusvaiheistuksen.
- [Yleiskäyttöinen tiedonkeruu ja julkaiseminen](docs/yleiskayttoinen-tiedonkeruu-ja-julkaiseminen.md) määrittelee alustan käyttötarkoituksen, riippumattomat käsitteet ja v1:n yleiskäyttöisyysvaatimukset.
- [Toteutuksen tehtäväkartta](docs/toteutuksen-tehtavakartta.md) jäsentää koko toteutuksen työpaketeiksi ja ohjaa vaihekohtaisten GitHub-tikettien muodostamista.
- [Kehityskäytännöt](docs/kehityskaytannot.md) kuvaavat dokumentaation, koodin, käyttöliittymien ja GitHub-kehitystehtävien käytännöt.
- [Dokumentaation laaduntarkistus](docs/dokumentaation-laaduntarkistus.md) kuvaa Markdown-dokumenttien automaattisen tarkistuksen.
- [Jatkokehitysrekisteri](docs/jatkokehitysrekisteri.md) kokoaa ensimmäisen version ulkopuolelle ja myöhempiin versioihin siirretyt ominaisuudet yhteen paikkaan.
- [JSON Schema -hakemiston ohje](schemas/README.md) kuvaa yhteiset tietosopimukset, skeemojen URI-tunnisteet ja versioinnin.
- [Instanssin määritysten validointiohje](docs/instance-config.md) kuvaa rakenteellisen ja toiminnallisen validoinnin vastuut sekä käynnistystarkistukset.
- [Ulkoisen cron-ajastuksen ohje](docs/external-cron-trigger.md) kuvaa tavan käynnistää instanssin GitHub Actions -työnkulku ulkoiselta palvelimelta.
- [Instanssin ohjelmistorevision hallittu päivitys](docs/software-pin-update.md) kuvaa kolmen SHA-kiinnityksen manuaalisen ja atomisen päivityksen.
- [Tietoturvailmoitukset](SECURITY.md) kertoo haavoittuvuuksien turvallisesta ilmoittamisesta.

Ensimmäinen versio pysyy kehitysvaiheessa koko elinkaarensa ajan. Sitä ei oteta vakavaan tuotantokäyttöön eikä haarasuojausta oteta käyttöön. Testit, tietoturvatarkistukset, dokumentaation laaduntarkistus ja julkaisukohtaiset validoinnit säilyvät.

## Repositorioiden vastuunjako

Tämä mikknikk/aiheseurain-repositorio toimii yhteisen ohjelmiston kehitysrepositoriona. Erillinen instanssirepositorio sisältää yhden käyttäjän Aiheseurain-instanssin aiheet, profiilit, tehtävätyypit, lähderekisterit, ajotiedot ja julkaisut eri tiedostomuodoissa, kuten RSS- ja HTML-julkaisut. Eri aiheita ei lähtökohtaisesti jaeta omiin repositorioihinsa: ne erotellaan instanssirepositorion sisällä omilla tunnisteillaan ja määrityksillään. Ensimmäinen instanssirepositorio on `mikknikk/aiheseuranta`. Erillinen repositorio aiheelle voi olla perusteltu, jos se tarvitsee oman käyttöoikeusrajan, ylläpitäjäjoukon tai itsenäisen elinkaaren. Ensimmäisessä versiossa instanssin `config/software.json` määrittää kanonisesti yhteisen ohjelmiston commit-SHA:n. Instanssin käynnistystyönkulku kiinnittää saman SHA:n GitHub Actions `uses`-viittauksessa. Yhteinen SHA-tarkistuslogiikka ja testit ylläpidetään ohjelmistorepossa. Ohjelmistorevision päivitys käynnistetään manuaalisesti ohjelmistorepon uudelleenkäytettävällä työnkululla; kaikki kolme käytössä olevaa kiinnitystä validoidaan ja tallennetaan yhteen commit-objektiin. Päivitys- ja palautusmenettely kuvataan dokumentissa [Instanssin ohjelmistorevision hallittu päivitys](docs/software-pin-update.md). Ohjelmistoa ei jaeta GitHub Releases -julkaisuina eikä sille rakenneta Release-julkaisutyönkulkua; julkaisut ja niiden jakelu arvioidaan myöhemmässä versiossa.

Valvomon ja Lukijan yhteinen toteutuskoodi kuuluu ohjelmistoon, mutta käyttöliittymät käyttävät instanssikohtaisia tietoja. Ohjelmisto- ja instanssirevisiot kiinnitetään tehtäväpyyntöihin erikseen.

## Nykyinen kehitysympäristö

Nykyiset [GitHub Pages -sivut](https://mikknikk.github.io/aiheseurain/) ovat tämän ohjelmistorepositorion kehityssivusto. Ne eivät ole erillisen instanssin julkaisupaikka. GitHub Project [Aiheseurain](https://github.com/users/mikknikk/projects/3) näyttää kehitystehtävät; issue-labelit ovat tehtävien tilan, prioriteetin ja komponentin ensisijainen tietolähde.

Kehitystehtävien riippuvuudet hallitaan GitHub Issuesin natiiveilla riippuvuuksilla. Katso [riippuvuuksien hallintaohje](docs/github-riippuvuuksien-hallinta.md) ja [Project-synkronoinnin ohje](docs/github-project-synkronointi.md).

## Vanhan toteutuksen tila

Aiemman toteutuksen ja kehitysjonon tiedostot on poistettu aktiivisesta repositorion puusta. Niiden aiemmat commitit säilyvät Git-historiassa, mutta vanhaa toteutusta ei käytetä uuden Aiheseuraimen suunnittelun tai toteutuksen lähteenä.

Promptien kanoninen versionhallintapaikka on [prompts/](prompts/). Käynnistys- ja tuottajapromptit pidetään erillisinä, muuttumattomina versioituina tekstitiedostoina. Promptien rekisteri ja käyttöönoton menettely kuvataan hakemiston [README-ohjeessa](prompts/README.md).

## Tietoturva ja riippuvuudet

Haavoittuvuuksien ilmoittamisessa noudatetaan [SECURITY.md-ohjetta](SECURITY.md). GitHub Actions -toimintojen riippuvuuksia seurataan Dependabotilla; automaattiset päivitysehdotukset käsitellään normaalin kehitys- ja testausprosessin kautta.

## Kehittämisen periaatteet

- Noudata [saavutettavuusohjeita](docs/saavutettavuus.md); WCAG 2.2 AAA -tasoa ei väitetä ilman testausta.
- Noudata [automaatioiden hallinnan suojausperiaatteita](docs/automaation-hallintaperiaatteet.md): ChatGPT-tehtävien ajastuksia, asetuksia tai kohdekeskusteluja ei muuteta ilman erillistä lupaa.
- Älä muuta tai poista julkaistua RSS-historiaa.
