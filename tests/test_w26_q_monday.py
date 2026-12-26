"""Lane q-monday (wave 12-26): the keep-alive day Mon 2026-12-28 on the real LiveBot against a simulated NinjaTrader.
Runs on the engine AS IT IS. A bot that comes up at 15:46 leaves an account on its last day without a trade and says nothing: that
finding is recorded here (FOUND) until research/wave26/q-monday/engine.patch lands, when the same scenario must end well.
Run: python -X utf8 -m tests.test_w26_q_monday      (simulation only, no network)"""
import datetime as dt
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine import keepalive as K  # noqa: E402
from tools import rehearse_monday as M  # noqa: E402

BAD = []


def check(name, ok, detail=""):
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f" -> {str(detail)[:400]}"), flush=True)
    if not ok:
        BAD.append(name)


def main() -> int:
    for k, d in M.LAST_FILL.items():
        p = K.plan(d, M.at(11))
        check(f"{M.NAME[k]}: last fill {d} -> acts Mon 12-28, MFFU's last day {p['hard']}", p["due"] and p["act_day"] == M.DAY
              and (p["hard"] == M.DAY) == (k in M.HARD_MONDAY), p)
    p = K.plan(M.DAY, M.at(11, day="2026-12-29"))
    check("after Monday: the next one is Thu 12-31 15:33 ET, last day Mon 01-04", p["act_day"] == "2026-12-31" and p["hard"] == "2027-01-04"
          and K.window("2026-12-31") == K.FULL_WINDOW, p)
    check("no big release near Monday's window", K.news_block(M.at(15, 33)) is None and K.news_block(M.at(15, 47)) is None)
    check("the window holds five trades one after the other, with room for two retries",
          sum(K.fits(M.at(15, 33) + i * 120) and K.in_window(M.at(15, 33) + i * 120) for i in range(12)) >= 7)
    from tools import run_everything as R
    off = ["2026-12-26", "2026-12-27"]
    down = {"t": M.at(10, 55), "pc": {"running": False}, "reporter": {"server": False, "nt": False, "market_open": True, "problems": ["bot_down"]}}
    a, b = (R.check(x, M.at(11), off_days=off, hide=(), code={})["next"] for x in (None, down))
    c = R.check(None, M.at(11, day="2026-12-30"), off_days=off, hide=(), code={})["next"]
    check("Monday's checklist (PC silent, or on with the bot down) names START_BOT.bat, not BOTS_BACK; on other days unchanged",
          "double-click START_BOT.bat" in a and "double-click START_BOT.bat" in b and c == R.CLICK["pc"], (a, b, c))
    r = M.run_one("late_1532")
    check("bot up at 15:32: 5 of 5 kept alive, one at a time, flat, the pause lets no strategy through",
          len(r["alive"]) == 5 and r["most_open"] == 1 and not r["open_end"] and not r["working_end"] and not r["strategy_entries"]
          and not r["hedges"] and not r["errors"] and not r["bad_lines"], r["rows"])
    r = M.run_one("late_1546")
    fixed = hasattr(K, "_missed")
    if fixed:
        check("bot up at 15:46 (patch landed): the two last-day accounts go first, the others are told by phone", r["ok"], (r["alive"], r["untold"]))
    else:
        check("FOUND, still open: bot up at 15:46 leaves the Rapid EOD 25K (last day TODAY) without a trade and without a word",
              "rapid" not in r["alive"] and "rapid" in r["untold"] and "lit" in r["alive"], (r["alive"], r["untold"]))
        ok = subprocess.run(["git", "-C", ROOT, "apply", "--check", *M.PATCHES], capture_output=True, text=True)
        check("the proposed patches still apply cleanly to this engine", ok.returncode == 0, ok.stderr)
    print(f"{'FAILED: ' + '; '.join(BAD) if BAD else 'all passed'} ({dt.datetime.now():%H:%M})")
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
