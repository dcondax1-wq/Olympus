"""The desk at rest (t-trading 2026-12-25): renaissance/nqline.js (market hours, pause, PC-off words) + nq/nqrest.js (the NQ desk's resting words).
Node only, ~1 s, fixed clocks:  python -X utf8 -m tests.test_desk_rest
"""
import json, os, shutil, subprocess, sys
W = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "web_public")
JS = """
import { pathToFileURL as u } from 'node:url';
const L = await import(u(process.argv[1] + '/renaissance/nqline.js')), R = await import(u(process.argv[1] + '/nq/nqrest.js'));
const T = (s) => Date.parse(s) / 1000, st = { pause: { from: '2026-12-22', until: '2027-01-05', keepalive: true }, lit: { from: '2026-12-21', paused: true } };
const days = ['2026-12-24', '2026-12-25', '2026-12-26', '2026-12-27'], xmas = T('2026-12-25T01:00:00Z'), tue = T('2026-12-29T15:00:00Z'), after = T('2027-01-05T15:00:00Z');
const H = (level) => ({ level, ageText: 'updated 28 h ago', phase: { id: 'evening', label: 'Evening / Asia', who: 'x' }, nextText: 'London entries open 02:00 in 6 h',
  bots: [{ id: 'lit', name: 'Zlarior', word: 'SETUP FORMING', side: 'LONG', line: 'x' }, { id: 'atlas', name: 'ATLAS', word: 'IN TRADE', side: 'SHORT', line: 'SHORT 2 MNQ' }] });
const td = { lvl: 'red', text: 'PC report is 28 h old: check', more: 1, all: [{ lvl: 'red', text: 'PC report is 28 h old: check' }, { lvl: 'red', text: 'ATLAS is NOT armed: arm it on the PC.' }] };
const op = { lvl: 'red', text: 'Order problem on LIT: x', all: [{ lvl: 'red', text: 'Order problem on LIT: x' }, ...td.all] };
const X = R.restOf(st, days, xmas), A = R.heroAt(H('bad'), X), Q = R.restOf(st, days, after), demo = { ...H('bad'), demo: true };
console.log(JSON.stringify({
  mk: ['2026-12-25T01:00:00Z', '2026-12-24T17:00:00Z', '2026-12-24T18:30:00Z', '2026-12-27T23:30:00Z', '2026-12-29T22:30:00Z'].map((s) => L.marketOf(T(s))),
  say: R.sayRest(X), pc: A.rest.pc, phase: A.phase.label, next: A.nextText, bots: A.bots.map((b) => [b.word, b.line]),
  live: R.heroAt(H('ok'), R.restOf(st, days, tue)).bots[0].word, liveNext: R.heroAt(H('ok'), R.restOf(st, days, tue)).nextText,
  over: [Q.P, Q.back], silent: R.heroAt(H('bad'), Q).bots[0], demo: R.heroAt(demo, X) === demo,
  todo: R.todoAt(td, X, false), keep: R.todoAt(op, X, false).all.map((x) => x.text), none: R.todoAt(td, Q, false) === td,
  talks: L.pauseOf({ pc: { state: 'flat' } }, st, xmas) }));
"""
REAL = r"""
const fs = require('fs'), vm = require('vm'), W = process.argv[1], now = Date.now() / 1000;
const board = { accounts: [{ key: 'zlarior', src: 'PC last report', src_t: now - 9e4, stage: 'eval', balance: 51000, room: 1100, floor: 49900, pc: ['mffu50k_eval', 'lit'] }] };
global.window = global; global.dispatchEvent = () => {}; global.CustomEvent = class {}; window.HQ_CORE = require(W + '/renaissance/hqcore.js');
global.fetch = async () => ({ ok: true, json: async () => board });
vm.runInThisContext(fs.readFileSync(W + '/nq/nqreal.js', 'utf8'));
const R = window.NQ_REAL, bal = (L) => L.accounts.map((a) => a.eval.balance);
const post = (running, adapter) => ({ t: now, pc: { running, adapter }, pr: { a: [{ ps: 2988 }] }, accounts: [{ id: 'mffu50k_eval', live: true, eval: { balance: 50012 } }] });
const live = post(true, 'ninjatrader');
R.ready.then(() => { const pp = post(false, 'paper'); pp.reporter = { t: now - 60 }; const p = R.of(pp), on = R.on, last = R.last, none = R.of(null), quiet = R.on, l = R.of(live);
  console.log(JSON.stringify({ paper: bal(p), pr: 'pr' in p, last: last === board.accounts[0].src_t, none: bal(none), live: l === live, off: R.last, on, quiet })); });
"""
bad = 0
def check(n, ok, got=""):
    global bad; bad += not ok; print(f"[{'PASS' if ok else 'FAIL'}] {n}" + ("" if ok else f"  -> {got}"))
def main():
    node = shutil.which("node")
    if not node: print("SKIP: no node"); return 0
    r = subprocess.run([node, "--input-type=module", "-e", JS, W], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode: print(r.stderr[-1500:]); return 1
    o = json.loads(r.stdout)
    check("the market: Christmas shut to Sunday, the 13:15 halt on the 24th, Sunday evening open, the daily break",
          [m["open"] for m in o["mk"]] == [False, True, False, True, False] and o["mk"][0]["words"] == "Closed for Christmas. Reopens Sun 6:00 PM.", o["mk"])
    check("PC off + paused in one line, with the dates", o["say"] == "PC off until Mon, Dec 28. Bots paused until Tue, Jan 5." and o["pc"] == "PC off until Mon, Dec 28", o["say"])
    check("no entry window is announced while shut", o["phase"] == "Closed for Christmas" and o["next"] == "reopens Sun 6:00 PM", o["next"])
    check("an old setup reads PAUSED; an old open trade is dated, never hidden", o["bots"][0] == ["PAUSED", "Until Tue, Jan 5."] and o["bots"][1] == ["IN TRADE", "At the last report, 28 h ago: SHORT 2 MNQ"], o["bots"])
    check("a PC that is talking wins", o["live"] == "SETUP FORMING" and o["liveNext"].startswith("London") and o["talks"] is None, o["live"])
    check("the pause and the off days end by themselves; then a silent PC says NOT REPORTING", o["over"] == [None, ""] and o["silent"]["word"] == "NOT REPORTING", o["silent"])
    check("the Today line: nothing to fix on a PC he switched off, never 'arm it' while paused; an order problem stays",
          o["todo"]["lvl"] == "ok" and o["keep"] == ["Order problem on LIT: x"] and o["none"], o["todo"])
    check("a demo is never touched", o["demo"])
    r = subprocess.run([node, "-e", REAL, W], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode: print(r.stderr[-1500:]); return 1
    m = json.loads(r.stdout)
    check("money: a stopped bot's paper balance and payout rows never show, the last real report does, with its time", m["paper"] == [51000] and not m["pr"] and m["last"] and m["on"] is True and m["quiet"] is False, m)
    check("money: no post at all reads the last real report; a live bot's post is passed through", m["none"] == [51000] and m["live"] and m["off"] is None, m)
    print(f"{10 - bad}/10 passed"); return 1 if bad else 0
if __name__ == "__main__": sys.exit(main())
