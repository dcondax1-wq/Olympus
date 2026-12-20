"""H6: is the 2026 edge a 1-minute-data artefact? LIT and ATLAS on 2026 with 5m-only execution vs with 1m (read-only)."""
import collections, datetime as dt, json, os, sys, time
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
from tools import refresh_backtests as RB
OUT = os.path.join(HERE, "h6_tf.json")
res = {}
which = sys.argv[1:] or ["lit", "atlas"]
if os.path.exists(OUT):
    res = json.load(open(OUT))
if "lit" in which:
    from engine import lit as L
    from tools import lit_final as F
    lm = RB._load("live_model.json"); P = {**L.DEFAULTS, **(lm.get("lit") or {})}
    M, C = F.market(P["ref"], P["extra_boxes"])
    sess = sorted({str(d) for d, w in zip(M.dates, M.dow) if w < 5 and "2021-11-08" <= str(d) <= "2026-12-17"})
    T5 = F.run({**P, "tf": "5m"}, sess)
    res["lit_5m"] = [{"day": t["day"], "entry_t": int(t["entry_t"]), "r": float(t["r"]), "usd": float(t["pnl"])} for t in T5]
    print("lit 5m", len(T5), flush=True)
if "atlas" in which:
    from engine import second
    from engine.data import load, load_ltf
    df5 = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    ET = RB.ET
    days = sorted({dt.datetime.fromtimestamp(int(t) + 6 * 3600, ET).date().isoformat() for t in df5["time"].values})
    days = [d for d in days if "2026-01-02" <= d <= "2026-12-17" and dt.date.fromisoformat(d).weekday() < 5]
    cut0 = int(dt.datetime.combine(dt.date(2025, 10, 15), dt.time(0, 0), ET).timestamp())
    df5 = df5[df5["time"] >= cut0].reset_index(drop=True)
    b1, _ = load_ltf("NQ", load("NQ", "5m"))
    b1 = b1.slice(int(np.searchsorted(b1.t, int(df5["time"].min()))), len(b1))
    T5a = df5["time"].values
    cfg = second.load_cfg()
    cfg = {**cfg, "strategies": {k: {**v, "on": True} for k, v in cfg["strategies"].items() if k in RB.KEYS}}
    out = {"atlas_1m": [], "atlas_5m": []}
    t0 = time.time()
    for i, d in enumerate(days):
        now = int(dt.datetime.combine(dt.date.fromisoformat(d), dt.time(17, 0), ET).timestamp())
        cut5 = df5.iloc[:int(np.searchsorted(T5a + 300, now, side="right"))]
        cut1 = b1.slice(0, int(np.searchsorted(b1.t + 60, now, side="right")))
        for key, om in (("atlas_1m", cut1), ("atlas_5m", None)):
            try:
                r = second.run(cut5, one_min=om, now=now, cfg=cfg, lit=[])
            except Exception as e:
                print("err", d, key, e); continue
            for k, s in r["strategies"].items():
                for t in s["trades"]:
                    if t["day"] == d and t.get("exit_t"):
                        out[key].append({"day": d, "entry_t": int(t["entry_t"]), "member": RB.KEYS[k], "r": float(t["r"])})
        if i % 25 == 0:
            print(d, len(out["atlas_1m"]), len(out["atlas_5m"]), f"{time.time()-t0:.0f}s", flush=True)
    res.update(out)
json.dump(res, open(OUT, "w"))
