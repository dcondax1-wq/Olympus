"""BLITZ graduation: the pre-registered 2-look gate "g2" (research/blitzlab-2026-12-02 RESULT.md section 3) behind a switch that
defaults to the OLD 40-trade rule (the owner decides: "use the new BLITZ rule").

    python -X utf8 -m tests.test_blitz_grad_g2        (~20 s: the 4,000-run replay x 2 markets)

  a. the switch: night-blitz2 2026-12-07 the default is the sound rule "g3" (tests/test_blitz_grad_g3); "g1" (n 40, PF 1.30 checked
     after every trade) and "g2" stay selectable by cfg grad_rule
  b. g2 on made-up streams: look 1 at exactly 80 (graduate mean >= +0.12R and PF >= 1.30; shelve mean <= -0.05R), look 2 at
     exactly 160 (graduate mean >= +0.08R and PF >= 1.20, else shelve), DD > 12R shelves any time, nothing decided between looks,
     slippage over budget holds a graduation (plumbing; never shelves by itself)
  c. the research replay (gate_design.py design B, seed 3, 4,000 day-block resampled runs): the 2026 edge graduates 86.6%,
     no edge 15.8% (RESULT.md: 87% / 16%)
  d. a graduation / shelving under one rule is not carried over to the other rule
"""
from __future__ import annotations

import collections
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import blitz_grad as G  # noqa: E402

RES = []
G1 = {"grad_rule": "g1"}


def check(name, ok, info=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name}{(': ' + str(info)[:300]) if info != '' and not ok else ''}")
    RES.append(bool(ok))


def trades(rs, slip=0.5, start=1_800_000_000):
    """Closed Sim trades with R = rs (pnl = R x $150), 2 a day."""
    import datetime as dt
    d0 = dt.date(2027, 1, 4)
    return [{"id": f"B|{i}", "day": (d0 + dt.timedelta(days=i // 2)).isoformat(), "status": "closed", "filled": 1, "pnl": round(r * 150, 2),
             "R": r, "entry_t": start + i * 3600, "slip_in": slip, "slip_out": 0.0} for i, r in enumerate(rs)]


def pattern(n, win, loss, every):
    return [loss if i % every == 0 else win for i in range(n)]


# ---- the research replay (research/blitzlab-2026-12-02/gate_design.py, design B), scored by G.verdict_g2
def _pools():
    J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))  # noqa: E731
    st, rf = J("research/runs/blitz_2026_backtest.json"), J("research/strats_refresh/blitz.json")
    BL = [dict(zip(st["trade_cols"], r)) for r in st["trades"]] + [dict(zip(rf["cols"], r)) for r in rf["trades"]]

    def pool(a, b, shift=0.0):
        d = collections.defaultdict(list)
        for t in BL:
            if a <= t["day"] <= b:
                d[t["day"]].append(float(t["r"]) - shift)
        return [np.array(v) for v in d.values()]
    y2125 = pool("2021-11-01", "2025-12-31")
    m2125 = float(np.mean(np.concatenate(y2125)))
    return {"2026 edge": pool("2026-01-01", "2026-11-26"), "no edge": pool("2021-11-01", "2025-12-31", m2125)}


def _stream(p, rng, n):
    out = []
    while sum(len(x) for x in out) < n:
        out.append(p[rng.integers(len(p))])
    return np.concatenate(out)[:n]


def replay(p, sims=4000, seed=3) -> dict:
    rng, c = np.random.default_rng(seed), collections.Counter()
    for _ in range(sims):
        r = _stream(p, rng, G.GATE2["looks"][-1])
        c[G.verdict_g2([float(x) for x in r], slip=0.0)["state"]] += 1
    return {k: round(100 * v / sims, 1) for k, v in c.items()}


def main() -> int:
    # ---- a. the switch
    check("a. default = the sound rule g3 (night-blitz2); g1 / g2 by grad_rule", G.DEFAULT_RULE == "g3" and G.rule_of({}) == "g3"
          and G.rule_of(None) == "g3" and G.rule_of(G1) == "g1")
    check("a. cfg grad_rule g2 = the 2-look rule; anything else = the default", G.rule_of({"grad_rule": "g2"}) == "g2"
          and G.rule_of({"grad_rule": "new?"}) == "g3")
    good42 = trades(pattern(42, 1.0, -0.93, 3))
    g = G.evaluate(good42, G1, None, 1_800_000_000)
    check("a. old rule unchanged: 42 good trades graduate", g["state"] == "graduated" and g.get("rule") == "g1", (g["state"], g.get("rule")))
    g = G.evaluate(good42, {"grad_rule": "g2"}, None, 1_800_000_000)
    check("a. new rule: the same 42 trades are still collecting (first look at 80)", g["state"] == "collecting" and g["rule"] == "g2"
          and "80" in g["why"], (g["state"], g["why"]))
    check("a. the status block shows the next look (need 80) under g2, 40 under the old rule",
          G.tiny(g)["need"] == 80 and G.tiny(G.evaluate(good42, G1, None))["need"] == 40, (G.tiny(g), G.tiny(G.evaluate(good42, G1, None))))

    # ---- b. g2 on made-up streams
    v = G.verdict_g2(pattern(80, 0.5, -0.4, 3), slip=0.5)        # mean (53 x 0.5 - 27 x 0.4) / 80 = +0.196R, PF 2.45
    check("b. look 1 at 80: mean +0.20R, PF 2.45 -> graduated", v["state"] == "graduated" and v["look"] == 80, v)
    v = G.verdict_g2(pattern(79, 0.5, -0.4, 3), slip=0.5)
    check("b. 79 trades: no verdict yet (no peeking between looks)", v["state"] == "collecting", v)
    v = G.verdict_g2(pattern(80, 0.3, -0.9, 3), slip=0.5)        # mean (53 x 0.3 - 27 x 0.9) / 80 = -0.105R
    check("b. look 1: mean -0.105R <= -0.05R -> shelved", v["state"] == "shelved", v)
    mid = pattern(80, 0.3, -0.5, 3)                              # mean (15.9 - 13.5) / 80 = +0.03R: continue
    v = G.verdict_g2(mid + pattern(60, 0.6, -0.4, 3), slip=0.5)
    check("b. look 1 in between (+0.03R): continue; 140 trades = still collecting", v["state"] == "collecting", v)
    v = G.verdict_g2(mid + pattern(80, 0.6, -0.4, 3), slip=0.5)  # 160: mean ~ +0.11R, PF ~ 1.6
    check("b. look 2 at 160: mean >= +0.08R and PF >= 1.20 -> graduated", v["state"] == "graduated" and v["look"] == 160, v)
    v = G.verdict_g2(mid + pattern(80, 0.3, -0.5, 3), slip=0.5)
    check("b. look 2 at 160: +0.03R -> shelved (no third look)", v["state"] == "shelved" and v["look"] == 160, v)
    v = G.verdict_g2([-1.0] * 13, slip=0.5)
    check("b. drawdown over 12R at any time (13 losers) -> shelved", v["state"] == "shelved" and "12" in v["why"], v)
    v = G.verdict_g2(pattern(80, 0.5, -0.4, 3), slip=2.6)
    check("b. look 1 passes but slippage 2.6 ticks > 2: held (collecting, plumbing), never shelved by slippage",
          v["state"] == "collecting" and "slippage" in v["why"], v)
    g = G.evaluate(trades(pattern(80, 0.5, -0.4, 3)), {"grad_rule": "g2", "grad_account": "the Rapid EOD 25K"}, None, 1_800_000_000)
    c = g.get("card") or {}
    check("b. evaluate under g2: graduated at look 1 + ONE Decide card (asks only)", g["state"] == "graduated" and c.get("id") == G.DECIDE_ID
          and c.get("options") == ["yes", "no", "later"] and "80" in c.get("why", ""), (g["state"], c.get("why")))
    check("b. the card still says a yes changes nothing by itself + the typed live phrase", "changes nothing" in c.get("impact", "")
          and "live phrase" in c.get("applies", ""), c.get("applies"))

    # ---- c. the research replay
    P = _pools()
    a, n = replay(P["2026 edge"]), replay(P["no edge"])
    check("c. replay: the 2026 edge graduates 86.6% (RESULT.md 87%)", abs(a.get("graduated", 0) - 86.6) <= 0.05, a)
    check("c. replay: no edge graduates 15.8% (RESULT.md 16%)", abs(n.get("graduated", 0) - 15.8) <= 0.05, n)
    print(f"   replay: 2026 edge {a}, no edge {n}")

    # ---- d. no carry-over between rules
    prev = G.evaluate(good42, G1, None, 1_800_000_000)
    g = G.evaluate(good42, {"grad_rule": "g2"}, prev, 1_800_100_000)
    check("d. an old-rule graduation is not carried into g2 (re-scored on g2's looks)", g["state"] == "collecting" and not g.get("card"),
          (g["state"], g.get("rule")))
    g2 = G.evaluate(good42, {"grad_rule": "g2"}, g, 1_800_200_000)
    g3 = G.evaluate(trades(pattern(80, 0.5, -0.4, 3)), {"grad_rule": "g2"}, g2, 1_800_300_000)
    g4 = G.evaluate(trades(pattern(80, 0.5, -0.4, 3) + [-1.0] * 13), {"grad_rule": "g2"}, g3, 1_800_400_000)
    check("d. a g2 graduation is kept once reached (pre-registered)", g3["state"] == "graduated" and g4["state"] == "graduated", g4["state"])

    # red team 2026-12-02 (lead): g1 shelved -> switch to g2 -> back to g1 + 40 winners must stay SHELVED (a reached state is kept per rule)
    bad16 = trades(pattern(16, 0.4, -0.93, 2))                       # PF < 0.90 after 15 trades: the old rule shelves
    s1 = G.evaluate(bad16, G1, None, 1_800_000_000)
    s2 = G.evaluate(bad16, {"grad_rule": "g2"}, s1, 1_800_100_000)
    s3 = G.evaluate(bad16 + trades(pattern(60, 1.0, -0.3, 5), start=1_900_000_000), G1, s2, 1_800_200_000)
    check("d. repro: g1 shelved -> g2 (collecting) -> back to g1 + winners: still SHELVED, no card",
          s1["state"] == "shelved" and s2["state"] == "collecting" and s3["state"] == "shelved" and not s3.get("card"),
          (s1["state"], s2["state"], s3["state"]))
    gg = G.evaluate(trades(pattern(80, 0.5, -0.4, 3)), {"grad_rule": "g2"}, None, 1_800_000_000)
    gb = G.evaluate(trades(pattern(80, 0.5, -0.4, 3)), G1, gg, 1_800_100_000)
    gc = G.evaluate(trades(pattern(80, 0.5, -0.4, 3)), {"grad_rule": "g2"}, gb, 1_800_200_000)
    check("d. a g2 graduation survives a round trip through g1 (card kept)", gc["state"] == "graduated" and gc.get("card")
          and gc.get("since") == gg.get("since"), (gb["state"], gc["state"]))

    # D7 re-RT: a damaged file (by_rule not a dict, or its entries not dicts) never raises: the tracker keeps scoring
    for bad in ([1, 2], "x", 7, {"g1": "shelved", "g2": [1]}, {"g1": None}):
        try:
            gx = G.evaluate(good42, G1, {"state": "collecting", "rule": "g1", "by_rule": bad}, 1_800_000_000)
            ok_ = gx["state"] == "graduated"
        except Exception as e:  # noqa: BLE001
            ok_, gx = False, f"{e.__class__.__name__}: {e}"
        check(f"d. by_rule = {bad!r} in the saved file: no error, scored normally", ok_, gx if not ok_ else "")

    try:
        gx = G.evaluate(good42, G1, {"state": "shelved", "rule": ["g1"], "by_rule": []}, 1_800_000_000)
        ok_ = gx["state"] == "shelved"
    except Exception as e:  # noqa: BLE001
        ok_, gx = False, f"{e.__class__.__name__}: {e}"
    check("d. a damaged rule value in the saved file: no error (an old-format shelving still kept)", ok_, gx if not ok_ else "")

    n_ok = sum(RES)
    print(f"\n{n_ok}/{len(RES)} passed")
    return 0 if n_ok == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
