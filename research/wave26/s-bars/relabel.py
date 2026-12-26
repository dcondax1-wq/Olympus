"""s-bars addendum E: LIT (engine/lit.py, live settings) and ATLAS (tools/atlas_es.members) on a clock that starts 0-4 minutes later, 2026.
    python -X utf8 research/wave26/s-bars/relabel.py          # about 1 minute, writes relabel.json
The clock is relabelled (time minus k minutes) from 2025-12-28 18:00 ET on, so the strategies' own unchanged code cuts the shifted candles. Research only."""
from __future__ import annotations

import json
import os
import sys
import tempfile
from multiprocessing import get_context

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
for p in (ROOT, HERE):
    sys.path.insert(0, p)
T0 = 1766962800                      # 2025-12-28 18:00 ET, the first 1-minute bar
SPANS = [("Jan-Jun", "2026-01-01", "2026-06-30"), ("Jul 1-Oct 16", "2026-07-01", "2026-10-16"), ("Oct 17-Dec 17", "2026-10-17", "2026-12-17")]


def frames(k):
    """(5m frame, 1m frame) with the clock started k minutes later; 1m bars on the 5m file's price basis, complete windows only."""
    from engine import lit
    from engine.data import load
    M = lit.Market(bars=load("NQ", "5m"))
    b = lit.bars_1m(M)
    vol = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv")).drop_duplicates("time").set_index("time").volume
    one = pd.DataFrame({"time": b.t, "open": b.o, "high": b.h, "low": b.l, "close": b.c})
    one["volume"] = vol.reindex(one.time).fillna(0).to_numpy()
    one = one[one.time >= T0]
    et = pd.to_datetime(one.time, unit="s", utc=True).dt.tz_convert("America/New_York")
    m = (et.dt.hour * 60 + et.dt.minute).to_numpy()
    one = one[~((m >= 1080) & (m < 1080 + k))].copy()               # the first k minutes of a session would fall before 18:00
    one["time"] -= 60 * k
    g = one.groupby(one.time // 300 * 300)
    new = pd.DataFrame({"open": g.open.first(), "high": g.high.max(), "low": g.low.min(), "close": g.close.last(), "volume": g.volume.sum()}).rename_axis("time").reset_index()
    old = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    old = old[~((old.high == old.low) & (old.volume <= 0))]
    if k == 0:                                                        # windows without clean 1m bars keep their 5m bar
        new = old[old.time >= T0]
    return pd.concat([old[old.time < T0], new], ignore_index=True), one


def lit_run(k):
    from engine import lit
    from engine.data import from_frame
    from tools import lit_more as L
    f5, f1 = frames(k)
    M = lit.Market(bars=from_frame("NQ", "5m", f5))
    C = lit.candidates(M, ref="cisd")
    B1 = lit.bars_1m(M, src=from_frame("NQ", "1m", f1))
    T = lit.run_x(M, C, dict(L.LIVE), None, B1=B1, B5=lit.bars_5m(M))
    rows = [{"day": t["day"], "t": int(t["entry_t"]) + 60 * k, "dir": int(t["dir"]), "usd1": t["pnl"] / t["qty"] - 0.5, "usd": t["pnl"] - 0.5 * t["qty"],
             "risk": t["risk_pts"], "exit": str(t["exit"])} for t in T if t["qty"] and t["day"] >= "2026-01-01"]     # -0.50: $1.40 booked, $1.90 real
    return k, rows


def atlas_run(k):
    """the repo's generators on the relabelled 5m file (5m exits)."""
    from tools import atlas_es as A
    from tools import retail_standalone as RS
    import engine.data as ED
    f5, f1 = frames(k)
    from engine import lit
    b1, orig = ED.from_frame("NQ", "1m", f1), lit.bars_1m
    lit.bars_1m = lambda M, **kw: orig(M, src=b1)
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, "NQ_5m.csv")
    f5.to_csv(p, index=False)
    real, read = ED.load, pd.read_csv
    bars = ED.from_frame("NQ", "5m", f5)
    ED.load = lambda s, tf: bars if (s, tf) == ("NQ", "5m") else real(s, tf)
    A.pd.read_csv = lambda q, *a, **kw: read(p if str(q).endswith(os.path.join("data", "NQ_5m.csv")) else q, *a, **kw)
    try:
        out = A.members("NQ", os.path.join(tmp, "o.json"))
    finally:
        ED.load, A.pd.read_csv = real, read
    return k, {s: [{"day": t["day"], "pts": t["pts"], "risk": t["risk_pts"], "tgt": t["exit_kind"].upper() == "TARGET"} for t in out[s] if t["day"] >= ("2021-11-01" if k == 0 else "2026-01-01")] for s in ("SR", "MD", "EMA")}


def summary(rows, col, spans=None):
    out = {}
    for nm, a, z in spans or SPANS + [("2026", "2026-01-01", "2026-12-17")]:
        x = np.array([r[col] for r in rows if a <= r["day"] <= z] or [0.0])
        n = sum(a <= r["day"] <= z for r in rows)
        g, l = x[x > 0].sum(), -x[x < 0].sum()
        out[nm] = {"n": n, "net": round(float(x.sum())), "pf": round(float(g / l), 2) if l > 0 else None}
    return out


def _job(j):
    return j[0], (lit_run if j[0] == "lit" else atlas_run)(j[1])


def main():
    with get_context("spawn").Pool(4, maxtasksperchild=1) as p:
        res = p.map(_job, [(w, k) for k in range(5) for w in ("lit", "atlas")], chunksize=1)
    L = {k: r for w, (k, r) in res if w == "lit"}
    A = {k: r for w, (k, r) in res if w == "atlas"}
    st = json.load(open(os.path.join(ROOT, "research", "runs", "lit_live.json")))
    c = st["trade_cols"]
    ref = {(r[c.index("day")], int(r[1])) for r in st["trades"] if "2026-01-01" <= r[0]}
    last = max(r[0] for r in st["trades"])
    mine = {(r["day"], r["t"]) for r in L[0] if r["day"] <= last}
    base = {(r["day"], r["dir"]): r["t"] for r in L[0]}
    out = {"lit_check": {"stored_run_trades_2026": len(ref), "mine": len(mine), "same": len(ref & mine), "stored_until": last},
           "LIT 1 micro": {f":0{k}": summary(L[k], "usd1") for k in L}, "LIT own size": {f":0{k}": summary(L[k], "usd") for k in L},
           "LIT trades also taken by the clock": {f":0{k}": sum(abs(base.get((r["day"], r["dir"]), 0) - r["t"]) <= 900 for r in L[k]) for k in range(1, 5)}, "ATLAS by the repo's own code": {}}
    for k, m in A.items():
        q = {}
        for s, rows in m.items():
            for r in rows:
                r["usd"] = (r["pts"] * 2 - 1.9) * min(20, max(1, int(250 // (2 * r["risk"]))))
            q[s] = summary(rows, "usd")
        q["sum of the three"] = summary([r for v in m.values() for r in v], "usd")
        out["ATLAS by the repo's own code"][f":0{k}"] = q
    from engine import costs as C                                        # addendum E3: the fills the repo measured on the PC
    far = [("2021-25", "2021-11-01", "2025-12-31"), ("2026", "2026-01-01", "2026-12-17")]
    fills = {}
    for k, m in A.items():
        for s, rows in m.items():
            for r in rows:
                worse = (C.ENTRY_SLIP_TICKS["ATLAS"] - 1 + (0 if r["tgt"] else C.STOP_SLIP_TICKS_BY["ATLAS"] - 1)) * 0.25
                r["real"] = r["usd"] - worse * 2 * min(20, max(1, int(250 // (2 * r["risk"]))))
        al = [r for v in m.values() for r in v]
        fills[f":0{k}"] = {"1 tick": summary(al, "usd", far if k == 0 else far[1:]), "measured": summary(al, "real", far if k == 0 else far[1:])}
    fills["by rule on :00, measured"] = {s: summary(A[0][s], "real", far) for s in A[0]}
    out["ATLAS at measured fills (12 ticks in, 10 out)"] = fills
    json.dump(out, open(os.path.join(HERE, "relabel.json"), "w"), indent=1)
    for a, b in out.items():
        print(a)
        for k, v in b.items():
            print("  ", k, v)


if __name__ == "__main__":
    main()
