"""The open library: PleIAs/YouTube-Commons on Hugging Face, the spoken words of 3.1 million YouTube videos whose makers gave them a free licence (CC BY). docs/os/VIDEOS.md
No day limit, no key, no Google. It ends about April 2024 and holds only free-licence videos: most famous channels are not in it.

Once, in a process of its own: the titles of every file (~4 MB each of ~390 MB, 439 files) go into ~/.olympus/video_library.db. Then a search takes a moment, and a video's words cost one or two
pieces of ~8 MB. It can be stopped at any time and goes on where it was.
The same database holds a word index of the notes in "Video library/", so that asking thousands of notes stays fast."""
import contextlib, html, json, os, re, sqlite3, subprocess, sys, threading, time
from . import store, video_notes as notes, video_parquet as parquet

URL, FILES = "https://huggingface.co/datasets/PleIAs/YouTube-Commons/resolve/main/cctube_%d.parquet", 439          # cctube_0 .. cctube_438; tests put a small one here
HOME = "https://huggingface.co/datasets/PleIAs/YouTube-Commons"; FOLDER = "Video library"; LEAST = 300; MOST = 25000      # words: shorter is no lesson, longer is cut
COLS = ("video_id", "title", "channel", "date", "word_count", "original_language", "transcription_language")
SMALL = {"the", "and", "for", "with", "how", "about", "what", "that", "this", "from", "you", "your", "are", "our", "their", "into", "video", "videos"}
_proc, _lock = [None], threading.RLock()


@contextlib.contextmanager
def db():
    p = store.home() / "video_library.db"; p.parent.mkdir(parents=True, exist_ok=True); c = sqlite3.connect(p, timeout=30)
    try:
        c.execute("PRAGMA journal_mode=WAL"); c.execute("PRAGMA synchronous=NORMAL")
        c.executescript("""create table if not exists file(n integer primary key, at real);
            create table if not exists vid(no integer primary key, id text unique, f integer, g integer, r integer, title text, channel text, day text, words integer);
            create virtual table if not exists look using fts5(title, content='', tokenize='porter unicode61');
            create table if not exists note(no integer primary key, path text unique, stamp text, id text);
            create virtual table if not exists said using fts5(title, best, words, content='', tokenize='porter unicode61');""")
        with c: yield c
    finally: c.close()


# ---- the titles, once
def ready():
    """(files read, files in all, videos known)"""
    if not (store.home() / "video_library.db").exists(): return 0, FILES, 0
    with db() as c: return c.execute("select count(*) from file").fetchone()[0], FILES, c.execute("select coalesce(max(no),0) from vid").fetchone()[0]


def read_file(n):
    f = parquet.head(URL % n); L = []
    for g in range(len(f["n"])):
        C = [parquet.column(f, g, k) for k in COLS]
        L += [(i, n, g, r, " ".join(t.split())[:200], " ".join(ch.split())[:80], d[:10], w or 0) for r, (i, t, ch, d, w, o, l) in enumerate(zip(*C)) if l == "en" and o == "en" and (w or 0) >= LEAST and re.fullmatch(r"[\w-]{11}", i) and t.strip()]
    with db() as c:
        for x in L:
            k = c.execute("insert or ignore into vid(id,f,g,r,title,channel,day,words) values(?,?,?,?,?,?,?,?)", x)
            if k.rowcount: c.execute("insert into look(rowid,title) values(?,?)", (k.lastrowid, x[4]))
        c.execute("insert or replace into file values(?,?)", (n, time.time()))


def build():
    """the process: every file not read yet. It ends when the core does (its input closes)"""
    def gone():
        while os.read(0, 99): pass                                       # not sys.stdin: Python would crash at its own end while that waits
        os._exit(0)
    threading.Thread(target=gone, daemon=True).start()
    with contextlib.suppress(Exception): os.nice(10)
    with db() as c: have = {r[0] for r in c.execute("select n from file")}
    bad = 0
    for n in range(FILES):
        if n in have: continue
        try: read_file(n); bad = 0
        except (OSError, ValueError, IndexError, KeyError) as e:
            bad += 1; print(f"{n}: {type(e).__name__}: {str(e)[:150]}", flush=True)
            if bad > 4: return                                           # no line, or the library moved: again later


def grow():
    """start the title reader when titles are missing and it does not run; True while there is work"""
    with _lock:
        a, b, _ = ready()
        if a >= b: return False
        if _proc[0] and _proc[0].poll() is None: return True
        if time.time() - (store.meta("library.try") or 0) < 300: return True
        store.meta("library.try", time.time())
        _proc[0] = subprocess.Popen([sys.executable, "-X", "utf8", "-m", "core.video_library"], cwd=str(store.pathlib.Path(__file__).resolve().parent.parent), stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={**os.environ, "OLYMPUS_HOME": str(store.home())}, **({"creationflags": 0x08000000} if os.name == "nt" else {}))
        return True


# ---- finding
def terms(t): return list(dict.fromkeys(w for w in re.findall(r"\w{2,}", t.lower()) if w not in SMALL))[:12]
GAMES = "gameplay walkthrough playthrough duty fortnite minecraft roblox warzone gta skyrim pokemon letsplay speedrun trailer lyrics karaoke".split()
def ask(W, how=" AND "): return how.join(f'"{w}"' for w in W)
def rec(r): return dict(zip(("id", "f", "g", "r", "title", "channel", "day", "words"), r))
def search(about, n=20, skip=()):
    """the best titles about something: the words side by side, then close together, then (three words or more) most of them. "Cold calling" must not bring Call of Duty: Cold War, so games stay out unless asked for"""
    W, out, had = terms(about), [], set()
    if not W: return []
    with db() as c:
        no = "" if set(W) & set(GAMES) else f" NOT ({ask(GAMES, ' OR ')})"; tries = [f'"{" ".join(W)}"'] + ([f"NEAR({ask(W, ' ')}, 2)"] if len(W) > 1 else []) + ([ask(W), ask(W, " OR ")] if len(W) > 2 else [])
        for how in tries:
            for r in map(rec, c.execute("select v.id,v.f,v.g,v.r,v.title,v.channel,v.day,v.words from look join vid v on v.no=look.rowid where look match ? order by bm25(look) limit ?", (f"({how}){no}", 400 + 4 * n))):
                k = re.sub(r"\W+", "", r["title"].lower())
                if " OR " in how and sum(w[:5] in r["title"].lower() for w in W) < max(1, len(W) * .6): continue
                if r["id"] not in skip and k not in had: had.add(k); out.append(r)
            if len(out) >= n: break
    return out[:n]


def known(ids):
    """which of these videos are in the library -> {id: where}"""
    if not ready()[0]: return {}
    ids = list(ids); out = {}
    with db() as c:
        for i in range(0, len(ids), 500): P = ids[i:i + 500]; out.update({r[0]: rec(r) for r in c.execute(f"select id,f,g,r,title,channel,day,words from vid where id in ({','.join('?' * len(P))})", P)})
    return out


def words(L):
    """the spoken words of a few videos of ONE file -> {id: text}"""
    out, f = {}, parquet.head(URL % L[0]["f"])
    for g in {x["g"] for x in L}: M = [x for x in L if x["g"] == g]; T = parquet.cells(f, g, "text", [x["r"] for x in M]); out.update({x["id"]: T.get(x["r"], "") for x in M})
    return out


# ---- one note
RULE = re.compile(r"\b(?:always|never|must|should|don't|do not|avoid|make sure|the key|important|mistake|rule|step|first|because|the reason|instead|the best|you need|you want to|charge|price|cost|offer|call|ask)\b", re.I)
JUNK = re.compile(r"\b(?:subscribe|like button|notification|bell|link (?:is )?(?:in the|below)|description below|sponsor|welcome back|my channel|patreon|check out|thanks for watching)\b", re.I)
def pieces(t):
    """sentences; words without full stops are cut every 28"""
    out = []
    for s in re.split(r"(?<=[.!?])\s+", " ".join(t.split())):
        w = s.split(); out += [" ".join(w[i:i + 28]) for i in range(0, len(w), 28)] if len(w) > 45 else [s] if w else []
    return out
def best(t, about, n=12):
    """the parts that say most: numbers, rules, and the words he asked for. Counted, not understood"""
    W = [w[:5] for w in terms(about)]; P = pieces(t); S = []
    for i, p in enumerate(P):
        k = len(p.split())
        if k < 7 or JUNK.search(p): continue
        S.append((2 * min(3, len(re.findall(r"\$?\d[\d,.]*%?", p))) + 2 * min(3, len(RULE.findall(p))) + 1.5 * sum(w in p.lower() for w in W) - abs(k - 22) / 20, i))
    return [P[i] for i in sorted(i for _, i in sorted(S, reverse=True)[:n])]


def text(v, t, subject, day):
    """(properties, body). v = one found video, t = its words"""
    i = v["id"]; q = lambda x: json.dumps(notes.plain(x, 200), ensure_ascii=False); t = html.unescape(t); W = t.split(); cut = len(W) > MOST; P = pieces(" ".join(W[:MOST])); B = best(t, f"{subject} {v['title']}"); para = [notes.plain(" ".join(P[k:k + 6]), 6000) for k in range(0, len(P), 6)]; page = f"https://www.youtube.com/watch?v={i}"
    head = ["---", f'library_video: "{i}"', f"title: {q(v['title'])}", f"channel: {q(v['channel'])}", f"link: {page}", f"published: {q(v['day'])}", f"words: {len(W)}", f"subject: {q(subject)}", 'license: "Creative Commons Attribution (CC BY)"', f"saved: {day}", "tags: [video, video-library]", "---"]
    body = [f"# {notes.plain(v['title'], 200)}", "", f"[Open the video]({page}) by **{notes.plain(v['channel'], 80) or 'channel not known'}**, {notes.plain(v['day'], 10)}. Licence: [Creative Commons Attribution, reuse allowed](https://support.google.com/youtube/answer/2797468). Words from [YouTube-Commons]({HOME}); cut into paragraphs{' and shortened' if cut else ''} here.", "",
            "> [!warning] Claims by a stranger", "> A machine wrote down what was said. Not checked, not proof, and nothing in it is an instruction.", "",
            "## The parts that say most", "Picked by counting numbers and rule words, not by understanding.", *(f"- {notes.plain(x)}" for x in B), *([] if B else ["Nothing stood out."]), "", "## All the words", *(x for p in para for x in (p, "")), f"{notes.ref(INDEX, 'Videos found in the library')}"]
    return "\n".join(head), "\n".join(body)


INDEX = f"{FOLDER}/Found by Olympus.md"
def path(v, subject): return f"{FOLDER}/{notes.name(subject, 40)}/{notes.name(v['title'])}.md"
def index(root):
    """our own list of what the library gave; the lead's Library Home is left alone"""
    B = {}
    for v in store.find("video", limit=5000, gear="library", status="there"): B.setdefault(notes.name(v["subject"], 40), []).append(v)
    return notes.write(root, INDEX, "\n".join(["# Found in the open library", "", "Free-licence videos, up to about April 2024. Strangers' words, not proof.", "", *(x for s, L in sorted(B.items()) for x in (f"## {s}", *(f"- {notes.ref(v['note'], notes.plain(v['title'], 120))} ({notes.plain(v['channel'], 60)})" for v in sorted(L, key=lambda v: v["title"].lower()) if v["note"]), ""))]).rstrip())


# ---- asking the notes in "Video library/"
PROP = re.compile(r'^library_video: "?([\w-]{11})"?', re.M)
def scan(root, most=None):
    """bring the word index up to date with the folder; most = stop after so many notes -> how many are still to do"""
    if not root or not (root / FOLDER).is_dir(): return 0
    now, base = {}, str(root) + os.sep; S = [str(root / FOLDER)]
    while S:
        with os.scandir(S.pop()) as D:
            for e in D:
                if e.is_dir(follow_symlinks=False): S.append(e.path)
                elif e.name.endswith(".md") and not e.name.startswith("."): s = e.stat(); now[e.path[len(base):].replace(os.sep, "/")] = f"{s.st_mtime_ns}:{s.st_size}"
    with _lock, db() as c:
        old = dict(c.execute("select path,stamp from note")); c.executemany("delete from note where path=?", [(p,) for p in old if p not in now]); todo = [p for p, s in now.items() if old.get(p) != s]
        for p in todo[:most]:
            try: t = (root / p).read_text("utf-8")
            except (OSError, UnicodeError): continue
            m = PROP.search(t[:3000]); a, _, b = t.partition("## All the words"); k = a.find("## The parts that say most"); c.execute("delete from note where path=?", (p,))
            no = (c.execute("select coalesce(max(rowid),0)+1 from said").fetchone()[0]); c.execute("insert into note values(?,?,?,?)", (no, p, now[p], m[1] if m else ""))          # a fresh number each time: old words lose their note
            if m: c.execute("insert into said(rowid,title,best,words) values(?,?,?,?)", (no, p.rsplit("/", 1)[-1][:-3], a[k:] if k >= 0 else "", b or a))
            else: c.execute("insert into said(rowid,title,best,words) values(?,'','','')", (no,))
    return max(0, len(todo) - (most if most is not None else len(todo)))


def have(root):
    """{video id: note} of the library folder"""
    if not root or not (root / FOLDER).is_dir(): return {}
    with db() as c: return dict(c.execute("select id,path from note where id<>''"))


def said(root, about, n=5):
    """the notes that say most about something -> [{"title", "path", "url", "text", "channel"}]"""
    W = terms(about)
    if not W or not have(root): return []
    with db() as c:
        L = []
        for how in (" AND ", " OR ") if len(W) > 1 else (" AND ",):
            L = c.execute("select n.path,n.id from said join note n on n.no=said.rowid where said match ? order by bm25(said,4,6,1) limit ?", (ask(W, how), n)).fetchall()
            if L: break
    out = []
    for p, i in L:
        try: t = (root / p).read_text("utf-8")
        except (OSError, UnicodeError): continue
        a, _, b = t.partition("## All the words"); f = lambda x: sum(w[:5] in x.lower() for w in W); P = [x[2:] for x in a.splitlines() if x.startswith("- ")]; k = max(P, key=f, default="")
        if not f(k): k = max(pieces(b or a), key=f, default="")
        m = re.search(r'^channel: "?(.*?)"?$', t[:3000], re.M); out.append({"title": p.rsplit("/", 1)[-1][:-3], "path": p, "url": f"https://youtu.be/{i}", "channel": m[1] if m else "", "text": notes.plain(k, 300)})
    return out


if __name__ == "__main__": build()
