"""s-cap: is ATLAS's 2026 profit tied to where its 5-minute candles start? Rebuilt without the lanes' code.
    python -X utf8 research/wave26/s-cap/shift_check.py
A throw-away copy of the repo (links) gets its own data/NQ_5m.csv: 2026 candles built from 1-minute bars that start 0 to 4 minutes later.
The repo's unchanged ATLAS generator then runs on it. 0 minutes must give the known trades back. Control = the opening-range rule."""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

import audit as A

T0, FROM = 1767567600, 1735689600          # 2026-01-04 18:00 ET; the copy keeps bars from 2025 on (warm-up)


def shifted(k):
    d = pd.read_csv(os.path.join(A.ROOT, "data", "NQ_5m.csv"))
    m = pd.read_csv(os.path.join(A.ROOT, "data", "NQ_1m.csv"))
    m = m[m["time"] >= T0 + 60 * k]
    m = m.assign(time=(m["time"] - 60 * k) // 300 * 300)
    g = m.groupby("time")
    n = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(), "close": g["close"].last(), "volume": g["volume"].sum()}).reset_index()
    return pd.concat([d[(d["time"] < T0) & (d["time"] >= FROM)], n], ignore_index=True)


def world(k, tmp):
    root = os.path.join(tmp, f"w{k}")
    os.makedirs(os.path.join(root, "data"))
    for f in os.listdir(A.ROOT):
        if f not in ("data", ".git"):
            os.symlink(os.path.join(A.ROOT, f), os.path.join(root, f))
    for f in os.listdir(os.path.join(A.ROOT, "data")):
        if f != "NQ_5m.csv":
            os.symlink(os.path.join(A.ROOT, "data", f), os.path.join(root, "data", f))
    shifted(k).to_csv(os.path.join(root, "data", "NQ_5m.csv"), index=False)
    # the generators find data/ from their own path: python must see the copy's path, not the link's target
    code = (f"import sys; sys.dont_write_bytecode=True; sys.path[:0]=[{root!r}]; from tools import atlas_es as Q; from tools import second_ema as SE; import engine.data as ED; f=SE.trades_of; "
            f"SE.trades_of=lambda E,X,span=None,**w: f(E,X,span=('2025-12-01','2026-12-23'),**w); assert Q.ROOT=={root!r}, Q.ROOT; Q.members('NQ','out.json')")
    r = subprocess.run([sys.executable, "-X", "utf8", "-c", code], cwd=root, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr[-1500:])
    return {m: v for m, v in json.load(open(os.path.join(root, "out.json"))).items() if m in ("EMA", "SR", "MD")}


def book(mem):
    rows = sorted((dict(r, m=m) for m, v in mem.items() for r in v if r["entry_t"] >= T0 + 86400), key=lambda r: r["entry_t"])
    out, busy, n = [], 0, {}
    for r in rows:
        if r["entry_t"] >= busy and n.get(r["day"], 0) < 2:
            q = max(1, int(250 // (r["risk_pts"] * 2)))
            out.append({"day": pd.Timestamp(r["day"]), "t": r["entry_t"], "usd": (r["pts"] * 2 - 1.9) * q, "gross_r": (r["pts"] + 0.25) / r["risk_pts"], "m": r["m"]})
            busy, n[r["day"]] = r["exit_t"], n.get(r["day"], 0) + 1
    return pd.DataFrame(out)


def main():
    out = {}
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(3) as ex:
        res = dict(zip(range(5), ex.map(lambda k: world(k, tmp), range(5))))
    ref = json.load(open(os.path.join(A.ROOT, "research", "foundry", "s-live-cg1", "runs", "atlas_NQ_1.0.json")))
    a = {(m, r["entry_t"]) for m in res[0] for r in res[0][m] if r["entry_t"] >= T0 + 86400}
    b = {(m, r["entry_t"]) for m in ("EMA", "SR", "MD") for r in ref[m] if r["entry_t"] >= T0 + 86400}
    out["known trades found again at 0 minutes"] = f"{len(a & b)} of {len(b)}, extra {len(a - b)}"
    for k in range(5):
        L = book(res[k])
        cut = pd.Timestamp("2026-10-17")
        out[f"{k} min"] = {"trades": len(L), "net": round(float(L["usd"].sum())), "max_dd": round(A.maxdd(L["usd"].to_numpy())), "R_before_costs": round(float(L["gross_r"].mean()), 2),
                           "to Oct 16": round(float(L.loc[L["day"] < cut, "usd"].sum())), "after Oct 16": round(float(L.loc[L["day"] >= cut, "usd"].sum())), "n after": int((L["day"] >= cut).sum()),
                           "by_member": {m: round(float(g["usd"].sum())) for m, g in L.groupby("m")}}
    s = [out[f"{k} min"]["net"] for k in range(1, 5)]
    out["kept"] = f"{100 * np.mean(s) / out['0 min']['net']:.0f}%"
    json.dump(out, open(os.path.join(A.HERE, "shift_check.json"), "w"), indent=1)
    for k, v in out.items():
        print(k, json.dumps(v))


main()
