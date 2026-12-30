"""The first draft of an everyday letter without an AI: thank you, sorry, happy birthday, I am giving notice, the heater is broken, an invoice that is late, a quote. A plain honest pattern with his own words in it; brackets for what he did not say.
Nothing is sent: a tap opens his own mail or Messages with the words, he picks who and presses send. With an AI ready these sentences go to the AI."""
import re
from . import brain, context, store, tools, tools_everyday as E, tools_quick as Q
from .tools import tool

PLAN, AG = "Planning", "Agency"; T = {"type": "string", "maxLength": 300}; cap = lambda s: s[:1].upper() + s[1:]
#    kind -> (title, by mail?, the words; {who} {about} {me} {amount})
FORM = {"thanks": ("Thank you", 0, "Dear {who},\n\nThank you for {about}. It meant a lot to me, and I wanted to say so properly.\n\nI hope to see you soon.\n\n{me}"),
        "birthday": ("Happy birthday", 0, "Happy birthday, {who}! I hope the day is easy and the cake is good. Thinking of you today, and looking forward to celebrating together soon.\n\n{me}"),
        "sorry": ("Sorry", 0, "Hi {who}, I am sorry about {about}. That was on me. [What you will do about it.] Thank you for your patience."),
        "late": ("Running late", 0, "Hi {who}, I am running late, sorry about that. I should be there in about [10] minutes."),
        "notice": ("Giving notice", 1, "Dear {who},\n\nI am writing to let you know that I am leaving my position as [your job]. My last day will be [date, usually two weeks from today].\n\nThank you for the time here. I will finish what I can and hand over the rest in good order: tell me who takes over, and I sit down with them.\n\nKind regards,\n{me}"),
        "cover": ("Cover letter", 1, "Dear {who},\n\nI am applying for {about}.\n\nThree things I would bring:\n1. [Something you did, with a number.]\n2. [Something you are good at that they ask for.]\n3. [Why this company and not another.]\n\nI would be glad to talk. You reach me at [phone].\n\nKind regards,\n{me}"),
        "repair": ("Something needs repair", 1, "Dear {who},\n\n{About} since [day]. [What it means for you, in one line.]\n\nCould you have it repaired by [day]? I am at home on [days and times], so somebody can come by then. A short answer with the time is enough.\n\nThank you,\n{me}"),
        "unpaid": ("A late invoice", 1, "Hi {who},\n\nA quick note about invoice [number] for {amount}, due on [day]: I do not see it on my side yet. It may just have slipped through.\n\nCould you tell me when to expect it? If something about it is not right, tell me, and I sort it out.\n\nThank you,\n{me}"),
        "quote": ("Quote", 1, "Hi {who},\n\nHere is the quote we talked about.\n\nWhat you get: [the work, in one or two lines]\nPrice: {amount}\nReady by: [day]\nNot included: [what costs extra]\n\nIt is good until [day]. If it fits, answer yes, and I start.\n\nKind regards,\n{me}"),
        "complain": ("A complaint", 1, "Dear {who},\n\nOn [day] I [bought or ordered] {about}. What went wrong: [one or two lines].\n\nPlease [refund, replace or repair it] by [day]. My order number is [number].\n\nThank you,\n{me}"),
        "invite": ("Invitation", 0, "Hi {who}! I would love to have you at {about}. When: [day and time]. Where: [place]. Bring nothing but yourself. Can you make it?\n\n{me}")}
@tool("letter_make", "A first draft of an everyday letter or message from a plain pattern: thank you, sorry, birthday, notice, a repair, a late invoice, a quote", PLAN, "write", {"kind": {**T, "enum": list(FORM)}, "who": T, "about": T, "amount": T}, need=["kind"])
def letter_make(ctx, kind, who="", about="", amount=""):
    title, mail, body = FORM[kind]; k = re.sub(r"^(?:my|the|our|an?) ", "", who.strip(), flags=re.I); L = context.named(k, ("contact",)) if k else []; c = L[0] if len(L) == 1 else None; me = store.meta("my_name") or ""
    about = re.sub(r"\bmy\b", "my", re.sub(r"^(?:for|about|to say|that|because of) ", "", about.strip(" ."), flags=re.I)); fam = k.lower() in ("mom", "mum", "mother", "dad", "father", "grandma", "grandpa", "grandmother", "grandfather", "aunt", "uncle"); to = c["name"].split()[0] if c else cap(k) if fam or k != k.lower() else "[name]"
    a = about or {"thanks": "[what they did]", "sorry": "[what happened]", "cover": "the position of [job]", "repair": "[what is broken] has not been working", "complain": "[what]", "invite": "[what you celebrate]"}.get(kind, "")
    if kind == "repair" and about and not re.search(r"\b(?:is|are|has|have|does|do|not)\b", about): a = re.sub(r"^(?:the|my|our) ", "", about); a = f"the {a.removeprefix('broken ')} is broken" if a.startswith("broken ") or not re.search(r"ing\b", a) else a
    text = body.format(who=to, about=a, About=cap(a), me=me or "[your name]", amount=re.sub(r"^\$?([\d,.]+)(?: ?dollars| bucks)?$", r"$\1", amount.strip()) if amount else "[amount]")
    d = store.put("draft", {"type": "mail" if mail else "message", "title": f"{title}: {to if to != '[name]' else k or 'no name yet'}", "subject": title, "text": text, "body": text, "status": "draft", "sent": False}, by=ctx["agent"], client=(c or {}).get("client") or "")
    say = "A first draft from a plain pattern" + (": fill the brackets with what is true, then" if "[" in text else ".") + (" send it yourself." if "[" in text else " You send it yourself."); return {"say": say, "detail": f"{say}\n\n{text}", "aloud": True, "draft": d["id"], "text": text, "items": [d], "sources": Q.tap(c, text, "mail" if mail else "", title if mail else "")}
IDEAS = ("Before and after: two screenshots of one page you improved, and the one change that mattered most.", "One mistake you see on every second website of a trade, like no phone number at the top, and how to repair it in five minutes.", "A question a client asked this week, with your plain answer.", "A 20 second screen recording: how fast your newest site opens on a phone.", "What a website really costs a small shop: the price, what is in it, what is not.", "Three signs that a contact form loses messages.", "A thank you to a client, with what their site does for them now, once they said yes to being shown.", "How you work: the first call, the draft, the check on a real phone, the day it goes live.")
@tool("post_ideas", "Ideas for posts that show your work, a new handful every day", AG, "read", {})
def post_ideas(ctx):
    import datetime as dt; i = dt.date.today().toordinal() * 3 % len(IDEAS); L = [IDEAS[(i + j) % len(IDEAS)] for j in range(3)]; return {"say": "Three for today:\n" + "\n".join(f"{n}. {x}" for n, x in enumerate(L, 1)) + "\nSay: write a post about, and which one.", "ideas": L}


WHO = r"(?: (?:to|for) (?P<who>(?:my |the |our |a |an )?[\w'-]+(?: (?-i:[A-Z][\w'-]+))?))?"; W = r"(?:please )?(?:write|draft|make|send|help me write|i need)(?: me)? (?:a |an |another )?(?:short |nice |quick |polite |formal )?"; NOTE = r"(?:note|letter|e-?mail|text|message|card)"
_new = [(re.compile(rf"^(?:{p})$", re.I), t, a) for p, t, a in (
    (rf"{W}thank(?:s|[- ]you)(?: {NOTE})?{WHO}(?: (?P<about>(?:for|about) .+))?", "letter_make", {"kind": "thanks"}), (rf"{W}(?:happy )?birthday (?:{NOTE}|wish(?:es)?|greeting){WHO}", "letter_make", {"kind": "birthday"}),
    (rf"{W}{NOTE}{WHO} (?:apologi[sz]ing|saying sorry|to apologi[sz]e|to say sorry) for (?:being late|running late)", "letter_make", {"kind": "late"}), (rf"{W}(?:apology|sorry)(?: {NOTE})?{WHO}(?: (?P<about>(?:for|about) .+))?|{W}{NOTE}{WHO.replace('<who>', '<who2>')} (?:apologi[sz]ing|saying sorry|to apologi[sz]e|to say sorry)(?: (?P<about2>(?:for|about) .+))?", "letter_make", {"kind": "sorry"}),
    (rf"{W}(?:letter of resignation|resignation(?: (?:letter|e-?mail))?|two weeks'? notice){WHO}", "letter_make", {"kind": "notice"}), (rf"{W}(?:cover letter|job application)(?: for (?P<about>.+))?", "letter_make", {"kind": "cover"}),
    (rf"{W}{NOTE} (?:to|for) (?P<who>(?:my |the |our )?(?:landlord|landlady|property manager|building manager|super|plumber|electrician))(?: (?P<about>(?:about|that|because) .+))?", "letter_make", {"kind": "repair"}),
    (rf"{W}(?:late payment|payment|overdue invoice|invoice) (?:reminder|{NOTE}){WHO}|what (?:should|do|can) i (?:say|write|tell)(?: to)? (?P<who2>(?:a|the|my) (?:client|customer)) (?:who|that) (?:is late(?: paying| with .+)?|(?:has not|hasn't|didn't|did not|won't|does not|doesn't) pa(?:y|id).*)", "letter_make", {"kind": "unpaid"}),
    (rf"{W}(?:quote|quotation|estimate){WHO}(?: (?:for|of|at) (?P<amount>{Q.AM}))?", "letter_make", {"kind": "quote"}), (rf"{W}(?:complaint|letter of complaint|complaint (?:letter|e-?mail)){WHO}(?: about (?P<about>.+))?", "letter_make", {"kind": "complain"}), (rf"{W}(?:party |birthday |dinner )?invit(?:e|ation)(?: {NOTE})?{WHO}(?: (?:to|for) (?P<about>.+))?", "letter_make", {"kind": "invite"}),
    (r"what (?:should|can|could|do) i post(?: today| tomorrow| next| about)?|(?:give me |i need |any )?(?:some |a |an )?(?:new )?(?:content|post|video|reel|instagram|marketing) ideas?(?: for .+)?|(?:give me |i need )?(?:some |a |an )?ideas? for (?:a |my |the )?(?:next )?(?:posts?|content|reels?|videos?|instagram)", "post_ideas", {}),
)]
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_letters"]
def early_letters(text): return None if brain.claude_ready() is True else E.everyday(text, _new)
tools.EARLY.append(early_letters)
