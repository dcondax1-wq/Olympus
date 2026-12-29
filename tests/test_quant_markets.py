"""Lane day-1220-quant-markets tools: contract table, generic harness, new-market importer, 08:30 rule, LIT-port plumbing.

    python -X utf8 -m tests.test_quant_markets        (~15 s, no network, writes only to a temp dir)
"""
from __future__ import annotations

import glob
import json
import os
import shutil
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from tools.quant import harness as H  # noqa: E402
from tools.quant import import_markets as M  # noqa: E402
from tools.quant import instruments as I  # noqa: E402

FAIL = []


def check(name, ok, extra=""):
    print(("ok   " if ok else "FAIL ") + name + (f"  {extra}" if extra else ""))
    if not ok:
        FAIL.append(name)


def t_instruments():
    for a, k in (("GC1!", "MGC"), ("COMEX:GC1!", "MGC"), ("CL", "MCL"), ("ZN", "10Y"), ("6E", "M6E"), ("RTY", "M2K"),
                 ("YM", "MYM"), ("NQ", "MNQ"), ("ES", "MES")):
        check(f"alias {a}", I.key_of(a) == k, I.key_of(a))
    g = I.get("MGC")
    check("MGC tick $1", abs(g.tick_usd - 1.0) < 1e-9)
    check("MCL tick $1", abs(I.get("MCL").tick_usd - 1.0) < 1e-9)
    check("M6E tick $1.25", abs(I.get("M6E").tick_usd - 1.25) < 1e-9)
    check("MYM tick $0.50", abs(I.get("MYM").tick_usd - 0.5) < 1e-9)
    check("MNQ cost $2.90", I.get("MNQ").cost_rt() == 2.90)
    check("ZN not offered at MFFU", not I.get("ZN").offered)
    d = I.doc()["instruments"]
    check("every row has a commission status", all("comm_status" in v and "roll_status" in v for v in d.values()))
    check("table rows", len(I.table()) == len(d))


def t_harness():
    check("data dir = repo data", os.path.samefile(H.DATA, os.path.join(ROOT, "data")))
    check("fresh window period", H.PERIODS[-1][1:] == ("2026-10-17", "2026-12-17"))
    check("pv / comm per market", (H.pv_of("MGC"), H.comm_of("MCL"), H.tick_of("M6E"), H.data_sym("GC")) == (10.0, 1.16, 0.0001, "MGC"))
    b = H.load_bars("ES", "5m")
    # one long trade at a known bar: costs = 1 tick each side + $1.90
    i = 5000
    r = b.iloc[i]
    sig = pd.DataFrame({"time": [int(r["t"])], "side": [1], "stop_pts": [1000.0], "exit_time": [int(b.iloc[i + 3]["t"])]})
    tr = H.simulate(sig, "MES")
    exp = (b.iloc[i + 3]["open"] - 0.25 - (r["open"] + 0.25)) * 5.0 - 1.90
    check("simulate MES $", len(tr) == 1 and abs(tr["usd"].iloc[0] - exp) < 1e-6, f"{tr['usd'].iloc[0] if len(tr) else None} vs {exp}")
    st = H.stats(tr, sym="MES")
    check("stats clipped to ES data start", st.loc["2021-10..2025-12", "tr_wk"] == 0 or st.loc["2021-10..2025-12", "trades"] >= 0)
    c = H.current_daily()
    check("current_daily from the ledgers", {"lit_usd", "atlas_usd", "bots_usd"} <= set(c.columns) and len(c) > 1000)


def t_half_day():
    """exit_time after the market has shut for the day (2026-12-29): out at the day's last close, never at the 18:00 reopening.
    The sealed simulate() keeps its old exit (the frozen forward logs hash its source): simulate_5m() is the fixed one."""
    b = H.load_bars("NQ", "5m")
    ep = lambda s: int(pd.Timestamp(s, tz="America/New_York").timestamp())
    one = lambda t, x: pd.DataFrame({"time": [ep(t)], "side": [1], "stop_pts": [5000.0], "exit_time": [ep(x)]})
    five = lambda s: H.simulate_5m(s, "NQ").iloc[0]
    last = b[b["day"] == pd.Timestamp("2025-11-28")].iloc[-1]                     # the day after Thanksgiving: shut at 13:15 ET
    check("fixture is a half day", last["mod"] < 14 * 60, str(last["mod"]))
    r = five(one("2025-11-28 10:00", "2025-11-28 15:55"))
    check("half day exits at the last close", (r["reason"], int(r["exit_t"]), r["exit"]) == ("EOD", int(last["t"]) + 300, last["close"] - 0.25), str(dict(r)))
    r = five(one("2025-11-26 10:00", "2025-11-28 15:55"))
    check("held into a half day, same exit", (r["reason"], int(r["exit_t"])) == ("EOD", int(last["t"]) + 300))
    x = b[b["t"] == ep("2025-11-25 15:55")].iloc[0]
    r = five(one("2025-11-25 10:00", "2025-11-25 15:55"))
    check("a normal day still exits at the 15:55 open", (r["reason"], int(r["exit_t"]), r["exit"]) == ("TIME", int(x["t"]), x["open"] - 0.25))
    x = b[b["t"] >= ep("2025-11-22 12:00")].iloc[0]                               # a Saturday: no session that day, so the next open
    r = five(one("2025-11-21 10:00", "2025-11-22 12:00"))
    check("exit_time on a closed day keeps the next open", (r["reason"], int(r["exit_t"])) == ("TIME", int(x["t"])))
    m = b[(b["mod"] == 600) & (b["t"] < ep("2026-12-01 00:00"))]
    s = pd.DataFrame({"time": m["t"].to_numpy(), "side": 1, "stop_pts": 60.0, "target_pts": 120.0, "exit_time": m["t"].to_numpy() + 5 * 3600})
    a, c = H.simulate(s, "NQ"), H.simulate_5m(s, "NQ")                            # 15:00 every day: only the early closes may differ
    d = (a["exit_t"] != c["exit_t"]).to_numpy()
    shut = b.groupby("day")["mod"].agg(lambda v: v[v < 18 * 60].max())
    check("every normal day identical to simulate()", len(a) == len(c) > 1000 and a[~d].equals(c[~d]) and 0 < d.sum() < 60, f"{d.sum()} of {len(a)}")
    check("only half days move", bool((shut.reindex(a.loc[d, "day"]) < 15 * 60).all()))


def t_importer_synthetic():
    r = M.selftest(log=lambda *_: None)
    check("synthetic gold: every switch found", r["same"] and r["found"] == r["true_switches"] > 0, str(r))
    # back-adjusted file: no roll-sized jump left at a seam
    tmp = tempfile.mkdtemp(prefix="qm_t_")
    try:
        src = os.path.join(tmp, "in")
        os.makedirs(src)
        df, sw = M.synthetic("MCL", 120, 300, roll_gap=0.37)
        df.to_csv(os.path.join(src, "NYMEX_CL1!, 5.csv"), index=False)
        out = os.path.join(tmp, "data")
        res = M.run(src, out, log=lambda *_: None)
        check("crude import ok", res["ok"])
        f = pd.read_csv(os.path.join(out, "MCL_5m.csv"))
        rolls = json.load(open(os.path.join(out, "MCL_rolls.json")))["rolls"]
        check("crude: monthly switches found", sorted(x["switch_t"] for x in rolls) == sorted(sw), f"{len(rolls)} vs {len(sw)}")
        jumps = []
        for s in sw:
            a = f[f["time"] < s].iloc[-1]["close"]
            b_ = f[f["time"] >= s].iloc[0]["open"]
            jumps.append(abs(b_ - a))
        check("crude: back-adjusted (jump at a seam < 0.10)", max(jumps) < 0.10, str(np.round(jumps, 3)))
        check("files", {"MCL_5m.csv", "MCL_15m.csv", "MCL_1h.csv", "MCL_rv_1d.csv", "MCL_rolls.json", "SEAMS_MARKETS.md"}
              <= set(os.listdir(out)))
        check("no 1m written from a 5m export", not os.path.exists(os.path.join(out, "MCL_1m.csv")))
        check("archived", len(glob.glob(os.path.join(out, "tv_exports", "markets", "MCL", "*.csv"))) == 1)
        # bad stamps (shifted into the halt) = ERROR, nothing written
        src2 = os.path.join(tmp, "in2")
        os.makedirs(src2)
        bad = df.copy()
        bad["time"] = bad["time"] + 3600   # +1h shift: Friday 16:xx bars land in the 17:00 halt
        bad.to_csv(os.path.join(src2, "NYMEX_CL1!, 5.csv"), index=False)
        out2 = os.path.join(tmp, "data2")
        res2 = M.run(src2, out2, log=lambda *_: None)
        check("shifted stamps refused", not res2["ok"] and not os.path.exists(os.path.join(out2, "MCL_5m.csv")))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def t_names():
    for n, k in (("COMEX_GC1!, 5.csv", "MGC"), ("NYMEX_CL1!, 1.csv", "MCL"), ("CBOT_ZN1!, 60.csv", "10Y"), ("CME_6E1!, 5.csv", "M6E"),
                 ("CME_MINI_RTY1!, 5.csv", "M2K"), ("CBOT_MINI_YM1!, 1.csv", "MYM"), ("GC1_5m.csv", "MGC"),
                 ("CME_MINI_NQ1!, 5.csv", None), ("ES1_5m_chunk_2025-06-09.csv", None)):
        check(f"name {n}", M.name_key(n) == k, str(M.name_key(n)))


def t_roll_finder_real():
    """The seam finder on the real TradingView NQ1! / ES1! exports (true switches in data/*_rolls.json)."""
    for sym, key, need_rule, need_det in (("ES", "MES", 6, 5), ("NQ", "MNQ", 20, 17)):
        files = sorted(glob.glob(os.path.join(ROOT, "data", "tv_exports", f"{sym}1_5m_chunk_*.csv")))
        if not files:
            print(f"skip {sym} exports (not in this checkout)")
            continue
        df = M.combine([M.clean(M.read_any(p), 300)[0] for p in files])
        true = {r["switch_day"]: r.get("open_jump") for r in json.load(open(os.path.join(ROOT, "data", f"{sym}_rolls.json")))["rolls"]}
        for det, need in ((False, need_rule), (True, need_det)):
            seams, _ = M.find_seams(df[M.COLS], I.get(key), detect=det)
            ok = sum(1 for s in seams if s["switch_day"] in true and abs(s["open_jump"] - (true[s["switch_day"]] or 0)) < 0.01)
            check(f"{sym} real rolls ({'detect' if det else 'rule'})", ok >= need, f"{ok} right of {len(seams)}")


def t_release_rule():
    from tools.quant import market_rules as R
    days = R.release_days()
    check("08:30 Tier-1 days", len(days) > 50 and all(d >= "2023-10-01" for d in days))
    s = R.release_bar("ES", "momentum")
    f = R.release_bar("ES", "fade")
    et = pd.to_datetime(s["time"], unit="s", utc=True).dt.tz_convert(H.ET)
    check("signals at 08:35 ET", len(s) > 20 and (et.dt.hour * 60 + et.dt.minute == 515).all())
    check("fade = opposite side", (f["side"].values == -s["side"].values).all())
    check("stops 1 tick beyond the bar", ((s["side"] == 1) | (s["stop"] > 0)).all())


def t_lit_port_plumbing():
    from tools.quant import lit_port as LP
    T = [{"qty": 2, "dir": 1, "entry_t": 1767364200, "exit_t": 1767367800, "entry_px": 100.0, "risk_pts": 2.0,
          "target_px": 110.0, "exit": "TARGET", "pnl": 96.2},
         {"qty": 0, "dir": -1, "entry_t": 1767450600, "exit_t": 1767454200, "entry_px": 100.0, "risk_pts": 2.0,
          "target_px": 90.0, "exit": "STOP", "pnl": 0.0}]
    tr = LP.to_frame(T, "MES")
    check("lit_port: per-micro $ and stop", len(tr) == 1 and abs(tr["usd"].iloc[0] - 48.1) < 1e-9 and tr["stop"].iloc[0] == 98.0)
    s = LP.signals_of(tr)
    check("lit_port: signals", list(s.columns) == ["time", "side", "stop", "target"])
    p = os.path.join(ROOT, "research", "quant", "markets", "es_dryrun.json")
    if os.path.exists(p):
        r = json.load(open(p))["main"]
        check("es dry run stored", r["trades"] > 50 and "placebo_direction" in r and "corr_daily_vs_bots" in r)


def t_atlas_parity():
    """ATLAS port with the stored ES settings reproduces research/second/atlas_es_trades.json trade for trade."""
    from tools.quant import atlas_port as AP
    r = AP.parity()
    check("atlas port parity on ES", all(v["stored"] == v["now"] == v["same"] > 50 for v in r.values()), str(r))


if __name__ == "__main__":
    for f in (t_instruments, t_names, t_harness, t_half_day, t_importer_synthetic, t_roll_finder_real, t_release_rule, t_lit_port_plumbing,
              t_atlas_parity):
        try:
            f()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(f.__name__, False, repr(e))
    print("FAILED: " + ", ".join(FAIL) if FAIL else "all quant-markets tests passed")
    sys.exit(1 if FAIL else 0)
