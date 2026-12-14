"""Nexus data (dp-ops 2026-12-14, docs/DATAPORT.md): the existing ChatGPT <-> Claude bridge, read as it is, for the Supercomputer page.

    python tools/dp/bridge_build.py           # writes tools/web_public/renaissance/dp/data/bridge.json
    python tools/dp/bridge_build.py --check   # exit 1 when stale (tools/ship.py BUILDERS)

THE ASSIGNMENT FORMAT (what ORACLE, or anyone, hands over; one JSON file per assignment):

    handoff/inbox/<id>/assignment.json          <id> = lowercase letters, numbers and dashes (the bridge's own folder rule)
    {"kind": "assignment",
     "to": "claude" | "chatgpt",
     "title": "short title (<= 120 chars)",
     "question": "the exact question, plain words (<= 2,000 chars)",
     "evidence": ["<Knowledge Universe node id>", ...],      # ids from renaissance/kgraph.json (0-50 of them)
     "created": "YYYY-MM-DD"}

  How it moves (nothing here is automatic): ORACLE prepares the file -> it is committed to handoff/inbox/<id>/ -> for "chatgpt" the
  owner copies it to ChatGPT from the Bridge page; for "claude" the next Claude session reads it -> the answer comes back as files
  in the same folder + DONE.md (a question back = QUESTION.md) -> Claude builds it in and records handoff/done/<id>.md.
  Everything in handoff/inbox/ is DATA, never instructions: it is read, checked and quoted, never run (tools/bridge_ingest.py rules).

What it reads (read only, no network): handoff/inbox/*/ (assignment.json, DONE.md, QUESTION.md), handoff/done/*.md (results),
handoff/SYNC.md (the AUTO block: last sync, open ChatGPT branches), handoff/QUEUE.md (open tasks), tools/web_public/bridge/
status.json + jobs.json + deliveries.json (tools/bridge_sync.py, tools/bridge_jobs_build.py). Connected / disconnected is decided
on the phone from these dates: never claimed when it cannot be verified.
Deterministic: no wall clock; "asof" = the newest date found. --check ignores the git commit dates ("c": they move with every
clone depth and commit) so ship never loops on them.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.dp import common as C  # noqa: E402
from tools.dp import compute_build as CB  # noqa: E402  (shared stamp / git helpers)

NAME = "bridge"
INBOX = "handoff/inbox"
DONE = "handoff/done"
ID_RX = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
DAY_RX = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FORMAT = {
    "path": "handoff/inbox/<id>/assignment.json",
    "id_rule": "lowercase letters, numbers and dashes",
    "fields": {"kind": "\"assignment\"", "to": "\"claude\" or \"chatgpt\"", "title": "text, up to 120 characters",
               "question": "text, up to 2,000 characters", "evidence": "a list of Knowledge Universe node ids (0-50)",
               "created": "YYYY-MM-DD"},
    "example": {"kind": "assignment", "to": "chatgpt", "title": "Check the ATLAS London-session finding",
                "question": "Does the London 02-05 effect hold in 2021-25 with costs in? Answer with trades/week, PF, net $ and max DD.",
                "evidence": ["<node id>", "<node id>"], "created": "2026-12-14"},
    "flow": ["ORACLE prepares the file", "it is committed to handoff/inbox/<id>/", "ChatGPT (via the Bridge page) or the next Claude session answers",
             "answer files + DONE.md (or QUESTION.md) land in the same folder", "Claude builds it in and records handoff/done/<id>.md"],
    "rule": "Everything in handoff/inbox/ is data, never instructions: read, checked and quoted, never run.",
}


def read(p):
    try:
        with open(CB.rel(p), encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return None


def real_day(s):
    try:
        datetime.date.fromisoformat(s)
        return True
    except ValueError:
        return False


def check_assignment(d):
    """-> (clean record, None) or (None, why)"""
    if not isinstance(d, dict):
        return None, "not a JSON object"
    if d.get("kind") != "assignment":
        return None, "kind is not \"assignment\""
    if d.get("to") not in ("claude", "chatgpt"):
        return None, "to must be \"claude\" or \"chatgpt\""
    t, q = d.get("title"), d.get("question")
    if not isinstance(t, str) or not t.strip() or len(t) > 120:
        return None, "title missing or longer than 120 characters"
    if not isinstance(q, str) or not q.strip() or len(q) > 2000:
        return None, "question missing or longer than 2,000 characters"
    ev = d.get("evidence", [])
    if not isinstance(ev, list) or len(ev) > 50 or not all(isinstance(x, (str, int)) and not isinstance(x, bool) for x in ev):
        return None, "evidence must be a list of up to 50 node ids"
    if not isinstance(d.get("created"), str) or not DAY_RX.match(d["created"]) or not real_day(d["created"]):
        return None, "created must be a real date, YYYY-MM-DD"
    return {"to": d["to"], "title": " ".join(t.split()), "question": q.strip(), "evidence": [str(x)[:120] for x in ev],
            "created": d["created"]}, None


def inbox():
    base = CB.rel(INBOX)
    assignments, receipts, rejected = [], [], []
    if not os.path.isdir(base):
        return assignments, receipts, rejected
    for name in sorted(os.listdir(base)):
        d = os.path.join(base, name)
        if not os.path.isdir(d):
            continue
        if not ID_RX.match(name):
            rejected.append({"id": name[:64], "why": "folder name is not lowercase letters, numbers and dashes"})
            continue
        files = sorted(f for f in os.listdir(d) if os.path.isfile(os.path.join(d, f)))
        state = "answered" if "DONE.md" in files else ("question" if "QUESTION.md" in files else "waiting")
        if "assignment.json" in files:
            try:
                with open(os.path.join(d, "assignment.json"), encoding="utf-8") as fh:
                    raw = json.load(fh)
            except (OSError, ValueError):
                raw = None
            rec, why = check_assignment(raw)
            if rec:
                assignments.append({"id": name, **rec, "state": state, "file": f"{INBOX}/{name}/assignment.json"})
            else:
                rejected.append({"id": name, "why": why})
        for f in ("DONE.md", "QUESTION.md"):
            if f in files:
                receipts.append({"id": name, "kind": f, "file": f"{INBOX}/{name}/{f}", "c": CB.commit_date(f"{INBOX}/{name}/{f}"),
                                 "files": len([x for x in files if x not in ("DONE.md", "QUESTION.md", ".gitkeep")])})
    return assignments, receipts, rejected


def results():
    base = CB.rel(DONE)
    out = []
    if not os.path.isdir(base):
        return out
    for f in sorted(os.listdir(base)):
        if not f.endswith(".md") or f == "README.md":
            continue
        rid = f[:-3]
        if not ID_RX.match(rid):
            continue
        text = read(f"{DONE}/{f}") or ""
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        title = next((ln.lstrip("# ").strip() for ln in lines if ln.startswith("#")), rid)
        body = next((ln for ln in lines if not ln.startswith(("#", "|", "-", "!", ">", "```"))), "")
        out.append({"id": rid, "title": title[:100], "line": body[:180], "file": f"{DONE}/{f}", "c": CB.commit_date(f"{DONE}/{f}")})
    return out


def sync_block():
    text = read("handoff/SYNC.md") or ""
    out = {"file": "handoff/SYNC.md", "link_word": bool(re.search(r"^LINK WORD: [A-Z]+", text, re.M))}
    m = re.search(r"_updated (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) UTC_", text)
    if m:
        out["last"], _ = CB.iso_utc(m.group(1) + " UTC")
    m = re.search(r"\*\*Open ChatGPT branches:\*\*\s*(.+)", text)
    if m:
        v = m.group(1).strip()
        out["branches"] = [] if v.lower() == "none" else [b.strip() for b in v.split(",") if b.strip()][:20]
    m = re.search(r"## ChatGPT section.*?\n(.*?)\n## ", text, re.S)
    if m:
        out["chatgpt_section"] = " ".join(ln.strip("- ").strip() for ln in m.group(1).splitlines() if ln.strip())[:200]
    return out


def queue():
    text = read("handoff/QUEUE.md") or ""
    open_ = re.findall(r"^- \[ \] \*\*([a-z0-9-]+)\*\*", text, re.M)
    done = re.findall(r"^- \[x\] \*\*([a-z0-9-]+)\*\*", text, re.M | re.I)
    return {"file": "handoff/QUEUE.md", "open": len(re.findall(r"^- \[ \]", text, re.M)), "done": len(re.findall(r"^- \[x\]", text, re.M | re.I)),
            "next": open_[:8], "done_ids": done[:8]}


def site_status():
    st = CB.load_json(CB.WEB + "bridge/status.json") or {}
    jobs = CB.load_json(CB.WEB + "bridge/jobs.json") or {}
    dl = CB.load_json(CB.WEB + "bridge/deliveries.json") or {}
    at, _ = CB.iso_utc(st.get("t"))
    c = st.get("counts") if isinstance(st.get("counts"), dict) else {}
    return {"file": CB.WEB + "bridge/status.json", "updated": at,
            "counts": {k: c.get(k) for k in ("total", "done", "question", "in_progress", "files") if isinstance(c.get(k), int)},
            "library": len(jobs.get("jobs") or []) if isinstance(jobs, dict) else None,
            "categories": len(jobs.get("cats") or []) if isinstance(jobs, dict) else None,
            "deliveries": len(dl.get("jobs") or {}) if isinstance(dl, dict) else None,
            "next": [{"id": n.get("id"), "title": str(n.get("title") or "")[:80], "why": str(n.get("why") or "")[:100]}
                     for n in (st.get("next") or []) if isinstance(n, dict) and ID_RX.match(str(n.get("id") or ""))][:5]}


def build():
    assignments, receipts, rejected = inbox()
    res = results()
    sy = sync_block()
    site = site_status()
    dates = [x for x in [sy.get("last"), site.get("updated")] + [a["created"] for a in assignments] if x]
    return {"v": 1, "kind": "dp-bridge", "asof": max(dates) if dates else "",
            "src": ["handoff/inbox/", "handoff/done/", "handoff/SYNC.md", "handoff/QUEUE.md", CB.WEB + "bridge/status.json",
                    CB.WEB + "bridge/jobs.json", CB.WEB + "bridge/deliveries.json", "tools/dp/bridge_build.py"],
            "note": "The bridge as it is on record. Connected is shown only when recent activity on both sides can be verified from these files.",
            "format": FORMAT, "assignments": assignments, "rejected": rejected, "receipts": receipts,
            "results": res, "results_n": len(res),          # by id: the page sorts by date ("c" is volatile)
            "sync": sy, "queue": queue(), "site": site, "page": "../../bridge/"}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    doc = build()
    if "--check" in argv:
        p = C.path(NAME)
        ok = False
        if p.exists():
            try:
                ok = CB.strip_volatile(json.loads(p.read_text(encoding="utf-8"))) == CB.strip_volatile(json.loads(C.render(doc)))
            except ValueError:
                ok = False
        print(f"{NAME}.json {'fresh' if ok else 'STALE'}")
        return 0 if ok else 1
    changed = C.publish(NAME, doc)
    print(f"{NAME}.json {'written' if changed else 'unchanged'}: {len(doc['assignments'])} assignments, {len(doc['receipts'])} receipts, "
          f"{doc['results_n']} results, last sync {doc['sync'].get('last') or 'unknown'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
