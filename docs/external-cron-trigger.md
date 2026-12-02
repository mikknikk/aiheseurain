# Ulkoinen cron-ajastus GitHub Actions -käynnistimellä

## Tarkoitus ja asema

Tämä on Aiheseuraimen käytössä oleva tapa käynnistää instanssin jonotarkistustyönkulku ulkoisen palvelimen cron-ajastuksesta. Ulkoinen palvelin lähettää GitHub API:lle `workflow_dispatch`-pyynnön; varsinainen jonon tarkistus ja Aiheseuraimen käsittely tapahtuvat edelleen GitHub Actionsissa.

Tämä on Aiheseuraimen nykyinen ajastusratkaisu. Ulkoinen Linux-palvelin käynnistää samalla cron-ajolla ensin `queue-check.yml`-työnkulun ja sen jälkeen `publish-pages.yml`-työnkulun `workflow_dispatch`-rajapinnan kautta. GitHub Actionsin omaa `schedule`-ajastusta ei käytetä kummassakaan.

## Tiedostot

Ohjelmistorepositorio sisältää:

- `scripts/dispatch_queue_check.sh`: lähettää käynnistyspyynnöt ensin jonotarkistukselle ja sitten hyväksytyn sisällön Pages-julkaisulle.
- `scripts/queue-check.env.example`: ympäristötiedoston mallipohja.
- `tests/test_external_cron_trigger.py`: käynnistysskriptin rajapintatestit.

Skripti lukee oletuksena palvelimen tiedoston `/etc/aiheseurain.env`. Varsinaista tokenia tai palvelinkohtaista ympäristötiedostoa ei tallenneta Git-repositorioon. Käynnistyspyyntö välittää `trigger_type=scheduled`-syötteen, jotta ajon lähde kirjautuu Aiheseuraimen ajohistoriaan ajastettuna. Jonotarkistuksen käyttöliittymästä tehtävän manuaalisen käynnistyksen oletusarvo on edelleen `manual`. Pages-julkaisun ulkoinen ajastinkutsu asettaa `confirm_publication=true`; tämä vahvistaa vain julkaisutyön käynnistämisen, eikä ohita arkistoon tallennettua sisällön hyväksyntää.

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
| `GITHUB_WORKFLOW` | Jonotarkistuksen työnkulkutiedoston nimi | `queue-check.yml` |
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

Tarkista tämän jälkeen instanssirepositorion GitHub Actions -näkymästä, että sekä `Check Aiheseurain task queue` että `Publish approved V2 content to GitHub Pages` käynnistyivät tapahtumalla `workflow_dispatch`.

## Crontab

Lisää ajastus root-käyttäjän crontabiin:

```sh
sudo crontab -e
```

Nykyinen 15 minuutin rytmi käynnistää samalla skriptillä molemmat työnkulut:

```cron
*/15 * * * * /usr/local/bin/aiheseurain-kaynnista.sh
```

Cron suorittaa skriptin root-käyttäjänä, jolloin se voi lukea vain rootille sallitun ympäristötiedoston. Tokenia ei kirjoiteta crontab-riville.

Pidä crontabin käynnistysväli yhdenmukaisena instanssin `config/instance.json`-tiedoston `queue_policy.check_interval_minutes`-arvon kanssa. Ohjelmiston validointi ei voi tarkistaa palvelimen crontabia, joten tämä yhteensopivuus on käyttöönoton ylläpitovastuu.

## Käyttöönoton edellytykset ja rajat

- Instanssin `queue-check.yml`-työnkulussa on oltava `workflow_dispatch`-käynnistys.
- Ohjelmistorepon instanssivalidointi edellyttää `workflow_dispatch`-käynnistystä, mutta ei `schedule`-määritystä. Näin ulkoisen cron-ajastuksen käyttämä työnkulku hyväksytään ilman GitHub Actionsin omaa aikataulutettua käynnistystä. Jos `schedule` on käytössä, validointi tarkistaa sen edelleen suhteessa `queue_policy.check_interval_minutes`-arvoon; ilman `schedule`-määritystä tämä tarkistus jätetään pois, koska palvelimen crontabia ei voida lukea GitHub Actionsista.
- GitHub Actions -työnkulun käyttöoikeuksien ja concurrency-asetusten on säilyttävä nykyisen toteutuksen mukaisina.
- Instanssin `queue-check.yml`- ja `publish-pages.yml`-työnkuluissa ei ole GitHub `schedule`-käynnistystä. Ulkoisen cron-ajastimen tulee olla käytössä, jotta jonotarkistus ja hyväksytyn sisällön julkaisupyyntö käynnistyvät automaattisesti.
- Ulkoisen palvelimen tehtävä on vain lähettää kaksi käynnistyspyyntöä. Se ei käsittele tehtäväjonoa, tarkista julkaistavaa sisältöä eikä kirjoita instanssirepositorioon.
- GitHubin API:n hyväksymä pyyntö ei yksin takaa, että workflow suorittuu onnistuneesti. Suorituksen tila ja virheet tarkistetaan GitHub Actionsista.
- GitHubin concurrency-asetus sarjallistaa saman instanssin työnkulkuja, mutta se ei ole ulkoisen ajastimen virheiden valvontaa. Ajastimen ja palvelimen lokitus sekä hälytykset on järjestettävä erikseen.

## Testaus

Testit ajetaan ohjelmistorepon normaalin Python-testikokonaisuuden yhteydessä. Käynnistysskriptin rajapintatestit käyttävät korvattua `curl`-komentoa eivätkä ota yhteyttä GitHubiin tai tarvitse oikeaa tokenia.


## Pages-julkaisun automaattinen käynnistys

Sama ulkoinen cron-ajastus käynnistää 15 minuutin välein molemmat työnkulut tässä järjestyksessä:

1. `queue-check.yml` syötteellä `trigger_type=scheduled`.
2. `publish-pages.yml` syötteellä `confirm_publication=true`.

Pages-työnkulun vahvistussyöte sallii automaattisen käynnistyksen, mutta varsinainen julkaisu rajoittuu edelleen kanoniseen arkistoon hyväksyttyihin ja julkaistavaksi pyydettyihin aineistoihin. Tyhjä jono päättyy ilman kirjoituksia tai Pages-deployta. Manuaalinen `workflow_dispatch` säilyy erillisenä ja vaatii saman vahvistuksen.

Skriptin ohjelmistorepositoriossa oleva versio on asennettava palvelimelle uudelleen, jotta ulkoinen palvelin alkaa lähettää myös Pages-käynnistyspyynnön. Asennus korvaa vain `/usr/local/bin/aiheseurain-kaynnista.sh`-skriptin; `/etc/aiheseurain.env`, token ja crontab-rivi säilyvät ennallaan.
