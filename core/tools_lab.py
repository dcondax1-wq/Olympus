"""Try things out before they are real: the what-if lab for the agency (X09). Every number says where it stands on: on record, or only assumed. Nothing here is ever counted as money that came in."""
import datetime as dt, re, statistics as st
from . import context, missions, store, tools, when as clock
from .tools import Refused, tool
from .tools_view import BASE as JOB, money, n_, nice_day

AG = "Agency"; T, O = {"type": "string"}, {"type": "object"}
num = lambda x: float(re.sub(r"[^\d.]", "", str(x)) or 0)


# ------------------------------------------------------------------ X09: what if we had more hours, won more, charged more
FIELD = {"leads": ("Open leads", 0, 500, 1), "win": ("Of 100 leads we win", 0, 100, 1), "price": ("Price of a job", 0, 20000, 50), "hours": ("Hours for a job", 1, 200, 1), "people": ("People", 1, 10, 1), "week": ("Hours each works a week", 1, 60, 1), "cost": ("Outside costs of a job", 0, 20000, 10)}
OPEN = ("new", "ready", "contacted", "talking", "proposal")
def observed():
    """what the records say, and what they do not: {field: value or None}, {field: where it stands on}"""
    L = store.find("lead", scope="real", limit=100000); live = [x for x in L if x.get("stage") in OPEN]; won, lost = (sum(x.get("stage") == s for x in L) for s in ("won", "lost")); ended = won + lost; v, why = {}, {}
    v["leads"], why["leads"] = len(live), "on record"
    v["win"], why["win"] = (round(100 * won / ended), f"on record: {won} of {ended} that ended") if ended >= 5 else (10, f"assumed: only {ended} ended so far" if ended else "assumed: none ended so far")
    P = [num(x["price"]) for k in ("project", "draft") for x in store.find(k, scope="real", limit=500) if x.get("price") and num(x["price"]) and (k == "project" or x.get("type") == "proposal")]; v["price"], why["price"] = (round(st.median(P)), f"on record: the middle of {n_(len(P), 'price')}") if P else (int(JOB["price"]), "assumed")
    by = {}; [by.__setitem__(h.get("project"), by.get(h.get("project"), 0) + (h.get("hours") or 0)) for h in store.find("hours", scope="real", limit=5000) if h.get("project")]; H = [h for h in by.values() if h >= 3]
    v["hours"], why["hours"] = (round(st.median(H)), f"on record: the middle of {n_(len(H), 'job')}") if len(H) >= 2 else (round(JOB["design"] + JOB["build"] + JOB["content"] + JOB["launch"] + JOB["rounds"] * JOB["per_round"]), "assumed")
    v["people"], why["people"] = 1, "assumed"; v["week"], why["week"] = 15, "assumed"
    C = {}; [C.__setitem__(c.get("for"), C.get(c.get("for"), 0) + num(c.get("usd") or c.get("amount") or c.get("cost") or 0)) for c in store.find("cost", scope="real", limit=1000) if c.get("for")]; v["cost"], why["cost"] = (round(st.median(C.values())), f"on record: the middle of {n_(len(C), 'job')}") if C else (None, "missing: no cost is on record")
    return v, why
def result(v, by, today=None):
    """what comes out: jobs we could win, jobs we have the hours for, and the smaller of the two counts"""
    today = today or dt.date.today(); days = max(0, (by - today).days); have = v["people"] * v["week"] * days / 7; can = have / v["hours"]; win = v["leads"] * v["win"] / 100; jobs = min(can, win); income = jobs * v["price"]
    rate = v["leads"] * v["win"] / 100 * v["hours"] / (v["people"] * v["week"]); return {"weeks": round(days / 7, 1), "win": round(win, 1), "can": round(can, 1), "jobs": round(jobs, 1), "stop": "leads" if win < can else "hours", "income": round(income), "spent": None if v["cost"] is None else round(jobs * v["cost"]), "stays": None if v["cost"] is None else round(income - jobs * v["cost"]), "used": round(jobs * v["hours"]), "hours": round(have), "all_by": str(today + dt.timedelta(days=round(rate * 7)))}
SAID = (("win", r"(?:win|close|convert)\D{0,30}?(\d+(?:\.\d+)?) ?(?:%|percent|of (?:a )?(?:100|hundred))"), ("price", r"(?:charge|price|cost(?:s)? them|ask)\D{0,24}?\$ ?([\d,]+)|\$ ?([\d,]+) (?:a|per|for (?:a|each)) (?:job|site|website|page|project)"), ("week", r"(\d+) hours (?:a|per|each) week"), ("people", r"(\d+|two|three|four|five) (?:people|of us|persons|helpers)|(?:hire|had|have|with) (one|two|three) (?:more|helpers?|people)"), ("hours", r"(\d+) hours (?:a|per|for (?:a|each)) (?:job|site|website|page|project)"), ("leads", r"(\d+) (?:more )?(?:open )?leads"), ("cost", r"(?:outside )?costs? (?:of |are |were |is )?\$ ?([\d,]+)"))
WORD = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
@tool("whatif", "The what-if lab: more leads, more wins, another price, more hours. What comes out next to what is on record", AG, params={"values": O, "by": T, "text": T}, hear=[r"^(?:open|show|start)(?: me)? (?:the |a |my )?what.?if(?: lab)?$", r"^what if (?P<text>(?:we|i|you|there|every)\b.*(?:\d|two|three|four|five|hire).*(?:lead|percent|%|hour|\$|people|of us|helper|job|site).*?)\??$", r"^what if (?P<text>(?:we|i) hire (?:one|two|three|\d) (?:more|helpers?|people).*?)\??$", r"^what if (?P<text>(?:we|i) (?:charge|win|close|convert|hire|ask|had|have|work).*\d.*?)\??$"])
def whatif(ctx, values=None, by="", text=""):
    v, why = observed(); was = dict(v)
    for k, rx in SAID:
        if m := re.search(rx, text or "", re.I): x = next(g for g in m.groups() if g); x = WORD.get(x.lower()) or num(x); v[k] = x + (1 if k == "people" and m[0].lower().endswith("more") else 0); why[k] = "yours"
    for k, x in (values or {}).items():
        if k not in FIELD: raise Refused(f"The lab does not know {k}.", "bad_input")
        if x is None and k == "cost": v[k], why[k] = None, "missing: no cost is on record"; continue
        name, lo, hi, _ = FIELD[k]
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not lo <= x <= max(hi, 1e6 if k in ("price", "cost") else hi): raise Refused(f"{name} must be a number from {lo} to {hi:,}.", "bad_input")
        if x != was[k]: v[k], why[k] = x, "yours"
    m = re.search(r"\bby (.+)$", text or "", re.I); by = by or (m[1] if m else ""); w = clock.at(by, dt.datetime.now().astimezone()) if by and not re.match(r"\d{4}-\d\d-\d\d", by) else None
    if by and not w and not re.match(r"\d{4}-\d\d-\d\d", by): raise Refused(f"I do not understand \"{by}\". Say the day.", "bad_input")
    end = w.start.date() if w else dt.date.fromisoformat(by[:10]) if by else dt.date.today() + dt.timedelta(days=60)
    if end <= dt.date.today(): raise Refused(f"{nice_day(end)} is not ahead of us. Say a later day.", "bad_input")
    r, base = result(v, end), result(was, end); jobs = "less than one job" if 0 < r["jobs"] < 1 else f"about {r['jobs']:g} job{'' if r['jobs'] == 1 else 's'}"
    say = f"Then {jobs} by {nice_day(end)}, {money(r['income'])} if all of it happens. " if v["leads"] else "With no open lead nothing can be won, whatever the rest says. Find leads first. "
    if v["leads"]: say += (f"The leads run out first: there would be hours for {r['can']:g}. " if r["stop"] == "leads" else f"The hours run out first: you could win {r['win']:g}. ")
    say += ("What a job costs you outside is not on record, so I do not say what stays. " if v["cost"] is None else f"{money(r['stays'])} would stay after outside costs. " if v["leads"] else "") + "It is a what-if, not money you have."
    return {"say": say, "values": v, "why": why, "record": was, "by": str(end), "fields": {k: {"name": n, "min": lo, "max": max(hi if k not in ("leads", "price", "cost") else {"leads": 40, "price": 5000, "cost": 1000}[k], round((v[k] or 0) * 1.5), round((was[k] or 0) * 2)), "step": s} for k, (n, lo, hi, s) in FIELD.items()}, "result": r, "today": base, "assumed": [FIELD[k][0] for k, x in why.items() if x.startswith("assumed")], "missing": [FIELD[k][0] for k, x in why.items() if x.startswith("missing")]}
@tool("whatif_save", "Keep one what-if as the plan. A plan is not income: no money page counts it", AG, "write", {"values": O, "by": T, "title": T}, need=["values"])
def whatif_save(ctx, values, by="", title=""):
    r = whatif(ctx, values, by); x = r["result"]; L = [f"- {FIELD[k][0]}: {'not known' if v is None else f'{v:,.10g}'} ({r['why'][k]})" for k, v in r["values"].items()]
    e = store.put("plan_if", {"title": title or f"Plan until {nice_day(dt.date.fromisoformat(r['by']))}", "status": "approved", "values": r["values"], "why": r["why"], "by_day": r["by"], "result": x, "note": "A what-if he approved as the plan. Not income.", "text": "\n".join(["This is a plan, not money that came in.", "", f"Jobs: about {x['jobs']:g}", f"If all of it happens: {money(x['income'])}", f"Stays after outside costs: {'not known, a cost is missing' if x['stays'] is None else money(x['stays'])}", "", "It stands on:", *L])}, key="plan-if", by="owner", source="said")
    return {"say": f"Kept as the plan until {nice_day(dt.date.fromisoformat(r['by']))}, version {e['rev']}. It counts as a plan, never as income." + (f" Only assumed in it: {', '.join(r['assumed']).lower()}." if r["assumed"] else ""), "plan": e}
