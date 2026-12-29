"""Counts per trade around Frederick, MD (counts only, no shop is named). Run: python research/night1228/ag-industry/count.py
Needs: pip install duckdb, and the newest map: agency.bot._overture_file(W, AREAS['wide'], ...) -> scratch/overture/places_<release>_60mi.parquet"""
import collections, glob, json, os, re, sys
import duckdb
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
from tools.web_leads_overture import NOT_THEIRS  # noqa: E402
HERE = os.path.dirname(os.path.abspath(__file__))
MD_CODES = ("301", "240", "227", "410", "443", "667")   # Maryland area codes (the Do Not Call list is free for 5 a year)
MILES = 35                    # about an hour's drive in a straight line (our estimate, not a routing result)
# trade -> (Overture categories, words in the name)
T = collections.OrderedDict([
    ("roofing", (r"^roofing$|gutter_service|siding", r"\broof(s|ing|ers?)?\b")),
    ("hvac", (r"^hvac_service$", r"\b(hvac|heating|air conditioning|cooling)\b")),
    ("plumbing", (r"^plumbing$", r"\bplumb(ing|ers?)\b")),
    ("electrical", (r"^electrician$", r"\belectric(al|ians?)\b")),
    ("tree", (r"^tree_service$", r"\btree (service|care|expert|removal|company|work)s?\b|\barborists?\b")),
    ("landscaping", (r"^landscaping$|^lawn_care|^gardener$|landscape_architect|lawn_service", r"\b(landscap\w+|lawn\w*|hardscap\w+)\b")),
    ("decks_fence", (r"fence_and_gate|deck_and_railing|^patio", r"\b(decks?|fenc(e|es|ing)|patios?)\b")),
    ("remodeling", (r"kitchen_remodel|bathroom_remodel|^kitchen_and_bath|remodel|^carpenter$", r"\b(remodel\w*|renovations?|kitchens?|baths?|basements?|home improvements?)\b")),
    ("concrete_paving", (r"masonry_concrete|paving_contractor|concrete|masonry", r"\b(concrete|masonry|paving|asphalt|sealcoat\w*)\b")),
    ("painting", (r"^painting$|^painter", r"\bpaint(ing|ers?)\b")),
    ("restoration", (r"damage_restoration|water_damage|fire_damage|mold", r"\b(restoration|water damage|mold)\b")),
    ("pool", (r"pool_cleaning|swimming_pool_service|pool_and_hot_tub|pool_and_spa|hot_tub", r"\bpools?\b(?!.*\b(club|swim|community|association|hoa|park)\b)")),
    ("cleaning", (r"home_cleaning|^cleaning_service$|carpet_cleaning|window_washing|pressure_washing|office_cleaning|janitorial", r"\b(cleaning|maids?|janitorial|power ?wash\w*|pressure wash\w*)\b")),
    ("garage_door", (r"garage_door_service", r"\bgarage doors?\b")),
    ("pest", (r"pest_control", r"\b(pest|termite|exterminat\w+)\b")),
    ("med_spa", (r"^medical_spa$|^aesthetician$", r"\bmed(ical)? ?spa\b|\baesthetics?\b")),
    ("dental", (r"dentist|dental_clinic|orthodont|endodont|periodont|oral_surg", r"\b(dental|dentistry|dds|orthodontics?)\b")),
    ("law", (r"_law$|attorney_or_law_firm|^lawyer|legal_service", r"\b(law (office|firm|group)s?|attorneys?)\b")),
    ("auto_repair", (r"^automotive_repair$|auto_body_shop|brake_service|transmission|tire_dealer|engine_repair", r"\b(auto (repair|service|body|care)|automotive|collision)\b")),
    ("auto_detailing", (r"auto_detailing", r"\bdetail(ing|ers?)\b")),
])
# not the buyer: supply houses, unions, schools
BAD = re.compile(r"\b(supply|supplies|wholesale|distribut\w+|school|union|local \d+|association|academy|church|museum|park|home depot|lowe'?s|sherwin)\b", re.I)
STORE = re.compile(r"store|supplier|wholesale|manufactur|school|restaurant|church|park|b2b_", re.I)


def own_site(ws):
    return [w for w in (ws or []) if w and not any(x in w.lower() for x in NOT_THEIRS)]


def load():
    p = sorted(glob.glob(os.path.join(ROOT, "scratch", "overture", "places_*_60mi.parquet")))[-1]
    c = duckdb.connect()
    q = f"""select * from (select id,name,websites,phones,cat,tax,region,town,brand_wd,confidence,operating_status,lat,lon,
      3959*acos(least(1,sin(radians(39.4143))*sin(radians(lat))+cos(radians(39.4143))*cos(radians(lat))*cos(radians(lon+77.4105)))) mi
      from read_parquet('{p}')) where mi<={MILES} and name is not null"""
    cur = c.execute(q)
    cols = [d[0] for d in cur.description]
    return os.path.basename(p), [dict(zip(cols, r)) for r in cur.fetchall()]


def trade_of(r):
    """category first; the name only decides when the category is a general one (contractor, home service...)"""
    tax = (r["tax"] or "").split(">")[-1].strip()
    for t, (cx, _) in T.items():
        if re.search(cx, tax):
            return t
    if STORE.search(tax) or STORE.search(r["cat"] or ""):
        return None
    if (r["cat"] or "") in ("home_service", "building_or_construction_service", "professional_service", "technical_service", "automotive_service", "wellness_service", "b2b_service", ""):
        for t, (_, nx) in T.items():
            if re.search(nx, r["name"], re.I):
                return t
    return None


def rows():
    rel, R = load()
    seen, out = set(), []
    for r in sorted(R, key=lambda r: -(r["confidence"] or 0)):
        if (r["operating_status"] or "").endswith("closed") or r["brand_wd"] or BAD.search(r["name"]) or (r["confidence"] or 0) < 0.5:
            continue
        t = trade_of(r)
        if not t:
            continue
        ph = re.sub(r"\D", "", str((r["phones"] or [""])[0]))[-10:]
        k = ph if len(ph) == 10 else (r["name"].lower(), r["town"])
        nm = re.sub(r"\b(llc|inc|co|corp|company|ltd)\b|[^a-z0-9]", "", r["name"].lower())
        if k in seen or nm in seen:          # one shop once: same phone, or same name
            continue
        seen.update((k, nm))
        r.update(trade=t, ac=ph[:3], phone=len(ph) == 10, toll=ph[:3] in ("800", "888", "877", "866", "855", "844", "833"), site=own_site(r["websites"]))
        out.append(r)
    return rel, out


def main():
    rel, R = rows()
    big = collections.Counter(w.split("/")[2].replace("www.", "") for r in R for w in r["site"][:1] if "//" in w)
    res = collections.OrderedDict()
    for t in T:
        x = [r for r in R if r["trade"] == t]
        md = [r for r in x if "MD" in (r["region"] or "")]
        ph = [r for r in x if r["phone"]]
        res[t] = dict(all=len(x), maryland=len(md), with_phone=len(ph), no_site=sum(not r["site"] for r in ph),
                      no_site_pct=round(100 * sum(not r["site"] for r in ph) / max(1, len(ph))),
                      md_no_site=sum(not r["site"] for r in md if r["phone"]), within_20mi=sum(r["mi"] <= 20 for r in x), md_callable=sum(r["phone"] and r["ac"] in MD_CODES for r in md),
                      multi_location=sum(1 for r in ph if r["site"] and "//" in r["site"][0] and big[r["site"][0].split("/")[2].replace("www.", "")] > 3))
    ag = 0
    rl, A = load()
    ag = {k: sum(1 for r in A if (r["tax"] or "").split(">")[-1] == k and not (r["operating_status"] or "").endswith("closed") and (r["confidence"] or 0) >= .5)
          for k in ("marketing_agency", "advertising_agency", "web_designer", "b2b_marketing_consultant")}
    # the repo's own no-website lists (town + county files)
    from agency import bot
    L = []
    for f in glob.glob(os.path.join(ROOT, "tools/web_public/agency/leads/towns/*.json")) + glob.glob(os.path.join(ROOT, "research/web_leads/counties/*.json")):
        L += json.load(open(f, encoding="utf-8"))["leads"]
    repo, seen = collections.Counter(), set()
    for l in L:
        v = (l.get("web") or {}).get("verdict")
        if v == "has_site" or l.get("id") in seen:
            continue
        seen.add(l.get("id"))
        try:
            if bot.meters(39.4143, -77.4105, float(l["lat"]), float(l["lon"])) > MILES * 1609.344:
                continue
        except (KeyError, TypeError, ValueError):
            continue
        t = trade_of(dict(name=l.get("name") or "", cat="home_service" if l.get("niche") in ("contractor", "trades") else "", tax=str(l.get("category") or "").replace(" ", "_")))
        if t:
            repo[(t, v)] += 1
    for t in res:
        res[t]["repo_list_none"] = repo[(t, "none")]
        res[t]["repo_list_down"] = repo[(t, "site_down")]
    json.dump(dict(release=rel, miles=MILES, note="shops with a phone, open, not a chain, map confidence 0.5+, one per phone number; 'no_site' = the map knows none (not proof)", agencies_same_area=ag, trades=res),
              open(os.path.join(HERE, "counts.json"), "w"), indent=1)
    print(rel, ag)
    h = list(next(iter(res.values())))
    print("trade".ljust(16), *[x[:11].rjust(11) for x in h])
    for t, v in res.items():
        print(t.ljust(16), *[str(v[x]).rjust(11) for x in h])


if __name__ == "__main__":
    main()
