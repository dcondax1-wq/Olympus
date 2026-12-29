"""The Market Brain's ONE nightly command (e5-nightly 2026-12-02): fresh PC bars in, every hub rebuilt, yesterday graded, index.

    python -X utf8 tools/hubs/nightly.py              pull + build + grade + leak ledger + index (cloud, after 19:25 ET)
    python -X utf8 tools/hubs/nightly.py --no-pull    skip the data pull (data/ already fresh)
    python -X utf8 tools/hubs/nightly.py --day 2026-12-02 --only dayplan,news
    python -X utf8 tools/hubs/nightly.py --dry-run    say the steps, run nothing

Steps (each one in its own child process with a time limit; one failing never stops the next; never raises):
  1. pull    tools/data_pull.py --nightly: the PC's NinjaTrader bars (ntfy answer + branch pc-data), its chart posts, CBOE / GEX /
             VIX, data/pull_status.json. Futures only (the PC's own bars), never Yahoo / CFD.
  1b. ofrestore  tools/of_backfill.py --restore-only (night-shipfix 2026-12-10, redoing the lost hubs-nightly fix): data/pc_days is
             gitignored, so a fresh cloud container had no order-flow days and the orderflow hub kept its 11-26 file. Unpacks the
             of-store / of-days branches into data/pc_days first (read-only on the repo: no ask to the PC, no push). Only when the
             orderflow hub is built.
  2. hubs    tools/hubs/build_<id>.py for the 7 hubs. A hub whose new file is missing / not JSON / the wrong id gets its OLD file
             back (the phone never shows a broken hub); its status says "kept old".
  3. grade   tools/hubs/grade_all.py --day <the last finished session> -> nq/hubs/today_grade.json, then that day's line is
             added to nq/hubs/scores.json (history: one row a day, newest last, 120 days, re-grading a day replaces its row),
             with tools/hubs/score_detail.py's per-hub detail (hits, tries, Brier / error and its baseline) as row["detail"].
  4. leaks   tools/leak_ledger.py when it is in this checkout (branch find-leak-ledger) -> trading/leaks.json.
  4a. f7     tools/f7_paper.py (day-1221-f7track): the F7 VIX1D/VIX overnight long PAPER ledger (research/quant/f7_paper/ledger.json):
             tonight's signal from data/ (VIX, VIX1D, NQ daily), earlier signals graded on the NQ 5m bars. No orders; not in "failed".
  4b. datahubs  tools/hubs/gamma_build.py + twin_days_build.py (day-1219-hubs): the Data hubs' own files (nq/hubs/gamma.json,
             nq/hubs/twin_days.json) from data/GEX_1d.csv and data/NQ_15m.csv; tools/hubs/crawler_build.py (owner 12-19, Scout the
             crawler): nq/hubs/crawler.json from free public pages (SEC company facts, the Fed's FOMC statement, Treasury yields) +
             data/NQ_1d.csv / VXN_1d.csv; it reads its old file for memory, 3 companies a night (night-1221: + CFTC positioning,
             Form 4 insider buys, the risk gauge, CBOE put/call via tools/hubs/spiders_more.py, histories cached in research/spiders/
             cache/); then tools/hubs/spider_calls.py: every spider's dated call -> research/spiders/calls.jsonl (append-only), graded
             against the NQ futures closes -> nq/hubs/spider_signals.json (open calls, grades, lessons); tools/hubs/terrain_vol_build.py
             (day-1220-hubs-terrain): nq/hubs/terrain.json + vol.json (expected range, weekday norms, VIX term structure, 5-day
             vol forecast) from data/NQ_5m.csv + CBOE's free daily files. A failed one keeps its old file;
             not in "failed". Last, tools/money/portfolio.py (owner 12-21): Spider Picks nq/hubs/portfolio.json from the
             spiders' graded signals (nq/hubs/spider_signals.json), the stock lab and the hubs rebuilt above; it never places orders;
             it runs again right after 4c so the stock lab's fresh ranks count.
  4c. stocks  tools/stocks/nightly.py (night-1221-stocklab): Tiingo prices + SEC filings in, every stock signal re-tested
             walk-forward, picks re-ranked -> tools/web_public/nq/hubs/stock_factors.json, research/stocks/RESULT.md + picks_log.jsonl.
             Research only (no orders, no broker); a failure keeps the old file; not in "failed".
  5. index   nq/hubs/index.json: the 7 hub ids (fixed order, what market.html reads), asof, and "nightly" = each step's status.
Read-only on trading: it reads data/ and writes only data/ (step 1), tools/web_public/nq/hubs/*.json and trading/leaks.json.
Nothing here imports the bot, arms, routes, or touches control/ or live_model*.json (tests/test_hubs_nightly.py checks it).
After it: publish (python tools/gh_publish.py) so the phone gets the files; the lead schedules both (docs/HUBS_NIGHTLY.md).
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

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
HUBS_DIR = os.path.join(ROOT, "tools", "web_public", "nq", "hubs")
ET = ZoneInfo("America/New_York")
DATA_HUBS = [("gamma", "gamma_build.py"), ("twin_days", "twin_days_build.py"), ("crawler", "crawler_build.py"),
             ("spider_signals", "spider_calls.py"),   # night-1221-spiders: right after the crawler (it reads the caches the crawler just refreshed)
             ("bell", "bell_build.py"),
             ("earnings", "earnings_build.py"), ("rates", "rates_build.py"),
             ("terrain", "terrain_vol_build.py"), ("vol", "terrain_vol_build.py"),
             ("events", "events_build.py"), ("research", "research_build.py"),
             ("liq_walls", "liq_walls_build.py"),
             ("portfolio", os.path.join("..", "money", "portfolio.py"))]   # the Data page's hubs (terrain + vol: one builder, --out picks; events / research: day-1220-hubs-events; liq_walls: day-1220-hubs-liquidity, the walls' touch history from data/NQ_5m.csv)
_SCRIPT = {"nqbeat": "heartbeat"}      # the hub whose data file has another name than its page (heartbeat.json is the PC's private file)
DATA_HUBS += [(h, _SCRIPT.get(h, h) + "_build.py") for h in (        # wave 12-26: each lane's own builder; a network one that fails keeps its last good file
    # from data/ only
    "skyline", "magnets", "nqbeat", "daydna", "seasons", "river", "opening", "overnight", "worldclock", "tradesky", "graveyard", "evals",
    # official free sources (web before mood, rates before auctions: they read each other)
    "bigmoney", "auctions", "economy", "release", "tide", "stress", "web", "mood", "engine", "titans", "canyon", "oddsboard", "fedvoice", "headlines",
    "shortside", "insiders", "cryptopulse", "dollar", "localmap", "closemath",
    # second round
    "expiry", "roundnum", "newbiz", "trades", "margin", "flood", "storm", "bubble", "chips", "power", "wallet", "barrel",
    # night-1228: bitcoin by the clock, funds in metals and oil, money soon (drops ended offers), small accounts
    "btcclock", "metals", "cash", "smallacct") if os.path.isfile(os.path.join(ROOT, "tools", "hubs", _SCRIPT.get(h, h) + "_build.py"))]
DATA_HUBS.append(("wall", "wall_build.py"))          # LAST: the Data page's one small file, read from every hub's own file (no network)
IDS = ["dayplan", "news", "liquidity", "twins", "intermarket", "orderflow", "edge"]      # the order nq/hubs/index.json has
SCORES_KEEP = 120
LIMITS = {"stocks": 4200, "pull": 1500, "ofrestore": 600, "hub": 900, "grade": 900, "detail": 900, "leaks": 600, "f7": 600}                          # seconds per child


KEPT = re.compile(r"last good|kept old", re.I)                                # what the builders print when a source did not answer


def _now_et(now=None) -> dt.datetime:
    return dt.datetime.fromtimestamp(now if now is not None else time.time(), ET)


def run_child(args: list, timeout: int, cwd: str = ROOT) -> dict:
    """Run one step as a child (python -X utf8 ...). -> {"ok", "rc", "s", "tail"}. Never raises."""
    t0 = time.monotonic()
    try:
        r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=cwd, capture_output=True, text=True, timeout=timeout,
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        out = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()
        return {"ok": r.returncode == 0, "rc": r.returncode, "s": round(time.monotonic() - t0, 1), "tail": out[-1][:160] if out else "",
                "kept_old": True if KEPT.search("\n".join(out)) else None}      # ok, but a source was down: its last good numbers stay
    except subprocess.TimeoutExpired:
        return {"ok": False, "rc": None, "s": timeout, "tail": f"stopped after {timeout} s"}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "rc": None, "s": round(time.monotonic() - t0, 1), "tail": f"{e.__class__.__name__}: {e}"[:160]}


def _read(path: str):
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError:
        return None


def valid_hub(path: str, hid: str) -> bool:
    """The file a hub builder left is usable on the phone: JSON object, its own id (or no id), not empty."""
    b = _read(path)
    if not b:
        return False
    try:
        d = json.loads(b.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return False
    return isinstance(d, dict) and bool(d) and d.get("id", hid) == hid


def out_args(script: str, path: str) -> list:
    """["--out", path] for a builder that takes it; a builder with one fixed file (it writes nq/hubs/<id>.json itself) would stop on the flag."""
    b = _read(os.path.join(HERE, script))
    return ["--out", path] if b is None or b"--out" in b else []


def build_hub(hid: str, hubs_dir: str = HUBS_DIR, runner=None) -> dict:
    """Rebuild one hub; a broken result is replaced by the old file (byte for byte)."""
    path = os.path.join(hubs_dir, f"{hid}.json")
    old = _read(path)
    r = (runner or _hub_runner)(hid)
    if valid_hub(path, hid):
        r["changed"] = _read(path) != old
        return r
    if old is not None:
        with open(path, "wb") as fh:
            fh.write(old)
    r.update(ok=False, kept_old=old is not None, tail=((r.get("tail") or "") + " | new file unusable: old one kept")[-200:])
    return r


def _hub_runner(hid: str) -> dict:
    return run_child([os.path.join("tools", "hubs", f"build_{hid}.py")], LIMITS["hub"])


def last_finished_day(now=None) -> str:
    """The newest weekday CME session closed by now (17:00 ET)."""
    e = _now_et(now)
    d = e.date() if e.hour >= 17 else e.date() - dt.timedelta(days=1)
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    return d.isoformat()


BARS_5M = os.path.join(ROOT, "data", "NQ_5m.csv")


def bars_end_et(path: str) -> dt.datetime | None:
    """The last NQ 5m bar's open time (ET) in a csv whose first column is epoch seconds, or None."""
    try:
        with open(path, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            fh.seek(max(0, fh.tell() - 4096))
            line = [x for x in fh.read().decode("utf-8", "replace").splitlines() if x.strip()][-1]
        return dt.datetime.fromtimestamp(int(float(line.split(",")[0])), ET)
    except (OSError, ValueError, IndexError):
        return None


def graded_day(day: str, bars_path: str | None) -> tuple[str, str]:
    """day -> (the day to grade, note). A day the bars do not cover through 15:55 ET (RTH close) is not graded from part of
    its session (12-16 was once scored '1 of 1' from bars that ended 05:00 ET): step back to the newest weekday they cover."""
    if not bars_path:
        return day, ""
    end = bars_end_et(bars_path)
    if end is None:
        return day, ""
    d = dt.date.fromisoformat(day)
    for _ in range(7):
        if d.weekday() < 5 and end >= dt.datetime.combine(d, dt.time(15, 55), ET):
            break
        d -= dt.timedelta(days=1)
    else:
        return day, ""
    if d.isoformat() == day:
        return day, ""
    return d.isoformat(), f"{day} not graded yet (bars end {end:%a %m-%d %H:%M} ET); graded {d.isoformat()} instead"


def score_detail(day: str, hubs_dir: str, child) -> dict | None:
    """tools/hubs/score_detail.py for that day in a child (time limit) -> its dict, or None when it failed. No temp file is left."""
    dp = os.path.join(hubs_dir, ".score_detail.tmp.json")
    rd = child([os.path.join("tools", "hubs", "score_detail.py"), "--day", day, "--out", dp], LIMITS["detail"])
    try:
        if rd.get("ok"):
            with open(dp, encoding="utf-8") as fh:
                det = json.load(fh)
            return det if isinstance(det, dict) and det else None
    except (OSError, ValueError):
        pass
    finally:
        if os.path.exists(dp):
            os.remove(dp)
    return None


def add_score(grade: dict, scores_path: str, keep: int = SCORES_KEEP, detail: dict | None = None) -> dict:
    """today_grade.json -> one row in scores.json (re-grading a day replaces its row). -> the scores dict written.
    detail = tools/hubs/score_detail.py for that day (all 7 hubs: hits, tries, Brier / error, baseline): stored as row["detail"]."""
    try:
        with open(scores_path, encoding="utf-8") as fh:
            sc = json.load(fh)
        if not isinstance(sc, dict) or not isinstance(sc.get("days"), list):
            raise ValueError
    except (OSError, ValueError):
        sc = {"id": "scores", "days": []}
    day = str(grade.get("day") or "")
    if not day:
        return sc
    row = {"day": day, "right": int(grade.get("right") or 0), "calls": int(grade.get("calls") or 0),
           "hubs": {h.get("id"): [int(h.get("right") or 0), int(h.get("calls") or 0)] for h in grade.get("hubs") or []
                    if isinstance(h, dict) and h.get("id")}}
    if isinstance(detail, dict) and detail:
        row["detail"] = detail
    days = [r for r in sc["days"] if isinstance(r, dict) and r.get("day") != day] + [row]
    days = sorted(days, key=lambda r: r["day"])[-keep:]
    right, calls = sum(r["right"] for r in days), sum(r["calls"] for r in days)
    sc = {"id": "scores", "days": days, "right": right, "calls": calls,
          "text": f"{right} of {calls} proven calls right over {len(days)} day(s)" if calls else "no scored calls yet",
          "src": "tools/hubs/nightly.py (grade_all.py per day)"}
    tmp = scores_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(sc, fh, indent=1)
        fh.write("\n")
    os.replace(tmp, scores_path)
    return sc


def write_index(hubs_dir: str, status: dict, now=None) -> dict:
    ix = {"hubs": list(IDS), "asof": _now_et(now).isoformat(timespec="seconds"), "nightly": status}
    p = os.path.join(hubs_dir, "index.json")
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(ix, fh, indent=1)
        fh.write("\n")
    os.replace(tmp, p)
    return ix


def nightly(pull=True, only=None, day=None, hubs_dir: str = HUBS_DIR, runner=None, child=None, now=None,
            leaks_script: str | None = None, say=print, bars_path: str | None = None) -> dict:
    """Every step in order -> the status dict (also stored in index.json "nightly"). runner(hid) / child(args, timeout): tests."""
    child = child or run_child
    st = {"started": _now_et(now).isoformat(timespec="seconds"), "steps": {}}
    if pull:
        st["steps"]["pull"] = r = child([os.path.join("tools", "data_pull.py"), "--nightly"], LIMITS["pull"])
        say(f"pull: {'ok' if r['ok'] else 'FAILED'} ({r.get('tail')})")
    if not only or "orderflow" in only:
        st["steps"]["ofrestore"] = r = child([os.path.join("tools", "of_backfill.py"), "--restore-only"], LIMITS["ofrestore"])
        say(f"order-flow restore: {'ok' if r['ok'] else 'FAILED'} ({r.get('tail')})")
    hubs = {}
    for hid in IDS:
        if only and hid not in only:
            continue
        r = build_hub(hid, hubs_dir, runner or (lambda h: child([os.path.join("tools", "hubs", f"build_{h}.py")], LIMITS["hub"])))
        hubs[hid] = {k: r.get(k) for k in ("ok", "s", "changed", "kept_old", "tail") if r.get(k) is not None}
        say(f"hub {hid}: {'ok' if r['ok'] else 'FAILED, old file kept' if r.get('kept_old') else 'FAILED'} ({r.get('tail')})")
    st["steps"]["hubs"] = hubs
    gday = day or last_finished_day(now)
    if not day:
        gday, note = graded_day(gday, bars_path)
        if note:
            say(f"grade: {note}")
    gp = os.path.join(hubs_dir, "today_grade.json")
    r = child([os.path.join("tools", "hubs", "grade_all.py"), "--day", gday, "--out", gp], LIMITS["grade"])
    try:
        with open(gp, encoding="utf-8") as fh:
            g = json.load(fh)
        if r["ok"] and g.get("day") == gday:
            sc = add_score(g, os.path.join(hubs_dir, "scores.json"), detail=score_detail(gday, hubs_dir, child))
            r["text"] = f"{gday}: {g.get('text')} ({sc.get('text')})"
        else:
            r.update(ok=False, text=f"{gday}: not graded")
    except (OSError, ValueError):
        r.update(ok=False, text=f"{gday}: no today_grade.json")
    st["steps"]["grade"] = {k: r.get(k) for k in ("ok", "s", "text", "tail")}
    say(f"grade: {r.get('text')}")
    ls = leaks_script if leaks_script is not None else os.path.join(ROOT, "tools", "leak_ledger.py")
    if ls and os.path.exists(ls):
        r = child([os.path.relpath(ls, ROOT)], LIMITS["leaks"])
        st["steps"]["leaks"] = {k: r.get(k) for k in ("ok", "s", "tail")}
        say(f"leak ledger: {'ok' if r['ok'] else 'FAILED'} ({r.get('tail')})")
    else:
        st["steps"]["leaks"] = {"ok": None, "tail": "tools/leak_ledger.py not in this checkout"}
    if (not only or "f7" in only) and os.path.exists(os.path.join(ROOT, "tools", "f7_paper.py")):
        r = child([os.path.join("tools", "f7_paper.py")], LIMITS["f7"])   # day-1221-f7track: F7 paper ledger (no orders)
        st["steps"]["f7_paper"] = {k: r.get(k) for k in ("ok", "s", "tail")}
        say(f"F7 paper: {'ok' if r['ok'] else 'FAILED'} ({r.get('tail')})")
    if not only or "datahubs" in only:
        dh = {}
        for hid, script in DATA_HUBS:
            r = build_hub(hid, hubs_dir, lambda h, script=script: child([os.path.join("tools", "hubs", script),
                                                                         *out_args(script, os.path.join(hubs_dir, f"{h}.json"))], LIMITS["hub"]))
            dh[hid] = {k: r.get(k) for k in ("ok", "s", "changed", "kept_old", "tail") if r.get(k) is not None}
            say(f"data hub {hid}: {('ok, a source was down: last good numbers kept' if r.get('kept_old') else 'ok') if r['ok'] else 'FAILED, old file kept' if r.get('kept_old') else 'FAILED'} ({r.get('tail')})")
        st["steps"]["datahubs"] = dh
    if (not only or "stocks" in only) and os.path.exists(os.path.join(ROOT, "tools", "stocks", "nightly.py")):
        r = child([os.path.join("tools", "stocks", "nightly.py")], LIMITS["stocks"])   # night-1221-stocklab: stock picks + their proof
        st["steps"]["stocks"] = {k: r.get(k) for k in ("ok", "s", "tail")}
        say(f"stock lab: {'ok' if r['ok'] else 'FAILED, old file kept'} ({r.get('tail')})")
        if not only or "datahubs" in only:   # Spider Picks again, so tonight's stock lab ranks count (owner 12-21)
            r = build_hub("portfolio", hubs_dir, lambda h: child([os.path.join("tools", "money", "portfolio.py"), "--out",
                                                                 os.path.join(hubs_dir, f"{h}.json")], LIMITS["hub"]))
            st["steps"].setdefault("datahubs", {})["portfolio"] = {k: r.get(k) for k in ("ok", "s", "changed", "kept_old", "tail") if r.get(k) is not None}
            say(f"spider picks after the stock lab: {'ok' if r['ok'] else 'FAILED, old file kept'} ({r.get('tail')})")
    bad = [k for k, v in hubs.items() if not v.get("ok")]
    st["ok"] = not bad and st["steps"]["grade"]["ok"] and (st["steps"].get("pull") or {"ok": True})["ok"]
    st["failed"] = bad
    st["finished"] = _now_et().isoformat(timespec="seconds")
    write_index(hubs_dir, st, now)
    say(f"index: {len(IDS)} hubs, {len(bad)} failed{(': ' + ', '.join(bad)) if bad else ''} -> nq/hubs/index.json")
    return st


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Market Brain nightly: pull, build every hub, grade yesterday, index")
    ap.add_argument("--no-pull", action="store_true")
    ap.add_argument("--only", default=None, help="comma list of hub ids")
    ap.add_argument("--day", default=None, help="the day to grade (default: the last finished session)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    only = [x.strip() for x in a.only.split(",")] if a.only else None
    if a.dry_run:
        print("steps: " + ("pull (data_pull --nightly), " if not a.no_pull else "")
              + ("order-flow restore (of_backfill --restore-only), " if not only or "orderflow" in only else "") + "hubs " + ",".join(only or IDS)
              + f", grade {a.day or last_finished_day()} + score detail, leak ledger (if present), index")
        return 0
    st = nightly(pull=not a.no_pull, only=only, day=a.day, bars_path=BARS_5M)
    return 0 if st["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
