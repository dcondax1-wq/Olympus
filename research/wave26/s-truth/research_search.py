"""Test 4c: the search itself on no-pattern markets. A small grid per member (3,072 + 3,456 + 1,920 versions), the original pick rule
(best Jan-Jun t, 1-5 trades a week, 2025 and 2021-24 not negative), then the three picks as one book. -> $ATL_TMP/search_null.jsonl
    python3 -X utf8 research_search.py 100 4 | check"""
import ctypes, itertools, json, math, os, subprocess, sys, time
from multiprocessing import Pool
import numpy as np
import lib as L

TMP = os.environ["ATL_TMP"]
SO = os.path.join(TMP, "kern.so")
if not os.path.exists(SO):
    subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", SO, os.path.join(L.HERE, "kern.c")], check=True)
_k = ctypes.CDLL(SO).walk
_d, _p, _i = ctypes.c_double, ctypes.c_void_p, ctypes.c_int
_k.argtypes = [_p, _p, _p, _p, _i, _d, _d, _d, _d, _i, _d, _d, _i, _d, _p, _p]
_px, _kd = ctypes.c_double(), ctypes.c_int()
KN = ("STOP", "BE", "TARGET", "FLAT", "CUT")
PATH = os.path.join(TMP, "search_null.jsonl")
H1, H2, Y25, Y24 = ("2026-01-01", "2026-06-30"), ("2026-07-01", "2026-10-16"), ("2025-01-01", "2025-12-31"), (L.SINCE, "2024-12-31")


class Tape:
    def __init__(self, G):
        d = G.d
        self.A = {1: [np.ascontiguousarray(d[k]) for k in "ohlc"], -1: [np.ascontiguousarray(-d[k]) for k in "olhc"]}
        self.A[-1] = [np.ascontiguousarray(-d["o"]), np.ascontiguousarray(-d["l"]), np.ascontiguousarray(-d["h"]), np.ascontiguousarray(-d["c"])]
        self.P = {s: [a.ctypes.data for a in v] for s, v in self.A.items()}
        self.flat, self.sid = d["flat_idx"], d["sid"]

    def go(self, k, dr, e, stop, risk, tgt, be=None, beo=0.0, tc=False):
        nb = int(self.flat[self.sid[k]]) - k + 1
        if nb <= 0:
            return None
        p = self.P[dr]
        off = _k(p[0] + 8 * k, p[1] + 8 * k, p[2] + 8 * k, p[3] + 8 * k, nb, e, stop, risk, tgt, be is not None, be or 0.0, beo, bool(tc), L.TICK, ctypes.addressof(_px), ctypes.addressof(_kd))
        return _px.value - e, off, KN[_kd.value]


def tstat(r):
    s = r.std(ddof=1) if len(r) > 2 else 0
    return r.mean() / s * math.sqrt(len(r)) if s > 0 else -9


KEEP = False             # s-relearn: also keep every version's trades


class Best:
    """Keeps the best version under the original pick rule, and the best without the 2021-25 screen."""

    def __init__(self, per, weeks):
        self.per, self.wk, self.n, self.b, self.b0 = per, weeks, 0, (-9, None), (-9, None)

    def add(self, day_i, r, pay):
        self.n += 1
        if KEEP:
            self.__dict__.setdefault("all", []).append((day_i, r, pay))
        q = {k: r[(day_i >= a) & (day_i <= z)] for k, (a, z) in self.per.items()}
        h = q["H1"]
        if len(h) < 25 or not (1 <= len(h) / self.wk <= 5):
            return
        t = tstat(h)
        if t > self.b0[0]:
            self.b0 = (t, pay)
        if t > self.b[0] and q["Y25"].sum() >= 0 and q["Y24"].sum() >= 0:
            self.b = (t, pay)


def search(G):
    d, SE, SM, SR = G.d, G.SE, G.SM, G.SR
    tp = Tape(G)
    days = d["days"]
    ix = lambda a, z: (int(np.searchsorted(days, a)), int(np.searchsorted(days, z, side="right")) - 1)
    per = {"H1": ix(*H1), "Y25": ix(*Y25), "Y24": ix(*Y24)}
    wk = 181 / 7
    lo, hi = ix(L.SINCE, L.END)
    out, got = {}, {}
    # ---- EMA
    df = SE.candidates()
    c = {k: df[k].to_numpy() for k in ("dir", "ei", "e", "stop", "risk")}
    csid = d["sid"][c["ei"]]
    ex = {}
    for tg, be, tc in itertools.product(("vix", 3.0), (None, 1.0), (False, True)):
        ex[(tg, be, tc)] = [np.full(len(df), np.nan), np.zeros(len(df), int), np.zeros(len(df), object)]
    loose = SE.entry_mask(df, {"win": "all", "trend": "none", "pull": "any", "sweep": 0, "disp": 0.0}) & (csid >= lo) & (csid <= hi) & (c["ei"] >= 0)
    for i in np.flatnonzero(loose):
        k, dr, e, s, rk, sd = int(c["ei"][i]), int(c["dir"][i]), float(c["e"][i]), float(c["stop"][i]), float(c["risk"][i]), csid[i]
        vm = d["vmove"][sd]
        rr = (dr * d["open18"][sd] + vm - e) / rk
        for (tg, be, tc), a in ex.items():
            if tg == "vix":
                if not rr >= 1.5:
                    continue
                T = e + min(rr, 8.0) * rk
            else:
                T = e + tg * rk
            w = tp.go(k, dr, e, s, rk, T, be, 1.25, tc)
            if w:
                a[0][i], a[1][i], a[2][i] = (w[0] - 0.95) / rk, w[1], w[2]
    B = Best(per, wk)
    for win, tr, pu, sw, rg, dp in itertools.product(("lon", "lonny", "am", "ny"), ("t15", "t60", "t15_60", "all3"), ("e21", "e50", "any"), (0, 1), ("none", "nomon"), (0.0, 0.5)):
        m = SE.entry_mask(df, {"win": win, "trend": tr, "pull": pu, "sweep": sw, "disp": dp, "reg": rg}) & loose
        for x, a in ex.items():
            q = np.flatnonzero(m & np.isfinite(a[0]))
            if not len(q):
                continue
            q = q[np.unique(csid[q], return_index=True)[1]]
            B.add(csid[q], a[0][q], ((win, tr, pu, sw, rg, dp, *x), q, x))
    def ema_tr(p):
        _, q, x = p
        a = ex[x]
        return [L.rec("EMA", days[csid[i]], d["t"][c["ei"][i]], d["t"][c["ei"][i] + a[1][i]] + (0 if a[2][i] == "CUT" else 300), c["dir"][i], c["risk"][i], a[0][i] * c["risk"][i] + 0.95, a[2][i], None, c["ei"][i]) for i in q]
    got["EMA"] = (B, ema_tr)
    # ---- MACD
    X, M = G.X, G.M
    xs = d["sid"]
    B = Best(per, wk)
    for lv, osc in itertools.product(("pd", "sess", "all", "eq"), ("line", "hist")):
        C = [z for z in SM.md_cands(X, 5, osc, lv) if z["j"] + 1 < X.n and X.day[z["j"] + 1] == X.day[z["j"]]]
        for tg, be, tc in itertools.product(("vix", 2.0, 3.0), (None, 1.25), (False, True)):
            R = []
            for z in C:
                k, dr = z["j"] + 1, z["dir"]
                e = X.o[k] * dr + L.TICK
                s = z["stops"]["ext"] * dr
                rk = e - s
                if not 6 <= rk <= 80:
                    continue
                if tg == "vix":
                    cx = M.ctx[int(X.day[k])]
                    vm = cx.get("vix_move")
                    if not vm or cx["open18"] * dr + vm - e < 1.5 * rk:
                        continue
                    T = e + min(cx["open18"] * dr + vm - e, 8 * rk)
                else:
                    T = e + tg * rk
                w = tp.go(k, dr, e, s, rk, T, None if be is None else 1.0, be or 0.0, tc)
                if w:
                    R.append((k, dr, rk, w[0], w[1], w[2], z["f"]["depth"], z["f"]["h1h"], int(X.mod[k])))
            if not R:
                continue
            A = np.array([(r[0], r[1], r[2], r[3], r[4], r[6], r[7], r[8]) for r in R], float)
            sd = xs[A[:, 0].astype(int)]
            for dep, rg, kz in itertools.product((0.0, 0.25, 0.5), (0, 1, -1), ("all", "lon_ny", "ny", "lon")):
                m = (A[:, 5] >= dep) & (sd >= lo) & (sd <= hi) & np.any([(A[:, 7] >= a) & (A[:, 7] < b) for a, b in SM.KZ[kz]], axis=0)
                if rg:
                    m &= A[:, 6] * rg > 0
                q = np.flatnonzero(m)
                if len(q):
                    q = q[np.unique(sd[q], return_index=True)[1]]
                    B.add(sd[q], (A[q, 3] * 2 - 1.9) / (A[q, 2] * 2), ((lv, osc, tg, be, tc, dep, rg, kz), [R[i] for i in q]))
    got["MD"] = (B, lambda p: [L.rec("MD", days[xs[r[0]]], d["t"][r[0]], d["t"][r[0] + r[4]] + (0 if r[5] == "CUT" else 300), r[1], r[2], r[3], r[5], None, r[0]) for r in p[1]])
    # ---- S/R
    s0 = SR.data()
    B = Best(per, wk)
    for lv, dp, W in itertools.product(("all_or", "all", "pdon", "pdon_al"), (0.3, 0.6), (2, 4)):
        C = SR.gen_reclaim(s0, lv, 0.0, W, "close", dp, True, "mkt")
        E = []
        for (sig, fill, dr, kind, epx, stop, s, known, nm) in C:
            k = sig + 1
            if k >= d["n"] or xs[k] != s or not lo <= s <= hi:
                continue
            e, sp = d["o"][k] * dr + L.TICK, dr * stop
            rk = e - sp
            if 6 <= rk <= 80:
                vm = s0["vixmove"].get(s)
                tv = s0["open18"][s] * dr + vm if vm else None
                kn = sorted(x for x in (dr * y for y in known) if x >= e + 1.5 * rk)
                E.append((k, dr, e, sp, rk, tv if tv is not None and tv >= e + 1.5 * rk else None, kn[0] if kn else None, int(d["mod"][k]), s))
        E.sort(key=lambda x: x[0])
        for tg, be, tc in itertools.product((2.0, 3.0, ("vix", 3.0), ("vix", 8.0), ("lvl", 3.0), ("lvl", 8.0)), (None, 1.25), (False, True)):
            R = []
            for x in E:
                k, dr, e, sp, rk, tv, lvv, mo, s = x
                if isinstance(tg, tuple):
                    b = tv if tg[0] == "vix" else lvv
                    if b is None:
                        continue
                    T = min(b, e + tg[1] * rk)
                else:
                    T = e + tg * rk
                w = tp.go(k, dr, e, sp, rk, T, None if be is None else 1.0, be or 0.0, tc)
                if w:
                    R.append((k, dr, rk, w[0], w[1], w[2], mo, s))
            if not R:
                continue
            A = np.array([(r[2], r[3], r[6], r[7]) for r in R], float)
            for win in ("ny12", "nyx", "ny10", "lon", "all"):
                a, b = SR.WINDOWS[win]
                q = np.flatnonzero((A[:, 2] >= a) & (A[:, 2] < b))
                if len(q):
                    sd = A[q, 3].astype(int)
                    q = q[np.unique(sd, return_index=True)[1]]
                    B.add(A[q, 3].astype(int), (A[q, 1] * 2 - 1.9) / (A[q, 0] * 2), ((lv, dp, W, str(tg), be, tc, win), [R[i] for i in q]))
    got["SR"] = (B, lambda p: [L.rec("SR", days[r[7]], d["t"][r[0]], d["t"][r[0] + r[4]] + (0 if r[5] == "CUT" else 300), r[1], r[2], r[3], r[5], None, r[0]) for r in p[1]])
    if KEEP:
        return got
    P = {"2021-25": L.PER["2021-25"], "2026 Jan-Jun": H1, "2026 Jul-Oct16": H2, "UNSEEN": L.PER["UNSEEN"], "2026 Jul-Dec": ("2026-07-01", L.END)}
    f = lambda T: {p: {k: L.st(T, *z).get(k) for k in ("n", "avg_r", "net")} for p, z in P.items()}
    for tag, at in (("screened", "b"), ("no_screen", "b0")):
        o, T = {}, {}
        for m, (B, tr) in got.items():
            b = getattr(B, at)
            T[m] = tr(b[1]) if b[1] else []
            o[m] = {"versions": B.n, "t": round(float(b[0]), 2), "pick": list(map(str, b[1][0])) if b[1] else None, "s": f(T[m])}
        o["BOOK"] = f(L.book(T))
        out[tag] = o
    return out


def job(seed):
    df = L.tape()
    if seed >= 0:
        df, _ = L.flip(df, np.random.default_rng([26, seed]))
    return {"seed": seed, "s": search(L.Gen(df))}


def check():
    """The C core = the members' own simulators, on every live trade, both sides."""
    import side
    G = L.Gen(L.tape()); T = G.all(); S = side.Sim(G); tp = Tape(G)
    bad = n = 0
    for m in L.MEM:
        for u in T[m]:
            for dr in (1, -1):
                k = u["k5"]; e = G.d["o"][k] * dr + L.TICK
                a = S.run(m, k, dr, u["risk"], u["tgt"])
                w = tp.go(k, dr, e, e - u["risk"], u["risk"], e + u["tgt"], *((1.0, 1.25, False) if m == "EMA" else (None, 0.0, True)))
                n += 1
                if a is None or w is None or abs(a - (w[0] * 2 - 1.9) / (u["risk"] * 2)) > 1e-6:
                    bad += 1
    print("kernel check", n, "trades, different:", bad)


if __name__ == "__main__":
    if sys.argv[1] == "check":
        check()
    else:
        have = {json.loads(x)["seed"] for x in open(PATH)} if os.path.exists(PATH) else set()
        t0 = time.time()
        with open(PATH, "a") as fh, Pool(int(sys.argv[2]), maxtasksperchild=8) as po:
            for i, r in enumerate(po.imap_unordered(job, [s for s in range(-1, int(sys.argv[1])) if s not in have])):
                fh.write(json.dumps(r) + "\n"); fh.flush()
                if i % 10 == 0:
                    print(i, f"{time.time() - t0:.0f}s", flush=True)
