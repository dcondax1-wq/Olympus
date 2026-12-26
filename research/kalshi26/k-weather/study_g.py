"""Family G (see PREREG.md, Added): the favourite bucket the evening before, on days when the ensemble agrees with itself.  python study_g.py [final]"""
from study_ab import *


def main():
    B = collections.defaultdict(list); tries = collections.Counter()
    for x in table(load(FINAL)):
        if x["w"] != "evening" or x["k"] != "x" or not x["b"] or not x["b"][1] <= 2: continue
        o = np.argsort(-x["p"])
        for i, r in enumerate(o[:2]):
            b = bet(x["ms"][r], "yes", x["qs"][r], x["t"], "G")
            if FINAL and i == 0:
                bid = round(x["qs"][r][0], 4); m = x["ms"][r]; hit = next((c for c in m["k"] if x["t"] + 3600 <= c[0] <= x["t"] + 13 * 3600 and c[4] is not None and c[4] < bid - 1e-9), None)
                for lim in (1, 2):
                    if x["b"][1] <= lim and .02 <= bid <= .98:
                        n = f"G resting order, spread {lim}F or less"; tries[n] += 1
                        if hit: B[n].append(dict(ticker=m["t"], side="yes", t=int(x["t"]), price=bid, fee=0., won=m["y"], day=m["day"], pnl=round(m["y"] - bid, 4), rule="G rest", e=m["e"], s=m["s"]))
            if b:
                if i == 0: B["G calm favourite, spread 2F or less"].append(b)
                if i == 0 and x["b"][1] <= 1: B["G calm favourite, spread 1F or less"].append(b)
                B["G calm top two, spread 2F or less"].append(b)
    out = {k: per(v) for k, v in B.items()}
    if not FINAL:      # by month, by city, by price: is it one lucky stretch?
        v = B["G calm favourite, spread 2F or less"]; out["detail"] = {n: {str(k): [s["n"], s["price"], s["won"], s["roi"]] for k in sorted({f(b) for b in v}) for s in [stat([b for b in v if f(b) == k], 200)]} for n, f in
            (("month", lambda b: b["day"][:7]), ("city", lambda b: b["s"]), ("price", lambda b: int(b["price"] * 10) / 10))}
        print(json.dumps(out["detail"]))
    if tries: out["orders tried"] = tries
    json.dump(out, open(f"{HERE}/{'final' if FINAL else 'result'}_g.json", "w"), indent=0); pickle.dump(dict(B), open(f"{W}/bets_g{'_final' if FINAL else ''}.pkl", "wb"))
    for k, v in sorted(out.items()):
        if k not in ("detail", "orders tried"): print(f"{k:38s}", *(f"{a}: n{z['n']} {z.get('cents')}c {z.get('roi', 0)*100:+.1f}% won {z.get('won')} at {z.get('price')} {[round(q*100, 1) for q in z.get('ci', [])]} p0 {z.get('p0')}" for a, z in v.items()), sep="\n    ")


if __name__ == "__main__": main()
