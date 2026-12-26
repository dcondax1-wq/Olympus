"""s-book, harder bars before a rule may trade (PREREG2.md). Writes strict.json."""
from run import *


@njit(cache=True)
def picks(M, months, K, minn, tmin, blocks, every):
    """blocks = day index where each year block ends (2022-12, 2023-12, ...); every = all finished blocks > 0"""
    R = M.shape[2]; nm = len(months) - 1; P = np.full((nm, K), -1, np.int64); S = np.full((nm, R), np.nan); D = M[0] - M[1]
    for a in range(nm):
        e = months[a]; mu, sd, ok = np.zeros(R), np.zeros(R), np.zeros(R, np.bool_)
        for r in range(R):
            g, l, c, q = M[0, :e, r].sum(), M[1, :e, r].sum(), M[2, :e, r].sum(), (D[:e, r] ** 2).sum()
            mu[r] = (g - l) / e; v = q / e - mu[r] ** 2
            if c < minn or v <= 0:
                continue
            sd[r] = v ** .5; S[a, r] = mu[r] / sd[r] * e ** .5; y = g > l and g >= 1.05 * l and S[a, r] >= tmin
            if every:
                b = 0
                for z in blocks:
                    if z <= e:
                        y = y and D[b:z, r].sum() > 0; b = z
            ok[r] = y
        n = 0
        for r in np.argsort(-np.where(np.isnan(S[a]), -1e9, S[a])):
            if n == K:
                break
            if ok[r]:
                good = True
                for h in range(n):
                    w = P[a, h]
                    if ((D[:e, r] * D[:e, w]).sum() / e - mu[r] * mu[w]) / (sd[r] * sd[w]) >= .30:
                        good = False; break
                if good:
                    P[a, n] = r; n += 1
    return P, S


SPEC = {"T2": (8, 2.0, False), "T1.5": (8, 1.5, False), "T2.5": (8, 2.5, False), "EY": (8, -9.0, True), "EY4": (4, -9.0, True)}


def job(a):
    kind, seed, n, base, alt, months, bl = a
    rng = np.random.default_rng(seed); nd = base.shape[1]; out = []
    for _ in range(n):
        X = np.where((rng.random(nd) < .5)[None, :, None], alt, base) if kind == "SIDE" else np.ascontiguousarray(alt[rng.integers(0, alt.shape[0], nd), :, np.arange(nd)].transpose(1, 0, 2))
        out.append([float(exact(X, weights(picks(X, months, SPEC[k][0], 40, SPEC[k][1], bl, SPEC[k][2])[0], months, nd, X.shape[2]))[0].sum()) for k in ("T2", "EY")])
    return out


if __name__ == "__main__":
    t0 = time.time(); m, T, A = setup(); days, nd = m.days, len(m.days); months, mn = month_edges(days)
    rs = [r for r in sorted(T.rule.unique()) if not r.startswith("mined/") and r not in ("s-vix/V5", "s-momentum/M5")]; R = len(rs)
    X = T[T.rule.isin(rs)].reset_index(drop=True); real = mats(X, X.usd.to_numpy(), rs, nd); bl = np.array([days.searchsorted(f"{y}-01-01") for y in (2023, 2024, 2025, 2026)])
    e = Mkt("ES"); TE = dayflat(pd.read_pickle(os.path.join(HERE, "cache/trades_ES.pkl")), e); TE = TE[TE.rule.isin(rs)].reset_index(drop=True); pos = np.minimum(days.searchsorted(e.days), nd - 1)
    ME = mats(TE, TE.usd.to_numpy(), rs, len(e.days)); base = mats(X, reb(X, m), rs, nd); mir = mats(X, reb(X, m, side=-X.side.to_numpy(np.int64)), rs, nd)
    aft = np.stack([mats(X, reb(X, m, off=o), rs, nd) for o in range(1, 21)]); out = {}; jobs = []
    for k, (K, tm, ev) in SPEC.items():
        P, S = picks(real, months, K, 40, tm, bl, ev); W, Z = weights(P, months, nd, R), score_matrix(S, months, nd); B, d, lo = account(X, m, W, rs, Z); ex = exact(real, W)[0]
        mo = pd.Series(d, days)["2023":].resample("ME").sum(); n = (P >= 0).sum(1)
        out[k] = {"account": table(days, d, days[B.di], B.usd.to_numpy()), "exact": table(days, ex), "drop5days": round(float(d.sum() - np.sort(d)[-5:].sum())), "best_month_share": round(float(mo.max() / mo.sum()), 2) if mo.sum() > 0 else None,
                  "es_net": round(float(exact(ME, W[pos])[0].sum())), "rules_held": [int(n.min()), round(float(n.mean()), 1), int(n.max())], "months_empty": int((n == 0).sum()),
                  "who": {rs[i]: int(c) for i, c in pd.Series(P[P >= 0]).value_counts().head(8).items()}}
        if k in ("T2", "EY"):
            tr = np.zeros(nd, bool); tr[B.di.unique()] = True; B2, d2, l2 = account(X, m, W, rs, Z, atlas=A); t2 = np.zeros(nd, bool); t2[B2.di.unique()] = True
            for pn, a, z in (("2023-25", "2023-01-01", "2025-12-31"), ("2026", "2026-01-01", "2026-12-31")):
                q = np.flatnonzero((days >= a) & (days <= z)); I = boot(len(q), 5000)
                jobs += [((pn, n_), acc, x[q], y[q], t[q], I) for acc in ("B25", "F25") for n_, x, y, t in ((k, d, lo, tr), (k + "+ATLAS", d2, l2, t2))]
    with Pool(4) as pool:
        for kind, alt in (("SIDE", mir), ("DAY_AFTER", aft)):
            j = [pool.apply_async(job, ((kind, 400 + s, ND // 4, base, alt, months, bl),)) for s in range(4)]; x = np.array([r for q in j for r in q.get()])
            for c, k in enumerate(("T2", "EY")):
                K, tm, ev = SPEC[k]; act = float(exact(base, weights(picks(base, months, K, 40, tm, bl, ev)[0], months, nd, R))[0].sum())
                out[k][kind] = {"actual": round(act), "null_mean": round(x[:, c].mean()), "null_p95": round(np.percentile(x[:, c], 95)), "p": round(float((1 + (x[:, c] >= act).sum()) / (len(x) + 1)), 4)}
        out["mffu"] = {}
        for (pn, n), acc, r in pool.imap_unordered(sim_job, jobs):
            out["mffu"].setdefault(f"{pn} {acc}", {})[n] = [r["first_payout"], r["blown_before_payout"], r["usd_month"]]
    json.dump(out, open(os.path.join(HERE, "strict.json"), "w"), indent=1, default=float); print("done", round(time.time() - t0, 1))
