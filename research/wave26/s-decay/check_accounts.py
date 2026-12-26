"""My account loop on x-team's own random weeks (same seed, same 2,000 runs, no re-buys): must give x-team's variant A to the dollar."""
import json, os, sys
from multiprocessing import Pool
import numpy as np
import core as C


def one(split, n=2000, H=126):
    import money as MO
    X = C.xteam(); days, ns, info = X.table(split, True); MO.LIT[split] = [[]] * len(days)
    rng = np.random.default_rng(X.SEED); v = []
    for _ in range(n):
        idx = X.R.block_indices(H, ns, rng, 5)
        v.append(MO.play(X, {split: days}, info, [(split, i) for i in idx], "N0", MO.Watch(1e9), [X.Account(m, False) for m in X.NAMES], [0.0, 0.0, 0], 0, (H,))[H])
    v = np.array(v, float)
    return split, round(v[:, 1].mean(), 1), round(v[:, 3].mean(), 2), round(v[:, 1].std() / n ** .5, 1)


if __name__ == "__main__":
    ref = json.load(open(os.path.join(C.ROOT, "research", "quant", "x-team", "results.json")))["results"]
    with Pool(3) as p:
        res = p.map(one, ["2021-25", "2026H1", "2026H2"])
    ok = True
    for s, usd, lost, se in res:
        w = ref[f"{s}|A|126"]; good = abs(usd - w["usd"]) < .2 and abs(lost - w["lost"]) < .011; ok &= good
        print(s, "here", usd, lost, "x-team", w["usd"], w["lost"], "se", se, "OK" if good else "DIFF")
    json.dump({s: {"here": [u, l], "x_team": [ref[f"{s}|A|126"]["usd"], ref[f"{s}|A|126"]["lost"]], "se": e} for s, u, l, e in res}, open(os.path.join(C.HERE, "check_accounts.json"), "w"), indent=1)
    sys.exit(0 if ok else 1)
