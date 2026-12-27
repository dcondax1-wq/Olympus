"""How far NQ and ES really moved from this clock time to that settle time, by calm / normal / wild (the model's own width that morning, known then).
Plain counts, no Kalshi price. Writes odds_table.json for any page or lane.    python research/kalshi26/k-index/odds_table.py"""
import json, math, os
import numpy as np
import model as M
CLK = [(c - m, c) for c in range(120, 193, 12) for m in (11, 6, 2)] + [(192 - 12 * h, 192) for h in (6, 5, 4, 3, 2, 1)]
hm = lambda s: f"{s // 12:02d}:{s % 12 * 5:02d}"
UP = [.1, .2, .3, .5, .75, 1, 1.5, 2, 3]


def table(sym):
    days, P, off = M.grid(sym); out = []
    for s, c in dict.fromkeys(CLK):
        X, _, mv = M.feats(sym, s, c); b, a, _ = M.fit(sym, s, c); sd = np.exp(.5 * (a + X[:, 1:] @ b)); ok = np.isfinite(sd) & np.isfinite(mv); q = np.quantile(sd[ok], [1 / 3, 2 / 3]); r = 100 * (np.exp(mv) - 1)
        rows = {}
        for name, m in (("all", ok), ("calm", ok & (sd <= q[0])), ("normal", ok & (sd > q[0]) & (sd <= q[1])), ("wild", ok & (sd > q[1]))):
            v = r[m]; rows[name] = dict(n=int(m.sum()), days_first=days[int(np.flatnonzero(m)[0])], days_last=days[int(np.flatnonzero(m)[-1])], quantiles_pct={str(k): round(float(np.percentile(v, k)), 3) for k in (5, 10, 25, 50, 75, 90, 95)},
                                        chance_moves_more_than_pct={str(u): round(float((np.abs(v) > u).mean()), 3) for u in UP}, up_share=round(float((v > 0).mean()), 3))
        out.append(dict(seen_at=hm(s), settles_at=hm(c), minutes=(c - s) * 5, width_cut_pct=[round(100 * float(x), 3) for x in q], by=rows))
    return out


if __name__ == "__main__":
    j = dict(what="move of the front future from the first clock time to the second, New York time, percent; calm / normal / wild = thirds of the width the model gave with what was known then",
             source="data/NQ_5m.csv (Oct 2021 on), data/ES_5m.csv (Apr 2025 on), VXN / VIX closes of the day before", NQ=table("NQ"), ES=table("ES"))
    json.dump(j, open(os.path.join(M.HERE, "odds_table.json"), "w"), separators=(",", ":"))
    for sym in ("NQ", "ES"):
        for r in j[sym]:
            if r["settles_at"] in ("16:00", "10:00"): print(sym, r["seen_at"], r["settles_at"], {k: (v["n"], v["quantiles_pct"]["10"], v["quantiles_pct"]["90"], v["chance_moves_more_than_pct"]["0.5"]) for k, v in r["by"].items()})


def small():
    """the same moves as one tiny file for the watcher: width = share of the day-before fear index, shape = 41 points of the standardised move. All years, both signs kept"""
    q = [.5, 1] + [2.5 * i for i in range(1, 40)] + [99, 99.5]; out = {}
    for sym in ("NQ", "ES"):
        days, _, _ = M.grid(sym); f = np.array([M.fear_before(sym, d) for d in days]) / 100 / math.sqrt(252); o = {}
        for c in range(120, 193, 12):
            for s in sorted({c - m for m in (11, 9, 6, 4, 2)} | {c - 12 * h for h in range(1, 7) if c == 192}):
                mv = M.feats(sym, s, c)[2] / f; mv = mv[np.isfinite(mv)]; k = float(np.std(mv)); o[f"{s}-{c}"] = [round(k, 4), len(mv), [round(float(x), 3) for x in np.percentile(mv / k, q)]]
        out[sym] = o
    json.dump(dict(version="1", points=q, moves=out, through=days[-1]), open(os.path.join(M.REPO, "kalshilab", "models", "index_moves.json"), "w"), separators=(",", ":"))


if __name__ == "__main__": small()
