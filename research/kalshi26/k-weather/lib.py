"""Shared pieces: weather files -> what was known when; Kalshi quotes (old and new) in one shape; bets, fees, statistics."""
import bisect, calendar, collections, csv, datetime as dt, glob, gzip, io, json, math, os, pickle, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.expanduser("~/.cache/kweather")
sys.path[:0] = ["/home/user/kshare", HERE]
from fetch import CITY, TZ, ABROAD
FIT_END, FINAL_START = "2026-09-01", "2026-11-11"
Phi = lambda z: .5 * (1 + np.vectorize(math.erf, otypes=[float])(np.asarray(z, float) / math.sqrt(2)))
mid = lambda y, m, d: calendar.timegm((y, m, d, 0, 0, 0))
utc = lambda s: calendar.timegm((int(s[:4]), int(s[5:7]), int(s[8:10]), int(s[11:13]), int(s[14:16]), 0))
MON = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}


def day0(st, day):
    """local STANDARD midnight of that day, in UTC seconds (the climate day)"""
    y, m, d = map(int, day.split("-")); return mid(y, m, d) - {**TZ, **ABROAD}[st] * 3600


def rd(name):
    p = os.path.join(W, name); return gzip.open(p, "rt").read() if os.path.exists(p) else ""


class Station:
    def __init__(s, st):
        s.st, s.abroad = st, st in ABROAD
        s.cli = {} if s.abroad else {x["valid"]: (x["high"], x["low"]) for x in json.loads(rd(f"cli_{st}.gz") or '{"results":[]}')["results"]}
        # reports: (time, temperature, 6 h max, 6 h min) in F at home, whole C abroad
        s.o = []
        for l in rd(f"obs_{st}.gz").splitlines()[1:]:
            a = l.split(",", 3)
            if len(a) < 4: continue
            v = None if a[2] in ("M", "") else float(a[2]); hi = lo = None
            if not s.abroad:
                r = a[3].split(" RMK ")[-1] if " RMK " in a[3] else ""
                q = lambda z: (-1 if z[0] == "1" else 1) * int(z[1:]) / 10 * 1.8 + 32
                m = re.search(r"\bT([01]\d{3})[01]\d{3}", r); v = q(m[1]) if m else v
                m = re.search(r" 1([01]\d{3})\b", " " + r); hi = q(m[1]) if m else None
                m = re.search(r" 2([01]\d{3})\b", " " + r); lo = q(m[1]) if m else None
            if v is not None: s.o.append((utc(a[1]), v, hi, lo))
        s.o.sort(); s.ot = [x[0] for x in s.o]
        # National Blend: {(kind, day): [(run, value, spread)]}, and 3-hourly temperatures per run
        s.nb, s.tmp = collections.defaultdict(list), collections.defaultdict(list)
        t = rd(f"nbs_{st}.gz")
        for r in csv.DictReader(io.StringIO(t)) if t else ():
            run, ft = utc(r["runtime"]), utc(r["ftime"])
            if r["tmp"] and ft - run < 40 * 3600: s.tmp[run].append((ft, float(r["tmp"])))
            if r["txn"]:
                h = r["ftime"][11:13]; d = dt.date.fromisoformat(r["ftime"][:10])
                k = ("x", str(d - dt.timedelta(1))) if h == "00" else ("n", str(d)) if h == "12" else None
                if k: s.nb[k].append((run, float(r["txn"]), float(r["xnd"] or "nan")))
        for v in s.nb.values(): v.sort()
        for v in s.tmp.values(): v.sort()
        s.runs = sorted(s.tmp)
        # daily summary messages: (bulletin time, day, max, min)
        s.dsm = []
        for m in re.finditer(r"(?:US\d\d \w{4} (\d\d)(\d\d)(\d\d)[^\n]*\s+DSM\w+\s+)?K\w{3} DS (?:COR )?(?:(\d{4}) )?(\d\d)/(\d\d) (-?\d+?)(\d{4})/ *(-?\d+?)(\d{4})/", rd(f"dsm_{st}.gz")):
            mo, d = int(m[6]), int(m[5]); day = f"2026-{mo:02d}-{d:02d}"; t = None
            if m[1]:
                for k in (0, 1, 2):
                    z = dt.datetime(2026, mo, d) + dt.timedelta(k)
                    if z.day == int(m[1]): t = mid(z.year, z.month, z.day) + (int(m[2]) * 60 + int(m[3])) * 60
            elif m[4]: t = day0(st, day) + (int(m[4][:2]) * 60 + int(m[4][2:]) + 20) * 60      # no bulletin header in the archive: stamp + 20 min (headers elsewhere: + 15)
            if t: s.dsm.append((t, day, int(m[7]), int(m[9]), int(m[4]) if m[4] else None, bool(m[1])))
        s.dsm.sort()

    def blend(s, kind, day, t):
        """newest (value, spread) already public at t (2 h after the run's nominal time)"""
        v = [x for x in s.nb.get((kind, day), ()) if x[0] + 7200 <= t]; return v[-1][1:] if v else None

    def seen(s, kind, day, t):
        """extreme so far and newest reading from reports stamped 5+ min before t; None if the day has holes"""
        a = day0(s.st, day); i, j = bisect.bisect_left(s.ot, a), bisect.bisect_right(s.ot, min(t - 300, a + 86400))
        if j - i < max(2, (t - a) / 3600 * .7) or t - s.ot[j - 1] > 5400: return None
        up = kind == "x"; v = [x[1] for x in s.o[i:j]]
        for x in s.o[i:j]:
            z = x[2 if up else 3]
            if z is not None and x[0] - 6 * 3600 >= a - 600: v.append(z)
        return (max if up else min)(v), s.o[j - 1][1], s.ot[j - 1]

    def ahead(s, kind, day, t):
        """blend's hourly path: (extreme of what is still to come today, its value for now)"""
        i = bisect.bisect_right(s.runs, t - 7200) - 1
        if i < 0 or t - s.runs[i] > 14 * 3600: return None
        p = s.tmp[s.runs[i]]; T, V = [x[0] for x in p], [x[1] for x in p]; e = day0(s.st, day) + 86400
        if T[-1] < e - 3 * 3600 or T[0] > t + 3 * 3600: return None
        g = np.arange(t, e + 1, 1800); z = np.interp(g, T, V); return float(z.max() if kind == "x" else z.min()), float(z[0])


def stations(which=None):
    fn = os.path.join(W, "stations.pkl")
    if os.path.exists(fn) and not which: return pickle.load(open(fn, "rb"))
    r = {st: Station(st) for st in (which or sorted(set(CITY.values())) + list(ABROAD)) if os.path.exists(f"{W}/obs_{st}.gz")}
    if not which: pickle.dump(r, open(fn, "wb"))
    return r


def series(s):
    """(station, kind)"""
    m = re.match(r"KX(HIGH|LOW)C([A-Z]{4})$", s)
    if m and m[2] in ABROAD: return m[2], "x" if m[1] == "HIGH" else "n"
    m = re.match(r"KX(HIGH|LOW)(T?)([A-Z]+)$", s)
    if m:
        c = m[3] if m[3] in CITY else m[2] + m[3]
        if c in CITY: return CITY[c], "x" if m[1] == "HIGH" else "n"


def shape(m):
    s = series(m["s"])
    if not s or m["st"] not in ("less", "greater", "between"): return
    e = m["e"].split("-")[1]
    try: m["day"] = f"20{e[:2]}-{MON[e[2:5]]:02d}-{int(e[5:7]):02d}"
    except (KeyError, ValueError): return
    m["stn"], m["kind"] = s; m["y"] = m["res"] == "yes"
    m["lo"], m["hi"] = (-999, math.ceil(m["cs"]) - 1) if m["st"] == "less" else (math.floor(m["fs"]) + 1, 999) if m["st"] == "greater" else (math.ceil(m["fs"]), math.floor(m["cs"]))      # abroad: 3 to 4.9 C = 3 and 4
    try: m["val"] = float(m["ev"])
    except (TypeError, ValueError): m["val"] = None
    return m


def load(final=False):
    """markets with q = [(time, bid, ask)]; final=False never opens the Nov 11 - Dec 25 file"""
    out = []
    if not final:
        for fn in glob.glob(os.path.join(HERE, "../../kalshi_edge_C/data/snap_KX*.gz")):
            s = os.path.basename(fn)[5:-9]
            if not series(s) or not s.startswith(("KXHIGH", "KXLOW")): continue
            for l in gzip.open(fn, "rt"):
                m = json.loads(l)
                if not m["q"]: continue
                m["s"] = s; ct = m["ct"]; q = []
                for o, z in m.pop("q").items():
                    b = (ct // 3600) * 3600 - (int(o) - (ct % 3600 != 0)) * 3600 - (z[3] if len(z) > 3 else 0) * 3600
                    if z[0] is not None and z[1] is not None: q.append((b, z[0] / 100, z[1] / 100))
                m["q"] = sorted(q)
                if shape(m): out.append(m)
    else:
        for m in (m for fn in sorted(glob.glob(f"{W}/hourly_[hl]*.json.gz")) for m in json.load(gzip.open(fn, "rt"))):
            m["q"] = [(c[0], c[1], c[2]) for c in m["k"] if c[1] is not None and c[2] is not None]
            if m["q"] and shape(m): out.append(m)
    return out


def events(ms):
    ev = collections.defaultdict(list)
    for m in ms: ev[m["e"]].append(m)
    for v in ev.values(): v.sort(key=lambda m: m["lo"])
    return {e: v for e, v in ev.items() if len(v) >= 4 and sum(m["y"] for m in v) == 1 and all(a["hi"] + 1 == b["lo"] for a, b in zip(v, v[1:]))}


def quote(m, t, age=7200):
    i = bisect.bisect_right(m["q"], (t, 9, 9)) - 1
    if i < 0 or t - m["q"][i][0] > age: return None
    return m["q"][i][1:]


fee = lambda p: math.ceil(.07 * p * (1 - p) * 1e4 - 1e-9) / 1e4


def bet(m, side, q, t, rule, wide=.0601):
    """one contract at the ask, or None when it could not be bought under the rules"""
    b, a = q; p = round(a if side == "yes" else 1 - b, 4)
    if a - b > wide or not .02 <= p <= .98 or a <= b: return None
    w = m["y"] == (side == "yes")
    return dict(ticker=m["t"], side=side, t=int(t), price=p, fee=fee(p), won=bool(w), day=m["day"], pnl=round(w - p - fee(p), 4), rule=rule, e=m["e"], s=m["s"])


def pick(ms, ps, qs, t, gap, rule, seen=None):
    """every side whose model chance beats ask + fee by the gap"""
    out = []
    for m, p, q in zip(ms, ps, qs):
        if q is None or p is None: continue
        for side, pr, c in (("yes", p, q[1]), ("no", 1 - p, 1 - q[0])):
            if pr - c - fee(min(max(c, .001), .999)) >= gap:
                b = bet(m, side, q, t, rule)
                if b and (seen is None or m["t"] not in seen):
                    b["p"] = round(float(pr), 4); out.append(b); seen is not None and seen.add(m["t"])
    return out


def stat(B, reps=10000):
    if not B: return dict(n=0)
    d = np.array([b["day"] for b in B]); p = np.array([b["pnl"] for b in B]); c = np.array([b["price"] + b["fee"] for b in B]); u, ix = np.unique(d, return_inverse=True)
    P, C = np.bincount(ix, p), np.bincount(ix, c); k = np.random.default_rng(26).integers(0, len(u), (reps, len(u))); r = P[k].sum(1) / C[k].sum(1)
    cum = np.cumsum([b["pnl"] for b in sorted(B, key=lambda b: b["t"])]); L = m = 0
    for b in sorted(B, key=lambda b: b["t"]): L = 0 if b["won"] else L + 1; m = max(m, L)
    return dict(n=len(B), days=len(u), won=round(float(np.mean([b["won"] for b in B])), 4), price=round(float(np.mean([b["price"] for b in B])), 4), cents=round(float(p.mean()) * 100, 2), roi=round(float(p.sum() / c.sum()), 4),
                ci=[round(float(x), 4) for x in np.percentile(r, [2.5, 97.5])], p0=round(float((r <= 0).mean()), 4), worst_streak=m, worst_fall=round(float((np.maximum.accumulate(np.r_[0, cum]) - np.r_[0, cum]).max()), 2))


def centre(ms, qs):
    """the market's own distribution: middle prices scaled to 1 -> (centre, width) of a normal through them"""
    if any(q is None for q in qs): return None
    p = np.clip(np.array([(q[0] + q[1]) / 2 for q in qs]), .003, 1); p /= p.sum()
    z = np.array([m["hi"] + .5 for m in ms[:-1]]); c = np.cumsum(p)[:-1]
    lo, hi = float(z[0] - 6), float(z[-1] + 6); best = None
    G = np.arange(lo, hi, .25)[:, None, None]; S = np.exp(np.arange(-.9, 2.3, .08))[None, :, None]
    e = ((Phi((z - G) / S) - c) ** 2).sum(2); i, j = np.unravel_index(e.argmin(), e.shape)
    return float(G[i, 0, 0]), float(S[0, j, 0]), p


def buckets(ms, mu, sd):
    up = Phi((np.array([m["hi"] for m in ms]) + .5 - mu) / sd); up[-1] = 1; return np.diff(np.r_[0, up])
