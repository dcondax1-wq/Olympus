"""atlas-levels inputs (PREREG.md). Research only, engine and live models READ ONLY.

    python3 -X utf8 research/foundry/atlas-levels/prep.py lit     # LIT trades + LIT armed windows 2021-10-18.. -> $ATL_TMP/lit.json
    python3 -X utf8 research/foundry/atlas-levels/prep.py sr      # every S/R setup the live filters let through -> $ATL_TMP/sr.json
ATL_TMP = a scratch folder outside the repo (nothing here is committed).
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
os.chdir(ROOT)
TMP = os.environ["ATL_TMP"]
SINCE, END = "2021-10-18", "2026-12-22"


def lit():
    """The live LIT replay (s-live-cg1/lit_runs.py 'base'), with tools/atlas_lit_armed.py's window recorder around engine.lit.simulate_x."""
    from engine import lit as L
    from tools import atlas_lit_armed as ARM
    from tools import lit_final as F
    from tools import lit_rev_exit as R
    M = R.cx()["M"]
    ss = [str(d) for d, s, e in M.days if SINCE <= str(d) <= END]
    P = {**L.DEFAULTS, **R.LIVE}
    Mm, C = F.market(P["ref"], P["extra_boxes"])
    W, orig = [], L.simulate_x

    def wrap(M_, B, cand, entry_px, tgt, stop, P_, live=False):
        t = orig(M_, B, cand, entry_px, tgt, stop, P_, live=live)
        end, _ = ARM._walk_end(M_, B, cand, entry_px, tgt, stop, P_)
        W.append([str(cand["day"]), int(cand["dir"]), int(M_.t[cand["entry_i"]]), int(end)])
        return t
    L.simulate_x = wrap
    try:
        T = L.run_x(Mm, C, P, ss, B1=F.bars(M, "1m"), B5=F.bars(M, "5m"))
    finally:
        L.simulate_x = orig
    rows = [[str(t["day"]), int(t["dir"]), int(t["entry_t"]), int(t["exit_t"])] for t in T]
    json.dump({"trades": rows, "armed": [w for w in W if w[3] > w[2]], "sessions": ss}, open(os.path.join(TMP, "lit.json"), "w"))
    base = [t["entry_t"] for t in json.load(open("research/foundry/s-live-cg1/runs/lit_base.json"))["trades"] if t["day"] <= END]
    print("LIT trades", len(rows), "stored", len(base), "same entries", len(set(base) & {r[2] for r in rows}), "armed windows", len(W))


def sr():
    import pandas as pd
    from tools import retail_standalone as RS
    from tools import second_sr as SR
    c = json.load(open("second_model.json", encoding="utf-8"))["strategies"]["sr_nyreclaim"]
    key = dict(c["key"])
    df = pd.read_csv("data/NQ_5m.csv")
    RS.load_frame(df)
    SR.D.clear(); SR._OC.clear()
    d = SR.data() and SR.D
    LV = SR.levels(d, SR.LV_SETS[key["lv"]])
    cb = (key["tg"], key["bk"], key["be"], key["tc"])
    a, z = SR.WINDOWS[key["win"]]
    oc = SR.oc_of(key, d)
    seen, X = {}, []
    for i, x in enumerate(oc):
        r = x["tab"].get(cb)
        if x["risk"] > key["max_stop"] or not (a <= x["mod"] < z) or r is None:
            continue
        L = LV[x["s"]]
        px = next(p for p, nm, fr in L if nm == x["nm"])
        k = (x["s"], x["sig"], x["dir"], round(px, 4))            # same price, same reclaim bar, same side = one level (first name owns it)
        own = seen.setdefault(k, x["nm"])
        pts, off, kind, worst, mfe = r
        kx = x["k0"] + off
        X.append({"k0": int(x["k0"]), "kx": int(kx), "day": str(d["days"][x["s"]]), "entry_t": int(d["t"][x["k0"]]),
                  "exit_t": int(d["t"][kx]) + (0 if kind == "T15" else 300), "dir": int(x["dir"]), "nm": x["nm"], "own": own,
                  "cell": own + ("+" if x["dir"] > 0 else "-"), "risk_pts": round(float(x["risk"]), 4), "pts": round(float(pts), 4),
                  "tgt_pts": round(float(key["tg"] * x["risk"]), 4), "w1": round(float(min(0.0, worst)), 4), "exit_kind": str(kind)})
    X = [x for x in X if SINCE <= x["day"] <= END]
    json.dump(X, open(os.path.join(TMP, "sr.json"), "w"))
    # parity: the live pick (first setup of the day, one at a time) must be the stored live-route S/R trades
    st = [t for t in json.load(open("research/foundry/s-live-cg1/runs/atlas_NQ_1.0.json"))["SR"]]
    T = [t for t in SR.trades_of(SR.run_key(key), "usd500", "nyreclaim") if SINCE <= t["day"] <= END]
    m = {t["entry_t"]: t for t in st}
    bad = [t["day"] for t in T if t["entry_t"] not in m or abs(m[t["entry_t"]]["pts"] - (t["exit"] - t["entry"]) * t["dir"]) > 0.3]
    print("setups", len(X), "| live S/R trades", len(T), "stored", len(st), "different", len(bad), bad[:5])


if __name__ == "__main__":
    t0 = time.time()
    {"lit": lit, "sr": sr}[sys.argv[1]]()
    print(f"{time.time() - t0:.0f}s")
