"""BLITZ graduation: the sound gate "g3" (night-blitz2 2026-12-07, research/handoff/2026-12-07/blitz/REPORT.md), now the default.

    python -X utf8 -m tests.test_blitz_grad_g3        (~30 s)

  a. the switch: default = g3; g1 / g2 by cfg grad_rule
  b. edge test: decided only at exactly 80 / 160 (no peeking); look 1 shelves on mean R (+1 tick) <= 0, look 2 shelves without a
     proven edge (day-block bootstrap PF lower bound, alpha 2.5% a look), a drawdown over 12R shelves at any time
  c. an edge that passes is HELD (never graduated) when: the backtest fails the proof protocol (today: 2021-25), the 95% drawdown at
     1 micro does not fit 80% of the target account's max loss, the Sim trades do not match the model's (coverage < 90%, R off by
     > 0.10R, no model known), or slippage is over 2 ticks; all met -> graduated + ONE Decide card that only asks
  d. the status block / phone words: need 80, bt 0 (cannot graduate), and why a day has 0 trades (rule sat out / lane silent / missed)
  e. on BLITZ's own backtest (day-block resampled): no edge graduates <= 5% (g1 / g2 did ~1 in 5 / 1 in 7), the 2026 edge passes the
     edge test in a real share of runs
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import blitz_grad as G  # noqa: E402

RES = []


def check(name, ok, info=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name}{(': ' + str(info)[:300]) if info != '' and not ok else ''}")
    RES.append(bool(ok))


def trades(rs, stop_pts=75.0, slip=0.5, start=1_800_000_000, day0=dt.date(2027, 1, 4)):
    """Closed Sim trades with R = rs, 2 a day, 1 micro, a `stop_pts` stop (sets the $ per micro), the model twin's R = the same."""
    rpm = (stop_pts + 0.25) * 2 + 1.90
    return [{"id": f"B|{i}", "day": (day0 + dt.timedelta(days=i // 2)).isoformat(), "status": "closed", "filled": 1, "d": 1,
             "pnl": round(r * rpm, 2), "R": r, "p_r": r, "entry_t": start + i * 3600, "fill_px": 20000.0, "stop": 20000.0 - stop_pts,
             "slip_in": slip, "slip_out": 0.0} for i, r in enumerate(rs)]


def model_of(tr):
    return [{"day": t["day"], "entry_t": t["entry_t"], "exit_kind": "time", "r": t["R"]} for t in tr]


def pattern(n, win, loss, every):
    return [loss if i % every == 0 else win for i in range(n)]


def v3(tr, model="same", slip=0.5, mll=2000.0, bt=True):
    return G.verdict_g3(tr, model_of(tr) if model == "same" else model, slip, {"grad_mll": mll}, backtest_ok=bt)


def main() -> int:
    # ---- a
    check("a. default = g3 (sound); g1 / g2 by grad_rule", G.DEFAULT_RULE == "g3" and G.rule_of({}) == "g3" and G.rule_of(None) == "g3"
          and G.rule_of({"grad_rule": "g1"}) == "g1" and G.rule_of({"grad_rule": "g2"}) == "g2")
    check("a. the pre-registered 40-trade gate constants are untouched (tools/blitz_ladder.GATE pin)", G.GATE["n"] == 40 and G.GATE["pf"] == 1.30)

    # ---- b
    good = pattern(80, 0.6, -0.5, 3)                                  # mean +0.23R, PF 2.36
    v = v3(trades(good[:79]))
    check("b. 79 trades: no verdict (no peeking between looks)", v["state"] == "collecting" and v["look"] is None, v["why"])
    v = v3(trades(good))
    check("b. look 1 at 80, a clear edge, everything else met: graduated", v["state"] == "graduated" and v["look"] == 80
          and v["m"]["pf_lb"] > 1.0, (v["why"], v.get("m")))
    v = v3(trades(pattern(80, 0.3, -0.9, 3)))                         # mean -0.105R
    check("b. look 1: mean <= 0 after one more tick -> shelved", v["state"] == "shelved" and v["look"] == 80, v["why"])
    mid = pattern(80, 0.35, -0.6, 3)                                  # ~ +0.03R: no proven edge, not futile
    v = v3(trades(mid))
    check("b. look 1 in between: continue (collecting)", v["state"] == "collecting", v["why"])
    v = v3(trades(mid + pattern(80, 0.35, -0.6, 3)))
    check("b. look 2 at 160 without a proven edge -> shelved (no third look)", v["state"] == "shelved" and v["look"] == 160, v["why"])
    v = v3(trades(mid + pattern(80, 0.8, -0.4, 3)))
    check("b. look 2 at 160 with a proven edge -> graduated", v["state"] == "graduated" and v["look"] == 160, (v["why"], v.get("m")))
    v = v3(trades([-1.0] * 13))
    check("b. drawdown over 12R at any time -> shelved", v["state"] == "shelved" and "12" in v["why"], v["why"])
    a1 = v3(trades(good))
    a2 = v3(trades(good))
    check("b. the bootstrap is deterministic (same trades -> same lower bound)", a1["m"]["pf_lb"] == a2["m"]["pf_lb"], (a1["m"], a2["m"]))

    # ---- c. held, never graduated
    v = v3(trades(good), bt=None)
    check("c. today's backtest fails the proof protocol (2021-25): the edge passes but it is HELD", G.BACKTEST_PROOF["pass"] is False
          and v["state"] == "collecting" and "proof protocol" in v["why"] and "2021-25" in v["why"], v["why"])
    v = v3(trades(good, stop_pts=450.0), mll=1000.0)
    check("c. very wide stops (450 pts = $902 a micro) on a 25K ($1,000 max loss): the 95% drawdown at 1 micro does not fit -> held", v["state"] == "collecting"
          and "does not fit" in v["why"] and v["m"]["fit"] == 0, (v["why"], v.get("m")))
    v = v3(trades(good, stop_pts=450.0), mll=4000.0)
    check("c. the same trades on a bigger max loss fit -> graduated", v["state"] == "graduated" and v["m"]["fit"] >= 1, (v["why"], v.get("m")))
    v = v3(trades(good), model=None)
    check("c. no model ledger known: forward = backtest cannot be checked -> held (fails closed)", v["state"] == "collecting"
          and "do not match" in v["why"], v["why"])
    tr = trades(good)
    extra = [{"day": t["day"], "entry_t": t["entry_t"] + 7, "exit_kind": "stop", "r": -1.0} for t in tr[:20]]
    v = v3(tr, model=model_of(tr) + extra)                            # 100 model trades, 80 filled = 80%
    check("c. 20 of 100 model trades never reached Sim (coverage 80% < 90%) -> held", v["state"] == "collecting"
          and v["m"]["cover"] == 0.8, (v["why"], v.get("m")))
    tr = [{**t, "p_r": t["R"] + 0.2} for t in trades(good)]
    v = v3(tr)
    check("c. the Sim R is 0.2R off the model's on the same trades -> held", v["state"] == "collecting" and v["m"]["dr"] == 0.2, v["why"])
    v = v3(trades(good), slip=2.6)
    check("c. slippage 2.6 ticks > 2: held (plumbing), never shelved by it", v["state"] == "collecting" and "slippage" in v["why"], v["why"])
    tr = trades(good)
    g = G.evaluate(tr, {"grad_mll": 2000.0, "grad_account": "the Builder 50K"}, None, 1_800_000_000, model=model_of(tr))
    check("c. evaluate (default rule, real proof constant): held, no card", g["rule"] == "g3" and g["state"] == "collecting"
          and not g.get("card") and "cannot graduate" not in g["why"], (g["state"], g["why"]))
    real = G.BACKTEST_PROOF["pass"]
    try:
        G.BACKTEST_PROOF["pass"] = True
        g = G.evaluate(tr, {"grad_mll": 2000.0, "grad_account": "the Builder 50K"}, None, 1_800_000_000, model=model_of(tr))
    finally:
        G.BACKTEST_PROOF["pass"] = real
    c = g.get("card") or {}
    check("c. with a passing backtest: graduated + ONE Decide card that only asks (sound gate words, live phrase)",
          g["state"] == "graduated" and c.get("id") == G.DECIDE_ID and c.get("options") == ["yes", "no", "later"]
          and "sound gate" in c.get("why", "") and "live phrase" in c.get("applies", ""), (g["state"], c.get("why")))

    # ---- d. status block + words
    from engine import blitz_lane as BL
    from engine import pc_checklist as CK
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "data"))
        now = 1_796_400_000                                            # 2026-12-04 (a Friday) ~14:20 ET
        day = BL.et_day(now)
        json.dump({"on": True, "account": "Sim101"}, open(os.path.join(td, "data", BL.CFG_NAME), "w"))
        st = {"trades": [], "t": now - 60, "paper": {"eng": {"date": day, "prng": 0.77}, "ledger": []}}
        json.dump(st, open(os.path.join(td, "data", BL.STATE_NAME), "w"))
        json.dump(G.evaluate([], {}, None, now), open(os.path.join(td, "data", "blitz_grad.json"), "w"))
        lt = BL.lane_tiny(td, now=now) or {}
        check("d. bzl: need 80, bt 0 (cannot graduate), today's filter 0.77, 0 model trades, ran 1 min ago, small",
              lt.get("need") == 80 and lt.get("bt") == 0 and lt.get("pr") == 0.77 and lt.get("m") == 0 and lt.get("age") == 1
              and len(json.dumps(lt, separators=(",", ":"))) <= 400, lt)
        pl = CK.pillars({}, None, None, True, bl=lt)
        w = [x for x in pl if x[0] == CK.LANE_LABEL][0][2]
        check("d. phone words: a filtered day says the rule sat out, and the backtest says no", "quiet day: rule sits out" in w
              and "0 of 80 to graduate" in w and "backtest says no" in w and "BLITZ" not in w, w)
        st["paper"] = {"eng": {"date": day, "prng": 1.2}, "ledger": [{"day": day, "entry_t": now - 900}]}
        json.dump(st, open(os.path.join(td, "data", BL.STATE_NAME), "w"))
        w = [x for x in CK.pillars({}, None, None, True, bl=BL.lane_tiny(td, now=now)) if x[0] == CK.LANE_LABEL][0][2]
        check("d. a model trade with no Sim trade and no refusal: '1 model trades missed'", "1 model trades missed" in w, w)
        st["t"] = now - 3600
        json.dump(st, open(os.path.join(td, "data", BL.STATE_NAME), "w"))
        w = [x for x in CK.pillars({}, None, None, True, bl=BL.lane_tiny(td, now=now)) if x[0] == CK.LANE_LABEL][0][2]
        check("d. the lane has not run for 60 min while the bot runs: 'lane silent 60 min'", "lane silent 60 min" in w, w)

    # ---- e. on BLITZ's own backtest
    J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))  # noqa: E731
    bt, rf = J("research/runs/blitz_2026_backtest.json"), J("research/strats_refresh/blitz.json")
    rows = [dict(zip(bt["trade_cols"], r)) for r in bt["trades"]] + [dict(zip(rf["cols"], r)) for r in rf["trades"]]

    def pool(a, b, shift=0.0):
        d = collections.defaultdict(list)
        for t in rows:
            if a <= t["day"] <= b:
                d[t["day"]].append(float(t["r"]) - shift)
        return list(d.values())
    m2125 = float(np.mean([float(t["r"]) for t in rows if t["day"] <= "2025-12-31"]))
    boots = G.GATE3["boots"]
    G.GATE3["boots"] = 300
    try:
        out = {}
        for nm, p in (("2026 edge", pool("2026-01-01", "2026-12-31")), ("no edge", pool("2021-11-01", "2025-12-31", m2125))):
            rng, c = np.random.default_rng(5), collections.Counter()
            for s in range(150):
                rs = []
                while len(rs) < 160:
                    rs.extend(p[rng.integers(len(p))])
                tr = trades(rs[:160], stop_pts=60.0)
                v = G.verdict_g3(tr, model_of(tr), 0.0, {"grad_mll": 2000.0}, backtest_ok=True, seed=s)
                c[v["state"]] += 1
            out[nm] = {k: round(100 * x / 150, 1) for k, x in c.items()}
    finally:
        G.GATE3["boots"] = boots
    check("e. no edge (2021-25 demeaned) graduates <= 5% under g3", out["no edge"].get("graduated", 0) <= 5.0, out)
    check("e. the 2026 edge graduates in a real share of runs (>= 20%)", out["2026 edge"].get("graduated", 0) >= 20.0, out)
    print(f"   replay (150 runs): {out}")

    n_ok = sum(RES)
    print(f"\n{n_ok}/{len(RES)} passed")
    return 0 if n_ok == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
