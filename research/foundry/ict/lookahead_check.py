"""Look-ahead check: every sampled signal must be rebuilt identically from bars cut at its decision time."""
import sys, random, json
import numpy as np, pandas as pd
import run as R, ict as I
from ict import H

def check(key, n_sample=25, seed=3):
    df_full = H.load_bars("NQ", "5m") if key == "NQ" else H.load_bars("NQ", "1m")
    tf = 300 if key == "NQ" else 60
    B = R.bars(key); E = R.bars("ES") if key == "NQ" else None
    out = {}
    for sid, (name, fn, pn, pm, ng, src) in I.STRATS.items():
        if sid == "S6" and key != "NQ":
            continue
        sig = fn(B, **{pn: pm}, E=E)
        random.seed(seed); smp = random.sample(sig, min(n_sample, len(sig)))
        bad = 0
        for s in smp:
            t = s["time"]
            cut = t + tf if "limit" not in s and "stop_entry" not in s else t   # market: entry bar open is used
            if "stop_entry" in s:
                cut = t + tf                                                   # touch bar's own range is used (intrabar stop entry)
            lo = t - 40 * 86400
            d = df_full[(df_full["t"] >= lo) & (df_full["t"] < cut)]
            Bt = I.Bars(d, tf)
            Et = None
            if E is not None:
                de = H.load_bars("ES", "5m"); de = de[(de["t"] >= lo) & (de["t"] < cut)]
                Et = I.Bars(de, 300) if len(de) else None
            st = fn(Bt, **{pn: pm}, E=Et)
            same = [x for x in st if x["time"] == t and x["side"] == s["side"] and abs(x["stop"] - s["stop"]) < 1e-9]
            if not same:
                bad += 1
        out[sid] = f"{len(smp) - bad}/{len(smp)}"
    return out

if __name__ == "__main__":
    for key in sys.argv[1:] or ["NQ", "NQ1M"]:
        print(key, check(key))
