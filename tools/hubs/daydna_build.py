"""Data hub "Day DNA" (wave 12-26, lane d-heart): when NQ makes the high and the low of its day, nq/hubs/daydna.json.

Two days are measured from data/NQ_5m.csv (Oct 2021 on): `rth` = 9:30 AM to 4 PM New York in 15-minute rungs, `full` = 6 PM to 5 PM in
30-minute rungs. For each: the share of days whose high / low was made in each rung, all days and by weekday.

  luck    the plain base rate. The same days with every 5-minute bar's direction turned by a coin (its size, wicks and time of day stay):
          what the picture looks like when price has no memory at all. A bulge that is also in `luck` is not a pattern of the market.
  by      by this time, how many days had already made their high, their low, one of them, both; real and luck.
  hold    "the high so far at 11:00 stays the high of the day": by time and by how far price stands below it now (in shares of the usual
          day range known the evening before), with n, real and luck. Lows are measured the same way.
  wd      is a weekday different? The largest gap between a weekday and all days, against 2,000 shuffles of the weekday labels.
  halves  the same shares in 2021-24 and in 2025-26: does the picture stay?

    python -X utf8 tools/hubs/daydna_build.py [--offline] [--out X]

NQ futures bars only, derived shares only; no network, no account. On an error the last good file stays.
Tests: python -X utf8 tests/test_w26_d-heart.py
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from heartbeat_build import ROOT, clock, grid, load            # noqa: E402

OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "daydna.json")
WD = ["Mon", "Tue", "Wed", "Thu", "Fri"]
KIND = {"rth": {"a": 930 // 5, "b": 1320 // 5, "rung": 3, "name": "9:30 AM to 4 PM"},
        "full": {"a": 0, "b": 276, "rung": 6, "name": "6 PM to 5 PM"}}
NEAR = [0.05, 0.15, 0.30, 0.50]                 # how far price stands from the extreme, in usual day ranges
COINS = 20                                      # coin-flipped copies of every day


def coin(o, h, l, c, rng):
    """the same bars, each one's direction turned by a coin: paths with the real size, wicks and time of day but no memory."""
    s = rng.choice([-1.0, 1.0], o.shape)
    prev = np.concatenate([o[:, :1], c[:, :-1]], axis=1)
    step, up, dn = c - prev, h - prev, l - prev
    close = o[:, :1] + np.cumsum(step * s, axis=1)
    p2 = np.concatenate([o[:, :1], close[:, :-1]], axis=1)
    return p2 + np.where(s > 0, up, -dn), p2 + np.where(s > 0, dn, -up), close


def shares(idx, n):
    return np.bincount(idx, minlength=n) / max(1, len(idx))


def extremes(h, l, rung):
    """rung of the day's first high and first low"""
    return np.argmax(h, axis=1) // rung, np.argmin(l, axis=1) // rung


def by_time(hi, lo, n):
    """share of days that already had the high / the low / one of them / both after each rung"""
    t = np.arange(n)[None, :]
    a, b = hi[:, None] <= t, lo[:, None] <= t
    return [x.mean(0) for x in (a, b, a | b, a & b)]


def holds(h, l, c, size, times):
    """per time and distance bucket: (stayed, n) for highs and lows"""
    res = np.zeros((2, len(times), len(NEAR) + 1, 2), int)
    for i, t in enumerate(times):
        for side, (ext, far) in enumerate(((h[:, :t].max(1), h[:, t:].max(1)), (-l[:, :t].min(1), -l[:, t:].min(1)))):
            now = c[:, t - 1] * (1 if side == 0 else -1)
            b = np.digitize((ext - now) / size, NEAR)
            ok = far <= ext
            for k in range(len(NEAR) + 1):
                m = b == k
                res[side, i, k] = (int((ok & m).sum()), int(m.sum()))
    return res


def pct(a, d=1):
    return [round(100 * float(x), d) for x in a]


def one(days, g, kind) -> dict:
    K = KIND[kind]
    a, b, rung = K["a"], K["b"], K["rung"]
    o, h, l, c = (g[k][:, a:b] for k in ("open", "high", "low", "close"))
    ok = np.isfinite(o).all(1) & np.isfinite(c).all(1)
    o, h, l, c, dd = o[ok], h[ok], l[ok], c[ok], days[ok]
    n = (b - a) // rung
    hi, lo = extremes(h, l, rung)
    day = (h.max(1) - l.min(1))
    size = np.array([np.nan if i < 20 else np.median(day[i - 20:i]) for i in range(len(day))])       # the usual range, from the 20 days before
    use = np.isfinite(size)
    times = list(range(rung * 2, b - a, 6 if kind == "rth" else 12))
    rng = np.random.default_rng(1226)
    lh, ll, hr, hl = [], [], holds(h[use], l[use], c[use], size[use], times), 0
    for _ in range(COINS):
        ch, cl, cc = coin(o, h, l, c, rng)
        x, y = extremes(ch, cl, rung)
        lh.append(x), ll.append(y)
        hl = hl + holds(ch[use], cl[use], cc[use], size[use], times)
    lh, ll = np.concatenate(lh), np.concatenate(ll)
    wd, yr = np.array([d.dayofweek for d in dd]), np.array([d.year for d in dd])
    sh, sl = shares(hi, n), shares(lo, n)

    def gap(lab):                                   # the largest weekday-minus-all gap over rungs, highs and lows
        return max(np.abs(shares(x[lab == w], n) - s).max() for w in range(5) for x, s in ((hi, sh), (lo, sl)))
    real = gap(wd)
    p = float(np.mean([gap(rng.permutation(wd)) >= real for _ in range(2000)]))
    early = yr <= 2024
    _, w, r, side = max((abs(shares(x[wd == w], n)[r] - s[r]), w, r, k) for w in range(5) for k, x, s in (("high", hi, sh), ("low", lo, sl)) for r in range(n))
    top = {"w": w, "side": side, "t": clock((a + r * rung) * 5), "share": round(100 * float(shares((hi if side == "high" else lo)[wd == w], n)[r]), 1), "all": round(100 * float((sh if side == "high" else sl)[r]), 1)}
    wby = [by_time(hi[wd == w], lo[wd == w], n) for w in range(5)]
    table = [{"m": int(a * 5 + t * 5), "t": clock(a * 5 + t * 5),
              "real": [[[int(v) for v in hr[s, i, k]] for k in range(len(NEAR) + 1)] for s in (0, 1)],
              "luck": [[round(100 * hl[s, i, k, 0] / hl[s, i, k, 1], 1) if hl[s, i, k, 1] >= 100 else None for k in range(len(NEAR) + 1)] for s in (0, 1)]}
             for i, t in enumerate(times)]
    return {
        "name": K["name"], "n": int(len(dd)), "from": str(dd[0].date()), "to": str(dd[-1].date()), "step": rung * 5,
        "m": [int(a * 5 + i * rung * 5) for i in range(n)], "t": [clock(a * 5 + i * rung * 5) for i in range(n)],
        "hi": pct(sh, 2), "lo": pct(sl, 2), "luck_hi": pct(shares(lh, n), 2), "luck_lo": pct(shares(ll, n), 2),
        "wd": {"k": WD, "n": [int((wd == w).sum()) for w in range(5)], "hi": [pct(shares(hi[wd == w], n), 2) for w in range(5)],
               "lo": [pct(shares(lo[wd == w], n), 2) for w in range(5)], "gap": round(100 * float(real), 1), "p": round(p, 3), "top": top,
               "one": [pct(x[2]) for x in wby], "both": [pct(x[3]) for x in wby]},
        "halves": {"k": ["2021-24", "2025-26"], "n": [int(early.sum()), int((~early).sum())], "hi": [pct(shares(hi[m], n), 2) for m in (early, ~early)], "lo": [pct(shares(lo[m], n), 2) for m in (early, ~early)]},
        "by": {k: pct(v) for k, v in zip(("hi", "lo", "one", "both"), by_time(hi, lo, n))},
        "by_luck": {k: pct(v) for k, v in zip(("hi", "lo", "one", "both"), by_time(lh, ll, n))},
        "first": {"high": round(100 * float((hi < lo).mean()), 1), "low": round(100 * float((lo < hi).mean()), 1)},
        "size": round(float(size[-1]), 1), "near": NEAR, "hold": table,
        "last": [{"d": str(dd[i].date()), "hi": int(hi[i]), "lo": int(lo[i])} for i in range(max(0, len(dd) - 20), len(dd))],
    }


def build() -> dict:
    days, g = grid(load("5m"), 5, 0.80)
    r, f = one(days, g, "rth"), one(days, g, "full")
    if r["n"] < 500 or f["n"] < 500:
        raise ValueError("too few full days: %d / %d" % (r["n"], f["n"]))
    i = r["t"].index("10:15 AM")
    return {
        "id": "daydna", "asof_et": r["to"], "source": "NQ futures, 5-minute bars (own files)", "rth": r, "full": f,
        "headline": "By 10:30 AM, %d in 100 regular days had already made their high or their low. Pure coin-flip days: %d in 100." % (round(r["by"]["one"][i]), round(r["by_luck"]["one"][i])),
        "notes": ["Days with missing 5-minute bars (holidays, half days, gaps) are left out.", "A high or low made twice counts where it was made first.",
                  "From Oct 16 2026 the bars are MNQ (wicks about 0.6 points longer than NQ)."],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Day DNA hub file")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true", help="accepted for the nightly run; this hub never uses the network")
    a = ap.parse_args(argv)
    try:
        d = build()
    except Exception as e:                                       # noqa: BLE001 - the last good file stays
        print("daydna: kept the last good file (%s: %s)" % (type(e).__name__, e))
        return 1
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"), allow_nan=False)
    os.replace(tmp, a.out)
    print("daydna:", d["rth"]["n"], "regular and", d["full"]["n"], "full days to", d["asof_et"], os.path.getsize(a.out), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
