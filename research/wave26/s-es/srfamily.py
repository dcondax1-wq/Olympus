"""Lane s-es, part R: the average S/R rule (no picking) by period. python -X utf8 research/wave26/s-es/srfamily.py <NQ|ES> <all_or|all> <0|1 inducement> <folder>; then: srfamily.py sum <folder>"""
import glob, itertools, json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen
from tools import retail_standalone as RS, second_sr as SR
PER = {"2021-22": ("2021-10-18", "2022-12-31"), "2023": ("2023-01-01", "2023-12-31"), "2024": ("2024-01-01", "2024-12-31"), "2025 to Apr 13": ("2025-01-01", "2025-04-13"), "2021-10..2025-04": ("2021-10-18", "2025-04-13"),
       "2025 Apr 14-Dec": ("2025-04-14", "2025-12-31"), "2026 Jan-Jun": ("2026-01-01", "2026-06-30"), "2026 Jul-Dec 23": ("2026-07-01", "2026-12-23")}


def run(sym, lv, idm, S):
    k, pv = (1., 2.) if sym == "NQ" else (.28, 5.); SR.PV = pv; RS.load_frame(pd.read_csv(f"{gen.ROOT}/data/{sym}_5m.csv"))
    if sym == "ES":
        a = np.zeros(len(RS.D["t"]))
        for r in json.load(open(f"{gen.ROOT}/data/ES_rolls.json"))["rolls"]: a[RS.D["t"] < r["switch_t"]] += r["gap"]
        RS.D["adj"] = a
    SR.outcomes.__defaults__ = (120. * k, 6. * k, 1.5); SR.D.clear(); SR._OC.clear(); d = SR.data(); days = np.array(d["days"]).astype(str); out = []
    cfg = json.load(open(f"{gen.ROOT}/second_model.json", encoding="utf-8"))["strategies"]["sr_nyreclaim"]["key"]
    for dp, W, ds in itertools.product((0., .25), (2, 3, 4, 6), (.3, .5, .7)):
        SR._OC.clear(); oc = SR.oc_of({**cfg, "lv": lv, "depth": dp, "W": W, "disp": ds, "idm": bool(idm)}, d)
        for tg, be, tc in itertools.product((2., 3., "vix"), (None, 1.25), (True, False)):
            T = SR.select(d, oc, (tg, 8. if tg == "vix" else None, be, tc), "ny12", 1, 80. * k); dy = np.array([days[x["s"]] for x, _ in T]); r = np.array([SR.r_of(x, y) for x, y in T])
            out.append({p: [int(((dy >= a) & (dy <= z)).sum()), float(r[(dy >= a) & (dy <= z)].sum())] for p, (a, z) in PER.items()} if len(T) else {p: [0, 0.] for p in PER})
    json.dump(out, open(f"{S}/fam_{sym}_{lv}_{idm}.json", "w")); print(sym, lv, idm, len(out))


if sys.argv[1] == "sum":
    R = {}
    for sym in ("NQ", "ES"):
        L = sum((json.load(open(f)) for f in sorted(glob.glob(f"{sys.argv[2]}/fam_{sym}_*.json"))), []); R[sym] = {"rules": len(L)}
        for p in PER:
            n = np.array([x[p][0] for x in L]); s = np.array([x[p][1] for x in L])
            if n.sum(): R[sym][p] = dict(avg_net_r=round(float(s.sum() / n.sum()), 3), trades_a_rule=round(float(n.mean())), rules_positive_pct=round(100 * float((s > 0).mean())))
    json.dump(R, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "srfamily.json"), "w"), indent=1); [print(s, p, v) for s, o in R.items() for p, v in o.items()]
else: run(sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4])
