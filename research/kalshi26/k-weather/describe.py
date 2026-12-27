"""Plain tables: how far off the blend is by city and month, how far off the market is, and whether the ensemble spread says when. No bets.  python describe.py -> bias.json"""
from study_ab import *


def main():
    out = {"blend_by_city_month": {}, "by_spread": {}, "market_by_city": {}}
    for st, s in ST.items():
        if s.abroad: continue
        for k in "xn":
            M = collections.defaultdict(list)
            for d, y in s.cli.items():
                y = y[k == "n"]; b = s.blend(k, d, day0(st, d) - 5 * 3600) if "2026-03-03" <= d < FINAL_START else None
                if b and isinstance(y, (int, float)): M[d[:7]].append(y - b[0])
            out["blend_by_city_month"][f"{st} {'high' if k == 'x' else 'low'}"] = {m: [round(float(np.mean(v)), 1), round(float(np.sqrt(np.mean(np.square(v)))), 1), len(v)] for m, v in sorted(M.items()) if len(v) >= 5}
    R = [x for x in table(load()) if x["b"] and x["b"][1] == x["b"][1]]
    for w in HOURS:
        for k in "xn":
            r = [x for x in R if x["w"] == w and x["k"] == k]; q = np.quantile([x["b"][1] for x in r], [1 / 3, 2 / 3]); G = [[], [], []]
            for x in r: G[int(np.searchsorted(q, x["b"][1]))].append(x)
            f = lambda v: round(float(np.sqrt(np.mean(np.square(v)))), 2)
            out["by_spread"][f"{w} {'high' if k == 'x' else 'low'}"] = [dict(spread=n, n=len(g), ensemble=round(float(np.mean([x["b"][1] for x in g])), 2), market_width=round(float(np.mean([x["sd"] for x in g])), 2), market_miss=f([x["val"] - x["mu"] for x in g]), blend_miss=f([x["val"] - x["b"][0] for x in g]),
                favourite=round(float(np.mean([x["p"].max() for x in g])), 3), favourite_won=round(float(np.mean([x["ms"][int(np.argmax(x["p"]))]["y"] for x in g])), 3)) for n, g in zip(("small", "middle", "large"), G) if g]
    C = collections.defaultdict(list)
    for x in R:
        if x["w"] == "evening": C[x["s"]].append(x["val"] - x["mu"])
    for s, v in sorted(C.items()): out["market_by_city"][s] = dict(n=len(v), miss_mean=round(float(np.mean(v)), 2), t=round(float(np.mean(v) / (np.std(v) / math.sqrt(len(v)))), 1), typical=round(float(np.sqrt(np.mean(np.square(v)))), 2))
    json.dump(out, open(f"{HERE}/bias.json", "w"), indent=0)
    for k, v in out["by_spread"].items(): print(k, *v, sep="\n   ")
    for k, v in out["market_by_city"].items(): print(k, v)
    z = [(abs(v[0]), c, m, v) for c, M in out["blend_by_city_month"].items() for m, v in M.items() if v[2] > 20]; print(sorted(z)[-12:])


if __name__ == "__main__": main()
