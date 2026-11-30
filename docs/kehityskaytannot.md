# Kehityskäytännöt

Tämä dokumentti määrittää repositorion dokumentaation, skriptien ja muun ylläpitokoodin kirjoittamisen vähimmäiskäytännöt.

## Muutoshistoria

- **30.11.2026:** päivitettiin ensimmäisen version kehitysvaiheen ja haarasuojauksen rajaus; poistettiin vanhentuneet automaatiokäsikirjaesimerkit ja kuvattiin promptien nykyinen versionhallintamalli. Korvattiin viittaus poistuneeseen esimerkkiskriptiin yleisellä kommentointiperiaatteella.

## Dokumentaation luokat ja kirjoitustavat

Dokumentin rakenne valitaan ensisijaisesti sen käyttötarkoituksen mukaan. Kaikkia tiedostoja ei pidä muotoilla samalla tavalla.

### Ihmiselle tarkoitetut dokumentit

Esimerkiksi README, kehityssuunnitelmat, tehtävälistat ja käyttöä selittävät ohjeet.

- Käytä kuvaavaa pääotsikkoa (`#`) ja loogista alaotsikkohierarkiaa.
- Jaa sisältö aihekokonaisuuksiin; suosi lyhyitä kappaleita ja käytä luetteloita vaiheisiin tai rinnakkaisiin asioihin.
- Käytä taulukkoa vain, kun tieto on aidosti vertailtavaa tai muuten taulukkomuotoista.
- Lisää pitkään dokumenttiin sisällysluettelo tai muu navigointitapa, jos se helpottaa olennaisesti löytämistä.

### Automaatioiden ohjeet ja promptit

Aiheseuraimen ensimmäisen version käynnistys- ja tuottajaohjeet versioidaan `prompts/`-hakemistossa. Promptien tyypit, rekisteri, tiedostorakenne ja käyttöönoton vahvistus kuvataan dokumentissa [promptien versionhallinta](../prompts/README.md). Vanhoja, aiemmasta järjestelmästä periytyviä automaatiokäsikirjoja ei pidetä uuden järjestelmän aktiivisina ohjeina.

- Kirjoita koneellisesti käytettävät promptit kopioitavana raakatekstinä `.txt`-tiedostoihin ilman Markdown-otsikoita tai selityksiä.
- Pidä yleinen tuottajan toimintamalli erillään käynnistysmekanismista ja aihe-/tehtävätyyppikohtaisista määrityksistä.
- Älä ylikirjoita julkaistua promptiversiota; luo uusi versiotiedosto ja päivitä rekisteri.
- GitHubissa tehty promptimuutos ei muuta käytössä olevia ajastettuja tehtäviä. Niiden asetuksia muutetaan vain erillisellä käyttäjän luvalla.

### Seuranta- ja tekniset dokumentit

Esimerkiksi tapahtumalokit, tietomallien kuvaukset ja lähderekisterien dokumentaatio.

- Valitse esitysmuoto tiedon rakenteen mukaan. Taulukot sopivat vertailuihin ja kenttäkuvauksiin, mutta tapahtumaloki voi olla selkeämpi aikajärjestyksessä.
- Älä kopioi Markdowniin tietoa, jonka koneellisesti ylläpidettävä ensisijainen lähde on JSON- tai skeematiedosto.
- Kerro, mikä on tiedon ensisijainen lähde ja miten sitä ylläpidetään.

### Ajastettujen automaatioiden ja tuottajien promptit

Aiheseuraimen käynnistys- ja tuottajapromptien kanoniset, muuttumattomina versioidut `.txt`-tekstit säilytetään repositorion `prompts/`-hakemistossa. Hakemiston rakenne, yhteinen rekisteri ja käyttöönoton menettely kuvataan dokumentissa [promptien versionhallinta](../prompts/README.md).

- Käynnistyspromptit tallennetaan polkuun `prompts/startup/<prompt_id>/v<version>.txt` ja tuottajapromptit polkuun `prompts/producer/<prompt_id>/v<version>.txt`.
- Jokaisella promptilla on pysyvä `prompt_id`, tyyppi, käyttötarkoitus, yhteensopivuustiedot ja semanttinen versio. `prompt_id` ei ole sama asia kuin ajastetun tehtävän `task_id`.
- Ylläpidä molempien promptityyppien metatietoja yhteisessä `prompts/registry.json`-tiedostossa. Käynnistyspromptin ChatGPT:ssä käyttöön otettu versio ja täsmäytyksen ajankohta kirjataan erikseen. Tuottajapromptin käyttöversio määräytyy tehtäväpyynnön muuttumattoman `software_revision`-arvon perusteella.
- `.txt`-tiedosto sisältää vain kopioitavan promptitekstin. Älä lisää siihen Markdown-otsikoita tai selityksiä.
- Älä koskaan ylikirjoita julkaistua promptiversiota. Luo jokainen uusi versio uutena tiedostona.
- GitHubissa tehty muutos ei päivitä ChatGPT:n ajastetun tehtävän asetuksia. Niiden muuttaminen edellyttää käyttäjän nimenomaista lupaa; ajastusta, aikavyöhykettä tai kohdekeskustelua ei muuteta ilman erillistä valtuutusta.
- Käynnistyspromptin ajon alussa tarkistetaan `prompt_id`, versio ja käyttöönoton tila. Tuottajaprompti haetaan täsmälleen tehtävän ilmoittamasta `software_revision`-revisiosta.
- Tehtävätyypin, profiilien ja aiheiden ohjeet säilyvät omissa määritystiedostoissaan. Niitä ei kopioida yhteisiin prompteihin.
- Myöhemmin voidaan muodostaa koottuja tuottajakohtaisia promptikokonaisuuksia, mutta niiden lähdeversiot on yksilöitävä eikä käsin ylläpidettävää rinnakkaista totuutta luoda.

Vanhoja dokumentteja ei muotoilla automaattisesti tämän käytäntömuutoksen yhteydessä. Niitä uudistetaan asteittain, jotta ohjeiden merkitys tai koneellisesti tulkittavat osat eivät muutu vahingossa.

## GitHub Issues -kehitystehtävien labelit

Aiheseuraimen kehitystehtävät tallennetaan GitHub Issues -tehtävinä. GitHub Project **Aiheseurain** näyttää kehitystehtävät. Issue-labelit ovat tehtävien tilan, prioriteetin ja komponentin ensisijainen tietolähde. Status-, Priority- ja Component-kentät synkronoidaan Projectiin automaattisesti. Käytä uusissa tehtävissä ja tehtäviä päivitettäessä seuraavaa kolmen luokan mallia; komponenttien kanoninen joukko on sama viiden vaihtoehdon joukko, jota Projectin asetukset ja synkronointitoteutus käyttävät. Katso [Project-synkronoinnin ohje](github-project-synkronointi.md).

Jokaisella kehitystehtävällä tulee olla yksi label kustakin luokasta:

| Luokka | Labelit | Merkitys |
|---|---|---|
| Komponentti | `component:automaatio`, `component:valvomo`, `component:lukija`, `component:etusivu`, `component:kehitysymparisto` | Mihin Aiheseuraimen komponenttiin tehtävä kuuluu |
| Prioriteetti | `priority:P0`, `priority:P1`, `priority:P2`, `priority:P3` | Tehtävän prioriteetti |
| Tila | `status:backlog`, `status:ready-for-development`, `status:in-progress`, `status:done` | Tehtävän etenemisen tila |

Säännöt:

- Käytä täsmälleen yllä olevia labelien nimiä. Etuliitteet ovat osa labelia.
- Valitse yksi komponenttilabel, yksi prioriteettilabel ja yksi tilalabel. Älä lisää samasta luokasta useita keskenään ristiriitaisia labeleita.
- Päivitä tilalabelia tehtävän edetessä. Älä käytä vanhoja tilalabeleita kuten `tila:backlog`, `tila:ready`, `tila:in-progress` tai `tila:done`.
- Älä käytä vanhaa `aihe:`-labelperhettä komponentin merkitsemiseen äläkä irrallisia `P0`–`P3`-labeleita prioriteetin merkitsemiseen.
- Uusi komponenttilabel lisätään tähän luetteloon ja Project-synkronoinnin käytäntöihin koordinoidusti. Yleinen `component:`-etuliite mahdollistaa komponenttien tunnistamisen.
- GitHub Projectin Status-, Priority- ja Component-kentät johdetaan issue-labeleista niiden kenttä- ja vaihtoehto-ID-tunnisteiden avulla. Komponenttien viiden vaihtoehdon joukko on määritelty Projectin asetustiedostossa ja synkronoinnin testikattavuudessa. Näkyvien nimien muuttaminen ei edellytä koodimuutosta; kentän tai vaihtoehdon uudelleenluonti edellyttää ID-määrityksen päivittämistä. Suljetun issuen tilalabeli tulee silti päivittää asianmukaisesti muotoon `status:done`.

Tätä label-mallia noudatetaan kaikessa uudessa kehitystyössä, tehtävien luonnissa ja olemassa olevien tehtävien päivityksissä. Vanhoja labeleita ei pidä käyttää uusissa tehtävissä.

## GitHub-haarasuojauksen rajaus ensimmäisessä versiossa

Ensimmäinen versio pysyy kehitysvaiheessa koko elinkaarensa ajan eikä sitä oteta vakavaan tuotantokäyttöön. Haarasuojausta ei oteta käyttöön ensimmäisessä versiossa. Suorat kehitysvaiheen kirjoitukset sallitaan käyttäjän valtuutuksella. Pull Request -menettelyä voidaan käyttää vapaaehtoisesti katselmointiin ja ihmisen hyväksyntään, mutta hyväksyntää tai CI-tarkistuksia ei pakoteta GitHubin haarasäännöillä.

Haarasuojauksen puuttuminen ei poista CI-tarkistuksia, testejä, dokumentaation laaduntarkistuksia tai julkaisukohtaisia validointeja. Tarkistusten todelliset tulokset on käsiteltävä niiden määriteltyjen sääntöjen mukaisesti. Haarasuojaus ja vahvemmat tekniset oikeusrajat voidaan arvioida myöhemmässä versiossa, jos käyttötarkoitus muuttuu vakavaksi tuotantokäytöksi.

## Markdown-dokumentaation automaattinen laaduntarkistus

README.md-tiedoston ja docs/-hakemiston Markdown-dokumentit tarkistetaan GitHub Actionsissa. Tarkistus varmistaa yhden H1-pääotsikon, loogisen otsikkohierarkian, versionumeromerkinnän yksikertaisuuden, saman sisältöosion kopioitumisen, README:n versionumeroviittaukset sekä sisäisten linkkien kohteet ja otsikkoankkurit.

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
