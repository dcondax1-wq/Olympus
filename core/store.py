"""One private SQLite file for all three agents: records, links, missions, log. It lives in ~/.olympus (OLYMPUS_HOME), never in the repo.

A record is any thing with an id: task, lead, contact, draft, call, memory, incident, connection ... `kind` says which.
`key` is its natural name (an email address, an event uid): putting the same key twice updates the one record, it never makes a second.
A field the owner edited (by="owner") is kept when a later import (a put by key) brings its own value; a put by id is meant, and always counts."""
import contextlib, json, os, pathlib, re, secrets, sqlite3, threading, time

SCOPES = ("real", "sample", "test")
SCHEMA = ["""
CREATE TABLE records(id TEXT PRIMARY KEY, kind TEXT NOT NULL, key TEXT, scope TEXT NOT NULL, client TEXT NOT NULL, source TEXT NOT NULL,
  by TEXT NOT NULL, made REAL NOT NULL, at REAL NOT NULL, rev INTEGER NOT NULL, gone REAL, mine TEXT NOT NULL, data TEXT NOT NULL);
CREATE UNIQUE INDEX one_key ON records(kind, scope, client, key) WHERE key IS NOT NULL;
CREATE INDEX by_kind ON records(kind, scope, client, at);
CREATE TABLE revisions(id TEXT, rev INTEGER, by TEXT, at REAL, data TEXT, PRIMARY KEY(id, rev));
CREATE TABLE links(a TEXT, b TEXT, rel TEXT, at REAL, PRIMARY KEY(a, b, rel));
CREATE TABLE log(n INTEGER PRIMARY KEY AUTOINCREMENT, at REAL, agent TEXT, what TEXT, ref TEXT, level TEXT, data TEXT);
CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT);
CREATE VIRTUAL TABLE words USING fts5(id UNINDEXED, text, tokenize='porter unicode61');
""", "CREATE TABLE arrived(id TEXT PRIMARY KEY, at REAL, who TEXT, rev INTEGER);", "CREATE INDEX IF NOT EXISTS links_back ON links(b);"]                                                    # append only: entry n+1 upgrades a file made by entry n
SECRET = re.compile(r"(sk-[\w-]{12,}|gh[pousr]_\w{20,}|github_pat_\w{20,}|AIza[\w-]{30,}|AQ\.[\w-]{20,}|xox[abprs]-[\w-]{10,}|AKIA\w{16}|gsk_\w{20,}|[rs]k_(?:live|test)_\w{10,}|nfp_\w{20,}|GOCSPX-[\w-]{10,}|eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]+|"
                    r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)|(?i:(?:api[_-]?key|token|secret|password|authorization)[\"']?\s*[:=]\s*[\"']?(?:bearer\s+)?)[^\s\"',}]{8,})")
_local, hush = threading.local(), False                   # hush: a temporary conversation is on, so the log says that something happened, not what


def free(path):
    """a name nobody uses yet, taken at once: "packet.md", then "packet (2).md"; two exports in one second never write over each other"""
    for i in range(1, 1000):
        p = path if i == 1 else path.with_name(f"{path.stem} ({i}){path.suffix}")
        try: p.touch(exist_ok=False); return p
        except FileExistsError: continue
    raise OSError(f"{path.name} exists a thousand times")
def home():
    p = pathlib.Path(os.environ.get("OLYMPUS_HOME") or pathlib.Path.home() / ".olympus"); p.mkdir(parents=True, exist_ok=True, mode=0o700); return p


def nice(x, form):
    """a date in words with plain numbers ("Tue Dec 5, 9:30 AM"). %-d is not used anywhere: Windows does not know it"""
    return re.sub(r"(?<![\d:])0(?=\d)", "", x.strftime(form))


def part(p, most=80_000_000):
    """the beginning of a file, at most this much: a film or a log of 6 GB is never pulled into memory"""
    with open(p, "rb") as f: return f.read(most)
def words(p, most): return part(p, most * 4).decode("utf-8", "replace")[:most]
def clean(text):
    """the same text with every key, token and password blacked out: use it before anything is logged or leaves the machine"""
    return SECRET.sub("[hidden]", text) if isinstance(text, str) else json.loads(clean(json.dumps(text, default=str)))


COUNT = lambda c: {t: c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("records", "revisions", "links", "log", "meta")}
def _up(c, path):
    """an older file step by step to today's form. Before the first step a copy is put beside it (core.db.v1); each step is whole or not there at all, and not one row may be missing afterwards"""
    was = v = c.execute("PRAGMA user_version").fetchone()[0]
    if 0 < v < len(SCHEMA) and not pathlib.Path(f"{path}.v{v}").exists():
        half = f"{path}.v{v}.{secrets.token_hex(3)}"
        with contextlib.closing(sqlite3.connect(half)) as d: c.backup(d)                  # a finished copy only gets the real name
        with contextlib.suppress(OSError): os.chmod(half, 0o600)
        os.replace(half, f"{path}.v{v}")
    tries = 0
    while (v := c.execute("PRAGMA user_version").fetchone()[0]) < len(SCHEMA):
        try:
            c.execute("BEGIN IMMEDIATE")
            if c.execute("PRAGMA user_version").fetchone()[0] != v: c.execute("ROLLBACK"); continue          # another process made this step first
            n = COUNT(c) if v else {}
            for q in filter(str.strip, SCHEMA[v].split(";")): c.execute(q)
            if v and (lost := [t for t, k in COUNT(c).items() if k < n[t]]): raise sqlite3.DatabaseError(f"The step to version {v + 1} lost rows of {', '.join(lost)}. Nothing was changed.")
            c.execute(f"PRAGMA user_version={v + 1}"); c.execute("COMMIT")
        except sqlite3.OperationalError:                # busy, or cut off in the middle: this step never happened. Look again, but not forever
            if c.in_transaction: c.execute("ROLLBACK")
            if (tries := tries + 1) > 40: raise
            time.sleep(.05)
        except BaseException:
            if c.in_transaction: c.execute("ROLLBACK")
            raise
def go_back(path, version):
    """the file as it was before the upgrade is back in its place; what was there until now is kept as core.db.after. -> its rows, counted"""
    old = pathlib.Path(f"{path}.v{version}")
    if not old.is_file(): raise FileNotFoundError(f"There is no copy of version {version}.")
    if getattr(_local, "path", None) == str(path): _local.c.close(); _local.path = None
    with contextlib.closing(sqlite3.connect(old)) as a, contextlib.closing(sqlite3.connect(path)) as b, contextlib.closing(sqlite3.connect(f"{path}.after")) as c: b.backup(c); a.backup(b); return COUNT(b)


def _open(path):
    c = sqlite3.connect(path, timeout=20, isolation_level=None, check_same_thread=False); c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL"); c.execute("PRAGMA synchronous=NORMAL")
    try: _up(c, path)
    except BaseException: c.close(); raise
    with contextlib.suppress(OSError): os.chmod(path, 0o600)
    return c


@contextlib.contextmanager
def db():
    """a transaction; calls inside calls join the outer one"""
    e = os.environ; of = (e.get("OLYMPUS_HOME"), e.get("HOME"), e.get("USERPROFILE"))                       # asked thousands of times for one answer: the folder is only looked at when it could be another one
    if getattr(_local, "of", None) != of or not _local.path:
        path = str(home() / "core.db")
        if getattr(_local, "path", None) != path: _local.c, _local.path, _local.deep = _open(path), path, 0
        _local.of = of
    c = _local.c
    if not _local.deep: c.execute("BEGIN IMMEDIATE")
    _local.deep += 1
    try: yield c
    except BaseException:
        _local.deep -= 1
        if not _local.deep and c.in_transaction: c.execute("ROLLBACK")          # a full disk has already undone it by itself
        raise
    _local.deep -= 1
    if _local.deep: return
    try: c.execute("COMMIT")
    except sqlite3.DatabaseError as e:                  # a full disk or a damaged index shows itself only here: nothing of this was saved, and the next one starts clean
        if c.in_transaction: c.execute("ROLLBACK")
        if not HURT.search(str(e)): raise
        index_make(); raise sqlite3.DatabaseError("The search index was damaged. It is repaired now; please say it again.") from None


def new_id(kind): return f"{kind}_{int(time.time() * 1000):x}{secrets.token_hex(3)}"
def _row(r): return None if r is None else {**json.loads(r["data"]), **{k: r[k] for k in ("id", "kind", "key", "scope", "client", "source", "by", "made", "at", "rev", "gone")}}
def _words(d): return " ".join(str(v) for v in (d.values() if isinstance(d, dict) else d) if not isinstance(v, (dict, list))) + "".join(" " + _words(v) for v in (d.values() if isinstance(d, dict) else d) if isinstance(v, (dict, list)))


@contextlib.contextmanager
def touching():
    """the records changed inside: [[id, version before (0 = new, -1 = it was put away), version after]]: what "undo that" needs. One inside another tells the outer one too"""
    outer, L = getattr(_local, "touched", None), []; _local.touched = L
    try: yield L
    finally:
        _local.touched = outer
        if outer is not None: outer += L
def _touch(kind, *t):
    if getattr(_local, "touched", None) is not None and kind not in ("mission", "approval", "chat", "talk"): _local.touched.append(list(t))


# ------------------------------------------------------------------ the search index: made from the records, so it can always be made again
HURT = re.compile(r"malformed|corrupt|constraint failed|no such table: (?:main\.)?words|vtable", re.I)
def _list(c, id, kind, data, new=False):
    try: new or c.execute("DELETE FROM words WHERE id=?", (id,)); c.execute("INSERT INTO words VALUES(?,?)", (id, f"{kind} {_words(data)}"))
    except sqlite3.DatabaseError as e:
        if not HURT.search(str(e)): raise
        index_make()
def unlist(id):
    """no search finds this record any more; the record itself stays. It is found again after its next change"""
    with db() as c: r = c.execute("SELECT rev FROM records WHERE id=?", (id,)).fetchone(); c.execute("DELETE FROM words WHERE id=?", (id,)); r and meta("unlisted", {**(meta("unlisted") or {}), id: r[0]})
def index_ok():
    """does the index still say what the records say?"""
    try:
        with db() as c:
            c.execute("INSERT INTO words(words) VALUES('integrity-check')"); off = meta("unlisted") or {}; have = {r[0] for r in c.execute("SELECT id FROM words")}
            return have == {r["id"] for r in c.execute("SELECT id, rev FROM records") if off.get(r["id"]) != r["rev"]}
    except sqlite3.DatabaseError as e:
        if not HURT.search(str(e)): raise
        return False
def index_make():
    """the whole index again, in one piece: cut off in the middle, the old one is still there and no record was touched"""
    with db() as c:
        off, n = meta("unlisted") or {}, 0; c.execute("DROP TABLE IF EXISTS words"); c.execute(SCHEMA[0][SCHEMA[0].index("CREATE VIRTUAL TABLE words"):].split(";")[0])
        for r in c.execute("SELECT id, kind, rev, data FROM records").fetchall():
            if off.get(r["id"]) != r["rev"]: c.execute("INSERT INTO words VALUES(?,?)", (r["id"], f"{r['kind']} {_words(json.loads(r['data']))}")); n += 1
        log("jarvis", f"The search index was damaged, so I made it again from {n} records.", level="warn"); return n


def put(kind, data, id=None, key=None, scope="real", client="", source="", by="jarvis", keep=True):
    """add or update; returns the record. Only the given fields change. `by="owner"` marks those fields as his: imports (by key) never overwrite them. keep=False: no old version is kept (progress ticks)."""
    if scope not in SCOPES: raise ValueError(f"scope is one of {SCOPES}")
    data = {k: v for k, v in data.items() if k not in ("id", "kind", "key", "scope", "client", "source", "by", "made", "at", "rev", "gone")}; now = time.time()
    with db() as c:
        old = c.execute("SELECT * FROM records WHERE id=?", (id,)).fetchone() if id else c.execute("SELECT * FROM records WHERE kind=? AND scope=? AND client=? AND key=?", (kind, scope, client, key)).fetchone() if key is not None else None
        if old:
            was, mine = json.loads(old["data"]), set(json.loads(old["mine"])); fresh = {k: v for k, v in data.items() if was.get(k) != v and (id or by == "owner" or k not in mine)}
            if by == "owner": mine |= set(data)
            if not fresh and not old["gone"]:
                if by == "owner": c.execute("UPDATE records SET mine=? WHERE id=?", (json.dumps(sorted(mine)), old["id"]))
                return _row(old)
            if keep: c.execute("INSERT INTO revisions VALUES(?,?,?,?,?)", (old["id"], old["rev"], old["by"], old["at"], old["data"]))
            now_data = {**was, **fresh}
            c.execute("UPDATE records SET data=?, mine=?, rev=rev+1, at=?, by=?, gone=NULL WHERE id=?", (json.dumps(now_data), json.dumps(sorted(mine)), now, by, old["id"])); id = old["id"]
            if keep: _touch(kind, id, old["rev"], old["rev"] + 1)
        else:
            id, now_data = id or new_id(kind), data
            c.execute("INSERT INTO records VALUES(?,?,?,?,?,?,?,?,?,1,NULL,?,?)", (id, kind, key, scope, client, source, by, now, now, json.dumps(sorted(data) if by == "owner" else []), json.dumps(data))); _touch(kind, id, 0, 1)
        _list(c, id, kind, now_data, not old)                                                     # a new record has no words to take out first: looking for them reads the whole index
        return get(id)


def rekey(id, key, source=None):
    """the thing itself moved (a file has a new path): the same record answers to the new name, and a dead one that held it lets go"""
    with db() as c: r = c.execute("SELECT kind, scope, client FROM records WHERE id=?", (id,)).fetchone(); c.execute("UPDATE records SET key=NULL WHERE kind=? AND scope=? AND client=? AND key=? AND id<>?", (*r, key, id)); c.execute("UPDATE records SET key=?, source=COALESCE(?, source) WHERE id=?", (key, source, id))


def get(id):
    with db() as c: return _row(c.execute("SELECT * FROM records WHERE id=?", (id,)).fetchone())


def find(kind=None, text=None, scope=None, client=None, limit=100, gone=False, but=(), **where):
    """newest first; `text` = words to search; `but` = kinds left out; `where` = exact fields, e.g. find("task", status="open")"""
    q, a = ["1=1"], []
    for col, v in (("r.kind", kind), ("r.scope", scope), ("r.client", client)):
        if v is not None: q.append(f"{col}=?"); a.append(v)
    if not gone: q.append("r.gone IS NULL")
    if but: q.append(f"r.kind NOT IN ({','.join('?' * len(but))})"); a += list(but)
    for k, v in where.items(): q.append("json_extract(r.data, ?) IS ?"); a += [f'$."{k}"', v]
    if text is not None:
        w = re.findall(r"\w+", text)
        if not w: return []
        q.append("r.id IN (SELECT id FROM words WHERE words MATCH ?)"); a.append(" ".join(f'"{x}"*' for x in w))
        try:
            with db() as c: c.execute("SELECT id FROM words WHERE words MATCH ? LIMIT 1", (a[-1],)).fetchall()
        except sqlite3.DatabaseError as e:
            if not HURT.search(str(e)): raise
            index_make()
    with db() as c: return [_row(r) for r in c.execute(f"SELECT r.* FROM records r WHERE {' AND '.join(q)} ORDER BY r.at DESC, r.rowid DESC LIMIT ?", (*a, limit))]


def ids(groups, scope=None, but=(), limit=1500, kinds=None, client=None, best=0):
    """the ids of the newest records that hold one word of every group, without reading the records: finding is fast, reading thousands of them is not (core/search.py). best: when there are more than `limit`, also the so many that fit best, however old"""
    m = " AND ".join("(" + " OR ".join(L) + ")" for g in groups if (L := ["(" + " AND ".join(f'"{x}"*' for x in w) + ")" for t in g if (w := re.findall(r"\w+", t))]))
    if not m: return []
    w = f"r.gone IS NULL{' AND r.scope=?' if scope else ''}{' AND r.client=?' if client is not None else ''}{' AND r.kind NOT IN (' + ','.join('?' * len(but)) + ')' if but else ''}{' AND r.kind IN (' + ','.join('?' * len(kinds)) + ')' if kinds else ''}"; a = (*([scope] if scope else []), *([client] if client is not None else []), *but, *(kinds or ()))
    def ask():
        with db() as c:
            L = [r[0] for r in c.execute(f"SELECT r.id FROM records r WHERE {w} AND r.id IN (SELECT id FROM words WHERE words MATCH ?) ORDER BY r.at DESC, r.rowid DESC LIMIT ?", (*a, m, limit))]
            return L if len(L) < limit or not best else list(dict.fromkeys([*L, *(r[0] for r in c.execute(f"SELECT r.id FROM (SELECT id FROM words WHERE words MATCH ? ORDER BY rank LIMIT ?) x JOIN records r ON r.id=x.id WHERE {w}", (m, best * 3, *a)).fetchmany(best))]))
    try: return ask()
    except sqlite3.DatabaseError as e:
        if not HURT.search(str(e)): raise
        index_make()
    return ask()
def some(ids):
    """these records, in one read"""
    L = list(ids)
    with db() as c: return [_row(r) for i in range(0, len(L), 500) for r in c.execute(f"SELECT * FROM records WHERE id IN ({','.join('?' * len(L[i:i + 500]))})", L[i:i + 500])]


def history(id):
    with db() as c: return [{"rev": r["rev"], "by": r["by"], "at": r["at"], "data": json.loads(r["data"])} for r in c.execute("SELECT * FROM revisions WHERE id=? ORDER BY rev", (id,))]


def touched(r, rev):
    """was this record changed after version `rev`? A task that only met the Planner's list, or rang, was not: those writes keep no version (keep=False)"""
    if r["rev"] == rev or r["kind"] != "task": return r["rev"] != rev
    with db() as c: return bool(c.execute("SELECT 1 FROM revisions WHERE id=? AND rev>=?", (r["id"], rev)).fetchone())


def undo(id, rev=None, by="owner"):
    """back to the version before (or to `rev`); the undo is itself a new version"""
    h = history(id); old = next((x for x in h if x["rev"] == rev), None) if rev else h[-1] if h else None
    if not old: return None
    with db() as c:
        r = c.execute("SELECT * FROM records WHERE id=?", (id,)).fetchone(); c.execute("INSERT INTO revisions VALUES(?,?,?,?,?)", (id, r["rev"], r["by"], r["at"], r["data"]))
        c.execute("UPDATE records SET data=?, rev=rev+1, at=?, by=?, gone=NULL WHERE id=?", (json.dumps(old["data"]), time.time(), by, id))
        _list(c, id, r["kind"], old["data"]); return get(id)


def drop(id):
    """out of sight, can come back (put or undo)"""
    with db() as c:
        r = c.execute("SELECT kind, rev FROM records WHERE id=? AND gone IS NULL", (id,)).fetchone(); c.execute("UPDATE records SET gone=? WHERE id=?", (time.time(), id))
        if r: _touch(r["kind"], id, -1, r["rev"])


def merge(x, who="", base=0):
    """a record from his other device (core/sync.py) -> (its id here, "new" | "changed" | "same" | "away", the fields he wrote himself on both sides). The newest edit wins; what he
    wrote himself wins over what a program wrote; nothing is deleted, and the version that loses stays in the history. Both sides come to the same record, whoever goes first"""
    J = lambda v: json.dumps(v, sort_keys=True); data, theirs = x["data"], set(x["mine"])
    with db() as c:
        old = c.execute("SELECT * FROM records WHERE id=?", (x["id"],)).fetchone() or (c.execute("SELECT * FROM records WHERE kind=? AND scope='real' AND client=? AND key=?", (x["kind"], x["client"], x["key"])).fetchone() if x["key"] is not None else None)
        if not old:
            c.execute("INSERT INTO records VALUES(?,?,?,'real',?,?,?,?,?,1,NULL,?,?)", (x["id"], x["kind"], x["key"], x["client"], x["source"], x["by"], x["made"], x["at"], J(sorted(theirs)), json.dumps(data))); id, new, rev, state, clash = x["id"], data, 1, "new", []
        else:
            id, was, mine = old["id"], json.loads(old["data"]), set(json.loads(old["mine"])); clash = []
            if old["gone"]: return id, "away", []
            ours = (old["at"], J(was)) >= (x["at"], J(data)); win, lose, wm, lm = (was, data, mine, theirs) if ours else (data, was, theirs, mine); new = {**lose, **win, **{k: lose[k] for k in lm - wm if k in lose}}
            if min(old["at"], x["at"]) > base: clash = [(k, was[k], data[k]) for k in sorted(mine & theirs) if k in was and k in data and was[k] != data[k]]
            if J(new) == J(was): c.execute("UPDATE records SET mine=? WHERE id=?", (J(sorted(mine | theirs)), id)); return id, "same", clash
            c.execute("INSERT INTO revisions VALUES(?,?,?,?,?)", (id, old["rev"], old["by"], old["at"], old["data"])); rev, state = old["rev"] + 1, "changed"
            c.execute("UPDATE records SET data=?, mine=?, rev=?, at=?, by=? WHERE id=?", (json.dumps(new), J(sorted(mine | theirs)), rev, max(old["at"], x["at"]), old["by"] if ours else x["by"], id))
        c.execute("INSERT OR REPLACE INTO arrived VALUES(?,?,?,?)", (id, time.time(), who if J(new) == J(data) else "", rev)); _list(c, id, x["kind"], new); return id, state, clash


def purge(id):
    """really gone, with its history, links and log lines"""
    with db() as c:
        for t, w in (("records", "id=?"), ("revisions", "id=?"), ("words", "id=?"), ("log", "ref=?")): c.execute(f"DELETE FROM {t} WHERE {w}", (id,))
        c.execute("DELETE FROM links WHERE a=? OR b=?", (id, id))


def link(a, b, rel="about"):
    with db() as c: c.execute("INSERT OR IGNORE INTO links VALUES(?,?,?,?)", (a, b, rel, time.time()))


def linked(id, rel=None, kind=None):
    """records tied to this one, either way round"""
    with db() as c: ids = [r[0] for r in c.execute("SELECT CASE WHEN a=? THEN b ELSE a END FROM links WHERE (a=? OR b=?) AND (? IS NULL OR rel=?) ORDER BY at", (id, id, id, rel, rel))]
    return [r for r in map(get, dict.fromkeys(ids)) if r and not r["gone"] and (kind is None or r["kind"] == kind)]


def ties(ids):
    """{id: the ids tied to it}, for many records in one question"""
    L, out = list(ids), {}
    with db() as c:
        for i in range(0, len(L), 400):
            q = L[i:i + 400]; m = ",".join("?" * len(q))
            for a, b in c.execute(f"SELECT a, b FROM links WHERE a IN ({m}) UNION SELECT b, a FROM links WHERE b IN ({m})", (*q, *q)): out.setdefault(a, set()).add(b)
    return out


def log(agent, what, ref=None, level="info", **data):
    if hush: what, data = "Something in a temporary conversation.", {k: v for k, v in data.items() if k in ("tool", "ms", "kind")}
    with db() as c: return c.execute("INSERT INTO log(at,agent,what,ref,level,data) VALUES(?,?,?,?,?,?)", (time.time(), agent, clean(what)[:500], ref, level, json.dumps(clean(data)))).lastrowid


def logs(after=0, ref=None, limit=200):
    with db() as c: return [{**dict(r), "data": json.loads(r["data"])} for r in c.execute("SELECT * FROM (SELECT * FROM log WHERE n>? AND (? IS NULL OR ref=?) ORDER BY n DESC LIMIT ?) ORDER BY n", (after, ref, ref, limit))]


def meta(k, v=...):
    """a small setting: meta("stop") reads, meta("stop", True) writes, meta("stop", None) removes"""
    with db() as c:
        if v is ...: r = c.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone(); return json.loads(r[0]) if r else None
        c.execute("DELETE FROM meta WHERE k=?", (k,)) if v is None else c.execute("INSERT INTO meta VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, json.dumps(v)))
