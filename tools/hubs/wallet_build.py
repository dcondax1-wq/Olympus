"""Data hub "Wallet" (wave 12-26, lane d-consumer): how the American shopper is doing, and whether NQ cares.

  cards    one per quarter since 1991: share of card loans paid 30+ days late (Federal Reserve, all banks), card debt as a share of a year of
           take-home pay (Federal Reserve G.19 revolving credit over BEA disposable income) and the saving rate (BEA).
  months   saving rate, card debt and shop sales (US Census: retail and food services, adjusted for season, not for prices), newest months.
  study    four looks written down first (research/wave26/d-consumer/PREREG.md). Sales figures are today's revised ones, never the first print.

    python -X utf8 tools/hubs/wallet_build.py             # 5 requests -> nq/hubs/wallet.json
    python -X utf8 tools/hubs/wallet_build.py --offline   # keep the figures on file, redo NQ

Free official figures (the Fed, BEA and the Census directly; the late rate through DBnomics, which copies the Fed's table), no key. Checked by tests/test_w26_d_consumer.py.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import html
import io
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shopkit as K  # noqa: E402

D = dt.date.fromisoformat
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
G19 = "https://www.federalreserve.gov/releases/g19/HIST/cc_hist_sa_levels.html"
BEA = "https://apps.bea.gov/national/Release/TXT/NipaDataM.txt"
MRTS = "https://www.census.gov/retail/mrts/www/mrtssales92-present.xlsx"
MARTS = "https://www.census.gov/retail/marts/www/marts_current.xlsx"
DATES = os.path.join(K.ROOT, "research", "foundry", "s-events", "retail_sales_dates.csv")
KEEP = ("save", "dpi", "late", "debt", "sales")


def parse_g19(s: str) -> dict:
    """{2026-10: revolving credit, billions}"""
    out = {}
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", s, re.S):
        c = [html.unescape(re.sub("<[^>]+>", "", x)).strip() for x in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)]
        m = re.match(r"(\w{3})\w* (\d{4})$", c[0]) if len(c) == 4 else None
        if m and m[1] in MON and c[2] not in ("n.a.", ""):
            out["%s-%02d" % (m[2], MON[m[1]])] = round(float(c[2].replace(",", "")) / 1000, 2)
    return out


def parse_bea(raw: bytes) -> tuple:
    """(saving rate %, take-home pay in billions a year) by month, out of BEA's flat file of every monthly series"""
    out = {"A072RC": {}, "A067RC": {}}
    for m in re.finditer(rb'^(A072RC|A067RC),(\d{4})M(\d\d),"?([-\d.,]+)"?', raw, re.M):
        out[m[1].decode()]["%s-%s" % (m[2].decode(), m[3].decode())] = float(m[4].replace(b",", b""))
    return out["A072RC"], {k: round(v / 1000, 1) for k, v in out["A067RC"].items()}


def sheets(raw: bytes) -> dict:
    """{sheet name: [[cell text]]} of an .xlsx, with nothing but the standard library"""
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"; z = zipfile.ZipFile(io.BytesIO(raw)); out = {}
    ss = ["".join(t.text or "" for t in si.iter(ns + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    rel = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    for sh in ET.fromstring(z.read("xl/workbook.xml")).iter(ns + "sheet"):
        path = rel[sh.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")].lstrip("/"); rows = []
        for r in ET.fromstring(z.read(path if path.startswith("xl/") else "xl/" + path)).iter(ns + "row"):
            row = {}
            for c in r.iter(ns + "c"):
                v = c.find(ns + "v"); col = 0
                for q in re.match(r"[A-Z]+", c.get("r"))[0]:
                    col = col * 26 + ord(q) - 64
                if v is not None:
                    row[col - 1] = ss[int(v.text)] if c.get("t") == "s" else v.text
            rows.append([row.get(i, "") for i in range(max(row) + 1)] if row else [])
        out[sh.get("name")] = rows
    return out


def parse_mrts(raw: bytes) -> dict:
    """{2026-09: sales adjusted for season, billions}"""
    out = {}
    for name, rows in sheets(raw).items():
        if not re.match(r"\d{4}$", name):
            continue
        head = next(r for r in rows if any(re.match(r"Jan", x) for x in r)); adj = False
        for r in rows:
            adj = adj or any(x.strip().startswith("ADJUSTED") for x in r)
            if adj and len(r) > 2 and r[1].strip() == "Retail and food services sales, total":
                for i, x in enumerate(head):
                    m = re.match(r"(\w{3})\w*\.? (\d{4})", x)
                    if m and i < len(r) and re.match(r"[\d.]+$", r[i]):
                        out["%s-%02d" % (m[2], MON[m[1]])] = float(r[i]) / 1000
                break
    return out


def parse_marts(raw: bytes) -> dict:
    """the newest three months of the advance report: {2026-11: billions}"""
    rows = next(iter(sheets(raw).values()))
    i = next(k for k, r in enumerate(rows) if any("% Chg" in x for x in r)); names, years = rows[i], rows[i - 1]
    tot = next(r for r in rows[i:] if r and re.match(r"\s*total\b", r[1] if len(r) > 1 else ""))
    adj = next(j for r in rows[:i] for j, x in enumerate(r) if x.strip().startswith("Adjusted")); out, y = {}, None
    for j in range(adj, adj + 3):
        y = int(float(years[j])) if j < len(years) and years[j] else y; m = MON[names[j].strip()[:3]]
        out["%d-%02d" % (y - (m > MON[names[adj].strip()[:3]]), m)] = float(tot[j]) / 1000
    return out


def plus(ym: str, n: int) -> str:
    k = int(ym[:4]) * 12 + int(ym[5:7]) - 1 + n
    return "%d-%02d" % (k // 12, k % 12 + 1)


def quarters(s: dict) -> list:
    """[[2026-07, late %, card debt % of a year's pay, saving rate %]]"""
    out = []
    for q in sorted(s["late"]):
        ms = [m for m in (plus(q, k) for k in range(3)) if m in s["debt"] and m in s["dpi"]]
        if ms:
            out.append([q, s["late"][q], round(100 * sum(s["debt"][m] for m in ms) / sum(s["dpi"][m] for m in ms), 2), round(sum(s["save"][m] for m in ms) / len(ms), 1)])
    return out


def slide(pairs: list, step: int = 3) -> dict:
    """like split, but the waits overlap: luck = every slide of the figure along the calendar; `apart` = months that do not overlap"""
    x, y = np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs]); gap = lambda q: abs(y[q].mean() - y[~q].mean())  # noqa: E731
    all_ = [gap(np.roll(x, k)) for k in range(step, len(x) - step)]; runs = [K.split(pairs[o::step]) for o in range(step)]
    return {**K.split(pairs), "p": round((1 + sum(v >= gap(x) - 1e-12 for v in all_)) / (1 + len(all_)), 3), "apart": {"n": min(r["all"]["n"] for r in runs), "p": round(sorted(r["p"] for r in runs)[step // 2], 2)}}


def study(s: dict) -> dict:
    B, px = K.Bars(), K.daily(); rel = [r["date"] for r in csv.DictReader(open(DATES, encoding="utf-8"))]
    size, day = [], []
    for d in rel:
        if d not in B.day:
            continue
        i = B.days.index(d); near = [v for k in range(-5, 6) if k and 0 <= i + k < len(B.days) and (v := B.size(B.days[i + k], 510, 525))]
        a, m, was = B.size(d, 510, 525), B.move(d, 510, 960), plus(d[:7], -1)
        if a and len(near) >= 5:
            size.append((a, sum(near) / len(near)))
        if m is not None and was in s["sales"] and plus(was, -1) in s["sales"]:
            day.append((s["sales"][was] > s["sales"][plus(was, -1)], m))
    sv = [(s["save"][m] > s["save"][plus(m, -3)], y) for m in sorted(s["save"]) if plus(m, -3) in s["save"] and (y := K.hold(px, plus(m, 2) + "-01", plus(m, 5) + "-01")) is not None]
    lt = []
    for q in sorted(s["late"]):
        a = D(plus(q, 3) + "-01") + dt.timedelta(days=65)
        if plus(q, -3) in s["late"] and s["late"][q] != s["late"][plus(q, -3)] and (y := K.hold(px, a.isoformat(), (a + dt.timedelta(days=91)).isoformat())) is not None:
            lt.append((s["late"][q] > s["late"][plus(q, -3)], y))
    looks = {"size": K.bigger(size), "sales": K.split(day), "save": slide(sv), "late": K.split(lt)}
    for q, h in zip(looks.values(), K.holm([q["p"] for q in looks.values()])):
        q["holm"] = h
    return {**looks, "next": next((d for d in rel if d > dt.date.today().isoformat()), None)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--offline", action="store_true"); a = ap.parse_args(argv)
    old = K.load("wallet.json"); s = {k: dict(old.get("series", {}).get(k, {})) for k in KEEP}; built = old.get("built")
    if not a.offline:
        bea: list = []
        def pay(i):
            bea[:] = bea or parse_bea(K.fetch(BEA, 90)); return bea[i]
        jobs = {"save": lambda: pay(0), "dpi": lambda: pay(1),
                "late": lambda: {plus(k[:7], -2): v for k, v in K.dbnomics("FED/CHGDEL/STFBQDCC%STFBAILCC_XEOP_MA.Q").items()},
                "debt": lambda: parse_g19(K.fetch(G19).decode("utf-8", "ignore")), "sales": lambda: {**parse_mrts(K.fetch(MRTS)), **parse_marts(K.fetch(MARTS))}}
        for k, job in jobs.items():
            try:
                new = job()
                if len(new) < 100 or (s[k] and max(new) < max(s[k])):
                    raise ValueError("short or older: %d to %s" % (len(new), max(new, default="-")))
                s[k], built = {q: v for q, v in new.items() if q >= "1990-01"}, dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            except Exception as e:  # noqa: BLE001  (the last good figures of that one stay)
                print("%s failed, the last good figures stay: %s" % (k, e))
    if not all(len(s[k]) > 100 for k in KEEP):
        print("not enough figures", {k: len(v) for k, v in s.items()}); return 1
    qs, m = quarters(s), max(s["save"]); sv = s["save"][m]; ten = [s["save"][plus(m, -k)] for k in range(12, 372) if plus(m, -k) in s["save"]]; norm = sorted(ten)[len(ten) // 2]
    b = max(s["sales"]); peak = max(qs, key=lambda q: q[1])
    head = "Americans keep $%.2f of every $100 they take home. Normal over 30 years is $%.2f." % (sv, norm)
    out = {"id": "wallet", "built": built, "asof": m, "src": "BEA (saving, take-home pay), Federal Reserve (card debt G.19, late payments), US Census (shop sales); NQ futures bars",
           "headline": head, "now": {"save": sv, "norm": round(norm, 1), "debt": s["debt"][max(s["debt"])], "debt_m": max(s["debt"]), "sales": round(s["sales"][b], 1), "sales_m": b,
                                      "sales_mo": round(100 * (s["sales"][b] / s["sales"][plus(b, -1)] - 1), 1), "sales_yr": round(100 * (s["sales"][b] / s["sales"][plus(b, -12)] - 1), 1), "peak": peak[:2]},
           "cols": ["q", "late", "debt", "save"], "cards": qs, "study": study(s), "series": s}
    print(head, "|", K.save("wallet.json", out), "bytes,", len(qs), "cards", out["now"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
