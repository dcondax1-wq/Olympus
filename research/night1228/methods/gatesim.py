"""Part A + B: planted edges and noise through every gate (PREREG.md). python -X utf8 gatesim.py [--reps 1600] -> sims.csv.gz, sims_meta.json (4 processes)"""
import argparse, gzip, itertools, json, math, os, time
import numpy as np, pandas as pd
import core as K
import ideamill as IM  # tools/ideamill.py: the mill's own functions

B = K.days("NQ"); ND = len(B.days)
SL = [j for j in K.S.CHECKS if 5 <= j <= 59]                      # bar closes 10:00 .. 14:30
MULT = (0.20, 0.25, 0.30)
A21 = K.mask(B, "2021-10-01", "2025-12-31"); A26 = K.mask(B, "2026-01-01", "2026-12-31")
H1 = K.mask(B, "2026-01-01", "2026-06-30"); H2 = K.mask(B, "2026-07-01", "2026-12-31")
YR = [K.mask(B, f"{y}-01-01", f"{y}-12-31") for y in (2022, 2023, 2024, 2025)]
LATE = K.mask(B, "2025-01-01", "2026-12-31")
DISC = K.mask(B, *IM.DISC); HOLD = {h: K.mask(B, *s) for h, s in IM.HOLD.items()}


def universe():
    """$ and R of every day x slot x side x stop; H = hold to 15:55 at real fills, T = the mill's 1 ATR stop, 2R, 1.45 points."""
    U = {"H": np.full((3, 2, ND, len(SL)), np.nan), "HR": np.full((3, 2, ND, len(SL)), np.nan), "HW": np.full((2, ND, len(SL)), np.nan),
         "T": np.full((2, ND, len(SL)), np.nan)}
    for k in range(14, ND):
        for s, j in enumerate(SL):
            e = B.O[k, j + 1]
            for di, d in enumerate((1, -1)):
                for mi, m in enumerate(MULT):
                    t = K.walk(B, k, j, d, e - d * m * B.adr[k]); u = K.usd(t)
                    U["H"][mi, di, k, s] = u; U["HR"][mi, di, k, s] = u / (t["risk"] * K.PV)
                    if mi == 1: U["HW"][di, k, s] = K.usd(t, K.WORST)
                r = B.atr5[k, j]
                if r >= 4:
                    t = K.walk(B, k, j, d, e - d * r, e + d * 2 * r); U["T"][di, k, s] = (t["pts"] - 1.45) / r
    return U


t0 = time.time(); U = universe()
ok = np.isfinite(U["H"][1]).all(0) & np.isfinite(U["T"]).all(0)
print("universe", ok.sum(), "slots", round(time.time() - t0), "s", flush=True)


def base(sh): return U["H"][1] if sh == "H" else U["T"]


def true_pf(sh, q):
    L, S_ = base(sh)[0][ok], base(sh)[1][ok]; w, l = np.maximum(L, S_), np.minimum(L, S_); p = q + (1 - q) / 2
    return (p * np.clip(w, 0, None) + (1 - p) * np.clip(l, 0, None)).sum() / (p * np.clip(-w, 0, None) + (1 - p) * np.clip(-l, 0, None)).sum()


def solve(sh, target):
    a, z = 0.0, 1.0
    if true_pf(sh, 0) >= target: return 0.0
    for _ in range(50):
        m = (a + z) / 2; a, z = (m, z) if true_pf(sh, m) < target else (a, m)
    return (a + z) / 2


T0 = [t for t in IM.load_trials() if t.get("proto") == IM.PROTO]; SC = [t for t in T0 if t["status"] == "scored"]
POOL = np.array([t["disc"]["p"] for t in SC]); NTR = len(T0); VSR = float(np.array([t["disc"]["sr"] for t in SC]).var())
FAM = {}
for t in SC: FAM.setdefault((t["spec"]["trigger"], t["spec"]["dir"]), []).append(t["disc"]["p"])
FP = {k: IM.simes(v) for k, v in FAM.items()}; NF = 52


def star(f):
    """largest p that still passes f (bisection on log10 p)."""
    a, z = -12.0, 0.0
    for _ in range(40):
        m = (a + z) / 2; a, z = (m, z) if f(10 ** m) else (a, m)
    return 10 ** a


P_G1 = star(lambda p: IM.bh(np.r_[POOL, p])[-1])
_oth = [v for k, v in FP.items() if k != ("or_break", "with")]
P_V3 = star(lambda p: IM.bh(np.array(_oth + [IM.simes(FAM[("or_break", "with")] + [p])]), IM.Q_FDR)[-1])


def draw(rng, sh, tpw, q, die=False):
    d = np.flatnonzero((rng.random(ND) < tpw / 5) & ok.any(1)); s = rng.integers(0, len(SL), len(d)); g = ok[d, s]; d, s = d[g], s[g]
    b = base(sh); win = np.where(b[0][d, s] >= b[1][d, s], 0, 1); qq = np.where(LATE[d], 0, q) if die else q
    return d, s, np.where(rng.random(len(d)) < qq, win, rng.integers(0, 2, len(d)))


def ser(d, v):
    x = np.zeros(ND); x[d] = v; return x


def measure(sh, d, s, sd):
    r = {}; usd = U["H"][1][sd, d, s]; R = U["HR"][1][sd, d, s] if sh == "H" else U["T"][sd, d, s]
    x = ser(d, usd if sh == "H" else R); xr = ser(d, R); dm = DISC[d]
    # the mill
    r["n_disc"] = int(dm.sum()); xd = xr[DISC]; r["p"] = IM.boot_p(xd) if xd.any() else 1.0
    r["G0"] = r["n_disc"] >= IM.MIN_DISC; r["G1"] = bool(r["G0"] and r["p"] <= P_G1 and xd.mean() > 0)
    r["dsr"] = IM.dsr(xd, NTR, VSR)[0]; r["G2x"] = r["dsr"] >= IM.DSR_MIN
    hs = [R[HOLD[h][d]] for h in HOLD]; r["G3x"] = all(len(y) >= IM.MIN_HOLD and y.mean() > 0 and IM.pf(y) >= IM.PF_HOLD for y in hs)
    r["mill"] = bool(r["G1"] and r["G2x"] and r["G3x"]); r["v3A"] = bool(r["G0"] and r["p"] <= P_V3)
    # house rule: money in 2021-25, Jan-Jun, Jul-Dec
    r["house"] = bool(x[A21].sum() > 0 and x[H1].sum() > 0 and x[H2].sum() > 0)
    if sh != "H": return r
    r["t"] = K.tval(x[A21]); r["net26"] = x[A26].sum(); r["yrs"] = int(sum(x[y].sum() > 0 for y in YR)); r["tall"] = K.tval(x)
    o = A21[d]; nb = [U["H"][m][sd, d, s][o].sum() for m in (0, 2)]
    for ds in (-1, 1):
        s2 = np.clip(s + ds, 0, len(SL) - 1); nb.append(np.nansum(U["H"][1][sd, d, s2][o]))
    r["plat"] = float(np.mean(np.array(nb) > 0)); r["net21"] = x[A21].sum(); r["pf21"] = K.pf(usd[o]); r["pfall"] = K.pf(usd)
    a, b = U["H"][1][0, d, s], U["H"][1][1, d, s]
    z = (usd - (a + b) / 2)[o].sum() / max(1e-9, math.sqrt((((a - b) / 2)[o] ** 2).sum())); r["ptw"] = K.norm_sf(z)
    r["wo10"] = float(np.sort(usd)[:-10].sum()); r["worst"] = float(U["HW"][sd, d, s].sum()); r["mo"] = float(usd.sum() / (ND / 21))
    return r


def cell(rng, name, sh, tpw, q, reps, best=1, die=False):
    out = []
    for i in range(reps):
        if best == 1:
            tr = draw(rng, sh, tpw, q, die)
        else:                                                      # tuning: keep the no-edge try with the most money in 2021-25
            b = None
            for _ in range(best):
                t = draw(rng, sh, tpw, q); v = base(sh)[t[2], t[0], t[1]][A21[t[0]]].sum()
                if b is None or v > b[0]: b = (v, t)
            tr = b[1]
        out.append({"cell": name, "shape": sh, "tpw": tpw, "rep": i, **measure(sh, *tr)})
    return out


def part(a):
    seed, reps = a; rng = np.random.default_rng(seed); rows = []
    for sh in "HT":
        for nm, tgt in EDGES:
            q = 0.0 if tgt is None else solve(sh, tgt)
            for tpw in (1, 3, 5): rows += cell(rng, nm, sh, tpw, q, reps)
    q0, q3 = solve("H", 1.0), solve("H", 1.3)
    for tpw in (1, 3, 5):
        for n in (10, 50, 200): rows += cell(rng, f"best of {n}", "H", tpw, q0, reps, best=n)
        rows += cell(rng, "dies 2025", "H", tpw, q3, reps, die=True)
    return rows


EDGES = (("random", None), ("PF1.00", 1.0), ("PF1.10", 1.1), ("PF1.20", 1.2), ("PF1.30", 1.3), ("PF1.50", 1.5))


def main():
    import multiprocessing as mp
    ap = argparse.ArgumentParser(); ap.add_argument("--reps", type=int, default=1600); ap.add_argument("--seed", type=int, default=1228); a = ap.parse_args()
    meta = {"P_G1": P_G1, "P_V3": P_V3, "pool": len(POOL), "trials": NTR, "var_sr": VSR, "reps": a.reps,
            "q": {f"{sh} {n}": [round(solve(sh, t), 4), round(true_pf(sh, solve(sh, t)), 3)] if t else [0.0, round(true_pf(sh, 0), 3)] for sh in "HT" for n, t in EDGES}}
    with mp.get_context("fork").Pool(4) as P: rows = sum(P.map(part, [(a.seed + i, a.reps // 4) for i in range(4)]), [])
    D = pd.DataFrame(rows); D.to_csv(os.path.join(K.HERE, "sims.csv.gz"), index=False, float_format="%.5g"); json.dump(meta, open(os.path.join(K.HERE, "sims_meta.json"), "w"), indent=1)
    print(json.dumps(meta)); print(D.groupby(["shape", "cell", "tpw"])[["G0", "G1", "G2x", "G3x", "mill", "v3A", "house"]].mean().mul(100).round(1).to_string())


if __name__ == "__main__":
    main()
