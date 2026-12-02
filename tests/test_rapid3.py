"""Three MFFU Rapid EOD 25K accounts at once (find-money-rapid3 2026-12-02; lead: the fleet plan is 3 Rapids, the owner buys
Rapids on Dec 3).

    python -X utf8 -m tests.test_rapid3          # ~10 s

Paper bots, temp files, Sim names only: nothing routed to a real NinjaTrader, nothing real armed.
  a. three Rapid 25Ks in one bot: three LIT lanes (ids rapid / rapid2 / rapid3, the 3rd named "Rapid EOD 25K #3") and three
     ATLAS lanes, each with its own state file, NinjaTrader order tag and alert key; slots 1 and 2 exactly as before
  b. no cross-talk: each lane's same-account partner is its own ATLAS; a loss on #3 never touches #1 / #2; an ATLAS LONG on #3
     holds only #3's LIT lane, and the main LIT's "no hedge" check sees it (others_opposite)
  c. the safety lists see #3: every adapter released at stop, the flatten-all extras ("rapid3_atlas"), lifecycle key "rapid3"
     ("Rapid EOD 25K (#3)"), keep-alive key "rapid3", launch checklist line "Rapid EOD 25K #3", payout alerts "... #3"
  d. adding: the 3rd = data/rapid3.json, DISARMED; the 4th refused; START BOT's phrase arms #3; removing #3 leaves #1 / #2;
     the add note says MFFU's 5-funded-in-all cap when the fleet would pass it
  e. a 3rd block with the 1st's Name never starts
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import multi_account as MA, rapid  # noqa: E402
from engine.live import LiveBot  # noqa: E402
from engine.tradovate import LIVE_PHRASE  # noqa: E402
from tests.test_rapid import Clock, DAY, T0  # noqa: E402

RESULTS = []
P25 = "mffu_rapid_eod_25k"
N1, N2, N3 = "Sim205", "Sim206", "Sim207"


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + ("" if cond else f"  -> {str(info)[:500]}"), flush=True)


def make_bot(tmp, clock, b1, b2, b3):
    os.makedirs(tmp, exist_ok=True)
    MA.ADAPTER_FACTORY = None
    b = LiveBot()
    b.clock = clock
    b.state_path = os.path.join(tmp, "live_state.json")
    cfg = {"sym": "NQ", "tf": "5m", "adapter": "paper", "model": "lit", "params": {"max_micros": 40, "flat_mod": 955},
           "accounts_parallel": False, "account_b": None, "account_c": None, "fleet": None, "rapid": b1, "rapid2": b2, "rapid3": b3}
    r = b.start(cfg, spawn=False)
    assert r.get("ok"), r
    ls = json.load(open(os.path.join(ROOT, "live_model.json"), encoding="utf-8")).get("lit_sizing") or {}
    b._lit_sizing = {**ls, "mode": "normal"}
    return b


def blk(n):
    return {"account": n, "eval_start": DAY, "armed": False, "plan": P25}


def part_bot(tmp):
    clock = Clock(T0)
    b = make_bot(os.path.join(tmp, "bot"), clock, blk(N1), blk(N2), blk(N3))
    L = {a.id: a for a in b.accts.accounts if a.spec.get("lane") == "rapid"}
    l1, l2, l3 = L.get("rapid"), L.get("rapid2"), L.get("rapid3")
    a1, a2, a3 = b.acct_r, b.acct_r2, getattr(b, "acct_r3", None)
    check("a. three LIT lanes (rapid / rapid2 / rapid3) on their own accounts", l1 and l2 and l3 and
          (l1.spec["nt_account"], l2.spec["nt_account"], l3.spec["nt_account"]) == (N1, N2, N3), sorted(L))
    check("a. three ATLAS lanes on their own accounts", a1 and a2 and a3 and (a1.name, a2.name, a3.name) == (N1, N2, N3))
    if not (l1 and l2 and l3 and a1 and a2 and a3):
        return
    check("a. names: 'Rapid EOD 25K', '... #2', '... #3'", (l1.spec["name"], l2.spec["name"], l3.spec["name"])
          == ("Rapid EOD 25K", "Rapid EOD 25K #2", "Rapid EOD 25K #3"), (l1.spec["name"], l2.spec["name"], l3.spec["name"]))
    c1, c2, c3 = a1.adapter_cfg(), a2.adapter_cfg(), a3.adapter_cfg()
    check("a. own state files / order tags / alert keys; slots 1-2 as before",
          a1.state_path.endswith("_acctr.json") and a2.state_path.endswith("_acctr2.json") and a3.state_path.endswith("_acctr3.json")
          and (c1["nt_file_tag"], c2["nt_file_tag"], c3["nt_file_tag"]) == ("acctr_", "acctr2_", "acctr3_")
          and len({c1["nt_state_path"], c2["nt_state_path"], c3["nt_state_path"]}) == 3
          and (a1.PUSH_SUFFIX, a2.PUSH_SUFFIX, a3.PUSH_SUFFIX) == (":acctr", ":r2:acctr", ":r3:acctr"), (c3, a3.PUSH_SUFFIX))
    check("a. lane #3 preset = the 25K rules", (l3.rules["dll"], l3.rules["max_micros"], l3.rules["target"]) == (500.0, 20, 1500.0))
    check("a. nothing armed", not any(x.spec.get("armed") for x in (l1, l2, l3, a1, a2, a3)))
    check("b. each lane's partner is its own ATLAS", l1.shared() is a1 and l2.shared() is a2 and l3.shared() is a3
          and a3.lane() is l3)
    l3.closes.append([DAY, T0 + 60, -300.0, T0])
    check("b. a -$300 day on #3 stays on #3", a3.day_pnl(DAY) == -300.0 and a1.day_pnl(DAY) == 0.0 and a2.day_pnl(DAY) == 0.0)
    a3.open_t = T0
    a3.prov[T0] = {"dir": 1, "key": "x", "short": "EMA"}
    check("b. ATLAS LONG on #3 holds #3's LIT lane only", bool(l3._shared_holds()) and l1._shared_holds() is None
          and l2._shared_holds() is None, (l1._shared_holds(), l3._shared_holds()))
    try:
        h = b.accts.others_opposite(-1, l1)
    except Exception as e:  # noqa: BLE001
        h = f"error {e}"
    check("b. no hedge across accounts: a SHORT on #1 sees ATLAS LONG on #3", bool(h) and "#3" in str(h), h)
    check("c. _rapid_atlases lists all three", b._rapid_atlases()[:3] == [a1, a2, a3])
    from engine import lifecycle as LC, keepalive as KA, launch_check as LCH
    check("c. lifecycle key rapid3, label 'Rapid EOD 25K (#3)'", LC.key_of(a3) == "rapid3" and LC.key_of(l3) == "rapid3"
          and LC.label_of("rapid3", l3) == "Rapid EOD 25K (#3)", (LC.key_of(a3), LC.label_of("rapid3", l3)))
    kl = [(ln["key"], ln["nt"]) for ln in KA.lanes(b)]
    check("c. keep-alive: #3's LIT + ATLAS lanes are key rapid3 on #3's account (one target, not #1's)",
          [k for k, _ in kl].count("rapid3") == 2 and ("rapid3", N3) in kl and all(n in (N3, None) for k, n in kl if k == "rapid3"), kl)
    ex = b.flatten_now("test")
    ids = [e.get("id") for e in (ex.get("extras") or [])]
    check("c. remote flatten closes ATLAS on #3 (rapid3_atlas)", "rapid3_atlas" in ids, ex)
    b.stop() if callable(getattr(b, "stop", None)) else None
    return LCH


def part_cli(tmp):
    from engine import account_cli as AC, go as G
    keep = {k: getattr(G, k) for k in ("CFG", "SECOND_PATH", "ALLOW_PATH", "ACCOUNTS_PATH", "ANCHOR_PATH", "bot_running")}
    keep_r = rapid.PATH
    w = os.path.join(tmp, "world")
    try:
        rapid.PATH = os.path.join(w, "rapid.json")
        G.CFG = os.path.join(w, "go.json")
        G.SECOND_PATH = os.path.join(w, "account_b.json")
        G.ALLOW_PATH = os.path.join(w, "allow.json")
        G.ACCOUNTS_PATH = os.path.join(w, "accounts.json")
        G.ANCHOR_PATH = os.path.join(w, "anchor.json")
        G.bot_running = lambda: False
        os.makedirs(w, exist_ok=True)
        r1, r2 = AC.add("rapideod25", N1), AC.add("rapideod25", N2)
        raw1, raw2 = open(rapid.path(), "rb").read(), open(rapid.slot_path("rapid2"), "rb").read()
        r3 = AC.add("rapideod25", N3)
        b3 = rapid.read(rapid.slot_path("rapid3")) or {}
        check("d. 3rd Rapid 25K -> data/rapid3.json, DISARMED, '(Rapid #3)' in the [OK] line",
              r1.get("ok") and r2.get("ok") and r3.get("ok") and r3.get("slot") == "rapid3" and b3.get("account") == N3
              and b3.get("plan") == P25 and b3.get("armed") is False and "Rapid #3" in str(r3.get("say"))
              and rapid.slot_path("rapid3").endswith("rapid3.json"), r3)
        check("d. adding #3 never rewrites #1 / #2", open(rapid.path(), "rb").read() == raw1
              and open(rapid.slot_path("rapid2"), "rb").read() == raw2)
        r4 = AC.add("rapideod25", "Sim208")
        check("d. a 4th is refused (all 3 slots taken)", r4.get("ok") is False and "all 3 Rapid slots" in str(r4.get("error")), r4)
        r5 = AC.add("rapideod25", N1)
        check("d. #1's Name never takes another slot", r5.get("ok") is False, r5)
        inv = [(x["id"], x["plan"]) for x in AC.inventory() if x["role"] == "rapid"]
        check("d. inventory: rapid / rapid2 / rapid3", inv == [("rapid", "rapideod25"), ("rapid2", "rapideod25"), ("rapid3", "rapideod25")], inv)
        AC.arm("i accept")
        check("d. a wrong phrase arms nothing", (rapid.read(rapid.slot_path("rapid3")) or {}).get("armed") is False)
        lines = AC.arm(LIVE_PHRASE)
        check("d. the typed phrase arms #3", (rapid.read(rapid.slot_path("rapid3")) or {}).get("armed") is True
              and any("#3" in x and "armed" in x for x in lines), lines)
        rows = [dict(r, sim=False) for r in AC.inventory()]
        note = AC.funded_cap_note("eval", rows + [dict(rows[0], name="X1", id="x1"), dict(rows[0], name="X2", id="x2")])
        check("d. 5 evals + this one = 6 if all pass: the add note names MFFU's 5-in-all cap",
              note and "allows 5" in note and "6 if all pass" in note, note)
        check("d. 3 evals + this one = 4: no note", AC.funded_cap_note("eval", rows) is None)
        AC.remove(N3)
        check("d. removing #3 leaves #1 / #2", rapid.read(rapid.slot_path("rapid3")) is None
              and (rapid.read() or {}).get("account") == N1 and (rapid.read(rapid.slot_path("rapid2")) or {}).get("account") == N2)
    finally:
        rapid.PATH = keep_r
        for k, v in keep.items():
            setattr(G, k, v)


def part_dup(tmp):
    b = make_bot(os.path.join(tmp, "dup"), Clock(T0), blk(N1), None, blk(N1))
    ids = sorted(a.id for a in b.accts.accounts if a.spec.get("lane") == "rapid")
    check("e. a 3rd block with #1's Name never starts", ids == ["rapid"] and getattr(b, "acct_r3", None) is None, ids)
    b.stop() if callable(getattr(b, "stop", None)) else None


def part_alerts():
    from engine import payout_autopilot as PA
    v = PA.rapid({"stage": "funded", "payout": {"ready": True, "request": 600.0, "to_you": 540.0}}, "rapid3", "Rapid EOD 25K #3")
    import datetime as dt
    from zoneinfo import ZoneInfo
    now = dt.datetime(2026, 12, 15, 16, 20, tzinfo=ZoneInfo("America/New_York")).timestamp()
    al = PA.alerts([v], now, {})
    check("c. payout alert names 'Rapid EOD 25K #3'", al and "Rapid EOD 25K #3" in al[0]["title"], al)


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="rapid3_")
    os.environ["LE_LIT_LEARNING"] = os.path.join(tmp, "no_learning.json")
    try:
        part_bot(tmp)
        part_dup(tmp)
        part_cli(tmp)
        part_alerts()
    finally:
        MA.ADAPTER_FACTORY = None
        shutil.rmtree(tmp, ignore_errors=True)
    n, ok = len(RESULTS), sum(RESULTS)
    print(f"\n{ok}/{n} passed", flush=True)
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
