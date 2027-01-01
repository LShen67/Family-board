#!/usr/bin/env python3
"""Open a GitHub issue for each important date that is due a reminder today.

Issues in this repository are public, so they carry only the entry's general label ("Birthday") and date.
The real title and any note are in the private details and show on the family board.

GitHub then notifies the repository owner (email / app, per their notification settings).
Runs daily from .github/workflows/reminders.yml.
"""
import calendar
import json
import os
import re
import urllib.parse
import urllib.request
from datetime import date, timedelta

REPO = os.environ["GITHUB_REPOSITORY"]
TOKEN = os.environ["GITHUB_TOKEN"]
API = "https://api.github.com/repos/" + REPO


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
                                 data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": "Bearer " + TOKEN,
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def add_months(d, n):
    y, m = d.year + (d.month - 1 + n) // 12, (d.month - 1 + n) % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))   # 29 Feb -> 28 Feb, 30 Nov + 3 months -> 28 Feb


def next_date(item, today):
    """Next occurrence on or after today. repeat: yearly (default), quarterly, "11 weeks" (any number) or none."""
    parts = [int(x) for x in item["date"].split("-")]
    d = date(*parts) if len(parts) == 3 else date(today.year, parts[0], parts[1])
    repeat = item.get("repeat") or ("none" if item.get("yearly") is False else "yearly")
    step = {"quarterly": 3, "yearly": 12}.get(repeat, 0)
    first, n = d, 0
    while step and d < today:
        n += step
        d = add_months(first, n)
    weeks = re.match(r"([1-9]\d*) weeks$", repeat)
    while weeks and d < today:
        d += timedelta(weeks=int(weeks.group(1)))
    return d


def main():
    today = date.today()
    items = json.load(open("reminders.json", encoding="utf-8"))
    try:
        done = set(json.load(open("done.json", encoding="utf-8")).get("done", []))
    except FileNotFoundError:
        done = set()
    existing = {i["title"] for i in call("GET", "/issues?state=all&labels=reminder&per_page=100")}
    for item in items:
        when = next_date(item, today)
        days = (when - today).days
        lead = item.get("remind_days", 7)
        if days not in (lead, 0):  # once in advance, and again on the day
            continue
        name = item.get("public") or "Reminder"
        occurrence = "%s|%s" % (item["id"], when.isoformat())
        if occurrence in done:
            continue  # already ticked off
        label = "today" if days == 0 else "tomorrow" if days == 1 else "in %d days" % days
        title = "Reminder: %s %s (%s)" % (name, label, when.strftime("%a %-d %b %Y"))
        if title in existing:
            continue
        body = ("%s on %s. The details are on the family board.\n\nWhen it's done, **close this issue** to tick it off. "
                "It will then disappear from the family board on every screen, and no more reminders will be sent "
                "for this date.\n\n<!-- reminder-id: %s -->") % (name, when.strftime("%A %-d %B %Y"), occurrence)
        call("POST", "/issues", {"title": title, "labels": ["reminder"], "body": body})
        print("Created:", title)


if __name__ == "__main__":
    main()
