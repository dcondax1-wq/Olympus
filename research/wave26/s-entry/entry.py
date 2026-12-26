"""s-entry: 23 pre-registered ways into the same 1,439 ATLAS signals (PREREG.md 3430ffe0). Research only, nothing live.

    python -X utf8 research/wave26/s-entry/signals.py      # once: the signals with their levels
    python -X utf8 research/wave26/s-entry/entry.py check  # today's entry in this simulator = the published book, to the cent
    python -X utf8 research/wave26/s-entry/entry.py run    # all variants -> results.json
"""
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
TICK, COMM, RISK = 0.25, 1.90, 250.0
PER = [("2021-25", "2021-10-18", "2025-12-31"), ("2026 H1", "2026-01-01", "2026-06-30"),
       ("2026 Jul-Oct", "2026-07-01", "2026-10-16"), ("fresh", "2026-10-17", "2026-12-22")]
SPEC = {"NQ": {"pv": 2.0, "k": 1.0, "beo": 1.25}, "ES": {"pv": 5.0, "k": 0.28, "beo": 0.75}}
V1M = ("M1", "M2", "M3", "M4")
VARS = V1M + ("F1", "F2", "L1", "L2", "L3", "L4", "L5", "S1", "S2", "S3", "C1", "C2", "C3", "C4", "C5", "E1", "E2", "E3", "E4")
FAR = 10 ** 9


class Path:
    """bars of one file: t (start), o h l c, minute of day ET, trading day, step seconds"""
    def __init__(self, sym, tf):
        d = pd.read_csv(os.path.join(ROOT, "data", f"{sym}_{tf}.csv"))
        self.step = {"1m": 60, "5m": 300}[tf]
        self.t = d.time.to_numpy(np.int64)
        self.o, self.h, self.l, self.c = (np.array(d[k], dtype=float) for k in ("open", "high", "low", "close"))
        et = pd.to_datetime(self.t, unit="s", utc=True).tz_convert("America/New_York")
        self.mod = (et.hour * 60 + et.minute).to_numpy()
        self.day = (et + pd.Timedelta(hours=6)).strftime("%Y-%m-%d").to_numpy()
        pc = np.r_[self.c[0], self.c[:-1]]
        tr = np.maximum(self.h - self.l, np.maximum(abs(self.h - pc), abs(self.l - pc)))
        a = np.empty_like(tr)
        a[0] = tr[0]
        for i in range(1, len(tr)):
            a[i] = a[i - 1] + (tr[i] - a[i - 1]) / 14
        self.atr = a

    def at(self, t):
        return int(np.searchsorted(self.t, t))

    def ds(self, i, z, dr):
        """bars i..z-1 in direction space (long positive)"""
        if dr > 0:
            return self.o[i:z], self.h[i:z], self.l[i:z], self.c[i:z]
        return -self.o[i:z], -self.l[i:z], -self.h[i:z], -self.c[i:z]


def day_end(P, i, last_mod):
    """first index after i whose bar is another trading day or starts at / after last_mod"""
    d, z, n = P.day[i], i, len(P.t)
    while z < n and P.day[z] == d and P.mod[z] < last_mod:
        z += 1
    return z


def manage(P, i, dr, e, plan, stop, tgt, mem, beo, lim):
    """walk one position. e, plan, stop, tgt in direction space. e = the real fill, plan = the intended fill (rules use it).
    -> (points, exit time, kind)"""
    z = day_end(P, i, 955)
    O, H, L, C = P.ds(i, z, dr)
    risk = plan - stop
    cur, moved, mfe, tc_done, cut = stop, False, 0.0, mem == "EMA", False
    for k in range(len(O)):
        first_lim = lim and k == 0
        if cut:
            return O[k] - TICK - e, int(P.t[i + k]) + P.step, "CUT"
        if L[k] <= cur:
            return (min(O[k], cur) if k else cur) - TICK - e, int(P.t[i + k]) + P.step, "BE" if moved else "STOP"
        if not first_lim:
            if H[k] >= tgt:
                return (max(O[k], tgt) if k else tgt) - e, int(P.t[i + k]) + P.step, "TARGET"
            mfe = max(mfe, (H[k] - plan) / risk)
        if k == len(O) - 1:
            break
        if not tc_done and (k + 1) * P.step >= 900:
            tc_done = True
            if mfe < 0.5 and C[k] < plan - 0.3 * risk:
                cut = True
                continue
        if mem == "EMA" and not moved and not first_lim and H[k] - plan >= risk:
            cur, moved = max(cur, plan + beo), True
    return C[-1] - TICK - e, int(P.t[z - 1]) + P.step, "FLAT"


class Lab:
    def __init__(self, sym, tf):
        self.sym, self.tf, self.S = sym, tf, SPEC[sym]
        self.P5 = Path(sym, "5m")
        self.P = self.P5 if tf == "5m" else Path(sym, tf)
        self.sig = json.load(open(os.path.join(HERE, f"signals_{sym}.json")))
        self.dir5 = {q: self.P5.ds(0, len(self.P5.t), q) for q in (1, -1)}
        t0 = self.P.t[0] + 86400 if tf == "1m" else 0
        self.sig = [s for s in self.sig if s["entry_t"] >= t0]

    # ---------------------------------------------------------------- one order into one position
    def position(self, s, i, px, lim, slip):
        """i = path index of the fill bar; px = limit fill price or None (market at the open). None if today's rules refuse it."""
        P, S, dr = self.P, self.S, s["dir"]
        if i >= len(P.t) or P.day[i] != s["day"] or P.mod[i] >= 930 and P.mod[i] < 1080:
            return None
        o = P.o[i] * dr
        plan = px if lim else o + TICK
        e = plan if lim else o + slip * TICK
        stop = s["stop"] * dr
        risk = plan - stop
        if risk < 6 * self.S["k"] - 1e-9 or risk > 80 * self.S["k"] + 1e-9:
            return None
        if s["mem"] == "SR":
            tgt = plan + 2 * risk
        else:
            dist = s["vix"] * dr - plan
            if dist < 1.5 * risk - 1e-6:
                return None
            tgt = plan + min(dist, 8 * risk)
        pts, xt, kind = manage(P, i, dr, e, plan, stop, tgt, s["mem"], S["beo"], lim)
        return {"t": int(P.t[i]), "xt": xt, "pts": pts, "risk": risk, "kind": kind}

    # ---------------------------------------------------------------- when and where
    def alive(self, s, i0, i1):
        """neither the stop nor today's target traded in path bars i0..i1-1"""
        _, H, L, _ = self.P.ds(i0, i1, s["dir"])
        return not len(H) or (L.min() > s["stop"] * s["dir"] and H.max() < s["target"] * s["dir"])

    def limit(self, s, i0, px, minutes):
        """-> (index, fill price, True) | (index, None, False) when the limit is already marketable | None. px in direction space."""
        P, dr = self.P, s["dir"]
        z = min(day_end(P, i0, 930) if P.mod[i0] < 930 else i0, P.at(P.t[i0] + 60 * minutes))
        O, H, L, _ = P.ds(i0, z, dr)
        tg = s["target"] * dr
        if len(O) and O[0] <= px:
            return i0, None, False
        for k in range(len(O)):
            if L[k] <= px - TICK:
                return i0 + k, min(O[k], px), True
            if H[k] >= tg:
                return None
        return None

    def wait5(self, s, bars, test):
        """first 5m bar j (of the next `bars`) with test(j) true and the signal still alive -> path index of the open after it"""
        P5, P = self.P5, self.P
        k = P5.at(s["entry_t"])
        for j in range(k, min(k + bars, len(P5.t) - 1)):
            if P5.day[j] != s["day"]:
                return None
            end = P5.t[j] + 300
            if test(j):
                i1 = P.at(end)
                return i1 if self.alive(s, P.at(s["entry_t"]), i1) else None
        return None

    def legs(self, v, s):
        """-> list of (index, limit price or None, is_limit), first leg first; [] = the signal is skipped"""
        P, P5, dr = self.P, self.P5, s["dir"]
        i0 = P.at(s["entry_t"])
        k = P5.at(s["entry_t"])
        g = k - 1                                                       # the signal bar
        O, H, L, C = self.dir5[dr]
        now = (i0, None, False)
        sc, hi, body, atr = C[g], H[g], C[g] - O[g], P5.atr[g]
        plan0 = P.o[i0] * dr + TICK
        R = plan0 - s["stop"] * dr
        lev, cis = s["level"] * dr, s["cisd"] * dr
        one = lambda i: [] if i is None else [(i, None, False)]
        if v == "TODAY":
            return [now]
        if v in V1M:
            return self.one_minute(v, s, i0, sc, hi)
        if v == "F1":
            return one(self.wait5(s, 1, lambda j: C[j] > sc))
        if v == "F2":
            return one(self.wait5(s, 3, lambda j: C[j] > hi))
        if v in ("L1", "L2", "L3", "L4", "L5"):
            px = {"L1": lev, "L2": lev, "L3": cis, "L4": plan0 - 0.25 * R, "L5": plan0 - 0.5 * R}[v]
            px = math.floor(px / TICK + 1e-6) * TICK
            f = self.limit(s, i0, px, 60 if v == "L2" else 30)
            return [] if f is None else [f]
        if v in ("S1", "S2", "S3"):
            x = cis if v == "S3" else lev
            seen = [False]

            def test(j):
                seen[0] = seen[0] or L[j] <= x
                return seen[0] and C[j] > x and C[j] > O[j]
            return one(self.wait5(s, 24 if v == "S2" else 12, test))
        if v == "C1":
            return [now] if body >= 0.5 * atr else []
        if v == "C2":
            return [now] if body >= 0.8 * atr else []
        if v == "C3":
            return [now] if body <= 1.5 * atr else []
        if v == "C4":
            return [now] if H[g] - C[g] <= 0.25 * (H[g] - L[g]) else []
        if v == "C5":
            return [now] if body >= 0.5 * atr else one(self.wait5(s, 3, lambda j: C[j] > sc and C[j] - O[j] >= 0.5 * P5.atr[j]))
        if v == "E1":
            f = self.limit(s, i0, math.floor((plan0 - 0.25 * R) / TICK + 1e-6) * TICK, 30)
            return [now] + ([f] if f else [])
        if v in ("E2", "E3"):
            out = [now]
            for m in ((1,) if v == "E2" else (1, 2)):
                i = P.at(s["entry_t"] + 300 * m)
                if i < len(P.t) and self.alive(s, i0, i):
                    out.append((i, None, False))
            return out
        if v == "E4":
            return [now] + one(self.wait5(s, 60, lambda j: C[j] >= plan0 + 0.5 * R))
        raise KeyError(v)

    def one_minute(self, v, s, i0, sc, hi):
        P, dr = self.P, s["dir"]
        n = 5 if v == "M1" else 15
        z = P.at(s["entry_t"] + 60 * n)
        O, _, _, C = P.ds(i0, z, dr)
        lvl, hit, run = None, None, False
        for k in range(len(O)):
            if v == "M1":
                ok = C[k] > sc
            elif v == "M2":
                ok = C[k] > hi
            else:                                                       # M3 / M4: the open of the last run of candles against us
                ok = lvl is not None and C[k] > lvl
                if not ok:
                    if C[k] < O[k]:
                        lvl = O[k] if not run else lvl
                        run = True
                    else:
                        run = False
            if ok:
                hit = i0 + k + 1
                break
        if hit is None and v == "M4":
            hit = z
        return [(hit, None, False)] if hit is not None and self.alive(s, i0, hit) else []

    # ---------------------------------------------------------------- a whole variant
    def trades(self, v, slip=1):
        out, pv = [], self.S["pv"]
        for n, s in enumerate(self.sig):
            legs = [(i, px, lim) for i, px, lim in self.legs(v, s)]
            pos = [self.position(s, i, px, lim, slip) for i, px, lim in legs[:1]]
            if not pos or pos[0] is None:
                continue
            a = pos[0]
            q = max(1, math.floor(RISK / (a["risk"] * pv)))
            if v[0] == "E":
                parts = 3 if v == "E3" else 2
                qs = [q // parts + (1 if m < q % parts else 0) for m in range(parts)]
                usd, xt, used = qs[0] * (a["pts"] * pv - COMM), a["xt"], qs[0]
                for (i, px, lim), qq in zip(legs[1:], qs[1:]):
                    if qq == 0 or self.P.t[i] >= a["xt"]:
                        continue
                    b = self.position(s, i, px, lim, slip)
                    if b:
                        usd += qq * (b["pts"] * pv - COMM)
                        xt, used = max(xt, b["xt"]), used + qq
            else:
                usd, xt, used = q * (a["pts"] * pv - COMM), a["xt"], q
            out.append({"n": n, "day": s["day"], "mem": s["mem"], "entry_t": a["t"], "exit_t": xt, "usd": usd, "q": q, "used": used,
                        "risk": a["risk"], "kind": a["kind"]})
        return out


def book(rows):
    busy, out = 0, []
    for t in sorted(rows, key=lambda t: (t["entry_t"], t["n"])):
        if t["entry_t"] >= busy:
            out.append(t)
            busy = t["exit_t"]
    return out


def stats(rows, a, z):
    x = [t for t in rows if a <= t["day"] <= z]
    v = np.array([t["usd"] for t in x], float)
    if not len(v):
        return {"trades": 0, "net": 0.0, "pf": None, "month": 0.0, "dd": 0.0, "win": None, "wk": 0.0}
    days = (pd.Timestamp(z) - pd.Timestamp(a)).days + 1
    eq = np.r_[0, np.cumsum(v)]
    lo = -v[v < 0].sum()
    return {"trades": len(v), "wk": round(len(v) / days * 7, 2), "net": round(float(v.sum())), "month": round(float(v.sum()) / days * 30.44),
            "pf": round(float(v[v > 0].sum() / lo), 2) if lo else None, "dd": round(float((np.maximum.accumulate(eq) - eq).max())),
            "win": round(100 * float((v > 0).mean()), 1)}


def table(rows, start=None):
    return {n: stats(rows, max(a, start or a), z) for n, a, z in PER if z >= (start or a)}


def daily(rows):
    return pd.Series([t["usd"] for t in rows], index=[t["day"] for t in rows], dtype=float).groupby(level=0).sum()


def paired(rows, base, a, z, draws=20000, seed=26):
    """day bootstrap of (variant - today): sum, one-sided p (share of draws at or below 0), 90% range"""
    d = daily(rows).sub(daily(base), fill_value=0.0)
    x = d[(d.index >= a) & (d.index <= z)].to_numpy()
    rng = np.random.default_rng(seed)
    s = np.concatenate([x[rng.integers(0, len(x), (2000, len(x)))].sum(1) for _ in range(draws // 2000)])
    return {"diff": round(float(x.sum())), "p": round(float((1 + (s <= 0).sum()) / (1 + len(s))), 4),
            "lo": round(float(np.percentile(s, 5))), "hi": round(float(np.percentile(s, 95))), "sd": round(float(s.std()))}


def holm(ps):
    k, run, out = len(ps), 0.0, {}
    for r, (v, p) in enumerate(sorted(ps.items(), key=lambda q: q[1])):
        run = max(run, min(1.0, p * (k - r)))
        out[v] = round(run, 4)
    return out


def split_why(rows, base):
    """signal level, before the one-position rule: what the better / worse price did and what the skipped signals were worth"""
    b = {t["n"]: t for t in base}
    r = {t["n"]: t for t in rows}
    out = {}
    for n, a, z in PER:
        k = [i for i in b if a <= b[i]["day"] <= z]
        miss = [b[i]["usd"] for i in k if i not in r]
        out[n] = {"signals": len(k), "taken": sum(i in r for i in k), "same_signals_change": round(sum(r[i]["usd"] - b[i]["usd"] for i in k if i in r)),
                  "skipped_were_worth": round(sum(miss)), "skipped_winners": sum(x > 0 for x in miss), "skipped": len(miss)}
    return out


def random_skip(base, kept, draws=2000, seed=5):
    """share of random skips (same number of signals kept per period) that make at least as much as the rule did"""
    rng = np.random.default_rng(seed)
    out = {}
    for n, a, z in PER[:3]:
        k = [t for t in base if a <= t["day"] <= z]
        real = [t for t in k if t["n"] in kept]
        act = sum(t["usd"] for t in book(real))
        s = [sum(t["usd"] for t in book([k[i] for i in rng.choice(len(k), len(real), replace=False)])) for _ in range(draws)]
        out[n] = round((1 + sum(x >= act for x in s)) / (draws + 1), 4)
    return out


def main():
    L5, L1, LE = Lab("NQ", "5m"), Lab("NQ", "1m"), Lab("ES", "5m")
    res = {"prereg": "3430ffe0", "variants": {}, "count": len(VARS)}
    T = {}
    for v in ("TODAY",) + VARS:
        one = v in V1M
        for nm, lab in (("5m", L5), ("1m", L1), ("es", LE)):
            if one and nm != "1m":
                continue
            for sl in (1, 8):
                if nm == "es" and sl == 8:
                    continue
                T[(v, nm, sl)] = lab.trades(v, sl)
        r = {"stats": {f"{nm}_{sl}t": table(book(T[(v, nm, sl)]), "2026-01-01" if nm == "1m" else "2025-04-14" if nm == "es" else None)
                       for nm in ("5m", "1m", "es") for sl in (1, 8) if (v, nm, sl) in T}}
        res["variants"][v] = r
        if v == "TODAY":
            continue
        e = "1m" if one else "5m"
        b, w = T[("TODAY", e, 1)], T[(v, e, 1)]
        r["boot"] = paired(book(w), book(b), PER[1][1] if one else PER[0][1], PER[2][2])
        r["boot_2026_1m"] = paired(book(T[(v, "1m", 1)]), book(T[("TODAY", "1m", 1)]), PER[1][1], PER[2][2])
        r["why"] = split_why(w, b)
        if v in ("C1", "C2", "C3", "C4"):
            r["random_skip_p"] = random_skip(b, {t["n"] for t in w})
        print(v, {k: [x[n]["net"] for n in x] for k, x in r["stats"].items()}, r["boot"], flush=True)
    hp = holm({v: res["variants"][v]["boot"]["p"] for v in VARS})
    B = res["variants"]["TODAY"]["stats"]
    for v in VARS:
        r = res["variants"][v]
        r["holm"] = hp[v]
        X = r["stats"]
        beat = {}
        for k in ("5m_1t", "5m_8t", "1m_1t", "1m_8t"):
            if k in X:
                beat[k] = {n: X[k][n]["net"] > B[k][n]["net"] for n, _, _ in PER[:3] if n in X[k]}
        r["beats_today"] = beat
        r["pass"] = v not in V1M and all(all(q.values()) for q in beat.values()) and hp[v] < 0.05
        r["better_in_all"] = all(all(q.values()) for q in beat.values())
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=lambda x: x.item())
    print("passes:", [v for v in VARS if res["variants"][v]["pass"]], "| better in every cell:", [v for v in VARS if res["variants"][v]["better_in_all"]])


def check():
    """today's entry, trade by trade, against the stored live route"""
    old = {(m, t["entry_t"]): t for m, q in json.load(open(os.path.join(ROOT, "research/foundry/s-live-cg1/runs/atlas_NQ_1.0.json"))).items() for t in q}
    lab, one = Lab("NQ", "5m"), Lab("NQ", "1m")
    bad = 0
    n1 = {t["entry_t"]: t for t in one.trades("TODAY") if t["mem"] == "MD"}
    got = lab.trades("TODAY")
    for t in got:
        o = old[(t["mem"], t["entry_t"])]
        u = n1.get(t["entry_t"], t) if t["mem"] == "MD" else t               # the live MACD walks 1m bars where they exist
        bad += abs((u["usd"] / u["q"] + COMM) / 2 - o["pts"]) > 0.01
    print(len(got), "of", len(old), "signals; trades that differ from the stored live route:", bad)
    print(table(book([n1.get(t["entry_t"], t) if t["mem"] == "MD" else t for t in got])))
    return len(got), bad


if __name__ == "__main__":
    check() if sys.argv[1:] == ["check"] else main()
