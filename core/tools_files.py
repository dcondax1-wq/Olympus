"""Order in his approved folders: sort, rename, date, archive, pack, compare, watch. Nothing is ever deleted and nothing is moved without his yes for exactly that list.
Every change of places is a record (kind "batch") with where each file came from, so "undo the last file moves" works after a restart too. Files that are only in the cloud are never opened, only named."""
import collections, datetime as dt, difflib, hashlib, json, os, pathlib, re, shutil, stat, struct, time, urllib.error, urllib.parse, urllib.request, zipfile, zlib
from . import context, missions, search as S, store, tools_mac, web
from .mac import hands
from .tools import Refused, call, tool
from .tools_desk import living, names

M, PROJ, PLAN = "Mac and Olympus", "Projects and coding", "Planning"
T, L_, N = {"type": "string", "maxLength": 500}, {"type": "array"}, {"type": "integer", "minimum": 1}
n_ = lambda n, w, p=None: f"{n:,} {w if n == 1 else p or w + 's'}"
size = lambda b: f"{b / 1e9:.1f} GB" if b >= 1e9 else f"{b / 1e6:.0f} MB" if b >= 1e6 else f"{max(1, round(b / 1e3))} KB" if b else "0 KB"
day = lambda t: store.nice(dt.datetime.fromtimestamp(t), "%b %d, %Y")
HALF = re.compile(r"\.(?:crdownload|part|partial|download|opdownload|filepart|tmp|aria2)$", re.I)
SHOT = re.compile(r"^(?:screen ?shot|screenshot|bildschirmfoto|cleanshot)\b|^IMG_\d+\.png$", re.I)
WHEN = re.compile(r"(?P<y>20\d\d)[-_. ]?(?P<m>[01]\d)[-_. ]?(?P<d>[0-3]\d)")


# ------------------------------------------------------------------ what is there
def look(folder=None, deep=True):
    """every file under an approved folder (or all of them): {path, name, bytes, disk, changed, used, cloud, half, link}. Links are named, never followed; nothing is opened"""
    out = []
    for root in [folder] if folder else tools_mac.roots():
        for d, dirs, files in os.walk(root):
            dirs[:] = sorted(x for x in dirs if not tools_mac.NEVER.match(x) and x != "node_modules" and not (pathlib.Path(d) / x).is_symlink()) if deep else []
            for n in sorted(files):
                p, c = pathlib.Path(d) / n, re.match(r"\.(.+)\.icloud$", n)
                if tools_mac.NEVER.match(n) and not c: continue
                try: s = p.lstat()
                except OSError: continue
                q = p.with_name(c[1]) if c else p; cloud = bool(c) or hands.H.on is True and hands.H.placeholder(str(p)); out.append({"path": str(q), "name": q.name, "bytes": s.st_size if not c else 0, "disk": 0 if cloud else min(s.st_size, s.st_blocks * 512) if hasattr(s, "st_blocks") else s.st_size, "changed": s.st_mtime, "used": max(s.st_atime, s.st_mtime), "cloud": cloud, "half": bool(HALF.search(n)) or p.with_name(n + ".part").exists() or p.with_name(n + ".crdownload").exists(), "link": os.readlink(p) if stat.S_ISLNK(s.st_mode) else ""})
                if len(out) >= 50000: return out
    return out
def rec(path): return next(iter(store.find("file", limit=1, path=str(path))), None)
def folder_of(words="", need=True):
    """an approved folder by name ("downloads", "the garden project"), or the folder of the project he is in"""
    w = re.sub(r"\b(?:the|my|this|that|folder|project|structure|approved)\b", " ", words, flags=re.I).strip()
    if w:
        for r in tools_mac.roots():
            for d in (r, *sorted(x for x in r.iterdir() if x.is_dir())) if r.is_dir() else ():
                if d.name.lower() == w.lower(): return tools_mac.inside(str(d))
        try: p = context.one("project", w, "folder")
        except Refused as e:
            if e.kind == "which" or need: raise
            p = None
    else: p = context.project()
    if p and p.get("folder"): return tools_mac.inside(p["folder"])
    if need: raise Refused("Which folder? Say its name; it has to be one you approved." if not p else f"{p['title']} has no folder yet.", "bad_input")
def projects(): return [p for p in store.find("project", limit=500) if p["status"] not in ("cancelled",) and p["scope"] == "real"]
def guess(r, extra=""):
    """the projects a file most likely belongs to, best first: [(points, project, why)]. Two with the same points = it is not clear"""
    k = rec(r["path"]); text = f"{re.sub(r'[_.-]+', ' ', r['name'])} {extra}".lower(); body = (S.body(k) if k else "")[:4000].lower(); out = []
    for p in projects():
        if not p.get("folder"): continue
        C = [c for c in store.find("contact", client=p["client"], limit=20)] if p["client"] else []; W = {w for v in (p["title"], p.get("alias") or "", *(c.get("company") or "" for c in C), *(c.get("name") or "" for c in C)) for w in context.words(v) if len(w) > 3 and w not in ("site", "website", "page", "client")}
        a, b = {w for w in W if w in text}, {w for w in W if w in body}
        if a or b: out.append((3 * len(a) + len(b), p, f"its {'name' if a else 'text'} says {names(sorted(a or b)[:2])}"))
    return sorted(out, key=lambda x: -x[0])
def clear(G): return G[0] if G and (len(G) == 1 or G[0][0] > G[1][0]) else None


# ------------------------------------------------------------------ a batch: planned, shown, done after his yes, and taken back
def free(p, taken=()):
    """a name nothing has: "a.png", "a 2.png" ..."""
    q, i = p, 2
    while str(q).lower() in taken or q.exists() or q.is_symlink(): q = p.with_name(f"{p.stem} {i}{p.suffix}"); i += 1
    return q
def propose(ctx, title, rows, skipped=(), more="", folders=False, **extra):
    """rows = [(from, to folder or whole new path, why)] -> the preview, waiting for his yes"""
    out, taken = [], set()
    for a, b, why in rows:
        a = tools_mac.inside(str(a)); b = pathlib.Path(b); s = a.stat(); same = str(a).lower() == str(b).lower() and str(a) != str(b)
        if str(a) == str(b): continue
        c = b if same else free(b, taken); tools_mac.inside(str(c), new=True) if c.parent.exists() or not same else None; taken.add(str(c).lower()); out.append({"from": str(a), "to": str(c), "bytes": s.st_size, "changed": s.st_mtime, "why": why, "asked": b.name if c != b else ""})
    skip = [{"name": n, "why": w} for n, w in skipped]; left = "" if not skip else " Left alone: " + "; ".join(f"{x['name']}, {x['why']}" for x in skip[:4]) + (f"; and {len(skip) - 4} more" if len(skip) > 4 else "") + "."
    if not out: return {"say": f"Nothing to do for \"{title}\".{left}{more}", "rows": [], "skipped": skip, **extra}
    b = store.put("batch", {"title": title, "status": "proposed", "rows": out, "skipped": skip}, by=ctx["agent"]); r = call("files_move", {"batch": b["id"]}, ctx["agent"], ctx["mission"], ctx["step"]); show = lambda x: f"{pathlib.Path(x['from']).name} -> " + ("/".join(pathlib.Path(x["to"]).parts[-2:]) if pathlib.Path(x["to"]).parent != pathlib.Path(x["from"]).parent else pathlib.Path(x["to"]).name) + (f" ({x['why']})" if x["why"] else "") + (f", because {x['asked']} is taken" if x["asked"] else "")
    return {**r, "say": f"{title}, {n_(len(out), 'folder' if folders else 'file')}:\n" + "\n".join(map(show, out[:8])) + (f"\nand {len(out) - 8} more" if len(out) > 8 else "") + f"\n{left.strip()} {more.strip()}".rstrip() + "\nDo it? I can take it all back.", "batch": b["id"], "rows": out, "skipped": skip, **extra}
def shift(a, b):
    """one move, never over something: also a change of only big and small letters, which a Mac takes for the same name"""
    a, b = pathlib.Path(a), pathlib.Path(b); b.parent.mkdir(parents=True, exist_ok=True)
    if str(a).lower() == str(b).lower(): t = a.with_name(f".{a.name}.olympus"); os.rename(a, t); os.rename(t, b); return
    if b.exists() or b.is_symlink(): raise FileExistsError(str(b))
    try: os.rename(a, b)
    except OSError as e:
        if e.errno != 18: raise
        raise Refused("that is on another disk", "failed") from None
def moved(a, b):
    """the records follow the file, so its links, its project and its history stay"""
    a, b = str(a), str(b)
    for r in store.find("file", limit=20000):
        q = r.get("path") or ""
        if q == a or q.startswith(a + os.sep): new = b + q[len(a):]; store.put("file", {"path": new, "title": pathlib.Path(new).name}, id=r["id"], by="import", keep=False); store.rekey(r["id"], new, new if r["source"] == q else None)
    for p in store.find("project", limit=500):
        q = p.get("folder") or ""
        if q == a or q.startswith(a + os.sep): store.put("project", {"folder": b + q[len(a):]}, id=p["id"], by="owner")


@tool("files_move", "Move or rename exactly these files", M, "ask", {"batch": T}, need=["batch"])
def files_move(ctx, batch):
    b = store.get(batch)
    if not b or b["kind"] != "batch" or b["status"] != "proposed": raise Refused("That list was used already.", "bad_input")
    bad = []
    for x in b["rows"]:
        try:
            a = tools_mac.inside(x["from"]); s = a.stat(); tools_mac.inside(x["to"], new=True)
            if (s.st_size, s.st_mtime) != (x["bytes"], x["changed"]) and not a.is_dir(): raise Refused("it changed since I showed it to you", "failed")
            shift(a, x["to"]); x["done"] = True; moved(a, x["to"])
        except FileExistsError: bad.append((x, "something with that name came in the meantime"))
        except FileNotFoundError: bad.append((x, "it is gone"))
        except PermissionError: bad.append((x, "macOS did not let me"))
        except (Refused, OSError) as e: bad.append((x, str(e).rstrip(".")))
    n = sum(bool(x.get("done")) for x in b["rows"]); store.put("batch", {"rows": b["rows"], "status": "done" if n else "failed", "at_time": time.time()}, id=b["id"], by="owner"); S.index(True)
    return {"say": ("Done." if n == len(b["rows"]) == 1 else f"Done, {n_(n, 'file')}." if n == len(b["rows"]) else f"{n} of {len(b['rows'])} done.") + (" Not: " + "; ".join(f"{pathlib.Path(x['from']).name}, {w}" for x, w in bad[:5]) + "." if bad else "") + (f" Say put {'it' if n == 1 else 'them'} back if that was wrong." if n else ""), "batch": b["id"], "count": f"{n} of {len(b['rows'])} done", "done": n, "failed": [x["from"] for x, _ in bad]}


@tool("files_back", "Put the files of the last batch back where they were", M, "write", {"batch": T}, hear=[r"^(?:undo|restore|take back|reverse|revert) (?:the |my )?(?:last|latest|recent)(?: approved)? (?:file |folder )?(?:moves?|organi[sz]ation|sorting|rename|renames|renaming|batch|archive|archiving)(?: batch)?(?: of files)?$", r"^(?:put|move) (?:the|my|those|these) files back(?: where they were)?$"])
def files_back(ctx, batch=""):
    b = store.get(batch) if batch else next((b for b in store.find("batch", limit=100) if b["status"] == "done"), None)
    if not b: raise Refused("I have not moved any files that are still moved.", "bad_input")
    ok, side, gone = 0, [], []
    for x in reversed(b["rows"]):
        if not x.get("done"): continue
        now, was = pathlib.Path(x["to"]), pathlib.Path(x["from"])
        if not now.exists(): hit = rec(x["to"]) or {}; gone.append(now.name); x["lost"] = True; continue
        to = was
        if was.exists() and str(was).lower() != str(now).lower(): to = free(was.with_name(f"{was.stem} (put back){was.suffix}")); side.append((was.name, to.name))
        tools_mac.inside(str(to), new=True) if to.parent.exists() else None; shift(now, to); moved(now, to); ok += 1; x.update(done=False, back=str(to))
        with_ = now.parent
        try: with_ != was.parent and not any(with_.iterdir()) and with_ not in tools_mac.roots() and store.meta(f"made:{with_}") and with_.rmdir()
        except OSError: pass
    store.put("batch", {"rows": b["rows"], "status": "undone"}, id=b["id"], by="owner"); S.index(True)
    return {"say": f"{b['title']}: {n_(ok, 'file')} back where {'it was' if ok == 1 else 'they were'}." + (" " + "; ".join(f"a new {a} is there now, so the old one stands next to it as {c}" for a, c in side) + "." if side else "") + (f" Not found any more: {names(gone)}." if gone else ""), "back": ok, "beside": [c for _, c in side], "missing": gone, "batch": b["id"]}


# ------------------------------------------------------------------ sorting
@tool("downloads_sort", "Sort new downloads to the projects they belong to; you see the list first", M, "write", {"days": N, "folder": T}, hear=[r"^(?:sort|file) (?:(?:this week|today|this month)'?s |my |the |all )*(?:new )?downloads(?: folder)?(?: (?:in|by|to|into) (?:their |the |my )?projects?)?$", r"^(?:organi[sz]e|tidy) (?:(?:this week|today|this month)'?s |the new )(?:new )?downloads(?: folder)?$"])
def downloads_sort(ctx, days=7, folder="downloads"):
    d = folder_of(folder, need=folder != "downloads")
    if not d: raise Refused("I may not look into your Downloads yet. Say: approve the Downloads folder.", "not_ready")
    L = [r for r in look(d, deep=False) if time.time() - r["changed"] < days * 86400 and not r["link"]]; rows, skip = [], []
    for r in L:
        if r["half"] or time.time() - r["changed"] < 5 and not r["bytes"]: skip.append((r["name"], "still downloading")); continue
        if r["cloud"]: skip.append((r["name"], "only in the cloud")); continue
        g = clear(G := guess(r)); rows.append((r["path"], str(pathlib.Path(g[1]["folder"]) / r["name"]), g[2])) if g else skip.append((r["name"], f"fits {names([x[1]['title'] for x in G[:2]])} equally" if G else "I see no project it belongs to"))
    return propose(ctx, "Sort the downloads", rows, skip)


@tool("shots_file", "File screenshots with the project they belong to; you see the list first", M, "write", {"files": L_, "project": T}, hear=[r"^(?:organi[sz]e|sort|file|tidy) (?:the |my |these |those |all )?(?:selected |new |three |latest |\d+ )?(?:dated )?screenshots?(?: (?:into|to|by) (?:their |the |my )?projects?(?: folders?)?)?$"])
def shots_file(ctx, files=None, project=""):
    S.index(True)
    G = files or context.given().get("files") or []; P = [store.get(g)["path"] if missions.ID.fullmatch(str(g)) and store.get(g) else g for g in G]; L = [r for r in look() if (r["path"] in P if P else SHOT.search(r["name"]) and not any(str(r["path"]).startswith(str(p["folder"]) + os.sep) for p in projects() if p.get("folder")))]
    if not L: raise Refused("I see no screenshots in your approved folders that are not filed yet.", "bad_input")
    mine = context.one("project", project, "project") if project else None; rows, skip, ask, taken = [], [], [], set()
    talks = [(c["made"], c.get("project")) for c in store.find("chat", limit=2000) if c.get("project")]; E = [e for e in store.find("event", limit=2000) if e.get("client") and e.get("start") and len(e["start"]) > 10]
    for r in sorted(L, key=lambda r: (r["changed"], r["name"])):
        if r["cloud"]: skip.append((r["name"], "only in the cloud")); continue
        t = r["changed"]; near = [q for m, q in talks if abs(m - t) < 1800]; ev = [e for e in E if dt.datetime.fromisoformat(e["start"]).timestamp() - 600 <= t <= dt.datetime.fromisoformat(e["end"]).timestamp() + 600]; g = guess(r)
        top = (3, mine, "you said so") if mine else clear(g) or next(((2, p, f"taken during {e['title']}") for e in ev for p in projects() if p["client"] == e["client"] and p.get("folder")), None) if not g or clear(g) else None
        if not top and not g and near and len(set(near)) == 1 and (p := store.get(near[0])) and p.get("folder"): top = (1, p, "you worked on it then")
        if not top: ask.append((r, [x[1] for x in g] or [p for p in projects() if p.get("folder")])); continue
        x = dt.datetime.fromtimestamp(t); rows.append((r["path"], str(pathlib.Path(top[1]["folder"]) / "Screenshots" / f"{top[1]['title']} {x:%Y-%m-%d %H.%M}{pathlib.Path(r['name']).suffix.lower()}"), top[2]))
    if ask and not rows:
        r, C = ask[0]; C = list({p["id"]: p for p in C}.values())[:5]
        raise Refused(f"{r['name']} from {day(r['changed'])}" + (f" and {len(ask) - 1} more" if len(ask) > 1 else "") + f": which project, {', '.join(p['title'] for p in C[:-1])} or {C[-1]['title']}?" if len(C) > 1 else f"I cannot tell which project {r['name']} belongs to.", "which", slot="project", choices=[{"id": p["id"], "kind": "project", "title": p["title"]} for p in C], args={"files": [x["path"] for x, _ in ask]})
    return propose(ctx, "File the screenshots", rows, skip + [(r["name"], "I am not sure of its project") for r, _ in ask])


# ------------------------------------------------------------------ doubles, space, structure
def print_(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20): h.update(b)
    return h.hexdigest()
@tool("doubles_find", "Find files that are exactly the same, byte by byte", M, "read", {"what": T, "folder": T}, hear=[r"^(?:find|show|list|are there)(?: me)?(?: any| all)? (?:exact |identical |the )*(?:duplicates?|doubles|copies)(?: (?:of )?(?P<what>exports?|files?|pictures?|images?|photos?|documents?|downloads?|pdfs?))?(?: (?:in|under) (?:the |my )?(?P<folder>.+?)(?: folder)?)?$"])
def doubles_find(ctx, what="", folder=""):
    L = [r for r in look(folder_of(folder) if folder else None) if not r["cloud"] and not r["link"] and r["bytes"]]; w = what.lower().rstrip("s")
    if w == "export": L = [r for r in L if re.search(r"export|final|deliver|render|output", r["path"], re.I) or pathlib.Path(r["name"]).suffix.lower() in (".pdf", ".png", ".jpg", ".jpeg", ".mp4", ".mov", ".zip", ".csv")]
    elif w in ("picture", "image", "photo"): L = [r for r in L if pathlib.Path(r["name"]).suffix.lower() in S.IMAGES]
    elif w in ("document", "pdf"): L = [r for r in L if pathlib.Path(r["name"]).suffix.lower() in (".pdf", ".docx", ".md", ".txt", ".pages")]
    B = collections.defaultdict(list); [B[r["bytes"]].append(r) for r in L]; G = collections.defaultdict(list)
    for R in B.values():
        if len(R) > 1:
            for r in R:
                try: G[print_(r["path"])].append(r)
                except OSError: pass
    D = sorted((sorted(R, key=lambda r: r["changed"]) for R in G.values() if len(R) > 1), key=lambda R: -R[0]["bytes"] * (len(R) - 1)); C = collections.Counter(r["name"].lower() for r in L); same = {r["name"].lower() for R in D for r in R}; odd = [n for n, k in C.items() if k > 1 and n not in same]; waste = sum(R[0]["bytes"] * (len(R) - 1) for R in D)
    return {"say": (f"{n_(len(D), 'group')} of identical files, {size(waste)} twice. " + " ".join(f"{R[0]['name']}: {names([str(pathlib.Path(r['path']).parent.name) for r in R[:4]])}, the oldest is in {pathlib.Path(R[0]['path']).parent.name}." for R in D[:4]) if D else "No two files are the same.") + (f" {names(sorted(odd)[:3])} only share{'s' if len(odd) == 1 else ''} a name: what is inside differs." if odd else "") + (" I delete nothing." if D else ""), "groups": [[r["path"] for r in R] for R in D], "different": odd, "bytes": waste}


@tool("space_show", "Which project or folder takes the most space, with its largest files", M, "read", {"folder": T}, hear=[r"^(?:which|what) (?:project|folder|files?)s? (?:is|are|takes?|uses?|eats?)(?: up)? ?(?:consuming|taking|using|eating|filling)?(?: up)? ?(?:the |all the |all my |my |so much |the most )*(?:space|disk|storage|room)$", r"^(?:explain|show|what is using)(?: me)?(?: my| the)? (?:disk|storage|space)(?: usage| use)?(?: (?:of|in|for) (?:the |my )?(?P<folder>.+?)(?: folder)?)?$", r"^what(?:'s| is) (?:filling|in|eating up) (?:the |my )?(?P<folder>downloads|desktop|documents)(?: folder)?$"])
def space_show(ctx, folder=""):
    d = folder_of(folder) if folder else None; L = [r for r in look(d) if not r["link"]]; P = [p for p in projects() if p.get("folder")]; own = {}
    for r in L: p = next((p for p in P if r["path"].startswith(p["folder"].rstrip("/") + os.sep)), None) or ((g := clear(guess(r))) and g[1] if d else None); own.setdefault(p["title"] if p else "no project", []).append(r)
    R = sorted(({"name": k, "bytes": sum(r["disk"] for r in v), "files": len(v), "cloud": sum(r["cloud"] for r in v), "largest": [{"title": r["name"], "path": r["path"], "bytes": r["disk"], "id": (rec(r["path"]) or {}).get("id")} for r in sorted(v, key=lambda r: -r["disk"])[:5] if r["disk"]]} for k, v in own.items()), key=lambda x: -x["bytes"]); c = sum(r["cloud"] for r in L)
    if not R: return {"say": "That folder is empty.", "items": []}
    return {"say": f"{(d.name if d else 'Your approved folders')}: {size(sum(x['bytes'] for x in R))} on this disk. " + " ".join(f"{x['name'][0].upper() + x['name'][1:]}: {size(x['bytes'])}" + (f", largest {names([f'''{y['title']} ({size(y['bytes'])})''' for y in x['largest'][:2]])}" if x["largest"] else "") + "." for x in R[:4]) + (f" {n_(c, 'file')} {'is' if c == 1 else 'are'} only in the cloud and take{'s' if c == 1 else ''} no room here, so {'it is' if c == 1 else 'they are'} not counted." if c else ""), "items": R, "cloud": c}


@tool("folder_show", "Show what is in a project's folder: parts, counts, size, linked things", M, "read", {"folder": T}, hear=[r"^(?:show|explain|describe)(?: me)? (?:the |my )?(?P<folder>.*?) ?folder(?:'s)? (?:structure|contents?|tree|layout)$", r"^what(?:'s| is) in (?:the |my )?(?P<folder>project|.+? project) folder$"])
def folder_show(ctx, folder=""):
    S.index(True)
    d = folder_of(folder if folder.lower() != "project" else ""); mend(d); L = look(d); links = [r for r in L if r["link"]]; F = [r for r in L if not r["link"]]; dl = [p for p in sorted(d.rglob("*")) if p.is_symlink() and p.is_dir()]; tree = {}
    for r in F: k = pathlib.Path(r["path"]).relative_to(d).parts; tree.setdefault(k[0] if len(k) > 1 else "", []).append(r)
    p = next((p for p in projects() if p.get("folder") and pathlib.Path(p["folder"]) == d), None); K = [r for r in (store.linked(p["id"]) if p else []) if r["kind"] in ("file", "draft", "task", "event", "decision")]; kinds = collections.Counter(pathlib.Path(r["name"]).suffix.lower().lstrip(".") or "no ending" for r in F)
    line = [f"{k or 'Directly in it'}: {n_(len(v), 'file')}, {size(sum(r['bytes'] for r in v))}" for k, v in sorted(tree.items(), key=lambda x: (x[0] != "", x[0]))]
    return {"say": f"{d.name}: {n_(len(F), 'file')}, {size(sum(r['bytes'] for r in F))} ({names([f'{v} {k}' for k, v in kinds.most_common(4)])}).\n" + "\n".join(line[:12]) + ("\nLinks, not followed and not counted: " + "; ".join(f"{pathlib.Path(q).name} -> {os.readlink(q)}" for q in [*[r["path"] for r in links], *dl][:4]) + "." if links or dl else "") + (f"\nLinked to the project here: {names([f'{v} {k}' + ('s' if v != 1 else '') for k, v in collections.Counter(r['kind'] for r in K).items()])}." if K else ""), "folder": str(d), "files": len(F), "bytes": sum(r["bytes"] for r in F), "parts": {k or ".": len(v) for k, v in tree.items()}, "links": [r["path"] for r in links] + [str(q) for q in dl]}


# ------------------------------------------------------------------ one folder for two projects
def mend(d=None):
    """links I made whose folder moved: the folder itself is known by its number on the disk, so it is found again"""
    out = []
    for a in store.find("alias", limit=200):
        l = pathlib.Path(a["link"])
        if not l.is_symlink() or l.exists(): continue
        hit = next((pathlib.Path(x) / n for r in tools_mac.roots() for x, D, _ in os.walk(r) for n in D if not tools_mac.NEVER.match(n) and (s := os.lstat(os.path.join(x, n))) and [s.st_ino, s.st_dev] == a["node"]), None)
        if hit: l.unlink(); os.symlink(hit, l, target_is_directory=True); store.put("alias", {"target": str(hit)}, id=a["id"], by="jarvis")
        out.append((a, hit))
    return out
@tool("folder_link", "Let two projects use one folder: a link in the second one, the folder stays where it is", M, "write", {"folder": T, "project": T}, hear=[r"^(?:make|let|have) (?P<folder>(?:this|that|the|my) .*?folder|this) (?:be )?(?:accessible|available|reachable|visible)(?: from| in| to) (?:both projects|(?:the |my )?(?P<project>.+?)(?: project)?(?: too| as well)?)$"])
def folder_link(ctx, folder="", project=""):
    here = context.project(); G = context.given().get("files") or []; src = tools_mac.inside(G[0]) if G and pathlib.Path(G[0]).is_dir() else folder_of("" if context.THAT.match(folder.strip()) or folder.lower().strip() in ("this folder", "this") else folder)
    own = next((p for p in projects() if p.get("folder") and str(src).startswith(str(pathlib.Path(p["folder"])))), None); q = context.one("project", project, "project") if project else None
    if not q:
        C = [p for p in projects() if p.get("folder") and p["id"] != (own or {}).get("id")]
        if len(C) != 1: context.which("project should also see it", C, "project")
        q = C[0]
    if not q.get("folder"): raise Refused(f"{q['title']} has no folder yet.", "not_ready")
    to = tools_mac.inside(q["folder"]) / src.name
    if to.is_symlink() and to.resolve() == src: return {"say": f"{q['title']} has that link already.", "link": str(to)}
    to = free(to); s = src.stat(); os.symlink(src, to, target_is_directory=True); a = store.put("alias", {"title": f"{src.name} in {q['title']}", "link": str(to), "target": str(src), "node": [s.st_ino, s.st_dev]}, key=str(to), by=ctx["agent"]); [store.link(a["id"], p["id"], "in") for p in (own, q) if p]
    return {"say": f"{q['title']} shows {src.name} now too. It is one folder: a change in one place is a change in both." + (" If you move it, I mend the link." if hands.H.on else ""), "link": str(to), "target": str(src), "alias": a}
@tool("links_mend", "Check the folder links I made and mend those whose folder moved", M, "write", {}, hear=[r"^(?:check|repair|fix|mend) (?:the |my )?(?:folder )?(?:links|aliases)$"])
def links_mend(ctx): L = mend(); n = len(store.find("alias", limit=200)); return {"say": (" ".join(f"{pathlib.Path(a['link']).name} pointed to a place that is gone; it points to {h} now." if h else f"{pathlib.Path(a['link']).name} points to {a['target']}, and that folder is not in your approved folders any more." for a, h in L)) if L else f"{n_(n, 'link')}, all fine.", "mended": [str(h) for _, h in L if h], "lost": [a["target"] for a, h in L if not h]}


# ------------------------------------------------------------------ names and dates
def approved(p):
    """the files of a project he said yes to"""
    I = {a["id"] for a in (p.get("approved") or {}).values() if isinstance(a, dict) and a.get("id")}; return [r for r in {r["id"]: r for r in [*store.linked(p["id"]), *filter(None, map(store.get, I))]}.values() if r["kind"] == "file" and not r["gone"] and (r["id"] in I or r.get("status") == "approved") and r.get("path")]
def picked(what="", files=None):
    """the files he means: given to the page, listed last, or approved in the project"""
    G = files or context.given().get("files") or []
    if G: return [tools_mac.inside(store.get(g)["path"] if missions.ID.fullmatch(str(g)) and store.get(g) else g) for g in G]
    if "approved" in what.lower() and context.project(): return [pathlib.Path(r["path"]) for r in approved(context.project()) if pathlib.Path(r["path"]).exists()]
    L = [r for x in (context.talk()["lists"] or [[]])[0] if (r := context.record(x)) and r["kind"] == "file" and r.get("path")]
    if L: return [pathlib.Path(r["path"]) for r in L if pathlib.Path(r["path"]).exists()]
    W = [w for w in context.words(what) if w not in ("exported", "exports", "approved", "files", "file", "selected", "deliverables", "consistently")]; F = [r for r in look(folder_of("", need=False)) if W and any(S.stem(w) in r["name"].lower() for w in W) and not r["cloud"]]
    if not F: raise Refused("Which files? Select them, or say a word their names have.", "bad_input")
    return [pathlib.Path(r["path"]) for r in F]
def tidy(name, project=""):
    """ "FINAL_garden-Logo (2) copy.PNG" -> "Garden Site - Logo.png" """
    p = pathlib.Path(name); s = re.sub(r"[_]+|(?<=\w)-(?=\w)", " ", p.stem); v = re.search(r"\bv(?:er(?:sion)?)?[ .]?(\d+)\b", s, re.I); d = WHEN.search(p.stem); s = WHEN.sub(" ", s); s = re.sub(r"\bv(?:er(?:sion)?)?[ .]?\d+\b|\(\d+\)|\b(?:final|finale|copy|kopie|new|neu|export(?:ed)?|approved)\b", " ", s, flags=re.I)
    s = " ".join(w for w in s.split() if w.lower() not in context.words(project) and w != "-") or "file"; s = " ".join(w if w.isupper() and len(w) <= 4 else w.capitalize() for w in s.split()); return (f"{project} - " if project else "") + s + (f" v{v[1]}" if v else "") + (f" {d['y']}-{d['m']}-{d['d']}" if d else "") + p.suffix.lower()
@tool("names_tidy", "Give files clear names in one style; you see old and new first", M, "write", {"what": T, "files": L_}, hear=[r"^rename (?P<what>(?:these|those|the|my|all) .+?)(?: files)? (?:consistently|in one style|the same way|properly|neatly)$", r"^(?:make|give) (?P<what>(?:these|those|the|my) .+?) (?:consistent|clean|tidy) names$"])
def names_tidy(ctx, what="", files=None): p = context.project(); F = picked(what, files); return propose(ctx, "Rename in one style", [(f, f.with_name(tidy(f.name, p["title"] if p else "")), "") for f in F], [(f.name, "it is fine") for f in F if tidy(f.name, p["title"] if p else "") == f.name])
@tool("dates_add", "Put the date in front of file names; one that has a date keeps it", M, "write", {"what": T, "files": L_, "style": T}, hear=[r"^(?:add|put) (?:the |their )?dates? (?:to|on|in front of|into) (?P<what>(?:these|those|the|my|all) .+)$"])
def dates_add(ctx, what="", files=None, style=""):
    st = style or store.meta("date.style") or "%Y-%m-%d"; F = picked(what, files); has = [f for f in F if WHEN.search(f.stem)]; return propose(ctx, "Add dates", [(f, f.with_name(f"{dt.datetime.fromtimestamp(f.stat().st_mtime).strftime(st)} {f.name}"), "the day it was last saved") for f in F if f not in has], [(f.name, "it has a date already") for f in has])


# ------------------------------------------------------------------ finished projects, big old files, what is safe to move
def busy(d):
    """a code project that is being worked on: something is not saved in git, or it changed in the last two weeks"""
    g = next((x for x in (d / ".git", *d.glob("*/.git")) if x.exists()), None)
    if not g: return ""
    last = max((x.stat().st_mtime for x in (g / "index", g / "HEAD", g / "logs/HEAD") if x.exists()), default=0); new = [r for r in look(d) if r["changed"] > last + 2]; return f"its code changed {day(last)}" if time.time() - last < 14 * 86400 else f"{n_(len(new), 'file')} changed since its last save in git" if new else ""
def tied(d):
    """who needs what is in this folder: open tasks, links from other projects, web pages that load from it"""
    d = str(d); out = [f"open task \"{t['title']}\"" for t in store.find("task", limit=3000, status="open") if any((r.get("path") or "").startswith(d + os.sep) for r in store.linked(t["id"], kind="file"))]
    return out + [f"the link {a['title']}" for a in store.find("alias", limit=200) if a["target"].startswith(d) and not a["link"].startswith(d)]
@tool("projects_archive", "Move the folders of finished projects to the archive; you see what hangs on them first", M, "write", {}, hear=[r"^archive (?:the |my |all )?(?:approved |finished |completed |done |old )+projects?$"])
def projects_archive(ctx):
    P = [p for p in projects() if p["status"] in ("done", "finished", "closed", "completed") and p.get("folder") and pathlib.Path(p["folder"]).is_dir() and "Archive" not in pathlib.Path(p["folder"]).parts]; rows, skip, say = [], [], []
    for p in P:
        d = tools_mac.inside(p["folder"]); root = next(r for r in tools_mac.roots() if d.is_relative_to(r)); why = "it is an approved folder itself" if d == root else busy(d); t = tied(d)
        if why: skip.append((p["title"], why)); continue
        rows.append((d, root / "Archive" / str(dt.date.today().year) / d.name, f"{n_(len(F := look(d)), 'file')}, {size(sum(r['bytes'] for r in F))}")); say += [f"{p['title']} is still used by {names(t[:3])}; the links here follow, a link inside another program does not"] if t else []
    if not P: raise Refused("No finished project has a folder to put away.", "bad_input")
    return propose(ctx, "Archive finished projects", rows, skip, " ".join(x + "." for x in say), folders=True)


@tool("big_old", "Find large project files nobody used for a while", M, "read", {"mb": N, "days": N}, hear=[r"^(?:find|show|list)(?: me)? (?:the |all )?(?:unused|old|forgotten|large|big|unused large)(?: project)? (?:exports?|files?)(?: (?:over|above|bigger than|larger than) (?P<mb>\d+) ?mb)?$"])
def big_old(ctx, mb=100, days=60):
    L = [r for r in look() if r["bytes"] > mb * 1e6 and not r["link"]]; used, old = [], []
    for r in L:
        k = rec(r["path"]); T_ = [x for x in (store.linked(k["id"]) if k else []) if x["kind"] == "task" and x["status"] == "open"]; p = next((p for p in projects() if p.get("folder") and r["path"].startswith(p["folder"] + os.sep)), None); r.update(project=p and p["title"], id=k and k["id"]); d = (time.time() - r["used"]) / 86400
        (used if d < days or T_ else old).append({**r, "why": f"open task {T_[0]['title']}" if T_ else f"opened {day(r['used'])}"})
    say = lambda r: f"{r['name']}, {size(r['bytes'])}, saved {day(r['changed'])}" + (f", {r['project']}" if r["project"] else ", no project") + (", only in the cloud" if r["cloud"] else ""); fresh = [r for r in used if time.time() - r["changed"] > days * 86400]
    return {"say": (f"{n_(len(old), 'file')} over {mb} MB not used for {days} days: " + "; ".join(map(say, sorted(old, key=lambda r: -r["bytes"])[:5])) + "." if old else f"No file over {mb} MB lies unused.") + (f" {names([r['name'] for r in fresh[:3]])} look{'s' if len(fresh) == 1 else ''} old but {'was' if len(fresh) == 1 else 'were'} used: {fresh[0]['why']}." if fresh else "") + (" I delete nothing." if old else ""), "items": sorted(old, key=lambda r: -r["bytes"]), "used": used}


SHARED = re.compile(r"^(?:shared(?:[ _-].*)?|.*shared drives?|public|team[ _-].*|.*\bwith (?:me|you|others)\b.*)$", re.I)
def shared(p, root):
    """who else can reach it: the folder it lies in decides, also when only the one above is shared -> (the folder, why) or None"""
    for q in [p, *p.parents]:
        if SHARED.match(q.name): return q, "a shared folder"
        try:
            if os.name == "posix" and q.stat().st_mode & 0o022 and q != p: return q, "a folder others can write in"
        except OSError: pass
        if q == root: return None
@tool("move_safe", "Which files can be moved without breaking something for you or others", M, "read", {"folder": T}, hear=[r"^(?:check|show|see|tell me)(?: me)? what (?:can|could) (?:be moved|i move) (?:safely|without .+?)(?: (?:in|from) (?:the |my )?(?P<folder>.+?)(?: folder)?)?$"])
def move_safe(ctx, folder=""):
    d = folder_of(folder); root = next(r for r in tools_mac.roots() if d.is_relative_to(r)); L = look(d); pages = [(r, store.words(r["path"], 3_000_000)) for r in L if r["name"].endswith((".html", ".css", ".md")) and not r["cloud"] and r["bytes"] < 2_000_000]; safe, look_ = [], []
    for r in L:
        p = pathlib.Path(r["path"]); s = shared(p, root); k = rec(p); why = []
        if s: why.append(f"{s[0].name} is {s[1]}" + ("" if s[0] == p.parent else ", and this inherits it"))
        why += [f"{q['name']} loads it" for q, t in pages if q is not r and r["name"] in t][:2] + ([f"{n_(len(X), 'record')} here point to it" for X in [[x for x in store.linked(k["id"]) if x["kind"] in ("task", "draft", "event")]] if X] if k else []) + (["only in the cloud"] if r["cloud"] else []) + (["it is a link"] if r["link"] else []); (look_ if why else safe).append({"path": r["path"], "title": r["name"], "why": why})
    return {"say": f"{n_(len(safe), 'file')} in {d.name} can move safely" + (f": {names([x['title'] for x in safe[:4]])}" + (" and more" if len(safe) > 4 else "") if safe else "") + "." + (f" Look at {n_(len(look_), 'other')} first: " + "; ".join(f"{x['title']}: {', '.join(x['why'])}" for x in look_[:5]) + "." if look_ else ""), "safe": safe, "review": look_}


@tool("cloud_show", "Which files are on this disk and which only in the cloud; nothing is downloaded", M, "read", {"folder": T}, hear=[r"^(?:show|list|which)(?: me)?(?: my| the)? (?:local and cloud(?:-| )only|cloud(?:-| )only(?: and local)?|cloud) files(?: (?:in|of) (?:the |my )?(?P<folder>.+?)(?: folder)?)?$", r"^which files are (?:only )?in the cloud$"])
def cloud_show(ctx, folder=""):
    L = [r for r in look(folder_of(folder, need=False) if folder else None) if not r["link"]]; C = [r for r in L if r["cloud"]]; Y = [r for r in L if not r["cloud"] and (r["half"] or time.time() - r["changed"] < 5)]; H = [r for r in L if r not in C and r not in Y]
    return {"say": f"{n_(len(H), 'file')} on this disk ({size(sum(r['disk'] for r in H))}), {len(C)} only in the cloud" + (f": {names([r['name'] for r in C[:4]])}" if C else "") + "." + (f" {names([r['name'] for r in Y[:3]])} {'is' if len(Y) == 1 else 'are'} still syncing, so I do not count {'it' if len(Y) == 1 else 'them'} yet." if Y else "") + " I opened none of them.", "local": [r["path"] for r in H], "cloud": [r["path"] for r in C], "syncing": [r["path"] for r in Y]}


# ------------------------------------------------------------------ packing, unpacking, what is inside
@tool("pack", "Pack the approved files of a project: a folder with a list and a check number for each", M, "write", {"project": T}, hear=[r"^(?:package|pack|bundle)(?: up)? (?:the |my |all )?(?:approved )?(?:client )?(?:deliverables|files|exports)(?: (?:of|for) (?:the |my )?(?P<project>.+?)(?: project)?)?$"])
def pack(ctx, project=""):
    p = context.one("project", project, "project") if project else context.project()
    if not p: raise Refused("Which project?", "which", slot="project", choices=[{"id": x["id"], "kind": "project", "title": x["title"]} for x in projects()[:6]])
    own = {a["id"] for a in (p.get("approved") or {}).values() if isinstance(a, dict) and a.get("id")}; A, both = approved(p), {}
    for r in A:
        if (c := {q["client"] for q in store.linked(r["id"], kind="project") if q["client"]} | ({r["client"]} if r["client"] else set())) - {p["client"]} and r["id"] not in own: both[r["id"]] = (r["title"], sorted(c - {p["client"]}))
    A = [r for r in A if r["id"] not in both]; firm = lambda c: (next(iter(store.find("contact", client=c, limit=1)), {}).get("company") or c); out = f" Left out: {names([t for t, _ in both.values()])}, because {'it also belongs' if len(both) == 1 else 'they also belong'} to {names(sorted({firm(c) for _, C in both.values() for c in C}))}. Approve {'it' if len(both) == 1 else 'them'} by name for this project if {'it' if len(both) == 1 else 'they'} should go in." if both else ""
    lost = [r for r in A if r.get("cloud") or not pathlib.Path(r["path"]).exists() or hands.H.on is True and hands.H.placeholder(r["path"])]
    if not A: raise Refused(f"No file in {p['title']} is approved yet. Say: approve, and the file's name.{out}", "bad_input")
    if lost: raise Refused(f"Not packed: {names([r['title'] for r in lost])} {'is' if len(lost) == 1 else 'are'} not on this disk" + (" (only in the cloud: open it once, then it loads)" if any(r.get("cloud") for r in lost) else "") + ". A parcel with a hole in it does not leave here.", "failed")
    to = free(tools_mac.inside(p["folder"]) / f"Delivery {p['title']} {dt.date.today()}"); to.mkdir(); rows, taken = [], set()
    for r in A: q = free(to / r["title"], taken); shutil.copy2(r["path"], q); a, b = print_(r["path"]), print_(q); taken.add(str(q).lower()); rows.append((q.name, q.stat().st_size, b, a == b))
    if not all(x[3] for x in rows): raise Refused("A copy came out different from its original. I stopped; look at the disk.", "failed")
    (to / "Contents.txt").write_text(f"{p['title']}, packed {dt.datetime.now():%Y-%m-%d %H:%M}\n{n_(len(rows), 'file')}, {size(sum(x[1] for x in rows))}\n\n" + "\n".join(f"{n}\n  {b:,} bytes\n  SHA-256 {h}" for n, b, h, _ in rows) + "\n", encoding="utf-8"); (to / "checksums.sha256").write_text("".join(f"{h}  {n}\n" for n, _, h, _ in rows), encoding="utf-8")
    r = store.put("file", {"title": to.name, "path": str(to), "folder": True, "status": "ready", "files": [x[0] for x in rows]}, by=ctx["agent"], client=p["client"]); store.link(r["id"], p["id"], "in"); return {"say": f"{to.name} is ready: {names([x[0] for x in rows[:5]])}, each copy checked against its original.{out} Nothing is sent.", "path": str(to), "files": [x[0] for x in rows], "record": r}


@tool("zip_list", "Show what is inside a ZIP without opening anything", M, "read", {"what": T}, hear=[r"^what(?:'s| is) (?:inside|in) (?P<what>(?:this|that|the|my) (?:.+? )?(?:zip|archive|zip file|\.zip))$", r"^(?:list|show)(?: me)? (?:what is|what's|the contents|the files) (?:in|of|inside) (?P<what>.+?(?:zip|archive))$"])
def zip_list(ctx, what=""):
    w = re.sub(r"\b(?:this|that|the|my|zip|file|archive)\b|\.zip", " ", what, flags=re.I).strip(); G = context.given().get("files") or [x["id"] for x in context.talk()["things"] if x.get("kind") == "file"]; S.index(True); P = [q for g in G if (q := (store.get(g) or {}).get("path") or (g if not missions.ID.fullmatch(str(g)) else "")) and q.lower().endswith(".zip")] if not w else []
    P = P or [r["path"] for r in sorted(look(), key=lambda r: -r["changed"]) if r["name"].lower().endswith(".zip") and all(x in r["name"].lower() for x in w.lower().split())]
    if not P: raise Refused("Which ZIP? I see none in your approved folders.", "bad_input")
    p = tools_mac.inside(P[0])
    try: Z = zipfile.ZipFile(p); I = Z.infolist()
    except (zipfile.BadZipFile, OSError): raise Refused(f"{p.name} is broken or no real ZIP.", "failed") from None
    out = [{"name": i.filename, "bytes": i.file_size, "out": bool(re.match(r"^(?:[/\\~]|[A-Za-z]:)", i.filename) or ".." in re.split(r"[/\\]", i.filename)), "locked": bool(i.flag_bits & 1), "link": stat.S_ISLNK(i.external_attr >> 16)} for i in I if not i.is_dir()]; bad, runs = [x for x in out if x["out"] or x["link"]], [x for x in out if re.search(r"\.(?:exe|app|command|scpt|pkg|dmg|bat|ps1|sh|js|vbs|jar)$", x["name"], re.I)]; big = sum(x["bytes"] for x in out)
    return {"say": f"{p.name}: {n_(len(out), 'file')}, {size(big)} unpacked. " + ", ".join(f"{x['name']} ({size(x['bytes'])})" for x in out[:8] if not x["out"]) + "." + (f" Careful: {names([x['name'] for x in bad[:3]])} would land outside the folder you unpack to. Do not unpack this one." if bad else "") + (f" {names([x['name'] for x in runs[:3]])} can run as a program." if runs else "") + (" It is far bigger inside than outside, which is a known trick." if big > 200 * max(1, p.stat().st_size) and big > 1e8 else "") + (" It needs a password." if any(x["locked"] for x in out) else "") + " I only read the list.", "items": out, "outside": [x["name"] for x in bad], "path": str(p)}


REF = re.compile(r"""(?:src|href|poster|data-src|content)\s*=\s*["']([^"'#?]+\.(?:png|jpe?g|webp|svg|gif|avif|ico|woff2?|ttf|otf))|url\(\s*["']?([^"')#?]+\.(?:png|jpe?g|webp|svg|gif|avif|woff2?|ttf|otf))""", re.I)
FAMILY = re.compile(r"fonts\.googleapis\.com/css2?\?([^\"'>\s]+)|@font-face\s*{[^}]*?font-family\s*:\s*[\"']?([^;\"'}]+)", re.I)
def assets(d):
    """every picture and font the pages of a folder load: [{ref, kind, page, path, state here | missing | remote}]"""
    out = {}
    for r in look(d):
        if not r["name"].lower().endswith((".html", ".htm", ".css")) or r["cloud"]: continue
        q = pathlib.Path(r["path"]); t = store.words(q, 3_000_000)
        for a, b in REF.findall(t):
            u = a or b; far = bool(re.match(r"(?:https?:)?//", u)); p = None if far else (d / u.lstrip("/") if u.startswith("/") else q.parent / u); k = "font" if re.search(r"\.(?:woff2?|ttf|otf)$", u, re.I) else "picture"; e = out.setdefault(u if far else str(pathlib.Path(os.path.normpath(p))), {"ref": u, "kind": k, "pages": [], "path": "" if far else str(pathlib.Path(os.path.normpath(p))), "state": "remote" if far else "here" if p.exists() else "missing"}); r["path"] in e["pages"] or e["pages"].append(r["path"])
        for g, f in FAMILY.findall(t):
            if g: out.setdefault("google:" + g, {"ref": "Google Fonts: " + ", ".join(re.sub(r"[:&].*", "", x).replace("+", " ") for x in re.findall(r"family=([^&]+)", g)), "kind": "font", "pages": [r["path"]], "path": "", "state": "remote"})
    return list(out.values())
@tool("site_uses", "Which fonts and pictures a site uses, and where each comes from", PROJ, "read", {"folder": T}, hear=[r"^(?:list|show)(?: me)? (?:the |all )?(?:fonts and images|images and fonts|fonts|images|pictures|assets)(?: (?:and (?:fonts|images|pictures) )?)?(?:used by|used in|of|in|on) (?P<folder>(?:this|the|my) .*?)(?: ?site| website| page)$"])
def site_uses(ctx, folder=""):
    d = folder_of("" if re.fullmatch(r"(?:this|the|my)\s*", folder + " ") else folder); A = assets(d); g = lambda s, k=None: [a for a in A if a["state"] == s and (not k or a["kind"] == k)]
    if not A: raise Refused(f"No web page in {d.name} loads a picture or a font.", "bad_input")
    nm = lambda a: a["ref"] if a["state"] == "remote" else pathlib.Path(a["path"]).name
    return {"say": f"{d.name}: " + "; ".join(f"{n_(len(L), k)}: {names([nm(a) for a in L[:5]])}" for k in ("font", "picture") if (L := g("here", k))) + "." + (f" From other servers, not in your folder: {names([nm(a) for a in g('remote')[:4]])}." if g("remote") else "") + (f" Missing: {names([a['ref'] for a in g('missing')[:4]])}." if g("missing") else ""), "items": A}


def dims(p):
    try: from .tools_voice import _png; w, h, _ = _png(store.part(p, 400000)); return (w, h) if w else None
    except Exception: return None
@tool("asset_find", "Find a missing picture or font of a site and put it back where the page looks for it", PROJ, "write", {"what": T, "take": T}, hear=[r"^(?:find|locate|repair|bring back) (?:the |my )?missing (?P<what>logo|image|picture|photo|font|icon|asset)$"])
def asset_find(ctx, what="logo", take=""):
    d = folder_of(""); W = [] if what in ("image", "picture", "photo", "asset") else [what.lower()]; B = [a for a in assets(d) if a["state"] == "missing" and (what == "font") == (a["kind"] == "font") and (not W or what == "font" or any(w in a["ref"].lower() for w in W))]
    if not B: return {"say": f"No {what} is missing: every page in {d.name} finds what it loads.", "missing": []}
    a = B[0]; n = pathlib.Path(a["path"]); L = [r for r in look() if pathlib.Path(r["name"]).suffix.lower() in ({n.suffix.lower()} | (set(S.IMAGES) if a["kind"] == "picture" else set())) and not r["cloud"] and (r["name"].lower() == n.name.lower() or n.stem.lower() in r["name"].lower() and what in r["name"].lower())]; ok = []
    for r in L:
        x = dims(r["path"]) if a["kind"] == "picture" and not r["name"].lower().endswith(".svg") else (1, 1)
        if x: ok.append({**r, "dims": x, "exact": r["name"].lower() == n.name.lower() and pathlib.Path(r["name"]).suffix.lower() == n.suffix.lower()})
    ok = [r for r in ok if r["path"] == take] if take else [r for r in ok if r["exact"]] or ok; page = pathlib.Path(a["pages"][0]).name
    if not ok: raise Refused(f"{page} looks for {a['ref']}. I found nothing in your approved folders that is a working match.", "bad_input")
    if len({print_(r["path"]) for r in ok}) > 1: lab = lambda r: f"{r['name']} in {pathlib.Path(r['path']).parent.name}" + (f", {r['dims'][0]} by {r['dims'][1]}" if r["dims"] != (1, 1) else "") + f", {day(r['changed'])}"; raise Refused(f"{page} looks for {a['ref']}. {n_(len(ok), 'file')} fit: {'; '.join(map(lab, ok[:4]))}. Which one?", "which", slot="take", choices=[{"id": r["path"], "kind": "file", "title": lab(r)} for r in ok[:4]], args={"what": what})
    r = ok[0]; c = call("asset_put", {"src": r["path"], "to": a["path"]}, ctx["agent"], ctx["mission"], ctx["step"]); return {**c, "say": f"{page} looks for {a['ref']} and does not find it. I found it in {pathlib.Path(r['path']).parent.name}" + (f", {r['dims'][0]} by {r['dims'][1]}" if r["dims"] != (1, 1) else "") + f". I would copy it to {pathlib.Path(a['path']).relative_to(d)}; the page itself does not change. OK?", "match": r["path"], "to": a["path"], "missing": B}
@tool("asset_put", "Copy this file to where the page looks for it", PROJ, "ask", {"src": T, "to": T}, need=["src", "to"])
def asset_put(ctx, src, to):
    a, b = tools_mac.inside(src), tools_mac.inside(to, new=True)
    if b.exists(): raise Refused(f"{b.name} is there by now.", "failed")
    b.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(a, b); S.index(True); return {"say": f"{b.name} is back; the page finds it." if print_(a) == print_(b) else "The copy differs from the original. Please look.", "path": str(b)}


# ------------------------------------------------------------------ what a file says about itself
TAGS = {0x10F: "camera maker", 0x110: "camera", 0x131: "program", 0x132: "changed", 0x13B: "author", 0x8298: "copyright", 0x10E: "description"}
def exif(b):
    """the readable part of a photo's EXIF block, and whether it holds the place"""
    e = "<" if b[:2] == b"II" else ">"; out = {}
    try:
        at = struct.unpack(e + "I", b[4:8])[0]
        for i in range(struct.unpack(e + "H", b[at:at + 2])[0]):
            t, k, n, v = struct.unpack(e + "HHII", b[at + 2 + i * 12:at + 14 + i * 12])
            if t == 0x8825: out["place"] = "yes, the exact spot where it was taken"
            if t in TAGS and k == 2: raw = b[at + 10 + i * 12:at + 10 + i * 12 + n] if n <= 4 else b[v:v + n]; out[TAGS[t]] = raw.split(b"\0")[0].decode("utf-8", "replace")
    except struct.error: pass
    return out
def chunks(b):
    i = 8
    while i + 8 <= len(b): n, k = struct.unpack(">I4s", b[i:i + 8]); yield k, b[i:i + 12 + n], b[i + 8:i + 8 + n]; i += 12 + n
def parts(b):
    """a JPEG's pieces: (marker, whole piece, content); the picture itself comes last as one piece"""
    i = 2
    while i + 4 <= len(b) and b[i] == 255 and b[i + 1] != 0xDA: n = struct.unpack(">H", b[i + 2:i + 4])[0]; yield b[i + 1], b[i:i + 2 + n], b[i + 4:i + 2 + n]; i += 2 + n
    yield 0xDA, b[i:], b""
def meta(p):
    """({name: value}, a cleaned copy as bytes or None)"""
    e, b = p.suffix.lower(), store.part(p, 60_000_000); out = {}
    if e == ".png":
        for k, _, v in chunks(b):
            if k in (b"tEXt", b"iTXt", b"zTXt"): a, _, x = v.partition(b"\0"); x = zlib.decompress(x[1:]) if k == b"zTXt" else x.split(b"\0", 4)[-1] if k == b"iTXt" else x; out[a.decode("latin-1").lower()] = x.decode("utf-8", "replace")[:200]
            if k == b"eXIf": out.update(exif(v))
            if k == b"tIME": out["changed"] = "%04d-%02d-%02d" % struct.unpack(">HBB", v[:4])
        return out, b[:8] + b"".join(w for k, w, _ in chunks(b) if k not in (b"tEXt", b"iTXt", b"zTXt", b"eXIf", b"tIME"))
    if e in (".jpg", ".jpeg"):
        P = list(parts(b))
        for k, _, v in P:
            if k == 0xE1 and v[:4] == b"Exif": out.update(exif(v[6:]))
            elif k == 0xE1 and b"xap" in v[:40]: out["editing history"] = f"{len(v)} bytes from {(re.search(rb'CreatorTool>?=?.?([^<]{2,60})', v) or [b'', b'an editor'])[1].decode('utf-8', 'replace')}"
            elif k == 0xFE: out["comment"] = v.decode("utf-8", "replace")[:200]
        return out, b[:2] + b"".join(w for k, w, _ in P if k not in (0xE1, 0xED, 0xFE))
    if e in (".docx", ".xlsx", ".pptx"):
        with zipfile.ZipFile(p) as z: x = z.read("docProps/core.xml").decode("utf-8", "replace") if "docProps/core.xml" in z.namelist() else ""
        out = {{"creator": "author", "lastModifiedBy": "last changed by"}.get(k, k): v for k, v in re.findall(r"<(?:dc|cp|dcterms):(creator|lastModifiedBy|title|created|modified|keywords|description|subject)[^>]*>([^<]+)<", x)}; import io; o = io.BytesIO()
        with zipfile.ZipFile(p) as z, zipfile.ZipFile(o, "w", zipfile.ZIP_DEFLATED) as w: [w.writestr(i, re.sub(r"(<(?:dc|cp):(?:creator|lastModifiedBy|keywords|description|subject)[^>]*>)[^<]*(<)", r"\1\2", z.read(i).decode("utf-8")).encode() if i.filename == "docProps/core.xml" else z.read(i)) for i in z.infolist()]
        return out, o.getvalue()
    if e == ".pdf": return {{"creator": "made with", "producer": "saved with"}.get(k.lower(), k.lower()): v.replace("\\", "")[:120] for k, v in re.findall(r"/(Author|Title|Creator|Producer|CreationDate|ModDate|Subject|Keywords)\s*\(((?:\\.|[^\\)])*)\)", b.decode("latin-1"))}, None
    return {}, None
@tool("meta_show", "What a file tells about itself: author, camera, place, program; and a clean copy", M, "read", {"what": T}, hear=[r"^what (?:information|data|metadata|details?) (?:is|are) (?:embedded|hidden|stored|inside|in) (?:in )?(?P<what>(?:this|that|the|my) .+)$", r"^(?:show|check)(?: me)? (?:the )?metadata (?:of|in|for) (?P<what>.+)$"])
def meta_show(ctx, what=""):
    r = one_file(what); p, moved_ = living(r); p = tools_mac.inside(str(p)); m, c = meta(p); k = p.suffix.lower()
    if not m and c is None: return {"say": f"{p.name}: nothing is embedded that I can read" + (", and this kind of file has no place for it. Only its name and dates tell something." if k in (".csv", ".txt", ".md", ".tsv", ".json", ".log") else "; I cannot make a clean copy of this kind."), "meta": {}, "clean": False}
    if not m: return {"say": f"{p.name} carries nothing about you: no author, no place, no program.", "meta": {}, "clean": False}
    return {"say": f"{p.name} tells: " + "; ".join(f"{a}: {v}" for a, v in m.items()) + "." + (" Shall I make a clean copy without that? The original stays." if c is not None else " A clean copy of a PDF I cannot make here; Preview can: print it to a new PDF."), "meta": m, "clean": c is not None, **({"ask": {"tool": "meta_clean", "args": {"what": r["id"]}, "yes": {}, "choices": []}, "yes": {}} if c is not None else {})}
@tool("meta_clean", "Make a copy of a file without what it tells about you", M, "write", {"what": T}, hear=[r"^(?:make|create) (?:me )?a clean copy(?: of (?P<what>.+))?$"])
def meta_clean(ctx, what=""):
    r = one_file(what); p, _ = living(r); p = tools_mac.inside(str(p)); m, c = meta(p)
    if c is None: raise Refused(f"I cannot clean a {p.suffix or 'file like this'} here.", "bad_input")
    q = free(p.with_name(f"{p.stem} clean{p.suffix}")); q.write_bytes(c); left, _ = meta(q); left = {k: v for k, v in left.items() if v and k not in ("title", "created", "modified")}; S.index(True); return {"say": f"{q.name} is next to the original" + (", and tells nothing about you any more." if not left else f", but it still tells: {names(list(left))}."), "path": str(q), "left": left, "record": rec(q)}
def one_file(what):
    w = re.sub(r"\b(?:export|file|picture|image|photo|document)\b", " ", what).strip()
    if w and not context.THAT.match(w): return context.one("file", w, "what")
    G = context.given().get("files") or []; S.index(bool(G)); r = (store.get(G[0]) if missions.ID.fullmatch(str(G[0])) else rec(tools_mac.inside(G[0]))) if G else None; r = r or next((r for x in context.talk()["things"] if (r := context.record(x)) and r["kind"] == "file"), None)
    if not r: raise Refused("Which file? Say its name, or open it first.", "bad_input")
    return r


# ------------------------------------------------------------------ two copies that went apart
CLASH = re.compile(r"\s*[(\[]?(?:[^()\[\]]*\bconflict(?:ed)?(?: copy)?\b[^()\[\]]*)[)\]]?|\s\d$", re.I)
@tool("copies_compare", "Compare two copies of a file that went apart, and keep the one you choose", M, "write", {"what": T, "keep": T}, hear=[r"^(?:compare|show|solve|fix|resolve)(?: me)? (?:the |these |my )?(?:two )?conflict(?:ing|ed)(?: file)?(?: copies| versions| files)?(?: (?:of|for) (?P<what>.+))?$"])
def copies_compare(ctx, what="", keep=""):
    S.index(True); L = [r for r in look() if re.search(r"\bconflict", r["name"], re.I) and (not what or what.lower() in r["name"].lower())]
    if not L: raise Refused("I see no conflicting copies in your approved folders.", "bad_input")
    b = pathlib.Path(max(L, key=lambda r: r["changed"])["path"]); a = b.with_name(CLASH.sub("", b.stem).strip() + b.suffix)
    if not a.exists(): raise Refused(f"{b.name} is a conflict copy, but its original {a.name} is gone.", "failed")
    if keep in ("first", "second"):
        k, o = (a, b) if keep == "first" else (b, a); rows = [(o, free(o.with_name(f"{a.stem} (other version){a.suffix}")), "kept aside")] + ([(b, a, "becomes the main one")] if keep == "second" else []); bid = store.put("batch", {"title": f"Keep one {a.name}", "status": "proposed", "rows": [{"from": str(x), "to": str(y), "bytes": x.stat().st_size, "changed": x.stat().st_mtime, "why": w, "asked": ""} for x, y, w in rows], "skipped": []}, by=ctx["agent"]); r = call("files_move", {"batch": bid["id"]}, ctx["agent"], ctx["mission"], ctx["step"]); return {**r, "say": f"{k.name} becomes {a.name}; the other one stays as {rows[0][1].name}. OK?", "batch": bid["id"]}
    ra, rb = rec(a), rec(b); A, B = (S.contents(x)[0].split("\n") for x in (a, b)); base = next((S.body(h["data"]).split("\n") for h in reversed(store.history(ra["id"])) if S.body(h["data"]).split("\n") not in (A, B)), None) if ra else None
    if not any(A) and not any(B): return {"say": f"{a.name} and {b.name} are not texts I can compare: {size(a.stat().st_size)} from {day(a.stat().st_mtime)}, and {size(b.stat().st_size)} from {day(b.stat().st_mtime)}. Which one do you keep, the first or the second?", "items": [x for x in (ra, rb) if x]}
    only = lambda X, Y: [l.strip() for l in X if l.strip() and l not in Y]; oa, ob = only(A, B), only(B, A); mine = lambda X: [l for l in X if base is not None and l not in map(str.strip, base)]; both = bool(oa and ob) and (base is None or bool(mine(oa) and mine(ob))); q = lambda L_: "; ".join(f"\"{l[:90]}\"" for l in L_[:4])
    if not oa and not ob: return {"say": f"{a.name} and {b.name} say the same. Keep the first or the second?", "same": True, "both": False}
    merged = None
    if both: M_ = []; [M_.extend(A[i1:i2] if t != "insert" else []) or M_.extend(B[j1:j2] if t in ("insert", "replace") else []) for t, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes()]; merged = store.put("draft", {"title": f"{a.stem}, both versions together", "text": "\n".join(M_), "status": "draft", "type": "text"}, client=(ra or {}).get("client", ""), source=(ra or {}).get("id", ""), by=ctx["agent"])
    ask = {"tool": "copies_compare", "args": {"what": what}, "slot": "keep", "choices": [{"id": "first", "kind": "file", "title": f"first {a.name}"}, {"id": "second", "kind": "file", "title": f"second {b.name}"}]}
    return {"say": f"{a.name} ({day(a.stat().st_mtime)}) alone says {q(oa) or 'nothing extra'}. The other copy ({day(b.stat().st_mtime)}) alone says {q(ob) or 'nothing extra'}." + (" Both were changed on their own, so I choose none: a draft with both parts is ready to read." if both else " Only one of them was changed.") + " Which one do you keep, the first or the second? The other stays next to it.", "first": oa, "second": ob, "both": both, "draft": merged, "ask": ask}


# ------------------------------------------------------------------ a folder he wants to hear from
@tool("folder_watch", "Tell him when new files come into a project's folder: one task for them, once they are complete", PLAN, "write", {"what": T}, hear=[r"^(?:tell|notify|alert|let) me (?:know )?when (?:the |my |a )?(?P<what>.+?) (?:uploads?|adds?|sends?|drops?|puts?)(?: in| up)?(?: new| the| some| their)* (?:assets?|files?|pictures?|photos?|images?|documents?|material|content)$", r"^(?:watch|monitor|keep an eye on) (?:the |my )?(?P<what>.+?) (?:project )?folder(?: for new (?:files|assets))?$"])
def folder_watch(ctx, what=""):
    w = re.sub(r"\b(?:client|customer|the|my|a)\b", " ", what).strip()
    try: d = folder_of(w); p = next((p for p in projects() if p.get("folder") and pathlib.Path(p["folder"]) == d), None)
    except Refused:
        c = context.one("contact", w, "what"); p = next((p for p in projects() if p["client"] == c["client"] and p.get("folder")), None)
        if not p: raise Refused(f"{c['name']} has no project with a folder yet.", "bad_input") from None
        d = tools_mac.inside(p["folder"])
    r = store.put("folderwatch", {"title": f"New files in {d.name}", "folder": str(d), "project": p and p["id"], "on": True, "seen": {x["path"]: f"{x['bytes']}:{x['changed']}" for x in look(d)}, "wait": {}, "had": []}, key=str(d), client=p["client"] if p else "", by="owner"); return {"say": f"I watch {d.name}. When a new file is complete, you get one task for it.", "watch": r}
def arrived(now=None):
    """new and complete files: the same size at two looks, no half download; one that only got its real name, or came twice, is told once"""
    for w in store.find("folderwatch", limit=50, on=True):
        d = pathlib.Path(w["folder"])
        if not d.is_dir(): continue
        seen, wait, new, had = w["seen"], {}, [], w.get("had") or []
        for x in look(d):
            k = f"{x['bytes']}:{x['changed']}"
            if x["half"] or x["cloud"] or x["link"] or x["path"] in seen or x["name"] == "Contents.txt": continue
            if w["wait"].get(x["path"]) != k or not x["bytes"]: wait[x["path"]] = k; continue
            h = print_(x["path"]); seen[x["path"]] = k
            if h not in had: had.append(h); new.append(x)
        if new:
            S.index(True); p = store.get(w.get("project") or ""); who = next(iter(store.find("contact", client=w["client"], limit=1)), None) if w["client"] else None; t = store.put("task", {"title": f"Look at {names([x['name'] for x in new[:4]])}{' and more' if len(new) > 4 else ''}" + (f" from {who.get('company') or who['name']}" if who else ""), "status": "open", "due": "", "why": f"New in {d.name}, {store.nice(dt.datetime.now(), '%b %d, %I:%M %p')}", "project": p and p["id"], "room": "agency" if w["client"] else ""}, client=w["client"], source=w["id"]); [store.link(t["id"], r["id"], "for") for x in new if (r := rec(x["path"]))]; p and store.link(t["id"], p["id"], "in")
            missions.tell(f"{n_(len(new), 'new file')} in {d.name}: {names([x['name'] for x in new[:3]])}. I made one task for {'it' if len(new) == 1 else 'them'}.", t["id"])
        if new or wait != w["wait"]: store.put("folderwatch", {"seen": seen, "wait": wait, "had": had[-2000:]}, id=w["id"], keep=False)
missions.TICKS[:] = [f for f in missions.TICKS if f.__name__ != "arrived"] + [arrived]


# ------------------------------------------------------------------ a draft that was cut off, a download that was cut off
@tool("draft_recover", "Bring back the last good version of a draft or file after an edit was cut off", M, "write", {"what": T, "take": {"type": "boolean"}}, hear=[r"^(?:recover|rescue|restore|bring back) (?:the |my )?(?:lost |unsaved |interrupted |last )*(?P<what>.*?) ?(?:draft|edit|document|text)(?: (?:i was (?:writing|working on)|that was interrupted))?$", r"^i lost (?:the |my )?(?P<what>.+?) (?:draft|edit|text)$"])
def draft_recover(ctx, what="", take=False):
    body = lambda x: x.get("body") or x.get("text") or ""; r = context.one(("draft", "note"), what, "what") if what else next((x for x in store.find("draft", limit=20) if x["scope"] == "real"), None)
    if not r: raise Refused("Which draft?", "bad_input")
    H = [h for h in store.history(r["id"]) if body(h["data"]).strip()]; now = body(r); best = next((h for h in reversed(H) if len(body(h["data"])) > len(now) * 1.1 and body(h["data"]) != now), None); k = "body" if r.get("body") is not None else "text"
    if not best: return {"say": f"{missions.name(r)} is whole: the version you see is the last one saved, {store.nice(dt.datetime.fromtimestamp(r['at']), '%b %d, %I:%M %p')}.", "record": r, "found": False}
    b = body(best["data"]); when_ = store.nice(dt.datetime.fromtimestamp(best["at"]), "%b %d, %I:%M %p"); gone = [l.strip() for l in b.split("\n") if l.strip() and l not in now.split("\n")]; newer = r["by"] == "owner" and now.strip() and [l.strip() for l in now.split("\n") if l.strip() and l not in b.split("\n")]
    if not take: return {"say": f"I have {missions.name(r)} from {when_} with {n_(len(gone), 'line')} more: \"{gone[0][:120] if gone else b[:120]}\"." + (f" But you changed it yourself after that: \"{newer[0][:120]}\". Shall I bring the old one back as a second draft, next to yours?" if newer else " Bring it back?"), "found": True, "rev": best["rev"], "newer": bool(newer), "ask": {"tool": "draft_recover", "args": {"what": r["id"]}, "yes": {"take": True}, "choices": []}, "yes": {"take": True}}
    if newer: x = store.put("draft", {**{a: v for a, v in best["data"].items()}, "title": f"{missions.name(r)} (from {when_})", "status": "draft"}, client=r["client"], source=r["id"], by=ctx["agent"]); return {"say": f"It stands next to yours as \"{x['title']}\". Yours is unchanged.", "record": x, "beside": True}
    x = store.put(r["kind"], {k: b}, id=r["id"], by="owner"); return {"say": f"{missions.name(r)} is back as of {when_}.", "record": x, "beside": False}


def fetch(url, frm=0, tag=""):
    """the bytes of a public address from a place on: (status, total or None, tag, chunks)"""
    web.public(url); h = {"User-Agent": web.AGENT, **({"Range": f"bytes={frm}-", **({"If-Range": tag} if tag else {})} if frm else {})}; o = web.opener()
    try: r = o.open(urllib.request.Request(url, headers=h), timeout=30)
    except urllib.error.HTTPError as e: raise Refused(f"The other side says {e.code}.", "failed") from None
    n = r.headers.get("Content-Length"); return r.status, (int(n) + (frm if r.status == 206 else 0)) if n else None, r.headers.get("ETag") or r.headers.get("Last-Modified") or "", iter(lambda: r.read(1 << 16), b"")
MOST = 4_000_000_000
def pull(x):
    """load, or go on where it stopped. The part on the disk is checked first; when the other side changed its file, it starts from the beginning"""
    part, new = pathlib.Path(x["path"] + ".part"), False; have = part.stat().st_size if part.exists() else 0
    if have and (have != x["got"] or print_(part) != x["print"]): have = 0; new = "the piece on the disk was damaged"
    st, total, tag, C = fetch(x["url"], have, x["tag"])
    if have and (st != 206 or x["tag"] and tag and tag != x["tag"]): have = 0; new = "the file changed on the other side"; st, total, tag, C = (st, total, tag, C) if st == 200 else fetch(x["url"])
    if total and (total > MOST or shutil.disk_usage(part.parent).free < total * 1.1): raise Refused(f"It is {size(total)}, that is too much for this disk.", "limit")
    h = hashlib.sha256(); got = 0
    if have: h.update(part.read_bytes()); got = have
    try:
        with open(part, "ab" if have else "wb") as f:
            for b in C: f.write(b); h.update(b); got += len(b)
    except (OSError, ConnectionError): pass
    x = store.put("download", {"got": got, "print": h.hexdigest(), "tag": tag, "total": total, "status": "done" if total is None or got == total else "stopped"}, id=x["id"], by="jarvis", keep=False)
    if x["status"] == "done": p = free(pathlib.Path(x["path"])); os.rename(part, p); x = store.put("download", {"path": str(p)}, id=x["id"], by="jarvis"); S.index(True)
    return x, have, new
@tool("download", "Load one file from an address you give into your downloads folder", M, "ask", {"url": T}, need=["url"], hear=[r"^download (?P<url>https?://\S+)$"])
def download(ctx, url):
    u = web.url_of(url); web.public(u); d = folder_of("downloads", need=False) or (tools_mac.roots() or [None])[0]
    if not d: raise Refused("Approve a folder first, for example Downloads.", "not_ready")
    n = re.sub(r"[^\w .()-]+", " ", urllib.parse.unquote(urllib.parse.urlsplit(u).path.rsplit("/", 1)[-1])).strip(" .") or "download"; x = store.put("download", {"title": n, "url": u, "path": str(tools_mac.inside(str(pathlib.Path(d) / n), new=True)), "got": 0, "print": "", "tag": "", "total": None, "status": "stopped"}, key=u, by="owner"); x, _, _ = pull(x); return told(x, 0, "")
def told(x, have, new):
    if x["status"] != "done": return {"say": f"{x['title']} stopped at {size(x['got'])}" + (f" of {size(x['total'])}" if x["total"] else "") + ". Say resume the download and it goes on from there.", "download": x, "ok": False, "kind": "failed"}
    return {"say": f"{pathlib.Path(x['path']).name} is complete, {size(x['got'])}" + (f"; {size(have)} of it was here already" if have else "") + (f". I had to start over: {new}" if new else "") + ".", "download": x, "path": x["path"], "from": have}
@tool("download_resume", "Go on with a download that was cut off", M, "write", {"what": T}, hear=[r"^(?:resume|continue|restart|go on with|finish) (?:the |my )?(?:last |interrupted |stopped )*(?P<what>.*?) ?(?:downloads?|transfer)$"])
def download_resume(ctx, what=""):
    x = next((x for x in store.find("download", limit=50, status="stopped") if what.lower() in x["title"].lower()), None)
    if not x: raise Refused("No download was cut off.", "bad_input")
    return told(*pull(x))
