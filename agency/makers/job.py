"""One client's intake file: checked in plain words, then made ready for every maker (the shape: tests/fixtures/w26_made_up_client.json).

check(raw, folder) -> (errors, warnings). An error stops deliver; a warning is shown and the work goes on.
"""
from __future__ import annotations

import datetime as dt
import difflib
import json
import os
import re

from agency import config as CFG
from agency import hours as H
from agency import pricebook as PB
from agency.makers import vocab as V
from agency.osm import phone_parts

NEEDED = {"name": "the business name", "trade": "what they do, like plumber", "phone": "the phone number customers call", "town": "the town", "state": "the state, two letters like MD",
          "services": "at least one service"}
FIELDS = ("_note", "site", "sample", "id", "name", "trade", "phone", "email", "address", "town", "state", "zip", "domain", "hours", "tagline", "about", "services", "areas", "package", "goals", "logo", "photos",
          # optional extras, all of them may be missing
          "owner_name", "google_review_url", "google_url", "facebook", "instagram", "brand_color", "color", "colors", "contact", "pay", "avg_job", "look", "start", "payment", "reviews", "facts", "notes", "emergency_phone", "needdomain", "need_domain", "code", "proof", "logo_file", "photo_files", "style", "like", "confirmed", "owner", "lead", "v", "kind", "place")
STATES = set("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA PR RI SC SD TN TX UT VT VA WA WV WI WY".split())
MADE_UP = re.compile(r"\b(5[- ]star|five[- ]star|rated|#\s?1\b|number one|voted|award|best in|trusted by|guarantee\w*|testimonial)", re.I)
PROVE = re.compile(r"\b(licensed|insured|certified|bonded|since \d{4}|\d+\+? years|family[- ]owned|veteran[- ]owned)\b", re.I)
IMG = (".jpg", ".jpeg", ".png", ".webp", ".avif", ".svg")
MAX_IMG = 2 * 1024 * 1024


class IntakeError(Exception):
    def __init__(self, problems):
        self.problems = list(problems)
        super().__init__("; ".join(self.problems))


def read(path: str) -> dict:
    """The file as a dict, or IntakeError with the line that is broken."""
    try:
        with open(path, encoding="utf-8-sig") as f:
            raw = json.load(f)
    except FileNotFoundError:
        raise IntakeError([f"There is no file {path}. Check the name, or make a new one with: python -m agency.deliver --new client.json"])
    except (IsADirectoryError, PermissionError, UnicodeDecodeError) as e:
        raise IntakeError([f"{path} cannot be read as an intake file ({type(e).__name__})."])
    except ValueError as e:
        ln = getattr(e, "lineno", "?")
        raise IntakeError([f"{os.path.basename(path)} has a typing mistake near line {ln}: often a missing comma or quote mark at the end of the line above."])
    if not isinstance(raw, dict):
        raise IntakeError(["The intake file must hold one client, starting with { and ending with }."])
    return raw


def services_of(raw) -> list:
    """[["Leak repair", "line"], ...] | [{"name","line"}] | ["Leak repair"] -> [(name, line)]"""
    out = []
    for s in raw if isinstance(raw, list) else []:
        if isinstance(s, str):
            s = [s, ""]
        if isinstance(s, dict):
            s = [s.get("name") or s.get("title") or "", s.get("line") or s.get("what") or ""]
        if isinstance(s, (list, tuple)) and s and str(s[0]).strip():
            out.append((str(s[0]).strip(), str(s[1]).strip() if len(s) > 1 and s[1] else ""))
    return out


def color_of(raw: dict) -> str:
    """The client's one color: "colors" {"main": "#0b5cad"} or ["#0b5cad"], "brand_color", or "color". '' = none given."""
    c = raw.get("colors")
    c = (c.get("main") or c.get("accent") or "") if isinstance(c, dict) else c[0] if isinstance(c, list) and c else c if isinstance(c, str) else ""
    return str(c or raw.get("brand_color") or raw.get("color") or "").strip()


def domain_of(d) -> str:
    d = re.sub(r"^https?://", "", str(d or "").strip().lower()).split("/")[0]
    return d[4:] if d.startswith("www.") else d


def check(raw: dict, folder: str = ".") -> tuple:
    bad, warn = [], []
    sample = bool(raw.get("sample"))
    for k, what in NEEDED.items():
        if not raw.get(k):
            bad.append(f'"{k}" is missing: {what}.')
    for k in raw:
        if k not in FIELDS:
            near = difflib.get_close_matches(k, FIELDS, 1, 0.75)
            warn.append(f'"{k}" is not a field I know, so I left it out.' + (f' Did you mean "{near[0]}"?' if near else ""))
    for k in ("name", "trade", "phone", "email", "address", "town", "state", "zip", "domain", "hours", "tagline", "about", "goals", "package"):
        if raw.get(k) is not None and not isinstance(raw[k], (str, int)):
            bad.append(f'"{k}" must be plain text in quotes.')
    if bad and any("must be plain text" in b for b in bad):
        return bad, warn
    if raw.get("phone"):
        e164 = phone_parts(str(raw["phone"]))[1]
        if not re.fullmatch(r"\+1[2-9]\d{9}", e164):
            bad.append(f'The phone "{raw["phone"]}" does not have 10 digits. Write it like (301) 555-0142.')
        elif re.search(r"55501\d\d$", e164) and not sample:
            bad.append(f'The phone "{raw["phone"]}" is an example number. Put in the real one (or add "sample": true).')
    em = str(raw.get("email") or "")
    if em and not re.fullmatch(r"[^@\s<>\"']+@[^@\s<>\"']+\.[A-Za-z]{2,}", em):
        bad.append(f'The email "{em}" does not look right. Write it like office@theirname.com.')
    elif em.lower().endswith(("example.com", ".example")) and not sample:
        bad.append(f'The email "{em}" is an example address. Put in the real one.')
    if raw.get("state") and str(raw["state"]).strip().upper() not in STATES:
        bad.append(f'The state "{raw["state"]}" should be two letters, like MD.')
    if raw.get("zip") and not re.fullmatch(r"\d{5}(-\d{4})?", str(raw["zip"]).strip()):
        bad.append(f'The zip code "{raw["zip"]}" should be 5 digits.')
    dom = domain_of(raw.get("domain"))
    if dom and not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}", dom):
        bad.append(f'The domain "{raw["domain"]}" does not look right. Write it like theirname.com.')
    elif dom and re.search(r"github\.io$|pages\.dev$|netlify\.app$", dom):
        warn.append(f"{dom} is a free host address, not their own domain. Fine for a preview only.")
    hrs = H.parse(str(raw.get("hours") or ""))
    if raw.get("hours") and not hrs["ok"]:
        bad.append(f'I cannot read the hours "{raw["hours"]}". Write them like: Mo-Fr 07:00-17:00; Sa 08:00-12:00; Su off')
    if raw.get("services") and not services_of(raw["services"]):
        bad.append('"services" should look like [["Leak repair", "Find it, fix it"], ["Drain cleaning", "Kitchen and bath"]].')
    names = [s[0].lower() for s in services_of(raw.get("services"))]
    for n in sorted({n for n in names if names.count(n) > 1}):
        warn.append(f'The service "{n}" is there twice. I kept the first one.')
    book = PB.load()
    ids = [p["id"] for p in book["packages"]]
    pk = str(raw.get("package") or "").strip().lower()
    if pk and pk not in ids and pk not in [p["config_id"] for p in book["packages"]]:
        bad.append(f'The package "{raw["package"]}" is not in the price book. Use one of: {", ".join(ids)}.')
    if raw.get("areas") is not None and not (isinstance(raw["areas"], list) and all(isinstance(a, str) for a in raw["areas"])):
        bad.append('"areas" should be a list of towns, like ["Frederick", "Middletown"].')
    if color_of(raw) and not re.fullmatch(r"#[0-9A-Fa-f]{6}", color_of(raw)):
        bad.append(f'The brand color "{color_of(raw)}" should look like #0b5cad.')
    for k in ("google_review_url", "google_url", "facebook", "instagram"):
        if raw.get(k) and not re.match(r"^https://[^\s\"'<>]+$", str(raw[k])):
            bad.append(f'"{k}" should be a full link that starts with https://')
    if raw.get("start"):
        try:
            dt.date.fromisoformat(str(raw["start"]))
        except ValueError:
            bad.append(f'The start date "{raw["start"]}" should look like 2027-01-15.')
    pics = ([raw["logo"]] if raw.get("logo") else []) + [(p.get("src") or p.get("file") or "") if isinstance(p, dict) else p for p in (raw.get("photos") if isinstance(raw.get("photos"), list) else [])]
    pics = [p for p in pics if not (isinstance(p, str) and p.startswith("data:image/"))]                      # a picture inside the file (saved on the phone)
    for p in pics:
        f = os.path.join(folder, str(p))
        if not os.path.isfile(f):
            bad.append(f'I cannot find the picture "{p}". Put it next to the intake file, or take it out of the list.')
        elif not f.lower().endswith(IMG):
            bad.append(f'"{p}" is not a picture type a website can show. Use jpg, png or webp.')
        elif os.path.getsize(f) > MAX_IMG:
            bad.append(f'The picture "{p}" is over 2 MB. Make it smaller first, or the site will be slow.')
        elif f.lower().endswith(".svg") and re.search(r"<script|\son\w+\s*=|javascript:", open(f, encoding="utf-8", errors="replace").read(), re.I):
            bad.append(f'The picture "{p}" has code inside it. Ask for a png instead.')
    if raw.get("photos") is not None and not isinstance(raw["photos"], list):
        bad.append('"photos" should be a list, like ["van.jpg", "team.jpg"].')
    words = " ".join([str(raw.get("tagline") or ""), str(raw.get("about") or "")] + [" ".join(s) for s in services_of(raw.get("services"))])
    for s in raw.get("services") if isinstance(raw.get("services"), list) else []:        # their longer text and price go on the website too
        words += " " + " ".join(map(str, s.values() if isinstance(s, dict) else s if isinstance(s, (list, tuple)) else [s]))
    m = MADE_UP.search(words)
    if m:
        bad.append(f'The text says "{m.group(0)}". Real praise stays on their Google page, not in text we write. Reword it.')
    for w in sorted({x.lower() for x in PROVE.findall(words)}):
        warn.append(f'The text says "{w}". Ask the owner for proof before it goes public.')
    if not bad:
        if not raw.get("domain"):
            warn.append("No domain yet: the website is made without its final address.")
        if not raw.get("hours"):
            warn.append('No opening hours: pages say "Call for hours".')
        if not raw.get("logo"):
            warn.append("No logo: I drew a letter mark instead.")
        if not raw.get("photos"):
            warn.append("No photos: the site uses drawings until real ones come.")
        if not raw.get("google_review_url"):
            warn.append("No Google review link: the review code opens a Google Maps search until you add it.")
        if not raw.get("address"):
            warn.append("No street address: right if customers never visit. Marketing email needs a postal address.")
        if not V.look_up(raw.get("trade"))["known"]:
            warn.append(f'I do not know the trade "{raw["trade"]}" well: the words stay general. Read them twice.')
        if not pk:
            warn.append("No package chosen: I used the Starter site.")
    return bad, warn


def said(rows) -> str:
    """[('Mon - Fri', '7 AM - 5 PM'), ('Sat', ...)] -> 'Monday to Friday 7 AM to 5 PM, Saturday 8 AM to noon': the way a person says it."""
    full = dict(zip(H.NAMES, H.LONG))
    return ", ".join(" to ".join(full.get(x, x) for x in d.split(" - ")) + " " + ("open 24 hours" if "24" in t else t.replace(" - ", " to ").replace(", ", " and ")) for d, t in rows if t != "Closed")


class Job:
    """Everything a maker may read. Strings are raw text: a page escapes them itself."""

    def __init__(self, raw: dict, path: str = "", today: dt.date | None = None):
        self.raw, self.path, self.folder = raw, path, os.path.dirname(os.path.abspath(path)) if path else os.getcwd()
        bad, self.warnings = check(raw, self.folder)
        if bad:
            raise IntakeError(bad)
        t = lambda k: re.sub(r"\s+", " ", str(raw.get(k) or "")).strip()
        self.sample, self.name, self.trade_text = bool(raw.get("sample")), t("name"), t("trade")
        self.phone, self.e164 = phone_parts(t("phone"))
        self.email, self.address, self.town, self.state, self.zip = t("email"), t("address"), t("town"), t("state").upper(), t("zip")
        self.domain, self.tagline, self.about, self.goals = domain_of(raw.get("domain")), t("tagline"), t("about"), t("goals")
        self.url = f"https://{self.domain}/" if self.domain else ""
        self.hours = H.parse(t("hours"))
        self.hours_rows = H.rows(self.hours)
        self.hours_line = said(self.hours_rows) if self.hours["ok"] else "Call for hours"
        seen, self.services = set(), []
        for n, l in services_of(raw.get("services")):
            if n.lower() not in seen:
                seen.add(n.lower())
                self.services.append((n, l))
        self.areas = [a.strip() for a in raw.get("areas") or [] if a.strip()] or [self.town]
        self.trade = V.look_up(self.trade_text)
        self.address_line = ", ".join(x for x in (self.address, self.town) if x) + (f", {self.state}" if self.state not in self.address else "") + (f" {self.zip}" if self.zip and self.zip not in self.address else "")
        if self.address and self.town.lower() in self.address.lower():          # the intake form writes the whole address in one box
            self.address_line = self.address
        self.owner, self.review_url, self.google_url = t("owner_name"), t("google_review_url"), t("google_url")
        self.trade_word, self.you, self.mail, self.more, self.google_desc = self.trade_text.lower(), "", None, [], ""      # set by deliver and the specialists
        self.facebook, self.instagram, self.color = t("facebook"), t("instagram"), color_of(raw) or self.trade["accent"]
        self.own_color, self.mark_svg = bool(color_of(raw)), ""
        self.book = PB.load()
        self.package = PB.pkg(self.book, (t("package") or "starter").lower())
        self.today = today or dt.date.today()
        self.start = dt.date.fromisoformat(t("start")) if t("start") else self.today
        self.slug = re.sub(r"[^a-z0-9]+", "-", self.name.lower()).strip("-")[:48] or "client"
        cfg = CFG.load()
        who = CFG.identity(cfg)
        self.agency = {k: "" if k in who["missing"] else who[k] for k in ("name", "your_name", "phone", "email", "postal_address", "website")}
        self.agency_ready = who["ready"]
        want = str(raw.get("pay") or "").strip().lower()                     # how they pay: "once", "none" (nothing upfront, Starter only), else both ways are shown
        self.pay = "none" if want in ("none", "no_upfront", "monthly") else "once" if want in ("once", "deposit") else "both"
        if self.package["id"] != "starter":
            if self.pay == "none":
                self.warnings.append(f"They asked for nothing upfront, but that plan is only for the Starter site: the papers show the {self.package['name']} price.")
            self.pay = "once"
        for k, say in (("proof", "They wrote this to be checked before it goes on any page: "), ("like", "A website they like: "), ("style", "The look they picked: "), ("logo_file", "Their logo file, sent along: "), ("photo_files", "Their photos, sent along: ")):
            v = raw.get(k)
            v = ", ".join(map(str, v)) if isinstance(v, list) else str(v or "").strip()
            if v:
                self.warnings.append(say + v[:300])
        if raw.get("need_domain") and not self.domain:
            self.warnings.append("They have no web address yet: buy it in their name, not yours.")
        if not self.agency_ready:
            self.warnings.append("Your agency's name, phone and email are not set yet (agency/config.json): the pages leave a line to fill in.")
        self.cfg = cfg

    @property
    def maps(self) -> str:
        from urllib.parse import quote
        return self.google_url or "https://www.google.com/maps/search/?api=1&query=" + quote(f"{self.name} {self.address_line}")

    def file(self, rel: str) -> str:
        return os.path.join(self.folder, rel)
