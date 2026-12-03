"""TONIGHT 2026-12-03: the owner adds 2 more MFFU Rapid EOD 25K evals at the PC (w8-rapidtonight; docs/TONIGHT_2026-12-03.md).
A dry run of HIS path, in a temp world (no real NinjaTrader, no real account, nothing real armed, no order):

  a. the world today: Rapid EOD 25K #1 added + ARMED (data/rapid.json), like the PC
  b. TRADE_HOME 4 (engine/trade_home.add_flow): NinjaTrader's 2 new Names are listed, plan 3 = Rapid EOD 25K; each goes to its own
     slot (rapid2.json, rapid3.json), HELD (not armed), [OK] paper check with the 25K's rules (+$1,500, $1,000 floor, 20 micros);
     #1's file is never rewritten
  c. before the phrase: START / the add page say both are waiting for the phrase (go.unarmed_added), START BOT's list shows 3 Rapids
  d. the typed phrase (rapid.arm + account_cli.arm = START BOT step 3) arms #2 and #3; a wrong phrase arms nothing; #1 untouched
  e. after it: nothing waiting, keep-alive keys rapid / rapid2 / rapid3 (go.armed_accounts: 3 separate 7-day clocks), auto-resume
     brings all 3 back with the 50K
  f. the add page's slot line counts 3 Rapid evals; a 4th Rapid is refused in plain words; MFFU's 5-funded cap note shows
  g. same sizing as Rapid #1: the 3 LIT lanes are the same preset / mode / max micros (no sizing change)
  h. pass protocol leaves the Rapid #3 row out of the Builder-eval rows, and the alert name of '#3' stays '#3'
  i. phone screens (node, w8-rapidtonight-rt): the journal files 'Rapid EOD 25K #2' under Rapid #2 (not the Builder 25K #2) and an
     ATLAS trade on a Rapid under that Rapid; the chart shows each Rapid trade once (the post keys Rapid #1 'rapid25'); the
     performance page keeps Rapid #2 / #3 (and trades.json's 'rapid25')

    python -X utf8 -m tests.test_tonight_rapid23        # ~3 s
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import account_cli as AC, go as G, rapid, trade_home as TH  # noqa: E402
from engine.tradovate import LIVE_PHRASE  # noqa: E402

RES = []
# placeholders shaped like MFFU's Rapid EOD Names (EVREOD prefix), never real ids
R1, R2, R3, R4 = "MFFUEVREODTESTR1", "MFFUEVREODTESTR2", "MFFUEVREODTESTR3", "MFFUEVREODTESTR4"


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + ("" if cond else f"  -> {str(info)[:700]}"), flush=True)


def arm_step(phrase):
    """START BOT step 3 as engine/go.step_arm runs it: rapid.arm (the 1st Rapid) then account_cli.arm (every other added account,
    the 2nd / 3rd Rapid slots included). Returns account_cli's lines."""
    rapid.arm(phrase)
    return AC.arm(phrase)


def run(tmp):
    w = os.path.join(tmp, "world")
    os.makedirs(w, exist_ok=True)
    rapid.PATH = os.path.join(w, "rapid.json")
    G.CFG = os.path.join(w, "go.json")
    G.SECOND_PATH = os.path.join(w, "account_b.json")
    G.ALLOW_PATH = os.path.join(w, "allow.json")
    G.ACCOUNTS_PATH = os.path.join(w, "accounts.json")
    G.ANCHOR_PATH = os.path.join(w, "anchor.json")
    G.bot_running = lambda: False
    bals = {R1: 25369.0, R2: 25000.0, R3: 25000.0, R4: 25000.0}
    G.nt_balances = lambda *a, **k: dict(bals)

    # a. today's PC: Rapid #1 added + armed
    r1 = AC.add("rapideod25", R1)
    arm_step(LIVE_PHRASE)
    check("a. Rapid #1 added + armed (today's PC)", r1.get("ok") and (rapid.read() or {}).get("armed") is True, r1)
    raw1 = open(rapid.path(), "rb").read()

    # b. TRADE_HOME 4, twice: number from NinjaTrader's new list, then plan 3 (Rapid EOD 25K)
    outs = []
    for nm, slot in ((R2, "rapid2"), (R3, "rapid3")):
        seen = {n: bals[n] for n in (R2, R3) if all(r["name"] != n for r in AC.inventory())}
        answers = iter([str(list(seen).index(nm) + 1), "3"])
        said = []
        ok, line = TH.add_flow(ask=lambda q, it=answers: next(it), out=said.append, unseen=seen)
        blk = rapid.read(rapid.slot_path(slot)) or {}
        outs.append("\n".join(said))
        check(f"b. TRADE_HOME 4 -> plan 3 adds {slot} HELD with the 25K's rules", ok and "[OK] Added HELD" in line
              and blk.get("account") == nm and blk.get("armed") is False and blk.get("plan") == "mffu_rapid_eod_25k"
              and "target +$1,500" in said[-1] and "max loss $1,000" in said[-1] and "max 20 micros" in said[-1],
              (line, said[-3:], blk))
        check(f"b. {slot}: the screen never shows the full Name", all(nm not in s for s in said), said)
    check("b. the [OK] lines name Rapid #2 and Rapid #3", "Rapid #2" in outs[0] and "Rapid #3" in outs[1], outs)
    check("b. Rapid #1's file is never rewritten by the adds", open(rapid.path(), "rb").read() == raw1)

    # c. before the phrase
    wait = G.unarmed_added()
    check("c. Start trading asks for the phrase: 2 Rapids waiting", len(wait) == 2 and all("Rapid EOD 25K" in x for x in wait)
          and any(x.endswith("..STR2") for x in wait) and any(x.endswith("..STR3") for x in wait), wait)
    also = G.phrase_also_arms()
    check("c. START BOT's list shows all 3 Rapids (LIT + ATLAS)", sum("Rapid EOD 25K" in x and "Zlarior + ATLAS" in x for x in also) == 3, also)

    # d. the phrase
    arm_step("i accept")
    check("d. a wrong phrase arms nothing", not (rapid.read(rapid.slot_path("rapid2")) or {}).get("armed")
          and not (rapid.read(rapid.slot_path("rapid3")) or {}).get("armed"))
    lines = arm_step(LIVE_PHRASE)
    b2, b3 = rapid.read(rapid.slot_path("rapid2")) or {}, rapid.read(rapid.slot_path("rapid3")) or {}
    check("d. the typed phrase arms #2 and #3", b2.get("armed") is True and b3.get("armed") is True
          and any("#2" in x and "armed" in x for x in lines) and any("#3" in x and "armed" in x for x in lines), lines)
    check("d. #1 untouched by the arm step", open(rapid.path(), "rb").read() == raw1)

    # e. after the phrase
    check("e. nothing waiting for the phrase", G.unarmed_added() == [], G.unarmed_added())
    keys = [k for k, _l, _n in G.armed_accounts(main_on=False)]
    check("e. 3 separate 7-day clocks: keep-alive keys rapid / rapid2 / rapid3",
          sorted(k for k in keys if k.startswith("rapid")) == ["rapid", "rapid2", "rapid3"], keys)
    on, off = G.autoresume_rows(main_on=False, rec={}, armed=G.armed_accounts(main_on=False))
    check("e. auto-resume treats all 3 Rapids like lanes of the 50K (no own opt-in)", len(on) + len(off) == 3, (on, off))

    # f. slots / limits
    st = AC.slots_text()
    check("f. the add page's slot line counts the 3 Rapid evals (the 3/3 Rapid caps are FUNDED slots)",
          "evals 3 of 10" in st and "Rapid EOD 25K 0/3" in st, st)
    r4 = AC.add("rapideod25", R4)
    check("f. a 4th Rapid is refused in plain words, nothing changed", r4.get("ok") is False
          and "all 3 Rapid slots are taken" in str(r4.get("error")) and rapid.read(os.path.join(w, "rapid4.json")) is None, r4)
    rows = AC.inventory()
    fake = [dict(rows[0], name="MFFUEVBLDRTEST50", id="z50", role="extra", plan="builder50k", stage="eval"),
            dict(rows[0], name="MFFUEVBLDRTEST25", id="z25", role="extra", plan="builder25k", stage="eval"),
            dict(rows[0], name="MFFUSFBLDRTESTA", id="atlas", role="b", plan="builder25k", stage="funded")]
    note = AC.funded_cap_note("eval", rows[:2] + fake)
    check("f. MFFU's 5-funded cap note: 3 Builders + 3 Rapids = 6 if all pass", note and "allows 5" in note, note)

    # g. same sizing as #1
    specs = [rapid.lane_spec(b, {}, slot=s, dup=True) for s, b in rapid.read_all()]
    keep = ("preset", "mode", "max_micros", "risk_usd", "room_f", "sizing")
    sig = [{k: s.get(k) for k in keep} for s in specs]
    check("g. 3 LIT lanes, identical sizing to Rapid #1 (no sizing change)", len(specs) == 3 and sig[0] == sig[1] == sig[2], sig)
    check("g. lane ids rapid / rapid2 / rapid3, names '#2' / '#3'", [s["id"] for s in specs] == ["rapid", "rapid2", "rapid3"]
          and specs[1]["name"].endswith("#2") and specs[2]["name"].endswith("#3"), [(s["id"], s["name"]) for s in specs])

    # h. pass protocol + alert name
    from engine import pass_protocol as PP, mffu_view as MV
    lc = {"rapid3": {"label": "", "stage": "eval", "acct": "x", "bal": 25200.0},
          "x:b25k_2": {"label": "Zlarior 25K #2", "stage": "eval", "acct": "y", "bal": 25670.0}}
    ev = PP.evals_now(lc, {})
    check("h. pass protocol: Rapid #3 (by its key, even unlabeled) is not a Builder eval row", len(ev) == 1 and "25,200" not in json.dumps(ev) and "25200" not in json.dumps(ev), ev)
    nm = MV._rapid_name("Rapid EOD 25K #3", None, {})
    check("h. an alert for 'Rapid EOD 25K #3' keeps its #3", nm == "Rapid EOD 25K #3", nm)


NODE_JS = r"""
globalThis.window = globalThis;
globalThis.document = { addEventListener() {}, querySelector() { return null; }, querySelectorAll() { return []; }, getElementById() { return null; },
  createElement() { return { style: {}, setAttribute() {}, appendChild() {} }; } };
const J = await import('./tools/web_public/nq/x-journal.js');
const B = await import('./tools/web_public/nq/nqbars.js');
await import('./tools/web_public/nq/x-perf.js');
const out = {};
out.ak = [['', 'Rapid EOD 25K #2', 'LIT'], ['', 'Rapid EOD 25K #3', 'LIT'], ['', 'Rapid EOD 25K', 'LIT'], ['', 'Rapid EOD 25K #2 (ATLAS)', 'ATLAS'],
  ['', 'Zlarior 25K #2', 'LIT'], ['', 'ATLAS funded 25K', 'ATLAS'], ['', 'Zlarior 50K', 'LIT']].map((a) => J.acctKey(...a));
out.tj = J.fromTradesJson({ trades: [{ src: 'live', ak: 'rapid2', an: 'Rapid #2', bot: 'LIT', t: 1764772000, e: 25000, side: 'LONG' },
  { src: 'live', ak: 'rapid25', an: 'Rapid 25K', bot: 'ATLAS', t: 1764772600, e: 25000, side: 'LONG' }] }).map((r) => r.k);
const t0 = 1764770400, n = 30, b = []; for (let i = 0; i < n; i++) b.push(0, 4, -4, 1);
const tr = [[t0 + 600, t0 + 1800, 1, 4, 25001, 24990, 25010, 'TARGET', 72, 1]];
const post = { kind: B.KIND, t: t0 + n * 300, t0, p0: 100000, n, b, tf: 300, ac: { rapid25: ['Rapid 25K', 'LIT', 'LIVE'], rapid2: ['Rapid 25K #2', 'LIT', 'LIVE'] },
  closed: ['rapid25', 'rapid2'].map((k) => ({ k, s: 1, q: 4, t: t0 + 600, e: 25001, xt: t0 + 1800, x: 25010, usd: 72, r: 1, why: 'TARGET' })) };
const m = B.model(post, 'all', t0 + n * 300 + 60, { at: { a: [{ id: 'rapid', tr }, { id: 'rapid2', tr }, { id: 'rapid3', tr }] } });
out.chart = m.list.map((r) => r.k).sort();
const P = window.NQX && window.NQX.perf ? window.NQX.perf.core : null;
out.perf = P ? ['rapid', 'rapid25', 'rapid2', 'rapid3', 'blitz'].map((k) => P.acctKey(k)) : null;
out.perfNames = P ? ['rapid2', 'rapid3'].map((k) => (P.INFO[k] || {}).name || null) : null;
console.log(JSON.stringify(out));
"""


def screens():
    """i. the phone's journal / chart / performance modules on Rapid #2 / #3 rows (node; skipped with a note when node is missing)"""
    if not shutil.which("node"):
        print("[SKIP] i. node not installed: phone screen checks not run", flush=True)
        return
    r = subprocess.run(["node", "--input-type=module", "-e", NODE_JS], cwd=ROOT, capture_output=True, text=True, timeout=60)
    try:
        o = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        check("i. phone modules load in node", False, (r.stdout[-400:], r.stderr[-400:]))
        return
    check("i. journal: 'Rapid EOD 25K #2' is Rapid #2 (never the Builder 25K #2), #3 its own, ATLAS on a Rapid stays on that Rapid",
          o["ak"] == ["rapid2", "rapid3", "rapid", "rapid2", "25k2", "atlas", "50k"], o["ak"])
    check("i. journal: trades.json rows (ak, no acct) keep their Rapid", o["tj"] == ["rapid2", "rapid"], o["tj"])
    check("i. chart: each Rapid trade is ONE row (Rapid #1 keyed 'rapid25' like the post), #3 filled from the status post",
          o["chart"] == ["rapid2", "rapid25", "rapid3"], o["chart"])
    check("i. performance: Rapid #1 (also 'rapid25'), #2, #3 counted, BLITZ never", o["perf"] == ["rapid", "rapid", "rapid2", "rapid3", None]
          and o["perfNames"] == ["Rapid EOD 25K #2", "Rapid EOD 25K #3"], (o.get("perf"), o.get("perfNames")))


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="tonight_r23_")
    keep = {k: getattr(G, k) for k in ("CFG", "SECOND_PATH", "ALLOW_PATH", "ACCOUNTS_PATH", "ANCHOR_PATH", "bot_running", "nt_balances")}
    keep_r = rapid.PATH
    try:
        run(tmp)
    finally:
        rapid.PATH = keep_r
        for k, v in keep.items():
            setattr(G, k, v)
        shutil.rmtree(tmp, ignore_errors=True)
    screens()
    n, ok = len(RES), sum(RES)
    print(f"\n{ok}/{n} passed", flush=True)
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
