"""TIERED RECOVERY LADDER (engine/recovery_ladder.py, night-1215-selfheal): every tier, verification, budget, cooldown, flag.

    python -X utf8 -m tests.test_recovery_ladder        (temp folders, a fake clock, no sleeps, a fake phone; no network)

 a. tier 1 retry verified -> verified_ok, tier 1, one incident line in logs/argus/incidents.jsonl with every schema field.
 b. tier 1 fails -> tier 2 reconnect verified; tier 1+2 fail -> tier 3 worker restart verified.
 c. "it ran" is never success: an action that returns True but whose verify() stays False = failed, climbs, escalates;
    a step with no verify is never trusted; verify() is polled for verify_s (a start that needs 10 s is verified).
 d. tier 4 (trading restart): OFF by default -> skipped, escalated, never called; flag on but NOT flat -> skipped; flag on +
    flat -> runs, verified; flag from data/recovery.json; LE_RECOVERY_T4=0 beats the file.
 e. budget: tier 1 at most 6 attempts an hour, then skipped (the ladder climbs); an hour later allowed again.
 f. cooldown: after a failure 60 s, then 120 s, then 240 s (capped at 1 h); a verified success clears it.
 g. escalation: one phone line per subsystem per hour; the incident says human_needed.
 h. wiring: self-heal's server check writes tier-1 verified_ok after a re-probe answered, tier-5 escalated (tier 4 off) when down;
    the dead-man writes verified_ok when the server answers again after its restart, escalated on a 'limit'.
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile

from engine import recovery_ladder as RL

RES = []
T0 = 1_797_000_000.0
FIELDS = ("v", "t_end", "id", "t_fail", "t_detect", "subsystem", "what", "detected_by", "state_before", "state_after", "tier", "actions", "result",
          "verified_by", "data_lost", "opportunity_missed", "positions_affected", "human_needed", "logs")


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  ({str(info)[:400]})"))


class Clock:
    def __init__(self, t=T0):
        self.t = t

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


def lad(root, clock, phone, env=None, t4=None, may=None):
    return RL.Ladder(root, env=env or {}, clock=clock, sleep=clock.sleep, notify=lambda *a: phone.append(a), t4=t4,
                     may=may or (lambda: (True, "ARGUS HEALTHY: allowed")))


def incs(root):
    p = os.path.join(root, RL.INC_REL)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as fh:
        rows = [json.loads(x) for x in fh if x.strip()]
    last = {}
    for r in rows:                                    # append-only: the last line per id wins (engine/argus/incidents.latest)
        last.pop(r["id"], None)
        last[r["id"]] = r
    return list(last.values())


def raw(root):
    with open(os.path.join(root, RL.INC_REL), encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def mk(tmp, name):
    r = os.path.join(tmp, name)
    os.makedirs(r)
    return r


def ok_v(how="fresh heartbeat 3 s"):
    return lambda: (True, how)


def bad_v():
    return lambda: (False, "still stale")


# ------------------------------------------------------------------------------------------------ a.
def test_tier1(tmp):
    root, c, ph = mk(tmp, "a"), Clock(), []
    calls = []
    r = lad(root, c, ph).recover("report", "the status post failed", [RL.Step(1, "post again", lambda: calls.append(1), ok_v("posted, ntfy 200"))],
                                 detected_by="pc_report")
    check("a. tier 1 retry verified -> verified_ok at tier 1", r["result"] == "verified_ok" and r["tier"] == 1 and calls == [1], r)
    rows = incs(root)
    check("a. one incident, every shared-schema field", len(rows) == 1 and all(k in rows[0] for k in FIELDS), rows)
    lines = raw(root)
    check("a. written 'open' first (ARGUS: recovery in progress), then the same id closed", len(lines) == 2
          and lines[0]["result"] == "open" and lines[0]["t_end"] is None and lines[1]["id"] == lines[0]["id"]
          and lines[1]["result"] == "verified_ok" and lines[1]["t_end"], lines)
    check("a. the ladder name maps to the schema subsystem (report -> reporting)", rows[0]["subsystem"] == "reporting", rows[0])
    check("a. verified_by says HOW it was verified", rows[0]["verified_by"] == "posted, ntfy 200" and not ph, rows[0])


# ------------------------------------------------------------------------------------------------ b.
def test_tiers23(tmp):
    root, c, ph = mk(tmp, "b"), Clock(), []
    up = {"v": False}
    steps = [RL.Step(1, "re-read", lambda: None, bad_v()),
             RL.Step(2, "reconnect the feed reader", lambda: up.update(v=True), lambda: (up["v"], "fresh bar 20 s"))]
    r = lad(root, c, ph).recover("feed", "bars stale", steps, detected_by="argus")
    check("b. tier 1 fails -> tier 2 reconnect verified (schema tier 1: retry / reconnect)", r["result"] == "verified_ok"
          and r["tier"] == 1 and [a["do"][:2] for a in r["actions"]] == ["T1", "T2"] and r["actions"][0]["ok"] is False, r)
    up["v"] = False
    steps = [RL.Step(1, "retry", lambda: None, bad_v()), RL.Step(2, "reconnect", lambda: None, bad_v()),
             RL.Step(3, "restart the report worker", lambda: up.update(v=True), lambda: (up["v"], "worker heartbeat fresh"))]
    r = lad(root, c, ph).recover("worker", "the report worker hangs", steps, detected_by="keeper")
    check("b. tiers 1+2 fail -> tier 3 worker restart verified (schema tier 2: restart a piece)", r["result"] == "verified_ok"
          and r["tier"] == 2 and r["actions"][-1]["do"].startswith("T3"), r)


# ------------------------------------------------------------------------------------------------ c.
def test_never_trust_ran(tmp):
    root, c, ph = mk(tmp, "c"), Clock(), []
    r = lad(root, c, ph).recover("worker", "the importer died", [RL.Step(3, "start the importer", lambda: True, bad_v(), verify_s=30)],
                                 detected_by="t")
    check("c. started (act returned True) but never verified -> escalated, not success", r["result"] == "escalated"
          and r["actions"][0]["ok"] is False and r["human_needed"] and r["tier"] == 4, r)
    check("c. ... verify() was polled for its 30 s window", c.t - T0 >= 30, c.t - T0)
    r = lad(root, Clock(), ph).recover("w2", "x", [RL.Step(1, "no proof", lambda: True)], detected_by="t")
    check("c. a step with no verify is never trusted", r["result"] == "escalated" and "never trusted" in r["actions"][0]["note"], r)
    c2 = Clock()
    n = {"v": 0}

    def slow():
        n["v"] += 1
        return (n["v"] >= 3, "port open after start")
    r = lad(mk(tmp, "c2"), c2, ph).recover("w3", "x", [RL.Step(3, "start", lambda: None, slow, verify_s=20)], detected_by="t")
    check("c. a start that needs 10 s is verified within verify_s", r["result"] == "verified_ok" and c2.t - T0 == 10, (r, c2.t - T0))
    r = lad(mk(tmp, "c3"), Clock(), ph).recover("w4", "x", [RL.Step(2, "boom", lambda: 1 / 0, ok_v())], detected_by="t")
    L = lad(mk(tmp, "c4"), Clock(), ph)
    L._note = lambda *a: 1 / 0                               # the ladder itself breaks half-way
    r5 = L.recover("w5", "x", [RL.Step(1, "retry", lambda: None, bad_v())], detected_by="t")
    lines = raw(os.path.join(tmp, "c4"))
    check("c. a walk that crashes half-way still closes its open incident (failed, same id)", r5["result"] == "failed"
          and lines[0]["result"] == "open" and lines[-1]["id"] == lines[0]["id"] and lines[-1]["result"] == "failed", lines)
    check("c. an action that raises = failed (never verified)", r["result"] == "escalated" and r["actions"][0]["ok"] is False
          and "ZeroDivisionError" in r["actions"][0]["note"], r)


# ------------------------------------------------------------------------------------------------ d.
def test_tier4(tmp):
    root, c, ph = mk(tmp, "d"), Clock(), []
    called = []
    step = RL.Step(4, "restart the trading process", lambda: called.append(1), ok_v("server answers, flat reconciled"))
    r = lad(root, c, ph).recover("server", "down", [step], detected_by="t", safe=lambda: None)
    check("d. tier 4 OFF by default: skipped, never called, escalated", r["result"] == "escalated" and not called
          and "off" in r["actions"][0]["note"], r)
    check("d. the default switch is off", RL.tier4_on(root, {}) is False)
    r = lad(root, c, ph, t4=True).recover("server", "down", [step], detected_by="t", safe=lambda: "ATLAS has an open trade")
    check("d. flag on but NOT flat: skipped (never a blind restart)", r["result"] == "escalated" and not called
          and "not safe" in r["actions"][0]["note"], r)
    r = lad(root, c, ph, t4=True, may=lambda: (False, "ARGUS DATA_STALE: auto_recover not allowed")).recover(
        "server", "down", [step], detected_by="t", safe=lambda: None)
    check("d. flag on + flat but ARGUS says no: skipped", r["result"] == "escalated" and not called and "ARGUS says no" in r["actions"][0]["note"], r)
    g = RL.argus_may(root, {})
    check("d. the real ARGUS v2 gate answers (allowed, why)", isinstance(g, tuple) and isinstance(g[0], bool) and g[1], g)
    r = lad(root, c, ph, t4=True).recover("server", "down", [step], detected_by="t", safe=lambda: None)
    check("d. flag on + flat + ARGUS allows: runs and is verified (schema tier 3)", r["result"] == "verified_ok" and r["tier"] == 3
          and called == [1], r)
    with open(os.path.join(root, "data", "recovery.json") if os.path.isdir(os.path.join(root, "data")) else
              (os.makedirs(os.path.join(root, "data")) or os.path.join(root, "data", "recovery.json")), "w") as fh:
        json.dump({"tier4": True}, fh)
    check("d. data/recovery.json tier4 true turns it on", RL.tier4_on(root, {}) is True)
    check("d. LE_RECOVERY_T4=0 beats the file", RL.tier4_on(root, {"LE_RECOVERY_T4": "0"}) is False)
    check("d. files_flat on an empty folder = flat (no open position files)", RL.files_flat(root) is None, RL.files_flat(root))


# ------------------------------------------------------------------------------------------------ e.
def test_budget(tmp):
    root, c, ph = mk(tmp, "e"), Clock(), []
    L = lad(root, c, ph)
    for i in range(RL.BUDGET[1]):
        L.recover("feed", "x", [RL.Step(1, "retry", lambda: None, ok_v())], detected_by="t")
        c.t += 60
    called = []
    r = L.recover("feed", "x", [RL.Step(1, "retry", lambda: called.append(1), ok_v()),
                                RL.Step(2, "reconnect", lambda: None, ok_v("reconnected"))], detected_by="t")
    check("e. tier 1 after 6 attempts in the hour: skipped (budget), the ladder climbs to tier 2", not called
          and r["actions"][-1]["do"].startswith("T2") and r["result"] == "verified_ok" and "budget" in r["actions"][0]["note"], r)
    c.t += RL.WINDOW_S
    r = L.recover("feed", "x", [RL.Step(1, "retry", lambda: called.append(1), ok_v())], detected_by="t")
    check("e. an hour later tier 1 runs again", called == [1] and r["tier"] == 1, r)
    r = L.recover("other", "x", [RL.Step(1, "retry", lambda: None, ok_v())], detected_by="t")
    check("e. budgets are per subsystem", r["result"] == "verified_ok", r)


# ------------------------------------------------------------------------------------------------ f.
def test_cooldown(tmp):
    root, c, ph = mk(tmp, "f"), Clock(), []
    L = lad(root, c, ph)
    s = lambda: [RL.Step(2, "reconnect", lambda: None, bad_v())]   # noqa: E731
    L.recover("feed", "x", s(), detected_by="t")
    cool = L._state()["feed"]["cool"]["2"]
    check("f. 1st failure: cooling 60 s", cool[0] == 1 and cool[1] - c.t == 60, cool)
    c.t += 30
    r = L.recover("feed", "x", s(), detected_by="t")
    check("f. within the cooldown: skipped", "cooling" in r["actions"][0].get("note", ""), r)
    c.t += 31
    L.recover("feed", "x", s(), detected_by="t")
    cool = L._state()["feed"]["cool"]["2"]
    check("f. 2nd failure: 120 s", cool[0] == 2 and cool[1] - c.t == 120, cool)
    c.t += 121
    L.recover("feed", "x", s(), detected_by="t")
    cool = L._state()["feed"]["cool"]["2"]
    check("f. 3rd failure: 240 s (exponential)", cool[0] == 3 and cool[1] - c.t == 240, cool)
    st = L._state()
    st["feed"]["cool"]["2"] = [20, 0]
    RL._write(L.sp, st)
    c.t += 3600
    L.recover("feed", "x", s(), detected_by="t")
    cool = L._state()["feed"]["cool"]["2"]
    check("f. capped at 1 h", cool[1] - c.t == RL.COOL_MAX_S, cool)
    c.t += RL.COOL_MAX_S + 1
    L.recover("feed", "x", [RL.Step(2, "reconnect", lambda: None, ok_v())], detected_by="t")
    check("f. a verified success clears the cooldown", "2" not in L._state()["feed"]["cool"], L._state())


# ------------------------------------------------------------------------------------------------ g.
def test_escalate(tmp):
    root, c, ph = mk(tmp, "g"), Clock(), []
    L = lad(root, c, ph)
    r1 = L.recover("nt", "NinjaTrader disconnected", [RL.Step(2, "reconnect", lambda: None, bad_v())], detected_by="t")
    c.t += 600
    r2 = L.recover("nt", "NinjaTrader disconnected", [RL.Step(2, "reconnect", lambda: None, bad_v())], detected_by="t")
    check("g. one phone line per subsystem per hour", len(ph) == 1 and "already told" in r2["actions"][-1].get("note", "")
          and "already told" not in r1["actions"][-1].get("note", ""), (ph, r1["actions"], r2["actions"]))
    check("g. escalated incidents say human_needed, schema tier 4 (human)", r1["human_needed"] and r1["tier"] == 4 and r2["result"] == "escalated")
    c.t += RL.ESCALATE_EVERY_S
    L.recover("nt", "NinjaTrader disconnected", [], detected_by="t")
    check("g. an hour later: told again", len(ph) == 2, ph)


# ------------------------------------------------------------------------------------------------ h. wiring
def test_wiring(tmp):
    from engine import self_heal as SH
    root = mk(tmp, "h")
    os.makedirs(os.path.join(root, "data"))
    with open(os.path.join(root, "data", "autostart.json"), "w") as fh:
        fh.write("{}")
    n = {"v": 0}

    def ping():
        n["v"] += 1
        return n["v"] >= 2
    c = SH.Ctx(root=root, now=T0, apply=True, ping=ping, wait=lambda s: None, procs=[(1, "x")], nt=None, temp="", pkgs={}, env={})
    check("h. self-heal: a re-probe answered -> nothing to fix", SH.fix_server(c) == [])
    rows = incs(root)
    check("h. ... and a tier-1 verified_ok incident", len(rows) == 1 and rows[0]["tier"] == 1 and rows[0]["result"] == "verified_ok"
          and rows[0]["subsystem"] == "python_proc", rows)
    c = SH.Ctx(root=root, now=T0 + 3600, apply=True, ping=lambda: False, wait=lambda s: None, procs=[(1, "x")], nt=None, temp="",
               pkgs={}, env={})
    r = SH.fix_server(c)
    rows = incs(root)
    check("h. self-heal: down -> 'need' as before, incident escalated (tier 4 off, skipped)", [i["status"] for i in r] == ["need"]
          and rows[-1]["result"] == "escalated" and rows[-1]["actions"][0]["do"].startswith("T4") and "off" in rows[-1]["actions"][0]["note"]
          and rows[-1]["subsystem"] == "python_proc", rows[-1])
    c = SH.Ctx(root=root, now=T0 + 7200, apply=False, ping=lambda: False, wait=lambda s: None, procs=[(1, "x")], nt=None, temp="",
               pkgs={}, env={})
    SH.fix_server(c)
    check("h. a dry run writes no incident", len(incs(root)) == 2)

    from engine import deadman as DM
    root2 = mk(tmp, "h2")
    os.makedirs(os.path.join(root2, "data"))
    with open(os.path.join(root2, DM.STATE_REL), "w") as fh:
        json.dump({"since": int(T0), "runs": 0, "look": int(T0), "acted_ep": int(T0),
                   "hist": [{"t": int(T0), "act": "start", "ok": True, "since": int(T0 - 900)}]}, fh)
    box = DM.Box(root=root2, ping=lambda: True, notify=lambda *a: None, port_owner=lambda: None)
    DM.step(box, now=T0 + 600)
    rows = incs(root2)
    check("h. dead-man: the server answers after its restart -> verified_ok incident (tier 4, t_fail = the first silence)",
          len(rows) == 1 and rows[0]["result"] == "verified_ok" and rows[0]["tier"] == 3 and rows[0]["t_fail"] == int(T0 - 900)
          and rows[0]["detected_by"] == "deadman", rows)


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="lerl_")
    try:
        for fn in (test_tier1, test_tiers23, test_never_trust_ran, test_tier4, test_budget, test_cooldown, test_escalate, test_wiring):
            try:
                fn(tmp)
            except Exception as e:  # noqa: BLE001
                import traceback
                traceback.print_exc()
                check(f"{fn.__name__} ran without a crash", False, f"{e.__class__.__name__}: {e}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ok = all(RES)
    print(f"\n{sum(RES)}/{len(RES)} passed" + ("" if ok else "  FAILURES"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
