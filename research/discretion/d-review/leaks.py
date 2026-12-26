"""d-review leaks: $ per leak from trades_labeled.csv + history checks. RESEARCH ONLY.
  python -X utf8 research/discretion/d-review/leaks.py   (after review.py) -> leaks.json
"""
import json, os, datetime as dt
from zoneinfo import ZoneInfo
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
ET = ZoneInfo("America/New_York")
CSV = os.path.join(HERE, "trades_labeled.csv")   # real fills: kept on this machine only (.gitignore), never in the public repo
if not os.path.isfile(CSV):
    raise SystemExit("trades_labeled.csv is not here (real fills stay out of the public repo). Run review.py first; leaks.json keeps the last result.")
d = pd.read_csv(CSV)
real = d[d.src == "live"].copy()
out = {}

# L1 hand closes / moved stop on 12-04 S/R: what the plan (stop/target untouched) paid
h = real[(real.day == "2026-12-04")]
plan = ((h.target - h.entry) * h.qty * 2 - h.qty * 1.90).sum()
out["L1_hand_close_1204"] = dict(lanes=len(h), micros=int(h.qty.sum()), got=round(h.usd_real_est.sum(), 2), plan_paid=round(plan, 2),
                                  forfeited=round(plan - h.usd_real_est.sum(), 2), raw_first=list(h.raw_first.unique()),
                                  target_hit_at=list(h.then_target_t.dropna().unique()))
# other owner hand closes with evidence (research/aegis/forensics/real_vs_booked_2026-12-01_09.json, LIVEGAP.md):
# 11-30 MACD short ATLAS funded: hand close ~+$180 vs model STOP (-1.03R ~ -$126 booked difference +126.29 in LIVEGAP)
# 12-01 EMA long: hand closes +$662 / +$333 / +$335 = +$1,330 vs model BE (~$0)
out["L1_other_hand_closes"] = dict(nov30_gain_vs_model=126.29 + 180 - 0, dec01_gain_vs_model=1330.0,
                                   note="11-30: owner closed ~+$180 where the model stopped (LIVEGAP row: +$126.29 = the stop the model booked); 12-01: +$1,330 real vs ~$0 model BE")

# L2 ATLAS MACD shorts live vs longs
m = real[real.member == "MACD"]
out["L2_macd_live"] = {s: dict(n=int(len(g)), signals=int(g.day.nunique()), usd=round(g.usd_real_est.sum(), 2)) for s, g in m.groupby("side")}
# history: research/second/md_best.json (the MACD member's research trades, 2021-10 .. )
md = json.load(open(os.path.join(ROOT, "research/second/md_best.json")))["trades"]
mt = pd.DataFrame(md); mt["year"] = mt.day.str[:4]
mt["span"] = mt.day.map(lambda x: "2021-25" if x < "2026" else ("2026 H1" if x < "2026-07" else "2026 H2"))
def pf(s):
    w = s[s > 0].sum(); l = -s[s < 0].sum(); return round(w / l, 2) if l else None
tab = {}
for (sp, di), g in mt.groupby(["span", "dir"]):
    tab[f"{sp} {'long' if di > 0 else 'short'}"] = dict(n=len(g), net=round(g.pnl_usd.sum()), pf=pf(g.pnl_usd), avgR=round(g.r.mean(), 3))
out["L2_macd_history_by_side"] = tab
# shorts while NQ is above its 20-day average close (uptrend) vs below, all spans (daily closes from NQ_1d)
d1 = pd.read_csv(os.path.join(ROOT, "data/NQ_1d.csv"))
tcol = "time" if "time" in d1 else d1.columns[0]
d1["date"] = pd.to_datetime(d1[tcol], unit="s", errors="coerce").dt.strftime("%Y-%m-%d") if d1[tcol].dtype != object else d1[tcol]
d1["sma20"] = d1.close.rolling(20).mean(); d1["up"] = d1.close > d1.sma20
up = dict(zip(d1.date, d1.up.shift(1)))  # prior day's state, known before the session
mt["prior_up"] = mt.day.map(up)
tab2 = {}
for (sp, di, u), g in mt.groupby(["span", "dir", "prior_up"]):
    tab2[f"{sp} {'long' if di > 0 else 'short'} {'NQ above 20d avg' if u else 'below'}"] = dict(n=len(g), net=round(g.pnl_usd.sum()), pf=pf(g.pnl_usd))
out["L2_macd_side_x_trend"] = tab2

# L3 one signal on 3-5 lanes: $ of the copies beyond the first lane, per signal
rows = []
for (bot, day, hm), g in real.groupby(["bot", "day", "entry_hm"]):
    g = g.sort_values("usd_real_est")
    first = g.iloc[0].usd_real_est / g.iloc[0].qty  # per-micro of the signal
    micros = g.qty.sum()
    rows.append(dict(signal=f"{day} {hm} {g.member.iloc[0]} {g.side.iloc[0]}", lanes=len(g), micros=int(micros),
                     total=round(g.usd_real_est.sum(), 2), one_micro=round(first, 2), extra_beyond_one_micro=round(g.usd_real_est.sum() - first, 2)))
cp = pd.DataFrame(rows)
out["L3_copies"] = dict(per_signal=rows, extra_all=round(cp.extra_beyond_one_micro.sum(), 2),
                        extra_since_1209=round(cp[cp.signal >= "2026-12-09"].extra_beyond_one_micro.sum(), 2),
                        extra_1202_1204=round(cp[(cp.signal >= "2026-12-02") & (cp.signal < "2026-12-05")].extra_beyond_one_micro.sum(), 2))

# L4 LIT: stopped, then the target / +2R came the same day (first sweep was not the real one)
lit = d[(d.bot == "LIT")]
for src in ["live", "paper", "backtest"]:
    g = lit[(lit.src == src) & (lit.exit == "STOP")]
    hunted = g[g.then_2R]
    out[f"L4_lit_stop_then_2R_{src}"] = dict(stops=len(g), then_2R=len(hunted), then_target=int(g.then_target.sum()),
                                             usd=round((hunted.usd_real_est if src != "backtest" else hunted.usd_booked).sum(), 2),
                                             median_beyond_stop_R=float(hunted.beyond_stop_R.median()) if len(hunted) else None)

# L5 booking model $ (not fills) -> book drifts from the real balance -> sizing drift
lv = real.copy()
out["L5_booking"] = dict(booked=round(lv.usd_booked.sum(), 2), from_fills=round(lv.usd_real_est.sum(), 2),
                         rows_gap_over_15=int((abs(lv.usd_booked - lv.usd_real_est) > 15).sum()),
                         biggest=lv.assign(g=lv.usd_real_est - lv.usd_booked).sort_values("g").head(5)[["lane", "day", "entry_hm", "usd_booked", "usd_real_est"]].to_dict("records"),
                         known_extra_micro_1203=106.40, dec01_book_behind=1329.59)

# extra: BE exits, did the BE save or cost (raw_first = target means holding paid)
for src in ["live", "backtest"]:
    g = d[(d.src == src) & (d.exit == "BE")]
    out[f"X_be_{src}"] = dict(n=len(g), raw_first_target=int((g.raw_first == "target").sum()), raw_first_stop=int((g.raw_first == "stop").sum()))
# extra: execution: entry slippage $ (fill vs the bar open, + = worse)
e = real.assign(slip_usd=real.entry_slip_pts * real.qty * 2)
out["X_entry_slip"] = dict(worse_usd=round(e[e.slip_usd > 0].slip_usd.sum(), 2), better_usd=round(e[e.slip_usd < 0].slip_usd.sum(), 2))
# context buckets on real (live+paper) losses
rl = d[d.src.isin(["live", "paper"])]
out["X_context"] = {k: dict(n=len(g), usd=round(g.usd_real_est.sum(), 2)) for k, g in rl.groupby(rl.vix >= 19)}
out["X_labels"] = {f"{s}|{l}": int(n) for (s, l), n in d.groupby(["src", "label"]).size().items()}
out["X_labels_usd_real"] = {l: round(g.usd_real_est.sum(), 2) for l, g in d[d.src != "backtest"].groupby("label")}
json.dump(out, open(os.path.join(HERE, "leaks.json"), "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
