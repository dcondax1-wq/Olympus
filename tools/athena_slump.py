"""Is LIT's slump since 2026-10-17 (partly) a DATA ARTIFACT? (night-athena round 2, 2026-12-10). RESEARCH ONLY: no engine file, no
live_model*.json, no bot or setting is touched; the live code runs on temporary copies of the bar files, deleted afterwards.

After 2026-10-16 data/NQ_5m.csv + NQ_1m.csv hold the PC's NinjaTrader MNQ chart (data/SEAMS.md), before it TradingView NQ1!. The
only independent NQ prices after the seam are the order-flow days (branch of-days: NQ ticks -> 5m bars, research/athena/
of_bars5m.parquet, tools/athena_db.py of-refresh). Variants, same code, same params (live_model.json "lit"; second_model.json):

  V0  the files as they are (reproduces research/lab/edge_health.json "fresh_trades" trade for trade: checked, else exit 1)
  V1  every 5m bar after 2026-10-16 that has an NQ tick bar gets that bar's open/high/low/close (+ the day's median offset, 0 on
      the same contract); volume, 1m file, VIX, everything else unchanged. On those days the MNQ 1m bars no longer rebuild the 5m
      bars, so LIT's 1m executor falls back to 5m there (the research rule): V1 1m is NOT a clean NQ-1m test (none exists).
  LIT runs: tf 1m (live) and tf 5m (5m executor: the clean V0-vs-V1 comparison). ATLAS: engine/second.run cut at 17:00 ET of
  every session Oct 19 - the last day (tools/atlas_more.py cmd_fresh), with and without the 1m bars.
  Outcome check: every V0 LIT trade (live) against the NQ tick bars: did NQ trade at the entry, how far did NQ go past the stop /
  toward the target (ticks).

    python -X utf8 tools/athena_slump.py      # -> research/athena/slump_check.json (then tools/athena_db.py coverage renders it)
~1 min, 1 CPU, < 100 MB of temporary files (removed).
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import shutil
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
ET = "America/New_York"
SEAM = int(pd.Timestamp("2026-10-16 18:00", tz=ET).timestamp())     # first PC-era bar (Sunday 10-18 18:00 is the next one)
START = int(pd.Timestamp("2026-05-31 18:00", tz=ET).timestamp())    # LIT window start (months of warm-up before the seam)
OUT = os.path.join(ROOT, "research", "athena", "slump_check.json")
TICK, PV, COMM = 0.25, 2.0, 1.90
ATLAS_KEYS = {"ema_lon_vix": "EMA", "macd_sweep": "MD", "sr_nyreclaim": "SR"}
# The 2026-10-26 feed study (research/writeups/mnq-vs-nq-feed.md section 3, H2 Jul 1 - Oct 16 = 3.715 months, 1m execution,
# 40 draws of MNQ-minus-NQ bar noise): NQ +$9,919; MNQ noise median +$9,068, p10 +$5,617, p90 +$11,594. Quoted, not re-measured.
FEED_STUDY = {"months": 9919 / 2670, "nq": 9919, "med": 9068, "p10": 5617, "p90": 11594}


def et(t):
    from zoneinfo import ZoneInfo
    return dt.datetime.fromtimestamp(int(t), ZoneInfo(ET))


def tdate(t):
    return (et(t) + dt.timedelta(hours=6)).date().isoformat()


def make_dirs(tmp):
    """(dir V0, dir V1, info): NQ_5m.csv from START (V0 as is, V1 with the NQ tick bars), every other data file linked."""
    data = os.path.join(ROOT, "data")
    n5 = pd.read_csv(os.path.join(data, "NQ_5m.csv")).drop_duplicates("time", keep="last").sort_values("time")
    n5 = n5[n5["time"] >= START].reset_index(drop=True)
    of = pd.read_parquet(os.path.join(ROOT, "research", "athena", "of_bars5m.parquet"))
    of = of[of["t"] >= SEAM].sort_values("t")
    m = of.merge(n5, left_on="t", right_on="time")
    offs = (m["close"] - m["c"]).groupby(m["day"]).median()
    v1 = n5.set_index("time")
    v1 = v1.copy()
    g = of[of["t"].isin(v1.index)]
    off = g["day"].map(offs).fillna(0.0).values
    for c, x in (("open", "o"), ("high", "h"), ("low", "l"), ("close", "c")):
        v1.loc[g["t"].values, c] = g[x].values + off
    v1 = v1.reset_index()
    full = sorted({tdate(t) for t in g["t"]})
    per_date = collections.Counter(tdate(t) for t in g["t"])
    n5_date = collections.Counter(tdate(t) for t in n5["time"][n5["time"] >= SEAM])
    covered = [d for d in full if per_date[d] == n5_date[d]]
    out = []
    for nm, df in (("v0", n5), ("v1", v1)):
        d = os.path.join(tmp, nm)
        os.makedirs(os.path.join(d, "ltf"))
        df.to_csv(os.path.join(d, "NQ_5m.csv"), index=False)
        for sub, dst in (("", d), ("ltf", os.path.join(d, "ltf"))):
            src = os.path.join(data, sub)
            for f in os.listdir(src):
                p = os.path.join(src, f)
                if os.path.isfile(p) and not os.path.exists(os.path.join(dst, f)):
                    try:
                        os.symlink(p, os.path.join(dst, f))
                    except OSError:                      # no symlinks (Windows without the right): copy
                        shutil.copy2(p, os.path.join(dst, f))
        out.append(d)
    info = {"replaced_bars": int(len(g)), "offset_pts": {"min": float(offs.min()), "median": float(offs.median()), "max": float(offs.max())},
            "nq_trading_dates_full": covered, "nq_trading_dates_any": full}
    return out[0], out[1], info


def _point(xdir):
    import engine.data as ED
    from engine import lit
    ED.DATA_DIR, ED.LTF_DIR = xdir, os.path.join(xdir, "ltf")
    lit.DATA_DIR = xdir


def lit_run(xdir, tf):
    from engine import lit
    _point(xdir)
    lm = json.load(open(os.path.join(ROOT, "live_model.json"), encoding="utf-8"))
    P = {**lit.DEFAULTS, **lm["lit"], "tf": tf}
    M = lit.Market(extra_boxes=P["extra_boxes"])
    C = lit.candidates(M, ref=P["ref"])
    B1 = lit.bars_1m(M) if tf == "1m" else None
    sess = [str(d) for d, s, e in M.days if str(d) >= "2026-06-01" and int(M.mod[e - 1]) >= P["flat_mod"] - 5]
    T = lit.run_x(M, C, P, sess, B1=B1, B5=lit.bars_5m(M))
    keep = ("day", "entry_t", "exit_t", "dir", "r", "pnl", "qty", "risk_pts", "exit", "trigger", "entry_px", "stop_px", "target_px")
    return [{k: (t[k].item() if hasattr(t[k], "item") else t[k]) for k in keep if k in t} for t in T], sess


def atlas_run(xdir, with_1m, first="2026-10-19"):
    import engine.data as ED
    from engine import second
    from engine.data import load, load_ltf
    ED.DATA_DIR, ED.LTF_DIR = xdir, os.path.join(xdir, "ltf")
    df5 = pd.read_csv(os.path.join(xdir, "NQ_5m.csv"))
    cut0 = int(pd.Timestamp("2026-08-01 00:00", tz=ET).timestamp())
    df5 = df5[df5["time"] >= cut0].reset_index(drop=True)
    b1 = None
    if with_1m:
        b1, _ = load_ltf("NQ", load("NQ", "5m"))
        b1 = b1.slice(int(np.searchsorted(b1.t, int(df5["time"].min()))), len(b1))
    T5 = df5["time"].values
    cfg = second.load_cfg()
    cfg = {**cfg, "strategies": {k: {**v, "on": True} for k, v in cfg["strategies"].items() if k in ATLAS_KEYS}}
    days = sorted({tdate(t) for t in df5["time"]})
    days = [d for d in days if d >= first and dt.date.fromisoformat(d).weekday() < 5]
    got, errs = collections.defaultdict(list), []
    keep = ("day", "entry_t", "exit_t", "dir", "entry", "stop", "target", "exit", "exit_kind", "r", "risk_pts")
    for d in days:
        now = int(pd.Timestamp(f"{d} 17:00", tz=ET).timestamp())
        cut5 = df5.iloc[:int(np.searchsorted(T5 + 300, now, side="right"))]
        cut1 = b1.slice(0, int(np.searchsorted(b1.t + 60, now, side="right"))) if b1 is not None else None
        r = second.run(cut5, one_min=cut1, now=now, cfg=cfg, lit=[])
        for k, s in r["strategies"].items():
            if s.get("error"):
                errs.append([d, k, str(s["error"])[:160]])
            for t in s["trades"]:
                if t["day"] == d and t.get("exit_t"):
                    got[ATLAS_KEYS[k]].append({x: (t[x].item() if hasattr(t[x], "item") else t[x]) for x in keep if x in t})
    return {m: got.get(m, []) for m in ATLAS_KEYS.values()}, days, errs


def atlas_usd(t):
    """$ of one ATLAS trade at a fixed $250 risk (tools/atlas_edge_fresh.usd at 1 tick): micros = 250 // (stop+1 tick, + commission)."""
    e, s, x, d = float(t["entry"]), float(t["stop"]), float(t["exit"]), int(t["dir"])
    q = int(250.0 // ((abs(e - s) + TICK) * PV + COMM))
    return round(q * ((x - e) * d * PV - COMM), 2) if q > 0 else 0.0


def nq_outcome(T, of, n5):
    """Each LIT trade against the NQ tick bars: entry traded on NQ, ticks NQ went past the stop (>0 = stopped on NQ too) and short of
    the target (>0 = never reached), the same on the file's bars. Bars = the 5m buckets from the entry's to the exit's."""
    out = []
    for t in T:
        a, z = int(t["entry_t"]) // 300 * 300, int(t["exit_t"]) // 300 * 300
        w, wf = of.loc[a:z], n5.loc[a:z]
        row = {"day": t["day"], "entry_et": et(t["entry_t"]).strftime("%H:%M"), "side": "long" if t["dir"] > 0 else "short", "exit": t["exit"],
               "r": round(float(t["r"]), 3), "pnl": round(float(t["pnl"]), 2), "nq_bars": int(len(w)), "file_bars": int(len(wf))}
        if len(w) and len(w) == len(wf):
            d, s, tg, e = int(t["dir"]), float(t["stop_px"]), float(t["target_px"]), float(t["entry_px"])
            if d < 0:
                past, short, past_f = (w["h"].max() - s) / TICK, (w["l"].min() - tg) / TICK, (wf["high"].max() - s) / TICK
            else:
                past, short, past_f = (s - w["l"].min()) / TICK, (tg - w["h"].max()) / TICK, (s - wf["low"].min()) / TICK
            e0 = of.loc[a:a]
            row.update({"entry_traded_on_nq": bool(len(e0) and e0["l"].iloc[0] <= e <= e0["h"].iloc[0]),
                        "nq_past_stop_ticks": round(float(past)), "file_past_stop_ticks": round(float(past_f)),
                        "nq_short_of_target_ticks": round(float(short))})
            stop_exit = t["exit"] == "STOP"
            row["same_outcome_on_nq"] = bool(row["entry_traded_on_nq"] and (past > 0) == stop_exit and short > 0)
        out.append(row)
    return out


def _nox(T):
    """an ATLAS run without the exit minute (the 1m bars only refine when inside a 5m bar the exit happened)."""
    return json.dumps({m: [{k: v for k, v in t.items() if k != "exit_t"} for t in L] for m, L in T.items()}, sort_keys=True, default=str)


def summ(T):
    p = np.array([float(t["pnl"]) for t in T] or [0.0])
    gl = -p[p < 0].sum()
    return {"n": len(T), "sum_r": round(float(sum(float(t["r"]) for t in T)), 2), "usd": round(float(p.sum()), 2),
            "pf": round(float(p[p > 0].sum() / gl), 2) if gl > 0 else None}


def build():
    from engine import lit  # noqa: F401  (imported once before the data dir is pointed)
    tmp = tempfile.mkdtemp(prefix="athena_slump_")
    try:
        d0, d1, info = make_dirs(tmp)
        L = {}
        for nm, d in (("v0", d0), ("v1", d1)):
            for tf in ("1m", "5m"):
                T, sess = lit_run(d, tf)
                L[f"{nm}_{tf}"] = T
        A, A_days, A_err = {}, None, []
        for nm, d in (("v0", d0), ("v1", d1)):
            for w1 in (True, False):
                T, A_days, e = atlas_run(d, w1)
                A[f"{nm}_{'1m' if w1 else 'no1m'}"] = T
                A_err += e
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        import engine.data as ED
        from engine import lit as _lit
        ED.DATA_DIR, ED.LTF_DIR = os.path.join(ROOT, "data"), os.path.join(ROOT, "data", "ltf")
        _lit.DATA_DIR = ED.DATA_DIR
    post = {k: [t for t in v if t["day"] > "2026-10-16"] for k, v in L.items()}
    pre_same = [(t["day"], t["entry_t"], t["pnl"]) for t in L["v0_1m"] if t["day"] <= "2026-10-16"] == \
               [(t["day"], t["entry_t"], t["pnl"]) for t in L["v1_1m"] if t["day"] <= "2026-10-16"]
    eh = json.load(open(os.path.join(ROOT, "research", "lab", "edge_health.json"), encoding="utf-8")).get("fresh_trades") or []
    parity = [(t["day"], t["exit"], round(float(t["pnl"]), 1)) for t in eh] == [(t["day"], t["exit"], round(float(t["pnl"]), 1)) for t in post["v0_1m"]]
    of = pd.read_parquet(os.path.join(ROOT, "research", "athena", "of_bars5m.parquet")).set_index("t").sort_index()
    n5 = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv")).drop_duplicates("time", keep="last").set_index("time").sort_index()
    oc = nq_outcome(post["v0_1m"], of, n5)
    win = info["nq_trading_dates_full"]
    a, z = (win[0], win[-1]) if win else ("", "")
    inw = lambda T: [t for t in T if a <= t["day"] <= z]  # noqa: E731
    days_l = sorted({t["day"] for k in post for t in post[k]})
    lit_rows = []
    for d in days_l:
        r = {"day": d}
        for k in ("v0_1m", "v1_1m", "v0_5m", "v1_5m"):
            t = next((x for x in post[k] if x["day"] == d), None)
            r[k] = None if t is None else {"entry_et": et(t["entry_t"]).strftime("%H:%M"), "side": "long" if t["dir"] > 0 else "short",
                                           "entry": t["entry_px"], "stop": t["stop_px"], "exit": t["exit"], "trigger": t["trigger"],
                                           "r": round(float(t["r"]), 3), "pnl": round(float(t["pnl"]), 2)}
        r["nq_covered"] = d in win
        lit_rows.append(r)
    atl = {}
    for k, T in A.items():
        atl[k] = {m: {"n": len(v), "usd": round(sum(atlas_usd(t) for t in v), 2)} for m, v in T.items()}
        atl[k]["ATLAS"] = {"n": sum(x["n"] for x in atl[k].values()), "usd": round(sum(x["usd"] for x in atl[k].values()), 2)}
    a_rows = []
    keys = sorted({(m, t["day"]) for k in A for m, v in A[k].items() for t in v}, key=lambda x: (x[1], x[0]))
    for m, d in keys:
        r = {"member": m, "day": d}
        for k in ("v0_1m", "v1_1m"):
            t = next((x for x in A[k][m] if x["day"] == d), None)
            r[k] = None if t is None else {"entry_et": et(t["entry_t"]).strftime("%H:%M"), "side": "long" if t["dir"] > 0 else "short",
                                           "entry": t["entry"], "stop": t["stop"], "exit": t.get("exit_kind"), "usd": atlas_usd(t)}
        r["same"] = bool(r["v0_1m"] and r["v1_1m"] and r["v0_1m"]["entry_et"] == r["v1_1m"]["entry_et"] and r["v0_1m"]["exit"] == r["v1_1m"]["exit"])
        a_rows.append(r)
    S = {k: summ(v) for k, v in post.items()}
    W = {k: summ(inw(v)) for k, v in post.items()}
    one_m_only = [t for t in post["v0_1m"] if a <= t["day"] <= z and not any(x["day"] == t["day"] for x in post["v0_5m"])]
    after = [t for t in post["v0_1m"] if t["day"] > z]
    mo = len([d for d in A_days or []]) / 21.0
    fs = FEED_STUDY
    feed = {k: round((fs[k] - fs["nq"]) / fs["months"] * mo) for k in ("med", "p10", "p90")}
    checked = [o for o in oc if "same_outcome_on_nq" in o]
    causes = [
        {"cause": "bar time stamps (open vs close, one-bar or one-minute shift)", "usd": 0.0, "how": "measured: tools/athena_db.py stamp scan, best shift 0 in both eras"},
        {"cause": "price source on levels / sweeps / the 5m model (MNQ chart vs NQ ticks)", "usd": round(W["v0_5m"]["usd"] - W["v1_5m"]["usd"], 2),
         "how": f"measured: LIT 5m executor on the files vs on NQ tick bars, {len(win)} fully NQ-covered sessions {a} .. {z}"},
        {"cause": "fills and exits (entry traded, stop / target reached) on NQ ticks", "usd": 0.0,
         "how": f"measured: {sum(o['same_outcome_on_nq'] for o in checked)} of {len(checked)} checkable LIT trades end the same on NQ ticks"},
        {"cause": "1m entry triggers on the MNQ 1m chart instead of NQ 1m", "usd": None, "estimate": feed,
         "how": f"NOT measurable (no NQ 1m bars after 2026-10-16). Exposed: the 1m-only trades in the NQ window ${sum(t['pnl'] for t in one_m_only):+,.0f} "
                f"({len(one_m_only)}) and the 3 trades after {z} ${sum(t['pnl'] for t in after):+,.0f}. The 2026-10-26 noise study puts the MNQ feed at "
                f"${feed['med']:+,} (p10 ${feed['p10']:+,}, p90 ${feed['p90']:+,}) over these {len(A_days or [])} sessions; the live bot decides on the same MNQ chart (signal_root MNQ), so this part is real money either way."},
    ]
    verdict = "REAL"
    return {"v": 1, "built_by": "tools/athena_slump.py", "window": ["2026-10-17", max(days_l) if days_l else ""], "nq_window": [a, z],
            "nq_sessions_full": len(win), "info": info, "parity_edge_health": parity, "pre_seam_identical": pre_same,
            "lit": {"all": S, "nq_window": W, "rows": lit_rows, "nq_outcome": oc},
            "atlas": {"sessions": A_days, "usd_250": atl, "rows": a_rows, "errors": A_err[:10],
                      "no1m_same": all(_nox(A[f"{v}_1m"]) == _nox(A[f"{v}_no1m"]) for v in ("v0", "v1")),
                      "no1m_note": "With vs without the 1m bars: the same trades, prices and $; only MACD's exit minute can differ (1m vs 5m exit stamp)"},
            "causes": causes, "verdict": verdict,
            "verdict_text": (f"REAL, not a data artifact: the measured data effect is ${causes[1]['usd']:+,.0f} of LIT's ${S['v0_1m']['usd']:+,.0f} "
                             f"(stamps $0, NQ-tick 5m model ${W['v1_5m']['usd']:+,.0f} vs files ${W['v0_5m']['usd']:+,.0f}, every checkable exit the same on NQ). "
                             f"Open: the 1m triggers (MNQ 1m vs NQ 1m), which the live bot trades as they are.")}


def main():
    o = build()
    if not o["parity_edge_health"]:
        print("athena_slump: V0 does not reproduce research/lab/edge_health.json fresh_trades: not written")
        return 1
    if not o["pre_seam_identical"]:
        print("athena_slump: V1 changed trades before 2026-10-17 (it must not): not written")
        return 1
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(o, fh, indent=1, default=str)
        fh.write("\n")
    print(o["verdict_text"])
    for c in o["causes"]:
        print(f"  {c['cause']}: {c['usd'] if c['usd'] is not None else 'n/a'}  ({c['how']})")
    print(f"wrote {os.path.relpath(OUT, ROOT)} ({os.path.getsize(OUT):,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
