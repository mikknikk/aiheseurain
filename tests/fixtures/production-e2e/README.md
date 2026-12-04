# Raportintuotannon E2E-testiaineisto

Tämä hakemisto sisältää erillisen, synteettisen testinstanssin, testiaiheen, tehtävätyypin, profiilin, tuotantotehtävän, manuaalisen tehtävänantopyynnön sekä testiraportin ja lähde-/väiterekisterin. Aineistoa ei kopioida varsinaiseen `mikknikk/aiheseuranta`-instanssiin eikä julkaista sen sivustolla.

`delivery/delivery-template.json` täydennetään testissä ajon tunnisteilla, revisioilla ja artefaktien sisältötiivisteillä. Testi ajaa tuotantokoodin jonotuksesta vastaanottoon, arkistointiin, julkaisupayloadin muodostamiseen, julkisen tiedoston commit-varmennukseen ja Pages-sivuston rakentamiseen. Varsinaista GitHub Pages -deployta tai ulkoista HTTP-tarkistusta ei tehdä.