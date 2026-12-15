"""CHRONOS feed (night-1215-chronos): the exporter journal, the Python reader, the poll hook, the report.

1. journal: parse (16 fields, header / malformed lines), sequence gaps, duplicates, revisions, out-of-order lines
2. Ingestor on real files: half-written lines wait for their newline, a lost line is named, a duplicated line is dropped,
   a rewritten file is re-read without double delivery, a new run id starts its own sequence, a stale bar and a silent
   exporter are recorded once, wait_new wakes on a new bar (thread), backlog lines at start are not timed
3. hook: install on a stand-in bot (engine/live.py untouched): one poll row per poll with lit / route / atlas stamps; the wake
   OFF = the bot's own wait unchanged; ON + healthy journal = poll at once on a new bar; ON + silent journal = the timer
4. report: waterfall join (bar -> first poll that saw it -> its order), distributions, late holds from archived posts
5. NinjaScript (mono only): LE_Feed.cs + LE_BarFeed.cs compile as C# 5 in one assembly; the LE_Feed behaviour driver writes a
   journal whose bar lines follow their bar-file lines, seq 1..n per run, 16 fields per line
Run: python -X utf8 -m tests.test_chronos_feed
"""
from __future__ import annotations

import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.chronos import journal, wake_enabled, trace_enabled  # noqa: E402
from engine.chronos.ingest import Ingestor  # noqa: E402

FAILS = []
HDR = "#chronos v1 seq,run,kind,root,tf,bar_open,o,h,l,c,v,tick_exch_ms,tick_recv_ms,detect_ms,write_ms,note\n"


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)


def bar_line(seq, run="aaaaaaaa", tf=1, bo=1797300000, px=100.0, write=None):
    w = write if write is not None else int(time.time() * 1000)
    return f"{seq},{run},bar,MNQ,{tf},{bo},{px},{px + 1},{px - 1},{px},10,,,{w - 1},{w},\n"


def t_journal():
    ev = journal.parse_line(bar_line(1).strip())
    check("1a. a bar line parses (ints, floats, close ms)", ev and ev["tf"] == 1 and ev["c"] == 100.0
          and journal.bar_close_ms(ev) == (1797300000 + 60) * 1000)
    check("1b. header / blank / short / bad-number lines are None",
          all(journal.parse_line(x) is None for x in (HDR, "", "1,a,bar", "x,aaaaaaaa,bar,MNQ,1,1,1,1,1,1,1,,,,1,")))
    check("1c. hb note map", journal.note_map(journal.parse_line("2,aaaaaaaa,hb,,,,,,,,,,,,5,connected=1;insts=2")) ==
          {"connected": "1", "insts": "2"})
    tr = journal.Tracker()
    evs = [journal.parse_line(bar_line(s, bo=1797300000 + 60 * s).strip()) for s in (1, 2, 5)]
    for e in evs:
        tr.add(e)
    check("1d. a seq gap names the missing lines", evs[2]["gap"] == [3, 4] and tr.n["lost"] == 2)
    d = tr.add(journal.parse_line(bar_line(6, bo=1797300000 + 60 * 5).strip()))
    check("1e. the same bar again = dup (never processed twice), same prices = not a revision", d["dup"] and not d["rev"])
    r = tr.add(journal.parse_line(bar_line(7, bo=1797300000 + 60 * 5, px=101).strip()))
    check("1f. same bar, other prices = dup + revision", r["dup"] and r["rev"] and tr.n["revs"] == 1)
    o = tr.add(journal.parse_line(bar_line(3, bo=1797300000 + 60 * 9).strip()))
    check("1g. a repeated / reordered seq is counted out of order", tr.n["out_of_order"] == 1 and not o["gap"])
    n = tr.add(journal.parse_line(bar_line(4, run="bbbbbbbb", bo=1797300000 + 60 * 20).strip()))
    check("1h. a new run whose first line is seq 4 = 3 lost lines of that run", n["gap"] == [1, 2, 3])


def t_ingest():
    tmp = tempfile.mkdtemp(prefix="chronos_t_")
    try:
        jd = os.path.join(tmp, "chronos")
        os.makedirs(jd)
        day = time.strftime("%Y%m%d", time.gmtime())
        p = os.path.join(jd, f"bars-{day}-feed-aaaaaaaa.csv")
        with open(p, "w") as fh:
            fh.write(HDR + bar_line(1, bo=1797299940))
        clock = {"t": time.time()}
        ing = Ingestor(folder=jd, log_dir=os.path.join(tmp, "logs"), clock=lambda: clock["t"], market_open=lambda t: True)
        first = ing.scan()
        check("2a. lines present at start are backlog (not timed, not logged as live)", len(first) == 1 and first[0]["backlog"]
              and not ing.lat)
        line = bar_line(2, bo=1797300000)
        with open(p, "a") as fh:
            fh.write(line[:20])
        check("2b. half a line waits for its newline", ing.scan() == [])
        with open(p, "a") as fh:
            fh.write(line[20:])
        got = ing.scan()
        check("2c. ... then arrives whole, live, timed", len(got) == 1 and got[0]["seq"] == 2 and not got[0]["backlog"]
              and len(ing.lat) == 1)
        with open(p, "a") as fh:
            fh.write(bar_line(4, bo=1797300120) + bar_line(5, bo=1797300120))
        got = ing.scan()
        check("2d. a lost line (seq 3) is named and logged", got[0]["gap"] == [3] and ing.tracker.n["lost"] == 1)
        check("2e. the duplicated bar is flagged and not delivered twice", got[1]["dup"] and ing.tracker.n["bars"] == 3)
        with open(p) as fh:
            txt = fh.read()
        with open(p, "w") as fh:
            fh.write(txt[:30])
        ing.scan()
        with open(p, "w") as fh:
            fh.write(txt)
        before = ing.tracker.n["bars"]
        ing.scan()
        check("2f. a rewritten file is read again: nothing delivered twice", ing.tracker.n["bars"] == before
              and ing.n["file_reset"] >= 1)
        p2 = os.path.join(jd, f"bars-{day}-feed-bbbbbbbb.csv")
        with open(p2, "w") as fh:
            fh.write(HDR + "1,bbbbbbbb,start,,,,,,,,,,,,1,build=x\n" + bar_line(2, run="bbbbbbbb", bo=1797300180))
        got = ing.scan()
        check("2g. a new writer run: its own sequence, no false gap", [e["gap"] for e in got] == [[], []])
        # stale: newest 1m bar opened at 1797300180 -> the next close is 1797300300; 25 s later with the market open
        clock["t"] = 1797300300 + 25
        rows = ing.check_stale()
        check("2h. a bar 20 s+ past its close (market open) = one stale row", len(rows) == 1 and rows[0]["k"] == "stale")
        check("2i. ... only once", ing.check_stale() == [])
        ing.last_hb_ms = int((clock["t"] - 60) * 1000)
        rows = ing.check_stale()
        check("2j. the heartbeat 60 s old = one silent row", any(r["k"] == "silent" for r in rows) and ing.silent)
        with open(os.path.join(tmp, "logs", os.listdir(os.path.join(tmp, "logs"))[0])) as fh:
            ks = [json.loads(x)["k"] for x in fh]
        check("2k. waterfall log has bar / gap / stale / silent / start rows",
              {"bar", "gap", "stale", "silent", "start"} <= set(ks), str(set(ks)))
        # wake: a thread waiting on wait_new gets the next bar
        ing2 = Ingestor(folder=jd, log_dir=None, market_open=lambda t: True, poll_s=0.01).start()
        time.sleep(0.1)
        since = ing2.counter
        box = {}

        def waiter():
            t0 = time.perf_counter()
            box["ev"] = ing2.wait_new(since, 3.0)
            box["s"] = time.perf_counter() - t0
        th = threading.Thread(target=waiter)
        th.start()
        time.sleep(0.2)
        with open(p2, "a") as fh:
            fh.write(bar_line(3, run="bbbbbbbb", bo=1797300240))
        th.join(4)
        ing2.stop()
        check("2l. wait_new wakes on the new bar within ~0.1 s of the write", box.get("ev") is not None
              and box["ev"]["bar_open"] == 1797300240 and box["s"] < 0.5, str(box.get("s")))
        check("2m. a healthy reader with a fresh live bar says healthy; stopped says not", not ing2.healthy())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class FakeBot:
    def __init__(self):
        self.cfg = {"data_source": "ninjatrader", "poll_offsets": (2.0, 32.0)}
        self.health = {}
        self.ledger = []
        self.stop_flag = threading.Event()
        self.clock = time.time
        self.calls = []

    def poll_once(self):
        from engine import lit_live
        self._route_signals()
        self._account_b_tick()
        self.health.update({"last_bar_t": 1797300000, "last_1m_bar_t": 1797300240, "lit_ms": 5, "poll_ms": 9})
        self.ledger.append({"side": "buy", "entry_t": 1797300300, "t": 1797300301, "result": {"ok": True}})
        return getattr(lit_live.run, "_chronos", False)

    def _route_signals(self):
        time.sleep(0.002)

    def _account_b_tick(self):
        time.sleep(0.002)

    def _sleep_s(self):
        return 3.0


def t_hook():
    from engine.chronos import hook
    tmp = tempfile.mkdtemp(prefix="chronos_h_")
    old = dict(os.environ)
    try:
        jd = os.path.join(tmp, "chronos")
        os.makedirs(jd)
        day = time.strftime("%Y%m%d", time.gmtime())
        p = os.path.join(jd, f"bars-{day}-feed-cccccccc.csv")
        with open(p, "w") as fh:
            fh.write(HDR)
        os.environ.pop("LE_CHRONOS_WAKE", None)
        check("3a. flags: wake OFF by default; trace OFF by default on every OS (botland 12-15) unless LE_CHRONOS_TRACE=1",
              not wake_enabled({}) and not trace_enabled({}) and trace_enabled({"LE_CHRONOS_TRACE": "1"}))
        hook.STATE.update({"ing": None, "last_ev_close": None, "pending": None})
        bot = FakeBot()
        check("3b. install is OFF without the trace flag (cloud / tests)", os.name == "nt" or not hook.install(bot, folder=jd))
        ok = hook.install(bot, folder=jd, log_dir=os.path.join(tmp, "logs"), force=True)
        check("3c. install(force) wraps the instance (class untouched)", ok and getattr(bot.poll_once, "_chronos", False)
              and not getattr(FakeBot.poll_once, "_chronos", False))
        lit_wrapped = bot.poll_once()
        lp = os.path.join(tmp, "logs", os.listdir(os.path.join(tmp, "logs"))[0])
        with open(lp) as fh:
            polls = [json.loads(x) for x in fh if '"poll"' in x]
        pr = polls[-1] if polls else {}
        check("3d. one poll row: start/end, route + atlas stamps, bars seen, the routed entry",
              pr.get("start_ms") and pr.get("end_ms") and len(pr.get("route") or []) == 2 and len(pr.get("atlas") or []) == 2
              and pr.get("bar1_t") == 1797300240 and pr.get("entries", [{}])[0].get("entry_t") == 1797300300, str(pr))
        check("3e. lit_live.run is stamped (module wrapper)", lit_wrapped)
        check("3f. wake OFF: the bot's own wait, unchanged", bot._sleep_s() == 3.0)
        os.environ["LE_CHRONOS_WAKE"] = "1"
        hook.STATE["ing"].last_hb_ms = None
        t0 = time.perf_counter()
        w = bot._sleep_s()
        check("3g. wake ON but no live line yet (journal not healthy): the timer as before", w == 3.0 and time.perf_counter() - t0 < 0.2)
        b0 = int(time.time()) // 60 * 60 - 600
        b1, b2 = [b for b in range(b0, b0 + 600, 60) if (b + 60) % 300][-2:]   # closes off the 5-minute grid (no companion wait)
        with open(p, "a") as fh:
            fh.write(bar_line(1, run="cccccccc", bo=b1))
        time.sleep(0.15)
        bot.poll_once()                                # the poll that already saw that bar
        box = {}

        def sleeper():
            t1 = time.perf_counter()
            box["w"] = bot._sleep_s()
            box["s"] = time.perf_counter() - t1
        th = threading.Thread(target=sleeper)
        th.start()
        time.sleep(0.3)
        with open(p, "a") as fh:
            fh.write(bar_line(2, run="cccccccc", bo=b2))
        th.join(5)
        check("3h. wake ON + healthy journal: a new bar ends the wait at once (poll now)", box.get("w") == 0.0
              and box["s"] < 1.0, str(box))
        check("3i. the next poll row says why = event, with the bar that woke it",
              hook.STATE.get("pending", {}).get("why") == "event")
        bot.poll_once()
        with open(lp) as fh:
            last = [json.loads(x) for x in fh if '"poll"' in x][-1]
        check("3j. ... logged as an event poll", last.get("why") == "event" and last.get("ev", {}).get("tf") == 1)
        hook.STATE["ing"].stop()
    finally:
        os.environ.clear()
        os.environ.update(old)
        hook.STATE.update({"ing": None, "last_ev_close": None, "pending": None})
        shutil.rmtree(tmp, ignore_errors=True)


def t_report():
    from engine.chronos import report
    rows = [{"k": "bar", "root": "MNQ", "tf": 5, "bar_open": 1797300000, "seq": 1, "tick_exch_ms": 1797300300100,
             "tick_recv_ms": 1797300300120, "detect_ms": 1797300300125, "write_ms": 1797300300127, "py_recv_ms": 1797300300140},
            {"k": "bar", "root": "MNQ", "tf": 5, "bar_open": 1797300000, "dup": True, "seq": 2},
            {"k": "poll", "start_ms": 1797300300200, "end_ms": 1797300301000, "bar_t": 1797300000, "bar1_t": 1797300240,
             "lit": [1797300300300, 1797300300350], "route": [1797300300400, 1797300300500],
             "entries": [{"entry_t": 1797300300}]},
            {"k": "gap", "n": 2, "missing": [3, 4]}, {"k": "stale"}]
    fills = [{"leg": "entry", "entry_t": 1797300300, "send_t": 1797300300.6, "ack_t": 1797300300.7, "fill_t": 1797300300.9}]
    wf = report.waterfall(rows, fills)
    w = wf[0] if wf else {}
    check("4a. waterfall: one event (the dup dropped), joined to its poll, calc, route and broker legs",
          len(wf) == 1 and w.get("poll_start") == 1797300300200 and w.get("calc_end") == 1797300300350
          and w.get("send") == 1797300300600 and w.get("fill") == 1797300300900, str(w))
    check("4a2. shared field names: first_check_s 0.2, decision_t = LIT calc end",
          w.get("first_check_s") == 0.2 and w.get("decision_t") == 1797300300350, str(w))
    d = report.distributions(wf)
    check("4b. distributions: deliver 13 ms, close->poll 200 ms, calc 50 ms",
          d["deliver"]["p50"] == 13 and d["close_to_poll"]["p50"] == 200 and d["calc"]["p50"] == 50)
    i = report.integrity(rows)
    check("4c. integrity counts lost lines, dups, stale", i["lost_lines"] == 2 and i["dups_dropped"] == 1 and i["stale_bars"] == 1)
    tmp = tempfile.mkdtemp(prefix="chronos_r_")
    try:
        post = {"msg": {"ab": {"h": [[1797253800, "", "late: this 5m open was first checked 62 s after it (max 45 s): not pr"],
                                     [1797303600, "", "late: this 5m open was first checked 231 s after it (max 45 s): not pr"]]}}}
        ext = {"msg": {"x": {"brd": {"ev": [[1797303831, "bot_started", "", "Bot running"]]}}}}
        with gzip.open(os.path.join(tmp, "2026-12-14.jsonl.gz"), "wt") as fh:
            fh.write(json.dumps(post) + "\n" + json.dumps(ext) + "\n")
        hs = report.holds_from_posts(tmp)
        check("4d. holds from posts: 2 holds, the 62 s fingerprint, the restart named, Monday EMA = harmless",
              len(hs) == 2 and "fingerprint" in hs[0]["cause"] and "started" in hs[1]["cause"] and not hs[0]["could_be_a_trade"],
              json.dumps(hs)[:400])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def t_ninjascript():
    if not (shutil.which("mcs") and shutil.which("mono")):
        print("SKIP 5: mono (mcs) not installed")
        return
    stub = os.path.join(ROOT, "tests", "nt_stub")
    nt = os.path.join(ROOT, "ninjatrader")
    tmp = tempfile.mkdtemp(prefix="chronos_cs_")
    try:
        r = subprocess.run(["mcs", "-langversion:5", "-target:library", "-out:" + os.path.join(tmp, "a.dll"),
                            os.path.join(stub, "NtStubs.cs"), os.path.join(stub, "NtStubsIndicator.cs"),
                            os.path.join(nt, "LE_Feed.cs"), os.path.join(nt, "LE_BarFeed.cs")],
                           capture_output=True, text=True, timeout=180)
        check("5a. LE_Feed.cs + LE_BarFeed.cs compile together as C# 5 (one NinjaScript assembly)", r.returncode == 0,
              (r.stdout + r.stderr)[-600:])
        exe = os.path.join(tmp, "drv.exe")
        r = subprocess.run(["mcs", "-langversion:5", "-out:" + exe, os.path.join(stub, "NtStubsLive.cs"), os.path.join(nt, "LE_Feed.cs")],
                           capture_output=True, text=True, timeout=180)
        if r.returncode != 0:
            check("5b. driver compiles", False, r.stderr[-400:])
            return
        data = os.path.join(tmp, "nt")
        r = subprocess.run(["mono", exe], capture_output=True, text=True, timeout=180, env={**os.environ, "LE_NTSTUB_DIR": data})
        check("5b. LE_Feed behaviour driver still ALL PASS with the journal", "ALL PASS" in r.stdout, r.stdout[-300:])
        jd = os.path.join(data, "le_feed", "chronos")
        files = sorted(os.listdir(jd)) if os.path.isdir(jd) else []
        evs, bad, hdr_ok = [], 0, True
        for f in files:
            with open(os.path.join(jd, f)) as fh:
                lines = fh.read().splitlines()
            hdr_ok = hdr_ok and lines[0].startswith("#chronos v1")
            for ln in lines[1:]:
                e = journal.parse_line(ln)
                if e is None:
                    bad += 1
                else:
                    evs.append(e)
        check("5c. journal files bars-<day>-feed-<run>.csv, header, every line 16 fields", files and hdr_ok and bad == 0
              and all(f.startswith("bars-") and "-feed-" in f for f in files), f"{files} bad={bad}")
        runs = {}
        for e in evs:
            runs.setdefault(e["run"], []).append(e["seq"])
        check("5d. seq is 1..n per run (no gap; a shadow -> live folder switch starts a new run)", runs and all(v == list(range(1, len(v) + 1)) for v in runs.values()), str(runs))
        bars = [e for e in evs if e["kind"] == "bar"]
        ok = bool(bars)
        hists = [e for e in evs if e["kind"] == "hist"]
        for e in bars:
            if any(h["tf"] == e["tf"] and h["write_ms"] >= e["write_ms"] for h in hists):
                continue                                   # a later history rewrite replaced the file (the stub's own bars)
            with open(os.path.join(data, "le_feed", f"{e['root']}_{e['tf']}m.csv")) as fh:
                ok = ok and any(ln.startswith(f"{e['bar_open']},") for ln in fh)
        check("5e. every bar line's bar is already in its bar file; kinds start/hb/hist/bar present",
              ok and {"start", "hb", "hist", "bar"} <= {e["kind"] for e in evs}, f"{len(bars)} bars")
        check("5f. detect <= write on every bar line", all(e["detect_ms"] <= e["write_ms"] for e in bars if e["detect_ms"]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    t_journal()
    t_ingest()
    t_hook()
    t_report()
    t_ninjascript()
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED: {FAILS}")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
