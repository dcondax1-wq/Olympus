"""One command reruns the lane: python -X utf8 research/night1228/book/all.py   (about 2 minutes) -> results.json, trades_B3.csv, trades_N3.csv, trades_B2.csv, trades_PAIR.csv, forward.json"""
import csv, json, os, pickle, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__))
go = lambda *f: [p.wait() for p in [subprocess.Popen([sys.executable, "-X", "utf8", os.path.join(H, x)], cwd=H, stdout=open(os.path.join(H, x[:-3] + ".log"), "w")) for x in f]]
bad = go("run.py") + go("real.py", "check.py", "acct_check.py") + go("accts.py", "extra.py") + go("prop.py", "today.py", "pair.py") + go("forward.py")
if any(bad): sys.exit(f"a stage failed: {bad}")
from engine import *
m = Mkt(); R = pickle.load(open(os.path.join(H, "cache.pkl"), "rb")); et = lambda i: dt.datetime.fromtimestamp(int(m.T[i]), NY).strftime("%Y-%m-%d %H:%M")
for b, mem in (("B3", ["O5", "IBX", "OD"]), ("N3", ["O5", "IBX", "NOISE"]), ("B2", ["O5", "IBX"]), ("PAIR", ["NOISE", "IBX"])):
    tk, _, _ = book(m, [t for r in mem for t in R[r]])
    with open(os.path.join(H, f"trades_{b}.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow("rule,time_in_et,time_out_et,side,price_in,stop,price_out,exit,usd_1mnq".split(","))
        for t in tk:
            pin = t["ref"] + t["s"] * MID[0] * T; out = t["px"] - t["s"] * T * {"STOP": MID[1], "TIME": 1, "LAST": 1, "TARGET": 0}[t["why"]]
            assert abs((out - pin) * t["s"] * 2 - FEE - t["usd"]) < 1e-6
            w.writerow([t["rule"], et(t["e"]), et(t["x"]), "long" if t["s"] > 0 else "short", round(pin, 2), round(t["st"], 2), round(out, 2), t["why"], round(t["usd"], 2)])
J = {k: json.load(open(os.path.join(H, f))) for k, f in dict(rules_and_books="stage1.json", is_it_real="stage2.json", accounts="stage3.json", prop_rules="stage4.json", size_luck_parity="stage5.json", today="stage6.json", addendum_1_pair="stage7.json", checks="check.json").items()}
J["versions_tried"] = dict(rules=16, settings_next_to_them=J["is_it_real"]["settings_tried"], books=9, walk_forward=1, prop_cells=63, pair_and_its_neighbours=13); J["versions_tried"]["total"] = sum(J["versions_tried"].values())
json.dump(J, open(os.path.join(H, "results.json"), "w"), indent=0, default=float); print("versions", J["versions_tried"])
