"""The whole private vault as one small file for the second brain (owner 2026-12-30: "Is there a visual obsidian? I just see notes no visual", then his
recording: "I want this exact model"): every note, the area and folder it belongs to, its date, one line of it, and every [[link]]. It stays INSIDE the private
vault, .olympus/map.json; renaissance/second-brain.html reads it with the key on that device (os/notes.js vaultMap()) and works out all the shapes itself. It is NEVER
written into this repo or the site (write() refuses a folder in here). Without a key the page shows the public trading map (kgraph.json) instead.

    python tools/vault_map.py /path/to/vault         under a second; nothing is written when nothing changed
tools/obsidian_push.py does it every night after the brain. File: a = areas [name], g = folders [name, area], n = notes [title, folder, links, date, one line, path], e = links, flat.
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import kgraph_build as KB  # noqa: E402

REL = ".olympus/map.json"
AREAS = ["Trading", "Videos", "Research", "Money", "Claude", "Talks", "Core"]      # the order = the place in the brain (brain/shape.js): front, cerebellum, back, temple, crown, stem, top
ZEUS = {"Trades": ("Trades", 0), "Days": ("Days", 0), "Weeks": ("Weeks and months", 0), "Months": ("Weeks and months", 0), "Strategies": ("Strategies", 0), "Accounts": ("Accounts", 0),
        "Lessons": ("Lessons and rules", 0), "Rules": ("Lessons and rules", 0), "News": ("News and markets", 0), "Markets": ("News and markets", 0), "Research": ("Research", 2),
        "Families": ("Research", 2), "Findings": ("Findings", 2), "Decide": ("Decisions", 3), "Business": ("Business", 3), "Apps": ("Dashboards", 6)}
CLAUDE = {"Chats": ("Talks", 5), "Log": ("Claude's days", 4), "Strategies": ("Strategies", 0)}


def folder_of(rel: str) -> tuple:
    """-> (folder name, area)"""
    top, _, rest = rel.partition("/")
    sub = rest.split("/")[0] if "/" in rest else ""
    if top == "ZEUS Brain":
        return ZEUS.get(sub, ("Core", 6))
    if top == "Claude":
        if not sub and re.search(r"money|income|agency|email|bank", rest, re.I) or re.search(r"edith|email|agency|income", sub, re.I):
            return "Money", 3
        return CLAUDE.get(sub, ("Claude", 4) if sub or "Home" not in rest else ("Core", 6))
    if top == "Video library":
        return (sub, 1) if sub else (("Core", 6) if "Home" in rest else (re.sub(r" \((all|what they teach)\)\.md$", "", rest), 1))
    return ("Your days", 6) if top == "Journal" else ("Your notes", 6)


def read(vault: str):
    """-> notes [{title, folder, area, line, date, path}], links [(a, b)] a < b"""
    files = []
    for dp, dns, fns in os.walk(vault):
        dns[:] = [d for d in dns if not d.startswith(".")]
        files += [os.path.relpath(os.path.join(dp, f), vault).replace(os.sep, "/") for f in fns if f.endswith(".md") and not f.startswith(".")]
    files.sort()
    by_path = {p[:-3].lower(): i for i, p in enumerate(files)}
    by_name: dict = {}
    for i in sorted(range(len(files)), key=lambda i: files[i].count("/")):
        by_name.setdefault(files[i].rsplit("/", 1)[-1][:-3].lower(), i)
    notes, links = [], set()
    for i, p in enumerate(files):
        with open(os.path.join(vault, p), encoding="utf-8", errors="replace") as fh:
            text = fh.read().replace("\r\n", "\n")
        fm = KB.FRONT.match(text)
        front, body = (fm.group(1), text[fm.end():]) if fm else ("", text)
        stem, (folder, area) = p.rsplit("/", 1)[-1][:-3], folder_of(p)
        d = re.search(r'^(?:date|added|published):\s*"?(\d{4}-\d{2}-\d{2})', front, re.M) or re.search(r"(\d{4}-\d{2}-\d{2})", stem)
        h1 = next((KB.plain(x[2:]) for x in body.split("\n") if x.startswith("# ")), "")
        slug = re.match(r"ZEUS Brain/(Research|Decide|Trades|Rules)/", p)
        title = KB.clip(h1.replace(" ET", "") if h1 and slug else stem, 80)
        notes.append({"title": title, "folder": folder, "area": area, "line": KB.clip(KB.summary_of(body).replace("\\", ""), 140), "date": d.group(1) if d else "", "path": p})
        for m in KB.LINK.finditer(body):
            t = m.group(1).strip().rstrip("\\").removesuffix(".md").lower()
            j = by_path.get(t, by_name.get(t.rsplit("/", 1)[-1]))
            if j is not None and j != i:
                links.add((min(i, j), max(i, j)))
    return notes, sorted(links)


def build(vault: str) -> dict:
    notes, links = read(vault)
    deg = KB.rows_of(notes, links)
    folders = sorted({(n["area"], n["folder"]) for n in notes})
    ix = {f: i for i, f in enumerate(folders)}
    return {"v": 2, "kind": "olympus-vault-map", "note": "private: every note of this vault and its links (tools/vault_map.py)", "a": AREAS, "g": [[f, a] for a, f in folders],
            "n": [[n["title"], ix[n["area"], n["folder"]], deg[i], n["date"], n["line"], n["path"]] for i, n in enumerate(notes)], "e": [x for ab in links for x in ab]}


def write(vault: str, data: dict) -> bool:
    """True when the file changed. Never into this repo: it is public."""
    vault = os.path.realpath(vault)
    if os.path.commonpath([vault, os.path.realpath(ROOT)]) == os.path.realpath(ROOT):
        raise ValueError("the vault map is private: not into the Olympus repo")
    out, text = os.path.join(vault, REL), KB.dumps(data)
    try:
        with open(out, encoding="utf-8") as fh:
            if fh.read() == text:
                return False
    except OSError:
        pass
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out + ".new", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(out + ".new", out)
    return True


def main(argv=None) -> int:
    where = [a for a in (sys.argv[1:] if argv is None else argv) if not a.startswith("--")]
    if len(where) != 1 or not os.path.isdir(where[0]):
        print(__doc__)
        return 2
    data = build(where[0])
    new = write(where[0], data)
    print(f"vault map: {len(data['n'])} notes, {len(data['e']) // 2} links, {len(KB.dumps(data).encode()) // 1024} KB, {'written' if new else 'nothing new'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
