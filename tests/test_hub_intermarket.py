"""Market Brain hub `intermarket` (brain-intermarket 2026-12-02): tools/hubs/build_intermarket.py + grade_intermarket.py.

  a. calendar facts from the date alone (holidays incl. Good Friday / Juneteenth, OPEX, quad + roll week, month-end)
  b. NO LOOK-AHEAD: daily(asof) == daily().loc[:asof] on every column; the forecast for asof does not change when every bar /
     VIX row AFTER asof is corrupted; walk-forward forecasts of a month do not change when later outcomes are corrupted
  c. hub contract: id / title / asof / headline / today / stats / score / levels / src / method, <= 40 KB, no ids / emails
  d. grade(day) rebuilds the forecast from the prior session only and returns booleans
Run: python -X utf8 -m tests.test_hub_intermarket
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
import build_intermarket as B  # noqa: E402
import grade_intermarket as G  # noqa: E402

D = dt.date
FAILS = []


def check(name, ok, info=""):
    print(("ok   " if ok else "FAIL ") + name + (f"  ({info})" if info and not ok else ""))
    if not ok:
        FAILS.append(name)


def t_calendar():
    check("Thanksgiving 2026 closed", not B.is_trading_day(D(2026, 11, 26)))
    check("Good Friday 2026 closed", not B.is_trading_day(D(2026, 4, 3)))
    check("Juneteenth 2026 closed", not B.is_trading_day(D(2026, 6, 19)))
    check("next session after Wed 11-25 is Fri 11-27", B.next_session(D(2026, 11, 25)) == D(2026, 11, 27))
    c = B.calendar(D(2026, 12, 18))
    check("2026-12-18 OPEX Friday + quad week", c["opex_day"] and c["quad_week"] and c["opex_week"])
    check("2026-12-10 roll week (week before quad)", B.calendar(D(2026, 12, 10))["roll_week"])
    check("2026-11-27 early close + holiday week", B.calendar(D(2026, 11, 27))["early_close"] and B.calendar(D(2026, 11, 27))["holiday_week"])
    check("2026-11-30 month-end", B.calendar(D(2026, 11, 30))["month_end"])
    check("2026-12-01 month-start", B.calendar(D(2026, 12, 1))["month_start"])


def _eq(a, b):
    a, b = a.copy(), b.copy()
    for c in a.columns:
        x, y = a[c], b[c]
        if x.dtype.kind in "fc" or y.dtype.kind in "fc":
            if not np.allclose(pd.to_numeric(x, errors="coerce").to_numpy(float), pd.to_numeric(y, errors="coerce").to_numpy(float), equal_nan=True):
                return c
        elif not (x.where(x.notna(), "NA").astype(str) == y.where(y.notna(), "NA").astype(str)).all():
            return c
    return None


def t_no_lookahead(full):
    for asof in (D(2024, 3, 14), D(2026, 9, 10)):
        part = B.daily(asof)
        bad = _eq(part, full.loc[:asof])
        check(f"daily({asof}) == daily().loc[:asof]", bad is None, f"column {bad}")
    # corrupt everything after asof -> same forecast
    asof = D(2026, 9, 10)
    f0 = B.forecast(d=full.loc[:asof])
    rb, rv = B._bars, B._vix

    def bars(sym, a=None):
        df = rb(sym, None)
        late = df["sess"] > asof
        for k in ("open", "high", "low", "close"):
            df.loc[late, k] = df.loc[late, k] * 3.0
        return df if a is None else df[df["sess"] <= a]

    def vix(a=None):
        v = rv(None)
        v.loc[[x > asof for x in v.index]] *= 5.0
        return v if a is None else v[v.index <= a]
    B._bars, B._vix = bars, vix
    try:
        f1 = B.forecast(asof)
    finally:
        B._bars, B._vix = rb, rv
    j0, j1 = json.dumps(f0, sort_keys=True, default=str), json.dumps(f1, sort_keys=True, default=str)
    check("forecast unchanged when the future is corrupted", j0 == j1, f"{j0} != {j1}")
    # walk-forward: corrupt outcomes from 2026-08-01 on -> forecasts made in July 2026 unchanged
    sub = full.loc[D(2024, 6, 1):D(2026, 9, 30)]
    W0 = B.walk_forward(sub)
    cor = sub.copy()
    late = [x >= D(2026, 8, 1) for x in cor.index]
    cor.loc[late, "regime"] = "shock"; cor.loc[late, "rng"] = cor.loc[late, "rng"] * 4; cor.loc[late, "up"] = 1.0
    W1 = B.walk_forward(cor)
    jul = lambda W: W[[D(2026, 7, 1) <= x < D(2026, 7, 31) for x in W["asof"]]][["p_trend", "p_shock", "lr", "pup"]].to_numpy()  # noqa: E731
    a, b = jul(W0), jul(W1)
    check("walk-forward July forecasts ignore later outcomes", a.shape == b.shape and len(a) > 10 and np.allclose(a, b), f"{a.shape} {b.shape}")


def t_hub():
    h = B.build()
    for k in ("id", "title", "asof", "headline", "today", "stats", "score", "levels", "src", "method"):
        check(f"hub has {k}", k in h)
    check("hub id", h["id"] == "intermarket")
    s = json.dumps(h, default=B._json_default)
    check("hub <= 40 KB", len(s.encode()) <= 40 * 1024, str(len(s)))
    check("no email / account-like ids", not re.search(r"[\w.]+@[\w-]+\.\w+|MFFU\w*\d{4,}|\b[A-Z]{2,}\d{6,}\b", s))
    check("score hits <= tries", 0 <= h["score"]["hits"] <= h["score"]["tries"] and h["score"]["tries"] > 500)
    check("today rows k/v/why", all(set(r) >= {"k", "v", "why"} for r in h["today"]))
    check("stats rows k/v/n", all(set(r) >= {"k", "v", "n"} for r in h["stats"]))
    check("levels numbers", all(isinstance(x["price"], float) for x in h["levels"]))
    check("asof ET string", h["asof"].endswith(" ET"))
    p = h["forecast"]["p"]
    check("regime probabilities sum to 1", abs(sum(p.values()) - 1) < 0.01)


def t_grade(full):
    g = G.grade(D(2026, 11, 20), d=full.loc[:D(2026, 11, 20)])
    check("grade made the evening before", g.get("made_asof") == "2026-11-19" and g.get("forecast_for") == "2026-11-20", str(g))
    check("grade booleans", isinstance(g["regime_hit"], bool) and isinstance(g["range_in_band"], bool) and isinstance(g["range_beat_avg20"], bool))
    g2 = G.grade(D(2026, 11, 20))
    check("grade from file == grade from frame", g == g2)


if __name__ == "__main__":
    full = B.daily()
    t_calendar()
    t_no_lookahead(full)
    t_grade(full)
    t_hub()
    print(f"\n{'FAILED: ' + ', '.join(FAILS) if FAILS else 'ALL PASS'}")
    sys.exit(1 if FAILS else 0)
