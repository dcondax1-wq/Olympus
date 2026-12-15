"""The exporter's bar event journal: parser + sequence / duplicate tracker (pure, stdlib only).

Line format (ninjatrader/LE_Feed.cs ChronosJournal, header "#chronos v1 ..."):
    seq,run,kind,root,tf,bar_open,o,h,l,c,v,tick_exch_ms,tick_recv_ms,detect_ms,write_ms,note
kind  bar   a live closed bar, written to <ROOT>_<tf>m.csv BEFORE this line (a reader of the line finds the bar there)
      hist  a history (re)write of root/tf (start, re-subscribe, the chart taking its files back): bar_open = newest bar
      hb    the add-on's 15 s heartbeat (note connected=0|1;insts=N;problems=N)
      start the writer started (note build=<LE_BUILD>)
seq counts 1, 2, 3 ... per run (one run = one writer start; one file per run and UTC day): a missing number is a lost line.
"""
from __future__ import annotations

FIELDS = ("seq", "run", "kind", "root", "tf", "bar_open", "o", "h", "l", "c", "v", "tick_exch_ms", "tick_recv_ms",
          "detect_ms", "write_ms", "note")
INTS = ("seq", "tf", "bar_open", "tick_exch_ms", "tick_recv_ms", "detect_ms", "write_ms")
FLOATS = ("o", "h", "l", "c", "v")
KINDS = ("bar", "hist", "hb", "start")


def parse_line(line: str) -> dict | None:
    """One journal line -> dict (ints / floats / None for empty), None for the header, a blank or a malformed line."""
    line = line.strip("\r\n")
    if not line or line.startswith("#"):
        return None
    parts = line.split(",")
    if len(parts) != len(FIELDS):
        return None
    ev = dict(zip(FIELDS, parts))
    try:
        for k in INTS:
            ev[k] = int(ev[k]) if ev[k] != "" else None
        for k in FLOATS:
            ev[k] = float(ev[k]) if ev[k] != "" else None
    except ValueError:
        return None
    if ev["seq"] is None or ev["kind"] not in KINDS or not ev["run"]:
        return None
    if ev["kind"] == "bar" and (ev["bar_open"] is None or not ev["tf"] or ev["c"] is None):
        return None
    return ev


def bar_close_ms(ev: dict) -> int | None:
    """The bar's close (= the boundary it completed at), unix ms."""
    if ev.get("bar_open") is None or not ev.get("tf"):
        return None
    return (int(ev["bar_open"]) + 60 * int(ev["tf"])) * 1000


def note_map(ev: dict) -> dict:
    out = {}
    for part in str(ev.get("note") or "").split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


class Tracker:
    """Sequence gaps per run, duplicate bars across every writer (root, tf, bar_open), revisions (same bar, other prices).

    add(ev) annotates ev in place: ev["gap"] = [missing seq numbers before this one] (lost lines, identifiable),
    ev["dup"] = True for a bar already delivered (never processed twice), ev["rev"] = True when that duplicate's prices
    differ (NinjaTrader corrected a bar)."""

    KEEP_S = 3 * 86400

    def __init__(self):
        self.last_seq: dict = {}           # run -> highest seq seen
        self.bars: dict = {}               # (root, tf, bar_open) -> (o, h, l, c, v)
        self.gaps: list = []               # (run, [missing seq])
        self.n = {"lines": 0, "bars": 0, "dups": 0, "revs": 0, "lost": 0, "out_of_order": 0}

    def add(self, ev: dict) -> dict:
        self.n["lines"] += 1
        run, seq = ev["run"], int(ev["seq"])
        last = self.last_seq.get(run)
        gap = []
        if last is None:
            if seq > 1:
                gap = list(range(1, seq))
        elif seq > last + 1:
            gap = list(range(last + 1, seq))
        elif seq <= last:
            self.n["out_of_order"] += 1     # a repeated / reordered line: seq already seen
        ev["old"] = last is not None and seq <= last
        if seq > (last or 0):
            self.last_seq[run] = seq
        if gap:
            self.gaps.append((run, gap))
            self.n["lost"] += len(gap)
        ev["gap"] = gap
        ev["dup"] = False
        ev["rev"] = False
        if ev["kind"] == "bar":
            key = (ev["root"], int(ev["tf"]), int(ev["bar_open"]))
            px = tuple(ev[k] for k in FLOATS)
            old = self.bars.get(key)
            if old is not None:
                ev["dup"] = True
                ev["rev"] = old != px
                self.n["dups"] += 1
                self.n["revs"] += int(ev["rev"])
            else:
                self.n["bars"] += 1
            self.bars[key] = px
            if len(self.bars) > 20000:
                self._prune(int(ev["bar_open"]))
        return ev

    def _prune(self, newest: int):
        cut = newest - self.KEEP_S
        self.bars = {k: v for k, v in self.bars.items() if k[2] >= cut}
