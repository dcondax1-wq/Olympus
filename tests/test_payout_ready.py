"""wave-mffurules 2026-12-02: Payout readiness in the status post (engine/payout_ready) + the max-loss floor backstop guard
(engine/guards.floor_problem). The 12-02 numbers: 50K eval $921 from passing, 25K #2 $618, ATLAS funded +$883 (first payout at
MFFU's minimum: $250 at $1,350 profit -> $467 to go).

  a. the readiness rules = the bot's rule tables (engine/funded_life.PLANS, engine/rapid.PLANS, engine/multi_account.PRESETS)
  b. eval rows: $ to pass, floor, soft daily loss left, max micros, 7-day rule; Rapid: 4 days + best day 30%
  c. funded rows: Builder first-at-min / max plan, consistency only when it still binds, first request date, ready -> REQUEST,
     payout #4 = the LAST, 4 taken = do NOT take #5; Rapid funded: buffer + cushion, news ban
  d. levels (the closest limit) + the worst account first
  e. tools/pc_report.full: "pr" after the NinjaTrader overlay (NinjaTrader's profit), an ext block, no broker ids, cut keeps the lines
  f. guards: floor_problem + entry_problems (eval room / no room / normal mode / switch off)
Run: python -X utf8 -m tests.test_payout_ready
"""
from __future__ import annotations

import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import payout_ready as PR  # noqa: E402
from engine import guards as G  # noqa: E402

RES = []
NOW = 1_796_220_000           # 2026-12-02 ~ 08:00 ET
TODAY = "2026-12-02"


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {str(info)[:600]}"))


def rules_case():
    from engine import funded_life as FL, rapid as RP, multi_account as MA
    for k in ("builder50k", "builder25k"):
        R, P = PR.rules(k, True), FL.PLANS[k]
        check(f"a. {k} funded = funded_life.PLANS (buffer, min, max, 50%, 2 days, dll, micros)",
              all(R[x] == P[x] for x in ("buffer", "pay_min", "pay_max", "cons", "cycle_days", "dll", "max_micros", "mll")), (R, P))
    for k, pk in (("rapid25k", "mffu_rapid_eod_25k"), ("rapid50k", "mffu_rapid_eod_50k")):
        R, P = PR.RAPID[k], RP.PLANS[pk]
        check(f"a. {k} = engine/rapid.PLANS (buffer, cushion, since, target)", R["buffer"] == P["buffer"] and R["cushion"] == P["cushion"]
              and R["since"] == P["since"] and R["target"] == P["target"], (R, P))
        mr = MA.PRESETS[pk]["rules"]
        check(f"a. {k} = multi_account preset (dll, micros, best day, 4 days)", R["dll"] == mr["dll"] and R["max_micros"] == mr["max_micros"]
              and R["cons"] == mr["best_day"] and R["min_days"] == mr["min_days"], (R, mr))
    for k, pk in (("builder50k", "mffu_builder_50k"), ("builder25k", "mffu_builder_25k")):
        mr = MA.PRESETS[pk]["rules"]
        R = PR.rules(k, False)
        check(f"a. {k} eval = multi_account preset (target, dll, micros, no consistency)", R["target"] == mr["target"] and R["dll"] == mr["dll"]
              and R["max_micros"] == mr["max_micros"] and R["cons"] is None, (R, mr))
    check("a. plan_key: words + start", PR.plan_key("Builder 50K", None, 50000) == "builder50k" and PR.plan_key("Builder 25K", None, 25000) ==
          "builder25k" and PR.plan_key("Rapid EOD 25K", None, 25000) == "rapid25k" and PR.plan_key("Rapid EOD", None, 50000) == "rapid50k"
          and PR.plan_key(None, None, None) == "builder50k")
    check("a. Rapid funded: no consistency, no min days", PR.rules("rapid25k", True)["cons"] is None and PR.rules("rapid25k", True)["min_days"] is None)


def ev(**kw):
    base = {"start_balance": 50000.0, "balance": 52079.0, "profit": 2079.0, "to_target": 921.0, "floor": 50079.0, "room": 2000.0,
            "mll": 2000.0, "dll": 1000.0, "today": 0.0}
    return {**base, **kw}


def eval_case():
    r = PR.row("Zlarior 50K", False, "builder50k", ev(), {"td": 8}, {"left": 6}, src="nt", today=TODAY)
    check("b. 50K eval: $921 to pass, floor $2,000, day loss $1,000 left, 40 micros, 6 days", r["ps"] == 921 and r["rm"] == 2000
          and r["dl"] == [1000, 1000] and r["mc"] == 40 and r["ia"] == 6 and r["lv"] == "ok" and "$921 to pass" in r["ln"], r)
    r = PR.row("Zlarior 25K #2", False, "builder25k", ev(start_balance=25000.0, balance=25882.0, profit=882.0, to_target=618.0,
                                                          room=1000.0, mll=1000.0, dll=None, today=-120.0), {}, {"left": 2}, today=TODAY)
    check("b. 25K #2: $618 to pass, the 25K's $600 daily loss ($480 left after -$120), 20 micros, 2 days = warn",
          r["ps"] == 618 and r["dl"] == [480, 600] and r["mc"] == 20 and r["lv"] == "warn", r)
    r = PR.row("x", False, "builder25k", ev(start_balance=25000.0, balance=25300.0, profit=300.0, to_target=None, room=200.0, mll=1000.0,
                                            dll=600.0, today=-650.0), {}, {"left": 5}, today=TODAY)
    check("b. no to_target: from the profit ($1,200); day loss used up = PAUSED + bad; room $200 of $1,000 = bad",
          r["ps"] == 1200 and r["dl"][0] == -50 and "PAUSED" in r["ln"] and r["lv"] == "bad", r)
    r = PR.row("Rapid EOD 25K", False, "rapid25k", ev(start_balance=25000.0, balance=25900.0, profit=900.0, to_target=600.0, room=1000.0,
                                                      mll=1000.0, dll=500.0, today=0.0), {"td": 2, "bd": ["2026-12-01", 600]}, {"left": 7}, today=TODAY)
    check("b. Rapid eval: 2 of 4 days, best day $600 = 40% of the $1,500 target (max 30%): $500 more profit, warn",
          r["dy"] == [2, 4] and r["bd"] == [40, 30] and "$500 more profit" in r["ln"] and "2 of 4 trading days" in r["ln"] and r["lv"] == "warn", r)
    r = PR.row("x", False, "builder50k", ev(to_target=0.0), {}, None, today=TODAY)
    check("b. target reached: PASSED; no 7-day row = no ia", "PASSED" in r["ln"] and "ia" not in r, r)


def fcard(profit, room=783.0, today=0.0):
    return {"balance": 25000.0 + profit, "profit": profit, "floor": 25100.0, "room": room, "mll": 1000.0, "today_pnl": today, "status": "funded"}


def funded_case():
    f = {"cp": 600, "bd": 514, "cd": 3, "ef": "2026-11-28", "pn": 0, "st": "building", "fm": 1}
    r = PR.row("ATLAS 25K funded", True, "builder25k", fcard(883.0), {"f": f}, {"left": 7}, src="nt", today=TODAY)
    check("c. ATLAS +$883 (NinjaTrader): payout #1 = $250 at $1,350, $467 to go; MFFU pays nothing yet",
          r["nx"] == 467 and r["pa"] == 0 and r["pn"] == 0 and "payout #1 ($250, MFFU minimum) at $1,350 profit: $467 to go" in r["ln"], r)
    check("c. no payout yet + NinjaTrader: the cycle = NinjaTrader's profit (best day 58% of $883, not of the book's $600)",
          r["bd"] == [58, 50], r)
    check("c. consistency left out while making the $467 fixes it too ($514 <= 50% of $1,350)", "best day" not in r["ln"], r["ln"])
    r = PR.row("ATLAS", True, "builder25k", fcard(1400.0, room=1300.0), {"f": {**f, "bd": 900, "cp": 1400}}, None, src="nt", today=TODAY)
    check("c. best day $900 of $1,400 (64%): $400 more profit on other days, still binding at the line -> shown, no request",
          r["nx"] == 0 and r["pa"] == 0 and "$400 more profit on other days" in r["ln"] and "REQUEST" not in r["ln"], r)
    r = PR.row("ATLAS", True, "builder25k", fcard(1400.0, room=1300.0), {"f": {**f, "bd": 500, "cp": 1400, "st": "ready"}}, None, src="nt",
               today=TODAY)
    check("c. ready: MFFU pays $300 above the $1,100 buffer -> REQUEST $300 after the close", r["pa"] == 300 and "REQUEST $300" in r["ln"], r)
    r = PR.row("ATLAS", True, "builder25k", fcard(1400.0), {"f": {**f, "bd": 500, "cp": 1400, "ef": "2026-12-04"}}, None, src="nt", today=TODAY)
    check("c. before the 48 h: first request from 12-04, MFFU pays 0 today", r.get("ef") == "2026-12-04" and r["pa"] == 0
          and "first request from 2026-12-04" in r["ln"], r)
    r = PR.row("ATLAS", True, "builder25k", fcard(1400.0), {"f": {**f, "bd": 500, "cp": 1400, "cd": 1}}, None, src="nt", today=TODAY)
    check("c. 1 of 2 traded days this cycle: shown, no request", "1 of 2 traded days" in r["ln"] and r["pa"] == 0, r)
    f2 = {"cp": 900, "bd": 300, "cd": 4, "pn": 1, "st": "building"}
    r = PR.row("ATLAS", True, "builder25k", fcard(1500.0), {"f": f2}, None, src="nt", today=TODAY)
    check("c. after payout 1: the plan waits for the max ($1,000 at $2,100): $600 to go, MFFU would pay $400 now",
          r["nx"] == 600 and r["pa"] == 400 and "payout #2 ($1,000) at $2,100" in r["ln"], r)
    r = PR.row("ATLAS", True, "builder25k", fcard(1500.0), {"f": {**f2, "cp": 200}}, None, src="nt", today=TODAY)
    check("c. payouts 2+: $250 made since the last one needed", r["pa"] == 0 and "needs $250 made since the last payout" in r["ln"], r)
    r = PR.row("ATLAS", True, "builder25k", fcard(2200.0), {"f": {**f2, "pn": 3, "cp": 1200, "bd": 400}}, None, src="nt", today=TODAY)
    check("c. 3 taken: the next one is #4, the LAST", "#4, the LAST" in r["ln"] and r["pa"] == 1000, r)
    r = PR.row("ATLAS", True, "builder25k", fcard(2200.0), {"f": {**f2, "pn": 4}}, None, src="nt", today=TODAY)
    check("c. 4 taken: do NOT take #5, nothing to request, warn", "do NOT take #5" in r["ln"] and r["pa"] == 0 and r["lv"] == "warn", r)
    r = PR.row("Zlarior 50K funded", True, "builder50k", {"balance": 3000.0, "floor": 100.0, "mll": 2000.0, "today_pnl": 0.0},
               {"f": {"cp": 3000, "bd": 900, "cd": 5, "pn": 0}}, None, today=TODAY)
    check("c. 50K funded, zero-based balance $3,000: $2,000 at $4,100 -> $1,100 to go; room $2,900; MFFU would pay $900",
          r["nx"] == 1100 and r["rm"] == 2900 and r["pa"] == 900 and r["mc"] == 40, r)
    r = PR.row("Rapid EOD 25K funded", True, "rapid25k", {"balance": 26800.0, "profit": 1800.0, "room": 1700.0, "mll": 1000.0}, {}, None,
               today=TODAY)
    check("c. Rapid 25K funded +$1,800: keeps $1,100 + $500, $500 min -> $300 to go; MFFU itself would pay $700; news banned",
          r["nx"] == 300 and r["pa"] == 700 and "news banned" in r["ln"] and r["dl"] == [500, 500], r)
    r = PR.row("Rapid", True, "rapid25k", {"balance": 27200.0, "profit": 2200.0, "room": 1700.0}, {"f": {"pn": 1}}, None, today=TODAY)
    check("c. Rapid at +$2,200: REQUEST $600 today (+ the $250 since-the-last note after a payout)", r["nx"] == 0 and "REQUEST today: $600" in r["ln"]
          and "$250 net since the last payout" in r["ln"], r)


def build_out():
    return {"accounts": [
        {"id": "mffu50k_eval", "name": "MFFU 50K Eval", "plan": "Builder 50K", "kind": "eval", "source": "pc", "src": "nt", "eval": ev()},
        {"id": "b25k_2", "name": "Zlarior Builder 25K #2", "plan": "Builder 25K", "kind": "eval", "source": "pc",
         "eval": ev(start_balance=25000.0, balance=25882.0, profit=882.0, to_target=618.0, room=1000.0, mll=1000.0, dll=None)},
        {"id": "paper1", "kind": "eval", "source": "cloud", "eval": {"balance": 1}},
        {"id": "acct_c", "kind": "eval", "source": "pc", "eval": {"balance": 25000}}],
        "board": {"atlas": {**fcard(883.0), "id": "atlas", "name": "ATLAS", "plan": "MFFU Builder 25K funded", "src": "nt"}},
        "mf": {"a": [{"id": "atlas", "nm": "ATLAS 25K funded", "f": {"cp": 600, "bd": 514, "cd": 3, "ef": "2026-11-28", "pn": 0, "fm": 1}},
                     {"id": "mffu50k_eval", "nm": "Zlarior 50K", "td": 8}]},
        "k7": {"a": [{"id": "mffu50k_eval", "left": 6}, {"id": "b25k_2", "left": 1}, {"id": "atlas", "left": 7}]}}


def build_case():
    pr = PR.build(build_out(), now=NOW)
    nm = [r["nm"] for r in pr["a"]]
    check("d. 3 rows (cloud paper + BLITZ's account C left out), the worst first (25K #2: 1 day on the 7-day rule = bad)",
          len(nm) == 3 and nm[0] == "Zlarior 25K #2" and pr["a"][0]["lv"] == "bad" and "ATLAS 25K funded" in nm, nm)
    check("d. the 25K #2's name from the account's words (no mf row)", nm[0] == "Zlarior 25K #2")
    check("d. small: 3 accounts < 1,200 bytes", len(json.dumps(pr)) < 1200, len(json.dumps(pr)))
    PR.cut(pr, 1)
    check("d. cut(1): the plain lines and the key numbers stay", all("ln" in r and "rm" in r and "dl" not in r for r in pr["a"]), pr)
    check("d. bad input never raises", PR.build(None) is None and PR.build({"accounts": [5, None, {"id": "x"}]}) is None
          and PR.build({"board": {"atlas": "x"}}) is None)
    check("d. text(): one line an account, flags", PR.text(PR.build(build_out(), now=NOW)).startswith("!! Zlarior 25K #2"))


def pc_report_case():
    from tools import pc_report as P
    A50, AF = "MFFUEVAL50K118812", "MFFUFUND25K7350"
    live = {"board": {"t": NOW, "lit": {"id": "lit", "broker": A50, "source": "PC bot", "name": "Zlarior", "balance": 52000.0, "floor": 50079.0,
                                        "room": 1921.0, "mll": 2000.0, "profit": 2000.0, "today_pnl": 0.0, "to_target": 1000.0,
                                        "target_balance": 53000.0, "status": "open"},
                      "atlas": {"id": "atlas", "broker": AF, "source": "PC bot (account B)", "name": "ATLAS", "plan": "MFFU Builder 25K funded",
                                "balance": 25600.0, "floor": 25100.0, "room": 500.0, "mll": 1000.0, "profit": 600.0, "today_pnl": 0.0, "status": "funded",
                                "funded": {"cycle_profit": 600.0, "best_day": 514.0, "cycle_days": 3, "eligible_from": "2026-11-28", "payouts_n": 0,
                                           "status": "building", "first_at_min": True}}},
            "accounts": [{"id": "mffu50k_eval", "name": "MFFU 50K Eval", "plan": "Builder 50K", "broker_account": A50, "source": "pc", "kind": "eval",
                          "eval": {"start_balance": 50000.0, "balance": 52000.0, "profit": 2000.0, "floor": 50079.0, "room": 1921.0, "today": 0.0,
                                   "to_target": 1000.0, "target_balance": 53000.0, "mll": 2000.0, "dll": 1000.0}}]}
    snap = {"t": NOW, "hb": None, "hb_t": None, "hb_age": None, "server": True, "nt": True, "market_open": False, "entry_hours": False,
            "mode": None, "live": live}
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "le_feed"))
        with open(os.path.join(td, "le_feed", "accounts.csv"), "w", encoding="utf-8") as fh:
            fh.write("name,time,cash,realized,unrealized,netliq\n")
            fh.write(f"{A50},{NOW - 30},52079.0,0,0,\n{AF},{NOW - 30},883.0,0,0,\n")
        out = P.full({**snap, "nt_folder": td})
        pr = out.get("pr") or {}
        rows = {r["nm"]: r for r in pr.get("a") or []}
        z, a = rows.get("Zlarior 50K") or {}, rows.get("ATLAS 25K funded") or {}
        check("e. full(): pr from NinjaTrader's numbers: the 50K $921 to pass (cash $52,079)", z.get("ps") == 921 and z.get("src") == "nt", rows)
        check("e. full(): ATLAS +$883 (NinjaTrader, not the book's $600): $467 to the first payout", a.get("nx") == 467 and a.get("src") == "nt", a)
        core, exts = P.split(out)
        txt = json.dumps([core, exts])
        check("e. pr rides an ext post, not the core", "pr" not in core and any("pr" in e.get("x", {}) for e in exts), [list(e.get("x", {})) for e in exts])
        check("e. never a broker name in the posts", A50 not in txt and AF not in txt)
        # night-argus 2026-12-10 (lead): as the first of EXT_LAST "pr" was cut from 15 of 15 ext posts on Dec 9: the payout card never
        # rendered. It now rides right after k7, pre-cut to what the cards read (level 1), with 2 more cuts.
        check("e. 'pr' rides right after k7 in EXT_ORDER (not in EXT_LAST) and has 2 more cuts",
              "pr" not in P.EXT_LAST and P.EXT_ORDER[P.EXT_ORDER.index("k7") + 1] == "pr" and len(P._cuts("pr")) == 2)
        e_pr = next((e["x"]["pr"] for e in exts if "pr" in e.get("x", {})), {})
        check("e. the posted pr keeps every field a phone card reads (nm s lv ln nx ps pa rm), not the PC-only numbers",
              all(set(r) <= {"nm", "s", "lv", "ln", "nx", "ps", "pn", "rm", "pa", "f"} for r in e_pr.get("a", []))
              and any(r.get("ps") == 921 for r in e_pr.get("a", [])), e_pr)
        # red team 2026-12-10: the pre-cut kept "pa" out, but tools/web_public/nq/todaycore.js reads it ("$X payout ready"): with
        # nx 0 and no pa the Today card said "$0 to the first payout" on a funded account whose payout was ready
        check("e. the posted pr keeps the funded account's payout-ready $ (pa) for todaycore.js",
              any(r.get("s") == "funded" and "pa" in r for r in e_pr.get("a", [])), e_pr)
    # red-team wave-mffurules-rt: on a FULL ext (the real 11-30 posts: both parts ~3.8 KB) "pr" placed before "glance" pushed
    # the payout autopilot (ap), the OF paper bot (ofp), kalshi_live, abl and sg out. night-argus: what pr pushes out of the 2 parts
    # now rides the ROTATING 3rd part (split3, every 3rd ext post): no block is lost.
    fill = {k: {"f": "x" * n} for k, n in (("rc", 160), ("ck", 590), ("fl", 150), ("brd", 630), ("life", 350), ("mf", 720), ("k7", 660),
                                           ("fq", 300), ("board_trades", 560), ("at", 560), ("glance", 1000), ("kalshi_rewards", 180),
                                           ("kalshi_k1", 110), ("kalshi_live", 480), ("ap", 170), ("ofp", 260))}
    pr_full = {"v": 1, "a": [PR.row(f"Zlarior 50K #{i}", False, "builder50k", {"start_balance": 50000.0, "balance": 52079.0, "room": 2000.0,
                                                                             "today": 0.0}, None, {"left": 6}, src="nt") for i in range(2, 5)]}
    base = {"t": NOW, "v": 1, "kind": "le-live", **json.loads(json.dumps(fill))}
    _c0, e0 = P.split(json.loads(json.dumps(base)))
    _c1, e1, r1 = P.split3({**json.loads(json.dumps(base)), "pr": pr_full})
    got0 = {k for e in e0 for k in e.get("x", {})}
    got1 = {k for e in e1 for k in e.get("x", {})}
    rot1 = set((r1 or {}).get("x", {}))
    check("e. a full ext: pr rides the 2 parts; a block it pushes out rides the rotating 3rd part (none lost)",
          "pr" in got1 and got0 - {"pr"} <= got1 | rot1 and (not rot1 or (r1.get("rot") == 1 and r1.get("part") == P.EXT_PARTS)),
          (sorted(got0 - got1), sorted(rot1)))
    small = {"v": 1, "a": [dict(r) for r in pr_full["a"]]}
    PR.cut(small, 3)
    check("e. cut 3 keeps only name / level / a 90-char line", all(set(r) <= {"nm", "lv", "ln", "s"} and len(r["ln"]) <= 90 for r in small["a"]), small)


def guard_case():
    act = {"side": "buy", "qty": 10, "entry": 20000.0, "stop": 19980.0, "target": 20100.0}    # 10 x (20 x $2 + $1.90) = $419
    check("f. full stop-out $419 < room $420: fine", G.floor_problem(act, 420.0) is None)
    p = G.floor_problem(act, 419.0)
    check("f. full stop-out $419 >= room $419: blocked, says why", p and "max-loss floor" in p and "$419" in p, p)
    check("f. unknown room / bad action: no block", G.floor_problem(act, None) is None and G.floor_problem({"qty": 1}, 10.0) is None
          and G.floor_problem({**act, "stop": 20010.0}, 10.0) is None)
    check("f. short side", G.floor_problem({"side": "sell", "qty": 2, "entry": 20000.0, "stop": 20050.0}, 150.0) is not None)
    check("f. floor_guard ON by default", G.DEFAULTS.get("floor_guard") is True)

    class Bot:
        _lit_sizing = {"mode": "two_week"}
        cfg = {}

        def __init__(self, room):
            self.r = room

        def eval_room(self):
            if isinstance(self.r, Exception):
                raise self.r
            return self.r

    check("f. _room_now: eval mode -> eval_room; normal mode / no sizing / an error -> None",
          G._room_now(Bot(300.0)) == 300.0 and G._room_now(type("N", (), {"_lit_sizing": {"mode": "normal"}})()) is None
          and G._room_now(object()) is None and G._room_now(Bot(RuntimeError("x"))) is None)
    import types
    b = Bot(200.0)
    b.day_pnl_routed = lambda: 0.0
    b._note_error = lambda *a, **k: None
    b.clock = lambda: NOW
    c = {**G.DEFAULTS, "calendar": False, "dup_entry": False, "clock": False, "startup_reconcile": False, "order_sanity": False}
    orig = G.startup_tick
    G.startup_tick = lambda *a, **k: []
    try:
        ent = {"entry_t": NOW}
        pr = G.entry_problems(b, ent, act, 10, NOW, c=c, s={})
        check("f. entry_problems: eval room $200 < the $419 stop-out -> blocked", any("max-loss floor" in x for x in pr), pr)
        b.r = 5000.0
        pr = G.entry_problems(b, ent, act, 10, NOW, c=c, s={})
        check("f. room $5,000: not blocked by the floor guard", not any("max-loss floor" in x for x in pr), pr)
        b.r = 200.0
        pr = G.entry_problems(b, ent, act, 10, NOW, c={**c, "floor_guard": False}, s={})
        check("f. floor_guard off: no floor check", not any("max-loss floor" in x for x in pr), pr)
    finally:
        G.startup_tick = orig
    _ = types


def main() -> int:
    for f in (rules_case, eval_case, funded_case, build_case, pc_report_case, guard_case):
        try:
            f()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(f"{f.__name__} raised {e.__class__.__name__}: {e}", False)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
