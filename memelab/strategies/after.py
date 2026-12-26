"""python -m memelab.strategies.after : questions asked AFTER the 12 results were seen, to try to break the ones that look positive. Written into tests.json under "after".
These are extra looks at the same data: they can take trust away, they can never make a rule pass."""
from __future__ import annotations

import calendar
import json
import time

import numpy as np

from . import engine as E
from . import fetch, run as R, score as S

NEAR = {                              # the written setting is in the middle of each grid
    "crash_dip": [dict(drop=d, hold=h) for d in (-0.15, -0.20, -0.25, -0.30) for h in (1, 3, 5, 7)],
    "leaders": [dict(look=k, top=n, min_coins=10) for k in (7, 14, 21, 28) for n in (1, 3, 5)],
    "exit_trailing": [dict(high=h, trail=t) for h in (10, 20, 40) for t in (0.15, 0.25, 0.35)],
}


def any_day(trades, daily, split):
    """The same coins, the same number of days, the same half, but bought on any day at all: what the average buy made. Rule minus this = what the rule's timing added."""
    by, memo, out = {k["name"]: k for k in daily}, {}, []
    for r in trades:
        k, n, old = by[r["coin"]], max(1, round((r["t1"] - r["t0"]) / E.DAY)), r["t0"] < split
        key = (r["coin"], n, old)
        if key not in memo:
            o, t = k["o"], k["t"]
            i = np.arange(len(o) - n)
            i = i[(t[i] < split) == old]
            memo[key] = np.mean([E.money(a, b) for a, b in zip(o[i], o[i + n])]) if len(i) else np.nan
        out.append(memo[key])
    return S.r2(np.nanmean(out))


def account(trades, start=1000, slots=10, n=300, seed=1226):
    """A $1,000 account that puts $100 in each buy, 10 at most, no buy without the cash. More buys than room on one day: drawn at random, n times over.
    Marked only when something is sold, so the real worst fall is deeper."""
    rng, ends, falls = np.random.default_rng(seed), [], []
    for _ in range(n):
        cash, open_, top, fall = float(start), [], float(start), 0.0
        order = sorted(range(len(trades)), key=lambda i: (trades[i]["t0"], rng.random()))
        for i in order:
            r = trades[i]
            for q in sorted((q for q in open_ if q[0] <= r["t0"]), key=lambda q: q[0]):
                cash += 100 + q[1]
                open_.remove(q)
                worth = cash + 100 * len(open_)
                top = max(top, worth)
                fall = max(fall, 1 - worth / top)
            if len(open_) < slots and cash >= 100:
                cash -= 100
                open_.append((r["t1"], r["pnl"]))
        ends.append(cash + sum(100 + q[1] for q in open_))
        falls.append(fall)
    return dict(start=start, middle=S.r2(np.median(ends), 0), low=S.r2(np.percentile(ends, 5), 0), high=S.r2(np.percentile(ends, 95), 0), worst_fall=S.r2(np.median(falls), 3))


def main():
    out = json.load(open(R.OUT, encoding="utf-8"))
    cfg = E.rules()
    daily, hourly, btc_d, btc_h = R.load()
    x = dict(end=fetch.END, filter=cfg["size_filter"], btc=btc_d, btc_h=btc_h, left=R.left_exchange())
    split = calendar.timegm(time.strptime(cfg["split"]["date"], "%Y-%m-%d"))
    clock = S.Clock(btc_h, min(int(k["t"][0]) for k in daily), fetch.END)
    closes = {k["name"]: S.coin_closes(k, clock) for k in daily}
    src = {k["name"]: k["source"] for k in daily}
    res = dict(note="asked after the results were seen: these can only take trust away", curve="running total in $, every 4 weeks from %s, $100 a buy" % R.day(clock.d0), rules={})
    for r in cfg["rules"]:
        tr = S.prepare(E.run(r, daily, hourly, x), clock)
        a = {} if r["key"] == "bitcoin_lead" else dict(any_day=any_day(tr, daily, split))
        a["without_doge"] = S.part([t for t in tr if t["coin"] != "DOGE"])["net"]
        a["by_source"] = {s: [q["trades"], q["net"]] for s in ("binance", "coinbase", "kraken") for q in [S.part([t for t in tr if src[t["coin"]] == s])]}
        big = S.prepare(E.run(r, daily, hourly, dict(x, filter=dict(cfg["size_filter"], min_usd_day=1000000))), clock)
        q = S.part(big)
        a["only_busy_coins"] = dict(what="$1,000,000 a day traded", trades=q["trades"], net=q["net"])
        wk = {}
        for t in tr:
            wk.setdefault(E.week(t["t0"]), []).append(t["pnl"])
        a["average_week"] = S.r2(np.mean([np.mean(v) for v in wk.values()]))         # every week counts once, however many coins fired
        a["weeks_up"] = S.r2(np.mean([np.sum(v) > 0 for v in wk.values()]), 3)
        a["account"] = dict(all=account(tr), newer=account([t for t in tr if t["t0"] >= split]))
        top = max(wk.items(), key=lambda q: sum(q[1]))
        a["best_week"] = dict(week=R.day(top[0] * E.WEEK + E.MONDAY), buys=len(top[1]), made=S.r2(sum(top[1])), of_total=S.r2(sum(t["pnl"] for t in tr)))
        me = S.by_week(S.paths(tr, closes, clock)[0])
        z = me.mean() / (me.std() * (len(me) ** -0.5))
        a["years_to_prove"] = S.r2(len(me) / 52.18 * (2.64 / z) ** 2, 0) if z > 0 else None       # estimate: 2.64 = 5% one sided shared by 12 tries, if it keeps its past size
        a["curve"] = [S.r2(v, 0) for v in np.cumsum(me)[3::4]]
        if r["key"] in NEAR:
            g = []
            for s in NEAR[r["key"]]:
                t2 = S.prepare(E.run(dict(r, set=s), daily, hourly, x), clock)
                g.append(dict(set=s, trades=len(t2), older=S.part([t for t in t2 if t["t0"] < split])["net"], newer=S.part([t for t in t2 if t["t0"] >= split])["net"]))
            a["near"] = g
            a["near_both_up"] = "%d of %d" % (sum((q["older"] or -1) > 0 and (q["newer"] or -1) > 0 for q in g), len(g))
        res["rules"][r["key"]] = a
        print(r["key"], {k: v for k, v in a.items() if k not in ("near", "curve")})
        for q in a.get("near", []):
            print("   ", q)
    out["after"] = res
    R.write(out)


if __name__ == "__main__":
    main()
