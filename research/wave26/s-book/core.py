"""s-book engine: day-flat trades, rebuilds for the nulls, the monthly walk-forward pick, the one-account book."""
import json, os, sys
import numpy as np, pandas as pd
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools", "quant")]
import harness as H  # noqa: E402

TICK, COMM, RISK, CAP = 0.25, 1.90, 250.0, 20
PER = [("2023-25", "2023-01-01", "2025-12-31"), ("2026 H1", "2026-01-01", "2026-06-30"), ("2026 Jul 1-Oct 16", "2026-07-01", "2026-10-16"),
       ("2026 Oct 17-Dec", "2026-10-17", "2026-12-31")]
CUT = 955 + 360                          # 15:55 ET in minutes since 18:00


class Mkt:
    def __init__(s, sym):
        b = H.load_bars(sym, "5m"); b = b[b["day"] >= pd.Timestamp("2021-10-18")]
        s.sym, s.pv = sym, H.pv_of(sym)
        s.T, s.O, s.H, s.L, s.C = (b[c].to_numpy(t) for c, t in (("t", np.int64), ("open", float), ("high", float), ("low", float), ("close", float)))
        s.cm = ((b["mod"].to_numpy(np.int64) + 360) % 1440)
        days = pd.DatetimeIndex(sorted(b["day"].unique())); s.days = days
        s.di = days.searchsorted(b["day"].to_numpy())
        s.seg = b["seg"].to_numpy(np.int64)
        n = len(days)
        s.d0 = np.searchsorted(s.di, np.arange(n)); s.d1 = np.searchsorted(s.di, np.arange(n), side="right")
        r = b[b.rth].groupby("day").agg(h=("high", "max"), l=("low", "min"), c=("close", "last"))
        tr = np.maximum(r.h, r.c.shift()) - np.minimum(r.l, r.c.shift())
        s.atr = tr.rolling(14, min_periods=5).mean().shift(1).reindex(days).bfill().to_numpy()


@njit(cache=True)
def cutbar(i, d1, cm):
    """first bar at/after 15:55 of the entry's day (its open is the exit), or -1 when the day ends sooner"""
    for k in range(i, d1):
        if cm[k] >= CUT:
            return k
    return -1


@njit(cache=True)
def rebuild(O, Hh, L, C, cm, d0, d1, di, side, risk, tgt, clk, ent, ref0):
    """same clock, side, distances: enter at the first bar at/after minute `ent` of day di; stop first; out at minute clk. returns pts net of ticks, or nan"""
    n = len(di); out = np.full(n, np.nan)
    for k in range(n):
        d = di[k]
        if d < 0 or d >= len(d0):
            continue
        a, z = d0[d], d1[d]
        i = a + np.searchsorted(cm[a:z], ent[k])
        if i >= z or cm[i] > ent[k] + 10 or cm[i] >= CUT:
            continue
        s = side[k]; intra = not np.isnan(ref0[k]); ref = ref0[k] if intra else O[i]; fill = ref + s * TICK; sp = ref - s * risk[k]; tp = ref + s * tgt[k]
        px = np.nan
        for j in range(i, z):
            if j > i and cm[j] >= clk[k]:
                px = O[j]; break
            if intra and j == i:                           # filled inside this bar: only the stop is checked (pessimistic, both sides)
                if (s > 0 and L[j] <= sp) or (s < 0 and Hh[j] >= sp):
                    px = sp; break
                continue
            if s > 0:
                if L[j] <= sp:
                    px = min(sp, O[j]) if j > i else sp; break
                if Hh[j] >= tp:
                    px = max(tp, O[j]) if j > i else tp; break
            else:
                if Hh[j] >= sp:
                    px = max(sp, O[j]) if j > i else sp; break
                if L[j] <= tp:
                    px = min(tp, O[j]) if j > i else tp; break
        if np.isnan(px):
            px = C[z - 1]
        out[k] = (px - s * TICK - fill) * s
    return out


def dayflat(T, m):
    """the lane's trades, cut at 15:55 of the entry day. Adds di, ib, jx, pts, q, usd (exact risk), ent, clk, tgt_pts"""
    T = T[T.entry_t >= m.T[0]].copy()
    ib = np.searchsorted(m.T, T.entry_t.to_numpy()); ok = ib < len(m.T) - 1
    T, ib = T[ok].copy(), ib[ok]
    T["ib"], T["di"] = ib, m.di[ib]
    T = T[m.cm[ib] < CUT].copy(); ib = T.ib.to_numpy(); di = T.di.to_numpy()
    jx = np.minimum(np.searchsorted(m.T, T.exit_t.to_numpy()), len(m.T) - 1)
    ex = T.exit.to_numpy(float).copy(); s = T.side.to_numpy(); why = T.reason.to_numpy(object).copy()
    for k in range(len(T)):
        z = m.d1[di[k]]; c = cutbar(ib[k], z, m.cm)
        if c >= 0 and jx[k] >= c and not (jx[k] == c and T.exit_t.iat[k] <= m.T[c]):
            jx[k], ex[k], why[k] = c, m.O[c] - s[k] * TICK, "CUT"
        elif c < 0 and jx[k] >= z:
            jx[k] = z
            if T.exit_t.iat[k] > m.T[z - 1] + 300:
                ex[k], why[k] = m.C[z - 1] - s[k] * TICK, "CUT"
    T["jx"], T["why"] = jx, why
    T["pts"] = (ex - T.entry.to_numpy()) * s
    rk = T.risk_pts.to_numpy(float); T["risk"] = np.where(np.isfinite(rk), rk, m.atr[di])
    T["q"] = np.minimum(RISK / (T.risk * m.pv), CAP)
    T["usd"] = (T.pts * m.pv - COMM) * T.q
    T["ent"] = m.cm[ib]
    ref = T.entry.to_numpy() - s * TICK                                                         # stop / limit entries fill inside the bar
    T["ref0"] = np.where(np.abs(ref - m.O[ib]) < 0.01, np.nan, ref)
    T["tgt_pts"] = np.where(T.target.notna(), (T.target - T.entry).abs(), 1e9)
    clk = np.minimum(np.where(jx < m.d1[di], m.cm[np.minimum(jx, len(m.cm) - 1)], CUT), CUT)
    hard = T.reason.isin(["STOP", "TARGET", "TP", "SL"]).to_numpy()
    med = pd.Series(np.where(hard, np.nan, clk), index=T.index).groupby(T.rule).transform("median").fillna(CUT).to_numpy()
    T["clk"] = np.maximum(np.where(hard, np.maximum(med, clk + 5), clk), T.ent + 5)
    return T.reset_index(drop=True)


def reb(T, m, side=None, off=0):
    s = T.side.to_numpy(np.int64) if side is None else side
    p = rebuild(m.O, m.H, m.L, m.C, m.cm, m.d0, m.d1, T.di.to_numpy(np.int64) + off, s, T.risk.to_numpy(), T.tgt_pts.to_numpy(), T.clk.to_numpy(np.int64),
                T.ent.to_numpy(np.int64), T.ref0.to_numpy() if off == 0 else np.full(len(T), np.nan))
    return (p * m.pv - COMM) * T.q.to_numpy()


def mats(T, usd, rules, nd):
    r = pd.Categorical(T.rule, categories=rules).codes.astype(np.int64); ok = (r >= 0) & np.isfinite(usd)
    k = T.di.to_numpy()[ok] * len(rules) + r[ok]; u = usd[ok]; sz = nd * len(rules)
    f = lambda w: np.bincount(k, weights=w, minlength=sz).reshape(nd, len(rules))
    return np.stack([f(np.maximum(u, 0)), f(np.maximum(-u, 0)), f(np.ones(len(u)))])       # wins, losses, count


@njit(cache=True)
def pick(M, months, K, look, minn, minpf, cap, order_only):
    """M[3, days, rules]; months = first day index of each scored month (+ end). returns picks[months, K] (-1 empty), tstat[months, rules]"""
    nd, R = M.shape[1], M.shape[2]; nm = len(months) - 1
    P = np.full((nm, K), -1, np.int64); S = np.full((nm, R), np.nan)
    D = M[0] - M[1]
    for a in range(nm):
        e = months[a]; b = max(0, e - look)
        n = e - b; mu = np.zeros(R); sd = np.zeros(R); okr = np.zeros(R, np.bool_)
        for r in range(R):
            g = l = c = q = 0.0
            for d in range(b, e):
                g += M[0, d, r]; l += M[1, d, r]; c += M[2, d, r]; q += D[d, r] ** 2
            mu[r] = (g - l) / n; v = q / n - mu[r] ** 2
            if c < minn or v <= 0:
                continue
            sd[r] = np.sqrt(v); S[a, r] = mu[r] / sd[r] * np.sqrt(n)
            okr[r] = order_only or (g > l and g >= minpf * l)
        o = np.argsort(-np.where(np.isnan(S[a]), -1e9, S[a])); got = 0
        for r in o:
            if got == K:
                break
            if not okr[r]:
                continue
            good = True
            for h in range(got):
                x = 0.0; w = P[a, h]
                for d in range(b, e):
                    x += D[d, r] * D[d, w]
                if (x / n - mu[r] * mu[w]) / (sd[r] * sd[w]) >= cap:
                    good = False; break
            if good:
                P[a, got] = r; got += 1
    return P, S


def month_edges(days, first="2023-01-01"):
    d = pd.DatetimeIndex(days); m = d[d >= first].to_period("M").unique()
    return np.array([d.searchsorted(x.start_time) for x in m] + [len(d)], np.int64), [str(x) for x in m]


def weights(P, months, nd, R):
    W = np.zeros((nd, R))
    for a in range(len(P)):
        for r in P[a]:
            if r >= 0:
                W[months[a]:months[a + 1], r] = 1.0
    return W


def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return float(g / l) if l > 0 else float("nan")


def dd(x):
    e = np.cumsum(x); return float((np.maximum.accumulate(np.r_[0.0, e])[1:] - e).max()) if len(x) else 0.0


def table(days, daily, trades_day=None, trades_usd=None):
    out = []
    for n, a, z in PER + [("2026", "2026-01-01", "2026-12-31"), ("ALL", "2023-01-01", "2026-12-31")]:
        m = (days >= a) & (days <= z); x = daily[m]; mo = max(((min(days[-1], pd.Timestamp(z)) - pd.Timestamp(a)).days + 1) / 30.44, .1)
        r = {"period": n, "net": round(x.sum()), "month": round(x.sum() / mo), "dd": round(dd(x))}
        if trades_usd is not None:
            q = (trades_day >= a) & (trades_day <= z); u = trades_usd[q]
            r.update(trades=int(q.sum()), wk=round(q.sum() / mo / 4.348, 1), pf=round(pf(u), 2), win=round(100 * (u > 0).mean()) if len(u) else None)
        out.append(r)
    return out


def account(T, m, W, rules, score, risk=RISK, cap=CAP, maxopen=2, atlas=None, atlas_risk=None):
    """one MFFU account: whole micros, no opposite positions, maxopen book trades, day-flat. T must hold rule, di, ib, jx, side, risk, pts, entry, why.
    W[days, rules] = risk weight (0 = off). atlas = same-shape frame that always trades. Returns (trades taken, daily $, daily worst equity)"""
    code = pd.Categorical(T.rule, categories=rules).codes; w = np.where(code >= 0, W[T.di, code], 0.0)
    B = T[w > 0].copy(); B["w"] = w[w > 0]; B["sc"] = score[B.di, code[w > 0]]; B["isA"] = 0
    if atlas is not None:
        A = atlas.copy(); A["w"], A["sc"], A["isA"] = (atlas_risk or risk) / risk, 1e9, 1; B = pd.concat([B, A], ignore_index=True)
    B = B.sort_values(["ib", "sc"], ascending=[True, False]).reset_index(drop=True)
    q = np.minimum(np.floor(risk * B.w / (B.risk * m.pv) + 1e-9), cap).to_numpy()
    ib, jx, s, isA = (B[c].to_numpy() for c in ("ib", "jx", "side", "isA")); jx = jx.copy(); pts = B.pts.to_numpy().copy(); en = B.entry.to_numpy()
    openp, take = [], np.zeros(len(B), bool)
    for k in range(len(B)):
        if q[k] < 1:
            continue
        openp = [o for o in openp if jx[o] > ib[k]]
        opp = [o for o in openp if s[o] != s[k]]
        if isA[k]:
            if any(isA[o] for o in opp):
                continue
            for o in opp:                                  # close the book trade at ATLAS's entry
                jx[o] = ib[k]; pts[o] = (m.O[ib[k]] - s[o] * TICK - en[o]) * s[o]; openp.remove(o)
        elif opp or sum(1 - isA[o] for o in openp) >= maxopen:
            continue
        if sum(q[o] for o in openp) + q[k] > cap:
            continue
        take[k] = True; openp.append(k)
    B["q"], B["jx"], B["pts"] = q, jx, pts; B["usd"] = (B.pts * m.pv - COMM) * B.q
    B = B[take].reset_index(drop=True); nd = len(m.days)
    dly, low = np.zeros(nd), np.zeros(nd)
    for d, g in B.groupby("di"):
        a, z = m.d0[d], m.d1[d]; eq = np.zeros(z - a + 1)
        for i, j, sd, e, u, qq, rk in zip(g.ib, g.jx, g.side, g.entry, g.usd, g.q, g.risk):
            j = min(j, z)
            if j > i:
                worst = (m.L[i:j] - e) if sd > 0 else (e - m.H[i:j])
                eq[i - a:j - a] += np.maximum(worst, -(rk + 2 * TICK) if rk else -1e9) * m.pv * qq - COMM * qq
            eq[j - a:] += u
        dly[d], low[d] = g.usd.sum(), min(0.0, eq.min())
    return B, dly, low


def load_atlas(m):
    A = json.load(open(os.path.join(ROOT, "research/anatomy/trades_atlas.json"))); ix = {c: i for i, c in enumerate(A["cols"])}
    R = [(r[ix["entry_t"]], r[ix["exit_t"]], r[ix["dir"]], r[ix["r"]], r[ix["risk_pts"]], r[ix["day"]]) for r in A["rows"]]
    last = max(r[5] for r in R)
    X = json.load(open(os.path.join(ROOT, "research/foundry/s-book/atlas_refresh/atlas.json")))["trades"]
    R += [(x["entry_t"], x["exit_t"], x["dir"], x["r"], abs(x["entry"] - x["stop"]), x["day"]) for x in X if x["day"] > last]
    T = pd.DataFrame(R, columns=["entry_t", "exit_t", "side", "r", "risk", "dd"]); T["rule"] = "ATLAS"
    T["ib"] = np.searchsorted(m.T, T.entry_t); T["jx"] = np.maximum(np.searchsorted(m.T, T.exit_t), T.ib); T["di"] = m.di[T.ib]
    T["jx"] = np.minimum(T.jx, m.d1[T.di]); T["entry"] = m.O[T.ib] + T.side * TICK; T["why"] = "A"
    T["pts"] = (T.r * T.risk * m.pv + COMM) / m.pv                                           # stored r is net of costs
    return T
