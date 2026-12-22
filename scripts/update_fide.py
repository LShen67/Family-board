#!/usr/bin/env python3
"""Fetch a player's FIDE rapid ratings and save the latest months to fide.json (a private file: see scripts/vault.py)."""
import html
import json
import re
import sys
import time
import urllib.request
from datetime import date

URL = "https://ratings.fide.com/profile/"
MONTHS = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}


def identity():
    """Who to look up: kept in the private details (private.json, opened from the vault), never in this public file."""
    try:
        return json.load(open("private.json", encoding="utf-8")).get("chess") or {}
    except (OSError, ValueError):
        return {}


def text(cell):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", cell))).strip()


def main():
    # FIDE publishes one rating list a month. Once this month's row is saved (by this script or by hand),
    # there is nothing new to fetch until next month, so leave the site alone.
    this_month = date.today().strftime("%b %Y")  # e.g. "Dec 2026"
    try:
        saved = json.load(open("fide.json", encoding="utf-8"))
        if saved.get("rapid") and saved["rapid"][0]["month"] == this_month:
            print("fide.json already has %s; nothing to fetch until next month." % this_month)
            return
    except (OSError, ValueError, KeyError, IndexError):
        pass
    fide_id = identity().get("fide_id")
    if not fide_id:
        print("Chess ratings are not set up yet (no private details).")
        return
    req = urllib.request.Request(URL + fide_id, headers={"User-Agent": "family-board/1.0"})
    for attempt in range(2):  # the site is sometimes slow: try twice, 60 s each
        try:
            page = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
            break
        except OSError:
            if attempt == 1:
                raise
            time.sleep(20)
    rows = []
    for tr in re.findall(r"(?s)<tr[^>]*>(.*?)</tr>", page):
        cells = [text(c) for c in re.findall(r"(?s)<td[^>]*>(.*?)</td>", tr)]
        # Columns: Period (e.g. 2026-Nov), Std, Std games, Rapid, Rapid games, Blitz, Blitz games
        m = re.match(r"^(\d{4})-([A-Z][a-z]{2})$", cells[0]) if cells else None
        if m and len(cells) >= 4 and cells[3].isdigit():
            rows.append({"month": m.group(2) + " " + m.group(1), "rating": cells[3]})
    if not rows:
        sys.exit("No FIDE rapid ratings found; the page layout may have changed.")
    out = {"updated": date.today().isoformat(), "rapid": rows[:3]}
    with open("fide.json", "w") as f:
        json.dump(out, f, indent=2)
    print("Saved %d months of FIDE ratings." % len(out["rapid"]))   # the ratings themselves stay out of this public log


if __name__ == "__main__":
    main()
