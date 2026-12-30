"""EDITH: the call log and the website studio as tools. The thinking is in agency/os/calls.py and agency/os/studio.py; here is only what may be asked and what is said back.
Nothing here sends, publishes or charges: every path ends at "ready for you"."""
import pathlib
from agency.os import calls, sections, studio
from . import missions, store
from .tools import Refused, tool

S = {"type": "string"}; SCOPE = {"scope": {"type": "string", "enum": ["real", "sample", "test"]}}; SITE = {"site": S}; REV = {"rev": {"type": "integer", "minimum": 1}}; O = {"type": "object"}; L = {"type": "array"}
def t(name, say, level="read", params=None, need=(), hear=()): return tool(name, say, "Agency", level, params or {}, need=need, hear=hear)
def many(n, one, more=None): return f"{n} {one if n == 1 else more or one + 's'}"


@t("edith_today", "The agency's short list for today", params=SCOPE, hear=[r"\bagency\b.*\btoday\b", r"what (?:is|do i have) (?:on )?(?:today )?for (?:the )?(?:agency|clients)", r"who (?:do|should) i call back"])
def edith_today(ctx, scope="real"): r = calls.today(scope); return {"say": f"{many(len(r), 'thing')} for the agency. First: {r[0]['say']}." if r else "Nothing is waiting in the agency.", "rows": r, "money": studio.money(scope)}
@t("call_log", "Search the call log", params={"q": S, "only": {"type": "string", "enum": ["", "missed", "questions", "overdue", "no next step"]}, "client": S, **SCOPE}, hear=[r"(?:find|search|show)(?: me)? (?:the |my )?calls?(?: log)?(?: (?:with|from|about|for) (?P<q>.+))?$"])
def call_log(ctx, q="", only="", client=None, scope="real"): r = calls.rows(scope, q, only, client or None); return {"say": f"{many(len(r), 'call')} found.", "rows": r}
@t("call_open", "Open one call with everything that belongs to it", params={"id": S}, need=["id"])
def call_open(ctx, id): r = calls.detail(id); return {"say": f"{(r['contact'] or {}).get('name', 'Unknown caller')}, {r['when']}.", **r}
@t("call_save", "Log a call from a typed note or a pasted transcript", "write", {"note": {"type": "string", "maxLength": 60000}, "start": S, "tz": S, "way": {"type": "string", "enum": ["in", "out", "missed"]}, "outcome": {"type": "string", "enum": ["", *calls.OUTCOMES]}, "minutes": {"type": "integer", "minimum": 0, "maximum": 600}, "phone": S, "email": S, "person": S, "company": S, "contact": S, **SCOPE}, ["note"], [r"log (?:a |this |the )?call:? (?P<note>.+)"])
def call_save(ctx, note, **k):
    r = calls.save(note, **{a: b for a, b in k.items() if b is not None}); c = r["call"]
    return {"say": "That call is already in the log. Nothing was added twice." if r["again"] else f"Logged. {many(len(r['tasks']), 'task')}, {many(len(r['drafts']), 'draft')}, {many(len(r['changes']), 'proposed change')}." + (f" {many(len(c['open']), 'open question')}." if c["open"] else ""), **r}
@t("call_read", "Show what would be read out of a note, before saving it", params={"note": {"type": "string", "maxLength": 60000}, "start": S, "tz": S, "phone": S, "email": S, "person": S, **SCOPE}, need=["note"])
def call_read(ctx, note, start="", tz="", phone="", email="", person="", scope="real"): return {"say": "This is what I read. Nothing is saved yet.", "read": calls.extract(note, start or calls.now().isoformat(), tz), "match": calls.match(phone, email, person, scope)}
@t("call_correct", "Correct what was read out of a call", "write", {"id": S, "facts": O, "promises": L, "open": L, "next": S, "due": S, "outcome": S, "contact": S, "minutes": {"type": "integer", "minimum": 0, "maximum": 600}}, ["id"])
def call_correct(ctx, id, **k): return {"say": "Saved. The original note is unchanged.", **calls.correct(id, **k)}
@t("call_prep", "Prepare for a call with a company", params={"company": S}, need=["company"])
def call_prep(ctx, company): r = calls.briefing(company); return {"say": f"Ask: {' '.join(r['ask']) or 'nothing is open.'}", **r}
@t("call_questions", "What callers keep asking", params=SCOPE, hear=[r"what do (?:people|callers|customers) keep asking"])
def call_questions(ctx, scope="real"): r = calls.questions(scope); return {"say": f"Asked most: {r[0]['question']} {r[0]['times']} of {r[0]['of']}." if r else "No question has come up yet.", "rows": r}
@t("contact_match", "Who has this phone number or email", params={"phone": S, "email": S, "person": S, **SCOPE})
def contact_match(ctx, phone="", email="", person="", scope="real"): r = calls.match(phone, email, person, scope); return {"say": r["contact"]["name"] if r["contact"] else f"{len(r['maybe'])} people could be meant. You choose." if r["maybe"] else "Nobody I know.", **r}
@t("contact_merge", "Fold two records of the same person or company into one (go=false shows it first)", "write", {"keep": S, "other": S, "go": {"type": "boolean"}}, ["keep", "other"])
def contact_merge(ctx, keep, other, go=False): r = calls.merge(keep, other, go); return {"say": "Merged. The second one can be brought back." if go else "This is what would change. Nothing is changed yet.", **r}
@t("agency_task_done", "Tick off an agency task", "write", {"id": S}, ["id"])
def agency_task_done(ctx, id): return {"say": "Done.", "task": calls.done(id)}
@t("client_timeline", "Everything that happened with one client", params={"client": S, **SCOPE}, need=["client"])
def client_timeline(ctx, client, scope="real"): r = calls.timeline(client, scope); return {"say": many(len(r), "entry", "entries") + ".", "rows": r}


@t("site_new", "Start a website for a client", "write", {"client": S, "style": {"type": "string", "enum": list(sections.STYLES)}, "lead": S, **SCOPE}, ["client"])
def site_new(ctx, client, style="", lead="", scope="real"): s = studio.create(client, style, scope, lead); return {"say": f"The page for {s['title']} is there to look at.", **studio.studio(s["id"])}
@t("site_open", "Open a website in the studio", params={**SITE, "client": S, **SCOPE})
def site_open(ctx, site="", client="", scope="real"):
    if not site: site = next((s["id"] for s in studio.store.find("site", scope=scope, client=client or None)), "")
    if not site: return {"say": "No website yet.", "site": None}
    r = studio.studio(site); return {"say": f"{r['site']['title']}, version {r['page']['rev']}.", **r}
@t("site_list", "All websites", params=SCOPE)
def site_list(ctx, scope="real"): r = [{k: s[k] for k in ("id", "title", "client", "state", "style", "scope")} for s in studio.store.find("site", scope=scope, limit=5000)]; return {"say": many(len(r), "website") + ".", "rows": r}
@t("site_html", "The page itself, any version", params={**SITE, **REV, "mode": {"type": "string", "enum": ["preview", "edit"]}, "approved": {"type": "boolean"}}, need=["site"])
def site_html(ctx, site, rev=None, mode="preview", approved=False): return {"say": "Here it is.", "html": studio.html(site, rev, mode, approved)}
@t("site_edit", "Change words on a page", "write", {**SITE, "path": S, "value": S}, ["site", "path", "value"])
def site_edit(ctx, site, path, value): p = studio.edit(site, path, value); return {"say": f"Saved as version {p['rev']}.", **studio.studio(site)}
@t("site_move", "Move, confirm or take off a section", "write", {**SITE, "section": S, "way": {"type": "string", "enum": ["up", "down", "off", "ok"]}}, ["site", "section", "way"])
def site_move(ctx, site, section, way): p = studio.move(site, section, way); return {"say": f"{p['note']}. Version {p['rev']}.", **studio.studio(site)}
@t("site_back", "Go back to an older version of a page", "write", {**SITE, **REV}, ["site", "rev"])
def site_back(ctx, site, rev): p = studio.back(site, rev); return {"say": f"Version {rev} is back, saved as version {p['rev']}. Nothing in between is lost.", **studio.studio(site)}
@t("site_why", "Why does this section say what it says", params={**SITE, "section": S, **REV}, need=["site", "section"])
def site_why(ctx, site, section, rev=None): r = studio.why(site, section, rev); b = r["because"]; return {"say": f"{b[0]['who'] or 'You'} said so." if b else "No call or fact is behind this section. We wrote it.", **r}
@t("site_check", "Check a page for faults", params={**SITE, **REV}, need=["site"])
def site_check(ctx, site, rev=None): r = studio.check(site, rev); return {"say": f"{r['checked']} checks, {many(len(r['faults']), 'fault')}, {r['kb']} KB. {many(len(r['missing']), 'thing')} to confirm with the client.", **r}
@t("site_approve", "Approve exactly this version of a page (it is frozen, not published)", "ask", {**SITE, **REV}, ["site", "rev"])
def site_approve(ctx, site, rev): studio.approve(site, rev); return {"say": f"Version {rev} is approved and frozen. It is not published.", **studio.studio(site)}
@t("site_share", "Set which version the client's private preview shows", "write", {**SITE, **REV}, ["site"])
def site_share(ctx, site, rev=None): r = studio.share(site, rev); return {"say": f"The client's private view shows version {r['rev']}. Nothing was sent.", **r}
@t("client_view", "What a client sees with their own code, and nothing else", params={"code": S}, need=["code"])
def client_view(ctx, code): return {"say": "The client's own view.", **studio.client_view(code)}
@t("client_comment", "A client's comment on a section of the version they saw", "write", {"code": S, "section": S, "text": S}, ["code", "section", "text"])
def client_comment(ctx, code, section, text): n = studio.client_say(code, section, text); return {"say": f"Saved. This is outside the agreed work: {n['extra']}, about {n['hours']} hours." if n["extra"] else "Saved for version " + str(n["rev_of"]) + ".", "note": n}
@t("site_export", "Make the client's own copy as a zip", "write", {**SITE, **REV}, ["site"])
def site_export(ctx, site, rev=None): r = studio.export(site, rev); return {"say": f"The copy is ready: {pathlib.Path(r['file']).name}. {many(len(r['missing']), 'thing')} still to confirm.", **r}
@t("site_picture", "Swap the picture in a section", "write", {**SITE, "section": S, "asset": S}, ["site", "section", "asset"])
def site_picture(ctx, site, section, asset): p = studio.picture_set(site, section, asset); return {"say": f"New picture, version {p['rev']}.", **studio.studio(site)}
@t("asset_list", "A client's pictures, their rights and where each is used", params={"client": S, **SCOPE}, need=["client"])
def asset_list(ctx, client, scope="real"): r = studio.library(client, scope); return {"say": many(len(r), "picture") + ".", "rows": r}
@t("asset_add", "Add a client's own picture", "write", {"client": S, "name": S, "data": {"type": "string", "maxLength": 12_000_000}, "alt": S, "rights": S, **SCOPE}, ["client", "name", "data", "alt", "rights"])
def asset_add(ctx, client, name, data, alt, rights, scope="real"): return {"say": "The picture is in the library.", "asset": studio.asset_add(client, name, data, alt, rights, scope)}


@t("facts_where", "Show everything a changed fact would touch, before changing it", params={"client": S, "facts": O, **SCOPE}, need=["client", "facts"])
def facts_where(ctx, client, facts, scope="real"): r = studio.where(client, facts, scope); return {"say": f"{many(sum(h['kind'] != 'approved' and not h['keep'] for h in r), 'place')} would change. Approved versions stay.", "rows": r}
@t("facts_change", "Change an approved fact in the picked places", "write", {"client": S, "facts": O, "picks": L, "quote": S, **SCOPE}, ["client", "facts"])
def facts_change(ctx, client, facts, picks=None, quote="", scope="real"): r = studio.change(client, facts, scope, picks, quotes={k: quote for k in facts}); return {"say": f"Changed in {many(len(r['did']), 'record')}. What you approved before is untouched.", **r}
@t("change_decide", "Say yes or no to a change a call proposed", "write", {"id": S, "yes": {"type": "boolean"}, "picks": L}, ["id", "yes"])
def change_decide(ctx, id, yes, picks=None): r = studio.decide(id, yes, picks); return {"say": "The page has a new version to look at." if yes else "Left as it is.", **r}
@t("inquiry_add", "Take in one filled website form (the same form twice is one)", "write", {**SITE, "form": S, "fields": O}, ["site", "form", "fields"])
def inquiry_add(ctx, site, form, fields):
    if any(not isinstance(v, str) for v in fields.values()): raise Refused("The form could not be read.", "bad_input")
    k = {a: b for a, b in fields.items() if a in ("name", "email", "phone", "message")}; i = studio.inquiry(site, form, k.pop("name", ""), **k, **{a: b for a, b in fields.items() if a in ("town", "part", "url", "business", "goal", "prefer")}); return {"say": "This form was already here. It is still one." if i["again"] else f"One new request from {i['name']}, given to {i['owner']}.", "inquiry": i}
@t("project_papers", "Proposal, campaign drafts and the start invoice for a client, all as drafts", "write", {"client": S, **SCOPE}, ["client"])
def project_papers(ctx, client, scope="real"):
    r = studio.papers(client, scope); d = next(d for d in r["drafts"] if d["step"] == "proposal"); p = r["project"]; f = (calls.client_brief(client, scope) or {"facts": {}})["facts"]
    return {"say": f"{d['subject']}: ${p['price']:,}, then ${p['monthly']} a month. {many(len(r['drafts']), 'draft')} and one invoice draft, nothing was sent.", **r, "proposal": f"{d['subject']}\n\n{d['text']}",
            "facts": [f"Price from our price book: ${p['price']:,}, then ${p['monthly']} a month", f"In scope: {'; '.join(p['scope_lines'])}", *[f"{k}: {v['value']}" for k, v in f.items()]]}
@t("proposal_mission", "Prepare a client's proposal, let GPT check it, and pass it to JARVIS for the morning report", "write", {"client": S}, ["client"], [r"(?:prepare|write|draft) (?:me )?(?:an? |the )?(?:agency )?proposal for (?P<client>.+?)(?:[,;]| and\b.*| then\b.*|[.]?$)"])
def proposal_mission(ctx, client):
    w = client.lower().split(); firm = next((c for sc in ("real", "sample") for c in store.find("company", scope=sc, limit=5000) if all(x in f"{c['name']} {c.get('slug') or ''}".lower() for x in w)), None)
    if not firm: raise Refused(f"There is no client called {client} yet. Say: load the sample clients, or save a call first.", "bad_input")
    st, own = missions.step, firm["scope"] == "real"; m = missions.start(f"Proposal for {firm['name']}" + ("" if own else " (sample)"), [st("papers", "project_papers", {"client": firm["slug"], "scope": firm["scope"]}, say="Write the proposal from the approved facts and the price book", by="edith"),
        st("review", "review_work", {"goal": "Check this proposal. Name every claim that the facts do not support, and what is missing.", "facts": "$papers.facts", "draft": "$papers.proposal"}, ["papers"], say="Let GPT look for unsupported claims", by="edith"),
        st("brief", "morning_brief", need=["review"], any=True, say="Put it in the morning report", by="jarvis")], ctx["agent"], source="said"); return {"say": f"{m['title']}: started. GPT looks at it if it is connected; the draft stays either way.", "mission": m}
@t("studio_sample", "Load the invented clients, to try the call log and the studio", "write", hear=[r"load (?:the )?(?:sample|example|practice) (?:clients?|agency|studio)"])
def studio_sample(ctx): r = studio.sample(); return {"say": f"Two invented clients are in, with {many(len(r['changes']), 'change')} to decide. They never count as real.", **r}
@t("edith_leads", "The leads, real or invented, the strongest first", params={**SCOPE, "rejected": {"type": "boolean"}})
def edith_leads(ctx, scope="real", rejected=False):
    from agency.os import leads; r = leads.board(scope, rejected)
    return {"say": many(len(r), "lead") + ".", "rows": [{k: x.get(k) for k in ("id", "name", "type", "stage", "town", "need", "why", "reason", "score")} for x in r[:300]]}
