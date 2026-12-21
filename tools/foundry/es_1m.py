"""ES 1-minute history 2021-25 (NinjaTrader, from the PC's EXPORT ALL) -> data/ltf/ESNT_1m.csv + data/ltf/ESNT_rolls.json (research only).

    python -X utf8 tools/foundry/es_1m.py            build (no-op with a clear line when data/nt_hist_es/ is empty)
    python -X utf8 tools/foundry/es_1m.py --check    say what is there, build nothing

Why its own builder: tools/nt_hist_1m.py is NQ-only, and data/ES_rolls.json starts 2025-06 (the TradingView ES data starts 2025-04),
so the 2021-25 ES rolls are not in the repo. Method (the same idea as NQ_rolls.json, additive back-adjust anchored to the newest
contract): one file per contract `ES_<MM-YY>_1m.csv` (header time,open,high,low,close,volume; time = bar OPEN, unix s UTC: the
layout tools/export_all.py writes). Switch times: data/ES_rolls.json where it has the roll, else NQ's switch time for the same
expiry (NQ and ES roll on the same day). Gap of a roll without one in ES_rolls.json = new close - old close on the last minute both
contracts traded before the switch. Bars before a switch get + that gap (cumulative). The file holds bars before 2025-12-28 18:00 ET
(like NQNT_1m.csv); tools/quant/harness.load_bars("ES", "1m") then serves it with roll seams from ESNT_rolls.json.
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "data", "nt_hist_es")
OUT = os.path.join(ROOT, "data", "ltf", "ESNT_1m.csv")
OUT_ROLLS = os.path.join(ROOT, "data", "ltf", "ESNT_rolls.json")
END_T = 1766962800
MON = {"03": "H", "06": "M", "09": "U", "12": "Z"}
COLS = ["time", "open", "high", "low", "close", "volume"]


def contract_of(name: str):
    b = os.path.basename(name)
    m = re.search(r"ES[ _\-]?(03|06|09|12)-(\d{2})(?!\d)", b, re.I)
    if m:
        return "ES" + MON[m.group(1)] + m.group(2)
    m = re.search(r"ES([HMUZ])(\d{2})(?!\d)", b, re.I)
    return ("ES" + m.group(1).upper() + m.group(2)) if m else None


def _order(c: str):
    return (int(c[3:]), "HMUZ".index(c[2]))


def read_src(src: str = SRC) -> dict:
    out = {}
    for p in sorted(glob.glob(os.path.join(src, "*.csv"))):
        c = contract_of(p)
        if not c:
            continue
        df = pd.read_csv(p)
        df.columns = [x.strip().lower() for x in df.columns]
        if "time" not in df.columns:
            continue                                     # only the open-UTC bar layout (export_all's); NT's raw export: not here
        if "volume" not in df.columns:
            df["volume"] = 0
        df = df[COLS].dropna(subset=COLS[:5])
        df["time"] = df["time"].astype("int64")
        out[c] = pd.concat([out[c], df]) if c in out else df
    return {c: f.drop_duplicates("time", keep="last").sort_values("time").reset_index(drop=True) for c, f in out.items()}


def rolls_for(contracts: list, root: str = ROOT) -> list:
    es = {r["from"]: r for r in json.load(open(os.path.join(root, "data", "ES_rolls.json")))["rolls"]}
    nq = {r["from"][2:]: r["switch_t"] for r in json.load(open(os.path.join(root, "data", "NQ_rolls.json")))["rolls"]}
    cs = sorted(contracts, key=_order)
    out = []
    for a, b in zip(cs, cs[1:]):
        if a in es:
            out.append({"from": a, "to": b, "switch_t": int(es[a]["switch_t"]), "gap": float(es[a]["gap"]), "src": "ES_rolls.json"})
        elif a[2:] in nq:
            out.append({"from": a, "to": b, "switch_t": int(nq[a[2:]]), "gap": None, "src": "NQ switch time, gap measured"})
    return out


def build(src: str = SRC, out: str = OUT, out_rolls: str = OUT_ROLLS, root: str = ROOT) -> dict:
    frames = read_src(src)
    if not frames:
        return {"ok": False, "why": f"no ES_<MM-YY>_1m.csv files in {src} (the PC's EXPORT ALL, then tools/data_pull_private.py)"}
    rolls = rolls_for(list(frames), root)
    for r in rolls:
        if r["gap"] is None:
            a, b = frames[r["from"]], frames[r["to"]]
            j = a[a.time < r["switch_t"]][["time", "close"]].merge(b[["time", "close"]], on="time", suffixes=("_a", "_b"))
            r["gap"] = float(j["close_b"].iloc[-1] - j["close_a"].iloc[-1]) if len(j) else 0.0
            r["gap_check"] = "ok" if len(j) else "NO OVERLAP: gap 0"
    parts, prev = [], -1
    for i, c in enumerate(sorted(frames, key=_order)):
        f = frames[c]
        lo = prev
        hi = next((r["switch_t"] for r in rolls if r["from"] == c), 2 ** 40)
        parts.append(f[(f.time >= lo) & (f.time < hi)])
        prev = hi
    df = pd.concat(parts, ignore_index=True).sort_values("time").drop_duplicates("time")
    adj = np.zeros(len(df))
    t = df["time"].to_numpy()
    # ES_rolls.json gaps cover rolls up to the newest (anchored ESH27); the later rolls that are not in this file set also count
    for r in json.load(open(os.path.join(root, "data", "ES_rolls.json")))["rolls"]:
        if not any(x["from"] == r["from"] for x in rolls):
            adj += np.where(t < r["switch_t"], float(r["gap"]), 0.0)
    for r in rolls:
        adj += np.where(t < r["switch_t"], r["gap"], 0.0)
    for c in ("open", "high", "low", "close"):
        df[c] = df[c].astype(float) + adj
    df = df[df.time < END_T]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    df.to_csv(out, index=False, lineterminator="\n")
    allr = {r["switch_t"]: r for r in json.load(open(os.path.join(root, "data", "ES_rolls.json")))["rolls"]}
    for r in rolls:
        allr[r["switch_t"]] = r
    json.dump({"sym": "ES", "method": __doc__.split("Method")[1].split("tools/quant")[0].strip(),
               "rolls": [dict(v, switch_t=int(k)) for k, v in sorted(allr.items())]}, open(out_rolls, "w"), indent=1, default=str)
    return {"ok": True, "bars": int(len(df)), "contracts": len(frames), "rolls": len(rolls),
            "first": str(pd.to_datetime(df.time.min(), unit="s")), "last": str(pd.to_datetime(df.time.max(), unit="s"))}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--check" in argv:
        fr = read_src()
        print(f"{len(fr)} ES contracts in {SRC}; built file: {'yes' if os.path.exists(OUT) else 'no'}")
        return 0
    r = build()
    print(("[OK] " if r["ok"] else "[--] ") + json.dumps(r))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
