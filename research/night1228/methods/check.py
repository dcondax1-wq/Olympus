"""Cross-check R1 / R7 (and all ten) on the repo's other simulator (tools/quant/harness.simulate): same signals, 1 tick a fill. -> check.json"""
import json, os, sys, numpy as np, pandas as pd, core as K, ten as X
sys.path.insert(0, os.path.join(K.ROOT, "tools", "quant")); import harness as H
m = X.NQ = X.M("NQ"); B = m.B; out = {}
for id_, nm, fn, _ in X.IDEAS:
    T = X.trades(m, fn); mine = np.array([K.usd(t, K.TEST) for t in T])
    sig = pd.DataFrame(dict(time=[int(B.t[t["k"], t["j"] + 1]) for t in T], side=[t["d"] for t in T], stop=[t["e"] - t["d"] * t["risk"] for t in T], exit_time=[int(B.t[t["k"], 77]) for t in T]))
    h = H.simulate(sig, "NQ"); a = dict(zip(h.entry_t.astype(int), h.usd)); th = np.array([a.get(int(B.t[t["k"], t["j"] + 1]), np.nan) for t in T]); df = np.abs(np.nan_to_num(th) - mine)
    out[id_] = dict(mine=round(mine.sum()), harness=round(np.nansum(th)), missing=int(np.isnan(th).sum()), differ=int((df > .5).sum())); print(id_, nm, out[id_])
json.dump(out, open(os.path.join(K.HERE, "check.json"), "w"), indent=1)
