"""Dump ATLAS live member entries (entry_t, dir, member, day) for V3 ATLAS-AGREE (DESIGN.md). PAPER RESEARCH ONLY.
    python -X utf8 research/lit-improve-2026-12-03/atlas_dump.py  -> atlas_entries.json
Trades = the identity-checked live member replays of research/dol-targets-2026-12-01/atlas_run.py (as edge-context run_atlas)."""
from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "research", "dol-targets-2026-12-01"))
import atlas_run as AR  # noqa: E402  (chdir REPO)


def main():
    from engine import lit
    d = AR.SE.load()
    E20e = AR.SM.ema(np.asarray(d["c"], float), 20)
    rows_e = AR.ema_rows()
    dS = AR.SR.data()
    E20s = AR.SM.ema(np.asarray(dS["c"], float), 20)
    T_live = AR.SR.run_key(AR.SR_KEY)
    M = lit.Market()
    X = AR.SM.Ctx(M, lit.bars_1m(M))
    C = AR.SM.md_cands(X, **AR.MD_CFG["gen"])
    E20m = AR.SM.ema(X.c, 20)
    TV = {"EMA": AR.ema_trades(rows_e, E20e, "live", []), "MD": AR.md_trades(X, C, "live", E20m, []),
          "SR": AR.sr_trades(T_live, E20s, "live", [])}
    lv_e = [AR.SE.simulate(row, AR.EMA_X, d) for row in rows_e]
    bad = sum(1 for t, b in zip(TV["EMA"], lv_e) if abs(t["run_pts"] - (b[0] * t["risk"] + AR.SE.CPTS)) > 1e-6)
    bad += sum(1 for t, (x, r) in zip(TV["SR"], T_live) if abs(t["run_pts"] - r[0]) > 1e-6)
    out = [{"day": str(t["day"]), "entry_t": int(t["entry_t"]), "dir": int(t["dir"]), "src": m}
           for m in AR.MEMBERS for t in TV[m]]
    out.sort(key=lambda r: r["entry_t"])
    json.dump({"identity_mismatches": bad, "n": {m: len(TV[m]) for m in AR.MEMBERS}, "entries": out},
              open(os.path.join(HERE, "atlas_entries.json"), "w"), separators=(",", ":"))
    print("atlas entries", {m: len(TV[m]) for m in AR.MEMBERS}, "mismatches", bad)


if __name__ == "__main__":
    main()
