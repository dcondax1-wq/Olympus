"""Foundry forward log (day-1221-f-forward): research/foundry/forward/run.py.

    python -X utf8 -m tests.test_foundry_forward          (~30 s: synthetic fixture bars, no real data needed)

1. The frozen rule hashes match the lane code as committed; an edited rule (lane source or constant) raises FrozenRuleError,
   and main() then exits 2 and writes status BROKEN.
2. On seeded fixture bars (QUANT_DATA sandbox): only trades on/after the start day count, a later start is exactly the
   earlier start's trades from that day on, and two runs give identical output (deterministic).
3. The decision rule: RUNNING / early reject / CARD / REJECTED / deadline.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.path.join(ROOT, "research", "foundry", "forward", "run.py")
FAILS, OKS = [], []


def ok(cond, what):
    print(("  ok   " if cond else "  FAIL ") + what)
    (OKS if cond else FAILS).append(what)


def load_run():
    spec = importlib.util.spec_from_file_location("fwd_run_under_test", RUN)
    m = importlib.util.module_from_spec(spec)
    sys.modules["fwd_run_under_test"] = m
    spec.loader.exec_module(m)
    return m


# ------------------------------------------------------------------------------------------------ fixture bars
def fixture_bars(d, n_days=110, seed=11):
    """Seeded random-walk NQ 5m bars, 18:00 ET -> 16:55 ET each weekday trading day (like the CME session)."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2026-09-01", periods=n_days)
    rows, px = [], 20000.0
    for day in days:
        start = (pd.Timestamp(day) - pd.Timedelta(days=1)).tz_localize("America/New_York") + pd.Timedelta(hours=18)
        drift = rng.normal(0, 0.6)
        for k in range(23 * 12):
            t = start + pd.Timedelta(minutes=5 * k)
            vol = 6.0 if 570 <= t.hour * 60 + t.minute < 960 else 2.5
            o = px
            c = round((o + drift + rng.normal(0, vol)) * 4) / 4
            h = max(o, c) + round(abs(rng.normal(0, vol / 2)) * 4) / 4
            l_ = min(o, c) - round(abs(rng.normal(0, vol / 2)) * 4) / 4
            rows.append((int(t.timestamp()), o, h, l_, c, int(rng.integers(100, 5000))))
            px = c
    pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "volume"]).to_csv(os.path.join(d, "NQ_5m.csv"), index=False)
    return days


def run_fixture(data, out, start):
    env = dict(os.environ, QUANT_DATA=data, FOUNDRY_FWD_START=start, FOUNDRY_FWD_OUT=out, FOUNDRY_FWD_NPLAC="40")
    p = subprocess.run([sys.executable, "-X", "utf8", RUN], cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
    doc = json.load(open(os.path.join(out, "forward.json"))) if os.path.exists(os.path.join(out, "forward.json")) else {}
    return p, doc


def main() -> int:
    R = load_run()
    print("1. frozen rules")
    L = R.lanes()
    try:
        h = R.verify(L)
        ok(all(h[s] == R.FROZEN[s]["rule_sha256"] for s in R.FROZEN), "the committed lane code matches every frozen hash")
    except R.FrozenRuleError as e:
        ok(False, f"committed lane code matches the frozen hashes ({e})")
    ok(all(len(f["prereg"]) >= 7 for f in R.FROZEN.values()), "every strategy cites its PREREG commit")
    tmp = tempfile.mkdtemp(prefix="fwdtest_")
    try:
        src = open(os.path.join(ROOT, "research", "foundry", "trend", "run_trend.py"), encoding="utf-8").read()
        edited = src.replace("if (x[\"o\"] - x[\"fl\"]) <= k * R and", "if (x[\"o\"] - x[\"fl\"]) <= k * R * 1.01 and", 1)
        ok(edited != src, "fixture edit applied to a copy of the N4 rule")
        p_ed = os.path.join(tmp, "trend_edit", "run_trend.py")
        os.makedirs(os.path.dirname(p_ed))
        open(p_ed, "w", encoding="utf-8").write(edited)
        try:
            R.verify(R.lanes({"trend": p_ed}))
            ok(False, "an edited rule source fails the log")
        except R.FrozenRuleError as e:
            ok("N4" in str(e) and "AMD" not in str(e), "an edited rule source fails the log, naming only that strategy")
        asrc = open(os.path.join(ROOT, "research", "foundry", "auction", "run.py"), encoding="utf-8").read()
        p_a = os.path.join(tmp, "auction_edit", "run.py")
        os.makedirs(os.path.dirname(p_a))
        open(p_a, "w", encoding="utf-8").write(asrc.replace("RISK_USD, QMAX = 250.0, 40", "RISK_USD, QMAX = 250.0, 50", 1))
        try:
            R.verify(R.lanes({"auction": p_a}))
            ok(False, "an edited constant fails the log")
        except R.FrozenRuleError as e:
            ok("OD" in str(e), "an edited constant (auction QMAX) fails the log")
        orig = R.lanes
        R.lanes = lambda paths=None: orig({"trend": p_ed})
        R.OUT = os.path.join(tmp, "broken_out")
        rc = R.main([])
        R.lanes = orig
        b = json.load(open(os.path.join(R.OUT, "forward.json")))
        ok(rc == 2 and b["status"].startswith("BROKEN"), "main() exits 2 and writes status BROKEN on an edited rule")
        ok("STOPPED" in open(os.path.join(R.OUT, "FORWARD.md")).read(), "FORWARD.md says the log stopped")

        print("3. decision rule")
        ok(R.decide(10, 500, 1.3, 0.05, "2027-03-01")[0] == "RUNNING", "under 40 trades before the deadline = RUNNING")
        ok(R.decide(22, -2100, 0.6, 0.9, "2027-03-01")[0] == "REJECTED", "20+ trades and net <= -$2,000 = early reject")
        ok(R.decide(40, 1500, 1.3, 0.05, "2027-06-01")[0] == "CARD", "40 trades, net > 0, PF 1.3, p 0.05 = yes/no card")
        ok(R.decide(40, 1500, 1.10, 0.05, "2027-06-01")[0] == "REJECTED", "PF under 1.15 = rejected")
        ok(R.decide(40, 1500, 1.3, 0.20, "2027-06-01")[0] == "REJECTED", "placebo p >= 0.10 = rejected")
        ok(R.decide(25, 900, 1.5, 0.01, "2028-01-02")[0] == "REJECTED", "deadline with < 30 trades = rejected")
        ok(R.decide(33, 900, 1.5, 0.01, "2028-01-02")[0] == "CARD", "deadline with >= 30 trades = judged on what exists")

        print("2. fixture bars")
        data = os.path.join(tmp, "data")
        os.makedirs(data)
        days = fixture_bars(data)
        mid = str(days[70].date())
        p1, d1 = run_fixture(data, os.path.join(tmp, "o1"), str(days[0].date()))
        ok(p1.returncode == 0, "run.py runs on fixture bars" + ("" if p1.returncode == 0 else ": " + p1.stderr[-600:]))
        p2, d2 = run_fixture(data, os.path.join(tmp, "o2"), mid)
        p3, d3 = run_fixture(data, os.path.join(tmp, "o3"), mid)
        if d1 and d2 and d3:
            n_all = sum(s["forward_trades"] for s in d1["strategies"])
            ok(n_all > 0, f"the fixture produces trades ({n_all} from the first day)")
            late = [t["day"] for s in d2["strategies"] for t in s["trades"]]
            ok(all(x >= mid for x in late), f"only trades on/after the start day count ({len(late)} from {mid})")
            for s1, s2 in zip(d1["strategies"], d2["strategies"]):
                want = [t for t in s1["trades"] if t["day"] >= mid]
                ok(want == s2["trades"], f"{s1['id']}: a later start = exactly the earlier run's trades from that day "
                                         f"({len(s2['trades'])})")
            strip = lambda d: json.dumps({k: v for k, v in d.items() if k != "asof"}, sort_keys=True)
            ok(strip(d2) == strip(d3), "two runs on the same bars give identical output (deterministic)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\ntest_foundry_forward: {len(OKS)}/{len(OKS) + len(FAILS)} passed" + (f", {len(FAILS)} failed" if FAILS else ""))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
