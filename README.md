# Aiheseurain

Aiheseurain on raporttituottajariippumaton seuranta-, vastaanotto-, validointi- ja julkaisujärjestelmä. Raportin voi tuottaa ihminen, tekoäly tai ohjelmisto.

## Suunnittelu ja toteutus

- [Uudistettu vaatimusmäärittely](docs/vaatimusmaarittely-uudistus.md) kuvaa järjestelmän toiminnalliset ja laadulliset vaatimukset.
- [Toteutussuunnitelma](docs/toteutussuunnitelma.md) kokoaa hyväksytyt arkkitehtuuriratkaisut ja ehdotetun toteutusvaiheistuksen.
- [Kehityskäytännöt](docs/kehityskaytannot.md) kuvaavat dokumentaation, koodin, käyttöliittymien ja GitHub-kehitystehtävien käytännöt.
- [Dokumentaation laaduntarkistus](docs/dokumentaation-laaduntarkistus.md) kuvaa Markdown-dokumenttien automaattisen tarkistuksen.\n- [Tietoturvailmoitukset](SECURITY.md) kertoo haavoittuvuuksien turvallisesta ilmoittamisesta.

Ensimmäinen versio pysyy kehitysvaiheessa koko elinkaarensa ajan. Sitä ei oteta vakavaan tuotantokäyttöön eikä haarasuojausta oteta käyttöön. Testit, tietoturvatarkistukset, dokumentaation laaduntarkistus ja julkaisukohtaiset validoinnit säilyvät.

## Repositorioiden vastuunjako

Tämä mikknikk/aiheseurain-repositorio toimii yhteisen ohjelmiston kehitysrepositoriona. Erillinen instanssirepositorio sisältää tietyn Aiheseurain-instanssin aiheet, profiilit, tehtävätyypit, lähderekisterit, ajotiedot ja julkaistavat RSS-syötteet. Ensimmäisen instanssirepositorion nimeä ei ole vielä päätetty. Ohjelmiston myöhemmäksi jakelumalliksi on suunniteltu GitHub Releases, semanttinen versionumerointi ja julkaisujen kiinnittäminen muuttumattomaan commit-SHA:han. Ensimmäisestä versiosta ei tuoteta jaettavaa ohjelmistojulkaisua. Mahdollisen myöhemmän jakelun tekniset yksityiskohdat viimeistellään ennen sen käyttöönottoa.

Valvomon ja RSS-lukijan yhteinen toteutuskoodi kuuluu ohjelmistoon, mutta käyttöliittymät käyttävät instanssikohtaisia tietoja. Ohjelmisto- ja instanssirevisiot kiinnitetään tehtäväpyyntöihin erikseen.

## Nykyinen kehitysympäristö

Nykyiset [GitHub Pages -sivut](https://mikknikk.github.io/aiheseurain/) ovat tämän ohjelmistorepositorion kehityssivusto. Ne eivät ole erillisen instanssin RSS-julkaisupaikka. GitHub Project [Aiheseurain](https://github.com/users/mikknikk/projects/3) näyttää kehitystehtävät; issue-labelit ovat tehtävien tilan, prioriteetin ja komponentin ensisijainen tietolähde.

Kehitystehtävien riippuvuudet hallitaan GitHub Issuesin natiiveilla riippuvuuksilla. Katso [riippuvuuksien hallintaohje](docs/github-riippuvuuksien-hallinta.md) ja [Project-synkronoinnin ohje](docs/github-project-synkronointi.md).

## Historia ja arkisto

Kehitysjonon aiempi selainkäyttöliittymä, JSON-välimuisti, niiden muodostus- ja riippuvuusautomaatiot, testit sekä tekniset ohjeet on siirretty palautettavina tiedostoina hakemistoon [archive/kehitysjono-2026-11-20](archive/kehitysjono-2026-11-20/).

Aiempi laajempi toteutus ja julkaistu RSS-/raporttihistoria on säilytetty hakemistossa [archive/legacy-implementation-2026-11-20](archive/legacy-implementation-2026-11-20/) vain historiallisena arkistona. Arkistoa ei käytetä uuden Aiheseuraimen suunnittelun tai toteutuksen lähteenä.

Promptien kanoninen versionhallintapaikka on [prompts/](prompts/). Käynnistys- ja tuottajapromptit pidetään erillisinä, muuttumattomina versioituina tekstitiedostoina. Promptien rekisteri ja käyttöönoton menettely kuvataan hakemiston [README-ohjeessa](prompts/README.md).

## Tietoturva ja riippuvuudet\n\nHaavoittuvuuksien ilmoittamisessa noudatetaan [SECURITY.md-ohjetta](SECURITY.md). GitHub Actions -toimintojen riippuvuuksia seurataan Dependabotilla; automaattiset päivitysehdotukset käsitellään normaalin kehitys- ja testausprosessin kautta.\n\n## Kehittämisen periaatteet

- Noudata [saavutettavuusohjeita](docs/saavutettavuus.md); WCAG 2.2 AAA -tasoa ei väitetä ilman testausta.
- Noudata [automaatioiden hallinnan suojausperiaatteita](docs/automaation-hallintaperiaatteet.md): ChatGPT-tehtävien ajastuksia, asetuksia tai kohdekeskusteluja ei muuteta ilman erillistä lupaa.
- Älä muuta tai poista julkaistua RSS-historiaa.
