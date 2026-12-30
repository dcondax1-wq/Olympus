"""Ordinary talk that needs no AI: he is tired, he put his keys somewhere, he wants a reminder and has not said for what yet, he wants his notes about somebody gone, a stopwatch, how long until five.
Everything here is one plain answer or one short question back. Nothing is deleted for good: it is put away, and undo brings it back."""
import datetime as dt, re, time
from . import context, missions, store, tools, tools_daily as DA, tools_everyday as E, when as clock
from .tools import Refused, call, tool

ME, PLAN, PROJ, M = "Missions and memory", "Planning", "Projects and coding", "Mac and Olympus"; T, N = {"type": "string", "maxLength": 300}, {"type": "number"}; n_, join = E.n_, DA.join
def ask(say, tool_, slot, want="text", **args): return {"say": say, "ask": {"tool": tool_, "args": args, "slot": slot, "want": want, "choices": []}}


# ------------------------------------------------------------------ a reminder in pieces, and what is gone
@tool("remind_ask", "Set a reminder when only a part of it was said: asks for the rest", PLAN, "write", {"what": T, "when": T})
def remind_ask(ctx, what="", when=""):
    what = re.sub(r"^(?:to|about|that|remind me (?:to|about)) ", "", what.strip(" ."), flags=re.I)
    if what and not when and (w := clock.at(what)) and w.words and (rest := re.sub(re.escape(w.words), "", what, flags=re.I).strip(" ,.")): what, when = re.sub(r"\s+(?:at|on|in|by)$", "", rest), w.words
    if not what: return ask("What should I remind you of?", "remind_ask", "what", **({"when": when} if when else {}))
    if not when: return ask(f"When should I remind you {'about' if re.match('(?:the|my|our) ', what) else 'to'} {what}?", "remind_ask", "when", "time", what=what)
    return call("task_add", {"title": what, "due": when, "ring": "yes"}, ctx["agent"], ctx["mission"], ctx["step"])
@tool("notes_drop", "Put your notes about something away; undo brings them back", ME, "write", {"about": T}, need=["about"])
def notes_drop(ctx, about):
    W = context.words(about); L = [n for n in store.find("note", scope="real", limit=5000) if W and all(re.search(rf"\b{re.escape(w)}", f"{n.get('title')} {n.get('text') or ''}", re.I) for w in W)]
    if not L: raise Refused(f"There is no note about {about}.", "bad_input")
    if len(L) > 5 and not ctx.get("yes"): raise Refused(f"{len(L)} notes are about {about}. Name one of them, or say which day: that is too much to put away at once.", "bad_input")
    for n in L: store.drop(n["id"])
    return {"say": f"Put away: {n_(len(L), 'note')} about {about}: {join([missions.name(n)[:60] for n in L])}. Say undo to bring {'it' if len(L) == 1 else 'the last one'} back.", "count": len(L), "items": L}
@tool("project_away", "Put a project away: it stops showing up, everything in it stays findable", PROJ, "write", {"project": T}, need=["project"])
def project_away(ctx, project): r = call("project_state", {"project": project, "to": "archived"}, ctx["agent"], ctx["mission"], ctx["step"]); return {**r, "say": f"{r['say'].rstrip('.')}. I never delete a project for good: its files and notes stay where they are."} if r["ok"] else r
@tool("file_ask", "Add a file to a project: asks which file", PROJ, "write", {"project": T, "what": T}, need=["project"])
def file_ask(ctx, project, what=""):
    p = context.one("project", project, "project")
    if not what: return ask(f"Which file belongs to {p['title']}? Say its name, or drop it here.", "file_ask", "what", project=p["id"])
    return call("file_under", {"what": what, "project": p["id"]}, ctx["agent"], ctx["mission"], ctx["step"])
@tool("list_empty", "Clear a list; which one is asked when there are several", ME, "write", {"list": T})
def list_empty(ctx, list=""):
    L = [x for x in store.find("list", scope="real", limit=200) if x.get("items")]; k = list or (L[0]["title"] if len(L) == 1 else "")
    if k: return call("list_cross", {"item": "clear", "list": re.sub(r"^(?:my|your|the) | list$", "", k, flags=re.I)}, ctx["agent"], ctx["mission"], ctx["step"])
    n = len(store.find("task", scope="real", status="open", limit=500))
    if not L: return {"say": "No list has anything on it." + (f" Your {n_(n, 'open task')} {'stay' if n != 1 else 'stays'}: name one, and I take it off." if n else "")}
    raise Refused("Which list?", "which", slot="list", choices=[{"id": re.sub(r"^(?:my|your|the) | list$", "", x["title"], flags=re.I), "kind": "list", "title": x["title"]} for x in L[:6]], ask={"tool": "list_empty"})
@tool("list_last", "Read the list you used last", ME, "read", {})
def list_last(ctx):
    L = sorted(store.find("list", scope="real", limit=200), key=lambda x: -x["at"])
    if not L: raise Refused("There is no list yet. Say: add milk to my shopping list.", "bad_input")
    return call("list_read", {"list": re.sub(r"^(?:my|your|the) | list$", "", L[0]["title"], flags=re.I)}, ctx["agent"])


# ------------------------------------------------------------------ time
@tool("until_time", "How long until a time today or tomorrow", ME, "read", {"at": T}, need=["at"])
def until_time(ctx, at):
    w = clock.at(at if re.match(r"(?:at|noon|tom|tod)", at, re.I) else f"at {at}")
    if not w or w.day: return call("days_to", {"day": at}, ctx["agent"])
    n = round((w.start.timestamp() - time.time()) / 60); return {"say": f"{clock.length(n)} until {w.start.hour % 12 or 12}:{w.start:%M} {'AM' if w.start.hour < 12 else 'PM'}{'' if w.start.date() == dt.date.today() else ' tomorrow'}.", "minutes": n}
@tool("month_days", "How many days a month has", ME, "read", {"month": T, "year": N}, need=["month"])
def month_days(ctx, month, year=0):
    t = dt.date.today(); k = t.month - 1 if month.lower().startswith("this") else clock.MONTHS.index(month.lower()); y = int(year or 0) or t.year + (k + 1 < t.month); n = (dt.date(y + (k + 1) // 12, (k + 1) % 12 + 1, 1) - dt.date(y, k + 1, 1)).days; return {"say": f"{clock.MONTHS[k].capitalize()} {y} has {n} days.", "days": n}
@tool("stopwatch", "Start, stop or read a stopwatch", ME, "write", {"do": {**T, "enum": ["start", "stop", "show"]}})
def stopwatch(ctx, do="start"):
    a = store.meta("stopwatch") or 0; d = time.time() - a; say = f"{int(d // 3600)} h {int(d % 3600 // 60)} min" if d >= 3600 else f"{int(d // 60)} min {int(d % 60)} s" if d >= 60 else f"{d:.0f} seconds"
    if do == "start": store.meta("stopwatch", time.time()); return {"say": "Running. Say stop the stopwatch, and I tell you the time." + (f" The old one stood at {say}." if a else "")}
    if not a: raise Refused("No stopwatch is running. Say: start a stopwatch.", "bad_input")
    if do == "stop": store.meta("stopwatch", 0)
    return {"say": say + ("." if do == "stop" else ", still running."), "seconds": round(d)}


# ------------------------------------------------------------------ him and his things
@tool("my_name", "Keep your first name, or say it", ME, "write", {"name": T})
def my_name(ctx, name=""):
    if name: store.meta("my_name", name.strip(" .").title() if name.islower() else name.strip(" .")); return {"say": f"All right, {store.meta('my_name')}."}
    if n := store.meta("my_name"): return {"say": f"You are {n}."}
    raise Refused("You have not told me. Say: my name is, and your first name.", "bad_input")
@tool("put_down", "Remember where you put something", ME, "write", {"what": T, "where": T}, need=["what", "where"])
def put_down(ctx, what, where):
    k = re.sub(r"^(?:my|the|our) ", "", what.lower().strip()); r = store.put("place", {"title": f"{k}: {where.strip(' .')}", "what": k, "where": where.strip(" .")}, key=k, by="owner", source="said"); return {"say": f"I remember: {k}, {r['where']}.", "items": [r]}
@tool("put_where", "Where you put something, as you told me", ME, "read", {"what": T}, need=["what"])
def put_where(ctx, what):
    k = re.sub(r"^(?:my|the|our) ", "", what.lower().strip(" ?")); r = next((r for r in store.find("place", limit=2000) if r["what"] == k or set(context.words(k)) and set(context.words(k)) <= set(context.words(r["what"]))), None)
    if not r: raise Refused(f"You have not told me where {'your ' if not k.startswith('your ') else ''}{k} {'are' if k.endswith('s') else 'is'}. Next time say: I put my {k} in the drawer.", "bad_input")
    return {"say": f"{k[0].upper() + k[1:]}: {r['where']}. You told me {clock.say(r['at'])}.", "items": [r]}
@tool("wear", "What to wear, from the weather of your town", ME, "read", {})
def wear(ctx):
    r = call("weather", {}, ctx["agent"])
    if not r["ok"]: return r
    lo, hi, rain = r["day"]["low"], r["day"]["high"], r["day"]["rain"] or 0; w = "a warm coat, a hat and gloves" if hi < 40 else "a coat" if hi < 55 else "a jacket or a sweater" if hi < 68 else "light clothes, and a layer for the evening" if hi < 80 else "something light"
    return {"say": f"{w[0].upper() + w[1:]}{', and something against the rain' if rain >= 40 else ''}: {r['place']} has {lo:.0f} to {hi:.0f} degrees today.", "place": r["place"]}
FEEL = {"tired": "Then rest, if you can. Say: set a timer for 20 minutes, and I wake you.", "sick": "I am sorry. Rest; say what is due today, and I show you what can wait.", "sad": "I am sorry. If you want to tell me about it, I listen. Is there somebody you would like to call?", "stressed": "One thing at a time. Say: what should I do first.", "happy": "Good to hear."}
@tool("feeling", "A kind and useful word when you say how you are", ME, "read", {"how": T}, need=["how"])
def feeling(ctx, how):
    k = next((k for k, w in (("tired", "tired|exhausted|sleepy|worn"), ("sick", "sick|ill|unwell"), ("stressed", "stress|overwhelm|anxious|nervous|behind|too much"), ("sad", "sad|lonely|down|upset|depress"), ("happy", "happy|great|good|excited|proud|fine|okay|ok|well")) if re.search(w, how, re.I)), "stressed"); return {"say": FEEL[k]}
WORD = ((r"h+m+|u+h+m*|e+h+|let me think|give me a (?:second|moment|minute)", "Take your time."), (r"shut up|be quiet|quiet|hush|silence|stop talking|enough", "All right, I am quiet."), (r"wait|hold on|one (?:moment|second|sec)|just a (?:moment|second|minute)|hang on", "I wait."), (r"yes|yes please|yep|yeah|sure|do it", "Yes to what? Nothing waits for your yes right now."), (r"no|nope|nah", "All right."), (r"really|are you sure|is that true", "I say what is written here. Ask how do you know, and I show you where it is from."),
    (r"what do you mean|i do(?:n't| not) (?:understand|get it)|huh|what|explain that", "Sorry, that was not clear. Say again what you want, in your own words, and I ask when something is missing."), (r"go on|continue|tell me more|more|and|keep going", "That was all I have on it. Ask about one part by its name, and I look deeper."), (r"sorry|my bad|my mistake", "No harm done. Undo takes back the last thing."), (r"i love you|you(?:'re| are) (?:great|awesome|the best|amazing|funny)", "Thank you. I am here for that."), (r"bye|goodbye|see you|see you later|talk to you later", "See you. I keep watch."))
def word(text):
    """one small word while nothing is open"""
    t = re.sub(r"[.!?,]+", " ", text.lower()); t = " ".join(re.sub(r"\b(?:jarvis|friday|edith)\b", " ", t).split()); return next((s for h, s in WORD if re.fullmatch(h, t)), None)


W_ = r"[\w' -]+?"; DAY_T = r"\d{1,2}(?::\d\d)? ?(?:[ap]\.?m\.?|o'?clock)|\d{1,2}:\d\d|noon|midnight"
_new = [(re.compile(rf"^(?:{p})$", re.I), t, a) for p, t, a in (
    (r"(?:set|add|make|create|i need)(?: me)? (?:a |another |the )?(?:new )?reminder (?:(?:for|at|on) )?(?P<when>.*?\b(?:\d|tomorrow|tonight|noon|day\b).*?) (?:to|for|that|about) (?P<what>.+)|(?:set|add|make|create|i need)(?: me)? (?:a |another |the )?(?:new )?reminder (?:to|that|about) (?P<what2>.+)", "remind_ask", {}),
    (r"(?:set|add|make|create|i need|give me)(?: me)? (?:a |another |the )?(?:new )?reminder(?: (?:for|at|on) (?P<when>(?!.* to \w).+))?|remind me(?: (?P<when2>(?:tomorrow|tonight|at \d{1,2}(?::\d\d)?(?: ?[ap]\.?m\.?)?|in \d+ \w+)))?", "remind_ask", {}),
    (r"(?:delete|remove|forget|erase|throw away|get rid of) (?:all )?(?:my |the )?notes? (?:about|on|of|for|with) (?P<about>.+)", "notes_drop", {}),
    (rf"(?:delete|remove|erase|get rid of) (?:the |my )?(?P<project>{W_}) project|(?:delete|remove|erase) (?:the |my )?project (?P<project2>.+)", "project_away", {}), (r"(?P<project>this|the|that) project is (?:finished|done|complete|completed|over)", "project_close", {"project": ""}),
    (rf"(?:add|put|attach|save) (?:a|another|some) files? (?:to|in|into|under|with) (?:the |my )?(?P<project>{W_})(?: project)?", "file_ask", {}),
    (r"(?:clear|empty|wipe) (?:my |the |this )?list|(?:clear|empty) my lists", "list_empty", {}), (r"(?:what(?:'s| is) on|show(?: me)?|read(?: me)?|open) (?:the|my) list", "list_last", {}),
    (rf"how (?:long|much time|many (?:hours|minutes))(?: is it| do i have| left)?(?: left)? (?:until|till|before|to) (?P<at>{DAY_T})", "until_time", {}),
    (rf"how many days (?:are (?:there )?|does |has )?(?:in )?(?P<month>{'|'.join(clock.MONTHS)}|this month)(?: (?P<year>\d{{4}}))?(?: have)?", "month_days", {}),
    (r"(?:start|begin|run) (?:a |the |my )?stop ?watch", "stopwatch", {"do": "start"}), (r"(?:stop|end) (?:the |my )?stop ?watch", "stopwatch", {"do": "stop"}), (r"(?:show|check|read|how (?:long|much) is(?: on)?)(?: me)? (?:the |my )?stop ?watch", "stopwatch", {"do": "show"}),
    (r"my (?:first )?name is (?P<name>[^\W\d_][\w'-]{1,30})|(?:call me|i(?:'m| am) called) (?P<name2>[A-Z][\w'-]{1,30})", "my_name", {}), (r"what(?:'s| is) my name|who am i|do you know (?:my name|who i am)", "my_name", {}),
    (rf"i (?:just )?(?:put|left|placed|hid|parked|stored) (?P<what>(?:my|the|our) {W_}) (?P<where>(?:in|on|at|under|behind|next to|by|with|near|inside|beside) .+)", "put_down", {}), (rf"where(?: did i (?:put|leave|park|hide|store)|(?:'s| is| are)) (?P<what>my (?!mac\b|computer\b|phone number|data\b|records\b|money\b){W_})", "put_where", {}),
    (r"what (?:should|do|can) i wear(?: today| now| outside)?|do i need (?:a )?(?:coat|jacket)(?: today)?", "wear", {}),
    (r"i(?:'m| am| feel)(?: (?:so|very|really|a bit|a little|kind of|pretty))? (?P<how>tired|exhausted|sleepy|sick|ill|unwell|stressed(?: out)?|overwhelmed|anxious|nervous|sad|lonely|down|upset|depressed|happy|great|excited|proud|fine|okay|ok)", "feeling", {}), (r"i(?:'m| am)(?: (?:so|very|really))? hungry", "meals_find", {}),
    (r"(?:what|how much) (?:did|have) i (?:spend|spent) (?:on|for) (?P<what>.+?)(?: (?:in |during )?(?P<month>this week|last week|this month|last month|this year))?", "spent_on", {}), (r"make (?:a |me a )?(?:list|plan) of (?:the )?things (?:to do|i have to do)(?: today)?", "today", {}),
)]
FIRST = {"stopwatch", "until_time", "put_where", "my_name", "list_empty", "remind_ask", "notes_drop", "file_ask", "project_away"}
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_talk"]
def early_talk(text): return E.everyday(text, [x for x in _new if x[1] in FIRST])
tools.EARLY.append(early_talk)
E.SAY += [x for x in _new if not any(x[0].pattern == y[0].pattern for y in E.SAY)]
