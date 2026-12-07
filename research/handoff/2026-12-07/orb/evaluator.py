"""Reusable strategy evaluator for MFFU prop accounts (research only, paper only; no live code touched).

Input: a trade list (see FORMAT.md): t_in,t_out,side,pnl_usd (1 MNQ, net of costs),stop_pts[,mae_usd].
Provides
  load_trades / write_trades_csv        CSV <-> Trades
  static_stats(trades, risk_usd)        standard stats at stop-following size, split 2021-25 / H1 2026 / H2 2026
  ACCTS                                 MFFU rules (research/lit/mffu_rules.json, 2026-12-02) per account type
  run_eval / run_funded / lifecycle     replay on a list of session days (trailing EOD floor, soft DLL, consistency,
                                        min days, buffer, payout rules, split)
  mc_eval / mc_lifecycle                day-block bootstrap Monte Carlo
  rolling_eval                          start an eval on every real session day, no resampling
  merge_books                           combine several trade lists (no overlap / no hedge, priority order)
Sizing follows the stop: micros = floor(risk_usd / (stop_pts*2)), capped by room_f * room-to-floor and by the remaining
soft daily loss and by the account's max micros; min 1 micro when a full stop still fits in the room, else no trade.
"""
from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

PV = 2.0                 # $ per NQ point per MNQ
NY = "America/New_York"
SESS_PER_MONTH = 21.0

# ----------------------------------------------------------------------------------------------- rules
# From research/lit/mffu_rules.json (checked 2026-11-17..12-02). Interpretations are flagged in comments.
ACCTS = {
    "builder_50k": dict(
        label="Builder 50K", price=91.8, start=50000.0, target=3000.0, mll=2000.0, lock=100.0, dll=1000.0,
        max_micros=40, cons=None, min_days=1,
        fund=dict(mll=2000.0, lock=100.0, dll=1000.0, max_micros=40, buffer=2100.0, pay_min=500.0, pay_next=500.0,
                  pay_max=2000.0, split=0.8, cons=0.5, cycle_days=2, max_payouts=5)),
    "builder_25k": dict(
        label="Builder 25K", price=63.0, start=25000.0, target=1500.0, mll=1000.0, lock=100.0, dll=600.0,
        max_micros=20, cons=None, min_days=1,
        fund=dict(mll=1000.0, lock=100.0, dll=600.0, max_micros=20, buffer=1100.0, pay_min=250.0, pay_next=250.0,
                  pay_max=1000.0, split=0.8, cons=0.5, cycle_days=2, max_payouts=5)),
    "rapid_25k": dict(
        label="Rapid EOD 25K", price=97.2, start=25000.0, target=1500.0, mll=1000.0, lock=100.0, dll=None,
        max_micros=20, cons=0.3, min_days=4,
        fund=dict(mll=1000.0, lock=100.0, dll=None, max_micros=20, buffer=1100.0, pay_min=500.0, pay_next=250.0,
                  pay_max=None, split=0.9, cons=None, cycle_days=1, max_payouts=None)),
    "rapid_25k_dll": dict(
        label="Rapid EOD 25K + DLL $500", price=97.2, start=25000.0, target=1500.0, mll=1000.0, lock=100.0, dll=500.0,
        max_micros=20, cons=0.3, min_days=4,
        fund=dict(mll=1000.0, lock=100.0, dll=500.0, max_micros=20, buffer=1100.0, pay_min=500.0, pay_next=250.0,
                  pay_max=None, split=0.9, cons=None, cycle_days=1, max_payouts=None)),
    "rapid_50k": dict(
        label="Rapid EOD 50K", price=None, start=50000.0, target=3000.0, mll=2000.0, lock=100.0, dll=None,
        max_micros=30, cons=0.3, min_days=4,
        fund=dict(mll=2000.0, lock=100.0, dll=None, max_micros=30, buffer=2100.0, pay_min=500.0, pay_next=500.0,
                  pay_max=None, split=0.9, cons=None, cycle_days=1, max_payouts=None)),
}
# Interpretations (not stated by MFFU): (1) after a payout the balance is kept >= buffer, so the floor stays locked at
# +$100 (matches "Builder: max loss resets to $100 after the first payout"); (2) payout = min(pay_max, balance - buffer);
# (3) funded best-day rule = best day in the cycle <= cons x cycle profit, cycle = since last payout; (4) the soft DLL
# liquidates the open trade at -DLL and pauses the rest of that session; (5) real-time floor: open loss counts; floor moves
# only at the session close; (6) a funded breach loses the account, a new eval is bought (price) to continue (lifecycle);
# (7) news restrictions and the 7-day inactivity rule are not modelled (trade lists are ET-timed, check news in the lane).


# ----------------------------------------------------------------------------------------------- trades
@dataclass
class Trades:
    t_in: np.ndarray
    t_out: np.ndarray
    side: np.ndarray        # +1 / -1
    pnl1: np.ndarray        # $ per 1 MNQ net
    stop: np.ndarray        # points
    mae1: np.ndarray        # $ per 1 MNQ, <= 0
    risk: np.ndarray        # $ risk budget per trade for sizing
    src: np.ndarray         # source index (for merged books)
    names: list = field(default_factory=list)
    day: np.ndarray = None  # session day ordinal

    def __len__(self):
        return len(self.t_in)

    def subset(self, m):
        m = np.asarray(m)
        return Trades(self.t_in[m], self.t_out[m], self.side[m], self.pnl1[m], self.stop[m], self.mae1[m], self.risk[m],
                      self.src[m], list(self.names), self.day[m])


def session_day(t_epoch):
    """MFFU session day ordinal: ET time + 6h (the session opens 18:00 ET the evening before)."""
    ts = pd.to_datetime(np.asarray(t_epoch, dtype="int64"), unit="s", utc=True).tz_convert(NY)
    d = (ts + pd.Timedelta(hours=6)).tz_localize(None).normalize()
    return ((d - pd.Timestamp("1970-01-01")) // pd.Timedelta(days=1)).to_numpy().astype(np.int64)


def _parse_t(col):
    out = []
    for v in col:
        v = str(v).strip()
        try:
            out.append(int(float(v)))
        except ValueError:
            ts = pd.Timestamp(v)
            if ts.tzinfo is None:
                ts = ts.tz_localize(NY, ambiguous="NaT", nonexistent="shift_forward")
            out.append(int(ts.tz_convert("UTC").timestamp()))
    return np.array(out, dtype=np.int64)


def make_trades(t_in, t_out, side, pnl1, stop, mae1=None, risk=250.0, src=0, name="x"):
    t_in = np.asarray(t_in, dtype=np.int64)
    t_out = np.asarray(t_out, dtype=np.int64)
    side = np.asarray(side, dtype=float)
    pnl1 = np.asarray(pnl1, dtype=float)
    stop = np.asarray(stop, dtype=float)
    if mae1 is None:
        mae1 = np.where(pnl1 < 0, -stop * PV, 0.0)
    mae1 = np.minimum(np.asarray(mae1, dtype=float), 0.0)
    mae1 = np.minimum(mae1, np.minimum(pnl1, 0.0))
    o = np.argsort(t_in, kind="stable")
    n = len(o)
    tr = Trades(t_in[o], t_out[o], side[o], pnl1[o], stop[o], mae1[o],
                np.full(n, float(risk)) if np.isscalar(risk) else np.asarray(risk, dtype=float)[o],
                np.full(n, src, dtype=np.int64) if np.isscalar(src) else np.asarray(src)[o], [name])
    tr.day = session_day(tr.t_out)
    return tr


def load_trades(path, risk=250.0, name=None):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    if not rows:
        raise ValueError("empty trade list: " + str(path))
    need = {"t_in", "t_out", "side", "pnl_usd", "stop_pts"}
    miss = need - set(rows[0])
    if miss:
        raise ValueError("missing columns %s (see FORMAT.md)" % sorted(miss))
    side = [(1 if str(r["side"]).lower() in ("long", "1", "buy", "l") else -1) for r in rows]
    mae = [float(r["mae_usd"]) if r.get("mae_usd") not in (None, "") else np.nan for r in rows] if "mae_usd" in rows[0] else None
    stop = np.array([float(r["stop_pts"]) for r in rows])
    if (stop <= 0).any():
        raise ValueError("stop_pts must be > 0")
    pnl = np.array([float(r["pnl_usd"]) for r in rows])
    if mae is not None:
        mae = np.array(mae)
        mae = np.where(np.isnan(mae), np.where(pnl < 0, -stop * PV, 0.0), mae)
    tr = make_trades(_parse_t([r["t_in"] for r in rows]), _parse_t([r["t_out"] for r in rows]), side, pnl, stop, mae,
                     risk, 0, name or str(path).split("/")[-1].replace("trades_", "").replace(".csv", ""))
    return tr


def write_trades_csv(rows, path):
    """rows: iterable of (t_in, t_out, side, pnl_usd, stop_pts[, mae_usd])."""
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["t_in", "t_out", "side", "pnl_usd", "stop_pts", "mae_usd"])
        for r in rows:
            r = list(r) + [""] * (6 - len(r))
            w.writerow(r)


def check_trades(tr):
    """Sanity warnings a lane should fix before trusting the numbers."""
    w = []
    if (tr.t_out < tr.t_in).any():
        w.append("t_out before t_in in %d rows" % int((tr.t_out < tr.t_in).sum()))
    d_in = session_day(tr.t_in)
    if (d_in != tr.day).any():
        w.append("%d trades cross a session boundary (overnight hold: not allowed in Builder/Rapid)" % int((d_in != tr.day).sum()))
    et = pd.to_datetime(tr.t_out, unit="s", utc=True).tz_convert(NY)
    mod = et.hour * 60 + et.minute
    late = ((mod > 16 * 60 + 10) & (mod < 18 * 60)).sum()
    if late:
        w.append("%d exits between 16:10 and 18:00 ET (must be flat by 16:10)" % int(late))
    if (tr.stop < 2).any():
        w.append("%d stops under 2 pts (check costs / fills)" % int((tr.stop < 2).sum()))
    return w


# ----------------------------------------------------------------------------------------------- sizing + static stats
def qty_for(stop, risk, max_micros):
    q = int(risk // (stop * PV))
    return max(1, min(max_micros, q)) if risk >= stop * PV else 1 if risk > 0 else 0


def sized_pnl(tr, max_micros=40):
    q = np.array([qty_for(s, r, max_micros) for s, r in zip(tr.stop, tr.risk)])
    return q, q * tr.pnl1, q * tr.mae1


def _split_masks(day):
    d = pd.to_datetime(day * 86400, unit="s")
    return {
        "all": np.ones(len(day), bool),
        "2021-25": np.asarray(d < pd.Timestamp("2026-01-01")),
        "H1 2026": np.asarray((d >= pd.Timestamp("2026-01-01")) & (d < pd.Timestamp("2026-07-01"))),
        "H2 2026": np.asarray(d >= pd.Timestamp("2026-07-01")),
    }


def _stats(pnl, day, mae=None):
    n = len(pnl)
    if n == 0:
        return dict(n=0, net=0.0, pf=float("nan"), win=float("nan"), per_wk=0.0, per_month=0.0, max_dd=0.0, worst_day=0.0, best_day=0.0)
    gp, gl = pnl[pnl > 0].sum(), -pnl[pnl < 0].sum()
    span_days = max(1, (day.max() - day.min()) + 1)
    weeks = span_days / 7.0
    eq = np.cumsum(pnl)
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min())
    dp = pd.Series(pnl).groupby(day).sum()
    return dict(n=n, net=float(pnl.sum()), pf=float(gp / gl) if gl > 0 else float("inf"), win=float((pnl > 0).mean()),
                per_wk=n / weeks, per_month=float(pnl.sum() / (span_days / 30.4375)), max_dd=dd,
                worst_day=float(dp.min()), best_day=float(dp.max()), avg=float(pnl.mean()))


def static_stats(tr, max_micros=40):
    """Standard stats at stop-following size (tr.risk). Returns {split: stats} for 'all', '2021-25', 'H1 2026', 'H2 2026'
    plus a '1MNQ' block (unsized, per micro) and the average stop / micros."""
    q, pnl, mae = sized_pnl(tr, max_micros)
    out = {}
    for k, m in _split_masks(tr.day).items():
        out[k] = _stats(pnl[m], tr.day[m])
    out["1MNQ"] = _stats(tr.pnl1, tr.day)
    out["avg_stop"] = float(tr.stop.mean())
    out["avg_micros"] = float(q.mean())
    out["avg_hold_min"] = float(((tr.t_out - tr.t_in) / 60.0).mean())
    return out


# ----------------------------------------------------------------------------------------------- books (days -> trades)
def build_days(tr, first=None, last=None):
    """Calendar of session days (Mon-Fri session ordinals) from first..last, each with its trades.
    Returns (day_ordinals list, trades_by_day list of lists of tuples (t_in, t_out, pnl1, stop, mae1, risk, src))."""
    first = int(tr.day.min()) if first is None else first
    last = int(tr.day.max()) if last is None else last
    cal = [d for d in range(first, last + 1) if (d + 3) % 7 < 5]   # 1970-01-01 = Thu -> (d+3)%7: Mon=0
    idx = {d: i for i, d in enumerate(cal)}
    by = [[] for _ in cal]
    for i in range(len(tr)):
        j = idx.get(int(tr.day[i]))
        if j is None:
            continue
        by[j].append((int(tr.t_in[i]), int(tr.t_out[i]), float(tr.pnl1[i]), float(tr.stop[i]), float(tr.mae1[i]),
                      float(tr.risk[i]), int(tr.src[i])))
    for b in by:
        b.sort()
    return cal, by


def merge_books(books, priority=None, no_overlap=True):
    """Combine Trades objects into one (src = index in `books`). With no_overlap a later-priority trade that overlaps an
    already-kept trade in time is dropped (one position at a time = no hedging, as the live bot does; first book wins).
    Returns (merged Trades, dropped count per book)."""
    priority = list(range(len(books))) if priority is None else priority
    rows = []
    for k in priority:
        b = books[k]
        for i in range(len(b)):
            rows.append((int(b.t_in[i]), int(b.t_out[i]), priority.index(k), k, i))
    kept, dropped = [], [0] * len(books)
    if no_overlap:
        # process by priority then time; keep a trade if it overlaps none already kept (interval list, sorted merges)
        starts, ends = [], []
        import bisect
        for t0, t1, pr, k, i in sorted(rows, key=lambda r: (r[2], r[0])):
            j = bisect.bisect_left(starts, t0)
            clash = (j > 0 and ends[j - 1] > t0) or (j < len(starts) and starts[j] < t1)
            if clash:
                dropped[k] += 1
                continue
            starts.insert(j, t0)
            ends.insert(j, t1)
            kept.append((k, i))
    else:
        kept = [(k, i) for _, _, _, k, i in rows]
    cols = lambda a: np.array([getattr(books[k], a)[i] for k, i in kept])
    t_in = cols("t_in") if kept else np.array([], dtype=np.int64)
    o = np.argsort(t_in, kind="stable")
    m = Trades(t_in[o], cols("t_out")[o], cols("side")[o], cols("pnl1")[o], cols("stop")[o], cols("mae1")[o],
               cols("risk")[o], np.array([k for k, _ in kept], dtype=np.int64)[o], [b.names[0] if b.names else str(i) for i, b in enumerate(books)])
    m.day = session_day(m.t_out) if len(m) else np.array([], dtype=np.int64)
    return m, dropped


# ----------------------------------------------------------------------------------------------- account replay
def _trade_day(st, trades, P, rules):
    """Trade one session. st mutated. Returns 'breach' or 'ok'. rules: dict(max_micros, dll, stop_line)."""
    dll = rules.get("dll")
    maxm = rules["max_micros"]
    room_f = P.get("room_f", 0.4)
    day0 = st["bal"]
    realized = 0.0
    paused = False
    for (t0, t1, pnl1, stop, mae1, risk, src) in trades:
        if paused:
            break
        room = st["bal"] - st["floor"]
        risk_pt = stop * PV
        q = int(risk // risk_pt)
        cap = int(room_f * room // risk_pt)
        q = min(q, cap, maxm)
        if dll:
            q = min(q, int((dll + realized) // risk_pt))
        if q < 1:
            # min 1 micro only if a full stop still fits the room (and the daily loss)
            if risk_pt < room and (not dll or risk_pt < dll + realized) and risk >= risk_pt * 0.5:
                q = 1
            else:
                continue
        worst = st["bal"] + q * mae1
        level = st["floor"]
        dll_level = day0 - dll if dll else -1e18
        if worst <= max(level, dll_level):
            if dll and dll_level > level:                 # soft DLL liquidates first, pause the session
                st["bal"] = dll_level
                realized = st["bal"] - day0
                paused = True
                st["traded"] = True
                continue
            st["bal"] = level
            st["traded"] = True
            return "breach"
        st["bal"] += q * pnl1
        realized = st["bal"] - day0
        st["traded"] = True
        if dll and realized <= -dll:
            paused = True
        sl = rules.get("stop_line")
        if sl is not None and (st["bal"] - st["start"]) >= sl(st, realized):
            break
    return "ok"


def _eod(st):
    st["hwm"] = max(st["hwm"], st["bal"])
    st["floor"] = min(max(st["floor"], st["hwm"] - st["mll"]), st["start"] + st["lock"])


def run_eval(spec, days, i0=0, P=None, horizon=None):
    """Replay an evaluation from session index i0 over `days` (list of trade lists). Returns dict(status pass|fail|open,
    n_days (sessions incl. idle), traded_days, profit, end_i, min_room)."""
    P = P or {}
    start = spec["start"]
    st = dict(bal=start, start=start, hwm=start, floor=start - spec["mll"], mll=spec["mll"], lock=spec["lock"], traded=False)
    cons, mind, tgt = spec["cons"], spec["min_days"], spec["target"]
    best, tdays = 0.0, 0
    stop_at_target = P.get("stop_at_target", True)

    def sl(s, realized_today):
        if not stop_at_target:
            return None
        line = tgt
        if cons:
            line = max(line, max(best, realized_today) / cons)
        return line

    rules = dict(max_micros=spec["max_micros"], dll=spec["dll"], stop_line=sl if stop_at_target else None)
    n = len(days) if horizon is None else min(len(days), i0 + horizon)
    min_room = spec["mll"]
    for i in range(i0, n):
        st["traded"] = False
        b0 = st["bal"]
        r = _trade_day(st, days[i], P, rules)
        if r == "breach":
            return dict(status="fail", n_days=i - i0 + 1, traded_days=tdays + 1, profit=st["bal"] - start, end_i=i + 1)
        if st["traded"]:
            tdays += 1
            best = max(best, st["bal"] - b0)
        _eod(st)
        min_room = min(min_room, st["bal"] - st["floor"])
        prof = st["bal"] - start
        if prof >= tgt and tdays >= mind and (not cons or best <= cons * prof + 1e-9):
            return dict(status="pass", n_days=i - i0 + 1, traded_days=tdays, profit=prof, end_i=i + 1)
    return dict(status="open", n_days=n - i0, traded_days=tdays, profit=st["bal"] - start, end_i=n)


def run_funded(spec, days, i0=0, P=None, horizon=None):
    """Replay a sim-funded account (balance 0, trailing EOD floor locking at +lock, soft DLL, payouts). Returns dict(blown,
    payouts [(day_index, gross)], net, end_i, bal)."""
    P = P or {}
    f = spec["fund"]
    st = dict(bal=0.0, start=0.0, hwm=0.0, floor=-f["mll"], mll=f["mll"], lock=f["lock"], traded=False)
    rules = dict(max_micros=f["max_micros"], dll=f["dll"], stop_line=None)
    buf = f["buffer"]
    fcons = P.get("fund_cons", f["cons"])        # P["fund_cons"]=None switches the funded best-day rule off (sensitivity)
    pays, cyc_days, cyc_start, cyc_best = [], 0, 0.0, 0.0
    first = True
    n = len(days) if horizon is None else min(len(days), i0 + horizon)
    for i in range(i0, n):
        st["traded"] = False
        b0 = st["bal"]
        r = _trade_day(st, days[i], P, rules)
        if r == "breach":
            return dict(blown=True, payouts=pays, end_i=i + 1, bal=st["bal"])
        if st["traded"]:
            cyc_days += 1
            cyc_best = max(cyc_best, st["bal"] - b0)
        _eod(st)
        pmin = f["pay_min"] if first else f["pay_next"]
        avail = st["bal"] - buf
        if avail >= pmin and cyc_days >= f["cycle_days"]:
            cprof = st["bal"] - cyc_start
            if fcons is None or (cprof > 0 and cyc_best <= fcons * cprof + 1e-9):
                pay = avail if f["pay_max"] is None else min(f["pay_max"], avail)
                st["bal"] -= pay
                pays.append((i, pay))
                first = False
                cyc_days, cyc_start, cyc_best = 0, st["bal"], 0.0
                if f["max_payouts"] and len(pays) >= f["max_payouts"] and P.get("stop_at_cap", False):
                    return dict(blown=False, payouts=pays, end_i=i + 1, bal=st["bal"])
    return dict(blown=False, payouts=pays, end_i=n, bal=st["bal"])


def lifecycle(spec, days, i0=0, P=None, horizon=None, price=None):
    """eval -> sim funded -> (blown -> buy a new eval) over the session list. Returns dict of totals."""
    P = P or {}
    price = spec["price"] if price is None else price
    price = price if price is not None else 0.0
    n = len(days) if horizon is None else min(len(days), i0 + horizon)
    i = i0
    fees = price                      # the first eval
    evals, passes, blown, gross = 1, 0, 0, 0.0
    first_pass_day = None
    while i < n:
        r = run_eval(spec, days, i, P, horizon=n - i)
        if r["status"] == "fail":
            i = r["end_i"]
            if i < n:
                fees += price
                evals += 1
            continue
        if r["status"] == "open":
            i = n
            break
        passes += 1
        if first_pass_day is None:
            first_pass_day = r["end_i"] - i0
        i = r["end_i"]
        f = run_funded(spec, days, i, P, horizon=n - i)
        gross += sum(p for _, p in f["payouts"])
        i = f["end_i"]
        if f["blown"]:
            blown += 1
            if i < n:
                fees += price
                evals += 1
    split = spec["fund"]["split"]
    return dict(net=gross * split - fees, gross=gross, fees=fees, evals=evals, passes=passes, blown=blown,
                first_pass=first_pass_day, sessions=n - i0)


# ----------------------------------------------------------------------------------------------- Monte Carlo
def block_paths(n_days, n_paths, horizon, block=5, seed=1):
    rng = np.random.default_rng(seed)
    nb = math.ceil(horizon / block)
    starts = rng.integers(0, n_days, size=(n_paths, nb))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % n_days
    return idx.reshape(n_paths, -1)[:, :horizon]


def mc_eval(spec, days, n_paths=2000, horizon=90, block=5, seed=1, P=None):
    """Block-bootstrap eval odds from the day list. Returns pass/fail/open %, pass within 10 / 20 sessions, days-to-pass
    quantiles (sessions), expected eval cost per pass (fees until a pass = price / p_pass when failing restarts)."""
    paths = block_paths(len(days), n_paths, horizon, block, seed)
    res = []
    for p in paths:
        seq = [days[j] for j in p]
        res.append(run_eval(spec, seq, 0, P))
    st = np.array([r["status"] for r in res])
    nd = np.array([r["n_days"] for r in res])
    ps = st == "pass"
    out = dict(pass_pct=100 * ps.mean(), fail_pct=100 * (st == "fail").mean(), open_pct=100 * (st == "open").mean(),
               pass10=100 * (ps & (nd <= 10)).mean(), pass20=100 * (ps & (nd <= 20)).mean(),
               fail10=100 * ((st == "fail") & (nd <= 10)).mean())
    if ps.any():
        out.update(days_p25=float(np.percentile(nd[ps], 25)), days_med=float(np.median(nd[ps])), days_p75=float(np.percentile(nd[ps], 75)))
    else:
        out.update(days_p25=None, days_med=None, days_p75=None)
    pf = ps.sum() / max(1, ps.sum() + (st == "fail").sum())      # pass odds among finished evals
    price = spec["price"] or 0.0
    out["cost_per_pass"] = price / pf if pf > 0 else None
    out["pass_among_finished_pct"] = 100 * pf
    return out


def mc_lifecycle(spec, days, n_paths=1000, horizon=252, block=5, seed=2, P=None):
    """Eval -> funded lifecycle over `horizon` sessions (default 12 months): net $/month after eval fees, 80/90% split,
    odds of at least one payout, blown funded accounts per year."""
    paths = block_paths(len(days), n_paths, horizon, block, seed)
    nets, pays, blown, fees = [], [], [], []
    for p in paths:
        seq = [days[j] for j in p]
        r = lifecycle(spec, seq, 0, P)
        nets.append(r["net"]); pays.append(r["gross"] * spec["fund"]["split"]); blown.append(r["blown"]); fees.append(r["fees"])
    nets, pays = np.array(nets), np.array(pays)
    mo = horizon / SESS_PER_MONTH
    return dict(net_month=float(nets.mean() / mo), net_month_p10=float(np.percentile(nets, 10) / mo),
                net_month_p50=float(np.median(nets) / mo), net_month_p90=float(np.percentile(nets, 90) / mo),
                paid_month=float(pays.mean() / mo), fees_month=float(np.mean(fees) / mo), blown_per_year=float(np.mean(blown) * 252 / horizon),
                p_any_payout=100 * float((pays > 0).mean()), p_loss=100 * float((nets < 0).mean()))


def rolling_eval(spec, days, P=None, horizon=120, step=1):
    """Real-history replay: start an eval on every session (no resampling), run up to `horizon` sessions."""
    res = [run_eval(spec, days, i, P, horizon=horizon) for i in range(0, max(1, len(days) - 10), step)]
    st = np.array([r["status"] for r in res])
    nd = np.array([r["n_days"] for r in res])
    ps = st == "pass"
    return dict(starts=len(res), pass_pct=100 * ps.mean(), fail_pct=100 * (st == "fail").mean(), open_pct=100 * (st == "open").mean(),
                days_med=float(np.median(nd[ps])) if ps.any() else None)


def rolling_eval_split(spec, cal, days, P=None, horizon=120):
    """rolling_eval restricted to start days in each period."""
    out = {}
    dd = pd.to_datetime(np.array(cal) * 86400, unit="s")
    marks = {"2021-25": dd < pd.Timestamp("2026-01-01"),
             "H1 2026": (dd >= pd.Timestamp("2026-01-01")) & (dd < pd.Timestamp("2026-07-01")),
             "H2 2026": dd >= pd.Timestamp("2026-07-01")}
    for k, m in marks.items():
        starts = [i for i in np.where(np.asarray(m))[0] if i < len(days) - 10]
        if not starts:
            continue
        res = [run_eval(spec, days, i, P, horizon=horizon) for i in starts]
        st = np.array([r["status"] for r in res]); nd = np.array([r["n_days"] for r in res]); ps = st == "pass"
        out[k] = dict(starts=len(res), pass_pct=100 * ps.mean(), fail_pct=100 * (st == "fail").mean(),
                      days_med=float(np.median(nd[ps])) if ps.any() else None)
    return out
