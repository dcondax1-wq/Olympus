"""True price levels under the back-adjusted NQ history (paper research only; lane day-1220-quant-levels).

data/NQ_*.csv is additively back-adjusted to the newest contract (data/NQ_rolls.json): bars before a roll switch carry +gap,
cumulative, so  true (unadjusted) price = adjusted price - offset(t),  offset(t) = sum of the gaps of the rolls switched after t.
Point distances are exact; anything computed as a % of PRICE is not. The one such quantity on the LIT / ATLAS paths that
moves a trade is the VIX band (VIX / 100 / sqrt(252) x the 18:00 open): engine/lit.py Market ctx "vix_move" / "vxn_move"
(LIT target, ATLAS MACD target), tools/second_ema.py d["vmove"] (ATLAS EMA target). This module rewrites those from the TRUE
open after the research objects are built, in place and reversibly; engine/ and tools/second_*.py are never edited.

Modes for every patch:
  "adjusted"           today's numbers (nothing changes; also what offsets of 0 give)
  "true"               the band from the true open (offset = all rolls after the bar)
  ("anchor", n_known)  the band as it was when only the first n_known rolls of NQ_rolls.json were applied: offset = the gaps
                       of rolls[n_known:] switched after the bar. Rebuilds an older stored file exactly (roll-aware parity).

    python -X utf8 tools/quant/true_levels.py offsets           # per-year offset and % inflation table
"""
from __future__ import annotations

import bisect
import contextlib
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
ROLLS_PATH = os.path.join(ROOT, "data", "NQ_rolls.json")
SQ = math.sqrt(252.0)


def rolls(path: str = ROLLS_PATH) -> list:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)["rolls"]


def _sel(mode, R):
    """The rolls whose gaps a mode takes off."""
    if mode == "adjusted":
        return []
    if mode == "true":
        return list(R)
    if isinstance(mode, (tuple, list)) and mode[0] == "anchor":
        return list(R[int(mode[1]):])
    raise ValueError(f"mode {mode!r}")


def offset_fn(mode="true", R=None):
    """t (epoch s) -> points to take off an adjusted price (0.0 for "adjusted")."""
    R = rolls() if R is None else R
    S = sorted((int(r["switch_t"]), float(r["gap"])) for r in _sel(mode, R))
    ts = [a for a, _ in S]
    suf = np.r_[np.cumsum([g for _, g in S][::-1])[::-1], 0.0] if S else np.zeros(1)

    def f(t):
        return float(suf[bisect.bisect_right(ts, int(t))]) if S else 0.0
    return f


def offsets(t, mode="true", R=None) -> np.ndarray:
    """Vectorised offset_fn over an array of epoch seconds."""
    R = rolls() if R is None else R
    t = np.asarray(t, dtype=np.int64)
    out = np.zeros(len(t))
    for r in _sel(mode, R):
        out[t < int(r["switch_t"])] += float(r["gap"])
    return out


def n_rolls_before(t_built: int, R=None) -> int:
    """How many rolls of NQ_rolls.json had switched by t_built (the anchor a file built then used)."""
    R = rolls() if R is None else R
    return sum(1 for r in R if int(r["switch_t"]) <= int(t_built))


# ------------------------------------------------------------------------------------------------ LIT (engine/lit.Market)
def _band(vix, open18, off):
    # the engine's own expression and order (engine/lit.py Market._context): offset 0 gives the same float bit for bit
    return float(vix) / 100.0 / SQ * float(open18 - off)


@contextlib.contextmanager
def lit_band(M, mode="true", R=None):
    """Inside the block M.ctx[k]["vix_move"] / ["vxn_move"] come from the true (or anchored) 18:00 open. Restored after."""
    f = offset_fn(mode, R)
    saved = []
    for x in M.ctx:
        saved.append((x.get("vix_move"), x.get("vxn_move")))
        off = f(int(M.t[x["s"]]))
        for nm in ("vix", "vxn"):
            if (nm + "_move") in x:
                x[nm + "_move"] = _band(x[nm], x["open18"], off)
    try:
        yield M
    finally:
        for x, (a, b) in zip(M.ctx, saved):
            if a is not None:
                x["vix_move"] = a
            if b is not None:
                x["vxn_move"] = b


# ------------------------------------------------------------------------------------------------ ATLAS EMA (second_ema d)
@contextlib.contextmanager
def ema_band(d, mode="true", R=None):
    """tools/second_ema.load() dict: d["vmove"] from the true open of each session. Restored after."""
    old = d["vmove"]
    off = offsets(d["t"][d["sfirst"]], mode, R)
    d["vmove"] = d["vix"] / 100 / math.sqrt(252) * (d["open18"] - off)
    try:
        yield d
    finally:
        d["vmove"] = old


# ------------------------------------------------------------------------------------------------ LIT runs
def lit_params(tf=None):
    from engine import lit as L
    with open(os.path.join(ROOT, "live_model.json"), encoding="utf-8") as fh:
        lm = json.load(fh)
    P = {**L.DEFAULTS, **(lm.get("lit") or {})}
    if tf:
        P = {**P, "tf": tf}
    return P, lm


def lit_sessions(M, first, last=None):
    return sorted({str(d) for d, w in zip(M.dates, M.dow) if w < 5 and str(d) >= first and (last is None or str(d) <= last)})


def run_lit(mode="adjusted", tf=None, first="2021-11-08", last=None, R=None):
    """LIT exactly as tools/refresh_backtests.lit() runs it (tools/lit_final.market + run), band per mode. Raw run_x trades."""
    from tools import lit_final as F
    P, _ = lit_params(tf)
    M, _C = F.market(P["ref"], P["extra_boxes"])
    sess = lit_sessions(M, first, last)
    with lit_band(M, mode, R):
        T = sorted(F.run(P, sess), key=lambda t: t["entry_t"])
    return T, sess


# ------------------------------------------------------------------------------------------------ ATLAS members
def atlas_members(mode="adjusted", span=("2021-11-01", "2026-12-17"), R=None, md_1m=True) -> dict:
    """EMA / S/R / MACD as second_model.json on NQ (the tools/atlas_es.members route, k = 1), band per mode.
    -> {"EMA": rows, "SR": rows, "MD": rows}; row = day, entry_t, exit_t, dir, r (per trade, costs in), risk_pts."""
    import pandas as pd
    from engine import lit
    from engine.data import load
    from tools import retail_standalone as RS
    from tools import second_ema as SE
    from tools import second_md as SM
    from tools import second_sr as SR
    with open(os.path.join(ROOT, "second_model.json"), encoding="utf-8") as fh:
        cfg = json.load(fh)["strategies"]
    RS.load_frame(pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv")))
    out = {}

    def rec(day, et, xt, dr, r, rp):
        return {"day": str(day), "entry_t": int(et), "exit_t": int(xt), "dir": int(dr), "r": round(float(r), 4), "risk_pts": round(float(rp), 2)}
    c = cfg["ema_lon_vix"]
    d = SE.load()
    with ema_band(d, mode, R):
        U = SE.trades_of(dict(c["entry"]), dict(c["exit"]), span=span)
    out["EMA"] = [rec(u["day"], u["entry_t"], u["exit_t"], u["dir"], u["r"], u["risk_pts"]) for u in U]
    c = cfg["sr_nyreclaim"]
    SR.D.clear(); SR._OC.clear()
    SR.data()
    TT = SR.set_targets(SR.trades_of(SR.run_key(dict(c["key"])), "usd500", "nyreclaim"), dict(c["key"]))
    out["SR"] = [rec(t["day"], t["entry_t"], t["exit_t"], t["dir"], t["r"], t.get("risk_pts") or t["_x"]["risk"])
                 for t in TT if span[0] <= t["day"] <= span[1]]
    c = cfg["macd_sweep"]
    gen, sim, flt = dict(c["gen"]), dict(c["sim"]), dict(c["flt"])
    M = lit.Market(bars=load("NQ", "5m"))
    with lit_band(M, mode, R):
        Xc = SM.Ctx(M, None if md_1m else "none")
        C = SM.md_cands(Xc, **gen)
        outs = [SM.sim_x(Xc, z, sim) for z in C]
        TM = SM.greedy(Xc, C, outs, flt["kz"], flt["maxpd"], SM.md_filter(flt))
        recs = [SM.tr_rec(Xc, z, r, 1, "MD") for z, r in TM]
    out["MD"] = [rec(t["day"], t["entry_t"], t["exit_t"], t["dir"], t["r"], t.get("risk_pts") or abs(float(t["entry"]) - float(t["stop"])))
                 for t in recs if span[0] <= t["day"] <= span[1]]
    return out


# ------------------------------------------------------------------------------------------------ CLI
def year_table(R=None):
    import pandas as pd
    d = pd.read_csv(os.path.join(ROOT, "data", "NQ_1d.csv"))
    off = offsets(d["time"].values, "true", R)
    y = pd.to_datetime(d["time"], unit="s").dt.year
    infl = d["open"].values / (d["open"].values - off) - 1
    df = pd.DataFrame({"y": y, "off": off, "infl": infl})
    g = df.groupby("y").agg(offset_pts=("off", "mean"), band_too_wide_pct=("infl", "mean"), max_pct=("infl", "max"))
    return {int(k): {"offset_pts": round(float(v.offset_pts), 1), "band_too_wide_pct": round(100 * float(v.band_too_wide_pct), 1),
                     "max_pct": round(100 * float(v.max_pct), 1)} for k, v in g.iterrows()}


if __name__ == "__main__":
    if sys.argv[1:2] == ["offsets"]:
        for k, v in year_table().items():
            print(k, v)
