"""Market environments found by statistics: a hidden Markov model, never told what a "regime" is.

What it sees at each close: size of the cash range, VXN, whether ranges are growing or shrinking, the day's move against its own
recent volatility, and the direction and one-sidedness of the last ten sessions. The label a session carries in the table was made the evening before with a model fitted only on earlier
sessions (refitted every six months) and with filtered, not smoothed, odds. States are numbered by volatility, 0 = calmest.
"""
from __future__ import annotations

import bisect
import datetime as dt

import numpy as np

from . import sessions as S
from .stat import SEED, boot_ci, diff_p, holm, r4

MIN_FIT = 250
OBS = [("rng", "size of the cash range"), ("vxn", "VXN"), ("move", "the day's move against recent volatility"),
       ("trend", "direction and one-sidedness of the last 10 sessions"), ("grow", "range against the last 20 sessions")]


def observations(rows, vxn):
    """(dates, X): one line per finished session, only things known by that evening."""
    ds, vs = vxn["date"].tolist(), vxn["close"].tolist()
    out, dates, cc, rg = [], [], [], []
    for r in rows:
        if r["cc_ret_pct"] is None:
            continue
        cc.append(r["cc_ret_pct"])
        rg.append(r["rth_rng_pts"] / r["px_open"] * 100)
        i = bisect.bisect_right(ds, r["date"]) - 1
        if len(cc) < 21 or i < 0:
            continue
        sd = np.std(cc[-21:-1], ddof=1)
        l10 = np.array(cc[-10:])
        out.append([np.log(max(.05, rg[-1])), np.log(vs[i]), np.clip(cc[-1] / sd, -4, 4), l10.sum() / np.abs(l10).sum(),
                    np.log(np.mean(rg[-5:]) / np.mean(rg[-21:-1]))])
        dates.append(r["date"])
    return dates, np.array(out)


def _logb(X, mu, var):
    return -.5 * (((X[:, None] - mu) ** 2 / var) + np.log(2 * np.pi * var)).sum(2)


def forward(X, m):
    """Filtered odds and log likelihood per step. p[t] uses X[..t] only."""
    lb = _logb(X, m["mu"], m["var"])
    mx = lb.max(1)
    B = np.exp(lb - mx[:, None])
    a, ll, prev = np.empty_like(B), np.empty(len(X)), None
    for t in range(len(X)):
        p = (m["pi"] if t == 0 else prev @ m["A"]) * B[t]
        s = p.sum()
        prev = a[t] = p / s
        ll[t] = np.log(s) + mx[t]
    return a, ll, B


def fit(X, k, start=None, iters=60, restarts=3):
    best = None
    rng = np.random.default_rng(SEED)
    for r in range(1 if start else restarts):
        if start:
            m = {q: v.copy() for q, v in start.items()}
        else:
            q = np.argsort(X[:, 0] + X[:, 1] + rng.normal(0, .15 * r + 1e-9, len(X)))
            lab = np.empty(len(X), int)
            lab[q] = np.arange(len(X)) * k // len(X)
            m = dict(mu=np.array([X[lab == j].mean(0) for j in range(k)]), var=np.array([X[lab == j].var(0) + .02 for j in range(k)]),
                     A=np.full((k, k), .1 / max(1, k - 1)) + np.eye(k) * (.9 - .1 / max(1, k - 1)), pi=np.full(k, 1 / k))
            m["A"] /= m["A"].sum(1, keepdims=True)
        last = -np.inf
        for _ in range(iters):
            a, ll, B = forward(X, m)
            b = np.ones_like(a)
            for t in range(len(X) - 2, -1, -1):
                b[t] = m["A"] @ (B[t + 1] * b[t + 1])
                b[t] /= b[t].sum()
            g = a * b
            g /= g.sum(1, keepdims=True)
            xi = a[:-1, :, None] * m["A"] * (B[1:] * b[1:])[:, None, :]
            xi /= xi.sum((1, 2), keepdims=True)
            w = g.sum(0) + 1e-9
            mu = (g.T @ X) / w[:, None]
            var = np.maximum((g.T @ X ** 2) / w[:, None] - mu ** 2, .02)
            A = xi.sum(0) + 1.0 / k                     # a light prior keeps every move possible
            m = dict(mu=mu, var=var, A=A / A.sum(1, keepdims=True), pi=(g[0] + .05) / (g[0] + .05).sum())
            if abs(ll.sum() - last) < .05:
                break
            last = ll.sum()
        if best is None or ll.sum() > best[0]:
            best = (ll.sum(), m)
    m = best[1]
    o = np.argsort(m["mu"][:, 0] + m["mu"][:, 1])       # calm to wild
    return dict(mu=m["mu"][o], var=m["var"][o], A=m["A"][np.ix_(o, o)], pi=m["pi"][o])


def zscale(X):
    return X.mean(0), X.std(0) + 1e-9


def walk(dates, X, k, step=126):
    """For each finished session: odds of each state, using a model fitted only on sessions before the block. -> (odds, fam)."""
    n = len(X)
    P, fam, m = np.full((n, k), np.nan), np.full(n, np.nan), None
    for a in range(MIN_FIT, n, step):
        mu, sd = zscale(X[:a])
        Z = (X[:min(n, a + step)] - mu) / sd
        m = fit(Z[:a], k)
        p, ll, _ = forward(Z, m)
        P[a:a + step] = p[a:a + step]
        base = np.sort(ll[50:a])
        fam[a:a + step] = np.searchsorted(base, ll[a:a + step]) / len(base) * 100
    return P, fam


def choose_k(X, split):
    """Fit before the split, score what follows: average log likelihood a session. More states must earn their keep."""
    mu, sd = zscale(X[:split])
    Z = (X - mu) / sd
    out = []
    for k in range(1, 7):
        m = fit(Z[:split], k)
        ll = forward(Z, m)[1][split:]
        out.append(dict(k=k, heldout=r4(ll.mean()), se=r4(ll.std() / np.sqrt(len(ll)))))
    return out


def label(rows, daily, k):
    """Adds r['regime'] (the state after the last finished session, known before today opens) and returns the working parts."""
    dates, X = observations(rows, daily["vxn"])
    P, fam = walk(dates, X, k)
    pos = {d: i for i, d in enumerate(dates)}
    for r in rows:
        i = bisect.bisect_left(dates, r["date"]) - 1
        r["regime"] = None
        if i >= 0 and np.isfinite(P[i, 0]) and (dt.date.fromisoformat(r["date"]) - dt.date.fromisoformat(dates[i])).days <= 5:
            r["regime"] = int(P[i].argmax())
    return dates, X, P, fam, pos


ARCH = [("long_day", "Buy the 09:30 open, sell the close", lambda r: r["ret_pts"]),
        ("follow30", "Follow the first 30 minutes to the close", lambda r: None if None in (r["rest1000_atr"], r["or30_ret_atr"]) or not r["or30_ret_atr"]
         else np.sign(r["or30_ret_atr"]) * r["rest1000_atr"] * r["atr14_pts"]),
        ("fade_gap", "Fade the opening gap to the close", lambda r: None if None in (r["gap_atr"], r["ret_pts"]) or abs(r["gap_atr"]) < .1
         else -np.sign(r["gap_atr"]) * r["ret_pts"]),
        ("follow_on", "Follow the overnight move to the close", lambda r: None if None in (r["on_ret_atr"], r["ret_pts"]) or abs(r["on_ret_atr"]) < .1
         else np.sign(r["on_ret_atr"]) * r["ret_pts"])]
COST = 1.45      # points a round trip on one MNQ: $1.90 fees + 1 tick each side ($1.00), at $2 a point


def _name(j, k, means, vol_rank):
    """Plain words from what the state looked like: (trend, grow) averages and its place in the volatility order."""
    trend, grow = means
    if vol_rank == k - 1:
        return "Storm"
    if trend > .12:
        return "Quiet climb" if vol_rank == 0 else "Steady climb"
    if trend < -.12:
        return "Slide, ranges growing" if grow > .05 else "Slow slide"
    return "Loud but settling" if grow < -.05 else "Sideways"


def run(rows, daily, holdout="2026-07-01"):
    dates, X = observations(rows, daily["vxn"])
    split = bisect.bisect_left(dates, "2024-07-01")
    end = bisect.bisect_left(dates, holdout)
    sel = choose_k(X[:end], split)
    top = max(sel, key=lambda s: s["heldout"])
    k = min(s["k"] for s in sel if s["heldout"] >= top["heldout"] - top["se"])       # simplest model within one standard error
    k = max(k, 2)
    dates, X, P, fam, pos = label(rows, daily, k)
    use = [r for r in rows if r["regime"] is not None and r["ret_pts"] is not None and not r["half_day"]]
    col = lambda f, rs=use: np.array([np.nan if r[f] is None else r[f] for r in rs], float)
    reg = col("regime").astype(int)
    rng_pct = np.array([r["rth_rng_pts"] / r["px_open"] * 100 for r in use])
    lab = np.where(np.isfinite(P[:, 0]), np.nan_to_num(P).argmax(1), -1)
    runs, a = {j: [] for j in range(k)}, None
    seq = lab[lab >= 0]
    cuts = np.flatnonzero(np.diff(seq)) + 1
    for part in np.split(seq, cuts):
        runs[int(part[0])].append(len(part))
    trans = np.zeros((k, k))
    for x, y in zip(seq[:-1], seq[1:]):
        trans[x, y] += 1
    states, used = [], set()
    arch = {i: np.array([np.nan if r["date"] >= holdout or (v := f(r)) is None else v - COST for r in use], float) for i, _, f in ARCH}
    for j in range(k):
        q = reg == j
        if q.sum() == 0:
            states.append(dict(id=j, name=f"State {j}", n=0))
            continue
        s = dict(id=j, n=int(q.sum()), share=r4(q.mean()), range_pct=r4(rng_pct[q].mean()), range_pts=r4(np.median(col("rth_rng_pts")[q]), 1),
                 vix=r4(np.nanmean(col("vix_prev")[q]), 1), vxn=r4(np.nanmean(col("vxn_prev")[q]), 1), up=r4(np.nanmean(col("up")[q])),
                 ret_pct=r4(np.nanmean(col("ret_pct")[q])), ret_ci=boot_ci(col("ret_pct")[q]), trend_day=r4(np.nanmean(col("trend_day")[q])),
                 reversal_day=r4(np.nanmean(col("reversal_day")[q])), eff=r4(np.nanmean(col("rth_eff")[q])),
                 gap_filled=r4(np.nanmean(col("gap_filled")[q])), brk_ok=r4(np.nanmean(col("brk_ok")[q])),
                 runs=len(runs[j]), avg_run=r4(np.mean(runs[j]), 1) if runs[j] else None, median_run=r4(np.median(runs[j]), 1) if runs[j] else None,
                 longest_run=int(max(runs[j])) if runs[j] else None,
                 next=[r4(v) for v in (trans[j] / trans[j].sum() if trans[j].sum() else trans[j])],
                 by_year={y: int(sum(1 for r, z in zip(use, q) if z and r["date"][:4] == y)) for y in sorted({r["date"][:4] for r in use})})
        xs = X[lab == j]
        s["vxn_now"], s["trend10"], s["range_vs_20"] = r4(np.exp(xs[:, 1].mean()), 1), r4(xs[:, 3].mean(), 2), r4(np.exp(xs[:, 4].mean()), 2)
        s["name"] = _name(j, k, (xs[:, 3].mean(), xs[:, 4].mean()), j)
        if s["name"] in used:
            s["name"] += f" ({j})"
        used.add(s["name"])
        s["line"] = (f"Average cash range {s['range_pct']:.2f}% ({s['range_pts']:.0f} points at the middle), VXN {s['vxn']:.0f}, closed up {s['up'] * 100:.0f}% of days, "
                     f"one-way trend days {s['trend_day'] * 100:.0f}%.")
        s["ideas"] = []
        for i, nm, _ in ARCH:
            x = arch[i]
            v = x[q & np.isfinite(x)]
            d, p, _n = diff_p(x, q, n=1000)
            s["ideas"].append(dict(id=i, name=nm, n=len(v), mean_pts=r4(v.mean(), 2), usd_per_mnq=r4(v.mean() * 2, 2), ci_pts=boot_ci(v), p_vs_rest=r4(p)))
        states.append(s)
    cells = [c for s in states for c in s.get("ideas", ()) if c["p_vs_rest"] is not None]
    for c, h in zip(cells, holm([c["p_vs_rest"] for c in cells])):
        c["p_adjusted"], c["holds"] = r4(h), bool(h < .05 and c["ci_pts"][0] > 0)
    good = [f"{c['name']} in {s['name']}" for s in states for c in s.get("ideas", ()) if c.get("holds")]
    verdict = ("After counting all " + str(len(cells)) + " state and idea pairs, " + ("these still stand out: " + "; ".join(good) if good else
               "no simple idea earns reliably more in one environment than in the others. The environments tell you how big the day will be, not which way it goes") + ".")
    # what a change of state looks like the day before
    chg = [(i, dates[i]) for i in range(1, len(dates)) if lab[i] >= 0 and lab[i - 1] >= 0 and lab[i] != lab[i - 1]]
    up = [i for i, _ in chg if lab[i] > lab[i - 1]]
    dn = [i for i, _ in chg if lab[i] < lab[i - 1]]
    Z = (X - X.mean(0)) / X.std(0)
    causes = [dict(what=t, up=r4(Z[up, c].mean() - Z[[i - 1 for i in up], c].mean(), 2), down=r4(Z[dn, c].mean() - Z[[i - 1 for i in dn], c].mean(), 2))
              for c, (_, t) in enumerate(OBS)] if up and dn else []
    evd = {r["date"]: r["ev_any"] for r in rows}
    # which inputs separate the states most: variance between states / total
    sep = []
    ok = lab >= 0
    for c, (i, t) in enumerate(OBS):
        x = X[ok, c]
        g = np.array([x[lab[ok] == j].mean() if (lab[ok] == j).any() else 0 for j in range(k)])
        sep.append(dict(id=i, what=t, share=r4(((g[lab[ok]] - x.mean()) ** 2).mean() / x.var())))
    sep.sort(key=lambda s: -s["share"])
    last = len(dates) - 1
    cur = dict(after=dates[last], state=int(lab[last]), name=states[int(lab[last])]["name"], odds=[r4(v) for v in P[last]], familiarity=r4(fam[last], 1),
               since=dates[last - next((z for z in range(last + 1) if lab[last - z] != lab[last]), last + 1) + 1])
    cur["unfamiliar"] = bool(fam[last] < 2)
    recent = fam[-20:]
    cur["odd_days_20"] = int((recent < 5).sum())
    cur["line"] = (f"After the {cur['after']} close the model put {max(P[last]) * 100:.0f}% on \"{cur['name']}\". {cur['odd_days_20']} of the last 20 sessions were stranger than "
                   f"95% of the past it had learned from (1 is normal).")
    out = dict(v=1, at=S.now(), kind="tested", method="Gaussian hidden Markov model on 5 facts a session, refitted every 126 sessions on earlier data only, filtered odds",
               inputs=[t for _, t in OBS], k=k, selection=sel, selection_note=f"Fitted before 2024-07, scored on 2024-07 to 2026-06; the simplest model within one standard error of the best was kept ({k} states). 2026-07 onward was not used to choose.",
               verdict=verdict, tests=len(cells), states=states, transitions=[[r4(v) for v in (t / t.sum() if t.sum() else t)] for t in trans], drivers=sep,
               changes=dict(n=len(chg), up=len(up), down=len(dn), what_moved=causes,
                            event_share=r4(np.mean([evd.get(d, 0) for _, d in chg])) if chg else None, event_base=r4(np.mean([r["ev_any"] for r in use]))),
               current=cur, timeline=[[d, int(l), r4(P[i].max(), 2), r4(fam[i], 0)] for i, (d, l) in enumerate(zip(dates, lab)) if l >= 0],
               source="data/NQ_5m.csv, data/VXN_1d.csv",
               note="The state of a session is decided the evening before. The point results of the four simple ideas are after costs for 1 MNQ, stop at 2026-06-30 (later sessions are the protected holdout) and are descriptions, not strategies.")
    return out
