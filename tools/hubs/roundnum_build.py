"""Data hub "Round numbers" (wave 12-26, lane d-expiry): what NQ does at 27,000, 27,500, 28,000, nq/hubs/roundnum.json.

Prices are the TRUE ones: data/NQ_5m.csv is back-adjusted, so the roll gaps (data/NQ_rolls.json) come off first; without that no level is round.

  touch    price reaches the level for the first time, or again after the last touch was settled
  settled  a quarter of a normal day (20-day average range) BEYOND the level first = broke, the same distance BACK first = held
  move     how far price stands from the level one hour after the touch, as a share of that quarter day
  near     time spent within a twentieth of a normal day of the level
  turn     session highs and lows inside that same strip

Decided before the first run: two families (every 500, every 100), these four questions, eight tests, Holm. Luck: every round level is swapped
for a random level of its own neighbourhood (closer to it than to the next round one, never the round one itself), 10,000 times. A level that
is only "a price NQ happened to visit" does the same as its neighbours. Touches across a contract roll are dropped.

    python -X utf8 tools/hubs/roundnum_build.py [--offline] [--out X]

Shares and averages only, plus thinned touch paths in quarter-day units (no prices). On an error the last good file stays.
Tests: python -X utf8 tests/test_w26_d-expiry.py
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools.quant.true_levels import offsets, rolls            # noqa: E402

OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "roundnum.json")
STEP, NS, QD, STRIP = 5, 10000, 0.25, 0.05
Q = ["hold", "move", "near", "turn"]


def load(path=None):
    d = pd.read_csv(path or os.path.join(ROOT, "data", "NQ_5m.csv"))
    t = d["time"].to_numpy(np.int64)
    off = offsets(t, "true")
    et = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York")
    day = (et + pd.Timedelta(hours=6)).tz_localize(None).normalize()
    x = pd.DataFrame({"t": t, "h": d["high"] - off, "l": d["low"] - off, "c": d["close"] - off, "day": day})
    x["roll"] = np.r_[False, np.abs(np.diff(off)) > 0]
    g = x.groupby("day").agg(h=("h", "max"), l=("l", "min"), n=("h", "size"), r=("roll", "any"))
    full = (g["n"] >= 200) & ~g["r"]
    rng = (g["h"] - g["l"])[full]
    adr = rng.rolling(20).mean().shift(1).reindex(g.index).ffill()          # known before the session opens
    x["adr"] = adr.reindex(x["day"]).to_numpy()
    x = x[x["adr"].notna()].reset_index(drop=True)
    g = g[full & adr.notna()].assign(adr=adr)
    return x, g


def level(L, A, keep=False):
    """every touch of one price: the sums the statistics need, and (keep) the touches themselves"""
    h, l, c, D, lo, hi, roll = A
    T = np.flatnonzero((lo <= L) & (hi >= L))
    n = held = m = 0
    mv = 0.0
    ev, i, N = [], 1, len(c)
    while True:
        k = np.searchsorted(T, i)
        if k >= len(T):
            break
        a = int(T[k])
        s = 1 if c[a - 1] > L else -1                                       # +1 = came from above
        d = D[a] * QD
        j, res = a, 0
        while j < N and not res:
            z = slice(j, min(N, j + 600))
            bey, back = (l[z] <= L - d, h[z] >= L + d) if s > 0 else (h[z] >= L + d, l[z] <= L - d)
            if j == a:
                back = back.copy()
                back[0] = (c[a] - L) * s >= d                               # in the touch bar itself "back" counts only at its close
            hit = bey | back
            if hit.any():
                q = int(hit.argmax())
                j += q
                res = (-1 if (c[j] - L) * s < 0 else 1) if bey[q] and back[q] else (-1 if bey[q] else 1)
            else:
                j = z.stop
        if not res:
            break
        if not roll[max(a - 12, 0):max(j, a + 24) + 1].any():
            n += 1
            held += res > 0
            if a + 12 < N:
                mv += abs(c[a + 12] - L) / d
                m += 1
            if keep:
                ev.append((a, s, res, j - a, d))
        i = j + 1
    return (n, held, mv, m), ev


def table(x, g):
    """one row per price, every 5 points: touches, holds, move, bars near, highs and lows near"""
    pc = np.r_[x["c"].iloc[0], x["c"].to_numpy()[:-1]]
    roll = x["roll"].to_numpy()
    h, l, c, D = (x[k].to_numpy(float) for k in ("h", "l", "c", "adr"))
    pc = np.where(roll, c, pc)
    A = (h, l, c, D, np.minimum(l, pc), np.maximum(h, pc), roll)
    lv = np.arange(np.ceil(l.min() / STEP) * STEP, h.max(), STEP)
    S = np.zeros((len(lv), 6))
    ext = np.r_[g["h"], g["l"]]
    ew = np.r_[g["adr"], g["adr"]] * STRIP
    for i, L in enumerate(lv):
        S[i, :4] = level(L, A)[0]
        S[i, 4] = (np.abs(c - L) <= D * STRIP).sum()
        S[i, 5] = (np.abs(ext - L) <= ew).sum()
    return lv, S, A


def stat(s):
    """sums (…, 6) -> hold share, move, near, turn"""
    return np.stack([s[..., 1] / np.maximum(s[..., 0], 1), s[..., 2] / np.maximum(s[..., 3], 1), s[..., 4], s[..., 5]], -1)


def family(lv, S, grid, seed=1226, ns=NS):
    """round levels against random levels of the same neighbourhood"""
    rng = np.random.default_rng(seed)
    key = np.round(lv / grid).astype(int)
    rnd = np.flatnonzero(np.isclose(lv % grid, 0))
    real, acc = stat(S[rnd].sum(0)), np.zeros((ns, 6))
    for r in rnd:
        w = np.flatnonzero((key == key[r]) & (np.arange(len(lv)) != r))
        acc += S[rng.choice(w, ns)]
    luck = stat(acc)
    mid = luck.mean(0)
    p = (1 + (np.abs(luck - mid) >= np.abs(real - mid) - 1e-12).sum(0)) / (ns + 1)
    lo, hi = np.percentile(luck, [2.5, 97.5], axis=0)
    out = {"grid": grid, "levels": int(len(rnd)), "n": int(S[rnd, 0].sum()), "n_luck": round(float(acc[:, 0].mean()), 1)}
    for i, k in enumerate(Q):
        u = mid[i] if k in ("near", "turn") else 1.0                        # counts as a multiple of a random price
        out[k] = {"v": round(float(real[i] / u), 4), "luck": round(float(mid[i] / u), 4), "band": [round(float(lo[i] / u), 4), round(float(hi[i] / u), 4)], "p": round(float(p[i]), 4)}
    return out


def holm(ps):
    o = np.argsort(ps)
    adj, run = np.empty(len(ps)), 0.0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


def paths(x, A, lv, levels, cap=240):
    """one hour before to two hours after a touch, every 15 minutes, in quarter days from the level; thinned evenly over the years"""
    c, ev = A[2], []
    for L in levels:
        ev += [(a, L, s, r, d) for a, s, r, _, d in level(L, A, True)[1]]
    ev = sorted(e for e in ev if e[0] >= 12 and e[0] + 24 < len(c))
    pick = [ev[i] for i in np.unique(np.linspace(0, len(ev) - 1, min(cap, len(ev))).astype(int))]
    P = []
    for a, L, s, r, d in pick:
        y = np.r_[c[a - 12:a - 2:3], np.nan, c[a + 3:a + 25:3]]             # -60 -45 -30 -15 | the level | +15 … +120
        y = np.where(np.isnan(y), L, y)
        P.append({"d": str(x["day"].iloc[a].date())[:7], "L": int(L), "s": int(s), "r": int(r), "y": [round(float(v), 1) for v in np.clip((y - L) / d, -6, 6)]})
    return P


def build(path=None) -> dict:
    x, g = load(path)
    lv, S, A = table(x, g)
    F = {str(k): family(lv, S, k) for k in (500, 100)}
    adj = holm([F[k][q]["p"] for k in F for q in Q])
    for i, (k, q) in enumerate((k, q) for k in F for q in Q):
        F[k][q]["holm"] = round(float(adj[i]), 4)
        F[k][q]["real"] = bool(adj[i] < 0.05)
    mid = len(x) // 2                                                       # the same question in each half of the history
    for k in F:
        F[k]["half"] = []
        for a, b in ((0, mid), (mid, len(x))):
            z = x.iloc[a:b].reset_index(drop=True)
            gz = g[(g.index >= z["day"].iloc[0]) & (g.index <= z["day"].iloc[-1])]
            F[k]["half"].append([z, gz])
    H = [table(*F["500"]["half"][i])[:2] for i in (0, 1)]
    for k in F:
        F[k]["half"] = [{q: family(H[i][0], H[i][1], int(k), ns=2000)[q] for q in Q} | {"n": family(H[i][0], H[i][1], int(k), ns=2)["n"]} for i in (0, 1)]
    near = [int(L) for L in np.array([-1, 0, 1]) * 500 + round(float(g["h"].iloc[-1] + g["l"].iloc[-1]) / 1000) * 500]
    rows = []
    for L in lv[np.isclose(lv % 500, 0)]:
        (n, held, _, _), ev = level(L, A, True)
        if n:
            rows.append({"L": int(L), "n": int(n), "held": int(held), "up": int(sum(e[1] < 0 for e in ev)), "first": str(x["day"].iloc[ev[0][0]].date()), "last": str(x["day"].iloc[ev[-1][0]].date())})
    ev = [e for L in lv[np.isclose(lv % 500, 0)] for e in level(L, A, True)[1]]
    side = {n: {"n": sum(e[1] == s for e in ev), "held": sum(e[1] == s and e[2] > 0 for e in ev)} for n, s in (("below", -1), ("above", 1))}
    adr = float(g["adr"].iloc[-1])
    five = lv[np.isclose(lv % 500, 0)]                                      # the random floor of the picture: one random price per round one
    shift = np.random.default_rng(500).choice(np.r_[np.arange(-245, -45, 5), np.arange(50, 250, 5)], len(five))
    return {"id": "roundnum", "asof_et": str(x["day"].iloc[-1].date()), "from": str(x["day"].iloc[0].date()), "sessions": int(len(g)), "shuffles": NS,
            "quarter_day_pts": int(round(adr * QD / 5) * 5), "strip_pts": int(round(adr * STRIP)), "wait_min": int(np.median([e[3] for e in ev]) * 5), "family": F, "side": side,
            "levels": rows, "now": near, "paths": paths(x, A, lv, five), "random": [{k: v for k, v in q.items() if k != "L"} for q in paths(x, A, lv, five + shift)], "source": "NQ futures, 5-minute bars, true prices (contract rolls taken off)", "rolls": len(rolls())}


def save(d, out):
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"), allow_nan=False)
    os.replace(tmp, out)
    return os.path.getsize(out)


def cli(name, build, out, say, argv=None) -> int:
    ap = argparse.ArgumentParser(description=name + " hub file")
    ap.add_argument("--out", default=out)
    ap.add_argument("--offline", action="store_true", help="the last good file stays")
    a = ap.parse_args(argv)
    if a.offline:
        print(name + ": offline, kept the last good file")
        return 0 if os.path.exists(a.out) else 1
    try:
        d = build()
    except Exception as e:                                                  # noqa: BLE001 - the last good file stays
        print("%s: kept the last good file (%s: %s)" % (name, type(e).__name__, e))
        return 1
    print(name + ":", say(d), "to", d["asof_et"], save(d, a.out), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(cli("roundnum", build, OUT, lambda d: "%d touches of the 500s" % d["family"]["500"]["n"]))
