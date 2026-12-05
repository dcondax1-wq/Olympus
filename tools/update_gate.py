"""Update gate (idea #11, day-speed 2026-11-20): replay the PC's last CME sessions through the CURRENT code and a CANDIDATE
commit, and flag any change in LIT / ATLAS entries, sizes, stops, targets or exits that no model / sizing file change
explains. REPORT ONLY: it never holds, merges, restarts or trades anything (engine/autoupdate.py may call it later).

    python -X utf8 tools/update_gate.py --candidate origin/pc                 # base = HEAD (the code the PC runs now)
    python -X utf8 tools/update_gate.py --base <sha> --candidate <sha> [--sessions 10] [--json out.json]

How: two scratch git worktrees (base, candidate), each runs research/speed/replay_harness.py (copied from THIS checkout, so
the harness is the same for both) with --atlas-funded on the SAME data dir (this checkout's data/: the TradingView exports +
the PC's imported NinjaTrader bars). The harness runs the real engine.live.LiveBot (paper, frozen clock, data_source
ninjatrader) on LE_BarFeed-format files that grow bar by bar, so the candidate's bar reading, merge, model, sizing and
routing are all exercised. Polls: every minute 01:30-12:00 ET, every 5 minutes otherwise.

Verdict (exit code):  0 SAME              no trade differs (route seconds may)
                      0 EXPLAINED         trades differ AND a model / sizing file changed (MODEL_FILES): expected, review
                      2 HOLD              trades differ and no model / sizing file changed: do not take this commit
                      1 ERROR             a replay failed (also: a poll raised in one version only)
News part (WORKLIST #15, 2026-12-03): the bars replay stubs news.guard (tests/test_live_dryrun.install_globals) and rarely has a
trade near 08:30, so research/speed/news_probe.py (copied from THIS checkout like the harness) runs in both worktrees: a FUNDED
Rapid EOD 25K (paper, frozen clock) on real Tier-1 days of the repo calendar (data/news/events.csv: the last 4 CPI / jobs /
FOMC days + the next 4), every 30 s around 08:30 / 14:00 / 14:30 ET (LIT lane entry_block, ATLAS guard) plus LIT entries
routed and ATLAS positions held at the window edges. Any difference base vs candidate = HOLD (news rules are not a model
file: nothing "explains" them), and a candidate that routes / holds inside MFFU's own -2/+2 min = HOLD even if the base does.
--no-news skips it. Only LIT's poll state is compared (ATLAS through its trade ledger only).
Tests: python -X utf8 -m tests.test_update_gate
"""
from __future__ import annotations
try:  # no black console flashes from its git children on Windows (engine/nowindow.py, night-noflash 2026-12-05)
    import os as _nw_os, sys as _nw_sys
    _nw_d = _nw_os.path.dirname(_nw_os.path.abspath(__file__))
    while not _nw_os.path.isfile(_nw_os.path.join(_nw_d, "engine", "nowindow.py")) and _nw_os.path.dirname(_nw_d) != _nw_d:
        _nw_d = _nw_os.path.dirname(_nw_d)
    if _nw_d not in _nw_sys.path:
        _nw_sys.path.append(_nw_d)
    import engine.nowindow  # noqa: F401
except Exception:  # noqa: BLE001
    pass

import argparse
import concurrent.futures as cf
import datetime as dt
import fnmatch
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARNESS = os.path.join(ROOT, "research", "speed")
ET = ZoneInfo("America/New_York")
# a change in one of these is a deliberate strategy / sizing change: trade differences are "explained" (still listed)
MODEL_FILES = ("live_model.json", "live_model_lit.json", "live_model_*.json", "second_model.json", "accounts/*.json",
               "engine/sizing.py")
TRADE_KEYS = ("side", "qty", "stop", "target", "pnl", "reason")
MFFU_PRE_S, MFFU_POST_S = 120, 120          # MFFU's own window (help center): flat + no order 2 min before to 2 min after
NEWS_PAST, NEWS_NEXT = 4, 4                 # real Tier-1 days probed: the last 4 + the next 4 in the repo calendar


# ------------------------------------------------------------------------------------------------ pieces (unit-tested)
def model_files_changed(changed: list) -> list:
    return sorted(f for f in changed if any(fnmatch.fnmatch(f, pat) for pat in MODEL_FILES))


def last_sessions(times, n: int, end_day: str | None = None) -> list:
    """The last n CME weekday sessions (ET trading date of bars 01:30-12:00 ET) present in the 1m bar times."""
    days = set()
    for t in times:
        e = dt.datetime.fromtimestamp(int(t), ET)
        if e.weekday() < 5 and 90 <= e.hour * 60 + e.minute < 720:
            days.add(e.strftime("%Y-%m-%d"))
    out = sorted(d for d in days if end_day is None or d <= end_day)
    return out[-n:] if n > 0 else out


def _rows(ledger) -> dict:
    """(book, entry_t, side-kind, n) -> the trade fields (route time 't' left out: speed changes may move it). n counts the rows
    with the same (book, entry_t, kind): a 2nd entry / exit / add for one trade is its own line, so a candidate that sends an
    order twice differs (redteam 2026-11-21: one dict key per trade made a doubled entry read SAME)."""
    out, seen = {}, {}
    for book, rows in ledger.items():
        for r in rows or []:
            kind = "exit" if r.get("side") == "exit" else ("entry" if r.get("side") in ("buy", "sell") else str(r.get("side")))
            k0 = (book, int(r.get("entry_t") or 0), kind)
            seen[k0] = seen.get(k0, 0) + 1
            out[(*k0, seen[k0])] = {f: r.get(f) for f in TRADE_KEYS}
    return out


def compare(base: dict, cand: dict) -> dict:
    """base / cand: replay_harness results. -> {"trades": [differences], "polls": n, "state_diff_polls": n, "errors": {...}}"""
    a = _rows({"LIT": base.get("ledger"), "ATLAS": base.get("ledger_atlas")})
    b = _rows({"LIT": cand.get("ledger"), "ATLAS": cand.get("ledger_atlas")})
    diffs = []
    for k in sorted(set(a) | set(b), key=lambda x: (x[1], x[0], x[2], x[3])):
        ra, rb = a.get(k), b.get(k)
        if ra == rb:
            continue
        et = dt.datetime.fromtimestamp(k[1], ET).strftime("%Y-%m-%d %H:%M ET") if k[1] else "?"
        what = "only in candidate" if ra is None else "only in base" if rb is None else \
            ", ".join(f"{f} {ra.get(f)} -> {rb.get(f)}" for f in TRADE_KEYS if ra.get(f) != rb.get(f))
        diffs.append({"book": k[0], "entry": et, "kind": k[2] if k[3] == 1 else f"{k[2]} #{k[3]}", "what": what, "base": ra,
                      "candidate": rb})
    sa = [r.get("state") for r in base.get("rows") or []]
    sb = [r.get("state") for r in cand.get("rows") or []]
    state_diff = sum(1 for x, y in zip(sa, sb) if x != y) + abs(len(sa) - len(sb))
    return {"trades": diffs, "polls": len(sb), "state_diff_polls": state_diff,
            "errors": {"base": base.get("n_errors", 0), "candidate": cand.get("n_errors", 0)}}


def verdict(cmp: dict, model_changed: list) -> tuple:
    if cmp["errors"]["candidate"] > cmp["errors"]["base"]:
        return "ERROR", 1, f"the candidate's poll raised {cmp['errors']['candidate']} times (base {cmp['errors']['base']})"
    if not cmp["trades"]:
        extra = f"; LIT state differs on {cmp['state_diff_polls']} polls (no trade changed)" if cmp["state_diff_polls"] else ""
        return "SAME", 0, f"no trade differs on {cmp['polls']} polls{extra}"
    n = len(cmp["trades"])
    if model_changed:
        return "EXPLAINED", 0, f"{n} trade line(s) differ and model / sizing files changed ({', '.join(model_changed)}): review them"
    return "HOLD", 2, f"{n} trade line(s) differ with NO model / sizing file change: do not take this commit"


def _tier1(event: str) -> bool:
    """MFFU Tier-1 (engine/multi_account.tier1_releases): CPI (not PPI), the jobs report (not ADP), FOMC, FOMC minutes."""
    e = str(event)
    jobs = ("Non-Farm Payrolls" in e or ("Non-Farm Employment Change" in e and "ADP" not in e) or "Employment Report" in e
            or "Employment Situation" in e)
    return ("CPI" in e and "PPI" not in e) or jobs or e.startswith("FOMC")


def news_calendar(path: str | None = None) -> dict:
    """{day: [unix release times]} of the Tier-1 releases in the repo calendar (read here, never through the code under test)."""
    import csv
    path = path or os.path.join(ROOT, "data", "news", "events.csv")
    out = {}
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if (r.get("impact") or "").strip() != "high" or not _tier1(r.get("event")):
                continue
            try:
                d = dt.date.fromisoformat(r["date"].strip())
                hh, mm = (int(x) for x in r["time_et"].strip().split(":")[:2])
            except (KeyError, ValueError):
                continue
            t = int(dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=ET).timestamp())
            out.setdefault(d.isoformat(), set()).add(t)
    return {k: sorted(v) for k, v in sorted(out.items())}


def news_days(cal: dict, today: str | None = None, past: int = NEWS_PAST, nxt: int = NEWS_NEXT) -> list:
    today = today or dt.datetime.now(ET).strftime("%Y-%m-%d")
    days = [d for d in sorted(cal) if dt.date.fromisoformat(d).weekday() < 5]
    return [d for d in days if d <= today][-past:] + [d for d in days if d > today][:nxt] if past or nxt else []


def compare_news(base: dict, cand: dict, cal: dict) -> dict:
    """news_probe results -> {"diffs": [...], "violations": [...], "points": n}. A diff = any probe answer that changed; a
    violation = the candidate routes a LIT entry, lets an ATLAS entry through or keeps an ATLAS position inside MFFU's -2/+2 min."""
    fmt = lambda t: dt.datetime.fromtimestamp(int(t), ET).strftime("%Y-%m-%d %H:%M:%S ET")
    diffs, viol = [], []
    for part in ("points", "route"):
        a, b = base.get(part) or {}, cand.get(part) or {}
        for k in sorted(set(a) | set(b), key=int):
            if a.get(k) != b.get(k):
                ra, rb = a.get(k) or {}, b.get(k) or {}
                what = ", ".join(f"{f} {ra.get(f)} -> {rb.get(f)}" for f in sorted(set(ra) | set(rb)) if ra.get(f) != rb.get(f))
                diffs.append({"at": fmt(k), "part": part, "what": what or "missing"})
    rels = sorted(t for d in (cand.get("releases") or base.get("releases") or {}) for t in cal.get(d, []))
    for k, v in sorted((cand.get("route") or {}).items(), key=lambda x: int(x[0])):
        t = int(k)
        r = next((x for x in rels if x - MFFU_PRE_S <= t < x + MFFU_POST_S), None)
        if r is None:
            continue
        if v.get("error") or v.get("lit_routed") or not v.get("atlas_news_flat") or not v.get("lit_news_flat"):
            viol.append({"at": fmt(t), "release": fmt(r), "what": v.get("error") or
                         ("LIT entry routed" if v.get("lit_routed") else "ATLAS position not flattened"
                          if not v.get("atlas_news_flat") else "LIT position held (no NEWS FLAT: " + ", ".join(
                              k[len("lit_flat_"):] for k in sorted(v) if k.startswith("lit_flat_") and not v[k]) + ")")})
    for k, v in sorted((cand.get("points") or {}).items(), key=lambda x: int(x[0])):
        t = int(k)
        r = next((x for x in rels if x - MFFU_PRE_S <= t < x + MFFU_POST_S), None)
        if r is not None and not (v.get("lit_news_block") and v.get("atlas_news_guard")):
            viol.append({"at": fmt(t), "release": fmt(r), "what": "entry not news-blocked "
                         f"(LIT {v.get('lit_news_block')}, ATLAS {v.get('atlas_news_guard')})"})
    ra, rb = base.get("releases") or {}, cand.get("releases") or {}
    cal_changed = sorted(d for d in set(ra) | set(rb) if sorted(ra.get(d) or []) != sorted(rb.get(d) or []))
    return {"diffs": diffs, "violations": viol, "points": len(cand.get("points") or {}) + len(cand.get("route") or {}),
            "calendar_changed": cal_changed,
            "errors": {"base": int(base.get("errors") or 0), "candidate": int(cand.get("errors") or 0)},
            "releases": len(rels)}


def news_verdict(nc: dict) -> tuple:
    if nc["errors"]["candidate"] > nc["errors"]["base"]:
        return "ERROR", 1, f"news probe: the candidate raised {nc['errors']['candidate']} times (base {nc['errors']['base']})"
    if nc["violations"]:
        return "HOLD", 2, (f"news: the candidate trades inside MFFU's -2/+2 min Tier-1 window at {len(nc['violations'])} "
                           f"point(s) (funded Rapid = account lost): do not take this commit")
    if nc["diffs"] and nc.get("calendar_changed"):
        return "HOLD", 2, (f"calendar changed: re-run after checking news days ({', '.join(nc['calendar_changed'])}: the "
                           f"candidate's data/news/events.csv moved a Tier-1 release; {len(nc['diffs'])} news-window answer(s) "
                           "move with it, none inside MFFU's window, no trade rule changed)")
    if nc["diffs"]:
        return "HOLD", 2, f"news: {len(nc['diffs'])} funded-Rapid news-window answer(s) differ from the base: do not take this commit"
    return "SAME", 0, f"news window identical on {nc['points']} probes around {nc['releases']} Tier-1 release(s)"


def merge_verdicts(bars: tuple, news: tuple | None) -> tuple:
    """The worse of the two (ERROR > HOLD > EXPLAINED > SAME); news None = not run."""
    if news is None:
        return bars
    rank = {"SAME": 0, "EXPLAINED": 1, "HOLD": 2, "ERROR": 3}
    worst = max((bars, news), key=lambda v: rank[v[0]])
    other = news if worst is bars else bars
    return worst[0], worst[1], f"{worst[2]} | {other[2]}"


# ------------------------------------------------------------------------------------------------ git + replays
def git(*args, cwd=ROOT, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()[:300]}")
    return r.stdout.strip()


def worktree(sha: str, where: str) -> str:
    git("worktree", "add", "--detach", "--force", where, sha)
    dst = os.path.join(where, "research", "speed")
    os.makedirs(dst, exist_ok=True)
    for f in ("replay_harness.py", "speedups.py", "news_probe.py"):
        shutil.copy(os.path.join(HARNESS, f), os.path.join(dst, f))
    return where


def replay(wt: str, days: list, out: str, data_dir: str, max_polls=None, timeout=7200) -> dict:
    cmd = [sys.executable, "-X", "utf8", os.path.join(wt, "research", "speed", "replay_harness.py"), "--atlas-funded",
           "--days", ",".join(days), "--out", out]
    if max_polls:
        cmd += ["--max-polls", str(int(max_polls))]
    env = {**os.environ, "SPEED_DATA_DIR": data_dir, "PYTHONDONTWRITEBYTECODE": "1"}
    env.pop("LE_LIVE_MODEL", None)
    t0 = time.time()
    r = subprocess.run(cmd, cwd=wt, env=env, capture_output=True, text=True, timeout=timeout)
    if r.returncode or not os.path.exists(out):
        raise RuntimeError(f"replay failed in {wt}: {(r.stderr or r.stdout)[-600:]}")
    with open(out, encoding="utf-8") as fh:
        res = json.load(fh)
    res["seconds"] = round(time.time() - t0)
    return res


def news_probe(wt: str, days: list, out: str, timeout=1800) -> dict:
    cmd = [sys.executable, "-X", "utf8", os.path.join(wt, "research", "speed", "news_probe.py"), "--days", ",".join(days),
           "--out", out]
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    env.pop("LE_LIVE_MODEL", None)
    r = subprocess.run(cmd, cwd=wt, env=env, capture_output=True, text=True, timeout=timeout)
    if not os.path.exists(out):
        raise RuntimeError(f"news probe failed in {wt}: {(r.stderr or r.stdout)[-600:]}")
    with open(out, encoding="utf-8") as fh:
        res = json.load(fh)
    if res.get("fatal"):
        res.setdefault("errors", 1)
    return res


def run_gate(base: str, cand: str, sessions: int = 10, days=None, max_polls=None, keep=False, data_dir=None,
             news: bool = True, bars: bool = True, news_today: str | None = None) -> dict:
    import pandas as pd
    data_dir = data_dir or os.path.join(ROOT, "data")
    bsha, csha = git("rev-parse", base), git("rev-parse", cand)
    changed = [f for f in git("diff", "--name-only", bsha, csha).splitlines() if f]
    mchg = model_files_changed(changed)
    if days is None:
        t = pd.read_csv(os.path.join(data_dir, "NQ_1m.csv"), usecols=["time"])["time"].values
        days = last_sessions(t, sessions)
    tmp = tempfile.mkdtemp(prefix="update_gate_")
    out = {"base": bsha, "candidate": csha, "days": days, "files_changed": len(changed), "model_files_changed": mchg}
    try:
        wb, wc = worktree(bsha, os.path.join(tmp, "base")), worktree(csha, os.path.join(tmp, "cand"))
        # days from the BASE calendar; MFFU's absolute window from the CANDIDATE's own calendar (a calendar refresh moves both)
        ndays = news_days(news_calendar(os.path.join(wb, "data", "news", "events.csv")), news_today) if news else []
        cal = news_calendar(os.path.join(wc, "data", "news", "events.csv")) if news else {}
        with cf.ThreadPoolExecutor(4) as ex:
            if bars:
                fb = ex.submit(replay, wb, days, os.path.join(tmp, "base.json"), data_dir, max_polls)
                fc = ex.submit(replay, wc, days, os.path.join(tmp, "cand.json"), data_dir, max_polls)
            if ndays:
                nb = ex.submit(news_probe, wb, ndays, os.path.join(tmp, "news_base.json"))
                nc = ex.submit(news_probe, wc, ndays, os.path.join(tmp, "news_cand.json"))
            rb, rc = (fb.result(), fc.result()) if bars else ({}, {})
            nres = compare_news(nb.result(), nc.result(), cal) if ndays else None
        cmp = compare(rb, rc)
        bv = verdict(cmp, mchg) if bars else ("SAME", 0, "bars replay skipped")
        nv = news_verdict(nres) if nres is not None else None
        v, code, why = merge_verdicts(bv, nv)
        if nres is not None:
            out["news"] = {"days": ndays, "verdict": nv[0], "why": nv[2], "diffs": nres["diffs"][:50],
                           "calendar_changed": nres.get("calendar_changed") or [],
                           "violations": nres["violations"][:50], "probes": nres["points"], "releases": nres["releases"]}
        out.update({"verdict": v, "exit": code, "why": why, "trades": cmp["trades"], "polls": cmp["polls"],
                    "state_diff_polls": cmp["state_diff_polls"], "errors": cmp["errors"],
                    "base_trades": len(rb.get("ledger") or []) + len(rb.get("ledger_atlas") or []),
                    "seconds": {"base": rb.get("seconds"), "candidate": rc.get("seconds")},
                    "poll_ms_median": {"base": (rb.get("summary") or {}).get("wall_median_ms"),
                                       "candidate": (rc.get("summary") or {}).get("wall_median_ms")}})
    except Exception as e:                                       # noqa: BLE001
        out.update({"verdict": "ERROR", "exit": 1, "why": f"{e.__class__.__name__}: {e}"})
    finally:
        if not keep:
            for w in ("base", "cand"):
                git("worktree", "remove", "--force", os.path.join(tmp, w), check=False)
            git("worktree", "prune", check=False)
            shutil.rmtree(tmp, ignore_errors=True)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -X utf8 tools/update_gate.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("--base", default="HEAD")
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--sessions", type=int, default=10)
    ap.add_argument("--days", help="comma list instead of the last --sessions sessions")
    ap.add_argument("--max-polls", type=int, help="tests only")
    ap.add_argument("--data-dir", help="bars to replay (default: this checkout's data/)")
    ap.add_argument("--json")
    ap.add_argument("--keep", action="store_true", help="keep the scratch worktrees (debugging)")
    ap.add_argument("--no-news", action="store_true", help="skip the funded-Rapid news-window probe")
    ap.add_argument("--news-only", action="store_true", help="only the news-window probe (no bars replay)")
    a = ap.parse_args(argv)
    res = run_gate(a.base, a.candidate, a.sessions, a.days.split(",") if a.days else None, a.max_polls, a.keep, a.data_dir,
                   news=not a.no_news, bars=not a.news_only)
    print(f"  update gate: {res['verdict']}  {res.get('why', '')}")
    print(f"  base {res['base'][:10]} -> candidate {res['candidate'][:10]}, sessions {', '.join(res.get('days') or [])}")
    for d in res.get("trades") or []:
        print(f"    {d['book']:<5} {d['entry']}  {d['kind']:<5} {d['what']}")
    nw = res.get("news")
    if nw:
        print(f"  news window (funded Rapid 25K, {', '.join(nw['days'])}): {nw['verdict']}  {nw['why']}")
        for d in (nw.get("violations") or [])[:10]:
            print(f"    INSIDE MFFU WINDOW {d['at']} (release {d['release'][11:16]}): {d['what']}")
        for d in (nw.get("diffs") or [])[:10]:
            print(f"    {d['at']}  {d['part']:<6} {d['what']}")
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, default=str)
    return int(res.get("exit", 1))


if __name__ == "__main__":
    raise SystemExit(main())
