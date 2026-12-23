"""s-funded: account-rule-aware ATLAS management on MFFU accounts (PREREG.md). Research only.
Run: python -X utf8 research/foundry/s-funded/funded.py [--paths 4000]"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "sprop"))
import mffu_sim as M  # noqa: E402
import run as SP      # noqa: E402  (s-prop loaders, calendar, bootstrap)

SEED, BLOCK, EVAL_DAYS, FUND_DAYS = SP.SEED, SP.BLOCK, SP.EVAL_DAYS, SP.FUND_DAYS
POLICIES = ["P0", "P1", "P2", "P3", "P4", "P5"]
JAN_N = 18
NOW = dict(bal=429.18, floor=-117.04, peak=882.96, best=676.1)


# ---------------------------------------------------------------- trades with MAE (fixed sign) and MFE
def atlas_rows(fix_mae=True):
    import json as J
    R = J.load(open(os.path.join(SP.ROOT, "research", "anatomy", "trades_atlas.json")))
    out = []
    for x in (dict(zip(R["cols"], r)) for r in R["rows"]):
        mae = x.get("mae_r")
        mae = None if mae is None else (-abs(float(mae)) if fix_mae else min(float(mae), 0.0))
        out.append({"day": x["day"], "entry_t": x["entry_t"], "r": float(x["r"]), "mae_r": mae,
                    "mfe_r": None if x.get("mfe_r") is None else abs(float(x["mfe_r"])),
                    "pts": float(x["risk_pts"]) if x.get("risk_pts") else None, "exit_m": SP.et_min(x["exit_t"])})
    last = max(r["day"] for r in out)
    F = J.load(open(os.path.join(SP.ROOT, "research", "foundry", "s-book", "atlas_refresh", "atlas.json")))
    for x in F["trades"]:
        if x["day"] > last:
            out.append({"day": x["day"], "entry_t": x["entry_t"], "r": float(x["r"]), "mae_r": None, "mfe_r": None,
                        "pts": abs(float(x["entry"]) - float(x["stop"])), "exit_m": SP.et_min(x["exit_t"])})
    return out


def day_lists(rows, cal, risk, cap, start=None):
    """per calendar day: list of (pnl, mae, mfe, q) at this risk; q = micros (None when no stop known)"""
    by = {}
    for x in sorted(rows, key=lambda r: r["entry_t"]):
        by.setdefault(x["day"], []).append(x)
    last = max(by)
    out = []
    for d in [d for d in cal if d <= last and (start is None or d >= start)]:
        L = []
        for x in by.get(d, []):
            q = max(1, min(cap, math.floor(risk / (x["pts"] * 2.0))))
            u = q * x["pts"] * 2.0
            p = x["r"] * u
            mae = (x["mae_r"] if x["mae_r"] is not None else min(x["r"], SP.MAE_DEFAULT)) * u
            mfe = x["mfe_r"] * u if x["mfe_r"] is not None else max(p, 0.0)
            L.append((p, min(mae, 0.0), max(mfe, p, 0.0), q))
        out.append(L)
    return out


# ---------------------------------------------------------------- policy account
class PAcct(M.Acct):
    policy = "P0"

    def _rule(self):
        """(c, C, B, need) when a best-day rule binds this account, else None"""
        s = self.spec
        if s.kind == "builder":
            tgt = s.buffer + s.first_min if (not self.payouts or self.policy == "P4") else s.later_at
            return s.cycle_cons, self.bal - self.cycle_start, self.best_day, tgt - self.cycle_start
        if s.kind == "eval" and s.consistency is not None:
            return s.consistency, self.bal, self.best_day, s.target
        return None

    def day(self, trades) -> float:
        if self.blown or self.done:
            return 0.0
        s, pol = self.spec, self.policy
        rule = self._rule() if pol in ("P1", "P2", "P3", "P5") else None
        X, half = None, False
        if rule:
            c, C, B, need = rule
            base = max(C * c / (1 - c), c * need)
            X = max(base, B)
            half = pol in ("P3", "P5") and B > 0 and B >= 0.8 * base
        stop = pol in ("P1", "P2", "P5") and X is not None
        capx = pol in ("P2", "P5") and X is not None
        pnl, n = 0.0, 0
        for p, mae, mfe, q in trades:
            if s.dll is not None and pnl <= -s.dll:
                break
            if stop and pnl >= X - 1e-9:
                break
            if half:
                f = max(1, q // 2) / q
                p, mae, mfe, q = p * f, mae * f, mfe * f, max(1, q // 2)
            if self.bal + min(mae, 0.0, p) <= self.floor + 1e-9:
                pnl += self.floor - self.bal
                self.bal = self.floor
                self.blown = True
                return pnl
            hit = False
            if capx:
                room = X - pnl
                if room > 0 and mfe >= room:      # the cap order fills at room, minus 1 tick a micro
                    p, hit = room - 0.5 * q, True
            self.bal += p
            pnl += p
            n += 1
            if hit:
                break
        if n:
            self.started = True
            self.traded_days += 1
            self.cycle_traded += 1
            self.best_day = max(self.best_day, pnl)
        if self.started:
            self.days += 1
        self.peak = max(self.peak, self.bal)
        self.floor = max(self.floor, min(self.peak - s.mll, s.lock))
        if self.bal <= self.floor + 1e-9 and n:
            self.blown = True
        return pnl

    def payout(self) -> float:
        s = self.spec
        if self.policy != "P4" or s.kind != "builder" or not self.payouts:
            return super().payout()
        # P4: every later request MFFU allows (>= first_min above the buffer), same cycle checks
        if self.blown or self.done or self.days < s.wait_days + 1:
            return 0.0
        cyc = self.bal - self.cycle_start
        if self.cycle_traded < s.cycle_days or cyc <= 0 or self.best_day > s.cycle_cons * cyc + 1e-9:
            return 0.0
        avail = self.bal - s.buffer
        if avail < s.first_min:
            return 0.0
        amt = min(s.pay_max, avail)
        self.bal -= amt
        self.payouts.append(amt)
        self.last_pay_bal = self.bal
        self.cycle_start, self.cycle_traded, self.best_day = self.bal, 0, 0.0
        self.peak = max(self.peak, self.bal)
        self.floor = max(self.floor, s.lock)
        if s.max_payouts and len(self.payouts) >= s.max_payouts:
            self.done = True
        return amt


def mk(spec, pol, **kw):
    a = PAcct(spec, **kw)
    a.policy = pol
    return a


def run_chain(it, ev, fu, pol):
    """M.run_chain with policy accounts (same logic, copied)."""
    out = {"passed": ev is None, "pass_day": 0 if ev is None else None, "first_pay_day": None, "blown_first": False,
           "blown": False, "owner_usd": 0.0, "payouts": 0}
    t = 0
    if ev is not None:
        a = mk(ev, pol)
        for _ in range(EVAL_DAYS):
            a.day(next(it)); t += 1
            if a.blown:
                out["blown_first"] = out["blown"] = True
                return out
            if a.passed():
                out["passed"], out["pass_day"] = True, t
                break
        if not out["passed"]:
            return out
        next(it); t += 1
    f = mk(fu, pol)
    for _ in range(FUND_DAYS):
        f.day(next(it)); t += 1
        if f.blown:
            out["blown"] = True
            out["blown_first"] = out["first_pay_day"] is None
            break
        amt = f.payout()
        if amt:
            out["payouts"] += 1
            out["owner_usd"] += amt * fu.split
            if out["first_pay_day"] is None:
                out["first_pay_day"] = t
        if f.done:
            break
    return out


ACCTS = {"F25": (None, M.B25_FUND, 250.0), "B25": M.CHAINS["B25"], "B50": M.CHAINS["B50"], "R25": M.CHAINS["R25"]}


def cell(args):
    pol, pool, acc, fix, paths = args
    rows = atlas_rows(fix)
    cal = SP.calendar()
    ev, fu, risk = ACCTS[acc]
    D = day_lists(rows, cal, risk, (ev or fu).micros, "2026-01-01" if pool == "RECENT" else None)
    rng = np.random.default_rng(SEED)
    outs = []
    for _ in range(paths):
        it = (D[i] for i in SP.boot_idx(len(D), EVAL_DAYS + FUND_DAYS + 2, rng))
        if pol == "P0s":   # s-prop's own sim (reproduction)
            outs.append(M.run_chain((([(p, m) for p, m, _, _ in L]) for L in it), ev, fu, EVAL_DAYS, FUND_DAYS))
        else:
            outs.append(run_chain(it, ev, fu, pol))
    fp = [o["first_pay_day"] for o in outs if o["first_pay_day"] is not None]
    own = np.array([o["owner_usd"] for o in outs])
    return (pol, pool, acc, fix), {
        "p_first_payout": round(len(fp) / paths, 3), "days_med": float(np.median(fp)) if fp else None,
        "p_blown_first": round(float(np.mean([o["blown_first"] for o in outs])), 3),
        "owner_month": round(float(own.mean()) / 6.0, 0), "payouts_mean": round(float(np.mean([o["payouts"] for o in outs])), 2),
        "p_first_18": round(sum(1 for d in fp if d <= JAN_N) / paths, 3)}


def now_cell(args):
    """ATLAS funded from today's real state, January's 18 sessions."""
    pol, pool, paths = args
    rows = atlas_rows(True)
    D = day_lists(rows, SP.calendar(), 250.0, 20, "2026-01-01" if pool == "RECENT" else None)
    rng = np.random.default_rng(SEED)
    r1 = r2 = bl = 0
    own = []
    for _ in range(paths):
        a = mk(M.B25_FUND, pol, bal=NOW["bal"])
        a.peak, a.floor, a.best_day = NOW["peak"], NOW["floor"], NOW["best"]
        a.started, a.days, a.traded_days, a.cycle_traded, a.cycle_start = True, 30, 20, 20, 0.0
        got = 0.0
        for i in SP.boot_idx(len(D), JAN_N, rng):
            a.day(D[i])
            if a.blown:
                bl += 1
                break
            got += a.payout()
        r1 += len(a.payouts) >= 1
        r2 += len(a.payouts) >= 2
        own.append(got * 0.8)
    return (pol, pool), {"p_first_jan": round(r1 / paths, 3), "p_second_jan": round(r2 / paths, 3),
                         "p_blown_jan": round(bl / paths, 3), "owner_jan": round(float(np.mean(own)), 0)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=4000)
    a = ap.parse_args()
    jobs = [(p, pool, acc, True, a.paths) for p in POLICIES for pool in ("MAIN", "RECENT") for acc in ACCTS]
    jobs += [("P0s", pool, acc, False, a.paths) for pool in ("MAIN", "RECENT") for acc in ACCTS]   # s-prop reproduction
    jobs += [("P0", pool, acc, False, a.paths) for pool in ("MAIN", "RECENT") for acc in ACCTS]    # P0 without the MAE fix
    njobs = [(p, pool, a.paths) for p in POLICIES for pool in ("MAIN", "RECENT")]
    with ProcessPoolExecutor(4) as ex:
        sims = dict(ex.map(cell, jobs))
        nows = dict(ex.map(now_cell, njobs))
    res = {"built": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "paths": a.paths, "variants": len(jobs) + len(njobs),
           "now": NOW, "sims": {"|".join(map(str, k)): v for k, v in sims.items()},
           "jan_now": {"|".join(k): v for k, v in nows.items()}}
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    for acc in ACCTS:
        for pool in ("MAIN", "RECENT"):
            for p in ["P0s", "P0x"] + POLICIES:
                k = (p if p != "P0x" else "P0", pool, acc, p not in ("P0s", "P0x"))
                v = sims[k]
                print(f"{acc} {pool:6s} {p:4s} pay {v['p_first_payout']:.0%} d{v['days_med']} blow {v['p_blown_first']:.0%} "
                      f"${v['owner_month']:.0f}/mo n{v['payouts_mean']} jan18 {v['p_first_18']:.0%}")
    for k, v in nows.items():
        print("NOW", k, v)


if __name__ == "__main__":
    main()
