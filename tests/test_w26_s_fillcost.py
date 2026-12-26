"""Wave 12-26 lane s-fillcost: fills counted by signal, the replay equals today's entry, no trade before its trigger, the report quotes its files.

    python -X utf8 tests/test_w26_s_fillcost.py        # under 30 s, no network
"""
import json
import os
import re
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANE = os.path.join(ROOT, "research", "wave26", "s-fillcost")
sys.path.insert(0, LANE)
import measure as M  # noqa: E402
import variants as V  # noqa: E402

J = {k: json.load(open(os.path.join(LANE, k + ".json"), encoding="utf-8")) for k in ("measure", "variants", "after")}
LAB = V.Lab("NQ", "1m")


def test_correction_finds_a_known_cost():
    """made-up fills: true cost 6 ticks plus a quarter of a lucky minute; the plain mean misses it, the corrected one does not"""
    rng = np.random.default_rng(1)
    X = rng.normal(0, 50, 400)
    x = rng.normal(-60, 50, 60)
    y = 6 + 0.25 * x + rng.normal(0, 3, 60)
    got, _ = M.fit(y, x, x > 0, X, X > 0)
    assert abs(got - (6 + 0.25 * X.mean())) < 2 and y.mean() < -3


def test_base_is_todays_entry_and_stops_wait_for_the_trigger():
    a, b = LAB.run("BASE", 8), LAB.trades("TODAY", 8)
    assert len(a) == len(b) and all(abs(p["usd"] - q["usd"]) < 1e-6 for p, q in zip(a, b))
    P = LAB.P
    rows = LAB.run("S12", 0)
    assert len(rows) > 100
    for t in rows:
        s = LAB.sig[t["n"]]
        i0, i = P.at(s["entry_t"]), P.at(t["entry_t"])
        _, H, _, _ = P.ds(i0, i + 1, s["dir"])
        trig = P.o[i0] * s["dir"] + 3
        assert 0 <= t["entry_t"] - s["entry_t"] < 300 and H[-1] >= trig and (H[:-1] < trig).all()


def test_report_matches_the_files():
    rep = open(os.path.join(LANE, "REPORT.md"), encoding="utf-8").read()
    usd = lambda v: f"-${-v:,}" if v < 0 else f"${v:,}"
    for lbl, row in [("**Today**", J["variants"]["base"]["8t"])] + [(n, J["variants"]["variants"][k]["vs_8t"]) for n, k in (
            ("Goal 2 ticks nearer", "G2"), ("Goal 4 ticks nearer", "G4"), ("Goal 8 ticks nearer", "G8"), ("Buy stop 4 ticks past the open", "S4"), ("Buy stop 8 ticks past", "S8"), ("Buy stop 12 ticks past", "S12"))]:
        assert f"| {lbl} | " + " | ".join(usd(row[p[0]]["month"]) for p in V.PER[:3]) + " |" in rep, lbl
    assert not any(x["pass"] for x in J["variants"]["variants"].values())
    e = J["measure"]["estimates"]["all"]["drift_corrected"]
    k = J["measure"]["tick_usd_month"]
    assert e == {"ticks": 7.7, "lo": 2.7, "hi": 12.8} and round(k["2026"] * 7.7) == 184 and round(k["2021-25"] * 7.7) == 415


def test_nothing_private():
    for f in os.listdir(LANE):
        if f.endswith((".md", ".json")):
            s = open(os.path.join(LANE, f), encoding="utf-8").read()
            assert not re.search(r"@|\b\d{7,}\b|\"fill\"", s), f


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
