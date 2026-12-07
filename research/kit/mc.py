"""research/kit/mc.py -- the one eval-path Monte Carlo (ASC-027). Paper research only; nothing here sizes or arms a live account.

Method: resample whole trading days of a strategy's backtest in 5-day blocks (stats.block_indices), replay each day's trades
in order at a sized quantity under the MFFU account rules (docs/ACCOUNT_RULES.md), and count pass / fail / stuck for an eval,
and $ paid / blown for a sim-funded account.

    from kit import mc
    days = mc.day_lists(trades, "lit", sessions)              # one list of (risk_pts, usd_1mnq, qty_base) per session
    r = mc.run_periods({"2026H1": days}, mc.RULES["builder_50k"], n=1000, seed=1)

Rules as published (docs/ACCOUNT_RULES.md, checked 2026-11-20 / 12-02):
  Builder 50K eval: +$3,000 target, $2,000 EOD trailing max loss that stops at start + $100, $1,000 soft daily stop, 40 micros, $91.80.
  Builder 25K eval: +$1,500, $1,000 trailing stopping at +$100, $600 soft daily stop, 20 micros, $63 ($43 promo).
  Funded: buffer $2,100 / $1,100; first payout $500 / $250 above the buffer; requests $500-2,000 / $250-1,000; >= 2 days between
  requests; 80% split. Bot sizing: eval room_f 0.4 of the room to the floor; funded 60% (50K, <= $1,500 a trade) / 40% (25K).
Shortcuts (same as the 12-07 quant combine MC, stated so nobody over-reads the numbers): the stop is the worst case of a trade;
open losses inside a day are not checked against the floor; the trailing high resets after a payout; blocks keep runs <= 5 days;
"stuck" = within $200 of the floor at the horizon (cannot size a trade); the 50% best-day cycle rule is not modelled here.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from . import bars as B
from .stats import block_indices

HERE = os.path.dirname(os.path.abspath(__file__))
GOLDEN = os.path.join(HERE, "golden")


@dataclass(frozen=True)
class Rules:
    name: str
    target: float            # eval profit target $
    mll: float               # EOD trailing max loss $
    daily: float             # soft daily stop $ (pause for the day, never a fail)
    cap: int                 # max micros
    price: float             # owner's eval price $
    room_f: float = 0.4      # eval sizing: fraction of the room to the floor risked on one trade
    floor_lock: float = 100.0  # the trailing floor stops at start + this
    stuck_usd: float = 200.0
    # funded
    f_room: float = 0.6
    f_max_trade: float = 1e9
    buffer: float = 2100.0
    first_extra: float = 500.0
    req_min: float = 500.0
    req_max: float = 2000.0
    split: float = 0.8
    min_since: float = 250.0
    gap_days: int = 2
    max_payouts: int = 4     # the 12-07 combine stopped after payout 4 (the 5th moves the account to live)
    pv: float = B.PV["MNQ"]
    comm: float = B.COMM


RULES = {
    "builder_50k": Rules("MFFU Builder 50K", 3000, 2000, 1000, 40, 91.80, f_room=0.6, f_max_trade=1500, buffer=2100,
                         first_extra=500, req_min=500, req_max=2000),
    "builder_25k": Rules("MFFU Builder 25K", 1500, 1000, 600, 20, 63.0, f_room=0.4, buffer=1100, first_extra=250,
                         req_min=250, req_max=1000),
}


def with_price(r: Rules, price: float) -> Rules:
    return replace(r, price=price)


# ------------------------------------------------------------------ inputs
def day_lists(trades: pd.DataFrame, bot, sessions) -> list:
    """trades: columns bot, day, risk_pts, usd_1mnq, qty_base. bot = name or a list of names (their trades concatenated per day,
    in the order given). Returns one list per session of (risk_pts, usd_1mnq, qty_base)."""
    bots = [bot] if isinstance(bot, str) else list(bot)
    t = trades.copy()
    t["day"] = pd.to_datetime(t["day"])
    out = [[] for _ in sessions]
    pos = {pd.Timestamp(d): i for i, d in enumerate(sessions)}
    for b in bots:
        for d, v in t[t["bot"] == b].groupby("day"):
            i = pos.get(pd.Timestamp(d))
            if i is not None:
                out[i] = out[i] + list(zip(v["risk_pts"], v["usd_1mnq"], v["qty_base"]))
    return out


def load_golden_inputs():
    """The 12-07 quant combine inputs: LIT + ATLAS backtest trades per 1 MNQ (2021-10-19..2026-10-14) and the session list."""
    t = pd.read_csv(os.path.join(GOLDEN, "mc_trades_1207.csv.gz"))
    s = pd.to_datetime(pd.read_csv(os.path.join(GOLDEN, "mc_sessions_1207.csv.gz"))["date"])
    return t, s


# ------------------------------------------------------------------ one path
def _qty(r: Rules, risk, qb, room, day_pnl, room_f, max_trade=1e9):
    stop_usd = risk * r.pv + r.comm
    return min(r.cap, qb, int(room_f * room / stop_usd), int(max_trade / stop_usd), int((r.daily + day_pnl) / stop_usd))


def eval_path(days, idx, r: Rules):
    """-> ("pass" | "fail" | "stuck" | "open", sessions used)."""
    bal = peak = 0.0
    for k, i in enumerate(idx):
        floor = min(peak - r.mll, r.floor_lock)
        day_pnl = 0.0
        for risk, u1, qb in days[i]:
            room = bal + day_pnl - floor
            if room < 100:
                break
            q = _qty(r, risk, qb, room, day_pnl, r.room_f)
            if q < 1:
                continue
            day_pnl += q * u1
            if day_pnl <= -r.daily:
                break
        bal += day_pnl
        if bal <= floor:
            return "fail", k + 1
        if bal >= r.target:
            return "pass", k + 1
        peak = max(peak, bal)
    floor = min(peak - r.mll, r.floor_lock)
    return ("stuck" if bal - floor < r.stuck_usd else "open"), len(idx)


def funded_path(days, idx, r: Rules):
    """-> ($ paid to the trader after the split, blown or stuck at the end)."""
    bal = peak = paid = since = 0.0
    npay, last_k = 0, -9
    for k, i in enumerate(idx):
        floor = min(peak - r.mll, r.floor_lock)
        day_pnl = 0.0
        for risk, u1, qb in days[i]:
            room = bal + day_pnl - floor
            q = _qty(r, risk, qb, room, day_pnl, r.f_room, r.f_max_trade)
            if q < 1:
                continue
            day_pnl += q * u1
            if day_pnl <= -r.daily:
                break
        bal += day_pnl
        since += day_pnl
        if bal <= floor:
            return paid, True
        peak = max(peak, bal)
        need = r.buffer + (r.first_extra if npay == 0 else 0)
        if bal - r.buffer >= r.req_min and bal >= need and since >= r.min_since and k - last_k >= r.gap_days and npay < r.max_payouts:
            amt = min(r.req_max, bal - r.buffer)
            bal -= amt
            paid += amt * r.split
            npay += 1
            since = 0.0
            last_k = k
            peak = bal
    floor = min(peak - r.mll, r.floor_lock)
    return paid, (bal - floor < r.stuck_usd)


# ------------------------------------------------------------------ many paths
def run_periods(days_by_period: dict, r: Rules, n: int = 1000, horizon: int = 120, funded_horizon: int = 126, seed: int = 1,
                block: int = 5, funded: bool = True) -> dict:
    """Eval + funded odds per period. One rng for all periods, drawn in the same order as the 12-07 combine MC
    (eval paths of a period, then its funded paths), so the same seed reproduces it."""
    rng = np.random.default_rng(seed)
    res = {}
    for p, days in days_by_period.items():
        ns = len(days)
        out = [eval_path(days, block_indices(horizon, ns, rng, block), r) for _ in range(n)]
        pas = [k for s, k in out if s == "pass"]
        fail = sum(s in ("fail", "stuck") for s, _ in out)
        pp = len(pas) / n
        row = {"pass_pct": round(100 * pp, 1), "fail_pct": round(100 * fail / n, 1),
               "med_days": int(np.median(pas)) if pas else None, "cost_per_pass": round(r.price / pp, 0) if pp else None}
        if funded:
            f = [funded_path(days, block_indices(funded_horizon, ns, rng, block), r) for _ in range(n)]
            row["funded_usd_mo"] = round(np.mean([x for x, _ in f]) / (funded_horizon / 21), 0)
            row["blown_6mo_pct"] = round(100 * np.mean([b for _, b in f]), 1)
        res[p] = row
    return res


COMBINE_PERIODS = {"2021-24": ("2021-10-01", "2024-12-31"), "2025": ("2025-01-01", "2025-12-31"),
                   "2026H1": ("2026-01-01", "2026-06-30"), "2026Jul-Oct16": ("2026-07-01", "2026-12-04")}
COMBINE_PORTFOLIOS = {"LIT on Builder 50K": (["lit"], "builder_50k"), "ATLAS on Builder 25K": (["atlas"], "builder_25k"),
                      "LIT+ATLAS one Builder 50K": (["lit", "atlas"], "builder_50k")}


def combine_1207(n: int = 1000, seed: int = 1, names=None) -> dict:
    """Re-run the 12-07 quant portfolio MC (research/handoff/2026-12-07/quant/FINAL_REPORT.md section 3) on the shared engine."""
    t, s = load_golden_inputs()
    out = {}
    for name, (bots, acc) in COMBINE_PORTFOLIOS.items():
        if names and name not in names:
            continue
        per = {}
        for p, (a, z) in COMBINE_PERIODS.items():
            sess = list(s[(s >= a) & (s <= z)])
            per[p] = day_lists(t, bots, sess)
        out[name] = run_periods(per, RULES[acc], n=n, seed=seed)
    return out


if __name__ == "__main__":
    import json
    import sys
    import time
    t0 = time.time()
    R = combine_1207()
    print(json.dumps(R, indent=1))
    print(f"{time.time() - t0:.1f}s", file=sys.stderr)
