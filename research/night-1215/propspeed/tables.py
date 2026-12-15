"""Owner tables from results*.json (helper research 2026-12-15). python -X utf8 research/night-1215/propspeed/tables.py > tables.md"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, "results.json")))
LBL = {"B50": "Builder 50K $91.80", "B25": "Builder 25K $63", "R25": "Rapid EOD 25K $97.20", "R50": "Rapid EOD 50K $165"}
BK = {"LIT": "LIT only", "ATLAS": "ATLAS only", "BOTH": "LIT + ATLAS", "LIT>BOTH": "LIT eval, both funded",
      "HALF": "LIT + half ATLAS eval, both funded", "NY930": "LIT + ATLAS from 9:30", "R50LIT.5": "both, LIT x0.5 eval (R50 preset)"}
for s, nm in (("mc:H2", "Jul-Oct 2026-like (base case)"), ("mc:H1", "Jan-Jun 2026-like"), ("mc:REF", "2021-25-like (bad market)"),
              ("start:2026", "real 2026 start dates (81 starts, Jan 2 - Apr 13)"), ("start:REF", "real 2021-25 start dates (318 starts)")):
    print(f"\n### {nm}\n")
    print("| Account | Bots | 1st eval pass / fail | median sessions to pass | paid in 6 mo | median sessions to 1st payout | payouts | to you | fees (p90) | **net 6 mo** | $/month | worst 10% | net < $0 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    rows = sorted(d["rows"].items(), key=lambda kv: -kv[1]["mc:H2"]["net"])
    for c, v in rows:
        k, b = c.split(":")
        r = v[s]
        print(f"| {LBL[k]} | {BK[b]} | {r['eval_pass']:.0f}% / {r['eval_fail']:.0f}% | {r['days_to_pass_med'] or '-'} | {r['paid_any']:.0f}% | "
              f"{r['days_to_first_pay_med'] or '-'} | {r['payouts']:.1f} | ${r['owner']:,} | ${r['fees']:,.0f} (${r['fees_p90']:,.0f}) | "
              f"**${r['net']:,}** | ${r['net_per_month']:,} | ${r['net_p10']:,} | {r['p_net_below_0']:.0f}% |")
