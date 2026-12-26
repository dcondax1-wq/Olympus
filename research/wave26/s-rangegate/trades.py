"""The five trade lists, one shape: {day, entry_t, dir, risk (points), pts (1 tick in, 1 out on market exits), ex}. -> $ATL_TMP/rg.json
Needs a checkout of branch night-1226-s-redteam for the opening-range rule: RT=<that checkout>"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "s-truth"))
import lib as L
from ranges import W, TMP

runs = os.path.join(L.ROOT, "research/foundry/s-live-cg1/runs")
out = {"ATLAS": [{k: u[k] for k in ("day", "entry_t", "dir", "risk", "pts", "ex", "src")} for u in L.book(json.load(open(os.path.join(TMP, "T_true.json"))), W)]}
lit = lambda f: [{"day": t["day"], "entry_t": t["entry_t"], "dir": t["dir"], "risk": t["risk"], "pts": t["pts"], "ex": t["exit"]} for t in json.load(open(os.path.join(runs, f)))["trades"]]
out["LIT"], out["LIT ES"] = lit("lit_base.json"), lit("lit_ES.json")
T = json.load(open(os.path.join(runs, "atlas_ES_1.0.json")))
out["ATLAS ES"] = L.book({m: [{"src": m, "day": t["day"], "entry_t": t["entry_t"], "exit_t": t["exit_t"], "dir": t["dir"], "risk": t["risk_pts"], "pts": t["pts"], "ex": t["exit_kind"].upper()} for t in T[m]] for m in L.MEM})
sys.path.insert(0, os.path.join(os.environ["RT"], "research/wave26/s-redteam"))
import step1_rules as S
for n, m in (("OPENING RANGE", S.m), ("OPENING RANGE ES", S.es)):
    pv = 2.0 if n == "OPENING RANGE" else 5.0
    out[n] = [{"day": S.ds(t["d"]), "entry_t": int(m.T[t["e"]]), "dir": t["s"], "risk": t["risk"], "pts": (t["usd1"] + 1.9) / pv, "ex": t["why"]} for t in S.run(m, S.signals(m, S.R["C1_IBX"]))]
json.dump(out, open(os.path.join(TMP, "rg.json"), "w"))
for k, x in out.items():
    print(k, len(x), x[0]["day"], x[-1]["day"], sorted({t["ex"] for t in x}))
