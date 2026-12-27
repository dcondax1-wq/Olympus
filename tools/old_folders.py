"""The old app folders of the site (tools/web_public/<id>/): who still uses each one, so the owner can decide what to delete.
Reads the repo only; deletes nothing. Every folder a person can no longer open (olympus/gate-nav.js KEEP decides) is listed with proof:
which current pages load a file from it, which builders write or read it, which engine files, tests and workers name it.

    python -X utf8 tools/old_folders.py            # print the table
    python -X utf8 tools/old_folders.py --write    # also write research/wave1226/q-old-deletable.json

verdict: delete   nothing outside the old folders, the app lists and tests needs any file in it
         keep-files   the page can go, the named files must stay (a current page, a builder or the engine uses them)
         keep     a current page opens it"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(ROOT)
try:
    import engine  # noqa: E402,F401  (engine/__init__ installs engine.nowindow: git never opens a console on the PC)
except ImportError:
    pass
WEB = "tools/web_public/"
OUT = os.path.join(ROOT, "research", "wave1226", "q-old-deletable.json")
SHARED = {"assets", "olympus", "fx"}                        # libraries the current pages load, not apps
LISTS = re.compile(r"(^|/)(sw\.js|gate-catalog\.js|gate-nav\.js|apps-list\.js|apps\.js|olympus\.js|people\.json|people-core\.js|world\.json|catalog\.json|search\.json|launcher\.js|"
                   r"quiet-net\.js|manifest\.webmanifest|build_web_dashboard\.py|old_folders\.py|bump_versions\.py)$")   # name every app; a line to drop, not a use
TEXT = re.compile(r"\.(js|mjs|html|css|py|json|sh|bat|ps1|yml|yaml|md|webmanifest)$")


def keep_folders() -> set:
    src = open(os.path.join(ROOT, WEB, "olympus", "gate-nav.js"), encoding="utf-8").read()
    return set(re.search(r"var KEEP = /\^\(([^)]*)\)", src).group(1).split("|"))


def tracked() -> list:
    r = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    return [f for f in r.stdout.splitlines() if TEXT.search(f)]


def folders() -> list:
    keep = keep_folders() | SHARED
    return sorted(d for d in os.listdir(os.path.join(ROOT, WEB)) if os.path.isdir(os.path.join(ROOT, WEB, d)) and d not in keep)


def scan() -> list:
    old, web = folders(), os.path.join(ROOT, WEB)
    names = "|".join(map(re.escape, sorted(old, key=len, reverse=True)))
    # a path into the folder: "../nike/x.js", 'nike/', web_public/nike/..., root + 'nike/'; or os.path.join(WEB, "nike", "x.json")
    pat = re.compile(r"(?:(?<=['\"`(])|(?<=\.\./)|(?<=['\"`(]\./)|(?<=web_public/)|(?<=github\.io/))(" + names + r")/([\w./-]*)")
    join = re.compile(r"(?<=['\"])(" + names + r")['\"]\s*,\s*['\"]([\w.-]+\.[a-z]{2,11})['\"]")
    uses: dict = {d: {} for d in old}
    for f in tracked():
        rel = f[len(WEB):] if f.startswith(WEB) else ""
        own = rel.split("/")[0] if "/" in rel else ""
        if f.startswith(("research/", "docs/shots", "data/")) and not f.endswith(".py"):
            continue                                       # notes and results, not code
        try:
            s = open(os.path.join(ROOT, f), encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            continue
        for d, x in set(pat.findall(s)) | set(join.findall(s)):
            if d == own or (f.startswith("tools/") and not rel and x == ""):
                continue
            if x and not os.path.exists(os.path.join(web, d, x)) and x.endswith((".py", ".md")):
                continue
            uses[d].setdefault(f, set()).add(x)
    loads = shared_loads(old)
    rows = []
    for d in old:
        cur, oldp, build, eng, tests, docs, lists = [], [], [], [], [], [], []
        files, eng_files = set(), []
        for f, xs in sorted(uses[d].items()):
            real = {x for x in xs if x and not x.endswith(("/", ".html")) and os.path.isfile(os.path.join(web, d, x))}
            if LISTS.search(f):
                lists.append(f)
            elif f.startswith("tests/"):
                tests.append(f)
            elif f.startswith("docs/") or f.endswith(".md"):
                docs.append(f)
            elif f.startswith(WEB):
                top = f[len(WEB):].split("/")[0]
                if "/" in f[len(WEB):] and top in old:
                    oldp.append(f)
                elif top in SHARED or "/" not in f[len(WEB):]:
                    (cur if f in loads else oldp).append(f)
                    files |= real if f in loads else set()
                else:
                    cur.append(f)
                    files |= real
            elif f.startswith("engine/") or f == "server.py":
                eng.append(f)
                eng_files += sorted(real)
                files |= real
            else:
                build.append(f)
                files |= real
        n = [os.path.join(r, x) for r, _, fs in os.walk(os.path.join(web, d)) for x in fs]
        rows.append({"folder": d, "files": len(n), "kb": round(sum(os.path.getsize(x) for x in n) / 1024), "current_pages": cur, "builders": build, "engine": eng, "engine_loads": eng_files,
                     "tests": tests, "app_lists": lists, "docs": len(docs), "other_old_folders": sorted({x[len(WEB):].split("/")[0] for x in oldp}), "files_still_used": sorted(files),
                     "verdict": "keep-files" if files else "delete"})
    return rows


def shared_loads(old: list) -> set:
    """the shared scripts (olympus/, fx/, the site root) that a current page really loads: named by a file of a current folder, or by
    another shared script that is loaded"""
    keep, web = keep_folders(), os.path.join(ROOT, WEB)
    fs = [f for f in tracked() if f.startswith(WEB)]
    top = {f: f[len(WEB):].split("/")[0] if "/" in f[len(WEB):] else "" for f in fs}
    text = {f: open(os.path.join(ROOT, f), encoding="utf-8", errors="ignore").read() for f in fs if f.endswith((".html", ".js", ".mjs")) and top[f] not in old}
    shared = {f for f in text if (top[f] in SHARED or top[f] == "") and not LISTS.search(f)}
    have = {f for f in text if top[f] in keep}
    todo = list(have)
    while todo:
        s = text[todo.pop()]
        names = set(re.findall(r"([\w.-]+\.m?js)", s))
        for f in shared - have:
            if os.path.basename(f) in names:
                have.add(f)
                todo.append(f)
    assert os.path.isdir(web)
    return have & shared


def main() -> int:
    rows = scan()
    for r in rows:
        print(f"{r['folder']:12} {r['kb']:6} KB  {r['verdict']:10} current {len(r['current_pages'])}  builders {len(r['builders'])}  engine {len(r['engine'])}  tests {len(r['tests'])}  "
              + ", ".join(r["files_still_used"][:6]))
    if "--write" in sys.argv:
        doc = {"what": "Old app folders and who still uses them. Nothing was deleted.", "how": "python -X utf8 tools/old_folders.py --write",
               "read": "delete = only the app lists, other old folders and tests name it; keep-files = the page can go, files_still_used must stay",
               "trial": "2026-12-26: on a copy of the site without the delete folders, the 60 pages of rooms.js opened as a person asked for no missing file and threw no new error (done before the other lanes were merged in; tools and tests were not part of the trial)",
               "before_deleting": ["take the folder out of the files in app_lists (sw.js caches it by name: a missing file there breaks the offline install)",
                                   "delete or trim the tests named for it", "leave a one-line index.html that forwards to the page olympus/gate-nav.js NEWAPP names for that folder, so an old bookmark still opens (404.html does not know these names)",
                                   "delete the folders named in other_old_folders in the same commit, or fix their links"],
               "kb_delete": sum(r["kb"] for r in rows if r["verdict"] == "delete"), "rows": rows}
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=1, ensure_ascii=False)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
