"""The primary test and family I (see PREREG.md, 17:34).  python primary.py old|final|all"""
from lib import *
ST = stations()


def fav(ms, h, k="x"):
    out = []
    for e, v in events(ms).items():
        m = v[0]
        if m["kind"] != k or m["stn"] not in ST or ST[m["stn"]].abroad: continue
        t = day0(m["stn"], m["day"]) + h * 3600; b = ST[m["stn"]].blend(k, m["day"], t); qs = [quote(x, t, 4 * 3600) for x in v]
        if not b or b[1] != b[1] or any(q is None for q in qs): continue
        i = int(np.argmax([q[0] + q[1] for q in qs])); out.append((min(int(b[1]), 4), v[i], qs[i], t))
    return out


def slope(B, x, reps=10000):
    """profit a contract against spread: least squares, whole days redrawn"""
    d = np.array([b["day"] for b in B]); y = np.array([b["pnl"] for b in B]); x = np.array(x, float); u, ix = np.unique(d, return_inverse=True)
    S = np.stack([np.bincount(ix, z) for z in (np.ones(len(x)), x, y, x * y, x * x)], 1); k = np.random.default_rng(26).integers(0, len(u), (reps, len(u)))
    f = lambda s: (s[..., 3] * s[..., 0] - s[..., 1] * s[..., 2]) / (s[..., 4] * s[..., 0] - s[..., 1] ** 2); r = f(S[k].sum(1))
    # placebo: the spreads of other days (whole days shuffled inside the sample) give this slope how often?
    return dict(n=len(x), days=len(u), cents_per_F=round(float(f(S.sum(0))) * 100, 2), ci=[round(float(z) * 100, 2) for z in np.percentile(r, [2.5, 97.5])], p=round(float((r >= 0).mean()), 4))


def main(what):
    ms = load(False) * (what != "final") + (load(True) if what != "old" else []); out = {}; keep = {}
    F = fav(ms, -5); R = [(s, bet(m, "yes", q, t, "P")) for s, m, q, t in F]; R = [(s, b) for s, b in R if b]; out["PRIMARY slope 19:00"] = slope([b for _, b in R], [s for s, _ in R])
    for g in (1, 2, 3, 4): out[f"favourite yes 19:00 spread {g}{'+' if g == 4 else ''}F"] = stat([b for s, b in R if s == g])
    for h, n in ((-9, "15:00"), (-3, "21:00"), (0, "00:00")): keep[f"G calm favourite {n}, spread 1F or less"] = [b for s, m, q, t in fav(ms, h) if s <= 1 for b in [bet(m, "yes", q, t, "G")] if b]
    for h, n in ((-5, "19:00"), (0, "00:00"), (8, "08:00")): keep[f"I wild favourite no {n}, spread 4F+"] = [b for s, m, q, t in fav(ms, h) if s >= 4 for b in [bet(m, "no", q, t, "I")] if b]
    for k, v in keep.items(): out[k] = stat(v)
    json.dump(out, open(f"{HERE}/primary_{what}.json", "w"), indent=0)
    if what == "final": pickle.dump(keep, open(f"{W}/bets_primary_final.pkl", "wb"))
    for k, v in out.items(): print(k, v)


if __name__ == "__main__": main(sys.argv[1])
