# Aiheseuraimen toteutussuunnitelma

**Päivitetty:** 6.12.2026  
**Tila:** V2-only-toimintamalli on käytössä. Cron-ajo #322 varmisti Muumi- ja Wakaliwood-julkaisuketjun, JSON-kääreen inbox-siivouksen ja terminaaliarkistoinnin; ajo #323 muodosti seuraavan Wakaliwood-tehtävän.

## Tavoite

Aiheseurain on henkilökohtainen, moniaiheinen tiedonkeruu- ja seurantapalvelu. Toteutuksen lähtökohtana on mahdollisimman yksinkertainen ja luotettava yhteinen ohjelmisto, jota voidaan käyttää erillisillä instanssirepositorioilla.

Tämä dokumentti kuvaa nykyisen toteutusmallin ja ohjaa kehitystyötä. Yksityiskohtaiset tietosopimukset, työnkulut ja testit kuvataan niiden omissa dokumenteissa. Aiempi suunnittelu- ja päätöshistoria säilyy Git-historiassa; vanhoja rinnakkaisia suunnitelmia ei ylläpidetä tässä dokumentissa.

## Arkkitehtuuri

### Ohjelmisto ja instanssi

- Ohjelmistorepo: `mikknikk/aiheseurain`. Se sisältää yhteisen koodin, skeemat, testit, promptit, käyttöliittymät ja uudelleenkäytettävät GitHub Actions -työnkulut.
- Instanssirepo: `mikknikk/aiheseuranta`. Se sisältää aiheet, tehtävätyypit, profiilit, lähderekisterin, instanssin asetukset, tehtävä- ja ajotiedot, toimitukset sekä julkaisut.
- Instanssin työnkulut käyttävät ohjelmistorepon `main`-haaraa `@main)-viittauksella. Tehtävän muodostuksessa tallennetaan käytetyn ohjelmistocheckoutin todellinen commit-SHA `software_revision)-arvoksi. Erillistä ohjelmistokiinnitystä ei ylläpidetä.

### Komponentit

Yhteisen ohjelmiston komponentit ovat:

1. `automaatio` – jonotus, vastaanotto, validointi, arkistointi ja julkaisu;
2. `valvomo` – ajotilanteen ja järjestelmän hallintanäkymä;
3. `lukija` – julkaistujen sisältöjen lukeminen;
4. `etusivu` – palvelun yleinen aloitusnäkymä;
5. `kehitysymparisto` – kehitystyön ja sen tilan tukinäkymät.

## Tehtäväelinkaari

Kaikki tehtävät käyttävät yhtä V2-toimintamallia ja yhteistä jonoa:

- `tracking`: toistuva aihekohtainen seuranta;
- `production`: erillinen tutkimus- tai sisällöntuotantotehtävä;
- `maintenance`: järjestelmän, määritysten tai lähderekisterin ylläpito.

Kerrallaan on enintään yksi aktiivinen tehtävä. Aktiivinen tehtävä on `data/producer/tehtava.json), jonoehdokkaat ovat `data/producer/tehtavajono/)-hakemistossa ja run-/tapahtumatiedot ovat `data/producer/runs/{run_id}/)-hakemistossa. Tehtävän muodostamishetken instanssisnapshot ja tehtäväpyynnön viitteet säilyvät muuttumattomina.

V1:n vanhoja runtime-skeemoja, tehtäväpolkuja tai toteutushaaroja ei ylläpidetä.

## Tuottaja ja orkestrointi

ChatGPT:n päivittäinen ajoitettu tehtävä toimii ainoana raportintuottajana. Se lukee aktiivisen tehtävän ja toimittaa koko tuloksen yhtenä JSON-tiedostona instanssin `inbox)-haaraan. Tuottaja tarkistaa valmiin JSON-tiedoston syntaksin, mutta vastaanottaja vastaa kääreen rakenteen, artefaktien, tiivisteiden ja sisällön teknisestä validoinnista. Tuottaja ei kirjoita `main`- tai `arkisto)-haaraan eikä käynnistä vastaanottoa tai julkaisua.

Instanssin ulkoinen Linux-cron käynnistää orkestroinnin 15 minuutin välein `workflow_dispatch)-pyynnöllä. Orkestrointi suorittaa jonotuksen, inbox-vastaanoton, julkaisun ja terminaaliarkistoinnin. GitHub Actionsin omaa `schedule)-ajastusta ei käytetä tähän käsittelyketjuun.

Muumi- ja Wakaliwood-toimitusten käsittelyketju varmennettiin cron-ajossa #322. Se osoitti, että inbox-siivous purkaa yhden tiedoston JSON-kääreen ennen vertailua arkistossa purettuun toimituspakettiin ja poistaa vain täsmälleen varmennetut polut. Sama ajo varmisti Pages-julkaisun ja terminaaliarkistoinnin. Seuraava cron-ajo #323 muodosti uuden Wakaliwood-seurantatehtävän, joka odottaa raportintuottajaa.

## Julkaiseminen

Julkaisukerros käsittelee artefakteja tehtävätyypin ja julkaisukohteen mukaan. Nykyiset HTML- ja RSS-adapterit ovat yhteisen julkaisukerroksen osia.

- RSS-itemin `guid` on täsmälleen UUIDv4-julkaisun tunniste; etuliitteitä tai slug-osia ei sallita.
- RSS-item ei sisällä `link`-elementtiä. Lähdelinkit ovat itemin sisällössä.
- RSS-itemit ja aiemmat julkaisut säilytetään muuttumattomina. Korjaus julkaistaan uutena jäljitettävänä iteminä.
- HTML-julkaisija normalisoi otsikkotasot sivun rakenteeseen sopiviksi. Otsikkotasohyppy ei estä julkaisua; muut sisältö- ja turvallisuustarkistukset säilyvät.

## Kehityksen ja testauksen rajat

Aiheseuraimen ensimmäinen kehitysversio pysyy kehitysvaiheessa koko elinkaarensa ajan, eikä sitä ole tarkoitettu vakavaan tuotantokäyttöön. Haarasuojausta tai erillistä PR-prosessia ei edellytetä nykyisessä kehitysvaiheessa. Hyväksytyt dokumentaatiomuutokset voidaan tehdä suoraan `main`-haaraan.

Jokaisen toteutusmuutoksen yhteydessä lisätään tai päivitetään muutoksen kannalta olennaiset testit. Laajat järjestelmätason testikokonaisuudet, kuten kattava päästä päähän -testaus, palautumistestaus ja tietoturvan kokonaisvarmennus, eivät ole yksittäisten toteutustikettien automaattisia hyväksymisesteitä. Näppäimistö- ja ruudunlukijatestauksen kaltaiset ympäristöriippuvaiset saavutettavuustestit eivät ole ensimmäisen kehitysversion toteutustikettien estäviä vaatimuksia.

## Kanoniset tarkemmat ohjeet

- [Vaatimusmäärittely](vaatimusmaarittely-uudistus.md)
- [V2-only-migraatio](v2-only-migraatio.md)
- [Toteutuksen tehtäväkartta](toteutuksen-tehtavakartta.md)
- [Instanssin määritykset](instance-config.md)
- [Tehtäväpyyntö](task-request.md)
- [Tehtäväjono](task-queue.md)
- [V2-toimitus- ja ajotietosopimukset](v2-toimitus-ja-ajotietosopimukset.md)
- [Tuottajan käynnistys ja elinkaari](v2-tuottajan-kaynnistys-ja-elinkaari.md)
- [Ulkoinen cron](external-cron-trigger.md)
- [Testausohje](testaus.md)
- [Jatkokehitysrekisteri](jatkokehitysrekisteri.md)
