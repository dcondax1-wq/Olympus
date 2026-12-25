"""The Unknown: looks at every known-early fact against everything that happens later, and reports only what survives being counted.

Honesty rules, fixed before looking:
  * a fact may only be set against an outcome that starts at or after the time the fact is known
  * discovery = sessions before 2025; every pair tried is in the count (false discovery rate 5%, Benjamini-Hochberg)
  * what passes is tested once more on 2025-01 .. 2026-06, same sign, Holm-corrected; only then is it "confirmed"
  * 2026-07 onward is the hub's protected holdout: no test here uses it, only the live gauge "unlike its own history" reads it
  * p values shuffle blocks of 10 neighbouring sessions, so a cluster of wild days counts as one cluster, not ten proofs
  * a pattern in the SIZE of a day is not a trade; `kind` says size, shape or direction
"""
from __future__ import annotations

import math

import numpy as np

from . import cal, sessions as S
from .regimes import COST
from .stat import SEED, bh, block_perm, boot_ci, diff_p, holm, norm_sf2, r4, rank

SPLIT, HOLD = "2025-01-01", "2026-07-01"
LAB = {f["id"]: f["label"] for f in S.F}
# outcome: (starts at, kind, plain words)
OUTS = {"ret_atr": ("09:30", "direction", "the cash session's direction"), "rest1000_atr": ("10:00", "direction", "the move from 10:00 to the close"),
        "rest1030_atr": ("10:30", "direction", "the move from 10:30 to the close"), "pm_ret_atr": ("12:00", "direction", "the afternoon's direction"),
        "last_hr_atr": ("12:00", "direction", "the last hour's direction"), "rth_rng_atr": ("09:30", "size", "the size of the cash range"),
        "abs_ret_atr": ("09:30", "size", "the size of the open-to-close move"), "big_day": ("09:30", "size", "a large directional day"),
        "rth_eff": ("09:30", "shape", "how one-way the day was"), "trend_day": ("09:30", "shape", "a trend day"),
        "reversal_day": ("09:30", "shape", "a reversal day"), "gap_filled": ("09:30", "shape", "the gap being filled"),
        "brk_ok": ("10:00", "shape", "the 30-minute break holding"), "abs_rest": ("10:00", "size", "the size of the move after 10:00"),
        "brk_ret": ("10:00", "direction", "a 30-minute break paying from its edge to the close")}
SKIP = {"px_open", "atr14_pts", "month", "ev_ppi", "half_day"}


def table(rows):
    use = [dict(r) for r in rows if r["ret_atr"] is not None and not r["half_day"]]
    for r in use:
        r["abs_rest"] = None if r["rest1000_atr"] is None else abs(r["rest1000_atr"])
        # from the edge of the 30-minute range to the close, in the direction of the break
        r["brk_ret"] = None
    return use


def add_break_pnl(use, parts):
    import datetime as dt
    for r in use:
        s = parts.get(dt.date.fromisoformat(r["date"]))
        w, d = S.Win(s, S.O930, S.O1000), S.Win(s, S.O930, S.C1600)
        if w and d and r["brk_dir"]:
            r["brk_ret"] = ((d.c - w.h) if r["brk_dir"] > 0 else (w.l - d.c)) / r["atr14_pts"]
            r["brk_pts"] = r["brk_ret"] * r["atr14_pts"]


def col(use, f):
    return np.array([np.nan if r.get(f) is None else r[f] for r in use], float)


def cells(use, disc):
    """Every fact as columns: its rank, plus its lowest and highest fifth (edges taken from the discovery years only)."""
    out = []
    for f in S.F:
        i = f["id"]
        if f["role"] != "context" or i in SKIP:
            continue
        x = col(use, i)
        v = x[disc & np.isfinite(x)]
        if len(v) < 200:
            continue
        u = np.unique(v)
        if len(u) <= 6:
            for a in u:
                m = x == a
                if len(u) == 2 and a == u[0]:
                    continue
                if (m & disc).sum() >= 25:
                    out.append((i, "is", float(a), np.where(np.isfinite(x), m.astype(float), np.nan)))
        else:
            out.append((i, "more", None, rank(x)))
            lo, hi = np.percentile(v, [20, 80])
            out.append((i, "low", float(lo), np.where(np.isfinite(x), (x <= lo).astype(float), np.nan)))
            out.append((i, "high", float(hi), np.where(np.isfinite(x), (x >= hi).astype(float), np.nan)))
    return out


def why(f, o):
    """The plain reason, when there is one. An anomaly is only unexplained when this comes back empty."""
    g = next(x["group"] for x in S.F if x["id"] == f)
    if o == "gap_filled":
        return "mostly arithmetic: a bigger or more one-way gap has further to travel back"
    if OUTS[o][1] == "size" or o in ("rth_eff",):
        if f in ("ret5", "ret20", "streak", "prev_ret_pct", "prev_close_loc", "prev_rth_ret_atr", "sma20_atr", "dd20_atr"):
            return "known: falling markets move more than rising ones"
        if g in ("volatility", "overnight", "opening", "positioning") or f in ("prev_rng_atr", "nr7", "prev_inside", "gap_atr", "gap_pct"):
            return "known: volatility comes in clusters"
        if g == "calendar":
            return "known: scheduled news moves the day"
    return None


def std(M):
    """Columns centred and scaled to length 1; missing = 0 (no information)."""
    M = M - np.nanmean(M, 0)
    M = np.nan_to_num(M)
    return M / np.maximum(np.sqrt((M ** 2).sum(0)), 1e-12)


def corr_p(X, Y, n, seed=SEED):
    """Correlation of every fact with every outcome and p from the spread under block shuffles."""
    rng = np.random.default_rng(seed)
    A, B = std(X), std(Y)
    C = A.T @ B
    s1 = s2 = 0
    for _ in range(n):
        c = A.T @ B[block_perm(len(B), 10, rng)]
        s1, s2 = s1 + c, s2 + c * c
    sd = np.sqrt(s2 / n - (s1 / n) ** 2)
    z = (C - s1 / n) / np.maximum(sd, 1e-9)
    return C, z, norm_sf2(z)


def words(i, how, v):
    l = LAB[i]
    if how == "more":
        return f"higher {l[0].lower() + l[1:] if l[1:2].islower() else l}"
    if how == "is":
        unit = next(f["unit"] for f in S.F if f["id"] == i)
        return l if unit == "0/1" else f"{l} = {v:g}"
    return f"{l} in its {'lowest' if how == 'low' else 'highest'} fifth ({'at most' if how == 'low' else 'at least'} {v:.3g})"


def scan(use, n=600):
    d = np.array([r["date"] for r in use])
    disc, conf = d < SPLIT, (d >= SPLIT) & (d < HOLD)
    cs = cells(use, disc)
    outs = list(OUTS)
    X = np.array([c[3] for c in cs]).T
    Yr = np.array([col(use, o) for o in outs]).T
    Y = np.array([rank(y) if len(np.unique(y[np.isfinite(y)])) > 2 else y for y in Yr.T]).T
    ok = np.array([[S.KNOWN[c[0]] <= OUTS[o][0] for o in outs] for c in cs])
    C, z, p = corr_p(X[disc], Y[disc], n)
    C2, z2, p2 = corr_p(X[conf], Y[conf], n, SEED + 1)
    I, J = np.nonzero(ok)
    q = bh(p[I, J])
    hits = [(k, i, j) for k, (i, j) in enumerate(zip(I, J)) if q[k] < .05]
    one = np.array([p2[i, j] / 2 if z2[i, j] * z[i, j] > 0 else 1 - p2[i, j] / 2 for _, i, j in hits])
    ph = holm(one) if len(one) else []
    items = []
    for (k, i, j), p1, h in zip(hits, one, ph):
        f, how, v, _ = cs[i]
        o = outs[j]
        a = X[:, i]
        m = (a >= np.nanpercentile(a[disc], 80)) if how == "more" else a == 1
        y = Yr[:, j]
        av = lambda w: r4(np.nanmean(y[w]), 3) if (w & np.isfinite(y)).sum() >= 5 else None
        items.append(dict(id=f"{f}|{how}{'' if v is None else ':%g' % v}|{o}", feature=f, cond=how, at=v, outcome=o, kind=OUTS[o][1], known=S.KNOWN[f],
                          text=f"{words(f, how, v)} goes with {'more' if C[i, j] > 0 else 'less'}: {OUTS[o][2]}",
                          corr=r4(C[i, j], 3), z=r4(z[i, j], 2), p=float(f"{p[i, j]:.3g}"), q=float(f"{q[k]:.3g}"), n=int((disc & np.isfinite(a) & np.isfinite(y)).sum()),
                          check=dict(corr=r4(C2[i, j], 3), z=r4(z2[i, j], 2), p=float(f"{p1:.3g}"), p_adjusted=float(f"{h:.3g}"), n=int((conf & np.isfinite(a) & np.isfinite(y)).sum())),
                          with_it=dict(early=av(m & disc), check=av(m & conf)), without=dict(early=av(~m & disc), check=av(~m & conf)),
                          why=why(f, o), status="confirmed pattern" if h < .05 else "faded" if z2[i, j] * z[i, j] <= 0 or p1 > .2 else "unconfirmed"))
    items.sort(key=lambda t: (t["status"] != "confirmed pattern", t["kind"] != "direction", -abs(t["z"])))
    best = {}
    for t in items:                                    # one line per fact and outcome: the strongest cut speaks, the others are counted beside it
        b = best.setdefault((t["feature"], t["outcome"]), t)
        if b is t:
            t["same_story"] = 0
        else:
            b["same_story"] += 1
    cuts, items = len(items), list(best.values())
    grid = {}
    for (i, j), pv in zip(zip(I, J), p[I, J]):
        g = grid.setdefault(OUTS[outs[j]][1], [0, 0])
        g[0] += 1
        g[1] += pv < .05
    return dict(tried=len(I), passed=len(items), cuts_passed=cuts, confirmed=sum(t["status"] == "confirmed pattern" for t in items), items=items,
                by_kind={k: dict(tried=v[0], under_5pct=int(v[1]), expected_by_luck=r4(v[0] * .05, 0),
                                 confirmed=sum(t["kind"] == k and t["status"] == "confirmed pattern" for t in items)) for k, v in grid.items()}), (cs, outs, X, Y, ok, disc, conf, C, z)


def group_p(X, m, n=600, seed=SEED):
    """p for "the mean of each column differs between m and the rest": block shuffles of the group flag, normal tail on the shuffled
    spread, so very small p values are not cut off at 1 / number of shuffles."""
    return corr_p(X, np.asarray(m, float)[:, None], n, seed)[2][:, 0]


def compare(use, a, b, feats, m=None):
    """Standardised difference of each fact between two groups of sessions, Holm over the facts listed."""
    k = a | b
    X = np.array([col(use, f)[k] for f in feats]).T
    p = group_p(X, a[k])
    out = []
    for i, f in enumerate(feats):
        x, g = X[:, i], a[k]
        sd = np.nanstd(x)
        if np.isfinite(x[g]).sum() < 10 or np.isfinite(x[~g]).sum() < 10 or not sd:
            continue
        g1, g0 = np.nanmean(x[g]), np.nanmean(x[~g])
        out.append(dict(feature=f, label=LAB[f], group=r4(g1, 3), other=r4(g0, 3), gap_sd=r4((g1 - g0) / sd, 2), p=r4(p[i], 5)))
    for o, h in zip(out, holm([o["p"] for o in out])):
        o["p_adjusted"] = r4(h)
    return sorted(out, key=lambda o: (o["p"], -abs(o["gap_sd"])))


def top(c, n=6):
    return c[:n]


def pct(x):
    return f"{x * 100:.0f}%"


# what the repo already knows about these (docs/TESTED_AND_REJECTED.md); shown beside every number so an old idea never looks new
_C = "Tested here 2026-11-22 (edge hunt C, calendar and money-flow timing) with real stops and sizing: rejected"
_Q = "Tested here 2026-12-07 (66 textbook ideas): rejected"
BEFORE = {"Buy Mondays": _C, "Sell Mondays": _C, "Buy the turn of the month": _C, "Last hour follows the morning": _C + "; the last half hour version was rejected again on 2026-12-07 and 2026-12-23",
          "Gap fill: fade the opening gap": _Q, "Buy when VIX is stretched": _Q, "NQ and ES disagree at yesterday's range (SMT), fade it": _Q,
          "Narrowest range in 7 days, follow the first 30 minutes": _Q}


def concepts(use):
    """Commonly taught ideas as plain rules, points after costs on 1 MNQ, before 2026-07. Entry and exit at the bar prices, no stop."""
    g = lambda r, *k: all(r.get(i) is not None for i in k)
    sgn = np.sign
    R = [("Buy the open, sell the close", "always", lambda r: r["ret_pts"]),
         ("Gap fill: fade the opening gap", "gap of 0.1 ATR or more", lambda r: -sgn(r["gap_atr"]) * r["ret_pts"] if g(r, "gap_atr") and abs(r["gap_atr"]) >= .1 else None),
         ("Gap and go: follow the opening gap", "gap of 0.1 ATR or more", lambda r: sgn(r["gap_atr"]) * r["ret_pts"] if g(r, "gap_atr") and abs(r["gap_atr"]) >= .1 else None),
         ("30-minute opening range breakout", "from the edge of the range to the close", lambda r: r.get("brk_pts")),
         ("Fade the 30-minute breakout", "from the edge of the range to the close", lambda r: -r["brk_pts"] if r.get("brk_pts") is not None else None),
         ("Follow the first 30 minutes", "10:00 to the close", lambda r: sgn(r["or30_ret_atr"]) * r["rest1000_atr"] * r["atr14_pts"] if g(r, "or30_ret_atr", "rest1000_atr") else None),
         ("Follow the first hour", "10:30 to the close", lambda r: sgn(r["ib_ret_atr"]) * r["rest1030_atr"] * r["atr14_pts"] if g(r, "ib_ret_atr", "rest1030_atr") else None),
         ("Last hour follows the morning", "15:00 to the close, direction of 09:30-12:00", lambda r: sgn(r["am_ret_atr"]) * r["last_hr_atr"] * r["atr14_pts"] if g(r, "am_ret_atr", "last_hr_atr") else None),
         ("Liquidity sweep reversal: London takes one side of Asia, trade the other way", "09:30 to the close", lambda r: -r["ldn_sweep"] * r["ret_pts"] if r["ldn_sweep"] in (1, -1) else None),
         ("Overnight high or low taken by 10:00, trade back", "10:00 to the close", lambda r: (r["or30_took_onl"] - r["or30_took_onh"]) * r["rest1000_atr"] * r["atr14_pts"]
          if g(r, "or30_took_onh", "or30_took_onl", "rest1000_atr") and r["or30_took_onh"] != r["or30_took_onl"] else None),
         ("NQ and ES disagree at yesterday's range (SMT), fade it", "09:30 to the close, from Apr 2025", lambda r: -r["smt_on"] * r["ret_pts"] if r["smt_on"] else None),
         ("Narrowest range in 7 days, follow the first 30 minutes", "10:00 to the close", lambda r: sgn(r["or30_ret_atr"]) * r["rest1000_atr"] * r["atr14_pts"] if r["nr7"] and g(r, "or30_ret_atr", "rest1000_atr") else None),
         ("Inside day, follow the first 30 minutes", "10:00 to the close", lambda r: sgn(r["or30_ret_atr"]) * r["rest1000_atr"] * r["atr14_pts"] if r["prev_inside"] and g(r, "or30_ret_atr", "rest1000_atr") else None),
         ("Buy after 3 lower closes", "09:30 to the close", lambda r: r["ret_pts"] if g(r, "streak") and r["streak"] <= -3 else None),
         ("Sell after 3 higher closes", "09:30 to the close", lambda r: -r["ret_pts"] if g(r, "streak") and r["streak"] >= 3 else None),
         ("Buy a close in the bottom fifth of the range", "next 09:30 to the close", lambda r: r["ret_pts"] if g(r, "prev_close_loc") and r["prev_close_loc"] <= .2 else None),
         ("Buy the turn of the month", "last day and first 3 days", lambda r: r["ret_pts"] if r["tdm_left"] == 0 or r["tdm"] <= 3 else None),
         ("Sell Mondays", "09:30 to the close", lambda r: -r["ret_pts"] if r["dow"] == 1 else None),
         ("Buy Mondays", "09:30 to the close", lambda r: r["ret_pts"] if r["dow"] == 1 else None),
         ("Buy when VIX is stretched", "VIX rank 90 or more", lambda r: r["ret_pts"] if g(r, "vix_rank") and r["vix_rank"] >= 90 else None),
         ("Buy when dealers are short gamma", "GEX below zero", lambda r: r["ret_pts"] if g(r, "gex_prev") and r["gex_prev"] < 0 else None)]
    out, base = [], [r for r in use if r["date"] < HOLD]
    for name, rule, f in R:
        if f is None:
            continue
        t = [(r["date"][:4], v - COST) for r in base if (v := f(r)) is not None and math.isfinite(v)]
        v = np.array([x for _, x in t])
        rng = np.random.default_rng(SEED)
        flip = (rng.choice([-1, 1], (4000, len(v))) * (v + COST)).mean(1) - COST          # same days, coin-flip direction
        p = (1 + (flip >= v.mean()).sum()) / 4001
        yrs = {y: r4(np.mean([x for a, x in t if a == y]), 1) for y in sorted({a for a, _ in t})}
        gp, gl = v[v > 0].sum(), -v[v < 0].sum()
        out.append(dict(name=name, rule=rule, n=len(v), pts=r4(v.mean(), 2), usd_per_mnq=r4(v.mean() * 2, 2), ci_pts=boot_ci(v), win=r4((v > 0).mean(), 3), pf=r4(gp / gl, 2) if gl else None,
                        p=r4(p), by_year=yrs, no_best5_usd=r4((np.sort(v)[:-5].mean() if len(v) > 20 else np.nan) * 2, 2), double_cost_usd=r4((v.mean() - COST) * 2, 2), before=BEFORE.get(name)))
    for o, h in zip(out, holm([o["p"] for o in out])):
        o["p_adjusted"] = r4(h)
        o["verdict"] = "passes this test only" if h < .05 else "weak" if o["p"] < .05 else "no measurable edge"
    return sorted(out, key=lambda o: o["p"])


def questions(use, parts_scan, sc):
    cs, outs, X, Y, ok, disc, conf, C, z = parts_scan
    pre = np.array([r["date"] < HOLD for r in use])
    U = [r for r, k in zip(use, pre) if k]
    d = np.array([r["date"] for r in U])
    G = lambda f: col(U, f)
    early = [f["id"] for f in S.F if f["role"] == "context" and f["knownAt"] <= "09:30" and f["id"] not in SKIP | {"regime"}]
    by10 = [f["id"] for f in S.F if f["role"] == "context" and f["knownAt"] <= "10:00" and f["id"] not in SKIP | {"regime"}]
    Q, sig = [], lambda c: [o for o in c if o["p_adjusted"] < .05]

    def add(i, q, answer, status, n, facts=None, table=None, note=None, tests=None):
        Q.append(dict(id=i, q=q, answer=answer, status=status, n=int(n), tests=tests, facts=facts or [], table=table or [], note=note))

    unit = {f["id"]: {"%": "%", "ATR": " ATR", "x normal": "x"}.get(f["unit"], "") for f in S.F}

    def names(c, k=4):
        return "; ".join(f"{o['label']} {o['group']:.2f}{unit[o['feature']]} against {o['other']:.2f}{unit[o['feature']]}" for o in c[:k])
    # 1 before large moves
    big = G("big_day") == 1
    c = compare(U, big, ~big, early)
    s = sig(c)
    add("before_big", "What happens immediately before unusually large directional movements?",
        f"{big.sum()} of {len(U)} sessions moved 0.8 ATR or more from open to close. " + (f"{len(s)} of {len(c)} facts known at the open differ after counting them all: {names(s)}." if s else
        f"None of the {len(c)} facts known at the open differs once all are counted. Closest: {names(c, 2)}."), "confirmed pattern" if s else "no edge", len(U), table=top(c), tests=len(c),
        note="This says when a large move is likelier, not its direction.")
    # 2 real against failed breaks
    b = np.isfinite(G("brk_ok"))
    good, bad = b & (G("brk_ok") == 1), b & (G("brk_ok") == 0)
    c = compare(U, good, bad, by10)
    s = sig(c)
    mins = G("brk_min")
    late = b & (mins >= 60)
    dd, pp, _ = diff_p(np.where(b, G("brk_ok"), np.nan), late, n=1000)
    add("breakouts", "What distinguishes a genuine breakout from a failed breakout?",
        f"The first break of the 09:30-10:00 range held to the close {pct(good.sum() / b.sum())} of the time ({b.sum()} breaks). " +
        (f"What differed: {names(s)}. " if s else f"None of {len(c)} facts known at 10:00 separates the two once all are counted. ") +
        f"Breaks after 10:30 held {pct(np.nanmean(G('brk_ok')[late]))}, earlier ones {pct(np.nanmean(G('brk_ok')[b & ~late]))} (p {pp:.2f}).",
        "confirmed pattern" if s else "no edge", b.sum(), table=top(c), tests=len(c) + 1, note="Holding means the close is still beyond the broken side. It ignores how far price came back first.")
    # 3 twins
    from . import similar
    M = similar.Model(U, "10:00")
    y, a, bb = G("rest1000_atr"), [], []
    for i in range(300, len(U)):
        nb = M.nearest(i, 1)
        if nb and M.usable[i]:
            a.append(i), bb.append(nb[0][0])
    ya, yb = y[a], y[bb]
    same = (np.sign(ya) == np.sign(yb)).astype(float)
    ci = boot_ci(same)
    ra, rb = G("rth_rng_atr")[a], G("rth_rng_atr")[bb]
    rc = float(np.corrcoef(rank(ra), rank(rb))[0, 1])
    add("twins", "What causes two visually identical setups to produce completely different outcomes?",
        f"Each session was paired with its closest earlier twin at 10:00 ({len(a)} pairs, {len(M.m['ids'])} facts compared). The twins then went the same way {pct(same.mean())} of the time "
        f"(95% range {pct(ci[0])} to {pct(ci[1])}; a coin is 50%), while the size of the day did carry over (rank correlation {rc:.2f}). So with this data the difference in direction is "
        f"{'mostly' if ci[0] > .5 else 'indistinguishable from'} noise: whatever decides it is not in the price, volume and volatility facts known by 10:00.",
        "unexplained" if ci[0] <= .5 else "weak", len(a), tests=2, facts=[dict(k="same direction", v=r4(same.mean(), 3), ci=ci), dict(k="size carries over", v=r4(rc, 3))])
    # 4 / 5 predictable and unpredictable
    vx = G("vxn_prev")
    rp = np.array([r["rth_rng_pts"] / r["px_open"] * 100 for r in U])
    f = np.full(len(U), np.nan)
    for i in range(120, len(U)):
        h = slice(max(0, i - 250), i)
        f[i] = np.nanmedian(rp[h] / vx[h]) * vx[i]
    err = np.abs(np.log(rp / f))
    dirp = np.where(np.isfinite(G("rest1000_atr")), G("rest1000_atr") > 0, np.nan).astype(float)
    pred, okc = [], np.isfinite(err)
    pick = [(c, c[3][pre] == 1) for c in cs if c[1] != "more" and S.KNOWN[c[0]] <= "09:30" and c[0] != "regime" and ((c[3][pre] == 1) & okc).sum() >= 40]
    pv = corr_p(np.array([m[okc] for _, m in pick], float).T, err[okc][:, None], 600)[2][:, 0]
    for ((i, how, v, _), m), p in zip(pick, pv):
        pred.append(dict(label=words(i, how, v), feature=i, n=int((m & okc).sum()), group=r4(np.exp(np.nanmean(err[m & okc])) - 1, 3), other=r4(np.exp(np.nanmean(err[~m & okc])) - 1, 3), p=r4(p, 5)))
    for o, h in zip(pred, holm([o["p"] for o in pred])):
        o["p_adjusted"] = r4(h)
    pred.sort(key=lambda o: o["group"])
    cal_, wild = [o for o in pred if o["group"] < o["other"]], [o for o in pred if o["group"] > o["other"]][::-1]
    base = float(np.exp(np.nanmean(err)) - 1)
    say = lambda o: f"{o['label']} (typical miss {pct(o['group'])}, n {o['n']}, adjusted p {o['p_adjusted']:.2f})"
    add("predictable", "Which market conditions are unusually predictable?",
        f"Direction: none found (see the scan). Size of the day: a one-line forecast, VXN times its usual ratio, misses by {pct(base)} on a typical day. " + ("It is reliably more accurate with " if any(o["p_adjusted"] < .05 for o in cal_) else f"None of {len(pred)} conditions makes that reliably better once all are counted. Best seen: ") + "; ".join(say(o) for o in cal_[:3]) + ".",
        "confirmed pattern" if any(o["p_adjusted"] < .05 for o in cal_) else "no edge", np.isfinite(err).sum(), table=cal_[:6], tests=len(pred))
    add("unpredictable", "Which market conditions are unusually unpredictable?",
        ("The same size forecast is reliably worse with " if any(o["p_adjusted"] < .05 for o in wild) else f"Direction is a coin flip everywhere we looked. For the size of the day none of {len(pred)} conditions is reliably worse once all are counted. Worst seen: ") + "; ".join(say(o) for o in wild[:3]) + ".", "confirmed pattern" if any(o["p_adjusted"] < .05 for o in wild) else "no edge",
        np.isfinite(err).sum(), table=wild[:6], tests=len(pred))
    # 6 before volatility expansion
    ex = G("rth_rng_atr") >= 1.25
    c = compare(U, ex, ~ex, early)
    s = sig(c)
    add("vol_expansion", "What behavior tends to appear before volatility expansion?",
        f"{ex.sum()} sessions had a cash range of 1.25 ATR or more. " + (f"Known at the open and different after counting {len(c)} facts: {names(s, 5)}." if s else f"Nothing passes; closest: {names(c, 2)}."),
        "confirmed pattern" if s else "no edge", len(U), table=top(c, 8), tests=len(c), note="Ranges cluster by nature: part of this is a wild night continuing into the day.")
    # 7 taught concepts
    con = concepts(use)
    dead = [o for o in con if o["verdict"] == "no measurable edge"]
    weak = [o for o in con if o["verdict"] == "weak"]
    hold = [o for o in con if o["verdict"] == "passes this test only"]
    add("taught", "Which commonly taught trading concepts have no measurable advantage?",
        f"{len(dead)} of {len(con)} classic ideas show no measurable edge after costs in their plainest form" + (f", {len(weak)} look good alone but fail once all {len(con)} are counted ({'; '.join(o['name'] for o in weak)})" if weak else "") +
        (f", and {len(hold)} pass the count: " + "; ".join(f"{o['name']} ({o['usd_per_mnq']:+.0f} $ a trade on 1 MNQ, n {o['n']}, {o['no_best5_usd']:+.0f} $ without the best 5)" for o in hold) + ", yet both ideas were rejected here before once real stops were used, so they are leads, not edges" if hold else ", and none survives the count") + ". Worst: " + "; ".join(f"{o['name']} ({o['usd_per_mnq']:+.0f} $ a trade on 1 MNQ)" for o in sorted(con, key=lambda o: o['pts'])[:3]) + ".",
        "no edge" if not hold else "unexplained", len(U), table=con, tests=len(con),
        note="\"Buy Mondays\" was added after its mirror image lost, so its p value flatters it. Plain versions without stops or filters, $2.90 costs a round trip. The repo's own files tested many richer versions: docs/TESTED_AND_REJECTED.md.")
    # 8 trend days against reversal days
    tr, rv = G("trend_day") == 1, G("reversal_day") == 1
    both = tr & rv
    c = compare(U, tr & ~both, rv & ~both, by10)
    s = sig(c)
    add("trend_vs_reversal", "What characteristics distinguish trend days from reversal days early in the session?",
        f"{(tr & ~both).sum()} trend days against {(rv & ~both).sum()} reversal days, facts known by 10:00. " + (f"Different after counting {len(c)}: {names(s)}." if s else f"No fact separates them after counting {len(c)}. Closest: {names(c, 3)}."),
        "confirmed pattern" if s else "no edge", ((tr | rv) & ~both).sum(), table=top(c, 8), tests=len(c),
        note="A reversal day needs a first-hour move of 0.15 ATR to begin with, so facts about the size of the opening move differ partly by definition.")
    # 9 emerged lately
    al = np.array([r["date"] for r in use])
    old, new = al < "2025-07-01", (al >= "2025-07-01") & (al < HOLD)
    Co, zo, _ = corr_p(X[old], Y[old], 400)
    Cn, zn, _ = corr_p(X[new], Y[new], 400, SEED + 2)
    so, sn = Co / np.where(np.abs(zo) > 1e-6, zo, np.nan), Cn / np.where(np.abs(zn) > 1e-6, zn, np.nan)
    zd = np.nan_to_num((Cn - Co) / np.sqrt(so ** 2 + sn ** 2))
    I, J = np.nonzero(ok)
    pd_ = norm_sf2(zd[I, J])
    q = bh(pd_)
    o_ = np.argsort(pd_)[:8]
    em = [dict(text=f"{words(*cs[I[k]][:3])} and {OUTS[outs[J[k]]][2]}", before=r4(Co[I[k], J[k]], 3), last_year=r4(Cn[I[k], J[k]], 3), p=float(f"{pd_[k]:.3g}"), q=r4(q[k], 3)) for k in o_]
    ne = int((q < .05).sum())
    add("emerged", "What relationships have recently emerged that did not previously exist?",
        f"{len(I)} relationships compared, 2021-10 to 2025-06 against 2025-07 to 2026-06. " + (f"{ne} changed by more than luck allows; the largest: {em[0]['text']} ({em[0]['before']:+.2f} before, {em[0]['last_year']:+.2f} since)." if ne else
        f"None changed by more than luck allows once all are counted. The largest shift, still within luck: {em[0]['text']} ({em[0]['before']:+.2f} before, {em[0]['last_year']:+.2f} since)."),
        "unexplained" if ne else "no edge", (old | new).sum(), table=em, tests=len(I))
    # 11 sequences
    s1, s2, s3 = np.sign(G("prev_ret_pct")), np.sign(G("on_ret_atr")), np.sign(G("or30_ret_atr"))
    keep = np.isfinite(y) & (s1 != 0) & (s2 != 0) & (s3 != 0) & np.isfinite(s1 + s2 + s3)
    yy, D = y[keep], np.array([s1[keep], s2[keep], s3[keep]]).T
    main = np.column_stack([np.ones(len(yy)), D])
    inter = np.column_stack([main, D[:, 0] * D[:, 1], D[:, 0] * D[:, 2], D[:, 1] * D[:, 2], D.prod(1)])
    qm, qi = np.linalg.qr(main)[0], np.linalg.qr(inter)[0]
    extra = lambda v: ((qi.T @ v) ** 2).sum() - ((qm.T @ v) ** 2).sum()
    rng = np.random.default_rng(SEED)
    ob, nul = extra(yy), [extra(yy[block_perm(len(yy), 10, rng)]) for _ in range(2000)]
    ps = (1 + sum(v >= ob for v in nul)) / 2001
    nm = {1: "up", -1: "down"}
    seqs = []
    for a1 in (1, -1):
        for a2 in (1, -1):
            for a3 in (1, -1):
                w = (D == (a1, a2, a3)).all(1)
                seqs.append(dict(label=f"yesterday {nm[a1]}, overnight {nm[a2]}, first 30 minutes {nm[a3]}", n=int(w.sum()), group=r4(yy[w].mean(), 3), other=r4(yy[~w].mean(), 3), up=r4((yy[w] > 0).mean(), 3), ci=boot_ci(yy[w])))
    seqs.sort(key=lambda t: -abs(t["group"]))
    add("sequences", "Which sequences of events provide information that individual events do not?",
        f"Yesterday, overnight and the first 30 minutes give 8 up / down sequences. Knowing the order adds {'something' if ps < .05 else 'nothing measurable'} over the three facts one by one for 10:00 to the close (p {ps:.2f}). "
        f"Most lopsided: {seqs[0]['label']}, then {seqs[0]['group']:+.2f} ATR on average over {seqs[0]['n']} sessions, closing higher {pct(seqs[0]['up'])}.", "unexplained" if ps < .05 else "no edge", len(yy), table=seqs, tests=1)
    # 12 markets disagree
    smt, sp = G("smt_on"), G("nq_es_on")
    w = np.isfinite(smt)
    dis = w & (smt != 0)
    dd, p1, _ = diff_p(np.where(w, G("rth_rng_atr"), np.nan), dis, n=800)
    fade = -smt[dis] * G("ret_atr")[dis]
    w2 = np.isfinite(sp)
    far = w2 & (np.abs(sp) >= np.nanpercentile(np.abs(sp), 80))
    follow = np.sign(sp[far]) * G("ret_atr")[far]
    vch, pr = G("vix_chg"), G("prev_ret_pct")
    odd = np.isfinite(vch + pr) & (((vch > 2) & (pr > .3)) | ((vch < -2) & (pr < -.3)))
    d3, p3, _ = diff_p(G("ret_atr"), odd, n=800)
    d4, p4, _ = diff_p(G("rth_rng_atr"), odd, n=800)
    cf, co = boot_ci(fade), boot_ci(follow)
    pa = holm([p1, p3, p4])
    add("disagree", "What happens when several normally correlated markets begin disagreeing?",
        f"NQ and ES disagreed at yesterday's range on {dis.sum()} of {w.sum()} sessions since Apr 2025: the day's range was {np.nanmean(G('rth_rng_atr')[dis]):.2f} ATR against {np.nanmean(G('rth_rng_atr')[w & ~dis]):.2f} (p {p1:.2f}), and trading against the "
        f"breaking side made {fade.mean():+.3f} ATR (95% range {cf[0]:+.2f} to {cf[1]:+.2f}). NQ and VIX rising together, or falling together, happened {odd.sum()} times: next day {np.nanmean(G('ret_atr')[odd]):+.2f} ATR open to close "
        f"against {np.nanmean(G('ret_atr')[~odd]):+.2f} otherwise (p {p3:.2f}), range {np.nanmean(G('rth_rng_atr')[odd]):.2f} against {np.nanmean(G('rth_rng_atr')[~odd]):.2f} (p {p4:.2f}).",
        "unexplained" if min(pa) < .05 else "no edge", w.sum(), tests=5,
        facts=[dict(k="fade the NQ / ES disagreement, ATR", v=r4(fade.mean(), 3), ci=cf, n=int(dis.sum())), dict(k="follow the stronger of NQ and ES, ATR", v=r4(follow.mean(), 3), ci=co, n=int(far.sum())),
               dict(k="after NQ and VIX move together, ATR", v=r4(np.nanmean(G("ret_atr")[odd]), 3), ci=boot_ci(G("ret_atr")[odd]), n=int(odd.sum()))])
    # 13 stay out
    q_ = []
    rp_pts, lo = G("rth_rng_pts"), None
    tests = [("Session before a full holiday", np.array([_before_holiday(x) for x in d])), ("Between Christmas and New Year", np.array([x[5:] >= "12-26" for x in d])),
             ("First 30 minutes under 60% of normal volume", G("or30_vol_rel") < .6), ("Overnight range in its lowest fifth", G("on_rng_atr") <= np.nanpercentile(G("on_rng_atr"), 20)),
             ("Fed decision day, 09:30 to 12:00", G("ev_fomc") == 1), ("CPI or jobs day", (G("ev_cpi") == 1) | (G("ev_nfp") == 1)), ("Calmest VIX fifth", G("vix_prev") <= np.nanpercentile(G("vix_prev"), 20))]
    for nme, m in tests:
        yv = G("am_rng_atr") if "Fed" in nme else G("rth_rng_atr")
        dd, p, k = diff_p(yv, m, n=800)
        if dd is None:
            continue
        q_.append(dict(label=nme, n=k, group=r4(np.nanmean(yv[m]), 3), other=r4(np.nanmean(yv[~m]), 3), p=r4(p), break_held=r4(np.nanmean(G("brk_ok")[m]), 3), break_held_other=r4(np.nanmean(G("brk_ok")[~m]), 3),
                       trend_day=r4(np.nanmean(G("trend_day")[m]), 3)))
    for o, h in zip(q_, holm([o["p"] for o in q_])):
        o["p_adjusted"] = r4(h)
    q_.sort(key=lambda o: o["group"] / o["other"])
    less = [o for o in q_ if o["p_adjusted"] < .05 and o["group"] < o["other"]]
    add("avoid", "When is avoiding the market historically advantageous?",
        ("Movement is what pays for costs and stops. It shrinks reliably on: " + "; ".join(f"{o['label']} (range {o['group']:.2f} ATR against {o['other']:.2f}, n {o['n']})" for o in less) + "." if less else
         "No tested condition shrinks the day reliably once all are counted. Quietest: " + "; ".join(f"{o['label']} ({o['group']:.2f} against {o['other']:.2f})" for o in q_[:2]) + "."),
        "confirmed pattern" if less else "no edge", len(U), table=q_, tests=len(q_), note="Small ranges make every fixed cost weigh more. This does not say those days lose money for a given strategy.")
    return Q, con


def _before_holiday(ds):
    import datetime as dt
    d = dt.date.fromisoformat(ds)
    n = cal.next_trading(d)
    return any((d + cal.ONE * i).weekday() < 5 for i in range(1, (n - d).days))


def drift(use):
    """Is the market behaving unlike its own history right now? The last 40 sessions against every earlier 40-session stretch."""
    out = []
    for f, name in (("rth_rng_atr", "Cash range against ATR"), ("rth_eff", "Trend efficiency"), ("up", "Share of up sessions"), ("trend_day", "Share of trend days"), ("gap_filled", "Share of gaps filled"),
                    ("brk_ok", "Share of 30-minute breaks that held"), ("abs_ret_atr", "Size of the open-to-close move"), ("on_rng_atr", "Overnight range against ATR"), ("last_hr_atr", "Last hour move"), ("took_pdh", "Yesterday's high traded")):
        x = col(use, f)
        w = 40
        m = np.array([np.nanmean(x[i - w:i]) if np.isfinite(x[i - w:i]).sum() >= 20 else np.nan for i in range(w, len(x) + 1)])
        h, now = m[:-w][np.isfinite(m[:-w])], m[-1]
        pc = float((h < now).mean() * 100)
        out.append(dict(id=f, name=name, now=r4(now, 3), usual=r4(np.median(h), 3), rank=r4(pc, 1), odd=bool(pc < 2.5 or pc > 97.5)))
    return out


def run(rows, parts):
    use = table(rows)
    add_break_pnl(use, parts)
    sc, raw = scan(use)
    qs, con = questions(use, raw, sc)
    dr = drift(use)
    odd = [o for o in dr if o["odd"]]
    line = (f"Last 40 sessions to {use[-1]['date']} against every earlier stretch of 40: " + ("; ".join(f"{o['name']} {o['now']:.2f}, usually {o['usual']:.2f} ({'higher' if o['rank'] > 50 else 'lower'} than {max(o['rank'], 100 - o['rank']):.0f}% of history)" for o in odd) + "." if odd else
            "nothing is outside the middle 95% of its own history."))
    qs.insert(9, dict(id="different", q="When does the market behave differently from its historical expectations?", answer=line, status="unexplained" if odd else "no edge", n=len(use), tests=len(dr), facts=[], table=dr,
                      note="A live gauge over all sessions, not a trading test. With 10 gauges, one outside its 95% band half the time is normal."))
    counted = sc["tried"] + sum(q["tests"] or 0 for q in qs)
    dirs = sc["by_kind"]["direction"]
    head = (f"{sc['tried']:,} relationships were tried on 2021-10 to 2024-12. {sc['cuts_passed']} passed the false-discovery test ({sc['passed']} once near-copies are merged) and {sc['confirmed']} of those {sc['passed']} held again on 2025-01 to 2026-06. "
            f"About direction: {dirs['confirmed']} of {dirs['tried']} held. {sum(t['why'] is None and t['status'] == 'confirmed pattern' for t in sc['items'])} confirmed patterns have no known explanation.")
    return dict(v=1, at=S.now(), kind="tested", source="tools/web_public/atlaslab/data/sessions.json", headline=head, counts=dict(tried=sc["tried"], passed=sc["passed"], confirmed=sc["confirmed"], all_tests=counted, by_kind=sc["by_kind"]),
                rules=[l.strip()[2:] for l in __doc__.splitlines() if l.strip().startswith("* ")],
                legend={"confirmed pattern": "real in two separate periods after counting every try; not a trade by itself", "unconfirmed": "passed once, the second period leans the same way but does not prove it",
                        "faded": "passed once, gone in the second period", "passes this test only": "beats a coin flip after the count, but other tests or earlier work disagree", "unexplained": "unusual, no explanation yet, not an edge", "weak": "looks good alone, fails once every try is counted", "no edge": "nothing beyond luck"},
                questions=qs, anomalies=sc["items"][:160], anomalies_total=len(sc["items"]), concepts=con, drift=dr)
