# Aiheseuraimen jatkokehitysrekisteri

**Versio:** 0.1.4  
**Päiväys:** 5.12.2026  
**Tila:** keskitetty luettelo ensimmäisen version ulkopuolelle tai myöhempään kehitykseen rajatuista ominaisuuksista  
**Ylläpito:** ohjelmistorepositorio `mikknikk/aiheseurain`

## 1. Tarkoitus ja asema

Tämä dokumentti on Aiheseuraimen jatkokehityksen keskitetty rekisteri. Siihen kootaan ominaisuudet, joita ei toteuteta nykyisessä kehitysvaiheessa tai joiden toteutus on nimenomaisesti jätetty myöhempään versioon. Rekisteri auttaa säilyttämään ideat ja hyväksytyt periaatteet yhdessä paikassa ilman, että ensimmäisen version toteutus laajenee huomaamatta.

Rekisteri ei ole toteutuslupa, sitova aikataulu eikä automaattinen työjono. Ominaisuuden kirjaaminen ei yksinään hyväksy sen yksityiskohtaista suunnittelua, priorisointia, toteutusta tai käyttöönottoa. Ennen toteutusta tarkistetaan riippuvuudet ja nykyinen arkkitehtuuri, täsmennetään rajaus ja hyväksymiskriteerit sekä luodaan tarvittavat GitHub-issuet vasta kyseisen työn valmistelun yhteydessä.

Tässä rekisterissä:
- **Hyväksytty periaate** tarkoittaa, että ominaisuuden keskeinen toimintaperiaate on jo hyväksytty, mutta toteutus on myöhempää työtä.
- **Kirjattu tarve** tarkoittaa, että ominaisuus on säilytetty jatkokehityksen mahdollisuutena, mutta tarkempi tarve ja rajaus arvioidaan myöhemmin.
- **Suunniteltava** tarkoittaa, että ennen toteutusta tarvitaan erillinen suunnittelupäätös.

Aihekohtainen arkkitehtuuri- tai tekninen dokumentti voi sisältää ominaisuuden yksityiskohtaiset periaatteet. Tällöin tämä rekisteri on ominaisuuden keskitetty luettelointipaikka ja kyseinen dokumentti sen yksityiskohtainen lähde. Päällekkäisiä, itsenäisesti ylläpidettäviä jatkokehityslistoja ei pidetä muissa dokumenteissa.

## 2. Jatkokehityskohteet

### 2.1 Ulkoiset ilmoitukset

**Tila:** kirjattu tarve; toteutus myöhemmässä vaiheessa.

Aiheseurain voi myöhemmin lähettää ilmoituksia uusista tai päivitetyistä julkaisuista ulkoisiin kanaviin. Ensimmäisinä mahdollisina kanavina säilytetään nimenomaisesti:
- Discord-webhook;
- sähköposti.

Toteutuksen suunnittelussa määritellään vähintään:
- ilmoituksen käynnistävät tapahtumat, esimerkiksi onnistuneesti julkaistu uusi raportti;
- kanavakohtaiset vastaanottajat ja asetukset;
- webhook-osoitteiden, sähköpostipalvelun tunnusten ja muiden salaisuuksien turvallinen säilytys;
- ilmoitusten yksilöinti, duplikaattien esto ja uudelleenyritykset;
- ilmoituksen toimitustilan, virheiden ja viimeisimmän yrityksen näyttäminen Valvomossa.

Ilmoitus lähetetään vasta, kun siihen liittyvä julkaisu on onnistunut ja varmennettu. Ilmoituksen epäonnistuminen ei peruuta eikä muuta jo onnistunutta julkaisua; ilmoitus on julkaisusta erillinen jälkitoimi. Kanavat ja vastaanottajat ovat määrityksiä, eivät ohjelmistoon kovakoodattuja käyttäjäkohtaisia arvoja.

### 2.2 Production-tuotosten vaiheittainen laajentaminen

**Tila:** hyväksytty periaate; toteutus ja tietosopimukset suunniteltava myöhemmin.

Production-tehtävän aiemmin tuotettua ja hyväksyttyä aineistoa voidaan käyttää myöhemmän ajon eksplisiittisenä lähtöaineistona. Laajaa tutkimusta, selvitystä, hakemistoa tai muuta tuotosta voidaan siten kasvattaa useassa ajossa.

- Aiempi tuotosaineisto valitaan myöhemmän ajon syötteeksi eksplisiittisesti; sitä ei päätellä pelkän aiheen tai samankaltaisuuden perusteella.
- Uusi aineisto ja julkaisu säilyttävät jäljitettävän yhteyden lähtöaineistoihin esimerkiksi `derived_from`-viitteillä.
- Uusi ajo erottaa uuden tiedon aiemmin käsitellystä, tuo esiin johtopäätösten muutokset ja perustelee ne.
- Aiemmin julkaistua sisältöä ei ylikirjoiteta. Laajennus julkaistaan uutena versiona tai erillisenä täydennyksenä, joka viittaa aiempaan julkaisuun.
- Alkuperäinen tavoite ja rajaus säilyvät, ellei niitä muuteta erikseen ja jäljitettävästi.

Yksityiskohtainen arkkitehtuuriperiaate on dokumentissa [Yleiskäyttöinen tiedonkeruu ja julkaiseminen](yleiskayttoinen-tiedonkeruu-ja-julkaiseminen.md), kohdassa 5.1. Ominaisuus ei ole nykyisen V2-toteutuksen eikä käynnissä olevan jäkälätutkimuksen vaatimus.

### 2.3 Useiden aiheiden batch-käsittely

**Tila:** kirjattu tarve; suunniteltava.

Myöhemmässä versiossa voidaan arvioida useiden aiheiden tai tehtävien käsittelyä saman ajokerran tai batchin sisällä. Tämä edellyttäisi muun muassa batch-tunnisteita, ajokerran kokonaistiloja, osittaisten onnistumisten käsittelyä ja keskeytyksistä palautumista. Nykyinen yhden tehtävän käynnistys- ja sarjallisuusmalli säilyy, kunnes erillinen suunnitelma hyväksytään.

### 2.4 Tehtäväjonon kehittyneempi priorisointi

**Tila:** kirjattu tarve; suunniteltava.

Yksinkertaisen tehtävävalinnan rinnalle voidaan myöhemmin arvioida monimutkaisempaa jonopisteytystä ja useiden prioriteettitekijöiden optimointia. Ratkaisun on säilytettävä läpinäkyvyys ja reiluus eikä se saa aiheuttaa tarpeetonta monimutkaisuutta.

### 2.5 Osittaisten raporttien täydentäminen

**Tila:** kirjattu tarve; suunniteltava.

Osittaisten raporttien automaattista täydentämistä ja myöhempää uudelleenjulkaisua voidaan arvioida. Toteutus ei saa muuttaa jo julkaistua sisältöä huomaamatta: täydennys tai korjaus julkaistaan uutena jäljitettävänä versiona tai erillisenä täydennyksenä. Aiemman julkaisun muuttumattomuusperiaate säilyy.

### 2.6 Laajempi tunnistautuminen ja vastaanottopalvelu

**Tila:** kirjattu tarve; suunniteltava.

Myöhemmissä versioissa voidaan arvioida käyttäjäkohtaista tunnistamista, HTTPS-vastaanottopalvelua sekä useiden raportintuottajien erillisiä tunnistus- ja käyttöoikeusrajoja. Samassa yhteydessä voidaan arvioida erillisiä GitHub App -identiteettejä, rulesettejä, haarakohtaisia kirjoitusoikeusrajoja ja arkiston append-only-eheyden teknistä vahvistamista. Nämä eivät ole ennalta päätettyjä toteutuksia: niiden tarve arvioidaan uudelleen vain, jos käyttötarkoitus, uhkamalli tai vakavan tuotantokäytön tarve muuttuu. Ratkaisu edellyttää vähimpien oikeuksien periaatetta, salaisuuksien hallintaa ja auditointia. Tämä ei muuta nykyisen V2:n manuaalista aktivointirajausta.

### 2.7 Useat samanaikaiset raportintuottajat tai tehtävät

**Tila:** kirjattu tarve; suunniteltava.

Rinnakkaisuus voidaan ottaa käyttöön vain erillisellä suunnittelupäätöksellä. Suunnittelussa käsitellään vähintään atominen tehtävän varaus, varauksen voimassaolo ja vanheneminen, kaksoiskäsittelyn esto sekä myöhäisten toimitusten turvallinen käsittely alkuperäisen `run_id`-tunnisteen perusteella.

### 2.8 Lähdekattavuuden ja julkaisujen erilliset analytiikkanäkymät

**Tila:** kirjattu tarve; suunniteltava.

Valvomon nykyisiä yhteenvetoja voidaan myöhemmin täydentää erillisillä lähdekattavuuden, julkaisujen ja kehityssuuntien analytiikkanäkymillä. Erilliset mittaristot rakennetaan vain todellisen käyttötarpeen perusteella.

### 2.9 Laaja järjestelmän terveysanalyysi

**Tila:** kirjattu tarve; suunniteltava.

Järjestelmän yleistä terveyttä, toimintavarmuutta ja pitkän aikavälin kehitystä voidaan myöhemmin analysoida nykyisiä operatiivisia tilatietoja laajemmin. Tämä ei korvaa nykyisiä virhe-, ajo- ja julkaisutilojen seurantaa.

### 2.10 GitHub Releases ja semanttisesti versioidut ohjelmistojulkaisut

**Tila:** kirjattu tarve; suunniteltava.

Yhteisen ohjelmiston GitHub Releases -julkaisut, semanttinen versiointi ja niihin perustuva asennus- ja päivitysmalli voidaan arvioida myöhemmässä versiossa. Nykyinen toimintamalli käyttää ohjelmistorepon `main`-haaraa ilman erillistä ohjelmistokiinnitystä. GitHub Releases- ja semanttiseen versiointiin perustuva jakelu voidaan arvioida myöhemmässä versiossa vain, jos nykyinen yksinkertainen `main`-malli osoittautuu riittämättömäksi.

### 2.11 Kehittyneempi virheistä palautuminen ja uudelleenyritysten optimointi

**Tila:** kirjattu tarve; suunniteltava.

Nykyistä rajattua uudelleenyritysmallia voidaan myöhemmin kehittää huomioimaan virheen syy, aiemmat yritykset, odotusajat ja palautumisen turvallisuus. Uudelleenyritys ei saa aiheuttaa kaksoisjulkaisua eikä muuttaa aiempaa kanonista tapahtumahistoriaa.

### 2.12 Valmiiksi koottavat promptikokonaisuudet

**Tila:** kirjattu tarve; suunniteltava.

Yhteisistä ja tehtäväkohtaisista prompteista voidaan myöhemmin muodostaa käyttötarkoituksen mukaisia valmiita promptikokonaisuuksia. Promptien versionhallinta ja käytössä olevien ajastettujen tehtävien muuttumattomuus säilyvät: uuden promptiversion julkaiseminen ei päivitä olemassa olevaa ajastettua tehtävää automaattisesti.

### 2.13 Valvomon tunnistautuminen ja hyväksynnät

**Tila:** hyväksytty myöhemmän version periaate; toteutus suunniteltava.

Ensimmäisessä versiossa Valvomo on vain luku -käyttöliittymä ja muutosehdotukset hyväksytään GitHubissa. Myöhemmässä A19:n mukaisessa vaiheessa voidaan toteuttaa tunnistautuneen käyttäjän mahdollisuus hyväksyä tai hylätä ehdotus Valvomossa. Päätös on tarkistettava palvelinpuolella ja sidottava täsmälleen hyväksyttyyn muutokseen tai revisioon. Laajempi malli kattaa myös julkisen ja rajatun tiedon erottelun, käyttöoikeudet, salaisuuksien hallinnan ja auditointijäljen. Yksityiskohtainen periaate säilyy vaatimusmäärittelyn A19-osiossa.

### 2.14 RSS-historian lukemisen optimointi

**Tila:** kirjattu tarve; suunniteltava vain todellisen suorituskyky- tai kontekstirajan ilmetessä.

Jos RSS-historian koko tai lukemisen kustannus kasvaa ongelmaksi, voidaan arvioida indeksointia, hakupalvelua tai tiivistelmä-/välimuistiratkaisua. Alkuperäinen RSS-historia säilyy tällöinkin vertailun lähteenä; optimointi ei saa muuttaa historiallisia itemeitä.

### 2.16 Hallittu julkaisujen poistaminen

**Tila:** kirjattu tarve; yleinen poistotoiminto ja sen tietosopimukset suunniteltava ennen toteutusta.

Aiheseurainiin tarvitaan hallittu, yleiskäyttöinen toiminto julkisten julkaisujen poistamiseen. Toimintoa ei toteuteta yksittäiseen aiheeseen tai vanhaan hakemistonimeämiseen sidottuna siivousskriptinä.

Keskeiset periaatteet:

- Poistaminen kohdistetaan täsmällisesti yksilöityyn julkaisuun. Poistopyyntö sisältää vähintään aiheen, tehtävätyypin, julkaisun tunnisteen ja polun, perustelun sekä pyynnön ajankohdan ja tekijän.
- Poistaminen ei perustu pelkkään otsikkoon tai epätarkkaan hakuehtoon. Ennen toteutusta tarkistetaan, että kohde vastaa pyyntöä, ettei kyseessä ole uudempi tai korvaava julkaisu ja ettei pyyntöä ole jo käsitelty.
- Poistaminen edellyttää erillistä hyväksyntää. Epäselvä, ristiriitainen tai vanhentunut poistopyyntö keskeytetään turvallisesti.
- Hyväksytty poistopäätös ja sen perustelut kirjataan jäljitettävästi arkisto-haaraan ennen julkisen sisällön muuttamista.
- Julkinen julkaisutiedosto poistetaan main-haarasta normaalin julkaisu- ja Pages-ketjun kautta. Pages-sivuston uudelleenjulkaisun jälkeen poistettu URL tarkistetaan julkisesti; onnistuminen merkitään vasta varmennuksen jälkeen.
- Epäonnistunut tai osittain toteutunut poisto jää turvallisesti uudelleen käsiteltäväksi. Sama poistopyyntö on idempotentti eikä saa johtaa eri lopputuloksiin uusintayrityksissä.
- Poistaminen koskee julkista julkaisuversiota, ei alkuperäisiä toimituksia, ajotietoja, tapahtumahistoriaa, hyväksyntäpäätöksiä eikä Git-historiaa. Arkisto säilyttää tiedon siitä, mitä julkaistiin ja miksi se myöhemmin poistettiin.
- Uuden tai korvaavan julkaisun syntyminen ei automaattisesti poista vanhaa julkaisua. Korvaaminen ja poistaminen ovat erillisiä päätöksiä.

Ensimmäinen käyttötapaus on vanhalla UUID-pohjaisella hakemistorakenteella julkaistujen jäkälätutkimusten poistaminen sen jälkeen, kun uusi nimestä johdettu julkaisu on erikseen tuotettu ja varmennettu. Ennen poistopyyntöjen hyväksymistä vanhat polut luetteloidaan ja tarkistetaan suhteessa uuteen julkaisuun sekä mahdollisiin vanhoihin linkkeihin. Uutta julkaisua ei saa poistaa vanhojen polkujen siivouksen yhteydessä.

Ominaisuuden toteutuksen yhteydessä suunnitellaan poistopyynnön tietomalli ja tilakone, hyväksyntävaltuudet, arkistoinnin ja main-haaran välisen kirjoitusjärjestyksen palautuminen, Pagesin 404-/poistovarmennus, lokitus sekä testit kaksoispyynnöille, virheille ja samanaikaisille muutoksille. Poistotoiminto käyttää Aiheseuraimen yhteistä V2-julkaisuketjua eikä muuta ulkoisen cronin nykyistä rytmiä tai aikavyöhykettä.

### 2.17 Hallittu automaattisesti muodostettujen julkaisu-ID:iden uudelleennimeäminen

**Tila:** kirjattu tarve; tietomalli, viittauskäytännöt ja julkaisuketjun muutokset suunniteltava ennen toteutusta.

Aiheseurainiin tarvitaan hallittu tapa korjata automaattisesti muodostettuun julkaisu-ID:hen tai siitä johdettuun julkaisupolkuun jäänyt kirjoitusvirhe. Toiminto koskee automaattisesti luotuja tunnisteita; se ei saa muuttaa alkuperäisen tutkimuksen otsikkoa, sisältöä tai tehtävän identiteettiä, ellei niitä muuteta erillisellä päätöksellä.

Keskeiset periaatteet:

- Uudelleennimeämispyyntö yksilöi vähintään aiheen, tehtävätyypin, nykyisen julkaisu-ID:n ja polun, tavoitellun uuden ID:n ja polun, perustelun sekä pyynnön tekijän ja ajankohdan.
- Kohde varmennetaan ennen muutosta: nykyisen ID:n on vastattava täsmälleen pyydettyä julkaisua, uuden ID:n ja polun on oltava kelvollisia eikä niillä saa olla toista julkaisua tai muuta ristiriitaista varausta.
- Uudelleennimeäminen edellyttää erillistä hyväksyntää. Epäselvä, ristiriitainen tai vanhentunut pyyntö keskeytetään turvallisesti.
- Uudelleennimeämispäätös, vanha ja uusi tunniste sekä perustelu kirjataan jäljitettävästi arkisto-haaraan ennen julkisen polun muuttamista.
- Julkinen sisältö siirretään tai julkaistaan uudelleen normaalin julkaisu- ja Pages-ketjun kautta. Vanhan URL:n käsittely suunnitellaan erikseen: mahdollisuuksien mukaan siihen tuotetaan pysyvä uudelleenohjaus tai muu yhteensopivuusratkaisu, jotta vanhat linkit eivät katkea huomaamatta.
- Kaikki järjestelmän ylläpitämät aktiiviset viittaukset päivitetään tai niihin lisätään yksiselitteinen vanha–uusi-ID-kytkentä. Historiallisia toimituksia, ajoja, tapahtumia, RSS-itemeitä tai arkistomerkintöjä ei kirjoiteta jälkikäteen uudelleen; niiden yhteys uuteen julkaisuun säilytetään erillisellä uudelleennimeämistapahtumalla.
- Uudelleennimeäminen ei saa ylikirjoittaa olemassa olevaa kohdetta, muuttaa tutkimuksen sisältöä eikä käynnistää uutta tutkimusta. Se on tunnisteen ja julkaisupaikan hallinnollinen korjaus.
- Toiminnon on oltava idempotentti ja turvallisesti uudelleen käynnistettävä. Osittainen epäonnistuminen ei saa jättää järjestelmää tilanteeseen, jossa vanha ja uusi julkaisu näyttävät toisistaan riippumattomilta tutkimuksilta.
- Alkuperäinen Git-historia ja arkistoidut toimitukset säilyvät. Uudelleennimeäminen ei ole julkaisun poistamista; mahdollinen vanhan URL:n poistuminen tai uudelleenohjaus kuuluu samaan hyväksyttyyn muutokseen.

Toteutuksen suunnittelussa ratkaistaan uudelleennimeämistapahtuman tietomalli ja tilakone, hyväksyntävaltuudet, ID:n ja polun validointi, törmäysten esto, viittausten päivitys, vanhojen URL-osoitteiden yhteensopivuus, arkiston ja main-haaran kirjoitusjärjestys, Pages-varmennus sekä palautuminen ja testit. Ominaisuus toteutetaan yleiskäyttöisenä, ei yksittäiseen jäkälätutkimukseen sidottuna korjausskriptinä.

### 2.15 Toimitusten kryptografiset allekirjoitukset ja erilliset tarkistussummat

**Tila:** kirjattu tarve; ehdollinen suunnittelukohde.

Nykyisen toimitusmallin tiedosto-, rakenne-, tunniste- ja tehtäväkohtaiset eheystarkistukset ovat ensisijainen ratkaisu. Kryptografisia allekirjoituksia tai muita erillisiä eheyden varmennusmekanismeja arvioidaan vain, jos muuttuva uhkamalli tai toimituskanava osoittaa niille tarpeen.

## 3. Hallinta ja eteneminen

- Uusi jatkokehityskohde lisätään tähän rekisteriin vasta, kun on päätetty, ettei se kuulu nykyiseen toteutusrajaukseen tai että se on tarkoituksella jätettävä myöhempään vaiheeseen.
- Kohteelle kirjataan vähintään tavoite, tila, tunnetut rajaukset ja tarvittaessa yksityiskohtaisen suunnitteludokumentin linkki.
- Kohteita ei priorisoida tai ajoiteta tässä dokumentissa ilman erillistä päätöstä.
- Ennen toteutustikettien luontia tarkistetaan riippuvuudet, päällekkäisyydet ja kyseisen ominaisuuden ajantasainen arkkitehtuurikuvaus.
- Ominaisuuden toteuttaminen edellyttää erillistä hyväksyntää. Rekisterin päivitys ei muuta ulkoisen cronin nykyistä rytmiä tai aikavyöhykettä, muiden ajoitettujen tehtävien prompteja tai kohdekeskusteluja eikä aktivoi tuottajaa tai vastaanottoa.

## 4. Muutoshistoria

- **0.1.4 – 5.12.2026:** korjattiin vanhentunut kuvaus ohjelmistokiinnityksen säilymisestä; nykyinen `main`-haaraan perustuva malli ei sisällä erillistä kiinnitystä.
- **0.1.3 – 3.12.2026:** lisättiin hallittu, hyväksyntää ja jäljitettävää arkistointia edellyttävä automaattisesti muodostettujen julkaisu-ID:iden uudelleennimeäminen kirjoitusvirheiden korjaamista varten.
- **0.1.2 – 3.12.2026:** lisättiin yleiskäyttöinen, hyväksyntää ja jäljitettävää arkistointia edellyttävä julkaisujen poistotoiminto. Ensimmäiseksi käyttötapaukseksi kirjattiin vanhojen UUID-pohjaisten jäkälätutkimuspolkujen hallittu poistaminen uuden julkaisun varmennuksen jälkeen.
- **0.1.1 – 2.12.2026:** täydennettiin rekisteriä toteutussuunnitelmasta kootuilla RSS-historian optimoinnin, toimitusten kryptografisen varmennuksen ja ehdollisten käyttöoikeus-/haarasuojaratkaisujen kohteilla sekä A19:n Valvomo-hyväksynnällä.
- **0.1.0 – 2.12.2026:** koottiin myöhempään kehitykseen siirretyt ominaisuudet yhteen rekisteriin. Täsmennettiin ulkoisten ilmoitusten Discord-webhook- ja sähköpostikanavat sekä ilmoituksen suhde onnistuneeseen julkaisuun; siirrettiin tuotosten vaiheittaisen laajentamisen periaate keskitetyn rekisterin alle.
