"""PC DATA DOCK (wave-datadock 2026-12-02). On 12-02 an ATLAS long hit its 8R target on three accounts, the owner moved the
ATLAS funded stop by hand and got out at $0, and the bot's record stayed stuck open. The cloud could not see WHY: it only gets
the public status post. Every evening the PC now sends the day's raw evidence to the cloud, on its own git branch `pc-data`
of the repo the PC updates from (update_source.json, remote "olympus"), so Claude can replay what happened.

What one day is (days/YYYY-MM-DD/ on branch pc-data; the CME day 18:00 ET the evening before -> 17:00 ET):
  trades.jsonl.gz     every ledger row of the day, every bot / account (engine/datapipe.ledger_rows + its 15-min archive)
  fills.jsonl.gz      every order the bots sent to NinjaTrader (entry / stop / target / close): send, fill, price, slippage
  orders.jsonl.gz     NinjaTrader's own order states (outgoing\\ files, archived in logs/exec_audit/orders.jsonl) + the
                      adapter's legs (logs/exec_audit/legs.json) of the day
  oif.log.gz          the day's lines of the adapter's order-instruction log (logs/ninjatrader_oif*.log): every PLACE / CHANGE /
                      CANCEL / CLOSEPOSITION the bot wrote, in order
  nt_log.txt.gz       NinjaTrader's own log (Log tab: <NinjaTrader 8>\\log\\log.*.txt) lines of the day about orders, executions,
                      positions, rejects, connections (when readable)
  botlog.jsonl.gz     the bot's own log (its "risk log": routed / NOT routed / held / stop moved / kill / feed stale ...),
                      collected from the running server every ops tick (GET /api/live/state, read-only) because it lives in memory
  server.log.gz       the day's logs/server-YYYYMMDD.log lines about orders, risk, errors (keyword filter, no poll noise)
  decisions.jsonl.gz  the Brain's "why no trade" + every entry an ATLAS lane / the bot held back
  risk.json.gz        circuit breaker, risk alarm, live guard, ATLAS twin, every adapter's open legs at pack time
  pc_audit.json.gz    the last PC_SETUP report (tools/pc_setup.py: Windows hardening items + diagnostics), when <= 8 days old
  bars/<ROOT>_<tf>.csv.gz   NinjaTrader 1m / 5m bars of the day (MNQ / NQ / MES / ES)
  manifest.json       sizes, rows, what was withheld and why, code version, lanes seen
NEVER SENT TO A PUBLIC REPO (push_block, 2026-12-26): packed on the PC, not pushed, until the repo is private.
SANITIZED as well: every account id / name becomes its LANE (lit / atlas / b25k_2 / rapid / blitz ...; one the
PC cannot place = "acct_xxxx", a 4-hex hash), no balances / cash / net liq, no file paths, no user / computer names, no e-mails,
never the live phrase. A last check scans every file again; a file that still holds an MFFU-style id, a known account name, an
e-mail or a user path is WITHHELD (not pushed; the manifest says so). Size: < 5 MB a day (each file capped, the noisiest dropped
first); days older than 30 are pruned (the branch is ONE orphan commit, force-with-lease on pc-data only: no history grows).

Schedule: maybe_run() from the 5-minute ops task (engine/ops_checks.tick, next to the data pipe): every tick it copies the bot
log's new lines (cheap, local); from 17:02 ET on a weekday (catch-up any time outside 01:50-16:00 ET), ONLY when every account is
flat (engine/autoupdate.files_flat_reason: fails closed), it starts ONE detached low-priority child that packs the day and pushes.
Windows only (LE_PCDOCK=1 forces it elsewhere, LE_PCDOCK=0 turns it off). Never trades, arms, routes or changes a setting; never
raises into its caller. Git: the PC's saved sign-in for the backup repo (never prompts), a private scratch git dir
(data/pc_dock_pub.git, gitignored), plumbing only: the project's own .git is never written.

    python -X utf8 -m engine.pc_dock run [--day 2026-12-02] [--no-push]
    python -X utf8 -m engine.pc_dock status
Cloud: python tools/pc_data.py [--day 2026-12-02]. Tests: tests/test_pc_dock.py. docs/PC_DATA_DOCK.md.
"""
from __future__ import annotations

import datetime as dt
import glob
import hashlib
import json
import os
import re
import sys
import time

from . import datapipe as dp

ROOT = dp.ROOT
ET = dp.ET
VERSION = 1
BRANCH = "pc-data"
_BRANCH_RE = re.compile(r"^pc-data$")                  # the dock only ever writes the branch pc-data
SCRATCH_REL = os.path.join("data", "pc_dock_pub.git")
WORK = os.path.join(ROOT, "logs", "pc_dock")           # logs/ is gitignored: state, local day copies, collected bot log
KEEP_DAYS = 30                                         # on the branch and locally
DAY_CAP = 5_000_000                                    # bytes a day (all files, compressed)
FILE_CAP = 1_500_000                                   # bytes a file (compressed)
RAW_CAP = 12_000_000                                   # bytes of raw text read from one log before compressing
DUE_FROM = 17 * 60 + 2                                 # ET minutes: after CME's 17:00 close
BLACKOUT = (110, 960)                                  # weekdays 01:50-16:00 ET: no catch-up runs in the session
HALT_FORCE = (17 * 60 + 30, 18 * 60)                   # red team: CME is shut 17:00-18:00 ET, so from 17:30 the day is packed
                                                       # even when a record looks open (a stuck record is the day we need most)
MAX_TRIES = 3
STALE_LOCK_S = 3600
ROOTS = ("MNQ", "NQ", "MES", "ES")
DROP_ORDER = ("server.log.gz", "nt_log.txt.gz", "bars/MES_1m.csv.gz", "bars/ES_1m.csv.gz", "botlog.jsonl.gz",
              "decisions.jsonl.gz", "bars/MES_5m.csv.gz", "bars/ES_5m.csv.gz")       # dropped first when a day is over DAY_CAP
_COMMIT_ENV = {"GIT_AUTHOR_NAME": "olympus-pc-dock", "GIT_AUTHOR_EMAIL": "pc@liquidity-engine.local",
               "GIT_COMMITTER_NAME": "olympus-pc-dock", "GIT_COMMITTER_EMAIL": "pc@liquidity-engine.local"}
_MOVED = ("stale info", "rejected", "fetch first", "non-fast-forward")
README = (b"# OLYMPUS PC data dock\n\nOne folder per CME day under days/YYYY-MM-DD/: the bots' trades, orders, fills, NinjaTrader's "
          b"log, the bot's risk log, bars. Written by the PC (engine/pc_dock.py), read by Claude (tools/pc_data.py). Accounts are "
          b"named by lane (lit / atlas / b25k_2 / rapid ...), never by id. Last 30 days only.\n")


# ================================================================================================ lanes + the sanitizer
_FIRM_RX = re.compile(r"(?i)mffu|mff|ffn|ffun|apex|tpt|topstep|lucid|takeprofit")


def _safe_lane(lane: str) -> str:
    """red team (wave-datadock-rt 2026-12-02): a lane made from a file name or a state key is published as-is (manifest "lanes",
    account fields). One that could be (part of) an account id (4+ digits in a row, a prop-firm word) becomes acct_xxxx."""
    lane = str(lane or "")
    if re.search(r"\d{4}", lane) or _FIRM_RX.search(lane):
        return hash_lane(lane)
    return lane


def _lane_of_stem(stem: str) -> str:
    """data/live_state<suffix>.json -> its lane name (never part of an account name: see _safe_lane)."""
    suf = stem[len("live_state"):].lstrip("_").lower()
    base, dot, rest = suf.partition(".")           # live_state_acctb.eval_<Name>.json (ATLAS's kept eval file) -> atlas_eval
    if dot:
        lane = _lane_of_stem("live_state_" + base) if base else "lit"
        return _safe_lane(lane + ("_eval" if rest.startswith("eval") else "_old"))
    return _safe_lane(_lane_of_stem_raw(suf))


def _lane_of_stem_raw(suf: str) -> str:
    if not suf:
        return "lit"
    if suf == "acctb":
        return "atlas"
    if suf.startswith("acctr"):
        return "rapid" + re.sub(r"[^a-z0-9_]", "", suf[5:])
    if suf == "acctc":
        return "blitz"
    m = re.fullmatch(r"acct(.+)x", suf)                 # combo25 ATLAS lane on an extra account: live_state_acct<id>x.json
    if m:
        return re.sub(r"[^a-z0-9_]", "", m.group(1)) or "acct"
    return re.sub(r"[^a-z0-9_]", "", suf)[:24] or "acct"


_NAME_KEYS = {"nt_account", "account", "broker_account", "acct_name", "account_name", "accountname", "nt_name", "funded_name",
              "eval_name", "broker"}


def _looks_id(s) -> bool:
    s = str(s or "").strip()
    return len(s) >= 5 and bool(re.search(r"\d", s)) and not s.lower().startswith(("sim", "playback", "backtest"))


def hash_lane(name: str) -> str:
    return "acct_" + hashlib.sha256(str(name).strip().upper().encode("utf-8")).hexdigest()[:4]


def lane_map(root: str = ROOT, folder: str | None = None, extra_names=()) -> dict:
    """{account name: lane} of every account this PC knows. Lanes from the state files (main = lit, acctb = atlas, acctr = rapid,
    acctc = blitz, acct<id>x = <id>, the main state's accounts{} = their PC ids); any other known name (engine/datapipe.known_names:
    accounts.json, the NinjaTrader allowlist, NinjaTrader's account list) = acct_<4 hex>. Never raises."""
    out: dict = {}

    def put(name, lane):
        if isinstance(name, str) and _looks_id(name):
            out.setdefault(name.strip(), _safe_lane(lane))
    try:
        for p in sorted(glob.glob(os.path.join(root, "data", "live_state*.json"))):
            stem = os.path.basename(p)[:-5]
            if ".corrupt" in stem or stem.endswith(".tmp"):
                continue
            st = dp._read_json(p, {}) or {}
            if not isinstance(st, dict):
                continue
            lane = _lane_of_stem(stem)
            accts = st.get("accounts") if isinstance(st.get("accounts"), dict) else {}
            for aid, blob in accts.items():
                for k in _NAME_KEYS:
                    put((blob or {}).get(k) if isinstance(blob, dict) else None, re.sub(r"[^a-z0-9_]", "", str(aid).lower()) or "acct")
            for k in _NAME_KEYS:
                put(st.get(k), lane)
                put((st.get("cfg") or {}).get(k) if isinstance(st.get("cfg"), dict) else None, lane)
        for fn, lane in (("account_b.json", "atlas"), ("account_c.json", "blitz")):
            b = dp._read_json(os.path.join(root, "data", fn), {}) or {}
            if isinstance(b, dict):
                for k in _NAME_KEYS:
                    put(b.get(k), lane)
    except Exception:
        pass
    names = set(extra_names or ())
    try:
        names |= dp.known_names(root, folder)
    except Exception:
        pass
    for n in names:
        if _looks_id(n) and n.strip() not in out:
            out[n.strip()] = hash_lane(n)
    return out


_MFFU_RX = re.compile(r"(?i)(?<![A-Za-z0-9])(?:MFFU|MFF|FFN|FFUN|APEX|TPT|TOPSTEP|LUCID|TAKEPROFIT)[A-Za-z0-9_-]*\d[A-Za-z0-9_-]*")
_GENERIC_RX = re.compile(r"\b(?=[A-Za-z0-9_-]*\d{4})(?=[A-Za-z0-9_-]*[A-Za-z])[A-Za-z][A-Za-z0-9_-]{5,}\b")
_KEEP_RX = re.compile(r"^(?:LE1\d{8,}[A-Za-z0-9]*|LE\d{9,11}[A-Za-z0-9]*|oif_le_\w+|Sim\d+|Playback\d+|Backtest\d*|server-\d+|"
                      r"log\.\d+.*|M?NQ[A-Z]?\d*|M?ES[A-Z]?\d*|utf\d+|sha\d+)$", re.I)
_MASKED = re.compile(r"\.\.\.(\d{4})\b")                 # engine/datapipe.mask: "...1234" (the last 4)
_USERDIR = re.compile(r"(?i)([A-Za-z]:[\\/]+(?:Users|Documents and Settings)[\\/]+)[^\\/\n\"']+|(/(?:home|Users)/)[^/\s\"']+")
_PATHS = re.compile(r"\b[A-Za-z]:[\\/][^\s\"'<>|;,()]*|\\\\[^\s\\]+\\[^\s\"';,()]*|/(?:home|Users|tmp|root|mnt|var|opt)/[^\s;,'\"()]*")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
# structured account fields (a numeric-only id the generic rule would miss): NinjaTrader's "Account='...'", an OIF command's
# 2nd field, the OIF audit log's account column
_ACCT_FIELD = re.compile(r"(?i)(\baccount(?:name)?\s*[=:]\s*['\"]?)([^'\"\s,;|)]+)")
_OIF_CMD = re.compile(r"\b(PLACE|CHANGE|CANCEL|CLOSEPOSITION|REVERSEPOSITION|CANCELALLORDERS|CLOSESTRATEGY);([^;\s]+)")
_ORDER_ACCT = re.compile(r"(Order\s*=\s*'[^'/]*/)([^'\s]+)")              # NinjaTrader: Order='<id>/<account>'
_OIF_COL = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} ET\s+)(\S+)(?=\s+oif_)")
DROP_KEYS = set(dp.DROP_KEYS) | {"owner", "owner_name", "user", "username", "user_name", "userprofile", "hostname", "computername",
                                 "mail", "e_mail", "ip", "url", "webhook_url", "chat_id", "bot_token", "pk", "priv", "private_key"}
ACCOUNT_KEYS = set(dp.ACCOUNT_KEYS) | _NAME_KEYS


class Sanitizer:
    """Account ids / names -> lanes, everything personal out. text() for a log line, obj() for JSON, leaks() = the last check."""

    def __init__(self, lanes: dict | None = None, env=None, extra_secrets=()):
        self.lanes = {k: v for k, v in (lanes or {}).items() if k}
        self._names = sorted(self.lanes, key=len, reverse=True)
        self._rx = re.compile("|".join(re.escape(n) for n in self._names), re.I) if self._names else None
        self._lower = {n.lower(): v for n, v in self.lanes.items()}
        l4: dict = {}
        for n, v in self.lanes.items():
            k = re.sub(r"[^A-Za-z0-9]", "", n)[-4:]
            l4.setdefault(k, set()).add(v)
        self._l4 = {k: (next(iter(v)) if len(v) == 1 else "acct") for k, v in l4.items()}
        e = os.environ if env is None else env
        sec = {str(e.get(k) or "").strip() for k in ("USERNAME", "USER", "COMPUTERNAME", "USERDOMAIN", "LOGNAME")}
        sec |= {str(s).strip() for s in extra_secrets or ()}
        try:
            ph = dp._phrase()
            if ph:
                sec.add(ph)
        except Exception:
            pass
        self.secrets = sorted({s for s in sec if len(s) >= 4 and s.lower() not in ("user", "root", "admin", "runner", "system",
                                                                                   "owner", "home", "workgroup")},
                              key=len, reverse=True)
        self._sec_rx = [re.compile(r"(?<![A-Za-z0-9])" + re.escape(x) + r"(?![A-Za-z0-9])", re.I) for x in self.secrets]

    def lane(self, name) -> str:
        s = str(name or "").strip()
        if not s:
            return ""
        if s.lower().startswith(("sim", "playback", "backtest")) or s.lower() in ("paper", "none", "-"):
            return s
        if s.lower() in self._lower:
            return self._lower[s.lower()]
        m = _MASKED.fullmatch(s)
        if m:
            return self._l4.get(m.group(1), "acct")
        return self.text(s) if not _looks_id(s) else hash_lane(s)

    def _id(self, s: str) -> str:
        """One account field: its lane, Sim / a lane name kept, any other id-like value hashed."""
        x = s.strip()
        if x.lower() in self._lower:
            return self._lower[x.lower()]
        if x.lower().startswith(("sim", "playback", "backtest")) or not _looks_id(x) or x.lower().startswith("acct_"):
            return s
        m = _MASKED.fullmatch(x)
        return self._l4.get(m.group(1), "acct") if m else hash_lane(x)

    def text(self, s) -> str:
        s = str(s if s is not None else "")
        s = _OIF_COL.sub(lambda m: m.group(1) + self._id(m.group(2)), s)
        s = _OIF_CMD.sub(lambda m: m.group(1) + ";" + self._id(m.group(2)), s)
        s = _ACCT_FIELD.sub(lambda m: m.group(1) + self._id(m.group(2)), s)
        s = _ORDER_ACCT.sub(lambda m: m.group(1) + self._id(m.group(2)), s)
        if self._rx is not None:
            s = self._rx.sub(lambda m: self._lower.get(m.group(0).lower(), "acct"), s)
        s = _MASKED.sub(lambda m: self._l4.get(m.group(1), "acct"), s)
        for rx in self._sec_rx:
            s = rx.sub("<x>", s)
        s = _USERDIR.sub(lambda m: (m.group(1) or m.group(2)) + "<user>", s)
        s = _PATHS.sub("<path>", s)
        s = _EMAIL.sub("<email>", s)
        s = _MFFU_RX.sub(lambda m: hash_lane(m.group(0)), s)
        s = _GENERIC_RX.sub(lambda m: m.group(0) if _KEEP_RX.match(m.group(0)) else hash_lane(m.group(0)), s)
        return s

    def obj(self, o, key: str = ""):
        k = str(key or "").lower()
        if isinstance(o, dict):
            out = {}
            for kk, v in o.items():
                lk = str(kk).lower()
                if lk in DROP_KEYS:
                    continue
                nk = self.text(kk) if isinstance(kk, str) else kk
                out[nk] = self.obj(v, lk)
            return out
        if isinstance(o, (list, tuple)):
            return [self.obj(v, k) for v in o]
        if isinstance(o, str):
            return self.lane(o) if k in ACCOUNT_KEYS else self.text(o)
        return o

    def leaks(self, data: bytes) -> list:
        """What would still leak from this file ([] = clean). Gzip is opened first."""
        try:
            s = dp.ungz(data).decode("utf-8", "replace")
        except Exception:
            return ["unreadable"]
        out = []
        low = s.lower()
        for n in self._names:
            if n.lower() in low:
                out.append("an account name")
                break
        if _MFFU_RX.search(s):
            out.append("an MFFU-style id")
        if _EMAIL.search(s):
            out.append("an e-mail")
        if _USERDIR.search(s.replace("<user>", "")):
            out.append("a user folder")
        if any(rx.search(s) for rx in self._sec_rx):
            out.append("a user / computer name or the phrase")
        return out


# ================================================================================================ the day's files
def day_window(day: str) -> tuple:
    lo = int(dt.datetime.combine(dt.date.fromisoformat(day) - dt.timedelta(days=1), dt.time(18, 0), ET).timestamp())
    return lo, lo + 23 * 3600


def _in_day(t, day) -> bool:
    try:
        return dp.trading_day(int(float(t))) == day
    except (TypeError, ValueError):
        return False


_STAMP = re.compile(r"^(\d{4}-\d{2}-\d{2})[ T](\d{2}):(\d{2}):(\d{2})")


def _line_t(ln: str):
    m = _STAMP.match(ln)
    if not m:
        return None
    try:
        return int(dt.datetime(*map(int, m.group(1).split("-")), int(m.group(2)), int(m.group(3)), int(m.group(4)),
                               tzinfo=ET).timestamp())
    except ValueError:
        return None


def _read_tail(path: str, cap: int = RAW_CAP) -> str:
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            n = fh.tell()
            fh.seek(max(0, n - cap))
            return fh.read().decode("utf-8", "replace")
    except OSError:
        return ""


def oif_lines(day: str, root: str = ROOT) -> list:
    """The day's lines of every adapter's OIF audit log ("YYYY-MM-DD HH:MM:SS ET  <account>  <file>  <command>"), oldest first."""
    out = []
    for p in sorted(glob.glob(os.path.join(root, "logs", "ninjatrader_oif*.log"))):
        lane = os.path.basename(p)[len("ninjatrader_oif"):-len(".log")].lstrip("_-") or "main"
        for ln in _read_tail(p).splitlines():
            t = _line_t(ln)
            if t is not None and _in_day(t, day):
                out.append((t, f"[{lane}] {ln.rstrip()}"))
    return [x for _t, x in sorted(out, key=lambda x: x[0])]


_NT_KEY = re.compile(r"order|execution|position|fill|reject|cancel|\bATI\b|automated trading|LE1\d{9}|account|connect|"
                     r"disconnect|stop|target|flatten|error|failed|instrument|strategy", re.I)


def nt_log_lines(day: str, folder: str | None = None) -> list:
    """NinjaTrader's own log lines of the day (Log tab files log.*.txt; lines start "YYYY-MM-DD HH:MM:SS:mmm|..."), filtered to
    orders / executions / positions / rejects / connections. [] when NinjaTrader's folder is not readable here."""
    try:
        from .ninjatrader import default_folder
        folder = folder or default_folder()
    except Exception:
        return []
    lo, hi = day_window(day)
    out = []
    try:
        fs = [p for p in glob.glob(os.path.join(folder, "log", "log.*.txt")) if os.path.getmtime(p) >= lo - 3600]
    except Exception:
        fs = []
    for p in sorted(fs, key=os.path.getmtime)[-6:]:
        for ln in _read_tail(p, RAW_CAP // 2).splitlines():
            t = _line_t(ln)
            if t is not None and lo <= t < hi and _NT_KEY.search(ln):
                out.append((t, ln.rstrip()))
    seen, res = set(), []
    for t, ln in sorted(out, key=lambda x: x[0]):
        if ln not in seen:
            seen.add(ln)
            res.append(ln)
    return res


_SRV_KEY = re.compile(r"rout|order|fill|entry|stop|target|flat|held|block|kill|arm|risk|breaker|guard|stale|error|exception|"
                      r"traceback|fail|refus|reject|atlas|zlarior|lit\b|blitz|rapid|supervisor|restart|hand|close|exit|ninja", re.I)


def server_lines(day: str, root: str = ROOT) -> list:
    p = os.path.join(root, "logs", f"server-{day.replace('-', '')}.log")
    return [ln.rstrip() for ln in _read_tail(p).splitlines() if ln.strip() and _SRV_KEY.search(ln)]


def order_rows(day: str, root: str = ROOT, exec_store: str | None = None) -> list:
    es = exec_store or os.path.join(root, "logs", "exec_audit")
    out = []
    for r in dp._jl_read(os.path.join(es, "orders.jsonl")):
        o = re.match(r"^LE(\d{9,11})", str(r.get("id") or ""))
        if (o and _in_day(o.group(1), day)) or (not o and _in_day(r.get("seen"), day)):
            out.append({"src": "nt_order_state", **r})
    for k, v in sorted((dp._read_json(os.path.join(es, "legs.json"), {}) or {}).items()):
        if not isinstance(v, dict):
            continue
        o = re.match(r"^LE(\d{9,11})", str(k))
        t = o.group(1) if o else (v.get("sent_at") or v.get("entry_t") or v.get("t"))
        if _in_day(t, day):
            out.append({"src": "adapter_leg", "id": k, **v})
    for p in sorted(glob.glob(os.path.join(root, "logs", "atlas_exec_fills*.jsonl"))):
        for r in dp._jl_read(p):
            if _in_day(r.get("t") or r.get("entry_t") or r.get("fill_t"), day):
                out.append({"src": "atlas_exec_fill", **r})
    return out


def risk_block(day: str, root: str = ROOT) -> dict:
    lg = os.path.join(root, "logs")
    out = {"day": day}
    for k, p in (("breaker", os.path.join(lg, "risk", "breaker.json")), ("risk_alarm", os.path.join(lg, "risk_alarm.json")),
                 ("live_guard", os.path.join(lg, "live_guard.json")), ("atlas_twin", os.path.join(lg, "exec_audit", "atlas_twin.json")),
                 ("arm_daily", os.path.join(lg, "arm_daily.json")), ("faults", os.path.join(lg, "faults.json"))):
        v = dp._read_json(p, None)
        if v is not None:
            out[k] = v
    legs = {}
    for p in sorted(glob.glob(os.path.join(root, "data", "ninjatrader_state*.json"))):
        st = dp._read_json(p, {}) or {}
        if isinstance(st, dict):
            stem = os.path.basename(p)[len("ninjatrader_state"):-5].lstrip("_") or "main"
            legs[stem] = {"legs": st.get("legs"), "saved_at": st.get("saved_at")}
    out["adapter_legs_now"] = legs
    opens = {}
    for p in sorted(glob.glob(os.path.join(root, "data", "live_state*.json"))):
        st = dp._read_json(p, {}) or {}
        if isinstance(st, dict) and (st.get("open_routed") or st.get("open")):
            opens[_lane_of_stem(os.path.basename(p)[:-5])] = {"open_routed": st.get("open_routed"), "open": st.get("open")}
    out["open_records_now"] = opens
    return out


def _bars(day: str, folder: str | None = None, frames: dict | None = None) -> dict:
    try:
        fr = frames if frames is not None else dp.bar_frames(folder)
        fr = {k: v for k, v in fr.items() if k[0] in ROOTS}
        return dp.day_bars(day, fr)
    except Exception:
        return {}


def _bar_info(path: str, b: bytes) -> dict:
    """e5-datapath 2026-12-02: rows / first / last of a bars/ file, the fields tools/data_pull.gather needs to import the day
    (the ntfy route's datapipe.manifest has them; without them a pc-data day was never imported). {} for other files / bad bytes."""
    if not path.startswith("bars/"):
        return {}
    try:
        from . import pcbars
        f = pcbars.decode(b)
        return {"rows": int(len(f)), "first": int(f["time"].min()) if len(f) else None, "last": int(f["time"].max()) if len(f) else None}
    except Exception:  # noqa: BLE001
        return {}


def _lines_gz(lines) -> bytes:
    return dp.gz(("\n".join(lines) + ("\n" if lines else "")).encode("utf-8"))


def _cap_lines(lines: list, cap: int = FILE_CAP) -> tuple:
    """(gz bytes, kept, cut): the NEWEST lines kept when the file is over cap (the close of the day matters most)."""
    b = _lines_gz(lines)
    n = len(lines)
    while len(b) > cap and n > 10:
        n = int(n * 0.7)
        b = _lines_gz(lines[-n:])
    return b, n, len(lines) - n


PC_AUDIT_REL = os.path.join("logs", "pc_setup", "report.json")
PC_AUDIT_FRESH_S = 8 * 86400


def pc_audit(root: str = ROOT, now=None) -> dict | None:
    """night-pcsetup: tools/pc_setup.py's cloud report (every Windows hardening item + read-only diagnostics, no paths / names),
    at most 8 days old. None = no recent report."""
    now = time.time() if now is None else now
    try:
        with open(os.path.join(root, PC_AUDIT_REL), encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) and now - float(d.get("t") or 0) <= PC_AUDIT_FRESH_S else None


def build_day(day: str, root: str = ROOT, folder: str | None = None, now=None, san: Sanitizer | None = None,
              frames: dict | None = None, exec_store: str | None = None, work: str | None = None, extra: dict | None = None) -> dict:
    """{path inside days/<day>/: bytes}, sanitized, capped, leak-checked, manifest.json last."""
    now = int(now if now is not None else time.time())
    w = work or WORK
    san = san or Sanitizer(lane_map(root, folder))
    files: dict = {}
    counts: dict = {}
    withheld: dict = {}

    def jl(name, rows):
        rows = [san.obj(r) for r in rows]
        counts[name.split(".")[0]] = len(rows)
        lines = [json.dumps(r, sort_keys=True, default=str, ensure_ascii=False) for r in rows]
        b, kept, cut = _cap_lines(lines)
        if cut:
            withheld[name] = f"{cut} oldest rows cut (size)"
        files[name] = b

    def txt(name, lines):
        lines = [san.text(x)[:600] for x in lines]
        counts[name.split(".")[0]] = len(lines)
        b, kept, cut = _cap_lines(lines)
        if cut:
            withheld[name] = f"{cut} oldest lines cut (size)"
        files[name] = b

    def safe(fn, *a, default=None, **kw):
        try:
            return fn(*a, **kw)
        except Exception as e:  # noqa: BLE001
            withheld.setdefault("errors", []).append(f"{getattr(fn, '__name__', 'step')}: {e.__class__.__name__}")
            return default
    rows = safe(dp.ledger_rows, root, exec_store, default=[]) or []
    rows += dp._jl_read(os.path.join(dp.WORK, dp.ARCHIVE)) if root == ROOT else []
    jl("trades.jsonl.gz", safe(dp.day_trades, day, rows, (), default=[]) or [])
    jl("fills.jsonl.gz", safe(dp.day_fills, day, root, exec_store, (), default=[]) or [])
    jl("orders.jsonl.gz", safe(order_rows, day, root, exec_store, default=[]) or [])
    jl("botlog.jsonl.gz", dp._jl_read(os.path.join(w, "botlog", f"{day}.jsonl")))
    jl("decisions.jsonl.gz", safe(dp.day_decisions, day, root, exec_store, (), default=[]) or [])
    txt("oif.log.gz", safe(oif_lines, day, root, default=[]) or [])
    txt("nt_log.txt.gz", safe(nt_log_lines, day, folder, default=[]) or [])
    txt("server.log.gz", safe(server_lines, day, root, default=[]) or [])
    files["risk.json.gz"] = dp.gz(json.dumps(san.obj(safe(risk_block, day, root, default={}) or {}), sort_keys=True,
                                             default=str).encode("utf-8"))
    pa = safe(pc_audit, root, now, default=None)      # night-pcsetup 2026-12-15: the PC_SETUP report (scrubbed at the source)
    if pa:
        files["pc_audit.json.gz"] = dp.gz(json.dumps(san.obj(pa), sort_keys=True, default=str).encode("utf-8"))
    for p, b in _bars(day, folder, frames).items():
        files[p] = b
    # the last check: anything that still leaks is withheld
    for p in list(files):
        if p.startswith("bars/"):
            continue
        bad = san.leaks(files[p])
        if bad:
            withheld[p] = "withheld by the privacy check: " + ", ".join(bad)
            del files[p]
    # the size cap
    total = sum(len(b) for b in files.values())
    for p in DROP_ORDER:
        if total <= DAY_CAP - 20_000:
            break
        if p in files:
            total -= len(files.pop(p))
            withheld[p] = "dropped (day over the size cap)"
    for p in [p for p in files if len(files[p]) > FILE_CAP]:
        withheld[p] = "dropped (file over its cap)"
        del files[p]
    lo, hi = day_window(day)
    m = {"v": VERSION, "day": day, "made_t": now, "partial": now < hi, "files": {p: {"bytes": len(b), "sha256":
         hashlib.sha256(b).hexdigest()[:16], **_bar_info(p, b)} for p, b in sorted(files.items())}, "counts": counts, "withheld": withheld,
         "chart": safe(dp.chart_contracts, folder, default={}) or {},          # e5-datapath: the cloud's import needs the contract
         "lanes": sorted(set(san.lanes.values())), "code": safe(dp._code_version, root),
         "privacy": "accounts named by lane; no balances, paths, e-mails, user names; leak-checked"}
    if extra:
        m.update(san.obj(extra))
    mb = json.dumps(m, indent=1, sort_keys=True, default=str).encode("utf-8")
    if san.leaks(mb):                                   # red team: the manifest is checked too (lanes / withheld texts)
        m["lanes"], m["withheld"] = [], {k: "withheld (privacy)" for k in withheld}
        m["chart"] = {k: v for k, v in (m.get("chart") or {}).items() if not san.leaks(json.dumps(v).encode("utf-8"))}
        mb = json.dumps(m, indent=1, sort_keys=True, default=str).encode("utf-8")
    files["manifest.json"] = mb
    return files


# ================================================================================================ local copies
def write_local(day: str, files: dict, days_dir: str):
    import shutil
    d = os.path.join(days_dir, day)
    shutil.rmtree(d, ignore_errors=True)
    for p, b in files.items():
        fp = os.path.join(d, *p.split("/"))
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp, "wb") as fh:
            fh.write(b)


def cutoff(now, keep: int = KEEP_DAYS) -> str:
    return (dt.datetime.fromtimestamp(int(now), ET).date() - dt.timedelta(days=keep)).isoformat()


def prune_local(days_dir: str, now, keep: int = KEEP_DAYS) -> list:
    import shutil
    cut, gone = cutoff(now, keep), []
    for d in glob.glob(os.path.join(days_dir, "????-??-??")):
        if os.path.basename(d) < cut:
            shutil.rmtree(d, ignore_errors=True)
            gone.append(os.path.basename(d))
    return sorted(gone)


def local_files(days_dir: str, since: str) -> dict:
    out = {}
    for d in sorted(glob.glob(os.path.join(days_dir, "????-??-??"))):
        day = os.path.basename(d)
        if day < since:
            continue
        for fp in glob.glob(os.path.join(d, "**", "*"), recursive=True):
            if os.path.isfile(fp):
                rel = os.path.relpath(fp, d).replace(os.sep, "/")
                with open(fp, "rb") as fh:
                    out[f"days/{day}/{rel}"] = fh.read()
    return out


# ================================================================================================ never to a public repo
_GH_RE = re.compile(r"^(?:https?://(?:[^/@]*@)?github\.com/|ssh://git@github\.com/|git@github\.com:)([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", re.I)
_GH_API = "https://api.github.com/repos/%s/%s"


def _anon_status(url: str) -> int:
    """HTTP status of a GET without any sign-in (urllib sends no saved login). Raises when there is no answer."""
    import urllib.error
    import urllib.request
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "pc-dock"}), timeout=15) as r:
            return int(r.status)
    except urllib.error.HTTPError as e:
        return int(e.code)


def push_block(url: str, status_fn=None) -> tuple:
    """(None, "") = this place may get the day; else (kind, why). wave 2026-12-26: a day holds the PC's trades and fills, so it
    never goes to a repo a stranger can read. Asked before EVERY push, without a sign-in: GitHub answers 404 for a private repo,
    200 for a public one. Fails closed: no clear answer = no push. A folder on this PC is fine. No switch overrides this."""
    u = str(url or "").strip()
    if os.path.isdir(u):
        return None, ""
    m = _GH_RE.match(u)
    if not m:
        return "unknown", "cannot tell whether this place is private"
    try:
        code = int((status_fn or _anon_status)(_GH_API % m.groups()))
    except Exception as e:  # noqa: BLE001
        return "unknown", f"cannot tell whether the repo is private ({e.__class__.__name__})"
    if code == 404:
        return None, ""
    if code == 200:
        return "public", "the repo is public: the day stays on this PC"
    return "unknown", f"cannot tell whether the repo is private (GitHub answered {code})"


# ================================================================================================ git: one orphan commit, force-with-lease
def push(days_dir: str, url: str, now=None, git_dir: str | None = None, branch: str = BRANCH, keep: int = KEEP_DAYS,
         g=None, status_fn=None) -> dict:
    """Rebuild branch pc-data as ONE orphan commit: the branch's days still inside `keep` + every local day (local wins), README;
    days older than `keep` dropped. --force-with-lease on the tip just read (a moved branch: re-read once). Only pc-data.
    Objects already on the remote are never sent again (the old tip is known locally). Returns {"ok", ...}. Never raises."""
    t0 = time.monotonic()
    now = int(now if now is not None else time.time())
    try:
        if not _BRANCH_RE.match(str(branch or "")):
            return {"ok": False, "error": f"refused: the dock only writes the branch '{BRANCH}', never '{branch}'"}
        if not url:
            return {"ok": False, "error": "no backup repo (update_source.json)"}
        kind, why = push_block(url, status_fn)
        if kind:
            return {"ok": False, "blocked": kind, "error": why}
        g = g or dp.Git(git_dir or os.path.join(ROOT, SCRATCH_REL))
        err = dp.ensure_scratch(g)
        if err:
            return {"ok": False, "error": err}
        cut = cutoff(now, keep)
        res: dict = {}
        for attempt in (1, 2):
            tip, terr = dp.remote_tip(g, url, branch)
            if tip is None:
                return {"ok": False, "error": f"backup repo not reachable: {terr}", "attempts": attempt}
            if tip:
                c, _o, _e = g.run(["cat-file", "-e", f"{tip}^{{commit}}"])
                if c:
                    ferr = dp.fetch_tip(g, url, tip, branch)
                    if ferr:
                        return {"ok": False, "error": ferr, "attempts": attempt}
            have = dp.tree_of(g, tip) if tip else {}
            idx = os.path.join(g.git_dir, "pcd_index")
            ienv = dp._git_env(False, {"GIT_INDEX_FILE": idx})
            try:
                os.remove(idx)
            except OSError:
                pass
            c, _o, e = g.run(["read-tree", "--empty"], env=ienv)
            if c:
                return {"ok": False, "error": "read-tree failed: " + dp._redact(e)}
            entries, dropped = {}, set()
            for path, blob in have.items():
                m = re.match(r"days/(\d{4}-\d{2}-\d{2})/", path)
                if m and m.group(1) < cut:
                    dropped.add(m.group(1))
                    continue
                entries[path] = blob
            local = local_files(days_dir, cut)
            for day in {p.split("/")[1] for p in local}:      # a local day replaces the branch's copy of it entirely
                entries = {p: b for p, b in entries.items() if not p.startswith(f"days/{day}/")}
            todo = {"README.md": README, **local}
            for path, data in sorted(todo.items()):
                if path.startswith("/") or ".." in path.split("/") or "\\" in path or "\n" in path:
                    continue
                c, blob, e = g.run(["hash-object", "-w", "--stdin"], inp=bytes(data))
                if c or len(blob) < 40:
                    return {"ok": False, "error": "hash-object failed: " + dp._redact(e)}
                entries[path] = blob
            info = "".join(f"100644 blob {b}\t{p}\n" for p, b in sorted(entries.items()))
            c, _o, e = g.run(["update-index", "--add", "--index-info"], inp=info.encode("utf-8"), env=ienv)
            if c:
                return {"ok": False, "error": "update-index failed: " + dp._redact(e)}
            c, tree, e = g.run(["write-tree"], env=ienv)
            if c or not tree:
                return {"ok": False, "error": "write-tree failed: " + dp._redact(e)}
            days = sorted({p.split("/")[1] for p in entries if p.startswith("days/")})
            if tip:
                c, ttree, _e = g.run(["rev-parse", f"{tip}^{{tree}}"])
                if c == 0 and ttree == tree:
                    return {"ok": True, "unchanged": True, "commit": tip[:10], "days": days,
                            "took_ms": int((time.monotonic() - t0) * 1000)}
            c, commit, e = g.run(["-c", "commit.gpgsign=false", "commit-tree", tree, "-m",
                                  f"pc data {days[-1] if days else ''} ({len(days)} days)"], env=dp._git_env(False, _COMMIT_ENV))
            if c or not commit:
                return {"ok": False, "error": "commit-tree failed: " + dp._redact(e)}
            c, _o, e = g.run([*dp._net(False), "push", "-q", f"--force-with-lease=refs/heads/{branch}:{tip}", url,
                              f"{commit}:refs/heads/{branch}"], env=dp._git_env(False), timeout=dp.PUSH_TIMEOUT_S)
            if c == 0:
                g.run(["update-ref", "refs/pcd/last", commit])
                return {"ok": True, "commit": commit[:10], "days": days, "pruned": sorted(dropped), "attempts": attempt,
                        "took_ms": int((time.monotonic() - t0) * 1000)}
            res = {"ok": False, "error": dp._redact(e) or "push failed", "attempts": attempt}
            if not any(m in (e or "") for m in _MOVED):
                return res
        return res
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"{e.__class__.__name__}: {e}"}


# ================================================================================================ the nightly run
def _et(t):
    return dt.datetime.fromtimestamp(int(t), ET)


def last_session(now) -> str:
    """The newest closed session: today from 17:02 ET on a weekday, else the weekday before."""
    e = _et(now)
    if e.weekday() < 5 and e.hour * 60 + e.minute >= DUE_FROM:
        return e.date().isoformat()
    d = e.date() - dt.timedelta(days=1)
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    return d.isoformat()


def due(now, st: dict) -> tuple:
    e = _et(now)
    mod = e.hour * 60 + e.minute
    newest = last_session(now)
    if (st.get("done_day") or "") >= newest:
        return False, "done for the newest session"
    if e.weekday() < 5 and BLACKOUT[0] <= mod < BLACKOUT[1]:
        return False, "session hours"
    if int((st.get("tries") or {}).get(newest, 0)) >= MAX_TRIES:
        return False, f"started {MAX_TRIES} times for {newest}"
    return True, newest


def flat_reason(root: str = ROOT, now=None) -> str | None:
    """None = every account flat (engine/autoupdate.files_flat_reason: LIT + every adapter's legs; fails closed)."""
    try:
        from .autoupdate import files_flat_reason
        return files_flat_reason(root=root, now=now)
    except Exception as e:  # noqa: BLE001
        return f"cannot tell if flat ({e.__class__.__name__})"


def run(day: str | None = None, push_it: bool = True, now=None, root: str = ROOT, work: str | None = None,
        folder: str | None = None, url: str | None = None, git_dir: str | None = None, env=None, status_fn=None) -> dict:
    now = int(now if now is not None else time.time())
    w = work or WORK
    day = day or last_session(now)
    days_dir = os.path.join(w, "days")
    st = dp._read_json(os.path.join(w, "state.json"), {}) or {}
    fl = flat_reason(root, now)                         # red team: packed while NOT flat (the 17:30 halt rule) = said in the manifest
    files = build_day(day, root=root, folder=folder, now=now, work=w, extra={"not_flat_at_pack": fl} if fl else None)
    write_local(day, files, days_dir)
    pruned = prune_local(days_dir, now)
    man = json.loads(files["manifest.json"])
    out = {"day": day, "bytes": sum(len(b) for b in files.values()), "files": len(files), "withheld": man.get("withheld"),
           "pruned_local": pruned}
    if push_it:
        u = url or os.environ.get("LE_PCDOCK_URL") or dp.backup_url(root, env)
        r = push(days_dir, u, now=now, git_dir=git_dir, status_fn=status_fn)
        out["pushed"] = r
        st["last_push"] = {"t": now, **{k: r.get(k) for k in ("ok", "commit", "error", "unchanged", "blocked")}}
        if r.get("ok"):
            st.update(done_day=max(day, st.get("done_day") or ""), fails=0, last_error=None)
        elif r.get("blocked") == "public":              # not a failure: packed here, sent by itself once the repo is private
            st.update(done_day=max(day, st.get("done_day") or ""), fails=0, last_error=str(r.get("error"))[:300])
        else:
            st.update(fails=int(st.get("fails") or 0) + 1, last_error=str(r.get("error"))[:300])
    st["last_run"] = {"t": now, "day": day, "bytes": out["bytes"]}
    dp._write_json(os.path.join(w, "state.json"), st)
    return out


# ================================================================================================ the ops task's hook
def collect_botlog(now=None, work: str | None = None, fetch=None, port: int | None = None) -> int:
    """Copy the running bot's new log lines (GET /api/live/state, read-only, 3 s) into logs/pc_dock/botlog/<day>.jsonl. New rows."""
    w = work or WORK
    try:
        if fetch is None:
            import urllib.request
            p = port or int(os.environ.get("PORT") or 8766)

            def fetch():
                with urllib.request.urlopen(f"http://127.0.0.1:{p}/api/live/state", timeout=3) as r:
                    return json.loads(r.read().decode("utf-8", "replace"))
        snap = fetch() or {}
        rows = [r for r in (snap.get("log") or []) if isinstance(r, dict) and r.get("t")]
        if not rows:
            return 0
        d = os.path.join(w, "botlog")
        os.makedirs(d, exist_ok=True)
        new = 0
        by_day: dict = {}
        for r in rows:
            by_day.setdefault(dp.trading_day(int(r["t"])), []).append(r)
        for day, rs in by_day.items():
            p = os.path.join(d, f"{day}.jsonl")
            have = {json.dumps([x.get("t"), x.get("type"), x.get("text")], default=str) for x in dp._jl_read(p)}
            with open(p, "a", encoding="utf-8") as fh:
                for r in sorted(rs, key=lambda x: int(x["t"])):
                    k = json.dumps([r.get("t"), r.get("type"), r.get("text")], default=str)
                    if k not in have:
                        have.add(k)
                        fh.write(json.dumps(r, default=str, ensure_ascii=False) + "\n")
                        new += 1
        for p in glob.glob(os.path.join(d, "????-??-??.jsonl")):          # the raw copy stays local; 30 days
            if os.path.basename(p)[:10] < cutoff(int(now or time.time())):
                os.remove(p)
        return new
    except Exception:
        return 0


def spawn(work: str | None = None) -> int | None:
    try:
        import subprocess
        w = work or WORK
        os.makedirs(w, exist_ok=True)
        lg = open(os.path.join(w, "child.log"), "a", encoding="utf-8")
        cmd = [sys.executable, "-X", "utf8", "-m", "engine.pc_dock", "run", "--from-hook", "--quiet"]
        env = {**os.environ, "OMP_NUM_THREADS": "1", "PYTHONIOENCODING": "utf-8", "GIT_TERMINAL_PROMPT": "0",
               "GCM_INTERACTIVE": "never"}
        kw = {"cwd": ROOT, "stdout": lg, "stderr": lg, "stdin": subprocess.DEVNULL, "env": env}
        if os.name == "nt":
            base = 0x00004000 | 0x08000000 | 0x00000200          # BELOW_NORMAL | CREATE_NO_WINDOW | NEW_PROCESS_GROUP
            try:
                return subprocess.Popen(cmd, creationflags=base | 0x01000000, **kw).pid
            except OSError:
                return subprocess.Popen(cmd, creationflags=base, **kw).pid
        kw["start_new_session"] = True
        return subprocess.Popen(cmd, **kw).pid
    except Exception:
        return None


def maybe_run(now=None, env=None, work: str | None = None, spawn_fn=None, root: str = ROOT, flat_fn=None, fetch=None,
              say=lambda *a: None) -> int | None:
    """engine/ops_checks.tick every 5 min: copy the bot log; after 17:02 ET when every account is flat, start the nightly child
    once. Never raises."""
    try:
        e = os.environ if env is None else env
        sw = str(e.get("LE_PCDOCK", "")).strip()
        if sw == "0" or (os.name != "nt" and sw != "1") or (e.get("LE_PR_NO_NET") == "1" and spawn_fn is None):
            return None                                 # LE_PR_NO_NET: the same off switch as the data pipe (tests / no network)
        w = work or WORK
        now = int(now if now is not None else time.time())
        collect_botlog(now, w, fetch=fetch)
        st = dp._read_json(os.path.join(w, "state.json"), {}) or {}
        ok, day = due(now, st)
        if not ok:
            return None
        why = (flat_fn or (lambda: flat_reason(root, now)))()
        et = _et(now)
        halt = et.weekday() < 5 and HALT_FORCE[0] <= et.hour * 60 + et.minute < HALT_FORCE[1] and day == et.date().isoformat()
        if why and not halt:
            st["waiting"] = {"t": now, "why": str(why)[:160]}
            dp._write_json(os.path.join(w, "state.json"), st)
            return None
        lk = dp._read_json(os.path.join(w, "running.json"), None)
        if isinstance(lk, dict) and now - int(lk.get("t") or 0) < STALE_LOCK_S and dp._pid_alive(lk.get("pid")):
            return None
        pid = (spawn_fn or spawn)(w)
        if pid:
            dp._write_json(os.path.join(w, "running.json"), {"pid": pid, "t": now})
            st["tries"] = {day: int((st.get("tries") or {}).get(day, 0)) + 1}
            st.pop("waiting", None)
            dp._write_json(os.path.join(w, "state.json"), st)
            say(f"  [OK]  pc data dock started for {day} (pid {pid})")
        return pid
    except Exception:  # noqa: BLE001
        return None


def status(work: str | None = None) -> dict:
    w = work or WORK
    st = dp._read_json(os.path.join(w, "state.json"), {}) or {}
    local = sorted(os.path.basename(p) for p in glob.glob(os.path.join(w, "days", "????-??-??")))
    return {"done_day": st.get("done_day"), "last_push": st.get("last_push"), "fails": st.get("fails", 0),
            "last_error": st.get("last_error"), "waiting": st.get("waiting"), "local_days": len(local),
            "newest_local": local[-1] if local else None}


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python -m engine.pc_dock", description="PC -> backup repo branch pc-data (sanitized day)")
    ap.add_argument("cmd", choices=("run", "status", "collect"), nargs="?", default="status")
    ap.add_argument("--day")
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--from-hook", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "status":
        print(json.dumps(status(), indent=1, default=str))
        return 0
    if a.cmd == "collect":
        print(collect_botlog())
        return 0
    try:
        r = run(day=a.day, push_it=not a.no_push)
    finally:
        if a.from_hook:
            try:
                os.remove(os.path.join(WORK, "running.json"))
            except OSError:
                pass
    if not a.quiet:
        p = r.get("pushed") or {}
        print(f"day {r['day']}: {r['files']} files, {r['bytes'] / 1e6:.2f} MB")
        for k, v in (r.get("withheld") or {}).items():
            print(f"  [..] {k}: {v}")
        print("pushed: " + (f"yes {p.get('commit')}" + (" (no change)" if p.get("unchanged") else "") if p.get("ok") else
                            f"NO ({p.get('error')})" if p else "no (--no-push)"))
    p = r.get("pushed")
    return 0 if not p or p.get("ok") or p.get("blocked") == "public" else 1


if __name__ == "__main__":
    sys.exit(main())
