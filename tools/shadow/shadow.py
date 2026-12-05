#!/usr/bin/env python3
"""shadow.py - paper-shadow engine for the registered NQ strategies (pure stdlib).

ONE COMMAND (run once a day after the close, or any time; it catches up over missed days):
    python shadow.py                 # daily/catch-up: append new CLOSED hypothetical trades to ledger.jsonl
    python shadow.py --replay        # self-test: regenerate 2026 YTD and compare with reference/*.csv (backtest lists)
    python shadow.py --status        # what data / registry / ledger look like

Rules are FROZEN in strategies.json (version + date + sha256 of the rules). If the rules were edited the
engine refuses to run. Nothing here places orders, reads accounts or touches live code. Paper only.

Design: every run re-simulates each strategy deterministically over the whole bar history and keeps only
trades that (a) entered on/after the registry forward_start_day and (b) are fully CLOSED in the data.
Ledger rows are append-only and keyed by id, so re-running or catching up never duplicates or edits a row.
All trades are 1 MNQ micro ($2/pt). Costs as in the backtests (see strategies.json).
"""
import bisect, csv, datetime as dt, hashlib, json, math, os, sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.environ.get("SHADOW_OUT") or os.path.join(ROOT, "data", "shadow")   # ledger + scorecard + card: PC-local, git-ignored
ET = ZoneInfo("America/New_York")
PV = 2.0                      # $ per NQ point per micro
NAN = float("nan")


def data_dir():
    for c in (os.environ.get("SHADOW_DATA"), os.path.join(ROOT, "data")):
        if c and os.path.exists(os.path.join(c, "NQ_5m.csv")):
            return os.path.abspath(c)
    raise SystemExit("cannot find data dir with NQ_5m.csv (set SHADOW_DATA)")


# ----------------------------------------------------------------------------- registry
def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"))


def load_registry(path=None):
    path = path or os.path.join(HERE, "strategies.json")
    reg = json.load(open(path))
    want = reg.get("rules_sha256")
    got = hashlib.sha256(canon({"version": reg["version"], "costs": reg["costs"],
                                "strategies": {k: v["rules"] for k, v in reg["strategies"].items()}}).encode()).hexdigest()
    if want != got:
        raise SystemExit(f"REGISTRY CHANGED: rules sha {got[:12]} != frozen {str(want)[:12]}. Rules are frozen; "
                         "to change them create strategies_v2.json with a new version (never edit in place).")
    return reg


# ----------------------------------------------------------------------------- market data
class Mkt:
    """5m NQ bars + session structure + the features every strategy needs. Pure python."""

    def __init__(self, ddir=None):
        d = ddir or data_dir(); self.ddir = d
        T, O, H, L, C, V = [], [], [], [], [], []
        with open(os.path.join(d, "NQ_5m.csv")) as f:
            r = csv.reader(f); next(r)
            for row in r:
                T.append(int(row[0])); O.append(float(row[1])); H.append(float(row[2]))
                L.append(float(row[3])); C.append(float(row[4])); V.append(float(row[5]))
        self.T, self.O, self.H, self.L, self.C, self.V = T, O, H, L, C, V
        n = self.n = len(T)
        HM = [0] * n; LAB = [""] * n; EDATE = [""] * n
        cache = {}
        for i, t in enumerate(T):
            k = t // 900                       # DST changes only on hour boundaries, 15-min blocks are safe
            x = cache.get(k)
            if x is None:
                a = dt.datetime.fromtimestamp(k * 900, ET)
                b = a + dt.timedelta(hours=6)
                x = (a.hour * 60 + a.minute, b.date().isoformat(), a.date().isoformat())
                if len(cache) > 400: cache.clear()
                cache[k] = x
            off = (t - k * 900) // 60
            HM[i] = (x[0] + off) % 1440
            LAB[i] = x[1]; EDATE[i] = x[2]
        self.HM, self.LAB, self.EDATE = HM, LAB, EDATE
        self.GAP = [0] + [T[i] - T[i - 1] for i in range(1, n)]
        # sessions (label = ET time + 6h date; 18:00 starts the next date's session)
        self.dfirst, self.dlast, self.dlab = [], [], []
        for i in range(n):
            if i == 0 or LAB[i] != LAB[i - 1]:
                self.dfirst.append(i); self.dlab.append(LAB[i])
        self.dlast = self.dfirst[1:] + [n]
        self.dlast = [x - 1 for x in self.dlast]
        self._daily(); self._hourly(); self._vix(); self._econ()

    # --- daily structure
    def _daily(self):
        H, L, C, O, HM = self.H, self.L, self.C, self.O, self.HM
        nd = len(self.dlab)
        self.sh = [max(H[a:b + 1]) for a, b in zip(self.dfirst, self.dlast)]
        self.sl = [min(L[a:b + 1]) for a, b in zip(self.dfirst, self.dlast)]
        self.sc = [C[b] for b in self.dlast]
        tr = [NAN] * nd
        for k in range(1, nd):
            pc = self.sc[k - 1]
            tr[k] = max(self.sh[k] - self.sl[k], abs(self.sh[k] - pc), abs(self.sl[k] - pc))
        tr[0] = NAN
        atrd = [NAN] * nd                                   # rolling(14).mean().shift(1)
        for k in range(nd):
            w = tr[k - 14:k] if k >= 14 else []
            if len(w) == 14 and not any(math.isnan(x) for x in w): atrd[k] = sum(w) / 14
        self.atrd_s = atrd
        rng = [self.sh[k] - self.sl[k] for k in range(nd)]
        ratio = [rng[k] / atrd[k] if not math.isnan(atrd[k]) else NAN for k in range(nd)]
        rp = [NAN] * nd
        for k in range(100, nd):
            w = ratio[k - 99:k + 1]
            if not any(math.isnan(x) for x in w):
                rp[k] = sum(1 for x in w[:-1] if x <= w[-1]) / 99.0
        self.rngpct_s = [NAN] + rp[:-1]                       # shift(1)
        self.pdh_s = [NAN] + self.sh[:-1]; self.pdl_s = [NAN] + self.sl[:-1]; self.pdc_s = [NAN] + self.sc[:-1]
        self.sess_of = [0] * self.n
        for k, (a, b) in enumerate(zip(self.dfirst, self.dlast)):
            for i in range(a, b + 1): self.sess_of[i] = k
        # daily file (newangles drive ATR: (high-low).rolling(14).mean().shift(1), mapped by session date, ffilled)
        rows = []
        with open(os.path.join(self.ddir, "NQ_1d.csv")) as f:
            r = csv.reader(f); next(r)
            for row in r:
                rows.append((dt.datetime.fromtimestamp(int(row[0]), dt.timezone.utc).date().isoformat(), float(row[2]), float(row[3])))
        datr = {}
        for k in range(len(rows)):
            if k >= 14:
                datr[rows[k][0]] = sum(rows[j][1] - rows[j][2] for j in range(k - 14, k)) / 14
        prev = NAN; out = []
        for lab in self.dlab:
            v = datr.get(lab)
            if v is None or math.isnan(v): v = prev
            out.append(v); prev = v
        self.datr_s = out
        # RTH structure (newangles days())
        self.rth = [None] * nd; self.pdc_rth = [None] * nd
        ph = pl = pcn = None
        for k, (a, b) in enumerate(zip(self.dfirst, self.dlast)):
            r_ = [i for i in range(a, b + 1) if 570 <= HM[i] <= 955]
            ok = len(r_) >= 70
            self.rth[k] = r_ if ok else None
            self.pdc_rth[k] = pcn
            if ok: pcn = C[r_[-1]]

    # --- hourly (UTC hour == ET hour boundary) bars, Wilder ATR14, EMA100 trend, as the squeeze lib
    def _hourly(self):
        T, O, H, L, C = self.T, self.O, self.H, self.L, self.C
        st, ho, hh, hl, hc = [], [], [], [], []
        last = None
        for i in range(self.n):
            k = T[i] // 3600
            if k != last:
                st.append(k * 3600); ho.append(O[i]); hh.append(H[i]); hl.append(L[i]); hc.append(C[i]); last = k
            else:
                if H[i] > hh[-1]: hh[-1] = H[i]
                if L[i] < hl[-1]: hl[-1] = L[i]
                hc[-1] = C[i]
        self.h_start = st; self.h_end = [s + 3600 for s in st]
        self.h_o, self.h_h, self.h_l, self.h_c = ho, hh, hl, hc
        n = len(st); atr = [0.0] * n; ema = [0.0] * n
        for j in range(n):
            pc = hc[j - 1] if j else hc[0]
            tr = max(hh[j] - hl[j], abs(hh[j] - pc), abs(hl[j] - pc))
            atr[j] = tr if j == 0 else atr[j - 1] * (1 - 1 / 14) + tr / 14
            ema[j] = hc[j] if j == 0 else ema[j - 1] * (1 - 2 / 101) + hc[j] * 2 / 101
        self.h_atr = atr; self.h_trend = [(1 if hc[j] - ema[j] > 0 else (-1 if hc[j] - ema[j] < 0 else 0)) for j in range(n)]
        self.h_rng = [hh[j] - hl[j] for j in range(n)]
        # asof: last completed 1h bar for each 5m bar
        ends = self.h_end; asof = [-1] * self.n; p = -1
        for i in range(self.n):
            while p + 1 < n and ends[p + 1] <= T[i]: p += 1
            asof[i] = p
        self.h_asof = asof

    def atr1h(self, i):
        j = self.h_asof[i]; return self.h_atr[j] if j >= 0 else NAN

    def trend(self, i):
        j = self.h_asof[i]; return self.h_trend[j] if j >= 0 else 0

    def idx_after_hour(self, j):
        return bisect.bisect_left(self.T, self.h_end[j])

    # --- context
    def _vix(self):
        def ld(nm):
            ds, vs = [], []
            try:
                with open(os.path.join(self.ddir, f"{nm}_1d.csv")) as f:
                    r = csv.reader(f); next(r)
                    for row in r: ds.append(row[0][:10]); vs.append(float(row[4]))
            except Exception: pass
            return ds, vs
        self._vx = ld("VIX")

    def vix_before(self, lab):
        ds, vs = self._vx
        k = bisect.bisect_left(ds, lab) - 1
        return vs[k] if k >= 0 else NAN

    def _econ(self):
        self.econ = set()
        try:
            with open(os.path.join(self.ddir, "news", "events.csv")) as f:
                for row in csv.DictReader(f):
                    if row.get("impact") == "high": self.econ.add(row["date"])
        except Exception: pass

    # --- entry-time features (all known at/before the entry bar)
    def features(self, i, side, move_atr, ref_hi=None):
        """i = entry bar index. side +1/-1."""
        k = self.sess_of[i]; atrd = self.atrd_s[k]; lab = self.dlab[k]
        gap = (self.O[i] - self.pdc_s[k]) / atrd * side if not math.isnan(atrd) and not math.isnan(self.pdc_s[k]) else NAN
        p = i - 1; c = self.C[p]
        # overnight-extreme flag
        ovn = 0
        hm = self.HM[i]
        a0 = self.dfirst[k]
        if hm >= 570:   # NY: beyond the overnight (18:00 -> 09:29) range extreme in trade direction
            idx = [q for q in range(a0, i) if self.HM[q] < 570]
            if idx:
                hi = max(self.H[q] for q in idx); lo = min(self.L[q] for q in idx)
                ovn = int((side > 0 and c > hi) or (side < 0 and c < lo))
        else:           # Asia/London: beyond the prior session's high/low
            ph, pl = self.pdh_s[k], self.pdl_s[k]
            if not math.isnan(ph): ovn = int((side > 0 and c > ph) or (side < 0 and c < pl))
        edate = self.EDATE[i]
        return dict(move_atr=round(move_atr, 4) if not math.isnan(move_atr) else None,
                    gap=None if math.isnan(gap) else round(gap, 4),
                    vix=None if math.isnan(self.vix_before(lab)) else self.vix_before(lab),
                    dow=dt.date.fromisoformat(lab).weekday(), ovn_ext=ovn, econ=int(edate in self.econ))


# ----------------------------------------------------------------------------- Drive-T engine (port of drive_manage/lib2.manage, subset used)
def manage(M, i0, s, e, st, tmax, be=None, pyr=False, cost=1.45):
    """signed-space manager; plain stop / BE at +be*R / one pyramid unit. Returns dict (pts after cost)."""
    n = tmax - i0 + 1
    rng = range(i0, tmax + 2)
    if s > 0:
        so = [M.O[x] for x in rng]; sh = [M.H[x] for x in rng]; sl = [M.L[x] for x in rng]; sc = [M.C[x] for x in rng]
    else:
        so = [-M.O[x] for x in rng]; sh = [-M.L[x] for x in rng]; sl = [-M.H[x] for x in rng]; sc = [-M.C[x] for x in rng]
    hm = [M.HM[x] for x in rng if x < M.n]
    es = s * e; cur = s * st; R = es - cur
    legs = [[1.0, es]]; costs = cost; mfe = es; added = False
    reason = "eod"; jx = n - 1; xpx = None
    for k in range(n):
        o, h, l, c = so[k], sh[k], sl[k], sc[k]
        if l <= cur:
            xpx = min(o, cur) if k > 0 else cur; reason = "stop"; jx = k; break
        mfe = max(mfe, h)
        if be is not None and mfe - es >= be * R: cur = max(cur, es)
        if pyr and not added and k >= 2 and k + 1 < n and hm[k] >= 630 and (mfe - es) >= 1.0 * R:
            p = k - 1
            if sl[p] < sl[p - 1] and sl[p] < sl[k] and sl[p] > es:
                ae = so[k + 1]; nst = max(cur, sl[p] - 0.25)
                if ae > nst:
                    base_risk = max(0.0, es - nst) * sum(l_[0] for l_ in legs)
                    sz = min(1.0, max(0.0, (R - base_risk)) / (ae - nst))
                    if sz > 0.05:
                        legs.append([sz, ae]); costs += cost * sz; cur = nst; added = True
    if xpx is None:
        xpx = sc[n - 1]; jx = n - 1
    total = sum(l_[0] * (xpx - l_[1]) for l_ in legs) - costs
    return dict(pnl=total, j=i0 + jx, reason=reason, R=R, xpx=s * xpx, added=added)


def drive_signals(M, rules, fwd_from_idx=0):
    """Opening drive family at 09:30. Yields trade dicts (closed only)."""
    thr = rules["thr"]; kst = rules["stop_atr"]; skip_rev = rules.get("skip_rev", False)
    out = []
    nd = len(M.dlab)
    for k in range(nd):
        r = M.rth[k]
        if r is None or k <= 60: continue
        a = M.datr_s[k]
        if math.isnan(a): continue
        if M.HM[r[6]] != 600 or M.HM[r[5]] != 595: continue
        if M.dlast[k] == M.n - 1 and M.HM[r[-1]] != 955: continue       # session still in progress
        mv = M.C[r[5]] - M.O[r[0]]
        if abs(mv) < thr * a: continue
        s = 1 if mv > 0 else -1
        o0 = M.O[r[0]]; hi30 = max(M.H[x] for x in r[:6]); lo30 = min(M.L[x] for x in r[:6])
        if skip_rev:
            ext = (hi30 - o0) if s > 0 else (o0 - lo30)
            ret = ((hi30 - M.C[r[5]]) if s > 0 else (M.C[r[5]] - lo30)) / max(ext, 1e-9)
            if s * (M.C[r[5]] - M.C[r[2]]) < 0 or ret > rules.get("retr", 0.35): continue
        i = r[6]; e = M.O[i]
        if M.HM[i] >= 900: continue
        st = e - s * kst * a; R = abs(e - st)
        if R < 5: continue
        if M.dlab[k] < rules.get("_from_day", "0000"): continue
        m = manage(M, i, s, e, st, r[-1], be=rules.get("be_r"), pyr=rules.get("pyramid", False), cost=rules["cost_pts"])
        f = M.features(i, s, abs(mv) / a)
        out.append(dict(i=i, j=m["j"], side=s, entry=e, stop=st, exit=m["xpx"], pts=m["pnl"], stop_pts=R, why=m["reason"],
                        extra=int(m["added"]), feat=f, day=M.dlab[k]))
    return out


def window_signals(M, rules):
    """Asia-open follow: move over [w0,w1) ET, enter at w1 bar open, hold to xh bar close. (port of lib2.window_trades)"""
    w0, w1, xh, thr, kst = rules["w0"], rules["w1"], rules["xh"], rules["thr"], rules["stop_atr"]
    out = []
    for k in range(len(M.dlab)):
        if k <= 60: continue
        a = M.datr_s[k]
        if math.isnan(a): continue
        a0, b0 = M.dfirst[k], M.dlast[k]
        pos = {}
        for q in range(a0, b0 + 1):
            pos.setdefault(M.HM[q], q)
        i0, iw, ie, ix = pos.get(w0), pos.get(w1 - 5), pos.get(w1), pos.get(xh)
        if None in (i0, iw, ie, ix) or ix <= ie or ie - i0 > 400: continue
        if (iw - i0) * 5 > 600: continue
        if (M.T[iw] - M.T[i0]) != (w1 - 5 - w0) % 1440 * 60: continue
        mv = M.C[iw] - M.O[i0]
        if abs(mv) < thr * a: continue
        s = 1 if mv > 0 else -1
        e = M.O[ie]; st = e - s * kst * a
        if M.dlab[k] < rules.get("_from_day", "0000"): continue
        m = manage(M, ie, s, e, st, ix, cost=rules["cost_pts"])
        f = M.features(ie, s, abs(mv) / a)
        out.append(dict(i=ie, j=m["j"], side=s, entry=e, stop=st, exit=m["xpx"], pts=m["pnl"], stop_pts=abs(e - st), why=m["reason"],
                        extra=0, feat=f, day=M.dlab[k]))
    return out


# ----------------------------------------------------------------------------- breakout family (port of anatomy alib entries + numba _sim)
def sob_entries(M, rules):
    om = rules["open_min"]; k_ = rules["k"]; win = rules["win"]; out = []
    for d in range(len(M.dlab)):
        a0, b0 = M.dfirst[d], M.dlast[d]
        s = next((q for q in range(a0, b0 + 1) if M.HM[q] == om), None)
        if s is None: continue
        a = M.atr1h(s)
        if math.isnan(a) or a <= 0: continue
        op = M.O[s]
        for j in range(s, min(s + win, M.n - 2)):
            if M.HM[j + 1] == M.HM[j] or M.GAP[j + 1] > 900: break
            c = M.C[j]
            side = 1 if c > op + k_ * a else (-1 if c < op - k_ * a else 0)
            if side:
                out.append(dict(i=j + 1, side=side, sp=rules["stop_atr1h"] * a, trail=rules["trail_atr1h"] * a, lvl=op + side * k_ * a,
                                move=abs(c - op) / a)); break
    return out


def nr7_entries(M, rules):
    W = rules["W"]; n = len(M.h_c); rng = M.h_rng; out = []
    S = [False] * n
    for j in range(6, n):
        S[j] = rng[j] <= min(rng[j - 6:j + 1]) + 1e-9
    for j in range(n):
        if not S[j] or j + W + 1 >= n: continue
        for kk in range(j + 1, j + W + 1):
            side = 1 if M.h_c[kk] > M.h_h[j] else (-1 if M.h_c[kk] < M.h_l[j] else 0)
            if side:
                i = M.idx_after_hour(kk)
                if i >= M.n - 3: break
                if rules.get("trend", 1) and side != M.trend(i): break
                at = M.h_atr[kk]
                out.append(dict(i=i, side=side, sp=rules["stop_atr1h"] * at, trail=rules["trail_atr1h"] * at,
                                lvl=(M.h_h[j] if side == 1 else M.h_l[j]),
                                move=abs(M.h_c[kk] - (M.h_h[j] if side == 1 else M.h_l[j])) / at))
                break
    return out


def lonny_entries(M, rules):
    buf = rules["buf"]; out = []
    for d in range(len(M.dlab)):
        a0, b0 = M.dfirst[d], M.dlast[d]
        rg = [q for q in range(a0, b0 + 1) if 180 <= M.HM[q] < 570]
        win = [q for q in range(a0, b0 + 1) if 570 <= M.HM[q] < 720]
        if len(rg) < 12 or not win: continue
        RH = max(M.H[q] for q in rg); RL = min(M.L[q] for q in rg)
        for i in win:
            a = M.atr1h(i)
            if math.isnan(a) or i + 1 >= M.n or M.HM[i + 1] == M.HM[i]: continue
            c = M.C[i]
            side = 1 if c > RH + buf * a else (-1 if c < RL - buf * a else 0)
            if side:
                if rules.get("trend", 1) and side != M.trend(i + 1): break
                out.append(dict(i=i + 1, side=side, sp=rules["stop_atr1h"] * a, trail=rules["trail_atr1h"] * a,
                                lvl=(RH if side == 1 else RL), move=abs(c - (RH if side == 1 else RL)) / a)); break
    return out


def filt_ok(M, e, flt):
    """entry filters (point in time). flt: dict of simple rules."""
    if not flt: return True
    i = e["i"]; side = e["side"]; k = M.sess_of[i]
    mn = M.HM[i]
    if "tso_lt" in flt:
        tso = (mn - 1080 if mn >= 1080 else (mn - 570 if mn >= 570 else (mn - 180 if mn >= 180 else mn + 360))) / 60.0
        if not tso < flt["tso_lt"]: return False
    if "room_pd_lt" in flt:
        atrd = M.atrd_s[k]; c = M.C[i - 1]
        ahead = (M.pdh_s[k] - c) if side == 1 else (c - M.pdl_s[k])
        room = ahead / atrd if not math.isnan(atrd) else NAN
        if not room < flt["room_pd_lt"]: return False        # NaN -> False (as pandas)
    if "gap_ge" in flt:
        atrd = M.atrd_s[k]
        g = (M.O[i] - M.pdc_s[k]) / atrd * side if not math.isnan(atrd) else NAN
        if not g >= flt["gap_ge"]: return False
    if "rngpct_lt" in flt:
        if not M.rngpct_s[k] < flt["rngpct_lt"]: return False
    return True


def trail_sim(M, ents, slip_in, slip_out, comm):
    """one position at a time per strategy; chandelier-style trail from the best price (numba _sim port)."""
    ents = sorted(ents, key=lambda e: e["i"]); out = []; busy = -1; n = M.n
    for e in ents:
        i = e["i"]
        if i <= busy or i >= n - 2: continue
        mn = M.HM[i]
        if not (mn >= 1080 or mn < 15 * 60 + 50): continue
        side = e["side"]; sp = e["sp"]; tr = e["trail"]
        ent = M.O[i] + side * slip_in; stop = ent - side * sp; best = ent
        j = i; ex = 0.0; why = ""; open_ = False
        while True:
            h, l, o, c = M.H[j], M.L[j], M.O[j], M.C[j]
            if side == 1:
                if l <= stop: ex = min(o, stop) - slip_out; why = "stop"; break
            else:
                if h >= stop: ex = max(o, stop) + slip_out; why = "stop"; break
            mj = M.HM[j]
            real_end = (mj == 955 or (j + 1 < n and (M.GAP[j + 1] > 900 or 960 <= M.HM[j + 1] < 1080)))
            if real_end or j >= n - 2:
                ex = c - side * slip_out; why = "session_end"
                if not real_end: open_ = True          # forced only by the end of the data: trade not closed yet
                break
            if tr > 0:
                if side == 1:
                    if h > best: best = h
                    if best - tr > stop: stop = best - tr
                else:
                    if l < best: best = l
                    if best + tr < stop: stop = best + tr
            j += 1
        busy = j
        if open_: continue
        pts = side * (ex - ent)
        out.append(dict(i=i, j=j, side=side, entry=ent, stop=ent - side * sp, exit=ex, pts=pts, stop_pts=sp, why=why, extra=0,
                        pnl_usd=pts * PV - comm, day=M.dlab[M.sess_of[i]], move=e.get("move", NAN)))
    return out


# ----------------------------------------------------------------------------- run a registered strategy
def run_strategy(M, sid, spec, reg, from_day="0000"):
    rules = dict(spec["rules"]); kind = rules["engine"]; costs = reg["costs"]
    rows = []
    if kind in ("drive", "window"):
        rules["cost_pts"] = costs["drive_rt_pts"]; rules["_from_day"] = from_day
        sig = drive_signals(M, rules) if kind == "drive" else window_signals(M, rules)
        for t in sig:
            rows.append(dict(i=t["i"], j=t["j"], side=t["side"], entry=t["entry"], stop=t["stop"], exit=t["exit"], pts=t["pts"],
                             stop_pts=t["stop_pts"], why=t["why"], usd=t["pts"] * PV, feat=t["feat"], day=t["day"], pyramid=t["extra"]))
    else:
        ents = {"sob": sob_entries, "nr7": nr7_entries, "lonny": lonny_entries}[kind](M, rules)
        ents = [e for e in ents if M.dlab[M.sess_of[e["i"]]] >= from_day and filt_ok(M, e, rules.get("filter"))]
        for t in trail_sim(M, ents, costs["slip_in_pts"], costs["slip_out_pts"], costs["commission_usd"]):
            f = M.features(t["i"], t["side"], t["move"])
            rows.append(dict(i=t["i"], j=t["j"], side=t["side"], entry=t["entry"], stop=t["stop"], exit=t["exit"], pts=t["pts"],
                             stop_pts=t["stop_pts"], why=t["why"], usd=t["pnl_usd"], feat=f, day=t["day"], pyramid=0))
    out = []
    for r in rows:
        risk_usd = r["stop_pts"] * PV
        out.append(dict(id=f"{sid}|{M.T[r['i']]}", strat=sid, ver=reg["version"], day=r["day"],
                        side="long" if r["side"] > 0 else "short", t_in=M.T[r["i"]], t_out=M.T[r["j"]] + 300,
                        entry=round(r["entry"], 2), stop=round(r["stop"], 2), exit=round(r["exit"], 2), why=r["why"],
                        pyramid=r["pyramid"], stop_pts=round(r["stop_pts"], 2), usd_micro=round(r["usd"], 2),
                        R=round(r["usd"] / risk_usd, 3) if risk_usd else None, feat=r["feat"]))
    out.sort(key=lambda x: x["t_in"])
    return out


# ----------------------------------------------------------------------------- ledger
def read_ledger(path):
    rows = []
    if os.path.exists(path):
        for ln in open(path):
            ln = ln.strip()
            if ln:
                try: rows.append(json.loads(ln))
                except Exception: pass
    return rows


def append_ledger(path, new_rows):
    if not new_rows: return 0
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a") as f:
        for r in new_rows: f.write(json.dumps(r, separators=(",", ":")) + "\n")
    return len(new_rows)


def daily(ledger_path=None, ddir=None, reg=None, quiet=False, from_day=None):
    reg = reg or load_registry()
    ledger_path = ledger_path or os.path.join(OUT, "ledger.jsonl")
    M = Mkt(ddir)
    have = {r["id"] for r in read_ledger(ledger_path)}
    from_day = from_day or reg["forward_start_day"]
    last_bar = dt.datetime.fromtimestamp(M.T[-1], ET).strftime("%Y-%m-%d %H:%M ET")
    tot = 0; per = {}
    new = []
    for sid, spec in reg["strategies"].items():
        rows = [r for r in run_strategy(M, sid, spec, reg, from_day=from_day) if r["id"] not in have]
        per[sid] = len(rows); new += rows
    new.sort(key=lambda r: (r["t_out"], r["id"]))
    tot = append_ledger(ledger_path, new)
    if not quiet:
        print(f"[shadow] data through {last_bar}; forward_start {from_day}; appended {tot} closed trade(s): {per}")
    state = dict(last_run_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), data_through=last_bar,
                 appended=tot, registry_version=reg["version"])
    try:
        os.makedirs(os.path.dirname(os.path.abspath(ledger_path)), exist_ok=True)
        json.dump(state, open(os.path.join(os.path.dirname(ledger_path), "state.json"), "w"), indent=1)
    except Exception: pass
    return tot


# ----------------------------------------------------------------------------- replay self-test
def read_ref(path):
    d = {}
    with open(path) as f:
        for row in csv.DictReader(f):
            d[int(float(row["t_in"]))] = (float(row["pnl_usd"]), int(float(row["t_out"])))
    return d


def replay(reg=None, ddir=None, since="2026-01-01", verbose=True):
    """Regenerate 2026 YTD for every strategy and compare with reference/<id>.csv (backtest lists). Returns (ok, table)."""
    reg = reg or load_registry()
    M = Mkt(ddir)
    t0 = int(dt.datetime.fromisoformat(since).replace(tzinfo=dt.timezone.utc).timestamp())
    res = []; ok_all = True
    for sid, spec in reg["strategies"].items():
        mine = {r["t_in"]: (r["usd_micro"], r["t_out"]) for r in run_strategy(M, sid, spec, reg, from_day=since)}
        refp = os.path.join(HERE, "reference", f"{sid}.csv")
        ref = {k: v for k, v in read_ref(refp).items() if k >= t0}
        common = [k for k in mine if k in ref]
        bad = [k for k in common if abs(mine[k][0] - ref[k][0]) > 0.06 or mine[k][1] != ref[k][1]]
        only_m = [k for k in mine if k not in ref]; only_r = [k for k in ref if k not in mine]
        # the reference may stop earlier than the data (its last day); ignore reference-missing trades after its last t_in
        rmax = max(ref) if ref else 0
        only_m = [k for k in only_m if k <= rmax]
        tol = spec.get("replay_tol", 0)       # allowed unmatched trades (documented per strategy)
        good = (len(bad) + len(only_m) + len(only_r)) <= tol
        ok_all &= good
        res.append((sid, len(ref), len(mine), len(common) - len(bad), len(bad), len(only_m), len(only_r), good,
                    sum(v[0] for v in mine.values()), sum(v[0] for v in ref.values())))
    if verbose:
        print(f"{'strategy':14s} {'ref':>4s} {'mine':>5s} {'match':>5s} {'diff$':>5s} {'onlyMine':>8s} {'onlyRef':>7s} {'net$ mine':>10s} {'net$ ref':>9s}  ok")
        for r in res:
            print(f"{r[0]:14s} {r[1]:4d} {r[2]:5d} {r[3]:5d} {r[4]:5d} {r[5]:8d} {r[6]:7d} {r[8]:10.0f} {r[9]:9.0f}  {'OK' if r[7] else 'FAIL'}")
        print("REPLAY", "PASS" if ok_all else "FAIL")
    return ok_all, res


def main(argv):
    if "--replay" in argv:
        ok, _ = replay(); return 0 if ok else 1
    if "--status" in argv:
        reg = load_registry(); lp = os.path.join(OUT, "ledger.jsonl"); L = read_ledger(lp)
        print(f"registry v{reg['version']} frozen {reg['frozen']} forward_start {reg['forward_start_day']}; ledger rows {len(L)}; data {data_dir()}")
        return 0
    daily(); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
