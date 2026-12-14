"""wave1211 of-edge 2026-12-10: the order-flow EDGE pack (engine/of_edge.py, pre-registered research/wave1211/of-edge/DESIGN.md),
its PC nightly runner (engine/of_edge_night.py, from engine/tickrec.autopilot) and its <= 90-byte ext block "ofe" (tools/pc_report).

  a. frozen: sha256(engine/of_edge.py) == FROZEN_SHA and sha256(the entry ledger) == LEDGER_SHA; a changed file is refused
  b. features use only bars CLOSED before the entry (no look-ahead); D1 / D6 / GS / AB / LL / EF hand cases; no data -> None
  c. variants: HS breadth, HT tight stop, HO overnight flow, H2 second hour, DH direction, HE no target; Holm
  d. the nightly: quiet hours, LE_OFEDGE=0, cached == one direct run, "nothing new", a timed-out kick resumes, own 4 files only
  e. tiny <= 90 B worst case; tickrec hook; pc_report reads plain JSON, "ofe" ext block, its progress is no news
  f. safety: imports nothing that can trade; the bot never imports it

    python -X utf8 -m tests.test_of_edge
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
ET = ZoneInfo("America/New_York")
RES: list = []

import numpy as np  # noqa: E402

from engine import of_edge as E  # noqa: E402
from engine import of_edge_night as N  # noqa: E402
from tests.test_of_cands import Clock, write_days  # noqa: E402
from tests.test_of_cont import sess  # noqa: E402


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(info)[:400]}"))


def bars(n=40, t_end=None, delta=10.0, vol=100.0, b20=0.0):
    """n 5m bars ending (last bar open) at t_end, rising 1 pt a bar."""
    t_end = t_end or int(dt.datetime(2026, 3, 4, 10, 0, tzinfo=ET).timestamp())
    t = np.array([t_end - 300 * (n - 1 - i) for i in range(n)], float)
    c = 20000 + np.arange(n, dtype=float)
    A = {"t": t, "o": c - 1, "h": c + 1, "l": c - 2, "c": c, "vol": np.full(n, vol), "delta": np.full(n, float(delta)),
         "b20": np.full(n, float(b20))}
    return A


def main() -> int:
    # ---- a. frozen
    check("a. engine/of_edge.py + entries.json sha256 == FROZEN_SHA / LEDGER_SHA", N.frozen_ok(), (N._sha(os.path.join(ROOT, "engine", "of_edge.py")),))
    with tempfile.TemporaryDirectory() as tr:
        os.makedirs(os.path.join(tr, "engine"))
        os.makedirs(os.path.join(tr, "research", "wave1211", "of-edge"))
        src = open(os.path.join(ROOT, "engine", "of_edge.py"), "rb").read().replace(b"\r\n", b"\n")
        led = os.path.join(ROOT, "research", "wave1211", "of-edge", "entries.json")
        open(os.path.join(tr, "engine", "of_edge.py"), "wb").write(src.replace(b"\n", b"\r\n"))
        shutil.copy(led, os.path.join(tr, "research", "wave1211", "of-edge", "entries.json"))
        ok_crlf = N.frozen_ok(tr)
        open(os.path.join(tr, "engine", "of_edge.py"), "wb").write(src.replace(b"MIN_SIDE, ALPHA = 30, 1.3, 20, 0.05", b"MIN_SIDE, ALPHA = 30, 1.2, 20, 0.05", 1))
        bad_code = N.frozen_ok(tr)
        open(os.path.join(tr, "engine", "of_edge.py"), "wb").write(src)
        L = json.load(open(led))
        L["trades"][0]["R"] = 99
        json.dump(L, open(os.path.join(tr, "research", "wave1211", "of-edge", "entries.json"), "w"), separators=(",", ":"))
        bad_led = N.frozen_ok(tr)
    check("a. a CRLF checkout still matches; a changed rule or a changed ledger row is refused", ok_crlf and not bad_code and not bad_led,
          (ok_crlf, bad_code, bad_led))
    led_rows = E.load_entries()
    check("a. ledger: 324 LIT + ATLAS backtest entries, no prices (id strat member day entry_t dir risk_pts pts R)",
          len(led_rows) == 324 and set(led_rows[0]) == {"id", "strat", "member", "day", "entry_t", "dir", "risk_pts", "pts", "R"}
          and {r["strat"] for r in led_rows} == {"LIT", "ATLAS"}, (len(led_rows), led_rows[0]))

    # ---- b. features
    A = bars()
    te = int(A["t"][-1]) + 300                       # entry exactly when the last bar closes
    f = E.features(A, te, 1)
    check("b. all buyers, long: D1 D6 GS LL(no b20 -> NO) EF(no) AB(no)", f == {"D1": True, "D6": True, "GS": True, "AB": False, "LL": False, "EF": False}, f)
    A2 = {k: v.copy() for k, v in A.items()}
    A2["delta"][-1] = -999
    f_in = E.features(A2, te - 1, 1)                 # the last bar has NOT closed at te - 1: it must not be seen
    f_prev = E.features(A, te - 1, 1)
    check("b. no look-ahead: a bar still open at entry changes nothing", f_in == f_prev, (f_in, f_prev))
    check("b. the last closed bar's delta against the trade -> D1 NO", E.features(A2, te, 1)["D1"] is False)
    check("b. short with every bar buying -> D1 / D6 / GS NO", not any(E.features(A, te, -1)[k] for k in ("D1", "D6", "GS")))
    A3 = {k: v.copy() for k, v in A.items()}
    A3["delta"][-3:] = -50                           # sellers hit the last 3 bars, price still rose: absorption for a long
    check("b. AB: aggressors against a long, price did not follow -> YES", E.features(A3, te, 1)["AB"] is True)
    A4 = {k: v.copy() for k, v in A.items()}
    A4["vol"][-3:] = 151
    A4["b20"][-6:] = 5
    f4 = E.features(A4, te, 1)
    check("b. EF: last 3 bars' volume >= 1.5 x the median -> YES; LL: b20 with the trade -> YES", f4["EF"] and f4["LL"], f4)
    A5 = {k: v.copy() for k, v in A.items()}
    g0 = E.globex_start(te)
    A5["delta"] = np.where(A5["t"] < g0, 1e6, -1.0)  # huge buying BEFORE 18:00 must not count in GS
    tev = int(dt.datetime(2026, 3, 4, 19, 0, tzinfo=ET).timestamp())
    A6 = bars(n=60, t_end=tev - 300)
    A6["delta"] = np.where(A6["t"] < E.globex_start(tev), 1e6, -1.0)
    check("b. GS counts only from the latest 18:00 ET", E.features(A6, tev, 1)["GS"] is False and E.globex_start(tev) ==
          int(dt.datetime(2026, 3, 4, 18, 0, tzinfo=ET).timestamp()), E.features(A6, tev, 1))
    check("b. no data: < 27 bars, or the last closed bar > 10 min before the entry -> None",
          E.features(bars(n=20), te, 1) is None and E.features(A, te + 3600, 1) is None)

    # ---- c. variants
    up = [20000 + 2 * i for i in range(78)]
    s = sess(up, 5.0)
    s["on_cvd"] = 100.0
    dd = E.day(s)
    check("c. a rising session with buyers: HC, HS, HT, HO, H2, HE long; DH none (no levels)",
          all(dd[k] and dd[k]["dir"] == 1 for k in ("HC", "HS", "HT", "HO", "H2", "HE")) and dd["DH"] is None, {k: bool(v) for k, v in dd.items()})
    check("c. HE has no target (out at the 15:55 close), HS / HC 2R", dd["HE"]["exit"] == "close" and dd["HC"]["exit"] in ("target", "close"), dd["HE"])
    check("c. HT's stop is beyond 10:00-10:25 (tighter than HC's)", dd["HT"]["risk_pts"] < dd["HC"]["risk_pts"], (dd["HT"]["risk_pts"], dd["HC"]["risk_pts"]))
    s2 = sess(up, [5.0 if i % 2 else -4.0 for i in range(78)])
    s2["on_cvd"] = -5.0
    d2 = E.day(s2)
    check("c. breadth 6 of 12 -> no HS; overnight CVD against -> no HO; HC still there", d2["HC"] and not d2["HS"] and not d2["HO"], {k: bool(v) for k, v in d2.items()})
    pth = [20000.0] * 78
    for i in range(12):
        pth[i] = 20000 + 3 * i
    for i in range(12, 78):
        pth[i] = 20033 - 0.5 * (i - 11)
    d3 = E.day(sess(pth, [5.0] * 12 + [-5.0] * 66))
    check("c. H2 needs the second hour to agree: price + CVD against -> no H2", d3["HC"] and not d3["H2"], {k: bool(v) for k, v in d3.items()})
    s4 = sess([20000 + (i if i < 12 else 11 - (i - 12) * 0.2) for i in range(78)], 5.0,
              lv={"onh": None, "onl": None, "pdh": 20009.5, "pdl": None})
    d4 = E.day(s4)
    check("c. DH only trades DF in the first-hour flow's direction (a PDH fade is short, HC long -> none)", d4["HC"] and d4["HC"]["dir"] == 1 and d4["DH"] is None,
          {k: bool(v) for k, v in d4.items()})
    h = E.holm({"a": 0.01, "b": 0.04, "c": 0.03, "d": None})
    check("c. Holm: 3 p -> 0.03, 0.06, 0.06; None stays None", h == {"a": 0.03, "b": 0.06, "c": 0.06, "d": None}, h)

    # ---- d. the nightly
    sat = dt.datetime(2026, 5, 9, 20, 0, tzinfo=ET).timestamp()
    wk = dt.datetime(2026, 5, 6, 11, 0, tzinfo=ET).timestamp()
    with tempfile.TemporaryDirectory() as td:
        days, od = os.path.join(td, "days"), os.path.join(td, "od")
        write_days(days, "2026-02-01", "2026-04-30", seed=5)
        check("d. trading hours -> not run", N.pc_nightly(now=wk, out_dir=od, days_dir=days) == {"ran": False, "why": "trading hours"})
        os.environ["LE_OFEDGE"] = "0"
        off = N.pc_nightly(now=sat, out_dir=od, days_dir=days)
        os.environ.pop("LE_OFEDGE")
        check("d. LE_OFEDGE=0 -> off", off == {"ran": False, "why": "off"}, off)
        import time as _t
        real = _t.time
        clk = Clock(step=40.0)
        N.time.time = clk.time
        try:
            r1 = N.pc_nightly(now=sat, out_dir=od, days_dir=days, budget_s=60)
        finally:
            N.time.time = real
        t1 = json.load(open(os.path.join(od, "ofedge_tiny.json")))
        check("d. a kick that runs out of time stops between chunks and leaves 'p'", r1.get("partial") and "p" in t1, (r1, t1))
        r2 = N.pc_nightly(now=sat + 3600, out_dir=od, days_dir=days)
        res = json.load(open(os.path.join(od, "ofedge_result.json")))
        direct = json.loads(json.dumps(E.run(days), default=str))
        same = all(res[k] == direct[k] for k in E.VARS) and res["E"] == direct["E"] and res["entries"] == direct["entries"]
        check("d. resumed run finishes; cached answer == one direct run (variants + entry features)", r2.get("ran") and not r2.get("partial") and same,
              (r2, res.get("entries"), direct.get("entries")))
        check("d. ledger entries in the synthetic months got features", res["entries"]["with_data"] > 20, res["entries"])
        check("d. again -> nothing new", N.pc_nightly(now=sat + 3700, out_dir=od, days_dir=days).get("why") == "nothing new")
        check("d. own files only: ofedge_{result,tiny,state,cache}.json", sorted(os.listdir(od)) == sorted(N.FILES), os.listdir(od))
        ti = json.load(open(os.path.join(od, "ofedge_tiny.json")))
        check("d. tiny has n / e / v, <= 90 B", set(ti) <= {"n", "e", "v"} and "v" in ti and N._n(ti) <= N.TINY_MAX, ti)
        json.dump({"v": 9, "rules": "x", "days": [1], "sig": 3}, open(os.path.join(od, "ofedge_cache.json"), "w"))
        os.remove(os.path.join(od, "ofedge_state.json"))
        r3 = N.pc_nightly(now=sat + 7200, out_dir=od, days_dir=days)
        check("d. a damaged cache is rebuilt", r3.get("ran") and not r3.get("partial"), r3)

    # ---- e. tiny + wiring
    big = {"E": {"n": 265, "F": {f: {"diff": -3.055, "verdict": "lead"} for f in E.FEATS}}}
    for k in E.VARS:
        big[k] = {"verdict": "fail", "oos": {"n": 123, "pf": 13.35}}
    tb = N.tiny(big, 0)
    check("e. worst-case tiny fitted <= 90 B (n, then PFs go)", N._n(tb) <= N.TINY_MAX and "e" in tb and "v" in tb, (tb, N._n(tb)))
    tp = N.fit({"p": [10, 300], "e": "x" * 200, "v": "y" * 100})
    check("e. 'p' is never cut", "p" in tp and N._n(tp) <= N.TINY_MAX, tp)
    tsrc = open(os.path.join(ROOT, "engine", "tickrec.py"), encoding="utf-8").read()
    check("e. tickrec.autopilot runs of_edge_night.pc_nightly with a budget ending 15 min before 02:00 ET, reports 'of_edge'",
          "of_edge_night.pc_nightly(_base(), budget_s=max(0.0, min(of_edge_night.KICK_S, left_now - 900)))" in tsrc and '"of_edge": of_eg' in tsrc)
    psrc = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
    check("e. pc_report reads ofedge_tiny.json as plain JSON (no engine import of the pack)", "ofedge_tiny.json" in psrc and "of_edge" not in
          psrc.replace("of_edge_night.tiny", "").replace("engine/of_edge_night", ""))
    import pc_report as P
    check("e. ext news: the 'ofe' progress is no news, a new answer is",
          P._news_of("ofe", {"p": [1, 2], "e": "a"}) == P._news_of("ofe", {"p": [2, 2], "e": "a"}) != P._news_of("ofe", {"e": "b"}))
    check("e. 'ofe' is not a core key; it is the very last ext block (takes leftover room, never moves another block)",
          "ofe" not in P.CORE_KEYS and P.EXT_TAIL[-1] == "ofe" and "ofe" not in P.EXT_LAST + P.EXT_ORDER)
    x = {"hd": {"hc": 1}, "upd": [{"t": 1, "lvl": "ok", "k": "x", "txt": "u"}], "ofe": {"e": "1,2", "v": "W0/-"}, "rc": {"z": "r" * 30}}
    core, exts = P.split({"v": 1, "t": 1, "kind": "le-live", **x})
    order = [k for e in exts for k in (e.get("x") or {})]
    check("e. split(): 'ofe' rides an ext post, after the other blocks", "ofe" in order and order[-1] == "ofe" and "ofe" not in core, (order, list(core)))

    # ---- f. safety
    import ast
    bad = []
    for f in ("of_edge.py", "of_edge_night.py"):
        tree = ast.parse(open(os.path.join(ROOT, "engine", f), encoding="utf-8").read())
        mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module} | \
               {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        bad += [f"{f}:{m}" for m in mods if any(x in m for x in ("ninjatrader", "live", "tradovate", "account", "arm", "order", "server", "control"))]
    users = [f for f in ("server.py", os.path.join("engine", "live.py"), os.path.join("engine", "lit_live.py"), os.path.join("engine", "ninjatrader.py"))
             if os.path.exists(os.path.join(ROOT, f)) and "of_edge" in open(os.path.join(ROOT, f), encoding="utf-8").read()]
    check("f. safety: of_edge / of_edge_night import nothing that can trade; the bot never imports them", not bad and not users, (bad, users))
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
