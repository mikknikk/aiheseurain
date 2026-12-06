# Kehityskäytännöt

Tämä dokumentti määrittää repositorion dokumentaation, skriptien ja muun ylläpitokoodin kirjoittamisen vähimmäiskäytännöt.

## Muutoshistoria

- **4.12.2026:** lisättiin periaate vähentää käsin ylläpidettäviä versionumeroriippuvuuksia ja varmistaa osien yhteensopivuus automaattisilla testeillä.
- **30.11.2026:** päivitettiin ensimmäisen version kehitysvaiheen ja haarasuojauksen rajaus; poistettiin vanhentuneet automaatiokäsikirjaesimerkit ja kuvattiin promptien nykyinen versionhallintamalli. Korvattiin viittaus poistuneeseen esimerkkiskriptiin yleisellä kommentointiperiaatteella. Täsmennettiin Markdown-laaduntarkistuksen kattamaan README.md, docs/ ja prompts/ alihakemistoineen.

## Yhteensopivuus ja versionumerot

Suosi yhtä kanonista tietolähdettä ja automaattista yhteensopivuuden testausta. Älä rakenna järjestelmää niin, että toiminta rikkoutuu yhden versionumeron unohtuessa päivittää johonkin useista tiedostoista.

- Älä kopioi samaa ohjelmisto-, prompti- tai sopimusversionumeroa käsin useisiin paikkoihin, jos tieto voidaan johtaa yhdestä lähteestä tai tarkistaa automaattisesti.
- Poista tarpeettomat versionumerot ja rinnakkaiset rekisteritiedot. Säilytä versiotunniste vain, kun se on aidosti tarpeen muuttumattoman sopimuksen, alkuperän, toistettavuuden tai yhteensopimattoman muutoksen tunnistamiseen.
- Käytä muuttumattomia commit-SHA-tunnisteita silloin, kun tehtävän tai toimituksen täsmällinen lähderevisio on tärkeä. Älä lisää niiden rinnalle tarpeettomia käsin synkronoitavia versionumeroita.
- Jos GitHub Actions tai muu alusta vaatii saman arvon toistamista useassa staattisessa kohdassa, pidä yksi kanoninen arvo ja automatisoi kaikkien esiintymien päivitys sekä tarkistus.
- Lisää automaattiset yhteensopivuustestit järjestelmän osien välille: skeemat, tehtäväpyynnöt, promptit, toimitukset, vastaanottaja ja julkaisu. Testien tulee havaita puuttuva, vanhentunut tai ristiriitainen viite ennen käyttöönottoa.
- Testaa myös negatiiviset tapaukset: yksittäisen viitteen unohtaminen, vanhentunut arvo, puuttuva tiedosto ja yhteensopimaton sopimusrakenne.
- Älä ratkaise ylläpidettävyyttä lisäämällä uutta versionumeroa tai manuaalista päivitysvaihetta, jos automaattinen testi tai yksi kanoninen lähde riittää.

Sopimusversioita ei poisteta vain numeron välttämiseksi: jos ulkoinen tai historiallinen tietosopimus tarvitsee version tunnistamista, säilytä se ja varmista automaattisesti, että kaikki sitä käyttävät osat ovat yhteensopivia. Tavoitteena on poistaa käsin synkronoinnin tarve, ei heikentää tietojen jäljitettävyyttä.
 
## Dokumentaation luokat ja kirjoitustavat

Dokumentin rakenne valitaan ensisijaisesti sen käyttötarkoituksen mukaan. Kaikkia tiedostoja ei pidä muotoilla samalla tavalla.

### Ihmiselle tarkoitetut dokumentit

Esimerkiksi README, kehityssuunnitelmat, tehtävälistat ja käyttöä selittävät ohjeet.

- Käytä kuvaavaa pääotsikkoa (`#`) ja loogista alaotsikkohierarkiaa.
- Jaa sisältö aihekokonaisuuksiin; suosi lyhyitä kappaleita ja käytä luetteloita vaiheisiin tai rinnakkaisiin asioihin.
- Käytä taulukkoa vain, kun tieto on aidosti vertailtavaa tai muuten taulukkomuotoista.
- Lisää pitkään dokumenttiin sisällysluettelo tai muu navigointitapa, jos se helpottaa olennaisesti löytämistä.

### Automaatioiden ohjeet ja promptit

Aiheseuraimen käynnistys- ja tuottajaohjeet ylläpidetään `prompts/`-hakemistossa. Yleinen tuottajaprompti on yksi muokattava tiedosto `prompts/producer/current.txt`; tehtäväpyyntöön ei tallenneta sen versionumeroa, polkua, revisiota tai tiivistettä. Yhteinen käynnistysprompti käyttää yhtä käyttöönotossa annettavaa `INSTANCE_REPOSITORY`-arvoa, jota ei tallenneta ohjelmistorepoon. Näin ohjelmistorepo ei riipu mistään instanssireposta. Vanhoja, aiemmasta järjestelmästä periytyviä automaatiokäsikirjoja ei pidetä aktiivisina ohjeina.

- Promptien sisältö ja käyttöönotto noudattavat yksinomaan [promptiohjetta](../prompts/README.md).
- Älä ylläpidä tässä dokumentissa rinnakkaista promptien teknistä ohjeistusta.
- GitHubissa tehty promptimuutos päivittyy tuottajan seuraavalla ajolla, koska tuottaja lukee aina nykyisen tiedoston. ChatGPT:n pysyvää käynnistintä tai ajoitetun tehtävän asetuksia muutetaan vain erillisellä käyttäjän luvalla.

### Seuranta- ja tekniset dokumentit

Esimerkiksi tapahtumalokit, tietomallien kuvaukset ja lähderekisterien dokumentaatio.

- Valitse esitysmuoto tiedon rakenteen mukaan. Taulukot sopivat vertailuihin ja kenttäkuvauksiin, mutta tapahtumaloki voi olla selkeämpi aikajärjestyksessä.
- Älä kopioi Markdowniin tietoa, jonka koneellisesti ylläpidettävä ensisijainen lähde on JSON- tai skeematiedosto.
- Kerro, mikä on tiedon ensisijainen lähde ja miten sitä ylläpidetään.

## GitHub Issues -kehitystehtävien labelit

Aiheseuraimen kaikki kehitystehtävät tallennetaan GitHub Issues -tehtävinä yksinomaan ohjelmistorepositorioon `mikknikk/aiheseurain`, myös silloin, kun tehtävän toteutus kohdistuu instanssirepoon. Instanssirepositoriossa ei ylläpidetä erillistä kehitystikettijonoa. GitHub Project **Aiheseurain** näyttää ohjelmistorepon kehitystehtävät. Issue-labelit ovat tehtävien tilan, prioriteetin ja komponentin ensisijainen tietolähde. Status-, Priority- ja Component-kentät synkronoidaan Projectiin automaattisesti. Käytä uusissa tehtävissä ja tehtäviä päivitettäessä seuraavaa kolmen luokan mallia; komponenttien kanoninen joukko on sama viiden vaihtoehdon joukko, jota Projectin asetukset ja synkronointitoteutus käyttävät. Katso [Project-synkronoinnin ohje](github-project-synkronointi.md).

Jokaisella kehitystehtävällä tulee olla yksi label kustakin luokasta. **Kaikki kolme labelia asetetaan jo tikettiä luotaessa.** Tikettiä ei jätetä hetkeksikään tarkoituksellisesti ilman luokittelua eikä sen käsittelyä aloiteta ennen kuin labelit ovat paikoillaan. Ennen tiketin luomista päätetään sen komponentti, prioriteetti ja alkutila; luontitoiminnossa annetaan kaikki kolme labelia samalla kertaa. Jos tiketti joudutaan luomaan käyttöliittymässä, jossa labelien lisääminen ei onnistu luontivaiheessa, labelit lisätään heti tiketin luomisen jälkeen ennen muuta käsittelyä. Tiketin luoja tarkistaa lopuksi, että GitHub Issue näyttää täsmälleen yhden labelin kustakin kolmesta luokasta.

| Luokka | Labelit | Merkitys |
|---|---|---|
| Komponentti | `component:automaatio`, `component:valvomo`, `component:lukija`, `component:etusivu`, `component:kehitysymparisto` | Mihin Aiheseuraimen komponenttiin tehtävä kuuluu |
| Prioriteetti | `priority:P0`, `priority:P1`, `priority:P2`, `priority:P3` | Tehtävän prioriteetti |
| Tila | `status:backlog`, `status:ready-for-development`, `status:in-progress`, `status:done` | Tehtävän etenemisen tila |

Säännöt:

- Käytä täsmälleen yllä olevia labelien nimiä. Etuliitteet ovat osa labelia.
- Valitse yksi komponenttilabel, yksi prioriteettilabel ja yksi tilalabel. Älä lisää samasta luokasta useita keskenään ristiriitaisia labeleita.
- Päivitä tilalabelia tehtävän edetessä. Älä käytä vanhoja tilalabeleita kuten `tila:backlog`, `tila:ready`, `tila:in-progress` tai `tila:done` äläkä vanhoja rinnakkaisia `status:in_progress`- tai `status:todo`-labeleita. Kanoniset muodot ovat tässä dokumentissa luetellut yhdysmerkilliset `status:`-labelit.
- Älä käytä vanhaa `aihe:`-labelperhettä komponentin merkitsemiseen äläkä irrallisia `P0`–`P3`-labeleita prioriteetin merkitsemiseen.
- Uusi komponenttilabel lisätään tähän luetteloon ja Project-synkronoinnin käytäntöihin koordinoidusti. Yleinen `component:`-etuliite mahdollistaa komponenttien tunnistamisen.
- GitHub Projectin Status-, Priority- ja Component-kentät johdetaan issue-labeleista niiden kenttä- ja vaihtoehto-ID-tunnisteiden avulla. Komponenttien viiden vaihtoehdon joukko on määritelty Projectin asetustiedostossa ja synkronoinnin testikattavuudessa. Näkyvien nimien muuttaminen ei edellytä koodimuutosta; kentän tai vaihtoehdon uudelleenluonti edellyttää ID-määrityksen päivittämistä. Suljetun issuen tilalabeli tulee silti päivittää asianmukaisesti muotoon `status:done`.

Tätä label-mallia noudatetaan kaikessa uudessa kehitystyössä, tehtävien luonnissa ja olemassa olevien tehtävien päivityksissä. Vanhoja labeleita ei pidä käyttää uusissa tehtävissä.

## GitHub-haarasuojauksen rajaus ensimmäisessä versiossa

Ensimmäinen versio pysyy kehitysvaiheessa koko elinkaarensa ajan eikä sitä oteta vakavaan tuotantokäyttöön. Haarasuojausta ei oteta käyttöön ensimmäisessä versiossa. Suorat kehitysvaiheen kirjoitukset sallitaan käyttäjän valtuutuksella. Erillistä Pull Request -prosessia ei käytetä ensimmäisessä versiossa; kehitysmuutokset tehdään suoraan `main`-haaraan. PR-menettely voidaan ottaa uudelleen käyttöön vain erillisellä päätöksellä.

Haarasuojauksen puuttuminen ei poista CI-tarkistuksia, testejä, dokumentaation laaduntarkistuksia tai julkaisukohtaisia validointeja. Tarkistusten todelliset tulokset on käsiteltävä niiden määriteltyjen sääntöjen mukaisesti. Haarasuojaus ja vahvemmat tekniset oikeusrajat voidaan arvioida myöhemmässä versiossa, jos käyttötarkoitus muuttuu vakavaksi tuotantokäytöksi.

## Markdown-dokumentaation automaattinen laaduntarkistus

README.md-tiedosto sekä `docs/`- ja `prompts/`-hakemistojen kaikki Markdown-tiedostot alihakemistoineen tarkistetaan GitHub Actionsissa. Tarkistus varmistaa yhden H1-pääotsikon, loogisen otsikkohierarkian, versionumeromerkinnän yksikertaisuuden, saman sisältöosion kopioitumisen sekä sisäisten linkkien kohteet ja otsikkoankkurit. `prompts/`-hakemiston varsinaiset `.txt`-promptit eivät ole Markdown-dokumentaatiota eivätkä kuulu tähän tarkistukseen. README:ssa ei ylläpidetä muiden dokumenttien versionumeroviittauksia.

Tarkistuksen toteutus, rajaukset ja paikallinen suorittaminen on kuvattu dokumentissa [dokumentaation automaattinen laaduntarkistus](dokumentaation-laaduntarkistus.md). Tarkistus ei korvaa sisällöllistä katselmointia eikä saavutettavuuden manuaalista arviointia.

Kun tarkistussääntöjä muutetaan, päivitä niiden yksikkötestit ja ohjedokumentti samassa muutoksessa. Virheellisten testitapausten tulee varmistaa, että laaduntarkistus todella epäonnistuu virheellisestä dokumentista.

## Python-skriptien kommentointi

Jokainen uusi skripti kirjoitetaan alusta lähtien yhtä huolellisesti kommentoiduksi kuin projektin selkeästi dokumentoidut esimerkkitoteutukset.

- Kirjoita kommentit ja docstring-kuvaukset suomeksi.
- Aloita tiedosto docstringillä, joka kertoo ymmärrettävästi skriptin tarkoituksen, tärkeimmät tehtävät ja mahdolliset vaikutukset tiedostoihin tai muihin järjestelmiin.
- Lisää moduulin tärkeisiin osiin, funktioihin ja luokkiin docstring tai selittävä kommentti. Kerro, mitä osa tekee, miksi se on olemassa ja mitä tietoja se käsittelee.
- Selitä erityisesti aloittelijalle vaikeat kohdat, kuten tietorakenteet, tiedostopolut, XML/HTML-käsittely, aikavyöhykkeet, virhetilanteet, ulkoisten rajapintojen käyttö ja tietojen validointi.
- Kommentoi myös toimintalogiikan kannalta olennaiset vaiheet ja päätökset. Älä kuitenkaan lisää kommenttia jokaiselle itsestään selvälle riville.
- Käytä kuvaavia muuttuja-, funktio- ja luokkanimiä. Kommenttien tehtävä on täydentää koodia, ei korvata selkeitä nimiä.
- Pidä kommentit ajan tasalla aina, kun koodin toimintaa muutetaan. Virheellinen tai vanhentunut kommentti on korjattava samalla kertaa.
- Suosi pieniä, ymmärrettäviä funktioita ja selkeää rakennetta. Jos ratkaisu on monimutkainen, selitä sen toimintaperiaate ennen vaikeaa koodiosuutta.
- Säilytä olemassa olevan koodin toiminta, ellei käyttäjä nimenomaisesti pyydä toiminnallista muutosta.

## Tarkistus ennen muutoksen valmistumista

Kun uusi skripti lisätään tai olemassa olevaa muutetaan:

1. Lue skripti kokonaan läpi myös sellaisen ihmisen näkökulmasta, joka osaa Pythonin perusteet mutta ei tunne projektia.
2. Varmista, että tiedoston tarkoitus, tärkeät funktiot, keskeiset vaiheet ja ei-ilmeiset ratkaisut on selitetty suomeksi.
3. Tarkista, että kommentit vastaavat täsmälleen toteutunutta toimintaa.
4. Aja soveltuvat testit ja korjaa havaitut virheet.
5. Päivitä tarvittaessa README ja muu dokumentaatio vastaamaan uutta tai muuttunutta skriptiä.

Tavoitteena on, että myös Pythonia vähemmän osaava ylläpitäjä pystyy seuraamaan skriptin toimintaa, ymmärtämään sen keskeiset ratkaisut ja tekemään siihen turvallisia muutoksia.

## HTML-sivujen muutosten tarkistus

Jokaisen HTML-sivun muokkauksen jälkeen tarkista päivitetty sivu kokonaisuutena ennen muutoksen valmistumista. Pelkkä lähdekoodin lukeminen tai onnistunut Pages-rakennus ei riitä sivun käytettävyyden varmistamiseen.

Tarkistuksen tulee kattaa vähintään:

1. Sisältöjen ymmärrettävyys ja vastaavuus dokumentaatioon.
2. HTML-rakenne, otsikkotasot, maamerkit ja kielimääritys.
3. Sisäisten linkkien, navigaation ja RSS-linkkien oikeellisuus.
4. Responsiivinen asettelu sekä 320 CSS-pikselin näkymä.
5. Näppäimistökäyttö, näkyvä fokus, linkkien nimet ja muu olennainen saavutettavuus.
6. Tekninen toiminta: selainkonsolin uudet virheet, resurssien latautuminen ja käyttöliittymän toiminta.

Tee tarkistus julkaistusta tai muuten selaimessa renderöidystä sivusta aina, kun käytettävissä on sopiva selainympäristö. Jos renderöityä näkymää tai selainkonsolia ei voida tarkistaa, kirjaa selvästi, mitkä tarkistukset tehtiin lähdekoodista ja automaattisilla testeillä ja mitkä jäivät tekemättä. Älä väitä sivun ulkoasua tai selaintoimintaa varmennetuksi ilman renderöidyn sivun tarkistusta.

Jos jokin manuaalinen saavutettavuustesti, kuten näppäimistö- tai ruudunlukijatestaus, ei ole toteuttajan käytettävissä olevilla välineillä mahdollinen, se merkitään tekemättömäksi ja siirretään erilliseen backlog-tikettiin. Tällainen testausrajoite ei yksin estä muutoksen tai tiketin hyväksyntää, kun muut soveltuvat tarkistukset on tehty, niiden tulokset on dokumentoitu eikä tiedossa ole korjaamatonta vakavaa saavutettavuusongelmaa. Testaamatonta kohtaa ei saa merkitä läpäistyksi, eikä backlog-merkintä ole näyttö vaatimuksen täyttymisestä. Noudata tarkempaa menettelyä dokumentissa [saavutettavuusperiaatteet](saavutettavuus.md).
