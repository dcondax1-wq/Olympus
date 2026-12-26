"""s-bars: ATLAS and five near misses on volume / tick-proxy / range / Renko / Heikin-Ashi charts. Rules and pass marks: PREREG.md.

    python -X utf8 research/wave26/s-bars/run.py parity       # my detector on the 5m clock = the repo's own ATLAS generator
    python -X utf8 research/wave26/s-bars/run.py charts NQ    # every chart x strategy (also: ES)
    python -X utf8 research/wave26/s-bars/run.py chop 100     # random-chop placebo charts
    python -X utf8 research/wave26/s-bars/run.py one          # 2026 look on 1-minute source bars
    python -X utf8 research/wave26/s-bars/run.py phase 100    # addendum A: the 5m clock started 1-4 minutes later, and random 5m-speed charts
    python -X utf8 research/wave26/s-bars/run.py shake NQ 30 0-3   # addendum B: glue / nudge a few candles (parts 0-3 and 4-6; ES: 1-1)
    python -X utf8 research/wave26/s-bars/run.py starts       # addendum C: start minutes for the other rules, 10 / 15 min candles
    python -X utf8 research/wave26/s-bars/run.py score        # tables, reality check, verdicts -> results.json
Research only. Caches (trades) go to research/runs/_cache/s-bars, never committed."""
from __future__ import annotations

import json
import os
import pickle
import sys
from multiprocessing import get_context

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bars as B  # noqa: E402
import rules as R  # noqa: E402
H = R.H
CACHE = os.path.join(R.ROOT, "research", "runs", "_cache", "s-bars")
STRATS = ["SR", "MD", "EMA", "BOOK", "AMD", "ACDA", "ACDC", "IBX", "TURTLE"]
MAIN = ["C10", "C15", "HA", "VOL", "TICK", "RANGE", "RENKO"]
NEIGH = {"HA": ["HA10", "HA15"], **{k: [k + "-", k + "+"] for k in ("VOL", "TICK", "RANGE", "RENKO")}}
SIZES = {"-": 92, "": 138, "+": 207}
SLOW = {"-": 15, "": 23, "+": 35}
W = None


def specs(S, upto, sizes, slow=False):
    """name -> function building the chart. Range / Renko sizes are set by counting bars only."""
    out = {"C5": lambda: B.clock(S, 5), "C10": lambda: B.clock(S, 10), "C15": lambda: B.clock(S, 15), "HA": lambda: B.heikin(B.clock(S, 5)),
           "HA10": lambda: B.heikin(B.clock(S, 10)), "HA15": lambda: B.heikin(B.clock(S, 15))}
    if slow:      # the 1h trend rule: control C60, slower clock C120, Heikin-Ashi on 1h (30 min, 2h)
        out = {"C5": lambda: B.clock(S, 60), "C15": lambda: B.clock(S, 120), "HA": lambda: B.heikin(B.clock(S, 60)),
               "HA10": lambda: B.heikin(B.clock(S, 30)), "HA15": lambda: B.heikin(B.clock(S, 120))}
    f = {}
    for x, N in sizes.items():
        out["VOL" + x] = lambda N=N: B.cumulate(S, S.v, S.day_vol, N)
        out["TICK" + x] = lambda N=N: B.cumulate(S, S.path, S.day_path, N)
        f["RANGE" + x], f["RENKO" + x] = B.calibrate(S, B.rangebars, N, upto), B.calibrate(S, B.renko, N, upto)
        out["RANGE" + x] = lambda x=x: B.rangebars(S, f["RANGE" + x])
        out["RENKO" + x] = lambda x=x: B.renko(S, f["RENKO" + x])
    return out, f


def fast(C):
    V = W.view(C)
    sr, md, em = W.sr(V), W.md(V), W.ema(V)
    a, c = W.acd(V)
    return {"SR": sr, "MD": md, "EMA": em, "BOOK": R.book(sr + md + em), "AMD": W.amd(V), "ACDA": a, "ACDC": c, "IBX": W.ibx(V)}


def slim(T):
    return {k: R.frame(v, W.pv)[lambda d: [x for x in ("entry_t", "exit_t", "day", "side", "pts", "risk_pts", "stop", "qty", "usd", "usd1", "r", "m") if x in d]] for k, v in T.items()}


def _chart(job):
    nm, slow = job
    C = (SLOWS if slow else FAST)[nm]()
    T = {"TURTLE": W.turtle(W.view(C))} if slow else fast(C)
    return nm, slow, {"per_day": round(B.per_day(W.S, C, W.upto), 1), "T": slim(T)}


def charts(sym):
    global W, FAST, SLOWS
    W = R.World(sym)
    up = W.upto
    FAST, f1 = specs(W.S, up, SIZES)
    SLOWS, f2 = specs(W.S, up, SLOW, slow=True)
    with get_context("fork").Pool(4) as p:
        res = p.map(_chart, [(k, False) for k in FAST] + [(k, True) for k in SLOWS], chunksize=1)
    out = {"f": f1, "f_slow": f2, "bars": {}, "bars_slow": {}, "T": {}}
    for nm, slow, r in res:
        out["bars_slow" if slow else "bars"][nm] = r["per_day"]
        for s, t in r["T"].items():
            out["T"][(s, nm)] = t
    pickle.dump(out, open(os.path.join(CACHE, f"charts_{sym}.pkl"), "wb"))
    print(sym, "bars a day", out["bars"], out["bars_slow"], "f", {k: round(v, 4) for k, v in {**f1, **{'slow ' + k: v for k, v in f2.items()}}.items()})


def _chop(seed):
    a = slim(fast(B.chop(W.S, SIZES[""], seed)))
    a.update(slim({"TURTLE": W.turtle(W.view(B.chop(W.S, SLOW[""], 10000 + seed)))}))
    return seed, {k: v[["day", "usd"]].groupby("day").usd.sum() if len(v) else pd.Series(dtype=float) for k, v in a.items()}


def chop(n):
    global W
    W = R.World("NQ")
    with get_context("fork").Pool(4) as p:
        res = dict(p.imap_unordered(_chop, range(n), chunksize=1))
    pickle.dump(res, open(os.path.join(CACHE, "chop.pkl"), "wb"))
    print("random charts", len(res))


SHAKES = [("merge", x) for x in (0.05, 0.10, 0.20, 0.30)] + [("nudge", x) for x in (1, 2, 4)]


def _shake(job):
    (kind, x), seed = job
    T = slim(fast(getattr(B, kind)(W.S, x, 30000 + seed)))
    return job, {k: v[["entry_t", "day", "side", "usd", "r"]] if len(v) else v for k, v in T.items()}


def shake(sym, n, part):
    """part: which shakes ("0-3" etc.), so parts can run side by side."""
    global W
    W = R.World(sym)
    a, z = map(int, part.split("-"))
    with get_context("fork").Pool(2) as p:
        res = dict(p.imap_unordered(_shake, [(s, k) for s in SHAKES[a:z + 1] for k in range(n)], chunksize=1))
    pickle.dump(res, open(os.path.join(CACHE, f"shake_{sym}_{part}.pkl"), "wb"))
    print(sym, part, len(res))


# ------------------------------------------------------------------------------------------------ 2026, 1-minute source
class World1(R.World):
    """Same rules, chart built from 1-minute bars (2026). Windows without clean 1m bars stay one 5m bar. Exits walked minute by minute."""

    def __init__(self):
        super().__init__("NQ")
        X = self.SM.Ctx(self.M, None)
        k5 = X.Xk
        v1 = pd.read_csv(os.path.join(R.ROOT, "data", "NQ_1m.csv")).drop_duplicates("time").set_index("time").volume
        full = X.full5[k5]
        i0 = int(np.searchsorted(X.Xt, H._ts("2025-12-28 18:00")))
        cut = slice(i0, None)
        v = np.where(full, v1.reindex(X.Xt).fillna(0).to_numpy(), self.S.v[k5])
        sid = self.S.sid[k5][cut]
        self.S5, self.sid0 = self.S, int(sid[0])
        self.S1 = B.Src(X.Xt[cut], X.Xo[cut], X.Xh[cut], X.Xl[cut], X.Xc[cut], v[cut], X.Xm[cut], sid)
        self.end1 = X.Xe[cut]
        k = k5[cut]
        done = self.end1 == self.S5.t[k] + 300
        kk = np.where(done, k, k - 1)                                    # the last 5m bar closed when this minute closes
        self._c = self.d["t15"][kk], self.d["t60"][kk], self.d["dow"][k]
        last = pd.Series(np.arange(len(k))).groupby(k).last()
        self.kmap = last.reindex(np.arange(self.S5.n)).ffill().fillna(-1).astype(int).to_numpy()
        self.share = float(full[cut].mean())

    ctx15 = property(lambda s: s._c[0])
    ctx60 = property(lambda s: s._c[1])
    dow = property(lambda s: s._c[2])

    def walk(self, i, dr, e, stop, tgt, be=None, tc=False):
        """Exit on the 1m stream (dir space). Same rules as the members: stop first, 15-minute check, breakeven, flat 15:55."""
        S, risk, cur, mfe, moved, cut, chk = self.S1, e - stop, stop, 0.0, False, False, not tc
        t0, s = S.t[i], S.sid[i]
        j = i
        while j < S.n and S.sid[j] == s and not (955 <= S.mod[j] < 1080):
            op = dr * S.o[j]
            hi, lo = (S.h[j], S.l[j]) if dr > 0 else (-S.l[j], -S.h[j])
            if cut:
                return j, op - 0.25 - e
            if lo <= cur:
                return j, (min(op, cur) if j > i else cur) - 0.25 - e
            if hi >= tgt:
                return j, (max(op, tgt) if j > i else tgt) - e
            mfe = max(mfe, hi - e)
            if be is not None and not moved and hi >= e + risk:
                cur, moved = e + be, True
            if not chk and self.end1[j] >= t0 + 900:
                chk = True
                cut = not moved and mfe < 0.5 * risk and dr * S.c[j] < e - 0.3 * risk
            j += 1
        return j - 1, dr * S.c[j - 1] - 0.25 - e

    def trades(self, C):
        S = self.S1
        V = self.view(C, S)
        vm, o18 = self.sd["vixmove"], self.sd["open18"]
        def vix(s, dr, e, risk):
            if not vm.get(s):
                return None
            q = dr * o18[s] + vm[s] - e
            return None if q < 1.5 * risk else e + min(q, 8 * risk)
        def take(cands, nm, win, tgt, be=None, tc=False, skip=lambda x: False):
            out, day, busy = [], set(), -1
            for z, dr, stop in cands:
                i = z + 1
                if i >= S.n or S.sid[i] != S.sid[z] or i <= busy or S.sid[i] in day or not any(a <= S.mod[i] < b for a, b in win):
                    continue
                e = dr * S.o[i] + 0.25
                risk = e - stop
                if not 6 <= risk <= 80:
                    continue
                t = tgt(int(S.sid[i]), dr, e, risk)
                if t is None:
                    continue
                j, pts = self.walk(i, dr, e, stop, t, be, tc)
                day.add(S.sid[i]); busy = j
                out.append({"i": i, "j": j, "entry_t": int(S.t[i]), "exit_t": int(self.end1[j]), "day": self.days[S.sid[i]], "side": dr, "entry": dr * e,
                            "stop": dr * stop, "pts": pts, "risk_pts": risk, "m": nm})
            return out
        sr = sorted((z, dr, dr * st) for z, dr, st, *_ in self.sr_signals(V, S))
        dep = self.mc["flt"]["depth"]
        md = [(q["j"], q["dir"], q["dir"] * q["stops"]["ext"]) for q in self.md_signals(V, S, self.kmap) if q["f"]["depth"] >= dep]
        T = {"SR": take(sr, "SR", [self.SR.WINDOWS[self.key["win"]]], lambda s, d, e, r: e + self.key["tg"] * r, tc=True),
             "MD": take(md, "MD", self.SM.KZ[self.mc["flt"]["kz"]], vix, tc=True),
             "EMA": take(self.ema_signals(V, S), "EMA", [(0, 1440)], vix, be=self.EX["beo"])}
        T["BOOK"] = R.book(T["SR"] + T["MD"] + T["EMA"])
        return T


def one():
    global W
    W = World1()
    S = W.S1
    # sid restarts: view() and levels use the full session numbers, bars.py uses its own session bounds
    N = {"": 276}
    sp, f = specs(S, S.n, N)
    out = {"f": f, "share_1m": W.share, "bars": {}, "T": {}}
    for nm in ("C5", "HA", "VOL", "TICK", "RANGE", "RENKO"):
        C = sp[nm]()
        out["bars"][nm] = round(B.per_day(S, C), 1)
        for s, t in W.trades(C).items():
            out["T"][(s, nm)] = R.frame(t, 2.0, start="2026-01-01")
    pickle.dump(out, open(os.path.join(CACHE, "one.pkl"), "wb"))
    for s in ("SR", "MD", "EMA", "BOOK"):
        print(s, {nm: (len(out["T"][(s, nm)]), round(out["T"][(s, nm)].usd.sum())) for nm in out["bars"]})
    print(out["bars"], "share of clean 1m", round(W.share, 3))


def _shift(S, k):
    """5-minute candles that start k minutes after the clock ones (1m source)."""
    b = S.sid.astype(np.int64) * 10000 + ((S.mod - 1080) % 1440 - k + 5) // 5
    return B._group(S, np.r_[np.flatnonzero(np.diff(b)), S.n - 1])


def others1(C):
    """AMD, ACD A / C, IB extension on a 1m-source chart: signals known at the minute close, exits walked on 1m bars, same rules."""
    S, S5 = W.S1, W.S5
    sig = {}
    sim = W._sim
    W._sim = lambda s, nm: sig.setdefault(nm, s) or []
    W.S = S                                             # the detectors read levels and entry prices from W.S
    try:
        V = W.view(C, S)
        shift = int(V["sess"][0][0])                    # their session loops index S.st / S.en by session number
        st, en = S.st, S.en
        S.st, S.en = np.r_[np.zeros(shift, np.int64), st], np.r_[np.zeros(shift, np.int64), en]
        W.bar_s = 60
        W.amd(V); W.acd(V); W.ibx(V)
    finally:
        W.S, W._sim, W.bar_s = S5, sim, 300
        S.st, S.en = st, en
    out = {}
    for nm, q in sig.items():
        rows = []
        for x in q:
            i = int(np.searchsorted(S.t, x["time"]))
            dr = x["side"]
            if i >= S.n or not (S.mod[i] < 955):
                continue
            e, stop = dr * S.o[i] + 0.25, dr * x["stop"]
            if e - 0.25 <= stop:
                continue
            tgt = dr * x["target"] if np.isfinite(x["target"]) else np.inf
            j, pts = W.walk(i, dr, e, stop, tgt)
            if np.isfinite(tgt) and pts >= tgt - e:
                pts -= 0.25                             # harness rule for these: one tick on the target fill too
            rows.append({"entry_t": int(S.t[i]), "exit_t": int(W.end1[j]), "day": W.days[S.sid[i]], "side": dr, "stop": x["stop"], "pts": pts, "risk_pts": e - 0.25 - stop, "m": nm})
        out[nm] = rows
    return out


def _o1(k):
    return k, {s: R.frame(t, 2.0, start="2026-01-01") for s, t in others1(_shift(W.S1, k)).items()}


def _o5(job):
    m, k = job
    return job, slim(fast(_shift5(W.S, m, k)))


def _shift5(S, m, k):
    """m-minute candles started k minutes after the clock ones (5m source)."""
    b = S.sid.astype(np.int64) * 10000 + ((S.mod - 1080) % 1440 - k + m) // m
    return B._group(S, np.r_[np.flatnonzero(np.diff(b)), S.n - 1])


def starts():
    global W
    W = World1()
    with get_context("fork").Pool(4) as p:
        a = dict(p.imap_unordered(_o1, range(5)))
    W = R.World("NQ")
    with get_context("fork").Pool(4) as p:
        b = dict(p.imap_unordered(_o5, [(10, 0), (10, 5), (15, 0), (15, 5), (15, 10)]))
    pickle.dump({"one": a, "five": b}, open(os.path.join(CACHE, "starts.pkl"), "wb"))
    print({s: [(len(a[k][s]), round(a[k][s].usd.sum())) for k in range(5)] for s in a[0]})


def _p1(job):
    kind, k = job
    C = _shift(W.S1, k) if kind == "shift" else B.chop(W.S1, 276, 20000 + k)
    return job, {s: R.frame(t, 2.0, start="2026-01-01") for s, t in W.trades(C).items()}


def phase(n):
    global W
    W = World1()
    with get_context("fork").Pool(4) as p:
        res = dict(p.imap_unordered(_p1, [("shift", k) for k in range(5)] + [("rand", k) for k in range(n)], chunksize=1))
    pickle.dump(res, open(os.path.join(CACHE, "phase.pkl"), "wb"))
    for s in ("SR", "MD", "EMA", "BOOK"):
        r = np.array([res[("rand", k)][s].usd.sum() for k in range(n)])
        c = res[("shift", 0)][s].usd.sum()
        print(s, "start :00..:04", [(len(res[("shift", k)][s]), round(res[("shift", k)][s].usd.sum())) for k in range(5)],
              "random mean / p5 / p95 / max", r.mean().round(), np.percentile(r, [5, 95]).round(), r.max().round(), "beats", (c > r).mean())


def parity():
    from tools import atlas_es as A
    import subprocess, tempfile
    out = {}
    for sym in ("NQ", "ES"):
        p = os.path.join(tempfile.mkdtemp(), "ref.json")
        subprocess.run([sys.executable, "-X", "utf8", A.__file__, "members", sym, p], check=True, stdout=subprocess.DEVNULL)
        ref = json.load(open(p))
        w = R.World(sym)
        V = w.view(B.clock(w.S, 5))
        for nm, fn in (("SR", w.sr), ("MD", w.md), ("EMA", w.ema)):
            T = [x for x in fn(V) if nm != "EMA" or "2021-11-01" <= x["day"] <= "2026-10-31"]
            a = {(x["entry_t"], x["dir"]): x["pts"] for x in ref[nm]}
            b = {(x["entry_t"], x["side"]): x["pts"] for x in T}
            out[f"{sym} {nm}"] = {"repo": len(a), "mine": len(b), "same_trade_and_points": sum(abs(a[k] - b.get(k, 1e9)) < 0.01 for k in a)}
    json.dump(out, open(os.path.join(HERE, "parity.json"), "w"), indent=1)
    print(out)


if __name__ == "__main__":
    os.makedirs(CACHE, exist_ok=True)
    c = sys.argv[1]
    if c == "score":
        import score
        score.main()
    else:
        {"parity": parity, "one": one, "charts": lambda: charts(sys.argv[2]), "chop": lambda: chop(int(sys.argv[2])), "phase": lambda: phase(int(sys.argv[2])), "starts": starts,
         "shake": lambda: shake(sys.argv[2], int(sys.argv[3]), sys.argv[4])}[c]()
