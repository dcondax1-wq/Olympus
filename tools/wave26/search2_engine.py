"""s-search2 engine: 69 level events x 17 contexts -> 422,280 rules. Rules of the test: research/wave26/s-search2/PREREG.md. Same grid, costs and
fills as search_engine.py (days x 276 five-minute slots from 18:00 ET; a state at slot s uses bars closed by the end of s, entry = open of s+1). Paper research only."""
from __future__ import annotations
import os, sys, warnings
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search_engine as E  # noqa: E402

NS, FLAT = E.NS, E.FLAT
WINDOWS = [("02:00-08:00", 96, 168), ("09:30-11:00", 186, 204), ("11:00-13:30", 204, 234), ("13:30-15:30", 234, 258), ("09:30-15:30", 186, 258)]
STOPS = ["0.10 day range", "0.20 day range", "0.35 day range", "6-bar extreme"]
TARGETS = [("1.5R", 1.5), ("3R", 3.0), ("hold to 15:55", np.inf)]
EXITS = [(s, t[0]) for s in STOPS for t in TARGETS]
MODES = E.MODES
RANGES = ["prior day", "overnight", "Asia", "London", "prior week", "first 15 min", "first 30 min", "first 60 min"]
REV = ["breaks out", "breaks out hard", "swept and reclaimed", "failed break", "break, retest, hold"]
LINES = ["prior close", "18:00 open", "09:30 open", "day VWAP", "09:30 VWAP", "prior day VWAP", "prior day middle"]
LEV = ["crosses", "touches and holds", "is far from"]
GEV = ["gap", "gap + first 15 min break with it", "gap + first 15 min break against it", "gap filled"]
EVENTS = [f"{r}: {e}" for r in RANGES for e in REV] + [f"price {e} {l}" for l in LINES for e in LEV] + [f"{g} (over {z})" for z in (0.1, 0.3) for g in GEV]
FAMILY = [r for r in RANGES for _ in REV] + [l for l in LINES for _ in LEV] + ["gap"] * 8
CTX = ["any day", "overnight range wide", "overnight range narrow", "prior day wide", "prior day narrow", "with 20-day trend", "against 20-day trend", "with day VWAP", "against day VWAP",
       "with prior day", "against prior day", "with 18:00 open", "against 18:00 open", "big-range weeks", "small-range weeks", "opens inside prior day", "opens outside prior day"]
NE, NC, NW, NX, NM = len(EVENTS), len(CTX), len(WINDOWS), len(EXITS), 6
PER = NW * NX * NM
NRULES = NE * NC * PER


def unrank(k):
    c, r = divmod(int(k), PER); w, r = divmod(r, NX * NM); x, m = divmod(r, NM)
    return c, w, x, m


def rule_name(k):
    c, w, x, m = unrank(k); e, q = divmod(c, NC)
    return f"{MODES[m][0]} [{EVENTS[e]}]" + (f", {CTX[q]}" if q else "") + f", {MODES[m][1]}, {WINDOWS[w][0]}, stop {EXITS[x][0]}, exit {EXITS[x][1]}"


class Market2:
    def __init__(self, sym="NQ", bars=None):
        warnings.simplefilter("ignore", RuntimeWarning)
        self.sym = sym; sp = E.SPEC[sym]; self.cost = 2 * E.TICK + E.COMM / sp["pv"]
        b = E.H.load_bars(sym, "5m") if bars is None else bars
        o, h, l, c, v = (b[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
        dn = b["day"].to_numpy().astype("datetime64[D]"); slot = ((b["mod"].to_numpy() - 1080) % 1440) // 5
        self.days = days = np.unique(dn); D = len(days); di = np.searchsorted(days, dn); self.di, self.slot, self.bt = di, slot, b["t"].to_numpy()

        def G(x):
            g = np.full((D, NS), np.nan); g[di, slot] = x
            return g
        gO, gH, gL, gC = map(G, (o, h, l, c)); self.gO, self.gH, self.gL, self.gC = gO, gH, gL, gC; seg = G(b["seg"].to_numpy(float))
        badday = np.nanmax(seg, 1) != np.nanmin(seg, 1)
        lag = lambda x, n=1: np.r_[np.full(n, np.nan), x[:-n]]
        ff = lambda x: pd.Series(x).ffill().to_numpy(); roll = lambda x, n, m, f: getattr(pd.Series(x).rolling(n, min_periods=m), f)().to_numpy()
        hi, lo = lambda a, z: np.nanmax(gH[:, a:z], 1), lambda a, z: np.nanmin(gL[:, a:z], 1)
        first = lambda a: np.where(np.isnan(a).all(1), np.nan, a[np.arange(D), np.argmax(~np.isnan(a), 1)])
        R = slice(186, 264); rh, rl, ro, rc = hi(186, 264), lo(186, 264), first(gO[:, R]), first(gC[:, R][:, ::-1])
        pdh, pdl, pcl, pop = (lag(ff(x)) for x in (rh, rl, rc, ro)); prng = pdh - pdl
        datr = lag(roll(np.nanmax(gH, 1) - np.nanmin(gL, 1), 14, 10, "mean")); dmed = roll(datr, 60, 20, "median")
        wk = (days.astype(np.int64) + 3) // 7; g = pd.DataFrame({"w": wk, "h": rh, "l": rl}).groupby("w").agg(h=("h", "max"), l=("l", "min")).shift(1)
        pwh, pwl = g["h"].reindex(wk).to_numpy(), g["l"].reindex(wk).to_numpy()
        onh, onl = hi(0, 186), lo(0, 186); onr = onh - onl; onm = lag(roll(onr, 20, 12, "median")); prm = roll(prng, 20, 15, "median"); ma20 = lag(roll(ff(rc), 20, 20, "mean")); dopen = first(gO)
        X = lambda a: a[di]; tp = (h + l + c) / 3; gd = pd.Series(di)

        def vwap(mask):
            cv, cp = pd.Series(v * mask).groupby(gd).cumsum().to_numpy(), pd.Series(tp * v * mask).groupby(gd).cumsum().to_numpy()
            return np.where(cv > 0, cp / np.where(cv > 0, cv, 1), np.nan)
        rth = slot >= 186; vd, vr = vwap(np.ones(len(c))), vwap(((slot >= 186) & (slot < 264)).astype(float)); pv_ = lag(ff(first(G(vd)[:, :264][:, ::-1])))
        pc = np.r_[np.nan, c[:-1]]; DA = X(datr); bk = lambda u, d: (u & ~d).astype(np.int8) - (d & ~u).astype(np.int8); sg = lambda a: np.nan_to_num(np.sign(a)).astype(np.int8)
        # "n bars back" never reaches into another trading day
        same = lambda n: np.r_[np.zeros(n, bool), di[n:] == di[:-n]]

        def recent(mask, n):
            out = np.zeros(len(mask), bool)
            for k in range(1, n + 1): out |= np.r_[np.zeros(k, bool), mask[:-k]] & same(k)
            return out
        rng = [(pdh, pdl, 0), (onh, onl, 186), (hi(0, 96), lo(0, 96), 96), (hi(96, 168), lo(96, 168), 168), (pwh, pwl, 0), (hi(186, 189), lo(186, 189), 189), (hi(186, 192), lo(186, 192), 192), (hi(186, 198), lo(186, 198), 198)]
        ev = []; brk15 = None
        for i, (a, z, s0) in enumerate(rng):
            H_, L_ = X(a), X(z); on = (slot >= s0) & ~np.isnan(H_ + L_); p = pc.copy(); inU, inD = p <= H_, p >= L_; oU, oD = (c > H_) & on, (c < L_) & on
            br = bk(oU & inU & same(1), oD & inD & same(1)); ev += [br, bk(oU & (c > H_ + .1 * DA) & ~(p > H_ + .1 * DA) & same(1), oD & (c < L_ - .1 * DA) & ~(p < L_ - .1 * DA) & same(1)),
                   bk((l < L_) & (c > L_) & (p >= L_) & on, (h > H_) & (c < H_) & (p <= H_) & on),
                   bk(on & (c > L_) & (p < L_) & recent(oD, 6), on & (c < H_) & (p > H_) & recent(oU, 6)),
                   bk(oU & (l <= H_) & (p > H_) & recent(br == 1, 12), oD & (h >= L_) & (p < L_) & recent(br == -1, 12))]
            if i == 5: brk15 = br
        for ln, s0 in ((X(pcl), 0), (X(dopen), 0), (np.where(rth, X(gO[:, 186]), np.nan), 186), (vd, 0), (vr, 186), (X(pv_), 0), (X((pdh + pdl) / 2), 0)):
            on = (slot >= s0) & same(1) & ~np.isnan(ln); pl = np.r_[np.nan, ln[:-1]]
            ev += [bk(on & (c > ln) & (pc <= pl), on & (c < ln) & (pc >= pl)), bk(on & (l <= ln) & (c > ln) & (pc > pl), on & (h >= ln) & (c < ln) & (pc < pl)), bk(on & (c > ln + .3 * DA), on & (c < ln - .3 * DA))]
        gap = X(gO[:, 186] - pcl)
        for z in (.1, .3):
            gs = np.where(rth & (np.abs(gap) > z * DA), sg(gap), 0).astype(np.int8); t = np.where(gs > 0, l <= X(pcl), np.where(gs < 0, h >= X(pcl), False)) & (gs != 0)
            ev += [gs, np.where(gs == brk15, brk15, 0).astype(np.int8), np.where((gs == -brk15) & (gs != 0), brk15, 0).astype(np.int8), np.where(t & ~recent(t, 78), gs, 0).astype(np.int8)]
        self.S = np.zeros((NE, D, NS), np.int8)
        for i, s in enumerate(ev): self.S[i][di, slot] = s
        assert len(ev) == NE
        # contexts for a bull event / a bear event, bar by bar
        both = lambda a: (a, a); sgn = lambda s: ((s > 0, s < 0), (s < 0, s > 0)); wON = np.where(rth, X(onr - onm), np.nan); ins = X((dopen <= pdh) & (dopen >= pdl)); known = ~np.isnan(X(pdh + dopen))
        cx = [both(np.ones(len(c), bool)), both(wON > 0), both(wON < 0), both(X(prng > prm)), both(X(prng < prm)), *sgn(X(pcl - ma20)), *sgn(c - vd), *sgn(X(pcl - pop)), *sgn(c - X(dopen)), both(X(datr > dmed)), both(X(datr < dmed)), both(ins & known), both(~ins & known)]
        self.X = np.zeros((NC, 2, D, NS), bool)
        for i, (u, d) in enumerate(cx): self.X[i, 0][di, slot] = u; self.X[i, 1][di, slot] = d
        # ---- payable trades
        valid = ~np.isnan(gO); valid[:, 1:] &= ~np.isnan(gO[:, :-1]); valid[:, :96] = False; valid[:, 258:] = False; valid &= ~badday[:, None]
        ext = lambda a: np.c_[np.full(D, np.nan), a[:, :-1]]; lo6, hi6 = ext(G(roll(l, 6, 6, "min"))), ext(G(roll(h, 6, 6, "max")))
        self.P = np.full((NX, 2, D, NS), np.nan, np.float32); self.dist = np.full((4, 2, D, NS), np.nan, np.float32); last = np.array([np.max(np.flatnonzero(~np.isnan(gC[d, :FLAT])), initial=-1) for d in range(D)])
        for d, sd in enumerate((1, -1)):
            for st, fr in enumerate((.10, .20, .35, None)):
                r_ = np.broadcast_to(fr * datr[:, None], (D, NS)) if fr else ((gO - lo6 + E.TICK) if sd == 1 else (hi6 + E.TICK - gO))
                r_ = np.where(np.isnan(r_), np.nan, np.fmax(r_, sp["floor"])); self.dist[st, d] = r_
                dd, ss = np.nonzero(valid & ~np.isnan(r_) & (np.arange(NS)[None] <= last[:, None])); self._sim(st, d, sd, dd, ss, gO[dd, ss], r_[dd, ss], last[dd])
        self.can = ~np.isnan(self.P).any((0, 1))

    def _sim(self, st, d, sd, dd, ss, e, r, end):
        """one walk down the bars pays all three exits"""
        n = len(dd); res = np.full((3, n), np.nan); live = np.arange(n); lastc = e.copy(); k = 0
        while len(live):
            q, dy = ss[live] + k, dd[live]; o_, h_, l_, c_ = self.gO[dy, q], self.gH[dy, q], self.gL[dy, q], self.gC[dy, q]; eL, rL = e[live], r[live]
            adv = (eL - l_) if sd == 1 else (h_ - eL); fav = (h_ - eL) if sd == 1 else (eL - l_); op = (o_ - eL) * sd; stop = adv >= rL
            for t, (_, tg) in enumerate(TARGETS):
                free = np.isnan(res[t, live]); i = stop & free; res[t, live[i]] = np.minimum(-rL, op)[i]
                if np.isfinite(tg): i = ~stop & free & (fav >= tg * rL); res[t, live[i]] = np.maximum(tg * rL, op)[i]
            has = ~np.isnan(c_); lastc[live[has]] = c_[has]; fin = ~stop & (q >= end[live]); f = live[fin]
            for t in range(3): i = f[np.isnan(res[t, f])]; res[t, i] = (lastc[i] - e[i]) * sd
            live = live[~(stop | fin)]; k += 1
        for t in range(3): self.P[st * 3 + t, d][dd, ss] = (res[t] - self.cost) / r

    def firsts(self):
        D = len(self.days); F = np.full((NE * NC, NW, 2, D), 999, np.int16); can = self.can[:, 1:]
        for e in range(NE):
            for s, sgn in enumerate((1, -1)):
                m = (self.S[e][:, :-1] == sgn) & can
                for q in range(NC):
                    y = m & self.X[q, s][:, :-1]
                    for w, (_, a, z) in enumerate(WINDOWS):
                        u = y[:, a - 1:z - 1]; p = u.argmax(1); F[e * NC + q, w, s] = np.where(u[np.arange(D), p], p + a, 999)
        return F


def pnl_block(P, F, rows, src=None):
    """(conditions, 5 windows, 12 exits, 6 modes, days) net R; src = the day whose outcome pays each row"""
    src = rows if src is None else src; f = F[..., rows]; idx = np.minimum(f, NS - 1); no = f == 999; bf = f[:, :, 0] < f[:, :, 1]
    out = np.empty((F.shape[0], NW, NX, 6, len(rows)), np.float32)
    for x in range(NX):
        g = lambda side, st: np.where(no[:, :, st], 0, np.nan_to_num(P[x, side][src[None, None, :], idx[:, :, st]])); Lb, Ss, Ls, Sb = g(0, 0), g(1, 1), g(0, 1), g(1, 0)
        out[:, :, x, 0] = np.where(bf, Lb, Ss); out[:, :, x, 1] = Lb; out[:, :, x, 2] = Ss; out[:, :, x, 3] = np.where(bf, Sb, Ls); out[:, :, x, 4] = Ls; out[:, :, x, 5] = Sb
    return out


def counts(F, rows):
    return np.repeat(E.counts(F, rows)[:, :, None, :], NX, 2).reshape(-1)
