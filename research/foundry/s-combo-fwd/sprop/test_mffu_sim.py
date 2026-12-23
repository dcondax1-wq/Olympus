"""Hand-computed cases for mffu_sim.py, plus a check that its numbers match research/lit/mffu_rules.json.
Run: python -X utf8 research/foundry/s-prop/test_mffu_sim.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, HERE)
import mffu_sim as M  # noqa: E402

FAILS = []


def check(name, got, want):
    ok = abs(got - want) < 1e-6 if isinstance(want, (int, float)) and not isinstance(want, bool) else got == want
    print(("ok  " if ok else "FAIL"), name, "got", got, "want", want)
    if not ok:
        FAILS.append(name)


def T(*pnls):
    """one day: trades with no open loss beyond their result"""
    return [(p, min(p, 0.0)) for p in pnls]


# 1. rules file agrees with the specs
R = json.load(open(os.path.join(ROOT, "research", "lit", "mffu_rules.json")))
b50 = R["builder_50k"]
check("B50 eval target", M.B50_EVAL.target, b50["eval"]["profit_target"]["value"])
check("B50 eval mll", M.B50_EVAL.mll, b50["eval"]["max_loss"]["value"]["amount"])
check("B50 eval dll", M.B50_EVAL.dll, b50["eval"]["daily_loss_limit"]["value"]["amount"])
check("B50 eval micros", M.B50_EVAL.micros, b50["eval"]["max_contracts"]["value"]["micros"])
check("B50 eval price", M.B50_EVAL.price, b50["eval"]["price"]["value"]["owner_paid"])
sf = b50["sim_funded"]
check("B50 fund buffer", M.B50_FUND.buffer, sf["buffer"]["value"])
check("B50 fund min", M.B50_FUND.first_min, sf["payout_min"]["value"])
check("B50 fund max", M.B50_FUND.pay_max, sf["payout_max"]["value"])
check("B50 fund split", M.B50_FUND.split, sf["split"]["value"])
check("B50 fund cons", M.B50_FUND.cycle_cons, sf["consistency"]["value"])
b25 = R["builder_25k"]
check("B25 target", M.B25_EVAL.target, b25["profit_target"]["value"])
check("B25 mll", M.B25_EVAL.mll, b25["max_loss"]["value"]["amount"])
check("B25 dll", M.B25_EVAL.dll, b25["daily_loss_limit"]["value"]["amount"])
f25 = b25["funded"]["value"]
for k, v in [("buffer", "buffer"), ("first_min", "payout_min"), ("pay_max", "payout_max"), ("split", "split"),
             ("cycle_cons", "consistency")]:
    check("B25 fund " + k, getattr(M.B25_FUND, k), f25[v])
check("B25 fund dll", M.B25_FUND.dll, f25["daily_loss_limit"])
re_ = R["rapid_eod_25k"]
ev, fu = re_["eval"]["value"], re_["sim_funded"]["value"]
check("R25 target", M.R25_EVAL.target, ev["target"])
check("R25 mll", M.R25_EVAL.mll, ev["mll"])
check("R25 cons", M.R25_EVAL.consistency, ev["consistency"])
check("R25 min days", M.R25_EVAL.min_days, ev["min_days"])
check("R25 dll option", M.R25_EVAL.dll, re_["dll_option"]["value"]["amount"])
check("R25 fund buffer", M.R25_FUND.buffer, fu["buffer"])
check("R25 fund min", M.R25_FUND.first_min, fu["payout_min"])
check("R25 fund since", M.R25_FUND.since_last, fu["next_payout_since"])
check("R25 fund split", M.R25_FUND.split, fu["split"])

# 2. Builder 25K eval: +500 x3 passes on day 3 ($1,500)
a = M.Acct(M.B25_EVAL)
for i in range(3):
    a.day(T(500))
check("B25 pass day 3", a.passed(), True)
a = M.Acct(M.B25_EVAL); a.day(T(500)); a.day(T(500))
check("B25 not yet at 1000", a.passed(), False)

# 3. EOD trailing: +800 close -> floor -200; a -1,000 open loss next day (equity -200) = blown
a = M.Acct(M.B25_EVAL); a.day(T(800))
check("floor after +800", a.floor, -200)
a.day([(300, -1000)])
check("open loss through the floor blows it", a.blown, True)
check("balance stops at the floor", a.bal, -200)
# same dip but only -999 -> survives and books +300
a = M.Acct(M.B25_EVAL); a.day(T(800)); a.day([(300, -999)])
check("-999 open loss survives", a.blown, False)
check("bal 1100", a.bal, 1100)

# 4. the floor never moves intraday and stops at the lock (+100)
a = M.Acct(M.B25_EVAL); a.day(T(1400))
check("floor locked at +100", a.floor, 100)
a = M.Acct(M.B50_EVAL); a.day(T(1500)); a.day(T(-1000))
check("B50 floor stays -500 after a red day", a.floor, -500)

# 5. soft daily loss: B25 -400, -300 (=-700 <= -600), then +900 skipped
a = M.Acct(M.B25_EVAL); p = a.day(T(-400, -300, 900))
check("DLL stops the day at -700", p, -700)
check("DLL not a fail", a.blown, False)

# 6. Rapid eval consistency 30% + 4 days: +1000,+300,+300 = 1600 (best 62%) no; then +1,800 more over 3 days -> 3,400, best 1000 = 29% yes
a = M.Acct(M.R25_EVAL)
for p_ in (1000, 300, 300):
    a.day(T(p_))
check("Rapid: 30% rule blocks", a.passed(), False)
for p_ in (600, 600, 600):
    a.day(T(p_))
check("Rapid: passes at 3,400 with best day 1,000 (29.4%)", a.passed(), True)
a = M.Acct(M.R25_EVAL)
for p_ in (500, 500, 500):
    a.day(T(p_))
check("Rapid: 1,500 in 3 days fails the 4-day minimum", a.passed(), False)
a.day(T(100))
check("Rapid: day 4, 1,600, best 31.25% still blocked", a.passed(), False)
a.day(T(100))
check("Rapid: day 5, 1,700, best 29.4% passes", a.passed(), True)

# 7. Builder 25K funded first payout: 450 x3 = 1,350 on day 3, best day 33% -> $250, owner $200
f = M.Acct(M.B25_FUND)
amts = []
for _ in range(3):
    f.day(T(450)); amts.append(f.payout())
check("B25 funded: nothing day 1-2", amts[:2], [0.0, 0.0])
check("B25 funded: $250 on day 3", amts[2], 250)
check("B25 funded bal after", f.bal, 1100)
# best day > 50% blocks: 1,000 then 400 = 1,400, best 71%
f = M.Acct(M.B25_FUND); f.day(T(1000)); f.payout(); f.day(T(400)); f.payout(); f.day(T(0)); x = f.payout()
check("B25 funded: 50% rule blocks", x, 0)
# 48h: one +1,500 day then two quiet days with a trade each (+0)
f = M.Acct(M.B25_FUND); f.day(T(700)); f.payout(); f.day(T(700)); y = f.payout()
check("B25 funded: day 2 too early (48 h)", y, 0)
f.day(T(0)); z = f.payout()
check("B25 funded: day 3 pays min(1000, 1400-1100) = 300", z, 300)
# cap at $1,000 and later payouts wait for $2,100
f = M.Acct(M.B25_FUND)
for _ in range(5):
    f.day(T(600)); f.payout()
# day 3 bal 1800 -> pays min(1000, 700) = 700
check("B25 funded: day 3 at 1,800 pays 700", f.payouts[0], 700)
f = M.Acct(M.B25_FUND); f.day(T(900)); f.day(T(900)); f.day(T(900)); c1 = f.payout()
check("B25 funded: first capped at $1,000 (2,700 - 1,100 = 1,600 avail)", c1, 1000)
# Builder stops after payout #4
f = M.Acct(M.B25_FUND)
for _ in range(40):
    f.day(T(500)); f.payout()
check("B25 funded closes after 4 payouts", len(f.payouts), 4)
check("B25 funded done", f.done, True)

# 8. Rapid funded: first request day 2+, at profit - 1,600 >= 500 (2,100), amount = profit - 1,600
f = M.Acct(M.R25_FUND); f.day(T(2200)); a1 = f.payout(); f.day(T(0)); a2 = f.payout()
check("Rapid funded: day 1 too early", a1, 0)
check("Rapid funded: day 2 pays 600", a2, 600)
check("Rapid funded: bal 1,600 after", f.bal, 1600)
f.day(T(400)); a3 = f.payout()
check("Rapid funded: +400 -> 2,000: avail 400 < 500, none", a3, 0)
f.day(T(200)); a4 = f.payout()
check("Rapid funded: 2,200 -> pays 600", a4, 600)

# 9. chain: eval passes day 3, activation day, funded pays on its day 3 -> first pay on day 3 + 1 + 3 = 7
days = iter([T(500)] * 3 + [T(0)] + [T(450)] * 200)
o = M.run_chain(days, M.B25_EVAL, M.B25_FUND)
check("chain pass day", o["pass_day"], 3)
check("chain first pay day", o["first_pay_day"], 7)
check("chain owner $ (4 payouts: 250, 1000, 1000, 1000 x 0.8)", o["owner_usd"], 0.8 * (250 + 1000 + 1000 + 1000))

print("\n%d failed" % len(FAILS) if FAILS else "\nall ok")
sys.exit(1 if FAILS else 0)
