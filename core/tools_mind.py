"""JARVIS's mind as tools: ask anything, look at a picture, and five smart extras (docs/os/IDEAS.md): poke holes in a plan, how good his guesses are,
cards that come back until he knows them, read a long text for him, what one sales call is worth."""
import datetime, json, re
from . import brain, store, tools, tools_sim
from .tools import Refused, tool

T = lambda n: {"type": "string", "maxLength": n}
AI = lambda: True if brain.claude_ready() is True else brain.claude_ready()
MINE = ("poke_holes", "guess_add", "guess_check", "cards_make", "card_add", "card_next", "read_for_me", "call_worth")
today = lambda: datetime.date.today().isoformat()
def after(days): return (datetime.date.today() + datetime.timedelta(days=days)).isoformat()


def think(prompt, data=None, kind="quick", agent="jarvis", send=False):
    r = brain.ask(prompt, agent, {"kind": kind, "data": data, "send": send})
    if r["route"] not in ("claude", "gpt", "kept", "local"): raise Refused(r["say"], "not_ready")
    return r


@tool("ask_anything", "Ask any question", "Research", params={"question": T(4000), "kind": {"type": "string", "enum": ["quick", "web", "deep"]}, "send": {"type": "boolean"}, "page_key": {"type": "boolean"}}, need=["question"], hear=[r"^(?P<question>ask claude\b.+)"])
def ask_anything(ctx, question, kind=None, send=False, page_key=False):
    if send and ctx.get("mission"): raise Refused("Only you can send a private question to an AI.", "denied")
    m = tools.match(question)                                                      # a sentence for one of the tools below goes there, so a page needs only this one call
    if m and m[0] in MINE and not kind: r = tools.call(m[0], {**m[1], **({"send": True} if send and "send" in tools.TOOLS[m[0]]["params"] else {})}, ctx.get("agent", "jarvis")); return {"route": "tool", "from": "This computer", "private": True, **r, "tool": m[0]}
    return brain.ask(question, ctx.get("agent", "jarvis"), {"kind": kind, "send": send, "page_key": page_key})


@tool("look_at_picture", "Look at your screen or a photo and answer", "Research", params={"picture": T(6_000_000), "question": T(1000)}, need=["picture"], ready=AI)
def look_at_picture(ctx, picture, question="What is on this screen?"):
    if ctx.get("mission"): raise Refused("A picture of your screen only goes out when you tap Send yourself.", "denied")
    m = re.match(r"(?:data:image/\w+;base64,)?([A-Za-z0-9+/]+=*)$", picture); kind = next((k for h, k in (("/9j/", "image/jpeg"), ("iVBORw0KGgo", "image/png"), ("UklGR", "image/webp")) if m and m[1].startswith(h)), None)
    if not kind: raise Refused("That is not a picture I can open. Use a JPEG or PNG.", "bad_input")
    r = brain.ask(question, ctx.get("agent", "jarvis"), {"image": {"mime": kind, "data": m[1]}, "send": True}); return {**r, "private": True}


@tool("mind_private", "Let the AI read your private questions, or keep them here", "Missions and memory", "ask", {"on": {"type": "boolean"}}, need=["on"])
def mind_private(ctx, on): store.meta("brain.private", True if on else None); return {"say": "Private questions may now go to your AI." if on else "Private questions stay on this computer."}


# ------------------------------------------------------------------ 1. poke holes in it
@tool("local_brain", "Is there a free brain on this Mac that works without the internet", "Missions and memory", "read", {}, hear=[r"^(?:is there|do (?:i|we|you) have|show me|what is|status of) (?:a |the |my )?(?:local|offline) (?:brain|model|ai)\b.*"])
def local_brain(ctx):
    try: from .mac import local as L
    except ImportError: return {"say": "That one lives on the Mac: open me there and ask again.", "items": []}
    s = L.status()
    if s["on"]: return {"say": f"Yes: {s['model']} runs on this Mac. It costs nothing and nothing you ask it leaves. Say: ask the local brain, and your question.", "items": s["models"]}
    return {"say": "No. A free one would take about 4 GB of disk and, while it thinks, about as much memory. Nothing is installed until you say so; the one line for it is below.", "detail": L.INSTALL, "items": []}


@tool("poke_holes", "Argue against a plan before it costs money", "Projects and coding", params={"plan": T(4000), "send": {"type": "boolean"}}, need=["plan"], ready=AI, hear=[r"(?:poke holes in|argue against|what could go wrong with|red ?team|what is wrong with my plan)\b[:\s]*(?P<plan>.+)"])
def poke_holes(ctx, plan, send=False):
    r = think("Argue against the plan in the data like a careful friend with money in it. Give the three strongest reasons it fails, the biggest first, one sentence each. Then one line starting 'Cheapest test:' with something he can do this week for under $50 that would prove it right or wrong. Then one line starting 'Stop if:' with a number.", plan, "deep", ctx.get("agent"), send and not ctx.get("mission"))
    return {**r, "plan": plan[:200]}


# ------------------------------------------------------------------ 2. how good are my guesses
@tool("guess_add", "Write down how sure you are about something, to check it later", "Missions and memory", "write", {"what": T(300), "sure": {"type": "integer", "minimum": 1, "maximum": 99}, "days": {"type": "integer", "minimum": 1, "maximum": 730}}, need=["what", "sure"], hear=[r"i(?:'m| am) (?P<sure>\d{1,2}) ?(?:%|percent) sure (?:that )?(?P<what>.+?)(?: (?:in|within) (?P<days>\d+) days)?[.!]?$"])
def guess_add(ctx, what, sure, days=30):
    g = store.put("decision", {"title": what, "sure": sure, "check": after(days), "came_true": None, "guess": True}, key=f"guess:{what.lower().strip()}", by=ctx["agent"]); return {"say": f"Written down: {sure}% sure that {what}. I ask you on {g['check']}.", "id": g["id"]}


@tool("guess_check", "Guesses whose day has come, and how good they are so far", "Missions and memory", hear=[r"how good are my guesses", r"check my guesses"])
def guess_check(ctx):
    G = store.find("decision", guess=True, limit=1000); due = [g for g in G if g["came_true"] is None and g["check"] <= today()]; done = [g for g in G if g["came_true"] is not None]; rows = []
    for lo, hi in ((1, 49), (50, 69), (70, 89), (90, 99)):
        if x := [g for g in done if lo <= g["sure"] <= hi]: rows.append({"name": f"{lo}-{hi}% sure", "value": round(100 * sum(g["came_true"] for g in x) / len(x)), "max": 100, "said": round(sum(g["sure"] for g in x) / len(x)), "n": len(x)})
    say = (f"{len(due)} to check: {'; '.join(g['title'] for g in due[:3])}. Tell me yes or no. " if due else "") + (" ".join(f"When you said about {r['said']}%, it came true {r['value']}% of the time ({r['n']})." for r in rows) if rows else "No guess has been checked yet.")
    if len(done) >= 10: d = sum(g["sure"] for g in done) / len(done) - 100 * sum(g["came_true"] for g in done) / len(done); say += " Overall you are " + ("too sure of yourself." if d > 7 else "less sure than you should be." if d < -7 else "well judged.")
    elif done: say += " Under 10 guesses, so do not read much into it yet."
    return {"say": say, "due": [{"id": g["id"], "title": g["title"], "sure": g["sure"]} for g in due], "rows": rows, "visual": {"kind": "compare", "title": "How often you were right", "unit": "%", "data": {"items": rows}, "from": f"Your {len(done)} checked guesses"} if rows else None}


@tool("guess_close", "Say whether a guess came true", "Missions and memory", "write", {"id": T(60), "came_true": {"type": "boolean"}}, need=["id", "came_true"])
def guess_close(ctx, id, came_true):
    g = store.get(id)
    if not g or not g.get("guess") or g["gone"]: raise Refused("I do not have that guess.", "bad_input")
    store.put("decision", {"came_true": came_true}, id=id, by=ctx["agent"]); return {"say": f"Noted: {'it came true' if came_true else 'it did not'}. You were {g['sure']}% sure."}


# ------------------------------------------------------------------ 3. cards that come back until he knows them
STEPS = (1, 3, 7, 16, 35, 90)                                                    # days until a card he knew comes back
def _card(front, back, by, source): return store.put("memory", {"title": front[:300], "back": back[:600], "card": True, "box": 0, "due": today()}, key=f"card:{front.lower().strip()[:300]}", source=source, by=by)


@tool("cards_make", "Make five quiz cards about something you want to know by heart", "Missions and memory", "write", {"topic": T(200)}, need=["topic"], ready=AI, hear=[r"(?:make|give) me (?:quiz |flash ?)?cards (?:about|on|for) (?P<topic>.+)", r"quiz me later (?:about|on) (?P<topic>.+)"])
def cards_make(ctx, topic):
    r = think(f"Make exactly five short quiz cards for learning this by heart: {topic}. Reply with one JSON array and nothing else: [{{\"q\": \"question, under 20 words\", \"a\": \"answer, under 25 words\"}}]. Only well-known facts you are sure of.", agent=ctx.get("agent")); m = re.search(r"\[.*\]", r["say"], re.S)
    if r["route"] == "kept": return r
    try: L = [(str(c["q"]).strip(), str(c["a"]).strip()) for c in json.loads(m[0])][:5]
    except (TypeError, ValueError, KeyError): L = []
    if not (L := [x for x in L if x[0] and x[1]]): raise Refused("The cards did not come back in a form I can use. Try again.")
    C = [_card(q, a, ctx["agent"], r["route"]) for q, a in L]; return {"say": f"{len(C)} cards about {topic}, written by {r['from'].split(' · ')[0]}, not checked against a book. Say: quiz me on my cards.", "ids": [c["id"] for c in C], "cards": [{"q": q, "a": a} for q, a in L]}


@tool("card_add", "Add one quiz card in your own words", "Missions and memory", "write", {"question": T(300), "answer": T(600)}, need=["question", "answer"], hear=[r"(?:new|add a) card:? (?P<question>.+?\?) (?P<answer>.+)"])
def card_add(ctx, question, answer): c = _card(question, answer, ctx["agent"], "you"); return {"say": "Card kept. It comes back today, then after 1, 3, 7, 16, 35 and 90 days when you know it.", "id": c["id"]}


@tool("card_next", "The next quiz card that is due", "Missions and memory", hear=[r"quiz me(?: on)?(?: my)? cards", r"next card"])
def card_next(ctx):
    L = sorted((c for c in store.find("memory", card=True, limit=2000) if c["due"] <= today()), key=lambda c: (c["box"], c["made"]))
    if not L: n = [c["due"] for c in store.find("memory", card=True, limit=2000)]; return {"say": f"No card is due. The next one comes on {min(n)}." if n else "You have no cards yet. Say: make me cards about something.", "left": 0}
    return {"say": L[0]["title"], "id": L[0]["id"], "back": L[0]["back"], "left": len(L)}


@tool("card_done", "Say if you knew the card", "Missions and memory", "write", {"id": T(60), "knew": {"type": "boolean"}}, need=["id", "knew"])
def card_done(ctx, id, knew):
    c = store.get(id)
    if not c or not c.get("card") or c["gone"]: raise Refused("I do not have that card.", "bad_input")
    box = min(c["box"] + 1, len(STEPS)) if knew else 0; due = after(STEPS[box - 1] if box else 1); store.put("memory", {"box": box, "due": due}, id=id, by=ctx["agent"]); return {"say": f"{'Good' if knew else 'It was: ' + c['back']}. It comes back on {due}.", "due": due}


# ------------------------------------------------------------------ 4. read it for me
@tool("read_for_me", "Read a long text for you: what it says, what it wants from you, what to watch for", "Research", params={"text": T(30000), "send": {"type": "boolean"}}, need=["text"], ready=AI, hear=[r"(?:read|sum up|summari[sz]e) this(?: for me)?:\s*(?P<text>[\s\S]{80,})"])
def read_for_me(ctx, text, send=False):
    return think("Read the text in the data for him. Line 1: what it is, in one sentence. Then up to three lines: what matters, with the exact numbers and dates it gives. Then a line starting 'You need to:' with what he has to do and by when, or 'nothing'. Then a line starting 'Careful:' with anything odd, costly or pushy in it, or leave it out.", text, "quick", ctx.get("agent"), send and not ctx.get("mission"))


# ------------------------------------------------------------------ 5. what one call is worth
@tool("call_worth", "What one sales call and one hour of calling is worth", "Agency", params={"setup": {"type": "number", "minimum": 0, "maximum": 1e5}, "care": {"type": "number", "minimum": 0, "maximum": 1e4}, "calls": {"type": "integer", "minimum": 1, "maximum": 300}}, hear=[r"what(?:'s| is) (?:one|a|each|my) (?:sales |cold )?call worth", r"what(?:'s| is) (?:an|one|my) hour of call(?:s|ing) worth"])
def call_worth(ctx, setup=1500, care=79, calls=20):
    A = json.loads((tools_sim.ROOT / "agency/pricing.json").read_text("utf-8"))["assumptions"]; per = A["dials_per_conversation"] * A["conversations_per_demo_view"] * A["demo_views_per_sale"]; stay = (1 - (1 - A["care_churn_per_month"]) ** 12) / A["care_churn_per_month"]
    first = (setup + care * stay) * (1 - A["stripe_fee"]); one = first / per; hour = 60 / A["minutes_per_call"]; U = tools_sim.usd
    return {"say": f"One call is worth about {U(one)}: a new client brings {U(first)} in the first year and takes about {per} calls. An hour of calling is about {U(one * hour)}, and {calls} calls about {U(one * calls)}, before the {A['hours_per_sale']} hours of building per sale. Those call rates are estimates until your own calls replace them.", "one": round(one, 2), "hour": round(one * hour, 2), "source": "agency/pricing.json, docs/AGENCY.md",
            "visual": {"kind": "bars", "title": "What calling is worth", "unit": "$", "data": {"items": [["1 call", round(one)], ["1 hour", round(one * hour)], [f"{calls} calls", round(one * calls)]]}, "from": "The agency price list and its call estimates"}}
