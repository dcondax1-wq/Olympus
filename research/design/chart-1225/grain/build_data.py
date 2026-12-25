"""The grain: builds data.js for the two recorded sessions this look replays. Run from the repo root:
    python research/design/chart-1225/grain/build_data.py
Sources (nothing invented):
  src/strip_<day>.json   nq/of_strip.json of that day: 5-minute bars, contracts bought / sold per 2-point price step
  data/NQ_1m.csv         the 1-minute path, only used to move the price inside a 5-minute bar
  engine/second.py       ATLAS's sweep-and-reclaim rule (sr_nyreclaim) run on data/NQ_5m.csv: levels, plans, trade
  tools/second_sr.py     the same rule on every session since 2021: the history counts, costs in
"""
import datetime as dt, json, os, sys
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "../../../.."))
sys.path.insert(0, ROOT); os.chdir(ROOT)
from engine import second
from tools import retail_standalone as RS, second_sr as SR
ET = ZoneInfo("America/New_York"); DAYS = ["2026-12-22", "2026-12-23"]
cfg = second.load_cfg()["strategies"]["sr_nyreclaim"]; key = dict(cfg["key"])
df = pd.read_csv("data/NQ_5m.csv"); m1 = pd.read_csv("data/NQ_1m.csv")
wall = lambda t: int(t) + int(dt.datetime.fromtimestamp(int(t), ET).utcoffset().total_seconds())   # New York wall time as unix s
hm = lambda t: dt.datetime.fromtimestamp(int(t), ET).strftime("%H:%M")

RS.load_frame(df[["time", "open", "high", "low", "close", "volume"]].reset_index(drop=True), live_cut=True)
SR.D.clear(); SR._OC.clear(); SR.data(); d = SR.D; d["open_sid"] = None
TT = SR.set_targets(SR.trades_of(SR.run_key(key), "usd500", "nyreclaim"), key)
R = [float(t["r"]) for t in TT]
hist = {"n": len(R), "won": sum(r > 0 for r in R), "avgR": round(float(np.mean(R)), 3), "since": TT[0]["day"], "to": TT[-1]["day"],
        "medStop": float(np.median([float(t["risk_pts"]) for t in TT]))}
y26 = [float(t["r"]) for t in TT if t["day"] >= "2026"]
hist["y26"] = {"n": len(y26), "won": sum(r > 0 for r in y26), "avgR": round(float(np.mean(y26)), 3)}
print(hist)
days = {}
for day in DAYS:
    st = json.load(open(os.path.join(HERE, "src", f"strip_{day}.json"))); base = int(dt.datetime.fromisoformat(day + "T00:00:00+00:00").timestamp())
    bars = []
    for b in st["bars"]:
        h, m = map(int, b["t"].split(":")); t = base + h * 3600 + m * 60
        bars.append({"t": t, "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "v": b["v"], "d": b["d"], "cells": b["cells"]})
    t0, t1 = bars[0]["t"], bars[-1]["t"] + 300
    mm = [[wall(r.time), r.open, r.high, r.low, r.close, int(r.volume)] for r in m1.itertuples() if t0 <= wall(r.time) < t1]
    sid = [i for i, x in enumerate(d["days"]) if str(x) == day][0]
    trade = next((t for t in TT if t["day"] == day), None); et = int(trade["entry_t"]) if trade else None
    lv, mock = [], []
    names = {"yesterday's RTH high": "yesterday's high", "yesterday's RTH low": "yesterday's low"}
    for r in second.sr_scan(SR, d, key, sid):
        if r.get("known_t") is None: continue
        kt = wall(r["known_t"]); sw = wall(r["swept_t"]) if r.get("swept_t") else None
        if sw is not None and sw < t0: continue                      # already taken before the open
        nm = names.get(r["label"], r["label"]).replace("opening-range", "opening range")
        k = max(0, next((i for i, b in enumerate(bars) if b["t"] >= kt), 0)); above = r["px"] > bars[k]["o"]
        lv.append({"id": r["name"], "name": nm, "px": r["px"], "side": "above" if above else "below", "taken": sw, "known": kt})
        side = "short" if above else "long"
        this = trade is not None and r.get("sig") is not None and int(d["t"][r["sig"]]) + 300 == et
        p = {"id": f"{day}-{r['name']}", "bot": "ATLAS", "side": side, "level": r["px"], "levelName": nm, "tOn0": max(kt, t0), "tSwept": sw,
             "tReclaim": wall(r["reclaim_t"]) + 300 if r.get("reclaim_t") else None, "ext": r.get("ext_px"), "entry": None, "stop": None, "target": None}
        noon = base + 12 * 3600; done = wall(et) if et else None
        if this:
            e, s, g = float(trade["entry"]), float(trade["stop"]), float(trade["target"]); 
            p.update(entry=e, stop=s, target=g, risk=round(abs(e - s) * 2, 2), win=round(abs(g - e) * 2, 2), r=round(abs(g - e) / abs(e - s), 2), rNet=round(float(trade["r"]), 3),
                     tOn=wall(et), out=float(trade["exit"]), how=str(trade["exit_kind"]), end="won" if trade["r"] > 0 else "lost")
            dr = 1 if side == "long" else -1; hit = None
            for t, o, h, l, c, v in mm:                                # which minute touched the goal (or the stop) first
                if t < p["tOn"]: continue
                if (dr > 0 and h >= g) or (dr < 0 and l <= g): hit = t; break
            p["tEnd"] = hit if p["end"] == "won" else wall(trade["exit_t"])
        else:
            why, end = "The morning window closed at 12:00 with no sweep.", noon
            if sw is not None and sw < noon and (done is None or sw < done):
                if r.get("reclaim_t") is None: why, end = "NQ went through and did not close back in time.", sw + key["W"] * 300
                elif not r.get("body_ok"): why, end = "It closed back, but the candle was too small to trust.", p["tReclaim"]
                elif not r.get("idm_ok"): why, end = "It closed back, but no smaller swing was taken first.", p["tReclaim"]
                else: why, end = "It closed back, but another rule said no.", p["tReclaim"]
            if done is not None and end > done: why, end = "One trade a day, and today's is taken.", done
            p.update(end="cancelled", tEnd=int(end), why=why)
        if p["tEnd"] > p["tOn0"]: mock.append(p)
    days[day] = {"day": day, "tick": st["tick"], "bucket": st["bucket"], "bars": bars, "min": mm, "levels": lv, "mock": mock}
    print(day, len(bars), len(mm), "contracts", sum(b["v"] for b in bars)); [print("  ", {k: (v if k[0] != "t" or v is None or not isinstance(v, int) else dt.datetime.fromtimestamp(v, dt.timezone.utc).strftime("%H:%M")) for k, v in p.items()}) for p in mock]
    for b in bars: assert sum(c[1] + c[2] for c in b["cells"]) == b["v"], b["t"]
js = "/* Built by build_data.py from recorded sessions. Do not edit. */\n(typeof window!=='undefined'?window:globalThis).GRAIN_DATA=" + json.dumps({"hist": hist, "days": days}, separators=(",", ":")) + ";\n"
open(os.path.join(HERE, "data.js"), "w").write(js); print(len(js))
