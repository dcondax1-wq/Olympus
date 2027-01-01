"""One public page, read once, for a question he asked: plain GET under an honest name, no login, no cookies, never an address inside his home network, and a robot check is a stop, not a puzzle.
What a page says is somebody else's words: shown, counted, compared, never obeyed."""
import hashlib, html, ipaddress, re, socket, threading, time, urllib.error, urllib.parse, urllib.request
from . import store
from .tools import Refused
AGENT, MAX = "olympus-core (a person asked for this page)", 3_000_000
WALL = re.compile(r"are you a robot|verify (?:that )?you are (?:a )?human|checking your browser|unusual traffic|enable javascript and cookies|access denied|attention required", re.I)


def url_of(s):
    """an address in his words -> https://..., or "" """
    m = re.search(r"(?:https?://)?(?:[a-z0-9-]+\.)+[a-z]{2,}(?::\d+)?(?:/[^\s<>\"']*)?(?:\?[^\s<>\"']*)?", str(s or ""), re.I); u = m[0].rstrip(".,;:!)") if m else ""; return u if not u or "://" in u else "https://" + u
def host(u): return re.sub(r"^www\.", "", (urllib.parse.urlsplit(u).hostname or "").lower())
NAMES = {"en.wikipedia.org": "Wikipedia", "api.wikimedia.org": "Wikipedia", "api.frankfurter.dev": "The page with the exchange rates", "api.dictionaryapi.dev": "The dictionary", "api.coinbase.com": "Coinbase", "api.open-meteo.com": "The weather service", "nominatim.openstreetmap.org": "The map", "hn.algolia.com": "Hacker News"}
def called(u): return NAMES.get(host(u)) or host(u)                                    # what he hears: a name, not a server
def public(u):
    """raises when the address is not a public web page"""
    if store.meta("offline"): raise Refused("You are working offline, so I open no page. Say go online again.", "stopped")
    p = urllib.parse.urlsplit(u)
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.port not in (None, 80, 443): raise Refused(f"{u[:80]} is not a public web address.", "bad_input")
    try: outside(p.hostname)
    except OSError: pass                                # behind a proxy or offline: the request itself says so
    return u
def outside(host, port=None):
    """the addresses of this name, all of them out on the internet"""
    ips = list(dict.fromkeys(i[4][0] for i in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)))
    if any(not ipaddress.ip_address(i.split("%")[0]).is_global for i in ips): raise Refused(f"{host} is inside a private network. I only read public pages.", "denied")
    return ips
def dial(to, timeout=None, source=None):
    """a line to the very address that was looked at: a name that answers differently the second time gains nothing. The page still gets its own name, and so does the lock (TLS)"""
    bad = None
    for ip in outside(*to):
        try: return socket.create_connection((ip, to[1]), timeout, source)
        except OSError as e: bad = e
    raise bad or OSError("no address")
def opener():
    """what opens every page he or an AI names: each step of a redirect is looked at again, and dialled where it was looked at. Through a proxy the proxy finds the page"""
    import http.client as H
    def near(kind):
        class Line(kind):
            def __init__(self, *a, **k): super().__init__(*a, **k); self._create_connection = dial
        return Line
    class Plain(urllib.request.HTTPHandler):
        def http_open(self, r): return self.do_open(H.HTTPConnection if r.has_proxy() else near(H.HTTPConnection), r)
    class Locked(urllib.request.HTTPSHandler):
        def https_open(self, r): return self.do_open(H.HTTPSConnection if r.has_proxy() or r._tunnel_host else near(H.HTTPSConnection), r, context=self._context)
    return urllib.request.build_opener(_Go, Plain, Locked)
class _Go(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, new): public(new); return super().redirect_request(req, fp, code, msg, headers, new)


OPEN = {"api.open-meteo.com", "nominatim.openstreetmap.org", "api.frankfurter.dev", "en.wikipedia.org", "api.wikimedia.org", "api.dictionaryapi.dev", "hn.algolia.com", "api.coinbase.com"}             # free, no key, and they let a phone's page read them
seen = threading.local()                                                        # the last address each thread asked, and when: an answer in an odd shape is the source's fault, and core/tools.py says so in words
def get(u, wait=20):
    """-> {url, status, type, body, modified, at}. A dead page is an answer (status), a dead line is a Refused"""
    from . import brain
    seen.last = (u, time.time())
    if brain.phone and host(u) not in OPEN: raise Refused("Your phone's browser does not let me open other sites. On the computer I can.", "not_ready")
    if not brain.phone: public(u)
    elif store.meta("offline"): raise Refused("You are working offline, so I open no page. Say go online again.", "stopped")
    r = urllib.request.Request(u, headers={"User-Agent": AGENT, "Accept": "text/html,application/xhtml+xml,image/*;q=0.8,*/*;q=0.5"})
    try:
        with (urllib.request.urlopen if brain.phone else opener().open)(r, timeout=wait) as f: return {"url": f.geturl(), "status": f.status, "type": f.headers.get_content_type(), "body": f.read(MAX), "modified": f.headers.get("Last-Modified", ""), "at": time.time()}
    except urllib.error.HTTPError as e: return {"url": u, "status": e.code, "type": "", "body": b"", "modified": "", "at": time.time()}
    except (OSError, ValueError) as e: raise Refused(f"{called(u)} did not answer" + (" in time." if isinstance(e, TimeoutError) or "timed out" in str(e) else ". The internet may be away; try again in a minute." if brain.phone else "."), "no_connection") from None


# A page may be built to choke its reader: thousands of tags that never close. So a tag ends before the next "<", and a pair is looked for only as far as its last closing tag: the time grows with the page, not with its square
plain = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^<>]+>", " ", s))).strip()
def upto(s, tags):
    """the page up to the last closing one of these tags, and what comes after"""
    e = max((m.end() for m in re.finditer(rf"(?i)</(?:{tags})>", s)), default=0); return s[:e], s[e:]
def pairs(s, tags, inside=r"[^<>]*"): return re.findall(rf"(?is)<(?:{tags})\b{inside}>(.*?)</(?:{tags})>", upto(s, tags)[0])
def without(s, tags):
    for t in tags.split("|"): a, b = upto(s, t); s = re.sub(rf"(?is)<{t}\b.*?</{t}>", " ", a) + b
    return s
DATE = r"(?:20\d\d-[01]\d-[0-3]\d)"
MONTHS = "January February March April May June July August September October November December".split()
def day(s):
    """the first full date in a text -> 2026-12-30, or "" """
    if m := re.search(DATE, s or ""): return m[0]
    m = re.search(rf"\b({'|'.join(x[:3] for x in MONTHS)})[a-z]*\.? (\d{{1,2}})(?:st|nd|rd|th)?,? (20\d\d)", s or "", re.I); return f"{m[3]}-{[x[:3].lower() for x in MONTHS].index(m[1].lower()) + 1:02d}-{int(m[2]):02d}" if m else ""


def read(u, wait=20):
    """a page as facts: title, description, picture, headings, links, buttons, prices, dates, its own words without menu and footer"""
    r = get(u, wait); s = r["body"].decode("utf-8", "replace") if "html" in r["type"] or not r["type"] else ""; a, c, b = s.rpartition("-->"); s = re.sub(r"(?s)<!--.*?-->", " ", a + c) + b; out = {**{k: r[k] for k in ("url", "status", "type", "at")}, "ok": r["status"] < 400}
    meta = {}
    for t in re.findall(r"(?is)<meta\b[^<>]*>", s):
        k = re.search(r"""(?is)\b(?:property|name|itemprop)\s*=\s*["']([^"']+)["']""", t); v = re.search(r"""(?is)\bcontent\s*=\s*(?:"([^"]*)"|'([^']*)')""", t)
        if k and v: meta.setdefault(k[1].lower(), html.unescape(v[1] if v[1] is not None else v[2]).strip())
    title = plain((pairs(s, "title") or [""])[0]); body = without(s, "script|style|noscript|svg|template"); main = without(body, "nav|footer|header|aside|form"); mh, tail = upto(main, "h[1-5]"); mh += re.split(r"(?i)<h[1-5]\b", tail)[0]; full = urllib.parse.urljoin
    if WALL.search(f"{title} {plain(body)[:400]}") and len(plain(body)) < 3000: raise Refused(f"{host(u)} shows a robot check. I stop there; open it yourself.", "denied")
    pub = next((day(meta[k]) for k in ("article:published_time", "datepublished", "date", "dc.date", "publish_date", "parsely-pub-date") if day(meta.get(k, ""))), "") or day((re.search(r'(?i)"datePublished"\s*:\s*"([^"]+)"', s) or [0, ""])[1])
    mod = next((day(meta[k]) for k in ("article:modified_time", "datemodified", "last-modified") if day(meta.get(k, ""))), "") or day((re.search(r'(?i)"dateModified"\s*:\s*"([^"]+)"', s) or [0, ""])[1]); blocks = [t for x in pairs(main, "p|li|h[1-6]|td|th|blockquote|dd|dt|figcaption") if len(t := plain(x)) > 1]; text = "\n".join(dict.fromkeys(blocks)) or plain(main)
    return {**out, "title": meta.get("og:title") or title, "tab": title, "about": meta.get("og:description") or meta.get("description", ""), "image": full(r["url"], meta["og:image"]) if meta.get("og:image") else "", "h": [plain(x) for x in pairs(main, "h[1-3]")][:40], "site": meta.get("og:site_name", ""), "published": pub, "modified": mod,
            "links": [(full(r["url"], html.unescape(h)), plain(t)) for h, t in re.findall(r"""(?is)<a\b[^<>]*?href=["']([^"'#]+)["'][^<>]*>(.*?)</a>""", upto(body, "a")[0])][:400], "buttons": list(dict.fromkeys(b for x in pairs(body, "button|a") if (b := plain(x)) and len(b) < 40 and ACT.match(b)))[:12],
            "prices": list(dict.fromkeys(re.findall(r"\$\s?\d[\d,]*(?:\.\d\d)?(?:\s?(?:/|per|a)\s?(?:month|mo|year|yr|user|seat|week|hour|hr|page))?", plain(main))))[:12], "text": text[:60000], "parts": [(plain(h), plain(b)[:1500]) for h, b in re.findall(r"(?is)<h[1-5]\b[^<>]*>(.*?)</h[1-5]>(.*?)(?=<h[1-5]\b|\Z)", mh)][:80], "print": hashlib.sha256("\n".join(re.sub(r"\W+", " ", b.lower()).strip() for b in dict.fromkeys(blocks)).encode()).hexdigest()[:16]}
ACT = re.compile(r"(?:get|start|book|call|contact|request|try|buy|order|sign|schedule|see|join|download|talk|learn|claim|free|ask|find|shop|apply)\b", re.I)
