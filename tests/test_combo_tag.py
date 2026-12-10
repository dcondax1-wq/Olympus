"""night-pcfix (2026-12-10): an ATLAS trade on Zlarior's 50K (engine/combo50k) keeps its real strategy on the board.

    python -X utf8 -m tests.test_combo_tag          (< 1 s, fixtures only)

Dec 9: ATLAS's EMA (03:05 ET) and MACD (09:30 ET) shorts also ran on the 50K through the combo; the live board tagged both "LIT"
(-$240.79 / -$155.40) on a day LIT took no trade (engine/live_board.trade_log tagged every 50K trade "lit").
a. engine/accounts._ledger_trades carries the ledger's ATLAS member (src) + combo tag; LIT's own rows stay as they were.
b. engine/live_board.trade_log: the combo rows are key = the ATLAS member, member = EMA / MACD, bot "atlas", acct still the 50K's
   ("lit": the money is that account's); LIT's rows unchanged; the ledger check still sees the day as traded (no false alarm).
c. The pages (node): trading/tradingcore.homeRows and journal/edgecore.realRows read such a board row as ATLAS on the 50K (z50k,
   never ATLAS's own 25K); LIT's rows and ATLAS's own account rows as before.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import accounts, live_board  # noqa: E402

ET = ZoneInfo("America/New_York")
RES = []


def check(name, ok, info=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{(': ' + str(info)[:400]) if info and not ok else ''}")
    RES.append(bool(ok))


def ts(h, m, d=9):
    return int(dt.datetime(2026, 12, d, h, m, tzinfo=ET).timestamp())


def ledger():
    e1, e2, e3 = ts(3, 5), ts(9, 30), ts(10, 40, 8)
    rows = []
    for et_, key, nm, px, stop, pnl in ((e1, "ema_lon_vix", "EMA", 21500.0, 21530.0, -240.79), (e2, "macd_sweep", "MACD", 21450.0, 21470.0, -155.40)):
        rows.append({"t": et_ + 2, "side": "sell", "qty": 4, "entry": px, "stop": stop, "target": px - 60, "entry_t": et_, "src": key,
                     "strategy": f"{nm} (ATLAS on Zlarior 50K)", "combo": "atlas50k", "who": "ATLAS on Zlarior 50K",
                     "result": {"ok": True, "legs": [{"filled": 4, "fill_px": px, "ok": True}]}})
        rows.append({"t": et_ + 900, "side": "exit", "qty": 4, "reason": "STOP", "pnl": pnl, "entry_t": et_, "exit_t": et_ + 900,
                     "src": key, "strategy": nm, "combo": "atlas50k", "who": "ATLAS on Zlarior 50K"})
    rows.append({"t": e3 + 2, "side": "buy", "qty": 6, "entry": 21400.0, "stop": 21380.0, "target": 21560.0, "entry_t": e3,
                 "result": {"ok": True, "legs": [{"filled": 6, "fill_px": 21400.0, "ok": True}]}})
    rows.append({"t": e3 + 1800, "side": "exit", "qty": 6, "reason": "TARGET", "pnl": 960.0, "entry_t": e3, "exit_t": e3 + 1800})
    return rows, (e1, e2, e3)


def main() -> int:
    rows, (e1, e2, e3) = ledger()
    tr = {t["entry_t"]: t for t in accounts._ledger_trades(rows)}
    check("a1 the combo trades carry their ATLAS member + combo tag", tr[e1].get("member") == "ema_lon_vix" and tr[e2].get("member")
          == "macd_sweep" and tr[e1].get("combo") == "atlas50k", tr)
    check("a2 LIT's own trade has no member / combo key (byte for byte as before)", "member" not in tr[e3] and "combo" not in tr[e3], tr[e3])
    old = accounts.trade_row({"entry_t": e3, "side": "LONG", "qty": 1, "pnl": 5.0})
    check("a3 trade_row without them = the old keys", "member" not in old and "combo" not in old, old)

    accts = [{"id": "mffu50k_eval", "source": "pc", "trades": list(tr.values())}]
    log = live_board.trade_log(accounts=accts)
    by = {r["entry_t"]: r for r in log}
    check("b1 Dec 9: no 'LIT' row on a day LIT took no trade", not any(r.get("key") == "lit" and r.get("day") == "2026-12-09" for r in log),
          [(r.get("key"), r.get("day"), r.get("usd")) for r in log])
    check("b2 the EMA / MACD combo rows: key = member, member = EMA / MACD, bot atlas, $ kept",
          by[e1]["key"] == "ema_lon_vix" and by[e1]["member"] == "EMA" and by[e2]["member"] == "MACD" and by[e1].get("bot") == "atlas"
          and by[e1]["usd"] == -240.79 and by[e2]["usd"] == -155.40, (by[e1], by[e2]))
    check("b3 ... on the 50K's account (acct 'lit', live)", by[e1]["acct"] == "lit" and by[e1]["src"] == "live", by[e1])
    check("b4 LIT's own trade is still key 'lit', no bot tag", by[e3]["key"] == "lit" and "bot" not in by[e3] and by[e3].get("member") is None,
          by[e3])
    lit = {"days": [["2026-12-09", -396.19]], "room": 1400.0, "mll": 2000.0}
    chk = live_board.ledger_check(lit, {}, [r for r in log if r["src"] == "live"], now=ts(16, 0))
    check("b5 the ledger check still sees Dec 9 as traded on the 50K (no false 'ledger error')", not chk, chk)
    node = shutil.which("node")
    if not node:
        check("c. node is not installed: the page checks are skipped", True)
    else:
        js = """
const [tc, ec, e1, e3] = process.argv.slice(2);
const T = await import(tc), E = await import(ec);
const E1 = Number(e1), E3 = Number(e3), now = E3 + 7200;
const board = { trades: [
  { acct: 'lit', src: 'live', key: 'macd_sweep', member: 'MACD', bot: 'atlas', entry_t: E1, exit_t: E1 + 900, side: 'SHORT', qty: 4, usd: -155.4, r: -1, day: '2026-12-09', exit: 'STOP' },
  { acct: 'lit', src: 'live', key: 'lit', entry_t: E3, exit_t: E3 + 1800, side: 'LONG', qty: 6, usd: 960, r: 8, day: '2026-12-09', exit: 'TARGET' },
  { acct: 'atlas', src: 'live', key: 'ema_lon_vix', member: 'EMA', entry_t: E1 - 3600, exit_t: E1, side: 'SHORT', qty: 3, usd: -97, r: -1, day: '2026-12-09', exit: 'STOP' }] };
const home = T.homeRows({ board }).map((r) => [r.bot, r.ak, r.m, r.usd]);
const edge = E.realRows(null, null, { board, t: now }, now).map((r) => [r.bot, r.setup, r.usd]);
console.log(JSON.stringify({ home, edge }));
"""
        d = tempfile.mkdtemp(prefix="le_combo_js_")
        try:
            h = os.path.join(d, "h.mjs")
            with open(h, "w", encoding="utf-8") as fh:
                fh.write(js)
            wp = os.path.join(ROOT, "tools", "web_public")
            r = subprocess.run([node, h, "file://" + os.path.join(wp, "trading", "tradingcore.js"),
                                "file://" + os.path.join(wp, "journal", "edgecore.js"), str(ts(9, 30)), str(ts(10, 40))],
                               capture_output=True, text=True, timeout=60)
            o = json.loads((r.stdout or "{}").strip().splitlines()[-1] if r.stdout.strip() else "{}")
        except Exception as e:  # noqa: BLE001
            o = {"error": f"{e.__class__.__name__}: {e}"}
        finally:
            shutil.rmtree(d, ignore_errors=True)
        home = o.get("home") or []
        check("c1 trading page: the combo row = ATLAS on the 50K (z50k), member MACD", ["ATLAS", "z50k", "MACD", -155.4] in home, o)
        check("c2 trading page: LIT's row stays LIT on z50k; ATLAS's own row stays on its 25K (atlas25f)",
              ["LIT", "z50k", "", 960] in home and ["ATLAS", "atlas25f", "EMA", -97] in home, home)
        edge = o.get("edge") or []
        check("c3 journal: the combo row is ATLAS's (setup MACD), LIT's stays 'Live trade'",
              ["ATLAS", "MACD", -155.4] in edge and ["LIT", "Live trade", 960] in edge, o)
    n_ok = sum(RES)
    print(f"\n{n_ok}/{len(RES)} passed")
    return 0 if n_ok == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
