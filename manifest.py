#!/usr/bin/env python3
"""Merge freshly built states into the release manifest.

Usage: python3 manifest.py manifest.json meta_dir
meta_dir holds <CODE>.json files ({bytes, sha256, built}) from this run's builds.

built_utc (the date the app compares against) is the OLDEST state's build time, so the app
offers updates only once every state has a new file: no update loops while a refresh is
spread over several days. Each state also carries its own "built".
"""
import glob
import json
import os
import sys

path, meta_dir = sys.argv[1], sys.argv[2]
try:
    m = json.load(open(path))
except Exception:
    m = {"states": {}}
old = m.get("built_utc", "")
for code, s in m.get("states", {}).items():
    s.setdefault("built", old)
for f in glob.glob(os.path.join(meta_dir, "*.json")):
    code = os.path.basename(f)[:-5]
    s = json.load(open(f))
    m["states"][code] = {"file": f"{code}.sqlite.gz", **s}
m["states"] = dict(sorted(m["states"].items()))
m["built_utc"] = min((s["built"] for s in m["states"].values() if s.get("built")), default=old)
m["schema"] = 6
m["attribution"] = "© OpenStreetMap contributors, ODbL"
json.dump(m, open(path, "w"), indent=1)
newest = max((s.get("built", "") for s in m["states"].values()), default="")
print(f"{len(m['states'])} states; oldest {m['built_utc']}, newest {newest}")
