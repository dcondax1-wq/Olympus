"""python build.py DIR  -> DIR/feat.npz (one row per window and minute left), DIR/facts.json. Needs DIR/spot.npz and DIR/perp.npz (Binance 1-minute bars)."""
import sys, json, math, numpy as np
D = sys.argv[1] + "/"


def grid(f, t0, n):
    z = np.load(D + f); i = ((z["t"] - t0) // 60).astype(int); ok = (i >= 0) & (i < n); i, x, vw = i[ok], z["x"][ok].astype(np.float64), z["vw"][ok]
    has = np.zeros(n, bool); has[i] = x[:, 4] > 0; c = np.full(n, np.nan); c[i] = x[:, 3]; v = np.zeros(n); v[i] = x[:, 4]; b = np.zeros(n); b[i] = x[:, 6]; w = np.full(n, np.nan); w[i] = np.where(x[:, 4] > 0, vw, np.nan)
    j = np.maximum.accumulate(np.where(np.isfinite(c), np.arange(n), 0)); return has, np.log(c[j]), v, b, w


def main():
    z = np.load(D + "spot.npz")["t"]; t0 = int(z[0] // 900 * 900); n = int((z[-1] - t0) // 60 + 1)
    hs, ls, vs, bs, ws = grid("spot.npz", t0, n); hp, lp, vp, bp, _ = grid("perp.npz", t0, n)
    C = np.arange(1500 + 960, n, 15)                                          # window closes, in minutes from t0 (the close is the START of bar C)
    ok = hs[C - 1] & hs[C - 16]; C = C[ok]; y = ws[C - 1] >= ws[C - 16]; big = np.log(ws[C - 1] / ws[C - 16])
    np.savez(D + "win.npz", close=t0 + C * 60, y=y, move=big)
    r = np.diff(ls, prepend=ls[0]); rp = np.diff(lp, prepend=lp[0]); cs = lambda a: np.concatenate([[0], np.cumsum(a)]); q2, V, B, VP, BP = cs(r * r), cs(vs), cs(bs), cs(vp), cs(bp); X, W, M, Z = [], [], [], []
    roll = lambda c, now, k: c[now] - c[np.maximum(now - k, 0)]                              # the k bars that ended at `now`
    prev = np.sign(np.where(hs[C - 16] & hs[np.maximum(C - 31, 0)], np.log(ws[C - 16] / ws[C - 31]), 0)); prev = np.nan_to_num(prev)
    for m in range(14, 1, -1):
        now = C - m; p = ls[now - 1]; d = p - np.log(ws[C - 16]); s = {k: np.sqrt(np.maximum(roll(q2, now, k) / k, 1e-10)) for k in (5, 15, 60, 240, 1440)}; T = m - 40 / 60
        sig = np.sqrt((s[15] ** 2 + s[60] ** 2 + s[1440] ** 2) / 3); z0 = d / (sig * math.sqrt(T)); lk = lambda k: p - ls[np.maximum(now - 1 - k, 0)]; u = s[60]
        sh = lambda b, v, k: roll(b, now, k) / np.maximum(roll(v, now, k), 1e-9) - .5; bas = lp - ls; tod = ((t0 + now * 60) // 60) % 1440; dow = ((t0 + now * 60) // 86400 + 3) % 7
        f = [z0, *[d / (s[k] * math.sqrt(T)) for k in (5, 15, 60, 240, 1440)], *[lk(k) / (u * math.sqrt(k)) for k in (1, 3, 5, 15, 60)], *[sh(B, V, k) for k in (1, 5, 15)],
             *[sh(BP, VP, k) for k in (1, 5, 15)], (bas[now - 1] - bas[np.maximum(now - 61, 0)]) / u, (bas[now - 1] - bas[np.maximum(now - 6, 0)]) / u,
             np.log(np.maximum(roll(V, now, 5) / 5, 1e-6) / np.maximum(roll(V, now, 1440) / 1440, 1e-6)), np.log(s[5] / s[60]), np.log(s[60] / s[1440]), np.log(s[1440]), tod, dow, np.full(len(C), m), prev]
        X.append(np.array(f, np.float32).T); W.append(np.arange(len(C))); M.append(np.full(len(C), m)); Z.append(z0)
    np.savez(D + "feat.npz", X=np.concatenate(X), w=np.concatenate(W), m=np.concatenate(M), z=np.concatenate(Z).astype(np.float32)); print("windows", len(C), "rows", len(C) * 13)


NAMES = "z z5 z15 z60 z240 z1440 r1 r3 r5 r15 r60 bs1 bs5 bs15 bp1 bp5 bp15 bas60 bas5 vol5 s5_60 s60_1440 s1440 tod dow m prev".split()
if __name__ == "__main__":
    main()
