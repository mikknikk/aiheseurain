# Ulkoinen cron ja Aiheseuraimen käsittelykierros

## Tarkoitus ja toimintamalli

Aiheseuraimen ulkoinen Linux-cron on GitHub Actions -orkestroinnin ainoa automaattinen käynnistäjä. ChatGPT-tuottajan erillinen ajoitettu tehtävä käynnistää tutkimus- ja raportointityön. Se käynnistää jokaisella ajastuskerralla yhden käsittelykierroksen. Nykyisessä GitHub-toteutuksessa cron lähettää yhden `workflow_dispatch`-pyynnön instanssirepositorion `.github/workflows/orchestrate-v2.yml`-työnkululle.

Työnkulku kutsuu ohjelmistorepositorion orkestroijaa. Orkestroija suorittaa saman kierroksen sisällä seuraavat vaiheet järjestyksessä:

1. **Jonotarkistus** – tarkistaa tehtäväjonon ja muodostaa enintään yhden tehtävän.
2. **Vastaanotto** – validoi `inbox`-haaran toimitukset, arkistoi ne kanoniseen `arkisto`-haaraan ja poistaa inboxista vain onnistuneesti arkistoidut toimitukset.
3. **Julkaisu** – valmistelee arkistossa hyväksytyt julkaisut, suorittaa A16-tietoturvaportin, julkaisee sisällön `main`-haaraan ja GitHub Pagesiin sekä varmentaa julkisen sisällön.
4. **Terminaaliajojen arkistointi** – siirtää päättyneiden ajojen kanoniset kopiot arkistoon, varmentaa ne ja vapauttaa aktiivisen tehtävän vasta tämän jälkeen.

Nykyisessä toteutuksessa vaiheet on ketjutettu GitHub Actionsin `needs`-riippuvuuksilla. Epäonnistuminen pysäyttää myöhemmät vaiheet; seuraava cron-kerta aloittaa uuden käsittelykierroksen, joka jatkaa tallennetusta tilasta idempotenttien käsittely- ja julkaisusopimusten mukaisesti. Samanaikaiset orkestrointiajot sarjallistetaan, eikä käynnissä olevaa kirjoitusajoa peruta.

**Cronin nykyinen vastuu on rajallinen:** se vain lähettää `workflow_dispatch`-pyynnön. Se ei vielä suorita käsittelylogiikkaa itse. GitHub Actionsin omaa `schedule`-ajastusta ei käytetä.

Operatiivisia tilamuutoksia tai instanssin automaattista validointia ei käynnistetä `push`-, `pull_request`- tai hakemistomuutostapahtumista. Jonotuksen, inbox-vastaanoton, käynnistysvalidoinnin ja instanssin tietoturva-auditoinnin automaattiset muutostriggerit on poistettu. Production-pyyntöjen tai `inbox`-toimitusten lisääminen ei käynnistä erillistä Actions-ajoa, vaan ne käsitellään seuraavalla cron-kierroksella. Instanssin käynnistysvalidointi ja tietoturva-auditointi voidaan tarvittaessa käynnistää manuaalisesti.

Tracking-, production- ja maintenance-määritysten omat `scheduled`-käynnistykset toteutetaan jonotuksen kautta: ulkoinen cron käynnistää orkestroijan, ja jonotarkistus arvioi tehtävien erääntymisen ja käsittelee myös ihmiskäyttäjän erikseen tallentamat production-manuaalipyynnöt. Instanssin käynnistysvalidointi hylkää GitHub Actionsin `schedule`-triggerin jonotustyönkulussa, jotta rinnakkaista ajastuslähdettä ei voi ottaa vahingossa käyttöön. Ohjelmistorepositorion Dependabotin viikoittainen riippuvuuspäivitysten tarkistus on tästä erillinen ylläpitopalvelu, ei Aiheseuraimen ajoketjun ajastus.

**Tuottajan rajaus:** orkestroija ei suorita tutkimus- tai raporttituotantoa. V2-tuottajalle ei ole tässä toteutuksessa automaattisesti käynnistettävää Actions-ajuria. Tuottajan on edelleen tuotettava toimitus erillisen sovitun tuottajakanavan kautta; orkestroija vastaanottaa sen seuraavalla cron-kierroksella. Tämä muutos automatisoi työnkulkujen käynnistyksen, ei itse sisällöntuotantoa.

## Suoritusympäristön ja käsittelylogiikan erottaminen

Käsittelylogiikan tulee pysyä suoritusympäristöstä riippumattomissa Python-ohjelmissa (`scripts/`). GitHub Actions -työnkulkujen tehtävä on nykyisin valmistella suoritusympäristö, hakea tarvittavat haarat, asentaa riippuvuudet, kutsua ohjelmia ja julkaista niiden muodostamat Git-muutokset. Liiketoimintasääntöjä ei pidä toteuttaa YAML-työnkulkujen shell-lohkoissa, jos ne voidaan toteuttaa ja testata ohjelmiston skripteinä.

Nykyinen toteutus ei vielä ole GitHub Actionsista riippumaton: cron käynnistää Actionsin, ja Actions suorittaa käsittelyohjelmat. Erilliselle palvelimelle siirtyminen edellyttää erillistä suoritusajuria, joka toteuttaa haarojen noudon, käsittelyvaiheiden järjestyksen, lukituksen/sarjallistamisen, CAS-suojatut Git-kirjoitukset, lokituksen ja virheestä jatkamisen. Tätä siirtoa ei ole tehty tällä muutoksella. Tavoitteena on, että samaa `scripts/`-logiikkaa voidaan kutsua sekä nykyisestä Actions-sovittimesta että myöhemmästä palvelinajurista.

## Tiedostot

Ohjelmistorepositorio sisältää:

- `scripts/dispatch_queue_check.sh`: lähettää yhden käynnistyspyynnön orkestroijalle.
- `scripts/queue-check.env.example`: ympäristötiedoston mallipohjan.
- `tests/test_external_cron_trigger.py`: varmistaa, että skripti lähettää täsmälleen yhden dispatch-pyynnön.
- `.github/workflows/orchestrate-v2-instance.yml`: jonotuksen, vastaanoton ja julkaisun uudelleenkäytettävä orkestrointi.

Instanssirepositoriossa on:

- `.github/workflows/orchestrate-v2.yml`: manuaalisesti käynnistettävä ohut kutsutyönkulku, joka käyttää ohjelmistorepon `main`-haaraa.

Skripti lukee oletuksena palvelimen tiedoston `/etc/aiheseurain.env`. Varsinaista tokenia tai palvelinkohtaista ympäristötiedostoa ei tallenneta Git-repositorioon.

## GitHub-tunniste

Luo GitHubissa fine-grained personal access token, jonka:

- Repository access on rajattu vain käynnistettävään instanssirepositorioon.
- Repository permissions sisältää vain tarvittavan `Actions: Read and write` -oikeuden.

Tokenia ei saa tallentaa repositorioon, komentorivin komentohistoriaan, crontabiin eikä lokiin. Tokenin voimassaoloaika kannattaa rajata ja sen uusiminen dokumentoida palvelimen ylläpito-ohjeeseen.

## Ympäristötiedoston asentaminen

Kopioi mallipohja palvelimelle esimerkiksi näin:

```sh
sudo install -o root -g root -m 600 /polku/aiheseurain/scripts/queue-check.env.example /etc/aiheseurain.env
sudo nano /etc/aiheseurain.env
```

Aseta vähintään seuraavat arvot:

| Muuttuja | Merkitys | Esimerkki |
|---|---|---|
| `GITHUB_TOKEN` | Fine-grained token | palvelimella luotu salainen arvo |
| `GITHUB_REPOSITORY` | Instanssirepositorio muodossa omistaja/nimi | `mikknikk/aiheseuranta` |
| `GITHUB_WORKFLOW` | Yhden käynnistettävän työnkulkutiedoston nimi | `orchestrate-v2.yml` |
| `GITHUB_BRANCH` | Työnkulun käynnistävä haara | `main` |
| `GITHUB_API_URL` | GitHub API:n perusosoite | `https://api.github.com` |

GitHub Enterprise Server -ympäristössä API-osoite voi olla esimerkiksi palvelimen oma `https://...`-osoite, jonka lopussa on `/api/v3`.

Varmista oikeudet:

```bash
sudo chown root:root /etc/aiheseurain.env
sudo chmod 600 /etc/aiheseurain.env
```

Käynnistysskripti tarkistaa, ettei ympäristötiedostolla ole ryhmän tai muiden käyttäjien käyttöoikeuksia. Tiedosto sisältää POSIX shell -muuttujamäärityksiä ja se luetaan `.`-komennolla: sen sisältöä saa muokata vain luotettu ylläpitäjä.

## Käynnistysskriptin asentaminen

Asenna ohjelmistorepon päivitetty skripti palvelimelle:

```bash
sudo install -o root -g root -m 700 \
  /polku/aiheseurain/scripts/dispatch_queue_check.sh \
  /usr/local/bin/aiheseurain-kaynnista.sh
```

Skripti käyttää POSIX-yhteensopivaa `sh`-shelliä sekä Linuxin `stat`- ja `curl`-komentoja. Bashia ei tarvita. Se tarkistaa pakolliset asetukset ja niiden muodon ennen API-kutsua. Onnistunut GitHubin workflow-dispatch palauttaa HTTP-tilan 204; muu vastaus käsitellään virheenä. Token välitetään curlille vain tilapäisen, rajatuin oikeuksin luodun otsaketiedoston kautta, eikä sitä tulosteta lokiin.

Testaa käsin:

```sh
sudo /usr/local/bin/aiheseurain-kaynnista.sh
```

Tarkista instanssirepositorion GitHub Actions -näkymästä, että yksi `Aiheseurain V2 orchestration` -ajo käynnistyi tapahtumalla `workflow_dispatch`. Sen jobeista tulee näkyä jonotus, vastaanotto ja julkaisu tässä järjestyksessä.

## Crontab

Nykyinen 15 minuutin rytmi säilytetään. Cron käynnistää samalla skriptillä yhden orkestrointityönkulun:

```cron
*/15 * * * * /usr/local/bin/aiheseurain-kaynnista.sh
```

Cron suorittaa skriptin root-käyttäjänä, jolloin se voi lukea vain rootille sallitun ympäristötiedoston. Tokenia ei kirjoiteta crontab-riville.

Pidä crontabin käynnistysväli yhdenmukaisena instanssin `config/instance.json`-tiedoston `queue_policy.check_interval_minutes`-arvon kanssa. Ohjelmiston validointi ei voi tarkistaa palvelimen crontabia, joten tämä yhteensopivuus on käyttöönoton ylläpitovastuu.

## Käyttöönoton edellytykset ja rajat

- Instanssin `orchestrate-v2.yml`-työnkulussa on oltava `workflow_dispatch`-käynnistys ja yhteisen ohjelmiston kutsussa `@main`-viittaus.
- Orkestroija ja sen kutsumat komponenttityönkulut hakevat ohjelmiston `main`-haarasta; käytetty tarkka revisio kirjataan automaattisesti ajotietoihin.
- Jonotuksen, vastaanoton ja Pages-julkaisun komponenttityönkulut pysyvät `workflow_call`-käynnisteisinä. Niitä ei tarvitse dispatchata erikseen eikä niille lisätä `schedule`-käynnistystä.
- Orkestroijan concurrency-ryhmä estää saman instanssin rinnakkaiset cron-ajot. Käynnissä olevaa ajoa ei peruta.
- V2-only-migraatio ei muuta ulkoisen cronin nykyistä 15 minuutin rytmiä tai palvelimen aikavyöhykettä. Kaikki tehtäväluokat käsitellään samalla V2-orkestroinnilla.
- Erilliset `queue-check.yml`, `receive-v2.yml` ja `publish-pages.yml` -työnkulut säilyvät tarvittaessa manuaalista diagnostiikkaa ja rajattuja ajoja varten. Niitä ei käynnistetä hakemistomuutoksista. Varsinaisen normaalin käsittelykierroksen käynnistää ulkoinen cron.
- GitHubin API:n hyväksymä pyyntö ei yksin takaa, että koko orkestrointi suorittuu onnistuneesti. Ajon lopputulos tarkistetaan GitHub Actionsista.
- Tyhjä inbox tai julkaisujono päättyy turvallisena no-op-ajona. Julkaisun skeema- tai A16-tarkistusvirhe pysäyttää julkaisun; orkestrointi ei ohita validointeja.
- Cron-skripti ei odota Actions-ajon valmistumista. Nykyisessä toteutuksessa GitHub Actions vastaa vaiheiden järjestyksestä ja tuloksista; seuraava cron-kerta ei peru aiempaa ajoa.
- Hakemistomuutokset eivät käynnistä jonotusta tai inbox-vastaanottoa. Uudet pyynnöt ja toimitukset odottavat seuraavaa ulkoisen cronin käsittelykierrosta.
- Vain käsittelylogiikan Python-ohjelmat ovat tavoiteltu siirrettävä osa. Actions-ympäristön korvaaminen palvelinajurilla on erillinen myöhempi toteutustyö.

## Testaus

Skriptin rajapintatestit korvaavat `curl`-komennon testiversiolla eivätkä ota yhteyttä GitHubiin tai tarvitse oikeaa tokenia. Testi varmistaa yhden dispatch-pyynnön, oikean workflow-polun, oikean branchin sekä sen, ettei token päädy curl-argumentteihin tai lokiin. Orkestroinnin työnkulkutesti varmistaa jobien riippuvuusjärjestyksen, main-haaran käytön, todellisen ohjelmistorevision kirjaamisen ja käyttöoikeudet ja rinnakkaisajojen eston.
