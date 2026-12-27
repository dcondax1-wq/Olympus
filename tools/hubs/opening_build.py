"""Data hub "The first 30 minutes" (wave 12-26, lane d-river): five kinds of open and what each day became. Writes nq/hubs/opening.json.

  kinds    from where 9:30 and 10:00 sit inside the range of the first 30 minutes (0 = its low, 1 = its high):
             straight up    opened in the bottom 30%, at 10:00 in the top 30%        straight down   the mirror
             turned up      not that, and at 10:00 in the top 30% (it dipped first)  turned down     the mirror
             no winner      at 10:00 in the middle 40%
  what     for each kind and for all days: where 4 PM closed against the opening range (above / inside / below), whether its high or low
           broke later, how far the whole day ran in opening ranges; by-day bootstrap ranges and the count.
  coin     the same days with every later 5-minute bar flipped by a coin (same sizes, same 10:00 spot): what plain luck gives from there.
  check    the same count with other cuts (25%, 35%) and in two halves of the years, so a lucky cut shows.
  trade    going with the opening from 10:00 to 4 PM on one micro, costs in, next to buying every day: is there money in it?
  paths    every day as a line from its own open, in opening ranges: 9:30 to 10:00 every 5 minutes, then every 15 (2 characters a point).

    python -X utf8 tools/hubs/opening_build.py              # writes the file
    python -X utf8 tools/hubs/opening_build.py --offline    # the same: this hub never uses the network
    python -X utf8 tools/hubs/opening_build.py --out X

data/NQ_5m.csv (NQ futures); data/ES_5m.csv only to try the best trade a second time. Derived numbers only, no account. Too few bars = the last good file stays.
Tests: python -X utf8 tests/test_w26_d-river.py
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "opening.json")
KINDS = ["up", "down", "turnup", "turndown", "none"]
ABC = "".join(chr(c) for c in range(35, 127) if c not in (92, 60)).replace("@", "!")      # 90 safe characters; no @: the site build masks anything shaped like an email
LIM = 8.0                                                             # paths are held at 8 opening ranges either way
AT = [-1, 0, 1, 2, 3, 4, 5] + list(range(8, 78, 3))                    # bar closes a path is read at (-1 = the open)


def load(path: str | None = None):
    b = pd.read_csv(path or os.path.join(ROOT, "data", "NQ_5m.csv")).drop_duplicates("time").sort_values("time")
    e = pd.to_datetime(b["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    b["s"] = (e.dt.hour * 60 + e.dt.minute - 570) // 5
    b["day"] = e.dt.strftime("%Y-%m-%d")
    b = b[(b["s"] >= 0) & (b["s"] < 78)]
    p = {k: b.pivot_table(index="day", columns="s", values=k).reindex(columns=range(78)) for k in ("open", "high", "low", "close")}
    ok = p["close"].notna().all(axis=1)
    return list(p["close"].index[ok]), {k: v[ok].to_numpy(float) for k, v in p.items()}


def kind(o, h, l, c, cut: float = 0.3) -> np.ndarray:
    hi, lo = h[:, :6].max(1), l[:, :6].min(1)
    r = np.maximum(hi - lo, 0.25)
    a, z = (o[:, 0] - lo) / r, (c[:, 5] - lo) / r
    k = np.full(len(o), 4)
    k[z >= 1 - cut] = 2
    k[z <= cut] = 3
    k[(z >= 1 - cut) & (a <= cut)] = 0
    k[(z <= cut) & (a >= 1 - cut)] = 1
    return k


def became(h, l, c) -> dict:
    """yes / no tables per day: where it closed and what broke after 10:00"""
    hi, lo, z = h[:, :6].max(1), l[:, :6].min(1), c[:, -1]
    up, dn = h[:, 6:].max(1) > hi, l[:, 6:].min(1) < lo
    return {"above": z > hi, "inside": (z <= hi) & (z >= lo), "below": z < lo, "hiBroke": up, "loBroke": dn, "both": up & dn, "higher": z > c[:, 5]}


def coin(o, h, l, c, rng):
    """the later bars, each one flipped upside down on a coin toss and joined up again from the 10:00 close"""
    f = rng.choice([-1.0, 1.0], (len(o), 72))
    prev = c[:, 5:-1]
    up, dn, mv = h[:, 6:] - prev, l[:, 6:] - prev, c[:, 6:] - prev
    C = c[:, 5:6] + np.cumsum(f * mv, axis=1)
    P = np.concatenate([c[:, 5:6], C[:, :-1]], axis=1)
    H, L = P + np.where(f > 0, up, -dn), P + np.where(f > 0, dn, -up)
    j = lambda a, b: np.concatenate([a[:, :6], b], axis=1)
    return j(h, H), j(l, L), j(c, C)


def ci(x: np.ndarray, rng) -> list:
    s = x[rng.integers(0, len(x), (2000, len(x)))].mean(1) * 100
    return [round(float(v)) for v in np.percentile(s, [2.5, 97.5])]


def enc(v: np.ndarray) -> str:
    q = np.round((np.clip(v, -LIM, LIM) + LIM) / (2 * LIM) * (90 * 90 - 1)).astype(int)
    return "".join(ABC[x // 90] + ABC[x % 90] for x in q)


def sell_down(days, p, mult: float) -> dict:
    """the best cell above on its own, to try it where it was not found: sell the 10:00 close after a straight-down open, stop 1 tick over the
    opening high, out at 4 PM, one micro (mult dollars a point), $2.60 of fees and a tick of slip on each side"""
    o, h, l, c = (p[k] for k in ("open", "high", "low", "close"))
    d, x = np.where(kind(o, h, l, c) == 1)[0], []
    for i in d:
        st = h[i, :6].max() + 0.25
        hit = np.where(h[i, 6:] >= st)[0]
        x.append((c[i, 5] - 0.25 - (max(st, o[i, 6 + hit[0]]) if len(hit) else c[i, -1]) - 0.25) * mult - 2.6)
    x, when = np.array(x), np.array([days[i] for i in d])
    cell = lambda m: {"n": int(m.sum()), "net": int(round(float(x[m].sum()))), "avg": round(float(x[m].mean()), 1) if m.any() else None}
    return {"from": days[0], "all": cell(when > "0"), "h1": cell((when >= "2026-01") & (when < "2026-07")), "h2": cell((when >= "2026-07") & (when < "2027"))}


def build(path: str | None = None, tosses: int = 60) -> dict:
    days, p = load(path)
    if len(days) < 250:
        raise ValueError("only %d full days" % len(days))
    o, h, l, c = (p[k] for k in ("open", "high", "low", "close"))
    rng = np.random.default_rng(1226)
    k = kind(o, h, l, c)
    r = np.maximum(h[:, :6].max(1) - l[:, :6].min(1), 0.25)
    B = became(h, l, c)
    luck = {q: np.zeros(len(days)) for q in B}
    lsize = np.zeros((tosses, len(days)))
    for t in range(tosses):
        ch, cl, cc = coin(o, h, l, c, rng)
        for q, v in became(ch, cl, cc).items():
            luck[q] += v / tosses
        lsize[t] = (ch.max(1) - cl.min(1)) / r
    size = (h.max(1) - l.min(1)) / r
    pct = lambda x: round(100 * float(np.mean(x)), 1)

    def table(m):
        return {"n": int(m.sum()), **{q: {"p": pct(v[m]), "ci": ci(v[m], rng), "luck": pct(luck[q][m])} for q, v in B.items()},
                "size": [round(float(x), 1) for x in np.percentile(size[m], [10, 50, 90])], "sizeLuck": round(float(np.median(lsize[:, m])), 1),
                "open": round(float(np.median(r[m] / o[m, 0])) * 1e4) / 100}
    kinds = [table(k == i) for i in range(5)]
    everyone = table(np.ones(len(days), bool))
    half = np.array([d < "2024-07-01" for d in days])
    chk = {"split": "2024-07-01", "halves": [[{"n": int(((k == i) & s).sum()), "higher": pct(B["higher"][(k == i) & s])} for i in range(5)] for s in (half, ~half)],
           "base": [pct(B["higher"][half]), pct(B["higher"][~half])],
           "cuts": [{"cut": q, "n": [int((kk == i).sum()) for i in range(5)], "higher": [pct(B["higher"][kk == i]) for i in range(5)]} for q in (0.25, 0.35) for kk in (kind(o, h, l, c, q),)]}
    # is the opening range wide or narrow for lately? wide = more than the median of the 20 openings before it
    prior = pd.Series(r).rolling(20).median().shift(1).to_numpy()
    wide, nar = r > 1.3 * prior, r < prior / 1.3
    width = [{"k": q, "n": int(m.sum()), "size": [round(float(x), 1) for x in np.percentile(size[m], [10, 50, 90])]} for q, m in (("narrow", nar), ("usual", ~np.isnan(prior) & ~wide & ~nar), ("wide", wide))]
    # follow the opening: buy (up kinds) or sell (down kinds) at the 10:00 close, out at 4 PM, one micro, costs in; next to holding every day
    cost = 3.6                                                         # dollars a round trip: fees 2.60 and one tick of slip on each side
    rest = c[:, -1] - c[:, 5]

    def follow(m, sign):
        x = sign * rest[m] * 2 - cost
        eq = np.cumsum(x)
        return {"n": int(m.sum()), "avg": round(float(x.mean()), 1), "halves": [round(float(x[s[m]].mean()), 1) for s in (half, ~half)], "win": pct(x > 0),
                "ci": [round(float(v)) for v in np.percentile(x[rng.integers(0, len(x), (2000, len(x)))].mean(1), [2.5, 97.5])], "dd": int(round(float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max())))}
    trade = {"cost": cost, "kinds": [follow(k == i, 1 if i in (0, 2) else -1) for i in range(4)], "hold": follow(np.ones(len(days), bool), 1)}
    # the same with a stop one tick beyond the other side of the opening range (a stop fills one tick worse, a gap at the bar's open)
    yr = np.array([int(d[:4]) for d in days])

    def stopped(i, sign):
        S_, H_, L_, O_, C_ = (h, h, l, o, c) if sign < 0 else (-l, -l, -h, -o, -c)      # a buy is the mirror of a sell
        x = np.zeros(int((k == i).sum()))
        for n_, d in enumerate(np.where(k == i)[0]):
            e, st = C_[d, 5] - 0.25, S_[d, :6].max() + 0.25
            hit = np.where(H_[d, 6:] >= st)[0]
            out_ = max(st, O_[d, 6 + hit[0]]) + 0.25 if len(hit) else C_[d, -1] + 0.25
            x[n_] = (e - out_) * 2 - 2.6
        eq, w, y = np.cumsum(x), x[x > 0].sum(), yr[k == i]
        return {"n": len(x), "avg": round(float(x.mean()), 1), "pf": round(float(w / max(1e-9, -x[x < 0].sum())), 2), "win": round(100 * float((x > 0).mean())),
                "ci": [round(float(v)) for v in np.percentile(x[rng.integers(0, len(x), (2000, len(x)))].mean(1), [2.5, 97.5])], "dd": int(round(float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()))),
                "years": [[int(q), int(round(float(x[y == q].sum())))] for q in sorted(set(yr))]}
    trade["stop"] = [stopped(i, 1 if i in (0, 2) else -1) for i in range(4)]
    trade["again"] = {"nq": sell_down(days, p, 2)}
    es = os.path.join(ROOT, "data", "ES_5m.csv")
    if path is None and os.path.exists(es):
        trade["again"]["es"] = sell_down(*load(es), 5)
    # does the size rule hold on days it has not seen? percent points from the older half, counted on the newer one
    out, tot = 0, 0
    for m in (wide, nar, ~np.isnan(prior) & ~wide & ~nar):
        lo, hi = np.percentile(size[m & half], [10, 90])
        z = size[m & ~half]
        out, tot = out + int(((z >= lo) & (z <= hi)).sum()), tot + len(z)
    chk["size"] = {"n": tot, "in": round(100 * out / tot)}
    paths = []
    for i in range(len(days)):
        v = np.array([(0.0 if a < 0 else c[i, a] - o[i, 0]) / r[i] for a in AT])
        paths.append(enc(v))
    e = np.where(B["above"], 2, np.where(B["below"], 0, 1))
    late = r[-20:]
    return {"v": 1, "made": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%MZ"), "from": days[0], "to": days[-1], "n": len(days), "kinds": kinds, "all": everyone,
            "check": chk, "trade": trade, "width": width, "lately": round(float(np.median(late)), 1), "abc": ABC, "lim": LIM, "at": AT,
            "days": [d[2:].replace("-", "") for d in days], "k": "".join(map(str, k)), "e": "".join(map(str, e)), "r": [int(round(x)) for x in r],
            "rest": [int(round(x)) for x in c[:, -1] - c[:, 5]], "paths": paths,
            "source": "NQ futures 5-minute bars, 9:30 AM to 4 PM New York, full days only"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    try:
        d = build()
    except Exception as e:  # noqa: BLE001
        print("opening: kept the last good file:", e)
        return 0 if os.path.exists(a.out) else 1
    raw = json.dumps(d, separators=(",", ":"), allow_nan=False)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out + ".tmp", "w", encoding="utf-8") as fh:
        fh.write(raw)
    os.replace(a.out + ".tmp", a.out)
    print("opening: %d days %s to %s, %d KB" % (d["n"], d["from"], d["to"], len(raw) // 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
