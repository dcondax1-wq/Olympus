"""THE ROOFING KIT: the words for the phone (agency/roofing_kit.json) and the four papers for the meeting (agency/roofing/*.html).

    python -m agency.roofing_kit                 check the words and the prices, then write the papers again
    python -m agency.roofing_kit --check         only check

Papers (print or show on the phone; blank lines instead of names, so no real shop is ever in the repo):
  offer.html         the one-page offer            agreement.html      the agreement (the same words as agency/makers/papers.py)
  report-sample.html a proof report, marked SAMPLE  first-7-days.html   what happens after a yes, MHIC number first
Every price and term comes from agency/pricebook.json. Nothing here sends, calls or charges anything.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from agency import config as CFG  # noqa: E402
from agency.makers import papers as P  # noqa: E402
from agency.makers import shell as S  # noqa: E402
from agency.trade_scripts import BANNED, MAX_OPENER_WORDS  # noqa: E402

KIT = os.path.join(ROOT, "agency", "roofing_kit.json")
OUT = os.path.join(ROOT, "agency", "roofing")
BLANK = "____________________"
ROOF_NEVER = re.compile(r"free roof|(?:cover|waive|pay) (?:your|the) deductible|handle (?:your|the) (?:insurance )?claim|we built you|guarantee|our (?:other )?clients", re.I)


def load(path=KIT) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def book() -> dict:
    with open(os.path.join(ROOT, "agency", "pricebook.json"), encoding="utf-8") as f:
        return json.load(f)


def spoken(k: dict) -> list:
    """every line that is said out loud -> (where, words)"""
    out = []

    def walk(x, p):
        if isinstance(x, dict):
            for a, b in x.items():
                if a in ("say", "if_yes", "if_silent", "pick", "if_far", "if_still_no", "if_think") and isinstance(b, str):
                    out.append((p + "." + a, b))
                elif a not in ("rules", "honest"):
                    walk(b, p + "." + a)
        elif isinstance(x, list):
            for i, b in enumerate(x):
                walk(b, f"{p}[{i}]")
    walk(k, "")
    return out


def sentences(t: str) -> int:
    return len([s for s in re.split(r"[.?!]+(?:\s|$)", t) if s.strip()])


def problems(k: dict, b: dict | None = None) -> list:
    """[] = the words are fit to use"""
    b, bad = b or book(), []
    p = next(x for x in b["packages"] if x["id"] == k["offer"]["pricebook_id"])
    dep = p["setup"] * b["deposit_pct"] / 100
    want = dict(setup=p["setup"], monthly=p["monthly"], min_months=p["min_months"], deposit=dep, launch_day=p["setup"] - dep, to_try=p["setup"] + p["monthly"] * p["min_months"], notice_days=b["care_plan"]["notice_days"],
                live_days=P.offer_days(p["id"]))
    bad += [f"offer.{a} is {k['offer'].get(a)}, the price book says {v:g}" for a, v in want.items() if k["offer"].get(a) != v]
    ok = {f"{v:,.0f}" for v in (want["setup"], want["monthly"], dep, want["launch_day"], want["to_try"])}
    for where, t in spoken(k):
        for m in re.findall(r"\$([\d,]+)", t):
            if m not in ok:
                bad.append(f"{where}: ${m} is not in the price book")
        if BANNED.search(t) or ROOF_NEVER.search(t):
            bad.append(f"{where}: a promise or a word we never use")
        if "\u2014" in t:
            bad.append(f"{where}: a long dash")
    for o in [k["opener"], *k["openers"], k["picks_up"]["voicemail"]]:
        t = o["say"]
        n = len(t.split())
        if n > MAX_OPENER_WORDS + (6 if "{fact}" in t else 0) or ("leave" not in o and sentences(t) > 3):
            bad.append(f"too long ({n} words, {sentences(t)} sentences): {t[:40]}")
        if "sales call" not in t:
            bad.append("an opener does not say it is a sales call: " + t[:40])
    bad += [f"objection {o['id']}: more than two short sentences plus a question" for o in k["objections"] if sentences(o["say"]) > 4 or len(o["say"].split()) > 40]
    if len({o["id"] for o in k["outcomes"]}) != len(k["outcomes"]) or any(not o.get("next") for o in k["outcomes"]):
        bad.append("every outcome needs its own next step")
    return bad


# ------------------------------------------------------------------------------------------------ the papers
def job(cfg=None):
    """a blank client for the paper makers: no name, only lines to write on"""
    b, cfg = book(), cfg or CFG.load(CFG.EXAMPLE)
    a = {k: "" for k in ("name", "your_name", "phone", "email", "postal_address")}
    return SimpleNamespace(book=b, cfg=cfg, package=next(x for x in b["packages"] if x["id"] == "callengine"), pay="", state="MD", name=BLANK, address_line=BLANK, domain="", agency=a, goals="",
                           today=dt.date(2026, 12, 28), sample=False, slug="roofing-kit", mark_svg=ROOF, color="#1d4f7a", raw={}, start=dt.date(2026, 12, 28), hours=None, review_url="")


ROOF = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#1d4f7a"/><path d="M12 36 32 18l20 18M20 33v14h24V33" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
CSS = (".np .btn{margin-right:8px}.price{display:flex;flex-wrap:wrap;gap:16px 40px;margin:0 0 16px}.price p{margin:0}.price b{display:block;font-size:2.5rem;line-height:1.05}"
       ".stamp{border:3px solid currentColor;padding:12px 16px;font-weight:700;font-size:1.25rem;margin:0 0 24px}"
       "@media print{@page{size:letter;margin:.5in}body{font-size:10pt;line-height:1.4}h1{font-size:21pt!important;margin:0 0 4px!important}h2{font-size:11.5pt!important;margin:0!important}.lh{padding:0 0 8px!important;margin:0 0 10px!important}.lede{font-size:11pt!important;margin:0 0 6px!important}"
       "section.two{display:grid!important;grid-template-columns:1.55in 1fr!important;gap:4px .25in!important;margin:0!important;padding:8px 0!important;break-inside:avoid}section.two p{margin:0 0 4px!important;max-width:none!important}.l li{padding:3px 0!important;max-width:none!important}.ck{padding:3px 0!important;min-height:0!important}"
       "td,th{padding:4px 6px!important}.stamp{padding:6px 10px;font-size:12pt;margin:0 0 8px}.sg{grid-template-columns:1fr 1fr!important;gap:28px!important;margin-top:28px!important}footer{margin:8px 0 0!important;padding:6px 0 0!important}}")
PRINT = '<div class="btns np"><button class="btn p" type="button" data-print>Print or save as PDF</button></div>'


def _page(j, title, body, h1, lede):
    j2 = SimpleNamespace(**{**vars(j), "name": title})                # never an inside name on a page a roofer reads
    h = S.page(j2, title, body, h1=h1, lede=lede, label="For roofers near Frederick", home="", css=CSS, foot="Prices from the price book, December 28, 2026.")
    return re.sub(r"@font-face\{[^}]*\}\n?", "", h)                 # one file, nothing to load: works without internet


def offer(j) -> str:
    t, inc = P.terms(j), P.includes(j)
    body = (PRINT + S.sec("The price", f'<div class="price"><p><b>{t["setup"]}</b><span>to start: {t["deposit"]} now, {t["rest"]} the day it goes live</span></p><p><b>{t["monthly"]}</b><span>a month, {S.esc(t["term"])}</span></p></div>'
                          f'<p class="soft">After the third month, stop any time with {t["care"]["notice_days"]} days\' notice. Where Maryland taxes this work, {j.book["md_sales_tax_pct"]}% is added on its own line.</p>')
            + S.sec("What you get", S.ul(inc))
            + S.sec("What happens", S.ul([f"You sign one page and pay {t['deposit']}.", "You give us your MHIC license number and 5 to 10 photos of your own roofs.", f"You see the first version. {t['rounds']} rounds of changes are included.", f"Live about {P.offer_days('callengine')} days after your photos arrive."]))
            + S.sec("What we do not promise", "<p>Nobody can promise a place on Google, a number of calls or jobs. We promise the work on this page, and we show you the count every month.</p>")
            + S.sec("Who you call", f"<p>{BLANK} &nbsp; phone {BLANK}</p>"))
    return _page(j, "The offer", body, "Get found. Get called.", "For roofers in and around Frederick. One page, one price.")


def report(j) -> str:
    made_up = [["Calls from your Google listing", "11", "7"], ["Taps on the call button of your site", "9", "0"], ["Messages from the form", "3", "0"], ["New Google reviews", "4", "1"], ["Reviews answered", "4 of 4", "0 of 1"]]
    body = ('<p class="stamp">SAMPLE. A made-up company and made-up numbers. This is how your page would look, not a result we had.</p>' + PRINT
            + S.sec("The count", S.table(["What we count", "This month", "Month before"], made_up, num=(1, 2)), "Sample numbers")
            + S.sec("Where each number comes from", S.ul(["Calls from the listing: Google's own count in your Google Business Profile.", "Taps and messages: counted on your site. A tap is not always a finished call.", "Reviews: your Google listing, on the last day of the month."]))
            + S.sec("What we did", S.ul(["Put 6 photos of finished roofs on the site and the listing. (sample)", "Answered every new review within 2 days. (sample)"]))
            + S.sec("Next month", "<p>One thing only: ask the customers of the last 10 finished jobs for a review. (sample)</p>"))
    return _page(j, "Proof report, sample", body, "Your month on one page", "Calls, messages and reviews, next to the month before.")


def checklist(j) -> str:
    t = P.terms(j)
    days = [("Day 1: the yes", ["Agreement signed by both. Each keeps a copy.", f"{t['deposit']} paid with the payment link. No card number on paper or in a text.",
                              S.H_("<b>MHIC license number written down.</b> Check it on the state's site (labor.maryland.gov, Home Improvement Commission): the same company name, and still active. No number, no launch."),
                              "This week's calls written down, from Google's own count. That is the starting line for the report."]),
            ("Day 2: the material", ["5 to 10 photos of their own roofs. No stock photos shown as their work.", "Towns they cover, hours, the phone number that rings.", "They add you as a manager on their Google profile. Never ask for their password.", "The domain is in their name, not yours."]),
            ("Day 3: the first version", ["Name and MHIC number on every page.", "Every claim is one they can prove: years, insurance, warranty.", "No \"free roof\", nothing about paying a deductible or handling an insurance claim.", "You opened it on your own phone and tapped the call button: their phone rang."]),
            ("Day 4: their changes", [f"They look at it on their phone. {t['rounds']} rounds of changes are included.", "They approve the words of the review request. It goes to every customer, not only the happy ones. No gift for a review."]),
            ("Day 5: live", ["Their yes in writing (a text is enough).", f"{t['rest']} paid, then it goes live.", "Google profile: site link, hours and photos are right."]),
            ("Days 6 and 7: after", ["Call them: \"Did anybody call you from it?\"", "Answer any new review.", "Put day 30 in the calendar: the first report, in person."])]
    body = PRINT + "".join(S.sec(h, S.checks(x, f"d{i}_")) for i, (h, x) in enumerate(days, 1))
    return _page(j, "After the yes", body, "The first 7 days", "Tick as you go. The MHIC number comes first: every home improvement ad in Maryland needs the name and the license number.")


def build(out=OUT) -> list:
    j = job()
    files = {"offer.html": offer(j), "report-sample.html": report(j), "first-7-days.html": checklist(j)}
    for n, h in files.items():
        S.put(out, n, h)
    P.agreement(j, out, P.terms(j))                                  # the same agreement every client gets, with blank lines
    p = os.path.join(out, "agreement.html")
    with open(p, encoding="utf-8") as f:
        h = f.read()
    h = re.sub(r"@font-face\{[^}]*\}\n?", "", h).replace('href="proposal.html">Back to the proposal', 'href="offer.html">Back to the offer').replace('<a class="back" href="../index.html">All work</a>', "")
    h = h.replace(f"<b>{BLANK}</b><small>Agreement</small>", "<b>The agreement</b><small>For roofers near Frederick</small>").replace(f"<title>Agreement | {BLANK}</title>", "<title>The agreement</title>")
    h = h.replace("</style>", CSS + "</style>", 1).replace(f"Prepared for {BLANK}, December 28, 2026.", "Prices from the price book, December 28, 2026.")
    S.put(out, "agreement.html", h)
    return sorted([*files, "agreement.html"])


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    bad = problems(load())
    print("\n".join("[NO] " + b for b in bad) or "the words and the prices are fine")
    if bad:
        return 1
    if "--check" not in a:
        print("written: agency/roofing/ " + ", ".join(build()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
