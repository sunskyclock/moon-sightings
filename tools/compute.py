#!/usr/bin/env python3
"""
Works out the start of each month for the committees that decide by calculation, so their dates are known a year
ahead. The results are written as status "expected": the updater later checks them against each body's own published
calendar and marks them "confirmed" with the source.

    pip install ephem
    python3 tools/compute.py 1448          # fills data/1448.json (keeps entries that are already there)

Rules (see committees.json):
  global 5/8   tr-diyanet, eu-ecfr, na-fcna-isna, id-muhammadiyah: the month starts the next day if, at a sunset before
               00:00 UTC, the moon anywhere on Earth (60S-60N) is at least 5 deg high and 8 deg from the sun, after
               the new moon.
  umm al-qura  sa-supreme-court (its civil calendar, for months the court does not rule on): the month starts the next
               day if the new moon is before sunset at Mecca and the moon sets after the sun there.
  mabims       sg-muis: at sunset in Singapore the moon is at least 3 deg high and 6.4 deg from the sun.
  born before sunset   au-anic: the new moon is before sunset in Sydney.
Otherwise the month starts a day later (the previous month has 30 days).
"""
import datetime as dt
import json
import math
import sys
from pathlib import Path

import ephem

ROOT = Path(__file__).resolve().parent.parent
UTC = dt.timezone.utc


def sunset(lat, lon, day):
    """Sunset (UTC datetime) at a place on a civil day; None where the sun does not set."""
    o = ephem.Observer()
    o.lat, o.lon = str(lat), str(lon)
    o.pressure = 0
    o.horizon = "-0:34"
    noon = dt.datetime(day.year, day.month, day.day, 12, tzinfo=UTC) - dt.timedelta(hours=lon / 15)
    o.date = ephem.Date(noon.replace(tzinfo=None))
    try:
        return ephem.Date(o.next_setting(ephem.Sun())).datetime().replace(tzinfo=UTC), o
    except (ephem.AlwaysUpError, ephem.NeverUpError):
        return None, o


def moon_at(o, when):
    o.date = ephem.Date(when.replace(tzinfo=None))
    m, s = ephem.Moon(o), ephem.Sun(o)
    alt = math.degrees(m.alt)
    elong = math.degrees(ephem.separation(m, s))
    return alt, elong


def moonset_after_sunset(lat, lon, day):
    ss, o = sunset(lat, lon, day)
    if ss is None:
        return False, None
    o.date = ephem.Date((ss - dt.timedelta(hours=6)).replace(tzinfo=None))
    try:
        ms = ephem.Date(o.next_setting(ephem.Moon())).datetime().replace(tzinfo=UTC)
    except (ephem.AlwaysUpError, ephem.NeverUpError):
        return False, ss
    return ms > ss, ss


def global_58(conj, day):
    """True if somewhere on Earth, at a sunset on `day` before 24:00 UTC and after the new moon, alt>=5 and elong>=8."""
    end = dt.datetime(day.year, day.month, day.day, tzinfo=UTC) + dt.timedelta(days=1)
    for lat in range(-60, 61, 5):
        for lon in range(-180, 180, 5):
            ss, o = sunset(lat, lon, day)
            if ss is None or ss >= end or ss <= conj:
                continue
            alt, elong = moon_at(o, ss)
            if alt >= 5 and elong >= 8:
                return True
    # the Istanbul 2016 exception: met only on the American mainland after 00:00 UTC still counts, when the new moon
    # came before dawn (fajr) in New Zealand
    o = ephem.Observer(); o.lat, o.lon, o.pressure, o.horizon = "-41.29", "174.78", 0, "-18"
    o.date = ephem.Date(dt.datetime(day.year, day.month, day.day, 6).replace(tzinfo=None))
    fajr_nz = ephem.Date(o.next_rising(ephem.Sun(), use_center=True)).datetime().replace(tzinfo=UTC)
    if conj >= fajr_nz:
        return False
    for lat in range(-55, 61, 5):
        for lon in range(-170, -34, 5):
            ss, o = sunset(lat, lon, day)
            if ss is None or ss <= conj:
                continue
            alt, elong = moon_at(o, ss)
            if alt >= 5 and elong >= 8:
                return True
    return False


def local_rule(conj, day, lat, lon, test):
    ss, o = sunset(lat, lon, day)
    if ss is None or ss <= conj:
        return False
    return test(o, ss, lat, lon, day)


def start_after(conj, tz_hours, passes):
    """The first day a month can start: the day after the first evening (from the new moon's local date) that passes."""
    d0 = (conj + dt.timedelta(hours=tz_hours)).date()
    for k in range(0, 3):
        if passes(d0 + dt.timedelta(days=k)):
            return d0 + dt.timedelta(days=k + 1)
    return d0 + dt.timedelta(days=3)


def new_moons(year):
    """New moons for Muharram of `year` AH through Muharram of the next year (13)."""
    # Muharram 1448 began in mid-June 2026; each Hijri year is about 354.37 days
    approx = dt.datetime(2026, 6, 1, tzinfo=UTC) + dt.timedelta(days=(year - 1448) * 354.367)
    d = ephem.Date(approx.replace(tzinfo=None))
    out = []
    for _ in range(13):
        d = ephem.next_new_moon(d)
        out.append(ephem.Date(d).datetime().replace(tzinfo=UTC))
        d = ephem.Date(d + 1)
    return out


RULES = {
    "global-5-8": (lambda c: start_after(c, 0, lambda day: global_58(c, day)),
                   ["tr-diyanet", "eu-ecfr", "na-fcna-isna", "id-muhammadiyah"]),
    "umm-al-qura": (lambda c: start_after(c, 3, lambda day: local_rule(c, day, 21.4225, 39.8262,
                    lambda o, ss, la, lo, d: moonset_after_sunset(la, lo, d)[0])), ["sa-supreme-court"]),
    "mabims-singapore": (lambda c: start_after(c, 8, lambda day: local_rule(c, day, 1.29, 103.85,
                         lambda o, ss, la, lo, d: (lambda a, e: a >= 3 and e >= 6.4)(*moon_at(o, ss)))), ["sg-muis"]),
    "born-before-sunset-sydney": (lambda c: start_after(c, 10, lambda day: local_rule(c, day, -33.87, 151.21,
                                  lambda o, ss, la, lo, d: True)), ["au-anic"]),
}


def main():
    year = int(sys.argv[1]) if len(sys.argv) > 1 else 1448
    path = ROOT / "data" / f"{year}.json"
    doc = json.loads(path.read_text()) if path.exists() else {"year": year, "months": {}}
    now = dt.datetime.now(UTC).strftime("%Y-%m-%dT%H:%MZ")
    conjs = new_moons(year)
    for rule, (fn, keys) in RULES.items():
        starts = [fn(c) for c in conjs]
        for i in range(12):
            month = f"{i + 1:02d}"
            for k in keys:
                m = doc["months"].setdefault(month, {})
                if k in m and m[k].get("status") in ("announced", "confirmed"):
                    continue          # never replace what a body announced
                m[k] = {"start": starts[i].isoformat(), "status": "expected", "basis": "calculated",
                        "rule": rule, "new_moon_utc": conjs[i].strftime("%Y-%m-%dT%H:%MZ"), "updated": now}
            print(f"{rule:28s} {year}-{month}  new moon {conjs[i]:%Y-%m-%d %H:%M}Z  start {starts[i]}")
        # the next year's Muharram, so the length of Dhul-Hijjah is known
        print(f"{rule:28s} {year + 1}-01  start {starts[12]}")
    # Turkey publishes its own table, which can differ from the bare 5/8 rule (Jumada al-Ula 1448 is a day earlier):
    # take Diyanet's table through the Aladhan API when it can be reached
    for i in range(12):
        try:
            import urllib.request
            url = f"https://api.aladhan.com/v1/hToGCalendar/{i + 1}/{year}?calendarMethod=DIYANET"
            with urllib.request.urlopen(url, timeout=20) as r:
                g = json.load(r)["data"][0]["gregorian"]["date"]          # "16-06-2026"
            d, mo, y = g.split("-")
            m = doc["months"][f"{i + 1:02d}"]
            if m["tr-diyanet"]["status"] == "expected":
                m["tr-diyanet"].update(start=f"{y}-{mo}-{d}", basis="published table", rule="diyanet-table",
                                       source="https://api.aladhan.com/v1/islamicCalendar/methods")
        except Exception as e:
            print("Diyanet table not reached, kept the 5/8 rule for", f"{year}-{i + 1:02d}:", e)
            break
    doc["months"] = dict(sorted(doc["months"].items()))
    path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    print("wrote", path)


if __name__ == "__main__":
    main()
