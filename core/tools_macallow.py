""" "Allow yourself to control my Mac": he asks once, macOS asks him, and a page shows with a picture where to click (tools/web_public/jarvis/mac/allow.html).
The switch is his: nothing here turns it on, and no answer says so. Looking and opening: core/mac/allow.py."""
import re
from . import tools, tools_mac, tools_macjobs as jobs
from .mac import allow, hands
from .tools import Refused, tool

M, PAGE = "Mac and Olympus", "/jarvis/mac/allow.html"
def new(): return allow.place().startswith("System &")                               # macOS 27.3: a plus and a choice of apps, no plain switch
def can(): return "I can press keys, type for you and move windows on this Mac" + (", in the apps you picked for me." if new() else ".")
def switch(p): return f"add {p} with the plus" if new() else f"switch on {p}"


@tool("mac_allow", "Ask macOS to let me press keys and move windows, and show where the switch is", M, "write", {"page": {"type": "boolean"}}, ready=hands.ready)
def mac_allow(ctx, page=True):
    """page=False: the picture is open already (its own button asks)"""
    if ctx["mission"]: raise Refused("Only you can ask for that, not a mission.", "denied")
    s, p = allow.state(), allow.place()
    if s["keys"]: return {"say": can(), **s, "list": p}
    if page: hands.H.link(tools_mac.BASE + PAGE)                                     # first the picture, then Settings in front of it
    allow.ask(); there = allow.pane("keys"); how = f"{'Under' if there else 'Open System Settings, Privacy & Security, then under'} {p}, {switch(s['program'])}{', as the picture shows' if page else ''}."
    return {"say": ("This switch is yours alone. " if s["keys"] is False else "macOS does not tell me whether I may. ") + how, **s, "list": p}


@tool("mac_allow_state", "Say what macOS lets me do on this Mac", M, "read", {}, ready=hands.ready)
def mac_allow_state(ctx):
    s = allow.state(); return {"say": can() if s["keys"] else ("I may not press keys or move windows yet." if s["keys"] is False else "macOS does not tell me whether I may press keys and move windows.") + " Say allow yourself to control my Mac, and I show you the switch.", **s, "list": allow.place()}


# ------------------------------------------------------------------ whole sentences only: a longer one belongs to somebody else
ME, MY = r"(?:yourself|you|jarvis|friday|edith|olympus|python)", rf"(?:my|the|this) {jobs.MACW}"
DO = rf"(?:(?:control|use|operate) {MY}|(?:move|arrange) (?:my |the )?windows(?: on {MY})?|press (?:the |my )?keys(?: on {MY})?|type on {MY})"
ACC = r"accessibility(?: (?:access|permissions?|control))?"
SAYS = [(re.compile(rf"(?:{p})", re.I), t) for p, t in (
    (rf"(?:control|operate) {MY}|(?:are you able to|(?:can|may) (?:you|jarvis)) {DO}", "mac_allow"),                 # "can you" is off the sentence already: "move my windows" alone is an order, not this question
    (rf"(?:(?:i |i want to |i'd like to |how (?:do|can) i )?(?:let|allow|permit|enable|authori[sz]e)|i want|i'd like) {ME} (?:to )?{DO}", "mac_allow"),
    (rf"(?:(?:i |i want to |how (?:do|can) i )?(?:give|grant)|get) {ME} (?:the |full |an? |my )*(?:(?:access|permissions?|rights?|control) (?:(?:to|of|over|for|on) {MY}|to {DO})|{ACC}(?: (?:on|to|for) {MY})?)", "mac_allow"),
    (rf"(?:allow|turn on|switch on|enable|activate|grant|set up) (?:the )?{ACC}(?: (?:for|to) {ME})?(?: on {MY})?", "mac_allow"),
    (rf"why (?:can't|can ?not|won't|don't|couldn't|didn't) you {DO}", "mac_allow"),
    (rf"(?:check|show(?: me)?|what are) your (?:{jobs.MACW} )?permissions?(?: on {MY})?|(?:what|which) permissions? do you have on {MY}|what (?:are you allowed to|may you) do on {MY}|(?:do you have|have you got) (?:access|permission|control) (?:(?:to|of|over|on|for) {MY}|to {DO})|are you allowed to {DO}", "mac_allow_state"))]
def early_allow(text):
    t = jobs.LEAD.sub("", " ".join(str(text).replace("’", "'").split()).strip(" .!?"))
    return next(((name, {}) for x in (t, jobs.TAIL.sub("", t).strip(" .!?,")) for rx, name in SAYS if rx.fullmatch(x)), None) if len(t) < 120 else None          # "... for jarvis" belongs to the sentence, "..., jarvis" does not
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_allow"]; tools.EARLY.insert(0, early_allow)
