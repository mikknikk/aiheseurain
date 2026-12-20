# Ilmoitukset

Ilmoitussäännöt ovat yhteisiä ja niitä hallitaan Valvomossa. Säännöt tallentuvat API:n SQLite-tietokantaan. Ensimmäinen käsittely merkitsee olemassa olevat tapahtumat nähdyiksi lähettämättä niitä.

Deploy käynnistää tapahtumien käsittelyn. Core-repon deploy asentaa minuutin välein ajettavan lähettäjän cron-ajastuksen säilyttäen muut cron-merkinnät.

## Palvelimen asetukset

Luo palvelimelle tiedosto `/home/aiheseurain/aiheseurain/notifications.local.json`:

```json
{
  "discord_webhooks": {
    "julkaisut": "DISCORD_WEBHOOK_URL",
    "elokuvat": "ANOTHER_DISCORD_WEBHOOK_URL"
  }
}
```

Älä tallenna tiedostoa tai sen sisältöä GitHubiin. Tiedoston tulee olla vain palvelimen ajokäyttäjän luettavissa. Sähköpostilähetys ei ole käytössä. Valvomossa valitaan kullekin säännölle webhookin tunnus (esimerkiksi `julkaisut` tai `elokuvat`). Tunnuksen on vastattava asetustiedoston avainta; URL-osoitteita ei syötetä Valvomoon.

Lähettäjä ei käynnisty ilman asetustiedostoa. Tarkista deployn onnistuminen ja cron-ajastus palvelimella. Lähetysjono ja yritykset tallennetaan SQLiteen. Viiden epäonnistuneen yrityksen jälkeen ilmoitus merkitään epäonnistuneeksi.

Ensimmäinen käsittely ei lähetä vanhoja ilmoituksia. Tarkista säännöt Valvomosta ennen seuraavaa aineistopäivitystä.

## Testi-ilmoitukset

Aseta halutun webhookin arvoksi `"testi"` tiedostossa `notifications.local.json` (esimerkiksi `"elokuvat": "testi"`). Myös Valvomossa valittu webhook-tunnus `testi` toimii ilman erillistä asetusta. Testi-ilmoitus tallennetaan kansioon `/home/aiheseurain/aiheseurain/test_notifications` jonotunnukseen perustuvana JSON-tiedostona. Se ei lähde Discordiin eikä saa tilaa `sent`, vaan tilan `test`. Testitapahtuma käsitellään vain kerran; webhookin vaihtaminen ei lähetä vanhoja testitapahtumia automaattisesti.
