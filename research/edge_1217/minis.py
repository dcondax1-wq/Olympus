"""Night 1217: the NQ-mini cost lever on the day-1215 AMT rules (DESIGN.md "Costs" mini variant). Re-uses research/day-1215-amt/amt.py
unchanged; only the cost per micro-equivalent changes: $2.90 (MNQ) vs $1.468 (NQ minis, MFFU $4.68 a mini + 1 tick each side).

    python -X utf8 research/edge_1217/minis.py      # -> minis.json
"""
import importlib.util, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
spec = importlib.util.spec_from_file_location("amt1215", os.path.join(ROOT, "research", "day-1215-amt", "amt.py"))
amt = importlib.util.module_from_spec(spec); spec.loader.exec_module(amt)
SP = {"2021-25": ("2021-10-17", "2025-12-31"), "2026H1": ("2026-01-01", "2026-06-30"), "2026H2": ("2026-07-01", "2026-10-31"),
      "NovDec": ("2026-11-01", "2026-12-31")}
days = amt.load()
out = {}
for rule in amt.RULES:
    T = amt.trades(days, rule)
    row = {}
    for sp, (a, z) in SP.items():
        TT = [t for t in T if a <= t["day"] <= z]
        nd = len([x for x in days if a <= x.date <= z])
        r = {}
        for tag, c in (("micro", 2.90), ("mini", 1.468), ("gross", 0.0)):
            u = np.array([t["pts"] * amt.PV - c for t in TT]) if TT else np.array([])
            g, l = u[u > 0].sum(), -u[u < 0].sum()
            r[tag] = {"n": len(u), "pf": round(g / l, 2) if l > 0 else None, "net": round(float(u.sum())),
                      "mo": round(float(u.sum()) / (nd / 21.0)) if nd else None}
        row[sp] = r
    ok = all(row[s]["mini"]["n"] and row[s]["mini"]["net"] > 0 and (row[s]["mini"]["pf"] or 0) >= 1.15 for s in ("2021-25", "2026H1", "2026H2"))
    row["passes_bar_with_minis"] = ok
    out[rule] = row
    print(rule, " | ".join(f"{s}: micro PF {row[s]['micro']['pf']} / mini PF {row[s]['mini']['pf']} / gross PF {row[s]['gross']['pf']} (n {row[s]['micro']['n']})" for s in SP), "| pass w/ minis:", ok)
json.dump({"made": "2026-12-17", "data_last_day": days[-1].date, "rules": out}, open(os.path.join(HERE, "minis.json"), "w"), indent=1)
