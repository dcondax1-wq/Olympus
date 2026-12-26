"""s-orbdeep: the paper test's marks for the $250-shrink book at 1 micro and the measured fills (8 ticks in, 1 out). Looks at 60, 250 and 500 sessions. Writes marks.json"""
import json
from deep import *
LOOK = (60, 250, 500); N = 6000
if __name__ == "__main__":
    pos = {int(m.days[k]): i for i, k in enumerate(m.rt)}; n = len(m.rt); E, F = np.zeros(n), np.zeros(n)
    kw = dict(ein=8, eout=1, shrink=250)
    for k in m.rt:
        x = sig(m, int(k), BASE); t = trade(m, x, BASE, **kw) if x else None
        if not t: continue
        ref = m.O[x[1]]; u = trade(m, (x[0], x[1], -x[2], 2 * ref - x[3], 2 * ref - x[4], x[5]), BASE, **kw); i = pos[t["d"]]; E[i], F[i] = t["usd"], u["usd"]
    pool = np.array([i for i, k in enumerate(m.rt) if dn("2021-10-18") <= m.days[k] <= dn("2025-12-31")]); rng = np.random.default_rng(9)
    def paths(half):
        ix = pool[((rng.integers(0, len(pool), (N, 100))[:, :, None] + np.arange(5)).reshape(N, -1)) % len(pool)]; g = E[ix] if not half else E[ix] - half
        z = np.where(rng.random(ix.shape) < .5, E[ix], F[ix]); return np.cumsum(g, 1), np.cumsum(z, 1)
    g, z = paths(0); o = {}
    yes = {h: round(float(np.quantile(z[:, h - 1], .95))) for h in LOOK[1:]}; stop = {h: round(float(np.quantile(g[:, h - 1], .05))) for h in LOOK}
    def run_(c):
        res = np.array(["open"] * N, dtype=object)
        for h in LOOK:
            v = c[:, h - 1]; op = res == "open"
            if h in yes: res[op & (v >= yes[h])] = f"yes at {h}"
            res[(res == "open") & (v <= stop[h])] = f"stop at {h}"
        return {k: round(100 * float((res == k).mean()), 1) for k in sorted(set(res))}
    o = {"yes_at_or_above_$": yes, "stop_at_or_below_$": stop, "a rule with no edge": run_(z), "an edge like 2021-25": run_(g), "typical_after_60": {"edge": round(float(np.median(g[:, 59]))), "no edge": round(float(np.median(z[:, 59])))}}
    print(json.dumps(o, indent=1)); json.dump(o, open(os.path.join(HERE, "marks.json"), "w"), indent=1)
