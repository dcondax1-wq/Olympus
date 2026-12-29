"""FROM YES TO LIVE, on the computer. Offline, free, nothing is sent, nobody is contacted.

    python -m agency.golive start <draft code> client.json     after a yes to a nightly draft: the client file, in the look and words of that draft, and what to ask them
    python -m agency.golive build client.json              after a yes: every paper + the finished website in the look of their draft, checked on 3 screens,
                                                           and (when nothing is missing) the live version, ready to drag onto the host
    python -m agency.golive change client.json "Saturday 9 to 1. New phone 301 555 0177"        what it understood, with before and after pictures
    python -m agency.golive change client.json "..." --yes      the same, and write it into the client file
    python -m agency.golive photo client.json picture.jpg --place first|second|more             put a photo in (also asks for --yes)
    python -m agency.golive care client.json --month 2027-01    the monthly check: every page opened again, and one page for the client that says what was done
    python -m agency.golive rehearse [--keep DIR]          the dress rehearsal: an invented shop from draft to live to a changed site, every step proved

The client file is what the intake form or the client desk saves. Folder: agency/out/clients/<name>/ (never uploaded). The same engine runs on his phone:
Agency, From yes to live."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import sys
import tempfile
import time
import zipfile

from agency import HERE, OUT_DIR
from agency import deliver as D
from agency.golive import site as G
from agency.makers import shell as S
from agency.makers.job import IntakeError, Job, read

LIVE = "website-live"


def out_of(job, out="") -> str:
    return os.path.abspath(out or os.path.join(OUT_DIR, "clients", job.slug))


def zip_dir(folder: str, path: str) -> str:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in D.files_in(folder):
            z.write(os.path.join(folder, f), f)
    return path


def with_look(raw: dict, look: str = "", seed: int = 0) -> dict:
    """a client who never saw a draft gets the first look of the trade"""
    if G.wants(raw) or raw.get("look"):
        return raw
    from agency.nightly import words as W
    r = G.node("change", {"intake": raw, "text": "", "today": "2026-01-01"})["next"]                       # the same cleaning the phone does
    with open(os.path.join(HERE, "..", "tools", "web_public", "agency", "live", "looks", "words.json"), encoding="utf-8") as f:
        T = json.load(f)["trades"]
    key = next((k for k in T if k == look), "") or trade_key(r["trade"])
    return {**raw, "site": {**(raw.get("site") or {}), "look": W.TRADES[key]["looks"][0], "seed": seed}} if key else raw


def trade_key(trade: str) -> str:
    from agency.nightly import words as W
    t = trade.lower()
    return next((k for s, k in (("dentist", "dental"), ("dental", "dental"), ("barber", "barber"), ("hair", "salon"), ("salon", "salon"), ("restaurant", "restaurant"), ("roof", "roofing"), ("heat", "hvac"), ("cool", "hvac"), ("hvac", "hvac"), ("plumb", "plumbing"), ("electric", "electrical"), ("paint", "painting"), ("landscap", "landscaping"), ("lawn", "landscaping"),
                                ("auto", "auto"), ("mechanic", "auto"), ("remodel", "remodel"), ("contractor", "remodel")) if s in t and k in W.TRADES), "")


def build(path: str, out: str = "", raw=None, today=None, say=print) -> dict:
    raw = with_look(raw or read(path))
    job = Job(raw, path, today=today)
    out = out_of(job, out)
    t0 = time.time()
    rows = D.deliver(job, out)
    you, web = os.path.join(out, D.YOU), os.path.join(out, next(r["folder"] for r in rows if r["id"] == "website"), "site")
    res = {"client": job.name, "out": out, "made": sum(r["state"] == "made" for r in rows), "of": len(rows), "lost": [f"{r['title']}: {r['note']}" for r in rows if r["state"] != "made"], "ask": list(job.warnings), "bad": [], "live": "", "wait": []}
    if G.wants(raw) and os.path.isdir(web):
        c = G.check(web, raw, False, os.path.join(you, "pictures"))
        res.update(bad=c["bad"], pages=c["pages"], seconds=c["seconds"], kb=c["kb"])
        live = os.path.join(you, LIVE)
        for p in (live, live + ".zip"):                                       # an old live version never stays beside newer papers
            shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.path.exists(p) and os.remove(p)
        if job.sample:
            res["wait"] = ["it is a made-up example, so no live version is made"]
        else:
            try:
                G.make(raw, live, os.path.dirname(os.path.abspath(path)) if path else ".", live=True)
                bad = G.check(live, raw, True)["bad"]
                if bad:
                    shutil.rmtree(live)
                    res["bad"] += ["live version: " + b for b in bad]
                else:
                    res["live"] = zip_dir(live, live + ".zip")
            except G.Problem as e:
                shutil.rmtree(live, ignore_errors=True)
                res["wait"] = [str(e)]
    res["took"] = round(time.time() - t0, 1)
    if say:
        say(f"\n{res['client']}: {res['made']} of {res['of']} things made in {res['took']} s. Nothing was sent.")
        if "pages" in res:
            say(f"Website: {res['pages']} pages opened on 3 screens, " + ("no fault found." if not res["bad"] else f"{len(res['bad'])} faults:"))
        for k, h in (("bad", ""), ("lost", "Not made:"), ("wait", "Before it can go live:"), ("ask", "Ask or fix:")):
            if res[k]:
                say(h)
                [say("  - " + x) for x in res[k]]
        if res["live"]:
            say(f"READY TO GO LIVE: {res['live']}")
        say(f"Look at it: {os.path.join(out, 'index.html')}\nYour run sheet: {os.path.join(you, 'run-sheet.html')}")
    return res


def start(code: str, path: str, web="", proven=None, say=print) -> int:
    """a nightly draft -> the client file. Only what the draft already says; everything else stays empty and is asked."""
    from agency.nightly import proof as PR
    from agency.nightly import run as R
    if os.path.exists(path):
        say(f"{path} is already there. Nothing was written over.")
        return 1
    web = web or R.WEB
    with open(os.path.join(web, "nightly", "data.json"), encoding="utf-8") as f:
        it = next((i for i in json.load(f)["items"] if i["code"] == code), None)
    page = os.path.join(web, "f", code, "index.html")
    if not it or not os.path.isfile(page):
        say(f"There is no draft {code}.")
        return 1
    with open(page, encoding="utf-8") as f:
        tel = re.search(r'href="tel:\+1(\d{10})"', f.read())[1]
    p = next((r for r in PR.load(proven) if r["id"] == it["id"]), {})
    trade = {"flood": "plumber", "house": "plumbing and heating" if "plumb" in it["name"].lower() else "heating and cooling", "dash": "auto repair"}.get(it["look"].split("-")[0]) or it["trade"]
    own = {k: p[k] for k in ("hero", "ways", "ways_head", "faq", "last", "makes", "makes_head", "one") if p.get(k)}
    raw = {"name": it["name"], "trade": trade, "phone": f"({tel[:3]}) {tel[3:6]}-{tel[6:]}", "email": "", "address": "", "town": it["town"], "state": "MD", "zip": "", "domain": "", "hours": p.get("hours") or "", "services": p.get("services") or [],
           "areas": [it["town"]], "about": "", "photos": [], "package": "starter", "site": {"look": it["look"], "draft": code, **own, "license": "", "prices": [], "promises_ok": False}}
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(raw, f, indent=1, ensure_ascii=False)
        f.write("\n")
    say(f"Client file: {path}\nAsk them:\n  - the email for messages, the street address, the web address\n  - are the hours and the services right, and which towns do they serve\n  - do they agree with every promise on the page (then set promises_ok to true): " + "; ".join(x[0] for x in own.get("ways") or [])
        + "\n  - only if they want them on the page: prices, a license number, photos, reviews word for word\nThen: python -m agency.golive build " + path)
    return 0


def log_file(path: str) -> str:
    return os.path.splitext(os.path.abspath(path))[0] + ".changes.json"


def changes(path: str) -> list:
    try:
        with open(log_file(path), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def save(path: str, raw: dict, done: list, said: str) -> None:
    """the client file, the old one kept beside it, and one line in the list of changes (the monthly page reads it)"""
    shutil.copyfile(path, path + ".before")
    with open(path + ".new", "w", encoding="utf-8") as f:
        json.dump(raw, f, indent=1, ensure_ascii=False)
        f.write("\n")
    os.replace(path + ".new", path)
    log = changes(path) + [{"d": dt.date.today().isoformat(), "said": said, "did": [f"{x['what']}: {x['to']}" for x in done]}]
    with open(log_file(path), "w", encoding="utf-8") as f:
        json.dump(log, f, indent=1, ensure_ascii=False)


def pair(raw_a: dict, raw_b: dict, folder: str, out: str) -> dict:
    """before and after, both really built and opened; pictures in `out`"""
    shutil.rmtree(out, ignore_errors=True)
    bad = {}
    for n, raw in (("before", raw_a), ("after", raw_b)):
        G.make(raw, os.path.join(out, n), folder)
        bad[n] = G.check(os.path.join(out, n), raw, False, os.path.join(out, n + "-pictures"))["bad"]
    return bad


def change(path: str, text: str, yes=False, out="", today="", say=print) -> dict:
    raw = with_look(read(path))
    r = G.node("change", {"intake": raw, "text": text, "today": today or dt.date.today().isoformat()})
    new = {**raw, **{k: v for k, v in r["next"].items() if k not in ("photos", "logo")}}                     # photos stay as they are in his file
    if "site" not in r["next"]:
        new.pop("site", None)
    r["new"] = new
    for d in r["done"]:
        say(f"  {d['what']}\n     was:  {d['from']}\n     now:  {d['to']}" + (f"\n     note: {d['note']}" if d["note"] else ""))
    for n in r["need"]:
        say(f"  {n['what']}: send the picture itself, then: python -m agency.golive photo {os.path.basename(path)} <picture> --place {n.get('place') or 'more'} --yes")
    for x in r["left"]:
        say(f"  Not understood, do this one by hand: {x}")
    if not r["done"]:
        return r
    shots = out or os.path.join(out_of(Job(raw, path)), D.YOU, "change")
    r["bad"] = pair(raw, new, os.path.dirname(os.path.abspath(path)), shots)["after"]
    say(f"  Pictures: {shots}/before-pictures and after-pictures. " + ("The changed site has no fault." if not r["bad"] else "FAULTS: " + "; ".join(r["bad"][:4])))
    if yes and not r["bad"]:
        save(path, new, r["done"], text)
        say("  Written into the client file. Now: python -m agency.golive build " + os.path.basename(path))
    elif yes:
        say("  NOT written: the changed site has faults.")
    else:
        say("  Nothing is changed yet. Add --yes when it is right.")
    return r


def photo(path: str, pic: str, place: str, yes=False, say=print) -> int:
    raw = with_look(read(path))
    folder = os.path.dirname(os.path.abspath(path))
    if not os.path.isfile(pic):
        say(f"There is no picture {pic}.")
        return 2
    name = f"{os.path.splitext(os.path.basename(path))[0]}-{'photo' if place != 'logo' else 'logo'}-{int(time.time())}{os.path.splitext(pic)[1].lower()}"
    shutil.copyfile(pic, os.path.join(folder, name))
    new = {**raw, "logo": name} if place == "logo" else {**raw, "photos": [p for p in raw.get("photos") or [] if place == "more" or not (isinstance(p, dict) and p.get("place") == place)] + [{"src": name, "place": "" if place == "more" else place}]}
    shots = os.path.join(out_of(Job(raw, path)), D.YOU, "change")
    bad = pair(raw, new, folder, shots)["after"]
    say(f"Before and after: {shots}. " + ("No fault." if not bad else "FAULTS: " + "; ".join(bad[:4])))
    if yes and not bad:
        save(path, new, [{"what": "New picture" if place != "logo" else "New logo", "to": {"first": "at the top", "second": "lower on the first page"}.get(place, "on the site")}], "photo")
        say("Written into the client file.")
        return 0
    os.remove(os.path.join(folder, name))
    return 1 if bad else 0


def care(path: str, month: str, out="", say=print) -> dict:
    """the month's check, really done now: build, open every page, and one page for the client with what was done. Numbers stay his to type: we do not have them."""
    raw = with_look(read(path))
    job = Job(raw, path)
    you = os.path.join(out_of(job, out), D.YOU, "care")
    with tempfile.TemporaryDirectory() as t:
        live, why = not job.sample, ""
        try:
            G.make(raw, t + "/s", os.path.dirname(os.path.abspath(path)), live=live)
        except G.Problem as e:
            live, why = False, str(e)
            G.make(raw, t + "/s", os.path.dirname(os.path.abspath(path)))
        c = G.check(t + "/s", raw, live)
    did = [x for r in changes(path) if r["d"].startswith(month) for x in r["did"]]
    name = f"{dt.date.fromisoformat(month + '-01'):%B %Y}"
    body = (S.sec("Checked", S.ul([f"A fresh copy of your website, all {c['pages']} pages, opened on a phone, a tablet and a computer." + ("" if c["bad"] else " Nothing was broken."), "Every link inside the site and every call button checked.", f"The files behind the first page: {c['kb']} KB, light for a phone."]))
            + S.sec("Changed for you", S.ul(did) if did else "<p>You asked for no changes this month.</p>")
            + S.sec("Your numbers", '<p>Calls, messages and map views are on your monthly report.</p>')
            + S.sec("Next month", "<p>Anything new? A job you are proud of, other hours, a holiday. One message is enough.</p>"))
    os.makedirs(you, exist_ok=True)
    f = os.path.join(you, f"care-{month}.html")
    if c["bad"]:
        say(f"{len(c['bad'])} faults. Fix these first, no page was made for the client:")
        [say("  - " + b) for b in c["bad"]]
    else:
        S.put(you, f"care-{month}.html", S.page(job, "Monthly care", body, h1=f"{name}: your website is fine", lede="What we checked and what we changed.", home=""))
        say(f"{c['pages']} pages checked, {len(did)} changes this month. Page for the client: {f}" + (f"\nNot live yet: {why}" if why else ""))
    return {"bad": c["bad"], "file": f if not c["bad"] else "", "changes": len(did), "pages": c["pages"]}


# ------------------------------------------------------------------------------------------------ the dress rehearsal
INVENTED = {"_note": "INVENTED for the dress rehearsal. No real business, person, phone or address.", "sample": True, "name": "Copper Lantern Plumbing", "trade": "plumber", "phone": "(301) 555-0119", "town": "Frederick", "state": "MD",
            "services": [["Leaks and pipes", "Under the sink, behind the wall, in the basement"], ["Drains", "Slow, smelly or fully blocked"], ["Water heaters", "Repair, or a new one in the right size"]], "areas": [], "package": "starter",
            "site": {"look": "asks", "seed": 0}}
ANSWERS = {"email": "office@example.com", "address": "14 Example Lane", "zip": "21701", "domain": "copperlantern.example.com", "hours": "Mo-Fr 07:30-17:00; Sa 08:00-12:00; Su off", "areas": ["Frederick", "Walkersville", "Middletown"],
           "tagline": "We answer the phone and tell you the price first", "about": "Two plumbers and one van. We fix leaks, drains and water heaters in and around Frederick.", "goals": "more calls"}
ASK = "Hi! Can you change our Saturday hours to 9-1 and add Thurmont to the towns? We are closed January 18. Drain cleaning starts at $120. Also swap the big photo at the top. And make it feel warmer. Thanks!"


def rehearse(keep="", say=print) -> dict:
    steps, t0 = [], time.time()
    d = os.path.abspath(keep or tempfile.mkdtemp(prefix="rehearsal-"))
    os.makedirs(d, exist_ok=True)
    quiet = lambda *a: None  # noqa: E731

    def step(name, ok, note):
        steps.append({"step": name, "ok": bool(ok), "note": note})
        say(f"  {'OK  ' if ok else 'FAIL'} {name}: {note}")
    from PIL import Image

    from agency.nightly import looks as LK
    b = {"name": INVENTED["name"], "trade": "plumbing", "town": "Frederick", "state": "MD", "phone10": "3015550119", "phone": "(301) 555-0119", "week": None, "towns": ["Walkersville"], "seed": 0}
    page = LK.page(b, "asks")
    step("1. The draft they saw", INVENTED["name"] in page and "noindex" in page, "one page in the look called asks")
    f = os.path.join(d, "client.json")
    write = lambda x: open(f, "w", encoding="utf-8").write(json.dumps(x, indent=1))  # noqa: E731
    write(INVENTED)
    r = build(f, os.path.join(d, "day-0"), say=quiet)
    root = LK.asks(b, LK.W.TRADES["plumbing"], 0)[0].split(":root{", 1)[1].split("}", 1)[0]
    with open(os.path.join(d, "day-0", "02-website", "site", "index.html"), encoding="utf-8") as fh:
        same = root in fh.read()
    step("2. They say yes", same and r["made"] == r["of"] and not r["bad"], f"{r['made']} of {r['of']} things made in {r['took']} s from the draft alone, the site wears the draft's own colours and letters")
    raw = {**INVENTED, **ANSWERS}
    write(raw)
    r = build(f, os.path.join(d, "site"), say=quiet)
    step("3. The form comes back", r["made"] == r["of"] and not r["bad"], f"{r['made']} of {r['of']} things and a {r.get('pages')}-page site, {len(r['bad'])} faults, {r['took']} s")
    you = os.path.join(d, "site", D.YOU)
    have = [x for x in ("invoice-deposit-draft.html", "invoice-launch-draft.html", "run-sheet.html") if os.path.isfile(os.path.join(you, x))]
    step("4. The papers", len(have) == 3 and os.path.isfile(os.path.join(d, "site", "01-proposal", "proposal.html")), "proposal, agreement, both invoices as drafts, run sheet; prices from the price book")
    try:
        G.make(raw, os.path.join(d, "no"), d, live=True)
        no = False
    except G.Problem:
        no = True
    step("5. A made-up shop cannot go live", no, "the live version was refused, as it must be")
    c = change(f, ASK, yes=True, out=os.path.join(d, "change"), today="2026-12-27", say=quiet)
    with open(f, encoding="utf-8") as fh:
        now = json.load(fh)
    ok = "Sa 09:00-13:00" in now["hours"] and "Thurmont" in now["areas"] and now["site"].get("notice_until") == "2027-01-18" and "$120" in str(now["services"]) and len(c["need"]) == 1 and len(c["left"]) == 1 and not c["bad"]
    step("6. They ask for changes", ok, f"{len(c['done'])} done by itself, {len(c['need'])} waits for the picture, {len(c['left'])} handed back: \"{(c['left'] or [''])[0]}\"")
    pic = os.path.join(d, "van.jpg")
    im = Image.new("RGB", (1200, 800), "#7c5a3a")
    im.paste("#d8c3a5", (0, 520, 1200, 800))
    im.save(pic, quality=80)
    ph = photo(f, pic, "first", yes=True, say=quiet)
    step("7. A new picture at the top", ph == 0, "built, compared and checked again")
    true = {k: v for k, v in read(f).items() if k not in ("sample", "_note")}                                  # only here and only inside this folder: proves the live build
    true["domain"] = "copperlantern.test"
    lv = os.path.join(d, "live-proof")
    G.make(true, lv, d, live=True)
    bad = G.check(lv, true, True)["bad"]
    with open(os.path.join(lv, "contact.html"), encoding="utf-8") as fh:
        form = 'data-netlify="true"' in fh.read()
    step("8. The live version", not bad and form and os.path.isfile(os.path.join(lv, "sitemap.xml")), "no draft line, open to search, the form is on" if not bad else "; ".join(bad[:3]))
    shutil.rmtree(lv)
    m = care(f, dt.date.today().isoformat()[:7], os.path.join(d, "site"), say=quiet)
    step("9. The monthly care page", m["file"] and m["changes"] >= 4, f"{m['pages']} pages checked, {m['changes']} changes listed by itself")
    ok = all(s["ok"] for s in steps)
    say(f"\n{sum(s['ok'] for s in steps)} of {len(steps)} steps work, {time.time() - t0:.0f} seconds in all. Nothing was sent." + (f" Folder: {d}" if keep else ""))
    if not keep:
        shutil.rmtree(d, ignore_errors=True)
    return {"ok": ok, "steps": steps, "seconds": round(time.time() - t0)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m agency.golive", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("start", "build", "change", "photo", "care", "rehearse"))
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--out", default="")
    ap.add_argument("--place", default="more", choices=("first", "second", "more", "logo"))
    ap.add_argument("--month", default=dt.date.today().isoformat()[:7])
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--keep", default="")
    a = ap.parse_args(argv)
    need = {"start": 2, "build": 1, "change": 2, "photo": 2, "care": 1, "rehearse": 0}[a.what]
    if len(a.rest) < need:
        ap.error("the client file is missing" if not a.rest else "say what to change")
    try:
        if a.what == "start":
            return start(a.rest[0], a.rest[1])
        if a.what == "build":
            r = build(a.rest[0], a.out)
            return 1 if r["bad"] or r["lost"] else 0
        if a.what == "change":
            r = change(a.rest[0], " ".join(a.rest[1:]), a.yes)
            return 1 if r.get("bad") or not r["done"] else 0
        if a.what == "photo":
            return photo(a.rest[0], a.rest[1], a.place, a.yes)
        if a.what == "care":
            return 1 if care(a.rest[0], a.month, a.out)["bad"] else 0
        return 0 if rehearse(a.keep)["ok"] else 1
    except IntakeError as e:
        print("Fix this first:\n" + "\n".join("  - " + p for p in e.problems))
        return 2
    except G.Problem as e:
        print(f"Stopped: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
