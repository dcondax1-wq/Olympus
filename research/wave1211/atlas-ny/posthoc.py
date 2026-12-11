"""POST-HOC ideas from the autopsy (seen data: never PASS, 'watch' at best; DESIGN.md allows up to 4)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import autopsy as A
d = A.SR.data(); C = A.build_ctx(d); oc = A.SR.oc_of(A.KEY); a_, z_ = A.SR.WINDOWS[A.KEY["win"]]
FE = {x["k0"]: A.features(d, C, x) for x in oc if a_ <= x["mod"] < z_ and x["risk"] <= A.KEY["max_stop"]}
base = A.run()
P = {"P1_longs_only": lambda x, f: x["dir"] < 0,
     "P2_no_short_at_orh_onh": lambda x, f: x["dir"] < 0 and x["nm"] in ("orh", "onh"),
     "P3_skip_after11_or_vs_1h": lambda x, f: f["hour"] >= 11 or f["htf_trend_1h"] == -x["dir"]}
out = {}
for nm, fn in P.items():
    sk = lambda x, fn=fn: x["k0"] in FE and bool(fn(x, FE[x["k0"]]))
    TT = A.run(skip=sk); TT25 = A.run(skip=sk, qty_usd=250)
    lo, hi = A.SPANS["PICK_2021_25"]
    g, p = A.placebo_p(base, TT, lo, hi)
    out[nm] = {"stats": A.block(TT), "pick_gain": round(g), "placebo_p": round(p, 4), "eval": A.evals(TT, TT25, ("12m", "CHECK2_2026H2"))}
    print(nm, p, {sp: (v["live"].get("n"), v["live"].get("pf"), v["live"].get("net"), v["meas"].get("net")) for sp, v in out[nm]["stats"].items()})
json.dump(out, open(os.path.join(HERE, "posthoc.json"), "w"), indent=1)
