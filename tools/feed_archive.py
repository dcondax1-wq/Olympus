#!/usr/bin/env python3
"""FEED ARCHIVE (night-prometheus 2026-12-10, lead round 2): keep every PC status post for good.

The PC posts its status to the public ntfy topic every ~12 minutes (tools/pc_report.py: kind "le-live" core + "le-live-ext"
parts). ntfy keeps a post for 12 hours only, so that cache was our only live record: the 2026-12-09 autopsy could not find the
day's posts. This tool copies the topic into day files before they expire:

    <dir>/YYYY-MM-DD.jsonl.gz      one post per line, by its ET date, sorted by (time, id), unique ntfy ids, gzip (mtime 0:
                                   the same posts give the same bytes, so an unchanged day never makes a git diff)

    python -X utf8 tools/feed_archive.py                         fetch the last 12 h into research/feed_archive/ (private repo only)
    python -X utf8 tools/feed_archive.py --dir D                 ... into D (claude_watch.py --archive-dir D does this every hour)
    python -X utf8 tools/feed_archive.py --merge SRC [SRC ...]   union SRC's day files into --dir (default research/feed_archive);
                                                                 add --fetch to fetch first in the same call (the CRONOS nightly)
    python -X utf8 tools/feed_archive.py --from-file F           archive a saved ntfy JSON-lines dump (backfill / offline)
    python -X utf8 tools/feed_archive.py --check | --stats       verify the archive (readable, unique, sorted, size, privacy)

Every write is atomic (a temp file in the same folder + os.replace); a day file that cannot be read is moved aside
(<name>.unreadable-<t>), never overwritten. Size guard: a day file may not pass MAX_DAY_BYTES (gzip; measured 2026-12-10:
88 posts in 12 h = 375 KB raw, 26 KB gzip as fetched, so ~40-60 KB a day) and --merge refuses to grow the folder past
MAX_TOTAL_BYTES; the posts that would break a guard are not archived and the run says so loudly.

Privacy (checked on the real 12-hour fetch, 2026-12-10): the posts carry balances, P&L, account nicknames (Zlarior, ATLAS),
the bot's own slot keys (lit, atlas, rapid, b25k_2, mffu50k_eval) and NinjaTrader's default sim names (Sim101); no person's
name and no e-mail. They DO carry the last 4 digits of each broker account (nt.a rows, ab.cb): those are replaced by the
slot key the same post maps them to (else "####"). Any other id-looking value (a bare 3-12 digit string, "...1234", a
broker-prefixed number, an e-mail, an account-number key) is masked the same way. The signature / web-push key fields
(sg, svk, wp) are dropped: the scrub changes the post, so they could not verify it anyway. Stdlib only; never posts.

Repo gate (lead round 3, 2026-12-10): even scrubbed, the posts are the owner's balances, so nothing is written into a folder
inside a git checkout (this one, or any other work tree) unless the repo is PRIVATE, asked with the same check the agency-inbox
pushes use (agency/autopilot/bridge.py repo_private: True only when GitHub answers "private": true; 404, error or no answer
= public, fail closed). While dcondax1-wq/Olympus is public: `--fetch --merge SRC` fetches into SRC (the scratchpad copy) and
skips the merge, a plain fetch / --from-file into the repo writes nothing; each prints one line saying why. Folders outside a
checkout (the watch's scratchpad copy) never ask GitHub.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import gzip
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(ROOT)
try:
    import engine  # noqa: E402,F401  (engine/__init__ installs engine.nowindow: git never opens a console on the PC)
except ImportError:
    pass
DIR = os.path.join(ROOT, "research", "feed_archive")
NTFY = "https://ntfy.sh"
TOPIC = "olympus-nq-status-dec434bd8a54f135"           # public: tools/web_public/status_feed.json
SINCE = "12h"                                          # ntfy.sh keeps a post 12 hours
MAX_FETCH_BYTES = 20 * 1024 * 1024
MAX_DAY_BYTES = 4 * 1024 * 1024                        # ~70x the measured day: only a runaway poster reaches it
MAX_TOTAL_BYTES = 200 * 1024 * 1024
REPO_URL = "https://github.com/dcondax1-wq/Olympus"   # the repo a folder inside a checkout would be pushed to
NAME_RX = re.compile(r"^(\d{4}-\d{2}-\d{2})\.jsonl\.gz$")
KEEP_TOP = ("id", "time", "priority", "title", "tags")  # ntfy fields kept (topic / expires / event are constant or useless)
DROP_KEYS = {"sg", "svk", "wp"}                         # signature + web-push keys: cannot verify a scrubbed post, not needed
ID_KEYS = {"account_id", "accountid", "acct_id", "acctid", "account_number", "accountnumber", "acct_no", "acctno", "account_no",
           "last4", "last_4", "l4", "broker_id", "brokerid", "user_id", "userid", "email", "e_mail"}
DIGITS = re.compile(r"^\d{3,12}$")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
BROKER = re.compile(r"\b(?:MFFU|MFF|APEX|TPT|TOPSTEP|FTMO|TRADEIFY)[A-Z]*[-_ ]?\d{3,}\b", re.I)
LAST4 = re.compile(r"(?:\.{2,}|…)\s?\d{2,}\b")
ACCT_NO = re.compile(r"\b(acc(?:oun)?t|acct)\s*(?:no\.?|number|#)?\s*:?\s*#?\d{3,}\b", re.I)


def _et():
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo("America/New_York")
    except Exception:  # noqa: BLE001
        return dt.timezone(dt.timedelta(hours=-5))


ET = _et()


def day_of(t: float) -> str:
    """The ET calendar date of a unix time ('2026-12-09')."""
    return dt.datetime.fromtimestamp(float(t), ET).strftime("%Y-%m-%d")


# ------------------------------------------------------------------------------------------------ privacy
def _slot_map(msg: dict) -> dict:
    """{'6016': 'mffu50k_eval', ...} from the post's own nt.a rows ([last4, slot, ...]): the id fragment -> the bot's slot key."""
    out = {}
    nt = msg.get("nt") if isinstance(msg, dict) else None
    for row in (nt.get("a") if isinstance(nt, dict) else None) or []:
        if isinstance(row, list) and len(row) >= 2 and isinstance(row[0], str) and DIGITS.match(row[0]):
            out[row[0]] = row[1] if isinstance(row[1], str) and row[1] else "####"
    return out


def scrub_text(s: str, slots: dict | None = None) -> tuple:
    """(clean string, how many id-looking pieces were masked)."""
    if DIGITS.match(s):
        return (slots or {}).get(s, "####"), 1
    n = 0
    for rx, rep in ((EMAIL, "<email>"), (BROKER, "<account>"), (LAST4, "...####"), (ACCT_NO, r"\1 ####")):
        s, k = rx.subn(rep, s)
        n += k
    return s, n


def scrub(obj, slots: dict | None = None) -> tuple:
    """(a scrubbed copy of a decoded post, masked count). Numbers (balances, P&L, times) are kept as they are."""
    if isinstance(obj, dict):
        out, n = {}, 0
        for k, v in obj.items():
            if k in DROP_KEYS:
                continue
            if str(k).lower() in ID_KEYS:
                n += 1
                continue
            out[k], m = scrub(v, slots)
            n += m
        return out, n
    if isinstance(obj, list):
        out, n = [], 0
        for v in obj:
            c, m = scrub(v, slots)
            out.append(c)
            n += m
        return out, n
    if isinstance(obj, str):
        return scrub_text(obj, slots)
    return obj, 0


def record(raw: dict) -> dict | None:
    """One ntfy message -> the archived row {id, time, kind, part?, msg | text, scrubbed?, ...}; None for a non-message."""
    if not isinstance(raw, dict) or raw.get("event", "message") != "message" or not raw.get("id") or not raw.get("time"):
        return None
    row = {k: raw[k] for k in KEEP_TOP if raw.get(k) not in (None, "", [])}
    row["time"] = int(raw["time"])
    att = raw.get("attachment")
    if isinstance(att, dict):
        row["attachment"] = {k: att[k] for k in ("name", "type", "size") if k in att}
    body = raw.get("message")
    try:
        msg = json.loads(body) if isinstance(body, str) else None
    except ValueError:
        msg = None
    if isinstance(msg, dict):
        clean, n = scrub(msg, _slot_map(msg))
        row["kind"] = msg.get("kind") or ""
        if msg.get("part") is not None:
            row["part"] = msg.get("part")
        row["msg"] = clean
    else:
        clean, n = scrub_text(str(body or ""))
        row["kind"] = "text"
        row["text"] = clean
    if isinstance(row.get("title"), str):
        row["title"], m = scrub_text(row["title"])
        n += m
    if n:
        row["scrubbed"] = n
    return row


def leaks(row: dict) -> list:
    """Id-looking strings still in an archived row (the --check privacy pass): [(path, value)]."""
    out = []

    def walk(o, p):
        if isinstance(o, dict):
            for k, v in o.items():
                if str(k).lower() in ID_KEYS or k in DROP_KEYS:
                    out.append((p + "." + str(k), "<key>"))
                walk(v, p + "." + str(k))
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{p}[{i}]")
        elif isinstance(o, str):
            if DIGITS.match(o) or EMAIL.search(o) or BROKER.search(o) or LAST4.search(o):
                out.append((p, o[:40]))
    walk(row, "")
    return out


# ------------------------------------------------------------------------------------------------ fetch
def fetch(topic: str = TOPIC, since: str = SINCE, base: str = NTFY, timeout: float = 30.0, opener=None) -> list:
    """The topic's cached messages (ntfy poll, JSON lines) as dicts. Raises on a network error or a response over the guard."""
    url = f"{base.rstrip('/')}/{topic}/json?poll=1&since={since}"
    req = urllib.request.Request(url, headers={"User-Agent": "olympus-feed-archive/1"})
    with (opener or urllib.request.urlopen)(req, timeout=timeout) as r:
        data = r.read(MAX_FETCH_BYTES + 1)
    if len(data) > MAX_FETCH_BYTES:
        raise ValueError(f"ntfy answer over {MAX_FETCH_BYTES // (1024 * 1024)} MB: not archived (size guard)")
    return parse_lines(data.decode("utf-8", "replace"))


def parse_lines(text: str) -> list:
    out = []
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            j = json.loads(ln)
        except ValueError:
            continue
        if isinstance(j, dict):
            out.append(j)
    return out


# ------------------------------------------------------------------------------------------------ day files
def day_path(d: str, day: str) -> str:
    return os.path.join(d, f"{day}.jsonl.gz")


def encode(rows: list) -> bytes:
    """Deterministic gzip of the rows (sorted by time, id; mtime 0)."""
    rows = sorted(rows, key=lambda r: (int(r.get("time") or 0), str(r.get("id"))))
    text = "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n" for r in rows)
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0, compresslevel=9) as gz:
        gz.write(text.encode("utf-8"))
    return buf.getvalue()


def read_day(path: str) -> list:
    """The rows of a day file ([] when absent). Raises ValueError when the file exists but cannot be read."""
    if not os.path.exists(path):
        return []
    try:
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            return [json.loads(ln) for ln in fh if ln.strip()]
    except (OSError, EOFError, ValueError) as e:
        raise ValueError(f"{os.path.basename(path)} unreadable ({e.__class__.__name__})") from None


def _atomic(path: str, data: bytes) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "wb") as fh:
        fh.write(data)
        fh.flush()
        try:
            os.fsync(fh.fileno())
        except OSError:
            pass
    os.replace(tmp, path)


def add(rows: list, d: str, max_day: int = MAX_DAY_BYTES, echo=print) -> dict:
    """Union archived rows into d's day files (dedupe by ntfy id; an id already there keeps its first copy).
    -> {day: {"new": n, "total": n, "bytes": n, "guard": "" | why}}"""
    by_day = {}
    for r in rows:
        if isinstance(r, dict) and r.get("id") and r.get("time"):
            by_day.setdefault(day_of(r["time"]), []).append(r)
    res = {}
    for day, new in sorted(by_day.items()):
        path = day_path(d, day)
        try:
            old = read_day(path)
        except ValueError as e:
            aside = f"{path}.unreadable-{int(time.time())}"
            os.replace(path, aside)
            echo(f"feed archive: {e}: moved aside to {os.path.basename(aside)}, starting the day again")
            old = []
        have = {r.get("id") for r in old}
        fresh = []
        for r in sorted(new, key=lambda x: (int(x["time"]), str(x["id"]))):
            if r["id"] not in have:
                have.add(r["id"])
                fresh.append(r)
        if not fresh:
            size = os.path.getsize(path) if os.path.exists(path) else 0
            res[day] = {"new": 0, "total": len(old), "bytes": size, "guard": ""}
            continue
        data = encode(old + fresh)
        if len(data) > max_day:
            size = os.path.getsize(path) if os.path.exists(path) else 0
            why = f"{day} would be {len(data) / 1e6:.1f} MB (guard {max_day / 1e6:.1f} MB): {len(fresh)} new posts NOT archived"
            echo("feed archive: SIZE GUARD: " + why)
            res[day] = {"new": 0, "total": len(old), "bytes": size, "guard": why}
            continue
        _atomic(path, data)
        res[day] = {"new": len(fresh), "total": len(old) + len(fresh), "bytes": len(data), "guard": ""}
    return res


def day_files(d: str) -> list:
    return sorted(p for p in glob.glob(os.path.join(d, "*.jsonl.gz")) if NAME_RX.match(os.path.basename(p)))


def folder_bytes(d: str) -> int:
    return sum(os.path.getsize(p) for p in day_files(d))


def merge(srcs, d: str, days: int | None = None, max_total: int = MAX_TOTAL_BYTES, max_day: int = MAX_DAY_BYTES, echo=print) -> dict:
    """Union every day file of each source folder (only the newest `days` when given) into d. Refuses when d is already over
    max_total (the repo guard). -> {day: add() result}"""
    if os.path.isdir(d) and folder_bytes(d) > max_total:
        echo(f"feed archive: SIZE GUARD: {d} is over {max_total / 1e6:.0f} MB: nothing merged (prune or raise the guard on purpose)")
        return {}
    out = {}
    for src in srcs:
        if not os.path.isdir(src):
            echo(f"feed archive: no folder {src}: skipped")
            continue
        files = day_files(src)
        if days:
            files = files[-days:]
        for p in files:
            if os.path.abspath(os.path.dirname(p)) == os.path.abspath(d):
                continue
            try:
                rows = read_day(p)
            except ValueError as e:
                echo(f"feed archive: {src}: {e}: skipped")
                continue
            for day, r in add(rows, d, max_day=max_day, echo=echo).items():
                o = out.setdefault(day, {"new": 0, "total": 0, "bytes": 0, "guard": ""})
                o.update(new=o["new"] + r["new"], total=r["total"], bytes=r["bytes"], guard=r["guard"] or o["guard"])
    return out


def archive(d: str, topic: str = TOPIC, since: str = SINCE, base: str = NTFY, msgs: list | None = None, echo=print) -> dict:
    """Fetch (or take msgs) -> scrub -> add to d. -> {"fetched": n, "days": {...}, "new": n}"""
    raw = fetch(topic, since, base) if msgs is None else msgs
    rows = [r for r in (record(m) for m in raw) if r]
    days = add(rows, d, echo=echo)
    return {"fetched": len(rows), "days": days, "new": sum(v["new"] for v in days.values())}


def check(d: str, max_day: int = MAX_DAY_BYTES) -> list:
    """Problems in an archive folder: unreadable / duplicate ids / unsorted / wrong day / over the guard / id-looking text."""
    bad = []
    for p in day_files(d):
        name = os.path.basename(p)
        day = NAME_RX.match(name).group(1)
        try:
            rows = read_day(p)
        except ValueError as e:
            bad.append(str(e))
            continue
        ids = [r.get("id") for r in rows]
        if len(ids) != len(set(ids)):
            bad.append(f"{name}: duplicate ntfy ids")
        keys = [(int(r.get("time") or 0), str(r.get("id"))) for r in rows]
        if keys != sorted(keys):
            bad.append(f"{name}: not sorted by time")
        if any(day_of(r.get("time") or 0) != day for r in rows):
            bad.append(f"{name}: a post from another ET day")
        if os.path.getsize(p) > max_day:
            bad.append(f"{name}: over the size guard")
        lk = [x for r in rows for x in leaks(r)]
        if lk:
            bad.append(f"{name}: {len(lk)} id-looking values, e.g. {lk[0][0]}")
    return bad


def stats(d: str) -> list:
    out = []
    for p in day_files(d):
        rows = read_day(p)
        kinds = {}
        for r in rows:
            kinds[r.get("kind") or "?"] = kinds.get(r.get("kind") or "?", 0) + 1
        first = dt.datetime.fromtimestamp(rows[0]["time"], ET).strftime("%H:%M") if rows else "-"
        last = dt.datetime.fromtimestamp(rows[-1]["time"], ET).strftime("%H:%M") if rows else "-"
        out.append(f"{os.path.basename(p)}  {len(rows):4d} posts  {first}-{last} ET  {os.path.getsize(p) / 1024:6.1f} KB  "
                   + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())))
    return out


def _inside(path: str, top: str) -> bool:
    try:
        return os.path.commonpath([os.path.realpath(path), os.path.realpath(top)]) == os.path.realpath(top)
    except ValueError:                       # different drives (Windows)
        return False


def git_top(path: str) -> str | None:
    """The git work tree holding path (its nearest existing folder), else None. Never raises."""
    p = os.path.abspath(path)
    while p and not os.path.isdir(p):
        up = os.path.dirname(p)
        if up == p:
            return None
        p = up
    try:
        r = subprocess.run(["git", "-C", p, "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=10)
    except Exception:  # noqa: BLE001 - no git = not a checkout we know of
        return None
    top = r.stdout.strip() if r.returncode == 0 else ""
    return top or None


def in_repo(path: str, root: str = ROOT) -> bool:
    """True when path is inside this checkout or any git work tree (where a commit could publish it)."""
    return _inside(path, root) or git_top(path) is not None


def repo_is_private(url: str = REPO_URL, check=None) -> bool:
    """The agency-inbox gate (agency/autopilot/bridge.py repo_private). Anything but a clear "private": true = False."""
    try:
        if check is None:
            from agency.autopilot.bridge import repo_private as check
        return check(url) is True
    except Exception:  # noqa: BLE001 - cannot ask = treat as public
        return False


def gate(d: str, url: str = REPO_URL, check=None, root: str = ROOT) -> str | None:
    """None = d may be written. Else the one line saying why not (d is in a checkout and the repo is not private)."""
    if not in_repo(d, root):
        return None                          # a scratch folder: nothing to ask
    if repo_is_private(url, check):
        return None
    name = url.rstrip("/").split("github.com/")[-1]
    return (f"feed archive: {name} is public (or GitHub did not confirm private), so nothing is written into "
            f"{os.path.relpath(os.path.abspath(d), root) if _inside(d, root) else d}; the posts stay in the scratchpad copy only")


def _say(res: dict, d: str) -> str:
    days = res.get("days", res)
    parts = [f"{k} +{v['new']} ({v['total']} posts, {v['bytes'] / 1024:.0f} KB)" for k, v in sorted(days.items())]
    guard = [v["guard"] for v in days.values() if v.get("guard")]
    head = f"fetched {res['fetched']}, " if "fetched" in res else ""
    return (f"feed archive -> {os.path.relpath(d, ROOT) if os.path.abspath(d).startswith(ROOT) else d}: {head}"
            + ("; ".join(parts) or "nothing new") + ("; SIZE GUARD: " + " | ".join(guard) if guard else ""))


_CHECK = None          # tests swap in a fake repo_private; None = agency/autopilot/bridge.py's


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Archive the PC's ntfy status posts into ET day files (they expire after 12 h).")
    ap.add_argument("--dir", default=DIR, help="the archive folder (default research/feed_archive)")
    ap.add_argument("--topic", default=TOPIC)
    ap.add_argument("--base", default=NTFY)
    ap.add_argument("--since", default=SINCE)
    ap.add_argument("--merge", nargs="+", metavar="SRC", help="union these folders' day files into --dir (no fetch unless --fetch)")
    ap.add_argument("--days", type=int, default=None, help="with --merge: only each source's newest N day files")
    ap.add_argument("--fetch", action="store_true", help="with --merge: fetch the topic into --dir first")
    ap.add_argument("--from-file", help="archive a saved ntfy JSON-lines dump instead of fetching")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--repo-url", default=REPO_URL, help="the repo whose privacy gates writes inside a checkout")
    a = ap.parse_args(argv)
    if a.check or a.stats:
        if a.stats:
            print("\n".join(stats(a.dir)) or "no day files")
        bad = check(a.dir) if a.check else []
        if a.check:
            print("\n".join(bad) if bad else f"feed archive check: {len(day_files(a.dir))} day files, all fine "
                  f"({folder_bytes(a.dir) / 1024:.0f} KB)")
        return 1 if bad else 0
    rc = 0
    why = gate(a.dir, a.repo_url, check=_CHECK)
    fetch_dir = a.dir
    if why:
        print(why)
        if not (a.merge and a.fetch and not a.from_file):
            return 0                         # nothing may land in the repo and there is no scratch copy to feed
        fetch_dir = a.merge[0]               # --fetch --merge SRC: keep feeding the scratchpad copy, skip the merge
        if gate(fetch_dir, a.repo_url, check=_CHECK):
            return 0
    if a.from_file:
        msgs = parse_lines(open(a.from_file, encoding="utf-8").read())
        print(_say(archive(a.dir, msgs=msgs), a.dir))
    elif not a.merge or a.fetch:
        try:
            print(_say(archive(fetch_dir, a.topic, a.since, a.base), fetch_dir))
        except Exception as e:  # noqa: BLE001 - a network blip is a message, not a crash
            print(f"feed archive: fetch failed ({e.__class__.__name__}: {str(e)[:120]}): nothing written")
            rc = 1
    if a.merge and not why:
        res = merge(a.merge, a.dir, a.days)
        print(_say(res, a.dir).replace("feed archive ->", "feed archive merge ->"))
        if any(v.get("guard") for v in res.values()):
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
