"""ARGUS v2 BEATS: one heartbeat per subsystem, read from the PC's own files and the OS, never from inside the trading process.

A healthy OS does not prove the bot is healthy; a running NinjaTrader does not prove data arrives; an armed bot does not prove an
account is safe to trade. So every subsystem gets its OWN beat: {"ok": True | False | None (unknown), "age": seconds or None,
"val": the measured value, "why": one plain line}. collect() reads (never raises, never writes); beats() is pure on what it read.

  python_proc     the bot server answers GET /api/health/alive (its own event loop)
  main_loop       the bot's last poll (heartbeat health.poll.age_s + the heartbeat's own age) vs LOOP_STALE_S
  nt_proc         NinjaTrader.exe runs (tasklist)
  broker_conn     NinjaTrader's connection files (outgoing\\<connection>.txt CONNECTED / DISCONNECTED)
  data_conn       the bar writer is alive: a le_feed file written within FEED_WRITE_S (open session only)
  last_tick       the newest le_ticks file (only while the tick recorder is enabled)
  last_bar        the last COMPLETED 1-minute bar vs the session's stale limit (frozen feed: files written, bars not moving)
  data_files      the modification times of the le_feed files (val: {name: age s})
  signal_latency  the bot's last poll-start -> LIT decided (lit_ms) and the whole poll (poll_ms)
  order_ack       an entry the bot sent (leg "entry_sent") that NinjaTrader has not acknowledged (no order file) for ACK_LATE_S
  position_sync   the bot's open legs (every data/ninjatrader_state*.json) vs NinjaTrader's own position files: both open or both
                  flat = ok; a disagreement past SYNC_GRACE_S = False; a state file or NinjaTrader folder that cannot be read
                  while it matters = None (unknown, which the machine treats as POSITION UNKNOWN when a position may exist)
  protection      every open leg is "protected" AND NinjaTrader's order files for its stop and target say live (WORKING ...)
  cpu / memory / disk / network / clock / version / reporting   the PC and the reporting path
Tests: tests/test_argus2.py (fake readings; never the real NinjaTrader).
"""
from __future__ import annotations

import glob
import json
import os
import re
import time

from . import ROOT, _d, _num, _read_json, bar_age, connections, session, LIVE_ORDER_STATES

SUBSYSTEMS = ("python_proc", "main_loop", "nt_proc", "broker_conn", "data_conn", "last_tick", "last_bar", "data_files",
              "signal_latency", "order_ack", "position_sync", "protection", "cpu", "memory", "disk", "network", "clock",
              "version", "reporting")
LOOP_STALE_S = 180               # the bot's poll loop: no poll this long while it runs = stale
FEED_WRITE_S = 180               # le_feed: no file written this long in an open session = the writer is gone
LIT_WARN_MS = 5000               # LIT decided later than this after the poll start = slow (entries late)
LIT_BAD_MS = 20000               # ... this late = the signal is too old to trade
ACK_LATE_S = 30                  # an entry NinjaTrader has not acknowledged this long = unknown
SYNC_GRACE_S = 90                # a leg sent this recently may not show in NinjaTrader's position file yet
PROT_GRACE_S = 45                # a fresh fill: the stop / target are being placed
NT_POS_FRESH_S = 4 * 86400
CPU_BAD = 95.0
MEM_BAD_MB = 400
DISK_BAD_GB = 2.0
CLOCK_BAD_S = 2.0
REPORT_LATE_S = 20 * 60
SKIP_STATE = ("ninjatrader_state_simcheck.json", "_nt_probe_state.json")
OPEN_LEG = ("entry_sent", "pending", "cancel_pending", "protected", "unprotected", "closing")
PORT = 8766


def _beat(ok, why="", age=None, val=None) -> dict:
    out = {"ok": ok, "why": str(why or "")[:160]}
    if age is not None:
        out["age"] = int(age)
    if val is not None:
        out["val"] = val
    return out


# ------------------------------------------------------------------------------------------------ readers (never raise)
def read_legs(root: str, now) -> dict:
    """{"legs": [leg + "file"], "bad": [unreadable state files], "n_files"} from every live data/ninjatrader_state*.json."""
    legs, bad, n = [], [], 0
    for p in sorted(glob.glob(os.path.join(root, "data", "ninjatrader_state*.json"))
                    + glob.glob(os.path.join(root, "data", "noise_lane_nt.json"))        # night-1227: the Noise band practice's Sim bracket
                    + glob.glob(os.path.join(root, "data", "book_lane_nt.json"))):       # night-1229: the Book B practice's Sim brackets
        name = os.path.basename(p)
        if name in SKIP_STATE or name.endswith(".tmp"):
            continue
        try:
            if name != "ninjatrader_state.json" and now - os.path.getmtime(p) > 24 * 3600:
                continue                         # a leftover of an account the bot no longer runs (autoupdate's rule)
        except OSError:
            continue
        n += 1
        try:
            with open(p, encoding="utf-8") as fh:
                d = json.load(fh)
        except Exception:  # noqa: BLE001
            bad.append(name)
            continue
        for lg in (d.get("legs") if isinstance(d, dict) else None) or []:
            if isinstance(lg, dict):
                legs.append({**{k: lg.get(k) for k in ("status", "instrument", "qty", "filled", "sent_at", "entry_t", "entry_id",
                                                      "stop_id", "target_id", "fill_mtime")}, "file": name})
    return {"legs": legs, "bad": bad, "n_files": n}


def read_nt_positions(folder, now) -> dict | None:
    """{"open": [(name, side, qty)], "n": position files read} from NinjaTrader's outgoing\\*_position.txt (fresh ones), None when
    the folder cannot be read."""
    if not folder:
        return None
    og = os.path.join(folder, "outgoing")
    try:
        from ..ninjatrader import parse_position
        names = os.listdir(og)
    except Exception:  # noqa: BLE001
        return None
    out, n = [], 0
    for nm in sorted(names):
        if not nm.lower().endswith("_position.txt"):
            continue
        p = os.path.join(og, nm)
        try:
            if now - os.path.getmtime(p) > NT_POS_FRESH_S:
                continue
            with open(p, encoding="utf-8", errors="replace") as fh:
                pos = parse_position(fh.read())
        except OSError:
            continue
        n += 1
        if pos and pos.get("side") in ("LONG", "SHORT") and int(pos.get("qty") or 0) > 0:
            out.append((nm.split("_", 1)[0], pos["side"], int(pos["qty"])))
    return {"open": out, "n": n}


def read_order_states(folder, ids) -> dict | None:
    """{order id: (state, file mtime)} for the given ids from NinjaTrader's outgoing\\<id>.txt; an id with no file is absent.
    None when the folder cannot be read."""
    if not folder:
        return None
    og = os.path.join(folder, "outgoing")
    if not os.path.isdir(og):
        return None
    out = {}
    for i in {x for x in ids if x}:
        p = os.path.join(og, f"{i}.txt")
        try:
            mt = os.path.getmtime(p)
            with open(p, encoding="utf-8", errors="replace") as fh:
                raw = fh.read(512)
        except OSError:
            continue
        lines = [x.strip() for x in raw.replace("﻿", "").splitlines() if x.strip()]
        st = re.sub(r"[\s_]", "", lines[-1].split(";")[0]).upper() if lines else ""
        out[i] = (st, mt)
    return out


def feed_files(folder, now) -> dict | None:
    """{file name: age s} of NinjaTrader's le_feed\\*.csv, None when there is no such folder."""
    if not folder:
        return None
    d = os.path.join(folder, "le_feed")
    try:
        return {e.name: max(0, int(now - e.stat().st_mtime)) for e in os.scandir(d) if e.name.lower().endswith(".csv")}
    except OSError:
        return None


def tick_file(folder, now) -> dict | None:
    """{"on": the recorder's enabled flag, "age": the newest le_ticks csv's age} or None (no folder)."""
    if not folder:
        return None
    d = os.path.join(folder, "le_ticks")
    if not os.path.isdir(d):
        return {"on": False, "age": None}
    ages = []
    try:
        for e in os.scandir(d):
            if e.name.lower().endswith(".csv"):
                ages.append(max(0, int(now - e.stat().st_mtime)))
    except OSError:
        pass
    return {"on": os.path.exists(os.path.join(d, "enabled.txt")), "age": min(ages) if ages else None}


def bars(root: str, folder) -> dict:
    """{"m1", "m5": the last bar OPEN times, "src"} from the chart's own files (tools/pc_report.bar_files / read_bar_tail)."""
    try:
        from tools import pc_report as _pr
        f = _pr.bar_files(root, folder if folder else "")
        m1 = _pr.read_bar_tail(f["m1"], 3) if f.get("m1") else []
        m5 = _pr.read_bar_tail(f["m5"], 3) if f.get("m5") else []
        return {"m1": m1[-1][0] if m1 else None, "m5": m5[-1][0] if m5 else None, "src": f.get("src")}
    except Exception:  # noqa: BLE001
        return {"m1": None, "m5": None, "src": None}


def os_load() -> dict:
    """{"cpu": %, "mem_mb": available MB} via psutil (requirements.txt), {} without it."""
    try:
        import psutil
        return {"cpu": float(psutil.cpu_percent(interval=0.5)), "mem_mb": int(psutil.virtual_memory().available // (1024 * 1024))}
    except Exception:  # noqa: BLE001
        return {}


def ping_server(port: int = PORT, timeout: float = 5.0):
    try:
        from ..hang_guard import ping
        return bool(ping(port, timeout))
    except Exception:  # noqa: BLE001
        return None


def collect(root: str = ROOT, now=None, env=None, folder=..., fns: dict | None = None) -> dict:
    """Everything one look reads, as plain values. fns: test doubles {"nt", "ping", "load", "net", "bars"}. Never raises."""
    from . import clock_drift, disk_free_gb, nt_folder, nt_process, version
    fns = fns or {}
    now = float(now or time.time())
    if folder is ...:
        folder = nt_folder(env)

    def safe(fn, default=None):
        try:
            return fn()
        except Exception:  # noqa: BLE001
            return default
    hb = _d(_read_json(os.path.join(root, "logs", "pc_hb", "heartbeat.json"), {}))
    legs = safe(lambda: read_legs(root, now), {"legs": [], "bad": ["?"], "n_files": 0})
    ids = [lg.get(k) for lg in legs["legs"] for k in ("entry_id", "stop_id", "target_id")]
    last = _d(_read_json(os.path.join(root, "data", "pc_report", "last.json"), {}))
    return {"t": now, "sess": session(now), "folder_ok": bool(folder),
            "srv": safe(fns.get("ping") or ping_server), "hb": hb,
            "nt": safe(fns.get("nt") or (lambda: nt_process(env))), "cn": safe(lambda: connections(folder)),
            "bars": safe(fns.get("bars") or (lambda: bars(root, folder)), {}), "feed": safe(lambda: feed_files(folder, now)),
            "ticks": safe(lambda: tick_file(folder, now)), "legs": legs,
            "ntpos": safe(lambda: read_nt_positions(folder, now)), "orders": safe(lambda: read_order_states(folder, ids)),
            "load": safe(fns.get("load") or os_load, {}), "disk": safe(lambda: disk_free_gb(root)),
            "clock": safe(lambda: clock_drift(root, now)), "version": safe(lambda: version(root)),
            "report_t": _num(last.get("status_t")), "post_fails": int(_num(last.get("post_fails")) or 0),
            "net": safe(fns.get("net") or (lambda: None))}


# ------------------------------------------------------------------------------------------------ pure: the beats
def beats(raw: dict, now=None) -> dict:
    """{subsystem: beat} from collect()'s raw readings. Pure."""
    raw = _d(raw)
    now = float(now if now is not None else raw.get("t") or time.time())
    sess = _d(raw.get("sess")) or session(now)
    open_ = bool(sess.get("open"))
    hb = _d(raw.get("hb"))
    poll = _d(_d(hb.get("health")).get("poll"))
    hb_t = _num(hb.get("t"))
    hb_age = (now - hb_t) if hb_t else None
    running = hb.get("running") if isinstance(hb.get("running"), bool) else None
    out = {}

    srv = raw.get("srv")
    out["python_proc"] = _beat(srv, "the bot server answers" if srv else "the bot server does not answer" if srv is False
                               else "cannot ask the bot server")

    pa = _num(poll.get("age_s"))
    if hb_age is None:
        out["main_loop"] = _beat(None, "no bot heartbeat file")
    elif running is False:
        out["main_loop"] = _beat(True, "the bot is stopped (no loop expected)", age=hb_age)
    else:
        loop_age = hb_age + (pa or 0)
        out["main_loop"] = _beat(loop_age <= LOOP_STALE_S, f"last poll {int(loop_age)} s ago", age=loop_age)

    nt = raw.get("nt")
    out["nt_proc"] = _beat(nt, "NinjaTrader runs" if nt else "NinjaTrader is closed" if nt is False else "cannot list processes")

    cn = raw.get("cn")
    if isinstance(cn, dict):
        up = int(cn.get("up") or 0)
        out["broker_conn"] = _beat(up > 0, f"{up} connection(s) CONNECTED, {int(cn.get('down') or 0)} DISCONNECTED", val=[up, int(cn.get("down") or 0)])
    else:
        out["broker_conn"] = _beat(False if nt is False else None, "NinjaTrader is closed" if nt is False else "no connection file")

    feed = raw.get("feed")
    if isinstance(feed, dict) and feed:
        newest = min(feed.values())
        out["data_conn"] = _beat(True if not open_ else newest <= FEED_WRITE_S,
                                 f"le_feed written {newest} s ago" + ("" if open_ else " (market closed)"), age=newest)
        out["data_files"] = _beat(True if not open_ else newest <= FEED_WRITE_S, f"{len(feed)} feed files", val=dict(sorted(feed.items())[:8]))
    else:
        out["data_conn"] = _beat(None if open_ else True, "no le_feed folder" if open_ else "market closed")
        out["data_files"] = _beat(None if open_ else True, "no le_feed files")

    tk = raw.get("ticks")
    if isinstance(tk, dict) and tk.get("on"):
        a = tk.get("age")
        out["last_tick"] = _beat(True if not open_ else (a is not None and a <= sess.get("stale", 600)),
                                 f"newest tick file {a} s old" if a is not None else "no tick file yet", age=a)
    else:
        out["last_tick"] = _beat(None, "tick recorder off")

    b = _d(raw.get("bars"))
    feed_hb = _d(_d(hb.get("health")).get("feed"))
    m1 = _num(b.get("m1")) or (_num(feed_hb.get("last_1m_t")) if hb_age is not None and hb_age < 300 else None)
    if not open_:
        out["last_bar"] = _beat(True, f"market closed ({sess.get('kind')})")
    else:
        a1 = bar_age(m1, 60, now, sess.get("open_t"))
        out["last_bar"] = _beat(None if a1 is None else a1 <= sess["stale"],
                                "no 1-minute bar known" if a1 is None else f"last 1-minute bar closed {a1} s ago", age=a1)

    lit, pm = _num(poll.get("lit_ms")), _num(poll.get("poll_ms"))
    if lit is None and pm is None:
        out["signal_latency"] = _beat(None, "no timed poll yet")
    else:
        v = lit if lit is not None else pm
        out["signal_latency"] = _beat(v <= LIT_BAD_MS, f"LIT decided {int(v)} ms after the poll start" + (" (slow)" if v > LIT_WARN_MS else ""),
                                      val={"lit_ms": None if lit is None else int(lit), "poll_ms": None if pm is None else int(pm)})

    legs = _d(raw.get("legs"))
    L = [lg for lg in legs.get("legs") or [] if isinstance(lg, dict)]
    open_legs = [lg for lg in L if lg.get("status") in OPEN_LEG]
    orders = raw.get("orders")
    # order_ack: entries NinjaTrader has not acknowledged
    sent = [lg for lg in open_legs if lg.get("status") == "entry_sent"]
    if not sent:
        out["order_ack"] = _beat(True, "no entry waiting for NinjaTrader")
    elif orders is None:
        out["order_ack"] = _beat(None, f"{len(sent)} entry(ies) sent; NinjaTrader's order files cannot be read")
    else:
        late = []
        for lg in sent:
            s_at = _num(lg.get("sent_at")) or now
            if lg.get("entry_id") not in orders and now - s_at > ACK_LATE_S:
                late.append(int(now - s_at))
        lat = [int(orders[lg["entry_id"]][1] - (_num(lg.get("sent_at")) or orders[lg["entry_id"]][1]))
               for lg in sent if lg.get("entry_id") in orders]
        out["order_ack"] = _beat(not late, (f"an entry unacknowledged for {max(late)} s" if late else "entries acknowledged"),
                                 val={"ack_s": max(lat) if lat else None})
    # position_sync
    ntpos = raw.get("ntpos")
    bot_open = [lg for lg in open_legs if not (lg.get("status") == "entry_sent" and now - (_num(lg.get("sent_at")) or now) <= SYNC_GRACE_S)]
    if legs.get("bad"):
        out["position_sync"] = _beat(None, f"bot state unreadable: {', '.join(legs['bad'])[:80]}")
    elif ntpos is None:
        out["position_sync"] = _beat(None if (bot_open or open_legs) else True,
                                     "NinjaTrader's position files cannot be read" + ("" if (bot_open or open_legs) else " (the bot is flat)"))
    else:
        nt_open = ntpos.get("open") or []
        bq = sum(int(_num(lg.get("filled")) or _num(lg.get("qty")) or 0) for lg in bot_open)
        nq = sum(q for _n, _s, q in nt_open)
        if bool(bot_open) == bool(nt_open) and (not bot_open or bq == nq or bq == 0):
            out["position_sync"] = _beat(True, "bot and NinjaTrader agree: " + ("flat" if not bot_open else f"{nq} open"),
                                         val=[bq, nq])
        else:
            out["position_sync"] = _beat(False, f"bot shows {bq} open ({len(bot_open)} legs), NinjaTrader shows {nq}", val=[bq, nq])
    # protection
    if not open_legs and not (isinstance(ntpos, dict) and ntpos.get("open")):
        out["protection"] = _beat(True, "flat: nothing to protect")
    else:
        bad, unk = [], []
        for lg in open_legs:
            st = lg.get("status")
            fresh = now - (_num(lg.get("fill_mtime")) or _num(lg.get("sent_at")) or 0) <= PROT_GRACE_S
            if st == "unprotected":
                bad.append("a filled leg has no stop / target")
            elif st == "protected":
                if orders is None:
                    unk.append("order files unreadable")
                    continue
                for k in ("stop_id", "target_id"):
                    s = (orders.get(lg.get(k)) or ("", 0))[0]
                    if s not in LIVE_ORDER_STATES and not fresh:
                        bad.append(f"its {k[:-3]} is {s or 'missing'} at NinjaTrader")
            elif st in ("entry_sent", "pending") and fresh:
                continue
        if not open_legs:                                  # NinjaTrader shows a position the bot has no legs for
            unk.append("NinjaTrader shows a position the bot has no stop / target record for")
        out["protection"] = _beat(False if bad else None if unk else True,
                                  ("; ".join(bad) or "; ".join(unk) or "every open leg has a live stop and target")[:160])

    ld = _d(raw.get("load"))
    cpu, mem = _num(ld.get("cpu")), _num(ld.get("mem_mb"))
    out["cpu"] = _beat(None if cpu is None else cpu < CPU_BAD, "no psutil" if cpu is None else f"CPU {cpu:.0f}%", val=cpu)
    out["memory"] = _beat(None if mem is None else mem >= MEM_BAD_MB, "no psutil" if mem is None else f"{int(mem)} MB free", val=mem)
    dk = _num(raw.get("disk"))
    out["disk"] = _beat(None if dk is None else dk >= DISK_BAD_GB, "disk unknown" if dk is None else f"{dk:.1f} GB free", val=dk)
    net = raw.get("net")
    if isinstance(net, dict) and net.get("cls"):
        out["network"] = _beat(net["cls"] == "ok", f"network {net['cls']}", age=(now - net["t"]) if _num(net.get("t")) else None)
    else:
        out["network"] = _beat(None, "not probed")
    ck = _num(raw.get("clock"))
    out["clock"] = _beat(None if ck is None else abs(ck) <= CLOCK_BAD_S, "clock unknown" if ck is None else f"clock {ck:+.1f} s", val=ck)
    v = raw.get("version")
    out["version"] = _beat(True if v else None, f"running {v}" if v else "version unknown", val=v)
    rt = _num(raw.get("report_t"))
    if rt is None:
        out["reporting"] = _beat(None, "no status post yet")
    else:
        ra = now - rt
        out["reporting"] = _beat(ra <= REPORT_LATE_S and int(raw.get("post_fails") or 0) < 2,
                                 f"last good status post {int(ra // 60)} min ago" + (f", {raw['post_fails']} failed since" if raw.get("post_fails") else ""),
                                 age=ra)
    return out


def bad_list(b: dict) -> list:
    return [k for k in SUBSYSTEMS if _d(b.get(k)).get("ok") is False]
