"""Add lines to the store, checked against schema.py. A pool is written once and never removed."""
from __future__ import annotations

import json
import os
import threading
import time

from memelab import loader, schema

_lock, _known = threading.RLock(), {}


def sig(x, n=6):
    """Fewer digits, smaller files: 6 significant figures is far finer than any fill."""
    return None if x is None else float("%.*g" % (n, float(x)))


def _add(path, rows):
    if rows:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8", newline="\n") as f:
            f.write("".join(json.dumps(r, separators=(",", ":"), ensure_ascii=False) + "\n" for r in rows))


def known():
    r = loader.root()
    if r not in _known:
        _known[r] = {p["id"] for p in loader.pools()}
    return _known[r]


def add_pools(rows):
    with _lock:
        have, new = known(), []
        for r in rows:
            bad = schema.check(r, schema.POOL)
            if bad:
                raise ValueError("%s: %s" % (r.get("id"), bad))
            if r["id"] not in have:
                have.add(r["id"])
                new.append(r)
        _add(os.path.join(loader.root(), "pools.jsonl"), new)
        return new


def add_snaps(rows):
    with _lock:
        have, days = known(), {}
        for r in rows:
            bad = schema.check(r, schema.SNAP)
            if bad:
                raise ValueError("%s: %s" % (r.get("id"), bad))
            if r["id"] not in have:                        # another collector may have met it a moment ago: read the file again before saying no
                have.update(p["id"] for p in loader.pools())
            if r["id"] not in have:
                raise ValueError("a look at a pool nobody wrote down: " + r["id"])
            days.setdefault(time.strftime("%Y-%m-%d", time.gmtime(r["t"])), []).append(r)
        for d, rs in days.items():
            _add(os.path.join(loader.root(), "snaps", d + ".jsonl"), rs)
        return len(rows)


def pool(chain, address, token, symbol, dex, created, first_seen, how, source):
    return dict(id=chain + ":" + address, chain=chain, address=address, token=token, symbol=None if symbol is None else str(symbol)[:24], dex=dex,
                created=created, first_seen=int(first_seen), how=how, source=source)


def snap(pid, t, found, price=None, liq=None, fdv=None, vol_h1=None, vol_h24=None, buys_h1=None, sells_h1=None, source=""):
    return dict(id=pid, t=int(t), found=bool(found), price=sig(price), liq=sig(liq), fdv=sig(fdv), vol_h1=sig(vol_h1), vol_h24=sig(vol_h24),
                buys_h1=buys_h1, sells_h1=sells_h1, source=source)


def note_source(name, url, ok, note):
    p = os.path.join(loader.root(), "sources.json")
    with _lock:
        d = loader.sources()
        d[name] = dict(url=url, ok=bool(ok), at=int(time.time()), note=note)
        os.makedirs(loader.root(), exist_ok=True)
        with open(p + ".tmp", "w", encoding="utf-8", newline="\n") as f:
            json.dump(d, f, indent=1, sort_keys=True, ensure_ascii=False)
        os.replace(p + ".tmp", p)
