"""THE PAPER DESK (tools/paper_desk.py, research/paper_desk/). Offline, no orders; part f runs one real lane (~2 s).

  a. the marks: too early / first look / card / failed / stopped, a card mark is read once, both kinds of stop line, a lane's own exam on the way
  b. the log: only finished days from day one on, append only, a changed replay is noted and never rewrites a logged trade, a late day is added once
  c. frozen: an edited mark, file or rule code stops that rule (exit 2) and leaves its log alone; a rule cannot start on days already seen; none can be dropped
  d. a lane that cannot run waits (exit 1) and its days are logged on the next run; --dry writes nothing
  e. the real rules.json: files exist, marks no softer than the measured ones, first run started with zero trades
  f. a real lane replayed: the desk's log equals the lane's own trades, day by day = all at once
  g. nothing here can trade: no engine import, no network, no order words
    python -X utf8 -m tests.test_paper_desk
"""
from __future__ import annotations

import copy
import json
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import paper_desk as D  # noqa: E402

FAILS = []


def ok(cond, what, info=""):
    print(("ok   " if cond else "FAIL ") + what + ("" if cond else f"  {info}"))
    if not cond:
        FAILS.append(what)


def rule(**k):
    return {**dict(id="X", name="x rule", source="s", files=["README.md"], stop=-1000, stop_kind="drop", per_week=5.0, first_look=60, card_at=250, card_pf=1.10, plain="", day_one="2027-01-04"), **k}


T = lambda v: [["2027-01-04", "10:00", "11:00", "long", x] for x in v]  # noqa: E731


def part_a():
    good, bad = [12.0, -10.0] * 125, [10.5, -10.0] * 125
    j = lambda v, **k: D.judge(rule(**k), T(v))  # noqa: E731
    r = j([])
    ok(r["state"] == "RUNNING" and r["trades"] == 0 and r["days_to_first_look"] == 60 and r["days_to_card"] == 250 and r["worst_drop"] == 0, "a no trades: too early, 60 trading days to the first look at 5 a week", r)
    ok(j(good[:59])["state"] == "RUNNING" and j(good[:60])["state"] == "FIRST LOOK" and j(good[:249])["state"] == "FIRST LOOK", "a trade 60 is a look at the fills, not a verdict, up to trade 249")
    ok(j(good)["state"] == "CARD" and j(bad)["state"] == "FAILED", "a trade 250: profit factor 1.20 = card, 1.05 = failed")
    ok(j(bad + [50.0] * 40)["state"] == "FAILED" and j(good + [-5.0] * 60)["state"] == "CARD", "a the card mark is read once: later trades change neither answer")
    r = j([300.0] + [-100.0] * 10 + [900.0] * 5)
    ok(r["state"] == "STOPPED" and r["stop_hit"] == "2027-01-04" and r["worst_drop"] == -1000, "a stop line from the peak: hit stays hit, also after a comeback", r)
    ok(j([300.0] + [-100.0] * 10, stop_kind="below start")["state"] == "RUNNING" and j([-100.0] * 10, stop_kind="below start")["state"] == "STOPPED", "a stop line counted from the start is a different line")
    m = dict(card_at=52, first_look=52, card_net=2500); m.pop("card_pf", None)
    ok(D.judge({**rule(), **m}, T([50.0] * 52))["state"] == "CARD" and D.judge({**rule(), **m}, T([48.0] * 52))["state"] == "FAILED", "a a mark in $ (52 Mondays, +$2,500)")
    need = dict(must=dict(at=130, net=1200))
    ok(j(good, **need)["state"] == "FAILED" and j([20.0, -10.0] * 65, stop=-9e9, **need)["state"] == "FAILED" and j([40.0, -10.0] * 65, **need)["state"] == "FIRST LOOK", "a a lane's own exam on the way must be passed too")
    ok(j([5.0] * 250)["state"] == "CARD", "a no losing trade at all does not divide by zero")


def desk(tmp, rules):
    json.dump({"rules": rules}, open(os.path.join(tmp, "rules.json"), "w"))


def part_bcd():
    tmp = tempfile.mkdtemp(); r = rule(); desk(tmp, [r]); got = lambda t, h="h1", good=True: {"s": {"ok": {"X": good}, "hash": {"X": h}, "trades": {"X": t}}}  # noqa: E731
    t = [["2026-12-30", "10:00", "11:00", "long", 99.0], ["2027-01-04", "10:00", "11:00", "long", 10.0], ["2027-01-04", "12:00", "13:00", "short", -4.0], ["2027-01-05", "10:00", "11:00", "long", 7.0]]
    led = lambda: json.load(open(os.path.join(tmp, "ledger.json")))["rules"].get("X")  # noqa: E731
    go = lambda src, days, new, day="2027-01-06", **k: D.run(root=tmp, sources=src, days=(days, new), today=day, **k)  # noqa: E731
    d, c = go(got(t[:1]), ["2026-12-30"], "2026-12-30", "2026-12-31")
    ok(c == 0 and led()["trades"] == [] and led()["frozen_on"] == "2026-12-31", "b first run freezes the rule; a trade from before day one is not counted")
    d, c = go(got(t), ["2026-12-30", "2027-01-04"], "2027-01-05")
    ok(c == 0 and led()["trades"] == t[1:3] and d["rules"][0]["net"] == 6.0 and d["sessions"] == 1, "b a finished day is logged, the unfinished newest day waits", led())
    chg = copy.deepcopy(t); chg[1][4] = 500.0
    d, c = go(got(chg), ["2027-01-04", "2027-01-05"], "2027-01-05")
    ok(led()["trades"] == t[1:] and led()["differs"] == ["2027-01-04"] and "keeps the first version" in D.table(d), "b a replay that gives another answer for a logged day is noted, never written", led())
    d, c = go(got(t), ["2027-01-04", "2027-01-05"], "2027-01-05")
    ok(led()["trades"] == t[1:] and led()["sessions"] == {"2027-01-04": "2027-01-06", "2027-01-05": "2027-01-06"}, "b the same run again adds nothing")
    late = t + [["2027-01-06", "10:00", "11:00", "long", 1.0], ["2027-01-07", "10:00", "11:00", "long", 2.0]]
    go(got(late), ["2027-01-04", "2027-01-05", "2027-01-07"], "2027-01-07"); go(got(late), ["2027-01-04", "2027-01-05", "2027-01-06", "2027-01-07"], "2027-01-07")
    ok([x[0] for x in led()["trades"]] == ["2027-01-04", "2027-01-04", "2027-01-05", "2027-01-06", "2027-01-07"], "b a day that was finished late is added once, in its place")
    keep = led()
    d, c = go(got(late, h="h2"), ["2027-01-08"], "2027-01-08")
    ok(c == 2 and d["rules"][0]["state"] == "BROKEN" and "code" in d["rules"][0]["why"] and led() == keep, "c edited rule code: exit 2, not scored, the log is left alone", d["rules"][0])
    d, c = go(got(late, good=False), ["2027-01-08"], "2027-01-08")
    ok(c == 2 and d["rules"][0]["state"] == "BROKEN", "c the lane's own frozen check says no: exit 2")
    desk(tmp, [rule(stop=-5000)]); d, c = go(got(late), ["2027-01-08"], "2027-01-08")
    ok(c == 2 and "marks" in d["rules"][0]["why"] and led() == keep, "c a softer stop line after the start: exit 2")
    desk(tmp, [rule(files=["CLAUDE.md"])]); d, c = go(got(late), ["2027-01-08"], "2027-01-08"); ok(c == 2, "c another file behind the rule: exit 2")
    desk(tmp, []); d, c = go({}, ["2027-01-08"], "2027-01-08")
    ok(c == 2 and d["rules"][0]["state"] == "BROKEN" and d["rules"][0]["trades"] == 5, "c a rule taken off the list still shows, with its trades")
    desk(tmp, [r, rule(id="Y", day_one="2027-01-08")]); s = got(late); s["s"]["ok"]["Y"] = True; s["s"]["hash"]["Y"] = "y"; s["s"]["trades"]["Y"] = []
    d, c = go(s, ["2027-01-08"], "2027-01-08"); ok(c == 2 and "already seen" in d["rules"][1]["why"], "c a new rule cannot start on a day that is already in the data")
    desk(tmp, [r]); before = open(os.path.join(tmp, "ledger.json")).read(); keep = led()
    d, c = go({"s": {"error": "no numba"}}, ["2027-01-11"], "2027-01-11")
    ok(c == 1 and d["rules"][0]["state"] == "ERROR" and d["rules"][0]["trades"] == 5 and led() == keep, "d a lane that cannot run: exit 1, numbers kept, the day waits")
    go(got(late + [["2027-01-11", "10:00", "11:00", "long", 3.0]]), ["2027-01-11"], "2027-01-11", dry=True)
    ok(json.loads(open(os.path.join(tmp, "ledger.json")).read())["rules"]["X"] == json.loads(before)["rules"]["X"], "d --dry writes nothing")
    go(got(late + [["2027-01-11", "10:00", "11:00", "long", 3.0]]), ["2027-01-11"], "2027-01-11"); ok(led()["trades"][-1][4] == 3.0, "d the waiting day is logged on the next run")
    p = os.path.join(tmp, "bars.csv")
    with open(p, "w") as fh:                                   # two whole days, one early close, then a day cut at 12:00 (New York winter time = UTC - 5)
        import calendar, datetime as dt
        fh.write("time\n"); day = lambda y, m, d, a, z: [fh.write(f"{calendar.timegm(dt.datetime(y, m, d).timetuple()) + 5 * 3600 + 60 * q}\n") for q in range(a, z, 5)]  # noqa: E731
        day(2027, 1, 4, 570, 960); day(2027, 1, 5, 570, 960); day(2027, 1, 6, 570, 780); day(2027, 1, 7, 570, 720)
    ok(D.finished(p) == (["2027-01-04", "2027-01-05"], "2027-01-07"), "b a short or half-loaded day is not finished", D.finished(p))
    with open(p, "a") as fh:
        for q in (8, 11, 12, 13):
            day(2027, 1, q, 570, 960)
    x = D.finished(p)[0]; ok("2027-01-06" in x and "2027-01-07" not in x, "b an early close counts once five later days exist, not before", x)


def part_e():
    J = json.load(open(os.path.join(D.DESK, "rules.json")))["rules"]; L = json.load(open(os.path.join(D.DESK, "ledger.json")))["rules"]; ids = [r["id"] for r in J]
    ok(set(ids) >= {"NOISE", "BOOK-B", "BOOK-C", "R7", "R1", "MONDAY", "DAY20", "DIP"} and len(ids) == len(set(ids)), "e the eight rules are on the desk", ids)
    ok(all(os.path.isfile(os.path.join(ROOT, f)) for r in J for f in r["files"]), "e every file behind a rule is in the repo")
    ok(all(r["stop"] < 0 and r["day_one"] >= "2026-12-29" for r in J), "e every rule has a stop line and counts from 2026-12-29 or later")
    ok(all((r["card_at"] >= 250 and r["card_pf"] >= 1.10) or r["id"] == "MONDAY" for r in J), "e no card before trade 250 at profit factor 1.10 (Monday: its lane's own exam, one trade a week)")
    O = json.load(open(os.path.join(D.DESK, "odds.json"))); ok(all(O[i]["dead"]["card_pct"] <= 33 for i in ids), "e a rule with no edge gets a card at most 1 time in 3 at every mark", {i: O[i]["dead"]["card_pct"] for i in ids})
    for r in J:
        b = L.get(r["id"]) or {}
        files = {k: v for k, v in D.fingerprint(r, "").items() if k != "code"}; ok(bool(b) and {k: v for k, v in b["frozen"].items() if k != "code"} == files, f"e {r['id']}: marks and files are the frozen ones")
        ok(all(t[0] >= r["day_one"] for t in b.get("trades", [])) and all(d >= r["day_one"] for d in b.get("sessions", {})), f"e {r['id']}: nothing logged from before day one")


def part_f():
    g = D.run_source("noise"); ok("error" not in g and g["ok"]["NOISE"], "f the noise lane runs and its frozen check holds", g.get("error"))
    if "error" in g:
        return
    A = [t for t in g["trades"]["NOISE"] if "2026-11-02" <= t[0] <= "2026-12-22"]; days = [d for d in D.finished()[0] if "2026-11-02" <= d <= "2026-12-22"]
    r = rule(id="NOISE", source="noise", files=["research/noise27/forward.py"], day_one="2026-11-02", stop=-2700); one, two = {}, {}
    D.log_rule(r, g, one, [], "2026-10-30", "x"); D.log_rule(r, g, one, days, "2026-12-22", "x"); D.log_rule(r, g, two, [], "2026-10-30", "x")
    for k in range(1, len(days) + 1):
        D.log_rule(r, g, two, days[:k], days[k - 1], "x")
    ok(len(A) > 20 and one["trades"] == A == two["trades"] and not one["differs"], f"f Nov 2 to Dec 22 replayed: {len(A)} trades, day by day = all at once = the lane's own list")


def part_g():
    s = open(os.path.join(ROOT, "tools", "paper_desk.py"), encoding="utf-8").read() + open(os.path.join(D.DESK, "adapters.py"), encoding="utf-8").read()
    ok(not re.search(r"from engine[ .](?!as)|import (requests|urllib|socket|http)|live_model|ninjatrader|place_order|submit", s, re.I), "g no network, no live model, no order code")


def main():
    part_a(); part_bcd(); part_e(); part_f(); part_g()
    print("ALL OK" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
