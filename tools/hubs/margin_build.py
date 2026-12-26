"""Data hub `margin` (wave 12-26, lane d-leverage): borrowed money in the market against the Nasdaq.

  FINRA margin statistics (month end since Jan 1997): what customers of US brokers borrowed against their shares ("debit balances") and the
  spare cash they left there ("free credit balances", cash + margin; before Feb 2010 FINRA published the two as one number). Nasdaq
  Composite: month-end closes (FRED NASDAQCOM), stored only as a multiple of the first month. M2: FRED M2SL.
  followed   the Nasdaq over the next 12 months by how fast borrowing had grown over the last 12. FINRA publishes in the third week of the
             next month, so each case starts one month AFTER the month it describes. luck = share of time shifts of the same series that give a
             link at least as strong (neighbouring months share 11 of 12 months: months are not cases, spells are).
  busts      every fall of borrowing of 30% or more from its record, and what the Nasdaq did between the same two months.

    python -X utf8 tools/hubs/margin_build.py             # 3 small requests -> tools/web_public/nq/hubs/margin.json
    python -X utf8 tools/hubs/margin_build.py --offline   # no network: the last good file stays
Free official sources; the plain Python user agent (FRED leaves custom ones hanging). No bot, no owner's numbers.
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "margin.json")
FINRA = "https://www.finra.org/sites/default/files/2021-03/margin-statistics.xlsx"
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="


def get(url: str) -> bytes:
    last = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                return r.read()
        except Exception as e:                                   # noqa: BLE001 - tried again, then reported
            last = e
    raise last


def fred(sid: str) -> pd.Series:
    d = pd.read_csv(io.BytesIO(get(FRED + sid)))
    s = pd.to_numeric(d.iloc[:, 1], errors="coerce")
    s.index = pd.to_datetime(d.iloc[:, 0])
    return s.dropna()


def month_end(s: pd.Series) -> pd.Series:
    return s.groupby(s.index.to_period("M")).last()


def sheet(raw: bytes) -> list:
    """the first sheet of an .xlsx as rows, with the standard library only (the PC has no Excel reader)."""
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if sum(i.file_size for i in z.infolist()) > 20_000_000:
            raise ValueError("FINRA file is far bigger than it should be")
        txt = lambda e: "".join(t.text or "" for t in e.iter(ns + "t"))
        words = [txt(e) for e in ET.fromstring(z.read("xl/sharedStrings.xml"))] if "xl/sharedStrings.xml" in z.namelist() else []
        root = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    rows = []
    for r in root.iter(ns + "row"):
        row = {}
        for c in r.iter(ns + "c"):
            v = c.find(ns + "v")
            t = c.get("t")
            row[re.match("[A-Z]+", c.get("r")).group()] = txt(c) if t == "inlineStr" else None if v is None else words[int(v.text)] if t == "s" else v.text
        rows.append([row.get(k) for k in "ABCD"])
    return rows


def finra(raw: bytes) -> pd.DataFrame:
    rows = sheet(raw)
    if "Debit" not in str(rows[0][1]) or "Free Credit" not in str(rows[0][2]):
        raise ValueError("FINRA changed its columns")
    d = pd.DataFrame([r for r in rows[1:] if r[0]], columns=["m", "debt", "c1", "c2"])
    d.index = pd.PeriodIndex(d.m.astype(str).str[:7], freq="M")
    d = d[["debt", "c1", "c2"]].apply(pd.to_numeric, errors="coerce").sort_index()
    if len(d) != (d.index[-1] - d.index[0]).n + 1 or d.debt.isna().any() or d.c1.isna().any():
        raise ValueError("FINRA file has a missing month")
    return pd.DataFrame({"debt": d.debt / 1000.0, "cash": (d.c1 + d.c2.fillna(0)) / 1000.0})          # billions


def spells(mask) -> int:
    """separate episodes: a run of months; gaps under 12 months belong to the same one."""
    at = np.flatnonzero(np.asarray(mask))
    return int(1 + (np.diff(at) > 12).sum()) if len(at) else 0


def runs(sig: pd.Series, at: float) -> list:
    """unbroken runs of months at or above `at`: [first, last, months]."""
    out, prev = [], None
    for p, v in sig.items():
        if v >= at:
            if out and prev is not None and p == prev + 1:
                out[-1][1], out[-1][2] = str(p), out[-1][2] + 1
            else:
                out.append([str(p), str(p), 1])
            prev = p
    return out


def followed(sig: pd.Series, nd: pd.Series, lag: int, cuts, h: int = 12) -> dict:
    """the Nasdaq over the h months that start `lag` months after the signal's month, by bucket; luck by shifting the signal in time."""
    f = (nd.shift(-h - lag) / nd.shift(-lag) - 1) * 100
    x = pd.concat([sig.rename("s"), f.rename("f")], axis=1).dropna()
    b = np.digitize(x.s, cuts)
    row = lambda y, m: {"n": int(len(y)), "mean": round(float(y.mean()), 1), "mid": round(float(y.median()), 1), "up": round(100 * float((y > 0).mean())), "worst": round(float(y.min())), "spells": spells(m)}
    rows = [row(x.f[b == k], b == k) for k in range(len(cuts) + 1)]
    r = lambda a: float(np.corrcoef(a, x.f.values)[0, 1])
    real = r(x.s.values)
    top = float(x.f[b == len(cuts)].mean())
    sh = [np.roll(x.s.values, k) for k in range(12, len(x) - 12)]
    return {"lag": lag, "cuts": [float(c) for c in cuts], "rows": rows, "all": row(x.f, np.ones(len(x))), "from": str(x.index[0]), "to": str(x.index[-1]), "corr": round(real, 2),
            "luck": round(float(np.mean([abs(r(a)) >= abs(real) for a in sh])), 2),
            "luck_top": round(float(np.mean([x.f.values[np.digitize(a, cuts) == len(cuts)].mean() <= top for a in sh])), 2)}


def busts(debt: pd.Series, nd: pd.Series, at: float = 30.0) -> list:
    """falls of borrowing of `at`% or more from its record: record month, lowest month before the next record."""
    v, out, top, low = debt.values, [], 0, 0
    for i in range(1, len(v) + 1):
        if i == len(v) or v[i] > v[top]:
            d = 100 * (1 - v[low] / v[top])
            if d >= at:
                a, b = debt.index[top], debt.index[low]
                out.append({"top": str(a), "low": str(b), "borrowed": round(float(v[top])), "fell": round(d), "nasdaq": round(100 * float(nd[b] / nd[a] - 1)), "back": str(debt.index[i]) if i < len(v) else None})
            top = low = i
        elif v[i] < v[low]:
            low = i
    return out


def make(fin: pd.DataFrame, comp: pd.Series, m2: pd.Series) -> dict:
    debt, cash = fin.debt, fin.cash
    nd = month_end(comp)
    if nd.index[-1] > debt.index[-1] + 1:
        nd = nd[: debt.index[-1] + 1]
    x = nd.reindex(debt.index)
    yo = (debt / debt.shift(12) - 1) * 100
    m = m2.copy()
    m.index = m.index.to_period("M")
    share = (debt / m.reindex(debt.index) * 100).dropna()
    gr = pd.concat([x.pct_change(12, fill_method=None), debt.pct_change(12)], axis=1).dropna()
    cuts = [0, 15, 30]
    full = month_end(comp)
    return {
        "id": "margin", "asof_et": str(debt.index[-1].end_time.date()), "from": str(debt.index[0]),
        "source": "FINRA margin statistics (month end), Nasdaq Composite (FRED NASDAQCOM), money supply M2 (FRED M2SL)",
        "debt": [round(float(v), 1) for v in debt], "cash": [round(float(v), 1) for v in cash], "yoy": [None if np.isnan(v) else round(float(v), 1) for v in yo],
        "nasdaq": [round(float(v / x.iloc[0]), 2) for v in x],
        "now": {"m": str(debt.index[-1]), "debt": round(float(debt.iloc[-1])), "cash": round(float(cash.iloc[-1])), "yoy": round(float(yo.iloc[-1]), 1), "below": round(100 * float(1 - debt.iloc[-1] / debt.max()), 1),
                "share": round(float(share.iloc[-1]), 1), "share_m": str(share.index[-1])},
        "record": {"m": str(debt.idxmax()), "debt": round(float(debt.max()))},
        "share_record": {"m": str(share.idxmax()), "v": round(float(share.max()), 1)}, "share_2000": round(float(share["1999":"2000"].max()), 1), "share_2007": round(float(share["2007"].max()), 1),
        "per_cash": {"now": round(float(debt.iloc[-1] / cash.iloc[-1]), 1), "first": round(float(debt.iloc[0] / cash.iloc[0]), 1), "max": round(float((debt / cash).max()), 1), "max_m": str((debt / cash).idxmax())},
        "together": round(float(gr.corr().iloc[0, 1]), 2),
        "followed": followed(yo, full, 1, cuts), "bucket": int(np.digitize(yo.iloc[-1], cuts)), "hot": runs(yo.dropna(), 30)[-1], "busts": busts(debt, x),
    }


def save(d: dict, out: str) -> int:
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"), allow_nan=False)
    os.replace(tmp, out)
    return os.path.getsize(out)


def run(name: str, out: str, build, argv=None) -> int:
    ap = argparse.ArgumentParser(description=name + " hub file")
    ap.add_argument("--out", default=out)
    ap.add_argument("--offline", action="store_true", help="no network: the last good file stays")
    a = ap.parse_args(argv)
    if a.offline:
        print(name + ": offline, kept the last good file")
        return 0 if os.path.exists(a.out) else 1
    try:
        d = build()
        d["built"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
        if os.path.exists(a.out):
            old = json.load(open(a.out, encoding="utf-8"))
            if old.get("asof_et", "") > d["asof_et"]:
                raise ValueError("the new file is older than the one on hand")
    except Exception as e:                                       # noqa: BLE001 - the last good file stays
        print("%s: kept the last good file (%s: %s)" % (name, type(e).__name__, e))
        return 1
    print(name + ":", d["asof_et"], save(d, a.out), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(run("margin", OUT, lambda: make(finra(get(FINRA)), fred("NASDAQCOM"), fred("M2SL"))))
