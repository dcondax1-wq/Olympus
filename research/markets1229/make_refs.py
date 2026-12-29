"""Builds ref_levels.json: public yearly average prices, only used to recognise a market and to tell back-adjusted files from raw ones.
World Bank Pink Sheet (CC BY 4.0): GC CL NG HG ZC ZS. Fed H.10: 6E 6J 6B. Treasury 7-year yield -> price of a 6% 7-year note: ZN (within ~4%).
NQ: our own raw TradingView bars. ES and older NQ: well-known round yearly index averages (approximate). Run: make_refs.py <folder of rough.py> <pink sheet xlsx>"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rough
d, x = sys.argv[1:3]; w = pd.read_excel(x, sheet_name="Monthly Prices", header=None); head = [str(v) for v in w.iloc[4]]; yr = w.iloc[6:, 0].astype(str).str[:4].astype(int); R = {}
for k, h, f in (("GC", "Gold", 1), ("CL", "Crude oil, WTI", 1), ("NG", "Natural gas, US", 1), ("HG", "Copper", 1 / 2204.62), ("ZC", "Maize", 100 / 39.368), ("ZS", "Soybeans", 100 / 36.7437)):
    v = pd.to_numeric(w.iloc[6:, head.index(h)], errors="coerce") * f; R[k] = v.groupby(yr).mean().dropna()
for k, s, inv in (("6E", "DEXUSEU", 0), ("6J", "DEXJPUS", 1), ("6B", "DEXUSUK", 0)):
    v = rough.fred(d, s); v = 1 / v if inv else v; R[k] = v.groupby(v.index.year).mean()
y = rough.fred(d, "DGS7") / 100; p = 100 * (.06 / 2 * (1 - (1 + y / 2) ** -14) / (y / 2) + (1 + y / 2) ** -14); R["ZN"] = p.groupby(p.index.year).mean()
R["ES"] = pd.Series({1998: 1085, 2000: 1427, 2003: 965, 2005: 1207, 2008: 1220, 2010: 1140, 2012: 1379, 2015: 2061, 2017: 2449, 2018: 2746, 2019: 2913, 2020: 3218, 2021: 4273, 2022: 4098, 2023: 4284, 2024: 5428})
q = pd.read_csv(os.path.join(HERE, "..", "..", "data", "NQ_1d.csv")); r = json.load(open(os.path.join(HERE, "..", "..", "data", "NQ_rolls.json")))["rolls"]
raw = q["close"] - sum((q["time"] < g["switch_t"]) * g["gap"] for g in r); n = raw.groupby(pd.to_datetime(q["time"], unit="s").dt.year).mean()
R["NQ"] = pd.concat([pd.Series({2003: 1200, 2005: 1545, 2010: 1890, 2015: 4480, 2017: 5650, 2018: 6960, 2019: 7650, 2020: 10220}), n[n.index >= 2022]])
json.dump({k: {int(a): float(f"{b:.6g}") for a, b in v.items() if a >= 1971} for k, v in R.items()}, open(os.path.join(HERE, "ref_levels.json"), "w"), indent=0)
