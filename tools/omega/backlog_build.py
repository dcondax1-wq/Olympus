#!/usr/bin/env python3
"""Project Omega backlog builder: validates docs/omega/backlog_src.py and writes the three outputs.

  python tools/omega/backlog_build.py          validate + write
  python tools/omega/backlog_build.py --check  validate only (exit 1 on any error, writes nothing)

Writes:
  docs/omega/backlog.json                      every objective, all fields (private repo copy)
  docs/omega/DEVELOPMENT_BACKLOG.md            readable list grouped by department
  tools/web_public/omega/data/backlog.json     PUBLIC-SAFE copy for the development-center page

Fails (exit 1) on: duplicate id, missing / empty field, bad dept, dangling dep or @key, dependency cycle, fewer than MIN_ITEMS items,
a `done` item without an existing repo path as evidence, a path named in `plan` that is neither in the repo nor marked `new:path`,
a research program (docs/omega/research_src.py) or a named project with no objective, a public copy that leaks a forbidden word.

Docs/tools only: this never touches engine/, live configs or control/.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(ROOT)
try:
    import engine  # noqa: E402,F401  (engine/__init__ installs engine.nowindow: git never opens a console on the PC)
except ImportError:
    pass
OMEGA = os.path.join(ROOT, "docs", "omega")
MIN_ITEMS = 500
PUBLIC_MAX_BYTES = 400 * 1024

DEPTS = {  # code: (name, planning-estimate hours)
    "EDGE": ("Edge discovery", 1800),
    "MICRO": ("Microstructure / order flow", 1000),
    "AI": ("AI / adaptive research", 1200),
    "GFX": ("Graphics / HUD / interface", 1200),
    "DATA": ("Data engineering", 700),
    "RISK": ("Risk / capital / payouts / scaling", 600),
    "SIM": ("Simulation / validation / criticism", 800),
    "INV": ("Inventions", 700),
}
FIELDS = ("id", "dept", "title", "purpose", "plan", "deps", "value", "effort_h", "accept", "evidence", "status", "next")
VALUES = ("H", "M", "L")
PUBLIC_KEYS = ("id", "dept", "title", "value", "effort_h", "status", "next", "accept")
FORBIDDEN_PUBLIC = [r"blitz", r"[\w.+-]+@[\w-]+\.[\w.]+", r"\b\d{6,}\b", r"\b(?:sk|pk|ghp|xox)[-_][A-Za-z0-9]{8,}"]
PATH_RE = re.compile(r"(?<![\w/.:-])((?:engine|tools|tests|research|docs|data|ninjatrader|control|scripts|agency|web_next|money_machines|tradingview)/[\w./\-]*\.\w{1,5})")
MACROS = {
    "{SURV}": "survivor rule met (net > 0 and PF >= 1.15 in all 4 periods, both placebos p < 0.05, deflated Sharpe >= 0.95 with the honest variant count) or a REJECTED row with the reason",
    "{REG}": "a row in research/registry/experiments.jsonl plus the report file it names",
    "{SHOT}": "a screenshot at 393x852 and the test or perf result recorded in docs/omega/TEST_RESULTS.md",
    "{DATA}": "a catalog row in docs/data_catalog.json (first/last date, rows, sha256, status) plus the test that checks it",
    "{PROTO}": "pre-registered before the first run (spec committed first), picked on 2026 Jan-Jun, checked on Jul-Dec 4 and 2021-25 where the data exist, costs in (1 tick per fill + $1.90 per MNQ round turn)",
}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def tracked_files():
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, timeout=60).stdout
        return set(out.split("\n"))
    except Exception:
        return set()


def expand(s):
    for k, v in MACROS.items():
        s = s.replace(k, v)
    return s


def build(write=True):
    src = load("backlog_src", os.path.join(OMEGA, "backlog_src.py"))
    raw = list(src.OBJECTIVES)
    errors, warns = [], []
    tracked = tracked_files()

    def exists(p):
        return p in tracked or os.path.exists(os.path.join(ROOT, p))

    # resolve @keys
    keymap = {}
    for o in raw:
        if o.get("key"):
            if o["key"] in keymap:
                errors.append("duplicate key %s" % o["key"])
            keymap[o["key"]] = o["id"]
    items, seen = [], set()
    for o in raw:
        oid = o.get("id", "?")
        for f in FIELDS:
            if f not in o or (f not in ("deps", "next") and o[f] in (None, "", [], ())):
                errors.append("%s: missing field %s" % (oid, f))
        if oid in seen:
            errors.append("duplicate id %s" % oid)
        seen.add(oid)
        if o.get("dept") not in DEPTS:
            errors.append("%s: bad dept %r" % (oid, o.get("dept")))
        elif not oid.startswith(o["dept"] + "-"):
            errors.append("%s: id prefix does not match dept %s" % (oid, o["dept"]))
        if not isinstance(o.get("plan"), list) or not (2 <= len(o["plan"]) <= 4):
            errors.append("%s: plan must be a list of 2-4 steps" % oid)
        v = (o.get("value") or "")
        if not v or v[0] not in VALUES or ":" not in v:
            errors.append("%s: value must look like 'H: why'" % oid)
        if not isinstance(o.get("effort_h"), (int, float)) or o["effort_h"] <= 0:
            errors.append("%s: effort_h must be > 0" % oid)
        st = o.get("status", "")
        if not (st in ("todo", "in_progress", "done") or st.startswith("blocked: ")):
            errors.append("%s: bad status %r" % (oid, st))
        deps = []
        for d in o.get("deps", []):
            if d.startswith("@"):
                if d[1:] not in keymap:
                    errors.append("%s: dangling dep key %s" % (oid, d))
                else:
                    deps.append(keymap[d[1:]])
            else:
                deps.append(d)
        item = {k: o.get(k) for k in FIELDS}
        item["deps"] = deps
        for f in ("purpose", "accept", "evidence", "next"):
            if isinstance(item[f], str):
                item[f] = expand(item[f])
        item["plan"] = [expand(s) for s in (o.get("plan") or [])]
        item["program"] = o.get("program", "")
        item["key"] = o.get("key") or ""
        if not item["next"] and item["plan"]:
            item["next"] = "Start: " + item["plan"][0]
        # path checks
        for step in item["plan"]:
            scan = re.sub(r"new:[\w./\-]+", "", step)
            for m in PATH_RE.finditer(scan):
                if not exists(m.group(1)):
                    errors.append("%s: plan names a path that is not in the repo (use new:path if it is to be created): %s" % (oid, m.group(1)))
        scan_next = re.sub(r"new:[\w./\-]+", "", item["next"] or "")
        for m in PATH_RE.finditer(scan_next):
            if not exists(m.group(1)):
                errors.append("%s: next names a path that is not in the repo (use new:path if it is to be created): %s" % (oid, m.group(1)))
        if st == "done":
            ev = [m.group(1) for m in PATH_RE.finditer(item["evidence"] or "")]
            if not ev or not any(exists(p) for p in ev):
                errors.append("%s: status done needs an existing repo path in evidence" % oid)
            elif not all(exists(p) for p in ev):
                errors.append("%s: done evidence cites a missing path" % oid)
        items.append(item)
    ids = {i["id"] for i in items}
    for i in items:
        for d in i["deps"]:
            if d not in ids:
                errors.append("%s: dangling dep %s" % (i["id"], d))
            if d == i["id"]:
                errors.append("%s: depends on itself" % d)
    # cycle check
    graph = {i["id"]: [d for d in i["deps"] if d in ids] for i in items}
    state = {}

    def visit(n, stack):
        if state.get(n) == 2:
            return
        if state.get(n) == 1:
            errors.append("dependency cycle through %s" % n)
            return
        state[n] = 1
        for m in graph[n]:
            visit(m, stack + [n])
        state[n] = 2

    sys.setrecursionlimit(10000)
    for n in graph:
        visit(n, [])
    if len(items) < MIN_ITEMS:
        errors.append("only %d objectives, need >= %d" % (len(items), MIN_ITEMS))
    titles = {}
    for i in items:
        t = re.sub(r"\W+", " ", i["title"].lower()).strip()
        if t in titles:
            errors.append("%s and %s have the same title (merge them)" % (titles[t], i["id"]))
        titles[t] = i["id"]

    # coverage of programs and projects
    try:
        rs = load("research_src", os.path.join(OMEGA, "research_src.py"))
        need = {p["id"] for p in rs.PROGRAMS}
        have = {i["program"] for i in items if i["program"]} | {x for i in items for x in re.findall(r"\bR\d\d\b", i["program"])}
        for r in sorted(need - have):
            errors.append("research program %s has no objective (set program='%s')" % (r, r))
        if len(need) != 40:
            errors.append("research_src has %d programs, expected 40" % len(need))
        projects = list(rs.PROJECTS)
        hp = " ".join(i["program"] for i in items)
        for p in projects:
            if p not in hp:
                errors.append("named project %s has no objective (set program='%s')" % (p, p))
    except Exception as e:  # pragma: no cover
        errors.append("research_src.py: %s" % e)

    # totals
    per = {}
    for d in DEPTS:
        its = [i for i in items if i["dept"] == d]
        per[d] = {"name": DEPTS[d][0], "count": len(its), "hours": sum(i["effort_h"] for i in its), "planning_hours": DEPTS[d][1],
                  "done": sum(1 for i in its if i["status"] == "done"),
                  "in_progress": sum(1 for i in its if i["status"] == "in_progress"),
                  "blocked": sum(1 for i in its if i["status"].startswith("blocked")),
                  "todo": sum(1 for i in its if i["status"] == "todo")}
    # public copy
    pub_items = []
    for i in items:
        blob = json.dumps(i, ensure_ascii=False).lower()
        if "blitz" in blob:
            continue
        pub_items.append({k: i[k] for k in PUBLIC_KEYS})
    pub_per = {}
    for d in DEPTS:
        its = [i for i in pub_items if i["dept"] == d]
        pub_per[d] = {"name": DEPTS[d][0], "count": len(its), "hours": sum(i["effort_h"] for i in its), "planning_hours": DEPTS[d][1],
                      "done": sum(1 for i in its if i["status"] == "done"),
                      "in_progress": sum(1 for i in its if i["status"] == "in_progress")}
    public = {"v": 1, "what": "Project Omega development backlog (public-safe copy: no accounts, no private strategy names)",
              "note": "effort_h and planning_hours are planning ESTIMATES, not completed hours",
              "totals": {"count": len(pub_items), "hours": sum(i["effort_h"] for i in pub_items), "planning_hours": sum(v[1] for v in DEPTS.values()),
                         "done": sum(v["done"] for v in pub_per.values()), "in_progress": sum(v["in_progress"] for v in pub_per.values())},
              "departments": pub_per, "items": pub_items}
    pub_txt = json.dumps(public, ensure_ascii=False, separators=(",", ":"))
    for pat in FORBIDDEN_PUBLIC:
        m = re.search(pat, pub_txt, re.I)
        if m:
            errors.append("public copy leaks %r (%s)" % (pat, m.group(0)[:40]))
    if len(pub_txt.encode("utf-8")) > PUBLIC_MAX_BYTES:
        errors.append("public copy is %d bytes, limit %d" % (len(pub_txt.encode("utf-8")), PUBLIC_MAX_BYTES))

    print("Omega backlog: %d objectives, %d hours of estimates (planning budget %d h)" % (
        len(items), sum(i["effort_h"] for i in items), sum(v[1] for v in DEPTS.values())))
    print("%-6s %-38s %5s %8s %8s  done/prog/blocked" % ("dept", "name", "items", "hours", "budget"))
    for d, p in per.items():
        print("%-6s %-38s %5d %8d %8d  %d/%d/%d" % (d, p["name"], p["count"], p["hours"], p["planning_hours"], p["done"], p["in_progress"], p["blocked"]))
    print("public copy: %d items, %d bytes" % (len(pub_items), len(pub_txt.encode("utf-8"))))
    for w in warns:
        print("WARN", w)
    if errors:
        for e in errors[:80]:
            print("ERROR", e)
        print("%d error(s)" % len(errors))
        return 1
    if not write:
        return 0
    full = {"v": 1, "what": "Project Omega development backlog, source docs/omega/backlog_src.py (edit that, then run tools/omega/backlog_build.py)",
            "note": "effort_h is a planning ESTIMATE, not completed hours", "departments": per, "items": items}
    with open(os.path.join(OMEGA, "backlog.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(full, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.makedirs(os.path.join(ROOT, "tools", "web_public", "omega", "data"), exist_ok=True)
    with open(os.path.join(ROOT, "tools", "web_public", "omega", "data", "backlog.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(pub_txt + "\n")
    with open(os.path.join(OMEGA, "DEVELOPMENT_BACKLOG.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(render_md(items, per))
    print("wrote docs/omega/backlog.json, docs/omega/DEVELOPMENT_BACKLOG.md, tools/web_public/omega/data/backlog.json")
    return 0


def render_md(items, per):
    out = ["# Project Omega: development backlog", "",
           "Generated by `python tools/omega/backlog_build.py` from `docs/omega/backlog_src.py`. **Edit the source, not this file.**",
           "Hours are planning ESTIMATES (build + run hours x the uniform validation factor in backlog_src.py), never completed hours. Status `done` appears only where the repo already holds the evidence (path cited).", "",
           "| Dept | Name | Objectives | Estimated hours | Planning budget | done | in progress | blocked |", "|---|---|---|---|---|---|---|---|"]
    for d, p in per.items():
        out.append("| %s | %s | %d | %d | %d | %d | %d | %d |" % (d, p["name"], p["count"], p["hours"], p["planning_hours"], p["done"], p["in_progress"], p["blocked"]))
    out.append("| | **Total** | **%d** | **%d** | **%d** | **%d** | **%d** | **%d** |" % (
        sum(p["count"] for p in per.values()), sum(p["hours"] for p in per.values()), sum(p["planning_hours"] for p in per.values()),
        sum(p["done"] for p in per.values()), sum(p["in_progress"] for p in per.values()), sum(p["blocked"] for p in per.values())))
    out.append("")
    for d, p in per.items():
        out += ["## %s: %s (%d objectives, %d h estimated)" % (d, p["name"], p["count"], p["hours"]), ""]
        for i in items:
            if i["dept"] != d:
                continue
            out.append("### %s %s" % (i["id"], i["title"]))
            if i.get("key"):
                out.append("- **Key:** `%s` (other docs and `deps` refer to it as @%s)" % (i["key"], i["key"]))
            out.append("- **Status:** %s | **Value:** %s | **Effort:** %s h | **Deps:** %s%s" % (
                i["status"], i["value"], i["effort_h"], ", ".join(i["deps"]) or "none", (" | **Program:** " + i["program"]) if i["program"] else ""))
            out.append("- **Purpose:** " + i["purpose"])
            out.append("- **Plan:** " + " ".join("(%d) %s" % (n + 1, s) for n, s in enumerate(i["plan"])))
            out.append("- **Accept:** " + i["accept"])
            out.append("- **Evidence:** " + i["evidence"])
            out.append("- **Next:** " + i["next"])
            out.append("")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    sys.exit(build(write="--check" not in sys.argv))
