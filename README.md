# Aiheseurain

Aiheseurain on raporttituottajariippumaton, yleiskäyttöinen tiedonkeruu-, käsittely-, vastaanotto-, validointi- ja julkaisualusta. Se ei rajoitu uutis- tai tapahtumaseurantaan eikä RSS:ään: tehtävät voivat tuottaa rakenteisia aineistoja ja erilaisia julkaisuja. Raportin tai muun tuloksen voi tuottaa ihminen, tekoäly tai ohjelmisto.

## Suunnittelu, toteutus ja testaus

- [V2-only-migraatio](docs/v2-only-migraatio.md) määrittelee hyväksytyn tavoitetilan: V2 on järjestelmän ainoa toimintamalli ja V1 poistetaan.

- [Uudistettu vaatimusmäärittely](docs/vaatimusmaarittely-uudistus.md) kuvaa järjestelmän toiminnalliset ja laadulliset vaatimukset.
- [Toteutussuunnitelma](docs/toteutussuunnitelma.md) kuvaa nykyisen V2-toteutusmallin ja linkittää yksityiskohtaiset sopimukset sekä testausohjeet.
- [Testausohje](docs/testaus.md) kokoaa testikokonaisuudet, suorituskomennot, CI-käytännöt ja kattavuuden rajat.
- [Raportintuotannon päästä päähän -testi](docs/production-e2e-tests.md) kuvaa synteettisen testiaineiston ja koko raportintuotantoketjun testin.
- [Yleiskäyttöinen tiedonkeruu ja julkaiseminen](docs/yleiskayttoinen-tiedonkeruu-ja-julkaiseminen.md) määrittelee alustan käyttötarkoituksen ja riippumattomat käsitteet.
- [Toteutuksen tehtäväkartta](docs/toteutuksen-tehtavakartta.md) jäsentää toteutuksen työpaketeiksi.
- [Kehityskäytännöt](docs/kehityskaytannot.md) kuvaavat dokumentaation, koodin, käyttöliittymien ja GitHub-kehitystehtävien käytännöt.
- [Dokumentaation laaduntarkistus](docs/dokumentaation-laaduntarkistus.md) kuvaa Markdown-dokumenttien automaattisen tarkistuksen.
- [Jatkokehitysrekisteri](docs/jatkokehitysrekisteri.md) kokoaa myöhempiin versioihin siirretyt ominaisuudet.
- [JSON Schema -hakemiston ohje](schemas/README.md) kuvaa yhteiset tietosopimukset, skeemojen URI-tunnisteet ja versioinnin.
- [Instanssin määritysten validointiohje](docs/instance-config.md) kuvaa rakenteellisen ja toiminnallisen validoinnin.
- [Ulkoisen cron-ajastuksen ohje](docs/external-cron-trigger.md) kuvaa instanssin GitHub Actions -työnkulun ulkoisen käynnistyksen.
- [Tehtäväpyyntö](docs/task-request.md) ja [tehtäväjono](docs/task-queue.md) kuvaavat yhteisen tehtäväelinkaaren.
- [V2-toimitus- ja ajotietosopimukset](docs/v2-toimitus-ja-ajotietosopimukset.md) määrittelevät toimituksen, vastaanoton, arkistoinnin ja julkaisemisen.
- [Tuottajan käynnistys ja elinkaari](docs/v2-tuottajan-kaynnistys-ja-elinkaari.md) erottaa ChatGPT-tuottajan ja ulkoisen cron-orkestroinnin vastuut.
- [Tietoturvailmoitukset](SECURITY.md) kertoo haavoittuvuuksien turvallisesta ilmoittamisesta.

Ensimmäinen versio pysyy kehitysvaiheessa koko elinkaarensa ajan. Sitä ei oteta vakavaan tuotantokäyttöön eikä haarasuojausta oteta käyttöön. Testit, tietoturvatarkistukset, dokumentaation laaduntarkistus ja julkaisukohtaiset validoinnit säilyvät.

## Repositorioiden vastuunjako

Tämä `mikknikk/aiheseurain`-repositorio toimii yhteisen ohjelmiston kehitysrepositoriona. Kukin Aiheseurain-instanssi käyttää omaa erillistä instanssirepositoriotaan, joka sisältää kyseisen instanssin aiheet, profiilit, tehtävätyypit, lähderekisterit, ajotiedot ja julkaisut eri tiedostomuodoissa. Ohjelmistorepo ei tunne instanssirepositorioiden nimiä eikä sisällä instanssikohtaista dataa. Instanssin työnkulut kutsuvat yhteistä ohjelmistoa aina `@main`-viittauksella. Ohjelmistorepon työnkulut ja työkalut hakevat ohjelmiston `main`-haarasta. Tehtävän muodostava jonotustyönkulku kirjaa käyttämänsä ohjelmistocheckoutin todellisen SHA:n tehtävän ja ajon `software_revision`-arvoksi. Pages-julkaisun varmennus kirjaa oman käyttämänsä ohjelmistorevision turvallisuusportin tietoihin. Erillistä ohjelmistokiinnitystä tai sen päivitysmekanismia ei ylläpidetä. Ohjelmistoa ei jaeta GitHub Releases -julkaisuina eikä sille rakenneta Release-julkaisutyönkulkua; julkaisut ja niiden jakelu arvioidaan myöhemmässä versiossa.

Valvomon ja Lukijan yhteinen toteutuskoodi kuuluu ohjelmistoon, mutta käyttöliittymät käyttävät instanssikohtaisia tietoja. Tehtäväpyyntöihin kirjataan erikseen ohjelmiston ja instanssin todelliset lähtörevisiot.

## Nykyinen kehitysympäristö

Nykyiset [GitHub Pages -sivut](https://mikknikk.github.io/aiheseurain/) ovat tämän ohjelmistorepositorion kehityssivusto. Ne eivät ole erillisen instanssin julkaisupaikka. GitHub Project [Aiheseurain](https://github.com/users/mikknikk/projects/3) näyttää kehitystehtävät; issue-labelit ovat tehtävien tilan, prioriteetin ja komponentin ensisijainen tietolähde.

Kehitystehtävien riippuvuudet hallitaan GitHub Issuesin natiiveilla riippuvuuksilla. Katso [riippuvuuksien hallintaohje](docs/github-riippuvuuksien-hallinta.md) ja [Project-synkronoinnin ohje](docs/github-project-synkronointi.md).

## Vanhan toteutuksen tila

Aiemman toteutuksen ja kehitysjonon tiedostot on poistettu aktiivisesta repositorion puusta. Niiden aiemmat commitit säilyvät Git-historiassa, mutta vanhaa toteutusta ei käytetä uuden Aiheseuraimen suunnittelun tai toteutuksen lähteenä.

Promptien kanoninen ylläpitopaikka on [prompts/](prompts/). Yleinen tuottajaprompti on yksi muokattava tiedosto `prompts/producer/current.txt`; tehtäväpyyntöihin ei kopioida sen versionumeroa tai tiedostoviitteitä. Yhteinen käynnistysprompti käyttää yhtä käyttöönotossa annettavaa `INSTANCE_REPOSITORY`-arvoa, joten ohjelmistorepo ei tunne instansseja. Ylläpitomalli kuvataan hakemiston [README-ohjeessa](prompts/README.md).

## Tietoturva ja riippuvuudet

Haavoittuvuuksien ilmoittamisessa noudatetaan [SECURITY.md-ohjetta](SECURITY.md). GitHub Actions -toimintojen riippuvuuksia seurataan Dependabotilla; automaattiset päivitysehdotukset käsitellään normaalin kehitys- ja testausprosessin kautta.

## Kehittämisen periaatteet

- Noudata [saavutettavuusohjeita](docs/saavutettavuus.md); WCAG 2.2 AAA -tasoa ei väitetä ilman testausta.
- Noudata [automaatioiden hallinnan suojausperiaatteita](docs/automaation-hallintaperiaatteet.md): ChatGPT-tehtävien ajastuksia, asetuksia tai kohdekeskusteluja ei muuteta ilman erillistä lupaa.
- Älä muuta tai poista julkaistua RSS-historiaa.