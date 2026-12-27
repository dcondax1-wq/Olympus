"""CLOSE-THE-SALE KIT, PC side. Every number comes from the one price book (agency/pricebook.json), so a proposal can never quote another price.

    python -m agency.proposal --intake FILE --out DIR     one client file in (tests/fixtures/w26_made_up_client.json is the shape), the papers out:
                                                          proposal.html, agreement.html (one page), agreement-full.html (Starter only),
                                                          proposal.txt, followups.txt, sales.json
              [--pay once|none|both]  how they pay (default: the file's "pay", else both ways are shown; "none" = nothing upfront, Starter only)
              [--date YYYY-MM-DD]     the proposal's date (default today)      [--pdf]  also PDFs, when a browser is installed on this machine
    python -m agency.proposal                             rebuild the generated files the phone pages read (run after changing the price book)
    python -m agency.proposal --check                     exit 1 when one of them is not what the price book / the agreement says

Generated: portal/price.json (the caller portal), offers/book.json (the closing kit on the phone), offers/paper/agreement-full.html (docs/agency/
AGREEMENT.md as a page). The words are in offers/closing.json, the pages in offers/paper/; offers/closecore.js is this file's twin on the phone and
tests/test_w26_a-sales.py proves that both draw the same page, byte for byte. Extra intake fields, all optional: contact, pay, avg_job, color.
It sends nothing: the owner sends every paper himself. Stdlib only."""
from __future__ import annotations

import argparse
import datetime as dt
import html as H
import json
import math
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK = os.path.join(ROOT, "agency", "pricebook.json")
WEB = os.path.join(ROOT, "tools", "web_public", "agency")
OUT = os.path.join(WEB, "portal", "price.json")
OFFERS = os.path.join(WEB, "offers")
KIT = os.path.join(OFFERS, "book.json")
FULL = os.path.join(OFFERS, "paper", "agreement-full.html")
BRAND = os.path.join(WEB, "showcase", "brand.json")
AGREEMENT = os.path.join(ROOT, "docs", "agency", "AGREEMENT.md")
VALID_DAYS = 14          # a proposal's prices hold for 14 days
MONTHS = "January February March April May June July August September October November December".split()


def _json(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _text(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


# ------------------------------------------------------------------------------------------------ the generated files
def price_doc(book: dict | None = None) -> dict:
    b = book or _json(BOOK)
    st = next(x for x in b["packages"] if x["id"] == "starter")
    nu, cp = b.get("no_upfront") or {}, b.get("care_plan") or {}
    dep = round(st["setup"] * b.get("deposit_pct", 50) / 100)
    return {"v": 1, "kind": "proposal-prices", "as_of": b.get("as_of", ""), "from": "agency/pricebook.json (python -m agency.proposal)",
            "package": {"name": st["name"], "setup": st["setup"], "monthly": st["monthly"], "pages": st.get("pages", 5), "days": st.get("days", 7)},
            "deposit_pct": b.get("deposit_pct", 50), "deposit": dep, "balance": st["setup"] - dep,
            "no_upfront": {"monthly": nu.get("monthly"), "months": nu.get("months")},
            "care": {"monthly": cp.get("monthly"), "term_months": cp.get("term_months"), "notice_days": cp.get("notice_days"), "edit_minutes": cp.get("edit_minutes")},
            "tax_pct": b.get("md_sales_tax_pct"), "invoice_due_days": (b.get("invoice") or {}).get("due_days"), "revision_rounds": b.get("revision_rounds"),
            "valid_days": VALID_DAYS}


def kit_book(book: dict | None = None) -> dict:
    """What the closing kit needs of the price book: no commissions, nothing internal."""
    b = book or _json(BOOK)
    keys = ("as_of", "packages", "no_upfront", "deposit_pct", "care_plan", "invoice", "revision_rounds", "md_sales_tax_pct")
    return {"v": 1, "from": "agency/pricebook.json (python -m agency.proposal)", **{k: b[k] for k in keys}, "valid_days": VALID_DAYS}


SLOTS = (("<Client business name>", "{{biz}}"), ("<client address>", "{{client_address}}"), ("<name, title>", "{{signer}}"), ("<agency postal address>", "{{agency_postal}}"),
         ("<agency email>", "{{agency_email}}"), ("<Agency>", "{{agency}}"), ("<date>", "{{date}}"), ("<domain>", "{{domain_or}}"),
         ("<Client name>, <title>", "{{signer}}"), ("<Owner name>, for <Agency>", "For {{agency}}"))


def full_template(md: str | None = None) -> str:
    """docs/agency/AGREEMENT.md as a page template: the text word for word, the note to the owner on top left out."""
    md = md if md is not None else _text(AGREEMENT)
    for a, b in reversed(SLOTS):          # the longer signature slots first
        md = md.replace(a, b)
    left = re.findall(r"<[A-Za-z][^>]*>", md)
    if left:
        raise ValueError(f"AGREEMENT.md has a blank this tool does not know: {left[:3]}")
    out, items, para = [], [], []

    def inline(s):
        return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", H.escape(s, quote=False))

    def flush():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()
        if items:
            out.append("<ul>" + "".join("<li>" + inline(x) + "</li>" for x in items) + "</ul>")
            items.clear()

    head_done = False
    for ln in md.splitlines():
        s = ln.strip()
        if s.startswith(">"):
            continue
        if s.startswith("#"):
            flush()
            lvl = 1 if s.startswith("# ") else 2
            out.append(f"<h{lvl}>{inline(s.lstrip('# '))}</h{lvl}>")
        elif s.startswith("- "):
            if para:
                flush()
            items.append(s[2:])
        elif not s:
            flush()
            if not head_done and any("{{date}}" in x for x in out):     # which way they pay, right under the date line
                out.append('<p class="opts"><b>Payment option:</b>{{#pay_choice}}<span class="ln{{#box}} opt{{/box}}">{{#box}}<i class="box"></i>{{/box}}<span>{{t}}</span></span>{{/pay_choice}}</p>')
                head_done = True
        elif items:
            items[-1] += " " + s
        elif s.startswith("**and:**") or s.startswith("**Date:**") or "______" in s:
            flush()
            para.append(s)
        else:
            para.append(s)
    flush()
    body = "\n".join(x.replace("<p>", '<p class="sg">', 1) if "______" in x else x for x in out)
    shell = _text(os.path.join(OFFERS, "paper", "agreement.html"))
    top, rest = shell.split('<main class="page agr">', 1)
    return (top.replace("{{agr_title_tag}}", "{{full_title_tag}}") + '<main class="page full">\n<!-- built from docs/agency/AGREEMENT.md by python -m agency.proposal: edit that file -->\n'
            + body + "\n</main>" + rest.split("</main>", 1)[1])


def generated() -> dict:
    j = lambda d: json.dumps(d, indent=1) + "\n"      # noqa: E731
    return {OUT: j(price_doc()), KIT: j(kit_book()), FULL: full_template()}


def problems() -> list:
    bad = []
    for path, want in generated().items():
        rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
        try:
            have = _text(path)
        except OSError:
            bad.append(f"{rel} is missing: run python -m agency.proposal")
            continue
        same = json.loads(have) == json.loads(want) if path.endswith(".json") else have == want
        if not same:
            bad.append(f"{rel} is not what the price book and the agreement say: run python -m agency.proposal")
    return bad


# ------------------------------------------------------------------------------------------------ the papers (twin: offers/closecore.js)
def usd(x) -> str:
    return f"${x:,.0f}" if float(x) == int(x) else f"${x:,.2f}"


def day_words(d: dt.date) -> str:
    return f"{MONTHS[d.month - 1]} {d.day}, {d.year}"


def fill(tpl: str, v: dict) -> str:
    return re.sub(r"\{([a-z_]+)\}", lambda m: str(v[m.group(1)]), tpl)


def _get(stack, key):
    for c in reversed(stack):
        if key == "." and not isinstance(c, dict):
            return c
        if isinstance(c, dict) and key in c:
            return c[key]
    raise KeyError(key)


def render(tpl: str, ctx: dict) -> str:
    """The small part of mustache both sides speak: {{x}}, {{{x}}}, {{#list or flag}}...{{/}}, {{.}}. An unknown name is an error, never a blank."""
    def walk(t, stack):
        def section(m):
            val = _get(stack, m.group(1))
            if isinstance(val, list):
                return "".join(walk(m.group(2), stack + [x]) for x in val)
            return walk(m.group(2), stack + [val]) if val else ""
        out, pos = [], 0
        for m in re.finditer(r"\{\{#(\w+)\}\}(.*?)\{\{/\1\}\}", t, re.S):
            out += [leaf(t[pos:m.start()], stack), section(m)]
            pos = m.end()
        return "".join(out + [leaf(t[pos:], stack)])

    def leaf(t, stack):
        def one(m):
            return str(_get(stack, m.group(1))) if m.group(1) else H.escape(str(_get(stack, m.group(2))), quote=True)
        return re.sub(r"\{\{\{(\w+)\}\}\}|\{\{([\w.]+)\}\}", one, t)
    return walk(tpl, [ctx])


def readable(c) -> str:
    """A colour, darkened until white words on it can be read (4.5 to 1)."""
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", str(c or ""))
    rgb = [int((m.group(1) if m else "1f4e79")[i:i + 2], 16) for i in (0, 2, 4)]

    def lum(v):
        a = [x / 255 / 12.92 if x / 255 <= .03928 else ((x / 255 + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * a[0] + .7152 * a[1] + .0722 * a[2]
    while 1.05 / (lum(rgb) + .05) < 4.5:
        rgb = [math.floor(x * .95) for x in rgb]
    return "#" + "".join(f"{x:02x}" for x in rgb)


def client_color(intake: dict, words: dict) -> str:
    """The sketch wears a colour that suits their trade, or their own ("color": "#0a66a8" in the client file)."""
    own, trade = _s(intake.get("color")), _s(intake.get("trade")).lower()
    if re.fullmatch(r"#[0-9a-fA-F]{6}", own):
        return readable(own)
    return readable(next((c for rx, c in words["trade_colors"] if re.search(rx, trade)), words["trade_color_default"]))


def lines_of(text: str) -> list:
    """One term as lines; a line that starts with [  ] gets a drawn box to tick."""
    return [{"box": x.startswith("[  ] "), "t": x.removeprefix("[  ] ")} for x in text.split("\n")]


def brand_missing(brand: dict) -> bool:
    n, p, e = (str(brand.get(k) or "").strip() for k in ("name", "phone", "email"))
    return not n or n.lower() in ("your studio", "your agency", "your business") or not p or bool(re.search(r"555-?01\d\d$", p)) or not e or e.lower().endswith("example.com")


def _s(x) -> str:
    return "" if x is None else re.sub(r"\s+", " ", str(x)).strip()


def pay_of(intake: dict, pid: str, pay: str | None = None) -> str:
    p = pay or _s(intake.get("pay")).lower()
    if pid != "starter":
        return "once"
    return p if p in ("once", "none") else "both"


def brand_now() -> dict:
    """the agency's card with the owner's own config on top (agency.config.identity): the same name, phone and email as every other paper"""
    from agency import config as CFG
    who, card = CFG.identity(), _json(BRAND)
    for k, to in (("name", "name"), ("phone", "phone"), ("email", "email"), ("postal_address", "postal")):
        if who.get(k) and who["source"].get(k) == "config":
            card[to] = who[k]
    return card


def model(intake: dict, book: dict, brand: dict, words: dict, today: dt.date, pay: str | None = None) -> dict:
    """Everything the papers say, as one plain dict (the phone's closecore.model gives the same one)."""
    biz = _s(intake.get("name"))
    if not biz:
        raise ValueError('the client file has no "name"')
    want = _s(intake.get("package")).lower() or "starter"
    pk = next((p for p in book["packages"] if want in (p["id"], p.get("config_id"))), None)
    if not pk:
        raise ValueError(f'no package called "{want}" in the price book (there are: {", ".join(p["id"] for p in book["packages"])})')
    pid, w, W = pk["id"], words["packages"][pk["id"]], words["pay"]
    how, engine = pay_of(intake, pid, pay), pid == "callengine"
    st = next(p for p in book["packages"] if p["id"] == "starter")
    nu, cp, inv = book["no_upfront"], book["care_plan"], book["invoice"]
    dep = math.floor(pk["setup"] * book["deposit_pct"] / 100 + .5)
    svc = [[_s(x), ""] if isinstance(x, str) else [_s(x[0]) if len(x) else "", _s(x[1]) if len(x) > 1 else ""] for x in intake.get("services") or []]
    svc = [x for x in svc if x[0]]
    areas = [_s(a) for a in intake.get("areas") or [] if _s(a)]
    town, phone, md = _s(intake.get("town")), _s(intake.get("phone")), _s(intake.get("state")).upper() in ("MD", "MARYLAND")
    agency = _s(brand.get("name")) or "Your Studio"
    contact_line = ", ".join(x for x in (_s(brand.get("phone")), _s(brand.get("email"))) if x)
    once_short = f"{usd(dep)} to start, {usd(pk['setup'] - dep)} at launch, then {usd(pk['monthly'])} a month"
    none_short = f"{usd(nu['monthly'])} a month for {nu['months']} months with nothing upfront"
    v = {"biz": biz, "town": town, "town_or": f"people in {town}" if town else "local customers", "phone_or": phone or "you",
         "agency": agency, "agency_contact": contact_line, "me": "", "postal": _s(brand.get("postal")) or "[your postal address]", "contact": _s(intake.get("contact")) or "there",
         "pages": pk.get("pages") or st["pages"], "days": pk.get("days") or st["days"], "setup": usd(pk["setup"]), "deposit": usd(dep), "balance": usd(pk["setup"] - dep),
         "monthly": usd(pk["monthly"]), "nu_monthly": usd(nu["monthly"]), "nu_months": nu["months"], "term": cp["term_months"], "notice": cp["notice_days"],
         "edits": cp["edit_minutes"], "due": inv["due_days"], "pause": inv["pause_after_days"], "min_months": pk.get("min_months") or 0,
         "tax_pct": book["md_sales_tax_pct"], "tax_usd": usd(pk["setup"] * book["md_sales_tax_pct"] / 100), "valid": day_words(today + dt.timedelta(days=book["valid_days"])),
         "golive": words["golive"][how], "first_word": {"once": "deposit", "none": "first payment", "both": "deposit or first payment"}[how],
         "first_pay": {"once": f"{usd(dep)} deposit", "none": f"first month, {usd(nu['monthly'])}", "both": f"{usd(dep)} deposit, or the first month of {usd(nu['monthly'])}"}[how],
         "price_short": {"once": once_short, "none": none_short, "both": once_short + ", or " + none_short}[how],
         "first_service": svc[0][0].lower() if svc else "what you do", "avg_job": "", "jobs": ""}
    v["start_line"] = (f"The site is live within {v['days']} days of the {v['first_word']} and your content." if pid == "starter"
                       else "We set the launch date together, in writing, as soon as that is in.")
    F = lambda t: fill(t, v)                             # noqa: E731
    kv = lambda rows: [{"k": F(a), "v": F(b)} for a, b in rows]      # noqa: E731
    v["tax"] = F(W["tax_md"] if md else W["tax"])
    v["scope"] = F(w["scope"])
    v["me"] = F(words["signoff"])

    pays = []
    if how in ("once", "both"):
        pays.append({"h": W["once_h"] if how == "both" else pk["name"], "big": v["setup"], "per": "setup" if engine else "once", "lines": [F(x) for x in W["once_engine" if engine else "once"]]})
    if how in ("none", "both"):
        pays.append({"h": W["none_h"], "big": v["nu_monthly"], "per": "a month", "lines": [F(x) for x in W["none"]]})
    fine = [F(W["engine"] if engine else W["care"])] + ([v["tax"]] if how != "none" else [])
    try:
        avg = float(str(intake.get("avg_job") or 0).replace("$", "").replace(",", ""))
    except ValueError:
        avg = 0.0
    if 0 < avg < 1e7 and how != "none":
        v["avg_job"], n = usd(avg), math.ceil(pk["setup"] / avg)
        v["jobs"] = n if n > 1 else "one"
        fine.append(F(W["work"]) if n > 1 else F(W["work"]).replace("one of those", "one of those or less"))
    goals = _s(intake.get("goals"))
    facts = [("For", biz + (", " + town if town else "")), ("You asked for", goals[:1].upper() + goals[1:]), ("Towns", ", ".join(areas[:6])), ("Prices hold until", v["valid"])]
    has = {"logo": bool(intake.get("logo")), "photos": len(intake.get("photos") or []) >= 5, "services": bool(svc), "hours": bool(_s(intake.get("hours"))), "domain": bool(_s(intake.get("domain")))}
    a = words["agreement"]
    price_key = "price_engine" if engine else {"once": "price_once", "none": "price_none", "both": "price_both"}[how]
    keys = ["work", price_key, "invoice", "time" if pid == "starter" else "time_other", "changes", "own", "care_engine" if engine else "care", "results", "end"]
    pay_choice = {"once": f"pay once, {v['setup']}", "none": f"nothing upfront, {v['nu_monthly']} a month for {v['nu_months']} months",
                  "both": f"[  ] pay once, {v['setup']}\n[  ] nothing upfront, {v['nu_monthly']} a month for {v['nu_months']} months"}[how]
    marks = ([words["warnings"]["sample"]] if intake.get("sample") else []) + ([words["warnings"]["brand"]] if brand_missing(brand) else [])
    addr = ", ".join(x for x in (_s(intake.get("address")), town, " ".join(y for y in (_s(intake.get("state")), _s(intake.get("zip"))) if y)) if x)
    m = {"v": 1, "package": pid, "package_name": pk["name"], "pay": how, "mark": marks, "client_color": client_color(intake, words),
         "agency": agency, "date": day_words(today), "valid": v["valid"], "biz": biz, "title": F(w["title"]), "title_tag": f"Proposal for {biz}", "lead": F(w["lead"]),
         "facts": [{"k": k, "v": x} for k, x in facts if x],
         "sketch_line": _s(intake.get("tagline")) or (f"{svc[0][0]} in {town}" if svc and town else biz), "sketch_call": f"Call {phone}" if phone else "Call now",
         "sketch": [{"k": s[0], "v": s[1]} for s in svc[:4]], "includes": kv(w["includes"]),
         "pay_h": "The price, two ways" if how == "both" else "The price", "pays": pays, "fine": fine, "steps": kv(w["steps"]), "clock": F(w["clock"]),
         "need": [{"k": k, "v": words["have"] if has[i] else x, "got": has[i]} for i, k, x in words["need"]], "next": [F(x) for x in words["next"]], "honest": words["honest"],
         "foot": ". ".join(x for x in (agency, contact_line, f"These prices hold until {v['valid']}") if x) + ".",
         "agr_title": a["title"], "agr_title_tag": f"Agreement summary for {biz}", "agr_intro": F(a["intro"]), "terms": [{"k": a["items"][k][0], "lines": lines_of(F(a["items"][k][1]))} for k in keys],
         "agr_note": a["full"] if pid == "starter" else a["draft"], "agr_accept": a["accept"],
         "full_title_tag": f"Website Services Agreement for {biz}", "client_address": addr or "________________", "signer": _s(intake.get("contact")) or "________________",
         "agency_postal": _s(brand.get("postal")) or "________________", "agency_email": _s(brand.get("email")), "domain_or": _s(intake.get("domain")) or "a domain we agree on",
         "pay_choice": lines_of(pay_choice), "has_full": pid == "starter",
         "followups": [{"id": f["id"], "day": f["day"], "label": f["label"], "subject": F(f["subject"]), "body": F(f["body"])} for f in words["followups"]]}
    return m


def proposal_text(m: dict) -> str:
    L = [m["title"], "", m["lead"], "", "What you get"] + [f"- {x['k']}: {x['v']}" for x in m["includes"]] + ["", m["pay_h"]]
    for p in m["pays"]:
        L += [f"{p['h']}: {p['big']} {p['per']}"] + ["- " + x for x in p["lines"]]
    L += m["fine"] + ["", "To go ahead"] + [f"{i + 1}. {x}" for i, x in enumerate(m["next"])] + ["", m["honest"], "", m["foot"]]
    return "\n".join(m["mark"] + ([""] if m["mark"] else []) + L) + "\n"


def followup_text(m: dict) -> str:
    out = ["Drafts only. Nothing here is sent: copy one, read it, send it yourself."] + m["mark"]
    for f in m["followups"]:
        out += ["", "=" * 60, f["label"], "Subject: " + f["subject"], "", f["body"]]
    return "\n".join(out) + "\n"


def papers(m: dict) -> dict:
    """{file name: text} for one client."""
    P = os.path.join(OFFERS, "paper")
    ctx = {**m, "css": _text(os.path.join(P, "fonts.css")) + _text(os.path.join(P, "paper.css"))}
    files = {"proposal.html": render(_text(os.path.join(P, "proposal.html")), ctx), "agreement.html": render(_text(os.path.join(P, "agreement.html")), ctx),
             "proposal.txt": proposal_text(m), "followups.txt": followup_text(m)}
    if m["has_full"]:
        files["agreement-full.html"] = render(full_template(), ctx)
    files["sales.json"] = json.dumps(m, indent=1, ensure_ascii=False) + "\n"
    return files


def make(intake: dict, out: str, pay: str | None = None, today: dt.date | None = None) -> dict:
    """Write one client's papers into the folder `out`; returns the model. Used by the command line and by agency.deliver."""
    m = model(intake, kit_book(), brand_now(), _json(os.path.join(OFFERS, "closing.json")), today or dt.date.today(), pay)
    files = papers(m)
    os.makedirs(out, exist_ok=True)
    stale = os.path.join(out, "agreement-full.html")      # an earlier Starter run must not leave its contract next to another package
    if "agreement-full.html" not in files and os.path.exists(stale):
        os.remove(stale)
    for name, text in files.items():
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return m


PDF_JS = """const {chromium}=require('playwright');const {pathToFileURL}=require('url');(async()=>{const b=await chromium.launch();const p=await b.newPage();
for(const f of process.argv.slice(1)){await p.goto(pathToFileURL(f).href);await p.pdf({path:f.replace(/html$/,'pdf'),preferCSSPageSize:true,printBackground:true});}await b.close();})().catch(e=>{console.error(String(e).slice(0,300));process.exit(1)});"""


def pdfs(out: str) -> bool:
    files = [os.path.abspath(os.path.join(out, f)) for f in sorted(os.listdir(out)) if f in ("proposal.html", "agreement.html", "agreement-full.html")]
    env = dict(os.environ)
    try:
        if not env.get("NODE_PATH"):
            env["NODE_PATH"] = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True, timeout=30).stdout.strip()
        r = subprocess.run(["node", "-e", PDF_JS, *files], env=env, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--intake" in argv or "--out" in argv or "-h" in argv or "--help" in argv:
        ap = argparse.ArgumentParser(prog="python -m agency.proposal", description="One client file in, the proposal and the agreement out. Nothing is sent.")
        ap.add_argument("--intake", required=True)
        ap.add_argument("--out", required=True)
        ap.add_argument("--pay", choices=("once", "none", "both"))
        ap.add_argument("--date", type=dt.date.fromisoformat)
        ap.add_argument("--pdf", action="store_true")
        a = ap.parse_args(argv)
        try:
            intake = _json(a.intake)
            if not isinstance(intake, dict):
                raise ValueError("the client file must be one JSON object")
            m = make(intake, a.out, a.pay, a.date)
        except (OSError, ValueError) as e:
            print(f"  [FIX] {e}", file=sys.stderr)
            return 2
        print(f"  [OK] {m['package_name']} proposal for {m['biz']} in {a.out}: proposal.html, agreement.html" + (", agreement-full.html" if m["has_full"] else "") + ", proposal.txt, followups.txt")
        for w in m["mark"]:
            print("  [NOTE] " + w)
        if not m["has_full"]:
            print("  [NOTE] The full agreement is written for the Starter site only. Get this package's full agreement ready before anyone signs or pays.")
        if a.pdf:
            print("  [OK] PDFs made" if pdfs(a.out) else "  [NOTE] No PDFs: no browser found here. Open the pages and use Print, Save as PDF.")
        return 0
    if "--check" in argv:
        p = problems()
        print("\n".join(p) or "  [OK] the proposal prices match the price book")
        return 1 if p else 0
    for path, text in generated().items():
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print(f"  [OK] wrote {os.path.relpath(path, ROOT)}".replace(os.sep, "/"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
