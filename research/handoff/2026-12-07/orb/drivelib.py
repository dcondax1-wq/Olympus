"""Drive-T research engine for the 2026-12-07 honest re-test (paper / research only; no live code touched).

Uses the frozen paper-shadow market loader (tools/shadow/shadow.py: Mkt) so a rule found here replays bar-for-bar in the
shadow. drive() = shadow.drive_signals + extra research knobs (skip components, tier, entry bar, side override for
placebos) and MAE tracking for the prop-account replay. 1 MNQ micro, costs 1.45 NQ pts round trip ($2.90: $1.90
commission + ~2 ticks slippage), stop-first when a bar touches both.
"""
from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "shadow"))
import shadow as sh  # noqa: E402

PV = 2.0
COST = 1.45
_M = None


def mkt():
    global _M
    if _M is None:
        _M = sh.Mkt(os.environ.get("SHADOW_DATA") or os.path.join(ROOT, "data"))
    return _M


def manage(M, i0, s, e, st, tmax, be=None, pyr=False, cost=COST):
    """shadow.manage + MAE (worst open $ per base micro incl. the pyramid leg). Returns dict(pts, j, why, mae_pts, added)."""
    n = tmax - i0 + 1
    rng = range(i0, min(tmax + 2, M.n))
    if s > 0:
        so = [M.O[x] for x in rng]; sh_ = [M.H[x] for x in rng]; sl = [M.L[x] for x in rng]; sc = [M.C[x] for x in rng]
    else:
        so = [-M.O[x] for x in rng]; sh_ = [-M.L[x] for x in rng]; sl = [-M.H[x] for x in rng]; sc = [-M.C[x] for x in rng]
    hm = [M.HM[x] for x in rng]
    es = s * e; cur = s * st; R = es - cur
    legs = [[1.0, es]]; costs = cost; mfe = es; added = False; mae = 0.0
    why = "eod"; jx = n - 1; xpx = None
    for k in range(n):
        o, h, l, c = so[k], sh_[k], sl[k], sc[k]
        if l <= cur:
            xpx = min(o, cur) if k > 0 else cur; why = "stop"; jx = k
            mae = min(mae, sum(g[0] * (xpx - g[1]) for g in legs)); break
        mae = min(mae, sum(g[0] * (l - g[1]) for g in legs))
        mfe = max(mfe, h)
        if be is not None and mfe - es >= be * R: cur = max(cur, es)
        if pyr and not added and k >= 2 and k + 1 < n and hm[k] >= 630 and (mfe - es) >= 1.0 * R:
            p = k - 1
            if sl[p] < sl[p - 1] and sl[p] < sl[k] and sl[p] > es:
                ae = so[k + 1]; nst = max(cur, sl[p] - 0.25)
                if ae > nst:
                    base_risk = max(0.0, es - nst) * sum(g[0] for g in legs)
                    sz = min(1.0, max(0.0, (R - base_risk)) / (ae - nst))
                    if sz > 0.05:
                        legs.append([sz, ae]); costs += cost * sz; cur = nst; added = True
    if xpx is None:
        xpx = sc[n - 1]; jx = n - 1
    pts = sum(g[0] * (xpx - g[1]) for g in legs) - costs
    return dict(pts=pts, j=i0 + jx, why=why, mae_pts=min(mae - costs, pts), added=added)


def drive(rules, side_fn=None, day_from="0000", day_to="9999"):
    """Opening-drive family. rules keys:
      thr (0.15)   drive >= thr x daily ATR(14) ; k (0.6) stop = k x daily ATR from entry
      win (6)      drive window in 5m bars from 09:30 (6 = 09:30-10:00, enter 10:00; 3 = 09:30-09:45, enter 09:45)
      skip         None | 'a' (last half of the drive went against it) | 'b' (retraced > retr of the drive extreme) | 'ab'
      retr (0.35)  ; be (None|R) ; pyr (bool) ; tier (2x size when drive >= 0.3 ATR) ; xh (955 = last bar 15:55)
      early {day_label: last bar HM} e.g. flat before a 14:00 FOMC on Rapid funded (news ban)
    side_fn(day_label, side) -> side lets a placebo flip the direction on the same days with the same management.
    Returns list of dict(day, t_in, t_out, side, usd, stop_pts, mae_usd, move, why)."""
    M = mkt()
    thr = rules.get("thr", 0.15); kst = rules.get("k", 0.6); w = rules.get("win", 6); skip = rules.get("skip")
    half = max(1, w // 2)
    out = []
    for kd in range(len(M.dlab)):
        lab = M.dlab[kd]
        if lab < day_from or lab > day_to: continue
        r = M.rth[kd]
        if r is None or kd <= 60: continue
        a = M.datr_s[kd]
        if math.isnan(a): continue
        if M.HM[r[w]] != 570 + 5 * w or M.HM[r[w - 1]] != 565 + 5 * w: continue
        if M.dlast[kd] == M.n - 1 and M.HM[r[-1]] != 955: continue
        mv = M.C[r[w - 1]] - M.O[r[0]]
        if abs(mv) < thr * a: continue
        s = 1 if mv > 0 else -1
        o0 = M.O[r[0]]; hi = max(M.H[x] for x in r[:w]); lo = min(M.L[x] for x in r[:w])
        if skip:
            ext = (hi - o0) if s > 0 else (o0 - lo)
            ret = ((hi - M.C[r[w - 1]]) if s > 0 else (M.C[r[w - 1]] - lo)) / max(ext, 1e-9)
            against = s * (M.C[r[w - 1]] - M.C[r[w - 1 - half]]) < 0
            if "a" in skip and against: continue
            if "b" in skip and ret > rules.get("retr", 0.35): continue
        if side_fn is not None: s = side_fn(lab, s)
        i = r[w]; e = M.O[i]
        st = e - s * kst * a; R = abs(e - st)
        if R < 5: continue
        xh = rules.get("early", {}).get(lab, rules.get("xh", 955))
        tmax = max(x for x in r if M.HM[x] <= xh)
        m = manage(M, i, s, e, st, tmax, be=rules.get("be"), pyr=rules.get("pyr", False))
        wgt = 2.0 if (rules.get("tier") and abs(mv) >= 0.3 * a) else 1.0
        out.append(dict(day=lab, t_in=M.T[i], t_out=M.T[m["j"]] + 300, side=s, usd=m["pts"] * PV * wgt, stop_pts=R,
                        mae_usd=min(0.0, m["mae_pts"] * PV * wgt), move=abs(mv) / a, why=m["why"], w=wgt))
    return out


PERIODS = {"H1-26": ("2026-01-01", "2026-06-30"), "H2-26": ("2026-07-01", "2026-12-31"),
           "2021-25": ("2021-01-01", "2025-12-31"), "all": ("2021-01-01", "2026-12-31")}
WEEKS = {}


def weeks(per):
    M = mkt()
    a, b = PERIODS[per]
    days = [d for k, d in enumerate(M.dlab) if a <= d <= b and k > 60 and M.rth[k] is not None]
    return max(1.0, len(days) / 5.0)


def stats(tr, per="all"):
    a, b = PERIODS[per]
    x = [t["usd"] for t in tr if a <= t["day"] <= b]
    n = len(x)
    if n == 0:
        return dict(n=0, tpw=0, pf=float("nan"), net=0, mo=0, dd=0, mean=0, sd=0, t=0)
    gp = sum(v for v in x if v > 0); gl = -sum(v for v in x if v < 0)
    eq = 0.0; pk = 0.0; dd = 0.0
    for v in x:
        eq += v; pk = max(pk, eq); dd = min(dd, eq - pk)
    wk = weeks(per)
    mean = sum(x) / n
    sd = math.sqrt(sum((v - mean) ** 2 for v in x) / max(1, n - 1))
    return dict(n=n, tpw=n / wk, pf=gp / gl if gl else float("inf"), net=sum(x), mo=sum(x) / (wk / 4.345), dd=dd,
                mean=mean, sd=sd, t=mean / sd * math.sqrt(n) if sd else 0.0)


def fmt(s):
    return f"{s['n']:4d} {s['tpw']:4.2f}/wk PF {s['pf']:4.2f} net {s['net']:8.0f} {s['mo']:5.0f}/mo DD {s['dd']:7.0f} t {s['t']:4.2f}"
