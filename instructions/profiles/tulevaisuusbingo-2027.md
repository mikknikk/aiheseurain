# Tulevaisuusbingo 2027

## Tarkoitus

Tämä profiili määrittää vuonna 2027 seurattavat ennustetut tapahtumat ja ehdot. Sitä käytetään aiheen `tulevaisuus` bingomonitorissa.

Profiilin seurattavien tapahtumien luettelo on käyttäjän ylläpitämä. Älä lisää siihen omia tapahtumaehdotuksia tai päättele seurattavia kohteita muista lähteistä. Seuraa vain tähän profiiliin kirjattuja tapahtumia.

## Seuranta-aika

Kaikkien tämän profiilin tapahtumien hyväksyttävä toteutumisajanjakso on sama:

- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31

Päivämääräväli on molemmista päistä inklusiivinen ja tarkoittaa Suomen aikaa (Europe/Helsinki). Tapahtuman on täytynyt tosiasiallisesti toteutua tällä aikavälillä.

Vuonna 2026 tai sitä ennen tapahtunut asia ei kelpaa, vaikka siitä julkaistaisiin uusi tieto vuonna 2027. Vastaavasti 31.12.2027 jälkeen julkaistu tieto voidaan ottaa huomioon, jos luotettava näyttö osoittaa tapahtuman toteutuneen viimeistään 31.12.2027. Erota aina tapahtuman toteutumisajankohta tiedon julkaisu- ja vahvistamisajankohdasta.

Älä muuta yksittäisen tapahtuman aikarajaa ilman käyttäjän nimenomaista muutosta tähän profiiliin.

Tapahtumaa ei saa merkitä toteutuneeksi ilman, että sen erilliseen **fulfillment**-kenttään on tallennettu vuoden 2027 sisälle sijoittuva todellinen tapahtuma-aika tai paras perusteltu arvio (**fulfillment.occurred_at**) sekä tarkkuus (**fulfillment.occurred_at_precision**: **exact** tai **estimated**). Tallenna samaan kenttään vähintään yksi suora toteutumisen todentava lähde (**fulfillment.sources**) ja vahvistamisajankohta (**fulfillment.confirmed_at**). Avoimilla, ehdokas- ja osittain toteutuneilla tapahtumilla **fulfillment** on null. Julkaisu- tai vahvistamispäivä ei korvaa tapahtuma-aikaa. Jos aikaa ei pystytä sijoittamaan vuoteen 2027 tai toteutumista ei voida todentaa lähteellä, älä merkitse tapahtumaa toteutuneeksi.

## Tapahtumien tietorakenne

Jokainen tapahtuma määritellään omana tietueenaan. Säilytä kaikki kentät ja niiden nimet, vaikka niiden arvot olisivat vielä tyhjiä.

- **event_id:** pysyvä yksilöllinen tunniste. Älä muuta tunnistetta.
- **statement:** alkuperäinen ennuste täsmälleen käyttäjän antamassa muodossa. Älä muotoile sitä uudelleen.
- **success_criteria:** täsmälliset ehdot, joiden kaikkien olennaisten osien tulee täyttyä, jotta ennuste voidaan merkitä toteutuneeksi. Tämä kenttä on tarkoituksella tyhjä, kunnes käyttäjä täydentää sen.
- **valid_from:** aikaisin hyväksyttävä toteutumisajankohta. Kaikilla tämän profiilin tapahtumilla 2027-01-01.
- **deadline:** viimeinen hyväksyttävä toteutumisajankohta. Kaikilla tämän profiilin tapahtumilla 2027-12-31.
- **search_hints:** hakusanat, vaihtoehtoiset nimet, olennaiset lähteet tai muut tiedonhaun apuvihjeet. Täydennetään tarvittaessa.
- **notes:** muut tulkintaa, rajausta tai seurantaa koskevat huomiot. Täydennetään tarvittaessa.

Tyhjä `success_criteria` tarkoittaa, ettei käyttäjä ole vielä määritellyt tapahtumalle tarkempaa onnistumiskriteeriä. Älä keksi tai täydennä sitä itse, äläkä käsittele tyhjää kenttää lupana soveltaa mielivaltaisen väljää tulkintaa. Arvioi tällöin vain ennusteen tavanomaisen, objektiivisen sanamuodon mukainen toteutuminen ja ilmaise olennainen tulkinnanvaraisuus. Älä merkitse tapahtumaa toteutuneeksi, jos näyttö tai ennusteen merkitys jää olennaisesti epäselväksi.

Kun käyttäjä myöhemmin täydentää kriteerejä tai muita kenttiä, noudata päivitettyä määrittelyä. Älä muuta alkuperäistä `statement`-tekstiä äläkä jälkikäteen sovita kriteerejä havaittuun tapahtumaan.

## Seurattavat tapahtumat

### 2027_01

- **event_id:** `2027_01`
- **statement:** Trumpia ei tuomita virkarikoksesta
- **success_criteria:** Donald Trumpia ei tuomita Yhdysvaltain presidentin virassa tekemästään teosta tai virkatoimesta rikosoikeudellisesti vuoden 2027 aikana. Ennuste katsotaan toteutuneeksi, jos vuoden 2027 loppuun mennessä ei ole annettu lainvoimaista eikä muutoksenhakukelpoista rikostuomiota, jossa Trump todetaan syylliseksi tällaiseen virassa tehtyyn tekoon.
- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31
- **search_hints:**
  - Donald Trump criminal conviction
  - Trump criminal charges
  - Trump prosecution
  - Trump presidential immunity
  - Trump court ruling
  - Yhdysvaltain oikeusministeriö
  - Yhdysvaltain liittovaltion tuomioistuimet
  - Luotettavat uutistoimistot ja oikeusuutisointiin erikoistuneet lähteet
- **notes:** Tulkitsen tässä virkarikoksen rikokseksi, joka liittyy Trumpin presidentinviran hoitamiseen, en miksi tahansa rikokseksi tai yksityiselämän tapahtumaksi. Pelkkä syyte, tutkinta, siviilioikeudellinen ratkaisu tai poliittinen virkasyyte eivät ole rikostuomioita. Jos tuomio annetaan mutta se myöhemmin kumotaan, arvioidaan tilanne vuoden 2027 lopun oikeudellisen tilanteen perusteella.

### 2027_02

- **event_id:** `2027_02`
- **statement:** Tuomiopäivän kellon viisarit etenevät
- **success_criteria:** Bulletin of the Atomic Scientists -järjestö siirtää Tuomiopäivän kellon (Doomsday Clock) viisareita vuoden 2027 aikana lähemmäs keskiyötä verrattuna järjestön viimeisimpään ennen vuotta 2027 julkaistuun viralliseen kellonaikaan. Ennuste toteutuu, jos järjestö ilmoittaa kellon olevan aiempaa lähempänä keskiyötä, riippumatta siirron suuruudesta.
- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31
- **search_hints:**
  - Doomsday Clock 2027
  - Bulletin of the Atomic Scientists
  - Doomsday Clock announcement
  - Doomsday Clock seconds to midnight
  - Tuomiopäivän kello
  - Bulletin of the Atomic Scientists -järjestön viralliset tiedotteet
- **notes:** Ratkaiseva lähde on Bulletin of the Atomic Scientists -järjestön virallinen ilmoitus. Kellon siirtäminen kauemmas keskiyöstä ei toteuta ennustetta. Pelkkä asiantuntijoiden arvio maailman riskeistä ilman kellon virallista siirtämistä ei myöskään riitä.

### 2027_03

- **event_id:** `2027_03`
- **statement:** Vallassa oleva hallitsija kuolee
- **success_criteria:** Vähintään yksi itsenäisen valtion virassa oleva valtionpäämies, monarkki tai hallituksen päämies kuolee vuoden 2027 aikana. Henkilön on täytynyt olla kuolinhetkellään kyseisessä tehtävässä. Mukaan lasketaan myös tilanteet, joissa sama henkilö hoitaa sekä valtionpäämiehen että hallituksen päämiehen tehtävää. Kuolinsyyllä ei ole merkitystä.
- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31
- **search_hints:**
  - Head of state dies 2027
  - Head of government dies 2027
  - Monarch dies 2027
  - Death of president
  - Death of prime minister
  - Death of king / queen / emperor
  - Valtionpäämiehen kuolema
  - Hallitsijan kuolema
  - Pääministerin kuolema
  - Reuters, AP, BBC ja valtioiden viralliset tiedotteet
- **notes:** Mukaan lasketaan itsenäisten valtioiden virassa olevat valtionpäämiehet ja monarkit sekä hallitusten päämiehet (esimerkiksi pääministerit ja kanslerit). Hallituksen päämies lasketaan mukaan tehtävänsä perusteella; erillistä arviota siitä, onko hän henkilökohtaisesti vaikutusvaltaisempi kuin valtionpäämies, ei tehdä. Jos sama henkilö hoitaa molempia tehtäviä, hänet lasketaan vain kerran. Entisiä johtajia, puoluejohtajia ilman valtion johtotehtävää ja muita vaikutusvaltaisia poliitikkoja ei lasketa mukaan.

### 2027_04

- **event_id:** `2027_04`
- **statement:** Aseellinen yhteenotto Intian ja Pakistanin välillä
- **success_criteria:** Intian ja Pakistanin asevoimat osallistuvat vuoden 2027 aikana keskinäiseen aseelliseen yhteenottoon. Ennuste toteutuu, jos jommankumman valtion asevoimat käyttävät aseellista voimaa toisen valtion asevoimia vastaan. Vastapuolen ei tarvitse vastata tulitukseen tai muuhun voimankäyttöön. Yhteenotto voi tapahtua maa-, meri- tai ilmatilassa.
- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31
- **search_hints:**
  - India Pakistan military clash 2027
  - India Pakistan armed conflict
  - India Pakistan border clash
  - Line of Control (LoC)
  - Kashmir ceasefire violation
  - Intia Pakistan aseellinen yhteenotto
  - Reuters, AP, BBC
  - Intian ja Pakistanin viranomaistiedotteet
- **notes:** Pelkkä diplomaattinen kriisi, uhkaus, joukkojen siirtely tai asevoimiin kohdistumaton voimankäyttö ei riitä. Yksipuolinen tulitus tai muu aseellinen hyökkäys toisen valtion asevoimia vastaan riittää, kun tapahtuma on luotettavasti vahvistettu. Vastapuolen ei tarvitse vastata hyökkäykseen.

### 2027_05

- **event_id:** `2027_05`
- **statement:** Itämerellä katkeaa kaapeleita
- **success_criteria:** Vähintään yksi Itämeren alueella sijaitseva tietoliikenne- tai sähkökaapeli vaurioituu vuoden 2027 aikana siten, että kaapelin toiminta keskeytyy tai sen kapasiteetti olennaisesti heikkenee. Vaurion syyllä ei ole merkitystä.
- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31
- **search_hints:**
  - Baltic Sea cable damage 2027
  - Balticconnector
  - Baltic Sea telecommunications cable
  - Baltic Sea power cable
  - Undersea cable damage
  - Itämeren kaapelivaurio
  - Merikaapelin katkeaminen
  - Fingrid
  - Cinia
  - Traficom
  - Reuters, AP ja alueen viranomaistiedotteet
- **notes:** Mukaan lasketaan tietoliikenne- ja sähkökaapelit sekä muut vastaavat merenalaiset kaapelit, jos niiden toiminta häiriintyy olennaisesti. Kaapelin ei tarvitse katketa fyysisesti kokonaan. Pelkkä epäily, tutkinta tai vähäinen vaurio ilman toiminnallista vaikutusta ei riitä. Tahallisuutta tai valtiollista toimijaa ei edellytetä.

### 2027_06

- **event_id:** `2027_06`
- **statement:** Ristoranten mozzarellapizzan hinta ylittää 5 euroa
- **success_criteria:** Dr. Oetker Ristorante Mozzarella -pakastepizzan (EAN 4001724039112) normaalihinta ylittää 5,00 euroa vähintään yhdessä Suomessa sijaitsevassa ruokakaupassa vuoden 2027 aikana. Tuotteen on oltava kyseisessä kaupassa kuluttajien ostettavissa.
- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31
- **search_hints:**
  - 4001724039112
  - Dr. Oetker Ristorante Mozzarella
  - Ristorante Mozzarella pakastepizza
  - Ristorante mozzarella hinta
  - Suomen ruokakauppojen verkkokaupat ja hinnastot
  - K-ruoka
  - S-kaupat
  - Lidl
  - Muut Suomessa toimivat ruokakaupat
- **notes:** Seurataan vain Suomessa sijaitsevien ruokakauppojen hintoja. Tuotteen tunnistamisessa käytetään ensisijaisesti EAN-koodia 4001724039112. Mukaan lasketaan normaalihinta, ei tilapäinen kampanjahinta, henkilökohtainen tarjous tai kanta-asiakasetu. Hinnan tulee olla yli 5,00 euroa; tasan 5,00 euroa ei riitä. Riittää, että yksikin ruokakauppa täyttää ehdon.

### 2027_07

- **event_id:** `2027_07`
- **statement:** Uusi sota alkaa
- **success_criteria:** Vähintään kahden valtion asevoimat osallistuvat vuoden 2027 aikana uuteen aseelliseen konfliktiin, joka täyttää sodan tunnusmerkit. Konfliktin on oltava uusi eli se ei saa olla jo ennen vuotta 2027 käynnissä olleen sodan tai aseellisen konfliktin tavanomaista jatkumista. Myös vuonna 2027 alkava uusi sisällissota lasketaan mukaan.
- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31
- **search_hints:**
  - New war begins 2027
  - New armed conflict
  - Interstate war
  - Civil war outbreak
  - Armed conflict outbreak
  - War declaration
  - Uusi sota alkaa
  - Uusi aseellinen konflikti
  - Uusi sisällissota
  - UCDP Conflict Data
  - ACLED
  - Reuters, AP ja BBC
- **notes:** Mukaan lasketaan sekä uudet valtioiden väliset sodat että uudet sisällissodat. Pelkkä sodanjulistus ilman tosiasiallisia sotatoimia ei riitä. Yksittäinen rajakahakka, terrori-isku tai sisäinen levottomuus ei yksinään tarkoita uuden sodan alkamista. Ennen vuotta 2027 käynnissä olleen konfliktin laajeneminen tai osapuolten vaihtuminen ei sellaisenaan muodosta uutta sotaa.

### 2027_08

- **event_id:** `2027_08`
- **statement:** Uusia Epstein-paljastuksia, mutta ketään ei vangita
- **success_criteria:** Vuoden 2027 aikana julkaistaan tai tulee muuten julkisuuteen uutta, aiemmin julkistamatonta ja olennaista tietoa Jeffrey Epsteiniin, hänen rikoksiinsa, toimintaansa tai hänen verkostoonsa liittyen. Vuoden loppuun mennessä ketään ei vangita tämän uuden tiedon tai siihen liittyvän tutkinnan seurauksena.
- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31
- **search_hints:**
  - Jeffrey Epstein files 2027
  - Epstein documents release
  - Epstein investigation
  - Epstein associates
  - Epstein court documents
  - Epstein revelations
  - Epsteinin asiakirjat
  - Epsteinin verkosto
  - Yhdysvaltain oikeusministeriö ja FBI
  - Reuters, AP, BBC ja oikeusasiakirjat
- **notes:** Paljastuksen tulee sisältää aidosti uutta tietoa, ei vain aiemmin julkistetun aineiston uudelleen käsittelyä. Mukaan lasketaan esimerkiksi uudet asiakirjat, todistajanlausunnot, tutkintatulokset tai luotettavasti vahvistetut tiedot. Ennuste toteutuu vain, jos uusia paljastuksia tulee julki eikä vuoden 2027 aikana ketään vangita niiden perusteella tai niihin liittyvän asian tutkinnassa. Vangitseminen lasketaan mukaan riippumatta siitä, onko henkilö ollut aiemmin vangittuna. Myös aiemmin vangitun henkilön uusi vangitseminen tai vankilaan joutuminen uuden paljastuksen seurauksena estää ennusteen toteutumisen. Pelkkä kuulustelu, syyte tai etsintä ei ole vangitseminen. Vangitsemisen tulee liittyä Epstein-kokonaisuuteen, ei henkilön täysin erilliseen rikosasiaan.

### 2027_09

- **event_id:** `2027_09`
- **statement:** Äärioikeisto voittaa vaalit Euroopassa
- **success_criteria:** Äärioikeistoksi luokiteltu puolue tai vaaliliitto saavuttaa vuoden 2027 aikana Euroopan valtion vaaleissa vaalivoiton. Mukaan lasketaan kansalliset parlamenttivaalit, valtionlaajuiset presidentinvaalit sekä alue- ja paikallisvaalit. Parlamentti- ja alueellisissa tai paikallisissa vaaleissa voitoksi lasketaan suurimman paikkamäärän saavuttaminen kyseisessä vaalissa. Presidentinvaaleissa voitoksi lasketaan ehdokkaan valinta presidentiksi.
- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31
- **search_hints:**
  - Far-right election victory Europe 2027
  - European elections 2027 far right
  - Far-right parties Europe
  - Radical right electoral success
  - Äärioikeisto vaalivoitto Eurooppa
  - Kansalliset parlamenttivaalit 2027
  - Alue- ja paikallisvaalit Euroopassa 2027
  - Presidentinvaalit Euroopassa 2027
  - Politico Europe, Reuters, BBC
  - Chapel Hill Expert Survey
  - European party classifications
- **notes:** Äärioikeistoksi luokittelu perustuu luotettaviin politiikan tutkimuksen lähteisiin tai vakiintuneeseen asiantuntijaluokitukseen, ei yksittäisen uutisotsikon sanavalintaan. Mukaan lasketaan Euroopan valtiot, myös EU:n ulkopuoliset maat. Kansallisten parlamentti- ja presidentinvaalien lisäksi myös alue- ja paikallisvaalit lasketaan. Euroopan parlamentin vaalit eivät yksin riitä. Parlamentti-, alue- ja paikallisvaaleissa suurin paikkamäärä ratkaisee, vaikka puolue ei muodostaisi hallitusta tai alueellista/paikallista johtoa. Presidentinvaaleissa ehdokkaan on tultava valituksi. Pelkkä kannatuksen tai paikkamäärän kasvu ilman vaalivoittoa ei riitä.
### 2027_10

- **event_id:** `2027_10`
- **statement:** Suomen ilmatilaa loukataan
- **success_criteria:** Suomen ilmatilaan tunkeutuu vuoden 2027 aikana luvatta vieraan valtion sotilaallinen tai muu valtiollinen lentävä kohde. Mukaan lasketaan miehitetyt ja miehittämättömät ilma-alukset sekä ohjukset. Loukkauksen tulee olla Suomen viranomaisten tai muun luotettavan tahon vahvistama. Tahallisuutta ei edellytetä.
- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31
- **search_hints:**
  - Finland airspace violation 2027
  - Finnish airspace intrusion
  - Suomen ilmatilaloukkaus
  - Suomen ilmatila ohjus
  - Suomen ilmatila sotilaskone
  - Suomen ilmatila sotilasdrooni
  - Rajavartiolaitos
  - Puolustusvoimat
  - Traficom
  - Reuters, Yle ja viranomaistiedotteet
- **notes:** Mukaan lasketaan vieraan valtion sotilas- ja muut valtiolliset ilma-alukset, myös miehittämättömät ilma-alukset, sekä ohjukset. Ohjuksen ei tarvitse olla ilma-alus: ratkaisevaa on luvaton tunkeutuminen Suomen ilmatilaan. Myös vahingossa tapahtunut loukkaus hyväksytään. Siviili-ilma-alusten aiheuttamat loukkaukset eivät kuulu ennusteeseen. Pelkkä epäily tai vahvistamaton havainto ei riitä.

### 2027_11

- **event_id:** `2027_11`
- **statement:** Tekoälykupla puhkeaa
- **success_criteria:** Vähintään yksi merkittävä ja toimituksellisesti luotettava uutismedia toteaa vuoden 2027 aikana tekoälykuplan puhjenneen. Toteamuksen tulee perustua jo toteutuneeseen markkinoiden, investointien tai tekoälyalan yritystoiminnan merkittävään heikkenemiseen.
- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31
- **search_hints:**
  - AI bubble burst
  - AI bubble has burst
  - Artificial intelligence bubble collapse
  - AI investment collapse
  - AI industry downturn
  - Tekoälykupla puhkeaa
  - Tekoälyalan romahdus
  - Reuters
  - Bloomberg
  - Financial Times
  - The Economist
  - Wall Street Journal
- **notes:** Pelkkä ennuste, varoitus, spekulaatio tai arvio tekoälykuplan mahdollisesta puhkeamisesta ei riitä. Uutismedian tulee esittää kuplan puhkeaminen jo tapahtuneena asiana, ei vain mahdollisena tulevaisuuden kehityksenä. Merkittäväksi mediaksi hyväksytään kansainvälisesti tai kansallisesti vakiintunut uutismedia, jolla on toimituksellinen journalistinen vastuu. Yksittäinen mielipidekirjoitus tai haastateltavan spekulatiivinen lausunto ei yksin riitä.

### 2027_12

- **event_id:** `2027_12`
- **statement:** Ilmastotavoitteista luovutaan
- **success_criteria:** Jokin valtio, Euroopan unioni tai kunta tai kaupunki luopuu vuoden 2027 aikana aiemmin virallisesti hyväksymästään ilmastotavoitteesta tai heikentää sitä olennaisesti. Tavoitteen muuttamisen tai siitä luopumisen tulee olla toimivaltaisen päätöksentekijän virallinen päätös.
- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31
- **search_hints:**
  - Climate target abandoned 2027
  - Climate goal weakened
  - Net zero target scrapped
  - Climate commitment rollback
  - City climate target abandoned
  - Municipal climate target
  - Ilmastotavoitteista luopuminen
  - Hiilineutraaliustavoite peruttu
  - Kuntien ilmastotavoitteet
  - EU climate targets
  - Reuters, AP, Bloomberg ja kansalliset uutismediat
  - Valtioiden, EU:n ja kuntien viralliset päätökset
- **notes:** Mukaan lasketaan valtioiden, EU:n sekä kuntien ja kaupunkien viralliset ilmastotavoitteet. Yritysten, järjestöjen ja yksityishenkilöiden tavoitteita ei lasketa. Olennaiseksi heikentämiseksi katsotaan esimerkiksi tavoitevuoden siirtäminen selvästi myöhemmäksi, tavoitellun päästövähennyksen merkittävä pienentäminen tai tavoitteen poistaminen kokonaan. Pelkkä toimeenpanon viivästyminen, poliittinen keskustelu tai yksittäisen päättäjän lausunto ei riitä.

### 2027_13

- **event_id:** `2027_13`
- **statement:** ”Seuraamme tilannetta huolestuneena ja tuomitsemme teon jyrkästi.”
- **success_criteria:** Jonkin valtion tai kansainvälisen järjestön edustaja käyttää vuoden 2027 aikana julkisessa lausunnossa ennusteen alkuperäistä ilmausta tai sen hyvin läheistä sanamuodollista vastinetta.
- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31
- **search_hints:**
  - "We are watching the situation with concern"
  - "We are deeply concerned"
  - "We strongly condemn"
  - "condemn in the strongest terms"
  - "Seuraamme tilannetta huolestuneena"
  - "Tuomitsemme teon jyrkästi"
  - "tuomitsemme mitä jyrkimmin"
  - "syvästi huolestuneita"
  - Government statements
  - Foreign ministry statements
  - International organization statements
  - Reuters, AP, AFP, Yle ja muut luotettavat uutismediat
- **notes:** Mukaan lasketaan valtioiden ja kansainvälisten järjestöjen edustajien julkiset lausunnot, myös diplomaattien lausunnot. Sanamuodon ei tarvitse olla täysin alkuperäisen kaltainen, mutta sen tulee olla selvästi läheinen vastine sekä huolestuneisuuden ilmaisun että teon jyrkän tuomitsemisen osalta. Lausunnon tulee olla edustajan itsensä tai hänen edustamansa tahon virallinen tai muuten luotettavasti dokumentoitu kannanotto. Pelkkä uutistoimittajan kuvaus, yksityishenkilön kommentti tai vain toisen näistä ajatuksista sisältävä lausunto ei riitä.

### 2027_14

- **event_id:** `2027_14`
- **statement:** USA:n, Venäjän ja Kiinan johtajat samassa valokuvassa
- **success_criteria:** Yhdysvaltain, Venäjän ja Kiinan virassa olevat presidentit esiintyvät vuoden 2027 aikana samassa aidossa valokuvassa. Kaikkien kolmen tulee olla tunnistettavasti samassa kuvassa yhtä aikaa.
- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31
- **search_hints:**
  - US president Russia China presidents same photo 2027
  - Trump Putin Xi Jinping photo
  - US Russia China trilateral meeting
  - Yhdysvaltain Venäjän Kiinan presidentit yhteiskuva
  - Trump Putin Xi yhteiskuva
  - Reuters
  - Associated Press
  - AFP
  - Valkoisen talon tiedotteet
  - Kremlin tiedotteet
  - Kiinan ulkoministeriö
- **notes:** Kaikkien kolmen henkilön tulee olla presidenttejä ja virassa kuvan ottamishetkellä. Pääministerit tai muut valtion edustajat eivät kelpaa presidentin sijaisiksi. Kuvan tulee esittää todellista tilannetta, eikä se saa olla tekoälyn luoma tai digitaalisesti koottu. Kuva voi olla peräisin virallisesta tilaisuudesta tai luotettavasta uutislähteestä.

### 2027_15

- **event_id:** `2027_15`
- **statement:** Annetaan lupa rakentaa uusi kiinalainen datakeskus Suomeen
- **success_criteria:** Suomessa toimivaltainen viranomainen tai muu päätösvaltainen taho myöntää vuoden 2027 aikana luvan uuden datakeskuksen rakentamiseen Suomeen kiinalaiselle yritykselle tai kiinalaisessa määräysvallassa olevalle yritykselle. Mukaan lasketaan myös suomalaisen yhtiön hanke, jos yhtiö on kiinalaisen yrityksen tai sijoittajan omistuksessa tai kiinalaisessa määräysvallassa.
- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31
- **search_hints:**
  - Chinese data center Finland 2027
  - China-owned data centre Finland
  - Chinese investment data center Finland
  - Finland data centre construction permit Chinese company
  - kiinalainen datakeskus Suomi
  - kiinalaisomisteinen datakeskus
  - kiinalaiset datakeskusinvestoinnit Suomessa
  - datakeskuksen rakennuslupa
  - kunnan rakennusvalvonta
  - Lupa- ja valvontavirasto
  - Suomen ympäristökeskus
  - Yle, Helsingin Sanomat, Kauppalehti, Reuters
- **notes:** Datakeskuksen tulee olla uusi rakennushanke, ei olemassa olevan keskuksen laajennus tai pelkkä laitehankinta. Kiinalaiseksi katsotaan yritys, jonka pääkonttori tai tosiasiallinen määräysvalta on Kiinassa, sekä suomalainen yhtiö, jonka omistaa kiinalainen yritys tai sijoittaja tai joka on kiinalaisessa määräysvallassa. Pelkkä kiinalaisen teknologian tai laitteiston käyttö ei riitä. Rakennusluvan tai muun hankkeen toteuttamisen mahdollistavan virallisen luvan tulee olla myönnetty vuoden 2027 aikana.

### 2027_16

- **event_id:** `2027_16`
- **statement:** USA:n ja EU:n välinen kauppasota pahenee
- **success_criteria:** Yhdysvaltojen ja Euroopan unionin välinen kauppakiista kärjistyy vuoden 2027 aikana siten, että jompikumpi osapuoli ottaa käyttöön uusia tai kiristää olemassa olevia merkittäviä kaupan tai taloudellisen yhteistyön rajoitustoimia toista osapuolta vastaan.
- **valid_from:** 2027-01-01
- **deadline:** 2027-12-31
- **search_hints:**
  - US EU trade war escalation 2027
  - US EU tariffs
  - Transatlantic trade dispute
  - US trade restrictions Europe
  - EU retaliatory tariffs US
  - USA EU kauppasota
  - Yhdysvaltain tullit EU:lle
  - EU:n vastatullit
  - Reuters
  - Bloomberg
  - Financial Times
  - Euroopan komissio
  - USTR (Office of the United States Trade Representative)
- **notes:** Mukaan lasketaan esimerkiksi uusien tullien asettaminen tai tullien huomattava korottaminen, tuonti- tai vientikiellot ja -rajoitukset, kauppaan liittyvät talouspakotteet, vientivalvonnan tai muiden kaupan lupaehtojen merkittävä kiristäminen sekä muut vastaavat merkittävät, toiseen osapuoleen kohdistuvat taloudelliset rajoitustoimet. Pelkkä uhkaus, neuvottelujen kariutuminen tai poliittinen lausunto ei riitä. Toimenpiteen tulee olla tosiasiallisesti otettu käyttöön vuoden 2027 aikana, ja sen tulee kohdistua Yhdysvaltojen ja EU:n väliseen kauppaan tai taloudelliseen yhteistyöhön.

## Seurannan toimintaperiaatteet

1. Tarkista jokainen tähän profiiliin kirjattu tapahtuma bingovahdin tehtävätyypin ohjeiden mukaisesti.
2. Säilytä tapahtumien alkuperäinen sanamuoto, tietueiden rakenne ja pysyvät tunnisteet.
3. Älä lisää profiiliin uusia seurattavia tapahtumia ilman käyttäjän tekemää muutosta.
4. Älä keksi puuttuvia onnistumiskriteereitä, aikarajoja tai muita tapahtumakohtaisia ehtoja. Kaikkien tapahtumien aikarajat ovat tässä profiilissa jo määritellyt.
5. Älä käsittele ennusteita, suunnitelmia, huhuja tai osittaisia toteutumisia vahvistettuina toteutumisina.
6. Jos onnistumiskriteeri on tyhjä tai ennusteen sanamuoto on tulkinnanvarainen, älä venytä tulkintaa toteutumisen aikaansaamiseksi. Perustele arvio ja säilytä epävarmuus.
7. Tapahtuman toteutumisajankohdan on oltava välillä 2027-01-01–2027-12-31. Myöhemmin saatu vahvistus hyväksytään vain, jos se osoittaa tapahtuman toteutuneen tämän aikavälin sisällä.
8. Jos luettelo on tyhjä, älä keksi seurattavia tapahtumia. Ilmoita tehtävän tuloksena normaalisti, ettei profiilissa ole vielä seurattavia tapahtumia; älä käsittele tätä teknisenä virheenä.
