"""Everything he says and does, written into his own Obsidian vault by itself (docs/os/OBSIDIAN.md).

FOR OTHER LANES (videos, briefs, anything): one function writes a whole note, the same on Mac, PC and from a page:

    from core import journal
    journal.note("Videos/Olympus/How prop rules work.md", "# How prop rules work\\n...", tags=["video"], source="https://...")
        -> {"ok": True, "path": "Videos/Olympus/How prop rules work.md", "waiting": False}

  * folders: Videos/, Journal/, Claude/Chats/, Claude/Work found.md. Anything else is refused: the rest of the vault is his.
  * the front lines (tags, made-by, date, source) are added here; your text starts at "# Title". Keys, card numbers, passwords are blacked out here.
  * calling it again with the same path replaces YOUR note. A note he wrote or changed the "made-by" line of is never touched ({"ok": False}).
  * no vault on this computer yet: the note waits in ~/.olympus/core.db and is written once there is one ("waiting": True). Nothing to do for you.
  * [[links]]: journal.names() = the notes that exist; journal.linkify(text) links the ones a text names. fname(title) = a safe file name.
From a page (computer or phone): OlyJournal.note(path, text, {tags, source}) in renaissance/os/journal.js. It goes to this function through the tool
  "journal_note", or on a phone straight to the private vault, or waits on the device.

Layout: Journal/<year>/<day>.md shows the day; each device writes only its own part (Journal/<year>/parts/<day> Mac.md, PC, Phone), so two devices never
change the same file. The day page has the same bytes whoever makes it, so it cannot clash either. Every line ends in ^id: Obsidian's own anchor, used for
links to the exact line and to never write a line twice."""
import contextlib, datetime as dt, hashlib, json, os, pathlib, platform, re, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from tools import obsidian_text as text                                  # the one scrub (keys, cards, passwords) and the [[link]] maker
from . import store

try: from zoneinfo import ZoneInfo; ET = ZoneInfo("America/New_York")
except Exception: ET = None                                              # Windows without a time zone list: the computer's own time
fname, MARK = text.fname, 'made-by: "olympus_journal"'
PARTS = {"Journal": ("Mac", "PC", "Phone"), "Claude/Chats": ("Mac", "PC", "Cloud")}
MINE = ("Videos/", "Journal/", "Claude/Chats/", "Claude/Work found.md")


# ---- where the vault is
def device(): return os.environ.get("OLYMPUS_DEVICE") or {"Darwin": "Mac", "Windows": "PC"}.get(platform.system(), "Cloud")


def _is_vault(p): return p.is_dir() and any((p / x).is_dir() for x in (".obsidian", ".git", "ZEUS Brain"))
def vault():
    """the vault folder on this computer, or None. First the ones set by hand, then "Olympus Notes" (docs/mac/obsidian.sh), then the ones the Obsidian app knows"""
    home = pathlib.Path.home()
    def look(f, get):
        with contextlib.suppress(OSError, ValueError, AttributeError, TypeError): return get(json.loads(pathlib.Path(f).read_text("utf-8")))
    for v in (os.environ.get("OLYMPUS_VAULT"), os.environ.get("OLY_VAULT"), os.environ.get("LE_OBSIDIAN_VAULT")):
        if v: p = pathlib.Path(v).expanduser(); return p if _is_vault(p) else None
    first = [look(ROOT / "data/obsidian_sync.json", lambda d: d.get("vault")), home / "Olympus Notes", home / "Documents/Olympus Notes"]
    for p in first:
        if p and _is_vault(pathlib.Path(p)): return pathlib.Path(p)
    app = {"Darwin": home / "Library/Application Support/obsidian", "Windows": pathlib.Path(os.environ.get("APPDATA") or home) / "obsidian"}.get(platform.system(), home / ".config/obsidian")
    known = look(app / "obsidian.json", lambda d: [v["path"] for v in d["vaults"].values()]) or []
    return next((pathlib.Path(p) for p in known if (pathlib.Path(p) / "ZEUS Brain").is_dir()), None)          # only the Olympus one, not another vault of his


# ---- small helpers
def when(ts): return dt.datetime.fromtimestamp(ts, ET)
def day_of(ts): return when(ts).strftime("%Y-%m-%d")
def clock(ts): return when(ts).strftime("%H:%M")
def key(*a): return hashlib.sha1("\0".join(map(str, a)).encode("utf-8", "replace")).hexdigest()[:9]
def day_words(day): d = dt.date.fromisoformat(day); return f"{d:%A %b} {d.day}, {d.year}"
def scrub(s): return text.strict(store.clean(str(s or "")))


def safe(s):
    """scrubbed, and nothing in it that runs or loads by itself inside Obsidian (script blocks, pictures from the web)"""
    s = re.sub(r"(?im)^(\s*(?:>\s*)*(?:```+|~~~+)\s*)(?:dataview\w*|query|tasks|base|button|templater\w*|js-engine|html)\b.*$", r"\1text", scrub(s).replace("\r\n", "\n"))
    return re.sub(r"!(\[[^\]]*\]\(\s*<?\w+:)", r"\1", re.sub(r"(?i)<(/?(?:script|iframe|object|embed|img|video|audio|link|style)\b)", r"&lt;\1", s))


def read(p):
    try: return pathlib.Path(p).read_text("utf-8")
    except (OSError, UnicodeDecodeError): return ""


def write(p, s):
    p = pathlib.Path(p)
    if p.is_file() and read(p) == s: return False
    p.parent.mkdir(parents=True, exist_ok=True); tmp = p.with_name(f".{p.name}.{os.getpid()}.tmp")
    try:
        tmp.write_bytes(s.encode("utf-8", "replace"))
        for n in range(5):
            try: os.replace(tmp, p); return True
            except PermissionError:                                      # Windows: Obsidian or Git has it open for a moment
                if n == 4: raise
                time.sleep(.2)
    finally:
        with contextlib.suppress(OSError): tmp.unlink()


def ours(p):
    """True for a note that is not there yet, is empty (a tapped link makes one), or was made here"""
    if not os.path.lexists(p): return True
    if os.path.islink(p) or not os.path.isfile(p): return False
    try: s = pathlib.Path(p).read_text("utf-8")
    except (OSError, UnicodeDecodeError): return False
    return not s.strip() or s.startswith("---") and MARK in s.split("\n---", 1)[0]


def allowed(rel):
    rel = str(rel).replace("\\", "/")
    return rel if rel.endswith(".md") and rel.startswith(MINE) and not re.search(r'(^|/)\.|[:*?"<>|#^\[\]\x00-\x1f]|//', rel) else ""


@contextlib.contextmanager
def lock(name, folder=None, wait=20, old=120):
    """one writer at a time on this computer, also between the core and a Claude chat; a lock left by a crash is taken over"""
    p = pathlib.Path(folder or store.home()) / f"{name}.lock"; p.parent.mkdir(parents=True, exist_ok=True); end = time.time() + wait
    while True:
        try: os.close(os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)); break
        except (FileExistsError, PermissionError):
            with contextlib.suppress(OSError):
                if time.time() - p.stat().st_mtime > old: p.unlink(); continue
            if time.time() > end: raise TimeoutError(f"{name} is busy")
            time.sleep(.05)
    try: yield
    finally:
        with contextlib.suppress(OSError): p.unlink()


def front(tags, **kv): return "\n".join(["---", "tags:"] + [f"  - {re.sub(r'[^a-z0-9_/-]+', '-', str(t).lower()).strip('-') or 'note'}" for t in tags] + [MARK] + [f"{k}: {json.dumps(str(v), ensure_ascii=False)}" for k, v in kv.items() if v] + ["---", ""])


_names = {}
def names(v=None):
    """{title: path} of the notes in the vault (looked up again every 5 minutes)"""
    v = v or vault()
    if not v: return {}
    if (got := _names.get(str(v))) and time.time() - got[0] < 300: return got[1]
    out = {}
    for d, sub, files in os.walk(v):
        sub[:] = [x for x in sub if not x.startswith(".") and x != "parts"]
        for f in files:
            if f.endswith(".md") and not re.match(r"\d{4}-\d\d-\d\d", f): out.setdefault(f[:-3], os.path.relpath(os.path.join(d, f), v).replace(os.sep, "/"))
    _names[str(v)] = (time.time(), out); return out


def linkify(s, v=None):
    """the notes a text names become [[links]]; code stays as it is"""
    n = {k: p for k, p in names(v).items() if p.startswith(("ZEUS Brain/", "Videos/")) or " " in k}
    return "".join(x if i % 2 else text.linkify(x, n) for i, x in enumerate(re.split(r"(```.*?(?:```|\Z))", str(s), flags=re.S)))


# ---- a day: one page to read, one file per device to write
START = re.compile(r"(?m)^(?=(?:- |> \[!\w+\]-? )\d\d:\d\d )")
TITLE = {"Journal": "Olympus", "Claude/Chats": "Chats with Claude"}
def folder(top, day): return f"{top}/{day[:4]}" if top == "Journal" else top
def part(top, day, dev): return f"{folder(top, day)}/parts/{day} {dev}.md"
def page(top, day):
    """the same bytes on every device"""
    other = f"[[Claude/Chats/{day}|chats with Claude]]" if top == "Journal" else f"[[{folder('Journal', day)}/{day}|the day in Olympus]]"
    return front([top.lower()], date=day) + f"# {TITLE[top]}, {day_words(day)}\n\n{other} · [[Claude Home]] · [[ZEUS Home]]\n\n" + "\n\n".join(f"![[{part(top, day, d)[:-3]}]]" for d in PARTS[top]) + "\n"


def split(s):
    """(the top of the file, [entries])"""
    i = START.search(s); head, body = (s[:i.start()], s[i.start():]) if i else (s, "")
    return head, [x.rstrip() for x in START.split(body) if x.strip()]


def ids(s): return set(re.findall(r"\^([a-z0-9]{6,12})[ \t]*$", s, re.M))
def add(v, top, day, entries, dev=None):
    """put [(id, "HH:MM", text)] into this device's part of the day, in order of time, each id once. Returns the paths that changed"""
    dev = dev or device(); rel = part(top, day, dev); p = pathlib.Path(v) / rel
    if not ours(p): raise PermissionError(f"{rel} is not a note Olympus made: left alone")
    old = read(p); head, L = split(old); have = ids(old); gap = "\n\n" if top == "Claude/Chats" else "\n"; at = lambda x: re.search(r"\d\d:\d\d", x)[0]
    for id, t, s in entries:
        if id in have: continue
        have.add(id); i = len(L)
        while i and at(L[i - 1]) > t: i -= 1
        L.insert(i, s.rstrip())
    out = []
    if write(p, (head if head.strip() else front([top.lower() + "/part"], date=day, device=dev) + f"## {dev}\n\n") + gap.join(L) + "\n"): out.append(rel)
    d = f"{folder(top, day)}/{day}.md"
    if ours(pathlib.Path(v) / d) and write(pathlib.Path(v) / d, page(top, day)): out.append(d)
    return out


# ---- a whole note (the door for the other lanes)
def put_note(v, rel, body, tags=(), source="", day=""):
    p = pathlib.Path(v) / rel
    if not ours(p) or not p.parent.resolve().is_relative_to(pathlib.Path(v).resolve()): return False
    write(p, front(tags or [rel.split("/")[0].lower()], date=day or day_of(time.time()), source=scrub(source)) + safe(body).strip() + "\n"); return True
