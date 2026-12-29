"""stages A, B, C on NQ 5m (151 versions): python -X utf8 grid.py  (about 1 minute on 4 cores) -> grid.json + cache of trades"""
import json, os, pickle, sys, itertools
from multiprocessing import Pool
import numpy as np
import liq as E
CACHE = os.environ.get("LIQ_CACHE", os.path.join(E.HERE, "_cache")); os.makedirs(CACHE, exist_ok=True)
POOLS = ["ALL", "PD", "AS", "LO", "ON", "EQ"]; TG = ["1.5R", "2R", "OPP", "EOD"]
WIN = {"02-05": (480, 660), "0830-11": (870, 1020), "0930-15": (930, 1260)}
HEAD_A, HEAD_C, BASE_C = "A|ALL|M|2R|2|day", "C|UN|00-0830|12|2R", "C|AS20|02-05|11|2R"
B1 = lambda m, j, s, k: (m.pc[k] - m.ma20[k]) * s > 0
B2 = lambda m, j, s, k: (m.mid[k] - m.c[j]) * s > 0 if m.e[j] >= 360 else False


def job(a, m=None, cost=E.MID, late=0):
    m = m or M; kind = a[0]
    if kind == "A":
        _, p, en, w = a; S = E.signals(m, p, en, *(WIN[w] if w != "day" else ()))
        return {f"A|{p}|{en}|{t}|{n}|{w}": E.run(m, S, t, n, cost, late) for t in (TG if w == "day" else ["2R"]) for n in ((1, 2) if w == "day" else (2,))}
    if kind == "B":
        S, F = E.signals(m), E.follow(m)
        return {"B1 with the daily trend": E.run(m, S, "2R", 2, cost, late, B1), "B2 midnight-open side": E.run(m, S, "2R", 2, cost, late, B2),
                "B3 go with the break, 2R": E.run(m, F, "2R", 2, cost, late), "B4 go with the break, to 15:55": E.run(m, F, "EOD", 2, cost, late)}
    _, r, n, d = a; S = E.po3(m, r, (480, 660) if n == "02-05" else (360, 870), 1020 if d == "11" else 1080)
    return {f"C|{r}|{n}|{d}|{t}": E.run(m, S, t, 1, cost, late) for t in ("2R", "OPP", "EOD")}


JOBS = [("A", p, e, "day") for p in POOLS for e in "MR"] + [("A", "ALL", "M", w) for w in WIN] + [("B",)] + \
       [("C", r, n, d) for r in ("AS20", "AS18", "PD", "UN") for n in ("02-05", "00-0830") for d in ("11", "12")]
JUDGED = {HEAD_A: ("A", "ALL", "M", "day"), "B1 with the daily trend": ("B",), "B2 midnight-open side": ("B",), "B3 go with the break, 2R": ("B",),
          "B4 go with the break, to 15:55": ("B",), BASE_C: ("C", "AS20", "02-05", "11"), HEAD_C: ("C", "UN", "00-0830", "12")}
if __name__ == "__main__":
    M = E.Mkt("NQ")
    with Pool(4) as p: R = p.map(job, JOBS, chunksize=1)
    R = {k: v for r in R for k, v in r.items()}; print(len(R), "versions", M.days[M.first], M.days[-1])
    pickle.dump(dict(W=R, days=M.days, first=M.first), open(f"{CACHE}/grid.pkl", "wb"))
    G = {k: E.table(M, W) for k, W in R.items()}; json.dump(G, open(os.path.join(E.HERE, "grid.json"), "w"), indent=0)
    f = lambda t: f"{t['n']:5d}t {t['wk']:4.1f}/wk {t['win']:3d}% PF {t['pf']:.2f} {t['net']:+7,d}$ {t['mo']:+5d}/mo dd {t['dd']:7,d}"
    for k in JUDGED:
        print("\n##", k)
        for s in ("2021", "2022", "2023", "2024", "2025", "2021-25", "2026 Jan-Jun", "2026 Jul-Dec"): print(f"  {s:13s}", f(G[k][s]), "losing months", G[k][s]["lose_mo"])
    print("\n== every version: $ a month 2021-25 / 2026 H1 / H2, trades a week")
    for k in sorted(G): print(f"{k:34s}", *(f"{G[k][s]['mo']:+5d}" if s in G[k] else "  n/a" for s in ("2021-25", "2026 Jan-Jun", "2026 Jul-Dec")), f"{G[k]['2021-25']['wk']:5.1f} PF {G[k]['2021-25']['pf']}")
    for fam in "ABC":
        V = [k for k in G if k[0] == fam]; pos = lambda s: sum(G[k].get(s, {'net': 0})['net'] > 0 for k in V)
        print(fam, len(V), "versions; making money 2021-25:", pos("2021-25"), "2026:", pos("2026"), "both:", sum(G[k]["2021-25"]["net"] > 0 and G[k]["2026"]["net"] > 0 for k in V),
              "median $/mo", np.median([G[k]["2021-25"]["mo"] for k in V]), np.median([G[k]["2026"]["mo"] for k in V]))
