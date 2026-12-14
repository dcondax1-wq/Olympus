"""Data Port continuous learning pipeline (dp-ingest 2026-12-14, docs/DATAPORT.md).

    python tools/dp/learn.py           run: append new events to the permanent history, write the site files
    python tools/dp/learn.py --check   exit 1 when a run would change anything (tools/ship.py BUILDERS)
    python tools/dp/learn.py --stats   print the per-source stage counts

Acquisition -> Validation -> Classification -> Indexing -> Relationship discovery -> Evidence review -> Knowledge publication
-> Learning report, over the AUTHORIZED sources already in the repo (tools/dp/learn_sources.py). It counts, checks, classifies,
de-duplicates and links records. It is indexing, never model training.

Permanent history (append-only, idempotent; research/dataport/):
  ledger.jsonl   one line per event: a new record, a new verified connection, a correction, a rejected or tested hypothesis,
                 a discovery, contradictory evidence, an open question, proposed research. Never rewritten: only appended.
  state.json     the event keys already in the ledger + each indexed record's content hash / status (spots revisions).
  reports/YYYY-MM-DD.md   the learning report of each day that has events (rebuilt from the ledger, so deterministic).
Running twice on the same inputs adds nothing. No wall-clock time anywhere: an event's time is the item's OWN date, else the
git commit date of its file (frozen in the ledger at first sight), else the newest input date.

Site files (through tools/dp/common.publish: whole records naming a hidden bot or leaking private data are dropped):
  dp/data/sources.json   every source: what it is, paths, newest item date, git sync date, stage counts, errors, threshold
  dp/data/streams.json   per source and stage: measured records / bytes / events, drops with reasons, jobs, delays, recent events
  dp/data/journal.json   day by day: acquired records, accepted relationships, corrections, tested hypotheses, open questions
Git metadata (sync dates, revision counts) is kept under "git" keys: --check ignores them, so the ship's own commit of a source
file never makes this output stale (tools/ship.py checks every builder again after its data commit).
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.dp import common as C  # noqa: E402
from tools.dp import learn_sources as S  # noqa: E402

HIST = ROOT / "research" / "dataport"
LEDGER = HIST / "ledger.jsonl"
STATE = HIST / "state.json"
REPORTS = HIST / "reports"

STAGES = [
    ("received", "Received", "Read from the source by learn.py"),
    ("validated", "Validated", "Parsed and checked: readable, well-formed, dated or datable, not demo / sample data"),
    ("classified", "Classified", "Given a class (research, trade, rejected idea, dataset, ...)"),
    ("indexed", "Indexed", "Entered the index once: duplicates of an already-indexed record (same id or same content) stop here"),
    ("linked", "Linked", "Relationship discovery ran: references resolved to verified connections"),
    ("available", "Available", "Public-safe and published: records naming a hidden bot or private data are held back"),
]
KINDS = [
    ("record", "Acquired records", "A record entered the index for the first time"),
    ("link", "Accepted relationships", "A verified connection: both records exist and one points to the other"),
    ("correction", "Corrections", "A verdict or status was revised, or a wrong thing was found and fixed"),
    ("rejected", "Rejected hypotheses", "Tested and rejected (kept permanently)"),
    ("tested", "Tested, not rejected", "Tested: promising, adopt-candidate or not proposed"),
    ("discovery", "Discoveries", "A finding or an adopted result"),
    ("contradiction", "Contradictory evidence", "Two records or pages disagree (flagged by the record's own wording)"),
    ("question", "Open questions", "Still open, waiting or being watched"),
    ("proposal", "Proposed research", "Proposed work: a branch, an owner card, a fix to make"),
]
KORDER = {k: i for i, (k, _l, _d) in enumerate(KINDS)}
UNITS = [("n", "Records", "items passing each stage in this run"), ("b", "Bytes", "bytes of those items"),
         ("ev", "Events", "permanent ledger events of the source whose record still passes each stage")]
RECENT_N = 24
PER_DAY_CAP = {"record": 6, "link": 4}
PER_DAY_CAP_DEFAULT = 12
JOURNAL_FULL_DAYS = 45          # newest days with their items; older days keep their counts (the full list: reports/<day>.md)


# ---- git: deterministic sync dates (commit dates), revisions, verdict corrections --------------------------------------------
def _git(*args) -> str | None:
    try:
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def git_history(paths) -> dict:
    """{"files": {path: newest commit iso}, "commits": [(sha, iso, [files])]} for every commit touching `paths`."""
    out = _git("log", "--no-renames", "--format=%x01%h %cI", "--name-only", "--", *paths)
    files, first, commits = {}, {}, []
    if out is None:
        return {"ok": False, "files": files, "first": first, "commits": commits}
    for block in out.split("\x01")[1:]:
        lines = [ln for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        sha, iso = lines[0].split(" ", 1)
        fl = lines[1:]
        commits.append((sha, iso.strip(), fl))
        for f in fl:
            files.setdefault(f, iso.strip())     # newest commit (the log is newest first)
            first[f] = iso.strip()               # ends on the oldest: the commit that added it
    return {"ok": True, "files": files, "first": first, "commits": commits}


def _under(f: str, p: str) -> bool:
    return f == p or f.startswith(p.rstrip("/") + "/")


def git_corrections() -> dict:
    """Verdict revisions of research notes found in the git history of the vault (old verdict -> new verdict)."""
    out = _git("log", "-p", "-U0", "--no-renames", "-G", "verdict/", "--format=%x01C %h %cI", "--", "vault/ZEUS Brain/Research")
    items, scanned = [], 0
    if out is None:
        return {"id": "git", "name": "Git history", "kind": "Revisions of the sources", "paths": ["vault/ZEUS Brain/Research"],
                "what": "Verdict revisions found in the git history of the research notes", "threshold_h": None, "items": [],
                "jobs": ["git log could not be read here"]}
    for block in out.split("\x01")[1:]:
        scanned += 1
        head, *rest = block.split("\n")
        _c, sha, iso = head.split(" ", 2)
        f, rem, add = None, {}, {}
        for ln in rest:
            if ln.startswith("diff --git"):
                f = ln.split(" b/", 1)[-1].strip()
                continue
            m = re.match(r"^([-+])\s+- verdict/([\w-]+)", ln)
            if m and f:
                (rem if m.group(1) == "-" else add)[f] = m.group(2)
        for fp in sorted(set(rem) & set(add)):
            if rem[fp] == add[fp]:
                continue
            stem = pathlib.PurePosixPath(fp).stem
            key = f"revision:{sha}:{stem.lower()}"
            items.append(S.item(key, "verdict revision", iso.strip(), f"{stem}: verdict {rem[fp]} → {add[fp]}", f"{sha}{fp}{rem[fp]}{add[fp]}",
                                fp, refs=[S.note_id(stem)], ev={"k": "correction", "key": key, "o": f"{rem[fp]} → {add[fp]}"}))
    return {"id": "git", "name": "Git history", "kind": "Revisions of the sources", "paths": ["vault/ZEUS Brain/Research"],
            "what": "The git history of the research notes: every commit that changed a research verdict is a correction",
            "threshold_h": None, "items": items,
            "jobs": [f"scanned {scanned} commits that touched a research verdict line (git log -G verdict/)",
                     f"found {len(items)} verdict revisions (old verdict → new verdict, with the commit date)"]}


# ---- helpers --------------------------------------------------------------------------------------------------------------------
def _held(rec: dict, hide) -> bool:
    """True when common.clean would drop this record (one pass: the hidden-bot words, then the privacy scan)."""
    from engine import hidden_bots as HB
    text = json.dumps(rec, ensure_ascii=False)
    if HB.mentions(text, hide):
        return True
    return bool(C.leaks(rec))


def _d10(t) -> str | None:
    return t[:10] if isinstance(t, str) and S.DATE_RX.match(t[:10] or "") else None


def _hours(a: str | None, b: str | None):
    try:
        da = dt.datetime.fromisoformat((a if "T" in a else a + "T00:00:00+00:00").replace("Z", "+00:00"))
        db = dt.datetime.fromisoformat((b if "T" in b else b + "T00:00:00+00:00").replace("Z", "+00:00"))
        if da.tzinfo is None:
            da = da.replace(tzinfo=dt.timezone.utc)
        if db.tzinfo is None:
            db = db.replace(tzinfo=dt.timezone.utc)
        return round((db - da).total_seconds() / 3600, 1)
    except (TypeError, ValueError, AttributeError):
        return None


def read_ledger() -> list:
    if not LEDGER.exists():
        return []
    out = []
    for ln in LEDGER.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            try:
                out.append(json.loads(ln))
            except ValueError:
                continue
    return out


def read_state() -> dict:
    try:
        st = json.loads(STATE.read_text(encoding="utf-8"))
        if isinstance(st, dict):
            return st
    except (OSError, ValueError):
        pass
    return {"v": 1, "keys": [], "items": {}}


# ---- the pipeline ---------------------------------------------------------------------------------------------------------------
def run_pipeline() -> dict:
    hide = C._hide()
    sources = [a() for a in S.ADAPTERS]
    sources.insert(1, git_corrections())
    all_paths = sorted({p for s in sources for p in s.get("paths", [])} | {"vault/ZEUS Brain/Research"})
    gh = git_history(all_paths)

    own = [i["date"] for s in sources for i in s["items"] if i.get("date") and not i.get("err")]
    asof = max((_d10(d) for d in own if _d10(d)), default=None)

    state = read_state()
    seen = set(state.get("keys", []))
    prev_items = state.get("items", {})

    names = {s["id"]: s["name"] for s in sources}
    indexed_by = {}      # id -> source id
    h_by = {}            # content hash -> id
    avail = {}           # id -> item (indexed, public)
    per = {}
    for s in sources:
        st = {k: {"n": 0, "b": 0} for k, _l, _d in STAGES}
        drops = {k: collections.Counter() for k, _l, _d in STAGES}
        errors, dup_of = [], collections.Counter()
        for it in s["items"]:
            b = it["bytes"]
            st["received"]["n"] += 1
            st["received"]["b"] += b
            it["_stage"] = "received"
            if it["err"]:
                drops["validated"][it["err"]] += 1
                errors.append({"id": it["id"], "why": it["err"], "path": it["path"]})
                continue
            st["validated"]["n"] += 1
            st["validated"]["b"] += b
            it["_stage"] = "validated"
            if not it["kind"]:
                drops["classified"]["could not be classified"] += 1
                continue
            st["classified"]["n"] += 1
            st["classified"]["b"] += b
            it["_stage"] = "classified"
            same_id = indexed_by.get(it["id"])
            same_h = indexed_by.get(h_by[it["h"]]) if it["h"] in h_by else None
            if same_id or same_h:
                why = (f"already indexed from {names[same_id]}" if same_id
                       else f"same content as a record already indexed from {names[same_h]}")
                drops["indexed"][why] += 1
                dup_of[same_id or same_h] += 1
                indexed_by.setdefault(it["id"], same_id or same_h)   # known id (links to it resolve as duplicates, not as missing)
                continue
            indexed_by[it["id"]] = s["id"]
            h_by.setdefault(it["h"], it["id"])
            st["indexed"]["n"] += 1
            st["indexed"]["b"] += b
            it["_stage"] = "indexed"
            st["linked"]["n"] += 1          # relationship discovery runs on every indexed record (orphans pass, counted below)
            st["linked"]["b"] += b
            it["_stage"] = "linked"
            if _held({"id": it["id"], "title": it["title"], "kind": it["kind"], "path": it["path"]}, hide):
                drops["available"]["held back (private or hidden content)"] += 1
                continue
            st["available"]["n"] += 1
            st["available"]["b"] += b
            it["_stage"] = "available"
            it["_src"] = s["id"]
            avail[it["id"]] = it
        per[s["id"]] = {"st": st, "drops": drops, "errors": errors}

    # relationship discovery: references resolved to records that exist (and are public) on both ends
    pairs = {}                                   # (a, b) -> claiming source
    found = collections.Counter()
    unresolved = collections.Counter()
    graph_pairs = set()
    has_link = set()
    for s in sources:
        for it in s["items"]:
            if it["err"] or not it["kind"]:
                continue
            for r in it["refs"]:
                if r == it["id"]:
                    continue
                if it["id"] not in avail or r not in avail:
                    if r not in indexed_by:
                        unresolved[s["id"]] += 1
                    continue
                pr = tuple(sorted((it["id"], r)))
                found[s["id"]] += 1
                if s["id"] == "kgraph":
                    graph_pairs.add(pr)
                pairs.setdefault(pr, s["id"])
                has_link.update(pr)
    claimed = collections.Counter(pairs.values())
    confirmed = sum(1 for pr, src in pairs.items() if src == "vault" and pr in graph_pairs)

    # event times: the item's own date, else the commit that added its file, else the newest input date
    gfirst = gh["first"]

    def t_of(it):
        if it.get("date"):
            return it["date"]
        return gfirst.get(it["path"]) or asof

    new_events = []
    cur_items = {}
    for s in sources:
        for it in s["items"]:
            if it.get("_stage") != "available":
                continue
            cur_items[it["id"]] = f"{it['h']}|{it['status'] or ''}"
            t = t_of(it)
            k = S.hsh("record", it["id"])
            if k not in seen:
                new_events.append({"e": k, "t": t, "k": "record", "s": s["id"], "id": it["id"], "title": it["title"], "c": it["kind"]})
            if it["ev"]:
                k2 = S.hsh(it["ev"]["k"], it["ev"]["key"])
                if k2 not in seen:
                    new_events.append({"e": k2, "t": t, "k": it["ev"]["k"], "s": s["id"], "id": it["id"], "title": it["title"],
                                       "o": it["ev"]["o"]})
            old = prev_items.get(it["id"])
            if old and s["id"] in ("research", "findings"):
                ostat = old.split("|", 1)[1] if "|" in old else ""
                if ostat and it["status"] and ostat != it["status"]:
                    k3 = S.hsh("correction", it["id"], ostat, it["status"])
                    if k3 not in seen:
                        new_events.append({"e": k3, "t": t, "k": "correction", "s": s["id"], "id": it["id"], "title": it["title"],
                                           "o": f"{ostat} → {it['status']}"})
    for (a, b), src in sorted(pairs.items()):
        k = S.hsh("link", a, b)
        if k in seen:
            continue
        ta, tb = t_of(avail[a]), t_of(avail[b])
        new_events.append({"e": k, "t": max(str(ta or ""), str(tb or "")) or asof, "k": "link", "s": src, "id": a, "b": b})
    sorder = {s["id"]: i for i, s in enumerate(sources)}
    new_events.sort(key=lambda e: (str(e["t"]), KORDER.get(e["k"], 99), sorder.get(e["s"], 99), e["id"], e.get("b", "")))
    new_events = [e for e in new_events if e.get("e") and not _held(e, hide)]
    seen_new = {e["e"] for e in new_events}
    # de-dup inside one run (the same canonical verdict from two sources: the first source in order keeps it)
    uniq, ks = [], set()
    for e in new_events:
        if e["e"] in ks:
            continue
        ks.add(e["e"])
        uniq.append(e)
    new_events = uniq

    return {"sources": sources, "per": per, "asof": asof, "gh": gh, "avail": avail, "has_link": has_link, "pairs": pairs,
            "found": found, "claimed": claimed, "unresolved": unresolved, "confirmed": confirmed, "graph_pairs": len(graph_pairs),
            "new_events": new_events, "state_items": cur_items, "seen": seen | seen_new, "hide": hide}


# ---- outputs --------------------------------------------------------------------------------------------------------------------
def _src_git(s, gh, asof, observed):
    ps = s.get("paths", [])
    synced = max((iso for f, iso in gh["files"].items() if any(_under(f, p) for p in ps)), default=None) if ps else None
    revs = sum(1 for _sha, _iso, fl in gh["commits"] if any(_under(f, p) for f in fl for p in ps)) if ps else 0
    return {"synced_at": synced, "revisions": revs, "delay_h": _hours(observed, synced) if observed and synced else None}


def _state_vs_asof(s, observed, asof):
    if s.get("phone_only"):
        return "phone-only"
    if not observed:
        return "no dated data"
    th = s.get("threshold_h")
    age = _hours(observed, asof)
    if th is None or age is None:
        return "current"
    return "current" if age <= th else "stale"


def build_docs(P: dict, ledger: list) -> dict:
    sources, per, asof, gh = P["sources"], P["per"], P["asof"], P["gh"]
    by_src = collections.defaultdict(list)
    for e in ledger:
        by_src[e.get("s")].append(e)
    idx = {}
    for s in sources:
        for it in s["items"]:
            idx.setdefault(it["id"], it.get("_stage"))
    order = [k for k, _l, _d in STAGES]

    def passes(stage_of_item, stage):
        if stage_of_item is None:
            return False
        return order.index(stage_of_item) >= order.index(stage)

    src_rows, stream_rows = [], []
    tot = {u: {k: 0 for k in order} for u, _l, _d in UNITS}
    paths_read = []
    for s in sources:
        pr = per[s["id"]]
        dated = [i["date"] for i in s["items"] if i.get("date") and not i.get("err")]
        observed = max(dated, key=lambda d: str(d)) if dated else None
        g = _src_git(s, gh, asof, observed)
        state = _state_vs_asof(s, observed, asof)
        evs = by_src.get(s["id"], [])
        ev_st = {k: 0 for k in order}
        for e in evs:
            stg = idx.get(e["id"])
            if stg is None and e["k"] == "correction":
                stg = "available"
            for k in order:
                if k == "received" or passes(stg, k):
                    ev_st[k] += 1
        counts = {k: pr["st"][k]["n"] for k in order}
        for k in order:
            tot["n"][k] += pr["st"][k]["n"]
            tot["b"][k] += pr["st"][k]["b"]
            tot["ev"][k] += ev_st[k]
        bykind = collections.Counter(e["k"] for e in evs)
        d7 = sum(1 for e in evs if asof and _d10(e.get("t")) and _hours(_d10(e["t"]), asof) is not None and 0 <= _hours(_d10(e["t"]), asof) < 7 * 24)
        d30 = sum(1 for e in evs if asof and _d10(e.get("t")) and _hours(_d10(e["t"]), asof) is not None and 0 <= _hours(_d10(e["t"]), asof) < 30 * 24)
        recent = sorted(evs, key=lambda e: str(e.get("t")), reverse=True)[:6]
        paths_read += s.get("paths", [])
        base = {"id": s["id"], "name": s["name"], "kind": s["kind"], "what": s["what"], "paths": s.get("paths", []),
                "phone_only": bool(s.get("phone_only")), "threshold_h": s.get("threshold_h"), "observed_at": observed,
                "state_vs_asof": state, "errors_n": len(pr["errors"]), "git": g}
        src_rows.append({**base, "counts": counts, "errors": pr["errors"][:5], "events": sum(bykind.values())})
        stream_rows.append({**base,
                            "n": counts, "b": {k: pr["st"][k]["b"] for k in order}, "ev": ev_st,
                            "drops": {k: [{"why": w, "n": n} for w, n in sorted(v.items(), key=lambda x: (-x[1], x[0]))]
                                      for k, v in pr["drops"].items() if v},
                            "errors": pr["errors"][:12], "jobs": s.get("jobs", []),
                            "links": {"found": P["found"].get(s["id"], 0), "new": P["claimed"].get(s["id"], 0),
                                      "unresolved": P["unresolved"].get(s["id"], 0),
                                      "with_link": sum(1 for it in s["items"] if it.get("_stage") == "available" and it["id"] in P["has_link"]),
                                      **({"confirmed_by_graph": P["confirmed"]} if s["id"] == "vault" else {}),
                                      **({"graph_pairs": P["graph_pairs"]} if s["id"] == "kgraph" else {})},
                            "events": {"total": sum(bykind.values()), "by_kind": dict(sorted(bykind.items())), "d7": d7, "d30": d30},
                            "recent": [_pub_event(e, P) for e in recent]})
    titles = _titles(ledger)
    recent_all = sorted(ledger, key=lambda e: (str(e.get("t")), e.get("e", "")), reverse=True)[:RECENT_N]
    lfirst = min((str(e.get("t")) for e in ledger), default=None)
    llast = max((str(e.get("t")) for e in ledger), default=None)
    srcs = sorted(set(paths_read))
    common_head = {"v": 1, "asof": asof, "src": srcs}
    sources_doc = {**common_head, "kind": "olympus-dp-sources", "note": "Every authorized source learn.py reads (tools/dp/learn.py). "
                   "observed_at = the newest date inside the source; git.synced_at = the commit date of its newest file; "
                   "state_vs_asof compares observed_at with the newest input date and the source's own threshold.",
                   "sources": src_rows}
    streams_doc = {**common_head, "kind": "olympus-dp-streams",
                   "note": "Measured by tools/dp/learn.py in one deterministic batch (no stage timings: the batch has no clock). "
                           "Indexing, not model training.",
                   "stages": [{"id": k, "label": l, "what": d} for k, l, d in STAGES],
                   "units": [{"id": u, "label": l, "what": d} for u, l, d in UNITS],
                   "totals": tot, "sources": stream_rows,
                   "recent": [_pub_event(e, P, titles) for e in recent_all],
                   "ledger": {"events": len(ledger), "first": lfirst, "last": llast,
                              "by_kind": dict(sorted(collections.Counter(e["k"] for e in ledger).items()))}}
    journal_doc = build_journal(ledger, titles, sources, asof, srcs)
    return {"sources": sources_doc, "streams": streams_doc, "journal": journal_doc}


def _titles(ledger) -> dict:
    t = {}
    for e in ledger:
        if e.get("title") and e.get("id") and e["k"] == "record":
            t.setdefault(e["id"], (e["title"], e.get("s")))
    return t


def _pub_event(e, P, titles=None) -> dict:
    out = {"t": e.get("t"), "k": e["k"], "s": e.get("s"), "id": e.get("id")}
    if e.get("title"):
        out["title"] = e["title"]
    if e.get("o"):
        out["o"] = e["o"]
    if e.get("c"):
        out["c"] = e["c"]
    if e.get("b"):
        out["b"] = e["b"]
        if titles:
            out["bt"] = (titles.get(e["b"]) or ("",))[0]
            out["title"] = out.get("title") or (titles.get(e["id"]) or ("",))[0]
    return out


def build_journal(ledger, titles, sources, asof, srcs) -> dict:
    days = collections.defaultdict(list)
    for e in ledger:
        d = _d10(e.get("t"))
        if d:
            days[d].append(e)
    names = {s["id"]: s["name"] for s in sources}
    out_days = []
    for di, d in enumerate(sorted(days, reverse=True)):
        evs = sorted(days[d], key=lambda e: (KORDER.get(e["k"], 99), str(e.get("t")), e.get("e", "")))
        n = collections.Counter(e["k"] for e in evs)
        bys = collections.Counter(e.get("s") for e in evs)
        items, more = {}, {}
        for k, _l, _d in KINDS:
            ks = [e for e in evs if e["k"] == k]
            if not ks:
                continue
            if k == "record":
                more["record_by_class"] = dict(collections.Counter(e.get("c") or "other" for e in ks).most_common(6))
            if di >= JOURNAL_FULL_DAYS:
                continue
            cap = PER_DAY_CAP.get(k, PER_DAY_CAP_DEFAULT)
            if k == "record":   # show the most informative first: research / findings / decisions before trades and runs
                pri = {"research": 0, "writeup": 0, "finding": 1, "decide": 1, "lesson": 1, "rule": 1, "strategy rule": 1,
                       "dataset": 2, "rejected idea": 3}
                ks = sorted(ks, key=lambda e: (pri.get(e.get("c"), 5), e.get("id", "")))
            items[k] = []
            for e in ks[:cap]:
                row = {"t": e.get("t"), "s": e.get("s"), "id": e.get("id")}
                for f in ("title", "o", "c"):
                    if e.get(f):
                        row[f] = e[f]
                if k == "link":
                    row["title"] = (titles.get(e["id"]) or ("",))[0]
                    row["b"] = e.get("b")
                    row["bt"] = (titles.get(e.get("b")) or ("",))[0]
                items[k].append(row)
            if len(ks) > cap:
                more[k] = len(ks) - cap
        row = {"d": d, "n": dict(sorted(n.items())), "by_src": dict(sorted(bys.items())), "more": more,
               "report": f"research/dataport/reports/{d}.md"}
        if di < JOURNAL_FULL_DAYS:
            row["items"] = items
        out_days.append(row)
    totals = dict(sorted(collections.Counter(e["k"] for e in ledger).items()))
    return {"v": 1, "asof": asof, "src": ["research/dataport/ledger.jsonl"], "kind": "olympus-dp-journal",
            "note": "What Olympus acquired, accepted, corrected, tested and left open, day by day, from the permanent ledger "
                    "research/dataport/ledger.jsonl (tools/dp/learn.py). A day is the record's own date, else its file's commit date. "
                    "Indexing, not model training.",
            "kinds": [{"id": k, "label": l, "what": d} for k, l, d in KINDS],
            "sources": [{"id": s["id"], "name": s["name"]} for s in sources], "names": names,
            "full_days": JOURNAL_FULL_DAYS, "totals": totals, "days": out_days}


# ---- reports ---------------------------------------------------------------------------------------------------------------------
def report_md(day: str, evs: list, titles: dict, names: dict) -> str:
    n = collections.Counter(e["k"] for e in evs)
    lines = [f"# Learning report {day}", "",
             "Written by `tools/dp/learn.py` from the permanent ledger `research/dataport/ledger.jsonl`. Olympus counted, checked,",
             "classified, indexed and linked these records from its authorized sources. This is indexing, not model training.", "",
             "| What | Count |", "|---|---|"]
    for k, label, _d in KINDS:
        if n.get(k):
            lines.append(f"| {label} | {n[k]:,} |")
    lines.append("")
    for k, label, _d in KINDS:
        ks = [e for e in evs if e["k"] == k]
        if not ks:
            continue
        lines += [f"## {label} ({len(ks):,})", ""]
        if k == "record":
            for s, c in sorted(collections.Counter(e.get("s") for e in ks).items(), key=lambda x: (-x[1], str(x[0]))):
                cls = collections.Counter(e.get("c") or "other" for e in ks if e.get("s") == s)
                lines.append(f"- {names.get(s, s)}: {c:,} ({', '.join(f'{v} {c2}' for c2, v in cls.most_common(4))})")
            shown = [e for e in ks if e.get("c") not in ("trade", "backtest trade", "backtest run", "day", "week", "month")][:15]
            if shown:
                lines.append("")
                lines += [f"  - {e.get('title', e['id'])} ({names.get(e.get('s'), e.get('s'))})" for e in shown]
        elif k == "link":
            for e in ks[:10]:
                lines.append(f"- {(titles.get(e['id']) or (e['id'],))[0]} ↔ {(titles.get(e.get('b')) or (e.get('b'),))[0]} ({names.get(e.get('s'), e.get('s'))})")
            if len(ks) > 10:
                lines.append(f"- … and {len(ks) - 10:,} more")
        else:
            for e in ks[:40]:
                o = f" — {e['o']}" if e.get("o") else ""
                lines.append(f"- {e.get('title', e['id'])}{o} ({names.get(e.get('s'), e.get('s'))}, {e.get('t')})")
            if len(ks) > 40:
                lines.append(f"- … and {len(ks) - 40:,} more")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


# ---- run / check ----------------------------------------------------------------------------------------------------------------
def _strip_git(o):
    if isinstance(o, dict):
        return {k: _strip_git(v) for k, v in o.items() if k != "git"}
    if isinstance(o, list):
        return [_strip_git(x) for x in o]
    return o


def _state_doc(P) -> dict:
    return {"v": 1, "about": "learn.py state: event keys already in ledger.jsonl and each indexed record's content hash | status",
            "asof": P["asof"], "keys": sorted(P["seen"]), "items": dict(sorted(P["state_items"].items()))}


def _dump_state(doc) -> str:
    return json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    check = "--check" in argv
    P = run_pipeline()
    old = read_ledger()
    new = P["new_events"]
    ledger = old + new
    docs = build_docs(P, ledger)
    state_doc = _state_doc(P)
    if "--stats" in argv:
        for r in docs["streams"]["sources"]:
            print(f"{r['id']:10} " + " ".join(f"{k[:5]} {v:>5}" for k, v in r["n"].items()) + f"  events {r['events']['total']}")
        print(f"new events {len(new)}; ledger {len(ledger)}")
    if check:
        stale = []
        if new:
            stale.append(f"{len(new)} new events")
        if not STATE.exists() or STATE.read_text(encoding="utf-8") != _dump_state(state_doc):
            stale.append("state.json")
        for name, doc in docs.items():
            p = C.path(name)
            try:
                disk = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                disk = None
            if disk is None or _strip_git(disk) != _strip_git(json.loads(C.render(doc))):
                stale.append(f"{name}.json")
        print("learn: fresh" if not stale else "learn: STALE (" + ", ".join(stale) + ")")
        return 1 if stale else 0
    HIST.mkdir(parents=True, exist_ok=True)
    if new:
        with LEDGER.open("a", encoding="utf-8") as fh:
            for e in new:
                fh.write(json.dumps(e, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    sd = _dump_state(state_doc)
    if not STATE.exists() or STATE.read_text(encoding="utf-8") != sd:
        STATE.write_text(sd, encoding="utf-8")
    touched = sorted({_d10(e.get("t")) for e in new if _d10(e.get("t"))})
    if touched:
        titles = _titles(ledger)
        names = {s["id"]: s["name"] for s in P["sources"]}
        byday = collections.defaultdict(list)
        for e in ledger:
            if _d10(e.get("t")) in touched:
                byday[_d10(e["t"])].append(e)
        REPORTS.mkdir(parents=True, exist_ok=True)
        for d in touched:
            evs = sorted(byday[d], key=lambda e: (KORDER.get(e["k"], 99), str(e.get("t")), e.get("e", "")))
            (REPORTS / f"{d}.md").write_text(report_md(d, evs, titles, names), encoding="utf-8")
    changed = [n for n, doc in docs.items() if C.publish(n, doc)]
    print(f"learn: {len(new)} new events (ledger {len(ledger)}), {len(touched)} daily reports, site files written: {', '.join(changed) or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
