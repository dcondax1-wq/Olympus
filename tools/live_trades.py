"""LIVE TRADES from the PC's data branch (2026-11-18): every real MFFU trade per account, for the Trading page and Odeon.

The PC packs each CME day on the backup repo branch `data` (engine/datapipe.py); tools/data_pull.py (git fetch olympus data) copies the
day folders to data/pc_days/<day>/ (gitignored). This reads them: trades.jsonl.gz (every ledger row, live AND paper, tagged src / bot /
acct / mode; account names already cut to "...1234") and bars/<ROOT>_1m.csv.gz (the PC's NinjaTrader futures bars, never Yahoo).
Read only: nothing here trades, sizes or routes.

  ACCOUNTS               the shown accounts: key -> name, bot, the PC / ledger ids that mean it
  acct_key(acct, bot)    a ledger / PC id -> the account key ("zlarior" and "mffu50k_eval" -> z50k, "b25k_2" -> z25k2, ...)
  pair(rows)             ledger rows -> closed live trades (entry row placed OK + its exit row), one dict each, sorted
  load(pc_days)          every closed live trade of every pulled day; [] when there is no data/pc_days yet (the branch is new)
  bars_paths(pc_days)    the 1m bar files of every pulled day (NQ chart first, else MNQ), for Odeon's replay tape
  stale_days(pc_days)    day-1220-dataflow: the last finished sessions whose folder is missing, packed mid-session, or lacks a fill the PC reports
  fetch_days()           ask the PC again (tools/data_pull.py --latest --no-import) for the stale days -> (ok, note); the old `data` branch is gone
Privacy: an account is its key + the last 4 digits only (a4); balances are not in the trade rows. tests/test_trading_page.py.
"""
from __future__ import annotations

import datetime as dt
import gzip
import json
import os
import re
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PC_DAYS = os.path.join(ROOT, "data", "pc_days")
ET = ZoneInfo("America/New_York")
USD_PT = 2.0                                   # MNQ: $2 a point a micro (every bot trades MNQ micros)
ATLAS_KEYS = {"ema_lon_vix": "EMA", "macd_sweep": "MACD", "sr_nyreclaim": "S/R"}
# key: (name, bot or None = from the row, ids that mean it). Order = the order the page shows them.
ACCOUNTS = {
    "z50k": ("Zlarior 50K", "LIT", ("zlarior", "mffu50k_eval", "lit", "main", "fleet")),
    "z25k2": ("Zlarior 25K #2", "LIT", ("b25k_2", "acctb25k_2x", "acctb25k_2", "x:b25k_2")),   # acctb25k_2x = its PC state-file slot
    "atlas25f": ("ATLAS funded 25K", "ATLAS", ("atlas", "acctb", "account_b")),
    "rapid25": ("Rapid 25K", None, ("rapid", "acctr", "rapid25k", "rapid_25k", "rapideod", "rapid_eod")),
    "rapid2": ("Rapid #2", None, ("rapid2", "acctr2")),     # the 2nd Rapid (engine/rapid slot "rapid2"): its own row, never the 1st's
    "rapid3": ("Rapid #3", None, ("rapid3", "acctr3")),     # the 3rd Rapid (find-money-rapid3 2026-12-02)
}
HIDDEN = re.compile(r"blitz|acctc|acct_c|atlas_v2", re.I)      # BLITZ is hidden (owner 2026-11-15); ATLAS v2 is paper only


def acct_key(acct, bot=None) -> str | None:
    a = str(acct or "").strip().lower()
    if not a or HIDDEN.search(a):
        return None
    a = a.split("/")[-1]
    for k, (_n, _b, ids) in ACCOUNTS.items():
        if a in ids or (k == "rapid25" and a.startswith("rapid") and a not in ("rapid2", "rapid3")):
            return k
    if re.fullmatch(r"[a-z0-9_]{2,24}", a):
        return opaque_key(a)                    # a new account the PC added: its own key, but never its internal slot id (public file)
    return None


def opaque_key(a: str) -> str:
    """ASCEND 3.7 (audit finding 13): an account the table does not know gets a stable key that does not carry its PC slot id
    ("acctb25k_9z" -> "new_3f2a1c"); the public trades.json names it "New account", never "Account <id>"."""
    import hashlib
    return "new_" + hashlib.sha1(str(a).encode("utf-8")).hexdigest()[:6]


def acct_name(key: str) -> str:
    return ACCOUNTS[key][0] if key in ACCOUNTS else "New account"


def public_key(ak) -> str | None:
    """a key already in a published file -> the key it must have now (known ids -> their account, old raw ids -> opaque)."""
    a = str(ak or "").strip().lower()
    if not a:
        return None
    if a in ACCOUNTS or re.fullmatch(r"new_[0-9a-f]{6}", a):
        return a
    return acct_key(a)


def _f(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x and abs(x) != float("inf") else None


def _fill(e: dict):
    """the entry's fill price (the broker legs' average when the result has them), else the model entry"""
    res = e.get("result") if isinstance(e.get("result"), dict) else {}
    legs = [lg for lg in (res.get("legs") or []) if isinstance(lg, dict) and lg.get("filled")]
    if legs:
        q = sum(int(lg.get("filled") or 0) for lg in legs)
        if q:
            return round(sum(float(lg.get("fill_px") or 0) * int(lg.get("filled") or 0) for lg in legs) / q, 2)
    return _f(res.get("fill_px")) or _f(e.get("entry"))


def _a4(e: dict) -> str | None:
    res = e.get("result") if isinstance(e.get("result"), dict) else {}
    d = re.findall(r"\d", str(res.get("account") or e.get("account") or ""))
    return "".join(d[-4:]) if len(d) >= 4 and not str(res.get("account") or "").lower().startswith("sim") else None


# Trades the PC's book got wrong: the owner moved the stop by hand, the account closed there, and the bot still booked its own exit.
# (account, entry minute) -> what the account made. The bot's number stays on the row as "book", never as money.
# 2026-12-02 02:30 ATLAS funded LONG 2: stop dragged to breakeven, NinjaTrader realized about -$1, the bot booked TARGET +$676.20
# (research/leaks-2026-12-02/RESULT.md top leak 1 + evidence.json). The exit price is the entry (breakeven); the real exit minute is not on file.
BOOK_ONLY = {
    ("atlas25f", 1796196600 // 60): {"usd": -1.0, "r": -0.01, "x": 27258.0, "k": "STOP (MOVED BY HAND)"[:12],
                                     "note": "Stop moved to breakeven by hand: the account made about -$1. The bot's own book said +$676.20."},
}


def true_fill(t: dict) -> dict:
    """a trade with the account's own result where the PC's book is known to be wrong (BOOK_ONLY); every other trade unchanged"""
    fix = BOOK_ONLY.get((t.get("ak"), int(t.get("t") or 0) // 60))
    return {**t, **fix, "book": t.get("book", t.get("usd"))} if fix else t


def pair(rows) -> list:
    """Closed LIVE trades of ledger rows: an entry (buy / sell, placed OK, mode live) and its exit row (same acct + entry_t). A
    refused entry, a NO TRADE exit, paper / sim rows and hidden bots are left out."""
    ent, ex = {}, {}
    for r in rows or []:
        if not isinstance(r, dict) or r.get("mode") != "live" or r.get("entry_t") is None or str(r.get("src") or "").startswith("fleet"):
            continue
        ak = acct_key(r.get("acct"), r.get("bot"))
        if not ak or HIDDEN.search(str(r.get("bot") or "")):
            continue
        try:
            k = (ak, int(r["entry_t"]))
        except (TypeError, ValueError):
            continue
        if r.get("side") in ("buy", "sell"):
            if (r.get("result") or {}).get("ok") is not False:
                ent[k] = r
        elif r.get("side") == "exit" and str(r.get("reason") or "").upper() != "NO TRADE":
            ex[k] = r
    out = []
    for k, e in ent.items():
        x = ex.get(k)
        if not x:
            continue
        ak, et = k
        d = 1 if e.get("side") == "buy" else -1
        q = int(x.get("qty") or e.get("qty") or 0) or 1
        entry, stop = _fill(e), _f(e.get("stop"))
        pnl = _f(x.get("pnl"))
        risk = abs(entry - stop) if entry is not None and stop is not None else None
        xpx = _f(x.get("exit_px")) or _f(x.get("fill_px"))
        if xpx is None and entry is not None and pnl is not None:
            xpx = round(entry + d * pnl / (USD_PT * q), 2)          # from the booked $ (the ledger has no exit fill price)
        strat = str(e.get("strategy") or x.get("strategy") or "")          # the ATLAS member (datapipe's "src" is the state file)
        member = ATLAS_KEYS.get(strat) or (strat if strat in ATLAS_KEYS.values() else "")
        _name, bot, _ids = ACCOUNTS.get(ak, (None, None, ()))
        bot = bot or ("ATLAS" if member or str(e.get("bot")) == "atlas" else "LIT")
        xt = int(x.get("exit_t") or x.get("t") or 0) or None
        out.append({"ak": ak, "an": acct_name(ak), "a4": _a4(e), "bot": bot, "m": member if bot == "ATLAS" else "",
                    "t": et, "xt": xt, "side": "LONG" if d == 1 else "SHORT", "q": q, "e": entry, "s": stop, "tg": _f(e.get("target")),
                    "x": xpx, "k": str(x.get("reason") or "").upper()[:12], "usd": pnl if pnl is not None else 0.0,
                    "r": round(pnl / (risk * USD_PT * q), 2) if pnl is not None and risk else None,
                    "risk_usd": round(risk * USD_PT * q, 2) if risk else None,
                    "day": f"{_session_day(et)}"})
    out.sort(key=lambda t: (t["t"], t["ak"]))
    return out


def _session_day(t: int) -> str:
    d = dt.datetime.fromtimestamp(int(t), ET)
    if d.hour >= 18:
        d = d + dt.timedelta(days=1)
    while d.weekday() >= 5:
        d = d + dt.timedelta(days=1)
    return f"{d:%Y-%m-%d}"


def _jsonl_gz(path: str) -> list:
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
        raw = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
    except OSError:
        return []
    out = []
    for ln in raw.decode("utf-8", "replace").splitlines():
        try:
            j = json.loads(ln)
        except ValueError:
            continue
        if isinstance(j, dict):
            out.append(j)
    return out


def days(pc_days: str = PC_DAYS) -> list:
    try:
        return sorted(d for d in os.listdir(pc_days) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) and os.path.isdir(os.path.join(pc_days, d)))
    except OSError:
        return []


def load(pc_days: str = PC_DAYS) -> list:
    """every closed live trade of every pulled day (a trade is paired across the day folders: entry and exit can sit in two)"""
    rows = []
    for d in days(pc_days):
        rows += _jsonl_gz(os.path.join(pc_days, d, "trades.jsonl.gz"))
    seen, out = set(), []
    for t in pair(rows):
        k = (t["ak"], t["t"])
        if k not in seen:
            seen.add(k)
            out.append(true_fill(t))
    return out


def bars_paths(pc_days: str = PC_DAYS) -> list:
    out = []
    for d in days(pc_days):
        for root in ("NQ", "MNQ"):
            p = os.path.join(pc_days, d, "bars", f"{root}_1m.csv.gz")
            if os.path.exists(p):
                out.append(p)
                break
    return out


def bar_days(pc_days: str = PC_DAYS) -> set:
    return {os.path.basename(os.path.dirname(os.path.dirname(p))) for p in bars_paths(pc_days)}


BOT_KEYS = ("z50k", "z25k2", "atlas25f")       # the accounts the LIT / ATLAS bots trade (a Rapid keep-alive fill is not a bot trade)


def _manifest(pc_days: str, day: str) -> dict | None:
    try:
        with open(os.path.join(pc_days, day, "manifest.json"), encoding="utf-8") as fh:
            m = json.load(fh)
        return m if isinstance(m, dict) else None
    except (OSError, ValueError):
        return None


def finished_sessions(now=None, n: int = 5) -> list:
    """The last n FINISHED CME sessions (weekdays; today's counts once 17:05 ET passed), oldest first."""
    d = dt.datetime.fromtimestamp(int(now or dt.datetime.now().timestamp()), ET)
    day = d.date() if d.weekday() < 5 and (d.hour, d.minute) >= (17, 5) else d.date() - dt.timedelta(days=1)
    out = []
    while len(out) < n:
        if day.weekday() < 5:
            out.append(day.isoformat())
        day -= dt.timedelta(days=1)
    return sorted(out)


def stale_days(pc_days: str = PC_DAYS, now=None, fills=None, n: int = 5) -> list:
    """day-1220-dataflow: the days of the last n finished sessions the cloud must ask the PC for again: no folder, a folder packed while
    the session still ran (manifest "partial": its trades stop where the pack was made), or a day the PC itself says a bot account filled
    on (fills = {(account key, day)}, from its status post) whose folder has no closed live trade for that account. 2026-12-17: the three
    ATLAS MACD stop-outs (-$98.90 each) were on the PC but never reached trades.json, which stopped at 12-15 for 5 days."""
    want = finished_sessions(now, n)
    have = {(t["ak"], t["day"]) for t in load(pc_days)} if os.path.isdir(pc_days) else set()
    out = []
    for d in want:
        m = _manifest(pc_days, d)
        if m is None or m.get("partial"):
            out.append(d)
        elif any(day == d and ak in BOT_KEYS and (ak, d) not in have for ak, day in (fills or ())):
            out.append(d)
    return out


def pc_fills(L: dict | None) -> set:
    """{(account key, day)} the PC's status post names as its accounts' last fill day (k7 "lf"); empty without a post. Never raises."""
    out = set()
    try:
        for r in ((L or {}).get("k7") or {}).get("a") or []:
            if isinstance(r, dict) and r.get("id") and r.get("lf"):
                k = acct_key(r["id"])
                if k:
                    out.add((k, str(r["lf"])[:10]))
        for r in (((L or {}).get("x") or {}).get("mf") or {}).get("a") or []:   # the ext post's per-account card: "lt" = last trade day
            if isinstance(r, dict) and r.get("id") and r.get("lt"):
                k = acct_key(r["id"])
                if k:
                    out.add((k, str(r["lt"])[:10]))
    except Exception:  # noqa: BLE001
        pass
    return out


def fetch_days(remote: str = "olympus", out_dir: str = PC_DAYS, now=None, fills=None, wait: float = 9, ask=None) -> tuple:
    """Make the PC's last finished sessions complete in out_dir before a rebuild. Never raises.
    day-1220-dataflow: this used to `git fetch <remote> data`, a branch that does not exist (the PC's git push is off, engine/datafeed.py),
    so `trading_export.py --fetch` (the nightly's step 6) never refreshed anything and a day folder packed mid-session, or a day the
    nightly pull missed, stayed as it was. Now: stale_days() -> ONE ask to the PC over ntfy (tools/data_pull.py --latest --since <the
    oldest stale day> --no-import: day folders only, the price files are the pull's job) -> the folders are rewritten from its answer.
    ask = a test double (since, out_dir, wait) -> (rc, text)."""
    try:
        st = stale_days(out_dir, now, fills)
        if not st:
            return True, f"PC days: the last {len(finished_sessions(now))} finished sessions are complete in {os.path.relpath(out_dir, ROOT)}"
        if ask is None:
            def ask(since, od, w):
                import subprocess
                import sys
                p = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "data_pull.py"), "--latest", "--since", since,
                                    "--no-import", "--no-battery", "--no-context", "--out", od, "--wait", str(w)],
                                   cwd=ROOT, capture_output=True, text=True, timeout=int(w * 60) + 900)
                return p.returncode, (p.stdout + p.stderr).strip()
        rc, txt = ask(st[0], out_dir, wait)
        last = (txt.splitlines() or [""])[-1][:200]
        left = stale_days(out_dir, now, fills)
        return rc == 0 and not left, (f"PC days: asked the PC again from {st[0]} (stale: {', '.join(st)}): rc {rc}, {last}"
                                      + (f"; still stale: {', '.join(left)}" if left else "; now complete"))
    except Exception as e:  # noqa: BLE001
        return False, f"PC days not refreshed ({e.__class__.__name__}: {str(e)[:120]})"
