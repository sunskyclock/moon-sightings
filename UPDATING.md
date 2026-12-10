# How the data is updated

A scheduled Claude task runs every 3 hours, and every 30 minutes on the evenings when South Asian and Gulf committees decide (18:30–23:30 in India). Each run follows these steps. A person may follow them too.

## 1. Is there work?

Run `python3 tools/window.py`.

- **"nothing to do"** (exit 3): stop. Do not search, do not commit.
- **"next year: run tools/compute.py N"**:
  - run `pip install ephem` and then `python3 tools/compute.py N`;
  - check that the new file looks right;
  - validate, commit and push (steps 5 and 6).
- **A month and a list of waiting committees:** go on with step 2, for those committees only.

## 2. For each waiting committee, find its decision

Read its entry in `committees.json`: method, sources, time zone (`tz`).

**Sighting committees:**
- They decide on the evening of their own 29th, usually 1 to 3 hours after Maghrib in their time zone.
- If that evening has not come yet where the committee is, skip it this run.
- **One committee at a time.** Never put several committees in one search: a combined search ("India … Hyderabad OR Kerala") finds only the biggest country's news and missed Hyderabad's announcement on 10 Dec 2026.
- **Open every page in its `sources` list first** (home pages and tag pages), and look for the month's announcement there, before any web search. Regional papers are often missing from search engines.
- Then search with each phrase in its `search` list (put the month's name in for `{month}`), then the body's own site, its state news agency and major national newspapers. Search in the local language too, for example:
  - Urdu: رویت ہلال
  - Arabic: رؤية الهلال، ثبوت رؤية هلال شهر …
  - Indonesian: sidang isbat
  - Malay: anak bulan
  - French: nuit du doute
- What to look for: "moon sighted, the month starts tomorrow", or "not sighted, the month completes 30 days".

**Calculation committees** (method `calculation`):
- Their date is already in the file as `expected`.
- Look for the body's own published date: its calendar, imsakiye or announcement.
- If it agrees, mark the entry `confirmed`, with the body's own page as the source.
- If it differs, write the body's own date. Its published date wins over our calculation.

## 3. What counts

- **Only an official decision by the body itself**, published on its own site, by a state news agency, or by **two independent major news outlets** quoting it.
- **Local committees** (for example in India, which announce by WhatsApp and through local Urdu, Malayalam or Tamil papers, with no website of their own):
  - one established regional newspaper that names the committee and gives its decision: `announced`;
  - two different regional papers, or one of them and the next day's reports: `confirmed`.
  - The paper must name the committee itself, not just "the moon was seen in the city". A forwarded WhatsApp message or screenshot is never a source.
- **These are never enough on their own:**
  - observers' sighting reports;
  - social media posts by others;
  - forecasts and "expected" articles;
  - another country's decision.
- **Check the article's real date and the Hijri month named in the text, not the page header.** News sites print misleading "today" stamps.
- **Reject placeholders:** "????", empty templates, and pages for a future month.
- **Never copy from astronomycenter.net (ICOP).** Its terms forbid it. You may look at it only to know where to search.

## 4. Write it

In `data/<year>.json`, under `months` → the month (`"07"`) → the committee key:

```json
"pk-central": {
  "start": "2026-12-11",
  "status": "announced",
  "basis": "not_sighted_30_days",
  "sources": ["https://www.dawn.com/news/...", "https://tribune.com.pk/story/..."],
  "updated": "2026-12-10T16:40Z"
}
```

- **`start`:** the first day of the month in the committee's own country, as `YYYY-MM-DD`.
- **`status`:**
  - `announced`: one official source (for a local committee, one regional paper naming it);
  - `confirmed`: the body's own site, or two different sites.
- **`basis`:** one of:
  - `sighted`;
  - `not_sighted_30_days`;
  - `calculated`;
  - `published table`.
- **`note` (optional):** one short plain sentence, only when something is unusual. For example: "Announced 3 hours later than usual." Never copy article text.
- **Changing an entry:**
  - Never change a `confirmed` entry. If you believe it is wrong, leave it and say so in the commit message.
  - A body that changes its own decision is a person's job.
  - You may change `announced` to `confirmed`, and `expected` to `announced` or `confirmed`.
- **Unusual results:**
  - What counts as unusual: a start earlier than astronomy allows, or more than a day away from the region's other bodies.
  - Write it all the same if the source is official. Saudi Arabia and Afghanistan do this for real.
  - Add a `note` that says so.

## 5. Check

Run `python3 tools/validate.py --against HEAD`. Fix every error before committing. Never weaken the validator to make an entry pass.

## 6. Commit and push

- **One commit per run.** The message says what was added. For example: "1448-07: pk-central (not sighted, 11 Dec), ae-fatwa-council (sighted, 10 Dec)".
- **Push to `main`.** If the push is rejected because the remote moved, pull with rebase, validate again, and push.
- **If nothing was found, commit nothing.**
