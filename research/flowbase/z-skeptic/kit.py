"""Small tools for checking a claim. `python -X utf8 research/flowbase/z-skeptic/kit.py` runs the self test (seconds, no network)."""
import json, math, os
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


def bars(name="NQ_5m"):
    """data/<name>.csv with New York time. `et` = OPEN of the bar; the bar is known one bar length later."""
    d = pd.read_csv(os.path.join(ROOT, "data", name + ".csv"))
    d["et"] = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York")
    return d


def shift_at(t, root="NQ"):
    """points that back-adjustment added to a bar with unix time t (array ok)"""
    r = json.load(open(os.path.join(ROOT, "data", f"{root}_rolls.json"), encoding="utf-8"))["rolls"]
    t = np.asarray(t); out = np.zeros(t.shape)
    for x in r: out += np.where(t < x["switch_t"], x.get("gap") or 0.0, 0.0)
    return out


def real_price(price, t, root="NQ"):
    """the price that was really on the screen (needed for round numbers and % moves)"""
    return np.asarray(price, float) - shift_at(t, root)


def day_ci(x, day, draws=4000, seed=1225):
    """mean of x with a 95% range and two-sided p, whole days resampled. -> mean, lo, hi, p, days"""
    g = pd.DataFrame({"x": np.asarray(x, float), "d": np.asarray(day)}).dropna().groupby("d").x.agg(["sum", "size"])
    s, n = g["sum"].to_numpy(), g["size"].to_numpy(); k = len(s); rng = np.random.default_rng(seed)
    i = rng.integers(0, k, (draws, k)); m = s[i].sum(1) / n[i].sum(1); mean = s.sum() / n.sum()
    p = (1 + (np.abs(m - mean) >= abs(mean)).sum()) / (draws + 1)
    return float(mean), float(np.quantile(m, .025)), float(np.quantile(m, .975)), float(p), k


def trades_needed(edge_r, sd_r=1.3, power_z=0.8416, alpha_z=1.96):
    """trades to see an average of edge_r with 80% power at 5% two-sided"""
    return math.ceil(((power_z + alpha_z) * sd_r / edge_r) ** 2)


def net_usd(points, micros=1, fee=1.90, ticks=2):
    """NQ points gross -> $ after costs (ticks = total ticks lost over both fills)"""
    return micros * (points * 2.0 - fee - 0.5 * ticks)


if __name__ == "__main__":
    d = bars(); p = real_price(d.close.iloc[[0, -1]], d.time.iloc[[0, -1]])
    assert abs(d.close.iloc[0] - p[0] - 3979.25) < 1e-6 and p[1] == d.close.iloc[-1], p
    assert net_usd(1.45) == 0 or abs(net_usd(1.45)) < 1e-9
    assert [trades_needed(e) for e in (.1, .2, .3, .5)] == [1327, 332, 148, 54], [trades_needed(e) for e in (.1, .2, .3, .5)]
    m, lo, hi, pv, k = day_ci(np.r_[np.ones(50), -np.ones(50)], np.arange(100) // 5); assert m == 0 and lo < 0 < hi and k == 20
    print("kit ok; first real NQ close", p[0])
