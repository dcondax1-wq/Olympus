"""s-swing lane: no look-ahead, honest money maths, and the report's numbers still match results.json. No network, a few seconds."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAB = os.path.join(ROOT, "research", "wave26", "s-swing")
sys.path.insert(0, LAB)
import numpy as np
import pandas as pd
import lab


def fake(n=2600, seed=3):
    g = np.random.default_rng(seed)
    ix = pd.bdate_range("2001-01-01", periods=n)
    r = np.r_[0, g.normal(.0004, .013, n - 1)]
    return pd.DataFrame({"c": 100 * np.cumprod(1 + r), "r": r, "rf": .0001}, index=ix)


def main():
    d = fake()
    for cut in (1500, 1777, 2201):                       # cutting the future off must not change any past position
        for ru, j in lab.VARIANTS:
            a, b = lab.weights(ru, j, d)[:cut], lab.weights(ru, j, d.iloc[:cut])
            assert np.allclose(a, b), (ru, j, cut, np.flatnonzero(~np.isclose(a, b))[:5])
    e = d.copy(); e.iloc[2000, 0] *= 3                   # a jump at close 2000 is traded at 2001, so it first matters for 2002
    for ru in ("T1", "T4", "T5", "D1", "D2", "D3", "D4", "V1", "L1"):
        assert np.allclose(lab.weights(ru, 0, d)[:2002], lab.weights(ru, 0, e)[:2002]), ru
    # second, plain-loop account of the 200-day rule
    c, r, rf = d.c.tolist(), d.r.tolist(), d.rf.tolist(); eq, pos = 1.0, 0
    for i in range(len(c)):
        want = 1 if i >= 201 and c[i - 2] > sum(c[i - 201:i - 1]) / 200 else 0
        eq *= 1 + (r[i] if want else rf[i]) - lab.COST * abs(want - pos); pos = want
    g = lab.growth(lab.weights("T1", 0, d), d.r.to_numpy(), d.rf.to_numpy())
    assert abs(np.prod(1 + g) / eq - 1) < 1e-9
    a, b = lab.month_marks(d.index); m1 = lab.weights("M1", 0, d)
    assert all(m1[i] == (b[i] == 0 or a[i] < 3) for i in range(len(m1)))
    R = json.load(open(os.path.join(LAB, "results.json")))
    assert R["variants"] == 54 and not any(v["MONEY"] or v["SMOOTH"] for v in R["verdict"].values())
    M = json.load(open(os.path.join(LAB, "insure.json")))["money"]["1972-26"]; rep = open(os.path.join(LAB, "REPORT.md"), encoding="utf-8").read()
    for v in (M["hold"][1], M["T1"][1], M["half_half"][1], M["hold_56"][1]):
        assert f"${v / 1e6:.2f}M" in rep, v
    print("ok: 54 variants see no future, money maths checked twice, 0 of 18 pass")


if __name__ == "__main__":
    main()
