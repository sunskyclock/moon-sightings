# Moon sightings

When does each Islamic month start? It depends on whose announcement you follow. Countries, and often communities within
one country, follow different moon-sighting committees, so the same month can start on different days. In 2026,
Eid al-Fitr fell on three different days around the world.

This repository records, for each committee, the day each month starts:

- **Calculated committees** are filled a year ahead. These are Turkey's Diyanet, the European Council for Fatwa and
  Research, ISNA, Muhammadiyah, Singapore and Australia, plus Saudi Arabia's Umm al-Qura calendar.
- **Sighting committees** are filled on the evening of their 29th, from their official announcements.

The data is updated every few hours around each new moon by a scheduled AI task. It follows the written rules in
[UPDATING.md](UPDATING.md), and an automatic check ([tools/validate.py](tools/validate.py)) guards every change.

## Use it freely

Public domain ([CC0 1.0](LICENSE)). Use it in any app or site, with or without credit. No key, no sign-up.

```
https://raw.githubusercontent.com/sunskyclock/moon-sightings/main/committees.json
https://raw.githubusercontent.com/sunskyclock/moon-sightings/main/data/1448.json
```

Please cache it. It changes at most a few times a day, around the new moon.

## The files

**`committees.json`** describes each committee:

- `name`: who it is.
- `covers`: whom it serves.
- `suggest`: the places whose users would pick it. These are country codes, and region codes such as `IN-TG` where a
  country is split.
- `method`: `sighting` or `calculation`.
- `announces`: which months it was seen announcing.
- `tz` and `site`: where its 29th evening falls.
- `sources`: where it publishes.

Aliases give common choices a plain name: `follow-saudi`, `follow-turkey` and `global-calculation`.

**`data/<Hijri year>.json`** holds the dates:

```json
{
 "year": 1448,
 "months": {
  "07": {
   "pk-central": { "start": "2026-12-11", "status": "announced", "basis": "not_sighted_30_days",
                   "sources": ["https://…"], "updated": "2026-12-10T16:40Z" }
  }
 }
}
```

- `start`: the first day of the month in that committee's country.
- `status`:
  - `expected`: calculated by us and not yet checked against the body;
  - `announced`: from one official source;
  - `confirmed`: from the body's own site, or from two different sites.
- `basis`: `sighted`, `not_sighted_30_days`, `calculated` or `published table`.
- A committee with no entry for a month has not announced yet, or does not announce that month. Many bodies announce
  only Ramadan, Shawwal and Dhul-Hijjah. In that case, fall back to a calculation, or to the user's own answer.

## Reporting a mistake

Open an issue with the official announcement's link. A person corrects confirmed dates.
