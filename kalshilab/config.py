"""Every setting in one place. Percents of equity, never dollars. `KALSHILAB_CONFIG=file.json` overrides any key."""
from __future__ import annotations

import copy
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.dirname(os.path.abspath(__file__))

DEFAULT = {
    "api": {
        "base": "https://api.elections.kalshi.com/trade-api/v2",
        "per_second": 1.6,          # the house rule is at most 2 requests a second
        "timeout": 20,
        "retries": 6,
        "user_agent": "kalshilab-research/1",
    },
    # docs.kalshi.com/getting_started/fee_rounding: a direct member's balance is rounded to $0.0001 a fill; "0.01" = through a broker (FCM)
    "fees": {"taker": "0.07", "maker": "0.0175", "precision": "0.0001"},
    "policy": {                     # PROVISIONAL until paper trading backs them (docs/kalshilab/RISK_POLICY.md)
        "kelly_fraction": 0.25,     # quarter Kelly
        "uncertainty": 0.5,         # size on fair - 0.5 x (fair - low end of the range)
        "max_trade": 0.02,          # of equity, one position (the full cost counts as the risk)
        "max_event": 0.04,          # everything on one event
        "max_group": 0.06,          # everything that wins or loses together (same city-day, same coin-day ...)
        "max_category": 0.15,
        "max_total": 0.30,          # all open positions
        "min_cash": 0.50,           # cash never goes under this
        "dd_start": 0.05,           # sizes start shrinking at this drawdown ...
        "dd_stop": 0.20,            # ... and reach zero here: no new entries
        "dd_resume": 0.15,          # new entries again only once the drawdown is back under this
        "max_depth": 0.25,          # never plan on more than this share of the contracts shown
        "min_net_edge": 0.005,      # half a cent a contract after every cost, or it is not a trade
        "level_scale": {"0": 0.0, "1": 0.5, "2": 0.75, "3": 1.0, "4": 1.0, "5": 1.0},
    },
    "paper": {
        "start": 100.0,             # index points, not anyone's balance: every result reads as a percent
        "delay_s": 3,               # the book is read again after this long; the paper fill is made on the second look
        "depth_share": 0.5,         # half of the size shown is assumed gone
        "basket_haircut": 0.005,    # provisional chance a "locked" set does not pay as written (rules, voids, a leg missed)
    },
    "clocktest": {                  # the clock rule itself on trial (clocktest.py): fixed numbers, so the record tests one rule from start to end
        "start": "2026-12-28",      # the first scheduled day; every window from here on gets a row
        "cap": 0.58,                # docs/kalshilab/STRATEGIES.md, strategy 1: never over this price
        "stake": 5.0,               # paper dollars a bet, always the same
    },
    "scan": {
        "max_book_age_s": 20,       # an older book is stale: read again or refuse
        "near_miss": 0.015,         # sets that cost up to this much more than they pay are listed as PASS
        "max_sets": 60,             # the ladder strategy proposes at most this many, best first
        "max_books": 1200,
        "max_rows": 120,
        "min_close_min": 3,         # nothing that closes in the next 3 minutes
        "max_days": 400,
    },
}


def _merge(a: dict, b: dict) -> dict:
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict):
            _merge(a[k], v)
        else:
            a[k] = v
    return a


def load(path: str | None = None) -> dict:
    cfg = copy.deepcopy(DEFAULT)
    path = path or os.environ.get("KALSHILAB_CONFIG")
    if path:
        with open(path, encoding="utf-8") as fh:
            _merge(cfg, json.load(fh))
    if cfg["api"]["per_second"] > 2:
        raise ValueError("per_second may not be over 2 (house rule)")
    return cfg


STORE_DIR = os.environ.get("KALSHILAB_STORE") or os.path.join(PKG, ".store")
LEDGER_DIR = os.environ.get("KALSHILAB_LEDGER") or os.path.join(PKG, "ledger")
OUT_DIR = os.environ.get("KALSHILAB_OUT") or os.path.join(ROOT, "tools", "web_public", "kalshilab", "data")
