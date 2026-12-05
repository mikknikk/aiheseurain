# Skeemat

Aiheseurainin aktiivinen runtime käyttää vain V2-sopimuksia. Vanhat runtime-V1-skeemat poistetaan; arkistossa säilytettävää vanhaa aineistoa ei validoida aktiivisen järjestelmän syötteenä.

## Aktiiviset runtime-sopimukset

| Osa | Skeema | Versio |
|---|---|---:|
| Tehtäväpyyntö | [task-request-v2.schema.json](task/task-request-v2.schema.json) | 2.0.0 |
| Run-tietue | [run-v2.schema.json](receiver/run-v2.schema.json) | 2.0.0 |
| Tapahtuma | [event-v2.schema.json](receiver/event-v2.schema.json) | 2.0.0 |
| Toimitusmetadata | [delivery-metadata-v2.schema.json](delivery/delivery-metadata-v2.schema.json) | 2.3.0 |\n| Inbox-siirtokääre | [delivery-envelope-v1.schema.json](delivery/delivery-envelope-v1.schema.json) | 1.0 |
| Tracking-aihe | [topic-v2.schema.json](configuration/topic-v2.schema.json) | 2.0.0 |
| Tehtävätyyppi | [task-type-v2.schema.json](configuration/task-type-v2.schema.json) | 2.0.0 |

## Muut aktiiviset määrityssopimukset

Profiilien, maintenance-tehtävien, production-tehtävien, manuaalipyyntöjen, jonoehdokkaiden ja instanssin asetusten skeemat ovat erillisiä määrityssopimuksia. Niiden oma skeemaversio ei tarkoita vaihtoehtoista runtime-versiota.

## Esimerkit

- [Avoimen seurantajakson tehtäväpyyntö](examples/task-tracking-v2-example.json)
- [Tracking-toimitus 2.3.0](examples/delivery-tracking-v2-example.json)
- [V2-run](examples/run-v2-example.json)
- [Instanssin perustiedot](examples/instance-valid.json)

Kaikki skeemat ja paikalliset viittaukset tarkistetaan komennolla:

```bash
python scripts/validate_schemas.py --check-schemas
```
