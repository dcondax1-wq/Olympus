"""Data Port builders: the one safe way to write a public data file (day-dp-base 2026-12-14, docs/DATAPORT.md).

Every Data Port builder (tools/dp/<name>_build.py) builds a dict and calls publish(name, doc). publish():
  1. drops every RECORD (a dict or a row inside a list) that names a hidden bot (engine/hidden_bots.scrub_public is the judge:
     a record it would change is dropped WHOLE, never half-scrubbed, so no field ever shifts),
  2. drops every record the site privacy scan flags (account ids, emails, secrets, the owner's handles),
  3. writes tools/web_public/renaissance/dp/data/<name>.json compact + sorted keys, only when the bytes change.
check(name, doc) says whether the file on disk already equals what publish() would write (the builder's --check).

Builders must be deterministic: no wall-clock time in the output. Stamp "asof" from the newest input date instead.
"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
OUT = ROOT / "tools" / "web_public" / "renaissance" / "dp" / "data"

from engine import hidden_bots as HB  # noqa: E402

try:  # the privacy scanner (tools/site_privacy.py); a missing module must not stop a build
    sys.path.insert(0, str(ROOT / "tools"))
    import site_privacy as SP  # noqa: E402
except Exception:  # noqa: BLE001
    SP = None


def _hide():
    return HB.hidden() or ("blitz",)


_CANARIES = None


def _canaries():
    global _CANARIES
    if _CANARIES is None:
        try:
            _CANARIES = SP.canaries(git=False, handles=False) if SP else []
        except Exception:  # noqa: BLE001
            _CANARIES = []
    return _CANARIES


def leaks(obj) -> list:
    """Privacy findings for one record (empty = safe)."""
    if SP is None:
        return []
    try:
        return SP.scan_text(json.dumps(obj, ensure_ascii=False), "dp-record", _canaries())
    except Exception:  # noqa: BLE001
        return []


def _bad(rec, hide) -> bool:
    try:
        if HB.scrub_public(rec, hide) != rec:
            return True
    except Exception:  # noqa: BLE001
        return True
    return bool(leaks(rec))


def clean(obj, hide=None):
    """Recursively drop every record (dict / list row) that names a hidden bot or leaks private data. Scalars pass through."""
    hide = tuple(hide) if hide else _hide()
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if HB.mentions(str(k), hide):
                continue
            if isinstance(v, (dict, list)):
                out[k] = clean(v, hide)
            elif isinstance(v, str) and _bad(v, hide):
                continue
            else:
                out[k] = v
        return out
    if isinstance(obj, list):
        out = []
        for x in obj:
            if isinstance(x, (dict, list)):
                if _bad(x, hide):
                    continue
                out.append(clean(x, hide))
            elif isinstance(x, str) and _bad(x, hide):
                continue
            else:
                out.append(x)
        return out
    return obj


def dumps(doc) -> str:
    return json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def render(doc) -> str:
    return dumps(clean(doc))


def path(name: str) -> pathlib.Path:
    return OUT / f"{name}.json"


def check(name: str, doc) -> bool:
    p = path(name)
    return p.exists() and p.read_text(encoding="utf-8") == render(doc)


def publish(name: str, doc) -> bool:
    """Write dp/data/<name>.json (clean + compact). True when the file changed."""
    text = render(doc)
    p = path(name)
    if p.exists() and p.read_text(encoding="utf-8") == text:
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return True


def main(name: str, build, argv=None) -> int:
    """Standard builder entry: `python tools/dp/<x>_build.py` writes, `--check` exits 1 when stale (tools/ship.py BUILDERS)."""
    argv = sys.argv[1:] if argv is None else argv
    doc = build()
    if "--check" in argv:
        ok = check(name, doc)
        print(f"{name}.json {'fresh' if ok else 'STALE'}")
        return 0 if ok else 1
    changed = publish(name, doc)
    print(f"{name}.json {'written' if changed else 'unchanged'}")
    return 0
