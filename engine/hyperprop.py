"""Hyperprop execution adapter (Plan B for the 2 MFFU Rapid EOD 25K evals bought on Hyperprop, day-hyperprop 2026-12-03).

Why: NinjaTrader 8 cannot reach a Hyperprop account (research/hyperprop-2026-12-03/RESULT.md on branch research-hyperprop).
Hyperprop gives every trader a free personal API key (docs.hyperprop.com/guides/personal-api-keys): orders with a
server-side TP/SL bracket, move the stop, close, flatten, lockout, positions, orders, fills, a WebSocket. This adapter
speaks that API with the SAME surface the bot uses on engine/ninjatrader.NinjaTraderAdapter (send / place_bracket /
add_to_position / modify_stop / flatten / kill / tick / legs + OPEN_STATUSES / state save + restore / position_for /
read_order / has_open_bracket / add_fills / cancel_entry / cancel_all / status / startup_problems / order_problem), so the
lanes (engine/multi_account, engine/rapid's ATLAS lane) and every guard around them run unchanged.

OFF by default. Only a Rapid slot whose local block (data/rapid*.json, gitignored) says "broker": "hyperprop" routes here,
and only when the bot itself runs live-routing (adapter ninjatrader); everything else is exactly today's bot. Never
auto-armed: the block is added DISARMED and is armed only by the owner's START phrase like every other account.

Safety, in this order (PAPER first: nothing here ever places an order on its own):
  * live gate: the lane must be armed AND carry the exact live phrase typed at START AND NINJATRADER_LIVE=1 (the PC's existing
    live lock) AND the account must be on the Hyperprop allowlist (written by `--add`, local) AND a key file must exist.
  * the key is the OWNER's (Settings > API keys > Personal Keys, "Read and write"), pasted once with tools/bat/HYPERPROP_KEY.bat
    into ONE file OUTSIDE the bot folder (%LOCALAPPDATA%\\Olympus\\hyperprop_key.txt); never in the repo, never logged, never
    sent anywhere but api.hyperprop.com. Every error text is scrubbed (redact()).
  * session tokens last 15 min: refreshed 2 min before expiry; a 401 refreshes once and retries; failures back off (2..60 s).
  * entry = ONE request: a MARKET order with stop_loss + take_profit (the server arms the OCO bracket on the first fill, grows it
    with later fills; docs "Partial fills"). client_order_id + Idempotency-Key = our entry id: a retry within the server's
    60 s window can never double the entry; after that window a lost request is NEVER re-sent, only searched for.
  * verify: after the fill the stop must be seen WORKING at the bot's price; else position-level set-bracket once; still
    no stop -> flatten at once + alert (never hold without a stop).
  * fail CLOSED: positions / orders unreadable (network, 5xx, 429, a stale snapshot) = no entry, and a position this adapter
    cannot see is never read as flat (position_for returns side "UNKNOWN").
  * flatten / kill always name THIS account (`/trade/flatten` without account_ids would flatten EVERY account: refused in
    code). kill also sets a trading_day self-lockout (hp_kill_lockout, default on).
  * WebSocket (optional, `websockets` from requirements.txt): only a wake-up and a drop detector; REST is the truth and is
    re-read every tick and after every drop (reconnect with backoff).

  python -X utf8 -m engine.hyperprop --key-setup         paste the key (hidden), saved outside the bot folder (tools/bat/HYPERPROP_KEY.bat)
  python -X utf8 -m engine.hyperprop --status            key set? which Rapid slots route to Hyperprop (no secrets printed)
  python -X utf8 -m engine.hyperprop --use "<Name>" [--account-id <uuid>]   route that Rapid slot to Hyperprop (DISARMED)
  python -X utf8 -m engine.hyperprop --unuse "<Name>"    back to NinjaTrader
  python -X utf8 -m engine.hyperprop --check             read-only: key -> session -> accounts -> positions (no order)
Tests: python -X utf8 -m tests.test_hyperprop_adapter (fake Hyperprop server: tests/fakes/hyperprop_fake.py).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
import weakref
from collections import deque

from . import ninjatrader as NT
from .ninjatrader import OPEN_STATUSES, _et, _nonce, _trading_day, write_json_atomic
from .tradovate import LIVE_PHRASE, MAX_MICROS_HARD, TICK, front_month

ROOT = NT.ROOT
BASE = "https://api.hyperprop.com/trade"
WS_URL = "wss://api.hyperprop.com/trade/ws"
KEY_FILE_ENV, KEY_OFF_ENV = "OLYMPUS_HP_KEY_FILE", "OLYMPUS_HP_KEY_OFF"
ALLOW_PATH = os.path.join(ROOT, "data", "hp_accounts_allow.json")   # gitignored (data/): Names the owner added with --use
LIVE_ENV = NT.LIVE_ENV                                             # the PC's existing live lock (NINJATRADER_LIVE=1)
TOKEN_EARLY_S = 120          # refresh the 15-min session this long before it ends
IDEM_WINDOW_S = 50           # the server dedups a submit for 60 s: retries only inside this, never after
SNAP_STALE_S = 90            # an older positions/orders snapshot is not used for an entry (fail closed)
KEY_RE = re.compile(r"^hpp_\S{8,250}$")          # the docs show only the hpp_ prefix: any non-space characters after it
_SECRET_RE = re.compile(r"(hpp_\S{4,}|eyJ[A-Za-z0-9_\-]{6,}\.[A-Za-z0-9_\-\.]*|(?i:bearer)\s+[A-Za-z0-9_\-\.=]{8,})")
UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
_UUID_ANY = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-([0-9a-fA-F]{8})([0-9a-fA-F]{4})")
_LIVE_SECRETS: set = set()   # the key / tokens this process holds: scrubbed by VALUE too (whatever their shape)
READ_TIMEOUT_S = 3.0         # polls + the hedge check: a hanging Hyperprop never holds the bot's loop for long
BREAKER_S = 45.0             # after a failed read: no network for this long, reads answer None at once (fail closed)
UNVERIFIED_FLAT_S = 120.0    # a filled trade whose stop could not be confirmed for this long while unreadable: flatten
ADOPT_WINDOW_S = 300.0       # an order executed later than this after our send is never taken as our entry (a hand trade)
_ALL = weakref.WeakSet()     # every adapter of this process: lanes on ONE Hyperprop account never claim each other's orders
KEY_SHOWN = "%LOCALAPPDATA%\\Olympus\\hyperprop_key.txt"

# =============================================================================================== THE ONE MAPPING TABLE
# Everything Hyperprop-specific the adapter relies on. Source: docs.hyperprop.com (Trade API OpenAPI pages, read 2026-12-03).
# "V" = written in the docs. "UNVERIFIED" = not documented (or the docs contradict each other): the adapter accepts every
# plausible shape and FAILS CLOSED when none matches. Check each UNVERIFIED line on the first paper / SIM day
# (python -m engine.hyperprop --check prints what the live API really returns, never the key).
API = {
    "session":    ("POST", "/api-keys/session"),          # V  {"api_key"} -> {"access_token", "expires_in": 900, "account_ids"}
    "accounts":   ("GET", "/accounts"),                   # V  data = [accounts]
    "order":      ("POST", "/order"),                     # V  OrderRequest -> {"accepted", "command_id", "status"}
    "command":    ("GET", "/commands/{id}"),              # V  status queued -> succeeded | failed (+ "error")
    "modify":     ("POST", "/order/modify"),              # V  {"account_id", "order_id", "price" | "quantity"}
    "cancel":     ("POST", "/order/cancel"),              # V  {"account_id", "order_id"}
    "set_bracket": ("POST", "/position/set-bracket"),     # V  {"account_id", "contract", "stop_loss", "take_profit"} (null = keep)
    "close":      ("POST", "/position/close"),            # V  {"account_id", "contract"[, "quantity"]}
    "flatten":    ("POST", "/flatten"),                   # V  {"account_ids": [...]}; WITHOUT account_ids = EVERY account
    "lockout":    ("POST", "/account/lockout"),           # V  {"account_id", "mode": "trading_day", "reason"}
    "positions":  ("GET", "/positions?account_id={acct}"),  # V (quickstart example). Filtered again client-side
    "orders":     ("GET", "/orders"),                     # V  working + finished within ~1 h
}
F = {
    # request fields (V)
    "client_id": "client_order_id", "idem_header": "Idempotency-Key", "stop_loss": "stop_loss", "take_profit": "take_profit",
    "bracket_intent": "bracket_intent",
    # response envelope (V): {"success", "data", "error", "code"}
    # positions: data.positions (V, page text) OR data = [..] (V, code sample): both accepted -> UNVERIFIED which one
    "pos_qty": "quantity",            # V  signed: + long, - short
    "pos_avg": "avg_entry_price",     # V
    "pos_contract": "contract",       # V
    "pos_account": "account_id",      # V
    "pos_updated": "updated_at",      # V
    # orders (V: id, account_id, contract, side, order_type, quantity, filled_quantity, filled_price, stop_price, limit_price,
    # status, reject_reason, processed_at, bracket_type "stop_loss"/"take_profit")
    "ord_client_id": "client_order_id",   # UNVERIFIED: not listed on the order object; fallback = the exact-match rule below
    "ord_parent": "parent_order_id",      # UNVERIFIED: the child -> entry link; fallback = one working stop child on the contract
    "ord_bracket": "bracket_type",        # V  (attach-bracket example)
    "ord_account": "account_id",          # V on the order object; a row WITHOUT it = unscoped -> no entry, stop unprovable (D3)
    "submit_order_id": ("order", "id"),   # UNVERIFIED: a code sample reads data.order.id; the schema has only command_id
    "cmd_order_id": "order_id",           # UNVERIFIED: the command status example shows no order id
    # WebSocket: message "type" Welcome / OrderSubmitted / OrderFilled / OrderCancelled / PositionUpdate / AccountUpdate /
    # RuleViolation (V); payload keys "order" / "trade" / "position" (code sample) -> UNVERIFIED; only used as a wake-up
    "ws_type": "type",
    # account list: id (V); a display name field: "name" / "nickname" / "label" -> UNVERIFIED (only used by --use without an id)
}
STATUS = {"pending": "SUBMITTED", "pending_submit": "SUBMITTED", "new": "ACCEPTED", "working": "WORKING",   # V (order history)
          "pending_cancel": "CANCELPENDING", "cancel_requested": "CANCELPENDING", "pending_replace": "CHANGEPENDING",
          "replace_requested": "CHANGEPENDING", "replacing": "CHANGEPENDING", "partially_filled": "PARTFILLED",
          "fill_partial": "PARTFILLED", "filled": "FILLED", "fill_final": "FILLED", "cancelled": "CANCELLED",
          "canceled": "CANCELLED", "rejected": "REJECTED", "expired": "CANCELLED"}
LIVE = {"SUBMITTED", "ACCEPTED", "WORKING", "CANCELPENDING", "CHANGEPENDING", "PARTFILLED"}
DEAD = {"CANCELLED", "REJECTED"}
MONTH_CODE = {3: "H", 6: "M", 9: "U", 12: "Z"}


# ================================================================================================ key file (owner's, local)
def key_path(env=None) -> str:
    env = os.environ if env is None else env
    p = env.get(KEY_FILE_ENV)
    if p:
        return os.path.abspath(os.path.expanduser(p))
    if os.name == "nt" or env.get("LOCALAPPDATA"):
        base = env.get("LOCALAPPDATA") or ""
        if not os.path.isabs(base):
            base = os.path.join(os.path.expanduser("~"), "AppData", "Local")
        return os.path.join(base, "Olympus", "hyperprop_key.txt")
    return os.path.join(os.path.expanduser("~"), ".config", "olympus", "hyperprop_key")


def _inside_repo(path: str) -> bool:
    try:
        a, r = os.path.normcase(os.path.realpath(path)), os.path.normcase(os.path.realpath(ROOT))
        return a == r or a.startswith(r + os.sep)
    except Exception:
        return True


def load_key(env=None) -> str | None:
    """The personal key, or None (none saved, off, malformed, or a file inside the bot folder). Never raises, never logs."""
    env = os.environ if env is None else env
    try:
        if env.get(KEY_OFF_ENV) == "1":
            return None
        p = key_path(env)
        if _inside_repo(p):
            return None
        with open(p, encoding="utf-8") as fh:
            k = fh.read().strip()
        if KEY_RE.match(k):
            _LIVE_SECRETS.add(k)
            return k
        return None
    except Exception:
        return None


def save_key(key: str, env=None) -> str:
    k = str(key or "").strip()
    if not KEY_RE.match(k):
        raise ValueError("that is not a Hyperprop personal key (it starts with hpp_)")
    p = key_path(env)
    if _inside_repo(p):
        raise ValueError("the key file must be outside the bot folder")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)      # owner-only from the first byte
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(k)
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return p


def redact(text) -> str:
    """Any key / token / bearer value -> [secret] (by pattern AND by the values this process holds); any UUID (account /
    order ids) -> ..<last 4>. Every text this module logs, alerts, saves or returns goes through it."""
    t = str(text or "")
    for v in list(_LIVE_SECRETS):
        if v and len(v) >= 8:
            t = t.replace(v, "[secret]")
    t = _SECRET_RE.sub("[secret]", t)
    return _UUID_ANY.sub(lambda m: ".." + m.group(2), t)


def mask_name(name) -> str:
    n = str(name or "")
    return ".." + n[-4:] if len(n) > 4 else n


# ================================================================================================ allowlist + contracts
def allowed(path: str | None = None) -> set:
    try:
        with open(path or ALLOW_PATH, encoding="utf-8") as fh:
            return {str(x) for x in (json.load(fh) or {}).get("accounts") or []}
    except Exception:
        return set()


def allow(name: str, path: str | None = None, remove: bool = False) -> list:
    p = path or ALLOW_PATH
    cur = allowed(p)
    cur = (cur - {name}) if remove else (cur | {name})
    os.makedirs(os.path.dirname(p), exist_ok=True)
    write_json_atomic(p, {"accounts": sorted(cur)})
    return sorted(cur)


def hp_contract(nt_inst: str) -> str | None:
    """'MNQ 12-26' -> 'MNQZ6' (Hyperprop's symbol style, V: "MNQU6" in the docs); None when it is not a quarterly name."""
    k = NT.inst_key(nt_inst)
    if not k or k[1] not in MONTH_CODE:
        return None
    return f"{k[0]}{MONTH_CODE[k[1]]}{k[2] % 10}"


def nt_name(contract: str, today: dt.date | None = None) -> str | None:
    """'MNQZ6' -> 'MNQ 12-26' (the decade nearest today), so positions read like NinjaTrader's for every existing guard."""
    m = re.match(r"^([A-Z0-9]+?)([FGHJKMNQUVXZ])(\d{1,2})$", str(contract or "").upper())
    if not m:
        return None
    mon = "FGHJKMNQUVXZ".index(m.group(2)) + 1
    today = today or dt.date.today()
    y = int(m.group(3))
    if y < 10:
        y = today.year - today.year % 10 + y
        if y < today.year - 1:
            y += 10
    else:
        y += 2000
    return f"{m.group(1)} {mon:02d}-{y % 100:02d}"


def _num(x, d=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


def _ts(s) -> float | None:
    try:
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


# ================================================================================================ transport
class ApiError(Exception):
    def __init__(self, status, code, text, retryable=False):
        super().__init__(redact(f"{status} {code or ''} {text or ''}".strip()))
        self.status, self.code, self.retryable = status, code, retryable


def urllib_http(method, url, body=None, headers=None, timeout=10.0):
    """The real transport: (status, parsed json or None). Network errors raise OSError."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=dict(headers or {}))
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        try:
            raw = e.read()
            return e.code, (json.loads(raw) if raw else None)
        except Exception:
            return e.code, None


class Stream:
    """The optional WebSocket: a background reader that only counts events and drops. REST stays the truth."""

    def __init__(self, url_fn, connect=None):
        self.url_fn, self.connect = url_fn, connect
        self.events = deque(maxlen=500)
        self.drops = 0
        self.connected = False
        self._stop = False
        self._t = None

    def start(self):
        if self.connect is None:
            try:
                from websockets.sync.client import connect           # requirements.txt: websockets
                self.connect = connect
            except Exception:
                return self                                          # no library: REST only (still complete)
        self._t = threading.Thread(target=self._run, name="hyperprop-ws", daemon=True)
        self._t.start()
        return self

    def _run(self):
        back = 2.0
        while not self._stop:
            try:
                with self.connect(self.url_fn(), open_timeout=10) as ws:
                    self.connected, back = True, 2.0
                    while not self._stop:
                        try:
                            msg = ws.recv(timeout=30)
                        except TimeoutError:
                            ws.send(json.dumps({"action": "ping"}))
                            continue
                        try:
                            self.events.append(json.loads(msg))
                        except Exception:
                            continue
            except Exception:
                pass
            if self.connected:
                self.drops += 1
            self.connected = False
            if self._stop:
                break
            time.sleep(back)
            back = min(60.0, back * 2)

    def stop(self):
        self._stop = True


# ================================================================================================ the adapter
class HyperpropAdapter:
    name = "hyperprop"
    loop_tick = True
    route_stop_moves = True
    route_all_exits = True
    route_adds = True
    kill_flattens_all = True
    reports_fills = True

    # the existing guards, unchanged: the NinjaTrader adapter's own code runs on this object
    _gate = NT.NinjaTraderAdapter._gate              # disabled / kill / BOT.kill / throttle / session hours / CME holiday
    _flat_today = NT.NinjaTraderAdapter._flat_today  # flat time incl. CME early close
    _split = NT.NinjaTraderAdapter._split            # qty caps (max_micros, MAX_MICROS_HARD, 4 minis)
    _unsign = NT.NinjaTraderAdapter._unsign
    _total = staticmethod(NT.NinjaTraderAdapter._total)
    add_fills = NT.NinjaTraderAdapter.add_fills
    has_open_bracket = NT.NinjaTraderAdapter.has_open_bracket
    _push = NT.NinjaTraderAdapter._push
    _push_account = NT.NinjaTraderAdapter._push_account
    _push_fill = NT.NinjaTraderAdapter._push_fill
    _push_exit = NT.NinjaTraderAdapter._push_exit
    CLOSE_RETRY_S = 30
    SAVE_EVERY_S = 600

    def __init__(self, cfg: dict | None = None, readonly: bool = False, clock=None, http=None, stream=None, env=None):
        cfg = dict(cfg or {})
        self.cfg, self.readonly = cfg, readonly
        p = cfg.get("params") or {}
        self.sym = cfg.get("sym", "NQ")
        self.flat_mod = int(p.get("flat_mod", 955))
        self.session_from = NT._session_from(cfg)
        self.all_hours = NT._all_hours(cfg)
        self.max_micros = min(MAX_MICROS_HARD, int(p.get("max_micros", cfg.get("max_micros", MAX_MICROS_HARD))))
        self.contract_mode = "micro"                   # micros only on Hyperprop (a 25K tops out at 20 micros)
        self.account = str(cfg.get("nt_account") or "").strip()          # the Rapid slot's Name (label used by every lane)
        self.hp_id = str(cfg.get("hp_account_id") or (self.account if UUID_RE.match(self.account) else "")).strip()
        self.folder = None                             # no NinjaTrader folder (nt_reject_text / hand_hedge read None)
        self.env_vars = os.environ if env is None else env
        self.base = str(cfg.get("hp_base") or BASE).rstrip("/")
        self._http = http or urllib_http
        self.clock = clock or time.time
        self._sleep = time.sleep
        self._alert_fn = None
        self.push_as = None
        self.lock = threading.RLock()
        self.trace = deque(maxlen=300)
        self.legs: list = []
        self.withdrawn: list = []
        self.watch: list = []
        self.history = deque(maxlen=20)
        self.order_problem = None
        self.last_error = None
        self.killed = False
        self.nt_reset = None
        self.state_problem = None
        self.unparsed: dict = {}
        self.entries_day = {"day": None, "n": 0}
        self.max_entries_day = int(cfg.get("nt_max_entries_day", NT.MAX_ENTRIES_DAY))
        self.fill_wait = float(cfg.get("hp_fill_wait_s", 6.0))
        self.verify_wait = float(cfg.get("hp_verify_wait_s", 4.0))
        self.pending_timeout = float(cfg.get("hp_pending_timeout_s", 45.0))
        self.state_path = cfg.get("nt_state_path") or os.path.join(ROOT, "data", "hyperprop_state.json")
        self.throttle = None
        self.sim = False
        self.env = "live"
        self._tok = None                               # {"token", "exp", "ids"}
        self._tok_fail = {"n": 0, "next": 0.0}
        self.snap = None                               # {"t", "pos": {contract: {...}}, "orders": {id: {...}}}
        self.snap_err = None
        self._outside_flat: dict = {}
        self._flat_tries: dict = {}
        self._stream = stream
        self._ws_drops_seen = 0
        self.disabled = self._live_gate()
        self._restore()
        _ALL.add(self)
        if self._stream is None and not readonly and not self.disabled and cfg.get("hp_ws", True) is not False:
            self._stream = Stream(self._ws_url)
            self._stream.start()
        self._log("system", f"Hyperprop adapter: account {self.account} ({'LIVE ACCOUNT' if not self.disabled else 'DISABLED: ' + self.disabled})"
                            + (f", restored {len(self.legs)} open bracket(s)" if self.legs else ""))

    # ------------------------------------------------------------------ plumbing
    def _live_gate(self):
        if not self.account or any(c in self.account for c in ";\r\n|"):
            return "account name missing or invalid"
        if not self.cfg.get("armed"):
            return f"Hyperprop account {self.account} refused: start config is not armed"
        if (self.cfg.get("confirm") or "").strip() != LIVE_PHRASE:
            return f"Hyperprop account {self.account} refused: confirm phrase missing (type exactly '{LIVE_PHRASE}')"
        if self.env_vars.get(LIVE_ENV, "") != "1":
            return f"Hyperprop account {self.account} refused: start the server with {LIVE_ENV}=1"
        if self.account not in allowed(self.cfg.get("hp_allow_path")):
            return f"Hyperprop account {self.account} refused: not added (python -X utf8 -m engine.hyperprop --use \"{self.account}\")"
        if not self.hp_id:
            return f"Hyperprop account {self.account} refused: no Hyperprop account id (python -X utf8 -m engine.hyperprop --use ... --account-id <id>)"
        if self.cfg.get("hp_key_fn") is None and load_key(self.env_vars) is None:
            return "Hyperprop key not set (tools/bat/HYPERPROP_KEY.bat)"
        return None

    def release_lock(self):
        try:
            if self._stream is not None:
                self._stream.stop()
        except Exception:
            pass

    def _log(self, kind, text, **kw):
        text = redact(text)
        self.trace.append({"t": int(self.clock()), "type": kind, "text": text, **kw})
        try:
            from .live import BOT
            BOT._log(kind, text, **kw)
        except Exception:
            print(f"[hyperprop] {kind}: {text}")

    def _alert(self, text):
        text = redact(text)
        if self.account and len(self.account) > 4:
            text = text.replace(self.account, mask_name(self.account))      # phone alerts: ..last4 only
        try:
            if self._alert_fn is not None:
                self._alert_fn(text)
                return
            from .live import BOT
            BOT._alert("⚠️ Hyperprop: " + text, "guard")
        except Exception:
            pass

    def _note_problem(self, text):
        """The last order problem for the status post: the account Name / id, any UUID and long digit runs masked."""
        try:
            t = re.sub(r"\s+", " ", redact(text)).strip()
            for v in (self.account, self.hp_id):
                if v:
                    t = t.replace(str(v), "<account>")
            self.order_problem = {"t": int(self.clock()), "text": re.sub(r"\d{6,}", "#", t)[:160]}
        except Exception:
            pass

    def _risk(self, text, alert=False):
        self.last_error = redact(text)
        self._log("risk", "Hyperprop: " + text)
        if alert:
            self._alert(text)

    def _wait(self, cond, timeout, step=0.25) -> bool:
        for _ in range(max(1, int(timeout / step))):
            try:
                if cond():
                    return True
            except Exception:
                pass
            self._sleep(step)
        try:
            return bool(cond())
        except Exception:
            return False

    def _instruments(self) -> dict:
        root = str(self.cfg.get("nt_root") or "MNQ")
        today = dt.datetime.fromtimestamp(self.clock(), NT.ET).date()
        return {"micro": self.cfg.get("nt_instrument") or NT.nt_instrument(root, today)}

    def _our_instruments(self) -> list:
        return [self._instruments()["micro"]]

    def _contract(self, inst: str) -> str:
        c = hp_contract(inst)
        if not c:
            raise ApiError(0, "CONTRACT", f"no Hyperprop symbol for {inst}")
        return c

    # ------------------------------------------------------------------ session (15-min token)
    def _ws_url(self) -> str:
        return f"{WS_URL}?token={self._token()}&account_id={self.hp_id}"

    def _key(self):
        fn = self.cfg.get("hp_key_fn")
        return fn() if callable(fn) else load_key(self.env_vars)

    def _token(self, force=False, timeout=None) -> str:
        now = float(self.clock())
        t = self._tok
        if t and not force and now < t["exp"] - TOKEN_EARLY_S:
            return t["token"]
        if now < self._tok_fail["next"]:
            raise ApiError(0, "SESSION_BACKOFF", "Hyperprop session refused recently: waiting before the next try", True)
        key = self._key()
        if not key:
            raise ApiError(0, "NO_KEY", "Hyperprop key not set")
        for _i in range(2):                              # one retry on a network / server error
            st, js = self._raw("POST", API["session"][1], {"api_key": key}, auth=False, timeout=timeout)
            if not (st == 0 or st >= 500) or timeout is not None:
                break                                    # a read path (short timeout) never retries the session
            self._sleep(0.5)
        data = (js or {}).get("data") if isinstance(js, dict) and "data" in js else js
        if st != 200 or not isinstance(data, dict) or not data.get("access_token"):
            n = self._tok_fail["n"] + 1
            self._tok_fail = {"n": n, "next": now + min(60.0, 2.0 ** n)}
            raise ApiError(st, (js or {}).get("code") if isinstance(js, dict) else None, "session refused", st in (0, 429) or st >= 500)
        self._tok_fail = {"n": 0, "next": 0.0}
        ids = data.get("account_ids") or []
        self._tok = {"token": data["access_token"], "exp": now + float(data.get("expires_in") or 900), "ids": list(ids)}
        _LIVE_SECRETS.add(str(data["access_token"]))
        if data.get("scope") == "read":
            self._risk("the Hyperprop key is READ ONLY: orders will be refused (make a 'Read and write' key)", alert=True)
        if ids and self.hp_id and self.hp_id not in ids:
            self._risk(f"the Hyperprop key does not reach account {self.account} (not in its account list)", alert=True)
        return self._tok["token"]

    def _raw(self, method, path, body=None, auth=True, idem=None, timeout=None):
        url = self.base + path
        h = {"Accept": "application/json"}
        if auth:
            try:
                h["Authorization"] = "Bearer " + self._token(timeout=timeout)
            except ApiError as e:
                return (e.status or 0), {"code": e.code or "SESSION", "error": str(e)}
        if idem:
            h[F["idem_header"]] = idem
        try:
            st, js = self._http(method, url, body, h, float(timeout or self.cfg.get("hp_timeout_s", 10.0)))
        except Exception as e:                       # network: timeout / reset / DNS
            return 0, {"code": "NETWORK", "error": redact(f"{e.__class__.__name__}: {e}")}
        return int(st or 0), js

    def _call(self, name, body=None, idem=None, fmt=None, tries=1, timeout=None):
        """One API call -> data. 401 = token refreshed once and retried; 0 / 5xx / 429 retried up to `tries` (same idempotency
        key). Raises ApiError (retryable flag set) on anything else."""
        method, path = API[name]
        path = path.format(**(fmt or {}))
        if name == "flatten" and not ((body or {}).get("account_ids")):
            raise ApiError(0, "REFUSED", "flatten without account_ids would close EVERY account: refused")
        last = None
        refreshed = False
        for i in range(max(1, tries)):
            st, js = self._raw(method, path, body, idem=idem, timeout=timeout)
            if st == 401 and not refreshed:
                refreshed = True
                self._tok = None
                st, js = self._raw(method, path, body, idem=idem, timeout=timeout)
            env = js if isinstance(js, dict) else {}
            if 200 <= st < 300 and env.get("success", True) is not False:
                return env.get("data") if "data" in env else js
            code = env.get("code")
            last = ApiError(st, code, env.get("error"), st == 0 or st >= 500 or st == 429 or code == "IDEMPOTENCY_KEY_IN_PROGRESS")
            if not last.retryable:
                raise last
            if i + 1 < tries:
                self._sleep(min(2.0, 0.25 * (2 ** i)))
        raise last

    # ------------------------------------------------------------------ reading the account (REST = the truth)
    def _snapshot(self, force=False):
        """{"t", "pos", "orders"} or None (unreadable: the caller fails closed). Re-read when older than 1 s or force."""
        now = float(self.clock())
        if self.snap and not force and now - self.snap["t"] < 1.0:
            return self.snap
        if now < float(getattr(self, "_cb_until", 0) or 0):
            return None                                # circuit breaker: a failed read recently, no network (fail closed)
        to = float(self.cfg.get("hp_read_timeout_s", READ_TIMEOUT_S))
        try:
            pd = self._call("positions", fmt={"acct": self.hp_id}, timeout=to)
            od = self._call("orders", timeout=to)
        except ApiError as e:
            self.snap_err = {"t": now, "text": str(e)}
            self.snap = None                           # never reuse an older read after a failed one (fail closed)
            self._cb_until = now + float(self.cfg.get("hp_breaker_s", BREAKER_S))
            return None
        rows = pd.get("positions") if isinstance(pd, dict) else pd          # UNVERIFIED envelope: both shapes
        orows = od.get("orders") if isinstance(od, dict) else od
        if not isinstance(rows, list) or not isinstance(orows, list):
            self.snap_err = {"t": now, "text": "positions / orders in an unknown shape"}
            self.snap = None
            return None
        pos = {}
        unscoped = False                                 # a row with no account id: whose it is cannot be told (fail closed)
        for r in rows:
            if not isinstance(r, dict):
                continue
            if not r.get(F["pos_account"]):
                unscoped = True
                continue
            if str(r.get(F["pos_account"])) != self.hp_id:
                continue
            q = int(_num(r.get(F["pos_qty"]), 0) or 0)
            if q:
                pos[str(r.get(F["pos_contract"]))] = {"qty": q, "avg": _num(r.get(F["pos_avg"])), "updated": _ts(r.get(F["pos_updated"]))}
        orders = {}
        for o in orows:
            if not isinstance(o, dict) or not o.get("id"):
                continue
            if not o.get("account_id"):
                unscoped = True                          # never counted as ours (another Rapid's stop must never "protect" us)
                continue
            if str(o.get("account_id")) == self.hp_id:
                orders[str(o["id"])] = o
        self.snap = {"t": now, "pos": pos, "orders": orders, "unscoped": unscoped}
        self.snap_err = None
        self._cb_until = 0
        return self.snap

    def _fresh(self) -> bool:
        return bool(self.snap) and float(self.clock()) - self.snap["t"] <= SNAP_STALE_S

    def positions(self) -> dict:
        s = self._snapshot()
        if s is None:
            return {"ok": False, "account": self.account, "positions": [], "error": (self.snap_err or {}).get("text")}
        out = []
        for c, p in s["pos"].items():
            out.append({"instrument": nt_name(c) or c, "side": "LONG" if p["qty"] > 0 else "SHORT", "qty": abs(p["qty"]),
                        "avg": p["avg"], "mtime": p["updated"], "contract": c})
        return {"ok": True, "account": self.account, "positions": out}

    def position_for(self, instrument: str):
        """NinjaTrader's shape. FLAT when the snapshot is fresh and shows none; side UNKNOWN (qty 1) when the account cannot be
        read: never read as flat (fail closed for entry_never_placed, the lanes' stale-open heal, the reconcile)."""
        s = self._snapshot()
        if s is None or not self._fresh():
            return {"instrument": instrument, "side": "UNKNOWN", "qty": 1, "avg": None, "mtime": None}
        c = hp_contract(instrument)
        p = s["pos"].get(c)
        if not p:
            return {"instrument": instrument, "side": "FLAT", "qty": 0, "avg": None, "mtime": s["t"]}
        return {"instrument": instrument, "side": "LONG" if p["qty"] > 0 else "SHORT", "qty": abs(p["qty"]), "avg": p["avg"],
                "mtime": p["updated"] or s["t"]}

    def read_order(self, order_id: str, listing=None):
        """{"state" (NinjaTrader's names), "filled", "avg"} of one Hyperprop order id from the last snapshot; None unknown."""
        s = self.snap or {}
        o = (s.get("orders") or {}).get(str(order_id or ""))
        if not o:
            return None
        st = STATUS.get(str(o.get("status") or "").lower(), "UNKNOWN")
        return {"state": st, "filled": int(_num(o.get("filled_quantity"), 0) or 0), "avg": _num(o.get("filled_price")),
                "known": st != "UNKNOWN", "mtime": _ts(o.get("updated_at")) or _ts(o.get("processed_at"))}

    def _claimed(self) -> set:
        """Order ids any adapter of this process on the SAME Hyperprop account owns (the Rapid's LIT and ATLAS lanes)."""
        out = set()
        for ad in list(_ALL):
            if ad is not self and getattr(ad, "hp_id", None) == self.hp_id:
                out |= ad._own_ids()
        return out | self._own_ids()

    def _own_ids(self) -> set:
        out = set()
        for lg in list(self.legs) + list(self.history):
            for k in ("hp_entry", "stop_id", "target_id"):
                if lg.get(k):
                    out.add(lg[k])
            for a in lg.get("adds") or []:
                if a.get("hp_id"):
                    out.add(a["hp_id"])
        return out

    def _find_entry(self, lg, s):
        """Our entry order in the snapshot. 1) client_order_id (UNVERIFIED field) 2) the exact-match rule: this account, the
        contract, side, quantity, type market, no bracket_type, processed at/after we sent it, not claimed by another leg, and
        exactly ONE such order (two = ambiguous: never guess). Returns (order | None, ambiguous)."""
        c = hp_contract(lg["instrument"])
        if lg.get("hp_entry"):
            o = s["orders"].get(lg["hp_entry"])
            if o is None or self._is_entry(lg, o):
                return o, False
            self._risk(f"order {lg['hp_entry']} named as the entry of {lg['entry_id']} is not a {lg['side']} {lg['qty']} market order "
                       f"(bracket_type {o.get(F['ord_bracket'])}, type {o.get('order_type')}): ignored")
            lg["hp_entry"] = None
        for o in s["orders"].values():
            if o.get(F["ord_client_id"]) == lg["entry_id"] and self._is_entry(lg, o):
                return o, False
        claimed = self._claimed()
        cands = []
        for oid, o in s["orders"].items():
            if oid in claimed or o.get(F["ord_bracket"]) or str(o.get("contract")) != c:
                continue
            if str(o.get("side") or "").lower() != lg["side"].lower() or int(_num(o.get("quantity"), 0) or 0) != int(lg["qty"]):
                continue
            if str(o.get("order_type") or "market").lower() != "market":
                continue
            if o.get(F["ord_client_id"]) and o.get(F["ord_client_id"]) != lg["entry_id"]:
                continue                                 # Hyperprop echoes client ids: this one is someone else's
            t = _ts(o.get("processed_at")) or _ts(o.get("created_at"))
            sw = float(lg.get("sent_wall") or 0)
            if t is not None and not (sw - 120.0 <= t <= sw + ADOPT_WINDOW_S):   # clock skew tolerated; a later order is not ours
                continue
            cands.append(o)
        if len(cands) == 1:
            return cands[0], False
        return None, len(cands) > 1

    def _is_entry(self, lg, o) -> bool:
        """An order may be this leg's ENTRY only when it is a market order with no bracket_type on our contract, side and
        quantity (an UNVERIFIED id field pointing at a stop child must never make the stop look like the entry)."""
        return bool(o) and not o.get(F["ord_bracket"]) and str(o.get("order_type") or "market").lower() == "market" \
            and str(o.get("contract")) == hp_contract(lg["instrument"]) and str(o.get("side") or "").lower() == lg["side"].lower() \
            and int(_num(o.get("quantity"), 0) or 0) == int(lg["qty"])

    def _cancel_entry_order(self, lg, oid) -> bool:
        """Cancel the unfilled rest of OUR entry; refused for anything that is not provably that entry (a stop / target child
        is never cancelled here)."""
        o = (self.snap or {}).get("orders", {}).get(str(oid or ""))
        if o is None or not self._is_entry(lg, o):
            self._risk(f"cancel of {oid} refused: not provably the entry of {lg['entry_id']} (a protective order is never cancelled)")
            return False
        try:
            self._call("cancel", {"account_id": self.hp_id, "order_id": str(oid)}, idem=f"CX-{oid}", tries=2)
            return True
        except ApiError as e:
            self._risk(f"cancel of the entry rest failed ({e})")
            return False

    def _children(self, lg, s):
        """(stop order, target order) of this leg: by the parent link (UNVERIFIED field) or, failing that, the one working
        stop_loss / take_profit child on the contract (one position per account)."""
        c = hp_contract(lg["instrument"])
        stop = s["orders"].get(lg.get("stop_id") or "")
        tgt = s["orders"].get(lg.get("target_id") or "")
        kids = [o for o in s["orders"].values() if str(o.get("contract")) == c and o.get(F["ord_bracket"]) in ("stop_loss", "take_profit")]
        par = [o for o in kids if lg.get("hp_entry") and o.get(F["ord_parent"]) == lg["hp_entry"]]
        def pick(kind, cur):
            if cur is not None and STATUS.get(str(cur.get("status")).lower()) in LIVE:
                return cur
            for pool in (par, kids):     # the entry's own children first; a set-bracket's new ones may carry no parent link
                live = [o for o in pool if o.get(F["ord_bracket"]) == kind and STATUS.get(str(o.get("status")).lower()) in LIVE]
                if len(live) == 1:
                    return live[0]
                if len(live) > 1:
                    return cur                         # two working stops: never guess (the caller re-sets the bracket)
            return cur
        return pick("stop_loss", stop), pick("take_profit", tgt)

    # ------------------------------------------------------------------ orders
    def place_bracket(self, action: dict) -> dict:
        g = self._gate("entry")
        if g:
            return g
        sp = self._split(action)
        if not sp["ok"]:
            return sp
        if sp["minis"]:
            return {"ok": False, "error": "REFUSED: Hyperprop lane trades micros only"}
        if not action.get("stop") or not action.get("target"):
            return {"ok": False, "error": "REFUSED: a bracket needs stop and target"}
        side = "BUY" if action.get("side") == "buy" else "SELL"
        d = 1 if side == "BUY" else -1
        stop, target = NT._tick(action["stop"]), NT._tick(action["target"])
        ref = action.get("entry")
        if ref and not ((ref - stop) * d > 0 and (target - ref) * d > 0):
            return {"ok": False, "error": f"REFUSED: stop {stop} / target {target} on the wrong side of entry {ref} for a {side}"}
        if (target - stop) * d <= 0:
            return {"ok": False, "error": "REFUSED: target is not beyond the stop"}
        open_legs = [lg for lg in self.legs if lg["status"] in OPEN_STATUSES]
        if open_legs:
            return {"ok": False, "error": f"REFUSED: the bracket of the entry at {_et(open_legs[0]['entry_t']):%H:%M} ET is still open"}
        if self.state_problem:
            return {"ok": False, "error": "REFUSED: " + self.state_problem["text"]}
        day = _trading_day(self.clock())
        if self.entries_day.get("day") != day:
            self.entries_day = {"day": day, "n": 0}
        if self.entries_day["n"] >= self.max_entries_day:
            self._risk(f"{self.entries_day['n']} entries already sent on {self.account} today (hard cap {self.max_entries_day})", alert=True)
            return {"ok": False, "error": f"REFUSED: {self.max_entries_day} entries already sent today on {self.account} (hard cap)"}
        sig = int(action["entry_t"]) if action.get("entry_t") else None
        if sig is not None and sig in (self.entries_day.get("ts") or []):
            return {"ok": False, "error": f"REFUSED: the signal at {_et(sig):%H:%M} ET was already traded on {self.account} today "
                                          "(one entry per signal)"}
        inst = self._instruments()["micro"]
        try:
            contract = self._contract(inst)
        except ApiError as e:
            return {"ok": False, "error": "REFUSED: " + str(e)}
        # fail CLOSED: a fresh read of positions AND orders, or no entry
        s = self._snapshot(force=True)
        if s is None:
            self._risk(f"positions / orders unreadable ({(self.snap_err or {}).get('text')}): entry not sent")
            return {"ok": False, "error": "REFUSED: Hyperprop positions / orders unreadable (fail closed)"}
        if s.get("unscoped"):
            return {"ok": False, "error": "REFUSED: Hyperprop rows without an account id: which account holds what is unknown (fail closed)"}
        if s["pos"]:
            c, p = next(iter(s["pos"].items()))
            return {"ok": False, "error": f"REFUSED: Hyperprop shows {'LONG' if p['qty'] > 0 else 'SHORT'} {abs(p['qty'])} {c} on "
                                          f"{self.account}: one position per account"}
        if any(STATUS.get(str(o.get("status")).lower()) in LIVE and not o.get(F["ord_bracket"]) for o in s["orders"].values()):
            return {"ok": False, "error": f"REFUSED: an entry order is still working on {self.account}"}
        ts = int(action.get("entry_t") or self.clock())
        eid = f"LE{ts}{_nonce()}{side[0]}"
        lg = {"instrument": inst, "qty": sp["micros"], "side": side, "dir": d, "entry_t": ts, "stop": stop, "target": target,
              "entry_id": eid, "stop_id": None, "target_id": None, "hp_entry": None, "command_id": None, "status": "entry_sent",
              "filled": 0, "fill_px": None, "fill_mtime": None, "bracket_qty": 0, "stop0": stop, "sent_at": self.clock(),
              "sent_wall": float(self.clock()), "ref": float(ref) if ref else None, "broker": "hyperprop",
              **({"who": str(action["who"])[:40]} if action.get("who") else {})}
        self.legs = [lg]                               # write-ahead (a crash after the request restores this leg)
        self.entries_day["n"] += 1
        if sig is not None:
            self.entries_day["ts"] = (list(self.entries_day.get("ts") or []) + [sig])[-50:]
        self._save()
        body = {"account_id": self.hp_id, "contract": contract, "side": side.lower(), "quantity": int(sp["micros"]),
                "order_type": "market", F["stop_loss"]: stop, F["take_profit"]: target, F["client_id"]: eid}
        try:
            data = self._call("order", body, idem=eid, tries=3)       # same key on every retry: the server places it once
        except ApiError as e:
            if e.retryable:                            # unknown: it may have been placed. Never re-sent; tick() searches for it
                lg["status"] = "entry_sent"
                self._save()
                self._risk(f"entry {eid} answer lost ({e}): not re-sent; the next poll looks for it on Hyperprop", alert=True)
                return {"ok": False, "adapter": self.name, "account": self.account, "error": f"entry answer lost: {e}",
                        "legs": [{"instrument": inst, "qty": lg["qty"], "ok": False, "state": None, "note": "answer lost"}]}
            lg["status"] = "rejected"
            self._retire([lg], f"entry refused: {e}")
            self._unsign(sig)
            self._note_problem(f"entry refused by Hyperprop: {e}")
            self._save()
            locked = NT.lock_reason(str(e)) or (str(e) if e.code in ("LOCKOUT_ACTIVE", "ACCOUNT_LOCKED") else None)
            return {"ok": False, "adapter": self.name, "account": self.account, "error": f"entry refused: {e}",
                    "legs": [{"instrument": inst, "qty": lg["qty"], "ok": False, "state": "REJECTED"}],
                    **({"locked": locked} if locked else {})}
        data = data if isinstance(data, dict) else {}
        lg["command_id"] = data.get("command_id")
        o = data.get(F["submit_order_id"][0])
        if isinstance(o, dict) and o.get(F["submit_order_id"][1]):
            lg["hp_entry"] = str(o["id"])
        lg["status"] = "pending"
        self._save()
        self._wait(lambda: self._entry_settled(lg), self.fill_wait)
        res = self._reconcile_entry(lg, first=True)
        self._save()
        return res

    def _entry_settled(self, lg) -> bool:
        if lg.get("command_id") and not lg.get("hp_entry"):
            try:
                c = self._call("command", fmt={"id": lg["command_id"]})
                if isinstance(c, dict):
                    if c.get(F["cmd_order_id"]):
                        lg["hp_entry"] = str(c[F["cmd_order_id"]])
                    if str(c.get("status")) == "failed":
                        lg["cmd_failed"] = redact(c.get("error") or "failed")
                        return True
            except ApiError:
                pass
        s = self._snapshot(force=True)
        if s is None:
            return False
        o, _amb = self._find_entry(lg, s)
        st = STATUS.get(str((o or {}).get("status")).lower())
        return st == "FILLED" or st in DEAD

    def _reconcile_entry(self, lg, first=False) -> dict:
        """The entry's fate from a fresh read: filled -> protection verified; rejected / failed -> retired; else pending."""
        s = self._snapshot(force=True)
        base = {"adapter": self.name, "account": self.account, "env": self.env, "side": lg["side"]}
        if s is None:
            return {**base, "ok": False, "error": "positions / orders unreadable after the entry: the next poll checks it",
                    "legs": [{"instrument": lg["instrument"], "qty": lg["qty"], "ok": False, "note": "unknown"}]}
        o, amb = self._find_entry(lg, s)
        if amb:
            if not self.state_problem:
                self.state_problem = {"since": time.time(), "text": f"two orders on Hyperprop look like the entry {lg['entry_id']}: "
                                                                    "the bot cannot tell which is its own"}
                self._risk(self.state_problem["text"] + ". New entries blocked; check Hyperprop Orders now.", alert=True)
        if o is not None and not lg.get("hp_entry"):
            lg["hp_entry"] = str(o["id"])
        st = STATUS.get(str((o or {}).get("status")).lower())
        if o is not None:
            f = min(int(_num(o.get("filled_quantity"), 0) or 0), int(lg["qty"]))
            if f > lg["filled"]:
                firstfill = not lg["filled"]
                lg["filled"], lg["fill_px"] = f, _num(o.get("filled_price"))
                lg["fill_mtime"] = _ts(o.get("filled_at")) or self.clock()
                if firstfill:
                    lg["fill_seen_at"] = self.clock()
                    self._push_fill(lg)
        if lg.get("cmd_failed") and not lg["filled"] and o is None:
            st = "REJECTED"
            o = {"reject_reason": lg["cmd_failed"]}
        if lg["filled"] > 0:
            r = self._protect(lg, s)
            return {**base, "ok": r["ok"], "legs": [{"instrument": lg["instrument"], "qty": lg["qty"], "filled": lg["filled"],
                                                     "fill_px": lg["fill_px"], **r}], **({} if r["ok"] else {"error": r.get("error")})}
        if st in DEAD:
            why = redact((o or {}).get("reject_reason") or (o or {}).get("reason") or st)
            lg["status"] = "rejected"
            self._retire([lg], f"entry {st.lower()}: {why}")
            self._unsign(lg["entry_t"])
            self._note_problem(f"entry {st} by Hyperprop: {why}")
            locked = NT.lock_reason(why)
            return {**base, "ok": False, "error": f"entry {st}: {why}",
                    "legs": [{"instrument": lg["instrument"], "qty": lg["qty"], "ok": False, "state": st}],
                    **({"locked": locked} if locked else {})}
        note = "fill not reported yet: the server-side stop / target arm on the fill; the next poll verifies them"
        return {**base, "ok": False, "error": note,
                "legs": [{"instrument": lg["instrument"], "qty": lg["qty"], "ok": False, "state": st, "note": note}]}

    def _protect(self, lg, s) -> dict:
        """Verify the server-side bracket: a WORKING stop at the bot's price sized to the position. Missing / wrong ->
        set-bracket once (position level); still missing -> flatten at once."""
        if s.get("unscoped"):                            # rows without an account id: no stop can be proven ours
            lg["status"] = "unprotected"
            since = lg.setdefault("unverified_since", self.clock())
            if float(self.clock()) - float(since) >= UNVERIFIED_FLAT_S:
                self._risk("stop unprovable for 2 min (Hyperprop rows without an account id): closing the position", alert=True)
                fl = self._close([lg], "stop unprovable")
                return {"ok": False, "error": "stop unprovable: position closed" + ("" if fl["ok"] else " (NOT confirmed)")}
            self._risk("Hyperprop returns rows without an account id: the stop cannot be proven ours; retried every poll", alert=True)
            return {"ok": False, "error": "stop not provable yet (rows without an account id)"}
        stop_o, tgt_o = self._children(lg, s)
        p = s["pos"].get(hp_contract(lg["instrument"]))
        if stop_o is not None:
            lg["stop_id"] = str(stop_o["id"])
        if tgt_o is not None:
            lg["target_id"] = str(tgt_o["id"])
        ok_stop = stop_o is not None and STATUS.get(str(stop_o.get("status")).lower()) in LIVE \
            and abs((_num(stop_o.get("stop_price"), 0) or 0) - float(lg["stop"])) < TICK / 2 \
            and (p is None or int(_num(stop_o.get("quantity"), 0) or 0) >= abs(p["qty"]))
        if ok_stop:
            lg["status"], lg["bracket_qty"] = "protected", abs(p["qty"]) if p else lg["filled"]
            lg.setdefault("bracket_at", self.clock())
            lg.pop("repair_at", None)
            lg.pop("unverified_since", None)
            return {"ok": True, "stop": lg["stop"], "target": lg["target"], "stop_state": "WORKING"}
        if p is None:                                   # flat already (the bracket fired at once / a hand close): booked by tick()
            lg["status"] = "protected"
            lg.setdefault("bracket_at", self.clock())
            return {"ok": True, "stop": lg["stop"], "target": lg["target"], "note": "position already closed at Hyperprop"}
        if lg.get("repair_at") is None:
            lg["repair_at"] = self.clock()
            try:
                self._call("set_bracket", {"account_id": self.hp_id, "contract": hp_contract(lg["instrument"]),
                                           F["stop_loss"]: lg["stop"], F["take_profit"]: lg["target"]},
                           idem=f"{lg['entry_id']}-SB{int(self.clock())}", tries=2)
            except ApiError as e:
                self._risk(f"set-bracket failed ({e})")
            s2 = self._snapshot(force=True)
            if s2 is None:                             # a read blip after the repair: no evidence either way, never flatten on it
                lg["status"] = "unprotected"
                lg.setdefault("unverified_since", self.clock())
                self._risk(f"stop of {lg['side']} {lg['filled']} {lg['instrument']} re-sent but Hyperprop is unreadable: NOT confirmed. "
                           f"Retrying every poll; flattened if still unconfirmed after {UNVERIFIED_FLAT_S:.0f}s. Check Hyperprop.", alert=True)
                return {"ok": False, "error": "stop re-sent, not confirmed yet (Hyperprop unreadable): retried every poll"}
            if s2 is not None:
                stop_o, tgt_o = self._children(lg, s2)
                p = s2["pos"].get(hp_contract(lg["instrument"]))
                if stop_o is not None and STATUS.get(str(stop_o.get("status")).lower()) in LIVE \
                        and abs((_num(stop_o.get("stop_price"), 0) or 0) - float(lg["stop"])) < TICK / 2:
                    lg["stop_id"] = str(stop_o["id"])
                    lg["target_id"] = str(tgt_o["id"]) if tgt_o is not None else lg.get("target_id")
                    lg["status"], lg["bracket_qty"] = "protected", abs(p["qty"]) if p else lg["filled"]
                    lg.setdefault("bracket_at", self.clock())
                    lg.pop("unverified_since", None)
                    self._log("risk", f"Hyperprop: stop of {lg['entry_id']} was missing / wrong: set again at {lg['stop']}")
                    return {"ok": True, "stop": lg["stop"], "target": lg["target"], "note": "stop re-set (set-bracket)"}
        self._note_problem("stop not confirmed at Hyperprop after the fill: position flattened")
        self._risk(f"{lg['side']} {lg['filled']} {lg['instrument']} filled but NO working stop at {lg['stop']} could be confirmed: "
                   "flattening at once (never hold without a stop)", alert=True)
        lg["status"] = "unprotected"
        fl = self._close([lg], "stop not confirmed")
        return {"ok": False, "error": "stop not confirmed: position flattened" + ("" if fl["ok"] else " (flatten NOT confirmed)")}

    def modify_stop(self, new_stop, action: dict | None = None) -> dict:
        g = self._gate("modify")
        if g:
            return g
        if not new_stop:
            return {"ok": False, "error": "modify needs a stop price"}
        legs = [lg for lg in self.legs if lg["status"] == "protected"]
        et_ = (action or {}).get("entry_t")
        if et_:
            legs = [lg for lg in legs if lg["entry_t"] == int(et_)] or legs
        if not legs:
            return {"ok": False, "error": "no protected bracket to modify"}
        px = NT._tick(new_stop)
        lg = legs[0]
        if (px - lg["target"]) * lg["dir"] >= 0:
            return {"ok": False, "error": f"REFUSED: new stop {px} is at/beyond the target {lg['target']}"}
        lg["stop_req"] = px
        try:          # position level: the stop of the whole position moves, the target is kept (null = keep, V)
            self._call("set_bracket", {"account_id": self.hp_id, "contract": hp_contract(lg["instrument"]), F["stop_loss"]: px,
                                       F["take_profit"]: None}, idem=f"{lg['entry_id']}-MS{px}-{_nonce(6)}", tries=3)
        except ApiError as e:
            if lg.get("stop_id"):
                try:  # fallback: modify the stop order itself
                    self._call("modify", {"account_id": self.hp_id, "order_id": lg["stop_id"], "price": px},
                               idem=f"{lg['entry_id']}-MO{px}", tries=2)
                except ApiError as e2:
                    return {"ok": False, "error": f"stop change refused: {e2}"}
            else:
                return {"ok": False, "error": f"stop change refused: {e}"}
        s = self._snapshot(force=True)
        if s is None:
            return {"ok": False, "error": "stop change sent; Hyperprop unreadable to confirm it (the next poll checks)"}
        stop_o, _t = self._children(lg, s)
        if stop_o is not None and STATUS.get(str(stop_o.get("status")).lower()) == "FILLED":
            return {"ok": True, "stop": px, "note": "the stop had already filled"}
        if stop_o is not None and abs((_num(stop_o.get("stop_price"), 0) or 0) - px) < TICK / 2:
            lg["stop"], lg["stop_id"] = px, str(stop_o["id"])
            self._save()
            return {"ok": True, "stop": px, "legs": [{"instrument": lg["instrument"], "ok": True, "state": "WORKING"}]}
        self._save()
        return {"ok": False, "stop": px, "error": "stop change not confirmed by Hyperprop (the old stop stays working)"}

    def add_to_position(self, action: dict) -> dict:
        """LIT scale-in (off by default): a MARKET add with bracket_intent "position" (V: the position's one stop / one target
        grow to cover it), then the stop verified for the whole position (set-bracket if not)."""
        g = self._gate("entry")
        if g:
            return g
        qty = int(action.get("qty") or 0)
        et_ = action.get("entry_t")
        legs = [lg for lg in self.legs if lg["status"] == "protected" and (not et_ or lg["entry_t"] == int(et_))]
        if qty < 1 or not legs or not action.get("stop"):
            return {"ok": False, "error": "REFUSED: no protected bracket / qty / stop for the add"}
        lg = legs[0]
        if (float(lg["stop"]) - NT._tick(action["stop"])) * lg["dir"] < -1e-9:
            return {"ok": False, "error": "REFUSED: the broker stop is not at the add's stop yet"}
        n_req = int(action.get("n") or 0)
        if n_req and any(int(a.get("n") or 0) == n_req for a in lg.get("adds") or []):
            return {"ok": False, "error": f"REFUSED: add {n_req} was already sent for this entry"}
        if self._total(lg) + qty > self.max_micros:
            return {"ok": False, "error": f"REFUSED: {self._total(lg)} + {qty} micros exceeds max_micros {self.max_micros}"}
        s = self._snapshot(force=True)
        p = (s or {}).get("pos", {}).get(hp_contract(lg["instrument"])) if s else None
        if s is None or p is None or p["qty"] != lg["dir"] * self._total(lg):
            return {"ok": False, "error": "REFUSED: Hyperprop position does not match the bracket (or unreadable): not adding"}
        n = len(lg.get("adds") or []) + 1
        aid = f"{lg['entry_id'][:-1]}A{n}"
        a = {"id": aid, "qty": qty, "filled": 0, "fill_px": None, "status": "sent", "sent_at": self.clock(), "n": n_req or n,
             "add_t": action.get("add_t")}
        lg.setdefault("adds", []).append(a)
        self._save()
        try:
            self._call("order", {"account_id": self.hp_id, "contract": hp_contract(lg["instrument"]), "side": lg["side"].lower(),
                                 "quantity": qty, "order_type": "market", F["stop_loss"]: lg["stop"], F["take_profit"]: lg["target"],
                                 F["bracket_intent"]: "position", F["client_id"]: aid}, idem=aid, tries=3)
        except ApiError as e:
            a["status"] = "sent" if e.retryable else "rejected"
            self._save()
            return {"ok": False, "adapter": self.name, "error": f"add: {e}"}
        self._wait(lambda: (lambda s2: s2 is not None and abs(s2["pos"].get(hp_contract(lg["instrument"]), {}).get("qty", 0))
                            > self._total(lg))(self._snapshot(force=True)), self.fill_wait)
        s = self._snapshot(force=True)
        p = (s or {}).get("pos", {}).get(hp_contract(lg["instrument"])) if s else None
        got = abs(p["qty"]) - self._total(lg) if p else 0
        if got > 0:
            a["filled"], a["status"], a["fill_px"] = min(got, qty), "filled", p.get("avg")
        r = self._protect(lg, s) if s is not None else {"ok": False, "error": "unreadable"}
        self._save()
        return {"ok": bool(got > 0 and r["ok"]), "adapter": self.name, "add_id": aid, "filled": a["filled"],
                "bracket_qty": lg.get("bracket_qty"), **({} if got > 0 and r["ok"] else {"error": r.get("error") or "add not filled yet"})}

    def _close(self, legs: list, why: str) -> dict:
        """Close the legs' contracts on THIS account, confirm flat from a fresh read, then cancel any child of ours left working."""
        insts = sorted({lg["instrument"] for lg in legs}) or self._our_instruments()
        err = None
        for i in insts:
            try:
                self._call("close", {"account_id": self.hp_id, "contract": hp_contract(i)},
                           idem=f"CL-{hp_contract(i)}-{_nonce(10)}", tries=3)        # one key per close (retries share it)
            except ApiError as e:
                if e.code not in ("NO_POSITION", "POSITION_NOT_FOUND", "NOT_FOUND"):
                    err = e
        flat = self._wait(lambda: (lambda s: s is not None and not any(s["pos"].get(hp_contract(i)) for i in insts))
                          (self._snapshot(force=True)), self.verify_wait)
        if flat:
            self._cancel_children(legs)
            for lg in legs:
                self._mark_exit(lg)
            self._retire(legs, why)
        else:
            nowc = float(self.clock())
            loud = any(nowc - float(lg.get("close_alert_at") or 0) >= 300 for lg in legs) or not legs
            for lg in legs:
                lg["status"], lg["close_sent"] = "closing", nowc
                if loud:
                    lg["close_alert_at"] = nowc
            self._risk(f"FLATTEN NOT CONFIRMED ({why}){': ' + str(err) if err else ''}: Hyperprop still shows a position on "
                       f"{', '.join(insts)}. The stop stays in place; the bot retries. Check Hyperprop now.", alert=loud)
        self._save()
        return {"ok": flat, "instruments": insts, "flat_confirmed": flat, **({} if flat else {"error": "flatten not confirmed yet"})}

    def _cancel_children(self, legs) -> list:
        s = self.snap or {"orders": {}}
        ids = []
        for lg in legs:
            for oid in (lg.get("stop_id"), lg.get("target_id"), lg.get("hp_entry")):    # the entry's unfilled rest too
                o = s["orders"].get(oid or "")
                if oid == lg.get("hp_entry") and o is not None and not self._is_entry(lg, o):
                    continue                             # never cancel a non-entry named as the entry
                if o is not None and STATUS.get(str(o.get("status")).lower()) in LIVE:
                    try:
                        self._call("cancel", {"account_id": self.hp_id, "order_id": oid}, idem=f"CX-{oid}", tries=2)
                        ids.append(oid)
                    except ApiError as e:
                        self._risk(f"cancel of {oid} failed ({e})")
        return ids

    def _mark_exit(self, lg):
        """The exit fill on the retired leg (engine/hand_truth reads exit_fill_px / exit_kind / exit_qty)."""
        s = self.snap or {"orders": {}}
        for kind, oid in (("STOP", lg.get("stop_id")), ("TARGET", lg.get("target_id"))):
            o = s["orders"].get(oid or "")
            if o is not None and STATUS.get(str(o.get("status")).lower()) == "FILLED":
                lg["exit_fill_px"], lg["exit_kind"], lg["exit_qty"] = _num(o.get("filled_price")), kind, int(_num(o.get("filled_quantity"), 0) or 0)
                return kind, o
        return None, None

    def _retire(self, legs, why):
        for lg in legs:
            if lg in self.legs:
                self.legs.remove(lg)
            self.history.append({**lg, "closed": why, "closed_at": int(self.clock())})

    def flatten(self, action: dict | None = None) -> dict:
        if self.disabled or self.readonly:
            return {"ok": False, "error": "REFUSED: " + (self.disabled or "read-only")}
        action = action or {}
        why = str(action.get("reason") or "exit")
        et_ = action.get("entry_t")
        legs = [lg for lg in self.legs if lg["status"] in OPEN_STATUSES]
        if et_ and legs and all(lg["entry_t"] != int(et_) for lg in legs):
            return {"ok": True, "note": f"exit {why} belongs to another entry: the open bracket is not touched"}
        return {"adapter": self.name, "account": self.account, **self._close(legs, why)}

    def cancel_entry(self, entry_t, why: str = "cancel") -> dict:
        with self.lock:
            legs = [lg for lg in self.legs if int(lg["entry_t"]) == int(entry_t) and lg["status"] in ("pending", "entry_sent")]
            if not legs or self.readonly or not legs[0].get("hp_entry"):
                return {"ok": False, "error": "no unfilled entry to cancel"}
            self._snapshot(force=True)
            if not self._cancel_entry_order(legs[0], legs[0]["hp_entry"]):
                return {"ok": False, "error": "the entry could not be cancelled (or is not provably ours)"}
            legs[0]["status"], legs[0]["cancel_sent"] = "cancel_pending", self.clock()
            self._save()
            return {"ok": True, "cancelled": [legs[0]["entry_id"]]}

    def cancel_all(self) -> dict:
        if self.disabled or self.readonly:
            return {"ok": False, "error": "REFUSED: " + (self.disabled or "read-only")}
        self._snapshot(force=True)
        out = []
        for lg in self.legs:
            if lg.get("hp_entry") and not lg.get("filled") and self._cancel_entry_order(lg, lg["hp_entry"]):
                out.append(lg["hp_entry"])
        return {"ok": True, "cancelled": len(out), "ids": out}

    def kill(self, scope: str = "account") -> dict:
        """Kill switch: THIS account only, whatever the scope (Hyperprop is not NinjaTrader: the owner's global kill reaches it
        through each adapter). Flatten (positions + working orders, account_ids = this one), confirm flat, then a trading_day
        self-lockout so nothing opens again today. Works while disabled for entries."""
        if self.readonly:
            return {"ok": False, "error": "REFUSED: read-only adapter"}
        self.killed = True
        legs = list(self.legs)
        err = None
        try:
            self._call("flatten", {"account_ids": [self.hp_id]}, idem=f"KILL-{_nonce(10)}", tries=3)
        except ApiError as e:
            err = e
        flat = self._wait(lambda: (lambda s: s is not None and not s["pos"])(self._snapshot(force=True)), self.verify_wait)
        lock = None
        if self.cfg.get("hp_kill_lockout", True) is not False:
            try:
                self._call("lockout", {"account_id": self.hp_id, "mode": "trading_day", "reason": "bot kill switch"},
                           idem=f"LOCK-{self.hp_id[:8]}-{_trading_day(self.clock())}", tries=2)
                lock = True
            except ApiError as e:
                lock = False
                self._risk(f"KILL: lockout not set ({e})")
        if flat:
            for lg in legs:
                self._mark_exit(lg)
            self._retire(legs, "kill switch")
            self._risk(f"KILL: {self.account} flattened on Hyperprop" + (" and locked for the rest of the trading day" if lock else ""))
        else:
            for lg in legs:
                lg["status"], lg["close_sent"] = "closing", self.clock()
            self._risk(f"KILL ({self.account}) not confirmed flat{': ' + str(err) if err else ''}. Flatten it in Hyperprop NOW.", alert=True)
        self._save()
        return {"ok": flat, "adapter": self.name, "scope": "account", "locked": lock, **({} if flat else {"error": "kill sent, flat not confirmed"})}

    def send(self, action: dict) -> dict:
        try:
            with self.lock:
                side = action.get("side")
                if side in ("buy", "sell"):
                    return self.place_bracket(action)
                if side == "exit":
                    if str(action.get("reason") or "").upper() == "KILL SWITCH":
                        return self.kill(scope="global" if action.get("scope") == "global" else "account")
                    return self.flatten(action)
                if side == "modify":
                    return self.modify_stop(action.get("stop"), action)
                if side == "add":
                    return self.add_to_position(action)
                if side == "cancel":
                    return self.cancel_all()
                return {"ok": False, "error": f"unknown action side {side!r}"}
        except Exception as e:
            self.last_error = redact(f"{e.__class__.__name__}: {e}")
            self._log("error", f"Hyperprop adapter exception: {self.last_error}")
            return {"ok": False, "error": self.last_error}

    # ------------------------------------------------------------------ once per poll
    def tick(self) -> dict:
        try:
            with self.lock:
                if self.disabled or self.readonly:
                    return {"ok": True, "idle": self.disabled or "read-only"}
                now = float(self.clock())
                st = self._stream
                if st is not None and st.drops != self._ws_drops_seen:
                    self._log("system", f"Hyperprop: event stream dropped ({st.drops - self._ws_drops_seen}x): full REST reconcile")
                    self._ws_drops_seen = st.drops
                s = self._snapshot(force=True)
                if s is None:
                    for lg in [x for x in self.legs if x.get("unverified_since") and x["status"] == "unprotected"]:
                        if now - float(lg["unverified_since"]) >= UNVERIFIED_FLAT_S and now - float(lg.get("close_sent") or 0) > self.CLOSE_RETRY_S:
                            self._risk(f"stop still unconfirmed after {now - float(lg['unverified_since']):.0f}s (Hyperprop unreadable): "
                                       "closing the position", alert=True)
                            self._cb_until = 0
                            self._close([lg], "stop unconfirmed")
                    if self.legs and now - float(self.snap_err and self.snap_err["t"] or now) >= 0:
                        k = int(now // 300)
                        if getattr(self, "_stale_alert", None) != k:
                            self._stale_alert = k
                            self._risk(f"Hyperprop unreadable ({(self.snap_err or {}).get('text')}) with a trade open: the server-side "
                                       "stop / target stay working; entries blocked until it reads again", alert=True)
                    return {"ok": False, "error": "unreadable"}
                for lg in list(self.legs):
                    self._tick_leg(lg, now, s)
                self._adopt_late(now, s)
                self._tick_flat_time(now)
                self._save()
                return {"ok": True, "legs": len(self.legs)}
        except Exception as e:
            self.last_error = redact(f"tick: {e.__class__.__name__}: {e}")
            self._log("error", "Hyperprop " + self.last_error)
            return {"ok": False, "error": self.last_error}

    def _tick_leg(self, lg, now, s):
        c = hp_contract(lg["instrument"])
        p = s["pos"].get(c)
        if lg["status"] in ("entry_sent", "pending", "cancel_pending"):
            res = self._reconcile_entry(lg)
            if lg not in self.legs or lg["status"] in ("protected", "closing", "unprotected"):
                return
            o, _ = self._find_entry(lg, self.snap or s)
            if lg["status"] == "entry_sent" and o is None and p is not None \
                    and now - float(lg["sent_at"]) > max(self.pending_timeout, IDEM_WINDOW_S):
                # a position, but no order provably ours (another lane's trade, a hand trade, or an UNVERIFIED field that
                # differs): never managed by guess. The bot stops tracking its own lost entry and tells the owner; the position
                # itself blocks new entries (one position per account) and is closed at flat time like any other
                self._retire([lg], "entry answer lost; position on the account not provably ours")
                self._note_problem("entry answer lost; a position is on the account the bot cannot prove is its own")
                self._risk(f"entry {lg['entry_id']}: answer lost and no Hyperprop order can be proven ours, but the account holds "
                           f"{p['qty']} {c}: the bot cannot prove it is its trade, so it does NOT manage it. Check Hyperprop now "
                           "(its stop / target are whatever Hyperprop shows).", alert=True)
            elif lg["status"] == "entry_sent" and o is None and now - float(lg["sent_at"]) > max(self.pending_timeout, IDEM_WINDOW_S) and p is None:
                self._retire([lg], "entry never reached Hyperprop")
                self._unsign(lg["entry_t"])
                self._note_problem("entry answer lost and no such order on Hyperprop: nothing was opened")
                self._log("risk", f"Hyperprop: entry {lg['entry_id']} not found on Hyperprop {now - lg['sent_at']:.0f}s later and the account "
                                  "is flat: it never traded")
            elif o is not None and lg["status"] == "pending" and now - float(lg["sent_at"]) > self.pending_timeout:
                if not self._cancel_entry_order(lg, o["id"]):
                    return
                lg["status"], lg["cancel_sent"] = "cancel_pending", now
                self._note_problem(f"entry not filled within {self.pending_timeout:.0f}s: cancel sent")
                self._risk(f"entry {lg['entry_id']} not filled within {self.pending_timeout:.0f}s: cancel sent", alert=True)
            return
        if lg["status"] == "closing":
            if p is None:
                self._cancel_children([lg])
                self._mark_exit(lg)
                self._retire([lg], "flattened (confirmed late)")
            elif now - float(lg.get("close_sent") or 0) > self.CLOSE_RETRY_S:
                self._close([lg], "retry")
            return
        # protected / unprotected: the position is the truth
        if p is None:
            kind, x = self._mark_exit(lg)
            seen = self._outside_flat.get(lg["entry_id"], 0) + 1
            self._outside_flat[lg["entry_id"]] = seen
            if kind or seen >= 2:
                self._cancel_children([lg])
                self._retire([lg], f"{kind.lower()} filled" if kind else "closed outside the bot")
                if kind:
                    self._push_exit(lg, kind, {"avg": x.get("filled_price"), "filled": x.get("filled_quantity")})
                    self._log("system", f"Hyperprop: bracket closed the trade: {kind} filled @ {x.get('filled_price')}")
                else:
                    self._log("risk", f"Hyperprop: {lg['instrument']} was closed outside the bot")
            return
        self._outside_flat.pop(lg["entry_id"], None)
        if (p["qty"] > 0) != (lg["dir"] > 0):
            self._risk(f"Hyperprop shows the OTHER side ({p['qty']}) on {lg['instrument']} for the bot's {lg['side']}: flattening", alert=True)
            self._close([lg], "position on the wrong side")
            return
        lg["filled"] = max(lg["filled"], min(abs(p["qty"]), int(lg["qty"])))
        r = self._protect(lg, s)
        if not r["ok"]:
            return
        eo = s["orders"].get(lg.get("hp_entry") or "")
        if eo is not None and STATUS.get(str(eo.get("status")).lower()) in LIVE and not lg.get("rest_cancel_at") \
                and now - float(lg["sent_at"]) > self.pending_timeout:
            lg["rest_cancel_at"] = now                 # a partly filled entry: its rest is cancelled (the bracket keeps the fill)
            if self._cancel_entry_order(lg, eo["id"]):
                self._log("system", f"Hyperprop: entry {lg['entry_id']} filled {lg['filled']} of {lg['qty']}: the rest cancelled")
        stop_o, _ = self._children(lg, s)
        if stop_o is not None and lg.get("stop_req") is None and abs((_num(stop_o.get("stop_price"), 0) or 0) - float(lg["stop"])) >= TICK / 2:
            lg["stop_moved"] = True

    def _adopt_late(self, now, s):
        """An entry retired as 'never reached' (its answer lost, no order seen) whose order executes LATER: the position on our
        side is adopted back into that leg (signal re-counted) and its server bracket verified. Within 30 min of the retire."""
        if any(lg["status"] in OPEN_STATUSES for lg in self.legs):
            return
        for h in reversed(list(self.history)):
            if h.get("adopted") or not str(h.get("closed") or "").startswith("entry never reached") \
                    or now - float(h.get("closed_at") or 0) > 1800:
                continue
            p = s["pos"].get(hp_contract(h["instrument"]))
            if not p or (p["qty"] > 0) != (h["dir"] > 0):
                continue
            lg = {k: v for k, v in h.items() if k not in ("closed", "closed_at", "adopted")}
            lg["hp_entry"] = None
            o, _amb = self._find_entry(lg, s)          # OUR market order: side, qty, executed within the window, unclaimed
            if o is None or int(_num(o.get("filled_quantity"), 0) or 0) <= 0:
                continue                               # a position, but not provably this entry's: never adopted
            h["adopted"] = True
            lg["hp_entry"] = str(o["id"])
            lg.update(status="pending", filled=min(int(_num(o.get("filled_quantity"), 0) or 0), int(lg["qty"])),
                      fill_px=_num(o.get("filled_price")), fill_mtime=now)
            self.legs.append(lg)
            if lg["entry_t"] not in (self.entries_day.get("ts") or []):
                self.entries_day["ts"] = (list(self.entries_day.get("ts") or []) + [lg["entry_t"]])[-50:]
            self._risk(f"the entry {lg['entry_id']} the bot had given up on executed LATE: {p['qty']} {hp_contract(lg['instrument'])} "
                       "adopted, its stop is verified now", alert=True)
            self._protect(lg, s)
            return

    def _tick_flat_time(self, now):
        e = _et(now)
        mod = e.hour * 60 + e.minute
        if e.weekday() >= 5:
            return
        flat = self._flat_today(e)
        past = (NT._tday(mod) >= NT._tday(flat) or NT._tday(mod) < NT._tday(self.session_from)) if self.all_hours \
            else (mod >= flat or mod < self.session_from)
        for lg in [x for x in self.legs if x["status"] in ("protected", "unprotected", "pending", "cancel_pending")]:
            if past:
                self._risk(f"flat time {flat // 60:02d}:{flat % 60:02d} ET passed with the bot's {lg['instrument']} trade open: flattening")
                self._close([lg], "flat time")
        if not (flat <= mod < 1020) or not self.snap:
            return
        for c, p in list(self.snap["pos"].items()):
            if now - self._flat_tries.get(c, 0) > self.CLOSE_RETRY_S:
                self._flat_tries[c] = now
                self._risk(f"{p['qty']} {c} still open on {self.account} after the flat time: close sent")
                try:
                    self._call("close", {"account_id": self.hp_id, "contract": c}, idem=f"CL-{c}-{_nonce(10)}", tries=2)
                except ApiError as e2:
                    self._risk(f"flat-time close failed ({e2})", alert=True)

    # ------------------------------------------------------------------ persistence / status
    CRIT = ("legs", "killed", "state_problem", "entries_day", "day", "account")

    def _save(self):
        if self.readonly:
            return
        blob = {"version": 1, "broker": "hyperprop", "day": _trading_day(self.clock()), "account": self.account,
                "saved_at": int(self.clock()), "legs": self.legs, "withdrawn": [], "watch": [], "killed": self.killed,
                "state_problem": self.state_problem, "entries_day": self.entries_day, "order_problem": self.order_problem}
        try:
            key = json.dumps({k: v for k, v in blob.items() if k != "saved_at"}, sort_keys=True, default=str)
            if key == getattr(self, "_saved_key", None) and os.path.exists(self.state_path) \
                    and time.time() - float(getattr(self, "_saved_wall_t", 0) or 0) < self.SAVE_EVERY_S:
                return
            os.makedirs(os.path.dirname(self.state_path) or ".", exist_ok=True)
            write_json_atomic(self.state_path, blob, fsync=True)
            self._saved_key, self._saved_wall_t = key, time.time()
        except Exception as e:
            self._risk(f"state save failed ({e.__class__.__name__}: {e}): a restart now could lose track of an open bracket", alert=True)

    def _restore(self):
        try:
            with open(self.state_path, encoding="utf-8") as fh:
                s = json.load(fh)
            if not isinstance(s, dict) or not isinstance(s.get("legs", []), list):
                raise ValueError("not a state object")
        except FileNotFoundError:
            return
        except Exception as e:
            self.state_problem = {"since": time.time(), "text": f"the Hyperprop state file was unreadable ({e.__class__.__name__}): "
                                                                "the open bracket it held is unknown"}
            return
        if s.get("account") != self.account:
            return
        legs = [lg for lg in (s.get("legs") or []) if isinstance(lg, dict) and lg.get("status") in OPEN_STATUSES]
        if s.get("broker") != "hyperprop":
            if legs:     # a NinjaTrader state of the same Name with an open bracket: never mixed, entries held until checked
                self.state_problem = {"since": time.time(), "text": "this Name's state file is NinjaTrader's with an open bracket: "
                                                                    "close it in NinjaTrader first"}
            return
        if isinstance(s.get("order_problem"), dict):
            self.order_problem = s["order_problem"]
        self.killed = bool(s.get("killed")) and s.get("day") == _trading_day(self.clock())
        if isinstance(s.get("state_problem"), dict):
            self.state_problem = s["state_problem"]
        self.legs = legs                               # across days too: tick() books / flattens them from Hyperprop's truth
        ed = s.get("entries_day")
        if isinstance(ed, dict) and ed.get("day") == _trading_day(self.clock()):
            self.entries_day = {"day": ed["day"], "n": int(ed.get("n") or 0), "ts": [int(x) for x in ed.get("ts") or []][-50:]}

    def status(self) -> dict:
        return {"adapter": self.name, "account": self.account, "sim": False, "env": self.env, "disabled": self.disabled,
                "readonly": self.readonly, "instruments": self._our_instruments(), "legs": self.legs, "history": list(self.history)[-5:],
                "last_error": self.last_error, "order_problem": self.order_problem, "killed": self.killed,
                "max_micros": self.max_micros, "flat_mod": self.flat_mod, "state_problem": self.state_problem,
                "snapshot_age_s": None if not self.snap else round(float(self.clock()) - self.snap["t"], 1),
                "ws": None if self._stream is None else {"connected": self._stream.connected, "drops": self._stream.drops},
                "state_file": self.state_path}

    def startup_problems(self) -> list:
        out = []
        if self.disabled:
            out.append(f"adapter disabled: {self.disabled}")
            return out
        if self.state_problem:
            out.append(self.state_problem["text"])
        s = self._snapshot(force=True)
        if s is None:
            out.append(f"Hyperprop positions / orders unreadable ({(self.snap_err or {}).get('text')})")
            return out
        open_legs = [lg for lg in self.legs if lg["status"] in OPEN_STATUSES]
        for c, p in s["pos"].items():
            if not any(hp_contract(lg["instrument"]) == c for lg in open_legs):
                out.append(f"Hyperprop shows {p['qty']} {c} on {self.account} that no bracket of the bot explains")
        return out


# ================================================================================================ Rapid slot wiring (local)
def use_slot(name: str, account_id: str | None = None, remove: bool = False, rapid_mod=None) -> dict:
    """Route the Rapid slot named `name` to Hyperprop ("broker": "hyperprop" in its local block), DISARMED; remove = back
    to NinjaTrader. The Hyperprop account id (a UUID from --check) is stored in the same local file. Never arms."""
    rp = rapid_mod
    if rp is None:
        from . import rapid as rp
    nm = str(name or "").strip()
    for sl in rp.SLOTS:
        p = rp.slot_path(sl)
        blk = rp.read(p)
        if not blk or str(blk.get("account") or "").strip() != nm:
            continue
        if remove:
            blk.pop("broker", None)
            blk.pop("hp_account_id", None)
            allow(nm, remove=True)
        else:
            aid = str(account_id or (nm if UUID_RE.match(nm) else "")).strip()
            if aid and not UUID_RE.match(aid):
                return {"ok": False, "error": "--account-id must be the Hyperprop account id (a UUID, from --check)"}
            blk["broker"] = "hyperprop"
            if aid:
                blk["hp_account_id"] = aid
            blk["armed"] = False                       # never armed by this step: only the owner's START phrase arms
            allow(nm)
        rp.save(blk, p)
        return {"ok": True, "slot": sl, "block": blk,
                "say": f"[OK] Rapid #{rp.slot_no(sl)} {'back on NinjaTrader' if remove else 'routes to Hyperprop'}, NOT armed."
                       + ("" if remove or blk.get("hp_account_id") else " Add the account id: --account-id <id from --check>.")}
    return {"ok": False, "error": f"no Rapid slot named {nm!r}: add it first (TRADE_HOME > add account > Rapid EOD 25K)"}


def check(env=None, http=None) -> dict:
    """Read-only: key -> session -> accounts -> positions. Prints field NAMES only (to verify the mapping table), no values
    that identify the owner, never the key or token."""
    ad = HyperpropAdapter.__new__(HyperpropAdapter)
    ad.cfg, ad.env_vars, ad.base, ad._http = {}, os.environ if env is None else env, BASE, http or urllib_http
    ad.clock, ad._sleep, ad._tok, ad._tok_fail, ad.hp_id = time.time, time.sleep, None, {"n": 0, "next": 0.0}, ""
    ad.trace, ad._alert_fn, ad.last_error = deque(maxlen=50), (lambda t: None), None
    ad._log = lambda *a, **k: None
    out = {"key": load_key(ad.env_vars) is not None, "key_file": KEY_SHOWN}
    if not out["key"]:
        return {**out, "ok": False, "error": "no key saved (tools/bat/HYPERPROP_KEY.bat)"}
    try:
        ad._token()
        accts = ad._call("accounts")
        rows = accts if isinstance(accts, list) else (accts or {}).get("accounts") or []
        out["accounts"] = len(rows)
        out["account_fields"] = sorted({k for r in rows if isinstance(r, dict) for k in r})[:40]
        out["account_ids_masked"] = [f"..{str(r.get('id'))[-4:]}" for r in rows if isinstance(r, dict)]
        out["_ids"] = [str(r.get("id")) for r in rows if isinstance(r, dict)]        # shown on the owner's screen only (--key-setup)
        if rows:
            ad.hp_id = str(rows[0].get("id"))
            pd = ad._call("positions", fmt={"acct": ad.hp_id})
            out["positions_shape"] = "data.positions" if isinstance(pd, dict) else "data[]"
            od = ad._call("orders")
            orows = od.get("orders") if isinstance(od, dict) else od
            out["order_fields"] = sorted({k for o in orows or [] if isinstance(o, dict) for k in o})[:60]
        out["ok"] = True
    except ApiError as e:
        out.update(ok=False, error=str(e))
    return out


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="engine.hyperprop")
    ap.add_argument("--key-setup", action="store_true")
    ap.add_argument("--forget-key", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--use", metavar="NAME")
    ap.add_argument("--unuse", metavar="NAME")
    ap.add_argument("--account-id")
    a = ap.parse_args(argv)
    if a.key_setup:
        import getpass
        print("  Hyperprop: Settings > API keys > Personal Keys > Create Key (Read and write). Paste it here (it stays hidden), Enter.")
        try:
            p = save_key(getpass.getpass("  key: "))
        except ValueError as e:
            print(f"  [FIX] {e}. Nothing saved.")
            return 1
        k = load_key() or ""
        print(f"  [OK] Key ending ..{k[-4:]} saved in {KEY_SHOWN} (outside the bot folder). It is never shown or sent anywhere but "
              "api.hyperprop.com.")
        r = check()
        if not r.get("ok"):
            print(f"  [FIX] {r.get('error')}")
            return 1
        print(f"  [OK] Hyperprop answered: {r.get('accounts', 0)} account(s) reachable: "
              + ", ".join(f"..{str(x)[-4:]}" for x in r.get("_ids") or []) + ". Add one: TRADE_HOME > 1 > H.")
        return 0
    if a.forget_key:
        try:
            os.remove(key_path())
        except OSError:
            pass
        print("  [OK] Hyperprop key deleted from this PC.")
        return 0
    if a.use or a.unuse:
        r = use_slot(a.use or a.unuse, a.account_id, remove=bool(a.unuse))
        print("  " + (r.get("say") or "") if r["ok"] else f"  [FIX] {r['error']}")
        return 0 if r["ok"] else 1
    if a.check:
        r = check()
        r.pop("_ids", None)
        print(json.dumps(r, indent=1))
        return 0
    from . import rapid as rp
    rows = [(sl, rp.read(rp.slot_path(sl))) for sl in rp.SLOTS]
    print(json.dumps({"key_set": load_key() is not None, "key_file": KEY_SHOWN,
                      "slots": {sl: {"broker": (b or {}).get("broker") or "ninjatrader", "armed": bool((b or {}).get("armed"))}
                                for sl, b in rows if b}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
