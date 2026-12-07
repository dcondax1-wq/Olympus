"""Part A: ORB grid, pre-registered in DESIGN.md. python3 run_a.py -> results_a.json (paper only)."""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/quant")
import orblib as O
import harness as H
import pandas as pd

t0 = time.time()
D, E, ctx, days = O.load()
print(f"loaded {len(days)} days {days[0]}..{days[-1]} ({time.time()-t0:.0f}s)", flush=True)
res = {"A1": {}, "A2": {}, "A3": {}}


def key(c, conf=None):
    L, e, W, s, t = c
    return f"OR{L} {e} W{W//60}:{W%60:02d} S_{s} {t}" + (f" +{conf}" if conf else "")


def score(c, conf=None):
    tr = O.run(D, E, ctx, days, c, conf)
    st = O.full_stats(tr, days)
    st["per1"] = {k: v for k, v in O.full_stats(tr, days, "usd1").items() if k != "years"}
    return tr, st


def pick(stage):
    ok = {k: v for k, v in res[stage].items() if v["pick"]["tpw"] >= 1.5 and v["pick"]["pf"]}
    return max(ok, key=lambda k: (ok[k]["pick"]["pf"], ok[k]["pick"]["net"]))


cfgs = {}
for L in (5, 15, 30):
    for e in ("E1", "E2", "E3"):
        for W in (630, 690):
            c = (L, e, W, "mid", "2R")
            _, st = score(c); res["A1"][key(c)] = st; cfgs[key(c)] = c
            print(key(c), st["pick"], st["julnov"]["net"], st["h2125"]["net"], flush=True)
p1 = pick("A1"); c1 = cfgs[p1]; res["pick_A1"] = p1
print("PICK A1:", p1, flush=True)
for s in ("opp", "mid", "bar"):
    for t in ("1R", "1.5R", "2R", "3R", "1W", "2W", "HOLD", "TRAIL"):
        c = (c1[0], c1[1], c1[2], s, t)
        _, st = score(c); res["A2"][key(c)] = st; cfgs[key(c)] = c
        print(key(c), st["pick"], st["julnov"]["net"], st["h2125"]["net"], flush=True)
p2 = pick("A2"); c2 = cfgs[p2]; res["pick_A2"] = p2
print("PICK A2:", p2, flush=True)
base_tr, base_st = score(c2)
for cf in ("C1", "C2", "C3", "C4", "C5"):
    _, st = score(c2, cf); res["A3"][key(c2, cf)] = st
    print(key(c2, cf), st["pick"], st["julnov"]["net"], st["h2125"]["net"], flush=True)
better = [k for k, v in res["A3"].items() if v["pick"]["pf"] and v["pick"]["pf"] > base_st["pick"]["pf"] and v["pick"]["net"] > base_st["pick"]["net"]]
res["A3_beats_base_on_pick"] = better
final = max(better, key=lambda k: res["A3"][k]["pick"]["pf"]) if better else p2
fconf = final.split(" +")[1] if " +" in final else None
res["final"] = final
ftr, fst = score(c2, fconf)
# stress
sst = O.full_stats(O.run(D, E, ctx, days, c2, fconf, slip=2), days)
res["final_stress"] = sst
# placebo: random direction on the same days/times/stop distance/exit rule
chk = [d for d in days if "2021-10-01" <= d <= "2025-12-31" or "2026-07-01" <= d <= "2026-11-30"]
def net_chk(tr): return sum(t["usd500"] for t in tr if t["day"] in set(chk))
chkset = set(chk)
real = sum(t["usd500"] for t in ftr if t["day"] in chkset)
real_pick = sum(t["usd500"] for t in ftr if "2026-01-01" <= t["day"] <= "2026-06-30")
rng = np.random.default_rng(11)
pl, plp = [], []
NP = 300
for k in range(NP):
    flips = {d: int(rng.choice([-1, 1])) for d in days}
    tr = O.run(D, E, ctx, days, c2, fconf, side_fn=lambda d: flips[d])
    pl.append(sum(t["usd500"] for t in tr if t["day"] in chkset))
    plp.append(sum(t["usd500"] for t in tr if "2026-01-01" <= t["day"] <= "2026-06-30"))
res["placebo"] = {"n": NP, "check_real": round(real), "check_p": round((1 + sum(x >= real for x in pl)) / (NP + 1), 4),
                  "pick_real": round(real_pick), "pick_p": round((1 + sum(x >= real_pick for x in plp)) / (NP + 1), 4)}
dly = pd.Series(O.daily(ftr, days))
res["dsr_47"] = H.deflated_sharpe(dly, 47)
res["dsr_47_check_only"] = H.deflated_sharpe(pd.Series(O.daily(ftr, chk)), 47)
# descriptive: by entry hour (no selection)
byh = {}
for t in ftr:
    h = f"{t['mod']//60:02d}:{'00' if t['mod']%60 < 30 else '30'}"
    x = byh.setdefault(h, [0, 0.0]); x[0] += 1; x[1] += t["usd500"]
res["final_by_half_hour"] = {k: {"n": v[0], "net": round(v[1])} for k, v in sorted(byh.items())}
res["final_stats"] = fst
res["final_exits"] = {w: sum(1 for t in ftr if t["why"] == w) for w in ("STOP", "TARGET", "EOD")}
res["final_median_risk_pts"] = float(np.median([t["risk"] for t in ftr]))
res["final_zero_qty"] = sum(1 for t in ftr if t["q"] == 0)
pd.DataFrame(ftr).to_csv(os.path.join(O.HERE, "trades_final_orb.csv"), index=False)
json.dump(res, open(os.path.join(O.HERE, "results_a.json"), "w"), indent=1, default=float)
print("FINAL", final, json.dumps(fst), "\nstress", json.dumps(sst), "\nplacebo", res["placebo"], "\nDSR", res["dsr_47"], f"\n{time.time()-t0:.0f}s")
