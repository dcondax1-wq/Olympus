"""Discretion plan / grader / scorecard (tools/discretion, owner 2026-12-22 "study discretion"; paper only).
Synthetic 1-minute bars, no network, a few seconds.

    python -X utf8 -m tests.test_discretion_grade
"""
from __future__ import annotations

import contextlib
import copy
import datetime as dt
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools.discretion import grade as G  # noqa: E402
from tools.discretion import plan as P  # noqa: E402
from tools.discretion import scorecard as S  # noqa: E402

TMP = tempfile.mkdtemp(prefix="discretion_test_")
_N = [0]
DAY = "2026-12-21"          # a plain Monday
HALF = "2026-12-24"         # Christmas Eve: halt 13:15 ET


def write_bars(days: dict, base: float = 20000.0) -> str:
    """days = {date: {"HH:MM": (o, h, l, c)}} -> a unique CSV path. Every minute of each session (18:00 the evening before
    -> 16:59, or the halt) is a bar; a minute not given repeats the last close as a flat bar."""
    _N[0] += 1
    path = os.path.join(TMP, f"bars_{_N[0]}.csv")
    rows, price = [], base
    for d in sorted(days):
        day = dt.date.fromisoformat(d)
        spec = days[d].get("bars", days[d]) if isinstance(days[d], dict) else days[d]
        price = days[d].get("base", price) if isinstance(days[d], dict) else price
        halt = G.CAL.early_close(day)
        t = int(P.at_et(day, "18:00").timestamp())
        end_mod = halt if halt is not None else 17 * 60
        t_end = int(dt.datetime(day.year, day.month, day.day, end_mod // 60, end_mod % 60, tzinfo=P.ET).timestamp())
        while t < t_end:
            e = dt.datetime.fromtimestamp(t, P.ET)
            k = f"{e.hour:02d}:{e.minute:02d}"
            o, h, l, c = spec[k] if k in spec else (price, price, price, price)
            price = c
            rows.append(f"{t},{o},{h},{l},{c},10")
            t += 60
    with open(path, "w") as f:
        f.write("time,open,high,low,close,volume\n" + "\n".join(rows) + "\n")
    return path


def day_bars(spec: dict, base: float = 20000.0, date: str = DAY) -> str:
    return write_bars({date: {"bars": spec, "base": base}})


def trade(tid, side, typ, level, frm, until, stop, target):
    return {"id": tid, "side": side, "trigger": {"type": typ, "level": level, "from": frm, "until": until},
            "stop": stop, "target": target, "why": "test"}


def mkplan(trades, date=DAY, bias="long", max_trades=3, rng=(100, 300), written=None):
    return {"date": date, "written_at_et": written or f"{date} 08:00", "read": "test read", "bias": bias,
            "expected_rth_range_pts": list(rng), "max_trades": max_trades, "trades": trades}


def run(plan, bars):
    errs, _ = P.validate(plan)
    assert not errs, errs
    res = G.grade_plan(plan, bars, None, proof=False)
    assert res["status"] == "graded", res
    return res, {t["id"]: t for t in res["trades"]}


class Triggers(unittest.TestCase):
    def test_break_above_to_target(self):
        b = day_bars({"10:00": (20000, 20010.25, 19999, 20008), "10:30": (20008, 20030, 20005, 20029)})
        _, t = run(mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20030)]), b)
        a = t["A"]
        self.assertEqual((a["status"], a["fired_bar_et"], a["entry"], a["exit"], a["exit_reason"], a["exit_bar_et"]),
                         ("filled", "10:00", 20010.25, 20030.0, "target", "10:30"))
        self.assertAlmostEqual(a["pnl_usd"], (20030 - 20010.25) * 2 - 2.90)

    def test_break_needs_one_tick_through(self):
        b = day_bars({"10:00": (20000, 20010, 19999, 20008)})
        _, t = run(mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20030)]), b)
        self.assertEqual(t["A"]["status"], "not_triggered")

    def test_break_below_to_stop(self):
        b = day_bars({"10:00": (20000, 20001, 19989.75, 19992), "10:20": (19992, 20012, 19991, 20011)})
        _, t = run(mkplan([trade("S", "short", "break_below", 19990, "09:30", "12:00", 20010, 19950)], bias="short"), b)
        s = t["S"]
        self.assertEqual((s["entry"], s["exit"], s["exit_reason"]), (19989.75, 20010.0, "stop"))
        self.assertAlmostEqual(s["pnl_usd"], -20.25 * 2 - 2.90)
        self.assertEqual(s["r"], -1.0)

    def test_break_gap_fills_at_open(self):
        b = day_bars({"10:00": (20015, 20016, 20014, 20015)})
        _, t = run(mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20060)]), b)
        self.assertEqual(t["A"]["entry"], 20015.25)

    def test_pullback_long(self):
        b = day_bars({"10:05": (20020, 20021, 19999.5, 20004), "10:20": (20004, 20005, 19979, 19985)}, base=20020)
        _, t = run(mkplan([trade("P", "long", "pullback_to", 20000, "09:30", "12:00", 19980, 20060)]), b)
        p = t["P"]
        self.assertEqual((p["fired_bar_et"], p["entry"], p["exit"], p["exit_reason"]), ("10:05", 20000.25, 19980.0, "stop"))

    def test_pullback_short(self):
        b = day_bars({"10:05": (19980, 20000.5, 19979, 19990), "10:40": (19990, 19991, 19939, 19945)}, base=19980)
        _, t = run(mkplan([trade("P", "short", "pullback_to", 20000, "09:30", "12:00", 20020, 19940)], bias="short"), b)
        p = t["P"]
        self.assertEqual((p["entry"], p["exit"], p["exit_reason"]), (19999.75, 19940.0, "target"))

    def test_pullback_setup_not_met(self):
        b = day_bars({"10:30": (19990, 20001, 19989, 20000)}, base=19990)        # below the level at `from`
        _, t = run(mkplan([trade("P", "long", "pullback_to", 20000, "09:30", "12:00", 19980, 20060)]), b)
        self.assertEqual(t["P"]["status"], "setup_not_met")

    def test_reclaim_above_fires_on_close(self):
        b = day_bars({"10:10": (20015, 20016, 20008, 20009), "10:11": (20009, 20013, 20008.5, 20012)}, base=20015)
        _, t = run(mkplan([trade("R", "long", "reclaim_above", 20010, "09:30", "12:00", 19990, 20100)]), b)
        r = t["R"]
        self.assertEqual((r["fired_bar_et"], r["entry"], r["entry_at"]), ("10:11", 20012.25, "bar close"))
        self.assertEqual((r["exit_reason"], r["exit_bar_et"], r["exit"]), ("flat", "15:54", 20012.0))

    def test_reclaim_same_bar_sweep(self):
        b = day_bars({"10:10": (20015, 20016, 20009, 20012)}, base=20015)
        _, t = run(mkplan([trade("R", "long", "reclaim_above", 20010, "09:30", "12:00", 19990, 20100)]), b)
        self.assertEqual((t["R"]["fired_bar_et"], t["R"]["entry"]), ("10:10", 20012.25))

    def test_reclaim_needs_trade_through(self):
        b = day_bars({}, base=20015)                                            # never below the level
        _, t = run(mkplan([trade("R", "long", "reclaim_above", 20010, "09:30", "12:00", 19990, 20100)]), b)
        self.assertEqual(t["R"]["status"], "not_triggered")

    def test_reclaim_below(self):
        b = day_bars({"10:10": (20005, 20011, 20004, 20012), "10:12": (20012, 20012, 20007, 20008)}, base=20005)
        _, t = run(mkplan([trade("R", "short", "reclaim_below", 20010, "09:30", "12:00", 20030, 19950)], bias="short"), b)
        self.assertEqual((t["R"]["fired_bar_et"], t["R"]["entry"]), ("10:12", 20007.75))

    def test_overnight_window(self):
        b = day_bars({"21:00": (20000, 20010.25, 19999, 20009), "22:00": (20009, 20040, 20008, 20039)})
        pl = mkplan([trade("N", "long", "break_above", 20010, "20:00", "23:00", 19990, 20040)], written="2026-12-20 19:00")
        _, t = run(pl, b)
        self.assertEqual((t["N"]["fired_bar_et"], t["N"]["exit_reason"]), ("21:00", "target"))


class Exits(unittest.TestCase):
    def test_stop_first_when_both_in_one_bar(self):
        b = day_bars({"10:00": (20000, 20010.25, 19999, 20008), "10:05": (20008, 20031, 19989, 20000)})
        _, t = run(mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20030)]), b)
        self.assertEqual((t["A"]["exit_reason"], t["A"]["exit"]), ("stop", 19990.0))

    def test_entry_bar_stop(self):
        b = day_bars({"10:00": (20000, 20011, 19985, 20005)})
        _, t = run(mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20030)]), b)
        a = t["A"]
        self.assertEqual((a["exit_reason"], a["exit_bar_et"], a["exit"], a["points"]), ("stop", "10:00", 19990.0, -20.25))

    def test_entry_bar_target_not_counted(self):
        b = day_bars({"10:00": (20000, 20035, 19999, 20020)})
        _, t = run(mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20030)]), b)
        self.assertEqual((t["A"]["exit_reason"], t["A"]["exit"]), ("flat", 20020.0))

    def test_stop_gap_fills_at_open(self):
        b = day_bars({"10:00": (20000, 20010.25, 19999, 20008), "10:01": (19980, 19985, 19975, 19982)})
        _, t = run(mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20030)]), b)
        self.assertEqual((t["A"]["exit_reason"], t["A"]["exit"]), ("stop", 19980.0))

    def test_flat_at_1555(self):
        b = day_bars({"10:00": (20000, 20010.25, 19999, 20008), "15:54": (20008, 20052, 20007, 20050),
                      "15:55": (20050, 20101, 20049, 20100)})
        _, t = run(mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20200)]), b)
        a = t["A"]
        self.assertEqual((a["exit_reason"], a["exit_bar_et"], a["exit"]), ("flat", "15:54", 20050.0))

    def test_no_entry_after_flat(self):
        b = day_bars({"15:56": (20000, 20011, 19999, 20010)})
        _, t = run(mkplan([trade("A", "long", "break_above", 20010, "15:00", "16:10", 19990, 20200)]), b)
        self.assertEqual(t["A"]["status"], "not_triggered")

    def test_target_already_passed(self):
        b = day_bars({"10:00": (20050, 20052, 20049, 20051)})                  # gaps over the level AND the target
        _, t = run(mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20040)]), b)
        self.assertEqual((t["A"]["exit_reason"], t["A"]["points"], t["A"]["pnl_usd"]), ("target_already_passed", 0.0, -2.9))

    def test_early_close_dec24(self):
        b = day_bars({"10:00": (20000, 20010.25, 19999, 20008), "13:09": (20008, 20041, 20007, 20040),
                      "13:10": (20040, 20091, 20039, 20090)}, date=HALF)
        res, t = run(mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20200)], date=HALF), b)
        self.assertEqual((t["A"]["exit_reason"], t["A"]["exit_bar_et"], t["A"]["exit"]), ("flat", "13:09", 20040.0))
        self.assertEqual((res["data"]["halt_et"], res["data"]["last_entry_et"], res["data"]["flat_et"]), ("13:15", "13:00", "13:10"))
        self.assertEqual(res["session"]["last_bar_et"], "13:14")

    def test_early_close_entry_cut(self):
        b = day_bars({"13:02": (20000, 20011, 19999, 20010)}, date=HALF)
        _, t = run(mkplan([trade("A", "long", "break_above", 20010, "12:00", "13:10", 19990, 20200)], date=HALF), b)
        self.assertEqual(t["A"]["status"], "past_entry_cut")


class OneAtATime(unittest.TestCase):
    def test_max_trades(self):
        b = day_bars({"10:00": (20000, 20010.25, 19999, 20008), "10:30": (20008, 20030, 20005, 20029),
                      "11:00": (20029, 20040.25, 20028, 20039)})
        pl = mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20030),
                     trade("B", "long", "break_above", 20040, "09:30", "12:00", 20020, 20100)], max_trades=1)
        res, t = run(pl, b)
        self.assertEqual((t["A"]["status"], t["B"]["status"]), ("filled", "skipped_max_trades"))
        self.assertEqual(res["summary"]["fills"], 1)

    def test_overlap_skip_then_next(self):
        b = day_bars({"10:00": (20000, 20010.25, 19999, 20008), "10:10": (20008, 20020.25, 20007, 20015),
                      "10:30": (20015, 20030, 20012, 20029), "11:00": (20029, 20040.25, 20028, 20039)})
        pl = mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20030),
                     trade("B", "long", "break_above", 20020, "09:30", "12:00", 20000, 20100),
                     trade("C", "long", "break_above", 20040, "10:45", "12:00", 20020, 20100)])
        _, t = run(pl, b)
        self.assertEqual((t["A"]["status"], t["B"]["status"], t["C"]["status"]), ("filled", "skipped_overlap", "filled"))
        self.assertEqual(t["C"]["fired_bar_et"], "11:00")

    def test_trigger_on_exit_bar_is_skipped(self):
        b = day_bars({"10:00": (20000, 20010.25, 19999, 20008), "10:30": (20008, 20030, 20005, 20029)})
        pl = mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20030),
                     trade("B", "long", "break_above", 20025, "10:15", "12:00", 20000, 20100)])
        _, t = run(pl, b)
        self.assertEqual(t["B"]["status"], "skipped_overlap")

    def test_same_bar_plan_order(self):
        b = day_bars({"10:00": (20000, 20012, 19999, 20008)})
        pl = mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20100),
                     trade("B", "long", "break_above", 20005, "09:30", "12:00", 19990, 20100)])
        _, t = run(pl, b)
        self.assertEqual((t["A"]["status"], t["B"]["status"]), ("filled", "skipped_overlap"))


class DayGrades(unittest.TestCase):
    def test_range_and_bias(self):
        b = day_bars({"09:30": (20000, 20050, 19990, 20040), "15:59": (20040, 20100, 20030, 20080)})
        res, _ = run(mkplan([], rng=(50, 120)), b)
        self.assertEqual((res["session"]["rth_range_pts"], res["range"]["verdict"]), (110.0, "hit"))
        self.assertEqual((res["bias"]["direction"], res["bias"]["verdict"]), ("up", "hit"))
        self.assertEqual(run(mkplan([], bias="short", rng=(200, 300)), b)[0]["range"]["verdict"], "too_high")
        self.assertEqual(run(mkplan([], bias="short", rng=(20, 60)), b)[0]["range"]["verdict"], "too_low")
        self.assertEqual(run(mkplan([], bias="short"), b)[0]["bias"]["verdict"], "miss")
        self.assertEqual(run(mkplan([], bias="neutral"), b)[0]["bias"]["verdict"], "miss")     # +80 of 110 range
        sa = run(mkplan([], bias="stand_aside", max_trades=0), b)[0]
        self.assertEqual((sa["bias"]["verdict"], sa["summary"]["fills"]), ("n/a", 0))

    def test_neutral_hit(self):
        b = day_bars({"09:30": (20000, 20050, 19950, 20040), "15:59": (20040, 20041, 20005, 20010)})
        self.assertEqual(run(mkplan([], bias="neutral"), b)[0]["bias"]["verdict"], "hit")     # +10 of 100 range


class Validation(unittest.TestCase):
    GOOD = mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20030)])

    def errs(self, mutate):
        p = copy.deepcopy(self.GOOD)
        mutate(p)
        return " | ".join(P.validate(p)[0])

    def test_good(self):
        self.assertEqual(P.validate(self.GOOD)[0], [])

    def test_errors(self):
        tr = lambda p: p["trades"][0]  # noqa: E731
        cases = [
            (lambda p: tr(p).update(stop=20020), "stop on the losing side"),
            (lambda p: tr(p).update(target=20000), "stop on the losing side"),
            (lambda p: tr(p)["trigger"].update({"from": "12:00", "until": "11:00"}), "must be before until"),
            (lambda p: tr(p).update(side="short"), "is a long trigger"),
            (lambda p: tr(p)["trigger"].update(type="break_sideways"), "trigger type"),
            (lambda p: tr(p)["trigger"].update(level="20010"), "level must be a number"),
            (lambda p: tr(p)["trigger"].update(level=20010.1), "tick grid"),
            (lambda p: tr(p)["trigger"].update({"from": "17:30"}), "outside the 18:00-16:10"),
            (lambda p: tr(p)["trigger"].update({"until": "16:30"}), "outside the 18:00-16:10"),
            (lambda p: tr(p)["trigger"].update({"from": "9:30"}), "HH:MM"),
            (lambda p: p.update(written_at_et=f"{DAY} 09:45"), "before the 09:30 ET open"),
            (lambda p: (p.update(written_at_et="2026-12-20 20:00"),
                        tr(p)["trigger"].update({"from": "19:00"})), "before the earliest trigger window"),
            (lambda p: p.update(date="2026-12-19"), "weekend"),
            (lambda p: p.update(date="2026-12-25"), "full closure"),
            (lambda p: p.update(bias="stand_aside"), "stand_aside means no trades"),
            (lambda p: p.update(bias="bullish"), "bias"),
            (lambda p: p.update(max_trades=4), "max_trades"),
            (lambda p: p.update(expected_rth_range_pts=[300, 200]), "expected_rth_range_pts"),
            (lambda p: p.update(read=""), "'read'"),
            (lambda p: p.pop("trades"), "missing 'trades'"),
            (lambda p: p["trades"].append(copy.deepcopy(tr(p))), "duplicate id"),
            (lambda p: tr(p).update(why=""), "'why'"),
        ]
        for mut, want in cases:
            with self.subTest(want=want):
                self.assertIn(want, self.errs(mut))


class Cli(unittest.TestCase):
    def setUp(self):
        self.j = tempfile.mkdtemp(dir=TMP)

    def put(self, name, plan):
        p = os.path.join(self.j, name)
        with open(p, "w") as f:
            json.dump(plan, f)
        return p

    def quiet(self, fn, *a):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = fn(*a)
        return rc, out.getvalue()

    def test_not_graded_yet(self):
        bars = write_bars({"2026-12-18": {"bars": {}}})                         # the file ends the session before
        self.put("2026-12-21.plan.json", mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20030)]))
        rc, out = self.quiet(G.main, ["--journal", self.j, "--bars", bars, "--no-proof"])
        self.assertEqual(rc, 0)
        self.assertIn("not graded yet", out)
        self.assertFalse(os.path.exists(os.path.join(self.j, "2026-12-21.result.json")))

    def test_bad_plan_exit_1(self):
        bars = day_bars({})
        bad = mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 20020, 20030)])
        self.put("2026-12-21.plan.json", bad)
        rc, out = self.quiet(G.main, ["2026-12-21", "--journal", self.j, "--bars", bars, "--no-proof"])
        self.assertEqual(rc, 1)
        self.assertIn("BAD PLAN", out)

    def test_scorecard(self):
        bars = write_bars({
            "2026-12-14": {"bars": {"10:00": (20000, 20010.25, 19999, 20008), "10:30": (20008, 20030, 20005, 20029)}},
            "2026-12-15": {"bars": {"10:00": (20000, 20001, 19989.75, 19992), "10:20": (19992, 20012, 19991, 20011)},
                           "base": 20000},
            "2026-12-16": {"bars": {}, "base": 20000}})
        self.put("2026-12-14.plan.json", mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20030)],
                                                date="2026-12-14"))
        self.put("2026-12-15.plan.json", mkplan([trade("S", "short", "break_below", 19990, "09:30", "12:00", 20010, 19950)],
                                                date="2026-12-15", bias="short"))
        self.put("2026-12-16.plan.json", mkplan([], date="2026-12-16", bias="stand_aside", max_trades=0))
        self.put("2026-12-17.plan.json", mkplan([], date="2026-12-17", bias="stand_aside", max_trades=0))   # no bars yet
        self.put("EXAMPLE-2026-12-14.plan.json", mkplan([trade("X", "long", "break_above", 20010, "09:30", "12:00", 19990,
                                                               20030)], date="2026-12-14"))
        rc, out = self.quiet(G.main, ["--journal", self.j, "--bars", bars, "--no-proof"])
        self.assertEqual(rc, 0)
        self.assertIn("2026-12-17: not graded yet", out)
        self.assertFalse(os.path.exists(os.path.join(self.j, "EXAMPLE-2026-12-14.result.json")))
        c = S.collect(self.j, count_unproven=True)
        s = S.stats(c["days"])
        win, loss = (20030 - 20010.25) * 2 - 2.9, -20.25 * 2 - 2.9
        self.assertEqual((s["days"], s["trades"], s["wins"], s["stand_aside"]), (3, 2, 1, 1))
        self.assertAlmostEqual(s["net"], round(win + loss, 2))
        self.assertAlmostEqual(s["pf"], round(win / -loss, 2))
        self.assertAlmostEqual(s["max_dd"], -loss)
        self.assertEqual(c["waiting"], ["2026-12-17"])
        self.assertEqual((s["bias_hits"], s["bias_days"]), (1, 2))              # 12-14 long: RTH up = hit; 12-15 short: RTH up = miss
        strict = S.collect(self.j)                                               # proof not checked -> not counted
        self.assertEqual((len(strict["days"]), len(strict["unproven"])), (0, 3))
        md = os.path.join(self.j, "SC.md")
        rc, out = self.quiet(S.main, ["--journal", self.j, "--out", md, "--count-unproven"])
        self.assertEqual(rc, 0)
        with open(md) as f:
            text = f.read()
        self.assertIn("In plain words", text)
        self.assertIn("Too early to judge", text)
        self.assertIn("No trades", text)


@unittest.skipUnless(shutil.which("git"), "git not installed")
class Proof(unittest.TestCase):
    def test_commit_time(self):
        repo = tempfile.mkdtemp(dir=TMP)
        g = lambda *a, **env: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",  # noqa: E731
                                              "-c", "commit.gpgsign=false", *a], cwd=repo, capture_output=True, text=True,
                                             env={**os.environ, **env}, check=True)
        g("init", "-q")
        pl = mkplan([trade("A", "long", "break_above", 20010, "09:30", "12:00", 19990, 20030)])
        path = os.path.join(repo, f"{DAY}.plan.json")
        with open(path, "w") as f:
            json.dump(pl, f)
        self.assertEqual(G.commit_proof(path, pl)["state"], "not_committed")
        g("add", ".")
        g("commit", "-q", "-m", "plan", GIT_AUTHOR_DATE=f"{DAY}T08:10:00-05:00", GIT_COMMITTER_DATE=f"{DAY}T08:10:00-05:00")
        self.assertEqual(G.commit_proof(path, pl)["state"], "ok")
        with open(path, "a") as f:
            f.write("\n")
        self.assertEqual(G.commit_proof(path, pl)["state"], "changed_after_commit")
        g("commit", "-q", "-am", "edit", GIT_AUTHOR_DATE=f"{DAY}T10:00:00-05:00", GIT_COMMITTER_DATE=f"{DAY}T10:00:00-05:00")
        self.assertEqual(G.commit_proof(path, pl)["state"], "late")
        self.assertEqual(G.commit_proof(os.path.join(TMP, "x.plan.json"), pl)["state"], "no_git")
        with open(os.path.join(repo, "other.txt"), "w") as f:
            f.write("x")
        g("add", ".")
        g("commit", "-q", "-m", "later work", GIT_AUTHOR_DATE=f"{DAY}T11:00:00-05:00", GIT_COMMITTER_DATE=f"{DAY}T11:00:00-05:00")
        shallow = os.path.join(TMP, f"shallow_{os.getpid()}")
        g("clone", "-q", "--depth", "1", f"file://{repo}", shallow)
        st = G.commit_proof(os.path.join(shallow, f"{DAY}.plan.json"), pl)
        self.assertEqual(st["state"], "shallow_history")            # the cut commit's time is not the plan's commit time


class RealExample(unittest.TestCase):
    def test_example_plan_is_valid(self):
        p = os.path.join(ROOT, "research", "discretion", "journal", "EXAMPLE-2026-12-21.plan.json")
        if os.path.exists(p):
            P.load(p)


if __name__ == "__main__":
    try:
        r = unittest.main(verbosity=1, exit=False).result
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    bad = len(r.failures) + len(r.errors)
    print(f"{r.testsRun - bad} passed, {bad} failed")
    sys.exit(1 if bad else 0)
