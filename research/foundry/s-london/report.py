"""s-london: RESULT.md + docs/TESTED_AND_REJECTED.md lines + research/writeups note from results.json (run.py first)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
R = json.load(open(os.path.join(HERE, "results.json")))
PRE = "18c03d27"


def f(v, money=True):
    if v is None:
        return "-"
    return f"{v:+,.0f}" if money else f"{v}"


def line(r):
    P = r["periods"]
    return (f"| {r['id']} | {r['name']} | " + " / ".join(f(p['net']) for p in P) + " | " + " / ".join(f(p['usd_month']) for p in P)
            + " | " + " / ".join(str(p['pf']) for p in P) + " | " + " / ".join(f"{p['per_week']:.1f}" for p in P)
            + f" | ${r['all']['max_dd']:,.0f} | {r['placebo_p_side']} / {r['placebo_p_time']} | {r['dsr']} | {f(r['es']['periods'][0]['net'])} | "
            + " / ".join(f(n['periods'][0]['net']) for n in r['neighbours']) + f" | {r['verdict']} |")


cnt = {k: sum(r["verdict"] == k for r in R) for k in ("STRONG", "WATCH", "FAIL")}
hdr = ("| id | rule | net $ P1 / P2 / P3 / fresh | $/month | PF | trades/wk | max DD (all) | placebo p side / time | DSR | ES 2025 Apr-Dec | "
       "neighbours 2021-25 net | verdict |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
rows = "\n".join(line(r) for r in R)
def pe(p, d):
    return "-" if p is None else f"{p}% / {d} days"


ev = "\n".join(f"- {r['id']}: 50K {pe(r['eval'].get('p50k'), r['eval'].get('days50k'))}, 25K {pe(r['eval'].get('p25k'), r['eval'].get('days25k'))}; corr LIT {r['corr_live'].get('lit_usd')} / ATLAS {r['corr_live'].get('atlas_usd')}" for r in R)
why = "\n".join(f"- {r['id']}: {r['why']}" for r in R)
open(os.path.join(HERE, "RESULT.md"), "w").write(f"""# s-london (Foundry wave 4, night 12-23): the London-session family - RESULT

**Plain words: {cnt['STRONG']} STRONG, {cnt['WATCH']} WATCH, {cnt['FAIL']} FAIL.** No London-session rule makes money in every period
once costs are in. The Asia-box break held to the NY open, the London-trend pullback at the NY open, the London extreme as the NY
target, Raschke's first hour at 03:00, and each of them with ES confirmation (plus O1 + ES) all lose at least one period. Nothing
changes live. PREREG commit {PRE} (committed alone, before any run); 36 variants.

All $ at $250 risk a trade (size follows the stop), costs in ($1.90 a micro round trip + 1 tick every fill), NQ 5m.
Periods P1-P3 + fresh: 2021-10..2025-12 / 2026 H1 / 2026 Jul1-Oct16 / fresh Oct17-Dec17. ES-confirmed rows (E) exist only from
2025-05 (ES 5m starts 2025-04-14): their P1 = 2025 May-Dec. Every trade closes the same CME day: fits every MFFU account.

{hdr}
{rows}

## Eval (Builder 50K $91.80 / 25K $63-$43; 2026 H1 starts, pass % / median days; '-' = no eval finished) and correlation
{ev}

## The 3 closest and why they fail
1. **L3 London extreme as the NY target:** wins all three 2026 windows (+$190 / +$115 / +$270 a month, PF 1.88 / 2.18 / 2.10) but
   loses 2021-25 (-$679, PF 0.94), both neighbours lose 2021-25 (-$1,240 / -$356), placebo p 0.20 / 0.22, ES 2025 -$988. A 2026-only effect.
2. **O1E = O1 + ES confirmation:** the ES filter does NOT rescue O1: 2025 May-Dec +$80 (PF 1.02), Jul-Oct now LOSES (-$277), placebo
   0.21 / 0.24, DSR 0.05. Fewer trades, no better edge.
3. **L5 Raschke first hour at 03:00:** +$13.4k over 2021-25 (PF 1.09) and +$957 a month in 2026 H1, side placebo p 0.035, but loses
   Jul-Oct (-$114/mo) and fresh (-$1,160/mo), ES 2025 -$9.5k, DSR 0.02. The usual flip: worked until mid-2026, stopped.

ES confirmation made 3 of 5 rules worse (L1, L5, O1) and the other 2 only smaller; it is not the missing piece.
Eval: no rule passes reliably (best 25K 36% L5, which then loses the second half of 2026); L1E's 50K 100% is 114 days = stalls, not a pass.

## Why each failed (the gauntlet checks)
{why}

## Skipped (already tested, not re-run; PREREG section 1)
Asia box stop-entry break with a 1x box target (ORB), London ORB either side, London killzone reversal / AMD / CISD / NY reversal of
the London H/L (ICT), London move faded at the NY open (11-17 hunt), O1 unfiltered (s-overnight), popular ICT London breakout.

## Re-run
`python -X utf8 research/foundry/s-london/run.py` (~35 min with placebos; `--quick` 8 min) then `python research/foundry/s-london/report.py`.
""")

rej = []
for r in R:
    if r["verdict"] != "FAIL":
        continue
    P = r["periods"]
    rej.append(f"- 2026-12-23 FOUNDRY W4 s-london {r['id']} {r['name']} ({r['source']}) (`research/foundry/s-london/`, PREREG {PRE}, 36 variants, "
               f"NQ 5m, $250 risk, costs in; 2021-25 / 2026H1 / Jul1-Oct16 / fresh Oct17-Dec17"
               + ("; E row: P1 = 2025 May-Dec only" if r["id"].endswith("E") else "") + "): net "
               + " / ".join(f"${p['net']:+,.0f}" for p in P) + ", $/mo " + " / ".join(f"{p['usd_month']:+,.0f}" for p in P)
               + ", PF " + " / ".join(str(p['pf']) for p in P) + f", {P[0]['per_week']:.1f}/wk, placebo {r['placebo_p_side']} / "
               f"{r['placebo_p_time']}, DSR {r['dsr']}, ES 2025 ${r['es']['periods'][0]['net']:+,.0f}. FAIL.")
open(os.path.join(HERE, "rejected_lines.md"), "w").write("\n".join(rej) + "\n")
print(open(os.path.join(HERE, "RESULT.md")).read())
