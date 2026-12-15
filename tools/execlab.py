#!/usr/bin/env python3
"""EXECUTION QUALITY LAB (night-1215-execlab, owner directive section 10). PAPER / ANALYSIS ONLY: reads files, never trades.

How good are the trades that WERE taken, from signal to fill to exit? (Missed signals are another lane: missedledger.)
Re-runnable: every run reads whatever sources exist and says which ones it used and which timestamps are still missing.

    python -X utf8 tools/execlab.py                 report (plain table) + research/night-1215/execlab/execlab.json
    python -X utf8 tools/execlab.py --feed DIR ...  also read feed day files (tools/feed_archive.py --dir DIR)
    python -X utf8 tools/execlab.py --web           also write the aggregate tools/web_public/nq/execlab.json
    python -X utf8 tools/execlab.py --json          print the result JSON instead of the table

Sources (all optional; each one missing is listed in the output, never guessed):
  1. tools/web_public/trading/trades.json  live rows: the real average entry fill (legs' fill_px), stop, target, qty, exit kind,
     and the ledger's booked $ (MODEL prices: one figure per signal, copied to every account; NOT the account's own exit fill).
  2. feed day files (tools/feed_archive.py; default research/feed_archive and the scratch copy): "at" = each account's trades
     with the MODEL entry (the price the bot priced the order from); "fq" = the PC's own fill audit (latency median, slip $,
     fill checks); "ab.h" = 'this 5m open was first checked N s after it' (bar close -> loop delay); "op" = entries not filled
     (cancelled / refused).
  3. data/pc_days/*/fills.jsonl.gz (engine/datapipe.FILL_FIELDS; on the PC, or after tools/data_pull.py): signal_t, send_t,
     ack_t, fill_t, intended_px, fill_px, exit_fill_px, filled qty, state. The ONLY source of real order-to-ack, ack-to-fill,
     exit and stop fills, partials and rejections. Absent in the cloud today.
  4. research/atlasfill/forensics.json + research/fastentry-2026-12-02/recent_fills.json: the Nov 6 - Dec 2 fill studies
     (ledger latency per fill, ticks vs model) for fills that are not in source 1.
  5. data/NQ_1m.csv (TradingView NQ1! / the PC's MNQ chart, back-adjusted: un-adjusted here with data/NQ_rolls.json): the
     intended price when no model entry is recorded (the 1m open of the entry bar: LIT enters on a 1m open, ATLAS on the
     5m close = the next open) and what price did during the delay (the entry minute's run).

Scenarios (per trade and in total, with each trade's REAL micros, MNQ $2 a point, MFFU $1.90 a micro round trip):
  backtest   entry at the intended price + 1 tick (what the backtest books), stop at the stop, target at the target
  observed   the real entry fill; exits as booked (no exit fill is recorded in the cloud: exit slip unmeasured, shown as such)
  fast       fast entry ~0.85 s instead of the measured latency: the extra beyond the backtest scales by sqrt(0.85 / latency)
             (a diffusive move); "fast_bad" keeps 80% of it (the bar-close crowd trades in the first second). Never the
             theoretical best fill: the backtest's 1 tick is always paid.
  stressed   entry: the worse of the observed fill and the bot's p90 slip; a stop exit at the worse of stop + 4 ticks and the
             stop-hit minute's extreme when the stop was hit inside the entry minute or a gap jumped it; targets unchanged.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import glob
import gzip
import json
import math
import os
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo("America/New_York")
TICK = 0.25
USD_PT = 2.0                     # MNQ: $2 a point a micro (every live lane trades MNQ micros)
TICK_USD = TICK * USD_PT         # $0.50 a tick a micro
COMM_RT = 1.90                   # MFFU "Total Cost Round Trip" MNQ (research/lit/mffu_rules.json, confirmed 2026-11-17)
BT_ENTRY_TICKS = 1.0             # the backtest already pays 1 tick on a market entry
FAST_S = 0.85                    # fast entry: the order leaves ~0.85 s after the bar close
STRESS_STOP_TICKS = 4.0
MODEL_BAND_PTS = 25.0            # a feed model entry must sit within the entry minute's range +- 25 pts, else the 1m open is used
SPIKE_RANGE_TICKS = 160.0        # entry minute range >= 40 pts = a news / open spike minute, shown apart (it moves the $ total alone)
OUT = os.path.join(ROOT, "research", "night-1215", "execlab", "execlab.json")
WEB = os.path.join(ROOT, "tools", "web_public", "nq", "execlab.json")
FEED_DIRS = (os.path.join(ROOT, "research", "feed_archive"),)

# The timestamps an execution row needs, where each lives today, and whether the cloud can see it. Kept as data so the
# CHRONOS / HERMES lanes can tick them off (the report prints the missing ones).
TIMESTAMPS = [
    ("bar_close_t", "the signal bar's close (= entry_t)", "trades.json t / fills signal_t", True),
    ("decision_t", "when the bot finished deciding (signal computed)", "not logged anywhere (signal_t is the BAR time)", False),
    ("first_check_s", "bar close -> the loop's first look at that bar", "feed ab.h text only on LATE holds (>45 s)", False),
    ("send_t", "order written / sent, per account leg", "fills.jsonl send_t (PC day folders; not in the feed)", False),
    ("ack_t", "NinjaTrader accepted / working", "fills.jsonl ack_t (file mtime; None when it filled first)", False),
    ("fill_t", "NinjaTrader's fill report", "fills.jsonl fill_t (file mtime, not the exchange time)", False),
    ("exch_fill_t", "the exchange's own fill time", "not recorded (NinjaTrader execution time not exported)", False),
    ("quote_at_send", "bid / ask when the order left", "not recorded (LE_TickRec ticks not pulled)", False),
    ("exit_send_t", "stop / target order placed or changed", "fills.jsonl stop/target rows (not in the feed)", False),
    ("exit_fill_px", "the real stop / target / close fill price", "fills.jsonl exit_fill_px; CLOSEPOSITION: none at all", False),
    ("exit_fill_t", "the real exit fill time", "fills.jsonl exit_fill_t (not in the feed)", False),
    ("filled_qty", "micros filled vs planned (partials)", "fills.jsonl filled / feed fq.fc (cut to 0 rows in every post)", False),
    ("reject_reason", "why an order was refused / cancelled", "feed op (newest one only), not per order", False),
    ("commission_usd", "the broker's real fee per fill", "not recorded (ledger books a model $2.40 a micro)", False),
    ("acct_pnl_usd", "the account's own $ for the trade (balance delta)", "not per trade (booked $ is the model's)", False),
]


# ------------------------------------------------------------------------------------------------------------- helpers
def _f(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x and abs(x) != float("inf") else None


def pct(xs, q):
    """Linear-interpolated percentile (q in 0..100) of a list; None when empty."""
    v = sorted(x for x in xs if x is not None)
    if not v:
        return None
    k = (len(v) - 1) * q / 100.0
    lo, hi = int(math.floor(k)), int(math.ceil(k))
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def dist(xs, nd=2):
    """Distribution, not an average: n, min, p10, p50, p90, p95, max (+ mean for reference)."""
    v = [x for x in xs if x is not None]
    if not v:
        return {"n": 0}
    r = lambda x: None if x is None else round(x, nd)   # noqa: E731
    return {"n": len(v), "min": r(min(v)), "p10": r(pct(v, 10)), "p50": r(pct(v, 50)), "p90": r(pct(v, 90)),
            "p95": r(pct(v, 95)), "max": r(max(v)), "mean": r(sum(v) / len(v))}


def et_str(t):
    return dt.datetime.fromtimestamp(int(t), ET).strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------------------------------------------------------- bars
class Bars:
    """1m bars, un-adjusted to the traded contract's real prices (NQ_rolls: adjusted - sum of gaps of later rolls)."""

    def __init__(self, path=None, rolls=None, since=0):
        self.b = {}
        path = path or os.path.join(ROOT, "data", "NQ_1m.csv")
        rolls = rolls if rolls is not None else self._rolls()
        self.rolls = sorted((int(r["switch_t"]), float(r["gap"])) for r in rolls)
        if os.path.exists(path):
            with open(path, newline="") as fh:
                for row in csv.DictReader(fh):
                    t = int(float(row["time"]))
                    if t < since:
                        continue
                    adj = self.adj(t)
                    self.b[t] = tuple(float(row[k]) - adj for k in ("open", "high", "low", "close"))
        self.ts = sorted(self.b)

    @staticmethod
    def _rolls():
        p = os.path.join(ROOT, "data", "NQ_rolls.json")
        try:
            return json.load(open(p)).get("rolls") or []
        except (OSError, ValueError):
            return []

    def adj(self, t):
        return sum(g for st, g in self.rolls if st > t)

    def get(self, t):
        return self.b.get(int(t))

    def after(self, t0, t1):
        i = bisect.bisect_left(self.ts, int(t0))
        j = bisect.bisect_right(self.ts, int(t1))
        return [(t, self.b[t]) for t in self.ts[i:j]]


# ------------------------------------------------------------------------------------------------------------- sources
def load_live(path=None):
    path = path or os.path.join(ROOT, "tools", "web_public", "trading", "trades.json")
    try:
        d = json.load(open(path))
    except (OSError, ValueError):
        return []
    return [t for t in d.get("trades") or [] if t.get("src") == "live" and t.get("t") and t.get("e")]


ACCT_IDS = {"z50k": ("mffu50k_eval", "lit", "zlarior"), "z25k2": ("b25k_2",), "atlas25f": ("atlas",), "rapid25": ("rapid",),
            "rapid2": ("rapid2",)}


def load_feed(dirs):
    """Feed day files -> {"model": {(pc_id, entry_t): (dir, model_entry, stop)}, "late_s": [...], "op": [...], "fq": {...}}."""
    model, late, ops, fq, n = {}, {}, {}, None, 0
    files = []
    for d in dirs:
        files += sorted(glob.glob(os.path.join(d, "*.jsonl.gz")))
    for p in files:
        try:
            lines = gzip.open(p, "rt").read().splitlines()
        except (OSError, EOFError):
            continue
        for ln in lines:
            try:
                m = json.loads(ln).get("msg") or {}
            except ValueError:
                continue
            if not isinstance(m, dict):
                continue
            n += 1
            for h in ((m.get("ab") or {}).get("h") or []):
                txt = str(h[2]) if len(h) > 2 else ""
                if "first checked" in txt:
                    try:
                        late[int(h[0])] = int(txt.split("first checked")[1].split("s after")[0])
                    except (ValueError, IndexError):
                        pass
            x = m.get("x") or {}
            for a in ((x.get("at") or {}).get("a") or []):
                for tr in a.get("tr") or []:
                    try:
                        et_, d_, e_, s_ = int(tr[0]), int(tr[2]), float(tr[4]), float(tr[5])
                    except (TypeError, ValueError, IndexError):
                        continue
                    if (s_ - e_) * d_ < 0:          # stop on the right side only (the ATLAS slot's 'at' entry is not a price)
                        model[(a.get("id"), et_)] = (d_, e_, s_)
            for k, v in (x.get("op") or {}).items():
                if isinstance(v, list) and len(v) > 1:
                    ops[(k, v[0])] = str(v[1])[:80]
            if x.get("fq"):
                fq = x["fq"]
    return {"posts": n, "files": len(files), "model": model, "late_s": late, "op": [{"lane": k[0], "t": k[1], "why": v} for k, v in ops.items()],
            "fq": fq}


def load_fills(pc_days=None):
    """The PC's own fill rows (engine/datapipe.FILL_FIELDS). Returns [] in the cloud (no day folders)."""
    pc_days = pc_days or os.path.join(ROOT, "data", "pc_days")
    out = []
    for p in sorted(glob.glob(os.path.join(pc_days, "*", "fills.jsonl.gz"))):
        try:
            out += [json.loads(x) for x in gzip.open(p, "rt") if x.strip()]
        except (OSError, ValueError, EOFError):
            continue
    return out


def load_prior():
    """Older measured fills that trades.json does not carry (latency per fill, ticks vs model)."""
    out = []
    p = os.path.join(ROOT, "research", "atlasfill", "forensics.json")
    try:
        for f in json.load(open(p)).get("fills") or []:
            out.append({"src": "atlasfill", "day": f["day"], "bot": f["bot"], "q": int(f.get("qty") or 1),
                        "ticks_vs_open": f.get("ticks_vs_open"), "ticks_vs_model": f.get("ticks_vs_model"), "latency_s": f.get("latency_s"),
                        "share_of_fav1": f.get("share_of_fav1")})
    except (OSError, ValueError, KeyError):
        pass
    p = os.path.join(ROOT, "research", "fastentry-2026-12-02", "recent_fills.json")
    try:
        for f in json.load(open(p)).get("at_rows") or []:
            if f.get("ticks_vs_open") is not None:
                out.append({"src": "fastentry", "day": str(f["when_et"])[:10], "bot": "?", "q": int(f.get("micros") or 1),
                            "ticks_vs_open": f["ticks_vs_open"], "ticks_vs_model": f["ticks_vs_open"], "latency_s": None})
    except (OSError, ValueError, KeyError):
        pass
    return out


# ------------------------------------------------------------------------------------------------------------ analysis
def fills_timing(fills):
    """Real delays from the PC's fill rows: signal->send, send->ack, ack->fill, send->fill; partials; rejections; exit slips."""
    sig_send, send_ack, ack_fill, send_fill, ent_slip, stop_slip, tgt_slip = [], [], [], [], [], [], []
    partial = reject = n_ent = 0
    for r in fills:
        leg = r.get("leg")
        st, se, ak, fi = (_f(r.get(k)) for k in ("signal_t", "send_t", "ack_t", "fill_t"))
        if leg == "entry":
            n_ent += 1
            if st and se:
                sig_send.append(se - st)
            if se and ak:
                send_ack.append(ak - se)
            if ak and fi:
                ack_fill.append(fi - ak)
            if se and fi:
                send_fill.append(fi - se)
            if _f(r.get("slip_ticks")) is not None:
                ent_slip.append(_f(r["slip_ticks"]))
            q, fq = _f(r.get("qty")), _f(r.get("filled"))
            if q and fq is not None and 0 < fq < q:
                partial += 1
            if str(r.get("state") or "").upper() in ("REJECTED", "CANCELLED") and not fq:
                reject += 1
        elif leg == "stop" and _f(r.get("slip_ticks")) is not None and r.get("fill_px") is not None:
            stop_slip.append(_f(r["slip_ticks"]))
        elif leg == "target" and _f(r.get("slip_ticks")) is not None and r.get("fill_px") is not None:
            tgt_slip.append(_f(r["slip_ticks"]))
    return {"entries": n_ent, "signal_to_send_s": dist(sig_send), "send_to_ack_s": dist(send_ack), "ack_to_fill_s": dist(ack_fill),
            "send_to_fill_s": dist(send_fill), "entry_slip_ticks": dist(ent_slip), "stop_slip_ticks": dist(stop_slip),
            "target_slip_ticks": dist(tgt_slip), "partials": partial, "rejections": reject}


def analyse_trade(t, bars, model, latency_s):
    """One live trade -> its execution row (no prices: ticks, seconds and $ only; the repo is public)."""
    d = 1 if t["side"] == "LONG" else -1
    q = int(t.get("q") or 1)
    et_ = int(t["t"])
    fill, stop, tgt = float(t["e"]), _f(t.get("s")), _f(t.get("tg"))
    b = bars.get(et_)
    ids = ACCT_IDS.get(t.get("ak"), ())
    m = next((model[(i, et_)] for i in ids if (i, et_) in model), None)
    if m is None:                                  # the same signal on another account carries the same model entry
        m = next((v for (i, tt), v in model.items() if tt == et_ and v[0] == d), None)
    if m is not None and b is not None and not (b[2] - MODEL_BAND_PTS <= m[1] <= b[1] + MODEL_BAND_PTS):
        m = None                                   # a model price nowhere near the entry minute's range is not this trade's price
    if m is not None:
        intended, isrc = m[1], "feed_model"
    elif b is not None:
        intended, isrc = b[0], "1m_open"
    else:
        intended, isrc = None, None
    row = {"day": t.get("day"), "hm": t.get("hm"), "lane": t.get("ak"), "bot": t.get("bot"), "member": t.get("m") or "", "q": q,
           "side": t["side"], "exit": (t.get("k") or "").strip(), "intended_src": isrc, "hold_s": (int(t["xt"]) - et_) if t.get("xt") else None}
    if intended is None:
        return row
    slip = (fill - intended) * d / TICK                     # + = worse for us
    extra = slip - BT_ENTRY_TICKS                           # beyond what the backtest already pays
    row.update({"entry_slip_ticks": round(slip, 2), "beyond_backtest_ticks": round(extra, 2),
                "entry_slip_usd": round(extra * TICK_USD * q, 2)})
    if b is not None:
        o, h, lo, c = b
        run = (h - o) if d == 1 else (o - lo)              # how far the entry minute ran in the trade's direction
        row["entry_min_run_ticks"] = round(run / TICK, 1)
        row["entry_min_close_ticks"] = round((c - o) * d / TICK, 1)
        row["entry_min_range_ticks"] = round((h - lo) / TICK, 1)
        if run > 0:
            row["share_of_run"] = round(((fill - o) * d) / run, 3)
    # stop: the minute that hit it (1m bars), gap / same-minute spikes = where a stop-market can fill far past the stop
    stop_bar_ticks = None
    if stop is not None and t.get("k", "").startswith("STOP") and t.get("xt"):
        for tb, (o, h, lo, c) in bars.after(et_, int(t["xt"])):
            hit = (lo <= stop) if d == 1 else (h >= stop)
            if hit:
                gap = (stop - o) * d / TICK if ((o <= stop) if d == 1 else (o >= stop)) else 0.0   # opened through the stop
                ext = (stop - lo) * d / TICK if d == 1 else (h - stop) / TICK                       # the minute's extreme past it
                row["stop_min_gap_ticks"] = round(max(gap, 0.0), 1)
                row["stop_min_extreme_ticks"] = round(max(ext, 0.0), 1)
                row["stop_same_min_as_entry"] = tb == et_
                stop_bar_ticks = max(gap, 0.0)
                break
    row["_bar_stop"] = stop_bar_ticks
    # scenarios ($ for this trade at its real micros)
    if stop is None:
        return row
    k = row["exit"]
    if k.startswith("TARGET") and tgt is not None:
        xm = tgt
    elif k.startswith("STOP") and "MOVED" not in k:
        xm = stop
    else:
        xm = _f(t.get("x"))                                 # hand close / moved stop: the ledger's own exit (model-booked)
    if xm is None:
        return row
    lat = latency_s if latency_s else 4.0
    fast_extra = extra * math.sqrt(FAST_S / lat)
    sc = {}
    for name, ent_ticks in (("backtest", BT_ENTRY_TICKS), ("observed", slip), ("fast", BT_ENTRY_TICKS + fast_extra),
                            ("fast_bad", BT_ENTRY_TICKS + 0.8 * extra)):
        ent = intended + d * ent_ticks * TICK
        sc[name] = round((xm - ent) * d * USD_PT * q - COMM_RT * q, 2)
    row["_xm"], row["_intended"], row["_d"] = xm, intended, d
    row["scen"] = sc
    return row


def _spike(r):
    return (r.get("entry_min_range_ticks") or 0) >= SPIKE_RANGE_TICKS


def stress(rows, p90_by_bot):
    for r in rows:
        if "scen" not in r:
            continue
        d, q, xm, it = r["_d"], r["q"], r["_xm"], r["_intended"]
        ent_ticks = max(r["entry_slip_ticks"], p90_by_bot.get(r["bot"], BT_ENTRY_TICKS))
        x_ticks = 0.0
        if r["exit"].startswith("STOP") and "MOVED" not in r["exit"]:
            x_ticks = STRESS_STOP_TICKS
            if r.get("stop_same_min_as_entry") or (r.get("_bar_stop") or 0) > 0:
                x_ticks = max(x_ticks, r.get("stop_min_extreme_ticks") or 0.0, r.get("_bar_stop") or 0.0)
        ent = it + d * ent_ticks * TICK
        x = xm - d * x_ticks * TICK
        r["scen"]["stressed"] = round((x - ent) * d * USD_PT * q - COMM_RT * q, 2)
        r["stress_stop_ticks"] = round(x_ticks, 1)


def run(feed_dirs=FEED_DIRS, trades_path=None, bars=None, pc_days=None):
    live = load_live(trades_path)
    feed = load_feed(feed_dirs)
    fills = load_fills(pc_days)
    live_days = {t.get("day") for t in live}
    prior_all = load_prior()                         # latency: every measured fill; slip pool: only fills NOT already in trades.json
    prior = [p for p in prior_all if p["day"] not in live_days]
    if bars is None:
        since = min((int(t["t"]) for t in live), default=0) - 86400
        bars = Bars(since=max(since, 0))
    timing = fills_timing(fills)
    lat_med = (feed.get("fq") or {}).get("ex", {}).get("la") or pct([p["latency_s"] for p in prior_all if p.get("latency_s")], 50) or 4.0
    rows = [analyse_trade(t, bars, feed["model"], lat_med) for t in sorted(live, key=lambda x: (x["t"], x.get("ak", "")))]
    p90 = {}
    for bot in ("LIT", "ATLAS"):
        v = [r["entry_slip_ticks"] for r in rows if r.get("bot") == bot and r.get("entry_slip_ticks") is not None]
        v += [p["ticks_vs_model"] for p in prior if p.get("bot") == bot and p.get("ticks_vs_model") is not None]
        p90[bot] = max(BT_ENTRY_TICKS, pct(v, 90) or BT_ENTRY_TICKS)
    stress(rows, p90)

    def by(sel):
        R = [r for r in rows if sel(r) and r.get("entry_slip_ticks") is not None]
        micro = []                                          # micro-weighted: one value per micro filled
        for r in R:
            micro += [r["entry_slip_ticks"]] * r["q"]
        scen, scen_n = {}, {}
        for k in ("backtest", "observed", "fast", "fast_bad", "stressed"):
            scen[k] = round(sum(r["scen"][k] for r in R if "scen" in r and k in r["scen"]), 2)
            scen_n[k] = round(sum(r["scen"][k] for r in R if "scen" in r and k in r["scen"] and not _spike(r)), 2)
        return {"trades": len(R), "micros": sum(r["q"] for r in R), "entry_slip_ticks": dist([r["entry_slip_ticks"] for r in R]),
                "entry_slip_ticks_per_micro": dist(micro), "beyond_backtest_usd": dist([r["entry_slip_usd"] for r in R]),
                "beyond_backtest_usd_total": round(sum(r["entry_slip_usd"] for r in R), 2),
                "worse_fills_usd": round(sum(r["entry_slip_usd"] for r in R if r["entry_slip_usd"] > 0), 2),
                "better_fills_usd": round(sum(r["entry_slip_usd"] for r in R if r["entry_slip_usd"] < 0), 2),
                "worse_fills": sum(1 for r in R if r["entry_slip_usd"] > 0),
                "spike_minute_trades": sum(1 for r in R if _spike(r)),
                "spike_minutes_usd": round(sum(r["entry_slip_usd"] for r in R if _spike(r)), 2),
                "normal_minutes": dist([r["entry_slip_ticks"] for r in R if not _spike(r)]),
                "normal_minutes_usd": round(sum(r["entry_slip_usd"] for r in R if not _spike(r)), 2),
                "commission_usd_total": round(COMM_RT * sum(r["q"] for r in R), 2),
                "entry_min_run_ticks": dist([r.get("entry_min_run_ticks") for r in R], 1),
                "share_of_run": dist([r.get("share_of_run") for r in R], 3), "scenarios_usd": scen,
                "scenarios_normal_minutes_usd": scen_n}

    stops = [r for r in rows if r.get("stop_min_extreme_ticks") is not None]
    res = {
        "made": dt.datetime.now(ET).strftime("%Y-%m-%d %H:%M ET"), "tool": "tools/execlab.py", "paper_only": True,
        "units": {"tick_usd_per_micro": TICK_USD, "comm_rt_per_micro": COMM_RT, "backtest_entry_ticks": BT_ENTRY_TICKS,
                  "fast_entry_s": FAST_S, "latency_used_s": lat_med},
        "sources": {"live_trades": len(live), "live_with_intended": sum(1 for r in rows if r.get("intended_src")),
                    "intended_from_feed_model": sum(1 for r in rows if r.get("intended_src") == "feed_model"),
                    "feed_posts": feed["posts"], "feed_files": feed["files"], "pc_fill_rows": len(fills), "prior_fills": len(prior),
                    "bars_1m": len(bars.ts)},
        "all": by(lambda r: True), "LIT": by(lambda r: r.get("bot") == "LIT"), "ATLAS": by(lambda r: r.get("bot") == "ATLAS"),
        "prior_fills": {"n": len(prior), "ticks_vs_model": dist([p.get("ticks_vs_model") for p in prior]),
                        "latency_s": dist([p.get("latency_s") for p in prior_all]),
                        "atlas_ticks_vs_model": dist([p.get("ticks_vs_model") for p in prior if p.get("bot") == "ATLAS"])},
        "delays": {"ledger_latency_s (bar open -> ledger row, upper bound on send+fill)": dist([p.get("latency_s") for p in prior_all]),
                   "pc_audit_latency_median_s": (feed.get("fq") or {}).get("ex", {}).get("la"),
                   "late_first_check_s (bar close -> first look, LATE holds only)": dist(list(feed["late_s"].values()), 0),
                   "from_pc_fill_rows": timing},
        "stops": {"stop_exits": len(stops), "same_minute_as_entry": sum(1 for r in stops if r.get("stop_same_min_as_entry")),
                  "gap_through_stop_ticks": dist([r.get("stop_min_gap_ticks") for r in stops], 1),
                  "minute_extreme_past_stop_ticks": dist([r.get("stop_min_extreme_ticks") for r in stops], 1),
                  "note": "real stop fills are NOT recorded in the cloud: these are what the 1m bar allows, not measured fills"},
        "not_filled": feed["op"], "pc_audit": (feed.get("fq") or {}).get("ex"),
        "p90_entry_ticks_by_bot": {k: round(v, 2) for k, v in p90.items()},
        "missing_timestamps": [{"field": a, "what": b, "where_today": c} for a, b, c, ok in TIMESTAMPS if not ok],
        "trades": [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows],
    }
    return res


# -------------------------------------------------------------------------------------------------------------- output
def table(res):
    L = []
    s = res["sources"]
    L.append(f"EXECUTION LAB  {res['made']}  live trades {s['live_trades']} (intended known {s['live_with_intended']}, "
             f"{s['intended_from_feed_model']} from the PC's model price), feed posts {s['feed_posts']}, PC fill rows {s['pc_fill_rows']}")
    for k in ("LIT", "ATLAS", "all"):
        g = res[k]
        e, m = g["entry_slip_ticks"], g["entry_slip_ticks_per_micro"]
        if not e.get("n"):
            continue
        sc = g["scenarios_usd"]
        L.append(f"{k:6} {g['trades']} trades / {g['micros']} micros | entry slip ticks p50 {e['p50']} p90 {e['p90']} p95 {e['p95']} "
                 f"[{e['min']}..{e['max']}] | per micro p50 {m['p50']} | $ beyond backtest {g['beyond_backtest_usd_total']:+.2f} | "
                 f"commission ${g['commission_usd_total']:.2f}")
        L.append(f"       worse fills {g['worse_fills']} = ${g['worse_fills_usd']:+.2f}, better fills ${g['better_fills_usd']:+.2f}; "
                 f"normal minutes p50 {g['normal_minutes'].get('p50')} p90 {g['normal_minutes'].get('p90')} "
                 f"= ${g['normal_minutes_usd']:+.2f}; spike-minute trades {g['spike_minute_trades']} = ${g['spike_minutes_usd']:+.2f}")
        L.append(f"       $ backtest {sc['backtest']:+.2f}  observed {sc['observed']:+.2f}  fast {sc['fast']:+.2f}  fast_bad {sc['fast_bad']:+.2f}  "
                 f"stressed {sc['stressed']:+.2f}")
        n_ = g["scenarios_normal_minutes_usd"]
        L.append(f"       normal minutes only: backtest {n_['backtest']:+.2f}  observed {n_['observed']:+.2f}  fast {n_['fast']:+.2f}  "
                 f"fast_bad {n_['fast_bad']:+.2f}  stressed {n_['stressed']:+.2f}")
    st = res["stops"]
    L.append(f"STOPS  {st['stop_exits']} stop exits, {st['same_minute_as_entry']} in the entry minute; minute extreme past the stop "
             f"(ticks) {st['minute_extreme_past_stop_ticks']}")
    L.append(f"DELAYS ledger latency s {res['delays']['ledger_latency_s (bar open -> ledger row, upper bound on send+fill)']}; "
             f"late first checks s {res['delays']['late_first_check_s (bar close -> first look, LATE holds only)']}")
    L.append("MISSING " + ", ".join(m["field"] for m in res["missing_timestamps"]))
    return "\n".join(L)


def web_view(res):
    """The aggregate the dashboard may show (no per-trade rows, no prices)."""
    keep = ("made", "units", "sources", "all", "LIT", "ATLAS", "stops", "p90_entry_ticks_by_bot")
    out = {k: res[k] for k in keep}
    out["missing_timestamps"] = [m["field"] for m in res["missing_timestamps"]]
    out["v"] = 1
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--feed", nargs="*", default=[], help="extra feed day-file folders")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--trades", default=None, help="trades.json to read (default tools/web_public/trading/trades.json)")
    ap.add_argument("--web", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    res = run(feed_dirs=list(FEED_DIRS) + list(a.feed), trades_path=a.trades)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as fh:
        json.dump(res, fh, indent=1, sort_keys=True)
    if a.web:
        os.makedirs(os.path.dirname(WEB), exist_ok=True)
        with open(WEB, "w") as fh:
            json.dump(web_view(res), fh, indent=1, sort_keys=True)
    print(json.dumps(res, indent=1) if a.json else table(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
