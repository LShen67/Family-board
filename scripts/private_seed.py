#!/usr/bin/env python3
"""Fill the private details from the BOARD_PRIVATE secret, when it is new or has changed.

The secret is one line of JSON:
  {"names": {"k1": "...", "k2": "..."},                     who the holiday countdowns are for
   "chess": {"name": "...", "ecf_code": "...", "fide_id": "..."},
   "reminders": {"r01": {"title": "...", "note": "..."}}}   the real title behind each id in reminders.json
Also saves the BOARD_SYNC_TOKEN secret, if there is one (see sync_token).
Runs between `vault.py unseal` and `vault.py seal`, and prints nothing private. Once it has been applied the secret
can be deleted; later changes can also arrive through private/inbox/ (see scripts/vault.py).
"""
import hashlib
import json
import os
import sys

def sync_token():
    """BOARD_SYNC_TOKEN: a GitHub token that can only write issues in this repository. The board uses it to tell the
    other screens when a reminder is ticked off (scripts/sync_ticks.py). It is kept only in the encrypted details."""
    token = os.environ.get("BOARD_SYNC_TOKEN", "").strip()
    if not token or not os.environ.get("PRIVATE_PASSPHRASE", "").strip():
        return
    try:
        current = json.load(open("sync.json", encoding="utf-8"))
    except (OSError, ValueError):
        current = {}
    if current.get("token") != token:
        with open("sync.json", "w", encoding="utf-8") as f:
            json.dump({"token": token}, f)
        print("The token for sharing ticks was saved in the private details.")


sync_token()
seed = os.environ.get("BOARD_PRIVATE", "").strip()
if not seed or not os.environ.get("PRIVATE_PASSPHRASE", "").strip():
    print("No private details to fill in (BOARD_PRIVATE and PRIVATE_PASSPHRASE are both needed).")
    sys.exit(0)
try:
    data = json.loads(seed)
    assert isinstance(data, dict)
except (ValueError, AssertionError):
    print("BOARD_PRIVATE is not valid JSON: ignored.")
    sys.exit(0)
mark = hashlib.sha256(seed.encode("utf-8")).hexdigest()
try:
    current = json.load(open("private.json", encoding="utf-8"))
except (OSError, ValueError):
    current = {}
if current.get("_seed") == mark:
    print("The private details already match the BOARD_PRIVATE secret.")
    sys.exit(0)
data["_seed"] = mark
with open("private.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)
print("Private details filled in: %d reminder titles, %d names, chess %s." % (
    len(data.get("reminders") or {}), len(data.get("names") or {}), "set" if data.get("chess") else "not set"))
