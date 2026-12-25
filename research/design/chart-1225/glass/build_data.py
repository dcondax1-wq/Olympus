"""Builds data.js for the glass chart (look A) from the repo's recorded files. Nothing is made up:
bars   data/NQ_1m.csv (one-minute, CME futures); checked against data/NQ_5m.csv
       after 2026-10-16 the bars are the PC's MNQ chart: volume is MNQ contracts (data/SEAMS.md); the bought / sold cells are NQ
cells  tools/web_public/nq/of_strip.json (bought / sold at each 2-point price, only for the day it was recorded)
mock   Dec 2 story: engine/second.py macd_sweep on the same bars. Every other plan, and every history count: the planner
       (branch night-1225-chart-plan, nq/mockups.json, drawn by its planner_core.js, copied here unedited)
Run from anywhere: python build_data.py"""
import json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4))
sys.path.insert(0, ROOT); os.chdir(ROOT)
import pandas as pd
from engine import second as S
HERE = os.path.dirname(os.path.abspath(__file__))

NY = "America/New_York"
one, five = pd.read_csv("data/NQ_1m.csv"), pd.read_csv("data/NQ_5m.csv")
now = int(five.time.iloc[-1]) + 300
cfg = S.load_cfg()["strategies"]["macd_sweep"]
res = S.PLUGINS[cfg["kind"]](five, one, {**cfg, "_marks": True}, now, [])
MOCKUPS = sys.argv[1] if len(sys.argv) > 1 else "tools/web_public/nq/mockups.json"   # the planner's file, wherever it is checked out
doc = json.load(open(MOCKUPS))
HIST = doc["hist0"]["macd"]


def wall(t):  # real unix -> New York wall time as unix s
    x = pd.Timestamp(int(t), unit="s", tz="UTC").tz_convert(NY)
    return int(t) + int(x.utcoffset().total_seconds())


one["w"] = (pd.to_datetime(one.time, unit="s", utc=True).dt.tz_convert(NY).dt.tz_localize(None).astype("datetime64[s]").astype("int64"))
assert int(one.w.iloc[-1]) == wall(one.time.iloc[-1])
five["w"] = five.time.map(dict(zip(one.time, one.w)))
W = lambda s: int(pd.Timestamp(s).timestamp())
strip = json.load(open("tools/web_public/nq/of_strip.json"))


def seg(df, a, b):
    return df[(df.w >= a) & (df.w < b)]


def build(day):
    d0 = pd.Timestamp(day)
    prev = d0 - pd.Timedelta(days=1)
    while not len(seg(one, W(f"{prev.date()} 09:30"), W(f"{prev.date()} 16:00"))):
        prev -= pd.Timedelta(days=1)
    a, b = W(f"{(d0 - pd.Timedelta(days=1)).date()} 18:00"), W(f"{day} 16:00")
    m = seg(one, a, b)
    # the one-minute bars must rebuild the five-minute file exactly (prices)
    g = m.groupby(m.w // 300 * 300).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"))
    f = seg(five, a, b).set_index("w")[["open", "high", "low", "close"]]
    j = g.join(f, rsuffix="5", how="inner")
    bad = sum(((j[k] - j[k + "5"]).abs() > 1e-9).sum() for k in ("open", "high", "low", "close"))
    print(day, len(m), "minutes,", len(g), "bars, 5m mismatches", bad)
    base = int(m.low.min())
    q = lambda v: int(round((v - base) * 4))
    mins = [[int((r.w - a) // 60), q(r.open), q(r.high), q(r.low), q(r.close), int(r.volume)] for r in m.itertuples()]
    y = seg(one, W(f"{prev.date()} 09:30"), W(f"{prev.date()} 16:00"))
    on, orr = seg(one, a, W(f"{day} 09:30")), seg(one, W(f"{day} 09:30"), W(f"{day} 10:00"))
    asia = seg(one, a, W(f"{day} 02:00"))
    pd_name = prev.day_name() + "'s"
    lv = []

    def add(i, name, px, side, frm, until=None):
        after = seg(one, max(frm, a), until or b)
        hit = after[after.high > px] if side == "above" else after[after.low < px]
        lv.append({"id": i, "name": name, "px": float(px), "side": side, "from": int(frm), "until": until,
                   "taken": int(hit.w.iloc[0]) if len(hit) else None})
    add("yh", f"{pd_name} high", y.high.max(), "above", a)
    add("yl", f"{pd_name} low", y.low.min(), "below", a)
    t2, t930, t10 = W(f"{day} 02:00"), W(f"{day} 09:30"), W(f"{day} 10:00")
    same = lambda s: (on.high.max() == asia.high.max()) if s == "h" else (on.low.min() == asia.low.min())
    ext_h, ext_l = int(asia.w[asia.high.idxmax()]), int(asia.w[asia.low.idxmin()])
    # overnight so far (evening + Asia): shown once it has stood for 30 minutes; the final one replaces it at 9:30
    add("onh", "Overnight high", asia.high.max(), "above", ext_h + 1800, None if same("h") else t930)
    add("onl", "Overnight low", asia.low.min(), "below", ext_l + 1800, None if same("l") else t930)
    if not same("h"): add("onh2", "Overnight high", on.high.max(), "above", t930)
    if not same("l"): add("onl2", "Overnight low", on.low.min(), "below", t930)
    if len(orr) and b > t10:
        add("orh", "Opening range high", orr.high.max(), "above", t10)
        add("orl", "Opening range low", orr.low.min(), "below", t10)
    mocks = []
    # estimates for a plan that waits: the rule's smallest sweep (0.5 ATR), stop 1 tick beyond it, target VIX move or 8 R
    fb = seg(five, a - 86400 * 3, t2)
    pc = fb.close.shift(1)
    tr = pd.concat([fb.high - fb.low, (fb.high - pc).abs(), (fb.low - pc).abs()], axis=1).max(axis=1)
    atr = float(tr.ewm(alpha=1 / 14, adjust=False).mean().iloc[-1])
    for t in res["trades"]:
        if t["day"] != day or not t["exit_t"]:
            continue
        mk = {int(k): v for k, v in res["marks"].items()}[t["entry_t"]]
        lab = {"asia20_l": "overnight low", "asia20_h": "overnight high"}.get(mk["level"]["name"], "level")
        mocks.append(dict(id=f"atlas-{t['entry_t']}", bot="ATLAS", side="long" if t["dir"] > 0 else "short", level=mk["level"]["px"], levelName=lab,
                          when="from 2:00 AM", entry=t["entry"], stop=t["stop"], target=t["target"], r=round(abs(t["target"] - t["entry"]) / t["risk_pts"], 2),
                          risk=round((t["risk_pts"] + .25) * 2 + 1.9), win=round(abs(t["target"] - t["entry"]) * 2 - 1.9), hist=HIST, tSeen=W(f"{day} 01:20"),
                          tSweep=int(one.w[(one.w >= wall(mk["sweep"]["t"])) & ((one.low < mk["level"]["px"]) if t["dir"] > 0 else (one.high > mk["level"]["px"]))].iloc[0]),
                          tExt=wall(mk["sweep"]["ext_t"]), ext=mk["sweep"]["ext_px"], turn=mk["cisd"]["px"],
                          tOn=wall(t["entry_t"]), tEnd=wall(t["exit_t"]), end="won" if t["r"] > 0 else "lost", outR=t["r"], out=t["exit"],
                          net=round(t["r"] * t["risk_pts"] * 2, 2)))
    vix = pd.read_csv("data/VIX_1d.csv")
    vc = [c for c in vix.columns if c.lower() == "close"][0]
    vt = pd.to_datetime(vix[vix.columns[0]], unit="s" if vix[vix.columns[0]].dtype.kind in "if" else None)
    vclose = float(vix[vt < pd.Timestamp(day)][vc].iloc[-1])
    op = float(m.open.iloc[0]); move = vclose / 100 / 252 ** .5 * op
    print("  vix", vclose, "one-day move", round(move, 2), "atr", round(atr, 2))
    for l in lv:
        if l["id"] not in ("onl", "onh"):
            continue
        s = 1 if l["side"] == "below" else -1
        e = l["px"]; dist = round((0.5 * atr) * 4) / 4 + .25
        band = op + s * move
        tg = min((band - e) * s, 8 * dist)
        est = dict(entry=e, stop=e - s * dist, target=round((e + s * tg) * 4) / 4)
        est.update(risk=round((dist + .25) * 2 + 1.9), win=round(abs(est["target"] - e) * 2 - 1.9), r=round(tg / dist, 2), band=round(band * 4) / 4)   # one micro, costs in
        if tg < 1.5 * dist:
            continue
        hit = next((x for x in mocks if x["level"] == e), None)
        if hit:
            hit["est"] = est
        elif day == "2026-12-02":   # the other side of the night, watched at the same time; it is dropped once ATLAS is in a trade
            k = next((x for x in mocks), None)
            mocks.append(dict(id=f"atlas-{l['id']}", bot="ATLAS", side="long" if s > 0 else "short", level=e, levelName=l["name"].lower(), when="from 2:00 AM",
                              **est, est=est, hist=HIST, tSeen=W(f"{day} 01:20"), tOn=None, tEnd=k["tOn"] if k else None, end="cancelled"))
    cells = {}
    if strip["day"] == day:
        for x in strip["bars"]:
            cells[W(f"{day} {x['t']}")] = {"v": x["v"], "d": x["d"], "cells": x["cells"]}
    last = m.iloc[-1]
    if day != "2026-12-02": mocks = []      # the planner draws these days
    return {"day": day, "t0": a, "base": base, "mins": mins, "tick": .25, "levels": lv, "mock": mocks, "flow": cells,
            "tLast": int(last.w) + 60, "last": float(last.close), "unit": "MNQ traded" if day > "2026-10-16" else "NQ traded", "name": d0.strftime("%A"), "full": bool(last.w >= b - 600)}


out = {d: build(d) for d in ("2026-12-02", "2026-12-22", "2026-12-23")}
for d in out.values():
    for x in d["levels"]: print("  ", x)
    for x in d["mock"]: print("  ", x)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.js"), "w") as fh:
    fh.write("// made by build_data.py from recorded bars and ATLAS's own rules\nwindow.GLASS_DATA=" + json.dumps(out, separators=(",", ":")) + ";\n")
doc["days"] = {k: v for k, v in doc["days"].items() if k in out}
pause = json.load(open("tools/web_public/renaissance/trading_state.json"))["pause"]
with open(os.path.join(HERE, "plans.js"), "w") as fh:
    fh.write("// made by build_data.py: the planner's mock-ups for these days and the next session, and the published pause\nwindow.GLASS_PLANS=" + json.dumps({"doc": doc, "state": {"pause": pause}}, separators=(",", ":")) + ";\n")
