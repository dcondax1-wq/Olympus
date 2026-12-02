"""PAYOUT-MAX (2026-12-02): how do we pull the most cash out of each funded account before it dies?
PAPER RESEARCH ONLY: reads stored trades (costs in), writes research/payoutmax-2026-12-02/results.json. Never requests a
payout, changes nothing live (no live_model*.json, second_model.json, engine or sizing file).

Engine: tools/uprisk.Funded (MFFU Builder sim funded rules, bit-for-bit vs engine/sizing + engine/funded_life by its own
selfcheck) via tools/money/payout25.PolicyFunded (per-strategy sizing, request policy), plus here:
  * risk scale k: today's funded preset x k (pct of room, $ cap, $ min; the winner cap and every hard cap kept)
  * ATLAS today extras (engine/account_b FUNDED_ON): 40% of the room, <= $750, 1 micro after 2 losing trades in a row
  * the 1-micro mode under $100 room (owner yes) vs "stuck" = no more trades under $100 room (= the account is dead)
  * payout timing: today (1st at MFFU's minimum asap, then wait for the max) / asap every time / max every time /
    ladder (max on the cycle's 2nd traded day, one step less each day after)
  * stop after payout #4 (today) vs take #5: MFFU moves the account LIVE (assumed live rules below) and every other sim
    account goes dormant (that cost is reported per other account, not netted here)
  * Rapid EOD 25K funded (LIT + ATLAS $250): no consistency, daily payouts $500 min / no max above the $1,100 buffer, 90%,
    first request not on the first funded day, $500 soft day; policies keep $500 (today) / keep $0 / weekly / wait $1,000.
Paths: 5-session blocks bootstrapped from ONE period each: H1 = 2026 Jan-Jun, H2 = 2026 Jul-Oct 16, REF = 2021-11..2025-12;
every policy on the SAME paths (paired differences). 90 days = 63 sessions (30 / 60 / 90 days = 21 / 42 / 63); a 12-month
(252-session) life column too.

    python -X utf8 research/payoutmax-2026-12-02/payoutmax.py [--n 1000]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "money"))
import builder_levers as BL  # noqa: E402
import funded25 as F25  # noqa: E402
import payout25 as P25  # noqa: E402

SA, U, np = BL.SA, BL.U, BL.np
OUT = os.path.join(HERE, "results.json")
BLOCK, H90, LIFE = 5, 63, 252
MARKS = (21, 42, 63)
SPANS = ("H1", "H2", "REF")
STUCK = 100.0
LIVE_COST_DAY = 150.0 / 21.0          # assumed CME pro data + platform on a live account, $ a session

# ------------------------------------------------------------------------------------------------ accounts
RAPID25 = {"label": "MFFU Rapid EOD 25K", "start": 25000.0, "mll": 1000.0, "lock": 100.0, "dll": 500.0, "buffer": 1100.0,
           "pay_min": 500.0, "pay_max": 1e9, "split": 0.9, "cons": 1.0, "cycle_days": 1, "first_wait_h": 24,
           "max_payouts": 10 ** 6, "max_micros": 20, "ask_above": 500.0}
ATLAS_TODAY = {**U.UP25, "pct": 0.4}                  # engine/account_b FUNDED_ON funded_room_pct 0.4 (owner yes 2026-11-20)
ACCOUNTS = {
    # name: plan, base cfg, z, trades, live MLL (assumed = the plan's), streak_shrink today, start state
    "ATLAS Builder 25K (now: +$883)": dict(plan="builder25k", cfg=ATLAS_TODAY, z={"ATLAS": ("fq", None)}, by="atlas", streak=2,
                                         start={"bal": 883.0, "floor": -599.0, "peak": 401.0, "cyc": [300.0, 300.0, 283.0]}),
    "Builder 25K fresh (ATLAS)": dict(plan="builder25k", cfg=ATLAS_TODAY, z={"ATLAS": ("fq", None)}, by="atlas", streak=2, start=None),
    "Builder 50K fresh (LIT)": dict(plan="builder50k", cfg=U.UP50, z={"LIT": ("fq", None)}, by="lit", streak=None, start=None),
    "Rapid EOD 25K fresh (LIT + ATLAS $250)": dict(plan="rapid25", cfg=U.UP25, z={"LIT": ("fq", None), "ATLAS": ("stack", 250.0, 0.3)},
                                                  by="shared", streak=None, start=None),
}


def scaled(cfg, k):
    c = dict(cfg)
    for key in ("pct", "pct_max_usd", "pct_min_usd"):
        if c.get(key) is not None:
            c[key] = float(c[key]) * k
    return c


def ladder(M, m, ncyc):
    """max on the cycle's 2nd traded day, then a quarter of the max less each day, never under the min."""
    return max(m, M - 0.25 * M * max(0, ncyc - 2))


class PM(P25.PolicyFunded):
    """One funded account a session at a time with a full policy. pol keys: k, timing, micro, stop (4 | 5), streak, keep."""

    def __init__(self, acct, pol):
        A = ACCOUNTS[acct]
        plan = "builder25k" if A["plan"] == "rapid25" else A["plan"]
        super().__init__(plan, scaled(A["cfg"], pol["k"]), A["z"], {"ask": None})
        if A["plan"] == "rapid25":
            self.P = {**self.P, **RAPID25}
            for key in ("mll", "lock", "dll", "buffer", "pay_min", "pay_max", "split", "cons", "cycle_days", "max_payouts", "max_micros"):
                self.A[key] = RAPID25[key]
            self.split = RAPID25["split"]
        self.rapid = A["plan"] == "rapid25"
        self.pol = dict(pol)
        self.streak_n = pol.get("streak", A["streak"])
        self.ls = 0                                   # losing trades in a row before today
        self._keep = []
        self.live = False
        self.live_paid = 0.0
        self.dead_why = None
        s = A["start"]
        if s:
            self.bal, self.floor, self.peak = s["bal"], s["floor"], s["peak"]
            self.cyc = list(s["cyc"])
            self.first_trade = "2026-11-18"
            self.elig_from = "2026-11-20"
        self.P["max_payouts"] = 10 ** 6 if self.rapid else 5     # MFFU: the 5th sim payout = live

    # ---------------------------------------------------------------- sizing
    def qty(self, t, st):
        room = st["room"]
        if room < STUCK and not self.pol.get("micro"):
            return 0
        q = super().qty(t, st)
        if q <= 0:
            return 0
        if room < STUCK:
            q = 1                                     # the 1-micro mode (fits: funded_qty already refused a breach)
        if self.streak_n:
            ls = self.ls
            for _, _, p in self._keep:
                ls = ls + 1 if p < 0 else 0
            if ls >= self.streak_n:
                q = 1
        return q

    # ---------------------------------------------------------------- payout policy
    def _fast_track(self, day):
        P = self.P
        M, m = float(P["pay_max"]), float(P["pay_min"])
        tim = self.pol["timing"]
        if self.live:
            P["ask_above"] = m
        elif self.rapid:
            P["ask_above"] = {"keep500": m + 500.0, "keep0": m, "wait1000": 1000.0, "weekly": m + 500.0}[tim]
        elif tim == "today":
            P["ask_above"] = m if not self.pays else M
        elif tim == "asap":
            P["ask_above"] = m
        elif tim == "max":
            P["ask_above"] = M
        elif tim == "ladder":
            P["ask_above"] = ladder(M, m, len(self.cyc))
        tr = U.Funded._fast_track(self, day)
        if tr["status"] != "ready":
            return tr
        tr = dict(tr)
        above = tr["above_buffer"]
        if self.rapid and not self.live:
            keep = 500.0 if tim in ("keep500", "weekly") else 0.0
            amt = above - keep
            if tim == "weekly" and (self.k % 5) != 0:
                amt = 0.0
            if amt < m:
                tr["status"] = "eligible"
                return tr
            tr["max_request"] = round(amt, 2)
        elif self.live:
            amt = above
            if amt < m:
                tr["status"] = "eligible"
                return tr
            tr["max_request"] = round(min(amt, 1e9), 2)
        return tr

    def step(self, ts, keep=None):
        if self.state != "on":
            return None, None
        if not self.pol.get("micro") and not self.live:
            fl = max(self.floor, self.A["lock"]) if self.pays else self.floor
            if self.bal - fl < STUCK:
                self.state = "lost"
                self.dead_why = "stuck"
                return "lost", None
        self._keep = []
        if self.live:
            self.bal -= LIVE_COST_DAY
        ev, x = super().step(ts, keep=self._keep)
        for _, _, p in self._keep:
            self.ls = self.ls + 1 if p < 0 else 0
        if ev == "lost":
            self.dead_why = self.dead_why or "floor"
        if ev == "grad":                                 # 5th sim payout: MFFU moves it LIVE (assumed rules)
            self.go_live()
            return "paid", x
        return ev, x

    def go_live(self):
        """Assumed live account: starts at $0, the plan's MLL EOD trailing up to $0 then static, the same soft day loss,
        daily payouts of what sits above a 1 x MLL cushion (>= the plan min), no consistency, 80 %, data + platform costs."""
        self.live = True
        self.state = "on"
        mll = float(self.A["mll"])
        self.bal, self.peak, self.floor = 0.0, 0.0, -mll
        self.pays = {}
        self.cyc, self.cyc_start_bal = [], 0.0
        self.A = {**self.A, "lock": 0.0, "buffer": mll}
        self.P = {**self.P, "lock": 0.0, "buffer": mll, "cons": 1.0, "cycle_days": 1, "pay_max": 1e9, "max_payouts": 10 ** 6,
                  "first_wait_h": 0}
        self.first_trade, self.elig_from = None, None


# ------------------------------------------------------------------------------------------------ Monte Carlo
def paths(S, span, n, length, seed):
    a, z = U.span_ix(S, span)
    rng = np.random.default_rng(seed)
    P = np.empty((n, length), dtype=int)
    for i in range(n):
        s = []
        while len(s) < length:
            b = int(rng.integers(a, z - BLOCK + 1))
            s.extend(range(b, b + BLOCK))
        P[i] = s[:length]
    return P


def zombie(f):
    fl = max(f.floor, f.A["lock"]) if f.pays else f.floor
    return f.bal - fl < STUCK


def run(BY, P, acct, pol):
    n = len(P)
    cash = np.zeros((n, len(MARKS) + 1))
    live_cash = np.zeros(n)
    lost_pre1 = np.zeros(n, bool)
    lost_pre4 = np.zeros(n, bool)
    lost90 = np.zeros(n, bool)
    lost_life = np.zeros(n, bool)
    four90 = np.zeros(n, bool)
    first = np.full(n, np.nan)
    npay90 = np.zeros(n)
    for i, seq in enumerate(P):
        f = PM(acct, pol)
        c, npay = 0.0, 0
        for kk, si in enumerate(seq):
            was_live = f.live
            ev, x = f.step(BY[si])
            if ev in ("paid", "grad"):
                c += x
                npay += 1
                if was_live:
                    live_cash[i] += x
                if np.isnan(first[i]):
                    first[i] = kk + 1
                if kk < H90:
                    npay90[i] = npay
                    if npay >= 4:
                        four90[i] = True
            if ev == "lost":
                if kk < H90:
                    lost90[i] = True
                    lost_pre1[i] = npay == 0
                    lost_pre4[i] = npay < 4
                lost_life[i] = True
            for j, mk in enumerate(MARKS):
                if kk + 1 == mk:
                    cash[i, j] = c
            if kk + 1 == H90 and f.state == "on" and not f.live and zombie(f):
                lost90[i] = True                         # alive on paper but under $100 room = dead money (1 micro at best)
                lost_pre1[i] = npay == 0
                lost_pre4[i] = npay < 4
            if f.state != "on":
                for j, mk in enumerate(MARKS):
                    if kk + 1 < mk:
                        cash[i, j] = c
                break
            if not f.live and not f.rapid and npay >= int(pol.get("stop", 4)) and pol.get("stop", 4) == 4:
                for j, mk in enumerate(MARKS):
                    if kk + 1 < mk:
                        cash[i, j] = c
                break                                    # payout 4 taken: close the account (today's rule)
        cash[i, -1] = c
        if f.state == "on" and not f.live and zombie(f) and npay < 4:
            lost_life[i] = True
    return {"cash": cash, "lost_pre1": lost_pre1, "lost_pre4": lost_pre4, "lost90": lost90, "lost_life": lost_life,
            "four90": four90, "first": first, "npay90": npay90, "live_cash": live_cash}


def summ(r, base=None):
    c = r["cash"]
    n = len(c)
    out = {}
    for j, lab in enumerate(("d30", "d60", "d90", "life12m")):
        out[lab] = round(float(c[:, j].mean()))
    out["d90_se"] = round(float(c[:, 2].std(ddof=1) / math.sqrt(n)), 1)
    out["d90_p10"] = round(float(np.percentile(c[:, 2], 10)))
    out["d90_p90"] = round(float(np.percentile(c[:, 2], 90)))
    out["p_lost_before_1st_90d"] = round(100.0 * r["lost_pre1"].mean(), 1)
    out["p_lost_before_4th_90d"] = round(100.0 * r["lost_pre4"].mean(), 1)
    out["p_lost_90d"] = round(100.0 * r["lost90"].mean(), 1)
    out["p_lost_12m"] = round(100.0 * r["lost_life"].mean(), 1)
    out["p_no_payout_90d"] = round(100.0 * (r["npay90"] == 0).mean(), 1)
    out["p_4_payouts_90d"] = round(100.0 * r["four90"].mean(), 1)
    fr = r["first"][~np.isnan(r["first"])]
    out["first_payout_med_sessions"] = float(np.median(fr)) if len(fr) else None
    out["live_cash_12m"] = round(float(r["live_cash"].mean()))
    if base is not None:
        for j, lab in ((2, "d90"), (3, "life12m")):
            d = c[:, j] - base["cash"][:, j]
            out[f"diff_{lab}"] = round(float(d.mean()))
            out[f"diff_{lab}_se"] = round(float(d.std(ddof=1) / math.sqrt(n)), 1)
    return out


def policies(acct):
    rapid = ACCOUNTS[acct]["plan"] == "rapid25"
    today = {"k": 1.0, "timing": "keep500" if rapid else "today", "micro": not rapid and "ATLAS" in acct, "stop": 4}
    if rapid:
        today["micro"] = False
    out = {"TODAY": today}
    tims = ("keep500", "keep0", "weekly", "wait1000") if rapid else ("today", "asap", "max", "ladder")
    for k in (0.6, 0.8, 1.0, 1.2):
        for tm in tims:
            nm = f"risk {int(k * 100)}% / {tm}"
            if k == 1.0 and tm == today["timing"]:
                continue
            out[nm] = {**today, "k": k, "timing": tm}
    out["TODAY but no 1-micro mode (stuck at $100)" if today["micro"] else "TODAY + 1-micro mode under $100"] = {**today, "micro": not today["micro"]}
    if not rapid:
        out["TODAY but take payout #5 (live)"] = {**today, "stop": 5}
        if ACCOUNTS[acct]["streak"]:
            out["TODAY but no 1-micro streak shrink"] = {**today, "streak": None}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--acct", default=None)
    a = ap.parse_args(argv)
    import logging
    logging.getLogger("engine.sizing").setLevel(logging.ERROR)
    t0 = time.time()
    S = SA.data()["S"]
    BYs = {"atlas": BL.by_mix(("ATLAS",)), "lit": BL.by_mix(("LIT",)), "shared": F25.by_shared()[0]}
    PATHS = {sp: paths(S, sp, a.n, LIFE, seed=20261202 + i) for i, sp in enumerate(SPANS)}
    res = {"n": a.n, "block": BLOCK, "sessions_90d": H90, "spans": U.SPAN, "accounts": {}}
    if os.path.exists(OUT) and a.acct:
        res = json.load(open(OUT))
    for acct, A in ACCOUNTS.items():
        if a.acct and a.acct not in acct:
            continue
        BY = BYs[A["by"]]
        rows = {}
        for sp in SPANS:
            pols = policies(acct)
            base = run(BY, PATHS[sp], acct, pols["TODAY"])
            rows[sp] = {"TODAY": summ(base)}
            for nm, pol in pols.items():
                if nm == "TODAY":
                    continue
                rows[sp][nm] = summ(run(BY, PATHS[sp], acct, pol), base)
            b = rows[sp]["TODAY"]
            print(f"{acct[:30]:30s} {sp}: today d90 ${b['d90']} life ${b['life12m']} lost<1st {b['p_lost_before_1st_90d']}% "
                  f"({time.time() - t0:.0f}s)", flush=True)
        res["accounts"][acct] = {"policies": {k: v for k, v in policies(acct).items()}, "rows": rows}
        json.dump(res, open(OUT, "w"), indent=1, default=float)
    print("wrote", os.path.relpath(OUT, ROOT), f"{time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
