"""Money pages, wave 12-26 lane q-money: every dollar on the Money pages against its source file. Fast, offline, no browser.
    python -X utf8 -m tests.test_w26_q_money
"""
import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools", "money"))
WEB = os.path.join(ROOT, "tools", "web_public")
BIZ = os.path.join(WEB, "business")
bad = []


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {str(info)[:500]}"))
    if not ok:
        bad.append(name)


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as fh:
        return fh.read()


def node(js):
    r = subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True, timeout=40, cwd=ROOT)
    if r.returncode:
        raise RuntimeError(r.stderr[-600:])
    return json.loads(r.stdout)


def main():
    import truth_build as TB
    import weekly_review as W
    rows = list(csv.DictReader(open(os.path.join(ROOT, "research", "business", "expenses.csv"), encoding="utf-8")))
    spent = round(sum(float(r["amount_usd"]) for r in rows), 2)
    T = TB.build(None)
    check("the spent bucket adds up to the receipts file", T["spent"]["confirmed_total"] == spent and T["spent"]["n"] == len(rows), (spent, T["spent"]))
    only, dash = json.loads(read(BIZ, "atlas_only.json")), json.loads(read(BIZ, "dash.json"))
    o = node("""
const L = await import('./tools/web_public/ledger/ledgercore.js'), P = await import('./tools/web_public/olympus/pulse.js'), B = await import('./tools/web_public/business/businesscore.js');
const T = %s, only = %s, g = (u) => ({ hold: { until: u } });
const auto = L.autoEntries({ truth: T, home: null, rules: null }, '2026-12-26'), F = (t, l) => P.feesOf(l || null, null, [], t);
const TR = await import('./tools/web_public/olympus/truth.js'), BD = JSON.parse((await import('node:fs')).readFileSync('./tools/web_public/board/board.json', 'utf8')), rep = TR.reportRows(BD), pm = P.model({ home: {}, board: BD, truth: T }, 1798325000);
console.log(JSON.stringify({ rep: rep.map((a) => [a.id, a.kind, a.balance, a.toTarget, a.room]), junk: [TR.reportRows(null), TR.reportRows({ accounts: [null, {}] })], pm: [pm.accts.length, pm.today, !!pm.pay, !!pm.report], auto, st: L.truthAccounts(T), st0: L.truthAccounts({}), f: F(T), own: F(T, { entries: [{ kind: 'fee', amount: 10 }] }), on: B.onHold(g('2027-01-05'), only, '2026-12-26'), over: B.onHold(g('2027-01-05'), only, '2027-01-05'),
  none: B.onHold(null, null, '2026-12-26'), noFile: B.onHold(g('2027-01-05'), null, '2026-12-26'), tm: B.truthMoney(T), tm0: B.truthMoney({}) }));
""" % (json.dumps(T), json.dumps(only)))
    fees = [e for e in o["auto"] if e["kind"] == "fee"]
    check("Ledger: one confirmed fee per receipt, each on its real date, the same total",
          len(fees) == len(rows) and round(sum(e["amount"] for e in fees), 2) == spent and sorted(e["date"] for e in fees) == sorted(r["date"] for r in rows), fees)
    bd = [a for a in json.loads(read(WEB, "board", "board.json"))["accounts"] if a.get("status") == "live" and a.get("stage") in ("eval", "funded")]
    check("PC off: the cards use its last report, number for number, with no made-up 'today'; junk = nothing", [r[0] for r in o["rep"]] == [a["key"] for a in bd]
          and all(r[2] == a["balance"] and r[4] == a["room"] for r, a in zip(o["rep"], bd)) and o["junk"] == [[], []] and o["pm"][0] == len(bd) and o["pm"][1] is None
          and o["pm"][2] == any(a["stage"] == "funded" for a in bd) and (o["pm"][3] or not bd), (o["rep"], o["pm"]))
    st = {a["id"]: a for a in o["st"]}
    op = {i["name"]: i for i in T["open"]["items"]} if T.get("open", {}).get("items") else {}
    check("Ledger: each account the PC reported lands on the card that holds its fee; ATLAS reads funded; no file = nothing", len(st) == len(op) and set(st) <= {e["acct"] for e in fees}
          and (not op or st["atlas25k"]["stage"] == "funded") and o["st0"] == [], (sorted(st), sorted(op)))
    rp = json.loads(read(WEB, "ledger", "rules.json"))["plans"]["rapid_eod_25k"]["payout"]
    check("Ledger: the Rapid EOD 25K payout rules: $500 minimum, no cap, 90% to him, $1,100 buffer", (rp["min"], rp["max"], rp["split"], rp["buffer"]) == (500.0, None, 0.9, 1100.0), rp)
    check("Ledger: no two receipts share a key", len({e["key"] for e in fees}) == len(fees))
    check("Payouts and fees card: the receipts, not the price list; his own Ledger entries still win",
          o["f"]["fees"] == spent and o["f"]["payouts"] == 0 and o["own"]["fees"] == 10, (o["f"], o["own"]))
    check("Business: on hold only while the date is ahead; ATLAS-alone $ from atlas_only.json",
          o["on"]["month"] == only["rows"]["H2"]["usd_month"] and len(o["on"]["accounts"]) == 5 and o["on"]["day"] == "Jan 5" and o["over"] is None and o["none"] is None, o["on"])
    check("Business: the hold still shows with the estimate file missing (no made-up $)", o["noFile"]["month"] is None and o["noFile"]["accounts"] == [], o["noFile"])
    check("Business: money spent = the receipts; nothing without the file", o["tm"]["spent"] == spent and o["tm"]["n"] == len(rows) and o["tm0"] is None, o["tm"])
    pj = {p["id"]: p for p in TB.projections()}
    check("Money Truth estimates are the Money plan's own numbers", pj["fleet_month"]["usd"] == only["rows"]["H2"]["usd_month"]
          and pj["atlas_6m"]["usd"] == only["rows"]["H2"]["accounts"]["ATLAS funded"]["usd_6m"], pj)
    # the week
    now = dt.datetime(2026, 12, 26, 12, 0, tzinfo=W.ET).timestamp()
    G = {"hold": {"until": "2027-01-05"}, "updated": "2026-12-26"}
    check("week: on hold until the date, not before the hold was written, not after it", W.hold_of(G, now) == "Jan 5" and W.hold_of(G, now - 40 * 86400) is None
          and W.hold_of(G, now + 20 * 86400) is None and W.hold_of({}, now) is None)
    tr = [{"day": "2026-12-21", "dir": "short", "entry_t": 1000000 + i, "t": 1} for i in (0, 1, 2)] + [{"day": "2026-12-22", "dir": "short", "entry_t": 2000000, "t": 2}] * 2
    check("week: one signal on three accounts is one trade", W.signals(tr) == 2, W.signals(tr))
    check("week: $ rounds half up like the page (-$468.50 is -$469)", W.usd(-468.5) == "-$469" and W.usd(1234.4) == "$1,234", W.usd(-468.5))
    wk = json.loads(read(BIZ, "week.json"))
    check("week.json: no target of trades, no 'on pace' while paused, no frozen 'h ago'", "target" not in json.dumps(wk["strategies"]) and
          not wk["pace"]["line"].startswith("On pace") and " ago" not in " ".join(wk["missing"]), wk["pace"])
    # the pages
    lj, html = read(WEB, "ledger", "ledger.js"), {n: read(BIZ, n) for n in ("index.html", "lab.html", "lab.json", "fixture.json", "plan.json")}
    check("Ledger asks for the two private files only on his own hosts", "own ? getFeed(" in lj and "own ? getJSON('../money/scoreboard.json')" in lj)
    check("Your accounts now: practice profit, never balances added up", "'Practice profit, all'" in read(BIZ, "dashkit.js") and "Balance, all" not in read(BIZ, "dashkit.js"))
    check("the Money cards do not ask for the Kalshi file they never show", "kalshi.json')" not in read(WEB, "widget", "olympus-widget.js"))
    check("Hand-close cost: no file from the PC reads as no numbers, never as $0", "if (!d.t)" in read(BIZ, "handclose.html") and "No numbers yet" in read(BIZ, "handclose.html"))
    check("no hidden bot named in the money pages' data", not re.search("blitz", html["lab.json"] + html["fixture.json"], re.I))
    check("Business links go straight to the page, no retired names", not re.search(r"\.\./(plutus|harmonia|mint)/", html["index.html"]))
    check("the edge light on file is the newer one", dash["edge"]["data_to"] > json.loads(html["lab.json"])["safety"]["data_to"] and "DASH.edge" in read(BIZ, "lab.js"))
    check("plan: no line says he started the paper-only bets live", "chose to start live" not in html["plan.json"] + read(ROOT, "tools", "money", "money_plan.py"))
    sh = read(BIZ, "schedule.html")
    check("Work week: payout lines are his plans' real lines (25K $1,350 then $2,100, Rapid 25K $1,600), and it knows trading is off",
          all(x in sh for x in ("$1,350", "$2,100", "$1,600", 'id="hold"')) and "Rapid EOD 50K" not in sh and "goals.json" in read(BIZ, "schedule.js"))
    g = json.loads(read(BIZ, "goals.json"))
    r25 = next(m for m in g["ladder"] if m["id"] == "buy_r25")
    check("goals: the Rapid 25K's buy date is the receipt's", r25["date"] in {r["date"] for r in rows if float(r["amount_usd"]) == 97.2}, r25)
    check("goals: no rule tells him to place a trade by hand", "by hand. Watch" not in json.dumps(g["rules"]) and "in and out by hand" not in json.dumps(g["rules"]))
    print(f"\n{'ALL PASSED' if not bad else str(len(bad)) + ' FAILED'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    sys.exit(main())
