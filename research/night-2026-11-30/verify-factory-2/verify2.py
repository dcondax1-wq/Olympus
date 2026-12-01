import os, sys, json, numpy as np
R = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night"
sys.path.insert(0, os.path.join(R, "tools", "factory")); sys.path.insert(0, R)
import core as K
mod, D = K.load_spec("/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/night-research/factory-2/specs/fisher_acd_cpr.py")
ctxs = K.contexts("NQ", "5m")
r = K.run_variant(mod, D, {"a": 0.10, "gate": "any"}, ctxs, check_lookahead=False)
tr, fl = r["trades"], r["flips"]
out = {}
for sp in ("PICK", "CHECK", "REF"):
    ds = set(K.split_dates(ctxs, sp))
    out[sp] = K.placebo_p(tr, fl, ds, runs=2000)
    ts = sorted([t for t in tr if t["date"] in ds], key=lambda t: -t["usd"])
    if sp != "REF":
        out[sp + "_top"] = [(t["date"], t["dir"], t["kind"], t["usd"]) for t in ts[:4]]
        out[sp + "_worst"] = [(t["date"], t["dir"], t["kind"], t["usd"]) for t in ts[-3:]]
    # bootstrap P(net<=0)
    a = np.array([t["usd"] for t in ts]); rng = np.random.default_rng(5)
    bs = rng.choice(a, (5000, len(a))).sum(1); out[sp + "_boot_p_le0"] = round(float((bs <= 0).mean()), 3)
out["hold_2026"] = K.placebo_p(tr, fl, set(K.split_dates(ctxs, "PICK")) | set(K.split_dates(ctxs, "CHECK")), runs=2000)
ev = K.evals(tr, K.split_dates(ctxs, "CHECK")); out["evals_CHECK"] = ev
ev = K.evals(tr, K.split_dates(ctxs, "PICK")); out["evals_PICK"] = ev
print(json.dumps(out, indent=1, default=str))
json.dump(out, open("/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/night-research/verify-factory-2/verify2.json", "w"), indent=1, default=str)
