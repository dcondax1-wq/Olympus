"""python -X utf8 research/wave26/s-swing/insure.py -> insure.json (PREREG addendum E; seconds)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab import *
from run import after_tax
FAM = ("T1", "T2", "T4", "T5"); out = {"drop_luck": {}, "money": {}}


def worst(g):
    e = np.cumsum(np.log1p(g), axis=-1)
    return np.exp((e - np.maximum(np.maximum.accumulate(e, axis=-1), 0)).min(-1)) - 1


def luck(d, a):
    k = d.index >= a; r, rf = d.r.to_numpy()[k], d.rf.to_numpy()[k]; n = len(r)
    sh = np.random.default_rng(26).integers(252, n - 252, 2000); obs, nul = [], []
    for ru in FAM:
        w = weights(ru, 0, d)[k]; ww = np.r_[w, w]; obs.append(float(worst(growth(w, r, rf))))
        nul.append(np.concatenate([worst(growth(np.stack([ww[n - s:2 * n - s] for s in sh[i:i + 100]]), r, rf)) for i in range(0, 2000, 100)]))
    obs, nul = np.array(obs), np.array(nul); mu, sd = nul.mean(1), nul.std(1)
    zb = ((nul - mu[:, None]) / sd[:, None]).max(0)
    return {"hold": round(float(worst(r)), 3), **{ru: {"drop": round(obs[i], 3), "random_middle": round(float(np.median(nul[i])), 3), "p": round(float((1 + (nul[i] >= obs[i]).sum()) / 2001), 4),
            "p_best_of_4": round(float((1 + (zb >= (obs[i] - mu[i]) / sd[i]).sum()) / 2001), 4)} for i, ru in enumerate(FAM)}}


def mix_tax(share, r, rf, ix, st=.24, lt=.15):
    """Constant share, rebalanced on the first session of a year; average-cost gains (all long term after year one), T-bill interest taxed as income."""
    v = b = share; c = 1 - share; I = 0.0; low = pk = 1.0; dd = 0.0
    for i in range(len(r)):
        if i and ix[i].year != ix[i - 1].year:
            c -= max(I, 0) * st; I = 0.0
            sell = v - share * (v + c)
            if sell > 0: q = sell / v; c += sell * (1 - COST) - lt * max(sell - b * q, 0); b *= 1 - q; v -= sell
            else: v -= sell; b -= sell; c += sell * (1 + COST)
        x = c * rf[i]; I += x; c += x; v *= 1 + r[i]
        pk = max(pk, v + c); dd = min(dd, (v + c) / pk - 1)
    return v + c - lt * max(v - b, 0) - max(I, 0) * st, dd


if __name__ == "__main__":
    comp = frame("NASDAQCOM", "NASDAQXCMP")
    for n, d, a in (("Nasdaq 1972-2026", comp, START), ("Nasdaq 1999-2026", comp, "1999-01-01"), ("Nasdaq-100 1987-2026", frame("NASDAQ100", "NASDAQXNDX"), "1987-06-01"), ("Japan 1972-2026", frame("NIKKEI225", rf=False, since="1970-01-01"), START)):
        out["drop_luck"][n] = luck(d, a)
    w0 = weights("T1", 0, comp)
    for n, a, b in (("1972-26", START, "2026"), ("1972-98", START, "1998"), ("1999-26", "1999-01-01", "2026")):
        k = (comp.index >= a) & (comp.index <= b + "-12-31"); r, rf, ix, w = comp.r.to_numpy()[k], comp.rf.to_numpy()[k], comp.index[k], w0[k]
        g = growth(w, r, rf); h, t = np.cumprod(1 + r), np.cumprod(1 + g); half = (h + t) / 2; ones = np.ones(len(r)); at = lambda q: after_tax(q, r, rf, ix)
        less, dd = mix_tax(.56, r, rf, ix); free, _ = mix_tax(.56, r, rf, ix, 0, 0)
        D = lambda e: round(float((e / np.maximum.accumulate(np.r_[1, e])[1:] - 1).min()), 3)
        out["money"][n] = {"hold": [round(1e4 * h[-1]), round(1e4 * at(ones)), D(h)], "T1": [round(1e4 * t[-1]), round(1e4 * at(w)), D(t)], "half_half": [round(1e4 * half[-1]), round(5e3 * (at(ones) + at(w))), D(half)],
                           "hold_56": [round(1e4 * free), round(1e4 * less), round(dd, 3)]}
    json.dump(out, open(os.path.join(HERE, "insure.json"), "w"), indent=1)
    for x, y in out.items():
        for a, b in y.items(): print(x, a, b)
