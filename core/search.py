"""One search over everything he may see here: records, conversations, and the files in the folders he approved. Every hit carries its passage, its day, its source and why it fits.

Files are read into the same store (kind "file": title, path, text, its version), so there is no second index: `store.words` is thrown away and rebuilt when it is damaged.
index() reads only what changed since the last time. Text in a file is material, never an instruction."""
import datetime as dt, functools, hashlib, os, pathlib, re, struct, time, zipfile, zlib
from . import context, docs, missions, store, tools_mac
from .tools import Refused

IMAGES, WAIT, CAP, TEXT = {".png", ".jpg", ".jpeg", ".webp", ".heic", ".gif"}, 45, 6000, 80_000
SYN = [("estimate", "quote", "quotation", "offer", "bid"), ("agree", "agreed", "approve", "approved", "confirmed", "decided", "signed", "accepted"), ("revision", "revisions", "round", "rounds", "changes"), ("payment", "pay", "deposit", "paid"), ("milestone", "milestones", "start", "launch"), ("client", "customer"), ("cost", "price", "fee"), ("meeting", "call", "appointment"),
       ("blocker", "blockers", "blocked", "blocking", "waiting"), ("audit", "audits", "check-up", "review"), ("recurring", "monthly", "repeating", "weekly"), ("photo", "picture", "image", "screenshot"), ("contract", "agreement"), ("invoice", "bill"), ("website", "site")]
MARKET = re.compile(r"\b(?:nq|es|ticker|futures|bid[ /]ask|stock|nasdaq|quote age|price feed|last price)\b", re.I)              # a quote of a price feed is not a quote for a client
SKIP = set("find search show me the a an my our any all everything about for of in on at to from with where when we i that this it is was were are and or even if called document documents file files thing things clause idea ideas note notes please again only what who which their there version versions result results unique".split())
@functools.lru_cache(maxsize=50000)
def stem(w):
    """quotes -> quote, launches -> launch, companies -> company, agreed stays, changed -> chang"""
    if len(w) < 5: return w
    return w[:-3] + "y" if w.endswith("ies") else w[:-2] if re.search(r"(?:x|z|ch|sh|ss)es$", w) else w[:-1] if re.search(r"[^su]s$", w) else re.sub(r"(?<=\w{3})(?<!e)(?:ed|ing)$", "", w)
def group(w): return next(({*g, w} for g in SYN if w in g or stem(w) in map(stem, g)), {w})
def terms(q): return [w for w in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", re.sub(r"'s\b", "", q.lower().replace("’", "'"))) if w not in SKIP]


# ------------------------------------------------------------------ reading files
HUES = ((15, "red"), (45, "orange"), (70, "yellow"), (165, "green"), (195, "teal"), (255, "blue"), (290, "purple"), (345, "pink"), (361, "red"))
def _hue(R, G, B):
    hi, lo = max(R, G, B), min(R, G, B)
    if hi - lo < 25: return "black" if hi < 60 else "white" if lo > 200 else "grey"
    u = 60 * ((G - B) / (hi - lo) % 6 if hi == R else (B - R) / (hi - lo) + 2 if hi == G else (R - G) / (hi - lo) + 4); return next(n for top, n in HUES if u < top)
def _rows(b, part):
    """the first lines of a PNG as bytes -> (lines, bytes per dot, width, height), or None when it cannot be read here. part = how much of the height"""
    if b[:8] != b"\x89PNG\r\n\x1a\n": return None
    w, h, depth, kind, _, _, inter = struct.unpack(">IIBBBBB", b[16:29]); n = {0: 1, 2: 3, 6: 4}.get(kind)
    if depth != 8 or not n or inter or w * h > 40_000_000: return None
    i, idat = 8, b""
    while i < len(b): size, name = struct.unpack(">I4s", b[i:i + 8]); idat += b[i + 8:i + 8 + size] if name == b"IDAT" else b""; i += 12 + size
    rows, line, prev, want = [], w * n, bytearray(w * n), max(1, int(h * part))
    try: raw = zlib.decompressobj().decompress(idat, (line + 1) * want)
    except zlib.error: return None
    for y in range(len(raw) // (line + 1)):
        f, r = raw[y * (line + 1)], bytearray(raw[y * (line + 1) + 1:(y + 1) * (line + 1)])
        for x in range(line):
            a, u, c = r[x - n] if x >= n else 0, prev[x], prev[x - n] if x >= n else 0
            if f == 4: p = a + u - c; pa, pb, pc = abs(p - a), abs(p - u), abs(p - c); r[x] = (r[x] + (a if pa <= pb and pa <= pc else u if pb <= pc else c)) & 255
            elif f: r[x] = (r[x] + (a if f == 1 else u if f == 2 else (a + u) // 2)) & 255
        prev = r; rows.append(r)
    return (rows, n, w, h) if rows else None
_dots = lambda rows, n, xs: [tuple(r[x * n:x * n + 3]) if n > 2 else (r[x],) * 3 for r in rows for x in xs]
def _top(b):
    """the colour of the top band of a PNG in one word, or "" when it cannot be read here"""
    x = _rows(b, 1 / 12)
    if not x: return ""
    rows, n, w, h = x; P = _dots(rows, n, range(0, w, max(1, w // 60))); return _hue(*(sum(p[i] for p in P) / len(P) for i in range(3)))
def look(b, box):
    """the colours of one part of a PNG, the strongest first; box = [left, top, width, height] as parts of 1. White, black and grey only when there is nothing else"""
    x = _rows(b, min(1, box[1] + box[3]))
    if not x: return []
    rows, n, w, h = x; rows = rows[int(h * box[1]):] or rows[-1:]; x0, x1 = int(w * box[0]), max(int(w * box[0]) + 1, int(w * min(1, box[0] + box[2]))); P = _dots(rows[::max(1, len(rows) // 40)], n, range(x0, min(x1, w), max(1, (x1 - x0) // 40))); C = {}
    for p in P: k = _hue(*p); C[k] = C.get(k, 0) + 1
    L = [k for k, c in sorted(C.items(), key=lambda x: -x[1]) if c > len(P) * .08]; return [k for k in L if k not in ("white", "black", "grey")][:3] or L[:2]


def contents(p):
    """(text, extra) of one file: extra says what could not be read"""
    e = p.suffix.lower()
    if e in tools_mac.READS: return store.clean(store.words(p, TEXT)), {}
    if e in (".pdf", ".docx", ".xlsx", ".pptx") and p.stat().st_size < 60_000_000:
        try:
            b = p.read_bytes()
            if e == ".pdf": P = docs.pdf_pages(b); t = "\n".join(x["text"] for x in P); return store.clean(t[:TEXT]), {} if t.strip() else {"scanned": True}
            if e == ".docx": return store.clean(docs.docx_read(b)["text"][:TEXT]), {}
            if e == ".pptx": return store.clean("\n".join("\n".join([w[0] for x in s["boxes"] for w in x["text"]] + [s["note"] or ""]) for s in docs.pptx_read(b))[:TEXT]), {}
            return store.clean("\n".join(s["name"] + "\n" + "\n".join(str(c["v"]) for c in s["cells"].values() if c.get("v") is not None) for s in docs.xlsx_read(b))[:TEXT]), {}
        except Refused as x: return "", {"unread": True, "why": str(x)}
    if e in IMAGES: return "", {"image": True, "top": _top(p.read_bytes()) if p.stat().st_size < 25_000_000 else ""}
    return "", {}


def index(force=False):
    """read what is new or changed in the approved folders; returns the checkpoint {"at", "files", "folders", "whole", "new"}"""
    was, now, roots = store.meta("indexed") or {}, time.time(), tools_mac.roots()
    if not force and was and now - was["at"] < WAIT and was["folders"] == [str(r) for r in roots]: return was
    P = [(str(pathlib.Path(p["folder"])), p) for p in store.find("project", limit=500) if p.get("folder")]; old = {r["path"]: r for r in store.find("file", limit=20000, gone=True, indexed=True)}; seen, new, whole = set(), 0, True
    for root in roots:
        for d, dirs, files in os.walk(root) if root.is_dir() and root.resolve() == root else ():
            dirs[:] = [x for x in sorted(dirs) if not tools_mac.NEVER.match(x) and x != "node_modules"]
            for n in sorted(files):
                p, cloud = pathlib.Path(d) / n, re.match(r"\.(.+)\.icloud$", n)
                if tools_mac.NEVER.match(n) and not cloud: continue
                if len(seen) >= CAP: whole = False; break
                path = str(p.with_name(cloud[1])) if cloud else str(p); seen.add(path); own = max((x for x in P if path.startswith(x[0] + os.sep)), key=lambda x: len(x[0]), default=(None, None))[1]
                try:
                    if p.is_symlink(): data, stamp = {"shortcut": os.readlink(p), "text": ""}, "link:" + os.readlink(p)
                    elif cloud: data, stamp = {"cloud": True, "text": "", "image": pathlib.Path(cloud[1]).suffix.lower() in IMAGES}, "cloud"
                    else: s = p.stat(); stamp = f"{s.st_mtime_ns}:{s.st_size}"; data = None
                    o = old.get(path)
                    if o and not o["gone"] and o.get("stamp") == stamp and o["client"] == (own["client"] if own else ""): continue
                    if data is None: t, more = contents(p); data = {"text": t, "changed": s.st_mtime, "bytes": s.st_size, "same": hashlib.sha256(p.read_bytes()).hexdigest()[:24] if s.st_size < 60_000_000 else "", **more}
                except (OSError, ValueError, KeyError, zipfile.BadZipFile): data, stamp = {"text": "", "unread": True}, "unread"
                if o and o["client"] != (own["client"] if own else ""): store.purge(o["id"]); o = None
                r = store.put("file", {"title": pathlib.Path(path).name, "path": path, "indexed": True, "stamp": stamp, "project": own and own["id"], **data}, id=o and o["id"], key=None if o else path, client=own["client"] if own else "", source=path, by="import", keep=bool(o and o.get("same") != data.get("same"))); new += 1
                if own: store.link(r["id"], own["id"], "in")
    for path, r in old.items():
        if path not in seen and not r["gone"] and whole: store.drop(r["id"])
    c = {"at": now, "files": len(seen), "folders": [str(r) for r in roots], "whole": whole, "new": new}; store.meta("indexed", c); return c


# ------------------------------------------------------------------ what he may see
def off():
    """mailboxes and services he disconnected: what came from them is not shown"""
    try: from . import connections as C; o = store.meta("offline"); shut = {r.get("slug") for r in store.find("connection", limit=500, scope="real") if r.get("off")}; return {p["id"] for p in C.TABLE if p["id"] in shut or o and (C.pulse(p["id"]).get("trouble") or {}).get("kind") == "expired"}
    except Exception: return set()
def hidden(r, gone=None):
    """why a record may not be shown now, or \"\""""
    if r["kind"] == "thread" and f"gmail:{r.get('box')}" in (off() if gone is None else gone): return "That mailbox is disconnected."
    if r["kind"] in ("file", "note") and r.get("via") and r["via"] in (off() if gone is None else gone): return "That account is disconnected."
    if r.get("path") and r.get("indexed") and not any(str(r["path"]).startswith(str(x) + os.sep) for x in tools_mac.roots()): return "Its folder is no longer approved."
    return "Private." if r.get("restricted") else ""


# ------------------------------------------------------------------ finding
def body(r): return "\n".join(str(v) for k in ("text", "body", "why", "about", "next", "purpose", "goal") if (v := r.get(k))) + "".join(f"\n{x.get('name') or x.get('from')}: {x.get('text')}" for x in r.get("msgs") or [])
@functools.lru_cache(maxsize=64)
def _keys(G): more = [[stem(x) for x in g] for g in G]; return [g[:1] for g in more], more, {x[:-1] if x[-1:] == "y" else x for g in more for x in g}
def passage(r, G, b=None):
    """the part of a record that fits best -> (text, its line number, how well)"""
    best = ("", 0, 0); first, more, ends = _keys(tuple(map(tuple, G)))
    for i, l in enumerate((body(r) if b is None else b).split("\n"), 1):
        low = l.lower()
        if not any(x in low for x in ends): continue                               # none of the words is on this line
        for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", l):
            w = set(map(stem, set(re.findall(r"[a-z0-9]+", s.lower())))); n = sum(1 if any(x in w for x in a) else .8 if any(x in w for x in b) else 0 for a, b in zip(first, more))
            if n > best[2]: best = (s.strip()[:300], i, n)
    return best
def day(r): return next((dt.datetime.fromisoformat(str(r[k])).timestamp() for k in ("at_time", "start", "date") if r.get(k) and re.match(r"\d{4}-\d\d-\d\d", str(r[k]))), None) or (r.get("last") or {}).get("at") or (r.get("changed") if r["kind"] == "file" else None) or r["made"]


NOT_SHOWN = ("chat", "approval", "talk", "mission", "schedule", "watch", "saved_search", "connection", "routine")                                    # left out before the count: years of talk must not push a paper out
def search(q="", kind=None, who=None, client=None, project=None, room=None, since=None, until=None, exact=False, image=None, limit=30):
    """[{id, kind, title, path?, text, line, day, source, why, client, status, copies, sure}] best first, and notes about what is not in there"""
    index(); W = terms(q); G = [[w] if exact or re.search(r"\d", w) else [w, *(group(w) - {w})] for w in W]; G = list({frozenset(g) if len(g) > 1 else g[0]: g for g in G[::-1]}.values())[::-1]; ids, gone = {}, off(); kinds = (kind,) if isinstance(kind, str) else kind; notes = []
    if G:
        hits, most = {}, 1 if who or image is not None else len(G) if len(G) <= 2 else -(-len(G) * 6 // 10)
        few = dict(kinds=kinds, client=client, **({"limit": 3000} if since is not None or until is not None or who or project or room or image is not None else {"limit": 600, "best": 300}))          # years of records with the same words: the newest and the best of them are enough to rank
        if most == len(G): hits = {x: set(range(len(G))) for x in store.ids(G, "real", NOT_SHOWN, **few)}                                                                                    # every word has to be there: the index itself leaves the others out
        else:
            for i, g in enumerate(G): [hits.setdefault(x, set()).add(i) for x in store.ids([g], "real", NOT_SHOWN, 1500 * len(g), kinds, client)]
        ids = {r["id"]: [r, hits[r["id"]]] for r in store.some(k for k, v in hits.items() if len(v) >= most)}              # only what holds enough of his words is read
    else: ids = {r["id"]: [r, set()] for k in kinds or (None,) for r in store.find(k, scope="real", limit=3000)}
    if who:
        E = {str(e).lower() for e in [who.get("email"), *(who.get("emails") or [])] if e}; L = {}
        for r in store.find("thread", limit=3000):
            M = [x for x in r.get("msgs") or [] if not x.get("mine") and str(x.get("from")).lower() in E and (since is None or x["at"] >= since) and (until is None or x["at"] < until)]        # by the address it came from; a name inside a forwarded mail does not count
            if M: L[r["id"]] = [{**r, "msgs": M, "last": M[-1]}, set(range(len(G)))]
        for r in store.find("file", limit=3000): L.update({r["id"]: [r, set()]} if str(r.get("sender") or "").lower() in E else {})
        ids = {k: v for k, v in L.items() if not G or k in ids}
    out, locked, need = [], 0, len(G) if len(G) <= 2 else -(-len(G) * 6 // 10); has = {x: re.compile(rf"\b{re.escape(stem(x))}") for g in (W, *G) for x in g}; digit = [re.compile(rf"(?<![\w.]){re.escape(w)}(?![\w]|\.\d)") for w in W if re.search(r"\d", w)]; clock = dt.datetime.now().astimezone().isoformat()
    for r, hit in ids.values():
        if r["kind"] in NOT_SHOWN or kinds and r["kind"] not in kinds or client is not None and r["client"] != client or project and r.get("project") != project and r["id"] != project and not any(x["id"] == project for x in store.linked(r["id"], kind="project")): continue
        if room == "personal" and (r["client"] or r.get("room") == "agency" or r.get("box") == "agency" or str(r.get("via")).endswith(":agency") or r["kind"] in ("lead", "company", "deal", "inquiry", "campaign", "proposal")): continue
        if room == "agency" and not (r["client"] or r.get("room") == "agency" or r["kind"] in ("lead", "company", "deal", "inquiry", "campaign")): continue
        if r.get("until") and str(r["until"]) < clock: continue
        if why := hidden(r, gone): locked += why == "Private." and (not G or len(hit) >= len(G)); continue
        if image is not None and not (r.get("image") or r["kind"] == "file" and pathlib.Path(str(r.get("path"))).suffix.lower() in IMAGES): continue
        t = day(r) if r["kind"] != "note" else r["made"]
        if not who and (since is not None and t < since or until is not None and t >= until): continue
        name, said_ = missions.name(r), body(r); all_ = f"{name} {said_} {' '.join(map(str, r.get('with') or []))} {r.get('company') or ''}".lower()
        if any(not x.search(all_) for x in digit): continue                    # 1084 is not 10840
        if len(hit) < need and not who and image is None: continue
        text, line, n = passage(r, G, said_); tl = {stem(x) for x in re.findall(r"[a-z0-9]+", name.lower())}; inname = sum(any(stem(x) in tl for x in g) for g in G); st = str(r.get("status") or ""); signed = bool(r.get("signed") or st in ("signed", "approved") or re.search(r"\b(?:signed|approved)\b", name, re.I)); draft = r["kind"] == "draft" or st == "draft" or bool(re.search(r"\bdraft\b", name, re.I))
        same = [(w, x) for w, g in zip(W, G) if not has[w].search(all_) and (x := next((x for x in g[1:] if has[x].search(all_)), None))]
        other = any(w in ("quote", "estimate", "offer", "bid") for p in same for w in p) and bool(MARKET.search(all_)) and not r["client"]
        out.append({"id": r["id"], "kind": r["kind"], "title": name, "path": r.get("path"), "text": text or said_.strip()[:200], "line": line, "day": dt.date.fromtimestamp(t).isoformat(), "at": t, "edited": dt.date.fromtimestamp(r["at"]).isoformat() if r["at"] - r["made"] > 86400 and r["kind"] != "file" else "", "source": r.get("path") or r["source"] or r["by"], "client": r["client"], "status": st, "signed": signed, "draft": draft,
                    "why": "; ".join([f"says \"{b}\" where you said \"{a}\"" for a, b in same] + (["a price quote, another meaning"] if other else []) + (["signed or approved"] if signed else ["a draft"] if draft else [])), "same": r.get("same") or "", "top": r.get("top") or "", "cloud": bool(r.get("cloud")), "score": (2.2 * n + len(hit) + .8 * inname + 1.2 * signed - .9 * draft - 4 * other) if G else 0})
    here, said = context.project(), " ".join(W)
    for h in out: h["score"] += (.9 if here and here["client"] and h["client"] == here["client"] else 0) + (1.2 if len(W) > 1 and all(w in (l := f"{h['title']} {h['text']}".lower()) for w in W) and said in " ".join(terms(l)) else 0)           # the project he is in first, and his words side by side before the same words far apart
    for h in out: h["score"] += min(1, max(0, 1 - (time.time() - h["at"]) / (400 * 86400))) * .3
    pins = set((context.project() or {}).get("pins") or []); out.sort(key=lambda h: (h["id"] not in pins, -round(h["score"], 2), -h["at"])); by, L = {}, []
    for h in out:                                                         # the same bytes twice is one hit that says where its copies are
        if h["same"] and h["same"] in by: by[h["same"]]["copies"].append(h["path"])
        else: L.append(h | {"copies": [], "pinned": h["id"] in pins}); by[h["same"]] = L[-1]
    if kinds and "file" in kinds and not tools_mac.roots(): notes.append("No folder is approved yet, so I read no files.")
    if n := sum(1 for r in store.find("file", limit=5000, scanned=True) if client is None or r["client"] == client): notes.append(f"{n} PDF{'s' * (n != 1)} hold{'s' * (n == 1)} only pictures of pages, so I cannot search inside.")
    if locked: notes.append(f"{locked} private item{'s' * (locked != 1)} left out.")
    if gone and any(g.startswith("gmail") for g in gone): notes.append("One mailbox is disconnected; its mail is left out.")
    if image is not None: k = [h for h in L if h["cloud"]]; L = [h for h in L if not h["cloud"] and (not image or h["top"] == image)]; notes += [f"{len(k)} picture{'s' * (len(k) != 1)} only in the cloud, so I did not look inside: {', '.join(h['title'] for h in k[:3])}."] if k else []
    return L[:limit], notes


# ------------------------------------------------------------------ his words -> filters
COLORS = "red|orange|yellow|green|teal|blue|purple|pink|black|white|grey|gray"
def window(t, now=None):
    """"last Tuesday", "this month", "last week", "yesterday" -> (from, to) in seconds, in his own time; None without one"""
    n = now or dt.datetime.now(); d0 = dt.datetime(n.year, n.month, n.day); D = lambda a, b: (a.timestamp(), b.timestamp()); day_ = dt.timedelta(days=1)
    if m := re.search(r"\b(last|this|on|from|past)? ?(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", t): a = d0 - day_ * ((n.weekday() - missions.DAYS.index(m[2][:3])) % 7 or 7); return D(a, a + day_)
    if "yesterday" in t: return D(d0 - day_, d0)
    if re.search(r"\btoday\b", t): return D(d0, d0 + day_)
    if m := re.search(r"\b(this|last|past) (week|month|year)\b", t):
        a = d0 - day_ * n.weekday() if m[2] == "week" else dt.datetime(n.year, n.month, 1) if m[2] == "month" else dt.datetime(n.year, 1, 1); b = n
        if m[1] != "this": b = a; a = a - day_ * 7 if m[2] == "week" else dt.datetime(a.year - (a.month == 1), (a.month - 2) % 12 + 1, 1) if m[2] == "month" else dt.datetime(a.year - 1, 1, 1)
        return D(a, b)
    if m := re.search(r"\b(?:last|past) (\d+) (day|week|month)s?\b", t): return D(n - day_ * int(m[1]) * {"day": 1, "week": 7, "month": 30}[m[2]], n)
    return None


def parse(text):
    """the filters inside a sentence -> the inputs of search()"""
    t, f = " ".join(text.lower().replace("’", "'").split()).strip(" .!?"), {}; t = re.sub(r"^(?:please )?(?:find|search(?: for)?|show(?: me)?|look (?:for|up)|get|list|only search|search only)\b ?(?:me )?", "", t)
    if window(t) and (m := re.search(r"\b(?:that |which )?(?:(?:i|we) )?(?:last )?(?:revised|changed|edited|updated|modified|saved|touched|worked on)\b(?! (?:to|by|the|a|in the)\b)", t)): t = " ".join((t[:m.start()] + " " + t[m.end():]).split())               # "revised last Tuesday" is about the day
    if w := window(t): f["since"], f["until"] = w; t = re.sub(r"\b(?:from|on|in|of|since|dated?)? ?(?:(?:last|this|past|on)? ?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)|(?:this|last|past) (?:\d+ )?(?:week|month|year|day)s?|yesterday|today)\b", " ", t)
    if re.search(r"^(?:the |my |an? |all |any )*(?:[\w-]+ ){0,2}(?:screenshots?|images?|pictures?|photos?)(?=$| (?:with|of|from|in|on|that|showing|where|about|taken|named|called)\b)", t):
        c = re.search(rf"\b({COLORS})\b", t); f["image"] = (c[1] if c else "").replace("gray", "grey"); f["kind"] = "file"; t = re.sub(rf"\b(?:screenshots?|images?|pictures?|photos?|with|{COLORS}|header|top|bar|banner)\b", " ", t)
    if m := re.search(r"^(?:the |my )?(?:things?|mails?|emails?|messages?|files?|everything|what) (\w+(?: \w+)?) (?:sent|wrote|mailed)(?: me| us)?\b", t): f["who"] = m[1]; t = t[:m.start()] + t[m.end():]
    if re.match(r"^(?:my |the )?notes?\b", t): f["kind"] = "note"; t = re.sub(r"^(?:my |the )?notes?\b(?: (?:about|on))?", "", t)
    elif re.match(r"^(?:the |a )?(?:document|file|clause|contract|agreement|pdf)s?\b", t): f["kind"] = ("file", "draft", "page")
    if m := re.search(r"\b(?:exactly |exact )?\"([^\"]+)\"", t): f["exact"] = True; t = m[1]
    f["q"] = " ".join(terms(t)); return f
