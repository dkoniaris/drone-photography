#!/usr/bin/env python3
"""Χτίζει assets + photos.json για το site από τα exports του Photos."""
import os, sys, json, datetime, math, pathlib
from collections import Counter
from PIL import Image, ImageStat, ImageFilter
from PIL.ExifTags import TAGS

SRC = pathlib.Path(os.path.expanduser("~/Documents/_Projects/drone-originals"))
SITE = pathlib.Path(os.path.expanduser("~/Documents/_Projects/drone-photography"))
OUT_F = SITE / "assets/p"
OUT_T = SITE / "assets/t"
EXCLUDED = {l.strip() for l in (SITE / "exclude.txt").read_text().split("\n") if l.strip()}

# όνομα, κέντρο (lat, lon)
AREAS = [
    ("komotini",   "Κομοτηνή",                41.117, 25.395),
    ("fanari",     "Φανάρι",                  40.971, 25.142),
    ("arriana",    "Ροδόπη · Αρριανά",        41.100, 25.650),
    ("iasmos",     "Ροδόπη · Ίασμος",         41.115, 25.230),
    ("imeros",     "Ίμερος · Μαρώνεια",       40.930, 25.330),
    ("thassos",    "Θάσος",                   40.730, 24.740),
    ("makri",      "Μάκρη · Αλεξανδρούπολη",  40.847, 25.751),
    ("lefkada",    "Λευκάδα",                 38.770, 20.710),
    ("corfu",      "Κέρκυρα",                 39.700, 19.800),
    ("nafplio",    "Ναύπλιο · Αργολίδα",      37.580, 22.900),
    ("parga",      "Πάργα · Ήπειρος",         39.282, 20.403),
    ("pieria",     "Πιερία · Όλυμπος",        40.020, 22.590),
    ("meteora",    "Μετέωρα",                 39.722, 21.628),
    ("bulgaria",   "Βουλγαρία · Μπόροβετς",    42.274, 23.602),
]

def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    return 6371 * 2 * math.asin(math.sqrt(math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2))

def exif(path):
    im = Image.open(path)
    e = im.getexif()
    gps, dt = None, None
    if e:
        raw = e.get_ifd(0x8769).get(36867) or e.get(306)  # DateTimeOriginal / DateTime
        if raw:
            try: dt = datetime.datetime.strptime(str(raw).strip(), "%Y:%m:%d %H:%M:%S")
            except Exception: pass
        if dt is None:
            dt = datetime.datetime.fromtimestamp(path.stat().st_mtime)
        g = e.get_ifd(0x8825) if hasattr(e, "get_ifd") else {}
        if g:
            def dms(t):
                return float(t[0]) + float(t[1])/60 + float(t[2])/3600
            try:
                lat = dms(g[2]); lon = dms(g[4])
                if g.get(1) in ("S", b"S"): lat = -lat
                if g.get(3) in ("W", b"W"): lon = -lon
                if abs(lat) > 0.1: gps = (lat, lon)
            except Exception: pass
    return im, dt, gps

def dhash(im):
    g = im.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    px = list(g.get_flattened_data())
    bits = 0
    for row in range(8):
        for col in range(8):
            bits = (bits << 1) | (1 if px[row*9+col] > px[row*9+col+1] else 0)
    return bits

def hamming(a, b):
    return bin(a ^ b).count("1")

def sharpness(im):
    g = im.convert("L").resize((480, 270))
    e = g.filter(ImageFilter.FIND_EDGES)
    return round(ImageStat.Stat(e).stddev[0] * ImageStat.Stat(g).stddev[0], 1)

def main():
    OUT_F.mkdir(parents=True, exist_ok=True); OUT_T.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in SRC.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".heic"))
    photos, seen = [], set()
    for n, f in enumerate(files, 1):
        try:
            im, dt, gps = exif(f)
        except Exception as e:
            print("skip", f.name, e); continue
        key = (f.stat().st_size, im.size)
        if key in seen: continue
        seen.add(key)
        area, dist = "other", 999
        if gps:
            for aid, name, la, lo in AREAS:
                d = hav(gps, (la, lo))
                if d < dist: area, dist = aid, d
            if dist > 25: area = "other"
        slug = f"{area}-{dt:%Y%m%d-%H%M%S}" if dt else f"{area}-{f.stem}"
        slug = slug.lower().replace(" ", "")
        if slug in EXCLUDED:  # πρόσωπα/προσωπικές φωτογραφίες
            continue
        import hashlib
        photos.append({"hash": dhash(im), "md5": hashlib.md5(f.read_bytes()).hexdigest(),
                       "slug": slug, "src": str(f), "area": area,
                       "dt": dt, "date": dt.strftime("%Y-%m-%d") if dt else "",
                       "lat": round(gps[0], 5) if gps else None, "lon": round(gps[1], 5) if gps else None,
                       "w": im.size[0], "h": im.size[1], "score": round(sharpness(im), 1)})
        if n % 50 == 0: print("read", n, "/", len(files), flush=True)

    # dedupe: ίδιο αρχείο, οπτικά ίδιο, ή ριπή (ίδια σκηνή μέσα σε 3') — κρατάμε το πιο καθαρό
    before = len(photos)
    photos.sort(key=lambda p: (-p["score"], -p["w"] * p["h"]))
    kept, seen_md5 = [], set()
    for p in photos:
        if p["md5"] in seen_md5:
            continue
        t = p["dt"]
        dup = False
        for k in kept:
            if k["area"] != p["area"]:
                continue
            d = hamming(k["hash"], p["hash"])
            if d <= 6 or (d <= 14 and t and k["dt"] and abs((k["dt"] - t).total_seconds()) <= 180):
                dup = True
                break
        if dup:
            continue
        seen_md5.add(p["md5"])
        kept.append(p)
    photos = kept
    print(f"dedupe: {before} -> {len(photos)}", flush=True)

    # χειροκίνητες εξαιρέσεις περιοχής
    for p in photos:
        if p["slug"] in ("other-20250227-030711",): p["area"] = "komotini"

    # όσες δεν έχουν GPS: αν την ίδια μέρα έχουμε >=3 φωτό γνωστής περιοχής, παίρνουν εκείνη
    byday = {}
    for p in photos:
        if p["area"] != "other" and p["date"]:
            byday.setdefault(p["date"], []).append(p["area"])
    for p in photos:
        if p["area"] == "other" and p["date"]:
            c = Counter(byday.get(p["date"], []))
            if c and c.most_common(1)[0][1] >= 3:
                p["area"] = c.most_common(1)[0][0]

    # dedupe slugs
    used = {}
    for p in photos:
        s = p["slug"]
        if s in used:
            used[s] += 1; p["slug"] = f"{s}-{used[s]}"
        else: used[s] = 1

    for i, p in enumerate(photos, 1):
        im = Image.open(p["src"]).convert("RGB")
        im = im.resize((1500, round(1500 * im.size[1] / im.size[0])), Image.Resampling.LANCZOS)
        im.save(OUT_F / f"{p['slug']}.jpg", quality=76, optimize=True, progressive=True)
        t = im.copy(); t.thumbnail((640, 640), Image.Resampling.LANCZOS)
        t.save(OUT_T / f"{p['slug']}.jpg", quality=70, optimize=True, progressive=True)
        p["ar"] = round(p["h"] / p["w"], 3)
        if i % 50 == 0: print("write", i, "/", len(photos), flush=True)

    rank = {a[0]: i for i, a in enumerate(AREAS)}
    photos.sort(key=lambda p: p["date"], reverse=True)          # νεότερες πρώτα
    photos.sort(key=lambda p: rank.get(p["area"], 99))          # σταθερό: ανά περιοχή
    keep = {p["slug"] + ".jpg" for p in photos}
    for d in (OUT_F, OUT_T):                      # καθάρισμα ορφανών
        for f in d.iterdir():
            if f.suffix == ".jpg" and f.name not in keep: f.unlink()
    for p in photos:
        p.pop("src"); p.pop("md5"); p.pop("dt"); del p["w"], p["h"]
    (SITE / "photos.json").write_text(json.dumps(photos, ensure_ascii=False, separators=(",", ":")))
    counts = {}
    for p in photos: counts[p["area"]] = counts.get(p["area"], 0) + 1
    print("total", len(photos), counts)

if __name__ == "__main__":
    main()
