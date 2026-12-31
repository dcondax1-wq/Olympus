"""Everything he says and does, written into his own Obsidian vault by itself (docs/os/OBSIDIAN.md).

FOR OTHER LANES (videos, briefs, anything): one function writes a whole note, the same on Mac, PC and from a page:

    from core import journal
    journal.note("Videos/Olympus/How prop rules work.md", "# How prop rules work\\n...", tags=["video"], source="https://...")
        -> {"ok": True, "path": "Videos/Olympus/How prop rules work.md", "waiting": False}

  * folders: Videos/, Journal/, Claude/Chats/, Claude/Work found.md, Jobs for Claude/ (what he hands to Claude, jarvis/jobs.js). Anything else is refused: the rest of the vault is his.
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
MINE = ("Videos/", "Journal/", "Claude/Chats/", "Claude/Work found.md", "Jobs for Claude/")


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


# ---- what waits: a table of its own in ~/.olympus/core.db (not a record: his searches stay clean). A row stays after it is written, without its text, so nothing comes twice
KINDS = {"talk": "What you say to JARVIS, FRIDAY and EDITH, and their answers", "missions": "Missions, their steps and your OKs", "plans": "Tasks, dates and plans", "work": "Drafts, files, decisions and records",
         "pages": "What you do on the dashboards", "claude": "Your chats with Claude Code"}
@contextlib.contextmanager
def table():
    with store.db() as c: c.execute("CREATE TABLE IF NOT EXISTS journal(id TEXT PRIMARY KEY, at REAL, kind TEXT, who TEXT, text TEXT, more TEXT, state TEXT, wrote REAL)"); yield c


def settings(**new):
    with store.db():
        s = {"on": True, "not": [], "until": 0, **(store.meta("journal") or {})}
        if new: s.update(new); store.meta("journal", s)
    return s
def on(kind=None): s = settings(); return s["on"] and s["until"] <= time.time() and kind not in s["not"]


def line(say, who="Olympus", kind="work", at=None, id=None, answer="", long="", title="", wanted=None):
    """one line for his day; long = the whole text, which becomes a note of its own with a link in the line. False: it was there already, or this kind is switched off"""
    at, id = at or time.time(), id or key(who, say, time.time())
    if kind in KINDS and not (on(kind) if wanted is None else kind in wanted): return False
    more = json.dumps({"answer": scrub(answer), "long": scrub(long)[:60000], "title": scrub(title)})
    with table() as c: return c.execute("INSERT OR IGNORE INTO journal VALUES(?,?,?,?,?,?,'waiting',NULL)", (id, at, kind, who, scrub(say), more)).rowcount > 0


def note(path, body, tags=(), source="", day=""):
    """a whole note (see the top of this file)"""
    rel = allowed(path)
    if not rel: return {"ok": False, "path": path, "waiting": False, "say": "Notes can only go into Videos, Journal, Claude/Chats or Jobs for Claude."}
    v = vault()
    if v and not ours(v / rel): return {"ok": False, "path": rel, "waiting": False, "say": "There is already a note of yours with that name. I left it alone."}
    more = json.dumps({"tags": list(tags), "source": scrub(source), "day": day or day_of(time.time())})
    with table() as c: c.execute("INSERT OR REPLACE INTO journal VALUES(?,?,'note','',?,?,'waiting',NULL)", (key("note", rel), time.time(), json.dumps([rel, scrub(body)]), more))
    flush()
    with table() as c: w = c.execute("SELECT state FROM journal WHERE id=?", (key("note", rel),)).fetchone()[0] == "waiting"
    return {"ok": True, "path": rel, "waiting": w}


def flush():
    """write what waits. Nothing is marked as written before it is on the disk; a crash in between writes it again, and the ^id stops it from standing there twice"""
    v = vault()
    if not v or not on(): return 0
    n, why = 0, ""
    try:
        with lock("journal"):
            with table() as c: rows = [dict(r) for r in c.execute("SELECT * FROM journal WHERE state='waiting' ORDER BY at LIMIT 1000")]
            days, done = {}, []
            for r in rows:
                m = json.loads(r["more"] or "{}")
                if r["kind"] == "note":
                    rel, body = json.loads(r["text"])
                    if put_note(v, rel, linkify(body, v), m["tags"], m["source"], m["day"]): done.append(r["id"])
                    else: done.append(r["id"]); store.log("jarvis", f"A note was not written: {rel} is one of yours.", level="warn")
                    continue
                day, t, one = day_of(r["at"]), clock(r["at"]), lambda s, k=700: text.oneline(safe(s), k).replace("^", "\\^")
                s, answer, link = one(r["text"]), m.get("answer") or "", ""
                if m.get("long"):
                    name = f"{day} {fname(m.get('title') or r['text'], 60)} {r['id'][:4]}"; rel = f"{folder('Journal', day)}/notes/{name}.md"
                    if put_note(v, rel, f"# {fname(m.get('title') or r['text'], 90)}\n\n{day_words(day)}, {t} · [[{folder('Journal', day)}/{day}|the day]]\n\n" + linkify(m["long"], v), ["journal/note"], "", day): link = f" [[{rel[:-3]}|all of it]]"
                L = f"- {t} **{r['who']}:** {linkify(s, v)}{'' if answer else link} ^{r['id']}" + (f"\n\t- {linkify(one(answer, 300 if link else 700), v)}{link}" if answer else "")
                days.setdefault(day, []).append((r["id"], t, L)); done.append(r["id"])
            for day, E in sorted(days.items()):
                try: add(v, "Journal", day, E)
                except PermissionError as e: why = str(e); done = [i for i in done if i not in {x[0] for x in E}]          # that page is his now: the rest goes on
            with table() as c: c.executemany("UPDATE journal SET state='written', wrote=?, text='', more='' WHERE id=? AND state='waiting'", [(time.time(), i) for i in done]); n = len(done)
    except (OSError, TimeoutError) as e: why = f"The notes folder could not be written ({type(e).__name__})."
    if why != (store.meta("journal.why") or ""): store.meta("journal.why", why or None)
    return n


def status():
    with table() as c: w, last = c.execute("SELECT (SELECT COUNT(*) FROM journal WHERE state='waiting'), (SELECT MAX(wrote) FROM journal)").fetchone()
    s, v = settings(), vault(); return {**s, "until": s["until"] if s["until"] > time.time() else 0, "waiting": w, "last": last, "vault": v.name if v else "", "why": store.meta("journal.why") or "", "kinds": KINDS}


def forget_last():
    """the last thing he said (or did on a dashboard) and what came straight out of it, taken out of the notes again -> its text or None"""
    gather(); flush()
    with table() as c: last = c.execute("SELECT * FROM journal WHERE state!='gone' AND kind IN ('talk','pages') ORDER BY at DESC, rowid DESC LIMIT 1").fetchone()
    if not last: return None
    v, day = vault(), day_of(last["at"]); say = last["text"]
    with lock("journal"):
        with table() as c: gone = [dict(r) for r in c.execute("SELECT * FROM journal WHERE id=? OR (? AND state!='gone' AND kind NOT IN ('talk','pages','note') AND at BETWEEN ? AND ?)", (last["id"], last["kind"] == "talk", last["at"] - 2, last["at"] + 1))]
        for d in {day_of(r["at"]) for r in gone} if v else ():
            p = v / part("Journal", d, device()); head, L = split(read(p)); drop = {r["id"] for r in gone}; keep = [x for x in L if not ids(x) & drop]
            for x in L:
                if ids(x) & drop:
                    say = say or re.sub(r"^- \S+ \*\*.*?:\*\* | \^\w+$", "", x.split("\n")[0])
                    for m in re.findall(r"\[\[([^\]|]*/notes/[^\]|]*)\|all of it\]\]", x):
                        f = v / f"{m}.md"
                        if f.is_file() and ours(f): f.unlink()
            if len(keep) < len(L) and ours(p): write(p, head + "\n".join(keep) + "\n")
        with table() as c: c.executemany("UPDATE journal SET state='gone', text='', more='' WHERE id=?", [(r["id"],) for r in gone])
    return text.oneline(say, 80)


# ---- reading what happened out of the core's own records: nothing in the other files has to call the journal
WHO = {"jarvis": "JARVIS", "friday": "FRIDAY", "edith": "EDITH", "owner": "You", "import": "Import"}
GROUP = {"task": "plans", "event": "plans", "project": "plans", **dict.fromkeys(("decision", "memory", "note", "brief", "draft", "file", "opportunity", "incident", "experiment", "lead", "company", "contact", "call", "inquiry", "deal", "invoice", "campaign", "site", "account", "connection", "approval"), "work"), "approval": "missions"}
QUIET = re.compile(r"\b(?:don'?t|do not|never) (?:write|note|put|log|save|keep) (?:that|this|it)\b|\boff the record\b", re.I)
def title(d): return next((str(d[k]) for k in ("title", "name", "subject", "say", "text", "email", "what") if d.get(k)), "")


def change(kind, new, old):
    """what a new version of a record means, in his words; "" = nothing worth a line"""
    t = text.oneline(title(new), 160); a, b = (old or {}).get("status"), new.get("status")
    if not t or kind == "draft" and not old and b == "sample": return ""
    if kind == "approval": return "" if old and a == b else {"waiting": f"Needs your OK: {t}", "yes": f"You said yes: {t}", "no": f"You said no: {t}"}.get(b, "")
    if kind == "memory": return "" if old else f"{'New quiz card' if new.get('card') else 'Remembered'}: {t}"
    if kind == "decision" and new.get("guess"): return f"Guess, {new.get('sure')}% sure: {t}" if not old else f"The guess {'came true' if new.get('came_true') else 'did not come true'}: {t}" if new.get("came_true") is not None and old.get("came_true") is None else ""
    if not old: return f"New {kind}: {t}" + (f" (by {str(new['due'])[:16].replace('T', ' ')})" if new.get("due") else "")
    if a != b and b: return f"{'Done' if b == 'done' else f'{kind.capitalize()} is now {b}'}: {t}"
    if old.get("due") != new.get("due") and kind in ("task", "event"): return f"Moved to {str(new.get('due') or 'no date')[:16].replace('T', ' ')}: {t}"
    return f"{kind.capitalize()} changed: {t}" if new.get("text") != old.get("text") or title(new) != title(old) else ""


def gather():
    """everything new in the records since last time becomes waiting lines. Runs every few seconds; looking twice at the same thing is harmless"""
    now, cur = time.time(), store.meta("journal.at") or 0; G, found = [*GROUP, "chat", "mission"], []
    with store.db() as c:
        R = [dict(r) for r in c.execute(f"SELECT * FROM records WHERE scope='real' AND (at>? OR gone>?) AND kind IN ({','.join('?' * len(G))}) ORDER BY at", (cur - 5, cur - 5, *G))]
        H = {r["id"]: [dict(x) for x in c.execute("SELECT * FROM revisions WHERE id=? ORDER BY rev", (r["id"],))] for r in R if r["kind"] in GROUP}
    for r in R:
        d, k = json.loads(r["data"]), r["kind"]
        if k == "chat":
            if QUIET.search(d.get("text") or "") or str(d.get("did") or "").startswith("journal_"): continue
            say = d.get("say") or ""; found.append(dict(id=key(r["id"]), at=r["made"], kind="talk", who=f"You to {WHO.get(d.get('agent'), 'JARVIS')}", say=d.get("text") or "", answer=say, long=f"> {d.get('text')}\n\n{say}" if len(say) > 600 else "", title=d.get("text") or ""))
        elif k == "mission":
            t = d.get("title", ""); found.append(dict(id=key(r["id"], "start"), at=r["made"], kind="missions", who=WHO.get(d.get("agent"), "JARVIS"), say=f"Mission started: {t}"))
            for s in d.get("steps") or []:
                if s.get("status") not in ("done", "failed", "skipped"): continue
                o = s.get("out") or {}; what = str(o.get("say") or "Done.").split("\n")[0] if s["status"] == "done" else f"{'Did not work' if s['status'] == 'failed' else 'Left out'}: {s.get('say') or s.get('tool')}. {s.get('why') or ''}"
                found.append(dict(id=key(r["id"], s.get("id"), s["status"], s.get("ended")), at=s.get("ended") or r["at"], kind="missions", who=WHO.get(s.get("by") or d.get("agent"), "JARVIS"), say=f"{what} ({t})"))
            if d.get("status") in ("done", "partly", "failed", "cancelled"): found.append(dict(id=key(r["id"], d["status"], d.get("ended")), at=d.get("ended") or r["at"], kind="missions", who=WHO.get(d.get("agent"), "JARVIS"), say=f"Mission {dict(done='finished', partly='finished with gaps', failed='failed', cancelled='cancelled')[d['status']]}: {t}"))
        else:
            V = [*({"at": h["at"], "by": h["by"], "d": json.loads(h["data"])} for h in H[r["id"]]), {"at": r["at"], "by": r["by"], "d": d}]
            for i, x in enumerate(V):
                if x["at"] <= cur - 5 or r["gone"] and i == len(V) - 1 and i: continue
                if k == "task" and x["d"].get("pid") and x["by"] == "owner": continue             # what he did in the Planner himself is written by that page (os/journal.js)
                if say := change(k, x["d"], V[i - 1]["d"] if i else None):
                    long = str(x["d"].get("text") or x["d"].get("body") or ""); found.append(dict(id=key(r["id"], x["at"]), at=x["at"], kind=GROUP[k], who=WHO.get(x["by"], str(x["by"]).capitalize() or "Olympus"), say=say, long=long if len(long) > 400 else "", title=title(x["d"]), of=(k, bool(i))))
            if r["gone"] and r["gone"] > cur - 5: found.append(dict(id=key(r["id"], "gone", r["gone"]), at=r["gone"], kind=GROUP[k], who="Olympus", say=f"Removed: {text.oneline(title(d), 160)}"))
    with table() as c:
        seen = {x["id"] for x in found if c.execute("SELECT 1 FROM journal WHERE id=?", (x["id"],)).fetchone()}; found = [x for x in found if x["id"] not in seen]; n = 0
        many, W = {}, {k for k in KINDS if on(k)}
        for x in found: many.setdefault((x["who"], x.get("of")), []).append(x)
        for (who, of), L in many.items():
            if of and len(L) > 6:                                        # a night of 40 leads is one line, not 40
                for x in L: c.execute("INSERT OR IGNORE INTO journal VALUES(?,?,?,?,'','','gone',NULL)", (x["id"], x["at"], x["kind"], who))
                L = [dict(id=key("many", *(x["id"] for x in L)), at=L[-1]["at"], kind=L[0]["kind"], who=who, say=f"{len(L)} times: {of[0]} {'changed' if of[1] else 'added'}", long="\n".join("- " + x["say"] for x in L), title=f"{len(L)} {of[0]} {'changes' if of[1] else 'added'}")]
            for x in L:
                x.pop("of", None)
                if x["kind"] in W or x["kind"] not in KINDS and on(x["kind"]): n += line(**x, wanted=W)
                else: c.execute("INSERT OR IGNORE INTO journal VALUES(?,?,?,?,'','','gone',NULL)", (x["id"], x["at"], x["kind"], who))       # switched off or paused: left out for good
        store.meta("journal.at", max(cur, now))
    return n


def forever(stop, every=10):
    import threading
    def run():
        while not stop.is_set():
            try: gather(); flush()
            except Exception as e: store.log("jarvis", f"The notes hit a fault: {type(e).__name__}: {e}", level="error"); stop.wait(120)
            stop.wait(every)
    t = threading.Thread(target=run, daemon=True); t.start(); return t
