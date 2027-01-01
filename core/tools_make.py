"""What he makes for himself (tools/web_public/jarvis/make/): the features he ordered from Claude, as a list he can ask for, and a second copy of his own panels, so a cleared browser can have them back.
An order is his own sentence made clear (make/order.js): a title, what, why, and how he sees that it is done. It is only written down here; the page puts it into his job box for Claude. Nothing here builds, sends or runs anything."""
import datetime as dt, json, re, time
from . import brain, store, tools
from .tools import Refused, tool

G, T, L_ = "Projects and coding", {"type": "string", "maxLength": 2000}, {"type": "array"}; MOST, FULL = 200, 300_000
n_ = lambda n, w: f"{n} {w}{'s' * (n != 1)}"
flat = lambda s, n: re.sub(r"[\s\x00-\x1f\x7f\u200b-\u200f\u2028-\u202e\u2066-\u2069\ufeff]+", " ", s if isinstance(s, str) else "").strip()[:n].strip()
SPOT = r"(?!\s+(?:page|tab|hub|screen|list|center|details|journal|desk|view|panel|card|chart|room|news|videos?|plan|counter|report)\b)"          # "close the accounts tab" touches no account
HANDS = re.compile(r"\b(?:buy|sell|arm|re-?arm|disarm|flatten|place|enter|size up|double)(?:s|ing)?\b.*\b(?:trades?|orders?|positions?|contracts?|micros?|m?nq|m?es|bots?|atlas|zlarior|lit|accounts?|evals?)\b" + SPOT + r"|\b(?:turn|switch|start|stop|pause|resume|enable|activate)(?:e?s|ing)? (?:(?:on|off|up|back|the|my|all|both) )*(?:trading|bots?|strateg\w+|entries|atlas|zlarior|keep-?alive)\b" + SPOT, re.I)
all_ = lambda *st: [r for r in store.find("feature", scope="real", limit=2 * MOST) if r.get("status") in (st or ("open", "done"))]
open_ = lambda: all_("open")
day = lambda t: store.nice(dt.datetime.fromtimestamp(t), "%A, %B %d")
same = lambda s: re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()
WEAK = set("the a an my this that one it order feature request to of on in for page add make build claude jarvis is done ready new old".split())
def named(words, L):
    """the orders his words mean: every word he says is in the title"""
    W = [w for w in same(words or "").split() if w not in WEAK]; return [r for r in L if W and all(re.search(rf"\b{re.escape(w)}", same(r["title"])) for w in W)]
def one(words):
    """the one order he means, or a question which"""
    L = open_(); R = [r for r in L if r["id"] == words] or named(words, L) or (L if not [w for w in same(words or "").split() if w not in WEAK] else [])
    if not R: raise Refused("You have no open feature order like that." if L else "You have no open feature orders.", "bad_input")
    if len(R) > 1: raise Refused(f"{n_(len(R), 'order')} fit: {'; '.join(r['title'] for r in R[:4])}. Which one?", "which", slot="order", choices=[{"id": r["id"], "kind": "feature", "title": r["title"]} for r in R[:6]])
    return R[0]


@tool("make_order", "Write down a feature he wants from Claude: what, why, and how he sees that it is done", G, "write", {"title": T, "what": T, "why": T, "done": L_}, need=["title"])
def make_order(ctx, title, what="", why="", done=None):
    if ctx["mission"]: raise Refused("Only you order a feature.", "denied")          # never a page, a mail or a plan
    title = flat(title, 160).rstrip(" ."); title = title[:1].upper() + title[1:]; said = f"{title} {what}"
    if len(title) < 4: raise Refused("What should it do?", "which", slot="title", want="text")
    if HANDS.search(title) or brain.trade(title): raise Refused("Not that one. Nobody but you touches a trade, a size or a bot, so I do not write it down.", "denied")
    if brain.CODE.search(said): raise Refused("There is a password or a number in it that should stay with you. Say it without.", "denied")
    D = [x for x in (flat(x, 240) for x in done or []) if x][:5]; L = open_()
    if r := next((r for r in L if same(r["title"]) == same(title) and time.time() - r["made"] < 86400), None): return {"say": f"That is on your list already: {r['title']}.", "order": r, "items": [r], "again": True}
    if len(L) >= MOST: raise Refused(f"{MOST} orders are open. Close some first.", "limit")
    r = store.put("feature", {"title": title, "what": flat(what, 1500), "why": flat(why, 400), "done": D, "status": "open"}, by="owner"); return {"say": f"On your feature list: {title}.", "order": r, "items": [r]}


@tool("make_orders", "The features he ordered from Claude: what is open, and how he sees that one is done", G, "read", {"about": T, "all": {"type": "boolean"}})
def make_orders(ctx, about="", all=False):
    L, D = open_(), all_("done")
    if about:
        if not (R := named(about, [*L, *D])): raise Refused("You have no feature order like that.", "bad_input")
        r = R[0]; return {"say": f"{r['title']} is marked done." if r["status"] == "done" else f"{r['title']} is still open, ordered on {day(r['made'])}." + (f" It is done when this is true: {r['done'][0]}" if r["done"] else ""), "items": R[:5], "orders": R[:5]}
    if not L: return {"say": "You have no open feature orders." + (f" {len(D)} {'is' if len(D) == 1 else 'are'} done." if D else ""), "items": [], "orders": D if all else []}
    return {"say": f"{n_(len(L), 'feature')} on order: " + "; ".join(r["title"] for r in L[:5]) + (f"; and {len(L) - 5} more" if len(L) > 5 else "") + ".", "items": L[:20], "orders": [*L, *(D if all else [])]}


@tool("make_order_done", "Mark a feature order as done", G, "write", {"order": T})
def make_order_done(ctx, order=""): r = one(order); r = store.put("feature", {"status": "done", "ended": time.time()}, id=r["id"], by="owner"); return {"say": f"Done: {r['title']}. Say undo that if it is not.", "order": r, "items": [r]}
@tool("make_order_drop", "Take a feature order off the list; it can be brought back", G, "write", {"order": T})
def make_order_drop(ctx, order=""): r = one(order); store.drop(r["id"]); return {"say": f"Off the list: {r['title']}. Say undo that to have it back. If Claude has it already, tell him too.", "dropped": r["id"]}


# ------------------------------------------------------------------ how he says it. Only whole sentences, and "the login" only when there is such an order, so no other sentence is taken
ASK = re.compile(r"(?:what|which)(?: new)? (?:features?|changes|upgrades?) (?:did i|have i|are|do i have)(?: (?:order(?:ed)?|ask(?:ed)?(?: for)?|open|on order|waiting))+(?: (?:for|from|on|to) .{2,30})?|what (?:did i|have i) (?:order(?:ed)?|ask(?:ed)? (?:you |claude )?for) (?:for|from|on) (?:jarvis|claude|olympus|the (?:site|dashboard|app)|you)|what (?:did|have) i ask(?:ed)? claude to (?:build|make|add|change)|(?:show|list|read|open|see)(?: me)? (?:all )?(?:my |the )?(?:open )?(?:feature|jarvis|claude) (?:orders|requests|list)|(?:my )?(?:open )?feature (?:orders|requests|list)|what(?:'s| is| are) (?:on )?my (?:open )?feature (?:orders|requests|list)", re.I)
BARE = re.compile(r"what (?:did i order|have i ordered|do i have on order)", re.I)          # could be a shop: only when a feature is on order
NEW = re.compile(r"(?:new )?feature (?:order|request)(?: for (?:claude|jarvis))?(?:: ?| to )(?P<a>.{4,400})|order (?:a |this )?(?:new )?feature(?: for (?:jarvis|claude|the site))?(?:: ?|, | to | (?=(?:add|make|build|put|show|change|give|let|fix)\b))(?P<b>.{4,400})", re.I)
DONE = re.compile(r"(?:mark |set )?(?:the |my )?(?P<a>.+?) (?:feature )?(?:order|request|feature)(?: is| as)? (?:done|finished|built|live)", re.I); IS = re.compile(r"(?:is|are|did|has|have) (?:claude (?:finish(?:ed)?|built?|do|done|made?) )?(?:the |my )?(?P<a>.+?)(?: (?:feature|order))?(?: (?:done|finished|ready|built|live|in there))?(?: yet| already)?", re.I)
DROP = re.compile(r"(?:cancel|drop|forget|delete|remove|take back|scrap) (?:the |my )?(?:(?P<a>.+?) )?(?:feature )?(?:order|request)(?: for (?:the |a |an )?(?P<b>.+))?", re.I)
def early_make(text):
    t = flat(text, 500).strip(" .!?")
    if m := NEW.fullmatch(t): return "make_order", {"title": m["a"] or m["b"]}
    if ASK.fullmatch(t): return "make_orders", {}
    if not re.match(r"(?:what|mark|set|the|my|is|are|did|has|have|cancel|drop|forget|delete|remove|take|scrap)\b", t, re.I) or not (L := all_()): return None
    if BARE.fullmatch(t): return "make_orders", {}
    O = [r for r in L if r["status"] == "open"]; w = (m := DROP.fullmatch(t)) and (m["b"] or m["a"] or "")
    if m and (named(w, O) or re.search(r"\bfeature (?:order|request)\b", t, re.I) and not [x for x in same(w).split() if x not in WEAK]): return "make_order_drop", {"order": w} if same(w) not in ("", "feature") else {}
    if not re.match(r"(?:is|are|did|has|have)\b", t, re.I) and (m := DONE.fullmatch(t)) and named(m["a"], O): return "make_order_done", {"order": m["a"]}
    if re.search(r"\b(?:done|finish(?:ed)?|ready|built?)\b|\b(?:order|feature)\b.* live\b", t, re.I) and (m := IS.fullmatch(t)) and named(m["a"], L): return "make_orders", {"about": m["a"]}
    return None
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_make"]; tools.EARLY.append(early_make); tools.SAID.update({"make_order_done": "make_orders"})


# ------------------------------------------------------------------ the second copy of his panels (localStorage 'olympus.made'). A setting, not a record: no search finds what stands on his panels, no "undo that" touches it, no AI gets it in a list
KINDS = ("counter", "list", "note", "timer", "countdown", "clock", "chart", "link", "feed", "ask", "calc", "pick", "steps", "page")          # as in make/spec.js; the page checks every field again when it takes them back
def shape(d):
    """is this his record? -> how many panels and commands are in it"""
    bad = lambda why: Refused(f"That is not a record of your panels: {why}.", "bad_input"); obj = lambda x: isinstance(x, dict)
    if not obj(d) or set(d) - {"v", "things", "cmds", "look"}: raise bad("it has other parts")
    A, C = d.get("things", []), d.get("cmds", [])
    if not isinstance(A, list) or not isinstance(C, list) or not obj(d.get("look", {})) or len(A) > 24 or len(C) > 40: raise bad("its lists do not fit")
    if not all(obj(t) and t.get("kind") in KINDS and isinstance(t.get("title"), str) and len(t["title"]) <= 60 and re.fullmatch(r"m[a-z0-9]{4,20}", str(t.get("id"))) for t in A): raise bad("one panel is not a panel")
    if not all(obj(c) and isinstance(c.get("when"), str) and isinstance(c.get("steps"), list) and all(isinstance(s, str) for s in c["steps"]) and re.fullmatch(r"c[a-z0-9]{4,20}", str(c.get("id"))) for c in C): raise bad("one command is not a command")
    return len(A), len(C)
def page(ctx):
    if ctx["mission"]: raise Refused("Only the open page does that.", "denied")
@tool("make_keep", "Keep a second copy of his own panels here", G, "write", {"doc": {"type": "object"}, "gone": {"type": "boolean"}}, need=["doc"])
def make_keep(ctx, doc, gone=False):
    """gone = he took the last panel off himself; without it an empty browser never writes over his panels"""
    page(ctx); n, c = shape(doc)
    try: s = json.dumps(doc, allow_nan=False, ensure_ascii=False)
    except (ValueError, TypeError, RecursionError): raise Refused("That is not a record of your panels: one value in it is broken.", "bad_input") from None
    if len(s.encode("utf-8", "replace")) > FULL: raise Refused("Your panels are too big for the second copy. They stay in this browser only.", "limit")
    was = store.meta("made")
    if was and not n + c and was["n"] and not gone: return {"say": "This browser is empty, so your copy stays as it is.", "kept": False, "n": was["n"], "private": True}
    if was and was["doc"] == doc: return {"say": "", "kept": True, "same": True, "n": n + c, "private": True}
    if was and n + c < was["n"]: store.meta("made.was", was)          # the fuller one before, one deep
    store.meta("made", {"doc": doc, "n": n + c, "at": time.time()}); return {"say": "", "kept": True, "n": n + c, "private": True}
@tool("make_read", "His own panels back from the second copy", G, "read", {"before": {"type": "boolean"}})
def make_read(ctx, before=False):
    page(ctx); x = store.meta("made.was" if before else "made")
    return {"say": f"I have {n_(x['n'], 'thing')} of yours, kept on {day(x['at'])}.", "doc": x["doc"], "n": x["n"], "at": x["at"], "private": True} if x else {"say": "I have no copy of your panels yet.", "doc": None, "n": 0, "private": True}
