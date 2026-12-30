"""The agency's marketing desk: a month planned round one offer, posts spaced and adapted, links tagged and looked at, claims checked, results compared fairly. Nothing here posts, sends or spends.
Every number comes from what he typed, a file or a page that was read; a missing one is said to be missing."""
import collections, datetime as dt, html, math, pathlib, re, time, urllib.parse
from . import connections as C, context as X, store, tools_accounts as A, web, when as clock
from .tools import Refused, call, tool

AG, T, DAY = "Agency", {"type": "string", "maxLength": 400}, 86400
n_, day = A._n, lambda d: clock.say(dt.datetime.combine(d, dt.time()), False) if isinstance(d, dt.date) and not isinstance(d, dt.datetime) else clock.say(d)
iso = lambda s: dt.date.fromisoformat(s[:10]) if s else None
STOP = set("the a an and or of for to in on at is are was were be this that with your our you we it its as by from new how what why when all more most can will into about than then have has had not but they them their one two get gets make made".split())
stem = lambda w: re.sub(r"(?:(?:er)?(?:ing|ed)|ers?|es|s|e)$", "", w); bag = lambda s: {stem(w) for w in re.findall(r"[a-z]{3,}", str(s or "").lower()) if w not in STOP}
def his(kind, **k): p = X.project(); return store.find(kind, scope="real", limit=2000, **({"client": p["client"]} if p and p["client"] else {}), **k)
def it(q, kinds, what, ok=lambda r: True):
    """the record "this post", "the launch", "these campaigns" points at: what he has open first, then the newest"""
    q = (q or "").strip(" .?!"); bare = not q or re.fullmatch(r"(?:(?:the|this|that|these|my|our)\b ?)*(?:last |newest |current )?(?:post|posts|launch|feature|article|campaigns?|plan|text|draft|report|caption|one|it|page|copy|offer)?", q, re.I)
    if not bare:
        if L := [r for r in X.named(q, kinds) if ok(r)]: return L
    L = [r for r in X.pointed("this one", kinds) or [] if ok(r)] if bare else []
    L = L or sorted((r for k in kinds for r in his(k) if ok(r)), key=lambda r: -r["at"]) if bare else L
    if not L: raise Refused(f"I have no {what} here" + (f" called {q}" if not bare else "") + f". Open it, or paste it as a note first.", "bad_input")
    return L
text_of = lambda r: str(r.get("text") or r.get("body") or r.get("notes") or "")
posts = lambda **k: [d for d in his("draft", type="post", **k)]
def camp(q=""): return it(q, ("campaign",), "campaign")[0]
def offer_on(c, d): return not c.get("offer_ends") or d <= iso(c["offer_ends"])


# ------------------------------------------------------------------ the plan
@tool("campaign_note", "Write down what a campaign is about: the offer, until when, for whom, where, and the goal", AG, "write", {"title": T, "offer": T, "until": T, "audience": T, "channels": T, "goal": T}, need=["offer"],
      hear=[r"(?:our|my|the) offer is (?P<offer>.+?)(?: until (?P<until>[\w ,]+?))?(?: for (?P<audience>.+?))?(?: on (?P<channels>(?:instagram|facebook|linkedin|x|tiktok|youtube|email|newsletter)[\w, ]*))?(?:[,;.] (?:the |our )?goal(?: is)? (?P<goal>.+))?$"])
def campaign_note(ctx, offer, title="", until="", audience="", channels="", goal=""):
    e = clock.at(until, dt.datetime.now().astimezone()) if until else None; p = X.project(); ch = [c for c in C.BY if C.BY[c].get("social") and re.search(rf"\b{c}\b", channels, re.I)] + [w for w in ("email", "newsletter") if w in channels.lower()]
    if until and not e: raise Refused(f"I do not understand the end \"{until}\". Say a date.", "bad_input")
    r = store.put("campaign", {"title": title or offer[:60], "offer": offer, "offer_ends": e.start.date().isoformat() if e else "", "audience": audience, "channels": ch, "goal": goal, "status": "active"}, key=(title or offer).lower()[:80], client=p["client"] if p else "", source="said", by="owner"); return {"say": f"Campaign noted: {offer}" + (f", until {day(e.start.date())}" if e else ", no end date") + (f", for {audience}" if audience else "") + (f", on {', '.join(ch)}" if ch else "") + ".", "id": r["id"], "campaign": r}
ANGLE = (("the problem", "Name one thing {who} struggle with, in their own words.", "comments"), ("show the work", "One real screen or photo of the work, and what changed.", "saves"), ("the offer", "{offer}. Say what is in it, what it costs and how to start.", "requests"), ("a question", "Ask {who} one thing they can answer in a line.", "comments"), ("how it goes", "The steps from first message to finished, in order.", "visits"), ("a common mistake", "One mistake {who} can fix today without us.", "saves"), ("an answer", "Answer the question that came up most on calls.", "visits"))
@tool("content_plan", "Plan a month of posts round one offer: day, channel, angle and goal of each", AG, "write", {"campaign": T, "weeks": {"type": "integer", "minimum": 1, "maximum": 8}}, hear=[r"plan (?:me )?(?:a|one|the|next) month(?:'s)?(?: worth)? of (?:agency |marketing |social )?(?:content|posts)(?: for (?P<campaign>.+))?"])
def content_plan(ctx, campaign="", weeks=4):
    c = camp(campaign); ends = iso(c.get("offer_ends")); ch = c.get("channels") or list(dict.fromkeys(a["platform"] for a in his("account"))) or ["linkedin"]; who = c.get("audience") or "our customers"; d0 = dt.date.today() + dt.timedelta(1); D = [d0 + dt.timedelta(i) for i in range(weeks * 7) if (d0 + dt.timedelta(i)).weekday() in (0, 2, 4)]; L, k = [], 0
    last = max((d for d in D if ends and d <= ends), default=None)
    for i, d in enumerate(D):
        on = offer_on(c, d); a = ("last days of the offer", "{offer}. It ends " + day(ends) + ".", "requests") if last and d == last else ANGLE[k % len(ANGLE)]
        while a[0] == "the offer" and not on: k += 1; a = ANGLE[k % len(ANGLE)]
        k += a in ANGLE; L.append({"day": d.isoformat(), "channel": ch[i % len(ch)], "angle": a[0], "what": a[1].format(who=who, offer=c["offer"]), "goal": a[2], "offer": a[2] == "requests"})
    r = store.put("plan", {"title": f"Content for {c['title']}", "type": "content", "campaign": c["id"], "items": L, "status": "draft"}, key=f"content:{c['id']}", client=c["client"], by=ctx["agent"]); store.link(r["id"], c["id"], "about"); after = [x for x in L if ends and iso(x["day"]) > ends]
    return {"say": f"{len(L)} posts in {weeks} weeks for {who}: Monday, Wednesday, Friday on {', '.join(ch)}." + (f" Goal: {c['goal']}." if c.get("goal") else " No goal is written down: say for example, the goal is 5 calls.") + (f" The offer ends {day(ends)}: the last post with it is {day(last)}, and the {len(after)} after it do not mention it." if after else "") + " First: " + "; ".join(f"{day(iso(x['day']))} {x['angle']}" for x in L[:3]) + ". It is a plan, nothing is written or posted yet.", "plan": r["id"], "items": L}


def local(t): x = dt.datetime.fromisoformat(t).astimezone(); return x
def zone(): return dt.datetime.now().astimezone().tzname()
@tool("posts_space", "Spread posts over a number of days: local time, whose account, and what has to come first", AG, "write", {"days": T}, hear=[r"(?:space|spread|schedule) (?:out )?(?:these|the|my|those) posts (?:across|over) (?P<days>.+)"])
def posts_space(ctx, days="two weeks"):
    m = clock.minutes(days) if re.search(r"day|week", days) else None; n = round(m / 1440) if m else {"a": 1, "one": 1, "two": 2, "three": 3, "four": 4}.get(days.split()[0], 2) * (7 if "week" in days else 1); P = [d for d in posts() if d["status"] in ("draft", "planned")]
    if not P: raise Refused("There are no post drafts to spread.", "not_ready")
    by = {d["id"]: d for d in P}; order, seen = [], set()
    def put(d, path=()):
        if d["id"] in seen: return
        if d["id"] in path: raise Refused(f"{d['title']} waits for itself. Tell me which one goes first.", "bad_input")
        for a in d.get("after") or []:
            if a in by: put(by[a], (*path, d["id"]))
        seen.add(d["id"]); order.append(d)
    for d in sorted(P, key=lambda d: (d["when"] or "9", d["made"])): put(d)
    start = dt.datetime.now().astimezone().replace(hour=10, minute=0, second=0, microsecond=0) + dt.timedelta(1); step = max(1, n // len(order)) if len(order) <= n else 1; busy, same, L, prev = {}, 0, [], None
    want = collections.Counter(local(d["when"]).isoformat(timespec="minutes") for d in P if d["when"]); clash = [w for w, k in want.items() if k > 1]
    for i, d in enumerate(order):
        t = start + dt.timedelta(i * n / len(order) // 1 if len(order) <= n else i * n / len(order)); t = t.replace(hour=10)
        while (t.date(), d["account"]) in busy or (t in busy) or prev and t <= prev: t += dt.timedelta(hours=3) if t.hour < 16 and (t.date(), d["account"]) not in busy else dt.timedelta(1); same += 1
        busy[t] = busy[t.date(), d["account"]] = 1; prev = t; store.put("draft", {"when": t.isoformat(timespec="minutes"), "status": "planned"}, id=d["id"], by=ctx["agent"]); L.append({"id": d["id"], "title": d["title"], "when": t.isoformat(timespec="minutes"), "account": d["handle"], "owner": d["client"] or "yours", "after": [by[a]["title"] for a in d.get("after") or [] if a in by]})
    return {"say": f"{n_(len(L), 'post')} over {n} days, times in {zone()}: " + "; ".join(f"{day(local(x['when']))} {x['account']} ({x['title'].split(': ')[-1]}{', after ' + x['after'][0].split(': ')[-1] if x['after'] else ''})" for x in L[:6]) + "." + (f" {n_(len(clash), 'time')} had two posts: I moved one of them." if clash else "") + " You post them yourself; I only plan.", "items": L, "clash": clash}
@tool("post_after", "Say that one post has to come after another", AG, "write", {"post": T, "first": T}, need=["post", "first"], hear=[r"post (?P<post>.+?) (?:only )?after (?P<first>.+)"])
def post_after(ctx, post, first):
    a, b = (it(q, ("draft",), "post", lambda r: r.get("type") == "post")[0] for q in (post, first)); store.put("draft", {"after": sorted({*(a.get("after") or []), b["id"]})}, id=a["id"], by="owner"); return {"say": f"{a['title'].split(': ')[-1]} comes after {b['title'].split(': ')[-1]}."}


# ------------------------------------------------------------------ the same thing in other shapes
SHAPE = {"instagram": ("reel", "picture"), "facebook": ("video", "picture", "text"), "linkedin": ("document", "picture", "text", "video"), "x": ("text", "picture", "video"), "tiktok": ("video",), "youtube": ("video", "short")}
FMT = {"video": ("video", "reel", "short"), "picture": ("picture",), "text": ("text", "picture")}
def cut(s, n): s = s.strip(); return s if len(s) <= n else s[:n - 1].rsplit(" ", 1)[0].rstrip(" ,.;:") + "…"
@tool("launch_adapt", "Write one launch for several platforms: a different draft each, with the link to where the facts come from", AG, "write", {"what": T, "platforms": T}, hear=[r"adapt (?P<what>(?:this|the|my|our) .+?|.+? launch) (?:for|to) (?P<platforms>.+)"])
def launch_adapt(ctx, what="this launch", platforms="three platforms"):
    r = it(what, ("campaign", "note", "draft"), "launch")[0]; acc = {a["platform"]: a for a in his("account")}; W = [p for p in C.BY if C.BY[p].get("social") and re.search(rf"\b{p}\b", platforms, re.I)]; n = next((v for k, v in {"two": 2, "three": 3, "four": 4, "five": 5, "all": 6}.items() if k in platforms), 3); W = W or [*acc, *(p for p in ("instagram", "linkedin", "x", "facebook") if p not in acc)][:n]
    src = r.get("url") or web.url_of(text_of(r)) or ""; what_ = r.get("offer") or r.get("title") or ""; S = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text_of(r)) if len(s.strip()) > 8 and not re.fullmatch(r"https?://\S+", s.strip())] or [f"{what_}."]; fmt = r.get("format") or ("video" if re.search(r"\bvideo|clip|reel\b", text_of(r), re.I) else "picture"); out, miss = [], []
    for p in W:
        a, lim = acc.get(p), C.BY[p]["limit"]; can = (a or {}).get("formats") or SHAPE[p]; use = next((f for f in FMT[fmt] if f in can), None); alt = None if use else can[0]; name = C.BY[p]["name"]
        if alt: miss.append(f"{name} {'(' + a['handle'] + ') ' if a else ''}has no {fmt} here, so that one is made for {alt}")
        t = {"x": cut(S[0], lim - 26) + (f" {src}" if src else ""), "linkedin": f"{what_}\n\n" + "\n".join(f"• {s}" for s in S[:5]) + (f"\n\nMore: {src}" if src else ""), "instagram": f"{S[0]}\n\n" + " ".join(S[1:4]) + ("\n\nThe link is in the profile." if src else ""), "facebook": " ".join(S[:4]) + (f"\n\n{src}" if src else ""), "tiktok": cut(f"{S[0]} Watch to the end for how it works.", 150), "youtube": f"{what_}\n\n" + "\n".join(S) + (f"\n\nLink: {src}" if src else "")}[p]
        d = store.put("draft", {"type": "post", "title": f"{name}{' ' + a['handle'] if a else ''}: {r.get('title', '')[:60]}", "text": t.strip()[:lim], "campaign": r.get("title", "")[:80], "when": "", "account": a["id"] if a else "", "platform": p, "handle": a["handle"] if a else "", "status": "draft", "shape": use or alt, "facts": r["id"], "link": src}, key=f"adapt:{r['id']}:{p}", client=r["client"], source=src or r["id"], by=ctx["agent"]); store.link(d["id"], r["id"], "about"); out.append(d)
    no = [C.BY[p]["name"] for p in W if p not in acc]
    return {"say": f"{n_(len(out), 'draft')}, each its own: " + "; ".join(f"{C.BY[d['platform']]['name']} ({d['shape']}, {len(d['text'])} characters)" for d in out) + "." + (f" {'. '.join(miss)}." if miss else "") + (f" Every one uses only the facts in \"{r.get('title', '')[:60]}\"" + (f" and points to {src}." if src else "; there is no link in it.")) + (f" No account is listed for {', '.join(no)} yet." if no else "") + " Nothing is posted.", "drafts": [{k: d[k] for k in ("id", "title", "text", "shape", "platform", "link")} for d in out], "missing": miss}
PLAYS = {"mp4", "mov", "webm", "png", "jpg", "jpeg", "webp", "gif"}
@tool("demo_script", "Turn a feature into a short demo: shots, captions and words on the screen, second by second", AG, "write", {"what": T, "seconds": {"type": "integer", "minimum": 10, "maximum": 180}}, hear=[r"turn (?P<what>(?:this|the|that) .+?) into an? (?:short |quick )?(?:demo|clip|video)"])
def demo_script(ctx, what="this feature", seconds=30):
    r = it(what, ("note", "task", "project", "campaign"), "feature")[0]; S = [re.sub(r"^\s*(?:\d+[.)]|[-*•])\s*", "", s).strip(" .") for s in re.split(r"\n+|(?<=[.!?])\s+", text_of(r) or r.get("why", "")) if len(s.strip()) > 6][:5] or [r["title"]]; A_ = [store.get(x) for x in r.get("assets") or []] or store.linked(r["id"], kind="asset"); bad = [(a, "its file type does not play in a clip") for a in A_ if a and a["title"].rsplit(".", 1)[-1].lower() not in PLAYS] + [(a, "nobody wrote down that we may use it") for a in A_ if a and not a.get("rights")]; good = [a for a in A_ if a and a["id"] not in {b["id"] for b, _ in bad}]
    each = max(3, (seconds - 6) // len(S)); shots = [{"from": 0, "to": 3, "picture": "The finished result, full screen", "words": cut(r["title"], 40), "caption": f"This is {r['title']}."}]
    for i, s in enumerate(S): a = shots[-1]["to"]; shots.append({"from": a, "to": a + each, "picture": good[i]["title"] if i < len(good) else "Screen recording of this step", "words": cut(s, 34), "caption": s + "."})
    a = shots[-1]["to"]; shots.append({"from": a, "to": a + 3, "picture": "The name and the address, nothing else", "words": "Try it", "caption": "The link is below."}); body = "\n".join(f"{x['from']:>3} to {x['to']} s | {x['picture']} | on screen: {x['words']} | caption: {x['caption']}" for x in shots)
    d = store.put("draft", {"title": f"Demo: {r['title']}", "type": "script", "text": body, "status": "draft", "shots": shots}, key=f"demo:{r['id']}", client=r["client"], source=r["id"], by=ctx["agent"]); store.link(d["id"], r["id"], "about")
    return {"say": f"A demo of {shots[-1]['to']} seconds in {len(shots)} shots. " + " ".join(f"{x['from']} s: {x['words']}." for x in shots[:4]) + "".join(f" I left out {a['title']}: {w}. That shot is a screen recording instead." for a, w in bad[:2]) + " Every shot also reads without sound.", "draft": d["id"], "shots": shots, "left_out": [a["id"] for a, _ in bad]}
SIZES = {"instagram": [("profile", 1080, 1080, (0, 0, 1080, 1080), True)], "facebook": [("profile", 720, 720, (0, 0, 720, 720), True), ("cover", 1640, 624, (180, 24, 1280, 576), False)], "linkedin": [("profile", 800, 800, (0, 0, 800, 800), False), ("cover", 2256, 382, (480, 30, 1700, 322), False)], "x": [("profile", 800, 800, (0, 0, 800, 800), True), ("header", 1500, 500, (320, 60, 1100, 340), False)], "youtube": [("profile", 800, 800, (0, 0, 800, 800), True), ("banner", 2560, 1440, (507, 508, 1546, 424), False)], "tiktok": [("profile", 720, 720, (0, 0, 720, 720), True)]}
def fit(w, h, box, ring):
    """the biggest size of a w x h logo that stays inside the part every device shows -> (w, h, x, y)"""
    x, y, W, H = box; k = min(W * .84 / w, H * .84 / h, (.84 * min(W, H) / math.hypot(w, h)) if ring else 9e9); return w * k, h * k, x + (W - w * k) / 2, y + (H - h * k) / 2
@tool("profile_graphics", "Matching profile pictures and covers for every platform, with the name inside the part that is always seen", AG, "write", {"name": T, "colour": T, "logo_w": {"type": "number"}, "logo_h": {"type": "number"}}, hear=[r"(?:prepare|make|build) (?:me )?(?:the )?matching profile (?:graphics|pictures|images)(?: for (?P<name>.+))?"])
def profile_graphics(ctx, name="", colour="#7c4dff", logo_w=0, logo_h=0):
    from agency.os import leads as L
    p = X.project(); name = name or (p or {}).get("title") or L.profile().get("name") or ""; logo = next((a for a in his("asset") if re.search(r"logo", a["title"], re.I)), None); W = list(dict.fromkeys(a["platform"] for a in his("account"))) or ["instagram", "linkedin", "x"]
    if not name: raise Refused("Under which name? Say: make matching profile graphics for ...", "bad_input")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", colour): raise Refused("Give the colour like #7c4dff.", "bad_input")
    lw, lh = logo_w or (logo or {}).get("w") or 0, logo_h or (logo or {}).get("h") or 0; short = "".join(w[0] for w in re.findall(r"[A-Za-z0-9]+", name))[:3].upper(); to = store.home() / "exports" / f"graphics-{re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')}"; to.mkdir(parents=True, exist_ok=True); out, moved = [], []
    for pl in W:
        for what, w, h, box, ring in SIZES[pl]:
            word = short if w == h else name; bw, bh = (lw, lh) if lw and lh else (len(word) * .62, 1.0); a, b, x, y = fit(bw, bh, box, ring); cx, cy = x + a / 2, y + b / 2
            if lw and lh and (lw > box[2] or lh > box[3] or ring and math.hypot(lw, lh) > min(box[2], box[3])): moved.append(f"{C.BY[pl]['name']} {what}")
            inner = f'<image href="{html.escape(logo["title"])}" x="{x:.0f}" y="{y:.0f}" width="{a:.0f}" height="{b:.0f}"/>' if lw and lh and logo else f'<text x="{cx:.0f}" y="{cy:.0f}" text-anchor="middle" dominant-baseline="central" font-family="Inter,Helvetica,Arial,sans-serif" font-weight="700" font-size="{min(b, h * .5):.0f}" textLength="{a:.0f}" lengthAdjust="spacingAndGlyphs" fill="#fff">{html.escape(word)}</text>'
            f = to / f"{pl}-{what}.svg"; f.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><defs><radialGradient id="g" cx="50%" cy="40%" r="75%"><stop offset="0" stop-color="{colour}"/><stop offset="1" stop-color="#07060d"/></radialGradient></defs><rect width="{w}" height="{h}" fill="#07060d"/><rect width="{w}" height="{h}" fill="url(#g)" opacity=".55"/>{inner}</svg>', encoding="utf-8")
            out.append({"platform": pl, "what": what, "size": [w, h], "safe": list(box), "ring": ring, "put": [round(v) for v in (x, y, a, b)], "file": str(f)})
    return {"say": f"{n_(len(out), 'picture')} for {name}, one look, in {to.name}: " + ", ".join(f"{C.BY[o['platform']]['name']} {o['what']} {o['size'][0]}×{o['size'][1]}" for o in out[:7]) + "." + (f" The logo is wider than what {', '.join(moved)} shows, so I made it smaller there and nothing is cut off." if moved else " The name sits inside the part that phones and round crops always show."), "items": out, "folder": str(to), "shrunk": moved}


# ------------------------------------------------------------------ what we may use, which words, which link
@tool("asset_until", "Write down until when, and where, we may use a picture or a clip", AG, "write", {"asset": T, "until": T}, need=["asset", "until"], hear=[r"(?:the )?(?:license|licence|rights?) (?:of|for|on) (?P<asset>.+?) (?:ends?|runs? out|expires?)(?: on)? (?P<until>.+)"])
def asset_until(ctx, asset, until):
    a = it(asset, ("asset",), "picture")[0]; e = clock.at(until, dt.datetime.now().astimezone())
    if not e: raise Refused("Say the date.", "bad_input")
    store.put("asset", {"until": e.start.date().isoformat()}, id=a["id"], by="owner"); return {"say": f"{a['title']}: usable until {day(e.start.date())}."}
def may(a, on=None):
    """why a picture may not be used on that day, or "" """
    r, u = str(a.get("rights") or ""), a.get("until"); on = on or dt.date.today()
    return "nobody wrote down that we may use it" if not r.strip() else "it is marked as not for publishing" if re.search(r"\b(?:not|no|only internal|internal only|do not)\b.*\b(?:publish|public|use|internal)", r, re.I) else f"the license ended {day(iso(u))}" if u and iso(u) < dt.date.today() else f"the license ends {day(iso(u))}, before the day it goes out" if u and iso(u) < on else ""
@tool("assets_ok", "Which pictures and clips we may still publish, and which licenses end soon", AG, "read", hear=[r"(?:which|what) (?:assets?|pictures?|images?|photos?|clips?|media) (?:can|may) (?:we|i) (?:still )?(?:publish|use|post)"])
def assets_ok(ctx):
    L, P = his("asset"), posts()
    if not L: raise Refused("There is no picture in the library.", "not_ready")
    plan = {a: min(iso(d["when"]) for d in P if d["when"] and a in (d.get("media") or [])) for a in {m for d in P if d["when"] for m in d.get("media") or []}}; R = [{"id": a["id"], "title": a["title"], "why": may(a, plan.get(a["id"])), "until": a.get("until", ""), "goes_out": plan[a["id"]].isoformat() if a["id"] in plan else ""} for a in L]; ok = [r for r in R if not r["why"]]; no = [r for r in R if r["why"]]; soon = [r for r in ok if r["until"] and (iso(r["until"]) - dt.date.today()).days <= 30]
    return {"say": f"{len(ok)} of {len(R)} may go out: {', '.join(r['title'] for r in ok[:6]) or 'none'}." + "".join(f" Not {r['title']}: {r['why']}" + (f" (planned for {day(iso(r['goes_out']))}). Swap it or move the post." if r["goes_out"] and "before the day" in r["why"] else ".") for r in no[:5]) + "".join(f" {r['title']} runs out {day(iso(r['until']))}." for r in soon[:3]), "usable": ok, "blocked": no}
@tool("popular_note", "Note terms that are popular right now, with where he saw them", AG, "write", {"terms": T, "source": T}, need=["terms"], hear=[r"popular (?:tags|terms|hashtags)(?: (?:on|from) (?P<source>\w+))?(?: are| right now are|:) (?P<terms>.+)"])
def popular_note(ctx, terms, source="you"): L = [w for w in re.split(r"[,\s]+(?:and )?#?|#", terms) if len(w) > 2]; store.put("note", {"title": "Popular terms", "type": "terms", "terms": L, "from": source, "text": ", ".join(L)}, key=f"terms:{source}", by="owner", source="said"); return {"say": f"{n_(len(L), 'popular term')} noted from {source}."}
@tool("tags_suggest", "Suggest tags that fit the offer, grouped by who they reach, each with where it comes from", AG, "read", {"what": T}, hear=[r"suggest (?:me )?(?:some )?(?:relevant |good )?(?:tags|hashtags)(?: for (?P<what>.+))?"])
def tags_suggest(ctx, what=""):
    r = next(iter(X.pointed("this one", ("draft", "campaign")) or []), None) if not what else None; r = r or it(what, ("campaign",) if not what and his("campaign") else ("campaign", "draft"), "campaign or post")[0]; c = store.get(r.get("facts") or "") or next((c for c in his("campaign") if r["kind"] == "draft" and c["title"] == r.get("campaign")), r); offer, who = f"{c.get('offer', '')} {c.get('title', '')} {text_of(r)}", c.get("audience", ""); mine = bag(f"{offer} {who}"); G = {"what it is": [], "who it is for": [], "used before": [], "popular and fitting": []}; tag = lambda w: "#" + re.sub(r"[^a-z0-9]", "", w.lower())
    real = lambda s: [x for x in re.findall(r"[a-z]{3,}", s.lower()) if x not in STOP]; two = lambda s: [a + b for a, b in zip(real(s), real(s)[1:])]
    G["what it is"] = [tag(w) for w in [*two(c.get("offer") or c.get("title", "")), *(x for x in re.findall(r"[a-z]{4,}", (c.get("offer") or c.get("title", "")).lower()) if x not in STOP)]][:5]; G["who it is for"] = [tag(w) for w in [*two(who), *re.findall(r"[a-z]{5,}", who.lower())]][:4]; G["used before"] = [t for t, _ in collections.Counter(h.lower() for d in posts() if d["id"] != r["id"] for h in re.findall(r"#\w+", d["text"]) if bag(h) & mine or any(m in h.lower() for m in mine if len(m) > 3)).most_common(4)]
    pop = [(w, n["from"]) for n in store.find("note", type="terms", limit=20) for w in n["terms"]]; fits = lambda w: bool(bag(w) & mine) or any(m in w.lower() for m in mine if len(m) > 3); G["popular and fitting"] = [tag(w) for w, _ in pop if fits(w)][:4]; no = [(w, s) for w, s in pop if not fits(w)]; seen = set()
    for k in G: G[k] = [t for t in dict.fromkeys(G[k]) if len(t) > 3 and not (t in seen or seen.add(t))]
    return {"say": ". ".join(f"{k.capitalize()}: {' '.join(v)}" for k, v in G.items() if v) + "." + (f" Left out although popular: {', '.join('#' + w for w, _ in no[:4])}, because our offer has nothing to do with {'it' if len(no) == 1 else 'them'}." if no else "") + " I have not measured how many people follow a tag.", "groups": G, "left_out": [w for w, _ in no], "for": r["id"]}
def his_url(q=""):
    if u := web.url_of(q): return u
    r = next((r for k in ("site", "project") for r in X.pointed("this one", (k,)) or [] if web.url_of(r.get("live") or r.get("url"))), None) or next((r for k in ("project", "site", "page") for r in his(k) if web.url_of(r.get("live") or r.get("url"))), None)
    if not r: raise Refused("Which address? Say it with the sentence.", "bad_input")
    return web.url_of(r.get("live") or r["url"])
MEDIUM = {"newsletter": "email", "email": "email", "mail": "email", "instagram": "social", "facebook": "social", "linkedin": "social", "x": "social", "tiktok": "social", "youtube": "video", "flyer": "print", "card": "print", "qr": "print"}
@tool("link_tag", "Make a link that tells where a visitor came from, and check that it opens", AG, "write", {"source": T, "url": T, "campaign": T}, need=["source"], hear=[r"track (?:the )?(?:traffic|visitors|visits|clicks) from (?:the |our |my )?(?P<source>\w+)(?: (?:to|on) (?P<url>\S+))?(?: for (?P<campaign>.+))?", r"(?:make|build) (?:a )?tagged link for (?:the |our |my )?(?P<source>\w+)(?: (?:to|on) (?P<url>\S+))?"])
def link_tag(ctx, source, url="", campaign=""):
    u = his_url(url); p = urllib.parse.urlsplit(u); q = urllib.parse.parse_qsl(p.query, keep_blank_values=True); old = [(k, v) for k, v in q if k.startswith("utm_") or k in ("gclid", "fbclid", "mc_cid", "mc_eid", "msclkid")]; keep = [(k, v) for k, v in q if (k, v) not in old]; c = next(iter(his("campaign")), None); slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40]; s = source.lower()
    new = [("utm_source", slug(s)), ("utm_medium", MEDIUM.get(s, "referral")), ("utm_campaign", slug(campaign or (c or {}).get("title") or dt.date.today().strftime("%Y-%m")))]; out = urllib.parse.urlunsplit(p._replace(query=urllib.parse.urlencode(keep + new)))
    try: r = web.read(out); up = r["ok"]; state = f"It opens{': ' + r['title'] if r['title'] else ''}." if up else f"Careful: the page answers with an error ({r['status']}). Do not send it yet."; end = r["url"]; lost = up and "utm_source=" not in end
    except Refused as e: up, state, lost, end = None, f"I could not open it: {e}", False, ""
    r = store.put("page", {"title": f"{source} link", "type": "tagged", "url": out, "to": urllib.parse.urlunsplit(p._replace(query=urllib.parse.urlencode(keep))), "tags": dict(new), "checked": time.time(), "up": up}, key=f"tag:{out}", client=(X.project() or {}).get("client", ""), by=ctx["agent"])
    return {"say": f"{out} . {state}" + (f" It already had tracking on it ({', '.join(f'{k}={v}' for k, v in old)}): I replaced that, so one visit is not counted for two sources, and kept the rest." if old else "") + (" The page sends visitors on and drops the tag on the way, so nothing would be counted. Use the end address." if lost else ""), "url": out, "up": up, "replaced": dict(old), "kept": dict(keep), "id": r["id"]}
@tool("link_preview", "What a link looks like when it is shared: the real title, words and picture", AG, "write", {"url": T}, hear=[r"(?:check|show)(?: me)? how (?:this|the|my|our) (?:link|page|url|site)(?: (?P<url>\S+\.\S+))? (?:will |would )?looks?(?: when.*)?"])
def link_preview(ctx, url=""):
    u = his_url(url); r = web.read(u); old = next(iter(store.find("page", type="preview", limit=1, url=u)), None)
    if not r["ok"]: raise Refused(f"The page answers with an error ({r['status']}), so a shared link would show nothing.", "not_ready")
    img, mark = {}, ""
    if r["image"]: img = web.get(r["image"]); mark = __import__("hashlib").sha256(img["body"]).hexdigest()[:16] if img["status"] < 400 else "dead"
    miss = [w for w, v in (("a title", r["title"]), ("a line about it", r["about"]), ("a picture", r["image"])) if not v]; stale = old and old.get("image") == r["image"] and old.get("mark") != mark and mark not in ("", "dead"); store.put("page", {"title": r["title"] or u, "type": "preview", "url": u, "image": r["image"], "mark": mark, "about": r["about"], "checked": time.time()}, key=f"preview:{u}", by=ctx["agent"])
    return {"say": f"Title: {cut(r['title'], 70) or 'none'}. Under it: {cut(r['about'], 120) or 'nothing'}. Picture: {r['image'] or 'none'}." + (f" Missing: {', '.join(miss)}." if miss else "") + (" The picture's address is dead, so an empty box shows." if mark == "dead" else "") + (f" The picture changed since {day(dt.date.fromtimestamp(old['checked']))}, but its address did not: the networks keep showing the old one. Give the new picture a new file name." if stale else "") + (" The title is longer than most places show." if len(r["title"]) > 70 else ""), "title": r["title"], "about": r["about"], "image": r["image"], "missing": miss, "stale": bool(stale), "dead": mark == "dead", "url": u}


# ------------------------------------------------------------------ the words: voice and proof
NUMS = lambda s: collections.Counter(re.sub(r"[,\s]", "", m).rstrip(".") for m in re.findall(r"\$?\d[\d,.]*\s?%?", s))
NAMES = lambda s: set(re.findall(r"(?<![.!?]\s)(?<!^)\b[A-Z][a-z]{2,}\b", s))
def guide(client):
    """the approved voice: the client's own guide, else ours -> (words, whose, examples)"""
    G = [r for k in ("style", "note", "file") for r in store.find(k, scope="real", limit=500, client=client) if re.search(r"\b(?:style|voice)\b.{0,10}\bguide\b|^voice\b|\bbrand voice\b", r.get("title", ""), re.I)]; E = [d["text"] for d in store.find("draft", scope="real", type="post", client=client, limit=200) if d.get("approved") or d["status"] == "posted"][:3]; return (text_of(G[0]) if G else ""), E
@tool("voice_rewrite", "Rewrite a text in the approved voice; prices, dates, names and promises stay as they are", AG, "write", {"what": T}, hear=[r"(?:rewrite|rephrase|put) (?P<what>this|(?:this|the|that|my) (?:post|text|draft|caption|copy)) in (?:the |our |my )?(?:approved |brand |right )?voice"])
def voice_rewrite(ctx, what="this"):
    from . import brain
    r = it(what, ("draft", "note"), "text", lambda r: text_of(r))[0]; old = text_of(r); g, E = guide(r["client"]); whose = r["client"] if g else ""
    if not g and r["client"] and not E: g0, E = guide(""); g, whose = g0, "ours" if g0 or E else ""
    elif not r["client"]: whose = "ours"
    if not g and not E: raise Refused("No approved voice is on file: no style guide and no approved post to learn from. Add a note called Voice guide, or approve one post.", "not_ready")
    a = brain.ask("Rewrite the text in this voice. Keep every number, price, date, name, promise and condition exactly, add no new claim, answer with the text only.", ctx["agent"], {"data": f"VOICE GUIDE:\n{g or '(none)'}\n\nAPPROVED EXAMPLES:\n" + "\n---\n".join(E) + f"\n\nTEXT:\n{old}", "kind": "quick"})
    if a["route"] in ("none", "kept", "refused"): raise Refused("Rewriting needs an AI, and none answered. Your text is unchanged.", "not_ready")
    new = a["say"].strip(); lost, more = NUMS(old) - NUMS(new), NUMS(new) - NUMS(old); gone = NAMES(old) - NAMES(new) - {w for w in NAMES(old) if w in new}
    if lost or more or gone: return {"say": "I did not take the rewrite: " + "; ".join(x for x in (f"it dropped {', '.join(lost)}" if lost else "", f"it added {', '.join(more)}" if more else "", f"it lost the name {', '.join(sorted(gone))}" if gone else "") if x) + ". Your text is unchanged.", "changed": False, "offered": new}
    d = store.put(r["kind"], {"text" if r.get("text") else "body": new, "voice": whose}, id=r["id"], by=ctx["agent"]); return {"say": f"In {whose + chr(39) + 's' if whose not in ('ours', '') else 'our'} voice{' from their own guide' if g and whose not in ('ours', '') else ''}: {cut(new, 400)} Numbers, dates and names are the same. The old text is one undo away.", "changed": True, "id": d["id"], "text": new, "old": old, "voice": whose}
@tool("stats_verify", "Check every number in a post against evidence on file, and mark what has none", AG, "read", {"what": T}, hear=[r"(?:verify|check|prove) (?:every|each|all|the) (?:statistics?|numbers?|figures?|claims?)(?: (?:in|of) (?P<what>.+))?"])
def stats_verify(ctx, what="this post"):
    r = it(what, ("draft", "note", "campaign"), "post", lambda r: text_of(r))[0]; S = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text_of(r)) if re.search(r"\d|\b(?:half|twice|double|most|every|always|best|fastest)\b", s, re.I)]; about = bag(f"{r.get('campaign', '')} {(store.get(r.get('facts') or '') or {}).get('offer', '')} {r.get('product', '')}"); E = [e for k in ("evidence", "source", "file") for e in store.find(k, scope="real", limit=3000)]; out = []
    if not S: return {"say": "There is no number or strong claim in it.", "items": []}
    for s in S:
        N = set(NUMS(s)); w = bag(re.sub(r"\d\S*", "", s)); best = None
        for e in E:
            t = " ".join(str(e.get(k) or "") for k in ("fact", "quote", "title", "text"))
            if N and not N & set(NUMS(t)) or len(bag(t) & w) < min(2, len(w)): continue
            of = str(e.get("product") or e.get("about") or ""); wrong = bool(of and (r.get("product") or r.get("campaign")) and not bag(of) & (about | w)); old = e.get("checked") and time.time() - C.epoch(e["checked"]) > 365 * DAY if isinstance(e.get("checked"), str) and e.get("checked") else False
            if best is None or best[1] and not wrong: best = (e, wrong, old, of)
        out.append({"claim": s, "state": "no evidence" if not best else "other product" if best[1] else "old" if best[2] else "proven", "evidence": best and best[0]["id"], "url": best and (best[0].get("url") or best[0].get("path") or ""), "about": best and best[3] or ""})
    ok = [o for o in out if o["state"] == "proven"]; line = lambda o: f"\"{cut(o['claim'], 90)}\": " + {"no evidence": "nothing on file proves it. Take it out or show me where it is from", "other product": f"the evidence is about {o['about']}, not this", "old": "the evidence is over a year old", "proven": f"proven by {o['url'] or 'a file here'}"}[o["state"]]
    return {"say": f"{len(ok)} of {n_(len(out), 'claim')} proven. " + ". ".join(map(line, sorted(out, key=lambda o: o["state"] == "proven")[:5])) + ".", "items": out, "ready": len(ok) == len(out)}


# ------------------------------------------------------------------ what is planned, what is out
sig = lambda d: [d["text"], sorted(d.get("media") or []), d["when"], d["account"]]
@tool("post_approve", "Say yes to exactly this version of a post. It is not posted: you post it yourself", AG, "write", {"what": T}, hear=[r"(?:approve|ok) (?P<what>(?:this|the|that) (?:post|caption))", r"(?P<what>this post) is (?:good|approved|fine)"])
def post_approve(ctx, what="this post"):
    d = it(what, ("draft",), "post", lambda r: r.get("type") == "post")[0]; d = store.put("draft", {"approved": {"what": sig(d), "at": time.time(), "version": d["rev"]}}, id=d["id"], by="owner"); return {"say": f"Approved: {d['title']}, exactly these words. If anything changes, it needs your yes again.", "id": d["id"]}
@tool("posts_scheduled", "The exact versions that are planned: account, words, media, time, and if you approved these very words", AG, "read", hear=[r"(?:show|list)(?: me)?(?: the)? exact (?:scheduled|planned) (?:versions?|posts?)", r"(?:show|list)(?: me)? (?:the |my )?(?:scheduled|planned) posts"])
def posts_scheduled(ctx):
    L = sorted((d for d in posts() if d["when"] and d["status"] != "posted"), key=lambda d: d["when"]); out = []
    for d in L:
        a = d.get("approved"); names = ("the words", "the picture", "the time", "the account"); ch = [n for n, x, y in zip(names, a["what"], sig(d)) if x != y] if a else []; out.append({"id": d["id"], "account": d["handle"], "platform": d["platform"], "when": d["when"], "text": d["text"], "media": [(store.get(m) or {}).get("title", m) for m in d.get("media") or []], "version": d["rev"], "state": "approved" if a and not ch else "changed" if a else "not approved", "changed": ch})
    if not L: raise Refused("No post has a time yet.", "not_ready")
    return {"say": " ".join(f"{day(local(o['when']))}, {o['account'] or o['platform']}: \"{cut(o['text'], 90)}\"{', with ' + ', '.join(o['media']) if o['media'] else ', no picture'}, version {o['version']}, " + {"approved": "approved.", "not approved": "not approved yet.", "changed": f"but {' and '.join(o['changed'])} changed after your yes. It needs a new one."}[o["state"]] for o in out[:5]), "items": out}
@tool("post_check", "Did a planned post really go out: the plan, what the platform said, and the live page", AG, "write", {"what": T}, hear=[r"did (?P<what>(?:this|the|that|my) (?:.+ )?post) (?:actually |really )?(?:publish|go out|go live|get published|get posted)", r"is (?P<what>(?:this|the|that|my) (?:.+ )?post) (?:live|out|published)"])
def post_check(ctx, what="this post"):
    d = it(what, ("draft",), "post", lambda r: r.get("type") == "post")[0]; rm = d.get("remote") or {}; late = d["when"] and local(d["when"]).timestamp() < time.time(); st, why = None, ""
    if d.get("link") and "://" in d["link"] and (d["status"] == "posted" or rm.get("link")):
        try: r = web.read(rm.get("link") or d["link"]); seen = bag(d["text"]) & bag(r["text"] + r["about"] + r["title"]); st, why = (True, "the page is up and has your words") if r["ok"] and len(seen) >= min(3, len(bag(d["text"]))) else (None, "the page is up, but I cannot see your words on it") if r["ok"] else (False, f"its page answers with an error ({r['status']})")
        except Refused as e: st, why = None, str(e)
    if st is None and rm: st, why = {"ok": (True, "the platform confirmed it"), "deleted": (False, "it was deleted on the platform"), "failed": (False, f"the platform refused it: {rm.get('why', '')}")}.get(rm.get("state"), (None, f"the platform answered with an unclear error ({rm.get('why', 'no reason given')})"))
    store.put("draft", {"live": {"is": st, "why": why, "at": time.time()}}, id=d["id"], by=ctx["agent"]); plan = f"planned for {day(local(d['when']))}" if d["when"] else "never given a time"
    if st: return {"say": f"Yes. {d['title']} is out: {why}. It was {plan}.", "live": True, "id": d["id"]}
    if st is False: return {"say": f"No. {d['title']} is not out: {why}. It was {plan}.", "live": False, "id": d["id"]}
    return {"say": f"I do not know. {d['title']} was {plan}" + (f"; {why}. Look at the profile before anybody posts it again: it may be up already, and then it would be there twice." if why else (", that time has passed, and nobody wrote down that it was posted. I cannot post myself. If you did, tell me the link." if late else ", so it is not due yet.")), "live": None, "again": False, "id": d["id"]}
SECRET = re.compile(r"[\w.+-]+@[\w-]+\.[a-z.]{2,}|(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}|\b\d{1,5} [A-Z][a-z]+ (?:St|Street|Ave|Avenue|Rd|Road|Dr|Drive|Ln|Lane|Ct|Court|Way|Blvd)\b")
@tool("comments_add", "Paste the comments under a post: one per line, name first", AG, "write", {"text": {"type": "string", "maxLength": 20000}, "post": T}, need=["text"], hear=[r"comments:\s*(?P<text>(?s:.+))"])
def comments_add(ctx, text, post=""):
    d = next(iter(posts()), None); n = 0
    for l in (text.strip().splitlines() if "\n" in text.strip() else re.split(r"\s+(?=[A-Z][\w.'-]{0,20}(?: [A-Z][\w.'-]{0,20})?: )", text.strip())):          # typed in one line works too
        who, _, t = l.partition(":"); n += bool(t.strip()); t.strip() and store.put("comment", {"title": f"{who.strip()}: {t.strip()[:60]}", "who": who.strip()[:80], "text": t.strip()[:2000], "status": "open", "post": d["id"] if d else ""}, key=f"comment:{who.strip().lower()}:{t.strip().lower()[:120]}", client=d["client"] if d else "", source="pasted", by="owner")
    return {"say": f"{n_(n, 'comment')} noted."}
KIND_ = (("complaint", r"\b(?:bad|worst|broken|never again|refund|angry|disappoint|didn'?t|doesn'?t work|still waiting|scam|rude|late)\b", "I am sorry this went wrong. Please send us a private message with what happened, so we can put it right."), ("price", r"\b(?:how much|price|cost|expensive|quote)\b", "{price}"), ("question", r"\?|\b(?:can you|do you|how|when|where|what|which|is there)\b", "{answer}"), ("thanks", r"\b(?:great|love|thanks|thank you|awesome|nice|amazing)\b", "Thank you, {who}."))
@tool("comments_open", "Comments that need an answer, grouped, with a reply drafted for each", AG, "write", hear=[r"(?:which|what) comments (?:need|want|are waiting for)(?: an?)? (?:response|answer|reply|attention)", r"(?:show )?open comments"])
def comments_open(ctx):
    L = [c for c in his("comment") if c["status"] == "open"]; G = collections.defaultdict(list); book = next(iter(his("campaign")), {})
    if not L: return {"say": "No comment is waiting.", "groups": {}}
    for c in L:
        k, rep = next(((k, r) for k, rx, r in KIND_ if re.search(rx, c["text"], re.I)), ("other", "")); who = c["who"].split(" ")[0]; hide = bool(SECRET.search(c["text"])); fact = book.get("offer", ""); rep = rep.format(who=who, price=f"Hi {who}, our current offer: {fact}. What do you need? I give you an exact price first." if fact else f"Hi {who}, that depends on what you need. Tell us in a private message and you get an exact price first.", answer=f"Hi {who}, good question. [Your answer: I have nothing on file for this one.]")
        if hide: rep = f"Hi {who}, thanks. We will write to you privately. We are hiding this comment so your details are not public."
        G[k].append({"id": c["id"], "who": c["who"], "text": SECRET.sub("[private]", c["text"]), "reply": rep, "private": hide})
    need = {k: v for k, v in G.items() if k in ("complaint", "price", "question") or any(x["private"] for x in v)}; pv = [x for v in G.values() for x in v if x["private"]]; m = sum(map(len, need.values()))
    return {"say": f"{n_(m, 'comment')} need{'s' * (m == 1)} an answer. " + " ".join(f"{k.capitalize()} ({len(v)}): {v[0]['who']}, \"{cut(v[0]['text'], 80)}\" Draft: {v[0]['reply']}" for k, v in need.items()) + (f" {pv[0]['who']} wrote private contact details in public: hide that comment. My draft does not repeat them." if pv else "") + (f" {len(L) - m} only say thanks." if len(L) > m else "") + " Nothing is posted.", "groups": G, "need": m, "private": [x["id"] for x in pv]}
@tool("article_campaign", "Turn an article into a series of posts, each with its own angle and its line from the article", AG, "write", {"what": T}, hear=[r"turn (?P<what>(?:this|the|that|my|our) article|the article .+?) into a (?:campaign|series)(?: of posts)?"])
def article_campaign(ctx, what="the article"):
    r = it(what, ("note", "file", "draft", "page"), "article", lambda r: len(text_of(r)) > 80 or r.get("path"))[0]; t = text_of(r) or pathlib.Path(r["path"]).read_text("utf-8", "replace")[:60000]; S = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", re.sub(r"(?m)^#+ .*$", "", t)) if 40 <= len(s.strip()) <= 300]
    if len(S) < 3: raise Refused("The article is too short for a series.", "bad_input")
    dated = lambda s: (m := re.search(r"\b(?:until|by|ends?|before|through)\b(?: on)? ((?:january|february|march|april|may|june|july|august|september|october|november|december)\w* \d{1,2}(?:,? 20\d\d)?|20\d\d-\d\d-\d\d)", s, re.I)) and clock.at(m[1], dt.datetime.now().astimezone()); D = [(s, e.start.date()) for s in S if (e := dated(s))]; ends = min((d for _, d in D), default=None); A_ = [("the question it answers", S[0])]
    for name, rx in (("one number", r"\d"), ("a mistake", r"\b(?:mistake|wrong|never|avoid|don'?t)\b"), ("how to do it", r"\b(?:first|then|start|step|how to|should)\b"), ("an example", r"\b(?:example|for instance|like when|once)\b")): A_ += [(name, s) for s in S if re.search(rx, s, re.I) and s not in [x for _, x in A_] and not any(s == x for x, _ in D)][:1]
    A_ += [("the short version", s) for s in S if s not in [x for _, x in A_] and not any(s == x for x, _ in D)][:max(0, 4 - len(A_))]; d0 = dt.date.today(); L = [(a, s, d0 + dt.timedelta(2 + 3 * i)) for i, (a, s) in enumerate(A_)]
    if ends and ends > d0: L.insert(1, ("the offer, while it lasts", D[0][0], min(d0 + dt.timedelta(3), ends))); L.sort(key=lambda x: x[2])
    c = store.put("campaign", {"title": f"Series: {r['title'][:60]}", "offer": D[0][0] if D else "", "offer_ends": ends.isoformat() if ends else "", "audience": "", "channels": [], "goal": "", "status": "draft", "series": [{"angle": a, "line": s, "day": d.isoformat()} for a, s, d in L]}, key=f"series:{r['id']}", client=r["client"], source=r["id"], by=ctx["agent"]); store.link(c["id"], r["id"], "about"); url = r.get("url") or web.url_of(t); ids = []
    for i, (a, s, d) in enumerate(L): p = store.put("draft", {"type": "post", "title": f"{i + 1}/{len(L)}: {a}", "text": s + (f"\n\n{url}" if url else ""), "campaign": c["title"], "when": dt.datetime.combine(d, dt.time(10)).astimezone().isoformat(timespec="minutes"), "account": "", "platform": "linkedin", "handle": "", "status": "draft", "after": ids[-1:], "facts": r["id"], "link": url}, key=f"series:{r['id']}:{a}", client=r["client"], source=r["id"], by=ctx["agent"]); store.link(p["id"], c["id"], "part"); ids.append(p["id"])
    return {"say": f"{len(L)} posts from \"{r['title'][:60]}\", three days apart: " + "; ".join(f"{day(d)} {a}" for a, _, d in L) + "." + ("" if not ends else f" The article has an offer that ends {day(ends)}: it stands in one post before that day and in none after." if ends > d0 else f" The article has an offer that ended {day(ends)}, so I left it out everywhere.") + " Every post is a line from the article. All are drafts.", "campaign": c["id"], "drafts": ids, "series": c["series"], "offer_ends": c["offer_ends"]}


# ------------------------------------------------------------------ results
@tool("result_note", "Write down what a campaign or a page brought: views, clicks, requests, money spent, and the days", AG, "write", {"what": T, "views": {"type": "integer"}, "clicks": {"type": "integer"}, "requests": {"type": "integer"}, "spend": {"type": "number"}, "start": T, "end": T, "source": T, "means": T}, need=["what"],
      hear=[r"(?P<what>.+?) (?:got|brought|had) (?P<views>[\d,]+) (?:views|visits|people)(?:,? (?P<clicks>[\d,]+) clicks)?(?:,?(?: and)? (?P<requests>[\d,]+) (?:requests|inquiries|leads|calls))?(?:,? (?:for|and cost|cost) \$?(?P<spend>[\d,.]+))?(?: (?:from|between) (?P<start>.+?) (?:to|and|until) (?P<end>.+))?$"])
def result_note(ctx, what, views=0, clicks=0, requests=0, spend=0, start="", end="", source="you", means=""):
    now = dt.datetime.now().astimezone(); a, b = (clock.at(s, now) if s else None for s in (start, end)); a, b = (a.start.date() if a else dt.date.today() - dt.timedelta(6)), (b.start.date() if b else dt.date.today())
    if b < a: raise Refused("The end is before the start.", "bad_input")
    c = next(iter(X.named(what, ("campaign", "page"))), None); r = store.put("metric", {"title": f"{what}: {a} to {b}", "what": (c or {}).get("title") or what, "of": c and c["id"], "views": views, "clicks": clicks, "requests": requests, "spend": spend, "start": a.isoformat(), "end": b.isoformat(), "from": source, "means": means}, key=f"{what.lower()}:{a}:{b}:{source}", client=(c or {}).get("client", ""), by="owner", source="said"); return {"say": f"Noted for {r['what']}, {n_((b - a).days + 1, 'day')}: {views:,} views, {clicks:,} clicks, {requests:,} requests, ${spend:,.2f}.", "id": r["id"]}
def total(L):
    k = {x: sum(m[x] or 0 for m in L) for x in ("views", "clicks", "requests", "spend")}; days = len({iso(m["start"]) + dt.timedelta(i) for m in L for i in range((iso(m["end"]) - iso(m["start"])).days + 1)}); return {**k, "days": days, "per_day": k["views"] / days if days else 0, "ctr": k["clicks"] / k["views"] if k["views"] else None, "rate": k["requests"] / k["views"] if k["views"] else None, "cost": k["spend"] / k["requests"] if k["requests"] else None, "means": sorted({m["means"] for m in L if m.get("means")})}
def spread(k, n):
    """the range a true rate sits in, 95 times of 100 (Wilson)"""
    if not n: return 0, 1
    p, z = k / n, 1.96; a = p + z * z / 2 / n; b = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n); return max(0, (a - b) / (1 + z * z / n)), min(1, (a + b) / (1 + z * z / n))
@tool("campaigns_compare", "Compare campaigns fairly: the same number of days, rates with their counts, and no winner on too little", AG, "read", hear=[r"compare (?:these|the|my|our|both) (?:two )?campaigns(?: fairly)?"])
def campaigns_compare(ctx):
    g = collections.defaultdict(list); [g[m["what"]].append(m) for m in his("metric")]
    if len(g) < 2: raise Refused("I need the numbers of two campaigns. Say for example: the winter post got 1200 views, 40 clicks and 3 requests.", "not_ready")
    R = {k: total(v) for k, v in g.items()}; days = min(r["days"] for r in R.values()); A_ = sorted(R, key=lambda k: -(R[k]["rate"] or 0)); a, b = A_[:2]; lo, hi = spread(R[a]["requests"], R[a]["views"])[0], spread(R[b]["requests"], R[b]["views"])[1]; small = [k for k in R if R[k]["views"] < 200 or R[k]["requests"] < 5]; clear = lo > hi and not small
    line = lambda k: f"{k}: {R[k]['per_day']:,.0f} views a day over {n_(R[k]['days'], 'day')}, {R[k]['requests']} requests from {R[k]['views']:,} views ({(R[k]['rate'] or 0):.1%})" + (f", ${R[k]['cost']:,.2f} each" if R[k]["cost"] else "")
    return {"say": ". ".join(map(line, A_[:4])) + ". " + (f"{a} is really better, more than luck." if clear else f"No winner: {' and '.join(small)} {'has' if len(small) == 1 else 'have'} too little data (it takes at least 200 views and 5 requests)." if small else "No winner: the difference can be luck.") + (" They ran for a different number of days, so I compare per day and per view, never the totals." if len({r["days"] for r in R.values()}) > 1 else ""), "items": {k: R[k] for k in A_}, "winner": a if clear else None, "small": small, "days": days}
@tool("inquiry_from", "Which page and which link brought an inquiry, from what the form recorded", AG, "read", {"who": T}, hear=[r"(?:which|what) (?:landing )?page (?:prompted|brought|led to|caused) (?P<who>.+)", r"where did (?P<who>(?:this|that|the) (?:inquiry|request|lead)) come from"])
def inquiry_from(ctx, who="the inquiry"):
    L = sorted(his("inquiry"), key=lambda r: -r["at"]); q = re.sub(r"^(?:the|this|that|last)\b|\binquiry\b|\brequest\b|\blead\b|\bfrom\b|\bby\b", "", who, flags=re.I).strip(" .?"); L = [r for r in L if q.lower() in f"{r.get('name', '')} {r.get('title', '')}".lower()] if q else L
    if not L: raise Refused("There is no such inquiry on file.", "bad_input")
    r = L[0]; u = r.get("url") or r.get("page") or ""; tags = {k[4:]: v for k, v in urllib.parse.parse_qsl(urllib.parse.urlsplit(u).query) if k.startswith("utm_")}; name = r.get("name") or r.get("title", "the inquiry"); t = next((p for p in store.find("page", type="tagged", limit=500) if tags and p["tags"].get("utm_source") == tags.get("source") and p["tags"].get("utm_campaign") == tags.get("campaign")), None)
    if not u: return {"say": f"{name}'s form did not record a page, so I do not know and will not guess." + (f" They wrote: \"{cut(r.get('message', ''), 100)}\"" if r.get("message") else "") + " Ask them how they found us; and every link we make from now on carries its tag.", "page": None, "source": None, "id": r["id"]}
    p = urllib.parse.urlsplit(u); return {"say": f"{name} filled the form on {p.netloc}{p.path}" + (f", coming from {tags.get('source')} ({tags.get('campaign', 'no campaign')})." if tags else ". The link had no tag, so where they came from before is not known.") + (" That is the link we made for it." if t else ""), "page": urllib.parse.urlunsplit(p._replace(query="")), "source": tags.get("source"), "campaign": tags.get("campaign"), "tag": t and t["id"], "id": r["id"]}
@tool("cta_test", "Set up a test of two buttons: what counts, how many visits it takes, when it stops", AG, "write", {"a": T, "b": T, "page": T}, hear=[r"test (?:these )?two (?:calls to action|buttons|ctas)(?: on (?P<page>.+?))?$", r"test (?:the button |the words )?\"(?P<a>[^\"]+)\" (?:against|versus|vs\.?|or) \"(?P<b>[^\"]+)\"(?: on (?P<page>.+))?"])
def cta_test(ctx, a="", b="", page=""):
    M = [m for m in his("metric") if not page or bag(page) & bag(m["what"])]; t = total(M) if M else None; b0 = (t["ctr"] or t["rate"] or .03) if t else .03; b0 = min(max(b0, .005), .5); up = b0 * 1.5; n = math.ceil((1.96 * math.sqrt(2 * (p := (b0 + up) / 2) * (1 - p)) + .84 * math.sqrt(b0 * (1 - b0) + up * (1 - up))) ** 2 / (up - b0) ** 2); per = t["per_day"] if t else 0; days = math.ceil(2 * n / per) if per else None; a, b = a or "Get a free quote", b or "See what it costs"
    low = days is None or days > 60; r = store.put("experiment", {"title": f"Button: {a} or {b}", "type": "button", "a": a, "b": b, "counts": "clicks on the button, per visitor", "need_each": n, "base": b0, "days": days, "stop": f"after {n:,} visitors each, or {min(days or 60, 60)} days, never earlier because one looks ahead", "status": "not worth it yet" if low else "ready"}, key=f"button:{a.lower()}:{b.lower()}", by=ctx["agent"])
    return {"say": f"\"{a}\" against \"{b}\". What counts: a click on the button, per visitor. To see a gain from {b0:.1%} to {up:.1%} it takes {n:,} visitors for each. " + (f"The page has {per:,.0f} a day, so about {days} days. It stops at that number, not earlier because one looks ahead." if not low else (f"The page has only {per:,.0f} a day: that would take {days:,} days. " if days else "I know no visitor numbers for this page. ") + "Do not test. Take the clearer one, and ask five people what they think happens when they press it.") + ("" if t else " The 3% start is an assumption."), "id": r["id"], "need": n, "days": days, "worth": not low}
@tool("marketing_month", "What changed in our marketing this month: confirmed numbers, money spent, what comes next", AG, "read", hear=[r"what changed (?:in (?:the |our )?marketing )?this month(?: in (?:the |our )?marketing)?"])
def marketing_month(ctx):
    now = dt.date.today(); m0 = now.replace(day=1); p1 = m0 - dt.timedelta(1); p0 = p1.replace(day=1); M = his("metric"); cur = [m for m in M if iso(m["start"]) >= m0]; old = [m for m in M if p0 <= iso(m["start"]) <= p1]
    if not cur: raise Refused("No numbers for this month are written down yet. Say for example: the winter post got 1200 views, 40 clicks and 3 requests.", "not_ready")
    c, o = total(cur), total(old) if old else None; moved = o and c["means"] != o["means"]; pct = lambda a, b: f" ({(a - b) / b:+.0%} a day against last month)" if b else ""; soon = sorted((d for d in posts() if d["when"] and d["status"] != "posted" and iso(d["when"]) >= now), key=lambda d: d["when"]); D = [d for d in posts() if d["status"] == "posted" and d.get("posted", 0) >= dt.datetime.combine(m0, dt.time()).timestamp()]
    return {"say": f"This month so far, {n_(c['days'], 'day')} with numbers: {c['views']:,} views" + (pct(c["per_day"], o["per_day"]) if o and not moved else "") + f", {c['clicks']:,} clicks, {c['requests']} requests, ${c['spend']:,.2f} spent. {n_(len(D), 'post')} out." + (f" I do not compare the views with last month: they count something else now (\"{', '.join(c['means']) or 'not said'}\" instead of \"{', '.join(o['means']) or 'not said'}\")." if moved else "" if o else " Last month has no numbers to compare with.") + (f" Next: {day(local(soon[0]['when']))} {soon[0]['title']}{f' and {len(soon) - 1} more' if len(soon) > 1 else ''}." if soon else " Nothing is planned.") + " Numbers are as you or the file gave them.", "now": c, "before": o, "comparable": bool(o and not moved), "next": [d["id"] for d in soon]}
@tool("post_find", "Find an earlier post by what it was about: the original words, its pictures, and if it is still up", AG, "read", {"about": T}, need=["about"], hear=[r"find (?:me )?(?:our|my|the) (?:last|latest|newest|previous) post (?:about|on|for) (?P<about>.+)"])
def post_find(ctx, about):
    w = bag(about); L = sorted((d for d in posts() if w & bag(d["text"] + " " + d["title"] + " " + str(d.get("campaign", "")))), key=lambda d: (d["status"] != "posted", -(d.get("posted") or 0), -d["at"]))
    if not L: return {"say": f"No post about {about} is on file.", "id": None}
    d = L[0]; rm = (d.get("remote") or {}).get("state"); gone = rm == "deleted" or (d.get("live") or {}).get("is") is False; M = [a for m in d.get("media") or [] if (a := store.get(m))]; ok = [a for a in M if not may(a)]
    return {"say": f"{d['title']}, {'posted ' + day(dt.date.fromtimestamp(d['posted'])) if d.get('posted') else 'never posted, a draft'}: \"{cut(d['text'], 300)}\"" + (f" Pictures: {', '.join(a['title'] for a in ok)}." if ok else " No picture we may use." if M else " It had no picture.") + "".join(f" Not {a['title']} any more: {may(a)}." for a in M if a not in ok) + (" It was deleted on the platform since, so the link is dead; the words are the copy we kept." if gone else f" {d['link']}" if d.get("link") else ""), "id": d["id"], "text": d["text"], "link": "" if gone else d.get("link", ""), "gone": gone, "assets": [a["id"] for a in ok], "more": [x["id"] for x in L[1:5]]}
