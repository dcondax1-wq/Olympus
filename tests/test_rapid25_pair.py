"""A 2nd MFFU Rapid EOD 25K next to today's (wave-newaccts 2026-12-02: the owner buys Rapid EOD 25K evals on Dec 3).

    python -X utf8 -m tests.test_rapid25_pair          # ~15 s

Paper bots, temp files, made-up Sim names only: nothing routed to a real NinjaTrader, nothing real armed.
  a. adding: today's Rapid in slot 1 + a new Rapid EOD 25K -> slot 2 by itself, DISARMED, its Name on the NinjaTrader
     allowlist; a 3rd is refused in plain words (2 Rapids at once, MFFU's 5 funded); the same Name never twice
  b. one bot, two 25K Rapids: both LIT lanes ("Rapid EOD 25K" / "Rapid EOD 25K #2") + both ATLAS lanes, each on the 25K's
     rules ($500 day, 20 micros, +$1,500 target, ATLAS <= $250), own state file / order tag / alert key
  c. every block names the new one apart from the old one: heartbeat, live.json Accounts, PC report, trades feed key,
     lifecycle, START BOT checklist, the ntfy "mf" block + names.json, and the phone alerts (LIT and ATLAS, before and after
     names.json knows it: never the 1st Rapid's name, the bug this lane fixed)
  d. no ids leak: the mf block carries only the last 4, alert names carry no Name, the public plan file has no id
  e. the Board (tools/board.py): a trimmed post (no "accounts") still shows both Rapids from the lifecycle block (the Rapid
     read PLAN ONLY before), the new one on its own row
  f. docs/ADD_RAPID_25K.md: 5 numbered steps, no ids
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import multi_account as MA, rapid  # noqa: E402
from engine.tradovate import LIVE_PHRASE  # noqa: E402
from tests.test_rapid import Clock, DAY, T0  # noqa: E402
from tests import test_multi_rapid as TMR  # noqa: E402

RESULTS = []
N1, N2, N3, N4 = "Sim1301", "Sim1302", "Sim1303", "Sim1304"


def check(name, cond, info=""):
    RESULTS.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + ("" if cond else f"  -> {str(info)[:500]}"))


def part_a(tmp):
    from engine import account_cli as AC, go as G
    keep = {k: getattr(G, k) for k in ("CFG", "SECOND_PATH", "ALLOW_PATH", "ACCOUNTS_PATH", "ANCHOR_PATH", "bot_running")}
    keep_r = rapid.PATH
    w = os.path.join(tmp, "world")
    try:
        os.makedirs(w, exist_ok=True)
        rapid.PATH = os.path.join(w, "rapid.json")
        G.CFG = os.path.join(w, "go.json")
        G.SECOND_PATH = os.path.join(w, "account_b.json")
        G.ALLOW_PATH = os.path.join(w, "allow.json")
        G.ACCOUNTS_PATH = os.path.join(w, "accounts.json")
        G.ANCHOR_PATH = os.path.join(w, "anchor.json")
        G.bot_running = lambda: False
        r1 = AC.add("rapideod25", N1)
        raw1 = open(rapid.path(), "rb").read()
        r2 = AC.add("rapideod25k", N2)                         # the add box's plan word; "rapideod25k" = "rapideod25"
        b2 = rapid.read(rapid.slot_path("rapid2")) or {}
        check("a. today's Rapid = slot 1; the new Rapid EOD 25K = slot 2 by itself, DISARMED, on the 25K plan",
              r1.get("ok") and r1.get("slot") == "rapid" and r2.get("ok") and r2.get("slot") == "rapid2"
              and b2.get("account") == N2 and b2.get("armed") is False and b2.get("plan") == "mffu_rapid_eod_25k", (r1, r2, b2))
        check("a. the [OK] line says Rapid #2, NOT armed, and the 25K rules", "Rapid #2" in str(r2.get("say"))
              and "NOT armed" in str(r2.get("say")) and any("1,500" in str(n) for n in r2.get("notes") or []), r2)
        check("a. adding the new one never rewrites today's Rapid file", open(rapid.path(), "rb").read() == raw1)
        r3 = AC.add("rapideod25", N3)                          # find-money-rapid3 2026-12-02: a 3rd slot exists now
        check("a. a 3rd Rapid goes to slot 3, DISARMED, nothing replaced",
              r3.get("ok") and r3.get("slot") == "rapid3" and (rapid.read(rapid.slot_path("rapid3")) or {}).get("armed") is False
              and (rapid.read(rapid.slot_path("rapid2")) or {}).get("account") == N2, r3)
        r3b = AC.add("rapideod25", N4)
        check("a. a 4th Rapid is refused in plain words, nothing replaced",
              r3b.get("ok") is False and "Rapid slots are taken" in str(r3b.get("error"))
              and (rapid.read(rapid.slot_path("rapid3")) or {}).get("account") == N3, r3b)
        r4 = AC.add("rapideod25", N2)
        check("a. the same Name again: stays in slot 2, never both slots", (rapid.read() or {}).get("account") == N1
              and (rapid.read(rapid.slot_path("rapid2")) or {}).get("account") == N2, r4)
        inv = [(x["id"], x["plan"]) for x in AC.inventory() if x["role"] == "rapid"]
        check("a. inventory: rapid + rapid2 + rapid3, all Rapid EOD 25K", inv == [("rapid", "rapideod25"), ("rapid2", "rapideod25"), ("rapid3", "rapideod25")], inv)
        lines = AC.arm(LIVE_PHRASE)
        check("a. only the owner's typed phrase (START BOT / the add box's Start) arms the new one",
              (rapid.read(rapid.slot_path("rapid2")) or {}).get("armed") is True and any("#2" in x for x in lines), lines)
        # a real (non-Sim) Name goes on the NinjaTrader allowlist at the add (Sim accounts never need it); removing takes it off
        AC.remove(N2)
        real = "RPDEODTESTB"
        r5 = AC.add("rapideod25", real)
        on = real in G._allowed()
        AC.remove(real)
        check("a. a real Name: slot 2 + on the NinjaTrader allowlist at the add, off it at remove (still disarmed)",
              r5.get("ok") and r5.get("slot") == "rapid2" and on and real not in G._allowed(), (r5, on))
    finally:
        rapid.PATH = keep_r
        for k, v in keep.items():
            setattr(G, k, v)


def part_b_to_d(tmp):
    from engine import notify, push, accounts, lifecycle as LC, launch_check as LCK, mffu_view as MV
    from tools import pc_report as PR, live_trades as LT
    b1 = {"account": N1, "eval_start": DAY, "armed": False, "plan": "mffu_rapid_eod_25k"}
    b2 = {"account": N2, "eval_start": DAY, "armed": False, "plan": "mffu_rapid_eod_25k"}
    clock = Clock(T0)
    b = TMR.make_bot(os.path.join(tmp, "bot"), clock, b1, b2)
    try:
        l1, l2 = TMR.lanes(b)
        a1, a2 = b.acct_r, b.acct_r2
        check("b. both LIT lanes + both ATLAS lanes start on their own accounts", l1 is not None and l2 is not None and a1 is not None
              and a2 is not None and l1.spec["nt_account"] == N1 and l2.spec["nt_account"] == N2 and a1.name == N1 and a2.name == N2)
        if not (l1 and l2 and a1 and a2):
            return
        check("b. lane names: Rapid EOD 25K / Rapid EOD 25K #2", (l1.name, l2.name) == ("Rapid EOD 25K", "Rapid EOD 25K #2"),
              (l1.name, l2.name))
        check("b. both on the 25K's rules: $500 day, 20 micros, +$1,500; ATLAS <= $250",
              all((x.rules["dll"], x.rules["max_micros"], x.rules["target"]) == (500.0, 20, 1500.0) for x in (l1, l2))
              and (a1.P["atlas_usd"], a2.P["atlas_usd"]) == (250.0, 250.0), (l1.rules, l2.rules))
        c1, c2 = a1.adapter_cfg(), a2.adapter_cfg()
        check("b. own state files, order tags, alert keys", a1.state_path != a2.state_path and c1["nt_file_tag"] == "acctr_"
              and c2["nt_file_tag"] == "acctr2_" and a1.PUSH_SUFFIX == ":acctr" and a2.PUSH_SUFFIX == ":r2:acctr")

        clock.t = T0 + 600
        act = accounts.pc_activity(b, now=clock.t, journal_path=os.path.join(tmp, "none.jsonl"))
        ids = [s.get("id") for s in act.get("accounts") or []]
        check("c. heartbeat: rapid + rapid2, no phrase", "rapid" in ids and "rapid2" in ids and LIVE_PHRASE not in json.dumps(act), ids)
        lm = json.load(open(os.path.join(ROOT, "live_model.json"), encoding="utf-8"))
        secs = accounts.build_accounts({"last_run": clock.t, "pc": {"present": True, "t": clock.t - 60, "acct": act}, "ledger": {}}, lm,
                                       now=clock.t)
        sec = {s.get("id"): s for s in secs}
        check("c. live.json Accounts: a section per Rapid, both on $25,000, names apart",
              all(float(((sec.get(k) or {}).get("eval") or {}).get("start_balance") or 0) == 25000.0 for k in ("rapid", "rapid2"))
              and sec["rapid"]["name"] != sec["rapid2"]["name"], {k: (v.get("name")) for k, v in sec.items()})
        live = {"accounts": [{**s, "kind": s.get("kind") or "eval", "source": s.get("source") or "pc"} for s in secs
                             if s.get("id") in ("rapid", "rapid2")]}
        labels = {r[0]: r[1] for r in PR._chart_accounts(live)}
        check("c. PC report: Rapid 25K / Rapid 25K #2", labels.get("rapid25") == "Rapid 25K" and labels.get("rapid2") == "Rapid 25K #2",
              labels)
        check("c. trades feed keys rapid25 / rapid2", (LT.acct_key("rapid"), LT.acct_key("acctr"), LT.acct_key("rapid2"),
                                                       LT.acct_key("acctr2")) == ("rapid25", "rapid25", "rapid2", "rapid2"))
        check("c. lifecycle keys + labels apart", (LC.key_of(l1), LC.key_of(l2), LC.key_of(a2)) == ("rapid", "rapid2", "rapid2")
              and LC.label_of("rapid", a1) != LC.label_of("rapid2", a2) and "#2" in LC.label_of("rapid2", a2))
        rp1 = rapid.PATH
        try:
            rapid.PATH = os.path.join(tmp, "files", "rapid.json")
            rapid.save(b1)
            rapid.save(b2, rapid.slot_path("rapid2"))
            f1, f2 = LCK.rapid_fact(b), LCK.rapid_fact(b, slot="rapid2")
        finally:
            rapid.PATH = rp1
        items = {x["key"]: x for x in LCK.checklist({"rapid": f1, "rapid2": f2}, None, True, T0)["items"]
                 if x["key"] in ("rapid", "rapid2")}
        check("c. START BOT checklist: a line per Rapid, the new one marked #2", set(items) == {"rapid", "rapid2"}
              and "#2" in items["rapid2"]["label"], items)

        # the ntfy "mf" block + names.json
        L = {"accounts": [{**x, "kind": x.get("kind") or "eval", "source": x.get("source") or "pc"} for x in secs], "t": clock.t}
        mf = MV.compact(L)
        rows = {r.get("id"): r for r in (mf or {}).get("a") or []}
        check("c. mf block: both Rapids, owner names apart, last 4 only",
              rows.get("rapid", {}).get("nm") == "Rapid EOD 25K" and rows.get("rapid2", {}).get("nm") == "Rapid EOD 25K #2"
              and (rows["rapid"].get("l4"), rows["rapid2"].get("l4")) == ("1301", "1302"), rows)
        js = json.dumps(mf)
        check("d. no Name in the mf block (public ntfy)", N1 not in js and N2 not in js, js[:300])

        # phone alerts: the 2nd Rapid's LIT and ATLAS lanes never read as the 1st
        npth = os.path.join(tmp, "names.json")
        keep_nf = MV.NAMES_FILE
        try:
            MV.NAMES_FILE = npth
            json.dump({"l4": {"1301": "Rapid EOD 25K"}, "id": {"rapid": "Rapid EOD 25K"}}, open(npth, "w", encoding="utf-8"))
            k2 = push.entry_payload(l2.name, "LONG", 2, T0)["key"] + ":rapid2"
            ka2 = push.entry_payload(a2.label, "LONG", 2, T0)["key"] + a2.PUSH_SUFFIX
            pre_lit = notify.display_name({"account": l2.name, "key": k2})
            pre_atl = notify.display_name({"account": a2.label, "key": ka2})
            check("c. before names.json knows Rapid #2: its LIT alert reads 'Rapid EOD 25K #2' (was 'Rapid EOD 25K')",
                  pre_lit == "Rapid EOD 25K #2", pre_lit)
            check("c. ...its ATLAS alert reads 'Rapid EOD (ATLAS)', never the 1st Rapid's name", pre_atl == "Rapid EOD (ATLAS)", pre_atl)
            check("c. ...the 1st Rapid's alerts unchanged", notify.display_name({"account": l1.name, "key": "fill:1:rapid"}) == "Rapid EOD 25K"
                  and notify.display_name({"account": a1.label, "key": "fill:1" + a1.PUSH_SUFFIX}) == "Rapid EOD 25K (ATLAS)")
            MV.save_names(mf, npth)
            post = [notify.display_name({"account": a, "key": k}) for a, k in
                    ((l1.name, "fill:1:rapid"), (l2.name, k2), (a1.label, "fill:1" + a1.PUSH_SUFFIX), (a2.label, ka2))]
            check("c. after names.json: Rapid EOD 25K / Rapid EOD 25K #2, (ATLAS) on each", post == [
                "Rapid EOD 25K", "Rapid EOD 25K #2", "Rapid EOD 25K (ATLAS)", "Rapid EOD 25K #2 (ATLAS)"], post)
            check("d. no Name in any alert name", not any(n in x for x in post + [pre_lit, pre_atl] for n in (N1, N2)))
            json.dump({"l4": {"1301": "Rapid EOD 25K funded"}, "id": {"rapid": "Rapid EOD 25K funded"}}, open(npth, "w", encoding="utf-8"))
            check("c. a funded 1st Rapid keeps 'funded' on its LIT alert; the new eval stays itself",
                  MV.push_name("Rapid EOD 25K", npth) == "Rapid EOD 25K funded" and MV.push_name("Rapid EOD 25K #2", npth) == "Rapid EOD 25K #2")
            check("c. a 25K + 50K pair: the 50K's LIT alert reads Rapid EOD 50K (was the 25K's name)",
                  MV.push_name("Rapid EOD 50K", npth) == "Rapid EOD 50K")
        finally:
            MV.NAMES_FILE = keep_nf
    finally:
        b.stop()
        MA.ADAPTER_FACTORY = None


def part_e():
    from tools import board as BD
    plan = json.load(open(os.path.join(ROOT, "tools", "web_public", "business", "accounts.json"), encoding="utf-8"))
    pa = plan.get("accounts")
    lite = {"t": T0, "trimmed": True, "board": {}, "accounts": [],
            "life": {"acc": {"rapid": {"label": "Rapid EOD 25K", "stage": "eval", "since": T0, "bal": 25368.72},
                             "rapid2": {"label": "Rapid EOD 25K (#2)", "stage": "eval", "since": T0, "bal": 25100.0},
                             "x:b25k_2": {"label": "Zlarior Builder 25K #2", "stage": "eval", "since": T0, "bal": 25881.6},
                             "atlas": {"label": "ATLAS 25K", "stage": "funded", "since": T0, "bal": 25995.78}}}}
    out = BD.lite_live(lite, pa)
    check("e. Board, trimmed post: the Rapid shows its balance + $ to pass (was PLAN ONLY)",
          (out.get("rapid1") or {}).get("balance") == 25368.72 and (out.get("rapid1") or {}).get("to_pass") == 1131.28, out.get("rapid1"))
    check("e. ...the new Rapid on its own row (rapid2, before accounts.json has it), $1,400 to pass",
          (out.get("rapid2") or {}).get("balance") == 25100.0 and (out.get("rapid2") or {}).get("to_pass") == 1400.0, out.get("rapid2"))
    check("e. ...the 25K #2 too; ATLAS / LIT stay the board cards' (not from this block)",
          (out.get("fresh25") or {}).get("balance") == 25881.6 and "atlas" not in out and "zlarior" not in out, sorted(out))
    # red team (wave-newaccts-rt): engine/lifecycle never drops a row, so a removed account's last balance stays in "life" forever
    life = lite["life"]
    ghost = {"t": T0, "trimmed": True, "board": {}, "mf": {"a": [{"id": "rapid"}, {"id": "b25k_2"}, {"id": "atlas"}]}, "life": life}
    g = BD.lite_live(ghost, pa)
    check("e. red team: a trimmed post's 'mf' ids are the live accounts: a removed Rapid #2 (still in 'life') gets NO fresh row",
          "rapid2" not in g and (g.get("rapid1") or {}).get("balance") == 25368.72 and "fresh25" in g, sorted(g))
    full = {"t": T0, "board": {}, "life": life, "accounts": [
        {"id": "rapid", "kind": "eval", "name": "Rapid EOD 25K", "eval": {"balance": 25400.0, "to_target": 1100.0}}]}
    g = BD.lite_live(full, pa)
    check("e. red team: a post WITH 'accounts' ignores 'life' (its rows there are only ghosts / older numbers)",
          sorted(g) == ["rapid1"] and g["rapid1"]["balance"] == 25400.0, g)
    psd = {"t": T0, "trimmed": True, "board": {}, "life": {"acc": {"x:b25k_2": {"label": "Zlarior Builder 25K #2", "stage": "passed",
                                                                                  "bal": 26520.0}}}}
    g = BD.lite_live(psd, pa)
    check("e. red team: a PASSED lifecycle stage reads passed, $0 to pass (not eval)",
          (g.get("fresh25") or {}).get("stage") == "passed" and g["fresh25"]["to_pass"] == 0.0, g)
    check("d. the public plan file has no account id", not re.search(r"[A-Za-z]{3,}\d{6,}", json.dumps(plan)))


def part_f():
    p = os.path.join(ROOT, "docs", "ADD_RAPID_25K.md")
    try:
        t = open(p, encoding="utf-8").read()
    except OSError as e:
        check("f. docs/ADD_RAPID_25K.md exists", False, e)
        return
    steps = re.findall(r"^(\d)\. ", t, re.M)
    check("f. 5 numbered steps", steps[:5] == ["1", "2", "3", "4", "5"], steps)
    check("f. no account id in the guide", not re.search(r"[A-Za-z]{3,}\d{6,}", t))
    check("f. names the add page, the phrase and the 3rd-Rapid limit", "/add-account/" in t and "I ACCEPT LIVE RISK" in t
          and ("2 Rapids" in t or "3 Rapids" in t))   # find-money-rapid3 2026-12-02: up to 3


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="rapid25_pair_")
    try:
        part_a(tmp)
        part_b_to_d(tmp)
        part_e()
        part_f()
    finally:
        MA.ADAPTER_FACTORY = None
        shutil.rmtree(tmp, ignore_errors=True)
    n = sum(1 for _, ok in RESULTS if ok)
    print(f"\n{n}/{len(RESULTS)} passed")
    return 0 if n == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
