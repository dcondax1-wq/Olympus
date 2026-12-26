"""Similar days: for a session and a decision time, the past sessions that looked most alike at that time. Neighbours are always
older than the session asked about, and only features known by the decision time are compared."""
from __future__ import annotations

import datetime as dt

import numpy as np

from . import cal, sessions as S
from .stat import SEED, boot_ci, r4, spearman

TRAIN_END = "2025-01-01"          # scales and weights are learned on sessions before this day and then left alone
CHECK_END = "2026-07-01"
STAGES = {"00:00": "the evening before", "09:30": "at the cash open", "10:00": "after the first 30 minutes"}
SKIP = {"month", "tdm", "tdm_left", "after_holiday", "roll_week", "quad_week", "ev_ppi", "atr14_pts", "px_open", "regime", "nq_es_on", "smt_on", "gap_pct",
        "half_day", "vix_prev"}
TARGETS = ("rth_rng_atr", "rth_eff", "rest1000_atr", "trend_day", "close_loc")
K = 40


def feats(stage):
    lim = "08:00" if stage == "00:00" else stage
    return [f["id"] for f in S.F if f["knownAt"] <= lim and f["role"] == "context" and f["id"] not in SKIP
            and not (stage == "00:00" and f["knownAt"] == "02:00")]


def matrix(rows, ids):
    return np.array([[np.nan if r[i] is None else r[i] for i in ids] for r in rows], float)


def learn(rows, stage):
    ids = feats(stage)
    tr = [r for r in rows if r["date"] < TRAIN_END and r["ret_atr"] is not None and not r["half_day"]]
    X, Y = matrix(tr, ids), matrix(tr, TARGETS)
    med = np.nanmedian(X, 0)
    iqr = np.nanpercentile(X, 75, 0) - np.nanpercentile(X, 25, 0)
    sd = np.nanstd(X, 0)
    scale = np.where(iqr > .05 * sd, iqr / 1.35, sd) + 1e-9
    imp = np.array([[abs(spearman(X[:, i], Y[:, j])[0]) for j in range(len(TARGETS))] for i in range(len(ids))])
    noise = .8 / np.sqrt(len(tr))                       # the average absolute correlation of pure noise
    w = np.maximum(np.nan_to_num(imp).mean(1) - noise, 0) + .004      # a small floor: nothing is thrown away
    return dict(ids=ids, med=med, scale=scale, w=w / w.sum())


def distances(Z, q, w, share=.6):
    """Weighted distance of every row of Z to q over the features both have; inf when they share under `share` of the weight."""
    ok = np.isfinite(Z) & np.isfinite(q)
    d = np.where(ok, np.clip(np.nan_to_num(Z) - np.nan_to_num(q), -4, 4) ** 2, 0) @ w
    s = ok @ w
    return np.where(s >= share, np.sqrt(d / np.maximum(s, 1e-9)), np.inf)


class Model:
    def __init__(self, rows, stage, w=None):
        self.m, self.stage, self.rows = learn(rows, stage), stage, rows
        self.Z = (matrix(rows, self.m["ids"]) - self.m["med"]) / self.m["scale"]
        self.w = self.m["w"] if w is None else w
        self.usable = np.array([r["ret_atr"] is not None and not r["half_day"] for r in rows])
        rng = np.random.default_rng(SEED)
        a, b = rng.integers(20, len(rows), 4000), rng.integers(20, len(rows), 4000)
        self.ref = np.sort([distances(self.Z[[i]], self.Z[j], self.w)[0] for i, j in zip(a, b) if i != j])
        self.ref = self.ref[np.isfinite(self.ref)]

    def nearest(self, i, k=K, q=None, share=.6):
        """[(row index, distance, score)], strictly older than row i. score = % of random pairs of days that are less alike."""
        q = self.Z[i] if q is None else q
        d = distances(self.Z[:i], q, self.w, share)
        d[~self.usable[:i]] = np.inf
        o = np.argsort(d, kind="stable")[:k]
        o = o[np.isfinite(d[o])]
        return [(int(j), float(d[j]), 100 * (1 - np.searchsorted(self.ref, d[j]) / len(self.ref))) for j in o]


def check(rows, stage):
    """Did it help? Neighbour forecasts against what happened, on sessions after the training years, against two dumb rivals.
    Direction is always judged on the part of the day still ahead: at 10:00 that is 10:00 to the close, never the move already made."""
    ahead = "rest1000_atr" if stage == "10:00" else "ret_atr"
    learned = Model(rows, stage)
    equal = Model(rows, stage, np.full(len(learned.w), 1 / len(learned.w)))
    idx = [i for i, r in enumerate(rows) if TRAIN_END <= r["date"] < CHECK_END and learned.usable[i]]
    y = matrix(rows, ("rth_rng_atr", ahead))
    out, rng = {}, np.random.default_rng(SEED)
    act = y[idx]
    for name in ("learned", "equal", "random"):
        P, hit, cov = [], [], []
        for i in idx:
            if name == "random":
                pool = np.flatnonzero(learned.usable[:i])
                nb = rng.choice(pool, K, replace=False)
            else:
                nb = [j for j, *_ in (learned if name == "learned" else equal).nearest(i)]
            v = y[nb]
            P.append(np.nanmean(v[:, 0]))
            hit.append((np.nanmean(v[:, 1] > 0) > .5) == (y[i, 1] > 0))
            lo, hi = np.nanpercentile(v[:, 0], [10, 90])
            cov.append(lo <= y[i, 0] <= hi)
        c, n = spearman(np.array(P), act[:, 0])
        out[name] = dict(range_rank_corr=r4(c, 3), direction_right=r4(np.mean(hit), 3), range_inside_80=r4(np.mean(cov), 3), n=n,
                         direction_ci=boot_ci(np.array(hit, float)))
    out["line"] = (f"{len(idx)} sessions, {TRAIN_END[:7]} to 2026-06, judged {STAGES[stage]}: the size of the day matched its look-alikes with rank correlation "
                   f"{out['learned']['range_rank_corr']:.2f} (random days {out['random']['range_rank_corr']:.2f}); the direction still ahead was right {out['learned']['direction_right'] * 100:.0f}% of the time "
                   f"(a coin is 50%). Look-alikes tell you how big the day will be, not which way.")
    return out


def path(parts, d, atr):
    """Cash-session path in ATR from the 09:30 open, one value per 5 minutes, first value 0."""
    s = parts.get(dt.date.fromisoformat(d))
    if s is None or not atr:
        return None
    i, j = np.searchsorted(s[0], [S.O930, S.C1600])
    if i >= j or s[0][i] != S.O930:
        return None
    return [0.0] + [round(float(v), 3) for v in (s[4][i:j] - s[1][i]) / atr]


def summary(rows, nb):
    """What happened after the look-alikes, against all earlier days."""
    g = lambda f, rs: np.array([r[f] for r in rs if r[f] is not None], float)
    nr = [rows[j] for j, *_ in nb]
    allr = [r for r in rows if r["ret_atr"] is not None and not r["half_day"]]
    out = {}
    for f, name in (("ret_atr", "open to close"), ("rest1000_atr", "10:00 to close"), ("rth_rng_atr", "cash range"), ("mfe_up_atr", "furthest above the open"),
                    ("mfe_dn_atr", "furthest below the open"), ("hi_min", "minutes to the high"), ("lo_min", "minutes to the low")):
        v, b = g(f, nr), g(f, allr)
        out[f] = dict(name=name, p10=r4(np.percentile(v, 10), 3), p50=r4(np.median(v), 3), p90=r4(np.percentile(v, 90), 3), mean=r4(v.mean(), 3), ci=boot_ci(v),
                      base_p10=r4(np.percentile(b, 10), 3), base_p50=r4(np.median(b), 3), base_p90=r4(np.percentile(b, 90), 3))
    pr = {}
    for f, name in (("up", "closed above the open"), ("trend_day", "one-way trend day"), ("gap_filled", "gap filled"), ("took_pdh", "traded yesterday's high"),
                    ("took_pdl", "traded yesterday's low"), ("reversal_day", "reversal after the first hour"), ("brk_ok", "30-minute break held")):
        v = g(f, nr)
        if len(v) < 5:
            continue
        pr[f] = dict(name=name, p=r4(v.mean(), 3), ci=boot_ci(v), n=len(v), base=r4(g(f, allr).mean(), 3))
    v, b = g("rest1000_atr", nr) > 0, g("rest1000_atr", allr) > 0
    pr["rest_up"] = dict(name="rose from 10:00 to the close", p=r4(v.mean(), 3), ci=boot_ci(v.astype(float)), n=len(v), base=r4(b.mean(), 3))
    return dict(n=len(nr), stats=out, probs=pr)


def query(M, parts, i, show=20, share=.6):
    rows, nb = M.rows, M.nearest(i, share=share)
    r = rows[i]
    ids = M.m["ids"]
    have = np.isfinite(M.Z[i])
    if not nb:
        return None
    ni = [j for j, *_ in nb]
    p = path(parts, r["date"], r["atr14_pts"])
    days = [dict(date=rows[j]["date"], score=r4(s, 1), dist=r4(d, 3), ret_atr=rows[j]["ret_atr"], ret_pts=rows[j]["ret_pts"], rng_atr=rows[j]["rth_rng_atr"], up=rows[j]["up"],
                 trend_day=rows[j]["trend_day"], path=path(parts, rows[j]["date"], rows[j]["atr14_pts"])) for j, d, s in nb[:show]]
    pp = np.array([q for j in ni if (q := path(parts, rows[j]["date"], rows[j]["atr14_pts"])) and len(q) == 79])
    band = {k: [round(float(v), 3) for v in np.percentile(pp, q, axis=0)] for k, q in (("p10", 10), ("p50", 50), ("p90", 90))} if len(pp) > 9 else None
    why = sorted(((M.w[c], ids[c]) for c in range(len(ids)) if have[c]), reverse=True)[:8]
    return dict(date=r["date"], stage=M.stage, when=STAGES[M.stage], used=int(have.sum()), of=len(ids), missing=[ids[c] for c in np.flatnonzero(~have)],
                weight_used=r4(M.w[have].sum(), 3), best=r4(nb[0][2], 1), path=p, days=days, band=band, facts=[dict(id=f, value=r[f], weight=r4(w, 3)) for w, f in why],
                **summary(rows[:i], nb))


def run(rows, bars, upcoming):
    parts = S.split(bars)
    models = {s: Model(rows, s) for s in STAGES}
    last = max(i for i, r in enumerate(rows) if r["ret_atr"] is not None and not r["half_day"])
    qs = []
    up = next((i for i, r in enumerate(rows) if r["date"] == upcoming), None)
    if up is not None:
        qs.append(query(models["00:00"], parts, up, share=.3))
        if qs[0] and qs[0]["weight_used"] < .6:
            qs[0]["warning"] = (f"Only {qs[0]['used']} of {qs[0]['of']} facts are known for this session, because the bars of the session before it are not in the files yet. "
                                "Treat these look-alikes as rough.")
    part = [i for i in range(last + 1, len(rows)) if rows[i]["or30_ret_atr"] is not None]
    for i in part[-1:]:
        qs.append(query(models["10:00"], parts, i))
    qs += [query(models[s], parts, last) for s in ("09:30", "10:00")]
    lab = {f["id"]: f["label"] for f in S.F}
    M = models["10:00"]
    by = {rows[i]["date"]: [[rows[j]["date"], round(s)] for j, _, s in M.nearest(i, 10)] for i in range(270, len(rows)) if np.isfinite(M.Z[i]).mean() > .6}
    return dict(v=1, at=S.now(), kind="tested", source="data/NQ_5m.csv, ES_5m, Cboe, SqueezeMetrics",
                method="Weighted distance over the features known at the decision time. Weights learned on sessions before 2025: a feature counts more when it said more about the size, shape or direction of the day.",
                rule="Look-alikes are always older than the day asked about.", k=K, train_end=TRAIN_END,
                models={s: dict(when=STAGES[s], features=[dict(id=i, label=lab[i], w=r4(w, 5), med=r4(a, 5), scale=r4(b, 5)) for w, i, a, b in
                        sorted(zip(m.w, m.m["ids"], m.m["med"], m.m["scale"]), key=lambda t: -t[0])], ref=[r4(v, 4) for v in np.percentile(m.ref, range(0, 101, 2))]) for s, m in models.items()},
                distance="d = sqrt(sum(w * clip((x-med)/scale - (y-med)/scale, -4, 4)^2) / sum(w)) over features both days have, at least 60% of the weight. ref = percentiles 0,2..100 of random pairs; score = 100 - percentile of d.",
                checks={s: check(rows, s) for s in STAGES}, queries=[q for q in qs if q], byDate=by, byDateStage="10:00")
