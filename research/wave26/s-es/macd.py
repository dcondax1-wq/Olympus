"""Lane s-es, part T: MACD family on candles that start h minutes later. python -X utf8 research/wave26/s-es/macd.py <h> <folder>; then: macd.py sum <folder>"""
import itertools, json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen
PER = {"2021-10..2025-04": ("2021-10-18", "2025-04-13"), "2025 Apr 14-Dec": ("2025-04-14", "2025-12-31"), "2026 Jan-Jun": ("2026-01-05", "2026-06-30"), "2026 Jul-Dec 23": ("2026-07-01", "2026-12-23")}
LIVE = str((5, "line", "all", "vix", None, True, .5, "lon_ny"))


def run(h, S):
    from engine import lit
    from engine.data import load
    from tools import second_md as SM
    p = f"{S}/macd{h}.csv"; gen.altered(h).to_csv(p, index=False); real = pd.read_csv
    pd.read_csv = lambda f, *a, **k: real(p if str(f).replace(os.sep, "/").endswith("data/NQ_5m.csv") else f, *a, **k)
    X = SM.Ctx(lit.Market(bars=load("NQ", "5m")), "none"); pd.read_csv = real; dates = np.array(X.dates); out = {}
    for tf, osc, lv in itertools.product((5, 15), ("line", "hist"), ("pd", "sess", "all", "eq")):
        C = SM.md_cands(X, tf=tf, osc=osc, lv=lv)
        for tg, be, tc in itertools.product(("vix", 2., 3.), (None, 1.25), (True, False)):
            O = [SM.sim_x(X, z, dict(ent="mkt", tgt=tg, be=be, tc=tc)) for z in C]
            for dp, kz in itertools.product((0., .25, .5), ("all", "lon_ny", "ny", "lon")):
                T = SM.greedy(X, C, O, kz, 1, SM.md_filter(dict(depth=dp, reg="none"))); d = np.array([dates[X.Xday[r["x0"]]] for _, r in T]).astype(str); r = np.array([SM.r_of(r) for _, r in T])
                out[str((tf, osc, lv, tg, be, tc, dp, kz))] = [[int(((d >= a) & (d <= z)).sum()), float(r[(d >= a) & (d <= z)].sum())] if len(T) else [0, 0.] for a, z in PER.values()]
    json.dump(out, open(f"{S}/macd{h}.json", "w")); print(h, len(out), "live rule", out[LIVE])


def total(S):
    D = [json.load(open(f"{S}/macd{h}.json")) for h in range(5)]; K = sorted(D[0]); X = np.array([[d[k] for k in K] for d in D], float); m = lambda j, i, p: float(X[j, i, p, 1].sum() / X[j, i, p, 0].sum()); R = {"rules": len(K)}; L = K.index(LIVE)
    for h in range(5):
        ok = np.flatnonzero(X[h, :, 2, 0] >= 15); top = ok[np.argsort(-X[h, ok, 2, 1])[:max(5, len(ok) // 100)]]; oth = [j for j in range(5) if j != h]; a = m(h, top, 2); b = float(np.mean([m(j, top, 2) for j in oth]))
        R[f"tuned on +{h}"] = dict(rules=len(top), r_where_tuned=round(a, 3), r_on_other_four=round(b, 3), kept=round(b / a, 2), later_same=round(m(h, top, 3), 3), later_other=round(float(np.mean([m(j, top, 3) for j in oth])), 3),
                                   average_rule=[round(m(h, slice(None), 2), 3), round(m(h, slice(None), 3), 3)], live_rank_jan_jun=round(100 * float((X[h, ok, 2, 1] < X[h, L, 2, 1]).mean())))
    R["average rule, normal candles"] = {p: dict(avg_net_r=round(m(0, slice(None), i), 3), rules_positive_pct=round(100 * float((X[0, :, i, 1] > 0).mean()))) for i, p in enumerate(PER)}
    json.dump(R, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "macd.json"), "w"), indent=1); [print(k, v) for k, v in R.items()]


total(sys.argv[2]) if sys.argv[1] == "sum" else run(sys.argv[1], sys.argv[2])
