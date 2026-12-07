"""ROLL REPORT (ASC-068): did the quarterly contract roll (Thu 2026-12-10, MNQ 12-26 -> MNQ 03-27) work, end to end?

Read-only. Works on the PC's day bundles (engine/datapipe.py: days/<YYYY-MM-DD>/ with manifest.json, bars/, fills / trades / decisions /
twin; in the cloud data/pc_days/ after `python tools/data_pull.py`, on the PC logs/datapipe/days/). Run it after the first sessions on
the new contract (the bundle of a day is complete after 17:05 ET that day):

    python -X utf8 tools/roll_report.py                         # roll day = the latest roll; 2 sessions; days from data/pc_days
    python -X utf8 tools/roll_report.py --days data/pc_days --roll 2026-12-10 --sessions 2
    python -X utf8 tools/roll_report.py --json                  # the same as JSON;  --board posts the one-line verdict as a Board note
    python -X utf8 -m tests.test_roll_report                    # the self test (past data: a clean roll and a bad one built as fixtures)

For each of the first N sessions on the new contract it checks:
  bundle       the day folder is there and complete (not a partial pack made before the 17:00 ET close)
  bars         1-minute bars present (enough of them, covering the session)
  contract     the chart contract the bundle recorded (manifest "chart") is the new one; every order / fill / trade that names a
               contract is on the new one (ONE old-contract order = FAIL)
  continuity   prices continuous: no roll-sized jump between the last bar of the previous session and the first of this one, none inside
               the session (a ~1% step means NinjaTrader's merge is not back-adjusted: engine/pcbars.merge_basis then cannot repair it)
  bot ran      the bot logged its day: decisions, entries or fills (a day with no trades is fine, a day with no log is not)
  twin         live vs the backtest twin verdict for the day (same / no trades = ok; differs = look at the day's twin.json)
and the roll state of the PC (logs/self_heal/roll_auto.json 'done' = the "Roll done" line was sent) when that file is given.
Verdict: VERIFIED (all sessions in, no FAIL) / NOT VERIFIED (the failing checks) / WAITING (sessions not in yet). Exit 0 / 1 / 2.
Never trades, never touches the bot or a setting.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
ET = ZoneInfo("America/New_York")
DEFAULT_ROLL = "2026-12-10"
MIN_BARS = 600                  # a full CME day has ~1,380 1m bars; fewer than this is a thin / broken feed
FULL_BARS = 1000
JUMP_PCT = 0.45                 # a price step bigger than this between two bars / sessions is roll-sized (the NQ roll gap is ~1%)
MIN_LAST_ET = 15 * 60           # the day's last bar should be at or after 15:00 ET
GAP_S = 5 * 60                  # bars further apart than this are a break (17:00-18:00 maintenance, a halt), not a step
MONTHS = {"F": 1, "G": 2, "H": 3, "J": 4, "K": 5, "M": 6, "N": 7, "Q": 8, "U": 9, "V": 10, "X": 11, "Z": 12}
# "MNQ 03-27", "NQ 12-26", "MNQH7", "MNQZ6", "MNQH27"
CONTRACT_RX = re.compile(r"\b(M?NQ)[ _]?(\d{2})-(\d{2})\b|\b(M?NQ)([FGHJKMNQUVXZ])(\d{1,2})\b")


def norm_contracts(text: str) -> set:
    """every futures contract a text names, as (root, month, yy): 'MNQ 03-27' and 'MNQH7' are the same one."""
    out = set()
    for m in CONTRACT_RX.finditer(text or ""):
        if m.group(1):
            out.add((m.group(1), int(m.group(2)), int(m.group(3))))
        else:
            yy = int(m.group(6))
            out.add((m.group(4), MONTHS[m.group(5)], yy if yy >= 10 else 20 + yy))      # a 1-digit year is this decade (2026 -> 6)
    return out


def fmt(c) -> str:
    return f"{c[0]} {c[1]:02d}-{c[2]:02d}"


def my(c) -> tuple:
    """(month, yy) of a contract: MNQ 03-27 and NQ 03-27 are the same quarter"""
    return (c[1], c[2])


def my_s(c) -> str:
    return f"{c[1]:02d}-{c[2]:02d}"


def expected(day: str, root: str = "MNQ") -> tuple:
    """(root, month, yy) the bot's orders use on a day (engine/ninjatrader.nt_instrument, the one rule)."""
    from engine.ninjatrader import nt_instrument
    return next(iter(norm_contracts(nt_instrument(root, dt.date.fromisoformat(day)))))


def close_t(day: str) -> int:
    return int(dt.datetime.combine(dt.date.fromisoformat(day), dt.time(17, 5), ET).timestamp())


class Check(dict):
    def __init__(self, name, status, text):
        super().__init__(name=name, status=status, text=text)


def load_bundle(days_dir: str, day: str):
    from engine import datapipe
    p = os.path.join(days_dir, day)
    if not os.path.isfile(os.path.join(p, "manifest.json")):
        return None
    b = datapipe.load_day(p)
    b["path"] = p
    return b


def bars_1m(b, root: str):
    """the day's 1m bars of a root as a frame (time, open, high, low, close), or an empty one."""
    from engine import pcbars
    for r in (root, "NQ", "MNQ"):
        try:
            with open(os.path.join(b["path"], "bars", f"{r}_1m.csv.gz"), "rb") as fh:
                f = pcbars.decode(fh.read())
        except OSError:
            continue
        if len(f):
            return r, f
    return root, pcbars.decode(None)


def step_jumps(f) -> list:
    """[(time, from_close, to_open, pct)] between consecutive bars closer than GAP_S whose price moves more than JUMP_PCT."""
    out = []
    if len(f) < 2:
        return out
    t, o, c = f["time"].to_numpy(), f["open"].to_numpy(dtype=float), f["close"].to_numpy(dtype=float)
    for i in range(1, len(f)):
        if t[i] - t[i - 1] > GAP_S or c[i - 1] <= 0:
            continue
        pct = abs(o[i] - c[i - 1]) / c[i - 1] * 100
        if pct > JUMP_PCT:
            out.append((int(t[i]), float(c[i - 1]), float(o[i]), round(pct, 2)))
    return out


def check_session(day: str, b, prev, exp: tuple, old: tuple, now: float) -> list:
    """the checks of one session on the new contract; b = its bundle (None = missing), prev = the previous session's bundle or None."""
    ck = []
    if b is None:
        late = now > close_t(day) + 3 * 3600
        ck.append(Check("bundle", "FAIL" if late else "WAIT",
                        f"no day bundle for {day} (the PC packs it after 17:05 ET)" + (": the pipe missed this day" if late else ": not in yet")))
        return ck
    man = b["manifest"]
    partial = bool(man.get("partial"))
    ck.append(Check("bundle", "WARN" if partial else "PASS", f"{day} bundle there" + (", PARTIAL (packed before the 17:00 ET close): rerun the pack later" if partial else "")))
    root, f = bars_1m(b, "MNQ")
    n = len(f)
    if n == 0:
        ck.append(Check("bars", "FAIL", f"no 1m bars in the bundle"))
    else:
        last_et = dt.datetime.fromtimestamp(int(f["time"].max()), ET)
        thin = n < MIN_BARS
        short = last_et.hour * 60 + last_et.minute < MIN_LAST_ET and not partial
        ck.append(Check("bars", "FAIL" if thin and not partial else "WARN" if (thin or short or n < FULL_BARS) else "PASS",
                        f"{n} one-minute bars ({root}), last {last_et:%H:%M} ET" + (" (thin)" if thin else " (ends early)" if short else "")))
    chart = man.get("chart") or {}
    seen = {r: norm_contracts(v) for r, v in chart.items()}
    cs = {c for v in seen.values() for c in v}
    names = ", ".join(sorted(fmt(c) for c in cs))
    if not cs:
        ck.append(Check("chart contract", "WARN", "the bundle did not record the chart's contract (le_feed instrument file not readable that day)"))
    elif any(my(c) == my(old) for c in cs):
        ck.append(Check("chart contract", "FAIL", f"the chart / feed is still on the OLD contract: {names} (expected {my_s(exp)})"))
    elif all(my(c) == my(exp) for c in cs):
        ck.append(Check("chart contract", "PASS", f"chart on {names}"))
    else:
        ck.append(Check("chart contract", "FAIL", f"the chart names {names} but the new contract is {my_s(exp)}"))
    # orders: every contract named by a fill / trade / decision row
    oldn = newn = other = 0
    where = {}
    for kind in ("fills", "trades", "decisions"):
        for r in b.get(kind) or []:
            for c in norm_contracts(json.dumps(r, default=str)):
                if my(c) == my(old):
                    oldn += 1
                    where[kind] = where.get(kind, 0) + 1
                elif my(c) == my(exp):
                    newn += 1
                else:
                    other += 1
    if oldn:
        ck.append(Check("orders", "FAIL", f"{oldn} row(s) name the OLD contract {my_s(old)} after the roll ({', '.join(f'{k} {v}' for k, v in where.items())}); expected {my_s(exp)}"))
    elif other:
        ck.append(Check("orders", "FAIL", f"{other} row(s) name a contract that is neither {my_s(old)} nor {my_s(exp)}"))
    elif newn:
        ck.append(Check("orders", "PASS", f"{newn} order row(s) on {my_s(exp)}, none on the old contract"))
    else:
        ck.append(Check("orders", "PASS", "no order named a contract that day (nothing to send, or the rows carry no instrument)"))
    # prices continuous
    probs = []
    if n:
        probs += [f"step {j[3]}% at {dt.datetime.fromtimestamp(j[0], ET):%H:%M} ET ({j[1]:.2f} -> {j[2]:.2f})" for j in step_jumps(f)[:3]]
        if prev is not None:
            _r, pf = bars_1m(prev, "MNQ")
            if len(pf):
                lc = float(pf.sort_values("time")["close"].iloc[-1])
                fo = float(f.sort_values("time")["open"].iloc[0])
                pct = abs(fo - lc) / lc * 100
                if pct > JUMP_PCT:
                    probs.append(f"{pct:.2f}% ({fo - lc:+.2f} pts) between the last bar of {prev['day']} and the first of {day}")
    if not n:
        ck.append(Check("continuity", "WARN", "no bars to compare"))
    elif probs:
        ck.append(Check("continuity", "FAIL", "price jump that looks like a contract gap: " + "; ".join(probs)
                        + " (NinjaTrader's merge policy is not 'Merge back adjusted'? tools/roll_check.py names it)"))
    else:
        ck.append(Check("continuity", "PASS", "no roll-sized jump inside the session" + ("" if prev is None else " or against the previous session")))
    # the bot ran
    cnt = man.get("counts") or {}
    acts = sum(len(b.get(k) or []) for k in ("decisions", "trades", "fills"))
    if acts:
        ck.append(Check("bot ran", "PASS", f"{len(b.get('decisions') or [])} decision lines, {len(b.get('trades') or [])} ledger rows, {len(b.get('fills') or [])} fills"))
    elif any(cnt.get(k) for k in ("decisions", "trades", "fills", "entries")):
        ck.append(Check("bot ran", "WARN", "the manifest counts rows but none could be read"))
    else:
        ck.append(Check("bot ran", "FAIL", "no decision, trade or fill logged: the bot did not run (or its logs were not packed)"))
    nightly = ((b.get("twin") or {}).get("nightly")) or {}
    v = str(nightly.get("verdict") or "")
    if v in ("same", "no trades"):
        ck.append(Check("twin", "PASS", f"live vs backtest twin: {v}"))
    elif v == "differs":
        ck.append(Check("twin", "WARN", "live vs backtest twin DIFFERS: read this day's twin.json (a roll-day mismatch would be a basis problem)"))
    else:
        ck.append(Check("twin", "WARN", f"twin verdict '{v or 'missing'}'"))
    return ck


def sessions_after(days_dir: str, roll: str, n: int, today: str | None = None) -> list:
    """the first n weekday trading days from the roll day on (the days the bundles are named after)."""
    out, d = [], dt.date.fromisoformat(roll)
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def prev_session(days_dir: str, roll: str):
    ds = sorted(x for x in (os.listdir(days_dir) if os.path.isdir(days_dir) else []) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", x) and x < roll)
    for d in reversed(ds):
        b = load_bundle(days_dir, d)
        if b is not None:
            return b
    return None


def roll_state(path: str, roll: str):
    try:
        with open(path, encoding="utf-8") as fh:
            st = json.load(fh)
    except (OSError, ValueError):
        return None
    done = st.get("done")
    return Check("roll_auto", "PASS" if done == roll else "WARN",
                 f"the PC's roll_auto says 'Roll done' for {done}" if done == roll else f"roll_auto 'done' = {done or 'not set'} (expected {roll})")


def report(days_dir: str, roll: str = DEFAULT_ROLL, n: int = 2, now: float | None = None, state_path: str | None = None) -> dict:
    now = time.time() if now is None else now
    roll_d = dt.date.fromisoformat(roll)
    exp = expected(roll)
    old = expected((roll_d - dt.timedelta(days=1)).isoformat())
    days = sessions_after(days_dir, roll, n)
    prev = prev_session(days_dir, roll)
    sessions, prior = [], prev
    for d in days:
        b = load_bundle(days_dir, d)
        sessions.append({"day": d, "checks": check_session(d, b, prior, exp, old, now)})
        prior = b if b is not None else prior
    extra = roll_state(state_path, roll) if state_path else None
    allc = [c for s in sessions for c in s["checks"]] + ([extra] if extra else [])
    fails = [c for s in sessions for c in s["checks"] if c["status"] == "FAIL"]
    waits = [s["day"] for s in sessions if any(c["status"] == "WAIT" for c in s["checks"])]
    if exp == old:
        verdict, line = "NOT VERIFIED", f"Roll NOT verified: {roll} is not a roll day (the order contract stays {fmt(exp)})"
    elif fails:
        verdict = "NOT VERIFIED"
        line = "Roll NOT verified: " + "; ".join(f"{s['day']} {c['name']}: {c['text']}" for s in sessions for c in s["checks"] if c["status"] == "FAIL")[:400]
    elif waits:
        verdict, line = "WAITING", f"Roll check waiting: {', '.join(waits)} not in yet (need {n} sessions on {fmt(exp)})"
    else:
        warns = sum(1 for c in allc if c["status"] == "WARN")
        verdict, line = "VERIFIED", f"Roll verified: {n} sessions on {fmt(exp)} (was {fmt(old)}), bars, contract, prices and bot all check out" + (f"; {warns} note(s)" if warns else "")
    return {"roll": roll, "new": fmt(exp), "old": fmt(old), "verdict": verdict, "line": line, "sessions": sessions,
            "roll_auto": extra, "previous_session": prev["day"] if prev else None}


def render(rep: dict) -> str:
    out = [f"ROLL REPORT {rep['roll']}: {rep['old']} -> {rep['new']}  (previous session in the bundles: {rep['previous_session'] or 'none'})"]
    for s in rep["sessions"]:
        out.append(f"\n  session {s['day']}")
        out += [f"    {c['status']:<5} {c['name']:<15} {c['text']}" for c in s["checks"]]
    if rep["roll_auto"]:
        c = rep["roll_auto"]
        out.append(f"\n  {c['status']:<5} {c['name']:<15} {c['text']}")
    out.append(f"\n{rep['verdict']}: {rep['line']}")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--days", default=None, help="folder of day bundles (default data/pc_days, else logs/datapipe/days)")
    ap.add_argument("--roll", default=DEFAULT_ROLL, help="the roll day (default 2026-12-10)")
    ap.add_argument("--sessions", type=int, default=2)
    ap.add_argument("--roll-state", default=os.path.join(ROOT, "logs", "self_heal", "roll_auto.json"))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--board", action="store_true", help="also post the verdict line as a Board note (tools/board.py note)")
    a = ap.parse_args(argv)
    days = a.days or next((p for p in (os.path.join(ROOT, "data", "pc_days"), os.path.join(ROOT, "logs", "datapipe", "days")) if os.path.isdir(p)),
                          os.path.join(ROOT, "data", "pc_days"))
    rep = report(days, a.roll, a.sessions, state_path=a.roll_state if os.path.isfile(a.roll_state) else None)
    print(json.dumps(rep, indent=1, default=str) if a.json else render(rep))
    if a.board and rep["verdict"] != "WAITING":
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "board.py"), "note", rep["line"][:400]], cwd=ROOT, check=False)
    return {"VERIFIED": 0, "NOT VERIFIED": 1, "WAITING": 2}[rep["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
