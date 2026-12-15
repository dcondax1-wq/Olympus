"""Print the RESULT.md tables from results.json."""
import json
import os

R = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")))
S = ["2021-25", "2026H1", "2026H2"]
print("| Variant | tr/wk 2026 | PF 21-25 / H1 / H2 | net $ 21-25 / H1 / H2 | $/mo 21-25 / H1 / H2 | max DD $ (worst span) "
      "| 50K eval pass % 21-25 / H1 / H2 (median days) | placebo p (Holm) | PASS |")
print("|---|---|---|---|---|---|---|---|---|")
for n, r in R.items():
    sp = r["spans"]
    f = lambda k: " / ".join(f"{sp[s][k]:,.0f}" if isinstance(sp[s][k], (int, float)) and k != "pf" else str(sp[s][k]) for s in S)
    ev = " / ".join(f"{sp[s]['eval']['pass_pct']}" + (f" ({sp[s]['eval']['median_days']:.0f}d)" if sp[s]['eval']['median_days'] else "") for s in S)
    dd = max(sp[s]["max_dd"] for s in S)
    print(f"| {n} | {r['per_wk_2026']} | {f('pf')} | {f('net')} | {f('per_mo')} | {dd:,.0f} | {ev} | "
          f"{r['placebo']['p']} ({r['placebo']['p_holm']}) | {'PASS' if r['PASS'] else 'FAIL'} |")
print()
print("| Variant | 1-micro net $ 21-25 / H1 / H2 | 1-micro PF | top-2 trades share of net (H1 / H2) |")
print("|---|---|---|---|")
for n, r in R.items():
    sp = r["spans"]
    print(f"| {n} | " + " / ".join(f"{sp[s]['net_1micro']:,.0f}" for s in S) + " | "
          + " / ".join(str(sp[s]["pf_1micro"]) for s in S) + " | "
          + " / ".join(str(sp[s]["top2_share"]) for s in S[1:]) + " |")
