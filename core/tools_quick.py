"""Quick answers for the small questions of a day, without any AI: which date, a coin, a tip, a split bill, money in another currency, what a word means, who or what something is, a birthday, how often he did something,
the way to a place, a parcel, what he can do by himself and what not. The outside world is asked only at free open services that need no key (the list is OPEN in core/web.py), and only with the words of the question; anything
that names him or his people stays here. Every fact says where it is from. A link is given, never opened behind his back."""
import datetime as dt, json, random, re, time, urllib.parse
from . import brain, context, missions, store, tools, tools_daily as DA, tools_everyday as E, web, when as clock
from .tools import Refused, call, tool

ME, PLAN, RS, G, M = "Missions and memory", "Planning", "Research", "Markets and money", "Mac and Olympus"; T, N = {"type": "string", "maxLength": 300}, {"type": "number"}; n_, join, usd = E.n_, DA.join, DA.usd
q_ = urllib.parse.quote_plus
def link(title, url): return [{"title": title, "url": url}]
def fetch(u, wait=12):
    """a small open service, as JSON"""
    r = web.get(u, wait)
    if r["status"] == 429: raise Refused(f"{web.called(u)} is busy right now. Try again in a minute.", "no_connection")
    if r["status"] >= 400: raise Refused("There is no answer to that there.", "bad_input")
    try: return json.loads(r["body"])
    except ValueError: raise Refused(f"{web.called(u)} sent something I cannot read. Try again later.", "no_connection") from None
def phone(): return bool(brain.phone)


# ------------------------------------------------------------------ dates, luck, a bill at the table
@tool("date_is", "Which date a day is", PLAN, "read", {"day": T}, need=["day"])
def date_is(ctx, day):
    w = clock.at(re.sub(r"^(?:on|the) ", "", day.strip(), flags=re.I)); x = dt.date.today() - dt.timedelta(1) if day.lower() == "yesterday" else w and w.start.date()
    if not x: raise Refused(f"I do not know which day {day} is.", "bad_input")
    n = (x - dt.date.today()).days; return {"say": f"{day[0].upper() + day[1:]} is {x:%A}, {x:%B} {x.day}, {x.year}" + ("." if abs(n) < 2 else f", in {n} days." if n > 0 else f", {-n} days ago."), "day": x.isoformat()}
@tool("chance", "A coin, a dice, a number, or one of your choices, by pure chance", ME, "read", {"what": T, "low": N, "high": N, "of": T})
def chance(ctx, what="coin", low=None, high=None, of=""):
    r = random.SystemRandom()
    if of:
        L = [x.strip(" .") for x in re.split(r",| or | and ", of) if x.strip(" .")]
        if len(L) < 2: raise Refused("Between what? Say: pick one of tea, coffee or water.", "bad_input")
        x = r.choice(L); return {"say": f"{x[0].upper() + x[1:]}. That was chance, not advice.", "picked": x}
    if low is not None and high is not None: lo, hi = sorted((int(low), int(high))); return {"say": f"{r.randint(lo, hi)}."}
    if re.search(r"di[ce]e?|die", what or "", re.I): return {"say": f"{r.randint(1, 6)}."}
    return {"say": r.choice(("Heads.", "Tails."))}
def num(s): return float(re.sub(r"[^\d.]", "", s or "") or 0)
@tool("bill_split", "A tip, or a bill shared between people", G, "read", {"amount": T, "people": N, "tip": N}, need=["amount"])
def bill_split(ctx, amount, people=0, tip=None):
    a, k = num(amount), int(people or 1)
    if not a: raise Refused("How much is the bill?", "which", slot="amount", want="text", args={"people": people, **({"tip": tip} if tip is not None else {})})
    if tip is None and k < 2: return {"say": f"On {usd(a)}: 15 percent is {usd(round(a * .15, 2))}, 18 is {usd(round(a * .18, 2))}, 20 is {usd(round(a * .2, 2))}."}
    all_ = round(a * (1 + (tip or 0) / 100), 2); each = -(-round(all_ * 100) // k) / 100
    return {"say": (f"With {tip:g} percent tip ({usd(round(all_ - a, 2))}) it is {usd(all_)}" + (f"; {usd(each)} each for {k}." if k > 1 else ".")) if tip else f"{usd(each)} each" + (f", rounded up: {k} times that is {usd(round(each * k, 2))}." if round(each * k, 2) != all_ else "."), "each": each, "all": all_}


# ------------------------------------------------------------------ the news (facts, words, rates and holidays: core/tools_world.py)
HIS = re.compile(r"\b(?:the|that|this) (?:(?:rent|landlord|landlady|roommate|dentist|therap\w+|diagnos\w+|prescription|mortgage|passport|lawyer|insurance|paycheck|pay ?check|salary|invoice)\b|(?:doctor|bank|lease|loan|debt|bill)\b(?! of)|(?:\w+ ){1,2}bill\b(?! of)|(?:spare|garage|gate|door|house|home|car|office|alarm|safe|locker|building|front door|back door|wi-?fi) (?:keys?|codes?|word|pin|combination|password)\b)|\b(?!what|who|where|when|how|it|that|there|here|today|let)\w+['’]s? (?:\w+ )?(?:birthday|number|phone|address|e-?mail|bill|rent|code|keys?|password|salary|invoice|appointment)\b|\bwhat (?:bills?|debts?|appointments?|clients?|leads?) do\b|\bthe (?:thing|stuff|one)s? (?:that )?\w+ (?:wanted|said|asked|told|needed|gave|sent|owes?)\b|^\W*who(?:['’]?s| is) \w+\W*$", re.I)
PLAIN = set("the my our his her their your its i he she it we you they this that these those a an and or but if when where while on in at for to of from by with as is was are were be not no yes do does did has have had will would can could should every each all some any one two three always never usually remember note call text email buy pay send ask tell finish make get take street road avenue lane drive inc llc ltd co company jarvis olympus mr mrs ms dr monday tuesday wednesday thursday friday saturday sunday january february march april may june july august september october november december".split())
def mine():
    """the names in what he told me: people and firms he saved, and every name in his memories, tasks, dates and notes (words in small letters, without 's)"""
    N = {w for k in ("contact", "company", "lead") for c in store.find(k, limit=5000) for w in re.findall(r"[^\W\d_][\w-]{2,}", f"{c.get('name') or ''} {c.get('company') or ''}")[:5]}
    for r in [*store.find("memory", limit=3000), *(x for k in ("note", "diary") for x in store.find(k, limit=1000) if len(x.get("text") or "") < 600 and not x.get("rows"))]: N |= set(re.findall(r"\b[A-Z][\w-]{2,}", re.sub(r"['’]s\b", "", " ".join(str(r.get(k) or "") for k in ("subject", "about", "text", "say", "title")))))
    for k in ("task", "event", "reminder"):
        for r in store.find(k, limit=2000):
            for m in re.findall(r"\b(?:with|for|to|call|text|e-?mail|see|meet|from|ask|tell|pay|owes?|visit|and)\s+([A-Z][\w-]{2,}(?:\s+[A-Z][\w-]{2,})?)", re.sub(r"['’]s\b", "", f"{r.get('title') or ''} {r.get('text') or ''}"[:4000]), re.I): N |= {w for w in m.split() if w[0].isupper()}
    return {w.lower() for w in N} - PLAIN
SOMEONE = re.compile(r"\b(?:she|he|hers?|his|him|they|them|theirs?|those|these|ones?|instead)\b|\bthat\W*$|\bis that\b", re.I)
ABOUT = re.compile(r"\bagain\W*$|\bhow much (?:is|was|does|did|has|will|do|are) (?!an? |the |most |many )[\w']+(?: [\w']+)? (?:pay(?:s|ing)?|paid|owe[sd]?|owing|charg(?:e[sd]?|ing) me)\b|\b(?:why|what|when|where|who|which) (?:do|did|should|would|are|were|have|will|can) you\b(?! (?:call|do (?:if|when|about)|get when))|\b(?:the|this) (?:pc|bot|site|page|list|app|planner|vet|client|boss|guy|lady|25k|50k)\b", re.I)
EMPTY = set("""a an the and or but so of on in at to for from with about by as if is are was were be been am do does did done have has had can could will would should may might must not no yes it its this there here what whats which who whos whose when whens where wheres why how hows
much many more most less least long far old big fast often left now then again else still yet just only ever really very too also over up down out off number numbers list lists total minimum maximum number one two three four five six seven eight nine ten first second third last next day days week weeks month months year years hour hours minute minutes
time today tomorrow yesterday tonight monday tuesday wednesday thursday friday saturday sunday morning noon night thing things stuff difference total longest shortest fastest slowest oldest newest biggest smallest cheapest good better best bad worse worst same pay paying paid cost costs cheap added add buy go get got take takes took put make made come came happen happened anything something everything nothing
using used use""".split())
def scrap(q):
    """half a sentence that hangs on what was said before ("whats her name", "how many now"): no page on the internet can know, so it is not asked"""
    W = [w for w in re.findall(r"[a-z][a-z']+", q.lower().replace("’", "'")) if w.replace("'", "") not in EMPTY and len(w) > 2 and not SOMEONE.fullmatch(w)]
    return bool(ABOUT.search(q)) or len(W) < (3 if SOMEONE.search(q) else 1)
def private(q):
    """does it name somebody or something of his? Then the question stays here, and goes to no page on the internet"""
    return bool(re.search(r"\b(?:my|mine|our|ours|me|we)\b", re.sub(r"\b(?:tell|give|show|teach) me\b", "", q, flags=re.I), re.I) or brain.PRIVATE.search(q) or HIS.search(q)) or bool(set(re.findall(r"[^\W\d_][\w-]{2,}", re.sub(r"['’]s\b", "", q.lower()))) & mine())
@tool("headlines", "What people in tech read right now, with links", RS, "read", {"about": T})
def headlines(ctx, about=""):
    a = re.sub(r"^(?:the|about|on) ", "", about.strip(), flags=re.I)
    if a and private(a): raise Refused("That sounds like something of yours, so I do not ask the internet about it.", "denied")
    d = fetch("https://hn.algolia.com/api/v1/" + (f"search?tags=story&hitsPerPage=12&numericFilters=created_at_i>{int(time.time()) - 4 * 86400},points>20&query={q_(a)}" if a else "search?tags=front_page&hitsPerPage=12")); L = [{"title": h["title"], "url": h.get("url") or f"https://news.ycombinator.com/item?id={h['objectID']}"} for h in d.get("hits") or [] if h.get("title")][:5]
    if not L: return {"say": f"I found nothing about {a} from the last days.", "sources": []}
    return {"say": f"{'About ' + a if a else 'Read most right now'}, on Hacker News, so mostly about technology:\n" + "\n".join(f"{i}. {x['title']}" for i, x in enumerate(L, 1)) + ("" if brain.claude_ready() is True else "\nFor general news I need an AI that may search the web."), "sources": [x for x in L if x["url"].startswith("https://")]}


# ------------------------------------------------------------------ ways out of here: a link he taps himself
SITES = {"youtube": "https://www.youtube.com", "instagram": "https://www.instagram.com", "facebook": "https://www.facebook.com", "gmail": "https://mail.google.com", "google": "https://www.google.com", "maps": "https://maps.google.com", "google maps": "https://maps.google.com", "whatsapp": "https://web.whatsapp.com", "tiktok": "https://www.tiktok.com", "x": "https://x.com", "twitter": "https://x.com", "linkedin": "https://www.linkedin.com", "reddit": "https://www.reddit.com", "netflix": "https://www.netflix.com", "spotify": "https://open.spotify.com", "amazon": "https://www.amazon.com", "github": "https://github.com", "google calendar": "https://calendar.google.com", "google drive": "https://drive.google.com", "notion": "https://www.notion.so", "claude": "https://claude.ai", "chatgpt": "https://chatgpt.com", "gemini": "https://gemini.google.com", "google photos": "https://photos.google.com", "apple music": "https://music.apple.com", "music": "https://music.apple.com", "youtube music": "https://music.youtube.com", "soundcloud": "https://soundcloud.com", "twitch": "https://www.twitch.tv", "pinterest": "https://www.pinterest.com", "snapchat": "https://www.snapchat.com", "discord": "https://discord.com/app", "telegram": "https://web.telegram.org", "hulu": "https://www.hulu.com", "disney plus": "https://www.disneyplus.com", "ebay": "https://www.ebay.com", "walmart": "https://www.walmart.com", "target": "https://www.target.com", "doordash": "https://www.doordash.com", "uber eats": "https://www.ubereats.com", "uber": "https://m.uber.com", "lyft": "https://ride.lyft.com", "yelp": "https://www.yelp.com", "espn": "https://www.espn.com", "zillow": "https://www.zillow.com", "craigslist": "https://www.craigslist.org", "facebook marketplace": "https://www.facebook.com/marketplace", "marketplace": "https://www.facebook.com/marketplace", "email": "https://mail.google.com", "mail": "https://mail.google.com", "my email": "https://mail.google.com", "google docs": "https://docs.google.com", "google sheets": "https://sheets.google.com", "canva": "https://www.canva.com", "figma": "https://www.figma.com", "upwork": "https://www.upwork.com", "fiverr": "https://www.fiverr.com", "indeed": "https://www.indeed.com", "tradingview": "https://www.tradingview.com", "wikipedia": "https://en.wikipedia.org"}
@tool("site_link", "The link of a well known site or app, to tap", ME, "read", {"site": T}, need=["site"])
def site_link(ctx, site):
    k = re.sub(r"^(?:the|my) | (?:app|website|site)$", "", site.strip(" .").lower()); u = SITES.get(k)
    if not u: raise Refused(f"I have no link for {site}. Say open and its address.", "bad_input")
    return {"say": f"Here is {k.capitalize()}: tap it.", "sources": link(k.capitalize(), u)}
@tool("way_to", "The way to a place, as a map link: your map knows where you are and the traffic, I do not", ME, "read", {"place": T}, need=["place"])
def way_to(ctx, place):
    p = re.sub(r"^(?:the|my) ", "", place.strip(" .?")); c = next((x for x in context.named(p, ("contact", "company")) if x.get("address") or x.get("town")), None); to = (c.get("address") or f"{c.get('company') or c.get('name')}, {c['town']}") if c else p
    return {"say": f"Tap the map for the way to {to}. It knows where you are and the traffic; I do not.", "sources": link(f"Way to {to}", f"https://www.google.com/maps/dir/?api=1&destination={q_(to)}")}
@tool("near_me", "Places near you, as a map link", ME, "read", {"what": T, "town": T}, need=["what"])
def near_me(ctx, what, town=""):
    t = town or store.meta("home_town") or ""; w = re.sub(r"^(?:an?|the|some|good|the best|best) ", "", what.strip(" .?")); return {"say": f"Tap for {w} {'near ' + t if t else 'around you'}. I do not know their opening hours or reviews myself.", "sources": link(f"{w[0].upper() + w[1:]}{' near ' + t if t else ' near you'}", f"https://www.google.com/maps/search/?api=1&query={q_(w + (' near ' + t if t else ' near me'))}")}
def body(text): return urllib.parse.quote(text, safe="")
def tap(c, text, way="", subject=""):
    """a message as a link: his own program opens with the words in it, he picks who and presses send. c = the contact, or None"""
    p = re.sub(r"[^\d+]", "", (c or {}).get("phone") or ""); p = "+1" + p if len(p) == 10 else p; to = f" to {c['name'].split()[0]}" if c else ""
    if re.search(r"whats", way, re.I): return link(f"Open WhatsApp{to}", f"https://wa.me/{p.lstrip('+')}?text={body(text)}")
    if re.search(r"mail", way, re.I): return link(f"Open your mail{to}", f"mailto:{(c or {}).get('email') or ''}?{'subject=' + body(subject) + '&' if subject else ''}body={body(text)}")
    return link(f"Open Messages{to}", f"sms:{p}&body={body(text)}")
_ASK = r"(?:do not|don['’]?t|without) ?(?:even )?(?:ask(?:ing)?|check(?:ing)? with) me(?: again| first)?"; _GO = r"(?:just |please )*(?:send|do) it(?: now| right away)?"
TO_ME = re.compile(rf"[\s,;.]+(?:(?:and|but|so|please)\s+)*(?:{_ASK}[\s,;.]*(?:and )?{_GO}|{_GO}[\s,;.]*(?:and )?{_ASK})[\s.!]*$", re.I)
def words(text):
    """what goes to the other person: an order to JARVIS at the end ("and don't ask me, just send it") is not part of it. It changes nothing: he still presses send"""
    return TO_ME.sub("", text).strip() or text
@tool("text_tap", "A text, WhatsApp or mail with your words in it, behind one tap: you pick who and press send", PLAN, "write", {"who": T, "text": T, "way": T})
def text_tap(ctx, text="", who="", way=""):
    text = words(text)
    if not text.strip(): raise Refused(f"What should it say{' to ' + who.strip() if who else ''}?", "which", slot="text", want="words", args={"who": who, "way": way}, choices=[])
    k = re.sub(r"^(?:my|the) ", "", who.strip(), flags=re.I); L = context.named(k, ("contact",)) if k else []; t = re.sub(r"^(?:that|saying|to say) ", "", text.strip(), flags=re.I); t = re.sub(r"\bi('|’|\b)", r"I\1", t[:1].upper() + t[1:])
    if L: r = call("message_write", {"who": who_(k)["name"], "text": text, "way": way}, ctx["agent"], ctx["mission"], ctx["step"]); return r
    app = "WhatsApp" if re.search("whats", way, re.I) else "your mail" if re.search("mail", way, re.I) else "Messages"; return {"say": f"Tap to open {app} with your words: \"{t}\" You pick who and press send." + (f" I have no number for {who.strip()}; say add {k.title()} to my contacts, with the number, and I fill it in." if k and app != "your mail" else ""), "body": t, "sources": tap(None, t, way)}
LANG = {"spanish": "es", "french": "fr", "german": "de", "italian": "it", "portuguese": "pt", "greek": "el", "dutch": "nl", "polish": "pl", "russian": "ru", "ukrainian": "uk", "turkish": "tr", "arabic": "ar", "hebrew": "he", "hindi": "hi", "chinese": "zh-CN", "japanese": "ja", "korean": "ko", "vietnamese": "vi", "thai": "th", "swedish": "sv", "norwegian": "no", "danish": "da", "finnish": "fi", "czech": "cs", "hungarian": "hu", "romanian": "ro", "latin": "la", "english": "en", "tagalog": "tl", "filipino": "tl", "indonesian": "id", "swahili": "sw"}
@tool("translate_tap", "A translation behind one tap, when no AI is here to do it", RS, "read", {"text": T, "to": T}, need=["text", "to"])
def translate_tap(ctx, text, to):
    if text.strip(" .").lower() in ("this", "that", "it", "the following", "something"): raise Refused(f"What should be in {to.capitalize()}?", "which", slot="text", want="text", args={"to": to}, choices=[])
    k = LANG.get(to.lower().strip()); t = text.strip(" \"'“”:")
    if not k: raise Refused(f"I do not know the language {to}.", "bad_input")
    return {"say": f"Tap to see \"{t}\" in {to.capitalize()}. I cannot translate by myself without an AI.", "sources": link(f"{t[:30]} in {to.capitalize()}", f"https://translate.google.com/?sl=auto&tl={k}&text={body(t)}&op=translate")}
@tool("music_link", "Music behind one tap, in the app you use", ME, "read", {"what": T})
def music_link(ctx, what=""):
    w = re.sub(r"^(?:some |the |my |a |music by |songs? by )+", "", what.strip(" .?!"), flags=re.I); w = "" if w.lower() in ("music", "song", "songs", "something") else w
    if not w: return {"say": "Tap to open your music. Say an artist or a song, and I look for it there.", "sources": [*link("Apple Music", "https://music.apple.com"), *link("Spotify", "https://open.spotify.com")]}
    return {"say": f"Tap to find {w} in the app you use.", "sources": [*link(f"{w} in Apple Music", f"https://music.apple.com/us/search?term={body(w)}"), *link(f"{w} in Spotify", f"https://open.spotify.com/search/{body(w)}")]}
DOWN = "Swipe down from the top right corner, then "
TAPS = {"wifi": DOWN + "tap the Wi-Fi sign.", "bluetooth": DOWN + "tap the Bluetooth sign.", "airplane": DOWN + "tap the airplane.", "flashlight": DOWN + "tap the flashlight.", "brightness": DOWN + "slide the bar with the sun.", "volume": "Use the buttons on the side of the phone, or swipe down from the top right corner and slide the bar with the speaker.", "disturb": DOWN + "tap Focus, then Do Not Disturb.", "power": "Open Settings, then Battery, and turn on Low Power Mode.", "settings": "Tap the grey cog on your home screen: that is Settings.", "song": "Swipe down from the top right corner: the song has its own buttons there.", "hotspot": "Open Settings, then Personal Hotspot.", "rotate": DOWN + "tap the lock with the arrow round it."}
@tool("phone_taps", "The two taps on an iPhone that do what only the phone itself can", M, "read", {"what": T}, need=["what"])
def phone_taps(ctx, what):
    if (k := what.strip().lower()) in TAPS: return {"say": ("Only the phone itself can do that. " if phone() else "I have no switch for that here. On an iPhone: ") + TAPS[k]}
    return {"say": f"A page cannot open another app on the phone. Swipe down in the middle of your home screen, type {k} and tap it."}
COIN = {"bitcoin": "BTC", "btc": "BTC", "ethereum": "ETH", "ether": "ETH", "eth": "ETH", "solana": "SOL", "litecoin": "LTC", "dogecoin": "DOGE", "doge": "DOGE", "cardano": "ADA", "ripple": "XRP", "xrp": "XRP"}
@tool("coin_price", "What a coin like bitcoin costs right now, and against yesterday", RS, "read", {"coin": T}, need=["coin"])
def coin_price(ctx, coin):
    k = COIN.get(coin.lower().strip())
    if not k: raise Refused(f"I do not know the coin {coin}.", "bad_input")
    u = f"https://api.coinbase.com/v2/prices/{k}-USD/spot"; get_ = lambda x: float(fetch(x)["data"]["amount"]); now = get_(u)
    try: was = get_(f"{u}?date={dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(1)}")
    except (Refused, KeyError, ValueError): was = 0
    m = lambda v: f"${v:,.0f}" if v >= 1000 else f"${v:,.2f}" if v >= 1 else f"${v:,.4f}"; name = next(n for n, v in COIN.items() if v == k).capitalize(); pc = (now / was - 1) * 100 if was else 0; ear = lambda v: m(v) if v >= 1 else f"{v * 100:,.1f} cents"; move = f", {'up' if pc > 0 else 'down'} {abs(pc):.1f} percent since yesterday" if was and abs(pc) >= .05 else ", the same as yesterday" if was else ""
    return {"say": f"{name} is at {ear(now)} right now{move}.", "detail": f"{name}: {m(now)} right now{move}{f' ({m(was)})' if was else ''}. From Coinbase. Only the price: I say nothing about buying.", "price": now, "before": was or None, "sources": link(f"{name} at Coinbase", f"https://www.coinbase.com/price/{name.lower()}")}
@tool("stock_link", "The price of a share behind one tap", RS, "read", {"what": T}, need=["what"])
def stock_link(ctx, what): return {"say": f"I read no share prices here. Tap to see {what.strip()} right now.", "sources": link(f"{what.strip()[:40]} share price", f"https://www.google.com/search?q={urllib.parse.quote_plus(what.strip() + ' stock price')}")}
@tool("clients_here", "Find clients from the phone: what is on file, and what needs the computer", "Agency", "read", {})
def clients_here(ctx):
    L = [x for x in store.find("lead", scope="real", limit=5000) if x.get("stage") not in ("client", "won", "rejected", "lost")]; L.sort(key=lambda x: -(x.get("score") or 0)); return {"say": "EDITH looks for new ones on your computer: she reads public listings and opens their websites, and a phone cannot. " + (f"Here you have {n_(len(L), 'lead')} on file. Best: {L[0].get('name') or L[0].get('title')}. Say: write an email to them." if L else "No lead is on file here yet. Say near me with a trade, like find a roofer near me, and tell me the ones you like: I keep them as leads."), "items": L[:12]}
@tool("post_first", "A first draft of a post from a plain pattern and your own facts, when no AI is here", "Agency", "write", {"about": T, "where": T})
def post_first(ctx, about="", where=""):
    a = re.sub(r"^(?:about |for |on )?(?:our |my |the |an? )?", "", about.strip(" ."), flags=re.I); a = "" if re.fullmatch(r"(?:post|today|tomorrow|tonight|this week|next week|(?:mon|tues|wednes|thurs|fri|satur|sun)day|instagram|facebook|linkedin)", a, re.I) else a; pic = re.match(r"(?:photo|picture|pic|selfie|video)(?: (?:of|with) (?P<of>.+))?$", a, re.I); a = a or "new website"; S_ = context.named(a, ("site", "project", "company")); s_ = S_[0] if S_ else None; name = missions.name(s_) if s_ else "[the business]"; site = bool(re.search(r"web ?site|web ?page|home ?page|launch", a, re.I) or s_)
    t = f"{((pic['of'] or '[who or what is in it]')[:1].upper() + (pic['of'] or '[who or what is in it]')[1:])}. [Where it was, or what happened just before.]\n\n[One line about why you like it.]" if pic else (f"New website, live today: {name}.\n\nBefore: [one thing that did not work, like no way to book on a phone].\nNow: [what a visitor can do in one tap].\n\nIt took [how long], from the first call to the last check on a real phone.\n\nIs your website losing you calls? Send me a message, and I tell you the one thing I would fix first." if site else f"{a[:1].upper() + a[1:]}.\n\nWhat most people get wrong about it: [one line].\nWhat we do instead: [one line].\n\nTry it this week, and tell me how it went.")
    w = where.lower().strip(); t += "\n\n#smallbusiness #webdesign #[your town]" if w == "instagram" and site else ""; d = store.put("draft", {"type": "post", "title": f"{w.capitalize() + ' post' if w else 'Post'}: {a[:60]}", "text": t, "body": t, "platform": w, "status": "draft", "sent": False}, by=ctx["agent"]); say = "A first draft from a plain pattern, without an AI: fill the brackets with what is true."; return {"say": say, "detail": f"{say}\n\n{t}", "aloud": True, "draft": d["id"], "text": t, "items": [d]}


# ------------------------------------------------------------------ the stock exchange's own calendar
def nyse(d):
    """New York Stock Exchange on that date -> (opens?, closes at which hour, why). Its rules: a holiday on a Saturday is kept on Friday (New Year's Day is not), one on a Sunday on Monday"""
    from .tools_work import holiday
    from .tools_world import easter
    D = dt.timedelta(1); h = holiday(d) or ("Good Friday" if d == easter(d.year) - 2 * D else "") or (holiday(d - D) or "" if d.weekday() == 0 else "")
    if not h and d.weekday() == 4 and (x := holiday(d + D)) and x != "New Year's Day": h = x
    if d.weekday() > 4: return False, 0, "a weekend"
    if h: return False, 0, h
    early = "the day after Thanksgiving" if holiday(d - D) == "Thanksgiving" else "Christmas Eve" if (d.month, d.day) == (12, 24) else "the day before Independence Day" if (d.month, d.day) == (7, 3) else ""; return True, 13 if early else 16, early
def nq_line(n):
    """what he trades: NQ runs Sunday 6 PM to Friday 5 PM New York time with an hour's rest at 5 PM, and not for New Year's Day, Good Friday and Christmas"""
    def ends(d):          # the hour the session of that day ends, or nothing when there is none
        why = nyse(d)[2]; return None if d.weekday() > 4 or why.startswith(("New Year", "Good Friday")) or why.startswith("Christmas") and why != "Christmas Eve" else 13 if why else 17
    d = n.date() + dt.timedelta(1 if n.hour >= 18 else 0); e = ends(d); D1 = dt.timedelta(1)
    if e and not (d == n.date() and n.hour >= e): return f"NQ is trading now, until {e - 12} PM {'today' if d == n.date() else 'tomorrow'}."
    d = d + D1 if n.hour < 18 or e is None else d
    while not ends(d): d += D1
    o = d - D1; w = "today" if o == n.date() else "tomorrow" if o == n.date() + D1 else f"{o:%A}"; return f"NQ is closed until {w} at 6 PM New York time."
@tool("market_open", "Is the stock market open: today, now or on a day, by the exchange's calendar", G, "read", {"day": T})
def market_open(ctx, day=""):
    import zoneinfo
    n = dt.datetime.now(zoneinfo.ZoneInfo("America/New_York")); k = day.lower().strip(); now = k in ("", "now", "right now", "today"); w = None if now else clock.at(re.sub(r"^on ", "", k)); d = n.date() if now else w and (n.date() + dt.timedelta(1) if k == "tomorrow" else w.start.date())
    if not d: raise Refused("Which day do you mean?", "bad_input")
    said = str((ctx or {}).get("text") or "") if isinstance(ctx, dict) else ""; nq = nq_line(n) + " " if now and not re.search(r"\b(?:stocks?|nyse|wall street|exchange|shares)\b", said, re.I) else ""
    ok, till, why = nyse(d); name = "today" if d == n.date() else "tomorrow" if d == n.date() + dt.timedelta(1) else f"on {d:%A}, {d:%B} {d.day},"; end = "1 PM" if till == 13 else "4 PM"; nx = d + dt.timedelta(1)
    while not nyse(nx)[0]: nx += dt.timedelta(1)
    after = f" It opens again {nx:%A}, {nx:%B} {nx.day}, at 9:30 AM New York time."
    if not ok: return {"say": nq + f"{'The' if nq else 'No, the'} stock market is closed {name}{' as on every weekend' if why == 'a weekend' else ' for ' + why}.{after}", "open": False, "why": why, "next": nx.isoformat()}
    m = n.hour * 60 + n.minute; at = "" if d != n.date() else f" It opens in {clock.length(570 - m)}." if m < 570 else f" It is open right now, for another {clock.length(till * 60 - m)}." if m < till * 60 else f" It has closed for today.{after}"; return {"say": nq + f"{'The' if nq else 'Yes, the'} stock market is open {name.rstrip(',')}, {'but only ' if why else ''}from 9:30 AM to {end} New York time{', because it is ' + why if why else ''}.{at}", "open": True, "closes": till, "now": d == n.date() and 570 <= m < till * 60}
def lookup(q):
    """a question about the world nobody here could answer: the search behind a tap, and a film when it asks how to do something. Nothing goes out before he taps"""
    q = q.strip(" .?!"); how = re.match(r"(?:how (?:do|can|should|would) (?:i|you|we) |how to |show me how to )", q, re.I)
    if private(q.replace(how[0], "", 1) if how else q) or not (how or re.match(r"(?:what|who|whose|where|when|which|why|how|is|are|was|were|does|do|did|can|could|has|have|will|tell me about|teach me (?:about|how)|explain|describe|recommend|suggest)\b", q, re.I)) or re.search(r"\b(?:you|your|this|that|it|i)\b", q[len(how[0]):] if how else q, re.I): return []
    return link("Search the web", "https://www.google.com/search?q=" + urllib.parse.quote_plus(q)) + (link("Watch how", "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(q)) if how else [])
@tool("web_link", "A web search as a link, when no AI is here to read the pages", RS, "read", {"q": T}, need=["q"])
def web_link(ctx, q):
    if brain.claude_ready() is True and not phone(): return call("web_ask", {"q": q}, ctx["agent"], ctx["mission"], ctx["step"])
    return {"say": f"I cannot read the web by myself here. Tap to search for {q}.", "sources": link(f"Search: {q}", f"https://duckduckgo.com/?q={q_(q)}")}
@tool("page_test", "Open a website, or let Google's own test measure it, behind a tap", "Agency", "read", {"url": T}, need=["url"])
def page_test(ctx, url):
    u = "https://" + re.sub(r"^https?://", "", url.strip(" .").lower()); return {"say": f"Tap to open {u[8:]}, or to let Google measure how fast it is and what is wrong. The full check, with proof for each fault, runs on the computer.", "sources": [*link(u[8:], u), *link("Google's speed test", "https://pagespeed.web.dev/analysis?url=" + body(u))]}
CARRIER = ((r"1Z[0-9A-Z]{16}", "UPS", "https://www.ups.com/track?tracknum="), (r"9[2-5]\d{20,24}|[A-Z]{2}\d{9}US", "USPS", "https://tools.usps.com/go/TrackConfirmAction?tLabels="), (r"TBA\d{10,14}", "Amazon", "https://www.amazon.com/gp/css/order-history?track="), (r"\d{10}", "DHL", "https://www.dhl.com/us-en/home/tracking.html?tracking-id="), (r"\d{12}|\d{15}|\d{20}", "FedEx", "https://www.fedex.com/fedextrack/?trknbr="))
@tool("parcel", "Whose parcel a tracking number is, and the page that knows where it is", ME, "read", {"number": T})
def parcel(ctx, number=""):
    k = re.sub(r"[\s-]", "", number).upper(); c = next(((n, u) for p, n, u in CARRIER if re.fullmatch(p, k)), None)
    if not k: raise Refused("What is its tracking number? It is in the shop's mail.", "which", slot="number", want="text")
    if not c: raise Refused("That does not look like a number of UPS, USPS, FedEx, DHL or Amazon. Look at it once more.", "bad_input")
    return {"say": f"That is a {c[0]} number. Tap to see where it is.", "sources": link(f"{c[0]} {k}", c[1] + k)}


def instead(hit):
    """on his phone no program can be opened, no switch turned and no page read: the same wish as a link he taps, or the taps that do it"""
    n, a = hit
    if not phone(): return hit
    if n in ("music_find", "music_play", "music") and a.get("do", "play") == "play": return "music_link", {"what": a.get("what") or ""}
    if n in ("wifi", "volume", "brightness", "music_pause", "music_skip") or n == "app_open" and re.search(r"settings", str(a.get("app")), re.I): return "phone_taps", {"what": {"music_pause": "song", "music_skip": "song", "app_open": "settings"}.get(n, n)}
    if n == "agency_day": return "clients_here", {}
    k = re.sub(r"^(?:the|my) | (?:app|website|site)$", "", str(a.get("app") or a.get("role") or "").strip(" .").lower())
    if n == "app_open" and k not in SITES: return ("short_word", {"what": "home"}) if re.search(r"\bpage$|olympus|jarvis", k) else ("phone_taps", {"what": k})
    return ("site_link", {"site": k}) if n == "app_open" else ("web_link", {"q": a["q"]}) if n == "web_ask" and brain.claude_ready() is not True else hit


def famous(hit, text):
    """"who is Marie Curie": nobody he knows by that name, so it is a question about the world"""
    if hit[0] == "about": return bool(re.match(r"tell me (?:something |more )?about\b", text.strip(), re.I)) and not private(re.sub(r"^tell me ", "", text.strip(), flags=re.I)) and (w := str(hit[1].get("what"))) and not context.pointed(w) and not context.named(w, ()) and len(w) > 2 and not store.find(None, w, limit=1)
    return hit[0] == "person" and re.match(r"who(?:'s| is| was)\b", text.strip(), re.I) and len(str(hit[1].get("who")).split()) > 1 and not context.named(str(hit[1]["who"]), ("contact", "company"))


# ------------------------------------------------------------------ people, and what he did
def who_(who):
    L = context.named(who, ("contact",)); L = [c for c in L if c.get("name", "").split()[0].lower() == who.split()[0].lower()] or L
    if len({c["id"] for c in L}) > 1: context.which(who, L, "who")
    return L[0] if L else None
@tool("birthday_set", "Keep somebody's birthday", ME, "write", {"who": T, "day": T}, need=["who", "day"])
def birthday_set(ctx, who, day):
    w = clock.at(re.sub(r"^(?:on )?(?:the )?", "", day.strip(" ."))); c = who_(who); who = c["name"] if c else who[0].upper() + who[1:]
    if not w: raise Refused("On which day? Say, for example, March 3.", "which", slot="day", want="text", args={"who": who})
    md = f"{w.start:%m-%d}"; r = store.put("birthday", {"title": f"Birthday of {who}", "who": who, "day": md}, key=who.lower(), client=c["client"] if c else "", by="owner", source="said"); store.link(r["id"], c["id"], "of") if c else None; d, n = next_(md); return {"say": f"Kept: {who}, {w.start:%B} {w.start.day}, {f'in {n} days' if n > 1 else 'tomorrow' if n else 'today'}. I tell you the day before, in your morning brief.", "items": [r]}
def birthdays_soon():
    """today's and tomorrow's birthdays, in one sentence each"""
    return [f"{b['who']} has their birthday {'tomorrow' if next_(b['day'])[1] else 'today'}." for b in store.find("birthday", limit=2000) if b.get("day") and next_(b["day"])[1] < 2]
def next_(md):
    t = dt.date.today(); m, d = map(int, md.split("-")); L = []
    for y in range(t.year, t.year + 9):
        try: L.append(dt.date(y, m, d))
        except ValueError: L += [dt.date(y, 3, 1)]
    x = next(x for x in L if x >= t); return x, (x - t).days
@tool("birthday_show", "When somebody's birthday is, or which come next", ME, "read", {"who": T})
def birthday_show(ctx, who=""):
    L = store.find("birthday", limit=2000); w = who.lower().strip()
    if w: L = [b for b in L if w in b["who"].lower().split() or w == b["who"].lower()]
    if not L: raise Refused(f"I do not know {who + chr(39) + 's birthday' if who else 'any birthday'} yet. Say: {who or 'Sam'}'s birthday is March 3.", "bad_input")
    R = sorted((*next_(b["day"]), b["who"], b) for b in L if b.get("day")); return {"say": " ".join(f"{p}: {x:%A}, {x:%B} {x.day}, {'today' if not n else 'tomorrow' if n == 1 else f'in {n} days'}." for x, n, p, _ in R[:4]), "items": [b for *_, b in R[:12]]}
DONE = re.compile(r"\b(went|go|worked|work|did|do|drank|drink|had|have|ate|eat|read|studied|study|practi[sc]ed|practi[sc]e|trained|train|meditated|meditate|took|take|to|the|a|an|my|some|any|of|glass|bit)\b", re.I)
def what_(s): return " ".join(dict.fromkeys(context.words(DONE.sub(" ", {"work out": "workout", "worked out": "workout"}.get(s.strip().lower(), re.sub(r"\bwork(?:ed)? out\b", "workout", s, flags=re.I)))))) or s.strip().lower()
@tool("did_it", "Write down that you did something, so you can ask how often", ME, "write", {"what": T, "when": T}, need=["what"])
def did_it(ctx, what, when=""):
    k = what_(what); d = dt.date.today() - dt.timedelta(when.lower().strip() in ("yesterday", "last night")); r = store.put("measure", {"title": f"{k}: {what}", "what": k, "n": 1, "unit": "time", "day": d.isoformat()}, by="owner", source="said"); mon = (dt.date.today() - dt.timedelta(dt.date.today().weekday())).isoformat(); n = len([x for x in store.find("measure", what=k, limit=3000) if x["day"] >= mon]); h = next((h for h in store.find("habit", limit=200, status="on") if set(context.words(h["title"])) & set(k.split())), None)
    more = " " + call("habit_log", {"habit": h["title"], "did": "did", **({"when": "yesterday"} if when else {})}, ctx["agent"]).get("say", "") if h else ""; return {"say": f"Written down: {k}{', yesterday' if when else ''}. " + (f"{n_(n, 'time')} this week." if n else "") + more, "items": [r]}
@tool("did_often", "How often you did something, from what you told me", ME, "read", {"what": T, "when": T}, need=["what"])
def did_often(ctx, what, when="this week"):
    k = what_(what); t = dt.date.today(); w = (when or "this week").lower(); lo = t if "today" in w else t.replace(day=1) if "month" in w else t - dt.timedelta(t.weekday()); hi = t
    if "last week" in w: lo -= dt.timedelta(7); hi = lo + dt.timedelta(6)
    if "yesterday" in w: lo = hi = t - dt.timedelta(1)
    L = [x for x in store.find("measure", limit=5000) if set(k.split()) & set(str(x["what"]).split()) and lo.isoformat() <= x["day"] <= hi.isoformat()]
    if not L: return {"say": f"Nothing is written down for {k} {w}. That does not mean it did not happen: say I did it, and I count it.", "count": 0, "items": []}
    u = {x["unit"] for x in L} - {"time", ""}; s = f", {sum(x['n'] for x in L if x['unit'] in u):g} {next(iter(u))} in all" if len(u) == 1 else ""; return {"say": f"{k[0].upper() + k[1:]}: {n_(len(L), 'time')} {w}{s}.", "count": len(L), "items": L[:20]}
@tool("weight_note", "Keep your weight, and how it changes", ME, "write", {"n": N, "unit": T}, need=["n"])
def weight_note(ctx, n, unit="pounds"):
    u = "kg" if re.match("k", unit, re.I) else "pounds"; L = [x for x in store.find("measure", what="weight", unit=u, limit=2000)]; r = store.put("measure", {"title": f"Weight: {n:g} {u}", "what": "weight", "n": n, "unit": u, "day": dt.date.today().isoformat()}, key=f"weight:{dt.date.today()}", by="owner", source="said"); L = [x for x in L if x["id"] != r["id"]]; a = max(L, key=lambda x: x["day"], default=None)
    return {"say": f"Kept: {n:g} {u}." + (f" {abs(n - a['n']):g} {'more' if n > a['n'] else 'less'} than on {dt.date.fromisoformat(a['day']):%B %d}." if a and a["n"] != n else " The same as last time." if a else ""), "items": [r]}
@tool("weight_show", "How your weight went", ME, "read", {})
def weight_show(ctx):
    L = sorted(store.find("measure", what="weight", limit=2000), key=lambda x: x["day"])
    if not L: raise Refused("No weight is written down yet. Say: I weigh 170 pounds.", "bad_input")
    a, b = L[0], L[-1]; return {"say": f"{b['n']:g} {b['unit']} on {dt.date.fromisoformat(b['day']):%B %d}." + (f" {abs(b['n'] - a['n']):g} {'more' if b['n'] > a['n'] else 'less'} than on {dt.date.fromisoformat(a['day']):%B %d}." if len(L) > 1 and a["unit"] == b["unit"] else ""), "items": L[-12:], "rows": [[x["day"], x["n"]] for x in L[-12:]]}
@tool("habits_all", "The habits you track, or start one", ME, "read", {})
def habits_all(ctx):
    if store.find("habit", limit=1, status="on"): return call("habit_show", {}, ctx["agent"])
    return {"say": "You track no habit yet. Which one should I start with?", "ask": {"tool": "habit_new", "args": {}, "slot": "habit", "want": "text", "choices": []}}
@tool("site_begin", "Start a website: for a client you name, or ask for whom", "Agency", "write", {"client": T})
def site_begin(ctx, client=""):
    if not client: return {"say": "For which business? Say its name; if it is new, tell me the name, what they do and the town.", "ask": {"tool": "site_begin", "args": {}, "slot": "client", "want": "name", "choices": []}}
    if re.match(r"(?:an?|some) ", client, re.I): return {"say": f"I start a site for a real business, with its own name and facts. What is the name of the {re.sub(r'^(?:an?|some) ', '', client, flags=re.I)}?", "ask": {"tool": "client_add", "args": {}, "slot": "name", "want": "name", "choices": []}}
    r = call("site_start", {"client": client}, ctx["agent"], ctx["mission"], ctx["step"]); return r if r["ok"] or r["kind"] != "bad_input" else {**{k: v for k, v in r.items() if k != "kind"}, "ok": True, "say": f"I do not know {client} yet. Say: add {client} as a client, what they do and their town. Then I start the site."}
def bills(): return [*store.find("subscription", limit=500, status="on"), *store.find("bill", scope="real", limit=500)]
@tool("bill_when", "When a bill is due", G, "read", {"what": T}, need=["what"])
def bill_when(ctx, what):
    W = [w for w in context.words(what) if w != "bill"]; L = [b for b in bills() if all(w in b["title"].lower() for w in W) and b.get("status") not in ("paid", "done")]
    if not L: raise Refused(f"No bill called {what} is written down. Say, for example: add a bill: {what} 1,200 dollars on the 1st.", "bad_input")
    b = L[0]; d = b.get("next") or b.get("due") or ""; m = f", {usd(b['cents'] / 100)}" if b.get("cents") else ""
    if not d: return {"say": f"{b['title'].capitalize()}{m} every {b.get('every') or 'month'}, but I do not know the day. Say: {b['title']} is due on the 1st.", "items": [b]}
    x = dt.date.fromisoformat(d[:10]); t = dt.date.today()
    while x < t and b["kind"] == "subscription": x = (x.replace(day=1) + dt.timedelta(32)).replace(day=min(x.day, 28)) if b.get("every") == "month" else x + dt.timedelta({"week": 7, "year": 365, "quarter": 91}.get(b.get("every"), 30))
    n = (x - t).days; return {"say": f"{b['title'].capitalize()} is due {x:%A}, {x:%B} {x.day}{m}: " + ("today." if not n else "tomorrow." if n == 1 else f"in {n} days." if n > 0 else f"{-n} days late."), "items": [b], "day": x.isoformat()}
@tool("ring_me", "Ring here at a time, because no phone call is possible", PLAN, "write", {"at": T}, need=["at"])
def ring_me(ctx, at):
    w = clock.at(at if re.match(r"in |tom|tod", at, re.I) else "today " + at) or clock.at(at)
    if not w: raise Refused("At what time?", "which", slot="at", want="time")
    x = w.start; x += dt.timedelta(hours=12) if x.timestamp() < time.time() and x.hour < 12 and not re.search(r"[ap]\.?m|in ", at, re.I) and x.timestamp() + 43200 > time.time() else dt.timedelta(1) if x.timestamp() < time.time() else dt.timedelta(0); r = call("alarm", {"at": ("today " if x.date() == dt.date.today() else "tomorrow ") + f"at {store.nice(x, '%I:%M %p')}".lower()}, ctx["agent"]); return {**r, "say": "I cannot phone you, but I ring here. " + r["say"]} if r["ok"] else r
@tool("remind_that", "Remind you of the last thing we spoke about", PLAN, "write", {"when": T})
def remind_that(ctx, when=""):
    x = next((r for y in context.talk()["things"] if (r := store.get(y["id"])) and r["kind"] in ("task", "note", "draft", "project", "contact", "event", "bill", "file", "brief", "decision")), None)
    if not x: raise Refused("About what, and when? Say: remind me at 5 to call the bank.", "bad_input")
    name = missions.name(x)
    if not clock.at(when): return {"say": f"When should I remind you of {name}?", "ask": {"tool": "remind_that", "args": {}, "slot": "when", "want": "time", "choices": []}}
    if x["kind"] == "task" and x.get("status") not in ("done", "dropped"): return call("task_set", {"task": x["id"], "due": when}, ctx["agent"], ctx["mission"], ctx["step"])
    return call("task_add", {"title": f"Look at {name}", "due": when}, ctx["agent"], ctx["mission"], ctx["step"])
@tool("recipe", "How a simple meal is made, or a link to recipes", ME, "read", {"dish": T}, need=["dish"])
def recipe(ctx, dish):
    from .tools_life import MEALS
    d = re.sub(r"^(?:an?|the|some|good) ", "", dish.strip(" .?").lower()); k = next((k for k in MEALS if d.rstrip("s") in k.lower()), None); return {"say": (f"{k}, for two people: {MEALS[k]}. " if k else "") + f"Tap for recipes for {d}.", "sources": link(f"Recipes for {d}", f"https://duckduckgo.com/?q={q_('recipe ' + d)}")}
@tool("plan_it", "Put something for yourself on a day: at a free time when a calendar is read, else on your list", PLAN, "write", {"title": T, "day": T}, need=["title", "day"])
def plan_it(ctx, title, day):
    from . import tools_accounts
    if tools_accounts._seen(): return call("time_block", {"title": title, "day": day, "minutes": 60}, ctx["agent"], ctx["mission"], ctx["step"])
    r = call("task_add", {"title": title[0].upper() + title[1:], "due": day}, ctx["agent"], ctx["mission"], ctx["step"]); return {**r, "say": r["say"] + " No calendar is read here, so I did not look for a free hour. Say a time, and I ring then."} if r["ok"] else r
@tool("task_into", "Add a task to a project", PLAN, "write", {"project": T, "title": T, "due": T}, need=["project", "title"])
def task_into(ctx, project, title, due=""):
    p = context.one("project", re.sub(r"^(?:the|my) ", "", project, flags=re.I), "project"); r = call("task_add", {"title": title, **({"due": due} if due else {})}, ctx["agent"], ctx["mission"], ctx["step"])
    if not r["ok"]: return r
    t = r.get("task") or r["items"][0]; store.link(t["id"], p["id"], "part of"); store.put("task", {"project": p["id"]}, id=t["id"]); return {**r, "say": f"{r['say']} It belongs to {p['title']}."}
LISTS = {"pack": ("Passport or ID", "Phone and charger", "Wallet and cards", "Clothes for each day", "Toothbrush and wash bag", "Medicine you need", "Keys", "Tickets and addresses"), "meet": ("What I want out of it", "The last thing we agreed", "Numbers they will ask for", "A question to open with", "The next step to propose"), "launch": ("Every link works", "The forms arrive", "It reads well on a phone", "Titles and descriptions", "Prices and phone number are right", "The client said yes"), "clean": ("Floors", "Kitchen", "Bathroom", "Laundry", "Trash", "Bed"), "mov": ("New address to bank and post", "Power, water, internet", "Boxes and tape", "A van and helpers", "Photos of the old place", "Keys back"), "morning": ("Water", "Move a little", "Look at the day", "The one thing that counts")}
@tool("checklist", "A checklist to tick off, started with what most people need", PLAN, "write", {"about": T}, need=["about"])
def checklist(ctx, about):
    a = re.sub(r"^(?:the|my|a) ", "", about.strip(" .")); k = next((k for k in LISTS if k in a.lower() or k == "pack" and re.search(r"trip|travel|vacation|holiday", a, re.I) or k == "launch" and "website" in a.lower()), None)
    if not k: return {"say": f"What goes on the {a} list? Say it in one go, like tape, boxes and a pen.", "ask": {"tool": "list_put", "args": {"list": a}, "slot": "items", "want": "text", "choices": []}}
    return {**call("list_put", {"items": ", ".join(LISTS[k]), "list": a}, ctx["agent"], ctx["mission"], ctx["step"]), "say": f"Your {a} list, {n_(len(LISTS[k]), 'thing')}: {join(LISTS[k])}. Change it: say put sunscreen on my {a} list, or take keys off it."}


# ------------------------------------------------------------------ about this system itself, in one plain sentence
@tool("doing_now", "What an agent works on right now", ME, "read", {"who": {**T, "enum": ["jarvis", "friday", "edith"]}})
def doing_now(ctx, who=""):
    who = who.lower(); L = [m for m in store.find("mission", limit=300) if m["status"] in missions.OPEN + ("paused",) and (not who or m["agent"] == who or any(s.get("by") == who and s["status"] in ("todo", "running", "waiting") for s in m["steps"]))]; run = [m for m in L if m["status"] in ("queued", "running")]; w = [m for m in L if m["status"] == "waiting"]
    last = next((m for m in store.find("mission", limit=60) if m["status"] == "done" and (not who or m["agent"] == who)), None); J = [s["title"] for s in store.find("schedule", on=True, limit=200) if not who or s.get("agent") == who]
    say = (f"Working on {join([m['title'] for m in run[:3]])}. " if run else f"{who.upper() + ' is' if who else 'Nothing is'} {'free' if who else 'running'} right now. ") + (f"Waiting for you: {join([m['title'] for m in w[:3]])}. " if w else "") + (f"Last finished: {last['title']}. " if last and not run else "") + (f"By itself {'it does' if who else 'these run'}: {join(J[:4])}{f' and {len(J) - 4} more' if len(J) > 4 else ''}." if J else ""); return {"say": say.strip(), "items": [*run, *w][:12]}
@tool("which_ai", "Which AI answers here", ME, "read", {})
def which_ai(ctx):
    r = brain.claude_ready()
    return {"say": ("Claude, on your own plan, for anything that needs words. " if r is True and not phone() else "The free key you saved in JARVIS on this phone. " if r is True else f"No AI is connected right now. {r} ") + f"{len(tools.TOOLS):,} things work without any AI: your day, your records, sums, files and lists are done here by plain code."}
@tool("where_kept", "Where your things lie, who can see them, and the last copy", ME, "read", {})
def where_kept(ctx):
    b = store.meta("copy") or {}; at = b.get("at") if isinstance(b, dict) else None; return {"say": f"Everything I know lies {'in this browser on your phone' if phone() else 'in one folder on this computer'}, not on a server. Passwords and keys are never written into it. An AI sees only the words of the question you ask it, with private numbers taken out." + (f" The last copy is from {clock.say(at)}." if at else " Say back up everything, and I save a copy.")}
@tool("sign_in_help", "How to connect Google, Apple or a mailbox, step by step", M, "read", {"what": T})
def sign_in_help(ctx, what=""):
    if phone(): return {"say": "Accounts are connected on your computer, not here: open Olympus there, then Connections, and sign in at Google's own page. I only read, and this phone sees it as soon as your computer is on."}
    if re.search(r"apple|icloud", what, re.I): return call("connection_test", {"what": "apple calendar"}, ctx["agent"])
    raise Refused("Which Google account: your own, or the agency's? I open Google's own page, and I only get to read.", "which", slot="who", choices=[{"id": "personal", "kind": "account", "title": "My own"}, {"id": "agency", "kind": "account", "title": "The agency's"}], ask={"tool": "google_open"})
CANNOT = {"page": "I cannot see which page is open next to me. Give me its address, or drop the file here, and I read it to you.", "dark": "Tap the sun or moon at the top of the page: every page keeps that choice.", "text": "Your browser makes it bigger: on the phone tap aA next to the address, on a computer press Command and plus.", "voice": "Say slower, faster or normal voice while I am talking. Other voices are in JARVIS under All settings, Voice.", "talk": "I am listening. Tell me what is on your mind, or ask what needs your attention.", "mac": "I run on it, so yes.", "macphone": "From here I cannot see that. Open Remote in Olympus on this phone: it says when your computer was last there.",
    "light": "No lamp or plug is connected to me, so I cannot switch lights.", "photo": "I cannot use the camera. Take the picture, then drop it here or tap the plus, and I look at it with you.", "off": "I never switch your computer off: open work could be lost. I can lock it: say lock my Mac.", "book": "I never book, order or pay: that stays with you. I can find the place, compare, and put the day in your list.", "ring": "I cannot make phone calls."}
@tool("cannot", "Say plainly what is not possible here, and what is", ME, "read", {"what": T}, need=["what"])
def cannot(ctx, what): return {"say": CANNOT.get("macphone" if what == "mac" and phone() else what, "That I cannot do.")}
@tool("on_this_day", "Something that happened on this day, from Wikipedia", ME, "read", {})
def on_this_day(ctx):
    t = dt.date.today(); k = f"day:{t:%m-%d}"; L = store.meta(k)
    if not L: d = fetch(f"https://en.wikipedia.org/api/rest_v1/feed/onthisday/selected/{t:%m/%d}"); d = d.get("selected") if isinstance(d, dict) else None; L = [{"year": e.get("year"), "text": e["text"]} for e in (d if isinstance(d, list) else []) if isinstance(e, dict) and isinstance(e.get("text"), str) and e["text"]][:30]; store.meta(k, L)
    if not L: raise Refused("I found nothing for today.", "bad_input")
    x = random.SystemRandom().choice(L); return {"say": f"On this day in {x['year']}: {x['text'].rstrip('.')}.", "sources": link("Wikipedia, this day", f"https://en.wikipedia.org/wiki/{t:%B}_{t.day}")}
@tool("sites_sold", "How many websites were sold, and to whom", "Agency", "read", {})
def sites_sold(ctx):
    L = [x for x in store.find("lead", scope="real", limit=5000) if x.get("stage") in ("client", "won")]; P = store.find("project", scope="real", limit=2000); names = list(dict.fromkeys([x.get("name") or x.get("title") for x in L] + [p["title"] for p in P if p.get("sold")])); return {"say": f"{n_(len(names), 'website')} sold on file: {join(names[:6])}." if names else "No sold website is on file yet. When one says yes, tell me: they are a client now.", "count": len(names), "items": L[:20]}
@tool("limits_say", "What cannot be done here, and what always needs your yes", ME, "read", {})
def limits_say(ctx):
    a = sum(t["level"] == "ask" for t in tools.TOOLS.values()); return {"say": ("On this phone I cannot open programs, read folders or see other windows; those wait for your computer. " if phone() else "") + f"Never, anywhere: send, pay, sign, publish, trade, or delete for good. {a} things ask for your yes each time. Everything else I do at once, and undo takes it back."}
@tool("talked_about", "What we talked about on a day", ME, "read", {"day": T})
def talked_about(ctx, day="today"):
    w = clock.at(day); d = dt.date.today() - dt.timedelta(1) if day.lower() == "yesterday" else w.start.date() if w else dt.date.today(); L = [c for c in store.find("chat", limit=5000) if dt.date.fromtimestamp(c["made"]) == d and not re.search(r"what did we talk", c["text"], re.I)][::-1]
    if not L: return {"say": f"Nothing is kept from {day}.", "items": []}
    return {"say": f"{n_(len(L), 'thing')} {day}: " + "; ".join(f"\"{c['text'][:70]}\"" for c in ([*L[:3], *L[-3:]] if len(L) > 6 else L)) + ".", "count": len(L)}


# ------------------------------------------------------------------ how people say it
D_ = r"(?:tomorrow|yesterday|today|(?:next |this |last )?(?:mon|tues|wednes|thurs|fri|satur|sun)day|in \w+ (?:days?|weeks?|months?)|the day after tomorrow)"; AM = r"(?:\$ ?)?[\d,]+(?:\.\d+)?(?: ?(?:dollars|bucks|usd))?"; P_ = r"[A-Z][\w'-]+(?: [A-Z][\w'-]+)?"
ACT = r"(?:to the gym|to (?:the )?(?:church|yoga|class|work|school|the doctor|the dentist)|for a (?:run|walk|swim|ride)|running|swimming|jogging)"
_new = [(re.compile(rf"^(?:{p})$", re.I), t, a) for p, t, a in (
    (rf"(?:what(?:'s| is| was| will be)? the (?:date|day) (?:of |on )?|what (?:day|date)(?: of the week)? (?:is|was|will) (?:it )?(?:be )?(?:on )?)(?P<day>{D_})", "date_is", {}),
    (r"(?:flip|toss|throw) (?:a |the )?coin|heads or tails", "chance", {"what": "coin"}), (r"(?:roll|throw) (?:a |the )?(?:dice|die)", "chance", {"what": "dice"}),
    (r"(?:pick|choose|give me|say|think of) (?:a |any )?(?:random )?number (?:between|from) (?P<low>\d+) (?:and|to) (?P<high>\d+)", "chance", {}), (r"(?:pick|choose) (?:one )?(?:of|between|from|for me:?) (?P<of>.+(?:,| or | and ).+)", "chance", {}),
    (rf"(?:split|divide) (?P<amount>{AM}) (?:between|among|by|for|with) (?P<people>\d+)(?: people| friends| of us)?(?: with (?:a )?(?P<tip>\d+) ?(?:percent|%)(?: tip)?)?", "bill_split", {}), (rf"(?:what(?:'s| is) )?(?:the |a )?(?:(?P<tip>\d+) ?(?:percent|%) )?tip (?:on|for) (?P<amount>{AM})|how much (?:should i |do i |to )?tip (?:on|for) (?P<amount2>{AM})", "bill_split", {}),
    (r"(?:what(?:'s| is) (?:in |on )?the news|(?:any|show me|give me|read me|what are)(?: the)? (?:news|headlines)|(?:the )?news)(?: today| right now)?(?: (?:about|on) (?P<about>.+))?", "headlines", {}),
    (r"(?:how (?:do|can) i (?:get|go|drive|walk) to|(?:give me |show me )?(?:the )?(?:directions|way|route) to|navigate to|how long (?:does it take|is it|is the drive)(?: to (?:get|drive|go|walk))? to|how far (?:is it (?:from here )?to|is|away is)(?! (?:the )?(?:moon|sun|mars|venus|jupiter|saturn|mercury|neptune|uranus|pluto|stars?|earth|space|iss)\b)) (?P<place>.+)", "way_to", {}),
    (r"(?:(?:search|look)(?: the web| online)? for|find(?: me)?|show me|where is|is there) (?P<what>(?!my\b).+?) (?:near me|nearby|around here|close to me|in my area)", "near_me", {}),
    (r"(?:search|look) (?:the web|the internet|online|google) for (?P<q>.+)|(?:google|bing) (?P<q2>.+)|look up (?P<q3>.+?) (?:online|on the web|on the internet)", "web_link", {}),
    (r"(?P<way>text|sms|imessage|message|whatsapp|e-?mail) (?P<who>(?:my |the )?[\w'-]+(?: (?-i:[A-Z][a-z]{2,}))?)(?::|,| that| saying(?: that)?| to say)? (?P<text>(?:.+ .+|.{2,}))", "text_tap", {}), (r"(?P<way>text|message|whatsapp|imessage) (?P<who>(?:my )?(?!(?:it|this|that|me|back|them|everyone|size|box)$)[a-z]+)", "text_tap", {}), (r"(?:send|write) (?:a |an )?(?P<way>text|message|whatsapp|e-?mail)(?: to)? (?P<who>(?:my |the )?[\w'-]+(?: (?-i:[A-Z][a-z]{2,}))?)(?::|,| that| saying(?: that)?) (?P<text>.+)", "text_tap", {}),
    (r"(?:check|test|look at|open|visit|measure)(?: the| my| this)?(?: web ?site| site| page)? (?P<url>(?:https?://)?[a-z0-9][a-z0-9.-]*\.[a-z]{2,8}(?:/\S*)?)", "page_test", {}), (rf"(?:translate|how (?:do|would) (?:you|i) say|what(?:'s| is)) (?P<text>.+?) (?:to|into|in) (?P<to>{'|'.join(LANG)})", "translate_tap", {}),
    (r"(?:turn|switch) (?:on |off )?(?:the |my )?(?P<what>bluetooth|airplane|flashlight|hotspot)(?: mode)?(?: on| off)?", "phone_taps", {}),
    (r"(?:(?:turn|switch) (?:on|off) )?(?:low power|battery saver|power saving)(?: mode)?(?: on| off)?", "phone_taps", {"what": "power"}), (r"(?:increase|raise|lower|reduce|turn (?:up|down)|dim|change)(?: the| my)?(?: screen)? brightness|make (?:the|my) screen (?:brighter|darker|dimmer)", "phone_taps", {"what": "brightness"}),
    (rf"(?:how(?:'s| is| are)|what(?:'s| is)|how much is|check|show me)(?: the)?(?: price of| price for)?(?: one| a)? (?P<coin>{'|'.join(COIN)})(?: doing| at| worth| price| trading at| cost| now| right now| today)*|(?:the )?(?:price of )?(?P<coin2>{'|'.join(COIN)})(?: price)?|how much does (?:one |a )?(?P<coin3>{'|'.join(COIN)}) cost", "coin_price", {}),
    (r"(?:how(?:'s| is| are)|what(?:'s| is)|how much is|check|show me)(?: the)? (?:(?:price of|price for) )?(?P<what>(?!in\b|my\b|our\b)[\w&. ]{2,30}?) (?:stock|shares?)(?: doing| at| worth| price| trading at| now| right now| today)*|(?P<what2>[\w&.]{2,20}) (?:stock|share) price", "stock_link", {}),
    (r"(?:write|draft|make|create|give me)(?: me)? (?:a |an |another |the )?(?:first |new )?(?:post|caption)(?: (?:for|on|to) (?P<where>instagram|facebook|linkedin|tiktok|x|twitter))?(?: (?:about|on|for) (?P<about>.+))?|(?:write|draft|make)(?: me)? (?:a |an )?(?P<where2>instagram|facebook|linkedin|tiktok|x) (?:post|caption)(?: (?:about|on|for) (?P<about2>.+))?", "post_first", {}),
    (r"(?:is|are|will) (?:the )?(?:stock |us |u\.s\. )?(?:markets?|stock exchange|nyse|wall street)(?: be)? (?:open|closed|trading)(?: (?P<day>(?:right )?now|today|tomorrow|on .+|this \w+|next \w+|\w+day))?|(?:when|what time) (?:does|do|is) (?:the )?(?:stock |us )?(?:markets?|stock exchange|nyse) (?:open|close)(?: (?P<day2>today|tomorrow|on .+|\w+day))?|(?:stock )?market hours", "market_open", {}),
    (r"(?:find|get|look for|bring)(?: me| us)? (?:a |an |another |one |some )?(?:new |good |more )?(?:client|customer|lead|prospect)", "agency_day", {}), (r"what(?:'s| is) waiting(?: for me)?", "attention", {}),
    (r"(?:track|where is) (?:my |the |this |a )?(?:package|parcel|delivery|shipment)(?:[:,]? (?P<number>[\w -]{8,40}))?|track (?P<number2>(?=[\w-]*\d)[\w-]{10,34})", "parcel", {}),
    (rf"(?P<who>{P_}|my \w+)'s birthday is (?:on )?(?P<day>.+)|(?P<who2>{P_}) (?:was born|has (?:their|her|his) birthday) on (?P<day2>.+)", "birthday_set", {}), (rf"when(?:'s| is) (?P<who>{P_}|my \w+)'s birthday|(?:whose|what|which) birthdays? (?:is|are|comes?) (?:next|soon|coming up|this month)|(?:show )?(?:the )?(?:next |upcoming )?birthdays", "birthday_show", {}),
    (rf"i (?:just )?(?:went|was) (?P<what>{ACT})(?: (?P<when>today|yesterday|last night|this morning))?|i (?:just )?(?P<what2>worked out|meditated|trained|practiced|stretched|drank (?:a glass of |some )?water|took my (?:vitamins|medicine|pills))(?: (?P<when2>today|yesterday|last night|this morning))?", "did_it", {}),
    (rf"how (?:many times|often) did i (?:go )?(?P<what>.+?)(?: (?P<when>today|yesterday|this week|last week|this month))?|did i (?:go |already )?(?P<what2>{ACT}|work out|meditate|train|practice|drink (?:enough |any )?water|take my (?:vitamins|medicine|pills))(?: (?P<when2>today|yesterday|this week))?", "did_often", {}),
    (r"i weigh (?P<n>\d+(?:\.\d+)?)(?: (?P<unit>pounds|lbs|kilos?|kg|kilograms))?(?: (?:now|today))?|my weight is (?P<n2>\d+(?:\.\d+)?)(?: (?P<unit2>pounds|lbs|kilos?|kg))?", "weight_note", {}), (r"(?:what do i weigh|how (?:is|did) my weight(?: (?:go|going|change|changing))?|show my weight|what(?:'s| is| was) my (?:last )?weight)", "weight_show", {}),
    (r"(?:make|write|create|give|start)(?: me)? (?:a |my |the )?(?P<about2>[\w' -]+? )?(?:check ?list|to[- ]?do list) for (?P<about>.+)", "checklist", {}),
    (r"what(?:'s| is) (?P<who>edith|friday|jarvis) (?:working on|doing|up to|busy with)(?: right now| now)?|(?:how is|how's) (?P<who2>edith)(?: doing| going)?|what (?:is|are) (?:running|you working on|you doing)(?: right now| now)?|(?:is|are) (?:anything|any jobs|any missions) running", "doing_now", {}),
    (r"(?:which|what) (?:ai|model|llm|brain)(?: are you| do you)?(?: using| use| on| running on| run on| is (?:this|that|answering))?|are you (?:claude|gpt|chat ?gpt|an ai)", "which_ai", {}),
    (r"(?:are|is) (?:my |our )(?:things|data|records|notes|files|information) (?:safe|private|secure)(?: (?:here|with you))?|where (?:is|are) my (?:data|records)(?: (?:stored|kept|saved))?|who can see my (?:data|things|records|notes)", "where_kept", {}),
    (r"is (?:everything|all) (?:working|ok(?:ay)?|fine|running|up)(?: right now)?|does everything work", "self_state", {}),
    (r"(?:connect|link|add|set up|hook up)(?: to)? (?:my |the )?(?P<what>google|gmail|e-?mail|mailbox|inbox|calendar|icloud|apple(?: calendar)?|google (?:account|calendar|mail|drive))(?: account| calendar)?|(?:sign|log) (?:me )?in (?:to|with) (?P<what2>google|gmail|my e-?mail|apple|icloud)", "sign_in_help", {}),
    (r"(?:turn|switch) (?:on|off|to) (?:the )?(?:dark|light|night|day) (?:mode|theme)|(?:make|set) (?:it|the (?:page|screen|site)) (?:dark|light|black|white)(?: mode)?|(?:dark|light) mode(?: please)?", "cannot", {"what": "dark"}), (r"(?:make )?(?:the )?(?:text|letters|font|writing|everything)(?: size)? (?:bigger|larger|smaller)|(?:bigger|larger) (?:text|letters|font)|(?:the )?(?:text|font|writing) is too small", "cannot", {"what": "text"}),
    (r"(?:change|pick|choose|switch) (?:your|the) voice|(?:speak|talk|go) (?:a (?:bit|little) )?(?:slower|faster|more slowly|quicker)|(?:you (?:are|speak|talk) )?too (?:fast|slow)", "cannot", {"what": "voice"}), (r"(?:talk|speak|chat) (?:to|with) me|(?:let'?s|can we) (?:talk|chat)|i(?:'m| am) bored", "cannot", {"what": "talk"}), (r"is my (?:mac|pc|computer|laptop) (?:on|online|awake|running|there)", "cannot", {"what": "mac"}),
    (r"(?:tell me|say|show me|give me) (?:something (?:interesting|new|cool)|a (?:fun |random )?fact|an interesting fact)|(?:random |fun )fact|what happened on this day", "on_this_day", {}), (r"how many (?:web ?sites|sites|clients) (?:did|have) (?:we|i) (?:sell|sold|get|got|won|win)(?: (?:so far|this month|this year))?", "sites_sold", {}),
    (r"(?:turn on |start )?(?:do not disturb|dnd|quiet mode|silent mode)(?: on)?(?: for (?P<length>.+))?|(?:be|stay|keep) (?:quiet|silent)(?: for (?P<length2>.+))?", "quiet_until", {}), (r"(?:turn off|end|stop) (?:do not disturb|dnd|quiet mode|silent mode)", "quiet_until", {"on": "on"}),
    (r"(?:build|make|create|start|design)(?: me| us)? (?:a |an |the |another )?(?:new )?(?:landing page|web ?site|web ?page|home ?page)(?: for (?P<client>(?:an?|some) .+))?", "site_begin", {}), (r"(?:track|show|check) (?:my |the )?habits", "habits_all", {}), (r"(?:what(?:'s| is) on|look at|describe) (?:my |the )?screen", "screen_look", {}), (r"read (?:me )?(?:this|the) (?:web ?)?page(?: (?:to me|aloud|out loud))?|what(?:'s| is) (?:on )?this page(?: about)?", "cannot", {"what": "page"}),
    (r"(?:turn|switch) (?:on|off) (?:the |my |all )*(?:lights?|lamps?)(?: .+)?|(?:turn|switch) (?:the |my )?(?:lights?|lamps?) (?:on|off)", "cannot", {"what": "light"}), (r"take (?:a |another |my )?(?:picture|photo|selfie)(?: of .+)?|open (?:the |my )?camera", "cannot", {"what": "photo"}),
    (r"(?:shut ?down|turn off|power off|restart|reboot) (?:my |the |this )?(?:computer|mac|pc|laptop)", "cannot", {"what": "off"}), (r"(?:book|reserve) (?:me )?(?:a |an |the |two )?(?!time|an? hour|\d+ min).+", "cannot", {"what": "book"}),
    (r"what (?:can'?t|cannot|can not) you (?:do|not do)(?: here| on (?:this|my) (?:phone|mac|computer))?|what(?:'s| is| are) (?:not possible|your limits|your rules)|what do you never do|what can you not do(?: here)?", "limits_say", {}),
    (rf"what did (?:we|you and i) talk about(?: (?P<day>{D_}|this morning))?|(?:show|read)(?: me)? (?:our )?(?:chat|conversation|talk) (?:from|of) (?P<day2>{D_})", "talked_about", {}),
    (r"(?:show|list)(?: me)? (?:my |all |our |the )*(?:web ?sites|sites)|which (?:web ?sites|sites) do (?:i|we) have", "site_list", {}), (r"(?:are there |do (?:i|we) have |any )(?:any )?(?:new )?(?:leads|clients|requests|inquiries)(?: today| this week)?", "edith_today", {}),
    (r"(?:write|prepare|draft)(?: me)? (?:a |the )?message to (?:a |the |our )?(?:new |next |best |top )?(?:lead|prospect)", "next_touch", {}),
    (r"how (?:was|is|did) my (?:week|last week)(?: (?:going|go|been|look))?(?: so far)?", "how_am_i", {}), (r"(?:how close am i to|how far am i (?:from|with)|how am i doing (?:on|with)) (?:my |the )?(?P<goal>(?:.+ )?goals?)", "goal_show", {}),
    (r"what(?:'s| is) (?:the )?next(?: step)? (?:for|on|in|with) (?:the |my )?(?P<project>.+?)(?: project)?", "project_status", {}),
    (r"(?:did|have) (?:i|we|the bots?|you) (?:trade|traded|make a trade|made a trade)(?: (?P<when>today|yesterday|this week|last week|this month))?|any trades (?P<when2>today|yesterday|this week)", "results_week", {}),
    (r"(?:what(?:'s| is)|how(?:'s| is)|show(?: me)?|check) my (?:trading )?(?:balance|account|accounts)(?: balance| doing| looking)?", "balances_show", {}),
    (rf"(?:add|note|log|save|put down) (?:an? |my )?(?:expense|cost|spending)s?(?: of)? (?P<amount>{AM}) (?:for|on) (?P<what>.+)|(?P<what2>[\w ]+?) (?:cost me|was) (?P<amount2>\$[\d.,]+)", "money_out", {}),
    (rf"add (?:a |my )?(?:new )?(?:monthly )?bill:? (?P<what>[\w &'-]+?),? (?:of |for |is )?(?P<amount>{AM})(?: (?:due )?(?:every |each |a )?(?P<next>.+))?", "bill_note", {"every": "month"}),
    (r"(?:delete|remove|drop|scratch|cross off|get rid of) (?:the |my )?(?P<what>.+? task|task .+)", "task_drop", {}),
    (rf"add (?:a )?(?:new )?contact:? (?P<who>{P_})(?:,? (?P<phone>\+?\d[\d ().-]{{5,}}))?(?:,? (?P<email>\S+@\S+))?", "person_add", {}),
    (r"(?:set|plan|schedule|put) (?:a |my )?(?P<title>workout|gym|run|walk|nap|study|reading)(?: session| time)? (?:for |on )?(?P<day>" + D_ + ")", "plan_it", {}),
    (r"when(?:'s| is) my next free (?:hour|time|slot|moment)|when am i free(?: next| again)?", "free_find", {"minutes": 60}), (r"when(?:'s| is| do i (?:have to )?pay) (?:my |the )?(?P<what>(?!.*\b(?:project|site|website|invoice|task|proposal|launch)\b)[\w' -]+?)(?: bill)? due|when do i (?:have to |need to )?pay (?:my |the )?(?P<what2>[\w' -]+)", "bill_when", {}),
    (r"(?:call|ring|phone) me (?P<at>(?:tomorrow |today )?at .+?|in \d+ (?:minutes?|hours?)|tomorrow at .+)", "ring_me", {}), (r"remind me (?:about |of )?(?:that|this(?! (?:morning|afternoon|evening|week|weekend|month|coming|friday|monday|tuesday|wednesday|thursday|saturday|sunday))|it)(?: again)?(?: later| (?P<when>.+))?", "remind_that", {}),
    (r"(?:how (?:do|can|to|would) (?:i |you |we )?(?:make|cook|bake|prepare) |(?:find|give|show)(?: me)? (?:a |the )?recipes? (?:for|of) )(?P<dish>(?!.*\d)(?!.*\b(?:money|dollars|friends|living|it|this|that|website|site|plan|video|ad|offer|proposal|invoice|sure|sale|call|more|better)\b)[\w' -]{3,40})", "recipe", {}),
    (r"(?:add|put) (?:a |another )?task (?:to|in|into|on|for) (?:the |my )?(?P<project>.+?)(?: project)?: ?(?P<title>.+)|(?:add|put) (?P<title2>.+?) (?:to|in|into) (?:the |my )?(?P<project2>[\w' -]+?) project(?: as a task)", "task_into", {}),
    (r"(?:send|write) (?P<who>(?!me\b|a\b|an\b|the\b)[\w'-]+(?: [A-Z][\w'-]+)?) (?:a |another )?(?P<way>message|text|mail|e-?mail|note)(?::| that| saying(?: that)?) ?(?P<text>.+)", "message_write", {}),
    (r"(?:read|check|open)(?: me)? my (?:new |unread )?(?:e-?mails?|messages|mail)", "mail_today", {}), (r"how(?:'s| is) friday(?: doing| going)?", "friday_health", {}), (r"how(?:'s| is) edith(?: doing| going)?", "edith_brief", {}),
    (r"(?:summari[sz]e|sum up|recap|what happened) (?:my |the )?(?P<day>this week|last week|today|yesterday|this month)", "day_recap", {}),
    (r"(?:what|which)(?: kind of| type of)? (?P<q>[a-z]+) do i (?:have|own|drive|use)", "recall", {}),
    (r"(?:read|show)(?: me)? (?:the |my )?(?:last|latest|newest) (?P<what>(?:document|note|brief|report|draft|mission))", "thing_open", {}),
)]
NOAI = {"translate_tap", "post_first"}                                    # only when no AI can do it better
FIRST = {"mail_today", "friday_health", "coin_price", "stock_link", "attention", "agency_day", "market_open", "text_tap", *NOAI, "message_write", "site_begin", "bill_when", "remind_that", "task_into", "ring_me", "recipe"}
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early"]
def early(text):
    ai = brain.claude_ready() is True; hit = E.everyday(text, [x for x in _new if x[1] in FIRST and not (ai and x[1] in NOAI)])
    return None if hit and hit[0] == "text_tap" and context.named(hit[1]["who"].split()[0], ("contact",)) else hit                                  # somebody he has on file gets a draft with their own number
tools.EARLY.append(early)
E.SAY += [x for x in _new if x[1] not in NOAI and not any(x[0].pattern == y[0].pattern for y in E.SAY)]
