"""s-prop simulator: one MFFU account slot (eval -> funded -> payouts -> dead -> rebuy) on real trade days. Paper research only.

Numba, whole micros, open losses count against the floor. PREREG.md section 3-4. Nothing here reads or changes anything live.
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd
from numba import njit, prange

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PV, COMM = 2.0, 1.90

# tgt mll lock dll maxq evcons mindays price buffer pmin pmax split fcons since maxpay rapid
PCOL = ["tgt", "mll", "lock", "dll", "maxq", "evcons", "mindays", "price", "buffer", "pmin", "pmax", "split", "fcons", "since", "maxpay", "rapid"]
PLANS = {
    "B25": [1500, 1000, 100, 600, 20, 1e9, 1, 63.00, 1100, 250, 1000, 0.8, 0.5, 250, 4, 0],
    "B50": [3000, 2000, 100, 1000, 40, 1e9, 1, 91.80, 2100, 500, 2000, 0.8, 0.5, 500, 4, 0],
    "R25": [1500, 1000, 100, 500, 20, 0.3, 4, 97.20, 1100, 500, 1e9, 0.9, 1.0, 250, 1e9, 1],
    "R50": [3000, 2000, 100, 1000, 30, 0.3, 4, 165.00, 2100, 500, 1e9, 0.9, 1.0, 500, 1e9, 1],
}
NAMES = {"B25": "Builder 25K", "B50": "Builder 50K", "R25": "Rapid EOD 25K", "R50": "Rapid EOD 50K"}

# policy: size kind 0 = share of the room, 1 = fixed $, 2 = min(fixed $, share of room); values in $ / share
QCOL = ["ek", "ef", "eusd", "fk", "ff", "fusd", "quit_room", "quit_days", "ask1", "ask2", "amt_mode", "cushion", "start_funded", "turn_n",
        "turn_i", "start_day", "gap", "one_ticket", "rebuy_price", "loose", "b0", "pk0", "best0", "bot", "fpct", "fmin", "fmax", "fwin", "maxr"]


def policy(plan, **kw):
    P = dict(zip(PCOL, PLANS[plan]))
    m = P["mll"]
    d = {"ek": 0, "ef": 0.2, "eusd": 1e9, "fk": 0, "ff": 0.2 if m == 1000 else 0.3, "fusd": 1e9, "quit_room": 0.05 * m, "quit_days": 1e9,
         "ask1": P["buffer"] + P["pmin"], "ask2": P["buffer"] + min(P["pmax"], 1e8), "amt_mode": 0, "cushion": 0, "start_funded": 0,
         "turn_n": 1, "turn_i": 0, "start_day": 0, "gap": 2, "one_ticket": 0, "rebuy_price": P["price"], "loose": 0, "b0": 0, "pk0": 0, "best0": 0,
         "bot": 0, "fpct": 0.2 if m == 1000 else 0.6, "fmin": 0.05 * m, "fmax": 0.75 * m, "fwin": float(m), "maxr": 0}
    if P["rapid"]:
        d.update(ek=2, ef=0.3, eusd=0.1875 * m, fk=2, ff=0.3, fusd=0.25 * m, cushion=0.5 * m)
    if kw.pop("live", False):                    # the bot's own size functions (parity.py), stuck under $200 of room in a Builder eval
        d.update({"bot": 3, "quit_room": 100 if m == 1000 else 200, "eusd": (0.1875 if m == 1000 else 0.25) * m} if P["rapid"] else {"bot": 2 if m == 1000 else 1, "quit_room": 200})
    d.update(kw)
    return np.array([float(d[c]) for c in QCOL])


# ------------------------------------------------------------------ trades
def load(bot="atlas"):
    t = pd.read_csv(os.path.join(ROOT, "research/foundry/s-size/inputs/trades.csv.gz"))
    t = t[t.bot == bot]
    if bot == "atlas":
        t = t[~((t.day >= "2026-10-14") & (t.day <= "2026-10-25"))]
    sess = json.load(open(os.path.join(ROOT, "research/foundry/s-size/inputs/build.json"), encoding="utf-8"))["sessions"]
    sess = sorted(set(sess) | set(t.day))
    t = t.sort_values(["day", "entry_t"]).copy()
    t["su"] = t.risk_pts * PV + COMM
    R = json.load(open(os.path.join(ROOT, f"research/anatomy/trades_{bot}.json")))
    ie, im = R["cols"].index("entry_t"), R["cols"].index("mae_pts")
    m = {int(r[ie]): float(r[im]) for r in R["rows"] if r[im] is not None}
    mp = np.array([m.get(int(e), np.nan) for e in t.entry_t])
    mu = np.where(np.isnan(mp), np.minimum(t.usd, -0.5 * t.su), -mp * PV - COMM)
    if "s_rr" in R["cols"]:                                      # the target ATLAS had at the entry (points), for the bot's own sizing
        ir = R["cols"].index("s_rr")
        rr = {int(r[ie]): float(r[ir]) for r in R["rows"] if r[ir] is not None}
        t["tgt_pts"] = t.risk_pts * np.array([rr.get(int(e), np.nan) for e in t.entry_t])
    t["mu"] = np.minimum(mu, np.minimum(t.usd, 0.0))
    t["wk"] = 1.0
    if bot == "lit":                                             # the weekly stop: 2 stop-outs earlier in the calendar week -> half size (funded only)
        w = pd.to_datetime(t.day).dt.strftime("%G-%V").to_numpy()
        e, x, st = t.entry_t.to_numpy(), t.exit_t.to_numpy(), (t.exit == "STOP").to_numpy()
        t["wk"] = [0.5 if (st & (w == w[i]) & (x <= e[i])).sum() >= 2 else 1.0 for i in range(len(t))]
    return t, sess


def load_both(atlas_eval=0.5, atlas_fund=0.5):
    """LIT + ATLAS on one account, in entry order; ATLAS's size times these (live: half in the Builder evals)."""
    a, s1 = load("atlas")
    b, s2 = load("lit")
    t = pd.concat([a, b]).sort_values(["day", "entry_t"]).copy()
    t["m_eval"] = np.where(t.bot == "atlas", atlas_eval, 1.0)
    t["m_fund"] = np.where(t.bot == "atlas", atlas_fund, 1.0)
    return t, sorted(set(s1) | set(s2))


def pack(t, sess, a, z, shift=0.0, slip=0.0):
    """-> arrays: ptr[day], su, usd, mu for sessions a..z. shift = share of the stop taken off every trade; slip = $ a micro."""
    ss = [d for d in sess if a <= d <= z]
    pos = {d: i for i, d in enumerate(ss)}
    x = t[(t.day >= a) & (t.day <= z)]
    di = x.day.map(pos).to_numpy()
    ptr = np.searchsorted(di, np.arange(len(ss) + 1))
    su = x.su.to_numpy(float)
    off = shift * su + slip
    cols = [su, x.usd.to_numpy(float) - off, x.mu.to_numpy(float) - off]
    if "m_eval" in x:
        cols += [x.m_eval.to_numpy(float), x.m_fund.to_numpy(float)]
    else:
        cols += [np.ones(len(x)), np.ones(len(x))]
    cols += [x.risk_pts.to_numpy(float), x.tgt_pts.to_numpy(float) if "tgt_pts" in x else np.full(len(x), np.nan), (x.bot == "lit").to_numpy(float), x.wk.to_numpy(float)]
    return ptr.astype(np.int64), np.column_stack(cols)


def pools(t, sess):
    """Days table = 2021-25 days then 2026 days (two halves); each level = (table, weights of the three spans)."""
    old, h1, h2 = ("2021-10-18", "2025-12-31"), ("2026-01-01", "2026-06-30"), ("2026-07-01", "2026-12-22")
    x = t[t.day <= old[1]]
    z_shift = float((x.usd / x.su).mean())
    n = [len([d for d in sess if a <= d <= z]) for a, z in (old, h1, h2)]
    base = pack(t, sess, old[0], h2[1])
    zero = pack(t, sess, old[0], h2[1], shift=z_shift)
    m25 = 0.75 * z_shift * _tpd(t, n, 0) + 0.25 * _er(t[t.day > old[1]]) * _tpd(t, n, 1)
    r_shift = m25 / (0.75 * _tpd(t, n, 0) + 0.25 * _tpd(t, n, 1))
    rnd = pack(t, sess, old[0], h2[1], shift=r_shift)
    stress = pack(t, sess, old[0], h2[1], slip=5.0)
    L = {"Z": (zero, 0.0, None), "O": (base, 0.0, None), "H1": (base, 1.0, "h1"), "H2": (base, 1.0, "h2"), "M10": (base, 0.10, None),
         "M25": (base, 0.25, None), "M50": (base, 0.50, None), "S": (stress, 0.25, None), "R": (rnd, 0.25, None)}
    return L, n


def _er(x):
    return float((x.usd / x.su).mean())


def _tpd(t, n, k):
    old = (t.day <= "2025-12-31").sum()
    return old / n[0] if k == 0 else (len(t) - old) / (n[1] + n[2])


def paths(level, n, N=50000, D=252, block=5, seed=26):
    """Day index paths. Blocks stay inside their span. Same random numbers for every level (common paths)."""
    _, w26, half = level
    rng = np.random.default_rng(seed)
    nb = (D + block - 1) // block
    u, v = rng.random((N, nb)), rng.random((N, nb))
    a, ln = np.zeros((N, nb)), np.full((N, nb), n[0], float)
    is26 = u < w26
    lo, le = (n[0], n[1] + n[2]) if half is None else ((n[0], n[1]) if half == "h1" else (n[0] + n[1], n[2]))
    a[is26], ln[is26] = lo, le
    s = (a + np.floor(v * (ln - block + 1))).astype(np.int64)
    return (s[:, :, None] + np.arange(block)).reshape(N, -1)[:, :D].astype(np.int32)


# ------------------------------------------------------------------ the account
@njit(cache=True)
def _size(k, f, usd, room):
    if k == 0:
        return f * room
    if k == 1:
        return usd
    return min(usd, f * room)


@njit(cache=True)
def bot_eval(risk, tgt, room, cum, profit, target, dll, maxq, lit=False):
    """the bot's own ATLAS size in a Builder eval (engine/combo50k.atlas_qty at half size): one-winner size, 40% of the room, the soft
    day stop, then half, never under 1 micro; the owner's last bullet = 1 micro while its stop-out fits 80% of the room."""
    if room < 200 or target - profit - cum <= 0:
        return 0.0
    l1 = (risk + 0.25) * 2 + 1.9
    if tgt == tgt and tgt * 2 - 1.9 > 0:
        q = np.ceil((target - profit - cum) / (tgt * 2 - 1.9) - 1e-9)
    else:
        r = 800.0 * (target / 3000.0)
        q = np.floor((r if risk <= 25 else r * 25 / risk) / (risk * 2))
    q = max(1.0, q)
    c1, c2 = np.floor(0.4 * room / l1 + 1e-9), np.floor(max(0.0, dll + cum) / (l1 + 0.5) + 1e-9)
    if c2 < 1:
        return 0.0
    if c1 < 1:
        return 1.0 if l1 <= 0.8 * room and not lit else 0.0
    q = min(q, c1, c2, maxq)
    return q if lit else max(1.0, np.floor(0.5 * q + 1e-9))        # LIT trades the full size


@njit(cache=True)
def bot_funded(risk, tgt, room, cum, streak, pct, mn, mx, win, dll, maxq, shrink, wk=1.0):
    """the bot's own ATLAS size on a funded Builder (engine/sizing.funded_qty): a share of the room, cut again by 20 / stop for stops over
    20 points, at least 1 micro, a winner at most one payout request, 1 micro after 2 losses in a row (shrink)."""
    usd = min(max(pct * max(0.0, room), mn), mx)
    q = max(1.0, np.floor((usd if risk <= 20 else usd * 20 / risk) / (risk * 2) + 1e-9))
    if wk < 1:                                       # LIT's weekly stop: half size after 2 stop-outs in the calendar week
        q = max(1.0, np.floor(q * wk + 1e-9))
    l1 = (risk + 0.5) * 2 + 1.9
    if tgt == tgt and tgt * 2 - 1.9 > 0:
        c = np.floor(win / (tgt * 2 - 1.9))
        if c < 1:
            return 0.0
        q = min(q, c)
    for lim in (room, dll + cum):
        c = np.ceil(lim / l1 - 1e-9) - 1
        if c < 1:
            return 0.0
        q = min(q, c)
    if shrink and streak >= 2:
        q = min(q, 1.0)
    return min(q, maxq)


@njit(cache=True)
def _run(idx, ptr, T, P, Q, out, tab_e, tab_f, tab_p, G, acts, use_tab, eq):
    """out: 0 net, 1 paid, 2 fees, 3 evals bought, 4 session of first payout, 5 first eval (1 pass, 2 dead, 0 open), 6 session of it,
    7 worst cash, 8 payouts, 9 funded lost, 10 first funded ended without a payout (1) / with (2), 11 traded sessions"""
    tgt, mll, lock, dll, maxq, evcons, mindays, price, buf, pmin, pmax, split, fcons, since, maxpay, rapid = P
    (ek, ef, eusd, fk, ff, fusd, quit_room, quit_days, ask1, ask2, amt_mode, cushion, sf, tn, ti, sday, gap, ticket, reprice, loose, b0, pk0, best0, bot, fpct, fmin, fmax, fwin, maxr) = Q
    stage = 2 if sf else 1                       # 0 = waiting for a new eval, 1 eval, 2 funded, 3 waiting for the funded start, 9 done
    b, pk, best, cs = b0, pk0, best0, 0.0         # a slot can start from an account's state today
    days = age = 0 if b0 == 0 else 5
    npay = 0
    last_pay = -9
    first_trade = -1 if b0 == 0 else 1
    wait = streak = 0
    cash = 0.0 if sf else -price
    out[2] = 0.0 if sf else price
    out[3] = 0.0 if sf else 1.0
    worst = cash
    cnt = 0
    fresh = True
    for k in range(len(idx)):
        d = idx[k]
        a, z = ptr[d], ptr[d + 1]
        if k < sday or stage == 9:
            cnt += z - a
            if eq.shape[0] > 0:
                eq[k] = cash
            continue
        if stage == 0:                           # dead yesterday: a new eval today
            stage, b, pk, best, cs, days, age, npay, last_pay, first_trade = 1, 0.0, 0.0, 0.0, 0.0, 0, 0, 0, -9, -1
            cash -= reprice
            out[2] += reprice
            out[3] += 1
            worst = min(worst, cash)
        elif stage == 3:
            wait -= 1
            if wait <= 0:
                stage, b, pk, best, cs, days, age, npay, last_pay, first_trade = 2, 0.0, 0.0, 0.0, 0.0, 0, 0, 0, -9, -1
            else:
                cnt += z - a
                if eq.shape[0] > 0:
                    eq[k] = cash
                continue
        floor = min(pk - mll, lock)
        if npay > 0:
            floor = lock
        dp = 0.0
        traded = dead = passed = False
        r_tab = -1.0
        if use_tab:
            r_tab = _look(stage, b, pk, best, cs, npay, tab_e, tab_f, tab_p, G, acts, mll, lock, buf, rapid)
        for j in range(a, z):
            mine = tn <= 1 or cnt % int(tn) == int(ti)
            cnt += 1
            if not mine or dead or passed or dp <= -dll:
                continue
            room = b + dp - floor
            su = T[j, 0]
            if use_tab:
                risk = r_tab
            elif stage == 1:
                risk = _size(ek, ef, eusd, room)
            else:
                risk = _size(fk, ff, fusd, room)
            if T.shape[1] > 3:
                risk *= T[j, 3 if stage == 1 else 4]
            q = min(maxq, np.floor(risk / su), np.floor((dll + dp) / su), np.floor((room - 1) / su))
            if bot == 3:                         # engine/rapid.stack_qty: the stop is priced 10 ticks worse; too big = skipped
                l1 = (T[j, 5] + 2.5) * 2 + 1.9
                q = min(maxq, np.floor(min(eusd if stage == 1 else fusd, 0.3 * room, dll + dp) / l1 + 1e-9))
                if stage == 1 and T[j, 6] == T[j, 6]:                    # a winner keeps the day under 30% x target x 0.95
                    q = min(q, np.floor((0.285 * tgt - max(0.0, dp)) / (T[j, 6] * 2 - 1.9)))
            elif bot and stage == 1:
                q = bot_eval(T[j, 5], T[j, 6], room, dp, b, tgt, dll, maxq, T[j, 7] > 0)
            elif bot:
                q = bot_funded(T[j, 5], T[j, 6], room, dp, streak, fpct, fmin, fmax, fwin, dll, maxq, bot > 1, T[j, 8] if T.shape[1] > 8 else 1.0)
            if maxr > 0 and q <= 1 and room >= su + 1:  # flat $ with one micro allowed up to this share of the room
                q = max(q, 1.0 if su <= maxr * room else 0.0)
            if maxr < 0 and (T[j, 5] + 0.25) * 2 + 1.9 > -maxr * room:   # the open 12-24 card: skip when one micro is over this share of the room
                q = 0.0
            if loose:                            # foundry s-funded's sizing, for the reproduction check only
                q = min(maxq, max(1.0, np.floor(risk / su)))
            if q < 1:
                continue
            traded = True
            streak = 0 if T[j, 1] > 0 else streak + 1
            if b + dp + q * T[j, 2] <= floor:
                dead = True
                dp += q * T[j, 2]
                continue
            dp += q * T[j, 1]
            if b + dp <= floor:
                dead = True
                continue
            if stage == 1 and not loose and b + dp >= tgt and days + 1 >= mindays and max(best, dp) <= evcons * (b + dp) + 1e-9:
                passed = True
        b += dp
        age += 1
        if traded:
            days += 1
            best = max(best, dp)
            out[11] += 1
            if first_trade < 0:
                first_trade = age
        if loose and stage == 1 and not dead and b >= tgt and days >= mindays and best <= evcons * b + 1e-9:   # checked at the close there
            passed = True
        if dead:
            if stage == 1:
                if out[5] == 0:
                    out[5], out[6] = 2, k + 1
            else:
                out[9] += 1
                if out[10] == 0:
                    out[10] = 2 if npay > 0 else 1
            stage = 9 if ticket else 0
        elif passed:
            if out[5] == 0:
                out[5], out[6] = 1, k + 1
            stage, wait = 3, int(gap)
        else:
            pk = max(pk, b)
            floor = lock if npay > 0 else min(pk - mll, lock)
            if stage == 1:
                q_it = b - floor < quit_room or age >= quit_days
                if use_tab:
                    q_it = _look(1, b, pk, best, cs, npay, tab_e, tab_f, tab_p, G, acts, mll, lock, buf, rapid) < -0.5
                if q_it:
                    if out[5] == 0:
                        out[5], out[6] = 2, k + 1
                    stage = 9 if ticket else 0
            elif first_trade > 0 and age - first_trade >= 2 and k - last_pay >= 2:
                amt = 0.0
                c = b - cs
                if rapid:
                    free = b - buf - cushion
                    if use_tab:
                        free = _ask(b, pk, best, cs, npay, tab_p, G, mll, lock, buf, rapid) * (b - buf)
                    if free >= pmin and b - buf >= pmin and (npay == 0 or c >= since):
                        amt = free
                elif days >= 2 and c > 0 and best <= fcons * c + 1e-9 and (npay == 0 or c >= since):
                    free = min(pmax, b - buf)
                    thr = ask1 if npay == 0 else ask2
                    if use_tab:
                        thr = 0.0 if _ask(b, pk, best, cs, npay, tab_p, G, mll, lock, buf, rapid) > 0 else 1e12
                    if free >= pmin and b >= thr:
                        amt = free
                if amt > 0:
                    b -= amt
                    cs = b
                    best = 0.0
                    days = 0
                    npay += 1
                    last_pay = k
                    cash += amt * split
                    out[1] += amt * split
                    out[8] += 1
                    if out[4] == 0:
                        out[4] = k + 1
                    if npay >= maxpay:
                        if out[10] == 0:
                            out[10] = 2
                        stage = 9 if ticket else 0
            over = b - (lock if npay > 0 else min(pk - mll, lock)) < 100.0                  # cannot trade any more
            if use_tab and stage == 2 and not over:
                over = _look(2, b, pk, best, cs, npay, tab_e, tab_f, tab_p, G, acts, mll, lock, buf, rapid) < -0.5
            if stage == 2 and not loose and over:
                out[9] += 1
                if out[10] == 0:
                    out[10] = 2 if npay > 0 else 1
                stage = 9 if ticket else 0
        if eq.shape[0] > 0:
            eq[k] = cash
    out[0] = cash
    out[7] = worst


# policy tables: tab_e[b, h, B], tab_f[b, h, B] (before the first payout), tab_p[pay k, b, cs, B] ; see dp.py
@njit(cache=True)
def _cl(x, n):
    i = int(np.round(x))
    return 0 if i < 0 else (n - 1 if i > n - 1 else i)


@njit(cache=True)
def _look(stage, b, pk, best, cs, npay, te, tf, tp, G, acts, mll, lock, buf, rapid):
    ib, gB = (b + mll) / G, 2 * G
    ih = min(pk, mll + lock) / G
    if stage == 1:
        a = te[_cl(ib, te.shape[0]), _cl(ih, te.shape[1]), _cl(np.ceil(best / gB - 1e-9), te.shape[2])]
    elif npay == 0:
        a = tf[_cl(ib, tf.shape[0]), _cl(ih, tf.shape[1]), _cl(np.ceil(best / gB - 1e-9), tf.shape[2]), 0]
    else:
        kk = 0 if rapid else min(npay, tp.shape[0]) - 1
        a = tp[kk, _cl(b / G, tp.shape[1]), _cl(np.ceil((cs - buf) / (4 * G) - 1e-9), tp.shape[2]), _cl(np.ceil(best / gB - 1e-9), tp.shape[3]), 0]
    return -1.0 if a < 0 else acts[a]


@njit(cache=True)
def _ask(b, pk, best, cs, npay, tp, G, mll, lock, buf, rapid):
    """share of the free money to ask for now (0 = wait). tab_p's [.., 1] slot, row k-1 = after k payouts, row 0 slot 2 = before the first."""
    gB = 2 * G
    kk = 0 if rapid else max(0, min(npay, tp.shape[0]) - 1)
    c0 = buf if npay == 0 else cs
    a = tp[kk, _cl(b / G, tp.shape[1]), _cl(np.ceil((c0 - buf) / (4 * G) - 1e-9), tp.shape[2]), _cl(np.ceil(best / gB - 1e-9), tp.shape[3]), 1 if npay else 2]
    return a / 100.0


@njit(parallel=True, cache=True)
def run(I, ptr, T, P, Q, te, tf, tp, G, acts, use_tab):
    N = I.shape[0]
    out = np.zeros((N, 12))
    none = np.zeros(0)
    for i in prange(N):
        _run(I[i], ptr, T, P, Q, out[i], te, tf, tp, G, acts, use_tab, none)
    return out


@njit(parallel=True, cache=True)
def run_eq(I, ptr, T, P, Q, te, tf, tp, G, acts, use_tab):
    N = I.shape[0]
    out = np.zeros((N, 12))
    eq = np.zeros((N, I.shape[1]))
    for i in prange(N):
        _run(I[i], ptr, T, P, Q, out[i], te, tf, tp, G, acts, use_tab, eq[i])
    return out, eq


E3 = np.zeros((1, 1, 1), np.int64)
E4 = np.zeros((1, 1, 1, 1), np.int64)
E5 = np.zeros((1, 1, 1, 1, 1), np.int64)


def go(plan, lvl, I, Q=None, tab=None, eq=False, P=None):
    (ptr, T), _, _ = lvl
    P = np.array(PLANS[plan], float) if P is None else P
    Q = policy(plan, live=tab is None) if Q is None else Q        # a solved table brings its own sizes: never the bot's on top
    f = run_eq if eq else run
    if tab is None:
        return f(I, ptr, T, P, Q, E3, E4, E5, 25.0, np.zeros(1), False)
    return f(I, ptr, T, P, Q, tab["e"], tab["f"], tab["p"], tab["G"], tab["acts"], True)


def summ(o, D=252, sf=False):
    n = len(o)
    m = D / 21.0
    ps = o[:, 5] == 1
    fp = o[:, 4] > 0
    return {"usd_month": round(float(o[:, 0].mean() / m), 1), "se": round(float(o[:, 0].std() / m / n ** .5), 2),
            "med_month": round(float(np.median(o[:, 0]) / m), 1),
            "back_per_fee": round(float(o[:, 1].sum() / max(1e-9, o[:, 2].sum())), 2), "fees_year": round(float(o[:, 2].mean())),
            "evals_year": round(float(o[:, 3].mean()), 1), "pass_pct": round(100 * float(ps.mean()), 1),
            "days_pass": int(np.median(o[ps, 6])) if ps.any() else None, "eval_dead_pct": round(100 * float((o[:, 5] == 2).mean()), 1),
            "first_pay_pct": round(100 * float(fp.mean()), 1), "days_first_pay": int(np.median(o[fp, 4])) if fp.any() else None,
            "losing_pct": round(100 * float((o[:, 0] < 0).mean()), 1), "hole_p90": round(float(-np.quantile(o[:, 7], 0.10))),
            "payouts_year": round(float(o[:, 8].mean()), 2), "funded_lost_year": round(float(o[:, 9].mean()), 2)}
