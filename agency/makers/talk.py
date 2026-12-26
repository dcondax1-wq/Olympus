"""Reviews, missed calls, social posts, ads, email and text. Drafts only: nothing in here can send."""
from __future__ import annotations

import csv
import datetime as dt
import html
import io
import json
import re
import urllib.parse
from email.message import EmailMessage

from agency.makers import shell as S
from agency.makers.web import cut, dot, season_of
from agency.upsells import common as K
from agency.upsells import qr as QR

E, H_ = S.esc, S.H_


def csv_text(rows) -> str:
    b = io.StringIO()
    csv.writer(b, lineterminator="\r\n").writerows(rows)
    return "\ufeff" + b.getvalue()


# ------------------------------------------------------------------------------------------------ reviews
def reviews(job, out) -> str:
    link, real, p = job.review_url or job.maps, bool(job.review_url), K.palette(job.color)
    code = QR.make(urllib.parse.quote(link, safe=":/?&=#%+,;@!~*'()[]$"), "M").svg(border=2, title="Opens the review page" if real else "Opens the place on Google Maps")
    S.put(out, "review-code.svg", code)
    v = job.trade["job"]
    asks = [("In person", f"Thank you for choosing us. If you have a minute, a Google review helps people in {job.town} find us. This code opens it. Say it the way it was."),
            ("Text, same day", f"Hi [first name], it's {job.name}. Thank you for today. If you have a minute, would you tell others how it went? {link}\nReply STOP and we won't text again."),
            ("Email, next day", f"Subject: How did we do?\n\nHi [first name],\n\nThank you for choosing {job.name}. Would you write a short review? Good or bad, it helps us and it helps your neighbors.\n\n{link}\n\nIf something was not right, reply to this email and we will look at it.\n\n{job.name}\n{job.phone}")]
    reps = [("5 stars, with words", "Thank you, [first name]. I'm glad [the thing they named] worked out. Call us any time."), ("5 stars, no words", "Thank you, [first name]. We appreciate it."),
            ("3 stars", f"Thank you for the honest note, [first name]. I'd like to hear what we could have done better. Please call {job.phone} and ask for [owner's name]."),
            ("1 star, a real customer", f"I'm sorry this went wrong, [first name]. This is not how we want it to be. Please call me at {job.phone} so I can make it right. [owner's name]"),
            ("1 star, nobody we know", f"We take every review seriously, but we cannot find this {v} in our records. Please call {job.phone} so we can look into it.")]
    if job.trade["group"] == "health":
        reps = [(a, "Thank you for taking the time to write. Your privacy matters to us, so we do not discuss visits here. " + (f"Please call {job.phone}." if "star" in a and a[0] in "13" else "We wish you well.")) for a, _ in reps]
    css = (f".card6{{width:100%;max-width:400px;aspect-ratio:105/148;background:{p['fill']};color:{p['ink']};border-radius:14px;padding:32px;display:flex;flex-direction:column;justify-content:space-between;-webkit-print-color-adjust:exact;print-color-adjust:exact}}"
           ".card6 b{font:750 clamp(2rem,1.6rem + 2vw,2.75rem)/1 var(--dis);letter-spacing:-.03em}.card6 .q{background:#fff;border-radius:10px;padding:8px;width:176px;height:176px}.card6 .q svg{width:100%;height:100%;display:block}.card6 small{font-size:1rem}@media print{.card6{width:105mm;height:148mm;max-width:none}}")
    warn = "" if real else '<p><b>Before printing:</b> this code opens your place on Google Maps, not the review box. Send us the review link from your Google profile (Ask for reviews, Copy link) and we make it again.</p>'
    body = (S.sec("The card", warn + f'<div class="card6"><b>How did we do?</b><div><div class="q">{code}</div></div><small>Point your phone camera here.<br>{E(job.name)}</small></div><div class="btns np"><button class="btn p" type="button" data-print>Print the card</button><a class="btn" href="review-code.svg" download>Just the code</a></div>', "A6 size. On the counter, or handed over at the end.")
            + S.sec("How to ask", "".join(S.copy(a, b) for a, b in asks), "Ask everyone, once.")
            + S.sec("How to answer", "".join(S.copy(a, b) for a, b in reps), "Within two days. You read every reply before it goes up.")
            + S.sec("Four rules", S.ul(["Ask every customer, not only the happy ones.", "No gift, discount or prize for a review.", "Never write one for somebody else.", "Text only people who said yes to texts. STOP means stop."])))
    S.put(out, "reviews.html", S.page(job, "Reviews", body, h1="Ask once. Ask everyone.", lede="A card to hand over, three ways to ask, and an answer for every kind of review.", css=css))
    return f"review card, {len(asks)} ways to ask, {len(reps)} replies" + ("" if real else "; the code needs their review link")


# ------------------------------------------------------------------------------------------------ missed calls
def calls(job, out) -> str:
    em, v = job.trade["emergency"], job.trade["job"]
    hrs = f"We are open {job.hours_line}." if job.hours["ok"] else "We call back during working hours."
    danger = (" If you smell gas or anyone is in danger, leave the building and call 911 first." if job.trade["key"] in ("plumber", "hvac", "electrician") else " If anyone is in danger, call 911." if em or job.trade["group"] == "health" else "")
    texts = [("Missed call, open hours", f"Hi, this is {job.name}. Sorry we missed you, we are with a customer. What do you need, and where are you? We'll call you back. Reply STOP to opt out."),
             ("Missed call, closed", f"Hi, this is {job.name}. We are closed now. {hrs} Tell us what you need and we'll call when we open. Reply STOP to opt out."),
             ("They answered", "Thank you. Can I call you at [time]? If another time is better, just say so."), ("No answer after our call", f"Hi, {job.name} here. I just tried to call you back. Good time to try again? {job.phone}")]
    voice = [("Voicemail, open hours", f"You've reached {job.name}. We're with a customer right now. Leave your name, your number and what you need, and we'll call you back today."),
             ("Voicemail, closed", f"You've reached {job.name}. We're closed at the moment. {hrs} Leave your name, number and what you need, and we'll call you when we open.{danger}")]
    talk = [("Pick up", f"\"{job.name}, this is [name]. How can I help?\""), ("Ask three things", "\"What's going on?\" \"Where are you?\" \"When does it suit you?\""), ("Say what happens next", "\"I'll [come by / call you / send it] on [day] between [time] and [time].\""),
            ("Repeat the number", "\"Let me read your number back to you.\""), ("When you can't help", "\"That's not something we do. I'd rather tell you now than waste your time.\"")]
    S.put(out, "call-log.csv", csv_text([["Date", "Time", "Name", "Number", "What they need", "Missed? (yes/no)", "Called back at", "Booked? (yes/no)", "How they found us"]]))
    body = (S.sec("Text back", "".join(S.copy(a, b, f"{len(b)} characters") for a, b in texts), "Save them as shortcuts on the phone.")
            + S.sec("Voicemail", "".join(S.copy(a, b) for a, b in voice), "Record it standing up, in a quiet room.")
            + S.sec("On the phone", '<ol class="l">' + "".join(f'<li><b>{E(a)}</b><br>{E(b)}</li>' for a, b in talk) + "</ol>", "Under two minutes.")
            + S.sec("Count it", '<p><a href="call-log.csv" download>Call log</a>: one line per call. After two weeks you know how many calls you miss, and when.</p>')
            + S.sec("Before anything is automatic", "<p>These are words to send by hand. For automatic texts, your phone provider must register your business number first, and people must be able to stop them.</p>"))
    S.put(out, "missed-calls.html", S.page(job, "Missed calls", body, h1="A missed call is still a customer", lede="What to text, what to say, and how to see what you miss."))
    return f"{len(texts)} texts, {len(voice)} voicemail scripts, call log"


# ------------------------------------------------------------------------------------------------ social posts
def own_plan(job, year: int, month: int) -> list:
    """A plain month for a trade without a content pack: only from the intake, the season and general habits."""
    s, t = job.services, job.trade
    st, sl = t[season_of(month)]
    ideas = [(n, dot(l) + f"Call {job.phone}.", "service") for n, l in s[:4]] + [(st, sl, "season"), ("Meet the team", "Put a face to the name. Who will the customer meet first?", "photo"), ("Where we work", ", ".join(job.areas) + ".", "service"),
             ("Ask us", "What would you like to know about our work? Ask below and we answer.", "question"), ("When we are open", job.hours_line + ".", "hours"), ("Today at work", "One photo from today and one line about it.", "photo"),
             ("A thank-you", f"To everyone in {job.town} who chose us this month: thank you.", "thanks"), ("How it starts", "Call us, tell us what you need, and we agree on a time.", "service")]
    d, days = dt.date(year, month, 1), []
    while d.month == month:
        if d.weekday() in (0, 2, 4):
            days.append(d)
        d += dt.timedelta(days=1)
    return [{"n": i, "date": str(d), "weekday": f"{d:%A}", "time": "12:00", "headline": a, "sub": b, "caption": f"{a}\n\n{b}", "kind": k, "photo_idea": "", "check": "",
             "hashtags": ["#" + re.sub(r"[^A-Za-z0-9]", "", job.town), "#" + re.sub(r"[^A-Za-z0-9]", "", job.town + job.state), "#ShopLocal"], "alt": f"{job.name}: {a}. {b}"} for i, ((a, b, k), d) in enumerate(zip(ideas, days), 1)]


POST_JS = """
(function(){var P=JSON.parse(document.getElementById('pd').textContent),B=P.brand;
function wrap(c,t,w){var o=[],l='';t.split(/\\s+/).forEach(function(x){var y=l?l+' '+x:x;if(c.measureText(y).width>w&&l){o.push(l);l=x}else l=y});if(l)o.push(l);return o}
function fit(c,t,w,h,max,min,wt){for(var s=max;s>=min;s-=4){c.font=wt+' '+s+'px "Helvetica Neue",Arial,sans-serif';var L=wrap(c,t,w);if(L.length*s*1.04<=h&&L.every(function(x){return c.measureText(x).width<=w}))return{s:s,L:L}}return{s:min,L:wrap(c,t,w)}}
function draw(cv,p,W,H){cv.width=W;cv.height=H;var c=cv.getContext('2d'),k=(p.n-1)%4,bg=[B.fill,B.soft,'#11161c','#ffffff'][k],ink=[B.ink,'#11161c','#ffffff','#11161c'][k],ac=[B.ink,B.accent,'#ffffff',B.accent][k],m=88;
c.fillStyle=bg;c.fillRect(0,0,W,H);c.textBaseline='alphabetic';if('letterSpacing' in c)c.letterSpacing='-2px';
var top=H>W?300:m;c.fillStyle=ac;if(k===0||k===3){c.fillRect(m,top,120,14)}else{c.beginPath();c.arc(m+28,top+28,28,0,7);c.fill()}
var a=fit(c,p.headline,W-2*m,H>W?760:430,150,64,'800'),y=top+120+a.s*.72;c.fillStyle=ink;a.L.forEach(function(x){c.fillText(x,m,y);y+=a.s*1.04});
if('letterSpacing' in c)c.letterSpacing='0px';var b=fit(c,p.sub,W-2*m,H>W?420:220,44,30,'400');y+=24;b.L.forEach(function(x){c.fillText(x,m,y);y+=b.s*1.35});
var f=H>W?H-300:H-m;c.fillRect(m,f-78,W-2*m,3);c.font='700 38px "Helvetica Neue",Arial,sans-serif';c.fillText(B.name,m,f-14);c.font='400 34px "Helvetica Neue",Arial,sans-serif';c.textAlign='right';var pw=c.measureText(B.phone).width;c.textAlign='left';
c.font='700 38px "Helvetica Neue",Arial,sans-serif';if(c.measureText(B.name).width+pw<W-2*m-40){c.font='400 34px "Helvetica Neue",Arial,sans-serif';c.fillText(B.phone,W-m-pw,f-14)}else{c.font='400 34px "Helvetica Neue",Arial,sans-serif';c.fillText(B.phone,m,f+34)}}
var io='IntersectionObserver' in window?new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){io.unobserve(e.target);go(e.target)}})},{rootMargin:'600px'}):null;
function go(cv){draw(cv,P.posts[+cv.dataset.p],1080,1080)}
document.querySelectorAll('canvas[data-p]').forEach(function(cv){io?io.observe(cv):go(cv)});
document.addEventListener('click',function(e){var b=e.target.closest('[data-save]');if(!b)return;var i=+b.dataset.save,p=P.posts[i],s=b.dataset.k==='story',cv=document.createElement('canvas');draw(cv,p,1080,s?1920:1080);
cv.toBlob(function(bl){var a=document.createElement('a');a.href=URL.createObjectURL(bl);a.download=P.slug+'-'+p.date+(s?'-story':'')+'.png';a.click();setTimeout(function(){URL.revokeObjectURL(a.href)},4000)},'image/png')})})();
"""


def social(job, out) -> str:
    first = (job.start.replace(day=1) + dt.timedelta(days=32)).replace(day=1)
    checks, own = [], False
    try:
        from agency.content import make_posts as M
        plan = M.plan_month({"id": job.slug, "name": job.name, "trade": job.trade["key"] or job.trade_text, "city": f"{job.town}, {job.state}", "phone": job.phone, "email": job.email, "site_url": job.url,
                             "reviews": job.raw.get("reviews") or []}, first.year, first.month, 16, emoji=False)
        posts, checks = plan["posts"], list(plan["checks"])
    except ValueError:
        posts, own = own_plan(job, first.year, first.month), True
    for p in posts:                                         # the packs assume online booking and heating work: only say it when the intake does
        p["caption"] = p["caption"].replace("Book online: ", "More: ").replace(" or book at ", " or see ")
        if job.trade["key"] == "plumber":
            p["hashtags"] = [h for h in p["hashtags"] if h.lower() not in ("#hvac", "#heatingandcooling", "#acrepair", "#furnace")] or p["hashtags"]
    clean = lambda t: re.sub(r"\s+", " ", str(t).replace("*", "")).strip()
    tag = lambda p: " ".join(p["hashtags"][:5])
    rows = [["Date", "Day", "Time", "Caption", "Hashtags", "Picture description", "Ask the owner first", "Photo idea"]]
    data, h = [], ""
    for i, p in enumerate(posts):
        data.append({"n": i + 1, "date": p["date"], "headline": clean(p["headline"]), "sub": clean(p.get("sub") or "")})
        rows.append([p["date"], p["weekday"], p["time"], p["caption"], tag(p), p["alt"], p.get("check") or "", p.get("photo_idea") or ""])
        d = dt.date.fromisoformat(p["date"])
        t = dt.time.fromisoformat(p["time"])
        q = f'<p class="m"><b>Is this true?</b> {E(p["check"])}</p>' if p.get("check") else ""
        h += (f'<article class="po"><canvas data-p="{i}" width="1080" height="1080" role="img" aria-label="{E(p["alt"])}"></canvas><div>'
              + S.copy(f"{d:%A}, {d:%B} {d.day}", p["caption"] + "\n\n" + tag(p), f"Best around {t.hour % 12 or 12}:{t.minute:02d} {'AM' if t.hour < 12 else 'PM'}") + q
              + f'<div class="btns np"><button class="btn s" type="button" data-save="{i}">Save picture</button><button class="btn s" type="button" data-save="{i}" data-k="story">Save as story</button></div></div></article>')
    S.put(out, "posts.csv", csv_text(rows))
    p = K.palette(job.color)
    js = json.dumps({"slug": job.slug, "brand": {"fill": p["fill"], "ink": p["ink"], "soft": p["soft"], "accent": p["accent"], "name": job.name, "phone": job.phone}, "posts": data}, ensure_ascii=False).replace("</", "<\\/")
    css = ".po{display:grid;gap:16px 40px;padding:32px 0;border-top:1px solid var(--line)}.po canvas{width:100%;max-width:440px;height:auto;aspect-ratio:1;border-radius:14px;border:1px solid var(--line)}.po .cp{margin-bottom:8px}@media(min-width:760px){.po{grid-template-columns:minmax(0,5fr) minmax(0,6fr)}}@media print{.po{break-inside:avoid;grid-template-columns:2in 1fr}}"
    qs = S.sec("Yes or no first", S.checks(checks, "q"), "If the answer is no, skip that post.") if checks else ""
    body = qs + f'<section><h2>{first:%B %Y}</h2><p class="soft">Change any word. A real photo beats a drawn picture every time.</p>{h}</section><script type="application/json" id="pd">{js}</script>'
    S.put(out, "social-posts.html", S.page(job, "Social posts", body, h1=f"{len(posts)} posts for {first:%B}", lede="Save the picture, copy the words, post. Or load the list into your scheduler.", css=css, js=POST_JS))
    return f"{len(posts)} posts for {first:%B %Y}, square + story pictures" + (f", {len(checks)} question{'s' if len(checks) != 1 else ''} for the owner" if checks else "") + ("; general words (no pack for this trade)" if own else "")


# ------------------------------------------------------------------------------------------------ ads
CALC_JS = """
(function(){var $=function(i){return document.getElementById(i)},n=function(i){var x=parseFloat($(i).value.replace(/[$,%\\s]/g,''));return isFinite(x)&&x>0?x:null},u=function(x){return '$'+x.toLocaleString('en-US',{maximumFractionDigits:x<20?2:0})};
function go(){var j=n('job'),m=n('mar'),c=n('cls'),b=n('bud'),k=n('cpc'),r=n('rate'),t=$('be');if(!j||!m||!c){t.innerHTML='<p>Fill in the first three. They are your numbers, not ours.</p>';return}
if(m>100||c>100||(r&&r>100)){t.innerHTML='<p>A share cannot be over 100.</p>';return}
var pj=j*m/100,pl=pj*c/100,h='<p class="big">'+u(pl)+'</p><p>is the most one call or message may cost before you lose money. You keep '+u(pj)+' of a job, and '+c+' in 100 callers buy.</p>';
if(b)h+='<p>With '+u(b)+' a month you need <b>'+Math.ceil(b/pl)+'</b> calls or messages to break even, which is about <b>'+(Math.ceil(b/pj*10)/10)+'</b> jobs.</p>';
if(k&&r){var cl=k/(r/100);h+='<p>At '+u(k)+' a click and '+r+' in 100 visitors calling, one call costs about <b>'+u(cl)+'</b>. '+(cl<pl?'That is under your limit.':'That is over your limit: do not start like this.')+'</p>'}t.innerHTML=h}
document.querySelectorAll('.f input').forEach(function(i){i.addEventListener('input',go)});go()})();
"""


def ads_copy(job, name: str, line: str) -> tuple:
    town, short = job.town, job.name if len(job.name) <= 30 else cut(job.name, 30)
    heads = [f"{name} in {town}", name, f"{name} Near You", f"Call {short}", short, f"{job.trade['label']} in {town}", job.trade["ask"], f"Local to {town}", "Talk to a Real Person", "Tell Us What You Need", f"Serving {job.areas[-1]}" if len(job.areas) > 1 else f"In {town}, {job.state}", "Call or Send a Message", "See Hours and Directions", job.tagline]
    seen, h = set(), []
    for x in heads:
        if x and len(x) <= 30 and x.lower() not in seen:
            seen.add(x.lower())
            h.append(x)
    d = [f"{dot(line)}Call {job.name}.", f"{name} in {town} and nearby. Call or send a message.", f"Tell us what is going on and we agree on a time. {job.name}, {town}.", (f"Open {job.hours_line}." if job.hours["ok"] else f"Call {job.name} in {town}.")]
    d = [x for x in dict.fromkeys(d) if len(x) <= 90] or [cut(f"{name} in {town}. Call us.", 90)]
    if len(d) < 2:
        d.append("Call or send a message.")
    return h[:15], d[:4]


def ads(job, out) -> str:
    head = ["Campaign", "Campaign Status", "Ad Group", "Keyword", "Criterion Type", "Final URL", "Ad type"] + [f"Headline {i}" for i in range(1, 16)] + [f"Description {i}" for i in range(1, 5)]
    camp, url, rows, h, lens = f"{job.town} search", job.url, [head], "", 0
    pad = lambda x: x + [""] * (len(head) - len(x))
    towns = job.areas[:3]
    groups = job.services[:6]
    for n, l in groups:
        hs, ds = ads_copy(job, n, l)
        lens += len(hs) + len(ds)
        for k in dict.fromkeys([f"{n.lower()} {a.lower()}" for a in towns] + [f"{n.lower()} near me", n.lower()]):
            rows.append(pad([camp, "Paused", n, k, "Phrase", "", ""]))
        rows.append([camp, "Paused", n, "", "", url, "Responsive search ad"] + (hs + [""] * 15)[:15] + (ds + [""] * 4)[:4])
        h += S.copy(n, "HEADLINES\n" + "\n".join(hs) + "\n\nDESCRIPTIONS\n" + "\n".join(ds), "Words that show it: " + ", ".join([f"{n.lower()} {towns[0].lower()}", f"{n.lower()} near me"]))
    for x in job.trade["not"]:
        rows.append(pad([camp, "Paused", "", x, "Campaign Negative Phrase", "", ""]))
    S.put(out, "google-ads-import.csv", csv_text(rows))
    st, sl = job.trade[season_of(job.start.month)]
    meta = [("Show the work", f"{dot(job.about) or job.name + ' in ' + job.town + '. '}Tap to call or send a message.", "A real photo: before on the left, after on the right."), ("One service", f"{job.services[0][0]} in {job.town}. {dot(job.services[0][1])}Call {job.phone}.", "Hands at work, close up."), (st, sl, "The person who comes to the door, looking at the camera.")]
    f = "".join(f'<div><label for="{i}">{t}</label><input id="{i}" data-s="{i}" inputmode="decimal" placeholder="{p}"></div>' for i, t, p in (("job", "Average sale, $", "yours"), ("mar", "Share you keep, %", "after parts and labor"), ("cls", "Callers who buy, of 100", "count last month's"), ("bud", "Ad budget a month, $", "if you know"), ("cpc", "Cost of one click, $", "from Google's planner"), ("rate", "Visitors who call, of 100", "from your website")))
    css = ".big{font:750 clamp(2.75rem,2rem + 3vw,4rem)/1 var(--dis);letter-spacing:-.04em;margin:0 0 8px;font-variant-numeric:tabular-nums}#be{margin-top:32px;min-height:9rem}"
    body = (S.sec("Can ads pay for you?", f'<div class="f">{f}</div><div id="be" aria-live="polite"></div>', "Do this first. If the numbers do not work, we do not run ads.")
            + S.sec("Search ads", h + '<p>All of it in one file for Google Ads Editor: <a href="google-ads-import.csv" download>google-ads-import.csv</a>. Everything starts paused.</p>', "One group for each service.")
            + S.sec("Do not show us for", f"<p>{E(', '.join(job.trade['not']))}</p>", "People who type these are not customers.")
            + S.sec("Facebook and Instagram", "".join(S.copy(a, b, "Picture: " + c) for a, b, c in meta), "Three ads, one at a time, same budget each.")
            + S.sec("The first four weeks", '<ol class="l">' + "".join(f"<li><b>Week {i}.</b> {E(x)}</li>" for i, x in enumerate(["One service, one town. Count every call.", "Read what people really typed. Block what does not fit.", "Stop the weaker ad. Write one new one against the winner.", "Put the cost per call next to your limit above. Go on, change, or stop."], 1)) + "</ol>")
            + S.sec("The weekly report", S.table(["", "This week", "Last week"], [[x, "", ""] for x in ("Spent", "Calls and messages", "Cost per call", "Jobs booked", "Changed this week")]), "Empty until there are real numbers.")
            + S.sec("Whose money", "<p>The ad account is yours and your own card pays the platform. We never hold your ad money. Nobody can promise results from ads.</p>"))
    S.put(out, "ads.html", S.page(job, "Ads", body, h1="Know your number before you spend", lede="First the break-even. Then the ads, one group for each service, ready to load and switched off.", css=css, js=CALC_JS))
    return f"{len(groups)} ad groups, {lens} lines inside Google's limits, break-even sheet; all paused"


# ------------------------------------------------------------------------------------------------ email and text
def flows(job) -> list:
    n, j, q, ph = job.name, job.trade["job"], job.trade["quote"], job.phone
    st, sl = job.trade[season_of(job.start.month)]
    food = job.trade["group"] == "food"
    yr = job.trade["every"]
    gap = {1: "6 weeks", 2: "8 weeks", 6: "7 months", 12: "13 months"}[yr]
    f = [
        ("First hello", "Someone writes or fills in the form", [("Within minutes", "We got your message", f"Thank you for writing to {n}. We have your message and a person will read it. {'We are open ' + job.hours_line + '.' if job.hours['ok'] else ''}\n\nIn a hurry? Call {ph}."),
                                                               ("Next day, no contact yet", "Still want us to call?", f"We tried to reach you about your message. What time is best? Reply with a time, or call {ph}.")],
         f"{n}: we got your message and will call you. In a hurry? {ph}. Reply STOP to opt out."),
        (f"After the {q}", f"You sent a {q} and heard nothing", [("Day 2", f"Your {q}: any questions?", f"I sent you a {q} on [day]. Is anything unclear, or did something change? Reply here and I will answer myself."),
                                                                 ("Day 6", "Shall I keep a spot?", f"I am planning next week. If you want to go ahead with [what they asked for], tell me and I will hold a time for you."),
                                                                 ("Day 14", f"Shall I close your {q}?", "I don't want to bother you. If the answer is no, that is fine, just say so. If you still want it, reply yes and we will pick a day.")],
         f"{n}: any questions about your {q}? Reply here or call {ph}. Reply STOP to opt out."),
        (f"After the {j}", f"The {j} is done", [("Next day", "Is everything all right?", f"Thank you for choosing {n}. Is everything working the way it should? If not, reply and we will look at it."),
                                                ("Day 4", "Would you tell others?", f"If you have a minute, a short Google review helps your neighbors choose. Good or bad, say it the way it was.\n\n{job.review_url or '[your Google review link]'}")],
         f"{n}: thank you for choosing us. Is everything all right? Reply STOP to opt out."),
        ("Come back", f"No {j} for {gap}", [("Once", "It has been a while", f"We have not seen you for some time. If you need us, {'we would love to have you back' if food or job.trade['group'] in ('beauty', 'fitness') else 'we still have your details'}. Reply here or call {ph}."),
                                            ("Two weeks later", "Last note from us", "If you would rather not hear from us, use the link below and that is the end of it. If you do want to stay in touch, there is nothing to do.")],
         f"{n}: it has been a while. Need anything? {ph}. Reply STOP to opt out."),
        ("The season", st, [("Once, early", st, f"{sl}\n\nWant us to put you on the list? Reply with a day that suits you, or call {ph}.")], f"{n}: {st.lower()}. Want a time? Reply with a day. Reply STOP to opt out."),
        ("Once a year", f"It is time for {job.trade['again']}", [("The same month each year", f"Time for {job.trade['again']}?", f"A year goes fast. If you want {job.trade['again']}, reply with a day that suits you."), ("Two weeks later", "Know someone who needs us?", f"If a friend or neighbor in {job.town} asks who to call, we would be glad if you gave them our number: {ph}.")],
         f"{n}: time for {job.trade['again']}? Reply with a day or call {ph}. Reply STOP to opt out."),
    ]
    return f


def email(job, out) -> str:
    foot = f"{job.name}\n{job.address_line if job.address else '[your postal address: every marketing email needs one]'}\nYou get this because you are a customer or wrote to us. Unsubscribe: [link from your mail tool]"
    p, h, n = K.palette(job.color), "", 0
    fl = flows(job)
    for i, (name, when, mails, sms) in enumerate(fl, 1):
        inner = ""
        for k, (d, subj, text) in enumerate(mails, 1):
            n += 1
            full = f"Hi [first name],\n\n{re.sub(r' +', ' ', text).strip()}\n\n{job.owner or '[your name]'}\n{job.name}\n{job.phone}"
            m = EmailMessage()
            m["Subject"], m["X-Unsent"] = subj, "1"
            m.set_content(full + "\n\n--\n" + foot + "\n")
            m.add_alternative(f'<!doctype html><html lang="en"><body style="margin:0;background:#f4f6fa"><div style="max-width:560px;margin:0 auto;padding:24px;background:#fff;font:16px/1.55 Arial,sans-serif;color:#11161c"><div style="border-top:6px solid {p["fill"]};padding-top:16px;font-weight:bold">{E(job.name)}</div>'
                              + "".join(f"<p>{E(x).replace(chr(10), '<br>')}</p>" for x in full.split("\n\n")) + f'<p style="font-size:13px;color:#4a566d;border-top:1px solid #d9dfe9;padding-top:12px">{E(foot).replace(chr(10), "<br>")}</p></div></body></html>', subtype="html")
            S.put(out, f"drafts/{i}{'abc'[k - 1]}-{re.sub(r'[^a-z0-9]+', '-', subj.lower()).strip('-')}.eml", m.as_string())
            inner += S.copy(d, f"Subject: {subj}\n\n{full}")
        inner += S.copy("Text version", sms, f"{len(sms)} characters. Only to people who said yes to texts.")
        h += S.sec(f"{i}. {name}", inner, "Starts when: " + when[0].lower() + when[1:] + ".")
    extra = '<p><b>Health privacy:</b> no diagnosis, treatment or visit details in an email or text. Ask your privacy officer before you load a patient list.</p>' if job.trade["group"] == "health" else ""
    body = h + S.sec("Before you send", extra + S.checks(["Everyone on this list gave permission.", "The unsubscribe link works. I tried it.", "Our postal address is in the footer.", "The subject says what is inside.", "Texts only between 8 AM and 9 PM.", "I sent it to myself first."], "b") + f'<p style="margin-top:16px">The {n} emails are also in the <b>drafts</b> folder. They open in a mail program as unsent drafts.</p>') + S.sec("The footer", S.copy("In every email", foot))
    S.put(out, "email-and-text.html", S.page(job, "Email and text", body, h1="Six moments worth a message", lede=f"{n} short emails and {len(fl)} texts. You read them, you change them, you press send."))
    return f"{len(fl)} series, {n} email drafts, {len(fl)} texts; nothing sent"
