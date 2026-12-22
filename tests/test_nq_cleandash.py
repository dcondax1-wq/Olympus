"""NQ home: the clean account cards (day-cleandash 2026-12-02; owner: "cleaner, and the money exact").
tools/web_public/nq/nqdesk.js cleanCard / hero / drawHero + nqhero.css + sun.css. One card per account: balance, today $, "$X to pass" (evals) or
"$X to payout" (funded), one slim progress bar, a tiny "✓ NinjaTrader" when the PC's post says the numbers are NinjaTrader's own (src "nt",
engine/nt_money), "bot's book" when it says they are the bot's; an old report says "last known" (never shown as today's); room + age in one line;
the NinjaTrader line only when it differs from the bot's record. The ring, the room bar and the duplicate goal numbers are gone.

  a. static: no ring left, one nqdesk.js version across every importer (one module instance), textContent only
  b. node: accounts() carries src from the PC's accounts row (else the board card), junk -> null; cleanCard() words for eval / funded /
     reached / ready / no numbers / old; hero() keeps the fields the brief and the tests read (frac, goalBig, room) and adds the clean ones
  c. browser (demo with src flags laid on the fixture) at 390 and 1440: the cards' text, 2 NinjaTrader checks + 1 bot's book, the progress
     bars, no sideways scroll, taps >= 44 px, no page error; ?silent=5h -> every card "last known" and dimmed
Run: python -X utf8 -m tests.test_nq_cleandash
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
NQ = os.path.join(WEB, "nq")
RES = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {str(info)[:900]}"))


def read(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read()


def test_static():
    js, css, sun = read(os.path.join(NQ, "nqdesk.js")), read(os.path.join(NQ, "nqhero.css")), read(os.path.join(NQ, "sun.css"))
    check("a. the ring and the room bar are gone (js + css + sunlight)", "function ring(" not in js and not re.search(r"hx-ring|hx-r0|hx-r1|hx-room|hx-goal\b", js + css + sun))
    check("a. the clean card's classes are styled (balance, today, source chip, goal line, slim bar, old)",
          all(c in css for c in (".hx-bal-v", ".hx-td", ".hx-src.nt", ".hx-src.bot", ".hx-gl", ".hx-bar.slim", ".hx-acc.old")))
    check("a. drawHero writes text only (no innerHTML)", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML", js))
    vers = set()
    for dp, _, fs in os.walk(WEB):
        for f in fs:
            if f.endswith((".js", ".html")):
                vers |= set(re.findall(r"nqdesk\.js\?v=(\w+)", read(os.path.join(dp, f))))
    check("a. one nqdesk.js version across every importer (two would load two module copies)", len(vers) == 1, vers)


HARNESS = r"""
const D = await import(process.argv[2]);
const now = 1764689400;   // 2026-12-02 10:30 ET
const biz = { accounts: [{ key: 'zlarior', name: 'Zlarior 50K', plan: 'Builder 50K', pc: ['mffu50k_eval'] }, { key: 'atlas', name: 'ATLAS 25K', plan: 'Builder 25K', stage: 'funded', pc: ['atlas'] },
  { key: 'fresh25', name: 'Zlarior 25K #2', plan: 'Builder 25K', pc: ['b25k_2'] }] };
const conn = { t: now - 120 };
const home = { pc_feed: { report_t: now - 120 }, board: { lit: { balance: 52079, src: 'bot' }, atlas: { balance: 25883, status: 'funded', src: 'nt', room: 1000, mll: 1000 } },
  accounts: [{ id: 'mffu50k_eval', live: true, source: 'pc', src: 'nt', conn, eval: { balance: 52079, room: 2000, mll: 2000, today: 1016, to_target: 921 } },
    { id: 'atlas', live: true, source: 'pc', conn, eval: { balance: 25883, room: 1000, mll: 1000, today: 0, status: 'funded' } },
    { id: 'b25k_2', live: true, source: 'pc', src: 'weird', conn, eval: { balance: 25882, room: 1000, mll: 1000, today: 339 } }] };
const o = {};
const A = D.accounts(home, biz, now, null);
o.src = A.map((a) => [a.key, a.src]);
const H = D.hero(A, [], [], home, now, false);
o.cards = H.accts.map((a) => [a.key, a.balText, a.balKey, a.goalText, a.srcText, a.old, a.frac === null ? null : Math.round(a.frac * 100), a.goalBig, a.room]);
o.hint = H.accts.map((a) => a.goalHint);
o.today = H.today;
const old = JSON.parse(JSON.stringify(home)); old.pc_feed.report_t = now - 5 * 3600; old.accounts.forEach((a) => { a.conn = { t: now - 5 * 3600 }; });
o.old = D.hero(D.accounts(old, biz, now, null), [], [], old, now, false).accts.map((a) => a.old);
const G = (b, st) => { const a = { has: b !== null, balance: b, stage: st, src: 'nt' }; return D.cleanCard(a, { kind: st === 'Funded' ? 'payout' : 'pass', left: b === null ? null : st === 'Funded' ? Math.max(0, 2100 - b) : Math.max(0, 53000 - b), goalAt: st === 'Funded' ? 2100 : 3000, ask: 1000 }); };
o.words = [G(53100, 'Eval').goalText, G(2200, 'Funded').goalText, G(null, 'Eval').goalText, G(null, 'Eval').balText, G(-113, 'Funded').balText];
o.junk = [null, 5, 'x', [], { src: 7, dot: 'old' }].map((j) => { try { const c = D.cleanCard(j, j); return [c.goalText, c.src, c.balText]; } catch (e) { return 'THROW ' + e.message; } });
console.log(JSON.stringify(o));
"""


def test_core():
    exe = shutil.which("node")
    if not exe:
        check("b. node tests skipped: no node", True)
        return
    tmp = tempfile.mkdtemp(prefix="cleandash-")
    try:
        for f in ("nqdesk.js", "goals_model.js"):
            shutil.copy(os.path.join(NQ, f), os.path.join(tmp, f))
        with open(os.path.join(tmp, "package.json"), "w", encoding="utf-8") as fh:
            fh.write('{"type": "module"}')
        h = os.path.join(tmp, "h.mjs")
        with open(h, "w", encoding="utf-8") as fh:
            fh.write(HARNESS)
        r = subprocess.run([exe, h, "file://" + os.path.join(tmp, "nqdesk.js").replace("\\", "/")], capture_output=True, text=True, timeout=60)
        if r.returncode:
            check("b. the node harness runs", False, r.stderr[-800:])
            return
        o = json.loads(r.stdout)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    check("b. src: the account row's flag (50K nt), else the board card's (ATLAS nt), an unknown word = null (25K #2)",
          o["src"] == [["zlarior", "nt"], ["atlas", "nt"], ["fresh25", None]], o["src"])
    c = {x[0]: x for x in o["cards"]}
    check("b. today's case: 50K $52,079 balance, $921 to pass (69%), ✓ NinjaTrader; room $2,000 kept for the line",
          c["zlarior"][1:8] == ["$52,079", "balance", "$921 to pass", "NinjaTrader", False, 69, "$921"] and c["zlarior"][8] == 2000, c["zlarior"])
    # owner 2026-11-23 (docs/ACCOUNT_RULES.md): the first payout at MFFU's minimum: $250 at $1,350 profit (then $1,000 at $2,100)
    check("b. ATLAS funded in MFFU's terms: $883 MFFU balance, $467 to payout (65% of the $1,350 first payout)",
          c["atlas"][1:7] == ["$883", "MFFU balance", "$467 to payout", "NinjaTrader", False, 65], c["atlas"])
    check("b. 25K #2: $618 to pass, no source chip when the PC did not say", c["fresh25"][3] == "$618 to pass" and c["fresh25"][4] == "", c["fresh25"])
    check("b. the bar's hint says what 100% means", o["hint"][0] == "pass at +$3,000" and o["hint"][1].startswith("payout goal: $1,350 of profit, then ask $250"), o["hint"])   # owner 11-23: first payout $250 at $1,350
    check("b. today in the hero = +$1,016 + $0 + $339 = $1,355", o["today"] == 1355, o["today"])
    check("b. a 5-hour-old report: every card flagged old (shown as 'last known')", o["old"] == [True, True, True], o["old"])
    check("b. words: Target reached / Payout ready / no numbers = no goal, '-' / a funded loss -$113",
          o["words"] == ["Target reached", "Payout ready", "", "-", "-$113"], o["words"])
    check("b. junk never throws", all(isinstance(j, list) for j in o["junk"]) and o["junk"][4][1] is None, o["junk"])


SNAP = """() => { const cards = [...document.querySelectorAll('#hero .hx-acc')];
  return { n: cards.length, text: cards.map((c) => c.innerText.replace(/\\s+/g, ' ').trim()), nt: document.querySelectorAll('#hero .hx-src.nt').length,
    bot: document.querySelectorAll('#hero .hx-src.bot').length, bars: [...document.querySelectorAll('#hero .hx-bar.slim')].map((b) => b.getAttribute('aria-valuenow')),
    old: document.querySelectorAll('#hero .hx-acc.old').length, rings: document.querySelectorAll('#hero .hx-ring').length,
    barH: (document.querySelector('#hero .hx-bar.slim') || { getBoundingClientRect: () => ({ height: 0 }) }).getBoundingClientRect().height }; }"""


def test_browser():
    try:
        import playwright  # noqa: F401
    except ImportError:
        check("c. browser skipped: no Playwright", True)
        return
    from tests import agora_kit as AK
    fx = json.loads(read(os.path.join(NQ, "fixture.json")))
    for a in fx["home"]["accounts"]:
        a["src"] = {"mffu50k_eval": "nt", "atlas": "nt", "b25k_2": "bot"}.get(a["id"])
    srv, origin = AK.serve({"/nq/fixture.json": json.dumps(fx)})
    try:
        with AK.browser() as br:
            for w in (390, 1440):
                ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=900)
                p.goto(f"{origin}/nq/index.html?demo=1")
                p.wait_for_function("document.querySelectorAll('#hero .hx-acc .hx-bal-v').length >= 3", timeout=60000)
                p.wait_for_timeout(1200)
                s = p.evaluate(SNAP)
                t = " | ".join(s["text"])
                # 12-22: the owner's two Rapid EOD 25Ks (bought 11-19 / 12-03) are on the plan too: their cards say 'no PC numbers' (no $ made up);
                # owner 11-23: ATLAS's first payout is at $1,350 ($210 -> $1,140 to go)
                nums = [x for x in s["text"] if "no PC numbers" not in x]
                check(f"c. {w}: 3 clean cards with numbers (balance, today, $ to pass / to payout, room, age), the rest 'no PC numbers' with no $, no ring",
                      len(nums) == 3 and s["n"] >= 3 and all("$" not in x for x in s["text"] if x not in nums) and s["rings"] == 0 and "$50,420" in t and "+$312 today" in t and "$2,580 to pass" in t and "$1,140 to payout" in t
                      and "MFFU balance" in t and "room $1,420" in t, s["text"])
                # cinema look A (nq/cinema.css v6): '#hero .hx-accts{display:none}', the account rows moved out of the first screen; the bar is
                # only measured where it is drawn, and the hidden case is said out loud (never a silent pass)
                cine = p.evaluate("getComputedStyle(document.querySelector('#hero .hx-accts')).display === 'none'")
                if cine:
                    print(f"  note c. {w}: the account rows are hidden by cinema.css (look A): bar height not measured")
                check(f"c. {w}: ✓ NinjaTrader on the 2 nt accounts, 'bot's book' on the other; one slim bar per card (<= 6 px where drawn)",
                      s["nt"] == 2 and s["bot"] == 1 and len(s["bars"]) == 3 and (cine or 0 < s["barH"] <= 6), (s["nt"], s["bot"], s["bars"], s["barH"], cine))
                bad = [x for x in AK.taps(p) if "hx-" in x or "hero" in x]
                check(f"c. {w}: no sideways scroll, hero taps >= 44 px, no page error", AK.no_sideways(p) and not bad and not errs, (bad, errs[:3]))
                ctx.close()
            ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=900)
            p.goto(f"{origin}/nq/index.html?demo=1&silent=5h")
            p.wait_for_function("document.querySelectorAll('#hero .hx-acc .hx-bal-v').length >= 3", timeout=60000)
            p.wait_for_timeout(800)
            s = p.evaluate(SNAP)
            check("c. a 5-hour-silent PC: every card with numbers says 'last known' and is dimmed (old numbers never shown as today's)",
                  s["old"] == 3 and all("last known" in x for x in s["text"] if "no PC numbers" not in x) and sum("no PC numbers" not in x for x in s["text"]) == 3, s["text"])
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    test_static()
    test_core()
    test_browser()
    n, ok = len(RES), sum(RES)
    print(f"\n{ok}/{n} passed")
    sys.exit(0 if ok == n else 1)
