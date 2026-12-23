#!/usr/bin/env python3
"""Share reminders ticked off on one screen with every screen.

When a reminder is ticked off, the family board leaves a note ("done r07|YYYY-MM-DD") on the issue labelled
"ticks", using the token in its private details. This job adds each note's occurrence to done.json, which every
screen reads, and deletes the note. Only the repository owner's notes count: anyone can try to comment on a public
repository. Runs from .github/workflows/tick-sync.yml.
"""
import json
import os
import re
import urllib.request

API = "https://api.github.com/repos/" + os.environ["GITHUB_REPOSITORY"]
TOKEN = os.environ["GITHUB_TOKEN"]
NOTE = re.compile(r"^done (\S{1,40})\|(\d{4}-\d\d-\d\d)$")


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": "Bearer " + TOKEN, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        text = r.read().decode("utf-8")
        return json.loads(text) if text else None


def ticks(comments, known):
    """(occurrences to tick off, ids of the notes read). A note counts if the owner wrote it and it names a reminder."""
    found, read = [], []
    for c in comments:
        if c.get("author_association") != "OWNER":
            continue
        read.append(c["id"])
        for line in (c.get("body") or "").splitlines():
            m = NOTE.match(line.strip())
            if m and m.group(1) in known:
                found.append("%s|%s" % (m.group(1), m.group(2)))
    return found, read


def main():
    known = {r["id"] for r in json.load(open("reminders.json", encoding="utf-8"))}
    try:
        done = set(json.load(open("done.json", encoding="utf-8")).get("done", []))
    except (OSError, ValueError):
        done = set()
    before, notes = set(done), 0
    for issue in call("GET", "/issues?labels=ticks&state=open&per_page=5"):
        comments = call("GET", "/issues/%d/comments?per_page=100" % issue["number"])
        found, read = ticks(comments, known)
        done.update(found)
        for cid in read:
            call("DELETE", "/issues/comments/%d" % cid)
        notes += len(read)
    if done != before:
        with open("done.json", "w", encoding="utf-8") as f:
            json.dump({"done": sorted(done)}, f, indent=1, ensure_ascii=False)
    print("Read %d notes; %d reminders newly ticked off." % (notes, len(done - before)))


if __name__ == "__main__":
    main()
