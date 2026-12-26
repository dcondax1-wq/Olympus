"""s-btc lane: no rule sees the future, fills are an hour late, fees are charged, the report matches the files. No network, a few seconds."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAB = os.path.join(ROOT, "research", "wave26", "s-btc"); sys.path.insert(0, LAB)
import numpy as np
import pandas as pd
import run


def main():
    g = np.random.default_rng(5); n = 24 * 900
    c = 1000 * np.exp(np.cumsum(g.normal(0, .007, n))); o = np.r_[1000, c[:-1]]; ix = pd.date_range("2018-01-01", periods=n, freq="h")
    h = pd.DataFrame({"open": o, "high": np.maximum(o, c) * 1.002, "low": np.minimum(o, c) * .998, "close": c}, index=ix)
    def w(frame, ru, j, end):
        day, b4 = run.bars(frame, 24), run.bars(frame, 4); return run.weights(ru, j, day, b4, pd.date_range("2018-10-01", end, freq="4h"))
    cut = pd.Timestamp("2019-11-04")                                    # a Monday 00:00, weekly rules decide here
    for ru, j in run.VAR:
        a, b = w(h, ru, j, cut), w(h[h.index < cut], ru, j, cut)
        assert np.allclose(a, b), (ru, j)
    x = run.growth(np.array([0., 1, 1, 0]), np.array([0., .1, .1, .5]), .01)
    assert np.allclose(x, [0, 1.1 * .99 - 1, .1, -.01])
    assert abs(run.dd(np.array([.5, -.5, .1])) + .5) < 1e-12
    R = json.load(open(os.path.join(LAB, "results.json"))); rep = open(os.path.join(LAB, "REPORT.md"), encoding="utf-8").read()
    assert R["fee_side"] == .0085 and not any(v["MONEY"] or v["SMOOTH"] for v in R["verdict"].values())
    for k in R["coins"].values():
        assert f"${k['hold']['all']['x'] * 1000:,.0f}" in rep
        for v in k["rules"].values(): assert f"${v[0]['all']['x'] * 1000:,.0f}" in rep
    F = json.load(open(os.path.join(LAB, "wobble.json")))["fees"]; assert (F["0.0045"]["both_coins_both_periods"], F["0.001"]["both_coins_both_periods"]) == (2, 11)
    print("ok: 33 variants see no future, fees charged, 0 of 11 pass, report matches")


if __name__ == "__main__":
    main()
