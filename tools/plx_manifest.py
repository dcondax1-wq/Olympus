"""The list of planner parts (tools/web_public/renaissance/plx/manifest.json), made from the part files themselves (wave 12-26, p-host).

    python tools/plx_manifest.py            show what the list would be, write nothing
    python tools/plx_manifest.py --apply    write it (after tools/bump_versions.py: each part's ?v= is a fingerprint of its file)
    python tools/plx_manifest.py --check    exit 1 when the list is out of date

A part = a plx/*.js file whose default export has id, title and slots (or page). sample.js and the host's own files are never listed.
Reads the files with node (no part code runs beyond its top level). A file that cannot be read that way is named and left out, exit 1.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLX = os.path.join(ROOT, "tools", "web_public", "renaissance", "plx")
OWN = {"host.js", "plxcore.js", "dev.js", "dev-data.js", "sample.js", "snaps.js"}
NODE = """
const { pathToFileURL } = require('url'); const files = JSON.parse(process.argv[1]), out = {};
const noop = new Proxy(function () {}, { get: (t, k) => (k === Symbol.toPrimitive ? () => '' : noop), apply: () => noop, construct: () => noop });
for (const k of ['window', 'document', 'localStorage', 'sessionStorage', 'matchMedia', 'addEventListener', 'removeEventListener', 'dispatchEvent', 'requestAnimationFrame', 'location', 'history', 'screen', 'MutationObserver', 'ResizeObserver', 'IntersectionObserver', 'Audio', 'HTMLElement', 'customElements']) if (!(k in globalThis)) globalThis[k] = noop;
(async () => { for (const f of files) { try { const m = (await import(pathToFileURL(f).href)).default;
  out[f] = m && typeof m === 'object' ? { id: m.id, title: m.title, line: m.line, slots: m.slots || [], order: m.order, page: typeof m.page === 'function', fold: m.fold, hours: m.hours } : null; } catch (e) { out[f] = { error: String(e && e.message || e) }; } }
  process.stdout.write(JSON.stringify(out)); process.exit(0); })();
"""


def build(plx: str = PLX) -> tuple[dict, list]:
    files = sorted(f for f in os.listdir(plx) if f.endswith(".js") and f not in OWN)
    files = [f for f in files if "export default" in open(os.path.join(plx, f), encoding="utf-8").read()]
    paths = [os.path.join(plx, f) for f in files]
    if not paths:
        return {"v": 1, "modules": []}, []
    r = subprocess.run(["node", "-e", NODE, json.dumps(paths)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode or not r.stdout:
        return {"v": 1, "modules": []}, [f"node could not read the parts: {r.stderr.strip()[-400:]}"]
    got, mods, bad = json.loads(r.stdout), [], []
    for f, p in zip(files, paths):
        m = got.get(p)
        if not m:
            continue                       # a helper file that only mentions "export default"
        if m.get("error") or not m.get("id"):
            bad.append(f"{f}: {m.get('error') or 'its default export is not a part'}")
            continue
        with open(p, "rb") as fh:
            tag = int(hashlib.sha1(fh.read().replace(b"\r\n", b"\n")).hexdigest()[:7], 16)
        row = {"id": m["id"], "title": m.get("title") or m["id"], "line": m.get("line") or "", "src": f"./{f}?v={tag}", "slots": m["slots"],
               "order": m["order"] if isinstance(m.get("order"), (int, float)) else 50, "page": bool(m.get("page"))}
        if isinstance(m.get("fold"), bool):
            row["fold"] = m["fold"]
        if isinstance(m.get("hours"), list) and len(m["hours"]) == 2:
            row["hours"] = m["hours"]
        if any(x["id"] == row["id"] for x in mods):
            bad.append(f"{f}: the id {row['id']} is taken by another file")
            continue
        mods.append(row)
    mods.sort(key=lambda x: (x["order"], x["id"]))
    return {"v": 1, "modules": mods}, bad


def main(argv: list) -> int:
    new, bad = build()
    text = json.dumps(new, indent=1, ensure_ascii=False) + "\n"
    path = os.path.join(PLX, "manifest.json")
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    for m in new["modules"]:
        print(f"{m['order']:>4}  {m['id']:<12} {m['title']:<28} {' '.join(m['slots'])}{'  + page' if m['page'] else ''}")
    for b in bad:
        print("LEFT OUT  " + b)
    if "--apply" in argv and text != old:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print(f"written: {len(new['modules'])} parts")
    elif text != old:
        print("the list is out of date: python tools/plx_manifest.py --apply")
        if "--check" in argv:
            return 1
    else:
        print(f"up to date: {len(new['modules'])} parts")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
