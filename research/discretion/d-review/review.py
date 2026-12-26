"""d-review (night 12-23): autopsy of every real live / paper trade + the LIT journal replay trades.

RESEARCH ONLY. Reads trades and bars, writes trades_labeled.csv + review.json in this folder
  (real fills: both are in .gitignore and stay on this machine). Decides nothing.
  python -X utf8 research/discretion/d-review/review.py
Inputs: tools/web_public/trading/trades.json (live + paper rows, from tools/trading_export.py), data/lit_journal.jsonl
(120 LIT live-settings replay trades Jan 2 - Oct 14 2026), data/NQ_1m.csv (TradingView NQ1!, back-adjusted to NQH27:
live rows before 2026-12-11 00:00 ET are Z26 prices = bars - 276.75), data/VIX_1d.csv, data/news/events.csv.
No account ids: rows carry the lane nickname the public trades.json already uses.
"""
import csv, json, os, datetime as dt
from zoneinfo import ZoneInfo
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
HERE = os.path.dirname(os.path.abspath(__file__))
ET = ZoneInfo("America/New_York")
ROLL_T, ROLL_GAP = 1796965200, 276.75
PV = {"MNQ": 2.0}

b = pd.read_csv(os.path.join(ROOT, "data/NQ_1m.csv")).set_index("time").sort_index()
T = b.index.values
vix = pd.read_csv(os.path.join(ROOT, "data/VIX_1d.csv")).set_index("date")["close"]
ev = pd.read_csv(os.path.join(ROOT, "data/news/events.csv"))


def et(t):
    return dt.datetime.fromtimestamp(int(t), ET)


def ts(day, hm):
    y, m, d = map(int, day.split("-")); h, mi = map(int, hm.split(":"))
    return int(dt.datetime(y, m, d, h, mi, tzinfo=ET).timestamp())


def window(t0, t1):
    return b.loc[t0:t1]


def ctx(day, t_entry, side):
    d = dt.date.fromisoformat(day)
    prev = d - dt.timedelta(days=1)
    s0 = ts(prev.isoformat(), "18:00")
    while not len(window(s0, s0 + 3600 * 6)):  # Monday: session opened Sunday 18:00
        prev -= dt.timedelta(days=1); s0 = ts(prev.isoformat(), "18:00")
    s1 = ts(day, "16:59")
    sess = window(s0, s1)
    hi, lo = sess.high.max(), sess.low.min()
    cl = sess.close.iloc[-1]; op = sess.open.iloc[0]
    pos = (cl - lo) / (hi - lo) if hi > lo else 0.5
    if pos >= 0.8: dtype = "trend up"
    elif pos <= 0.2: dtype = "trend down"
    else: dtype = "two-sided"
    with_day = "with" if (dtype == "trend up" and side > 0) or (dtype == "trend down" and side < 0) else (
        "against" if dtype != "two-sided" else "-")
    on = window(s0, ts(day, "09:29"))
    on_rng = on.high.max() - on.low.min()
    # 14-day median of the full-session range for scale
    rngs = []
    dd = d
    for _ in range(30):
        dd -= dt.timedelta(days=1)
        w = window(ts((dd - dt.timedelta(days=1)).isoformat(), "18:00"), ts(dd.isoformat(), "16:59"))
        if len(w) > 300: rngs.append(w.high.max() - w.low.min())
        if len(rngs) >= 14: break
    med = float(pd.Series(rngs).median()) if rngs else float("nan")
    v = vix[vix.index < day]
    vx = float(v.iloc[-1]) if len(v) else float("nan")
    todays = ev[ev.date == day]
    news = "; ".join(f"{r.time_et} {r.event}" for r in todays.itertuples())
    near = ""
    for r in todays.itertuples():
        nt = ts(day, r.time_et)
        if -1800 <= t_entry - nt <= 3600 or 0 <= nt - t_entry <= 1800:
            near = f"{r.time_et} {r.event}"
    hm = et(t_entry).strftime("%H:%M")
    h = int(hm[:2]) + int(hm[3:]) / 60
    tb = ("Asia" if h >= 18 or h < 2 else "London 02-05" if h < 5 else "pre-NY 05-08" if h < 8
          else "NY open 08-10" if h < 10 else "NY 10-16")
    return dict(day_type=dtype, vs_day=with_day, day_range=round(hi - lo, 2), day_range_x_med=round((hi - lo) / med, 2) if med == med else "",
                overnight_range=round(on_rng, 2), vix=vx, news_day=news, news_near=near, time_bucket=tb, sess_open=op, sess_close=cl)


def path(t_entry, side, entry, stop, target, t_exit, off):
    """all prices in live terms; bars shifted by -off. returns excursions in R."""
    risk = abs(entry - stop)
    seg = window(t_entry, t_exit)
    day_end = ts(et(t_entry).strftime("%Y-%m-%d"), "16:00")
    if et(t_entry).hour >= 16: day_end += 86400
    rest = window(t_exit + 60, max(day_end, t_exit + 60))
    hi = lambda w: (w.high.max() - off) if len(w) else float("nan")
    lo = lambda w: (w.low.min() - off) if len(w) else float("nan")
    if side > 0:
        mfe = (hi(seg) - entry) / risk; mae = (entry - lo(seg)) / risk
    else:
        mfe = (entry - lo(seg)) / risk; mae = (hi(seg) - entry) / risk
    first15 = window(t_entry, min(t_entry + 15 * 60, t_exit))
    heat15 = ((entry - lo(first15)) if side > 0 else (hi(first15) - entry)) / risk
    # after exit: target reached? +2R reached? before what?
    after = dict(then_target=False, then_2R=False, then_target_t="", beyond_stop_R=0.0)
    if len(rest):
        r_hi, r_lo = rest.high - off, rest.low - off
        fav = r_hi if side > 0 else r_lo
        hit_t = rest.index[(fav >= target).values] if side > 0 else rest.index[(fav <= target).values]
        two = entry + side * 2 * risk
        hit2 = rest.index[(fav >= two).values] if side > 0 else rest.index[(fav <= two).values]
        after["then_target"] = bool(len(hit_t)); after["then_2R"] = bool(len(hit2))
        if len(hit_t): after["then_target_t"] = et(hit_t[0]).strftime("%H:%M")
        # how far beyond the stop price went (in R) before the target / 2R / day end
        stop_t_end = hit2[0] if len(hit2) else rest.index[-1]
        w = rest.loc[:stop_t_end]
        adv = (stop - (w.low.min() - off)) if side > 0 else ((w.high.max() - off) - stop)
        after["beyond_stop_R"] = round(max(adv, 0) / risk, 2)
    # rest-of-day best (from entry to 16:00) ignoring exit
    whole = window(t_entry, max(day_end, t_exit))
    best = ((hi(whole) - entry) if side > 0 else (entry - lo(whole))) / risk
    # first: target or stop, from entry, with no BE/cut
    stopped_first = None
    for tt, rw in whole.iterrows():
        h_, l_ = rw.high - off, rw.low - off
        hit_s = (l_ <= stop) if side > 0 else (h_ >= stop)
        hit_tg = (h_ >= target) if side > 0 else (l_ <= target)
        if hit_s or hit_tg:
            stopped_first = "stop" if hit_s else "target"; break
    return dict(mfe_R=round(mfe, 2), mae_R=round(mae, 2), heat15_R=round(heat15, 2), day_best_R=round(best, 2),
                raw_first=stopped_first or "neither", **after)


def label(r):
    # rule bug flags are set before this; order: rule bug > bad execution > bad context > luck/good
    if r["rule_bug"]:
        return "rule bug"
    if r["src"] != "backtest" and (r["entry_slip_R"] > 0.15 or r["exit_slip_R"] > 0.15 or r["exit"].startswith("HAND")
                                   or r.get("sig_entry_spread_pts", 0) and r["entry_slip_R"] > 0.1):
        return "bad execution"
    loss = r["R"] < -0.2
    hot = (r["vix"] >= 19 and r["vs_day"] == "against") or bool(r["news_near"]) or r["entry_hm"] == "09:30"
    if loss and hot:
        return "bad context"
    if loss or (r["exit"] == "BE" and r["then_target"]):
        return "good trade-bad luck"
    if r["R"] <= -0.2:
        return "good trade-bad luck"
    return "good trade-good result"


rows = []
tr = json.load(open(os.path.join(ROOT, "tools/web_public/trading/trades.json")))["trades"]
real = [x for x in tr if x["src"] in ("live", "paper")]
# model entry per signal: 1m bar open at the entry minute (5m bar open for ATLAS = same minute)
for x in real:
    t = x["t"]; side = 1 if x["side"] == "LONG" else -1
    off = ROLL_GAP if t < ROLL_T else 0.0
    t_m = t - t % 60
    model = float(b.loc[t_m, "open"]) - off if t_m in b.index else x["e"]
    risk = abs(x["e"] - x["s"])
    entry_slip = (x["e"] - model) * side  # + = paid more than the bar open
    k = x["k"]
    exit_slip = 0.0
    if k.startswith("STOP") and "MOVED" not in k and abs(x["x"] * 4 - round(x["x"] * 4)) < 1e-6:
        exit_slip = max(0.0, (x["s"] - x["x"]) * side)
    c = ctx(x["day"], t, side)
    p = path(t, side, x["e"], x["s"], x["tg"], x["xt"], off)
    synth = abs(x["x"] * 4 - round(x["x"] * 4)) > 1e-6  # not on the 0.25 tick: the ledger back-computed it from the booked $
    px_out = x["x"]
    if synth and k == "STOP": px_out = x["s"]
    elif synth and k == "TARGET": px_out = x["tg"]
    elif synth and k == "BE": px_out = x["e"]
    real_usd = (px_out - x["e"]) * side * x["q"] * PV["MNQ"] - x["q"] * 1.90  # est. from the fill to the order price, $1.90/micro
    rows.append(dict(src=x["src"], bot=x["bot"], member=x.get("m") or "LIT", lane=x.get("ak", "paper"), day=x["day"], entry_hm=x["hm"],
                     side=x["side"], qty=x["q"], entry=x["e"], model_entry=round(model, 2), stop=x["s"], target=x["tg"], exit_px=x["x"],
                     exit=k, R=x["r"], usd_booked=x["usd"], usd_from_fills=round(real_usd, 2), risk_pts=round(risk, 2),
                     entry_slip_pts=round(entry_slip, 2), entry_slip_R=round(entry_slip / risk, 3), exit_slip_pts=round(exit_slip, 2),
                     exit_slip_R=round(exit_slip / risk, 3), exit_synthetic=synth, usd_real_est=round(real_usd, 2), **c, **p, rule_bug=""))

# LIT journal replay trades (model fills): per-trade offset from the bar open at entry
for line in open(os.path.join(ROOT, "data/lit_journal.jsonl")):
    j = json.loads(line); t = j["entry_t"]; side = j["dir"]
    off = float(b.loc[t, "open"]) - j["entry_px"] if t in b.index else 0.0
    c = ctx(j["day"], t, side)
    p = path(t, side, j["entry_px"], j["stop_px"], j["target_px"], j["exit_t"], off)
    rows.append(dict(src="backtest", bot="LIT", member="LIT", lane="journal", day=j["day"], entry_hm=et(t).strftime("%H:%M"),
                     side=j["side"], qty=j["qty"], entry=j["entry_px"], model_entry=j["entry_px"], stop=j["stop_px"], target=j["target_px"],
                     exit_px=j["exit_px"], exit=j["exit"], R=j["r"], usd_booked=j["pnl"], usd_from_fills=j["pnl"], risk_pts=j["risk_pts"],
                     entry_slip_pts=0, entry_slip_R=0, exit_slip_pts=0, exit_slip_R=0, **c, **p, rule_bug="",
                     j_cause=j.get("cause") or "", j_mfe=j["mfe"], j_mae=j["mae"]))

# ---- rule-bug / booking checks (reported, never fixed) ----
for r in rows:
    if r["src"] == "backtest":
        continue
    notes = []
    if r.get("exit_synthetic"):
        notes.append("exit price is back-computed from the booked $ (model exit), not a fill")
    if abs(r["usd_real_est"] - r["usd_booked"]) > 15:
        notes.append(f"booked ${r['usd_booked']} vs about ${r['usd_real_est']} from this lane's fill to the order price")
    r["booking_gap"] = " | ".join(notes)
    if r["exit"].startswith("STOP (MOVED"):
        r["rule_bug"] = "stop moved off the rule's level (1 tick past the sweep) during the trade; rule says one stop, never moved except BE"
# same-signal siblings: entry spread across lanes
sig = {}
for r in rows:
    if r["src"] == "live":
        sig.setdefault((r["bot"], r["day"], r["entry_hm"]), []).append(r)
for k, lst in sig.items():
    es = [x["entry"] for x in lst]
    spread = max(es) - min(es)
    for x in lst:
        x["sig_lanes"] = len(lst); x["sig_entry_spread_pts"] = round(spread, 2)

# a booking gap is a dashboard/reporting bug; a STOP exit before the stop is a rule bug in the trade itself
for r in rows:
    r["label"] = label(r)

cols = ["src", "bot", "member", "lane", "day", "entry_hm", "time_bucket", "side", "qty", "entry", "model_entry", "entry_slip_pts", "entry_slip_R",
        "stop", "risk_pts", "target", "exit", "exit_px", "exit_slip_pts", "exit_slip_R", "R", "usd_booked", "usd_from_fills",
        "mfe_R", "mae_R", "heat15_R", "day_best_R", "raw_first", "then_target", "then_target_t", "then_2R", "beyond_stop_R",
        "day_type", "vs_day", "day_range", "day_range_x_med", "overnight_range", "vix", "news_day", "news_near",
        "sig_lanes", "sig_entry_spread_pts", "j_cause", "exit_synthetic", "usd_real_est", "booking_gap", "rule_bug", "label"]
with open(os.path.join(HERE, "trades_labeled.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, "") for k in cols})
json.dump(rows, open(os.path.join(HERE, "review.json"), "w"), indent=0, default=str)
print(len(rows), "rows")
