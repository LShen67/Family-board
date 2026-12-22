#!/usr/bin/env python3
"""Fetch a player's ECF rapid ratings and save the last 3 months to ecf.json (a private file: see scripts/vault.py)."""
import html
import json
import re
import sys
import time
import urllib.request
from datetime import date

URL = "https://rating.englishchess.org.uk/players?ECF_code="
MONTH = re.compile(r"^[A-Z][a-z]{2} \d{4}$")


def identity():
    """Who to look up: kept in the private details (private.json, opened from the vault), never in this public file."""
    try:
        return json.load(open("private.json", encoding="utf-8")).get("chess") or {}
    except (OSError, ValueError):
        return {}


def text(cell):
    return html.unescape(re.sub(r"<[^>]+>", "", cell)).replace("\xa0", " ").strip()


def main():
    code = identity().get("ecf_code")
    if not code:
        print("Chess ratings are not set up yet (no private details).")
        return
    req = urllib.request.Request(URL + code, headers={"User-Agent": "family-board/1.0"})
    for attempt in range(3):  # the rating sites are sometimes slow: try 3 times, 90 s each
        try:
            page = urllib.request.urlopen(req, timeout=90).read().decode("utf-8", "replace")
            break
        except OSError:
            if attempt == 2:
                raise
            time.sleep(20)
    history = page.split('id="rating_history"', 1)[1]
    rows = []
    for tr in re.findall(r"(?s)<tr>(.*?)</tr>", history):
        cells = [text(c) for c in re.findall(r"(?s)<td[^>]*>(.*?)</td>", tr)]
        # Columns: Standard, Rapid, Blitz, Month, then online ratings
        if len(cells) >= 4 and MONTH.match(cells[3]) and cells[1]:
            rows.append({"month": cells[3], "rating": cells[1]})
    if not rows:
        sys.exit("No rapid ratings found; the ECF page layout may have changed.")
    out = {"updated": date.today().isoformat(), "rapid": rows[:3]}
    with open("ecf.json", "w") as f:
        json.dump(out, f, indent=2)
    print("Saved %d months of ECF ratings." % len(out["rapid"]))   # the ratings themselves stay out of this public log


if __name__ == "__main__":
    main()
