"""AEGIS fleet simulator (night 2026-12-10). Design, pre-registered and committed first: research/aegis/fleet/PREREG.md.
PAPER RESEARCH ONLY: reads stored trades, changes nothing live (no live_model*.json, no engine/ file, no orders).

All 5 MFFU accounts stepped TRADE BY TRADE on the same market path, so a fleet rule sees every account's size for one signal
before any account books it (fleet risk caps, max N accounts per signal, staggering, half size on low-room evals).
Cash = payouts to the owner after MFFU's split, net of the eval fees of re-bought accounts.

    python -X utf8 research/aegis/fleet/fleet_sim.py [--n 1000] [--jobs 4]   -> research/aegis/fleet/results.json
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

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
for p in (ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "money")):
    if p not in sys.path:
        sys.path.insert(0, p)
import logging  # noqa: E402
logging.disable(logging.WARNING)
import account4_sim as A4  # noqa: E402
import atlas_risk as AR  # noqa: E402
import stack_one_account as SOA  # noqa: E402
import uprisk as U  # noqa: E402
from engine import sizing as SZ  # noqa: E402
from engine.lit import qty_for  # noqa: E402

OUT = os.path.join(HERE, "results.json")
PV, COMM, SLIP = 2.0, 1.90, 0.25
PRICE = {"b50": 91.80, "b25": 63.00, "r25": 97.20}          # the owner's real prices (CLAUDE.md / ACCOUNT_RULES)
PLAN = {"b50": "mffu_builder_50k", "b25": "mffu_builder_25k", "r25": "mffu_rapid_eod_25k"}
SPANS = ("H1", "H2", "REF")
GAP = 2                                                      # pass -> funded account trading 2 sessions later
SLOTS = ("Z50", "A25", "Z25", "R1", "R2")
EVAL_SLOTS = ("Z50", "Z25", "R1", "R2")
POLICIES = ("P0", "CA300", "CA500", "CX300", "CX500", "N1", "N2", "N3", "STAG", "H500", "H800")
POSTHOC = ("CP500",)        # added AFTER the scored run (labelled post-hoc, never counted by the decision rules)
ATLAS_Z = {"ATLAS": {"usd": 250.0, "f": 0.3}}                # the Rapid ATLAS lane ($250 / 30% of the room)
KNOB = {"first_in": True, "atlas_eval": "lit"}               # parity check only: research/onebook B08 sizing ("stack"), no first_in


def loss1(t):
    """A full stop-out of 1 micro: stop + 1 tick, $1.90 round trip (the fleet cap's $ risk unit)."""
    return (float(t["risk"]) + SLIP) * PV + COMM


# ================================================================================================ rules + trades
_R = {}


def rules(kind):
    if kind not in _R:
        E, F = A4.rules(PLAN[kind])
        big = kind == "b50"
        soft = 1000.0 if big else 500.0
        E = {**E, "stuck": 200.0 if big else 100.0}
        ec = A4.ecfg({**E, "dll": min(E["dll"], soft)})
        ec["two_week"]["acct"]["dll"] = min(E["dll"], soft)
        ec["_dll"] = min(E["dll"], soft)
        F = {**F, "dll": min(F["dll"], soft), "stuck": 200.0 if big else 100.0}
        if kind == "r25":
            F["cycle_min"], F["keep"] = 250.0, 500.0
        else:
            F["cycle_min"], F["keep"] = float(F["pay_min"]), 0.0
        _R[kind] = {"E": E, "F": F, "ec": ec, "sub": {k: v for k, v in ec.items() if not k.startswith("_")},
                    "fcfg": dict(U.UP50 if big else U.UP25)}
    return _R[kind]


_D = {}


def load():
    if not _D:
        A4.apply_costs()
        AR.rapid_patch(AR.T_costs())
        D = SOA.data()
        S = D["S"]
        base, news = [], []
        for i, d in enumerate(S):
            ts = list(D["LIT"][i]) + [t for t in D["OTHER"].get(d, ()) if t["strat"] == "ATLAS"]
            ts.sort(key=lambda t: (t["entry_t"], 0 if t["strat"] == "LIT" else 1))
            base.append(ts)
            news.append({(t["strat"], t["entry_t"]): t for t in SOA.news_rule(ts)})
        import datetime as _dt
        from zoneinfo import ZoneInfo
        et = ZoneInfo("America/New_York")
        mid = [int(_dt.datetime.fromisoformat(d).replace(tzinfo=et).timestamp()) for d in S]
        _D.update(S=S, base=base, news=news, mid=mid)
    return _D


def session(item):
    """A session's trades + its Rapid-funded news versions. item = a session index, or (LIT session, ATLAS session) for the
    STRESS market (PREREG addendum A): ATLAS's trades of the second session moved to the first one's date, same ET clock."""
    D = load()
    if not isinstance(item, tuple):
        return D["base"][item], D["news"][item]
    li, ai = item
    sh = D["mid"][li] - D["mid"][ai]
    lit = [t for t in D["base"][li] if t["strat"] == "LIT"]
    atl = [{**t, "entry_t": t["entry_t"] + sh, "exit_t": t["exit_t"] + sh} for t in D["base"][ai] if t["strat"] == "ATLAS"]
    ts = sorted(lit + atl, key=lambda t: (t["entry_t"], 0 if t["strat"] == "LIT" else 1))
    nm = {k: v for k, v in D["news"][li].items() if k[0] == "LIT"}
    for (st, e), v in D["news"][ai].items():
        if st == "ATLAS":
            nm[(st, e + sh)] = {**v, "entry_t": v["entry_t"] + sh, "exit_t": v["exit_t"] + sh}
    return ts, nm


# ================================================================================================ one account
class Acct:
    def __init__(self, slot, kind, stage, book=("LIT", "ATLAS"), fp=None):
        self.slot, self.kind, self.stage, self.book = slot, kind, stage, tuple(book)
        R = rules(kind)
        self.R = R
        self.E, self.F = R["E"], R["F"]
        m = self.E if stage == "eval" else self.F
        self.mll, self.lock, self.maxq = m["mll"], m["lock"], int(m["maxq"])
        self.dll = R["ec"]["_dll"] if stage == "eval" else self.F["dll"]
        self.stuck = m["stuck"]
        if stage == "eval" and kind == "b25" and tuple(book) == ("ATLAS",):
            self.stuck = 200.0   # wave 12-26 (s-own): the live line for an ATLAS-only 25K eval; under it every ATLAS trade is refused, so it is lost, not "still going"
        self.bal, self.peak, self.floor = 0.0, 0.0, -self.mll
        self.s, self.dtr, self.best, self.wk = 0, 0, 0.0, {}
        self.cyc, self.cyc_start, self.npays, self.streak = [], 0.0, 0, 0
        self.fp = fp                                         # Builder first-payout line above the buffer ($250 = $1,350 on a 25K)
        self.wait = 0
        self.dead = None
        self.new_day()

    def new_day(self):
        self.cum, self.traded, self.busy = 0.0, False, 0

    @property
    def rapid(self):
        return self.kind == "r25"

    def room(self):
        return self.bal + self.cum - self.floor

    # ---------------------------------------------------------------- size
    def want(self, t):
        if self.dead or self.wait > 0 or t["strat"] not in self.book or (KNOB["first_in"] and t["entry_t"] < self.busy):
            return 0
        if self.cum <= -self.dll:
            return 0
        room = self.room()
        if room <= 0:
            return 0
        if self.stage == "eval":
            return self._want_eval(t, room)
        return self._want_funded(t, room)

    def _lit_eval_q(self, t, room):
        m0 = qty_for(t["risk"])
        if not m0:
            return 0
        st = {"profit": self.bal, "cum": self.cum, "room": room, "session": self.s, "n_today": 0,
              "wk_pnl": self.wk.get(self.s // 5, 0.0), "days_traded": self.dtr}
        q = SZ.lit_qty(m0, {"risk_pts": t["risk"], "tgt_pts": t["tgt"], "size_mult": 1.0}, self.R["sub"], room=room, state=st,
                       learning=None, max_micros=self.maxq)["qty"]
        return min(int(q or 0), self.maxq)

    def _dll_guard(self, q, t):
        if q <= 0:
            return 0
        l1 = (t["risk"] + SZ.TW_DLL_SLIP) * SZ.TW_PV + SZ.TW_COMM
        return min(q, int(max(0.0, self.dll + self.cum) / l1 + 1e-9))

    def _want_eval(self, t, room):
        if t["strat"] == "LIT":
            q = self._lit_eval_q(t, room)
        elif not self.rapid and KNOB["atlas_eval"] == "stack":   # parity: onebook B08 (ATLAS lane $250 / $125 x 0.5, f 0.15)
            u = 250.0 if self.kind == "b50" else 125.0
            q = SOA.stack_q(t, {"ATLAS": {"usd": u, "f": 0.15}}, room, self.cum, self.maxq, min(self.dll, 1000.0))
        elif not self.rapid:                                 # combo50k / combo25: account_b need size x 0.5 in the eval
            if room < 200.0:
                return 0
            q0 = self._lit_eval_q(t, room)
            q = max(1, int(math.floor(q0 * 0.5))) if q0 > 0 else 0
            q = self._dll_guard(q, t)
        else:
            q = SOA.stack_q(t, ATLAS_Z, room, self.cum, self.maxq, min(self.dll, 1000.0))
        if self.E.get("cons"):
            q = SOA.cons_cap(q, t, self.E["cons"], self.E["tgt"], self.cum)
        return max(0, int(q))

    def _want_funded(self, t, room):
        F = self.F
        if t["strat"] == "ATLAS" and self.rapid:
            return SOA.stack_q(t, ATLAS_Z, room, self.cum, self.maxq, min(self.dll, 1000.0))
        cap = F["cap1"] if F["cap1"] < 1e8 else 1e9
        A = {"mll": F["mll"], "lock": F["lock"], "dll": self.dll, "buffer": F["buffer"], "pay_min": F["pay_min"], "pay_max": cap,
             "split": F["split"], "cons": F["cons"] or 0.5, "cycle_days": 0, "first_wait": 0, "max_payouts": F["max_payouts"],
             "max_micros": self.maxq, "scale": 1.0}
        st = {"room": round(room, 2), "cum": self.cum, "locked": self.floor >= F["lock"] - 1e-9, "bal": self.bal,
              "cycle_start_bal": round(self.cyc_start, 2), "cycle_prev": round(sum(self.cyc), 2),
              "best_prev": round(max(self.cyc), 2) if self.cyc else 0.0, "cycle_days_prev": len(self.cyc), "payouts_n": self.npays,
              "cycle_target": round(max(0.0, F["buffer"] + min(cap, 2000.0) - self.cyc_start), 2)}
        if t["strat"] == "LIT":
            return min(int(SZ.funded_qty(t, st, self.R["fcfg"], acct=A) or 0), self.maxq)
        if room < 100.0:                                     # account B: no ATLAS entry under $100 of funded room
            return 0
        c = {**self.R["fcfg"], "pct": min(float(self.R["fcfg"].get("pct") or 0.6), 0.4)}   # account_b FUNDED_ON pct 0.4
        q = min(int(SZ.funded_qty(t, st, c, acct=A) or 0), self.maxq)
        if self.streak >= 2:                                 # FUNDED_ON streak_shrink 2: 1 micro until a winner
            q = min(q, 1)
        return self._dll_guard(q, t)

    # ---------------------------------------------------------------- book one trade
    def book_trade(self, t, q):
        pnl = t["pts"] * PV * q - COMM * q
        low = min(0.0, t["w1"] * PV * q - COMM * q, pnl)
        if self.cum + low <= -self.dll:                     # the soft daily loss: flattened there
            pnl = -self.dll - self.cum - SLIP * PV * q
            low = pnl
        self.traded = True
        if self.bal + self.cum + low <= self.floor:        # open losses count: the floor is hit intraday
            loss = self.floor - (self.bal + self.cum)
            self.cum += loss
            self.dead = "fail" if self.stage == "eval" else "lost"
            return loss
        self.cum += pnl
        self.busy = int(t["exit_t"])
        if t["strat"] == "ATLAS" and self.stage == "funded" and not self.rapid:
            self.streak = self.streak + 1 if pnl < 0 else 0
        return pnl

    # ---------------------------------------------------------------- end of the session
    def end_day(self):
        """-> None | 'pass' | 'fail' | 'stuck' | 'lost' | ('paid', $ to the owner, closed?)"""
        if self.wait > 0:
            self.wait -= 1
            self.new_day()
            return None
        self.s += 1
        cum = self.cum
        self.bal += cum
        self.wk[(self.s - 1) // 5] = self.wk.get((self.s - 1) // 5, 0.0) + cum
        if self.traded:
            self.dtr += 1
            self.best = max(self.best, cum)
            if self.stage == "funded" and abs(cum) > 1e-9:
                self.cyc.append(round(cum, 2))
        self.new_day()
        if self.dead:
            return self.dead
        if self.bal <= self.floor:
            self.dead = "fail" if self.stage == "eval" else "lost"
            return self.dead
        self.peak = max(self.peak, self.bal)
        self.floor = min(max(self.floor, self.peak - self.mll), self.lock)
        if self.stage == "eval":
            E = self.E
            cons_ok = not E.get("cons") or E["cons"] >= 1.0 or self.best <= E["cons"] * self.bal + 1e-9
            if self.bal >= E["tgt"] and self.dtr >= E.get("min_days", 1) and cons_ok:
                return "pass"
            if self.bal - self.floor < self.stuck:
                self.dead = "stuck"
                return "stuck"
            return None
        if self.bal - self.floor < self.stuck:
            self.dead = "lost"
            return "lost"
        return self.payout()

    def payout(self):
        F = self.F
        above, cprof = self.bal - F["buffer"] - F["keep"], self.bal - self.cyc_start
        if self.rapid:
            if above >= F["pay_min"] and cprof >= F["cycle_min"] and cprof > 0:
                amt = round(above, 2)
                self.bal -= amt
                self.cyc, self.cyc_start = [], self.bal
                self.npays += 1
                return ("paid", amt * F["split"], False, amt)
            return None
        cap = F["cap1"]
        line = (self.fp if (self.npays == 0 and self.fp is not None) else cap)
        best = max([x for x in self.cyc if x > 0], default=0.0)
        ok = (above >= max(line, F["pay_min"]) - 1e-9 and cprof >= F["cycle_min"] and len(self.cyc) >= F["cycle_days"]
              and best <= F["cons"] * cprof + 1e-9)
        if not ok:
            return None
        amt = round(min(cap, above), 2)
        self.bal -= amt
        self.cyc, self.cyc_start = [], self.bal
        self.npays += 1
        closed = self.npays >= 4                             # the bot's plan: never payout #5 (live move, every sim sleeps)
        return ("paid", amt * F["split"], closed, amt)


# ================================================================================================ the fleet
START = {"src": "est"}       # "est" = round 1 (PREREG start table, estimates); "pc" = addendum B1 (the PC status feed, Dec 9-10 ET)


def start_fleet(fp=250.0):
    """Dec 10 2026. Balances = profit vs the account start. START["src"] picks round 1's estimates or addendum B1's PC numbers."""
    if START["src"] == "pc":
        return start_fleet_pc(fp)
    z50 = Acct("Z50", "b50", "eval")
    z50.bal, z50.peak, z50.floor, z50.s, z50.dtr, z50.best = 1565.0, 2079.0, 79.0, 39, 22, 600.0
    a25 = Acct("A25", "b25", "funded", book=("ATLAS",), fp=fp)
    a25.bal, a25.peak, a25.floor, a25.s, a25.dtr = 635.0, 883.0, -117.0, 15, 12
    a25.cyc, a25.cyc_start = [304.0, 331.0], 0.0
    z25 = Acct("Z25", "b25", "eval")
    z25.bal, z25.peak, z25.floor, z25.s, z25.dtr, z25.best = 454.0, 882.0, -118.0, 14, 8, 400.0
    r1 = Acct("R1", "r25", "eval")
    r1.bal, r1.peak, r1.floor, r1.s, r1.dtr, r1.best = 256.0, 369.0, -631.0, 14, 8, 304.0
    r2 = Acct("R2", "r25", "eval")
    r2.bal, r2.peak, r2.floor, r2.s, r2.dtr, r2.best = -108.0, 0.0, -1000.0, 5, 3, 0.0
    return {"Z50": z50, "A25": a25, "Z25": z25, "R1": r1, "R2": r2}


def start_fleet_pc(fp=250.0):
    """PREREG addendum B1: NinjaTrader balance + floor (50K, ATLAS 25K); 25K #2 / Rapids: balance + the PC's day-by-day P&L
    (peak = highest end-of-day balance in its record, floor = peak - $1,000). A25's cycle: best day $676 over 7 days (the PC's
    payout tracker), the other days lumped so the cycle sums to the balance."""
    z50 = Acct("Z50", "b50", "eval")
    z50.bal, z50.peak, z50.floor, z50.s, z50.dtr, z50.best = 1564.94, 2079.10, 79.10, 39, 22, 1014.0
    a25 = Acct("A25", "b25", "funded", book=("ATLAS",), fp=fp)
    a25.bal, a25.peak, a25.floor, a25.s, a25.dtr = 635.32, 882.96, -117.04, 18, 7
    a25.cyc, a25.cyc_start = [676.0, -40.68], 0.0
    z25 = Acct("Z25", "b25", "eval")
    z25.bal, z25.peak, z25.floor, z25.s, z25.dtr, z25.best = 454.20, 914.0, -86.0, 15, 6, 338.0
    r1 = Acct("R1", "r25", "eval")
    r1.bal, r1.peak, r1.floor, r1.s, r1.dtr, r1.best = 255.96, 376.0, -624.0, 13, 6, 338.0
    r2 = Acct("R2", "r25", "eval")
    r2.bal, r2.peak, r2.floor, r2.s, r2.dtr, r2.best = -108.26, 12.0, -988.0, 4, 2, 20.0
    return {"Z50": z50, "A25": a25, "Z25": z25, "R1": r1, "R2": r2}


SLOT_KIND = {"Z50": "b50", "A25": "b25", "Z25": "b25", "R1": "r25", "R2": "r25"}


def apply_policy(pol, sig, wants, ctx):
    """wants = [(acct, q)] for one signal (q > 0). -> {slot: q'}."""
    out = {a.slot: q for a, q in wants}
    if pol == "P0" or not wants:
        return out
    atlas = sig["strat"] == "ATLAS"
    if pol in ("CA300", "CA500", "CX300", "CX500"):
        if pol.startswith("CA") and not atlas:
            return out
        cap = float(pol[2:])
        tot = sum(q * loss1(sig) for _, q in wants)
        if tot > cap:
            f = cap / tot
            out = {a.slot: int(math.floor(q * f + 1e-9)) for a, q in wants}
        return out
    if pol in ("N1", "N2", "N3"):
        if not atlas:
            return out
        n = int(pol[1])
        fund = sorted((x for x in wants if x[0].stage == "funded"), key=lambda x: (x[0].slot != "A25", -x[0].room()))
        evs = sorted((x for x in wants if x[0].stage != "funded"), key=lambda x: -x[0].room())
        keep = {a.slot for a, _ in (fund + evs)[:n]}
        return {s: (q if s in keep else 0) for s, q in out.items()}
    if pol == "STAG":
        if not atlas:
            return out
        k = ctx["atlas_k"]
        grp = {"A25"} | ({"Z50", "R1"} if k % 2 == 0 else {"Z25", "R2"})
        return {s: (q if s in grp else 0) for s, q in out.items()}
    if pol in WARN:
        return apply_policy("N1" if ctx.get("alarm") else "P0", sig, wants, ctx)
    if pol in ("AF", "A0"):                                  # addendum A: ATLAS only on funded accounts / ATLAS off
        if not atlas:
            return out
        return {a.slot: (q if (pol == "AF" and a.stage == "funded") else 0) for a, q in wants}
    if pol == "CP500":                                       # post-hoc: $500 per ATLAS signal, filled in priority order
        if not atlas:
            return out
        fund = sorted((x for x in wants if x[0].stage == "funded"), key=lambda x: (x[0].slot != "A25", -x[0].room()))
        evs = sorted((x for x in wants if x[0].stage != "funded"), key=lambda x: -x[0].room())
        left, u1 = 500.0, loss1(sig)
        for a, q in fund + evs:
            take = max(0, min(q, int(math.floor(left / u1 + 1e-9))))
            out[a.slot] = take
            left -= take * u1
        return out
    if pol in ("H500", "H800"):
        x = float(pol[1:])
        return {a.slot: (max(1, q // 2) if (a.stage == "eval" and a.room() < x and q > 0) else q) for a, q in wants}
    raise ValueError(pol)


# ================================================================================================ holiday overlay (addendum B2)
HOL_START = "2026-12-10"
HOL_M1_END = "2027-01-08"
HOL_WIN = ("12-15", "01-05")
_CAL = {}


def calendar(horizon):
    """Trading dates from Thu Dec 10 2026 (weekdays; the bot's CME calendar's closed dates skipped) -> [(date str, early-close minute)]."""
    if horizon not in _CAL:
        import datetime as _dt
        from engine import cme_calendar as CC
        d, out = _dt.date.fromisoformat(HOL_START), []
        while len(out) < horizon:
            if d.weekday() < 5 and not CC.full_closure(d):
                out.append((d.isoformat(), CC.early_close(d)))
            d += _dt.timedelta(days=1)
        _CAL[horizon] = out
    return _CAL[horizon]


def in_hol_window(day):
    md = day[5:]
    return md >= HOL_WIN[0] or md <= HOL_WIN[1]


def hol_pool():
    """2021-25 sessions dated Dec 15 - Jan 5 (the only holiday-window sample in the data)."""
    D = load()
    lo, hi = U.span_ix(D["S"], "REF")
    return [i for i in range(lo, hi) if in_hol_window(D["S"][i])]


def _cut(t, mid, halt):
    """Early close: no entry from 15 min before the halt; a trade still open 5 min before it is booked at 0 points."""
    if (t["entry_t"] - mid) / 60.0 >= halt - 15:
        return None
    if (t["exit_t"] - mid) / 60.0 > halt - 5:
        return {**t, "pts": 0.0, "exit_t": int(mid + (halt - 5) * 60)}
    return t


def hol_session(si, k, hol, rng, pool):
    """addendum B2: the session's trades with the calendar (and for HOL-B the holiday-window swap) applied."""
    if hol is None or isinstance(si, tuple):
        return session(si)
    cal = calendar(252)
    day, halt = cal[k] if k < len(cal) else (None, None)
    if hol == "B" and day and in_hol_window(day):
        si = pool[int(rng.integers(len(pool)))]
    ts, nm = session(si)
    if not halt:
        return ts, nm
    mid = load()["mid"][si]
    ts2 = [x for x in (_cut(t, mid, halt) for t in ts) if x is not None]
    nm2 = {}
    for key, v in nm.items():
        c = _cut(v, mid, halt)
        if c is not None:
            nm2[key] = c
    return ts2, nm2


def run_path(seq, pol="P0", fp=250.0, horizon=126, hol=None):
    """hol = None | ("A" | "B", seed): addendum B2's calendar overlay (dates from Dec 10 2026)."""
    A = start_fleet(fp)
    ctx = {"atlas_k": 0}
    rng = np.random.default_rng(hol[1]) if hol else None
    pool = hol_pool() if hol and hol[0] == "B" else None
    hv = hol[0] if hol else None
    res = {"pass": {}, "fail": {}, "blow": [], "cash": [], "fees": [], "worst_day": 0.0, "worst_sig": 0.0,
           "a25_first": None, "a25_first_amt": None, "a25_lost_before_first": False, "slot_cash": {s: 0.0 for s in SLOTS},
           "first_eval": {s: True for s in EVAL_SLOTS}, "atlas_sigs": 0, "atlas_taken": 0, "risk": [],
           "m1_k": sum(1 for d, _ in calendar(horizon) if d <= HOL_M1_END) if hol else 21}
    first_a25 = True
    for k, si in enumerate(seq[:horizon]):
        lit_dir, lit_until = 0, 0
        ts_day, nm = hol_session(si, k, hv, rng, pool)
        for t in ts_day:
            if t["strat"] == "ATLAS" and lit_dir and t["dir"] != lit_dir and t["entry_t"] < lit_until:
                continue                                     # no hedging: ATLAS never opens against an open LIT position
            wants = []
            for a in A.values():
                tv = t
                if a.rapid and a.stage == "funded":
                    tv = nm.get((t["strat"], t["entry_t"]))
                    if tv is None:
                        continue
                q = a.want(tv)
                if q > 0:
                    wants.append((a, q))
            if t["strat"] == "ATLAS":
                res["atlas_sigs"] += 1
            if not wants:
                if t["strat"] == "ATLAS":
                    ctx["atlas_k"] += 1
                continue
            qs = apply_policy(pol, t, wants, ctx)
            if t["strat"] == "ATLAS":
                ctx["atlas_k"] += 1
            sig = 0.0
            took = False
            res["risk"].append((k, t["strat"], round(sum(max(0, qs.get(a.slot, 0)) for a, _ in wants) * loss1(t), 1),
                                sum(1 for a, _ in wants if qs.get(a.slot, 0) > 0)))
            for a, _ in wants:
                q = qs.get(a.slot, 0)
                if q <= 0:
                    continue
                tv = nm.get((t["strat"], t["entry_t"])) if (a.rapid and a.stage == "funded") else t
                sig += a.book_trade(tv, q)
                took = True
            if took and t["strat"] == "ATLAS":
                res["atlas_taken"] += 1
            if took and t["strat"] == "LIT":
                lit_dir, lit_until = t["dir"], int(t["exit_t"])
            res["worst_sig"] = min(res["worst_sig"], sig)
        if pol in WARN and not ctx.get("alarm"):
            ctx.setdefault("rs", []).extend(net_r(t) for t in ts_day if t["strat"] == "ATLAS")
            n_w, thr = WARN[pol]
            if len(ctx["rs"]) >= n_w and sum(ctx["rs"][-n_w:]) < thr:
                ctx["alarm"] = k + 1
        day = sum(a.cum for a in A.values())
        res["worst_day"] = min(res["worst_day"], day)
        for s in SLOTS:
            a = A[s]
            ev = a.end_day()
            if ev is None:
                continue
            if isinstance(ev, tuple):
                _, cash, closed, gross = ev
                res["cash"].append((k, cash))
                res["slot_cash"][s] += cash
                if s == "A25" and first_a25 and res["a25_first"] is None:
                    res["a25_first"], res["a25_first_amt"] = k + 1, gross
                if closed:
                    first_a25 = first_a25 and s != "A25"
                    A[s] = rebuy(s, fp, res, k)
                continue
            if ev == "pass":
                if s in res["first_eval"] and res["first_eval"][s]:
                    res["pass"][s] = k + 1
                    res["first_eval"][s] = False
                f = Acct(s, a.kind, "funded", fp=fp)
                f.wait = GAP
                A[s] = f
                continue
            # fail / stuck / lost
            res["blow"].append(k)
            if s in res["first_eval"] and res["first_eval"][s] and a.stage == "eval":
                res["fail"][s] = k + 1
                res["first_eval"][s] = False
            if s == "A25" and first_a25 and res["a25_first"] is None:
                res["a25_lost_before_first"] = True
            if s == "A25":
                first_a25 = False
            A[s] = rebuy(s, fp, res, k)
    res["alarm"] = ctx.get("alarm")
    return res


def rebuy(slot, fp, res, k):
    kind = SLOT_KIND[slot]
    res["fees"].append((k, PRICE[kind]))
    a = Acct(slot, kind, "eval", fp=fp)
    a.wait = 1
    return a


# ================================================================================================ stats
def summarize(rows, horizon=126):
    n = len(rows)
    mo = horizon / 21.0
    cash = np.array([sum(c for _, c in r["cash"]) for r in rows])
    fees = np.array([sum(f for _, f in r["fees"]) for r in rows])
    net = cash - fees
    cash2 = np.array([sum(c for k, c in r["cash"] if k < 42) - sum(f for k, f in r["fees"] if k < 42) for r in rows])
    m1 = np.array([sum(c for k, c in r["cash"] if k < r["m1_k"]) - sum(f for k, f in r["fees"] if k < r["m1_k"]) for r in rows])
    out = {"n": n, "cash_mo": round(float(cash.mean()) / mo), "fees_mo": round(float(fees.mean()) / mo, 1),
           "net_mo": round(float(net.mean()) / mo), "net_total": round(float(net.mean())),
           "net_p10": round(float(np.percentile(net, 10))), "net_p50": round(float(np.percentile(net, 50))),
           "p_net_below_0": round(100.0 * float(np.mean(net < 0)), 1), "net_2mo": round(float(cash2.mean())),
           "net_m1": round(float(m1.mean())), "net_m1_p10": round(float(np.percentile(m1, 10))), "m1_sessions": rows[0]["m1_k"] if rows else None,
           "cash_m1_any": round(100.0 * float(np.mean([any(k < r["m1_k"] for k, _ in r["cash"]) for r in rows])), 1),
           "worst_day_p5": round(float(np.percentile([r["worst_day"] for r in rows], 5))),
           "worst_day_min": round(float(min(r["worst_day"] for r in rows))),
           "worst_sig_p5": round(float(np.percentile([r["worst_sig"] for r in rows], 5))),
           "blow_mean": round(float(np.mean([len(r["blow"]) for r in rows])), 2),
           "blow_42": round(100.0 * float(np.mean([any(k < 42 for k in r["blow"]) for r in rows])), 1),
           "blow3_10": round(100.0 * float(np.mean([_cluster(r["blow"], 3, 10) for r in rows])), 1),
           "atlas_taken_pct": round(100.0 * sum(r["atlas_taken"] for r in rows) / max(1, sum(r["atlas_sigs"] for r in rows)), 1)}
    fc = [min([k for k, _ in r["cash"]], default=None) for r in rows]
    fcv = [x for x in fc if x is not None]
    out["first_cash_med"] = (float(np.median(fcv)) + 1) if fcv else None
    out["no_cash_42"] = round(100.0 * float(np.mean([(x is None or x >= 42) for x in fc])), 1)
    ev = {}
    for s in EVAL_SLOTS:
        ps = [r["pass"].get(s) for r in rows]
        fs = [r["fail"].get(s) for r in rows]
        pv = [p for p in ps if p]
        ev[s] = {"pass21": round(100.0 * sum(1 for p in ps if p and p <= 21) / n, 1),
                 "pass42": round(100.0 * sum(1 for p in ps if p and p <= 42) / n, 1),
                 "fail21": round(100.0 * sum(1 for f in fs if f and f <= 21) / n, 1),
                 "fail42": round(100.0 * sum(1 for f in fs if f and f <= 42) / n, 1),
                 "pass_6mo": round(100.0 * len(pv) / n, 1), "med_pass": float(np.median(pv)) if pv else None}
    out["evals"] = ev
    a1 = [r["a25_first"] for r in rows]
    a1v = [x for x in a1 if x]
    out["a25"] = {"first21": round(100.0 * sum(1 for x in a1 if x and x <= 21) / n, 1),
                  "first42": round(100.0 * sum(1 for x in a1 if x and x <= 42) / n, 1),
                  "first_med": float(np.median(a1v)) if a1v else None,
                  "first_amt_med": float(np.median([r["a25_first_amt"] for r in rows if r["a25_first_amt"]])) if a1v else None,
                  "lost_before_first": round(100.0 * float(np.mean([r["a25_lost_before_first"] for r in rows])), 1),
                  "slot_cash": round(float(np.mean([r["slot_cash"]["A25"] for r in rows]))),
                  "slot_cash_p10": round(float(np.percentile([r["slot_cash"]["A25"] for r in rows], 10)))}
    out["slot_cash"] = {s: round(float(np.mean([r["slot_cash"][s] for r in rows]))) for s in SLOTS}
    al = [r.get("alarm") for r in rows]
    if any(x is not None for x in al):
        av = [x for x in al if x]
        out["alarm"] = {"pct": round(100.0 * len(av) / n, 1), "med_session": float(np.median(av)) if av else None}
    rk = {}
    for st in ("LIT", "ATLAS"):
        for lab, lo, hi in (("m1", 0, 21), ("all", 0, 10 ** 6)):
            v = [x[2] for r in rows for x in r["risk"] if x[1] == st and lo <= x[0] < hi and x[2] > 0]
            na = [x[3] for r in rows for x in r["risk"] if x[1] == st and lo <= x[0] < hi and x[2] > 0]
            rk[f"{st}_{lab}"] = {"mean": round(float(np.mean(v))) if v else None, "p90": round(float(np.percentile(v, 90))) if v else None,
                                 "max": round(float(max(v))) if v else None, "accts": round(float(np.mean(na)), 2) if na else None}
    out["sig_risk"] = rk
    return out


def _cluster(ks, m, w):
    ks = sorted(ks)
    return any(ks[i + m - 1] - ks[i] < w for i in range(len(ks) - m + 1))


_PATHS = {}


def paths(span, n, horizon):
    key = (span, n, horizon)
    if key not in _PATHS:
        S = load()["S"]
        if span == "STRESS":
            L = U.mc_paths(S, "H2", n, length=horizon, seed=23)
            A = U.mc_paths(S, "REF", n, length=horizon, seed=29)
            _PATHS[key] = [list(zip(a, b)) for a, b in zip(L, A)]
        else:
            _PATHS[key] = U.mc_paths(S, span, n, length=horizon, seed=23)
    return _PATHS[key]


STRESS_POL = ("P0", "CA300", "CA500", "CX500", "N1", "N2", "STAG", "H800", "AF", "A0")
# post-hoc (after the addendum-A run, labelled): today's policy until the early-warning line fires on the shadow ATLAS stream
# (every ATLAS signal, taken or not, booked at the end of its session = completed trades only), then N1 for the rest of the path.
# Thresholds = early_warning()'s H1-calibrated lines (results_stress.json N20_fa10 / N40_fa10).
WARN = {"W20": (20, -9.44), "W40": (40, -1.58)}


def net_r(t):
    return (t["pts"] * PV - COMM) / loss1(t)


def early_warning(n=1000, horizon=126):
    """PREREG addendum A: rolling sum of net R over the last N ATLAS trades; threshold = the 5th percentile on 2026 H1 paths."""
    D = load()
    S = D["S"]

    def seqs(span, seed):
        out = []
        for p in U.mc_paths(S, span, n, length=horizon, seed=seed):
            r, kk = [], []
            for k, si in enumerate(p):
                for t in D["base"][si]:
                    if t["strat"] == "ATLAS":
                        r.append(net_r(t))
                        kk.append(k)
            out.append((np.array(r), kk))
        return out
    H1 = seqs("H1", 31)
    res = {}
    rules = []
    for N in (20, 40):
        sums = np.concatenate([np.convolve(r, np.ones(N), "valid") for r, _ in H1 if len(r) >= N])
        rules.append((f"N{N}", N, float(np.percentile(sums, 5)), "pre-registered: 5th percentile of all 20/40-trade sums on H1"))
        mins = [float(np.convolve(r, np.ones(N), "valid").min()) if len(r) >= N else 1e9 for r, _ in H1]
        rules.append((f"N{N}_fa10", N, float(np.percentile(mins, 10)),
                      "post-hoc (labelled): calibrated on H1 so at most 10% of 6-month H1 paths ever alarm"))
    for name, N, thr, how in rules:
        row = {"N": N, "threshold_R": round(thr, 2), "how": how}
        for span, seed, lab in (("H2", 23, "jul_oct_2026"), ("REF", 23, "y2021_25"), ("H1", 23, "jan_jun_2026")):
            hit_t, hit_s, nn = [], [], 0
            for r, kk in seqs(span, seed):
                nn += 1
                if len(r) < N:
                    continue
                cs = np.convolve(r, np.ones(N), "valid")
                w = np.where(cs < thr)[0]
                if len(w):
                    j = int(w[0]) + N - 1
                    hit_t.append(j + 1)
                    hit_s.append(kk[j] + 1)
            row[lab] = {"alarm_6mo_pct": round(100.0 * len(hit_t) / nn, 1),
                        "median_trades": float(np.median(hit_t)) if hit_t else None,
                        "median_sessions": float(np.median(hit_s)) if hit_s else None}
        res[name] = row
    allr = {sp: [net_r(t) for i, d in enumerate(S) for t in D["base"][i] if t["strat"] == "ATLAS" and
                 U.SPAN[sp][0] <= d <= U.SPAN[sp][1]] for sp in ("H1", "H2", "REF")}
    res["per_trade"] = {sp: {"n": len(v), "mean_R": round(float(np.mean(v)), 3),
                             "pf": round(float(sum(x for x in v if x > 0) / -sum(x for x in v if x < 0)), 2)} for sp, v in allr.items()}
    wk = {sp: (U.span_ix(S, sp)[1] - U.span_ix(S, sp)[0]) / 5.0 for sp in ("H1", "H2", "REF")}
    res["trades_per_week"] = {sp: round(len(allr[sp]) / wk[sp], 2) for sp in wk}
    return res


def job(args):
    pol, fp, span, n, horizon = args[:5]
    hol = args[5] if len(args) > 5 else None
    if len(args) > 6:
        START["src"] = args[6]
    P = paths(span, n, horizon)
    rows = [run_path(seq, pol, fp, horizon, (hol, 41 + i) if hol else None) for i, seq in enumerate(P)]
    return (pol, fp, span, horizon), summarize(rows, horizon)


def parity(n=1000):
    """A FRESH eval alone, 60 sessions, research/plans/rank.py's eval paths (seed 7) -> pass / fail % / median sessions, to set
    beside research/onebook/results.json (B03 Rapid, B08 Builders). Run with and without first_in (onebook has no first_in)."""
    S = load()["S"]
    base = load()["base"]
    out = {}
    for fi in (False, True):
        KNOB.update(first_in=fi, atlas_eval="stack")
        for kind in ("b50", "b25", "r25"):
            for sp in SPANS:
                res = []
                for seq in U.mc_paths(S, sp, n, length=60, seed=7):
                    a = Acct("X", kind, "eval")
                    o, used = "open", 60
                    for k, si in enumerate(seq):
                        for t in base[si]:
                            q = a.want(t)
                            if q > 0:
                                a.book_trade(t, q)
                        ev = a.end_day()
                        if ev:
                            o, used = ("pass" if ev == "pass" else "fail"), k + 1
                            break
                    res.append((o, used))
                pv = [u for o, u in res if o == "pass"]
                out[f"{kind}|first_in={fi}|{sp}"] = {"pass": round(100.0 * len(pv) / n, 1),
                                                     "fail": round(100.0 * sum(1 for o, _ in res if o == "fail") / n, 1),
                                                     "med_days": float(np.median(pv)) if pv else None}
    KNOB.update(first_in=True, atlas_eval="lit")
    return out


def grid():
    g = [(p, 250.0, 126) for p in POLICIES + POSTHOC]
    g += [("P0", 500.0, 126), ("P0", 1000.0, 126), ("P0", 250.0, 252), ("P0", 500.0, 252), ("P0", 1000.0, 252)]
    return g


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--parity", action="store_true")
    ap.add_argument("--stress", action="store_true")
    ap.add_argument("--warn", action="store_true")
    ap.add_argument("--start", default="est", choices=("est", "pc"))
    ap.add_argument("--hol", action="store_true")
    a = ap.parse_args(argv)
    START["src"] = a.start
    sfx = "_pc" if a.start == "pc" else ""
    if a.hol:
        t0 = time.time()
        load()
        G = [("P0", 250.0, sp, a.n, 126, h) for sp in SPANS for h in (None, "A", "B")]
        out = {}
        with Pool(a.jobs) as pool:
            for gi, ((pol, fp, span, hz), res) in zip(range(len(G)), pool.imap(job, G)):
                lab = G[gi][5] or "base"
                out.setdefault(lab, {})[span] = res
                print(f"HOL {lab:4s} {span:3s} month-1 net ${res['net_m1']} (p10 ${res['net_m1_p10']}, {res['m1_sessions']} sessions, "
                      f"any cash {res['cash_m1_any']}%) 6-mo net ${res['net_mo']}/mo blow42 {res['blow_42']}% [{time.time() - t0:.0f}s]", flush=True)
        json.dump({"n": a.n, "start": a.start, "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "rows": out},
                  open(os.path.join(HERE, f"results_hol{sfx}.json"), "w"), indent=1, default=float)
        return
    if a.warn:
        t0 = time.time()
        load()
        G = [(p, 250.0, sp, a.n, 126) for p in WARN for sp in SPANS + ("STRESS",)]
        out = {}
        with Pool(a.jobs) as pool:
            for (pol, fp, span, h), res in pool.imap_unordered(job, G):
                out.setdefault(f"{pol}|fp{int(fp)}|h{h}", {})[span] = res
                print(f"{pol:4s} {span:6s} net ${res['net_mo']}/mo p10 ${res['net_p10']} blow42 {res['blow_42']}% blow/6mo {res['blow_mean']} "
                      f"alarm {res.get('alarm')} [{time.time() - t0:.0f}s]", flush=True)
        json.dump({"n": a.n, "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "rows": out},
                  open(os.path.join(HERE, f"results_warn{sfx}.json"), "w"), indent=1, default=float)
        return
    if a.stress:
        t0 = time.time()
        load()
        G = [(p, 250.0, "STRESS", a.n, 126) for p in STRESS_POL] + [(p, 250.0, sp, a.n, 126) for p in ("AF", "A0") for sp in SPANS]
        out = {}
        with Pool(a.jobs) as pool:
            for (pol, fp, span, h), res in pool.imap_unordered(job, G):
                out.setdefault(f"{pol}|fp{int(fp)}|h{h}", {})[span] = res
                e = res["evals"]
                print(f"{pol:6s} {span:6s} net ${res['net_mo']}/mo cash ${res['cash_mo']} fees ${res['fees_mo']} p10 ${res['net_p10']} "
                      f"blow42 {res['blow_42']}% blow/6mo {res['blow_mean']} | Z50 {e['Z50']['pass42']}/{e['Z50']['fail42']} "
                      f"Z25 {e['Z25']['pass42']}/{e['Z25']['fail42']} R1 {e['R1']['pass42']}/{e['R1']['fail42']} "
                      f"R2 {e['R2']['pass42']}/{e['R2']['fail42']} | A25 lost<1st {res['a25']['lost_before_first']}% [{time.time() - t0:.0f}s]",
                      flush=True)
        ew = early_warning(a.n)
        print(json.dumps(ew, indent=1))
        json.dump({"n": a.n, "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "rows": out, "early_warning": ew},
                  open(os.path.join(HERE, f"results_stress{sfx}.json"), "w"), indent=1, default=float)
        return
    if a.parity:
        P = parity(a.n)
        for k, v in P.items():
            print(k, v)
        json.dump(P, open(os.path.join(HERE, "parity.json"), "w"), indent=1)
        return
    t0 = time.time()
    load()
    G = [(p, fp, sp, a.n, h) for (p, fp, h) in grid() for sp in SPANS if not a.only or p in a.only.split(",")]
    out = {}
    with Pool(a.jobs) as pool:
        for (pol, fp, span, h), res in pool.imap_unordered(job, G):
            key = f"{pol}|fp{int(fp)}|h{h}"
            out.setdefault(key, {})[span] = res
            e = res["evals"]
            print(f"{key:18s} {span:3s} net ${res['net_mo']}/mo (cash ${res['cash_mo']} fees ${res['fees_mo']}) p10 ${res['net_p10']} "
                  f"blow42 {res['blow_42']}% worstday p5 ${res['worst_day_p5']} | Z50 {e['Z50']['pass42']}/{e['Z50']['fail42']} "
                  f"Z25 {e['Z25']['pass42']}/{e['Z25']['fail42']} R1 {e['R1']['pass42']}/{e['R1']['fail42']} "
                  f"R2 {e['R2']['pass42']}/{e['R2']['fail42']} | A25 1st {res['a25']['first42']}% med {res['a25']['first_med']} "
                  f"lost<1st {res['a25']['lost_before_first']}% [{time.time() - t0:.0f}s]", flush=True)
    of = a.out if a.out != OUT or not sfx else os.path.join(HERE, f"results{sfx}.json")
    json.dump({"n": a.n, "start": a.start, "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "rows": out}, open(of, "w"),
              indent=1, default=float)


if __name__ == "__main__":
    main()
