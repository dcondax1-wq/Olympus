"""Data hub 'localmap': where the best website clients are, by place and by trade (Maryland).

  python tools/hubs/localmap_build.py            rebuild (reads the lead lists in the repo + the saved Census counts)
  python tools/hubs/localmap_build.py --census   also refresh the Census files (county shapes, business counts), about 20 MB of downloads
  python tools/hubs/localmap_build.py --offline  same as no flag (never touches the network)

In:  research/web_leads/counties/*.json + tools/web_public/agency/leads/towns/*.json (OpenStreetMap + Overture Maps, public business listings)
     tools/hubs/fixtures/localmap_census.json (county outlines from Census TIGERweb; business counts from Census CBP and Nonemployer Statistics 2023)
Out: tools/web_public/nq/hubs/localmap.json: COUNTS ONLY (a grid of about 0.8 mile squares x trade). No business name, phone, email or address.

A door = a listing with a local phone number and no working website when it was checked in November 2026. One phone number counts once.
A number on more than 3 listings, or a toll-free one, is dropped: that is a chain or a call centre, not a local owner."""
from __future__ import annotations

import csv
import datetime
import glob
import io
import json
import os
import re
import sys
import urllib.request
import zipfile
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CENSUS = os.path.join(ROOT, "tools", "hubs", "fixtures", "localmap_census.json")
FOUND = os.path.join(ROOT, "tools", "hubs", "fixtures", "localmap_found.json")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "localmap.json")
LEADS = os.path.join(ROOT, "tools", "web_public", "agency", "leads")
COUNTIES = os.path.join(ROOT, "research", "web_leads", "counties")
DLAT, DLON = 0.012, 0.0155                     # about 0.83 x 0.83 mile at 39.2 N
BOX = (38.5, 39.75, -78.0, -75.95)             # south, north, west, east: the part of Maryland the lists cover

# id, name, plain example, the listings that belong to it, the Census industry codes that count the same kind of business
TRADES = [
    ("home", "Home trades", "roofers, plumbers, heating, electricians, builders", ("238", "2361", "56173", "56172")),
    ("auto", "Auto shops", "repair, body, tires, towing", ("8111", "48841")),
    ("dental", "Dentists", "dental offices", ("6212",)),
    ("care", "Doctors and care", "clinics, therapy, chiropractors", ("6211", "6213", "6214", "6216")),
    ("beauty", "Hair and beauty", "salons, barbers, nails, tattoo", ("8121",)),
    ("food", "Food and drink", "restaurants, cafes, bakeries, bars", ("7225", "7224", "7223")),
    ("shops", "Shops", "local stores", ("44", "45")),
    ("office", "Office pros", "lawyers, accountants, insurance", ("5411", "5412", "5242")),
]
TID = [t[0] for t in TRADES]
DENTAL = re.compile(r"dent|orthodon|endodon|periodon|oral surg", re.I)
NOT_HOME = re.compile(r"software|computer|\bit (service|consult)|engineering service|sewing|interior design|security|mover|telecom|internet|sign|architect", re.I)
OFFICE = re.compile(r"attorney|law\b|legal|account|tax\b|tax |insurance|bookkeep|notary", re.I)
NICHE = {"auto": "auto", "beauty": "beauty", "food": "food", "retail": "shops", "health": "care"}


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def trade_of(r):
    n, cat = r.get("niche"), str(r.get("category") or "") + " " + str(r.get("kind") or "")
    if n == "health":
        if DENTAL.search(cat):
            return "dental"
        return "care"
    if n == "contractor":
        return None if NOT_HOME.search(cat) else "home"
    if n == "pro":
        return "office" if OFFICE.search(cat) else None
    return NICHE.get(n)


def digits(s):
    d = re.sub(r"\D", "", str(s or ""))
    return d[1:] if len(d) == 11 and d[0] == "1" else d


SAME = {"Mt Airy": "Mount Airy", "Mt Rainier": "Mount Rainier", "Uppr Marlboro": "Upper Marlboro", "Lutherville Timonium": "Lutherville", "Havre De Grace": "Havre de Grace"}


def town(r):
    """one spelling per town ('SYKESVILLE', 'Fort Washington, MD' and 'Mt Airy' are towns we already have)"""
    t = str(r.get("town") or r.get("city") or "").split(",")[0].strip()
    t = t if t[:3] == "BWI" or t == "Havre de Grace" else t.title()
    return SAME.get(t, t)


def rows():
    out, seen = [], set()
    files = sorted(glob.glob(os.path.join(LEADS, "towns", "*.json"))) + sorted(glob.glob(os.path.join(COUNTIES, "*.json")))
    for f in files:
        for r in rj(f).get("leads") or []:
            if r.get("id") and r["id"] not in seen:
                seen.add(r["id"])
                out.append(r)
    return out


def in_poly(x, y, rings):
    hit = False
    for ring in rings:
        j = len(ring) - 1
        for i in range(len(ring)):
            xi, yi = ring[i]
            xj, yj = ring[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                hit = not hit
            j = i
    return hit


def doors(all_rows, keep_found=False):
    """-> (rows that are doors, the count at every step so the page can show how the list shrinks)"""
    step = {"listed": len(all_rows)}
    live = [r for r in all_rows if (r.get("web") or {}).get("verdict") in ("none", "site_down")]
    step["no_site"] = len(live)
    if not keep_found and os.path.exists(FOUND):              # tools/hubs/localmap_lookup.py: a second look found their own site
        gone = set(rj(FOUND)["found"]) | set(rj(FOUND)["back_up"])
        nums = {digits(r.get("phone")) for r in live if r["id"] in gone} - {""}       # a second listing with the same number is the same owner
        live = [r for r in live if r["id"] not in gone and digits(r.get("phone")) not in nums]
    many = Counter(digits(r.get("phone")) for r in live)
    ok, seen = [], set()
    for r in live:
        p = digits(r.get("phone"))
        if len(p) != 10 or p[0:3] in ("800", "833", "844", "855", "866", "877", "888") or many[p] > 3:
            continue
        if p in seen:
            continue
        seen.add(p)
        ok.append(r)
    step["callable"] = len(ok)
    return ok, step


def census_refresh():
    def get(u):
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r:
            return r.read()
    geo = json.loads(get("https://tigerweb.geo.census.gov/arcgis/rest/services/Generalized_ACS2023/State_County/MapServer/11/query?where=STATE%3D%2724%27"
                         "&outFields=NAME,COUNTY&outSR=4326&f=geojson&maxAllowableOffset=0.004&geometryPrecision=4"))
    cbp = zipfile.ZipFile(io.BytesIO(get("https://www2.census.gov/programs-surveys/cbp/datasets/2023/cbp23co.zip")))
    nes = zipfile.ZipFile(io.BytesIO(get("https://www2.census.gov/programs-surveys/nonemployer-statistics/datasets/2023/historical-datasets/nonemp23co.zip")))
    census_write(geo, cbp.read(cbp.namelist()[0]).decode("latin-1"), nes.read(nes.namelist()[0]).decode("latin-1"))


def census_write(geo, cbp_text, nes_text):
    def count(text, col):
        out = defaultdict(lambda: defaultdict(int))
        rd = csv.DictReader(io.StringIO(text))
        rd.fieldnames = [c.strip().strip('"').lower() for c in rd.fieldnames]
        for r in rd:
            if (r.get("fipstate") or r.get("st") or "").strip() != "24":
                continue
            code = re.sub(r"[-/]+$", "", (r.get("naics") or "").strip())
            cty = (r.get("fipscty") or r.get("cty") or "").strip()
            for tid, _n, _e, codes in TRADES:
                if code in codes or (tid == "shops" and code == "44-45"):
                    try:
                        out[cty][tid] += int(r[col])
                    except (ValueError, KeyError):
                        pass
        return {k: dict(v) for k, v in out.items()}
    counties = []
    for f in geo["features"]:
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        rings = [[[round(x, 3), round(y, 3)] for x, y in p[0]] for p in polys if len(p[0]) > 8]
        counties.append({"fips": f["properties"]["COUNTY"], "name": f["properties"]["NAME"], "rings": rings})
    d = {"source": "US Census Bureau: TIGERweb county outlines (ACS 2023), County Business Patterns 2023, Nonemployer Statistics 2023",
         "counties": counties, "staffed": count(cbp_text, "est"), "solo": count(nes_text, "estab")}
    with open(CENSUS, "w", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"))


def second_look():
    """what tools/hubs/localmap_lookup.py found, and an estimate of the sites it could not find: its hit rate is measured on businesses KNOWN
    to have a site (found / known); the same rate is assumed for the rest"""
    if not os.path.exists(FOUND):
        return {}
    f = rj(FOUND)
    hit, seen = f["control"]["found"] / f["control"]["known"], len(f["found"]) / f["looked"]
    left = max(0.0, (seen / hit - seen) / (1 - seen))
    return {"looked": f["looked"], "found": len(f["found"]), "hit100": round(100 * hit), "still100": round(100 * left), "on": f["checked"],
            "down_looked": f["down_looked"], "down_still": f["down_still"], "down_on": f["down_checked"]}


def build():
    cen = rj(CENSUS)
    names = {c["fips"]: c["name"].replace(" city", " City") for c in cen["counties"]}
    all_rows = rows()
    ds, step = doors(all_rows)
    # how often the first map was wrong: rows OpenStreetMap listed without a website, then looked up in a second source
    first = [r for r in all_rows if str(r.get("id")).startswith("osm-")]
    wrong = sum(1 for r in first if (r.get("web") or {}).get("verdict") == "has_site")
    full = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(COUNTIES, "*.json")))
    slug = {re.sub(r"[^a-z]+", "-", n.lower()).strip("-"): f for f, n in names.items()}
    scanned = {slug[s] for s in full if s in slug}
    cells, by_ct, out_n = {}, Counter(), 0
    where = {}
    for r in ds:
        try:
            la, lo = float(r["lat"]), float(r["lon"])
        except (KeyError, TypeError, ValueError):
            out_n += 1
            continue
        if not (BOX[0] <= la < BOX[1] and BOX[2] <= lo < BOX[3]):
            out_n += 1
            continue
        t = trade_of(r)
        k = (int((la - BOX[0]) / DLAT), int((lo - BOX[2]) / DLON))
        c = cells.setdefault(k, {"n": [0] * (len(TID) + 1), "down": 0, "town": Counter(), "zip": Counter()})
        c["n"][TID.index(t) if t else len(TID)] += 1
        c["down"] += (r.get("web") or {}).get("verdict") == "site_down"
        c["town"][town(r)] += 1
        if re.match(r"^\d{5}$", str(r.get("zip") or "")):
            c["zip"][r["zip"]] += 1
        f = next((x["fips"] for x in cen["counties"] if in_poly(lo, la, x["rings"])), None)
        by_ct[(f, t)] += 1
        where[f] = where.get(f, 0) + 1
    tnames = sorted({c["town"].most_common(1)[0][0] for c in cells.values()})
    grid = [[i, j, *c["n"], c["down"], tnames.index(c["town"].most_common(1)[0][0]), int(c["zip"].most_common(1)[0][0]) if c["zip"] else 0]
            for (i, j), c in sorted(cells.items())]

    def tally(fs, ts):
        d = sum(by_ct[(f, t)] for f in fs for t in ts)
        s = sum(cen["staffed"].get(f, {}).get(t, 0) for f in fs for t in ts)
        o = sum(cen["solo"].get(f, {}).get(t, 0) for f in fs for t in ts)
        return {"doors": d, "staffed": s, "solo": o, "per100": round(100 * d / (s + o), 1) if s + o else None, "per100_staffed": round(100 * d / s, 1) if s else None}
    base = tally(scanned, TID)
    trades = [{"id": t[0], "name": t[1], "eg": t[2], **tally(scanned, [t[0]]), "all": sum(c[2 + i] for c in grid)} for i, t in enumerate(TRADES)]
    counties = sorted(({"name": names[f], **tally([f], TID)} for f in scanned), key=lambda c: -c["per100"])
    top = max(trades, key=lambda t: t["per100"])
    built = max(str((r.get("web") or {}).get("checked") or "") for r in ds)
    n = sum(sum(c[2:3 + len(TID)]) for c in grid)
    look = second_look()
    day = lambda d: datetime.date.fromisoformat(d).strftime("%b %d").replace(" 0", " ")  # noqa: E731
    doc = {
        "v": 1, "id": "localmap", "asof": look.get("down_on") or built,
        "headline": "%s are the most open trade: %d of every 100 list a phone but no working website. All trades together: %d of 100."
                    % (top["name"], int(top["per100"] + 0.5), int(base["per100"] + 0.5)),
        "source": "OpenStreetMap contributors (ODbL) and Overture Maps Foundation business listings, checked %s; US Census Bureau business counts 2023" % (day(built) + (" and again " + day(look["down_on"]) if look else "")),
        "box": [BOX[0], BOX[2], DLAT, DLON], "cols": ["row", "col", *TID, "other", "down", "town", "zip"],
        "towns": tnames, "grid": grid, "n": n, "down": sum(c[3 + len(TID)] for c in grid), "steps": step, "off_map": out_n,
        "check": {"first_map_none": len(first), "second_found_site": wrong, **look},
        "base": base, "trades": trades, "counties": counties,
        "outline": [{"name": names[c["fips"]], "full": c["fips"] in scanned, "part": c["fips"] not in scanned and where.get(c["fips"], 0) > 50, "rings": c["rings"]}
                    for c in cen["counties"]],
    }
    return doc


def main():
    if "--census" in sys.argv:
        census_refresh()
    doc = build()
    if doc["n"] < 1000:
        print("localmap: only %d doors, keeping the last good file" % doc["n"])
        return 1
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    print("localmap: %d doors in %d squares, %d KB. %s" % (doc["n"], len(doc["grid"]), os.path.getsize(OUT) // 1024, doc["headline"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
