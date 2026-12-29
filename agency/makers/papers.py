"""Proposal + agreement, care plan, progress page + monthly report. Every price is read from agency/pricebook.json."""
from __future__ import annotations

import datetime as dt
import json
import os

from agency import config as CFG
from agency.makers import shell as S
from agency.pricebook import usd

E, H_ = S.esc, S.H_


def day(d: dt.date) -> str:
    return f"{d:%B} {d.day}, {d.year}"


def includes(job) -> list:
    """What the package holds, said to the client. Numbers come from the price book; the owner's own list in agency/config.json wins when he changed it."""
    p, mine = job.package, list(CFG.package(job.cfg, job.package["config_id"]).get("includes") or [])
    with open(CFG.EXAMPLE, encoding="utf-8") as f:
        if mine and mine != list(CFG.package(json.load(f), p["config_id"]).get("includes") or []):
            return mine
    return {"starter": [f"Up to {p.get('pages', 5)} pages: home, services, about, reviews, contact", "Your phone number one tap away, and a contact form that reaches your inbox", "Your logo, your photos, your words", "Quick and easy to read on every phone",
                        "Your own domain, registered in your name", "Your Google Business Profile linked to the site"],
            "callengine": ["A one-page site made for calls, or a tune-up of the one you have", "Your Google Business Profile set up and kept fresh: updates, photos, hours", "A review request after every job, in words you approved", "An answer to every review, which you read first",
                           "A one-page report each month: calls, reviews and map views, in plain words"],
            "signature3d": ["Everything in the Starter site", "A 3D tour, or your products in 3D", "See it in your own room on phones that can do it", "A still picture where 3D does not work"]}.get(p["id"], mine)


def terms(job) -> dict:
    b, p = job.book, job.package
    dep = p["setup"] * b["deposit_pct"] / 100
    term = b["care_plan"]["term_months"]
    return {"setup": usd(p["setup"]), "monthly": usd(p["monthly"]), "deposit": usd(dep), "rest": usd(p["setup"] - dep), "pct": b["deposit_pct"], "care": b["care_plan"], "invoice": b["invoice"], "rounds": b["revision_rounds"],
            "term": f"{p['min_months']}-month minimum, then month to month" if p.get("min_months") else f"{term}-month term, then month to month", "days": p.get("days"), "nothing_down": b["no_upfront"] if p["id"] == "starter" and job.pay != "once" else None, "only_monthly": job.pay == "none"}


def services_in(job, all_services) -> tuple:
    return [s for s in all_services if job.package["id"] in s["in"]], [s for s in all_services if job.package["id"] not in s["in"]]


def proposal(job, out) -> str:
    from agency.makers.registry import load_services
    t, p = terms(job), job.package
    inside, extra = services_in(job, load_services())
    goal = job.goals.rstrip(".") if job.goals else ""
    lede = (f"You told us the goal: {goal}. " if goal else "") + "This is what we would make for you, what it costs, and what happens first."
    price = (f'<div class="price"><p><b>{t["setup"]}</b><span>to build it, once</span></p><p><b>{t["monthly"]}</b><span>a month, {E(t["term"])}</span></p></div>'
             f'<p>Half to start: <b>{t["deposit"]}</b> now, <b>{t["rest"]}</b> on launch day before it goes live.</p>')
    if t["only_monthly"]:
        n = t["nothing_down"]
        price = (f'<div class="price"><p><b>$0</b><span>to start</span></p><p><b>{usd(n["monthly"])}</b><span>a month for {n["months"]} months, care included</span></p></div>'
                 f'<p>After that it becomes the {usd(job.book["care_plan"]["monthly"])} care plan.</p>')
    elif t["nothing_down"]:
        n = t["nothing_down"]
        price += f'<p>Or nothing to start: <b>{usd(n["monthly"])}</b> a month for {n["months"]} months, care included. After that it becomes the {usd(job.book["care_plan"]["monthly"])} care plan.</p>'
    if job.state == "MD":
        price += f'<p class="soft">Where Maryland taxes this work, {job.book["md_sales_tax_pct"]}% is added on its own line of the invoice.</p>'
    first = "first payment" if t["only_monthly"] else "deposit"
    when = f"Live within {t['days']} days of your {first} and your photos." if t["days"] else "We agree the launch date in writing before you pay anything."
    steps = [(f"You say yes in writing and pay the first month ({usd(t['nothing_down']['monthly'])})." if t["only_monthly"] else f"You say yes in writing and pay the deposit ({t['deposit']})."), "You send your logo, 5 to 10 photos and anything we got wrong.", f"You see the first version. You get {t['rounds']} rounds of changes.", when]
    css = ".price{display:flex;flex-wrap:wrap;gap:16px 56px;margin:0 0 24px}.price p{margin:0}.price b{display:block;font:700 clamp(2.75rem,2rem + 3vw,4rem)/1 var(--dis);letter-spacing:-.04em;font-variant-numeric:tabular-nums}.price span{color:var(--soft)}.sg{display:grid;gap:32px 48px;margin-top:40px}@media(min-width:640px){.sg{grid-template-columns:2fr 1fr}}.sg div{border-top:1px solid var(--ink);padding-top:8px;color:var(--soft);font-size:.9375rem}"
    body = ('<div class="btns np"><button class="btn p" type="button" data-print>Print or save as PDF</button><a class="btn" href="agreement.html">Read the agreement</a></div>'
            + S.sec("The price", price, p["name"])
            + S.sec("What you get", S.ul(includes(job)))
            + S.sec("In this package", S.ul(H_(f'<b>{E(s["title"])}</b><br><span class="soft">{E(s["line"])}</span>') for s in inside), "The first version of each is in your folder.")
            + S.sec("Not in this price", "<p>We prepared these as well, so you can see them. They are extra, and we write the price down before any work starts.</p>" + S.ul(s["title"] for s in extra))
            + S.sec("What happens first", '<ol class="l">' + "".join(f'<li><b class="num">{i}.</b> {E(x)}</li>' for i, x in enumerate(steps, 1)) + "</ol>")
            + S.sec("What we do not promise", "<p>Nobody can promise a place on Google, a number of calls or sales. We promise the work on this page, done properly and on time.</p>")
            + S.sec("Yes", f'<p>Reply "I agree" to the email this came with, or sign here. This offer stands until {day(job.today + dt.timedelta(days=14))}.</p><div class="sg"><div>{E(job.name)}: name and signature</div><div>Date</div></div>'))
    S.put(out, "proposal.html", S.page(job, "Proposal", body, h1=f"A plan for {job.name}", lede=lede, css=css))
    agreement(job, out, t)
    return (f"{p['name']}: nothing upfront, {usd(t['nothing_down']['monthly'])}/month" if t["only_monthly"] else f"{p['name']}: {t['setup']} + {t['monthly']}/month") + "; proposal and agreement"


def agreement(job, out, t):
    p, a, c = job.package, job.agency, t["care"]
    blank = "_______________"
    late = t["invoice"]["pause_after_days"]
    leave = (f"This package runs at least {p['min_months']} months, then month to month." if p.get("min_months") else f"The care plan has a {c['term_months']}-month term from launch day, then month to month.")
    parts = [
        ("Who", f"{a['name'] or blank} (\"we\"), {a['postal_address'] or blank}, and {job.name} (\"you\"), {job.address_line}. Package: {p['name']}" + (f" for {job.domain}." if job.domain else ".")),
        ("What we do", "; ".join(x[0].lower() + x[1:] if i and not (x[:2].isalpha() and x[:2].isupper()) and not x.startswith("Google") else x for i, x in enumerate(includes(job))) + ". Anything else is priced in writing before we start."),
        ("What you pay", (f"Nothing to start. {usd(t['nothing_down']['monthly'])} a month for {t['nothing_down']['months']} months, care included, then the {usd(c['monthly'])} care plan. " if t["only_monthly"] else f"{t['setup']} to build it: {t['deposit']} to start and {t['rest']} on launch day before it goes live. Then {t['monthly']} a month. ")
                         + (f"Or, instead: {usd(t['nothing_down']['monthly'])} a month for {t['nothing_down']['months']} months with nothing to start, care included. " if t["nothing_down"] and not t["only_monthly"] else "")
                         + f"Invoices are due in {t['invoice']['due_days']} days. After {late} days late, work pauses until paid."),
        ("When", (f"We go live within {t['days']} days of your {'first payment' if t['only_monthly'] else 'deposit'} and your content. " if t["days"] else "We agree the launch date in writing. ") + f"Late content moves the date, not the price. You get {t['rounds']} rounds of changes before launch."),
        ("What is yours", "Your domain is in your name and you keep the login. Your words, photos and logo are always yours. Once you have paid in full, so are the finished pages. You promise you may use everything you send us, and that it is true."),
        ("Care", f"Hosting, updates, backups and small edits up to {c['edit_minutes']} minutes a month. {leave} After that, stop any time with {c['notice_days']} days' notice by email. You always get a full copy of your files."),
        ("No promised results", "We build it properly. We do not promise Google rankings, calls, visitors or sales."),
        ("If something goes wrong", "The most either side can owe the other is what you paid us in the last 12 months. Neither side pays for lost profits. " + ("Maryland" if job.state == "MD" else "Your state's") + " law applies. Changes to this page count only in writing; email is fine."),
    ]
    css = ".sg{display:grid;gap:48px;margin-top:40px}@media(min-width:640px){.sg{grid-template-columns:1fr 1fr}}.sg div{border-top:1px solid var(--ink);padding-top:8px;color:var(--soft)}"
    body = ('<div class="btns np"><button class="btn p" type="button" data-print>Print or save as PDF</button><a class="btn" href="proposal.html">Back to the proposal</a></div>'
            '<p class="soft">A plain-words template, not legal advice. Both sides should have a lawyer read it before the first signature.</p>'
            + "".join(S.sec(f"{i}. {h}", f"<p>{E(x)}</p>") for i, (h, x) in enumerate(parts, 1))
            + S.sec("Signed", f'<p>Or reply "I agree" by email.</p><div class="sg"><div>{E(job.name)}, name and date</div><div>{E(a["name"] or "The studio")}, name and date</div></div>'))
    S.put(out, "agreement.html", S.page(job, "Agreement", body, h1="The agreement, on one page", lede=f"Between us and {job.name}. Read it in three minutes.", css=css))


def invoice(job, out):
    """The deposit invoice as a draft: an owner's paper, it goes into the folder that is not for the client."""
    t, a = terms(job), job.agency
    due = job.start + dt.timedelta(days=t["invoice"]["due_days"])
    n, mo = t["nothing_down"], t["only_monthly"]
    now = usd(n["monthly"]) if mo else t["deposit"]
    line = f"{job.package['name']}: month 1 of {n['months']}, nothing upfront" if mo else f"{job.package['name']}: deposit, {t['pct']}% of {t['setup']}"
    later = f"Later: {now} each month until month {n['months']}, then the {usd(t['care']['monthly'])} care plan." if mo else f"Later: {t['rest']} on launch day, then {t['monthly']} a month." + (f" If they choose nothing upfront instead, use {usd(n['monthly'])} for month 1." if n else "")
    body = ('<div class="btns np"><button class="btn p" type="button" data-print>Print or save as PDF</button></div>'
            + S.sec("Draft", f'<p>Not sent and not a demand for payment. It becomes an invoice when you give it a number and send it.</p><p>Bill to: <b>{E(job.name)}</b>, {E(job.address_line)}</p>'
                             f'<p>From: <b>{E(a["name"] or "_______________")}</b>{", " + E(a["postal_address"]) if a["postal_address"] else ""}</p><p>Due: {day(due)} ({t["invoice"]["due_days"]} days)</p>')
            + S.sec("What for", S.table(["Line", "Amount"], [[line, now], [H_("<b>To pay now</b>"), H_(f"<b>{now}</b>")]], num=(1,))
                    + f'<p class="soft" style="margin-top:16px">{later}'
                    + (f' If Maryland tax applies, {job.book["md_sales_tax_pct"]}% is added as its own line.' if job.state == "MD" else "") + "</p>"))
    S.put(out, "invoice-deposit-draft.html", S.page(job, "First invoice, draft", body, h1="First month" if mo else "Deposit", lede=f"The first payment for {job.package['name']}, so the work can start." if mo else f"The first half of {job.package['name']}, so the work can start."))


def invoice_launch(job, out):
    """The second half, ready for launch day (dress rehearsal 2026-12-27: only the deposit was there). Nothing upfront = no second half."""
    t, a = terms(job), job.agency
    if t["only_monthly"]:
        return
    due = t["invoice"]["due_days"]
    body = ('<div class="btns np"><button class="btn p" type="button" data-print>Print or save as PDF</button></div>'
            + S.sec("Draft", f'<p>Not sent and not a demand for payment. It becomes an invoice when you give it a number and send it on launch day, before the site goes live.</p><p>Bill to: <b>{E(job.name)}</b>, {E(job.address_line)}</p>'
                             f'<p>From: <b>{E(a["name"] or "_______________")}</b>{", " + E(a["postal_address"]) if a["postal_address"] else ""}</p><p>Due: on launch day. {due} days at the latest.</p>')
            + S.sec("What for", S.table(["Line", "Amount"], [[f"{job.package['name']}: the rest, {100 - t['pct']}% of {t['setup']}", t["rest"]], [H_("<b>To pay now</b>"), H_(f"<b>{t['rest']}</b>")]], num=(1,))
                    + f'<p class="soft" style="margin-top:16px">From the next month: {t["monthly"]} a month, {E(t["term"])}.' + (f' If Maryland tax applies, {job.book["md_sales_tax_pct"]}% is added as its own line.' if job.state == "MD" else "") + "</p>"))
    S.put(out, "invoice-launch-draft.html", S.page(job, "Launch invoice, draft", body, h1="Launch day", lede=f"The second half of {job.package['name']}. When it has arrived, the site goes live."))


def go_live(job) -> list:
    dom = job.domain or "their domain"
    return ["Netlify: open app.netlify.com/drop and drag the website folder onto it. Or Cloudflare Pages: Workers and Pages, Create, Pages, Upload assets.",
            f"Add {dom} as the custom domain in the host's settings. The host shows the DNS lines to copy.", "Paste those lines where the domain was bought. The client does it, or shares their screen.",
            "Wait for the padlock (minutes to a few hours). Open the site on a phone and call the number.", "Send one message through the form. It must reach the client's inbox.", "Put the new address on the Google listing."]


def care(job, out) -> str:
    c = job.book["care_plan"]
    dom = job.domain or "the site"
    months = []
    y, m = job.start.year, job.start.month
    for i in range(1, 13):
        k = m - 1 + i
        months.append(dt.date(y + k // 12, k % 12 + 1, 1))
    every = [f"Open {dom} on a phone: fast, nothing broken, the padlock shows.", "Hours, phone and address match the Google listing, holiday hours too.", f"Your small edits, up to {c['edit_minutes']} minutes. Bigger work is quoted first.",
             "One test message through the form, to be sure it arrives.", "A copy of the site saved.", "One line to you: what changed this month."]
    quarter = ["Phone speed test. Anything under 90 gets fixed.", "Old photos replaced if you have new ones.", "Links to Facebook, maps and booking still work."]
    grid = "".join(f'<tr><td>{d:%B %Y}</td><td>{"Monthly and quarterly check" if i % 3 == 0 else "Monthly check"}</td><td><label class="bx"><input type="checkbox" data-s="m{i}" aria-label="{d:%B} done"></label></td></tr>' for i, d in enumerate(months, 1))
    body = (S.sec("Every month", S.ul(every)) + S.sec("Every three months", S.ul(quarter))
            + S.sec("The next twelve", f'<div class="scr"><table><thead><tr><th>Month</th><th>What</th><th>Done</th></tr></thead><tbody>{grid}</tbody></table></div>', "Ticks stay on this device.")
            + S.sec("How to ask for a change", "<p>Write one email: what to change, and the new words or photo. One email for several changes is best.</p>")
            + S.sec("If you ever leave", f"<p>Stop with {c['notice_days']} days' notice after the first {c['term_months']} months. You get a full copy of your files, and your domain was always yours.</p>"))
    css = "td{vertical-align:middle;padding-top:4px;padding-bottom:4px}.bx{display:block;margin:0}"
    S.put(out, "care-plan.html", S.page(job, "Care plan", body, h1="We keep it right, month after month", lede="What gets checked, when, and how you ask for a change.", css=css))
    return f"12 months of checks, {c['edit_minutes']} minutes of edits a month"


REPORT_JS = """
(function(){var K=['calls','forms','map','visits','reviews'],L={calls:'Calls',forms:'Form messages',map:'Map views',visits:'Website visits',reviews:'New reviews'},$=function(i){return document.getElementById(i)};
function v(i){var x=$(i).value.replace(/,/g,'').trim();return x===''||isNaN(+x)||+x<0?null:+x}
function draw(){var h='',n=0;K.forEach(function(k){var a=v(k),b=v(k+'0'),mx=Math.max(1,a||0,b||0);if(a!==null)n++;
var d=a===null?'not entered':b===null?'no number for last month':a===b?'same as last month':(a>b?'+':'')+(a-b).toLocaleString('en-US')+' against last month';
h+='<div class="kp"><b>'+L[k]+'</b><strong>'+(a===null?'&ndash;':a.toLocaleString('en-US'))+'</strong><span>'+d+'</span>'+(a===null?'':'<i style="width:'+Math.max(1,100*a/mx)+'%"></i>')+(b===null||a===null?'':'<i class="o" style="width:'+Math.max(1,100*b/mx)+'%"></i>')+'</div>'});
$('out').innerHTML=h;$('has').textContent=n?n+' of 5 numbers entered. Dark bar: this month. Pale bar: last month.':'Type the numbers above. Empty stays empty: nothing is guessed.'}
document.querySelectorAll('.f input').forEach(function(i){i.addEventListener('input',draw)});draw()})();
"""


def offer_days(pid: str) -> int:
    """The bigger packages' days to launch, from the published offers (the price book only gives the Starter's), so this page and the client desk agree."""
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "web_public", "agency", "offers", "offers.json"), encoding="utf-8") as f:
        return next((p["days"] for p in json.load(f)["packages"] if p["id"] == pid), 7)


def portal(job, out) -> str:
    d = job.package.get("days") or offer_days(job.package["id"])
    steps = [("Yes in writing, " + ("first month" if job.pay == "none" else "deposit") + " paid", 0), ("Logo, photos and words received", 1), ("First version ready to see", max(2, d - 4)), ("Your changes are in", max(3, d - 2)), ("Live on your own address", d)]
    rows = "".join(f'<label class="ck"><input type="checkbox" data-s="p{i}"><span><b>{E(x)}</b><br><span class="soft">{day(job.start + dt.timedelta(days=n))}</span></span></label>' for i, (x, n) in enumerate(steps))
    need = [x for x, ok in (("Your logo, or a photo of your sign or van", job.raw.get("logo")), ("5 to 10 photos of real work", job.raw.get("photos")), ("The link customers use to leave a Google review", job.review_url), ("Who holds the login of your domain", False),
                            ("Your opening hours", job.hours["ok"])) if not ok]
    body = (S.sec("The road to live", rows, f"Dates count from {day(job.start)} and move if the photos come later.") + S.sec("We still need", S.checks(need, "n"))
            + S.sec("Your files", '<p>Everything we made is on one page.</p><a class="btn" href="../index.html">Open all work</a>'))
    S.put(out, "progress.html", S.page(job, "Progress", body, h1="Where your project stands", lede="Tick a line when it is done. Nothing on this page is sent anywhere."))
    f = "".join(f'<div><label for="{k}">{l}</label><input id="{k}" data-s="{k}" inputmode="numeric" placeholder="This month"><input id="{k}0" data-s="{k}0" inputmode="numeric" placeholder="Last month" aria-label="{l}, last month"></div>'
                for k, l in (("calls", "Calls"), ("forms", "Form messages"), ("map", "Map views"), ("visits", "Website visits"), ("reviews", "New reviews")))
    css = (".enter .f{grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr))}.enter .f>div{display:grid;grid-template-columns:1fr 1fr;gap:0 8px}.enter label{grid-column:1/-1}.kp{display:grid;grid-template-columns:1fr auto;gap:4px 16px;padding:16px 0;border-top:1px solid var(--line)}.kp:first-child{border-top:0;padding-top:0}.kp strong{font:700 2rem/1 var(--dis);font-variant-numeric:tabular-nums;letter-spacing:-.03em;grid-row:span 2;align-self:center;grid-column:2;grid-row:1/3}"
           ".kp span{color:var(--soft);font-size:.9375rem}.kp i{grid-column:1/-1;height:12px;border-radius:3px;background:var(--ink);-webkit-print-color-adjust:exact;print-color-adjust:exact}.kp i.o{opacity:.35;height:6px}@media print{.enter{display:none}}")
    body = ('<div class="btns np"><button class="btn p" type="button" data-print>Save as PDF</button></div><div class="enter">' + S.sec("The numbers", f'<div class="f">{f}</div>', "From the Google listing, Search Console and you. This part does not print.") + "</div>"
            + S.sec("What happened", '<div id="out"></div><p class="soft np" id="has" style="margin-top:16px"></p>')
            + S.sec("In words", '<label for="did">What we did</label><textarea id="did" data-s="did"></textarea><label for="nx" style="margin-top:16px">The one next step</label><textarea id="nx" data-s="nx"></textarea>'))
    S.put(out, "monthly-report.html", S.page(job, "Monthly report", body, h1="Your month, in plain numbers", lede="Calls, messages and views, next to the month before.", css=css, js=REPORT_JS))
    return f"progress page with {len(steps)} dates, monthly report you type into"
