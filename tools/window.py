#!/usr/bin/env python3
"""
Says whether the updater has work now, so most runs end at once.

    python3 tools/window.py     # prints the month being decided and the committees still waiting; exit 3 if none

There is work from 12 hours before a new moon until 3.5 days after it (the 29th evenings of every committee, from
the Gulf to New Zealand and the Americas, and the morning after). Outside that, a calculated table may still need a
yearly check: when the current Hijri year has no file for the next year yet and Dhul-Hijjah is near.
"""
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    now = dt.datetime.now(dt.timezone.utc)
    committees = json.loads((ROOT / "committees.json").read_text())["committees"]
    for path in sorted((ROOT / "data").glob("*.json")):
        doc = json.loads(path.read_text())
        for month, entries in doc["months"].items():
            nm = next((e["new_moon_utc"] for e in entries.values() if e.get("new_moon_utc")), None)
            if not nm:
                continue
            t = dt.datetime.fromisoformat(nm.replace("Z", "+00:00"))
            if t - dt.timedelta(hours=12) <= now <= t + dt.timedelta(days=3.5):
                waiting = [k for k in committees if entries.get(k, {}).get("status") not in ("announced", "confirmed")]
                print(f"month {doc['year']}-{month}  new moon {nm}")
                print("waiting:", " ".join(waiting) if waiting else "(none)")
                sys.exit(0 if waiting else 3)
            if month == "12" and t - dt.timedelta(days=30) <= now and not (ROOT / "data" / f"{doc['year'] + 1}.json").exists():
                print(f"next year: run tools/compute.py {doc['year'] + 1}")
                sys.exit(0)
    print("nothing to do")
    sys.exit(3)


if __name__ == "__main__":
    main()
