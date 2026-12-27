"""Append-only ledger of SIMULATED trades. Every line carries the hash of the line before it, so a changed, moved or missing line shows up in check()."""
from __future__ import annotations

import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FIRST = "0" * 64


class Broken(Exception):
    pass


def digest(row):
    r = {k: v for k, v in row.items() if k != "hash"}
    return hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


class Ledger:
    def __init__(self, path):
        self.path, self.torn = path, None
        self.rows = self._read()

    @property
    def head(self):
        return self.rows[-1]["hash"] if self.rows else FIRST

    def _read(self):
        if not os.path.exists(self.path):
            return []
        with open(self.path, "rb") as f:
            raw = f.read()
        if raw and not raw.endswith(b"\n"):          # the machine stopped in the middle of a line: that half line never counted
            cut = raw.rfind(b"\n") + 1
            self.torn, raw = raw[cut:], raw[:cut]
        rows, prev = [], FIRST
        for i, x in enumerate(raw.decode("utf-8").splitlines()):
            try:
                r = json.loads(x)
                good = r["n"] == i and r["prev"] == prev and r["hash"] == digest(r) and r["simulated"] is True
            except (ValueError, KeyError, TypeError):
                good = False
            if not good:
                raise Broken("%s: line %d was changed, moved or lost" % (os.path.basename(self.path), i + 1))
            rows.append(r)
            prev = r["hash"]
        return rows

    def add(self, ev, at, **kw):
        if self.torn is not None:                    # cut the half line off and say so in the ledger
            half, self.torn = self.torn, None
            with open(self.path, "r+b") as f:
                f.truncate(os.path.getsize(self.path) - len(half))
            self.add("torn", at, note="a half-written last line was cut off", lost=hashlib.sha256(half).hexdigest())
        row = {"n": len(self.rows), "simulated": True, "ev": ev, "at": int(at), **kw, "prev": self.head}
        row = json.loads(json.dumps(row, allow_nan=False))
        row["hash"] = digest(row)
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "ab") as f:
            f.write(json.dumps(row, separators=(",", ":"), ensure_ascii=True).encode() + b"\n")
            f.flush()
            os.fsync(f.fileno())
        self.rows.append(row)
        return row


def check(path, head=None, lines=None):
    """(ok, words). With the head and line count saved by the last run it also sees lines cut off the end."""
    try:
        led = Ledger(path)
    except Broken as e:
        return False, str(e)
    if lines is not None and (len(led.rows) < lines or (lines and led.rows[lines - 1]["hash"] != head)):
        return False, "%s: the last run had %d lines ending in another hash" % (os.path.basename(path), lines)
    return True, "%d lines, unbroken" % len(led.rows)
