"""HERMES durable journal: every order record is appended (one JSON line, flushed + fsynced) BEFORE the action it describes,
so a crash at any point leaves a record that says what may have happened. Restart = replay the file (last line per order id
wins). The file is compacted (snapshot written to a temp file, fsynced, os.replace on the same volume) when it grows.

Records are plain dicts (OrderRecord.to_dict). The journal also keeps the signals already used ("sig" lines): one entry per
signal per account for ever (the 30 most recent days are kept on compaction), so a restart can never send a signal twice.
"""
from __future__ import annotations

import json
import os
import time

COMPACT_LINES = 2000
KEEP_SIG_S = 30 * 86400


def _fsync_dir(path: str):
    if os.name == "nt":
        return                                     # Windows: no directory fsync; NTFS journals the rename
    try:
        fd = os.open(os.path.dirname(path) or ".", os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:
        pass


class Journal:
    def __init__(self, path: str, fsync: bool = True):
        self.path = path
        self.fsync = fsync
        self.orders: dict = {}                     # order_id -> dict
        self.signals: dict = {}                    # signal_id -> {"t", "state": "used" | "free"}
        self.lines = 0
        self.bad_lines = 0
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self._load()

    # ------------------------------------------------------------------ read
    def _load(self):
        try:
            with open(self.path, "rb") as fh:
                raw = fh.read()
        except OSError:
            return
        for ln in raw.split(b"\n"):
            if not ln.strip():
                continue
            try:
                rec = json.loads(ln.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                self.bad_lines += 1                # a torn last line (power cut mid-append): ignored, counted
                continue
            self._apply(rec)
            self.lines += 1

    def _apply(self, rec: dict):
        op = rec.get("op")
        if op == "put" and isinstance(rec.get("rec"), dict) and rec["rec"].get("order_id"):
            self.orders[rec["rec"]["order_id"]] = rec["rec"]
        elif op == "sig" and rec.get("signal_id"):
            self.signals[rec["signal_id"]] = {"t": rec.get("t"), "state": rec.get("state", "used")}

    # ------------------------------------------------------------------ write
    def _append(self, rec: dict):
        data = (json.dumps(rec, separators=(",", ":"), sort_keys=True) + "\n").encode("utf-8")
        new = not os.path.exists(self.path)
        with open(self.path, "ab") as fh:
            fh.write(data)
            fh.flush()
            if self.fsync:
                os.fsync(fh.fileno())
        if new and self.fsync:
            _fsync_dir(self.path)
        self._apply(rec)
        self.lines += 1
        if self.lines > COMPACT_LINES:
            self.compact()

    def put(self, order: dict):
        self._append({"op": "put", "rec": dict(order), "t": time.time()})

    def use_signal(self, signal_id: str, t: float | None = None):
        self._append({"op": "sig", "signal_id": signal_id, "state": "used", "t": t if t is not None else time.time()})

    def free_signal(self, signal_id: str, t: float | None = None):
        """Only on PROOF the signal never traded (every order of it withdrawn unread / rejected with no fill)."""
        self._append({"op": "sig", "signal_id": signal_id, "state": "free", "t": t if t is not None else time.time()})

    def signal_used(self, signal_id: str) -> bool:
        s = self.signals.get(signal_id)
        return bool(s and s.get("state") == "used")

    def compact(self, now: float | None = None):
        now = time.time() if now is None else now
        tmp = self.path + ".tmp"
        lines = [{"op": "put", "rec": o} for o in self.orders.values()
                 if o.get("state") not in ("CANCELLED", "REJECTED", "RECONCILED") or now - float(o.get("updated") or now) < 3 * 86400]
        lines += [{"op": "sig", "signal_id": k, "state": v.get("state"), "t": v.get("t")} for k, v in self.signals.items()
                  if now - float(v.get("t") or now) < KEEP_SIG_S]
        with open(tmp, "wb") as fh:
            for rec in lines:
                fh.write((json.dumps(rec, separators=(",", ":"), sort_keys=True) + "\n").encode("utf-8"))
            fh.flush()
            if self.fsync:
                os.fsync(fh.fileno())
        os.replace(tmp, self.path)                  # same folder = same volume: atomic
        _fsync_dir(self.path)
        keep = {r["rec"]["order_id"] for r in lines if r["op"] == "put"}
        self.orders = {k: v for k, v in self.orders.items() if k in keep}
        self.signals = {r["signal_id"]: {"t": r["t"], "state": r["state"]} for r in lines if r["op"] == "sig"}
        self.lines = len(lines)
