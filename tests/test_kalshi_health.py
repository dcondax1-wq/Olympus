"""K8 cloud paper health (tools/kalshi_health.py) + the cloud runner's retries (tools/kalshi_cloud.http_get). No network.

  a. gaps       a full ledger = no incident; a leg with no row = 'missed' (high); weekends / holidays are never expected;
                nothing before the first row the runner ever wrote
  b. kinds      'late' (runner started after the slot), 'nodata', 'unsettled' (> 1 h open = medium, result unknown = high)
  c. log        new -> open, gone -> resolved, back -> reopened; never drops a row; merge of two logs keeps the first first_seen
  d. estimate   a missed window priced from the public tape (won / lost $, fee in), no trade under the cap = no fill
  e. retries    http_get: 429 / 5xx / network read again (2 waits), 404 final at once, dead network = NoData after 3 tries
  f. wiring     kalshi_cloud.health_pass never raises; commit() carries incidents.json only with the real ledger
  g. safety     GET only, no key, no order words

  python -X utf8 -m tests.test_kalshi_health
"""
from __future__ import annotations

import datetime as dt
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import kalshi_clock as C  # noqa: E402
from engine import kalshi_live as KL  # noqa: E402
from tools import kalshi_cloud as K  # noqa: E402
from tools import kalshi_health as H  # noqa: E402

RES: list = []
CFG = C.load_config(state_dir=os.path.join(ROOT, "research", "kalshi_cloud"))[0]
THU, FRI, MON = dt.date(2026, 12, 10), dt.date(2026, 12, 11), dt.date(2026, 12, 14)


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {info}"))


def row(day, lid, kind="bet", result="won", **kw):
    t = C.leg_open(C.LEG[lid], day)
    key = f"{day.isoformat()}:{lid}"
    out = [dict({"key": key, "kind": kind, "day": day.isoformat(), "leg": lid, "open_t": t, "t": t + 20, "side": C.LEG[lid]["side"]},
                **kw)]
    if kind == "bet" and result:
        out.append({"key": key + ":result", "kind": "result", "of": key, "result": result, "pnl": 1.0 if result == "won" else -2.5,
                    "t": t + 960})
    return out


def full(days):
    rs = []
    for d in days:
        for _, ids in C.windows(d, CFG):
            for lid in ids:
                rs += row(d, lid)
    return rs


def end_of(day):
    return C.et_epoch(day, 23, 0)


# ------------------------------------------------------------------------------------------------ a. gaps
rs = full([THU, FRI, MON])
check("a1. every window of Thu / Fri / Mon has a row: no incident", H.scan(rs, end_of(MON), CFG) == [], H.scan(rs, end_of(MON), CFG))
gone = [r for r in rs if not r["key"].startswith(f"{FRI.isoformat()}:gold_0530_down")]
f = H.scan(gone, end_of(MON), CFG)
check("a2. Friday's 05:15 gold row missing: one 'missed' incident, high", [(x["kind"], x["sev"], x["leg"]) for x in f]
      == [("missed", "high", "gold_0530_down")], f)
check("a3. the words say what happened in plain English", "did not happen" in f[0]["words"] and "gold" in f[0]["words"], f)
check("a4. Sat / Sun are never expected (no 'missed' on the weekend)",
      all(dt.date.fromisoformat(x["day"]).weekday() < 5 for x in H.scan(full([THU]), end_of(MON), CFG)))
xmas = dt.date(2026, 12, 25)
exp = H.expected(xmas, end_of(xmas), CFG)
check("a5. Christmas: the PC's holiday skips are the cloud's too (no window expected)", exp == [], exp)
check("a6. a window not 15 min old yet is not 'missed'",
      H.scan(full([THU]), C.leg_open(C.LEG["gold_0530_down"], FRI) + 60, CFG) == [])
check("a7. nothing before the first row the runner ever wrote (Thu am, before its first pm run, is not a gap)",
      all(x["day"] != THU.isoformat() or x["open_t"] >= C.leg_open(C.LEG["silver_1615_down"], THU)
          for x in H.scan([r for r in rs if r.get("day", r["key"][:10]) != THU.isoformat() or "1615" in r["key"] or "1700" in r["key"]], end_of(THU), CFG)))
check("a8. an empty ledger: no incident, no crash", H.scan([], end_of(MON), CFG) == [])

# ------------------------------------------------------------------------------------------------ b. kinds
rs2 = full([THU])
rs2 = [r for r in rs2 if r["key"] not in (f"{THU}:gold_1700_up", f"{THU}:silver_1700_up", f"{THU}:silver_1615_down")
       and r.get("of") not in (f"{THU}:gold_1700_up", f"{THU}:silver_1700_up", f"{THU}:silver_1615_down")]
rs2 += row(THU, "gold_1700_up", kind="skip", why="missed: the runner started after the window's 10-45 s entry slot")
rs2 += row(THU, "silver_1700_up", kind="nodata", why="no data from Kalshi (HTTP 503)")
rs2 += row(THU, "silver_1615_down", result=None)
f = {x["kind"]: x for x in H.scan(rs2, end_of(THU), CFG)}
check("b1. late start -> 'late' (medium)", f.get("late", {}).get("sev") == "medium", f)
check("b2. nodata row -> 'nodata' (medium) with Kalshi's answer in the words", f.get("nodata", {}).get("sev") == "medium"
      and "503" in f["nodata"]["words"], f)
check("b3. a bet open more than 1 h -> 'unsettled' (medium)", f.get("unsettled", {}).get("sev") == "medium", f)
rs3 = row(THU, "gold_0530_down", result=None) + [{"key": f"{THU}:gold_0530_down:result", "kind": "result",
                                                     "of": f"{THU}:gold_0530_down", "result": "unknown", "why": "no result in 3 days"}]
f3 = H.scan(rs3, end_of(THU), CFG)
check("b4. result 'unknown' -> 'unsettled' high", any(x["kind"] == "unsettled" and x["sev"] == "high" for x in f3), f3)
check("b5. a bet still inside its first hour is not 'unsettled'",
      not any(x["kind"] == "unsettled" for x in H.scan(row(THU, "gold_0530_down", result=None),
                                                        C.leg_open(C.LEG["gold_0530_down"], THU) + 1800, CFG)))

# ------------------------------------------------------------------------------------------------ c. log
found = H.scan(gone, end_of(MON), CFG)
log, new, res = H.update([], found, 100.0)
check("c1. a new incident is logged open with first_seen", new == [found[0]["id"]] and log[0]["status"] == "open"
      and log[0]["first_seen"] == 100.0, log)
log, new, res = H.update(log, found, 200.0)
check("c2. seen again: same row, last_seen moves, nothing new", new == [] and len(log) == 1 and log[0]["last_seen"] == 200.0
      and log[0]["first_seen"] == 100.0, log)
log, new, res = H.update(log, [], 300.0)
check("c3. gone from the scan: resolved (kept, never dropped)", res == [found[0]["id"]] and log[0]["status"] == "resolved"
      and len(log) == 1, log)
log, new, res = H.update(log, found, 400.0)
check("c4. back again: reopened, counted", log[0]["status"] == "open" and log[0]["reopened"] == 1 and "resolved_t" not in log[0], log)
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "incidents.json")
    H.save_log(log, 500.0, p)
    back = H.load_log(p)
    check("c5. save / load round trip, header counts the open high ones", back == log and '"high": 1' in open(p).read(), back)
    other = [dict(log[0], first_seen=50.0, last_seen=60.0, status="resolved")]
    m = H.merge_logs(other, back)
    check("c6. merging two sessions' logs: one row, the earliest first_seen, the newest state", len(m) == 1
          and m[0]["first_seen"] == 50.0 and m[0]["status"] == "open", m)
    check("c7. a broken log file reads as empty (no crash)", (open(p, "w").write("{oops") and H.load_log(p)) == [])

# ------------------------------------------------------------------------------------------------ d. estimate
inc = {"leg": "gold_1700_up", "open_t": C.leg_open(C.LEG["gold_1700_up"], FRI)}
tk = C.ticker("KXGOLD15M", inc["open_t"])


def fake(result, trades):
    def get(path):
        if path == f"/markets/{tk}":
            return {"market": {"ticker": tk, "status": "finalized", "result": result}}
        if path.startswith(f"/markets/trades?ticker={tk}"):
            return {"trades": trades}
        raise K.NoData("HTTP 404", 404)
    return get


tr = [{"taker_side": "yes", "yes_price_dollars": "0.55", "count_fp": "10"}, {"taker_side": "no", "yes_price_dollars": "0.54", "count_fp": "5"}]
e = H.estimate(inc, CFG, fake("yes", tr))
fee = C.fee(0.55, 4)
check("d1. missed gold UP, public tape 55c, market said yes: would have won 4 x (1 - 0.55) - fee",
      e.get("would") == "won" and e.get("n") == 4 and abs(e["pnl"] - round(4 - 4 * 0.55 - fee, 2)) < 1e-9, e)
e = H.estimate(inc, CFG, fake("no", tr))
check("d2. ...and if the market said no: lost the stake + fee", e.get("would") == "lost" and e["pnl"] < -2.0, e)
e = H.estimate(inc, CFG, fake("yes", [{"taker_side": "yes", "yes_price_dollars": "0.80", "count_fp": "10"}]))
check("d3. only trades over the 70c cap: 'no fill', no $", "no fill" in e.get("would", "") and "pnl" not in e, e)

# ------------------------------------------------------------------------------------------------ e. retries
calls, slept = [], []


def flaky(codes):
    seq = list(codes)

    def once(path, timeout):
        calls.append(path)
        c = seq.pop(0)
        if c == 200:
            return {"ok": True}
        raise K.NoData(f"HTTP {c}" if c else "URLError", c or None)
    return once


calls.clear(); slept.clear()
check("e1. 429, 503, then OK: the answer, after 2 waits", K.http_get("/x", once=flaky([429, 503, 200]), sleep=slept.append) == {"ok": True}
      and len(calls) == 3 and slept == list(K.RETRY_WAITS), (calls, slept))
calls.clear(); slept.clear()
try:
    K.http_get("/x", once=flaky([404, 200]), sleep=slept.append)
    got = None
except K.NoData as ex:
    got = ex
check("e2. 404 is final at once (no market): NoData 404, one call, no wait", got is not None and got.status == 404 and len(calls) == 1
      and slept == [], (calls, slept))
calls.clear(); slept.clear()
try:
    K.http_get("/x", once=flaky([0, 0, 0, 200]), sleep=slept.append)
    got = None
except K.NoData as ex:
    got = ex
check("e3. dead network: 3 tries then NoData (the runner logs 'no data')", got is not None and len(calls) == 3, calls)
check("e4. the retry waits fit the 10-45 s entry slot (under 3 s in all)", sum(K.RETRY_WAITS) < 3)

# ------------------------------------------------------------------------------------------------ f. wiring
said = []
orig = (K.LEDGER, K.INCIDENTS)
with tempfile.TemporaryDirectory() as d:
    K.INCIDENTS = os.path.join(d, "inc.json")
    K.LEDGER = os.path.join(d, "missing-ledger.json")
    try:
        out = K.health_pass(say=said.append)
    finally:
        K.LEDGER, K.INCIDENTS = orig
check("f1. health_pass on an empty / missing ledger: no raise, prints the 'no gaps' line", out == [] and any("no gaps" in s for s in said), said)
src = open(os.path.join(ROOT, "tools", "kalshi_cloud.py"), encoding="utf-8").read()
check("f2. commit() adds incidents.json only for the real ledger (tests' temp ledgers commit ONLY the two files)",
      "extra = [INCIDENTS] if ledger == LEDGER" in src)
check("f3. the runner calls the health pass after every --run", "Runner(clock=synced_clock()).run(a.run)\n        health_pass()" in src)

# ------------------------------------------------------------------------------------------------ g. safety
hs = open(os.path.join(ROOT, "tools", "kalshi_health.py"), encoding="utf-8").read()
check("g1. no POST / DELETE / auth / key / order call in kalshi_health",
      not re.search(r"(method\s*=\s*['\"](POST|DELETE|PUT)|Authorization|KALSHI-ACCESS|private_key|create_order|/portfolio)", hs))
check("g2. no owner name / email / account id in the file", "@gmail" not in hs and "demetrades" not in hs.lower())

print(f"\n{sum(RES)}/{len(RES)} passed")
sys.exit(0 if all(RES) else 1)
