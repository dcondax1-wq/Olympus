"""Small things he says in passing (01-01): how much of something he did, money from a side job, a goal that changes.
The phone's reader for loose wording (jarvis/loose.js) calls these by name; each answers in a line or two and writes only in his own store.
    python3 -m unittest tests.test_core_loose"""
import datetime as dt

from . import store, tools_money as M, tools_work as W
from .tools import Refused, tool

ME, PLAN, G, T = "Missions and memory", "Planning", "Markets and money", {"type": "string", "maxLength": 200}
SPAN = {"today": "today", "yesterday": "yesterday", "this week": "this week", "this month": "this month"}
DID = {"drink": "drank", "run": "ran", "walk": "walked", "bike": "biked", "swim": "swam", "read": "read", "sleep": "slept"}


def days(span):
    """first and last day of "today", "yesterday", "this week", "this month" """
    d = dt.date.today()
    if span == "yesterday": return d - dt.timedelta(1), d - dt.timedelta(1)
    if span == "this week": return d - dt.timedelta(d.weekday()), d
    return (d.replace(day=1), d) if span == "this month" else (d, d)


@tool("done_count", "How much of something you did: push-ups, glasses of water, miles, pages", ME, "read", {"what": T, "span": T}, need=["what"])
def done_count(ctx, what, span="today"):
    span = SPAN.get(span.strip().lower(), "today"); a, b = (x.isoformat() for x in days(span)); w = what.strip().lower(); tot = {}
    for x in store.find("measure", limit=3000):
        if w in (x.get("what"), x.get("unit")) and a <= x["day"] <= b: tot[x.get("unit") or w] = tot.get(x.get("unit") or w, 0) + x["n"]
    if not tot: return {"say": f"Nothing written down for {span}, sir. Say it when you did it, like: " + ("I drank 2 glasses of water." if w == "drink" else "I ran 3 miles." if w in DID else f"I did 20 {w}."), "total": 0}
    return {"say": f"{' and '.join(f'{n:g} {u}' for u, n in tot.items())} {span}, sir.", "total": sum(tot.values())}


@tool("earned", "Write down money from a side job", G, "write", {"amount": T, "what": T, "when": T}, need=["amount", "what"])
def earned(ctx, amount, what, when=""):
    c, u = M.cents(amount)
    if not c or c <= 0: raise Refused("How much was it?", "bad_input")
    w = what.strip(" ."); d = W.clock.at(when) if when else None; d = d.start.date() if d else dt.date.today()
    while d > dt.date.today(): d -= dt.timedelta(7)                       # "60 on saturday" is the one that was, never the next one
    r = M.told(w[:1].upper() + w[1:], c, u, side_job=w, date=d.isoformat()); L = [x for x in store.find("payment", limit=5000) if x.get("side_job") and x["date"][:7] == r["date"][:7]]
    return {"say": f"Noted: {M.usd(c, u)} in, for {w}, {M.old(r['date']) if M.ago(r['date']) < 2 else M.nice(r['date'])}." + (f" Side jobs this month: {M.usd(sum(x['cents'] for x in L), u)}." if len(L) > 1 else ""), "id": r["id"]}


def newest_goal():
    L = store.find("goal", limit=50, status="active")
    if not L: raise Refused("You have no goal yet. Say: my goal is, and the goal.", "bad_input")
    return max(L, key=lambda g: g["at"])


@tool("goal_change", "Change the goal you set last", PLAN, "write", {"to": T}, need=["to"])
def goal_change(ctx, to):
    to = to.strip(" ."); new = to
    if not store.find("goal", limit=1, status="active") and not to.replace(",", "").isdigit(): return W.goal_set(ctx, to)          # no goal yet: then this is the first one
    g = newest_goal()
    if to.replace(",", "").isdigit():                       # only the number changes, the rest of the goal stays
        old = g.get("number"); new = g["title"].replace(f"{old:g}" if isinstance(old, float) else str(old), to, 1) if old else f"{to} {g['title']}"
    elif g.get("by_day") and not W.clock.at(to):            # he named no new day: the old one stays
        w = W.clock.at(g["title"]); new = f"{to} by {W.clock.say(w.start, False)}" if w else to
    r = W.goal_set(ctx, new)
    if r["goal"]["id"] != g["id"]: store.put("goal", {"status": "changed"}, id=g["id"], by="owner")
    return {**r, "say": r["say"].replace("Your goal:", "Your goal is now:", 1)}


@tool("goal_drop", "Let go of the goal you set last", PLAN, "write", {})
def goal_drop(ctx):
    g = newest_goal(); store.put("goal", {"status": "dropped"}, id=g["id"], by="owner"); return {"say": f"Let go: {g['title']}. Say a new one when you have it.", "goal": g}
