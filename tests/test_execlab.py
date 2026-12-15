"""EXECUTION LAB (night-1215-execlab): tools/execlab.py measures the trades that WERE taken, signal -> fill -> exit.

  a. pct / dist: distributions (p50 / p90 / p95 / extremes), empty -> n 0
  b. Bars: back-adjusted 1m bars come back at the traded contract's real price (NQ_rolls gaps after the bar are removed)
  c. analyse_trade: a SELL filled lower and a BUY filled higher are worse (+ ticks); $ beyond the backtest = (ticks - 1) x $0.50
     x real micros; the feed's model entry wins over the 1m open; a same-minute stop's extreme past the stop is measured
  d. scenarios: backtest / observed / fast / fast_bad at the trade's real micros; fast never better than the backtest's 1 tick on
     a worse fill; stressed is the worst of all
  e. fills_timing on the PC's fill rows: signal->send, send->ack, ack->fill distributions, partials, rejections, stop slips
  f. load_feed: model entries ("at", a stop on the wrong side ignored), late first checks ("ab.h"), not-filled entries ("op")
  g. run() end to end on temp files + web_view: aggregate only (no per-trade rows, no prices), missing timestamps listed
    python -X utf8 -m tests.test_execlab
"""
from __future__ import annotations

import gzip
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools import execlab as X  # noqa: E402

RES: list = []
T0 = 1796803500                 # a 1m bar time (2026-12-09 03:05 ET)


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {info}"))


def make_bars(tmp, rows, rolls=()):
    p = os.path.join(tmp, "NQ_1m.csv")
    with open(p, "w") as fh:
        fh.write("time,open,high,low,close,volume\n")
        for t, o, h, lo, c in rows:
            fh.write(f"{t},{o},{h},{lo},{c},1\n")
    return X.Bars(path=p, rolls=list(rolls))


def part_a():
    check("a pct p50 of 1..5", X.pct([1, 2, 3, 4, 5], 50) == 3)
    check("a pct interpolates", abs(X.pct([0, 10], 90) - 9.0) < 1e-9)
    d = X.dist([1, 2, 3, 4, 100])
    check("a dist keeps the extreme", d["max"] == 100 and d["p50"] == 3 and d["n"] == 5, d)
    check("a dist empty", X.dist([]) == {"n": 0})
    check("a dist ignores None", X.dist([None, 2])["n"] == 1)


def part_b(tmp):
    B = make_bars(tmp, [(T0, 1100, 1110, 1090, 1105)], rolls=[{"switch_t": T0 + 100, "gap": 100.0}, {"switch_t": T0 - 100, "gap": 7.0}])
    check("b un-adjusts by later rolls only", B.get(T0) == (1000.0, 1010.0, 990.0, 1005.0), B.get(T0))
    B2 = make_bars(tmp, [(T0, 1100, 1110, 1090, 1105)])
    check("b no rolls = as stored", B2.get(T0)[0] == 1100.0)


def trade(**kw):
    t = {"t": T0, "xt": T0 + 600, "side": "SHORT", "q": 2, "e": 997.5, "s": 1020.0, "tg": 950.0, "k": "STOP", "ak": "z50k",
         "bot": "LIT", "day": "2026-12-09", "hm": "03:05", "x": 1020.0}
    t.update(kw)
    return t


def part_c(tmp):
    B = make_bars(tmp, [(T0, 1000, 1001, 990, 995), (T0 + 60, 995, 1030, 994, 1025)])
    r = X.analyse_trade(trade(), B, {}, 4.0)
    check("c short filled 10 ticks lower = +10", r["entry_slip_ticks"] == 10.0, r)
    check("c $ beyond backtest = 9 ticks x $0.50 x 2 micros", r["entry_slip_usd"] == 9.0, r)
    check("c intended from the 1m open", r["intended_src"] == "1m_open")
    check("c entry minute run (short: open - low) 40 ticks", r["entry_min_run_ticks"] == 40.0, r)
    check("c stop minute found, extreme past the stop 40 ticks", r["stop_min_extreme_ticks"] == 40.0 and r["stop_same_min_as_entry"] is False, r)
    rl = X.analyse_trade(trade(side="LONG", e=1001.0, s=980.0, tg=1050.0, k="TARGET"), B, {}, 4.0)
    check("c long filled 4 ticks higher = +4", rl["entry_slip_ticks"] == 4.0, rl)
    rb = X.analyse_trade(trade(e=1002.0), B, {}, 4.0)
    check("c a short filled HIGHER is better (- ticks)", rb["entry_slip_ticks"] == -8.0, rb)
    rm = X.analyse_trade(trade(), B, {("mffu50k_eval", T0): (-1, 999.0, 1020.0)}, 4.0)
    check("c the PC's model entry wins over the open", rm["intended_src"] == "feed_model" and rm["entry_slip_ticks"] == 6.0, rm)
    check("c no price in the row", not any(k in rm for k in ("e", "s", "tg", "x", "fill", "intended")), list(rm))
    rf = X.analyse_trade(trade(), B, {("mffu50k_eval", T0): (-1, 1500.0, 1520.0)}, 4.0)
    check("c a model price far from the minute is refused", rf["intended_src"] == "1m_open", rf)
    rn = X.analyse_trade(trade(t=T0 + 999), B, {}, 4.0)
    check("c no bar, no model -> no slip claimed", "entry_slip_ticks" not in rn)
    return B


def part_d(B):
    r = X.analyse_trade(trade(), B, {}, 4.0)
    sc = r["scen"]
    # backtest: entry 1000 - 0.25 = 999.75 short, stop 1020 -> -20.25 pts x $2 x 2 - $3.80
    check("d backtest $ at real micros", sc["backtest"] == round(-20.25 * 4 - 3.8, 2), sc)
    check("d observed = backtest - $9 of slip", abs(sc["observed"] - (sc["backtest"] - 9.0)) < 1e-6, sc)
    check("d fast between backtest and observed on a worse fill", sc["observed"] < sc["fast"] < sc["backtest"], sc)
    check("d fast_bad keeps 80% of the slip", abs((sc["backtest"] - sc["fast_bad"]) - 0.8 * 9.0) < 1e-6, sc)
    rows = [r]
    X.stress(rows, {"LIT": 12.0})
    check("d stressed worst of all", sc["stressed"] < min(sc["observed"], sc["fast"], sc["backtest"]), sc)
    check("d stressed stop >= 4 ticks", rows[0]["stress_stop_ticks"] >= 4.0)


def part_e():
    F = [{"leg": "entry", "signal_t": 100, "send_t": 102.5, "ack_t": 102.7, "fill_t": 103.1, "slip_ticks": 3, "qty": 2, "filled": 2},
         {"leg": "entry", "signal_t": 200, "send_t": 204.0, "ack_t": 204.1, "fill_t": 204.4, "slip_ticks": 12, "qty": 3, "filled": 1},
         {"leg": "entry", "signal_t": 300, "send_t": 301.0, "qty": 1, "filled": 0, "state": "REJECTED"},
         {"leg": "stop", "fill_px": 99.0, "slip_ticks": 6},
         {"leg": "target", "fill_px": 99.0, "slip_ticks": 0}]
    t = X.fills_timing(F)
    check("e entries counted", t["entries"] == 3, t)
    check("e signal->send dist", t["signal_to_send_s"]["n"] == 3 and t["signal_to_send_s"]["max"] == 4.0, t["signal_to_send_s"])
    check("e send->ack", t["send_to_ack_s"]["n"] == 2 and t["send_to_ack_s"]["p50"] == 0.15, t["send_to_ack_s"])
    check("e ack->fill", t["ack_to_fill_s"]["max"] == 0.4, t["ack_to_fill_s"])
    check("e partial 1, rejection 1", t["partials"] == 1 and t["rejections"] == 1, t)
    check("e stop slip measured", t["stop_slip_ticks"]["n"] == 1 and t["stop_slip_ticks"]["max"] == 6, t["stop_slip_ticks"])
    check("e empty -> zeros", X.fills_timing([])["entries"] == 0)


def write_feed(tmp):
    d = os.path.join(tmp, "feed")
    os.makedirs(d, exist_ok=True)
    posts = [{"kind": "le-live", "msg": {"ab": {"h": [[T0 - 600, "", "late: this 5m open was first checked 99 s after it (max 45 s)"]]}}},
             {"kind": "le-live-ext", "msg": {"x": {"at": {"a": [{"id": "mffu50k_eval", "tr": [[T0, T0 + 600, -1, 2, 999.0, 1020.0, 950.0, "STOP", -1, -1]]},
                                                               {"id": "atlas", "tr": [[T0, T0 + 600, -1, 1, 1300.0, 1020.0, 950.0, "STOP", -1, -1]]}]},
                                                   "op": {"rapid3": [T0, "entry not filled within 5s: cancel sent"]},
                                                   "fq": {"ex": {"la": 3.5}}}}}]
    with gzip.open(os.path.join(d, "2026-12-09.jsonl.gz"), "wt") as fh:
        for p in posts:
            fh.write(json.dumps(p) + "\n")
    return d


def part_f(tmp):
    d = write_feed(tmp)
    F = X.load_feed([d])
    check("f posts read", F["posts"] == 2, F["posts"])
    check("f model entry kept", F["model"].get(("mffu50k_eval", T0)) == (-1, 999.0, 1020.0), F["model"])
    check("f stop on the wrong side ignored", ("atlas", T0) not in F["model"])
    check("f late first check 99 s", list(F["late_s"].values()) == [99], F["late_s"])
    check("f not-filled entry listed", F["op"] and F["op"][0]["lane"] == "rapid3", F["op"])
    check("f missing folder -> empty", X.load_feed([os.path.join(tmp, "nope")])["posts"] == 0)


def part_g(tmp, B):
    tj = os.path.join(tmp, "trades.json")
    json.dump({"trades": [dict(trade(), src="live"), dict(trade(ak="atlas25f", bot="ATLAS", q=1, e=996.0), src="live"),
                          dict(trade(), src="backtest")]}, open(tj, "w"))
    res = X.run(feed_dirs=[os.path.join(tmp, "feed")], trades_path=tj, bars=B, pc_days=os.path.join(tmp, "no_pc_days"))
    check("g live only (backtest row left out)", res["sources"]["live_trades"] == 2, res["sources"])
    check("g latency from the PC audit", res["units"]["latency_used_s"] == 3.5, res["units"])
    check("g LIT + ATLAS split", res["LIT"]["trades"] == 1 and res["ATLAS"]["trades"] == 1)
    check("g micro-weighted dist", res["all"]["entry_slip_ticks_per_micro"]["n"] == 3, res["all"]["entry_slip_ticks_per_micro"])
    check("g worse + better = total", abs(res["all"]["worse_fills_usd"] + res["all"]["better_fills_usd"] - res["all"]["beyond_backtest_usd_total"]) < 1e-6)
    check("g all 5 scenarios", set(res["all"]["scenarios_usd"]) == {"backtest", "observed", "fast", "fast_bad", "stressed"})
    mt = {m["field"] for m in res["missing_timestamps"]}
    check("g missing timestamps named", {"send_t", "ack_t", "fill_t", "exit_fill_px", "decision_t"} <= mt, mt)
    check("g no private fields in trade rows", all(not (set(r) & {"e", "s", "tg", "x", "a4", "an"}) for r in res["trades"]))
    w = X.web_view(res)
    check("g web view has no per-trade rows", "trades" not in w and "not_filled" not in w)
    s = json.dumps(w)
    check("g web view carries no price", "997.5" not in s and "1020" not in s)
    out = os.path.join(tmp, "out.json")
    check("g main writes", X.main(["--out", out, "--trades", tj, "--feed", os.path.join(tmp, "feed")]) == 0 and os.path.exists(out))


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="execlab_")
    try:
        part_a()
        part_b(tmp)
        B = part_c(tmp)
        part_d(B)
        part_e()
        part_f(tmp)
        part_g(tmp, B)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
