# Aiheseuraimen toteutuksen tehtäväkartta

**Päivitetty:** 6.12.2026

## Nykyinen toimintamalli

Aiheseurain käyttää yksinomaan V2-tehtäväelinkaarta. Kaikki tehtäväluokat (`tracking`, `production`, `maintenance`) käyttävät samaa tehtäväjonoa, tehtäväpyyntöä, run-tietuetta, toimitusta, vastaanottoa, arkistointia ja julkaisua.

Yhteisen ohjelmiston komponentit ovat:
- `automaatio`
- `valvomo`
- `lukija`
- `etusivu`
- `kehitysymparisto`

Ohjelmistorepo `mikknikk/aiheseurain` sisältää yhteisen koodin, skeemat, testit, promptit ja uudelleenkäytettävät työnkulut. Instanssirepo `mikknikk/aiheseuranta` sisältää aiheet, määritykset, tehtävät, toimitukset, ajohistorian ja julkaisut. Instanssin työnkulut käyttävät ohjelmistorepon `main`-haaraa.

## Ajoketju

1. ChatGPT:n päivittäinen ajoitettu tehtävä lukee yhden aktiivisen tehtävän ja tuottaa raportin.
2. Tuottaja toimittaa koko tuloksen yhtenä JSON-tiedostona instanssin `inbox`-haaraan. Se tarkistaa lopullisen JSON-tiedoston syntaksin, mutta ei validoi kääreen teknistä eheyttä.
3. Ulkoinen Linux-cron käynnistää GitHub Actions -orkestroinnin 15 minuutin välein `workflow_dispatch`-pyynnöllä. GitHub Actionsin omaa `schedule`-ajastusta ei käytetä.
4. Vastaanottaja purkaa ja validoi toimituksen, arkistoi sen sekä päivittää run- ja tapahtumatiedot.
5. Inbox-siivous poistaa hylätyt ja karanteeniin siirretyt toimitukset vasta, kun arkiston lopputilamerkintä ja alkuperäiset tavut on varmennettu. Hyväksytyt toimitukset poistetaan vasta julkaisun ja main-revision varmennuksen jälkeen.
6. Terminaalitilaan päätynyt ajo arkistoidaan ja sen operatiivinen tila vapautetaan seuraavaa tehtävää varten.

## Pilotin ja tuotannon nykytila

- **Cron-ajo #322** [onnistui kokonaan](https://github.com/mikknikk/aiheseuranta/actions/runs/47620638367). Se vastaanotti ja arkistoi toimitukset, julkaisi hyväksytyt aineistot, varmisti julkiset syötteet ja Pages-sisällön sekä poisti inboxista täsmälleen varmennetun JSON-kääreen ja sen artefaktipolut. Poistetut polut olivat `deliveries/8d4a0a13-3b4e-4c8f-9a2d-6e7f1b3c5d90/delivery.json` ja `deliveries/8d4a0a13-3b4e-4c8f-9a2d-6e7f1b3c5d90/artifacts/item.xml`. Samassa ajossa arkistoitiin terminaalitilainen Wakaliwood-run.
- **Cron-ajo #323** [onnistui](https://github.com/mikknikk/aiheseuranta/actions/runs/47621912802) ja muodosti seuraavan Wakaliwood-seurantatehtävän.
- Nykyinen aktiivinen tehtävä on `20261206-091546-p0200-wakaliwood-news-report`. Sen run-tietue ja tapahtumahistoria ovat instanssin `main`-haarassa. Tehtävä odottaa raportintuottajaa.
- Muumi- ja Wakaliwood-syötteet on julkaistu ja varmennettu. Muumi-syöte: [news-report.xml](https://mikknikk.github.io/aiheseuranta/feeds/muumit/news-report.xml).

## Aktiivisen tehtävän snapshot-validointi

Aktiivisen tehtävän validointi käyttää tehtävän muodostamishetken `instance_revision`-snapshotia. Snapshotin muodostus on keskitetty ohjelmistorepon `scripts/prepare_task_snapshot.py`-apuriin.

Jos tehtävän kaksivaiheinen aktivointi on vielä kesken, apuri tarkistaa `.queue-staging`-tietueen tehtävätiivisteen ja muodostaa validointisnapshotiin väliaikaisen run- ja tapahtumatietueen. Tämä estää samanaikaisen CI-ajon tulkitsemasta normaalia CAS-välivaihetta virheelliseksi aktiiviseksi tehtäväksi. Jos staging-tietue puuttuu tai sen sisältö ei vastaa aktiivista tehtävää, validointi epäonnistuu.

## Tikettien tila

Seuraavat avoimet tiketit ovat toteutuksen ja tuotantovarmennuksen perusteella valmiita suljettaviksi, mutta niitä ei ole suljettu tässä dokumentointikierroksessa:

- [#342 – Ota V2 käyttöön ja varmista Muumi-seurannan todellinen pilotti](https://github.com/mikknikk/aiheseurain/issues/342): pilotti vastaanotettu, julkaistu ja varmennettu cron-ajossa #322.
- [#345 – Migroi Aiheseurain kokonaan V2-only-toimintamalliin](https://github.com/mikknikk/aiheseurain/issues/345): V2-only-migraatio valmis ja tuotantoketju varmennettu.
- [#354 – RSS-itemin HTML-whitespace-normalisointi](https://github.com/mikknikk/aiheseurain/issues/354): samat kolme publication_id-tunnistetta julkaistiin uudelleen ajossa #322 ajon #321 jälkeen; olemassa olevien GUID-itemien vertailu, regressiotestit ja Pages-varmennus onnistuivat.

Muu avoin jatkokehitystyö:
- [#334 – Suunnittele älykkään ylläpidon ehdotus- ja hyväksyntäketju](https://github.com/mikknikk/aiheseurain/issues/334): myöhempi erillinen ominaisuus; ei estä rekisterin ulkopuolisten lähteiden käyttöä yksittäisessä ajossa.

#351 on jo suljettu. Myös #350 ja #353 on suljettu.

## Kehityksen ja automaatioiden rajat

- Hyväksytyt arkkitehtuuri- ja toimintapäätökset kirjataan dokumentaatioon heti.
- Kunkin toteutusmuutoksen testit tehdään ja dokumentoidaan saman muutoksen yhteydessä.
- Kehityksen aikana muutokset tehdään suoraan ohjelmistorepon `main`-haaraan; erillistä PR- tai haarasuojausprosessia ei ylläpidetä.
- Ensimmäinen kehitysversio pysyy kehitysvaiheessa eikä ole tarkoitettu vakavaan tuotantokäyttöön.
- Ulkoisen cronin aikataulua, palvelimen aikavyöhykettä, ChatGPT-tuottajan ajastusta tai kohdekeskustelua ei muuteta ilman erillistä pyyntöä.
- Aiemmin julkaistuja RSS-itemeitä ja artefakteja ei muokata takautuvasti; korjaukset ja olennaiset lisätiedot julkaistaan uusina kohteina.

Tarkemmat sopimukset: [vaatimusmäärittely](vaatimusmaarittely-uudistus.md), [toteutussuunnitelma](toteutussuunnitelma.md), [V2-only-migraatio](v2-only-migraatio.md), [tehtäväpyyntö](task-request.md), [tehtäväjono](task-queue.md), [toimitus- ja ajotietosopimukset](v2-toimitus-ja-ajotietosopimukset.md), [ulkoinen cron](external-cron-trigger.md) ja [testausohje](testaus.md).
