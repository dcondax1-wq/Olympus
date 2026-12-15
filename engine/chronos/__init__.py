"""CHRONOS feed (night-1215-chronos): the NinjaTrader -> Python bar delivery, measured end to end and (opt-in) event driven.

Not the nightly archive (engine/chronos_hook.py + tools/chronos.py, 2026-12-10): this package is about WHEN a closed bar reaches
the bot. Full write-up: docs/CHRONOS_FEED.md; numbers: research/night-1215/chronos/RESULT.md.

    journal.py   the exporter's event journal (le_feed/chronos/bars-<day>-<src>-<run>.csv, written by ninjatrader/LE_Feed.cs
                 and LE_BarFeed.cs right after each bar file append): line parser, sequence-gap + duplicate tracker
    ingest.py    Ingestor: one daemon thread tails the journal (20 ms), stamps Python receipt, writes the waterfall log
                 (logs/chronos/wf-<UTC day>.jsonl), records every sequence gap, duplicate, stale bar and silent exporter,
                 and wakes waiters the moment a bar lands
    hook.py      install(bot): wraps the bot's poll on the INSTANCE (engine/live.py unchanged): per poll wake / start / LIT
                 calc start+end / route start+end / ATLAS start+end / end, joined to the bar events; opt-in event wake
    report.py    python -X utf8 -m engine.chronos.report [--day D] [--posts DIR]: the latency waterfall per bar event +
                 distributions (+ broker send / ack / fill from engine.datapipe.day_fills), and the late-hold reconstruction
                 from archived PC posts
    sim.py       python -X utf8 -m engine.chronos.sim: the local simulation harness (real files, real threads)

Flags (environment): LE_CHRONOS_TRACE  measure (journal reader + waterfall log): default OFF (botland red team 12-15: the
                                       reader scans the journal folder every 20 ms inside the trading process, so it ships OFF
                                       like every new behaviour); 1 = on.
                     LE_CHRONOS_WAKE   event-driven delivery: 1 = poll the moment a closed bar's journal line lands (the
                                       +2 s / +32 s timer stays as the fallback). Default OFF until the lead red-teams it.
Read-only for trading: nothing here places, changes or decides an order; every hook is wrapped in try/except and falls back
to the bot's own code path.
"""
from __future__ import annotations

import os


def _flag(name: str, default: bool, env=None) -> bool:
    v = (os.environ if env is None else env).get(name)
    if v is None or v == "":
        return default
    return v.strip() not in ("0", "false", "off", "no")


def trace_enabled(env=None) -> bool:
    return _flag("LE_CHRONOS_TRACE", False, env)   # botland 12-15: OFF by default (was ON on Windows)


def wake_enabled(env=None) -> bool:
    return _flag("LE_CHRONOS_WAKE", False, env)
