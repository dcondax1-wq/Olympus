"""Part 2: what the picked alarm is worth in $, through the five accounts with the bot's own size functions (PREREG.md). -> money.json"""
import copy, json, os, sys
from multiprocessing import Pool
import numpy as np
import core as C
SP = C.SP
N, POL = int(os.environ.get("N", 1000)), tuple(os.environ.get("POL", "P0,P1,P2,P3,P4").split(","))
D = json.load(open(os.path.join(C.HERE, "detect.json")))
HS = (126, 252)
PICK = "CUSUM_WIN"
M, LINE = D["model"], D["detectors"][f"{PICK}|10"]["line"]


def restart_line(n=4000, H=126):
    old = C.pool("OLD")[0]
    R, U, _ = C.paths("DEAD", H, n, 21, {"good": old, "old": old})
    return SP.line(SP.stat(PICK, R, U, M, up=True), .10)


class Watch:
    """the picked CUSUM, one trade at a time; after an alarm (P3) the mirror test decides when to go on"""
    def __init__(self, up_line):
        self.s, self.off, self.up, self.first = 0.0, False, up_line, None
        self.l1, self.l0 = np.log(M["w1"] / M["w0"]), np.log((1 - M["w1"]) / (1 - M["w0"]))

    def see(self, r, k):
        L = self.l1 if r > SP.WIN else self.l0
        self.s = max(0.0, self.s + (L if self.off else -L))
        if self.s > (self.up if self.off else LINE):
            if not self.off and self.first is None:
                self.first = k
            self.off, self.s = not self.off, 0.0


class Watch40(Watch):
    """the buy gate's W3 rule (engine/buy_gate.py: last 40 trades under 0R) on ATLAS; restart = the same mirror test"""
    def __init__(self, up):
        super().__init__(up); self.q = []

    def see(self, r, k):
        if self.off:
            return super().see(r, k)
        self.q = (self.q + [r])[-40:]
        if len(self.q) == 40 and sum(self.q) < 0:
            self.off, self.s, self.q = True, 0.0, []
            self.first = k if self.first is None else self.first


class Watch300(Watch):
    """the buy gate's W5 rule: payouts minus fees is $300 under its own best; restart = the same mirror test"""
    def __init__(self, up):
        super().__init__(up); self.top = 0.0; self.biz = 0.0

    def see(self, r, k):
        if self.off:
            super().see(r, k)
            if not self.off:
                self.top = self.biz

    def money(self, v, k):
        self.biz = v; self.top = max(self.top, v) if not self.off else self.top
        if not self.off and v < self.top - 300:
            self.off, self.s = True, 0.0
            self.first = k if self.first is None else self.first


class WatchLit(Watch):
    """the buy gate as it is coded today: LIT's last 40 trades under 0R; goes on when they are back at 0R (stand-in for its LIT shadow eval)"""
    def __init__(self, up):
        super().__init__(up); self.q = []

    def see(self, r, k):
        pass

    def lit(self, rs, k):
        for r in rs:
            self.q = (self.q + [r])[-40:]
        off = len(self.q) == 40 and sum(self.q) < 0
        if off and self.first is None:
            self.first = k
        self.off = off


class Both:
    """the whole gate: either rule stops the buying. G0 = LIT's last 40 or $300 under (as coded), G1 = ATLAS's last 40 or $300 under"""
    def __init__(self, a, b):
        self.a, self.b, self.first = a, b, None

    off = property(lambda s: s.a.off or s.b.off)

    def see(self, r, k):
        self.a.see(r, k); self.b.see(r, k)

    def lit(self, rs, k):
        if isinstance(self.a, WatchLit):
            self.a.lit(rs, k)

    def money(self, v, k):
        self.b.money(v, k)


SEED, LIT = {}, {}
if os.environ.get("SEEDED"):                             # start every rule from its real reading on 12-22, not from zero
    import pandas as pd
    _t = pd.read_csv(os.path.join(C.ROOT, "research", "quant", "edge", "trades_all.csv.gz")).sort_values("entry_t")
    SEED = {b: [float(x) for x in _t[_t.bot == b].r.values[-40:]] for b in ("LIT", "ATLAS")}
    SEED["score"] = 1.31


def start(cls, up):
    if isinstance(cls, tuple):
        return Both(start(cls[0], up), start(cls[1], up))
    w = cls(up)
    if SEED:
        if cls is Watch:
            w.s = SEED["score"]
        if cls in (Watch40, WatchLit):
            w.q = list(SEED["LIT" if cls is WatchLit else "ATLAS"])
    return w


def fresh(X, name):
    """a new eval of the same plan (ATLAS's funded 25K is replaced by a Builder 25K eval)"""
    a = X.Account("Zlarior 25K #2" if name == "ATLAS funded" else name, False)
    a.e = X.R.Eval(a.acc, a.V, a.g)
    return a


def clone(F):
    """a cheap copy of the five accounts (they are the same under every policy until the alarm rings)"""
    out = []
    for x in F:
        y = copy.copy(x); y.g = copy.copy(x.g)
        for c in ("e", "f"):
            o = getattr(x, c)
            if o is not None:
                o = copy.copy(o); o.g = y.g; setattr(y, c, o)
        out.append(y)
    return out


def play(X, days, info, seq, pol, w, F, acc, k0, marks, on_alarm=None):
    """one policy from session k0 on; acc = [fees, cash, lost]; marks = horizons -> snapshots"""
    snap = {}
    for k in range(k0, len(seq)):
        p, i = seq[k]
        alarm = w.first is not None
        off = {"P2": alarm, "P3": w.off}.get(pol, False)
        buy = {"P0": True, "P3": not w.off, "P5": not w.off, "N0": False, "W3": not w.off, "W5": not w.off, "L3": not w.off, "G0": not w.off, "G1": not w.off}.get(pol, not alarm)      # P5, N0, W3, W5, L3, G0, G1: post-hoc (added after the first run)
        for j, x in enumerate(F):
            if x.lost and buy:
                F[j] = x = fresh(X, x.name); acc[0] += X.PRICE[x.name]
            x.begin(k, 0)
        for raw in days[p][i]:
            tr = (raw[0], raw[1], raw[2] - X.SLIP, *raw[3:7], raw[7] - X.SLIP, raw[8])
            if not off:
                risk, rr = info[raw[8]][:2]
                for x in F:
                    q = x.want(tr, risk, rr)
                    x.book(tr, min(q, 1) if pol == "P4" and alarm else q)
            w.see(tr[2] / tr[1], k)
        for x in F:
            was, dead = x.cash, x.lost
            x.end()
            acc[1] += x.cash - was
            acc[2] += x.lost and not dead
        if pol in ("L3", "G0", "G1"):
            w.lit(LIT[p][i], k)
        if pol in ("W5", "G0", "G1"):
            w.money(acc[1] - acc[0], k)
        if k + 1 in marks:
            snap[k + 1] = (acc[1] - acc[0], acc[1], acc[0], acc[2])
        if on_alarm and not alarm and w.first is not None:
            on_alarm(k + 1, F, list(acc), w)
    return snap


def job(a):
    world, change, good, seed, up, n = a
    X = C.xteam()
    days, info, W = {}, None, None
    for p in {good, "2026", "OLD"}:
        days[p], _, info = X.table(p, True)
        t, sess, medw = X.R.load(True)
        LIT[p] = [[x[2] / x[1] for x in d if x[0] == "lit"] for d in X.R.day_table(t, sess, *X.SPLITS[p], medw)[0]]
    if world == "BAD":
        W = C.tilt(C.pool("OLD")[0], -0.2)
    rng = np.random.default_rng(seed)
    out, firsts = {(p, h): [] for p in POL for h in HS}, []
    for _ in range(n):
        seq = [(good, i) for i in C.blocks(len(days[good]), change, rng)] if change else []
        while len(seq) < max(HS):
            p = good if world == "GOOD" else ("2026" if rng.random() < .5 else "OLD") if world == "HALF" else "OLD"
            seq += [(p, i) for i in C.blocks(len(days[p]), 5, rng, W)]
        seq = seq[:max(HS)]
        fork = {}
        def ring(k, F, acc, w):
            for pol in [x for x in POL[1:] if x not in ("N0", "W3", "W5", "L3", "G0", "G1")]:
                fork[pol] = (k, clone(F), list(acc), copy.copy(w))
        w = start(Watch, up)
        base = play(X, days, info, seq, "P0", w, [X.Account(m, False) for m in X.NAMES], [0.0, 0.0, 0], 0, HS, ring)
        firsts.append(10 ** 6 if w.first is None else w.first)
        for pol, cls in (("N0", Watch), ("W3", Watch40), ("W5", Watch300), ("L3", WatchLit), ("G0", (WatchLit, Watch300)), ("G1", (Watch40, Watch300))):      # rivals with their own trigger, from day 0
            if pol in POL:
                fork[pol] = (0, [X.Account(m, False) for m in X.NAMES], [0.0, 0.0, 0], start(cls, up))
        for pol in POL:
            if pol != "P0" and pol not in fork:
                for h in HS:
                    out[pol, h].append(base[h])
                continue
            s = base if pol == "P0" else {**base, **play(X, days, info, seq, pol, fork[pol][3], fork[pol][1], fork[pol][2], fork[pol][0], HS)}
            if fork and pol != "P0":
                s = {h: (base[h] if h <= fork[pol][0] else s[h]) for h in HS}
            for h in HS:
                out[pol, h].append(s[h])
    return (world, good, change), out, firsts


def report(out, firsts, h):
    z = {p: np.array(out[p, h], float) for p in POL}
    f = np.array(firsts); n = len(f)
    f = np.where(f < h, f, 10 ** 6)
    rep = {"n": n, "rang": round(100 * float((f < 10 ** 6).mean()), 1), "median_day": int(np.median(f)) if np.median(f) < 10 ** 5 else None}
    for p in POL:
        d = z[p][:, 0] - z["P0"][:, 0]
        rep[p] = {"net": round(float(z[p][:, 0].mean())), "paid": round(float(z[p][:, 1].mean())), "fees": round(float(z[p][:, 2].mean())), "lost": round(float(z[p][:, 3].mean()), 2),
                  "vs_P0": round(float(d.mean())), "se": round(float(d.std() / n ** .5), 1)}
    return rep


if __name__ == "__main__":
    up = restart_line()
    print("alarm line", LINE, "restart line", up, flush=True)
    W = [("DEAD", "H1", 0), ("DEAD", "H1", 40), ("BAD", "H1", 0), ("BAD", "H1", 40), ("GOOD", "H1", 0), ("GOOD", "H2", 0), ("HALF", "2026", 0)]
    if os.environ.get("SEEDED"):
        W = [x for x in W if x[2] == 0]
    PART = int(os.environ.get("PART", 4))
    jobs = [(w, ch, g, int(os.environ.get("SEED0", 0)) + 1000 * i + j, up, N // PART) for j in range(PART) for i, (w, g, ch) in enumerate(W)]
    acc = {}
    with Pool(4) as p:
        for key, out, fi in p.imap_unordered(job, jobs):
            o, f = acc.setdefault(key, ({}, []))
            for k, v in out.items():
                o.setdefault(k, []).extend(v)
            f += fi
    res = {}
    for w, g, ch in W:
        for h in HS:
            v = res[f"{w}|{g}|ch{ch}|{h}"] = report(*acc[(w, g, ch)], h)
            print(f"{w}|{g}|ch{ch}|{h}", "rang", v["rang"], "day", v["median_day"], {q: (v[q]["net"], v[q]["fees"], v[q]["lost"], v[q]["vs_P0"], v[q]["se"]) for q in POL}, flush=True)
    json.dump({"pick": PICK, "alarm_line": LINE, "restart_line": up, "N": N, "worlds": res}, open(os.path.join(C.HERE, os.environ.get("OUT", "money.json")), "w"), indent=1)
