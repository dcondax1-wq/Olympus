"""x-team, AFTER the run (post-hoc, labelled so in RESULT.md): (1) a parked account counted as out of play, (2) the baseline corrections one by one.
    python3 -X utf8 research/quant/x-team/check.py [18|126]     # writes check_<n>.json
"""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_s = __import__("importlib.util").util.spec_from_file_location("xteam", os.path.join(os.path.dirname(os.path.abspath(__file__)), "run.py"))
X = __import__("importlib.util").util.module_from_spec(_s); sys.modules["xteam"] = X; _s.loader.exec_module(X)
if __name__ == "__main__":
    H = int(sys.argv[1]) if len(sys.argv) > 1 else 18
    J = [(s, v, H, 2000, False) for s in X.R.SPLITS for v in ("A", "C200", "C300")]
    if H == 18:
        J += [(s, "A", 18, 2000, False, r) for s in ("2026", "2021-25") for r in (True, False)]
    with Pool(4) as p:
        O = p.map(X.job, J, chunksize=1)
    old = json.load(open(os.path.join(X.HERE, "results.json")))["results"]
    out = {}
    for j, (k, v) in zip(J, O):
        k += "|raw" if len(j) > 5 and j[5] else ""
        if k in old:
            assert all(v[f] == old[k][f] for f in old[k]), k        # the same run as results.json
        out[k] = v
        print(k, {f: float(v[f]) for f in ("good", "usd", "net", "net_out", "lost2", "out2")}, v["each"] if len(j) > 5 else "")
    json.dump(out, open(os.path.join(X.HERE, f"check_{H}.json"), "w"), indent=1)
