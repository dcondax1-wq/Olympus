"""Live / paper trading loop.

The live bot runs the *same* Engine as the backtester on a rolling window of the latest bars every poll,
so live decisions and backtest decisions can never drift apart. New entries/exits detected after the bot
was started are routed to the selected broker adapter.

Adapters
  paper       - default. Simulated fills recorded in the ledger (no external calls).
  traderspost - POSTs JSON signals to YOUR TradersPost webhook (MFFU supports TradersPost-style automation).
  tradovate   - REST skeleton for Tradovate (demo endpoint by default). Requires your own API credentials in
                environment variables; disabled unless explicitly armed. Test on demo first.
  ninjatrader - NinjaTrader 8 ATI order files (engine/ninjatrader.py): the route into the MFFU account through
                NinjaTrader Desktop. Sim101 by default; a real account needs armed + phrase + NINJATRADER_LIVE=1.

Data: no Yahoo by default (owner 2026-10-19, "no_yahoo": live_model.json / start cfg, engine/pcbars.py): history from
the TradingView exports (data/NQ_5m.csv, data/NQ_1m.csv) + the bot's own archive of NinjaTrader bars (data/nt_bars/), fresh
bars from NinjaTrader only (data_source "ninjatrader": the real CME bars ninjatrader/LE_BarFeed.cs writes). When that feed
is missing or stale, NEW entries are blocked (FEED STALE) and an open trade keeps its broker brackets; nothing falls back
to Yahoo. With "no_yahoo": false the old behaviour returns (data_source "yahoo", or Yahoo as the NinjaTrader fallback).
"""
from __future__ import annotations

import json
import math
import os
import threading
import time
import traceback
import urllib.request
from collections import deque

import pandas as pd

from .data import DATA_DIR, from_frame, load
from .instruments import PARTNER
from .model import Engine, merge_params
from . import pcbars
import datetime as _dt
from zoneinfo import ZoneInfo

import numpy as np

from .data import TF_SECONDS

YAHOO = {"NQ": "NQ=F", "ES": "ES=F"}


def _yahoo_recent(sym: str, interval="5m", period="5d") -> pd.DataFrame:
    import yfinance as yf
    df = yf.download(YAHOO[sym], period=period, interval=interval, progress=False, auto_adjust=False, prepost=True)
    if df is None or df.empty:
        return pd.DataFrame()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.rename(columns=str.lower)[["open", "high", "low", "close", "volume"]].dropna()
    idx = df.index.tz_convert("UTC") if df.index.tz is not None else df.index.tz_localize("UTC")
    secs = (idx - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)
    df = df.reset_index(drop=True)
    df.insert(0, "time", pd.Series(secs, dtype="int64").values)
    return df


class PaperAdapter:
    name = "paper"

    def __init__(self, cfg):
        self.cfg = cfg

    def send(self, action: dict):
        return {"ok": True, "adapter": "paper", "note": "simulated"}


class TradersPostAdapter:
    """Sends {ticker, action, quantity, stopLoss, takeProfit} to a TradersPost webhook URL you supply."""
    name = "traderspost"

    def __init__(self, cfg):
        self.url = cfg.get("webhook_url") or os.environ.get("TRADERSPOST_WEBHOOK", "")
        self.ticker_map = cfg.get("ticker_map", {"NQ": "MNQ1!", "ES": "MES1!"})

    def send(self, action: dict):
        if not self.url:
            return {"ok": False, "error": "no webhook url configured"}
        body = {"ticker": self.ticker_map.get(action["sym"], action["sym"]), "action": action["side"],
                "quantity": action["qty"], "orderType": "market"}
        if action.get("stop"):
            body["stopLoss"] = {"type": "stop", "stopPrice": round(action["stop"], 2)}
        if action.get("target"):
            body["takeProfit"] = {"limitPrice": round(action["target"], 2)}
        if action["side"] == "exit":
            body = {"ticker": body["ticker"], "action": "exit"}
        req = urllib.request.Request(self.url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            return {"ok": 200 <= r.status < 300, "status": r.status, "sent": body}


class TradovateAdapter:
    """Minimal Tradovate REST client (bracket orders via placeOSO). Demo environment unless TRADOVATE_ENV=live.
    Credentials come only from environment variables on your machine: TRADOVATE_USER, TRADOVATE_PASS,
    TRADOVATE_APP_ID, TRADOVATE_CID, TRADOVATE_SECRET, TRADOVATE_ACCOUNT_ID, TRADOVATE_ACCOUNT_SPEC."""
    name = "tradovate"

    def __init__(self, cfg):
        env = os.environ.get("TRADOVATE_ENV", "demo")
        self.base = "https://live.tradovateapi.com/v1" if env == "live" else "https://demo.tradovateapi.com/v1"
        self.token = None
        self.contract_map = cfg.get("contract_map", {})  # e.g. {"NQ": "MNQZ6"}

    def _post(self, path, body, auth=True):
        headers = {"Content-Type": "application/json"}
        if auth:
            headers["Authorization"] = f"Bearer {self.token}"
        req = urllib.request.Request(self.base + path, data=json.dumps(body).encode(), headers=headers)
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read().decode())

    def _auth(self):
        e = os.environ
        need = ["TRADOVATE_USER", "TRADOVATE_PASS", "TRADOVATE_APP_ID", "TRADOVATE_CID", "TRADOVATE_SECRET"]
        if any(not e.get(k) for k in need):
            raise RuntimeError("Tradovate credentials not set in environment")
        r = self._post("/auth/accesstokenrequest", {"name": e["TRADOVATE_USER"], "password": e["TRADOVATE_PASS"],
                                                     "appId": e["TRADOVATE_APP_ID"], "appVersion": "1.0",
                                                     "cid": int(e["TRADOVATE_CID"]), "sec": e["TRADOVATE_SECRET"]}, auth=False)
        self.token = r.get("accessToken")
        if not self.token:
            raise RuntimeError(f"auth failed: {r}")

    def send(self, action: dict):
        if self.token is None:
            self._auth()
        e = os.environ
        symbol = self.contract_map.get(action["sym"])
        if not symbol:
            return {"ok": False, "error": "set contract_map, e.g. {'NQ': 'MNQZ6'}"}
        if action["side"] == "exit":
            r = self._post("/order/liquidateposition", {"accountId": int(e["TRADOVATE_ACCOUNT_ID"]), "contractId": action.get("contract_id"), "admin": False})
            return {"ok": True, "resp": r}
        side = "Buy" if action["side"] == "buy" else "Sell"
        opp = "Sell" if side == "Buy" else "Buy"
        body = {"accountSpec": e["TRADOVATE_ACCOUNT_SPEC"], "accountId": int(e["TRADOVATE_ACCOUNT_ID"]), "action": side,
                "symbol": symbol, "orderQty": int(action["qty"]), "orderType": "Market", "isAutomated": True,
                "bracket1": {"action": opp, "orderType": "Limit", "price": round(action["target"], 2)},
                "bracket2": {"action": opp, "orderType": "Stop", "stopPrice": round(action["stop"], 2)}}
        return {"ok": True, "resp": self._post("/order/placeOSO", body)}


from .tradovate import TradovateAdapter as _TvAdapter  # full REST adapter with live gates (engine/tradovate.py)
from .ninjatrader import NinjaTraderAdapter as _NtAdapter  # NinjaTrader 8 order files with live gates (engine/ninjatrader.py)
from .nt_socket import make_adapter as _nt_make  # noqa: E402  the file bridge unless nt_transport "socket" on a Sim account (OFF)
ADAPTERS = {"paper": PaperAdapter, "traderspost": TradersPostAdapter, "tradovate": _TvAdapter,
            "tradovate-demo": _TvAdapter, "tradovate-live": _TvAdapter, "ninjatrader": _nt_make}
# Optional adapter capability flags, read with getattr(adapter, flag, False) (paper and Tradovate set none of them):
#   loop_tick         tick() is called at the start of every poll
#   route_stop_moves  the model's stop moves (breakeven at 1R) are sent as {"side": "modify", "stop": px}
#   route_all_exits   every model exit is routed (TIME STOP, giveback, ...), not only TIME; a flatten when flat is harmless
#   kill_flattens_all the kill switch is routed even when the model shows no position


STATE_PATH = os.path.join(DATA_DIR, "live_state.json")
# day-speed 2026-11-20: the bot's own NQ 1m / 5m history is cut to the last 150 days before the per-poll archive merge,
# de-duplicate, sort and clean (LIT and ATLAS read from lit_live.window_start: <= ~70 days). Start cfg "hist_keep_days": 0 = all.
HIST_KEEP_DAYS = 150
HIST_MIN_DAYS = 75           # a start cfg can never cut inside LIT's ~70-day window (engine/lite.MIN_HIST_DAYS, the same floor)
ET_TZ = ZoneInfo("America/New_York")
LIVE_DEFAULTS = {
    "sym": "NQ", "tf": "5m", "poll_sec": 60, "adapter": "paper", "params": {}, "armed": False,
    "data_source": "yahoo",     # yahoo (free, ~10 min delayed) | tradovate (engine.tradovate.TradovateData) | ninjatrader
                                # (LE_BarFeed CSVs, engine.ninjatrader.NinjaTraderBars); both fall back to yahoo only with
                                # no_yahoo off. no_yahoo on (the default, engine/pcbars.py): "yahoo" becomes "ninjatrader"
    "window_days": 20,          # calendar days of base bars fed to the Engine each poll (verified identical to the full run)
    "stale_polls_block": 3,     # block NEW entries once the feed has been stale this many polls in a row inside an entry window
}
STATE_VERSION = 1
LIT_MAX_LATE_S = 90            # a LIT entry (1m fill bar) first seen later than this after its fill bar opened is not chased


def _et(ts):
    return _dt.datetime.fromtimestamp(int(ts), ET_TZ)


def trading_day(ts) -> str:
    """Trading-day label: 18:00 ET rolls to the next calendar date (same convention as engine.data)."""
    return (_et(ts) + _dt.timedelta(hours=6)).strftime("%Y-%m-%d")


def unrouted_exit_skip(adapter, entry_t, now) -> str | None:
    """day-ledgerfix 2026-11-24 (livegap: a MODEL entry of Nov 16 06:20 ET the bot never routed was carried to Nov 20 10:44 ET, then
    a flatten 'in case a broker position exists' went to the live account + a $0 exit row): the model's exit of an entry THIS
    process never routed sends NO order when (1) that entry is from an earlier trading day (the session ended: no position of
    ours can be left from it; a real leg is the adapter's own reconcile) or (2) NinjaTrader shows every position of the account
    FLAT (a non-empty set of position files: none at all never proves flat) and no bracket of ours is open. Else None = the
    old "in case" flatten stays (today's entry, broker state unknown). Read-only, never raises."""
    try:
        if trading_day(int(entry_t)) != trading_day(int(now)):
            return f"the model entry is from the {trading_day(int(entry_t))} session (ended): dropped, nothing to flatten"
        pf = getattr(adapter, "positions", None)
        if callable(pf):
            ps = (pf() or {}).get("positions")
            try:                                  # red team 2026-11-24: ANY open leg of ours (unprotected / pending / closing too) blocks the skip
                from engine.ninjatrader import OPEN_STATUSES as _OPEN
            except Exception:  # noqa: BLE001
                return None
            open_leg = any(isinstance(lg, dict) and lg.get("status") in _OPEN for lg in (getattr(adapter, "legs", None) or []))
            hob = getattr(adapter, "has_open_bracket", None)
            open_leg = open_leg or bool(callable(hob) and hob())
            if isinstance(ps, list) and ps and all(str((p or {}).get("side") or "").upper() == "FLAT" for p in ps) \
                    and not open_leg:
                return "NinjaTrader shows the account flat: nothing to flatten"
    except Exception:
        return None
    return None


def market_open(ts) -> bool:
    """Is CME Globex expected to be printing bars at `ts`? Sun 18:00 ET -> Fri 17:00 ET, daily break 17:00-18:00, CME
    holiday closures / early halts (engine/cme_calendar.halted)."""
    e = _et(ts)
    mod = e.hour * 60 + e.minute
    if e.weekday() == 5:
        return False
    if e.weekday() == 6 and mod < 1080:
        return False
    if e.weekday() == 4 and mod >= 1020:
        return False
    if 1020 <= mod < 1080:
        return False
    try:                                  # CME holidays (engine/cme_calendar.py): a full closure, or after an early halt
        from .cme_calendar import halted
        return not halted(ts)             # (no FEED STALE / gap alarms on Christmas or Thanksgiving afternoon)
    except Exception:
        return True


TICK = 0.25


def tick_px(px, d: int = 1, target: bool = False):
    """A price on the 0.25 tick grid before it is routed. Stops: nearest tick (LIT's stop is already 1 tick beyond the sweep
    extreme). Targets: rounded TOWARD the entry (a long's target down, a short's up), so the broker's limit sits at or in
    front of the model's target and fills whenever the model counts the target (LIT's VIX-band target is not a tick price)."""
    if px is None:
        return None
    x = float(px) / TICK
    if target:
        q = math.floor(x + 1e-9) if d == 1 else math.ceil(x - 1e-9)
    else:
        q = round(x)
    return round(q * TICK, 2)


def _jsonable(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (set, tuple)):
        return list(o)
    return str(o)


def _cover_gap(hist: pd.DataFrame, now: int, period: str, max_days: int) -> str:
    """Yahoo period long enough to reach back to the end of the stored history (plus 2 days of overlap), so the rolling
    window never has a hole once the CSV history goes stale. Yahoo caps 5m at 60 days and 1h at 730 days."""
    if hist is None or not len(hist):
        return f"{max_days}d"
    lag = int((now - int(hist["time"].max())) / 86400) + 2
    return period if lag <= 5 else f"{min(lag, max_days)}d"


def clean_bars(df: pd.DataFrame, secs: int, now: int, grid: bool = True):
    """Closed, well-formed, de-duplicated bars only (grid-aligned too when `grid`; 1h holiday half-days sit at :30).
    Returns (frame, drop counts)."""
    cols = ["time", "open", "high", "low", "close", "volume"]
    drops = {"malformed": 0, "misaligned": 0, "duplicate": 0, "forming": 0}
    if df is None or len(df) == 0:
        return pd.DataFrame(columns=cols), drops
    df = df[[c for c in cols if c in df.columns]].copy()
    if "volume" not in df.columns:
        df["volume"] = 0.0
    n0 = len(df)
    df = df.dropna(subset=["time", "open", "high", "low", "close"])
    df = df[(df["high"] >= df["low"]) & (df["low"] > 0) & (df["high"] >= df["open"]) & (df["high"] >= df["close"])
            & (df["low"] <= df["open"]) & (df["low"] <= df["close"])]
    drops["malformed"] = n0 - len(df)
    df["time"] = df["time"].astype("int64")
    if grid:
        n0 = len(df)
        df = df[df["time"] % secs == 0]
        drops["misaligned"] = n0 - len(df)
    n0 = len(df)
    df = df.drop_duplicates("time", keep="last").sort_values("time")
    drops["duplicate"] = n0 - len(df)
    n0 = len(df)
    df = df[df["time"] + secs <= now]            # drop the still-forming bar: only closed bars drive decisions
    drops["forming"] = n0 - len(df)
    return df.reset_index(drop=True), drops


def forming_open(df, secs: int, now: int):
    """(open time, open) of the bar still forming at `now` in a fresh fetch (Yahoo shows it from its first trade), or None.
    clean_bars drops that bar; only its open is used (LIT sizes an entry decided on the 1m CISD close from it)."""
    try:
        if df is None or not len(df) or "time" not in df or "open" not in df:
            return None
        t = df["time"].astype("int64")
        r = df[(t % secs == 0) & (t <= now) & (t + secs > now)]
        if not len(r):
            return None
        o = float(r["open"].iloc[-1])
        return (int(r["time"].iloc[-1]), o) if o > 0 and math.isfinite(o) else None
    except Exception:
        return None


def _seen_t(k) -> int:
    """A seen key's time (its first epoch-seconds field, 0 without one): the state file keeps the NEWEST keys, not a random part."""
    return next((int(v) for v in k if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 1e9), 0)


def safety_flat_due(now, flat_mod: int, all_hours: bool = False) -> bool:
    """The wall-clock safety flatten is due at `now`: 3 min after the day's flat minute, which is flat_mod or, on a CME
    early close (Dec 24 13:15 ET), 5 min before the halt (engine/cme_calendar.flat_cut; find-bot 2026-12-02: the safety net
    used flat_mod only, so on a half day it came after the halt). LIT all_hours: 18:00-24:00 is the next trading day, not
    past its flat. Never raises (falls back to flat_mod)."""
    e = _et(int(now))
    mod = e.hour * 60 + e.minute
    if all_hours and mod >= 1080:
        return False
    try:
        from .cme_calendar import flat_cut
        cut = flat_cut(e.date().isoformat(), int(flat_mod)) if mod < 1080 else int(flat_mod)
    except Exception:
        cut = int(flat_mod)
    return mod >= cut + 3


def next_wake(now: float, offsets=(2.0, 32.0)) -> float:
    """The next poll time after `now`: `offsets` seconds after each minute boundary (2 s after a bar closes, and a mid-minute
    poll). The old loop slept 60 s after each poll (not aligned to the minute, ~31 s late on average)."""
    m = math.floor(now / 60.0) * 60.0
    for base in (m, m + 60.0):
        for o in sorted(float(x) for x in offsets):
            if base + o > now + 0.05:
                return base + o
    return m + 120.0


TAIL_MIN_S = 3.0          # a read-only tail step needs at least this many seconds before the next scheduled poll
TAIL_FORCE_S = 300        # ... but one deferred this long runs anyway (when it ends before the next 5m open's first poll)


class _Laps:
    """Wall time per step of one poll (night-1215-loopspeed): lap(name) books the time since the previous lap under name;
    add(name, ms) books a step timed elsewhere. block() -> health["poll_steps"] (carried in the le-live post)."""

    def __init__(self, t0, now=None, clock=None):
        self.t0 = self.tp = t0
        self.now = now
        self.ms = {}
        self.at = {}                          # step -> bot-clock seconds after the poll's start when it ended (waterfall)
        self.clock = clock
        self.c0 = self._c()

    def _c(self):
        try:
            return float(self.clock()) if self.clock is not None else None
        except Exception:
            return None

    def __call__(self, name):
        t = time.perf_counter()
        self.ms[name] = self.ms.get(name, 0) + int(round((t - self.tp) * 1000))
        self.tp = t
        c = self._c()
        if c is not None and self.c0 is not None:
            self.at[name] = round(c - self.c0, 3)

    def add(self, name, ms):
        self.ms[name] = self.ms.get(name, 0) + int(ms)
        self.tp = time.perf_counter()

    def block(self, now, deferred=None) -> dict:
        total = int(round((time.perf_counter() - self.t0) * 1000))
        return {"t": int(now), "total_ms": total, "ms": dict(self.ms), "deferred": list(deferred or [])}


def rapid_blitzes_of(bot) -> list:
    """BLITZ's lanes on the Rapid EOD 25K evals of `bot` (engine/rapid_blitz.py; any bot-like object: getattr only)."""
    return [x for x in (getattr(bot, "acct_rb", None), getattr(bot, "acct_rb2", None), getattr(bot, "acct_rb3", None))
            if x is not None]


def blitz_lanes_of(bot) -> list:
    """Every BLITZ of `bot` that may hold a position: account C, then each Rapid's BLITZ lane."""
    return [x for x in (getattr(bot, "acct_c", None),) if x is not None] + rapid_blitzes_of(bot)


def _poseidon_switch(bot) -> bool:
    """w1211 of-live: the owner's POSEIDON switch file exists (the real bot), or the harness block (others). Cheap. Never raises."""
    try:
        if getattr(bot, "state_path", None) == STATE_PATH:
            return os.path.exists(os.path.join(DATA_DIR, "poseidon_eval.json"))
        return isinstance((getattr(bot, "cfg", None) or {}).get("poseidon"), dict)
    except Exception:
        return False


class LiveBot:
    """Same Engine as the backtester, re-run on a rolling window every poll; decisions are a pure function of the bars.

    Pluggable for the dry-run harness: `clock()` (unix seconds), `read_hist(sym, tf)` (stored CSV as a frame) and
    `fetch_recent(sym, interval, period)` (fresh bars) are instance attributes that tests may replace."""

    def __init__(self):
        self.thread = None
        self.stop_flag = threading.Event()
        self.lock = threading.Lock()
        self._gen = 0
        self.clock = time.time
        self.read_hist = self._read_hist
        self.fetch_recent = self._fetch_recent
        self.state_path = STATE_PATH
        self.reset()

    def reset(self):
        self._guard_key = None
        self._eod_sent = None
        self._startup_ok = None          # engine/guards.startup_problems: set once the startup reconcile passed (entries allowed)
        self._startup_last = None
        self.running = False
        self.cfg = {}
        self.log = deque(maxlen=400)
        self.ledger = []
        self.seen = set()
        self.state = None
        self.last_poll = None
        self.started_at = None
        self.errors = 0
        self.bars_tail = []
        self.kill = False
        self.adapter = None
        self.health = {"data_source": None, "data_age_s": None, "stale": False, "stale_polls": 0, "fallback": False,
                       "last_error": None, "last_error_t": None, "last_ok_poll": None, "consecutive_errors": 0,
                       "poll_ms": None, "entries_blocked": False, "desync": False, "revisions": 0, "dropped": {},
                       "market_open": None, "ok": True}
        self._last_bars = {}             # time -> (o,h,l,c) of the last closed bars seen (revision detector)
        self._open_routed = None         # entry_t of the entry we routed and still believe is open
        self._open_qty = None
        self._open_adds = []             # LIT scale_in: adds routed to the open position [{"entry_t", "n", "qty", "px", "t"}]
        self._blocked_entries = set()    # entry_t of engine entries we deliberately did not route
        self._lit_paused = None          # engine/lit_pause (owner 12-21): the pause read this poll (None = LIT trades)
        self._lit_shadow_seen = set()    # entry_t of shadow LIT entries already logged ("would have traded")
        self._lit_shadow_done = set()    # entry_t of shadow LIT trades whose would-have $ is logged
        self._flattened = set()          # entry_t of positions the clock-based safety flatten already closed
        self._no_entries_day = None      # trading day a remote "flatten" ended (engine/remote_ctl.py): no new entries that day
        self._state_block_day = None     # night-statesafe: trading day the state file was damaged beyond repair (engine/state_safe)
        self._state_good = False         # the state file on disk is one this process wrote / read cleanly (.bak rotation)
        self._restored = None
        self._nt_feed = None             # engine.ninjatrader.NinjaTraderBars for data_source "ninjatrader"
        self._nt_notes = {}              # rate limit for the ninjatrader feed notes: key -> (text, unix time logged)
        self._modify_gaveup = set()      # (entry_t, stop) the broker refused 3 times: not retried again
        self._week_prev = []             # LIT weekly stop: this ISO week's routed exits from earlier days (live_state.json)
        self._forming = {}               # (sym, secs) -> (open time, open) of the bar forming at the last fetch (LIT sizing)
        self._nt_forming = {}            # (sym, secs) -> the same from NinjaTrader's LE_BarFeed open file
        self._provisional = {}           # entry_t -> what was routed for a LIT entry decided on the 1m CISD close
        self._nt_repoll = None           # minute boundary already re-polled for a late NinjaTrader 1m bar
        self._nt5_repoll = None          # fix wave 12-22: 5m open already caught up for a late NinjaTrader 5m bar (_catch_5m)
        self._poll_wall0 = None          # wall-clock start of the last poll (a bar file written after it = news for that poll)
        self._eval_prev = {}             # LIT safe_eval / eval / two_week: routed P&L per earlier trading day of the eval (live_state.json)
        self._lit_sizing = None          # live_model.json lit_sizing (or the start cfg's), set on every poll
        self.no_yahoo = pcbars.no_yahoo()  # no Yahoo anywhere (engine/pcbars.py); start() reads the start cfg's "no_yahoo" too
        self._nt_last = {}               # (sym, tf) -> the last NinjaTrader frame (the heartbeat pushes it to the cloud)
        self._nt_forming_last = None     # (open time, open) of the forming 1m bar (heartbeat "bars" block)
        self._arc = {}                   # (sym, tf) -> the NinjaTrader archive in memory (data/nt_bars, engine/pcbars.py)
        self.accts = None                # engine/multi_account.AccountRouter: the start cfg's extra accounts (None = one account)
        self.brain = None                # engine/brain.py: the Bot Brain snapshot of the last poll (read-only, built after routing)
        self._tail_ms, self._tail_since = {}, {}   # night-1215-loopspeed: read-only tail steps' cost (ms) / first deferral
        self._laps, self._tail_deferred_now = None, []
        self.second = None               # engine/second.py: the paper second strategies' last run (display)
        self.atlas_v2 = None             # engine/atlas_v2.py: the ATLAS v2 PAPER shadow state (paper thread, never routed)
        self.blitz = None                # engine/blitz.py: the BLITZ scalper PAPER shadow state (paper thread, never routed)
        # routed second strategies (second_model.json "route": true; OFF by default): ONE position on the account, LIT first
        self._open_src = None            # None = the open routed position is LIT's; else the second_model.json key it belongs to
        self._second_routed = []         # the keys routed at the last poll (guards: max 2 entries a day when any)
        self._second_view = None         # engine/second.run of the routed strategies on this poll's closed bars
        self._second_view_key = None     # (last 5m, last 1m, keys) of that run
        self._second_prov = {}           # entry_t -> what was routed for a second-strategy entry (checked, corrected, closed)
        self._second_notes = {}          # once-per-key log lines of the second-strategy route
        self._hedge_wait = {}            # LIT entry_t -> first time it waited for account B's opposite close to confirm
        self._hedge_crit = {}            # critical alert id -> {"title", "body", "day"} (HEDGE BLOCKED; engine/alerts_plus)
        self._brain_log = None           # engine/brain.BrainLog: today's thought log (data/brain/YYYY-MM-DD.jsonl for the real bot)
        self.acct_b = None               # engine/account_b.AccountB: the second strategies on their own account (None = off)
        self.acct_r = None               # engine/rapid.RapidAtlas: ATLAS on the Rapid EOD next to LIT's lane (None = off)
        self.acct_r2 = None              # the same on the 2nd Rapid (engine/rapid slot "rapid2", data/rapid2.json; None = off)
        self.acct_r3 = None              # the same on the 3rd Rapid (slot "rapid3", data/rapid3.json; find-money-rapid3 2026-12-02)
        self._acct_b_sig = None          # the account_b block it was built from (rebuilt when it changes and B is flat)
        self.acct_c = None               # engine/account_c.AccountC: BLITZ, the scalper, on its own account (None = off)
        self.acct_rb = None              # engine/rapid_blitz.RapidBlitz: BLITZ on the Rapid EOD 25K EVAL (None = off / funded / 50K)
        self.acct_rb2 = None             # the same on the 2nd Rapid (slot "rapid2")
        self.acct_rb3 = None             # the same on the 3rd Rapid (slot "rapid3")
        self._acct_c_sig = None          # the account_c block it was built from (rebuilt when it changes and C is flat)
        self._hedge_who = {}             # LIT entry_t -> whose opposite close it waits for ("BLITZ"; absent = account B)
        self.fleet = None                # engine/fleet.Fleet: copy trading to the follower accounts (None = off: no data/fleet.json)
        self._fleet_sig = None           # the fleet block it was built from
        # ATLAS + Zlarior on ONE account (engine/combo50k.py; OFF by default: no data/combo_50k.json = None = today's bot)
        self.combo = None                # the combo spec while ON (ATLAS also routed to this 50K, one position, one direction)
        self._combo_why = None           # why a switch that is on does not apply to this bot (logged once)
        # the same on an extra Builder account (engine/combo25.py, the 25K #2; OFF = {}: no lane, today's bot)
        self.acct_x = {}                 # extra account id -> engine/combo25.ComboAtlas (ATLAS's lane on that account)
        self._combo_x_why = {}           # extra account id -> why its switch does not apply (logged once)

    # ------------------------------------------------------------------ plumbing
    def _log(self, kind, text, **kw):
        self.log.appendleft({"t": int(self.clock()), "type": kind, "text": text, **kw})

    def _alert(self, text, kind):
        """alerts.send never raises by contract, but a bug there must never stop order routing. night-faults 2026-11-23: with
        Telegram / Discord chat alerts on, alerts.send posts synchronously (10 s timeout a channel): an entry alert sits BEFORE
        _route_signals, so a hung internet delayed the order up to 20 s. Chat on = the post runs in a daemon thread."""
        try:
            from . import alerts
            if alerts.chat_on():
                def go():
                    try:
                        alerts.send(text, kind)
                    except Exception:
                        pass
                threading.Thread(target=go, name="chat-alert", daemon=True).start()
                return {"queued": True}
            return alerts.send(text, kind)
        except Exception as e:
            self._note_error(f"alert failed: {e}")
            return None

    def _note_error(self, text):
        self.health["last_error"] = text
        self.health["last_error_t"] = int(self.clock())
        self._log("error", text)

    def _read_hist(self, sym, tf):
        path = os.path.join(DATA_DIR, f"{sym}_{tf}.csv")
        if not os.path.exists(path):
            df = pd.DataFrame(columns=["time", "open", "high", "low", "close", "volume"])
        else:
            st_ = os.stat(path)
            hit = getattr(self, "_hist_cache", {}).get(path)
            if hit and hit[0] == (st_.st_mtime_ns, st_.st_size):
                df = hit[1]                              # the export only changes when the owner refreshes it
            else:
                try:
                    df = pd.read_csv(path)
                    if not {"time", "open", "high", "low", "close", "volume"} <= set(df.columns):
                        raise ValueError(f"missing columns ({', '.join(map(str, df.columns))[:80]})")
                except Exception as e:
                    # night-faults 2026-11-23: the history export rewritten / torn while the bot runs failed EVERY poll (no
                    # routing at all). The last good copy read this session is used (the same bars the decisions had), the
                    # owner is told; with no good copy yet it raises as before (the fast alarm then says the bot is down).
                    if hit:
                        self._nt_note(f"hist:{sym}:{tf}", "error", f"{os.path.basename(path)} unreadable ({e.__class__.__name__}: "
                                      f"{str(e)[:80]}): the last good copy is used until it is fixed", every_s=3600)
                        df = hit[1]
                        return self._hist_tail(df, sym, tf)
                    raise
                # same hygiene as engine.data.load(): weekend/maintenance junk bars never reach the live engine either
                df = df[~((df["high"] == df["low"]) & (df["volume"] <= 0))]
                if self.no_yahoo:
                    df = pcbars.tidy(df)
                    self._hist_cache = {**getattr(self, "_hist_cache", {}), path: ((st_.st_mtime_ns, st_.st_size), df)}
        return self._hist_tail(df, sym, tf)

    def _hist_tail(self, df, sym, tf):
        """_read_hist's last steps (the keep-days cut, the NinjaTrader archive merge), shared by the fallback above."""
        try:                                             # redteam 2026-11-21: a string ("0"), NaN or tiny value never empties or
            keep = float(self.cfg.get("hist_keep_days", HIST_KEEP_DAYS) or 0)     # shortens the window; a bad time never raises
        except (TypeError, ValueError):
            keep = float(HIST_KEEP_DAYS)
        if keep == keep and keep > 0 and tf in ("1m", "5m") and sym == self.cfg.get("sym", "NQ") and len(df):
            try:
                cut = int(self.clock()) - int(max(keep, HIST_MIN_DAYS) * 86400)
                if float(df["time"].min()) < cut:
                    df = df[df["time"] >= cut]
            except (TypeError, ValueError, OverflowError):
                pass                                     # not cut: the whole history, as before the cap
        if self.no_yahoo and tf in ("1m", "5m"):
            # TradingView export + the bot's own NinjaTrader archive (bridges the export's end once LE_BarFeed's 30 days move on)
            arc = self._archive(sym, tf)
            self._ref = {**(getattr(self, "_ref", None) or {}), (sym, tf): df}   # the back-adjusted export: the reference
            if len(arc):
                # night-1215 rolllevels: a roll step left in the archive (old contract's own prices before it) is lifted by
                # the RECORDED gap first, so the archive meets the back-adjusted export on one contract (no double lift)
                arc, _rr = self._roll_fix(arc, sym, tf, "archive")
                df, sh = pcbars.merge_basis(df, arc)
                if sh:
                    self._nt_note(f"basis:{sym}:{tf}", "warn", f"{sym} {tf}: the TradingView history sits {-sh:+.2f} pts from "
                                  "NinjaTrader's bars (a contract roll): history back-adjusted onto NinjaTrader's contract", every_s=86400)
        return df

    def _arc_root(self):
        """Where the NinjaTrader archive lives: cfg "nt_archive", else data/nt_bars for the real bot only (test harnesses
        run with their own state_path and never write into data/)."""
        return self.cfg.get("nt_archive") or (pcbars.ARCHIVE_DIR if self.state_path == STATE_PATH else None)

    def _archive(self, sym, tf):
        """The NinjaTrader archive (data/nt_bars/<sym>_<tf>.csv) in memory; read from disk once per bot start."""
        root = self._arc_root()
        if root is None:
            return pcbars.tidy(None)
        if (sym, tf) not in self._arc:
            self._arc[(sym, tf)] = pcbars.archive_read(sym, tf, root)
        return self._arc[(sym, tf)]

    def _archive_add(self, sym, tf, df):
        if tf not in ("1m", "5m") or df is None or not len(df) or self._arc_root() is None:
            return
        secs = TF_SECONDS[tf]
        closed = df[df["time"] + secs <= int(self.clock())]
        old = self._archive(sym, tf)
        if len(old) and len(closed) and int(closed["time"].max()) <= int(old["time"].max()):
            return                                       # nothing new since the last poll
        r = pcbars.archive_add(sym, tf, closed, root=self._arc_root(), now=int(self.clock()), prev=old)
        if r.get("error"):
            self._nt_note(f"archive:{sym}:{tf}", "warn", f"NinjaTrader archive {sym} {tf} not written: {r['error']}", every_s=3600)
            return
        if r.get("rewritten") or r.get("shift"):
            self._arc.pop((sym, tf), None)               # re-read the rewritten file next time
        else:
            new = closed[closed["time"] > (int(old["time"].max()) if len(old) else -1)]
            self._arc[(sym, tf)] = pcbars.tidy(pd.concat([old, new])) if len(new) else old

    def _fetch_recent(self, sym, interval, period="5d"):
        """Fresh bars from the configured data_source; tradovate falls back to yahoo (logged once per poll).
        no_yahoo on: NinjaTrader (or Tradovate) only; None when it has no usable bars (never Yahoo)."""
        src = self.cfg.get("data_source", "yahoo")
        if self.no_yahoo:
            if src == "tradovate":
                try:
                    from . import tradovate as _tv
                    df = _tv.TradovateData().recent_bars(sym, interval, period)
                    if df is not None and len(df):
                        return df
                    why = "returned no bars"
                except Exception as e:
                    why = f"{e.__class__.__name__}: {e}"
                if sym == self.cfg.get("sym", "NQ"):
                    self.health["nt_down" if interval != "1m" else "nt_down_1m"] = f"Tradovate feed {why}"
                return None
            return self._ninjatrader_recent(sym, interval, period)
        if src == "ninjatrader":
            df = self._ninjatrader_recent(sym, interval, period)
            if df is not None:
                return df
        if src == "tradovate":
            try:
                from . import tradovate as _tv
                df = _tv.TradovateData().recent_bars(sym, interval, period)
                if df is not None and len(df):
                    return df
                reason = "returned no bars"
            except Exception as e:
                reason = f"{e.__class__.__name__}: {e}"
            if not self.health.get("fallback"):
                self._log("warn", f"data_source=tradovate {reason} - falling back to Yahoo for this poll")
            self.health["fallback"] = True
        return _yahoo_recent(sym, interval=interval, period=period)

    def _nt_note(self, key, kind, text, every_s=900):
        """Log a ninjatrader feed note when it changes, and at most every 15 min while it stays the same."""
        prev = self._nt_notes.get(key)
        now = int(self.clock())
        if prev is None or prev[0] != text or now - prev[1] >= every_s:
            self._nt_notes[key] = (text, now)
            self._log(kind, text)

    def _feed_addon_tick(self, _nt):
        """No-chart mode (ninjatrader/LE_Feed.cs, 2026-11-02), the real bot only, at most once a minute: tell the add-on which
        contracts to write (le_feed\\feed_instruments.txt, rewritten only when it changes: the roll needs no click) and put its
        status in the health block ("bars from LE_Feed (no chart), N re-subscribes"; None = the chart writes the bars).
        Read-only for trading: the bars are read exactly as before."""
        t = time.time()
        if t - getattr(self, "_feed_addon_t", 0.0) < 60:
            return
        self._feed_addon_t = t
        folder = self.cfg.get("nt_folder")
        try:
            if _nt.sync_feed_instruments(folder, self.cfg):
                self._log("system", "le_feed\\feed_instruments.txt -> " + ", ".join(_nt.feed_instruments(self.cfg))
                          + " (the contracts the LE_Feed add-on writes bars for)")
        except Exception as e:
            self._note_error(f"feed_instruments.txt not written: {e.__class__.__name__}: {e}")
        try:
            st = _nt.read_feed_status(folder)
            self.health["feed_addon"] = _nt.feed_status_text(st) if st else _nt.feed_addon_line(folder)
            self.health["feed_addon_resubs"] = st.get("resubs") if st else None
        except Exception:
            self.health["feed_addon"] = None

    def _ninjatrader_recent(self, sym, interval, period):
        """Real CME bars NinjaTrader writes (ninjatrader/LE_BarFeed.cs -> Documents\\NinjaTrader 8\\le_feed). None = use
        Yahoo for this fetch (logged; health.fallback for the bot's own symbol). When the feed holds fewer days than the
        gap to the stored history, or has holes, Yahoo fills in underneath and NinjaTrader's bars win wherever both exist."""
        primary = sym == self.cfg.get("sym", "NQ")
        try:
            from . import ninjatrader as _nt
            if self._nt_feed is None:
                self._nt_feed = _nt.NinjaTraderBars(folder=self.cfg.get("nt_folder"), roots=self.cfg.get("nt_feed_roots"))
            df, why, full = self._nt_feed.recent_bars(sym, interval, period, now=int(self.clock()))
            if primary and self.state_path == STATE_PATH:
                self._feed_addon_tick(_nt)
            if interval == "1m" and df is not None and callable(getattr(self._nt_feed, "forming_open", None)):
                self._nt_forming[(sym, 60)] = self._nt_feed.forming_open(sym, now=int(self.clock()))
                if primary:
                    self._nt_forming_last = self._nt_forming[(sym, 60)]
        except Exception as e:
            df, why, full = None, f"{e.__class__.__name__}: {e}", False
        if self.no_yahoo:
            # NinjaTrader only: its bars (kept in the archive, pushed to the cloud), or None + the reason (entries blocked)
            if df is not None and len(df):
                if interval in ("1m", "5m"):
                    self._nt_last[(sym, interval)] = df
                    self._archive_add(sym, interval, df)
                if not full:
                    self._nt_note(f"fill:{sym}:{interval}", "system",
                                  f"data_source=ninjatrader {sym} {interval}: {why} - no Yahoo (no_yahoo): the TradingView "
                                  "history + the NinjaTrader archive cover the rest", every_s=3600)
                return df
            if primary:
                self.health["nt_down" if interval != "1m" else "nt_down_1m"] = why
                self._nt_note(f"down:{sym}:{interval}", "warn",
                              f"FEED STALE: NinjaTrader {sym} {interval}: {why} - no Yahoo fallback (no_yahoo): new entries blocked "
                              "until NinjaTrader's bars are fresh again (an open trade keeps its brackets at the broker)", every_s=300)
            else:
                self._nt_note(f"partner:{sym}", "system", f"data_source=ninjatrader: no {sym} {interval} bars ({why}); no Yahoo "
                              "(no_yahoo): features that need them are unknown", every_s=3600)
            return None
        if df is not None and len(df):
            if full:
                return df
            self._nt_note(f"fill:{sym}:{interval}", "warn" if primary else "system",
                          f"data_source=ninjatrader {sym} {interval}: {why} - Yahoo fills the gaps, NinjaTrader bars win")
            try:
                y = _yahoo_recent(sym, interval=interval, period=period)
            except Exception as e:
                self._note_error(f"Yahoo gap fill failed ({sym} {interval}): {e.__class__.__name__}: {e}")
                y = None
            if y is None or not len(y):
                return df
            return pd.concat([y, df]).drop_duplicates("time", keep="last").sort_values("time").reset_index(drop=True)
        if primary:
            if not self.health.get("fallback"):
                self._nt_note(f"fallback:{sym}", "warn", f"data_source=ninjatrader {why} - falling back to Yahoo for this poll",
                              every_s=300)
            self.health["fallback"] = True
        else:
            self._nt_note(f"partner:{sym}", "system", f"data_source=ninjatrader: {sym} {interval} bars from Yahoo ({why})",
                          every_s=3600)
        return None

    def _chart_contract(self, sym):
        """The NinjaTrader chart's contract ('MNQ 03-27'); no feed (cloud watcher, NT down): the date's front month."""
        contract = self._nt_feed.chart_instrument(sym) if getattr(self, "_nt_feed", None) is not None else None
        if not contract and sym in ("NQ", "ES"):
            from engine.ninjatrader import nt_instrument
            contract = nt_instrument("MNQ" if sym == "NQ" else "MES")
        return contract

    def _roll_fix(self, df, sym, tf, where):
        """night-1215 rolllevels: NinjaTrader bars that still hold a contract roll step (older bars on the old month's own
        prices) -> every older bar lifted by the recorded gap (engine/pcbars.roll_repair: <SYM>_rolls.json, any future roll;
        fails closed). Never raises; (df, info or None)."""
        try:
            from . import contracts
            contract = self._chart_contract(sym)
            ref = (getattr(self, "_ref", None) or {}).get((sym, tf))
            # red-team 12-15: first day by day against the back-adjusted export (whatever the weekend move: the Dec roll's
            # real step on the PC was ~404 pts, outside every step-size band), then the step rule for days the export lacks
            out, ra = contracts.align(df, ref, sym, contract, data_dir=DATA_DIR)
            after = None                      # the export's span was judged day by day: the step rule only looks past it
            if ref is not None and len(ref) and contracts.code(sym, contract) == contracts.basis_of_history(sym, DATA_DIR):
                after = int(ref["time"].max())
            out, rr = pcbars.roll_repair(out, sym, contract, data_dir=DATA_DIR, after=after)
            rr = rr or ra
        except Exception:
            return df, None
        if where == "archive":
            self._rr_arc = {**(getattr(self, "_rr_arc", None) or {}), (sym, tf): rr and {**rr, "where": where}}
        return out, (rr and {**rr, "where": where})

    def _contract_guard(self, df, sym, tf, contract, now):
        """engine/contracts.guard on the merged LIT window: health["contract"]["<sym>_<tf>"] = {"clean", "basis", "steps",
        "why"}; a mixed window is logged (and, with "contract_guard": "block", blocks NEW entries in poll_once)."""
        try:
            from . import contracts
            from .lit_live import window_start
            if contracts.guard_mode(self.cfg) == "off":
                return None
            cg = contracts.guard(df, sym, contract, data_dir=DATA_DIR, since=window_start(int(now)),
                                 ref=(getattr(self, "_ref", None) or {}).get((sym, tf)))
        except Exception as e:                                       # noqa: BLE001
            cg = {"clean": None, "basis": None, "steps": [], "why": f"guard error {type(e).__name__}"}
        key = f"{sym}_{tf}"
        was = (self.health.get("contract") or {}).get(key) or {}
        self.health.setdefault("contract", {})[key] = cg
        if cg.get("clean") is False:
            self._nt_note(f"contract:{key}", "warn", f"MIXED CONTRACTS: {cg['why']} (basis {cg.get('basis')}). LIT / ATLAS "
                          "levels from before that step would be on another contract's prices", every_s=6 * 3600)
        elif was.get("clean") is False and cg.get("clean"):
            self._log("system", f"{sym} {tf}: the window is on one contract again ({cg.get('basis')})")
        return cg

    def _merged(self, sym, tf, now, secs, period="5d", max_days=58):
        """Stored history + fresh bars, cleaned. A failing fresh fetch degrades to history (never raises for that)."""
        hist = self.read_hist(sym, tf)
        period = _cover_gap(hist, now, period, max_days=max_days)   # stored history ends days ago: fetch enough to bridge it
        try:
            recent = self.fetch_recent(sym, tf, period)
            if recent is None:
                recent = pd.DataFrame()
            self.health["fetch_ok"] = True
        except Exception as e:
            recent = pd.DataFrame()
            self.health["fetch_ok"] = False
            self._note_error(f"data refresh failed ({sym} {tf}): {e.__class__.__name__}: {e}")
        if self.no_yahoo:
            # back-adjust the history onto the feed's contract when they sit a constant offset apart (a roll), and note a
            # hole between the history's end and the feed's first bar (TradingView export end vs NinjaTrader's 30 days)
            if sym == self.cfg.get("sym", "NQ") and tf in ("1m", "5m"):
                gap = pcbars.hist_gap(hist, recent, secs)
                key = f"gap:{sym}:{tf}"
                self.health.setdefault("hist_gap", {})[tf] = None if gap is None else \
                    {"from": int(gap[0]), "to": int(gap[1]), "bars": int(gap[2])}
                if gap is not None:
                    self._nt_note(key, "warn", f"{sym} {tf}: {gap[2]} bars missing between the stored history "
                                  f"({_et(gap[0]):%m-%d %H:%M} ET) and the NinjaTrader feed ({_et(gap[1]):%m-%d %H:%M} ET): "
                                  "load more days on the NinjaTrader chart, or refresh the TradingView export", every_s=6 * 3600)
            rr_src = None
            if tf in ("1m", "5m") and recent is not None and len(recent):
                recent, rr_src = self._roll_fix(recent, sym, tf, "feed")   # night-1215: the chart's own step, before the merge
            df, sh = pcbars.merge_basis(hist, recent)
            if sh:
                self._nt_note(f"basis:{sym}:{tf}:feed", "warn", f"{sym} {tf}: the stored history sits {-sh:+.2f} pts from the "
                              "feed's contract (a roll): back-adjusted onto the feed's prices", every_s=86400)
            # day-rollfix 2026-12-14: a roll step NinjaTrader left INSIDE its own history (chart on the new month, older bars
            # still the old month's prices) -> move the older bars up by the measured spread (engine/pcbars.roll_repair; fails
            # closed: no step, two steps, wrong size or the chart not on the new month = nothing changes)
            if tf in ("1m", "5m") and df is not None and len(df):
                contract, err = None, None
                try:
                    contract = self._chart_contract(sym)
                    from . import contracts as _ct
                    ref = (getattr(self, "_ref", None) or {}).get((sym, tf))
                    after = int(ref["time"].max()) if ref is not None and len(ref) and \
                        _ct.code(sym, contract) == _ct.basis_of_history(sym, DATA_DIR) else None
                    df, rr = pcbars.roll_repair(df, sym, contract, data_dir=DATA_DIR, after=after)   # safety net: normally nothing left
                except Exception as e:
                    rr, err = None, e
                rr = rr or rr_src or (getattr(self, "_rr_arc", {}) or {}).get((sym, tf))
                self._contract_guard(df, sym, tf, contract, now)
                rk = f"{sym}_{tf}"
                was = self.health.setdefault("roll_repair", {}).get(rk)
                self.health["roll_repair"][rk] = rr
                if err is not None:
                    self._nt_note(f"rollfix-err:{sym}:{tf}", "warn", f"{sym} {tf}: the roll repair failed ({type(err).__name__}: "
                                  f"{str(err)[:120]}); bars used as they came", every_s=6 * 3600)
                elif was and not rr:
                    self._nt_note(f"rollfix-off:{sym}:{tf}", "warn", f"{sym} {tf}: the roll repair stopped (the step left the "
                                  "bars, the chart was reloaded back-adjusted, or a second step made it ambiguous): bars used "
                                  "as they came", every_s=6 * 3600)
                if rr:
                    self._nt_note(f"rollfix:{sym}:{tf}", "warn", f"{sym} {tf}: NinjaTrader's history before {_et(rr['t']):%a %m-%d %H:%M} ET "
                                  "was still the old contract" + (f" (a {rr['step']:+.2f}-pt step at that open)" if rr.get("step") is not None
                                  else f" ({rr.get('days')} day(s) a roll gap under the {rr.get('to')} history)") +
                                  f": moved {rr['bars']} older bars {rr['gap']:+.2f} pts onto {contract} (" +
                                  {"aligned": "recorded roll gap, checked day by day against the history", "table": "hand-measured roll gap",
                                   "estimate": "estimated roll gap, until the roll is recorded"}.get(rr.get("src"), "recorded roll gap") +
                                  "), so every level is on the traded contract", every_s=86400)
        else:
            frames = [f for f in (hist, recent) if f is not None and len(f)]
            df = pd.concat(frames) if frames else pd.DataFrame(columns=["time", "open", "high", "low", "close", "volume"])
        self._forming[(sym, secs)] = self._nt_forming.pop((sym, secs), None) or forming_open(recent, secs, now)
        return clean_bars(df, secs, now)

    # ------------------------------------------------------------------ lifecycle
    _start_mx = threading.Lock()

    def start(self, cfg: dict, spawn: bool = True):
        """spawn=False (harness / tests): configure, restore state and arm routing, but do not start the poll thread.
        One start at a time (q-engine 12-26): `running` turns on only at the end, so a second START pressed meanwhile (dashboard,
        phone, auto-resume) used to run as well and left two poll loops on the same accounts."""
        if not self._start_mx.acquire(blocking=False):
            return {"ok": False, "error": "a start is already in progress"}
        try:
            return self._start(cfg, spawn)
        finally:
            self._start_mx.release()

    def _start(self, cfg: dict, spawn: bool = True):
        if self.running:
            return {"ok": False, "error": "already running"}
        old = self.thread
        self._gen += 1                                  # any older loop thread retires after its current poll
        gen0 = self._gen
        self.stop_flag.set()
        if old is not None and old.is_alive() and old is not threading.current_thread():
            old.join(timeout=3)
        self.reset()
        self.cfg = {**LIVE_DEFAULTS, **cfg}
        if cfg.get("data") and "data_source" not in cfg:
            self.cfg["data_source"] = cfg["data"]          # {"data": "ninjatrader"} is accepted as a short form
        self.no_yahoo = pcbars.no_yahoo(cfg)
        if self.no_yahoo and self.cfg.get("data_source", "yahoo") == "yahoo":
            self.cfg["data_source"] = "ninjatrader"          # no Yahoo (owner 2026-10-19): NinjaTrader's bars are the feed
        if self.cfg["adapter"] != "paper" and not self.cfg.get("armed"):
            self.cfg = {}                              # refused: as before any start (else the next stop() saves this blank state over
            return {"ok": False, "error": "non-paper adapters must be explicitly armed (armed=true)"}
        if self.cfg["adapter"] not in ADAPTERS:        # today's ledger and kill flag)
            bad, self.cfg = self.cfg["adapter"], {}
            return {"ok": False, "error": f"unknown adapter {bad}"}
        try:
            self.adapter = ADAPTERS[self.cfg["adapter"]](self.cfg)
        except Exception:
            self.cfg = {}
            raise
        self.started_at = int(self.clock())
        self.health["data_source"] = self.cfg.get("data_source", "yahoo")
        self.health["no_yahoo"] = self.no_yahoo
        self._restore(clear_kill=bool(cfg.get("clear_kill")))
        self._start_accounts()
        self.acct_b, self._acct_b_sig = None, None
        self._sync_account_b()
        self._start_rapid()                             # ATLAS's lane of the Rapid EOD (engine/rapid.py, OFF: no data/rapid.json)
        self.acct_c, self._acct_c_sig = None, None
        self._sync_account_c()                          # account C (engine/account_c.py, OFF by default: data/account_c.json)
        self.fleet, self._fleet_sig = None, None        # the fleet (engine/fleet.py, OFF by default: no block = nothing)
        self._fleet_build()                             # built here, not at the first poll: see _fleet_build
        self._combo_sync()                              # ATLAS + Zlarior on ONE 50K (engine/combo50k.py, OFF: no switch = None)
        self.acct_x = {}
        self._combo_x_sync()                            # the same on the 25K #2 (engine/combo25.py, OFF: not in the switch = {})
        if self._gen != gen0:                           # red team 12-26: KILL / Stop pressed while this start was still building: the
            if getattr(self, "_kill_gen", None) == gen0:       # start went on over it: he was told "stopped" and the bot ran and traded
                self.kill = True
            self.stop()
            return {"ok": False, "error": "stopped or killed while it was starting: the bot is NOT running"}
        self.running = True
        self.stop_flag.clear()
        if spawn:
            self.thread = threading.Thread(target=self._loop, args=(self._gen,), daemon=True)
            self.thread.start()
        self._log("system", f"Bot started | {self.cfg['sym']} {self.cfg['tf']} | adapter={self.cfg['adapter']} | "
                            f"data={self.cfg['data_source']}{' (no Yahoo)' if self.no_yahoo else ''} | window={self.cfg['window_days']}d")
        if self.kill:
            self._log("risk", "KILL flag restored from a previous run today: no orders will be routed. "
                              "Start again with clear_kill=true (or delete data/live_state.json) to re-arm.")
        self._save_state()
        return {"ok": True, "restored": self._restored}

    def stop(self):
        self.stop_flag.set()
        self._gen += 1
        self.running = False
        # engine/ninjatrader: each NinjaTrader account lock goes back when the bot stops (a Sim check or the next start may
        # take it); while the bot runs, a second process on the same account is refused
        for ad in [self.adapter, getattr(self.acct_b, "adapter", None), getattr(getattr(self, "acct_c", None), "adapter", None),
                   getattr(getattr(self, "acct_r", None), "adapter", None),
                   getattr(getattr(self, "acct_r2", None), "adapter", None),
                   getattr(getattr(self, "acct_r3", None), "adapter", None),
                   getattr(getattr(self, "acct_rb", None), "adapter", None),
                   getattr(getattr(self, "acct_rb2", None), "adapter", None),
                   getattr(getattr(self, "acct_rb3", None), "adapter", None)] + \
                [getattr(a, "adapter", None) for a in (getattr(self.accts, "accounts", None) or [])] + \
                [getattr(x, "adapter", None) for x in (getattr(self, "acct_x", None) or {}).values()] + \
                [getattr(x, "adapter", None) for x in (getattr(self, "poseidon", None) or {}).values()]:
            try:
                if callable(getattr(ad, "release_lock", None)):
                    ad.release_lock(whole_bot=True)
            except Exception:
                pass
        if getattr(self, "fleet", None) is not None:      # the fleet's followers (engine/fleet.py)
            self.fleet.release()
        self._log("system", "Bot stopped")
        self._save_state()
        return {"ok": True}

    def kill_switch(self):
        """Flatten + stop. On paper this closes the simulated position. The flag persists for the rest of the day.
        ok False + "error" (q-engine 12-26): an account whose flatten NinjaTrader did not take or confirm (it always answered ok True,
        so the phone said "flattened everything" with a position still open). The rest is still flattened and the bot still stops."""
        self.kill = True
        self._kill_gen = self._gen
        failed = []

        def note(who, r):
            for x in r if isinstance(r, list) else [r]:
                if isinstance(x, dict) and x.get("ok") is False:
                    failed.append(f"{x.get('id') or who}: {str(x.get('error') or 'not confirmed')[:120]}")

        def each(who, obj):
            """One account's own kill: an error there never keeps the next accounts from being flattened or the bot from stopping."""
            try:
                r = obj.kill(self.cfg.get("sym", "NQ"))
            except Exception as e:  # noqa: BLE001
                r = {"ok": False, "error": f"{e.__class__.__name__}: {e}"}
                self._note_error(f"kill switch: {who} failed: {e.__class__.__name__}: {e}")
            if isinstance(r, dict) and r.get("error") == "no adapter" and getattr(obj, "open_t", None) is None:
                return                                     # never started, nothing open on it: nothing to flatten
            note(who, r)

        if self._open_src and self._open_routed is not None:
            # a routed second-strategy position (engine/second.py): flattened the same way (NinjaTrader: FLATTENEVERYTHING)
            note("main account", self._second_flatten(self._open_routed, "KILL SWITCH", self.cfg.get("sym", "NQ"), int(self.clock()),
                                                      scope="global"))
        elif self.state and self.state.get("position"):
            pos = self.state["position"]
            qty = self._open_qty if self._open_routed == pos.get("entry_t") and self._open_qty else pos.get("qty")
            q1 = int(qty or 0)
            qty = q1 + self._adds_qty(pos.get("entry_t"))
            # book the flatten's P&L (marked at the market now) like every other exit: without it the kill exit counted
            # $0 in day_pnl_routed / eval_days, so the eval clock, the next trade's two_week size and the soft daily
            # loss all saw a loss that never happened as flat
            # (only a trade that was really routed: a blocked entry the model still shows has no P&L of ours)
            pnl = self._kill_pnl(pos, q1) if self._open_routed is not None and self._open_routed == pos.get("entry_t") else None
            # "scope": "global" = the owner's own kill (HOLD TO KILL / remote kill): the primary adapter may send NinjaTrader's
            # FLATTENEVERYTHING. Every other KILL SWITCH route (account B, extra accounts, remote flatten) stays on its own
            # account (engine/ninjatrader.kill, pre-launch audit 2026-10-25)
            note("main account", self._route({"sym": self.cfg.get("sym", "NQ"), "side": "exit", "qty": qty, "reason": "KILL SWITCH",
                                              "scope": "global", "entry_t": pos.get("entry_t"), "exit_t": int(self.clock()),
                                              **({"pnl": pnl, "pnl_est": True} if pnl is not None else {})}))
            self._flattened.add(pos.get("entry_t"))
            self._open_routed = None
        elif getattr(self.adapter, "kill_flattens_all", False):
            # broker adapters that can flatten the whole account (NinjaTrader FLATTENEVERYTHING) are told even when the
            # model shows no position: the broker may still hold one (desync, manual order, late fill)
            note("main account", self._route({"sym": self.cfg.get("sym", "NQ"), "side": "exit", "reason": "KILL SWITCH",
                                              "scope": "global", "entry_t": None}))
        if self.accts is not None:                  # every extra account is flattened too (engine/multi_account.py)
            each("extra accounts", self.accts)
        if self.acct_b is not None:                 # and account B (engine/account_b.py)
            each("account_b", self.acct_b)
        for ar in self._rapid_atlases():             # and ATLAS on each Rapid EOD (engine/rapid.py)
            each("rapid_atlas", ar)
        for px_ in list((getattr(self, "poseidon", None) or {}).values()):   # and each eval lane flatten_now closes (engine/poseidon_eval.py)
            if px_.open_t is not None and px_.adapter is not None:
                try:
                    note(f"poseidon:{px_.acc_id}", px_.adapter.kill(scope="account"))
                except Exception as e:  # noqa: BLE001
                    note(f"poseidon:{px_.acc_id}", {"ok": False, "error": f"{e.__class__.__name__}: {e}"})
        if getattr(self, "acct_c", None) is not None:   # and account C (engine/account_c.py, BLITZ)
            each("account_c", self.acct_c)
        for rb in rapid_blitzes_of(self):                # and BLITZ on each Rapid EOD 25K eval (engine/rapid_blitz.py)
            each("rapid_blitz", rb)
        if getattr(self, "fleet", None) is not None:    # and every fleet follower (engine/fleet.py)
            each("fleet", self.fleet)
        self.stop()
        self._log("risk", "KILL SWITCH: " + (f"stopped, flatten NOT confirmed ({'; '.join(failed)}): check NinjaTrader" if failed
                                             else "flattened and stopped"))
        self._save_state()
        return {"ok": False, "error": "; ".join(failed)[:400], "stopped": True} if failed else {"ok": True}

    def flatten_now(self, reason: str = "REMOTE FLATTEN"):
        """Close the open position now and keep the bot running (engine/remote_ctl.py "flatten"). No kill flag; no new
        entries for the rest of this trading day (the bot trades again on the next one); the model's own later exit of this
        entry is not sent again (_flattened). With no model position but an order of ours still working at the broker (a
        pending entry, a desync), that order / position is closed too. Extra accounts are flattened as well."""
        sym = (self.cfg or {}).get("sym", "NQ")
        self._no_entries_day = trading_day(self.clock())
        pos = (self.state or {}).get("position")
        res = {"ok": True, "note": "flat: nothing to close"}
        legs = [lg for lg in (getattr(self.adapter, "legs", None) or []) if isinstance(lg, dict)
                and lg.get("status") in ("entry_sent", "pending", "cancel_pending", "protected", "unprotected")]
        had = self._open_routed is not None or bool(legs)       # really on the account (the model also shows trades never sent)
        if self._open_src and self._open_routed is not None:          # a routed second-strategy position
            pos = self._second_pos()
            self._second_flatten(self._open_routed, reason, sym, int(self.clock()))
            res = (self.ledger[-1].get("result") or {}) if self.ledger else res
        elif pos:
            qty = self._open_qty if self._open_routed == pos.get("entry_t") and self._open_qty else pos.get("qty")
            qty = int(qty or 0) + self._adds_qty(pos.get("entry_t"))
            pnl = self._exit_pnl(pos)                # booked at the market now, as the kill switch does (it was $0)
            res = self._route({"sym": sym, "side": "exit", "qty": qty, "reason": reason, "entry_t": pos.get("entry_t"), **pnl})
            self._flattened.add(pos.get("entry_t"))
            self._open_routed = None
        elif self._open_routed is not None or legs:
            res = self._route({"sym": sym, "side": "exit", "qty": self._open_qty, "reason": reason, "entry_t": self._open_routed})
            if self._open_routed is not None:
                self._flattened.add(self._open_routed)
            self._open_routed = None
        extras = []
        if self.accts is not None:                  # the extra accounts (engine/multi_account.py), without their kill flag
            for acc in list(getattr(self.accts, "accounts", None) or []):
                if getattr(acc, "adapter", None) is not None and getattr(acc, "open_t", None) is not None:
                    r = acc.kill(sym)
                    extras.append({"id": acc.id, "ok": bool(r.get("ok")), "error": r.get("error")})
            try:
                self.accts.save()
            except Exception:
                pass
        if self.acct_b is not None and self.acct_b.open_t is not None:     # account B (engine/account_b.py)
            r = self.acct_b.kill(sym)
            extras.append({"id": "account_b", "ok": bool(r.get("ok")), "error": r.get("error")})
        for ar in self._rapid_atlases():                                    # ATLAS on each Rapid EOD (engine/rapid.py)
            if ar.open_t is not None:
                r = ar.kill(sym)
                sl = str(getattr(ar, "slot", "rapid") or "rapid")
                extras.append({"id": f"{sl}_atlas" if sl in ("rapid2", "rapid3") else sl if sl.startswith("combo:") else "rapid_atlas",
                               "ok": bool(r.get("ok")), "error": r.get("error")})
        for px_ in list((getattr(self, "poseidon", None) or {}).values()):  # w1211: POSEIDON on an eval (engine/poseidon_eval.py)
            if px_.open_t is not None and px_.adapter is not None:
                try:
                    r = px_.adapter.kill(scope="account")
                except Exception as e:
                    r = {"ok": False, "error": f"{e.__class__.__name__}: {e}"}
                extras.append({"id": f"poseidon:{px_.acc_id}", "ok": bool(r.get("ok")), "error": r.get("error")})
        ac = getattr(self, "acct_c", None)
        if ac is not None and ac.open_t is not None:                       # account C (engine/account_c.py, BLITZ)
            r = ac.kill(sym)
            extras.append({"id": "account_c", "ok": bool(r.get("ok")), "error": r.get("error")})
        for rb in rapid_blitzes_of(self):                                   # BLITZ on each Rapid EOD 25K eval
            if rb.open_t is not None:
                r = rb.kill(sym)
                extras.append({"id": f"{rb.slot}_blitz" if rb.slot in ("rapid2", "rapid3") else "rapid_blitz", "ok": bool(r.get("ok")), "error": r.get("error")})
        if getattr(self, "fleet", None) is not None:                       # the fleet's followers (engine/fleet.py)
            try:
                extras.extend(self.fleet.flatten_all(reason, sym))
            except Exception as e:  # noqa: BLE001         # the rest below (the Sim lane, the state saved as flat) still runs
                extras.append({"id": "fleet", "ok": False, "error": f"{e.__class__.__name__}: {e}"})
                self._note_error(f"flatten: fleet failed: {e.__class__.__name__}: {e}")
        try:                                    # day-oflane-kill: the POSEIDON Sim lane (engine/of_lane.py, its own process) closes too:
            fp = os.path.join(os.path.dirname(self.state_path) or DATA_DIR, "of_lane_flatten.json")   # its runner reads it every 15 s
            with open(fp + ".tmp", "w", encoding="utf-8") as fh:
                json.dump({"t": int(self.clock()), "day": trading_day(self.clock()), "reason": str(reason)[:40]}, fh)
            from .fsutil import replace as _fs_replace   # Windows / OneDrive lock: retried (tests.test_selfheal)
            _fs_replace(fp + ".tmp", fp)
            extras.append({"id": "of_lane", "ok": True, "note": "flatten asked (the Sim lane closes within 15 s)"})
        except Exception as e:  # noqa: BLE001
            extras.append({"id": "of_lane", "ok": False, "error": f"{e.__class__.__name__}"})
        self._log("risk", f"{reason}: " + ("position closed" if had else "no open position") +
                  "; the bot keeps running, no new entries until the next trading day")
        self._save_state()
        return {"ok": bool(res.get("ok")), "had_position": had, "result": res, "extras": extras}

    def _kill_mark_px(self, pos):
        """The market at the kill: the forming 1m bar's open (NinjaTrader LE_BarFeed), else the model's last close."""
        sym = self.cfg.get("sym", "NQ")
        try:
            fo = self._nt_feed.forming_open(sym, now=int(self.clock())) if self._nt_feed is not None else None
            if fo:
                return float(fo[1])
        except Exception:
            pass
        px = (self.state or {}).get("price")
        if px:
            return float(px)
        q, u = pos.get("qty"), pos.get("unrealized")
        if q and u is not None and pos.get("entry") is not None:
            from . import lit as _lit
            from .sizing import LIVE_COMM          # the position's unrealized is booked at the live commission
            d = 1 if pos.get("dir", 1) == 1 else -1
            return float(pos["entry"]) + d * (float(u) / float(q) + LIVE_COMM) / _lit.PV
        return None

    def _exit_pnl(self, pos) -> dict:
        """{"exit_t", "pnl", "pnl_est"} of a clock / phone flatten of the ROUTED position, at the market now (_kill_pnl), else {}:
        without it the exit counted $0 in the day's loss, the eval days and the next trade's size (q-engine 12-26)."""
        if not isinstance(pos, dict) or self._open_routed is None or pos.get("entry_t") != self._open_routed:
            return {}
        pnl = self._kill_pnl(pos, int(self._open_qty or pos.get("qty") or 0))
        return {"exit_t": int(self.clock()), "pnl": pnl, "pnl_est": True} if pnl is not None else {}

    def _kill_pnl(self, pos, qty):
        """$ of the kill-switch flatten at the routed size (first entry + every routed add), at the market now, costs in."""
        try:
            from . import lit as _lit
            from .sizing import LIVE_COMM          # what the broker charges a micro round trip (not the backtest's $1.40)
            px = self._kill_mark_px(pos)
            if px is None or pos.get("entry") is None or not qty:
                return None
            d = 1 if pos.get("dir", 1) == 1 else -1
            pnl = int(qty) * (d * (px - float(pos["entry"])) * _lit.PV - LIVE_COMM)
            self._sync_adds(pos.get("entry_t"))
            for a in self._open_adds:
                if a.get("entry_t") == pos.get("entry_t"):
                    pnl += int(a["qty"]) * (d * (px - float(a["px"])) * _lit.PV - LIVE_COMM)
            return round(pnl, 2)
        except Exception as e:
            self._note_error(f"kill switch P&L not booked: {e.__class__.__name__}: {e}")
            return None

    def _route(self, action):
        if self.adapter is None:
            self.adapter = ADAPTERS["paper"](self.cfg)
        hedge = self._keepalive_yield(action, self)       # an open keep-alive here / the other way closes first (OFF by default)
        if not hedge:
            hedge = self.accts.opposite_open(1 if action.get("side") == "buy" else -1) \
                if self.accts is not None and action.get("side") in ("buy", "sell") else None
        if not hedge and getattr(self, "fleet", None) is not None and action.get("side") in ("buy", "sell"):
            try:                                          # engine/fleet.py: no hedge vs a follower (an error fails closed)
                hedge = self.fleet.opposite_open(1 if action.get("side") == "buy" else -1)
            except Exception as e:
                hedge = f"hedging guard: the fleet's positions are unreadable ({e.__class__.__name__}): not routed"
        try:
            # extra accounts: never long on one account and short on another (engine/multi_account.opposite_open)
            res = {"ok": False, "error": "REFUSED: " + hedge} if hedge else self.adapter.send(action)
        except Exception as e:  # never let a broker error kill the loop
            res = {"ok": False, "error": str(e)}
            self._note_error(f"adapter {getattr(self.adapter, 'name', '?')} send failed: {e}")
        self.ledger.append({"t": int(self.clock()), **action, "result": res})
        self._log("order", f"{action['side'].upper()} {action.get('qty', '')} {action['sym']} -> {res.get('ok')}", result=res)
        self._life_routed(action, res)
        self._save_state()
        return res

    def _adapter_tick(self):
        """Adapters that manage broker orders between bars (NinjaTrader: late fill reports, bracket health, flat-time
        safety) get one tick() per poll, before the data fetch so a failing feed cannot skip it. Never raises."""
        ad = self.adapter
        if self.accts is not None and not self.kill:
            self.accts.tick()                       # the extra accounts' adapters (never raises)
        if self.acct_b is not None and not self.kill:
            self.acct_b.adapter_tick()              # account B's adapter (never raises)
        if not self.kill:
            for ar in self._rapid_atlases():
                ar.adapter_tick()                   # ATLAS on each Rapid EOD (never raises)
        if getattr(self, "acct_c", None) is not None and not self.kill:
            self.acct_c.adapter_tick()              # account C's adapter (never raises)
        if not self.kill:
            for rb in rapid_blitzes_of(self):
                rb.adapter_tick()                   # BLITZ on each Rapid EOD 25K eval (never raises)
        if getattr(self, "fleet", None) is not None and not self.kill:
            self.fleet.adapter_tick()               # the fleet followers' adapters (engine/fleet.py, never raises)
        if self.kill or not getattr(ad, "loop_tick", False) or not callable(getattr(ad, "tick", None)):
            return
        try:
            ad.tick()
        except Exception as e:
            self._note_error(f"adapter {getattr(ad, 'name', '?')} tick failed: {e.__class__.__name__}: {e}")

    def _broker_stop(self, entry_t):
        """The stop the broker was last given for this entry: its bracket, then every modify it accepted."""
        stop = None
        for r in self.ledger:
            if r.get("entry_t") != entry_t:
                continue
            if r.get("side") in ("buy", "sell"):
                stop = r.get("stop")
            elif r.get("side") == "modify" and (r.get("result") or {}).get("ok"):
                stop = r.get("stop")
        return stop

    def _route_stop_move(self, pos, sym):
        """The model moved the stop of the routed position (breakeven at 1R): tell the broker once per new level. A refused
        modify is retried on the next polls, at most 3 times per level. Stops are only ever tightened."""
        et_, new = pos.get("entry_t"), tick_px(pos.get("stop"), 1 if pos.get("dir", 1) == 1 else -1)
        last = self._broker_stop(et_)
        if new is None or last is None or abs(float(new) - float(last)) < 1e-9:
            return
        d = 1 if pos.get("dir", 1) == 1 else -1
        if (float(new) - float(last)) * d < 0:
            return
        if (et_, new) in self._modify_gaveup:
            return
        ready = getattr(self.adapter, "has_open_bracket", None)
        if callable(ready) and not ready(et_):
            return          # nothing at the broker to move yet (entry refused, or its stop not placed yet): next poll
        tries = sum(1 for r in self.ledger if r.get("entry_t") == et_ and r.get("side") == "modify" and r.get("stop") == new)
        if tries >= 3:
            self._modify_gaveup.add((et_, new))
            self._log("risk", f"Broker refused the stop move to {new:.2f} three times: the broker stop stays at {last:.2f}. "
                              "Check the stop in the broker platform by hand.")
            return
        reason = "BE" if (float(new) - float(pos.get("entry") or new)) * d >= 0 else "STOP MOVE"
        self._route({"sym": sym, "side": "modify", "qty": self._open_qty or pos.get("qty"), "stop": new, "reason": reason,
                     "entry_t": et_})

    # ------------------------------------------------------------------ LIT scale-in (engine/lit.py "scale_in", default off)
    def _adds_qty(self, entry_t) -> int:
        """Micros of the scale-in adds routed to the position of entry_t (0 without adds), from the broker's real fills."""
        self._sync_adds(entry_t)
        return sum(int(a.get("qty") or 0) for a in self._open_adds if a.get("entry_t") == entry_t)

    def _routed_pnl(self, tr, qty):
        """$ P&L of a finished trade at the routed size: the first entry's qty, plus every scale-in add routed to it at its
        own price (the model's add qty may differ from the routed one: the eval caps size the routed adds). Booked at the
        live commission engine/sizing.LIVE_COMM ($1.90 a micro; tr["pnl"] from engine/lit_live.py already is)."""
        self._sync_adds(tr["entry_t"])
        adds = [a for a in self._open_adds if a.get("entry_t") == tr["entry_t"]]
        if not tr.get("adds") and not adds:
            return round(tr["pnl"] * qty / tr["qty"], 2) if tr["qty"] else tr["pnl"]
        from . import lit as _lit
        from .sizing import LIVE_COMM
        d = 1 if tr.get("dir", 1) == 1 else -1
        xp = float(tr["exit_price"])
        pts = float(tr["pts"]) if tr.get("pts") is not None else d * (xp - float(tr["entry"]))
        pnl = qty * (pts * _lit.PV - LIVE_COMM)
        for a in adds:                     # a["px"]: the broker's fill when reported (_sync_adds), else the model's price
            pnl += int(a["qty"]) * (d * (xp - float(a["px"])) * _lit.PV - LIVE_COMM)
        return round(pnl, 2)

    def _add_qty(self, pos, an) -> int:
        """Micros for a scale-in add, as the backtest sizes it.
        Normal mode (the LIT rule, no eval caps): the model's add (engine/lit.py simulate_x + scale_trade, i.e. what run_x
        books) at the routed size: int(model add x routed micros / model micros), = the model's add when the bot routes the
        model's size. Eval modes (two_week / eval / safe_eval, as the research eval path tools/lit_big_ideas.py sizes them):
        engine/sizing.scale_in_qty at the ROUTED size: the add's open risk inside the first entry's $ risk, 60% of the room
        to the trailing floor and the $1,000 soft daily loss left today. The whole position at most max_micros.
        Fails closed (0) in an eval mode. Optional live_model.json "lit_sizing" switches (absent = today's behaviour):
        "scale_in_from_session": N = no add before eval session N; "scale_in_funded": false = no add on a funded account."""
        from . import sizing as _sz
        lsz = getattr(self, "_lit_sizing", None) or {}
        mode = str(lsz.get("mode") or "")
        try:
            si = ((self.state or {}).get("strategy") or {}).get("params", {}).get("scale_in") or {}
            q0 = int(self._open_qty or pos.get("qty") or 0)
            maxq = min(40, int((self.cfg.get("params") or {}).get("max_micros") or 40))
            if mode not in ("two_week", "eval", "safe_eval", "funded"):
                qm = int(pos.get("qty") or 0)
                n = int(int(an.get("qty") or 0) * q0 / qm + 1e-9) if qm else 0
                return max(0, min(n, maxq - q0 - self._adds_qty(pos.get("entry_t"))))
            state = None
            if mode == "funded" and lsz.get("scale_in_funded") is False:
                return 0                          # owner switch (research/writeups/lit-edge-2026-10-30.md): no adds once funded
            if mode in ("two_week", "eval", "safe_eval"):
                st = self.eval_state() or {}
                if int(lsz.get("scale_in_from_session") or 0) > int(st.get("session") or 1):
                    return 0                      # owner switch: adds on the eval only from this eval session on
                if st and lsz.get("pass_lock") is not False and float(st.get("profit") or 0) + float(st.get("cum") or 0) \
                        >= float(((lsz.get("two_week") or {}).get("acct") or {}).get("target", _sz.TW_50K["target"])):
                    return 0                      # a passed eval (the 1-micro minimum-days trade): never add to it
                state = {"room": self.eval_room(), "cum": float(st.get("cum", self.day_pnl_routed()) or 0.0)}
            prev = [{"rk": float(a["rk"]), "prev_rk": list(a.get("prev_rk") or [])} for a in (pos.get("adds") or [])][:int(an["n"]) - 1]
            qa = _sz.scale_in_qty(q0, q0, float(pos["risk_pts"]), prev + [{"rk": float(an["rk"]), "prev_rk": list(an.get("prev_rk") or [])}],
                                  f=si.get("f", an.get("f", 1.0)), state=state, max_micros=maxq)
            return int(qa[-1])
        except Exception as e:
            self._note_error(f"scale-in sizing failed ({mode or 'normal'}): {e.__class__.__name__}: {e}")
            return 0

    def _route_add(self, pos, sym):
        """LIT scale_in: the model decided an add on the close of its 1m CISD candle (position "add_now"): route it at market
        at once, exactly once (the backtest fills it at the next 1m open + 1 tick). The stop and target then cover the whole
        position (NinjaTrader: the bracket's quantity grows, engine/ninjatrader.py add_to_position). An add the model filled
        before this process saw its decision is never chased."""
        et_ = pos.get("entry_t")
        for i, a in enumerate(pos.get("adds") or []):
            key = ("add", et_, i + 1)
            if key not in self.seen:
                self.seen.add(key)
                self._log("risk", f"Scale-in add {i + 1} at {_et(int(a['t'])):%H:%M} ET NOT routed: seen after its fill bar - not chasing")
        routed_n = {int(a["n"]) for a in self._open_adds if a.get("entry_t") == et_}
        if len(pos.get("adds") or []) < max(routed_n or {0}) and not pos.get("add_now") and not getattr(self, "_add_warned", None) == et_:
            self._add_warned = et_
            self._log("warn", f"Scale-in: an add was routed for the {_et(et_):%H:%M} ET entry but the model's trade has none once its "
                              "fill bar closed (priced from an estimate); the broker keeps it under the same stop/target")
        an = pos.get("add_now")
        if not an:
            return
        key = ("add", et_, int(an["n"]))
        if key in self.seen:
            return
        self.seen.add(key)
        self._save_state()          # marked done BEFORE the broker call: a crash / restart mid-call never sends this add again
        if not (self.cfg.get("adapter") == "paper" or getattr(self.adapter, "route_adds", False)):
            self._log("risk", f"Scale-in add NOT routed: adapter {self.cfg.get('adapter')} cannot add to a position")
            return
        if self.health.get("entries_blocked"):
            self._log("risk", f"Scale-in add at {_et(int(an['t'])):%H:%M} ET NOT routed: feed stale")
            return
        age = int(self.clock()) - int(an["t"])
        max_age = float(self.cfg.get("add_max_age_s", 20))
        if age > max_age:            # the backtest fills the add at the open of the bar after its CISD candle: never chase it
            self._log("risk", f"Scale-in add at {_et(int(an['t'])):%H:%M} ET NOT routed: seen {age} s after its 1m CISD candle "
                              f"closed (limit {max_age:.0f} s) - not chasing")
            return
        d = 1 if pos.get("dir", 1) == 1 else -1
        if getattr(self.adapter, "route_stop_moves", False):
            # the add is sized at the breakeven risk: the broker's stop must be at the model's (breakeven incl. be_off) stop
            want, have = tick_px(pos.get("stop"), d), self._broker_stop(et_)
            if have is None or want is None or abs(float(have) - float(want)) > 1e-9:
                msg = (f"Scale-in add at {_et(int(an['t'])):%H:%M} ET NOT routed: the broker stop is "
                       f"{'unknown' if have is None else f'{float(have):.2f}'}, the add was sized at the breakeven stop "
                       f"{'?' if want is None else f'{float(want):.2f}'} (stop move refused or not sent yet)")
                self._log("risk", msg)
                try:
                    from . import push
                    self._push_send(push.text_payload("PC", "risk", "Scale-in add skipped", msg, key=f"addbe:{et_}:{int(an['n'])}"))
                except Exception:
                    pass
                return
        q = self._add_qty(pos, an)
        if q < 1:
            self._log("risk", f"Scale-in add at {_et(int(an['t'])):%H:%M} ET skipped: 0 micros inside the risk budget / eval caps")
            return
        self._log("system", f"LIT scale-in: CISD closed at {_et(int(an['cisd_t'])):%H:%M} ET, MARKET add of {q} sent at once "
                            f"({int(self.clock()) - int(an['t'])} s after the close)" + ("; priced from the CISD close" if an.get("est") else ""))
        rr = self._route({"sym": sym, "side": "add", "qty": q, "dir": d, "stop": tick_px(pos.get("stop"), d),
                          "target": tick_px(pos.get("target"), d, target=True), "entry": an["px"], "entry_t": et_,
                          "n": int(an["n"]), "add_t": int(an["t"])})
        if rr.get("ok") or rr.get("pending") or (rr.get("add_id") and int(rr.get("filled") or 0) > 0):
            # the broker's real fill when it reported one (qty, price); a pending / partial add is corrected from the
            # adapter's fills later (_sync_adds: late fill, cancel after 45 s, partial)
            fq = int(rr.get("filled") or 0)
            self._open_adds.append({"entry_t": et_, "n": int(an["n"]), "qty": fq if fq > 0 else q,
                                    "px": float(rr["fill_px"]) if fq > 0 and rr.get("fill_px") else float(an["px"]),
                                    "t": int(an["t"]), "est": bool(an.get("est")), "asked": q,
                                    "real": fq > 0 and bool(rr.get("fill_px"))})
            self._save_state()

    def _sync_adds(self, entry_t):
        """The adds of entry_t from the adapter's real fills (NinjaTrader add_fills): a late fill, a partial fill, an add
        cancelled unfilled after 45 s (-> 0 micros). Paper / adapters without fill reports: unchanged. Never raises."""
        fn = getattr(self.adapter, "add_fills", None)
        if not callable(fn):
            return
        try:
            real = {int(a["n"]): a for a in fn(entry_t) or []}
        except Exception as e:
            self._note_error(f"scale-in fills not read: {e.__class__.__name__}: {e}")
            return
        changed = False
        known = {int(a.get("n") or 0) for a in self._open_adds if a.get("entry_t") == entry_t}
        for n, r in sorted(real.items()):
            # an add the broker has but this ledger lost (a crash between the adapter's order file and LiveBot's save):
            # booked from the broker's real fill, never at a guessed size
            if n not in known and int(r.get("filled") or 0) > 0 and r.get("fill_px"):
                self._open_adds.append({"entry_t": entry_t, "n": n, "qty": int(r["filled"]), "px": float(r["fill_px"]),
                                        "t": None, "est": False, "asked": int(r.get("qty") or 0), "real": True,
                                        "restored": True})
                self._log("risk", f"Scale-in add {n} for the {_et(int(entry_t)):%H:%M} ET entry found in NinjaTrader's fills "
                                  f"({int(r['filled'])} @ {float(r['fill_px']):.2f}) but not in the ledger: booked from the fill")
                changed = True
        for a in self._open_adds:
            if a.get("entry_t") != entry_t or int(a.get("n") or 0) not in real:
                continue
            r = real[int(a["n"])]
            if int(r.get("filled") or 0) > 0 and r.get("fill_px"):
                new = {"qty": int(r["filled"]), "px": float(r["fill_px"]), "real": True}
            elif r.get("status") in ("rejected", "cancelled"):
                new = {"qty": 0, "real": True}
            else:
                continue                                  # still working: keep the asked size until the broker says more
            if any(a.get(k) != v for k, v in new.items()):
                a.update(new)
                changed = True
        if changed:
            self._save_state()

    def _learn_es(self, sym, tf, now, secs, refresh=False):
        """ES 5m bars for the learning loop's ES features, fetched at most every 5 minutes; None when unavailable. The poll
        reads the last copy (the 5-year ES merge never sits before LIT's routing); refresh=True, after the routing, fetches
        a new one when it is 5 minutes old. Only the very first poll waits for it."""
        if self.state_path != STATE_PATH:      # test harnesses: no extra feed (the ES features are then unknown)
            return None
        c = getattr(self, "_es_cache", None)
        if c and (now - c[0] < 300 or not refresh):
            return c[1]
        es = None
        if PARTNER.get(sym) in YAHOO:
            keep = dict(self.health)
            try:
                es, _ = self._merged(PARTNER[sym], tf, now, secs)
            except Exception as e:
                self._note_error(f"partner {PARTNER.get(sym)} unavailable (learning features): {e}")
            self.health.clear(); self.health.update(keep)
            if self.no_yahoo and es is not None and (not len(es) or (market_open(now) and int(es["time"].max()) + 1800 < now)):
                es = None                      # no fresh ES without Yahoo (no MES chart in NinjaTrader): features unknown, not stale
        self._es_cache = (now, es)
        return es

    def _journal(self, tr, qty):
        """The LIT learning loop's journal (engine/lit_learn.py): one record per routed LIT exit, source "pc", with the
        routed micros and $ (the real bot only; test harnesses run with their own state_path). Never raises into routing."""
        if self.state_path != STATE_PATH or (self.state or {}).get("model") != "lit":
            return
        try:
            from . import lit_learn
            lr = tr.get("learn") or {}
            pnl = round(tr["pnl"] * qty / tr["qty"], 2) if tr.get("qty") else tr["pnl"]
            rec = lit_learn.record(tr, "pc", f=lr.get("f"), post=tr.get("post"), qty=qty, pnl=pnl,
                                   learn=getattr(self, "_learn_at", {}).get(tr["entry_t"]))
            if lit_learn.append_journal([rec]):
                self._log("system", f"Learning journal: {rec['exit']} {rec['r']:+.2f}R"
                                    + (f", cause {rec['cause']}" if rec.get("cause") else ""))
        except Exception as e:
            self._note_error(f"learning journal failed: {e}")

    def _remember(self, tr, sym, note=None):
        """Persistent trade memory (engine/memory.py): store a completed routed trade. Never raises into routing.
        Source: 'live' only for a real-money adapter (Tradovate env=live, TradersPost); paper and demo are 'paper'."""
        try:
            from .memory import MEMORY
            name = str(self.cfg.get("adapter") or "paper")
            env = getattr(self.adapter, "env", None)
            if name == "paper":
                source = "paper"
            elif env is not None:            # Tradovate adapters know their own environment
                source = "live" if env == "live" else "paper"
            else:                            # TradersPost webhook: a real broker account
                source = "live"
            row = dict(tr, **({"memory_note": note} if note else {}))
            tid, new = MEMORY.record_trade(row, source, sym, self.cfg.get("tf"), getattr(self, "_params", None) or self.cfg.get("params"))
            if new:
                self._log("system", f"Memory: stored {source} trade #{tid} ({tr.get('exit_reason')} {float(tr.get('pnl_r') or 0):+.2f}R)")
        except Exception as e:
            self._note_error(f"memory record failed: {e}")

    # ------------------------------------------------------------------ persistence (restart safety)
    def _state_blob(self):
        return {"version": STATE_VERSION, "saved_at": int(self.clock()), "day": trading_day(self.clock()),
                "sym": self.cfg.get("sym"), "tf": self.cfg.get("tf"), "adapter": self.cfg.get("adapter"),
                "started_at": self.started_at, "kill": self.kill, "eod_sent": self._eod_sent, "guard_key": self._guard_key,
                "open_routed": self._open_routed, "open_qty": self._open_qty, "open_adds": self._open_adds,
                "blocked_entries": sorted(self._blocked_entries),
                "flattened": sorted(self._flattened), "no_entries_day": self._no_entries_day, "provisional": {str(k): v for k, v in self._provisional.items()},
                "open_src": self._open_src, "second_prov": {str(k): v for k, v in self._second_prov.items()},
                "seen": [list(k) for k in sorted(list(self.seen), key=_seen_t)[-2000:]], "ledger": self.ledger[-300:],
                "week_exits": self.lit_week_hist() if self.cfg else [], "eval_days": self.eval_days() if self.cfg else {},
                "day_pnl_routed": self.day_pnl_routed(), "trades_today": self.trades_today(),
                **({"state_block_day": self._state_block_day} if self._state_block_day else {})}

    _save_mx = threading.RLock()          # one writer at a time: the poll, the server's and the phone's threads share one .tmp file

    def _save_state(self):
        with self._save_mx:
            self._save_state_locked()

    def _save_state_locked(self):
        if not self.cfg:
            return
        try:
            os.makedirs(os.path.dirname(self.state_path), exist_ok=True)
            tmp = self.state_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self._state_blob(), f, default=_jsonable)
            from .fsutil import replace as _replace
            from . import state_safe as _ss
            _ss.rotate(self.state_path, self._state_good)   # night-statesafe: the previous good copy -> live_state.json.bak
            _replace(tmp, self.state_path)            # retried: Windows refuses a replace while a reader has it open
            self._state_good = True
        except Exception as e:
            # night-faults 2026-11-23: was silent (health only). Logged every time; the real bot also pushes the private
            # problem topic once per 30 min (disk full: a restart would lose today's ledger, kill flag and alert keys)
            self._note_error(f"state save failed: {e.__class__.__name__}: {e}")
            now = int(self.clock())
            if self.state_path == STATE_PATH and now - int(getattr(self, "_save_alert_t", 0) or 0) >= 1800:
                self._save_alert_t = now
                self._problem_bg({"key": f"state_save:{now // 1800}", "code": "bot_down", "title": "Bot cannot save its state",
                                  "body": f"{e.__class__.__name__}: {str(e)[:120]}. Trading goes on; free disk space "
                                          "(tools/bat/CLEAN_STORAGE.bat) so a restart keeps today's trades."})

    def _problem_bg(self, p):
        """One private problem push (engine/notify.instant_problem) in a daemon thread: the internet being down never blocks
        the poll. Never raises."""
        def go():
            try:
                from . import notify as _nt
                _nt.instant_problem(p)
            except Exception:
                pass
        try:
            threading.Thread(target=go, name="problem-push", daemon=True).start()
        except Exception:
            pass

    def _restore(self, clear_kill=False):
        """Pick up today's ledger / kill flag / alert de-dup keys after a server restart. Older files are ignored."""
        from . import state_safe as _ss
        today = trading_day(self.clock())
        got = _ss.load(self.state_path, lambda b: b.get("day"), today)
        if got["blob"] is None and not got["damaged"]:
            return
        s = got["blob"]
        if got["damaged"]:
            # night-statesafe 2026-11-23: never a clean day (that dropped the kill flag and today's daily loss)
            nm = os.path.basename(self.state_path)
            if s is not None and not _ss.bak_complete(s, today, trading_day, getattr(self.adapter, "audit_path", None),
                                                      getattr(self.adapter, "account", None)):
                self._log("warn", f"{got['why']}: today's backup {nm}.bak misses an order sent after it: not used")
                s = None             # red team 2026-11-23: an order after the .bak = its P&L / daily loss would be missing
            if s is not None:
                self._log("warn", f"{got['why']}: restored from today's backup {nm}.bak")
            else:
                rb = None
                if self.cfg:
                    ad = self.adapter
                    rb = _ss.rebuild_lit(today, trading_day, getattr(ad, "audit_path", None), getattr(ad, "account", None))
                if rb is not None:
                    s = {"version": STATE_VERSION, "day": today, "sym": self.cfg.get("sym"), "tf": self.cfg.get("tf"),
                         "ledger": rb["ledger"], "kill": rb["kill"], "saved_at": rb["copy_t"]}
                    ob = got.get("old_bak")          # the earlier days (weekly stop, the eval's days) from an older backup
                    if isinstance(ob, dict) and ob.get("sym") == self.cfg.get("sym"):
                        s.update({k: ob[k] for k in ("week_exits", "eval_days") if k in ob})
                    self._log("warn", f"{got['why']}: today's {len(rb['ledger'])} ledger rows and the kill flag "
                                      f"({'ON' if rb['kill'] else 'off'}) rebuilt from logs/exec_audit")
                else:
                    self._state_block_day = today
                    self.health["state_damaged"] = got["why"]
                    self._log("risk", f"{got['why']}: today's numbers cannot be rebuilt: NO NEW ENTRIES for the rest of today "
                                      "(exits and brackets untouched)")
                    _ss.alert(nm, today, self.state_path == STATE_PATH)
                    ob = got.get("old_bak")          # an older backup still carries the week's / the eval's earlier days
                    s = ob if isinstance(ob, dict) and ob.get("sym") == (self.cfg or {}).get("sym") else None
                    if s is None:
                        return
        else:
            self._state_good = True
        if s.get("state_block_day") == today:
            self._state_block_day = today            # a damaged-state pause outlives a restart the same day
        try:                         # engine/keepalive: the saved ledger's CONFIRMED fill days outlive an earlier day's ledger
            from . import keepalive as _ka
            self._ka_seed = _ka.seed_days(s.get("ledger") or [])
        except Exception:
            pass
        if s.get("sym") == self.cfg.get("sym"):
            # kept across days: the LIT weekly stop needs this week's earlier stop-outs, safe_eval the eval's daily P&L
            from .lit import iso_week
            wk = iso_week(today)
            self._week_prev = [r for r in (s.get("week_exits") or []) if r.get("day") and r["day"] != today and iso_week(r["day"]) == wk]
            self._eval_prev = {d: float(v) for d, v in (s.get("eval_days") or {}).items() if d != today}
            self._void_refused_days()
            self._repair_recounted_days(s.get("ledger") or [], today)
        if s.get("day") != today or s.get("sym") != self.cfg.get("sym") or s.get("tf") != self.cfg.get("tf"):
            self._log("system", f"Ignoring live_state.json from {s.get('day')} {s.get('sym')} {s.get('tf')} (today is {today})")
            return
        self.ledger = list(s.get("ledger") or [])
        self.seen = {tuple(k) for k in s.get("seen") or []}
        self._eod_sent = s.get("eod_sent")
        self._guard_key = s.get("guard_key")
        self._open_routed = s.get("open_routed")
        self._open_qty = s.get("open_qty")
        self._open_adds = [a for a in (s.get("open_adds") or []) if isinstance(a, dict)]
        self._blocked_entries = set(s.get("blocked_entries") or [])
        self._flattened = set(s.get("flattened") or [])
        self._no_entries_day = s.get("no_entries_day")
        self._provisional = {int(k): v for k, v in (s.get("provisional") or {}).items()}
        self._open_src = s.get("open_src") if self._open_routed is not None else None
        self._second_prov = {int(k): v for k, v in (s.get("second_prov") or {}).items() if isinstance(v, dict)}
        if s.get("started_at"):
            self.started_at = min(self.started_at, int(s["started_at"]))
        self.kill = bool(s.get("kill")) and not clear_kill
        self._restored = {"ledger": len(self.ledger), "open_routed": self._open_routed, "kill": self.kill,
                          "started_at": self.started_at, "saved_at": s.get("saved_at")}
        self._log("system", f"Restored live state from {os.path.basename(self.state_path)} (saved {_et(s.get('saved_at', 0)):%H:%M:%S} ET): "
                            f"{len(self.ledger)} ledger rows, open routed position {'@' + _et(self._open_routed).strftime('%H:%M') if self._open_routed else 'none'}"
                            f"{' (' + str(self._open_src) + ', a second strategy)' if self._open_src else ''}, "
                            f"kill={'ON' if self.kill else 'off'}, day P&L routed ${self.day_pnl_routed():+,.0f}, {self.trades_today()} trades today")

    def day_pnl_routed(self):
        day = trading_day(self.clock())
        return round(sum(float(r.get("pnl") or 0) for r in self.ledger if r.get("side") == "exit" and trading_day(r["t"]) == day), 2)

    def trades_today(self):
        day = trading_day(self.clock())
        return sum(1 for r in self.ledger if r.get("side") in ("buy", "sell") and trading_day(r["t"]) == day)

    # ------------------------------------------------------------------ one decision cycle
    def poll_once(self):
        t0 = time.perf_counter()
        sym, tf = self.cfg["sym"], self.cfg["tf"]
        secs = TF_SECONDS[tf]
        now = int(self.clock())
        self._poll_wall0 = time.time()                    # fix wave 12-22: bar files written after this are news (_await_nt_bar / _catch_5m)
        lap = _Laps(t0, now, self.clock)                  # night-1215-loopspeed: where the poll's time goes (health["poll_steps"], le-live post)
        self._laps, self._tail_deferred_now = lap, []
        if self.last_poll is not None and now < self.last_poll - 5:
            self._log("warn", f"clock moved backwards by {self.last_poll - now}s (last poll {_et(self.last_poll):%H:%M:%S} ET, now {_et(now):%H:%M:%S})")
        self.health["fallback"] = False
        self.health["nt_down"] = self.health["nt_down_1m"] = None      # set by this poll's NinjaTrader fetches (no_yahoo)
        self._adapter_tick()
        self._keepalive_tick(None, now, may_open=False)   # an open keep-alive past its hold is closed even if the feed fails
        if not getattr(self, "_unplaced_scanned", False):
            self._unplaced_scanned = True
            self._void_unplaced_exits()
            self._push_recount_fix()
        self._refresh_guard()
        lap("prep")
        df, drops = self._merged(sym, tf, now, secs)
        lap("bars")
        if len(df) == 0:
            raise RuntimeError("no bars available (history empty and refresh failed)")
        self.health["dropped"] = drops
        if drops["misaligned"] or drops["malformed"]:
            self._log("warn", f"dropped {drops['misaligned']} misaligned / {drops['malformed']} malformed bars from the feed")
        self._detect_revisions(df, secs)
        df_full = df                          # LIT keeps the previous month (its levels), engine/lit_live.py trims it
        window_days = float(self.cfg.get("window_days") or 0)
        if window_days > 0:
            df = df[df["time"] >= df["time"].max() - window_days * 86400]
        # ---- freshness: age = seconds since the last closed bar's close
        last_close = int(df["time"].max()) + secs
        age = now - last_close
        stale = age > 2 * secs + 60
        mopen = market_open(now)
        et_mod = _et(now).hour * 60 + _et(now).minute
        from .lab_adapter import engine_model, live_model
        lm = live_model()                     # live_model.json: which strategy the paper bot / cloud monitor trades
        model = self.cfg.get("model") or lm["model"]
        if model != lm["model"] and model == "engine":
            lm = engine_model()               # cfg pins the old engine while live_model.json runs another model
        eng_params = self.cfg.get("params") or (lm["params"] if model == "engine" else {})
        params = merge_params({**eng_params, "live": True})
        self._params = params
        lit_p = None
        if model == "lit":
            from . import lit as _lit
            lit_p = {**_lit.DEFAULTS, **(self.cfg.get("model_params") or lm.get("lit") or {})}
        windows = lit_p["window"] if lit_p else params["entry_windows"]
        in_entry_window = any(a <= et_mod < z for a, z in windows)
        was_stale = self.health["stale"]
        self.health.update({"data_age_s": int(age), "stale": bool(stale), "market_open": mopen, "last_bar_t": int(df["time"].max())})
        b5 = int(now - now % 300)                         # fix wave 12-22: this 5m open's bar is not in this poll's bars yet
        self.health["bar_5m_behind"] = b5 if (secs == 300 and mopen and last_close < b5) else None
        if stale and mopen:
            self.health["stale_polls"] += 1
            if not was_stale:
                self._log("warn", f"DATA STALE: last closed bar {_et(df['time'].max()):%H:%M} ET, age {age // 60} min "
                                  f"(source {self.cfg.get('data_source')}{', fallback' if self.health['fallback'] else ''})")
        else:
            if was_stale and mopen:
                self._log("system", f"Data fresh again (age {age}s)")
            self.health["stale_polls"] = 0
        block = bool(stale and mopen and in_entry_window and self.health["stale_polls"] > int(self.cfg.get("stale_polls_block", 3)))
        was_blocked = self.health["entries_blocked"]
        if block and not was_blocked:
            self._log("risk", f"Feed stale for {self.health['stale_polls']} polls inside an entry window: NEW entries blocked "
                              "(open positions are still managed)")
        self.health["entries_blocked"] = block
        base = from_frame(sym, tf, df)
        if model == "lit":
            from . import lit_live
            df1 = self._lit_1m(sym, now, int(df_full["time"].min())) if lit_p.get("tf") == "1m" else None
            lap("bars_1m")
            # forming / early: an entry is decided the moment its 1m CISD candle closes and routed at market at once
            # (state "enter_now"), sized from the forming 1m bar's open when the feed shows it (research/writeups/lit-live-fills.md)
            brain_keep = {}                   # the Bot Brain reads this run's market after the poll (engine/brain.py)
            res = lit_live.run(df_full, lit_p, one_min=df1, now=now, sym=sym, week_hist=self.lit_week_hist(),
                               forming=self._forming.get((sym, 60)) if df1 is not None else None, early=True,
                               learn=True, es_df=self._learn_es(sym, tf, now, secs),   # learning loop (engine/lit_learn.py)
                               keep=brain_keep)
            lap("lit_run")
            last1 = int(df1["time"].max()) if df1 is not None and len(df1) else None
            self.health["last_1m_bar_t"] = last1
            self.health["bar_1m_behind"] = bool(last1 is not None and mopen and last1 + 60 < now - now % 60)
        elif model.startswith("lab:"):
            from . import lab_adapter
            es_df = None
            if PARTNER.get(sym) in YAHOO:
                try:
                    es_df, _ = self._merged(PARTNER[sym], tf, now, secs)
                    es_df = es_df[es_df["time"] >= int(df["time"].min())]
                except Exception as e:
                    self._note_error(f"partner {PARTNER.get(sym)} unavailable: {e}")
            res = lab_adapter.run(model[4:], df, self.cfg.get("model_params") or lm["params"], es_df)
        else:
            partner = self._partner(sym, tf, now, secs, int(df["time"].min()))
            htf = self._htf(sym, now)
            eng = Engine(base, htf=htf, partner=partner, params=params).run()
            res = eng.result()
        self.state = res["state"]
        if model == "lit":
            try:                                          # engine/lit_pause (owner 12-21): LIT in shadow, no new entry routed
                self._lit_pause_apply(res, sym, now)
            except Exception as e:                        # fails CLOSED for LIT only: no new LIT entry, ATLAS still trades
                self._note_error(f"LIT pause check failed ({e.__class__.__name__}: {e}): no new LIT entry this poll")
                st0 = self.state if isinstance(self.state, dict) else {}
                for k in ("enter_now", "position"):
                    x = st0.get(k)
                    if isinstance(x, dict) and not self._lit_held(x.get("entry_t")):
                        try:
                            self._blocked_entries.add(int(x["entry_t"]))
                        except Exception:
                            pass
                        st0[k] = None
                if st0.get("setups"):
                    st0["setups"] = {}
        try:                                              # fix wave 12-22: the owner's entry pause leads the model line (display only)
            self._entry_pause_label(now)
        except Exception as e:
            self._note_error(f"entry pause label failed ({e.__class__.__name__}: {e})")
        # no Yahoo: a NinjaTrader feed that is down blocks NEW entries at once (no 3-poll grace, nothing to fall back to)
        nt_why = (self.health.get("nt_down") or (self.health.get("nt_down_1m") if model == "lit" else None)) if self.no_yahoo else None
        nt_block = bool(nt_why and mopen and in_entry_window)
        if nt_block and not self.health["entries_blocked"] and not was_blocked:
            self._log("risk", f"FEED STALE: NinjaTrader bars missing or stale ({nt_why}) - NEW entries blocked, no Yahoo fallback "
                              "(an open position keeps its broker stop / target and is still managed)")
        # night-1215 contract guard (engine/contracts.py): a LIT window that still holds a roll-sized step in a roll window
        # mixes two contracts' prices; "contract_guard": "block" (start cfg or live_model.json; default "warn" = log only)
        # blocks NEW entries like DATA STALE until it is clean (open positions keep their brackets and are managed)
        from . import contracts as _ct
        cg = (self.health.get("contract") or {}).get(f"{sym}_{tf}") or {}
        cg_block = bool(_ct.guard_mode(self.cfg, lm) == "block" and cg.get("clean") is False and mopen and in_entry_window)
        if cg_block and not was_blocked and not self.health["entries_blocked"] and not nt_block:
            self._log("risk", f"MIXED CONTRACTS: {cg.get('why')} - NEW entries blocked until the window is on one contract")
        self.health["feed_block"] = nt_why if nt_block else (f"feed stale for {self.health['stale_polls']} polls" if block
                                                             else ("mixed contracts in the window" if cg_block else None))
        self.health["entries_blocked"] = block = bool(block or nt_block or cg_block)
        if not block and was_blocked:
            self._log("system", "Feed recovered: new entries allowed again")
        if model == "lit" and isinstance(self.state.get("lit"), dict):
            self.state["lit"]["basis"] = cg.get("basis")          # the contract every level of this poll is quoted on
        self.state["strategy"] = {"model": model, "label": lm.get("label", ""),
                                  "params": eng_params if model == "engine" else lit_p if model == "lit"
                                  else (self.cfg.get("model_params") or lm["params"])}
        # equity-curve filter: every finished signal goes into the shadow ledger; entries trade only while it's positive
        # (the real bot only: test harnesses run with their own state_path and must not touch the shared ledger)
        from . import equity_filter as _eqf
        self._eqf_cfg = lm.get("equity_filter") if self.state_path == STATE_PATH else None
        self._sizing_cfg = lm.get("sizing") if self.state_path == STATE_PATH else None   # late-entry size, fast-eval press
        self._lit_sizing = (self.cfg.get("lit_sizing") or lm.get("lit_sizing")) if model == "lit" else None   # normal/eval/fast_eval/safe_eval/two_week
        self._live_params = lm.get("params") or {}
        if self._eqf_cfg:
            try:
                _eqf.record(res["trades"])
            except Exception as e:
                self._note_error(f"shadow ledger update failed: {e}")
        self.state["equity_filter"] = eqf = _eqf.status(self._eqf_cfg)
        if model == "lit":
            try:
                self.state["eval_2wk"] = self.eval_clock()      # the two-week eval clock and the reset reminder
            except Exception as e:
                self._note_error(f"eval clock failed: {e}")
            self._eval_life_tick()                              # pass / fail day, min-days, weekly loss stop
            self._broker_tick()                                 # real balance from NinjaTrader: day-close anchor, drift push
        if self.state_path == STATE_PATH:
            self._narrate_filter(eqf, lm)
        self.last_poll = now
        self.bars_tail = base.to_records(max(0, len(base) - 400))
        self._emit_events(res, sym)
        self._eod_summary(res, sym, now)
        if model == "lit":
            self._hand_close_sync(sym, int(now))   # a position the owner closed by hand: booked, the account freed (day-handclose)
            self._combo_sync()                # the owner's combo switch (OFF: no file = nothing changes)
            self._combo_x_sync()              # the same on the 25K #2 (engine/combo25.py; OFF: no lane = nothing changes)
            if self.combo is not None or self._combo_live() or self.acct_x:
                self._combo_frames = (df_full, df1, int(now))   # _combo_refresh: ATLAS's trade on this poll's bars
        if model == "lit":                    # MFFU's 2% price-limit rule (engine/price_limit.py): one reading per poll, before
            try:                              # any account routes; only FUNDED accounts act on it (no entry, flatten)
                from . import price_limit as _pl
                self.health["price_limit"] = _pl.update(df_full, df1, now) or None
            except Exception as e:
                self._note_error(f"price-limit reading failed: {e.__class__.__name__}: {e}")
        lap("lit_misc")
        self._route_signals(res, sym, now, secs)
        lap("route")
        self.health["lit_ms"] = int((time.perf_counter() - t0) * 1000)   # poll start -> LIT decided and routed
        self._guards_tick(now)
        lap("guards")
        self._life_tick(now)
        lap("life")
        self.health["poll_ms"] = int((time.perf_counter() - t0) * 1000)
        self.health["last_ok_poll"] = now
        self.health["ok"] = not (self.health["stale"] and mopen) and not self.health["desync"]
        self._save_state()
        lap("save")
        if model == "lit":                    # after routing and the state save: never delays an order
            # account C (OFF by default): BLITZ on its own account right after LIT's routing, before the slower read-only
            # work: its edge needs the entry at the next bar's open (research/writeups/blitz-25k.md: 1 minute late halves the
            # 2-week pass). ATLAS still goes first on the other side: its opposite entry closes C first (AccountB._c_yield).
            self._account_c_tick(df_full, df1, sym, now)
            lap("c_route")
            self._rapid_blitz_tick(df_full, df1, sym, now)        # BLITZ on a Rapid EOD 25K eval (OFF unless one runs)
            lap("rapid")
            self._second_route_tick(df_full, df1, res, sym, now)   # routed second strategies (OFF by default): LIT routed first
            lap("second_route")
            # night-1215-loopspeed: ATLAS (account B) BEFORE the read-only work (ES learning bars, Bot Brain, alerts, charts):
            # its 5m open is probed within seconds of the poll's start, not after them (12-10: 59 "too late" holds)
            self._account_b_tick(df_full, df1, sym, now)           # account B (OFF by default): its own account, after LIT
            lap("atlas")
            self._fleet_tick(sym, now)                             # the fleet (OFF by default): copies of LIT / ATLAS / BLITZ
            lap("fleet")
            self._keepalive_tick(df1, now)                         # MFFU 7-day keep-alive (OFF by default, engine/keepalive.py)
            lap("keepalive")
        # ---- read-only work, after every order: alerts, ES learning bars, Bot Brain, "your call", paper twins, charts.
        # The real bot runs a step only while it fits before the next scheduled poll (+2 s / +32 s); a step that does not
        # fit waits for a poll with room (forced after TAIL_FORCE_S, never across a 5m open), so a slow step can no longer push the next poll
        # (and the next 5m open's ATLAS probe) a minute late (night-1215-loopspeed)
        self._tail_step("alerts", self._alerts_tick, now)
        if model == "lit":
            self._tail_step("es_learn", self._learn_es, sym, tf, now, secs, refresh=True, due=self._es_due(now))   # ES bars for the next polls' learning features
            self._tail_step("brain", self._brain_tick, res, lit_p, now, brain_keep)
            self._tail_step("tp_alert", self._tp_alert_tick, df_full, df1, sym, now)   # "your call" alert at +2.5R and turning (read-only, engine/tp_alert.py)
            self._tail_step("second", self._second_tick, df_full, df1, res, now)
            self._tail_step("charts", self._chart_tick, df_full, df1, res, now, brain_keep)  # trade pictures, background thread (read-only)
        ps = lap.block(now, deferred=self._tail_deferred_now)
        lp = getattr(getattr(self, "acct_b", None), "last_probe", None)
        if isinstance(lp, dict) and lp.get("tb") and now - int(lp["tb"]) < 300:
            ps["atlas_open"] = dict(lp)       # this 5m open: B's probe seconds after it (age_s = the poll's start)
            ro = [x for x in (self.health.get("atlas_opens") or []) if x.get("tb") != lp["tb"]]
            self.health["atlas_opens"] = (ro + [dict(lp)])[-12:]     # the last 12 opens B probed (le-live: lates at a glance)
        self.health["poll_steps"] = ps
        try:                                  # chronos waterfall: one JSONL row per poll, p50 / p95 per 5m open (engine/poll_waterfall.py)
            from . import poll_waterfall as _pw
            _pw.record(self, now, lap, df_full if model == "lit" else df)
        except Exception as e:
            self._note_error(f"poll waterfall failed: {e.__class__.__name__}: {e}")
        return self.state

    # ------------------------------------------------------------------ read-only tail of the poll (night-1215-loopspeed)
    def _es_due(self, now) -> bool:
        """_learn_es(refresh=True) would fetch new ES bars this poll (the heavy part: the ES merge, every 5 minutes)."""
        if self.state_path != STATE_PATH:
            return False
        c = getattr(self, "_es_cache", None)
        return not c or now - c[0] >= 300

    def _tail_on(self) -> bool:
        """The read-only tail is budgeted only in the real bot on the aligned schedule (cfg "tail_budget" forces it on / off;
        test harnesses keep running every step, as before)."""
        f = (self.cfg or {}).get("tail_budget")
        if f is not None:
            return bool(f)
        ps = float((self.cfg or {}).get("poll_sec", 60) or 60)
        return self.state_path == STATE_PATH and (self.cfg or {}).get("poll_align") is not False and ps >= 30

    def _tail_step(self, name, fn, *a, due=True, **k):
        """Run one read-only step of the poll if it fits before the next scheduled poll, else defer it (poll_steps
        "deferred"). A step deferred for TAIL_FORCE_S runs anyway when it still ends before the next 5m open's first poll.
        due=False = the step has nothing heavy to do this poll (ES bars cached): it runs at once, unbudgeted, untimed."""
        lap = getattr(self, "_laps", None)
        if due and self._tail_on():
            try:
                offs = (self.cfg or {}).get("poll_offsets") or (2.0, 32.0)
                start = float(getattr(lap, "now", None) or self.clock())
                t_now = float(self.clock())
                need = max(TAIL_MIN_S, self._tail_ms.get(name, 0) / 1000.0 * 1.25)
                if next_wake(start, offs) - t_now < need:
                    since = self._tail_since.setdefault(name, start)
                    open_poll = (math.floor(t_now / 300.0) + 1) * 300.0 + min(float(x) for x in offs)   # next 5m open's 1st poll
                    if start - since < TAIL_FORCE_S or t_now + need > open_poll - 1.0:
                        self._tail_deferred_now.append(name)
                        return None
            except Exception:
                pass
        t1 = float(self.clock())              # the bot's clock (time.time in the real bot): what the schedule runs on
        try:
            return fn(*a, **k)
        finally:
            if due:
                ms = max(0, int((float(self.clock()) - t1) * 1000))
                self._tail_ms[name] = max(ms, int(self._tail_ms.get(name, 0) * 0.8))   # slow to forget a slow run
                self._tail_since.pop(name, None)
                if lap is not None:
                    lap.add(name, ms)

    def _tp_alert_tick(self, df5, df1, sym, now):
        """day-tpalert: one "your call" line per open trade (any account / lane) at >= +2.5R best and turning; logs the alert and
        the trade's outcome (data/tp_alerts.jsonl). Read-only: never an order. Off: LE_TP_ALERT=0. Never raises."""
        try:
            from . import tp_alert
            tp_alert.tick(self, df5, df1, sym, now)
        except Exception as e:
            self._note_error(f"tp alert failed: {e.__class__.__name__}: {e}")

    def _chart_tick(self, df5, df1, res, now, keep=None):
        """Trade pictures (engine/trade_chart.py, read-only): this poll's LIT trades and the ATLAS / candidate strategies'
        trades (their last paper run, LiveBot.second) drawn by one background worker after LIT's routing and the state save
        (never delays an order; a busy worker skips the tick) -> logs/charts/, /api/next/charts + /api/next/chart/<id>.
        The worker is a separate process (engine/bg_worker.py, _chart_bg), else PcCharts' thread.
        Test harnesses: off unless their cfg asks ("charts": true; "charts_root" = their folder)."""
        if self.state_path != STATE_PATH and not self.cfg.get("charts"):
            return
        try:
            from . import trade_chart as _tc
            lt = [t for t in (res.get("trades") or []) if t.get("entry_t") is not None]
            pos = (res.get("state") or {}).get("position")
            if pos and pos.get("entry_t") is not None and not any(int(t["entry_t"]) == int(pos["entry_t"]) for t in lt):
                lt.append({**pos, "exit_kind": "OPEN"})
            if self._chart_bg(_tc, lt, df5, df1, now, keep):
                return                        # drawn in the background worker process (engine/bg_worker.py)
            if getattr(self, "charts", None) is None:
                self.charts = _tc.PcCharts(root=self.cfg.get("charts_root") or _tc.PC_DIR)
            self.charts.tick(lt, getattr(self, "second", None), df5, df1, now, keep=keep)
        except Exception as e:
            self._note_error(f"trade charts failed: {e.__class__.__name__}: {e}")

    # ------------------------------------------------------------------ background worker process (engine/bg_worker.py)
    # The read-only paper work (second strategies + stop-hunt candidates + ATLAS v2 shadow, trade pictures) runs in a child
    # process at a lower CPU priority: in a thread here it held this process's GIL while the next poll decided and routed
    # LIT (poll 0.57 s -> 2.5-5 s measured, tests/test_poll_speed.py). Same functions, same bars. Off (LE_BG_WORKER=0, or
    # the child cannot start / keeps dying): the old threads.
    def _bg(self):
        try:
            from . import bg_worker
            w = bg_worker.shared()
            self.health["bg"] = w.info()
            return w if w.off_reason is None else None
        except Exception:
            return None

    def _second_bg(self, df5, df1, res, now, lit_w) -> bool:
        """The paper thread's work in the worker process; False = worker off (the caller starts the thread)."""
        w = self._bg()
        if w is None:
            return False
        try:
            from . import atlas_v2 as _av2
            from . import blitz as _blz
            from . import second as _second
            cfg = _second.load_cfg()
            cfg["strategies"] = {k: v for k, v in cfg["strategies"].items() if not v.get("cloud_only")}   # e.g. LIT + Asia
            args = {"cfg": cfg, "lit": lit_w, "res": res, "now": now, "av2_path": _av2.pc_path(self.state_path),
                    "blitz_path": _blz.pc_path(self.state_path) if _blz.enabled() else None,   # BLITZ PAPER shadow (never routed)
                    "atlas_open": self._blitz_atlas_open()}
        except Exception as e:
            self._note_error(f"second strategies failed: {e.__class__.__name__}: {e}")
            self._second_busy = False
            return True

        def done(r, err):
            try:
                if err:
                    self._note_error(f"second strategies failed: {err}")
                else:
                    self.second = r["second"]
                    if r.get("av2"):              # ATLAS v2 PAPER shadow (engine/atlas_v2.py): never routed, own file
                        self.atlas_v2 = r["atlas_v2"]
                    if r.get("blz"):              # BLITZ PAPER shadow (engine/blitz.py): never routed, own file
                        self.blitz = r["blitz"]
            finally:
                self._second_busy = False
        st = w.submit("second", args, {"df5": df5, "df1": df1}, done, owner=id(self))
        if st == "off":
            return False
        if st != "queued":                    # the child is restarting / still running: the next poll tries again
            self._second_key, self._second_busy = None, False
        return True

    def _chart_bg(self, _tc, lt, df5, df1, now, keep) -> bool:
        """The pictures in the worker process; False = worker off (the caller uses PcCharts' thread). A tick is sent only
        when a trade's picture is missing or older than the trade (trade_chart.pending, on what the worker drew last)."""
        w = self._bg()
        if w is None:
            return False
        sec = getattr(self, "second", None)
        drawn = getattr(self, "_charts_drawn", None)
        if drawn is not None and not _tc.pending(lt, sec, now, drawn):
            return True
        if w.busy("charts", id(self)):
            return True
        root = self.cfg.get("charts_root") or getattr(getattr(self, "charts", None), "root", None) or _tc.PC_DIR
        args = {"root": root, "lit_trades": lt, "second": sec, "now": now,
                "keep": keep if keep and (drawn is None or _tc.lit_pending(lt, now, drawn)) else None}

        def done(r, err):
            if err:
                self._charts_status = {"t": int(now), "error": err}
            else:
                self._charts_drawn = r.get("drawn") or {}
                self._charts_status = {"t": int(now), "last": r.get("last"), "error": r.get("error")}
        return w.submit("charts", args, {"df5": df5, "df1": df1}, done, owner=id(self)) != "off"

    def _lit_all_hours(self) -> bool:
        """LIT all_hours on in the params this bot trades (research/writeups/lit-more-entries.md, the Asia slot): the CME
        trading day 18:00 -> 17:00 is the session; off (today) = 02:00-15:55 clock rules, unchanged."""
        try:
            st = (self.state or {}).get("strategy") or {}
            return st.get("model") == "lit" and bool((st.get("params") or {}).get("all_hours"))
        except Exception:
            return False

    def _blitz_atlas_open(self):
        """Account B's open trade {"entry_t", "dir"} for the BLITZ paper 50K ledger (never opposite ATLAS); None = none / off."""
        try:
            ab = getattr(self, "acct_b", None)
            op = ab.position() if ab is not None else None
            if op and op.get("entry_t") is not None and op.get("dir") is not None:
                return {"entry_t": int(op["entry_t"]), "dir": 1 if int(op["dir"]) > 0 else -1}
        except Exception:
            pass
        return None

    def _second_tick(self, df5, df1, res, now):
        """Second strategies, PAPER ONLY (engine/second.py, second_model.json): EMA / MACD on this poll's bars, after LIT's
        routing and the state save, in the background worker process (engine/bg_worker.py, _second_bg; a thread when it is
        off), never delays LIT, never routes: engine/second.py has no adapter; once per new closed 1m / 5m bar; the
        heartbeat carries the result as "second". The BLITZ scalper PAPER shadow (engine/blitz.py, own file next to the bot
        state, heartbeat "blitz") runs in the same job. A failure only logs an error."""
        if self.state_path != STATE_PATH and not self.cfg.get("second"):
            return                            # test harnesses: off unless asked
        try:
            key = (int(df5["time"].max()), int(df1["time"].max()) if df1 is not None and len(df1) else 0)
        except Exception:
            return
        if key == getattr(self, "_second_key", None) or getattr(self, "_second_busy", False):
            return
        self._second_key, self._second_busy = key, True
        from . import second as _second
        lit_w = _second.lit_windows(res)
        if self._second_bg(df5, df1, res, now, lit_w):
            return                            # in the background worker process (engine/bg_worker.py), else this thread:

        def run():
            try:
                err = None
                try:
                    cfg = _second.load_cfg()
                    cfg["strategies"] = {k: v for k, v in cfg["strategies"].items() if not v.get("cloud_only")}   # e.g. LIT + Asia
                    if any(s.get("on", True) for s in cfg["strategies"].values()):
                        self.second = _second.run(df5, one_min=df1, now=now, cfg=cfg, lit=lit_w)
                    else:
                        self.second = None
                except Exception as e:
                    err = e
                try:                                      # BLITZ PAPER shadow (engine/blitz.py): 1m bars + LIT / ATLAS state, own file
                    from . import blitz as _blz
                    if _blz.enabled():
                        self.blitz = _blz.pc_step(_blz.pc_path(self.state_path), df1, now, res=res,
                                                  second=self.second if err is None else None, atlas_open=self._blitz_atlas_open())
                except Exception as e:
                    self._note_error(f"BLITZ paper shadow failed: {e.__class__.__name__}: {e}")
                if err is not None:
                    raise err
                if self.second is not None:           # ATLAS v2 PAPER shadow (engine/atlas_v2.py): never routed, own file
                    from . import atlas_v2 as _av2
                    self.atlas_v2 = _av2.pc_step(_av2.pc_path(self.state_path), self.second, res, df5, df1, now)
            except Exception as e:
                self._note_error(f"second strategies failed: {e.__class__.__name__}: {e}")
            finally:
                self._second_busy = False
        threading.Thread(target=run, name="second-paper", daemon=True).start()

    # ------------------------------------------------------------------ routed second strategies (OFF by default)
    # second_model.json "route": true (owner switch: python -m engine.second --route <key> on). engine/second.py computes the
    # signals (no adapter there); this pass turns them into the same entry / stop-move / exit actions LIT routes, through the
    # same guards (engine/guards.entry_block), sizing module (engine/sizing.second_qty) and adapter (_route), on the SAME
    # account. Rules (docs/DAILY_CHECKLIST.md "Second strategies on the account"):
    #   - one position at a time; LIT first: no second entry while LIT is in a trade, entering, has a limit armed or waits for
    #     its 1m CISD; a LIT entry while a second trade is open closes it at market first (_second_preempt; the research rule
    #     of second-md.md and second-mix.md "pre": the EMA / S-R research let both run, see second-route.md for the gap);
    #   - max 2 entries a day, at most 1 of them a second strategy (one slot is always kept for LIT's day trade);
    #   - entry at market right at the 5m open after the signal close (the research fill), decided from the strategy's own
    #     code on the closed bars + that open (probe), checked once the fill bar has closed (not the model's trade -> flat);
    #   - its stop moves (EMA breakeven + 1.25 at 1R), its 15-minute cut (MACD / S-R) and the 15:55 flat are routed;
    #   - runs after LIT's routing and state save; any exception is logged and never touches LIT.
    SECOND_MAX_AGE_S = 45

    def _second_cfg(self):
        """(second_model.json, routed keys). A start cfg "second_route": [keys] (test harnesses) replaces the file's flags."""
        from . import second as _second
        cfg = _second.load_cfg()
        over = self.cfg.get("second_route")
        if isinstance(over, (list, tuple)):
            for k, sc in cfg["strategies"].items():
                if isinstance(sc, dict):
                    sc["route"] = k in over and bool(sc.get("on", True)) and not sc.get("cloud_only")
        on_b = set(self.acct_b.spec.get("keys") or []) if self.acct_b is not None else set()
        return cfg, [k for k in _second.routed(cfg) if k not in on_b]     # a strategy on account B is never routed here too

    def _snote(self, key, kind, text):
        """Log a second-route line once per key + text (a skipped signal is logged once, not every poll)."""
        if self._second_notes.get(key) == text:
            return
        self._second_notes[key] = text
        self._log(kind, text)

    def _lit_busy(self):
        """Why a second-strategy entry must wait for LIT right now (None = LIT is idle)."""
        st = self.state or {}
        if st.get("position"):
            return "LIT is in a trade"
        if st.get("enter_now"):
            return "LIT is entering"
        su = st.get("setups") or {}
        if su:
            s = next(iter(su.values()))
            return "LIT is waiting for its 1m CISD" if s.get("tapped_t") else "LIT has a limit armed"
        if self._open_routed is not None and not self._open_src:
            return "LIT's routed position is still open"
        return None

    def _second_rows_today(self, day):
        """Second-strategy entries routed on trading day `day` (an entry flattened as NO TRADE does not count)."""
        void = {int(r["entry_t"]) for r in self.ledger if r.get("side") == "exit" and r.get("reason") == "NO TRADE" and r.get("entry_t")}
        return [r for r in self.ledger if r.get("side") in ("buy", "sell") and r.get("src") and r.get("entry_t")
                and trading_day(int(r["entry_t"])) == day and int(r["entry_t"]) not in void]

    def _second_mark(self, sym, now, bar_t=None):
        """(price, estimated): the forming 1m bar's open when the feed shows it (at bar_t, default this minute), else the
        model's last close (estimated)."""
        t = int(bar_t if bar_t is not None else now - now % 60)
        fo = self._forming.get((sym, 60))
        if fo and int(fo[0]) == t and fo[1]:
            return float(fo[1]), False
        px = (self.state or {}).get("price")
        return (float(px) if px else None), True

    def _second_pos(self):
        """The open routed second-strategy position as a position dict (kill switch / flatten / dashboards), else None."""
        if not self._open_src or self._open_routed is None:
            return None
        pv = self._second_prov.get(int(self._open_routed)) or {}
        return {"entry_t": int(self._open_routed), "dir": int(pv.get("dir") or 1), "qty": int(self._open_qty or pv.get("qty") or 0),
                "entry": pv.get("entry"), "stop": pv.get("stop_now") or pv.get("stop"), "stop0": pv.get("stop"),
                "target": pv.get("target"), "setup": pv.get("short") or self._open_src, "src": self._open_src}

    def second_route_info(self):
        """Heartbeat / live.json / dashboards: which second strategies the bot routes to its account, the open one, the
        last routed rows. None when nothing is routed (paper only)."""
        keys = list(self._second_routed or [])
        ab = None
        if self.acct_b is not None:
            try:
                ab = self.acct_b.info()
            except Exception as e:
                ab = {"label": "Account B", "error": f"{e.__class__.__name__}: {e}"}
        if not keys and not self._open_src:
            return {"keys": [], "account": None, "open": None, "routed": [], "account_b": ab,
                    "note": "account B trades its own strategies; nothing routed on LIT's account"} if ab else None
        try:
            acct = self._push_account()
        except Exception:
            acct = str(self.cfg.get("adapter") or "paper")
        op = self._second_pos()
        rows = [{k: r.get(k) for k in ("t", "side", "qty", "reason", "pnl", "entry_t", "src", "strategy", "stop", "target")}
                for r in self.ledger if r.get("src")][-8:]
        ci = self.combo_info() if (self.combo is not None or self._combo_live()) else None
        if ci:                                 # ATLAS + Zlarior on ONE account (engine/combo50k.py, only while on)
            return {"keys": keys, "account": acct, "open": op, "routed": rows, "note": ci["note"], "combo": ci,
                    **({"account_b": ab} if ab else {})}
        return {"keys": keys, "account": acct, "open": op, "routed": rows,
                "note": "LIT first, one position at a time, max 2 trades a day (1 second-strategy trade)",
                **({"account_b": ab} if ab else {})}

    def _second_qty(self, sc, t):
        """Micros for a routed second-strategy entry: engine/sizing.second_qty with LIT's eval state (shared daily loss,
        room, pass / fail lock, session count). Fails closed (0)."""
        from . import sizing as _sz
        lsz = getattr(self, "_lit_sizing", None) or {}
        mode = lsz.get("mode") or "normal"
        try:
            st = room = None
            if mode in _sz.EVAL_MODES:
                st = self.eval_state()
                room = self.eval_room()
            maxq = min(40, int((self.cfg.get("params") or {}).get("max_micros") or 40))
            r = _sz.second_qty(float(t["risk_pts"]), float(sc.get("usd", 500)), lsz, state=st, room=room, max_micros=maxq)
            return int(r["qty"]), r["reasons"]
        except Exception as e:
            self._note_error(f"second-strategy sizing failed: {e.__class__.__name__}: {e}")
            return 0, [f"sizing failed ({e.__class__.__name__}): not traded"]

    def _second_route_tick(self, df5, df1, res, sym, now):
        """After LIT's routing: manage the open routed second-strategy position, then (flat account, LIT idle, right at a
        5m open) route a new second-strategy entry. Never raises; nothing happens while no strategy has "route" on and none
        is open. ATLAS + Zlarior on ONE account (engine/combo50k.py, ON or an ATLAS trade of it still open): _combo_tick."""
        if self.combo is not None or self._combo_live():
            return self._combo_tick(df5, df1, res, sym, now)
        try:
            cfg, keys = self._second_cfg()
        except Exception as e:
            self._note_error(f"second_model.json not read: {e.__class__.__name__}: {e}")
            cfg, keys = None, []
        self._second_routed = keys
        live_prov = [p.get("key") for p in self._second_prov.values() if not p.get("final")]
        if cfg is None or (not keys and not self._open_src and not live_prov):
            self._second_view = None
            return
        try:
            from . import second as _second
            mk = list(keys) + [k for k in dict.fromkeys([self._open_src] + live_prov) if k and k not in keys]
            sub = {**cfg, "strategies": {k: cfg["strategies"][k] for k in mk if k in cfg["strategies"]}}
            lit_w = _second.lit_windows(res)
            last5 = int(df5["time"].max())
            vk = (last5, int(df1["time"].max()) if df1 is not None and len(df1) else 0, tuple(mk))
            if vk != self._second_view_key or self._second_view is None:
                self._second_view = _second.run(df5, one_min=df1, now=now, cfg=sub, lit=lit_w)
                self._second_view_key = vk
            self._second_manage(self._second_view, sym, now, last5)
            if keys:
                self._second_entry(df5, df1, sub, keys, lit_w, sym, now)
        except Exception as e:
            self._note_error(f"second-strategy route failed: {e.__class__.__name__}: {e}")
        finally:
            self._save_state()

    def _second_entry(self, df5, df1, sub, keys, lit_w, sym, now):
        from . import second as _second
        tb = int(df5["time"].max()) + 300                 # the 5m bar opening now: the research fills at its open
        age = int(now) - tb
        if age < 0 or age > float(self.cfg.get("second_max_age_s") or self.SECOND_MAX_AGE_S):
            return
        if self._open_src or self.kill or ("s_probe", tb) in self.seen:     # a second trade open: nothing to probe
            return
        self.seen.add(("s_probe", tb))
        px, est = self._second_mark(sym, now, bar_t=tb)
        if px is None:
            return
        cols = ["time", "open", "high", "low", "close", "volume"]
        bar = pd.DataFrame([{"time": tb, "open": px, "high": px, "low": px, "close": px, "volume": 1.0}])   # the opening print (a flat 0-volume bar is dropped as junk)
        df5x = pd.concat([df5[cols], bar], ignore_index=True)
        df1x = df1
        if df1 is not None and len(df1) and int(df1["time"].max()) < tb:
            df1x = pd.concat([df1[cols], bar], ignore_index=True)
        pr = _second.run(df5x, one_min=df1x, now=now, cfg={**sub, "strategies": {k: sub["strategies"][k] for k in keys}}, lit=lit_w)
        sig = None
        for k in keys:
            s = (pr.get("strategies") or {}).get(k) or {}
            if s.get("error"):
                self._snote(("err", k), "warn", f"Second strategy {k}: {s['error']} (no entry from it this bar)")
                continue
            t = next((t for t in s.get("trades") or [] if int(t["entry_t"]) == tb and t.get("exit_kind") == "OPEN"
                      and t.get("target") is not None), None)
            if t:
                sig = (k, t)
                break
        if not sig:
            return
        k, t = sig
        sc = sub["strategies"][k]
        nm = sc.get("short") or k
        d = 1 if int(t["dir"]) == 1 else -1
        side = "LONG" if d == 1 else "SHORT"
        head = f"Second strategy {nm} {side} at the {_et(tb):%H:%M} ET open"
        why = self._lit_busy()            # incl. LIT's routed position (the account is not flat)
        if not why and self._second_rows_today(trading_day(tb)):
            why = "1 second-strategy trade a day already (the other slot is LIT's)"
        if not why and self.health.get("entries_blocked"):
            why = "feed stale"
        if not why and self._no_entries_day is not None and self._no_entries_day == trading_day(now):
            why = "the owner flattened remotely today"
        if not why and self._state_block_day is not None and self._state_block_day == trading_day(now):
            why = "the state file was damaged today (no new entries until the next trading day)"
        q, reasons = (0, []) if why else self._second_qty(sc, t)
        if not why and q < 1:
            why = "size 0 (" + "; ".join(reasons) + ")"
        ent = {"entry_t": tb, "dir": d, "entry": float(t["entry"]), "stop": float(t["stop"]), "target": float(t["target"]),
               "qty": q, "src": k, "setup": sc.get("label") or k, "risk_pts": float(t["risk_pts"])}
        if not why:
            gb = self._guard_entry(ent, q, sym, now)
            if gb:
                why = f"GUARD {gb}"
        for ac in blitz_lanes_of(self):
            if why:
                break
            # account C / BLITZ on a Rapid EOD (OFF by default) holding the other side is closed at market first, as for LIT /
            # ATLAS; its close not confirmed flat = this entry is not routed (MFFU: no long + short across your own accounts)
            try:
                if ac.yield_to(d, f"second strategy {nm}", sym, now, px=ent["entry"], entry_t=tb) is False:
                    why = f"no hedging: {ac.label}'s opposite close is not confirmed yet"
            except Exception as e:
                if getattr(ac, "open_t", None) is not None:
                    why = f"no hedging: {ac.label} check failed ({e.__class__.__name__}), fails closed"
        if why:
            self._log("risk", f"{head} NOT routed: {why}")
            return
        self._open_routed, self._open_src, self._open_qty, self._open_adds = tb, k, q, []
        stop_r, tgt_r = tick_px(ent["stop"], d), tick_px(ent["target"], d, target=True)
        self._second_prov[tb] = {"key": k, "short": nm, "qty": q, "model_qty": int(t.get("qty") or 0), "dir": d, "est": est,
                                 "entry": float(t["entry"]), "stop": stop_r, "target": tgt_r, "t": int(self.clock()),
                                 "risk_pts": float(t["risk_pts"]), "day": trading_day(tb)}
        self.seen.add(("s_entry", k, tb))
        self._log("system", f"{head}: ROUTED MARKET {q} MNQ ({int(self.clock()) - tb} s after the open), stop {stop_r:,.2f}, "
                            f"target {tgt_r:,.2f}; size {'; '.join(reasons)}" + ("; priced from the last close (no open in the feed yet)" if est else ""))
        rr = self._route({**self._entry_action(ent, q, sym), "src": k, "strategy": nm})
        self._guard_routed(tb)
        self._push_fill({**ent, "stop0": ent["stop"]}, q, sym, rr, strategy=nm)

    def _second_manage(self, view, sym, now, last5):
        """The open routed second-strategy position (and the ones closed early, for their booked $): confirm the entry once
        its fill bar closed, route its stop moves / 15-minute cut / 15:55 flat / model exit, exactly once each."""
        for et_, pv in sorted(self._second_prov.items()):
            if pv.get("final") or self._hand_waiting(et_, now):
                continue                                    # (a hand close waiting for NinjaTrader's $: no exit sent / booked)
            k = pv.get("key")
            is_open = self._open_routed is not None and int(self._open_routed) == int(et_) and self._open_src == k
            if is_open and self._second_past_flat(pv, now):
                self._second_flatten(et_, "TIME", sym, now)
                continue
            s = ((view or {}).get("strategies") or {}).get(k)
            if s is None or s.get("error"):
                if is_open:
                    self._snote(("err", k), "warn", f"Second strategy {k}: {(s or {}).get('error') or 'not computed'} - the open "
                                                     "position keeps its broker stop / target (15:55 flat still routed)")
                continue
            tr = next((t for t in s.get("trades") or [] if int(t["entry_t"]) == int(et_)), None)
            if tr is None:
                if is_open and int(last5) >= int(et_):
                    # the fill bar closed and the strategy has no trade there (the real open failed a check the estimate passed)
                    self._log("risk", f"Second strategy {pv.get('short')} entry {_et(et_):%H:%M} ET is not the strategy's trade once "
                                      "its fill bar closed: flattening the routed position")
                    self._second_flatten(et_, "NO TRADE", sym, now)
                    pv["final"] = True
                elif not is_open and trading_day(now) != pv.get("day"):
                    pv["final"] = True
                continue
            if not pv.get("checked"):
                pv["checked"] = True
                pv["fill"] = float(tr["entry"])
                tg = tick_px(tr.get("target"), pv["dir"], target=True) if tr.get("target") is not None else None
                if tg is not None and pv.get("target") is not None and abs(float(tg) - float(pv["target"])) > 1e-9:
                    self._log("warn", f"Second strategy {pv.get('short')} {_et(et_):%H:%M} ET: broker target {pv['target']:.2f} "
                                      f"(from the open), the strategy's target is {tg:.2f}; its exit is still routed")
            if tr["exit_kind"] == "OPEN":
                if is_open:
                    pv["stop_now"] = tr.get("stop_now")
                    if tr.get("cut_now"):
                        self._second_flatten(et_, str(tr["cut_now"]), sym, now)
                    elif getattr(self.adapter, "route_stop_moves", False) and tr.get("stop_now") is not None:
                        self._route_stop_move({"entry_t": int(et_), "dir": pv["dir"], "stop": float(tr["stop_now"]),
                                               "entry": float(tr["entry"]), "qty": self._open_qty}, sym)
                continue
            kind = str(tr["exit_kind"]).upper()
            reason = "TIME" if kind in ("FLAT", "EOD") else kind
            qm = int(tr.get("qty") or 0)
            if is_open:
                q = int(self._open_qty or pv.get("qty") or 0)
                pnl = round(float(tr.get("usd") or 0) * q / qm, 2) if qm else 0.0
                self.seen.add(("s_exit", k, int(et_)))
                if self.cfg["adapter"] == "paper" or reason == "TIME" or getattr(self.adapter, "route_all_exits", False):
                    self._route({"sym": sym, "side": "exit", "qty": q, "reason": reason, "pnl": pnl, "entry_t": int(et_),
                                 "exit_t": tr.get("exit_t"), "src": k, "strategy": pv.get("short"), **self._combo_tags(pv)})
                self._open_routed, self._open_src = None, None
                self._push_second_outcome(pv, reason, pnl, tr.get("exit_t"), q)
            else:
                # closed early by this bot (15-minute cut, 15:55): book the strategy's own exit $ once it is known
                fl = pv.get("flat") or {}
                same = (fl.get("reason") in ("CUT", "T15") and kind in ("CUT", "T15")) or (fl.get("reason") == "TIME" and reason == "TIME")
                if same and qm:
                    for r in reversed(self.ledger):
                        if r.get("side") == "exit" and r.get("entry_t") == int(et_) and r.get("pnl_est"):
                            r["pnl"] = round(float(tr.get("usd") or 0) * int(r.get("qty") or pv.get("qty") or 0) / qm, 2)
                            r["pnl_est"] = False
                            r["pnl_model"] = True
                            break
            pv["final"] = True

    HAND_CLOSED = "closed outside the bot"          # engine/ninjatrader.py _check_leg: two flat polls, leftovers cancelled

    def _hand_waiting(self, et_, now) -> bool:
        """A hand close of et_ is waiting for NinjaTrader's accounts.csv (engine/hand_truth.waiting): no model exit or safety
        flatten is sent for it meanwhile (the account is flat already). Never raises."""
        try:
            from . import hand_truth as _ht
            return _ht.waiting(self, et_, now)
        except Exception:
            return False

    def _hand_close_sync(self, sym, now):
        """The owner closed the routed position by hand (NinjaTrader / the Tradovate app): the adapter retired its leg
        "closed outside the bot" and cancelled the leftover stop / target, but the bot still held _open_routed, so the
        dashboards showed it open at $0 and, on the combo 50K, Zlarior's entries were skipped until ATLAS's model exit
        (2026-11-30: the 50K closed by hand ~08:25 ET, still "SHORT 3 · $0" at 08:44). Now: book the close at the market
        when it was seen (estimated; MFFU's own number is the truth), free the account, send no order (the account is
        already flat) and never send the model's later exit for it (_flattened). Never raises."""
        try:
            et_ = self._open_routed
            if et_ is None or int(et_) in self._flattened:
                return
            from . import hand_truth as _ht
            if getattr(self, "_hand_truth", None) is None:
                self._hand_truth = _ht.Truth("live")
            acct = self._broker_name()
            brk = _ht.broker_for(self) if acct else None
            self._hand_truth.watch(brk, acct, et_, now)    # NinjaTrader's realized $ while it is open (day-handclose-truth)
            ad = self.adapter
            # the owner's hand close, or (day-atlasmiss 12-02) the broker's stop / target fill the model has not booked
            h, why = _ht.closed_leg(ad, int(et_), now)
            if h is None:
                return
            pv = self._second_prov.get(int(et_)) if self._open_src else None
            pos = (self.state or {}).get("position") or {}
            d = int(h.get("dir") or (pv or {}).get("dir") or pos.get("dir") or 1)
            q = int(h.get("filled") or self._open_qty or (pv or {}).get("qty") or 0) + self._adds_qty(int(et_))
            entry = h.get("fill_px") or (pv or {}).get("fill") or (pv or {}).get("entry") or pos.get("entry")
            exit_t = int(h.get("closed_at") or now)
            px, _ = self._second_mark(sym, now)
            res = self._hand_truth.resolve(brk, acct, et_, h, q, d, entry, px, ad, now)
            if res.get("wait"):
                return                                      # NinjaTrader's accounts.csv not written since the close yet
            pnl, src = res["pnl"], res["src"]
            row = {"t": int(self.clock()), "sym": sym, "side": "exit", "qty": q, "reason": why, "entry_t": int(et_),
                   "exit_t": exit_t, "pnl": pnl, "pnl_est": src == "mark", "pnl_src": src,
                   "result": {"ok": True, "note": _ht.note_for(why, src)}}
            if pv:
                row.update({"src": pv.get("key"), "strategy": pv.get("short"), **self._combo_tags(pv)})
                pv["flat"] = {"reason": why, "t": exit_t, "px": res.get("px") if src == "fill" else px}
                pv["final"] = True
                self.seen.add(("s_exit", pv.get("key"), int(et_)))
            self.ledger.append(row)
            self._flattened.add(int(et_))
            self._open_routed, self._open_src = None, None
            side = "LONG" if d == 1 else "SHORT"
            msg = _ht.says(why, side, q, f"{_et(int(et_)):%H:%M}", _ht.describe(src, pnl, res.get("px")))
            self._log("risk", msg[:1].upper() + msg[1:] + (f" [{res['why']}]" if res.get("why") else "")
                              + ", the account is free for the next setup")
            try:
                from . import push
                p = push.outcome_payload(self._push_account(), side, why, pnl, int(et_), exit_t, src="pc", qty=q,
                                         strategy=(pv or {}).get("short"), pnl_src=src)
                self._push_send(p)
            except Exception as e:
                self._log("warn", f"phone notification failed: {e.__class__.__name__}")
            self._save_state()
        except Exception as e:
            self._note_error(f"hand-close sync failed: {e.__class__.__name__}: {e}")

    def _second_past_flat(self, pv, now):
        """15:55 ET of the trade's day reached (the research flat), or 5 min before a CME early close (cme_calendar)."""
        try:
            from .cme_calendar import flat_ts
            return int(now) >= flat_ts(pv["day"], 955)
        except Exception:
            return False

    def _second_flatten(self, et_, reason, sym, now, px=None, scope=None):
        """Close the routed second-strategy position at market now (15-minute cut, 15:55, LIT priority, NO TRADE); its $ is
        booked from the market now (the forming bar's open) and corrected to the strategy's own exit when that is known."""
        pv = self._second_prov.get(int(et_)) or {}
        q = int(self._open_qty or pv.get("qty") or 0)
        if px is None:
            px, _ = self._second_mark(sym, now)
        d = int(pv.get("dir") or 1)
        e = pv.get("fill") or pv.get("entry")
        pnl = round(q * (d * (float(px) - d * TICK - float(e)) * 2.0 - 1.90), 2) if px is not None and e is not None else 0.0
        if reason == "NO TRADE":
            pnl = 0.0 if px is None else pnl
        self._flattened.add(int(et_))
        self.seen.add(("s_exit", pv.get("key"), int(et_)))
        self._log("risk" if reason in ("LIT PRIORITY", "NO TRADE") else "system",
                  f"Second strategy {pv.get('short')} {_et(int(et_)):%H:%M} ET: {reason} - flatten {q} MNQ at market"
                  + (f" (~{px:,.2f})" if px is not None else ""))
        res = self._route({"sym": sym, "side": "exit", "qty": q, "reason": reason, "entry_t": int(et_), "exit_t": int(now), "pnl": pnl,
                           "pnl_est": True, "src": pv.get("key"), "strategy": pv.get("short"), **self._combo_tags(pv),
                           **({"scope": scope} if scope else {})})       # "global": only the owner's kill switch
        pv["flat"] = {"reason": reason, "t": int(now), "px": px}
        if self._open_routed is not None and int(self._open_routed) == int(et_):
            self._open_routed, self._open_src = None, None
        self._push_second_outcome(pv, reason, pnl, int(now), q)
        return res

    def _second_preempt(self, sym, ent, now):
        """LIT is entering while a routed second-strategy trade is open: close that trade at market first."""
        et_ = self._open_routed
        pv = self._second_prov.get(int(et_)) or {}
        self._log("risk", f"LIT first: LIT enters at {_et(ent['entry_t']):%H:%M} ET while the {pv.get('short') or self._open_src} trade "
                          "is open - it is closed at market before LIT's order (one position at a time)")
        self._second_flatten(et_, "LIT PRIORITY", sym, now, px=float(ent.get("entry")) if ent.get("entry") else None)
        pv["final"] = True

    def _push_second_outcome(self, pv, reason, usd, exit_t, qty):
        try:
            from . import push
            if getattr(self.adapter, "reports_fills", False) and reason not in ("LIT PRIORITY", "NO TRADE", "TIME", "CUT", "T15"):
                return                                     # the adapter pushes its own bracket fill
            et_ = next((k for k, v in self._second_prov.items() if v is pv), 0)
            p = push.outcome_payload(self._push_account(), "LONG" if pv.get("dir") == 1 else "SHORT", reason, usd, int(et_),
                                     exit_t, src="pc", qty=qty, strategy=pv.get("short"))
            p["body"] = f"{p['body']} ({pv.get('short')})"
            if pv.get("combo"):                        # ATLAS + Zlarior on ONE account (engine/combo50k.py)
                from .combo50k import LABEL
                p["title"], p["who"] = f"{LABEL}: {'LONG' if pv.get('dir') == 1 else 'SHORT'} closed", LABEL
            self._push_send(p)
        except Exception as e:
            self._log("warn", f"phone notification failed: {e.__class__.__name__}")

    # ------------------------------------------------------------------ ATLAS + Zlarior on ONE account (engine/combo50k.py)
    # OFF by default: self.combo is None and no combo trade is open = none of these run (today's bot, byte for byte).
    def _combo_sync(self):
        """The owner's switch (data/combo_50k.json) / the harness start cfg "combo_50k" -> self.combo. A change is picked
        up only while no ATLAS combo trade is open on the account (that one is managed to its exit). Never raises."""
        try:
            from . import combo50k
            spec = combo50k.build(self)
        except Exception as e:
            self._note_error(f"combo switch not read: {e.__class__.__name__}: {e}")
            spec = None
        why = (spec or {}).get("off_why")
        on = spec if spec and spec.get("on") else None
        if why and why != self._combo_why:
            self._log("warn", f"ATLAS + Zlarior on one account: {why}")
        self._combo_why = why
        if (on is None) == (self.combo is None) and (on is None or on == self.combo):
            return
        if self._combo_live() and self.combo is not None:
            return                                        # an ATLAS combo trade is open: the change waits until it is flat
        self.combo = on
        if on is not None:
            f = on.get("atlas_size_factor") or {}
            self._log("system", f"ATLAS + Zlarior on ONE account ON ({on.get('src')}): ATLAS also trades {on.get('account') or 'this account'}, "
                                f"one position at a time (conflict {on['conflict']}), ATLAS size x{float(f.get('eval', 1.0)):g} in the eval / "
                                f"x{float(f.get('funded', 1.0)):g} funded")
        else:
            self._log("system", "ATLAS + Zlarior on ONE account OFF: Zlarior alone on this account again")

    def _combo_live(self) -> bool:
        return any(isinstance(p, dict) and p.get("combo") and not p.get("final") for p in self._second_prov.values())

    @staticmethod
    def _combo_tags(pv) -> dict:
        """Ledger tags of an ATLAS combo row (engine/combo50k): {} for anything else (the old rows, byte for byte)."""
        if not (isinstance(pv, dict) and pv.get("combo")):
            return {}
        from .combo50k import LABEL
        return {"combo": "atlas50k", "who": LABEL}

    def _combo_board(self, who, d, q, what, rr):
        """The Board line of a trade on the combo's 50K (the real bot only; a harness never writes the repo's board)."""
        if self.state_path != STATE_PATH or (rr or {}).get("ok") is False:
            return
        from . import combo50k
        combo50k.board_note(who, "LONG" if d == 1 else "SHORT", q, what)

    def _combo_lit_skip(self, ent, sym=None, now=None):
        """Zlarior's entry while ATLAS (the combo) holds this 50K: why it is skipped, or None = route it (lit_priority, an
        opposite entry under close_on_opposite: _second_preempt closes ATLAS at market first). Not a combo position: None.
        With sym / now: ATLAS's trade is first brought up to this poll's bars (its exit bar may have just closed: the study
        frees the account at ATLAS's exit, _combo_refresh), so a Zlarior entry right after ATLAS's exit is not lost."""
        pv = self._second_prov.get(int(self._open_routed)) if self._open_routed is not None else None
        if not (isinstance(pv, dict) and pv.get("combo")):
            return None
        if sym is not None and now is not None and self._combo_refresh(sym, now):
            pv = self._second_prov.get(int(self._open_routed)) if self._open_routed is not None else None
            if not (self._open_src and isinstance(pv, dict) and pv.get("combo")):
                return None                               # ATLAS's trade is over on this poll's bars: the 50K is free
        from .combo50k import LABEL
        rule = (self.combo or {}).get("conflict") or "first_in"
        side = "LONG" if int(pv.get("dir") or 1) == 1 else "SHORT"
        held = f"{LABEL} holds a {side} {pv.get('short') or pv.get('key')} trade from {_et(int(self._open_routed)):%H:%M} ET"
        if rule == "lit_priority":
            return None
        if rule == "close_on_opposite" and int(pv.get("dir") or 0) == -(1 if ent["dir"] == 1 else -1):
            return None
        return f"one position on the 50K: {held} (conflict rule {rule}: the first bot in keeps the account)"

    def _combo_refresh(self, sym, now) -> bool:
        """ATLAS's open combo trade managed on THIS poll's bars right now (the view + _second_manage, as _combo_tick does
        after Zlarior's routing; the same view key, so it is not computed twice). True when it ran. Never raises."""
        fr = getattr(self, "_combo_frames", None)
        if not fr or fr[2] != int(now):
            return False
        try:
            from . import second as _second
            df5, df1 = fr[0], fr[1]
            live_prov = [p.get("key") for p in self._second_prov.values() if isinstance(p, dict) and not p.get("final")]
            if not live_prov:
                return False
            scfg = _second.load_cfg()
            S = scfg.get("strategies") or {}
            sub_v = {**scfg, "strategies": {k: {**S[k], "route": True} for k in dict.fromkeys(live_prov) if k in S}}
            last5 = int(df5["time"].max())
            vk = (last5, int(df1["time"].max()) if df1 is not None and len(df1) else 0, tuple(live_prov), "combo")
            if vk != self._second_view_key or self._second_view is None:
                self._second_view = _second.run(df5, one_min=df1, now=now, cfg=sub_v, lit=[])
                self._second_view_key = vk
            self._second_manage(self._second_view, sym, now, last5)
            return True
        except Exception as e:
            self._note_error(f"combo refresh failed: {e.__class__.__name__}: {e}")
            return False

    def _combo_entries_today(self, day):
        return [r for r in self.ledger if r.get("side") in ("buy", "sell") and r.get("combo") and r.get("entry_t")
                and trading_day(int(r["entry_t"])) == day]

    def _combo_block(self, d, tb, now):
        """Why ATLAS's entry in direction d at the 5m open tb does not go to this 50K now (None = route): one position on the
        account (a position, an entry going out, an order still working at the broker), the conflict rule, Zlarior armed the
        other way (guard), ONE direction across every account, ATLAS's day count and stop line, feed / owner blocks."""
        side = lambda x: "LONG" if x == 1 else "SHORT"
        c = self.combo or {}
        g = c.get("guards") or {}
        st = self.state or {}
        if self._open_routed is not None:
            who = "ATLAS (its earlier trade)" if self._open_src else "Zlarior"
            return f"one position on the 50K: {who} holds it (first in keeps the account)"
        legs = [lg for lg in (getattr(self.adapter, "legs", None) or []) if isinstance(lg, dict)
                and lg.get("status") in ("entry_sent", "pending", "cancel_pending", "protected", "unprotected")]
        if legs:
            return "one position on the 50K: an order of this account is still working at NinjaTrader"
        en = st.get("enter_now")
        if en:
            return f"one position on the 50K: Zlarior is entering {side(int(en.get('dir') or 1))}"
        ds = g.get("eval_day_stop_usd")
        if ds is not None and self._combo_stage() == "eval" and self.day_pnl_routed() <= -float(ds):
            return f"eval day stop: today's closed ${self.day_pnl_routed():,.0f} <= -${float(ds):,.0f} (no new entry of either bot)"
        if g.get("atlas_lit_armed_block", False):
            su = st.get("setups") or {}
            opp = "short" if d == 1 else "long"
            if su.get(opp):
                return f"no hedging: Zlarior has a {side(-d)} setup armed" + (" (waiting for its 1m CISD)" if su[opp].get("tapped_t") else "")
        h = self._combo_opposite(d)
        if h:
            return f"no hedging: {h}"
        day = trading_day(tb)
        mx = int(g.get("atlas_max_per_day", 2))
        n = len(self._combo_entries_today(day))
        if n >= mx:
            return f"{n} ATLAS entries on the 50K today already (max {mx} a day)"
        if self.health.get("entries_blocked"):
            return "feed stale"
        if self._no_entries_day is not None and self._no_entries_day == trading_day(now):
            return "the owner flattened remotely today"
        if self._state_block_day is not None and self._state_block_day == trading_day(now):
            return "the state file was damaged today (no new entries until the next trading day)"
        return None

    def _combo_opposite(self, d):
        """ONE direction across every MFFU account: who holds (or is still closing) the side opposite to d on ANOTHER account
        (ATLAS's 25K = account B, the extra accounts, ATLAS on the Rapid EOD, the fleet's followers), else None. BLITZ (account
        C) is closed first instead (LIT > ATLAS > BLITZ). An unreadable account fails closed."""
        side = lambda x: "LONG" if x == 1 else "SHORT"
        ab = self.acct_b
        if ab is not None:
            try:
                if ab.open_t is not None and int((ab.prov.get(int(ab.open_t)) or {}).get("dir") or 0) == -d:
                    return f"ATLAS's 25K (account B) holds a {side(-d)} position"
                for _, pv in ab.closing_open():
                    if int(pv.get("dir") or 0) == -d:
                        return f"ATLAS's 25K (account B) is closing a {side(-d)} position (not confirmed yet)"
            except Exception:
                return "account B state unreadable (fails closed)"
        if self.accts is not None:
            try:
                h = self.accts.opposite_open(d)
                if h:
                    return h
            except Exception:
                return "the extra accounts' state is unreadable (fails closed)"
        for ar in self._rapid_atlases():
            if getattr(ar, "open_t", None) is None:
                continue
            try:
                if int((ar.prov.get(int(ar.open_t)) or {}).get("dir") or 0) == -d:
                    return f"ATLAS on the Rapid EOD holds a {side(-d)} position"
            except Exception:
                return "the Rapid EOD's state is unreadable (fails closed)"
        fl = getattr(self, "fleet", None)
        if fl is not None:
            try:
                h = fl.opposite_open(d)
                if h:
                    return h
            except Exception:
                return "fleet state unreadable (fails closed)"
        return None

    def _combo_qty(self, t, k, day):
        """ATLAS's micros on the 50K from its ONE shared room (engine/combo50k.atlas_qty: account_b's builder50k sizing on
        Zlarior's eval state, x atlas_size_factor, <= 40). Funded (lit_sizing mode funded): funded_qty on the funded state.
        Returns (qty, reasons, room). Fails closed."""
        from . import combo50k
        lsz = getattr(self, "_lit_sizing", None) or {}
        risk = abs(float(t["entry"]) - float(t["stop"]))
        tgt = abs(float(t["target"]) - float(t["entry"]))
        try:
            stage = self._combo_stage()
            if stage == "funded":
                from .multi_account import primary_state
                st = primary_state(self, "funded")
            else:
                st = self.eval_state()
            if st is not None:
                st = {**st, "n_today": len(self._combo_entries_today(day))}
            g = (self.combo or {}).get("guards") or {}
            room = (st or {}).get("room")
            if stage == "eval" and g.get("atlas_in_eval") is False:
                return 0, ["guard atlas_in_eval false: ATLAS trades the 50K only once it is funded"], room
            line = float(g.get("atlas_min_room_funded", 100.0) if stage == "funded" else g.get("atlas_min_room", 200.0))
            if room is not None and float(room) < line:
                return 0, [f"room ${float(room):,.0f} under ATLAS's ${line:,.0f} {'funded' if stage == 'funded' else 'eval'} stop line"], room
            mr = g.get("atlas_eval_min_room_usd")
            if stage == "eval" and mr is not None and room is not None and float(room) < float(mr):
                return 0, [f"guard atlas_eval_min_room_usd: room ${float(room):,.0f} < ${float(mr):,.0f}"], room
            r = combo50k.atlas_qty(self.combo, {"risk_pts": risk, "tgt_pts": tgt, "entry_t": t.get("entry_t")}, st,
                                   self.eval_start(), base=lsz or None,
                                   stage=stage, key=k)
            return int(r["qty"]), list(r.get("reasons") or []), room
        except Exception as e:
            self._note_error(f"combo ATLAS sizing failed: {e.__class__.__name__}: {e}")
            return 0, [f"sizing failed ({e.__class__.__name__}): not traded"], None

    def _combo_stage(self) -> str:
        """The 50K's stage for the combo's rules ("eval" / "funded"): Zlarior's own lit_sizing mode (funded once switched
        with eval_life --to-funded; "auto" = funded after the eval target, as engine/sizing.lit_qty)."""
        lsz = getattr(self, "_lit_sizing", None) or {}
        mode = lsz.get("mode")
        if mode == "funded":
            return "funded"
        if mode == "auto":
            try:
                st = self.eval_state()
                tgt = float(((lsz.get("two_week") or {}).get("acct") or {}).get("target", 3000.0))
                if st is not None and float(st.get("profit") or 0.0) >= tgt:
                    return "funded"
            except Exception:
                pass
        return "eval"

    def _combo_tick(self, df5, df1, res, sym, now):
        """After Zlarior's routing: manage ATLAS's open combo trade on this 50K (fill check, breakeven move, cuts, 15:55,
        model exit: _second_manage on the raw member view), then (combo on, at a 5m open) ATLAS's new entry. Never raises."""
        try:
            from . import combo50k
            from . import second as _second
            scfg = _second.load_cfg()
            S = scfg.get("strategies") or {}
            keys = [k for k in combo50k.MEMBERS if isinstance(S.get(k), dict) and S[k].get("on", True) and not S[k].get("cloud_only")] \
                if self.combo is not None else []
            self._second_routed = keys                     # guards: the account's day count knows ATLAS is routed here
            live_prov = [p.get("key") for p in self._second_prov.values() if isinstance(p, dict) and not p.get("final")]
            mk = list(dict.fromkeys(keys + [k for k in live_prov if k]))
            sub = {**scfg, "strategies": {k: {**S[k], "route": True} for k in mk if k in S}}
            last5 = int(df5["time"].max())
            if live_prov:
                vk = (last5, int(df1["time"].max()) if df1 is not None and len(df1) else 0, tuple(live_prov), "combo")
                if vk != self._second_view_key or self._second_view is None:
                    sub_v = {**sub, "strategies": {k: v for k, v in sub["strategies"].items() if k in live_prov}}
                    self._second_view = _second.run(df5, one_min=df1, now=now, cfg=sub_v, lit=[])
                    self._second_view_key = vk
                self._second_manage(self._second_view, sym, now, last5)
            if keys:
                self._combo_entry(df5, df1, {**sub, "strategies": {k: sub["strategies"][k] for k in keys}}, keys, sym, now)
        except Exception as e:
            self._note_error(f"combo (ATLAS on the 50K) failed: {e.__class__.__name__}: {e}")
        finally:
            self._save_state()

    def _combo_entry(self, df5, df1, sub, keys, sym, now):
        from . import combo50k
        from . import second as _second
        tb = int(df5["time"].max()) + 300                 # the 5m bar opening now: ATLAS fills at its open
        age = int(now) - tb
        if age < 0 or age > combo50k.MAX_AGE_S:
            return
        if self.kill or ("c_probe", tb) in self.seen:
            return
        self.seen.add(("c_probe", tb))
        px, est = self._second_mark(sym, now, bar_t=tb)
        if px is None:
            return
        cols = ["time", "open", "high", "low", "close", "volume"]
        bar = pd.DataFrame([{"time": tb, "open": px, "high": px, "low": px, "close": px, "volume": 1.0}])
        df5x = pd.concat([df5[cols], bar], ignore_index=True)
        df1x = df1
        if df1 is not None and len(df1) and int(df1["time"].max()) < tb:
            df1x = pd.concat([df1[cols], bar], ignore_index=True)
        pr = _second.run(df5x, one_min=df1x, now=now, cfg=sub, lit=[])
        for k in keys:
            s = (pr.get("strategies") or {}).get(k) or {}
            if s.get("error"):
                self._snote(("cerr", k), "warn", f"{combo50k.LABEL}: {k}: {s['error']} (no entry from it this bar)")
        day = trading_day(tb)
        pick, why_s, sigs = combo50k.atlas_pick(pr, keys, tb, day)
        if not sigs:
            return
        L = combo50k.LABEL
        if pick is None:
            k0, t0 = sigs[0]
            nm0 = (sub["strategies"].get(k0) or {}).get("short") or k0
            self._log("system", f"{L}: {nm0} {'LONG' if int(t0['dir']) == 1 else 'SHORT'} at the {_et(tb):%H:%M} ET open is not "
                                f"ATLAS's trade: {why_s}")
            return
        k, t = pick
        sc = sub["strategies"][k]
        nm = sc.get("short") or k
        d = 1 if int(t["dir"]) == 1 else -1
        head = f"{L}: {nm} {'LONG' if d == 1 else 'SHORT'} at the {_et(tb):%H:%M} ET open"
        why = self._combo_block(d, tb, now)
        q, reasons, room = (0, [], None) if why else self._combo_qty(t, k, day)
        if not why and q < 1:
            why = "size 0 (" + "; ".join(reasons[-3:]) + ")"
        ent = {"entry_t": tb, "dir": d, "entry": float(t["entry"]), "stop": float(t["stop"]), "target": float(t["target"]),
               "qty": q, "src": k, "setup": f"{L} {nm}", "risk_pts": abs(float(t["entry"]) - float(t["stop"]))}
        if not why:
            gb = self._guard_entry(ent, q, sym, now)
            if gb:
                why = f"GUARD {gb}"
        for ac in blitz_lanes_of(self):
            if why:
                break
            # BLITZ (account C / a Rapid EOD's lane) holding the other side is closed at market first (LIT > ATLAS > BLITZ)
            try:
                if ac.yield_to(d, L, sym, now, px=ent["entry"], entry_t=tb) is False:
                    why = f"no hedging: {ac.label}'s opposite close is not confirmed yet"
            except Exception as e:
                if getattr(ac, "open_t", None) is not None:
                    why = f"no hedging: {ac.label} check failed ({e.__class__.__name__}), fails closed"
        if why:
            self._log("risk", f"{head} NOT routed on the 50K: {why}")
            return
        self._open_routed, self._open_src, self._open_qty, self._open_adds = tb, k, q, []
        stop_r, tgt_r = tick_px(ent["stop"], d), tick_px(ent["target"], d, target=True)
        self._second_prov[tb] = {"key": k, "short": nm, "qty": q, "model_qty": int(t.get("qty") or 0), "dir": d, "est": est,
                                 "entry": float(t["entry"]), "stop": stop_r, "target": tgt_r, "t": int(self.clock()),
                                 "risk_pts": ent["risk_pts"], "day": day, "combo": True}
        self.seen.add(("s_entry", k, tb))
        self._log("system", f"{head}: ROUTED MARKET {q} MNQ ({int(self.clock()) - tb} s after the open), stop {stop_r:,.2f}, "
                            f"target {tgt_r:,.2f}; size {'; '.join(reasons[-3:])}" + ("; priced from the last close" if est else ""))
        rr = self._route({**self._entry_action(ent, q, sym), "src": k, "strategy": f"{nm} ({L})", "combo": "atlas50k", "who": L})
        self._guard_routed(tb)
        self._push_fill({**ent, "stop0": ent["stop"]}, q, sym, rr, strategy=nm, who=L)
        self._combo_board(L, d, q, nm, rr)
        if (rr or {}).get("ok") is False and self._entry_never_placed(tb):
            # NinjaTrader provably never took it (refused / not picked up, nothing filled or open): no position, nothing
            # booked, the 50K is free again for either bot (a NOT OK that may still be open stays held and managed)
            self._open_routed, self._open_src = None, None
            self._second_prov[tb].update(final=True, refused=str((rr or {}).get("error") or "refused")[:160])
            self._log("risk", f"{head}: NinjaTrader never took the order ({self._second_prov[tb]['refused']}): nothing booked, "
                              "the 50K is free again")
            return
        su = (self.state or {}).get("setups") or {}
        if su and (rr or {}).get("ok") is not False and (self.combo or {}).get("conflict") != "lit_priority":
            # Zlarior's armed setups on this account do not go out while ATLAS holds it (they never rest at the broker:
            # Zlarior enters at market on its 1m CISD close; _combo_lit_skip skips them)
            self._log("risk", f"{L} filled first: Zlarior's armed {' / '.join(sorted(su))} setup(s) on this 50K are cancelled "
                              f"while ATLAS holds it (conflict rule {(self.combo or {}).get('conflict')})")

    def combo_info(self):
        """Heartbeat / dashboards: the combo's state (None when off)."""
        if self.combo is None and not self._combo_live():
            return None
        from .combo50k import LABEL
        op = self._second_pos() if self._open_src else None
        rows = [{k: r.get(k) for k in ("t", "side", "qty", "reason", "pnl", "entry_t", "src", "who")}
                for r in self.ledger if r.get("who")][-8:]
        c = self.combo or {}
        return {"on": self.combo is not None, "label": LABEL, "account": c.get("account"), "conflict": c.get("conflict"),
                "atlas_size_factor": c.get("atlas_size_factor"), "stage": self._combo_stage() if c else None,
                "open": ({**op, "who": LABEL} if op else None), "routed": rows,
                "note": "ATLAS + Zlarior on ONE 50K: one position at a time, one direction across every account"}

    def _brain_tick(self, res, P, now, keep):
        """The Bot Brain (engine/brain.py): what LIT is thinking at this poll, read from this poll's result. Read-only,
        built after the routing; a failure only logs an error. The real bot keeps the thought log in data/brain/."""
        try:
            from . import brain
            if self._brain_log is None:
                self._brain_log = brain.BrainLog(brain.BRAIN_DIR if self.state_path == STATE_PATH else None)
            self.brain = brain.build(res, P, now, keep=keep, ctx=brain.bot_ctx(self, now), log=self._brain_log)
        except Exception as e:
            self._note_error(f"bot brain failed: {e.__class__.__name__}: {e}")

    def _lit_1m(self, sym, now, t_min):
        """1m bars for LIT's entry (stored data/<sym>_1m.csv + the NinjaTrader archive + NinjaTrader's 1m file; with no_yahoo
        off: + Yahoo 1m, capped at 7 days). Never raises and never
        changes the feed-health flags of the bot's own 5m feed; None = LIT executes that day on 5m bars."""
        keep = {k: self.health.get(k) for k in ("fallback", "fetch_ok", "last_error", "last_error_t")}
        try:
            df1, _ = self._merged(sym, "1m", now, 60, period="5d", max_days=7)
            # remember what was fetched: a failed fetch or the 7-day cap must not take a traded day's 1m bars away
            store = getattr(self, "_lit_1m_store", None)
            if store is not None and len(store):
                df1 = pd.concat([store, df1]).drop_duplicates("time", keep="last").sort_values("time")
            df1 = df1[df1["time"] >= t_min].reset_index(drop=True)
            self._lit_1m_store = df1[df1["time"] >= int(df1["time"].max()) - 12 * 86400] if len(df1) else df1
            return df1 if len(df1) else None
        except Exception:
            return None
        finally:
            self.health.update(keep)

    def _refresh_guard(self):
        """Refresh the news calendar (archived into the engine's event list) and VIX; log guard transitions. The real bot
        downloads them in a background thread (news.background_refresh: a slow network never delays the routing); the guard
        reads the last copy."""
        try:
            from . import news
            if self.state_path == STATE_PATH:
                news.background_refresh(True)     # the real bot: downloads in a thread, never inside the poll (engine/news.py)
            news.ff_calendar()
            news.volatility()
            g = news.guard(now=int(self.clock()), params={**self.cfg.get("params", {})})
            if not g["allowed"]:
                self._log("news", "Guard: " + "; ".join(g["reasons"]))
            gkey = "|".join(g["reasons"]) or "clear"
            if gkey != self._guard_key:
                if self._guard_key is not None:
                    try:                  # wave-calendar: say what really happens (guard() never blocks; guards.py "news" may)
                        from . import guards as _gd
                        _bon = bool(_gd.config(self).get("news"))
                    except Exception:
                        _bon = False
                    self._alert(news.alert_text(g["reasons"], _bon), "guard")
                self._guard_key = gkey
        except Exception as e:
            self._note_error(f"news refresh failed: {e}")

    def _detect_revisions(self, df, secs):
        """A closed bar whose OHLC changes between polls means the feed revised history: the engine's decisions may flip."""
        tail = df.tail(60)
        cur = {int(t): (float(o), float(h), float(l), float(c)) for t, o, h, l, c in
               zip(tail["time"], tail["open"], tail["high"], tail["low"], tail["close"])}
        changed = [t for t, v in cur.items() if t in self._last_bars and any(abs(a - b) > 1e-9 for a, b in zip(self._last_bars[t], v))]
        if changed:
            self.health["revisions"] += len(changed)
            self._log("warn", f"feed revised {len(changed)} already-closed bar(s), e.g. {_et(changed[0]):%H:%M} ET - decisions may change")
        self._last_bars = cur

    def _partner(self, sym, tf, now, secs, t_min):
        ps = PARTNER.get(sym)
        if ps not in YAHOO:
            return None
        try:
            pdf, _ = self._merged(ps, tf, now, secs)
            pdf = pdf[pdf["time"] >= t_min]
            return from_frame(ps, tf, pdf) if len(pdf) else None
        except Exception as e:
            self._note_error(f"partner {ps} unavailable: {e}")
            return None

    def _htf(self, sym, now):
        """Stored 1h history merged with fresh 1h bars so HTF structure stays current."""
        hist = self.read_hist(sym, "1h")
        try:
            rec = self.fetch_recent(sym, "1h", _cover_gap(hist, now, "5d", max_days=700))
            if rec is not None and len(rec):
                hist = pd.concat([hist, rec])
        except Exception as e:
            self._note_error(f"data refresh failed ({sym} 1h): {e.__class__.__name__}: {e}")
        h1, _ = clean_bars(hist, 3600, now, grid=False)
        return from_frame(sym, "1h", h1)

    def _emit_events(self, res, sym):
        # an older loop thread can finish its last poll while start() re-initialises (started_at None for a moment)
        start = self.started_at if self.started_at is not None else int(self.clock())
        for ev in res["events"]:
            key = (ev["t"], ev["type"], ev["text"])
            if ev["t"] < start - 3600 or key in self.seen:
                continue
            self.seen.add(key)
            self._log(ev["type"], ev["text"], bar_t=ev["t"])
            if ev["type"] in ("sweep", "signal", "entry", "exit"):
                icon = {"sweep": "🧲", "signal": "🎯", "entry": "🟢" if ev.get("dir", 1) == 1 else "🔴", "exit": "🏁"}[ev["type"]]
                sh = " (LIT PAUSED - shadow, NOT traded)" if self._lit_paused is not None and (self.state or {}).get("model") == "lit" \
                    and ev["type"] in ("signal", "entry", "exit") else ""        # owner 12-21: never read as a real LIT trade
                self._alert(f"{icon} {sym} {ev['type'].upper()}{sh}\n{ev['text']}", ev["type"])

    def _eod_summary(self, res, sym, now):
        """Once per session after 16:05 ET."""
        try:
            et = _et(now)
            day = et.strftime("%Y-%m-%d")
            if et.hour * 60 + et.minute >= 965 and self._eod_sent != day and self.state:
                self._eod_sent = day
                st = _et(self.started_at or now)
                if st.strftime("%Y-%m-%d") == day and st.hour * 60 + st.minute >= 965:
                    return      # started after the close: nothing was watched today, no summary
                todays = [t for t in res["trades"] if t.get("exit_t", 0) >= now - 12 * 3600]
                if self._lit_all_hours():     # the whole CME trading day from 18:00 (Asia trades exit before 04:05)
                    todays = [t for t in res["trades"] if t.get("day") == trading_day(now)]
                pnl = sum(t["pnl"] for t in todays)
                lines = [f"📊 {sym} end of day {day}", f"Trades: {len(todays)} · P&L ${pnl:+,.0f}"]
                lines += [f"{'L' if t['dir'] == 1 else 'S'} {t.get('grade', '')} {t['trigger']} → {t['exit_reason']} {t['pnl_r']:+.2f}R" for t in todays]
                lines.append(f"Model now: {self.state.get('model_state')}")
                self._log("daily", "\n".join(lines))
                self._alert("\n".join(lines), "daily")
        except Exception as e:
            self._note_error(f"daily summary failed: {e}")

    def _narrate_filter(self, eqf, lm):
        """Say in the bot log which strategy is locked in (once per start) and every time the cold-streak filter flips."""
        if not getattr(self, "_strategy_announced", False):
            self._strategy_announced = True
            self._log("system", f"Strategy locked: {lm.get('label') or lm.get('model')}"
                                f"{' (owner pick ' + lm['chosen'] + ')' if lm.get('chosen') else ''}. {eqf['reason']}.")
        if not eqf.get("enabled"):
            return
        prev = getattr(self, "_eqf_last_on", None)
        self._eqf_last_on = eqf["on"]
        if prev is None or prev == eqf["on"]:
            return
        if eqf["on"]:
            text = f"Cold streak over: last {eqf['n']} signals {eqf['sum_r']:+.2f}R. Back to full size."
        elif eqf.get("mult"):
            text = (f"Cold streak: last {eqf['n']} signals {eqf['sum_r']:+.2f}R. Still taking every setup at {eqf['mult']:g}x size "
                    f"until they add back up above 0R.")
        else:
            text = (f"Cold streak: last {eqf['n']} signals {eqf['sum_r']:+.2f}R. Sitting out; every setup is still tracked "
                    f"on paper and trading resumes when they add back up above 0R.")
        self._log("risk", text)
        self._alert(("⏸️ " if not eqf["on"] else "▶️ ") + text, "guard")

    def _exit_rows(self):
        """This process's routed exits as weekly-stop rows (engine/lit.py week_stops)."""
        out = []
        for r in self.ledger:
            if r.get("side") != "exit" or r.get("entry_t") is None:
                continue
            out.append({"day": trading_day(r["entry_t"]), "entry_t": int(r["entry_t"]), "exit": r.get("reason"),
                        "exit_t": int(r.get("exit_t") or r["t"]), "pnl": float(r.get("pnl") or 0.0)})
        return out

    def lit_week_hist(self):
        """LIT weekly stop: this ISO week's routed exits (earlier days restored from live_state.json + today's ledger)."""
        from .lit import iso_week
        wk = iso_week(trading_day(self.clock()))
        rows = {(r["day"], r.get("entry_t")): r for r in self._week_prev if iso_week(r["day"]) == wk}
        for r in self._exit_rows():
            rows[(r["day"], r["entry_t"])] = r
        return sorted(rows.values(), key=lambda r: r["exit_t"])

    def eval_start(self):
        """First session of the current eval (yyyy-mm-dd): the start cfg's "eval_start" (PC override), else live_model.json
        lit_sizing.eval_start (LIT); "" = unknown (every ledger day counts, the two_week sizer falls back to eval)."""
        return str(self.cfg.get("eval_start") or (getattr(self, "_lit_sizing", None) or {}).get("eval_start") or "")

    def eval_days(self):
        """Routed P&L per trading day of the eval (earlier days from live_state.json + today's ledger), from eval_start()."""
        start = self.eval_start()
        days = {d: v for d, v in self._eval_prev.items() if not start or d >= start}
        today = trading_day(self.clock())
        days.pop(today, None)
        led = {}
        for r in self.ledger:
            if r.get("side") == "exit" and (not start or trading_day(r["t"]) >= start):
                d = trading_day(r["t"])
                led[d] = round(led.get(d, 0.0) + float(r.get("pnl") or 0), 2)
        for d, v in led.items():
            # an earlier day restored from live_state.json already holds its exits (the ledger keeps them past the 18:00
            # roll): adding them again counted 2026-10-28's one -$437 stop-out 3 times on the 50K after two restarts
            if d == today or d not in days:
                days[d] = v
        prior = float(self.cfg.get("eval_prior_pnl") or (getattr(self, "_lit_sizing", None) or {}).get("eval_prior_pnl") or 0.0)
        if prior:                            # the eval's P&L before eval_start (owner's account, e.g. -$100): one day before all
            days["0000-00-00"] = prior
        return days

    def eval_anchor(self):
        """The eval anchor (engine/sizing.eval_anchor: the broker's balance + floor on a day), the newest as_of of: the anchor
        file next to the state file (data/eval_anchor.json, `python -m engine.eval_life --anchor`; main entry or this NT
        account's name), the start cfg "eval_anchor", live_model.json lit_sizing.eval_anchor. None = no anchor (as before)."""
        from . import eval_life as _el
        from . import sizing as _sz
        try:
            f = _el.load_anchor(self.cfg.get("nt_account") or None, state_path=self.state_path)
        except Exception:
            f = None
        return _sz.newest_anchor(f, self.cfg.get("eval_anchor"), (getattr(self, "_lit_sizing", None) or {}).get("eval_anchor"),
                                 self._broker_anchor())

    # ---- real balance from NinjaTrader (engine/broker_balance.py; 2026-10-25): stale / missing file = nothing changes
    def _broker_name(self):
        """The NinjaTrader account Name whose accounts.csv row is this bot's eval (None on paper)."""
        if str(self.cfg.get("adapter") or "paper") != "ninjatrader" and not self.cfg.get("broker_balance"):
            return None
        return self.cfg.get("nt_account") or getattr(getattr(self, "adapter", None), "account", None) or None

    def _broker(self):
        """engine.broker_balance.Broker of this bot, or None (switch off / paper / not an eval mode)."""
        if (getattr(self, "_lit_sizing", None) or {}).get("mode") not in ("two_week", "eval", "safe_eval", "fast_eval"):
            return None
        if not self._broker_name():
            return None
        from . import broker_balance as _bb
        return _bb.for_bot(self)

    def _broker_anchor(self):
        """The last real-EOD anchor (engine/broker_balance.Broker.anchor), None when there is none. Never raises."""
        try:
            b = self._broker()
            return b.anchor(self._broker_name(), self.eval_start() or None) if b else None
        except Exception:
            return None

    def _broker_tick(self):
        """Every poll: the day-close auto-anchor and the "balance differs" push (once a day). Never raises."""
        try:
            b = self._broker()
            if b is None or not self.eval_start():
                return
            from . import sizing as _sz
            name = self._broker_name()

            def book_floor():
                days, ex = self.eval_book()
                return _sz.mffu_eval(days, ex or None)["trailing_mll"]
            a = b.observe(name, self.eval_start(), None, book_floor=book_floor, now=int(self.clock()))
            if a:
                self._log("risk", f"Real balance from NinjaTrader {name} at the {a['as_of']} close: ${a['balance']:,.2f}, floor "
                                  f"${a['floor']:,.2f}: the eval book starts from it")
            days, ex = self.eval_book()
            d = b.drift(name, _sz.mffu_eval(days, ex or None)["balance"], now=int(self.clock()))
            if d:
                from . import broker_balance as _bb
                self._log("risk", f"Balance differs: NinjaTrader ${d['real']:,.2f}, bot ledger ${d['ledger']:,.2f}")
                self._push_send(_bb.drift_payload(self._push_account(), name, d, self.clock()))
        except Exception as e:
            self._note_error(f"real balance check failed: {e.__class__.__name__}: {e}")

    def eval_book(self):
        """(days, plan extra) of the eval: eval_days() with the anchor applied (engine/sizing.anchor_days); no anchor = the
        same days and {}."""
        from . import sizing as _sz
        return _sz.anchor_days(self.eval_days(), self.eval_anchor())

    def eval_room(self):
        """MFFU 50K room: eval balance minus the trailing max-loss floor (engine/sizing.mffu_eval), anchored when set."""
        from . import sizing as _sz
        days, ex = self.eval_book()
        r = _sz.mffu_eval(days, ex or None)
        b = self._broker()
        if b is not None:                    # min(ledger room, real room incl. unrealized): never more than either
            from . import broker_balance as _bb
            return _bb.cap_room(r["cushion"], b.row(self._broker_name()), r["trailing_mll"])[0]
        return r["cushion"]

    def eval_state(self):
        """The two_week sizer's eval state (engine/sizing.eval_state): routed P&L of the eval's earlier days (live_state.json
        eval_days), today's routed P&L so far, the session number since eval_start(). None when the eval start is unknown."""
        from . import sizing as _sz
        start = self.eval_start()
        if not start:
            return None
        today = trading_day(self.clock())
        days, ex = self.eval_book()
        st = _sz.eval_state({d: v for d, v in days.items() if d < today}, float(days.get(today, 0.0)), plan=ex or None,
                            session=max(1, _sz.eval_session(start, today) or 1), today=today)   # today: wk_pnl (wk_loss_usd)
        st["n_today"] = int(self.trades_today())
        if ex:
            st["anchor"] = self.eval_anchor()
        b = self._broker()
        if b is not None:                    # min(ledger room, real room); st["broker"] = the NinjaTrader numbers
            st = b.cap_state(st, self._broker_name())
        return st

    def eval_life(self):
        """State key eval_life (engine/eval_life.view): eval open / passed / failed, the minimum-days trade, the eval weekly
        loss stop (off / armed / tripped). None when the eval start is unknown or the sizing is not an eval mode."""
        from . import eval_life as _el
        lsz = getattr(self, "_lit_sizing", None) or {}
        start = self.eval_start()
        if not start or (lsz.get("mode") or "") not in _el.EVAL_MODES:
            return None
        e = _et(self.clock())
        over = e.weekday() < 5 and 16 * 60 <= e.hour * 60 + e.minute < 18 * 60   # 18:00 opens the next trading day's session
        return _el.view(self.eval_days(), start, trading_day(self.clock()), lsz, session_over=over, n_today=self.trades_today(),
                        anchor=self.eval_anchor())

    def _eval_life_tick(self):
        """Every poll (LIT): the eval lifecycle into the state, a log line + one push on the pass day, the fail day and when
        the weekly loss stop trips (each push once: engine/push keeps the keys)."""
        try:
            v = self.eval_life()
        except Exception as e:
            self._note_error(f"eval lifecycle failed: {e}")
            return
        self.state["eval_life"] = v
        if not v:
            return
        from . import eval_life as _el
        seen = getattr(self, "_eval_life_seen", None)
        if seen is None:
            seen = self._eval_life_seen = set()
        for p in _el.notices(v, self._push_account(), self.clock()):
            if p["key"] in seen:
                continue
            seen.add(p["key"])
            self._log("risk", f"{p['title']}: {v['trading']}")
            self._push_send(p)
        self._funded_life_tick(seen)

    def _funded_life_tick(self, seen: set):
        """The funded extra accounts (mode funded, engine/multi_account.py): the sim funded payout tracker
        (engine/funded_life.py) into the state, one push per event ("PAYOUT READY: request $X", consistency, lost, 5 payouts).
        Read-only: never requests a payout, never changes sizing or routing. Never raises."""
        try:
            router = getattr(self, "accts", None)
            if router is None:
                return
            from . import funded_life as _fl
            today = trading_day(self.clock())
            rows = []
            for a in getattr(router, "accounts", []) or []:
                if getattr(a, "mode", None) != "funded":
                    continue
                f = a.spec.get("funded") or {}
                days = {d: v for d, v in a.eval_days().items() if d != "0000-00-00"}
                t = _fl.track(days, f.get("payouts") or {}, _fl.plan_of(a.spec.get("preset")), today=today, start=f.get("start"),
                              name=a.name)
                t["id"] = a.id
                rows.append(t)
                for p in _fl.notices(t, self.clock()):
                    if p["key"] in seen:
                        continue
                    seen.add(p["key"])
                    self._log("risk", f"{p['title']}: {t['text']}")
                    self._push_send(p)
            self.funded_life = rows
            if isinstance(self.state, dict):
                self.state["funded_life"] = rows
        except Exception as e:
            self._note_error(f"funded tracker failed: {e}")

    def eval_clock(self):
        """State key eval_2wk: session x of 10 since eval_start(), reset recommended after session 10 (engine/sizing.eval_clock)."""
        from . import sizing as _sz
        e = _et(self.clock())
        # after the 15:55 flat: today's session is done; from 18:00 trading_day(now) is already the next session (MFFU)
        over = e.weekday() < 5 and 16 * 60 <= e.hour * 60 + e.minute < 18 * 60
        days, ex = self.eval_book()
        return _sz.eval_clock(days, self.eval_start() or None, trading_day(self.clock()), session_over=over, plan=ex or None)

    def eval_profit(self):
        """The eval account's routed profit ($) since cfg eval_start (yyyy-mm-dd; default: everything in the ledger).
        Used by the fast-eval press (engine/sizing.py); None when the ledger is empty."""
        start = self.eval_start()
        rows = [r for r in self.ledger if r.get("side") == "exit" and (not start or trading_day(r["t"]) >= start)]
        return round(sum(float(r.get("pnl") or 0) for r in rows), 2) if self.ledger else None

    def _equity_qty(self, entry_t, qty, pos=None):
        """Size to route for one entry (0 = hold it back): the engine's micros x cold-streak size x late-entry size, with
        the fast-eval press when configured (engine/sizing.py). Logged whenever it differs from the engine's micros."""
        try:
            from . import equity_filter as _eqf
            from . import sizing as _sz
            st = _eqf.status(getattr(self, "_eqf_cfg", None), before_t=entry_t)
            mult = st.get("mult", 1.0 if st["on"] else 0.0)
            if mult <= 0:
                self._log("risk", f"Entry at {_et(entry_t):%H:%M} ET NOT traded: {st['reason']}")
                return 0
            lsz = getattr(self, "_lit_sizing", None)
            if (self.state or {}).get("model") == "lit":
                # LIT: the model's micros already carry the weekly stop; lit_sizing (normal / fast_eval / safe_eval) re-sizes
                # from the stop with one rounding (engine/sizing.lit_qty)
                mode = (lsz or {}).get("mode")
                room = self.eval_room() if mode in ("safe_eval", "eval", "two_week") else None
                if mode in ("funded", "auto"):         # the funded account's balance / trailing floor / payouts
                    from .multi_account import primary_state
                    st_ = primary_state(self, mode)
                else:
                    # every eval mode gets the eval state (2026-10-20): the pass / fail lock and the weekly loss stop
                    # (engine/sizing.eval_lock, wk_loss_usd); eval / safe_eval / fast_eval size from the room as before
                    st_ = self.eval_state() if mode in ("two_week", "eval", "safe_eval", "fast_eval") else None
                r = _sz.lit_qty(int(qty), pos or {}, lsz, room=room, state=st_)
                if r.get("learn"):             # the learning loop's multiplier at this entry (applied, or would-be in observe)
                    if not hasattr(self, "_learn_at"):
                        self._learn_at = {}
                    self._learn_at[entry_t] = {k: r["learn"].get(k) for k in ("mode", "mult", "would", "skip", "would_skip", "buckets")}
                if r.get("fallback"):
                    self._log("risk", f"Entry at {_et(entry_t):%H:%M} ET sizing: {r['fallback']}")
            else:
                r = _sz.route_qty(int(qty), pos or {}, mult, getattr(self, "_sizing_cfg", None), getattr(self, "_live_params", None),
                                  self.eval_profit() if getattr(self, "_sizing_cfg", None) and self._sizing_cfg.get("press") else None)
        except Exception as e:
            mode = str((getattr(self, "_lit_sizing", None) or {}).get("mode") or "")
            if (self.state or {}).get("model") == "lit" and mode in ("two_week", "eval", "safe_eval", "funded"):
                # an eval / funded account: never route without the room caps (fail closed)
                self._note_error(f"sizing failed ({mode}): {e.__class__.__name__}: {e}")
                self._log("risk", f"Entry at {_et(entry_t):%H:%M} ET NOT traded: the {mode} sizing failed, so the eval room caps "
                                  "could not be applied")
                return 0
            self._note_error(f"sizing failed, entry allowed at the engine's size: {e}")
            return qty
        if r["qty"] != qty:
            why = "; ".join(r["reasons"]) or st.get("reason", "")
            self._log("risk", f"Entry at {_et(entry_t):%H:%M} ET at {r['qty']} instead of {qty}: {why}")
        return r["qty"]

    def _confirm_provisional(self, pos, en, res, sym):
        """A LIT entry routed on its 1m CISD close (before its fill bar existed), checked once the model has that bar: the
        same trade -> nothing to do (micros / target compared when the size came from an estimate); no trade any more (the
        real open failed a check the estimate passed, e.g. the 1.5R minimum) -> the routed position is flattened at once."""
        et_ = self._open_routed
        pv = self._provisional.get(et_) if et_ is not None else None
        if not pv or pv.get("done") or (en and en.get("entry_t") == et_):
            return
        cur = pos if pos and pos.get("entry_t") == et_ else next((t for t in res["trades"] if t["entry_t"] == et_), None)
        if cur is None and not self._fill_bar_seen(et_):
            # the feed has not shown the fill bar yet (LE_BarFeed / Yahoo writes it on the next minute's first tick; at a 5m
            # boundary the 5m bar can lag too, and then the setup itself is out of the model's window): no verdict yet, the
            # broker bracket keeps protecting the position; checked again on the next poll
            self._pv_wait = et_
            if not pv.get("wait_logged"):
                pv["wait_logged"] = True
                self._log("warn", f"LIT entry {_et(et_):%H:%M} ET: its fill bar is not in the feed yet; the routed position is "
                                  "kept (stop/target at the broker) until the model can check it")
            return
        self._pv_wait = None
        pv["done"] = True
        if cur is None:
            self._log("risk", f"LIT entry routed at the {_et(et_):%H:%M} ET 1m CISD close is not the model's trade once its fill bar "
                              "closed (sized from an estimate): flattening the routed position")
            self._flattened.add(et_)
            self._route({"sym": sym, "side": "exit", "qty": self._open_qty, "reason": "NO TRADE", "entry_t": et_, "pnl": 0.0})
            self._open_routed = None
            return
        d = pv["dir"]
        if int(cur["qty"]) != int(pv["model_qty"]):
            self._log("warn", f"LIT entry {_et(et_):%H:%M} ET: routed {pv['qty']} micros sized from the CISD close; the model's trade "
                              f"(sized from the real open) has {int(cur['qty'])}. The broker keeps {pv['qty']}.")
        tg = tick_px(cur["target"], d, target=True)
        if tg is not None and abs(float(tg) - float(pv["target"])) > 1e-9:
            self._log("warn", f"LIT entry {_et(et_):%H:%M} ET: broker target {pv['target']:.2f} (from the estimate), the model's "
                              f"target is {tg:.2f}; the model's exit is still routed when it comes")

    def _fill_bar_seen(self, et_):
        """True when this poll's model had the bars to decide the LIT entry with fill bar et_: the 1m feed holds that bar
        (closed) and the 5m bars reach the 5m bar containing it (closed, or added as the forming 5m bar in early mode)."""
        l1 = self.health.get("last_1m_bar_t")
        l5 = self.health.get("last_bar_t")
        if l1 is None or l5 is None or int(l1) < int(et_):
            return False
        b5 = int(et_) - int(et_) % 300
        f5 = bool(((self.state or {}).get("lit") or {}).get("forming_5m"))
        return int(l5) >= b5 or (f5 and int(l5) + 300 >= b5)

    # ------------------------------------------------------------------ extra accounts (engine/multi_account.py, off by default)
    def _rapid_block(self):
        """data/rapid.json (engine/rapid.py) when it names an account; the start cfg's "rapid" (test harnesses; null = off)
        when the key is there. None = off. Read once at the bot's start (both lanes start together)."""
        try:
            from . import rapid as _rp
            if "rapid" in (self.cfg or {}):
                b = self.cfg.get("rapid")
                return b if isinstance(b, dict) and str(b.get("account") or "").strip() and b.get("enabled") is not False else None
            if self.state_path != STATE_PATH:
                return None                   # test harnesses: off unless their start cfg carries the block
            return _rp.read()
        except Exception as e:
            self._note_error(f"Rapid EOD settings unreadable: {e.__class__.__name__}: {e}")
            return None

    def _rapid_block2(self):
        """data/rapid2.json (the 2nd Rapid, engine/rapid slot "rapid2"); the start cfg's "rapid2" in test harnesses. None = off.
        Never the same Name as the 1st Rapid (that one wins)."""
        return self._rapid_block_n("rapid2")

    def _rapid_block_n(self, slot):
        """data/<slot>.json (slot "rapid2" / "rapid3"); the start cfg's "<slot>" in test harnesses. None = off. Never the same
        Name as an earlier Rapid (the earlier one wins)."""
        n = slot[len("rapid"):]
        try:
            from . import rapid as _rp
            if slot in (self.cfg or {}):
                b = self.cfg.get(slot)
                b = b if isinstance(b, dict) and str(b.get("account") or "").strip() and b.get("enabled") is not False else None
            elif self.state_path != STATE_PATH:
                return None                   # test harnesses: off unless their start cfg carries the block
            else:
                b = _rp.read(_rp.slot_path(slot))
            earlier = [getattr(self, "_rapid_blk", None)] + ([getattr(self, "_rapid_blk2", None)] if slot == "rapid3" else [])
            for i, b1 in enumerate(earlier, 1):
                if b and b1 and str(b["account"]).strip() == str(b1.get("account") or "").strip():
                    self._note_error(f"Rapid #{n} NOT started: {b['account']} is already Rapid #{i}")
                    return None
            return b
        except Exception as e:
            self._note_error(f"Rapid #{n} settings unreadable: {e.__class__.__name__}: {e}")
            return None

    def _rapid_atlases(self) -> list:
        """ATLAS's lanes on the Rapids that run (1st, then 2nd), then ATLAS's combo lanes on the extra Builder accounts
        (engine/combo25.py, OFF = none): every one shares its NinjaTrader account with a LIT lane (kill, flatten, adapter tick,
        poll, LIT-first hedge close across accounts, the 50K combo's one-direction view)."""
        return [x for x in (getattr(self, "acct_r", None), getattr(self, "acct_r2", None), getattr(self, "acct_r3", None))
                if x is not None] + \
            [x for x in (getattr(self, "acct_x", None) or {}).values() if x is not None]

    def _combo_x_sync(self):
        """engine/combo25.py: the owner's combo switch for each extra Builder account (data/combo_50k.json "accounts"; the
        harness: the account entry's "combo") -> self.acct_x. A lane with an ATLAS trade open stays until it is flat. Never
        raises. OFF (no switch, no harness key) = acct_x stays {} and nothing else runs."""
        try:
            accs = list(getattr(self.accts, "accounts", None) or []) if self.accts is not None else []
            if not accs and not self.acct_x:
                return
            from . import combo25
            want = {}
            for a in accs:
                sp = combo25.spec_for(self, a)
                why = (sp or {}).get("off_why")
                if why and why != self._combo_x_why.get(a.id):
                    self._log("warn", f"ATLAS + Zlarior on one account: {why}")
                self._combo_x_why[a.id] = why
                if sp and sp.get("on"):
                    want[a.id] = (a, sp)
            for aid in list(self.acct_x):
                x = self.acct_x[aid]
                sp = want.get(aid, (None, None))[1]
                if sp is not None and sp == x.combo:
                    continue
                if x.open_t is not None or x.closing_open():
                    continue                                  # its open trade is managed to its exit first
                self.acct_x.pop(aid, None)
                try:
                    if callable(getattr(x.adapter, "release_lock", None)):
                        x.adapter.release_lock()
                except Exception:
                    pass
                self._log("system", f"{x.label}: OFF (Zlarior alone on that account again)")
            for aid, (a, sp) in want.items():
                if aid in self.acct_x:
                    continue
                x = combo25.build(self, a, sp)
                if x is None:
                    continue
                self.acct_x[aid] = x
                f = sp.get("atlas_size_factor") or {}
                self._log("system", f"ATLAS + Zlarior on ONE account ON for {a.name} ({sp.get('src')}): one position at a time "
                                    f"(conflict {sp['conflict']}), ATLAS size x{float(f.get('eval', 1.0)):g} in the eval / "
                                    f"x{float(f.get('funded', 1.0)):g} funded" + (f": {x.problem}" if x.problem else ""))
        except Exception as e:
            self._note_error(f"combo switch (extra accounts) not applied: {e.__class__.__name__}: {e}")

    def _rapid_blitzes(self) -> list:
        """BLITZ's lanes on the Rapid EOD 25K evals that run (engine/rapid_blitz.py; 1st, then 2nd)."""
        return rapid_blitzes_of(self)

    def _blitz_lanes(self) -> list:
        """Every BLITZ that may hold a position: account C, then each Rapid's BLITZ lane."""
        return blitz_lanes_of(self)

    def _start_rapid(self):
        """ATLAS's lane of each Rapid EOD (LIT's lanes are extra accounts, _start_accounts), then BLITZ's lane on a Rapid EOD
        25K eval (engine/rapid_blitz.py). Never raises."""
        from . import rapid as _rp
        self.acct_r = None
        self.acct_r2 = None
        self.acct_r3 = None
        self.acct_rb = None
        self.acct_rb2 = None
        self.acct_rb3 = None
        blks = (("rapid", getattr(self, "_rapid_blk", None)), ("rapid2", getattr(self, "_rapid_blk2", None)),
                ("rapid3", getattr(self, "_rapid_blk3", None)))
        for slot, blk in blks:
            self._start_rapid_slot(slot, blk)
        for slot, blk in blks:
            attr = _rp.rb_attr(slot)
            if not blk or getattr(self, _rp.ra_attr(slot), None) is None:
                continue                                 # no ATLAS lane = the Rapid did not start (its log says why)
            try:
                from . import rapid_blitz as _rb
                setattr(self, attr, _rb.build(self, blk, slot=slot))
            except Exception as e:
                setattr(self, attr, None)
                self._note_error(f"Rapid EOD BLITZ NOT started: {e.__class__.__name__}: {e}")

    def _start_rapid_slot(self, slot, blk):
        attr = "acct_r" + ("" if slot == "rapid" else slot[len("rapid"):])
        if not blk:
            return
        try:
            from . import rapid as _rp
            if self.accts is None or not any(a.spec.get("lane") == "rapid" and _rp.slot_of(a.spec) == slot
                                             for a in self.accts.accounts):
                self._log("risk", "Rapid EOD: LIT's lane did not start, so ATLAS does not trade it either")
                return
            nm = str(blk.get("account") or "").strip()
            ab = getattr(self, "acct_b", None)
            if ab is not None and str(getattr(ab, "name", "") or "").strip() == nm:
                # review 2026-11-17: the Rapid's Name must never be ATLAS's 25K (set_account checks it once; this at every start)
                for a in self.accts.accounts:
                    if a.spec.get("lane") == "rapid" and _rp.slot_of(a.spec) == slot:
                        a.problem = f"{nm} is ATLAS's 25K account: the Rapid EOD needs its own (python -m engine.rapid --account)"
                self._note_error(f"Rapid EOD NOT started: {nm} is ATLAS's 25K account")
                return
            setattr(self, attr, _rp.build_atlas(self, blk) if slot == "rapid" else _rp.build_atlas(self, blk, slot=slot))
        except Exception as e:
            setattr(self, attr, None)
            self._note_error(f"Rapid EOD ATLAS NOT started: {e.__class__.__name__}: {e}")

    def _start_accounts(self):
        """The start cfg's "accounts" list: one router for every extra account (None without the list: one account).
        The Rapid EOD (engine/rapid.py, data/rapid.json) adds LIT's lane on that account to the list."""
        self.accts = None
        self._rapid_blk = self._rapid_block()
        self._rapid_blk2 = self._rapid_block2()
        self._rapid_blk3 = self._rapid_block_n("rapid3")
        cfg = self.cfg
        if self._rapid_blk:
            from . import rapid as _rp
            lane = _rp.lane_spec(self._rapid_blk, self.cfg)
            cfg = {**self.cfg, "accounts": [r for r in (self.cfg.get("accounts") or []) if isinstance(r, dict)
                                            and r.get("id") != lane["id"] and r.get("nt_account") != lane["nt_account"]] + [lane]}
        if self._rapid_blk2:                            # the 2nd Rapid (data/rapid2.json): its own LIT lane, id "rapid2"
            from . import rapid as _rp
            b1 = self._rapid_blk or {}
            dup = bool(b1) and _rp.plan_info(b1)["preset"] == _rp.plan_info(self._rapid_blk2)["preset"]
            lane2 = _rp.lane_spec(self._rapid_blk2, self.cfg, slot="rapid2", dup=dup)
            cfg = {**cfg, "accounts": [r for r in (cfg.get("accounts") or []) if isinstance(r, dict)
                                       and r.get("id") != lane2["id"] and r.get("nt_account") != lane2["nt_account"]] + [lane2]}
        if self._rapid_blk3:                            # the 3rd Rapid (data/rapid3.json): its own LIT lane, id "rapid3"
            from . import rapid as _rp
            pre3 = _rp.plan_info(self._rapid_blk3)["preset"]
            dup = any(b and _rp.plan_info(b)["preset"] == pre3 for b in (self._rapid_blk, self._rapid_blk2))
            lane3 = _rp.lane_spec(self._rapid_blk3, self.cfg, slot="rapid3", dup=dup)
            cfg = {**cfg, "accounts": [r for r in (cfg.get("accounts") or []) if isinstance(r, dict)
                                       and r.get("id") != lane3["id"] and r.get("nt_account") != lane3["nt_account"]] + [lane3]}
        try:                                            # LIT on ATLAS's funded 25K (engine/lit25.py, OFF: no data/lit25.json)
            from . import lit25 as _l25
            cfg = _l25.add_lane(self, cfg)
        except Exception as e:
            self._note_error(f"LIT on the 25K NOT started: {e.__class__.__name__}: {e}")
        if not cfg.get("accounts"):
            return
        try:
            from . import multi_account
            self.accts = multi_account.build(self, cfg)
        except Exception as e:
            self.accts = None
            self._note_error(f"extra accounts NOT started: {e.__class__.__name__}: {e}")
            self._log("risk", f"Extra accounts NOT started ({e.__class__.__name__}: {e}): only the bot's own account trades")

    # ------------------------------------------------------------------ account B (engine/account_b.py, off by default)
    def _account_b_block(self):
        """The account_b block: the start cfg's "account_b" (test harnesses; null = off) when the key is there, else
        second_model.json's. None = off."""
        if "account_b" in (self.cfg or {}):
            ab = self.cfg.get("account_b")
        else:
            from . import account_b as _ab
            ab = _ab.raw_cfg()
        return ab if isinstance(ab, dict) and ab else None

    def _sync_account_b(self):
        """Start / rebuild / stop account B when its block changed (python -m engine.second --account-b ...); an open
        account B position keeps the running one until it is flat. Never raises."""
        try:
            ab = self._account_b_block()
            sig = json.dumps(ab, sort_keys=True) if ab else None
            if sig == self._acct_b_sig:
                return
            if self.acct_b is not None and self.acct_b.open_t is not None and not getattr(self.acct_b, "start_missing", False):
                # (an ATLAS stopped for no start day never manages its trade: the fixed block is applied at once, wf-atlas-start)
                self._snote(("acctb", "wait"), "risk", "account B changed in second_model.json: applied once its open trade is closed")
                return
            self._acct_b_sig = sig
            if ab is None:
                if self.acct_b is not None:
                    self._log("system", f"{self.acct_b.label}: switched off (no new entries on it)")
                self.acct_b = None
                return
            from . import account_b as _ab
            self.acct_b = _ab.build(self, ab)
        except Exception as e:
            self.acct_b, self._acct_b_sig = None, "retry"       # q-engine 12-26: tried again at the next poll (one locked file kept it off until a restart)
            self._note_error(f"account B NOT started: {e.__class__.__name__}: {e}")

    def _account_b_tick(self, df5, df1, sym, now):
        """After LIT's routing, the state save and the LIT-account second route: account B's poll. Never raises."""
        try:
            self._sync_account_b()
            if self.acct_b is not None:
                self.acct_b.tick(df5, df1, sym, now)
        except Exception as e:
            self._note_error(f"account B failed: {e.__class__.__name__}: {e}")
        for ar in self._rapid_atlases():                        # ATLAS on each Rapid EOD (engine/rapid.py)
            try:
                ar.tick(df5, df1, sym, now)
            except Exception as e:
                self._note_error(f"Rapid EOD ATLAS failed: {e.__class__.__name__}: {e}")
        try:                                                     # w1211: POSEIDON (engine/poseidon_eval.py), OFF = skipped; never
            if getattr(self, "poseidon", None) or _poseidon_switch(self):   # breaks this poll (botland: a module function, so a
                from . import poseidon_eval as _pe                  # bot-like object borrowing this method needs nothing new)
                _pe.sync_and_tick(self, sym, now)
        except Exception as e:
            self._note_error(f"POSEIDON failed: {e.__class__.__name__}: {e}")

    def _poseidon_switch(self) -> bool:
        return _poseidon_switch(self)

    # ------------------------------------------------------------------ account C (engine/account_c.py, off by default)
    def _account_c_block(self):
        """The account_c block: the start cfg's "account_c" (test harnesses; null = off) when the key is there, else
        data/account_c.json. None = off."""
        if "account_c" in (self.cfg or {}):
            blk = self.cfg.get("account_c")
        elif self.state_path != STATE_PATH:
            return None                       # test harnesses: off unless their start cfg carries the block
        else:
            from . import account_c as _ac
            blk = _ac.raw_cfg()
        return blk if isinstance(blk, dict) and blk else None

    def _sync_account_c(self):
        """Start / rebuild / stop account C when its block changed (python -m engine.account_c ..., the Start page); an
        open account C position keeps the running one until it is flat. Never raises."""
        try:
            blk = self._account_c_block()
            sig = json.dumps(blk, sort_keys=True) if blk else None
            if sig == getattr(self, "_acct_c_sig", None):
                return
            ac = getattr(self, "acct_c", None)
            if ac is not None and (ac.open_t is not None or ac.closing_open()):
                self._snote(("acctc", "wait"), "risk", "account C changed: applied once its open BLITZ trade is closed")
                return
            self._acct_c_sig = sig
            if blk is None:
                if ac is not None:
                    self._log("system", f"{ac.label}: switched off (no new entries on it)")
                self.acct_c = None
                return
            from . import account_c as _ac
            self.acct_c = _ac.build(self, blk)
        except Exception as e:
            self.acct_c, self._acct_c_sig = None, "retry"
            self._note_error(f"account C NOT started: {e.__class__.__name__}: {e}")

    def _account_c_tick(self, df5, df1, sym, now):
        """Right after LIT's routing (before account B and the read-only work): account C's poll (BLITZ on the closed 1m bars). Never raises."""
        try:
            self._sync_account_c()
            ac = getattr(self, "acct_c", None)
            if ac is None:
                return
            d1 = df1
            if d1 is None:
                try:
                    d1 = self._lit_1m(sym, now, int(df5["time"].min()))
                except Exception:
                    d1 = None
            ac.tick(d1, sym, now)
        except Exception as e:
            self._note_error(f"account C failed: {e.__class__.__name__}: {e}")

    def _rapid_blitz_tick(self, df5, df1, sym, now):
        """BLITZ's lane on each Rapid EOD 25K eval (engine/rapid_blitz.py), right after account C's poll. Never raises."""
        rbs = rapid_blitzes_of(self)
        if not rbs:
            return
        try:
            d1 = df1
            if d1 is None:
                try:
                    d1 = self._lit_1m(sym, now, int(df5["time"].min()))
                except Exception:
                    d1 = None
            for rb in rbs:
                rb.tick(d1, sym, now)
        except Exception as e:
            self._note_error(f"Rapid EOD BLITZ failed: {e.__class__.__name__}: {e}")

    def _hedge_clear_c(self, ent, sym, now) -> bool:
        """Account C (BLITZ, engine/account_c.py) or BLITZ on a Rapid EOD (engine/rapid_blitz.py) holds the direction opposite
        to this LIT entry: closed at market first; LIT routes only once that close is CONFIRMED flat. Off / flat / same side:
        True at once (LIT never held back). The Rapid's own LIT lane closes its BLITZ on either side (one position there)."""
        lanes = blitz_lanes_of(self)
        if not lanes:                                   # then the fleet's followers (engine/fleet.py): off = True at once
            return True if getattr(self, "fleet", None) is None else self._hedge_clear_fleet(ent, sym, now)
        et_ = int(ent["entry_t"])
        waiting = None
        for ac in lanes:                                # every BLITZ is asked in the same poll; LIT waits for all of them
            try:
                ok = ac.yield_to(1 if int(ent.get("dir") or 1) == 1 else -1, "LIT", sym, now, px=ent.get("entry"), entry_t=et_) is not False
            except Exception as e:
                self._note_error(f"{getattr(ac, 'label', 'BLITZ')} hedge close failed: {e.__class__.__name__}: {e}")
                ok = getattr(ac, "open_t", None) is None
            if not ok and waiting is None:
                waiting = ac
        if waiting is None:
            if self._hedge_who.get(et_) == "BLITZ":
                self._log("risk", f"Account C's (BLITZ) close confirmed: LIT's entry at {_et(et_):%H:%M} ET is routed")
            # then the fleet's followers (engine/fleet.py): off = True at once
            return True if getattr(self, "fleet", None) is None else self._hedge_clear_fleet(ent, sym, now)
        first = et_ not in self._hedge_wait
        self._hedge_wait.setdefault(et_, int(now))
        self._hedge_who[et_] = "BLITZ"
        self._hedge_blitz = getattr(self, "_hedge_blitz", {})
        self._hedge_blitz[et_] = waiting
        if first:
            who = "account C's (BLITZ)" if waiting is getattr(self, "acct_c", None) else f"{waiting.label}'s"
            self._log("risk", f"HEDGE WAIT: LIT {'LONG' if int(ent.get('dir') or 1) == 1 else 'SHORT'} at {_et(et_):%H:%M} ET is NOT "
                              f"routed until {who} opposite position is confirmed flat (the close is re-sent; LIT gives "
                              "up at its entry deadline)")
        return False

    def _hedge_clear_fleet(self, ent, sym, now) -> bool:
        """A fleet follower (engine/fleet.py) holds the direction opposite to this LIT entry: closed at market first; LIT
        routes only once every such close went out. Fleet off / no follower opposite: True at once (LIT never held back)."""
        fl = getattr(self, "fleet", None)
        if fl is None:
            return True
        et_ = int(ent["entry_t"])
        try:
            ok = fl.yield_to(1 if int(ent.get("dir") or 1) == 1 else -1, 0, sym, now, who="LIT") is not False
        except Exception as e:
            self._note_error(f"fleet hedge close failed: {e.__class__.__name__}: {e}")
            ok = fl.opposite_open(1 if int(ent.get("dir") or 1) == 1 else -1) is None
        if ok:
            return True
        if et_ not in self._hedge_wait:
            self._log("risk", f"HEDGE WAIT: LIT at {_et(et_):%H:%M} ET is NOT routed until the fleet follower's opposite close goes out")
        self._hedge_wait.setdefault(et_, int(now))
        self._hedge_who[et_] = "FLEET"
        return False

    # ------------------------------------------------------------------ the fleet (engine/fleet.py, off by default)
    def _fleet_block(self):
        """The fleet block: the start cfg's "fleet" (test harnesses; null = off) when the key is there, else data/fleet.json
        for the real bot. None = off."""
        if "fleet" in (self.cfg or {}):
            blk = self.cfg.get("fleet")
        elif self.state_path != STATE_PATH:
            return None                       # test harnesses: off unless their start cfg carries the block
        else:
            from . import fleet as _fl
            blk = _fl.raw_cfg()
        return blk if isinstance(blk, dict) and blk.get("accounts") else None

    def _fleet_build(self):
        """start(): the fleet built at once (with the followers' open copies restored from its state file). poll_once routes
        LIT, account C and account B BEFORE _fleet_tick: built only there, a copy still open after a restart was invisible to
        their no-hedge checks for the whole first poll (an opposite entry could go out while it was open; reviewer
        2026-10-30). Off (no block) = nothing; a failure leaves it to _fleet_tick at the first poll. Never raises."""
        try:
            blk = self._fleet_block()
            if blk is None:
                return
            from . import fleet as _fl
            self.fleet = _fl.build(self, blk)
            self._fleet_sig = json.dumps(blk, sort_keys=True, default=str)
        except Exception as e:
            self.fleet, self._fleet_sig = None, None
            self._note_error(f"fleet not started yet: {e.__class__.__name__}: {e}")

    def _keepalive_yield(self, action, who):
        """engine/keepalive.before_entry right before a strategy entry goes out: a keep-alive trade open on the same
        NinjaTrader account (any side) or the other way on any account is closed at market first, so the real entry is never
        refused for it. None = send; a reason = not confirmed flat yet. Nothing open (the default) = None at once."""
        if action.get("side") not in ("buy", "sell") or action.get("keepalive"):
            return None
        try:
            from . import keepalive as _ka
            return _ka.before_entry(self, 1 if action.get("side") == "buy" else -1, who)
        except Exception as e:
            self._note_error(f"keep-alive entry check failed: {e.__class__.__name__}: {e}")
            return None

    def _keepalive_tick(self, df1, now, may_open=True):
        """engine/keepalive.py, OFF by default (data/keepalive.json, the owner's switch per account): MFFU's 7-day rule, one
        1-micro trade on an account that would otherwise go 7 days without one. After the routing (may_open) with this poll's
        1m close; before the data fetch only an open one past its hold is closed. Never raises."""
        try:
            from . import keepalive as _ka
            px = bt = None
            if df1 is not None and len(df1):
                px, bt = float(df1["close"].iloc[-1]), int(df1["time"].iloc[-1])
            _ka.tick(self, now, px=px, bar_t=bt, may_open=may_open)
        except Exception as e:
            self._note_error(f"keep-alive failed: {e.__class__.__name__}: {e}")

    def _fleet_tick(self, sym, now):
        """After LIT, account C and account B routed: every follower copies its lead. Never raises; off = returns at once."""
        try:
            blk = self._fleet_block()
            if blk is None and self.fleet is None:
                return
            sig = json.dumps(blk, sort_keys=True, default=str) if blk else None
            if sig != self._fleet_sig:
                from . import fleet as _fl
                if blk is None:
                    if not self.fleet.busy():
                        self._log("system", "Fleet switched off (no follower accounts)")
                        self.fleet = None
                        self._fleet_sig = None
                        return
                elif self.fleet is None:
                    self.fleet = _fl.build(self, blk)
                    self._fleet_sig = sig
                else:
                    try:
                        self.fleet.update_cfg(blk)
                        self._fleet_sig = sig
                    except Exception as e:      # a broken data/fleet.json entry: the running fleet still manages its copies
                        self._note_error(f"fleet change NOT applied: {e.__class__.__name__}: {e}")
            if self.fleet is not None:
                self.fleet.tick(sym, now)
        except Exception as e:
            self._note_error(f"fleet failed: {e.__class__.__name__}: {e}")

    # ------------------------------------------------------------------ LIT pause (engine/lit_pause.py, owner 2026-12-21)
    def _lit_pause_cfg(self):
        """The pause dict while LIT is paused, None = LIT trades. The real bot (data/live_state.json) reads ONLY
        data/lit_pause.json, and a missing / unreadable / odd file = PAUSED (engine/lit_pause.read). A harness (its own
        state_path) is paused only with cfg "lit_pause": true, so the live = backtest suites keep testing the routing."""
        from . import lit_pause as _lp
        if self.state_path != STATE_PATH:
            if (self.cfg or {}).get("lit_pause") is True:
                return {"paused": True, "why": "harness cfg lit_pause", "since": None, "source": "cfg"}
            return None
        try:
            r = _lp.read()
        except Exception as e:                            # never un-paused by an error
            r = {"paused": True, "why": f"pause check failed ({e.__class__.__name__}): stays paused", "since": None,
                 "source": "error"}
        return r if r.get("paused", True) else None

    def _entry_pause_label(self, now):
        """fix wave 12-22 (owner 12-22: all trading off until Tue Jan 5, keep-alive on): while data/entry_pause.json (this bot's
        own pause file, engine/entry_pause.path_for) holds an ACTIVE pause, health["ep"] = {"until", "ka"} and the model line
        starts "Paused until Tue Jan 5 (keep-alive on) | ..." (no "ATLAS trading": ATLAS is paused too). DISPLAY ONLY: the
        entry block itself stays in engine/guards (entry_pause.problem), untouched; no pause = no change at all."""
        from . import entry_pause as _ep
        blk = _ep.post_block(now, _ep.path_for(self))
        self.health["ep"] = blk
        st = self.state if isinstance(self.state, dict) else None
        if not blk or st is None:
            return
        h = _ep.headline(blk)
        ms = str(st.get("model_state") or "").replace(" - ATLAS trading", "")
        if h and not ms.startswith(_ep.HEAD_PREFIX):
            st["model_state"] = f"{h} | {ms}" if ms else h

    def _lit_held(self, et_) -> bool:
        """A LIT entry one of our accounts really holds (routed): the 50K lead (not ATLAS's combo trade) or an extra account's
        copy (25K #2, the Rapids' / lit25 LIT lanes). Such a trade is still managed to its exit while paused."""
        try:
            et_ = int(et_)
        except (TypeError, ValueError):
            return False
        if self._open_routed is not None and not self._open_src and int(self._open_routed) == et_:
            return True
        for a in list(getattr(self.accts, "accounts", None) or []):
            ot = getattr(a, "open_t", None)
            if ot is not None and int(ot) == et_:
                return True
        return False

    def _lit_pause_apply(self, res, sym, now):
        """LIT paused: the model ran exactly as the backtest (res untouched apart from the state keys below). Its NEW entries
        (enter_now, a position no account of ours holds) and its armed setups move to state["lit_shadow"], so no account
        routes them and ATLAS / the combo lanes / the keep-alive / the fleet never see a LIT trade that is not there (they
        read state position / enter_now / setups for the one-position and no-hedge rules). Every such entry_t is also marked
        not routed on the lead and on every extra account, so its later model exit sends no flatten (a CLOSEPOSITION there
        would close ATLAS's combo trade). A LIT position an account holds stays in the state and is managed to its exit."""
        from . import lit_pause as _lp
        lp = self._lit_pause_cfg()
        was = self._lit_paused
        self._lit_paused = lp
        st = self.state if isinstance(self.state, dict) else None
        if lp is None:
            if was is not None:
                self._log("system", "LIT RESUMED (data/lit_pause.json paused=false): LIT routes its next entry again")
            self.health["lit_pause"] = None
            return
        if was is None:
            self._log("risk", f"{_lp.BANNER}: LIT runs in SHADOW, no new LIT entry is routed on any account "
                              f"({lp.get('source')}: {lp.get('why')}). An open LIT trade is still managed to its exit.")
        self.health["lit_pause"] = {k: lp.get(k) for k in ("why", "since", "source")}
        if st is None:
            return
        accts = list(getattr(self.accts, "accounts", None) or [])

        def _not_routed(et_):
            self._blocked_entries.add(et_)
            for a in accts:
                if getattr(a, "open_t", None) != et_ and ("entry", et_) not in getattr(a, "seen", set()):
                    a.blocked.add(et_)

        shadow, held_any = {}, False
        for k in ("position", "enter_now"):
            x = st.get(k)
            if not isinstance(x, dict) or x.get("entry_t") is None:
                continue
            et_ = int(x["entry_t"])
            if self._lit_held(et_):
                # red team 12-21: held by ONE account (the lead, or one copy) when the pause came: managed there to its exit,
                # but no account that has not routed it yet may route a NEW copy now (a Rapid lane / the lead in a hedge wait)
                held_any = True
                if not (self._open_routed is not None and not self._open_src and int(self._open_routed) == et_):
                    if ("entry", et_) not in self.seen:
                        self.seen.add(("entry", et_))
                        self._blocked_entries.add(et_)
                        if isinstance(getattr(self, "_hedge_wait", None), dict):
                            self._hedge_wait.pop(et_, None)
                for a in accts:
                    if getattr(a, "open_t", None) != et_ and ("entry", et_) not in getattr(a, "seen", set()):
                        a.seen.add(("entry", et_))
                        a.blocked.add(et_)
                continue
            shadow[k] = x
            st[k] = None
            if ("entry", et_) not in self.seen:
                _not_routed(et_)
            if et_ not in self._lit_shadow_seen:
                self._lit_shadow_seen.add(et_)
                d = 1 if int(x.get("dir") or 1) == 1 else -1
                self._log("risk", f"LIT PAUSED (shadow): would have entered {'LONG' if d == 1 else 'SHORT'} {int(x.get('qty') or 0)} "
                                  f"micros at {_et(et_):%H:%M} ET (entry {float(x.get('entry') or 0):,.2f}, stop "
                                  f"{float(x.get('stop') or 0):,.2f}, target {float(x.get('target') or 0):,.2f}) - NOT routed")
        if st.get("setups"):
            shadow["setups"] = st["setups"]
            st["setups"] = {}
        # a shadow trade that ended between polls (never seen as a position / entry): never routed here either
        done = []
        for tr in res.get("trades") or []:
            try:
                et_ = int(tr["entry_t"])
            except Exception:
                continue
            if self._lit_held(et_) or ("entry", et_) in self.seen and et_ not in self._blocked_entries:
                continue
            if int(tr.get("exit_t") or 0) >= int(self.started_at or 0) - 600:
                _not_routed(et_)
            if et_ in self._lit_shadow_seen and et_ not in self._lit_shadow_done:
                self._lit_shadow_done.add(et_)
                pnl = float(tr.get("pnl") or 0.0)
                row = {"entry_t": et_, "exit_t": tr.get("exit_t"), "dir": tr.get("dir"), "qty": tr.get("qty"),
                       "exit": tr.get("exit_reason"), "pnl": round(pnl, 2), "day": trading_day(et_)}
                done.append(row)
                self._log("system", f"LIT PAUSED (shadow): the {'LONG' if int(tr.get('dir') or 1) == 1 else 'SHORT'} from "
                                    f"{_et(et_):%H:%M} ET would have closed {tr.get('exit_reason')} for ${pnl:+,.2f} "
                                    "(backtest twin, model size) - nothing was traded")
        if done and self.state_path == STATE_PATH:
            try:
                with open(os.path.join(DATA_DIR, "lit_shadow.jsonl"), "a", encoding="utf-8") as fh:
                    for r in done:
                        fh.write(json.dumps(r) + "\n")
            except Exception as e:
                self._note_error(f"lit_shadow.jsonl not written: {e.__class__.__name__}: {e}")
        ms = str(st.get("model_state") or "")
        st["model_state"] = (f"{_lp.TAG} (owner 12-21) - ATLAS trading | "
                             + ("managing the open LIT trade to its exit: " if held_any else "shadow: ") + ms)
        st["lit_shadow"] = shadow or None
        st["lit_pause"] = {k: lp.get(k) for k in ("why", "since", "source")}

    def _route_signals(self, res, sym, now, secs):
        """The bot's own account (_route_primary) and, when configured, every extra account at the same time."""
        if self.accts is None:
            return self._route_primary(res, sym, now, secs)
        job = None
        try:
            job = self.accts.begin(res, sym, now, secs, entry_block="feed stale" if self.health.get("entries_blocked") else None)
        except Exception as e:
            self._note_error(f"extra accounts routing failed: {e.__class__.__name__}: {e}")
        try:
            return self._route_primary(res, sym, now, secs)
        finally:
            try:
                self.accts.finish(job)
            except Exception as e:
                self._note_error(f"extra accounts routing failed: {e.__class__.__name__}: {e}")

    def _route_primary(self, res, sym, now, secs):
        """Turn the engine's position / completed trades into adapter calls, exactly once each."""
        start = self.started_at
        pos = self.state.get("position")
        # LIT: an entry decided on its 1m CISD close (lit_live state "enter_now"), routed at market at once; the open
        # position with the same entry_t appears once its fill bar has closed (then it is already routed, and checked)
        en = self.state.get("enter_now") if not pos else None
        late_after = 2 * secs + 60
        self._confirm_provisional(pos, en, res, sym)
        # desync: we routed an entry the engine no longer knows about (no open position, no completed trade with it)
        if self._open_routed is None:
            self.health["desync"] = False                            # nothing routed is open any more: the warning ends (it never did)
        elif not self._open_src:     # a routed second-strategy position is checked by its own pass
            known = (pos and pos.get("entry_t") == self._open_routed) or (en and en.get("entry_t") == self._open_routed) \
                or getattr(self, "_pv_wait", None) == self._open_routed or any(t["entry_t"] == self._open_routed for t in res["trades"])
            if known:
                self.health["desync"] = False
            elif not self.health["desync"]:
                self.health["desync"] = True
                self._log("risk", f"DESYNC: entry routed at {_et(self._open_routed):%H:%M} ET is no longer in the model (feed revision?). "
                                  "Check the broker position by hand.")
        if self.kill:
            return
        # clock-based safety net: the Engine's TIME flatten only fires on a bar it has seen. If the feed stalls across
        # flat_mod, flatten the routed position from the wall clock instead (prop rule: never hold through the close).
        flat_mod = int(merge_params(self.cfg.get("params", {}))["flat_mod"])
        e = _et(now)
        past_flat = safety_flat_due(now, flat_mod, self._lit_all_hours())   # LIT all_hours: 18:00-24:00 is the next day
        if self._open_routed is not None and past_flat and self._open_routed not in self._flattened \
                and ((pos is not None and pos.get("entry_t") == self._open_routed)
                     or (not self._open_src and self.health["desync"])) and not self._hand_waiting(self._open_routed, now):
            # (or the model lost it, DESYNC: q-engine 12-26: it was never closed here and stayed "open" for the next days, holding ATLAS back)
            p0 = pos if pos is not None and pos.get("entry_t") == self._open_routed else None
            self._log("risk", f"SAFETY FLATTEN: {e:%H:%M} ET is past flat time {flat_mod // 60:02d}:{flat_mod % 60:02d} and "
                              f"{'the model still shows the position' if p0 else 'the routed position is no longer in the model'} (feed age {self.health.get('data_age_s')}s) - flattening from the clock")
            self._flattened.add(self._open_routed)
            self._route({"sym": sym, "side": "exit", "qty": int(self._open_qty or (p0 or {}).get("qty") or 0) + self._adds_qty(self._open_routed),
                         "reason": "TIME SAFETY", "entry_t": self._open_routed, **self._exit_pnl(p0)})
            self._open_routed = None
        ent = pos or en
        if ent and ent["entry_t"] >= start - secs and ("entry", ent["entry_t"]) not in self.seen:
            self.seen.add(("entry", ent["entry_t"]))
            age = now - (ent["entry_t"] + secs)
            if self.health["entries_blocked"]:
                self._blocked_entries.add(ent["entry_t"])
                self._log("risk", f"Entry at {_et(ent['entry_t']):%H:%M} ET NOT routed: feed stale")
            elif self._no_entries_day is not None and self._no_entries_day == trading_day(now):
                self._blocked_entries.add(ent["entry_t"])
                self._log("risk", f"Entry at {_et(ent['entry_t']):%H:%M} ET NOT routed: the owner flattened remotely today "
                                  "(no new entries until the next trading day)")
            elif self._state_block_day is not None and self._state_block_day == trading_day(now):
                self._blocked_entries.add(ent["entry_t"])
                self._log("risk", f"Entry at {_et(ent['entry_t']):%H:%M} ET NOT routed: the state file was damaged today "
                                  "(no new entries until the next trading day)")
            elif age > late_after:
                self._blocked_entries.add(ent["entry_t"])
                self._log("risk", f"Entry at {_et(ent['entry_t']):%H:%M} ET NOT routed: seen {age // 60} min late (restart / feed gap) - not chasing")
                self._hedge_blocked(ent["entry_t"], now)
            elif (self.state or {}).get("model") == "lit" and str(ent.get("tf") or "") == "1m" \
                    and now - int(ent["entry_t"]) > float(self.cfg.get("lit_max_late_s", LIT_MAX_LATE_S)):
                # LIT fills at the open of its 1m entry bar: routed at +2-32 s from the 1m CISD close (enter_now). Seen later
                # (a restart without today's state, a 1m bar 1+ min late) it is not chased: the stop stays at the sweep extreme
                # while the price has moved toward the target (2026: 1 min late keeps 92% of the $, 2 min 68%, H2 37%;
                # research/writeups/lit-robust.md). The engine's 5m rule above allowed up to 16 min.
                self._blocked_entries.add(ent["entry_t"])
                self._log("risk", f"Entry at {_et(ent['entry_t']):%H:%M} ET NOT routed: seen {now - int(ent['entry_t'])} s after its "
                                  f"1m fill bar opened (limit {float(self.cfg.get('lit_max_late_s', LIT_MAX_LATE_S)):.0f} s) - not chasing")
                self._hedge_blocked(ent["entry_t"], now)
            elif self._open_src and (cw := self._combo_lit_skip(ent, sym, now)):
                # ATLAS + Zlarior on ONE account (engine/combo50k.py, OFF = never here): ATLAS holds this 50K and the conflict
                # rule keeps it (first_in; close_on_opposite on the same side): Zlarior's entry is skipped, never a 2nd position
                self._blocked_entries.add(ent["entry_t"])
                self._log("risk", f"Entry at {_et(ent['entry_t']):%H:%M} ET NOT routed: {cw}")
            elif not (q :=self._equity_qty(ent["entry_t"], ent["qty"], ent)):
                self._blocked_entries.add(ent["entry_t"])
            elif (gb := self._guard_entry(ent, q, sym, now)):
                self._blocked_entries.add(ent["entry_t"])          # engine/guards.py: only ever blocks
                self._log("risk", f"Entry at {_et(ent['entry_t']):%H:%M} ET NOT routed: GUARD {gb}")
            elif not self._hedge_clear(ent, sym, now):
                # account B holds / has sent the other direction and its close is not CONFIRMED flat yet: LIT's opposite
                # entry is NOT routed now (MFFU: no long + short across your own accounts). Next poll tries again until the
                # entry deadline above (1m: LIT_MAX_LATE_S from the fill bar open), then it is skipped: HEDGE BLOCKED.
                self.seen.discard(("entry", ent["entry_t"]))
            else:
                if self._open_src:
                    # a routed second-strategy trade is open: LIT has priority - it is closed at market first (the research
                    # "with LIT" rule of second-md.md / second-mix.md "pre"), then LIT enters; never two positions
                    self._second_preempt(sym, ent, now)
                self._open_routed = ent["entry_t"]
                self._open_src = None
                self._open_qty = q
                self._open_adds = []
                d = 1 if ent["dir"] == 1 else -1
                if ent is en:
                    self._provisional[int(en["entry_t"])] = {"qty": q, "model_qty": int(en["qty"]), "dir": d, "est": bool(en.get("est")),
                                                             "target": tick_px(en["target"], d, target=True), "t": int(self.clock())}
                    self._log("system", f"LIT 1m CISD closed at {_et(en['entry_t']):%H:%M} ET: MARKET entry sent at once "
                                        f"({int(self.clock()) - int(en['entry_t'])} s after the close; the backtest fills at this bar's open)"
                                        + ("; size from the CISD close, the feed did not show this bar's open yet" if en.get("est") else ""))
                if self.combo is None:
                    rr = self._route(self._entry_action(ent, q, sym))
                    self._guard_routed(ent["entry_t"])
                    self._push_fill(ent, q, sym, rr)
                else:                         # the combo is on: every alert / board line says which bot traded the 50K
                    from .combo50k import ZLABEL
                    rr = self._route({**self._entry_action(ent, q, sym), "who": ZLABEL})
                    self._guard_routed(ent["entry_t"])
                    self._push_fill(ent, q, sym, rr, who=ZLABEL)
                    self._combo_board(ZLABEL, d, q, "LIT", rr)
        if pos and self._open_routed == pos.get("entry_t") and getattr(self.adapter, "route_stop_moves", False):
            self._route_stop_move(pos, sym)
        if pos and self._open_routed == pos.get("entry_t") and (pos.get("add_now") or pos.get("adds")):
            self._route_add(pos, sym)
        for tr in res["trades"]:
            if tr["exit_t"] >= start - secs and ("exit", tr["entry_t"]) not in self.seen:
                if self._hand_waiting(tr["entry_t"], now):
                    continue        # closed by hand, its $ being read from NinjaTrader: no order, no model row (next poll again)
                self.seen.add(("exit", tr["entry_t"]))
                if tr["entry_t"] in self._hedge_wait and ("entry", tr["entry_t"]) not in self.seen:
                    self._blocked_entries.add(tr["entry_t"])     # the trade ended while LIT waited for account B's close
                    self._hedge_blocked(tr["entry_t"], int(self.clock()))
                if tr["entry_t"] in self._blocked_entries:
                    self._log("system", f"Exit {tr['exit_reason']} for the un-routed entry at {_et(tr['entry_t']):%H:%M} ET - nothing to flatten")
                    continue
                if tr["entry_t"] in self._flattened:
                    self._log("system", f"Model exit {tr['exit_reason']} for the position already safety-flattened at the close - not sent again")
                    if ("entry", tr["entry_t"]) in self.seen:
                        self._remember(tr, sym, note="safety/kill flattened before the model exit: broker fill may differ")
                    continue
                routed = ("entry", tr["entry_t"]) in self.seen
                unplaced = routed and self._entry_never_placed(tr["entry_t"])
                if unplaced:
                    # its order was refused / never picked up (2026-10-27): the backtest trade did not happen on the account
                    routed = False
                    self._log("risk", f"Exit {tr['exit_reason']} for the entry at {_et(tr['entry_t']):%H:%M} ET that NinjaTrader never "
                                      "took: $0 booked (the trade did not happen on the account)")
                if not routed:
                    # the model entered during a gap (bot down / feed burst): no order of ours exists for it
                    if self.cfg["adapter"] == "paper":
                        self._log("warn", f"Exit {tr['exit_reason']} for an entry never routed (model entered {_et(tr['entry_t']):%H:%M} ET during a gap) - "
                                          "nothing to flatten on paper")
                        continue
                    if not unplaced:
                        skip = unrouted_exit_skip(self.adapter, tr["entry_t"], int(self.clock()))
                        if skip:
                            self._log("warn", f"Exit {tr['exit_reason']} for an entry this process never routed (model entered {_et(tr['entry_t']):%H:%M} ET during a gap): "
                                              f"no order, no ledger row ({skip})")
                            continue
                        self._log("warn", f"Exit {tr['exit_reason']} for an entry this process never routed (model entered {_et(tr['entry_t']):%H:%M} ET during a gap): "
                                          "flatten sent in case a broker position exists - verify by hand")
                qty = tr["qty"]
                if self._open_routed == tr["entry_t"]:
                    self._open_routed = None
                    qty = self._open_qty or tr["qty"]          # what we actually routed (half size in a cold streak)
                # an entry never routed / never placed had no position of ours: $0 on the eval (was the model's P&L: a
                # missed 08:37 BE trade booked +$0.10 on the 50K at 23:08 ET 2026-10-26)
                pnl_x = self._routed_pnl(tr, qty) if routed else 0.0
                q_add = self._adds_qty(tr["entry_t"])          # LIT scale_in: the adds routed to this position
                if self.cfg["adapter"] == "paper" or tr["exit_reason"] == "TIME" or getattr(self.adapter, "route_all_exits", False):
                    # brackets handle stop/target at the broker; the bot only flattens on time exits (adapters with
                    # route_all_exits also get TIME STOP / giveback / news exits, and a harmless sync flatten after a bracket fill)
                    self._route({"sym": sym, "side": "exit", "qty": qty + q_add, "reason": tr["exit_reason"], "pnl": pnl_x,
                                 "entry_t": tr["entry_t"], "exit_t": tr["exit_t"]})
                if routed:
                    self._remember(tr, sym)      # every completed routed trade feeds the persistent memory
                    self._journal(tr, qty)       # and the LIT learning loop's journal (data/lit_journal.jsonl)
                    self._push_outcome(tr, qty, sym)

    # ------------------------------------------------------------------ safety guards (engine/guards.py: block / close only)
    @staticmethod
    def _entry_action(ent, q, sym):
        d = 1 if ent["dir"] == 1 else -1
        return {"sym": sym, "side": "buy" if d == 1 else "sell", "qty": q,
                "stop": tick_px(ent["stop"], d), "target": tick_px(ent["target"], d, target=True),
                "entry": ent["entry"], "entry_t": ent["entry_t"]}

    def _hedge_clear(self, ent, sym, now) -> bool:
        """Account B (engine/account_b.py) holds, or has sent, the direction opposite to this LIT entry: close it at market
        and route LIT only once that close is CONFIRMED flat (pre-launch audit A4, 2026-10-25). True = route LIT now; False =
        wait (this poll routes nothing; the entry deadline decides on later polls). An error while B holds a position fails
        closed (LIT's opposite entry is not routed); with B flat or off, LIT is never held back."""
        wait_r = False
        for ar in self._rapid_atlases() + list((getattr(self, "poseidon", None) or {}).values()):   # + POSEIDON (w1211, OFF = none)
            try:                                        # ATLAS on each Rapid EOD holds the other side: closed first (every one is asked in the same poll; LIT waits for all)
                ok_r = ar.yield_to_lit(1 if int(ent.get("dir") or 1) == 1 else -1, sym, now, px=ent.get("entry")) is not False
            except Exception as e:
                self._note_error(f"Rapid EOD ATLAS hedge close failed: {e.__class__.__name__}: {e}")
                ok_r = getattr(ar, "open_t", None) is None
            wait_r = wait_r or not ok_r
        if wait_r:
            et_r = int(ent["entry_t"])
            if et_r not in self._hedge_wait:
                self._log("risk", f"HEDGE WAIT: LIT at {_et(et_r):%H:%M} ET is NOT routed until ATLAS's opposite position on the "
                                  "Rapid EOD is confirmed flat")
            self._hedge_wait.setdefault(et_r, int(now))
            return False
        ab = self.acct_b
        if ab is None:
            return self._hedge_clear_c(ent, sym, now)   # account C (BLITZ): off = True at once
        try:
            ok = ab.lit_entering(ent, sym, now) is not False
        except Exception as e:
            self._note_error(f"account B hedge close failed: {e.__class__.__name__}: {e}")
            ok = getattr(ab, "open_t", None) is None
        et_ = int(ent["entry_t"])
        if ok:
            if et_ in self._hedge_wait:
                self._log("risk", f"Account B's close confirmed: LIT's entry at {_et(et_):%H:%M} ET is routed "
                                  f"{int(now) - int(self._hedge_wait[et_])} s after it first waited")
            return self._hedge_clear_c(ent, sym, now)   # then account C (BLITZ): off = True at once
        first = et_ not in self._hedge_wait
        self._hedge_wait.setdefault(et_, int(now))
        if first:
            self._log("risk", f"HEDGE WAIT: LIT {'LONG' if int(ent.get('dir') or 1) == 1 else 'SHORT'} at {_et(et_):%H:%M} ET is NOT "
                              "routed until account B's opposite position is confirmed flat (the close is re-sent; LIT gives up at "
                              "its entry deadline)")
        return False

    def _hedge_blocked(self, entry_t, now):
        """LIT's entry deadline passed while it waited for account B's close: skipped, one critical alert."""
        et_ = int(entry_t)
        if et_ not in self._hedge_wait:
            return
        cid = f"hedge_blocked:{et_}"
        if cid in self._hedge_crit:
            return
        title = "HEDGE BLOCKED: ATLAS close not confirmed"
        body = (f"LIT's entry at {_et(et_):%H:%M} ET was skipped: account B's opposite position was not confirmed flat within "
                f"the entry deadline. Check account B in NinjaTrader now (it may still be open; the bot keeps managing it).")
        if getattr(self, "_hedge_who", {}).get(et_) == "FLEET":
            title = "HEDGE BLOCKED: fleet follower close not confirmed"
            body = (f"LIT's entry at {_et(et_):%H:%M} ET was skipped: a fleet follower's opposite position was not confirmed flat "
                    "within the entry deadline. Check the follower accounts in NinjaTrader now (python -X utf8 -m engine.fleet --status).")
        if getattr(self, "_hedge_who", {}).get(et_) == "BLITZ":
            ac = (getattr(self, "_hedge_blitz", None) or {}).get(et_) or getattr(self, "acct_c", None)
            title = "HEDGE BLOCKED: BLITZ close not confirmed"
            body = (f"LIT's entry at {_et(et_):%H:%M} ET was skipped: BLITZ's (account C) opposite position was not confirmed flat "
                    f"within the entry deadline. Check BLITZ's account {getattr(ac, 'name', None) or ''} in NinjaTrader now (it may "
                    "still be open; the bot keeps managing it).")
        self._hedge_crit[cid] = {"title": title, "body": body, "day": trading_day(et_)}
        self._log("risk", f"{title}: {body}")
        if self.state_path == STATE_PATH:                 # the real bot only (test harnesses never alert)
            self._alert(f"{title}. {body}", "risk")
        try:
            from . import push
            self._push_send(push.text_payload("PC", "risk", title, body, key=cid, t=int(now), url="#/second"))
        except Exception as e:
            self._note_error(f"hedge alert push failed: {e}")

    def _guard_entry(self, ent, q, sym, now):
        """A reason not to route this entry (order sanity, duplicate, daily loss, clock, news, calendar, the account's MFFU
        lifecycle: passed / failed / locked / MFFU flat time), else None."""
        lb = self._life_block(now)
        if lb:
            return lb
        try:                                    # MFFU's 2% price-limit rule (engine/price_limit.py): Zlarior's own account once FUNDED
            if self._combo_stage() == "funded":
                from . import price_limit as _pl
                pl = _pl.blocked(now)
                if pl:
                    return pl
        except Exception as e:
            self._note_error(f"price-limit check failed: {e.__class__.__name__}: {e}")
        try:
            from . import guards
            why = guards.entry_block(self, ent, self._entry_action(ent, q, sym), q, now)
            if why:
                return why
        except Exception as e:
            self._note_error(f"guards failed: {e.__class__.__name__}: {e}")
        try:                                    # a guard that broke lets the entry through; the owner's own pause must still hold
            from . import entry_pause
            why = entry_pause.problem(self, now)
            return f"GUARD {why}" if why else None
        except Exception as e:
            self._note_error(f"pause check failed: {e.__class__.__name__}: {e}")
            return None

    def _guard_routed(self, entry_t):
        try:
            from . import guards
            guards.note_routed(self, entry_t)
        except Exception as e:
            self._note_error(f"guards failed: {e.__class__.__name__}: {e}")

    def _guards_tick(self, now):
        """Once per poll, after routing: room alarm, NinjaTrader reconcile, 17:00 P&L reconcile, clock probe."""
        try:
            from . import guards
            guards.tick(self, now)
        except Exception as e:
            self._note_error(f"guards failed: {e.__class__.__name__}: {e}")

    # ------------------------------------------------------------------ MFFU account lifecycle (engine/lifecycle.py)
    def _life_block(self, now):
        """LIT's own account stood down (passed / failed / locked by MFFU) or MFFU's flat time: no entry. Fails open."""
        try:
            from . import lifecycle
            return lifecycle.block(self, "lit", now)
        except Exception:
            return None

    def _life_routed(self, action, res):
        """A refused entry with MFFU's risk-desk text ("maximum order quantity", "Limit: 0"): LIT's account LOCKED."""
        if action.get("side") not in ("buy", "sell") or (res or {}).get("ok") is not False:
            return
        try:
            from . import lifecycle
            ev = lifecycle.after_route(self, "lit", "Zlarior 50K", self.adapter, action, res,
                                       acct=self.cfg.get("nt_account") or getattr(self.adapter, "account", None))
            if ev:
                self._log("risk", f"{ev['title']}: {ev['body']}")
        except Exception as e:
            self._note_error(f"lifecycle failed: {e.__class__.__name__}: {e}")

    def _life_tick(self, now):
        """Every poll (throttled inside): every routed account's stage (eval / passed / failed / locked / funded / payout
        ready / lost), one push + board event per change. Never raises."""
        try:
            from . import lifecycle
            for ev in lifecycle.tick(self, now):
                self._log("risk", f"{ev['title']}: {ev['body']}")
        except Exception as e:
            self._note_error(f"lifecycle failed: {e.__class__.__name__}: {e}")

    def _alerts_tick(self, now):
        """After routing: the "LIT setup armed" / "Setup expired" pushes (engine/alerts_plus.py). Real bot only; read-only
        (the push goes out in a thread); never raises."""
        if self.state_path != STATE_PATH:
            return
        try:
            from . import alerts_plus
            alerts_plus.pc_setup_tick(self, now)
        except Exception as e:
            self._note_error(f"setup alerts failed: {e.__class__.__name__}: {e}")
        try:                                  # AI watch: anomalies, drift, loss caps, rule changes (engine/ai_watch.py; alerts only)
            from . import ai_watch
            ai_watch.tick(self, now)
        except Exception as e:
            self._note_error(f"ai watch failed: {e.__class__.__name__}: {e}")
        try:                                  # narrator: plain-language feed + the important phone pushes (engine/narrator.py; read-only)
            from . import narrator
            narrator.tick(self, now)
        except Exception as e:
            self._note_error(f"narrator failed: {e.__class__.__name__}: {e}")

    # ------------------------------------------------------------------ phone notifications (engine/push.py, Web Push)
    def _push_account(self):
        """The account label of a PC notification: "Paper", the NinjaTrader account name ("Sim101"), or live_model.json
        "account": {"name"} (default "MFFU 50K") for a real account."""
        from . import push
        from .lab_adapter import live_model
        name = str(self.cfg.get("adapter") or "paper")
        if name == "paper":
            return "Paper"
        env = getattr(self.adapter, "env", None)
        acct = getattr(self.adapter, "account", None)
        if env != "live":
            return str(acct or "Demo")
        try:
            return push.account_label(live_model(), "live")
        except Exception:
            return "MFFU 50K"

    def _push_send(self, payload):
        """Only the real bot sends (harnesses run with their own state_path). Never raises into routing."""
        if self.state_path != STATE_PATH:
            return None
        try:
            from . import push
            return push.pc_notify(payload)
        except Exception as e:
            self._log("warn", f"phone notification failed: {e.__class__.__name__}")
            return None

    def _push_fill(self, pos, qty, sym, res, strategy=None, who=None):
        """ENTRY notice for a routed entry (paper: the fill; NinjaTrader notifies its own real fill). strategy: a routed
        second strategy's short name (body "Entered 4 MNQ (EMA)"); LIT's own entries have none. who: the combo's bot label
        (engine/combo50k.py, only while it is on): title "ATLAS on Zlarior 50K: LONG opened"."""
        try:
            from . import push
            res = res or {}
            if res.get("ok") is False:
                self._push_entry_failed(pos, qty, res, strategy)
                return
            if getattr(self.adapter, "reports_fills", False):
                return
            p = push.entry_payload(self._push_account(), "LONG" if pos.get("dir") == 1 else "SHORT", qty, pos["entry_t"],
                                   src="pc", contract="MNQ" if sym == "NQ" else "MES" if sym == "ES" else sym,
                                   entry=pos.get("entry"), stop=pos.get("stop0", pos.get("stop")), target=pos.get("target"),
                                   **({"strategy": strategy} if strategy else {}))
            if strategy:
                p["body"] = f"{p['body']} ({strategy})"
            if who:
                from .combo50k import entry_text
                p["title"] = entry_text(who, "LONG" if pos.get("dir") == 1 else "SHORT")
                p["who"] = who
            self._push_send(p)
        except Exception as e:
            self._log("warn", f"phone notification failed: {e.__class__.__name__}")

    def _entry_never_placed(self, entry_t) -> bool:
        """The routed entry entry_t provably never became a position at the broker (engine/ninjatrader.entry_never_placed on
        its order's answer: refused / not picked up / rejected, no fill, nothing open, no position shown). Paper or unclear
        = False (booked as before)."""
        if (self.cfg or {}).get("adapter") == "paper":
            return False
        try:
            from .ninjatrader import entry_never_placed
            r = next((r for r in reversed(self.ledger) if r.get("side") in ("buy", "sell") and r.get("entry_t") == entry_t), None)
            return bool(r) and entry_never_placed(self.adapter, entry_t, r.get("result"), now=self.clock())
        except Exception:
            return False

    def _void_refused_days(self):
        """Earlier eval days NinjaTrader's Log proves nothing was filled on (engine/eval_fix.py: every PLACE refused with
        "account does not exist", no Execution): their booked P&L -> $0 (2026-10-27: -$965.20 on the 50K). Real
        NinjaTrader bots only; never raises."""
        try:
            if (self.cfg or {}).get("adapter") != "ninjatrader":
                return
            from . import eval_fix
            days = eval_fix.void_days(self._eval_prev, self.cfg.get("nt_folder"))
            if not days:
                return
            txt = ", ".join(f"{d} {self._eval_prev[d]:+,.2f}" for d in days)
            for d in days:
                self._eval_prev[d] = 0.0
            self._log("risk", f"Voided the eval P&L of {txt}: NinjaTrader refused every order that day (account does not exist) "
                              "and filled nothing")
        except Exception as e:
            self._note_error(f"refused-day check failed: {e.__class__.__name__}: {e}")

    def _repair_recounted_days(self, ledger, today):
        """An earlier eval day that booked a whole multiple (2x, 3x, ...) of its own exits -> the sum of its exits (2026-10-28
        on the 50K: one real -$437.00 stop-out booked as -$1,311.00, room $232 instead of ~$1,106: eval_days() re-added the
        restored ledger's earlier-day exits at every restart after the 18:00 roll). ledger = the saved ledger rows (they
        outlive the roll). Only that exact signature is changed; the push goes out on the first poll. Never raises."""
        try:
            led, seen = {}, set()
            for r in ledger:
                if not isinstance(r, dict) or r.get("side") != "exit" or r.get("t") is None:
                    continue
                k = (r.get("entry_t"), r.get("t"), r.get("reason"))
                d = trading_day(r["t"])
                if k in seen or d == today:
                    continue
                seen.add(k)
                led[d] = round(led.get(d, 0.0) + float(r.get("pnl") or 0), 2)
            fixed = []
            for d, v in sorted(led.items()):
                s = self._eval_prev.get(d)
                if s is None or abs(v) < 0.01:
                    continue
                n = round(s / v)
                if n >= 2 and abs(s - n * v) <= 0.01 * n:
                    self._eval_prev[d] = v
                    fixed.append((d, s, v, n))
            if not fixed:
                return
            txt = ", ".join(f"{d}: {v:+,.2f} was counted {n} times ({s:+,.2f})" for d, s, v, n in fixed)
            self._log("risk", f"Eval ledger repaired: {txt}. Each day now books its real exits once")
            self._recount_fix = fixed
        except Exception as e:
            self._note_error(f"recount repair failed: {e.__class__.__name__}: {e}")

    def _push_recount_fix(self):
        """The one phone push for _repair_recounted_days (sent from the first poll, when the push route is up)."""
        fixed = getattr(self, "_recount_fix", None)
        if not fixed:
            return
        self._recount_fix = None
        try:
            from . import push
            usd = sum(v - s for _, s, v, _ in fixed)
            txt = "; ".join(f"{d}: the {v:+,.2f} loss was counted {n} times" for d, s, v, n in fixed)
            self._save_state()
            self._push_send(push.text_payload("PC", "risk", f"{self._push_account()}: eval balance fixed",
                                              f"{txt}. Fixed ({usd:+,.2f}): the bot's balance, room and sizing match the real "
                                              "account again.", key=f"recount:{fixed[-1][0]}", t=int(self.clock())))
        except Exception as e:
            self._log("warn", f"phone notification failed: {e.__class__.__name__}")

    def _void_unplaced_exits(self):
        """Once per process: an exit row that booked $ for an entry NinjaTrader never took (an older version booked the
        backtest's $: Zlarior's 06:12 SELL 7 on 2026-10-27, -$965.30 on the 50K eval, never filled) books $0 now (the old
        figure kept as pnl_void), one push. Never raises."""
        try:
            fixed = []
            for r in self.ledger:
                if r.get("side") != "exit" or r.get("void") or not float(r.get("pnl") or 0):
                    continue
                if self._entry_never_placed(r.get("entry_t")):
                    r["pnl_void"], r["pnl"], r["void"] = r.get("pnl"), 0.0, "not placed"
                    fixed.append(r)
            if not fixed:
                return
            today = trading_day(self.clock())
            for r in fixed:                  # an earlier day's total is restored, not rebuilt from the ledger: take it off there
                d = trading_day(r["t"])
                if d != today and abs(self._eval_prev.get(d) or 0.0) > 0.005:       # 0 = the whole day already voided
                    self._eval_prev[d] = round(self._eval_prev[d] - float(r["pnl_void"]), 2)
            usd = sum(float(r["pnl_void"]) for r in fixed)
            txt = ", ".join(f"{_et(int(r['entry_t'])):%H:%M} ET {float(r['pnl_void']):+,.2f}" for r in fixed)
            self._log("risk", f"Voided {len(fixed)} booked exit(s) of entries NinjaTrader never took ({txt}): the eval ledger "
                              "is back to the real account")
            self._save_state()
            from . import push
            self._push_send(push.text_payload("PC", "risk", f"{self._push_account()}: fake P&L removed",
                                              f"{txt} was booked for an order NinjaTrader never took. Removed ({-usd:+,.2f}): "
                                              "the bot's balance and sizing are back to the real account.",
                                              key=f"void:{int(fixed[-1]['entry_t'])}", t=int(self.clock())))
        except Exception as e:
            self._note_error(f"void check failed: {e.__class__.__name__}: {e}")

    def _push_entry_failed(self, pos, qty, res, strategy=None):
        """One phone push when an entry order answered NOT OK (2026-10-27): "order NOT placed" + NinjaTrader's reason when
        it provably never went in, else "order NOT confirmed" (it may be open: check NinjaTrader)."""
        try:
            from . import push
            from .accounts import clean_text
            et_ = int(pos["entry_t"])
            err = clean_text(res.get("error") or "no OK from NinjaTrader", 200)
            what = (f"{strategy + ' ' if strategy else ''}{'LONG' if pos.get('dir') == 1 else 'SHORT'} {qty} MNQ at "
                    f"{_et(et_):%H:%M} ET")
            acct = self._push_account()
            from . import lifecycle as _lc
            if _lc.is_stood_down(self, "lit"):
                self._log("risk", f"{what} not placed ({err}): the account is stood down (engine/lifecycle.py pushed it)")
                return
            if self._entry_never_placed(et_):
                title, body = (f"{acct}: order NOT placed", f"{what} did not go in ({err}). Nothing is open, no money at risk; "
                                                            "the bot keeps looking for its next setup.")
            else:
                title, body = f"{acct}: order NOT confirmed", f"{what}: {err}. It may be open: check NinjaTrader."
            self._log("risk", f"{title}: {body}")
            self._push_send(push.text_payload("PC", "risk", title, body, key=f"entry_failed:{et_}", t=int(self.clock())))
        except Exception as e:
            self._log("warn", f"phone notification failed: {e.__class__.__name__}")

    def _push_outcome(self, tr, qty, sym):
        try:
            from . import push
            usd = float(tr.get("pnl") or 0) * qty / tr["qty"] if tr.get("qty") else float(tr.get("pnl") or 0)
            self._push_send(push.outcome_payload(self._push_account(), "LONG" if tr.get("dir") == 1 else "SHORT", tr.get("exit_reason"),
                                                 usd, tr["entry_t"], tr.get("exit_t"), src="pc", R=tr.get("pnl_r"), qty=qty,
                                                 entry=tr.get("entry"), exit_px=tr.get("exit_price")))   # day-notify2: "25,000 -> 25,150" (words only)
        except Exception as e:
            self._log("warn", f"phone notification failed: {e.__class__.__name__}")

    # ------------------------------------------------------------------ background loop
    def _loop(self, gen=None):
        gen = self._gen if gen is None else gen
        while not self.stop_flag.is_set() and gen == self._gen:
            try:
                self.poll_once()
                self.errors = 0
                self.health["consecutive_errors"] = 0
            except Exception as e:
                self.errors += 1
                self.health["consecutive_errors"] += 1
                self._note_error(f"poll failed: {e.__class__.__name__}: {e}")
                self.health["ok"] = False
                traceback.print_exc()
                self._safety_flat_fallback()
            try:
                wait = self._sleep_s()
            except Exception as e:                  # (2026-11-03) a failing wait computation must never end the poll loop
                wait = 30.0
                self._note_error(f"poll wait failed: {e.__class__.__name__}: {e}")
            self.stop_flag.wait(wait)

    def _safety_flat_fallback(self):
        """find-bot 2026-12-02: a poll that raises (no bars, a model error) skipped poll_once's clock-based SAFETY FLATTEN.
        Past the day's flat (+3 min, early closes too), a routed position still held is closed from the wall clock here,
        once (_flattened), exactly like that safety net (the NinjaTrader adapter's own flat time runs before the fetch too).
        Never raises."""
        try:
            et_ = self._open_routed
            if et_ is None or self.kill or not self.cfg or int(et_) in self._flattened:
                return
            now = int(self.clock())
            flat_mod = int(merge_params(self.cfg.get("params", {}))["flat_mod"])
            if not safety_flat_due(now, flat_mod, self._lit_all_hours()) or self._hand_waiting(et_, now):
                return
            sym = self.cfg.get("sym", "NQ")
            self._log("risk", f"SAFETY FLATTEN: {_et(now):%H:%M} ET is past the flat time and the poll is failing - flattening the "
                              f"routed position from {_et(int(et_)):%H:%M} ET from the clock")
            if self._open_src:
                self._second_flatten(int(et_), "TIME SAFETY", sym, now)
            else:
                self._flattened.add(int(et_))
                self._route({"sym": sym, "side": "exit", "qty": int(self._open_qty or 0) + self._adds_qty(int(et_)),
                             "reason": "TIME SAFETY", "entry_t": int(et_), **self._exit_pnl((self.state or {}).get("position"))})
                self._open_routed = None
            self._save_state()
        except Exception as e:
            try:
                self._note_error(f"safety flatten fallback failed: {e.__class__.__name__}: {e}")
            except Exception:
                pass

    def _sleep_s(self):
        """Seconds to the next poll: aligned to the minute (cfg poll_offsets, default 2 s and 32 s after each minute boundary,
        so a closed 1m bar is acted on ~2 s after it closes and exits get a mid-minute look). cfg poll_align false, or a
        poll_sec under 30 (test harnesses), keeps the plain poll_sec sleep. With NinjaTrader's 1m feed, a 1m bar not yet in
        the file at the 2 s poll (LE_BarFeed writes it on the first tick of the next minute) is re-polled the moment the file
        changes (up to 20 s after the boundary)."""
        ps = float(self.cfg.get("poll_sec", 60) or 60)
        if self.cfg.get("poll_align") is False or ps < 30:
            return ps
        now = float(self.clock())
        if self._catch_5m(now):
            return 0.0
        now = float(self.clock())               # red team: _catch_5m may have waited (to +40 s): the timer reads the clock again
        if self._await_nt_bar(now):
            return 0.0
        try:                                    # engine/fast_entry.py (ON since 2026-12-15): the minute's first poll on NinjaTrader's
            from . import fast_entry as _fe     # first tick instead of +2 s; None = not on / not that poll = today's wait
            if _fe.enabled(self.cfg):
                w = _fe.first_tick_wait(self._nt_feed, self.cfg.get("sym", "NQ"), now, self.cfg.get("poll_offsets") or (2.0, 32.0),
                                        clock=self.clock, sleep=self.stop_flag.wait, done=getattr(self, "_tick_b", None))
                if w is not None:
                    if w[0] == 0.0:
                        self._tick_b = w[1]     # this minute's first poll runs now: no second one at +2 s
                    return w[0]
        except Exception as e:
            self._note_error(f"poll on tick failed: {e.__class__.__name__}: {e}")
        return max(0.0, next_wake(now, self.cfg.get("poll_offsets") or (2.0, 32.0)) - now)

    CATCH_5M_BY_S = 40.0      # fix wave 12-22: a 5m open's bar landing by +40 s is checked at once (ATLAS's limit is 45 s)

    def _catch_5m(self, now, step=0.25):
        """fix wave 12-22 (the "late: this 5m open was first checked 62 s after it (max 45 s)" holds; docs/CHRONOS_FEED.md):
        the poll that ran at this 5m open did not have its 5m bar (LE_BarFeed wrote it a moment after that poll read the files)
        and that poll ran long, so the timer's next slot was +62 s. Now, ONCE per 5m open, poll again at once when NinjaTrader's
        5m file changed after that poll started (the bar landed during it); else, when the timer's next poll would come after
        +40 s, wait for the file to change until +40 s (nothing else was due before +62 s) and poll the moment it does.
        A poll is a pure function of the bars: one more poll is never a second order (signals are deduped, fast_entry relies
        on the same). NinjaTrader feed only; no bars / no file / an error = the plain timer as before. Never raises."""
        try:
            b5 = self.health.get("bar_5m_behind")
            if self.cfg.get("data_source") != "ninjatrader" or not b5 or self._nt5_repoll == b5 or self._nt_feed is None:
                return False
            if now - b5 >= self.CATCH_5M_BY_S or now < b5:
                return False
            path = self._nt_feed.file_for(self.cfg.get("sym", "NQ"), 5)
            if not path:
                return False
            try:
                m0 = os.stat(path).st_mtime
            except OSError:
                return False
            w0 = self._poll_wall0
            if w0 is not None and m0 > float(w0):
                self._nt5_repoll = b5
                return True                              # written after the last poll began: the bar is there now
            nw = next_wake(now, self.cfg.get("poll_offsets") or (2.0, 32.0))
            if nw - b5 <= self.CATCH_5M_BY_S:
                return False                             # the timer's own next poll is in time (the +32 s one)
            self._nt5_repoll = b5
            t_end = time.time() + max(0.0, b5 + self.CATCH_5M_BY_S - now)
            while time.time() < t_end and not self.stop_flag.is_set():
                if self.stop_flag.wait(step):
                    return False
                try:
                    if os.stat(path).st_mtime != m0:
                        return True
                except OSError:
                    return False
            return False
        except Exception as e:
            self._note_error(f"5m catch-up failed: {e.__class__.__name__}: {e}")
            return False

    def _await_nt_bar(self, now, limit_s=20.0, step=0.25):
        """True (poll again now) once NinjaTrader's 1m file changed after the poll found the minute's bar missing."""
        boundary = int(now // 60 * 60)
        if self.cfg.get("data_source") != "ninjatrader" or not self.health.get("bar_1m_behind") or self._nt_repoll == boundary \
                or now - boundary >= limit_s or self._nt_feed is None:
            return False
        self._nt_repoll = boundary
        path = self._nt_feed.file_for(self.cfg.get("sym", "NQ"), 1)
        if not path:
            return False
        try:
            m0 = os.stat(path).st_mtime_ns
        except OSError:
            return False
        w0 = getattr(self, "_poll_wall0", None)          # fix wave 12-22: the bar landed DURING the poll (after it read the file):
        if w0 is not None and m0 > int(float(w0) * 1e9):  # no further change will come, so the 20 s watch below ran out
            return True                                   # (docs/CHRONOS_FEED.md gap 2): poll again now, once per minute
        t_end = time.time() + max(0.0, limit_s - (now - boundary))
        while time.time() < t_end and not self.stop_flag.is_set():
            self.stop_flag.wait(step)
            try:
                if os.stat(path).st_mtime_ns != m0:
                    return True
            except OSError:
                return False
        return False

    def snapshot(self):
        cfg = {k: v for k, v in self.cfg.items() if k not in ("webhook_url", "confirm")}   # never the typed phrase
        if isinstance(cfg.get("accounts"), list):    # no per-account phrase in the API answer
            cfg["accounts"] = [{k: v for k, v in a.items() if k != "confirm"} if isinstance(a, dict) else a for a in cfg["accounts"]]
        return {"running": self.running, "cfg": cfg,
                "state": self.state, "log": list(self.log)[:200], "ledger": self.ledger[-100:],
                "last_poll": self.last_poll, "started_at": self.started_at, "errors": self.errors,
                "health": dict(self.health), "kill": self.kill,
                "day_pnl_routed": self.day_pnl_routed() if self.cfg else 0.0,
                "trades_today": self.trades_today() if self.cfg else 0,
                "bars": self.bars_tail}


BOT = LiveBot()
