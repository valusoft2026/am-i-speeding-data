#!/usr/bin/env python3
"""Pick which states the next run rebuilds.

Usage: python3 plan.py manifest.json   (prints a JSON list like ["VA:virginia", ...])

Each state is rebuilt once its file is older than STALE_DAYS, at most BATCH states per run,
oldest first. The workflow runs daily, so a monthly refresh is spread over a few days and a
state Geofabrik turned away is simply tried again the next day.
FORCE (env): "all", or state codes like "VA MD", to rebuild those now.
"""
import datetime
import json
import os
import sys

STALE_DAYS = 25
BATCH = 17
SCHEMA = 6  # files older than this (e.g. no plate readers yet) are due now

states = [l.strip() for l in open(os.path.join(os.path.dirname(__file__) or ".", "states.txt")) if l.strip()]
try:
    man = json.load(open(sys.argv[1]))
except Exception:
    man = {}
built = {k: v.get("built", man.get("built_utc", "")) for k, v in man.get("states", {}).items()}
schema = {k: v.get("schema", 0) for k, v in man.get("states", {}).items()}

force = os.environ.get("FORCE", "").strip().upper()
if force == "ALL":
    pick = states
elif force:
    want = set(force.replace(",", " ").split())
    pick = [s for s in states if s.split(":")[0] in want]
else:
    now = datetime.datetime.now(datetime.timezone.utc)

    def age(s):
        b = built.get(s.split(":")[0], "")
        try:
            return (now - datetime.datetime.fromisoformat(b.replace("Z", "+00:00"))).days
        except ValueError:
            return 9999  # never built
    stale = [s for s in states if age(s) >= STALE_DAYS or schema.get(s.split(":")[0], 0) < SCHEMA]
    pick = sorted(stale, key=lambda s: (schema.get(s.split(":")[0], 0), -age(s)))[:BATCH]
print(json.dumps(pick))
