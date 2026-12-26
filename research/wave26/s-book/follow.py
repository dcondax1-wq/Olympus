"""s-book follow-ups (post-run, descriptive): one more tick of slippage; two accounts (ATLAS twice, or ATLAS + the book); how long a proof takes. Writes follow.json."""
from run import *


def life(a):
    """owner $ and first payout day for each path of one account"""
    key, acc, dly, low, traded, idx = a
    ev, fu = {"B25": (M.B25_EVAL, M.B25_FUND), "F25": (None, M.B25_FUND)}[acc]
    hit = low <= -fu.dll; d = np.where(hit, -fu.dll, dly); l = np.where(hit, -fu.dll, low); L = [[(d[i], l[i])] if traded[i] else [] for i in range(len(d))]
    R = [M.run_chain((L[i] for i in p), ev, fu, 60, 126) for p in idx]
    return key, np.array([r["owner_usd"] for r in R]), np.array([r["first_pay_day"] is not None for r in R])


if __name__ == "__main__":
    m, T, A = setup(); days, nd = m.days, len(m.days); months, _ = month_edges(days); out = {}
    clean = [r for r in sorted(T.rule.unique()) if not r.startswith("mined/") and r not in ("s-vix/V5", "s-momentum/M5")]
    jobs, streams = [], {}
    for name, rs in (("CLEAN", clean), ("NM", NM)):
        X = T[T.rule.isin(rs)].reset_index(drop=True); R = mats(X, X.usd.to_numpy(), rs, nd); P, S = pick(R, months, 8, 10**6, 40, 1.05, .30, False)
        W, Z = weights(P, months, nd, len(rs)), score_matrix(S, months, nd)
        x2 = X.copy(); x2["pts"] -= 2 * TICK; x2["usd"] = (x2.pts * m.pv - COMM) * x2.q; R2 = mats(x2, x2.usd.to_numpy(), rs, nd); P2, S2 = pick(R2, months, 8, 10**6, 40, 1.05, .30, False)
        B, d2, _ = account(x2, m, weights(P2, months, nd, len(rs)), rs, score_matrix(S2, months, nd)); out[f"{name}: 2 ticks a fill"] = table(days, d2, days[B.di], B.usd.to_numpy())
        # the book on its own account, never against ATLAS (the hedging ban covers all his accounts)
        B, _, _ = account(T, m, W, rs, Z, atlas=A); K = B[B.isA == 0]; d = np.zeros(nd); lo = np.zeros(nd)
        for di, g in K.groupby("di"):
            a, z = m.d0[di], m.d1[di]; eq = np.zeros(z - a + 1)
            for i, j, sd, e, u, q, rk in zip(g.ib, g.jx, g.side, g.entry, g.usd, g.q, g.risk):
                j = min(j, z)
                if j > i:
                    eq[i - a:j - a] += np.maximum((m.L[i:j] - e) if sd > 0 else (e - m.H[i:j]), -(rk + .5)) * m.pv * q - COMM * q
                eq[j - a:] += u
            d[di], lo[di] = g.usd.sum(), min(0, eq.min())
        t = np.zeros(nd, bool); t[K.di.unique()] = True; streams[name] = (d, lo, t)
        x = d[days >= "2023-01-01"]; sh = x.mean() / x.std() * 252**.5; out[f"{name} years to t=2"] = round((2 / sh) ** 2, 1) if sh > 0 else None
    B, d, lo = account(T, m, np.zeros((nd, len(NM))), NM, np.zeros((nd, len(NM))), atlas=A); t = np.zeros(nd, bool); t[B.di.unique()] = True; streams["ATLAS"] = (d, lo, t)
    x = d[days >= "2023-01-01"]; out["ATLAS years to t=2"] = round((2 / (x.mean() / x.std() * 252**.5)) ** 2, 1)
    out["by_year"] = {k: {str(y): round(float(v)) for y, v in pd.Series(s[0], days)["2023":].groupby(lambda q: q.year).sum().items()} for k, s in streams.items()}
    for pn, a, z in (("2023-25", "2023-01-01", "2025-12-31"), ("2026", "2026-01-01", "2026-12-31")):
        q = np.flatnonzero((days >= a) & (days <= z)); I = boot(len(q), 5000)
        jobs += [((pn, acc, n), acc, s[0][q], s[1][q], s[2][q], I) for acc in ("B25", "F25") for n, s in streams.items()]
    with Pool(4) as p:
        L = {k: (u, f) for k, u, f in p.imap_unordered(life, jobs)}
    two = {}
    for pn in ("2023-25", "2026"):
        for acc in ("B25", "F25"):
            u, f = L[(pn, acc, "ATLAS")]; cell = {"one ATLAS": [round(100 * f.mean(), 1), round(u.mean())], "ATLAS on two accounts": [round(100 * f.mean(), 1), round(2 * u.mean())]}
            for n in ("CLEAN", "NM"):
                v, g = L[(pn, acc, n)]; cell[f"ATLAS + {n} book on the 2nd account"] = [round(100 * (f | g).mean(), 1), round((u + v).mean())]
            two[f"{pn} {acc}"] = cell
    out["two_accounts [% any first payout, owner $ in ~9 months]"] = two
    json.dump(out, open(os.path.join(HERE, "follow.json"), "w"), indent=1, default=float); print(json.dumps(out, indent=0)[:6000])
