"""s-size: risk-per-trade sizing variants through the MFFU accounts (PREREG.md 7c0cea16). Paper research only.

    python -X utf8 research/foundry/s-size/run.py [--n 2000] [--repro]
Engine = d-risk run.py LIVE (inputs/drisk_run.py), restructured per trade so a fleet cap can see every account's wanted size,
+ s-funded's correction (a trade's worst open loss counts against the floor). Writes results.json. Changes nothing live.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "research"))
sys.path.insert(0, os.path.join(ROOT, "research", "wave1211", "eval-speed"))
sys.dont_write_bytecode = True
import evalspeed as ES  # noqa: E402
from kit.stats import block_indices  # noqa: E402

PV, COMM = 2.0, 1.90
SEED, H_EVAL, H_SLOT, GAP, JAN_N = 23, 60, 126, 5, 18
ATLAS_GAP = ("2026-10-14", "2026-10-25")
SPLITS = {"2026H1": ("2026-01-01", "2026-06-30"), "2026H2": ("2026-07-01", "2026-12-22"), "2021-25": ("2021-10-18", "2025-12-31")}
JAN_POOLS = {"2026": ("2026-01-01", "2026-12-22"), "2021-25": ("2021-10-18", "2025-12-31")}
EVAL_ATLAS_F = {"B50": 0.5, "B25": 0.5, "R25": 1.0}
RAPID_LANE, RAPID_F = 250.0, 0.3
WK_N, WK_M = 2, 0.5
FIXED = {"C1": {"B50": 500.0, "B25": 250.0, "R25": 250.0}, "C2": {"B50": 800.0, "B25": 400.0, "R25": 400.0}}
VARIANTS = ["LIVE", "A10", "A20", "A30", "B", "C1", "C2"]
FLEET = ["LIVE", "D500", "D1000", "D1500"]
FLEET_SLOTS = [("B50", ("lit", "atlas"), False), ("B25", ("lit", "atlas"), False), ("R25", ("lit", "atlas"), False),
               ("R25", ("lit", "atlas"), False), ("B25", ("atlas",), True)]          # last = F25: ATLAS funded from $0
ACCS = {"B50": ("B50", ("lit", "atlas"), False), "B25": ("B25", ("lit", "atlas"), False), "R25": ("R25", ("lit", "atlas"), False),
        "F25": ("B25", ("atlas",), True)}


def vparams(v):
    f = {"A10": 0.1, "A20": 0.2, "A30": 0.3}.get(v, 0.4)
    return {"f": f, "dd": v == "B", "fixed": FIXED.get(v)}


# ------------------------------------------------------------------ inputs
def load(mae=True):
    t = pd.read_csv(os.path.join(HERE, "inputs", "trades.csv.gz"))
    t = t[~((t.bot == "atlas") & (t.day >= ATLAS_GAP[0]) & (t.day <= ATLAS_GAP[1]))].copy()
    sess = json.load(open(os.path.join(HERE, "inputs", "build.json"), encoding="utf-8"))["sessions"]
    sess = sorted(set(sess) | set(t.day))
    t["su"] = t.risk_pts * PV + COMM
    h1 = t[(t.day >= "2026-01-01") & (t.day <= "2026-06-30")]
    medw = {b: float((h1[h1.bot == b].usd / h1[h1.bot == b].su)[lambda r: r > 0.3].median()) for b in ("lit", "atlas")}
    m = {}
    for b in ("lit", "atlas"):
        R = json.load(open(os.path.join(ROOT, "research", "anatomy", f"trades_{b}.json")))
        for r in R["rows"]:
            x = dict(zip(R["cols"], r))
            if x.get("mae_pts") is not None:
                m[(b, int(x["entry_t"]))] = float(x["mae_pts"])
    mp = np.array([m.get((b, int(e)), np.nan) for b, e in zip(t.bot, t.entry_t)])
    mu = -(mp * PV) - COMM
    dflt = np.minimum(t.usd.values, -0.5 * t.su.values)
    mu = np.where(np.isnan(mu), dflt, mu)
    mu = np.minimum(mu, np.minimum(t.usd.values, 0.0))       # the open low is never above the final P&L if it lost
    t["mu"] = mu if mae else np.minimum(t.usd.values, 0.0) * 0 + 0.0   # repro: no open-loss check
    t["has_mae"] = ~np.isnan(mp)
    return t, sess, medw


def day_table(t, sess, a, z, medw):
    ss = [d for d in sess if a <= d <= z]
    pos = {d: i for i, d in enumerate(ss)}
    out = [[] for _ in ss]
    for r in t.itertuples():
        i = pos.get(r.day)
        if i is None:
            continue
        u1, su = float(r.usd), float(r.su)
        # (bot, su, u1, qb, mw, R, lit_stop, mae$/micro, trade id)
        out[i].append((r.bot, su, u1, int(r.qty_base), medw[r.bot], u1 / su, int(r.lit_stop), float(r.mu), int(r.Index)))
    return out, ss


# ------------------------------------------------------------------ live gate (only the LIT weekly stop acts in LIVE)
class Gate:
    def __init__(self):
        self.week, self.wk_stops = None, 0

    def new_day(self, week):
        if week != self.week:
            self.week, self.wk_stops = week, 0

    def mult(self, bot):
        return WK_M if (bot == "lit" and self.wk_stops >= WK_N) else 1.0

    def done(self, bot, ls):
        if bot == "lit" and ls:
            self.wk_stops += 1


# ------------------------------------------------------------------ accounts (per trade: want -> book)
class Acct:
    def begin(self, week):
        self.g.new_day(week)
        self.floor = min(self.peak - self.A["mll"], 100.0)
        self.dp, self.traded, self.stop, self.dead = 0.0, False, False, False

    def book(self, tr, q, log=None):
        if q < 1 or self.stop:
            return
        bot, su, u1, qb, mw, R, ls, mu, _ = tr
        if self.bal + self.dp + q * mu <= self.floor + 1e-9:      # open loss reaches the floor: account gone
            self.dp = self.floor - self.bal
            self.dead = self.stop = True
            self.traded = True
            if log is not None:
                log.append(self.dp)
            return
        self.dp += q * u1
        self.traded = True
        self.g.done(bot, ls)
        if log is not None:
            log.append(q * u1)
        if self.dp <= -self.A["daily"]:
            self.stop = True

    def ddm(self):
        if not self.V["dd"]:
            return 1.0
        return max(0.0, 1.0 - (self.peak - (self.bal + self.dp)) / self.A["mll"])


class Eval(Acct):
    def __init__(self, acc, V, gate, bal=0.0, peak=0.0, best=0.0, days=0):
        self.A, self.acc, self.V, self.g = ES.ACCTS[acc], acc, V, gate
        self.f = EVAL_ATLAS_F[acc]
        self.bal, self.peak, self.best, self.days_traded = bal, peak, best, days

    def want(self, tr):
        if self.stop:
            return 0
        A, V = self.A, self.V
        bot, su, u1, qb, mw, R, ls, mu, _ = tr
        dp = self.dp
        room = self.bal + dp - self.floor
        if room < 100:
            self.stop = True
            return 0
        if A["rapid"]:
            if dp >= A["day_cap"]:
                self.stop = True
                return 0
            need = A["day_cap"] - dp
        else:
            need = A["target"] - (self.bal + dp)
            if need <= 0:
                self.stop = True
                return 0
        m = self.g.mult(bot) * self.ddm()
        k = V["f"] / 0.4
        if A["rapid"] and bot == "atlas":
            if V["fixed"]:
                risk = min(V["fixed"][self.acc] * m, A["daily"] + dp)
            else:
                risk = min(RAPID_LANE * k * m, RAPID_F * k * room, A["daily"] + dp)
            q = min(A["cap"], int(risk / su), int((room - 1) / su))
        else:
            mm = m * (self.f if (bot == "atlas" and not A["rapid"]) else 1.0)
            base = V["fixed"][self.acc] * mm if V["fixed"] else V["f"] * room * mm
            q = min(A["cap"], int(base / su), int((A["daily"] + dp) / su), int((room - 1) / su))
            q = min(q, max(1, int(qb * mm)))
        tg = mw * su
        if tg > 0 and q * tg >= need:
            q = min(q, math.ceil(need / tg - 1e-9))
        return max(q, 0)

    def end(self):
        A = self.A
        self.bal += self.dp
        self.days_traded += self.traded
        if self.traded:
            self.best = max(self.best, self.dp)
        if self.dead or self.bal <= self.floor:
            return "fail"
        self.peak = max(self.peak, self.bal)
        floor = min(self.peak - A["mll"], 100.0)
        if self.bal >= A["target"]:
            if not A["rapid"] or (self.best <= 0.30 * self.bal and self.days_traded >= 4):
                return "pass"
        if self.bal - floor < 100:
            return "stuck"
        return None


class Funded(Acct):
    def __init__(self, A, V, gate, acc):
        self.A, self.V, self.g, self.acc = A, V, gate, acc
        self.bal = self.peak = 0.0
        self.k = self.npay = 0
        self.cyc_pnl = self.cyc_best = 0.0
        self.cyc_days = 0
        self.since = 0.0
        self.last_k = -9
        self.first_k = None

    def want(self, tr):
        if self.stop:
            return 0
        A, V = self.A, self.V
        bot, su, u1, qb, mw, R, ls, mu, _ = tr
        dp = self.dp
        room = self.bal + dp - self.floor
        if room < 100:
            self.stop = True
            return 0
        m = self.g.mult(bot) * self.ddm()
        base = V["fixed"][self.acc] * m if V["fixed"] else A["f_room"] * (V["f"] / 0.4) * room * m
        q = min(A["cap"], max(1, int(qb * m)), int(base / su), int(A["f_max"] * m / su),
                int((A["daily"] + dp) / su), int((room - 1) / su))
        return max(q, 0)

    def end(self):
        A, dp, traded = self.A, self.dp, self.traded
        floor = self.floor
        self.k += 1
        if traded and self.first_k is None:
            self.first_k = self.k
        self.bal += dp
        self.since += dp
        self.cyc_pnl += dp
        if traded:
            self.cyc_days += 1
            self.cyc_best = max(self.cyc_best, dp)
        if self.dead or self.bal <= floor:
            return "lost", 0.0
        self.peak = max(self.peak, self.bal)
        if self.first_k is None or self.k - self.first_k < 2:
            return None, 0.0
        amt = 0.0
        if A["rapid"]:
            free = self.bal - A["buffer"] - A["cushion"]
            if free >= A["req_min"] and (self.npay == 0 or self.since >= A["min_since"]):
                amt = free
        else:
            over = self.bal - A["buffer"]
            ok = (self.cyc_days >= 2 and self.cyc_pnl > 0 and self.cyc_best <= 0.5 * self.cyc_pnl
                  and self.k - self.last_k >= 2 and (self.npay == 0 or self.since >= A["min_since"]))
            if ok and self.npay == 0 and over >= A["first_extra"]:
                amt = A["first_req"]
            elif ok and self.npay > 0 and over >= A["max_req"]:
                amt = A["max_req"]
        if amt > 0:
            self.bal -= amt
            self.npay += 1
            self.since = 0.0
            self.cyc_pnl = self.cyc_best = 0.0
            self.cyc_days = 0
            self.last_k = self.k
            if not A["rapid"] and self.npay >= 4:
                return "grad", amt * A["split"]
            return "paid", amt * A["split"]
        return None, 0.0


class Slot:
    """eval -> wait -> funded -> payouts / lost / grad -> rebuy (d-risk Slot), per-trade interface for the fleet cap."""

    def __init__(self, acc, bots, start_funded, V):
        self.acc, self.bots, self.V, self.A = acc, bots, V, ES.ACCTS[acc]
        self.g = Gate()
        self.paid, self.npay, self.lost, self.deaths = 0.0, 0, 0, 0
        self.first, self.first_pay = None, None
        self.wait = 0
        if start_funded:
            self.fees, self.bought, self.e, self.fu = 0.0, 0, None, Funded(self.A, V, self.g, acc)
        else:
            self.fees, self.bought, self.e, self.fu = self.A["fee1"], 1, Eval(acc, V, self.g), None

    def rebuy(self):
        self.fees += self.A["fee"]
        self.bought += 1
        self.e = Eval(self.acc, self.V, self.g)

    def begin(self, week):
        """returns the account that trades today (or None)"""
        if self.e is not None:
            self.cur = self.e
        elif self.fu is None:
            self.wait -= 1
            if self.wait <= 0:
                self.fu = Funded(self.A, self.V, self.g, self.acc)
            self.cur = None
            return None
        else:
            self.cur = self.fu
        self.cur.begin(week)
        return self.cur

    def want(self, tr):
        if self.cur is None or tr[0] not in self.bots:
            return 0
        return self.cur.want(tr)

    def book(self, tr, q, log=None):
        if self.cur is not None and q >= 1:
            self.cur.book(tr, q, log)

    def end(self, k):
        if self.cur is None:
            return
        if self.cur is self.e:
            r = self.e.end()
            if r == "pass":
                self.first = self.first or ("pass", k)
                self.e, self.wait = None, GAP
            elif r in ("fail", "stuck"):
                self.first = self.first or ("fail", k)
                self.deaths += 1
                self.rebuy()
            return
        ev, x = self.fu.end()
        if x:
            self.paid += x
            self.npay += 1
            if self.first_pay is None:
                self.first_pay = (k, x)
        if ev is None and self.fu.bal - min(self.fu.peak - self.A["mll"], 100.0) < 100:
            ev = "lost"
        if ev in ("lost", "grad"):
            self.lost += ev == "lost"
            self.first = self.first or ("lost" if ev == "lost" else "grad", k)
            self.fu = None
            self.rebuy()


def run_day(slots, trades, week, k, cap=None, logs=None):
    act = [s for s in slots if s.begin(week) is not None]
    for tr in trades:
        w = [(s, s.want(tr)) for s in act]
        if cap is not None:
            tot = sum(q * tr[1] for _, q in w)
            if tot > cap:
                sc = cap / tot
                w = [(s, int(q * sc)) for s, q in w]
        for j, (s, q) in enumerate(w):
            s.book(tr, q, None if logs is None else logs[j])
    for s in slots:
        s.end(k)


# ------------------------------------------------------------------ runs
def walk(days, ss, key, v):
    acc, bots, sf = ACCS[key]
    s, log = Slot(acc, bots, sf, vparams(v)), []
    for k, d in enumerate(days):
        run_day([s], d, pd.Timestamp(ss[k]).isocalendar()[:2], k + 1, logs=[log])
    g = np.array(log) if log else np.zeros(1)
    e = np.concatenate([[0.0], np.cumsum(g)])
    months = len(ss) / 21.0
    return {"trades_week": round(len(log) / (len(ss) / 5.0), 2),
            "pf": round(float(g[g > 0].sum() / max(1e-9, -g[g < 0].sum())), 2),
            "net_traded": round(float(g.sum())), "net_cash": round(s.paid - s.fees), "usd_month": round((s.paid - s.fees) / months),
            "max_dd": round(float((np.maximum.accumulate(e) - e).max())), "evals_bought": s.bought, "payouts": s.npay}


def mc_account(days, IE, IS, key, v):
    acc, bots, sf = ACCS[key]
    V = vparams(v)
    pas = dead = 0
    dpass = []
    if not sf:
        for idx in IE:
            s = Slot(acc, bots, False, V)
            for k, i in enumerate(idx):
                run_day([s], days[i], k // 5, k + 1)
                if s.first:
                    break
            if s.first and s.first[0] == "pass":
                pas += 1
                dpass.append(s.first[1])
            elif s.first:
                dead += 1
    mon, lost, fees, paid, fp, fpk = [], [], [], [], 0, []
    for idx in IS:
        s = Slot(acc, bots, sf, V)
        for k, i in enumerate(idx):
            run_day([s], days[i], k // 5, k + 1)
        mon.append((s.paid - s.fees) / (H_SLOT / 21.0))
        lost.append(s.lost)
        fees.append(s.fees)
        paid.append(s.paid)
        if s.first_pay:
            fp += 1
            fpk.append(s.first_pay[0])
    n = len(IS)
    mon = np.array(mon)
    cell = {"pass_pct": round(100 * pas / n, 1) if not sf else None, "days_pass": int(np.median(dpass)) if dpass else None,
            "blow_pct": round(100 * dead / n, 1) if not sf else None, "funded_lost_per_slot": round(float(np.mean(lost)), 3),
            "first_payout_pct": round(100 * fp / n, 1), "days_first_payout": int(np.median(fpk)) if fpk else None,
            # F25 starts funded: its original $63 eval is counted in the ratio (reporting only, not a gate)
            "pay_per_fee": round(float(np.mean(paid)) / (float(np.mean(fees)) + (63.0 if sf else 0.0)), 2),
            "fees_slot": round(float(np.mean(fees)), 1), "usd_month": round(float(mon.mean()))}
    return cell, mon, np.array(lost, float)


def mc_fleet(days, IS, v):
    cap = {"D500": 500.0, "D1000": 1000.0, "D1500": 1500.0}.get(v)
    V = vparams("LIVE")
    mon, lost, deaths, fees, paid = [], [], [], [], []
    for idx in IS:
        slots = [Slot(a, b, sf, V) for a, b, sf in FLEET_SLOTS]
        for k, i in enumerate(idx):
            run_day(slots, days[i], k // 5, k + 1, cap=cap)
        mon.append(sum(s.paid - s.fees for s in slots) / (H_SLOT / 21.0))
        lost.append(sum(s.lost for s in slots))
        deaths.append(sum(s.deaths for s in slots))
        fees.append(sum(s.fees for s in slots))
        paid.append(sum(s.paid for s in slots))
    mon = np.array(mon)
    return {"usd_month": round(float(mon.mean())), "funded_lost_per_slot": round(float(np.mean(lost)), 3),
            "eval_deaths_per_slot": round(float(np.mean(deaths)), 3),
            "pay_per_fee": round(float(np.mean(paid)) / max(1e-9, float(np.mean(fees))), 2)}, mon, np.array(deaths, float)


def pdiff(a, b):
    d = a - b
    sd = d.std(ddof=1)
    if sd == 0:
        return {"diff": round(float(d.mean()), 1), "p": 1.0 if d.mean() <= 0 else 0.0}
    z = float(d.mean() / (sd / math.sqrt(len(d))))
    return {"diff": round(float(d.mean()), 1), "z": round(z, 2), "p": 0.5 * math.erfc(z / math.sqrt(2))}


def run_split(args):
    split, n, mae = args
    t, sess, medw = load(mae)
    a, z = SPLITS[split]
    days, ss = day_table(t, sess, a, z, medw)
    rng = np.random.default_rng(SEED)
    IE = [block_indices(H_EVAL, len(ss), rng, 5) for _ in range(n)]
    IS = [block_indices(H_SLOT, len(ss), rng, 5) for _ in range(n)]
    cells, mons, lost, walks = {}, {}, {}, {}
    vs = VARIANTS if mae else ["LIVE"]
    for v in vs:
        for key in ACCS:
            if not mae and key == "F25":
                continue
            c, m, l = mc_account(days, IE, IS, key, v)
            cells[f"{v}|{key}"], mons[(v, key)], lost[(v, key)] = c, m, l
            walks[f"{v}|{key}"] = walk(days, ss, key, v)
    fleet, fmon = {}, {}
    if mae:
        for v in FLEET:
            c, m, d = mc_fleet(days, IS, v)
            fleet[v], fmon[v] = c, m
    diff = {}
    for v in vs[1:]:
        for key in ACCS:
            diff[f"{v}|{key}"] = pdiff(mons[(v, key)], mons[("LIVE", key)])
    for v in FLEET[1:] if mae else []:
        diff[f"{v}|FLEET"] = pdiff(fmon[v], fmon["LIVE"])
    return split, {"sessions": len(ss), "cells": cells, "walk": walks, "fleet": fleet, "diff": diff}


# ------------------------------------------------------------------ January from today's balances
NOW = {"Zlarior B50": ("B50", dict(bal=1238.0, peak=2079.0, best=0.0)),
       "Zlarior 25K #2": ("B25", dict(bal=155.0, peak=882.0, best=0.0)),
       "Rapid EOD 25K": ("R25", dict(bal=238.0, peak=386.0, best=238.0)),
       "Rapid EOD 25K #2": ("R25", dict(bal=-114.0, peak=20.0, best=0.0))}


def run_jan(args):
    pool, n = args
    t, sess, medw = load(True)
    a, z = JAN_POOLS[pool]
    days, ss = day_table(t, sess, a, z, medw)
    rng = np.random.default_rng(SEED + 1)
    IJ = [block_indices(JAN_N, len(ss), rng, 5) for _ in range(n)]
    out = {}
    for v in VARIANTS:
        V = vparams(v)
        for name, (acc, st) in NOW.items():
            pas = bl = 0
            for idx in IJ:
                g = Gate()
                e = Eval(acc, V, g, bal=st["bal"], peak=st["peak"], best=st["best"], days=5)
                for k, i in enumerate(idx):
                    e.begin(k // 5)
                    for tr in days[i]:
                        e.book(tr, e.want(tr))
                    r = e.end()
                    if r == "pass":
                        pas += 1
                        break
                    if r in ("fail", "stuck"):
                        bl += 1
                        break
            out[f"{v}|{name}"] = {"p_pass": round(pas / n, 3), "p_blown": round(bl / n, 3)}
        r1 = bl = 0
        own = []
        for idx in IJ:
            g = Gate()
            f = Funded(ES.ACCTS["B25"], V, g, "B25")
            f.bal, f.peak, f.k, f.first_k = 429.18, 882.96, 30, 1
            f.cyc_pnl, f.cyc_best, f.cyc_days, f.since = 429.18, 676.1, 20, 429.18
            got = 0.0
            for k, i in enumerate(idx):
                f.begin(k // 5)
                for tr in days[i]:
                    if tr[0] == "atlas":
                        f.book(tr, f.want(tr))
                ev, x = f.end()
                got += x
                if ev is None and f.bal - min(f.peak - 1000, 100.0) < 100:
                    ev = "lost"
                if ev == "lost":
                    bl += 1
                    break
            r1 += f.npay >= 1
            own.append(got)
        out[f"{v}|ATLAS funded"] = {"p_first_payout": round(r1 / n, 3), "p_blown": round(bl / n, 3), "owner_usd": round(float(np.mean(own)))}
    return pool, out


def holm(ps):
    order = sorted(ps, key=lambda k: ps[k])
    m, out, run = len(order), {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, ps[k] * (m - i)))
        out[k] = run
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--repro", action="store_true", help="LIVE without the open-loss check (d-risk reproduction) only")
    a = ap.parse_args()
    t0 = time.time()
    if a.repro:
        with Pool(3) as p:
            R = dict(p.map(run_split, [(s, a.n, False) for s in SPLITS]))
        for s in SPLITS:
            print(s, {k: (c["pass_pct"], c["blow_pct"], c["usd_month"], c["first_payout_pct"]) for k, c in R[s]["cells"].items()})
        return
    with Pool(4) as p:
        jr = p.map_async(run_jan, [(pl, a.n) for pl in JAN_POOLS])
        R = dict(p.map(run_split, [(s, a.n, True) for s in SPLITS]))
        J = dict(jr.get())
    keys = list(R["2026H1"]["diff"])
    ps = {k: max(R[s]["diff"][k]["p"] for s in SPLITS) for k in keys}
    hp = holm(ps)
    verdict = {}
    for k in keys:
        v, acc = k.split("|")
        up = all(R[s]["diff"][k]["diff"] > 0 for s in SPLITS)
        if acc == "FLEET":
            safe = all(R[s]["fleet"][v]["funded_lost_per_slot"] <= R[s]["fleet"]["LIVE"]["funded_lost_per_slot"] + 0.02 and
                       R[s]["fleet"][v]["eval_deaths_per_slot"] <= R[s]["fleet"]["LIVE"]["eval_deaths_per_slot"] + 0.02 for s in SPLITS)
        elif acc == "F25":
            safe = all(R[s]["cells"][k]["funded_lost_per_slot"] <= R[s]["cells"][f"LIVE|{acc}"]["funded_lost_per_slot"] + 0.02
                       for s in SPLITS)
        else:
            safe = all(R[s]["cells"][k]["blow_pct"] <= R[s]["cells"][f"LIVE|{acc}"]["blow_pct"] + 0.5 for s in SPLITS)
        verdict[k] = {"higher_all_3": up, "better_2026_both": all(R[s]["diff"][k]["diff"] > 0 for s in ("2026H1", "2026H2")),
                      "better_2021_25": R["2021-25"]["diff"][k]["diff"] > 0, "holm_p": hp[k], "safe": safe,
                      "card": bool(up and hp[k] < 0.05 and safe)}
    out = {"made": "2026-12-23", "prereg": "7c0cea16", "n": a.n, "seed": SEED, "splits": SPLITS, "results": R, "jan": J,
           "verdict": verdict, "secs": round(time.time() - t0)}
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    print("done", round(time.time() - t0), "s; cards:", [k for k, x in verdict.items() if x["card"]])


if __name__ == "__main__":
    main()
