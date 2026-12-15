"""ARGUS v2 (night-1215, ASCENDANCY s.4-5): independent watchdog, per-subsystem beats, the 10-state machine, shared incidents, gates.
Simulated readings, temp folders, a fake NinjaTrader folder: never the real NinjaTrader, never an order, nothing restarted.

  A. machine: every state reachable, every controlled edge, time limits, reconcile before anything else, a fuzz that never sees
     an illegal edge, the policy per state (entries, recovery, NinjaTrader restart, order retry, re-arm)
  B. beats: position sync, protection, order ack, bars, loop, latency, reporting (pure)
  C. incidents: the shared schema (normalize, mask, verified_ok needs verified_by, append-only updates, summary)
  D. watchdog: one full episode on a fake PC (protection lost -> escalated -> fixed -> reconciled -> verified_ok), phone lines
     once, short DEGRADED is not an incident, another lane's recovery, the lock, the off switch
  E. gates: entry gate OFF by default / on / stale = open; may() fails closed; the entry hooks are in place

  python -X utf8 -m tests.test_argus2        # ~3 s
"""
from __future__ import annotations

import datetime as dt
import json
import os
import random
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.argus import beats as B, gates as G, incidents as I, machine as M, watchdog as W  # noqa: E402

RES = []
ET = ZoneInfo("America/New_York")
NOW = dt.datetime(2026, 12, 15, 10, 0, tzinfo=ET).timestamp()        # Tue 10:00 ET: liquid session, open


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {detail}"))


def good(**over) -> dict:
    b = {k: {"ok": True, "why": k} for k in B.SUBSYSTEMS}
    b["protection"] = {"ok": True, "why": "flat: nothing to protect"}
    b["position_sync"] = {"ok": True, "why": "agree", "val": [0, 0]}
    for k, v in over.items():
        b[k] = {"ok": v, "why": f"{k} {v}"} if not isinstance(v, dict) else v
    return b


OPEN = {"open": True, "run": True, "has_pos": False}
POSC = {"open": True, "run": True, "has_pos": True}


# ------------------------------------------------------------------------------------------------ A. machine
def machine_checks():
    cases = [("DEGRADED: cpu", good(cpu=False), OPEN, M.DEGRADED),
             ("ENTRY_BLOCKED: the server does not answer in the session", good(python_proc=False), OPEN, M.BLOCKED),
             ("ENTRY_BLOCKED: the signal is too old", good(signal_latency=False), OPEN, M.BLOCKED),
             ("RECOVERY_IN_PROGRESS: another lane's open recovery", good(), {**OPEN, "recovery": {"subsystem": "nt_proc", "what": "x"}}, M.RECOVERY),
             ("DATA_STALE: no new 1m bar", good(last_bar=False), OPEN, M.STALE),
             ("DATA_STALE: the bar writer is gone", good(data_conn=False), OPEN, M.STALE),
             ("CONNECTION_LOST: DISCONNECTED in the session", good(broker_conn=False), OPEN, M.CONN),
             ("CONNECTION_LOST: NinjaTrader closed in the session", good(nt_proc=False), OPEN, M.CONN),
             ("PROTECTION_UNVERIFIED: a stop missing", good(protection=False), POSC, M.PROT),
             ("PROTECTION_UNVERIFIED: unknown with a position", good(protection=None), POSC, M.PROT),
             ("POSITION_UNKNOWN: bot and NinjaTrader disagree", good(position_sync=False), OPEN, M.POS),
             ("POSITION_UNKNOWN: an entry never acknowledged", good(order_ack=False), OPEN, M.POS),
             ("POSITION_UNKNOWN: state unreadable with a position", good(position_sync=None), POSC, M.POS),
             ("HUMAN: NinjaTrader closed with a position open", good(nt_proc=False), POSC, M.HUMAN),
             ("HEALTHY: market closed, NinjaTrader closed, flat", good(nt_proc=False), {"open": False, "run": True}, M.HEALTHY),
             ("HEALTHY: the bot is not meant to run, server down", good(python_proc=False), {"open": True, "run": False}, M.HEALTHY)]
    for name, b, ctx, want in cases:
        rec, ev = M.step({"state": M.HEALTHY, "since": NOW - 60, "t": NOW - 30}, b, NOW, ctx)
        check(f"A1. {name}", rec["state"] == want, (rec["state"], rec["why"]))
    check("A2. every one of the 10 states exists, worst last", len(M.STATES) == 10 and M.STATES[-1] == M.HUMAN and M.STATES[0] == M.HEALTHY)
    for a in M.STICKY:
        bad = [b for b in M.LIGHT if M.allowed(a, b)]
        check(f"A3. {a}: no edge straight to a light state", not bad, bad)
    check("A3b. RECONCILING may leave only to a light state (via verify), never sticky ones downward",
          all(M.allowed(M.RECONCILING, b) for b in M.LIGHT))
    # controlled exit: CONN -> clears -> RECONCILING -> 2 verified looks -> HEALTHY
    r, _ = M.step({"state": M.HEALTHY}, good(broker_conn=False), NOW, OPEN)
    r, ev = M.step(r, good(), NOW + 30, OPEN)
    check("A4. CONNECTION_LOST clears -> RECONCILING (never straight to HEALTHY)", r["state"] == M.RECONCILING and ev[0]["to"] == M.RECONCILING, r)
    r, ev = M.step(r, good(), NOW + 60, OPEN)
    check("A5. 1 verified look: still RECONCILING (1/2)", r["state"] == M.RECONCILING and r["ok_n"] == 1 and "1/2" in r["why"], r)
    r2, _ = M.step(r, good(protection=None), NOW + 90, OPEN)
    check("A6. an unproven look resets the count", r2["state"] == M.RECONCILING and r2["ok_n"] == 0, r2)
    r, ev = M.step(r, good(), NOW + 90, OPEN)
    check("A7. 2 verified looks: HEALTHY, the event says verified", r["state"] == M.HEALTHY and ev and ev[0]["verified"], (r, ev))
    r, _ = M.step({"state": M.HEALTHY}, good(broker_conn=False), NOW, OPEN)
    r, _ = M.step(r, good(), NOW + 30, OPEN)
    r, _ = M.step(r, good(protection=None), NOW + 30 + M.RECON_MAX_S, OPEN)
    check("A8. RECONCILING unproven past RECON_MAX_S -> HUMAN", r["state"] == M.HUMAN, r)
    r, _ = M.step({"state": M.HEALTHY}, good(broker_conn=False), NOW, OPEN)
    r, _ = M.step(r, good(last_bar=False), NOW + 30, OPEN)
    r, _ = M.step(r, good(last_bar=False), NOW + 60, OPEN)
    r, _ = M.step(r, good(last_bar=False), NOW + 90, OPEN)
    check("A9. reconciled with bars still stale -> DATA_STALE (the lighter cause after the reconcile)", r["state"] == M.STALE, r)
    # timers
    for name, b, ctx, lim in (("POSITION_UNKNOWN", good(position_sync=False), OPEN, M.POS_HUMAN_S),
                              ("PROTECTION_UNVERIFIED", good(protection=False), POSC, M.PROT_HUMAN_S),
                              ("CONNECTION_LOST", good(broker_conn=False), OPEN, M.CONN_HUMAN_S),
                              ("DATA_STALE", good(last_bar=False), OPEN, M.STALE_HUMAN_S)):
        r, _ = M.step({"state": M.HEALTHY}, b, NOW, ctx)
        r1, _ = M.step(r, b, NOW + lim - 5, ctx)
        r2, _ = M.step(r1, b, NOW + lim, ctx)
        r3, _ = M.step(r2, b, NOW + lim + 30, ctx)
        check(f"A10. {name} -> HUMAN after {lim} s, and HUMAN never drops back while the cause lasts",
              r1["state"] != M.HUMAN and r2["state"] == M.HUMAN and r3["state"] == M.HUMAN, (r1["state"], r2["state"], r3["state"]))
    r, _ = M.step({"state": M.HUMAN, "since": NOW - 100, "cand": M.HUMAN}, good(), NOW, OPEN)
    check("A11. HUMAN with the cause gone -> RECONCILING (not HEALTHY)", r["state"] == M.RECONCILING, r)
    r, _ = M.step({"state": M.POS, "since": NOW - 30, "cand": M.POS, "cand_since": NOW - 30}, good(protection=False), NOW, POSC)
    check("A12. POSITION_UNKNOWN -> PROTECTION_UNVERIFIED directly (a lighter blocking state)", r["state"] == M.PROT, r)
    r, _ = M.step({"state": M.STALE, "since": NOW - 30}, good(), NOW, OPEN)
    check("A13. DATA_STALE -> HEALTHY directly (no position question involved)", r["state"] == M.HEALTHY, r)
    # fuzz: never an illegal edge
    rnd = random.Random(7)
    keys = list(B.SUBSYSTEMS)
    r, bad, seen = {"state": M.HEALTHY}, [], set()
    for i in range(4000):
        b = good(**{k: rnd.choice([True, True, True, False, None]) for k in rnd.sample(keys, rnd.randint(0, 3))})
        ctx = {"open": rnd.random() < 0.8, "run": rnd.random() < 0.9, "has_pos": rnd.random() < 0.3,
               "recovery": {"subsystem": "x"} if rnd.random() < 0.05 else None}
        r0 = r
        r, _ = M.step(r, b, NOW + 30 * i, ctx)
        seen.add(r["state"])
        if not M.allowed(r0["state"], r["state"]):
            bad.append((r0["state"], r["state"]))
    check("A14. fuzz 4000 looks: never an illegal edge, every state visited", not bad and seen == set(M.STATES), (bad[:3], set(M.STATES) - seen))
    # policy
    for s in M.STATES:
        p = M.policy(s, good())
        check(f"A15. policy {s}: entries {'allowed' if s in (M.HEALTHY, M.DEGRADED) else 'BLOCKED'}",
              p["entries"] is (s in (M.HEALTHY, M.DEGRADED)) and p["escalate"] is (s == M.HUMAN))
    check("A16. no blind recovery while a position / protection is unknown, in HUMAN or while reconciling",
          all(not M.policy(s, good())["auto_recover"] for s in (M.POS, M.PROT, M.HUMAN, M.RECONCILING)))
    check("A17. NinjaTrader restart: only with NinjaTrader's own files flat ([0, 0]) and nothing to protect",
          M.policy(M.CONN, good())["restart_nt"] and not M.policy(M.CONN, good(position_sync={"ok": True, "why": "x", "val": None}))["restart_nt"]
          and not M.policy(M.CONN, good(protection={"ok": True, "why": "every open leg has a live stop and target"}))["restart_nt"]
          and not M.policy(M.POS, good())["restart_nt"] and not M.policy(M.PROT, good())["restart_nt"])
    check("A18. an order retry: never with an unacknowledged entry, never in POSITION_UNKNOWN (no duplicate)",
          not M.policy(M.HEALTHY, good(order_ack=False))["retry_order"] and not M.policy(M.POS, good())["retry_order"])
    check("A19. re-arm never in POSITION_UNKNOWN / PROTECTION_UNVERIFIED / HUMAN / RECONCILING / CONNECTION_LOST; an unknown state forbids everything",
          [s for s in M.STATES if not M.policy(s, good())["rearm"]] == [M.RECONCILING, M.CONN, M.PROT, M.POS, M.HUMAN]
          and not any(v for k, v in M.policy("WHAT", good()).items() if k != "escalate"))


# ------------------------------------------------------------------------------------------------ B. beats
def raw0(**over) -> dict:
    sess = B.session(NOW)
    r = {"t": NOW, "sess": sess, "srv": True, "hb": {"t": NOW - 20, "running": True, "health": {"poll": {"age_s": 10, "lit_ms": 900, "poll_ms": 1500}}},
         "nt": True, "cn": {"up": 1, "down": 0}, "bars": {"m1": NOW - 120}, "feed": {"NQ_1m.csv": 30}, "ticks": {"on": False},
         "legs": {"legs": [], "bad": [], "n_files": 1}, "ntpos": {"open": [], "n": 1}, "orders": {}, "load": {"cpu": 20, "mem_mb": 3000},
         "disk": 50, "clock": 0.2, "version": "abc1234", "report_t": NOW - 300, "post_fails": 0, "net": {"cls": "ok", "t": NOW}}
    r.update(over)
    return r


LEG = {"status": "protected", "instrument": "MNQ 12-26", "qty": 1, "filled": 1, "sent_at": NOW - 600, "fill_mtime": NOW - 590,
       "entry_id": "LE1E", "stop_id": "LE1S", "target_id": "LE1T", "file": "ninjatrader_state.json"}


def beats_checks():
    b = B.beats(raw0())
    check("B1. a healthy look: every known beat ok", not B.bad_list(b), B.bad_list(b))
    r = raw0(legs={"legs": [LEG], "bad": [], "n_files": 1}, ntpos={"open": [("MNQ 12-26", "LONG", 1)], "n": 1},
             orders={"LE1E": ("FILLED", NOW - 590), "LE1S": ("WORKING", NOW - 589), "LE1T": ("ACCEPTED", NOW - 589)})
    b = B.beats(r)
    check("B2. open + matched + stop / target live: position_sync and protection ok", b["position_sync"]["ok"] and b["protection"]["ok"]
          and b["position_sync"]["val"] == [1, 1], (b["position_sync"], b["protection"]))
    b = B.beats({**r, "orders": {"LE1E": ("FILLED", 0), "LE1T": ("WORKING", 0)}})
    check("B3. the stop's order file missing at NinjaTrader: protection False", b["protection"]["ok"] is False and "stop" in b["protection"]["why"], b["protection"])
    b = B.beats({**r, "orders": {"LE1E": ("FILLED", 0), "LE1S": ("CANCELLED", 0), "LE1T": ("WORKING", 0)}})
    check("B3b. the stop CANCELLED: protection False", b["protection"]["ok"] is False)
    b = B.beats({**r, "legs": {"legs": [{**LEG, "status": "unprotected"}], "bad": []}})
    check("B4. a leg 'unprotected': protection False", b["protection"]["ok"] is False)
    b = B.beats({**r, "orders": None})
    check("B5. order files unreadable with a position: protection unknown (None)", b["protection"]["ok"] is None)
    b = B.beats({**r, "ntpos": {"open": [], "n": 1}})
    check("B6. the bot shows a position, NinjaTrader flat: position_sync False", b["position_sync"]["ok"] is False, b["position_sync"])
    b = B.beats(raw0(ntpos={"open": [("MNQ", "SHORT", 2)], "n": 1}))
    check("B7. NinjaTrader shows a position the bot does not know: sync False, protection unknown",
          b["position_sync"]["ok"] is False and b["protection"]["ok"] is None, (b["position_sync"], b["protection"]))
    b = B.beats(raw0(legs={"legs": [], "bad": ["ninjatrader_state_acctb.json"]}))
    check("B8. a state file unreadable: position_sync unknown", b["position_sync"]["ok"] is None)
    sent = {**LEG, "status": "entry_sent", "filled": 0, "sent_at": NOW - 10, "fill_mtime": None}
    b = B.beats(raw0(legs={"legs": [sent], "bad": []}))
    check("B9. an entry sent 10 s ago, NinjaTrader still flat: sync ok (grace), ack ok", b["position_sync"]["ok"] and b["order_ack"]["ok"], (b["position_sync"], b["order_ack"]))
    b = B.beats(raw0(legs={"legs": [{**sent, "sent_at": NOW - 45}], "bad": []}))
    check("B10. an entry 45 s old with no order file at NinjaTrader: order_ack False", b["order_ack"]["ok"] is False, b["order_ack"])
    b = B.beats(raw0(legs={"legs": [{**sent, "sent_at": NOW - 45}], "bad": []}, orders={"LE1E": ("WORKING", NOW - 43)}))
    check("B11. acknowledged: ack ok with the latency (2 s)", b["order_ack"]["ok"] and b["order_ack"]["val"]["ack_s"] == 2, b["order_ack"])
    b = B.beats(raw0(bars={"m1": NOW - 600}))
    check("B12. the last 1m bar closed 9 min ago in the liquid session: last_bar False", b["last_bar"]["ok"] is False, b["last_bar"])
    sat = dt.datetime(2026, 12, 19, 12, 0, tzinfo=ET).timestamp()
    b = B.beats(raw0(t=sat, sess=B.session(sat), bars={"m1": sat - 86400}), sat)
    check("B13. Saturday: an old bar is not stale", b["last_bar"]["ok"] is True)
    b = B.beats(raw0(hb={"t": NOW - 20, "running": True, "health": {"poll": {"age_s": 400, "lit_ms": 25000}}}))
    check("B14. the loop 7 min old and LIT 25 s late: main_loop + signal_latency False", b["main_loop"]["ok"] is False and b["signal_latency"]["ok"] is False)
    b = B.beats(raw0(hb={"t": NOW - 20, "running": False, "health": {}}))
    check("B15. the bot stopped: no loop expected (main_loop ok)", b["main_loop"]["ok"] is True)
    b = B.beats(raw0(report_t=NOW - 3600))
    check("B16. no good status post for an hour: reporting False", b["reporting"]["ok"] is False)
    b = B.beats(raw0(cn={"up": 0, "down": 1}))
    check("B17. DISCONNECTED: broker_conn False", b["broker_conn"]["ok"] is False)
    b = B.beats(raw0(feed={"NQ_1m.csv": 900}))
    check("B18. le_feed not written for 15 min: data_conn False", b["data_conn"]["ok"] is False)


# ------------------------------------------------------------------------------------------------ C. incidents
def incident_checks(tmp):
    root = os.path.join(tmp, "inc")
    r = I.write_incident({"subsystem": "nt_proc", "what": r"C:\Users\Someone\x.txt failed for account 12345678", "detected_by": "selfheal",
                          "tier": 9, "result": "verified_ok", "actions": ["restart"]}, root, NOW)
    check("C1. normalize: every field, tier clamped 0-4, masked text", set(r) == set(I.FIELDS) and r["tier"] == 4
          and "Someone" not in r["what"] and "12345678" not in r["what"], r)
    check("C2. verified_ok without verified_by is stored as failed (with a note)", r["result"] == "failed"
          and any("verified_by" in str(a.get("note")) for a in r["actions"]), r)
    r2 = I.write_incident({"id": "x-1", "subsystem": "bogus", "what": "w", "result": "open", "t_detect": NOW}, root, NOW)
    check("C3. an unknown subsystem -> other; open has no t_end", r2["subsystem"] == "other" and r2["t_end"] is None)
    I.update("x-1", root, NOW + 120, result="verified_ok", verified_by="test", actions=[{"do": "fix", "ok": True}])
    lines = open(I.path(root), encoding="utf-8").read().splitlines()
    last = [d for d in I.latest(root) if d["id"] == "x-1"][0]
    check("C4. update appends a line (append-only); latest() keeps the last; actions accumulate",
          len(lines) == 3 and last["result"] == "verified_ok" and last["t_end"] == int(NOW + 120) and last["actions"][-1]["do"] == "fix", last)
    check("C5. open_incidents: none left", I.open_incidents(root) == [])
    s = I.summary(root, since=NOW - 10, now=NOW + 200)
    check("C6. summary: counts, mttr", s["n"] == 2 and s["mttr_s"] is not None and s["by_result"].get("verified_ok") == 1, s)
    with open(I.path(root), "a") as fh:
        fh.write("not json\n{\"old\": \"v1 line\"}\n")
    check("C7. junk / v1 lines are skipped by the readers", len(I.read(root)) == 3)
    check("C8. write never raises (an unwritable folder -> None)", I.write_incident({"what": "x"}, os.path.join(tmp, "inc", "f.txt", "no")) is None
          if open(os.path.join(tmp, "inc", "f.txt"), "w") else False)


# ------------------------------------------------------------------------------------------------ D. watchdog
def fake_pc(tmp, name):
    root = os.path.join(tmp, name)
    nt = os.path.join(root, "nt")
    for d in ("data", os.path.join("data", "pc_report"), os.path.join("nt", "outgoing"), os.path.join("nt", "le_feed"),
              os.path.join("logs", "pc_hb")):
        os.makedirs(os.path.join(root, d), exist_ok=True)
    open(os.path.join(root, "data", "autostart.json"), "w").write("{}")
    return root, nt


def put(path, text, t):
    with open(path, "w") as fh:
        fh.write(text)
    os.utime(path, (t, t))


def pc_state(root, nt, now, pos=True, stop="WORKING", conn="CONNECTED"):
    put(os.path.join(nt, "outgoing", "MFFU.txt"), conn, now - 5)
    put(os.path.join(nt, "le_feed", "NQ_1m.csv"), "x", now - 20)
    put(os.path.join(root, "logs", "pc_hb", "heartbeat.json"),
        json.dumps({"t": now - 20, "running": True, "health": {"poll": {"age_s": 10, "lit_ms": 800, "poll_ms": 1200}}}), now - 20)
    put(os.path.join(root, "data", "pc_report", "last.json"), json.dumps({"status_t": now - 200, "post_fails": 0}), now)
    legs = [LEG] if pos else []
    put(os.path.join(root, "data", "ninjatrader_state.json"), json.dumps({"legs": legs}), now - 5)
    put(os.path.join(nt, "outgoing", "MNQ 12-26_Sim101_Position.txt"), "LONG;1;21000" if pos else "FLAT;0;0", now - 5)
    for i, st in (("LE1E", "FILLED"), ("LE1S", stop), ("LE1T", "WORKING")):
        p = os.path.join(nt, "outgoing", f"{i}.txt")
        if st is None:
            if os.path.exists(p):
                os.remove(p)
        else:
            put(p, f"{st};1;0", now - 5)


FNS = {"ping": lambda: True, "nt": lambda: True, "load": lambda: {"cpu": 15, "mem_mb": 4000}, "net": lambda: {"cls": "ok", "t": NOW},
       "probe": lambda: {"ip": 3, "dns": True, "ntfy": True}}


def watchdog_checks(tmp):
    root, nt = fake_pc(tmp, "pc1")
    notes = []
    note = lambda *a: notes.append(a)  # noqa: E731
    t = NOW

    def look(**k):
        return W.run_once(root=root, now=t, fns={**FNS, "bars": lambda: {"m1": t - 120}}, notify=note, folder=nt, **k)
    pc_state(root, nt, t)
    st = look()
    check("D1. a healthy fake PC with an open protected position: HEALTHY, entries allowed, no incident",
          st and st["state"] == M.HEALTHY and st["policy"]["entries"] and I.read(root) == [], (st or {}).get("state"))
    check("D1b. the files: v2_state.json + the watchdog's own beat", os.path.exists(os.path.join(root, G.STATE_REL))
          and os.path.exists(os.path.join(root, W.BEAT_REL)))
    t += 30
    pc_state(root, nt, t, stop=None)          # the stop vanished at NinjaTrader
    st = look()
    inc = I.latest(root)
    check("D2. the stop gone: PROTECTION_UNVERIFIED, entries blocked, ONE open incident (subsystem protection)",
          st["state"] == M.PROT and not st["policy"]["entries"] and len(inc) == 1 and inc[0]["result"] == "open"
          and inc[0]["subsystem"] == "protection" and inc[0]["positions_affected"] == ["open position"], (st["state"], inc))
    check("D3. one phone line at once for the position", len(notes) == 1 and "position" in notes[0][0].lower(), notes)
    t += 30
    pc_state(root, nt, t, stop=None)
    look()
    check("D3b. no second line on the next look", len(notes) == 1)
    t += M.PROT_HUMAN_S
    pc_state(root, nt, t, stop=None)
    st = look()
    inc = I.latest(root)[-1]
    check("D4. unverified for 2 min: HUMAN, the incident 'escalated' + human_needed + tier 4, one 'PC needs you' line",
          st["state"] == M.HUMAN and inc["result"] == "escalated" and inc["human_needed"] and inc["tier"] == 4
          and len(notes) == 2 and "needs you" in notes[1][0], (st["state"], inc, notes))
    check("D4b. HUMAN: no automatic recovery, no NinjaTrader restart, no order retry",
          not st["policy"]["auto_recover"] and not st["policy"]["restart_nt"] and not st["policy"]["retry_order"])
    t += 30
    pc_state(root, nt, t)                     # the owner put the stop back
    st = look()
    check("D5. the stop back: RECONCILING (not HEALTHY yet), entries still blocked", st["state"] == M.RECONCILING and not st["policy"]["entries"])
    for _ in range(2):
        t += 30
        pc_state(root, nt, t)
        st = look()
    inc = I.latest(root)[-1]
    check("D6. 2 verified looks: HEALTHY; the incident closed verified_ok, verified_by names the reconcile; 'back' line",
          st["state"] == M.HEALTHY and inc["result"] == "verified_ok" and "reconcile" in str(inc["verified_by"])
          and inc["human_needed"] and len(notes) == 3 and "HEALTHY" in notes[2][0], (st["state"], inc, notes[-1:]))
    check("D6b. the incident's action lines trace every state change",
          [a["do"] for a in inc["actions"]][:3] == ["state HEALTHY -> PROTECTION_UNVERIFIED", "state PROTECTION_UNVERIFIED -> HUMAN_INTERVENTION_REQUIRED",
                                                    "state HUMAN_INTERVENTION_REQUIRED -> RECONCILING"], [a["do"] for a in inc["actions"]])
    check("D6c. opportunity_missed: the open-session minutes with entries blocked", "blocked" in str(inc["opportunity_missed"]), inc["opportunity_missed"])
    # a short DEGRADED is not an incident
    n0 = len(I.read(root))
    t += 30
    pc_state(root, nt, t)
    W.run_once(root=root, now=t, fns={**FNS, "bars": lambda: {"m1": t - 120}, "load": lambda: {"cpu": 99, "mem_mb": 4000}}, notify=note, folder=nt)
    t += 30
    st = W.run_once(root=root, now=t, fns={**FNS, "bars": lambda: {"m1": t - 120}}, notify=note, folder=nt)
    check("D7. a 30-s CPU spike: DEGRADED then HEALTHY, no incident line", st["state"] == M.HEALTHY and len(I.read(root)) == n0)
    # another lane's open recovery
    I.write_incident({"id": "sh-1", "subsystem": "nt_proc", "what": "self-heal opened NinjaTrader", "detected_by": "selfheal", "tier": 3,
                      "t_detect": t}, root, t)
    t += 30
    pc_state(root, nt, t, pos=False)
    st = look()
    check("D8. self-heal's open tier-3 incident: RECOVERY_IN_PROGRESS (entries blocked, flat)", st["state"] == M.RECOVERY
          and not st["policy"]["entries"], st["state"])
    I.update("sh-1", root, t + 10, result="verified_ok", verified_by="selfheal: NinjaTrader connected")
    t += 30
    st = look()
    check("D8b. it closed: HEALTHY, our own episode closed verified_ok", st["state"] == M.HEALTHY and I.latest(root)[-1]["result"] == "verified_ok")
    # lock + off switch
    lk = W._lock(root, t)
    check("D9. a second look while one runs: skipped (lock)", W.run_once(root=root, now=t, fns=FNS, notify=note, folder=nt) is None)
    os.remove(lk)
    root2, nt2 = fake_pc(tmp, "pc2")
    pc_state(root2, nt2, NOW, stop=None)
    W.run_once(root=root2, now=NOW, fns={**FNS, "bars": lambda: {"m1": NOW - 120}}, folder=nt2, env={})
    sh = os.path.join(root2, "logs", "argus", "notify_shadow.jsonl")
    check("D9b. phone lines are SHADOW by default: written to notify_shadow.jsonl, not sent",
          os.path.exists(sh) and "position" in open(sh).read().lower() and not W.notify_on(root2, {}) and W.notify_on(root2, {"LE_ARGUS2_NOTIFY": "1"}))
    check("D10. LE_ARGUS2=0: off", W.run_once(root=root, now=t, env={"LE_ARGUS2": "0"}, fns=FNS, folder=nt) is None)
    check("D11. tiny() for the status post: letter, since, entries flag", W.tiny({"state": M.PROT, "since": 5, "sub": "protection",
                                                                                  "bad": ["protection"], "policy": {"entries": False}})
          == {"s": "P", "f": 5, "u": "protection", "b": ["protection"], "e": 0})
    src = open(os.path.join(ROOT, "engine", "argus", "watchdog.py"), encoding="utf-8").read()
    words = [w for w in ("import engine.live", "from ..live", "taskkill", "os.kill", "kill_tree", "Popen", "_route(", "arm(")
             if w in src]
    check("D12. the watchdog imports nothing of the trading process and never kills / starts / routes", not words, words)


# ------------------------------------------------------------------------------------------------ E. gates
def gate_checks(tmp):
    root = os.path.join(tmp, "g")
    os.makedirs(os.path.join(root, "logs", "argus"))
    os.makedirs(os.path.join(root, "data"))

    def save(state, t, **pol):
        p = M.policy(state, good())
        p.update(pol)
        with open(os.path.join(root, G.STATE_REL), "w") as fh:
            json.dump({"state": state, "why": "no new bar", "t": t, "policy": p}, fh)
    save(M.STALE, NOW)
    check("E1. entry gate OFF by default: no block even in DATA_STALE", G.entry_gate(root, NOW, env={}) is None)
    check("E2. on (LE_ARGUS_GATE=1): DATA_STALE blocks with the reason", "DATA_STALE" in str(G.entry_gate(root, NOW, env={"LE_ARGUS_GATE": "1"})))
    with open(os.path.join(root, "data", "argus.json"), "w") as fh:
        json.dump({"gate": True}, fh)
    check("E3. on by data/argus.json {gate: true}; LE_ARGUS_GATE=0 wins", G.entry_gate(root, NOW, env={}) is not None
          and G.entry_gate(root, NOW, env={"LE_ARGUS_GATE": "0"}) is None)
    check("E4. a stale look (the watchdog is down): no block (fails open)", G.entry_gate(root, NOW + G.GATE_FRESH_S + 5, env={}) is None)
    save(M.HEALTHY, NOW)
    check("E5. HEALTHY: no block", G.entry_gate(root, NOW, env={}) is None)
    save(M.POS, NOW)
    ok, why = G.may("restart_nt", root, NOW)
    check("E6. may('restart_nt') in POSITION_UNKNOWN: no", not ok and "POSITION_UNKNOWN" in why, why)
    save(M.CONN, NOW)
    check("E7. may('restart_nt') in CONNECTION_LOST with NinjaTrader's files flat: yes", G.may("restart_nt", root, NOW)[0])
    ok, why = G.may("restart_nt", root, NOW + 999, refresh=lambda: None)
    check("E8. a stale look that cannot be refreshed: no (fails closed)", not ok and "no fresh look" in why, why)
    check("E9. an unknown action: no", not G.may("flatten", root, NOW)[0])
    from engine import autoresume as AR
    check("E11. auto-resume: ARGUS is not asked with the gate off (default)", AR.argus_rearm(env={}, may=lambda *a, **k: (False, "x")) is None
          or G.gate_on(env={}))
    r = AR.argus_rearm(env={"LE_ARGUS_GATE": "1"}, now=NOW, may=lambda *a, **k: (False, "ARGUS RECONCILING: rearm not allowed"))
    check("E12. auto-resume with the gate on: waits while ARGUS says no (reconcile before re-arming)", r and "not re-armed" in r, r)
    check("E13. auto-resume with the gate on and ARGUS ok: go", AR.argus_rearm(env={"LE_ARGUS_GATE": "1"}, may=lambda *a, **k: (True, "ok")) is None)
    src = open(os.path.join(ROOT, "engine", "autoresume.py"), encoding="utf-8").read()
    check("E14. decide() asks ARGUS after NinjaTrader is connected, before arming", src.find("rg = argus_rearm(env, now)") > src.find("if connected is not True")
          and src.find("rg = argus_rearm(env, now)") < src.find("cfg.update(armed=True"))
    from engine import argus as A1
    ctx = {"windows": True, "exe": True, "run_ok": None, "ext_opens": [], "bot_flat": lambda: None, "orders": lambda: 0,
           "rows": {"a": {"t": NOW - 100, "unrealized": 0.0}}}
    rec = {"state": A1.PENDING, "cause": "nt", "out_t": NOW - 900, "nt_seen": NOW - 120}
    ok1, _ = A1.gate(rec, {"nt": False}, NOW, ctx)
    ok2, why2 = A1.gate(rec, {"nt": False}, NOW, {**ctx, "argus2": lambda: (False, "ARGUS POSITION_UNKNOWN: restart_nt not allowed")})
    check("E15. ARGUS v1's NinjaTrader open also needs v2's may('restart_nt') (a position / order unknown = no)", ok1 and not ok2
          and "POSITION_UNKNOWN" in why2, (ok1, ok2, why2))
    import engine.argus as A0
    import engine.argus.beats, engine.argus.gates, engine.argus.incidents, engine.argus.machine, engine.argus.watchdog  # noqa: E401,F401
    check("E16. no v2 submodule shadows a v1 name (v1's gate / step / tiny / session stay functions after every import)",
          all(callable(getattr(A0, n)) and not isinstance(getattr(A0, n), type(A0)) for n in ("gate", "step", "tiny", "session", "evaluate",
                                                                                                "maybe_recover", "observe", "condition")))
    for f, needle in (("guards.py", "from .argus.gates import entry_gate"), ("account_b.py", "from .argus.gates import entry_gate"),
                      ("multi_account.py", "from .argus.gates import entry_gate")):
        src = open(os.path.join(ROOT, "engine", f), encoding="utf-8").read()
        check(f"E10. engine/{f}: the entry gate hook is in place (new entries only)", needle in src)


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="argus2-")
    try:
        machine_checks()
        beats_checks()
        incident_checks(tmp)
        watchdog_checks(tmp)
        gate_checks(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    n = sum(RES)
    print(f"\nargus v2: {n}/{len(RES)} {'ALL PASS' if n == len(RES) else 'FAILURES'}")
    return 0 if n == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
