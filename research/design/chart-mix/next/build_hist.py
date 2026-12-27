"""What happens next, part 0: every first touch of ten kinds of level since October 2021, and what NQ did in the hour after.
READ ONLY research on data/NQ_5m.csv. Nothing here trades.      python -I build_hist.py [out_dir]

SESSION   6:00 PM New York to 5:00 PM the next day, named after the day it ends on.
LEVELS    pdh pdl  high / low of the last regular session (9:30 AM to 4 PM) before this one      known from 6:00 PM
          ash asl  high / low of 8 PM to midnight                                                known from midnight
          loh lol  high / low of 2 to 5 AM                                                       known from 5:00 AM
          onh onl  high / low of 6 PM to 9:30 AM                                                 known from 9:30 AM
          orh orl  high / low of 9:30 to 10 AM                                                   known from 10:00 AM
TOUCH     the first 5-minute candle after the level is known that trades at it or beyond it. One per level per session.
          If price is already at it or past it when the level becomes known (the night can open past yesterday's high) there is
          nothing to come up to: no touch is counted.
HOUR      the count starts when the touching candle closes. 12 candles later the hour is over.
          past = the last trade of that hour is beyond the level. back = it is not (exactly on the level counts as back).
          No full hour left before 5 PM (or a hole in the data) = left out.
FAST      the touching candle was at least 1.5 times its normal size: high minus low against the middle (median) high minus low
          of the last 60 sessions at that same clock time, only sessions before it.
RANDOM    the same question for a price that means nothing. For every real touch, on each of the 30 sessions before and the 30 after
          it (never the same one): take the price at the same clock time the level became known, go just as far away on the same
          side (the distance is scaled by the two sessions' normal hour), then first touch, then one hour. A price closer than a
          tenth of a normal hour to a real level KNOWN AT THAT MOMENT is not used. (Leaving out prices near levels that form later
          would be cheating: the later high is where price turned. It moved this count by 2 to 4 in 100 when tried.)
CUT       every count exists for each recorded day with only the sessions before it, and for "all".
"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else HERE
SRC = "/home/user/olympus/data/NQ_5m.csv"
KINDS = ["pdh", "pdl", "ash", "asl", "loh", "lol", "onh", "onl", "orh", "orl"]
FROM = {"pd": 0, "as": 6 * 12, "lo": 11 * 12, "on": 186, "or": 192}          # slot of the session (5 minutes each, 0 = 6 PM) from which the level is known
BOX = {"as": (24, 72), "lo": (96, 132), "on": (0, 186), "or": (186, 192)}    # the slots that make it
RTH = (186, 264); END = 276; FAST = 1.5                                                  # 9:30 AM to 4 PM; 5 PM
NB = 30                                                                      # sessions before and after for the random price

d = pd.read_csv(SRC).drop_duplicates("time").sort_values("time")
w = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
sess = (w + pd.Timedelta(hours=6)).dt.normalize()
slot = (((w + pd.Timedelta(hours=6)) - sess).dt.total_seconds() // 300).astype(int)
d = d.assign(sess=sess.values, slot=slot.values)
d = d[d.slot < END]
days = sorted(d.sess.unique()); nD = len(days); at = {x: i for i, x in enumerate(days)}
O, H, L, C = (np.full((nD, END), np.nan) for _ in range(4)); I = d.sess.map(at).values; S = d.slot.values
for A, k in ((O, "open"), (H, "high"), (L, "low"), (C, "close")): A[I, S] = d[k].values
has = ~np.isnan(C); print("sessions", nD, str(days[0])[:10], str(days[-1])[:10], "bars", has.sum())

# ---- the ten levels of every session, None when the box has holes
def box(i, a, b, need):
    m = has[i, a:b]
    return (np.nanmax(H[i, a:b]), np.nanmin(L[i, a:b])) if m.sum() >= need * (b - a) else (np.nan, np.nan)
LV = np.full((nD, 10), np.nan); prev = None; holes = {}
for i in range(nD):
    if prev is not None and (days[i] - days[prev]) <= np.timedelta64(6, "D"): LV[i, 0], LV[i, 1] = np.nanmax(H[prev, RTH[0]:RTH[1]]), np.nanmin(L[prev, RTH[0]:RTH[1]])
    for j, k in ((2, "as"), (4, "lo"), (6, "on"), (8, "or")): LV[i, j], LV[i, j + 1] = box(i, *BOX[k], .9 if k != "or" else 1)
    if has[i, RTH[0]:RTH[1]].sum() >= 36: prev = i                              # a regular session of at least 3 hours (half days count)

# ---- normal 15-minute and 1-hour range at each clock time: middle of the last 60 sessions, only sessions before this one
def rng(n):
    hh, ll = np.full_like(H, np.nan), np.full_like(L, np.nan)
    for s in range(END):
        a = max(0, s - n + 1); ok = has[:, a:s + 1].all(axis=1)
        hh[:, s] = np.where(ok, H[:, a:s + 1].max(axis=1), np.nan); ll[:, s] = np.where(ok, L[:, a:s + 1].min(axis=1), np.nan)
    R = pd.DataFrame(hh - ll); return R.rolling(60, min_periods=20).median().shift(1).values
import warnings; warnings.simplefilter("ignore")
N5, N60 = rng(1), rng(12)
dayhr = np.nanmedian(N60[:, 186:264], axis=1)

def touch(i, f, px, up):
    """first slot >= f that reaches px, or None"""
    hit = (H[i, f:] >= px) if up else (L[i, f:] <= px); k = np.argmax(hit)
    return f + int(k) if hit[k] else None
def after(i, s, px, up):
    """-> 13 offsets from the level in the direction 'past' (close of the touching candle, then every 5 minutes), or None"""
    if s + 12 >= END or not has[i, s:s + 13].all(): return None
    return (C[i, s:s + 13] - px) * (1 if up else -1)
def size(i, s):
    n = N5[i, s]
    return (H[i, s] - L[i, s]) / n if n == n and n > 0 else np.nan
def start(i, f):
    k = f
    while k < END and not has[i, k]: k += 1
    return k if k < min(END, f + 4) else None

KNOWN = np.array([FROM[k[:2]] for k in KINDS])
ev, why = [], {k: dict(sessions=0, past_already=0, untouched=0, nohour=0) for k in KINDS}
for i in range(nD):
    for j, kd in enumerate(KINDS):
        px, up, f = LV[i, j], j % 2 == 0, FROM[kd[:2]]
        if px != px: continue
        f = start(i, f)
        if f is None: continue
        why[kd]["sessions"] += 1; o = O[i, f]
        if (o >= px if up else o <= px): why[kd]["past_already"] += 1; continue
        s = touch(i, f, px, up)
        if s is None: why[kd]["untouched"] += 1; continue
        y = after(i, s, px, up)
        if y is None: why[kd]["nohour"] += 1; continue
        ev.append((i, j, f, s, px, abs(px - o), size(i, s), y))
print("touches with a full hour", len(ev)); [print(k, v) for k, v in why.items()]

# ---- the random price
CUTS = ["2026-11-20", "2026-11-25", "2026-12-22", "2026-12-23"]; ci = [int(np.searchsorted(np.array(days), np.datetime64(c))) for c in CUTS] + [nD]
hour = lambda t: int((18 + (t * 5) // 60) % 24)
cnt = np.zeros((len(ci), 10, 24, 2, 2), int); rp = []                          # cut, kind, hour, fast, [tries, past]
def cases(i, j, f, dist):
    """every random price for one real touch, nearest earlier session first"""
    up = j % 2 == 0; sg = 1 if up else -1
    for r in list(range(i - 1, max(-1, i - NB - 1), -1)) + list(range(i + 1, min(nD, i + NB + 1))):
        g = start(r, f)
        if g is None or g != f or not (dayhr[r] == dayhr[r] and dayhr[i] == dayhr[i]): continue
        q = O[r, g] + sg * max(.25, round(dist * dayhr[r] / dayhr[i] * 4) / 4)
        real = LV[r][(KNOWN <= f) & ~np.isnan(LV[r])]
        if len(real) and np.abs(real - q).min() < .1 * dayhr[r]: continue
        t = touch(r, g, q, up)
        if t is None: continue
        z = after(r, t, q, up)
        if z is not None: yield r, t, size(r, t), z
for (i, j, f, s, px, dist, spd, y) in ev:
    first = None
    for r, t, sz, z in cases(i, j, f, dist):
        if first is None: first = (r, t, sz, z)
        a = max(i, r); k = (j, hour(t), int(sz == sz and sz >= FAST)); past = int(z[12] > 0)
        for c, lim in enumerate(ci):
            if a < lim: cnt[(c, *k, 0)] += 1; cnt[(c, *k, 1)] += past
    rp.append(first)
print("random tries", cnt[-1, ..., 0].sum(), "past", round(cnt[-1, ..., 1].sum() / cnt[-1, ..., 0].sum() * 100, 1), "% real", round(np.mean([e[7][12] > 0 for e in ev]) * 100, 1), "%")

# ---- pack: 85 letters, two of them hold +-3,612 quarter points. A path is its first offset and then the 12 steps, lossless.
AB = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!#%()*+,-./:;=?@[]^_{|}"; assert len(AB) == 85 == len(set(AB))
def num(v, n):
    v = int(v); assert 0 <= v < 85 ** n, (v, n); out = ""
    for _ in range(n): out = AB[v % 85] + out; v //= 85
    return out
def path(y):
    q = [int(round(v * 4)) for v in y]; assert all(abs(q[k] - y[k] * 4) < 1e-6 for k in range(13))
    return "".join(num(v + 3612, 2) for v in [q[0]] + [q[k] - q[k - 1] for k in range(1, 13)])
rat = lambda z: num(min(7224, round(z * 100)) if z == z else 0, 2)               # 0 = not known (first weeks of the file)
kinds = {k: {"n": 0, **{a: int(b) for a, b in why[k].items()}, "e": [], "r": []} for k in KINDS}
for (i, j, f, s, px, dist, spd, y), q in zip(ev, rp):
    k = kinds[KINDS[j]]; k["n"] += 1; k["e"].append(num(i, 2) + num(s, 2) + num(round(px * 4), 3) + rat(spd) + path(y))
    if q: k["r"].append(num(i, 2) + num(q[0], 2) + num(q[1], 2) + rat(q[2]) + path(q[3]))
for k in kinds.values(): k["e"], k["r"] = "".join(k["e"]), "".join(k["r"])
rnd = {k: [[v for h in range(24) for fa in (0, 1) if cnt[c, j, h, fa, 0] for v in (h, fa, int(cnt[c, j, h, fa, 0]), int(cnt[c, j, h, fa, 1]))] for c in range(len(ci))] for j, k in enumerate(KINDS)}
epoch = [int(np.datetime64(x, "D").astype(int)) for x in days]
norm = {c: [None if v != v else round(float(v), 3) for v in N5[ci[n]]] for n, c in enumerate(CUTS)}
doc = {"v": 1, "about": "Every first touch of ten kinds of level and the hour after it. Counts of what happened, never a forecast.", "since": str(days[0])[:10], "to": str(days[-1])[:10], "sessions": nD,
       "fast": FAST, "around": NB, "d0": epoch[0], "dd": "".join(AB[epoch[k] - epoch[k - 1]] for k in range(1, nD)), "cuts": CUTS, "kinds": kinds, "rnd": rnd, "norm": norm}
txt = "/* made by build_hist.py from data/NQ_5m.csv. Counts of what happened, never a forecast. */\nwindow.NEXT_HIST=" + json.dumps(doc, separators=(",", ":")) + ";\n"
assert "\\" not in txt.split("=", 1)[1] and "<" not in txt
open(os.path.join(OUT, "hist.js"), "w").write(txt); print("hist.js", len(txt) // 1024, "KB")
if os.path.isdir(os.path.join(OUT, "work")):
    np.save(os.path.join(OUT, "work", "ev.npy"), np.array([(e[0], e[1], e[2], e[3], e[4], e[5], e[6], *e[7]) for e in ev])); np.save(os.path.join(OUT, "work", "cnt.npy"), cnt)
    np.save(os.path.join(OUT, "work", "days.npy"), np.array([str(x)[:10] for x in days])); np.save(os.path.join(OUT, "work", "lv.npy"), LV)
