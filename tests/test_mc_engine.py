"""research/kit/mc.py tests (ASC-027): hand-built paths for the MFFU rules, and the golden: the shared engine reproduces the
12-07 quant portfolio Monte Carlo (research/handoff/2026-12-07/quant/FINAL_REPORT.md section 3) from the committed inputs.

    python -X utf8 -m tests.test_mc_engine        # ~8 s, no market data needed
"""
from __future__ import annotations

import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research"))
from kit import mc  # noqa: E402

FAILS = []
R50, R25 = mc.RULES["builder_50k"], mc.RULES["builder_25k"]
# FINAL_REPORT.md s3 as printed (pass %, fail %, median days to pass, $ per pass, funded $/mo, blown %)
PUBLISHED = {
    "LIT on Builder 50K": [(22, 73, 24, 419, 100, 96), (25, 59, 28, 361, 109, 92), (96, 3, 13, 96, 823, 12), (88, 10, 20, 104, 545, 26)],
    "ATLAS on Builder 25K": [(24, 76, 5, 265, 51, 98), (25, 75, 6, 250, 69, 98), (86, 15, 9, 74, 385, 20), (78, 22, 16, 81, 254, 40)],
    "LIT+ATLAS one Builder 50K": [(30, 71, 5, 311, 130, 98), (29, 71, 9, 320, 153, 97), (93, 7, 6, 98, 814, 18), (90, 10, 13, 102, 548, 26)],
}


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def rules():
    print("-- MFFU rules on hand-built days (risk 20 pts -> stop $41.90 a micro)")
    stop = 20 * 2 + 1.90
    # sizing: min(cap 40, qb, int(0.4 x room 2000 / 41.90) = 19, int(daily 1000 / 41.90) = 23) = 19
    q = mc._qty(R50, 20, 99, 2000, 0.0, R50.room_f)
    check(q == 19, f"eval size = min(40, qb, 0.4 x $2,000 / ${stop:.2f}, $1,000 / ${stop:.2f}) = 19 (got {q})")
    check(mc._qty(R50, 20, 5, 2000, 0.0, R50.room_f) == 5, "the model's own qty caps it (qb 5)")
    check(mc._qty(R50, 20, 99, 2000, -900.0, R50.room_f) == 2, "the soft daily stop caps it: ($1,000 - $900) / $41.90 = 2")
    # a +$160/micro winner x 19 = +$3,040 -> pass on day 1
    st, k = mc.eval_path([[(20, 160.0, 99)]], [0], R50)
    check((st, k) == ("pass", 1), f"one $3,040 day passes the $3,000 target on day 1 ({st}, {k})")
    # a loss through the floor: room 2000, 19 micros x -$110 = -$2,090 <= -$2,000 floor -> fail
    st, k = mc.eval_path([[(20, -110.0, 99)]], [0], R50)
    check(st == "fail", f"-$2,090 day breaks the $2,000 trailing floor -> fail ({st})")
    # soft daily stop: after -$1,000 the rest of the day is not traded (never a fail by itself)
    day = [(20, -60.0, 99), (20, -60.0, 99), (20, 500.0, 99)]
    st, k = mc.eval_path([day], [0], R50)
    check(st == "open", f"daily soft stop pauses the day: -$1,140 then the winner is skipped ({st})")
    # trailing floor stops at +$100: after +$2,888 the floor is +$100 (not +$888), so a -$2,415 day to +$473 does not fail
    up = [(20, 152.0, 99)]          # 19 x 152 = 2,888
    st, k = mc.eval_path([up, [(20, -105.0, 99)]], [0, 1], R50)
    check(st == "open", f"floor locks at start + $100: +$2,888 then -$2,415 (23 micros) leaves +$473 -> still alive ({st})")
    # sizing shrinks with the room: a run of red days ends 'stuck' near the floor (counted as a fail), not a breach
    st, k = mc.eval_path([up, [(20, -45.0, 99)]], [0] + [1] * 9, R50)
    check((st, k) == ("stuck", 10), f"room_f sizing shrinks: 9 red days end stuck within $200 of the floor ({st}, day {k})")
    # funded: the first payout waits for buffer + first_extra ($2,100 + $500) and $250 since; 80% split
    win = [(20, 100.0, 99)]          # 50K funded: min(40, 0.6 x room / 41.90, 1500 / 41.90 = 35, 1000 / 41.90 = 23)
    paid, blown = mc.funded_path([win], [0] * 4, R50)
    check(paid > 0 and not blown, f"funded: steady winners reach a payout (${paid:,.0f} paid after 80%)")
    paid1, _ = mc.funded_path([win], [0] * 1, R50)
    check(paid1 == 0, "funded: no payout before $2,600 sits in the account")


def golden():
    print("-- golden: the 12-07 quant portfolio MC from the shared engine (1,000 paths, 5-day blocks, seed 1)")
    t0 = time.time()
    got = mc.combine_1207()
    secs = time.time() - t0
    want = json.load(open(os.path.join(ROOT, "research", "kit", "golden", "mc_combine_1207.json"), encoding="utf-8"))
    check(got == want, f"identical to scratch:quant/combine/mc_results.json (all 3 portfolios x 4 periods x 6 numbers) in {secs:.1f}s")
    worst = 0.0
    for name, rows in PUBLISHED.items():
        for (pp, fp, md, cpp, fmo, bl), (p, v) in zip(rows, got[name].items()):
            worst = max(worst, abs(v["pass_pct"] - pp), abs(v["fail_pct"] - fp), abs(v["blown_6mo_pct"] - bl))
            check(abs(v["pass_pct"] - pp) <= 2 and abs(v["fail_pct"] - fp) <= 2 and v["med_days"] == md and abs(v["cost_per_pass"] - cpp) <= 1
                  and abs(v["funded_usd_mo"] - fmo) <= 1 and abs(v["blown_6mo_pct"] - bl) <= 2,
                  f"{name} {p}: pass {v['pass_pct']}% / fail {v['fail_pct']}% / {v['med_days']} days / ${v['cost_per_pass']:.0f} per pass / "
                  f"${v['funded_usd_mo']:.0f}/mo / blown {v['blown_6mo_pct']}% = FINAL_REPORT row")
    check(worst <= 2, f"largest gap to the published table {worst:.1f} pts (<= 2)")
    check(secs < 60, f"golden under 60 s ({secs:.1f}s)")


def fresh():
    print("-- fresh re-run through Dec 4 (research/handoff/2026-12-07/fresh, ASC-031 part 1)")
    d = os.path.join(ROOT, "research", "handoff", "2026-12-07", "fresh")
    sys.path.insert(0, d)
    sys.dont_write_bytecode = True
    import run as F
    want = json.load(open(os.path.join(d, "fresh.json"), encoding="utf-8"))
    check(want["data_to"] == "2026-12-04" and want["asof"], "fresh.json: data_to 2026-12-04 + asof")
    t, s, t2, s2 = F.inputs()
    e = __import__("pandas").read_csv(F.EXT_T)
    check(len(e) == 31 and e["day"].max() == "2026-12-04" and set(e["bot"]) == {"lit", "atlas"}, "ext_trades: 31 twin trades to 2026-12-04")
    sess = F.sessions(s2, "2026-07-01", "2026-12-04", ["lit"])
    r = mc.run_periods({"w": mc.day_lists(t2, ["lit"], sess)}, R50, n=F.N, seed=F.SEED)["w"]
    r["sessions"] = len(sess)
    check(r == want["portfolios"]["LIT on Builder 50K"]["new 2026Jul-Dec4"], f"LIT 50K Jul-Dec 4 reproduces: pass {r['pass_pct']}%")
    check(not any(x >= "2026-10-19" and x <= "2026-10-25" for x in map(str, F.sessions(s2, "2026-07-01", "2026-12-04", ["atlas"]))),
          "ATLAS gap sessions (Oct 19-23, no stop sizes) are left out, not zero-filled")


if __name__ == "__main__":
    rules()
    golden()
    fresh()
    print(f"\n{'ALL OK' if not FAILS else str(len(FAILS)) + ' FAILED'}")
    sys.exit(1 if FAILS else 0)
