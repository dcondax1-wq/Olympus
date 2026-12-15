"""CHRONOS local simulation harness: real files, real threads, real strategy code; measured, not assumed.

    python -X utf8 -m engine.chronos.sim [--bars 600] [--period 0.25] [--load 2] [--json OUT]

Part 1  DELIVERY (exporter -> Python). A writer thread plays the NinjaScript exporter byte for byte (ninjatrader/LE_Feed.cs:
        open-append-close of the bar file, then of the journal line, a 15 s-style heartbeat), one bar every --period seconds,
        while --load threads run the REAL LIT calculation (engine.lit_live.run on data/NQ_*.csv, holding Python's GIL the way the
        bot's poll does). The real Ingestor reads it. Injected faults, each checked: lost lines (seq skipped), duplicated lines,
        half-written lines (the rest 40 ms later), a writer restart (new run id), a file rewrite (truncate + rewrite), a 3 s stall
        of the writer with the market "open" (must give a stale row). Measured: write_ms -> py_recv_ms (p50 / p95 / p99 / max).
Part 2  STRATEGY EVALUATION: engine.lit_live.run and engine.second.run (ATLAS) on real bars at successive minutes, ms per call.
Part 3  CHECK AGE AT THE 5-MINUTE OPEN (ATLAS probes only when it is <= 45 s old): a discrete-event model of the bot's loop,
        timer polls at +2 s / +32 s (+ the 1m re-poll) vs event wake, with the bar's arrival = the first trade after the boundary
        (Poisson at the REAL per-minute NQ volume of data/NQ_1m.csv) + the measured exporter->Python delivery, for several poll
        durations. Shows which part of a late check the delivery method can fix and which only a faster poll can.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import statistics
import tempfile
import threading
import time

from .ingest import Ingestor, pct

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HDR = "#chronos v1 seq,run,kind,root,tf,bar_open,o,h,l,c,v,tick_exch_ms,tick_recv_ms,detect_ms,write_ms,note\n"


def _ms():
    return int(time.time() * 1000)


class FakeExporter:
    """Writes like LE_Feed.cs: bar file append, then the journal line (open, append, close each time)."""

    def __init__(self, folder, src="feed"):
        self.folder = folder
        self.jdir = os.path.join(folder, "chronos")
        os.makedirs(self.jdir, exist_ok=True)
        self.src = src
        self.new_run()
        self.injected = {"lost": 0, "dup": 0, "partial": 0, "restart": 0, "rewrite": 0}
        self.written = []          # (root, tf, bar_open, write_ms) of every bar line that reached the file

    def new_run(self):
        self.run = "%08x" % random.getrandbits(32)
        self.seq = 0
        day = time.strftime("%Y%m%d", time.gmtime())
        self.path = os.path.join(self.jdir, f"bars-{day}-{self.src}-{self.run}.csv")
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(HDR)

    def _line(self, kind, root="", tf=0, bar_open=0, ohlcv=",,,,", detect=0, note=""):
        self.seq += 1
        return (f"{self.seq},{self.run},{kind},{root},{tf or ''},{bar_open or ''},{ohlcv},,,{detect or ''},{_ms()},{note}\n")

    def _append(self, path, text):
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(text)

    def bar(self, root, tf, bar_open, px, fault=None):
        detect = _ms()
        self._append(os.path.join(self.folder, f"{root}_{tf}m.csv"), f"{bar_open},{px},{px + 1},{px - 1},{px},10\n")
        line = self._line("bar", root, tf, bar_open, f"{px},{px + 1},{px - 1},{px},10", detect)
        if fault == "lost":
            self.injected["lost"] += 1
            return                                   # seq counted, line never written (an append that failed)
        if fault == "partial":
            self.injected["partial"] += 1
            cut = len(line) // 2
            self._append(self.path, line[:cut])
            time.sleep(0.04)
            line = line[cut:]
        self._append(self.path, line)
        self.written.append((root, tf, bar_open, int(line.split(",")[-2]) if fault != "partial" else None))
        if fault == "dup":
            self.injected["dup"] += 1
            self._append(self.path, line if fault != "partial" else line)

    def hb(self):
        self._append(self.path, self._line("hb", note="connected=1;insts=1;problems=0"))

    def rewrite(self):
        """The whole file rewritten in place (what a careless writer could do): every line comes again."""
        self.injected["rewrite"] += 1
        with open(self.path, encoding="utf-8") as fh:
            txt = fh.read()
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write(txt[: len(txt) // 3])
        time.sleep(0.05)
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write(txt)


def _load_frames():
    import pandas as pd
    d5 = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    d1 = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"))
    d5.columns = [c.lower() for c in d5.columns]
    d1.columns = [c.lower() for c in d1.columns]
    return d5, d1


def _lit_params():
    from engine import lit
    try:
        with open(os.path.join(ROOT, "live_model.json"), encoding="utf-8") as fh:
            lm = json.load(fh)
    except Exception:
        lm = {}
    return {**lit.DEFAULTS, **(lm.get("lit") or {})}


class Load:
    """Threads running the real LIT calculation in a loop (GIL pressure like the bot's poll)."""

    def __init__(self, n):
        self.n = n
        self.stop = threading.Event()
        self.calls = 0
        self.threads = []

    def start(self):
        if self.n <= 0:
            return self
        from engine import lit_live
        d5, d1 = _load_frames()
        p = _lit_params()
        end = int(d1.time.max()) - 72000

        def work(k):
            i = 0
            while not self.stop.is_set():
                now = end + 60 * ((i * 7 + k) % 600)
                a5 = d5[(d5.time >= now - 35 * 86400) & (d5.time + 300 <= now)]
                a1 = d1[(d1.time >= now - 6 * 86400) & (d1.time + 60 <= now)]
                lit_live.run(a5, p, one_min=a1, now=now, sym="NQ", early=True, learn=False)
                self.calls += 1
                i += 1
        for k in range(self.n):
            t = threading.Thread(target=work, args=(k,), daemon=True)
            t.start()
            self.threads.append(t)
        return self

    def close(self):
        self.stop.set()
        for t in self.threads:
            t.join(timeout=30)


def part1_delivery(bars=600, period=0.25, load=2, seed=7):
    random.seed(seed)
    tmp = tempfile.mkdtemp(prefix="chronos_sim_")
    out = {}
    try:
        ex = FakeExporter(tmp)
        # compressed time (a "minute" every --period s): the stale check is meaningless here (tests/test_chronos_feed.py 2h-2k
        # checks it in real time); the silent check runs (a 3 s stall > hb_max_s 2 s)
        ing = Ingestor(folder=ex.jdir, log_dir=os.path.join(tmp, "logs"), market_open=lambda t: True, stale_grace_s=1e12,
                       hb_max_s=2.0).start()
        ld = Load(load).start()
        time.sleep(0.5)
        base = int(time.time()) // 60 * 60 - 3600 * 24
        faults = {}
        for i in random.sample(range(20, bars), k=min(bars - 20, 24)):
            faults[i] = ("lost", "dup", "partial")[len(faults) % 3]
        restart_at, rewrite_at, stall_at = bars // 3, bars // 2, (2 * bars) // 3
        t_next = time.perf_counter()
        for i in range(bars):
            t_next += period
            if i == restart_at:
                ex.injected["restart"] += 1
                ex.new_run()
            if i == rewrite_at:
                ex.rewrite()
            if i == stall_at:
                time.sleep(3.0)                  # the exporter stops (market "open"): stale + silent rows expected
                t_next = time.perf_counter() + period
            bo = base + 60 * i
            ex.bar("MNQ", 1, bo, 26000 + i, fault=faults.get(i))
            if i % 5 == 4:
                ex.bar("MNQ", 5, bo - 240, 26000 + i)
            if i % 4 == 0:
                ex.hb()
            dt_ = t_next - time.perf_counter()
            if dt_ > 0:
                time.sleep(dt_)
        time.sleep(0.5)
        ld.close()
        ing.stop()
        lat_bar = sorted(v for k, v in ing.lat if k == "bar")
        lat_all = sorted(v for _, v in ing.lat)
        out = {
            "bars_sent": bars + bars // 5, "load_threads": load, "lit_calls_during": ld.calls,
            "deliver_ms_bar": {"n": len(lat_bar), "p50": pct(lat_bar, 50), "p95": pct(lat_bar, 95), "p99": pct(lat_bar, 99),
                               "max": lat_bar[-1] if lat_bar else None, "mean": round(statistics.mean(lat_bar), 1) if lat_bar else None},
            "deliver_ms_all": {"n": len(lat_all), "p95": pct(lat_all, 95), "max": lat_all[-1] if lat_all else None},
            "injected": dict(ex.injected),
            "detected": {"lost_lines": ing.tracker.n["lost"], "dups": ing.tracker.n["dups"], "out_of_order": ing.tracker.n["out_of_order"],
                         "malformed": ing.n["malformed"], "file_resets": ing.n["file_reset"],
                         "silent_rows": _kinds(tmp).count("silent"), "silent_end_rows": _kinds(tmp).count("silent_end")},
            "rewrite_reread_lines_caught": ing.tracker.n["out_of_order"],
            "unique_bars_delivered": ing.tracker.n["bars"],
            "errors": ing.errors,
            "_lat": lat_bar,
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def _kinds(tmp):
    ks = []
    d = os.path.join(tmp, "logs")
    for f in os.listdir(d) if os.path.isdir(d) else []:
        with open(os.path.join(d, f), encoding="utf-8") as fh:
            for ln in fh:
                try:
                    ks.append(json.loads(ln)["k"])
                except Exception:
                    pass
    return ks


def part2_eval(n=40):
    from engine import lit_live, second
    d5, d1 = _load_frames()
    p = _lit_params()
    end = int(d1.time.max()) - 72000
    lit_ms, atlas_ms = [], []
    cfg = second.load_cfg()
    keys = ("ema_lon_vix", "macd_sweep", "sr_nyreclaim")      # ATLAS's three members (the account's probe runs only these)
    cfg = {**cfg, "strategies": {k: {**v, "route": True} for k, v in (cfg.get("strategies") or {}).items() if k in keys}}
    for i in range(n):
        now = end + 60 * i
        a5 = d5[(d5.time >= now - 35 * 86400) & (d5.time + 300 <= now)]
        a1 = d1[(d1.time >= now - 6 * 86400) & (d1.time + 60 <= now)]
        t0 = time.perf_counter()
        lit_live.run(a5, p, one_min=a1, now=now, sym="NQ", early=True, learn=False)
        lit_ms.append((time.perf_counter() - t0) * 1000)
        if i % 5 == 0:
            t0 = time.perf_counter()
            second.run(a5.reset_index(drop=True), one_min=a1, now=now, cfg=cfg, lit=[])   # the bot passes its whole df5
            atlas_ms.append((time.perf_counter() - t0) * 1000)
    s = lambda v: {"n": len(v), "p50": round(pct(sorted(v), 50), 1), "p95": round(pct(sorted(v), 95), 1), "max": round(max(v), 1)}
    return {"lit_run_ms": s(lit_ms), "atlas_run_ms": s(atlas_ms), "bars_5m": int(len(a5)), "bars_1m": int(len(a1)),
            "note": "this cloud container (4 CPUs); the PC is slower. ATLAS = engine.second.run on its 3 members, once per 5m open "
                    "per ATLAS account (engine/account_b.py entry)"}


def part3_check_age(deliver_ms=None, minutes=6000, seed=11):
    """Continuous model of the bot's loop over `minutes` minutes. Each minute's bar lands at the first trade after the boundary
    (Poisson at a real NQ per-minute volume, ~2 contracts a trade) + a delivery delay drawn from `deliver_ms` (part 1's
    measurement). A poll lasts poll_s x U(0.8, 1.2) and sees every bar that landed before it STARTED.
      timer  the bot today: the next poll at +2 s / +32 s after the previous one ends; a poll that found the 1m bar missing
             re-polls the moment the file changes, up to +20 s (_await_nt_bar)
      event  LE_CHRONOS_WAKE=1: the next poll at the timer OR the moment an unseen bar lands, whichever first; a running poll
             is never interrupted
    Age at a 5-minute open = start of the first poll that sees that 5m bar - the boundary (what ATLAS calls 'first checked
    N s after it'; > 45 s = a 'late' hold)."""
    rng = random.Random(seed)
    d5, d1 = _load_frames()
    vol = [float(v) for v in d1["volume"].to_numpy()[-200000:] if v > 0]
    deliver = deliver_ms or [20]
    offsets = (2.0, 32.0)

    def next_wake(t):
        b = t // 60 * 60
        for o in offsets:
            if b + o > t + 1e-9:
                return b + o
        return b + 60 + offsets[0]

    out = {}
    for poll_s in (0.5, 2.0, 5.0, 15.0, 25.0, 31.0, 45.0):
        res = {}
        for mode in ("timer", "event"):
            r2 = random.Random(seed)
            arr = []
            for m in range(minutes + 3):
                v = vol[r2.randrange(len(vol))]
                arr.append(m * 60 + min(r2.expovariate(max(v / 2.0, 0.5) / 60.0), 59.0) + r2.choice(deliver) / 1000.0)
            ages, seen_upto, repolled = [], -1, -1
            start = next_wake(0.0)
            while start < minutes * 60:
                m = seen_upto + 1                        # this poll sees every bar that landed before it started
                while m <= minutes and arr[m] <= start:
                    if m % 5 == 0 and m > 0:
                        ages.append(start - m * 60)
                    seen_upto = m
                    m += 1
                end = start + poll_s * r2.uniform(0.8, 1.2)
                b = int(end // 60)                       # the boundary (minute index) at the poll's end
                timer = next_wake(end)
                if mode == "timer":
                    # live.py _sleep_s -> _await_nt_bar: the poll found this minute's 1m bar missing, < 20 s after the boundary,
                    # not re-polled yet this minute: watch the file's mtime FROM NOW (a bar that landed during the poll
                    # already changed it, so only a later change counts) up to +20 s
                    behind = seen_upto < int(start // 60) and int(start // 60) == b
                    if behind and end - b * 60 < 20 and repolled != b:
                        repolled = b
                        if end < arr[b] <= b * 60 + 20:
                            timer = arr[b]
                        elif arr[b] <= end or arr[b] > b * 60 + 20:
                            timer = next_wake(b * 60 + 20)   # the 20 s watch ran out (or the change came before it began)
                    nxt = timer
                else:
                    pending = [arr[k] for k in range(seen_upto + 1, min(b + 2, minutes + 1))]
                    nxt = min(timer, max(end, min(pending))) if pending else timer
                start = max(end, nxt)
            ages.sort()
            res[mode] = {"p50_s": round(pct(ages, 50), 2), "p95_s": round(pct(ages, 95), 2), "max_s": round(ages[-1], 1),
                         "late_pct": round(100.0 * sum(a > 45 for a in ages) / max(1, len(ages)), 2), "opens": len(ages)}
        out[f"poll_{poll_s:g}s"] = res
    return {"minutes": minutes, "first_trade_from": "data/NQ_1m.csv per-minute volume (Poisson, ~2 contracts a trade)",
            "deliver_ms_from": "part 1" if deliver_ms else "20 ms assumed", "rows": out}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bars", type=int, default=600)
    ap.add_argument("--period", type=float, default=0.25)
    ap.add_argument("--load", type=int, default=2)
    ap.add_argument("--skip", default="", help="comma list of parts to skip: 1,2,3")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    skip = set(a.skip.split(",")) if a.skip else set()
    res = {}
    if "1" not in skip:
        res["delivery"] = part1_delivery(a.bars, a.period, a.load)
        print(json.dumps({"delivery": {k: v for k, v in res["delivery"].items() if k != "_lat"}}, indent=1), flush=True)
    if "2" not in skip:
        res["evaluation"] = part2_eval()
        print(json.dumps({"evaluation": res["evaluation"]}, indent=1), flush=True)
    if "3" not in skip:
        dl = res.get("delivery", {}).get("_lat")
        res["check_age"] = part3_check_age(dl)
        print(json.dumps({"check_age": res["check_age"]}, indent=1), flush=True)
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({k: ({kk: vv for kk, vv in v.items() if kk != "_lat"} if isinstance(v, dict) else v)
                       for k, v in res.items()}, fh, indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
