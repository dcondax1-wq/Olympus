"""Own redo of d-nqflow's planning numbers for ONE rule that trades once a day, 265 sessions.  python check_power.py
Trade model: stop -1 R, target +2 R (and a noisier one), $5.80 of $250 costs already inside the profit factor. No market data used."""
import numpy as np
from statistics import NormalDist
N = NormalDist(); rng = np.random.default_rng(9); Y, M = 265, 20000
def model(pf, noisy):
    w = 2.0; p = pf/(pf+w); a = rng.random((M, Y)) < p; x = np.where(a, w, -1.0)
    return x*rng.lognormal(-.18, .6, (M, Y)) if noisy else x
pf = lambda u: np.where(u > 0, u, 0).sum(1)/np.maximum(1e-9, -np.where(u < 0, u, 0).sum(1))
for noisy in (0, 1):
    big = model(1.3, noisy); m, s = big.mean(), big.std(); n = ((N.inv_cdf(.95)+N.inv_cdf(.8))*s/m)**2; n23 = ((N.inv_cdf(1-.05/23)+N.inv_cdf(.8))*s/m)**2
    t = lambda u: u.mean(1)/u.std(1, ddof=1)*Y**.5; u0 = model(1.0, noisy)
    print(["same size stops", "sizes vary"][noisy], f"| mean {m:.3f} R = ${m*250:.0f} at $250 | sessions needed {n:.0f}, as one of 23 {n23:.0f} | power in a year {np.mean(t(big)>1.645):.0%}, false alarm {np.mean(t(u0)>1.645):.1%}")
    print(f"   under PF 1.05 after a year: true 1.3 {np.mean(pf(big)<1.05):.1%}, no edge {np.mean(pf(u0)<1.05):.1%}; no edge shows 1.3+ {np.mean(pf(u0)>=1.3):.1%}")
    W = lambda u: [u[:, :132], u[:, 132:], u[:, 223:], u[:, 147:223], u[:, 24:147]]
    for lab, ex in (("five windows PF 1.15+", None), ("and deflated for 33 tries", 33)):
        ok = np.all([(pf(w) >= 1.15) for w in W(big)], 0); z = t(big)
        if ex: g = .5772; z = z-((1-g)*N.inv_cdf(1-1/ex)+g*N.inv_cdf(1-1/(ex*np.e))); ok &= z >= 1.645
        print("   gate:", lab, f"{ok.mean():.1%}")
