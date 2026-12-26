"""s-search engine: bars -> 31 signed states + 12 regimes -> 287,928 rules -> daily $ at equal $250 risk. Rules of the test:
research/wave26/s-search/PREREG.md. Paper research only; reads data/*.csv, never trades. Everything is a days x 276 grid of
5-minute slots (slot 0 = 18:00 ET); a state at slot s only uses bars that closed by the end of slot s, the entry is the open of slot s+1."""
from __future__ import annotations
import os, sys
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

NS, FLAT = 276, 263                       # slots a day; first slot not allowed to be held (15:55)
S0930, S1000, S1600 = 186, 192, 264
RISK = 250.0
SPEC = {"NQ": dict(pv=2.0, floor=4.0), "ES": dict(pv=5.0, floor=1.0)}
TICK, COMM = 0.25, 1.90
SEARCH = ("2021-11-15", "2025-03-31")
UNSEEN = [("2025 Apr-Dec", "2025-04-14", "2025-12-31"), ("2026 Jan-Jun", "2026-01-01", "2026-06-30"), ("2026 Jul-Dec", "2026-07-01", "2026-12-23")]
WINDOWS = [("18:00-02:00", 1, 96), ("02:00-08:00", 96, 168), ("09:30-11:30", 186, 210), ("11:30-13:30", 210, 234),
           ("13:30-15:30", 234, 258), ("09:30-15:30", 186, 258)]
EXITS = [("hour extreme", "1R"), ("hour extreme", "2R"), ("hour extreme", "hold to 15:55"), ("2 ATR", "2R"), ("2 ATR", "1 hour"), ("2 ATR", "hold to 15:55")]
MODES = [("follow", "both"), ("follow", "long"), ("follow", "short"), ("fade", "both"), ("fade", "long"), ("fade", "short")]
SIGNED = ["close vs EMA20", "close vs EMA200", "EMA20 vs EMA50", "close vs day VWAP", "vs 18:00 open", "vs 09:30 open", "vs prior 16:00 close",
          "beyond prior day high/low", "beyond overnight high/low", "beyond 09:30-10:00 range", "20-bar breakout", "78-bar breakout", "body > 1 ATR",
          "three closes in a row", "RSI14 70/30", "12 bars moved > 2 ATR", "beyond Bollinger 2sd", "beyond VWAP 2sd", "close in top/bottom 20% of bar",
          "> half a daily ATR from 18:00 open", "sweep of prior day extreme", "sweep of 20-bar extreme", "sweep of overnight extreme", "engulfing bar",
          "3-bar gap", "volume > 3x median bar", "prior day direction", "18:00 gap", "prior close vs 20-day average", "prior day closed at its extreme", "prior 5-day return"]
REGIMES = ["VIX above its 60-day median", "VIX below its 60-day median", "GEX above its 60-day median", "GEX below its 60-day median", "ATR above norm", "ATR below norm",
           "day volume above norm", "day volume below norm", "prior day range wide", "prior day range narrow", "Mon-Tue", "Thu-Fri"]
CONDS = ([(i, None, 0) for i in range(31)] + [(i, j, 1) for i in range(31) for j in range(i + 1, 31)]
         + [(i, j, -1) for i in range(31) for j in range(i + 1, 31)] + [(i, r, 2) for i in range(31) for r in range(12)])
NRULES = len(CONDS) * len(MODES) * len(WINDOWS) * len(EXITS)


def rule_name(k):
    c, w, x, m = unrank(k)
    i, j, kind = CONDS[c]
    cond = SIGNED[i] + ("" if kind == 0 else f" AND {SIGNED[j]} (same side)" if kind == 1 else f" AND {SIGNED[j]} (opposite side)" if kind == -1 else f" AND {REGIMES[j]}")
    return f"{MODES[m][0]} [{cond}], {MODES[m][1]}, {WINDOWS[w][0]}, stop {EXITS[x][0]}, exit {EXITS[x][1]}"


def unrank(k):
    c, r = divmod(int(k), 6 * 6 * 6)
    w, r = divmod(r, 36)
    x, m = divmod(r, 6)
    return c, w, x, m


# ------------------------------------------------------------------------------------------------ grid + states
def _roll(a, n, f):
    return getattr(pd.Series(a).rolling(n, min_periods=n), f)().to_numpy()


def _lag_ctx(name, col, days, lag=1):
    """value of the last row dated strictly before each day (lag=2: one row earlier) minus its trailing 60-row median"""
    d = pd.read_csv(os.path.join(H.DATA, f"{name}_1d.csv"))
    v = d[col].astype(float)
    z = (v - v.rolling(60, min_periods=40).median()).to_numpy()
    p = np.searchsorted(pd.to_datetime(d["date"]).to_numpy().astype("datetime64[D]"), days, side="left") - lag
    return np.where(p >= 0, z[np.maximum(p, 0)], np.nan)


class Market:
    def __init__(self, sym="NQ", bars=None):
        self.sym, sp = sym, SPEC[sym]
        b = H.load_bars(sym, "5m") if bars is None else bars
        o, h, l, c, v = (b[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
        dn = b["day"].to_numpy().astype("datetime64[D]")
        mod = b["mod"].to_numpy(); slot = ((mod - 1080) % 1440) // 5
        self.days = days = np.unique(dn); D = len(days); di = np.searchsorted(days, dn)
        self.di, self.slot, self.bt = di, slot, b["t"].to_numpy()

        def G(x, fill=np.nan):
            g = np.full((D, NS), fill); g[di, slot] = x
            return g
        gO, gH, gL, gC, gV = map(G, (o, h, l, c, v))
        self.gO, self.gH, self.gL, self.gC = gO, gH, gL, gC
        seg = G(b["seg"].to_numpy(float))
        with np.errstate(all="ignore"):
            self.badday = np.nanmax(np.where(np.isnan(seg), -1, seg), 1) != np.nanmin(np.where(np.isnan(seg), 1e9, seg), 1)
        # ---- continuous-bar indicators
        cs = pd.Series(c)
        pc = np.r_[np.nan, c[:-1]]; po = np.r_[np.nan, o[:-1]]
        tr = np.fmax(h - l, np.fmax(np.abs(h - pc), np.abs(l - pc)))
        atr = _roll(tr, 14, "mean")
        ema = {n: cs.ewm(span=n, adjust=False, min_periods=n).mean().to_numpy() for n in (20, 50, 200)}
        up = pd.Series(np.fmax(c - pc, 0)).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().to_numpy()
        dw = pd.Series(np.fmax(pc - c, 0)).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().to_numpy()
        rsi = 100 * up / np.where(up + dw > 0, up + dw, np.nan)
        sma, sd = _roll(c, 20, "mean"), _roll(c, 20, "std")
        lag = lambda x, n=1: np.r_[np.full(n, np.nan), x[:-n]]
        h20, l20 = lag(_roll(h, 20, "max")), lag(_roll(l, 20, "min"))
        h78, l78 = lag(_roll(h, 78, "max")), lag(_roll(l, 78, "min"))
        vmed = lag(_roll(v, 20, "median"))
        rng = np.where(h > l, h - l, np.nan); loc = (c - l) / rng; body = c - o
        c12 = lag(c, 12)
        # ---- day values (known before 18:00 of the day, so shifted one day)
        R = slice(S0930, S1600)
        with np.errstate(all="ignore"):
            import warnings; warnings.simplefilter("ignore", RuntimeWarning)
            dh, dl = np.nanmax(gH, 1), np.nanmin(gL, 1)
            rh, rl = np.nanmax(gH[:, R], 1), np.nanmin(gL[:, R], 1)
            first = lambda a: np.where(np.isnan(a).all(1), np.nan, a[np.arange(D), np.argmax(~np.isnan(a), 1)])
            last = lambda a: first(a[:, ::-1])
            ro, rc = first(gO[:, R]), last(gC[:, R])
            onh, onl = np.nanmax(gH[:, :S0930], 1), np.nanmin(gL[:, :S0930], 1)
            orh, orl = np.nanmax(gH[:, S0930:S1000], 1), np.nanmin(gL[:, S0930:S1000], 1)
        f = lambda x: pd.Series(x).ffill().to_numpy()
        pdh, pdl, pcl, pop = (lag(f(x)) for x in (rh, rl, rc, ro))
        datr = lag(pd.Series(dh - dl).rolling(14, min_periods=10).mean().to_numpy())
        ma20 = lag(pd.Series(f(rc)).rolling(20, min_periods=20).mean().to_numpy())
        r5 = pcl - lag(f(rc), 6)
        prng = pdh - pdl; prmed = pd.Series(prng).rolling(20, min_periods=15).median().to_numpy()
        ibs = (pcl - pdl) / np.where(prng > 0, prng, np.nan)
        dopen = first(gO)
        X = lambda a: a[di]                                             # day value -> bar
        # ---- day VWAP
        tp = (h + l + c) / 3
        g = pd.Series(di)
        cv = pd.Series(v).groupby(g).cumsum().to_numpy(); cpv = pd.Series(tp * v).groupby(g).cumsum().to_numpy()
        cp2 = pd.Series(tp * tp * v).groupby(g).cumsum().to_numpy()
        cvs = np.where(cv > 0, cv, np.nan)
        vw = cpv / cvs; vsd = np.sqrt(np.fmax(cp2 / cvs - vw * vw, 0))
        rth, or_ = slot >= S0930, slot >= S1000
        rth_open = np.where(rth, X(gO[:, S0930]), np.nan)
        sg = lambda a: np.nan_to_num(np.sign(a)).astype(np.int8)
        bk = lambda u, d_: (u & ~d_).astype(np.int8) - (d_ & ~u).astype(np.int8)
        sweep = lambda hi, lo, ok=True: bk((l < lo) & (c > lo) & ok, (h > hi) & (c < hi) & ok)
        onH, onL = X(onh), X(onl)
        dret = c - X(dopen)
        S = [sg(c - ema[20]), sg(c - ema[200]), sg(ema[20] - ema[50]), sg(c - vw), sg(dret), sg(c - rth_open), sg(c - X(pcl)),
             bk(c > X(pdh), c < X(pdl)), bk((c > onH) & rth, (c < onL) & rth), bk((c > X(orh)) & or_, (c < X(orl)) & or_),
             bk(c > h20, c < l20), bk(c > h78, c < l78), bk(body > atr, body < -atr),
             bk((c > pc) & (pc > lag(c, 2)) & (lag(c, 2) > lag(c, 3)), (c < pc) & (pc < lag(c, 2)) & (lag(c, 2) < lag(c, 3))),
             bk(rsi > 70, rsi < 30), bk(c - c12 > 2 * atr, c - c12 < -2 * atr), bk(c > sma + 2 * sd, c < sma - 2 * sd),
             bk(c > vw + 2 * vsd, c < vw - 2 * vsd), bk(loc > .8, loc < .2), bk(dret > .5 * X(datr), dret < -.5 * X(datr)),
             sweep(X(pdh), X(pdl)), sweep(h20, l20), sweep(onH, onL, rth),
             bk((body > 0) & (pc < po) & (c > po) & (o <= pc), (body < 0) & (pc > po) & (c < po) & (o >= pc)),
             bk(l > lag(h, 2), h < lag(l, 2)), np.where(v > 3 * vmed, sg(body), 0).astype(np.int8),
             sg(X(pcl - pop)), bk(X(dopen - pcl) > .1 * X(datr), X(dopen - pcl) < -.1 * X(datr)), sg(X(pcl - ma20)),
             bk(X(ibs) > .8, X(ibs) < .2), sg(X(r5))]
        self.S = np.zeros((31, D, NS), np.int8)
        for i, s in enumerate(S):
            self.S[i][di, slot] = s
        # ---- regimes
        norm = lambda g_: pd.DataFrame(g_).shift(1).rolling(20, min_periods=12).mean().to_numpy()
        gA = G(atr); gCV = G(cv)
        wd = (days.astype(np.int64) + 3) % 7                               # Monday = 0
        vix = _lag_ctx("VIX", "close", days)
        g1, g2 = _lag_ctx("GEX", "gex", days), _lag_ctx("GEX", "gex", days, 2)
        sl = np.arange(NS)[None, :]
        gex = np.where(sl < 95, g2[:, None], g1[:, None])                 # GEX is published in the evening: before 02:00 use one day older
        B = lambda a: np.broadcast_to(a[:, None], (D, NS))
        rA, rV = gA - norm(gA), gCV - norm(gCV)
        self.R = np.stack([B(vix > 0), B(vix < 0), gex > 0, gex < 0, rA > 0, rA < 0, rV > 0, rV < 0, B(prng > prmed), B(prng < prmed), B(wd <= 1), B((wd == 3) | (wd == 4))])
        self.atr = gA
        # ---- hour extreme known at the signal bar, moved to the entry slot
        self.lo12, self.hi12 = G(_roll(l, 12, "min")), G(_roll(h, 12, "max"))
        self.valid = ~np.isnan(gO); self.valid[:, 1:] &= ~np.isnan(gO[:, :-1]); self.valid[:, 0] = False
        self.valid &= ~self.badday[:, None]
        self._outcomes(sp)

    def _outcomes(self, sp):
        """self.P[x, d, day, slot] = net R (d 0 long, 1 short) of a trade opened at the open of that slot. NaN = no trade possible."""
        O, Hh, L, C = self.gO, self.gH, self.gL, self.gC
        D = len(O); cost = 2 * TICK + COMM / sp["pv"]; self.cost = cost
        sh = lambda a: np.c_[np.full(D, np.nan), a[:, :-1]]
        atr, lo, hi = sh(self.atr), sh(self.lo12), sh(self.hi12)
        self.P = np.full((6, 2, D, NS), np.nan, np.float32); self.dist = np.full((2, 2, D, NS), np.nan, np.float32)
        lastbar = np.array([np.max(np.flatnonzero(~np.isnan(C[d, :FLAT])), initial=-1) for d in range(D)])
        for d, sd in enumerate((1, -1)):
            for st in (0, 1):
                dist = ((O - lo + TICK) if sd == 1 else (hi + TICK - O)) if st == 0 else 2 * atr
                dist = np.where(np.isnan(dist), np.nan, np.fmax(dist, sp["floor"]))
                self.dist[st, d] = dist
                for x, (sn, ex) in enumerate(EXITS):
                    if (sn == "2 ATR") != bool(st):
                        continue
                    tgt = {"1R": 1.0, "2R": 2.0}.get(ex, np.inf); hold = 12 if ex == "1 hour" else 10 ** 6
                    out = np.full((D, NS), np.nan)
                    ok = self.valid & ~np.isnan(dist); ok[:, FLAT - 1:] = False
                    dd, ss = np.nonzero(ok & (np.arange(NS)[None, :] <= lastbar[:, None]))
                    e, r = O[dd, ss], dist[dd, ss]; end = np.minimum(lastbar[dd], ss + hold - 1)
                    res = np.full(len(dd), np.nan); live = np.arange(len(dd)); k = 0
                    lastc = e.copy()
                    while len(live):
                        q = ss[live] + k; dy = dd[live]
                        o_, h_, l_, c_ = O[dy, q], Hh[dy, q], L[dy, q], C[dy, q]
                        eL, rL = e[live], r[live]
                        adv = (eL - l_) if sd == 1 else (h_ - eL); fav = (h_ - eL) if sd == 1 else (eL - l_); op = (o_ - eL) * sd
                        stop = adv >= rL
                        res[live[stop]] = np.minimum(-rL, op)[stop]
                        win = ~stop & (fav >= tgt * rL)
                        res[live[win]] = np.maximum(tgt * rL, op)[win]
                        has = ~np.isnan(c_); lastc[live[has]] = c_[has]
                        fin = ~stop & ~win & (q >= end[live])
                        res[live[fin]] = (lastc[live[fin]] - e[live[fin]]) * sd
                        live = live[~(stop | win | fin)]; k += 1
                    out[dd, ss] = (res - cost) / r
                    self.P[x, d] = out
        # a signal needs a payable trade: same mask for every exit
        self.can = ~np.isnan(self.P).any((0, 1))

    # -------------------------------------------------------------------------------------------- signals
    def firsts(self):
        """first entry slot of the day per condition, window and side of the state: int16 (cond, window, bull/bear, day), 999 = none.
        A state at slot s opens at slot s+1."""
        D = len(self.days)
        F = np.full((len(CONDS), 6, 2, D), 999, np.int16)
        can = self.can[:, 1:]
        up, dn = (self.S[:, :, :-1] == 1) & can, (self.S[:, :, :-1] == -1) & can
        R = self.R[:, :, :-1]
        for k, (i, j, kind) in enumerate(CONDS):
            if kind == 0: a, b = up[i], dn[i]
            elif kind == 1: a, b = up[i] & up[j], dn[i] & dn[j]
            elif kind == -1: a, b = up[i] & dn[j], dn[i] & up[j]
            else: a, b = up[i] & R[j], dn[i] & R[j]
            for s, m in enumerate((a, b)):
                for w, (_, w0, w1) in enumerate(WINDOWS):
                    q = m[:, w0 - 1:w1 - 1]
                    p = q.argmax(1)
                    F[k, w, s] = np.where(q[np.arange(D), p], p + w0, 999)
        return F


def pnl_block(P, F, rows, src=None):
    """daily net R for conditions F (c, 6, 2, D): array (c, window 6, exit 6, mode 6, len(rows)); 0 = no trade. src = the day whose OUTCOME pays
    each row (None = its own day); shuffled days with no bar at that slot pay 0."""
    src = rows if src is None else src
    f = F[..., rows]
    idx = np.minimum(f, NS - 1)
    none = f == 999
    bull, bear = f[:, :, 0], f[:, :, 1]
    bf = bull < bear                                            # the bull state came first that day
    out = np.empty((F.shape[0], 6, 6, 6, len(rows)), np.float32)
    for x in range(6):
        g = lambda side, st: np.where(none[:, :, st], 0, np.nan_to_num(P[x, side][src[None, None, :], idx[:, :, st]]))
        Lb, Ss, Ls, Sb = g(0, 0), g(1, 1), g(0, 1), g(1, 0)     # long at bull, short at bear, long at bear, short at bull
        out[:, :, x, 0] = np.where(bf, Lb, Ss); out[:, :, x, 1] = Lb; out[:, :, x, 2] = Ss
        out[:, :, x, 3] = np.where(bf, Sb, Ls); out[:, :, x, 4] = Ls; out[:, :, x, 5] = Sb
    return out


def day_rows(mk, a, z):
    d = mk.days
    return np.flatnonzero((d >= np.datetime64(a)) & (d <= np.datetime64(z)) & mk.can.any(1))


def counts(F, rows):
    """trades per rule (exit does not change it): (c, 6 windows, 6 modes)"""
    f = F[..., rows] != 999
    b, s = f[:, :, 0].sum(-1), f[:, :, 1].sum(-1); u = (f[:, :, 0] | f[:, :, 1]).sum(-1)
    return np.stack([u, b, s, u, s, b], -1)
