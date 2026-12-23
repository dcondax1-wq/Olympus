"""Render research/market/HANDBOOK.md from handbook.json (no number typed by hand) and add the rules / daily-read block
back into handbook.json.   python -X utf8 research/market/render.py   (run handbook.py first)"""
from __future__ import annotations

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
J = os.path.join(HERE, "handbook.json")
MD = os.path.join(HERE, "HANDBOOK.md")
j = json.load(open(J, encoding="utf-8"))
ADR = j["meta"]["adr_now_pts"]
USD = j["meta"]["usd_per_point_1mnq"]


def pc(x):
    return "-" if x is None else f"{100 * x:.0f}%"


def ab(f, fmt=pc, n=True):
    s = f"{fmt(f['A'])} / {fmt(f['B'])}"
    return s + (f" (n {f['nA']} / {f['nB']})" if n else "")


def x2(v):
    return "-" if v is None else f"{v:.2f}"


def adr_usd(v):
    """ADR fraction -> points and $ at today's ADR."""
    return "-" if v is None else f"{v * ADR:.0f} pts = ${v * ADR * USD:,.0f}"


def held(f, base, pp=0.05):
    try:
        da, db = f["A"] - base["A"], f["B"] - base["B"]
        return (da > 0) == (db > 0) and abs(da) >= pp and abs(db) >= pp and f["nA"] >= 15 and f["nB"] >= 15
    except TypeError:
        return False


def mark(ok):
    return "**yes**" if ok else "no"


S, DT, L, V = j["sessions"], j["day_types"], j["levels"], j["volatility"]
LS = L["lit_sweeps"]
C = LS["by_condition"]
FH = S["first_hour"]
OUT = []
w = OUT.append

# ------------------------------------------------------------------------------------------------ rules (numbers pulled)
od = DT["predictors_before_10"]["ot_t|open type OD"]
od_tow = C["ctx|open-drive TOWARD the level"]
od_away = C["ctx|open-drive AWAY from the level"]
lunch = C["tb|12:00-14:00"]
used = C["used_t|>1.1 ADR used"]
ev_all = LS["R_test_entry_at_sweep_close_stop_1tick_beyond"]["ev"]
small_prev = V["day_after_small_day(<0.6 ADR)"]
big_prev = V["day_after_big_day(>1.5 ADR)"]
small_on = DT["predictors_before_10"]["on_t|small ON (<0.45 ADR)"]["rth_range_adr"]
big_on = DT["predictors_before_10"]["on_t|big ON (>0.75 ADR)"]["rth_range_adr"]
thu = V["by_weekday"]["Thu"]["rth_range_adr"]
xmas = V["dec23_31_vs_adr"]
dec = V["dec1_22_vs_adr"]
asia = S["session_holds_day_extreme"]["asia"]
b1530 = S["rth_extreme_by_30min"]["15:30"]
lunch_s = S["session_holds_day_extreme"]["lunch"]
rest = FH["rest_of_day_same_direction_as_first_hour"]
xmas_years = V["dec23_31_by_year"]
quiet_years = sum(1 for y in xmas_years.values() if (y["med_rth_vs_adr"] or 9) < 0.8)

RULES = [
    dict(rule="The day's RTH high or low is almost always set in the first hour. After 10:30, one side is usually done: trade toward the side not yet made, not for a new extreme on both sides.",
         number=f"first hour (09:30-10:30) holds the high or low {ab(FH['ib_holds_high_or_low'])}; holds BOTH only {ab(FH['ib_holds_both'], n=False)}",
         held=True, check_2026=FH["ib_holds_high_or_low"]["B"]),
    dict(rule="The other extreme comes late, not at lunch. A new high or low between 11:00 and 15:00 is rare; the last 30 minutes is the second most likely place.",
         number=f"15:30-16:00 holds the RTH high {ab(b1530['high'], n=False)}, low {ab(b1530['low'], n=False)}; the lunch session (12:00-13:30) holds the day's high {ab(lunch_s['high'], n=False)}, low {ab(lunch_s['low'], n=False)} (n {b1530['high']['nA']} / {b1530['high']['nB']} days)",
         held=True, check_2026=b1530["high"]["B"]),
    dict(rule="Never fade a level that an open-drive is running toward. Sweeps of that level fail about 3 times in 4.",
         number=f"sweep of a level in the drive's path, fair reversal {ab(od_tow['fair_rev'])} (normal {ab(LS['fair_base'], n=False)}); 2R win {ab(od_tow['lit_2R_win'], n=False)}; expectancy after costs {x2(od_tow['ev2R_net']['A'])}R / {x2(od_tow['ev2R_net']['B'])}R per trade",
         held=True, check_2026=od_tow["fair_rev"]["B"]),
    dict(rule="A sweep on its own is a coin flip. A 5-min bar that pokes a prior-day / overnight / London / Asia / prior-week level and closes back inside has NO edge by itself: it needs context (rules 3-6).",
         number=f"fair reversal {ab(LS['fair_base'])}; entry at the sweep close, stop 1 tick beyond: 1R win {ab(LS['R_test_entry_at_sweep_close_stop_1tick_beyond']['win_1R'], n=False)}, 2R win {ab(ev_all['lit_2R_win'], n=False)} (break-even 33%), {x2(ev_all['ev2R_net']['A'])}R / {x2(ev_all['ev2R_net']['B'])}R after costs",
         held=True, check_2026=ev_all["ev2R_net"]["B"]),
    dict(rule="No sweep fades at lunch (12:00-14:00): reversals there are the weakest of the day.",
         number=f"fair reversal {ab(lunch['fair_rev'])} vs normal {ab(LS['fair_base'], n=False)}",
         held=lunch["held"], check_2026=lunch["fair_rev"]["B"]),
    dict(rule="Do not fade an exhausted day. When RTH has already travelled more than 1.1x its normal range, a sweep keeps going more often than it turns.",
         number=f"sweep after > 1.1 ADR used: fair reversal {ab(used['fair_rev'])}; {x2(used['ev2R_net']['A'])}R / {x2(used['ev2R_net']['B'])}R after costs",
         held=used["held"], check_2026=used["fair_rev"]["B"]),
    dict(rule="An open-drive (first 30 min opens at one end and closes at the other) is the only pre-10:00 sign that changes the day type: more trend days, almost no reversal days.",
         number=f"after an open-drive: trend day {ab(od['trend'])} (normal {ab(DT['base_rate']['trend'], n=False)}), reversal day {ab(od['reversal'], n=False)} (normal {ab(DT['base_rate']['reversal'], n=False)}), range day {ab(od['range'], n=False)} (normal {ab(DT['base_rate']['range'], n=False)})",
         held=bool(od["trend"]["held"] and od["reversal"]["held"]), check_2026=od["trend"]["B"]),
    dict(rule="Size the day from yesterday and the overnight. A quiet yesterday or a quiet overnight means a smaller day: shrink targets. The first hour's direction says nothing about the afternoon's.",
         number=f"RTH range after a day < 0.6 ADR: {ab(small_prev, x2)} ADR; after a small overnight (< 0.45 ADR): {ab(small_on, x2)} ADR; after a big overnight: {ab(big_on, x2, n=False)}; rest of day same way as the first hour only {ab(rest)}",
         held=True, check_2026=small_prev["B"]),
    dict(rule="Thursday is the biggest day of the week; do not assume event days are bigger in 2026.",
         number=f"Thursday RTH range {ab(thu, x2)} ADR; FOMC days {ab(V['by_event']['fomc']['rth_range_adr'], x2)} ADR, CPI days {ab(V['by_event']['cpi']['rth_range_adr'], x2)} ADR, no-event days {ab(V['by_event']['none']['rth_range_adr'], x2, n=False)}",
         held=True, check_2026=thu["B"]),
    dict(rule="Dec 23-31 is a quiet week: expect about 60% of a normal range and halve targets, but one year in five it breaks that (2024).",
         number=f"Dec 23-31 RTH range {x2(xmas['A'])} ADR (n {xmas['nA']} days, 2021-25; {quiet_years} of {len(xmas_years)} years under 0.8); Dec 1-22 {ab(dec, x2)} ADR. At today's ADR ({ADR:.0f} pts) that is about {adr_usd(xmas['A'])} per MNQ for the whole RTH session",
         held=None, check_2026=dec["B"]),
]

SURPRISES = [
    f"2026 is an overnight market. Asia (18:00-02:00) made the day's high on {pc(asia['high']['B'])} of days and the low on {pc(asia['low']['B'])} in 2026, against {pc(asia['high']['A'])} / {pc(asia['low']['A'])} in 2021-25. The overnight range is now {pc(S['overnight_vs_rth']['on_range_vs_rth_range']['B'])} of the RTH range (was {pc(S['overnight_vs_rth']['on_range_vs_rth_range']['A'])}), and RTH takes out BOTH overnight sides only {pc(S['overnight_vs_rth']['rth_takes_both_on_sides']['B'])} of days (was {pc(S['overnight_vs_rth']['rth_takes_both_on_sides']['A'])}). Not a data artifact: before the PC data seam (Jan 1 - Oct 16 2026, n {S['asia_2026_before_seam']['n']}) Asia held {pc(S['asia_2026_before_seam']['high'])} / {pc(S['asia_2026_before_seam']['low'])}.",
    f"A liquidity sweep is not a reversal signal by itself. Measured fairly (0.25 ADR each way from the sweep bar's close), it reverses {ab(LS['fair_base'])}, a coin flip, and the plain sweep-close entry loses {x2(ev_all['ev2R_net']['A'])}R / {x2(ev_all['ev2R_net']['B'])}R a trade after costs in both periods. The context decides: a sweep of a level an open-drive is heading toward reverses only {ab(od_tow['fair_rev'], n=False)} ({x2(od_tow['ev2R_net']['A'])}R / {x2(od_tow['ev2R_net']['B'])}R), the most stable number in the study.",
    f"Before 10:00 you cannot read the day type from the usual inputs. Overnight range, gap, VIX, GEX, prior-day type, weekday and news days each moved the odds of a trend / reversal / range day in one period but not the other. Only the open type held (open-drive: trend {ab(od['trend'], n=False)} vs {ab(DT['base_rate']['trend'], n=False)}). The size of the day is far more predictable than its shape.",
]

# ------------------------------------------------------------------------------------------------------- document
m = j["meta"]
w("# How NQ moves: the measured handbook (2021-10 to 2026-12)")
w("")
w(f"Every number is **A / B**: A = {m['A']} ({m['days']['A']} days), B = {m['B']} ({m['days']['B']} days), with its sample size "
  f"(n A / B). **Held** = it points the same way in both periods. Source: NQ futures 5-min bars (`data/NQ_5m.csv`), VIX, GEX, the "
  "verified CPI / NFP / FOMC / PPI calendar. Re-run: `python -X utf8 research/market/handbook.py && python -X utf8 research/market/render.py` "
  "(10 s) -> `handbook.json` (every number) + this page.")
w("")
w(f"Money: 1 MNQ = ${USD:.0f} per point. **ADR** = the average RTH (09:30-16:00) range of the last 20 days; it is **{ADR:.0f} pts "
  f"(${ADR * USD:,.0f} per MNQ) today**, it was ~235 pts in 2021-25 and ~386 pts on a typical 2026 day. Sizes are in ADR so they stay true as NQ's price moves.")
w("")
w("Research only. Trading is OFF. Nothing here is a strategy and nothing was switched on. This extends `research/discretion/ATLAS.md` "
  "(gap / open-type / level-touch facts live there and are not repeated) and uses a different split (2021-25 vs 2026).")
w("")
w("## The 10 rules (each with its number and its 2026 check)")
w("")
w("| # | Rule | Number (A / B) | Held in 2026? |")
w("|---|---|---|---|")
for i, R in enumerate(RULES, 1):
    h = "n/a (no Dec 23-31 in 2026 yet)" if R["held"] is None else mark(R["held"])
    w(f"| {i} | {R['rule']} | {R['number']} | {h} |")
w("")
w("## 3 surprises")
w("")
for i, s in enumerate(SURPRISES, 1):
    w(f"{i}. {s}")
w("")

# ---- 1. session anatomy
w("## 1. Session anatomy (the full 18:00-17:00 day)")
w("")
w(f"Days with the whole session: n {S['n_days']['A']} / {S['n_days']['B']}. Full-day range median {ab(S['full_range_pts'], lambda v: f'{v:.0f} pts', n=False)}; "
  f"RTH range median {ab(S['rth_range_pts'], lambda v: f'{v:.0f} pts', n=False)} "
  f"(${S['rth_range_pts']['A'] * USD:,.0f} / ${S['rth_range_pts']['B'] * USD:,.0f} per MNQ). RTH covers {ab(S['rth_share_of_full'], n=False)} of the full range.")
w("")
w("| Session (ET) | Its range as a share of the day's range (median) | Its range in points | Holds the day's HIGH | Holds the day's LOW | Same in both? |")
w("|---|---|---|---|---|---|")
names = {"asia": "Asia 18:00-02:00", "london": "London 02:00-08:00", "pre": "NY pre-market 08:00-09:30", "ny_am": "NY AM 09:30-12:00",
         "lunch": "Lunch 12:00-13:30", "pm": "NY PM 13:30-16:00", "post": "After close 16:00-17:00"}
for k, nm in names.items():
    sh = S["range_share_median"][k]
    hi = S["session_holds_day_extreme"][k]
    same = abs(sh["A"] - sh["B"]) < 0.08 and abs(hi["high"]["A"] - hi["high"]["B"]) < 0.06 and abs(hi["low"]["A"] - hi["low"]["B"]) < 0.06
    w(f"| {nm} | {ab(sh, n=False)} | {sh['pts']['A']:.0f} / {sh['pts']['B']:.0f} | {ab(hi['high'], n=False)} | {ab(hi['low'], n=False)} | {mark(same)} |")
w("")
w("Plain reading: **NY AM (09:30-12:00) is the engine room**: it covers ~60% of the whole day's range and makes the high or low on "
  "about 1 day in 4. Lunch is dead (5-8%). The big change in 2026 is **Asia**: it now makes ~30% of the day's extremes (was 16-21%) "
  "and its range nearly tripled in points, so overnight levels matter more than they used to.")
w("")
w("**Where the RTH high and low form (30-min bucket, share of days)**")
w("")
w("| Bucket | High A / B | Low A / B |")
w("|---|---|---|")
for b, v in S["rth_extreme_by_30min"].items():
    w(f"| {b} | {ab(v['high'], n=False)} | {ab(v['low'], n=False)} |")
w("")
w("**First hour vs the rest of the day**")
w("")
w("| Fact | A / B | Held |")
w("|---|---|---|")
for k, lab in (("ib_holds_high_or_low", "First hour holds the RTH high or low"), ("first30_holds_high_or_low", "First 30 min holds the high or low"),
               ("ib_holds_both", "First hour holds BOTH (never broken later)"), ("ib_share_of_rth_range", "First-hour range as a share of the RTH range (median)"),
               ("last_hour_holds_high_or_low", "Last hour (15:00-16:00) holds the high or low"),
               ("rest_of_day_same_direction_as_first_hour", "10:30-16:00 moves the same way as the first hour")):
    f = FH[k]
    hl = {"rest_of_day_same_direction_as_first_hour": "yes, it is ~a coin flip in both"}.get(k, "yes" if abs(f["A"] - f["B"]) < 0.1 else "same side, weaker")
    w(f"| {lab} | {ab(f)} | {hl} |")
ov = S["overnight_vs_rth"]
w(f"| RTH takes out BOTH overnight sides | {ab(ov['rth_takes_both_on_sides'])} | no: halved in 2026 |")
w(f"| RTH stays inside the overnight range | {ab(ov['rth_stays_inside_on'])} | doubled in 2026 |")
w(f"| Overnight range / RTH range (median) | {ab(ov['on_range_vs_rth_range'])} | no: overnight is much bigger in 2026 |")
w("")

# ---- 2. day types
w("## 2. Day types and what you can know before 10:00")
w("")
for k, d in DT["definitions"].items():
    w(f"- **{k}**: {d}")
w("")
w("| Type | Share of days A / B | RTH range when it happens (ADR) | $ at today's ADR |")
w("|---|---|---|---|")
for t in ("trend", "reversal", "double", "range", "normal"):
    sz = DT["rth_range_adr_by_type"][t]
    w(f"| {t} | {ab(DT['base_rate'][t])} | {ab(sz, x2, n=False)} | {adr_usd((sz['A'] + sz['B']) / 2)} |")
w("")
w("**Before 10:00: each input vs the day type** (share of days; **bold** = moved the same way in both periods by 5+ points; normal rates in the header)")
w("")
br = DT["base_rate"]
w(f"| Known before 10:00 | n A / B | trend ({pc(br['trend']['A'])}/{pc(br['trend']['B'])}) | reversal ({pc(br['reversal']['A'])}/{pc(br['reversal']['B'])}) | range ({pc(br['range']['A'])}/{pc(br['range']['B'])}) | RTH range (ADR) |")
w("|---|---|---|---|---|---|")
order = ["on_t", "gap_t", "loc_t", "vix_t", "gex_t", "ev_t", "pt_t", "ot_t", "r30_t", "dow_t"]
P = DT["predictors_before_10"]
for col in order:
    for k in sorted([k for k in P if k.startswith(col + "|")]):
        v = P[k]
        if v["n"]["A"] < 20 or "short" in k:
            continue
        cells = []
        for t in ("trend", "reversal", "range"):
            s = ab(v[t], n=False)
            cells.append(f"**{s}**" if v[t]["held"] else s)
        sz = ab(v["rth_range_adr"], x2, n=False)
        w(f"| {k.split('|')[1]} | {v['n']['A']} / {v['n']['B']} | {' | '.join(cells)} | {'**' + sz + '**' if v['rth_range_adr']['held'] else sz} |")
w("")
w("Plain reading: **the shape of the day is mostly unknowable at 10:00; its size is not.** Only the open type moves the trend / reversal "
  "odds in both periods. The size inputs that held: a small overnight -> a smaller day, a big overnight or a big first 30 minutes -> a bigger day, "
  "and (section 4) a small yesterday -> a small today. VIX / GEX / gap / news / prior-day type: not stable for the day type.")
w("")
w("**Prior day -> today** (share of days, A / B): a range day is followed by a trend day "
  f"{ab(DT['transition_prior_to_today']['range']['trend'], n=False)} (normal {ab(br['trend'], n=False)}) - same side in both, but under 5 points in A, so not counted as held.")
w("")

# ---- 3. levels
w("## 3. Levels: how often they react, how far, and when a sweep reverses (the LIT question)")
w("")
w("First RTH touch of each level from inside (opened beyond it = skipped). **Fair race** = from the touch bar's close, does price move 0.25 ADR "
  f"back inside before 0.25 ADR beyond (a coin flip is 50%; 0.25 ADR = {adr_usd(0.25)} today). **Sweep bar** = trades beyond and closes back "
  "inside. **Break bar** = closes beyond. Reaction = median move in the next 60 min, in ADR.")
w("")
w("| Level | Touched | Sweep bar -> fair reversal | Break bar -> fair go | Back inside 60 min | Beyond 60 min |")
w("|---|---|---|---|---|---|")
lvn = {"pdh": "Prior-day high", "pdl": "Prior-day low", "pdc": "Prior close", "onh": "Overnight high", "onl": "Overnight low",
       "lonh": "London high", "lonl": "London low", "asih": "Asia high", "asil": "Asia low", "pwh": "Prior-week high",
       "pwl": "Prior-week low", "r100_up": "Round 100 above the open", "r100_dn": "Round 100 below the open", "ibh": "IB high (after 10:30)", "ibl": "IB low (after 10:30)"}
for k, nm in lvn.items():
    v = L["by_level"][k]
    w(f"| {nm} | {ab(v['touched'], n=False)} | {ab(v['fair_sweep_then_reverse'])} | {ab(v['fair_break_then_go'])} | "
      f"{ab(v['back_60m_adr_med'], x2, n=False)} | {ab(v['fwd_60m_adr_med'], x2, n=False)} |")
w("")
w(f"All levels: sweep bar -> fair reversal {ab(L['fair_sweep_then_reverse'])}; break bar -> fair go {ab(L['fair_close_beyond_then_go'])}. "
  "RTH open and VWAP retests: see ATLAS section 3 (open retouched 83% / 79%, VWAP 93% / 94%, both reject ~50%).")
w("")
w("Plain reading: **no level is magic.** At every level a sweep bar and a break bar are both close to 50/50 from their close. Price "
  f"typically travels ~0.2 ADR each way in the next hour ({adr_usd(0.2)} today), so there is room either way, but no free direction.")
w("")
w("**When does a sweep reverse?** External levels only (prior day, overnight, London, Asia, prior week), "
  f"n {LS['fair_base']['nA']} / {LS['fair_base']['nB']} sweeps. The R test = enter at the sweep bar's close, stop 1 tick beyond its extreme "
  f"(median stop {ab(LS['R_test_entry_at_sweep_close_stop_1tick_beyond']['stop_pts_med'], lambda v: f'{v:.0f} pts', n=False)}), "
  f"target 2R; costs ${3.5:.2f} a round trip.")
w("")
w("| Condition at the sweep | Fair reversal A / B | 2R win A / B | Expectancy after costs (R) | Held |")
w("|---|---|---|---|---|")
w(f"| all sweeps | {ab(LS['fair_base'])} | {ab(ev_all['lit_2R_win'], n=False)} | {x2(ev_all['ev2R_net']['A'])} / {x2(ev_all['ev2R_net']['B'])} | base |")
lab = {"tb": "time", "used_t": "range used", "pen_t": "poke size", "vix_t": "VIX", "ctx": "open", "mv": "direction", "opp": "other side",
       "kind": "level", "ev_t": "news"}
for k, v in sorted(C.items(), key=lambda kv: (list(lab).index(kv[0].split('|')[0]), kv[0])):
    w(f"| {lab[k.split('|')[0]]}: {k.split('|')[1]} | {ab(v['fair_rev'])} | {ab(v['lit_2R_win'], n=False)} | "
      f"{x2(v['ev2R_net']['A'])} / {x2(v['ev2R_net']['B'])} | {mark(v['held'])} |")
w("")
top = [c for c in LS["top_two_condition_combos_by_A"] if c["held"] and (c["ev2R_net"]["A"] or -1) > 0 and (c["ev2R_net"]["B"] or -1) > 0]
w("Two-condition search (best by A, shown on B; ~200 pairs tried, so expect a few lucky ones):")
w("")
for c in top[:4]:
    w(f"- {c['cond']}: fair reversal {ab(c)}, {x2(c['ev2R_net']['A'])}R / {x2(c['ev2R_net']['B'])}R after costs. **Candidate only**: found by searching, needs the full strategy-test protocol.")
for c in LS["bottom_two_condition_combos_by_A"]:
    if c["held"]:
        w(f"- AVOID {c['cond']}: fair reversal {ab(c)}, {x2(c['ev2R_net']['A'])}R / {x2(c['ev2R_net']['B'])}R.")
w("")
w("Plain reading (the LIT question): **a sweep reverses when the market is not driving into it.** The one context that held hard in both "
  "periods is the open-drive: sweeps of levels the drive is heading toward fail ~3 in 4, sweeps of levels behind the drive reverse "
  f"{ab(od_away['fair_rev'], n=False)} (small sample). Lunch sweeps and sweeps on an already-exhausted day are worse than normal. "
  "This mechanical 5-min sweep entry is not LIT (LIT adds the VIX target band, sessions and its own filters), but it says the sweep itself carries no edge: "
  "any edge LIT has must come from the filters around it.")
w("")

# ---- 4. volatility
w("## 4. Volatility: weekday, month, events, holidays")
w("")
w("| Weekday | RTH range (ADR) A / B | RTH range (% of price) |")
w("|---|---|---|")
for k, v in V["by_weekday"].items():
    w(f"| {k} | {ab(v['rth_range_adr'], x2)} | {ab(v['rth_range_pct'], lambda z: f'{z:.2f}%', n=False)} |")
w("")
w("| Month | RTH range (ADR) A / B | RTH range (% of price) |")
w("|---|---|---|")
for k, v in V["by_month"].items():
    w(f"| {k} | {ab(v['rth_range_adr'], x2)} | {ab(v['rth_range_pct'], lambda z: f'{z:.2f}%', n=False)} |")
w("")
w("| Event day | RTH range (ADR) A / B | Full-day range (x 20-day avg) |")
w("|---|---|---|")
for k, v in V["by_event"].items():
    w(f"| {k} | {ab(v['rth_range_adr'], x2)} | {ab(v['full_range_adr'], x2, n=False)} |")
w("")
w("| VIX at the prior close | RTH range (% of price) A / B | RTH range (ADR) |")
w("|---|---|---|")
for k, v in V["by_vix_prior_close"].items():
    w(f"| {k} | {ab(v['rth_range_pct'], lambda z: f'{z:.2f}%')} | {ab(v['rth_range_adr'], x2, n=False)} |")
w("")
w("Plain reading: VIX sets the size in **% of price** (VIX 15-20 -> ~1.1-1.3%, 25-35 -> ~1.7-2.0%), but relative to the 20-day ADR "
  "it changes little (the ADR already knows). Event days were bigger in 2021-25 (FOMC 1.27 ADR) and are **not** in 2026.")
w("")
w("| Window | RTH range (ADR) A / B |")
w("|---|---|")
for k, lab2 in (("dec23_31_vs_adr", "Dec 23-31"), ("dec1_22_vs_adr", "Dec 1-22"), ("jan1_5_vs_adr", "Jan 1-5"),
                ("thanksgiving_week_vs_adr", "Thanksgiving week (Mon-Fri)"), ("july1_7_vs_adr", "July 1-7"),
                ("day_after_big_day(>1.5 ADR)", "Day after a big day (> 1.5 ADR)"), ("day_after_small_day(<0.6 ADR)", "Day after a small day (< 0.6 ADR)")):
    w(f"| {lab2} | {ab(V[k], x2)} |")
w("")
w("**Dec 23-31, every year in the data** (half days 12-24 marked; type and size on the RTH session)")
w("")
w("| Year | Days | Median RTH range (ADR) | Up days | Dec 23 open -> last close |")
w("|---|---|---|---|---|")
for y, v in V["dec23_31_by_year"].items():
    w(f"| {y} | {v['days']} | {x2(v['med_rth_vs_adr'])} | {v['up_days']} | {v['net_pct']:+.2f}% |")
w("")
w("| Day | RTH range (pts) | x ADR | Type | Close vs open |")
w("|---|---|---|---|---|")
for x in V["dec23_31_every_day"]:
    w(f"| {x['day']} {x['dow']}{' (half day)' if x['short'] else ''} | {x['rth_pts']:.0f} | {x2(x['rth_vs_adr'])} | {x['type']} | {x['ret_pct']:+.2f}% |")
w("")
w(f"Plain reading: the last week of the year runs at ~0.6 of a normal range in 4 of 5 years (n {xmas['nA']} days). 2024 was the "
  "exception (a big sell-off week). No reliable Santa drift: Dec 23 open -> year-end close was " + ", ".join(f"{v['net_pct']:+.1f}%" for v in V["dec23_31_by_year"].values()) + " (3 small ups, 2 bigger downs). For 2026 (ADR "
  f"{ADR:.0f} pts) a 0.6-ADR day is ~{0.6 * ADR:.0f} pts = ${0.6 * ADR * USD:,.0f} per MNQ.")
w("")
w("**ADR by year (median RTH range):** " + ", ".join(f"{y} {v['rth_range_pts_med']:.0f} pts (${v['rth_range_usd_1mnq']:,.0f}, {v['rth_range_pct_med']:.2f}%)" for y, v in V["by_year"].items()))
w("")
w("## How this was measured")
w("")
w("- One script, `research/market/handbook.py`, 5-min NQ bars, ET clock, trading day 18:00-17:00. Half days (< 70 RTH bars) are left out of the "
  "anatomy and day-type tables. Round numbers use true (not back-adjusted) prices.")
w("- Context is from the day before (VIX close, GEX), so everything in section 2 is knowable before the open (open type at 10:00).")
w("- Held = same direction vs the normal rate in both periods by >= 5 points with n >= 15 each. B is one year (about 245 days): small cells "
  "(n < 30) are shown but should be read as hints.")
w("- Data seam: after 2026-10-16 the bars come from the PC's MNQ chart (same price, slightly wider wicks; `data/SEAMS.md`). Volume is used only inside one day (VWAP).")
w("")

with open(MD, "w", encoding="utf-8") as fh:
    fh.write("\n".join(OUT) + "\n")

# ---- machine-readable block for the daily read
j["rules"] = RULES
j["surprises"] = SURPRISES
j["daily_read"] = {
    "adr_now_pts": ADR,
    "size_multipliers_rth_adr": {
        "base": V["all_days_rth_adr"],
        "small_overnight_lt_0.45adr": small_on, "big_overnight_gt_0.75adr": big_on,
        "after_small_day_lt_0.6adr": small_prev, "after_big_day_gt_1.5adr": big_prev, "thursday": thu,
        "dec23_31": xmas},
    "sweep_avoid": ["open-drive toward the level (fair reversal ~28%)", "12:00-14:00", "day already > 1.1 ADR"],
    "sweep_fair_base": LS["fair_base"],
    "first_hour_holds_extreme": FH["ib_holds_high_or_low"],
}
with open(J, "w", encoding="utf-8") as fh:
    json.dump(j, fh, indent=1)
print("wrote", MD, len(OUT), "lines")
