# TV-vahti

Seuraa tehtävän aiheeseen liittyviä Suomessa televisiossa esitettäviä ohjelmia. Kattaa koko Suomen televisiokanavat, myös maksukanavat ja alueelliset lähetykset. Pelkkä tilausvideopalvelun saatavuus ei ole TV-esitys. Käytä ohjelmaoppaita ja kanavien omia ohjelmatietoja; varmista tiedot ensisijaisista lähteistä, kun mahdollista.

Tuota item.xml sekä tv-broadcasts.json, jos raportoitavia esityksiä löytyy. Muussa tapauksessa toimita no-report normaalisti. Älä keksi puuttuvia tietoja. Sisällytä tulevat sekä hiljattain menneet, aiemmin raportoimattomat esitykset. Erota uusinnat ja eri kanavien lähetykset toisistaan. Tarkista aiemmat julkaisut feeds/{topic_id}/tv-monitor.xml. Raportoi myös muuttuneet ja perutut lähetykset.

## JSON (schema_version 1.0)

```json
{
  "schema_version": "1.0",
  "topic_id": "muumit",
  "task_type_id": "tv-monitor",
  "broadcasts": [
    {
      "program": {"title": "Ohjelman nimi", "original_title": null, "year": null, "tmdb_id": null, "imdb_id": null},
      "channel": {"name": "Kanavan nimi"},
      "starts_at": "2027-01-02T18:00:00+02:00",
      "ends_at": null,
      "status": "scheduled",
      "observed_at": "2026-12-26T20:00:00+02:00",
      "episode": null,
      "language": {"dialogue": null, "subtitles": []},
      "urls": {"broadcast": null},
      "sources": [{"url": "https://example.org/program"}]
    }
  ]
}
```

Käytä Europe/Helsinki-aikaa ja oikeaa UTC-offsetia. Puuttuvat arvot ovat null, tekstityskielet ISO 639 -koodeja. status: scheduled, completed, cancelled tai unknown. Ohjelman nimi ja kanava ovat pakolliset. Älä sekoita samannimisiä ohjelmia tai jaksoja; käytä saatavilla olevia tunnisteita. Lisää lähde jokaiselle esitykselle. Ryhmittele RSS ohjelmittain ja esitä kanava, päivämäärä, aika, jakso ja lähdelinkki. Merkitse menneet ja perutut esitykset selvästi. Käytä h2-ohjelmaotsikoita ja h3-kanavaotsikoita. Älä toista vanhoja menneitä esityksiä ilman olennaista uutta tietoa.
