# Aiheseuraimen toteutuksen tehtäväkartta

**Versio:** 0.1.149  
**Päiväys:** 6.12.2026  
**Tila:** V2-only-migraatio valmis; cron-ajo #322 varmisti julkaisun, JSON-kääreen inbox-siivouksen, Pages-varmennuksen ja terminaaliarkistoinnin; cron-ajo #323 muodosti seuraavan Wakaliwood-tehtävän.

## Nykyinen toimintamalli

Aiheseurain käyttää yhtä V2-tehtäväelinkaarta kaikille tehtäväluokille:

- `tracking`: toistuva aihekohtainen seuranta;
- `production`: erillinen tutkimus- tai sisällöntuotantotehtävä;
- `maintenance`: järjestelmän, määritysten tai lähderekisterin ylläpitotehtävä.

Kaikki tehtäväluokat käyttävät samaa tehtäväpyyntöä, jonoa, run-tietuetta, tapahtumahistoriaa, toimituskuorta, vastaanottoa, arkistointia ja julkaisuketjua. V1:n aktiiviset runtime-skeemat, tehtäväpolut, validointi- ja workflow-toteutukset on poistettu. Git-historia säilyy; vanhat ajo- ja arkistotiedot voidaan poistaa ennen V2-käyttöönottoa.

V2-only-migraation toteutunut tila ja jäljellä oleva pilotin varmennus kuvataan dokumentissa [V2-only-migraatio](v2-only-migraatio.md).

## Käytössä oleva ajoketju

1. Ulkoinen Linux-cron käynnistää instanssin `orchestrate-v2.yml`-työnkulun 15 minuutin välein.
2. Jonotus muodostaa enintään yhden aktiivisen V2-tehtävän.
3. ChatGPT-tuottaja lukee aktiivisen tehtävän ja toimittaa koko toimituksen yhtenä JSON-tiedostona `inbox`-haaraan.
4. Vastaanotto validoi toimituksen ja arkistoi sen.
5. Julkaisukerros julkaisee hyväksytyt artefaktit ja RSS-syötteet.
6. Terminaaliarkistointi vapauttaa tehtävän vasta, kun arkistoinnin sisältö on varmennettu.

Nykyiset tallennuspaikat:

- aktiivinen tehtävä: `data/producer/tehtava.json`;
- jonoehdokkaat: `data/producer/tehtavajono/`;
- run- ja tapahtumatiedot: `data/producer/runs/{run_id}/`;
- käsittelemättömät toimitukset: `inbox`-haara;
- terminaalitilaan päätyneet ajot ja toimitukset: `arkisto`-haara;
- HTML-julkaisut: `publications/{topic}/{task_type}/{publication-id}/`;
- RSS-syötteet: `feeds/{topic}/{task_type}.xml`.

Ulkoinen cron ja sen aikavyöhyke säilytettiin ennallaan. Ajoitettu ChatGPT-raportintuottaja on jo käytössä päivittäin noin klo 18 Suomen aikaa; sen ajastusta tai kohdekeskustelua ei muutettu eikä rinnakkaista tehtävää luotu.

## Muumi-seurannan ensimmäinen V2-pilotti

Muumi-seuranta on aktivoitu instanssissa `mikknikk/aiheseuranta`:

- aihe: `muumit`;
- tehtävätyyppi: `news-report`;
- profiili: `muumit-global-news`;
- kattavuus: maailmanlaajuinen uutisointi kaikilla kielillä;
- raportointikieli: suomi;
- ensimmäisen raportointijakson alku: 1.12.2026;
- päättymispäivä: avoin;
- raportointiväli: yksi päivä;
- julkaisumuoto: RSS.

Ensimmäisen raportointijakson alku on 1.12.2026 ja päättymisaika on avoin. Seuraavan raportin `period.from` johdetaan aina edellisen hyväksytyn toimituksen toteutuneesta `period.to`-arvosta. Aiemmin raportoimattomat vanhemmat tapahtumat ja olennaiset uudet kehitykset voidaan sisällyttää; muuttumattomia tapahtumia ei toisteta tarpeettomasti.

Lähdehaku voi käyttää lähderekisterin ulkopuolisia lähteitä kyseisessä ajossa. Pysyvät lähderekisterimuutokset eivät ole käytössä ennen ihmisen hyväksyntään perustuvan ylläpitoketjun valmistumista (#334).

## Aktiivisen tehtävän snapshot-validointi

Aktiivista V2-tehtävää ei hylätä nykyisen instanssirevision myöhempien muutosten vuoksi. Snapshotin muodostus on keskitetty ohjelmistorepon `scripts/prepare_task_snapshot.py`-apuriin, jota käyttävät käynnistysvalidointi, jonotus ja CI:n instanssivalidointi. Apuohjelma palauttaa aktiivisen tehtävän alkuperäisen `instance_revision`-revisiosta snapshotin, kopioi siihen aktiivisen tehtävän ja sen run-tietueen sekä kirjoittaa validoinnin revisiometatiedot. Jos tehtävän kaksivaiheinen aktivointi on vielä kesken, apuri tarkistaa `.queue-staging`-tietueen tehtävätiivisteen ja muodostaa validointisnapshotiin väliaikaisen run- ja tapahtumatietueen. Näin samanaikainen CI-validointi ei tulkitse normaalia CAS-välivaihetta virheelliseksi aktiiviseksi tehtäväksi. Ilman aktiivista tehtävää se palauttaa nykyisen instanssihakemiston ja nykyisen revision.

Nykyiset määritykset validoidaan normaalisti vasta, kun aktiivista tehtävää ei ole ja jono muodostaa seuraavan tehtävän. Sama rajaus koskee CI:n instanssivalidointia. Apuohjelmalle on omat testit sekä työnkulkujen sopimustestit. Toteutus ja regressiotestit: [#351](https://github.com/mikknikk/aiheseurain/issues/351).

## Varmennettu tila

Ohjelmiston skeema-, yksikkö-, sopimus- ja päästä päähän -testit sekä nykyisen instanssin perustietojen, määritysten ja V2-tehtäväviittausten validointi läpäisivät CI-ajon [47383941279](https://github.com/mikknikk/aiheseurain/actions/runs/47383941279).

V2-only-migraation toteutustyöpaketit #346–#348 on suljettu. Jonotarkistuksen `terminal_archive_pending`-skeemavirhe korjattiin ja regressiotesti läpäisi CI-ajon [47414924578](https://github.com/mikknikk/aiheseurain/actions/runs/47414924578) (#349). V2-tuottajan käyttöönoton ja Muumi-pilotin ensimmäisen toimituksen vastaanotto sekä julkaisu varmennetaan issueessa [#342](https://github.com/mikknikk/aiheseurain/issues/342). Vanha arkistoitu V2-testiajo, sen vastaanottotiedot ja jonotarkistushistoria poistettiin ennen pilotin aktivointia.

## Ajastusten koskemattomuuden regressiosuoja

Raportintuottajan toimivaltaraja ja loppuraportointi on täsmennetty yleispromptissa. Käynnistyspromptien ja tuottajapromptin sopimustestit kattavat ajastusten muuttamisen kiellon sekä no-op-, toimitusvirhe- ja epäselvän ajon jälkeisen automaatioilmoituksen erottamisen. Testit tarkistavat promptien ohjesopimuksen; ne eivät simuloi ChatGPT-alustan ajoitettua suoritusta tai sen sisäistä tilanhallintaa. Toteutus: [#350](https://github.com/mikknikk/aiheseurain/issues/350).

## Avoimet työt

- [#354 – RSS-itemin HTML-whitespace-normalisointi](https://github.com/mikknikk/aiheseurain/issues/354): semanttisen HTML-vertailun ja vanhojen julkaisutiivisteiden yhteensopivuuden CI- ja tuotantovarmennus.
- [#351 – Älä pysäytä aktiivisen tehtävän käsittelyä instanssirevision muutosten vuoksi](https://github.com/mikknikk/aiheseurain/issues/351): snapshot-validoinnin regressiotestit ja CI-varmennus; toteutus on `main`-haarassa, issue pidetään avoinna varmennukseen asti.
- [#345 – Migroi Aiheseurain kokonaan V2-only-toimintamalliin](https://github.com/mikknikk/aiheseurain/issues/345): kokoava issue; suljetaan pilotin varmennuksen jälkeen.
- [#342 – Ota V2 käyttöön ja varmista Muumi-seurannan todellinen pilotti](https://github.com/mikknikk/aiheseurain/issues/342): varmista ensimmäisen V2-tehtävän muodostuminen, toimituksen vastaanotto, RSS-julkaisu ja terminaaliarkistointi.
- [#334 – Suunnittele älykkään ylläpidon ehdotus- ja hyväksyntäketju](https://github.com/mikknikk/aiheseurain/issues/334): erillinen myöhempi työ; ei estä rekisterin ulkopuolisten lähteiden käyttöä yksittäisessä ajossa.

## Projektin työskentelysäännöt

- Hyväksytyt arkkitehtuuri- ja toimintapäätökset kirjataan dokumentaatioon heti.
- Kunkin toteutusissueen testit tehdään ja dokumentoidaan saman issueen yhteydessä.
- Kehityksen aikana muutokset tehdään suoraan ohjelmistorepon `main`-haaraan; erillistä PR- tai haarasuojausprosessia ei ylläpidetä.
- Ulkoisen cronin aikataulua, palvelimen aikavyöhykettä, ChatGPT-tuottajan ajastusta tai kohdekeskustelua ei muuteta ilman erillistä pyyntöä.
- Aiemmin julkaistuja RSS-itemeitä ja artefakteja ei muokata takautuvasti; korjaukset ja olennaiset lisätiedot julkaistaan uusina kohteina.


## Uusi toimivaltaraja: ajastukset

Raportintuottajan promptiin lisättiin ehdoton kielto hallita ChatGPT:n ajoitettuja tehtäviä tai ulkoisia automaatioita. Tuottaja ei saa myöskään päätellä ajastuksen tilaa ajon jälkeisistä tapahtumista tai ehdottaa sen uudelleenaktivointia normaalissa loppuraportissa. Vaatimus on kirjattu vaatimusmäärittelyyn. Alustan omaa ajastuksen tilanhallintaa ei voida estää pelkällä tuottajapromptilla; käyttäjä tarkistaa ja palauttaa tarvittaessa keskeytyneen tehtävän Scheduled-näkymässä.


## 0.1.145 RSS-linkkielementtien poistaminen ja XML-muotoilu — 5.12.2026

RSS-adapteri ei enää tuota RSS:n `<link>`- eikä Atomin `atom:link`-elementtejä. Vanhan syötteen kaikki link-elementit poistetaan seuraavan julkaisun yhteydessä; vanhojen itemien sisältö säilyy. Vanhojen muuttumattomien tehtäväsnapshotien link- ja self_url-asetukset hyväksytään yhteensopivuuden vuoksi mutta ohitetaan. Uusista Muumi-määrityksistä asetukset on poistettu. XML sarjoitetaan sisennettynä; item-tiiviste normalisoi sarjoituksen sisennysvälit, jotta idempotenssi ja muuttumattomuus säilyvät. Testit kattavat kanava- ja item-linkit, Atom-linkin, vanhojen asetusten ohittamisen sekä muotoilun.


## 0.1.142 Tyhjän arkistohaaran validointi — 5.12.2026

Cronin käynnistämä orkestraatio #225 epäonnistui, koska `arkisto`-haara oli tyhjä ja jonotuksen shell-glob `../archive/tasks/*/task.json` jäi kirjaimelliseksi poluksi. `nullglob` oli asetettu vain silloin, kun aktiivista tehtävää ei ollut, joten aktiivisen tehtävän validoinnissa tyhjä arkisto aiheutti `FileNotFoundError`-virheen. Jonotus asettaa nyt `nullglob`-asetuksen validointifunktion alussa, jolloin tyhjät arkistohakemistot ohitetaan oikein. Sopimustesti varmistaa asetuksen ennen arkistolooppeja. Korjaus odottaa CI-ajoa ja seuraavaa normaalia cron-ajoa.


## 0.1.147 RSS-uusintajulkaisun XML-muotoiluväli — 5.12.2026

Orkestraatio pysähtyi virheeseen `rss_guid_content_conflict`. Tarkempi vertailu osoitti, että olemassa olevan RSS-itemin `content:encoded`-tekstin lopussa oli XML-muotoilun lisäämä rivinvaihto ja sisennysvälilyönnit, joita alkuperäisessä HTML-artefaktissa ei ollut. Aiempi korjaus normalisoi HTML-entiteettejä, mutta ei poistanut tätä loppuun lisättyä muotoiluväliä. Vertailutiiviste poistaa nyt tämän merkityksettömän loppuvälin ennen tiivistettä; julkaistua itemiä ei kirjoiteta uudelleen ja todellinen sisältömuutos samalla GUIDilla hylätään edelleen. Regressiotesti ja CI-varmennus seuraavat issuea [#354](https://github.com/mikknikk/aiheseurain/issues/354).

## 0.1.148 RSS-itemin HTML-whitespace-normalisointi — 5.12.2026

RSS-itemin GUID-vertailu käyttää HTML-fragmentin tokenisoitua vertailumuotoa. Tavallisen tekstin peräkkäiset whitespace-merkit normalisoidaan yhdeksi välilyönniksi; `pre`- ja `textarea`-sisällön whitespace säilytetään. Elementit ja attribuutit otetaan edelleen huomioon. Normalisointi vaikuttaa vain tiivisteeseen eikä muuta julkaistuja itemeitä. Regressiotestit kattavat sekä whitespace-muutokset että säilytettävän esimuotoillun sisällön. CI- ja tuotantovarmennus seurataan issueessa [#354](https://github.com/mikknikk/aiheseurain/issues/354).


## 0.1.149 Vanhojen RSS-julkaisujen tiivisteyhteensopivuus — 5.12.2026
Julkaisuhistorian uudelleenkäsittely säilyttää vanhan RSS-itemin alkuperäisen tiivisteen, jos julkaistu GUID-itemi löytyy syötteestä ja nykyinen adapteri varmistaa sen sisällön vastaavuuden. Hyväksyntä rajataan julkaistuun tilaan ja samaan polkuun; puuttuva tai muuttunut itemi hylätään. Regressiotestit kattavat sekä hyväksytyn tiivistealgoritmin päivityksen että väärän tai puuttuvan GUID-itemin hylkäämisen. CI- ja tuotantovarmennus seurataan issueessa [#354](https://github.com/mikknikk/aiheseurain/issues/354).
