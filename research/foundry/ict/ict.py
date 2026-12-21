"""Foundry lane ICT (day-1221-f-ict): the 10 pre-registered ICT / smart-money models (PREREG.md, commit 7bd18bf6).

Paper research only. Signals are built on the version's own bars (5m or 1m) and simulated with tools/quant/harness.simulate
(the 1m arrays are injected under the key "NQ1M"; the harness file is not edited).

    python -X utf8 research/foundry/ict/ict.py            # 5m 2021-26 + ES + 1m 2026 (+ 1m 2021-25 if data/ltf/NQNT_1m.csv exists)
    python -X utf8 research/foundry/ict/ict.py --only1m   # re-run just the 1m versions (after tools/nt_hist_1m.py build)
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

TICK = 0.25
RISK = 250.0
MAXQ = 40.0
MAXSTOP = 125.0
EOD = 955
N_VARIANTS = 60
NT1M = os.path.join(ROOT, "data", "ltf", "NQNT_1m.csv")


# ============================================================================================ bars
class Bars:
    def __init__(self, df: pd.DataFrame, tf: int):
        self.tf = tf
        self.T = df["t"].to_numpy(np.int64)
        self.O, self.H, self.L, self.C = (df[c].to_numpy(float) for c in ("open", "high", "low", "close"))
        self.MOD = df["mod"].to_numpy(np.int64)
        self.DAY = df["day"].values.astype("datetime64[D]").astype(np.int64)
        self.SEG = df["seg"].to_numpy(np.int64)
        self.n = len(self.T)
        ch = np.flatnonzero(np.diff(self.DAY)) + 1
        st = np.r_[0, ch]
        en = np.r_[ch, self.n]
        self.days = list(zip(self.DAY[st], st, en))
        self._sw = {}

    def swings(self, n):
        """sorted swing-high and swing-low indices (strict fractal n); a swing k is known at the close of bar k+n."""
        if n not in self._sw:
            Hh, L = self.H, self.L
            N = self.n
            sh = np.ones(N, bool)
            sl = np.ones(N, bool)
            for s in range(1, n + 1):
                sh[s:] &= Hh[s:] > Hh[:-s]
                sh[:-s] &= Hh[:-s] > Hh[s:]
                sl[s:] &= L[s:] < L[:-s]
                sl[:-s] &= L[:-s] < L[s:]
            sh[:n] = sh[N - n:] = False
            sl[:n] = sl[N - n:] = False
            self._sw[n] = (np.flatnonzero(sh).tolist(), np.flatnonzero(sl).tolist())
        return self._sw[n]

    def win(self, a, z, mod_a, mod_z):
        """indices in [a, z) whose bar starts in [mod_a, mod_z) (minutes of day, mod_z may be <= 1440)."""
        m = self.MOD[a:z]
        return a + np.flatnonzero((m >= mod_a) & (m < mod_z))


def last_conf(sw, k_lt, j_close, n):
    """most recent swing index k < k_lt whose confirmation bar k+n <= j_close; None if none."""
    p = bisect.bisect_left(sw, k_lt) - 1
    while p >= 0:
        if sw[p] + n <= j_close:
            return sw[p]
        p -= 1
    return None


# ============================================================================================ signal builders
def mk_market(B, k, d, stop):
    i = k + 1
    if i >= B.n or B.DAY[i] != B.DAY[k] or B.MOD[i] >= EOD and B.MOD[i] < 18 * 60:
        return None
    ref = B.O[i]
    risk = (ref - stop) * d
    if risk <= 0 or risk > MAXSTOP:
        return None
    return {"time": int(B.T[k] + B.tf), "side": d, "stop": stop, "target": ref + d * 2 * risk,
            "qty": min(RISK / (risk * 2.0), MAXQ)}


def mk_limit(B, k, d, lim, stop, until):
    risk = (lim - stop) * d
    if risk <= 0 or risk > MAXSTOP:
        return None
    return {"time": int(B.T[k] + B.tf), "side": d, "stop": stop, "target": lim + d * 2 * risk, "limit": lim,
            "limit_until": int(until), "qty": min(RISK / (risk * 2.0), MAXQ)}


def _mid_epoch(B, k, mod):
    """epoch of clock minute `mod` on the calendar date of bar k (mod < 18:00 -> same calendar day as an RTH bar)."""
    return int(B.T[k] - (B.MOD[k] - mod) * 60)


def mss_setup(B, idx, n, levels_hi, levels_lo, max_min=60, entry="market", need_unswept_swing=False):
    """Generic raid -> MSS engine over bar indices idx (chronological, one window of one day).
    levels_hi(j) / levels_lo(j): the buy-/sell-side level to sweep at bar j (None = none). On a sweep: extreme tracking,
    MSS = close beyond the latest confirmed opposite swing formed before the extreme, within max_min minutes of the sweep.
    entry 'market' -> market signal; 'fvg' -> newest FVG (MSS direction) formed between the sweep bar and the MSS bar,
    limit valid 60 min after the MSS. Returns the first signal or None."""
    SH, SL = B.swings(n)
    Hh, L, C, T = B.H, B.L, B.C, B.T
    act = {1: None, -1: None}    # side -> [sweep_j, ext, ext_i]
    for j in idx:
        for d in (-1, 1):        # d = trade side: -1 short after a buy-side sweep
            a = act[d]
            if a is not None:
                if T[j] - T[a[0]] > max_min * 60:
                    act[d] = a = None
            if a is None:
                lvl = levels_hi(j) if d == -1 else levels_lo(j)
                if lvl is not None and ((d == -1 and Hh[j] > lvl) or (d == 1 and L[j] < lvl)):
                    act[d] = a = [j, Hh[j] if d == -1 else L[j], j]
                    continue      # the sweep bar itself cannot be the MSS bar (needs a later close)
            if a is None:
                continue
            if d == -1 and Hh[j] > a[1]:
                a[1], a[2] = Hh[j], j
            if d == 1 and L[j] < a[1]:
                a[1], a[2] = L[j], j
            opp = SL if d == -1 else SH
            k = last_conf(opp, a[2], j - 1, n)
            if k is None:
                continue
            ref = L[k] if d == -1 else Hh[k]
            if (d == -1 and C[j] < ref) or (d == 1 and C[j] > ref):
                stop = a[1] + TICK if d == -1 else a[1] - TICK
                if entry == "market":
                    s = mk_market(B, j, d, stop)
                else:
                    s = None
                    for q in range(j, a[0] + 1, -1):
                        if d == -1 and Hh[q] < L[q - 2]:
                            s = mk_limit(B, j, d, Hh[q], stop, T[j] + B.tf + 3600)
                            break
                        if d == 1 and L[q] > Hh[q - 2]:
                            s = mk_limit(B, j, d, L[q], stop, T[j] + B.tf + 3600)
                            break
                act[d] = None
                if s is not None:
                    return s
    return None


def prior_day_hl(B):
    """trading day -> (high, low) of the prior trading day (full 18:00-17:00)."""
    out, prev = {}, None
    for day, a, z in B.days:
        if prev is not None:
            out[day] = prev
        prev = (B.H[a:z].max(), B.L[a:z].min())
    return out


def rng(B, a, z, m0, m1):
    w = B.win(a, z, m0, m1)
    if len(w) == 0:
        return None
    return B.H[w].max(), B.L[w].min(), w


# --------------------------------------------------------------------------------------------- S1 Silver Bullet
def s1_silver_bullet(B, n=2, **_):
    SH, SL = B.swings(n)
    out = []
    for day, a, z in B.days:
        w = B.win(a, z, 600, 660)
        if len(w) == 0:
            continue
        w0 = B.win(a, z, 510, 660)
        first830 = w0[0]
        until = _mid_epoch(B, w[0], 660)
        swept = {1: None, -1: None}   # trade side -> sweep bar
        done = False
        for j in w:
            if B.MOD[j] * 60 + B.tf > 660 * 60:
                break
            for d in (-1, 1):
                s0 = swept[d]
                if s0 is not None and j - 2 >= s0:
                    fvg = (B.H[j] < B.L[j - 2]) if d == -1 else (B.L[j] > B.H[j - 2])
                    if fvg:      # the first FVG after the sweep: take it (or nothing) and stop for the day
                        if d == -1:
                            sig = mk_limit(B, j, d, B.H[j], B.H[s0:j + 1].max() + TICK, until)
                        else:
                            sig = mk_limit(B, j, d, B.L[j], B.L[s0:j + 1].min() - TICK, until)
                        if sig is not None:
                            out.append(sig)
                        done = True
                        break
            if done:
                break
            for d in (-1, 1):
                if swept[d] is not None:
                    continue
                sw = SH if d == -1 else SL
                for k in sw[bisect.bisect_left(sw, first830):]:
                    if k + n > j - 1:
                        break
                    lvl = B.H[k] if d == -1 else B.L[k]
                    if j > k + 1 and ((d == -1 and B.H[k + 1:j].max() > lvl) or (d == 1 and B.L[k + 1:j].min() < lvl)):
                        continue
                    if (d == -1 and B.H[j] > lvl) or (d == 1 and B.L[j] < lvl):
                        swept[d] = j
                        break
    return out


# --------------------------------------------------------------------------------------------- S2 ICT 2022
def s2_ict2022(B, n=2, **_):
    SH, SL = B.swings(n)
    out = []
    for day, a, z in B.days:
        for m0, m1 in ((120, 300), (510, 660)):
            w = B.win(a, z, m0, m1)
            if len(w) < 3:
                continue
            ext_w = np.arange(w[0], min(z, w[-1] + 1 + 3600 // B.tf))

            def hi(j, w=w):
                if j > w[-1]:
                    return None
                k = last_conf(SH, j, j - 1, n)
                if k is None or (j > k + 1 and B.H[k + 1:j].max() > B.H[k]):
                    return None
                return B.H[k]

            def lo(j, w=w):
                if j > w[-1]:
                    return None
                k = last_conf(SL, j, j - 1, n)
                if k is None or (j > k + 1 and B.L[k + 1:j].min() < B.L[k]):
                    return None
                return B.L[k]
            s = mss_setup(B, ext_w, n, hi, lo, 60, entry="fvg")
            if s is not None:
                out.append(s)
                break
    return out


# --------------------------------------------------------------------------------------------- S3 Judas NY open
def s3_judas(B, deadline=600, **_):
    out = []
    for day, a, z in B.days:
        pre = rng(B, a, z, 510, 570)
        w = B.win(a, z, 570, deadline)
        if pre is None or len(w) == 0 or B.MOD[w[0]] != 570:
            continue
        ph, pl, _ = pre
        O0 = B.O[w[0]]
        took = {1: False, -1: False}
        for j in w:
            if B.MOD[j] * 60 + B.tf > deadline * 60:
                break
            if B.H[j] > ph:
                took[-1] = True
            if B.L[j] < pl:
                took[1] = True
            s = None
            if took[-1] and B.C[j] < O0:
                s = mk_market(B, j, -1, B.H[w[0]:j + 1].max() + TICK)
            elif took[1] and B.C[j] > O0:
                s = mk_market(B, j, 1, B.L[w[0]:j + 1].min() - TICK)
            if took[-1] and B.C[j] < O0 or took[1] and B.C[j] > O0:
                if s is not None:
                    out.append(s)
                break
    return out


# --------------------------------------------------------------------------------------------- S4 Power of Three / AMD
def s4_po3(B, deadline=660, **_):
    out = []
    for day, a, z in B.days:
        asia = rng(B, a, z, 1200, 1440)
        mid = B.win(a, z, 0, 1)
        lon = rng(B, a, z, 120, 300)
        if asia is None or lon is None or len(mid) == 0:
            continue
        M = B.O[mid[0]]
        ah, al, _ = asia
        lh, ll, _ = lon
        th, tl = lh > ah, ll < al
        if th == tl:
            continue
        d = 1 if tl else -1
        for j in B.win(a, z, 510, deadline):
            if B.MOD[j] * 60 + B.tf > deadline * 60:
                break
            if (d == 1 and B.C[j] > M) or (d == -1 and B.C[j] < M):
                s = mk_market(B, j, d, ll - TICK if d == 1 else lh + TICK)
                if s is not None:
                    out.append(s)
                break
    return out


# --------------------------------------------------------------------------------------------- S5 London KZ / S10 NY AM
def _raid_mss(B, n, box, window):
    out = []
    for day, a, z in B.days:
        r = rng(B, a, z, *box)
        w = B.win(a, z, *window)
        if r is None or len(w) == 0:
            continue
        bh, bl, _ = r
        ext_w = np.arange(w[0], min(z, w[-1] + 1 + 3600 // B.tf))
        last = w[-1]
        st = {"hi": False, "lo": False}

        def hi(j):
            if j > last or st["hi"]:
                return None
            if B.H[j] > bh:
                st["hi"] = True        # the first sweep of the box high only
            return bh

        def lo(j):
            if j > last or st["lo"]:
                return None
            if B.L[j] < bl:
                st["lo"] = True
            return bl
        s = mss_setup(B, ext_w, n, hi, lo, 60, entry="market")
        if s is not None:
            out.append(s)
    return out


def s5_london_kz(B, n=2, **_):
    return _raid_mss(B, n, (1200, 1440), (120, 300))


def s10_nyam(B, n=2, **_):
    return _raid_mss(B, n, (120, 300), (570, 660))


# --------------------------------------------------------------------------------------------- S6 SMT NQ vs ES
def s6_smt(B, N=30, E=None, **_):
    if E is None:
        return []
    pos = pd.Series(np.arange(E.n), index=E.T)
    out = []
    for day, a, z in B.days:
        got = None
        for m0, m1 in ((120, 300), (510, 660)):
            w = B.win(a, z, m0, m1)
            if len(w) < 2:
                continue
            ei = pos.reindex(B.T[w]).to_numpy()
            nh = nl = eh = el = None
            act = {}
            for t_, j in enumerate(w):
                e = ei[t_]
                if np.isnan(e):
                    continue
                e = int(e)
                if nh is not None:
                    # new SMTs
                    if -1 not in act and ((B.H[j] > nh and E.H[e] <= eh) or (E.H[e] > eh and B.H[j] <= nh)):
                        act[-1] = (j, nh)
                    if 1 not in act and ((B.L[j] < nl and E.L[e] >= el) or (E.L[e] < el and B.L[j] >= nl)):
                        act[1] = (j, nl)
                    for d in list(act):
                        j0, ref = act[d]
                        if B.T[j] - B.T[j0] > N * 60:
                            del act[d]
                            continue
                        if (d == -1 and B.C[j] < ref) or (d == 1 and B.C[j] > ref):
                            stop = B.H[j0:j + 1].max() + TICK if d == -1 else B.L[j0:j + 1].min() - TICK
                            got = mk_market(B, j, d, stop)
                            del act[d]
                            if got is not None:
                                break
                    if got is not None:
                        break
                nh = B.H[j] if nh is None else max(nh, B.H[j])
                nl = B.L[j] if nl is None else min(nl, B.L[j])
                eh = E.H[e] if eh is None else max(eh, E.H[e])
                el = E.L[e] if el is None else min(el, E.L[e])
            if got is not None:
                out.append(got)
                break
    return out


# --------------------------------------------------------------------------------------------- S7 CISD
def s7_cisd(B, N=30, **_):
    pdh = prior_day_hl(B)
    out = []
    for day, a, z in B.days:
        if day not in pdh:
            continue
        PH, PL = pdh[day]
        asia = rng(B, a, z, 1200, 1440)
        lon = rng(B, a, z, 120, 300)
        got = None
        for m0, m1 in ((120, 300), (510, 660)):
            w = B.win(a, z, m0, m1)
            if len(w) == 0:
                continue
            lv = [("pd", PH, PL, a)]
            if asia is not None:
                lv.append(("asia", asia[0], asia[1], asia[2][-1] + 1))
            if m0 == 510 and lon is not None:
                lv.append(("lon", lon[0], lon[1], lon[2][-1] + 1))
            act = {}
            for j in w:
                for d in (-1, 1):
                    if d not in act:
                        for _, hh, ll, since in lv:
                            if since >= j:
                                continue
                            lvl = hh if d == -1 else ll
                            prev_ok = (B.H[since:j].max() <= lvl) if d == -1 else (B.L[since:j].min() >= lvl)
                            if prev_ok and ((d == -1 and B.H[j] > lvl) or (d == 1 and B.L[j] < lvl)):
                                act[d] = [j, B.H[j] if d == -1 else B.L[j], j]
                                break
                        continue
                    s0, ext, ei = act[d]
                    if B.T[j] - B.T[s0] > N * 60:
                        del act[d]
                        continue
                    if d == -1 and B.H[j] > ext:
                        act[d][1:] = [B.H[j], j]
                        continue
                    if d == 1 and B.L[j] < ext:
                        act[d][1:] = [B.L[j], j]
                        continue
                    # delivery series: consecutive same-direction closes ending at the latest such bar <= extreme bar
                    q = ei
                    up = (lambda i: B.C[i] > B.O[i]) if d == -1 else (lambda i: B.C[i] < B.O[i])
                    while q > a and not up(q):
                        q -= 1
                    if not up(q):
                        continue
                    while q - 1 >= a and up(q - 1):
                        q -= 1
                    lvl = B.O[q]
                    if (d == -1 and B.C[j] < lvl) or (d == 1 and B.C[j] > lvl):
                        got = mk_market(B, j, d, ext + TICK if d == -1 else ext - TICK)
                        del act[d]
                        if got is not None:
                            break
                if got is not None:
                    break
            if got is not None:
                out.append(got)
                break
    return out


# --------------------------------------------------------------------------------------------- S8 Turtle Soup (Raschke)
def s8_turtle(B, look=20, **_):
    rows = []
    for day, a, z in B.days:
        r = rng(B, a, z, 570, 960)
        rows.append((day, a, z, r[0] if r else np.nan, r[1] if r else np.nan))
    out = []
    for i in range(look, len(rows)):
        day, a, z, _, _ = rows[i]
        prev = rows[i - look:i]
        hs = np.array([p[3] for p in prev])
        ls = np.array([p[4] for p in prev])
        if np.isnan(hs).any():
            continue
        lv = {}
        kl = int(np.argmin(ls))
        if kl <= look - 4:          # made at least 4 sessions before today
            lv[1] = ls[kl]
        kh = int(np.argmax(hs))
        if kh <= look - 4:
            lv[-1] = hs[kh]
        if not lv:
            continue
        w = B.win(a, z, 570, 900)
        if len(w) == 0:
            continue
        broke = {}
        got = None
        for j in w:
            for d, L0 in lv.items():
                if d not in broke:
                    if (d == 1 and B.L[j] < L0) or (d == -1 and B.H[j] > L0):
                        broke[d] = j
                    continue
                if (d == 1 and B.H[j] >= L0) or (d == -1 and B.L[j] <= L0):
                    ref = max(L0, B.O[j]) if d == 1 else min(L0, B.O[j])
                    stop = B.L[w[0]:j + 1].min() - TICK if d == 1 else B.H[w[0]:j + 1].max() + TICK
                    risk = (ref - stop) * d
                    lv = {}
                    if 0 < risk <= MAXSTOP:
                        got = {"time": int(B.T[j]), "side": d, "stop": stop, "target": ref + d * 2 * risk,
                               "qty": min(RISK / (risk * 2.0), MAXQ), "stop_entry": ref}
                    break
            if not lv or got is not None:
                break
        if got is not None:
            out.append(got)
    return out


# --------------------------------------------------------------------------------------------- S9 ICT Turtle Soup PDH/PDL
def s9_ts_pdhl(B, N=30, **_):
    pdh = prior_day_hl(B)
    out = []
    for day, a, z in B.days:
        if day not in pdh:
            continue
        PH, PL = pdh[day]
        w = B.win(a, z, 510, 720)
        if len(w) == 0:
            continue
        act = {}
        dead = set()
        got = None
        for j in w:
            for d, lvl in ((-1, PH), (1, PL)):
                if d in dead:
                    continue
                if d not in act:
                    pre_ok = (B.H[a:j].max() <= lvl) if d == -1 else (B.L[a:j].min() >= lvl)
                    if not pre_ok:
                        dead.add(d)
                        continue
                    if (d == -1 and B.H[j] > lvl) or (d == 1 and B.L[j] < lvl):
                        act[d] = j
                    else:
                        continue
                j0 = act[d]
                if B.T[j] - B.T[j0] > N * 60:
                    dead.add(d)
                    continue
                if (d == -1 and B.C[j] < lvl) or (d == 1 and B.C[j] > lvl):
                    stop = B.H[j0:j + 1].max() + TICK if d == -1 else B.L[j0:j + 1].min() - TICK
                    got = mk_market(B, j, d, stop)
                    dead.add(d)
                    if got is not None:
                        break
            if got is not None:
                break
        if got is not None:
            out.append(got)
    return out


STRATS = {
    "S1": ("ICT Silver Bullet (NY AM 10-11)", s1_silver_bullet, "n", 2, (1, 3),
           "ICT (M. J. Huddleston), 'The ICT Silver Bullet' (YouTube/X 2023)"),
    "S2": ("ICT 2022 Mentorship model", s2_ict2022, "n", 2, (1, 3), "ICT Mentorship 2022 (YouTube, episodes 2-12)"),
    "S3": ("Judas swing at the NY open", s3_judas, "deadline", 600, (585, 615), "ICT Mentorship 2016-17, 'Judas Swing'"),
    "S4": ("Power of Three / AMD", s4_po3, "deadline", 660, (630, 690), "ICT 'Power of Three' (accumulation-manipulation-distribution)"),
    "S5": ("London killzone reversal", s5_london_kz, "n", 2, (1, 3), "ICT killzones (London open 02:00-05:00 NY)"),
    "S6": ("SMT divergence NQ vs ES", s6_smt, "N", 30, (15, 60), "ICT 'SMT divergence' (ES vs NQ)"),
    "S7": ("CISD after a key-level sweep", s7_cisd, "N", 30, (15, 60), "ICT 2023-24 lectures, 'Change in State of Delivery'"),
    "S8": ("Turtle Soup (Raschke)", s8_turtle, "look", 20, (15, 25), "L. B. Raschke & L. Connors, 'Street Smarts' (1995), Turtle Soup"),
    "S9": ("ICT Turtle Soup at PDH/PDL", s9_ts_pdhl, "N", 30, (15, 60), "ICT Mentorship, 'Turtle Soup' (false break of old highs/lows)"),
    "S10": ("NY AM session reversal (London H/L raid)", s10_nyam, "n", 2, (1, 3), "ICT Mentorship 2022, NY AM reversal of the London high/low"),
}
