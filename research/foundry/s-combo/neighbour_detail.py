"""Sensitivity detail for neighbour A- (cap 0.20 = O5 + S4-5m + ACDC = the MFFU-fit, intraday part of A). NOT the verdict
(PREREG: verdict = A). Same placebo/DSR code as combo.py. -> results_neighbour.json"""
import json, os, sys
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import combo as C, pick as PK

if __name__ == "__main__":
    mem, _, _ = PK.pick(cap=0.20)
    Am = C.book_of(mem)
    fid = {m["id"]: C.fidelity(m["lane"], m["id"]) for m in mem}
    jobs = [(m["id"], m["lane"], mode, 7 + i, C.NPLAC) for i, m in enumerate(mem) for mode in ("direction", "time")]
    with Pool(3) as p:
        nulls = p.map(C.null_job, jobs)
    act = sum(v["rebuilt_full"] for v in fid.values())
    out = {"ids": [m["id"] for m in mem], "periods": C.ptable(Am)}
    for mode in ("direction", "time"):
        mat = np.array([o for mid, md, o in nulls if md == mode]).sum(axis=0)
        out[f"placebo_{mode}"] = {"actual_rebuilt": round(act), "null_mean": round(float(mat.mean())),
                                  "p": round(float((1 + (mat >= act).sum()) / (len(mat) + 1)), 4), "n": C.NPLAC}
    out["dsr"] = C.H.deflated_sharpe(PK.daily(Am, "2021-10-18", C.H.END), C.N_VARIANTS)
    out["dsr_2026_only"] = C.H.deflated_sharpe(PK.daily(Am, "2026-01-01", C.H.END), C.N_VARIANTS)
    mon = Am.groupby(Am["day"].dt.to_period("M"))["usd"].sum()
    out["month_share_max"] = round(float(mon.max() / Am["usd"].sum()), 3)
    w26 = Am[(Am["day"] >= "2026-01-01") & (Am["day"] <= C.H.END)]["usd"]
    out["pf_2026"] = round(PK.pf(w26), 3)
    out["corr_live"] = C.H.corr_with_current(PK.daily(Am, "2021-10-18", C.H.END))
    out["max_open"] = C.max_open(Am)
    json.dump(out, open(os.path.join(C.HERE, "results_neighbour.json"), "w"), indent=1, default=str)
    print(json.dumps(out, indent=0, default=str))
