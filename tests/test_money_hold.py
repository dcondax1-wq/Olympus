"""No old or false money forecast while strategy trading is on hold (2026-12-26). One rule: tools/web_public/olympus/hold.js for the pages and
JARVIS, tools/hold.py for the builders.

    python3 -X utf8 -m tests.test_money_hold [--fast]        --fast skips the JARVIS chain (about 30 s)

  a. the rule: both copies give the same answer on every case; hidden while the hold runs, hidden after it while the numbers are older than its
     end, back by itself with the first newer numbers; LAST is never behind goals.json / goals_build.HOLD
  b. every page that showed one asks the rule: the 12-month card, the payout fans, the Data room's Confidence, the Money page (truth.json), the Ledger
  c. the one sentence: average, typical run, bad market = business/atlas_only.json
  d. the real JARVIS chain, offline, clock on Dec 26: how much a month / next year, buy another account, Kalshi losses (real money first)
  e. JARVIS after the hold: the old plan stays out, a plan made after it is quoted again
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import hold as H  # noqa: E402

WEB = os.path.join(ROOT, "tools", "web_public")
OK = [0, 0]


def check(name, ok, detail=None):
    OK[0 if ok else 1] += 1
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(detail)[:900]}"))


def rd(*p):
    with open(os.path.join(WEB, *p), encoding="utf-8") as fh:
        return fh.read()


def node(js, *argv, timeout=240):
    r = subprocess.run(["node", "--input-type=module", "-e", js, *argv], capture_output=True, text=True, cwd=WEB, timeout=timeout)
    if r.returncode:
        raise RuntimeError(r.stderr[-900:])
    return json.loads(r.stdout.strip().split("\n")[-1])


ON, OFF = {"hold": {"until": "2027-01-05"}}, {"updated": "x"}
CASES = [  # made, goals.json, today, hidden?
    ("2026-12-18", ON, "2026-12-26", True), ("2026-12-26", ON, "2026-12-26", True), ("2026-12-26", ON, "2027-01-04", True),
    ("2026-12-26", ON, "2027-01-05", True), ("2027-01-05", ON, "2027-01-05", False),                     # the hold's end day: only numbers from that day on
    ("2026-12-18", OFF, "2027-02-01", True), ("2027-01-20", OFF, "2027-02-01", False),                    # goals.json forgot the hold: LAST remembers it
    ("2027-01-10", {"hold": {"until": "2027-02-01"}}, "2027-01-12", True), ("2027-02-02 02:03 UTC", {"hold": {"until": "2027-02-01"}}, "2027-02-02", False),
    ("2026-12-18", None, "2026-12-26", True), ("2027-01-06", None, "2027-01-07", False), ("", ON, "2027-03-01", True), (None, OFF, "2027-03-01", True),
    ("2026-11-10", ON, "2026-11-20", False),                                                              # before any pause (old test clocks)
]


def part_a():
    got = node("""import * as C from './olympus/hold.js'; const A = JSON.parse(process.argv[1]);
      console.log(JSON.stringify({ old: A.map(([m, g, d]) => C.oldForecast(m, g, d)), on: A.map(([, g, d]) => C.onHold(g, d)), from: C.FROM, last: C.LAST, w: C.dayWord('2027-01-05') }));""", json.dumps([c[:3] for c in CASES]))
    want = [c[3] for c in CASES]
    check("a. hold.js: hidden during the hold and after it until newer numbers exist, then back by itself", got["old"] == want, [c for c, g in zip(CASES, got["old"]) if g != c[3]])
    check("a. hold.py: the same answers", [H.old(*c[:3]) for c in CASES] == want and [H.on_hold(c[1], c[2]) for c in CASES] == got["on"])
    from tools.money import goals_build as G
    ends = [H.end(H.load()), G.HOLD["until"] if G.HOLD.get("on") else ""]
    check("a. both copies carry the same dates, and LAST is not behind goals.json or goals_build.HOLD (move it when the hold moves)",
          (got["from"], got["last"]) == (H.FROM, H.LAST) and all(e <= H.LAST for e in ends) and got["w"] == H.words("2027-01-05") == "Tue Jan 5", (got, ends))


def part_b():
    uses = {"nq/accounts.js": "HOLD.oldForecast(S.plan.made", "nq/payfan.js": "oldForecast(data.asof || data.built", "renaissance/dataroom/core.js": "HOLD.oldForecast(run, G)",
            "ledger/ledger.js": "!oldForecast(S.roadmap.updated", "jarvis/biz.js": "HOLD.oldForecast(", "jarvis/answers.js": "HOLD.oldForecast(", "jarvis/connect.js": "HOLD.oldForecast("}
    miss = [f for f, w in uses.items() if w not in rd(*f.split("/")) or "olympus/hold.js" not in rd(*f.split("/"))]
    check("b. every place that showed an old forecast asks the one rule", not miss, miss)
    o = node("""import fs from 'fs'; import * as P from './nq/payfan.js'; import * as C from './olympus/hold.js'; import S from './renaissance/dataroom/s_field.js';
      const J = (p) => JSON.parse(fs.readFileSync(p)), G = { hold: { until: '2027-01-05' } }, d = '2026-12-26', fan = J('nq/payfan.json');
      console.log(JSON.stringify({ fan: P.shown(fan, G, d), rebuilt: P.shown({ ...fan, built: '2027-01-09 02:03 UTC' }, null, '2027-01-09'), back: P.shown({ ...fan, asof: '2027-01-08' }, null, '2027-01-09'),
        plan12: C.oldForecast(J('nq/plan12.json').made, G, d), ledger: C.oldForecast(J('plutus/roadmap.json').updated, G, d),
        hud: S.hud({ held: 'On hold: trading is paused until Tue Jan 5, so there are no pass odds to show.', H: {} }), wait: S.hud({ H: {} }) }));""")
    check("b. the payout fans, the 12-month card and the Ledger's 'expected by now' are hidden on Dec 26", not o["fan"] and o["plan12"] and o["ledger"], o)
    check("b. the fans come back only when their balances are newer, not because the file was rebuilt", not o["rebuilt"] and o["back"], o)
    check("b. Data room Confidence: says it is on hold, no number", o["hud"]["nums"] == [] and o["hud"]["caption"].startswith("On hold: trading is paused until Tue Jan 5") and "waiting for data" in o["wait"]["caption"], o)


def part_c():
    A = json.loads(rd("business", "atlas_only.json"))
    s = node("import fs from 'fs'; import * as C from './olympus/hold.js'; console.log(JSON.stringify([C.atlasLine(JSON.parse(fs.readFileSync('business/atlas_only.json'))), C.atlasLine(null), C.atlasLine({ rows: {} })]))")
    h, b = A["rows"]["H2"], A["rows"]["REF"]
    check("c. the sentence: average, typical run and the bad market, straight from the file; nothing without it",
          f"about ${h['usd_month']:,} a month on average before tax" in s[0] and f"a typical run is nearer ${round(h['p50_6m'] / 6):,}" in s[0] and f"about ${b['usd_month']:,}" in s[0] and s[1:] == ["", ""], s)


CHAIN = r"""
import fs from 'node:fs';
const R = process.cwd() + '/', QS = JSON.parse(process.argv[1]), NOW = Date.parse('2026-12-26T18:00:00Z'), RD = Date, off = NOW - RD.now();
globalThis.Date = class extends RD { constructor(...a) { if (a.length) super(...a); else super(RD.now() + off); } static now() { return RD.now() + off; } };
const mem = {}, LS = { getItem: (k) => (k in mem ? mem[k] : null), setItem: (k, v) => { mem[k] = String(v); }, removeItem: (k) => { delete mem[k]; }, key: (i) => Object.keys(mem)[i], get length() { return Object.keys(mem).length; } };
globalThis.localStorage = LS; globalThis.sessionStorage = LS;
globalThis.location = { href: 'https://x.test/renaissance/more.html', origin: 'https://x.test', pathname: '/renaissance/more.html', search: '', hash: '' };
globalThis.fetch = async (u) => { u = String((u && u.url) || u); let p = u.startsWith('file://') ? u.slice(7) : u.replace(/^https:\/\/x\.test\//, R); p = p.split('?')[0].split('#')[0]; if (!p.startsWith(R)) { if (p.startsWith('../')) p = R + p.slice(3); else return new Response('', { status: 404 }); }
  if (p.endsWith('money/truth.json')) return new Response(JSON.stringify(TRUTH), { status: 200 }); try { return new Response(fs.readFileSync(p), { status: 200 }); } catch (e) { return new Response('', { status: 404 }); } };
const TRUTH = JSON.parse(process.argv[2]), M = await import(R + 'jarvis/chain.js'), J = M.createJarvis({}); await J.ready; const out = {};
for (const q of QS) { const r = await Promise.race([J.ask(q, {}), new Promise((k) => setTimeout(() => k({ text: 'TIMEOUT' }), 20000))]); out[q] = r.text || ''; }
console.log(JSON.stringify(out)); process.exit(0);
"""
MONTH = ["how much a month from trading", "how much a month will I make", "money per month from the 4 accounts", "monthly income from the accounts", "how much would atlas make a month", "how much do I make a month"]
YEAR = ["how much can I make next year", "how much will I make in the next 12 months"]
BUY = ["should I buy another account", "should I buy another eval"]
KAL = ["how much did I lose on kalshi", "did kalshi make money", "kalshi losses", "kalshi total", "real kalshi money", "am I up or down on kalshi"]
PASS = ["when will zlarior pass", "when does the 25k pass"]


def part_d():
    from tools.money import truth_build as TB
    old = [{"id": "atlas_6m_a", "label": "ESTIMATE: ATLAS paid to you in the next 6 months", "usd": 2441, "asof": "2026-12-07"}]       # the row it once read as a month
    T = TB.build(None)
    T["projections"] = old + T["projections"]
    o = node(CHAIN, json.dumps(MONTH + YEAR + BUY + KAL + PASS), json.dumps(T))
    false = re.compile(r"\$1,857|\$2,441|\$1,567|Dec 2026|in the plus|both would add|\$165")
    check("d. JARVIS: no old number in any of them", not [q for q, a in o.items() if false.search(a) or a == "TIMEOUT"], {q: a for q, a in o.items() if false.search(a) or a == "TIMEOUT"})
    R = json.loads(rd("business", "atlas_only.json"))["rows"]
    say = [f"${R['H2']['usd_month']:,} a month on average", f"nearer ${round(R['H2']['p50_6m'] / 6):,}", f"${R['REF']['usd_month']:,}"]
    bad = {q: o[q] for q in MONTH + YEAR if not (re.match(r"Nothing (right now|while trading is off)", o[q]) and all(w in o[q] for w in say))}
    check("d. a month / next year: nothing now, then the average, the typical run and the bad market", not bad, bad)
    check("d. next year: no yearly number is made up", all("no honest number for a whole year" in o[q] for q in YEAR), [o[q] for q in YEAR])
    check("d. another account: his rule", all(o[q].startswith("Your rule: no new eval until one is lost") for q in BUY), [o[q] for q in BUY])
    bad = {q: o[q] for q in KAL if not (o[q].startswith("Real money: -$81.77 in all, by the bot's own record of Tue Nov 3") and "On paper now: +$" in o[q])}
    check("d. Kalshi: the real money first, whose record it is, then the paper line", not bad, bad)
    check("d. no pass date while on hold: what is left and the goals file's odds", all(o[q].startswith("No pass date: trading is paused until Tue Jan 5") and "in 100 to pass" in o[q] for q in PASS), [o[q] for q in PASS])


def part_e():
    o = node(r"""import fs from 'fs'; import * as B from './jarvis/biz.js'; const J = (p) => JSON.parse(fs.readFileSync(p)), dash = J('business/dash.json'), g = J('business/goals.json'); delete g.hold;
      const run = async (built) => { const d = { ...dash, plan: { ...dash.plan, built } }, st = new Map(); const f = async (u) => { const p = String(u).split('?')[0]; const j = p.endsWith('dash.json') ? d : p.endsWith('goals.json') ? g : p.endsWith('atlas_only.json') ? J('business/atlas_only.json') : null; return { ok: !!j, json: async () => j }; };
        return (await B.ask('how much will I make a month', { facts: () => ({}), now: () => new Date('2027-02-01T15:00:00Z'), fetch: f, storage: { getItem: (k) => st.get(k) || null, setItem: (k, v) => st.set(k, v) } })).text; };
      console.log(JSON.stringify([await run(process.argv[1])]));""", "2026-12-18")
    n = node(r"""import fs from 'fs'; import * as B from './jarvis/biz.js'; const J = (p) => JSON.parse(fs.readFileSync(p)), dash = J('business/dash.json'), g = J('business/goals.json'); delete g.hold; dash.plan.built = '2027-01-20';
      const f = async (u) => { const p = String(u).split('?')[0]; const j = p.endsWith('dash.json') ? dash : p.endsWith('goals.json') ? g : null; return { ok: !!j, json: async () => j }; };
      console.log(JSON.stringify([(await B.ask('how much will I make a month', { facts: () => ({}), now: () => new Date('2027-02-01T15:00:00Z'), fetch: f, storage: null })).text]));""")
    check("e. Feb 1, hold over, only the Dec 18 plan on file: still not quoted, and no word of a pause", "If ATLAS alone" in o[0] and "$1,857" not in o[0] and "paused" not in o[0], o)
    check("e. Feb 1 with a plan made Jan 20: quoted again by itself", re.match(r"About \$[\d,]+ a month to you from the \d accounts", n[0]), n)


def main():
    part_a(); part_b(); part_c(); part_e()
    if "--fast" not in sys.argv:
        part_d()
    print(f"\n{OK[0]}/{sum(OK)} passed")
    return 1 if OK[1] else 0


if __name__ == "__main__":
    sys.exit(main())
