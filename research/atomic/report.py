"""research/atomic/report.py -- turn results.json into the RESULTS.md tables, atomic_registry.json and the public atomic.json.
Called by experiments.py; re-run alone with `python -X utf8 -m atomic.report` from research/ (reads results.json)."""
from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if os.path.join(ROOT, "research") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, "research"))
from atomic import atomic as A  # noqa: E402

OUT_REG = os.path.join(HERE, "atomic_registry.json")
OUT_MD = os.path.join(HERE, "RESULTS.md")
OUT_PUB = os.path.join(ROOT, "tools", "web_public", "omega", "data", "atomic.json")
BEGIN, END = "<!-- AUTO:BEGIN (research/atomic/report.py writes everything below; edit above) -->", "<!-- AUTO:END -->"
PER = A.PERIOD_ORDER
REPRO = "python -X utf8 research/atomic/experiments.py"


def f(x, nd=3):
    if x is None:
        return "-"
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, int):
        return f"{x:,}"
    return f"{x:+.{nd}f}" if abs(x) < 1000 else f"{x:+,.0f}"


def ci(r, nd=3):
    if not r or r.get("effect") is None:
        return "-"
    return f"{f(r['effect'], nd)} [{f(r.get('lo'), nd)}, {f(r.get('hi'), nd)}]"


def pq(r):
    if not r or r.get("p") is None:
        return "-", "-"
    return f"{r['p']:.3f}", (f"{r['q_bh']:.3f}" if r.get("q_bh") is not None else "-")


def tests_by(out):
    T = {}
    for r in out["tests"]:
        T.setdefault(r["test"], {})[r["period"]] = r
    return T


# ------------------------------------------------------------------ components (registry)
COMPONENTS = [
    {"id": "A0", "test": "A0.fwd12", "unit": "ATR", "mde": 0.05, "component": "The level itself (real vs placebo level)",
     "question": "Does a sweep-and-reclaim at a REAL liquidity level (LIT's session / day / week / month highs and lows) "
                 "reverse better over the next hour than the same pattern at a PLACEBO level (each real level moved by a "
                 "random 0.25-0.75 daily ATR, same day, same known time), matched on regime, time, trend, open side?",
     "hypothesis": "real levels -> larger 1-hour reversal than placebo levels (two-sided)",
     "limitations": "a placebo level can land near another real level (that dilutes the effect toward 0); 5m OHLCV."},
    {"id": "A1", "test": "A1.fwd12", "unit": "ATR", "mde": 0.05, "component": "Sweep depth (LIT 0.5 ATR) at the reclaim",
     "question": "When price takes a prior session / day / week / month high or low and closes back across it, does a deep "
                 "sweep (>= 0.5 x 5m ATR past the level, LIT's rule) reverse better over the next hour than a shallow touch of "
                 "the same kind of level, matched on volatility regime, time of day, 4-hour trend and side of the 18:00 open?",
     "hypothesis": "deep sweep -> larger 1-hour reversal than a matched shallow touch (two-sided test)",
     "limitations": "5m OHLCV only (no order book: who was trapped is not observable); many levels sit close together, so "
                    "events overlap (day-block bootstrap covers it); decision at the reclaim close, entry next 5m open."},
    {"id": "A2", "test": "A2.fwd12", "unit": "ATR", "mde": 0.05, "component": "Sweep depth, fixed 30 minutes after the touch",
     "question": "30 minutes after a level is first touched, does a deep sweep (>= 0.5 ATR through it so far) predict a "
                 "reversal (or a continuation) over the next hour versus a shallow touch, matched the same way?",
     "hypothesis": "deep sweep -> different 1-hour direction than a matched shallow touch (two-sided)",
     "limitations": "fixed clock, so no timing confound; 5m OHLCV; overlapping levels."},
    {"id": "B", "test": "B1.paired_R(E1-E0)", "unit": "R/event", "mde": 0.10, "component": "Displacement bar before entry",
     "question": "After a deep sweep and reclaim, does waiting (up to 1 hour) for a displacement candle (body >= 0.8 ATR, "
                 "LIT's size) before entering beat entering at the reclaim, on the same events, same stop (1 tick beyond "
                 "the extreme) and same target price?",
     "hypothesis": "waiting for displacement improves net R per event (E1 = 0 R when it never comes)",
     "limitations": "generic sweep events, not LIT's full setup; 5m bars (LIT enters on 1m in 2026); one target (2R of the "
                    "reclaim entry), flat 15:55; the selection split uses whether a displacement came later (analysis only)."},
    {"id": "C", "test": None, "unit": "R", "mde": 0.10, "component": "Abstention: pre-trade conditions on LIT's own trades",
     "question": "Which conditions known before a LIT entry (prior VIX band, daily ATR percentile, weekday, Tier-1 news day, "
                 "time of day) separate LIT's losing trades from its winners? Picked on 2026 Jan-Jun only, checked on "
                 "Jul-Dec untouched.",
     "hypothesis": "some condition marks a group with mean R below the rest in both halves",
     "limitations": "80 / 50 trades in the two 2026 halves: low power; news calendar has CPI / NFP only from 2023-24 (FOMC "
                    "from 2021); LIT backtest commission $1.40 restated to $1.90; 2021-25 trades are 5m-entry."},
    {"id": "D1", "test": "D1.delay30m_minus_0", "unit": "R/signal", "mde": 0.10, "component": "Opportunity expiration (generic sweeps)",
     "question": "How fast does a sweep-and-reclaim signal lose its edge? Same signal entered 0, 5, 10, 15, 30, 45, 60 "
                 "minutes late (a signal whose stop already traded is dead = 0 R).",
     "hypothesis": "a 30-minute-late entry earns less R per signal than an immediate one",
     "limitations": "5m resolution (no sub-5-minute view before 2026); stop 1 tick beyond the extreme, 2R target."},
    {"id": "D2", "test": "D2.delay30m_minus_0", "unit": "R/signal", "mde": 0.10, "component": "Opportunity expiration (LIT setups)",
     "question": "Same delay curve on LIT's own setups (engine/lit candidates passing LIT's setup filters, market entry "
                 "after the CISD trigger).",
     "hypothesis": "a 30-minute-late entry earns less R per LIT setup than an immediate one",
     "limitations": "market entry at the next 5m open after the trigger, not LIT's limit + 1m CISD; 2R target, not the VIX band."},
]
COMPONENTS += [
    {"id": "D3", "test": "D3.lit_trades_rank_corr(R, minutes since sweep)", "unit": "rho", "mde": 0.10,
     "component": "Opportunity expiration (LIT's own trades)",
     "question": "On LIT's real backtest trades (live settings), do fills that come longer after the sweep bar earn less R?",
     "hypothesis": "rank correlation between R and minutes from the sweep to the fill is negative",
     "limitations": "80 / 50 trades in the 2026 halves; the fill time also depends on the limit tap and the 1m CISD."},
    {"id": "F.direction", "test": "F.direction_placebo", "unit": "R/trade over placebo", "mde": 0.10,
     "component": "LIT's entry stack: direction",
     "question": "Replaying LIT's own trades with the same entry times, stops and targets but a RANDOM side (500 placebo "
                 "books): does LIT's side pick beat chance?",
     "hypothesis": "LIT's total R beats the random-side books (one-sided placebo p)",
     "limitations": "5m replay of 1m fills (entry up to 4 min later, no breakeven / 15-minute check); one-sided p."},
    {"id": "F.move", "test": "F.abs_move_excess", "unit": "daily ATR", "mde": 0.02,
     "component": "LIT's entry moment: size of the next hour's move",
     "question": "Is the absolute 1-hour move after a LIT fill bigger than the 1-hour move from the same clock time on the "
                 "other days within +-20 days (direction ignored)?",
     "hypothesis": "LIT fills come right before bigger-than-usual moves",
     "limitations": "5m bars; ignores direction on purpose (that is F.direction); 'other days' include other LIT days."},
    {"id": "F.time", "test": "F.time_placebo", "unit": "R/trade over placebo", "mde": 0.10,
     "component": "LIT's entry stack: timing",
     "question": "Same side, stop and target distances, but entered at the same clock time on a random other day within "
                 "+-20 days (500 placebo books): does LIT's choice of moment beat its own payoff shape on random moments?",
     "hypothesis": "LIT's total R beats the random-moment books (one-sided placebo p)",
     "limitations": "5m replay of 1m fills; the placebo keeps LIT's far VIX-band targets, so a trending month helps both."},
]
GATES = ["window", "depth", "disp", "idm", "monday", "stop8_80", "rr1.5"]
GATE_TXT = {"window": "entry window 02:00-15:30 ET", "depth": "sweep depth >= 0.5 ATR", "disp": "displacement body >= 0.8 ATR",
            "idm": "inducement (a swing within 1 ATR, <= 36 bars old)", "monday": "the Monday rule",
            "stop8_80": "stop 8-80 points", "rr1.5": "VIX-band target >= 1.5R"}
for g in GATES:
    COMPONENTS.append({"id": f"E.{g}", "test": f"E.loo_{g}_R", "unit": "R", "mde": 0.10, "component": f"LIT gate: {GATE_TXT[g]}",
                       "question": f"Among LIT candidates that pass every other LIT gate, do those that also pass '{GATE_TXT[g]}' "
                                   "do better than those that fail it?",
                       "hypothesis": "the gate adds information (pass > fail, two-sided test)",
                       "limitations": "simplified trade (market entry at the next 5m open, stop 1 tick beyond the extreme, "
                                      "VIX-band target capped at 8R, no breakeven / 15-minute check, flat 15:55); candidates "
                                      "of a day overlap (day-block bootstrap)."})


def effect_text(comp, rows):
    parts = []
    for p in PER:
        r = rows.get(p)
        if r and r.get("effect") is not None:
            n = f"{r['n_t']}/{r['n_c']}" if r.get("n_c") is not None else str(r.get("n_t", r.get("n", "-")))
            band = f"[{f(r.get('lo'), 2)}, {f(r.get('hi'), 2)}]" if r.get("lo") is not None else f"(p {r['p']:.3f})" if r.get("p") is not None else ""
            parts.append(f"{p} {f(r['effect'], 2)} {comp['unit']} {band} n={n}")
    return "; ".join(parts)


def _rank(c):
    order = ["A0", "A1", "A2", "B", "C", "D1", "D2", "D3", "E.", "F."]
    return next(i for i, k in enumerate(order) if c["id"] == k or (k.endswith(".") and c["id"].startswith(k)))


def registry(out):
    T = tests_by(out)
    recs = []
    last = out["data_last_day"]
    for c in sorted(COMPONENTS, key=_rank):
        rec = {"id": c["id"], "component": c["component"], "question": c["question"], "hypothesis": c["hypothesis"],
               "data": f"NQ1! futures 5m (TradingView export; PC NinjaTrader bars after 2026-10-16), 2021-10-18..{last}; VIX prior close",
               "periods": out["periods"], "limitations": c["limitations"], "reproduce": REPRO,
               "costs": f"${out['costs']['all_in_rt']:.2f} per micro round trip (comm ${out['costs']['comm_usd_rt_micro']:.2f} + 1 tick each fill)"}
        if c["test"]:
            rows = T.get(c["test"], {})
            rec["test"] = c["test"]
            rec["n"] = {p: rows[p].get("n_t", rows[p].get("n")) for p in rows}
            rec["n_control"] = {p: rows[p].get("n_c") for p in rows if rows[p].get("n_c") is not None}
            rec["effect"] = {p: rows[p].get("effect") for p in rows}
            rec["ci95"] = {p: [rows[p].get("lo"), rows[p].get("hi")] for p in rows}
            rec["p"] = {p: rows[p].get("p") for p in rows}
            rec["q_bh"] = {p: rows[p].get("q_bh") for p in rows}
            rec["unit"] = c["unit"]
            rec["verdict"] = A.verdict(rows, c["mde"])
            rec["effect_text"] = effect_text(c, rows)
        else:   # C: the pick rule decides
            picks = out["C_picks"]
            rec["test"] = "C.<condition> (15 conditions, R in - R out)"
            rec["n"] = out["C"]["n"]
            rec["picked_on_discovery"] = picks
            conds = []
            for cond, by in out["C"]["conds"].items():
                rows = T.get(f"C.{cond}", {})
                conds.append({"cond": cond, **{p: {"n_in": by[p]["n_in"], "r_in": by[p]["r_in"], "r_out": by[p]["r_out"],
                                                   "diff": rows.get(p, {}).get("effect"), "p": rows.get(p, {}).get("p"),
                                                   "q_bh": rows.get(p, {}).get("q_bh")} for p in by}})
            rec["conditions"] = conds
            chk = [(cond, T[f"C.{cond}"][A.CHECK]) for cond in out["C"]["conds"] if T.get(f"C.{cond}", {}).get(A.CHECK, {}).get("q_bh") is not None
                   and T[f"C.{cond}"][A.CHECK]["q_bh"] <= 0.10]
            note = "; ".join(f"check half only: {cond} {f(r['effect'], 2)} R vs the rest (q {r['q_bh']:.3f}), discovery "
                             f"{f(T[f'C.{cond}'].get(A.DISC, {}).get('effect'), 2)} R, so not a rule" for cond, r in chk)
            widths = [r["hi"] - r["lo"] for r in (T.get(f"C.{c}", {}).get(A.DISC) for c in out["C"]["conds"]) if r and r.get("lo") is not None]
            if not picks:
                rec["verdict"] = "REJECTED"
                rec["effect_text"] = ("no condition passed the pre-registered discovery pick (BH q <= 0.10 and in-group net $ < 0) "
                                      f"on {out['C']['n'].get(A.DISC, 0)} Jan-Jun trades; underpowered (median 95% CI width "
                                      f"{np.median(widths):.1f} R), so only large effects are ruled out" + (f". {note}" if note else ""))
            else:
                ok = []
                for cond in picks:
                    r = T.get(f"C.{cond}", {}).get(A.CHECK, {})
                    ok.append(r.get("effect") is not None and r["effect"] < 0 and (r.get("p") or 1) <= 0.10)
                rec["verdict"] = "VALIDATED" if all(ok) else "REJECTED"
                rec["effect_text"] = "; ".join(f"{cond}: check diff {f(T.get(f'C.{cond}', {}).get(A.CHECK, {}).get('effect'), 2)} R"
                                               for cond in picks)
        recs.append(rec)
    return recs


# ------------------------------------------------------------------ markdown tables
def md_tables(out, recs):
    T = tests_by(out)
    L = []
    w = L.append
    w(BEGIN)
    w("")
    w(f"Built {out['built']} from bars to {out['data_last_day']} in {out['runtime_s']} s. Configurations evaluated: "
      f"**{out['configs_tried']}**; tests in the BH family: **{out['n_tests']}** (every test below, q = Benjamini-Hochberg "
      f"over all of them). CIs: 95%, moving-block bootstrap over trading days (5-day blocks, 2,000 draws, all events of a day "
      f"together); p = two-sided bootstrap p. Costs: ${out['costs']['all_in_rt']:.2f} per micro round trip. "
      f"Periods: " + ", ".join(f"{k} {v[0]}..{v[1]}" for k, v in out["periods"].items()) + ".")
    w("")
    w("### Verdicts")
    w("")
    w("| id | component | verdict | effect (95% CI) per period |")
    w("|---|---|---|---|")
    for r in recs:
        w(f"| {r['id']} | {r['component']} | **{r['verdict']}** | {r.get('effect_text', '-')} |")
    w("")
    # ---- A0
    w("### A0: sweep-and-reclaim (depth >= 0.5 ATR) at real levels minus at placebo levels (matched)")
    w("")
    w("| period | real sweeps | placebo sweeps | fwd 1h effect | p | q | sym effect | trade R effect | placebo mean fwd 1h | placebo trade R mean |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    for p in PER:
        c = out["A"]["A0"].get(p)
        if c:
            pp, qq = pq(T["A0.fwd12"].get(p))
            w(f"| {p} | {c['n_real']:,} | {c['n_placebo']:,} | {ci(c['fwd12'])} | {pp} | {qq} | {ci(c['sym'])} | {ci(c['tr_r'])} | "
              f"{ci(c['fwd12_placebo_mean'])} | {ci(c['tr_r_placebo_mean'])} |")
    w("")
    # ---- A
    for tag in ("A1", "A2"):
        w(f"### {tag}: sweep (>= 0.5 ATR) minus matched shallow touch ({'decision at the reclaim close' if tag == 'A1' else 'decision 30 min after the touch'})")
        w("")
        w("Effect = matched difference (strata: vol tercile x time bucket x 4h trend x side of the 18:00 open x session/daily "
          "level). fwd = forward return in the reversal direction in pre-touch 5m ATRs; sym = P(+1 ATR before -1 ATR, 2 h); "
          "trade R = stop 1 tick beyond the extreme, 2R target, flat 15:55, costs in.")
        w("")
        w("| period | events | sweeps | days | fwd 1h effect | p | q | fwd 30m effect | fwd 2h effect | sym effect | trade R effect | sweep mean fwd 1h | touch mean fwd 1h | sweep trade R mean | sweep $/micro 1h net |")
        w("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for p in PER:
            c = out["A"][tag].get(p)
            if not c:
                continue
            pp, qq = pq(T[f"{tag}.fwd12"].get(p))
            w(f"| {p} | {c['n_events']:,} | {c['n_sweep']:,} | {c['n_days']:,} | {ci(c['fwd12'])} | {pp} | {qq} | {ci(c['fwd6'])} | "
              f"{ci(c['fwd24'])} | {ci(c['sym'])} | {ci(c['tr_r'])} | {ci(c['fwd12_sweep_mean'])} | {ci(c['fwd12_touch_mean'])} | "
              f"{ci(c['tr_r_sweep_mean'])} | {ci(c['usd12_sweep_mean'], 2)} |")
        w("")
        w("Dose-response (mean 1h forward return in ATR by depth bin, unmatched):")
        w("")
        bins = [d["bin"] for d in out["A"][tag][A.DISC]["dose"]]
        w("| period | " + " | ".join(f"depth {b} (n)" for b in bins) + " |")
        w("|---|" + "---|" * len(bins))
        for p in PER:
            c = out["A"][tag].get(p)
            if c:
                w(f"| {p} | " + " | ".join(f"{f(d['fwd12'])} ({d['n']:,})" for d in c["dose"]) + " |")
        w("")
    # ---- B
    w("### B: displacement wait (E1) vs entry at the reclaim (E0), same deep-sweep events, same stop and target price")
    w("")
    w("| period | events | displacement before / after / none / dead | E0 trades, mean R, $/trade, $/month (1 micro) | E1 trades, mean R, $/trade, $/month | E0 MFE / MAE R | E1 MFE / MAE R | B1 paired R/event (E1-E0) | p | q | B2 paired $/event | B3 timing only (late entries) R | late entry: price cost pts (ATR), delay min |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for p in PER:
        c = out["B"].get(p)
        if not c:
            continue
        wy = c["why"]
        e0, e1 = c["E0"], c["E1"]
        pp, qq = pq(T["B1.paired_R(E1-E0)"].get(p))
        w(f"| {p} | {c['n_events']:,} | {wy.get('before', 0)} / {wy.get('after', 0)} / {wy.get('none', 0)} / {wy.get('dead', 0)} | "
          f"{e0['trades']}, {f(e0['mean_r'])}, {f(e0['usd_trade'], 2)}, {f(e0['usd_month'], 0)} | "
          f"{e1['trades']}, {f(e1['mean_r'])}, {f(e1['usd_trade'], 2)}, {f(e1['usd_month'], 0)} | {f(e0['mfe_r'], 2)} / {f(e0['mae_r'], 2)} | "
          f"{f(e1['mfe_r'], 2)} / {f(e1['mae_r'], 2)} | {ci(c['B1_r'])} | {pp} | {qq} | {ci(c['B2_usd'], 2)} | {ci(c['B3_timing_r'])} | "
          f"{f(c['gap_pts_after'], 2)} ({f(c['gap_atr_after'], 2)}), {f(c['delay_min_after'], 0)} |")
    w("")
    w("Where B1 comes from (descriptive, no test: the classes use what happened after the reclaim). Per sweep event: "
      "R the wait adds (E1 - E0) from each class, and E0's mean R in that class:")
    w("")
    cls = ("before", "after", "after_no_fill", "none", "dead")
    w("| period | " + " | ".join(f"{c}: n, E0 mean R, adds R/event" for c in cls) + " |")
    w("|---|" + "---|" * len(cls))
    for p in PER:
        c = out["B"].get(p)
        if c:
            w(f"| {p} | " + " | ".join(f"{c['decomp'][k]['n']:,}, {f(c['decomp'][k]['mean_e0_r'], 2)}, {f(c['decomp'][k]['per_event_contrib_r'], 3)}" for k in cls) + " |")
    w("")
    w("before = the displacement candle came at or before the reclaim (same entry); after = it came later (E1 enters later); "
      "after_no_fill = it came too late (after 15:50) or price was already past the target at E1's open; none = no displacement within 1 hour; dead = the stop traded first.")
    w("")
    # ---- C
    w("### C: abstention conditions on LIT's own backtest trades (live settings, engine/lit.run_x; R restated at $1.90 commission)")
    w("")
    w("| period | trades | mean R | net $ (base size) |")
    w("|---|---|---|---|")
    for p in PER:
        b = out["C"]["base"].get(p)
        if b:
            w(f"| {p} | {b['n']} | {f(b['mean_r'])} | {f(b['usd_base'], 0)} |")
    w("")
    w(f"Discovery pick (pre-registered: R(in) < R(out) with BH q <= 0.10 within C's 15 discovery tests and in-group net $ < 0): "
      f"**{', '.join(out['C_picks']) or 'none'}**.")
    w("")
    w("| condition | " + " | ".join(f"{p}: n in, R in / out, diff [CI], p, q" for p in PER) + " | skip it: $ change (base size) H1 / H2 |")
    w("|---|" + "---|" * (len(PER) + 1))
    for cond, by in out["C"]["conds"].items():
        cells = []
        for p in PER:
            x = by.get(p)
            r = T.get(f"C.{cond}", {}).get(p)
            if not x:
                cells.append("-")
                continue
            pp, qq = pq(r)
            cells.append(f"{x['n_in']}, {f(x['r_in'], 2)} / {f(x['r_out'], 2)}, {ci(r, 2)}, {pp}, {qq}")
        sk = " / ".join(f(by.get(p, {}).get("skip_delta_usd_base"), 0) for p in (A.DISC, A.CHECK))
        w(f"| {cond} | " + " | ".join(cells) + f" | {sk} |")
    w("")
    # ---- D
    for key, name in (("D1_generic_sweeps", "D1: generic deep sweeps (reclaim signal)"), ("D2_lit_setups", "D2: LIT setups (candidates passing LIT's setup filters)")):
        w(f"### {name}: entry delayed k minutes after the signal")
        w("")
        D = out["D"][key]
        ks = [d["minutes"] for d in D[A.DISC]["delay"]]
        w("R per signal (dead signal = 0 R; stop 1 tick beyond the extreme, 2R target), alive share, mean 1h forward return of the live ones (ATR):")
        w("")
        w("| period | signals | " + " | ".join(f"+{k} min" for k in ks) + " |")
        w("|---|---|" + "---|" * len(ks))
        for p in PER:
            c = D.get(p)
            if c:
                w(f"| {p} | {c['n']:,} | " + " | ".join(f"{f(d['r_per_signal'], 2)} R, {d['alive'] * 100:.0f}%, {f(d['fwd12'], 2)}" if d['alive'] is not None else "-" for d in c["delay"]) + " |")
        w("")
        w("| period | +15 min - 0 (R/signal) | +30 min - 0 | p | q | +60 min - 0 | stale (> 30 min since the sweep) - fresh (<= 15) fwd 1h ATR | p | " + " | ".join(f"stale {b['bucket']} min: n, fwd1h, R" for b in D[A.DISC]["stale"]) + " |")
        w("|---|---|---|---|---|---|---|---|" + "---|" * len(D[A.DISC]["stale"]))
        tg = "D1" if key.startswith("D1") else "D2"
        for p in PER:
            c = D.get(p)
            if not c:
                continue
            pp, qq = pq(T[f"{tg}.delay30m_minus_0"].get(p))
            ps, _ = pq(T[f"{tg}.stale_vs_fresh_fwd12"].get(p))
            w(f"| {p} | {ci(c['delay15_vs_0'], 2)} | {ci(c['delay30_vs_0'], 2)} | {pp} | {qq} | {ci(c['delay60_vs_0'], 2)} | "
              f"{ci(c['stale_vs_fresh'], 2)} | {ps} | " + " | ".join(f"{b['n']:,}, {f(b['fwd12'], 2)}, {f(b['r'], 2)}" for b in c["stale"]) + " |")
        w("")
    # ---- D3
    D3 = out["D"]["D3_lit_trades"]
    w("### D3: LIT's own trades, R vs minutes from the sweep bar to the fill")
    w("")
    w("| period | trades | median minutes | Spearman rho [CI] | p | q | " + " | ".join(f"{b['bucket']} min: n, mean R" for b in D3[A.DISC]["buckets"]) + " |")
    w("|---|---|---|---|---|---|" + "---|" * len(D3[A.DISC]["buckets"]))
    for p in PER:
        c = D3.get(p)
        if c:
            pp, qq = pq(T["D3.lit_trades_rank_corr(R, minutes since sweep)"].get(p))
            w(f"| {p} | {c['rho']['n']} | {f(c['median_min'], 0)} | {ci(c['rho'], 2)} | {pp} | {qq} | "
              + " | ".join(f"{b['n']}, {f(b['mean_r'], 2)}" for b in c["buckets"]) + " |")
    w("")
    # ---- F
    w("### F: LIT's entry stack vs its own payoff shape (kit placebos, 500 books each, one-sided p)")
    w("")
    w("| period | LIT trades | LIT mean R (1m, real rules) | 5m replay: trades, mean R (target share) | every trade flipped: mean R (target share) | random side: null mean R/trade, p, q | random day same clock: null mean R/trade, p, q | abs 1h move after the fill vs same clock other days (daily ATR): LIT / others, excess [CI], p, q | range fill..15:55 vs same clock other days (daily ATR, added after the first F run): LIT / others, excess [CI], p, q |")
    w("|---|---|---|---|---|---|---|---|---|")
    for p in PER:
        c = out["F"].get(p)
        if not c:
            continue
        d_, t_ = c["direction"], c["time"]
        pd_, qd_ = pq(T["F.direction_placebo"].get(p))
        pt_, qt_ = pq(T["F.time_placebo"].get(p))
        nt = max(1, c["replica_n"])
        w(f"| {p} | {c['n_trades']} | {f(c['lit_mean_r'])} | {c['replica_n']}, {f(c['replica_mean_r'])} "
          f"({(c['replica_target_share'] or 0) * 100:.0f}%) | {f(c['flipped_mean_r'])} ({(c['flipped_target_share'] or 0) * 100:.0f}%) | "
          f"{f(d_['null_mean_sum_r'] / nt)}, {pd_}, {qd_} | {f(t_['null_mean_sum_r'] / nt)}, {pt_}, {qt_} | "
          + (lambda am: f"{f(am['lit_mean'], 3)} / {f(am['other_mean'], 3)}, {ci(am['test'], 3)}, {pq(T['F.abs_move_excess'].get(p))[0]}, "
             f"{pq(T['F.abs_move_excess'].get(p))[1]}" if am else "-")(c.get("abs_move")) + " | "
          + (lambda am: f"{f(am['lit_mean'], 3)} / {f(am['other_mean'], 3)}, {ci(am['test'], 3)}, {pq(T['F.range_to_close_excess'].get(p))[0]}, "
             f"{pq(T['F.range_to_close_excess'].get(p))[1]}" if am else "-")(c.get("range_close")) + " |")
    w("")
    # ---- E
    E = out["E"]
    w(f"### E: LIT gate redundancy ({E['n_candidates']:,} LIT candidates 2021-10..{out['data_last_day']}, both directions)")
    w("")
    w("Pass rates: " + ", ".join(f"{g} {E['pass_rate'][g] * 100:.0f}%" for g in E["gates"]) + ".")
    w("")
    w("Correlation (phi) between gate pass flags / normalized mutual information:")
    w("")
    w("| | " + " | ".join(E["gates"]) + " |")
    w("|---|" + "---|" * len(E["gates"]))
    for i, g in enumerate(E["gates"]):
        w(f"| {g} | " + " | ".join(f"{E['phi'][i][j]:+.2f} / {E['nmi'][i][j]:.2f}" if E['phi'][i][j] is not None else "-" for j in range(len(E["gates"]))) + " |")
    w("")
    w("Leave one gate out: among candidates passing every OTHER gate, R(pass) - R(fail) (simplified trade) and 1h forward ATR:")
    w("")
    w("| gate | " + " | ".join(f"{p}: n pass / fail, R diff [CI], p, q, fwd1h diff" for p in PER) + " |")
    w("|---|" + "---|" * len(PER))
    for g in E["gates"]:
        cells = []
        for p in PER:
            x = E["loo"].get(p, {}).get(g)
            r = T.get(f"E.loo_{g}_R", {}).get(p)
            if not x:
                cells.append("-")
                continue
            pp, qq = pq(r)
            cells.append(f"{x['n_pass']:,} / {x['n_fail']:,}, {ci(r, 2)}, {pp}, {qq}, {f(x['fwd12'].get('effect'), 2)}")
        w(f"| {g} | " + " | ".join(cells) + " |")
    w("")
    # ---- all tests
    w("<details><summary>Every test in the BH family</summary>")
    w("")
    w("| exp | test | period | unit | n (treated / all) | effect [95% CI] | p | q (BH) |")
    w("|---|---|---|---|---|---|---|---|")
    for r in out["tests"]:
        pp, qq = pq(r)
        w(f"| {r['exp']} | {r['test']} | {r['period']} | {r['unit']} | {r.get('n_t', r.get('n', '-'))} | {ci(r)} | {pp} | {qq} |")
    w("")
    w("</details>")
    w("")
    w(END)
    return "\n".join(L)


def public(out, recs):
    items = []
    for r in recs:
        items.append({"id": r["id"], "component": r["component"], "question": r["question"], "verdict": r["verdict"],
                      "effect_text": r.get("effect_text", ""), "n": r.get("n"), "periods": out["periods"],
                      "limitations": r["limitations"]})
    return {"v": 1, "built": out["built"],
            "rule": "Picked on 2026 Jan-Jun, checked on 2026 Jul-latest, 2021-25 as a reference; NQ futures 5m bars only; "
                    "costs in; 95% day-block bootstrap CIs; Benjamini-Hochberg over every test "
                    f"({out['n_tests']} tests, {out['configs_tried']} configurations). VALIDATED needs discovery q <= 0.05, "
                    "the same sign in the check half (p <= 0.10) and in 2021-25. Research only: nothing here changes a bot.",
            "items": items}


def write_all(out):
    recs = registry(out)
    with open(OUT_REG, "w", encoding="utf-8") as fh:
        json.dump({"v": 1, "built": out["built"], "configs_tried": out["configs_tried"], "n_tests": out["n_tests"],
                   "prereg": out["prereg"], "components": recs}, fh, indent=1)
    pub = public(out, recs)
    os.makedirs(os.path.dirname(OUT_PUB), exist_ok=True)
    s = json.dumps(pub, separators=(",", ":"))
    assert len(s.encode()) < 60_000, f"public atomic.json too big: {len(s)} bytes"
    for bad in ("BLITZ", "Zlarior", "ATLAS"):
        assert bad.lower() not in s.lower(), f"public atomic.json mentions {bad}"
    with open(OUT_PUB, "w", encoding="utf-8") as fh:
        fh.write(s)
    tables = md_tables(out, recs)
    head = ""
    if os.path.exists(OUT_MD):
        cur = open(OUT_MD, encoding="utf-8").read()
        head = cur.split(BEGIN)[0] if BEGIN in cur else cur + "\n\n"
    else:
        head = "# Atomic Edge, round 1\n\n(plain-English summary goes here)\n\n"
    with open(OUT_MD, "w", encoding="utf-8") as fh:
        fh.write(head + tables + "\n")
    return recs


if __name__ == "__main__":
    write_all(json.load(open(os.path.join(HERE, "results.json"), encoding="utf-8")))
