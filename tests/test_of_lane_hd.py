"""w1211 of-live: POSEIDON's HC / DF practice rows on the order-flow lane's Sim account (engine/of_lane.hd_step), driven through
the REAL lane tick on a fake NinjaTrader (tests/test_of_lane.Rig: synthetic tick days, temp folders, Sim102 only).
  a. every HC / DF lane trade = engine/of_hc on the same ticks' 5m bars (= engine/of_candidates, FROZEN): rule, side, stop;
     at most ONE a day; market entry, 2R from the fill, closed by stop / target / 15:55; closes carry "rule"
  b. hd_on absent / false = lane A exactly as before (no H| row at all)
  c. lane A's day cap / first-signal rank never count an HC / DF entry; the lane A graduation (of_grad.lane_sim) skips HC / DF
     closes; of_grad.hd_sim + g10_gate count them (watching / failed / passed)
  d. the one-time switch-on (engine/ops_checks.of_lane_seed): writes ON + hd_on for Sim102 once; never over an existing switch
     (an owner OFF stays OFF), never twice, LE_OFLANE_SEED=0 / data/of_lane_seed_off = never; the ops tick calls it first
    python -X utf8 -m tests.test_of_lane_hd
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def expected(g, d0, d1):
    """The HC / DF decision on the same tick files the lane reads (first event of the day; HC wins a tie)."""
    from engine import of_candidates as C, of_hc as H, of_paper as OP
    R0 = OP.summary_of(OP._read_live(d0, g.nd), d0)
    R1 = OP.summary_of(OP._read_live(d1, g.nd), d1)
    s = H.session([R0["bars"], R1["bars"]], d1)
    if s is None:
        return None, None
    ev = [(H.first_event(nm, s), nm) for nm in ("HC", "DF")]
    ev = [(e, nm) for e, nm in ev if e is not None and e[0] < len(s["o"])]
    if not ev:
        return None, s
    e, nm = min(ev, key=lambda x: (x[0][0], x[1] != "HC"))
    return {"rule": nm, "d": e[1], "stop": round(e[2], 2), "entry_i": e[0],
            "risk": (float(s["o"][e[0]]) - e[2]) * e[1], "cap": C.CAPS[nm]}, s


def main():
    from engine import of_grad as G, of_lane as L, ops_checks as OC
    from tests.test_of_lane import Rig
    L.STEP_EVERY = 25
    sp = importlib.util.spec_from_file_location("t_sim_hd", os.path.join(ROOT, "research", "orderflow", "of_sim.py"))
    Sim = importlib.util.module_from_spec(sp); sp.loader.exec_module(Sim)
    W = Sim.world(9, "planted", seed=31, lvl=True, keep_ticks=True)
    days = W["days"]
    bad, n_hd, n_days_hd, notes, closes_rule = [], 0, 0, [], []
    lane_a_ok = []
    for k in range(1, len(days)):
        d0, d1 = days[k - 1], days[k]
        with tempfile.TemporaryDirectory() as td:
            g = Rig(td, W, d0, d1, cfg={"hd_on": True, "max_per_day": 1})
            g.run(g.hm(9, 25), g.hm(16, 6))
            S = g.S()
            hd = [t for t in S["trades"] if t.get("rule")]
            want, s = expected(g, d0, d1)
            filled = [t for t in hd if t.get("filled")]
            if len(filled) > 1:
                bad.append((d1, "more than one HC / DF entry", hd))
            if want is None:
                if hd:
                    bad.append((d1, "HC / DF row without an event", hd))
            else:
                n_days_hd += 1
                t0 = hd[0] if hd else None
                if t0 is None:
                    bad.append((d1, "event but no HC / DF row", want))
                elif (t0["rule"], t0["d"]) != (want["rule"], want["d"]) or ("stop" in t0 and t0.get("stop") is not None
                                                                           and abs(float(t0["stop"]) - want["stop"]) > 1e-6):
                    bad.append((d1, "rule / side / stop differ", t0, want))
                elif t0.get("filled"):
                    n_hd += 1
                    o = g.fake.orders.get(t0.get("target_id") or "")
                    tgt = t0["fill_px"] + 2 * (t0["fill_px"] - t0["stop"])
                    if not o or abs(o["limit"] - tgt) > 0.25 + 1e-9 or t0["how"] != "market":
                        bad.append((d1, "target not 2R from the fill / not market", t0, o))
                    if t0["status"] != "closed" or t0.get("why") not in ("stop", "target", "flat time", "closed"):
                        bad.append((d1, "not closed by stop / target / 15:55", t0))
                else:
                    notes.append(t0.get("why"))
            closes_rule += [c for c in S["closes"] if c.get("rule")]
            # c. lane A's own count never sees an HC / DF entry
            la = L.day_entries(S, d1, None)
            lane_a_ok.append(la == len({L._ekey(t["entry_t"]) for t in S["trades"] if not t.get("rule") and t.get("day") == d1
                                         and (t.get("filled") or t.get("status") in L.ENTRY_STATUSES)}))
            g.ad.release_lock()
    check(f"a. every HC / DF lane row = engine/of_hc on the same ticks (rule, side, stop), <= 1 entry a day, market, 2R from the "
          f"fill, closed by stop / target / 15:55 ({n_days_hd} event days, {n_hd} filled, refused: {notes})",
          not bad and n_days_hd >= 1, bad[:3])
    check("a. HC / DF closes carry their rule (the graduation can tell them from lane A)",
          all(c["rule"] in ("HC", "DF") for c in closes_rule) and len(closes_rule) == n_hd, closes_rule[:3])
    check("c. lane A's day count never includes an HC / DF entry", all(lane_a_ok), lane_a_ok)
    # b. hd_on absent = no H| rows
    d0, d1 = days[0], days[1]
    with tempfile.TemporaryDirectory() as td:
        g = Rig(td, W, d0, d1, cfg={"max_per_day": 1})
        g.run(g.hm(9, 25), g.hm(11, 0))
        S = g.S()
        g.ad.release_lock()
    check("b. hd_on absent (every existing switch file) -> no HC / DF row (lane A exactly as before)",
          not any(t.get("rule") for t in S["trades"]) and "hd_done" not in S, [t["id"] for t in S["trades"]])
    # c. graduation split
    S = {"closes": [{"day": "2026-12-14", "t": 1, "pnl": 300.0, "R": 2.0, "id": "L|a", "gap": 0.5},
                    {"day": "2026-12-14", "t": 2, "pnl": -150.0, "R": -1.0, "id": "H|2026-12-14|HC", "rule": "HC", "gap": 1.0}]}
    check("c. of_grad.lane_sim (lane A's gate) skips HC / DF closes; hd_sim takes only them",
          [x["id"] for x in G.lane_sim(S)] == ["L|a"] and [x["id"] for x in G.hd_sim(S)] == ["H|2026-12-14|HC"])
    yr = {"n": 96, "pf": 1.22, "h1": 900, "h2": 1073}
    ten = [{"day": f"2026-12-{14 + i:02d}", "usd": 300.0 if i % 2 else -150.0, "gap": 1.0} for i in range(10)]
    check("c. g10_gate: 9 trades = watching; 10 ok + year ok = passed; year under the bar = failed; bad fills / errors / "
          "3 full losses = failed; no year = watching",
          G.g10_gate(ten[:9], yr)[0] == "watching" and G.g10_gate(ten, yr)[0] == "passed"
          and G.g10_gate(ten, {**yr, "pf": 1.1})[0] == "failed"
          and G.g10_gate([{**t, "gap": 3.0} for t in ten], yr)[0] == "failed"
          and G.g10_gate(ten, yr, errors=1)[0] == "failed"
          and G.g10_gate([{"day": "2026-12-14", "usd": -1300.0}], yr)[0] == "failed"
          and G.g10_gate(ten, None)[0] == "watching",
          [G.g10_gate(ten[:9], yr), G.g10_gate(ten, yr), G.g10_gate(ten, None)])
    # d. the one-time switch-on
    import datetime as dt
    from zoneinfo import ZoneInfo
    t = int(dt.datetime(2026, 12, 11, 17, 5, tzinfo=ZoneInfo("America/New_York")).timestamp())
    with tempfile.TemporaryDirectory() as td:
        r1 = OC.of_lane_seed(t, root=td)
        cfg = json.load(open(os.path.join(td, "data", "of_lane.json")))
        lc = L.load_cfg(td)
        json.dump({**cfg, "on": False}, open(os.path.join(td, "data", "of_lane.json"), "w"))    # the owner says /oflane off
        r2 = OC.of_lane_seed(t + 300, root=td)
        off_kept = json.load(open(os.path.join(td, "data", "of_lane.json")))["on"] is False
        os.remove(os.path.join(td, "data", "of_lane.json"))                                    # even a deleted switch: never twice
        r3 = OC.of_lane_seed(t + 600, root=td)
    check("d. seed: absent switch -> ON for Sim102 + hd_on, auto account, $200 lane A / $410 HC-DF, said why",
          r1 == "seeded" and cfg["on"] is True and cfg["account"] == "Sim102" and cfg["hd_on"] is True and lc["on"] is True
          and lc["hd_on"] is True and not L.sim_problem(lc["account"]) and "2026-12-11" in cfg["account_note"], (r1, cfg))
    check("d. seed never over an existing switch (an owner OFF stays OFF) and never twice (marker)",
          r2 is None and off_kept and r3 is None, (r2, off_kept, r3))
    with tempfile.TemporaryDirectory() as td:
        os.environ["LE_OFLANE_SEED"] = "0"
        r4 = OC.of_lane_seed(t, root=td)
        os.environ.pop("LE_OFLANE_SEED")
        os.makedirs(os.path.join(td, "data"), exist_ok=True)
        open(os.path.join(td, "data", "of_lane_seed_off"), "w").close()
        r5 = OC.of_lane_seed(t, root=td)
        made = os.path.exists(os.path.join(td, "data", "of_lane.json"))
    check("d. LE_OFLANE_SEED=0 / data/of_lane_seed_off -> never seeded", r4 is None and r5 is None and not made, (r4, r5))
    src = open(os.path.join(ROOT, "engine", "ops_checks.py"), encoding="utf-8").read()
    i_seed, i_kick = src.find("        of_lane_seed(now)"), src.find("        of_lane_kick(now)")
    check("d. the scheduled ops tick seeds BEFORE the runner kick (so the same run can start it on a weekday morning)",
          0 < i_seed < i_kick, (i_seed, i_kick))
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "data"))
        json.dump({"on": True, "account": "Sim102"}, open(os.path.join(td, "data", "of_lane.json"), "w"))
        m1 = L.set_hd(True, root=td)
        c1 = json.load(open(os.path.join(td, "data", "of_lane.json")))
        m2 = L.set_hd(False, root=td)
        c2 = json.load(open(os.path.join(td, "data", "of_lane.json")))
    check("d. --hd on / off flips only hd_on (the lane switch and account untouched)",
          c1["hd_on"] is True and c2["hd_on"] is False and c2["on"] is True and c2["account"] == "Sim102" and "ON" in m1, (m1, m2))
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
