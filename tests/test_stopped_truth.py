"""A STOPPED BOT NEVER SPEAKS FOR THE REAL ACCOUNTS (12-25). When the bot is stopped its post carries its paper twin's balance and room and
only its own two 7-day clocks. Home (ren-live.js model) must then show the PC's last real report and count EVERY account due on the first
deadline; the Payout readiness card (nq/prcore.js) and JARVIS (jarvis/bots.js) must show no practice number. A running bot is unchanged.
Run: python -X utf8 -m tests.test_stopped_truth"""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, "tools", "web_public")
JS = r"""
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
const pub = process.argv[2], R = await import(pathToFileURL(pub + '/renaissance/ren-live.js').href), B = await import(pathToFileURL(pub + '/jarvis/bots.js').href);
const PR = createRequire(import.meta.url)(pub + '/nq/prcore.js');
const now = Date.parse('2026-12-25T03:00:00Z') / 1000, clk = (name, hard) => ({ name, hard, last_fill: null, due: hard, on: true });
const board = { accounts: [['zlarior', 51238, 1158.9, 1762], ['atlas', 25429, 546.04, null], ['rapid1', 25238, 852, 1262], ['rapid2', 24886, 866, 1614], ['fresh25', 25155, 274, 1345]]
  .map(([key, balance, room, to_pass]) => ({ key, balance, room, to_pass, src: 'PC last report', src_t: now - 90000 })) };
const review = { weeks: [{ key: '2026-12-21', clock: [clk('ATLAS 25K', '2026-12-28'), clk('Rapid EOD 25K', '2026-12-28'), clk('Zlarior 25K #2', '2026-12-29'), clk('Zlarior 50K', '2026-12-29'), clk('rapid2', '2026-12-29')] }] };
const card = (bal, room) => ({ balance: bal, room, mll: 2000, to_target: 53000 - bal, target: 3000, today_pnl: 0, badge: 'LIVE', status: 'eval', window: {} });
const post = (running) => ({ t: now - 300, reporter: { t: now - 300, market_open: false }, pc: { running, present: true, t: now - 300 },
  board: { t: now - 300, lit: card(50012, 1169), atlas: card(25000, 1000) }, pr: { a: [{ nm: 'Zlarior 50K', s: 'eval', lv: 'ok', ln: 'Zlarior 50K: $2,988 to pass | floor $1,169 away' }] },
  k7: { a: [{ id: 'atlas', nm: 'ATLAS 25K', hard: '2026-12-28', act: '2026-12-28', on: true }, { id: 'rapid', nm: 'rapid', hard: '2026-12-28', act: '2026-12-28', on: true }, { id: 'rapid3', nm: 'rapid3', hard: '2026-12-26', act: '', on: true }, { id: 'mffu50k_eval', nm: 'Zlarior 50K', hard: '2026-12-29', act: '2026-12-28', on: true }] } });
const out = {}, F = createRequire(import.meta.url)(pub + '/pc_feed.js');
for (const [k, run] of [['off', false], ['on', true]]) {
  const lite = post(run), m = R.model({ home: { board: lite.board, live: { pc: lite.pc } }, lite, board, review, off: { days: [] } }, now);
  const s = B.snapshot({ ...lite, pc: lite.pc, board: { ...lite.board, running: run } }, now * 1000);
  out[k] = { acc: m.accounts.map((a) => [a.id, a.balance, a.room]), k7: m.k7, ev: m.events.map((e) => e.title), pr: PR.prRows(lite).length, jroom: s.bots.lit && s.bots.lit.room };
}
out.noreview = R.model({ home: {}, lite: post(false), board, off: { days: [] } }, now).k7;
out.nopost = R.model({ home: {}, lite: null, board, review, off: { days: [] } }, now).k7;
const T = Date.now() / 1000, B2 = { accounts: board.accounts.map((a) => ({ ...a, src_t: T - 9000 })) }, get = (j) => async () => ({ ok: true, json: async () => j });
const g = await F.realMoney(post(false), '../status_feed.json', get(B2)), z = await F.realMoney(post(false), '../status_feed.json', async () => ({ ok: false })), q = post(true);
out.gate = { lit: g.board.lit.balance, room: g.board.lit.room, badge: g.board.lit.badge, n: g.accounts.length, pr: !!g.pr, blank: [z.board.lit.balance, z.board.lit.room, !!z.pr], same: (await F.realMoney(q, 'x', get(B2))) === q };
console.log(JSON.stringify(out));
"""
ok = bad = 0


def check(name, cond, got=None):
    global ok, bad
    ok, bad = ok + bool(cond), bad + (not cond)
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + ("" if cond else f"  -> {got}"))


def main():
    if not shutil.which("node"):
        print("node not installed: skipped"); return 0
    path = os.path.join(ROOT, "tests", "_stopped_truth.mjs")
    with open(path, "w", encoding="utf-8") as f:
        f.write(JS)
    try:
        r = subprocess.run(["node", path, PUB], capture_output=True, text=True, timeout=60)
    finally:
        os.remove(path)
    if r.returncode:
        check("the node part runs", False, r.stderr[-900:]); return 1
    o = json.loads(r.stdout); f, n = o["off"], o["on"]
    acc = {a[0]: a[1:] for a in f["acc"]}
    check("stopped: Zlarior 50K shows the last real report ($51,238, room $1,158.90), never the practice $50,012", acc.get("lit") == [51238, 1158.9], f["acc"])
    check("stopped: ATLAS funded shows +$429 and room $546.04", acc.get("atlas") == [429, 546.04], f["acc"])
    check("stopped: 2 accounts are due Mon Dec 28, 5 clocks in all", f["k7"] and (f["k7"]["due"], f["k7"]["n"], f["k7"]["hard"]) == (2, 5, "2026-12-28"), f["k7"])
    check("stopped: the calendar row says 2 accounts", any("2 accounts need a trade" in t for t in f["ev"]), f["ev"])
    check("stopped: no Payout readiness card from practice numbers", f["pr"] == 0, f["pr"])
    check("stopped: JARVIS says no room rather than the practice $1,169", f["jroom"] is None, f["jroom"])
    check("running: the live numbers win ($50,012, room $1,169; card and JARVIS too)", {a[0]: a[1:] for a in n["acc"]}.get("lit") == [50012, 1169] and n["pr"] == 1 and n["jroom"] == 1169, n)
    check("no week file: the post's own clocks still show", o["noreview"] and (o["noreview"]["n"], o["noreview"]["due"]) == (3, 2), o["noreview"])
    check("no post at all: all 5 clocks from the week file, 2 due Monday", o["nopost"] and (o["nopost"]["n"], o["nopost"]["due"]) == (5, 2), o["nopost"])
    g = o["gate"]
    check("the shared feed gate: a stopped bot's 50K card reads $51,238 / $1,158.90 from the last report, no readiness lines", (g["lit"], g["room"], g["badge"], g["pr"]) == (51238, 1158.9, "LAST REPORT", False), g)
    check("the gate without the last report: blank, never the practice money", g["blank"] == [None, None, False], g)
    check("the gate leaves a running bot's post untouched", g["same"], g)
    print(f"\n{ok}/{ok + bad} passed"); return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
