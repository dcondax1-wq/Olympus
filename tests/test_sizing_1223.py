"""The 3 live-sizing changes the owner approved 2026-12-23 ~06:30 ET ("3, yes. 4, yes. 5, yes."). They act when trading is
back on (paused to Tue 01-05); nothing here trades, arms or routes. Paper objects and temp files only.

    python -X utf8 -m tests.test_sizing_1223          # ~10 s

 a. ATLAS funded 25K at 20% of the room (card atlas-funded-room-02, research/foundry/s-size/RESULT.md variant A20 on F25):
    engine/account_b FUNDED_ON funded_room_pct 0.2 -> the funded preset's pct 0.2 (was 0.4); the funded size equals
    engine/sizing.funded_qty at pct 0.2 and is never above the 0.4 size; the EVALS keep two_week room_f 0.4 to session 80
    (live_model.json + live_model_lit.json, the 25K preset, account B's eval sizer); LIT's lane on the funded 25K and the 25K #2
    combo's ATLAS once funded keep 40%; a Builder 50K block (a funded combo) never gets the repo default.
 b. ATLAS on the Rapid EOD 25K evals at x0.75 (card rapid-atlas-075, research/atlassize PREREG/RESULT/run.py: risk =
    min($250 x 0.75, 30% of the room, the day left)): $187.50 in the eval, $250 funded, the Rapid EOD 50K's $500 unchanged;
    engine/rapid.RapidAtlas.size on both Rapid slots; the Builder 50K / 25K #2 combos keep atlas_size_factor eval 0.5.
 c. eval "need" sizing on fresh NinjaTrader cash when it is higher than the book (to-do 5b, research/aegis/livegap/LIVEGAP.md
    section 2 + SIZING_BRIEF.md): engine/broker_balance.cap_state records NinjaTrader's profit (fresh rows only, the book's
    profit and room unchanged); engine/sizing.lit_qty and engine/account_b.qty size on it and keep the SMALLER size:
    the same size when the row is stale / missing / lower / equal; never larger on a random grid of states and trades
    (live configs and configs where a plain profit lift WOULD enlarge); the LIVEGAP worked examples (25K #2 Dec 3: 2 -> 1;
    50K Dec 10 table: a $300 lag 4 -> 3).
"""
from __future__ import annotations

import json
import os
import random
import sys
import tempfile
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import logging  # noqa: E402

logging.getLogger("engine.sizing").setLevel(logging.ERROR)

from engine import account_b as AB  # noqa: E402
from engine import broker_balance as BB  # noqa: E402
from engine import combo50k as CB  # noqa: E402
from engine import lit as L  # noqa: E402
from engine import lit25  # noqa: E402
from engine import multi_account as MA  # noqa: E402
from engine import rapid as RP  # noqa: E402
from engine import second  # noqa: E402
from engine import sizing as SZ  # noqa: E402

RESULTS = []


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + ("" if cond else f"  -> {str(info)[:500]}"), flush=True)
    return bool(cond)


def _lm(name="live_model.json") -> dict:
    with open(os.path.join(ROOT, name), encoding="utf-8") as fh:
        return json.load(fh)["lit_sizing"]


ATLAS_KEYS = ["ema_lon_vix", "macd_sweep", "sr_nyreclaim"]
FUNDED_BLK = {"account": "SimF25", "plan": "builder25k", "strategies": ATLAS_KEYS, "stage": "funded",
              "funded_start": "2026-11-18", "funded_balance": 25000}
EVAL_BLK = {"account": "SimE25", "plan": "builder25k", "strategies": ATLAS_KEYS, "eval_start": "2026-12-01"}


# ================================================================================================ a. ATLAS funded 20%
def part_a():
    print("a. ATLAS funded 25K: 20% of the room; evals keep 40%", flush=True)
    sc = second.load_cfg()
    base = _lm()
    check("a. FUNDED_ON: room 0.2 (was 0.4), streak 2 kept", AB.FUNDED_ON == {"funded_room_pct": 0.2, "streak_shrink": 2}, AB.FUNDED_ON)
    s20 = AB.normalize(dict(FUNDED_BLK), sc)
    s40 = AB.normalize({**FUNDED_BLK, "funded_room_pct": 0.4}, sc)
    check("a. the funded 25K block (no key) -> spec funded_room_pct 0.2, funded preset pct 0.2 (was 0.4; preset 0.6)",
          not s20.get("problem") and s20.get("funded_room_pct") == 0.2 and AB.funded_cfg(s20, base)["funded"]["pct"] == 0.2
          and AB.funded_cfg(s40, base)["funded"]["pct"] == 0.4, (s20.get("problem"), s20.get("funded_room_pct")))
    P25 = MA.PRESETS["mffu_builder_25k"]["sizing"]["funded"]
    A25 = {"mll": 1000.0, "lock": 100.0, "dll": 600.0, "max_micros": 20}
    R25 = s20["rules"]
    bad_eq, bad_up, n, smaller = [], [], 0, 0
    for room in (60.0, 150.0, 300.0, 546.0, 800.0, 1000.0, 1500.0, 2100.0, 3000.0):
        for risk in (8.0, 15.0, 20.0, 30.0, 40.0, 60.0, 76.5):
            for tgt in (None, 40.0, 135.0, 300.0):
                for cum in (0.0, -250.0, 180.0):
                    st = {"room": room, "cum": cum, "locked": False, "loss_streak": 0}
                    tr = {"risk_pts": risk, "tgt_pts": tgt}
                    q2 = int(AB.qty(s20, tr, dict(st), base=base)["qty"])
                    q4 = int(AB.qty(s40, tr, dict(st), base=base)["qty"])
                    w = SZ.funded_qty({"risk_pts": risk, "tgt_pts": tgt, "size_mult": 1.0}, dict(st), {**P25, "pct": 0.2}, acct=A25)
                    w = int(AB.dll_guard({"qty": min(20, w), "reasons": []}, risk, R25, st)["qty"])
                    n += 1
                    smaller += q2 < q4
                    if q2 != w:
                        bad_eq.append((room, risk, tgt, cum, q2, w))
                    if q2 > q4:
                        bad_up.append((room, risk, tgt, cum, q2, q4))
    check(f"a. funded size = engine/sizing.funded_qty at pct 0.2 + the soft daily loss, on {n} states", not bad_eq, bad_eq[:4])
    check(f"a. never above the 40% size on {n} states ({smaller} smaller, the rest equal)", not bad_up and smaller > 0, bad_up[:4])
    q = AB.qty(s20, {"risk_pts": 40.0, "tgt_pts": 60.0}, {"room": 1000.0, "cum": 0.0, "locked": False, "loss_streak": 0}, base=base)
    check(f"a. example: room $1,000, 40-pt stop: 20% = $200 -> 1 micro (2 at 40%) ({q['qty']})",
          q["qty"] == 1 and any("20% of $1,000 room" in x for x in q["reasons"]), q)
    q = AB.qty(s20, {"risk_pts": 20.0, "tgt_pts": 120.0}, {"room": 546.0, "cum": 0.0, "locked": False, "loss_streak": 0}, base=base)
    q4 = AB.qty(s40, {"risk_pts": 20.0, "tgt_pts": 120.0}, {"room": 546.0, "cum": 0.0, "locked": False, "loss_streak": 0}, base=base)
    check(f"a. today's room $546, 20-pt stop: $109 -> {q['qty']} micros (40%: $218 -> {q4['qty']}, the $1,000 best day caps it)",
          q["qty"] == 2 and q4["qty"] == 4, (q, q4))
    # the evals keep 40% (owner-approved "eval two_week room_f 0.4 kept to session 80")
    for nm in ("live_model.json", "live_model_lit.json"):
        lm = _lm(nm)
        check(f"a. {nm}: two_week room_f 0.4 to session 80, then safe_eval (unchanged)",
              lm["two_week"]["room_f"] == 0.4 and lm["two_week_until"] == 80 and lm["after_mode"] == "safe_eval", lm["two_week"])
    check("a. the Builder 25K preset's eval: two_week room_f 0.4 to session 80 (unchanged)",
          MA.PRESETS["mffu_builder_25k"]["sizing"]["two_week"]["room_f"] == 0.4 and MA.PRESETS["mffu_builder_25k"]["sizing"]["two_week_until"] == 80)
    se = AB.normalize(dict(EVAL_BLK), sc)
    ce = AB.sizing_cfg(se, base)
    check("a. account B's EVAL sizer (combos / an ATLAS eval): two_week room_f 0.4, no funded_room_pct effect",
          ce["mode"] == "two_week" and ce["two_week"]["room_f"] == 0.4, ce.get("two_week"))
    st_e = {"profit": 0.0, "cum": 0.0, "room": 1000.0, "session": 3, "n_today": 0, "days_traded": 1}
    qe = AB.qty(se, {"risk_pts": 20.0, "tgt_pts": 40.0}, dict(st_e), base=base)
    check(f"a. an eval need trade is capped at 40% of the room ($400 / $42.40 = 9; the need asks 20) ({qe['qty']})",
          qe["qty"] == 9 and any("40% of $1,000 room" in x for x in qe["reasons"]), qe)
    cb = CB.atlas_qty({**CB.load_rules(root=ROOT, plan="builder50k"), "plan": "builder50k"}, {"risk_pts": 20.0, "tgt_pts": 40.0, "entry_t": 0},
                      {**st_e, "room": 2000.0}, "2026-10-19", stage="eval")
    check(f"a. the 50K combo's ATLAS eval size still sizes at 40% of the room (x0.5) ({cb['qty']})",
          any("40% of $2,000 room" in x for x in cb["reasons"]) and any("atlas_size_factor eval 0.5" in x for x in cb["reasons"]), cb)
    # LIT's lane on the funded 25K: unchanged 40%
    lane = lit25.lane_spec(s20, {})
    check("a. LIT's lane on the funded 25K (engine/lit25) keeps 40% (spec lit25_room_pct 0.4)",
          s20.get("lit25_room_pct") == 0.4 and lane["lit_sizing"]["funded"]["pct"] == 0.4, (s20.get("lit25_room_pct"), lane["lit_sizing"]))
    sb = AB.normalize({**FUNDED_BLK, "funded_room_pct": 0.3}, sc)
    check("a. a block's own funded_room_pct still drives both (as before)", sb.get("funded_room_pct") == 0.3
          and lit25.lane_spec(sb, {})["lit_sizing"]["funded"]["pct"] == 0.3)
    sn = AB.normalize({**FUNDED_BLK, "funded_room_pct": None}, sc)
    check("a. null in the block = off for ATLAS and LIT's lane (the preset's 60%, as before)",
          "funded_room_pct" not in sn and "lit25_room_pct" not in sn and "funded" not in lit25.lane_spec(sn, {})["lit_sizing"])
    # the 25K #2 combo's ATLAS once that account is funded keeps 40% (engine/combo50k.ab_spec / combo25.ab_block): the card is
    # ATLAS's OWN funded 25K only
    r25 = {**CB.load_rules(root=ROOT, plan="builder25k"), "plan": "builder25k"}
    fst = {"room": 1000.0, "cum": 0.0, "locked": False, "loss_streak": 0, "balance": 25000.0, "floor": 24000.0}
    cf = CB.atlas_qty(r25, {"risk_pts": 30.0, "tgt_pts": 30.0, "entry_t": 0}, dict(fst), "2026-11-18", stage="funded",
                      funded={"start": "2026-12-01", "balance": 25000.0, "prior": 0.0, "payouts": {}})
    sp25 = CB.ab_spec(r25, "2026-11-18", "funded", {"start": "2026-12-01", "balance": 25000.0, "prior": 0.0, "payouts": {}})
    check(f"a. the 25K #2 combo's funded ATLAS keeps 40% of the room (spec {sp25.get('funded_room_pct')}, {cf['qty']} micros)",
          sp25.get("funded_room_pct") == 0.4 and any("40% of $1,000 room" in x for x in cf["reasons"]), (sp25.get("funded_room_pct"), cf))
    from engine import combo25 as C25
    acc = types.SimpleNamespace(spec={"nt_account": "SimC25", "eval_start": "2026-11-18", "mode": "funded",
                                      "funded": {"start": "2026-12-01", "payouts": {}}}, id="b25k_2")
    sb25 = AB.normalize(C25.ab_block(acc, r25), lit_account=None)
    check("a. ... and its live lane spec (combo25.ab_block) says 40% too", sb25.get("funded_room_pct") == 0.4 and not sb25.get("problem"),
          (sb25.get("funded_room_pct"), sb25.get("problem")))
    keep = dict(AB.FUNDED_ON)
    try:
        AB.FUNDED_ON.update(funded_room_pct=None)
        off = CB.ab_spec(r25, "2026-11-18", "funded", {"start": "2026-12-01", "balance": 25000.0, "prior": 0.0, "payouts": {}})
        check("a. room switch off: the combo is off too (the preset's 60%, as before)", "funded_room_pct" not in off, off.get("funded_room_pct"))
    finally:
        AB.FUNDED_ON.clear()
        AB.FUNDED_ON.update(keep)
    s50 = AB.normalize({**FUNDED_BLK, "plan": "builder50k"}, sc)
    check("a. a Builder 50K block never gets the repo default (no card covers it)",
          "funded_room_pct" not in s50 and "lit25_room_pct" not in s50)


# ================================================================================================ b. Rapid ATLAS x0.75
def _rapid_atlas(preset: str, funded: bool, slot: str = "rapid"):
    """A RapidAtlas with just what size() reads (no bot, no adapter, no files)."""
    a = object.__new__(RP.RapidAtlas)
    a.spec = {"stage": "funded", "funded": {"start": "2026-12-01"}} if funded else {"stage": "eval"}
    a.P = RP.plan_info(preset)
    a.rules = MA.rules_of({"preset": preset})
    a.slot = slot
    a.closes = []
    a.bot = types.SimpleNamespace(accts=None)
    a.clock = lambda: 1_797_000_000
    a.days = lambda today=None: {}
    return a


def part_b():
    print("b. ATLAS on the Rapid EOD 25K evals: x0.75 = $187.50", flush=True)
    P25, P50 = RP.plan_info("mffu_rapid_eod_25k"), RP.plan_info("mffu_rapid_eod_50k")
    check("b. Rapid EOD 25K: atlas_usd $250 kept, atlas_eval_f 0.75 -> eval cap $187.50, funded $250",
          P25["atlas_usd"] == 250.0 and P25.get("atlas_eval_f") == 0.75 and RP.atlas_cap(P25, False) == 187.5 and RP.atlas_cap(P25, True) == 250.0,
          (P25, RP.atlas_cap(P25, False)))
    check("b. Rapid EOD 50K: $500 eval and funded (not in the study, unchanged)",
          RP.atlas_cap(P50, False) == 500.0 == RP.atlas_cap(P50, True) and "atlas_eval_f" not in P50)
    st = {"room": 1000.0, "cum": 0.0, "profit": 0.0}
    for slot in ("rapid", "rapid2"):
        e = _rapid_atlas("mffu_rapid_eod_25k", False, slot).size({"risk_pts": 10.0, "tgt_pts": 20.0}, dict(st))
        check(f"b. {slot} eval: 10-pt stop, room $1,000: min($187.50, $300, $500) / $26.90 (stop + 10 ticks) = 6 micros (9 at $250) ({e['qty']})",
              e["qty"] == 6 and "$187.50 risk (min $187.50" in e["reasons"][0], e)
    f = _rapid_atlas("mffu_rapid_eod_25k", True).size({"risk_pts": 10.0, "tgt_pts": 20.0}, dict(st))
    check(f"b. funded Rapid 25K: still $250 -> 9 micros ({f['qty']})", f["qty"] == 9 and "min $250" in f["reasons"][0], f)
    e50 = _rapid_atlas("mffu_rapid_eod_50k", False).size({"risk_pts": 10.0, "tgt_pts": 20.0}, {"room": 2000.0, "cum": 0.0, "profit": 0.0})
    check(f"b. Rapid EOD 50K eval: still $500 ({e50['qty']} micros)", "min $500" in e50["reasons"][0], e50)
    # the research's rule on a grid: risk = min(250 x 0.75, 30% room, day left), micros = risk / one full stop-out
    bad, n, smaller = [], 0, 0
    rng_b = random.Random(75)
    for room in (100.0, 250.0, 600.0, 852.0, 866.0, 1200.0):
        for risk in (5.0, 10.0, 20.0, 35.0, 60.0):
            for cum in (0.0, -200.0, -450.0):
                s = {"room": room, "cum": cum, "profit": 0.0}
                tr = {"risk_pts": risk, "tgt_pts": rng_b.choice([1.5, 2.0, 4.0]) * risk}
                q = int(_rapid_atlas("mffu_rapid_eod_25k", False).size(tr, dict(s))["qty"])
                l1 = (risk + 2.5) * 2.0 + 1.9
                usd = min(187.5, 0.3 * room, 500.0 + min(0.0, cum))
                w = max(0, min(20, int(usd // l1)))
                w2, _ = RP.best_day_cap(w, tr["tgt_pts"], risk, 1500.0, 0.0)
                q250 = int(RP.stack_qty(risk, room, cum, 20, 500.0, 250.0, 2.5)[0])
                q250, _ = RP.best_day_cap(q250, tr["tgt_pts"], risk, 1500.0, 0.0)
                n += 1
                smaller += q < q250
                if q != w2 or q > q250:
                    bad.append((room, risk, cum, q, w2, q250))
    check(f"b. eval size = the study's min($187.50, 30% room, day left) rule on {n} states, never above the $250 size ({smaller} smaller)",
          not bad and smaller > 0, bad[:4])
    line = RP.rules_line({"plan": "mffu_rapid_eod_25k"})
    check("b. the Rapid 25K's rules line says $187.50 in the eval, $250 funded", "ATLAS <= $187.50 a trade in the eval ($250 funded)" in line, line)
    for plan in ("builder50k", "builder25k"):
        r = CB.load_rules(root=ROOT, plan=plan)
        check(f"b. the {plan} combo keeps ATLAS x0.5 in the eval (x1.0 funded): unchanged", r["atlas_size_factor"] == {"eval": 0.5, "funded": 1.0},
              r["atlas_size_factor"])


# ================================================================================================ c. NinjaTrader cash
SPEC25 = MA.normalize({"id": "b25k_x", "name": "Builder 25K #2", "preset": "mffu_builder_25k", "mode": "two_week",
                       "eval_start": "2026-11-18", "adapter": "paper"})
SPECR = MA.normalize({"id": "rapid", "name": "Rapid EOD 25K", "preset": "mffu_rapid_eod_25k", "mode": "two_week",
                      "eval_start": "2026-12-01", "adapter": "paper", "lane": "rapid"})


def _broker(td, rows, now):
    p = os.path.join(td, BB.FILE)
    with open(p, "w") as fh:
        fh.write("name,time,cash,realized,unrealized,netliq\n" + "".join(f"{n},{t},{c},0,0,\n" for n, t, c in rows))
    return BB.Broker(p, os.path.join(td, BB.STATE_FILE), clock=lambda: now)


def _lit(cfg, st, risk, tgt, fn=SZ.lit_qty):
    return int(fn(int(L.qty_for(float(risk))), {"risk_pts": risk, "tgt_pts": tgt, "size_mult": 1.0}, json.loads(json.dumps(cfg)),
                  room=st.get("room"), state=st, max_micros=40, learning=None).get("qty") or 0)


def part_c():
    print("c. eval need sizing on fresh NinjaTrader cash when higher than the book (only ever smaller)", flush=True)
    LM = _lm()
    C25 = MA.sizing_cfg(LM, SPEC25)
    R25 = MA.rules_of({"preset": "mffu_builder_25k"})
    now = 1_797_000_000
    with tempfile.TemporaryDirectory() as td:
        # LIVEGAP section 2: the 25K #2, Dec 3 04:29 LIT LONG (52-pt stop, 298.88 target): real +$914 (room $1,000), the
        # book lagged (+$310..+$900 gives 2 micros); the rule on the real balance gives 1
        book = {"profit": 600.0, "cum": 0.0, "room": 1000.0, "session": 30, "n_today": 0, "days_traded": 5, "peak_eod": 914.0}
        b = _broker(td, [("SimB25", now - 30, 25914.0)], now)
        st = b.cap_state(dict(book), "SimB25", R25)
        br = st.get("broker") or {}
        check("c. cap_state (fresh row): nt_profit = cash - start - today's book P&L = +$914, the book's profit and room unchanged",
              br.get("nt_profit") == 914.0 and br.get("book_profit") == 600.0 and st["profit"] == 600.0 and st["room"] == 1000.0, (st, br))
        q_today, q_new = _lit(C25, st, 52.0, 298.88, fn=SZ._lit_qty_one), _lit(C25, st, 52.0, 298.88)
        check(f"c. LIVEGAP worked example, 25K #2 Dec 3: today's code {q_today} micros on the lagging book, with the change {q_new}",
              q_today == 2 and q_new == 1, (q_today, q_new))
        r = SZ.lit_qty(int(L.qty_for(52.0)), {"risk_pts": 52.0, "tgt_pts": 298.88, "size_mult": 1.0}, C25, room=1000.0, state=st, learning=None)
        check("c. ... and it says so in the reasons", any("NinjaTrader cash profit +914 vs the book +600: sized on it -> 1 (book 2)" in x
                                                          for x in r["reasons"]), r["reasons"][-3:])
        # stale / missing / lower / equal -> exactly today's size
        bs = _broker(td, [("SimB25", now - 30, 25914.0)], now + BB.MAX_AGE_S + 60)
        st_s = bs.cap_state(dict(book), "SimB25", R25)
        check("c. stale row (> 3 min old): state unchanged (no NinjaTrader numbers), size = today's 2",
              "broker" not in st_s and _lit(C25, st_s, 52.0, 298.88) == 2, st_s)
        bm = BB.Broker(os.path.join(td, "none", BB.FILE), os.path.join(td, "none", BB.STATE_FILE), clock=lambda: now)
        st_m = bm.cap_state(dict(book), "SimB25", R25)
        check("c. no accounts.csv: state unchanged, size = today's 2", st_m == book and _lit(C25, st_m, 52.0, 298.88) == 2, st_m)
        st_o = b.cap_state(dict(book), "SimOther", R25)
        check("c. another account's row only: state unchanged, size = today's 2", "broker" not in st_o and _lit(C25, st_o, 52.0, 298.88) == 2)
        bl = _broker(td, [("SimB25", now - 30, 25400.0)], now)
        st_l = bl.cap_state(dict(book), "SimB25", R25)
        check("c. NinjaTrader LOWER than the book (+$400 vs +$600): no lift, size = today's 2 (the room cap is today's)",
              SZ.nt_cash_state(st_l, C25) is None and _lit(C25, st_l, 52.0, 298.88) == _lit(C25, st_l, 52.0, 298.88, SZ._lit_qty_one) == 2)
        be = _broker(td, [("SimB25", now - 30, 25600.0)], now)
        st_e = be.cap_state(dict(book), "SimB25", R25)
        check("c. NinjaTrader equal to the book: no lift, size = today's", SZ.nt_cash_state(st_e, C25) is None
              and _lit(C25, st_e, 52.0, 298.88) == 2)
        check("c. not an eval mode (funded / normal / auto): never lifted",
              all(SZ.nt_cash_state(st, {**C25, "mode": m}) is None for m in ("funded", "normal", "auto")))
        check("c. lit_sizing nt_cash false: off (today's size 2)", _lit({**C25, "nt_cash": False}, st, 52.0, 298.88) == 2)
        # SIZING_BRIEF section 2, 50K row: real +$1,564.94 / room $1,464.94, LIT 52-pt stop: 3 micros; a $300 book lag: 4
        b50 = _broker(td, [("EvalX50", now - 20, 51564.94)], now)
        st50 = b50.cap_state({"profit": 1264.94, "cum": 0.0, "room": 1464.94, "session": 30, "n_today": 0, "days_traded": 5,
                              "peak_eod": 2113.0}, "EvalX50")
        q50t, q50 = _lit(LM, st50, 52.0, 290.0, SZ._lit_qty_one), _lit(LM, st50, 52.0, 290.0)
        check(f"c. SIZING_BRIEF 50K row: a $300 book lag sizes {q50t} today, {q50} with the change (= the rule on the real balance)",
              q50t == 4 and q50 == 3, (q50t, q50, st50.get("broker")))
        # a mid-day close the book has not booked yet: NinjaTrader cash includes today's realized, the book's cum does not
        st_d = b50.cap_state({"profit": 1264.94, "cum": 150.0, "room": 1614.94, "session": 30, "n_today": 1, "days_traded": 5,
                              "peak_eod": 2113.0}, "EvalX50")
        check("c. today's closed P&L stays the book's (the soft daily loss is never loosened): nt_profit = cash - start - cum",
              st_d["broker"]["nt_profit"] == round(1564.94 - 150.0, 2) and st_d["cum"] == 150.0)

    # ---- never larger: random states x trades, live configs + configs where a plain profit lift WOULD enlarge
    CR = MA.sizing_cfg(LM, SPECR)
    adv = {**LM, "two_week": {**LM["two_week"], "max_usd": 150.0}}
    adv2 = {**LM, "two_week": {**LM["two_week"], "protect_over": 400.0, "protect_keep": 0.5}}
    adv3 = {**LM, "two_week": {**LM["two_week"], "press_at": 2, "press_mult": 2.0, "press_room": 0.15}}
    cfgs = {"50K live": (LM, 3000.0, 2000.0), "25K preset": (C25, 1500.0, 1000.0), "Rapid 25K lane": (CR, 1500.0, 1000.0),
            "50K + max_usd": (adv, 3000.0, 2000.0), "50K + protect": (adv2, 3000.0, 2000.0), "50K + press": (adv3, 3000.0, 2000.0)}
    rng = random.Random(20261223)
    naive_up_total = 0
    for nm, (cfg, tgt_usd, mll) in cfgs.items():
        up, same_bad, n, n_lift, n_smaller, naive_up = [], [], 0, 0, 0, 0
        for _ in range(2500):
            prof = round(rng.uniform(-mll * 0.9, tgt_usd * 1.05), 2)
            cum = round(rng.choice([0.0, 0.0, rng.uniform(-400.0, 400.0)]), 2)
            room = round(max(1.0, rng.uniform(50.0, mll + 1000.0)), 2)
            lift = rng.choice([0.0, rng.uniform(-300.0, 0.0), rng.uniform(0.0, 50.0), rng.uniform(0.0, 900.0), rng.uniform(0.0, 3000.0)])
            st = {"profit": prof, "cum": cum, "room": room, "session": rng.randint(1, 90), "n_today": rng.choice([0, 0, 1]),
                  "days_traded": rng.randint(0, 6), "peak_eod": max(prof, rng.uniform(prof, prof + 600.0)),
                  "broker": {"nt_profit": round(prof + lift, 2), "book_profit": prof}}
            risk = rng.choice([5.0, 12.0, 25.0, 40.0, 52.0, 76.5, 120.0, 498.7])
            tgt = rng.choice([risk * 0.8, risk * 2.0, risk * 5.6, 298.88])
            q_old = _lit(cfg, st, risk, tgt, SZ._lit_qty_one)              # today's code (it never reads nt_profit)
            q_new = _lit(cfg, st, risk, tgt)
            lifted = SZ.nt_cash_state(st, cfg)
            n += 1
            if lifted is not None:
                n_lift += 1
                q_naive = _lit(cfg, lifted, risk, tgt, SZ._lit_qty_one)    # the plain profit lift, without the guard
                naive_up += q_naive > q_old
            elif q_new != q_old:
                same_bad.append((st, risk, tgt, q_old, q_new))
            n_smaller += q_new < q_old
            if q_new > q_old:
                up.append((st, risk, tgt, q_old, q_new))
        naive_up_total += naive_up
        check(f"c. {nm}: never larger than today's code on {n} random states ({n_lift} lifted, {n_smaller} smaller; "
              f"a plain lift without the guard would have enlarged {naive_up})", not up, up[:2])
        check(f"c. {nm}: no lift (lower / equal / none) = exactly today's size", not same_bad, same_bad[:2])
    # the corner a plain profit lift gets wrong on the live 50K formula: target reached at NinjaTrader, 1 traded day, the
    # minimum-days micro prices its daily-loss check at 1 tick, today's need path at 2 (a ~499-pt stop, model size forced to 1:
    # LIT's own model gives 0 micros from a 90-pt stop on, so it can not happen live; the guard covers it anyway)
    st = {"profit": 2900.0, "cum": 0.0, "room": 2900.0, "session": 30, "n_today": 0, "days_traded": 1, "peak_eod": 2900.0,
          "broker": {"nt_profit": 3050.0, "book_profit": 2900.0}}
    tr = {"risk_pts": 498.7, "tgt_pts": 600.0, "size_mult": 1.0}

    def one(fn, s):
        return int(fn(1, dict(tr), json.loads(json.dumps(LM)), room=2900.0, state=s, max_micros=40, learning=None).get("qty") or 0)
    qo, qp, qn = one(SZ._lit_qty_one, st), one(SZ._lit_qty_one, SZ.nt_cash_state(st, LM)), one(SZ.lit_qty, st)
    check(f"c. the corner a plain lift would enlarge (live 50K formula, 498.7-pt stop): today {qo}, plain lift {qp}, with the guard {qn}",
          qo == 0 and qp == 1 and qn == 0, (qo, qp, qn))
    check("c. ... unreachable live: LIT's model sizes 0 micros on a 90-pt stop or wider (the corner needs >= ~249 pts)",
          L.qty_for(89.0) >= 1 and all(L.qty_for(float(x)) == 0 for x in (90, 249, 299, 499)))

    # ---- account B's rule (the combos' ATLAS eval size, last bullet + soft daily loss incl.): never larger
    up, n, n_smaller = [], 0, 0
    for plan, mll in (("builder50k", 2000.0), ("builder25k", 1000.0)):
        rules = {**CB.load_rules(root=ROOT, plan=plan), "plan": plan}
        spec = CB.ab_spec(rules, "2026-11-18", "eval")
        tgt_usd = float(spec["rules"]["target"])
        for _ in range(1500):
            prof = round(rng.uniform(-mll * 0.9, tgt_usd * 1.05), 2)
            st = {"profit": prof, "cum": rng.choice([0.0, round(rng.uniform(-300.0, 300.0), 2)]), "room": round(rng.uniform(40.0, mll + 800.0), 2),
                  "session": rng.randint(1, 90), "n_today": rng.choice([0, 1]), "days_traded": rng.randint(0, 6), "peak_eod": prof,
                  "broker": {"nt_profit": round(prof + rng.choice([0.0, rng.uniform(0.0, 1200.0)]), 2), "book_profit": prof}}
            risk = rng.choice([10.0, 21.25, 40.5, 59.0, 76.5])
            tr = {"risk_pts": risk, "tgt_pts": rng.choice([risk * 2.0, risk * 4.0, risk * 8.0]), "entry_t": 0}
            q_old = int(CB.atlas_qty(rules, tr, SZ.book_only(st), "2026-11-18", stage="eval", key="macd_sweep")["qty"])
            q_new = int(CB.atlas_qty(rules, tr, st, "2026-11-18", stage="eval", key="macd_sweep")["qty"])
            n += 1
            n_smaller += q_new < q_old
            if q_new > q_old:
                up.append((plan, st, tr, q_old, q_new))
    check(f"c. ATLAS combo eval size (combo50k.atlas_qty -> account_b.qty): never larger on {n} random states ({n_smaller} smaller)", not up, up[:2])
    fs = AB.normalize(dict(FUNDED_BLK), second.load_cfg())
    fst = {"room": 800.0, "cum": 0.0, "locked": False, "loss_streak": 0, "profit": 100.0, "broker": {"nt_profit": 900.0}}
    check("c. funded sizing never reads NinjaTrader's eval profit", AB.qty(fs, {"risk_pts": 20.0, "tgt_pts": 60.0}, dict(fst))["qty"]
          == AB.qty(fs, {"risk_pts": 20.0, "tgt_pts": 60.0}, {k: v for k, v in fst.items() if k != "broker"})["qty"])


def main() -> int:
    part_a()
    part_b()
    part_c()
    ok = all(RESULTS)
    print(f"sizing 12-23: {sum(RESULTS)}/{len(RESULTS)} {'ALL PASS' if ok else 'FAILED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
