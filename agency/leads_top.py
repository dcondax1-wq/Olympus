"""TOP 100 PROSPECTS: ranked by points that each come from a dated fact (agency/leads_check.py), never from a guess.

    python -m agency.leads_check          look first (contacts nobody), then:
    python -m agency.leads_top            -> tools/web_public/agency/leads/top100.json + checked.json
    python -m agency.leads_top --second-look    only merges tools/hubs/localmap_lookup.py's finds into checked.json (no evidence needed)

checked.json is the one list of "they have a site after all". It only grows: today's look + the ones already in it + the second look. Then rebuild
the call lists: python tools/first_calls.py, python tools/bizpack_list.py, python -m agency.portal build.

Points, 100 at most, all shown on the page:
  need 45    their site is proven dead 45, certificate expired 40, a dated site: its checked problems added up (at most 38),
             no website on two maps and none found when we looked 30 (one map only 22), a working modern site 0
  worth 30   the trade on the map listing, on our own 1-10 scale (tools/lead_value.py), times 3: a judgement, said so on the page
  reach 15   phone 6, public business email 5, street address 2, opening hours 2
  sure 10    how sure the newest monthly map is that they are open (0 when it does not list them)
Left out before ranking: do-not-contact (always wins), chains, a working site, a site we could not check, the newest map says closed, a listing whose
name may be a person's own name. At most 20 of one trade so the list is not 100 roofers.
The public file has business name, town, trade, the public website and technical facts. Phone, email and street are NOT in it: the page joins them
on the phone from the town list that is already there. PC only: agency/suppress.txt and every other do-not-contact list applies on each build."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys

from . import bot as B
from . import leads_check as LC
from . import leadsfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public", "agency", "leads")
OUT = os.path.join(WEB, "top100.json")
CHECKED = os.path.join(WEB, "checked.json")
PORTAL = os.path.join(os.path.dirname(WEB), "portal", "checked.json")      # the same list beside the caller's page, which must stand alone
TRADE_CAP = 20
CREDITS = re.compile(r"\b(dds|dmd|md|phd|lcsw|lcsw-c|lcpc|lpc|esq|cpa|dc|od|do|rn|pt|lmt|dpm|dvm|psyd|np|aprn|crnp|dr|attorney|realtor|agent|law offices? of)\b\.?", re.I)
CHAINS = re.compile(r"\b(state farm|allstate|nationwide|farmers insurance|liberty mutual|geico|primerica|edward jones|keller williams|re/?max|coldwell|"
                    r"long (?:&|and) foster|century 21|h&r block|jackson hewitt|liberty tax|servpro|servicemaster|stanley steemer|roto-?rooter|mr\.? rooter|"
                    r"one hour heating|aire serv|molly maid|merry maids|two men and a truck|u-?haul|safelite|maaco|midas|meineke|mavis|ntb|jiffy lube|valvoline|"
                    r"firestone|goodyear|pep boys|autozone|advance auto|napa|o'?reilly|carmax|enterprise rent|hertz|avis|sherwin|benjamin moore|home depot|lowe'?s|"
                    r"trugreen|all tune|jackson hewitt|orkin|terminix|ups store|fedex|usps|aspen dental|labcorp|quest diagnostics|patient first|medstar|johns hopkins|kaiser|"
                    r"johnstone supply|ferguson|lennox|united refrigeration|public storage|extra space|cubesmart|bank of|wells fargo|western union|public school|"
                    r"county|city of|state of|u\.?s\.? )\b", re.I)


# very common first names: 'First Last Plumbing' carries a person's full name, so it stays off a public ranked list too
FIRST = set("""james john robert michael mike william bill david dave richard rick joseph joe thomas tom charles charlie chris christopher daniel dan matthew matt anthony
tony mark donald don steven steve stephen paul andrew andy joshua josh kenneth ken kevin brian george edward ed ronald ron timothy tim jason jeffrey jeff ryan jacob jake
gary nicholas nick nicklas eric jonathan stephen larry justin scott brandon benjamin ben samuel sam gregory greg frank alexander alex raymond ray patrick pat jack dennis jerry
tyler aaron jose henry adam douglas doug nathan peter zachary kyle walter harold carl jeremy keith roger gerald terry sean austin arthur lawrence jesse dylan bryan joe jordan
billy bruce albert willie gabriel logan alan juan wayne roy ralph randy eugene vincent russell louis philip bobby johnny bradley brad mary patricia jennifer linda elizabeth
barbara susan jessica sarah karen lisa nancy betty margaret sandra ashley kimberly kim emily donna michelle carol amanda melissa deborah stephanie rebecca sharon laura
cynthia kathleen amy angela shirley anna brenda pamela emma nicole helen samantha katherine christine debra rachel carolyn janet catherine maria heather diane ruth julie
olivia joyce virginia victoria kelly lauren christina joan evelyn judith megan andrea cheryl hannah jacqueline martha gloria teresa ann sara madison frances kathryn janice
jean alice julia judy sophia grace denise amber doris marilyn danielle beverly isabella theresa diana natalie brittany charlotte marie kayla alexis lori carlos luis jorge
miguel pedro manuel mehdi ali mohammed ahmed ted fred leon earl glenn dale norman marvin stan stanley clarence ernest phil craig""".split())


def full_name_inside(name: str) -> bool:
    toks = re.findall(r"[A-Za-z]+", str(name or ""))
    if len(toks) < 3 or toks[0].lower() not in FIRST or re.search(r"^\w+\s*(?:'s|,s|&|and\b)", name, re.I):
        return False
    i = 2 if len(toks[1]) == 1 else 1
    return toks[i].lower() not in B.BIZ_WORDS and toks[i].lower() not in ("s", "and", "the")


def may_be_a_person(name: str) -> bool:
    """a listing that is (or may be) only a person's name, with or without letters after it: never on a public ranked list"""
    n = str(name or "")
    if B.person_like(n):
        return True
    legal = {"llc", "inc", "pa", "pc", "p", "a", "c", "m", "d", "md", "dr", "and", "associates", "assoc", "group", "sons", "son", "co", "llp"}
    words = [t.lower() for t in re.findall(r"[A-Za-z']+", n)]
    plain = [t for t in words if t not in legal and t in B.BIZ_WORDS]
    if not plain and (re.search(r"\bM\.?\s?D\b|\bP\.?\s?[AC]\b\.?", n, re.I) or re.match(r"^[A-Z](?:[-.]?\s?[A-Z][a-z]*)?\.?\s+(?:[A-Z]\.?\s+)?[A-Z][a-z]+", n) and re.search(r"\b[A-Z]\.\s", n)):
        return True                                 # 'I-Ling S. Chen', 'J. Lee Krantz, M.d., P.a.', 'J F Kearney & Associates Pa': initials or letters after a name, no trade word
    m = re.match(r"^[A-Z][a-z]+\s+[A-Z]\.?\s+([A-Z][a-z]+)", n.strip())
    if (m and m.group(1).lower() not in B.BIZ_WORDS) or full_name_inside(n) or re.search(r"\b(dds|dmd|lcsw|lcpc|esq|dpm|dvm|psyd|crnp|aprn|phd)\b", n, re.I):
        return True
    if CREDITS.search(n):
        rest = re.sub(r"[,.]", " ", CREDITS.sub(" ", n))
        toks = [t for t in re.findall(r"[A-Za-z']+", rest) if t.lower() not in ("llc", "pa", "pc", "p", "a", "c", "s", "inc", "the")]
        return not any(t.lower() in (B.BIZ_WORDS - {"attorney", "law"}) for t in toks) or bool(re.search(r"law offices? of", n, re.I))
    return bool(re.match(r"^[A-Z][a-z]+,?\s+[A-Z][a-z]+(?:\s+[A-Z]\.?)?$", n.strip()) and not any(w.lower() in B.BIZ_WORDS for w in n.split()))


def d_words(ymd: str) -> str:
    try:
        d = dt.date.fromisoformat(str(ymd)[:10])
        return f"{d.strftime('%b')} {d.day}"
    except ValueError:
        return ""


def site_problems(s: dict, year: int) -> list:
    """[(points, code, plain sentence)] from one look at a home page; neutral wording, each one checkable by opening the page"""
    out = []
    if not s.get("phone_layout"):
        out.append((16, "phone", "The home page has no phone layout: on a phone the text is tiny"))
    if s.get("https") is False:
        out.append((12, "secure", "The address opens without a padlock (http), so browsers show 'Not secure'"))
    if s.get("year") and s["year"] <= year - 4:
        out.append((6, "year", f"The newest copyright year on the page is {s['year']}"))
    if s.get("old_code"):
        out.append((4, "code", "The page is built with code from before phones (old jQuery, frames or font tags)"))
    if not s.get("title"):
        out.append((4, "title", "The page has no title, so Google has no headline to show"))
    if not s.get("desc"):
        out.append((3, "desc", "The page has no description for Google to show"))
    if not s.get("tap_call"):
        out.append((3, "tap", "The phone number is not a tap-to-call link"))
    if s.get("secs") and s["secs"] > 4:
        out.append((3, "slow", f"The page took {s['secs']} seconds to start arriving when we looked"))
    if not s.get("ld"):
        out.append((1, "schema", "No business data for search engines (schema) on the page"))
    return sorted(out, key=lambda x: -x[0])


def named_like(h: str, name: str) -> bool:
    from tools import web_leads_overture as W
    return W.domain_is_theirs("https://" + h, name)


def judge(L: dict, e: dict, year: int) -> dict:
    """pure: one lead + its evidence -> {"kind": dead | cert | weak | none | ok | unknown, "need", "facts": [{t, d, s}], "codes", "url"}"""
    s, k, m = e.get("site") or {}, e.get("look") or {}, e.get("map") or {}
    if not s and k.get("url"):
        s = k.get("site") or {}
        s = {**s, "url": k["url"]}
    if s:
        h, d, src = B.host(s.get("url")), s.get("d"), "their home page"
        if s.get("up") is False and not named_like(h, L["name"]):
            return {"kind": "unknown", "need": 0, "facts": [{"t": f"{h} is gone, but the address does not look like theirs", "d": d, "s": "public DNS answer"}], "codes": [], "url": h}
        if s.get("up") is False:
            how = {"no such address": f"{h} no longer exists: the web address points nowhere, with or without www", "parked": f"{h} shows a parked or 'coming soon' page, not a site"}.get(
                s.get("how"), f"{h} answers with '{s.get('how')}' instead of a home page")
            return {"kind": "dead", "need": 45, "facts": [{"t": how, "d": d, "s": "public DNS answer" if s.get("how") == "no such address" else src}], "codes": ["dead"], "url": h}
        if s.get("up") is None:
            return {"kind": "unknown", "need": 0, "facts": [{"t": f"{h}: {s.get('how')}", "d": d, "s": src}], "codes": [], "url": h}
        if s.get("cert") == "expired":
            return {"kind": "cert", "need": 40, "facts": [{"t": f"The security certificate of {h} has expired: browsers show a full-page warning first", "d": d, "s": src}], "codes": ["cert"], "url": h}
        if not s.get("theirs"):
            return {"kind": "unknown", "need": 0, "facts": [{"t": f"{h} opens, but it shows neither their name nor their phone: we cannot say it is theirs", "d": d, "s": src}], "codes": [], "url": h}
        if LC.is_listing("https://" + h):
            return {"kind": "unknown", "need": 0, "facts": [], "codes": [], "url": ""}
        if s.get("thin"):
            return {"kind": "unknown", "need": 0, "facts": [{"t": f"{h} showed our check almost no text: we cannot judge it", "d": d, "s": src}], "codes": [], "url": h}
        P = site_problems(s, year)
        need = min(38, sum(p for p, _, _ in P))
        free = LC.free_builder("https://" + h)
        if free:
            need = min(38, need + 6)
            P.append((6, "free", f"The site sits on a free {free} address, not their own name"))
        big = any(c in ("phone", "secure") for _, c, _ in P)
        if need < 14 or not big:
            return {"kind": "ok", "need": 0, "facts": [{"t": f"{h} works and looks current to our check", "d": d, "s": src}], "codes": [], "url": h}
        return {"kind": "weak", "need": need, "facts": [{"t": t, "d": d, "s": src} for _, _, t in sorted(P, key=lambda x: -x[0])], "codes": [c for _, c, _ in P], "url": h}
    if k:
        two = bool(m.get("found")) and not m.get("site")
        tried = int(k.get("tried") or 0)
        if k.get("maybe"):
            return {"kind": "maybe", "need": 0, "facts": [{"t": f"{k['maybe']} carries their name, but we could not tell if it is theirs", "d": k.get("d"), "s": "public web"}], "codes": [], "url": k["maybe"]}
        F = [{"t": "No website on their map listing", "d": str(L["web"].get("checked") or ""), "s": "OpenStreetMap / Overture town list"}]
        if two:
            F.append({"t": "Still no website in the newest monthly map", "d": m["release"][:10], "s": "Overture Maps " + m["release"]})
        F.append({"t": f"We tried the {tried} most likely web address{'es' if tried != 1 else ''} and found no site of theirs" if tried else "Their name gives no likely web address to try", "d": k.get("d"),
                  "s": "public DNS + home page"})
        return {"kind": "none", "need": 30 if two and tried else 22, "facts": F, "codes": ["none"], "url": ""}
    return {"kind": "unknown", "need": 0, "facts": [], "codes": [], "url": ""}


def points(L: dict, J: dict, e: dict) -> dict:
    m = e.get("map") or {}
    conf = float(m.get("conf") or 0) if m.get("found") else 0
    return {"need": J["need"], "worth": int(L["value"]) * 3,
            "reach": (6 if L["phone10"] else 0) + (5 if L["email"] else 0) + (2 if re.match(r"\d+\w?\s+\S+", L["street"] or "") else 0) + (2 if L["hours"] else 0),
            "sure": 10 if conf >= .9 else 7 if conf >= .75 else 4 if conf >= .6 else 2 if conf > 0 else 0}


NOT_LOCAL = re.compile(r"\b(trustees|welfare fund|pension|union local|bar assn|bar association|foundation|fdn|association|assn|health partners)\b|\.(com|net|org)\b", re.I)
# looked up by hand on 12-26: could not confirm they are still open
LOOKED_UP = {"dentistry with love"}


def leave_out(L: dict, e: dict, blocks: dict, state: dict) -> str:
    """'' = rank it. The do-not-contact list is asked first and always wins."""
    x = B.excluded(L, blocks, state)
    if x:
        return x
    if CHAINS.search(L["name"]):
        return "chain"
    if NOT_LOCAL.search(L["name"]):
        return "a fund, an association or a web company"
    if L["name"].strip().lower() in LOOKED_UP:
        return "could not confirm they are open"
    if may_be_a_person(L["name"]):
        return "the name may be a person's own name"
    st = str((e.get("map") or {}).get("status") or "")
    if st and st not in ("open", "None"):
        return "closed on the newest map"
    return ""


def build(leads: list, ev: dict, today: dt.date, blocks: dict, state: dict | None = None, top: int = 100, cap: int = TRADE_CAP, online=()) -> tuple:
    """pure -> (top100 doc, checked doc). blocks = agency/bot.blocklists(), online = ids another look found a working site for"""
    E, rel = ev.get("leads") or {}, ev.get("release") or ""
    out_n, kinds, pool, sites, bk = {}, {}, [], {}, B.book()
    for L in leads:
        e = E.get(L["id"])
        if not e:
            out_n["not checked"] = out_n.get("not checked", 0) + 1
            continue
        J = judge(L, e, today.year)
        kinds[J["kind"]] = kinds.get(J["kind"], 0) + 1
        found = bool((e.get("look") or {}).get("url"))
        newsite = bool(not L.get("raw_site") and (e.get("site") or {}).get("up") and (e.get("site") or {}).get("theirs"))
        if (found or newsite) and J["url"]:
            sites[L["id"]] = {"url": J["url"], "d": ev.get("checked"), "how": (e.get("look") or {}).get("how") or "listed on the newest map; the page shows their name or phone"}
        x = leave_out(L, e, blocks, state or {})
        if not x and L["id"] in online and J["kind"] != "weak":
            x = "their site works"
        if not x:
            x = {"ok": "their site works", "unknown": "could not check their site", "maybe": "may have a website, look yourself"}.get(J["kind"], "")
        if x:
            out_n[x] = out_n.get(x, 0) + 1
            continue
        P = points(L, J, e)
        pool.append((L, e, J, P, sum(P.values())))
    pool.sort(key=lambda r: (-r[4], -r[3]["need"], -r[3]["sure"], B.rank_key({"score": 0, "id": r[0]["id"]})))
    rows, per, held, hosts = [], {}, 0, set()
    for L, e, J, P, s in pool:
        if len(rows) >= top:
            break
        if J["url"] and J["url"] in hosts:
            continue
        if per.get(L["trade"], 0) >= cap:
            held += 1
            continue
        per[L["trade"]] = per.get(L["trade"], 0) + 1
        if J["url"]:
            hosts.add(J["url"])
        facts = list(J["facts"])
        m = e.get("map") or {}
        if m.get("found"):
            facts.append({"t": "Listed as open on the newest monthly map" if m.get("status") == "open" else "On the newest monthly map", "d": rel[:10], "s": f"Overture Maps {rel}, {round(100 * m.get('conf', 0))}% sure it exists"})
        else:
            facts.append({"t": "Not on the newest monthly map: check they are still open", "d": rel[:10], "s": f"Overture Maps {rel}"})
        pk = B.package_for({"site": "none", "verdict": "none"}, bk)
        rows.append({"rank": len(rows) + 1, "id": L["id"], "name": L["name"], "town": L["town"], "trade": L["trade"], "kind": J["kind"], "url": J["url"],
                     "codes": J["codes"], "score": s, "p": P, "facts": facts, "has": {"phone": bool(L["phone10"]), "email": bool(L["email"]), "street": bool(re.match(r"\d+\w?\s+\S+", L["street"] or "")), "hours": bool(L["hours"])},
                     "pkg": {"name": pk["name"], "setup": pk["setup"], "monthly": pk["monthly"]}})
    nu = bk.get("no_upfront") or {}
    doc = {"v": 1, "kind": "leads-top100", "checked": ev.get("checked"), "release": rel, "looked_at": len(E), "kinds": kinds, "ranked": len(pool), "left_out": dict(sorted(out_n.items(), key=lambda x: -x[1])),
           "trade_cap": cap, "held_by_cap": held, "no_upfront": {"monthly": nu.get("monthly"), "months": nu.get("months")}, "had_a_site": len(sites),
           "dnc": {"where": "applied when this list was built and again on your phone", "entries": sum(len(blocks.get(k) or ()) for k in ("ids", "phones", "names", "domains")), "registry": (blocks.get("registry") or {}).get("date") or ""},
           "credit": "Business data (c) OpenStreetMap contributors (ODbL) and Overture Maps Foundation (CDLA-Permissive-2.0 / ODbL)", "leads": rows}
    chk = {"v": 1, "kind": "leads-checked", "checked": ev.get("checked"), "about": "listings the maps show without a website that have one after all (their phone or name is on the page)", "sites": dict(sorted(sites.items()))}
    return doc, chk


def caller_errors(leads: list, ev: dict) -> dict:
    """the caller portal's first 600 against today's look: whose first line would be wrong now"""
    out, E = {"asked": 0, "has_site": 0, "back_up": 0, "not_sure": 0, "sites": {}}, ev.get("leads") or {}
    for L in leads:
        e = E.get(L["id"])
        if not e:
            continue
        out["asked"] += 1
        J = judge(L, e, int(str(ev["checked"])[:4]))
        if J["kind"] in ("ok", "weak"):
            out["back_up" if L["lane"] == "site_down" else "has_site"] += 1
            out["sites"][L["id"]] = {"url": J["url"], "d": ev["checked"], "how": "the address on the caller list opens again and shows their name or phone" if L["lane"] == "site_down" else (e.get("look") or {}).get("how") or "listed on the newest map"}
        elif J["kind"] in ("unknown", "maybe"):
            out["not_sure"] += 1
    return out


def merge_sites(chk: dict, old: dict | None, second: dict) -> dict:
    """a site once seen stays on the list: today's look first, then the earlier one, then the second look"""
    s = dict(chk.get("sites") or {})
    for more in ((old or {}).get("sites") or {}, second):
        for lid, v in more.items():
            if lid not in s or (v.get("url") and not s[lid].get("url")):
                s[lid] = v
    out = {**chk, "about": "listings the maps show without a website, or with a dead one, that have a working one after all", "sites": dict(sorted(s.items()))}
    if (old or {}).get("callers") and "callers" not in out:
        out["callers"] = old["callers"]
    return out


def write(p: str, d: dict) -> None:
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")


def problems(doc: dict) -> list:
    """what must never be in the public file"""
    bad = [str(x) for x in B.public_problems(doc)]
    for r in doc["leads"]:
        if may_be_a_person(r["name"]):
            bad.append("person name " + r["id"])
        if any(not f.get("d") for f in r["facts"]):
            bad.append("a fact without a date " + r["id"])
        if sum(r["p"].values()) != r["score"]:
            bad.append("points do not add up " + r["id"])
    return bad


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="rank the 100 best prospects from checked facts (contacts nobody)")
    ap.add_argument("--evidence", default=LC.OUT)
    ap.add_argument("--callers", default=LC.OUT.replace(".json", "_callers.json"), help="python -m agency.leads_check --callers: the caller portal's first 600")
    ap.add_argument("--state", default=os.path.join(ROOT, "data", "agency_bot", "state.json"))
    ap.add_argument("--second-look", action="store_true", help="only merge the second look into checked.json")
    a = ap.parse_args(argv)
    old, second = B.rj(CHECKED, {}) or {}, leadsfile.second_look(leadsfile.every_row())
    if a.second_look:
        chk = merge_sites({**old, "sites": {}}, old, second)
        for p in (CHECKED, PORTAL):
            write(p, chk)
        print(f"  [OK] {len(chk['sites'])} listings have a site after all ({len(second)} from the second look)")
        return 0
    ev = B.rj(a.evidence, {}) or {}
    if not ev.get("leads"):
        print("  [FIX] no evidence yet: run python -m agency.leads_check first (a few minutes, contacts nobody)")
        return 1
    doc, chk = build(LC.candidates(), ev, dt.date.fromisoformat(ev["checked"]), B.blocklists(), B.rj(a.state, {}) or {}, online=set(old.get("sites") or {}) | set(second))
    cev = B.rj(a.callers, {}) or {}
    if cev.get("leads"):
        wrong = caller_errors(LC.caller_leads(), cev)
        for lid, v in wrong["sites"].items():
            chk["sites"].setdefault(lid, v)
        chk["callers"] = {k: wrong[k] for k in ("asked", "has_site", "back_up", "not_sure")}
        print(f"  the caller list's first {wrong['asked']}: {wrong['has_site']} marked 'no website' have one, {wrong['back_up']} marked 'site is down' are up again, {wrong['not_sure']} could not be told")
    chk = merge_sites(chk, old, second)
    bad = problems(doc)
    if bad:
        keep = {b.split(".leads[")[1].split("]")[0] for b in bad if ".leads[" in b}
        doc["leads"] = [r for i, r in enumerate(doc["leads"]) if str(i) not in keep]       # a name that looks like an address or a number: dropped, never shown
        for i, r in enumerate(doc["leads"], 1):
            r["rank"] = i
        bad = problems(doc)
    if bad:
        print("  [FIX] nothing written, the public file would hold:", bad[:5])
        return 1
    for p, d in ((OUT, doc), (CHECKED, chk), (PORTAL, chk)):
        write(p, d)
    by = {}
    for r in doc["leads"]:
        by[r["kind"]] = by.get(r["kind"], 0) + 1
    print(f"  [OK] {len(doc['leads'])} prospects ranked out of {doc['looked_at']} checked: {by}; {len(chk['sites'])} 'no website' listings do have one -> {os.path.relpath(OUT, ROOT)}")
    print("  left out:", doc["left_out"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
