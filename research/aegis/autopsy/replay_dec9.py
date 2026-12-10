"""Dec 9 ATLAS replay: the REAL engine/second.run (the code the PC ran: no diff in engine/second.py, tools/second_md.py,
tools/second_ema.py, tools/retail_standalone.py, engine/account_b.py, engine/combo50k.py between the PC's commit 406c4f3 and
this branch) on the bars the PC itself posted (research/aegis/autopsy/pc_bars_mnq_5m_2026-12-09.csv, from Dec 8 21:00 ET),
fed exactly the way the PC's 5m-open probe feeds it (engine/account_b.AccountB.entry / LiveBot._combo_entry): the closed
bars + one synthetic bar at the next 5m open, OHLC = that open.

    python -X utf8 research/aegis/autopsy/replay_dec9.py            # prints + writes replay_dec9.json next to this file

Two bar sets, both the PC's own:
  * "chart": the PC's signed chart posts (first-seen values, from Dec 8 21:00 ET) on top of data/NQ_5m.csv (TradingView NQ1!,
    same December contract, ends Dec 3): the 15m / 1h EMA trend and the LIT levels are NOT the PC's there (Dec 4-8 missing);
  * "pack": the PC's datapipe day packs (pc_pack_mnq_5m_2026-12-03_09.csv: every bar of the CME days Dec 3-9, the PC's final
    values) on top of data/NQ_5m.csv up to Dec 2: the complete history the decisions had.
Limits: no VIX close for Dec 8 in the cloud, so the replay scores with a 2R target (the target never decides WHEN or WHERE a trade
enters or its stop; it only drops trades whose band is < 1.5R away); 5m execution.
Read only: no order, no network, writes one JSON next to this file.
"""
from __future__ import annotations

import json
import os
import sys
import datetime as dt
from zoneinfo import ZoneInfo

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
ET = ZoneInfo("America/New_York")
PC_BARS = os.path.join(HERE, "pc_bars_mnq_5m_2026-12-09.csv")
PACK_BARS = os.path.join(HERE, "pc_pack_mnq_5m_2026-12-03_09.csv")
OUT = os.path.join(HERE, "replay_dec9.json")


def et(t):
    return dt.datetime.fromtimestamp(int(t), ET).strftime("%m-%d %H:%M")


def ts(day, hhmm):
    return int(dt.datetime.combine(dt.date.fromisoformat(day), dt.time(*map(int, hhmm.split(":"))), ET).timestamp())


def frame(pack=False):
    """(bars, last history bar, first PC bar). pack=True: the day packs' complete Dec 3-9 bars (with volume)."""
    if pack:
        pc = pd.read_csv(PACK_BARS, comment="#")[["time", "open", "high", "low", "close", "volume"]]
    else:
        pc = pd.read_csv(PC_BARS, comment="#")[["time", "open", "high", "low", "close"]]
        pc["volume"] = 1.0                   # the chart post carries no volume (lit_live._clean5 drops flat 0-volume bars)
    hist = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"), header=None, low_memory=False,
                       names=["time", "open", "high", "low", "close", "volume"])
    hist = hist[pd.to_numeric(hist["time"], errors="coerce").notna()].astype(float)
    hist["time"] = hist["time"].astype("int64")
    hist = hist[(hist["time"] >= ts("2026-10-20", "18:00")) & (hist["time"] < int(pc["time"].min()))]
    df = pd.concat([hist, pc], ignore_index=True).sort_values("time").drop_duplicates("time", keep="last")
    return df.reset_index(drop=True), int(hist["time"].max()), int(pc["time"].min())


def cfg():
    from engine import second as S
    c = S.load_cfg()
    st = {}
    for k in ("ema_lon_vix", "macd_sweep"):
        sc = json.loads(json.dumps(c["strategies"][k]))
        if k == "ema_lon_vix":
            sc["exit"]["tgt"] = 2.0          # replay deviation: no Dec 8 VIX close in the cloud (see the header)
        else:
            sc["sim"]["tgt"] = 2.0
        st[k] = sc
    return {**c, "strategies": st}


def probe(df, tb, C, px=None):
    """What the PC's probe at the tb open computes: closed bars (time + 300 <= tb) + one flat bar at the open."""
    from engine import second as S
    closed = df[df["time"] + 300 <= tb]
    real = df[df["time"] == tb]
    px = float(real["open"].iloc[0]) if px is None else float(px)
    bar = pd.DataFrame([{"time": tb, "open": px, "high": px, "low": px, "close": px, "volume": 1.0}])
    res = S.run(pd.concat([closed, bar], ignore_index=True), one_min=None, now=tb + 4, cfg=C, lit=[])
    out = {}
    for k, s in (res.get("strategies") or {}).items():
        t = next((t for t in s.get("trades") or [] if int(t["entry_t"]) == tb and t.get("exit_kind") == "OPEN"), None)
        out[k] = None if t is None else {"dir": t["dir"], "entry": t["entry"], "stop": t["stop"], "risk_pts": t["risk_pts"],
                                         "qty_at_500": t["qty"], "setup": t.get("setup")}
        if s.get("error"):
            out[k] = {"error": s["error"]}
    return out


def main():
    C = cfg()
    day = "2026-12-09"
    cases = [
        ("EMA probe at the 03:05 open (closed bars up to the 03:00-03:05 bar)", ts(day, "03:05")),
        ("EMA probe one bar EARLIER, 03:00 open (closed bars up to 02:55)", ts(day, "03:00")),
        ("EMA probe one bar LATER, 03:10 open", ts(day, "03:10")),
        ("MACD probe at the 09:30 open (closed bars up to the 09:25-09:30 bar)", ts(day, "09:30")),
        ("MACD probe one bar EARLIER, 09:25 open (closed bars up to 09:20)", ts(day, "09:25")),
        ("MACD probe one bar LATER, 09:35 open (the 09:30 bar complete)", ts(day, "09:35")),
    ]
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "limits": ["no Dec 8 VIX close: 2R target in place of the VIX band (entry time / price / stop unaffected)",
                      "5m execution"], "sets": {}}
    for nm, pack in (("chart", False), ("pack", True)):
        if pack and not os.path.exists(PACK_BARS):
            continue
        df, hist_end, pc_start = frame(pack)
        rows = []
        print(f"== {nm}: history to {et(hist_end)}, PC bars from {et(pc_start)}")
        for name, tb in cases:
            r = probe(df, tb, C)
            rows.append({"case": name, "open_t": tb, "open_et": et(tb), "signals": r})
            print(f"{name}:")
            for k, v in r.items():
                print(f"    {k:12s} {v}")
        res["sets"][nm] = {"history_end_et": et(hist_end), "pc_bars_from_et": et(pc_start), "cases": rows,
                           "note": ("the PC's chart posts: first-seen bars from Dec 8 21:00 ET; Dec 4-8 missing (trend / levels not the PC's)"
                                    if not pack else "the PC's day packs: every bar of Dec 3-9 (the complete history the decisions had)")}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    print("written", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
