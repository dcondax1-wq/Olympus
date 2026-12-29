"""Full reruns, old exit against fixed exit, of every study that hands an exit_time to the 5m / 1m simulator (the extra step halfday.py
cannot see: with one position at a time the late exit also blocked the next trade). Reads the recorder logs made by re-running the
studies in a scratch copy (argv[1] = folder of *.jsonl), keeps real strategy runs only (no random luck draws), writes
halfday_reruns.json. A 4-period pass implies a pass on these 3 merged periods, so "no pass here" = no pass in the Foundry gate."""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ok = lambda per, k: all(v[k][1] > 0 and (v[k][2] if v[k][2] is not None else (9 if v[k][0] else 0)) >= 1.15 for v in per.values())
rows, runs, hits = {}, 0, 0
for f in sorted(glob.glob(os.path.join(sys.argv[1], "*.jsonl"))):
    study = os.path.basename(f)[:-6].replace("research_foundry_", "").replace("research_", "").replace("_run_py", "").replace("_py", "")
    for l in open(f):
        r = json.loads(l); w = r["who"][0]
        if w[1] in ("_rand_member", "null_job", "sim_both") or w[1].startswith("placebo"):
            continue                                                         # luck draws, the placebo's own copy, s-ml's both-sides training labels
        runs += 1
        if not r["hits"]:
            continue
        old = round(sum(p["old"][1] for p in r["per"].values()), 2); new = round(sum(p["new"][1] for p in r["per"].values()), 2)
        rows[(study, r["n"], old)] = dict(study=study, trades_old=r["n"], trades_new=r["n_new"], net_old=old, net_new=new, move=round(new - old, 2),
            pass3_old=ok(r["per"], "old"), pass3_new=ok(r["per"], "new"), per=r["per"],
            sign=[k for k, v in r["per"].items() if (v["old"][1] > 0) != (v["new"][1] > 0)])
R = sorted(rows.values(), key=lambda x: -abs(x["move"]))
json.dump(dict(runs_with_exit_time=runs, distinct_hit=len(R), rows=R), open(os.path.join(HERE, "halfday_reruns.json"), "w"), indent=1)
print(runs, "real runs with exit_time;", len(R), "distinct ones move;", "total abs move", round(sum(abs(x["move"]) for x in R)))
for x in R[:16]: print(f"{x['study']:32s} {x['trades_old']}->{x['trades_new']} {x['net_old']:+,.0f} -> {x['net_new']:+,.0f} ({x['move']:+,.0f}) sign {x['sign']} pass3 {x['pass3_old']}->{x['pass3_new']}")
print("PASS CHANGES:", [(x["study"], x["trades_old"], x["net_old"]) for x in R if x["pass3_old"] != x["pass3_new"]])
print("passes after the fix:", [(x["study"], x["trades_new"], x["net_new"], {k: v["new"][1:3] for k, v in x["per"].items()}) for x in R if x["pass3_new"]])
print("sign flips:", [(x["study"], x["trades_old"], x["sign"], {k: (v['old'][1], v['new'][1]) for k, v in x['per'].items() if k in x['sign']}) for x in R if x["sign"]])
