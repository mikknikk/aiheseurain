# Ulkoinen cron-ajastus GitHub Actions -käynnistimellä

## Tarkoitus ja asema

Tämä on vaihtoehtoinen tapa käynnistää instanssin nykyinen jonotarkistustyönkulku ulkoisen palvelimen cron-ajastuksesta. Ulkoinen palvelin lähettää GitHub API:lle `workflow_dispatch`-pyynnön; varsinainen jonon tarkistus ja Aiheseuraimen käsittely tapahtuvat edelleen GitHub Actionsissa.

Tämä on Aiheseuraimen nykyinen ajastusratkaisu. Instanssin `queue-check.yml`-työnkulun GitHub Actions `schedule`-käynnistys on poistettu käytöstä; ulkoinen Linux-palvelin käynnistää työnkulun `workflow_dispatch`-rajapinnan kautta.

## Tiedostot

Ohjelmistorepositorio sisältää:

- `scripts/dispatch_queue_check.sh`: lähettää käynnistyspyynnön GitHub API:lle.
- `scripts/queue-check.env.example`: ympäristötiedoston mallipohja.
- `tests/test_external_cron_trigger.py`: käynnistysskriptin rajapintatestit.

Skripti lukee oletuksena palvelimen tiedoston `/etc/aiheseurain.env`. Varsinaista tokenia tai palvelinkohtaista ympäristötiedostoa ei tallenneta Git-repositorioon. Käynnistyspyyntö välittää `trigger_type=scheduled`-syötteen, jotta ajon lähde kirjautuu Aiheseuraimen ajohistoriaan ajastettuna. Työnkulun käyttöliittymästä tehtävän manuaalisen käynnistyksen oletusarvo on edelleen `manual`.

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
| `GITHUB_WORKFLOW` | Käynnistettävän työnkulkutiedoston nimi | `queue-check.yml` |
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

Asenna ohjelmistorepon skripti esimerkiksi näin:

```bash
sudo install -o root -g root -m 700 \
  /polku/aiheseurain/scripts/dispatch_queue_check.sh \
  /usr/local/bin/aiheseurain-kaynnista.sh
```

Skripti käyttää POSIX-yhteensopivaa `sh`-shelliä sekä Linuxin `stat`-komentoa ja `curl`-komentoa. Bashia ei tarvita. Se tarkistaa pakolliset asetukset ja niiden muodon ennen API-kutsua. Onnistunut GitHubin workflow-dispatch palauttaa HTTP-tilan 204; muu vastaus käsitellään virheenä.

Testaa käsin:

```sh
sudo /usr/local/bin/aiheseurain-kaynnista.sh
```

Tarkista tämän jälkeen instanssirepositorion GitHub Actions -näkymästä, että `Check Aiheseurain task queue` käynnistyi tapahtumalla `workflow_dispatch`.

## Crontab

Lisää ajastus root-käyttäjän crontabiin:

```sh
sudo crontab -e
```

Esimerkiksi nykyistä 15 minuutin rytmiä vastaava rivi:

```cron
*/15 * * * * /usr/local/bin/aiheseurain-kaynnista.sh
```

Cron suorittaa skriptin root-käyttäjänä, jolloin se voi lukea vain rootille sallitun ympäristötiedoston. Tokenia ei kirjoiteta crontab-riville.

Pidä crontabin käynnistysväli yhdenmukaisena instanssin `config/instance.json`-tiedoston `queue_policy.check_interval_minutes`-arvon kanssa. Ohjelmiston validointi ei voi tarkistaa palvelimen crontabia, joten tämä yhteensopivuus on käyttöönoton ylläpitovastuu.

## Käyttöönoton edellytykset ja rajat

- Instanssin `queue-check.yml`-työnkulussa on oltava `workflow_dispatch`-käynnistys.
- Ohjelmistorepon instanssivalidointi edellyttää `workflow_dispatch`-käynnistystä, mutta ei `schedule`-määritystä. Näin ulkoisen cron-ajastuksen käyttämä työnkulku hyväksytään ilman GitHub Actionsin omaa aikataulutettua käynnistystä. Jos `schedule` on käytössä, validointi tarkistaa sen edelleen suhteessa `queue_policy.check_interval_minutes`-arvoon; ilman `schedule`-määritystä tämä tarkistus jätetään pois, koska palvelimen crontabia ei voida lukea GitHub Actionsista.
- GitHub Actions -työnkulun käyttöoikeuksien ja concurrency-asetusten on säilyttävä nykyisen toteutuksen mukaisina.
- Instanssin `queue-check.yml`-työnkulussa ei ole GitHub `schedule`-käynnistystä. Ulkoisen cron-ajastimen tulee olla käytössä, jotta jonotarkistus käynnistyy automaattisesti.
- Ulkoisen palvelimen tehtävä on vain lähettää käynnistyspyyntö. Se ei käsittele tehtäväjonoa eikä kirjoita instanssirepositorioon.
- GitHubin API:n hyväksymä pyyntö ei yksin takaa, että workflow suorittuu onnistuneesti. Suorituksen tila ja virheet tarkistetaan GitHub Actionsista.
- GitHubin concurrency-asetus sarjallistaa saman instanssin työnkulkuja, mutta se ei ole ulkoisen ajastimen virheiden valvontaa. Ajastimen ja palvelimen lokitus sekä hälytykset on järjestettävä erikseen.

## Testaus

Testit ajetaan ohjelmistorepon normaalin Python-testikokonaisuuden yhteydessä. Käynnistysskriptin rajapintatestit käyttävät korvattua `curl`-komentoa eivätkä ota yhteyttä GitHubiin tai tarvitse oikeaa tokenia.
