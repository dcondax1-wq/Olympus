"""Every gate on one real rule. A trade = core.walk's dict + "opp": $ of its mirror image (same bar, stop size and exit, other side)."""
import math
import numpy as np
import core as K
import ideamill as IM

TRY_BAR = ((1, 1.0), (10, 2.3), (50, 2.7), (200, 3.0))


def bar(n): return next((t for m, t in TRY_BAR if n <= m), 3.0)


def mill(B, D_R, T, R, meta):
    """The mill's own steps for a daily R series and its trades."""
    m = K.mask(B, *IM.DISC); x = D_R[m]; ks = np.array([t["k"] for t in T]); R = np.asarray(R)
    p = IM.boot_p(x); n = int(m[ks].sum()); H = [R[K.mask(B, *s)[ks]] for s in IM.HOLD.values()]; sh = IM.sharpe(x) * 252 ** .5
    g = dict(n=n, p=round(p, 5), sharpe=round(sh, 2), G0=n >= 100, G1=bool(p <= meta["P_G1"] and x.mean() > 0), v3A=bool(p <= meta["P_V3"] and x.mean() > 0),
             G2=bool(IM.dsr(x, meta["trials"], meta["var_sr"])[0] >= .95), G3=bool(all(len(y) >= 10 and y.mean() > 0 and IM.pf(y) >= 1.1 for y in H)),
             hold=[[len(y), round(float(y.mean()), 3) if len(y) else None, round(IM.pf(y), 2) if len(y) else None] for y in H])
    g["pass"] = g["G0"] and g["G1"] and g["G2"] and g["G3"]; return g


def standard(B, T, v, tries=1, D=None, p_days=None):
    """STANDARD-1 (PREREG addendum 1). v = $ at real fills; D = marked daily $ if trades span days."""
    v = np.asarray(v, float); D = K.daily(B, T, v) if D is None else D; o = K.mask(B, "2021-10-01", "2025-12-31"); y = K.mask(B, "2026-01-01", "2026-12-31")
    ks = np.array([t["k"] for t in T]); s = o[ks]; opp = np.array([t["opp"] for t in T], float)
    z = (v - (v + opp) / 2)[s].sum() / max(1e-9, math.sqrt((((v - opp) / 2)[s] ** 2).sum())); p = K.norm_sf(z)
    if p_days is not None: p = max(p, p_days)
    r = dict(t=round(K.tval(D[o]), 2), bar=bar(tries), net26=round(float(D[y].sum())), p_twin=round(p, 4), wo10=round(float(np.sort(v)[:-10].sum())))
    r["ok"] = [r["t"] >= r["bar"], r["net26"] > 0, p <= .05, r["wo10"] > 0]; r["pass"] = all(r["ok"])
    r["house"] = bool(all(D[K.mask(B, a, b)].sum() > 0 for a, b in (("2021-10-01", "2025-12-31"), ("2026-01-01", "2026-06-30"), ("2026-07-01", "2026-12-31"))))
    return r
