"""Data hub "Big money" (wave 12-26, lane d-cot): who is long and who is short Nasdaq-100 futures, every week.

  weeks    CFTC Traders in Financial Futures, futures only, "NASDAQ-100 Consolidated" (E-mini + Micro in E-mini size): longs, shorts and open
           interest of asset managers, hedge funds (leveraged money), dealers and small traders. Positions are Tuesday's, or a day
           earlier in holiday weeks. (December 2026 has counts dated Mon 14, Wed 16 and Mon 21: kept as the CFTC published them.)
  rank     where the net position (net / open interest) stands in the 156 weeks up to and including that week, 0-100. Nothing later is used.
  after    what followed a crowded reading (rank >= 90 or <= 10), against ALL weeks of the same span (the base rate):
             nq    NQ futures, data/NQ_1d.csv
             es    the same rule on S&P 500 futures with the S&P 500's own report, data/ES_1d.csv: a real pattern should show up twice
           Entry = the first close at least 6 days after the Tuesday (the report comes out on Friday 3:30 PM ET, on Monday in holiday weeks),
           so nothing is measured before anybody could read it. Weeks the CFTC published late (the ION outage 2023, the shutdown 2025) are out.
           Weekly readings overlap: "episodes" counts separate crowded spells, and p comes from sliding the whole signal through time
           (circular shift), which keeps its slowness. p is two-sided against the base rate; 16 looks are made on NQ, so one p near 0.05 is what luck gives.
  same     correlation of a group's weekly change with NQ's move in the SAME Tuesday-Tuesday week: who chases, who fades. Not a forecast.

    python -X utf8 tools/hubs/bigmoney_build.py             # 2 small requests -> nq/hubs/bigmoney.json
    python -X utf8 tools/hubs/bigmoney_build.py --offline   # no network: keep the positions on file, redo what followed

Free public sources, generic User-Agent, no account file, no order, no money figure. Checked by tests/test_w26_d-cot.py.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import json
import os
import sys
import urllib.parse
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "bigmoney.json")
UA = "olympus-scout/1.0 (personal research reader, low volume)"
CODE, CODE_ES = "20974+", "13874+"
GROUPS = [("am", "asset_mgr_positions_long", "asset_mgr_positions_short"), ("lev", "lev_money_positions_long", "lev_money_positions_short"),
          ("dl", "dealer_positions_long_all", "dealer_positions_short_all"), ("sm", "nonrept_positions_long_all", "nonrept_positions_short_all")]
NAMES = {"am": "Asset managers", "lev": "Hedge funds", "dl": "Dealers", "sm": "Small traders"}
WIN, HI, LO, LAG = 156, 90, 10, 6
LATE = [("2023-01-31", "2023-03-07"), ("2025-09-30", "2025-12-23")]     # published late: nobody could act on the normal Friday


def fetch(url: str, timeout: int = 45) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout) as r:
        return r.read()


def cftc_url(code: str = CODE) -> str:
    cols = ["report_date_as_yyyy_mm_dd", "open_interest_all"] + [c for g in GROUPS for c in g[1:]]
    q = {"$select": ",".join(cols), "$where": "cftc_contract_market_code='%s'" % code, "$order": "report_date_as_yyyy_mm_dd", "$limit": "5000"}
    return "https://publicreporting.cftc.gov/resource/gpe5-46if.json?" + urllib.parse.urlencode(q)


def parse_cftc(js: list) -> list:
    """-> rows [date, open interest, am long, am short, lev l, lev s, dl l, dl s, sm l, sm s], oldest first, one per week"""
    by = {}
    for r in js:
        try:
            d = r["report_date_as_yyyy_mm_dd"][:10]
            by[d] = [d, int(float(r["open_interest_all"]))] + [int(float(r[c])) for g in GROUPS for c in g[1:]]
        except (KeyError, TypeError, ValueError):
            continue
    return [by[k] for k in sorted(by) if by[k][1] > 0]


def net_pct(rows: list, g: int) -> np.ndarray:
    return np.array([100.0 * (r[2 + 2 * g] - r[3 + 2 * g]) / r[1] for r in rows])


def ranks(x: np.ndarray, win: int = WIN) -> np.ndarray:
    """percent of the last `win` readings (this one included) that are at or under this one; nan until the window is full"""
    out = np.full(len(x), np.nan)
    for i in range(win - 1, len(x)):
        w = x[i - win + 1:i + 1]
        out[i] = 100.0 * (np.sum(w < x[i]) + 0.5 * (np.sum(w == x[i]) - 1)) / (win - 1)
    return out


def roll_gap(sym: str = "NQ"):
    """time -> points to take off the back-adjusted price to get the price that really traded (data/<sym>_rolls.json)"""
    try:
        rolls = [(int(x["switch_t"]), float(x["gap"])) for x in json.load(open(os.path.join(ROOT, "data", sym + "_rolls.json"), encoding="utf-8"))["rolls"]]
    except (OSError, ValueError, KeyError, TypeError):
        rolls = []
    return lambda t: sum(g for s, g in rolls if t < s)


def read_px(sym: str = "NQ") -> tuple:
    """(days, back-adjusted closes, the closes that really traded)"""
    d, c, raw, off = [], [], [], roll_gap(sym)
    with open(os.path.join(ROOT, "data", sym + "_1d.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            d.append(dt.datetime.fromtimestamp(int(r["time"]), dt.timezone.utc).date().isoformat()); c.append(float(r["close"])); raw.append(c[-1] - off(int(r["time"])))
    return d, c, raw


MARKETS = [("13874+", "S&P 500"), ("239742", "Small caps", "Russell 2000"), ("1170E1", "VIX", "volatility"), ("043602", "10-year note"), ("098662", "US dollar"), ("097741", "Japanese yen"), ("133741", "Bitcoin")]


def markets_url(since: str) -> str:
    cols = ["cftc_contract_market_code", "report_date_as_yyyy_mm_dd", "open_interest_all"] + [c for g in GROUPS[:2] for c in g[1:]]
    q = {"$select": ",".join(cols), "$where": "cftc_contract_market_code in(%s) AND report_date_as_yyyy_mm_dd >= '%s'" % (",".join("'%s'" % m[0] for m in MARKETS), since),
         "$order": "report_date_as_yyyy_mm_dd", "$limit": "5000"}
    return "https://publicreporting.cftc.gov/resource/gpe5-46if.json?" + urllib.parse.urlencode(q)


def other_markets(js: list, asof: str) -> list:
    """where asset managers and hedge funds stand in the last 3 years in the other big markets, same rule, same report only"""
    out = []
    for m in MARKETS:
        by = {}
        for r in js:
            if r.get("cftc_contract_market_code") == m[0]:
                try:
                    by[r["report_date_as_yyyy_mm_dd"][:10]] = [int(float(r["open_interest_all"]))] + [int(float(r[c])) for g in GROUPS[:2] for c in g[1:]]
                except (KeyError, TypeError, ValueError):
                    continue
        v = [by[d] for d in sorted(by) if by[d][0] > 0]
        if len(v) < WIN or max(by) != asof:
            continue
        q = {"name": m[1], "sub": m[2] if len(m) > 2 else ""}
        for i, k in ((1, "am"), (3, "lev")):
            q[k] = {"net": v[-1][i] - v[-1][i + 1], "rank": round(float(ranks(np.array([100.0 * (a[i] - a[i + 1]) / a[0] for a in v]))[-1]))}
        out.append(q)
    return out


def is_late(d: str) -> bool:
    return any(a <= d <= b for a, b in LATE)


def forward(rows: list, px: tuple, sessions: int) -> np.ndarray:
    """% move over `sessions` sessions from the first close at least LAG days after each report date; nan where it cannot be known"""
    d, c, raw = px
    out = np.full(len(rows), np.nan)
    for i, r in enumerate(rows):
        t = (dt.date.fromisoformat(r[0]) + dt.timedelta(days=LAG)).isoformat()
        j = bisect.bisect_left(d, t)
        if t < d[0] or j + sessions >= len(d) or is_late(r[0]):
            continue
        if (dt.date.fromisoformat(d[j]) - dt.date.fromisoformat(t)).days > 5:
            continue
        out[i] = 100.0 * (c[j + sessions] - c[j]) / raw[j]
    return out


def episodes(mask: np.ndarray, gap: int = 4) -> int:
    n, last = 0, -99
    for i in np.flatnonzero(mask):
        if i - last > gap:
            n += 1
        last = i
    return n


def after(rank: np.ndarray, fwd: np.ndarray, side: str) -> dict | None:
    ok = ~np.isnan(rank) & ~np.isnan(fwd)
    r, f = rank[ok], fwd[ok]
    m = r >= HI if side == "hi" else r <= LO
    if len(f) < 60:
        return None
    base = {"n0": int(len(f)), "up0": round(100 * float(np.mean(f > 0))), "avg0": round(float(np.mean(f)), 2)}
    if not m.any():
        return {"n": 0, "ep": 0, **base}
    gap = f[m].mean() - f.mean()
    shifts = [abs(f[np.roll(m, k)].mean() - f.mean()) for k in range(1, len(f))]
    p = (1 + sum(s >= abs(gap) - 1e-12 for s in shifts)) / (1 + len(shifts))
    return {"n": int(m.sum()), "ep": episodes(m), "up": round(100 * float(np.mean(f[m] > 0))), "avg": round(float(f[m].mean()), 2), "p": round(float(p), 3), **base}


def same_week(rows: list, net: np.ndarray, px: tuple) -> dict:
    d, c, raw = px
    a, b = [], []
    for i in range(1, len(rows)):
        j0, j1 = bisect.bisect_right(d, rows[i - 1][0]) - 1, bisect.bisect_right(d, rows[i][0]) - 1
        if j0 < 0 or j1 <= j0 or not 6 <= (dt.date.fromisoformat(rows[i][0]) - dt.date.fromisoformat(rows[i - 1][0])).days <= 8:
            continue
        a.append(net[i] - net[i - 1]); b.append((c[j1] - c[j0]) / raw[j0])
    return {"r": round(float(np.corrcoef(a, b)[0, 1]), 2), "n": len(a)} if len(a) > 30 else {"r": None, "n": len(a)}


def build(rows: list, nq: tuple, es: tuple | None, now: str) -> dict:
    g_out, tests = [], 0
    for g, (k, *_r) in enumerate(GROUPS):
        net = net_pct(rows, g)
        rk = ranks(net)
        aft = {}
        for name, rw, px in (("nq", rows, nq),) + ((("es", es[0], es[1]),) if es else ()):
            aft[name] = {}
            r2 = rk if name == "nq" else ranks(net_pct(rw, g))
            for lab, s in (("w1", 5), ("w4", 20)):
                f = forward(rw, px, s)
                for side in ("hi", "lo"):
                    aft[name][side + "_" + lab] = after(r2, f, side)
                    tests += name == "nq"
        last, prev = rows[-1], rows[-2]
        n = lambda r: r[2 + 2 * g] - r[3 + 2 * g]  # noqa: E731
        g_out.append({"k": k, "name": NAMES[k], "long": last[2 + 2 * g], "short": last[3 + 2 * g], "net": n(last), "chg": n(last) - n(prev),
                      "netp": round(float(net[-1]), 1), "rank": None if np.isnan(rk[-1]) else round(float(rk[-1])),
                      "ranks": [None if np.isnan(x) else round(float(x)) for x in rk[-WIN:]], "after": aft, "same": same_week(rows, net, nq)})
    px_d, _adj, px_c = nq
    price = []
    for r in rows[-WIN:]:
        j = bisect.bisect_right(px_d, r[0]) - 1
        price.append(round(px_c[j]) if j >= 0 and (dt.date.fromisoformat(r[0]) - dt.date.fromisoformat(px_d[j])).days <= 5 else None)
    out = {"id": "bigmoney", "built": now, "asof": rows[-1][0], "before": rows[-2][0], "src": "CFTC Traders in Financial Futures, Nasdaq-100 consolidated (E-mini + Micro in E-mini size), futures only",
           "nq_to": px_d[-1], "nq_from": px_d[0], "tests": tests, "rule": {"window": WIN, "hi": HI, "lo": LO, "lag_days": LAG, "late": LATE},
           "oi": rows[-1][1], "groups": g_out, "weeks": rows[-WIN:], "price": price}
    out["headline"] = headline(out)
    return out


def headline(o: dict) -> str:
    by = {g["k"]: g for g in o["groups"]}
    a, l = by["am"], by["lev"]
    w = lambda g: "net long" if g["net"] >= 0 else "net short"  # noqa: E731
    s = "Asset managers are %s %s contracts and hedge funds %s %s" % (w(a), format(abs(a["net"]), ","), w(l), format(abs(l["net"]), ","))
    ex = [g for g in o["groups"] if g["rank"] is not None and (g["rank"] >= HI or g["rank"] <= LO)]
    if ex:
        return s + "; " + " and ".join("%s are at a 3-year %s" % (g["name"].lower(), "high" if g["rank"] >= HI else "low") if g["rank"] in (0, 100) else
                                        "%s are crowded %s for the last 3 years" % (g["name"].lower(), "long" if g["rank"] >= HI else "short") for g in ex) + "."
    return s + "; nobody is at an extreme."


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--offline", action="store_true"); a = ap.parse_args(argv)
    old = json.load(open(OUT, encoding="utf-8")) if os.path.isfile(OUT) else {}
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if a.offline:
        print("offline: kept", old.get("asof", "nothing on file")); return 0 if old else 1
    try:
        rows = parse_cftc(json.loads(fetch(cftc_url())))
        if len(rows) < WIN + 10:
            raise ValueError("only %d weeks came back" % len(rows))
    except Exception as e:  # noqa: BLE001  (the last good file stays)
        print("CFTC failed, the last good file stays:", e); return 0 if old else 1
    try:
        es = (parse_cftc(json.loads(fetch(cftc_url(CODE_ES)))), read_px("ES"))
        if len(es[0]) < WIN + 10:
            raise ValueError("only %d weeks" % len(es[0]))
    except Exception as e:  # noqa: BLE001
        print("the S&P 500 report failed, its last good check stays:", e); es = None
    out = build(rows, read_px("NQ"), es, now)
    if es is None:
        was = {g["k"]: (g.get("after") or {}).get("es") for g in old.get("groups", [])}
        for g in out["groups"]:
            if was.get(g["k"]):
                g["after"]["es"] = was[g["k"]]
    try:
        since = (dt.date.fromisoformat(rows[-1][0]) - dt.timedelta(days=7 * (WIN + 12))).isoformat()
        out["markets"] = other_markets(json.loads(fetch(markets_url(since))), rows[-1][0])
    except Exception as e:  # noqa: BLE001
        print("the other markets failed, the last good ones stay:", e); out["markets"] = old.get("markets", [])
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)
    os.replace(tmp, OUT)
    print(out["headline"], "|", os.path.getsize(OUT), "bytes,", len(rows), "weeks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
