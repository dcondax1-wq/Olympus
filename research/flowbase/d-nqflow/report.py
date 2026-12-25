"""Tables for RESULT.md (TABLES.md) and tests.csv from base.json + power.json.  python -X utf8 research/flowbase/d-nqflow/report.py"""
import csv, json, os
H = os.path.dirname(os.path.abspath(__file__)); J = lambda f: json.load(open(os.path.join(H, f)))
b, p = J("base.json"), J("power.json"); P, C, Q, LC, LP = b["primary"], b["cells"], b["q"], b["long_cells"], b["long_primary"]
o = ["# d-nqflow tables (made by report.py)", "", "## Base rates", "",
     "Continue % = the market goes one bar-range further in the flow's direction before it goes one back. 50 = coin. Band = 95%, whole days resampled.",
     "Control = the same cell with a strong PRICE bar instead of heavy flow, 1,285 sessions 2021-26. Visible = smallest true edge this sample would catch 4 times in 5.", "",
     "| cell | events | days | continue % | 95% band | needed to pay costs | p | q | visible (pts) | sessions for a 5-pt answer | 5-year control % |", "|---|---|---|---|---|---|---|---|---|---|---|"]
X = b["extra"]["sessions for a 5-point answer"]
for k, v in {**{k: v for k, v in P.items() if "p" in v}, **C}.items():
    if "p" not in v:
        o.append(f"| {k} | {v['n']} | {v['days']} | too few | | | | | | | |"); continue
    c = {**LP, **LC}.get(k, {})
    o.append(f"| {k} | {v['n']} | {v['days']} | {v['p']} | {v['lo']} to {v['hi']} | {v['be']} | {v['pval']:.3f} | {Q[k]:.2f} | {v['mde']} | {X[k]:,} | {c.get('p', '-')} (n {c.get('n', 0):,}) |")
o += ["", "| difference | a % | b % | a - b | 95% band | p | q | 5-year control a - b |", "|---|---|---|---|---|---|---|---|"]
for k, v in P.items():
    if "diff" in v: o.append(f"| {k} | {v['p_a']} | {v['p_b']} | {v['diff']} | {v['lo']} to {v['hi']} | {v['pval']:.3f} | {Q[k]:.2f} | {LP[k]['diff']} ({LP[k]['lo']} to {LP[k]['hi']}) |")
o += ["", "## Power: 23 waiting rules, true profit factor 1.3, $250 risk, costs in", "",
      "Sessions needed = 80% chance to tell it from luck. Rate in brackets with * = unknown, best case one trade every session. Matched = same sum with the published win / loss size ratio of the rule.",
      "Kill line = a true 1.3 ends the year below this only 1 time in 20.", "",
      "| rule | trades a session | trades needed (alone) | sessions, rule judged alone | matched | sessions, judged as 1 of 23 | sessions the year has | chance the year proves it, alone / of 23 | smallest PF the year can prove | old gate passes a true 1.3 | CG-1 parts pass true 1.3 / no edge | kill line |",
      "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for k, v in p["rules"].items():
    g = v["gate"]; yr = v["year_sessions"]
    o.append(f"| {k} | {v['rate'] if v['rate'] is not None else '(1.0*)'} | {v['n5']:,} | {v['ses_n5']:,} | {v.get('ses_n5_pubshape', '-')} | {v['ses_n23']:,} | {yr} | "
             + (f"{v['power_year']['alone']:.0f}% / {v['power_year']['of23']:.0f}% | {v['min_pf_year']} | {g['1.3']['survivor']}% | {g['1.3']['cg1']}% / {g['1.0']['cg1']}% | {v['kill_pf']} |" if yr else "0% (no book days) | - | - | - | - |"))
open(os.path.join(H, "TABLES.md"), "w").write("\n".join(o) + "\n")
with open(os.path.join(H, "tests.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test_id", "family", "p", "n", "effect"])
    for fam, T in (("primary", P), ("cell", C), ("long", b["long"])):
        for k, v in T.items():
            if "pval" in v: w.writerow([k, fam, f"{v['pval']:.4g}", v.get("n", v.get("n_a")), f"{v['p']}% continue" if "p" in v else f"{v['diff']} points"])
