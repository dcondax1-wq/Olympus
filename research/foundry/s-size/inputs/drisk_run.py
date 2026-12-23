"""d-risk run: the 10 pre-registered pro risk / trade-management rules vs LIVE through the MFFU accounts (PREREG.md 07b90fd0 +
addendum A eb079372). Paper research only; reads trades.csv.gz (build.py), writes results.json + RESULT tables. Changes nothing live.

    python -X utf8 research/discretion/d-risk/run.py [--n 2000]
Engine = research/atlassize/run.py's accounts (evalspeed ACCTS = mffu_rules.json numbers, E0 two_week room_f 0.4 + base-qty cap +
one-winner size-down, ATLAS x0.5 in the Builder evals, Rapid ATLAS lane, today's funded payout rules), plus a per-account rule gate.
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
SEED, H_EVAL, H_SLOT, GAP = 23, 60, 126, 5
ATLAS_GAP = ("2026-10-14", "2026-10-25")
SPLITS = {"2026H1": ("2026-01-01", "2026-06-30"), "2026H2": ("2026-07-01", "2026-12-22"), "2021-25": ("2021-10-18", "2025-12-31")}
ACCS = {"B50": "Builder 50K combo", "B25": "Builder 25K combo", "R25": "Rapid EOD 25K"}
RULES = ["LIVE", "DL1", "DL2", "MX1", "MX2", "WIN1", "HALF", "APLUS", "SCALE", "TIME", "VOL"]
EVAL_ATLAS_F = {"B50": 0.5, "B25": 0.5, "R25": 1.0}
RAPID_LANE, RAPID_F = 250.0, 0.3
WK_N, WK_M = 2, 0.5                      # live LIT wk_stop [2, 0.5] (addendum A2)


# ------------------------------------------------------------------ inputs
def load():
    t = pd.read_csv(os.path.join(HERE, "trades.csv.gz"))
    t = t[~((t.bot == "atlas") & (t.day >= ATLAS_GAP[0]) & (t.day <= ATLAS_GAP[1]))]
    sess = json.load(open(os.path.join(HERE, "build.json"), encoding="utf-8"))["sessions"]
    sess = sorted(set(sess) | set(t.day))
    t["su"] = t.risk_pts * PV + COMM
    h1 = t[(t.day >= "2026-01-01") & (t.day <= "2026-06-30")]
    medw = {b: float((h1[h1.bot == b].usd / h1[h1.bot == b].su)[lambda r: r > 0.3].median()) for b in ("lit", "atlas")}
    return t, sess, medw


def day_table(t, sess, a, z, medw, rule):
    """per session: list of trades in entry-time order: (bot, su, u1, qb, mw, m_static, R, lit_stop)."""
    ss = [d for d in sess if a <= d <= z]
    pos = {d: i for i, d in enumerate(ss)}
    out = [[] for _ in ss]
    col = {"SCALE": "usd_scale", "TIME": "usd_time"}.get(rule, "usd")
    for r in t.itertuples():
        i = pos.get(r.day)
        if i is None:
            continue
        u1 = float(getattr(r, col))
        su = float(r.su)
        m = 1.0
        if rule == "APLUS" and r.aplus:
            m = 1.5
        elif rule == "VOL":
            m = float(r.vix_m)
        ls = int(r.lit_stop) if col == "usd" else int(r.bot == "lit" and u1 / su < -0.5)
        out[i].append((r.bot, su, u1, int(r.qty_base), medw[r.bot], m, u1 / su, ls))
    week = [pd.Timestamp(d).isocalendar()[:2] for d in ss]
    return out, ss, week


# ------------------------------------------------------------------ the rule gate (one per account; state across days)
class Gate:
    def __init__(self, rule):
        self.rule = rule
        self.streak = 0                  # losses in a row (HALF)
        self.week, self.wk_stops = None, 0

    def new_day(self, week):
        if week != self.week:
            self.week, self.wk_stops = week, 0
        self.dr, self.n, self.won = 0.0, 0, False

    def allow(self):
        r = self.rule
        if r == "DL1" and self.dr <= -1.0:
            return False
        if r == "DL2" and self.dr <= -2.0:
            return False
        if r == "MX1" and self.n >= 1:
            return False
        if r == "MX2" and self.n >= 2:
            return False
        if r == "WIN1" and self.won:
            return False
        return True

    def mult(self, bot, m_static):
        m = m_static
        if self.rule == "HALF" and self.streak >= 2:
            m *= 0.5
        if bot == "lit" and self.wk_stops >= WK_N:
            m *= WK_M
        return m

    def done(self, bot, R, lit_stop):
        self.dr += R
        self.n += 1
        if R > 0.05:
            self.won, self.streak = True, 0
        elif R < -0.05:
            self.streak += 1
        if bot == "lit" and lit_stop:
            self.wk_stops += 1


# ------------------------------------------------------------------ accounts
class Eval:
    def __init__(self, acc, gate):
        self.A, self.acc, self.g = ES.ACCTS[acc], acc, gate
        self.f = EVAL_ATLAS_F[acc]
        self.bal = self.peak = self.best = 0.0
        self.k = self.days_traded = 0

    def step(self, trades, week, log=None):
        A, g = self.A, self.g
        g.new_day(week)
        floor = min(self.peak - A["mll"], 100.0)
        dp, traded = 0.0, False
        for bot, su, u1, qb, mw, ms, R, ls in trades:
            if not g.allow():
                break
            room = self.bal + dp - floor
            if room < 100:
                break
            if A["rapid"]:
                if dp >= A["day_cap"]:
                    break
                need = A["day_cap"] - dp
            else:
                need = A["target"] - (self.bal + dp)
                if need <= 0:
                    break
            m = g.mult(bot, ms)
            if A["rapid"] and bot == "atlas":
                risk = min(RAPID_LANE * m, RAPID_F * room, A["daily"] + dp)
                q = min(A["cap"], int(risk / su), int((room - 1) / su))
            else:
                mm = m * (self.f if (bot == "atlas" and not A["rapid"]) else 1.0)
                q = min(A["cap"], int(0.4 * room * mm / su), int((A["daily"] + dp) / su), int((room - 1) / su))
                q = min(q, max(1, int(qb * mm)))
            tg = mw * su
            if tg > 0 and q * tg >= need:
                q = min(q, math.ceil(need / tg - 1e-9))
            if q < 1:
                continue
            dp += q * u1
            traded = True
            g.done(bot, R, ls)
            if log is not None:
                log.append(q * u1)
            if dp <= -A["daily"]:
                break
        self.k += 1
        self.bal += dp
        self.days_traded += traded
        if traded:
            self.best = max(self.best, dp)
        if self.bal <= floor:
            return "fail"
        self.peak = max(self.peak, self.bal)
        floor = min(self.peak - A["mll"], 100.0)
        if self.bal >= A["target"]:
            if not A["rapid"] or (self.best <= 0.30 * self.bal and self.days_traded >= 4):
                return "pass"
        if self.bal - floor < 100:
            return "stuck"
        return None


class Funded(ES.Funded):
    """evalspeed Funded (today's funded payout rules) with the rule gate + multiplier in the sizing."""

    def __init__(self, A, gate):
        super().__init__(A)
        self.g = gate

    def step(self, trades, week, log=None):
        A, g = self.A, self.g
        g.new_day(week)
        floor = min(self.peak - A["mll"], 100.0)
        dp, traded = 0.0, False
        for bot, su, u1, qb, mw, ms, R, ls in trades:
            if not g.allow():
                break
            room = self.bal + dp - floor
            if room < 100:
                break
            m = g.mult(bot, ms)
            q = min(A["cap"], max(1, int(qb * m)), int(A["f_room"] * room * m / su), int(A["f_max"] * m / su),
                    int((A["daily"] + dp) / su), int((room - 1) / su))
            if q < 1:
                continue
            dp += q * u1
            traded = True
            g.done(bot, R, ls)
            if log is not None:
                log.append(q * u1)
            if dp <= -A["daily"]:
                break
        # the parent's end-of-day bookkeeping (payouts), fed with the day's $ through a one-trade stub
        return self._close(dp, traded)

    def _close(self, dp, traded):
        A = self.A
        floor = min(self.peak - A["mll"], 100.0)
        self.k += 1
        if traded and self.first_k is None:
            self.first_k = self.k
        self.bal += dp
        self.since += dp
        self.cyc_pnl += dp
        if traded:
            self.cyc_days += 1
            self.cyc_best = max(self.cyc_best, dp)
        if self.bal <= floor:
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
    """eval -> wait -> funded -> payouts / lost / grad -> rebuy at the owner's price (atlassize Slot + the gate)."""

    def __init__(self, acc, rule):
        self.acc, self.rule, self.A = acc, rule, ES.ACCTS[acc]
        self.g = Gate(rule)
        self.fees, self.paid, self.bought, self.deaths, self.npay, self.lost = self.A["fee1"], 0.0, 1, 0, 0, 0
        self.e, self.fu, self.wait = Eval(acc, self.g), None, 0
        self.first, self.first_pay = None, None

    def rebuy(self):
        self.fees += self.A["fee"]
        self.bought += 1
        self.e = Eval(self.acc, self.g)

    def step(self, k, trades, week, log=None):
        if self.e is not None:
            r = self.e.step(trades, week, log)
            if r == "pass":
                self.first = self.first or ("pass", k)
                self.e, self.wait = None, GAP
            elif r in ("fail", "stuck"):
                self.first = self.first or ("fail", k)
                self.deaths += 1
                self.rebuy()
            return
        if self.fu is None:
            self.wait -= 1
            if self.wait <= 0:
                self.fu = Funded(self.A, self.g)
            return
        ev, x = self.fu.step(trades, week, log)
        if x:
            self.paid += x
            self.npay += 1
            if self.first_pay is None:
                self.first_pay = (k, x)
        if ev is None and self.fu.bal - min(self.fu.peak - self.A["mll"], 100.0) < 100:
            ev = "lost"
        if ev in ("lost", "grad"):
            self.lost += ev == "lost"
            self.fu = None
            self.rebuy()


# ------------------------------------------------------------------ runs
def walk(days, ss, week, acc, rule):
    s, log = Slot(acc, rule), []
    for k, d in enumerate(days):
        s.step(k + 1, d, week[k], log)
    g = np.array(log) if log else np.zeros(1)
    e = np.concatenate([[0.0], np.cumsum(g)])
    months = len(ss) / 21.0
    return {"trades_week": round(len(log) / (len(ss) / 5.0), 2),
            "pf": round(float(g[g > 0].sum() / max(1e-9, -g[g < 0].sum())), 2),
            "net_traded": round(float(g.sum())), "net_cash": round(s.paid - s.fees), "usd_month": round((s.paid - s.fees) / months),
            "max_dd": round(float((np.maximum.accumulate(e) - e).max())), "evals_bought": s.bought, "eval_deaths": s.deaths,
            "payouts": s.npay}


def run_cell(args):
    split, n = args
    t, sess, medw = load()
    a, z = SPLITS[split]
    rng = np.random.default_rng(SEED)
    ss0 = [d for d in sess if a <= d <= z]
    IE = [block_indices(H_EVAL, len(ss0), rng, 5) for _ in range(n)]
    IS = [block_indices(H_SLOT, len(ss0), rng, 5) for _ in range(n)]
    res, net = {}, {}
    for rule in RULES:
        days, ss, week = day_table(t, sess, a, z, medw, rule)
        for acc in ACCS:
            w = walk(days, ss, week, acc, rule)
            pas, dead, dpass = 0, 0, []
            for idx in IE:
                s = Slot(acc, rule)
                for k, i in enumerate(idx):
                    s.step(k + 1, days[i], k // 5)
                    if s.first:
                        break
                if s.first and s.first[0] == "pass":
                    pas += 1
                    dpass.append(s.first[1])
                elif s.first:
                    dead += 1
            mon, lost, fp, fpk = [], [], 0, []
            for idx in IS:
                s = Slot(acc, rule)
                for k, i in enumerate(idx):
                    s.step(k + 1, days[i], k // 5)
                mon.append((s.paid - s.fees) / (H_SLOT / 21.0))
                lost.append(s.lost)
                if s.first_pay:
                    fp += 1
                    fpk.append(s.first_pay[0])
            mon = np.array(mon)
            net[(rule, acc)] = mon
            res[f"{rule}|{acc}"] = {"walk": w, "pass_pct": round(100 * pas / n, 1), "days_pass": int(np.median(dpass)) if dpass else None,
                                    "blow_pct": round(100 * dead / n, 1), "funded_lost_per_slot": round(float(np.mean(lost)), 2),
                                    "first_payout_pct": round(100 * fp / n, 1), "days_first_payout": int(np.median(fpk)) if fpk else None,
                                    "usd_month": round(float(mon.mean())), "evals_per_slot": None}
    diffs = {}
    for rule in RULES[1:]:
        for acc in ACCS:
            d = net[(rule, acc)] - net[("LIVE", acc)]
            se = float(d.std(ddof=1) / math.sqrt(len(d))) if d.std() > 0 else 0.0
            zz = float(d.mean() / se) if se > 0 else 0.0
            p = 0.5 * math.erfc(zz / math.sqrt(2))          # one-sided: rule > LIVE
            diffs[f"{rule}|{acc}"] = {"diff": round(float(d.mean()), 1), "z": round(zz, 2), "p": p}
    return split, {"sessions": len(ss0), "cells": res, "diff": diffs}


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
    n = ap.parse_args().n
    t0 = time.time()
    with Pool(3) as p:
        R = dict(p.map(run_cell, [(s, n) for s in SPLITS]))
    # verdict: rule beats LIVE on an account if $/month higher in all 3 splits with Holm p < 0.05 (min over... each split's
    # p enters the Holm family of 30 as the max p across the 3 splits = the intersection-union test), blow <= +3, pass >= -3
    ps = {k: max(R[s]["diff"][k]["p"] for s in SPLITS) for k in R["2026H1"]["diff"]}
    hp = holm(ps)
    verdict = {}
    for k in ps:
        rule, acc = k.split("|")
        up = all(R[s]["diff"][k]["diff"] > 0 for s in SPLITS)
        safe = all(R[s]["cells"][k]["blow_pct"] <= R[s]["cells"][f"LIVE|{acc}"]["blow_pct"] + 3 and
                   R[s]["cells"][k]["pass_pct"] >= R[s]["cells"][f"LIVE|{acc}"]["pass_pct"] - 3 for s in SPLITS)
        verdict[k] = {"higher_all_3": up, "holm_p": hp[k], "safe": safe, "beats_live": bool(up and hp[k] < 0.05 and safe),
                      "better_2026_both": all(R[s]["diff"][k]["diff"] > 0 for s in ("2026H1", "2026H2")),
                      "better_2021_25": R["2021-25"]["diff"][k]["diff"] > 0}
    out = {"made": "2026-12-23", "prereg": "07b90fd0 + addendum eb079372", "n": n, "seed": SEED, "splits": SPLITS, "results": R,
           "verdict": verdict, "secs": round(time.time() - t0)}
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    print("done", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
