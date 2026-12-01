"""day-appqa2 (2026-12-01): the live site checked against the PC's fast status post (no accounts[] block, only glance + life + at).
  a. Rapid EOD 25K and Zlarior 25K #2 get balance / room / today from the glance bots + life.acc (no "no PC numbers")
  b. daily loss used comes from the glance bot / board card when accounts[] is missing
  c. after 18:00 ET Sunday-Thursday a closed trade of the day just ended is not "DONE TODAY" next to a $0 day (tradeDay)
  d. the live journal counts the 50K's trade once (board 'lit' = account 'mffu50k_eval')
  e. the chart model fills closed trades + exit prices from lite.at (25K #2, Rapid, "Stop hit at -")
  f. PC health: the newest stamp is the report age, the verdict label is not said twice
    python -X utf8 -m tests.test_nq_appqa2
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
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
RES = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {str(info)[:600]}"))


NOW = 1796089800   # Mon 2026-11-30 20:50 ET
LITE = {"v": 1, "kind": "le-live", "t": NOW - 60, "price": 27110.25,
        "pc_verdict": {"code": "FEED", "label": "FEED STALE", "level": "bad", "reason": "FEED STALE: no fresh NinjaTrader bars."},
        "reporter": {"t": NOW - 60, "server": True, "nt": True},
        "ext_t": NOW - 1600,
        "pc": {"running": True, "glance": {"t": NOW - 1300, "bots": [
            {"id": "lit", "name": "Zlarior", "on": True, "armed": True, "mode": "LIVE", "day": 0, "room": 2000, "mll": 2000},
            {"id": "atlas", "name": "ATLAS", "on": True, "armed": True, "mode": "LIVE", "day": 0, "room": 918, "mll": 1000, "dll": 600, "dll_used": 0},
            {"id": "rapid", "name": "Rapid EOD", "on": True, "armed": True, "mode": "LIVE", "day": 0, "room": 884, "mll": 1000},
            {"id": "b25k_2", "name": "Zlarior 25K #2", "on": True, "armed": True, "mode": "LIVE", "day": 0, "room": 710, "mll": 1000}]}},
        "board": {"today": "2026-12-01", "running": True,
                  "lit": {"id": "lit", "name": "Zlarior", "plan": "MFFU Builder 50K", "badge": "LIVE", "balance": 50401.0, "floor": 48401.0, "room": 2000.0, "mll": 2000.0,
                          "to_target": 2599.0, "today_pnl": 0.0, "status": "open", "dll": 1000.0, "dll_used": 0.0},
                  "atlas": {"id": "atlas", "name": "ATLAS", "plan": "MFFU Builder 25K funded", "badge": "LIVE", "configured": True, "balance": 25319.48, "floor": 24401.38,
                            "room": 918.1, "mll": 1000.0, "to_target": 1030.52, "today_pnl": 0.0, "status": "funded", "dll": 600.0},
                  "trades": [{"acct": "lit", "src": "live", "key": "lit", "entry_t": 1796022600, "exit_t": 1796061240, "side": "SHORT", "qty": 3, "exit": "STOP", "r": -1.011, "usd": -245.7, "open": False}]},
        "life": {"acc": {"x:b25k_2": {"bal": 25207.86}, "rapid": {"bal": 25132.48}}},
        "at": {"t": NOW - 1600, "a": [
            {"id": "mffu50k_eval", "tr": [[1796022600, 1796061240, -1, 3, 27126.25, 27166.75, 26809.0, "STOP", -245.7, -1.01]]},
            {"id": "b25k_2", "tr": [[1796022600, 1796061240, -1, 1, 27127.0, 27166.75, 26809.0, "STOP", -81.9, None]]},
            {"id": "rapid", "tr": [[1796055900, 1796059200, -1, 1, 27072.75, 27141.75, 26934.75, "STOP", -140.4, None]]}]}}

DRIVER = r"""
import fs from 'fs'; import path from 'path'; import { createRequire } from 'module';
const dir = process.argv[2], sc = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const D = await import(path.join(dir, 'nqdesk.mjs')), K7 = await import(path.join(dir, 'clock7.mjs')), A = await import(path.join(dir, 'acctcore.mjs'));
const L = await import(path.join(dir, 'livecore.mjs')), B = await import(path.join(dir, 'nqbars.mjs'));
const F = createRequire(import.meta.url)(path.join(dir, 'pc_feed.cjs'));
const H = createRequire(import.meta.url)(path.join(dir, 'pchealth_core.cjs'));
const lite = sc.lite, t = sc.now, biz = JSON.parse(fs.readFileSync(sc.biz, 'utf8'));
const h = F.homeOver({}, lite, t, null);
const accts = D.accounts(h, biz, t);
const cards = A.build(accts, K7.rows(lite, t), { lite, biz, nowS: t, today: K7.tradingDay(t) }).cards;
const live = L.build({ lite, bars: null, cards, nowS: t });
const post = { kind: 'le-bars', n: 2, b: [0, 0, 0, 0, 0, 0, 0, 0], t0: 1796022000, p0: 108440, tick: 0.25, t: t - 100, open: [], closed: [], ac: {} };
let chart = null; try { chart = B.model(post, 'all', t, lite); } catch (e) { chart = { err: String(e) }; }
const ids = (id) => (id === 'rapid' ? ['rapid'] : ['b25k_2']);
const out = {
  accts: accts.map((a) => ({ key: a.key, has: a.has, balance: a.balance, room: a.room, today: a.today })),
  dll: ['lit', 'atlas'].map((i) => { const r = A.dllOf([i], lite, 0); return r && r.text; }),
  tdayEvening: D.tradeDay(t), tdayNoon: D.tradeDay(1796058000), tdayFri: D.tradeDay(1795992000 + 6 * 86400 - 86400 * 0 + 5 * 3600 * 0),
  journal: live.journal.map((j) => [j.name || j.acct, j.usd]),
  chart: chart && chart.list ? chart.list.map((r) => [r.name, r.detail]) : chart,
  health: H.checks(lite, { now: t }).checks.map((c) => [c.id, c.say]),
};
console.log(JSON.stringify(out));
"""


def run():
    tmp = tempfile.mkdtemp(prefix="le_appqa2_")
    try:
        for f in ("nqdesk", "clock7", "acctcore", "livecore", "nqbars", "goals_model"):
            src = open(os.path.join(NQ, f + ".js"), encoding="utf-8").read()
            src = re.sub(r"from '\./(\w+)\.js(\?v=[\w.]+)?'", r"from './\1.mjs'", src)
            open(os.path.join(tmp, f + ".mjs"), "w", encoding="utf-8").write(src)
        shutil.copy(os.path.join(WEB, "pc_feed.js"), os.path.join(tmp, "pc_feed.cjs"))
        shutil.copy(os.path.join(NQ, "pchealth_core.js"), os.path.join(tmp, "pchealth_core.cjs"))
        open(os.path.join(tmp, "drv.mjs"), "w", encoding="utf-8").write(DRIVER)
        sc = os.path.join(tmp, "scen.json")
        json.dump({"biz": os.path.join(WEB, "business", "accounts.json"), "lite": LITE, "now": NOW}, open(sc, "w", encoding="utf-8"))
        r = subprocess.run(["node", os.path.join(tmp, "drv.mjs"), tmp, sc], capture_output=True, text=True, timeout=120)
        if r.returncode:
            print(r.stderr[:1500])
            return None
        return json.loads(r.stdout.strip().splitlines()[-1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    o = run()
    check("node ran", o is not None)
    if o is None:
        return 1
    A = {a["key"]: a for a in o["accts"]}
    check("a. Rapid has a balance, room and today from the glance + life.acc", A.get("rapid1", {}).get("has") and abs(A["rapid1"]["balance"] - 25132.48) < 0.01 and A["rapid1"]["room"] == 884, A)
    check("a. Zlarior 25K #2 has a balance and room", A.get("fresh25", {}).get("has") and abs(A["fresh25"]["balance"] - 25207.86) < 0.01 and A["fresh25"]["room"] == 710, A)
    check("b. daily loss used: 50K $0 of $1,000, ATLAS $0 of $600", o["dll"] == ["$0 of $1,000", "$0 of $600"], o["dll"])
    check("c. Mon 20:50 ET is already the Tue session; Mon noon is Mon", o["tdayEvening"] == "2026-12-01" and o["tdayNoon"] == "2026-11-30", (o["tdayEvening"], o["tdayNoon"]))
    n50 = sum(1 for j in o["journal"] if "50K" in str(j[0]))
    check("d. the 50K's trade is in the journal once", n50 == 1, o["journal"])
    ch = {r[0]: r[1] for r in o["chart"]} if isinstance(o["chart"], list) else {}
    check("e. the chart lists 25K #2 and Rapid, with the exit price", any("25K #2" in k and "27,166.75" in v for k, v in ch.items()) and any("Rapid" in k and "27,141.75" in v for k, v in ch.items()), o["chart"])
    hh = dict(o["health"])
    check("f. PC health: the report is 60 s old (the newest stamp), the verdict says FEED STALE once", "60 s ago" in hh["report"] and hh["server"].count("FEED STALE") == 1, hh)
    n, ok = len(RES), sum(RES)
    print(f"\n{ok}/{n} passed")
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
