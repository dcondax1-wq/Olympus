"""Data hub "The pull" (night-1228, lane newhubs): how hard big funds pull on gold, silver, copper, oil and gas, and what followed.

    python -X utf8 tools/hubs/metals_build.py [--out FILE] [--offline]

  weeks   CFTC Disaggregated Commitments of Traders, futures only: longs and shorts of "managed money" (the funds) and open interest, every
          Tuesday. pull = net / open interest in %. rank = where that stands in the 156 weeks up to and including that week, 0-100.
  price   World Bank Commodity Price Data ("Pink Sheet"), monthly averages, CC BY 4.0. No exchange price is read.
  after   written down before any number was read: a month is "crowded" when the last report out before it ends ranks 90 or more, "empty" at
          10 or less. What followed = the average price two months later against the average price one month later, so nothing is used
          before it was public. Against every month of the same market. 5 markets x 2 = 10 looks. Luck = how often the same pattern of
          crowded months, slid through time, does as well, times 10. Real = luck under 0.05.

Free official files, generic User-Agent. A source that does not answer keeps its last good numbers.
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import os
import re
import sys
import urllib.parse

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cross_core as cc  # noqa: E402

OUT = os.path.join(cc.OUT, "metals.json")
#          id        code      name      World Bank column     unit             contract
MARKETS = [("oil", "067651", "Oil", "Crude oil, WTI", "a barrel", "1,000 barrels"), ("silver", "084691", "Silver", "Silver", "an ounce", "5,000 ounces"),
           ("gold", "088691", "Gold", "Gold", "an ounce", "100 ounces"), ("copper", "085692", "Copper", "Copper", "a tonne", "25,000 pounds"),
           ("gas", "023651", "Natural gas", "Natural gas, US", "a million BTU", "10,000 million BTU")]
WIN, HI, LO, SHOW = 156, 90, 10, 156
WB = "https://www.worldbank.org/en/research/commodity-markets"
COLS = ["report_date_as_yyyy_mm_dd", "cftc_contract_market_code", "open_interest_all", "m_money_positions_long_all", "m_money_positions_short_all"]


def cftc() -> dict:
    q = {"$select": ",".join(COLS), "$where": "cftc_contract_market_code in(%s)" % ",".join("'%s'" % m[1] for m in MARKETS), "$order": "report_date_as_yyyy_mm_dd", "$limit": "20000"}
    js = json.loads(cc.get("https://publicreporting.cftc.gov/resource/72hh-3qpy.json?" + urllib.parse.urlencode(q)))
    out: dict = {m[0]: {} for m in MARKETS}
    ids = {m[1]: m[0] for m in MARKETS}
    for r in js:
        out[ids[r[COLS[1]]]][r[COLS[0]][:10]] = [int(float(r[c])) for c in COLS[2:]]
    return {k: sorted([d] + v for d, v in w.items() if v[0] > 0) for k, w in out.items()}


def pinksheet() -> tuple:
    """({id: {'2026-11': price}}, the file's own date line)"""
    import openpyxl
    page = cc.get(WB).decode("utf-8", "replace")
    m = re.search(r'https://thedocs\.worldbank\.org/[^" ]*CMO-Historical-Data-Monthly\.xlsx', page)
    if not m:
        raise ValueError("no monthly file on the World Bank page")
    ws = openpyxl.load_workbook(io.BytesIO(cc.get(m[0])), read_only=True, data_only=True)["Monthly Prices"]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    head = next(r for r in rows if any(str(c or "").strip() == "Gold" for c in r))
    col = {k: next(i for i, c in enumerate(head) if re.sub(r"[\s*]+$", "", str(c or "").strip()) == w) for k, _, _, w, _, _ in MARKETS}
    out: dict = {k: {} for k in col}
    for r in rows:
        t = re.fullmatch(r"(\d{4})M(\d\d)", str(r[0] or ""))
        if t:
            for k, i in col.items():
                if isinstance(r[i], (int, float)):
                    out[k]["%s-%s" % t.groups()] = round(float(r[i]), 3)
    return out, next((str(r[0]) for r in rows[:8] if "pdated" in str(r[0])), "")


def ranks(x: list, win: int = WIN) -> list:
    return [None if i + 1 < win else round(float(np.mean(np.array(x[i + 1 - win:i + 1]) <= x[i])) * 100) for i in range(len(x))]


def add(ym: str, n: int) -> str:
    y, m = int(ym[:4]), int(ym[5:]) - 1 + n
    return "%04d-%02d" % (y + m // 12, m % 12 + 1)


def after(weeks: list, rk: list, price: dict) -> dict:
    """every month: the last rank already public when it ended (the report is out 3 days after its Tuesday), then the move from month +1 to month +2"""
    last: dict = {}
    for w, r in zip(weeks, rk):
        if r is not None:
            last[(dt.date.fromisoformat(w[0]) + dt.timedelta(days=3)).isoformat()[:7]] = r
    M = [(m, r, (price[add(m, 2)] / price[add(m, 1)] - 1) * 100) for m, r in sorted(last.items()) if add(m, 1) in price and add(m, 2) in price]
    if len(M) < 60:
        return {}
    r, y = np.array([q[1] for q in M]), np.array([q[2] for q in M])
    out = {"from": M[0][0], "to": M[-1][0], "base": {"n": len(y), "up": round(float((y > 0).mean()) * 100), "avg": round(float(y.mean()), 1)}}
    for k, s in (("crowded", r >= HI), ("empty", r <= LO)):
        n = int(s.sum())
        if n < 8:
            out[k] = {"n": n}
            continue
        d = abs(y[s].mean() - y.mean())
        sl = np.array([abs(y[np.roll(s, j)].mean() - y.mean()) for j in range(1, len(y))])
        out[k] = {"n": n, "up": round(float((y[s] > 0).mean()) * 100), "avg": round(float(y[s].mean()), 1), "luck": round(min(1.0, 10 * float((np.sum(sl >= d) + 1) / len(y))), 2)}
        out[k]["real"] = out[k]["luck"] < 0.05
    return out


def state(r) -> str:
    return "crowded" if r >= HI else "empty" if r <= LO else "normal"


def words(M: list) -> str:
    """what the funds do now, then whether following them ever paid"""
    names = lambda k: [m["name"].lower() for m in M if m["state"] == k]
    join = lambda a: a[0] if len(a) == 1 else ", ".join(a[:-1]) + " and " + a[-1]
    cold, hot, g = names("empty"), names("crowded"), next(m for m in M if m["id"] == "gold")
    looks = [m["after"][k] for m in M for k in ("crowded", "empty") if m["after"].get(k, {}).get("avg") is not None]
    a = "Funds are crowded into %s." % join(hot) if hot else ""
    b = "Funds have almost left %s." % join(cold) if cold else ""
    c = "" if "gold" in hot + cold else "They lean on gold about as much as usual."
    n = sum(q["real"] for q in looks)
    return " ".join(x for x in (a, b, c, "Following them has not paid: %d of %d looks beat luck." % (n, len(looks)) if not n else "%d of %d looks at what came next beat luck." % (n, len(looks))) if x)


def build(W: dict, P: dict, updated: str) -> dict:
    M = []
    for k, _, name, _, unit, size in MARKETS:
        w = W[k]
        pull = [round((q[2] - q[3]) / q[1] * 100, 1) for q in w]
        rk = ranks(pull)
        pm = sorted(P[k])
        M.append({"id": k, "name": name, "unit": unit, "size": size, "net": w[-1][2] - w[-1][3], "long": w[-1][2], "short": w[-1][3], "pull": pull[-1], "rank": rk[-1], "state": state(rk[-1]),
                  "since": w[-WIN][0], "price": P[k][pm[-1]], "month": pm[-1], "year": round((P[k][pm[-1]] / P[k][add(pm[-1], -12)] - 1) * 100, 1),
                  "pulls": pull[-SHOW:], "ranks": rk[-SHOW:], "after": after(w, rk, P[k])})
    days = [q[0] for q in W["gold"]][-SHOW:]
    top = max(abs(v) for m in M for v in m["pulls"])
    return {"id": "metals", "asof": days[-1], "one": words(M), "weeks": days, "top": top, "markets": M, "prices_to": M[0]["month"], "prices_updated": updated,
            "source": "CFTC Commitments of Traders (managed money, futures only); prices: World Bank Commodity Price Data, monthly averages, CC BY 4.0"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    if a.offline:
        print("metals: offline, last good file kept")
        return 0
    try:
        W = cftc()
        P, up = pinksheet()
        n = {len(v[-SHOW:]) for v in W.values()} | {len(set(q[0] for q in W["gold"][-SHOW:]) - set(q[0] for q in v)) for v in W.values()}
        if n != {SHOW, 0}:
            raise ValueError("the five markets do not share the same weeks")
        d = build(W, P, up)
    except Exception as e:  # noqa: BLE001
        print("metals: %s: %s; last good file kept" % (e.__class__.__name__, str(e)[:120]))
        return 0 if os.path.isfile(a.out) else 1
    cc.write(a.out, d)
    return 0


if __name__ == "__main__":
    sys.exit(main())
