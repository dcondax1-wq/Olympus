"""Data hub `newbiz` (lane d-newbiz, 2026-12-26): applications to start a business, by state and week (US Census Business Formation Statistics).
    python -X utf8 tools/hubs/newbiz_build.py [--offline]      # about 10 s; writes tools/web_public/nq/hubs/newbiz.json
Free official files, no key. Any failure (or --offline) keeps the last good json. An application is an EIN request, not an open shop: the share that has a
payroll within a year is in the file too (`formed`). State borders and people counts are Census files and are kept from the last json when they fail."""
from __future__ import annotations

import csv
import io
import json
import os
import struct
import sys
import urllib.request
import zipfile

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web_public", "nq", "hubs", "newbiz.json")
BFS = "https://www.census.gov/econ/bfs/"
WEEKS = 4                                                  # one frame = 4 weeks added together (single weeks swing with holidays)
FRAMES = 39                                                # 3 years
FIP = {"01": "AL", "02": "AK", "04": "AZ", "05": "AR", "06": "CA", "08": "CO", "09": "CT", "10": "DE", "11": "DC", "12": "FL", "13": "GA", "15": "HI", "16": "ID", "17": "IL", "18": "IN", "19": "IA",
       "20": "KS", "21": "KY", "22": "LA", "23": "ME", "24": "MD", "25": "MA", "26": "MI", "27": "MN", "28": "MS", "29": "MO", "30": "MT", "31": "NE", "32": "NV", "33": "NH", "34": "NJ", "35": "NM", "36": "NY",
       "37": "NC", "38": "ND", "39": "OH", "40": "OK", "41": "OR", "42": "PA", "44": "RI", "45": "SC", "46": "SD", "47": "TN", "48": "TX", "49": "UT", "50": "VT", "51": "VA", "53": "WA", "54": "WV", "55": "WI", "56": "WY"}


def get(url):
    r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (data hub builder)"})
    with urllib.request.urlopen(r, timeout=60) as f:
        return f.read(), f.headers.get("Last-Modified", "")


def rows(b):
    return list(csv.DictReader(io.StringIO(b.decode("utf-8-sig", "replace"))))


def frames(rs, key, n=FRAMES):
    """[(year, last week, {state: sum of 4 weeks})], newest last, stepping back 4 weeks at a time; a frame needs every state in every week."""
    wk = {}
    for r in rs:
        if r[key] not in ("", None):
            wk.setdefault((int(r["Year"]), int(r["Week"])), {})[r["State"]] = int(float(r[key]))
    ks = sorted(k for k, v in wk.items() if len(v) == 51)
    out, i = [], len(ks)
    while i >= WEEKS and len(out) < n:
        g = ks[i - WEEKS:i]
        out.append((g[-1][0], g[-1][1], {s: sum(wk[k][s] for k in g) for s in wk[g[-1]]}))
        i -= WEEKS
    return out[::-1], ks, wk


def year_ago(ks, wk, s):
    """the same 4 week numbers one year earlier."""
    g = [(y - 1, w) for y, w in ks[-WEEKS:]]
    return sum(wk[k][s] for k in g) if all(k in wk for k in g) else None


def shapes(b):
    """state rings from the Census 1:20m file, as lon / lat."""
    z = zipfile.ZipFile(io.BytesIO(b))
    shp = z.read(next(n for n in z.namelist() if n.endswith(".shp")))
    dbf = z.read(next(n for n in z.namelist() if n.endswith(".dbf")))
    nrec, head, rec = struct.unpack("<IHH", dbf[4:12])
    flds, p, off = {}, 32, 1
    while dbf[p] != 13:
        nm, ln = dbf[p:p + 11].split(b"\0")[0].decode(), dbf[p + 16]
        flds[nm] = (off, ln); off += ln; p += 32
    st = [dbf[head + i * rec + flds["STUSPS"][0]:][:2].decode() for i in range(nrec)]
    out, p, i = {}, 100, 0
    while p < len(shp):
        ln = struct.unpack(">i", shp[p + 4:p + 8])[0] * 2
        c = shp[p + 8:p + 8 + ln]; p += 8 + ln
        parts, pts = struct.unpack("<ii", c[36:44])
        ix = list(struct.unpack(f"<{parts}i", c[44:44 + 4 * parts])) + [pts]
        xy = struct.unpack(f"<{2 * pts}d", c[44 + 4 * parts:44 + 4 * parts + 16 * pts])
        out[st[i]] = [[(xy[2 * j], xy[2 * j + 1]) for j in range(ix[q], ix[q + 1])] for q in range(parts)]
        i += 1
    return out


def project(st, lon, lat):
    """Albers equal area (lower 48); Alaska and Hawaii are moved under the southwest, Alaska at a third of its size."""
    from math import cos, pi, sin, sqrt
    if st == "HI":
        return (lon + 157.5) * 1.0 - 9.5, (lat - 20.5) * 1.0 - 12.6
    if st == "AK":
        lon = lon - 360 if lon > 0 else lon
        return (lon + 152) * 0.17 - 16.0, (lat - 63) * 0.34 - 11.6
    r = pi / 180
    n = (sin(29.5 * r) + sin(45.5 * r)) / 2
    c = cos(29.5 * r) ** 2 + 2 * n * sin(29.5 * r)
    p, p0, t = sqrt(c - 2 * n * sin(lat * r)) / n, sqrt(c - 2 * n * sin(38 * r)) / n, n * (lon + 96) * r
    return p * sin(t) * 50, (p0 - p * cos(t)) * 50


def thin(ring, tol):
    """Douglas-Peucker."""
    if len(ring) < 3:
        return ring
    keep, stack = {0, len(ring) - 1}, [(0, len(ring) - 1)]
    while stack:
        a, b = stack.pop()
        (x0, y0), (x1, y1) = ring[a], ring[b]
        L = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** .5
        best, k = 0, None
        for i in range(a + 1, b):
            x, y = ring[i]
            d = abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / L if L > 1e-9 else ((x - x0) ** 2 + (y - y0) ** 2) ** .5
            if d > best:
                best, k = d, i
        if best > tol:
            keep.add(k); stack += [(a, k), (k, b)]
    return [ring[i] for i in sorted(keep)]


def area(r):
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(r, r[1:] + r[:1]):
        k = x0 * y1 - x1 * y0
        a += k; cx += (x0 + x1) * k; cy += (y0 + y1) * k
    return (abs(a) / 2, cx / (3 * a), cy / (3 * a)) if a else (0, 0, 0)


def atlas():
    out = {}
    for st, rings in shapes(get("https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_us_state_20m.zip")[0]).items():
        if st == "PR":
            continue
        R = sorted(([project(st, *p) for p in r] for r in rings), key=lambda r: -area(r)[0])
        R = [R[0]] + [r for r in R[1:] if area(r)[0] > 0.12][:6]
        big = area(R[0])
        out[st] = {"c": [round(big[1], 2), round(big[2], 2)], "a": round(sum(area(r)[0] for r in R), 2),
                   "r": [[round(v, 2) for p in thin(r, 0.05) for v in p] for r in R]}
    return out


def formed(mon):
    """share of applications whose business had a payroll within 4 quarters, newest full year (US, seasonally unadjusted)."""
    v = {(r["series"], int(r["year"])): [r[m] for m in ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")]
         for r in mon if r["geo"] == "US" and r["naics_sector"] == "TOTAL" and r["sa"] == "U" and r["series"] in ("BA_BA", "BF_BF4Q", "BA_HBA")}
    full = [y for (s, y), x in v.items() if s == "BF_BF4Q" and all(q.strip().isdigit() for q in x)]
    if not full:
        return None
    y = max(full)
    s = lambda k: sum(int(q) for q in v[(k, y)])
    return {"year": y, "applications": s("BA_BA"), "with_payroll_in_a_year": s("BF_BF4Q"), "pct": round(100 * s("BF_BF4Q") / s("BA_BA"), 1), "likely_pct": round(100 * s("BF_BF4Q") / s("BA_HBA"), 1)}


def kinds(mon):
    """which kinds of business: last 12 months with data against the 12 before (US, unadjusted)."""
    N = {"NAICS23": "Construction", "NAICSRET": "Retail", "NAICS54": "Professional services", "NAICS72": "Food and lodging", "NAICS81": "Personal and repair services", "NAICS56": "Cleaning, landscaping, admin",
         "NAICS62": "Health care", "NAICSTW": "Transport", "NAICS53": "Real estate", "NAICS71": "Arts, sports, fun"}
    out, last = [], ""
    for k, nm in N.items():
        x = []
        for r in sorted((r for r in mon if r["geo"] == "US" and r["naics_sector"] == k and r["sa"] == "U" and r["series"] == "BA_BA"), key=lambda r: int(r["year"])):
            for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")):
                if (r[m] or "").strip().isdigit():
                    x.append((f"{r['year']}-{i + 1:02d}", int(r[m])))
        if len(x) >= 24:
            a, b = sum(q for _, q in x[-12:]), sum(q for _, q in x[-24:-12])
            out.append({"k": nm, "n": a, "yoy": round(100 * (a / b - 1), 1)}); last = x[-1][0]
    return {"to": last, "rows": sorted(out, key=lambda r: -r["n"])}


def counties():
    """Maryland, where the agency's lead list is."""
    import openpyxl
    ws = openpyxl.load_workbook(io.BytesIO(get(BFS + "xlsx/bfs_county_apps_annual.xlsx")[0]), read_only=True, data_only=True).worksheets[0]
    head, out = None, []
    for r in ws.iter_rows(values_only=True):
        if r and r[0] == "State":
            head = list(r)
        elif head and r[0] == "MD":
            out.append((r[1], int(r[len(head) - 1]), int(r[head.index("BA2019")])))
    y = int(head[-1][2:])
    return {"year": y, "rows": [{"k": n.replace(" County", ""), "n": a, "since19": round(100 * (a / b - 1))} for n, a, b in sorted(out, key=lambda q: -q[1])]}


def build(old):
    b, mod = get(BFS + "csv/bfs_state_apps_weekly_nsa.csv")
    rs = rows(b)
    F, ks, wk = frames(rs, "BA_NSA")
    G, *_ = frames(rs, "HBA_NSA")
    H = {(y, w): v for y, w, v in G}
    mon = rows(get(BFS + "csv/bfs_monthly.csv")[0])
    try:
        geo = old.get("geo") or atlas()
    except Exception as e:
        print("borders:", e); geo = old["geo"]
    try:
        p = [r for r in rows(get("https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/state/totals/NST-EST2025-ALLDATA.csv")[0]) if r["SUMLEV"] == "040"]
        pop = {FIP[r["STATE"]]: int(r["POPESTIMATE2025"]) for r in p if r["STATE"] in FIP}
    except Exception as e:
        print("people:", e); pop = old["pop"]
    try:
        md = counties()
    except Exception as e:
        print("counties:", e); md = old.get("md")
    S = sorted(F[-1][2])
    y12 = {s: sum(wk[k][s] for k in ks[-52:]) for s in S}
    y24 = {s: sum(wk[k][s] for k in ks[-104:-52]) for s in S}
    now, ago = F[-1][2], {s: year_ago(ks, wk, s) for s in S}
    st = [{"s": s, "now": now[s], "likely": H[F[-1][:2]][s], "yoy4": round(100 * (now[s] / ago[s] - 1), 1) if ago[s] else None, "year": y12[s], "yoy": round(100 * (y12[s] / y24[s] - 1), 1),
           "per1000": round(1000 * y12[s] / pop[s], 1)} for s in S]
    us = {"now": sum(now.values()), "likely": sum(r["likely"] for r in st), "ago": sum(ago.values()) if all(ago.values()) else None, "year": sum(y12.values()), "year_before": sum(y24.values()),
          "per1000": round(1000 * sum(y12.values()) / sum(pop.values()), 1)}
    return {"v": 1, "id": "newbiz", "asof": mod, "week": list(F[-1][:2]), "weeks": WEEKS, "source": "US Census Bureau, Business Formation Statistics, not seasonally adjusted",
            "us": us, "states": st, "frames": [{"y": y, "w": w, "n": [v[s] for s in S], "h": [H[(y, w)][s] for s in S]} for y, w, v in F],
            "formed": formed(mon), "kinds": kinds(mon), "md": md, "pop": pop, "geo": geo}


def main():
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    if "--offline" in sys.argv:
        print("offline: kept", OUT); return 0
    try:
        d = build(old)
        assert len(d["states"]) == 51 and len(d["geo"]) == 51 and d["us"]["now"] > 100000 and d["formed"]
    except Exception as e:
        print("newbiz: kept the last good file:", repr(e)); return 0 if old else 1
    s = json.dumps(d, separators=(",", ":"))
    assert len(s) < 200_000, len(s)
    open(OUT, "w", encoding="utf-8").write(s)
    print("newbiz:", len(s), "bytes", d["week"], d["us"], d["formed"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
