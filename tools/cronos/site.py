"""CRONOS in the site build (tools/build_web_dashboard.py, every publish): fresh research data in, honest cards out.

  1. pull   the `cronos` branch (fates/, odeon/, tree/, prometheus/, cronos/status.json), the `datacity` branch (city.json,
            jarvis.json) and the `kalshicity` branch (edges.json, learning_log.json, hypotheses.json, jarvis.json; its ledger.json stays there) into the site, app by app, all of an app's files or none, and only when the branch's card is newer
            than the page's own copy (tools/web_public/<app>/). Branches are read with git (fetch --depth 1 + show); in
            GitHub Actions the build fetches them (the checkout's GITHUB_TOKEN, contents: read is enough), elsewhere only
            with CRONOS_FETCH=1. CRONOS_DIR=<folder> reads a local copy laid out like the branches (<dir>/cronos/...,
            <dir>/datacity/...). A missing branch or file is skipped. Optional files (registry optional_files: kalshicity's
            whatif.json and forward.json) are copied when the branch has them as valid JSON and never decide whether the app is pulled.
            A card-less task (ORACLE: aegis/data/health.json) is pulled when its files' own time ("t" / "generated") is newer.
  2. stamp  every research app's jarvis.json (registry.STAMPED) gets t = this publish and its freshness (tools/cronos/fresh.py).
Never raises into the build (the caller wraps it too); returns a short summary per app.
"""
from __future__ import annotations
try:  # no black console flashes from its git children on Windows (engine/nowindow.py, night-noflash 2026-12-05)
    import os as _nw_os, sys as _nw_sys
    _nw_d = _nw_os.path.dirname(_nw_os.path.abspath(__file__))
    while not _nw_os.path.isfile(_nw_os.path.join(_nw_d, "engine", "nowindow.py")) and _nw_os.path.dirname(_nw_d) != _nw_d:
        _nw_d = _nw_os.path.dirname(_nw_d)
    if _nw_d not in _nw_sys.path:
        _nw_sys.path.append(_nw_d)
    import engine.nowindow  # noqa: F401
except Exception:  # noqa: BLE001
    pass

import datetime as _dt
import json
import os
import subprocess
import time

from tools.cronos import fresh, registry

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BRANCHES = ("cronos", "datacity", "kalshicity")
EMPTY_STATUS = {"v": 1, "published": False, "tasks": None, "note": "No job log yet: the cronos branch was not readable when this site was built."}
# optional research files the pages ask for (QA round 6): when no branch brought them, an honest "not published yet" file instead of a 404 in
# the console. Each reader checks a kind / list it will not find here, so it behaves exactly as for a missing file (kalshi.js: kind
# 'kalshi-forward' / 'kalshi-scan'; hermes/data.js: a discoveries list). A real file from a branch is never overwritten.
PLACEHOLDERS = {
    "kalshicity/forward.json": {"v": 1, "kind": "none", "published": False, "status": {"level": "warn", "label": "Not published yet"},
                                "note": "The Kalshi forward test has not been published yet (tools/kalshi_forward.py on the kalshicity branch)."},
    "kalshicity/scan.json": {"v": 1, "kind": "none", "published": False, "status": {"level": "warn", "label": "Not published yet"},
                             "note": "The Kalshi market scan has not been published yet (tools/kalshi_scan.py on the kalshicity branch)."},
    "datacity/discoveries.json": {"v": 1, "published": False, "discoveries": [], "note": "No Data City discoveries published yet."},
}


def placeholders(out: str) -> list:
    """Write the honest empty files that are missing (only inside an app folder the site has). Returns the paths written."""
    done = []
    for rel, doc in PLACEHOLDERS.items():
        path = os.path.join(out, *rel.split("/"))
        if os.path.exists(path) or not os.path.isdir(os.path.dirname(path)):
            continue
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, separators=(",", ":"))
        done.append(rel)
    return done


def want_fetch() -> bool:
    v = os.environ.get("CRONOS_FETCH")
    if v in ("0", "1"):
        return v == "1"
    return os.environ.get("GITHUB_ACTIONS") == "true"


def git_reader(branch: str, fetch: bool = True, root: str = ROOT):
    """path -> bytes | None for origin/<branch> (fetched first when fetch); None when the branch cannot be read."""
    ref = f"refs/remotes/origin/{branch}"
    try:
        if fetch:
            subprocess.run(["git", "-C", root, "fetch", "-q", "--depth", "1", "origin", f"+refs/heads/{branch}:{ref}"],
                           capture_output=True, timeout=60)
        ok = subprocess.run(["git", "-C", root, "rev-parse", "--verify", "-q", ref], capture_output=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    if ok.returncode != 0:
        return None

    def read(path):
        try:
            p = subprocess.run(["git", "-C", root, "show", f"{ref}:{path}"], capture_output=True, timeout=60)
        except (OSError, subprocess.SubprocessError):
            return None
        return p.stdout if p.returncode == 0 and p.stdout else None
    return read


def dir_reader(folder: str):
    """path -> bytes | None from a local folder laid out like the branch (tests, local previews)."""
    if not folder or not os.path.isdir(folder):
        return None

    def read(path):
        full = os.path.join(folder, *path.split("/"))
        try:
            with open(full, "rb") as fh:
                return fh.read()
        except OSError:
            return None
    return read


def default_readers() -> dict:
    d = os.environ.get("CRONOS_DIR")
    if d:
        return {b: dir_reader(os.path.join(d, b)) for b in BRANCHES}
    if not want_fetch():
        return {}
    return {b: git_reader(b) for b in BRANCHES}


def _json(raw):
    try:
        return json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
    except (ValueError, UnicodeDecodeError, AttributeError):
        return None


def _load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _load_bytes(path):
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError:
        return None


def doc_time(doc) -> int:
    """A card-less data file's own time: a numeric t, else an ISO 'generated' / 'updated' stamp (UTC when it has no zone); 0 when none."""
    if not isinstance(doc, dict):
        return 0
    t = doc.get("t")
    if isinstance(t, (int, float)) and t > 0:
        return int(t)
    for k in ("generated", "updated"):
        v = doc.get(k)
        if isinstance(v, str) and v:
            try:
                d = _dt.datetime.fromisoformat(v.replace("Z", "+00:00"))
            except ValueError:
                continue
            if d.tzinfo is None:
                d = d.replace(tzinfo=_dt.timezone.utc)
            return int(d.timestamp())
    return 0


def pull(out: str, readers: dict, log=print) -> tuple:
    """Copy each app's branch files into the site when newer. Returns ({app: note}, status or None)."""
    notes, status = {}, None
    rd = readers.get("cronos")
    if rd:
        status = _json(rd("cronos/status.json") or b"")
        status = status if isinstance(status, dict) and isinstance(status.get("tasks"), dict) else None
    for task in registry.TASKS:
        if task.runner == "build":
            continue
        rd = readers.get(task.branch)
        if not rd:
            notes[task.name] = "no branch"
            continue
        pairs = registry.site_files(task)
        blobs = {}
        for src, dst in pairs:
            raw = rd(src)
            if raw is None or _json(raw) is None:
                blobs = None
                break
            blobs[dst] = raw
        if not blobs:
            notes[task.name] = "not on the branch"
            continue
        # optional files: copied when the branch has them as valid JSON and the site copy differs; absent or broken = skipped without a word.
        # They never decide whether the app is pulled (that is the required files' all-or-nothing rule above), and they follow the app only
        # when the required set is on the branch, so a branch without them (an older engine) publishes exactly as before.
        extra = {}
        for src, dst in registry.optional_site_files(task):
            raw = rd(src)
            if raw is None or _json(raw) is None:
                continue
            if _load_bytes(os.path.join(out, *dst.split("/"))) != raw:
                extra[dst] = raw
        card_dst = next((dst for _, dst in pairs if dst.endswith("jarvis.json")), None)
        if card_dst:
            new_t = fresh.data_time(_json(blobs[card_dst])) or 0
            old_t = fresh.data_time(_load(os.path.join(out, *card_dst.split("/")))) or 0
        else:                                            # card-less (ORACLE -> aegis/data/health.json): the files' own time
            new_t = max(doc_time(_json(raw)) for raw in blobs.values())
            old_t = max(doc_time(_load(os.path.join(out, *dst.split("/")))) for dst in blobs)
        if new_t <= old_t:
            blobs = {}                                   # the required copy is as new: only the optional ones may still move
        for dst, raw in {**blobs, **extra}.items():
            path = os.path.join(out, *dst.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(raw)
        more = f" (+{', '.join(os.path.basename(d) for d in extra)})" if extra else ""
        notes[task.name] = (f"pulled from {task.branch} ({fresh.when(new_t)})" if blobs else "page copy is as new") + more
    path = os.path.join(out, "cronos", "status.json")
    if status is not None:
        os.makedirs(os.path.join(out, "cronos"), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({k: v for k, v in status.items() if not k.startswith("_")}, fh, separators=(",", ":"))
    elif not os.path.exists(path):
        # no branch to read: publish an honest "nothing yet" so the pages that ask for it get a file, not a 404 in the console
        # (QA round 6). tasks = null: every reader (people-core, ergasterioncore, arguscore) already treats that as "not published".
        os.makedirs(os.path.join(out, "cronos"), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(EMPTY_STATUS, fh, separators=(",", ":"))
    return notes, status


def stamp_all(out: str, status: dict | None, now: float) -> dict:
    """Stamp every research app's card in the site; {app: state}."""
    tasks = (status or {}).get("tasks") or {}
    states = {}
    for name in registry.STAMPED:
        task = registry.get(name)
        path = os.path.join(out, task.app, "jarvis.json")
        card = _load(path)
        if not isinstance(card, dict):
            continue
        v = fresh.verdict(task, fresh.data_time(card), tasks.get(name), now)
        new = fresh.stamp(card, task, v, now)
        if fresh.valid_card(new):
            continue                      # never publish a card Jarvis would reject: the engine's card stays
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(new, fh, ensure_ascii=False, separators=(",", ":"))
        states[name] = v["state"]
    return states


def apply(out: str, now: float | None = None, readers: dict | None = None, log=print) -> dict:
    now = time.time() if now is None else now
    readers = default_readers() if readers is None else readers
    readers = {k: v for k, v in readers.items() if v}
    notes, status = pull(out, readers, log)
    placeholders(out)
    states = stamp_all(out, status, now)
    res = {name: f"{states.get(name, 'not stamped')}; {notes.get(name, '-')}" for name in registry.STAMPED}
    res.update({t.name: f"no card; {notes.get(t.name, '-')}" for t in registry.TASKS if not t.card and t.runner != "build"})
    log("  cronos: " + "; ".join(f"{k} {v}" for k, v in res.items()))
    return res
