#!/usr/bin/env python3
"""CLAUDE WATCH (w8-watch 2026-12-03, owner: "a little spot on the dashboard which you're updating, where I can see updates ... you're
gonna keep making sure it's all right constantly. So have a spot that does that on its own").

A cloud health check in plain owner words. It reads
  - the PC's status post (tools/truth_check.pc_post, the topic from the site's status_feed.json) and its truth per account (truth_of),
  - the feed problems of the published site (truth_check.feed_checks),
  - the Board (tools/board.gather: PC age, accounts the post does not carry, owner notes),
  - the MFFU 7-day clocks (engine/clock7.from_post),
and writes tools/web_public/nq/updates.json:
  {"v": 1, "t": now, "items": [{"t", "lvl": ok|info|warn|bad, "k", "txt" (<= 120 chars), "src": "claude"}, ...]}   newest first, <= 20.
A previous item with the same k is replaced; a warn / bad one that is gone (or now fine) leaves an "ok" line "Fixed: ...".

    python -X utf8 tools/claude_watch.py --dry-run          print the items, write nothing
    python -X utf8 tools/claude_watch.py                    write tools/web_public/nq/updates.json
    python -X utf8 tools/claude_watch.py --push             + commit ONLY nq/updates.json in the GitHub Pages checkout and push it
    --site DIR|URL (default the live site), --feed FILE (a saved PC post instead of ntfy), --offline (no board git fetch / ntfy),
    --pages DIR (the Pages checkout, default /home/user/dcondax1-wq.github.io)
    --archive-dir DIR   also copy the ntfy status topic (last 12 h) into DIR's ET day files (tools/feed_archive.py; hourly, so no
                        post is lost to ntfy's 12-hour cache between the nightly merges into research/feed_archive/, which
                        happen only while the repo is private; a DIR inside a git checkout of a public repo is skipped, one line why)

"Output landed" (lead 2026-12-10: the nightly fresh-session jobs failed to ship for ~13 nights and nothing noticed): a [bad] line
when the pc branch (this clone's HEAD, git log only: no fetch of its own) has no "Nightly learning" commit in 30 weekday hours,
when the Market Brain hub scores (tools/web_public/nq/hubs/scores.json) last landed over 30 weekday hours ago, or when CRONOS's
published run log (cronos/status.json: the Pages checkout's copy, else the site's) is over 26 weekday hours old or empty.
Weekday hours (tools/cronos/fresh.business_hours) because those jobs do not run on weekends.

Read only everywhere else: never trades, arms, routes, never runs gh_publish, never touches another file of the Pages repo.
Privacy: engine/hidden_bots.scrub_public + tools/site_privacy.clean_string on every line, no account ids / last-4 digits.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import truth_check as TC  # noqa: E402

OUT = os.path.join(ROOT, "tools", "web_public", "nq", "updates.json")
PAGES = "/home/user/dcondax1-wq.github.io"
PAGES_REL = "nq/updates.json"
SITE = "https://dcondax1-wq.github.io"
MAX_ITEMS = 20
MAX_TXT = 120
LEVELS = ("bad", "warn", "info", "ok")
ET = dt.timezone(dt.timedelta(hours=-5))
# MFFU max drawdown per plan (engine rules): room under a quarter of it = warn, under a tenth = bad
DD = {"builder50k": 2000.0, "builder25k": 1000.0, "rapideod25": 1000.0}
PC_LATE_S, PC_SILENT_S = 25 * 60, 60 * 60
FIXED_KEEP_S = 24 * 3600            # a "Fixed: ..." line leaves after a day (rt 2026-12-03: they piled up for days)
# Pages pushes (rt 2026-12-03): tools/gh_publish.py paces the public repo at <= 6 publishes a day "so GitHub never sees a bot"; a
# 30-minute schedule that committed every run (the summary's time changes every run) was 48 commits a day. Now: push when a
# problem line changes (k / lvl / words of a warn or bad line), else a heartbeat every 3 h, at most 12 a day (a NEW bad line
# always goes). Committed as the same author as gh_publish.
HEARTBEAT_S, MAX_PUSHES_DAY = 3 * 3600, 12
GIT_NAME, GIT_EMAIL = "dcondax1-wq", "dcondax1-wq@users.noreply.github.com"
# "output landed" checks (lead 2026-12-10): weekday hours since the nightly job's output last reached pc / the site
LANDED_LEARN_H, LANDED_HUBS_H, LANDED_CRONOS_H = 30.0, 30.0, 26.0
LEARN_RX = "^Nightly learning"                      # the 20:47 ET job's commit subject ("Nightly learning <date>", via ship.py)
HUB_SCORES = "tools/web_public/nq/hubs/scores.json"  # the 21:41 ET hub keeper's running scores (its branch lands on pc)
# accounts.json keys of truth_check's account keys (the board rows the truth already covers)
BIZ = {k: s["biz"] for k, s in TC.ACCTS.items()}
# truth_check problems this watch already says in its own words (the PC line)
OWN = re.compile(r"PC's report is|no truth to compare with|bot is not running live", re.I)
ID_RX = re.compile(r"\b(?:mffu50k_eval|b25k_\d|acct_[a-z]|atlas25f|rapid25|x:[\w-]+)\b|\[id=[^\]]*\]|\bl4\b|\blast-?4\b", re.I)
LONG_DIGITS = re.compile(r"(?<![\d$,])(?<!\d\.)\d{4,}(?![\d,.%])")   # rt: "...7361" (a masked id's last 4) slipped past "."
LAST4 = re.compile(r"(?:\.{2,}|\u2026)\s?\d{2,}\b")


def _et():
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo("America/New_York")
    except Exception:  # noqa: BLE001
        return ET


def _d(x):
    return x if isinstance(x, dict) else {}


def _l(x):
    return x if isinstance(x, list) else []


def _f(x):
    return TC._f(x)


def usd(v) -> str:
    """$1,133 (no cents): the owner reads whole dollars"""
    if v is None:
        return "-"
    return ("-" if v < 0 else "") + "${:,.0f}".format(abs(v))


def ago(s) -> str:
    if s is None:
        return "?"
    s = max(0, int(s))
    return f"{s // 60} min" if s < 3600 else f"{s / 3600:.1f} h" if s < 172800 else f"{s / 86400:.0f} days"


def day_words(s) -> str:
    """'2026-12-09' -> 'Dec 9'"""
    try:
        d = dt.date.fromisoformat(str(s)[:10])
        return f"{d:%b} {d.day}"
    except (TypeError, ValueError):
        return str(s or "?")


# ------------------------------------------------------------------------------------------------ privacy
def clean(txt: str) -> str:
    """One line for the public page: no internal account ids, no long digit runs (ids / last-4), hidden bots gone, <= 120 chars."""
    s = re.sub(r"\s+", " ", str(txt or "")).strip()
    s = ID_RX.sub("", s)
    s = LONG_DIGITS.sub(lambda m: m.group(0) if re.fullmatch(r"20\d\d", m.group(0)) else "", s)
    try:
        from tools import site_privacy
        s = site_privacy.clean_string(s)
    except Exception:  # noqa: BLE001
        pass
    try:
        from engine import hidden_bots
        s = hidden_bots.clean_text(s)
    except Exception:  # noqa: BLE001
        pass
    s = LAST4.sub("", s)                                  # site_privacy keeps a broker id's last 4 ("MFFUEV...6789"): not here
    s = re.sub(r"\s+([,:;.)])", r"\1", re.sub(r"\s{2,}", " ", s)).strip(" ,;")
    return s if len(s) <= MAX_TXT else s[:MAX_TXT - 3].rstrip() + "..."


def scrub_doc(doc: dict) -> dict:
    """The whole document through engine/hidden_bots.scrub_public (an item naming a hidden bot goes)."""
    try:
        from engine import hidden_bots
        out = hidden_bots.scrub_public(doc)
        return out if isinstance(out, dict) else doc
    except Exception:  # noqa: BLE001
        return doc


# ------------------------------------------------------------------------------------------------ gather
def collect(site: str = SITE, now: float | None = None, feed_file: str | None = None, offline: bool = False, board=None,
            pages: str = PAGES) -> dict:
    """Every source, each failure written down instead of raised. board: a ready board dict (tests) or None to gather it."""
    now = float(now or time.time())
    errs = []
    L, why = None, ""
    feed_cfg = {}
    if feed_file:
        L, why = TC.pc_post(None, feed_file)
    elif offline:
        why = "offline"
    else:
        cfg, err = TC.get(site, "status_feed.json")
        feed_cfg = _d(cfg)
        if err:
            errs.append(f"status_feed.json: {err}")
        L, why = TC.pc_post(cfg)
    if L is not None and not isinstance(L, dict):             # rt: a list / text post crashed the whole run (no file update)
        L, why = None, "the PC report was not readable"
    unknown = []                                              # rt: families this run could not see -> their warn / bad lines stay
    T = {}
    if L:
        try:
            T = _d(TC.truth_of(L, now))
        except Exception as e:  # noqa: BLE001
            errs.append(f"the PC report's accounts: {e.__class__.__name__}")
            unknown.append("acct:")
        if TC.bot_stopped(L):
            unknown.append("acct:")                           # last live balances: a low-room warning is not "fixed"
    else:
        unknown += ["acct:", "k7", "feed:PC status post"]
    R = {"problems": [], "info": []}
    if offline and not feed_file:
        unknown.append("feed:")
    if not offline or feed_file:
        tmp = None
        try:
            ff = feed_file
            if L and not ff:                                   # the same post for feed_checks (no second ntfy read)
                fd, tmp = tempfile.mkstemp(suffix=".json")
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    json.dump(L, fh)
                ff = tmp
            R = TC.feed_checks(site, now, ff) if ff or not L else R
        except Exception as e:  # noqa: BLE001
            errs.append(f"feed checks: {e.__class__.__name__}")
            unknown.append("feed:")
        finally:
            if tmp:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
    if board is None:
        try:
            from tools import board as BD
            board = BD.gather(offline=offline, now=int(now))
        except Exception as e:  # noqa: BLE001
            board = {}
            errs.append(f"board: {e.__class__.__name__}")
            unknown += ["acct:", "notes"]
    k7 = None
    try:
        from engine import clock7
        k7 = clock7.from_post(L, now) if L else None
    except Exception as e:  # noqa: BLE001
        errs.append(f"7-day clocks: {e.__class__.__name__}")
        unknown.append("k7")
    landed = None
    if offline:
        unknown.append("landed:")
    else:
        try:
            landed = landed_facts(ROOT, site, pages)
        except Exception as e:  # noqa: BLE001
            errs.append(f"the landed checks: {e.__class__.__name__}")
            unknown.append("landed:")
    bars = None
    try:                                                      # night-1215-datapull: this clone's NQ/ES bars (pc's committed data/)
        from tools import bars_fresh
        bars = bars_fresh.check(os.path.join(ROOT, "data"), now)
    except Exception as e:  # noqa: BLE001
        errs.append(f"the price data: {e.__class__.__name__}")
        unknown.append("data:")
    return {"now": now, "post": L, "why": why, "truth": T, "feed": _d(R), "board": _d(board), "k7": k7, "errs": errs,
            "landed": landed, "feed_cfg": feed_cfg, "bars": bars,
            "unknown": list(dict.fromkeys(unknown))}


# ------------------------------------------------------------------------------------------------ output landed (lead 2026-12-10)
def _int_out(r):
    out = (getattr(r, "stdout", "") or "").strip()
    return int(out) if getattr(r, "returncode", 1) == 0 and out.isdigit() else None


def _bars_end(path: str) -> int | None:
    """12-11: the last bar time (epoch s) in the cloud's NQ 1-minute file (its last line, ~200 bytes read), or None."""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 400))
            last = [ln for ln in f.read().decode("utf-8", "replace").splitlines() if ln.strip()][-1]
        t = int(float(last.split(",", 1)[0]))
        return t if 1_500_000_000 < t < 4_000_000_000 else None
    except Exception:  # noqa: BLE001
        return None


def landed_facts(root: str = ROOT, site: str = SITE, pages: str = PAGES, run=None) -> dict:
    """When the nightly jobs' output last landed: {learn_t, hubs_t, oldest_t (this clone's oldest commit: how far back "never" means),
    cronos: {t, tasks} | None, cronos_why}. git log on this clone only (the hourly watch fetched pc already), no fetch here."""
    run = run or _git
    out = {"learn_t": _int_out(run(root, "log", "-1", "--format=%ct", "-i", f"--grep={LEARN_RX}", "HEAD", check=False)),
           "hubs_t": _int_out(run(root, "log", "-1", "--format=%ct", "HEAD", "--", HUB_SCORES, check=False))}
    out["bars_t"] = _bars_end(os.path.join(root, "data", "NQ_1m.csv"))
    r = run(root, "log", "--format=%ct", "--reverse", "HEAD", check=False)
    first = (getattr(r, "stdout", "") or "").split("\n", 1)[0].strip()
    out["oldest_t"] = int(first) if first.isdigit() else None
    if getattr(r, "returncode", 1) != 0:
        raise RuntimeError("not a git clone")
    st, why = None, ""
    local = os.path.join(pages, "cronos", "status.json")
    if os.path.exists(local):
        st = load(local) or None
        why = "" if st else "the Pages copy is unreadable"
    else:
        st, why = TC.get(site, "cronos/status.json")
    if isinstance(st, dict):
        tasks = _d(st.get("tasks"))
        ts = [_f(_d(v).get("last_run_t")) for v in tasks.values()]
        t = max([x for x in ts if x] + [0]) or (_f(st.get("t")) if tasks else 0)
        out["cronos"] = {"t": int(t) if t else None, "tasks": len(tasks)}
    else:
        out["cronos"] = None
        out["cronos_why"] = str(why or "not readable")[:60]
    return out


def _wk_h(a, b) -> float:
    try:
        from tools.cronos.fresh import business_hours
        return business_hours(a, b)
    except Exception:  # noqa: BLE001
        return (b - a) / 3600.0


def _when(t) -> str:
    d = dt.datetime.fromtimestamp(t, _et())
    return f"{d:%b} {d.day}"


def _landed_items(F, now) -> list:
    """The [bad] lines for nightly output that did not land (nothing when all landed: a gone bad line leaves "Fixed: ...")."""
    L = F.get("landed")
    if not isinstance(L, dict):
        return []
    out = []
    since = f" (none since {_when(L['oldest_t'])})" if L.get("oldest_t") else ""
    t = L.get("learn_t")
    if not t:
        out.append(_it("bad", "landed:learn", f"Nightly learning never landed on pc{since}: the 20:47 ET job is not shipping", now))
    elif _wk_h(t, now) > LANDED_LEARN_H:
        out.append(_it("bad", "landed:learn", f"Nightly learning last landed on pc {_when(t)} ({ago(now - t)} ago): the 20:47 ET job is not shipping", now))
    t = L.get("hubs_t")
    if not t:
        out.append(_it("bad", "landed:hubs", f"Market Brain hub scores never landed on pc{since}: the hub keeper's branch is not landed", now))
    elif _wk_h(t, now) > LANDED_HUBS_H:
        b = L.get("bars_t")
        if isinstance(b, (int, float)) and not isinstance(b, bool) and b <= t + 86400:   # 12-11: no new bars since = nothing to score
            out.append(_it("warn", "landed:hubs", f"Market Brain hub scores last landed {_when(t)}: they wait on new NQ bars (the cloud's "
                           f"bars end {_when(b)}: the PC's data push)", now))
        else:
            out.append(_it("bad", "landed:hubs", f"Market Brain hub scores last landed {_when(t)} ({ago(now - t)} ago): the hub keeper's branch is not landed", now))
    c = L.get("cronos")
    if not isinstance(c, dict):
        out.append(_it("bad", "landed:cronos", f"CRONOS run log not readable ({L.get('cronos_why') or '?'}): research cards may be stale", now))
    elif not c.get("tasks") or not c.get("t"):
        out.append(_it("bad", "landed:cronos", "CRONOS has never published a run log (cronos/status.json empty): research cards not refreshed", now))
    elif _wk_h(c["t"], now) > LANDED_CRONOS_H:
        out.append(_it("bad", "landed:cronos", f"CRONOS last ran {_when(c['t'])} ({ago(now - c['t'])} ago): the nightly research refresh is not running", now))
    return out


def _bars_items(F, now) -> list:
    """night-1215-datapull: ONE warn line while the cloud's NQ/ES bars are more than 1 CME session old (tools/bars_fresh). Its
    words name only the day the bars end, so it is pushed once when it appears (a changed warn line), not every hour, and once
    more as "Fixed: ..." when the bars catch up. Nothing while they are current."""
    b = F.get("bars")
    if not isinstance(b, dict) or not b.get("stale"):
        return []
    from tools import bars_fresh
    if not F.get("post") and _pc_off_today(now):          # 12-16: the bars come only from the PC; off on purpose = expected
        return [_it("info", "data:bars", bars_fresh.line(b).split(", over")[0].split(":")[0] + ": the PC sends them when it is back on", now)]
    return [_it("warn", "data:bars", bars_fresh.line(b), now)]


# ------------------------------------------------------------------------------------------------ the lines
def _rules_items(F, now) -> list:
    """12-18: MFFU's rules, checked from the cloud once a day (rules_daily). The PC's own check (tools/rules_watch.py from
    pc_report, weekdays 17:05 ET) skips every day the PC is off, so a rule MFFU changes on a weekend reached the bot only
    after a full Monday session. A changed rule = one bad line each (money at risk: the bot still trades by the old value)."""
    R = _d(F.get("rules"))
    rows = [r for r in _l(R.get("rows")) if isinstance(r, dict)]
    if not rows:
        return []
    from tools import rules_watch as RW
    when = dt.datetime.fromtimestamp(_f(R.get("t")) or now, _et()).strftime("%a %-I:%M %p")
    ch = [r for r in rows if r.get("status") == "changed"]
    if ch:
        return [_it("bad", f"rules:{r.get('id')}", clean(f"MFFU changed a rule: {str(r.get('what'))[:44]} {RW.fmt(r, r.get('stored'))} -> "
                    f"{RW.fmt(r, r.get('seen'))} ({when}); the bot still uses {RW.fmt(r, r.get('stored'))}")[:120], now) for r in ch]
    ok = sum(1 for r in rows if r.get("status") == "ok")
    gone = len(rows) - ok
    return [_it("info", "rules", f"MFFU rules: {ok}/{len(rows)} match their help pages (Claude checked {when} ET)"
                + (f"; {gone} not readable" if gone else ""), now)]


def _it(lvl, k, txt, now) -> dict:
    k = re.sub(r"\s+", " ", LONG_DIGITS.sub("", ID_RX.sub("", str(k)))).strip()[:60]
    return {"t": int(now), "lvl": lvl if lvl in LEVELS else "info", "k": k, "txt": clean(txt), "src": "claude"}


FEED_ALIVE_MIN = 9   # a FEED STALE post whose last 1-min bar is at most this old = bars still arriving, just late


def _trading_hours(now) -> bool:
    """12-12: the bots' live window (weekdays 01:30-16:00 ET, no CME full closure: engine/notify.silent_window). Never raises."""
    try:
        from engine import notify
        return bool(notify.silent_window(now))
    except Exception:  # noqa: BLE001
        return False


PC_OFF = os.path.join(ROOT, "research", "livegap", "pc_off.json")


def _pc_off_today(now, path: str | None = None) -> str:
    """12-16 (owner: "PC is off today ... Turned it off."): research/livegap/pc_off.json {"days": ["2026-12-16"], "why": "..."} = the
    owner switched the PC off on purpose on those ET days, so a silent PC is known, not an alarm. Returns the why ('' = not off)."""
    try:
        with open(path or PC_OFF, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return ""
    day = dt.datetime.fromtimestamp(now, _et()).strftime("%Y-%m-%d")
    if not isinstance(d, dict) or day not in [str(x) for x in (d.get("days") or [])]:
        return ""
    return clean(str(d.get("why") or "owner turned it off"))[:60] or "owner turned it off"


def _pc_item(F, now) -> dict:
    L = F.get("post")
    stop = TC.bot_stopped(L) if L else ""
    if not L and _pc_off_today(now):
        return _it("info", "pc", f"PC off today on purpose ({_pc_off_today(now)}): no alerts until it is back", now)
    if not L:
        bt = _f(_d(_d(F.get("board")).get("pc")).get("t"))
        if bt:
            a = now - bt
            lvl = "ok" if a <= PC_LATE_S else "warn" if a <= PC_SILENT_S else "bad"
            return _it(lvl, "pc", f"PC report {ago(a)} old (heartbeat)" + (": fine" if lvl == "ok" else ": the PC is quiet, check it is on"), now)
        why = str(F.get("why") or "")
        if why and why != "offline" and not why.startswith("no status post"):   # rt: Claude's read failed, not the PC
            return _it("warn", "pc", f"Claude could not read the PC report ({why[:40]}): it tries again next check", now)
        lt = _f(F.get("pc_last_t"))                  # 12-12: the archive keeps the last post past ntfy's 12-hour cache
        hot = _trading_hours(now)                    # 12-12: a weekend-long red line read the same on Monday 02:00 ET: say it
        lead = "PC SILENT IN TRADING HOURS: no" if hot else "No"
        if lt and 0 < now - lt:
            return _it("bad", "pc", f"{lead} PC report since {dt.datetime.fromtimestamp(lt, _et()):%a %-I:%M %p} ET ({ago(now - lt)} ago): "
                       "is the PC on and the bot running?", now)
        return _it("bad", "pc", f"{lead} PC report in the last 70 min: is the PC on and the bot running?", now)
    if stop:
        return _it("warn", "pc", f"PC says: {stop}. Accounts show the last live balances", now)
    V = _d(L.get("pc_verdict"))
    if str(V.get("level") or "") == "bad":                 # the PC's own verdict (e.g. BOT DOWN: server not answering) outranks a fresh report
        why = clean(str(V.get("label") or V.get("code") or "PC problem"))
        pos = _d(L.get("pc")).get("position")
        bar_m = re.search(r"bar (\d+) min old", str(V.get("reason") or ""))
        if str(V.get("code") or "") == "FEED" and pos is False and bar_m and int(bar_m.group(1)) <= FEED_ALIVE_MIN:
            # 12-10: posts at 06:30:06 and 06:45:06 ET both said "last 1-minute bar 5 min old": bars kept arriving ~1 min after
            # each 5-min close (a dead feed shows 15, 30 min...). Late, not stopped: never red while flat.
            return _it("warn", "pc", f"PC bars a few min late (flat, last bar {bar_m.group(1)} min old, still arriving): "
                       f"nothing to do unless it passes {FEED_ALIVE_MIN} min", now)
        dead = re.search(r"bar \d+ h old|not running", str(V.get("reason") or ""))   # 12-16 20:16: "last 1-minute bar 25 h old" read as
        if str(V.get("code") or "") == "FEED" and pos is False and not F.get("feed_seen_before") and not dead:   # "a few min late"
            # 12-09: a 5-min bar gap at night flips back on its own (03:21 -> 03:30 ET); flat = no money at risk. Red only if the
            # next check still sees it.
            return _it("warn", "pc", "PC bars a few min late (flat, no trade): usually clears itself; if still there next check, re-add LE_BarFeed", now)
        if str(V.get("code") or "") == "FEED":   # 12-10: no bars = NinjaTrader side (closed / logged out / chart gone), not the bot
            return _it("bad", "pc", f"PC says {why}" + (" (flat, no open trade)" if pos is False else "")
                       + ": open NinjaTrader, log in, put LE_BarFeed back on the MNQ 5-min chart", now)
        return _it("bad", "pc", f"PC says {why}" + (" (flat, no open trade)" if pos is False else "") + ": restart the bot on the PC (GO_LIVE_EVAL.bat + your phrase)", now)
    rt = _f(_d(L.get("reporter")).get("t")) or _f(L.get("t"))
    a = now - rt if rt else None
    if a is None:
        return _it("info", "pc", "PC report in, time unknown", now)
    if a <= PC_LATE_S:
        return _it("ok", "pc", f"PC report {ago(a)} old: fine", now)
    return _it("warn" if a <= PC_SILENT_S else "bad", "pc", f"PC report {ago(a)} old: late (it posts every 15 min)", now)


def _acct_item(k, row, now) -> dict | None:
    spec = TC.ACCTS.get(k, {})
    name = spec.get("name") or row.get("name") or k
    bal, room = row.get("balance"), row.get("room")
    dd = DD.get(spec.get("plan"))
    lvl = "info"
    if row.get("stopped"):
        return _it("info", f"acct:{k}", f"{name}: last live balance {usd(bal)}", now)
    if room is not None and dd:
        lvl = "bad" if room <= dd * 0.10 else "warn" if room <= dd * 0.25 else "info"
    room_t = f", room {usd(room)}" if room is not None else ""
    today = row.get("today")
    today_t = f", today {'+' if today >= 0 else ''}{usd(today)}" if today not in (None, 0, 0.0) else ""
    if row.get("funded"):
        tp = row.get("to_payout")
        head = "payout ready" if tp == 0 else f"{usd(tp)} to payout" if tp is not None else "funded"
        txt = f"{name}: {head}{room_t}{today_t}"
    else:
        tt = row.get("to_target")
        head = "target reached" if tt is not None and tt <= 0 else f"{usd(tt)} to pass" if tt is not None else f"balance {usd(bal)}"
        txt = f"{name}: {head}{room_t}{today_t}"
    if lvl != "info":
        txt += " (low room: careful)" if lvl == "warn" else " (room almost gone)"
    return _it(lvl, f"acct:{k}", txt, now)


def _board_accts(F, now) -> list:
    """Board rows with PC numbers the post's truth does not carry (e.g. a new Rapid from the lifecycle block)."""
    T = {k: v for k, v in _d(F.get("truth")).items() if _d(v).get("src") not in ("nt", "life")}   # balance-only rows (NinjaTrader / last live): the Board says more
    have = {BIZ.get(k) for k in T} | set(T)
    out = []
    for r in _l(_d(F.get("board")).get("accounts")):
        r = _d(r)
        key = str(r.get("key") or "")
        if not key or key in have or r.get("plan_only") or _f(r.get("balance")) is None or str(r.get("src") or "PLAN").startswith("PLAN"):
            continue
        if key in TC.NOT_BOUGHT:
            continue                                      # owner 12-07: never bought (the slot:notbought line says so once)
        stage = str(r.get("chip") or r.get("stage") or "").lower()
        tp = _f(r.get("to_pass"))
        head = "funded" if "funded" in stage else "failed" if "fail" in stage else \
            f"{usd(tp)} to pass" if tp is not None and tp > 0 else "passed" if tp == 0 else f"balance {usd(_f(r['balance']))}"
        room = _f(r.get("room"))
        nm = str(r.get("name") or key)
        dd = 2000.0 if "50K" in nm.upper() else 1000.0 if "25K" in nm.upper() else None
        lvl = "bad" if "fail" in stage else "info"
        if lvl == "info" and room is not None and dd:
            lvl = "bad" if room <= dd * 0.10 else "warn" if room <= dd * 0.25 else "info"   # rt: low room was a quiet info line
        txt = f"{nm}: {head}" + (f", room {usd(room)}" if room is not None else "")
        if lvl == "warn":
            txt += " (low room: careful)"
        elif lvl == "bad" and "fail" not in stage:
            txt += " (room almost gone)"
        out.append(_it(lvl, f"acct:{key}", txt, now))
    return out


def _empty_slots(F) -> list:
    """lead 12-07: the k7 rows of slots with no account behind them: never traded (clock from the slot's start) and NinjaTrader,
    which reports the PC's accounts, has no row for them. Nothing there can be closed for inactivity: one info line, never a warn."""
    post = _d(F.get("post")) or _d(F.get("k7_post"))       # 12-12: PC silent -> the archived post's NinjaTrader block
    nt = [r for r in _l(_d(post.get("nt")).get("a")) if isinstance(r, list) and len(r) > 1]
    if not nt:
        return []                                         # no NinjaTrader block: nothing is called empty
    known = {r[1] for r in nt if r[1]}
    return [r for r in _l(_d(F.get("k7")).get("a")) if isinstance(r, dict) and r.get("base") == "start" and r.get("id")
            and r["id"] not in known]


def _ka_covers(r, now) -> bool:
    """keep-alive ON and its 1-micro trade (last half hour of RTH, engine/keepalive) still ahead: today before its day, or its
    day before 16:15 ET. MFFU's last day itself is never covered (red until a fill shows)."""
    if r.get("on") is not True or not r.get("act"):
        return False
    if r.get("left") is not None and _f(r.get("left")) is not None and _f(r["left"]) <= 0:
        return False
    t = dt.datetime.fromtimestamp(now, _et())
    today, act = t.date().isoformat(), str(r["act"])[:10]
    return today < act or (today == act and (t.hour, t.minute) < (16, 15))


SILENT_WARN_LEFT = 5          # 12-12: PC silent -> warn 5 days out (the owner has to get to the PC; keep-alive needs it on)


def _k7_silent(rows, old, now) -> dict:
    """12-12: the 7-day clocks while the PC is silent (rows rebuilt from its last archived post, re-dated to now). The keep-alive
    and the bots run on the PC, so nothing covers a clock until it is back: warn from SILENT_WARN_LEFT days out, bad from the
    clock's own red (last day tomorrow / today / passed). Names the keep-alive's session: the PC has to be on before it."""
    r = min(rows, key=lambda x: (x.get("left") if x.get("left") is not None else 99, str(x.get("id"))))
    left = r.get("left")
    same = [x for x in rows if x.get("hard") == r.get("hard")]
    who = r.get("nm") if len(same) == 1 else f"{len(same)} accounts"
    when = "TODAY" if left == 0 else "PASSED" if left is not None and left < 0 else f"in {left} day{'s' if left != 1 else ''}"
    lvl = "bad" if any(x.get("lvl") == "bad" for x in rows) else \
        "warn" if any(x.get("lvl") == "warn" or (x.get("left") is not None and x["left"] <= SILENT_WARN_LEFT) for x in rows) else "ok"
    at = dt.datetime.fromtimestamp(old, _et())
    since = f"{at:%a} {at.hour % 12 or 12}:{at:%M} {'AM' if at.hour < 12 else 'PM'}"
    today = dt.datetime.fromtimestamp(now, _et()).date().isoformat()
    act = str(r.get("act") or "")[:10]
    if r.get("on") is True and act and act >= today and (left or 0) > 0:
        tail = f"on by {day_words(act)} 3 PM ET for keep-alive"
    else:
        tail = "turn it on so a trade can keep it open"
    if lvl == "ok":
        return _it("ok", "k7", f"7-day clocks: all OK, next {day_words(r['hard'])} (PC's last report {since} ET)", now)
    return _it(lvl, "k7", f"7-day clock: {who} last day {day_words(r['hard'])} ({when}). PC off since {since}: {tail}", now)


def _k7_item(F, now) -> dict | None:
    k7 = _d(F.get("k7"))
    empty = {r["id"] for r in _empty_slots(F)}
    rows = [r for r in _l(k7.get("a")) if isinstance(r, dict) and r.get("hard") and r.get("id") not in empty]
    if not rows:
        return None
    old = _f(F.get("k7_old"))                             # 12-12: clocks from the archived post (PC silent): nothing can trade
    if old:
        return _k7_silent(rows, old, now)
    worst = [r for r in rows if r.get("lvl") in ("warn", "bad")]
    if not worst:
        nxt = min(r["hard"] for r in rows)
        return _it("ok", "k7", f"7-day clocks: all OK, next {day_words(nxt)}", now)
    risky = [r for r in worst if not _ka_covers(r, now)]
    pick = risky or worst
    r = min(pick, key=lambda x: (x.get("left") if x.get("left") is not None else 99))
    left = r.get("left")
    when = "TODAY" if left == 0 else "PASSED" if left is not None and left < 0 else f"in {left} day{'s' if left != 1 else ''}"
    more = f" (+{len(pick) - 1} more)" if len(pick) > 1 else ""
    head = f"7-day clock: {r.get('nm')} last day {day_words(r['hard'])} ({when}){more}"
    if not risky:                                         # keep-alive will trade first: nothing for the owner to do
        return _it("info", "k7", head + f", keep-alive ON: it trades 1 micro {day_words(r['act'])} 3:30-4 PM ET unless a bot trade comes first", now)
    missed = [x for x in risky if x.get("on") is True and x.get("act")]
    ka = {True: "keep-alive ON", False: "keep-alive OFF: one small trade keeps it open"}.get(r.get("on"), "")
    if r in missed and (left is None or left > 0):
        ka = f"keep-alive did not fill on {day_words(r['act'])}: one small trade keeps it open"
    return _it("bad" if any(x.get("lvl") == "bad" for x in risky) or missed else "warn", "k7", head + (f", {ka}" if ka else ""), now)


def _feed_key(p) -> str:
    """A stable, public-safe key: no ids, no numbers (an age or a $ changes every run)."""
    where = ID_RX.sub("", str(p.get("where") or ""))
    what = re.sub(r"[\d$,.:+#-]+", "", ID_RX.sub("", str(p.get("what") or "")))[:40]
    return "feed:" + re.sub(r"\s+", " ", f"{where}|{what}").strip()[:54]


def _money_of(s):
    m = re.search(r"-?\$?\s?([\d,]+(?:\.\d+)?)", str(s or ""))
    try:
        v = float(m.group(1).replace(",", "")) if m else None
    except ValueError:
        return None
    return -v if v is not None and str(s).strip().startswith("-") else v


FILE_WORDS = {"edge.json": "edge", "trading/trades.json": "trades", "business/payday.json": "payday", "business/fleet_plan.json": "fleet plan",
              "home.json": "home", "data.json": "data", "nq/brief.json": "NQ brief", "kalshi/k8.json": "Kalshi", "nq/news_week.json": "news"}


def _feed_items(F, now, covered=()) -> list:
    """truth_check's problems in owner words. Stale site files are one line; an account the Board already shows with PC numbers
    is not called missing; the PC-age / no-post lines are this watch's own 'pc' line."""
    out, stale = [], []
    cov = {re.sub(r"[()]", "", str(c)).lower() for c in covered if c}   # "Rapid EOD 25K (#2)" (Board) = "Rapid EOD 25K #2"
    off = not F.get("post") and bool(_pc_off_today(now))   # 12-16: PC off on purpose -> its missing numbers are expected (info)
    unk = F.get("unknown")
    if off and isinstance(unk, list):                      # ...and known: merge() must not keep the old warn lines as 'unseen'
        unk[:] = [u for u in unk if u != "feed:PC status post"]
    for p in _l(_d(F.get("feed")).get("problems")):
        p = _d(p)
        what = str(p.get("what") or "")
        where = str(p.get("where") or "")
        if OWN.search(what):
            continue
        lvl = "bad" if p.get("level") == "bad" else "warn"
        if where.startswith("PC status post") and "is not in the PC's report" in what:
            nm = what.split(" is not in the PC's report")[0]
            if re.sub(r"[()]", "", nm).lower() in cov:
                continue
            txt = nm + ": not in the PC's report yet"
            if off:
                lvl, txt = "info", nm + ": no PC numbers today (PC off on purpose)"
        elif "could not load" in what:
            txt = f"Site file {where} did not load"
        elif re.search(r"\bold \(allowed", what):
            stale.append((where, what.split(" old (allowed")[0]))
            continue
        elif where.startswith("edge.json eh"):
            m = re.search(r"data to (\d{4}-\d{2}-\d{2})", what)
            txt = f"ATLAS edge light on the site uses old data (to {day_words(m.group(1)) if m else '?'})"
        elif p.get("wrong") and p.get("right"):
            who = what.split(":")[0] if ":" in what else \
                next((sp["name"] for sp in TC.ACCTS.values() if sp["name"] in what), None) or \
                (TC.ACCTS["z50k"]["name"] if "50K" in what else "an account")
            w, r = _money_of(p["wrong"]), _money_of(p["right"])
            txt = (f"Site file {where.split(' ')[0]} shows {who} at {usd(w) if w is not None else p['wrong']}, "
                   f"the PC says {usd(r) if r is not None else p['right']} (pages using the PC report are right)")
        else:
            txt = f"{where}: {re.split(r': LEAD_WIRES', what)[0]}"
        out.append(_it(lvl, _feed_key(p), txt, now))
    if stale:
        names = [FILE_WORDS.get(w, w) for w, _ in stale]
        oldest = max(stale, key=lambda x: _age_s(x[1]))[1]
        txt = (f"{len(stale)} site files not refreshed: " if len(stale) > 1 else "Site file not refreshed: ") + \
            ", ".join(names) + f" (oldest {oldest})"
        pc_fed = off and all(w in PC_FED for w, _ in stale)   # only the PC refreshes these: stale is expected on an off day
        out.append(_it("info" if pc_fed else "warn", "feed:stale", txt + (": they refresh when the PC is back" if pc_fed else ""), now))
    return out


PC_FED = {"edge.json", "trading/trades.json", "business/payday.json", "home.json"}   # site files rebuilt from the PC's report / bars


def _age_s(words: str) -> float:
    m = re.match(r"([\d.]+) (min|h|days)", str(words))
    return float(m.group(1)) * {"min": 60, "h": 3600, "days": 86400}[m.group(2)] if m else 0.0


PW_WORDS = {"s": "slept", "w": "woke", "x": "restarted without a clean shutdown (power cut / crash / held button)",
            "u": "restarted by", "d": "shut down", "b": "started", "a0": "unplugged (on battery)", "a1": "plugged back in"}


def _pw_w(code: str) -> str:
    return PW_WORDS.get(code) or ("" if code[:1] == "a" else PW_WORDS.get(code[:1], ""))


def _pw_item(F, now) -> dict | None:
    """12-11: the PC report's "pw" (engine/ops_checks.power_tiny: its newest power events, [t, code]) as one info line, so a quiet
    night says WHY (sleep, Windows Update restart, power cut). Only when something in the last 24 h slept / restarted the PC."""
    pw = _l(_d(F.get("post")).get("pw"))
    rows = [r for r in pw if isinstance(r, list) and len(r) == 2 and isinstance(r[0], (int, float)) and isinstance(r[1], str)
            and _pw_w(r[1]) and 0 <= now - r[0] <= 86400]
    a1 = [r[0] for r in rows if r[1] == "a1"]
    if not any(r[1][:1] in "sxud" or (r[1] == "a0" and not any(t > r[0] for t in a1)) for r in rows):
        return None                                       # an unplug already undid by a newer plug-in alone says nothing
    def one(r):
        c, rest = r[1][:1], r[1][1:]
        extra = f" {clean(rest)[:20]}" if c == "u" and rest else (f" (Windows reason {rest})" if c == "s" and rest.isdigit() else "")
        return f"{_pw_w(r[1])}{extra} {dt.datetime.fromtimestamp(r[0], _et()):%a %-I:%M %p} ET"
    return _it("info", "pw", "PC power: " + "; ".join(one(r) for r in sorted(rows)[-4:]), now)


def _rd_superseded(L: dict) -> bool:
    """night-1217: "rd" rides the le-live-ext post (every 2nd run, or when its news changed), so the merged post can carry a readiness
    blocker from an OLDER run than its core. 12-16 21:33 ET: the core said TRADING YOUR EVAL (level good) while the 21:18 ext still said
    "Price bars are stale (1 min feed)" -> a fixed problem stayed on the site as a warn. True = the rd block is not newer than this
    post's core AND that core's own verdict is good (TRADING): the blocker is old news. 12-17 finder: the SAME run counts too. tools/pc_report
    reads rd from data/ready_last.json (engine/readiness.tick, every 5 min), so in one post it is never fresher than the core's own live
    probe: 19:19 ET the core said TRADING (the server answered) while its rd still said "Dashboard server is not running" (06:32 and 14:32
    the same). An ext NEWER than the core, or no times at all = kept."""
    if str(_d(L.get("pc_verdict")).get("level") or "") != "good":
        return False
    rd = _d(L.get("rd"))
    # only a blocker the TRADING verdict itself contradicts (it needs fresh bars, a running + reporting bot and a connected
    # NinjaTrader), and only when it is the one blocker: "Windows restart is pending" or a clock warning can stand next to TRADING,
    # and the ext carrying them is only re-sent every 2nd run, so dropping them would flap the line on / off hour to hour
    try:
        n = int(rd.get("n") or 1)
    except (TypeError, ValueError):
        n = 2
    if n > 1 or not RD_TRADING_CONTRADICTS.search(str(rd.get("b") or "")):
        return False
    ct = _f(_d(L.get("reporter")).get("t")) or _f(L.get("t"))
    kt = _f(_d(L.get("ext_kt")).get("rd")) or _f(L.get("ext_t"))   # ext_t (newest ext used) >= rd's own time: a safe stand-in
    return bool(ct and kt and kt <= ct)


# engine/readiness blockers a TRADING YOUR EVAL verdict (engine/accounts.verdict: fresh feed, bot + server up, NinjaTrader connected)
# cannot coexist with
RD_TRADING_CONTRADICTS = re.compile(r"price bars are stale|is not running|not reporting|ninjatrader is not connected|order folder missing", re.I)


def _rd_item(F, now) -> dict | None:
    """12-16 finder: the PC report's readiness block "rd" (engine/readiness.public_block: s ok / warn / no, w window, b first blocker,
    f its fix) was never read here, so 12-15's "Windows restart is pending" (posted from 17:00 ET) reached nobody before the PC went
    silent at 19:17 ET. One warn line while the blocker stands; when the PC is silent, the archived last post says why it may be quiet."""
    L = _d(F.get("post"))
    live = bool(L)
    if not live:
        if _pc_off_today(now):                            # off on purpose: its last readiness line is old news
            return None
        L = _d(F.get("k7_post"))                          # PC silent: the newest archived post (k7_from_archive)
    rd = _d(L.get("rd"))
    if rd.get("s") not in ("warn", "no"):
        return None
    b = clean(str(rd.get("b") or ""))[:60].strip()
    if not b:
        return None
    if _rd_superseded(L):
        return None
    restart = "restart" in b.lower()
    if live:
        fx = clean(str(rd.get("f") or ""))[:100].strip()
        w = clean(str(rd.get("w") or ""))[:10].strip()
        return _it("warn", "rd", f"PC says{f' before {w} ET' if w else ''}: {b}" + (f". Fix: {fx}" if fx else ""), now)
    rt = _f(_d(L.get("reporter")).get("t")) or _f(L.get("t"))
    when = f" ({dt.datetime.fromtimestamp(rt, _et()):%a %-I:%M %p} ET)" if rt else ""
    return _it("warn", "rd", f"PC's last report{when}: {b}" + (". Likely restarted: sign in on the PC" if restart else ""), now)


def _pb_item(F, now) -> dict | None:
    """12-11 evening: the PC report's "pb" = [ac, battery %]. On battery = the "plugged in" never-sleep settings do not hold, so the
    PC sleeps or runs flat (the quiet nights). One warn line, with the report's time (a quiet PC's LAST report says why it went quiet)."""
    L = _d(F.get("post"))
    pb = _l(L.get("pb"))
    if len(pb) != 2 or pb[0] != 0 or isinstance(pb[0], bool):
        return None
    pct = pb[1] if isinstance(pb[1], int) and not isinstance(pb[1], bool) and 0 <= pb[1] <= 100 else None
    rt = _f(_d(L.get("reporter")).get("t")) or _f(L.get("t"))
    when = f" at its {dt.datetime.fromtimestamp(rt, _et()):%a %-I:%M %p} ET report" if rt and now - rt > 1200 else ""
    return _it("warn", "pb", f"PC was on battery{f' ({pct}% left)' if pct is not None else ''}{when}: plug the charger in and leave it in "
               "(the never-sleep settings only hold when plugged in)", now)


def items(F: dict) -> list:
    """This run's lines, worst first (the summary line on top)."""
    now = F["now"]
    errs = list(F.get("errs") or [])
    unknown = F.setdefault("unknown", [])

    def part(fam, word, fn, *a):
        """rt 2026-12-03: one odd source value (a text where a number belongs) crashed the whole run, so the file kept its old lines.
        Now that part is an info line and its family's warn / bad lines are kept (never turned into "Fixed")."""
        try:
            return fn(*a)
        except Exception as e:  # noqa: BLE001
            errs.append(f"{word}: {e.__class__.__name__}")
            unknown.append(fam)
            return None

    cur = [part("pc", "the PC report", _pc_item, F, now) or _it("warn", "pc", "Claude could not check the PC report this time", now)]
    pw = part("pc", "the PC power events", _pw_item, F, now)
    if pw:
        cur.append(pw)
    pb = part("pc", "the PC charger line", _pb_item, F, now)
    if pb:
        cur.append(pb)
    rd = part("pc", "the PC readiness line", _rd_item, F, now)
    if rd:
        cur.append(rd)
    T = _d(F.get("truth"))
    for k in TC.ACCTS:
        if k in T and _d(T[k]).get("src") not in ("nt", "life"):   # a balance-only row (NinjaTrader / last live): the Board line says more
            it = part("acct:", "an account line", _acct_item, k, _d(T[k]), now)
            if it:
                cur.append(it)
    cur += _l(part("acct:", "the Board's accounts", _board_accts, F, now))
    k7 = part("k7", "the 7-day clocks", _k7_item, F, now)
    if k7:
        cur.append(k7)
    es = _l(part("k7", "the 7-day clocks", _empty_slots, F))
    nb = [r for r in es if r.get("id") in TC.NOT_BOUGHT]
    es = [r for r in es if r.get("id") not in TC.NOT_BOUGHT]
    if es:
        cur.append(_it("info", "slot:empty", ", ".join(str(r.get("nm") or r["id"]) for r in es) +
                       ": NinjaTrader shows no account behind this slot (never traded). Nothing can trade there; if you bought it, "
                       "NinjaTrader can't see it (Connections: reconnect MFFU)", now))
    if nb:
        cur.append(_it("info", "slot:notbought", ", ".join(str(r.get("nm") or r["id"]) for r in nb) +
                       ": not bought (you said so 12-07). Its PC slot is still set up, so its keep-alive may ask for a hand trade: ignore it", now))
    covered = [TC.ACCTS[k]["name"] for k in T if k in TC.ACCTS] + [it["txt"].split(":")[0] for it in cur if it["k"].startswith("acct:")]
    cur += _l(part("feed:", "the site checks", _feed_items, F, now, covered))
    cur += _l(part("landed:", "the landed checks", _landed_items, F, now))
    cur += _l(part("data:", "the price data", _bars_items, F, now))
    cur += _l(part("rules", "the MFFU rule check", _rules_items, F, now))
    on = _l(_d(F.get("board")).get("open_notes"))
    if on:
        cur.append(_it("info", "notes", f"{len(on)} note{'s' if len(on) > 1 else ''} from you waiting for Claude", now))
    for e in errs:
        cur.append(_it("info", "err:" + e.split(":")[0], f"Claude could not read {e}", now))
    seen, uniq = set(), []
    for it in cur:
        if it["k"] not in seen and it["txt"] not in seen and it["txt"]:
            seen.update((it["k"], it["txt"]))
            uniq.append(it)
    uniq.sort(key=lambda x: LEVELS.index(x["lvl"]))
    return [_head(uniq, now)] + uniq


def _head(rows, now) -> dict:
    """the summary line over the problem lines (not the Fixed lines)"""
    probs = [x for x in rows if x.get("lvl") in ("warn", "bad") and x.get("k") != "watch" and not str(x.get("k")).startswith("fixed:")]
    nb = len(probs)
    hh = dt.datetime.fromtimestamp(now, _et()).strftime("%I:%M %p ET").lstrip("0")
    return _it("bad" if any(x["lvl"] == "bad" for x in probs) else "warn" if nb else "ok", "watch",
               f"Claude checked at {hh}: " + (f"{nb} thing{'s' if nb > 1 else ''} to look at" if nb else "all fine"), now)


# ------------------------------------------------------------------------------------------------ merge with the last file
def merge(prev: dict | None, cur: list, now: float, unknown=()) -> dict:
    """The new document: this run's lines first, then the history (Fixed lines + still-wanted older lines), <= 20, newest first.
    A previous warn / bad line whose k is gone or now ok / info leaves 'Fixed: <old text>'. A Fixed line for a k that is a problem
    again goes.
    unknown (rt 2026-12-03): key prefixes this run could not see (no PC report -> 'acct:' / 'k7'; a failed site check -> 'feed:').
    Before, a 7-day-clock or low-room warning turned into a green "Fixed: ..." the moment the PC report went missing, i.e. exactly
    when it mattered. Now such a warn / bad line stays as it was (its old time) until a run that can see it says otherwise."""
    now = int(now)
    unk = tuple(str(u) for u in (unknown or ()) if u)
    cur = list(cur)
    cur_k = {x["k"]: x for x in cur}
    hist, fixed, kept = [], [], []
    for p in _l(_d(prev).get("items")):
        if not isinstance(p, dict) or not p.get("k"):
            continue
        k = str(p["k"])
        if k.startswith("fixed:"):
            base = k[6:]
            if base in cur_k and cur_k[base]["lvl"] in ("warn", "bad"):
                continue                                         # broken again: the Fixed line goes
            if (_f(p.get("t")) or 0) < now - FIXED_KEEP_S:
                continue                                         # a day old: gone
            hist.append(p)
            continue
        if k == "watch":
            continue
        weaker = k not in cur_k or cur_k[k]["lvl"] in ("ok", "info")
        if p.get("lvl") in ("warn", "bad") and weaker and unk and k.startswith(unk):
            kept.append(p)                                       # not seen this run: still a problem
            continue
        if p.get("lvl") in ("warn", "bad") and weaker:
            fixed.append({"t": now, "lvl": "ok", "k": "fixed:" + k, "txt": clean("Fixed: " + str(p.get("txt") or k)), "src": "claude"})
    fk = {x["k"] for x in fixed}
    hist = [h for h in hist if h["k"] not in fk]
    hist.sort(key=lambda x: -int(_f(x.get("t")) or 0))
    if kept:
        kk = {p["k"] for p in kept}
        cur = [x for x in cur if x["k"] not in kk]
        body = [x for x in cur if x["k"] != "watch"] + kept
        body.sort(key=lambda x: LEVELS.index(x["lvl"]) if x.get("lvl") in LEVELS else 2)
        cur = [_head(body, now)] + body
    out = list(cur) + fixed + hist
    seen, uniq = set(), []
    for it in out:
        if it["k"] in seen:
            continue
        seen.add(it["k"])
        uniq.append(it)
    return scrub_doc({"v": 1, "t": now, "items": uniq[:MAX_ITEMS]})


def load(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as fh:
            j = json.load(fh)
        return j if isinstance(j, dict) else {}
    except (OSError, ValueError):
        return {}


def write(doc: dict, path: str = OUT) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    os.replace(path + ".tmp", path)
    return path


# ------------------------------------------------------------------------------------------------ push (Pages checkout, one file)
def _git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, timeout=120)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:2])}: {(r.stderr or r.stdout).strip()[:200]}")
    return r


_AGE_RX = re.compile(r"\d+(?:\.\d+)?\s*(?:min|h|days)\b|\d{1,2}:\d\d [AP]M ET")


def material(doc) -> list:
    """What makes a push worth it: every line's k + lvl, and the words of the warn / bad lines (ages and the check time left out:
    they change every run)."""
    out = []
    for x in _l(_d(doc).get("items")):
        x = _d(x)
        if str(x.get("k")).startswith("fixed:"):
            out.append((x.get("k"), x.get("lvl"), ""))
            continue
        txt = _AGE_RX.sub("#", str(x.get("txt") or "")) if x.get("lvl") in ("warn", "bad") or x.get("k") == "watch" else ""
        out.append((x.get("k"), x.get("lvl"), txt))
    return sorted(out, key=str)


def should_push(doc: dict, pushed: dict, now: float, pushes_today: int = 0) -> tuple:
    """(push?, why). A NEW bad line always goes; a 3-hour heartbeat always goes (at most 8 a day: 12-10, a night of changed lines
    used the cap by 10:41 ET and the phone showed 'Claude checked at 9:41 AM' all afternoon); else a changed problem line, at most
    MAX_PUSHES_DAY a day (a capped change waits for the next heartbeat, so the site is never more than 3 h behind). A bad line that
    CLEARED also always goes, so the phone never keeps an alarm that is over."""
    pushed = _d(pushed)
    old_bad = {x.get("k") for x in _l(pushed.get("items")) if isinstance(x, dict) and x.get("lvl") == "bad"}
    if any(x.get("lvl") == "bad" and x.get("k") not in old_bad and not str(x.get("k")).startswith("fixed:") for x in _l(doc.get("items"))):
        return True, "a new bad line"
    now_bad = {x.get("k") for x in _l(doc.get("items")) if isinstance(x, dict) and x.get("lvl") == "bad"}
    if old_bad - now_bad - {"watch"}:      # 12-15: a pushed BOT DOWN that cleared 10 min later sat on the phone for hours behind the cap
        return True, "a bad line cleared"
    age = now - (_f(pushed.get("t")) or 0)
    if age >= HEARTBEAT_S:
        return True, "heartbeat"
    if pushes_today >= MAX_PUSHES_DAY:
        return False, f"already {pushes_today} pushes today (max {MAX_PUSHES_DAY}; a new or cleared bad line still goes, the 3-hour heartbeat too)"
    if material(doc) != material(pushed):
        return True, "a problem line changed"
    return False, f"nothing new (last push {ago(age)} ago)"


def new_bad(doc: dict, pushed: dict | None) -> list:
    """12-19: the bad lines the last pushed copy did not have, oldest rule of should_push ("a new bad line"). The hourly watch now
    runs in a fresh session per fire (no memory of the last run): it prints these as NEW BAD lines and tells the owner only them."""
    old = {_d(x).get("k") for x in _l(_d(pushed).get("items")) if _d(x).get("lvl") == "bad"}
    return [str(_d(x).get("txt")) for x in _l(_d(doc).get("items"))
            if _d(x).get("lvl") == "bad" and _d(x).get("k") not in old and not str(_d(x).get("k")).startswith("fixed:")]


def _pushes_today(pages, run) -> int:
    day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT00:00:00Z")
    r = run(pages, "log", f"--since={day}", "--grep=^claude watch", "--format=%h", check=False)
    return len([x for x in (getattr(r, "stdout", "") or "").split() if x])


def push(doc: dict, pages: str = PAGES, rel: str = PAGES_REL, run=_git, now: float | None = None, force: bool = False) -> str:
    """Pull (fast-forward only; a diverged clean copy rebases), write nq/updates.json, commit ONLY that path, push (a push refused
    because the site moved on: pull --rebase, push once more). Returns a plain result line."""
    if not os.path.isdir(os.path.join(pages, ".git")):
        return f"no Pages checkout at {pages}: not pushed"
    if run(pages, "pull", "--ff-only", "-q", check=False).returncode != 0:
        run(pages, "pull", "--rebase", "-q")                    # rt: a stuck local commit made every later run fail
    dst = os.path.join(pages, rel)
    if not force:
        ok, why = should_push(doc, load(dst), float(now or time.time()), _pushes_today(pages, run))
        if not ok:
            return f"not pushed: {why}"
    write(doc, dst)
    run(pages, "add", "--", rel)
    if not run(pages, "diff", "--cached", "--name-only", "--", rel, check=False).stdout.strip():
        return "Pages copy unchanged: nothing to push"
    run(pages, "-c", f"user.name={GIT_NAME}", "-c", f"user.email={GIT_EMAIL}", "commit", "-q", f"--author={GIT_NAME} <{GIT_EMAIL}>",
        "-m", "claude watch: nq/updates.json", "--", rel)
    if run(pages, "push", "-q", "origin", "HEAD", check=False).returncode != 0:
        run(pages, "pull", "--rebase", "-q")
        run(pages, "push", "-q", "origin", "HEAD")
    return f"pushed {rel}"


# ------------------------------------------------------------------------------------------------ main
def _feed_seen(prev):
    """True when the last check already showed the PC's bar feed late (warn or bad), so a 2nd in a row goes red."""
    return any(_d(p).get("k") == "pc" and _d(p).get("lvl") in ("warn", "bad")
               and ("FEED" in str(_d(p).get("txt")) or "bars a few min" in str(_d(p).get("txt")))
               for p in _l(_d(prev).get("items")))


ARCHIVE_DAYS = 10             # 12-12: day files read back (was 4: a PC off from Fri lost its last post by Tue, when the 7-day clocks bite)


def _archive_last_t(d, now) -> float | None:
    """12-12: the newest PC status post time in the archive folder d (today and the ARCHIVE_DAYS - 1 before), or None. Never raises."""
    if not d:
        return None
    try:
        from tools import feed_archive as FA
        best = None
        for k in range(ARCHIVE_DAYS):
            for r in FA.read_day(FA.day_path(d, FA.day_of(now - k * 86400))):
                t = _f(_d(r).get("time"))
                if str(_d(r).get("kind") or "").startswith("le-live") and t and t <= now + 300 and (best is None or t > best):
                    best = t
            if best:
                return best
        return None
    except Exception:  # noqa: BLE001
        return None


def _archive_post(d, now) -> dict | None:
    """12-12: the PC's newest status post rebuilt from the archive folder d (its core + ext parts, tools/pc_feed.pick over today
    and the ARCHIVE_DAYS - 1 before), or None. For the 7-day clocks while the PC is silent: past ntfy's 12-hour cache the live read has
    nothing, yet the clocks (last fill days) cannot have moved since. Never raises."""
    if not d:
        return None
    try:
        from tools import feed_archive as FA, pc_feed as PF
        rows = []
        for k in range(ARCHIVE_DAYS):
            rows += FA.read_day(FA.day_path(d, FA.day_of(now - k * 86400)))
        msgs = [{"event": "message", "time": int(_f(r.get("time"))), "message": json.dumps(r["msg"])} for r in rows
                if isinstance(r, dict) and isinstance(r.get("msg"), dict) and str(r.get("kind") or "").startswith("le-live")
                and _f(r.get("time")) and _f(r.get("time")) <= now + 300]
        L = PF.pick(msgs)
        return L if isinstance(L, dict) else None
    except Exception:  # noqa: BLE001
        return None


def _k7_redate(k7, now) -> dict | None:
    """12-12: an old post's 7-day block re-dated to now (left / sessions / level recomputed by engine/clock7.row from each row's
    last fill, or its start for a never-traded slot). None when no row survives. Never raises."""
    try:
        from engine import clock7
        out = []
        for r in _l(_d(k7).get("a")):
            if not isinstance(r, dict) or not r.get("id") or not r.get("hard"):
                continue
            try:
                lim = int(r.get("lim") or clock7.LIMIT_DAYS)
                base = dt.date.fromisoformat(str(r["hard"])[:10]) - dt.timedelta(days=lim)
            except (TypeError, ValueError):
                continue
            if r.get("base") == "fill" and r.get("lf"):
                n = clock7.row(r["id"], r.get("nm") or r["id"], r["lf"], None, now, r.get("on"))
            else:
                n = clock7.row(r["id"], r.get("nm") or r["id"], None, (base + dt.timedelta(days=1)).isoformat(), now, r.get("on"))
            if n:
                out.append(n)
        return {"t": int(now), "a": sorted(out, key=lambda x: (x["left"], x["id"]))} if out else None
    except Exception:  # noqa: BLE001
        return None


SEED_MAX_AGE_S = 14 * 86400   # a k7 seed older than this is not used (the clocks it knew have long run out)


def k7_from_archive(F: dict, d, now, seed=None) -> None:
    """12-12: no live post -> the 7-day clocks from the archive (F["k7"], F["k7_old"] = that post's time, F["k7_post"] for the
    empty-slot check) and 'k7' leaves F["unknown"]. No archive clocks (a new container wiped the scratchpad folder) -> from
    seed, the last run's public-safe rows in nq/updates.json "k7seed" (k7_seed). Nothing changes when a live post exists."""
    if F.get("post") or F.get("k7"):
        return
    AP = _archive_post(d, now) if d else None
    try:
        from engine import clock7
        k7 = _k7_redate(clock7.from_post(AP, now), now) if AP else None
    except Exception:  # noqa: BLE001
        k7 = None
    if k7:
        F["k7"], F["k7_old"], F["k7_post"] = k7, _f(_d(AP.get("reporter")).get("t")) or _f(AP.get("t")), AP
    else:
        sd = _d(seed)
        st = _f(sd.get("t"))
        rows = [dict(r, id=r["nm"]) for r in _l(sd.get("a")) if isinstance(r, dict) and r.get("nm") and r.get("hard")]
        k7 = _k7_redate({"a": rows}, now) if rows and st and 0 <= now - st <= SEED_MAX_AGE_S else None
        if not k7:
            return
        F["k7"], F["k7_old"], F["k7_post"] = k7, st, None
    F["unknown"] = [u for u in _l(F.get("unknown")) if u != "k7"]


def k7_seed(F: dict) -> dict | None:
    """12-12: this run's 7-day rows, public-safe (account names + days: no ids, no $; never-bought empty slots left out), for
    nq/updates.json "k7seed", so a run whose scratchpad archive is gone can still count the clocks of a silent PC. None when
    this run knows no clocks."""
    try:
        empty = {r.get("id") for r in _empty_slots(F)}
        rows = [{k: r[k] for k in ("nm", "base", "lf", "hard", "lim", "on", "act") if r.get(k) is not None}
                for r in _l(_d(F.get("k7")).get("a")) if isinstance(r, dict) and r.get("hard") and r.get("nm")
                and r.get("id") not in empty]
        post = _d(F.get("post"))
        t = _f(F.get("k7_old")) or _f(_d(post.get("reporter")).get("t")) or _f(post.get("t"))
        return {"t": int(t), "a": [dict(r, nm=clean(r["nm"])[:40]) for r in rows[:12]]} if rows and t else None
    except Exception:  # noqa: BLE001
        return None


def _feed_recovered(d, since, now) -> bool:
    """True when a PC status post in the archive folder d, newer than the last check (since), said TRADING / good. 12-10: the
    PC samples its feed right on the 5-min boundary, so a FEED STALE post at 05:30 / 05:59 / 06:30 ET was each followed by
    TRADING YOUR EVAL a minute later; an hourly check that hit two such samples went red on a feed that was working."""
    if not d or not since:
        return False
    try:
        from tools import feed_archive as FA
        rows = []
        for day in sorted({FA.day_of(since), FA.day_of(now)}):
            rows += FA.read_day(FA.day_path(d, day))
    except Exception:  # noqa: BLE001 - no archive = the old rule (2nd sight in a row goes red)
        return False
    return any(_d(r).get("kind") == "le-live" and _f(_d(r).get("time")) > since
               and str(_d(_d(_d(r).get("msg")).get("pc_verdict")).get("level") or "") == "good" for r in rows)


def archive_feed(d: str, F: dict | None = None, offline: bool = False, check=None) -> str:
    """tools/feed_archive.py into d (the topic from the site's status_feed.json, else the known one). Never raises: one line.
    A folder inside a git checkout is written only while the repo is private (feed_archive.gate; check = a fake for tests)."""
    if offline:
        return "feed archive: skipped (offline)"
    try:
        from tools import feed_archive as FA
        why = FA.gate(d, check=check)
        if why:
            return why
        topic = _d(_d(F).get("feed_cfg")).get("topic") or FA.TOPIC
        base = _d(_d(F).get("feed_cfg")).get("ntfy") or FA.NTFY
        return FA._say(FA.archive(d, topic=topic, base=base), d)
    except Exception as e:  # noqa: BLE001 - the watch carries on whatever the archive does
        return f"feed archive failed ({e.__class__.__name__}: {str(e)[:80]}): the watch carries on"


def rules_daily(d, now, run: bool = True, runner=None) -> dict | None:
    """MFFU rule check at most once an ET day, kept in the archive folder (outside any repo): the cached result, a fresh one
    when today has none (run=True), or None. A failed fetch keeps the last result; never raises."""
    if not d:
        return None
    path = os.path.join(d, "rules_watch.json")
    try:
        with open(path, encoding="utf-8") as f:
            old = json.load(f)
        old = old if isinstance(old, dict) else None
    except (OSError, ValueError):
        old = None
    today = dt.datetime.fromtimestamp(now, _et()).date().isoformat()
    if not run or (old and old.get("day") == today):
        return old
    try:
        if runner is None:
            from tools import rules_watch as RW
            runner = RW.run
        res = runner()
        if not isinstance(res, dict) or not res.get("rows"):
            return old
        res = {**res, "day": today}
        os.makedirs(d, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(res, f)
        os.replace(tmp, path)
        return res
    except Exception:  # noqa: BLE001
        return old


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Claude's health check -> nq/updates.json (the dashboard's Updates spot).")
    ap.add_argument("--dry-run", action="store_true", help="print the items, write nothing")
    ap.add_argument("--push", action="store_true", help="also commit + push nq/updates.json in the Pages checkout (that file only)")
    ap.add_argument("--site", default=SITE)
    ap.add_argument("--feed", default=None, help="a saved PC post instead of ntfy")
    ap.add_argument("--offline", action="store_true", help="no ntfy, no board git fetch")
    ap.add_argument("--pages", default=PAGES)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--archive-dir", default=None, help="also archive the ntfy status topic (last 12 h) into this folder's ET day "
                    "files (tools/feed_archive.py); every run, so nothing is lost between the nightly merges")
    a = ap.parse_args(argv)
    now = time.time()
    F = collect(a.site, now, a.feed, a.offline, pages=a.pages)
    prev = load(os.path.join(a.pages, PAGES_REL)) if a.push else {}
    prev = prev or load(a.out)
    if a.archive_dir and not a.dry_run:                     # first, so the feed rule below sees the newest PC posts
        print(archive_feed(a.archive_dir, F, a.offline))
    F["pc_last_t"] = _archive_last_t(a.archive_dir, now)
    k7_from_archive(F, a.archive_dir, now, _d(prev).get("k7seed"))
    F["rules"] = rules_daily(a.archive_dir, now, run=not (a.offline or a.dry_run))
    F["feed_seen_before"] = _feed_seen(prev) and not _feed_recovered(a.archive_dir, _f(_d(prev).get("t")), now)
    cur = items(F)
    doc = merge(prev, cur, now, F.get("unknown"))
    seed = k7_seed(F) or _d(prev).get("k7seed")
    if isinstance(seed, dict) and seed.get("a"):
        doc["k7seed"] = seed
    if a.dry_run:
        for it in doc["items"]:
            print(f"[{it['lvl']:4}] {it['txt']}")
        return 0
    write(doc, a.out)
    print(f"wrote {os.path.relpath(a.out, ROOT)}: {len(doc['items'])} items, "
          f"{sum(1 for x in doc['items'] if x['lvl'] in ('warn', 'bad') and x['k'] != 'watch' and not x['k'].startswith('fixed:'))} to look at")
    for txt in new_bad(doc, prev):                          # 12-19: the fresh-session watch tells the owner only these
        print(f"NEW BAD: {txt}")
    if a.push:
        try:
            print(push(doc, a.pages))
        except Exception as e:  # noqa: BLE001
            print(f"push failed: {e}")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
