"""O2 (PREREG addendum, commit 26cd2d75): live LIT, skip a minor-only sweep when an unswept major pool sits within N ATR beyond
the extreme. Paper research only; writes results_o2.json.   python -X utf8 research/lit/fieldguide/o2_major.py"""
import importlib.util
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
spec = importlib.util.spec_from_file_location("tb", os.path.join(HERE, "textbook.py"))
tb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tb)

MAJOR = {"prior day high", "prior day low", "prior week high", "prior week low", "prior month high", "prior month low",
         "Asia high", "Asia low", "Asia 18-00 high", "Asia 18-00 low", "London high", "London low"}
T, Hh, L, C, MOD, DAY, days = tb.T, tb.Hh, tb.L, tb.C, tb.MOD, tb.DAY, tb.days
pc = np.concatenate([[C[0]], C[:-1]])
TR = np.maximum(Hh - L, np.maximum(abs(Hh - pc), abs(L - pc)))
ATR = pd.Series(TR).rolling(14).mean().to_numpy()
dser = pd.to_datetime(pd.Series(days))
wk = (dser - pd.to_timedelta(dser.dt.dayofweek, unit="D")).dt.strftime("%Y-%m-%d").to_numpy()
mo = dser.dt.strftime("%Y-%m").to_numpy()
di_of = {d: k for k, d in enumerate(days)}


def span(dlist):
    s = tb.d_start[dlist[0]]
    e = tb.d_end[dlist[-1]]
    return s, e


def majors(di):
    """(level, side, avail_idx) for the major pools of trading day di."""
    d = days[di]
    s, e = tb.d_start[d], tb.d_end[d]
    out = []
    if di > 0:
        a, z = span([days[di - 1]])
        out += [(Hh[a:z].max(), "H", s), (L[a:z].min(), "L", s)]
    pw = sorted({days[k] for k in range(di) if wk[k] < wk[di]})
    if pw:
        last = [x for x in pw if wk[di_of[x]] == wk[di_of[pw[-1]]]]
        a, z = span(last)
        out += [(Hh[a:z].max(), "H", s), (L[a:z].min(), "L", s)]
    pm = [days[k] for k in range(max(0, di - 30), di) if mo[k] < mo[di]]
    if pm:
        last = [x for x in pm if mo[di_of[x]] == mo[di_of[pm[-1]]]]
        a, z = span(last)
        out += [(Hh[a:z].max(), "H", s), (L[a:z].min(), "L", s)]
    m = MOD[s:e]
    for lo, hi in ((18 * 60, 24 * 60), (120, 300)):          # Asia 18-00, London 02-05
        ix = np.flatnonzero((m >= lo) & (m < hi)) + s
        if len(ix) > 6:
            out += [(Hh[ix].max(), "H", int(ix[-1]) + 1), (L[ix].min(), "L", int(ix[-1]) + 1)]
    return out


def skip(r, n_atr):
    if any(p in MAJOR for p in r["pools"]):
        return False
    d = 1 if r["side"] == "LONG" else -1
    i = int(np.searchsorted(T, r["entry_t"], side="right")) - 1
    di = di_of.get(DAY[i])
    if di is None:
        return False
    ext, atr = r["sweep_ext"], ATR[i]
    for lev, sd, av in majors(di):
        if av > i or (d == 1 and sd != "L") or (d == -1 and sd != "H"):
            continue
        beyond = (ext - lev) if d == 1 else (lev - ext)
        if not (0 < beyond <= n_atr * atr):
            continue
        seg = slice(av, i + 1)
        taken = (L[seg] < lev).any() if d == 1 else (Hh[seg] > lev).any()
        if not taken:
            return True
    return False


def main():
    R = json.load(open(os.path.join(ROOT, "research", "quant", "edge", "lit_rows_all.json")))
    L0 = tb.live_rows()
    out = {"prereg": "26cd2d75", "variants": {}}
    for n in (2, 1, 3):
        keep = np.array([not skip(r, n) for r in R])
        df = L0[keep].copy()
        row = {p: tb.period_stats(df, a, z) for p, a, z in tb.PERIODS}
        if n == 2:
            row["eval_2026H1"] = tb.eval_mc(df, "2026-01-01", "2026-06-30")
            row["eval_2026H2"] = tb.eval_mc(df, "2026-07-01", "2026-10-16")
            row["eval_2021_25"] = tb.eval_mc(df, "2021-11-01", "2025-12-31")
            row["fresh_skipped"] = [f"{r['day']} {r['side']} {r['exit']} {r['r']:+.2f}R" for r, k in zip(R, keep) if not k and r["day"] >= "2026-10-17"]
            row["fresh_kept"] = [f"{r['day']} {r['side']} {r['exit']} {r['r']:+.2f}R" for r, k in zip(R, keep) if k and r["day"] >= "2026-10-17"]
        out["variants"][f"O2 N={n}{'' if n == 2 else ' (sensitivity)'}"] = row
        print(n, json.dumps(row), flush=True)
    json.dump(out, open(os.path.join(HERE, "results_o2.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
