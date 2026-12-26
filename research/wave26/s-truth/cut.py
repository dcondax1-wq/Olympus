"""No look-ahead: 90 random live trades (30 a member) re-found on a tape that ENDS at the entry bar's open. -> cut.json"""
import json, os
from multiprocessing import Pool
import numpy as np
import lib as L


def job(a):
    m, u = a
    df = L.tape()
    df = df[df.time <= u["entry_t"]].reset_index(drop=True)
    i = len(df) - 1
    assert df.time[i] == u["entry_t"]
    for k in ("high", "low", "close"):
        df.loc[i, k] = df.loc[i, "open"]                    # only the open of the entry bar is known
    df.loc[i, "volume"] = 1
    G = L.Gen(df)
    if m == "MD":
        z = [z for z in G.md_c(L.live_params()["MD"]["gen"]) if z["j"] == i - 1 and z["dir"] == u["dir"]]
        ok = any(abs((df.open[i] + L.TICK * u["dir"] - z_["stops"]["ext"]) * u["dir"] - u["risk"]) < 1e-6 and z_["f"]["depth"] >= 0.5 for z_ in z)
    else:
        T = {"EMA": G.ema, "SR": G.sr}[m](L.live_params()[m])
        ok = any(t["entry_t"] == u["entry_t"] and t["dir"] == u["dir"] and abs(t["risk"] - u["risk"]) < 1e-6 and abs(t["tgt"] - u["tgt"]) < 0.02 for t in T)
    return m, u["day"], bool(ok)


if __name__ == "__main__":
    T = json.load(open(os.path.join(os.environ["ATL_TMP"], "T.json")))
    rng = np.random.default_rng(9)
    J = [(m, T[m][i]) for m in L.MEM for i in rng.choice(len(T[m]), 30, replace=False)]
    with Pool(2, maxtasksperchild=10) as po:
        r = po.map(job, J, chunksize=1)
    out = {m: [sum(x[2] for x in r if x[0] == m), 30] for m in L.MEM} | {"missed": [x[:2] for x in r if not x[2]]}
    json.dump(out, open(os.path.join(L.HERE, "cut.json"), "w"), indent=1); print(out)
