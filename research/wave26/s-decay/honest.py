"""Post-hoc (after lane s-es: 2026 profit falls to about 40% on candles that start 1-4 minutes later): set the alarms for a HALF-as-good ATLAS. -> honest.json"""
import json, os
import numpy as np
import core as C
SP = C.SP
D = json.load(open(os.path.join(C.HERE, "detect.json")))
N, H = 3000, 252


def mixpaths(q, seed, P, n=N, change=None):
    """q = share of 2026 blocks; change = session at which it turns to OLD (q applies before it)"""
    rng, rows = np.random.default_rng(seed), []
    for _ in range(n):
        s = []
        while len(s) < H:
            src = P["2026"] if (change is None or len(s) < change) and rng.random() < q else P["OLD"]
            s += [src[i] for i in C.blocks(len(src), 5, rng)]
        rows.append([(r, t, k) for k, d in enumerate(s[:H]) for r, t, *_ in d])
    T = max(map(len, rows)); R = np.full((n, T), np.nan); U = np.zeros((n, T)); S = np.full((n, T), 10 ** 6)
    for i, x in enumerate(rows):
        a = np.array(x, float); R[i, :len(x)], U[i, :len(x)], S[i, :len(x)] = a[:, 0], a[:, 1], a[:, 2]
    return R, U, S


def main():
    P = {k: C.pool(k)[0] for k in ("2026", "OLD")}
    out = {}
    pc = lambda x: round(100 * float(np.mean(x)), 1)
    for q in (.5, .4, 1.0):
        a, b, dead, good = mixpaths(q, 1, P), mixpaths(q, 2, P), mixpaths(0, 3, P), mixpaths(1, 4, P)
        m = SP.fit(a[0][~np.isnan(a[0])], a[1][~np.isnan(a[0])], dead[0][~np.isnan(dead[0])], dead[1][~np.isnan(dead[0])])
        out[f"model{int(q*100)}"] = m
        cut = a[2] < 126                                  # the line: 10 false in 100 half-years, as before
        for n in ("CUSUM_WIN", "CUSUM_R", "ROLL40", "STREAK"):
            ln = SP.line(np.where(cut, SP.stat(n, a[0], a[1], m), -np.inf), .10)
            at = {k: C.ring(SP.stat(n, x[0], x[1], m), x[2], ln) for k, x in (("same", b), ("dead", dead), ("full2026", good))}
            out[f"{int(q*100)}|{n}"] = {"line": round(ln, 3), "false_126": pc(at["same"] < 126), "false_252": pc(at["same"] < 252), "dead_63": pc(at["dead"] < 63), "dead_126": pc(at["dead"] < 126), "dead_252": pc(at["dead"] < 252),
                                     "median_dead": int(np.median(at["dead"])) if np.median(at["dead"]) < 10 ** 5 else None, "false_if_2026": pc(at["full2026"] < 126), "avg_r": round(float(np.nanmean(a[0])), 2)}
            print(q, n, out[f"{int(q*100)}|{n}"], flush=True)
    # trades needed to tell two averages apart (5% false, 80% found), plain normal arithmetic
    sd = 2.1
    out["trades_needed"] = {f"{g}R against 0R": int(np.ceil(((1.645 + .842) * sd / g) ** 2)) for g in (.77, .4, .3, .2)}
    x = [r for d in P["2026"] for r, *_ in d]; rng = np.random.default_rng(5)
    boot = [np.mean([r for i in C.blocks(len(P["2026"]), len(P["2026"]), rng) for r, *_ in P["2026"][i]]) for _ in range(4000)]
    out["mean_2026"] = {"avg": round(float(np.mean(x)), 2), "p5": round(float(np.percentile(boot, 5)), 2), "p95": round(float(np.percentile(boot, 95)), 2), "n": len(x)}
    print(out["trades_needed"], out["mean_2026"])
    json.dump(out, open(os.path.join(C.HERE, "honest.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
