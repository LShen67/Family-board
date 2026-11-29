#!/usr/bin/env python3
"""Tick a reminder off (or back on) when its GitHub issue is closed (or reopened).

Writes the occurrence id ("Title|YYYY-MM-DD") to done.json, which the family board
reads to hide it, and which remind.py reads to stop further reminders.
Runs from .github/workflows/reminder-done.yml.
"""
import json
import os
import re
from datetime import datetime

event = json.load(open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8"))
issue = event["issue"]
if "reminder" not in [l["name"] for l in issue.get("labels", [])]:
    raise SystemExit("Not a reminder issue")

m = re.search(r"<!-- reminder-id: (.+?) -->", issue.get("body") or "")
if m:
    rid = m.group(1).strip()
else:  # older issues: "Reminder: <title> in 77 days (Sat 13 Feb 2027)"
    t = re.match(r"Reminder: (.+) (?:today|tomorrow|in \d+ days) \((\w{3} \d{1,2} \w{3} \d{4})\)$", issue["title"])
    if not t:
        raise SystemExit("Could not work out which reminder this is")
    rid = "%s|%s" % (t.group(1), datetime.strptime(t.group(2), "%a %d %b %Y").date().isoformat())

path = "done.json"
data = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"done": []}
done = set(data.get("done", []))
if event["action"] == "closed":
    done.add(rid)
elif event["action"] == "reopened":
    done.discard(rid)
with open(path, "w", encoding="utf-8") as f:
    json.dump({"done": sorted(done)}, f, indent=1, ensure_ascii=False)
print(event["action"], rid)
