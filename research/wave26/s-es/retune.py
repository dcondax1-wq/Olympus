"""Lane s-es, part N: tune EMA and S/R again on NQ candles that start h minutes later. python -X utf8 research/wave26/s-es/retune.py <h> <folder>"""
import itertools, json, os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen
from tools import retail_standalone as RS, second_ema as SE, second_sr as SR
H1, LATE = ("2026-01-05", "2026-06-30"), ("2026-07-01", "2026-12-23")


def stat(day, r):
    o = []
    for a, z in (H1, LATE): x = r[(day >= a) & (day <= z)]; o += [len(x), float(x.sum()), float(x.mean()) if len(x) else 0.]
    return o
RAW = {}
def summary(rows, live):
    """rows: [key, n1, sum1, mean1, n2, sum2, mean2]. Rank = share of the grid the live rule beats, 0-100."""
    RAW["SR" if live[0] == "all_or" else "EMA"] = {str(r[0]): r[1:] for r in rows}; ok = [r for r in rows if r[1] >= 15]; s1 = np.array([r[2] for r in ok]); s2 = np.array([r[5] for r in ok]); o = np.argsort(-s1); b = ok[o[0]]; top = [ok[i] for i in o[:max(1, len(ok) // 100)]]
    L = next(r for r in rows if r[0] == live); f = lambda r: dict(jan_jun=[r[1], round(r[2], 1), round(r[3], 2)], jul_dec=[r[4], round(r[5], 1), round(r[6], 2)])
    return dict(rules=len(ok), best=dict(rule=str(b[0]), **f(b)), top1pct_mean_r=[round(float(np.mean([r[3] for r in top])), 2), round(float(np.mean([r[6] for r in top])), 2)], grid_mean_r=[round(float(np.mean([r[3] for r in ok])), 3), round(float(np.mean([r[6] for r in ok if r[4]])), 3)],
                live=f(L), live_rank=[round(100 * float((s1 < L[2]).mean())), round(100 * float((s2 < L[5]).mean()))], rank_corr=round(float(pd.Series(s1).rank().corr(pd.Series(s2).rank())), 2))


def ema():
    d, df = SE.load(), SE.candidates(); df = df[df.day >= H1[0]].reset_index(drop=True); rec = [r for _, r in df.iterrows()]; day = df.day.to_numpy(str); XL, RR = [], []
    for tg, be, tc in itertools.product((2., 3., 4., "vix"), (None, 1.), (None, (3, .3, .5))):
        X = dict(tgt=tg, be=be, beo=1.25, tchk=tc, ride=None); v = [SE.simulate(r, X, d) for r in rec]; XL.append((tg, be, tc)); RR.append(np.array([np.nan if x is None else x[0] for x in v]))
    rows = []
    for c in itertools.product(*SE.ENTRY.values(), ("none", "nomon")):
        E = dict(zip(list(SE.ENTRY) + ["reg"], c)); m = SE.entry_mask(df, E)
        for X, R in zip(XL, RR): i = SE.pick_first(df, m, R, np.isfinite(R)); rows.append([(c, X), *stat(day[i], R[i])])
    return summary(rows, (("lon", "t15_60", "e50", 1, 0., "nomon"), ("vix", 1., None)))


def sr():
    SR.D.clear(); SR._OC.clear(); d = SR.data(); cfg = json.load(open(os.path.join(gen.ROOT, "second_model.json"), encoding="utf-8"))["strategies"]["sr_nyreclaim"]["key"]; rows = []; live = None
    for lv, dp, W, ds, idm in itertools.product(("all_or", "all"), (0., .25), (2, 3, 4, 6), (.3, .5, .7), (True, False)):
        key = {**cfg, "lv": lv, "depth": dp, "W": W, "disp": ds, "idm": idm}; oc = SR.oc_of(key, d)
        for cb in itertools.product((2., 3., "vix"), (None, 8.), (None, 1.25), (True, False)):
            if (cb[0] == "vix") != (cb[1] is not None) or oc and cb not in oc[0]["tab"]: continue
            T = SR.select(d, oc, cb, "ny12", 1, 80.); day = np.array([d["days"][x["s"]] for x, _ in T]).astype(str); k = (lv, dp, W, ds, idm, cb)
            rows.append([k, *stat(day, np.array([SR.r_of(x, r) for x, r in T]))])
    return summary(rows, ("all_or", 0., 4, .3, True, (2., None, None, True)))


if __name__ == "__main__":
    h, S = sys.argv[1:3]; t0 = time.time(); d = gen.altered(h); RS.load_frame(d[d.time >= 1759269600].reset_index(drop=True))      # from 2025-10-01: warm-up only
    R = {"EMA": ema()}; print(h, "EMA", R["EMA"], f"{time.time() - t0:.0f}s", flush=True); R["SR"] = sr(); print(h, "SR", R["SR"], f"{time.time() - t0:.0f}s"); json.dump(R, open(f"{S}/n{h}.json", "w")); json.dump(RAW, open(f"{S}/raw{h}.json", "w"))
