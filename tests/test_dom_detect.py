"""day-1215-flow 2026-12-15: engine/dom_detect.py, order-book (DOM) event detectors on LE_DepthRec rows (research, read-only).
Hand-built depth / trade frames only (no recorded depth exists yet); no network, nothing written in the repo, nothing that can trade.
  a. icebergs: a bid at P that keeps refilling 100 while 400 trades there is found; a big bid eaten once is not; tickrec t_ns works
  b. pull_stack: a pull at a level (with trades and with only the br flow as evidence) and a stack are found; a level that was
     traded away is not a pull; a quiet level gives nothing
  c. spoofs: a wall pulled 2 ticks before price reaches it is flagged; a wall that gets traded through is not
  d. empty / None / torn / column-short input -> empty results, summary counts, nothing raises (a torn CSV via load_depth)
  e. safety: dom_detect imports nothing that can trade; the bot never imports it
    python -X utf8 -m tests.test_dom_detect
"""
from __future__ import annotations

import ast
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
RES: list = []

import pandas as pd  # noqa: E402

from engine import dom_detect as D  # noqa: E402

TK = 0.25


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(info)[:400]}"))


def row(t, bp, bid=None, ask=None, base=10, ba=0, br=0, aa=0, ar=0):
    """One LE_DepthRec row: bid levels at bp, bp-1t, ... ask levels at bp+1t, ... (size `base` unless overridden by price)."""
    bid, ask = bid or {}, ask or {}
    r = {"t_ms": int(t), "bp": bp}
    for k in range(10):
        bpx, apx = round(bp - k * TK, 2), round(bp + (k + 1) * TK, 2)
        r[f"bd{k + 1}"], r[f"bs{k + 1}"] = k, bid.get(bpx, base)
        r[f"ad{k + 1}"], r[f"as{k + 1}"] = k + 1, ask.get(apx, base)
    r.update({"ba": ba, "br": br, "aa": aa, "ar": ar, "ne": 1, "k": 0})
    return r


def frame(rows):
    return pd.DataFrame(rows)


def trades(lst):
    return pd.DataFrame(lst, columns=["t_ms", "price", "size", "side"])


def main() -> int:
    # ---- a. icebergs
    P = 100.0
    dep = frame([row(t, P, bid={P: 100}) for t in (0, 250, 500, 750, 1000)] + [row(1250, P - TK)])
    tr = trades([(t, P, 100, -1) for t in (100, 350, 600, 850)])
    ice = D.icebergs(dep, tr)
    ok = len(ice) == 1 and ice.iloc[0].price == P and ice.iloc[0].side == "bid" and ice.iloc[0].traded == 400 \
        and ice.iloc[0].max_shown == 100 and ice.iloc[0].reloads >= D.ICE_RELOADS
    check("a. iceberg: bid at P refills 100 while 400 sells hit it -> 1 bid iceberg (traded 400, shown 100, >= 2 reloads)", ok, ice)
    check("a. iceberg output columns", list(ice.columns) == D.ICE_COLS, list(ice.columns))
    tns = tr.rename(columns={"t_ms": "t_ns"}).assign(t_ns=lambda x: x.t_ns * 1_000_000)
    check("a. iceberg: engine.tickrec trades (t_ns) read the same", len(D.icebergs(dep, tns)) == 1, D.icebergs(dep, tns))
    buys = tr.assign(side=1)
    check("a. iceberg: the same prints as BUYS (lifting the ask) do not count against the bid", D.icebergs(dep, buys).empty,
          D.icebergs(dep, buys))
    dep2 = frame([row(t, P, bid={P: s}) for t, s in ((0, 400), (250, 300), (500, 200), (750, 100))] + [row(1000, P - TK)])
    ice2 = D.icebergs(dep2, tr)
    check("a. a plain 400 bid eaten once (shown 400, traded 400, no refill) is NOT an iceberg", ice2.empty, ice2)
    check("a. no trades -> no icebergs", D.icebergs(dep, None).empty and D.icebergs(dep, trades([])).empty)

    # ---- b. pull / stack
    L = 99.0     # 4 ticks under the best bid
    H = 101.0    # 4 ticks over the best ask (ask level 4)
    rows = [row(t, P, bid={L: 100}, ask={H: 10}) for t in (0, 250, 500, 750, 1000)]
    rows.append(row(1250, P, bid={L: 10}, ask={H: 100}, br=90, aa=90))
    rows += [row(t, P, bid={L: 10}, ask={H: 100}) for t in (1500, 1750, 2000)]
    dep = frame(rows)
    lv = {"PDL": L, "PDH": H, "quiet": 98.5}
    ps = D.pull_stack(dep, lv)
    pull = ps[ps.kind == "pull"]
    stack = ps[ps.kind == "stack"]
    check("b. pull at PDL (100 -> 10 in 250 ms, br=90 removed, no trades given) detected",
          len(pull) == 1 and pull.iloc[0].level == "PDL" and pull.iloc[0].side == "bid" and pull.iloc[0].before == 100
          and pull.iloc[0].after == 10 and pull.iloc[0].t_ms == 1250, ps)
    check("b. stack at PDH (10 -> 100 on the ask) detected",
          len(stack) == 1 and stack.iloc[0].level == "PDH" and stack.iloc[0].side == "ask" and stack.iloc[0].after == 100, ps)
    check("b. a quiet level gives nothing; output columns", "quiet" not in set(ps.level) and list(ps.columns) == D.PS_COLS, ps)
    ps_t = D.pull_stack(dep, lv, trades([(600, 100.25, 1, 1)]))
    check("b. with trades (none at PDL) the pull is still found", (ps_t.kind == "pull").sum() == 1, ps_t)
    ps_f = D.pull_stack(dep, lv, trades([(1100, L, 90, -1)]))
    check("b. 90 lots TRADED at PDL inside the drop -> filled, not a pull", (ps_f.kind == "pull").sum() == 0, ps_f)
    dep_nf = frame([dict(r, br=0) for r in rows])
    ps_nf = D.pull_stack(dep_nf.assign(ne=1), lv)
    check("b. no trades and the flow shows no removal on the bid -> no pull (evidence missing)",
          (ps_nf.kind == "pull").sum() == 0, ps_nf)

    # ---- c. spoofs
    W = 101.0
    rows = [row(t, P) for t in range(0, 10_000, 1000)]                 # 10 s of a normal book (median 10 a level)
    rows.append(row(10_000, P, ask={W: 200}))                          # wall 3 ticks over the best ask
    rows.append(row(11_000, P + TK, ask={W: 200}))                     # price comes up: wall 2 ticks over the ask
    rows.append(row(12_000, P + TK))                                   # ... and the wall is pulled
    rows += [row(13_000, P + 3 * TK), row(14_000, P + 4 * TK)]         # then price trades up through 101.00
    tr = trades([(10_500, P + TK, 5, 1), (11_500, P + 2 * TK, 5, 1), (13_500, W, 5, 1)])
    sp = D.spoofs(frame(rows), tr)
    ok = len(sp) == 1 and sp.iloc[0].price == W and sp.iloc[0].side == "ask" and sp.iloc[0].t_on == 10_000 \
        and sp.iloc[0].t_off == 12_000 and sp.iloc[0].life_ms == 2000 and sp.iloc[0]["size"] == 200
    check("c. ask wall 200 pulled 2 ticks before price reaches it -> 'probable spoof (pulled before touch)'", ok, sp)
    check("c. spoof output columns / note", list(sp.columns) == D.SPOOF_COLS and (sp.note == D.SPOOF_NOTE).all(), sp)
    check("c. the same pulled wall without trades (never at the best ask) is still flagged", len(D.spoofs(frame(rows))) == 1,
          D.spoofs(frame(rows)))
    rows = [row(t, P) for t in range(0, 10_000, 1000)]
    rows.append(row(10_000, P, ask={W: 200}))
    rows.append(row(11_000, P + 2 * TK, ask={W: 200}))
    rows.append(row(12_000, P + 3 * TK, ask={W: 200}))                 # wall is now the best ask
    rows.append(row(12_500, P + 3 * TK, ask={W: 120}))
    rows.append(row(13_000, P + 3 * TK, ask={W: 60}))
    rows.append(row(13_500, P + 4 * TK))                               # eaten through: bid now 101.00
    tr = trades([(12_100, W, 80, 1), (12_600, W, 60, 1), (13_100, W, 60, 1)])
    sp2 = D.spoofs(frame(rows), tr)
    check("c. a wall that gets traded through (200 bought at 101.00) is NOT a spoof", sp2.empty, sp2)
    rows_long = [row(t, P) for t in range(0, 10_000, 1000)] + [row(t, P, ask={W: 200}) for t in range(10_000, 22_000, 1000)] \
        + [row(22_000, P)]
    check("c. a wall that sat 12 s (>= SPOOF_LIFE_MS) before it left is not flagged", D.spoofs(frame(rows_long), trades([])).empty,
          D.spoofs(frame(rows_long), trades([])))

    # ---- d. empty / torn input
    bad = []
    lvs = {"PDH": 101.0}
    for name, dp, tt in (("empty", pd.DataFrame(), pd.DataFrame()), ("None", None, None),
                         ("no bp", pd.DataFrame({"t_ms": [1, 2]}), None),
                         ("junk", pd.DataFrame({"t_ms": ["x", None], "bp": ["", "nan"]}), pd.DataFrame({"t_ms": ["a"], "price": [None]})),
                         ("short cols", pd.DataFrame({"t_ms": [0, 250], "bp": [100.0, 100.0], "bs1": [5, 5]}), trades([])),
                         ("one row", frame([row(0, P)]), trades([(0, P, 1, -1)]))):
        try:
            r = (D.icebergs(dp, tt), D.pull_stack(dp, lvs, tt), D.spoofs(dp, tt), D.summary(dp, tt, lvs))
            if not (r[0].empty and r[1].empty and r[2].empty and r[3]["icebergs"] == r[3]["pulls"] == r[3]["spoofs"] == 0):
                bad.append((name, "not empty"))
        except Exception as e:  # noqa: BLE001
            bad.append((name, repr(e)))
    check("d. empty / None / column-short / junk / one-row input -> empty results, never raises", not bad, bad)
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "NQ_2026-12-15.csv")
        dep = frame([row(t, P, bid={P: 100}) for t in (0, 250, 500, 750, 1000)] + [row(1250, P - TK)])
        txt = dep.to_csv(index=False)
        with open(p, "w", encoding="utf-8") as f:
            f.write(txt + "1500,100.0,0,1,2")                         # torn last line (written while read)
        x = D.load_depth(p)
        s = D.summary(x, trades([(t, P, 100, -1) for t in (100, 350, 600, 850)]), {"PDL": 99.0})
        check("d. load_depth reads a torn LE_DepthRec CSV (the torn row is kept padded or dropped) and summary counts the iceberg",
              len(x) in (6, 7) and s == {"rows": len(x), "icebergs": 1, "pulls": 0, "stacks": 0, "spoofs": 0}, (len(x), s))
        check("d. load_depth on a missing file -> empty frame", D.load_depth(os.path.join(td, "nope.csv")).empty)

    # ---- e. safety
    tree = ast.parse(open(os.path.join(ROOT, "engine", "dom_detect.py"), encoding="utf-8").read())
    mods = {nn.module for nn in ast.walk(tree) if isinstance(nn, ast.ImportFrom) and nn.module} | \
           {a.name for nn in ast.walk(tree) if isinstance(nn, ast.Import) for a in nn.names}
    names = mods | {f"{nn.module}.{a.name}" for nn in ast.walk(tree) if isinstance(nn, ast.ImportFrom) and nn.module
                    for a in nn.names}
    bad = [m for m in names if m in ("server", "engine.live", "engine.lit_live", "engine.ninjatrader")
           or m.startswith(("engine.account_", "engine.live.", "engine.lit_live.", "engine.ninjatrader."))
           or any(x in m for x in ("tradovate", "order", "arm", "control"))]
    check("e. safety: dom_detect imports nothing that can trade (server / engine.live / lit_live / ninjatrader / account_*)",
          not bad and mods <= {"__future__", "numpy", "pandas", "engine", "warnings"}, (bad, mods))
    users = [f for f in ("server.py", os.path.join("engine", "live.py"), os.path.join("engine", "lit_live.py"),
                         os.path.join("engine", "ninjatrader.py"))
             if os.path.exists(os.path.join(ROOT, f)) and "dom_detect" in open(os.path.join(ROOT, f), encoding="utf-8").read()]
    check("e. safety: server.py / engine/live.py / engine/lit_live.py / engine/ninjatrader.py never import dom_detect", not users, users)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
