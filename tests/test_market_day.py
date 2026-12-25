"""nq/marketday.js (t-dataroom 2026-12-25): the CME calendar and the one-line "what the data means for NQ today" on the Data page.

    python -X utf8 -m tests.test_market_day        (~1 s, node)
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "tools", "web_public")
fails = []


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   {info}"))
    if not ok:
        fails.append(name)


NODE = r"""
const M = require(process.argv[1]); const T = (s) => Date.parse(s) / 1000;
const brief = { data: { bars_to: '2026-12-23 15:10' }, market: { last: 28074.75, prior_day: { day: '2026-12-23', high: 28075.75, low: 27585.25 }, vxn: { date: '2026-12-24', band: 'elevated', day_move_pts: 356.2 } } };
const news = { events: [{ date: '2026-12-30', time: '14:00', title: 'FOMC minutes (Dec meeting)', impact: 'high' }] };
const v = (t, o) => M.verdict(Object.assign({ brief, news }, o), T(t));
const plan = { plan: { day: '2026-12-29' }, today: [{ k: 'NY RTH range', v: '491 pts ($982/MNQ), middle half 390-639' }] };
console.log(JSON.stringify({ halts: M.HALTS, shut: M.SHUT,
  now: ['2026-12-23T10:00-05:00','2026-12-23T17:30-05:00','2026-12-24T12:00-05:00','2026-12-24T19:30-05:00','2026-12-25T10:00-05:00','2026-12-26T10:00-05:00','2026-12-27T18:01-05:00','2026-12-31T19:00-05:00','2027-01-18T14:00-05:00','2026-07-08T18:30-04:00'].map((t) => { const n = M.now(T(t)); return [n.open, n.session, n.why, n.opens]; }),
  eve: v('2026-12-24T19:30-05:00'), xmas: v('2026-12-25T09:00-05:00'), mon: v('2026-12-28T09:00-05:00'), plan: v('2026-12-29T09:00-05:00', { plan }), fomc: v('2026-12-30T09:00-05:00'),
  old: v('2027-01-06T09:00-05:00'), none: M.verdict({}, T('2026-12-28T09:00-05:00')), nul: M.verdict(null, T('2026-12-26T09:00-05:00')) }));
"""
r = subprocess.run(["node", "-e", NODE, os.path.join(WEB, "nq", "marketday.js")], capture_output=True, text=True)
check("node ran", r.returncode == 0, r.stderr[-600:])
if r.returncode == 0:
    o = json.loads(r.stdout)
    core = open(os.path.join(WEB, "trading", "tradingcore.js"), encoding="utf-8").read()
    want = dict((d, int(m)) for d, m in re.findall(r"'(\d{4}-\d\d-\d\d)': (\d+)", re.search(r"export const HALTS = \{(.*?)\}", core).group(1)))
    check("early halts and closed days = tradingcore.js (which test_trading_page compares with engine/cme_calendar.py)",
          o["halts"] == want and o["shut"] == re.findall(r"'([\d-]+)'", re.search(r"export const SHUT = \[(.*?)\]", core).group(1)), [o["halts"], o["shut"]])
    S = "Sunday at 6:00 PM ET"
    exp = [[True, "2026-12-23", "", ""], [False, "2026-12-24", "break", "today at 6:00 PM ET"], [True, "2026-12-24", "", ""], [False, "2026-12-28", "early", S],
           [False, "2026-12-28", "holiday", S], [False, "2026-12-28", "weekend", S], [True, "2026-12-28", "", ""], [False, "2027-01-04", "holiday", S],
           [False, "2027-01-19", "early", "today at 6:00 PM ET"], [True, "2026-07-09", "", ""]]
    check("open / closed / next open across a half day, Christmas, weekend, New Year's Eve, MLK and summer time", o["now"] == exp, [a for a, b in zip(o["now"], exp) if a != b])
    check("Christmas Eve evening: closed early, nothing until Sunday", o["eve"]["line"] == f"NQ closed early for Christmas. Nothing to trade until {S}.", o["eve"]["line"])
    check("Christmas: closed", o["xmas"]["line"] == f"NQ is closed for Christmas. Nothing to trade until {S}." and o["xmas"]["state"] == "closed", o["xmas"]["line"])
    check("a normal day: the size of the move from VXN, never a direction", o["mon"]["line"] == "Expect a lively day: a move of about 356 points. Up or down is a coin flip.", o["mon"]["line"])
    check("the day plan's own forecast is used only on its own day", "491 points" in o["plan"]["line"] and "491" not in o["mon"]["line"], o["plan"]["line"])
    check("a big release leads the line", o["fomc"]["line"].startswith("FOMC minutes at 2:00 PM ET: expect the big NQ move around it"), o["fomc"]["line"])
    check("every number carries its date", all(f["when"] for k in ("eve", "xmas", "mon", "plan", "fomc") for f in o[k]["facts"]), o["mon"]["facts"])
    check("an old VXN is never shown as today's; no files = an honest line, nothing invented", "356" not in json.dumps(o["old"]) and o["none"]["line"] == "No fresh read of NQ yet." and not o["none"]["facts"]
          and "weekend" in o["nul"]["line"], [o["old"]["line"], o["none"]])
print("FAILED" if fails else "ALL PASS")
sys.exit(1 if fails else 0)
