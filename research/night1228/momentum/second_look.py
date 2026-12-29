"""A second, separately written DAY20 (plain Python, own bar building, no shared code but the csv file) and the 2026 re-walk on 1-minute bars."""
import csv, datetime as dt, os, sys
from collections import deque
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..", ".."); ET = ZoneInfo("America/New_York")


def rule(path, step):
    hours, cur, key = deque(maxlen=20), None, None; atr = None; trs = []; pc = None      # closed hours (high, low, close)
    pos = stop = entry = 0; side_won = False; acct = None; T = []; levels = None; shadow = True; lastday = None
    rows = [(int(r["time"]), float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])) for r in csv.DictReader(open(path))]; rows.sort()
    loc = [dt.datetime.fromtimestamp(r[0], ET) for r in rows]; sess = [(x + dt.timedelta(hours=6)).date() for x in loc]
    last = {d: k for k, d in enumerate(sess)}                                             # the last bar of each trading day (short days end early)
    for k, (t, o, h, l, c) in enumerate(rows):
        x = loc[k]; kk = (sess[k], x.hour)
        if kk != key:                                                                     # an hour has closed: new levels
            if cur:
                H_, L_, C_ = cur; tr = max(H_, pc if pc is not None else C_) - min(L_, pc if pc is not None else C_)
                if pc is None: tr = H_ - L_ if False else max(H_, C_) - min(L_, C_)
                trs.append(tr); pc = C_; hours.append(cur)
                atr = None if len(trs) < 20 else (sum(trs[:20]) / 20 if len(trs) == 20 else (atr * 19 + tr) / 20)
                if len(hours) == 20 and atr: hs = list(hours); levels = (max(a[0] for a in hs), min(a[1] for a in hs), min(a[1] for a in hs[-10:]), max(a[0] for a in hs[-10:]), atr)
            cur = (h, l, c); key = kk
        mins = x.hour * 60 + x.minute; flat = (955 <= mins < 1080) or last[sess[k]] == k
        if acct and flat: T.append((acct[0], t, acct[1], acct[2], o, 1)); acct = None
        if levels:
            up, dn, lx, sx, n = levels; was = pos
            if pos:
                lv = max(stop, lx) if pos > 0 else min(stop, sx)
                if (l <= lv) if pos > 0 else (h >= lv):
                    px = min(lv, o) if pos > 0 else max(lv, o); side_won = (px - entry) * pos > 0
                    if acct: T.append((acct[0], t, acct[1], acct[2], px, 2)); acct = None
                    pos = 0
            if not pos and not was:
                a, b = h >= up + .25, l <= dn - .25
                if a != b:
                    pos = 1 if a else -1; entry = max(up + .25, o) if a else min(dn - .25, o); stop = entry - pos * 2 * n; take = not side_won
                    if take and 570 <= mins < 955 and not flat: acct = (t, pos, entry)
                    lv = max(stop, lx) if pos > 0 else min(stop, sx)
                    if ((l <= lv) if pos > 0 else (h >= lv)) and (lv < entry if pos > 0 else lv > entry):
                        if acct: T.append((acct[0], t, acct[1], acct[2], lv, 2)); acct = None
                        side_won = False; pos = 0
        if cur and kk == key: cur = (max(cur[0], h), min(cur[1], l), c)
    return T


def money(T): return [((b - a) * s - (4 + x) * .25) * 2 - 1.9 for _, _, s, a, b, x in T]
if __name__ == "__main__":
    T = rule(os.path.join(ROOT, "data", "NQ_5m.csv"), 5); p = money(T); yr = [dt.datetime.fromtimestamp(t[0], ET).year for t in T]
    print("second code, 5m:", len(T), "trades 2021-25", round(sum(q for q, y in zip(p, yr) if y < 2026)), "2026", round(sum(q for q, y in zip(p, yr) if y == 2026)))
    mine = list(csv.DictReader(open(os.path.join(HERE, "trades_DAY20.csv")))); print("first code      :", len(mine), "trades 2021-25", round(sum(float(r["usd_mid"]) for r in mine if r["time_in"] < "2026")), "2026", round(sum(float(r["usd_mid"]) for r in mine if r["time_in"] >= "2026")))
    f = lambda t: dt.datetime.fromtimestamp(t, ET).strftime("%Y-%m-%d %H:%M"); A = {(f(t[0]), t[2]): round(q, 1) for t, q in zip(T, p)}; B = {(r["time_in"], 1 if r["side"] == "long" else -1): round(float(r["usd_mid"]), 1) for r in mine}
    print("same trades:", len(A.keys() & B.keys()), "same $:", sum(abs(A[k] - B[k]) < .6 for k in A.keys() & B.keys())); [print("  only in one:", k, A.get(k), B.get(k)) for k in sorted(A.keys() ^ B.keys())[:6]]
    U = rule(os.path.join(ROOT, "data", "NQ_1m.csv"), 1); q = money(U); a = [f(t[0]) for t in U]; print("2026 walked on 1-minute bars:", sum(x >= "2026-01-05" for x in a), "trades $", round(sum(v for v, x in zip(q, a) if x >= "2026-01-05")), "| on 5-minute bars, same dates:", sum(k[0] >= "2026-01-05" for k in A), "trades $", round(sum(v for k, v in A.items() if k[0] >= "2026-01-05")))
