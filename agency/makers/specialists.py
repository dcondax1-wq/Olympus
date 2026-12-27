"""THE SPECIALISTS' BUILDERS, called by deliver next to our own pages (captain, 2026-12-26). Files only, nothing is sent.

  ads    node tools/web_public/agency/ads/build.mjs      a page and nine pictures per service, the Google file
  email  node tools/web_public/agency/email/cli.mjs      finished emails, schedule, texts (about 7 s: it starts first and runs beside the rest)
  seo    agency/seo.py make()                            page plan, searches, schema, Google profile words
Our own page becomes the cover and shows THEIR words, so a client never gets two versions of one text. What is meant for the owner (plans with
assumed budgets, how-to files) goes to his folder. No Node, a fault, or words that do not fit the trade: our own version, and the table says why.
"""
from __future__ import annotations

import concurrent.futures as cf
import csv
import glob
import json
import os
import re
import shutil
import subprocess
import tempfile

from agency import ROOT
from agency.makers import talk, web
from agency.upsells import common as K

APPS = os.path.join(ROOT, "tools", "web_public", "agency")
# trades the campaign maker really writes for. It sends a plumber heating and AC emails ("reply with your filter size"): not true for him, so not used
MAIL = {"dentist": "dentist", "dental": "dentist", "hvac": "hvac", "heating": "hvac", "barber": "barber", "barbershop": "barber", "auto": "auto", "auto repair": "auto", "mechanic": "auto", "landscaping": "landscaping",
        "landscaper": "landscaping", "cafe": "cafe", "coffee": "cafe", "gym": "gym", "fitness": "gym", "law": "law", "lawyer": "law", "attorney": "law", "law office": "law", "contractor": "contractor", "builder": "contractor",
        "grooming": "grooming", "groomer": "grooming", "pet grooming": "grooming", "pet groomer": "grooming", "medspa": "medspa", "med spa": "medspa", "bakery": "bakery"}


class NotHere(Exception):
    """This builder cannot do this client: the sentence goes into the table."""


def mail_trade(job) -> str:
    t = re.sub(r"[\s_-]+", " ", str(job.raw.get("trade") or "").lower()).strip()
    return MAIL.get(t, "")


def node(script: str, *args, wait: int) -> str:
    exe = shutil.which("node")
    if not exe:
        raise NotHere("no Node on this machine")
    path = os.path.join(APPS, *script.split("/"))
    if not os.path.isfile(path):
        raise NotHere("its builder is not here")
    try:
        r = subprocess.run([exe, path, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=wait, cwd=ROOT)
    except subprocess.TimeoutExpired:
        raise NotHere(f"its builder took over {wait} seconds") from None
    if r.returncode:
        raise NotHere("its builder stopped: " + ((r.stderr or r.stdout).strip().splitlines() or ["no reason given"])[-1][:120])
    return r.stdout


def facts(job, to: str) -> tuple:
    """The client file for the specialists: one color, whole address, their review link."""
    from agency.deliver import intake_for
    path = intake_for(job, to)
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    raw.update(color=job.color, brand_color=job.color, review=job.review_url, owner=job.owner)
    return path, raw


def give(src: str, dst: str) -> None:
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)


def with_ours(job, out, theirs, ours):
    try:
        return theirs(job, out)
    except NotHere as e:
        why = str(e)
    except Exception as e:                                                      # noqa: BLE001  their file changed shape: the client still gets ours
        why = f"its files could not be read ({type(e).__name__})"
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out, exist_ok=True)
    return f"{ours(job, out)} (our own version: {why})"


# ------------------------------------------------------------------------------------------------ ads
def wear(d: str, color: str) -> None:
    """The ad pages and pictures come in four colors per trade. They take the client's color, so the ads look like his website."""
    pages = sorted(glob.glob(os.path.join(d, "pages", "*.html")))
    if not pages:
        return
    with open(pages[0], encoding="utf-8") as f:
        v = dict(re.findall(r"--(bg|ink|hot|on|soft):(#[0-9a-fA-F]{6})", (re.search(r":root\{[^}]*\}", f.read()) or [""])[0]))
    if len(v) < 5:
        return
    p = K.palette(color)
    if K.contrast(v["bg"], "#ffffff") < 2:                                      # a light look stays light
        new = {"bg": p["soft"], "ink": "#11161c", "hot": p["accent"], "soft": K.mix(color, "#ffffff", 0.72)}
    else:
        dark = p["ink"].lower() != "#ffffff"                                     # a bright color with dark words on it
        new = {"bg": p["fill"], "ink": p["ink"], "hot": "#11161c" if dark else p["soft"], "soft": K.mix(p["fill"], "#ffffff" if dark else "#11161c", 0.35 if dark else 0.22)}
    on = max(("#0A0E14", "#FFFFFF"), key=lambda c: K.contrast(c, new["hot"]))
    swap = {v[k].lower(): new[k] for k in new}
    rx = re.compile("|".join(map(re.escape, swap)), re.I)
    for f in pages + glob.glob(os.path.join(d, "social", "*.svg")):
        with open(f, encoding="utf-8") as fh:
            t = fh.read()
        t = t.replace("--on:" + v["on"], "--on:" + on)
        if f.endswith(".html") and new["bg"] == p["fill"]:                       # below the header the button stands on white: the client's own color there
            t = t.replace("</style>", "main .b,section .b,form .b,.bar .b{background:var(--bg);color:var(--ink)}header .b{background:var(--hot);color:var(--on)}</style>", 1)
        label = re.search(r'<g><rect [^>]*fill="#0A0E14"/><text .*?</g>', t) if f.endswith(".svg") else None      # the word SAMPLE keeps its own black and white
        if f.endswith(".svg"):
            if label:
                t = t.replace(label[0], "@@label@@")
            t = re.sub(r'(<text [^>]*fill=")' + re.escape(v["on"]) + '"', lambda m: m[1] + on + '"', t, flags=re.I)
        t = rx.sub(lambda m: swap[m[0].lower()], t)
        with open(f, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(t.replace("@@label@@", label[0]) if label else t)


def _ads(job, out) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        path, _ = facts(job, tmp)
        # Only their own services, in their own words. From a name alone the builder guesses: a cafe's "Lunch" became an ad for office catering
        slug = lambda x: re.sub(r"^-+|-+$", "", re.sub(r"[^a-z0-9]+", "-", x.lower()))
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"sample": job.sample, "business": job.name, "town": job.town, "state": job.state, "trade": job.trade_text, "phone": job.phone, "email": job.email, "site": job.domain,
                       "own": [{"n": n[:34], "does": l or f"At {job.name[:40]} in {job.town}"} for n, l in job.services[:6]], "services": ["own-" + slug(n[:34]) for n, _ in job.services[:6]]}, f, ensure_ascii=False)
        d = os.path.join(tmp, "ads")
        node("ads/build.mjs", path, d, wait=30)
        wear(d, job.color)
        if job.trade["group"] not in ("home", "outdoor", "auto"):                                      # its general lines are written for repair jobs
            for p in [x for x in glob.glob(os.path.join(d, "**", "*"), recursive=True) if x.endswith((".csv", ".txt", ".html", ".svg"))]:
                with open(p, encoding="utf-8", newline="") as f:
                    s = f.read()
                with open(p, "w", encoding="utf-8", newline="") as f:
                    f.write(s.replace("Tell Us About the Job", "Tell Us What You Want").replace("and say what you see", "and ask"))
        with open(os.path.join(d, "google-ads-editor.csv"), encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        groups = []
        for r in rows:
            heads, desc = [r[f"Headline {i}"] for i in range(1, 16) if r.get(f"Headline {i}")], [r[f"Description {i}"] for i in range(1, 5) if r.get(f"Description {i}")]
            if heads:
                g = r["Ad group"]
                page = os.path.basename((r.get("Final URL") or "").split("?")[0].rstrip("/")) + ".html"
                groups.append({"name": g, "heads": heads, "desc": desc, "page": "pages/" + page if os.path.isfile(os.path.join(d, "pages", page)) else "",
                               "words": list(dict.fromkeys(x["Keyword"] for x in rows if x["Ad group"] == g and x.get("Keyword") and "egative" not in x.get("Criterion type", "")))})
        if not groups:
            raise NotHere("it wrote no ads")
        social = []
        with open(os.path.join(d, "social", "captions.txt"), encoding="utf-8") as f:
            for block in re.split(r"\n\s*\n", f.read().strip()):
                ls = block.strip().splitlines()
                pic = f"social/{ls[0].strip()}-square.svg" if ls else ""
                if len(ls) > 1 and os.path.isfile(os.path.join(d, *pic.split("/"))):
                    social.append({"id": ls[0].strip(), "pic": pic, "text": "\n".join(x for x in ls[1:] if not x.startswith("Link:"))})
        with open(os.path.join(d, "words-to-leave-out.txt"), encoding="utf-8") as f:
            leave = [x.strip("- ").strip() for x in f.read().splitlines() if x.strip() and not x.startswith("#")]
        for p in glob.glob(os.path.join(d, "**", "*"), recursive=True):
            rel = os.path.relpath(p, d)
            if os.path.isfile(p):
                mine = rel.split(os.sep)[0] in ("pages", "social") or rel == "google-ads-editor.csv"
                if rel != "intake.json":
                    # their proposal.html is a plan with an assumed budget: a name of its own, so it is never sent as the real proposal
                    give(p, os.path.join(out if mine else os.path.join(job.you, "ads"), "ads-plan-estimate.html" if rel == "proposal.html" else rel))
    talk.ads(job, out, pack={"groups": groups, "social": social, "leave": leave})
    for g in groups:
        if g["page"]:
            job.more.append((f"Ad page: {g['name']}", "ads", g["page"]))
    job.warnings.append("Ads: the plan in your folder uses an assumed budget and published averages. Put in the client's own numbers before you show it.")
    return f"{len(groups)} search ads, {sum(bool(g['page']) for g in groups)} pages for them, {len(glob.glob(os.path.join(out, 'social', '*.svg')))} pictures, break-even sheet; all paused"


def ads(job, out) -> str:
    return with_ours(job, out, _ads, talk.ads)


# ------------------------------------------------------------------------------------------------ email
def start_email(job):
    """Runs beside the other services. -> a future with (folder, open questions), or None when this trade has no campaigns."""
    if not mail_trade(job) or not shutil.which("node"):
        return None
    tmp = tempfile.mkdtemp(prefix="deliver-mail-")

    def go():
        path, raw = facts(job, tmp)
        raw.update(trade=mail_trade(job), address=job.address_line if job.address else "")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(raw, f, ensure_ascii=False)
        said = json.loads(node("email/cli.mjs", path, os.path.join(tmp, "mail"), wait=60))
        return said["folder"], said.get("open") or []
    pool = cf.ThreadPoolExecutor(1)
    fut = pool.submit(go)
    pool.shutdown(wait=False)
    fut.tmp = tmp
    return fut


def _email(job, out) -> str:
    if not mail_trade(job):
        raise NotHere(f"the campaign maker has no words for {'a' if job.trade_word[:1].lower() not in 'aeiou' else 'an'} {job.trade_word} yet")
    fut = job.mail or start_email(job)
    if not fut:
        raise NotHere("no Node on this machine")
    try:
        d, ask = fut.result(timeout=70)
        with open(os.path.join(d, "schedule.csv"), encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        slug = {}
        for p in sorted(glob.glob(os.path.join(d, "*", "*.html"))):
            slug[os.path.basename(os.path.dirname(p)), os.path.basename(p)[0]] = os.path.relpath(p, d).replace(os.sep, "/")
        flows = []
        for r in rows:
            if not flows or flows[-1]["name"] != r["flow"]:
                flows.append({"name": r["flow"], "who": r["goes to"], "stop": r["stops"], "msgs": []})
            key = r["flow"].split(":")[-1].strip().lower()
            fid = {"quote follow-up": "quote", "win back": "winback", "thank you": "thanks"}.get(key, key)
            flows[-1]["msgs"].append({"day": int(r["day"]), "time": r["time (their time)"], "type": r["type"], "text": r["subject or text"], "page": slug.get((fid, r["step"]), "")})
        if not flows or not os.path.isfile(os.path.join(d, "proof.html")):
            raise NotHere("it wrote no emails")
        for p in glob.glob(os.path.join(d, "**", "*"), recursive=True):
            rel = os.path.relpath(p, d)
            if os.path.isfile(p):
                give(p, os.path.join(job.you, "email", rel) if rel == "START-HERE.txt" else os.path.join(out, "campaigns", rel))
    finally:
        shutil.rmtree(fut.tmp, ignore_errors=True)
    proof = os.path.join(out, "campaigns", "proof.html")
    with open(proof, encoding="utf-8") as f:
        t = f.read()
    with open(proof, "w", encoding="utf-8", newline="\n") as f:                 # its page is 19 px wider than a phone
        f.write(t.replace("</head>", "<style>html,body{overflow-x:clip}</style></head>", 1))
    true = [x.split("?", 1)[1].strip() for x in ask if x.startswith("Ask the client: is this true?")]
    talk.email(job, out, pack={"flows": flows, "ask": true})
    job.more.append(("Every email and text, to approve", "email", "campaigns/proof.html"))
    if true:
        job.warnings.append("Emails say these things about them. Ask first, take out what is not true: " + "; ".join(x.rstrip(".") for x in true) + ".")
    job.warnings += ["Emails and texts: " + (x[6:].strip() if x.startswith("Texts:") else x[0].lower() + x[1:]) + "." for x in ask if not x.startswith("Ask the client")]
    mails = sum(m["type"] == "email" for f in flows for m in f["msgs"])
    return f"{len(flows)} series, {mails} finished emails, {sum(len(f['msgs']) for f in flows) - mails} texts, one page to approve them; nothing sent"


def email(job, out) -> str:
    return with_ours(job, out, _email, talk.email)


# ------------------------------------------------------------------------------------------------ local search
def _seo(job, out) -> str:
    if not shutil.which("node"):
        raise NotHere("no Node on this machine")
    try:
        from agency import seo as engine
    except ImportError:
        raise NotHere("its builder is not here") from None
    with tempfile.TemporaryDirectory() as tmp:
        d = os.path.join(tmp, "seo")
        _, raw = facts(job, tmp)
        try:
            engine.make(raw, d, html=None, agency=job.agency["name"] or "Your Studio")
        except (RuntimeError, OSError, subprocess.SubprocessError) as e:
            raise NotHere("its builder stopped: " + str(e)[:120]) from None
        with open(os.path.join(d, "page-plan.md"), encoding="utf-8") as f:
            plan = f.read()
        with open(os.path.join(d, "searches.csv"), encoding="utf-8-sig", newline="") as f:
            words = [(r["search"], r["page"]) for r in csv.DictReader(f)]
        pages, qa = [], {}
        for m in re.finditer(r"(?ms)^## (.+?) \((/[^)]*)\)( FIRST)?\n(.*?)(?=^## |\Z)", plan):
            get = lambda k, b=m[4]: (re.search(rf"^- {k}: (.+)$", b, re.M) or ["", ""])[1].strip()
            pages.append({"name": m[1], "path": m[2], "first": bool(m[3]), "title": get("Title"), "desc": get("Description")})
            for q, a in re.findall(r"^- Question: (.+?\?) Draft for the client to check: (.+)$", m[4], re.M):
                qa.setdefault(q, a)
        if not pages or not words:
            raise NotHere("it wrote no page plan")
        prof = os.path.join(d, "google-profile.md")
        if os.path.isfile(prof):
            with open(prof, encoding="utf-8") as f:
                m = re.search(r"(?s)\*\*Description,[^\n]*\n\s*```\n(.*?)\n\s*```", f.read())
            job.google_desc = " ".join(m[1].split()) if m else ""              # one description: the Google page shows this one
        give(os.path.join(d, "searches.csv"), os.path.join(out, "searches.csv"))
        give(os.path.join(d, "schema.html"), os.path.join(out, "schema-code.txt"))      # as text: a page of code opens blank in a browser
        for n in ("page-plan.md", "google-profile.md", "robots.txt", "sitemap.xml"):    # the last two describe the plan, not the site we built
            if os.path.isfile(os.path.join(d, n)):
                give(os.path.join(d, n), os.path.join(job.you, "seo", n if n.endswith(".md") else "for-the-planned-pages-" + n))
    web.seo(job, out, pack={"pages": pages, "words": words, "qa": list(qa.items())})
    return f"{len(words)} searches, {len(pages)} pages planned with titles, {len(qa)} answers to check, schema code"


def seo(job, out) -> str:
    return with_ours(job, out, _seo, web.seo)
