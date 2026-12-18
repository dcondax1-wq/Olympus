#!/usr/bin/env python3
"""ACCOUNTS NOW (day-1218-moneylive; the lead: the money / goal / payday pages still used the 50K eval's Nov 17 numbers, "$3,807
to pass, $1,025 of room", while the board said $1,544 and $1,377). The ONE place the money tools read each account's numbers =
the Board's own function, tools/board.py gather: the PC's heartbeat / signed ntfy post; past ntfy's 12-hour cache the PC's LAST
REPORT (research/lab/last_report.json); else the plan / owner-typed numbers of business/accounts.json. So the Goals, Payday and
Money plan pages show what `python tools/board.py read` shows. A number nobody reported stays None (never invented) and every
number carries where it came from and when ("PC live", "PC last report, Dec 17 7:56 PM ET", "plan / owner-typed, Nov 17").

    python -X utf8 tools/money/acct_now.py              the accounts as the money tools see them now
    python -X utf8 tools/money/acct_now.py --save       + keep the PC's numbers in research/lab/last_report.json (newer ones only)
    python -X utf8 tools/money/acct_now.py --offline    from the repo only (no git fetch, no ntfy)
    python -X utf8 tools/money/acct_now.py --json       the same as JSON
    python -X utf8 tools/money/acct_now.py --seed-archive DIR   keep the newest PC post of a feed archive copy (tools/feed_archive.py
                                                        day files, e.g. the hourly watch's scratch folder) when it is newer than the
                                                        file: for a post that fell out of ntfy's 12 hours before any money tool saw
                                                        it. The archive's posts are scrubbed, so their signature cannot be checked:
                                                        compare the numbers with the last board read before you commit the file.

Eval session counts come from each eval's start date (EVAL_START = the PC's own "sd" in its status post) on the calendar the money
sims use (weekdays, CME full closures and Thanksgiving skipped), never typed in. Stdlib only. Reads; never trades, arms or routes;
writes nothing but research/lab/last_report.json, and only with --save (or a money tool's own run).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

LIVE_S = 30 * 60                     # engine/board_events.STALE_S: a PC number older than this is its last report, not live
# each eval's first session (the PC's status post "mf" block "sd"; tools/forecast.py ACCTS): the session counts are worked out
# from these. Zlarior 50K: Nov 19 = session 24, Nov 20 = 25 (the hand-typed boards of Nov 18-20); 25K #2: Nov 20 = session 3
EVAL_START = {"zlarior": "2026-10-19", "fresh25": "2026-11-18", "rapid1": "2026-11-20", "rapid2": "2026-12-04"}
CLOSED = frozenset({"2026-11-26"})   # Thanksgiving: no session for the bot (tools/money/payday_plan.CLOSED)
NAMES = {"zlarior": "Zlarior 50K", "fresh25": "Zlarior 25K #2", "atlas": "ATLAS 25K (funded)", "rapid1": "Rapid EOD 25K",
         "rapid2": "Rapid EOD 25K #2"}


def _f(x):
    try:
        v = float(str(x).replace("$", "").replace(",", "").strip())
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def usd(v, cents: bool = False) -> str:
    v = float(v)
    return ("-$" if v < 0 else "$") + (f"{abs(v):,.2f}" if cents else f"{abs(round(v)):,}")


def et_text(t) -> str:
    from engine import board_events as B
    return B.et_text(t)


# ------------------------------------------------------------------------------------------------ the numbers
def read(offline: bool = False, now=None, board=None) -> dict:
    """The board's account rows as the money tools use them: {"t", "rows": {key: row}, "pc", "notes", "board"}. row = key, name,
    plan, stage, balance, room, floor, to_pass, src, src_t, age_s + kind ("live" | "last" | "plan") and label (where + when).
    board = an already gathered board (tests, or a caller that has one); else tools/board.gather (offline: the repo only)."""
    now = float(now or time.time())
    if board is None:
        from tools import board as BD
        try:
            board = BD.gather(offline=offline, now=int(now))
        except Exception:  # noqa: BLE001 - no network / git: the repo's own files (the last report, the plan)
            board = BD.gather(offline=True, now=int(now))
    rows = {}
    for r in (board or {}).get("accounts") or []:
        if not isinstance(r, dict) or not r.get("key") or re.search(r"blitz|acct_c", str(r.get("key")), re.I):
            continue
        k = str(r["key"])
        kind, src, t, age = row_kind(r, now)
        row = {f: r.get(f) for f in ("name", "plan", "stage", "balance", "room", "floor", "to_pass", "first_at_min", "payouts_n")}
        row.update(key=k, src=src, src_t=t, age_s=age, kind=kind, label=_label(kind, src, t))
        rows[k] = row
    return {"t": now, "rows": rows, "pc": (board or {}).get("pc") or {}, "board": board or {},
            "notes": list(((board or {}).get("sources") or {}).get("notes") or [])}


def row_kind(r: dict, now=None) -> tuple:
    """A board row (tools/board.gather "accounts") -> (kind, src, src_t, age_s): kind "live" (the PC, <= 30 min old), "last" (the
    PC's older numbers: its last report) or "plan" (the plan / owner-typed numbers)."""
    now = float(now or time.time())
    src = str((r or {}).get("src") or "PLAN")
    t = _f((r or {}).get("src_t"))
    age = _f((r or {}).get("age_s"))
    age = age if age is not None else (now - t if t else None)
    if not src.startswith("PC"):
        return "plan", src, t, age
    return ("live" if age is not None and age <= LIVE_S else "last"), src, t, age


def row_label(r: dict, now=None) -> str:
    """Where + when a board row's numbers are from: "PC live" / "PC last report, Dec 17 19:55 ET" / "plan / owner-typed, Nov 17
    (no PC report)" (the pages say it next to the number)."""
    kind, src, t, _ = row_kind(r, now)
    return _label(kind, src, t)


def _label(kind: str, src: str, t) -> str:
    if kind == "live":
        return "PC live"
    if kind == "last":
        return "PC last report, " + (et_text(t) if t else "time unknown")
    m = re.search(r"\(([^)]*)\)", src)
    when = (m.group(1).replace("owner, ", "") if m else "").strip()
    if src.startswith("owner"):
        when = src.split(",")[-1].strip()
    return "plan / owner-typed" + (f", {when}" if when else "") + " (no PC report)"


def asof(cur: dict, keys=None) -> str:
    """One label for the numbers the caller used: "PC live" / "PC last report, <oldest time>" / the plan's."""
    rows = [cur["rows"][k] for k in (keys or cur["rows"]) if k in cur["rows"] and cur["rows"][k].get("balance") is not None]
    if not rows:
        return "no account numbers"
    if all(r["kind"] == "live" for r in rows):
        return "PC live"
    old = [r for r in rows if r["kind"] != "live"]
    pcs = [r for r in old if r["kind"] == "last" and r.get("src_t")]
    if len(pcs) == len(old):
        return "PC last report, " + et_text(min(r["src_t"] for r in pcs))
    return "; ".join(sorted({r["label"] for r in old}))


def kept(cur: dict) -> bool:
    """True when every account number is the PC's (live or its last report): nothing from the plan."""
    return bool(cur["rows"]) and all(r["kind"] != "plan" for r in cur["rows"].values() if r.get("balance") is not None)


def save(cur_or_board: dict, path: str | None = None) -> dict:
    """research/lab/last_report.json from a read() (or a gathered board): only newer PC numbers (tools/board.save_last_report)."""
    from tools import board as BD
    b = cur_or_board.get("board") if isinstance(cur_or_board.get("board"), dict) and "rows" in cur_or_board else cur_or_board
    return BD.save_last_report(b, path)


# ------------------------------------------------------------------------------------------------ the sims' inputs
def sessions_between(a: str, b: str) -> int:
    """CME sessions in [a, b): weekdays, full closures (engine/cme_calendar) and CLOSED skipped (= payday_plan.sessions_between)."""
    try:
        from engine.cme_calendar import full_closure
    except Exception:  # noqa: BLE001
        full_closure = lambda d: False  # noqa: E731
    d, end, n = dt.date.fromisoformat(a), dt.date.fromisoformat(b), 0
    while d < end:
        iso = d.isoformat()
        if d.weekday() < 5 and not full_closure(iso) and iso not in CLOSED:
            n += 1
        d += dt.timedelta(days=1)
    return n


def session_count(key: str, start: str):
    """Sessions an eval has done before the day `start` (the sims' "session" input: they add 1 on their first step), or None."""
    s0 = EVAL_START.get(key)
    return sessions_between(s0, start) if s0 else None


def hole(cur: dict, key: str, start: str):
    """An eval's start state for the sims (builder_levers.GEv start=): {"room", "to_go", "session"} from the board's room and $ to
    pass, or None when the board lacks either (never a made-up room)."""
    r = cur["rows"].get(key) or {}
    room, tp, s = _f(r.get("room")), _f(r.get("to_pass")), session_count(key, start)
    if str(r.get("stage") or "eval") != "eval" or room is None or tp is None or s is None:   # no stage = an eval row ($ to pass)
        return None
    return {"room": room, "to_go": tp, "session": s}


def start_day(now=None) -> str:
    """The first session after the time `now`: that day before 16:00 ET, else the next weekday (that night's session is in the
    balance already). = tools/money/payday_plan.start_day."""
    from zoneinfo import ZoneInfo
    t = dt.datetime.fromtimestamp(float(now or time.time()), ZoneInfo("America/New_York"))
    d = t.date() + dt.timedelta(days=1 if t.hour >= 16 else 0)
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    return d.isoformat()


def today_et(now=None) -> str:
    from zoneinfo import ZoneInfo
    return dt.datetime.fromtimestamp(float(now or time.time()), ZoneInfo("America/New_York")).date().isoformat()


def run_day(cur: dict, now=None) -> str:
    """The first session the sims play = the first one after the numbers they start from (Zlarior 50K + ATLAS): live = the next
    session from now; the PC's last report of Dec 17 19:56 ET = Fri Dec 18, even when the run is later (the sessions since are
    not in those numbers)."""
    now = float(now or cur.get("t") or time.time())
    ts = [float(r["src_t"]) for k, r in (cur.get("rows") or {}).items()
          if k in ("zlarior", "atlas") and r.get("kind") == "last" and r.get("src_t")]
    return start_day(min([now] + ts))


def sim_state(cur: dict, start: str) -> dict:
    """Every money sim's start from the board (tools/money/payday_plan.live_state, money_plan.use): zl / n25 = the evals' holes
    (hole()), n25_s0 = the 25K #2's session count, a25 = ATLAS funded from $0 (funded_state()), r2 = the Rapid EOD 25K #2 is on
    the PC, src = the rows used, asof = where + when, missing = the seats with no number (Zlarior 50K, ATLAS: never made up)."""
    rows = cur["rows"]
    out, miss, used = {"n25_s0": session_count("fresh25", start), "r2": False}, [], []
    zl = hole(cur, "zlarior", start)
    if zl and rows["zlarior"].get("balance") is not None:
        out["zl"] = zl
        used.append("zlarior")
    else:
        miss.append("Zlarior 50K")
    a25 = funded_state(cur, "atlas")
    if a25:
        out["a25"] = a25
        used.append("atlas")
    else:
        miss.append("ATLAS 25K")
    n25 = hole(cur, "fresh25", start)
    if n25:
        out["n25"] = n25
    r2 = rows.get("rapid2") or {}
    out["r2"] = r2.get("balance") is not None and str(r2.get("stage") or "eval") == "eval"
    used += [k for k in ("fresh25", "rapid1", "rapid2") if (rows.get(k) or {}).get("balance") is not None]
    out["src"] = {k: {"balance": rows[k].get("balance"), "src": rows[k].get("src"), "age_s": rows[k].get("age_s"),
                      "label": rows[k].get("label")} for k in used}
    out["asof"] = asof(cur, used)
    if miss:
        out["missing"] = miss
    return out


def size_of(row: dict):
    t = (str(row.get("plan") or "") + " " + str(row.get("name") or "")).lower().replace(" ", "")
    return 50000.0 if "50k" in t else 25000.0 if "25k" in t else None


def funded_profit(row: dict, size=None):
    """A funded account's profit: MFFU's sim-funded balance starts at $0 (CLAUDE.md), so a $25,532 row is $532 of profit.
    size = the account size when the row's plan / name do not say it."""
    bal, size = _f((row or {}).get("balance")), size_of(row or {}) or size
    if bal is None:
        return None
    return round(bal - size, 2) if size and bal > 0.8 * size else bal


def funded_state(cur: dict, key: str = "atlas"):
    """A funded seat's start: {"bal": profit, "cyc": [profit], "peak", "room"}; room = the PC's own (the seat puts its floor there)."""
    r = cur["rows"].get(key) or {}
    p = funded_profit(r, 25000.0)                      # ATLAS is a 25K (a row without a plan: the size the seat sims)
    if p is None or str(r.get("stage") or "funded") != "funded":
        return None
    out = {"bal": p, "cyc": [p], "peak": max(p, 0.0)}
    if _f(r.get("room")) is not None:
        out["room"] = _f(r["room"])
    return out


# ------------------------------------------------------------------------------------------------ words
def line(row: dict) -> str:
    """"$51,456 ($1,544 to pass, $1,377 of room)" / "$532 profit (funded, from $0), $649 of room" / "not reported"."""
    bal = _f(row.get("balance"))
    if bal is None:
        return "not reported"
    if str(row.get("stage")) == "funded":
        txt = f"{usd(funded_profit(row))} profit (funded, from $0)"
    else:
        txt = usd(bal)
    bits = []
    if str(row.get("stage")) == "eval" and _f(row.get("to_pass")) is not None:
        bits.append(f"{usd(row['to_pass'])} to pass")
    if _f(row.get("room")) is not None:
        bits.append(f"{usd(row['room'])} of room")
    return txt + (f" ({', '.join(bits)})" if bits and str(row.get("stage")) != "funded" else (", " + ", ".join(bits) if bits else ""))


def lines(cur: dict) -> list:
    out = []
    for k, r in cur["rows"].items():
        out.append(f"  {NAMES.get(k, r.get('name') or k):22s} {r.get('stage') or '-':7s} {line(r):48s} [{r['label']}]")
    return out


def archive_board(d: str, now=None) -> dict | None:
    """The board built from the newest PC status post in a feed archive folder (tools/claude_watch._archive_post: core + ext parts
    over the last 10 ET days), through the same tools/board.gather; None when the folder has no post."""
    from tools import board as BD
    from tools import claude_watch as CW
    now = float(now or time.time())
    post = CW._archive_post(d, now)
    if not isinstance(post, dict) or not post.get("t"):
        return None
    return BD.gather(hb={"present": False, "reason": "feed archive"}, lite=post, now=int(now), last=False)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="The accounts as the money tools see them (= python tools/board.py read).")
    ap.add_argument("--offline", action="store_true", help="the repo only: no git fetch, no ntfy")
    ap.add_argument("--save", action="store_true", help="keep the PC's numbers in research/lab/last_report.json (newer only)")
    ap.add_argument("--seed-archive", default=None, help="keep the newest PC post of this feed archive folder (newer only)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.seed_archive:
        b = archive_board(a.seed_archive)
        if b is None:
            print(f"no PC status post in {a.seed_archive}: nothing kept")
            return 2
        r = save(b)
        print(("kept " if r["saved"] else "not kept: ") + r["why"] + f" ({r['n']} accounts, unsigned archive copy) -> "
              f"{os.path.relpath(r['path'], ROOT)}")
        print("\n".join(lines(read(board=b))))
    cur = read(offline=a.offline)
    if a.json:
        print(json.dumps({k: v for k, v in cur.items() if k != "board"}, indent=1, default=str))
    else:
        print(f"ACCOUNTS NOW ({et_text(cur['t'])}): {asof(cur)}")
        print("\n".join(lines(cur)))
        for n in cur["notes"]:
            print("  (" + n + ")")
    if a.save:
        r = save(cur)
        print(("saved " if r["saved"] else "not saved: ") + r["why"] + f" -> {os.path.relpath(r['path'], ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
