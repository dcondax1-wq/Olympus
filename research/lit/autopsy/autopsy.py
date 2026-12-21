"""LIT chart autopsy (owner 12-21: "Study the charts. Study what you're doing wrong. Study what's going right with lit.").

Paper research only. Read-only on the engine: runs LIT exactly as tools/refresh_backtests.lit() (live settings, VIX band
anchored like the stored book, today's back-adjusted bars), keeps each trade's candidate (swept levels, inducement, CISD),
tags every trade with plain measurable facts, compares sets, draws one chart per sampled setup.

    python research/lit/autopsy/autopsy.py tag      # -> research/lit/autopsy/tags.json (all trades) + stats.json
    python research/lit/autopsy/autopsy.py charts   # -> research/lit/autopsy/charts/<set>/<day>_<hm>.png
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import random
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "research", "lit", "autopsy")
ET = ZoneInfo("America/New_York")
FRESH = "2026-10-17"
H1 = ("2026-01-01", "2026-06-30")
PV = 2.0   # $ per point per micro

# ------------------------------------------------------------------------------------------------ collect
_S = {}


def collect():
    if _S:
        return _S
    from tools import export_backtest as EB
    from tools import lit_final as F
    from tools import refresh_backtests as RB
    from tools.quant import true_levels as TL
    from tools.lit_losses import idm_px
    bt = RB._load("research/lab/backtest_live.json")
    first = (bt.get("meta", {}).get("data") or {}).get("first_session") or bt["trades"][0]["day"]
    mode, off, known = RB.lit_anchor(bt.get("meta", {}))
    P, lm = TL.lit_params()
    M, C = F.market(P["ref"], P["extra_boxes"])
    T, sess = TL.run_lit(mode, first=first)
    cand = {(z["i"], z["dir"]): z for z in C}
    ctx_by_day = {str(x["date"]): x for x in M.ctx}
    f_off = TL.offset_fn(mode)
    recs = []
    for t in T:
        z = cand[(t["i"], t["dir"])]
        row = EB.lit_row(t, z, P, "LIT")
        row.pop("low", None)
        d = int(t["dir"])
        x = ctx_by_day.get(row["day"], {})
        band = None
        if x.get("vix_move") is not None:
            # the band the engine used (anchored 18:00 open), drawn in today's price space
            mv = float(x["vix"]) / 100.0 / math.sqrt(252) * float(x["open18"] - f_off(int(M.t[x["s"]]))) * float(P.get("vix_k") or 1)
            band = (x["open18"] - mv, x["open18"] + mv)
        ip = idm_px(M, z)
        recs.append({**row, "dir": d, "sw": {k: float(v) * d for k, v in (z.get("sw") or {}).items()},
                     "idm_px": None if ip is None else float(ip) * d, "sweep_t": int(M.t[z["sweep_i"]]),
                     "ext_t": int(M.t[z["ext_i"]]), "atr5": float(z["atr"]), "band": band, "ctx_vix": float(x.get("vix") or 0) or None,
                     "ctx": {k: (float(v) if isinstance(v, (int, float, np.floating)) and not isinstance(v, bool) else None)
                             for k, v in x.items() if k in ("open18", "pdh", "pdl", "pwh", "pwl", "s", "e")},
                     "boxes": {k: [float(v[0]), float(v[1])] for k, v in x.items()
                               if k in ("asia18", "asia20", "lon25", "lon23", "lon34") and isinstance(v, (tuple, list)) and len(v) >= 2},
                     "po3": {k: list(v) for k, v in (z.get("po3") or {}).items() if v is not None}})
    _S.update(M=M, recs=recs, sess=sess)
    return _S


# ------------------------------------------------------------------------------------------------ bars
def bars5():
    if "b5" not in _S:
        df = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
        _S["b5"] = df
    return _S["b5"]


def bars1():
    if "b1" not in _S:
        _S["b1"] = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"))
    return _S["b1"]


def htf():
    """1H / 4H (18:00-anchored) / daily (18:00 session) closes with EMAs, indexed by bar END time."""
    if "htf" in _S:
        return _S["htf"]
    df = bars5().copy()
    et = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert(ET)
    sh = et.dt.tz_localize(None) + pd.Timedelta(hours=6)          # 18:00 ET -> 00:00: date = trade day, 4H bins 18/22/02/06/10/14
    out = {}
    for nm, rule in (("1h", "1h"), ("4h", "4h")):
        key = sh.dt.floor(rule)
        g = df.groupby(key.values).agg(t=("time", "max"), c=("close", "last"))
        g["e20"] = g["c"].ewm(span=20, adjust=False).mean()
        g["e50"] = g["c"].ewm(span=50, adjust=False).mean()
        out[nm] = g.reset_index(drop=True)
    key = sh.dt.date
    g = df.groupby(key.values).agg(t=("time", "max"), o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"))
    g = g[g.index.map(lambda d: d.weekday() < 5)]
    g["e20"] = g["c"].ewm(span=20, adjust=False).mean()
    g["rng"] = g["h"] - g["l"]
    g["atr14"] = g["rng"].rolling(14).mean().shift(1)
    out["d"] = g
    _S["htf"] = out
    return out


def _last_before(g, t):
    i = int(np.searchsorted(g["t"].values, t, side="right")) - 1   # last bar whose end (last 5m bar open) is < entry
    return g.iloc[i - 1] if i >= 1 else None                      # the previous COMPLETED bar


# ------------------------------------------------------------------------------------------------ events
def news_days():
    df = pd.read_csv(os.path.join(ROOT, "data", "news", "events.csv"))
    out = {}
    for _, r in df.iterrows():
        e = str(r["event"]).upper()
        k = "CPI" if "CPI" in e else "FOMC" if "FOMC" in e else "NFP" if ("NFP" in e or "EMPLOYMENT" in e or "PAYROLL" in e) else None
        if k:
            out.setdefault(str(r["date"]), set()).add(k)
    return {d: sorted(v) for d, v in out.items()}


# ------------------------------------------------------------------------------------------------ tags
def path_after(r):
    """1m bars where present, else 5m, from entry to 16:00 ET of the trade day."""
    t0 = int(r["entry_t"])
    day = dt.date.fromisoformat(r["day"])
    t_end = int(dt.datetime.combine(day, dt.time(16, 0), ET).timestamp())
    b1 = bars1()
    if t0 >= int(b1["time"].iloc[0]):
        b = b1
    else:
        b = bars5()
    m = (b["time"].values >= t0) & (b["time"].values < t_end)
    return b[m]


def classify(r, news):
    H = htf()
    d = r["dir"]
    t0 = int(r["entry_t"])
    tags = {}
    # --- higher-timeframe trend (EMA20 vs EMA50 on the last completed bar; daily: prior close vs daily EMA20)
    for nm in ("1h", "4h"):
        b = _last_before(H[nm], t0)
        tr = 0 if b is None else (1 if b["e20"] > b["e50"] else -1)
        tags[f"with_{nm}"] = bool(tr == d)
    g = H["d"]
    day = dt.date.fromisoformat(r["day"])
    prev = g[g.index < day]
    if len(prev):
        p = prev.iloc[-1]
        tags["with_daily"] = bool((1 if p["c"] > p["e20"] else -1) == d)
        datr = float(p["atr14"]) if not np.isnan(p["atr14"]) else None
    else:
        tags["with_daily"] = None
        datr = None
    # --- premium / discount of the prior day's and prior week's range (long in discount / short in premium = "right side")
    cx = r["ctx"]
    e = r["entry"]

    def pd_side(lo, hi):
        if lo is None or hi is None or hi <= lo:
            return None
        pos = (e - lo) / (hi - lo)
        return bool((pos < 0.5) if d == 1 else (pos > 0.5)), round(pos, 2)
    a = pd_side(cx.get("pdl"), cx.get("pdh"))
    tags["pd_right_side"] = None if a is None else a[0]
    tags["pd_pos"] = None if a is None else a[1]
    w = pd_side(cx.get("pwl"), cx.get("pwh"))
    tags["pw_right_side"] = None if w is None else w[0]
    # --- what it swept
    sw = r["swept"]
    tags["swept_asia"] = any(s.startswith("asia") for s in sw)
    tags["swept_london"] = any(s.startswith("lon") for s in sw)
    tags["swept_pd"] = any(s[:3] in ("pdh", "pdl", "pwh", "pwl", "pmh", "pml") or s.startswith("pd") or s.startswith("pw") for s in sw)
    tags["swept_ny"] = any(s.startswith("ny") or s.startswith("pre") for s in sw)
    tags["buildup_only"] = all(s.startswith("bu_") for s in sw)
    tags["n_levels"] = len(sw)
    # --- opposing liquidity between entry and target (the nearest pool price must run through first)
    opp = []
    for k in ("pdh", "pdl", "pwh", "pwl", "open18"):
        v = cx.get(k)
        if v is not None:
            opp.append((k, v))
    for k, (lo, hi) in r["boxes"].items():
        opp += [(k + "_h", hi), (k + "_l", lo)]
    risk = r["risk_pts"]
    ahead = sorted(((v - e) * d, k) for k, v in opp if (v - e) * d > 0.25 * risk)
    if ahead:
        dist, nm = ahead[0]
        tags["first_liq_R"] = round(dist / risk, 2)
        tags["first_liq_name"] = nm
        tags["target_past_first_liq"] = bool(r["plan_rr"] > dist / risk)
    else:
        tags["first_liq_R"] = None
        tags["first_liq_name"] = None
        tags["target_past_first_liq"] = False
    # --- trade direction vs the overnight move (entry vs the 18:00 open)
    o18 = cx.get("open18")
    tags["with_overnight"] = None if o18 is None else bool((e - o18) * d > 0)
    # --- time of day
    et = dt.datetime.fromtimestamp(t0, ET)
    m = et.hour * 60 + et.minute
    tags["hm"] = et.strftime("%H:%M")
    tags["tod"] = ("asia" if m >= 1080 or m < 120 else "london 02-05" if m < 300 else "pre-NY 05-08" if m < 480
                   else "NY open 08-10" if m < 600 else "NY 10-16")
    # --- news
    nd = news.get(r["day"], [])
    tags["news"] = ",".join(nd) if nd else ""
    tags["news_day"] = bool(nd)
    # --- stop size
    tags["stop_pts"] = round(risk, 2)
    tags["stop_atr5"] = round(risk / r["atr5"], 2) if r["atr5"] else None
    tags["stop_datr"] = round(risk / datr, 3) if datr else None
    tags["target_R"] = r["plan_rr"]
    # --- what price did after entry (to 16:00)
    p = path_after(r)
    hi_d = (p["high"].values if d == 1 else -p["low"].values)
    lo_d = (p["low"].values if d == 1 else -p["high"].values)
    tgt_d, stop_d, ext_d = r["target"] * d, r["stop"] * d, r["sweep_ext"] * d
    hit_t = np.nonzero(hi_d >= tgt_d)[0]
    hit_s = np.nonzero(lo_d <= stop_d)[0]
    first_t = int(hit_t[0]) if len(hit_t) else None
    first_s = int(hit_s[0]) if len(hit_s) else None
    tags["tgt_before_stop_nomgmt"] = bool(first_t is not None and (first_s is None or first_t < first_s))
    tags["tgt_hit_by_16"] = first_t is not None
    tags["stopped_then_tgt"] = bool(first_s is not None and first_t is not None and first_t > first_s)
    tags["mfe_R_16"] = round(float((hi_d.max() - r["entry"] * d) / risk), 2) if len(p) else None
    tags["mae_R_16"] = round(float((r["entry"] * d - lo_d.min()) / risk), 2) if len(p) else None
    # sweep extreme taken out again within 30 min of entry (the stop hunted twice)
    w30 = p["time"].values < int(r["entry_t"]) + 1800
    tags["ext_retaken_30m"] = bool(len(p) and (lo_d[w30] < ext_d).any())
    # --- day regime: close location of the trade day (18:00 -> 16:00) in its range
    g2 = g[g.index == day]
    if len(g2):
        q = g2.iloc[0]
        clv = (q["c"] - q["l"]) / (q["h"] - q["l"]) if q["h"] > q["l"] else 0.5
        tags["day_clv"] = round(float(clv), 2)
        tags["trend_day"] = bool(clv > 0.8 or clv < 0.2)
        tags["day_with_trade"] = bool((clv > 0.5) == (d == 1))
        tags["day_range_datr"] = round(float(q["rng"] / datr), 2) if datr else None
    # --- engine's own power-of-3 alignment (open of the 1H / 4H / daily candle vs entry, from the candidate)
    for k in ("1h", "4h", "d", "wk"):
        v = r["po3"].get(k)
        if v:
            tags[f"po3_{k}"] = bool(v[0] == 1)
    tags["long"] = d == 1
    tags["vix"] = r["ctx_vix"]
    # 20-session move into the trade (prior close vs close 20 sessions earlier), direction-space, in daily ATRs
    if len(prev) > 21 and datr:
        mv = (float(prev.iloc[-1]["c"]) - float(prev.iloc[-21]["c"])) * d / datr
        tags["month_move_datr"] = round(mv, 2)
        tags["with_month"] = bool(mv > 0)
    tags["disp_atr"] = round(float(r["disp"]), 2)
    tags["depth_atr"] = round(float(r["depth_atr"]), 2)
    tags["idm_n"] = r["idm_n"]
    tags["how"] = r["how"]
    tags["vix_band_R"] = r["plan_rr"]
    return tags


def outcome(r):
    if r["exit"] == "TARGET" or r["r"] >= 0.5:
        return "win"
    if r["r"] <= -0.25:
        return "loss"
    return "flat"


# ------------------------------------------------------------------------------------------------ live trades
def live_trades():
    d = json.load(open(os.path.join(ROOT, "tools", "web_public", "trading", "trades.json"), encoding="utf-8"))
    out = {}
    for t in d["trades"]:
        if t.get("bot") == "LIT" and t.get("src") == "live":
            k = (t["day"], t["hm"])
            o = out.setdefault(k, {"day": t["day"], "hm": t["hm"], "side": t["side"], "k": t["k"], "usd": 0.0, "n_acct": 0, "r": t["r"]})
            o["usd"] = round(o["usd"] + float(t["usd"]), 2)
            o["n_acct"] += 1
    return out


# ------------------------------------------------------------------------------------------------ stats
def fisher_two_sided(a, b, c, d):
    """2x2 [[a,b],[c,d]] Fisher exact, two-sided (sum of tables as or less likely)."""
    n1, n2, k = a + b, c + d, a + c
    N = n1 + n2

    def pr(x):
        return math.comb(n1, x) * math.comb(n2, k - x) / math.comb(N, k)
    p0 = pr(a)
    lo, hi = max(0, k - n2), min(k, n1)
    return min(1.0, sum(pr(x) for x in range(lo, hi + 1) if pr(x) <= p0 * (1 + 1e-9)))


def binom_two_sided(k, n, p):
    if n == 0:
        return 1.0
    pk = math.comb(n, k) * p ** k * (1 - p) ** (n - k)
    return min(1.0, sum(math.comb(n, x) * p ** x * (1 - p) ** (n - x) for x in range(n + 1)
                        if math.comb(n, x) * p ** x * (1 - p) ** (n - x) <= pk * (1 + 1e-9)))


BIN = [("with_1h", "with the 1H trend (EMA20>50)"), ("with_4h", "with the 4H trend"), ("with_daily", "with the daily trend (close vs EMA20)"),
       ("pd_right_side", "long in discount / short in premium of PD range"), ("pw_right_side", "right side of the prior WEEK range"),
       ("with_overnight", "with the overnight move (vs 18:00 open)"), ("swept_asia", "swept an Asia high/low"),
       ("swept_london", "swept a London high/low"), ("swept_pd", "swept a PD/PW level"), ("buildup_only", "swept only equal highs/lows"),
       ("target_past_first_liq", "target sits past the first opposing pool"), ("news_day", "CPI/FOMC/NFP day"),
       ("tgt_before_stop_nomgmt", "target hit before stop by 16:00 (no BE/cut)"), ("stopped_then_tgt", "stop hit, THEN target (right idea, wrong stop)"),
       ("ext_retaken_30m", "sweep extreme retaken within 30 min"), ("trend_day", "trend day (close in top/bottom 20%)"),
       ("day_with_trade", "day closed in the trade's direction"), ("po3_d", "daily open on the right side (engine po3)"),
       ("how", "high/low-of-week window"), ("long", "long trade"), ("with_month", "with the 20-session move")]
NUM = [("stop_pts", "stop (pts)"), ("stop_atr5", "stop (5m ATR)"), ("stop_datr", "stop (daily ATR)"), ("target_R", "target (R)"),
       ("first_liq_R", "first opposing pool (R)"), ("disp_atr", "displacement (ATR)"), ("depth_atr", "sweep depth (ATR)"),
       ("mfe_R_16", "best move by 16:00 (R)"), ("day_range_datr", "day range / daily ATR"), ("vix", "VIX"),
       ("month_move_datr", "20-session move in trade dir (daily ATR)")]


def stats(recs):
    S = {"streak": [r for r in recs if r["day"] >= FRESH],
         "h1_win": [r for r in recs if H1[0] <= r["day"] <= H1[1] and r["out"] == "win"],
         "h1_loss": [r for r in recs if H1[0] <= r["day"] <= H1[1] and r["out"] == "loss"],
         "h1_all": [r for r in recs if H1[0] <= r["day"] <= H1[1]],
         "h2_jul_oct": [r for r in recs if "2026-07-01" <= r["day"] < FRESH],
         "y2026_pre": [r for r in recs if "2026-01-01" <= r["day"] < FRESH],
         "y2126": [r for r in recs if r["day"] < "2026-01-01"],
         "y2126_win": [r for r in recs if r["day"] < "2026-01-01" and r["out"] == "win"],
         "y2126_loss": [r for r in recs if r["day"] < "2026-01-01" and r["out"] == "loss"]}
    out = {"n": {k: len(v) for k, v in S.items()}, "bin": [], "num": []}
    for key, label in BIN:
        row = {"key": key, "label": label}
        for k, v in S.items():
            vals = [r["tags"].get(key) for r in v if r["tags"].get(key) is not None]
            row[k] = [sum(1 for x in vals if x), len(vals)]
        s_k, s_n = row["streak"]
        b_k, b_n = row["y2026_pre"]
        row["p_streak_vs_2026"] = round(binom_two_sided(s_k, s_n, b_k / b_n), 4) if b_n and 0 < b_k < b_n else None
        w, l = row["h1_win"], row["h1_loss"]
        row["p_h1_win_vs_loss"] = round(fisher_two_sided(w[0], w[1] - w[0], l[0], l[1] - l[0]), 4)
        w, l = row["y2126_win"], row["y2126_loss"]
        row["p_2125_win_vs_loss"] = round(fisher_two_sided(w[0], w[1] - w[0], l[0], l[1] - l[0]), 4)
        out["bin"].append(row)
    rng = random.Random(1221)
    for key, label in NUM:
        row = {"key": key, "label": label}
        for k, v in S.items():
            vals = [r["tags"].get(key) for r in v if r["tags"].get(key) is not None]
            row[k] = round(float(np.median(vals)), 2) if vals else None
        # permutation p: streak median vs random 13-trade draws from 2026 pre-fresh
        a = [r["tags"].get(key) for r in S["streak"] if r["tags"].get(key) is not None]
        pool = [r["tags"].get(key) for r in S["y2026_pre"] if r["tags"].get(key) is not None]
        if a and pool:
            m0 = np.median(a)
            c0 = np.median(pool)
            draws = [np.median(rng.sample(pool, len(a))) for _ in range(5000)]
            row["p_streak_perm"] = round(sum(1 for x in draws if abs(x - c0) >= abs(m0 - c0)) / len(draws), 4)
        out["num"].append(row)
    # categorical: time of day, first pool name
    for key in ("tod",):
        tab = {}
        for k in ("streak", "h1_win", "h1_loss", "y2026_pre", "y2126"):
            c = {}
            for r in S[k]:
                c[r["tags"][key]] = c.get(r["tags"][key], 0) + 1
            tab[k] = c
        out[key] = tab
    # within 2026 pre-fresh: does each tag predict R?  (mean R with / without)
    for row in out["bin"]:
        v = S["y2026_pre"]
        yes = [r["r"] for r in v if row["key"] in r["tags"] and r["tags"][row["key"]] is True]
        no = [r["r"] for r in v if row["key"] in r["tags"] and r["tags"][row["key"]] is False]
        row["2026_meanR_yes_no"] = [round(float(np.mean(yes)), 2) if yes else None, round(float(np.mean(no)), 2) if no else None]
        v = S["y2126"]
        yes = [r["r"] for r in v if row["key"] in r["tags"] and r["tags"][row["key"]] is True]
        no = [r["r"] for r in v if row["key"] in r["tags"] and r["tags"][row["key"]] is False]
        row["2125_meanR_yes_no"] = [round(float(np.mean(yes)), 2) if yes else None, round(float(np.mean(no)), 2) if no else None]
    return out


def pick_sets(recs):
    rng = random.Random(1221)
    h1 = [r for r in recs if H1[0] <= r["day"] <= H1[1]]
    win = sorted([r for r in h1 if r["out"] == "win"], key=lambda r: -r["r"])[:20]
    loss = rng.sample([r for r in h1 if r["out"] == "loss"], 20)
    old = rng.sample([r for r in recs if r["day"] < "2026-01-01"], 20)
    streak = [r for r in recs if r["day"] >= FRESH]
    return {"streak": streak, "h1_winners": sorted(win, key=lambda r: r["entry_t"]),
            "h1_losers": sorted(loss, key=lambda r: r["entry_t"]), "y2021_25": sorted(old, key=lambda r: r["entry_t"])}


def tag():
    S = collect()
    news = news_days()
    live = live_trades()
    recs = []
    for r in S["recs"]:
        r = dict(r)
        r["out"] = outcome(r)
        r["tags"] = classify(r, news)
        lv = live.get((r["day"], r["tags"]["hm"]))
        r["live"] = lv
        recs.append(r)
    st = stats(recs)
    sets = pick_sets(recs)
    for nm, v in sets.items():
        for r in v:
            r.setdefault("sets", []).append(nm)
    unmatched = [v for k, v in live.items() if not any(r["day"] == k[0] and r["tags"]["hm"] == k[1] for r in recs)]
    json.dump({"data_to": S["sess"][-1], "n": len(recs), "live_unmatched": unmatched, "recs": recs},
              open(os.path.join(OUT, "tags.json"), "w"), default=lambda o: o.item() if hasattr(o, "item") else str(o))
    json.dump(st, open(os.path.join(OUT, "stats.json"), "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print("tagged", len(recs), "unmatched live", unmatched)
    for row in st["bin"]:
        print(f"{row['label'][:46]:46s} streak {row['streak']} 26pre {row['y2026_pre']} p={row['p_streak_vs_2026']}  "
              f"H1 win {row['h1_win']} loss {row['h1_loss']} p={row['p_h1_win_vs_loss']}  21-25 win {row['y2126_win']} loss {row['y2126_loss']} p={row['p_2125_win_vs_loss']}  "
              f"meanR26 {row['2026_meanR_yes_no']} 21-25 {row['2125_meanR_yes_no']}")
    for row in st["num"]:
        print(f"{row['label']:28s} streak {row['streak']} h1win {row['h1_win']} h1loss {row['h1_loss']} 26pre {row['y2026_pre']} 21-25 {row['y2126']} p={row.get('p_streak_perm')}")
    print(json.dumps(st["tod"]))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "tag"
    if cmd == "tag":
        tag()
    elif cmd == "charts":
        import charts  # noqa: F401  (python research/lit/autopsy/charts.py)
        charts.main()
