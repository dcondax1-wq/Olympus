"""PROMETHEUS nightly walk-forward (tools/prometheus_nightly.py, night-prometheus 2026-12-10). The forge's own suite is
tests/test_prometheus.py; this one covers the nightly baseline re-run and the ORACLE report.

  a. the numbers by hand: stats() on synthetic trades (PF, net $, max DD, trades/week, $/month, mean R, win %), periods
  b. compare() flags: the past changed (warn), new trades (info), forward PF crossing 1.0 (warn), first run (info)
  c. sessions_between / trading_day (18:00 ET start, weekdays only)
  d. the real run (repo bars, a temp cache and a temp report folder): LIT reproduces the stored run lit_live trade for trade
     when it is readable, every baseline has trades in every period, ATLAS replay parity >= 80%, the report files are written
     (<date>.json / .md / latest.json, < 200 KB), a second run is served from the cache and flags no "past changed",
     the live files (live_model*.json, second_model.json) are byte-identical after both runs, --print writes nothing

    python -X utf8 -m tests.test_prometheus_nightly          (~20 s: two LIT + ATLAS runs on the repo's bars)
    python -X utf8 -m tests.test_prometheus_nightly fast     (a-c only, no bars)
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import prometheus_nightly as PN  # noqa: E402

FAILS, OKS = [], []


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    (OKS if cond else FAILS).append(msg)


def T(day, usd, r):
    return {"day": day, "usd": usd, "r": r, "entry_t": 0}


def part_abc():
    print("-- a. stats by hand")
    tr = [T("2026-01-05", 300, 1.5), T("2026-01-06", -100, -1.0), T("2026-01-07", -200, -1.0), T("2026-01-08", 500, 2.5)]
    sess = [f"2026-01-{d:02d}" for d in (5, 6, 7, 8, 9, 12, 13, 14, 15, 16)]          # 10 sessions = 2 weeks
    s = PN.stats(tr, sess)
    check(s["trades"] == 4 and s["pf"] == round(800 / 300, 2) and s["net"] == 500, f"PF 2.67 and net $500 ({s['pf']}, {s['net']})")
    check(s["max_dd"] == -300 and s["tpw"] == 2.0 and s["per_month"] == round(500 / (10 / 21)), f"max DD -$300, 2 trades/week, $/month ({s})")
    check(s["mean_r"] == 0.5 and s["win_pct"] == 50.0, "mean R 0.5, win 50%")
    check(PN.stats([], sess)["trades"] == 0 and PN.stats([], sess)["pf"] is None, "no trades: PF None, no crash")
    check(PN.stats([T("2026-01-05", 100, 1)], sess)["pf"] == 99.0, "no loser: PF shown as 99 (capped), not infinity")
    pt = PN.period_table([T("2025-06-02", 100, 1), T("2026-02-02", -50, -1), T("2026-08-03", 70, 1), T("2026-11-02", 10, 0.1)],
                         ["2025-06-02", "2026-02-02", "2026-08-03", "2026-11-02"])
    check([pt[p]["trades"] for p in ("2021-25", "2026 H1", "2026 Jul-Oct", "forward")] == [1, 1, 1, 1] and pt["last 40 trades"]["trades"] == 4,
          "periods split at 2026-01-01 / 07-01 / 10-16 (registered end) + the last 40 trades")

    print("-- b. compare() flags")
    per = {p: {"trades": 10, "net": 1000, "pf": 1.5} for p in PN.CLOSED}
    prev = {"baselines": {"lit": {"n_trades": 50, "periods": {**per, "forward": {"pf": 1.2}}}}}
    cur = {"baselines": {"lit": {"n_trades": 52, "periods": {**per, "2026 H1": {"trades": 11, "net": 900, "pf": 1.4}, "forward": {"pf": 0.8}}}}}
    codes = [f["code"] for f in PN.compare(cur, prev)]
    check("past_changed" in codes and "new_trades" in codes and "forward_pf_crossed" in codes, f"past changed + new trades + forward PF crossing ({codes})")
    check([f["code"] for f in PN.compare(prev, prev)] == [], "same as yesterday: no flag")
    check(PN.compare(cur, None)[0]["code"] == "no_previous", "first run: one info line")
    lv = {f["code"]: f["level"] for f in PN.compare(cur, prev)}
    check(lv["past_changed"] == "warn" and lv["new_trades"] == "info", "levels: past changed = warn, new trades = info")

    print("-- c. sessions + trading day")
    check(PN.sessions_between("2026-12-03", "2026-12-10") == ["2026-12-04", "2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10"],
          "weekdays after Dec 3 to Dec 10")
    import datetime as dt
    at = lambda h: int(dt.datetime(2026, 12, 2, h, 0, tzinfo=PN.ET).timestamp())
    check(PN.trading_day(at(18)) == "2026-12-03" and PN.trading_day(at(17)) == "2026-12-02",
          "18:00 ET opens the next trading day (Dec 2 18:00 ET -> Dec 3; 17:00 ET -> Dec 2)")


def part_d():
    print("-- d. the real run (temp cache + temp report folder)")
    if not os.path.exists(os.path.join(ROOT, "data", "NQ_5m.csv")):
        check(True, "SKIP: no data/NQ_5m.csv in this checkout")
        return
    tmp = tempfile.mkdtemp(prefix="prom_nightly_")
    old_cache = PN.CACHE
    PN.CACHE = os.path.join(tmp, "cache")
    before = PN.file_hashes()
    try:
        t0 = time.time()
        rep = PN.build(use_cache=True, prev=None, today="2026-12-10", log=lambda *a: None)
        dt1 = time.time() - t0
        out = os.path.join(tmp, "oracle")
        paths = PN.write(rep, out)
        check(sorted(os.listdir(out)) == ["2026-12-10.json", "2026-12-10.md", "latest.json"], "writes <date>.json, <date>.md, latest.json")
        check(all(os.path.getsize(p) < 200_000 for p in paths), "each report file < 200 KB")
        check(set(rep["baselines"]) == {"lit", "ema", "macd", "sr"}, "the four registered baselines")
        check(all(rep["baselines"][k]["periods"][p]["trades"] > 0 for k in rep["baselines"] for p in ("2021-25", "2026 H1", "2026 Jul-Oct")),
              "every baseline has trades in 2021-25, 2026 H1 and Jul-Oct")
        lr = rep["checks"]["lit_reproduction"]
        if lr.get("checked"):
            check(lr["same"], f"LIT == stored run lit_live trade for trade to {lr.get('to')} ({lr.get('stored_trades')} trades)")
            h1 = rep["baselines"]["lit"]["periods"]["2026 H1"]
            check(h1["pf"] == 4.98 and h1["net"] == 33901, f"LIT 2026 H1 = the published PF 4.98 / +$33,901 ({h1['pf']}, {h1['net']})")
        else:
            check(True, "SKIP reproduction: research/runs/lit_live.json not readable here")
        par = rep["checks"]["atlas_parity"]
        check(all((p.get("share") or 0) >= 0.8 for p in par.values()), f"ATLAS live-code replay matches the stored research >= 80% ({par})")
        check(not [f for f in rep["flags"] if f["level"] == "bad"], "no 'bad' flag (live files untouched)")
        check(all(f["level"] in ("info", "warn", "bad") and f.get("text") for f in rep["flags"]), "flags have a level and plain text")
        md = open(os.path.join(out, "2026-12-10.md"), encoding="utf-8").read()
        check("Research only" in md and "| LIT / Zlarior" in md, "the markdown report has the disclaimer and the table")
        t0 = time.time()
        rep2 = PN.build(use_cache=True, prev=json.load(open(os.path.join(out, "latest.json"), encoding="utf-8")), today="2026-12-10", log=lambda *a: None)
        dt2 = time.time() - t0
        check(rep2["cached"] and dt2 < max(3.0, dt1 / 3), f"second run served from the cache ({dt1:.1f} s -> {dt2:.1f} s)")
        check(not [f for f in rep2["flags"] if f["code"] == "past_changed"], "same inputs: no 'past changed' flag vs yesterday")
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "prometheus_nightly.py"), "--print", "--out-dir",
                            os.path.join(tmp, "printed")], capture_output=True, text=True, timeout=300, env={**os.environ})
        check(r.returncode == 0 and "ORACLE nightly report" in r.stdout and not os.path.exists(os.path.join(tmp, "printed")),
              "--print prints the report and writes nothing")
        check(PN.file_hashes() == before and rep["live_files_unchanged"], "live_model*.json + second_model.json byte-identical after the runs")
    finally:
        PN.CACHE = old_cache
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    part_abc()
    if "fast" not in sys.argv[1:]:
        part_d()
    print(f"\n{'ALL OK' if not FAILS else str(len(FAILS)) + ' FAILED'}\n{len(OKS)}/{len(OKS) + len(FAILS)} passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
