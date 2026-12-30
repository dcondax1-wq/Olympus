"""ONE INTAKE FILE IN, EVERY DELIVERABLE OUT (lane a-ops, 2026-12-26). Free, offline, nothing is sent.

    python -m agency.deliver client.json --out DIR      check the file, make one numbered folder per service + index.html for the client
    python -m agency.deliver --new client.json          write an empty intake file to fill in
    python -m agency.deliver client.json --check        only check the file: every problem in plain words
    python -m agency.deliver client.json --only website,reviews     make these again, keep the rest
    python -m agency.deliver --list                     the 12 services        --docs   rewrite docs/agency/OPERATIONS.md

DIR (default agency/out/clients/<name>, never uploaded):
    index.html                       the client's page: opens everything, works without internet
    01-proposal/ ... 12-portal/      one folder per service (the list: agency/makers/registry.py)
    for-you-not-for-the-client/      your run sheet, the first invoice as a draft, follow-ups, notes, and one zip that holds only the client's part
Making it again first moves the old version into for-you-not-for-the-client/older/, so nothing you changed is lost.
Exit code: 0 = all made, 1 = something could not be made (the table says what and why), 2 = the intake file needs a fix.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
import zipfile

from agency import OUT_DIR, ROOT
from agency.golive import site as G
from agency.makers import CannotMake, papers
from agency.makers import registry as R
from agency.makers import shell as S
from agency.makers.job import IntakeError, Job, check, read
try:
    import engine  # noqa: E402,F401  (engine/__init__ installs engine.nowindow: git never opens a console on the PC)
except ImportError:
    pass

E, H_ = S.esc, S.H_
YOU = "for-you-not-for-the-client"
DOCS = os.path.join(ROOT, "docs", "agency", "OPERATIONS.md")
BLANK = {"name": "", "trade": "", "phone": "", "email": "", "address": "", "town": "", "state": "MD", "zip": "", "domain": "", "hours": "Mo-Fr 08:00-17:00; Sa off; Su off", "tagline": "", "about": "",
         "services": [["", ""], ["", ""], ["", ""]], "areas": [], "package": "starter", "goals": "", "logo": "", "photos": [], "owner_name": "", "google_review_url": ""}


def folder_name(i: int, sid: str) -> str:
    return f"{i:02d}-{sid}"


def files_in(folder: str) -> list:
    return sorted(os.path.relpath(os.path.join(d, f), folder).replace(os.sep, "/") for d, _, fs in os.walk(folder) for f in fs)


def main_page(folder: str) -> str:
    """The page to open first: index.html, else the first page at the top, else the shallowest one."""
    pages = [f for f in files_in(folder) if f.endswith(".html") and os.path.basename(f) not in ("404.html", "thanks.html")]
    first = ("proposal.html", "index.html", "progress.html", "brand-kit.html")
    return min(pages, key=lambda f: (f.count("/"), next((i for i, x in enumerate(first) if f.endswith(x)), 9), f)) if pages else ""


def take_colors(job: Job, folder: str) -> None:
    """The website decides the client's color and mark (its favicon), unless the intake names a color: then that color went into the website."""
    f = next((x for x in files_in(folder) if os.path.basename(x) == "favicon.svg"), None) if os.path.isdir(folder) else None
    if not f:
        return
    with open(os.path.join(folder, f), encoding="utf-8") as fh:
        svg = fh.read()
    m = re.search(r'<rect[^>]*fill="(#[0-9a-fA-F]{6})"', svg)
    if m and not re.search(r"<script|\son\w+=", svg):
        job.color, job.mark_svg = m.group(1), svg


def intake_for(job: Job, to: str, whole: bool = False) -> str:
    """The same intake with the one color under every name another tool reads, and full paths for the pictures."""
    raw = dict(job.raw)
    if job.own_color or job.mark_svg:
        raw.update(brand_color=job.color, color=job.color)
    raw["pay"] = {"none": "none", "once": "once"}.get(job.pay, "")
    rows = [r for r in raw.get("services") or [] if r]                               # each row as the client gave it, longer text and price too
    rows = [{**r, "title": r.get("title") or r.get("name") or "", "line": r.get("line") or r.get("what") or ""} if isinstance(r, dict) else r for r in rows]
    if not whole:                                                                   # the website reads {..} rows; the other tools want lists
        rows = [[str(r.get(k) or "") for k in ("title", "line", "details", "price")] if isinstance(r, dict) else r for r in rows]
    raw["services"] = rows
    def beside(p, name):                                                            # the other tools only take pictures that lie next to the file
        src = job.file(p) if p and not str(p).startswith("data:") else ""
        if not src or not os.path.isfile(src):
            return p
        name += os.path.splitext(src)[1].lower()
        shutil.copyfile(src, os.path.join(to, name))
        return name
    if raw.get("logo"):
        raw["logo"] = beside(raw["logo"], "logo")
    raw["photos"] = [{**p, "src": beside(p.get("src"), f"photo-{i}")} if isinstance(p, dict) else beside(p, f"photo-{i}") for i, p in enumerate(raw.get("photos") or [], 1)]
    path = os.path.join(to, "intake.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False)
    return path


def run_module(name: str, job: Job, out: str) -> str:
    """The other tool's own command. Returns '' when it worked, else why not, in one line."""
    try:
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run([sys.executable, "-X", "utf8", "-m", f"agency.{name}", "--intake", intake_for(job, tmp, whole=name == "build_site"), "--out", out], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    except (OSError, subprocess.TimeoutExpired) as e:
        return type(e).__name__
    if r.returncode or not main_page(out):
        return (((r.stderr or r.stdout).strip().splitlines() or ["it made no page"])[-1])[:140]
    return ""


def owner_only(folder: str, you: str, sid: str) -> int:
    """Move what another tool wrote for the owner out of the client's folder."""
    n = 0
    for f in files_in(folder):
        b = os.path.basename(f).lower()
        if b in R.OWNER_FILES or b.endswith(".zip") or (b.endswith((".txt", ".md", ".json")) and any(w in b for w in R.OWNER_WORDS)):
            to = os.path.join(you, sid)
            os.makedirs(to, exist_ok=True)
            shutil.move(os.path.join(folder, f), os.path.join(to, os.path.basename(f)))
            n += 1
    return n


def make_one(job: Job, svc: dict, folder: str, you: str) -> dict:
    """-> {state: made | not made, note, by}. A broken maker never stops the other eleven."""
    name, own = R.MAKERS[svc["id"]]
    res = {"state": "made", "note": "", "by": "agency.deliver"}
    why = ""
    if svc["id"] == "website" and G.wants(job.raw):                             # they said yes to a draft: that very look, finished
        try:
            g = G.make(job.raw, os.path.join(folder, "site"), os.path.dirname(os.path.abspath(job.path)) if job.path else ".", today=job.today.isoformat())
            job.warnings += g["notes"]
            res.update(by="agency.golive", note=f"the look of their draft ({g['look']}), {len(g['pages'])} pages" + (f"; still missing: {', '.join(g['missing'])}" if g["missing"] else ""))
            return res
        except G.Problem as e:
            shutil.rmtree(folder, ignore_errors=True)
            if "-" in str(job.raw["site"]["look"]):                         # a flagship draft: never quietly another site
                return {**res, "state": "not made", "by": "agency.golive", "note": str(e)}
            job.warnings.append(f"The website has another look than the draft they saw: {e}.")
    if R.module_ready(name) and job.path:
        os.makedirs(folder, exist_ok=True)
        why = run_module(name, job, folder)
        if not why:
            owner_only(folder, you, svc["id"])
            res.update(by=f"agency.{name}", note=f"made by agency.{name}, {len(files_in(folder))} files")
            return res
        shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder, exist_ok=True)
    job.more = []
    try:
        res["note"] = own(job, folder) or ""
        res["more"] = job.more
    except CannotMake as e:
        res.update(state="not made", note=str(e))
    except Exception as e:                                                    # noqa: BLE001  a bug in one service is shown, not hidden, and the rest is still made
        res.update(state="not made", note=f"stopped by a fault in our tool ({type(e).__name__}: {str(e)[:90]})")
    if res["state"] == "not made":
        shutil.rmtree(folder, ignore_errors=True)
    if why:
        res["note"] += f" (agency.{name} failed: {why}; this is the simple version)"
    return res


# ------------------------------------------------------------------------------------------------ the client's page
INDEX_CSS = """
.hero{display:grid;gap:32px 64px;align-items:end;padding:40px 0 56px}.hero h1{margin:0 0 16px;max-width:12ch;font-size:clamp(2.75rem,1.6rem + 5vw,5.25rem)}.hero h1.long{font-size:clamp(2.125rem,1.4rem + 3vw,3.5rem);max-width:16ch}.hero .lede{margin-bottom:24px}
.ph{position:relative;width:292px;height:440px;overflow:hidden;border-radius:36px 36px 0 0;border:8px solid #0d1524;border-bottom:0;background:#fff;margin:0 auto -56px;display:block}
[data-theme=dark] .ph{border-color:#2f3a50}.ph iframe{position:absolute;inset:0 auto auto 0;width:390px;height:620px;border:0;transform:scale(.7077);transform-origin:0 0;pointer-events:none}
.ph:focus-visible{outline-offset:4px}
@media(min-width:820px){.hero{grid-template-columns:minmax(0,1fr) 340px;padding-top:64px}.ph{width:340px;height:520px}.ph iframe{width:390px;height:640px;transform:scale(.831)}}
.deep a{display:flex;align-items:center;min-height:56px;padding:12px 0;border-top:1px solid var(--line);font-weight:600}.deep a:first-child{border-top:0}
.sv{list-style:none;margin:0;padding:0;counter-reset:s}.sv li{border-top:1px solid var(--line)}
.sv a,.sv .no{display:grid;grid-template-columns:56px minmax(0,1fr);gap:0 8px;padding:20px 0;text-decoration:none;color:inherit;align-items:start}
.sv .i{font:700 1.75rem/1.1 var(--dis);letter-spacing:-.03em;font-variant-numeric:tabular-nums;color:var(--soft)}
.sv b{display:block;font:700 1.375rem/1.2 var(--dis);letter-spacing:-.02em;margin-bottom:4px}.sv a:hover b{text-decoration:underline;text-underline-offset:4px;text-decoration-thickness:2px}
.sv span.t{display:block;color:var(--soft);max-width:52ch}.sv .in{grid-column:2;font-size:.9375rem;margin-top:8px;font-weight:600}.sv .in.x{color:var(--soft);font-weight:400}
@media(min-width:820px){.sv a,.sv .no{grid-template-columns:96px minmax(0,1fr) 190px;padding:24px 0}.sv .in{grid-column:3;margin:4px 0 0;text-align:right}.sv .i{font-size:2.25rem}.sv b{font-size:1.625rem}}
@media print{.ph{display:none}}
"""


def index_page(job: Job, rows: list, out: str) -> None:
    site = next((r for r in rows if r["id"] == "website" and r["state"] == "made" and r["page"]), None)
    made = [r for r in rows if r["state"] == "made"]
    inside = [r for r in made if job.package["id"] in r["in"]]
    phone = f'<a class="ph np" href="{E(site["page"])}" aria-label="Open the new website"><iframe src="{E(site["page"])}" title="" tabindex="-1" aria-hidden="true" loading="lazy"></iframe></a>' if site else ""
    btn = f'<a class="btn p" href="{E(site["page"])}">Open your website</a>' if site else ""
    prop = next((r for r in made if r["id"] == "proposal"), None)
    btn += f'<a class="btn" href="{E(prop["page"])}">Read the proposal</a>' if prop else ""
    li = ""
    for r in rows:
        tag = '<span class="in">In your package</span>' if job.package["id"] in r["in"] else '<span class="in x">Extra, not in the price</span>'
        inner = f'<span class="i">{r["n"]}</span><span><b>{E(r["title"])}</b><span class="t">{E(r["line"])}</span></span>'
        li += f'<li><a href="{E(r["page"])}">{inner}{tag}</a></li>' if r["state"] == "made" and r["page"] else f'<li><div class="no">{inner}<span class="in x">Not ready yet</span></div></li>'
    body = (f'''<div class="hero"><div><h1{' class="long"' if len(job.name) > 32 else ''}>{E(job.name)}, ready to open.</h1><p class="lede">{len(made)} things made for you. {len(inside)} belong to the {E(job.package["name"])}. The rest shows what else we can do.</p><div class="btns np">{btn}</div></div>{phone}</div>'''
            f'<section style="padding:0"><ol class="sv">{li}</ol></section>'
            + (S.sec("Look closer", '<div class="deep">' + "".join(f'<a href="{E(r["folder"])}/{E(m[2])}">{E(m[0])}</a>' for r in made for m in r["more"]) + "</div>") if any(r["more"] for r in made) else "")
            + S.sec("What we need from you", S.ul(x for x, ok in (("Your logo. A photo of your sign or van is fine.", job.raw.get("logo")), ("5 to 10 photos of real work.", job.raw.get("photos")), ("The link customers use to leave a Google review.", job.review_url), ("Anything on these pages that is wrong. You know your business, we don't.", False)) if not ok)))
    S.put(out, "index.html", S.page(job, "Your work", body, label="Everything we made", home="", css=INDEX_CSS))


# ------------------------------------------------------------------------------------------------ the owner's run sheet
def hm(m: int) -> str:
    return f"{m} min" if m < 60 else f"{m // 60} h {m % 60} min" if m % 60 else f"{m // 60} h"


def run_sheet(job: Job, rows: list, you: str) -> None:
    svc = {s["id"]: s for s in R.load_services()}
    inside = [r for r in rows if job.package["id"] in r["in"]]
    first, monthly = sum(svc[r["id"]]["first"] for r in inside), sum(svc[r["id"]]["monthly"] for r in inside)
    lost = [r for r in rows if r["state"] != "made"]
    body = ""
    if job.warnings or lost:
        body += S.sec("Fix or ask", S.checks([f"{r['title']} was not made: {r['note']}" for r in lost] + job.warnings, "w"), f"{len(job.warnings) + len(lost)} open points")
    for r in rows:
        s = svc[r["id"]]
        paid = job.package["id"] in r["in"]
        steps = "".join(f'<label class="ck"><input type="checkbox" data-s="{r["id"]}.{i}"><span>{E(x["t"])} <span class="soft num">{x["min"]} min{(", each " + x["every"]) if x.get("every") else ""}{", " + {"client": "they do it", "tool": "the tool does it"}[x["who"]] if x["who"] != "you" else ""}</span></span></label>' for i, x in enumerate(s["steps"]))
        inner = (f'<p>{E(r["note"][:1].upper() + r["note"][1:])}. ' + (f'<a href="../{E(r["page"])}">Open it</a></p>' if r["page"] else "</p>") + steps
                 + f'<h3>Before the client sees it</h3>{S.ul(s["gate"])}')
        body += (S.sec(f"{r['n']}. {r['title']}", inner, f"First time {hm(s['first'])}" + (f", then {hm(s['monthly'])} a month" if s["monthly"] else "")) if paid
                 else f'<details><summary><b>{r["n"]}. {E(r["title"])}</b> <span class="soft">extra, only if they buy it: {hm(s["first"])}' + (f" + {hm(s['monthly'])} a month" if s["monthly"] else "") + f'</span></summary><div style="padding:8px 0 24px">{inner}</div></details>')
    body += S.sec("Going live", S.checks(papers.go_live(job), "g"), "Free hosting, about 30 minutes.")
    css = "details{border-top:1px solid var(--line)}summary{min-height:56px;padding:16px 0;cursor:pointer}summary b{font:700 1.25rem/1.3 var(--dis)}"
    S.put(you, "run-sheet.html", S.page(job, "Run sheet", body, h1="Your run sheet", lede=f"{job.name}, {job.package['name']}. About {hm(first)} of work to launch, then {hm(monthly)} a month. These times are estimates.", label="For you, not for the client", css=css,
                                       foot="For you only. This folder is not in the client's zip."))
    papers.invoice(job, you)
    papers.invoice_launch(job, you)


def client_zip(job: Job, out: str, you: str) -> str:
    path = os.path.join(you, f"{job.slug}-for-the-client.zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files_in(out):
            if not f.startswith(YOU + "/"):
                z.write(os.path.join(out, f), f"{job.slug}/{f}")
    return path


def fonts(out: str) -> None:
    if S.HAS_FONTS:
        os.makedirs(os.path.join(out, "fonts"), exist_ok=True)
        for f in ("bricolage.woff2", "instrument.woff2", "OFL.txt"):
            if os.path.isfile(os.path.join(S.FONTS, f)):
                shutil.copyfile(os.path.join(S.FONTS, f), os.path.join(out, "fonts", f))


def safe_place(out: str, job: Job) -> None:
    """This repository is public: a real client's folder may only sit in a place git ignores."""
    ab = os.path.realpath(out)
    if job.sample or not (ab + os.sep).startswith(os.path.realpath(ROOT) + os.sep):
        return
    r = subprocess.run(["git", "-C", ROOT, "check-ignore", "-q", os.path.join(ab, "x")], capture_output=True) if shutil.which("git") else None
    if r is None or r.returncode == 1:
        raise IntakeError([f"{out} is inside the public project, so a real client's details could be uploaded. Leave --out away, or use a folder outside the project."])


def deliver(job: Job, out: str, only=None) -> list:
    out = os.path.abspath(out)
    you = os.path.join(out, YOU)
    safe_place(out, job)
    services = R.load_services()
    state_file = os.path.join(you, "deliver.json")
    before = {}
    if os.path.isfile(state_file):
        with open(state_file, encoding="utf-8") as f:
            before = {r["id"]: r for r in json.load(f).get("services", [])}
        old = os.path.join(you, "older", time.strftime("%Y-%m-%d-%H%M%S"))
        for i, s in enumerate(services, 1):
            p = os.path.join(out, folder_name(i, s["id"]))
            if os.path.isdir(p) and (not only or s["id"] in only):
                os.makedirs(old, exist_ok=True)
                shutil.move(p, os.path.join(old, os.path.basename(p)))
    elif os.path.isdir(out) and any(os.path.exists(os.path.join(out, x)) for x in ["index.html", YOU] + [folder_name(i, s["id"]) for i, s in enumerate(services, 1)]):
        raise IntakeError([f"{out} already holds other files with the same names. Choose an empty folder."])
    os.makedirs(you, exist_ok=True)
    fonts(out)
    job.you = you
    done, place = {}, {s["id"]: folder_name(i, s["id"]) for i, s in enumerate(services, 1)}
    for s in sorted(services, key=lambda s: (s["id"] != "website", s["id"] == "email")):                 # the website first: it sets the color and the mark for the rest
        sid, fo = s["id"], os.path.join(out, place[s["id"]])
        if only and sid not in only:
            done[sid] = before.get(sid) or {"state": "not made", "note": "not asked for this time", "by": ""}
        else:
            done[sid] = make_one(job, s, fo, you)
        if sid == "website" and done[sid]["state"] == "made":
            take_colors(job, fo)
        if sid == "website" and (not only or "email" in only):
            job.mail = R.specialists.start_email(job)                                 # the slow one runs beside the rest
    rows = []
    for i, s in enumerate(services, 1):
        fo, r = place[s["id"]], done[s["id"]]
        page = main_page(os.path.join(out, fo)) if r["state"] == "made" else ""
        rows.append({"n": i, "id": s["id"], "title": s["title"], "line": s["line"], "in": s["in"], "state": r["state"], "note": r["note"], "by": r.get("by", ""), "more": [m for m in r.get("more") or [] if os.path.isfile(os.path.join(out, fo, *m[2].split("/")))], "folder": fo, "page": f"{fo}/{page}" if page else "",
                     "files": len(files_in(os.path.join(out, fo))) if r["state"] == "made" else 0})
    index_page(job, rows, out)
    run_sheet(job, rows, you)
    S.put(you, "intake.json", json.dumps(job.raw, indent=1, ensure_ascii=False) + "\n")
    S.put(you, "deliver.json", json.dumps({"v": 1, "client": job.name, "package": job.package["id"], "made": f"{dt.datetime.now():%Y-%m-%d %H:%M}", "services": rows, "open": job.warnings}, indent=1, ensure_ascii=False) + "\n")
    client_zip(job, out, you)
    return rows


# ------------------------------------------------------------------------------------------------ the short table, the docs, the command
def show(job: Job, rows: list, out: str, secs: float) -> None:
    w = 27
    print(f"\n{job.name}, {job.town} {job.state}: {job.package['name']}\n")
    for r in rows:
        head = f" {r['n']:>2}  {r['title']:<{w}}  {'OK      ' if r['state'] == 'made' else 'NOT MADE'}  "
        lines = textwrap.wrap(r["note"], 74) or [""]
        print(head + lines[0])
        for x in lines[1:]:
            print(" " * len(head) + x)
    n = sum(r["state"] == "made" for r in rows)
    print(f"\n{n} of {len(rows)} made in {secs:.1f} seconds. Nothing was sent.")
    if job.warnings:
        print("\nAsk or fix:")
        for x in job.warnings:
            print("  - " + "\n    ".join(textwrap.wrap(x, 96)))
    print(f"\nFor the client: {os.path.join(out, 'index.html')}\nFor you:        {os.path.join(out, YOU, 'run-sheet.html')}")


def docs() -> str:
    d = R.load_services()
    pk = {"starter": "Starter", "callengine": "Call engine", "signature3d": "3D Signature"}
    t = ["# The agency, run like a machine", "", "Written by `python -m agency.deliver --docs` from `tools/web_public/agency/ops/services.json`: change it there, never here. Times are estimates until real jobs replace them. Prices: `agency/pricebook.json`.", "",
         "**A new client in 3 steps**", "", "1. `python -m agency.deliver --new client.json`, fill it in (or save the file the intake form makes).", "2. `python -m agency.deliver client.json`", "3. Open the run sheet it names, tick from the top. The zip in that folder is the client's part.", "",
         "| # | Service | In the package | First time | Each month |", "|---|---|---|---|---|"]
    for i, s in enumerate(d, 1):
        t.append(f"| {i} | {s['title']} | {', '.join(pk[x] for x in s['in']) or 'extra (no price in the price book yet)'} | {hm(s['first'])} | {hm(s['monthly']) if s['monthly'] else '-'} |")
    for p, name in pk.items():
        a = [s for s in d if p in s["in"]]
        t.append(f"\n**{name}:** about {hm(sum(s['first'] for s in a))} to launch, {hm(sum(s['monthly'] for s in a))} a month." if p == "starter" else f"**{name}:** about {hm(sum(s['first'] for s in a))} to launch, {hm(sum(s['monthly'] for s in a))} a month.")
        t.append("")
    for i, s in enumerate(d, 1):
        t += [f"## {i}. {s['title']}", "", s["line"], "", "**Steps**", ""]
        t += [f"{k}. {x['t']} ({x['min']} min{', each ' + x['every'] if x.get('every') else ''}{', ' + {'client': 'the client', 'tool': 'the tool'}[x['who']] if x['who'] != 'you' else ''})" for k, x in enumerate(s["steps"], 1)]
        t += ["", "**Checklist**", ""] + [f"- [ ] {x}" for x in s["check"]] + ["", "**Gate: the client does not see it before**", ""] + [f"- {x}" for x in s["gate"]] + ["", "**Tools:** " + ", ".join(s["tools"]), ""]
    return "\n".join(t).rstrip() + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m agency.deliver", description="One intake file in, every deliverable for the client out. Nothing is sent.")
    ap.add_argument("intake", nargs="?", help="the client's intake file (JSON)")
    ap.add_argument("--out", help="the folder to fill (default agency/out/clients/<name>)")
    ap.add_argument("--only", help="service ids with commas, like website,reviews")
    ap.add_argument("--check", action="store_true", help="only check the file")
    ap.add_argument("--new", metavar="FILE", help="write an empty intake file")
    ap.add_argument("--list", action="store_true", help="show the services")
    ap.add_argument("--docs", action="store_true", help="rewrite docs/agency/OPERATIONS.md")
    a = ap.parse_args(argv)
    ids = [s["id"] for s in R.load_services()]
    if a.list:
        for i, s in enumerate(R.load_services(), 1):
            print(f" {i:>2}  {s['id']:<9} {s['title']:<26} {s['line']}")
        return 0
    if a.docs:
        S.put(os.path.dirname(DOCS), os.path.basename(DOCS), docs())
        print(DOCS)
        return 0
    if a.new:
        if os.path.exists(a.new):
            print(f"{a.new} is already there. I did not touch it.", file=sys.stderr)
            return 2
        S.put(os.path.dirname(os.path.abspath(a.new)), os.path.basename(a.new), json.dumps(BLANK, indent=1) + "\n")
        print(f"Fill in {a.new}, then run: python -m agency.deliver {a.new}")
        return 0
    if not a.intake:
        ap.print_usage()
        return 2
    try:
        only = [x.strip() for x in a.only.split(",") if x.strip()] if a.only else None
        wrong = [x for x in only or [] if x not in ids]
        if wrong:
            raise IntakeError([f'There is no service called "{x}". The names are: {", ".join(ids)}.' for x in wrong])
        raw = read(a.intake)
        if a.check:
            bad, warn = check(raw, os.path.dirname(os.path.abspath(a.intake)))
            if bad:
                raise IntakeError(bad)
            print("The file is good." + (f" {len(warn)} thing{'s' if len(warn) != 1 else ''} to ask or add:" if warn else ""))
            for x in warn:
                print("  - " + x)
            return 0
        t0 = time.time()
        job = Job(raw, a.intake)
        out = os.path.abspath(a.out or os.path.join(OUT_DIR, "clients", job.slug))
        rows = deliver(job, out, only)
    except IntakeError as e:
        print(f"Stopped. {len(e.problems)} thing{'s' if len(e.problems) != 1 else ''} to fix:", file=sys.stderr)
        for x in e.problems:
            print("  - " + x, file=sys.stderr)
        return 2
    show(job, rows, out, time.time() - t0)
    return 0 if all(r["state"] == "made" or (only and r["id"] not in only) for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
