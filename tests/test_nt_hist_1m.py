"""tools/nt_hist_1m.py (AEGIS litbase DATA_REQUEST converter) on a tiny synthetic fixture, no repo file written.

Fixture: 3 CME sessions (Mon 2021-11-08 .. Wed 2021-11-10), one price path P; contract NQZ21 = P, NQH22 = P + 100 (both trade
every minute), NQ1! switches to NQH22 at the Tuesday 18:00 ET reopen with a +100 gap, so the back-adjusted series is P + 100
everywhere. NQZ21 arrives as a NinjaTrader export (close-stamped, New York local, one duplicate line, one 17:30 break bar),
NQH22 in the bot's bar layout (open-stamped UTC) and runs on to an overlap window checked against a fake TradingView 1m file.

    python -X utf8 -m tests.test_nt_hist_1m
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import tempfile
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools import nt_hist_1m as NH  # noqa: E402

ET = ZoneInfo("America/New_York")
RES = []


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail and not ok else ""))


def et_t(y, m, d, hh, mm=0) -> int:
    return int(dt.datetime(y, m, d, hh, mm, tzinfo=ET).timestamp())


START = et_t(2021, 11, 7, 18)        # Sunday reopen = Monday's session
SWITCH = et_t(2021, 11, 8, 18)       # Monday 18:00 ET reopen = Tuesday's session
END = et_t(2021, 11, 10, 18)         # research file stops here (as END_T does before the TradingView 1m start)
OVER = et_t(2021, 11, 11, 18)        # overlap window end


def minutes(a, z):
    t = np.arange(a, z, 60, dtype=np.int64)
    loc = pd.to_datetime(t, unit="s", utc=True).tz_convert(ET)
    mod = loc.hour * 60 + loc.minute
    return t[~((mod >= 17 * 60) & (mod < 18 * 60))]


def fixture(tmp, drop_h22=False):
    rng = np.random.default_rng(7)
    t = minutes(START, OVER)
    steps = rng.integers(-8, 9, (len(t), 4)) * 0.25
    o = 16000 + np.cumsum(steps[:, 0])
    c = o + steps[:, 1]
    h = np.maximum(o, c) + np.abs(steps[:, 2])
    lo = np.minimum(o, c) - np.abs(steps[:, 3])
    v = rng.integers(50, 500, len(t))
    P = pd.DataFrame({"time": t, "open": o, "high": h, "low": lo, "close": c, "volume": v})
    src = os.path.join(tmp, "src")
    os.makedirs(src)
    # NQZ21: NinjaTrader export, close stamp, New York local; up to the switch + 1 day (both contracts trade around a roll)
    a = P[P["time"] < SWITCH + 86400].copy()
    loc = pd.to_datetime(a["time"] + 60, unit="s", utc=True).dt.tz_convert(ET).dt.strftime("%Y%m%d %H%M%S")
    lines = [f"{s};{x.open};{x.high};{x.low};{x.close};{x.volume}" for s, x in zip(loc, a.itertuples())]
    lines.insert(10, lines[10])                                           # a duplicate line
    lines.append("20211108 173000;16000;16001;15999;16000;5")              # a bar inside the 17:00-18:00 break
    open(os.path.join(src, "NQ 12-21.Last.txt"), "w").write("\n".join(lines) + "\n")
    # NQH22: the bot's layout, +100, from the start (trades before the switch too) to the overlap end
    if not drop_h22:
        b = P.copy()
        for k in ("open", "high", "low", "close"):
            b[k] = b[k] + 100
        b.to_csv(os.path.join(src, "NQH22_1m.csv"), index=False)
    # references: NQ1! back-adjusted = P + 100 everywhere; 5m to END, TradingView 1m on the overlap
    adj = P.copy()
    for k in ("open", "high", "low", "close"):
        adj[k] = adj[k] + 100
    r5 = adj.assign(b=adj["time"] // 300 * 300).groupby("b").agg(
        open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"), volume=("volume", "sum"))
    r5 = r5.reset_index().rename(columns={"b": "time"})
    r5[r5["time"] < END].to_csv(os.path.join(tmp, "ref5.csv"), index=False)
    adj[(adj["time"] >= END) & (adj["time"] < OVER)].to_csv(os.path.join(tmp, "ref1.csv"), index=False)
    jump = float(P.loc[P["time"] == SWITCH, "open"].iloc[0] + 100 - P.loc[P["time"] < SWITCH, "close"].iloc[-1])
    rolls = {"rolls": [{"from": "NQZ21", "to": "NQH22", "switch_t": SWITCH, "gap": 100.0, "open_jump": jump, "method": "open_jump",
                        "uncertainty": 4.0, "switch_et": "2021-11-08 18:00"}]}
    json.dump(rolls, open(os.path.join(tmp, "rolls.json"), "w"))
    return src, P


def run(tmp, src):
    NH.START_T, NH.END_T, NH.OVERLAP_TO = START, END, OVER
    NH.LIT_FROM, NH.LIT_TO = "2021-11-08", "2021-11-10"
    out, chk = os.path.join(tmp, "NQNT_1m.csv"), os.path.join(tmp, "nt_check.json")
    r = NH.build([src], "auto", out, chk, os.path.join(tmp, "rolls.json"), os.path.join(tmp, "ref5.csv"), os.path.join(tmp, "ref1.csv"))
    return r, out, chk


def test_names():
    check("a. contract names: NinjaTrader export, bot layout, code", NH.contract_of("NQ 12-21.Last.txt") == "NQZ21"
          and NH.contract_of("NQ_03-26_1m.csv") == "NQH26" and NH.contract_of("NQU24_1m.csv") == "NQU24"
          and NH.contract_of("ES 12-21.Last.txt") is None and NH.contract_of("MNQ 12-21.txt") is not None)


def test_build():
    with tempfile.TemporaryDirectory() as tmp:
        src, P = fixture(tmp)
        r, out, chk = run(tmp, src)
        check("b. time zone found: New York, close-stamped (60 s back)", r["inputs"]["tz"] == "America/New_York" and r["inputs"]["stamp_shift_s"] == 60,
              f"{r['inputs']['tz']} {r['inputs']['stamp_shift_s']}")
        w = pd.read_csv(out)
        check("c. research file: the NQ_1m.csv layout, integer open stamps on the minute grid, ends before END",
              list(w.columns) == NH.COLS and w["time"].dtype == np.int64 and (w["time"] % 60 == 0).all()
              and w["time"].max() < END and w["time"].min() == START and w["volume"].dtype == np.int64)
        exp = P[P["time"] < END]
        m = w.merge(exp, on="time", suffixes=("", "_p"))
        check("d. every minute kept, prices = P + 100 on both sides of the roll (back-adjusted NQZ21, raw NQH22)",
              len(w) == len(exp) and np.allclose(m["close"], m["close_p"] + 100) and np.allclose(m["high"], m["high_p"] + 100),
              f"{len(w)} vs {len(exp)}")
        check("e. hygiene: the duplicate line and the 17:30 break bar counted and dropped",
              r["check5_missing_minutes"]["duplicates"] >= 1 and r["check5_missing_minutes"]["dropped_by_sanitize"] >= 1
              and r["check5_missing_minutes"]["missing"] == 0)
        c2, c3 = r["check2_rebuild_5m"], r["check3_lit_sessions_on_1m"]
        check("f. check 2: every 5m window rebuilt exactly", c2["exact"] == 1.0 and c2["full_windows"] == c2["ref_windows"], str(c2)[:200])
        check("g. check 3: all 3 sessions trade on 1m, gate READY on the exact run",
              c3["sessions"] == 3 and c3["share_exact"] == 1.0 and r["gate"]["status"] == "READY" and r["gate"]["primary"] == "exact", str(c3))
        rc = r["check4_rolls"]
        check("h. check 4: the roll's open jump and the 2 contracts' spread match NQ_rolls.json",
              len(rc) == 1 and rc[0]["status"] == "ok" and rc[0]["spread_nt"] == 100.0 and abs(rc[0]["open_jump_nt"] - rc[0]["open_jump_json"]) < 1e-6, str(rc))
        ov = r["check1_overlap_tv_1m"]
        check("i. check 1: NinjaTrader 1m = TradingView 1m on the overlap (offset 0)", ov["minutes"] > 1000 and ov["all4_equal"] == 1.0
              and ov["offset_pts"] == 0.0, str(ov))
        check("j. nt_check.json written and readable", json.load(open(chk))["gate"]["status"] == "READY")


def test_bad_inputs():
    with tempfile.TemporaryDirectory() as tmp:
        src, _P = fixture(tmp, drop_h22=True)
        r, _o, _c = run(tmp, src)
        check("k. a missing contract is named and the gate says DATA INSUFFICIENT (2 of 3 sessions lost)",
              r["inputs"]["missing_contracts"] == ["NQH22"] and r["gate"]["status"] == "DATA INSUFFICIENT", str(r["gate"]))
    with tempfile.TemporaryDirectory() as tmp:
        src, _P = fixture(tmp)
        NH.START_T, NH.END_T, NH.OVERLAP_TO = START, END, OVER
        r = NH.build([src], "America/Chicago", os.path.join(tmp, "o.csv"), os.path.join(tmp, "c.json"), os.path.join(tmp, "rolls.json"),
                     os.path.join(tmp, "ref5.csv"), os.path.join(tmp, "ref1.csv"))
        check("l. a wrong forced time zone shows up in checks 2-3 (the NQZ21 export no longer rebuilds its 5m bars: Monday lost)",
              r["check2_rebuild_5m"]["exact"] < 0.9 and r["check3_lit_sessions_on_1m"]["full_exact"] == 2,
              f"{r['check2_rebuild_5m']['exact']} {r['check3_lit_sessions_on_1m']}")
    with tempfile.TemporaryDirectory() as tmp:
        r = NH.build([tmp], "auto", os.path.join(tmp, "o.csv"), os.path.join(tmp, "c.json"))
        check("m. an empty folder: NO DATA, nothing written", r["status"] == "NO DATA" and not os.path.exists(os.path.join(tmp, "o.csv")))


def _res(pf1, nets1, nets5, pm, lo, t26=130, n26=42120):
    yrs = ("2022", "2023", "2024", "2025")
    L1 = {y: {"net": n} for y, n in zip(yrs, nets1)}
    L5 = {y: {"net": n} for y, n in zip(yrs, nets5)}
    L1["2021-25"] = {"trades": 600, "pf": pf1, "net": sum(nets1), "per_month": 100}
    L5["2021-25"] = {"trades": 500, "pf": 1.0, "net": sum(nets5), "per_month": 0}
    L1["2026 all"] = {"trades": t26, "net": n26}
    return {"variants": {"L1": L1, "L5": L5}, "paired": {"resolution_L1_minus_L5": {"2021-25": {"per_month_diff": pm, "ci90_per_month": [lo, lo + 900]}}}}


def test_verdict():
    ok = {"gate": {"status": "READY", "primary": "exact"}}
    v = NH.verdict(ok, _res(1.45, [5, 5, 5, -1], [1, 1, 1, 1], 600, 120), None)
    check("n. verdict VALIDATED: PF 1.45, paired 90% low > 0, 1m beats 5m in 3 of 4 years", v["verdict"] == "VALIDATED", str(v))
    check("o. verdict REJECTED: PF 1.05", NH.verdict(ok, _res(1.05, [5, 5, 5, 5], [1, 1, 1, 1], 300, 50), None)["verdict"] == "REJECTED")
    check("p. verdict REJECTED: paired difference <= 0", NH.verdict(ok, _res(1.4, [1, 1, 1, 1], [5, 5, 5, 5], -50, -400), None)["verdict"] == "REJECTED")
    check("q. verdict MIXED: PF 1.25 with a positive difference", NH.verdict(ok, _res(1.25, [5, 5, 5, 5], [1, 1, 1, 1], 300, -20), None)["verdict"] == "MIXED")
    tol = {"gate": {"status": "READY", "primary": "tol"}}
    check("r. the gate picks the --tol run; a missing primary run = NO RUN; an insufficient gate wins",
          NH.verdict(tol, None, _res(1.45, [5, 5, 5, 5], [1, 1, 1, 1], 600, 120))["verdict"] == "VALIDATED"
          and NH.verdict(tol, _res(1.45, [5, 5, 5, 5], [1, 1, 1, 1], 600, 120), None)["verdict"] == "NO RUN"
          and NH.verdict({"gate": {"status": "DATA INSUFFICIENT", "say": "x"}}, None, None)["verdict"] == "DATA INSUFFICIENT")
    check("s. a changed 2026 result is flagged", "warn" in NH.verdict(ok, _res(1.45, [5, 5, 5, 5], [1, 1, 1, 1], 600, 120, t26=131), None))


def main():
    saved = (NH.START_T, NH.END_T, NH.OVERLAP_TO, NH.LIT_FROM, NH.LIT_TO)
    try:
        test_names()
        test_build()
        test_bad_inputs()
        test_verdict()
    finally:
        NH.START_T, NH.END_T, NH.OVERLAP_TO, NH.LIT_FROM, NH.LIT_TO = saved
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
