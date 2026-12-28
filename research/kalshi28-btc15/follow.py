"""python follow.py DIR  -> follow-ups A (drift) and B (patient buying) of PREREG.md. Needs push.npz, check.json.gz, ohlc.json.gz"""
import sys, os, json, gzip, numpy as np
from scipy.special import ndtr, ndtri
import exam
D = sys.argv[1] + "/"; Q = dict(np.load(D + "push.npz")); G = {(int(c), int(m)): float(p) for c, m, p in zip(Q["close"], Q["m"], Q["push"])}; OUT = {}
SPLIT = 1795046400  # 2026-11-19 00:00 UTC is not a rule: blocks are the files' own (pick to Nov 17, check from Nov 18)


def main():
    A, B = exam.load(os.path.join(exam.H, "..", "kalshi_edge_K4", "data", "crypto_BTC.json.gz")), exam.load(D + "check.json.gz"); rng = np.random.default_rng(7); R = {}
    for n, a in (("pick", A), ("check", B)): R[n] = (a, np.array([G.get((int(r[0]), int(r[1])), np.nan) for r in a]))
    print("\nA. DRIFT. slope 1 = Kalshi ignores the push, 0 = Kalshi already knows it")
    for hi, lo in ((14, 11), (10, 7), (6, 2), (14, 2)):
        o = []
        for n, (a, g) in R.items():
            k = (a[:, 1] <= hi) & (a[:, 1] >= lo) & np.isfinite(g); q = (a[k, 2] + a[k, 3]) / 2; e = ndtr(ndtri(np.clip(q, .003, .997)) + g[k]) - q; r = a[k, 6] - q; d = a[k, 0] // 86400; u, di = np.unique(d, return_inverse=True); x, y = np.bincount(di, e * r), np.bincount(di, e * e)
            i = rng.integers(0, len(u), (4000, len(u))); b = x[i].sum(1) / y[i].sum(1); v = [x.sum() / y.sum(), *np.percentile(b, [5, 95]), (b <= 0).mean(), 100 * np.abs(e).mean()]; OUT[f"A {n} {hi}-{lo}"] = [float(t) for t in v]; o.append("%s %.2f (%.2f to %.2f) p %.3f, usual push %.1fc" % (n, *v))
        print(f"  {hi}-{lo} min left:", " | ".join(o))
    for n, (a, g) in R.items():
        q = (a[:, 2] + a[:, 3]) / 2; p = ndtr(ndtri(np.clip(q, .003, .997)) + np.nan_to_num(g)); b = a.copy(); b[:, 1] = np.minimum(b[:, 1], 13); gg, d, x, w, pl = exam.bets(b, p, .01); c = exam.ci(gg, d) if len(gg) > 20 else (0, 0, 0, 1); OUT[f"A bets {n}"] = [len(gg), *c]; print("  bets %s: %d, %+.2fc a contract (%+.1f to %+.1f) p %.3f, luck-only %+.2f" % (n, len(gg), 100 * c[0], 100 * c[1], 100 * c[2], c[3], 100 * pl.mean() if len(gg) else 0))
    rows = json.load(gzip.open(D + "ohlc.json.gz")); print("\nB. PATIENT BUYING (no fee; filled only when a trade went 1c past us), windows", len(rows)); res = {}
    for mode in ("push", "flipped", "random side"):
        F = []
        for r in rows:
            c = int(r["close"]); q = {int(x[0]): x for x in r["c"]}; y = r["res"] == "yes"; tries = 0
            for m in range(14, 6, -1):
                x, nx, g = q.get(c - 60 * m), q.get(c - 60 * m + 60), G.get((c, m))
                if not x or not nx or g is None or None in x[1:3] or nx[3] is None or not 0 < x[1] < x[2] < 1 or x[2] - x[1] > .03001: continue
                mid = (x[1] + x[2]) / 2; g = -g if mode == "flipped" else g; p = float(ndtr(ndtri(mid) + g)); yes = p - x[1] >= p * 0 + (x[2] - p) if mode != "random side" else rng.random() < .5; edge = p - x[1] if yes else x[2] - p; px = x[1] if yes else 1 - x[2]
                if (mode != "random side" and edge < .01) or not .05 <= px <= .95: continue
                if mode == "random side" and abs(p - mid) < .005: continue
                tries += 1; hit = nx[3] <= x[1] - .01 + 1e-9 if yes else nx[4] >= x[2] + .01 - 1e-9
                if hit: F.append((c // 86400, (y if yes else not y) - px, px, m, tries, abs(p - mid))); break
        a = np.array(F, float); cut = 20775 if False else None
        for n, k in (("all", np.ones(len(a), bool)), ("to Nov 17", a[:, 0] < 1794960000 // 86400), ("from Nov 18", a[:, 0] >= 1794960000 // 86400), ("push 2c+", a[:, 5] >= .02), ("push 3c+", a[:, 5] >= .03)):
            if k.sum() < 30: continue
            v = exam.ci(a[k, 1], a[k, 0]); OUT[f"B {mode} {n}"] = [int(k.sum()), *v]; print("  %-11s %-11s fills %5d  %+.2fc a contract (%+.2f to %+.2f) p %.3f" % (mode, n, k.sum(), 100 * v[0], 100 * v[1], 100 * v[2], v[3]))
    json.dump(OUT, open(os.path.join(exam.H, "follow.json"), "w"), indent=0)


if __name__ == "__main__":
    main()
