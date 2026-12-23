"""MFFU eval / funded odds for a d-native trade list (s-prop rules simulator research/foundry/s-ibext/mffu_sim.py, the s-ibext
5-day block bootstrap of real trading days). Trades are re-scaled from the $250 test size to each account's risk ($500 on a
50K, $250 on a 25K) by the ratio, micros capped at the account's limit. Research only.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "research", "foundry", "s-ibext"))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402
import mffu_sim as M  # noqa: E402

SEED, BLOCK, EVAL_DAYS, FUND_DAYS = 7, 5, 60, 126


def day_lists(tr, cal, risk, cap, pv=2.0, start=None):
    by = {}
    for x in tr.sort_values("entry_t").itertuples():
        f = risk / 250.0
        q = max(1, min(cap, int(round(x.qty * f))))
        per = (x.usd + 1.90 * x.qty) / x.qty          # $ per micro before commission
        by.setdefault(pd.Timestamp(x.day).strftime("%Y-%m-%d"), []).append(((per - 1.90) * q, x.mae * pv * q))
    last = max(by)
    return [by.get(d, []) for d in cal if d <= last and (start is None or d >= start)]


def boot(n, length, rng):
    i = rng.integers(n)
    for _ in range(length):
        yield i
        i = rng.integers(n) if rng.random() < 1.0 / BLOCK else (i + 1) % n


def odds(tr, paths=4000, start=None):
    cal = [x.strftime("%Y-%m-%d") for x in pd.to_datetime(H.day_table("NQ").index) if x >= pd.Timestamp("2021-10-18")]
    res = {}
    for acc, (ev, fu, risk) in M.CHAINS.items():
        D = day_lists(tr, cal, risk, ev.micros, start=start)
        rng = np.random.default_rng(SEED)
        outs = [M.run_chain((D[i] for i in boot(len(D), EVAL_DAYS + FUND_DAYS + 2, rng)), ev, fu, EVAL_DAYS, FUND_DAYS)
                for _ in range(paths)]
        pdays = [o["pass_day"] for o in outs if o["passed"] and o["pass_day"]]
        fp = [o["first_pay_day"] for o in outs if o["first_pay_day"] is not None]
        own = np.array([o["owner_usd"] for o in outs])
        res[acc] = {"price": ev.price, "p_pass": round(float(np.mean([o["passed"] for o in outs])), 3),
                    "pass_days_med": float(np.median(pdays)) if pdays else None,
                    "p_blown_eval_or_first": round(float(np.mean([o["blown_first"] for o in outs])), 3),
                    "p_first_payout": round(len(fp) / paths, 3), "days_first_payout_med": float(np.median(fp)) if fp else None,
                    "ev_per_eval": round(float(own.mean()) - ev.price, 0)}
    return res
