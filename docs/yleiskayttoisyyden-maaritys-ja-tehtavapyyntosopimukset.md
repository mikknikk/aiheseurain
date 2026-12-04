# Yleiskäyttöiset määritykset ja tehtäväpyyntösopimus

**Päiväys:** 4.12.2026  
**Tila:** V2 on Aiheseuraimen ainoa aktiivinen määritys- ja tehtäväpyyntömalli.

## Määritysmalli

Aihe, tehtävätyyppi, profiili, lähderekisteri, ylläpitotehtävä ja erillinen tuotantotehtävä ovat erillisiä määrityksiä. Niiden väliset viitteet ovat tunnistepohjaisia. Tehtäväpyyntöön tallennetaan ratkaistut asetukset ja revisiosidonnaiset viitteet, jotta tuottajan ei tarvitse yhdistää määrityksiä itse.

Aktiiviset aiheet ja tehtävätyypit käyttävät V2-skeemoja. Profiilien, tuotantotehtävien ja ylläpitotehtävien skeemaversiot ovat niiden omien määritystietomallien versioita, eivät V1-järjestelmän rinnakkaisia toteutuspolkuja.

## Tehtäväpyyntö

Tehtäväpyynnön aktiivinen sopimus on 2.0.0. Se kattaa `tracking`-, `production`)- ja `maintenance`)-tehtäväluokat. Kaikilla luokilla on sama tehtäväjono, aktiivisen tehtävän polku, run-tietue, tapahtumahistoria, toimituskuori, vastaanotto ja arkistointi.

Aktiivinen tehtävä on `data/producer/tehtava.json`. Jonottavat ehdokkaat ovat `data/producer/tehtavajono/`)-hakemistossa ja ajon operatiivinen tila `data/producer/runs/`)-hakemistossa.

## Tunnisteet

Aihe-, tehtävätyyppi-, profiili-, tuotanto- ja ylläpitotehtävien aktiiviset tunnisteet ovat kanonisia ihmisluettavia tunnisteita. Historiallisia UUID-aliaksia ei käytetä aktiivisissa määrityksissä eikä niiden avulla etsitä tehtäviä.

## Toimitus

Aktiivisen tuottajan toimitussopimus on 2.3.0. Tracking-toimituksessa `class_result.period.to)-arvon on oltava konkreettinen aikaleima myös silloin, kun tehtäväpyynnön `period.to) on null. Se on seuraavan saman seurannan jakson aloitusraja.

Tarkemmat sopimukset ovat dokumenteissa [Tehtäväpyyntö](task-request.md), [V2-toimitus- ja ajotietosopimukset](v2-toimitus-ja-ajotietosopimukset.md) ja [V2-only-migraatio](v2-only-migraatio.md).
