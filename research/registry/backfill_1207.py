"""Back-fill the registry with the 2026-12-07 experiments (ASC-032). Numbers are copied exactly from the published reports;
nothing is re-estimated here. Re-running rewrites only the rows this script owns (ids listed in OWNED), keeps every other row.

    python research/registry/backfill_1207.py            # writes research/registry/experiments.jsonl, then validates it

Sources: research/kit/golden/quant_round_1207.json (the 66 quant-round verdicts, read from the lane outputs by
research/kit/quant_round.py) and the handoff reports under research/handoff/2026-12-07/.
Not back-filled (say so, do not invent): the Kalshi K8 conditions study (66 variants, report research/handoff/2026-12-07/kalshi9/
REPORT.md; its fee model is not in this checkout) and the weird-days audit (a live-vs-backtest diagnostic, not a strategy test).
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import check as C  # noqa: E402

D = "2026-12-07"
H = "research/handoff/2026-12-07/"
NQ5 = "TradingView NQ1! 5m export (back-adjusted futures)"
COST_Q = {"comm_rt_usd": 1.90, "slip_ticks_per_side": 1, "unit": "1 MNQ"}
QUANT_SPLITS = [{"name": "2021-10..2024-12", "start": "2021-10-18", "end": "2024-12-31", "role": "report"},
                {"name": "2025", "start": "2025-01-01", "end": "2025-12-31", "role": "report"},
                {"name": "2026H1", "start": "2026-01-01", "end": "2026-06-30", "role": "report"},
                {"name": "2026Jul-Dec4", "start": "2026-07-01", "end": "2026-12-04", "role": "report"}]
LANES = {  # lane: (title, report, n_variants, hypothesis)
    "trend": ("Trend: Turtle, Donchian, end-of-day momentum", "trend.md", 8, "Textbook trend-following rules make money on NQ futures after costs"),
    "meanrev": ("Mean reversion: RSI2, IBS, Bollinger, VWAP, gaps, overnight", "meanrev.md", 14, "Textbook short-term mean reversion makes money on NQ after costs"),
    "esnq": ("ES vs NQ: lead-lag, pairs, SMT, relative strength", "FINAL_REPORT.md", 12, "ES/NQ relationships give an NQ edge (ES 5m only from 2025-04-14)"),
    "session": ("Session timing: half-hour pattern, Friday fade", "session.md", 5, "Intraday seasonality is tradable after costs"),
    "vol": ("Volatility: VIX stretch, range days, vol-sized bots", "vol.md", 8, "Volatility state gives an edge, or vol-sizing improves LIT/ATLAS"),
    "calendar": ("Calendar: month turn, holidays, OpEx, COT", "calendar.md", 8, "Calendar effects and COT positioning are tradable on NQ"),
    "structure": ("Structure: round numbers, PDH/PDL acceptance, FVG", "structure.md", 6, "Price-structure rules make money after costs"),
    "ml": ("Machine learning: direction models, skip-trade meta-labels", "ml.md", 5, "Walk-forward ML predicts direction or skips LIT/ATLAS losers"),
}
FILTERS = {"2a_LIT_volmanaged_rv20": "filter:LIT", "2b_ATLAS_volmanaged_rv20": "filter:ATLAS", "2c_both_volmanaged_vxn": "filter:LIT+ATLAS",
           "D3_rs_filter_lit_atlas": "filter:LIT+ATLAS"}


def slug(s):
    return "".join(ch if ch.isalnum() else "-" for ch in s.lower()).strip("-").replace("--", "-")


def metrics_of(periods):
    return {k: {"trades": v.get("trades"), "tr_wk": v.get("tr_wk"), "PF": v.get("PF"), "net_usd": v.get("net$"),
                "usd_mo": v.get("$/mo"), "max_dd_usd": v.get("maxDD$")} for k, v in periods.items()}


def why_quant(r):
    if r["lane"] == "vol" and r["variant"].startswith("2"):
        return "vol-sizing the live bot: less money AND a bigger drawdown in every period (quant FINAL_REPORT s1-2)"
    if r["variant"].startswith("D3"):
        return "RS filter on the live bots halves net ($18.7k -> $8.6k at 1.25 trades/wk): cuts $ (quant FINAL_REPORT s1)"
    if r["lane"] == "ml":
        return "ML lane verdict NO (quant ml.md table: placebo / DSR / periods fail; meta-labels cut LIT -$4,253 and ATLAS -$3,473)"
    bad = [p for p, v in r["periods"].items() if p != "ALL" and (v.get("net$") is None or v["net$"] <= 0 or (v.get("PF") or 0) < 1.15)]
    parts = []
    if bad:
        parts.append("net <= 0 or PF < 1.15 in " + ", ".join(bad))
    if r.get("p_dir") is not None and r["p_dir"] >= 0.05:
        parts.append(f"placebo direction p {r['p_dir']}")
    if r.get("p_time") is not None and r["p_time"] >= 0.05:
        parts.append(f"placebo time p {r['p_time']}")
    if r.get("dsr") is not None and r["dsr"] < 0.95:
        parts.append(f"DSR {r['dsr']} < 0.95")
    return "fails: " + "; ".join(parts) if parts else "fails the survivor rule"


def quant_rows():
    g = json.load(open(os.path.join(ROOT, "research", "kit", "golden", "quant_round_1207.json"), encoding="utf-8"))
    rows = []
    for lane, (title, rep, nv, hyp) in LANES.items():
        n = sum(1 for r in g["rows"] if r["lane"] == lane)
        assert n == nv, (lane, n, nv)
        es = lane == "esnq"
        rows.append({"id": f"{D}-quant-{lane}", "date": D, "title": f"Quant round lane: {title}", "family": lane, "level": "family",
                     "hypothesis": hyp, "target": "new", "prereg": {"commit": None, "path": f"scratch:quant/{lane}/DESIGN.md (variants declared before runs; not committed)"},
                     "data": {"source": NQ5 + (" + ES1! 5m" if es else "") + "; VIX/VXN/GEX/COT daily context", "start": "2021-10-18", "end": "2026-12-04"},
                     "splits": QUANT_SPLITS, "costs": COST_Q, "n_variants": nv,
                     "verdict": "REJECTED", "why": f"0 of {nv} pass: every period net > 0 and PF >= 1.15, both placebos p < 0.05, DSR >= 0.95",
                     "report": H + "quant/" + rep, "files": ["research/handoff/2026-12-07/quant/harness.py", "research/kit/quant_round.py"],
                     "touches_live": False, "source_row": "research/kit/golden/quant_round_1207.json"})
    for r in g["rows"]:
        lane = r["lane"]
        es_era = lane == "esnq" and r["variant"][:1] in "ABC"
        row = {"id": f"{D}-quant-{lane}-{slug(r['variant'])}"[:90], "date": D, "title": f"{LANES[lane][0].split(':')[0]}: {r['variant']}",
               "family": lane, "level": "variant", "parent": f"{D}-quant-{lane}", "hypothesis": LANES[lane][3],
               "target": FILTERS.get(r["variant"], "filter:LIT+ATLAS" if lane == "ml" and r["variant"].startswith("B") else "new"),
               "prereg": {"commit": None, "path": f"scratch:quant/{lane}/DESIGN.md"},
               "data": {"source": NQ5 + (" + ES1! 5m" if lane == "esnq" else ""), "start": "2025-04-14" if es_era else "2021-10-18", "end": "2026-12-04"},
               "splits": QUANT_SPLITS, "costs": COST_Q, "n_variants": LANES[lane][2],
               "verdict": "PASS" if r["survivor"] else "REJECTED", "why": why_quant(r), "report": H + "quant/" + LANES[lane][1],
               "touches_live": False, "source_row": f"scratch:quant/{r['source']}"}
        if r["periods"]:
            row["metrics"] = metrics_of(r["periods"])
        t = {k: r[k] for k in ("dsr", "p_dir", "p_time") if r.get(k) is not None}
        if t:
            row["tests"] = {"dsr": t.get("dsr"), "placebo_dir_p": t.get("p_dir"), "placebo_time_p": t.get("p_time")}
        rows.append(row)
    return rows


ORB_SPLITS = [{"name": "2026 Jan-Jun", "start": "2026-01-01", "end": "2026-06-30", "role": "pick"},
              {"name": "2026 Jul-Nov", "start": "2026-07-01", "end": "2026-11-30", "role": "check"},
              {"name": "2021-25", "start": "2021-10-18", "end": "2025-12-31", "role": "check"}]


def other_rows():
    m = lambda **k: k  # noqa: E731
    return [
        {"id": f"{D}-orbres-orb-grid", "date": D, "title": "Classic ORB grid: entry x range x window, stops x targets, confirmations",
         "family": "orb", "level": "family", "hypothesis": "A classic opening-range breakout on NQ passes the pick/check protocol",
         "target": "new", "prereg": {"commit": "1fce2ebe0", "path": H + "orbres/DESIGN.md"},
         "data": {"source": NQ5 + " (1m from 2025-12); ES1! 5m from 2025-04 for C1", "start": "2021-10-18", "end": "2026-11-30"},
         "splits": ORB_SPLITS, "costs": {"comm_rt_usd": 2.90, "slip_ticks_per_side": 1, "unit": "$500 risk"}, "n_variants": 47,
         "metrics": {"2026 Jan-Jun": m(tr_wk=2.7, PF=1.82, usd_mo=1100), "2026 Jul-Nov": m(PF=0.60, usd_mo=-497),
                     "2021-25": m(PF=1.16, usd_mo=283)},
         "tests": {"placebo_dir_p": 0.063, "dsr": 0.32, "dsr_n": 47},
         "verdict": "REJECTED", "why": "picked C3 (15-min range, close outside by 10:30, other-side stop, 1.5R, gap agrees) loses Jul-Nov 2026 and 2025; placebo p 0.063, DSR (N 47) 0.32; Builder 25K 2-week pass 6% / 0.2% / 0.2%",
         "report": H + "orbres/REPORT.md", "files": [H + "orbres/run_a.py", H + "orbres/results_a.json", H + "orbres/trades_final_orb.csv"],
         "touches_live": False, "source_row": "orbres/REPORT.md part A, A3 table row C3"},
        {"id": f"{D}-orbres-atlas-members", "date": D, "title": "ATLAS member angles: EMA, S/R, MACD (1h trend, 5m confirm, wide-OR skip, VIX band/floor)",
         "family": "atlas-member", "level": "family", "hypothesis": "A member-level rule beats live ATLAS in every period",
         "target": "filter:ATLAS", "prereg": {"commit": "1fce2ebe0", "path": H + "orbres/DESIGN.md"},
         "data": {"source": NQ5 + "; VIX daily", "start": "2021-10-18", "end": "2026-11-30"},
         "splits": ORB_SPLITS, "costs": {"comm_rt_usd": 2.90, "slip_ticks_per_side": 1, "unit": "$500 risk"}, "n_variants": 15,
         "verdict": "REJECTED", "why": "nothing beats live on Jan-Jun except the MACD VIX floor 15, which fails Holm over 15 (0.19)",
         "report": H + "orbres/REPORT.md", "files": [H + "orbres/run_b.py", H + "orbres/results_b.json", H + "orbres/run_c.py", H + "orbres/results_c.json"],
         "touches_live": False, "source_row": "orbres/REPORT.md part B"},
        {"id": f"{D}-orbres-atlas-macd-vixfloor15", "date": D, "title": "ATLAS MACD member: skip when yesterday's VIX < 15",
         "family": "atlas-member", "level": "variant", "parent": f"{D}-orbres-atlas-members",
         "hypothesis": "MACD trades after a VIX close < 15 lose; skipping them adds $ in every period", "target": "filter:ATLAS",
         "prereg": {"commit": "1fce2ebe0", "path": H + "orbres/DESIGN.md"},
         "data": {"source": NQ5 + "; VIX daily", "start": "2021-10-18", "end": "2026-11-30"},
         "splits": ORB_SPLITS, "costs": {"comm_rt_usd": 2.90, "slip_ticks_per_side": 1, "unit": "$500 risk"}, "n_variants": 15,
         "metrics": {"2026 Jan-Jun": m(usd_mo=8251), "2026 Jul-Nov": m(usd_mo=3748), "2021-25": m(usd_mo=-1033)},
         "tests": {"random_skip_p": 0.012, "sign_flip_p": 0.013, "holm_p": 0.19},
         "verdict": "LEAD", "why": "ATLAS book $/mo live -> floor 8,018 -> 8,251 / 3,592 -> 3,748 / -1,565 -> -1,033, but Holm (15) 0.19 fails and floor 17 is worse than live (knife edge); paper shadow only, re-check after ~3 months forward",
         "report": H + "orbres/REPORT.md", "touches_live": False, "source_row": "orbres/REPORT.md part B MACD VIX floor"},
        {"id": f"{D}-orb-drivet-retest", "date": D, "title": "Drive-T (opening-drive ORB) honest re-test + product fit",
         "family": "orb", "level": "family", "hypothesis": "Drive-T base and its S3 extras survive a Jan-Jun-only pick and fit a prop product",
         "target": "new", "prereg": {"commit": "c5823239c", "path": H + "orb/retest.py"},
         "data": {"source": NQ5, "start": "2021-10-18", "end": "2026-12-03"}, "splits": [
             {"name": "2026 Jan-Jun", "start": "2026-01-01", "end": "2026-06-30", "role": "pick"},
             {"name": "2026 Jul-Nov", "start": "2026-07-01", "end": "2026-11-30", "role": "check"},
             {"name": "2021-25", "start": "2022-01-01", "end": "2025-12-31", "role": "check"}],
         "costs": {"comm_rt_usd": 1.90, "slip_ticks_per_side": 1, "unit": "1 MNQ"}, "n_variants": 50,
         "metrics": {"2026 Jan-Jun": m(tr_wk=2.5, PF=1.19, net_usd=2030), "2026 Jul-Nov": m(PF=1.84, net_usd=4713, usd_mo=948, max_dd_usd=935),
                     "2021-25": m(PF=1.25, net_usd=13574, usd_mo=299, max_dd_usd=3095)},
         "tests": {"selection_null_p": 0.08, "dsr_n50": 0.90, "dsr_n450_sd03": 0.50},
         "verdict": "PAPER-SHADOW", "why": "base real but thin (DSR under 0.95 at a realistic trial spread); S3 extras do not survive an honest re-pick; at most ~$40/month per Builder 25K; base + S3 already in the paper shadow since 2026-12-04, no new lane",
         "report": H + "orb/REPORT.md", "files": [H + "orb/retest.py", H + "orb/retest_out.json", H + "orb/productfit.py"],
         "touches_live": False, "source_row": "orb/REPORT.md s1 table, Drive-T base row"},
        {"id": f"{D}-of2-orderflow-53d", "date": D, "title": "Order flow on 53 days: 7 textbook ideas x 3 variants + OF as a LIT/ATLAS filter",
         "family": "orderflow", "level": "family", "hypothesis": "Tick order flow (delta, imbalance, big lots, value area) gives an NQ edge",
         "target": "new", "prereg": {"commit": None, "path": H + "of2/DESIGN.md"},
         "data": {"source": "NinjaTrader NQ futures ticks (PC recorder), 5m summaries", "start": "2026-09-28", "end": "2026-11-26"},
         "splits": [{"name": "A", "start": "2026-09-28", "end": "2026-10-30", "role": "pick"},
                    {"name": "B", "start": "2026-10-31", "end": "2026-11-26", "role": "check"}],
         "costs": {"comm_rt_usd": 1.90, "slip_ticks_per_side": 1, "unit": "1 MNQ"}, "n_variants": 42,
         "metrics": {"S4 delta flip after sweep": m(trades=11, PF=2.08, net_usd=681), "S6 large-lot fade": m(trades=20, PF=1.68, net_usd=551)},
         "tests": {"S4_luck_p": 0.14, "S6_luck_p": 0.05},
         "verdict": "LEAD", "why": "S4 and S6 are leads only (10-29 trades each, 42 variants: 2-4 p < 0.10 expected by luck); OF as a LIT/ATLAS filter NO (LIT wins when flow is against it); carried into TRIDENT",
         "report": H + "of2/REPORT.md", "files": [H + "of2/of_candidates.py"], "touches_live": False, "source_row": "of2/REPORT.md table"},
        {"id": f"{D}-of-poseidon-drivestack", "date": D, "title": "POSEIDON drive-stack: Drive-T gated by stacked imbalances with the drive",
         "family": "orderflow", "level": "variant", "hypothesis": "Drive-T days whose drive carries stacked imbalances (and no flow against it) are the good ones",
         "target": "new", "prereg": {"commit": None, "path": "engine/of_drivestack.py (rule frozen before the run)"},
         "data": {"source": "NinjaTrader NQ futures ticks (PC recorder), 5m summaries", "start": "2026-09-28", "end": "2026-11-25"},
         "splits": [{"name": "53 cloud days", "start": "2026-09-28", "end": "2026-11-25", "role": "in-sample"}],
         "costs": {"comm_rt_usd": 1.90, "slip_ticks_per_side": 1, "unit": "1 MNQ"}, "n_variants": 1,
         "metrics": {"53 cloud days": m(trades=9, tr_wk=1.05, PF=5.02, net_usd=3223, usd_mo=1624, max_dd_usd=625)},
         "tests": {"random_gate_p": 0.025},
         "verdict": "NOT-YET", "why": "all 9 trades sit inside the days the lead was found on; without the best two trades +$831; the pre-registered 319-day PC year test decides (30+ OOS trades, PF >= 1.3, beats plain Drive-T, both 2026 halves >= $0)",
         "report": H + "of/REPORT.md", "files": [H + "of/drive_stack.py", H + "of/drive_stack_result.json"], "touches_live": False,
         "source_row": "of/REPORT.md s2 table"},
        {"id": f"{D}-trident-orderflow-spec", "date": D, "title": "TRIDENT order-flow strategy (sweep + delta flip, VIX-band target): pre-registered",
         "family": "orderflow", "level": "family", "hypothesis": "The of2 leads S4 (delta flip after a sweep) and S6 (large-lot fade) hold out of sample on the PC's tick year",
         "target": "new", "prereg": {"commit": "0408bcdb2", "path": "research/orderflow/strategy/SPEC.md (branch day-ofstrat; not on pc at 044a7f543)"},
         "data": {"source": "NinjaTrader NQ futures ticks on the PC (aggressor side), VIX daily", "start": "2025-11-28", "end": "2026-12-04"},
         "splits": [{"name": "PICK", "start": "2026-01-01", "end": "2026-06-30", "role": "pick"},
                    {"name": "CHECK", "start": "2026-07-01", "end": "2026-11-30", "role": "check"},
                    {"name": "discovery (in-sample forever)", "start": "2026-09-27", "end": "2026-11-26", "role": "in-sample"}],
         "costs": {"comm_rt_usd": 1.90, "slip_ticks_per_side": 1, "unit": "$250 risk (and 1 micro)"}, "n_variants": 5,
         "verdict": "PRE-REGISTERED", "why": "rules frozen before any result (3 pickable A / AL / AB + 2 controls A2R / APX); the PC's nightly test on its own ticks decides; the cloud53 replay is in-sample and proves nothing",
         "report": H + "of2/REPORT.md", "files": ["research/orderflow/strategy/SPEC.md (day-ofstrat)", "research/orderflow/strategy/cloud53.json (day-ofstrat 1997ff333)"],
         "touches_live": False, "source_row": "git show 0408bcdb2:research/orderflow/strategy/SPEC.md"},
        {"id": f"{D}-wsbrain-labels-prereg", "date": D, "title": "Market Brain labels (rates, dollar, risk-off, small caps, thin book, pulled level) as LIT/ATLAS filters: pre-registered",
         "family": "filter-context", "level": "family", "hypothesis": "Shock / stress / thin-book labels known before the trade mark one-way days where sweeps keep running",
         "target": "filter:LIT+ATLAS", "prereg": {"commit": "f5b7e6989", "path": H + "wsbrain/PREREG.md"},
         "data": {"source": "NinjaTrader minute bars ZN/6E/RTY/GC (to export), NinjaTrader depth (forward only)", "start": "2021-01-01", "end": "2026-12-07"},
         "splits": [{"name": "2026 Jan-Jun", "start": "2026-01-01", "end": "2026-06-30", "role": "pick"},
                    {"name": "2026 Jul-Dec", "start": "2026-07-01", "end": "2026-12-31", "role": "check"},
                    {"name": "2021-25", "start": "2021-01-01", "end": "2025-12-31", "role": "check"}],
         "costs": {"comm_rt_usd": 1.90, "slip_ticks_per_side": 1, "unit": "live fills as in the edge-context study"}, "n_variants": 12,
         "verdict": "PRE-REGISTERED", "why": "6 labels x {LIT, ATLAS} = 12 tests, Holm over 12; W1-W4 wait for a NinjaTrader minute-bar export, B1-B2 are forward only (~June 2027)",
         "report": H + "wsbrain/PREREG.md", "touches_live": False, "source_row": "wsbrain/PREREG.md"},
        {"id": f"{D}-blitz-replay", "date": D, "title": "BLITZ full-history replay (today's rule) + graduation gate g3",
         "family": "scalp", "level": "variant", "hypothesis": "BLITZ's 2026 edge holds on 2021-25", "target": "new", "prereg": None,
         "data": {"source": "TradingView NQ1! 1m (2026) and 5m (2021-25) exports", "start": "2021-10-18", "end": "2026-12-03"},
         "splits": [{"name": "2026 Jan-Jun", "start": "2026-01-01", "end": "2026-06-30", "role": "report"},
                    {"name": "2026 Jul-Dec3", "start": "2026-07-01", "end": "2026-12-03", "role": "report"},
                    {"name": "2021-25", "start": "2021-10-18", "end": "2025-12-31", "role": "check"}],
         "costs": {"comm_rt_usd": 1.90, "slip_ticks_per_side": 1, "unit": "1 MNQ"}, "n_variants": 1,
         "metrics": {"2026 Jan-Jun": m(trades=221, tr_wk=8.6, PF=1.74, usd_mo=939, max_dd_usd=1171),
                     "2026 Jul-Dec3": m(trades=176, tr_wk=7.9, PF=1.36, usd_mo=557, max_dd_usd=1254),
                     "2021-25": m(trades=1869, tr_wk=8.7, PF=1.05, usd_mo=58, max_dd_usd=3788)},
         "verdict": "REJECTED", "why": "fails the proof protocol on 2021-25 (PF 1.05, 90% low 0.92; 2024 -$104/month); BLITZ stays hidden paper; owner retired it as a pillar 12-07",
         "report": H + "blitz/REPORT.md", "files": [H + "blitz/replay.py", H + "blitz/replay.json"], "touches_live": False, "source_row": "blitz/REPORT.md VERDICT"},
        {"id": f"{D}-quant-portfolio-mc", "date": D, "title": "Portfolio MC: LIT on Builder 50K, ATLAS on Builder 25K, both on one 50K",
         "family": "eval-mc", "level": "family", "hypothesis": "Running both bots on one 50K beats today's two-account setup",
         "target": "portfolio", "prereg": None,
         "data": {"source": "LIT/ATLAS backtest replay on TradingView NQ1! 5m (bot P&L to 2026-10-16)", "start": "2021-10-19", "end": "2026-10-16"},
         "splits": [{"name": "2021-24", "start": "2021-10-19", "end": "2024-12-31", "role": "report"},
                    {"name": "2025", "start": "2025-01-01", "end": "2025-12-31", "role": "report"},
                    {"name": "2026H1", "start": "2026-01-01", "end": "2026-06-30", "role": "report"},
                    {"name": "2026Jul-Oct16", "start": "2026-07-01", "end": "2026-10-16", "role": "report"}],
         "costs": COST_Q, "n_variants": 3,
         "tests": {"A_pass_pct": [21.9, 25.4, 95.7, 88.2], "B_pass_pct": [24, 25, 86, 78], "C_pass_pct": [30, 29, 93, 90]},
         "verdict": "KEEP", "why": "A + B (today's setup) kept; C (both bots on one 50K) is not better money, only fewer accounts: owner decision; 2021-25 conditions give ~25% eval pass, not 90%",
         "report": H + "quant/FINAL_REPORT.md", "files": ["research/kit/mc.py"], "touches_live": False, "source_row": "quant/FINAL_REPORT.md s3 + scratch:quant/combine/mc_results.json"},
        {"id": f"{D}-payodds-fleet-stagger", "date": D, "title": "Fleet stagger: split strategy / half size / 0.75x evals vs today's same-signal fleet",
         "family": "eval-mc", "level": "family", "hypothesis": "Staggering the fleet keeps copies from dying together without losing $",
         "target": "portfolio", "prereg": None,
         "data": {"source": "LIT/ATLAS backtest replay on TradingView NQ1! 5m", "start": "2021-10-19", "end": "2026-10-16"},
         "splits": [{"name": "Jan-Jun", "start": "2026-01-01", "end": "2026-06-30", "role": "report"},
                    {"name": "Jul-Oct", "start": "2026-07-01", "end": "2026-10-16", "role": "report"},
                    {"name": "2021-25", "start": "2021-10-19", "end": "2025-12-31", "role": "report"}],
         "costs": COST_Q, "n_variants": 7,
         "tests": {"V0_paid_usd": [31276, 18098, 491], "V3b_paid_usd": [25755, 15850, 418]},
         "verdict": "REJECTED", "why": "copies do die together, but every split/stagger pays less in every period (survival only comes from trading less)",
         "report": H + "payodds/REPORT.md", "touches_live": False, "source_row": "payodds/REPORT.md B"},
        {"id": f"{D}-payodds-payout-1600", "date": D, "title": "ATLAS first payout once $500 sits above the buffer ($1,600 not $1,350)",
         "family": "eval-mc", "level": "variant", "hypothesis": "Waiting for $1,600 before the first payout pays more over 6 months",
         "target": "account", "prereg": None,
         "data": {"source": "LIT/ATLAS backtest replay on TradingView NQ1! 5m", "start": "2021-10-19", "end": "2026-10-16"},
         "splits": [{"name": "Jan-Jun", "start": "2026-01-01", "end": "2026-06-30", "role": "report"},
                    {"name": "Jul-Oct", "start": "2026-07-01", "end": "2026-10-16", "role": "report"},
                    {"name": "2021-25", "start": "2021-10-19", "end": "2025-12-31", "role": "report"}],
         "costs": COST_Q, "n_variants": 4,
         "tests": {"delta_usd": [147, 87, 13], "die_before_first_payout_pts_bad_markets": 5},
         "verdict": "OWNER-DECISION", "why": "+$147 / +$87 / +$13 over 6 months (+-11 / 8 / 5), +5 pts die-before-first-payout in bad markets: owner yes/no",
         "report": H + "payodds/REPORT.md", "touches_live": False, "source_row": "payodds/REPORT.md C"},
    ]


def main():
    rows = quant_rows() + other_rows()
    for r in rows:   # drop empty placeholder metric dicts (never write made-up zeros)
        if "metrics" in r:
            r["metrics"] = {k: v for k, v in r["metrics"].items() if v and any(x is not None for x in v.values())}
            if not r["metrics"]:
                del r["metrics"]
    owned = {r["id"] for r in rows}
    keep = [r for r in C.load() if r.get("id") not in owned]
    with open(C.DEFAULT, "w", encoding="utf-8") as f:
        for r in keep + rows:
            f.write(json.dumps(r, separators=(",", ":"), ensure_ascii=False) + "\n")
    errs = C.validate_file()
    print(f"wrote {len(rows)} back-fill rows (+{len(keep)} kept) -> {C.DEFAULT}; problems: {len(errs)}")
    for e in errs[:20]:
        print("  ", e)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
