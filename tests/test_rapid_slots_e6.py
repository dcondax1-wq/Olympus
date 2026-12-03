"""THE 2ND / 3RD RAPID EOD 25K EVERYWHERE (e6-rapid23 2026-12-03). The bot has 3 Rapid slots (engine/rapid.SLOTS: ids rapid / rapid2 /
rapid3, ATLAS tags acctr / acctr2 / acctr3); the phone pages and the read-only reporting tools knew one (or two). Offline, ~5 s, node.
  a. reporting: tools/money_audit books a Rapid #2 / #3 row to its own account (was: every "acctr*" -> the 1st Rapid), sizes its ATLAS
     lane with the Rapid rule; tools/livegap(+_daily) know #2 / #3 (a Rapid LIT row was an EXTRA on the 50K); tools/truth_check reads them
  c. tools/week_review: a Rapid's trade is the Rapid's (the 'at' block owns each entry; the board log tags every PC account "lit"),
     unknown ids are left out (never the 50K by default), BLITZ-on-Rapid skipped, Rapid #2 / #3 known
  b. node: trading/tradingcore acctKey / acctName (own cards, never merged into the 1st Rapid), alerts_core.nameOf, pc_feed.homeOver on a
     fast post (glance bots only) names #2 / #3, the nq-now widget names #3 and does not speak the Rapids, nqnav's armed names
    python -X utf8 -m tests.test_rapid_slots_e6
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "tools", "web_public")
RES = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {str(info)[:900]}"))


def part_a():
    from tools import livegap as G
    from tools import livegap_daily as GD
    from tools import money_audit as MA
    from tools import truth_check as TC
    got = [MA.acct_of(a, s) for a, s in (("rapid2", "acctr2_eval"), ("rapid3", "acctr3_x"), ("rapid", "acctr_x"), ("acctb", "acctb_x"),
                                          ("x:b25k_2", "b25k_2x_"), ("mffu50k_eval", "lit"), ("rapid2", "lit:rapid2"), ("rapid3", ""))]
    check("a. money_audit: a Rapid #2 / #3 row is its own account (acctr2 / acctr3 / LIT id rapid2 / rapid3), never the 1st Rapid's",
          got == ["rapid2_25k", "rapid3_25k", "rapid25k", "atlas25", "z25k2", "z50k", "rapid2_25k", "rapid3_25k"], got)
    feed = {"at": {"a": [{"id": "rapid2", "tr": [[1796313000, 1796314000, 1, 2, 21000.0, 20990.0, 21030.0, "T", 40.2, 1.0]]},
                         {"id": "rapid3", "tr": [[1796313300, 1796314300, -1, 1, 21000.0, 21010.0, 20970.0, "T", 20.1, 1.0]]}]}}
    check("a. money_audit: BLITZ on a Rapid (acctrb / acctrb2 / acct_rb3) is hidden BLITZ money, never booked to a Rapid",
          [MA.acct_of(a, s) for a, s in (("rapid", "acctrb_x"), ("acctrb2", "acctrb2_x"), ("acct_rb3", ""))] == [None, None, None])
    feed["mf"] = {"a": [{"id": "rapid2", "lt": "2026-12-03", "bd": ["2026-12-03", 88.0]}, {"id": "rapid3", "lt": "2026-12-03", "bd": ["2026-12-02", 50.0]}]}
    mfr = [r for r in MA.live_rows(feed) if r["src"].startswith("PC post 'mf'")]
    check("a. money_audit: the mf best-day fallback covers Rapid #2 / #3 (only when the best day is the last trade day)",
          [(r["acct"], r["usd"]) for r in mfr] == [("rapid2_25k", 88.0)], mfr)
    feed.pop("mf")
    rows = [r for r in MA.live_rows(feed) if r["src"] == "PC post 'at'"]
    check("a. money_audit: the PC post's 'at' rows of rapid2 / rapid3 -> rapid2_25k / rapid3_25k", sorted(r["acct"] for r in rows) == ["rapid2_25k", "rapid3_25k"], rows)
    lanes = {(x["lane"], x["acct"]): x for x in MA.LANES}
    check("a. money_audit: LIT + ATLAS lanes for the Rapid EOD 25K #2 and #3 (from Dec 3, the day they are bought)",
          all((ln, a) in lanes and lanes[(ln, a)]["from"] >= "2026-12-03" for ln in ("LIT", "ATLAS") for a in ("rapid2_25k", "rapid3_25k"))
          and lanes[("LIT", "rapid3_25k")]["name"] == "Rapid EOD 25K #3", sorted(lanes))
    t0 = 1796313000
    MA.NR = {"2026-12-03": [(t0 + 30, "[ATLAS Rapid ··0011] S/R LONG 2 NOT routed: room"), (t0 + 30, "[ATLAS Rapid ··0007] S/R LONG 1 NOT routed: cap"),
                            (t0 + 31, "[ATLAS Rapid ··0004] S/R LONG 1 NOT routed: best day")]}
    MA.NR_USED.clear()
    MA.RAPID_L4.update({"rapid25k": "0004", "rapid2_25k": "0007", "rapid3_25k": "0011"})
    tt = {"day": "2026-12-03", "entry_t": t0}
    got = [MA.pc_reason({"lane": "ATLAS", "acct": a}, tt) for a in ("rapid3_25k", "rapid25k", "rapid2_25k")]
    check("a. money_audit: the PC's '[ATLAS Rapid <acct>] ... NOT routed' line goes to the Rapid whose last 4 it names (#3 -> 0011, #1 -> 0004, #2 -> 0007)",
          [g and g.split("] ")[0][-4:] for g in got] == ["0011", "0004", "0007"], got)
    MA.NR_USED.clear(); MA.RAPID_L4.clear()
    MA.NR = {"2026-12-03": [(t0 + 30, "[ATLAS Rapid ··0011] S/R LONG 2 NOT routed: room")]}
    got = [MA.pc_reason({"lane": "ATLAS", "acct": a}, tt) for a in ("rapid25k", "rapid2_25k")]
    check("a. money_audit: without the last 4 a Rapid line is used once (never the same line for two Rapids)", bool(got[0]) and got[1] is None, got)
    MA.NR = None; MA.NR_USED.clear()
    t = {"risk": 40.0, "entry": 21000.0, "target": 21080.0, "entry_t": 1796313000, "day": "2026-12-03", "member": "EMA", "key": "ema_lon_vix"}
    q1, w1 = MA.size_atlas("ATLAS", "rapid25k", t, {})
    q3, w3 = MA.size_atlas("ATLAS", "rapid3_25k", t, {})
    check("a. money_audit: the #3's ATLAS lane is sized by the Rapid rule (same as the 1st on a fresh account), not 'no sizing'",
          q3 == q1 and q3 > 0 and "no sizing" not in " ".join(w3), (q1, w1, q3, w3))
    check("a. livegap: ACCTS knows the Rapid EOD 25K #2 / #3 (LIT + ATLAS, $25,000, from Dec 3)",
          all(k in G.ACCTS and G.ACCTS[k]["start_bal"] == 25000.0 and G.ACCTS[k]["bots"] == ["LIT", "ATLAS"] for k in ("rapid2_25k", "rapid3_25k")), sorted(G.ACCTS))
    check("a. livegap.audit: the new-account section covers z25k2 + all 3 Rapids", G.NEW_ACCTS == ("z25k2", "rapid25k", "rapid2_25k", "rapid3_25k"), getattr(G, "NEW_ACCTS", None))
    got = [GD.acct_of_row(a, b) for a, b in (("rapid2", "LIT"), ("acctr3", "ATLAS"), ("rapid", "LIT"), ("b25k_2", "LIT"), ("zlarior", "LIT"), ("acctb", "ATLAS"), ("", "ATLAS"))]
    check("a. livegap_daily: a live row on a Rapid / the 25K #2 is that account (was: a Rapid LIT row = an EXTRA on the 50K)",
          got == ["rapid2_25k", "rapid3_25k", "rapid25k", "z25k2", "z50k", "atlas25", "atlas25"], got)
    check("a. truth_check: the 3 Rapids are 3 accounts, named 'Rapid EOD 25K #2 / #3', their trades.json keys rapid2 / rapid3",
          TC.ACCTS.get("rapid2", {}).get("name") == "Rapid EOD 25K #2" and TC.ACCTS.get("rapid3", {}).get("pc") == ("rapid3",)
          and TC.AK.get("rapid2") == "rapid2" and TC.AK.get("rapid3") == "rapid3", (TC.ACCTS, getattr(TC, "AK", None)))
    post = json.load(open(os.path.join(ROOT, "tests", "fixtures", "truth", "pc_post.json"), encoding="utf-8"))
    for i, b in (("rapid", 25210.0), ("rapid2", 25040.0), ("rapid3", 24990.0)):
        post["accounts"].append({"id": i, "name": i, "eval": {"balance": b, "room": 1000.0, "to_target": 1500.0, "today": 0.0, "status": "open"}})
    T = TC.truth_of(post, post["reporter"]["t"] + 60)
    check("a. truth_check.truth_of: each Rapid its own balance ($25,210 / $25,040 / $24,990)",
          [T.get(k, {}).get("balance") for k in ("rapid", "rapid2", "rapid3")] == [25210.0, 25040.0, 24990.0], {k: v.get("balance") for k, v in T.items()})


def part_c():
    """tools/week_review (lead 12-03, dash-perf find): the Nov 27 10:10 +$304.10 ATLAS S/R trade was the RAPID's (the PC's "at" block
    says so) but the board's trade log tags every PC account "lit" (engine/live_board.trade_log) and the week mapped "lit" -> the 50K."""
    from tools import week_review as WR
    E = 1795792200
    lite = {"board": {"trades": [
                {"acct": "lit", "src": "live", "day": "2026-11-27", "entry_t": E, "exit_t": E + 900, "side": "LONG", "qty": 1, "exit": "TARGET", "usd": 304.1, "r": 1.931},
                {"acct": "lit", "src": "live", "day": "2026-11-27", "entry_t": E + 3600, "exit_t": E + 4500, "side": "SHORT", "qty": 2, "exit": "STOP", "usd": -80.0, "r": -1.0},
                {"acct": "lit", "src": "live", "day": "2026-11-27", "entry_t": E + 7200, "exit_t": E + 7500, "side": "LONG", "qty": 1, "exit": "STOP", "usd": -40.0, "r": -1.0},
                {"acct": "weird_x", "src": "live", "day": "2026-11-27", "entry_t": E + 9000, "exit_t": E + 9300, "side": "LONG", "qty": 1, "exit": "STOP", "usd": -10.0}]},
            "at": {"a": [{"id": "rapid", "tr": [[E, E + 900, 1, 1, 26289.5, 26210.75, 26440.25, "TARGET", 304.1, 1.931]]},
                         {"id": "mffu50k_eval", "tr": [[E + 3600, E + 4500, -1, 2, 26300.0, 26320.0, 26260.0, "STOP", -80.0, -1.0]]},
                         {"id": "rapid3", "tr": [[E + 7200, E + 7500, 1, 1, 26300.0, 26280.0, 26340.0, "STOP", -40.0, -1.0]]}]}}
    C = {(c["acct"], c["in_t"]): c for c in WR.cards_from_feed(lite)}
    check("c. week_review: the Nov 27 10:10 +$304.10 ATLAS trade is the Rapid EOD 25K's (the 'at' block owns it), not the 50K's",
          ("rapid", E) in C and C[("rapid", E)]["usd"] == 304.1 and ("z50k", E) not in C, sorted(C))
    check("c. week_review: a 'lit' board row the 'at' block gives to the 50K stays the 50K's; one it gives to Rapid #3 is Rapid #3's; "
          "an unknown account id is left out (never the 50K by default)",
          ("z50k", E + 3600) in C and ("rapid3", E + 7200) in C and not any(k[1] == E + 9000 for k in C) and len(C) == 3, sorted(C))
    got = [WR.acct_id(a, s) for a, s in (("rapid", ""), ("acctr2", "acctr2_x"), ("", "acctr3_eval"), ("rapid3", ""), ("acctrb2", ""), ("rapid", "acctrb_x"),
                                         ("b25k_2", ""), ("x:b25k_2", ""), ("mffu50k_eval", ""), ("lit", ""), ("acctb", ""), ("atlas", ""), ("mystery", ""), ("", ""))]
    # the 12-02 / 12-03 shape (the live feed): the same signal fills on several accounts; the board log keeps ONE "lit" row per signal
    F = 1796196600
    lite2 = {"board": {"trades": [
                {"acct": "lit", "src": "live", "day": "2026-12-02", "entry_t": F, "exit_t": F + 900, "side": "LONG", "qty": 3, "exit": "TARGET", "usd": 1014.3, "r": 2.0},
                {"acct": "atlas", "src": "live", "day": "2026-12-02", "entry_t": F, "exit_t": F + 900, "side": "LONG", "qty": 2, "exit": "TARGET", "usd": 676.2, "r": 2.0,
                 "key": "macd_sweep", "member": "MACD"}]},
             "at": {"a": [{"id": "mffu50k_eval", "tr": [[F, F + 900, 1, 3, 26000.0, 25990.0, 26030.0, "TARGET", 1014.3, 2.0]]},
                          {"id": "b25k_2", "tr": [[F, F + 900, 1, 1, 26000.0, 25990.0, 26030.0, "TARGET", 338.1, 2.0]]},
                          {"id": "rapid", "tr": [[F, F + 900, 1, 1, 26000.0, 25990.0, 26030.0, "TARGET", 338.1, 2.0]]},
                          {"id": "atlas", "tr": [[F, F + 900, 1, 2, 26000.0, 25990.0, 26030.0, "TARGET", 676.2, 2.0]]}]}}
    C2 = {(c["acct"], c["in_t"]): c["usd"] for c in WR.cards_from_feed(lite2)}
    check("c. week_review: one signal on 4 accounts = 4 cards, each its own $ (50K +$1,014.30, 25K #2 +$338.10, Rapid +$338.10, ATLAS "
          "+$676.20): the board's one 'lit' row is matched by time AND $, the rest come from the 'at' block (was: 2 cards, the 50K's on ATLAS)",
          C2 == {("z50k", F): 1014.3, ("z25k2", F): 338.1, ("rapid", F): 338.1, ("atlas25", F): 676.2}, C2)
    check("c. week_review.acct_id: Rapid #1 / #2 / #3 (rapid*, acctr*), BLITZ on a Rapid (acctrb*) and unknown ids -> 'unknown' (not shown)",
          got == ["rapid", "rapid2", "rapid3", "rapid3", "unknown", "unknown", "z25k2", "z25k2", "z50k", "z50k", "atlas25", "atlas25", "unknown", "unknown"], got)
    check("c. week_review knows Rapid EOD 25K #2 / #3 (their own rows)", WR.BY_ID.get("rapid2", {}).get("name") == "Rapid EOD 25K #2"
          and WR.BY_ID.get("rapid3", {}).get("name") == "Rapid EOD 25K #3" and "unknown" not in WR.BY_ID)


HARNESS = r"""
const path = require('path');
(async () => {
  const W = process.argv[2], out = {};
  const C = await import('file://' + path.join(W, 'trading', 'tradingcore.js'));
  out.keys = ['rapid', 'rapid_25k', 'rapid2', 'acctr2', 'rapid2_atlas', 'rapid3', 'acctr3', 'acct_rb3', 'rapid3_blitz', 'b25k_2'].map((x) => C.acctKey(x));
  out.names = ['rapid25', 'rapid2', 'rapid3'].map(C.acctName);
  const AC = require(path.join(W, 'nq', 'alerts_core.js'));
  out.alerts = ['rapid', 'rapid2', 'rapid3', 'acctr3'].map(AC.nameOf);
  const F = require(path.join(W, 'pc_feed.js'));
  const t = 1796313000;
  const g = (id) => ({ id, on: true, armed: true, mode: 'LIVE', room: 1000, mll: 1000, day: 12 });
  const lite = { t, pc: { glance: { bots: [g('rapid'), g('rapid2'), g('rapid3')] } }, life: { acc: { rapid: { bal: 25100 }, rapid2: { bal: 25020 }, rapid3: { bal: 25000 } } } };
  const h = F.homeOver({}, lite, t + 60, null);
  out.home = (h.accounts || []).filter((a) => /^rapid/.test(a.id)).map((a) => [a.id, a.name, a.eval && a.eval.balance]);
  const N = require(path.join(W, 'widget', 'nq-now.js'));
  const chip = (id, name) => ({ id, name, emoji: '⏸️', text: 'waiting' });
  out.say = N.sayStatus({ src: 'LIVE', price: 21000, chips: [chip('lit', 'Zlarior'), chip('rapid', 'Rapid'), chip('rapid2', 'Rapid #2'), chip('rapid3', 'Rapid #3')], trades: 0, today: 0 });
  out.chip3 = N.chip({ id: 'rapid3', on: true }, {}, 21000, false).name;
  process.stdout.write(JSON.stringify(out));
})().catch((e) => { console.error(e && e.stack || e); process.exit(1); });
"""


def part_b():
    exe = shutil.which("node")
    if not exe:
        print("  (node not installed: part b skipped)")
        return
    tmp = tempfile.mkdtemp(prefix="e6r-")
    try:
        hp = os.path.join(tmp, "h.cjs")
        open(hp, "w", encoding="utf-8").write(HARNESS)
        r = subprocess.run([exe, hp, WEB], capture_output=True, text=True, timeout=60)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        check("b. node harness runs", False, r.stderr[-1500:])
        return
    o = json.loads(r.stdout)
    check("b. tradingcore.acctKey: rapid / rapid_25k -> rapid25; rapid2 / acctr2 / rapid2_atlas -> rapid2; rapid3 / acctr3 -> rapid3; BLITZ's acct_rb3 / rapid3_blitz -> hidden",
          o["keys"] == ["rapid25", "rapid25", "rapid2", "rapid2", "rapid2", "rapid3", "rapid3", None, None, "z25k2"], o["keys"])
    check("b. tradingcore.acctName: own cards 'Rapid EOD 25K #2 / #3'", o["names"][1:] == ["Rapid EOD 25K #2", "Rapid EOD 25K #3"], o["names"])
    check("b. alerts_core.nameOf: Rapid EOD 25K / #2 / #3 (was 'Rapid3')", o["alerts"] == ["Rapid EOD 25K", "Rapid EOD 25K #2", "Rapid EOD 25K #3", "Rapid EOD 25K #3"], o["alerts"])
    check("b. pc_feed.homeOver on a fast post (glance only): 3 Rapid rows, each its own name and balance",
          o["home"] == [["rapid", "Rapid EOD 25K", 25100], ["rapid2", "Rapid EOD 25K #2", 25020], ["rapid3", "Rapid EOD 25K #3", 25000]], o["home"])
    check("b. nq-now: the #3 chip is 'Rapid #3'; Siri speaks no Rapid chip (was: 'rapid3 is waiting')",
          o["chip3"] == "Rapid #3" and "rapid" not in o["say"].lower() and "Zlarior is waiting" in o["say"], (o["chip3"], o["say"]))
    nav = open(os.path.join(WEB, "nq", "nqnav.js"), encoding="utf-8").read()
    check("b. nqnav armed names: rapid2 / rapid3 -> 'Rapid EOD 25K #2 / #3'", "rapid2: 'Rapid EOD 25K #2'" in nav and "rapid3: 'Rapid EOD 25K #3'" in nav)


def main():
    part_a()
    part_b()
    part_c()
    print(f"\n{sum(RES)}/{len(RES)} passed")
    sys.exit(0 if all(RES) else 1)


if __name__ == "__main__":
    main()
