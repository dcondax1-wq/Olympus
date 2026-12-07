"""ENGINE MODULE MAP (ASC-145): every engine/**/*.py carries one tag, so nobody has to guess what a module may touch.

  live       runs inside the trading bots (the import closure of live.py, lit_live.py, ninjatrader.py, second.py, account_b.py, lit.py)
  pc-report  runs on the PC but only reads and reports (status, publish, feed, health, READ-ONLY modules)
  research   offline study / learning / order-flow lab: never in the trade path
  display    builds cards, charts, text for a screen (DISPLAY ONLY)
  site       serves the phone site / PC dashboard APIs (server.py endpoints, *_api)

tools/module_tags.json is the reviewed table (module -> {tag, basis}); basis says how the tag got there: closure | docstring | name | default.
Only "default" rows still wait for a human look. READ-ONLY on engine code: this tool never edits engine/.

    python tools/module_map.py            list counts and the rows still on "default"
    python tools/module_map.py --seed     add tags for NEW modules (never changes an existing row)
    python tools/module_map.py --write    regenerate docs/ENGINE_MAP.md from the table
    python tools/module_map.py --check    exit 1 on an untagged module, an unknown tag, or a row for a module that is gone
"""
from __future__ import annotations

import ast
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(ROOT, "engine")
TAGS = os.path.join(ROOT, "tools", "module_tags.json")
DOC = os.path.join(ROOT, "docs", "ENGINE_MAP.md")
VALID = ("live", "pc-report", "research", "display", "site")
LIVE_ROOTS = ("live", "lit_live", "ninjatrader", "second", "account_b", "lit")


def modules():
    out = []
    for dp, dn, fn in os.walk(ENGINE):
        dn[:] = [d for d in dn if d != "__pycache__"]
        for f in fn:
            if f.endswith(".py") and f != "__init__.py":
                out.append(os.path.relpath(os.path.join(dp, f), ENGINE)[:-3].replace(os.sep, "."))
    return sorted(out)


def _src(mod):
    with open(os.path.join(ENGINE, *mod.split(".")) + ".py", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def imports(mod, known, lazy=False):
    """engine modules this one imports (absolute, relative, `from engine import x`)."""
    try:
        tree = ast.parse(_src(mod))
    except SyntaxError:
        return set()
    pkg = mod.rsplit(".", 1)[0] if "." in mod else ""
    found = set()

    def top(node):
        """module-level statements only: an import inside a function is lazy, not part of what the bot always loads"""
        for c in ast.iter_child_nodes(node):
            if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            yield c
            yield from top(c)
    for n in (ast.walk(tree) if lazy else top(tree)):
        names = []
        if isinstance(n, ast.Import):
            names = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            base = n.module or ""
            if n.level:
                parts = (mod.split(".")[:-1])[: max(0, len(mod.split(".")) - 1 - (n.level - 1))]
                base = ".".join(parts + ([base] if base else []))
                names = [base] + [f"{base}.{a.name}" if base else a.name for a in n.names]
            else:
                names = [base] + [f"{base}.{a.name}" for a in n.names]
                if base == "engine":
                    names += [a.name for a in n.names]
        for nm in names:
            nm = nm[len("engine."):] if nm.startswith("engine.") else nm
            if nm in known:
                found.add(nm)
    return found


def importers_outside():
    """module -> True when server.py imports it (the PC dashboard server)."""
    p = os.path.join(ROOT, "server.py")
    hit = set()
    if os.path.isfile(p):
        s = open(p, encoding="utf-8", errors="replace").read()
        for m in re.finditer(r"engine(?:\.|\s+import\s+)([a-z_0-9.]+)", s):
            hit.add(m.group(1))
    return hit


def seed_tag(mod, closure, server_uses, doc):
    if mod in closure:
        return "live", "closure"
    d = doc.upper()
    if "DISPLAY ONLY" in d:
        return "display", "docstring"
    if "RESEARCH ONLY" in d:
        return "research", "docstring"
    if "READ-ONLY" in d or "READ ONLY" in d:
        return "pc-report", "docstring"
    base = mod.split(".")[-1]
    if base.endswith("_api") or base.startswith("dash_") or base in ("lite", "live_site", "kalshi_web", "start_api"):
        return "site", "name"
    if re.search(r"(card|chart|png_|brief|narrat|view|font|style|pretty|msg_|trade_home|insta)", base):
        return "display", "name"
    if re.search(r"(report|publish|feed|heartbeat|status|health|alarm|audit|truth|recon|selftest|checklist|backup|uptime|watchdog|presence|pulse)", base):
        return "pc-report", "name"
    if re.search(r"(^of_|^of|learn|shadow|study|research|backtest|search|mc$|discovery|gamma|lab_|xray|scorecard|conflog)", base):
        return "research", "name"
    if base in server_uses:
        return "site", "name"
    return "research", "default"


def build(existing):
    mods = modules()
    known = set(mods)
    graph = {m: imports(m, known) for m in mods}
    # the roots count their lazy (in-function) imports too: live.py loads its guards on demand; deeper modules only by top-level import
    closure, todo = set(), [r for r in LIVE_ROOTS if r in known]
    for r in list(todo):
        todo += list(imports(r, known, lazy=True))
    while todo:
        m = todo.pop()
        if m in closure:
            continue
        closure.add(m)
        todo += list(graph.get(m, ()))
    srv = importers_outside()
    new = {}
    for m in mods:
        if m in existing:
            continue
        doc = ""
        try:
            doc = ast.get_docstring(ast.parse(_src(m))) or ""
        except SyntaxError:
            pass
        tag, basis = seed_tag(m, closure, srv, doc[:1500])
        new[m] = {"tag": tag, "basis": basis}
    return mods, new


def load():
    try:
        with open(TAGS, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def save(t):
    with open(TAGS, "w", encoding="utf-8") as fh:
        json.dump(dict(sorted(t.items())), fh, indent=0, sort_keys=True)
        fh.write("\n")


def problems(t=None):
    t = load() if t is None else t
    mods = modules()
    bad = [f"untagged: engine/{m.replace('.', '/')}.py" for m in mods if m not in t]
    bad += [f"unknown tag {v.get('tag')!r}: {m}" for m, v in t.items() if v.get("tag") not in VALID]
    bad += [f"row for a module that is gone: {m}" for m in t if m not in set(mods)]
    return bad


def write_doc(t):
    by = {}
    for m, v in t.items():
        by.setdefault(v["tag"], []).append((m, v["basis"]))
    lines = ["# Engine module map", "", "Generated by `python tools/module_map.py --write` from `tools/module_tags.json` (do not hand-edit this file; edit the json row, basis `default` = not yet reviewed).", "",
             "| tag | modules | meaning |", "|---|---|---|"]
    meaning = {"live": "in the trading bots' import closure", "pc-report": "PC-side, reads and reports", "research": "offline study, never in the trade path", "display": "builds a card / chart / text", "site": "serves the phone site / dashboard"}
    for k in VALID:
        lines.append(f"| {k} | {len(by.get(k, []))} | {meaning[k]} |")
    for k in VALID:
        lines += ["", f"## {k} ({len(by.get(k, []))})", ""]
        lines.append(", ".join(f"`{m}`" + ("*" if b == "default" else "") for m, b in sorted(by.get(k, []))) or "none")
    lines += ["", "`*` = tag is only the default guess, waiting for a human look.", ""]
    with open(DOC, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def main(argv):
    t = load()
    if "--seed" in argv:
        _, new = build(t)
        t.update(new)
        save(t)
        print(f"seeded {len(new)} new row(s)")
    if "--write" in argv:
        write_doc(t)
    if "--check" in argv:
        bad = problems(t)
        for b in bad:
            print(b)
        print(f"{len(bad)} problem(s)")
        return 1 if bad else 0
    counts = {k: sum(1 for v in t.values() if v["tag"] == k) for k in VALID}
    print(counts, "| default (unreviewed):", sum(1 for v in t.values() if v["basis"] == "default"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
