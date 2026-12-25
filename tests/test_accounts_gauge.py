"""t-accounts 12-25: ONE truth and ONE gauge per MFFU account (renaissance/hqcore.js realPost + nq/accounts_gauge.js). Offline, node only,
made-up numbers.  python -X utf8 -m tests.test_accounts_gauge
  a. a stopped bot's post carries its PAPER twin's balance: its money is swapped for the last real report (board/board.json)
  b. a running bot's post is never touched; a row from the future is never used; an unbought account never shows
  c. the gauge: room to the floor, $ to the goal, the last day; a funded account counts from $0; an open loss eats the room; nothing guessed
  d. the pages: no words that tell him to arm, type a phrase or place an order; the third Rapid is off the week page and its counts follow
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
N = [0, 0]


def check(name, ok, detail=""):
    N[0] += bool(ok)
    N[1] += 1
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:600]}"))


JS = r"""
const H = require(process.argv[1] + '/renaissance/hqcore.js'); globalThis.HQ_CORE = H;
const G = require(process.argv[1] + '/nq/accounts_gauge.js'), W = require(process.argv[1] + '/nq/weekcore.js');
const now = 1798160400, src = 'PC report';   // Fri 2026-12-25 01:00 UTC
const row = (pc, balance, room, stage, extra) => ({ name: pc, pc: [pc], balance, room, stage, src, src_t: now - 90000, ...extra });
const board = { accounts: [row('mffu50k_eval', 51000, 1500, 'eval'), row('atlas', 25400, 500, 'funded'), row('rapid', 25300, 900, 'eval', { src_t: now + 9e5 }), row('rapid3', 25000, 1000, 'eval')] };
const review = { weeks: [{ clock: [{ name: 'Zlarior 50K', last_fill: '2026-12-22', due: '2026-12-28', hard: '2026-12-29', on: true }] }] };
const paper = { v: 1, kind: 'le-live', lite: true, t: now - 60, reporter: { t: now - 60 }, pc: { running: false, adapter: 'paper', t: now - 60 }, accounts: [{ id: 'mffu50k_eval', name: 'Zlarior 50K', balance: 50012, profit: 12, live: true }] };
const live = JSON.parse(JSON.stringify(paper)); live.pc = { running: true, adapter: 'nt', t: now - 60 };
const pick = (l, b) => { const c = H.context({ lite: l, board: b, review }, now), o = {}; for (const a of c.accounts || H.accounts(H.realPost(l, b, review, now), now)) { const v = G.view(a, now); o[a.slug] = { bal: v.bal, room: v.room, toGo: v.toGo, word: v.goalWord, p: v.p, low: v.low, last: v.last, days: v.days }; } return o; };
const wk = { weeks: [{ current: true, accounts: [{ id: 'z50k', n: 1 }, { id: 'rapid3', n: 0, trades: [] }], twin: [{ id: 'z50k', expected: 2, missed: 1 }, { id: 'rapid3', expected: 5, missed: 5 }], totals: { missed: 6, twin_trades: 7 },
  waiting: { bots: [{ on: false }] }, grade: { rows: [{ k: 'Bot = backtest', v: '1 of 7 taken', t: 'Every twin trade should show up live. 6 did not: fix it.' }, { k: 'Armed', v: 'all armed, clocks ok' }] } }] };
const base = { name: 'X', stage: 'eval', room: 900, toGo: 1000, profit: 500, goal: 1500, mll: 1000, clock: { hard: '2026-12-28' } };
const lw = (iso) => H.litWindow(Date.parse(iso) / 1000);
console.log(JSON.stringify({ win: ['2026-12-23T21:00:00Z', '2026-12-24T18:05:00Z', '2026-12-24T18:20:00Z', '2026-12-25T15:00:00Z', '2026-12-31T21:00:00Z', '2026-12-28T15:00:00Z', '2026-12-28T06:00:00Z'].map(lw), paper: pick(paper, board), none: pick(null, board), sameLive: H.realPost(live, board, review, now) === live, isPaper: [H.paperPost(paper), H.paperPost(live)], head: [H.context({ board, review }, now).feed.text, H.context({}, now).feed.text],
  openLoss: G.view({ ...base, position: { open: -200 } }, now), blank: G.view({ ...base, room: null }, now), lowv: G.view({ ...base, room: 250 }, now).low, wk: W.real(wk).weeks[0] }));
"""


def main():
    r = subprocess.run(["node", "-e", JS, WEB], capture_output=True, text=True, timeout=60)
    if r.returncode:
        check("node part runs", False, r.stderr[-600:])
        return 1
    o = json.loads(r.stdout)
    z, a = o["paper"].get("z50k") or {}, o["paper"].get("atlas") or {}
    check("a. bot off: the 50K shows its last real $51,000 and $1,500 room, never the paper twin's $50,012", z.get("bal") == 51000 and z.get("room") == 1500 and z.get("toGo") == 2000, o["paper"])
    check("a. its last day comes from the week file (Tue 12-29) when the post carries no clock", z.get("last") == "2026-12-29", z)
    check("c. the funded account counts from $0: $400, never $25,400, $950 to the first payout", a.get("bal") == 400 and a.get("toGo") == 950 and a.get("word") == "to first payout", a)
    check("a. no post at all: the same last real numbers", (o["none"].get("z50k") or {}).get("bal") == 51000 and (o["none"].get("atlas") or {}).get("bal") == 400, o["none"])
    check("a. no post but a last report: the header dates it, never says the numbers are blank; nothing at all still says so", re.match(r"Last PC report Dec 23, \d+:\d\d [AP]M$", o["head"][0]) and "No PC report" in o["head"][1], o["head"])
    check("b. a running bot's post is passed through untouched", o["sameLive"] and o["isPaper"] == [True, False], o["isPaper"])
    check("b. a report from the future is not used, an unbought slot (rapid3) never shows", (o["paper"].get("rapid1") or {}).get("bal") is None and "rapid3" not in o["paper"], o["paper"])
    check("c. an open $200 loss takes $200 off the room at once", o["openLoss"]["room"] == 700, o["openLoss"])
    check("c. room not known = no bead (nothing guessed); under 30% of the max loss = low", o["blank"]["p"] is None and o["blank"]["room"] is None and o["lowv"] is True, o["blank"])
    t = [x["text"] for x in o["win"]]
    check("b. LIT's fallback window skips Christmas and New Year's Day, ends before an early halt, and names no file",
          "Dec 24" in t[0] and t[0].endswith("2:00 AM-1:10 PM ET") and t[1] == "entry window open until 1:10 PM ET" and "Dec 28" in t[2] and "Dec 28" in t[3] and "Jan 4" in t[4]
          and t[5] == "entry window open until 3:30 PM ET" and t[6] == "next entry window today 2:00 AM-3:30 PM ET" and not any(x["src"] for x in o["win"]), t)
    hq, tc = (open(os.path.join(WEB, *f), encoding="utf-8").read() for f in (("renaissance", "hqcore.js"), ("trading", "tradingcore.js")))
    pull = lambda src: [re.search(r"const %s = (.*?);" % k, src).group(1) for k in ("SHUT", "HALTS")]
    check("b. its holiday lists are the Trading page's", pull(hq) == pull(tc), pull(hq))
    w = o["wk"]
    check("d. week: the third Rapid (never bought) is off the page and its 5 misses are off the counts and the grade's words", [x["id"] for x in w["accounts"]] == ["z50k"] and w["totals"] == {"missed": 1, "twin_trades": 2}
          and w["grade"]["rows"][0]["v"] == "1 of 2 taken" and "1 did not" in w["grade"]["rows"][0]["t"], w)
    check("d. week: a stopped bot is never called 'all armed'", w["grade"]["rows"][1]["v"] == "bots off, clocks ok", w["grade"])
    words = {f: open(os.path.join(WEB, f), encoding="utf-8").read() for f in ("nq/accounts.html", "nq/accounts.js", "nq/acctcore.js", "nq/payouts.js", "renaissance/mffu.js", "nq/accounts_gauge.js", "nq/week.js")}
    bad = {f: re.findall(r"type your phrase|START BOT|1 MNQ by hand", s) for f, s in words.items()}
    check("d. no page tells him to arm, type the phrase or place an order", not any(bad.values()), bad)
    print(f"\n{N[0]}/{N[1]} passed")
    return 0 if N[0] == N[1] else 1


if __name__ == "__main__":
    sys.exit(main())
