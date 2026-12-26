"""s-entry, AFTER THE FACT: is "enter at once" better than entering at a random moment of the next hour? And the result year by year.

    python -X utf8 research/wave26/s-entry/placebo.py        # -> placebo.json, about 30 s
Every signal gets its own random delay of 0 to 12 five-minute bars (same direction, same stop price, today's management); 1,000 draws.
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import after as A  # noqa: E402
import entry as E  # noqa: E402


def delayed(a):
    sym, bars = a
    lab = A.Late(sym, "5m")
    lab.minutes = 5 * bars
    return sym, bars, {t["n"]: t for t in lab.trades("LATE")}, len(lab.sig)


def years(v):
    lab = E.Lab("NQ", "5m")
    b = E.book(lab.trades(v))
    return v, {y: round(sum(t["usd"] for t in b if t["day"][:4] == y)) for y in ("2021", "2022", "2023", "2024", "2025", "2026")}


if __name__ == "__main__":
    T, N, out = {}, {}, {"random_delay": {}, "years": {}}
    with ProcessPoolExecutor(3) as ex:
        a = ex.map(delayed, [(s, b) for s in ("NQ", "ES") for b in range(13)])
        y = ex.map(years, ("TODAY",) + tuple(v for v in E.VARS if v not in E.V1M))
        for sym, b, rows, n in a:
            T[(sym, b)], N[sym] = rows, n
        out["years"] = dict(y)
    rng = np.random.default_rng(26)
    for sym in ("NQ", "ES"):
        act = {p: sum(t["usd"] for t in E.book(list(T[(sym, 0)].values())) if a <= t["day"] <= z) for p, a, z in E.PER}
        s = {p: [] for p in act}
        for _ in range(1000):
            d = rng.integers(0, 13, N[sym])
            bk = E.book([T[(sym, int(d[i]))][i] for i in range(N[sym]) if i in T[(sym, int(d[i]))]])
            for p, a, z in E.PER:
                s[p].append(sum(t["usd"] for t in bk if a <= t["day"] <= z))
        out["random_delay"][sym] = {p: {"at_once": round(act[p]), "random_mid": round(np.median(s[p])), "random_p95": round(np.percentile(s[p], 95)),
                                        "p": round((1 + sum(x >= act[p] for x in s[p])) / 1001, 4)} for p in act}
        print(sym, out["random_delay"][sym])
    json.dump(out, open(os.path.join(HERE, "placebo.json"), "w"), indent=1, default=lambda x: x.item())
    t = out["years"]["TODAY"]
    for v, q in out["years"].items():
        print(v, q, "years better than today:", sum(q[k] > t[k] for k in t))
