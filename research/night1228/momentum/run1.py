from engine import *
m = Mkt("NQ"); e = Mkt("ES"); R = {}
for r, f in RULES.items():
    t = f(m); R[r] = dict(NQ=table(m, t), worst=table(m, t, WORST), old=table(m, t, OLD), ES=table(e, f(e)))
json.dump(R, open("tables.json", "w"), indent=1)
S = ["2021", "2022", "2023", "2024", "2025", "2021-25", "2026 Jan-Jun", "2026 Jul-Dec", "all"]
for r in RULES:
    q = R[r]["NQ"]; a, b, c = q["2021-25"], q["2026"], q["all"]
    print(f"{r:6s} {c['a_week']:4.1f}/wk ({c['signals_week']}) win {c['win']}% | 21-25 PF {a['pf']} ${a['month']}/mo dd {a['dd']} | 2026 PF {b['pf']} ${b['month']}/mo dd {b['dd']} | all PF {c['pf']} net {c['net']} dd {c['dd']} losing {c['losing_months']} | worst fills 21-25 {R[r]['worst']['2021-25']['month']}/mo 2026 {R[r]['worst']['2026']['month']} | ES {R[r]['ES']['all']['net']} PF {R[r]['ES']['all']['pf']}")
    print("       by year", {s: q[s]["net"] for s in S if s in q})
