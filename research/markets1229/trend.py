"""Rule A of PREREG.md: 1/3/12-month trend (Hurst, Ooi, Pedersen) and Turtle channels on many markets, all in $ per micro contract from
price CHANGES (right for back-adjusted files; no percent return is ever taken). panel() -> run() -> judge() / money()."""
import numpy as np
import pandas as pd
from specs import BY

TARGET, COM, MM, LOOK = .10, 60, 36, (21, 63, 252)


class Panel:
    """data: {key: frame with index date, open, close}. close_fill = no open in the data: trades fill at the next close."""

    def __init__(self, data, close_fill=False, pv=None):
        self.keys = [k for k in BY if k in data]
        idx = sorted(set().union(*[set(data[k].index) for k in self.keys]))
        self.d = pd.DatetimeIndex(idx)
        self.T, self.J = len(idx), len(self.keys)
        self.pv = np.array([(pv or {}).get(k, BY[k].pv) for k in self.keys])
        self.rt = np.array([BY[k].rt for k in self.keys])
        self.rolls = np.array([BY[k].rolls for k in self.keys])
        self.margin = np.array([BY[k].margin for k in self.keys])
        S = (self.T, self.J)
        self.here = np.zeros(S, bool); self.over = np.zeros(S); self.intra = np.zeros(S); self.vol = np.full(S, np.nan)
        self.tsm = np.full(S, np.nan); self.tur = np.full(S, np.nan); self.cum = np.zeros(S)
        mon = np.asarray(self.d.year * 12 + self.d.month)
        self.mend = np.flatnonzero(np.r_[mon[1:] != mon[:-1], False])     # last row of each FINISHED month
        self.mon = mon
        for j, k in enumerate(self.keys):
            f = data[k]; at = self.d.get_indexer(f.index); c = f["close"].to_numpy(float); o = c if close_fill else f["open"].to_numpy(float)
            self.here[at, j] = True
            dc = np.r_[0., np.diff(c)]
            self.over[at, j] = np.r_[0., o[1:] - c[:-1]]; self.intra[at, j] = np.r_[0., c[1:] - o[1:]]
            x = pd.Series(dc[1:]); v = np.r_[np.nan, np.sqrt(x.ewm(com=COM, min_periods=60).var(bias=True).to_numpy() * 261)]
            s = np.full(len(c), np.nan); n = LOOK[-1]
            if len(c) > n:
                s[n:] = np.mean([np.sign(c[n:] - c[n - L:len(c) - L]) for L in LOOK], axis=0)
            t = (_turtle(c, 20, 10) + _turtle(c, 55, 20)) / 2
            for a, b in ((self.vol, v), (self.tsm, s), (self.tur, t)):
                y = np.full(self.T, np.nan); y[at] = b; a[:, j] = pd.Series(y).ffill().to_numpy()
        self.over *= self.pv; self.intra *= self.pv; self.vol *= self.pv
        self.vol[self.vol <= 0] = np.nan
        self.cum = np.cumsum(self.over + self.intra, axis=0)
        # monthly results in units of the expected swing at the month's start (rows = month ends)
        e = self.mend; Z = np.full((len(e), self.J), np.nan)
        Z[1:] = (self.cum[e[1:]] - self.cum[e[:-1]]) / self.vol[e[:-1]]
        self.Z = Z
        self.cov, self.ok = [], np.zeros((len(e), self.J), bool)
        for m in range(len(e)):
            C = np.zeros((self.J, self.J))
            if m >= MM:
                w = Z[m - MM + 1:m + 1]; g = np.isfinite(w).all(axis=0) & np.isfinite(self.tsm[e[m]]) & np.isfinite(self.vol[e[m]])
                # a market whose file ended is out: no bar in the last 15 sessions
                g &= self.here[max(0, e[m] - 14):e[m] + 1].any(axis=0)
                self.ok[m] = g
                if g.any():
                    C[np.ix_(g, g)] = np.atleast_2d(np.cov(w[:, g], rowvar=False)) * 12
            self.cov.append(C)
        self.cov = np.array(self.cov)
        self.start = int(np.argmax(self.ok.any(axis=1))) if self.ok.any() else None


def _turtle(c, n, x):
    s = pd.Series(c); hi, lo = s.rolling(n).max().shift(1).to_numpy(), s.rolling(n).min().shift(1).to_numpy()
    xh, xl = s.rolling(x).max().shift(1).to_numpy(), s.rolling(x).min().shift(1).to_numpy()
    out = np.zeros(len(c)); p = 0
    for i in range(len(c)):
        if p == 1 and c[i] < xl[i] or p == -1 and c[i] > xh[i]: p = 0
        if c[i] > hi[i]: p = 1
        elif c[i] < lo[i]: p = -1
        out[i] = p
    return out


def _scale(P, s_m, avg=False):
    v = np.einsum("mi,mij,mj->m", s_m, P.cov, s_m)
    if avg:                                        # A2: today's covariance with its own last 36 months of signals
        v = np.array([np.mean([s_m[i] @ P.cov[m] @ s_m[i] for i in range(max(0, m - MM + 1), m + 1)]) for m in range(len(v))])
    return np.where(v > 1e-9, TARGET / np.sqrt(np.maximum(v, 1e-9)), 0.)


def targets(P, rule="A1"):
    """Exact contracts per $1 of money, one row a day (what is wanted after that day's close)."""
    e = P.mend; Q = np.zeros((P.T, P.J))
    if rule == "A1":
        s = np.where(P.ok, np.nan_to_num(P.tsm[e]), 0.); k = _scale(P, s)
        for m, a in enumerate(e):
            Q[a:(e[m + 1] if m + 1 < len(e) else P.T)] = k[m] * s[m] / np.where(P.ok[m], P.vol[a], np.inf)
        return Q
    sd = np.nan_to_num(P.tur); s = np.where(P.ok, sd[e], 0.); k = _scale(P, s, True)
    for m, a in enumerate(e):
        z = e[m + 1] if m + 1 < len(e) else P.T; vol = P.vol[a].copy()
        for t in range(a, z):
            if t > a:
                ch = sd[t] != sd[t - 1]; vol[ch] = P.vol[t][ch]
            Q[t] = np.where(P.ok[m], k[m] * sd[t] / np.where(np.isfinite(vol), vol, np.inf), 0.)
    return Q


def book(P, Q, cost=1.):
    """Daily $ per market for wanted positions Q (rows = after the close): filled at the next session the market is open, costs and rolls paid."""
    pos = np.zeros((P.T, P.J)); cur = np.zeros(P.J); pnl = np.zeros((P.T, P.J)); trades = np.zeros(P.J)
    for t in range(1, P.T):
        new = np.where(P.here[t], Q[t - 1], cur); dq = np.abs(new - cur); trades += dq
        pnl[t] = cur * P.over[t] + new * P.intra[t] - cost * P.rt * (dq / 2 + np.abs(new) * P.rolls / 252 * P.here[t])
        cur = new; pos[t] = cur
    return pnl, pos, trades


def whole(P, Q, money, swing=TARGET):
    """Whole micros for an account: ordinary rounding, first-day margins at most half the money (largest margin cut first)."""
    N = np.sign(Q) * np.floor(np.abs(Q) * money * swing / TARGET + .5)
    need = (np.abs(N) * P.margin).sum(axis=1)
    for t in np.flatnonzero(need > money / 2):
        n = N[t]
        while (np.abs(n) * P.margin).sum() > money / 2:
            j = np.argmax(np.where(n != 0, P.margin, 0)); n[j] -= np.sign(n[j])
    return N


def monthly(P, x):
    return pd.Series(x, index=P.d).groupby(P.d.year * 100 + P.d.month).sum()


def drop(x):
    e = np.r_[0., np.cumsum(x)]; return float((e - np.maximum.accumulate(e)).min())


def under(x):
    e = np.r_[0., np.cumsum(x)]; hi = np.maximum.accumulate(e); b = r = 0
    for u in e < hi - 1e-12: r = r + 1 if u else 0; b = max(b, r)
    return b


def st(m):
    m = np.asarray(m, float)
    if len(m) < 6 or m.std() == 0: return dict(months=len(m), year=0., swing=0., sharpe=0., t=0.)
    sd = m.std(ddof=1)
    return dict(months=len(m), year=round(float(100 * 12 * m.mean()), 2), swing=round(float(100 * sd * 12 ** .5), 2), sharpe=round(float(m.mean() / sd * 12 ** .5), 2),
                t=round(float(m.mean() / sd * len(m) ** .5), 2))


def twins(P, n=500, seed=7):
    """A1's signals of all markets rotated together in time (12+ months): is the timing worth anything? before costs."""
    e = P.mend; a = P.start; s = np.where(P.ok, np.nan_to_num(P.tsm[e]), 0.)[a:-1]; Z = np.nan_to_num(P.Z[a + 1:]); C = P.cov[a:-1]; ok = P.ok[a:-1]
    first = [int(np.argmax(ok[:, j])) if ok[:, j].any() else None for j in range(P.J)]; T = len(s)

    def mean(x):
        v = np.einsum("mi,mij,mj->m", x, C, x); k = np.where(v > 1e-9, TARGET / np.sqrt(np.maximum(v, 1e-9)), 0.)
        return float((k * (x * Z).sum(axis=1)).mean())
    real = mean(s); rng = np.random.default_rng(seed); hit = 0; tot = []
    if T < 48: return dict(p=1., real=round(1200 * real, 2), twins=0.)
    for _ in range(n):
        L = int(rng.integers(12, T - 11)); x = np.zeros_like(s)
        for j, f in enumerate(first):
            if f is not None: x[f:, j] = np.roll(s[f:, j], L)
        v = mean(np.where(ok, x, 0.)); tot.append(v); hit += v >= real
    return dict(p=round((hit + 1) / (n + 1), 4), real=round(1200 * real, 2), twins=round(1200 * float(np.mean(tot)), 2))


def judge(P, rule="A1", n_twins=500):
    """The exact book as % of money, by decade / year / market, and the PREREG verdict (A1)."""
    if P.start is None: return dict(verdict="NOT ENOUGH DATA", why=["no market has the 3 years and 3 months the rule needs before its first trade"], years=0., n_markets=0, stats={}, decades={}, by_year={}, by_market={})
    Q = targets(P, rule); pnl, pos, tr = book(P, Q); a = P.mend[P.start] + 1; d = P.d[a:]
    tot = pnl.sum(axis=1)[a:]; m = monthly(P, pnl.sum(axis=1)); m = m[m.index >= d[0].year * 100 + d[0].month]
    yrs = len(m) / 12; ym = m.index.to_numpy(); act = P.ok.sum(axis=1)
    g = lambda lo, hi: m[(ym // 100 >= lo) & (ym // 100 <= hi)]
    dec = {}
    for y in range(ym[0] // 1000 * 10, ym[-1] // 100 + 1, 10):
        x = g(y, y + 9); r = [i for i, e in enumerate(P.mend) if y <= P.d[e].year <= y + 9 and i >= P.start]
        if len(x) >= 6 and r: dec[f"{y}s"] = {**st(x), "markets": round(float(act[r].mean()), 1)}
    m3 = monthly(P, book(P, Q, 3.)[0].sum(axis=1)); m3 = m3[m3.index.isin(m.index)]
    out = dict(rule=rule, first=str(d[0].date()), last=str(d[-1].date()), years=round(yrs, 1), n_markets=int(P.ok.any(axis=0).sum()), stats=st(m), last_10_years=st(m.iloc[-120:]), stats_3x_costs=st(m3),
               worst_drop_pct=round(100 * drop(tot), 1), months_under_water=under(m.to_numpy()), decades=dec,
               by_year={int(y): round(100 * float(x.sum()), 1) for y, x in m.groupby(ym // 100)},
               by_market={k: round(100 * float(pnl[a:, j].sum()) / max(1e-9, P.ok[:, j].sum() / 12), 2) for j, k in enumerate(P.keys) if P.ok[:, j].any()})
    if rule != "A1": return out
    out["twins"] = twins(P, n_twins); h = len(m) // 2; bm = list(out["by_market"].values()); why = []
    if out["n_markets"] < 8 or yrs < 10: why.append(f"has {out['n_markets']} markets and {yrs:.1f} tested years (needs 8 and 10)"); out["verdict"] = "NOT ENOUGH DATA"
    if out["stats"]["t"] < 2: why.append(f"could be luck (t {out['stats']['t']}, needs 2.0)")
    if m.iloc[:h].sum() <= 0: why.append("the first half of history loses")
    if m.iloc[h:].sum() <= 0: why.append("the second half of history loses")
    if m.iloc[-120:].sum() <= 0: why.append("the last 10 years lose")
    if sum(v > 0 for v in bm) * 2 < len(bm): why.append("fewer than half the markets make money")
    if out["twins"]["p"] >= .05: why.append(f"shuffled timing does as well {100 * out['twins']['p']:.0f} times in 100")
    if m.sum() <= 0: why.insert(0, "loses money after costs")
    out.setdefault("verdict", "FAIL" if m.sum() <= 0 else "WEAK" if why else "PASS"); out["why"] = why
    return out


def money(P, levels=(2000, 5000, 10000, 25000), more=(50000, 75000, 100000, 150000, 250000, 500000), years=5):
    """Whole micros over the last `years`: what each account size would really hold and feel. Never a promise."""
    Q = targets(P); a = max(P.mend[P.start] + 1, int(P.d.searchsorted(P.d[-1] - pd.DateOffset(years=years)))); exact = book(P, Q)[0].sum(axis=1)
    all_ = P.mend[P.start] + 1; full = drop(exact[all_:]); ex = monthly(P, exact)[lambda s: s.index >= P.d[a].year * 100 + P.d[a].month]; rows = []; honest = None
    last = Q[-1]
    for sw in (TARGET, 2 * TARGET):
        for M_ in (*levels, *more):
            N = whole(P, Q, M_, sw); pnl, pos, tr = book(P, N); x = pnl.sum(axis=1)[a:]; m = monthly(P, pnl.sum(axis=1)).reindex(ex.index)
            c = float(np.corrcoef(m, ex)[0, 1]) if m.std() > 0 else 0.; held = float((pos[a:] != 0).sum(axis=1).mean())
            r = dict(money=M_, swing=sw, corr=round(c, 2), markets_held=round(held, 1), today={P.keys[j]: int(N[-1, j]) for j in range(P.J) if N[-1, j]},
                     margin_today=round(float((np.abs(N[-1]) * P.margin).sum())), worst_drop=round(drop(x)), worst_drop_rule_all_history=round(full * M_ * sw / TARGET),
                     middle_month=round(float(m.median())), worst_month=round(float(m.min())), best_month=round(float(m.max())), losing_months=round(100 * float((m < 0).mean())),
                     total=round(float(x.sum())), under_water_months=under(m.to_numpy()))
            rows.append(r)
            if sw == TARGET and honest is None and c >= .90 and held >= 8: honest = M_
    one = {P.keys[j]: dict(contract_swing_year=round(float(P.vol[-1, j])), wanted_per_100k=round(float(last[j]) * 1e5, 2)) for j in range(P.J) if P.ok[-1, j]}
    return dict(rows=rows, honest=honest, per_market=one, years=years)
