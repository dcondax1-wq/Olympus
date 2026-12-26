"""s-prop wave 12-26: hand-computed account cases for the eval simulator + its rules match the rules file. No network, under 60 s."""
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "research", "wave26", "s-prop"), ROOT]
try:
    import sim as S
except ModuleNotFoundError as e:                     # numba is a research-only package
    print("SKIP test_w26_s_prop:", e)
    sys.exit(0)

BAD = []


def ok(name, got, want, tol=1e-6):
    good = abs(got - want) <= tol
    print("ok  " if good else "FAIL", name, got, want)
    if not good:
        BAD.append(name)


def one(plan, days, **kw):
    """days = list of lists of (stop $ a micro, result $ a micro, worst open $ a micro)."""
    ptr = np.cumsum([0] + [len(d) for d in days]).astype(np.int64)
    T = np.array([x for d in days for x in d] or [(1, 0, 0)], float).reshape(-1, 3)
    I = np.arange(len(days), dtype=np.int32)[None, :]
    kw = {"ek": 1, "eusd": 250, "fk": 1, "fusd": 250, "one_ticket": 1, **kw}
    return S.go(plan, ((ptr, T), 0, None), I, S.policy(plan, **kw))[0]


W, L = (50.0, 150.0, 0.0), (50.0, -50.0, -50.0)       # 5 micros at $250: +$750 / -$250
# 25K eval: +750 +750 = 1,500 on day 2 = pass
o = one("B25", [[W], [W]])
ok("25K passes on day 2", o[5] * 10 + o[6], 12)
ok("fee only", o[0], -63)
# 4 full losses = -1,000 = the floor -> dead on day 4 (size is cut to the room - 1: 3rd loss leaves 250, 4 micros, -200, room 50 = given up)
o = one("B25", [[L]] * 4, quit_room=60)
ok("4 losses end the eval", o[5] * 10 + o[6], 24)
# open loss: up at the close but the open low is through the floor
o = one("B25", [[(50.0, 100.0, -200.0)]])
ok("open loss breaks the floor", o[5] * 10 + o[6], 21)
# soft day stop: three losses in one day, the third is skipped at -$600? 250 + 250 then 100 left -> 2 micros = -100 -> -600
o = one("B25", [[L, L, L, L]], quit_room=0)
ok("day stop keeps it alive", o[5], 0)
# trailing floor: +750 -> floor -250; then -250 x3 = 0 ; room 250 -> alive ; one more 4 micros -200 -> room 50 -> over
o = one("B25", [[W], [L], [L], [L], [L]], quit_room=60)
ok("floor trails up", o[5] * 10 + o[6], 25)
# funded 25K: +750, +750 = 1,500, day 3 is the first day MFFU pays: 1,500 - 1,100 = 400 -> 320 lands (best day 50%)
o = one("B25", [[W], [W], [(50.0, 0.0, 0.0)]], start_funded=1)
ok("first payout day 3", o[4], 3)
ok("first payout $320 lands", o[1], 320)
# best day over 50% blocks it: 1 day of +2,000 and nothing else
o = one("B25", [[(50.0, 400.0, 0.0)], [(50.0, 0.0, 0.0)], [(50.0, 0.0, 0.0)]], start_funded=1)
ok("best day blocks the payout", o[1], 0)
# Builder eval has no best-day rule: -250 then one day of +2,000 passes
o = one("B25", [[L], [(50.0, 400.0, 0.0)]])
ok("25K passes on one big day after a loss", o[5] * 10 + o[6], 12)
# Rapid eval: 30% best day: 2 x 750 does not pass, needs 750 / 0.3 = 2,500
o = one("R25", [[W], [W], [W]])
ok("Rapid 30% rule holds the pass back", o[5], 0)
o = one("R25", [[W], [W], [W], [W]])
ok("Rapid passes at 3,000 on day 4", o[5] * 10 + o[6], 14)
# Rapid funded: 750 x4 = 3,000, keep 500 above 1,100: pays 90% of 500 on day 3 (2,250 - 1,600 = 650 -> 585), then 750 again -> 750 x .9
o = one("R25", [[W], [W], [W], [W], [W]], start_funded=1)
ok("Rapid pays day 3 then again", o[1], 585 + 0.9 * 1500)
# turns: account 0 takes trades 0, 2; account 1 takes trade 1
a = one("B25", [[W], [L], [W]], turn_n=2, turn_i=0)
ok("turns: account A passes on its own 2 wins", a[5] * 10 + a[6], 13)

# the bot's own sizes: never 0 micros while the account can trade; parity with the real functions is recorded in parity.json
ok("bot takes 1 micro when the stop is over its share", S.bot_eval(100.0, 150.0, 500.0, 0.0, 0.0, 1500.0, 500.0, 20.0), 1)
PAR = json.load(open(os.path.join(ROOT, "research/wave26/s-prop/parity.json"), encoding="utf-8"))
ok("parity: 0 different sizes on record", sum(PAR["different"].values()), 0)
from engine import sizing as Z                       # the bot's real LIT size, a few trades, live (1,000s in parity_lit.py)
CFG = json.load(open(os.path.join(ROOT, "live_model_lit.json"), encoding="utf-8"))["lit_sizing"]
for risk, tgt, room, cum, prof in ((20.0, 100.0, 2000.0, 0.0, 0.0), (55.0, 250.0, 900.0, 0.0, 1200.0), (80.0, 300.0, 350.0, 0.0, -1000.0), (40.0, 180.0, 1500.0, -400.0, 500.0)):
    real = Z.lit_qty(5, {"risk_pts": risk, "tgt_pts": tgt}, CFG, room=room, state={"profit": prof, "cum": cum, "room": room, "session": 10, "days_traded": 5}, learning=None)["qty"]
    ok(f"LIT eval size = the bot's at a {risk:g}-pt stop", S.bot_eval(risk, tgt, room, cum, prof, 3000.0, 1000.0, 40.0, True), real)
    for wk in (1.0, 0.5):
        real = Z.lit_qty(5, {"risk_pts": risk, "tgt_pts": tgt, "size_mult": wk, "wk_m": wk}, {**CFG, "mode": "funded"}, room=room, state={"room": room, "cum": cum, "locked": False}, learning=None)["qty"]
        ok(f"LIT funded size = the bot's, week x{wk:g}", S.bot_funded(risk, tgt, room, cum, 0, .6, 100., 1500., 2000., 1000.0, 40.0, False, wk), real)
# a solved table brings its own size: $250 = 5 micros at $50, whatever the bot would do (this was a bug on 12-26)
Z3, Z4, Z5 = (np.zeros((60, 60, 60), np.int64), np.zeros((60, 60, 60, 1), np.int64), np.zeros((3, 60, 60, 60, 3), np.int64))
tab = {"e": Z3, "f": Z4, "p": Z5, "acts": np.array([250.0]), "G": 50.0}
D1 = np.array([[50.0, 150.0, 0.0, 1, 1, 23.8, 75.0, 0]])
two = S.go("B25", ((np.array([0, 1, 2], np.int64), np.vstack([D1, D1])), 0, None), np.array([[0, 1]], np.int32), tab=tab)[0]
ok("table at $250 passes in 2 wins", two[5] * 10 + two[6], 12)

R = json.load(open(os.path.join(ROOT, "research/lit/mffu_rules.json"), encoding="utf-8"))
P = {k: dict(zip(S.PCOL, v)) for k, v in S.PLANS.items()}
b25, f25 = R["builder_25k"], R["builder_25k"]["funded"]["value"]
ok("25K target", P["B25"]["tgt"], b25["profit_target"]["value"])
ok("25K max loss", P["B25"]["mll"], b25["max_loss"]["value"]["amount"])
ok("25K buffer", P["B25"]["buffer"], f25["buffer"])
ok("25K max request", P["B25"]["pmax"], f25["payout_max"])
ok("25K price", P["B25"]["price"], b25["price"]["value"]["owner_paid"])
ok("50K price", P["B50"]["price"], R["builder_50k"]["eval"]["price"]["value"]["owner_paid"])
ok("50K buffer", P["B50"]["buffer"], R["builder_50k"]["sim_funded"]["buffer"]["value"])
ok("Rapid 25K price", P["R25"]["price"], R["rapid_eod_25k"]["price"]["value"]["owner_paid"])
ok("Rapid 50K target", P["R50"]["tgt"], R["rapid_eod_50k"]["eval"]["value"]["target"])
print("FAILED: " + ", ".join(BAD) if BAD else "ALL OK")
sys.exit(bool(BAD))
