"""LIVE.md. python -X utf8 live.py OUT trades old|new ; then: live.py OUT read"""
import json, os, pickle, shutil, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "night1228", "oldyears")); import numpy as np, pandas as pd
OUT = sys.argv[1]; P = os.path.join(OUT, "private"); REPO = os.path.abspath(os.path.join(HERE, "..", ".."))


def trades(which):
    from rules import Rules, make_root, usd, COST, T, FEE
    if which == "old": root = os.path.join(OUT, "root"); R = Rules(root, ref=266.); span = ("2016-06-27", "2021-10-15")
    else:
        root = os.path.join(OUT, "own_root"); shutil.rmtree(root, ignore_errors=True); make_root(root)
        for f in ("NQ_5m.csv", "NQ_rolls.json"): shutil.copyfile(os.path.join(REPO, "data", f), os.path.join(root, "data", f))
        a = pd.read_csv(os.path.join(root, "data", "news", "events.csv")) if os.path.exists(os.path.join(root, "data", "news", "events.csv")) else None
        n = pd.read_csv(os.path.join(HERE, "..", "night1228", "book", "news_days.csv")); n["event"] = n.kind.map(lambda k: {"CPI": "CPI", "JOBS": "Jobs report (NFP)"}.get(k, "FOMC decision (scheduled)")); n["impact"] = "high"; n["source"] = "book lane"; os.makedirs(os.path.join(root, "data", "news"), exist_ok=True)
        n[["date", "event", "impact", "source"]].to_csv(os.path.join(root, "data", "news", "events.csv"), index=False); R = Rules(root, ref=None); span = ("2021-12-01", "2026-12-31")
    TR = R.all(["O5", "IBX", "NOISE", "BOOK_B", "BOOK_C"]); m = R.m; days = [d for d in (R.E.ds(k) for k in m.day[m.rt]) if span[0] <= d <= span[1]]; x = pd.read_csv(os.path.join(root, "data", "NQ_5m.csv")); e = pd.to_datetime(x.time, unit="s", utc=True).dt.tz_convert("America/New_York"); q = (e.dt.hour * 60 + e.dt.minute).between(570, 959); g = x[q].groupby(e[q].dt.strftime("%Y-%m-%d")); c = g.close.last(); rg = (g.high.max() - g.low.min()).rolling(20).mean().shift(1)
    wild = (rg > rg.rolling(250, min_periods=60).median()); up = (c > c.rolling(50, min_periods=20).mean()).shift(1); o = {}
    for b in ("BOOK_B", "BOOK_C"):
        L = []; seen = {}
        for t in sorted(TR[b], key=lambda t: t["t_in"]):
            if t["day"] not in set(days): continue
            sc = R.scale(t["day"]) if which == "old" else 1.0; L.append(dict(day=t["day"], t=t["t_in"], rule=t["rule"], side=t["side"], usd=usd(t, "NQ", sc), risk=(t["risk"] / sc + (COST["mid"][0] + 2) * T) * 2 + FEE, agree=any(x == t["side"] and h < t["t_in"] for h, x in seen.get(t["day"], ())), wild=bool(wild.get(t["day"], False)), trend=bool(up.get(t["day"], True)) == (t["side"] > 0))); seen.setdefault(t["day"], []).append((t["t_in"], t["side"]))      # 12-29 fix: only trades entered on an EARLIER bar count; same-bar trades came in the order they closed, which let this fact see the future
        o[b] = pd.DataFrame(L)
    px = c.reindex(days).ffill(); pickle.dump(dict(days=days, tr=o, close=px, range=rg.reindex(days)), open(os.path.join(P, f"live_{which}.pkl"), "wb"))
    for b, d in o.items(): print(which, b, len(d), "trades,", len(days), "days, $ a month at 1 micro", round(d.usd.sum() / len(days) * 21), "| by stretch", {k: round(d[(d.day >= a) & (d.day <= z)].usd.sum() / sum(a <= y <= z for y in days) * 21) for k, a, z in (("2021-25", "2021-12-01", "2025-12-31"), ("2025-26", "2025-01-01", "2026-12-31"), ("2026", "2026-01-01", "2026-12-31")) if any(a <= y <= z for y in days)}, "| stop distance $ at 1 micro, middle", d.groupby("rule").risk.median().round().to_dict(), "R", d.assign(r=d.usd / d.risk).groupby("rule").r.mean().round(2).to_dict())


if __name__ == "__main__" and sys.argv[2] == "trades": trades(sys.argv[3])


FACTS, START, RISK = ("agree", "wild", "trend"), (5000, 10000, 25000, 50000), (.005, .01, .02, .03)


def weights(d):
    """learned on 2016-21 only"""
    r = d.usd / d.risk; W = {k: float(np.clip(r[d.rule == k].mean() / r.mean(), .5, 1.5)) for k in sorted(d.rule.unique())}; F = {}; note = {}
    for f in FACTS:
        a, b = r[d[f]], r[~d[f]]; se = float(np.sqrt(a.var() / len(a) + b.var() / len(b))) if min(len(a), len(b)) > 10 else 9e9; diff = float(a.mean() - b.mean()); F[f] = (1.25, .75) if diff > se else (.75, 1.25) if diff < -se else (1., 1.); note[f] = (len(a), round(float(a.mean()), 3), len(b), round(float(b.mean()), 3), round(se, 3) if se < 9 else None)
    w = lambda z: np.clip(z.rule.map(W).to_numpy() * np.prod([np.where(z[f], *F[f]) for f in FACTS], axis=0), .25, 2.); k = 1 / w(d).mean(); return (lambda z: w(z) * k), dict(rule=W, facts=F, seen=note, scale=round(float(k), 3))


def rows(d, days, w):
    """day x slot arrays: $ a micro, $ at risk a micro, weight"""
    ix = {x: i for i, x in enumerate(days)}; n = d.groupby("day").cumcount().to_numpy(); M = int(n.max()) + 1; A = np.zeros((len(days), M)); B = np.full((len(days), M), np.inf); C = np.zeros((len(days), M)); i = d.day.map(ix).to_numpy(); A[i, n] = d.usd; B[i, n] = d.risk; C[i, n] = w; return A, B, C


def run(X, ix, start, risk):
    """ix = paths x days; the balance of that morning sets the size of every trade of the day"""
    A, B, C = X; b = np.full(ix.shape[0], float(start)); top = b.copy(); dd = np.zeros(len(b)); ddd = np.zeros(len(b)); took = n = 0
    for t in range(ix.shape[1]):
        a, r, w = A[ix[:, t]], B[ix[:, t]], C[ix[:, t]]; k = np.minimum(np.floor(np.maximum(b, 0)[:, None] * risk * w / r), np.floor(np.maximum(b, 0) / 1000)[:, None]); b = b + (k * a).sum(1); top = np.maximum(top, b); dd = np.maximum(dd, 1 - b / top); ddd = np.maximum(ddd, top - b); took += (k > 0).sum(); n += np.isfinite(r).sum()
    return b, dd, ddd, took / max(1, n)


def cut(d, e): return d if e == 1 else d.assign(usd=d.usd - (1 - e) * d.usd.sum() / d.risk.sum() * d.risk)


def read():
    O, N = (pickle.load(open(os.path.join(P, f"live_{k}.pkl"), "rb")) for k in ("old", "new")); out = {}; rng = np.random.default_rng(29); pools = {"2016-21": (O, "2016", "2022"), "2021-25": (N, "2021", "2026"), "2025-26": (N, "2025", "2027"), "2026": (N, "2026", "2027")}
    for b in ("BOOK_C", "BOOK_B"):
        f, note = weights(O["tr"][b]); out[b] = dict(weights=note); print("\n==", b, json.dumps(note))
        for p, (S, a, z) in pools.items():                                   # graded against flat, the days in their true order, balance kept at $25,000 (no compounding), fractions of a micro allowed: only the grading differs
            days = [x for x in S["days"] if a <= x < z]; d = S["tr"][b]; d = d[d.day.isin(set(days))]; r = (d.usd / d.risk).to_numpy(); w = f(d); g = []
            for q in (np.ones(len(d)), w): y = 250 * q * r; e = np.r_[0, y.cumsum()]; dr = float((np.maximum.accumulate(e) - e).max()); g += [dict(month=round(y.sum() / len(days) * 21), drop=round(dr), per_drop=round(y.sum() / dr, 2), avg_risk=round(float(q.mean()), 2))]
            out[b]["grade " + p] = g; print("  grade", p, "flat", g[0], "| graded", g[1])
        better = all(out[b]["grade " + p][1]["per_drop"] > out[b]["grade " + p][0]["per_drop"] for p in ("2021-25", "2026")); out[b]["graded_better"] = better; print("  graded risk worth it:", better)
        for p, (S, a, z) in list(pools.items())[:3]:
            days = [x for x in S["days"] if a <= x < z]; d = S["tr"][b]; d = d[d.day.isin(set(days))]; s0 = rng.integers(0, len(days) - 4, (4000, 51)); ix = (s0[:, :, None] + np.arange(5)).reshape(4000, -1)[:, :252]
            for e in (1., .5, 0.):
                X = rows(cut(d, e), days, np.ones(len(d)))
                for st in START:
                    for rk in RISK:
                        if e == 0 and (st, rk) != (25000, .01): continue
                        v, dd, ddd, took = run(X, ix, st, rk); y = v - st; out[b][f"{p}|{e}|{st}|{rk}"] = dict(month=round(y.mean() / 12), middle=round(float(np.median(y)) / 12), bad10=round(float(np.quantile(y, .1)) / 12), good10=round(float(np.quantile(y, .9)) / 12), losing=round(100 * float((y < 0).mean())), down30=round(100 * float((dd > .3).mean())), drop_mid=round(100 * float(np.median(dd))), took=round(100 * took))
        print("  edge full | half, average $ a month (chance of a 30% drop), trades it can afford")
        for p in list(pools)[:3]:
            for st in START: print("   ", p, f"${st:,}", " ; ".join(f"{rk:.1%}: {out[b][f'{p}|1.0|{st}|{rk}']['month']:+} ({out[b][f'{p}|1.0|{st}|{rk}']['down30']}%) | {out[b][f'{p}|0.5|{st}|{rk}']['month']:+} ({out[b][f'{p}|0.5|{st}|{rk}']['down30']}%), {out[b][f'{p}|1.0|{st}|{rk}']['took']}%" for rk in RISK))
            q = out[b][f"{p}|1.0|25000|0.01"]; print("      $25,000 at 1%:", q, "| no edge", out[b][f"{p}|0.0|25000|0.01"]["month"])
    for p, (S, a, z) in pools.items():
        c = S["close"][[x for x in S["days"] if a <= x < z]].to_numpy(); own = 0.
        if S is O:                                                           # back-adjusted by the gaps: take them out with the daily change over the real price level of the raw file
            own = None
        yr = len(c) / 252; out["fund " + p] = None if own is None else round((c[-1] / c[0]) ** (1 / yr) * 100 - 100, 1); print("Nasdaq future, % a year", p, out["fund " + p])
    json.dump(out, open(os.path.join(P, "live.json"), "w"), indent=1, default=float)


if __name__ == "__main__" and sys.argv[2] == "read": read()


def graded():
    """Book B passed the check: the yearly paths again with its graded risk; and the plain fund at real price levels"""
    import clean
    O, N = (pickle.load(open(os.path.join(P, f"live_{k}.pkl"), "rb")) for k in ("old", "new")); out = {}; f, _ = weights(O["tr"]["BOOK_B"])
    for p, (S, a, z) in {"2016-21": (O, "2016", "2022"), "2021-25": (N, "2021", "2026"), "2025-26": (N, "2025", "2027")}.items():
        rng = np.random.default_rng(29); days = [x for x in S["days"] if a <= x < z]; d = S["tr"]["BOOK_B"]; d = d[d.day.isin(set(days))]; s0 = rng.integers(0, len(days) - 4, (4000, 51)); ix = (s0[:, :, None] + np.arange(5)).reshape(4000, -1)[:, :252]
        for nm, w in (("flat", np.ones(len(d))), ("graded", f(d))):
            for st, rk in ((10000, .01), (25000, .005), (25000, .01), (50000, .005), (50000, .01)):
                o = {}
                for e in (1., .5): v, dd, _, took = run(rows(cut(d, e), days, w), ix, st, rk); y = v - st; o[e] = (round(y.mean() / 12), round(float(np.median(y)) / 12), round(float(np.quantile(y, .1)) / 12), round(100 * float((y < 0).mean())), round(100 * float((dd > .3).mean())))
                out[f"{p}|{nm}|{st}|{rk}"] = o; print(p, nm, f"${st:,} {rk:.1%}", "average, middle, bad 1 in 10, losing years %, 30% drop %:", o[1.], "| half", o[.5])
        root = os.path.join(OUT, "root" if S is O else "own_root"); x = clean.unadjust(f"{root}/data/NQ_5m.csv", f"{root}/data/NQ_rolls.json"); e = pd.to_datetime(x.time, unit="s", utc=True).dt.tz_convert("America/New_York"); q = (e.dt.hour * 60 + e.dt.minute).between(570, 959); c = x[q].groupby(e[q].dt.strftime("%Y-%m-%d")).close.last().reindex(days).ffill(); yr = len(c) / 252; g = (c.iloc[-1] / c.iloc[0]) ** (1 / yr) - 1; out["fund " + p] = g; print("  plain Nasdaq,", p, f"{g:.1%} a year = ${25000 * g / 12:,.0f} a month on $25,000, worst drop {(1 - c / c.cummax()).max():.0%}")
    json.dump(out, open(os.path.join(P, "live_graded.json"), "w"), indent=1, default=str)


if __name__ == "__main__" and sys.argv[2] == "graded": graded()


def years():
    """the real order of days, every year started fresh with $25,000 (owner 12-29: "just want to know the data")"""
    import clean
    O, N = (pickle.load(open(os.path.join(P, f"live_{k}.pkl"), "rb")) for k in ("old", "new")); f, _ = weights(O["tr"]["BOOK_B"]); out = []
    for S, root in ((O, "root"), (N, "own_root")):
        r = os.path.join(OUT, root); x = clean.unadjust(f"{r}/data/NQ_5m.csv", f"{r}/data/NQ_rolls.json"); e = pd.to_datetime(x.time, unit="s", utc=True).dt.tz_convert("America/New_York"); q = (e.dt.hour * 60 + e.dt.minute).between(570, 959); c = x[q].groupby(e[q].dt.strftime("%Y-%m-%d")).close.last().reindex(S["days"]).ffill()
        for y in sorted({d[:4] for d in S["days"]}):
            days = [d for d in S["days"] if d[:4] == y]; o = dict(year=y, first=days[0], last=days[-1], days=len(days), fund=round(25000 * (c[days[-1]] / c[days[0]] - 1)), fund_drop=round(100 * float((1 - c[days] / c[days].cummax()).max())))
            for b, g, rk in (("BOOK_B", f, .01), ("BOOK_C", None, .02)):
                d = S["tr"][b]; d = d[d.day.isin(set(days))]; w = g(d) if g else np.ones(len(d)); X = rows(d, days, w); v, dd, ddd, took = run(X, np.arange(len(days))[None], 25000, rk); o[b] = dict(made=round(float(v[0]) - 25000), drop=round(float(ddd[0])), drop_pct=round(100 * float(dd[0])), trades=len(d), took=round(100 * took), win=round(100 * float((d.usd > 0).mean())), week=round(len(d) / len(days) * 5, 1))
            out.append(o); print(o["first"], o["last"], o["days"], "| B", o["BOOK_B"], "| C", o["BOOK_C"], "| fund", o["fund"], f"{o['fund_drop']}%")
    json.dump(out, open(os.path.join(P, "live_years.json"), "w"), indent=1, default=float)


if __name__ == "__main__" and sys.argv[2] == "years": years()
