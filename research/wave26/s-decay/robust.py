"""Post-hoc stress of the picked alarm (added after the first run, no pick is made from it). -> robust.json"""
import json, os
import numpy as np
import core as C
SP = C.SP
D = json.load(open(os.path.join(C.HERE, "detect.json")))
M, LINE, H, N = D["model"], D["detectors"]["CUSUM_WIN|10"]["line"], 126, 3000


def fl(P):
    a = np.array([(r, t) for d in P for r, t, *_ in d], float); return a[:, 0], a[:, 1]


def share(at, k=10 ** 6):
    return round(100 * float((at < k).mean()), 1)


def main():
    P = {k: C.pool(k)[0] for k in C.POOLS}
    out = {}
    # 1 win cutoff and calibration half moved
    out["cutoff"] = {}
    for cut in (0.0, 0.3, 1.0, 2.0):
        for cal in ("H1", "H2"):
            other = "H2" if cal == "H1" else "H1"
            SP.WIN = cut
            m = SP.fit(*fl(P[cal]), *fl(P["OLD_A"]))
            go = lambda w, g, o, ch, s: C.paths(w, H, N, s, {"good": P[g], "old": P[o]}, ch)
            a = go("GOOD", cal, "OLD", 0, 1); ln = SP.line(SP.stat("CUSUM_WIN", a[0], a[1], m), .10)
            b = go("GOOD", other, "OLD", 0, 2); fa = share(C.ring(SP.stat("CUSUM_WIN", b[0], b[1], m), b[2], ln))
            c = go("DEAD", cal, "OLD", 40, 3); at = C.ring(SP.stat("CUSUM_WIN", c[0], c[1], m), c[2], ln)
            ok = (at >= 40) & (at < 10 ** 6)
            out["cutoff"][f"win>{cut}|set on {cal}"] = {"win_good": round(100 * m["w1"], 1), "win_old": round(100 * m["w0"], 1), "line": round(ln, 2), "false_other_half": fa,
                                                     "caught63": round(100 * float((ok & (at < 103)).mean()), 1), "median_days": int(np.median(np.where(ok, at - 40, 999)))}
    SP.WIN = 0.3
    # 2 real order: start on every day of 2021-25, how long until it rings; and rolling half-years of 2026
    seq = lambda Q: [np.array(x, float) for x in zip(*[(r, t, k) for k, d in enumerate(Q) for r, t, *_ in d])]
    for name in ("OLD", "2026"):
        r, t, S = seq(P[name]); n = len(P[name]); w = []
        for s0 in range(0, n - H, 3):
            k = (S >= s0) & (S < s0 + H)
            x = SP.stat("CUSUM_WIN", r[k], t[k], M)[0]
            i = np.nonzero(x > LINE)[0]
            w.append(S[k][i[0]] - s0 if len(i) else 10 ** 6)
        w = np.array(w)
        out[f"real_order_{name}"] = {"starts": len(w), "rang": share(w), "in63": share(w, 63), "median_days": int(np.median(w)) if np.median(w) < 10 ** 5 else None}
    # 3 a slow fade: the chance of an OLD block grows from 0 to 1 over the half-year
    rng = np.random.default_rng(4); rows = []
    for _ in range(N):
        s = []
        for b in range(2 * H // 5):
            src = P["OLD"] if rng.random() < min(1.0, b / (H / 5)) else P["2026"]
            s += [src[i] for i in C.blocks(len(src), 5, rng)]
        r, t, S = seq(s); x = SP.stat("CUSUM_WIN", r, t, M)[0]; i = np.nonzero(x > LINE)[0]
        rows.append(S[i[0]] if len(i) else 10 ** 6)
    a = np.array(rows); out["slow_fade"] = {"rang_by_126": share(a, 126), "rang_by_252": share(a), "median_day": int(np.median(a))}
    # 4 how good must ATLAS still be for the alarm to stay quiet: share of 2026 blocks from 0 to 100%
    out["mix"] = {}
    for q in (0, .25, .5, .75, .9, 1):
        rows, rr = [], []
        for _ in range(N // 2):
            s = []
            for b in range(-(-H // 5)):
                src = P["2026"] if rng.random() < q else P["OLD"]
                s += [src[i] for i in C.blocks(len(src), 5, rng)]
            r, t, S = seq(s[:H]); rr.append(r.mean()); x = SP.stat("CUSUM_WIN", r, t, M)[0]; rows.append(bool((x > LINE).any()))
        out["mix"][str(int(q * 100))] = {"avg_r": round(float(np.mean(rr)), 2), "rang_in_half_year": round(100 * float(np.mean(rows)), 1)}
    json.dump(out, open(os.path.join(C.HERE, "robust.json"), "w"), indent=1); print(json.dumps(out, indent=0))


if __name__ == "__main__":
    main()
