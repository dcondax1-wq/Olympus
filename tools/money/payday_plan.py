"""PAYDAY PLAN (2026-11-20 night-payday; the owner: "We need these fundeds paying next month latest"). PAPER RESEARCH ONLY:
reads stored trades, writes research/lab/payday_plan.json (the Business > Goals page reads it via tools/money/goals_build.py)
and research/lab/payday_levers.json (Lab rows). Never trades, arms or edits a live file. Design fixed BEFORE the first run:
research/lab/payday_design_2026-11-20.md (8 levers, 2 loss cuts, the judge).

What it plays: tools/money/money_plan.py's seats (the live sizing code and MFFU rules as coded there) from the BOARD's numbers
(day-1218-moneylive: tools/money/acct_now.py = tools/board.gather, what `python tools/board.py read` shows: the PC live, else the
PC's last report, else the plan / owner-typed numbers, each run labelled with which and when; never a typed-in balance), every
account on the SAME Monte Carlo paths (5-session week blocks), from the first session after those numbers:
  Z50  Zlarior Builder 50K eval  its room, $ to pass and session count (sessions since its start, acct_now.EVAL_START)
  N25  Zlarior Builder 25K #2    the same (a fresh eval at its session count when the board lacks its room / $ to pass)
  A25  ATLAS Builder 25K FUNDED  its profit from $0 (MFFU shows profit as the balance) and the PC's room (the floor sits there)
  R25  Rapid EOD 25K (+ R2, the Rapid EOD 25K #2, when the PC has it)  $25,000 + session count: the seat takes no balance
Thanksgiving Thu Nov 26 = no session (the bot does not trade it); Fri Nov 27 counted as a normal session.
Per account: the first payout's date (median, 80% range p10-p90 over ALL paths), its $ to you (after MFFU's split), the
chance it pays by Dec 31 / Jan 15 / Jan 31, the chance the account is lost before it pays (a re-buy came first).

    python -X utf8 tools/money/payday_plan.py              # the board's numbers now, n = 1000 a market (~10-20 min)
    python -X utf8 tools/money/payday_plan.py --n 150      # quick
    python -X utf8 tools/money/payday_plan.py --only plan  # the plan only (no levers; the nightly step, ~1 min)
    python -X utf8 tools/money/payday_plan.py --asof 2026-12-07   # re-make an old run from its hand-typed board (ASOF)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import money_plan as MP  # noqa: E402

BL, U, np, SA = MP.BL, MP.U, MP.np, MP.SA
B25, R25, RLL, F25 = MP.B25, MP.R25, MP.RLL, MP.F25
ROOT = MP.ROOT
OUT = os.path.join(ROOT, "research", "lab", "payday_plan.json")
LAB = os.path.join(ROOT, "research", "lab", "payday_levers.json")
TODAY = START = None                            # day-1218-moneylive: the first session after the board's numbers (use())
CLOSED = {"2026-11-26"}                         # Thanksgiving: no session for the bot (13:00 halt)
LEN, MO = MP.LEN, MP.MO
SPANS = ("H2", "H1", "REF")
# day-1218-moneylive (the lead: the pages still played the 50K from Nov 17's hand-typed "$3,807 to pass, $1,025 of room" while the
# board said $1,544 / $1,377): every seat starts from the BOARD's numbers (tools/money/acct_now.py), set by use() on a run and on
# the first use by an importer (fleet_months, fleet_90day, payday_losses, atlas_risk: ensure()). None until then: never a typed board.
ZL = None          # Zlarior 50K eval {"room", "to_go", "session"} (acct_now.hole; GEv adds 1 before the first step)
N25 = None         # Zlarior 25K #2 eval, the same; None = the board lacks its room / $ to pass: a fresh eval at N25_S0
N25_S0 = None      # the 25K #2's sessions done (since its start, acct_now.EVAL_START)
A25_STATE = None   # ATLAS funded from $0 {"bal", "cyc", "peak", "room"} (acct_now.funded_state)
ASOF_LABEL = None  # where + when the numbers are from: "PC live" / "PC last report, Dec 17 7:56 PM ET" / the plan's
# --asof DAY: the hand-typed boards of two earlier runs, kept only to re-make those runs (dated; never a default).
# 2026-11-23 (night-payplan): Z50 $49,214, $3,786 to pass, $1,046 room, session 26; N25 $25,024, session 4; ATLAS funded +$401
# (days -$113, +$514; floor $24,401 = $1,000 room); Rapid EOD 25K $25,000, session 2 (no trade yet).
# 2026-12-07 (night-hygiene, from the PC post of Fri 2026-12-04 16:23 ET): Z50 $51,927, $1,073 to pass, $1,847 room; 25K #2 $25,697
# ($803 to pass; session count only, 12 done); ATLAS funded $867 from $0 (the cycle as ONE day of +$867); Rapid EOD 25K #1 $25,386 /
# #2 $25,019 (the R25 seat starts at $25,000: no balance input).
ASOF = {"2026-11-23": {"zl": {"room": 1045.7, "to_go": 3786.1, "session": 25}, "n25_s0": 3,
                       "a25": {"bal": 401.38, "cyc": [-113.0, 514.0], "peak": 401.38}},
        "2026-12-07": {"zl": {"room": 1847.0, "to_go": 1073.0, "session": 34}, "n25_s0": 12,
                       "a25": {"bal": 867.0, "cyc": [867.0], "peak": 867.0}}}
KEYS = ("Z50", "N25", "A25", "R25")
NAMES = {"Z50": "Zlarior 50K (eval)", "N25": "Zlarior 25K #2 (eval)", "A25": "ATLAS 25K (funded)", "R25": "Rapid EOD 25K (eval)",
         "R2": "Rapid EOD 25K #2 (eval)", "zlarior": "Zlarior 50K", "atlas": "ATLAS 25K", "fresh25": "Zlarior 25K #2",
         "rapid1": "Rapid EOD 25K", "rapid2": "Rapid EOD 25K #2"}
SPLIT = {"Z50": 0.8, "N25": 0.8, "A25": 0.8, "R25": 0.9, "R2": 0.9}
TAX = MP.TAX
B25.OPTS.setdefault("room 40% + cap $300", (B25.tw(0.4, 300), None, None))


class GFFirst(BL.GF):
    """night-payfirst 2026-11-23 (owner: "take it sooner, one payout small so we can immediately buy more accounts"): ATLAS asks its
    FIRST payout on the first day MFFU allows one (engine/funded_life first_at_min: >= $250 above the buffer, every rule kept), then
    the normal plan (the full max). The live code's rule, played on the same paths."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._ask0 = float(self.P["ask_above"])

    def _fast_track(self, day):
        self.P["ask_above"] = float(self.P["pay_min"]) if not self.pays else self._ask0
        return super()._fast_track(day)


A25_FIRST_AT_MIN = True          # engine/account_b.ATLAS_FIRST_AT_MIN (owner 2026-11-23)

# ================================================================================================ the board's numbers (night-payday 12-15)
# The hand-typed ASOF boards went stale (the forecast said 2026-12-07 on Dec 15 and truth_check's 8-day alarm fired). A run reads the
# board the cloud already builds (tools/board.gather through tools/money/acct_now.py: the PC's newest signed status post, else its
# last report, else the plan) and starts every seat from those numbers. tools/learn_night.py step "payday" runs it every night
# (--asof live --only plan, ~1 min); day-1218-moneylive made "live" the default and dropped the old published-board.json fallback
# (it held the plan's Nov 17 numbers).


def sessions_between(a: str, b: str) -> int:
    """CME sessions in [a, b) (weekdays, full closures and CLOSED skipped)."""
    import datetime as _dt
    import payout_plan as PP
    if b <= a:
        return 0
    n = (_dt.date.fromisoformat(b) - _dt.date.fromisoformat(a)).days + 10
    return sum(1 for d in PP.calendar(n, a) if d < b and d not in CLOSED)


def start_day(now=None) -> str:
    """The first session the run plays: today before 16:00 ET, else the next weekday (tonight's session is already in the balance)."""
    import acct_now as AN
    return AN.start_day(now)


def run_day(cur: dict, now=None) -> str:
    """The first session after the numbers the seats use (acct_now.run_day): live = start_day(now); the PC's last report of
    Dec 17 19:56 ET = Fri Dec 18 even when the run is later (the sessions since are not in those numbers)."""
    import acct_now as AN
    return AN.run_day(cur, now)


def live_state(board: dict, start: str) -> dict:
    """The board's account rows (tools/board.gather / acct_now.read) -> this module's seat inputs (acct_now.sim_state), or
    {"missing": [...]} pieces it lacks (never a made-up number). zl / n25: the evals' room, $ to pass and session count (sessions
    since each eval's start); n25_s0: the 25K #2's session count; a25: ATLAS funded from $0 (MFFU shows profit as the balance; a
    $25,xxx balance is turned back into profit) + the PC's room; r2: the Rapid EOD 25K #2 is on the PC; asof: where + when."""
    import acct_now as AN
    return AN.sim_state(AN.read(board=board or {}), start)


def board_now(offline: bool = False) -> dict:
    """The board the money tools read (tools/money/acct_now.read = tools/board.gather); {} when it does not load."""
    try:
        import acct_now as AN
        return AN.read(offline=offline)["board"]
    except Exception:  # noqa: BLE001
        return {}


def apply_live(st: dict, start: str) -> str:
    """Set the module's seat inputs from live_state(); returns the run's note."""
    global TODAY, START, ZL, N25, N25_S0, A25_STATE, KEYS, ASOF_LABEL
    TODAY = START = start
    if st.get("zl"):
        ZL = dict(st["zl"])
    N25 = dict(st["n25"]) if st.get("n25") else None
    if st.get("n25_s0") is not None:
        N25_S0 = int(st["n25_s0"])
    if st.get("a25"):
        A25_STATE = dict(st["a25"])
    if st.get("r2") and "R2" not in KEYS:
        BASE["R2"] = r25_seat
        KEYS = KEYS + ("R2",)
    ASOF_LABEL = st.get("asof") or "the board"
    src = st.get("src") or {}

    def _usd(k2, b):
        b = float(b)
        if k2 == "atlas":                                   # MFFU sim-funded starts at $0: profit is the balance
            return f"${b - 25000.0 if b > 20000.0 else b:,.0f} (funded, from $0)"
        return f"${b:,.0f}"
    bits = [f"{NAMES.get(k2, k2)} {_usd(k2, v.get('balance'))}" for k2, v in src.items() if v.get("balance") is not None]
    real = ["Zlarior 50K"] * bool(st.get("zl")) + ["the 25K #2"] * bool(st.get("n25")) + ["ATLAS"] * bool(st.get("a25"))
    note = (f"Live board of {start} ({ASOF_LABEL}; tools/money/acct_now.py = the Board): " + ", ".join(bits) + ". "
            + (" and ".join([", ".join(real[:-1]), real[-1]] if len(real) > 1 else real) + " start from their real numbers"
               if real else "No account starts from real numbers")
            + ("; the 25K #2 starts from its session count (no room / $ to pass on the board)" if not st.get("n25") else "")
            + "; the Rapid EOD 25Ks start from $25,000 and their session count (the sim takes no balance for them), so their "
              "dates run a little late.")
    if st.get("missing"):
        note += " Not on the board (no number, nothing invented): " + ", ".join(st["missing"]) + "."
    return note


def use(offline: bool = False, now=None, board=None) -> tuple:
    """A run's start: the board's numbers now (acct_now.read) -> the module state. -> (live_state, note)."""
    import acct_now as AN
    cur = AN.read(offline=offline, now=now, board=board)
    start = run_day(cur, now)
    st = live_state(cur["board"], start)
    return st, apply_live(st, start)


def ensure() -> None:
    """An importer's seats / calendar (fleet_months, fleet_90day, payday_losses, atlas_risk) before any run set the state: the
    board's numbers from the repo's own files (the PC's last report, else the plan; no network). Raises when the board has no
    Zlarior 50K or ATLAS number (a seat never starts from a made-up one)."""
    if START is not None and ZL is not None and A25_STATE is not None:
        return
    st, _ = use(offline=True)
    if st.get("missing"):
        raise RuntimeError("payday_plan: no board numbers for " + ", ".join(st["missing"]) + " (tools/money/acct_now.py)")


# ================================================================================================ the seats from the board's numbers
def z50_seat():
    ensure()
    B = MP.by()
    s = BL.Seat(lambda _=None: BL.GEv(BL.E50, BL.Zlit50()), lambda: BL.GF("builder50k", U.UP50, BL.F50_LIT), MP.P50,
                [BL.GEv(BL.E50, BL.Zlit50(), start=ZL)])
    return MP.BSeat(s, B["L"], B["L"])


def n25_seat(ask=None, opt=None):
    ensure()
    B = MP.by()
    fz = {"LIT": ("fq", None)}
    mk = lambda: B25.Ev25(opt or B25.BASE)       # noqa: E731
    e0 = mk()
    if N25:                                      # day-1218-moneylive: the board's room / $ to pass (as GEv start= does on the 50K)
        e0.bal = float(e0.E["tgt"]) - float(N25["to_go"])
        e0.floor = e0.bal - float(N25["room"])
        e0.peak = e0.floor + float(e0.E["mll"])
        e0.s = e0.dtr = int(N25["session"])
    else:                                        # no room / $ to pass on the board: a fresh eval at its session count
        e0.s = int(N25_S0 or 0)
    s = BL.Seat(lambda _=None: mk(), lambda: BL.GF("builder25k", U.UP25, fz, ask=ask), MP.P25, [e0])
    return MP.BSeat(s, B["L"], B["L"])


def a25_seat(ask=None, pct=None, need=None, BYa=None):
    ensure()
    B = MP.by()
    BYa = BYa or B["A"]
    z = {"ATLAS": ("fq", None)}
    cfg = dict(U.UP25)
    if pct:
        cfg["pct"] = pct
    if need:
        cfg["need"] = need
    G = GFFirst if A25_FIRST_AT_MIN and ask is None else BL.GF       # a lever's own ask keeps its old meaning
    s = BL.Seat(lambda _=None: BL.GEv(BL.E25, BL.Zatlas25(), stuck=200.0), lambda: G("builder25k", cfg, z, ask=ask),
                MP.P25, [])
    f = a25_start(G("builder25k", cfg, z, ask=ask))
    s.evals, s.f, s.wait = [], f, 0
    return MP.BSeat(s, BYa, BYa)


def a25_start(f):
    """A funded GF seat put at ATLAS's state (A25_STATE): its profit from $0, the cycle so far, the best close; with the PC's room
    (day-1218-moneylive) the floor sits where the PC says (the best close it trails from); the 48 h first wait long over."""
    ensure()
    f.bal = f.trade_pnl = float(A25_STATE["bal"])
    f.cyc = list(A25_STATE.get("cyc") or [f.bal])
    f.peak = float(A25_STATE.get("peak", max(f.bal, 0.0)))
    if A25_STATE.get("room") is not None:
        f.peak = max(f.peak, f.bal - float(A25_STATE["room"]) + float(f.A["mll"]))
    f.floor = min(max(f.floor, f.peak - float(f.A["mll"])), float(f.A.get("lock", 100.0)))
    f.first_trade, f.elig_from = "2027-01-01", U.cal(0)
    return f


def r25_seat(atlas=None, lane="skip"):
    if lane != "skip":
        sp = RLL.spec(lane)
    else:
        sp = R25.acct("25k", ("cushion", 500.0), atlas=atlas)
    return MP.RSeat(sp, join=0)


BASE = {"Z50": z50_seat, "N25": n25_seat, "A25": a25_seat, "R25": r25_seat}
LEVERS = {   # the design file's 8 (L4 runs on combo_account: combo_now())
    "atlas-funded-room-40": ("L1", "ATLAS funded 25K at 40% of the room a trade (today 60%)", {"A25": lambda: a25_seat(pct=0.4)}),
    "payout-ping-1000": ("L2", "Ask at $1,000 above the buffer instead of $750 (ATLAS 25K, and the 25K #2 once funded)",
                         {"A25": lambda: a25_seat(ask=1000.0), "N25": lambda: n25_seat(ask=1000.0)}),
    "a25-need": ("L3", "ATLAS funded 25K: risk only what reaches the next $1,000 request line (never above today's 60%)",
                 {"A25": lambda: a25_seat(need=1.0)}),
    "n25-cap300": ("L5", "25K #2 eval: 40% of the room (your rule) with a $300 cap a trade",
                   {"N25": lambda: n25_seat(opt="room 40% + cap $300")}),
    "r25-atlas150": ("L6", "Rapid 25K: ATLAS lane $150 a trade (today $250)", {"R25": lambda: r25_seat(atlas=150)}),
    "r25-atlas350": ("L7", "Rapid 25K: ATLAS lane $350 a trade (today $250)", {"R25": lambda: r25_seat(atlas=350)}),
    "rapid25-lit-bank": ("L8", "Rapid 25K: Zlarior 1 micro banked at the day's 30% room when the guard says 0",
                         {"R25": lambda: r25_seat(lane="bank1")}),
}


def calendar():
    ensure()
    import payout_plan as PP
    c = [d for d in PP.calendar(LEN + 10, START) if d not in CLOSED]
    return c[:LEN + 5]


# ================================================================================================ running + stats
def run(paths, makers):
    """Every account in makers on the same paths -> per account own / fee / funded arrays (n x LEN)."""
    n = len(paths)
    R = {k: {"own": np.zeros((n, LEN)), "fee": np.zeros((n, LEN)), "fund": np.zeros((n, LEN), dtype=bool), "lost": np.zeros(n)}
         for k in makers}
    for p, seq in enumerate(paths):
        A = {k: m() for k, m in makers.items()}
        for k, si in enumerate(seq[:LEN]):
            for nm, a in A.items():
                o, c = a.step(k, si)
                R[nm]["own"][p, k], R[nm]["fee"][p, k] = o, c
                R[nm]["fund"][p, k] = a.funded()
        for nm, a in A.items():
            R[nm]["lost"][p] = float(getattr(a, "lost", 0) or 0)
    return R


def _first(m):
    return np.array([int(np.argmax(r)) if r.any() else -1 for r in m])


def _date(cal, k):
    return cal[int(k)] if k is not None and 0 <= k < LEN else None


def acct(r, cal, key):
    own, fee, fund = r["own"], r["fee"].copy(), r["fund"]
    if key in ("R25", "R2"):
        fee[:, 0] = 0.0                              # the purchase tonight (sunk), not a re-buy
    n = own.shape[0]
    fp = _first(own > 0)
    big = np.where(fp >= 0, fp, 10 ** 6)
    q = {p: np.percentile(big, p) for p in (10, 25, 50, 75, 90)}
    amt = np.array([own[i, fp[i]] for i in range(n) if fp[i] >= 0])
    fr = _first(fee > 0)
    lost_first = ((fr >= 0) & ((fp < 0) | (fr < fp)))
    ff = _first(fund)
    by = lambda d: round(100.0 * float(((fp >= 0) & (fp < next(i for i, x in enumerate(cal) if x > d))).mean()), 1)   # noqa: E731
    cash = own - fee
    out = {"name": NAMES[key], "first_pay_p10": _date(cal, q[10] if q[10] < LEN else None),
           "first_pay_p25": _date(cal, q[25] if q[25] < LEN else None),
           "first_pay_med": _date(cal, q[50] if q[50] < LEN else None),
           "first_pay_p75": _date(cal, q[75] if q[75] < LEN else None),
           "first_pay_p90": _date(cal, q[90] if q[90] < LEN else None),
           "first_pay_k_med": float(q[50]) + 1 if q[50] < LEN else None,
           "first_pay_usd": round(float(np.median(amt))) if len(amt) else None,
           "first_pay_usd_p10": round(float(np.percentile(amt, 10))) if len(amt) else None,
           "first_pay_usd_p90": round(float(np.percentile(amt, 90))) if len(amt) else None,
           "p_by_dec31": by("2026-12-31"), "p_by_jan15": by("2027-01-15"), "p_by_jan31": by("2027-01-31"),
           "p_no_pay_6m": round(100.0 * float((fp < 0).mean()), 1),
           "p_lost_before_pay": round(100.0 * float(lost_first.mean()), 1),
           "lost_6m": round(100.0 * float((r["lost"] > 0).mean()), 1),
           "cash_m": round(float(cash.sum(1).mean()) / MO), "paid_6m": round(float(own.sum(1).mean()))}
    if key != "A25":
        fg = ff[ff >= 0]
        out["funded_med"] = _date(cal, int(np.median(fg))) if len(fg) else None
        out["funded_p10"] = _date(cal, int(np.percentile(np.where(ff >= 0, ff, 10 ** 6), 10))) if len(fg) else None
        out["p_funded_by_dec31"] = round(100.0 * float(((ff >= 0) & (ff < next(i for i, x in enumerate(cal) if x > "2026-12-31"))).mean()), 1)
        out["p_eval_fail_first"] = round(100.0 * float(((fr >= 0) & ((ff < 0) | (fr < ff))).mean()), 1)
    return out, fp


def fleet(fps, cal):
    fa = np.min(np.where(np.array(fps) >= 0, np.array(fps), 10 ** 6), axis=0)
    ix = lambda d: next(i for i, x in enumerate(cal) if x > d)   # noqa: E731
    med = np.median(fa)
    return {"first_any_med": _date(cal, med if med < LEN else None),
            "first_any_p10": _date(cal, np.percentile(fa, 10)), "first_any_p90": _date(cal, np.percentile(fa, 90) if np.percentile(fa, 90) < LEN else None),
            "p_any_by_dec31": round(100.0 * float((fa < ix("2026-12-31")).mean()), 1),
            "p_any_by_jan15": round(100.0 * float((fa < ix("2027-01-15")).mean()), 1),
            "p_any_by_jan31": round(100.0 * float((fa < ix("2027-01-31")).mean()), 1),
            "p_two_by_jan31": round(100.0 * float((np.sum(np.array([(f >= 0) & (f < ix("2027-01-31")) for f in fps]), axis=0) >= 2).mean()), 1)}


# ================================================================================================ L4: the 50K combo now vs after
def combo_now(n=600, log=print):
    """combo_account's own Slot from today's hole: Zlarior alone in the eval then Z+A funded (= after the pass) vs ATLAS at
    50% in the eval NOW (a50_eval). Same week-block paths both sides. -> span -> {after, now} stats."""
    import combo_account as CA
    cal = calendar()
    out = {}
    for sp in SPANS:
        paths = CA.week_paths(sp, n, CA.SEED_WEEK)
        res = {}
        for side, vid in (("after", "a_eval_off"), ("now", "a50_eval")):
            r = CA.frow(vid)
            De = CA.combo_days(r["eval"])
            Df = CA.combo_days(r["funded"])
            fps, fails, lost, own6 = [], 0, 0, []
            for seq in paths:
                s = CA.Slot(r)
                s.cost = 0.0                                   # the eval is already paid for
                e = s.e
                e.bal = 3000.0 - ZL["to_go"]
                e.floor = e.bal - ZL["room"]
                e.peak = e.floor + e.mll
                e.s = ZL["session"]
                e.dtr = 10
                fr = None
                for k, si in enumerate(seq):
                    c0 = s.cost
                    s.step(k, De[si], Df[si])
                    if s.cost > c0 and fr is None:
                        fr = k
                fp = (s.first_pay - 1) if s.first_pay else -1
                fps.append(fp)
                fails += fr is not None and (fp < 0 or fr < fp)
                lost += (s.lost + s.stuck) > 0
                own6.append(s.owner - s.cost)
            fps = np.array(fps)
            big = np.where(fps >= 0, fps, 10 ** 6)
            ix = lambda d: next(i for i, x in enumerate(cal) if x > d)   # noqa: E731
            res[side] = {"first_pay_med": _date(cal, np.median(big) if np.median(big) < LEN else None),
                         "first_pay_k_med": float(np.median(big)) + 1 if np.median(big) < LEN else None,
                         "first_pay_p10": _date(cal, np.percentile(big, 10)),
                         "first_pay_p90": _date(cal, np.percentile(big, 90) if np.percentile(big, 90) < LEN else None),
                         "p_by_dec31": round(100.0 * float(((fps >= 0) & (fps < ix("2026-12-31"))).mean()), 1),
                         "p_by_jan15": round(100.0 * float(((fps >= 0) & (fps < ix("2027-01-15"))).mean()), 1),
                         "p_no_pay_6m": round(100.0 * float((fps < 0).mean()), 1),
                         "p_lost_before_pay": round(100.0 * fails / n, 1), "lost_6m": round(100.0 * lost / n, 1),
                         "cash_m": round(float(np.mean(own6)) / MO)}
        out[sp] = res
        log(f"  L4 combo {sp}: after {res['after']} | now {res['now']}")
    return out


# ================================================================================================ the judge (design file)
def judge(base, var):
    """-> (pass?, reasons) on one account's stats per span (H2, H1, REF) from the design's fixed bar."""
    why, ok = [], True
    for sp in ("H2", "H1"):
        b, v = base[sp], var[sp]
        dj = v["p_by_jan15"] - b["p_by_jan15"]
        dk = (v["first_pay_k_med"] or 999) - (b["first_pay_k_med"] or 999)
        dl = v["p_lost_before_pay"] - b["p_lost_before_pay"]
        d6 = v["lost_6m"] - b["lost_6m"]
        if dj < 1.0:
            ok = False
            why.append(f"{sp}: paid by Jan 15 {b['p_by_jan15']:g}% -> {v['p_by_jan15']:g}% (needs +1 pt)")
        if dk > 0:
            ok = False
            why.append(f"{sp}: median first payout {dk:+.0f} trading days")
        if dl > 0.5:
            ok = False
            why.append(f"{sp}: lost before it pays {b['p_lost_before_pay']:g}% -> {v['p_lost_before_pay']:g}%")
        if d6 > 1.0:
            ok = False
            why.append(f"{sp}: lost in 6 months {b['lost_6m']:g}% -> {v['lost_6m']:g}%")
    dr = var["REF"]["p_lost_before_pay"] - base["REF"]["p_lost_before_pay"]
    if dr > 2.0:
        ok = False
        why.append(f"2021-25: lost before it pays {base['REF']['p_lost_before_pay']:g}% -> {var['REF']['p_lost_before_pay']:g}%")
    dm = var["H2"]["cash_m"] - base["H2"]["cash_m"]
    if dm < -25:
        ok = False
        why.append(f"H2: ${-dm:,} a month less")
    return ok, why


# ================================================================================================ main
def start_state() -> dict:
    """The numbers every seat started from (day-1218-moneylive: saved with the run, so a page / test can tie it to the board)."""
    return {"asof": ASOF_LABEL, "Z50": dict(ZL or {}), "N25": dict(N25) if N25 else {"session": N25_S0},
            "A25": {k: v for k, v in (A25_STATE or {}).items() if k != "cyc"}}


def study(n=1000, only=None, log=print):
    import logging
    logging.getLogger("engine.sizing").setLevel(logging.ERROR)
    cal = calendar()
    S = SA.data()["S"]
    MP.by()
    res = {"v": 1, "date": TODAY, "start": START, "end": cal[LEN - 1], "n": n, "sessions": LEN, "closed": sorted(CLOSED),
           "asof": ASOF_LABEL, "start_state": start_state(),
           "markets": MP.MKT, "names": NAMES, "split": SPLIT, "tax": TAX, "design": "research/lab/payday_design_2026-11-20.md",
           "built_by": "tools/money/payday_plan.py", "rows": {}, "levers": {}}
    t0 = time.time()
    for sp in SPANS:
        paths = U.mc_paths(S, sp, n, length=LEN, seed=BL.A4.SEED_LIFE)
        R = run(paths, BASE)
        acc, fps = {}, []
        for k in KEYS:
            a, fp = acct(R[k], cal, k)
            acc[k], _ = a, fps.append(fp)
        res["rows"][sp] = {"accounts": acc, "fleet": fleet(fps, cal)}
        log(f"{sp} plan {time.time() - t0:.0f}s: any by Dec 31 {res['rows'][sp]['fleet']['p_any_by_dec31']}%, by Jan 15 "
            f"{res['rows'][sp]['fleet']['p_any_by_jan15']}%")
        for k, a in acc.items():
            log(f"   {k} med {a['first_pay_med']} ({a['first_pay_p10']} - {a['first_pay_p90']}) ${a['first_pay_usd']} "
                f"Dec31 {a['p_by_dec31']}% Jan15 {a['p_by_jan15']}% lost-first {a['p_lost_before_pay']}% lost6 {a['lost_6m']}% "
                f"${a['cash_m']}/mo funded {a.get('funded_med')}")
        if only == "plan":
            continue
        for lid, (tag, words, mk) in LEVERS.items():
            for k, maker in mk.items():
                V = run(paths, {k: maker})
                v, _ = acct(V[k], cal, k)
                res["levers"].setdefault(lid, {"tag": tag, "what": words, "accounts": {}})["accounts"].setdefault(k, {})[sp] = v
                log(f"   {tag} {lid} {k}: med {v['first_pay_med']} Jan15 {v['p_by_jan15']}% lost-first {v['p_lost_before_pay']}% "
                    f"lost6 {v['lost_6m']}% ${v['cash_m']}/mo ({time.time() - t0:.0f}s)")
    if only != "plan":
        cn = combo_now(min(n, 600), log)
        res["levers"]["combo50k-now"] = {"tag": "L4", "what": "ATLAS on Zlarior's 50K NOW at 50% in the eval (vs after the pass)",
                                         "engine": "tools/money/combo_account.py Slot from today's hole (week blocks, seed 202)",
                                         "accounts": {"Z50": {sp: cn[sp]["now"] for sp in SPANS}},
                                         "base_override": {"Z50": {sp: cn[sp]["after"] for sp in SPANS}}}
        for lid, L in res["levers"].items():
            verdicts = {}
            for k, var in L["accounts"].items():
                base = (L.get("base_override") or {}).get(k) or {sp: res["rows"][sp]["accounts"][k] for sp in SPANS}
                verdicts[k] = judge(base, var)
            L["pass"] = all(v[0] for v in verdicts.values())
            L["why"] = [w for v in verdicts.values() for w in v[1]]
            log(f"{L['tag']} {lid}: {'PASS' if L['pass'] else 'no'} {L['why'][:3]}")
    res["secs"] = round(time.time() - t0)
    return res


LOSSES = os.path.join(ROOT, "research", "lab", "payday_losses.json")
KEEP_L = ("first_pay_med", "first_pay_k_med", "p_by_dec31", "p_by_jan15", "p_lost_before_pay", "lost_6m", "cash_m")


def lab_rows(res=None, losses=None):
    """The Lab rows (research/lab/payday_levers.json, the lit_more_money.json row shape): the 8 levers + the 2 loss cuts."""
    res = res or json.load(open(OUT, encoding="utf-8"))
    rows = []
    for lid, L in res["levers"].items():
        per = {}
        for k, var in L["accounts"].items():
            base = (L.get("base_override") or {}).get(k) or {sp: res["rows"][sp]["accounts"][k] for sp in SPANS}
            per[k] = {sp: {"today": {x: base[sp].get(x) for x in KEEP_L}, "with": {x: var[sp].get(x) for x in KEEP_L}} for sp in SPANS}
        rows.append({"id": f"payday_{lid}", "bot": "money", "kind": "payday_lever", "tag": L["tag"], "title": L["what"],
                     "status": "passed" if L["pass"] else "rejected", "why": L["why"], "accounts": per,
                     "d_per_month": {sp: round(sum(per[k][sp]["with"]["cash_m"] - per[k][sp]["today"]["cash_m"] for k in per)) for sp in SPANS},
                     "gate": "both 2026 halves: paid by Jan 15 +1 pt and median first payout not later; lost before it pays "
                             "<= +0.5 pt, lost in 6 months <= +1 pt; 2021-25 lost before it pays <= +2 pts; Jul-Oct $ a month >= -$25",
                     "source": "tools/money/payday_plan.py, research/writeups/payday-plan-2026-11-20.md"})
    if losses is None and os.path.exists(LOSSES):
        losses = json.load(open(LOSSES, encoding="utf-8"))
    for cid, C in ((losses or {}).get("cuts") or {}).items():
        sp3 = ("H1", "H2", "2021-25")
        rows.append({"id": "payday_" + cid.split()[1], "bot": C["bot"], "kind": "loss_cut", "tag": cid.split()[0], "title": cid,
                     "status": "passed" if C["pass"] else "rejected", "why": C["why"],
                     "per_month": {sp: C["with_cut"][sp]["per_month"] for sp in sp3},
                     "d_per_month": {sp: C["with_cut"][sp]["per_month"] - C["today"][sp]["per_month"] for sp in sp3},
                     "tpw": {sp: C["with_cut"][sp]["tpw"] for sp in sp3}, "pf": {sp: C["with_cut"][sp]["pf"] for sp in sp3},
                     "dd": {sp: C["with_cut"][sp]["dd"] for sp in sp3}, "cut_trades": C["cut_trades"],
                     "a25_seat": C.get("a25_seat"),
                     "source": "tools/payday_losses.py, research/writeups/payday-plan-2026-11-20.md"})
    doc = {"v": 1, "date": TODAY, "kind": "payday_lever", "bot": "money",
           "about": "Payday plan levers (8) and loss cuts (2), pre-registered in research/lab/payday_design_2026-11-20.md; "
                    "judged on the first payout date AND the chance of losing the account",
           "count": len(rows), "passed": sum(1 for r in rows if r["status"] == "passed"), "rows": rows}
    with open(LAB, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, default=float)
    return LAB


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--only", default=None)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--lab", action="store_true", help="only rebuild the Lab rows from the saved results")
    ap.add_argument("--asof", default="live", help="'live' (the default): the board's numbers now (tools/money/acct_now.py); or an "
                                                   "old run's hand-typed board (ASOF keys, e.g. 2026-12-07)")
    ap.add_argument("--offline", action="store_true", help="the board from the repo only (the PC's last report, else the plan)")
    a = ap.parse_args(argv)
    global TODAY, START, ZL, N25, N25_S0, A25_STATE, ASOF_LABEL
    if a.lab:
        print("wrote", os.path.relpath(lab_rows(), ROOT))
        return 0
    note = None
    if a.asof == "live":
        import acct_now as AN
        cur = AN.read(offline=a.offline)
        start = run_day(cur)
        st = live_state(cur["board"], start)
        if st.get("missing"):
            print("payday: the board has no number for " + ", ".join(st["missing"]) + ": nothing written (a seat never starts "
                  "from a made-up number; python tools/board.py read)")
            return 2
        note = apply_live(st, start)
        if not a.offline:
            AN.save(cur)                         # the PC's numbers kept for its silent hours (research/lab/last_report.json, newer only)
        print(f"payday: from the board ({ASOF_LABEL}), first session {START}: " + "; ".join(
            f"{NAMES.get(k, k)} {AN.line(cur['rows'][k])}" for k in cur["rows"] if cur["rows"][k].get("balance") is not None))
    else:
        st = ASOF[a.asof]
        TODAY = START = a.asof
        ZL, N25, N25_S0, A25_STATE = dict(st["zl"]), None, st["n25_s0"], dict(st["a25"])
        ASOF_LABEL = f"the hand-typed board of {a.asof}"
    res = study(a.n, a.only)
    if note:
        res["note"] = note + ("" if a.only != "plan" else " Lever rows are from the last full run.")
    if a.only == "plan" and not res.get("levers"):
        try:                                     # a plan-only night keeps the last full run's lever rows (goals / the Lab read them)
            with open(a.out, encoding="utf-8") as fh:
                res["levers"] = json.load(fh).get("levers") or {}
        except (OSError, ValueError):
            pass
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=float)
    print("wrote", os.path.relpath(a.out, ROOT))
    if a.only != "plan" and a.out == OUT:
        print("wrote", os.path.relpath(lab_rows(res), ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
