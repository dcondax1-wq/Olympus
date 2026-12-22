"""Foundry wave 2 forward log (night-1222-s-trend): research/foundry/forward2/run.py (C8s Turtle 1h session form + WVBD).

    python -X utf8 -m tests.test_foundry_forward2          (~20 s: synthetic fixture bars, no real data needed)

1. The frozen rule hashes match the lane code as committed; an edited rule (lane source or constant) raises FrozenRuleError
   naming only that strategy, and main() then exits 2 and writes status BROKEN.
2. The decision rule: RUNNING / early reject / CARD / REJECTED / deadline (same as the wave-1 forward log).
3. On seeded fixture bars (QUANT_DATA sandbox, 5m + 1h): only trades on/after the start day count, a later start is exactly
   the earlier start's trades from that day on, and two runs give identical output (deterministic).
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
RUN = os.path.join(ROOT, "research", "foundry", "forward2", "run.py")
FAILS, OKS = [], []


def ok(cond, what):
    print(("  ok   " if cond else "  FAIL ") + what)
    (OKS if cond else FAILS).append(what)


def load_run():
    spec = importlib.util.spec_from_file_location("fwd2_run_under_test", RUN)
    m = importlib.util.module_from_spec(spec)
    sys.modules["fwd2_run_under_test"] = m
    spec.loader.exec_module(m)
    return m


# ------------------------------------------------------------------------------------------------ fixture bars
def fixture_bars(d, n_days=110, seed=11):
    """Seeded random-walk NQ 5m bars, 18:00 ET -> 16:55 ET each weekday trading day, and the 1h bars built from them."""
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
    b5 = pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "volume"])
    b5.to_csv(os.path.join(d, "NQ_5m.csv"), index=False)
    g = b5.groupby(b5["time"] // 3600 * 3600)
    b1 = pd.DataFrame({"time": g["time"].first() // 3600 * 3600, "open": g["open"].first(), "high": g["high"].max(),
                       "low": g["low"].min(), "close": g["close"].last(), "volume": g["volume"].sum()})
    b1.to_csv(os.path.join(d, "NQ_1h.csv"), index=False)
    return days


def run_fixture(data, out, start):
    env = dict(os.environ, QUANT_DATA=data, FOUNDRY_FWD_START=start, FOUNDRY_FWD_OUT=out, FOUNDRY_FWD_NPLAC="40")
    p = subprocess.run([sys.executable, "-X", "utf8", RUN], cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
    f = os.path.join(out, "forward.json")
    return p, (json.load(open(f)) if os.path.exists(f) else {})


def edited_copy(tmp, rel, old, new, tag):
    src = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    ed = src.replace(old, new, 1)
    p = os.path.join(tmp, tag, os.path.basename(rel))
    os.makedirs(os.path.dirname(p))
    open(p, "w", encoding="utf-8").write(ed)
    return p, ed != src


def main() -> int:
    R = load_run()
    print("1. frozen rules")
    L = R.lanes()
    try:
        h = R.verify(L)
        ok(all(h[s] == R.FROZEN[s]["rule_sha256"] for s in R.FROZEN), "the committed lane code matches every frozen hash")
    except R.FrozenRuleError as e:
        ok(False, f"committed lane code matches the frozen hashes ({e})")
    ok(set(R.FROZEN) == {"C8s", "WVBD"}, "exactly the two wave-2 rules are logged")
    ok(all(len(f["prereg"]) >= 7 for f in R.FROZEN.values()), "every strategy cites its PREREG commit")
    ok(R.DECISION["card_at"] == 40 and R.DECISION["pf_min"] == 1.15 and R.DECISION["placebo_p_max"] == 0.10,
       "the decision block is the wave-1 forward rule (40 trades, PF 1.15, placebo p < 0.10)")
    tmp = tempfile.mkdtemp(prefix="fwd2test_")
    try:
        p_t, changed = edited_copy(tmp, "research/foundry/s-trend/run_strend.py", "risk = 2 * N[k]", "risk = 2.1 * N[k]", "trend_edit")
        ok(changed, "fixture edit applied to a copy of the C8s rule (2N stop -> 2.1N)")
        try:
            R.verify(R.lanes({"trend": p_t}))
            ok(False, "an edited rule source fails the log")
        except R.FrozenRuleError as e:
            ok("C8s" in str(e) and "WVBD" not in str(e), "an edited rule source fails the log, naming only that strategy")
        p_v, changed = edited_copy(tmp, "research/foundry/s-volbreak/run.py", "RISK = 250.0", "RISK = 300.0", "vol_edit")
        ok(changed, "fixture edit applied to a copy of the WVBD constants")
        try:
            R.verify(R.lanes({"volbreak": p_v}))
            ok(False, "an edited constant fails the log")
        except R.FrozenRuleError as e:
            ok("WVBD" in str(e) and "C8s" not in str(e), "an edited constant (s-volbreak RISK) fails the log, naming WVBD only")
        orig = R.lanes
        R.lanes = lambda paths=None: orig({"trend": p_t})
        R.OUT = os.path.join(tmp, "broken_out")
        rc = R.main([])
        R.lanes = orig
        b = json.load(open(os.path.join(R.OUT, "forward.json")))
        ok(rc == 2 and b["status"].startswith("BROKEN"), "main() exits 2 and writes status BROKEN on an edited rule")
        ok("STOPPED" in open(os.path.join(R.OUT, "FORWARD.md")).read(), "FORWARD.md says the log stopped")

        print("2. decision rule")
        ok(R.decide(10, 500, 1.3, 0.05, "2027-03-01")[0] == "RUNNING", "under 40 trades before the deadline = RUNNING")
        ok(R.decide(22, -2100, 0.6, 0.9, "2027-03-01")[0] == "REJECTED", "20+ trades and net <= -$2,000 = early reject")
        ok(R.decide(40, 1500, 1.3, 0.05, "2027-06-01")[0] == "CARD", "40 trades, net > 0, PF 1.3, p 0.05 = yes/no card")
        ok(R.decide(40, 1500, 1.10, 0.05, "2027-06-01")[0] == "REJECTED", "PF under 1.15 = rejected")
        ok(R.decide(40, 1500, 1.3, 0.20, "2027-06-01")[0] == "REJECTED", "placebo p >= 0.10 = rejected")
        ok(R.decide(25, 900, 1.5, 0.01, "2028-01-02")[0] == "REJECTED", "deadline with < 30 trades = rejected")
        ok(R.decide(33, 900, 1.5, 0.01, "2028-01-02")[0] == "CARD", "deadline with >= 30 trades = judged on what exists")

        print("3. fixture bars")
        data = os.path.join(tmp, "data")
        os.makedirs(data)
        days = fixture_bars(data)
        mid = str(days[70].date())
        p1, d1 = run_fixture(data, os.path.join(tmp, "o1"), str(days[0].date()))
        ok(p1.returncode == 0, "run.py runs on fixture bars" + ("" if p1.returncode == 0 else ": " + p1.stderr[-600:]))
        p2, d2 = run_fixture(data, os.path.join(tmp, "o2"), mid)
        p3, d3 = run_fixture(data, os.path.join(tmp, "o3"), mid)
        if d1 and d2 and d3:
            for s in d1["strategies"]:
                ok(s["forward_trades"] > 0, f"{s['id']}: the fixture produces trades ({s['forward_trades']} from the first day)")
            late = [t["day"] for s in d2["strategies"] for t in s["trades"]]
            ok(all(x >= mid for x in late), f"only trades on/after the start day count ({len(late)} from {mid})")
            for s1, s2 in zip(d1["strategies"], d2["strategies"]):
                want = [t for t in s1["trades"] if t["day"] >= mid]
                ok(want == s2["trades"], f"{s1['id']}: a later start = exactly the earlier run's trades from that day "
                                         f"({len(s2['trades'])})")
            strip = lambda d: json.dumps({k: v for k, v in d.items() if k != "asof"}, sort_keys=True)
            ok(strip(d2) == strip(d3), "two runs on the same bars give identical output (deterministic)")
        else:
            ok(False, "fixture runs wrote forward.json")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\ntest_foundry_forward2: {len(OKS)}/{len(OKS) + len(FAILS)} passed" + (f", {len(FAILS)} failed" if FAILS else ""))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
