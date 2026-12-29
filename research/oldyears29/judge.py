"""The family mark for library.py's trades (LIBRARY.md): one bar for all rules together.

    python -X utf8 judge.py pick OWN            # freezes candidates.json from our own years (Oct 2021 - Dec 22 2026)
    python -X utf8 judge.py read OLD [--show]   # judges the frozen candidates on the old years, once; a second run only shows it again"""
import json, os, sys
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); CAND = os.path.join(HERE, "candidates.json"); T, PV, FEE, DRAWS, BLOCK, SEED = .25, 2.0, 1.90, 10000, 5, 1229
ALL = "ALL TOGETHER"  # one micro of every candidate at once, judged as one more rule in the same family
OWN = [("2021-25", "2021-10-18", "2025-12-31"), ("2026", "2026-01-01", "2026-12-22")]; OLD = [("2016-17", "2016-06-01", "2017-12-31"), ("2018-21", "2018-01-01", "2021-10-15")]


def load(d):
    """$ on 1 micro in today's size: the move is blown up to a 266-point day, then 4 ticks in, 2 on a stop, 1 on a timed exit, 0 on a target and $1.90 come off, per piece held (the sealed exam's costs)"""
    t, s = pd.read_pickle(f"{d}/trades.pkl"), pd.read_pickle(f"{d}/days.pkl"); s = s[s.full & s.scale.notna()]; t = t.merge(s[["day", "scale"]], on="day"); out = np.where(t.stop == 1, 2, np.where(t.target == 1, 0, 1)); g = t.gross / t.scale
    c = (4 + out) * T * t.pieces * PV + FEE * t.pieces; t["usd"] = g * PV - c; t["edge"], t["flip"] = (g - t.drift) * PV - c, (t.drift - g) * PV - c; return t, s.day.tolist()          # edge = usd beyond the ordinary drift of those hours


def net(t, a, z): x = t[(t.day >= a) & (t.day <= z)]; return x.groupby("rule").usd.agg(["sum", "size"])


def pick(d):
    t, days = load(d); same = (t.assign(s=t.day == t.out_day).groupby("rule").s.mean()); R = {}
    for r in sorted(t.rule.unique()): R[r] = dict(one_day=round(float(same[r]), 3), **{n: [round(float(q["sum"])), int(q["size"])] for n, a, z in OWN for q in [net(t[t.rule == r], a, z).iloc[0] if len(t[(t.rule == r) & (t.day >= a) & (t.day <= z)]) else dict(sum=0, size=0)]})
    c = [r for r, v in R.items() if v["one_day"] >= .95 and v["2021-25"][0] > 0 and v["2026"][0] > 0 and v["2021-25"][1] + v["2026"][1] >= 60]; json.dump(dict(rule="flat the same session, money made in 2021-25 and in 2026 at real fills, at least 60 trades", tested=len(R), candidates=c, all=R), open(CAND, "w"), indent=1)
    print(len(R), "rules,", sum(v["one_day"] >= .95 for v in R.values()), "flat the same day,", len(c), "candidates"); [print("  ", r, R[r]) for r in c]


def daily(t, rules, days, col="edge"):
    i = {d: k for k, d in enumerate(days)}; M = np.zeros((len(days), len(rules))); j = {r: k for k, r in enumerate(rules)}; x = t[t.rule.isin(j) & t.day.isin(i)]; np.add.at(M, (x.day.map(i).to_numpy(), x.rule.map(j).to_numpy()), x[col].to_numpy()); return M


def family(M):
    """how often a set of rules without any edge, same days and same swings together, has a best rule as good as this one (5-day blocks, studentised, highest of all rules)"""
    n = len(M) // BLOCK; X = M[:n * BLOCK].reshape(n, BLOCK, -1).mean(1); sd = X.std(0); sd[sd == 0] = np.inf; obs = X.mean(0) / (sd / n ** .5); C = X - X.mean(0); g = np.random.default_rng(SEED); top, one = np.empty(DRAWS), np.zeros(M.shape[1])
    for k in range(DRAWS): d = C[g.integers(0, n, n)]; s = d.std(0); s[s == 0] = np.inf; q = d.mean(0) / (s / n ** .5); top[k] = q.max(); one += q >= obs
    return obs, (1 + one) / (DRAWS + 1), np.array([(1 + (top >= o).sum()) / (DRAWS + 1) for o in obs])


def side(x):
    g = np.random.default_rng(SEED); a, b = x.edge.to_numpy(), x.flip.to_numpy(); q = np.zeros(DRAWS)
    for k in range(0, DRAWS, 500): c = g.random((500, len(a))) < .5; q[k:k + 500] = np.where(c, a, b).sum(1)
    return (1 + (q >= a.sum()).sum()) / (DRAWS + 1)


def judge(t, days, rules):
    a, z = OLD[0][1], OLD[-1][2]; days = [d for d in days if a <= d <= z]; t = t[t.day.isin(set(days))]; rules = [r for r in rules if (t.rule == r).any()]; t = pd.concat([t, t[t.rule.isin(rules)].assign(rule=ALL)], ignore_index=True); rules = rules + [ALL]; obs, p1, pf = family(daily(t, rules, days)); M = daily(t, rules, days, "usd"); out = {}; D = np.array(days)
    for k, r in enumerate(rules):
        x = t[t.rule == r]; sp = {n: round(float(M[(D >= u) & (D <= v), k].sum() / ((D >= u) & (D <= v)).sum() * 21), 1) for n, u, v in OLD}; e = np.r_[0, np.cumsum(x.sort_values("entry_t").usd)]; w = x.usd; ps = side(x); ok = bool(pf[k] < .05 and min(sp.values()) > 0 and ps < .05)
        out[r] = dict(trades=len(x), week=round(len(x) / len(days) * 5, 1), month=round(float(M[:, k].mean() * 21), 1), drift=round(float((x.usd - x.edge).sum() / len(days) * 21), 1), spans=sp, pf=round(float(w[w > 0].sum() / max(1e-9, -w[w < 0].sum())), 2), drop=round(float((np.maximum.accumulate(e) - e).max())), luck_alone=round(float(p1[k]), 4), luck_family=round(float(pf[k]), 4), luck_side=round(float(ps), 4), verdict="PASS" if ok else "FAIL" if M[:, k].sum() <= 0 or max(sp.values()) <= 0 else "NOT PROVEN")
    return out, len(days)


def without(t, days):
    """amendment 2 of PREREG.md: the same judging without the Fridays and Mondays the file held the next contract"""
    import contracts; off = contracts.change_days(); o, _ = judge(t, [x for x in days if x not in off], json.load(open(CAND))["candidates"]); return {r: dict(month=v["month"], spans=v["spans"], luck_family=v["luck_family"], verdict=v["verdict"]) for r, v in o.items()}


def table(J):
    L = [f"{J['days']} days, {len(J['rules'])} candidates", "| rule | trades/wk | $ a month | of it market drift | " + " | ".join(n for n, *_ in OLD) + " | PF | worst drop | luck, whole family | luck, side | verdict |", "|" + "---|" * 11]; return "\n".join(L + [f"| {r} | {v['week']} | {v['month']:+,.0f} | {v['drift']:+,.0f} | " + " | ".join(f"{q:+,.0f}" for q in v["spans"].values()) + f" | {v['pf']} | ${v['drop']:,} | {v['luck_family']} | {v['luck_side']} | {v['verdict']} |" for r, v in sorted(J["rules"].items(), key=lambda q: q[1]["luck_family"])])


if __name__ == "__main__":
    if sys.argv[1] == "pick": pick(sys.argv[2])
    else:
        d = os.path.abspath(sys.argv[2]); keep = os.path.join(d, "LIBRARY.json")
        if os.path.exists(keep): J = json.load(open(keep)); print("Already read; showing it again.")
        else: t, days = load(d); o, n = judge(t, days, json.load(open(CAND))["candidates"]); J = dict(days=n, rules=o, without_change_days=without(t, days)); json.dump(J, open(keep, "w"), indent=1)
        print(table(J)); print("\nWithout the days the file held the next contract (a pass must stand here too):", J.get("without_change_days"))
