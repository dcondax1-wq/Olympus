"""Validate research/backlog/BACKLOG.json (stdlib only; documents, never touches trading).

    python research/backlog/check.py            # validate + print counts; exit 1 on any error
    python research/backlog/check.py --git      # also verify that every done item's commit exists in git

Checks: >= 200 items; unique ids (ASC-NNN) and slugs; no duplicate titles (normalised); every required field present and
non-trivial; enums (area, priority, effort, status, where); booleans; dependencies exist, are not self, have no cycles;
touches_live -> needs_owner (the owner's yes is always required); needs_owner -> owner_ask; cloud_only only when the item
touches nothing live and needs nothing from the owner; done items carry {commit, date, evidence}; every concept is
defined in docs/ASCENSION.md (warning only when the doc is missing).
"""
import json
import os
import re
import subprocess
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PATH = os.path.join(HERE, "BACKLOG.json")
AREAS = ["quant", "trading-intel", "ai", "fin-infra", "data", "world", "gfx", "arch", "automation", "ux", "security", "perf",
         "testing", "reliability", "innovation"]
PRIOS = ["P0", "P1", "P2", "P3"]
EFFORTS = ["S", "M", "L", "XL"]
STATUSES = ["proposed", "approved", "in_progress", "done", "dropped"]
WHERE = ["cloud", "site", "pc", "pc+cloud"]
TEXT = ["title", "purpose", "expected_value", "priority_reason", "requirements", "completion_criteria"]
REQUIRED = ["id", "slug", "title", "area", "concept", "purpose", "expected_value", "dependencies", "priority", "priority_reason",
            "effort", "requirements", "completion_criteria", "touches_live", "needs_owner", "owner_ask", "where", "cloud_only",
            "status"]
MIN_ITEMS = 200


def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", str(t).lower()).strip()


def concepts_in_doc():
    p = os.path.join(ROOT, "docs", "ASCENSION.md")
    if not os.path.exists(p):
        return None
    txt = open(p, encoding="utf-8").read()
    return set(re.findall(r"^\|\s*\*\*([A-Z]+)\*\*", txt, flags=re.M))


def main(argv):
    errs, warns = [], []
    try:
        doc = json.load(open(PATH, encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"[FAIL] cannot read {PATH}: {e}")
        return 1
    items = doc.get("items") if isinstance(doc, dict) else None
    if not isinstance(items, list):
        print("[FAIL] BACKLOG.json has no 'items' list")
        return 1
    if len(items) < MIN_ITEMS:
        errs.append(f"only {len(items)} items (need >= {MIN_ITEMS})")
    ids, slugs, titles = Counter(), Counter(), Counter()
    for it in items:
        ids[it.get("id")] += 1
        slugs[it.get("slug")] += 1
        titles[norm(it.get("title", ""))] += 1
    for k, n in ids.items():
        if n > 1:
            errs.append(f"duplicate id {k} x{n}")
    for k, n in slugs.items():
        if n > 1:
            errs.append(f"duplicate slug {k} x{n}")
    for k, n in titles.items():
        if n > 1:
            errs.append(f"duplicate title '{k}' x{n}")
    known = set(ids)
    graph = {}
    for it in items:
        i = it.get("id", "?")
        for f in REQUIRED:
            if f not in it:
                errs.append(f"{i}: missing field {f}")
        if not re.fullmatch(r"ASC-\d{3,4}", str(it.get("id", ""))):
            errs.append(f"{i}: bad id format")
        for f in TEXT:
            if len(str(it.get(f, "")).strip()) < (12 if f == "title" else 25):
                errs.append(f"{i}: field {f} too short to be meaningful")
        if it.get("area") not in AREAS:
            errs.append(f"{i}: area {it.get('area')!r} not in {AREAS}")
        if it.get("priority") not in PRIOS:
            errs.append(f"{i}: priority {it.get('priority')!r}")
        if it.get("effort") not in EFFORTS:
            errs.append(f"{i}: effort {it.get('effort')!r}")
        if it.get("status") not in STATUSES:
            errs.append(f"{i}: status {it.get('status')!r}")
        if it.get("where") not in WHERE:
            errs.append(f"{i}: where {it.get('where')!r}")
        if not str(it.get("concept", "")).strip():
            errs.append(f"{i}: empty concept")
        for b in ("touches_live", "needs_owner", "cloud_only"):
            if not isinstance(it.get(b), bool):
                errs.append(f"{i}: {b} must be true/false")
        if it.get("touches_live") and not it.get("needs_owner"):
            errs.append(f"{i}: touches_live items always need the owner's yes (needs_owner true)")
        if it.get("needs_owner") and len(str(it.get("owner_ask", "")).strip()) < 10:
            errs.append(f"{i}: needs_owner without a clear owner_ask")
        if it.get("cloud_only") and (it.get("touches_live") or it.get("needs_owner") or it.get("where") not in ("cloud", "site")):
            errs.append(f"{i}: cloud_only contradicts touches_live / needs_owner / where")
        deps = it.get("dependencies", [])
        if not isinstance(deps, list):
            errs.append(f"{i}: dependencies must be a list")
            deps = []
        for d in deps:
            if d == i:
                errs.append(f"{i}: depends on itself")
            elif d not in known:
                errs.append(f"{i}: dependency {d} does not exist")
        graph[i] = [d for d in deps if d in known and d != i]
        if it.get("status") == "done":
            dn = it.get("done") or {}
            for f in ("commit", "date", "evidence"):
                if not str(dn.get(f, "")).strip():
                    errs.append(f"{i}: done without done.{f}")
            if "--git" in argv and dn.get("commit"):
                r = subprocess.run(["git", "-C", ROOT, "cat-file", "-e", f"{dn['commit']}^{{commit}}"], capture_output=True)
                if r.returncode != 0:
                    errs.append(f"{i}: done.commit {dn['commit']} not found in git")
    # cycles (iterative DFS)
    state = {}
    for start in graph:
        if state.get(start):
            continue
        stack = [(start, iter(graph[start]))]
        state[start] = 1
        while stack:
            node, it_ = stack[-1]
            nxt = next(it_, None)
            if nxt is None:
                state[node] = 2
                stack.pop()
            elif state.get(nxt) == 1:
                errs.append(f"dependency cycle through {node} -> {nxt}")
            elif not state.get(nxt):
                state[nxt] = 1
                stack.append((nxt, iter(graph[nxt])))
    defined = concepts_in_doc()
    used = Counter(it.get("concept") for it in items)
    if defined is None:
        warns.append("docs/ASCENSION.md not found: concept names not cross-checked")
    else:
        for c in sorted(used):
            if c not in defined:
                errs.append(f"concept {c} is used by items but not defined in docs/ASCENSION.md")
    # counts
    print(f"BACKLOG.json: {len(items)} items")
    print("by area:     " + ", ".join(f"{a} {n}" for a, n in sorted(Counter(x.get('area') for x in items).items(), key=lambda kv: -kv[1])))
    print("by priority: " + ", ".join(f"{p} {Counter(x.get('priority') for x in items).get(p, 0)}" for p in PRIOS))
    print("by effort:   " + ", ".join(f"{e} {Counter(x.get('effort') for x in items).get(e, 0)}" for e in EFFORTS))
    print("by status:   " + ", ".join(f"{s} {n}" for s, n in Counter(x.get('status') for x in items).items()))
    print(f"touches_live {sum(1 for x in items if x.get('touches_live'))}, needs_owner {sum(1 for x in items if x.get('needs_owner'))}, "
          f"cloud_only {sum(1 for x in items if x.get('cloud_only'))}, concepts {len(used)}")
    for w in warns:
        print("[WARN] " + w)
    if errs:
        for e in errs[:200]:
            print("[FAIL] " + e)
        print(f"[FAIL] {len(errs)} problem(s)")
        return 1
    print("[OK] backlog valid")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
