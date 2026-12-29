"""Dry run of library.py + judge.py before any real old price: python -X utf8 prove_library.py worlds|luck|power OWN"""
import json, os, subprocess, sys, tempfile, shutil
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, pandas as pd, judge


def worlds():
    """made-up markets through the whole chain: outside-style file -> load.py -> library.py -> judge"""
    import prove, library
    c = json.load(open(judge.CAND))["candidates"]
    for n, s in (("null", 31), ("null", 32), ("edge", 33)):
        d = tempfile.mkdtemp(prefix="lib_"); prove.parquet(n, s, f"{d}/x.parquet"); r = subprocess.run(prove.PY + ["load.py", f"{d}/x.parquet", d, f"made-up {n}"], capture_output=True, text=True, cwd=HERE); q = f"{d}/root/data"
        t, _, left = library.trades(f"{q}/NQ_5m.csv", f"{q}/NQ_rolls.json", f"{d}/lib"); t, days = judge.load(f"{d}/lib"); J, k = judge.judge(t, days, c); print(n, s, "|", r.stdout.splitlines()[-1][:60], "|", t.rule.nunique(), "rules", k, "days |", {v: [r for r, x in J.items() if x["verdict"] == v] if v == "PASS" else sum(x["verdict"] == v for x in J.values()) for v in ("PASS", "NOT PROVEN", "FAIL")}, "| best family luck", min(x["luck_family"] for x in J.values()), "| left out", len(left), flush=True); shutil.rmtree(d)


def own(d):
    t, days = judge.load(d); c = json.load(open(judge.CAND))["candidates"]; return t[t.rule.isin(c)], days, c


def luck(d, reps=300):
    """our own trades with every side drawn at random and no costs: no edge by construction; how often does anything pass?"""
    judge.DRAWS = 1000; t, days, c = own(d); judge.OLD = [("a", days[0], days[len(days) // 3]), ("b", days[len(days) // 3 + 1], days[-1])]; g = np.random.default_rng(5); mid = (t.edge - t.flip) / 2; hit = 0
    for _ in range(reps): s = np.where(g.random(len(t)) < .5, 1, -1); J, _k = judge.judge(t.assign(usd=mid * s, edge=mid * s, flip=-mid * s), days, c); hit += any(v["verdict"] == "PASS" for v in J.values())
    print("no edge at all: something passes in", hit, "of", reps)


def power(d, reps=200, n=1340):
    """what 5 years can see: our own days redrawn in 5-day blocks, with the full, half or none of the edge we measured"""
    judge.DRAWS = 1000; t, days, c = own(d); M = judge.daily(t, c, days); M = np.c_[M, M.sum(1)]; c = c + [judge.ALL]; g = np.random.default_rng(6); mu = M.mean(0); print("rule".ljust(18), "full half none  ($ a month measured, beyond market drift)"); R = np.zeros((3, len(c)))
    for e, f in enumerate((1, .5, 0)):
        for _ in range(reps): i = (g.integers(0, len(M) - 5, n // 5)[:, None] + np.arange(5)).ravel(); X = M[i] - (1 - f) * mu; _o, _p, pf = judge.family(X); k = int(n * .3); R[e] += (pf < .05) & (X[:k].sum(0) > 0) & (X[k:].sum(0) > 0)
    for j, r in enumerate(c): print(r.ljust(18), *(f"{R[e, j] / reps:4.0%}" for e in range(3)), f"  {mu[j] * 21:+.0f}")


if __name__ == "__main__": worlds() if sys.argv[1] == "worlds" else dict(luck=luck, power=power)[sys.argv[1]](sys.argv[2])
