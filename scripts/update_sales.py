#!/usr/bin/env python3
"""Check HM Land Registry Price Paid Data for new sales in the watched places.

New sales (not seen before) are added to sales.json with today's date, so the
board can show them for 2 days, and kept for 30 days. Older sales are not kept here: my-news reads its 12-month history from Land Registry itself.
A newly watched place starts quietly (its past sales are marked seen, not announced).
Runs daily from .github/workflows/sales.yml.
Contains HM Land Registry data © Crown copyright and database right 2026,
licensed under the Open Government Licence v3.0.
"""
import json
import re
import sys
import os
import urllib.parse
import urllib.request
from datetime import date, timedelta

ENDPOINT = "https://landregistry.data.gov.uk/landregistry/query"
PREFIX = """PREFIX lrppi: <http://landregistry.data.gov.uk/def/ppi/>
PREFIX lrcommon: <http://landregistry.data.gov.uk/def/common/>
"""
SELECT = """SELECT ?tx ?date ?amount ?paon ?saon ?street ?pc WHERE {
  %s
  ?tx lrppi:propertyAddress ?a ; lrppi:pricePaid ?amount ; lrppi:transactionDate ?date .
  OPTIONAL { ?a lrcommon:paon ?paon } OPTIONAL { ?a lrcommon:saon ?saon }
  OPTIONAL { ?a lrcommon:street ?street } OPTIONAL { ?a lrcommon:postcode ?pc }
} ORDER BY DESC(?date) LIMIT 50"""

# Places to watch, in sales_watch.json (private in private mode: see scripts/vault.py). Each has a "name", a "match"
# (the part of the query that picks the addresses) and optionally "min_rooms" (a 3-bed flat = about 4+ habitable rooms,
# bedrooms plus living room). "first" lists places watched before sales.json kept a "places" list, so a newly added
# place starts quietly.
try:
    _w = json.load(open("sales_watch.json", encoding="utf-8"))
except (OSError, ValueError):
    _w = {}
WATCH, FIRST_PLACES = _w.get("places", []), _w.get("first", [])
KEEP_DAYS = 30     # keep every found sale at least this long
RECENT_DAYS = 0    # no backfilled history in this public file (my-news keeps its own, without the owner's sales)


def query(match):
    q = PREFIX + SELECT % match
    url = ENDPOINT + "?" + urllib.parse.urlencode({"query": q})
    req = urllib.request.Request(url, headers={"Accept": "application/sparql-results+json",
                                               "User-Agent": "family-board/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        rows = json.load(r)["results"]["bindings"]
    return [{k: v["value"] for k, v in row.items()} for row in rows]


def titled(text):
    """ST JOHN'S ROAD -> St John's Road (str.title() makes it John'S)"""
    return re.sub(r"[A-Za-z]+(?:'[A-Za-z]+)?", lambda m: m.group(0).capitalize(), text)


def address(row):
    main = " ".join(titled(p) for p in [row.get("paon", ""), row.get("street", "")] if p)
    return (titled(row["saon"]) + ", " + main) if row.get("saon") else main


EPC_API = "https://api.get-energy-performance-data.communities.gov.uk/api"
EPC_TOKEN = os.environ.get("EPC_API_KEY", "")


def epc_get(path, params):
    url = EPC_API + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + EPC_TOKEN,
                                               "Accept": "application/json",
                                               "User-Agent": "family-board/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def find_key(obj, words):
    """Search nested certificate JSON for the first key containing all the words."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if all(w in k.lower() for w in words) and isinstance(v, (int, float, str)) and str(v).strip():
                return v
        for v in obj.values():
            hit = find_key(v, words)
            if hit is not None:
                return hit
    elif isinstance(obj, list):
        for v in obj:
            hit = find_key(v, words)
            if hit is not None:
                return hit
    return None


def tokens(text):
    return set(re.findall(r"[a-z]*\d+[a-z]*", (text or "").lower()))


def words(text):
    """'Flat 3, 12 High St' -> ['3', '12', 'high', 'st'] (Flat, Apartment and so on are written either way)"""
    return [w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if w not in ("flat", "apartment", "apt", "unit")]


def same_home(row, addr):
    """Is this EPC address the home that was sold? A flat needs its own number or letter and then its building's number."""
    have, flat = words(addr), words(row.get("saon"))
    if row.get("saon"):
        building = tokens(row.get("paon")) or set(words(row.get("paon")))   # a building with no number: its name
        return bool(flat) and have[:len(flat)] == flat and building <= set(have[len(flat):])
    want = tokens(row.get("paon"))
    return bool(want) and want <= tokens(addr) and addr.strip().lower().startswith(sorted(want)[0])


def epc_details(row):
    """Habitable rooms and floor area from the property's latest EPC, or {} if not found."""
    if not EPC_TOKEN or not row.get("pc"):
        return {}
    try:
        found = epc_get("/domestic/search", {"postcode": row["pc"]}).get("data") or []
        matches = []
        for c in found:
            addr = " ".join(str(c.get(k) or "") for k in ("addressLine1", "addressLine2", "addressLine3"))
            if same_home(row, addr):
                matches.append(c)
        if not matches:
            return {}
        latest = sorted(matches, key=lambda c: c.get("registrationDate") or "")[-1]
        cert = epc_get("/certificate", {"certificate_number": latest["certificateNumber"]}).get("data", {})
    except Exception as e:  # never let EPC problems stop the price check
        print("EPC lookup failed for", address(row), "-", type(e).__name__, getattr(e, "code", ""))
        return {}
    rooms = find_key(cert, ["habitable"])
    area = find_key(cert, ["total", "floor", "area"])
    out = {}
    try:
        out["rooms"] = int(float(rooms))
    except (TypeError, ValueError):
        pass
    try:
        out["area"] = round(float(area))
    except (TypeError, ValueError):
        pass
    return out


def main():
    today = date.today()
    path = "sales.json"
    state = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"seen": [], "updates": []}
    first_run = not state["seen"]
    seen = set(state["seen"])
    recent_from = (today - timedelta(days=RECENT_DAYS)).isoformat()
    updates = [u for u in state["updates"] if date.fromisoformat(u["found"]) >= today - timedelta(days=KEEP_DAYS)
               or u["sold"][:10] >= recent_from]
    have = {u.get("tx") for u in updates}
    skipped = set(state.get("skipped", []))  # too few rooms: don't look their EPC up again
    places = set(state.get("places", FIRST_PLACES if state["seen"] else []))

    for w in WATCH:
        place_first = first_run or w["name"] not in places   # a new place: its past sales aren't news
        places.add(w["name"])
        for row in query(w["match"]):
            new = row["tx"] not in seen
            seen.add(row["tx"])
            # an older sale from the last 6 months we haven't kept (e.g. seen on the first run): backfill it quietly
            backfill = not new and row["date"][:10] >= recent_from and row["tx"] not in have and row["tx"] not in skipped
            if not new and not backfill:
                continue
            if new and place_first and row["date"][:10] < recent_from:
                continue  # don't announce old sales the first time
            info = epc_details(row)
            if w.get("min_rooms") and info.get("rooms", 99) < w["min_rooms"]:
                print("Skipped (too few rooms):", address(row), info)
                skipped.add(row["tx"])
                continue
            quiet = backfill or place_first
            u = {"place": w["name"], "address": address(row), "price": int(row["amount"]), "sold": row["date"],
                 "found": row["date"][:10] if quiet else today.isoformat(), "tx": row["tx"]}
            u.update(info)
            updates.append(u)
            have.add(row["tx"])
            print("Backfilled:" if quiet else "New sale:", w["name"], address(row), row["amount"], row["date"])

    state = {"checked": today.isoformat(), "seen": sorted(seen), "updates": updates,
             "skipped": sorted(t for t in skipped if t in seen), "places": sorted(places)}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1, ensure_ascii=False)
    print("Seen %d sales, %d recent updates" % (len(seen), len(updates)))


def test_epc():
    """Look up the EPC for the most recent sale in each place (no changes saved)."""
    print("Token present:", bool(EPC_TOKEN))
    for w in WATCH:
        for row in query(w["match"])[:3]:
            print(w["name"], "|", address(row), row.get("pc"), "->", epc_details(row))


if __name__ == "__main__":
    if "--test-epc" in sys.argv:
        test_epc()
    else:
        main()
