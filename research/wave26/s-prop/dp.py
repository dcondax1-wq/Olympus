"""s-prop solver: the best move from every account state (size, wait, ask, give up), most $ per session for one slot. Research only.

Average-reward dynamic program. State of a day: balance b, floor (from the best close h), best day B of the cycle, payouts taken k,
balance after the last payout cs. Day outcomes for each size come from the real trade days (whole micros, day stop, open losses).
Tables plug into sim.py, which is exact; the grid here is only used to CHOOSE a move, never to report a number.
"""
from __future__ import annotations

import numpy as np
from numba import njit, prange

import sim as S

BETA = 0.9995          # a dollar next session is worth this today (12% a year): keeps never-ending accounts finite
FR = np.array([0.05, 0.075, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50])      # sizes as a share of the max loss


@njit(cache=True)
def day_out(ptr, T, w, risk, maxq, dll):
    """every day at this size -> (worst point of the day, day result, weight); path inside the day kept."""
    n = len(ptr) - 1
    lo, dp = np.zeros(n), np.zeros(n)
    for d in range(n):
        x = m = 0.0
        for j in range(ptr[d], ptr[d + 1]):
            if x <= -dll:
                break
            q = min(maxq, np.floor(risk / T[j, 0]), np.floor((dll + x) / T[j, 0]))
            if q < 1:
                continue
            m = min(m, x + q * T[j, 2], x + q * T[j, 1])
            x += q * T[j, 1]
        lo[d], dp[d] = m, x
    return lo, dp


def outcomes(lvl, n, P, acts, G):
    """per move: rows (worst in grid steps, result in grid steps (float), probability), days with the same row merged."""
    (ptr, T), w26, half = lvl
    N = len(ptr) - 1
    w = np.zeros(N)
    if half == "h1":
        w[n[0]:n[0] + n[1]] = 1 / n[1]
    elif half == "h2":
        w[n[0] + n[1]:] = 1 / n[2]
    else:
        w[:n[0]] = (1 - w26) / n[0]
        w[n[0]:] = w26 / (N - n[0])
    rows, start = [], [0]
    for r in acts:
        lo, dp = day_out(ptr, T, w, r, P[4], P[3])
        f = dp / G
        a = np.floor(f)
        up = f - a
        key = {}
        for l, i, u, p in zip(np.floor(lo / G * 2) / 2, a, up, w):
            if p <= 0:
                continue
            for ii, pp in ((i, p * (1 - u)), (i + 1, p * u)):       # split between the two nearest grid steps: the mean stays exact
                if pp > 0:
                    key[(l, ii)] = key.get((l, ii), 0.0) + pp
        rows += [(l, i, p) for (l, i), p in sorted(key.items())]
        start.append(len(rows))
    return np.array(rows, float), np.array(start, np.int64)


@njit(cache=True)
def askv(Vp, k, j, G, buf, pmin, pmax, split, rapid, maxpay, Vnew):
    """best request at balance j (grid) with k payouts taken before: (value, share of the free money in %)."""
    free = (j * G - buf)
    if rapid:
        best, sh = -1e18, 0
        for s in (25, 50, 75, 100):
            amt = free * s / 100.0
            if amt < pmin:
                continue
            nb = int(np.round((j * G - amt) / G))
            ic = min(Vp.shape[2] - 1, int(np.ceil((nb * G - buf) / (4 * G) - 1e-9)))
            v = amt * split + Vp[0, min(nb, Vp.shape[1] - 1), ic, 0]
            if v > best:
                best, sh = v, s
        return best, sh
    amt = min(pmax, free)
    if k + 1 >= maxpay:
        return amt * split + Vnew, 100
    nb = int(np.round((j * G - amt) / G))
    ic = min(Vp.shape[2] - 1, int(np.ceil((nb * G - buf) / (4 * G) - 1e-9)))
    return amt * split + Vp[k, min(nb, Vp.shape[1] - 1), ic, 0], 100


@njit(cache=True)
def _block(C, TO, RP, st, K, ask, g, pol, wait, cap):
    """policy iteration on one block of K states (the best close and best day only ever go up, so blocks are solved top down).
    C[i, r] = known value of outcome r from state i (used when TO < 0), TO[i, r] = state inside the block, ask[j] = value of asking for a
    payout on landing in state j (-1e18 = not allowed). Returns the values; pol = size index or -1 (give up, worth 0).
    cap[i] = how many moves are allowed in state i (a stop-out may never reach the floor: the bot's own floor guard)."""
    nA = len(st) - 1
    V = np.zeros(K)
    pol[:] = -1
    wait[:] = 1
    for it in range(60):
        ch = False
        for j in range(K):
            w = 1 if V[j] >= ask[j] else 0
            if w != wait[j]:
                wait[j], ch = w, True
        for i in range(K):
            cur = V[i] if it else 0.0
            for a in range(cap[i]):
                v = -g
                for r in range(st[a], st[a + 1]):
                    j = TO[i, r]
                    v += RP[r] * (C[i, r] if j < 0 else (V[j] if wait[j] else ask[j]))
                if v > cur + 1e-7:
                    cur, pol[i], ch = v, a, True
            if cur <= 0.0 and pol[i] >= 0 and V[i] < -1e-7:
                pol[i], ch = -1, True
        if not ch and it:
            break
        M, y = np.eye(K), np.zeros(K)
        for i in range(K):
            a = pol[i]
            if a < 0:
                continue
            y[i] = -g
            for r in range(st[a], st[a + 1]):
                j = TO[i, r]
                if j < 0:
                    y[i] += RP[r] * C[i, r]
                elif wait[j]:
                    M[i, j] -= RP[r]
                else:
                    y[i] += RP[r] * ask[j]
        V = np.linalg.solve(M, y)
    return V


@njit(cache=True)
def _jb(iB, nB, x):
    return max(iB, min(nB - 1, int(np.ceil(x / 2))))


@njit(cache=True)
def solve_open(V, T, R, st, P, G, g, AC, funded, Vfund, Ask):
    """eval (funded = 0) or funded before the first payout (funded = 1): blocks (best close h, best day B), balance inside."""
    tgt, mll, lock, evcons, buf, pmin, fcons, rapid = P[0], P[1], P[2], P[5], P[8], P[9], P[12], P[15]
    zb, il = int(mll / G), int(lock / G)
    nb, nh, nB = V.shape
    nR = len(R)
    RP = R[:, 2] * BETA
    for ih in range(nh - 1, -1, -1):
        fl = min(ih - zb, il) + zb
        b1 = nb if ih == nh - 1 else zb + ih + 1                          # below the lock the balance cannot be above the best close
        K = b1 - fl - 1
        for iB in range(nB - 1, -1, -1):
            C, TO, ask, cap = np.zeros((K, nR)), np.full((K, nR), -1), np.full(K, -1e18), np.array([np.sum(AC <= (i + 1) * G - 1) for i in range(K)])
            for i in range(K):
                ib = fl + 1 + i
                if funded and (ib - zb) * G - buf >= pmin and (rapid or iB * 2 <= fcons * (ib - zb) + 1e-9):
                    ask[i] = Ask[ib - zb]
                for r in range(nR):
                    j = ib + int(R[r, 1])
                    if R[r, 0] <= fl - ib or j <= fl:
                        continue
                    jB = iB if nB == 1 else _jb(iB, nB, R[r, 1])
                    if not funded and (j - zb) * G >= tgt and (nB == 1 or (jB < nB - 1 and jB * 2 <= evcons * (j - zb) + 1e-9)):
                        C[i, r] = Vfund
                        continue
                    j = min(j, nb - 1)
                    jh = max(ih, min(nh - 1, j - zb))
                    if jh == ih and jB == iB:
                        TO[i, r] = j - fl - 1
                        continue
                    x = V[j, jh, jB]
                    if funded and (j - zb) * G - buf >= pmin and (rapid or jB * 2 <= fcons * (j - zb) + 1e-9):
                        x = max(x, Ask[j - zb])
                    C[i, r] = x
            pol, wait = np.zeros(K, np.int64), np.ones(K, np.int64)
            v = _block(C, TO, RP, st, K, ask, g, pol, wait, cap)
            V[:, ih, iB] = 0.0
            T[:, ih, iB] = -1
            V[fl + 1:b1, ih, iB] = v
            T[fl + 1:b1, ih, iB] = pol


@njit(parallel=True, cache=True)
def solve_paid(V, T, R, st, P, G, g, AC, Ask):
    """Builder after a payout: V[b, cs, B], floor fixed; blocks B top down, one per cycle start."""
    lock, buf, pmin, fcons, since = P[2], P[8], P[9], P[12], P[13]
    nb, nc, nB = V.shape
    ibuf, il, nR = int(buf / G), int(lock / G), len(R)
    RP = R[:, 2] * BETA
    K = nb - il - 1
    for ic in prange(nc):
        for iB in range(nB - 1, -1, -1):
            C, TO, ask, cap = np.zeros((K, nR)), np.full((K, nR), -1), np.full(K, -1e18), np.array([np.sum(AC <= (i + 1) * G - 1) for i in range(K)])
            for i in range(K):
                ib = il + 1 + i
                c = ib - (ibuf + 4 * ic)
                if ib * G - buf >= pmin and c * G >= since and iB * 2 <= fcons * c + 1e-9:
                    ask[i] = Ask[ib]
                for r in range(nR):
                    j = ib + int(R[r, 1])
                    if R[r, 0] <= il - ib or j <= il:
                        continue
                    jB, j = _jb(iB, nB, R[r, 1]), min(j, nb - 1)
                    if jB == iB:
                        TO[i, r] = j - il - 1
                        continue
                    x, cj = V[j, ic, jB], j - (ibuf + 4 * ic)
                    if j * G - buf >= pmin and cj * G >= since and jB * 2 <= fcons * cj + 1e-9:
                        x = max(x, Ask[j])
                    C[i, r] = x
            pol, wait = np.zeros(K, np.int64), np.ones(K, np.int64)
            V[:, ic, iB] = 0.0
            T[:, ic, iB] = -1
            V[il + 1:, ic, iB] = _block(C, TO, RP, st, K, ask, g, pol, wait, cap)
            T[il + 1:, ic, iB] = pol


@njit(parallel=True, cache=True)
def solve_paid_rapid(V, T, R, st, P, G, g, AC, rounds, tol):
    """Rapid after a payout: no payout limit, so asking leads back into the same table; repeated until the values stand still."""
    lock, buf, pmin, pmax, split, since, maxpay = P[2], P[8], P[9], P[10], P[11], P[13], P[14]
    nb, nc, _ = V.shape
    ibuf, il, nR = int(buf / G), int(lock / G), len(R)
    RP = R[:, 2] * BETA
    K = nb - il - 1
    W = np.zeros((1, nb, nc, 1))
    for q in range(rounds):
        W[0] = V
        A = np.full(nb, -1e18)
        for j in range(nb):
            if j * G - buf >= pmin:
                A[j] = askv(W, 1, j, G, buf, pmin, pmax, split, 1.0, maxpay, 0.0)[0]
        N = np.zeros((nb, nc))
        for ic in prange(nc):
            C, TO, ask, cap = np.zeros((K, nR)), np.full((K, nR), -1), np.full(K, -1e18), np.array([np.sum(AC <= (i + 1) * G - 1) for i in range(K)])
            for i in range(K):
                ib = il + 1 + i
                if ib * G - buf >= pmin and (ib - (ibuf + 4 * ic)) * G >= since:
                    ask[i] = A[ib]
                for r in range(nR):
                    j = ib + int(R[r, 1])
                    if R[r, 0] <= il - ib or j <= il:
                        continue
                    TO[i, r] = min(j, nb - 1) - il - 1
            pol, wait = np.zeros(K, np.int64), np.ones(K, np.int64)
            N[il + 1:, ic] = _block(C, TO, RP, st, K, ask, g, pol, wait, cap)
            T[:, ic, 0] = -1
            T[il + 1:, ic, 0] = pol
        d = np.abs(N - V[:, :, 0]).max()
        V[:, :, 0] = N
        if d < tol:
            break
    return q + 1


def solve(plan, lvl, n, gap=2, tol=0.05, verbose=False, price=None, g0=0.0, warm=None, fixed_g=None, NG=20):
    """-> tables for sim.py. The $ per session g is the root of: value of a fresh eval at g = its price (a slot that never stops)."""
    P = np.array(S.PLANS[plan], float)
    if price is not None:
        P[7] = price
    mll, lock, buf, pmin, pmax, split, maxpay, rapid = P[1], P[2], P[8], P[9], P[10], P[11], P[14], P[15]
    G = mll / float(NG)
    acts = FR * mll
    R, st = outcomes(lvl, n, P, acts, G)
    zb, nh = int(mll / G), int((mll + lock) / G) + 1
    nbe = zb + int(P[0] / (0.3 if rapid else 1) / G) + 1
    nBe = 1 if not rapid else int(np.ceil(P[0] / G / 2)) + 2          # last step = a best day too big to ever pass
    nBf = 1 if rapid else 27
    nbf, nbp, nc, nk = zb + int(4.6 * mll / G), int((buf + (4.0 if rapid else 3.2) * mll) / G), int(np.ceil((4.0 if rapid else 3.2) * NG / 4)) + 1, 1 if rapid else 3
    if warm is not None:
        Ve, Vf, Vp = warm["Ve"].copy(), warm["Vf"].copy(), warm["Vp"].copy()
    else:
        Ve, Vf, Vp = np.zeros((nbe, nh, nBe)), np.zeros((nbf, nh, nBf)), np.zeros((nk, nbp, nc, nBf))
    te, tf, tp = np.zeros(Ve.shape, np.int64), np.zeros(Vf.shape + (1,), np.int64), np.zeros(Vp.shape + (3,), np.int64)

    def ask(k):                                                          # value of asking with k payouts taken, per balance step
        return np.array([askv(Vp, k, j, G, buf, pmin, pmax, split, rapid, maxpay, 0.0) if j * G - buf >= pmin else (-1e18, 0) for j in range(nbp)])

    def value(g):
        if rapid:
            solve_paid_rapid(Vp[0], tp[0, :, :, :, 0], R, st, P, G, g, acts, 400, 0.5)
        else:
            for k in range(nk - 1, -1, -1):
                solve_paid(Vp[k], tp[k, :, :, :, 0], R, st, P, G, g, acts, ask(k + 1)[:, 0].copy())
        a0 = ask(0)[:, 0].copy()
        a0 = np.concatenate([a0, np.full(max(0, nbf - nbp), a0[-1])])
        solve_open(Vf, tf[:, :, :, 0], R, st, P, G, g, acts, 1, 0.0, a0)
        solve_open(Ve, te, R, st, P, G, g, acts, 0, Vf[zb, 0, 0] - gap * g, a0)
        return Ve[zb, 0, 0] - P[7]

    if fixed_g is not None:
        g, f = fixed_g, value(fixed_g)
    else:                                                                # the start value falls as g grows; g = 0 is "sit out"
        g = max(0.5, g0)
        lo = flo = hi = fhi = None
        for _ in range(30):
            f = value(g)
            if abs(f) < 0.5:
                break
            if f > 0:
                lo, flo = g, f
            else:
                hi, fhi = g, f
            if hi is None:
                g *= 2.5
            elif lo is None:
                if g <= 0.05:                                            # even the best play is not worth the price: sit out
                    g, f = 0.0, value(0.0)
                    break
                g /= 2.5
            else:
                x = lo + (hi - lo) * flo / (flo - fhi)
                g = min(max(x, lo + 0.1 * (hi - lo)), hi - 0.1 * (hi - lo))
    a0 = ask(0)
    for j in range(nbp):
        if j * G - buf < pmin:
            continue
        for iB in range(nBf):
            if j + zb < nbf:
                tp[0, j, :, iB, 2] = a0[j, 1] if a0[j, 0] > Vf[j + zb, nh - 1, iB] else 0
        for k in range(nk):
            y, sh = askv(Vp, k + 1, j, G, buf, pmin, pmax, split, rapid, maxpay, 0.0)
            tp[k, j, :, :, 1] = np.where(y > Vp[k, j], sh, 0)
    if verbose:
        print(plan, "$ / month on the grid", round(g * 21, 1), "start value - price", round(float(f), 2), "outcomes", len(R), flush=True)
    return {"e": te, "f": tf, "p": tp, "G": G, "acts": acts, "g": g, "Ve": Ve, "Vf": Vf, "Vp": Vp, "f0": f, "P": P}
