# Ohjelmistorevision keskitetty hallinta

## Tavoite

Instanssin käytössä oleva yhteinen Aiheseurain-ohjelmistorevisio määritellään yhdessä paikassa:

- `config/software.json` on instanssin kanoninen ohjelmistorevision lähde.
- Arvon on oltava täsmälleen 40 pienaakkosin esitettyä heksadesimaalimerkkiä eli muuttumaton Git commit-SHA.
- Päivityskäytäntö on manuaalinen. Uutta ohjelmistorevisiota ei oteta käyttöön automaattisesti.

Yksittäisen tehtävän `software_revision`- ja `instance_revision`-kentät säilyvät muuttumattomina commit-tunnisteina. Niitä ei johdeta ajon aikana nykyisestä asetuksesta eikä korvata haaranimillä. Tehtävä, toimitus ja kanoninen ajohistoria kuvaavat niiden avulla täsmälleen käytetyn lähtötilan.

## Miksi työnkuluissa näkyy edelleen sama SHA?

GitHub Actionsin uudelleenkäytettävän työnkulun `jobs.<job_id>.uses`-viittaus ratkaistaan työnkulun staattisesta YAML-määrityksestä. Sitä ei voi muodostaa ajon aikana lukemalla `config/software.json`-tiedostoa. Siksi sama ohjelmistorevisio esiintyy teknisesti myös kuuden käynnistävän työnkulun staattisissa viittauksissa:

- `.github/workflows/start-instance.yml` → `instance-start.yml`;
- `.github/workflows/queue-check.yml` → `queue-instance.yml`;
- `.github/workflows/publish-pages.yml` → `publish-pages-instance.yml`;
- `.github/workflows/security-audit.yml` → `security-audit-instance.yml`;
- `.github/workflows/receive-v2.yml` → `receive-v2-instance.yml` (rajattu manuaalinen vastaanotto).
- `.github/workflows/orchestrate-v2.yml` → `orchestrate-v2-instance.yml` (cronin yksi käynnistyspiste; jonotus, vastaanotto ja julkaisu järjestyksessä).

Nämä eivät ole itsenäisiä versioasetuksia. Ne ovat GitHub Actionsin vaatimia staattisia kopioita yhdestä kanonisesta arvosta. Niiden poistaminen kokonaan edellyttäisi käynnistysarkkitehtuurin vaihtamista esimerkiksi paikallisiin työnkulkuihin ja erilliseen checkout-/suoritustoteutukseen. Se kasvattaisi nyt tarpeettomasti muutoksen laajuutta ja muuttaisi testattua oikeus- ja suoritusmallia.

## Käynnistyksen yhtenäinen tarkistus

Käynnistyksen yhteydessä `scripts/validate_software_pin.py` tarkistaa kanonisen `config/software.json`-arvon ja kaikki kuusi instanssirepon kutsuvaa työnkulkua: käynnistys, jonotus, Pages-julkaisu, tietoturva-auditointi, manuaalinen V2-vastaanotto ja V2-orkestrointi. Jokaisesta tarkistetaan sekä staattinen reusable-workflow-`uses`-viittaus että `software_revision`-syöte. Jonotustyönkulun erilliset `workflow_dispatch`-, concurrency- ja käyttöoikeusvaatimukset tarkistetaan tämän lisäksi.

Näin käynnistyksen tarkistus ei enää hyväksy tilannetta, jossa vain käynnistys- ja jonotustyönkulut ovat ajan tasalla mutta jokin muu työnkulku osoittaa vanhaan ohjelmistorevisioon. Yhteispäivitystyökalu ja käynnistyksen tarkistus käyttävät samaa kuuden työnkulun kattavuusluetteloa vastaavaa testattua sopimusta.

## Yhteispäivitys

Kaikki seitsemän tiedostoa päivitetään yhdellä validoidulla komennolla:

```bash
python scripts/update_all_instance_software_pins.py \
  --instance-root ../aiheseuranta \
  --new-revision <40-merkkinen-commit-SHA>
```

Skripti:

1. lukee kanonisen nykyisen arvon `config/software.json`-tiedostosta;
2. vaatii kaikkien kuuden työnkulun staattisten `uses`- ja `software_revision`-arvojen vastaavan nykyistä kanonista arvoa;
3. pysähtyy, jos tiedosto, viittaus tai arvo puuttuu tai on ristiriidassa;
4. muodostaa kaikkien seitsemän tiedoston uudet sisällöt ennen ensimmäistä kirjoitusta;
5. kirjoittaa kaikki muutokset samaan työpuuhun.

Päivitys ei muuta V1:n ajastusta, ulkoista cron-asetusta, promptia tai kohdekeskustelua. Vastaanottotyönkulku säilyy `workflow_dispatch`-käynnisteisenä; yhteispäivitys ei lisää sille ajastusta eikä käynnistä sitä. Se ei käynnistä jonotusta eikä muodosta tehtävää. Uuden revision käyttöönotto tarkistetaan instanssin käynnistysvalidoinnilla sekä erillisellä A16-auditoinnilla. Ohjelmistorevision päivitys estetään, jos aktiivinen tehtäväpyyntö on olemassa.

GitHub Actionsin uudelleenkäytettävä päivitystyönkulku suorittaa skriptin testit, instanssin validoinnit ja tallentaa seitsemän tiedostoa yhteen commit-tallennukseen. Päivitys käyttää tavallista fast-forward-pushia; kilpailutilanteessa se epäonnistuu eikä ylikirjoita uudempaa instanssirevisiota.

## Tehtävän alkuperärevisio ja vastaanottimen nykyinen revisio

Tehtävän `software_revision` ja `instance_revision` kuvaavat tehtävän muodostamishetken muuttumatonta lähdetilaa. Vastaanottimen nykyinen ohjelmistorevisio on erillinen operatiivinen tieto: vanhaa arkistoitua tehtävää ja sen toimitusta voidaan käsitellä uudemmalla vastaanotinohjelmistolla.

Vastaanotto vertaa toimituksen revisioita tehtäväpyynnön ja run-tietueen revisioihin. Näiden kolmen tietueen on oltava keskenään yhtäpitäviä. Vastaanotin ei vertaa historiallista tehtävärevisiota omaan nykyiseen koodirevisioonsa. Tehtävän viittaamien tiedostojen ja niiden sisältöjen alkuperä tarkistetaan tehtävän määrittämistä commit-revisioista. Näin alkuperätarkistus säilyy, mutta ohjelmistopäivitys ei tee aiemmin muodostetusta tehtävästä virheellistä.

## Erilliset revisiot ja tiivisteet

- Git commit-SHA on 40-merkkinen Git-objektin tunniste (tässä käytössä SHA-1).
- Artefaktien ja julkaisusisältöjen SHA-256-tiivisteet ovat eri asia, eikä niitä käytetä commit-revision korvikkeena.
- `software_revision` ja `instance_revision` säilyvät tehtävä- ja toimitussopimuksissa muuttumattomina.
- `updater_revision` yksilöi ohjelmistorevision, josta yhteispäivitystyökalu ja sitä käyttävä työnkulku haetaan. Se on päivitysmekanismin oma käynnistysluottamusraja, ei instanssin aktiivinen ohjelmistoversio.

## Testaus

`tests/test_all_software_pins.py` kattaa kaikkien seitsemän tiedoston yhteispäivityksen sekä vastaanottotyönkulun puuttuvan tai vanhentuneen kiinnityksen, ristiriitaisen tai puuttuvan viittauksen fail-closed-käsittelyn ja idempotenssin. Vanha käynnistys- ja jonotuskiinnityksen validointi säilyy lisäksi käytössä. Testit suoritetaan ohjelmistorepon normaalissa CI-kokonaisuudessa ja päivitystyönkulussa.
