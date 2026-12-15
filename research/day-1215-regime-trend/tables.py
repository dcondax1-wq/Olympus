"""Builds the markdown tables for RESULT.md from results.json (no new computation). -> tables.md"""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
o = json.load(open(os.path.join(H, "results.json")))
S = list(o["when"])
L = ["## WHEN: monthly net $ per micro (trades) 2024-01 .. 2026-12-11, with the month's mean prior-day regime", "",
     "| month | " + " | ".join(S) + " | VIX | GEX $bn | VIX/VIX3M | ADR pts | ADR5/20 | ON/ADR |", "|" + "---|" * (len(S) + 7)]
mons = [r["m"] for r in o["when"][S[0]]["monthly"]]
for i, m in enumerate(mons):
    cells = []
    for s in S:
        r = o["when"][s]["monthly"][i]
        cells.append(f"{r['net']:+,} ({r['n']})" if r["n"] else "-")
    r = o["when"][S[0]]["monthly"][i]
    f = lambda v, p=1: "-" if v is None or v != v else f"{v:.{p}f}"
    L.append(f"| {m}{' IS' if m < o['oos_from'] else ''} | " + " | ".join(cells) +
             f" | {f(r['vix'])} | {f(r['gex'],2)} | {f(r['vixr'],2)} | {f(r['adr'],0)} | {f(r['adrx'],2)} | {f(r['onr'],2)} |")
L += ["", "Spearman (monthly net $ vs the month's mean regime value; descriptive, every month, in-sample by nature):", "",
      "| setup | VIX | GEX | VIX/VIX3M | ADR | ADR5/20 | ON/ADR |", "|---|---|---|---|---|---|---|"]
for s in S:
    c = o["when"][s]["spearman_net_vs"]
    L.append(f"| {s} | " + " | ".join(str(c[k]) for k in ("vix", "gex", "vixr", "adr", "adrx", "onr")) + " |")
L += ["", "## Did each hypothesis hold? mean $ per trade per micro, favoured bucket vs the opposite (2024 in-sample -> OOS 2025-26)", "",
      "| setup | " + " | ".join(f"H{i}" for i in range(1, 9)) + " |", "|---|" + "---|" * 8]
for s in S:
    b = o["setups"][s]["buckets"]
    cells = []
    for i in range(1, 9):
        fa, op = b[f"H{i}_fav"], b[f"H{i}_opp"]
        g = lambda v: "-" if v is None else f"{v:+.0f}"
        cells.append(f"{g(fa['all_mean'] if False else None) if False else ''}OOS {g(fa['oos_mean'])} vs {g(op['oos_mean'])} (n {fa['oos_n']}/{op['oos_n']})")
    L.append(f"| {s} | " + " | ".join(cells) + " |")
L += ["", "## Gate results, OUT OF SAMPLE 2025-01 .. 2026-12-11 (per micro, $2.90 costs in)", "",
      "| variant | trades | /wk | win % | PF | net $ | $/mo | max DD $ | stress net | 2025 | 2026H1 | 2026H2 | B25K pass/fail 10d | B25K pass/fail/stuck 30d | B50K pass/fail 30d | p_dir | Holm | p_gate | no LIT/ATLAS day % | 2024 IS net / PF | verdict |",
      "|" + "---|" * 21]
for k, r in o["variants"].items():
    sp, b25, b50, i24 = r["spans"], r["b25"], r["b50"], r.get("is2024") or {}
    v = "reference" if r["survivor"] is None else ("**SURVIVOR**" if r["survivor"] else "rejected")
    name = f"**{k}**" if r["survivor"] else k
    L.append(f"| {name} | {r['n']} | {r['tpw']} | {r['win']} | {r['pf']} | {r['net']:+,} | {r['pm']:+,} | {r['dd']:,} | {r['stress']:+,} | "
             f"{sp['2025']['net']:+,} | {sp['2026H1']['net']:+,} | {sp['2026H2']['net']:+,} | {b25.get('pass10')} / {b25.get('fail10')} | "
             f"{b25.get('pass30')} / {b25.get('fail30')} / {b25.get('stuck30')} | {b50.get('pass30')} / {b50.get('fail30')} | {r['p_dir']} | {r.get('p_holm', '-')} | "
             f"{r.get('p_gate') if r.get('p_gate') is not None else '-'} | {r.get('no_bot_day_pct')} | "
             f"{(str(i24.get('net')) + ' / ' + str(i24.get('pf'))) if i24 else 'n/a (WF)'} | {v} |")
L += ["", "WF picks per OOS month (2025-01 ..): " ]
for s, p in o["picks"].items():
    L.append(f"- {s}: " + " ".join(v for _, v in sorted(p.items())))
open(os.path.join(H, "tables.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L[:3]))
