# Uudelleenkäytettävät instanssityönkulut

Aiheseurain-instanssi käyttää ohjelmistorepon `main`)-haaran uudelleenkäytettäviä työnkulkuja. Instanssirepositorion työnkulut ovat ohuita kutsuja; yhteinen logiikka, skeemat, validointi ja promptit sijaitsevat repositoriossa `mikknikk/aiheseurain`.

## Toimintamalli

- Instanssin ulkoinen cron käynnistää yhden `orchestrate-v2.yml`)-työnkulun `workflow_dispatch`)-kutsulla.
- Orkestrointi suorittaa jonotuksen, inbox-vastaanoton, julkaisun ja terminaaliarkistoinnin tässä järjestyksessä.
- Jonotus muodostaa kaikille tehtäväluokille saman V2-tehtäväpyynnön ja run-tietueen.
- Työnkulut käyttävät ohjelmiston nykyistä `main`)-haaraa; erillistä ohjelmistokiinnitystä ei ole.
- Instanssin tehtäväpyyntö tallentaa käytetyn instanssirevision, joten syötteet ja ohjeet voidaan noutaa täsmälleen oikeasta tilasta.
- Komponenttityönkulut ovat `workflow_call`)-käynnisteisiä. Niitä ei käynnistetä hakemistomuutoksista eikä erillisillä ajastuksilla.

## Käyttöoikeudet ja rinnakkaisuus

Jonotus ja arkistointi käyttävät CAS-suojattua kirjoitusta. Saman instanssin orkestroinnit serialisoidaan; käynnissä olevaa ajoa ei peruta. Inbox sisältää vain käsittelemättömät toimitukset, arkistohaara hyväksytyt ja hylätyt käsitellyt toimitukset.

## Muutokset

Ohjelmistorepon `main`)-haaran muutos tulee käyttöön seuraavissa käsittelyvaiheissa. Aiemman tehtävän käyttämä instanssirevisio säilyy muuttumattomana. Muutosten tulee säilyttää sama V2-tehtävä- ja toimitussopimus kaikille tehtäväluokille.
