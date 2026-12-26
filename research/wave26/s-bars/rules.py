"""s-bars: ATLAS's three rules and five near misses read on ANY chart of bars.py. Detection is written here once for every chart; the exits of
ATLAS are the repo's own (tools/second_ema.simulate, second_sr.outcomes, second_md.sim_x) on 5m bars. On the 5m clock chart the trades must equal
tools/atlas_es.members (parity(), run.py). Research only."""
from __future__ import annotations

import bisect
import collections
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
for p in (ROOT, os.path.join(ROOT, "tools", "quant"), HERE):
    sys.path.insert(0, p)
import bars as B  # noqa: E402
import harness as H  # noqa: E402

TICK, COMM = 0.25, 1.90
PV = {"NQ": 2.0, "ES": 5.0}
START = "2021-11-01"


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return pd.Series(tr).ewm(alpha=1 / n, adjust=False).mean().to_numpy()


class World:
    """One market: 5m bars, levels, exits (the generators' module state is set like tools/atlas_es.members)."""

    def __init__(self, sym="NQ"):
        from engine import lit
        from engine.data import load
        from tools import atlas_es as A
        from tools import retail_standalone as RS
        from tools import second_ema as SE
        from tools import second_md as SM
        from tools import second_sr as SR
        self.sym, self.pv, self.bar_s = sym, PV[sym], 300
        k = 1.0 if sym == "NQ" else A.K
        lit.BU_TOL_MIN = 1.5 * k
        cfg = json.load(open(os.path.join(ROOT, "second_model.json"), encoding="utf-8"))["strategies"]
        RS.load_frame(pd.read_csv(os.path.join(ROOT, "data", f"{sym}_5m.csv")))
        SE.MIN_STOP, SE.MAX_STOP, SE.CPTS = 6.0 * k, 80.0 * k, COMM / self.pv
        SM.MIN_STOP, SM.MAX_STOP = 6.0 * k, 80.0 * k
        SR.outcomes.__defaults__ = (120.0 * k, 6.0 * k, 1.5)
        SR.D.clear(); SR._OC.clear()
        self.SE, self.SM, self.SR = SE, SM, SR
        self.d = SE.load()
        self.sd = SR.data()
        self.M = lit.Market(bars=load(sym, "5m"))
        self.X = SM.Ctx(self.M, "none")
        self.E, self.EX = dict(cfg["ema_lon_vix"]["entry"]), dict(cfg["ema_lon_vix"]["exit"])
        if sym != "NQ":
            self.EX["beo"] = A.BEO_ES
        self.key = dict(cfg["sr_nyreclaim"]["key"]); self.key["max_stop"] = 80.0 * k
        SR.TGTS, SR.BES, SR.TCS = (self.key["tg"],), (self.key["be"],), (self.key["tc"],)      # only the live exit, not the old research grid (speed)
        self.mc = cfg["macd_sweep"]
        d = self.d
        assert self.M.n == d["n"] and (self.M.t == d["t"]).all(), "the generators must share one 5m file"
        self.S = B.Src(d["t"], d["o"], d["h"], d["l"], d["c"], d["v"], d["mod"], d["sid"])
        self.days = d["days"]
        self.upto = int(np.searchsorted(d["t"], H._ts("2025-12-31 17:00")))
        self.lv_sr = SR.levels(self.sd, SR.LV_SETS[self.key["lv"]])
        cl = SM.LV[self.mc["gen"]["lv"]]
        self.lv_md = [[(x[0], x[1], int(x[2])) for x in self.M.levels(q) if x[4] in cl] for q in range(len(self.M.days))]
        ev = pd.read_csv(os.path.join(ROOT, "data", "news", "events.csv"))
        self.news = set(ev.loc[ev.impact == "high", "date"].astype(str))
        S = self.S
        rth = (S.mod >= 570) & (S.mod < 960)
        q = pd.DataFrame({"s": S.sid, "o": S.o, "h": S.h, "l": S.l, "c": S.c})[rth].groupby("s").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
        q["rng"] = q.h - q.l
        q["adr20"], q["adr30"], q["pc"] = q.rng.rolling(20).mean().shift(1), q.rng.rolling(30).mean().shift(1), q.c.shift(1)
        self.rth = q

    # ---------------------------------------------------------------------------------------- helpers
    def view(self, C, src=None):
        """session bounds + python lists of a chart (fast loops)."""
        S = src or self.S
        V = dict(C)
        V["mz"], V["ma"] = S.mod[C["z"]], S.mod[C["a"]]
        V["atr"] = atr(C["h"], C["l"], C["c"])
        s = C["sid"]
        st = np.r_[0, np.flatnonzero(np.diff(s)) + 1]
        V["sess"] = list(zip(s[st].tolist(), st.tolist(), np.r_[st[1:], len(s)].tolist()))
        return V

    def real_ext(self, i, j, dr, src=None):
        """the real extreme (dir space) over source bars i..j: every stop sits 1 tick past it."""
        S = src or self.S
        return float(S.l[i:j + 1].min()) if dr > 0 else -float(S.h[i:j + 1].max())

    # ---------------------------------------------------------------------------------------- ATLAS S/R
    def sr_signals(self, V, src=None):
        K, S = self.key, src or self.S
        out = []
        o, h, l, c, A = (V[x].tolist() for x in ("o", "h", "l", "c", "atr"))
        a_, z_ = V["a"].tolist(), V["z"].tolist()
        rs, rz = ((V["ma"] - 1080) % 1440), ((V["mz"] - 1080) % 1440).tolist()
        k = 2
        lw = pd.Series(V["l"]).rolling(5, center=True).min().to_numpy(); hw = pd.Series(V["h"]).rolling(5, center=True).max().to_numpy()
        fl, fh = np.flatnonzero(V["l"] == lw).tolist(), np.flatnonzero(V["h"] == hw).tolist()
        for s, a, b in V["sess"]:
            L = self.lv_sr.get(s)
            if not L:
                continue
            for p, nm, fr in L:
                j0 = max(a + (int(np.searchsorted(rs[a:b], fr + 5)) if fr > 0 else 1), a + 1)
                jj = None
                for j in range(j0, b):
                    if rz[j] >= 1315:
                        break
                    if c[j - 1] > p and l[j] < p:
                        jj, dr = j, 1; break
                    if c[j - 1] < p and h[j] > p:
                        jj, dr = j, -1; break
                if jj is None:
                    continue
                j, At = jj, A[jj - 1]
                r = None
                ext = 1e18
                pp = dr * p
                for q in range(j, min(j + K["W"], b)):
                    if rz[q] >= 1315:
                        break
                    ext = min(ext, l[q] if dr > 0 else -h[q])
                    if dr * c[q] > pp:
                        r = q; break
                if r is None or pp - ext < K["depth"] * At or dr * (c[r] - o[r]) < K["disp"] * At:
                    continue
                F = fl if dr > 0 else fh
                ok = False
                for f in F[bisect.bisect_left(F, j - 36):bisect.bisect_left(F, j - k)]:
                    fp = l[f] if dr > 0 else -h[f]
                    if pp < fp <= pp + At and f >= a:
                        ok = True; break
                if not ok:
                    continue
                ext = min(ext, self.real_ext(a_[j], z_[r], dr, S))
                known = tuple(sorted(x for x, _, f2 in L if rz[r] >= f2))
                out.append((z_[r], dr, dr * (ext - TICK), s, known, nm))
        return out

    def sr(self, V):
        SR, K = self.SR, self.key
        cands = [(z, -1, dr, 0, np.nan, st, s, kn, nm) for z, dr, st, s, kn, nm in self.sr_signals(V)]
        oc = SR.outcomes(self.sd, cands)
        oc.sort(key=lambda x: (x["k0"], x["dir"]))
        T = SR.select(self.sd, oc, (K["tg"], K["bk"], K["be"], K["tc"]), K["win"], K["maxpd"], K["max_stop"])
        return [self._row(x["k0"], x["k0"] + r[1], x["dir"], x["dir"] * x["e"], x["dir"] * x["stop"], r[0], x["risk"], "SR") for x, r in T]

    def _row(self, i, j, dr, e, stop, pts, risk, nm):
        S = self.S
        j = min(int(j), S.n - 1)
        return {"i": int(i), "j": j, "entry_t": int(S.t[i]), "exit_t": int(S.t[j]) + 300, "day": self.days[S.sid[i]], "side": int(dr), "entry": float(e),
                "stop": float(stop), "pts": float(pts), "risk_pts": float(risk), "m": nm}

    # ---------------------------------------------------------------------------------------- ATLAS EMA
    def ema_signals(self, V, src=None):
        """(source index of the signal close, dir, stop) of every pullback signal that passes the entry rules, in time order."""
        d, S, SE = self.d, src or self.S, self.SE
        lo_w, hi_w = SE.WINS[self.E["win"]]
        n = len(V["c"])
        sid, a_, z_, mz = V["sid"].tolist(), V["a"].tolist(), V["z"].tolist(), V["mz"].tolist()
        fh, fl = SE.fractal_masks(V["h"], V["l"])
        e50 = ema(V["c"], 50)
        t15, t60, dow = self.ctx15, self.ctx60, self.dow
        rows = []
        A = V["atr"].tolist()
        for dr in (1, -1):
            O, C, E50 = (dr * V["o"]).tolist(), (dr * V["c"]).tolist(), (dr * e50).tolist()
            L = (V["l"] if dr > 0 else -V["h"]).tolist()
            FL = (fl if dr > 0 else fh).tolist()
            start, lvl, low, active, last_s, pb = -1, 0.0, 0.0, False, -1, -9
            swl = collections.deque(maxlen=20)
            for i in range(n):
                s = sid[i]
                if s != last_s:
                    active = False; last_s = s
                if i >= 2 and FL[i - 2]:
                    swl.append((i - 2, L[i - 2]))
                if C[i] < O[i]:
                    if not active:
                        start, lvl, low, active = i, O[i], L[i], True
                    elif i != pb + 1 and L[i] < low:
                        lvl = O[i]
                    pb = i
                    low = min(low, L[i])
                    continue
                if not active:
                    continue
                low = min(low, L[i])
                if i - start > 24:
                    active = False
                    continue
                if C[i] <= lvl:
                    continue
                active = False
                z = z_[i]; m = mz[i]
                if z + 1 >= S.n or S.sid[z + 1] != s or not (110 <= m < 935):
                    continue
                if not (lo_w <= S.mod[z + 1] < hi_w) or (self.E["reg"] == "nomon" and dow[z] == 0):
                    continue
                if not (dr * t15[z] > 0 and dr * t60[z] > 0) or C[i] - O[i] < self.E["disp"] * A[i]:
                    continue
                lowr = min(low, self.real_ext(a_[start], z, dr, S))
                lb = start + int(np.argmin(L[start:i + 1]))
                if not (lowr <= E50[lb] + 0.1 * A[i]):
                    continue
                if not any(qq + 2 < start and qq >= i - 48 and p > lowr and p - lowr < 1.5 * A[i] for qq, p in swl):
                    continue
                rows.append((z, dr, lowr - TICK))
        rows.sort()
        return rows

    def ema(self, V):
        SE, S, d = self.SE, self.S, self.d
        out, seen = [], set()
        for z, dr, stop in self.ema_signals(V):
            ei = z + 1
            if S.sid[ei] in seen:
                continue
            e = dr * S.o[ei] + TICK
            risk = e - stop
            if not (SE.MIN_STOP <= risk <= SE.MAX_STOP):
                continue
            r = SE.simulate({"dir": dr, "ei": ei, "e": e, "stop": stop, "risk": risk}, self.EX, d)
            if r is None:
                continue
            seen.add(S.sid[ei])
            out.append(self._row(ei, r[1], dr, dr * e, dr * stop, r[0] * risk + SE.CPTS, risk, "EMA"))
        return out

    # ---------------------------------------------------------------------------------------- ATLAS MACD
    def md_signals(self, V, src=None, ki_map=None):
        S = src or self.S
        W, LB = 24, 48
        o, h, l, c, A = V["o"], V["h"], V["l"], V["c"], V["atr"]
        line = ema(c, 12) - ema(c, 26)
        ph, pl = self.SM.pivots(h, l)
        a_, z_, mz, n = V["a"], V["z"], V["mz"], len(c)
        ev = {}
        for s, a, b in V["sess"]:
            for side, px, ki in self.lv_md[s]:
                if ki_map is not None:
                    ki = ki_map[ki]
                q = max(a, int(np.searchsorted(a_[a:b], ki, side="right")) + a)
                if q >= b:
                    continue
                seg = (h[q:b] > px) if side == "high" else (l[q:b] < px)
                f = int(np.argmax(seg))
                if not seg[f]:
                    continue
                dr = -1 if side == "high" else 1
                k = (q + f, dr)
                if k not in ev or (px - ev[k]) * (-dr) > 0:
                    ev[k] = px
        out = []
        sid = V["sid"]
        for i, dr, px in sorted((i, dr, px) for (i, dr), px in ev.items()):
            ext, x = (l[i], i) if dr > 0 else (h[i], i)
            for j in range(i, min(i + W, n)):
                if sid[j] != sid[i] or 930 <= mz[j] < 1080:
                    break
                if (dr > 0 and l[j] < ext) or (dr < 0 and h[j] > ext):
                    ext, x = (l[j], j) if dr > 0 else (h[j], j)
                if j == x:
                    continue
                lev = self.SM.cisd_level(c, o, x, dr)
                if lev is None or not ((c[j] - lev) * dr > 0):
                    continue
                a0, b0 = max(0, x - LB), x - 3
                if b0 <= a0:
                    break
                cand = np.flatnonzero((pl if dr > 0 else ph)[a0:b0 + 1]) + a0
                cand = cand[cand + 2 <= j]
                if not len(cand):
                    break
                P = cand[np.argmin(l[cand])] if dr > 0 else cand[np.argmax(h[cand])]
                if (ext - (l[P] if dr > 0 else h[P])) * dr > 0 or not ((line[x] - line[P]) * dr > 0):
                    break
                e2 = dr * min(dr * ext, self.real_ext(int(a_[i]), int(z_[j]), dr, S))
                out.append({"j": int(z_[j]), "dir": int(dr), "stops": {"ext": float(e2 - dr * TICK)}, "f": {"depth": float((px - e2) * dr / A[i]) if A[i] > 0 else 0.0}})
                break
        out.sort(key=lambda q: q["j"])
        ded, seen = [], set()
        for q in out:
            if (q["j"], q["dir"]) not in seen:
                seen.add((q["j"], q["dir"])); ded.append(q)
        return ded

    def md(self, V):
        SM, X, mc = self.SM, self.X, self.mc
        C = self.md_signals(V)
        outs = [SM.sim_x(X, q, mc["sim"]) for q in C]
        T = SM.greedy(X, C, outs, mc["flt"]["kz"], mc["flt"]["maxpd"], SM.md_filter(mc["flt"]))
        return [self._row(r["x0"], r["x1"], q["dir"], r["e"], r["stop"], r["pts"], r["risk"], "MD") for q, r in T]

    @property
    def ctx15(self):
        return self.d["t15"]

    @property
    def ctx60(self):
        return self.d["t60"]

    @property
    def dow(self):
        return self.d["dow"]

    # ---------------------------------------------------------------------------------------- near misses
    def _sim(self, sig, nm):
        if not sig:
            return []
        tr = H.simulate(pd.DataFrame(sig), self.sym, eod_mod=955)
        T = self.S.t
        return [{"i": int(np.searchsorted(T, a)), "j": int(np.searchsorted(T, b)), "entry_t": int(a), "exit_t": int(b), "day": str(d.date()), "side": int(s),
                 "entry": e, "stop": st, "pts": p, "risk_pts": r, "m": nm}
                for a, b, d, s, e, st, p, r in zip(tr.entry_t, tr.exit_t, tr.day, tr.side, tr.entry, tr.stop, tr.pts, tr.risk_pts)]

    def amd(self, V):
        S, out = self.S, []
        k = 1.0 if self.sym == "NQ" else 1.0                       # ict.py uses the same 125-point cap on ES
        for s, a, b in V["sess"]:
            i, e = int(S.st[s]), int(S.en[s])
            m = S.mod[i:e]
            asia, lon, mid = (i + np.flatnonzero((m >= x) & (m < y)) for x, y in ((1200, 1440), (120, 300), (0, 1)))
            if not (len(asia) and len(lon) and len(mid)):
                continue
            Mo = S.o[mid[0]]
            lh, ll = S.h[lon].max(), S.l[lon].min()
            th, tl = lh > S.h[asia].max(), ll < S.l[asia].min()
            if th == tl:
                continue
            dr = 1 if tl else -1
            for j in range(a, b):
                if V["ma"][j] < 510 or V["ma"][j] >= 1080 or V["mz"][j] < 510:
                    continue
                if V["mz"][j] + self.bar_s // 60 > 660:
                    break
                if (V["c"][j] - Mo) * dr > 0:
                    z = int(V["z"][j])
                    if z + 1 >= e:
                        break
                    ref = S.o[z + 1]
                    st = ll - TICK if dr > 0 else lh + TICK
                    risk = (ref - st) * dr
                    if 0 < risk <= 125.0 * k:
                        out.append({"time": int(S.t[z]) + self.bar_s, "side": dr, "stop": st, "target": ref + dr * 2 * risk})
                    break
        return self._sim(out, "AMD")

    def acd(self, V):
        S, outA, outC = self.S, [], []
        for s, a, b in V["sess"]:
            if s not in self.rth.index or not np.isfinite(self.rth.adr30.get(s, np.nan)):
                continue
            i, e = int(S.st[s]), int(S.en[s])
            m = S.mod[i:e]
            q = i + np.flatnonzero((m >= 570) & (m < 585))
            if len(q) < 3:
                continue
            orh, orl, A = S.h[q].max(), S.l[q].min(), 0.10 * self.rth.adr30[s]
            idx = a + np.flatnonzero((V["mz"][a:b] >= 585) & (V["mz"][a:b] < 900) & (V["ma"][a:b] >= 585))
            cu, cd = V["c"][idx] > orh + A, V["c"][idx] < orl - A
            ku = int(np.argmax(cu)) if cu.any() else 10 ** 9
            kd = int(np.argmax(cd)) if cd.any() else 10 ** 9
            if ku == kd:
                continue
            f, kf = (1, ku) if ku < kd else (-1, kd)
            mk = lambda k, d: {"time": int(S.t[V["z"][idx[k]]]) + self.bar_s, "side": d, "stop": orl - TICK if d > 0 else orh + TICK, "target": np.nan}
            outA.append(mk(kf, f))
            later = np.flatnonzero((cd if f > 0 else cu)[kf + 1:])
            if len(later):
                outC.append(mk(kf + 1 + int(later[0]), -f))
        return self._sim(outA, "ACDA"), self._sim(outC, "ACDC")

    def ibx(self, V):
        S, out = self.S, []
        for s, a, b in V["sess"]:
            if s not in self.rth.index or self.days[s] in self.news:
                continue
            D = self.rth.loc[s]
            if not (np.isfinite(D.adr20) and np.isfinite(D.pc)):
                continue
            i, e = int(S.st[s]), int(S.en[s])
            m = S.mod[i:e]
            q = i + np.flatnonzero((m >= 570) & (m < 630))
            if len(q) < 12:
                continue
            gp = (D.o - D.pc) / D.adr20
            if abs(gp) < 0.10:
                continue
            dr = 1 if gp > 0 else -1
            hi, lo = S.h[q].max(), S.l[q].min()
            mid = (hi + lo) / 2
            for j in range(a, b):
                if V["ma"][j] < 630 or V["ma"][j] >= 1080:
                    continue
                if V["mz"][j] > 900:
                    break
                c = V["c"][j]
                if (dr > 0 and c > hi) or (dr < 0 and c < lo):
                    out.append({"time": int(S.t[V["z"][j]]) + self.bar_s, "side": dr, "stop": mid, "target": c + dr * 2 * abs(c - mid)})
                    break
        return self._sim(out, "IBX")

    def turtle(self, V, n_in=20, n_out=10):
        """s-trend's System 1 rules (skip after a winner) with the channel read on chart V, walked on 5m bars, held for days."""
        S = self.S
        h, l, c = V["h"], V["l"], V["c"]
        pc = np.r_[np.nan, c[:-1]]
        tr = np.nanmax(np.vstack([h - l, abs(h - pc), abs(l - pc)]), axis=0)
        N = np.full(len(tr), np.nan); N[19] = tr[:20].mean()
        N[19:] = pd.Series(np.r_[N[19], tr[20:]]).ewm(alpha=1 / 20, adjust=False).mean().to_numpy()
        R = lambda x, k, f: getattr(pd.Series(x).rolling(k), f)().to_numpy()
        hi, lo, ho, lw = R(h, n_in, "max"), R(l, n_in, "min"), R(h, n_out, "max"), R(l, n_out, "min")
        if not hasattr(self, "_seg"):
            self._seg = H.arrays(self.sym)[5]
        kn = np.searchsorted(V["z"], np.arange(S.n), side="left") - 1    # last chart bar known before source bar j opens
        ok = kn >= 19
        g = lambda x: np.where(ok, x[np.maximum(kn, 0)], np.nan).tolist()
        hi, lo, ho, lw, NN = g(hi), g(lo), g(ho), g(lw), g(N)
        O, Hh, L = S.o.tolist(), S.h.tolist(), S.l.tolist()
        out, pos = [], 0
        def rec(j, px):
            rolls = int(self._seg[j] - self._seg[ji])
            pts = (px - fill) * pos - rolls * (2 * TICK + COMM / self.pv)
            out.append(self._row(ji, j, pos, fill, stop, pts, risk, "TURTLE"))
        for j in range(int(np.argmax(ok)), S.n):
            if pos:
                lvl = max(stop, lw[j]) if pos > 0 else min(stop, ho[j])
                if j > ji and ((pos > 0 and L[j] <= lvl) or (pos < 0 and Hh[j] >= lvl)):
                    rec(j, min(lvl, O[j]) - TICK if pos > 0 else max(lvl, O[j]) + TICK)
                    pos = 0
                continue
            up, dn = Hh[j] >= hi[j], L[j] <= lo[j]
            if up == dn:
                continue
            pos = 1 if up else -1
            ref = max(hi[j], O[j]) if up else min(lo[j], O[j])
            fill, risk, ji = ref + pos * TICK, 2 * NN[j], j
            stop = ref - pos * risk
        if pos:
            rec(S.n - 1, S.c[-1] - pos * TICK)
        return [t for q, t in enumerate(out) if q == 0 or not out[q - 1]["pts"] > 0]


def book(rows3):
    """ATLAS as one account: one position at a time, max 2 trades a day."""
    out, busy, cnt = [], -1, collections.Counter()
    for t in sorted(rows3, key=lambda t: (t["entry_t"], t["m"])):
        if t["entry_t"] < busy or cnt[t["day"]] >= 2:
            continue
        out.append(t); busy = t["exit_t"]; cnt[t["day"]] += 1
    return out


def frame(rows, pv, start=START, risk=250.0, cap=20):
    tr = pd.DataFrame(rows)
    if tr.empty:
        return pd.DataFrame(columns=["day", "usd", "usd1", "r"])
    tr = tr[tr.day >= start].copy()
    tr["day"] = pd.to_datetime(tr["day"])
    tr["qty"] = np.clip(np.floor(risk / (tr.risk_pts * pv)), 1, cap)
    tr["usd1"] = tr.pts * pv - COMM
    tr["usd"] = tr.usd1 * tr.qty
    tr["r"] = tr.usd1 / (tr.risk_pts * pv)
    return tr.sort_values("entry_t").reset_index(drop=True)
