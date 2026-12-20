"""Runs the pre-registered variants (PREREG.md) -> research/quant/levels/trades_<id>.json (compact rows). Read-only use of engine/.

    python -X utf8 research/quant/levels/run_variants.py [lit] [atlas]
"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
from tools.quant import true_levels as TL

LAST = "2026-12-17"
LIT = {"V0-LIT": ("adjusted", None), "V1": ("true", None), "V3": ("true", "5m"), "V4": ("adjusted", "5m")}
ATLAS = {"V0-ATLAS": "adjusted", "V2": "true"}


def lit_row(t):
    q = int(t["qty"])
    return {"day": t["day"], "entry_t": int(t["entry_t"]), "dir": 1 if t["entry_px"] < t["target_px"] else -1, "qty": q,
            "risk_pts": float(t["risk_pts"]), "tgt_pts": round(abs(float(t["target_px"]) - float(t["entry_px"])), 2),
            "r": float(t["r"]), "pnl": float(t["pnl"]), "mae": float(t["mae"]), "exit": t["exit"]}


def dump(name, obj):
    with open(os.path.join(HERE, f"trades_{name}.json"), "w", encoding="utf-8") as fh:
        json.dump(obj, fh, separators=(",", ":"))


if __name__ == "__main__":
    want = sys.argv[1:] or ["lit", "atlas"]
    t0 = time.time()
    if "lit" in want:
        for k, (mode, tf) in LIT.items():
            T, _ = TL.run_lit(mode, tf=tf, first="2021-11-08", last=LAST)
            dump(k, [lit_row(t) for t in T])
            print(k, len(T), f"{time.time() - t0:.0f}s", flush=True)
    if "atlas" in want:
        for k, mode in ATLAS.items():
            out = TL.atlas_members(mode, span=("2021-11-01", LAST))
            dump(k, out)
            print(k, {m: len(v) for m, v in out.items()}, f"{time.time() - t0:.0f}s", flush=True)
