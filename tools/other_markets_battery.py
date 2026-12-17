"""AMT / Market Profile battery on another CME market (MGC gold, MCL crude, M2K Russell, MYM Dow, 6E / M6E euro, ZN / 10Y; ES
as a demo), one command: the 7 pre-registered day-1215 AMT rules (research/day-1215-amt/amt.py: ORR, OTD, ONI, NPOC, BALGO,
BALFAIL, VMIG), tonight's TPO rules (research/edge_1217/tpo.py) and the research helper's other-market rules
(research/edge_1217/xmarket.py, "XM" rows, for the markets in its FOR_MARKET) on the market's own session, tick, $ per point
and costs. Each optional file is skipped with a note when it is missing or fails. PAPER RESEARCH ONLY: reads data/<SYM>_5m.csv
(xmarket: <SYM>_1m.csv), writes research/other_markets/<SYM>_battery.json (+ xmarket_<SYM>.json). Never touches
live_model*.json, the live bot, amt.py / tpo.py / xmarket.py or any NQ / ES data file. docs/OTHER_MARKETS.md ("Battery").

    python -X utf8 tools/other_markets_battery.py MGC              # imports the NinjaTrader export if new, then the battery
    python -X utf8 tools/other_markets_battery.py MCL --seeds 200  # fewer coin-flip seeds (default 1000, about a second)
    python -X utf8 tools/other_markets_battery.py nq-check         # NQ through this loader = research/day-1215-amt/results.json
    python -X utf8 tools/other_markets_battery.py selftest         # the whole chain on a SYNTHETIC gold export (temp folder)
    python -X utf8 tools/other_markets_battery.py all              # every exported market (MCL MGC M2K MYM 6E) + one summary
    python -X utf8 tools/other_markets.py MGC --battery            # the same, from the LIT tool

How a market is run (pre-registered here, nothing tuned on results):
  session   the market's own "RTH" for the profile and the rules (MARKETS): M2K / MYM 09:30-16:00 ET (cash hours, as NQ), MGC
            08:20-13:30 ET (COMEX pit), MCL 09:00-14:30 ET (NYMEX pit), 6E / M6E and ZN / 10Y 08:20-15:00 ET (CME FX / CBOT pit).
            A session needs a bar at the open and >= 90% of its 5m bars (NQ: 70 of 78 = amt.py's own number). Overnight = every
            bar between the prior session's close and this open (NQ: 16:00 -> 09:30, amt.py's).
            The rules count bars FROM THE SESSION OPEN (amt.py / tpo.py bar numbers): ORR's probe = bars 0-2, OTD's drive by bar
            11, NPOC at bar 11, BALGO / BALFAIL bars 0-47, VMIG bars 1-29, TPO entries to bar 29, SHAPE at bar 6. On NQ those
            are clock times (10:30, 13:30, 12:00); on gold they are 08:20 + the same minutes, and on a 62-bar gold session
            bars 0-47 are most of the day. Accepted (documented), not re-tuned. Addendum batches of tpo.py (SPIKE / NEX) count
            NQ's 78 bars (bar 66 = 15:00), so they run only on 09:30-16:00 sessions.
  scale     k = the market's median 5m ATR(14) / NQ's over the same 2026 Jan-Jun days (tools/other_markets.k_ratio: the LIT k).
            Volume-profile bin = NQ's 1 pt x k on the tick grid (>= 1 tick); risk window 4 x k .. 120 x k points (NQ 4 .. 120).
            Stops stay 1 tick beyond the extreme (the market's tick). The TPO row (tpo.py: ADR14 / 40 on the tick grid, >= 4
            ticks) follows the market's tick and range by itself.
  money     $ per point and tick of the contract the owner would trade, cost = commission + 1 tick slippage each side, per
            round trip. amt.py's / tpo.py's module numbers (TICK, PV, COST, MIN_RISK, MAX_RISK; COST_MINI = COST: no mini
            lever off NQ) are swapped for one `with` block and NQ's are ALWAYS put back (finally), on private copies of the two
            files, so neither file is edited and NQ runs stay identical (nq-check, tests/test_other_markets_battery.py).
  spans     2026 Jan-Jun (pick), 2026 Jul-Oct (check), 2021-25 when the export reaches back (>= 250 sessions), Nov-Dec 2026
            shown (not in the bar). Per rule and span: trades, trades/week, win %, PF, net $ and $/month per contract, max DD
            (amt.stats), MFFU Builder eval (amt.eval_sim's: 25K +$1,500 / $1,000, 50K +$3,000 / $2,000 EOD trailing, floor locks
            at +$100, open losses count, risk 0.4 x room; capped at 20 / 40 micros as tpo.py).
  placebo   the same signals with coin-flip directions (stop / target mirrored at the same distances, each file's own flip),
            p = share of seeds whose total net >= the rule's; Holm over every candidate rule run on the market.
  verdict   PASS = net > 0 and PF >= 1.15 in 2026 H1, 2026 H2 (Jul-Oct) and 2021-25 when present, >= 10 trades in each 2026
            half, 2-4 trades/week in each 2026 half (a TPO candidate may get there inside PORT, tpo.py's design), AND the
            coin-flip Holm p < 0.05 (the AMT / TPO lane bar). WEAK = the money bar is met but the coin flip cannot rule out
            luck. FAIL = anything else (reasons in the json). CONTROL = tpo.py's controls, reported, never picked. XM rows:
            xmarket.py's own bar and Holm (within each candidate's variants) decide, via its passes_bar. A PASS is a report
            for the lead / owner, never a switch.
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import datetime as dt
import importlib.util
import json
import os
import sys
import time
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from engine import lit_markets as IN  # noqa: E402
from engine.data import from_frame  # noqa: E402
from tools import nt_import as NI  # noqa: E402
from tools import other_markets as OM  # noqa: E402

DATA = NI.DATA
OUT_DIR = OM.OUT_DIR
AMT_PATH = os.path.join(ROOT, "research", "day-1215-amt", "amt.py")
AMT_RESULTS = os.path.join(ROOT, "research", "day-1215-amt", "results.json")
TPO_PATH = os.path.join(ROOT, "research", "edge_1217", "tpo.py")
TPO_RESULTS = os.path.join(ROOT, "research", "edge_1217", "results_tpo.json")
XM_PATH = os.path.join(ROOT, "research", "edge_1217", "xmarket.py")
NUMS = ("TICK", "PV", "COST", "MIN_RISK", "MAX_RISK")
SEEDS = 1000                      # the placebo re-walks only the flipped side of each signal: 1,000 seeds take about a second
CAPS = (20, 40)                   # eval size caps in micros (25K, 50K), research/edge_1217/tpo.py
SPANS = {"2021-25": ("2021-01-01", "2025-12-31"), "2026H1": ("2026-01-01", "2026-06-30"),
         "2026H2": ("2026-07-01", "2026-10-31"), "NovDec": ("2026-11-01", "2026-12-31")}
BAR_SPANS = ("2021-25", "2026H1", "2026H2")          # the spans of the bar (Nov-Dec is shown only)
HALVES = ("2026H1", "2026H2")
MIN_SESS = {"2021-25": 250, "2026H1": 60, "2026H2": 60, "NovDec": 10}   # sessions for a span to count as "in the export"
PF_MIN, N_MIN, TPW, P_MAX = 1.15, 10, (2.0, 4.0), 0.05
QUIET = lambda *a, **k: None  # noqa: E731


def _module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


AMT = _module("battery_amt", AMT_PATH)        # a private copy of amt.py: its NQ numbers are swapped only inside numbers()
NQ_NUMS = {n: getattr(AMT, n) for n in NUMS}   # amt.py's own values: 0.25, 2.0, 2.90, 4.0, 120.0


# ================================================================================================ markets (pre-registered)
@dataclass(frozen=True)
class Mkt:
    sym: str            # data file prefix (data/<SYM>_5m.csv) = the NinjaTrader export's root
    trade: str          # the contract the $ are for: the micro the owner would trade (ZN: no micro on its price scale)
    name: str
    tick: float         # the traded contract's price increment: stops 1 tick beyond, 1 tick slippage each side
    pv: float           # $ per point per traded contract
    comm: float         # $ per round trip (MFFU)
    note: str           # where the commission comes from; ESTIMATE = check MFFU's commission table and pass --comm
    sess: tuple         # (open, close) in ET minutes: the session used as "RTH" for the profile and the rules
    sess_note: str

    @property
    def cost(self) -> float:
        """$ per round trip: commission + 1 tick slippage each side (NQ: 1.90 + 2 x 0.25 x 2 = 2.90 = amt.py's COST)."""
        return round(self.comm + 2 * self.tick * self.pv, 4)

    @property
    def last_min(self) -> int:
        return self.sess[1] - 5                 # the last 5m bar's open (NQ 15:55 = 955, amt.py's)

    @property
    def bars(self) -> int:
        return (self.sess[1] - self.sess[0]) // 5

    @property
    def min_bars(self) -> int:
        return int(0.9 * self.bars)             # NQ 78 -> 70 (amt.py's), gold 62 -> 55, crude 66 -> 59, 6E / ZN 80 -> 72


_EQ = (570, 960)          # 09:30-16:00 ET equity cash hours (amt.py's RTH)
_PIT = (500, 900)         # 08:20-15:00 ET: CME FX and CBOT Treasury pit hours
_EST = "ESTIMATE: no MFFU price on file for this contract (MNQ's $1.90 used); check MFFU's commission table and pass --comm"


def _lit(sym, sess, sess_note):
    """From engine/lit_markets.py SPECS (tick, $ per point, commission and its note: MGC / MCL $2.40 = its ESTIMATE)."""
    s = IN.SPECS[sym]
    return Mkt(sym, s.micro, s.name, s.tick, s.pv, s.comm, s.comm_note, sess, sess_note)


MARKETS = {
    "NQ": Mkt("NQ", "MNQ", "Micro E-mini Nasdaq-100", 0.25, 2.0, 1.90,
              "MFFU confirmed $1.90 (research/lit/mffu_rules.json commission_rt); with the slippage = amt.py's $2.90", _EQ,
              "cash hours, amt.py's RTH"),
    "M2K": _lit("M2K", _EQ, "cash hours, as NQ"),
    "MYM": Mkt("MYM", "MYM", "Micro E-mini Dow ($0.50 x the index)", 1.0, 0.5, 1.90,
               "same CME equity-micro fees as MNQ (MFFU $1.90); check MFFU's commission table", _EQ,
               "cash hours, as NQ"),
    "MGC": _lit("MGC", IN.SPECS["MGC"].pit, "COMEX gold pit hours, engine/lit_markets.py"),
    "MCL": _lit("MCL", IN.SPECS["MCL"].pit, "NYMEX crude pit hours, engine/lit_markets.py"),
    "6E": Mkt("6E", "M6E", "Euro FX prices, scored as the E-micro EUR/USD (M6E: 12,500 EUR, tick 0.0001 = $1.25)", 0.0001, 12500.0,
              1.90, _EST, _PIT, "CME FX pit hours"),
    "M6E": Mkt("M6E", "M6E", "E-micro EUR/USD (12,500 EUR, tick 0.0001 = $1.25)", 0.0001, 12500.0, 1.90, _EST, _PIT,
               "CME FX pit hours"),
    "ZN": Mkt("ZN", "ZN", "10-Year T-Note (no micro on its price scale: 1 ZN, tick 1/64 = $15.625)", 1 / 64, 1000.0, 4.68,
              "ESTIMATE: MFFU's full-size NQ price ($4.68) used; check MFFU's commission table and pass --comm", _PIT,
              "CBOT Treasury pit hours"),
    "10Y": Mkt("10Y", "10Y", "Micro 10-Year Yield (quoted in yield: $1,000 x yield points, tick 0.001 = $1)", 0.001, 1000.0, 1.90,
               _EST, _PIT, "CBOT Treasury pit hours"),
    "ES": Mkt("ES", "MES", "Micro E-mini S&P 500 ($5 x the index; data/ES_5m.csv = the TradingView ES1! file)", 0.25, 5.0, 1.90,
              "same CME equity-micro fees as MNQ (MFFU $1.90)", _EQ, "cash hours, as NQ"),
}
READ_ONLY = ("NQ", "ES")      # the repo's own TradingView / PC files: read as they are, never re-imported from an export


def market(sym: str, comm: float | None = None) -> Mkt:
    m = MARKETS[sym.upper()]
    return m if comm is None else replace(m, comm=float(comm), note="given on the command line")


def _hhmm(mins: int) -> str:
    return f"{mins // 60:02d}:{mins % 60:02d}"


def k_of(m: Mkt, path: str) -> dict:
    """k = the market's median 5m ATR(14) / NQ's on common 2026 Jan-Jun days (tools/other_markets.k_ratio); NQ = 1."""
    if m.sym == "NQ":
        return {"k": 1.0, "how": "NQ is the reference", "days": 0}
    df = pd.read_csv(path)
    df = df[~((df["high"] == df["low"]) & (df["volume"] <= 0))]
    return OM.k_ratio(from_frame(m.sym, "5m", df))


def scaled(m: Mkt, k: float) -> dict:
    """Profile bin and risk window in the market's points (NQ at k = 1: bin 1.0, risk 4 .. 120 = amt.py's)."""
    return {"bin": max(m.tick, IN.to_tick(1.0 * k, m.tick)), "min_risk": IN.to_tick(4.0 * k, m.tick),
            "max_risk": IN.to_tick(120.0 * k, m.tick)}


# ================================================================================================ sessions -> amt.py Day objects
def profile(H, L, V, b: float = 1.0):
    """amt.profile on bins of b price units: prices counted in bins (H / b), the result back in price (x b). b = 1.0 is amt.py's
    own call (NQ: 1-point bins)."""
    if b == 1.0:
        return AMT.profile(H, L, V)
    poc, vah, val = AMT.profile(np.round(H / b, 6), np.round(L / b, 6), V)
    return poc * b, vah * b, val * b


def load_days(path: str, open_min: int = 570, last_min: int = 955, min_bars: int = 70, bin_size: float = 1.0,
              min_on: int = 60) -> list:
    """amt.load() for any session: bars opening open_min .. last_min ET (NQ 570 .. 955), Mon-Fri, a session needs its first bar
    at open_min and >= min_bars bars; volume profile on bin_size bins; overnight = bars after the prior session's close
    (last_min + 5) up to this open (>= min_on bars); prior session <= 4 calendar days back; ADR = mean range of the prior 14
    sessions (needs 10). With NQ's numbers every Day equals amt.load()'s (nq-check, the test)."""
    d = pd.read_csv(path)
    if not d["time"].is_monotonic_increasing or d["time"].duplicated().any():
        d = d.sort_values("time").drop_duplicates("time", keep="last").reset_index(drop=True)
    et = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York")
    hm = (et.dt.hour * 60 + et.dt.minute).to_numpy()
    date = et.dt.date.astype(str).to_numpy()
    O, H, L, C, V = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    sess = (hm >= open_min) & (hm <= last_min) & (et.dt.weekday.to_numpy() < 5)
    rows = collections.OrderedDict()
    for i in np.flatnonzero(sess):
        rows.setdefault(date[i], []).append(i)
    after = last_min + 5
    days, prev_last, prev_day = [], None, None
    for ds, ii in rows.items():
        ii = np.array(ii)
        if hm[ii[0]] != open_min or len(ii) < min_bars:
            prev_last, prev_day = None, None
            continue
        x = AMT.Day()
        x.date = ds
        x.o, x.h, x.l, x.c, x.v = O[ii], H[ii], L[ii], C[ii], V[ii]
        x.poc, x.vah, x.val = profile(x.h, x.l, x.v, bin_size)
        x.prev = None
        x.on_h = x.on_l = None
        x.on_c = None
        if prev_day is not None and (dt.date.fromisoformat(ds) - dt.date.fromisoformat(prev_day.date)).days <= 4:
            on = np.arange(prev_last + 1, ii[0])
            on = on[(hm[on] >= after) | (date[on] == ds)]      # after the prior close, before today's open
            if len(on) >= min_on:
                x.prev = prev_day
                x.on_h, x.on_l, x.on_c = H[on].max(), L[on].min(), C[on]
        days.append(x)
        prev_last, prev_day = ii[-1], x
    rng = np.array([x.h.max() - x.l.min() for x in days])
    for k, x in enumerate(days):
        x.adr = rng[max(0, k - 14):k].mean() if k >= 10 else np.nan
    return days


def same_days(a: list, b: list) -> tuple:
    """(identical?, what) for two Day lists: dates, bars, profile, overnight, ADR and the prior-session links."""
    if [x.date for x in a] != [x.date for x in b]:
        return False, f"session dates differ ({len(a)} vs {len(b)})"
    for x, y in zip(a, b):
        for f in ("o", "h", "l", "c", "v"):
            if not np.array_equal(getattr(x, f), getattr(y, f)):
                return False, f"{x.date}: bars {f} differ"
        for f in ("poc", "vah", "val", "on_h", "on_l", "adr"):
            u, w = getattr(x, f), getattr(y, f)
            if not (u is None and w is None) and not (u is not None and w is not None and (u == w or (np.isnan(u) and np.isnan(w)))):
                return False, f"{x.date}: {f} {u} != {w}"
        if (x.on_c is None) != (y.on_c is None) or (x.on_c is not None and not np.array_equal(x.on_c, y.on_c)):
            return False, f"{x.date}: overnight closes differ"
        if (x.prev is None) != (y.prev is None) or (x.prev is not None and x.prev.date != y.prev.date):
            return False, f"{x.date}: prior session differs"
    return True, f"{len(a)} sessions identical"


# ================================================================================================ market numbers in a block
@contextlib.contextmanager
def numbers(m: Mkt, sc: dict, mods: list):
    """amt.py's (and tpo.py's) market numbers for market m inside the block; NQ's ALWAYS back after it, also on an error."""
    saved = []
    try:
        for mod in mods:
            vals = {"TICK": m.tick, "PV": m.pv, "COST": m.cost, "MIN_RISK": sc["min_risk"], "MAX_RISK": sc["max_risk"]}
            if hasattr(mod, "COST_MINI"):
                vals["COST_MINI"] = m.cost              # no mini lever off NQ: every contract at the micro's cost
            saved.append((mod, {n: getattr(mod, n) for n in vals}))
            for n, v in vals.items():
                setattr(mod, n, v)
        yield
    finally:
        for mod, sv in reversed(saved):
            for n, v in sv.items():
                setattr(mod, n, v)


def nq_numbers_back() -> bool:
    return all(getattr(AMT, n) == v for n, v in NQ_NUMS.items())


_TPO = {}


def tpo_module():
    """(private copy of research/edge_1217/tpo.py, None) when it is there with the interface the battery uses, else (None, why)."""
    if "mod" in _TPO:
        return _TPO["mod"], _TPO["why"]
    mod, why = None, None
    if not os.path.exists(TPO_PATH):
        why = "research/edge_1217/tpo.py not found: tonight's TPO rules skipped, AMT rules only"
    else:
        try:
            mod = _module("battery_tpo", TPO_PATH)
            miss = [n for n in NUMS + ("RULES", "load", "trades") if not hasattr(mod, n)]
            if miss:
                mod, why = None, f"research/edge_1217/tpo.py lacks {miss}: TPO rules skipped, AMT rules only"
        except Exception as e:  # noqa: BLE001 - the optional lane must never stop the AMT battery
            mod, why = None, f"research/edge_1217/tpo.py does not load ({type(e).__name__}: {e}): TPO rules skipped"
    _TPO.update(mod=mod, why=why)
    return mod, why


def tpo_batches(tpo, m: Mkt) -> tuple:
    """[(batch, rules, candidates, controls)] to run on market m, notes for the batches left out."""
    B = getattr(tpo, "BATCHES", None) or {"1": (tpo.RULES, getattr(tpo, "CANDIDATES", tpo.RULES), getattr(tpo, "CONTROLS", ()), None)}
    run, notes = [], []
    for name, spec in B.items():
        rules, cands, ctrls = spec[0], spec[1], spec[2]
        if tuple(rules) != tuple(tpo.RULES) and m.sess != _EQ:
            notes.append(f"TPO addendum {name} {list(rules)} skipped: written for NQ's 78-bar 09:30-16:00 session "
                         f"(bar numbers = clock times), this session is {_hhmm(m.sess[0])}-{_hhmm(m.sess[1])} ET")
            continue
        run.append((name, tuple(rules), tuple(cands), tuple(ctrls)))
    return run, notes


_XM = {}


def xmarket_module():
    """(private copy of research/edge_1217/xmarket.py, None) when it is there, else (None, why)."""
    if "mod" in _XM:
        return _XM["mod"], _XM["why"]
    mod, why = None, None
    if not os.path.exists(XM_PATH):
        why = "research/edge_1217/xmarket.py not found: the helper's other-market rules skipped"
    else:
        try:
            mod = _module("battery_xmarket", XM_PATH)
            miss = [n for n in ("run", "load", "MARKETS", "FOR_MARKET") if not hasattr(mod, n)]
            if miss:
                mod, why = None, f"research/edge_1217/xmarket.py lacks {miss}: its rules skipped"
        except Exception as e:  # noqa: BLE001 - an optional lane must never stop the AMT battery
            mod, why = None, f"research/edge_1217/xmarket.py does not load ({type(e).__name__}: {e}): its rules skipped"
    _XM.update(mod=mod, why=why)
    return mod, why


def xmarket_lane(m: Mkt, data_dir: str, seeds: int, out_dir: str, write: bool) -> tuple:
    """The research helper's other-market rules (research/edge_1217/xmarket.py: C02 pit-open drive, C03 crude EIA, C07 FX fix,
    C09 6E London break, C10 round numbers) when xmarket.FOR_MARKET has the market: ({"XM C02-a": row, ...}, info). Its own
    bar and Holm (within each candidate's variants); its passes_bar decides PASS. Bars: <SYM>_1m.csv (the NinjaTrader import),
    NQ on 5m (the repo's NQ_1m.csv is one year only). The battery's commission (--comm) is used for its rows too."""
    xm, why = xmarket_module()
    if xm is None:
        return {}, {"skipped": why}
    xs = getattr(xm, "ALIASES", {}).get(m.sym, m.sym)
    if xs not in xm.FOR_MARKET:
        return {}, {"skipped": f"xmarket.py has no rules for {m.sym}"}
    tf = "5m" if m.sym == "NQ" or not os.path.exists(os.path.join(data_dir, f"{m.sym}_1m.csv")) else "1m"
    saved = dict(xm.MARKETS[xs])
    try:
        xm.MARKETS[xs]["comm"] = m.comm
        if write:
            os.makedirs(out_dir, exist_ok=True)
        B = xm.load(m.sym, data_dir, tf)           # by the battery's file name (a 6E export is data/6E_1m.csv, not M6E_1m.csv)
        x = xm.run(m.sym, data_dir=data_dir, tf=tf, seeds=seeds, bars=B, out_dir=out_dir, write=write, log=QUIET)
    except Exception as e:  # noqa: BLE001 - an optional lane must never stop the AMT battery
        return {}, {"skipped": f"xmarket.py failed on {m.sym} ({type(e).__name__}: {e})"}
    finally:
        xm.MARKETS[xs].clear()
        xm.MARKETS[xs].update(saved)
    rows = {f"XM {cid}-{v}": {"lane": "XM", "role": "xmarket", "candidate": cid, "variant": v, **r}
            for cid, vs in x["candidates"].items() for v, r in vs.items()}
    return rows, {"file": "research/edge_1217/xmarket.py", "tf": tf, "market": x.get("market"),
                  "json": f"xmarket_{x.get('market')}{'' if tf == '1m' else '_' + tf}.json" if write else None,
                  "first_day": x.get("first_day"), "last_day": x.get("last_day")}


def xm_verdict(row: dict, present: list) -> tuple:
    """xmarket.py's passes_bar decides PASS; the battery's own check gives the reasons."""
    v, why = verdict(row, present)
    if row.get("passes_bar"):
        return "PASS", [] if v == "PASS" else [f"xmarket.py's bar met (the battery's check: {why[0] if why else v})"]
    if v == "PASS":
        return "FAIL", ["xmarket.py's own bar not met"]
    return v, why


# ================================================================================================ scoring
class _FlipAll:
    """flip= for amt.trades: random() < 0.5 always, so every signal is taken the other way (stop / target mirrored)."""
    @staticmethod
    def random():
        return 0.0


def trades_and_pairs(mod, days, rule, inside) -> tuple:
    """(every trade, [(usd as traded, usd coin-flipped)] for the trades inside the spans). tpo.py's trades carry their flipped
    twin ('usd_flip'); amt.trades flips a signal when flip.random() < 0.5, so it is run once with every signal flipped and
    paired by day (one trade per rule per day)."""
    T = mod.trades(days, rule)
    TI = [t for t in T if inside(t["day"])]
    if all("usd_flip" in t for t in TI):
        return T, [(t["usd"], t["usd_flip"]) for t in TI]
    F = [t for t in mod.trades(days, rule, flip=_FlipAll()) if inside(t["day"])]
    a0, a1 = {t["day"]: t["usd"] for t in TI}, {t["day"]: t["usd"] for t in F}
    if len(a0) != len(TI) or len(a1) != len(F):
        raise ValueError(f"{rule}: more than one trade a day, the paired coin-flip placebo needs one")
    return T, [(a0.get(d, 0.0), a1.get(d, 0.0)) for d in sorted(set(a0) | set(a1))]


def placebo(pairs, seeds: int, seed: int = 1215):
    """Coin-flip placebo: each trade keeps its side or flips (p 0.5); p = (seeds with total >= the real total + 1) / (seeds + 1)."""
    if not seeds:
        return None
    if not pairs:
        return 1.0
    u0 = np.array([a for a, _ in pairs], float)
    u1 = np.array([b for _, b in pairs], float)
    real = u0.sum()
    tot = np.where(np.random.default_rng(seed).random((seeds, len(u0))) < 0.5, u1, u0).sum(axis=1)
    return round(float((int((tot >= real - 1e-6).sum()) + 1) / (seeds + 1)), 4)


def eval_sim(T, days_list, target, dd, pv, cost, cap=None, horizon=30):
    """amt.eval_sim with explicit $ per point / cost and an optional size cap (tpo.py's): MFFU Builder eval, EOD trailing floor
    locking at +$100, open losses count, micros = 0.4 x room / (risk x $ per point + cost). cap None = amt.eval_sim exactly."""
    by = {t["day"]: t for t in T}
    res = []
    for i in range(len(days_list)):
        bal, hi, out = 0.0, 0.0, None
        for n, day in enumerate(days_list[i:i + horizon], 1):
            floor = min(hi - dd, 100.0)
            t = by.get(day)
            if t is not None:
                room = bal - floor
                q = int(0.4 * room // (t["risk"] * pv + cost))
                if cap is not None:
                    q = min(q, cap)
                if q >= 1:
                    if bal + q * (t["worst"] * pv - cost) <= floor:
                        out = ("F", n)
                        break
                    bal += q * (t["pts"] * pv - cost)
            if bal >= target:
                out = ("P", n)
                break
            hi = max(hi, bal)
            if bal <= floor:
                out = ("F", n)
                break
        if out is None and i + horizon > len(days_list):
            continue
        res.append(out or ("O", horizon))
    if not res:
        return {}
    N = len(res)
    p10 = sum(1 for r, n in res if r == "P" and n <= 10)
    f10 = sum(1 for r, n in res if r == "F" and n <= 10)
    p30 = sum(1 for r, n in res if r == "P")
    f30 = sum(1 for r, n in res if r == "F")
    pdays = [n for r, n in res if r == "P"]
    return {"starts": N, "pass10": round(100 * p10 / N, 1), "fail10": round(100 * f10 / N, 1), "pass30": round(100 * p30 / N, 1),
            "fail30": round(100 * f30 / N, 1), "med_days": int(np.median(pdays)) if pdays else None}


def score(T, pairs, dates, spans, m: Mkt, caps, seeds, seed) -> dict:
    row = {"spans": {}, "eval25": {}, "eval50": {}}
    for sp, (a, z) in spans.items():
        ds = [d for d in dates if a <= d <= z]
        TT = [t for t in T if a <= t["day"] <= z]
        s = AMT.stats(TT, len(ds)) if ds else {"n": 0}
        s["sessions"] = len(ds)
        row["spans"][sp] = s
        if ds:
            row["eval25"][sp] = eval_sim(TT, ds, 1500.0, 1000.0, m.pv, m.cost, caps[0])
            row["eval50"][sp] = eval_sim(TT, ds, 3000.0, 2000.0, m.pv, m.cost, caps[1])
    row["total_net"] = round(float(sum(a for a, _ in pairs)))
    row["placebo_p"] = placebo(pairs, seeds, seed)
    return row


def _tpw_ok(s) -> bool:
    return TPW[0] <= (s.get("per_wk") or 0.0) <= TPW[1]


def verdict(row: dict, present: list, port: dict | None = None) -> tuple:
    """(PASS | WEAK | FAIL | NO DATA, reasons). port = the TPO PORT row when this rule is one of its members."""
    for sp in HALVES:
        if sp not in present:
            return "NO DATA", [f"the export has no full 2026 {'Jan-Jun' if sp == '2026H1' else 'Jul-Oct'} "
                               f"({row['spans'].get(sp, {}).get('sessions', 0)} sessions, needs {MIN_SESS[sp]})"]
    why = []
    for sp in BAR_SPANS:
        if sp not in present:
            continue
        s = row["spans"][sp]
        if not s.get("n"):
            why.append(f"{sp}: no trades")
        elif s["net"] <= 0:
            why.append(f"{sp} loses (${s['net']:,})")
        elif s["pf"] is not None and s["pf"] < PF_MIN:     # pf None with net > 0 = no losing trade: infinite PF
            why.append(f"{sp} PF {s['pf']} < {PF_MIN}")
    for sp in HALVES:
        s = row["spans"][sp]
        if s.get("n", 0) < N_MIN:
            why.append(f"{sp}: {s.get('n', 0)} trades (needs >= {N_MIN})")
    if not all(_tpw_ok(row["spans"][sp]) for sp in HALVES):
        if not (port and all(_tpw_ok(port["spans"][sp]) for sp in HALVES)):
            why.append("trades/week " + " | ".join(f"{row['spans'][sp].get('per_wk', 0)}" for sp in HALVES)
                       + f" (needs {TPW[0]:g}-{TPW[1]:g} in each 2026 half)")
    if why:
        return "FAIL", why
    p = row.get("holm_p", row.get("placebo_p"))
    if p is not None and p < P_MAX:
        return "PASS", []
    return "WEAK", [f"coin-flip placebo p {row.get('placebo_p')} (Holm {row.get('holm_p')}): not below {P_MAX}, could be luck"]


# ================================================================================================ the battery
def run(sym: str, data_dir: str = DATA, seeds: int = SEEDS, comm: float | None = None, out_dir: str = OUT_DIR,
        spans: dict | None = None, end: str | None = None, caps=CAPS, lanes=("AMT", "TPO", "XM"), write: bool = True,
        log=print) -> dict:
    m = market(sym, comm)
    spans = dict(spans or SPANS)
    path = os.path.join(data_dir, f"{m.sym}_5m.csv")
    t0 = time.time()
    kk = k_of(m, path)
    sc = scaled(m, kk["k"])
    days = load_days(path, m.sess[0], m.last_min, m.min_bars, sc["bin"])
    if end:
        days = [x for x in days if x.date <= end]
    if not days:
        raise ValueError(f"{m.sym}: no {_hhmm(m.sess[0])}-{_hhmm(m.sess[1])} ET session with >= {m.min_bars} 5m bars in {path}")
    dates = [x.date for x in days]
    sess_n = {sp: sum(1 for d in dates if a <= d <= z) for sp, (a, z) in spans.items()}
    present = [sp for sp, n in sess_n.items() if n >= MIN_SESS.get(sp, 1)]
    inside = lambda day: any(a <= day <= z for a, z in spans.values())  # noqa: E731
    res = {"sym": m.sym, "made": time.strftime("%Y-%m-%d %H:%M"), "what": "AMT / Market Profile battery (paper research only)",
           "market": {**m.__dict__, "cost": m.cost, "comm_estimate": "ESTIMATE" in m.note},
           "session": {"open": _hhmm(m.sess[0]), "close": _hhmm(m.sess[1]), "bars": m.bars, "min_bars": m.min_bars,
                       "note": m.sess_note, "bar_numbers": "counted from the session open (amt.py / tpo.py windows)"},
           "k": kk, "scaled": sc, "data": {"file": os.path.relpath(path, ROOT) if path.startswith(ROOT) else path,
                                            "first": dates[0], "last": dates[-1], "sessions": len(dates), "spans": sess_n,
                                            "present": present},
           "spans": spans, "bar": {"spans": list(BAR_SPANS), "pf_min": PF_MIN, "trades_min_each_2026_half": N_MIN,
                                   "trades_week": list(TPW), "holm_p_max": P_MAX},
           "seeds": seeds, "eval_caps_micros": list(caps), "lanes": {}, "notes": [], "rules": {}}
    if "2021-25" not in present:
        res["notes"].append(f"2021-25 not in the export ({sess_n.get('2021-25', 0)} sessions): not checked")
    R = {}
    tpo, why = tpo_module() if "TPO" in lanes else (None, "TPO lane not asked for")
    mods = [AMT] + ([tpo] if tpo is not None else [])
    with numbers(m, sc, mods):
        if "AMT" in lanes:
            for rule in AMT.RULES:
                T, pairs = trades_and_pairs(AMT, days, rule, inside)
                R[f"AMT {rule}"] = {"lane": "AMT", "role": "candidate", **score(T, pairs, dates, spans, m, caps, seeds, 1215)}
            res["lanes"]["AMT"] = {"file": "research/day-1215-amt/amt.py", "rules": list(AMT.RULES), "sessions": len(days)}
        if tpo is not None:
            try:
                tdays = tpo.load(path, open_min=m.sess[0], close_min=m.last_min, min_bars=m.min_bars)
            except Exception as e:  # noqa: BLE001 - the optional lane must never stop the AMT battery
                tdays, tpo = None, None
                why = f"research/edge_1217/tpo.py load() failed on {m.sym} ({type(e).__name__}: {e}): TPO rules skipped"
        if tpo is not None:
            if end:
                tdays = [x for x in tdays if x.date <= end]
            tdates = [x.date for x in tdays]
            batches, notes = tpo_batches(tpo, m)
            res["notes"] += notes
            T_by, ran = {}, {}
            for name, rules, cands, ctrls in batches:
                rows = {}
                try:
                    for rule in rules:
                        T, pairs = trades_and_pairs(tpo, tdays, rule, inside)
                        T_by[rule] = T
                        rows[f"TPO {rule}"] = {"lane": "TPO", "batch": name, "role": "control" if rule in ctrls else "candidate",
                                               **score(T, pairs, tdates, spans, m, caps, seeds, 1217)}
                except Exception as e:  # noqa: BLE001 - one tpo.py batch failing skips that batch only
                    res["notes"].append(f"TPO batch {name} {list(rules)} failed on {m.sym} ({type(e).__name__}: {e}): skipped")
                    continue
                R.update(rows)
                ran[name] = list(rules)
            # PORT (tpo.py's design): the batch-1 candidates with net > 0 and PF >= 1.10 in 2026 Jan-Jun, one position a day
            c1 = [r for r in getattr(tpo, "CANDIDATES", ()) if f"TPO {r}" in R]
            pick = [r for r in c1 if R[f"TPO {r}"]["spans"].get("2026H1", {}).get("n", 0)
                    and R[f"TPO {r}"]["spans"]["2026H1"]["net"] > 0 and (R[f"TPO {r}"]["spans"]["2026H1"]["pf"] or 99) >= 1.10]
            if pick and hasattr(tpo, "portfolio"):
                PT = tpo.portfolio(T_by, pick)
                pp = [(t["usd"], t.get("usd_flip", t["usd"])) for t in PT if inside(t["day"])]
                R["TPO PORT"] = {"lane": "TPO", "batch": "1", "role": "derived", "members": pick,
                                 **score(PT, pp, tdates, spans, m, caps, seeds, 1217)}
            res["lanes"]["TPO"] = {"file": "research/edge_1217/tpo.py", "sessions": len(tdays), "batches": ran,
                                   "port_members": pick}
    if tpo is None and "TPO" in lanes:
        res["lanes"]["TPO"] = {"skipped": why}
        res["notes"].append(why)
    if "XM" in lanes:
        xr, info = xmarket_lane(m, data_dir, seeds, out_dir, write)
        R.update(xr)
        res["lanes"]["XM"] = info
        if "skipped" in info and "has no rules" not in info["skipped"]:
            res["notes"].append(info["skipped"])
    cands = [k for k, r in R.items() if r["role"] == "candidate"]
    for k, a in zip(cands, AMT.holm([R[k]["placebo_p"] if R[k]["placebo_p"] is not None else 1.0 for k in cands])):
        R[k]["holm_p"] = round(a, 4)
    port = R.get("TPO PORT")
    for k, r in R.items():
        if r["role"] == "control":
            r["verdict"], r["why"] = "CONTROL", ["tpo.py control: reported, never picked"]
            continue
        if r["lane"] == "XM":
            r["verdict"], r["why"] = xm_verdict(r, present)
            continue
        inport = port is not None and r["lane"] == "TPO" and k[4:] in port.get("members", ())
        r["verdict"], r["why"] = verdict(r, present, port if inport else None)
    res["rules"] = R
    res["summary"] = {v: [k for k, r in R.items() if r["verdict"] == v] for v in ("PASS", "WEAK", "FAIL", "NO DATA", "CONTROL")}
    res["seconds"] = round(time.time() - t0, 1)
    if write:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, f"{m.sym}_battery.json"), "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    log(report(res))
    return res


def _m(v) -> str:
    return "-" if v is None else f"{v:+,}"


def report(res: dict) -> str:
    m, sc, se = res["market"], res["scaled"], res["session"]
    sp = res["data"]["spans"]
    w = max([11] + [len(k) for k in res["rules"]])
    L = [f"\n{res['sym']} AMT / Market Profile battery: {m['trade']} ${m['pv']:,g} a point, tick {m['tick']:g}, cost ${m['cost']:.2f} a "
         f"round trip (commission ${m['comm']:.2f}{' ESTIMATE' if m['comm_estimate'] else ''} + 1 tick each side)",
         f"session {se['open']}-{se['close']} ET ({se['note']}), >= {se['min_bars']} of {se['bars']} 5m bars; k {res['k']['k']:.4f} "
         f"-> profile bin {sc['bin']:g}, risk {sc['min_risk']:g} - {sc['max_risk']:g} pts",
         f"data {res['data']['first']} -> {res['data']['last']}: " + " | ".join(f"{k} {n:,}" for k, n in sp.items()) + " sessions",
         "", f"{'rule':{w}s} {'trades/wk H1|H2':>15s} {'net $ H1':>9s} {'H2':>7s} {'2021-25':>8s} {'Nov-Dec':>8s} "
             f"{'PF H1|H2|21-25':>16s} {'DD 21-25':>8s} {'p':>6s}  verdict"]
    for k, r in res["rules"].items():
        S = r["spans"]
        g = lambda s, f: S.get(s, {}).get(f)  # noqa: E731
        tpw = f"{g('2026H1', 'per_wk') or 0:.2f}|{g('2026H2', 'per_wk') or 0:.2f}"
        pf = "|".join("-" if g(s, "pf") is None else f"{g(s, 'pf'):.2f}" for s in HALVES + ("2021-25",))
        why = (r.get("why") or [""])[0] if r["verdict"] in ("FAIL", "NO DATA") else ""
        L.append(f"{k:{w}s} {tpw:>15s} {_m(g('2026H1', 'net')):>9s} {_m(g('2026H2', 'net')):>7s} {_m(g('2021-25', 'net')):>8s} "
                 f"{_m(g('NovDec', 'net')):>8s} {pf:>16s} {_m(g('2021-25', 'dd')):>8s} {str(r.get('holm_p', r['placebo_p'])):>6s}  "
                 f"{r['verdict']}{'  ' + why if why else ''}")
    for k, r in res["rules"].items():
        if r["verdict"] in ("PASS", "WEAK") and r.get("eval50"):
            e = r["eval50"]
            L.append(f"  {k} eval 50K pass / fail within 10 sessions: " + ", ".join(
                f"{s} {e.get(s, {}).get('pass10', '-')}% / {e.get(s, {}).get('fail10', '-')}%" for s in HALVES))
    L.append(f"Per 1 {m['trade']} contract, costs in. p = coin-flip placebo ({res['seeds']} seeds), Holm over the candidate "
             f"rules (controls / PORT: raw).")
    if any(r["lane"] == "XM" for r in res["rules"].values()):
        L.append("XM rows = research/edge_1217/xmarket.py (the helper's other-market candidates, "
                 f"{res['lanes']['XM'].get('tf')} bars): its own bar, Holm within each candidate's variants.")
    L.append(f"PASS = net > 0 and PF >= {PF_MIN} in 2026 H1, 2026 H2 (Jul-Oct) and 2021-25 if in the export, >= {N_MIN} trades in each "
             f"2026 half, {TPW[0]:g}-{TPW[1]:g} trades/week, p < {P_MAX}. WEAK = money bar met, could be luck. Paper research only.")
    for n in res["notes"]:
        L.append("note: " + n)
    s = res["summary"]
    nm = lambda v: f"{len(s[v])} {v}" + (f" ({', '.join(s[v])})" if s[v] and v in ("PASS", "WEAK") else "")  # noqa: E731
    L.append("VERDICT: " + ", ".join(nm(v) for v in ("PASS", "WEAK", "FAIL", "NO DATA") if s[v] or v != "NO DATA")
             + f"  -> research/other_markets/{res['sym']}_battery.json")
    return "\n".join(L)


# ================================================================================================ NQ reproduction check
def nq_check(seeds: int = SEEDS, log=print) -> dict:
    """NQ through this battery (09:30-16:00, NQ's numbers, k = 1, amt.py's spans, data cut at results.json's last day): the
    loader must equal amt.load() day by day and the 7 rules must reproduce research/day-1215-amt/results.json (trades and net $
    per micro per span, PF, win %, max DD, eval pass / fail). Placebo p: same test, other random draws (Monte Carlo noise)."""
    ref = json.load(open(AMT_RESULTS, encoding="utf-8"))
    end = ref["data_last_day"]
    m = MARKETS["NQ"]
    path = os.path.join(DATA, "NQ_5m.csv")
    a = [x for x in AMT.load(path) if x.date <= end]
    b = [x for x in load_days(path, m.sess[0], m.last_min, m.min_bars, scaled(m, 1.0)["bin"]) if x.date <= end]
    same, what = same_days(a, b)
    res = run("NQ", DATA, seeds=seeds, spans=dict(AMT.SPANS), end=end, caps=(None, None), lanes=("AMT",), write=False, log=QUIET)
    rows, exact = [], True
    for rule in AMT.RULES:
        mine, theirs = res["rules"][f"AMT {rule}"], ref["rules"][rule]
        for sp in AMT.SPANS:
            x, y = mine["spans"][sp], theirs["spans"][sp]
            keys = [k for k in y if k != "sessions"]
            eq = all(x.get(k) == y.get(k) for k in keys) and mine["eval25"][sp] == theirs["eval25"][sp] \
                and mine["eval50"][sp] == theirs["eval50"][sp]
            exact &= eq
            rows.append({"rule": rule, "span": sp, "n": [x.get("n"), y.get("n")], "net": [x.get("net"), y.get("net")],
                         "pf": [x.get("pf"), y.get("pf")], "identical": eq})
        rows[-1]["placebo_p"] = [mine["placebo_p"], theirs["placebo_p"]]
    out = {"end": end, "loader_identical": same, "loader": what, "spans_identical": exact, "rows": rows}
    L = [f"NQ check vs research/day-1215-amt/results.json (data to {end}): loader {'= amt.load(): ' if same else 'DIFFERS: '}{what}",
         f"{'rule':8s} {'span':8s} {'trades mine|json':>17s} {'net $ mine|json':>18s} {'PF mine|json':>13s}  same"]
    for r in rows:
        L.append(f"{r['rule']:8s} {r['span']:8s} {str(r['n'][0]) + '|' + str(r['n'][1]):>17s} "
                 f"{_m(r['net'][0]) + '|' + _m(r['net'][1]):>18s} {str(r['pf'][0]) + '|' + str(r['pf'][1]):>13s}  "
                 f"{'yes' if r['identical'] else 'NO'}" + (f"   placebo p {r['placebo_p'][0]} vs {r['placebo_p'][1]}" if 'placebo_p' in r else ""))
    L.append("RESULT: " + ("every span's trades, net $, PF, win %, max DD and eval numbers IDENTICAL" if exact and same
                           else "DIFFERENCES (see rows)"))
    log("\n".join(L))
    out["text"] = "\n".join(L)
    return out


# ================================================================================================ command line
def selftest(seeds: int = 200, log=print) -> dict:
    """The whole chain on a SYNTHETIC gold export (tests/synth_nt.py, as `tools/other_markets.py selftest`) in a temp folder:
    import, the battery, the json read back, amt.py's NQ numbers back. Never writes into data/ or research/."""
    import shutil
    import tempfile
    from tests import synth_nt as SN
    tmp = tempfile.mkdtemp(prefix="battery-")
    try:
        b = SN.base_bars("2026-01-02", "2026-10-16", 2400.0, 0.10, seed=11)
        SN.write_nt(b, os.path.join(tmp, "data", "MGC ##-##.Last.txt"), "America/Chicago", 0.10)
        assert OM.ensure_data("MGC", os.path.join(tmp, "data"), log=log), "the synthetic export did not import"
        res = run("MGC", os.path.join(tmp, "data"), seeds=seeds, out_dir=os.path.join(tmp, "out"), log=log)
        with open(os.path.join(tmp, "out", "MGC_battery.json"), encoding="utf-8") as fh:
            back = json.load(fh)
        assert back["rules"] and set(back["rules"]) == set(res["rules"]), "json written with every rule"
        assert nq_numbers_back(), "amt.py's NQ numbers are back"
        log(f"selftest OK: {len(back['rules'])} rules scored on the synthetic MGC export, json written, NQ numbers back")
        return back
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


ALL_MARKETS = ("MCL", "MGC", "M2K", "MYM", "6E")      # the owner's export list, crude + gold first (research/edge_1217/MARKETS.md);
#                                                      ZN is left out: MFFU lists no Treasuries. NQ / ES are not included.
# MFFU's real round trip per contract scored (Futures Instrument List 2026-08-24, quoted in research/edge_1217/MARKETS.md); the 6E
# export is scored as M6E micros here. `all` passes these so the owner needs no --comm (one market at a time: --comm overrides).
MFFU_RT = {"MCL": 1.16, "MGC": 2.20, "M2K": 1.90, "MYM": 1.90, "6E": 1.44}


def run_all(data_dir: str = DATA, seeds: int = SEEDS, out_dir: str = OUT_DIR, log=print) -> int:
    """Every market of ALL_MARKETS that has a NinjaTrader export or imported files: import if new, the battery, one summary.
    Exit 2 (with the export steps) when none has data yet."""
    done = {}
    for sym in ALL_MARKETS:
        if not (NI.find_exports(sym, data_dir) or os.path.exists(os.path.join(data_dir, f"{sym}_5m.csv"))):
            continue
        if not OM.ensure_data(sym, data_dir, log=log):
            continue
        try:
            done[sym] = (run(sym, data_dir, seeds, MFFU_RT.get(sym), out_dir, log=log) or {}).get("summary", {})
        except Exception as e:                      # one bad export must not hide the others
            log(f"{sym}: battery failed ({type(e).__name__}: {e})")
            done[sym] = {"ERROR": [str(e)]}
    if not done:
        log("No other-market export yet. In NinjaTrader: Tools > Historical Data > Export, instrument '<SYM> ##-##' "
            f"({' / '.join(ALL_MARKETS)}), Last, Minute 1, 01/01/2021 to today, save into the bot's data folder "
            "(docs/OTHER_MARKETS.md), then run this again.")
        return 2
    log("")
    log("ALL MARKETS (battery; LIT itself: tools/other_markets.py <SYM>):")
    for sym, sm in done.items():
        if "ERROR" in sm:
            log(f"  {sym:4s} ERROR {sm['ERROR'][0]}")
            continue
        p, w, f = sm.get("PASS", []), sm.get("WEAK", []), sm.get("FAIL", [])
        log(f"  {sym:4s} {len(p)} PASS{' (' + ', '.join(p) + ')' if p else ''} | {len(w)} WEAK{' (' + ', '.join(w) + ')' if w else ''}"
            f" | {len(f)} FAIL")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="AMT / Market Profile rule battery on another market (paper research only)")
    ap.add_argument("sym", help=" | ".join(MARKETS) + " | all | nq-check | selftest")
    ap.add_argument("--data-dir", "--data", dest="data_dir", default=DATA, help="folder with <SYM>_5m.csv (default data/)")
    ap.add_argument("--seeds", type=int, default=SEEDS, help=f"coin-flip placebo seeds (default {SEEDS})")
    ap.add_argument("--comm", type=float, help="$ per round trip (MFFU's real commission for the contract)")
    ap.add_argument("--out", default=OUT_DIR, help="where <SYM>_battery.json goes (default research/other_markets)")
    a = ap.parse_args(argv)
    s = a.sym.lower()
    if s == "selftest":
        selftest(min(a.seeds, 200))
        return 0
    if s == "nq-check":
        r = nq_check(a.seeds)
        return 0 if r["loader_identical"] and r["spans_identical"] else 1
    if s == "all":
        return run_all(a.data_dir, a.seeds, a.out)
    sym = a.sym.upper()
    if sym not in MARKETS:
        ap.error("one of " + ", ".join(MARKETS) + ", nq-check, selftest")
    if sym not in READ_ONLY and not OM.ensure_data(sym, a.data_dir):   # NQ / ES files are read as they are, never re-imported
        return 2
    run(sym, a.data_dir, a.seeds, a.comm, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
