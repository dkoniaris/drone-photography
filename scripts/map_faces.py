#!/usr/bin/env python3
"""Αντιστοιχίζει τα hits προσώπων/ανθρώπων (από originals) σε slugs του photos.json."""
import json, sys, os, pathlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import exif
from pathlib import Path

SRC = Path("/tmp/faces_orig.txt")
photos = json.load(open(os.path.expanduser("~/Documents/_Projects/drone-photography/photos.json")))
by_key = {}
for p in photos:
    key = p["slug"].split("-")[-2] + "-" + p["slug"].split("-")[-1]  # YYYYMMDD-HHMMSS
    by_key.setdefault(key, []).append(p["slug"])

hits, excluded, unmatched = 0, set(), []
for line in SRC.read_text().strip().split("\n"):
    f = line.split("\t")
    if len(f) < 5: continue
    path, nf, mf, nh, mh = f[0], int(f[1]), int(f[2]), int(f[3]), int(f[4])
    if not os.path.isabs(path): path = os.path.expanduser("~/Documents/_Projects/drone-originals/") + path
    if nf == 0 and nh == 0: continue
    hits += 1
    try:
        _, dt, _ = exif(Path(path))
    except Exception:
        unmatched.append(path); continue
    key = dt.strftime("%Y%m%d-%H%M%S")
    if key in by_key:
        excluded.update(by_key[key])
    else:
        unmatched.append(path)

out = os.path.expanduser("~/Documents/_Projects/drone-photography/exclude.txt")
Path(out).write_text("\n".join(sorted(excluded)) + "\n")
print(f"hits={hits} excluded_slugs={len(excluded)} unmatched={len(unmatched)}")
print("unmatched sample:", unmatched[:3])
