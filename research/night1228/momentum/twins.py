"""Addendum 4: the audit lane's two random tests (random time + side on the same days; own times, side flipped) and the Monday stops on raw prices -> twins.json"""
from picks import *
from follow2 import day_only
N_DRAWS = 1000


@njit(cache=True)
def _twin(O, Hi, L, day, lo, out, xl, xs, i0, px0, hold, chan, dstop, side0, flip_only, e, x, f, pv, comm, y26, n, seed):
    """chan 1 = the opposite channel is an exit (armed once price is on its right side); chan 0 = leave after `hold` bars or 15:55. dstop = stop distance, 0 = none.
    flip_only 0: random bar in [lo, out) of the same day and random side; 1: own bar, random side; 2: own bar, own side (must give the rule's real money: the check on this walk). Own entries keep their real price px0 (a breakout fills inside the bar, not at its open)."""
    np.random.seed(seed); R = np.zeros((n, 2))
    for r in range(n):
        for q in range(len(i0)):
            d = day[i0[q]]; z = out[d]; a = i0[q] if flip_only else np.random.randint(lo[d], z)
            s = side0[q] if flip_only == 2 else (1 if np.random.random() < .5 else -1); ref = px0[q] if flip_only else O[a]; lv = ref - s * dstop[q]; end = z if hold[q] <= 0 else min(z, a + hold[q]); px = O[end]; k = 3 if end == z else 2
            armed = False
            for j in range(a, end):
                c = xl[j] if s == 1 else xs[j]; now = ref if j == a else O[j]
                if chan and (c < now if s == 1 else c > now): armed = True
                b = -1e18 * s if dstop[q] <= 0 else lv; kk = 1
                if chan and armed and (c > b if s == 1 else c < b): b = c; kk = 2
                if (s == 1 and L[j] <= b) or (s == -1 and Hi[j] >= b):
                    px = (min(b, O[j]) if s == 1 else max(b, O[j])) if j > a else b; k = kk; break
            R[r, y26[q]] += ((px - ref) * s - (e + (f if k == 3 else x)) * .25) * pv - comm
    return R


def from_entry(t):
    """stop distance of each piece from its own entry: a position taken again at 18:00 keeps the stop of the first entry"""
    f = t.groupby("sys").transform("first"); return np.where(t["dist"] > 0, np.maximum(((t["in"] - f["in"]) * t["side"] + t["dist"]).to_numpy(float), TICK), 0.0)


def run(mk, t, n_out=0, tf=60, dayonly=False, flip=0, fills=MID, comm=COMM, n=N_DRAWS, seed=11):
    i, j, k = (t[c].to_numpy(np.int64) for c in ("i", "j", "kind")); chan = n_out > 0; nan = np.full(mk.n, np.nan); xl, xs = nan, nan
    if chan: B = mk.bars(tf); xl, xs = spread(mk, B, roll(B["L"], n_out, "min")), spread(mk, B, roll(B["H"], n_out, "max"))
    hold = np.where(k == SIGNAL, np.maximum(j - i, 1), 0) if not chan else np.zeros(len(t), np.int64); lo = np.array([mk.at(d, 570) for d in range(mk.nd)]) if dayonly else mk.d0
    y = (mk.days[mk.day[i]].year == 2026).astype(np.int64)
    return _twin(mk.O, mk.Hi, mk.L, mk.day, lo.astype(np.int64), mk.out.astype(np.int64), xl, xs, i, t["in"].to_numpy(float), hold.astype(np.int64), int(chan), from_entry(t), t["side"].to_numpy(np.int64), flip, *map(float, fills), mk.pv, comm, np.asarray(y), n, seed)


def test(t, **k):
    p = usd(m, t); y = yr(t); a, b = p[y < 2026].sum(), p[y == 2026].sum(); o = dict(real=(round(a), round(b)))
    for nm, fl in (("a_random_time_and_side", 0), ("b_own_time_random_side", 1)):
        R = run(m, t, flip=fl, **k); g = run(m, t, flip=fl, fills=(0, 0, 0), comm=0.0, **k).sum(1); f = lambda r, v: round(float((1 + (r >= v).sum()) / (len(r) + 1)), 3)
        o[nm] = dict(p_all=f(R.sum(1), a + b), p_2021_25=f(R[:, 0], a), p_2026=f(R[:, 1], b), random_makes=round(float(R.sum(1).mean())), random_before_costs=round(float(g.mean())), se=round(float(g.std() / len(g) ** .5)))
    o["own_side_rewalk"] = [round(float(v)) for v in run(m, t, flip=2, n=1, **k)[0]]; return o


def raw_open(mk):
    r = json.load(open(os.path.join(ROOT, "data", mk.sym + "_rolls.json")))["rolls"]; return mk.O - sum(np.where(mk.T < q["switch_t"], q["gap"], 0.0) for q in r)


def monday_stop(pct, ref):
    t = monday(m)
    for q in range(len(t)):
        i, j = int(t.at[q, "i"]), int(t.at[q, "j"]); lv = m.O[i] - ref[i] * pct / 100; h = np.flatnonzero(m.L[i:j] <= lv)
        if pct and len(h): px = min(lv, m.O[i + h[0]]) if h[0] else lv; t.at[q, "j"], t.at[q, "out"], t.at[q, "kind"], t.at[q, "worst"] = i + h[0], px, STOP, px - m.O[i]
    return t


if __name__ == "__main__":
    F = {"tests": {}, "monday_stop": {}}; SET = {"T20": 10, "T55": 20, "DT": 10, "MA": 0, "CTA": 0, "VOTE": 0, "TS": 0}
    for r, c in SET.items(): F["tests"][r] = test(RULES[r](m), n_out=c)
    for r, c in (("D20", 10), ("D55", 20)): F["tests"][r] = test(RULES[r](m), n_out=c, tf=1440)
    for r, c in (("T20", 10), ("T55", 20), ("DT", 10), ("VOTE", 0)): F["tests"][r + " day" if r != "T20" else "DAY20"] = test(day_only(RULES[r](m)), n_out=c, dayonly=True)
    F["tests"]["MONDAY"] = test(monday(m))
    for r, v in F["tests"].items(): print(r, v)
    raw = raw_open(m); print("raw / adjusted at the first bar", round(raw[0], 2), round(m.O[0], 2), "last", raw[-1], m.O[-1])
    for s in (0, 1.0, 1.5, 2.0, 2.5, 3.0):
        o = {}
        for nm, ref in (("raw", raw), ("adjusted", m.O)): t = monday_stop(s, ref); p = usd(m, t); o[nm] = dict(net=split(t), dd=round(dd(p)), stopped=int((t["kind"] == STOP).sum()), worst_trade=round(p.min()), eval=evals(t)["all"])
        F["monday_stop"][str(s)] = o; print("Monday stop", s, o)
    json.dump(F, open(os.path.join(HERE, "twins.json"), "w"), indent=1, default=float)
