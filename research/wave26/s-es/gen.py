"""Signal lists for lane s-es, one process per job (the research generators keep module state). Read-only use of tools/ and engine/.
python -X utf8 research/wave26/s-es/gen.py atlas NQ 1.0 out.json | atlas ES 0.28 out.json | lit NQ out.json | lit ES out.json"""
import json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT); sys.dont_write_bytecode = True


def atlas(sym, k, out):
    from tools import atlas_es as A
    from tools import second_ema as SE
    A.K = k
    old = SE.trades_of
    SE.trades_of = lambda E, X, span=None, **kw: old(E, X, span=("2021-10-18", "2026-12-23"), **kw)
    A.members(sym, out)


def altered(how):
    """NQ 5m bars: "coarse" = rounded to a 1.38 pt tick; "0".."4" = 2026 candles rebuilt from 1m, starting that many minutes later (stamped on the normal grid)."""
    import numpy as np, pandas as pd
    d = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv")); px = ["open", "high", "low", "close"]
    if how == "coarse":
        g = .25 / .181316; d[px] = (d[px] / g).round() * g; return d
    m = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv")); safe = how.startswith("safe"); off = int(how[-1]) * 60; m = m[m.time >= 1767567600 + off]     # 2026-01-04 18:00 ET
    lab = (m.time - off) // 300 * 300
    if safe:                                          # the minutes right after 02:00 / 09:30 join the first full candle after the opening
        et = pd.to_datetime(m.time, unit="s", utc=True).dt.tz_convert("America/New_York"); mod = et.dt.hour * 60 + et.dt.minute
        for a in (120, 570): lab = lab.where(~((mod >= a) & (mod < a + off // 60)), m.time // 300 * 300)
    m = m.assign(time=lab).groupby("time", as_index=False).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"), volume=("volume", "sum"))
    return pd.concat([d[d.time < 1767567600], m], ignore_index=True).astype({"time": np.int64})


def other(how, out):
    """ATLAS members and LIT on altered NQ bars: the csv reads of NQ_5m are answered with the altered frame, nothing on disk changes."""
    import pandas as pd
    d = altered(how); d.to_csv(out + ".csv", index=False); real = pd.read_csv; seen = []
    def fake(f, *a, **k):
        if str(f).replace(os.sep, "/").endswith("data/NQ_5m.csv"): seen.append(1); f = out + ".csv"
        return real(f, *a, **k)
    pd.read_csv = fake
    atlas("NQ", 1.0, out); lit("NQ", out + ".lit"); T = json.load(open(out)); T["LIT"] = json.load(open(out + ".lit"))["LIT"]; T["reads"] = len(seen)
    json.dump(T, open(out, "w"))


def lit(sym, out):
    from tools import other_markets as OM
    from tools.quant import harness as H, instruments as I
    b5, _ = OM.load_bars(sym, H.DATA)
    k = 1.0 if sym == "NQ" else OM.k_ratio(b5)["k"]
    T = OM.run_market(I.lit_spec("M" + sym), b5, None, k, None, variants=["main"])["main"]
    rows = [{"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(t["exit_t"]), "dir": int(t["dir"]), "entry": float(t["entry_px"]),
             "stop": float(t["entry_px"] - t["dir"] * t["risk_pts"]), "target": float(t["target_px"]), "exit_kind": str(t["exit"]),
             "risk_pts": float(t["risk_pts"]), "usd1": float(t["pnl"] / t["qty"])} for t in T if t["qty"]]
    json.dump({"k": k, "LIT": rows}, open(out, "w"))
    print(sym, "LIT", len(rows), "k", k)


if __name__ == "__main__":
    a = sys.argv
    {"atlas": lambda: atlas(a[2], float(a[3]), a[4]), "lit": lambda: lit(a[2], a[3]), "other": lambda: other(a[2], a[3])}[a[1]]()
