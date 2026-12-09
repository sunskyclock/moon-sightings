#!/usr/bin/env python3
"""
Checks the data before it is pushed (the updater runs it, and so does GitHub on every push).

    python3 tools/validate.py                 # check the files as they are
    python3 tools/validate.py --against HEAD  # also refuse changes to dates that were "confirmed" in HEAD

Rules:
  - every committee key is in committees.json (aliases are not used in data files)
  - "start" is a real date; "status" is expected / announced / confirmed
  - "announced" and "confirmed" have at least one https source; "confirmed" has two, from different sites,
    or one from the body's own site (listed in committees.json)
  - month by month a committee's months are 29 or 30 days long, and a start is the day after a new moon or later
    (never before it), and at most 3 days after it
  - a "confirmed" date is never changed or removed (a person does that, with --allow-confirmed-change)
"""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
STATUSES = {"expected", "announced", "confirmed"}


def host(u):
    h = urlparse(u).hostname or ""
    return h[4:] if h.startswith("www.") else h


def load(path_or_text):
    return json.loads(path_or_text)


def check(committees, year, doc, errors):
    months = doc.get("months", {})
    keys = committees["committees"]
    if doc.get("year") != year:
        errors.append(f"{year}.json: 'year' is {doc.get('year')}")
    by_key = {}
    for month, entries in months.items():
        if not (len(month) == 2 and month.isdigit() and 1 <= int(month) <= 12):
            errors.append(f"{year}-{month}: month must be 01..12")
            continue
        for k, e in entries.items():
            where = f"{year}-{month} {k}"
            if k not in keys:
                errors.append(f"{where}: not in committees.json")
                continue
            try:
                d = dt.date.fromisoformat(e.get("start", ""))
            except ValueError:
                errors.append(f"{where}: start is not a date (YYYY-MM-DD)")
                continue
            st = e.get("status")
            if st not in STATUSES:
                errors.append(f"{where}: status must be one of {sorted(STATUSES)}")
            srcs = e.get("sources", [])
            if st in ("announced", "confirmed"):
                if not srcs or not all(s.startswith("https://") for s in srcs):
                    errors.append(f"{where}: {st} needs https sources")
                own = {host(u) for u in keys[k].get("sources", [])}
                hosts = {host(s) for s in srcs}
                if st == "confirmed" and len(hosts) < 2 and not (hosts & own):
                    errors.append(f"{where}: confirmed needs two different sites, or the body's own site")
            nm = e.get("new_moon_utc")
            if nm:
                n = dt.datetime.fromisoformat(nm.replace("Z", "+00:00")).date()
                if d <= n - dt.timedelta(days=1) or d > n + dt.timedelta(days=3):
                    errors.append(f"{where}: start {d} is not 0-3 days after the new moon {n}")
            by_key.setdefault(k, []).append((int(month), d))
    for k, lst in by_key.items():
        lst.sort()
        for (m1, d1), (m2, d2) in zip(lst, lst[1:]):
            if m2 == m1 + 1 and (d2 - d1).days not in (29, 30):
                errors.append(f"{year} {k}: month {m1:02d} would be {(d2 - d1).days} days long")


def confirmed(doc):
    out = {}
    for month, entries in doc.get("months", {}).items():
        for k, e in entries.items():
            if e.get("status") == "confirmed":
                out[(month, k)] = e.get("start")
    return out


def main():
    args = sys.argv[1:]
    against = args[args.index("--against") + 1] if "--against" in args else None
    allow = "--allow-confirmed-change" in args
    errors = []
    committees = load((ROOT / "committees.json").read_text())
    for alias, target in committees.get("aliases", {}).items():
        if target not in committees["committees"]:
            errors.append(f"alias {alias} points to unknown {target}")
    for path in sorted((ROOT / "data").glob("*.json")):
        year = int(path.stem)
        doc = load(path.read_text())
        check(committees, year, doc, errors)
        if against and not allow:
            try:
                old = subprocess.run(["git", "show", f"{against}:data/{path.name}"], cwd=ROOT,
                                     capture_output=True, text=True, check=True).stdout
            except subprocess.CalledProcessError:
                continue          # a new file
            now = confirmed(doc)
            for (month, k), start in confirmed(load(old)).items():
                if now.get((month, k)) != start:
                    errors.append(f"{year}-{month} {k}: confirmed {start} was changed or removed")
    for e in errors:
        print("ERROR", e)
    print("ok" if not errors else f"{len(errors)} problem(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
