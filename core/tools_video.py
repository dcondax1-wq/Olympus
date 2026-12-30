"""YouTube -> Obsidian, by itself, for $0. Google's Gemini watches a public video from its link (free: up to 8 hours of video a day), we keep a queue and write one note each. docs/os/VIDEOS.md

Only official doors: the Gemini API with the owner's own free key, YouTube's oEmbed (title, channel) and its RSS feeds (channel, playlist), the YouTube Data API only if his key may use it.
No page of YouTube is ever opened here, and nothing private is sent: only public links, and what strangers said in them.
The queue is records ("video", key = the video's id). turn() does one round: ask after what Google watches, write notes, start more. A job runs on Google's side and its number is kept,
so a restart or a lost line picks it up again. The thread starts when the core's runner starts (missions.ON)."""
import concurrent.futures, datetime as dt, json, os, pathlib, re, threading, time, urllib.error, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from . import missions, store, tools, video_library as library, video_notes as notes
from .adapters import vault
from .tools import Refused, tool

ROOT = pathlib.Path(__file__).resolve().parent.parent / "tools/web_public/videos"
GOOGLE, YT, DATA = "https://generativelanguage.googleapis.com/v1beta", "https://www.youtube.com", "https://www.googleapis.com/youtube/v3"          # tests put a stand-in here
SIDE, STUCK, TRIES = 3, 40 * 60, 4                                      # at once, seconds before a job counts as lost, times a video is tried
ID = r"[\w-]{11}"; VIDEO = re.compile(rf"(?:youtu\.be/|youtube(?:-nocookie)?\.com/(?:watch/?\?(?:[^\s#]*?&)?v=|shorts/|live/|embed/|v/|e/))({ID})(?![\w-])", re.I)
LIST = re.compile(r"youtube\.com/[^\s]*[?&]list=([\w-]{12,})", re.I); CHAN = re.compile(r"youtube\.com/channel/(UC[\w-]{22})", re.I); HANDLE = re.compile(r"youtube\.com/(?:@|c/|user/)[^\s/?]+", re.I)
_lock, _wake, _key = threading.RLock(), threading.Event(), [0, None]


class Limit(Exception): pass
class BadKey(Exception): pass
class Wrong(Exception):
    def __init__(self, say, code=0): super().__init__(say); self.code = code


def book(f="list.json"): return json.loads((ROOT / f).read_text("utf-8"))
def key():
    if time.time() - _key[0] > 600: _key[:] = [time.time(), (vault.get("gemini") or {}).get("key") if vault.usable() else None]
    return _key[1]


def fetch(url, body=None, head=None, wait=60):
    with urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode() if body is not None else None, {"User-Agent": "olympus-core", **({"Content-Type": "application/json"} if body is not None else {}), **(head or {})}), timeout=wait) as r: return r.read()


def google(path, body=None, base=None, k=None):
    """one call with his key (in a header, never in the address). The key is in no error text"""
    try: return json.loads(fetch((base or GOOGLE) + path, body, {"x-goog-api-key": k or key() or "", "Api-Revision": "2026-05-20"}))
    except urllib.error.HTTPError as e:
        try: say = str(json.loads(e.read())["error"]["message"])
        except (ValueError, KeyError, TypeError, OSError): say = f"Google answered {e.code}"
        if e.code == 429 or re.search("RESOURCE_EXHAUSTED|quota|rate limit", say, re.I): raise Limit(say) from None
        if e.code in (401, 403) or re.search("api key", say, re.I): raise BadKey(say) from None
        raise Wrong(say, e.code) from None


# ---- the day: Google counts from midnight in California, and Windows has no list of time zones, so its summer time is worked out here
def pacific(now):
    t = dt.datetime.fromtimestamp(now, dt.timezone.utc).replace(tzinfo=None); sun = lambda m, n: (d := dt.datetime(t.year, m, 1)) + dt.timedelta(days=(6 - d.weekday()) % 7 + 7 * (n - 1))
    return t - dt.timedelta(hours=7 if sun(3, 2) + dt.timedelta(hours=10) <= t < sun(11, 1) + dt.timedelta(hours=9) else 8)
def reset(now): p = pacific(now); return now + 86400 - (p.hour * 3600 + p.minute * 60 + p.second) + 60
def today(now):
    d = pacific(now).date().isoformat(); u = store.meta("video.day") or {}; return u if u.get("day") == d else {"day": d, "sec": 0, "n": 0, "full": False}
def mean(): D = [v["a"]["length"] for v in rows("done") if v["a"]["length"]]; return sum(D) / len(D) if D else 1200
def full(now, running=0): u = today(now); return u["full"] or u["sec"] + running * mean() >= book()["hours"] * 3600          # what is being watched counts too, as long as an average one


# ---- the queue
def rows(status=None, limit=5000): return [v for v in store.find("video", limit=limit, **({"status": status} if status else {}))]
PIC = re.compile(r"\b(?:charts?|candles?|candlesticks?|footprint|order ?flow|price action|indicators?|fair value gaps?|fvg|liquidity|figma)\b", re.I)          # the picture matters: only Gemini sees it, the other two ways get words
def picture(v): return bool(v.get("pic") or PIC.search(f"{v.get('title', '')} {v.get('subject', '')}"))
def gemini(L): return [v for v in L if v.get("gear") != "library"]
def order(L): return sorted(L, key=lambda v: (bool(v.get("pack")), v.get("rank", 1), v.get("n", 0), v["made"]))
def put(v, **d): return store.put("video", d, id=v["id"], by="video", keep=False) if store.get(v["id"]) else None          # taken out in the meantime: it stays out
def hold(why=None, kind=""): store.meta("video.hold", {"why": why, "kind": kind} if why else None)


def about(i):
    """(title, channel) from YouTube's own oEmbed; Refused when there is no such public video; None when YouTube did not say"""
    try: d = json.loads(fetch(f"{YT}/oembed?format=json&url=" + urllib.parse.quote(f"https://www.youtube.com/watch?v={i}", safe=""), wait=15)); return str(d.get("title") or ""), str(d.get("author_name") or "")
    except urllib.error.HTTPError as e:
        if e.code in (400, 403, 404): raise Refused("not there or not public", "bad_input") from None
        return None                                                      # 401 = only the player may not be embedded: Google can still watch it
    except (OSError, ValueError): return None


def add(L, subject="", rank=0, source="", pic=False, words=False):
    """[(id, title or "", channel)] -> {"new", "had", "gone", "library"}: nothing twice, neither in the queue nor in the vault. What the open library has is read there: no key, no day limit. pic = the picture matters, words = the words are enough"""
    L = list({x[0]: x for x in L}.values()); r = notes.vault(); S = notes.seen(r) if r else {}; have = {v["vid"]: v for v in rows()}; lib = library.have(r); there = {x[0] for x in L if x[0] in lib and (words or not (pic or PIC.search(f"{x[1]} {subject} {lib[x[0]]}")))}; S = {**S, **dict.fromkeys(there)}; new = [x for x in L if x[0] not in have and x[0] not in S]; gone, base = [], int(time.time() * 1000)
    def look(x):
        if x[1]: return x
        try: t = about(x[0])
        except Refused: return None
        return (x[0], *(t or ("", "")))
    with concurrent.futures.ThreadPoolExecutor(6) as e: got = list(e.map(look, new))
    K = {} if pic else library.known([x[0] for x in new]); inside = 0
    with store.db():
        for n, (x, g) in enumerate(zip(new, got)):
            if not g: gone.append(x[0]); continue
            use = g[0] in K and (words or not picture({"title": g[1], "subject": subject})); inside += use
            store.put("video", {"vid": g[0], "title": g[1], "channel": g[2], "subject": " ".join(subject.split())[:40], "status": "waiting", "rank": rank, "n": base + n, "tries": 0, "bad": [], "why": "", "note": "", "a": None, "job": None, "next": 0, **({"pic": True} if pic else {}), **({"gear": "library", "where": K[g[0]]} if use else {})}, key=g[0], source=source or "asked", by="owner" if rank == 0 else "video")
    _wake.set(); return {"new": len(new) - len(gone), "had": len(L) - len(new), "gone": len(gone), "library": inside}


def told(r, what="video"):
    n = r["new"]; hours = "" if n < 2 else f" {len(rows('waiting'))} wait now."
    say = f"{n} {what}{'s' * (n != 1)} added.{hours}" if n else "Nothing new to add."
    if r["had"]: say += f" {r['had']} {'was' if r['had'] == 1 else 'were'} already here."
    if r["gone"]: say += f" {r['gone']} {'is' if r['gone'] == 1 else 'are'} not public or not there."
    lib = r.get("library", 0); say += f" {'It is' if n == 1 else 'All are' if lib == n else f'{lib} are'} in the open library: no limit there." if lib else ""
    return say + (f" {ask_key()}" if n > lib and not key() else "") + (f" That is more than a day of Google's free hours. Say *make a video pack* to do them faster by hand." if len(gemini(rows("waiting"))) > 40 and n > lib else "")


def ask_key(): return "They start when your free Google key is in: open Videos in Olympus." if vault.usable() else "This computer has no safe place for a key, so videos cannot run here."
KEYED = lambda: True if key() else ask_key()


def feed(kind, i):
    """the newest videos of a channel or playlist from YouTube's RSS feed: 15 at most, that is all the feed gives"""
    try: x = ET.fromstring(fetch(f"{YT}/feeds/videos.xml?{kind}_id={i}", wait=20))
    except urllib.error.HTTPError as e: raise Refused("YouTube has no public list there." if e.code in (400, 404) else f"YouTube did not give the list ({e.code}). Try again later.") from None
    except (OSError, ET.ParseError): raise Refused("YouTube's list did not load. Try again in a minute.") from None
    A, Y = "{http://www.w3.org/2005/Atom}", "{http://www.youtube.com/xml/schemas/2015}"; who = x.findtext(f"{A}title") or ""
    return who, [(e.findtext(f"{Y}videoId"), e.findtext(f"{A}title") or "", e.findtext(f"{A}author/{A}name") or who) for e in x.iter(f"{A}entry") if re.fullmatch(ID, e.findtext(f"{Y}videoId") or "")]


def data(path, **q):
    """the YouTube Data API, only when his key may use it (keys made in AI Studio usually may not); None = not allowed, asked again after a week"""
    if not key() or (store.meta("video.data.no") or 0) > time.time(): return None
    try: return google(f"/{path}?" + urllib.parse.urlencode(q), base=DATA)
    except (BadKey, Limit, Wrong): store.meta("video.data.no", time.time() + 7 * 86400); return None
    except (OSError, ValueError): return None


def whole(kind, i):
    """a list beyond the 15 of the feed, when the Data API is allowed: up to 200"""
    out, page = [], ""; i = "UU" + i[2:] if kind == "channel" else i
    while len(out) < 200:
        r = data("playlistItems", part="snippet", maxResults=50, playlistId=i, **({"pageToken": page} if page else {}))
        if not r: break
        out += [(s["resourceId"]["videoId"], s.get("title", ""), s.get("videoOwnerChannelTitle", "")) for s in (x.get("snippet", {}) for x in r.get("items", [])) if re.fullmatch(ID, (s.get("resourceId") or {}).get("videoId", ""))]; page = r.get("nextPageToken")
        if not page: break
    return out


# ---- Google watches
def pick(v, now):
    rest = store.meta("video.rest") or {}; return next((m for m in book()["models"] if m not in v["bad"] and rest.get(m, 0) <= now), None)


def limited(say, model, now):
    """short limit -> this model rests a minute (longer each time); the day's -> until California's midnight; the video hours -> everything until then"""
    u = today(now)
    if re.search("youtube|video", say, re.I) and re.search(r"\b(?:hours?|length|duration|day|daily)\b", say, re.I) and not re.search("per_?model|PerModel", say): store.meta("video.day", {**u, "full": True}); return
    rest, n = store.meta("video.rest") or {}, store.meta("video.short") or {}; k = n.get(model, 0) + 1; day = re.search(r"per ?day|daily|PerDay|RPD", say)
    rest[model] = reset(now) if day else now + (3600 if k > 5 else 65 * 2 ** (k - 1)); store.meta("video.rest", rest); store.meta("video.short", {**n, model: 0 if day else k}); store.meta("video.side", max(1, (store.meta("video.side") or SIDE) - 1))


def refused(say):
    m = re.search(r"https://aistudio\.google\.com/verify\S*", say)
    if m or "VERIFICATION" in say or "verified" in say: hold(f"Google wants to see once that you are a person. Open {(m[0].rstrip('.,') if m else 'https://aistudio.google.com/projects')} and scan the code with your phone. Then tap Go on.", "verify")
    else: hold("Google refused the key. A new key needs a minute; if it still fails, paste it again.", "key")


def begin(rec, ask, schema, now, save):
    """hand one job to Google. ask = the parts of the question. True when it runs"""
    m = pick(rec, now)
    if not m: return False
    body = {"model": m, "input": ask, "background": True, "generation_config": {"thinking_level": "low"}, "response_format": {"type": "text", "mime_type": "application/json", "schema": schema}}
    try:
        try: x = google("/interactions", body)
        except Wrong as e:
            if e.code != 400 or not re.search("response_format|schema|generation_config|thinking", str(e), re.I): raise
            x = google("/interactions", {k: v for k, v in body.items() if k not in ("response_format", "generation_config")})            # the question itself also asks for JSON
        if not x.get("id"): raise Wrong("Google gave no job number")
        save(rec, status="watching", job=x["id"], model=m, since=now, next=now + 20, why=""); return True
    except Limit as e: limited(str(e), m, now)
    except Wrong as e: again(rec, str(e), now, save, m if e.code in (400, 403, 404) else None)
    return False


def again(rec, why, now, save, model=None):
    """model given = this model cannot do it: the next one gets it; else a passing fault: later"""
    bad = [*rec["bad"], model] if model else rec["bad"]; n = rec["tries"] + 1; over = n >= TRIES or all(m in bad for m in book()["models"])
    say = "Google could not watch it: private, removed, too long, or closed for this." if model else "Google did not finish it."
    store.log("video", f"{rec.get('title') or rec.get('subject')}: {why[:200]}", level="warn"); save(rec, status="failed" if over else "waiting", job=None, tries=n, bad=bad, why=say if over else "Trying again.", next=now + 60 * 4 ** (n - 1))


def look(rec, now, save):
    """ask after one job -> the JSON it wrote, or None (still running, or it goes round again)"""
    if rec["next"] > now: return None
    try: x = google("/interactions/" + urllib.parse.quote(rec["job"], safe=""))
    except Limit: save(rec, next=now + 60); return None
    except Wrong as e:
        if e.code == 404: save(rec, status="waiting", job=None, why="Google forgot the job; it starts again.")
        else: save(rec, next=now + 60)
        return None
    s = x.get("status")
    if s == "in_progress":
        if now - rec["since"] > STUCK: again(rec, "took too long", now, save)
        else: save(rec, next=now + 20)
        return None
    out = "".join(c.get("text") or "" for p in x.get("steps") or [] if p.get("type") == "model_output" for c in p.get("content") or [] if isinstance(c, dict)); m = re.search(r"\{[\s\S]*\}", out)
    if s in ("completed", "incomplete") and m:
        try: a = json.loads(m[0]); n = store.meta("video.short") or {}; store.meta("video.short", {**n, rec["model"]: 0}); store.meta("video.side", min(SIDE, (store.meta("video.side") or SIDE) + 1)); return a
        except ValueError: pass
    err = json.dumps(x.get("errors") or x.get("error") or "")
    if re.search("RESOURCE_EXHAUSTED|quota|rate.?limit|too_many", err, re.I): limited(err, rec["model"], now); save(rec, status="waiting", job=None, why="Waiting for Google's free limit.")
    else: again(rec, err if len(err) > 2 else f"status {s}, no usable answer", now, save, None if re.search("UNAVAILABLE|DEADLINE|INTERNAL|unavailable|deadline", err) else rec["model"])
    return None


def done(v, a, now):
    a = notes.answer(a)
    if not a: return again(v, "an empty answer", now, put, v["model"])
    u = today(now); store.meta("video.day", {**u, "sec": u["sec"] + a["length"], "n": u["n"] + 1})
    put(v, status="done", job=None, a=a, subject=v["subject"] or a["subject"] or "Other", title=v["title"] or f"Video {v['vid']}", day=dt.date.fromtimestamp(now).isoformat(), ended=now, why="")


def write(root):
    """every finished video without a note gets one; without a vault they wait here"""
    L = [v for v in order(rows("done")) if not v["note"]]; sums = [s for s in store.find("videosum", limit=500) if s.get("a") and not s.get("note")]
    if not L and not sums: return 0
    S = notes.seen(root)
    for v in L:
        h, b = notes.text(v, notes.related(root, v, S)); p = notes.write(root, notes.path(v), b, h, v["vid"]); put(v, note=p); store.log("video", f"Watched and noted: {v['title']}", ref=v["id"]); S[v["vid"]] = {"title": v["title"], "subject": notes.name(v["subject"], 40), "tags": v["a"]["tags"], "path": p}
    for s in sums: store.put("videosum", {"note": notes.write(root, notes.agree(s["subject"]), s["a"])}, id=s["id"], keep=False)
    notes.home(root); return len(L)


def save_notes(root):
    """a folder that cannot be written now (full, locked, unplugged) never stops the watching: the notes wait"""
    try: write(root) if root else None; why = ""
    except OSError as e: why = f"The notes folder cannot be written ({type(e).__name__}). They wait."
    if root and not why and time.time() - (store.meta("video.home") or 0) > 3600 and (root / "Videos").is_dir(): notes.home(root); store.meta("video.home", time.time())          # notes from his phone or another computer join the index
    if (why or None) != store.meta("video.folder"): store.meta("video.folder", why or None)


# ---- what the videos of one subject agree on
def sum_body(V):
    return "\n".join(f"{n}. {p['text']}" for n, v in enumerate(V, 1) for p in v["a"]["points"][:40])[:200000]


def sum_text(s, V, a):
    """the note; a point counts as agreed only when two different channels say it"""
    a = a if isinstance(a, dict) else {}; N = lambda x: [V[n - 1] for n in dict.fromkeys(x.get("videos") or []) if type(n) is int and 0 < n <= len(V)]
    def lines(k): return [f"- {notes.plain(x.get('text'))} ({', '.join(notes.ref(v['note'], notes.plain(v['title'], 60)) if v['note'] else notes.plain(v['title'], 60) for v in W)})" for x in a.get(k) or [] if isinstance(x, dict) and notes.plain(x.get("text")) for W in [N(x)] if len({v["channel"] or v["vid"] for v in W}) > 1]
    test = [f"- {notes.plain(x)}" for x in a.get("test") or [] if isinstance(x, str) and notes.plain(x)][:5]
    return "\n".join([f"# {notes.plain(s, 40)}: what the videos agree on", "", f"From {len(V)} watched videos. {notes.ref('Videos/Videos Home.md', 'Videos Home')}", "", "> [!warning] Many strangers saying the same is still not proof", "> They often copy each other. Check before money goes in.", "",
                      "## They agree", *(lines("agree") or ["Nothing that two different channels both say."]), "", "## They disagree", *(lines("differ") or ["Nothing clear."]), "", "## Worth testing first", *(test or ["Nothing yet."])])


def sums(now):
    """one at a time, when a subject has nothing waiting any more or five new videos"""
    save = lambda s, **d: store.put("videosum", d, id=s["id"], by="video", keep=False); by = {}
    for v in rows(): by.setdefault(v["subject"].lower(), []).append(v)
    for s in store.find("videosum", limit=500, status="watching"):
        V = [store.get(i) for i in s["of"]]
        if not all(V): save(s, status="failed", job=None)
        elif (a := look(s, now, save)) is not None: save(s, status="done", job=None, a=sum_text(s["subject"], V, a), n=len(V), note="")
        return
    for k, L in by.items():
        D = sorted([v for v in L if v["status"] == "done" and v["a"]["points"]], key=lambda v: v["vid"]); old = next(iter(store.find("videosum", limit=1, slug=k)), None); n = old["n"] if old else 0
        if not k or len(D) < 2 or len(D) == n or (len(D) < n + 5 and any(v["status"] in ("waiting", "watching") for v in L)) or (old and (old["status"] == "failed" and old.get("tried") == len(D) or old["next"] > now)): continue
        V = D[-60:]; s = store.put("videosum", {"slug": k, "subject": D[0]["subject"], "status": "waiting", "of": [v["id"] for v in V], "tried": len(D), **({"tries": 0, "bad": []} if not old or old.get("tried") != len(D) else {}), **({} if old else {"n": 0, "next": 0, "note": "", "a": ""})}, key=k, by="video", keep=False); B = book()
        begin(s, [{"type": "text", "text": f"{B['ask_sum']}\n\nNotes:\n{sum_body(V)}"}], B["schema_sum"], now, save); return


def turn(now=None):
    """one round; returns the seconds until the next"""
    now = now or time.time()
    with _lock:
        if store.meta("stop"): return 5
        root = notes.vault()
        save_notes(root)
        if store.meta("video.pause") or store.meta("video.hold"): return 15
        W = rows("watching"); wait = order(gemini(rows("waiting")))
        if not key(): return 30
        try:
            for v in W:
                if (a := look(v, now, put)) is not None: done(v, a, now)
            save_notes(root)
            n = len(rows("watching")); B, S = book(), None
            for v in wait:
                if full(now, n) or n >= (store.meta("video.side") or SIDE): break
                if v["next"] > now or v.get("hands", 0) > now: continue
                S = notes.seen(root) if S is None and root else S or {}
                if v["vid"] in S: put(v, status="there", note=S[v["vid"]]["path"], why="Another device wrote this one."); continue
                n += begin(v, [{"type": "video", "uri": f"https://www.youtube.com/watch?v={v['vid']}", "processing": "auto"}, {"type": "text", "text": B["ask"]}], B["schema"], now, put)
            if n < SIDE and wait == [] or full(now): sums(now)
        except BadKey as e: refused(str(e)); return 15
        except (OSError, ValueError): return 60                          # no internet, or half an answer: everything stays as it is
        return 5 if rows("watching", 1) else 20


def forever():
    missions.ON.wait()
    while True:
        try: s = turn()
        except Exception as e:
            s = 60
            try: store.log("video", f"The video queue hit a fault: {type(e).__name__}: {str(e)[:200]}", level="error")
            except Exception: pass
        _wake.wait(s); _wake.clear()
threading.Thread(target=forever, daemon=True, name="videos").start()


# ---- what he can say
T = lambda n: {"type": "string", "maxLength": n}; G = "Research"
def tell(now=None):
    now = now or time.time(); u, H = today(now), book()["hours"]; V = rows(); c = lambda s: sum(v["status"] == s for v in V); left = c("waiting") + c("watching"); one = mean(); g = len(gemini([v for v in V if v["status"] in ("waiting", "watching")]))
    rest = store.meta("video.rest") or {}; dry = all(rest.get(m, 0) > now for m in book()["models"]); hl = max(0, H - u["sec"] / 3600); h = store.meta("video.hold"); back = max(0, reset(now) - now) / 3600
    state = "stopped" if store.meta("stop") else "paused" if store.meta("video.pause") else "library" if left and not g else "key" if not key() else "hold" if h else "full" if full(now) or dry and min(rest.values()) > now + 7200 else "rest" if dry else "on" if left else "idle"
    say = {"stopped": "Everything is stopped.", "paused": "The videos are paused.", "key": ask_key(), "hold": (h or {}).get("why", ""), "full": f"Today's free limit is used. It goes on by itself in {back:.0f} hour{'s' * (round(back) != 1)}.", "rest": "Google asked for a short break. It goes on by itself.", "on": "Google is watching.", "library": "Reading from the open library.", "idle": "Nothing is waiting."}[state]
    return {"state": state, "line": say, "left": left, "done": c("done") + c("there"), "failed": c("failed"), "hours": {"day": H, "used": round(u["sec"] / 3600, 2), "left": 0 if state == "full" else round(hl, 2)}, "days": round(g * one / 3600 / H + .49) if g else 0, "library": left - g, "titles": library.ready(), "guess": not c("done"), "vault": bool(notes.vault()), "folder_say": store.meta("video.folder") or "", "unwritten": sum(v["status"] == "done" and not v["note"] for v in V)}


@tool("video_list", "Watch the newest videos of a YouTube channel or playlist", G, "write", {"link": T(2000), "subject": T(40)}, need=["link"], hear=[r"(?:watch|add)(?: all| everything)?(?: of| from| on)?(?: this| the| that| my)?(?: youtube| whole)? (?:playlist|channel)\b:? (?P<link>\S*youtube\.com/\S+)"])
def video_list(ctx, link, subject=""):
    c, l = CHAN.search(link), LIST.search(link)
    if not c and not l: raise Refused("YouTube only hands out a channel's list by its number. On the channel page open About, Share channel, Copy channel ID, and give me youtube.com/channel/ with that number." if HANDLE.search(link) else "That is not a YouTube channel or playlist link.", "bad_input")
    kind, i = ("playlist", l[1]) if l else ("channel", c[1]); L = whole(kind, i); short = not L; who = ""
    if short: who, L = feed(kind, i)
    r = add(L, subject); return {"say": (f"{who}: " if who else "") + told(r) + (" YouTube's free list gives only the newest 15." if short and len(L) >= 15 else ""), **r}


@tool("video_add", "Watch these YouTube videos and write notes", G, "write", {"links": T(100000), "subject": T(40)}, need=["links"], hear=[r"(?:watch|add|queue|take notes on)\b.*?(?P<links>\S*(?:youtube(?:-nocookie)?\.com|youtu\.be)/.+)"])
def video_add(ctx, links, subject=""):
    L = list(dict.fromkeys(VIDEO.findall(links)))
    if not L:
        if CHAN.search(links) or LIST.search(links) or HANDLE.search(links): return video_list(ctx, links, subject)
        raise Refused("I see no YouTube link in there.", "bad_input")
    r = add([(i, "", "") for i in L], subject); return {"say": told(r), **r}


@tool("video_find", "Find YouTube videos about something and watch them", G, "write", {"about": T(200), "count": {"type": "integer", "minimum": 1, "maximum": 25}}, need=["about"], hear=[r"(?:find|search for|look for|get|watch)(?: me)?(?: (?P<count>\d+))?(?: some| good| more| youtube)* videos? (?:about|on|for) (?!youtu\S*[./]|http)(?P<about>.+?)(?:,? (?:and|then) (?:watch|add|queue) (?:them|it|those|these))?[.!]?$"])
def video_find(ctx, about, count=8):
    from . import tools_library as TL
    if (n := library.ready())[0] and not PIC.search(about) and (r := TL.take(about, count or 8))["new"]: return {"say": f"From the open library: {told(r)} It ends in April 2024" + (f" and I know {n[0]} of its {n[1]} parts so far" if n[0] < n[1] else "") + ". Say *find new videos* about it for newer ones.", **r}
    return find_new(about, count)
@tool("video_find_new", "Find newer YouTube videos about something, outside the open library", G, "write", {"about": T(200), "count": {"type": "integer", "minimum": 1, "maximum": 25}}, need=["about"], hear=[r"(?:find|search for|look for|get|watch)(?: me)?(?: (?P<count>\d+))?(?: some)? (?:new|newer|recent|the newest|the latest) (?:youtube )?videos? (?:about|on|for) (?!http)(?P<about>.+?)(?:,? (?:and|then) (?:watch|add|queue) (?:them|it|those|these))?[.!]?$"])
def video_find_new(ctx, about, count=8): return find_new(about, count)
def find_new(about, count=8):
    w = {x for x in re.findall(r"\w{3,}", about.lower())} - {"the", "and", "for", "with", "how"}; have = {v["vid"] for v in rows()}; count = count or 8; from_ = "my own list"
    B = [(sum(x in f"{v['title']} {v['subject']}".lower() for x in w), v) for v in book()["videos"] if v["id"] not in have]; L = [(v["id"], v["title"], v["channel"]) for n, v in sorted(B, key=lambda x: -x[0]) if w and n >= max(1, len(w) * .6)][:count]
    if len(L) < count and (r := data("search", part="snippet", type="video", maxResults=count, q=about, relevanceLanguage="en")): from_ = "YouTube's search"; L += [(x["id"]["videoId"], x["snippet"].get("title", ""), x["snippet"].get("channelTitle", "")) for x in r.get("items", []) if re.fullmatch(ID, (x.get("id") or {}).get("videoId", ""))]
    elif not L:
        from . import brain
        if brain.claude_ready() is not True: raise Refused("I have no video about that in my list, and searching the web needs Claude Code on this computer. Paste me the links instead.", "not_ready")
        brain.spend(); r = brain.claude(f"Search the web for {count + 4} good public YouTube videos in English about: {store.clean(about)}. Prefer teachers who show their work; skip hype. Answer with one line per video: title and full https://www.youtube.com/watch?v= link. Only links your search really returned.", "web")
        L = [(i, "", "") for s in r["sources"] for i in VIDEO.findall(s["url"])]; from_ = "a web search"
    if not L: raise Refused("I found no video I could be sure of. Paste me the links instead.")
    r = add(L[:count], about if len(about) < 41 else ""); return {"say": f"From {from_}: " + told(r), **r}


@tool("video_first", "Start the first list of videos", G, "write", {"which": {"type": "string", "enum": ["list", "lit"]}}, hear=[r"(?:watch|start|run|add)(?: with)? (?:the |my )?first (?:list|videos|video list)", r"(?:watch|start|add) (?:the |my )?(?:video list|list of videos)"])
def video_first(ctx, which="list"):
    n = 0; tot = {"new": 0, "had": 0, "gone": 0}; G_ = {}
    for v in book()["videos"] if which != "lit" else [{**v, "channel": "", "subject": "LIT"} for v in book("videos.json")["videos"]]: G_.setdefault(v["subject"], []).append((v["id"], v["title"], v["channel"]))
    for s, L in G_.items(): r = add(L, s, rank=1, source="first list"); tot = {k: tot[k] + r[k] for k in tot}
    return {"say": told(tot), **tot}


@tool("video_left", "How many videos are left", G, hear=[r"how many videos?(?: are| do we have| is)?(?: still)?(?: left| waiting| done| watched)?\b", r"how (?:far|are|is|do)\b.{0,25}\bvideos?(?: doing| going| coming(?: along)?)?\??$"])
def video_left(ctx):
    t = tell(); say = f"{t['left']} left, {t['done']} done." + (f" {t['library']} of them from the open library, no limit there." if t["library"] else "") + (f" About {t['days']} day{'s' * (t['days'] != 1)}{', a guess until the first ones are done' if t['guess'] else ''}." if t["days"] else "") + f" {t['line']}"
    return {"say": say + (f" {t['unwritten']} notes wait for an Obsidian vault on this computer." if t["unwritten"] and not t["vault"] else ""), **t}


@tool("video_said", "What the videos say about something", G, params={"about": T(300)}, need=["about"], hear=[r"what (?:did|do|does) (?:the |my |those |all )?videos? (?:say|tell|teach|agree)(?: me| us)?(?: on)?(?: about)? (?P<about>.+)"])
def video_said(ctx, about):
    w = {x[:-1] if len(x) > 4 and x.endswith("s") else x for x in re.findall(r"\w{3,}", about.lower())} - {"the", "and", "for", "with", "how", "about", "what"}; D = [v for v in rows("done")]; hit = []
    for v in D:
        base = f"{v['title']} {v['subject']} {' '.join(v['a']['tags'])}".lower()
        for proof, p in [(1, p) for p in v["a"]["points"]] + [(0, p) for p in v["a"]["unproven"]]:
            t = p["text"].lower(); n = sum(x in t for x in w)
            if n: hit.append((n * 2 + sum(x in base for x in w), proof, v, p))
    lib = library.said(notes.vault(), about); more = ("\nFrom the open library:\n" + "\n".join(f"{x['text']} ({x['title'][:60]})" for x in lib[:3])) if lib else ""
    if not hit and lib: return {"say": f"{len(lib)} library video{'s' * (len(lib) != 1)} on that. Strangers' claims, not proof.{more[more.index(':') + 1:]}", "rows": [], "library": lib}
    if not hit: return {"say": f"None of the {len(D)} watched videos says anything about that." if D else "No video is watched yet.", "rows": []}
    hit.sort(key=lambda h: (-h[0], -h[1])); out, n = [], {}
    for s, proof, v, p in hit:
        if n.get(v["vid"], 0) < 3 and len(out) < 8: n[v["vid"]] = n.get(v["vid"], 0) + 1; out.append({"text": p["text"], "at": p["at"], "title": v["title"], "channel": v["channel"], "url": f"https://youtu.be/{v['vid']}?t={notes.secs(p['at']) or 0}", "note": v["note"], "claimed": not proof})
    return {"say": f"{len(n)} video{'s' * (len(n) != 1)} on that. Strangers' claims, not proof.\n" + "\n".join(f"{r['text']} ({r['title'][:60]}, {r['at'] or 'no time'}{', said without proof' if r['claimed'] else ''})" for r in out[:5]) + more, "rows": out, "library": lib}


@tool("video_pause", "Pause the videos, or go on", G, "write", {"on": {"type": "boolean"}}, hear=[r"(?:pause|stop)(?: watching)?(?: the| all)? videos?\b"])
def video_pause(ctx, on=True):
    store.meta("video.pause", True if on else None)
    if not on: hold(); _wake.set()
    return {"say": "The videos are paused. What Google already watches is picked up later." if on else "The videos go on."}
@tool("video_go", "Go on with the videos", G, "write", hear=[r"(?:go on|carry on|continue|resume)(?: with| watching)?(?: the)? videos?\b", r"keep watching(?: the)? videos?"])
def video_go(ctx): return video_pause(ctx, False)


@tool("video_drop", "Take a video out of the queue", G, "write", {"id": T(80)}, need=["id"])
def video_drop(ctx, id):
    v = store.get(id)
    if not v or v["kind"] != "video" or v["status"] in ("done", "there"): raise Refused("That one is not in the queue.", "bad_input")
    store.purge(id)
    return {"say": "Taken out."}
@tool("video_retry", "Try the videos that did not work again", G, "write", hear=[r"(?:try|retry)(?: the)? (?:failed |broken )?videos?(?: again)?"])
def video_retry(ctx):
    L = rows("failed"); [put(v, status="waiting", tries=0, bad=[], next=0, why="") for v in L]; _wake.set(); return {"say": f"{len(L)} video{'s' * (len(L) != 1)} back in the queue."}


@tool("video_key", "Keep your free Google key on this computer", G, "write", {"key": T(300)}, need=["key"])
def video_key(ctx, key):
    if ctx.get("mission"): raise Refused("Only you can put in the key, on the Videos page.", "denied")          # a mission would write it down
    k = "".join(key.split())
    if not re.fullmatch(r"[\w.\-]{20,250}", k): raise Refused("That does not look like a Google key.", "bad_input")
    try: google("/models?pageSize=1", k=k)
    except Limit: pass
    except BadKey as e:
        if not re.search("verif", str(e), re.I): raise Refused("Google says that key is not right. A brand-new key needs a minute; then paste it again.", "bad_input") from None
    except Wrong: raise Refused("Google says that key is not right. Copy the whole key and paste it again.", "bad_input") from None
    except (OSError, ValueError): raise Refused("I could not reach Google to check the key. Is the internet on?") from None
    vault.put("gemini", {"key": k}); _key[:] = [time.time(), k]; hold(); store.meta("video.data.no", None); _wake.set(); n = len(gemini(rows("waiting")))
    return {"say": f"The key works and is kept in this computer's own safe place. {f'{n} videos start now.' if n else 'Now give me videos, or start the first list.'}"}
@tool("video_key_forget", "Remove your Google key from this computer", G, "write", hear=[r"(?:forget|remove|delete) (?:my |the )?google key"])
def video_key_forget(ctx): vault.drop("gemini"); _key[:] = [time.time(), None]; return {"say": "The key is gone from this computer."}


@tool("video_screen", "Everything the Videos page shows", G)
def video_screen(ctx):
    V = rows(); f = lambda v: {k: v.get(k) for k in ("id", "vid", "title", "channel", "subject", "status", "why", "note", "gear")} | {"length": notes.clock(v["a"]["length"]) if v.get("a") and v["a"]["length"] else ""}; r = notes.vault(); had = {v["vid"] for v in V}
    return {"say": "", **tell(), "watching": [f(v) for v in order([v for v in V if v["status"] == "watching"])], "waiting": [f(v) for v in order([v for v in V if v["status"] == "waiting"])[:60]], "failed_rows": [f(v) for v in V if v["status"] == "failed"][:60], "done_rows": [f(v) for v in sorted((v for v in V if v["status"] in ("done", "there")), key=lambda v: -(v.get("ended") or v["at"]))[:60]],
            "folder": str(r) if r else "", "first": sum(v["id"] not in had for v in book()["videos"]), "lit": sum(v["id"] not in had for v in book("videos.json")["videos"]), "first_all": len(book()["videos"]), "can_keep": vault.usable()}
