"""Dump the LIVE LIT and ATLAS trade lists (costs in, $) for the per-regime study. PAPER RESEARCH ONLY.
Reuses research/learned-exit-2026-12-01 (lit_run.units / summary, atlas_run.run_all / usd500) with the policy OFF
(identity with the live engines checked there: 0 mismatches). Output: trades.json.gz next to this file.
    python -X utf8 research/intermarket-2026-12-02/trades_dump.py
"""
import gzip, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
LE = os.path.join(REPO, "research", "learned-exit-2026-12-01")
sys.path.insert(0, REPO); sys.path.insert(0, LE)


def main():
    import lit_run as LR
    U0 = LR.units(None)
    L0, _, base = LR.summary(U0)
    lit = [{"day": l["day"], "usd": round(float(l["pnl"]), 2)} for l in L0]
    print("LIT", len(lit), base["lit"])
    import atlas_run as AR
    from engine import lit as EL
    from tools import second_md as SM, second_sr as SR
    rows = AR.ema_rows(); M = EL.Market(); X = SM.Ctx(M, EL.bars_1m(M)); C = SM.md_cands(X, **AR.MD_CFG["gen"])
    T_live = SR.run_key(AR.SR_KEY)
    LIVE = AR.run_all(rows, X, C, T_live, None)
    atl = []
    for m in AR.MEMBERS:
        for t in LIVE[m]:
            u = AR.usd500(t)
            if u is not None:
                atl.append({"day": t["day"], "usd": round(float(u), 2), "m": m})
    print("ATLAS", len(atl))
    with gzip.open(os.path.join(HERE, "trades.json.gz"), "wt") as f:
        json.dump({"LIT": lit, "ATLAS": atl, "lit_base": base["lit"],
                   "note": "LIT: LIT size, engine/costs overlay; ATLAS: $500 risk/trade, calibrated fills + $1.90"}, f)


if __name__ == "__main__":
    main()
