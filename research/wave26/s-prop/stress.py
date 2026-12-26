"""The B50 / B25 fixed-$ rules against LIVE: (1) history itself resampled, (2) LIT + ATLAS on one account, (3) worst years, (4) finer sizes."""
import json, os
import numpy as np
import sim as S
RULE = {"B50": dict(ek=1, eusd=500, fk=1, fusd=300), "B25": dict(ek=1, eusd=250, fk=1, fusd=150), "B25f": dict(fk=1, fusd=150)}
import sys; BOT = sys.argv[1] if len(sys.argv) > 1 else "atlas"
t, s = S.load_both(1, 1) if BOT == "both" else S.load(); L, n = S.pools(t, s); base = L["O"][0]
out = {}

def pick(days, N, D, rng, block=5):
    """paths from one resampled history: days = array of day numbers in the resampled order."""
    st = rng.integers(0, len(days) - block + 1, (N, (D + block - 1) // block))
    return days[(st[:, :, None] + np.arange(block)).reshape(N, -1)[:, :D]].astype(np.int32)

rng = np.random.default_rng(26)
for nm, a, b in (("2021-25", 0, n[0]), ("2026", n[0], sum(n))):
    for key in RULE:
        d, w, ww = [], [], []
        for _ in range(300):                                   # 300 other histories: 20-day blocks of the real one
            m = b - a
            q = rng.integers(a, b - 20 + 1, m // 20 + 1)
            days = (q[:, None] + np.arange(20)).ravel()[:m]
            I = pick(days, 1500, 252, rng)
            x = S.go(key[:3], (base, 0, None), I)[:, 0].mean() / 12
            y = S.go(key[:3], (base, 0, None), I, S.policy(key[:3], **RULE[key]))[:, 0].mean() / 12
            d.append(y - x); w.append(x); ww.append(y)
        d = np.array(d)
        out[f"{key} {nm}"] = r = {"live": round(float(np.mean(w))), "rule": round(float(np.mean(ww))), "diff": round(float(d.mean())), "diff_p5": round(float(np.quantile(d, .05))),
              "diff_p95": round(float(np.quantile(d, .95))), "share_better": round(float((d > 0).mean()), 3), "rule_p5": round(float(np.quantile(ww, .05))), "rule_p95": round(float(np.quantile(ww, .95))), "rule_above_0": round(float((np.array(ww) > 0).mean()), 3)}
        print(key, nm, r, flush=True)
yr = np.array([x[:4] for x in s if "2021-10-18" <= x <= "2026-12-22"])
for y in ("2022", "2023", "2024", "2025", "2026"):              # each calendar year alone
    dd = np.where(yr == y)[0]; I = pick(dd, 15000, 252, np.random.default_rng(5))
    r = {}
    for p in ("B25", "B50"):
        r[p] = [round(S.go(p, (base, 0, None), I)[:, 0].mean() / 12), round(S.go(p, (base, 0, None), I, S.policy(p, **RULE[p]))[:, 0].mean() / 12)]
    out["year " + y] = r; print(y, r, flush=True)
json.dump(out, open(os.path.join(S.HERE, f"stress_{BOT}.json"), "w"), indent=1)
