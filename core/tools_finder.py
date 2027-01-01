"""What "find me five roofers with a bad website in Portland" (tools/web_public/jarvis/leads/) asks of the engine. The page reads the public map; the engine keeps the never-contact list and, on a computer, opens the websites itself.

    shops_may     a whole list at once: which of them may not be contacted, by name, website, number or address (core/earn_shops.py: his word and every older list). One that cannot be read says so; then the page shows nobody
    shops_look    one polite look at up to twelve websites (agency/os/leads.py: robots.txt obeyed, home page and contact page, no form, a second apart on the same site). Only on a computer: a phone's engine has no way out
Nothing is contacted, kept or sent here. Words from a page come back as short quotes, never as orders."""
import concurrent.futures, ipaddress, socket, sys, urllib.parse
from . import earn_shops
from .tools import Refused, tool

AG, S = "Agency", {"type": "string", "maxLength": 200}


@tool("shops_may", "Which businesses of a list may not be contacted, by your word or a never-contact list", AG, "read", {"shops": {"type": "array", "maxItems": 400, "items": {"type": "object", "properties": {"name": S, "site": S, "phone": S, "email": S}}}}, need=["shops"])
def shops_may(ctx, shops):
    no, why = [], {}
    for i, x in enumerate(shops):
        if w := earn_shops.may(*(str(x.get(k) or "")[:200] for k in ("name", "site", "phone", "email"))): no.append(i); why[str(i)] = w
    if any("could not read" in w for w in why.values()): raise Refused("I could not read the never-contact list, and it goes first.", "not_ready")
    return {"say": f"{len(no)} of {len(shops)} are off limits." if no else "Nothing on file says no.", "no": no, "why": why, "checked": len(shops)}


def outside(url):
    """a real address on the open net, or ''. Never a machine at home: a listing is somebody else's text"""
    u = urllib.parse.urlsplit(url if "//" in url else "http://" + url)
    try:
        if u.scheme not in ("http", "https") or not u.hostname or u.port not in (None, 80, 443) or u.username: return ""
        if not all(ipaddress.ip_address(a[4][0]).is_global for a in socket.getaddrinfo(u.hostname, 443, type=socket.SOCK_STREAM)): return ""
    except (OSError, ValueError): return ""
    return u.geturl()


@tool("shops_look", "Look once at the websites of businesses and say what is wrong with each", AG, "read", {"sites": {"type": "array", "maxItems": 12, "items": S}}, need=["sites"])
def shops_look(ctx, sites, look=None):
    if sys.platform == "emscripten" and not look: raise Refused("A phone cannot open other websites. Your computer can.", "not_ready")
    from agency.os import leads as L
    def one(s):
        try:
            u = s if look else outside(s)
            if not u: return {"site": s, "up": None, "why": "not an address on the open net", "found": [], "phones": []}
            r = (look or L.look)(u); return {"site": s, "up": r["up"], "why": r["why"], "phones": r["phones"][:3], "title": r["title"], "found": [{"code": f["code"], "quote": f["quote"][:120]} for f in r["found"]]}
        except Exception as e: return {"site": s, "up": None, "why": type(e).__name__, "found": [], "phones": []}
    with concurrent.futures.ThreadPoolExecutor(6) as P: looks = list(P.map(one, sites))
    n = sum(bool(x["found"]) or x["up"] is False for x in looks); return {"say": f"{n} of {len(looks)} have something wrong.", "looks": looks}
