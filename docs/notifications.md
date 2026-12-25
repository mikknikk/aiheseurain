# Ilmoitukset

Ilmoitussäännöt ovat yhteisiä ja niitä hallitaan Valvomossa. Säännöt tallentuvat API:n SQLite-tietokantaan. Ensimmäinen käsittely merkitsee olemassa olevat tapahtumat nähdyiksi lähettämättä niitä.

Deploy käynnistää tapahtumien käsittelyn. Core-repon deploy asentaa minuutin välein ajettavan lähettäjän cron-ajastuksen säilyttäen muut cron-merkinnät.

## Palvelimen asetukset

Yksityinen asetustiedosto sijaitsee palvelimella polussa:

`/home/aiheseurain/aiheseurain/config/notifications.local.json`

Versionhallinnassa oleva esimerkkitiedosto on `config/notifications.local.json.example`. Kopioi se palvelimella asetustiedostoksi ja lisää oikeat Discord-webhook-osoitteet:

```sh
cp -n /home/aiheseurain/aiheseurain/config/notifications.local.json.example /home/aiheseurain/aiheseurain/config/notifications.local.json
chmod 600 /home/aiheseurain/aiheseurain/config/notifications.local.json
```

Jos vanha yksityinen tiedosto on vielä sovelluksen juuressa (`/home/aiheseurain/aiheseurain/notifications.local.json`), deployn cron-asennus siirtää sen automaattisesti uuteen `config/`-hakemistoon, jos uusi tiedosto ei jo ole olemassa. Muussa tapauksessa siirrä se itse ennen cron-asennusta tai poista vanha tiedosto vasta, kun uusi on kunnossa.

Älä tallenna yksityistä tiedostoa tai sen sisältöä GitHubiin. Polku on lisätty repon `.gitignore-tiedostoon. Tiedoston tulee olla vain palvelimen ajokäyttäjän luettavissa. Sähköpostilähetys ei ole käytössä. Valvomossa valitaan kullekin säännölle webhookin tunnus; URL-osoitteita ei syötetä Valvomoon.

Lähettäjä ei käynnisty ilman asetustiedostoa. Tarkista deployn onnistuminen ja cron-ajastus palvelimella. Lähetysjono ja yritykset tallennetaan SQLiteen. Viiden epäonnistuneen yrityksen jälkeen ilmoitus merkitään epäonnistuneeksi.

Ensimmäinen käsittely ei lähetä vanhoja ilmoituksia. Tarkista säännöt Valvomosta ennen seuraavaa aineistopäivitystä.

## Testi-ilmoitukset

Aseta halutun webhookin arvoksi `"testi"` tiedostossa `config/notifications.local.json` (esimerkiksi `"uudet-elokuvat": "testi"`). Myös Valvomossa valittu webhook-tunnus `testi` toimii ilman erillistä asetusta. Testi-ilmoitus tallennetaan kansioon `/home/aiheseurain/aiheseurain/test_notifications` jonotunnukseen perustuvana JSON-tiedostona. Se ei lähde Discordiin eikä poistu lähetysjonosta: tietokannan tila pysyy `pending`-tilassa. Jos tiedosto poistetaan, seuraava ajokerta luo sen uudelleen. Kun asetuksen arvoksi vaihdetaan oikea webhook-osoite, jonossa oleva ilmoitus lähetetään Discordiin normaalisti ja merkitään vasta sen jälkeen lähetetyksi. Aiemman toteutuksen `test`-tilaan jääneet jonorivit palautetaan automaattisesti `pending`-tilaan.

## Käyttöönoton alkutila

Alkutila muodostetaan erikseen kullekin aktiiviselle ilmoitustyypin ja aiheen yhdistelmälle, kun kyseinen sääntö otetaan ensimmäisen kerran käyttöön. Aiemmat julkaisut merkitään nähdyiksi ilman ilmoitusta. Näytösilmoituksissa jo päättyneet näytökset ohitetaan, mutta tulevista näytöksistä ja elokuvista, joilla on tuleva näytös, voidaan muodostaa ilmoitus heti käyttöönotossa. Tämän jälkeen ilmoitetaan uusista havainnoista normaalisti. Sääntöjen myöhempi lisääminen toiselle aiheelle muodostaa kyseiselle aiheelle oman alkutilan.


## Seurantakohtaiset ilmoitussäännöt

Ilmoitussäännössä voi rajata kohteen myös pysyvällä `monitor_id`-tunnisteella. Tyhjä tunniste tarkoittaa kaikkia kyseisen aiheen tapahtumia. Rajaus tarkistetaan tapahtuman RSS-julkaisun `category domain="monitor"` -arvosta; seurantatunniste välitetään ilmoitustapahtuman payloadissa. Näin saman aiheen rinnakkaiset uutisseurannat eivät laukaise toistensa ilmoitussääntöjä.

Näytöstapahtumille tunniste luetaan näytösrekisterin `monitor_id`-kentästä. Jos kenttää ei ole, yhteensopivuustunnisteena käytetään muotoa `<topic_id>-screening-monitor`. Nykyinen näytösrekisteri on aihekohtainen, joten saman aiheen useita rinnakkaisia näytösseurantoja ei tällä vielä erotella.
