"""Lane s-es, part P: opening-safe shift. python -X utf8 research/wave26/s-es/safe.py <folder> -> safe.json"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import study as Y
from addendum import books
from addendum2 import gap


def main(S):
    J = lambda f: json.load(open(os.path.join(S, f))); NQ = Y.Mkt("NQ"); rng = np.random.default_rng(29); R = {}
    sets = [books(J("h0.json"), NQ)] + [books(J(f"safe{h}.json"), NQ) for h in range(1, 5)]
    for m in ("ATLAS",) + Y.MEM + ("LIT",):
        R[m] = {p: gap(sets, m, p, rng) for p in ("2026", "P2", "P3", "P4")}; g = R[m]["2026"]; g["kept"] = round(g["shifted"] / g["offset0"], 2)
        R[m]["each"] = [{k: v for k, v in Y.score(Y.own(s[m], "NQ"), "NQ")["2026"].items() if k in ("n", "gross_r", "pf", "net", "dd")} for s in sets]
    json.dump(R, open(os.path.join(Y.HERE, "safe.json"), "w"), indent=1, default=float); return R


if __name__ == "__main__":
    for m, o in main(sys.argv[1]).items(): [print(m, p, v) for p, v in o.items()]
