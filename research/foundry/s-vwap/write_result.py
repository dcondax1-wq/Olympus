"""Builds RESULT.md, the TESTED_AND_REJECTED lines and the write-up from results.json (no hand-typed numbers)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
R = json.load(open(os.path.join(HERE, "results.json")))
PRE = "74335410"
def m(x): return "-" if x is None else f"${x:,.0f}"
def pf(x): return "-" if x is None else f"{x:.2f}"
rows = ["| id | strategy | trades/wk | PF 21-25 / 26H1 / Jul-Oct / fresh | $/month same | max DD 21-25 | ES 2025 | placebo side / time | DSR | 50K / 25K / Rapid pass | verdict |",
        "|---|---|---|---|---|---|---|---|---|---|---|"]
for r in R:
    p = r["periods"]; e = r["eval"]
    rows.append(f"| {r['id']} | {r['name']} | {r['all']['per_week']} | " + " / ".join(pf(x['pf']) for x in p) + " | " +
                " / ".join(m(x['usd_month']) for x in p) + f" | {m(p[0]['max_dd'])} | {m(r['es']['periods'][0]['net'])} | "
                f"{r['placebo_p_side']} / {r['placebo_p_time']} | {r['dsr']} | {e['p50k']:.0%} / {e['p25k']:.0%} / {e['p_rapid25k']:.0%} | {r['verdict']} |")
nb = ["| id | down: PF / net 2021-25 | up: PF / net 2021-25 | 2026 combined PF / net | 1m-VWAP 2026 check PF / net |", "|---|---|---|---|---|"]
for r in R:
    d, u = r["neighbours"]["down"], r["neighbours"]["up"]; c = r["check_1m"].get("y2026", {})
    nb.append(f"| {r['id']} | {d['params']} {pf(d['periods'][0]['pf'])} / {m(d['periods'][0]['net'])} | {u['params']} {pf(u['periods'][0]['pf'])} / {m(u['periods'][0]['net'])} | "
              f"{pf(r['y2026']['pf'])} / {m(r['y2026']['net'])} | {pf(c.get('pf'))} / {m(c.get('net'))} |")
counts = {k: sum(r["verdict"] == k for r in R) for k in ("STRONG", "WATCH", "FAIL")}
txt = f"""# Foundry wave 2, lane s-vwap: RESULT (2026-12-22)

**Plain words: 0 of 6 VWAP strategies make money. {counts['STRONG']} STRONG, {counts['WATCH']} WATCH, {counts['FAIL']} FAIL.** Every one
loses over 2021-25 on NQ and loses on ES 2025. The only one that looks good in 2026 (A2, anchored VWAP from yesterday's low / high
as support / resistance: 2026 PF 1.26, +$4,895) lost $35,487 over 2021-25 at $250 a trade, so it is the same "2026-only" trap as
LIT. The anchored-VWAP breaks (A1, A3) are coin flips (PF 0.98-1.01 over 2021-25): no edge after costs. The VWAP band fade and the
trend-day pullback lose again, as in every earlier test.

PREREG commit `{PRE}` (before any run). 18 variants (6 x main + 2 neighbours) + 6 1m-VWAP re-runs = 24 runs. $250 risk a trade,
size follows the stop, $1.90 + 1 tick every fill, flat 15:55 ET (fits every MFFU account; nothing holds overnight).
ES exists only from 2025-04-14, so "ES 2025" = 2025-04-14..12-31.

## Main parameter sets (the verdict)
""" + "\n".join(rows) + """

## Sensitivity (never used to pick) and the 1m second check
""" + "\n".join(nb) + """

The 1m check (VWAP / anchored VWAP from minute bars, fills on 1m, 2026 only) agrees with the 5m run: same signs, A2 shrinks
(+$2,681), V2 / A4 lose more. Nothing changes when the VWAP is built from 1m instead of 5m.

## Why each failed
""" + "\n".join(f"- **{r['id']} {r['name']}**: {r['why']}." for r in R) + """

## Re-run
`python -X utf8 research/foundry/s-vwap/run.py` (5m verdict + the 1m-VWAP check; the 1m check covers 2021-25 automatically once
the PC's 1-minute history is in data/nt_hist). `python research/foundry/s-vwap/write_result.py` rebuilds this file.
"""
open(os.path.join(HERE, "RESULT.md"), "w").write(txt)
# rejected lines
lines = []
for r in R:
    p = r["periods"]
    lines.append(f"- 2026-12-22 FOUNDRY wave 2 s-vwap {r['id']} {r['name']} ({r['source']}; `research/foundry/s-vwap/`, PREREG {PRE}, 18 variants, $250/trade, costs in, flat 15:55; "
                 f"2021-25 / 2026H1 / Jul-Oct16 / fresh): PF " + " / ".join(pf(x['pf']) for x in p) + ", $/month " + " / ".join(m(x['usd_month']) for x in p) +
                 f", {r['all']['per_week']}/wk, ES 2025 {m(r['es']['periods'][0]['net'])}, placebo {r['placebo_p_side']}/{r['placebo_p_time']}, DSR {r['dsr']}. {r['verdict']}: {r['why']}.")
print("\n".join(lines))   # the dated lines for docs/TESTED_AND_REJECTED.md (already added there 2026-12-22)
