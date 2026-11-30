# Instanssin ohjelmistorevision kiinnityksen tarkistus

## Vastuut

Ohjelmistorepo ylläpitää yhteisen SHA-kiinnityksen tarkistuslogiikan ja sen testit:

- `scripts/validate_software_pin.py`
- `tests/test_software_pin.py`

Instanssirepo sisältää vain tarkistettavat instanssikohtaiset tiedostot:

- `config/software.json`
- `.github/workflows/start-instance.yml`

Instanssirepon käynnistystyönkulku kutsuu ohjelmistorepon uudelleenkäytettävää työnkulkua muuttumattomalla commit-SHA:lla. Uudelleenkäytettävä työnkulku hakee kutsuvan instanssirevision ja saman kiinnitetyn ohjelmistorevision erillisiin hakemistoihin. Se suorittaa yhteisen tarkistuksen ja testit ohjelmistorepon koodista.

## Tarkistettavat ehdot

Tarkistus varmistaa, että:

1. `config/software.json` on odotetun rakenteinen eikä sisällä tuntemattomia kenttiä.
2. Ohjelmistorepositorion tunniste on `mikknikk/aiheseurain`.
3. `software_revision` on 40-merkkinen pienaakkosin esitetty commit-SHA.
4. käynnistystyönkulun `uses`-viittaus kohdistuu täsmälleen tiedostoon `.github/workflows/instance-start.yml` ja samaan SHA:han.
5. käynnistystyönkulun `software_revision`-syöte vastaa JSON-määritystä.
6. käynnissä olevan uudelleenkäytettävän työnkulun syötteenä saatu revisio vastaa JSON-määritystä.

Virheellinen tai ristiriitainen määritys epäonnistuttaa käynnistyksen ennen instanssin perustietojen validointia.

## Ohjelmistorevision päivittäminen

Ohjelmistorevision päivitys tehdään instanssirepossa yhtenä muutoksena:

1. päivitä `config/software.json`-tiedoston `software_revision`;
2. päivitä `.github/workflows/start-instance.yml`-tiedoston `uses`-viittaus samaan SHA:han;
3. päivitä työnkulun `software_revision`-syöte samaan SHA:han;
4. suorita instanssin käynnistystyönkulku ja varmista testien sekä kaikkien validointien onnistuminen.

Yhteistä tarkistusskriptiä tai sen testejä ei kopioida instanssirepoon.
