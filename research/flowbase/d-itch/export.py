"""python export.py DAYSROOT : stats.json -> tests.csv (one line per test run, raw p) and the committed stats.json (statistics only)."""
import sys, os, json, csv
H = os.path.dirname(os.path.abspath(__file__)); s = json.load(open(sys.argv[1] + "/stats.json"))
assert all(m.get("end_message") and m["miss"] == 0 for m in s["meta"].values()), "a day is incomplete"
json.dump(s, open(H + "/stats.json", "w"), indent=1)
with open(H + "/tests.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow("test_id family p n effect".split())
    for k, v in s["tests"].items():
        e = f"net ${v['net_per_trade']:.2f} a trade" if k.startswith("Q4") and v["net_per_trade"] is not None else f"R2 gain {v['mean']:.5f}" if k.startswith("Q2") else f"{v['mean']:.2f} bps with minus against" if k.startswith("Q5") else f"rank corr {v['mean']:.4f}"
        w.writerow(["d-itch " + k, "d-itch " + k.split()[0], f"{v['p']:.6g}" if "p" in v else "", v["n"], e])
print("days", len(s["meta"]), "tests", len(s["tests"]), "BH pass", s["bh_pass"])
