# Ilmoitukset

Ilmoitussäännöt ovat yhteisiä ja niitä hallitaan Valvomossa. Säännöt tallentuvat API:n SQLite-tietokantaan. Ensimmäinen käsittely merkitsee olemassa olevat tapahtumat nähdyiksi lähettämättä niitä.

Deploy käynnistää tapahtumien käsittelyn. Core-repon deploy asentaa minuutin välein ajettavan lähettäjän cron-ajastuksen säilyttäen muut cron-merkinnät.

## Palvelimen asetukset

Luo palvelimelle tiedosto `/home/aiheseurain/aiheseurain/notifications.local.json`:

```json
{
  "discord_webhook": "DISCORD_WEBHOOK_URL",
  "email_from": "SENDER_ADDRESS",
  "email_to": "RECIPIENT_ADDRESS"
}
```

Älä tallenna tiedostoa tai sen sisältöä GitHubiin. Tiedoston tulee olla vain palvelimen ajokäyttäjän luettavissa. Sähköposti käyttää palvelimen sendmail-ohjelmaa.

Lähettäjä ei käynnisty ilman asetustiedostoa. Tarkista deployn onnistuminen ja cron-ajastus palvelimella. Lähetysjono ja yritykset tallennetaan SQLiteen. Viiden epäonnistuneen yrityksen jälkeen ilmoitus merkitään epäonnistuneeksi.

Ensimmäinen käsittely ei lähetä vanhoja ilmoituksia. Tarkista säännöt Valvomosta ennen seuraavaa aineistopäivitystä.
