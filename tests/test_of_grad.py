"""day-of-ready 2026-12-01: POSEIDON graduation (engine/of_grad.py, tools/of_graduate.py; research/orderflow/DESIGN_graduation.md).
Temp folders only, no network, no NinjaTrader.
  a. the Sim gate: watching under 30, judged ONCE on the first 30 (PF >= 1.20, net > 0, drawdown <= 6 x risk, fills <= 2 ticks),
     the early stop after 10 trades, days before 2026-11-28 ignored
  b. the full-year gate: missing / weak / no halves = pending, fail = failed, both OOS halves PF >= 1.30 (>= 10 trades) = passed
  c. the whole gate: graduated only with both, a stopped paper ladder = failed
  d. the PC block ck.og (engine/of_grad.tiny): small, Sim names only, watching 0 of 30 when the lane was never set up (never None); today's words
  e. the checklist carries og + the OF pillar's lane words; no og = the old pillar text
  f. engine/of_lane closes carry R + the fill vs the E5 model (ticks, + = worse)
  g. tools/of_graduate: from the PC's og or the day files; ONE Decide card only when graduated, never twice; a dry run writes nothing
  h. research/orderflow/oos/run.halves_pf + tools/of_oos_night carry the out-of-sample halves
  i. /oflane on persists (only engine/of_lane writes the switch; refresh / stop / status never turn it off); /oflane shows graduation
    python -X utf8 -m tests.test_of_grad
"""
from __future__ import annotations

import gzip
import importlib.util
import json
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
RES: list = []



OWN_SWITCH = re.compile(r"^(?:CFG_NAME|SWITCH)\b[^\n]*?\"([^\"/\\\\]+\.json)\"", re.M)


def writes_of_switch(src: str) -> bool:
    """True when this module's source writes the order-flow lane's switch (data/of_lane.json) outside engine/of_lane.
    A module with its OWN switch file (CFG_NAME = "blitz_lane.json"; SWITCH = os.path.join(ROOT, "data", "of_gitpush.json")) may
    write that one with its own set_switch / CFG_NAME / SWITCH; a write of of_lane.json or a call of of_lane.set_switch still counts."""
    lane = re.search(r"of_lane\.json[\"']\s*\)\s*,\s*[\"']w|of_lane\.set_switch\(|_ofl\w*\.set_switch\(|\bL\.set_switch\(", src)
    own = OWN_SWITCH.search(src)
    if own and own.group(1) != "of_lane.json":
        return bool(lane)
    return bool(lane or re.search(r"set_switch\(|CFG_NAME\)\s*,\s*[\"']w", src))

def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def T(i, usd, R=None, gap=None, day=None):
    return {"day": day or f"2026-12-{1 + i // 2:02d}", "usd": usd, "R": R, "gap": gap, "t": i}


def book(n, win=300.0, loss=-200.0, every=2, gap=None):
    """n trades: a win every `every`-th trade (others losses)."""
    return [T(i, win if i % every == 0 else loss, 1.5 if i % every == 0 else -1.0, gap) for i in range(n)]


OOS_PASS = {"verdict": "pass", "line": "POSEIDON full-year check: PASS", "laneA": {"n": 120, "new_halves": {
    "a": {"n": 60, "pf": 1.6}, "b": {"n": 60, "pf": 1.4}}}}


def main():
    from engine import of_grad as G
    # ---- a. the Sim gate
    st, why, _ = G.sim_gate(book(12))
    check("a under 30 trades = watching", st == "watching" and "12 / 30" in why, (st, why))
    st, why, s = G.sim_gate(book(30))                       # 15 x +300 / 15 x -200 = PF 1.5, +$1,500
    check("a 30 trades PF 1.5, +$1,500 = passed", st == "passed" and s["pf"] == 1.5 and s["usd"] == 1500, (st, why, s))
    st, why, _ = G.sim_gate(book(30, win=220, loss=-200))   # PF 1.1
    check("a PF 1.10 < 1.20 = failed", st == "failed" and "PF" in why, (st, why))
    st, why, _ = G.sim_gate(book(30, gap=3.0))
    check("a fills 3 ticks worse than the model = failed", st == "failed" and "ticks worse" in why, (st, why))
    st, why, _ = G.sim_gate(book(30, gap=1.5))
    check("a fills 1.5 ticks worse = still passed", st == "passed", (st, why))
    few = [dict(t, gap=(5.0 if i < 5 else None)) for i, t in enumerate(book(30))]
    check("a under 10 measured fills: the fill check is not judged", G.sim_gate(few)[0] == "passed", G.sim_gate(few))
    bad = [T(i, -130.0, -1.0) for i in range(12)]          # -$1,560 after 12 (stop at -$1,200 after >= 10)
    st, why, _ = G.sim_gate(bad)
    check("a early stop: net <= -6 x $200 after >= 10 trades = failed", st == "failed" and "stopped" in why, (st, why))
    check("a no early stop before 10 trades", G.sim_gate(bad[:9])[0] == "watching", G.sim_gate(bad[:9]))
    dd = [T(0, 2000.0)] + [T(i, -130.0) for i in range(1, 12)]   # +2,000 then -1,430: drawdown > $1,200, net still > 0
    check("a drawdown > 6 x risk after >= 10 trades = failed", G.sim_gate(dd)[0] == "failed", G.sim_gate(dd))
    check("a the drawdown limit follows the lane's risk ($400 a trade -> $2,400)", G.sim_gate(dd, risk_usd=400)[0] == "watching")
    late = book(30) + [T(40 + i, -500.0, -1.0, day="2026-12-30") for i in range(10)]
    check("a judged ONCE on the first 30: later losses never undo a pass", G.sim_gate(late)[0] == "passed", G.sim_gate(late))
    old = [T(i, 300.0, day="2026-11-20") for i in range(40)]
    check("a days before 2026-11-28 are not forward Sim days", G.sim_gate(old)[2]["n"] == 0)
    # ---- b. the full-year gate
    check("b no result.json = pending", G.oos_gate(None)[0] == "pending")
    check("b verdict weak = pending", G.oos_gate({"verdict": "weak", "laneA": {"n": 4}})[0] == "pending")
    check("b verdict fail = failed", G.oos_gate({"verdict": "fail", "line": "x"})[0] == "failed")
    check("b pass but no halves yet = pending", G.oos_gate({"verdict": "pass", "laneA": {}})[0] == "pending")
    check("b pass + both halves PF >= 1.30 = passed", G.oos_gate(OOS_PASS)[0] == "passed", G.oos_gate(OOS_PASS))
    h = json.loads(json.dumps(OOS_PASS)); h["laneA"]["new_halves"]["b"]["pf"] = 1.25
    check("b a half at PF 1.25 = failed", G.oos_gate(h)[0] == "failed", G.oos_gate(h))
    h = json.loads(json.dumps(OOS_PASS)); h["laneA"]["new_halves"]["a"]["n"] = 8
    check("b a half under 10 trades = pending", G.oos_gate(h)[0] == "pending", G.oos_gate(h))
    # ---- c. the whole gate
    check("c Sim passed + year pending = watching", G.evaluate(book(30), None)["status"] == "watching")
    d = G.evaluate(book(30), OOS_PASS)
    check("c Sim passed + year passed = graduated", d["status"] == "graduated" and "GRADUATED" in d["line"], d["line"])
    check("c a stopped paper ladder = failed", G.evaluate(book(30), OOS_PASS, {"stopped": {"why": "x"}})["status"] == "failed")
    check("c year failed = failed even with a good Sim book", G.evaluate(book(30), {"verdict": "fail"})["status"] == "failed")
    w = G.evaluate(book(6), None)
    check("c progress: 24 left, an ETA in trading days", w["sim"]["left"] == 24 and w["sim"]["eta_days"] >= 24, w["sim"])
    # ---- d. the PC block
    with tempfile.TemporaryDirectory() as td:
        z = G.tiny(td)                    # day-autotruth: the PC's 17:15 ET post had ck.og null; now it always reports
        check("d never set up = watching 0 of 30, lane OFF (never None)", isinstance(z, dict) and z["n"] == 0 and z["need"] == 30
              and z["on"] == 0 and z["st"] == "w" and "err" not in z, z)
        check("d never set up: the pillar says how to start", G.pillar_words(z) == "Sim lane OFF (/oflane on)", G.pillar_words(z))
        os.makedirs(os.path.join(td, "research", "evalplan"))
        json.dump({"stopped": True}, open(os.path.join(td, "research", "evalplan", "ladder.json"), "w"))   # odd shape: not a dict
        os.makedirs(os.path.join(td, "research", "orderflow", "oos"))
        json.dump({"verdict": "weak", "laneA": [1, 2]}, open(os.path.join(td, "research", "orderflow", "oos", "result.json"), "w"))
        z2 = G.tiny(td)
        check("d odd ladder / year-check shapes: still a block", isinstance(z2, dict) and z2["n"] == 0 and "err" not in z2, z2)
        os.remove(os.path.join(td, "research", "evalplan", "ladder.json"))
        os.remove(os.path.join(td, "research", "orderflow", "oos", "result.json"))
        _ev = G.evaluate
        G.evaluate = lambda *a, **k: 1 / 0
        try:
            z3 = G.tiny(td)
        finally:
            G.evaluate = _ev
        check("d a fault inside = the zero block + err (never None)", isinstance(z3, dict) and z3["n"] == 0 and z3.get("err") == "ZeroDivisionError", z3)
        bad = {"closes": [{"day": "2026-12-02", "pnl": "x"}, {"day": "2026-12-02", "pnl": 50.0, "t": "y"}]}
        check("d a bad close row is skipped, the good one counted", [t["usd"] for t in G.lane_sim(bad)] == [50.0], G.lane_sim(bad))
        os.makedirs(os.path.join(td, "data"))
        closes = [{"day": t["day"], "t": t["t"], "pnl": t["usd"], "id": f"L|{i}", "R": t["R"], "gap": 0.5} for i, t in enumerate(book(7))]
        json.dump({"on": True, "account": "Sim101", "risk_usd": 200}, open(os.path.join(td, "data", "of_lane.json"), "w"))
        json.dump({"day": "2026-12-04", "closes": closes, "trades": [{"day": "2026-12-04", "status": "closed", "filled": 1, "pnl": 300.0,
                                                                     "R": 2.0}]}, open(os.path.join(td, "data", "of_lane_state.json"), "w"))
        now = 1796400000.0     # 2026-12-04 ~ midday ET
        og = G.tiny(td, now=now)
        size = len(json.dumps(og, separators=(",", ":")))
        check("d og: on, Sim101, 7 / 30, PF, $, watching, year pending", og and og["on"] == 1 and og["a"] == "Sim101" and og["n"] == 7
              and og["need"] == 30 and og["st"] == "w" and og["ss"] == "w" and og["y"] == "p" and og["usd"] == 600 and og["pf"] == 2.0, og)
        check("d og <= 200 bytes", size <= 200, size)
        check("d today's words: 'won +2.0R'", og.get("td") == "won +2.0R", og)
        check("d runner heartbeat absent -> run 0", og.get("run") == 0, og)
        json.dump({"pid": 1, "t": int(now) - 30}, open(os.path.join(td, "data", "of_lane_run.json"), "w"))
        check("d runner heartbeat 30 s old -> run 1", G.tiny(td, now=now).get("run") == 1)
        json.dump({"on": True, "account": "MFFU123456"}, open(os.path.join(td, "data", "of_lane.json"), "w"))
        check("d a non-Sim account never goes out by name", G.tiny(td, now=now)["a"] == "not Sim")
        os.makedirs(os.path.join(td, "research", "orderflow", "oos"), exist_ok=True)
        json.dump(OOS_PASS, open(os.path.join(td, "research", "orderflow", "oos", "result.json"), "w"))
        check("d the PC reads the repo's full-year result", G.tiny(td, now=now)["y"] == "y")
    # ---- e. the checklist
    from engine import pc_checklist as C
    og = {"on": 1, "a": "Sim101", "n": 3, "need": 30, "pf": 1.4, "usd": 120, "dd": 80, "st": "w", "ss": "w", "y": "p"}
    b = C.block({}, tr={"on": True, "d": 316, "of": 60}, og=og)
    ofp = next(p for p in b["pl"] if p[0] == "OF")
    check("e ck carries og", b.get("og") == og, b)
    check("e OF pillar: ticks + 'Sim lane ON: 3/30 trades, PF 1.40, +$120; year check pending'",
          "recording ticks" in ofp[2] and "Sim lane ON: 3/30 trades, PF 1.40, +$120; year check pending" in ofp[2], ofp)
    b0 = C.block({}, tr={"on": True, "d": 316, "of": 60})
    check("e no og: the old OF pillar, no og key", "og" not in b0 and next(p for p in b0["pl"] if p[0] == "OF")[2] ==
          "recording ticks: 316 of 60 study days", b0)
    check("e lane OFF with no trades says how to start", G.pillar_words({"on": 0, "n": 0}) == "Sim lane OFF (/oflane on)")
    check("e graduated says the owner's yes", "GRADUATED (your yes)" in G.pillar_words(dict(og, st="g")))
    check("e ck stays small with og (<= 900 bytes)", len(json.dumps(b, separators=(",", ":"))) <= 900, len(json.dumps(b)))
    # ---- f. engine/of_lane closes
    from engine import of_lane as L

    class Ad:
        legs = []
        history = [{"entry_t": 1000, "filled": 2, "fill_px": 100.5, "closed": "target"}]

        def read_order(self, oid):
            return {"state": "FILLED", "avg": 102.5} if oid == "T1" else {"state": "CANCELLED"}

    S = {"trades": [{"id": "L|r1", "row_id": "r1", "day": "2026-12-04", "d": 1, "status": "open", "entry_t": 1000, "stop": 99.5,
                     "entry_id": "E1", "stop_id": "S1", "target_id": "T1", "how": "limit"}], "closes": [], "log": [],
         "paper": {"rows": [{"id": "r1", "fill": 101.0, "fill_e5": 100.0}]}}
    L._sync_trades(S, Ad(), 2000, 102.0)
    c = (S["closes"] or [{}])[-1]
    check("f a closed Sim trade's close row carries R and the fill vs the E5 model (+2 ticks worse)",
          c.get("R") == 2.0 and c.get("gap") == 2.0 and c.get("q") == 2, c)
    check("f no paper row -> gap None", L._model_gap({"paper": {"rows": []}}, {"row_id": "x", "fill_px": 1, "d": 1}) is None)
    check("f the E5 fill wins over the original fill; short side signs right",
          L._model_gap({"paper": {"rows": [{"id": "r", "fill": 50.0, "fill_e5": 100.0}]}}, {"row_id": "r", "fill_px": 99.75, "d": -1}) == 1.0)
    # ---- g. the cloud tracker
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import of_graduate as OG
    with tempfile.TemporaryDirectory() as td:
        dec = os.path.join(td, "decisions.json")
        json.dump({"v": 1, "items": [{"id": "x", "status": "open"}]}, open(dec, "w"))
        out = os.path.join(td, "graduation.json")
        oos = os.path.join(td, "oos.json")
        lad = os.path.join(td, "ladder.json")
        days = os.path.join(td, "pc_days")
        say = []
        r = OG.run(no_net=True, say=say.append, out=out, decisions=dec, pc_days=days, oos_path=oos, ladder_path=lad)
        check("g nothing anywhere: watching, 0 trades, no card", r["status"] == "watching" and r["card"] == "not due"
              and r["sim"]["all"]["n"] == 0 and os.path.exists(out), r.get("line"))
        os.makedirs(os.path.join(days, "2026-12-02", "of"))
        rows = [{"id": f"L|{i}", "day": "2026-12-02", "R": 1.5 if i % 2 == 0 else -1.0, "usd_1": 5.0, "fill_gap_ticks": 0.5}
                for i in range(30)] + [{"id": "h", "day": "2026-12-02", "hedge_refused": True}]
        with gzip.open(os.path.join(days, "2026-12-02", "of", "NQ_lane.json.gz"), "wt", encoding="utf-8") as fh:
            json.dump({"sim_rows": rows}, fh)
        dr = OG.day_rows(days)
        check("g day files: 30 trades (the guard-refusal row is not a trade), $ = R x $200", len(dr) == 30 and dr[0]["usd"] == 300.0, dr[:2])
        # red team day-of-ready-rt: a row with q uses the Sim $ after costs (usd_1 x q) and the fill vs the E5 model (gap_e5)
        d2 = os.path.join(td, "pc_days2")
        os.makedirs(os.path.join(d2, "2026-12-03", "of"))
        with gzip.open(os.path.join(d2, "2026-12-03", "of", "NQ_lane.json.gz"), "wt", encoding="utf-8") as fh:
            json.dump({"sim_rows": [{"id": "L|q", "day": "2026-12-03", "R": 2.0, "usd_1": 18.1, "q": 10, "fill_gap_ticks": 0.0,
                                     "gap_e5": 3.0}]}, fh)
        dq = OG.day_rows(d2)
        check("g day files with q: $ = usd_1 x q (after costs, not R x $200); gap = vs the E5 model",
              dq and dq[0]["usd"] == 181.0 and dq[0]["gap"] == 3.0 and dq[0]["est"] is False, dq)
        Sx = {"trades": [{"id": "L|r9", "row_id": "r9", "day": "2026-12-03", "d": 1, "status": "closed", "filled": 10, "fill_px": 100.5,
                          "exit_px": 110.5, "R": 2.0, "how": "limit"}],
              "paper": {"rows": [{"id": "r9", "fill": 100.5, "fill_e5": 100.0}]}}
        sr = L.sim_rows(Sx, "2026-12-03")
        check("g engine/of_lane.sim_rows carries q and gap_e5 (the ladder's fill_gap_ticks unchanged, vs the original fill)",
              sr and sr[0]["q"] == 10 and sr[0]["gap_e5"] == 2.0 and sr[0]["fill_gap_ticks"] == 0.0
              and round(sr[0]["usd_1"] * sr[0]["q"], 2) == round((110.5 - 100.5) * 10 * L.PV - L.COMM * 10, 2), sr)
        r = OG.run(no_net=True, say=say.append, out=out, decisions=dec, pc_days=days, oos_path=oos, ladder_path=lad)
        check("g Sim passed, year pending: watching, no card", r["status"] == "watching" and r["sim"]["status"] == "passed"
              and r["card"] == "not due", r.get("why"))
        json.dump(OOS_PASS, open(oos, "w"))
        r = OG.run(no_net=True, dry_run=True, say=say.append, out=out, decisions=dec, pc_days=days, oos_path=oos, ladder_path=lad)
        check("g dry run: graduated but nothing written", r["status"] == "graduated" and r["card"] == "dry run"
              and len(json.load(open(dec))["items"]) == 1)
        r = OG.run(no_net=True, say=say.append, out=out, decisions=dec, pc_days=days, oos_path=oos, ladder_path=lad)
        items = json.load(open(dec))["items"]
        cd = next((i for i in items if i["id"] == "poseidon-graduated"), {})
        check("g graduated: ONE Decide card 'POSEIDON graduated: put it on Zlarior 25K #2 at $100 a trade?'",
              r["card"] == "added" and cd.get("question") == "POSEIDON graduated: put it on Zlarior 25K #2 at $100 a trade?", cd)
        check("g the card: yes/no/later, open, $ in impact, a number impact_usd, never armed", cd.get("options") == ["yes", "no", "later"]
              and cd.get("status") == "open" and "$" in cd.get("impact", "") and isinstance(cd.get("impact_usd"), (int, float))
              and "NOT armed" in cd.get("applies", "") and "phrase yourself" in cd.get("applies", ""), cd)
        r = OG.run(no_net=True, say=say.append, out=out, decisions=dec, pc_days=days, oos_path=oos, ladder_path=lad)
        check("g never twice (exists)", r["card"] == "exists" and sum(1 for i in json.load(open(dec))["items"]
                                                                    if i["id"] == "poseidon-graduated") == 1)
        items = json.load(open(dec))["items"]
        for i in items:
            if i["id"] == "poseidon-graduated":
                i["status"] = "answered"
        json.dump({"v": 1, "items": items}, open(dec, "w"))
        r = OG.run(no_net=True, say=say.append, out=out, decisions=dec, pc_days=days, oos_path=oos, ladder_path=lad)
        check("g an answered card is never re-added", r["card"] == "exists")
        og = {"on": 1, "a": "Sim101", "n": 31, "need": 30, "pf": 0.9, "usd": -300, "dd": 900, "st": "f", "ss": "f", "y": "p", "run": 1}
        r = OG.run(say=say.append, fetch=lambda: {"t": 5, "ck": {"og": og}}, out=out, decisions=dec, pc_days=days, oos_path=oos,
                   ladder_path=lad)
        check("g the PC's og (more trades than the day files) wins: Sim failed -> failed", r["status"] == "failed"
              and r["sim_source"].startswith("the PC") and r["lane"]["run"] == 1, (r.get("status"), r.get("sim_source")))
        r = OG.run(say=say.append, fetch=lambda: {"t": 5, "ck": {"og": dict(og, n=3)}}, out=out, decisions=dec, pc_days=days,
                   oos_path=oos, ladder_path=lad)
        check("g fewer trades in og than the day files: the day files win", r["sim_source"].startswith("the PC's shipped day"), r["sim_source"])
        r = OG.run(say=say.append, fetch=lambda: (_ for _ in ()).throw(OSError("net")), out=out, decisions=dec, pc_days=days,
                   oos_path=oos, ladder_path=lad)
        check("g a network error is soft", "error" not in r and r["sim_source"].startswith("the PC's shipped day"), r.get("sim_source"))
    # ---- h. out-of-sample halves
    sp = importlib.util.spec_from_file_location("oos_run_t", os.path.join(ROOT, "research", "orderflow", "oos", "run.py"))
    M = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(M)
    tr = [{"day": f"2026-01-0{i}", "R": r, "U": u} for i, (r, u) in enumerate([(1, 10), (-1, -5), (2, 20), (-1, -10)], 1)]
    hv = M.halves_pf(tr, "R", "U", [f"2026-01-0{i}" for i in range(1, 5)])
    check("h halves by date: a = older 2 (PF 2.0), b = newer 2 (PF 2.0)", hv["a"]["n"] == 2 and hv["a"]["pf"] == 2.0 and hv["b"]["n"] == 2
          and hv["a"]["to"] < hv["b"]["from"], hv)
    check("h no out-of-sample days = None", M.halves_pf([], "R", "U", []) is None)
    import of_oos_night as ON
    res = ON.result_of({"books": {"first": {"new": {"n": 30, "mean_R": 0.3, "pf": 1.5}, "new_halves": hv}}})
    check("h result.json carries laneA.new_halves", res["laneA"]["new_halves"] == hv, res["laneA"])
    # ---- i. the switch persists
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "data"))
        ok, msg = L.set_switch(True, account="Sim101", root=td)
        c1 = L.load_cfg(td)
        L.refresh_account(td)
        L.loop_should_stop(td, None, 1796400000)
        L.status_text(td)
        L.tg_text("status", td, 1796400000)
        check("i /oflane on stays on after the morning re-pick, a stop check, status and /oflane status", ok and c1["on"]
              and L.load_cfg(td)["on"] is True and L.load_cfg(td)["account"] == "Sim101", L.load_cfg(td))
        txt = L.tg_text("status", td, 1796400000)
        check("i /oflane status shows the graduation line", "🎓 Graduation (watching): 0 of 30 practice trades" in txt, txt)
        on = L.tg_text("on", td, 1796400000)
        check("i /oflane on says it stays on until /oflane off", "Stays ON (also after updates and restarts) until /oflane off" in on, on)
    writers = []
    for base in ("engine", "tools", "server.py"):
        p0 = os.path.join(ROOT, base)
        files = [p0] if p0.endswith(".py") else [os.path.join(dp, f) for dp, _, fs in os.walk(p0) for f in fs if f.endswith(".py")]
        for f in files:
            if f.endswith(os.path.join("engine", "of_lane.py")) or os.sep + "web_public" + os.sep in f:
                continue
            if writes_of_switch(open(f, encoding="utf-8", errors="replace").read()):
                writers.append(os.path.relpath(f, ROOT))
    check("i nothing but engine/of_lane (+ Telegram /oflane through it) writes the switch", writers == [], writers)
    # f2-pcreds: the classifier itself. A module with its OWN switch file (engine/blitz_lane: CFG_NAME = "blitz_lane.json";
    # engine/ofgitpush: SWITCH = ...data/of_gitpush.json) may set_switch its own file; a write of of_lane.json is still caught anywhere
    own_ok = 'SWITCH = os.path.join(ROOT, "data", "of_gitpush.json")\ndef set_switch(on):\n    _write_json(SWITCH, {"on": on})\nset_switch(True)\n'
    own_bad = own_ok + 'json.dump({"on": False}, open(os.path.join(ROOT, "data", "of_lane.json"), "w"))\n'
    via_lane = 'SWITCH = os.path.join(ROOT, "data", "of_gitpush.json")\nfrom engine import of_lane\nof_lane.set_switch(False, "x")\n'
    plain = 'from engine import of_lane as L\nL.set_switch(False, "x")\n'
    check("i the switch check: an own switch (SWITCH / CFG_NAME of another file) is allowed; of_lane.json writes and of_lane.set_switch are still caught",
          not writes_of_switch(own_ok) and writes_of_switch(own_bad) and writes_of_switch(via_lane) and writes_of_switch(plain),
          [writes_of_switch(x) for x in (own_ok, own_bad, via_lane, plain)])
    n_ok = sum(RES)
    print(f"\n{n_ok}/{len(RES)} passed")
    return 0 if n_ok == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
