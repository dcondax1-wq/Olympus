"""Two memories. The ledger (committed, append-only, hash-chained) is the truth: every signal, paper fill and settlement, in order.
The sqlite store (local, throw-away) only caches API answers and keeps raw quotes for research on this machine."""
from __future__ import annotations

import glob
import hashlib
import json
import os
import sqlite3
import time

from . import config


def _canon(row) -> str:
    return json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def row_hash(row) -> str:
    return hashlib.sha256(_canon({k: v for k, v in row.items() if k != "hash"}).encode()).hexdigest()


class LedgerBroken(Exception):
    pass


class Ledger:
    """signals-YYYY-MM.jsonl files. Each row holds the hash of the row before it, across months. Rows are only ever added."""

    def __init__(self, folder=None):
        self.dir = folder or config.LEDGER_DIR
        self.rows = self._read()
        self.verify()

    def _read(self):
        out = []
        for p in sorted(glob.glob(os.path.join(self.dir, "signals-*.jsonl"))):
            with open(p, encoding="utf-8") as fh:
                for i, ln in enumerate(fh, 1):
                    if ln.strip():
                        try:
                            out.append(json.loads(ln))
                        except ValueError as e:
                            raise LedgerBroken(f"{os.path.basename(p)} line {i} is not readable") from e
        return out

    def verify(self) -> int:
        prev = ""
        for i, r in enumerate(self.rows):
            if r.get("i") != i or r.get("prev") != prev or r.get("hash") != row_hash(r):
                raise LedgerBroken(f"row {i} was changed, removed or added out of order")
            prev = r["hash"]
        return len(self.rows)

    def add(self, kind, at, **data) -> dict:
        """`at` = ISO time in UTC."""
        row = {"i": len(self.rows), "at": at, "kind": kind, **data, "prev": self.rows[-1]["hash"] if self.rows else ""}
        row = json.loads(_canon(row))                       # what is hashed is exactly what is read back
        row["hash"] = row_hash(row)
        os.makedirs(self.dir, exist_ok=True)
        # never write into a month older than the last row's: file order must stay row order
        month = max(at[:7], self.rows[-1]["at"][:7] if self.rows else "")
        with open(os.path.join(self.dir, f"signals-{month}.jsonl"), "a", encoding="utf-8", newline="\n") as fh:
            fh.write(_canon(row) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        self.rows.append(row)
        return row

    def kind(self, *kinds):
        return [r for r in self.rows if r["kind"] in kinds]


class Store:
    """Small cache + raw quote history. Safe to delete at any time."""

    def __init__(self, path=None):
        if path is None:
            os.makedirs(config.STORE_DIR, exist_ok=True)
            path = os.path.join(config.STORE_DIR, "kalshilab.sqlite")
        self.db = sqlite3.connect(path)
        self.db.executescript("""
            create table if not exists kv(k text primary key, at real, v text);
            create table if not exists quotes(at real, ticker text, yb real, ya real, yb_n real, ya_n real, vol real, oi real);
            create index if not exists quotes_t on quotes(ticker, at);
            create table if not exists books(at real, ticker text, raw text);
            create index if not exists books_t on books(ticker, at);""")

    def put(self, key, value, at=None):
        self.db.execute("insert or replace into kv values(?,?,?)", (key, time.time() if at is None else at, json.dumps(value)))
        self.db.commit()

    def get(self, key, max_age_s=None, default=None):
        r = self.db.execute("select at, v from kv where k=?", (key,)).fetchone()
        if not r or (max_age_s is not None and time.time() - r[0] > max_age_s):
            return default
        return json.loads(r[1])

    def add_quotes(self, rows):
        self.db.executemany("insert into quotes values(?,?,?,?,?,?,?,?)", rows)
        self.db.commit()

    def add_books(self, books, at):
        self.db.executemany("insert into books values(?,?,?)", [(at, t, json.dumps(b)) for t, b in books.items()])
        self.db.commit()

    def trim(self, days=7):
        for t in ("quotes", "books"):
            self.db.execute(f"delete from {t} where at < ?", (time.time() - days * 86400,))
        self.db.commit()

    def close(self):
        self.db.close()
