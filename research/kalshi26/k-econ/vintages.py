#!/usr/bin/env python3
"""k-econ: the public nowcasts as they stood on each day (never the revised ones). Free, official, no key.
Cleveland Fed inflation nowcasting chart files (date read from inside every point, so a chart line can never shift a day) and the Atlanta Fed GDPNow archive.
    python research/kalshi26/k-econ/vintages.py [folder with already downloaded files]     -> data/vintages.json.gz
{"cpi_mm": {"2026-10": {"d": [["2026-10-01", 0.21], ...], "a": actual}}, ..., "gdp": {"2026-Q3": {...}}}
"""
import datetime as dt, gzip, io, json, os, re, sys, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
CLE = "https://www.clevelandfed.org/-/media/files/webcharts/inflationnowcasting/nowcast_%s.json"
GDP = "https://www.atlantafed.org/-/media/Project/Atlanta/FRBA/Documents/research-and-data/data/gdpnow/GDPTrackingModelDataAndForecasts.xlsx"
NAMES = {"CPI Inflation": "cpi", "Core CPI Inflation": "core", "PCE Inflation": "pce", "Core PCE Inflation": "corepce"}


def get(url, folder, name):
    f = os.path.join(folder, name) if folder else ""
    if f and os.path.exists(f): return open(f, "rb").read()
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8.5.0"}), timeout=90).read()


def points(chart):
    """{month: {series: {"d": [[date, value]], "a": actual}}} ; the date comes from the point's own text"""
    out = {}
    for x in chart:
        y, m = map(int, x["chart"]["subcaption"].split("-")); r = {}
        for s in x["dataset"]:
            n = s["seriesname"]
            for p in s["data"]:
                if p.get("value") in (None, ""): continue
                if n.startswith("Actual "):
                    r.setdefault(NAMES[n[7:]], {"d": [], "a": None})["a"] = float(p["value"]); continue
                mm, dd = map(int, re.search(r"\{br\}(\d+)/(\d+)\{br\}", p["tooltext"]).groups())
                r.setdefault(NAMES[n], {"d": [], "a": None})["d"].append([f"{y + (mm < m):04d}-{mm:02d}-{dd:02d}", round(float(p["value"]), 4)])
        out[f"{y}-{m:02d}"] = r
    return out


def gdpnow(raw):
    import openpyxl
    w = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True); out = {}
    q = lambda d: f"{d.year}-Q{(d.month + 2) // 3}"
    for tab in ("TrackingDeepArchives", "TrackingArchives"):
        it = w[tab].iter_rows(values_only=True); h = list(next(it))
        g = next(i for i, c in enumerate(h) if c and str(c).strip() == "GDP Nowcast"); a = next(i for i, c in enumerate(h) if c and str(c).startswith("Advance Estimate")); p = next(i for i, c in enumerate(h) if c and str(c).startswith("Publication Date"))
        for r in it:
            if isinstance(r[0], dt.datetime) and isinstance(r[1], dt.datetime) and isinstance(r[g], (int, float)):
                e = out.setdefault(q(r[1]), {"d": [], "a": None, "rel": None}); e["d"].append([str(r[0].date()), round(r[g], 4)])
                if isinstance(r[a], (int, float)): e["a"] = round(r[a], 4)
                if isinstance(r[p], dt.datetime): e["rel"] = str(r[p].date())
    for r in w["CurrentQtrEvolution"].iter_rows(min_row=2, max_row=80, values_only=True):      # the quarter being forecast now
        for i in range(0, 9, 3):
            if isinstance(r[i], dt.datetime) and isinstance(r[i + 2], (int, float)):
                d = r[i]; k = d - dt.timedelta(days=28)                    # forecasts for a quarter start about 4 weeks after the one before ended
                out.setdefault(q(k), {"d": [], "a": None, "rel": None})["d"].append([str(d.date()), round(r[i + 2], 4)])
    for e in out.values(): e["d"] = [list(x) for x in sorted({tuple(v) for v in e["d"]})]
    return out


def main(folder=None):
    out = {}
    for f, k in (("month", "mm"), ("year", "yy")):
        for mo, r in points(json.loads(get(CLE % f, folder, f"cle_{f}.json"))).items():
            for s, v in r.items(): out.setdefault(f"{s}_{k}", {})[mo] = v
    out["gdp"] = gdpnow(get(GDP, folder, "gdpnow.xlsx"))
    with gzip.open(os.path.join(HERE, "data", "vintages.json.gz"), "wt") as f: json.dump(out, f, separators=(",", ":"))
    for k, v in out.items():
        l = max(v); print(k, len(v), min(v), l, v[l]["d"][-1:], "actuals", sum(x["a"] is not None for x in v.values()))


if __name__ == "__main__": main(*sys.argv[1:])
