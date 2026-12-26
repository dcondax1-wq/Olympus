"""Data hub cryptopulse (wave 12-26, lane d-crypto): bitcoin and ether against NQ, together or apart.

    python -X utf8 tools/hubs/cryptopulse_build.py [--out FILE] [--offline] [--full]

Source: Coinbase Exchange public hourly candles (free, no key) and data/NQ_5m.csv. Every daily move runs 4:00 PM to 4:00 PM New York time on
BOTH sides. The coin marks are kept in the output file, so a night only asks for the last days; --full reads all hours since Oct 2021 again.
--offline (or no network) keeps the saved marks.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

import cross_core as cc

ET, W = ZoneInfo("America/New_York"), 30
START = dt.date(2021, 10, 15)
COINS = (("btc", "BTC-USD"), ("eth", "ETH-USD"))


def hours(pair: str, t0: int, t1: int) -> dict:
    """hour start (epoch) -> close"""
    step, out = 300 * 3600, {}
    f = lambda s: dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def one(a):
        u = f"https://api.exchange.coinbase.com/products/{pair}/candles?granularity=3600&start={f(a)}&end={f(min(t1, a + step - 3600))}"
        x = json.loads(cc.get(u, 5))
        time.sleep(0.25)
        return x
    with ThreadPoolExecutor(3) as ex:
        for rows in ex.map(one, range(t0, t1, step)):
            for r in rows:
                out[int(r[0])] = float(r[4])
    return out


def at(h: dict, day: str, hour: int):
    """the price at a New York hour = the close of the hour before"""
    d = dt.date.fromisoformat(day)
    return h.get(int(dt.datetime(d.year, d.month, d.day, hour, tzinfo=ET).timestamp()) - 3600)


def lead(H: dict, b: pd.DataFrame) -> dict:
    """who moves first, hour by hour: the link of one market's hour with the OTHER market's next hour. Hours where both trade, 6 PM to 5 PM ET."""
    x = b[b["time"] % 3600 == 3300].set_index("time")                                       # the 5-minute bar that ends an hour
    n = pd.DataFrame({"c": x["close"], "p": x["close"] - x["off"]})
    n.index = n.index + 300 - 3600                                                          # -> the start of that hour, as the coins have it
    j = n.join(pd.Series(H["btc"], name="btc")).join(pd.Series(H["eth"], name="eth")).dropna()
    ok = pd.Series(j.index, j.index).diff() == 3600                                         # only true neighbours, never over a break
    r = pd.DataFrame({"nq": j["c"].diff() / j["p"].shift(1), "btc": j["btc"].pct_change(), "eth": j["eth"].pct_change()})[ok]
    nx = r.shift(-1)[pd.Series(r.index, r.index).diff().shift(-1) == 3600]
    k = r.index.intersection(nx.index)
    a, z = r.loc[k], nx.loc[k]
    day = lambda t: dt.datetime.fromtimestamp(int(t), ET).strftime("%Y-%m-%d")
    c = lambda u, v: round(cc.corr(u, v), 3)
    yr = pd.Series([day(t)[:4] for t in k], k)
    return {"n": len(k), "from": day(k[0]), "to": day(k[-1]), "same": c(a["nq"], a["btc"]), "btc": c(a["btc"], z["nq"]), "nq": c(a["nq"], z["btc"]), "self": c(a["nq"], z["nq"]),
            "hit": cc.same_way(a["btc"], z["nq"]), "years": [[int(y), c(a["btc"][yr == y], z["nq"][yr == y]), c(a["nq"][yr == y], z["btc"][yr == y])] for y in sorted(set(yr))]}


def marks(old: dict, offline: bool, full: bool) -> tuple:
    """day -> [btc 16:00, eth 16:00, btc 9:00, btc 18:00] for every calendar day; plus the time of the newest hour read"""
    m = {} if full else {r[0]: r[1:] for r in old.get("marks", [])}
    if offline:
        return m, old.get("read", ""), old.get("lead")
    now = int(time.time()) // 3600 * 3600
    a = START if not m else max(START, dt.date.fromisoformat(max(m)) - dt.timedelta(days=6))
    t0 = int(dt.datetime(a.year, a.month, a.day, tzinfo=dt.timezone.utc).timestamp())
    H = {k: hours(p, t0, now) for k, p in COINS}
    H = {k: {t: c for t, c in v.items() if t + 3600 <= now} for k, v in H.items()}      # finished hours only
    d, end = a, dt.datetime.now(ET).date()
    while d <= end:
        s = d.isoformat()
        r = [at(H["btc"], s, 16), at(H["eth"], s, 16), at(H["btc"], s, 9), at(H["btc"], s, 18), at(H["btc"], s, 17)]
        if s in m and d > a and r[0] and m[s][0] and abs(r[0] / m[s][0] - 1) > 1e-3:
            raise SystemExit(f"saved bitcoin price of {s} does not match the source")
        if any(r):
            m[s] = [(round(x, 1) if i == 1 else round(x)) if x else (m.get(s) or [None] * 5)[i] for i, x in enumerate(r)]
            if d.weekday() not in (4, 6):
                m[s][3] = m[s][4] = 0                                       # 5 and 6 PM only matter round a weekend
        d += dt.timedelta(days=1)
    return m, dt.datetime.fromtimestamp(now, ET).strftime("%Y-%m-%d %H:%M ET"), lead(H, cc.bars()) if full or not old else old.get("lead")


def build(m: dict, read: str, ld: dict | None = None) -> dict:
    for k, r in m.items():
        if dt.date.fromisoformat(k).weekday() not in (4, 6):
            r[3] = r[4] = 0
    b = cc.bars()
    q = cc.nq_marks(b, 960)
    C = pd.DataFrame.from_dict(m, orient="index", columns=["btc", "eth", "b9", "b18", "b17"]).sort_index().astype(float)
    j = q.join(C, how="inner").dropna(subset=["btc", "eth"])
    j["nq"] = cc.nq_ret(j["c"], j["p"])
    for k in ("btc", "eth"):
        j["r" + k] = j[k].pct_change()
        j["c" + k] = j["nq"].rolling(W).corr(j["r" + k])
    d = j.iloc[1:]
    yr = d.index.str[:4]
    v = d.dropna(subset=["cbtc"])
    now = {k: round(float(v["c" + k].iat[-1]), 2) for k in ("btc", "eth")}
    pctl = {k: round(float((v["c" + k] < v["c" + k].iat[-1]).mean()), 3) for k in ("btc", "eth")}
    allc = {k: round(cc.corr(d["nq"], d["r" + k]), 3) for k in ("btc", "eth")}
    beta = {k: round(float(np.polyfit(d["nq"], d["r" + k], 1)[0]), 2) for k in ("btc", "eth")}
    years = [[int(y), round(cc.corr(g["nq"], g["rbtc"]), 2), round(cc.corr(g["nq"], g["reth"]), 2), len(g)] for y, g in d.groupby(yr) if len(g) >= 40]

    # does the coin tell NQ anything BEFORE it moves?
    o930 = b[b["m"] == 570].drop_duplicates("day").set_index("day")
    j["day"] = (j["c"] - o930["open"].reindex(j.index)) / (j["p"])                      # 9:30 to 4 PM
    j["night"] = j["b9"] / j["btc"].shift(1) - 1                                        # bitcoin, 4 PM the day before to 9 AM
    x = j.dropna(subset=["day", "night"])
    night = cc.same_way(x["night"], x["day"])
    hold = [[int(y), *(lambda s: [s["hit"], s["base"], s["n"]])(cc.same_way(g["night"], g["day"]))] for y, g in x.groupby(x.index.str[:4]) if len(g) >= 40]

    # the weekend: bitcoin trades, NQ does not (Fri 5 PM to Sun 6 PM ET)
    c17 = cc.nq_marks(b, 1020)
    s18 = b[b["m"] == 1080].drop_duplicates("day").set_index("day")
    wk = []
    for s in s18.index:
        D = dt.date.fromisoformat(s)
        fr, mo = (D - dt.timedelta(days=2)).isoformat(), (D + dt.timedelta(days=1)).isoformat()
        if D.weekday() != 6 or fr not in c17.index or fr not in C.index or s not in C.index:
            continue
        w = C.at[s, "b18"] / C.at[fr, "b17"] - 1
        o = s18.at[s, "open"]
        gap = (o - c17.at[fr, "c"]) / c17.at[fr, "p"]
        rest = (q.at[mo, "c"] - o) / q.at[mo, "p"] if mo in q.index else np.nan
        if np.isfinite(w) and np.isfinite(gap):
            wk.append((s, w, gap, rest))
    K = pd.DataFrame(wk, columns=["d", "w", "gap", "rest"])
    big = K[K["w"].abs() >= 0.03]
    kr = K.dropna(subset=["rest"])
    mid = "2024-05-01"
    half = [[t, cc.same_way(g["w"], g["gap"])["hit"], len(g)] for t, g in (("to April 2024", K[K["d"] < mid]), ("since", K[K["d"] >= mid]))]
    weekend = {"n": len(K), "half": half, "per1": round(float(np.polyfit(K["w"], K["gap"], 1)[0]), 3), "bigavg": [round(float(g["gap"].mean()) * 100, 2) for g in (K[K["w"] <= -0.03], K[K["w"] >= 0.03])], "bign": [int((K["w"] <= -0.03).sum()), int((K["w"] >= 0.03).sum())], "corr": round(cc.corr(K["w"], K["gap"]), 2), "gap": cc.same_way(K["w"], K["gap"]), "big": cc.same_way(big["w"], big["gap"]),
               "rest": cc.same_way(kr["w"], kr["rest"]), "pts": [[r.d, round(r.w * 100, 2), round(r.gap * 100, 2)] for r in K.itertuples()]}

    # big bitcoin days: NQ in the same 24 hours, and in the next 24
    nx = d["nq"].shift(-1)
    crash = {"cut": 5, "dn": cc.after(d["rbtc"] <= -0.05, d["nq"]), "dn1": cc.after(d["rbtc"] <= -0.05, nx), "up": cc.after(d["rbtc"] >= 0.05, d["nq"]), "up1": cc.after(d["rbtc"] >= 0.05, nx)}
    split = cc.after((v["cbtc"] < 0).values, v["nq"].shift(-1)) if (v["cbtc"] < 0).any() else {"n": 0}

    last = d.index[-1]
    lc = C.dropna(subset=["b18"]).index[-1]
    newest = C["btc"].dropna().index[-1]
    since = {"from": last, "to": newest, "btc": cc.r4(C.at[newest, "btc"] / C.at[last, "btc"] - 1), "eth": cc.r4(C.at[newest, "eth"] / C.at[last, "eth"] - 1)} if newest > last else None
    word = lambda c: "moving together" if c >= 0.5 else "loosely together" if c >= 0.2 else "going their own ways" if c > -0.2 else "moving opposite ways"
    one = (f"Bitcoin and NQ are {word(now['btc'])}: their last {W} days match {now['btc']:.2f} on a scale where 1 is in step and 0 is no link. "
           f"Ether is at {now['eth']:.2f}. Since 2021 the usual match is {allc['btc']:.2f}.")
    return {"id": "cryptopulse", "asof": last, "read": read, "since": d.index[0], "one": one, "win": W, "n": len(d),
            "src": "Coinbase Exchange public hourly prices and NQ futures 5-minute bars", "now": now, "pctl": pctl, "all": allc,
            "ci": {k: cc.corr_ci(allc[k], len(d)) for k in allc}, "nowci": {k: cc.corr_ci(now[k], W) for k in now}, "beta": beta, "years": years,
            "same": {k: cc.same_way(d["nq"], d["r" + k]) for k in ("btc", "eth")}, "night": night, "hold": hold, "weekend": weekend, "crash": crash, "lead": ld, "apart": split,
            "apartShare": round(float((v["cbtc"] < 0.2).mean()), 3), "px": {"btc": C.at[newest, "btc"], "eth": C.at[newest, "eth"], "d": newest}, "after": since,
            # one row a session: date, corr btc, corr eth, NQ %, btc %, eth %
            "days": [[i, *(None if not np.isfinite(z) else round(float(z), 2) for z in (r.cbtc, r.ceth)), *(round(float(z) * 100, 2) for z in (r.nq, r.rbtc, r.reth))] for i, r in zip(d.index, d.itertuples())],
            "marks": [[k, *(None if z is None or z != z else z for z in m[k])] for k in sorted(m)]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(cc.OUT, "cryptopulse.json"))
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--full", action="store_true")
    a = ap.parse_args()
    live = os.path.join(cc.OUT, "cryptopulse.json")
    src = a.out if os.path.exists(a.out) else live
    old = json.load(open(src, encoding="utf-8")) if os.path.exists(src) else {}
    try:
        m, read, ld = marks(old, a.offline, a.full)
    except OSError as e:                                                                    # no network tonight: the saved marks, their own read time
        if not old:
            raise
        print("source not reached, saved prices used:", e)
        m, read, ld = marks(old, True, False)
    if not m:
        raise SystemExit("no coin prices saved yet: run once online")
    cc.write(a.out, build(m, read, ld))


if __name__ == "__main__":
    main()
