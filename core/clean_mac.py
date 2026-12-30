"""The reversible clean-up: look -> preview in batches -> the owner's yes to one batch -> move -> undo. docs/os/CLEANUP.md

It only ever renames files on the same disk (dates, tags and bytes stay as they are) and never replaces, copies, deletes or opens a cloud file.
Only loose files at the top of a folder the owner approved are ever proposed; what sits in a subfolder is counted, never moved.
Every run writes its list first, then one line before and one after each move (~/.olympus/clean/<run>.jsonl), so a kill in the middle loses nothing.
    python3 -m core.clean_mac list | undo <run>          (the owner's own hand, works without the app)"""
import contextlib, ctypes, errno, hashlib, itertools, json, os, pathlib, re, secrets, stat, subprocess, sys, time, unicodedata, urllib.parse
from . import store
from .tools import Refused, tool
try: import fcntl
except ImportError: fcntl = None                         # Windows: nothing here works there, and approved() stays empty

ARCHIVE, DAY, G = "Olympus Archive", 86400, "Mac and Olympus"
APPS = {".app", ".photoslibrary", ".photolibrary", ".aplibrary", ".musiclibrary", ".tvlibrary", ".imovielibrary", ".fcpbundle", ".logicx", ".band", ".lrlibrary", ".lrdata", ".sparsebundle", ".xcodeproj", ".xcworkspace",
        ".framework", ".bundle", ".plugin", ".rtfd", ".pages", ".numbers", ".key", ".vmwarevm", ".pvm", ".utm", ".backupdb", ".theater", ".dtbase2", ".scriv"}
NOT_IN = {"node_modules", "venv", "__pycache__", "library", "applications", "public", "shared", "backup", "backups", ARCHIVE.lower()}
KEYS = re.compile(r"passw|credential|secret|token|seed.?phrase|recovery|2fa|backup.?code|wallet|keychain|^id_(rsa|ed25519|ecdsa|dsa)|^\.?env\b|\.(pem|p12|pfx|key|kdbx?|ovpn|jks|gpg|asc|ppk|mobileprovision|cer|crt|1pux|agilekeychain)$", re.I)
SHOT = re.compile(r"^(screen ?shot|screen recording|simulator screen ?shot|cleanshot|bildschirmfoto|capture d.écran)\b.*\.(png|jpe?g|heic|mov|mp4|gif)$", re.I | re.S)
SETUP, EXPORT = {".dmg", ".pkg", ".mpkg", ".iso", ".xip", ".exe", ".msi"}, re.compile(r"(\bexport(ed|s)?\b.*\.(zip|xlsx?|pdf|json|txt)|\.(csv|tsv|ics|vcf|mbox))$", re.I)
HALF, TEXT = {".crdownload", ".part", ".partial", ".download", ".tmp"}, {".html", ".htm", ".css", ".js", ".ts", ".tsx", ".jsx", ".py", ".md", ".json", ".xml", ".fcpxml", ".svg", ".tex", ".yml", ".yaml", ".toml", ".sh", ".ipynb", ".csproj", ".txt"}


# ---- the folders he approved
def approved(): return [] if fcntl is None else [p for p in map(pathlib.Path, store.meta("clean_folders") or []) if p.is_dir() and not p.is_symlink()]
def _repo(p): return any((p / x).exists() for x in (".git", ".hg", ".svn")) or all((p / x).exists() for x in ("HEAD", "objects", "refs"))
def _cloud(p): return "Library" in p.parts                               # Drive, Dropbox, OneDrive and iCloud Drive all live in ~/Library: looked at, never moved
def _inside(p, root): return p == root or root in p.parents


def allowed(path):
    """the folder if it may be approved, else Refused"""
    home, p = pathlib.Path.home().resolve(), pathlib.Path(os.path.expanduser(path)).resolve(); rel = p.relative_to(home).parts if _inside(p, home) else ()
    if not p.is_dir(): raise Refused("That folder is not on this computer.", "bad_input")
    cloud = rel[:2] == ("Library", "CloudStorage") and len(rel) > 2 or rel[:3] == ("Library", "Mobile Documents", "com~apple~CloudDocs")
    if not rel or not cloud and any(x.startswith(".") or x.lower() in NOT_IN or pathlib.Path(x).suffix.lower() in APPS for x in rel) or _inside(p, store.home().resolve()): raise Refused("Pick a folder inside your home folder, like Desktop or Downloads. System, app and hidden folders stay closed.", "bad_input")
    if any(_repo(x) for x in (p, *p.parents) if _inside(x, home)): raise Refused("That folder is a code project. It stays exactly as it is.", "bad_input")
    return p


# ---- what must stay where it is
def _why_not(p, s):
    """a reason to leave this file alone, from its name and its entry only (it is never opened here)"""
    fl, n = getattr(s, "st_flags", 0), p.name
    if stat.S_ISLNK(s.st_mode): return "a link to something else"
    if fl & 0x40000000 or n.endswith(".icloud") or stat.S_ISREG(s.st_mode) and s.st_size and not getattr(s, "st_blocks", 1): return "only in the cloud"
    if n.startswith(".") or fl & 0x8000: return "hidden"
    if not (stat.S_ISREG(s.st_mode) or stat.S_ISDIR(s.st_mode)): return "not a normal file"
    if KEYS.search(n): return "looks like a key or password"
    if stat.S_ISDIR(s.st_mode): return "an app or its library" if p.suffix.lower() in APPS else "a system, shared or backup folder" if n.lower() in NOT_IN else "a code project" if _repo(p) else ""
    if s.st_nlink > 1: return "linked from another place"
    if hasattr(os, "getuid") and s.st_uid != os.getuid(): return "belongs to someone else"
    if fl & 0x20002: return "locked"
    if p.suffix.lower() in APPS or re.search(r"\bbackup\b", n, re.I): return "an app library or a backup"
    if p.suffix.lower() in HALF: return "still downloading"
    return ""


def _walk(root, others=(), cap=200_000):
    """(path, stat, reason to leave it, loose) for everything under root; never follows a link, never opens a project, a library or a cloud folder"""
    todo, n = [root], 0
    while todo:
        d = todo.pop()
        try: names = sorted(os.scandir(d), key=lambda e: e.name)
        except OSError: yield d, None, "could not be read", False; continue
        for e in names:
            p = pathlib.Path(e.path)
            try: s = e.stat(follow_symlinks=False)
            except OSError: continue
            why, n = _why_not(p, s), n + 1
            if n > cap: return
            if stat.S_ISDIR(s.st_mode) and not why:
                if p not in others: todo.append(p)
            else: yield p, s, why, d == root


def _hash(p):
    h = hashlib.sha256(); fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as f:
        while b := f.read(1 << 20): h.update(b)
    return h.hexdigest()


def _open_now(paths):
    """the inode numbers of these files that a program has open (names can be written in many ways); None when it cannot be known"""
    out = set()
    for i in range(0, len(paths), 200):
        try: r = subprocess.run(["lsof", "-w", "-F", "i", "--", *map(str, paths[i:i + 200])], capture_output=True, timeout=60)
        except (OSError, subprocess.SubprocessError): return None
        out |= {int(x[1:]) for x in r.stdout.splitlines() if x[:1] == b"i" and x[1:].isdigit()}
    return out


def _mentioned(files, repos):
    """file names that code or pages nearby point at (small text files only, 3,000 at most)"""
    seen, n = set(), 0
    for p in itertools.chain(files, (p for r in repos for p, _, why, _ in _walk(r, cap=20_000) if not why)):
        if p.suffix.lower() not in TEXT: continue
        try:
            s = p.lstat()
            if s.st_size > 512_000 or not stat.S_ISREG(s.st_mode) or not getattr(s, "st_blocks", 1): continue
            t = p.read_text("utf-8", "ignore")
        except OSError: continue
        for x in re.findall(r"[^/\\\"'<>|=\n\r\t]{1,200}\.\w{1,6}", t) + re.findall(r"[^/\\\"'()<>|=\n\r\t\s]{1,200}\.\w{1,6}", t): seen.add(_same(urllib.parse.unquote(x.strip())))
        if (n := n + 1) >= 3000: break
    return seen


def _same(name): return unicodedata.normalize("NFC", name).casefold()    # the Mac treats "A.png" and "a.png" as one name


def look(budget=90):
    """the read-only inventory: numbers per folder, exact duplicates, and what is left alone and why. Writes nothing."""
    roots = approved(); out, files, repos, t0 = [], [], [], time.time()
    for root in roots:
        f = dict(folder=str(root), files=0, size=0, month=0, loose=0, screenshots=0, installers=0, exports=0, left={}, cloud=_cloud(root)); out.append(f)
        for p, s, why, loose in _walk(root, roots):
            if why == "a code project" and not f["cloud"]: repos.append(p)
            if why: f["left"][why] = f["left"].get(why, 0) + 1; continue
            f["files"] += 1; f["size"] += s.st_size; f["month"] += time.time() - s.st_mtime < 30 * DAY; f["loose"] += loose; files.append((p, s, loose, root))
            f["screenshots"] += bool(SHOT.match(p.name)); f["installers"] += p.suffix.lower() in SETUP; f["exports"] += bool(EXPORT.search(p.name))
    size, twins, unread = {}, {}, 0
    for x in files:
        if x[1].st_size and not _cloud(x[3]): size.setdefault(x[1].st_size, []).append(x)
    for group in sorted((g for g in size.values() if len(g) > 1), key=lambda g: g[0][1].st_size):
        for x in group:
            if time.time() - t0 > budget: unread += 1; continue
            with contextlib.suppress(OSError): twins.setdefault(_hash(x[0]), []).append(x)
    return dict(folders=out, files=files, repos=repos, twins=[g for g in twins.values() if len(g) > 1], unread=unread)


# ---- the preview
def _sig(s): return [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns]
def _dir(): d = store.home() / "clean"; d.mkdir(exist_ok=True, mode=0o700); return d


def _folder(root, *names):
    """root/names, using a folder that is already there under the same name"""
    d = root
    for n in names: d = next((x for x in (d.iterdir() if d.is_dir() else ()) if _same(x.name) == _same(n) and x.is_dir() and not x.is_symlink()), d / n)
    return d


def _projects():
    """(words, folder) of each project whose folder is an approved one"""
    ok = approved(); out = []
    for r in store.find("project", scope="real", limit=500):
        f = pathlib.Path(r.get("folder") or "/")
        if len(w := _same(r.get("title", ""))) > 3 and f.is_dir() and not _cloud(f) and any(_inside(f.resolve(), a) for a in ok) and not _repo(f): out.append((re.compile(rf"(?<!\w){re.escape(w).replace(chr(92) + ' ', '[ _-]+')}(?!\w)"), f.resolve(), r["title"]))
    return out


def preview(budget=90):
    """a plan in batches, saved as one private file; nothing moves"""
    L = look(budget); now, loose = time.time(), [x for x in L["files"] if x[2] and not _cloud(x[3])]; used = _open_now([x[0] for x in loose]); links = _mentioned([x[0] for x in loose], L["repos"]); left, taken, seen = [], set(), set()
    if used is None: raise Refused("I could not check which files are open right now, so I propose nothing.", "not_ready")
    keep_of = {}
    for g in L["twins"]:                                # the copy to keep: pointed at > filed in a folder > a plain name > the oldest
        g = sorted(g, key=lambda x: (_same(x[0].name) not in links, x[2], bool(re.search(r"( copy( \d+)?| ?\(\d+\)| \d)$", x[0].stem, re.I)), x[1].st_mtime, len(x[0].name)))
        for x in g[1:]: keep_of[x[0]] = g[0]
    P, B = _projects(), {k: dict(name=n, why=w, risk=r, items=[]) for k, n, w, r in (
        ("dup", "Exact duplicates", "The same file, byte for byte, is kept in the place shown.", "Very low. Only the extra copy moves, to the archive."),
        ("shot", "Loose screenshots", "Screenshots go in one folder, by month.", "Low. A note or page outside these folders that shows the file by its place would lose it; undo brings it back."),
        ("setup", "Old installers", "Only needed to install an app once; the app itself is not touched.", "Low. To the archive, not deleted."),
        ("export", "Old exports", "Exports nobody changed for 30 days.", "Low to medium. If a sheet reads the file from its old place, undo it."),
        ("project", "Files of a project", "The name of the file has the name of the project in it.", "Medium. Check the list: the match is by name."))}
    def add(kind, x, to_dir, why, **more):
        p, s = x[0], x[1]; to, n = to_dir / p.name, 2
        if to_dir not in seen: seen.add(to_dir); taken.update(_same(str(q)) for q in (to_dir.iterdir() if to_dir.is_dir() else ()))
        while _same(str(to)) in taken: to, n = to_dir / f"{p.stem} {n}{p.suffix}", n + 1
        taken.add(_same(str(to))); B[kind]["items"].append({"from": str(p), "to": str(to), "size": s.st_size, "why": why, "sig": _sig(s), **more})
    for x in loose:
        p, s, _, root = x; age = (now - s.st_mtime) / DAY; ext = p.suffix.lower(); hit = [q for q in P if q[0].search(_same(p.stem)) and q[1] != root]
        if s.st_ino in used: left.append([str(p), "open right now"]); continue
        if _same(p.name) in links: left.append([str(p), "a page or a code file points at it"]); continue
        if now - max(s.st_mtime, getattr(s, "st_birthtime", 0)) < DAY: left.append([str(p), "used in the last day"]); continue
        if k := keep_of.get(p): add("dup", x, _folder(root, ARCHIVE, "Duplicates"), f"Same as {k[0]}", keep=str(k[0]), keep_sig=_sig(k[1]))
        elif SHOT.match(p.name): add("shot", x, _folder(root, "Screenshots", time.strftime("%Y-%m", time.localtime(s.st_mtime))), "Screenshot")
        elif ext in SETUP and age > 7: add("setup", x, _folder(root, ARCHIVE, "Installers"), f"Installer, {age:.0f} days old")
        elif len(hit) == 1 and hit[0][1].stat().st_dev == s.st_dev: add("project", x, hit[0][1], f"Belongs to {hit[0][2]}")
        elif EXPORT.search(p.name) and age > 30: add("export", x, _folder(root, ARCHIVE, "Old exports"), f"Export, {age:.0f} days old")
        else: left.append([str(p), "not sure where it belongs"])
    batches = [{**b, "kind": k, "count": len(b["items"]), "size": sum(i["size"] for i in b["items"]), "stamp": _stamp(b["items"])} for k, b in B.items() if b["items"]]
    for n, b in enumerate(batches, 1): b["n"] = n
    plan = dict(id=time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2), made=now, folders=L["folders"], batches=batches, left=left, unread=L["unread"], roots=[str(r) for r in approved()],
                extra=sum(b["size"] for b in batches if b["kind"] in ("dup", "setup")), sorted=sum(b["size"] for b in batches if b["kind"] not in ("dup", "setup")), nested=sum(1 for g in L["twins"] for x in g if not x[2]))
    _write(_dir() / f"plan-{plan['id']}.json", plan); return plan


def _stamp(items): return hashlib.sha256(json.dumps(items, sort_keys=True).encode()).hexdigest()[:16]
def _write(p, d):
    t = p.with_suffix(".new"); fd = os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f: json.dump(d, f); f.flush(); os.fsync(f.fileno())
    os.replace(t, p)


# ---- the runner
_c = fcntl and ctypes.CDLL(None, use_errno=True)
def move(a, b):
    """rename that fails when the new name exists: one step for the system, so it is either done or not"""
    a, b = os.fsencode(a), os.fsencode(b); r = _c.renamex_np(a, b, 4) if sys.platform == "darwin" else _c.renameat2(-100, a, -100, b, 1)
    if r: e = ctypes.get_errno(); raise OSError(e, os.strerror(e))


@contextlib.contextmanager
def _alone():
    with open(_dir() / "lock", "w") as f:
        try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: raise Refused("Another clean-up is running right now.", "failed")
        yield


def _file(run):
    p = _dir() / f"{run}.jsonl"
    if not re.fullmatch(r"run-[\w-]+", run) or not p.is_file(): raise Refused("I have no clean-up with that name.", "bad_input")
    return p


def _note(f, **d): f.write(json.dumps(d) + "\n"); f.flush(); os.fsync(f.fileno())


def _append(p):
    """open for adding; a line cut in half by a kill gets its line end first"""
    torn = p.stat().st_size and p.read_bytes()[-1:] != b"\n"; f = open(p, "a"); f.write("\n" if torn else ""); return f


def state(run):
    """what really happened, from the list and from the disk itself (a kill can fall between a move and its line)"""
    head, st, dirs = None, {}, []
    for l in _file(run).read_text().splitlines():
        try: d = json.loads(l)
        except ValueError: continue
        if head is None: head = d
        elif "dir" in d: dirs.append(d["dir"])
        elif "i" in d: st[d["i"]] = d
    for i, d in st.items():
        if d["s"] in ("start", "back?"): x = head["items"][i]; there = _is(x["to"], x["sig"]); d["s"] = "moved" if there or d["s"] == "back?" and os.path.lexists(x["to"]) else "back" if d["s"] == "back?" else "todo"
    return head, st, dirs


def _is(p, sig):
    try: return _sig(os.lstat(p))[:2] == sig[:2]
    except OSError: return False


def _changed(x, roots, now):
    """a reason not to move this one now, or "" """
    a, b = pathlib.Path(x["from"]), pathlib.Path(x["to"])
    try: s = a.lstat()
    except OSError: return "it is not there any more"
    if _sig(s) != x["sig"]: return "it changed since the preview"
    if w := _why_not(a, s): return w
    if a.parent.resolve() != a.parent or not any(a.parent == r for r in roots): return "its folder is not an approved one"
    if not any(_inside(b.parent.resolve(), r) for r in roots) or b.parent.resolve() != b.parent: return "the new place is outside your approved folders"
    if any(_repo(q) for q in b.parents if any(_inside(q, r) for r in roots)): return "the new place is a code project"
    if os.path.lexists(b): return "a file with that name is already there"
    if x["sig"][1] in now: return "open right now"
    if k := x.get("keep"):
        try:
            if _sig(os.lstat(k)) != x["keep_sig"] or _hash(k) != _hash(a): return "the two copies are not the same any more"
        except OSError: return "the copy to keep is not there any more"
    return ""


def run(plan, batch, stamp, stopped=lambda: False):
    """move one approved batch; what changed since the preview is skipped and named"""
    p = _dir() / f"plan-{plan}.json"
    if not re.fullmatch(r"[\w-]+", plan) or not p.is_file(): raise Refused("That preview is gone. Make a new one.", "bad_input")
    b = next((b for b in json.loads(p.read_text())["batches"] if b["n"] == batch), None)
    if not b or stamp != b["stamp"] or stamp != _stamp(b["items"]): raise Refused("This is not the list you approved. Make a new preview.", "denied")
    with _alone():
        rid = f"run-{plan}-{batch}"; f = _dir() / f"{rid}.jsonl"; roots = [r.resolve() for r in approved()]; items = b["items"]
        if not f.exists():
            t = f.with_suffix(".new")
            with open(os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as h: _note(h, run=rid, name=b["name"], made=time.time(), items=items)
            os.replace(t, f)
        _, st, dirs = state(rid)
        if any(d["s"] in ("back", "stay") for d in st.values()): raise Refused("This one was undone. Make a new preview to do it again.", "bad_input")
        now = _open_now([i["from"] for i in items])
        if now is None: raise Refused("I could not check which files are open right now, so nothing moved.", "not_ready")
        with _append(f) as h:
            for i, x in enumerate(items):
                if st.get(i, {}).get("s") == "moved": continue
                if stopped(): break
                if why := _changed(x, roots, now): _note(h, i=i, s="skip", why=why); continue
                try:
                    for d in reversed([q for q in pathlib.Path(x["to"]).parents if not q.exists()]): _note(h, dir=str(d)); d.mkdir(exist_ok=True)
                    _note(h, i=i, s="start"); move(x["from"], x["to"]); _note(h, i=i, s="moved")
                except OSError as e: _note(h, i=i, s="skip", why={errno.EEXIST: "a file with that name is already there", errno.EXDEV: "it is on another disk"}.get(e.errno, f"the system said no ({os.strerror(e.errno or 0)})"))
    return report(rid)


def undo(run, stopped=lambda: False):
    """every moved file back to its old place and name; safe to call again after a kill"""
    with _alone():
        head, st, dirs = state(run)
        with _append(_file(run)) as h:
            for i in sorted(st, reverse=True):
                if st[i]["s"] not in ("moved", "stay"): continue
                if stopped(): break
                a, b = head["items"][i]["from"], head["items"][i]["to"]
                try: os.path.isdir(os.path.dirname(a)) or os.makedirs(os.path.dirname(a)); _note(h, i=i, s="back?"); move(b, a); _note(h, i=i, s="back")
                except OSError as e: _note(h, i=i, s="stay", why={errno.EEXIST: "a new file has the old name", errno.ENOENT: "it was moved or removed by hand"}.get(e.errno, os.strerror(e.errno or 0)))
            for d in reversed(dirs):
                with contextlib.suppress(OSError): os.rmdir(d)          # only a folder this run made, only when it is empty
    return report(run)


def report(run):
    head, st, _ = state(run); n = lambda s: sum(d["s"] == s for d in st.values()); items = head["items"]
    return dict(run=run, name=head["name"], made=head["made"], total=len(items), moved=n("moved") + n("stay"), back=n("back"), left=[[items[i]["from"], d["why"]] for i, d in st.items() if d["s"] in ("skip", "stay")],
                todo=sum(st.get(i, {"s": "todo"})["s"] == "todo" for i in range(len(items))), size=sum(items[i]["size"] for i, d in st.items() if d["s"] in ("moved", "stay")))


def runs(): return sorted((report(p.stem) for p in _dir().glob("run-*.jsonl")), key=lambda r: -r["made"])
def _mb(n): return f"{n / 1e9:.1f} GB" if n >= 1e9 else f"{n / 1e6:.0f} MB" if n >= 1e6 else f"{n / 1e3:.0f} KB"
def _n(n, one, many=None): return f"{n:,} {one if n == 1 else many or one + 's'}"
def _stop(): return bool(store.meta("stop"))
def _here(): return True if fcntl else "The clean-up works on the Mac."
def _any(): return _here() if not fcntl else True if approved() else "Choose a folder first, for example Downloads."


# ---- the tools
@tool("clean_folders", "Show the folders you approved for the clean-up", G, hear=[r"(?:which|what|show|list).{0,12}folders.{0,20}(?:look|approved)"])
def clean_folders(ctx): f = [str(p) for p in approved()]; return {"say": f"{_n(len(f), 'folder')} approved.", "folders": f, "suggest": [str(p) for n in ("Desktop", "Downloads", "Documents") if (p := pathlib.Path.home() / n).is_dir() and str(p) not in f]}


@tool("clean_folder_add", "Let the clean-up look in this folder", G, "ask", {"path": {"type": "string", "maxLength": 1000}}, need=["path"], ready=_here, hear=[r"let (?:the clean-?up|jarvis|you) look in (?P<path>[~/].+)"])
def clean_folder_add(ctx, path): p = allowed(path); store.meta("clean_folders", sorted({*(store.meta("clean_folders") or []), str(p)})); return {"say": f"{p.name} is approved. Nothing moves without a new yes.", "folders": store.meta("clean_folders")}


@tool("clean_folder_remove", "Stop looking in this folder", G, "write", {"path": {"type": "string", "maxLength": 1000}}, need=["path"])
def clean_folder_remove(ctx, path): store.meta("clean_folders", [x for x in store.meta("clean_folders") or [] if x != path]); return {"say": "Done. I do not look there any more."}


@tool("clean_look", "Count what is in your approved folders (changes nothing)", G, ready=_any, hear=[r"(?:how (?:full|messy) (?:is|are)|what is in) my (?:mac|desktop|downloads|documents|folders)"])
def clean_look(ctx):
    L = look(); extra = sum(x[1].st_size for g in L["twins"] for x in g[1:])
    return {"say": f"{_n(sum(f['files'] for f in L['folders']), 'file')}, {_mb(sum(f['size'] for f in L['folders']))}. Extra exact copies take {_mb(extra)}.", "folders": L["folders"], "extra": extra, "unread": L["unread"], "projects": len(L["repos"])}


@tool("clean_preview", "Show what a clean-up would move, in batches (nothing moves)", G, "write", ready=_any, hear=[r"(?:clean(?: ?up)?|tidy(?: up)?|organi[sz]e) my (?:mac(?:book)?|computer|desktop|downloads|documents|files|folders)"])
def clean_preview(ctx):
    p = preview(); n = sum(b["count"] for b in p["batches"]); return {"say": f"{_n(n, 'file')} could move, in {_n(len(p['batches']), 'batch', 'batches')}. {_n(len(p['left']), 'loose file stays', 'loose files stay')} in place." if n else "Nothing to move. Your folders are tidy, or I am not sure enough.", "plan": p}


@tool("clean_run", "Move the files of one clean-up batch", G, "ask", {"plan": {"type": "string", "maxLength": 60}, "batch": {"type": "integer", "minimum": 1, "maximum": 9}, "stamp": {"type": "string", "maxLength": 40}}, need=["plan", "batch", "stamp"], ready=_any)
def clean_run(ctx, plan, batch, stamp): r = run(plan, batch, stamp, _stop); return {"say": f"{_n(r['moved'], 'file')} moved, {len(r['left'])} left where they were." + (f" {r['todo']} still to do." if r["todo"] else "") + " Undo brings everything back.", "report": r}


@tool("clean_undo", "Put every file of a clean-up back where it was", G, "ask", {"run": {"type": "string", "maxLength": 80}}, need=["run"], ready=_here)
def clean_undo(ctx, run): r = undo(run, _stop); return {"say": f"{_n(r['back'], 'file')} back in the old place." + (f" {r['moved']} could not go back: see the list." if r["moved"] else ""), "report": r}


@tool("clean_history", "Show the clean-ups so far, with undo", G, hear=[r"(?:show|list|undo).{0,12}clean-?ups?"])
def clean_history(ctx): r = runs(); return {"say": f"{_n(len(r), 'clean-up')} so far.", "runs": r}


if __name__ == "__main__":
    a = sys.argv[1:]
    try: print("\n".join(f"{r['run']}  {r['name']}: {r['moved']} moved, {r['back']} back, {r['todo']} not done" for r in runs()) or "No clean-up yet." if a[:1] == ["list"] else (lambda r: f"{r['back']} back in the old place, {r['moved']} could not go back.")(undo(a[1])) if a[:1] == ["undo"] and len(a) == 2 else __doc__)
    except Refused as e: sys.exit(str(e))
