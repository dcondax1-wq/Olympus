"""The whole private vault as one small file for the second brain (owner 2026-12-30: "Is there a visual obsidian? I just see notes no visual", then his
recording: "I want this exact model"): every note, the area and folder it belongs to, its date, one line of it, and every [[link]]. It stays INSIDE the private
vault, .olympus/map.json; renaissance/second-brain.html reads it with the key on that device (os/notes.js vaultMap()) and works out all the shapes itself. It is NEVER
written into this repo or the site (write() refuses a folder in here). Without a key the page shows the public trading map (kgraph.json) instead.

    python tools/vault_map.py /path/to/vault         under a second; nothing is written when nothing changed
tools/obsidian_push.py does it every night after the brain. File: a = areas [name], g = folders [name, area], n = notes [title, folder, links, date, one line, path], e = links, flat.

Beside it .olympus/words.json (2027-01-02), as private as the map: the words of ALL notes in one file, so JARVIS and the brain know every note after one request (jarvis/obsidian.js).
  n = [path, # heading, its first ~700 characters, date, first 10 of its git sha, tags, open tasks, linked notes (places in n)] or null (a note that is gone; the others keep their place, so the file changes little)
  w = { word: places of the notes that hold it further down than those first lines: steps in base 36 }   so "nothing in your notes" is only ever said when it is true
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import kgraph_build as KB  # noqa: E402

REL, WORDS = ".olympus/map.json", ".olympus/words.json"
FIRST = 700                                                      # characters of a note that are kept as they are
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


# the words of a note, exactly as jarvis/obsidian.js tokens() makes them (tests/test_vault_words.mjs holds the two side by side)
STOP = set("a an and are as at be but by for from has have i in is it its me my of on or our so that the this to was we what when where which who why will with you your about did do does not no yes up out "
           "how all any can just than then them they there these those were been into over very more most also if".split())


def tokens(s: str) -> list:
    out = []
    for w in re.split(r"[^a-z0-9]+", re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFKD", s.lower()))):
        if len(w) < 2 or w in STOP:
            continue
        if len(w) > 4 and w.endswith("ies"):
            w = w[:-3] + "y"
        elif len(w) > 4 and w.endswith("ing"):
            w = w[:-3]
        elif len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        out.append(w)
    return out


def _b36(n: int) -> str:
    s = ""
    while True:
        n, r = divmod(n, 36)
        s = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + s
        if not n:
            return s


def first_lines(body: str) -> str:
    """the top of a note as plain lines: no marks, no lines that are only links, no code"""
    out, size = [], 0
    for ln in re.sub(r"%%.*?%%|```.*?```", "", body, flags=re.S).split("\n"):
        if re.match(r"^\s*(?:[-*+]\s+)?(?:!?\[\[[^\]]+\]\][ \t,|]*)+$", ln) or re.match(r"^[\s|:*_=~-]*$", ln):
            continue
        t = KB.plain(re.sub(r"^\s*(?:#{1,6}\s+|[-*+]\s+(?:\[[ xX/-]\]\s+)?)", "", ln)).strip(" |")
        if not t:
            continue
        if size + len(t) > FIRST:
            t = KB.clip(t, FIRST - size) if FIRST - size > 40 else ""
        if t:
            out.append(t)
        size += len(t) + 1
        if size >= FIRST - 40 or not t:
            break
    return "\n".join(out)


def words(vault: str, data: dict | None = None) -> dict:
    """all notes' words as one file (see the top). data = build(vault), when it is there already"""
    data = data or build(vault)
    paths, old = [n[5] for n in data["n"]], []
    try:
        with open(os.path.join(vault, WORDS), encoding="utf-8") as fh:
            old = [(n[0] if n else None) for n in json.load(fh)["n"]]
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        pass
    here = set(paths)
    kept = [p if p in here else None for p in old]
    if kept.count(None) > max(50, len(kept) // 5):               # too many empty places: once all anew
        kept = []
    have = set(kept)
    order = kept + [p for p in paths if p not in have]
    place = {p: i for i, p in enumerate(order) if p}
    links: dict = {}
    for a, b in zip(data["e"][::2], data["e"][1::2]):
        links.setdefault(paths[a], []).append(place[paths[b]])
        links.setdefault(paths[b], []).append(place[paths[a]])
    date = {n[5]: n[3] for n in data["n"]}
    rows, deep = [], {}
    for i, p in enumerate(order):
        if not p:
            rows.append(None)
            continue
        with open(os.path.join(vault, p), "rb") as fh:
            raw = fh.read()
        text = raw.decode("utf-8", errors="replace").replace("\r\n", "\n")
        fm = KB.FRONT.match(text)
        front, body = (fm.group(1), text[fm.end():]) if fm else ("", text)
        body = body[:300000]
        h1 = next((KB.clip(KB.plain(x[2:]), 120) for x in body.split("\n") if x.startswith("# ")), "")
        tags = list(dict.fromkeys(t.lower() for t in re.findall(r"(?:^|\s)#([A-Za-z][\w/-]{1,40})", body)))
        m = re.search(r"^tags:[ \t]*(.*(?:\n[ \t]*-[ \t].*)*)", front, re.M)
        tags = (re.findall(r"[A-Za-z][\w/-]{1,40}", m.group(1).lower()) if m else []) + tags
        tasks = [KB.clip(t.strip(), 300) for t in re.findall(r"^\s*[-*+]\s+\[ \]\s+(.+)$", body, re.M)][:40]
        top = first_lines(body)
        rows.append([p, h1, top, date[p], hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()[:10], list(dict.fromkeys(tags))[:20], tasks, sorted(links.get(p, []))[:80]])
        known = set(tokens(" ".join([top, h1, p.rsplit("/", 1)[-1][:-3], *tags])))
        for t in set(tokens(body)) - known:
            if len(t) <= 24:
                deep.setdefault(t, []).append(i)
    w = {}
    for t in sorted(deep):
        L = deep[t]
        w[t] = " ".join(_b36(b - a) for a, b in zip([0] + L, L))
    return {"v": 1, "kind": "olympus-vault-words", "note": "private: the words of every note of this vault (tools/vault_map.py)", "n": rows, "w": w}


def words_text(data: dict) -> str:
    """one note and one word a line: small changes stay small in the vault's history"""
    j = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))  # noqa: E731
    head = j({k: v for k, v in data.items() if k not in ("n", "w")})[:-1]
    return head + ',\n"n":[\n' + ",\n".join(map(j, data["n"])) + '\n],\n"w":{\n' + ",\n".join(f"{j(k)}:{j(v)}" for k, v in data["w"].items()) + "\n}}\n"


def write(vault: str, data: dict) -> bool:
    """True when the file changed. Never into this repo: it is public."""
    return _put(vault, REL, KB.dumps(data))


def write_words(vault: str, data: dict) -> bool:
    """the same for the words, with the same guard"""
    return _put(vault, WORDS, words_text(data))


def _put(vault: str, rel: str, text: str) -> bool:
    vault = os.path.realpath(vault)
    if os.path.commonpath([vault, os.path.realpath(ROOT)]) == os.path.realpath(ROOT):
        raise ValueError("the vault map is private: not into the Olympus repo")
    out = os.path.join(vault, rel)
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
    w = words(where[0], data)
    write_words(where[0], w)
    print(f"vault words: {sum(1 for n in w['n'] if n)} notes, {len(w['w'])} words further down, {len(words_text(w).encode()) // 1024} KB")
    print(f"vault map: {len(data['n'])} notes, {len(data['e']) // 2} links, {len(KB.dumps(data).encode()) // 1024} KB, {'written' if new else 'nothing new'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
