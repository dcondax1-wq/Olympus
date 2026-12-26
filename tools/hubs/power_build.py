"""Data hub "Racks and wires" (night-1226, lane d-chips): what is being spent on data centres next to how much electricity the US makes.

  build   US Census Bureau, private construction put in place, seasonally adjusted at a yearly pace: data centres, and power plants and lines.
  wires   Federal Reserve G.17: output of the electric power companies (NAICS 2211), an index of the amount of electricity, not its price.
  buyers  spending on plants and equipment by Microsoft, Alphabet, Amazon and Meta from their SEC filings (the chips builder's reader).
  price   what a home pays per kWh (US Bureau of Labor Statistics). The free BLS service has a shared daily limit; until a call gets
          through the page says "not connected yet". EIA (grid demand, prices by state) answers 403 to automated visits, so it is not used.
  nq      what NQ futures did in the 21 sessions after each data-centre figure was out, when it rose and when it fell, with the count and the
          plain base rate. Census revises old months, so this uses today's figures, not the first print: the page says so.

    python -X utf8 tools/hubs/power_build.py                # ~8 requests -> nq/hubs/power.json
    python -X utf8 tools/hubs/power_build.py --force        # download even if the file is less than 6 days old (safe to run nightly without it)
    python -X utf8 tools/hubs/power_build.py --offline      # no network: keep the figures on file, redo the sums and NQ

Free official sources, generic User-Agent. A source that fails keeps its last good part. No account file, no bot code.
Checked by tests/test_w26_d-chips.py.
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import os
import re
import sys
import time
import zipfile
import xml.etree.ElementTree as ET

try:
    from tools.hubs import chips_build as C
except ImportError:  # run as a script from tools/hubs
    import chips_build as C  # type: ignore

OUT = os.path.join(C.HUBS, "power.json")
CENSUS = "https://www.census.gov/construction/c30/xlsx/privsatime.xlsx"
G17 = "https://www.federalreserve.gov/releases/g17/Current/ipdisk/ip_sa.txt"
BLS = "https://api.bls.gov/publicAPI/v2/timeseries/data/APU000072610?startyear=%d&endyear=%d"
BUYERS = [("MSFT", 789019, "Microsoft"), ("GOOGL", 1652044, "Alphabet"), ("AMZN", 1018724, "Amazon"), ("META", 1326801, "Meta")]
FROM = 2014
FWD = 21
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def sheet_rows(blob: bytes) -> list:
    """the first sheet of an .xlsx as rows of {column letters: text} (standard library only: the nightly machine has no openpyxl promise)"""
    z = zipfile.ZipFile(io.BytesIO(blob))
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        shared = ["".join(t.text or "" for t in si.iter(NS + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    name = sorted(n for n in z.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))[0]
    rows = []
    for r in ET.fromstring(z.read(name)).iter(NS + "row"):
        row = {}
        for c in r.iter(NS + "c"):
            v = c.find(NS + "v")
            text = shared[int(v.text)] if v is not None and c.get("t") == "s" else v.text if v is not None else "".join(t.text or "" for t in c.iter(NS + "t"))
            if text:
                row[re.sub(r"\d", "", c.get("r"))] = text
        rows.append(row)
    return rows


def census(blob: bytes) -> dict:
    """{'2026-10': [data centres, power]} in billion dollars at a yearly pace"""
    rows = sheet_rows(blob)
    head = next(r for r in rows if any(str(v).strip() == "Data center" for v in r.values()))
    col = lambda want: next(k for k, v in head.items() if str(v).strip().startswith(want))
    dc, pw, out = col("Data center"), col("Power"), {}
    for r in rows:
        m = re.match(r"([A-Z][a-z]{2})-(\d{2})", str(r.get("A", "")))
        if m and m[1] in MON and int(m[2]) < 80 and r.get(dc) and r.get(pw):
            try:
                out["20%s-%02d" % (m[2], MON.index(m[1]) + 1)] = [round(float(r[dc]) / 1e3, 2), round(float(r[pw]) / 1e3, 2)]
            except ValueError:
                continue
    return {k: out[k] for k in sorted(out) if int(k[:4]) >= FROM}


def g17(text: str, series: str = "G2211") -> dict:
    out = {}
    for ln in text.splitlines():
        p = ln.split()
        if p and p[0] == '"%s"' % series and p[1].isdigit() and int(p[1]) >= FROM:
            for i, v in enumerate(p[2:14]):
                out["%s-%02d" % (p[1], i + 1)] = round(float(v), 2)
    return out


def bls(blob: bytes) -> dict:
    j = json.loads(blob)
    if j.get("status") != "REQUEST_SUCCEEDED":
        raise ValueError("; ".join(j.get("message") or ["no data"])[:90])
    d = j["Results"]["series"][0]["data"]
    return {"%s-%s" % (x["year"], x["period"][1:]): float(x["value"]) for x in reversed(d) if x["value"] not in ("-", "")}


def halves(build: dict, wires: dict) -> list:
    """one rack per half year: the average yearly pace, and the average electricity output against 2014"""
    out, b0 = [], [wires[k] for k in wires if k.startswith(str(FROM))]
    b0 = sum(b0) / len(b0)
    for y in range(FROM, int(max(build)[:4]) + 1):
        for h in (0, 1):
            ks = ["%d-%02d" % (y, m) for m in range(1 + 6 * h, 7 + 6 * h)]
            a, w = [build[k] for k in ks if k in build], [wires[k] for k in ks if k in wires]
            if not a:
                continue
            last = max(k for k in ks if k in build)
            out.append({"k": "%d H%d" % (y, h + 1), "months": "%s to %s %d" % (MON[6 * h], MON[int(last[5:]) - 1], y), "n": len(a),
                        "dc": round(sum(x[0] for x in a) / len(a), 1), "power": round(sum(x[1] for x in a) / len(a), 1),
                        "wires": round((sum(w) / len(w) / b0 - 1) * 100, 1) if w else None})
    return out


def known_on(month: str) -> str:
    """Census publishes a month on about the first working day two months later; the 3rd is a safe 'it was out by then'"""
    y, m = int(month[:4]), int(month[5:]) + 2
    return "%d-%02d-03" % (y + (m > 12), m - 12 if m > 12 else m)


def summarise(raw: dict, nq: list, now: str) -> dict:
    b, w, buy = raw["build"], raw["wires"], raw["buyers"]
    ms = sorted(b)
    last, ago = ms[-1], "%d%s" % (int(ms[-1][:4]) - 1, ms[-1][4:])
    up, dn = [], []
    for p, m in zip(ms, ms[1:]):
        (up if b[m][0] > b[p][0] else dn).append(C.after(nq, known_on(m), FWD))
    wl = max(w)
    wa = "%d%s" % (int(wl[:4]) - 1, wl[4:])
    qs = sorted(set.intersection(*[set(v) for v in buy.values()]))
    q, q0 = qs[-1], "%d%s" % (int(qs[-1][:4]) - 1, qs[-1][4:])
    tot = lambda k: round(sum(v[k] for v in buy.values()) / 1e3, 1)
    yr = lambda m0: sum(w["%d-%02d" % ((int(m0[:4]) * 12 + int(m0[5:]) - 1 - i) // 12, (int(m0[5:]) - 1 - i) % 12 + 1)] for i in range(12)) / 12
    b0 = sum(w["%d-%02d" % (FROM, i + 1)] for i in range(12)) / 12
    price = raw.get("price") or None
    return {"v": 1, "asof": now[:10], "built": now, "month": last, "source": "US Census Bureau, Federal Reserve G.17, SEC filings",
            "racks": halves(b, w), "dc": {"now": b[last][0], "ago": b[ago][0], "first": round(sum(b[m][0] for m in ms[:12]) / 12, 1)},
            "power": {"now": b[last][1], "ago": b[ago][1]},
            "wires": {"month": wl, "yoy": round((w[wl] / w[wa] - 1) * 100, 1), "since": round((yr(wl) / b0 - 1) * 100, 1), "from": FROM},
            "buyers": {"q": q, "now": tot(q), "ago": tot(q0), "firms": [{"t": t, "name": n, "now": round(buy[t][q] / 1e3, 1), "ago": round(buy[t][q0] / 1e3, 1)} for t, _, n in BUYERS]},
            "price": {"month": max(price), "now": price[max(price)]} if price else None,
            "nq": {"sessions": FWD, "from": nq[0][0], "to": nq[-1][0], "rose": C.tally(up), "fell": C.tally(dn), "base": C.base(nq, FWD)}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="build nq/hubs/power.json from Census, the Fed and SEC filings")
    ap.add_argument("--offline", action="store_true", help="no network: redo the sums from the figures already on file")
    ap.add_argument("--force", action="store_true", help="download even when the figures on file are less than 6 days old")
    a = ap.parse_args(argv)
    old = C.last_good(OUT)
    a.offline = a.offline or (C.recent(old) and not a.force)
    raw, bad = dict(old.get("raw") or {}), []

    def part(key, get):
        try:
            v = get()
            if not v:
                raise ValueError("empty")
            raw[key] = v
        except Exception as e:                         # one source down: its last good part stays
            bad.append(key)
            print("power: %s not loaded (%s)" % (key, e))

    def buyers():
        out = {}
        for t, cik, _ in BUYERS:
            g = json.loads(C.fetch(C.FACTS % cik))["facts"]["us-gaap"]
            out[t] = {C.quarter_of(e): round(v / 1e6, 1) for e, v in sorted(C.by_quarter(g, C.SPEND).items()) if e.year >= FROM}
            time.sleep(2)
        return out

    if not a.offline:
        part("build", lambda: census(C.fetch(CENSUS)))
        part("wires", lambda: g17(C.fetch(G17, 90).decode("latin-1")))
        part("buyers", buyers)
        y = dt.date.today().year
        part("price", lambda: bls(C.fetch(BLS % (y - 9, y))))
    if not all(raw.get(k) for k in ("build", "wires", "buyers")):
        print("power: not enough on file yet, file left as it was")
        return 1
    fresh = not a.offline and not [k for k in bad if k != "price"]
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if fresh or not old.get("built") else old["built"]
    out = summarise(raw, C.nq_days(), now)
    out["stale"] = bad
    out["raw"] = raw
    print("power: %s, %d bytes" % (out["month"], C.write(OUT, out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
