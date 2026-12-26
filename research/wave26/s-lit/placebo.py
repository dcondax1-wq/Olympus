"""s-lit addendum B: LIT against random days at the same minute, same exits.   python -X utf8 research/wave26/s-lit/placebo.py -> placebo.json"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import study as S  # noqa: E402
M, lit, TK = S.M, S.lit, .25


def first(m):
    i = int(m.argmax()) if len(m) else 0; return i if len(m) and m[i] else 10 ** 9


def manage(B, rng_of, day_k, t, d, risk, rr, one):
    """R after costs of an entry at the open of the bar at epoch t (+1 tick), exits as live. None = no bar there."""
    if day_k not in rng_of: return None
    a, b = rng_of[day_k]; f = a + int(np.searchsorted(B.t[a:b], t))
    if f >= b or B.t[f] != t or B.mod[f] >= 955: return None
    hi, lo, c, o = B.dirs(d); e = float(o[f]) + TK; stop, tg = e - risk, e + rr * risk
    flat = first((B.mod[f:b] >= 955)); n = min(b - f, flat + 1); H, L, C = hi[f:f + n], lo[f:f + n], c[f:f + n]
    i_s, i_b, i_t = first(L <= stop), first(H >= e + risk), first(H >= tg); ex = None
    if one and n > 15 and i_s > 14 and i_b > 14 and H[:15].max() < e + .5 * risk and C[14] < e - .3 * risk:
        ex, k = float(o[f + 15]) - TK, "CUT"
    elif i_s <= i_b:
        ex, k = (stop - TK, "STOP") if i_s < n else (float(C[-1]) - TK, "EOD")
    else:
        be = first(L[i_b + 1:] <= e + 1.25) + i_b + 1
        if i_t < be and i_t < n: ex, k = tg, "TARGET"
        elif be < n: ex, k = e + 1.25 - TK, "BE"
        else: ex, k = float(C[-1]) - TK, "EOD"
    return (ex - e - TK - (0 if k == "TARGET" else TK) - .95) / risk


def bounds(B):
    d = B.day; s = np.r_[0, np.flatnonzero(np.diff(d)) + 1]; z = np.r_[s[1:], len(d)]; return {int(d[i]): (int(i), int(j)) for i, j in zip(s, z)}


def main():
    rng = np.random.default_rng(28); idx = {str(x[0]): i for i, x in enumerate(M.days)}; out = {}; first5 = {}
    for i, (_, s, e) in enumerate(M.days):
        first5[i] = {int(m): (int(t), float(a)) for m, t, a in zip(M.mod[s:e], M.t[s:e], M.atr[s:e])}
    for tf, groups in (("1m", ["H1", "H2", "FRESH"]), ("5m", ["2021", "2022", "2023", "2024", "2025", "2026"])):
        B = lit.bars_1m(M) if tf == "1m" else lit.bars_5m(M); rb = bounds(B); one = tf == "1m"
        T = S.R.F.run({**S.LIVE, "tf": tf}, sessions=S.ALL)
        for g in groups:
            inn = (lambda d: S.span(d) == g) if one else (lambda d: d[:4] == g)
            tt = [t for t in T if inn(t["day"]) and (t["tf"] == 1) == one]; pool = [idx[d] for d in S.ALL if inn(d)]; mat, real, opp, engine = [], [], [], []
            for t in tt:
                k0 = idx[t["day"]]; mod5 = int(lit.pd.Timestamp(t["entry_t"], unit="s", tz="UTC").tz_convert("America/New_York").strftime("%H")) * 60 + int(t["entry_t"] % 3600 // 60); off = t["entry_t"] % 300; m5 = mod5 // 5 * 5
                rr = (t["target_px"] - t["entry_px"]) * t["dir"] / t["risk_pts"]; at0 = first5[k0].get(m5, (0, np.nan))[1]
                r0 = manage(B, rb, k0, t["entry_t"], t["dir"], t["risk_pts"], rr, one)
                if r0 is None: continue
                row = []
                for k in pool:
                    q = first5[k].get(m5); r = None
                    if k != k0 and q: r = manage(B, rb, k, q[0] + off, t["dir"], max(8., min(80., t["risk_pts"] * q[1] / at0)), rr, one)
                    row.append(np.nan if r is None else r)
                real.append(r0); mat.append([x for x in row if x == x]); opp.append(manage(B, rb, k0, t["entry_t"], -t["dir"], t["risk_pts"], rr, one))
                engine.append((t["exit_px"] if "exit_px" in t else np.nan, t["r"]))
            draws = np.mean([np.array(r)[rng.integers(0, len(r), 5000)] for r in mat], 0); m = float(np.mean(real))
            gross = [e[1] - (TK + (0 if t["exit"] == "TARGET" else TK) + .95) / t["risk_pts"] for e, t in zip(engine, tt)] if len(engine) == len(tt) else None
            out[f"{tf} {g}"] = {"n": len(real), "of": len(tt), "real_R": round(m, 2), "random_R": round(float(draws.mean()), 2), "random_p5_p95": [round(float(x), 2) for x in np.percentile(draws, [5, 95])],
                                "p": round(float((np.r_[draws, m] >= m).mean()), 4), "opposite_side_R": round(float(np.mean(opp)), 2), "engine_R": round(float(np.mean([e[1] for e in engine])), 2),
                                "self_check_max_diff_R": round(float(np.max(np.abs(np.array(gross) - real))), 3) if gross else None, "self_check_share_same": round(float(np.mean(np.abs(np.array(gross) - real) < .06)), 3) if gross else None}
            print(tf, g, out[f"{tf} {g}"], flush=True)
    o = sorted(out, key=lambda k: out[k]["p"]); run = 0
    for i, k in enumerate(o): run = max(run, min(1, (len(o) - i) * out[k]["p"])); out[k]["holm_p"] = round(run, 4)
    json.dump(out, open(os.path.join(HERE, "placebo.json"), "w"), indent=1)
    print({k: out[k]["holm_p"] for k in o})


if __name__ == "__main__":
    main()
