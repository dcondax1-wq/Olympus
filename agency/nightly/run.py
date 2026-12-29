"""THE NIGHTLY WEBSITE MAKER: from proven shops to "5 new websites ready" on the Agency page.

    python -m agency.nightly.run pick                     tonight's candidates (names, towns, ids) for a quick web search
    python -m agency.nightly.run make [--reject id,id]    build, check and publish 5 (a rejected business is never offered again)
    python -m agency.nightly.run swap <code> <why>        throw one of tonight's away and build the next best in its place
    python -m agency.nightly.run decide "keep a b skip c" the owner's choices (the line the page copies for him)
    python -m agency.nightly.run retire                   drafts of shops without proof of life leave the page (files stay)
    python -m agency.nightly.run redo [codes]             build drafts again under the same address (new look, better facts)
    python -m agency.nightly.run status

It reads data/agency_bot/leads.json (tools/agency_bot.py writes it, private) and writes
  tools/web_public/agency/f/<8 letters>/index.html     the draft (the only public place a shop's phone may stand)
  tools/web_public/agency/nightly/data.json            what the page shows: no phone, no email, no street
  tools/web_public/agency/nightly/<code>-p.webp, -c.webp   the two small pictures
  data/agency_bot/websites.json                        the private twin with the phone numbers
NOTHING here sends, calls, signs up or pays. Rules: only shops with PROOF OF LIFE (agency/nightly/proof.py, proven.json), fewer if fewer pass; a do-not-contact list always wins; no business twice; no draft for a name that looks like a
person; a draft that fails any check is deleted, not repaired; at most 9 MB of new files in 7 days.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile

from agency import bot as B
from agency.nightly import flag as FL
from agency.nightly import looks as LK
from agency import focus as F  # noqa: E402
from agency.nightly import proof as PR
from agency.nightly import words as W

WEB = os.path.join(B.ROOT, "tools", "web_public", "agency")
CHECK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "check.cjs")
WEEK_CAP = 9_000_000
OPEN_DAYS = 7          # an undecided draft leaves the page after a week
SKIP_DAYS = 30         # a skipped one is deleted after 30 days
OLD_DAYS = 120         # an undecided one is deleted after 120 days (say "keep" for every draft you show somebody)
ABC = "abcdefghijkmnpqrstuvwxyz23456789"
LABEL = {"roofing": "Roofing", "hvac": "Heating and cooling", "plumbing": "Plumbing", "electrical": "Electrical", "remodel": "Remodeling",
         "painting": "Painting", "landscaping": "Landscaping", "auto": "Auto repair", "decks": "Decks", "detailing": "Car detailing", "dental": "Dentist", "salon": "Hair salon", "barber": "Barber", "restaurant": "Restaurant"}
IDEA = {"storm-slate": "Lay the shingles before the rain", "storm-red": "Lay the shingles before the rain", "decks": "Pull the tape, the deck grows", "smile": "Tap the food, hear what the tooth is saying", "chair": "Spin the chair, the shop wakes up", "gloss": "Slide the light, find the swirls", "storm": "Slide the storm off the roof", "dial": "Turn the heat up", "asks": "Tap what is wrong, get what to do", "switch": "One switch lights the house",
        "pencil": "Pull the drawing off the finished room", "seasons": "Four seasons, one yard", "poster": "Their name, wall to wall", "swatch": "Tap a color, the room changes",
        "arch": "A two-minute brushing clock made of teeth", "flood": "Turn the valve, the room drains", "house": "Turn the dial, the cold house warms up", "dash": "Turn the key, the warning light explains itself", "comb": "Comb the hair on the screen", "table": "Pick the hour, the room goes from noon to night"}
NEVER = "Nothing was sent. Nobody was called. You decide."


class Paths:
    def __init__(self, web=WEB, priv=B.PRIVATE_DIR):
        self.web, self.priv = web, priv
        self.f, self.out = os.path.join(web, "f"), os.path.join(web, "nightly")
        self.doc, self.leads, self.sheet = os.path.join(self.out, "data.json"), os.path.join(priv, "leads.json"), os.path.join(priv, "websites.json")
        self.proven, self.focus = PR.FILE, F.FILE


def load(P) -> dict:
    d = B.rj(P.doc) or {}
    if d.get("kind") != "agency-nightly":
        d = {"v": 1, "kind": "agency-nightly", "items": [], "used": [], "bytes": []}
    return d


def days(a: str, b: dt.date) -> int:
    try:
        return (b - dt.date.fromisoformat(str(a)[:10])).days
    except ValueError:
        return 0


# ------------------------------------------------------------------------------------------------ who
def odd_name(n: str) -> bool:
    """phone-book style names ('Smith O Chris Plumbing', 'Socash Painting Ron'): the shop would not call itself that"""
    t = re.findall(r"[A-Za-z']+", n)
    if not t or len(n) > 38 or len(n) < 5 or re.search(r"\d{3}|[/@#]|\.com", n):
        return True
    if t[-1].lower() not in B.BIZ_WORDS | {"hvac", "pros", "pro", "guys", "works", "renovations", "landscapes", "landscapers", "remodelers", "roofs", "lawns", "conditioning"}:
        return True
    lead = [x for x in t if x.lower() not in B.BIZ_WORDS]
    return bool(re.search(r"^[A-Z][a-z]+ [A-Z] [A-Z][a-z]+ ", n)) or len(lead) > 4


def candidates(P, d, today, reject=(), limit=4000) -> list:
    """only shops with PROOF OF LIFE (agency/nightly/proof.py): a phone and a place on the map are not a reason to call anybody"""
    pool = (B.rj(P.leads) or {}).get("leads") or []
    used = {x[0] for x in d["used"]} | set(reject)
    names = {B.name_key(x[2]) for x in d["used"] if len(x) > 2}
    blocks, state = B.blocklists(), B.rj(os.path.join(P.priv, "state.json")) or {}
    out, fx = [], F.setting(path=P.focus)                                      # agency/focus.json: one trade, nearest first
    rows = PR.leads(pool, today, P.proven)
    if fx:
        rows = sorted((L for L in rows if L["key"] == fx["key"]), key=lambda L: L.get("miles") if L.get("miles") is not None else 999)
    for L in rows:
        ids = {L["id"], *(L["proof"].get("also") or [])}
        if ids & used or B.name_key(L["clean"]) in names or B.excluded({**L, "also": list(ids)}, blocks, state):
            continue
        if any(((state.get("leads") or {}).get(i) or {}).get("stage") in ("lost", "skipped", "won", "dnc") for i in ids):
            continue
        out.append(L)
    return out[:limit]


def name_taken(L) -> str:
    """'' = no website found under their likely addresses. A living address we cannot rule out counts as 'maybe theirs': next business please."""
    if L["site"] != "none":
        return ""
    known = set((L.get("proof") or {}).get("ruled_out") or [])                 # looked at by hand: another business, or an empty page
    full = [x[:-4] for x in B.guess_domains(L["clean"])[:2]]
    town = re.sub(r"[^a-z]", "", L["town"].lower())
    for h in [f + e for f in full for e in (".com", ".net")] + [f + town + ".com" for f in full[:1]]:
        if h in known:
            continue
        gone = B.dns_gone(h)
        if gone is not True:
            return h if gone is False else "could not look up " + h
    return ""


def choose(P, d, today, reject, n, say=print, have=()) -> list:
    """the n best proven shops, at most two per town, and no address of theirs that already answers"""
    out, towns = [], [x["town"] for x in have]
    for L in candidates(P, d, today, reject):
        if len(out) >= n:
            break
        if towns.count(L["town"]) >= 2:
            continue
        h = name_taken(L)
        if h:
            say(f"  passed over {L['clean']} ({L['town']}): {h}" + (" exists, maybe theirs" if " " not in h else ""))
            continue
        out.append(L)
        towns.append(L["town"])
    if len(out) < n:
        say(f"  only {len(out)} of {n}: no other shop has proof of life. More: python -m agency.nightly.proof find <towns>")
    return out


# ------------------------------------------------------------------------------------------------ what
def near(P, L) -> list:
    if L.get("lat") is None:
        return []
    t = {}
    for x in (B.rj(P.leads) or {}).get("leads") or []:
        if x.get("lat") is not None and x.get("town") and x.get("state") == L.get("state"):
            t.setdefault(x["town"], []).append((x["lat"], x["lon"]))
    c = [(B.meters(L["lat"], L["lon"], sorted(p[0] for p in v)[len(v) // 2], sorted(p[1] for p in v)[len(v) // 2]) / 1609.344, k) for k, v in t.items()
         if len(v) >= 4 and re.fullmatch(r"[A-Z][A-Za-z .'\-]{3,20}", k) and k.lower() != L["town"].lower()]
    return [k for m, k in sorted(c) if m <= 18][:6]


OWN = ("services", "one", "photos", "ways", "ways_head", "hero", "last", "faq", "makes", "tint")      # what a proven record may say on its own page


def idea(look):
    return IDEA.get(look) or IDEA[look.split("-")[0]]


def look_for(d, L, tonight) -> tuple:
    past = [i["look"] for i in d["items"]]
    flag = [k for k in FL.looks_for(L["key"])]                                        # the flagship look of the trade, the variant seen longest ago
    if flag:
        k = min([k for k in flag if k not in tonight] or flag, key=lambda x: (past.count(x), flag.index(x)))
        return k, past.count(k)
    ok = [k for k in W.TRADES[L["key"]]["looks"] if k not in tonight] or (list(W.TRADES[L["key"]]["looks"]) if W.TRADES[L["key"]].get("visit") else [k for k in LK.LOOKS if k not in tonight and k in ("asks", "poster")] or ["poster"])
    k = min(ok, key=lambda x: (past.count(x) if x in past else -1, ok.index(x)))
    return k, past.count(k)


HELLO = "Hi, this is [your name], I build websites for local shops. This is a sales call, can I have twenty seconds?"      # docs/COLD_CALLING_RULES.md part 9
OFFER = "I already made you a first page, want to see it?"


def why_say(L) -> tuple:
    p = L["proof"]
    why = [p["reason"], f"{p['stars']} stars from {p['reviews']} reviews, the newest {p.get('newest_as_shown') or p['newest']} (looked up {p['seen']})."]
    why += ["People praise: " + ", ".join(p["praise"][:3]) + "."] if p.get("praise") else []
    why += ["Best hour: " + p["best_hour"]] if p.get("best_hour") else []
    why += ["Before you call: " + p["open_question"]] if p.get("open_question") else []
    return why, [HELLO, p["fact"], OFFER]


def build(P, d, L, tonight_looks, today, code="") -> dict:
    new = not code
    while not code or (new and os.path.exists(os.path.join(P.f, code))):
        code = "".join(secrets.choice(ABC) for _ in range(8))
    look, seed = look_for(d, L, tonight_looks)
    p = L["proof"]
    look, seed = p.get("look") or look, p.get("seed", seed)
    biz = {"name": L["clean"], "trade": L["key"], "town": L["town"], "state": L.get("state") or "", "phone10": L["phone10"], "phone": B.fmt_phone(L["phone10"]),
           "week": week(L.get("hours")), "towns": near(P, L), "seed": seed, "proven": True, **{k: p[k] for k in OWN if p.get(k)}}
    os.makedirs(os.path.join(P.f, code), exist_ok=not new)
    B.wt(os.path.join(P.f, code, "index.html"), LK.page(biz, look))
    pk, (why, say) = B.package_for({**L, "verdict": "no_site"}, {"packages": {x["id"]: x for x in (B.rj(os.path.join(B.ROOT, "agency", "pricebook.json")) or {}).get("packages") or []}}), why_say(L)
    return {"code": code, "id": L["id"], "name": L["clean"], "town": L["town"], "state": biz["state"], "trade": LABEL[L["key"]], "trade_key": L["key"], "site": L["site"],
            "look": look, "idea": idea(look), "url": f"f/{code}/", "why": why, "say": say, "setup": pk.get("setup"), "monthly": pk.get("monthly"), "day": today.isoformat(),
            "_phone": biz["phone"], "_phone10": L["phone10"]}


def week(raw):
    if not raw:
        return None
    try:
        from agency import hours as H
        w = H.parse(raw)
        return w["week"] if w.get("ok") and any(w["week"]) else None
    except Exception:  # noqa: BLE001 - hours we cannot read are left for the owner of the shop to tell
        return None


# ------------------------------------------------------------------------------------------------ check
def judge(P, items, shots) -> dict:
    """{code: [problems]}: the browser's findings (4 screens) + the words"""
    jobs = [{"id": i["code"], "path": i["url"], "name": i["name"], "phone10": i["_phone10"], "shots": os.path.join(shots, i["code"])} for i in items]
    for j in jobs:
        os.makedirs(j["shots"], exist_ok=True)
    jf, of = os.path.join(shots, "jobs.json"), os.path.join(shots, "out.json")
    B.wj(jf, jobs)
    r = subprocess.run(["node", CHECK, P.web, jf, of], capture_output=True, text=True, timeout=60 + 45 * len(jobs))
    if r.returncode or not os.path.exists(of):
        raise SystemExit("[STOP] the checker did not run: " + (r.stderr or r.stdout)[-300:])
    res, out = B.rj(of), {}
    for i in items:
        v = res.get(i["code"]) or [{"view": "?", "bad": ["not checked"]}]
        bad = [f"{x['view']}: {b}" for x in v for b in x["bad"]]
        text = next((x["text"] for x in v if x.get("text")), "")
        bad += ["words: " + str(s) for s in B.slop_problems(text)[:3]]
        if i["town"] not in text:
            bad.append("words: the town is missing")
        if re.search(r"[\w.]+@[\w-]+\.\w+", text) or re.search("[\u2013\u2014]", text):
            bad.append("words: an email or a long dash")
        if len(v) < 4:
            bad.append("not every screen was checked")
        i["check"] = {"screens": len(v), "seconds": round((v[0].get("lcp") or 0) / 1000, 1), "kb": v[0].get("kb")}
        out[i["code"]] = bad
    return out


def keep_pictures(P, i, shots) -> int:
    from PIL import Image
    n = 0
    os.makedirs(P.out, exist_ok=True)
    for src, tag, w, q in (("phone", "p", 390, 58), ("computer", "c", 960, 60)):
        im = Image.open(os.path.join(shots, i["code"], src + ".jpg")).convert("RGB")
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        fn = os.path.join(P.out, f"{i['code']}-{tag}.webp")
        im.save(fn, quality=q, method=6)
        n += os.path.getsize(fn)
    return n


def drop(P, code, pictures_only=False):
    if not re.fullmatch(r"[a-z2-9]{8}", code):
        return
    for t in "pc":
        f = os.path.join(P.out, f"{code}-{t}.webp")
        if os.path.exists(f):
            os.remove(f)
    folder = os.path.join(P.f, code)
    if not pictures_only and os.path.isdir(folder) and 'content="agency-nightly' in open(os.path.join(folder, "index.html"), encoding="utf-8").read():
        shutil.rmtree(folder)                                                    # only ever a draft this machine made


# ------------------------------------------------------------------------------------------------ keep house
def tidy(P, d, today):
    left = []
    for i in d["items"]:
        n, st = days(i["day"], today), i.get("choice")
        if st == "keep":
            left.append(i)
            continue
        if n > (SKIP_DAYS if st == "skip" else OLD_DAYS):
            drop(P, i["code"])
            continue
        if (st == "skip" or n > OPEN_DAYS) and not i.get("rested"):
            drop(P, i["code"], pictures_only=True)
            i["rested"] = today.isoformat()
        left.append(i)
    d["items"] = left
    d["bytes"] = [b for b in d["bytes"] if days(b[0], today) <= 7]


def publish(P, d, today, leads_n=None) -> int:
    d["items"].sort(key=lambda i: (i["day"], i.get("rank", 0)), reverse=True)
    tonight = [i for i in d["items"] if i["day"] == max((x["day"] for x in d["items"]), default="") and i.get("choice") != "skip"]
    d.update({"made": B.now_iso(), "day": tonight[0]["day"] if tonight else today.isoformat(), "new": len(tonight),
              "headline": f"{len(tonight)} new websites ready" if len(tonight) != 1 else "1 new website ready", "never": NEVER, "credit": B.CREDIT})
    if leads_n:
        d["leads"] = leads_n
    pub = {**d, "items": [{k: v for k, v in i.items() if not k.startswith("_")} for i in d["items"]]}
    bad = B.public_problems({k: v for k, v in pub.items() if k != "used"})
    if bad:
        print("[STOP] private-looking text in the public file:", bad[:3])
        return 3
    B.wj(P.doc, pub, indent=1)
    return 0


def private_sheet(P, items):
    old = [x for x in (B.rj(P.sheet) or {}).get("sites") or [] if x.get("code") not in {i["code"] for i in items}]
    B.wj(P.sheet, {"kind": "olympus-agency", "private": True, "sites": ([{"code": i["code"], "name": i["name"], "phone": i["_phone"], "day": i["day"], "say": i["say"]} for i in items] + old)[:400]}, indent=1)


def make(P, today, n=5, reject=(), say=print, have=()) -> list:
    """build, check, throw away, take the next one, until n are good (at most 4 rounds)"""
    d = load(P)
    for r in reject:
        d["used"].append([r, today.isoformat(), "", "rejected"])
    tidy(P, d, today)
    good, tried, shots = [], set(reject), tempfile.mkdtemp(prefix="agency-nightly-")
    mine = [i for i in d["items"] if i["day"] == today.isoformat() and i.get("choice") != "skip"]
    room = WEEK_CAP - sum(b[1] for b in d["bytes"])
    try:
        for _ in range(4):
            if len(good) >= n or room < 400_000:
                break
            have = [{"key": i["trade_key"], "town": i["town"]} for i in good + mine]
            block = choose(P, d, today, tried, n - len(good), say, have)
            if not block:
                break
            items = []
            for L in block:
                tried.add(L["id"])
                i = build(P, d, L, [x["look"] for x in items + good + mine], today)
                i["rank"] = L["rank"]
                items.append(i)
            try:
                bad = judge(P, items, shots)
            except BaseException:
                for i in items:
                    drop(P, i["code"])
                raise
            for i in items:
                if bad[i["code"]]:
                    say(f"  thrown away: {i['name']} ({i['look']}): " + "; ".join(bad[i["code"]][:3]))
                    drop(P, i["code"])
                    continue
                size = keep_pictures(P, i, shots) + os.path.getsize(os.path.join(P.f, i["code"], "index.html"))
                room -= size
                d["bytes"].append([today.isoformat(), size])
                d["used"].append([i["id"], today.isoformat(), i["name"]])
                good.append(i)
                say(f"  ready: {i['name']}, {i['town']} ({i['trade']}, {i['look']}) -> agency/{i['url']}  {i['check']['seconds']} s, {i['check']['kb']} KB")
    finally:
        shutil.rmtree(shots, ignore_errors=True)
    d["items"] += good
    d["used"] = d["used"][-6000:]
    if publish(P, d, today, (B.rj(P.leads) or {}).get("count")):
        for i in good:
            drop(P, i["code"])
        raise SystemExit(3)
    private_sheet(P, good)
    say(f"{len(good)} new websites ready. " + NEVER)
    return good


def swap(P, today, code, why, say=print):
    d = load(P)
    it = next((i for i in d["items"] if i["code"] == code), None)
    if not it:
        raise SystemExit("[NO] no draft " + code)
    drop(P, code)
    d["items"].remove(it)
    for u in d["used"]:
        if u[0] == it["id"]:
            u[3:] = [why[:60]]
    publish(P, d, today)
    say(f"  out: {it['name']} ({why})")
    return make(P, today, 1, say=say)


def redo(P, today, codes=(), say=print) -> list:
    """build drafts again under the same address (a better look, better facts in proven.json), check them, take new pictures"""
    d, out = load(P), []
    shots = tempfile.mkdtemp(prefix="agency-nightly-")
    ids = {i["id"]: i for i in d["items"] if not codes or i["code"] in codes}
    for L in candidates(P, {**d, "used": [u for u in d["used"] if u[0] not in ids], "items": [i for i in d["items"] if i["id"] not in ids]}, today):
        old = ids.get(L["id"])
        if old:
            it = build(P, d, L, [], today, code=old["code"])
            it.update({k: old[k] for k in ("day", "choice", "chosen", "yes", "rank") if k in old})
            out.append((old, it))
    bad = judge(P, [i for _, i in out], shots)
    for old, it in out:
        if bad[it["code"]]:
            say(f"  NOT GOOD {it['name']}: " + "; ".join(bad[it["code"]][:6]))
            continue
        keep_pictures(P, it, shots)
        d["items"][d["items"].index(old)] = it
        say(f"  again: {it['name']} ({it['look']}), first picture {it['check']['seconds']} s, {it['check']['kb']} KB")
    publish(P, d, today)
    private_sheet(P, [i for _, i in out if not bad[i["code"]]])
    shutil.rmtree(shots, ignore_errors=True)
    return [i["code"] for _, i in out if bad[i["code"]]]


def retire(P, today, say=print) -> int:
    """drafts of shops without proof leave the page. Their files stay; the shop is marked "not proven" and is not offered again."""
    d, ok = load(P), {r["id"] for r in PR.load(P.proven) if not PR.problems(r, today)}
    out = [i for i in d["items"] if i["id"] not in ok and i.get("choice") != "keep"]
    for i in out:
        d["items"].remove(i)
        d.setdefault("not_proven", []).append({"code": i["code"], "name": i["name"], "day": today.isoformat(), "note": "not proven"})
        for u in d["used"]:
            if u[0] == i["id"]:
                u[3:] = ["not proven"]
        say(f"  off the page, files kept: {i['name']} (not proven)")
    publish(P, d, today)
    return len(out)


def decide(P, today, line, say=print) -> int:
    d, mode, n = load(P), "", 0
    by = {i["code"]: i for i in d["items"]}
    for t in re.findall(r"[a-z2-9]+", line.lower()):
        if t in ("keep", "skip", "yes"):
            mode = t
        elif mode and t in by:
            by[t]["choice"], by[t]["chosen"] = "keep" if mode == "yes" else mode, today.isoformat()
            by[t].pop("yes", None)
            if mode == "yes":                                     # the owner's yes to this shop: only now may the draft get a public address (hold.py)
                by[t]["yes"] = today.isoformat()
            n += 1
    tidy(P, d, today)
    publish(P, d, today)
    say(f"{n} choices saved: " + ", ".join(f"{i['name']} {i['choice']}" for i in d["items"] if i.get("chosen") == today.isoformat()))
    return n


def main(argv=None) -> int:
    rc = work(argv)
    a = list(sys.argv[1:] if argv is None else argv)
    if a[:1] and a[0] in ("make", "swap", "redo", "retire", "decide") and "--web" not in a:
        from agency.nightly import callgate                      # the caller's list shows the drafts of tonight, and no others
        callgate.main()
    return rc


def work(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m agency.nightly.run", description="five draft websites a night; sends nothing")
    ap.add_argument("what", choices=("pick", "make", "swap", "decide", "status", "retire", "redo"))
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--reject", default="")
    ap.add_argument("--today", default="")
    ap.add_argument("--private-dir", default=B.PRIVATE_DIR)
    ap.add_argument("--web", default=WEB)
    a = ap.parse_args(argv)
    P = Paths(a.web, a.private_dir)
    today = dt.date.fromisoformat(a.today) if a.today else dt.datetime.now(dt.timezone(dt.timedelta(hours=-5))).date()
    rej = [x for x in a.reject.split(",") if x]
    if a.what in ("pick", "make") and not os.path.exists(P.leads):
        print("[NO] no private lead list yet: run python tools/agency_bot.py first")
        return 2
    if a.what == "pick":
        for L in choose(P, load(P), today, rej, a.n):
            print(f"{L['id']}  {L['clean']}  |  {L['town']}  |  {LABEL[L['key']]}  |  site: {L['site']}  |  {L['proof']['stars']} from {L['proof']['reviews']}")
    elif a.what == "make":
        d = load(P)
        done = [i for i in d["items"] if i["day"] == today.isoformat() and i.get("choice") != "skip"]
        return 0 if len(done) >= a.n or make(P, today, a.n - len(done), rej) else 1
    elif a.what == "swap":
        swap(P, today, a.rest[0], " ".join(a.rest[1:]) or "not a fit")
    elif a.what == "redo":
        return 1 if redo(P, today, a.rest) else 0
    elif a.what == "retire":
        retire(P, today)
    elif a.what == "decide":
        return 0 if decide(P, today, " ".join(a.rest)) else 1
    else:
        d = load(P)
        print(d.get("headline", "none yet"), "|", len(d["items"]), "drafts kept,", len(d["used"]), "businesses used,", sum(b[1] for b in d["bytes"]) // 1024, "KB new in 7 days")
    return 0


if __name__ == "__main__":
    sys.exit(main())
