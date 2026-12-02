# Instanssin ohjelmistorevision kiinnityksen tarkistus

## Kanoninen lähde ja vastuut

Instanssin aktiivisen yhteisen ohjelmistorevision kanoninen arvo on `config/software.json`-tiedoston `software_revision`. Sen on oltava 40-merkkinen pienaakkosin esitetty Git commit-SHA.

GitHub Actions edellyttää staattista `uses`-viittausta uudelleenkäytettävään työnkulkuun. Siksi sama SHA esiintyy myös neljän instanssityönkulun viittauksissa:

- `.github/workflows/start-instance.yml`;
- `.github/workflows/queue-check.yml`;
- `.github/workflows/publish-pages.yml`;
- `.github/workflows/security-audit.yml`.

Näitä ei ylläpidetä erillisinä versionlähteinä. Ne ovat kanonisen arvon teknisiä kopioita. Kaikkien viittausten yhteispäivitys ja fail-closed-tarkistus tehdään ohjelmistorepon skriptillä `scripts/update_all_instance_software_pins.py`. Arkkitehtuurin perustelu ja käyttöohje ovat dokumentissa [Ohjelmistorevision keskitetty hallinta](software-revision-management.md).

## Tarkistettavat ehdot

Yhteispäivitysskripti varmistaa, että:

1. `config/software.json` on kelvollinen ja sisältää nykyisen 40-merkkisen commit-SHA:n;
2. jokainen neljästä käynnistävästä työnkulusta sisältää täsmälleen yhden odotetun ohjelmistorepon ja reusable-workflow-polun `uses`-viittauksen;
3. kunkin työnkulun `software_revision`-syöte vastaa täsmälleen nykyistä kanonista SHA:ta;
4. kaikki tiedostot voidaan lukea ja validoida ennen ensimmäistä kirjoitusta.

Puuttuva tiedosto, väärä polku, ylimääräinen tai puuttuva viittaus tai vanhentunut SHA pysäyttää päivityksen. Skripti ei arvaa eikä korjaa lähtötilan ristiriitoja automaattisesti.

Käynnistystyönkulku suorittaa lisäksi `scripts/validate_software_pin.py`-tarkistuksen, joka varmistaa kaikkien kuuden käynnistävän työnkulun vastaavuuden sekä sen, että käytössä oleva reusable workflow -revisio vastaa kanonista arvoa.

## Ohjelmistorevision päivittäminen

Käytä yhteistä päivitystyönkulkua tai suorita sen käyttämä komento:

```bash
python scripts/update_all_instance_software_pins.py \
  --instance-root ../aiheseuranta \
  --new-revision <40-merkkinen-commit-SHA>
```

Päivitys on manuaalinen. Se estetään, jos instanssissa on aktiivinen tehtäväpyyntö. Kaikki viisi tiedostoa tallennetaan yhteen commit-tallennukseen tavallisella fast-forward-pushilla. Kilpailutilanne hylätään; pakotettua pushia ei käytetä.

V1:n ajastusta, ulkoista cronia, prompteja tai kohdekeskustelua ei muuteta. Päivitys ei käynnistä jonotusta eikä aktivoi V2:n tuottajaa tai vastaanottoa.

## Tehtäväkohtaiset revisiot

Tehtäväpyynnön ja toimituksen `software_revision`- ja `instance_revision`-arvot säilyvät muuttumattomina lähtörevisioina. Niitä ei päivitetä, vaikka instanssin tuleva ohjelmistorevisio vaihtuu. Näin aiempi suoritus pysyy jäljitettävänä ja toistettavana.
