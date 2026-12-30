"""THE FOCUS: one trade, close to home. One setting, agency/focus.json: "roofing", "remodelers" or "all" (off).

    python -m agency.focus                       what the focus is and what it does

With a focus on, the nightly run (agency/bot.py) ranks that trade first, only in Maryland, within 35 miles of Frederick, nearest first, and writes a
draft only for a shop with proof of life (agency/nightly/proof.py; a weak website is fine here). The opener comes from the trade's kit. Every other
trade stays in the private list behind it, its waiting drafts step back, and they return when the setting changes.

Proof of a real shop is private: it goes in data/agency_bot/proven.json (git-ignored), never in the public agency/nightly/proven.json. One record:
  {"id": "ovt-...", "name": "...", "listing": ["https://..."], "reviews": 48, "stars": 4.8, "newest": "2026-12-01", "seen": "2026-12-29", "trade_key": "roofing",
   "trade_seen": ["Roofing contractor"], "own_site": "none|facebook_only|down|weak", "site_checked": "how you looked", "chain": false, "complaints": [], "services": ["...", "...", "..."]}
Nothing here sends, calls or spends anything.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import sys
import urllib.parse
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "focus.json")
STATES, MILES = ("MD",), 35
LANES = ("none", "down", "weak")                  # what we can honestly open a call with
SITE_WORD = {"none": "no website found", "down": "their website does not open", "weak": "weak website"}
NOTE = "focus: "                                   # a lead that only the focus sent away carries this note, so it can come back
FOCUS = {
    "roofing": {"label": "Roofers", "one": "roofer", "many": "roofers", "key": "roofing", "kit": "roofing_kit.json",
                "rx": re.compile(r"\broof(?!top|\s*deck|\s*rack)|shingle", re.I), "no": re.compile(r"suppl|wholesale|distribut|manufactur|school|union|association|academy|restaurant|\bbar\b", re.I)},
    "remodelers": {"label": "Remodelers", "one": "remodeler", "many": "remodelers", "key": "remodel", "kit": "",
                   "rx": re.compile(r"remodel|renovat|kitchen|bath|basement", re.I),
                   "no": re.compile(r"cabinet|countertop|granite|refinish|miracle method|suppl|showroom|plumb|insulation|bed bath|restaurant|soul|hell'?s|school|association", re.I)},
}
WEAK_FACT = (("not built for phones", "phone"), ("no tap-to-call", "tap"), ("not secure", "secure"), ("slow", "slow"))      # tonight's website check -> the kit's fact


def setting(override=None, path=None) -> dict | None:
    """the focus, or None when it is off. A wrong word or a broken file is an error, never a silent 'all'."""
    v = override
    if v is None:
        p = path or FILE
        if not os.path.exists(p):
            return None
        try:
            with open(p, encoding="utf-8-sig") as f:
                v = json.load(f).get("focus")
        except (OSError, ValueError, AttributeError) as e:
            raise ValueError(f"agency/focus.json does not read ({type(e).__name__}). It needs one line: {{\"focus\": \"roofing\"}}") from e
    v = str(v or "").strip().lower()
    if v in ("all", "off", "none"):
        return None
    if v not in FOCUS:
        raise ValueError(f"the focus \"{v}\" is not one of: {', '.join(FOCUS)}, all (agency/focus.json)")
    return {"id": v, **FOCUS[v]}


def _in_state(L) -> bool:
    """Maryland. The map leaves the state out now and then and the list then says MD, so a zip code or the Pennsylvania line gets the last word."""
    if str(L.get("state") or "").upper() not in STATES:
        return False
    z = re.match(r"\d{3}", str(L.get("zip") or ""))
    if z:
        return 206 <= int(z[0]) <= 219
    return L.get("lat") is None or float(L["lat"]) < 39.7226


def wanted(L: dict, fx: dict | None) -> bool:
    if not fx or L.get("miles") is None or L["miles"] > MILES or not _in_state(L):
        return False
    t = " ".join(str(L.get(k) or "") for k in ("name", "category", "kind"))
    return bool(fx["rx"].search(t)) and not fx["no"].search(t)


def order(L: dict, base) -> tuple:
    """the focus first, nearest first; everybody else after it in the old order"""
    return (0, L["miles"], zlib.crc32(L["id"].encode())) if L.get("focus") else (1, *base(L))


# ------------------------------------------------------------------------------------------------ proof of life
def records(priv: str) -> dict:
    """{lead id: record}: the public file and this machine's private one (the private one wins)"""
    from agency.nightly import proof as PR
    return {i: r for r in PR.load() + PR.load(os.path.join(priv, "proven.json")) for i in (r["id"], *(r.get("also") or []))}


def record(L, recs):
    return next((recs[i] for i in (L["id"], *(L.get("also") or [])) if i in recs), None)


def why_not(L: dict, recs: dict, fx: dict, today: dt.date) -> list:
    """[] = this shop may get a draft tonight"""
    from agency.nightly import proof as PR
    r = record(L, recs)
    bad = PR.problems(r, today, PR.SITE_OK + ("weak",))
    if L.get("site") not in LANES:
        bad.append("nothing to open the call with (their website works, or was not checked yet)")
    if r and r.get("trade_key") != fx["key"]:
        bad.append("the listing is another trade")
    if r and L.get("site") in LANES and {"facebook_only": "none"}.get(r.get("own_site"), r.get("own_site")) != L["site"]:
        bad.append("the look by hand and the website check disagree")
    return bad


def parked(state: dict) -> list:
    """leads that only the focus sent away"""
    def last(e):
        return next((h for h in reversed(e.get("history") or []) if h[2] == "rested"), [])
    return [i for i, e in (state.get("leads") or {}).items() if e.get("stage") == "rested" and len(last(e)) > 4 and str(last(e)[4]).startswith(NOTE)]


def look_first(pool: list, state: dict, recs: dict, today: dt.date, n: int = 40) -> list:
    """the focus shops nobody has looked at yet, nearest first (the pool is already in that order)"""
    from agency.nightly import proof as PR
    out = []
    for L in pool:
        r, st = record(L, recs), ((state.get("leads") or {}).get(L["id"]) or {}).get("stage")
        if L.get("focus") and L.get("site") in LANES and L.get("phone10") and st in (None, "new", "drafted", "rested") and not (r and PR._age(r.get("seen"), today) <= PR.FRESH_LOOK):
            out.append(L)
    return out[:n]


# ------------------------------------------------------------------------------------------------ the words
def kit(fx: dict) -> dict:
    if not fx.get("kit"):
        return {}
    with open(os.path.join(HERE, fx["kit"]), encoding="utf-8") as f:
        return json.load(f)


def opener(L: dict, k: dict, me: dict) -> tuple:
    """(what to say, what to check first, what is still missing) for this shop's reason"""
    o = next((x for x in k.get("openers") or [] if x["id"] == L.get("site")), None)
    if not o:
        return "", "", "no opener for this shop"
    said, fact = o["say"], ""
    if "{fact}" in said:
        seen = " ".join((L.get("check") or {}).get("issues") or [])
        fid = next((f for w, f in WEAK_FACT if w in seen), "")
        fact = next((f["say"] for f in o.get("facts") or [] if f["id"] == fid), "")
    for a, b in (("{me}", me["first"]), ("{agency}", me["agency"]), ("{number}", me["phone"]), ("{fact}", fact or "[the one thing you saw]")):
        said = said.replace(a, b)
    return said, o.get("check", ""), "" if fact or "{fact}" not in o["say"] else "look at their website first: one true fact is missing"


def words(d: dict, L: dict, fx: dict, me: dict) -> dict:
    """the draft's call part in the kit's words"""
    k = kit(fx)
    if not k:
        return d
    say, chk, missing = opener(L, k, me)
    if say:
        vm = k["picks_up"]["voicemail"]["say"]
        for a, b in (("{me}", me["first"]), ("{agency}", me["agency"]), ("{number}", me["phone"])):
            vm = vm.replace(a, b)
        d["call"] = {"opener": say, "voicemail": vm}
        d["before_you_send"] = [chk] + d["before_you_send"][1:]
    if missing:
        d["ready_to_send"], d["not_ready_why"] = False, d["not_ready_why"] + [missing]
    return d


# ------------------------------------------------------------------------------------------------ the private sheet and the public file
def sheet(rows: list, fx: dict, me: dict, registry: dict | None) -> str:
    """the part of the PRIVATE sheet for his phone: who is next, look first, then call"""
    esc = lambda s: html.escape(str(s or ""), quote=True)  # noqa: E731
    k, cards = kit(fx), []
    for L in rows:
        q = urllib.parse.quote_plus(f"{L['name']} {L.get('town') or ''} MD")
        say, chk, _ = opener(L, k, me)
        site = f"<a class=btn2 href=\"{esc(L['website'])}\" rel=\"noopener noreferrer\" target=_blank>Their website</a>" if L.get("website") else ""
        cards.append(f"""<article><h2>{esc(L['name'])}</h2><p class=m>{esc(L.get('town'))} \u00b7 {'in town' if L['miles'] < 1.5 else f"{L['miles']:.0f} miles"} \u00b7 {esc(SITE_WORD[L['site']])}</p>"""
                     f"<a class=btn2 href=\"https://www.google.com/maps/search/?api=1&amp;query={q}\" rel=\"noopener noreferrer\" target=_blank>1. Look on Google Maps</a>{site}"
                     f"<a class=btn href=\"tel:+1{esc(L['phone10'])}\">2. Call {esc(L['phone'])}</a>"
                     + (f"<details><summary>What to say</summary><pre>{esc(say)}</pre><p class=s>Check first: {esc(chk)}</p></details>" if say else "") + "</article>")
    reg = (f"These numbers were checked against the Do Not Call download of {esc(registry.get('date'))}." if registry
           else "These numbers are NOT checked against the Do Not Call list yet. Until they are, call only when their Google listing shows the same number: that makes it their business line.")
    rule = (f"Look before you call. Five times yes on their Google listing, then call: it says {esc(fx['one'])}, 10 or more reviews, 4.3 stars or better, a review from the last 12 months, "
            "and nobody writes that they took money and vanished. One no: next shop." + (" Before the first call: have the sample site open on your phone, the words promise one." if k else ""))
    return (f"<h2>{esc(fx['label'])}, nearest first ({len(rows)})</h2><p><b>{rule}</b></p><p class=warn>{reg}</p>"
            + ("".join(cards) or "<p>Nobody new to look at tonight.</p>"))


def sheet_text(rows: list) -> str:
    """the same shops as plain text, one a line, for copying in a chat and pasting on the Agency page: PRIVATE like the sheet (data/agency_bot/today.txt)"""
    clean = lambda s: re.sub(r"[|\s]+", " ", str(s or "")).strip()  # noqa: E731
    return "".join(" | ".join(x for x in (clean(L["name"]), clean(L.get("town")) or "Maryland", clean(L["phone"]), "in town" if L["miles"] < 1.5 else f"{L['miles']:.0f} miles", SITE_WORD[L["site"]],
                                          clean(L.get("website"))) if x) + "\n" for L in rows)


def public_name(L: dict, fx: dict) -> str:
    """a shop we are about to call is never named in the public file"""
    return f"A {fx['one']}" + (f" in {L['town']}" if L.get("town") else "") + " (name on your private sheet)"


def public_card(fx: dict | None, pool: list, state: dict, recs: dict, today: dt.date) -> dict:
    if not fx:
        return {"id": "all", "label": "Every trade"}
    mine = [L for L in pool if L.get("focus")]
    lane = {k: sum(1 for L in mine if L.get("site") == k) for k in LANES}
    return {"id": fx["id"], "label": fx["label"], "miles": MILES, "state": "Maryland", "shops": len(mine), **lane, "not_checked": sum(1 for L in mine if L.get("site") == "unknown"),
            "proven": sum(1 for L in mine if not why_not(L, recs, fx, today)), "to_look_at": len(look_first(pool, state, recs, today, 10 ** 6))}


def main() -> int:
    try:
        fx = setting()
    except ValueError as e:
        print(f"[NO] {e}")
        return 2
    print(f"The focus is {fx['label'].lower()}: Maryland, {MILES} miles around Frederick, nearest first, a draft only with proof of life." if fx else "No focus: every trade, best score first.")
    print("Change it in agency/focus.json: " + ", ".join(FOCUS) + " or all.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
