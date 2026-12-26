"""Data hub "The chip wafer" (night-1226, lane d-chips): the chip cycle read from the companies' own SEC filings.

  Ten big US-listed chip companies (designers, memory, makers, tool makers). For every quarter: sales, stock on hand (inventory), spending on
  plants and equipment, and "days of stock" = inventory / that quarter's cost of sales x days in the quarter. Fiscal quarters that end on
  different days are lined up by the calendar quarter their MIDDLE day falls in, and nothing is guessed: a missing figure stays null.
  nq      what NQ futures did in the 63 sessions after the last of the ten had filed, when the group's days of stock were rising against a
          year before and when they were falling, with the count and the plain base rate next to it (data/NQ_1d.csv, never Yahoo / CFD).

    python -X utf8 tools/hubs/chips_build.py                # 10 requests to data.sec.gov -> nq/hubs/chips.json
    python -X utf8 tools/hubs/chips_build.py --force        # download even if the file is less than 6 days old (safe to run nightly without it)
    python -X utf8 tools/hubs/chips_build.py --offline      # no network: keep the filings on file, redo the sums and NQ

Free official source, generic User-Agent, a pause between requests. A company that fails to load keeps its last good figures.
Reads no account file, imports no bot code. Checked by tests/test_w26_d-chips.py.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
HUBS = os.path.join(ROOT, "tools", "web_public", "nq", "hubs")
OUT = os.path.join(HUBS, "chips.json")
UA = "olympus-research/1.0"
FACTS = "https://data.sec.gov/api/xbrl/companyfacts/CIK%010d.json"
SHOW = 24                                   # rings on the wafer (6 years)
KEEP = 44                                   # quarters kept on file
FWD = 63                                    # NQ sessions looked at after the filings: one quarter
#        ticker  CIK      name                 what it does
FIRMS = [("NVDA", 1045810, "Nvidia", "AI chips"), ("AVGO", 1730168, "Broadcom", "Network and custom chips"),
         ("AMD", 2488, "AMD", "Processors and AI chips"), ("QCOM", 804328, "Qualcomm", "Phone chips"),
         ("TXN", 97476, "Texas Instruments", "Everyday chips"), ("INTC", 50863, "Intel", "Processors, own plants"),
         ("MU", 723125, "Micron", "Memory"), ("AMAT", 6951, "Applied Materials", "Chip-making tools"),
         ("LRCX", 707549, "Lam Research", "Chip-making tools"), ("KLAC", 319201, "KLA", "Chip-testing tools")]
SALES = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"]
COST = ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"]
SPEND = ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"]
_D = dt.date.fromisoformat


def fetch(url: str, timeout: int = 60) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout) as r:
        return r.read()


def _usd(gaap: dict, tag: str) -> list:
    return ((gaap.get(tag) or {}).get("units") or {}).get("USD") or []


def by_quarter(gaap: dict, tags: list) -> dict:
    """{quarter end: value} for a money flow. A filed single quarter is used as it is; where a filing only gives the year so far (spending,
    and every fourth quarter), it is the difference between two year-so-far figures with the same start. The latest filing wins."""
    out: dict = {}
    for tag in tags:
        last: dict = {}
        for x in _usd(gaap, tag):
            if x.get("start"):
                k = (x["start"], x["end"])
                if k not in last or x["filed"] >= last[k][1]:
                    last[k] = (x["val"], x["filed"])
        one, runs = {}, {}
        for (s, e), (v, _) in last.items():
            s, e = _D(s), _D(e)
            if 75 <= (e - s).days <= 105:
                one[e] = v
            runs.setdefault(s, []).append((e, v))
        for run in runs.values():
            run.sort()
            for (e0, v0), (e1, v1) in zip(run, run[1:]):
                if 75 <= (e1 - e0).days <= 105 and e1 not in one:
                    one[e1] = v1 - v0
        for e, v in one.items():                     # two tags for the same quarter: the wider one (all sales, not only contracts)
            if e not in out or v > out[e]:
                out[e] = v
    return out


def on_hand(gaap: dict, tag: str = "InventoryNet") -> tuple:
    """({quarter end: inventory}, {quarter end: the day it was first filed})"""
    val, seen = {}, {}
    for x in sorted(_usd(gaap, tag), key=lambda x: x["filed"]):
        e = _D(x["end"])
        val[e] = x["val"]
        seen.setdefault(e, x["filed"])
    return val, seen


def quarter_of(end: dt.date) -> str:
    m = end - dt.timedelta(days=45)
    return "%d Q%d" % (m.year, (m.month + 2) // 3)


def firm_rows(gaap: dict) -> dict:
    """{'2026 Q3': [sales, cost, inventory, spending, quarter end, first filed]} in million dollars"""
    sales, cost, spend, gross = (by_quarter(gaap, t) for t in (SALES, COST, SPEND, ["GrossProfit"]))
    inv, filed = on_hand(gaap)
    mm = lambda v: None if v is None else round(v / 1e6, 1)
    out = {}
    for e in sorted(sales):
        c = cost.get(e)
        if c is None and e in gross:
            c = sales[e] - gross[e]
        out[quarter_of(e)] = [mm(sales[e]), mm(c), mm(inv.get(e)), mm(spend.get(e)), e.isoformat(), filed.get(e)]
    return dict(sorted(out.items())[-KEEP:])


def days_of_stock(inv, cost, days: int = 91):
    return round(inv / cost * days, 1) if inv and cost and cost > 0 else None


# ------------------------------------------------------------------------------------------------ NQ afterwards
def nq_days(path: str | None = None) -> list:
    with open(path or os.path.join(ROOT, "data", "NQ_1d.csv")) as f:
        return [(dt.datetime.fromtimestamp(int(r["time"]), dt.timezone.utc).date().isoformat(), float(r["close"])) for r in csv.DictReader(f)]


def after(nq: list, day: str, n: int):
    """NQ's change in % over the n sessions after the first close on or after `day`; None when the window is not complete or not covered"""
    if not nq or day < nq[0][0]:
        return None
    i = next((k for k, r in enumerate(nq) if r[0] >= day), None)
    return None if i is None or i + n >= len(nq) else round((nq[i + n][1] / nq[i][1] - 1) * 100, 2)


def tally(moves: list) -> dict:
    m = [x for x in moves if x is not None]
    return {"n": len(m), "up": sum(x > 0 for x in m), "avg": round(sum(m) / len(m), 1) if m else None}


def base(nq: list, n: int) -> dict:
    """every possible start day: the plain base rate"""
    return tally([(nq[i + n][1] / nq[i][1] - 1) * 100 for i in range(len(nq) - n)])


# ------------------------------------------------------------------------------------------------ the page's file
def summarise(firms: dict, nq: list, now: str) -> dict:
    """firms = {ticker: firm_rows}. Group sums only use quarters every company has filed."""
    whole = sorted(set.intersection(*[{q for q, r in rows.items() if r[0] and r[1] and r[2]} for rows in firms.values()]))
    tot = []
    for q in whole:
        rs = [rows[q] for rows in firms.values()]
        s, c, i, x = (sum(r[k] or 0 for r in rs) for k in range(4))
        tot.append({"q": q, "sales": round(s / 1e3, 1), "stock": round(i / 1e3, 1), "spend": round(x / 1e3, 1),
                    "days": days_of_stock(i, c), "known": max(r[5] for r in rs)})
    at = {t["q"]: t for t in tot}
    prev = lambda q: at.get("%d%s" % (int(q[:4]) - 1, q[4:]))
    up, dn = [], []
    for t in tot:
        p = prev(t["q"])
        t["yoy"] = round((t["sales"] / p["sales"] - 1) * 100, 1) if p else None
        if p:
            (up if t["days"] > p["days"] else dn).append(after(nq, t["known"], FWD))
    last = tot[-1]
    old = prev(last["q"])
    qs = whole[-SHOW:]
    out_f = []
    for tk, _, name, kind in FIRMS:
        rows = firms[tk]
        out_f.append({"t": tk, "name": name, "kind": kind, "end": rows[qs[-1]][4],
                      "sales": [round(rows[q][0] / 1e3, 2) for q in qs], "stock": [round(rows[q][2] / 1e3, 2) for q in qs],
                      "spend": [None if rows[q][3] is None else round(rows[q][3] / 1e3, 2) for q in qs],
                      "days": [days_of_stock(rows[q][2], rows[q][1]) for q in qs]})
    peak = max(tot, key=lambda t: t["days"])
    big = max(out_f, key=lambda f: f["sales"][-1])
    share = round(big["sales"][-1] / last["sales"] * 100)
    growing = last["sales"] > old["sales"]
    piling = last["days"] > old["days"]
    state = {(1, 0): "Selling faster than they stock", (1, 1): "Growing, but stock is building", (0, 1): "Slowing with stock piling up",
             (0, 0): "Slow, but working stock off"}[(int(growing), int(piling))]
    return {"v": 1, "asof": now[:10], "built": now, "source": "SEC EDGAR company filings (10-Q, 10-K)", "quarters": qs, "firms": out_f,
            "total": tot[-SHOW:], "last": last, "year_ago": old, "peak": {"q": peak["q"], "days": peak["days"]}, "since": tot[0]["q"],
            "big": {"name": big["name"], "share": share}, "state": state, "growing": growing, "piling": piling,
            "nq": {"sessions": FWD, "from": nq[0][0], "to": nq[-1][0], "stock_up": tally(up), "stock_down": tally(dn), "base": base(nq, FWD)}}


def write(path: str, obj: dict) -> int:
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        f.write(s)
    os.replace(path + ".tmp", path)
    return len(s)


def last_good(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def recent(old: dict, days: int = 6) -> bool:
    """the figures on file are complete and less than a week old: companies file once a quarter, so the nightly run need not download them again"""
    try:
        built = dt.datetime.fromisoformat(old["built"].replace("Z", "+00:00"))
    except (KeyError, ValueError):
        return False
    return not old.get("stale") and (dt.datetime.now(dt.timezone.utc) - built).days < days


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="build nq/hubs/chips.json from SEC filings")
    ap.add_argument("--offline", action="store_true", help="no network: redo the sums from the filings already on file")
    ap.add_argument("--force", action="store_true", help="download even when the figures on file are less than 6 days old")
    a = ap.parse_args(argv)
    old = last_good(OUT)
    a.offline = a.offline or (recent(old) and not a.force)
    firms, bad = dict(old.get("raw") or {}), []
    if not a.offline:
        for tk, cik, *_ in FIRMS:
            try:
                rows = firm_rows(json.loads(fetch(FACTS % cik))["facts"]["us-gaap"])
                if len(rows) < SHOW:
                    raise ValueError("only %d quarters" % len(rows))
                firms[tk] = rows
            except Exception as e:                     # one company down: its last good figures stay
                bad.append(tk)
                print("chips: %s not loaded (%s)" % (tk, e))
            time.sleep(2)                              # big files: slow and polite (the SEC answered 429 at 0.4 s)
    if len(firms) < len(FIRMS):
        print("chips: no complete set of filings yet, file left as it was")
        return 1
    fresh = not a.offline and not bad
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if fresh or not old.get("built") else old["built"]
    out = summarise(firms, nq_days(), now)
    out["stale"] = bad
    out["raw"] = firms
    print("chips: %s, %d bytes" % (out["last"]["q"], write(OUT, out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
