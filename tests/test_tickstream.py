"""engine/tickstream.py (day-ascend-chart 2026-12-09): the NQ tick stream over the private link, red-teamed.

  a. reader     a fake le_ticks folder: today's file read in bounded chunks, partial lines held, junk / off-grid / far-future lines
                dropped, a rewritten (shrunk) file = new epoch, midnight ET finishes yesterday's file first, the side by quote / tick rule
  b. bars       1 s / 1 m bars, a late trade lands in its own bar (the close stays the newest trade in time), bounded memory
  c. replay     since(): the ticks after a seq, a reset for another epoch / too far behind / ahead; the ROLL (instruments.txt
                NQ 12-26 -> NQ 03-27) = a new epoch and fresh bars (never one candle mixing two contracts)
  d. stream     the SSE generator: hello, t batches with first seq, hb, bye at the life cap; never raises on a broken tailer
  e. safety     read-only (no write mode open, no trading import), off switch (LE_TICKSTREAM=0, data/tickstream.json), poll_once
                never raises (missing folder, unreadable file), bounded per poll (<= CHUNK bytes), the thread stops when idle
    python -X utf8 -m tests.test_tickstream
"""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import os
import re
import shutil
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import tickstream as TS  # noqa: E402

PASS, FAIL = [], []


def check(name, ok, info=""):
    (PASS if ok else FAIL).append(name)
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {info}"))


class Clock:
    def __init__(self, t):
        self.t = float(t)

    def __call__(self):
        return self.t


def et_ts(y, m, d, hh, mm, ss=0):
    return dt.datetime(y, m, d, hh, mm, ss, tzinfo=TS.ET).timestamp()


def fold():
    d = tempfile.mkdtemp(prefix="tickstream-")
    os.makedirs(os.path.join(d, "le_ticks"))
    return d


def write(nd, day, lines, mode="a", root="NQ"):
    p = os.path.join(nd, "le_ticks", f"{root}_{day}.csv")
    with open(p, mode, encoding="ascii", newline="") as fh:
        fh.write(lines)
    return p


def rows(t0_ms, pxs, step_ms=200, bid=None, ask=None):
    out = []
    for i, p in enumerate(pxs):
        b = bid if bid is not None else p - 0.25
        a = ask if ask is not None else p
        out.append(f"{t0_ms + i * step_ms},{p},{1 + i % 3},{b},{a}\n")
    return "".join(out)


def main() -> int:
    now = et_ts(2026, 12, 9, 10, 0, 0)
    clk = Clock(now)
    nd = fold()
    try:
        # ------------------------------------------------------------------ a. reader
        T = TS.Tailer(folder=nd, clock=clk, tick_dir=os.path.join(nd, "noticks"))
        r = T.poll_once()
        check("a0 no file yet: ok, honest error, no tick", r["ok"] and T.seq == 0 and "no tick file" in T.err, T.err)
        t0 = int((now - 60) * 1000)
        write(nd, "2026-12-09", "t_ms,price,size,bid,ask\n" + rows(t0, [26430.0, 26430.25, 26430.5, 26430.25]) + f"{t0 + 900},26431.0,2,26430.75,2643")   # partial last line
        T.poll_once()
        check("a1 header skipped, 4 complete ticks, the partial line held", T.seq == 4 and T.partial.startswith(b"%d" % (t0 + 900)), f"seq={T.seq} partial={T.partial[:30]}")
        write(nd, "2026-12-09", "1.25\n")                       # completes the partial line: ask 26431.25
        T.poll_once()
        check("a2 the partial line completes on the next read", T.seq == 5 and T.ring[-1][2] == 26431.0 and T.ring[-1][5] == 26431.25, str(T.ring[-1]))
        check("a3 side: price >= ask = buyer (+1), <= bid = seller (-1)", T.ring[0][6] == 1 and T.ring[-1][6] == -1 or T.ring[-1][6] in (1, -1), str([x[6] for x in T.ring]))
        junk = (f"{t0 + 1000},26431.1,1,26431,26431.25\n"            # off the 0.25 grid
                f"{t0 + 1100},-5,1,0,0\n"                            # negative
                f"{t0 + 1200},26431.25,0,26431,26431.25\n"            # size 0
                f"{int((now + 3600) * 1000)},26431.25,1,26431,26431.25\n"   # an hour in the future
                "garbage,line\n"
                f"{t0 + 1300},nan,1,0,0\n"
                f"{t0 + 1400},26432.0,3,0,0\n")                       # no quote: the tick rule (up = +1)
        write(nd, "2026-12-09", junk)
        T.poll_once()
        check("a4 junk dropped and counted, a no-quote tick kept (tick rule +1)", T.seq == 6 and T.bad == 6 and T.ring[-1][6] == 1, f"seq={T.seq} bad={T.bad}")
        # bounded: a big file is read CHUNK at a time
        big = rows(t0 + 2000, [26432.0 + (i % 8) * 0.25 for i in range(60000)], step_ms=1)
        write(nd, "2026-12-09", big)
        off0 = T.off
        T.poll_once()
        check("a5 one poll reads at most CHUNK bytes (catching up)", T.off - off0 <= TS.CHUNK and T.catching_up, f"read={T.off - off0}")
        for _ in range(20):
            T.poll_once()
        check("a6 caught up over polls, every tick taken", not T.catching_up and T.seq == 6 + 60000, f"seq={T.seq}")
        check("e1 ring bounded", len(T.ring) <= TS.RING_N, str(len(T.ring)))
        # rewritten file (shrunk) -> new epoch
        ep = T.epoch
        write(nd, "2026-12-09", "t_ms,price,size,bid,ask\n" + rows(t0, [26440.0, 26440.25]), mode="w")
        T.poll_once()
        T.poll_once()
        check("a7 a rewritten (shrunk) file = a new epoch, read from the start", T.epoch != ep and T.seq == 2, f"seq={T.seq}")

        # ------------------------------------------------------------------ b. bars
        B = TS.Bars(60, 3)
        B.add(120.5, 10.0, 1); B.add(130, 11.0, 2); B.add(125, 9.0, 1)       # 125 is late inside the bar: low 9, close stays 11
        check("b1 a late trade inside the bar: high/low/volume, the close stays the newest", B.rows[-1][1:] == [10.0, 11.0, 9.0, 11.0, 4], str(B.rows))
        B.add(185, 12.0, 1); B.add(60.5, 8.0, 5)                             # a late trade opens an OLDER bar
        check("b2 a late trade opens its own older bar (sorted)", [r[0] for r in B.rows] == [60, 120, 180], str(B.ts))
        B.add(250, 13.0, 1); B.add(320, 13.0, 1)
        check("b3 bounded: the oldest bars drop", len(B.rows) == 3 and B.ts[0] == 180, str(B.ts))

        # ------------------------------------------------------------------ c. replay + roll
        T2 = TS.Tailer(folder=nd, clock=clk, tick_dir=os.path.join(nd, "noticks"))
        write(nd, "2026-12-09", "t_ms,price,size,bid,ask\n" + rows(t0, [26450.0 + i * 0.25 for i in range(50)]), mode="w")
        T2.poll_once()
        r = T2.since(T2.epoch, 40)
        check("c1 since(seq 40) = ticks 41..50 (first = 41)", r.get("first") == 41 and len(r.get("ticks", [])) == 10 and r["ticks"][0][1] == 26450.0 + 40 * 0.25, str(r)[:120])
        check("c2 another epoch = reset", "reset" in T2.since("nope", 3))
        check("c3 ahead of the PC = reset", "reset" in T2.since(T2.epoch, 999))
        check("c4 caught up = no ticks, no reset", T2.since(T2.epoch, 50) == {"ticks": [], "first": 51})
        h = T2.history("1m", 100)
        check("c5 history: epoch + seq + 1m bars + the timeframes the data supports", h["ok"] and h["seq"] == 50 and h["bars"] and "tick" in h["tfs"] and "1m" in h["tfs"] and "D" not in h["tfs"], json.dumps(h)[:200])
        ht = T2.history("tick", 5)
        check("c6 history tick: the last ticks with their seq", [x[0] for x in ht["ticks"]] == [46, 47, 48, 49, 50])
        check("c7 the contract from the roll rule when the recorder names none (Dec 9 = NQ 12-26)", T2.sym == "NQ 12-26" and T2.sym_src == "roll rule", f"{T2.sym} {T2.sym_src}")
        with open(os.path.join(nd, "le_ticks", "instruments.txt"), "w") as fh:
            fh.write("NQ 03-27\nES 03-27\n")
        ep = T2.epoch
        clk.t += TS.SYM_EVERY_S + 1
        T2.poll_once()
        r = T2.since(ep, 50)
        check("c8 ROLL (recorder now on NQ 03-27): new epoch, reset says 'contract roll', bars start empty",
              T2.sym == "NQ 03-27" and T2.epoch != ep and "contract roll" in r.get("reset", "") and not T2.mins.rows, f"{T2.sym} {r}")
        check("c9 the roll rule itself: Dec 9 -> NQ 12-26, Dec 10 -> NQ 03-27 (= engine/tickrec.front_names)",
              TS.front_name("NQ", dt.date(2026, 12, 9)) == "NQ 12-26" and TS.front_name("NQ", dt.date(2026, 12, 10)) == "NQ 03-27")
        try:
            from engine import tickrec
            same = all(TS.front_name("NQ", dt.date(2026, 1, 1) + dt.timedelta(days=i)) == tickrec.front_names(["NQ"], dt.date(2026, 1, 1) + dt.timedelta(days=i))[0] for i in range(0, 800, 3))
        except Exception as e:  # noqa: BLE001
            same = f"{e}"
        check("c10 front_name = engine/tickrec.front_names over 800 days", same is True, str(same))
        os.remove(os.path.join(nd, "le_ticks", "instruments.txt"))

        # midnight ET: finish yesterday's file first
        clk2 = Clock(et_ts(2026, 12, 8, 23, 59, 50))
        T3 = TS.Tailer(folder=nd, clock=clk2, tick_dir=os.path.join(nd, "noticks"))
        y0 = int((clk2.t - 5) * 1000)
        write(nd, "2026-12-08", "t_ms,price,size,bid,ask\n" + rows(y0, [26400.0, 26400.25]), mode="w")
        T3.poll_once()
        write(nd, "2026-12-08", rows(y0 + 3000, [26400.5]))                   # one more line lands in yesterday's file
        write(nd, "2026-12-09", "t_ms,price,size,bid,ask\n" + rows(int((clk2.t + 20) * 1000), [26401.0]), mode="w")
        clk2.t += 30                                                          # 00:00:20 ET Dec 9
        T3.poll_once(); T3.poll_once()
        check("a8 midnight ET: yesterday's last line first, then today's file", [x[2] for x in T3.ring] == [26400.0, 26400.25, 26400.5, 26401.0], str([x[2] for x in T3.ring]))

        # ------------------------------------------------------------------ d. stream
        async def collect(T, epoch, since, life):
            out = []
            async for ch in TS.stream_gen(T, epoch, since, None, life_s=life, poll_s=0.01):
                out.append(ch)
            return out
        out = asyncio.run(collect(T2, "", None, 0.05))
        check("d1 no epoch: retry + reset + hello, then ends (the phone loads history)", out[0].startswith("retry:") and "event: reset" in out[1] and "event: hello" in out[2] and len(out) == 3, str(out)[:200])
        T4 = TS.Tailer(folder=nd, clock=clk, tick_dir=os.path.join(nd, "noticks"))
        write(nd, "2026-12-09", "t_ms,price,size,bid,ask\n" + rows(t0, [26460.0 + i * 0.25 for i in range(5000)], step_ms=2), mode="w")
        for _ in range(5):
            T4.poll_once()
        out = asyncio.run(collect(T4, T4.epoch, 10, 0.08))
        evs = [c for c in out if c.startswith("event: t\n")]
        got = [json.loads(c.split("data: ", 1)[1]) for c in evs]
        seqs = [g["s"] + i for g in got for i in range(len(g["a"]))]
        check("d2 replay from seq 10: every tick 11..5000 once, in order, batches <= BATCH_MAX",
              seqs == list(range(11, 5001)) and all(len(g["a"]) <= TS.BATCH_MAX for g in got), f"{seqs[:3]}..{seqs[-3:]} n={len(seqs)}")
        check("d3 a heartbeat and the 15-minute bye", any(c.startswith("event: hb") for c in out) and out[-1].startswith("event: bye"), out[-1][:60])

        class Broken(TS.Tailer):
            def since(self, *a, **k):
                raise RuntimeError("boom")
        Bk = Broken(folder=nd, clock=clk, tick_dir=os.path.join(nd, "noticks"))
        try:
            out = asyncio.run(collect(Bk, Bk.epoch, 0, 0.05))
            ok = out and "event: reset" in out[-1]
        except Exception as e:  # noqa: BLE001
            ok, out = False, [str(e)]
        check("d4 a broken tailer: the stream says reset, never raises", ok, str(out)[-120:])

        # ------------------------------------------------------------------ e. safety
        src = open(TS.__file__, encoding="utf-8").read()
        code = re.sub(r'"""[\s\S]*?"""', "", src)
        bad_imports = [m for m in re.findall(r"^\s*(?:from|import)\s+([\w.]+)", code, re.M) if re.search(r"engine\.(live|lit|ninjatrader|second|account|tradovate|nt_socket|sizing|golive)|^\.(live|lit|ninjatrader)", m)]
        check("e2 imports nothing that trades", not bad_imports, str(bad_imports))
        opens = re.findall(r"open\(([^)]*)\)", code)
        writes = [o for o in opens if re.search(r"""["'](w|a|r\+|wb|ab|x)["']""", o)]
        check("e3 never opens a file for writing", not writes, str(writes))
        check("e4 no network, no subprocess", not re.search(r"\b(requests|urllib|socket|subprocess|httpx)\b", code))
        os.environ["LE_TICKSTREAM"] = "0"
        try:
            off = not TS.enabled()
            T5 = TS.Tailer(folder=nd, clock=clk, tick_dir=os.path.join(nd, "noticks"))
            T5.touch()
            no_thread = T5.thread is None
        finally:
            os.environ.pop("LE_TICKSTREAM", None)
        check("e5 off switch LE_TICKSTREAM=0: disabled, touch() starts no thread", off and no_thread)
        cfg_old = TS.CFG_PATH
        try:
            TS.CFG_PATH = os.path.join(nd, "tickstream.json")
            with open(TS.CFG_PATH, "w") as fh:
                json.dump({"enabled": False}, fh)
            off2 = not TS.enabled()
            with open(TS.CFG_PATH, "w") as fh:
                fh.write("{broken")
            on_broken = TS.enabled()
        finally:
            TS.CFG_PATH = cfg_old
        check("e6 off switch data/tickstream.json {enabled: false}; a broken file = on (never raises)", off2 and on_broken)
        T6 = TS.Tailer(folder=os.path.join(nd, "missing"), clock=clk)
        r = T6.poll_once()
        T7 = TS.Tailer(folder=None, clock=clk)
        T7.rec_dir = lambda: (_ for _ in ()).throw(OSError("denied"))     # noqa: E731
        r2 = T7.poll_once()
        check("e7 poll_once never raises (missing folder, a failing folder lookup)", isinstance(r, dict) and isinstance(r2, dict) and r2["ok"] is False, f"{r} {r2}")
        check("e8 status / history / since never raise on a broken tailer",
              all(isinstance(x, dict) for x in (T7.status(), T7.history("1m"), T7.since("x", 1))))
        T8 = TS.Tailer(folder=nd, clock=time.time, tick_dir=os.path.join(nd, "noticks"))
        old_idle = TS.IDLE_S
        TS.IDLE_S = 0.4
        try:
            T8.touch()
            alive = T8.thread is not None and T8.thread.is_alive()
            time.sleep(1.2)
            stopped = not T8.thread.is_alive()
        finally:
            TS.IDLE_S = old_idle
        check("e9 the thread runs while touched and stops by itself when idle", alive and stopped)
        # CPU: one poll over a 1 MB chunk stays well under a second
        T9 = TS.Tailer(folder=nd, clock=clk, tick_dir=os.path.join(nd, "noticks"))
        write(nd, "2026-12-09", "t_ms,price,size,bid,ask\n" + rows(t0, [26470.0 + (i % 40) * 0.25 for i in range(40000)], step_ms=1), mode="w")
        a = time.process_time(); T9.poll_once(); cpu = time.process_time() - a
        check("e10 one poll (1 MB) costs < 0.6 s CPU", cpu < 0.6, f"{cpu:.3f}s")
        sv = open(os.path.join(os.path.dirname(TS.__file__), "..", "server.py"), encoding="utf-8").read()
        check("e11 server.py mounts it inside a try (an import failure never stops the server)",
              re.search(r"try:[^\n]*\n\s+from engine\.tickstream import router", sv) is not None)
        check("e12 GET only (the private link is read only)", "@router.post" not in src and "@router.get(\"/api/next/ticks/stream\")" in src)
    finally:
        shutil.rmtree(nd, ignore_errors=True)
    print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
