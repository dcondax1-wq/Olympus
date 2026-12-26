"""Lane s-es, addendum 3: account table of the shifted 2026 books + entry price check. python -X utf8 research/wave26/s-es/addendum3.py <folder> -> addendum3.json"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import study as Y
from addendum import books


def main(S):
    NQ = Y.Mkt("NQ"); one = pd.read_csv(f"{Y.ROOT}/data/NQ_1m.csv").set_index("time").open; days = sorted(d for d in set(NQ.day) if "2026-01-05" <= d <= "2026-12-23"); R = {}
    for h in range(5):
        T = books(json.load(open(os.path.join(S, f"h{h}.json"))), NQ)["ATLAS"]; L = Y.inp(Y.own(T, "NQ"), "2026"); D = {}
        px = [abs(t["entry"] - t["dir"] * .25 - one.get(t["entry_t"] + 60 * h, np.nan)) for t in L]
        for t in L: q = Y.sized(t, "NQ", 250); D.setdefault(t["day"], []).append((q * t["usd"], q * t["w"] * 2))
        x = np.array([sum(u for u, _ in D.get(d, ())) for d in days])
        R[f"+{h} min"] = dict(trades=len(L), net=round(x.sum()), month=round(x.sum() / Y.months("2026")), dd=round(Y.dd(x)), eval=Y.eval25(D, days, days[0], days[-1], "eval"), pay=Y.eval25(D, days, days[0], days[-1], "pay"),
                              entry_price_off=int(np.sum(np.array(px) > .01)), entry_no_1m_bar=int(np.isnan(px).sum()))
    json.dump(R, open(os.path.join(Y.HERE, "addendum3.json"), "w"), indent=1, default=float); return R


Y.PER["2026"] = ("2026-01-05", "2026-12-23")
if __name__ == "__main__": [print(k, v) for k, v in main(sys.argv[1]).items()]
