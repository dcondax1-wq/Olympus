"""ARGUS v2 INCIDENTS: one shared, append-only incident record for every reliability lane (night-1215, lead's ASCENDANCY s.4-5).

ARGUS (engine/argus/watchdog.py), the self-heal tiers, the net watch and the hang guard / dead-man all write the SAME line
shape to logs/argus/incidents.jsonl (gitignored), one JSON object per line, never rewritten in place:

  {"v": 1, "id", "t_fail", "t_detect", "subsystem", "what", "detected_by", "state_before", "state_after", "tier",
   "actions": [{"t", "do", "ok", "note"}], "result": "verified_ok" | "failed" | "escalated" | "open",
   "verified_by", "data_lost", "opportunity_missed", "positions_affected", "human_needed", "logs": [paths], "t_end"}

An incident that is still being worked is written with result "open"; when it ends, write_incident() is called again with the
SAME id and the final result: readers (latest(), read()) keep the LAST line per id, so the file stays append-only.
Rules the writer enforces (a bad field is fixed, never fatal): result in RESULTS (else "open"), subsystem in SUBSYSTEMS (else
"other"), tier 0-4 (0 = observe, 1 = retry / reconnect, 2 = restart a piece, 3 = restart the server / NinjaTrader, 4 = human),
text masked (engine/deadman.mask: no folder, user / PC name, e-mail, digit runs of 5+), lists capped, one line <= MAX_LINE bytes.
"verified_ok" needs "verified_by" (who / which check proved it): without it the result is stored as "failed" with a note, so
nobody can mark an incident fixed without saying how it was proven.

  from engine.argus.incidents import write_incident, new_id, read, latest, open_incidents, summary
  python -X utf8 -m engine.argus.incidents [--n 20] [--open]

Never raises into a caller. Tests: tests/test_argus2.py.
"""
from __future__ import annotations

import json
import os
import secrets
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REL = os.path.join("logs", "argus", "incidents.jsonl")
SCHEMA_V = 1
RESULTS = ("verified_ok", "failed", "escalated", "open")
SUBSYSTEMS = ("python_proc", "main_loop", "nt_proc", "broker_conn", "data_conn", "last_tick", "last_bar", "data_files",
              "signal_latency", "order_ack", "position_sync", "protection", "cpu", "memory", "disk", "network", "clock",
              "version", "reporting", "watchdog", "other")
FIELDS = ("v", "id", "t_fail", "t_detect", "subsystem", "what", "detected_by", "state_before", "state_after", "tier", "actions",
          "result", "verified_by", "data_lost", "opportunity_missed", "positions_affected", "human_needed", "logs", "t_end")
MAX_LINE = 4000
MAX_ACTIONS = 20
KEEP_BYTES = 2_000_000                 # past this the file is trimmed to its newest half (lines whole, newest kept)
_LOCK = threading.Lock()


def _mask(s) -> str:
    try:
        from ..deadman import mask
        return mask(s)
    except Exception:  # noqa: BLE001
        return " ".join(str(s or "").split())


def _num(x):
    try:
        v = float(x)
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def new_id(subsystem: str = "other", t=None) -> str:
    """'<subsystem>-<unix>-<4 hex>': sortable by time, unique enough for one PC."""
    return f"{str(subsystem or 'other')[:20]}-{int(t or time.time())}-{secrets.token_hex(2)}"


def normalize(rec: dict, now=None) -> dict:
    """The record in the shared shape (pure). Unknown keys are dropped; every FIELDS key is present."""
    now = float(now or time.time())
    r = dict(rec or {})
    sub = r.get("subsystem") if r.get("subsystem") in SUBSYSTEMS else "other"
    res = r.get("result") if r.get("result") in RESULTS else "open"
    note = None
    if res == "verified_ok" and not str(r.get("verified_by") or "").strip():
        res, note = "failed", "marked verified_ok without verified_by: stored as failed"
    t_detect = _num(r.get("t_detect")) or now
    t_fail = _num(r.get("t_fail")) or t_detect
    acts = []
    for a in (r.get("actions") or [])[-MAX_ACTIONS:]:
        if isinstance(a, dict):
            acts.append({"t": int(_num(a.get("t")) or now), "do": _mask(a.get("do"))[:80],
                         **({"ok": bool(a["ok"])} if a.get("ok") is not None else {}),
                         **({"note": _mask(a.get("note"))[:160]} if a.get("note") else {})})
        elif a:
            acts.append({"t": int(now), "do": _mask(a)[:80]})
    if note:
        acts.append({"t": int(now), "do": "schema", "note": note})
    try:
        tier = max(0, min(4, int(r.get("tier") or 0)))
    except (TypeError, ValueError):
        tier = 0
    pos = r.get("positions_affected")
    if isinstance(pos, (list, tuple)):
        pos = [_mask(x)[:40] for x in pos][:10]
    elif pos is not None and not isinstance(pos, (bool, int)):
        pos = _mask(pos)[:80]
    out = {"v": SCHEMA_V, "id": str(r.get("id") or new_id(sub, t_detect))[:60], "t_fail": int(t_fail), "t_detect": int(t_detect),
           "subsystem": sub, "what": _mask(r.get("what"))[:240], "detected_by": _mask(r.get("detected_by") or "?")[:40],
           "state_before": str(r.get("state_before") or "")[:40] or None, "state_after": str(r.get("state_after") or "")[:40] or None,
           "tier": tier, "actions": acts, "result": res, "verified_by": _mask(r.get("verified_by"))[:80] or None,
           "data_lost": r.get("data_lost") if isinstance(r.get("data_lost"), (bool, type(None))) else _mask(r.get("data_lost"))[:120],
           "opportunity_missed": r.get("opportunity_missed") if isinstance(r.get("opportunity_missed"), (bool, type(None)))
           else _mask(r.get("opportunity_missed"))[:120],
           "positions_affected": pos, "human_needed": bool(r.get("human_needed")),
           "logs": [_mask(x)[:120] for x in (r.get("logs") or []) if x][:8],
           "t_end": int(_num(r.get("t_end")) or now) if res != "open" else None}
    return out


def path(root: str = ROOT) -> str:
    return os.path.join(root, REL)


def write_incident(rec: dict, root: str = ROOT, now=None) -> dict | None:
    """Append one record (normalized). The same id again = its update (readers keep the last line per id). -> the stored record,
    None when the file cannot be written. Never raises."""
    try:
        out = normalize(rec, now)
        line = json.dumps(out, separators=(",", ":"), default=str)
        if len(line.encode("utf-8")) > MAX_LINE:
            out["actions"] = out["actions"][-3:]
            out["what"] = out["what"][:120]
            line = json.dumps(out, separators=(",", ":"), default=str)[:MAX_LINE]
            json.loads(line)                      # still one valid object (else the except below drops it)
        p = path(root)
        with _LOCK:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
            _trim(p)
        return out
    except Exception:  # noqa: BLE001
        return None


def _trim(p: str) -> None:
    try:
        if os.path.getsize(p) <= KEEP_BYTES:
            return
        with open(p, encoding="utf-8") as fh:
            lines = fh.readlines()
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.writelines(lines[len(lines) // 2:])
        from ..fsutil import replace as _fs_replace
        _fs_replace(tmp, p)
    except Exception:  # noqa: BLE001
        pass


def read(root: str = ROOT, n: int = 200) -> list:
    """The last n raw lines (oldest first), schema lines only (v present). Never raises."""
    out = []
    try:
        with open(path(root), encoding="utf-8") as fh:
            for ln in fh.readlines()[-max(1, int(n)):]:
                try:
                    d = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(d, dict) and d.get("v") and d.get("id"):
                    out.append(d)
    except OSError:
        pass
    return out


def latest(root: str = ROOT, n: int = 500) -> list:
    """One record per id (its last line), newest t_detect last."""
    by = {}
    for d in read(root, n):
        by[d["id"]] = d
    return sorted(by.values(), key=lambda d: (d.get("t_detect") or 0, d["id"]))


def open_incidents(root: str = ROOT, subsystem: str | None = None) -> list:
    return [d for d in latest(root) if d.get("result") == "open" and (subsystem is None or d.get("subsystem") == subsystem)]


def update(inc_id: str, root: str = ROOT, now=None, **changes) -> dict | None:
    """The last record of inc_id with changes applied (actions are APPENDED), written as a new line. None when unknown."""
    cur = next((d for d in reversed(latest(root)) if d.get("id") == inc_id), None)
    if not cur:
        return None
    new = dict(cur)
    acts = list(cur.get("actions") or []) + list(changes.pop("actions", None) or [])
    new.update(changes)
    new["actions"] = acts
    return write_incident(new, root, now)


def summary(root: str = ROOT, since=None, now=None) -> dict:
    """{n, open, by_subsystem, by_result, human, mttr_s (median detect -> end of the closed ones)} since t (default 24 h)."""
    now = float(now or time.time())
    since = float(since if since is not None else now - 86400)
    rows = [d for d in latest(root, 5000) if (d.get("t_detect") or 0) >= since]
    by_s, by_r, ttr = {}, {}, []
    for d in rows:
        by_s[d["subsystem"]] = by_s.get(d["subsystem"], 0) + 1
        by_r[d["result"]] = by_r.get(d["result"], 0) + 1
        if d.get("t_end") and d.get("t_detect"):
            ttr.append(d["t_end"] - d["t_detect"])
    ttr.sort()
    return {"n": len(rows), "open": by_r.get("open", 0), "by_subsystem": by_s, "by_result": by_r,
            "human": sum(1 for d in rows if d.get("human_needed")), "mttr_s": ttr[len(ttr) // 2] if ttr else None}


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="ARGUS incidents (logs/argus/incidents.jsonl)")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--open", action="store_true")
    a = ap.parse_args(argv)
    rows = open_incidents() if a.open else latest()[-a.n:]
    for d in rows:
        print(json.dumps(d, separators=(",", ":")))
    print(json.dumps(summary()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
