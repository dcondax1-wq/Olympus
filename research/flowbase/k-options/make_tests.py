"""tests.csv: one line per look (raw p, blank if none) from results.json + addendum_a.json."""
import csv, json, os
H = os.path.dirname(os.path.abspath(__file__)); r = json.load(open(H + "/results.json")); a = json.load(open(H + "/addendum_a.json")); q = r["questions"]
E = {"Q1": ("n_oos", "mse_cut_pct", "% squared error cut"), "Q2": ("n", "c", "interaction"), "Q3": ("n", "bp_per_sd", "bp per sd"), "Q4": ("n", "bp_per_sd", "bp per sd"), "Q5": ("n_expiry", "tent_diff_bp", "bp"), "Q6": ("n", "bp_per_sd", "bp per sd")}
R = [(k, "primary", round(q[k]["p"], 4), q[k][n], f"{q[k][e]} {u}") for k, (n, e, u) in E.items()]
R += [("Q2-" + s["slot"].replace(":", ""), "half-hour", s["p"], q["Q2"]["days"], f"{s['c']} interaction") for s in q["Q2"]["slots"]]
for k, v in r["rules"].items():
    R.append((k, "rule", max(v["placebo_side"], v["placebo_time"]), v["stats"]["ALL"]["trades"], f"${v['stats']['ALL']['net']} all years; p = larger of placebo side {v['placebo_side']} and time {v['placebo_time']}"))
    R += [(f"{k}-nb{i}", "rule-neighbour", "", "", f"${x} 2021-25") for i, x in enumerate(v["neighbours_2021_25"], 1)]
    R.append((k + "-ES", "rule-ES", "", v["ES_trades"], f"${v['ES_net']} all ES data"))
R += [("A1", "post-hoc", a["A1"]["x"]["p"], a["n"], f"t {a['A1']['x']['t']}"), ("A2", "post-hoc", "", 699, f"long ${a['A2']['long']['ALL']['net']}, short ${a['A2']['short']['ALL']['net']}")]
with open(H + "/tests.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test_id", "family", "p", "n", "effect"]); w.writerows(R)
print(len(R), "tests")
