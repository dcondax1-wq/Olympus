"""FIRST PAYOUT AT MFFU'S MINIMUM, THEN THE MAX (e6-minfirst 2026-12-03; owner 2026-11-23, docs/ACCOUNT_RULES.md section 3 'Bot extras':
"take it sooner, one payout small so we can immediately buy more accounts"). Until payout #1 is recorded, every screen leads with the
minimum ($250 at $1,350 profit on a Builder 25K), then the max ($1,000 at $2,100). A missing first_at_min flag = min-first; only an
explicit false keeps the max; 1+ payouts taken = the max. Reporting only: nothing here requests a payout.
  a. engine/mffu_view.money_view + payout_line; tools/board.lite_live / lines; tools/week_review's payout block
  b. node: nq/goals_model.goal and nq/nqgoals.goals (the NQ goal rings) on the same three cases; Rapid EOD unchanged (it asks its minimum)
    python -X utf8 -m tests.test_payout_minfirst
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
NQ = os.path.join(ROOT, "tools", "web_public", "nq")
RES = []
LINE_MIN = "First payout: $250 at $1,350 ($467 to go). Then $1,000 at $2,100."


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {str(info)[:900]}"))


def part_a():
    from engine.mffu_view import money_view, payout_line
    mv = money_view(25883.0, 24883.0, 1000.0, True, "Builder 25K ATLAS")            # NinjaTrader $25,883 = MFFU +$883, no flag, no count
    check("a. no flag + 0 payouts -> the minimum first: ask $250 at $1,350, $467 to go, then $1,000 at $2,100",
          (mv.get("payout_ask"), mv.get("payout_at"), mv.get("payout_need"), mv.get("then_ask"), mv.get("then_at"), mv.get("first_at_min"))
          == (250.0, 1350.0, 467.0, 1000.0, 2100.0, True), mv)
    check("a. the words: '" + LINE_MIN + "'", payout_line(mv) == LINE_MIN, payout_line(mv))
    m1 = money_view(25883.0, 24883.0, 1000.0, True, "Builder 25K ATLAS", payouts_n=1)
    check("a. 1 payout taken -> the max: $1,000 at $2,100, $1,217 to go", (m1["payout_ask"], m1["payout_at"], m1["payout_need"], m1["first_at_min"])
          == (1000.0, 2100.0, 1217.0, False) and payout_line(m1) == "Next payout: $1,000 at $2,100 ($1,217 to go).", (m1, payout_line(m1)))
    m0 = money_view(25883.0, 24883.0, 1000.0, True, "Builder 25K ATLAS", first_at_min=False)
    check("a. an explicit first_at_min false -> the max", (m0["payout_ask"], m0["payout_at"], m0["first_at_min"]) == (1000.0, 2100.0, False), m0)
    m5 = money_view(51600.0, 49600.0, 2000.0, True, "Builder 50K")
    check("a. a Builder 50K: $500 at $2,600 first, then $2,000 at $4,100", (m5["payout_ask"], m5["payout_at"], m5["then_ask"], m5["then_at"]) == (500.0, 2600.0, 2000.0, 4100.0), m5)
    rd = money_view(26883.0, 25883.0, 1000.0, True, "Builder 25K ATLAS")
    check("a. at $1,883 the first ask is ready", rd["payout_need"] == 0 and payout_line(rd) == "First payout: $250 at $1,350 (ready). Then $1,000 at $2,100.", payout_line(rd))
    from tools import board as BD
    card = {"balance": 25883.0, "floor": 24883.0, "room": 1000.0, "status": "funded", "name": "ATLAS", "plan": "Builder 25K funded"}
    lite = {"t": 1796313000, "board": {"atlas": dict(card)}}
    L = BD.lite_live(lite, plan_accounts=[])
    row = next(iter(L.values()), {})
    check("a. tools/board.lite_live: an absent first_at_min stays None (not False), the payouts count rides along",
          row.get("first_at_min") is None and row.get("payouts_n") is None, row)
    lite1 = {"t": 1796313000, "board": {"atlas": {**card, "funded": {"payouts_n": 1, "first_at_min": True}}}}
    row1 = next(iter(BD.lite_live(lite1, plan_accounts=[]).values()), {})
    check("a. ... and a card with 1 payout taken carries payouts_n 1", row1.get("payouts_n") == 1, row1)
    from tools import week_review as WR
    lite_w = {"board": {"atlas": dict(card)}, "mf": {"a": [{"id": "atlas", "f": {"cp": 883.0, "bd": 300.0, "cd": 3, "pn": 0}}]}}
    P = WR.now_pieces(lite_w, 1796313000, "2026-12-03")["payout"]
    check("a. week_review: the payout block leads with $250 at $1,350 ($467 to go), the note says min first then the max",
          P and (P["ask"], P["at"], P["need"]) == (250.0, 1350.0, 467.0) and LINE_MIN in P["note"], P)
    lite_w["mf"]["a"][0]["f"]["pn"] = 1
    P1 = WR.now_pieces(lite_w, 1796313000, "2026-12-03")["payout"]
    check("a. week_review after payout #1: $1,000 at $2,100", P1 and (P1["ask"], P1["at"]) == (1000.0, 2100.0) and "Next payout: $1,000 at $2,100" in P1["note"], P1)


HARNESS = r"""
const path = require('path');
(async () => {
  const dir = process.argv[2], out = {};
  const GM = await import('file://' + path.join(dir, 'goals_model.mjs'));
  const base = { key: 'atlas', name: 'ATLAS 25K', plan: 'Builder 25K', stage: 'Funded', balance: 25883 };
  const pick = (g) => ({ ask: g.ask, goalAt: g.goalAt, left: g.left, frac: Math.round(g.frac * 1000) / 1000, line: g.line, big: g.big, unit: g.unit, toYou: g.toYou });
  out.none = pick(GM.goal(base));
  out.one = pick(GM.goal({ ...base, payouts: 1 }));
  out.off = pick(GM.goal({ ...base, firstAtMin: false }));
  out.rapid = pick(GM.goal({ key: 'rapid1', name: 'Rapid EOD 25K', plan: 'Rapid EOD 25K', stage: 'Funded', balance: 26000 }));
  const G = await import('file://' + path.join(dir, 'nqgoals.mjs'));
  const acc = [{ key: 'atlas', name: 'ATLAS 25K', stage: 'Funded', balance: 883, room: 1000, has: true }];
  const now = 1796313000;
  const g0 = G.goals(acc, [], {}, now, null, null)[0], g1 = G.goals(acc, [{ id: 'atlas', name: 'ATLAS 25K', has: true, balance: 883, payouts: 1 }], {}, now, null, null)[0];
  out.ring0 = { goal: g0.goal, goalAt: g0.goalAt, left: g0.left, lines: g0.lines };
  out.ring1 = { goal: g1.goal, goalAt: g1.goalAt, left: g1.left };
  process.stdout.write(JSON.stringify(out));
})().catch((e) => { console.error(e && e.stack || e); process.exit(1); });
"""


def part_b():
    exe = shutil.which("node")
    if not exe:
        print("  (node not installed: part b skipped)")
        return
    import re
    tmp = tempfile.mkdtemp(prefix="minfirst-")
    try:
        for f in ("goals_model", "nqgoals", "nqdesk"):
            src = open(os.path.join(NQ, f + ".js"), encoding="utf-8").read()
            src = re.sub(r"from '\./(goals_model|nqdesk)\.js(\?v=[\w.]+)?'", r"from './\1.mjs'", src)
            open(os.path.join(tmp, f + ".mjs"), "w", encoding="utf-8").write(src)
        hp = os.path.join(tmp, "h.cjs")
        open(hp, "w", encoding="utf-8").write(HARNESS)
        r = subprocess.run([exe, hp, tmp], capture_output=True, text=True, timeout=60)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        check("b. node harness runs", False, r.stderr[-1500:])
        return
    o = json.loads(r.stdout)
    n = o["none"]
    check("b. goals_model, no flag + 0 payouts: ask $250 at $1,350 ($200 to you), $467 to go, the ring measured against $1,350; "
          "line '" + LINE_MIN + "'", (n["ask"], n["goalAt"], n["left"], n["toYou"], n["frac"]) == (250, 1350, 467, 200, round(883 / 1350, 3))
          and LINE_MIN in n["line"] and n["unit"] == "to $1,350", n)
    check("b. goals_model, 1 payout taken -> the max ($1,000 at $2,100, $1,217 to go)", (o["one"]["ask"], o["one"]["goalAt"], o["one"]["left"]) == (1000, 2100, 1217), o["one"])
    check("b. goals_model, explicit firstAtMin false -> the max", (o["off"]["ask"], o["off"]["goalAt"]) == (1000, 2100), o["off"])
    check("b. goals_model, Rapid EOD unchanged (it asks MFFU's $500 minimum above its $500 keep: $500 at $2,100)", (o["rapid"]["ask"], o["rapid"]["goalAt"]) == (500, 2100), o["rapid"])
    r0, r1 = o["ring0"], o["ring1"]
    check("b. nqgoals (the NQ goal ring) before payout #1: 'First payout: $250 at $1,350', $467 to go, then the max named",
          r0["goal"] == "First payout: $250 at $1,350" and r0["goalAt"] == 1350 and r0["left"] == 467 and any("Then $1,000 at $2,100" in ln for ln in r0["lines"]), r0)
    check("b. nqgoals after payout #1: 'Ask $1,000 at $2,100'", r1["goal"] == "Ask $1,000 at $2,100" and r1["goalAt"] == 2100 and r1["left"] == 1217, r1)


def main():
    part_a()
    part_b()
    print(f"\n{sum(RES)}/{len(RES)} passed")
    sys.exit(0 if all(RES) else 1)


if __name__ == "__main__":
    main()
