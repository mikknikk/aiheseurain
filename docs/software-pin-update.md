# Instanssin ohjelmistorevision hallittu päivitys

## Tarkoitus

Instanssirepon yhteisen ohjelmiston revisio on valittava tarkoituksella. Sama SHA esiintyy kolmessa kohdassa:

- config/software.json on kanoninen revision määritys.
- .github/workflows/start-instance.yml kiinnittää uudelleenkäytettävän käynnistysvalidoinnin.
- .github/workflows/queue-check.yml kiinnittää uudelleenkäytettävän jonotustyönkulun.

Näiden arvojen on aina oltava samat. Päivitys ei saa muuttaa vain osaa viittauksista.

## Käynnistäminen

Instanssirepon GitHub Actions -sivulla käynnistä manuaalisesti työnkulku **Update Aiheseurain software pin** ja anna syötteeksi halutun ohjelmistorevision 40-merkkinen lowercase commit-SHA.

Työnkulku:
1. tarkistaa SHA-muodon ja varmistaa, että valittu commit löytyy ohjelmistorepositoriosta;
2. lukee nykyisen kanonisen SHA:n ja tarkistaa, että kaikki kolme nykyistä viittausta vastaavat sitä;
3. muodostaa ja validoi kaikki kolme uutta tiedostosisältöä ennen niiden kirjoittamista;
4. suorittaa päivitysskriptin testit;
5. validoi päivitetyn instanssikiinnityksen sekä instanssin perustiedot, määritykset, tehtävä- ja ajohistorian skeemat ja toiminnalliset viittaukset;
6. tallentaa kaikki kolme tiedostoa yhteen Git-commitiin ja tekee tavallisen fast-forward-pushin main-haaraan.

Jos yksikin viittaus on puuttuva tai ristiriitainen, aktiivinen tehtäväpyyntö on olemassa tai instanssin validointi epäonnistuu, päivitys epäonnistuu ennen commitia. Päivitystyönkulku tekee instanssin validoinnit ennen tallennusta; GitHub Actionsin GITHUB_TOKENilla tehty push ei käynnistä muita työnkulkuja automaattisesti. Jos instanssirepon main ehtii muuttua päivityksen aikana, tavallinen push hylätään; työnkulku ei ylikirjoita etärevision historiaa eikä tee osittaista päivitystä. Tällöin tarkista uusin main ja käynnistä päivitys uudelleen.

Päivitys ei käynnisty automaattisesti ohjelmistorepon jokaisesta commitista. Käyttäjä valitsee uuden revision manuaalisesti.

## Päivitystyönkulun oma kiinnitys

Instanssirepon manuaalinen käynnistystyönkulku kutsuu ohjelmistorepon uudelleenkäytettävää päivitystyönkulkua täsmällisellä SHA:lla. Sama SHA annetaan erillisenä updater_revision-syötteenä, jotta päivitysskripti noudetaan samasta muuttumattomasta ohjelmistorevisiosta. Tämä on päivitystyökalun oma toteutuskiinnitys; se ei korvaa kolmen käytössä olevan ohjelmistokiinnityksen kanonista arvoa.

Jos päivitystyökalun toteutusta muutetaan, päivitä manuaalisen käynnistystyönkulun uses-viittaus ja updater_revision yhdessä. Varsinaisen ohjelmiston päivitys tehdään tämän jälkeen normaalisti työnkulun kautta.

## Palautus

Palautus tehdään valitsemalla työnkulun syötteeksi aiemman, edelleen olemassa olevan ohjelmistocommitin SHA. Sama kolmen tiedoston päivitys- ja validointimenettely suoritetaan myös palautuksessa. Älä muokkaa yksittäisiä SHA-viittauksia käsin.

## Testaus

tests/test_software_pin_update.py kattaa onnistuneen yhteispäivityksen, virheellisen SHA:n, vanhentuneet tai puuttuvat viittaukset, virheellisen JSONin, tiedostojen kirjoituksen ja idempotentin saman revision uudelleenvalinnan.
