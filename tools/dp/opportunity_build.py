"""Opportunity Atlas data (dp-strategy, Data Port Infinity 2026-12-14): every business opportunity the repo already researched, with
its evidence, costs, assumptions, demand, dependencies, risks and next actions, each field taken from a real file (file + line).

    python tools/dp/opportunity_build.py          -> tools/web_public/renaissance/dp/data/opportunity.json
    python tools/dp/opportunity_build.py --check  exit 1 when stale

Sources (each optional: a missing file drops its records, it never invents them):
  tools/web_public/business/work.json        Business -> More work: 8 ranked ways to earn (verdict, $ a month, hours, cost, steps, why)
  money_machines/money_door.json             the money door: 6 researched ideas ($ an hour, first dollar, risk, fit, sources), starter kits
  docs/MONEY_MACHINES.md                     the money machines table (startup cost, hours, $ at 3 / 12 months, risk, first steps)
  research/handoff/2026-11-21/factory2/REPORT.md   Website Factory 2 (the agency): what was built, the owner's steps, the $ path
  research/handoff/2026-11-20/TOP25_IDEAS.txt      the [business] and [money] items ($ line, owner / Claude, first step)
  tools/web_public/business/fleet_plan.json  the next eval buy (the trading fleet's own opportunity)
  tools/money_engine.py + <app>/jarvis.json  the money machines (Chrysos, Mercury, Sibyl, Oikos, Arbiter): role + what the site shows
Every $ figure is an ESTIMATE from its source (kept as the source's own words), never a result. Records that name the hidden bot are
dropped whole by tools/dp/common.py. Deterministic: asof = the newest input date.
"""
from __future__ import annotations

import ast
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.dp import common  # noqa: E402

NAME = "opportunity"
F_WORK = ROOT / "tools" / "web_public" / "business" / "work.json"
F_DOOR = ROOT / "money_machines" / "money_door.json"
F_MM = ROOT / "docs" / "MONEY_MACHINES.md"
F_FACT = ROOT / "research" / "handoff" / "2026-11-21" / "factory2" / "REPORT.md"
F_TOP = ROOT / "research" / "handoff" / "2026-11-20" / "TOP25_IDEAS.txt"
F_FLEET = ROOT / "tools" / "web_public" / "business" / "fleet_plan.json"
F_ENGINE = ROOT / "tools" / "money_engine.py"
WEB = ROOT / "tools" / "web_public"
DATE = re.compile(r"(20\d\d-\d\d-\d\d)")

# one opportunity per idea: a record joins the first group whose pattern matches its title (the sources overlap: the agency, AI
# training and user testing appear in two files each). Kinds group the atlas.
GROUPS = [
    ("agency", "Local websites agency", "agency", r"websites? for local|the agency|website factory|local web"),
    ("gbp", "Google Business Profile fixes", "agency", r"google business profile"),
    ("freelance", "Freelance gigs", "side", r"freelance|automation gigs|\bgigs?\b"),
    ("ig_local", "Instagram: local business growth", "content", r"instagram: local"),
    ("affiliate", "Prop-firm affiliate links", "content", r"affiliate"),
    ("ig_journal", "Instagram: the eval journal", "content", r"eval journal"),
    ("products", "Digital products and templates", "content", r"digital products|templates"),
    ("rank_rent", "Rank-and-rent sites", "agency", r"rank-and-rent"),
    ("ai_training", "AI training tasks", "side", r"ai training"),
    ("user_testing", "Paid website tests and surveys", "side", r"website and app tests|user testing|paid surveys"),
    ("delivery", "Delivery driving (the floor)", "side", r"doordash|uber eats"),
    ("reselling", "Reselling", "side", r"resell"),
    ("service_arb", "Local service arbitrage", "side", r"service arbitrage"),
    ("pod", "Print on demand", "content", r"print on demand"),
]
KINDS = [
    {"id": "agency", "title": "Agency & web", "sub": "local websites and the offers around them"},
    {"id": "side", "title": "Side income", "sub": "paid tasks and gigs next to the bots"},
    {"id": "content", "title": "Content & products", "sub": "audience, products, affiliate links"},
    {"id": "fleet", "title": "Trading fleet", "sub": "more MFFU accounts, bought from payouts"},
    {"id": "admin", "title": "Money admin", "sub": "taxes, payouts, insurance: money kept"},
]
# the atlas map's short labels (labels only, never data)
SHORT = {"agency": "Websites agency", "gbp": "Google profile", "freelance": "Freelance gigs", "ig_local": "IG local growth", "ig_journal": "IG eval journal",
         "products": "Products", "affiliate": "Affiliate links", "rank_rent": "Rank-and-rent", "ai_training": "AI training", "user_testing": "Paid tests",
         "delivery": "Delivery", "reselling": "Reselling", "service_arb": "Service arbitrage", "pod": "Print on demand", "fleet": "MFFU fleet",
         "insurance": "Health insurance", "mffu_questions": "MFFU questions", "savers_match": "Saver's Match", "close_2026": "Close 2026", "payout_plumbing": "Payout plumbing"}
DEPT = {"agency": "business", "side": "work", "content": "business", "fleet": "trading", "admin": "money"}   # the Planner department
# words that tie one opportunity to another when they appear in its record ("mentioned in its record", never inferred otherwise)
MENTIONS = {"agency": r"\bagency\b", "gbp": r"google (business )?profile", "freelance": r"\bfiverr\b|\bgigs?\b|upwork", "ig_journal": r"eval journal",
            "ig_local": r"local-growth|local growth", "products": r"\bproducts?\b|tracker|templates?", "affiliate": r"affiliate",
            "fleet": r"rapid eod 50k|payouts? in your bank|from the first payout", "payout_plumbing": r"tax pot|payout plumbing"}


def rel(p: pathlib.Path) -> str:
    return p.relative_to(ROOT).as_posix()


def load(p: pathlib.Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def text(p: pathlib.Path) -> str:
    try:
        return p.read_text(encoding="utf-8")
    except OSError:
        return ""


def line_of(p: pathlib.Path, needle: str):
    """1-based line of the first line containing needle (for 'open the original record'), None when not found."""
    if not needle:
        return None
    for i, ln in enumerate(text(p).splitlines(), start=1):
        if needle in ln:
            return i
    return None


def md_clean(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\*\*|`", "", str(s or ""))).strip()


def group_of(title: str):
    for gid, gt, kind, rx in GROUPS:
        if re.search(rx, title, re.I):
            return gid, gt, kind
    return None


class Atlas:
    def __init__(self):
        self.opps: dict = {}

    def get(self, gid, title, kind):
        if gid not in self.opps:
            self.opps[gid] = {"id": gid, "title": title, "kind": kind, "verdict": None, "summary": None, "estimates": [], "costs": [],
                              "hours": [], "first_dollar": [], "demand": [], "assumptions": [], "dependencies": [], "risks": [],
                              "next": [], "evidence": [], "links": [], "status": None, "related": []}
        return self.opps[gid]


def ev(p: pathlib.Path, what: str, needle: str = "", excerpt: str = "") -> dict:
    return {"file": rel(p), "line": line_of(p, needle), "what": what, "excerpt": md_clean(excerpt)[:280] or None}


def fact(t: str, p: pathlib.Path, needle: str = "") -> dict:
    return {"text": md_clean(t), "src": rel(p), "line": line_of(p, needle)}


def from_work(A: Atlas):
    d = load(F_WORK)
    if not isinstance(d, dict):
        return
    for i in d.get("ideas") or []:
        name = str(i.get("name") or "")
        g = group_of(name)
        if not g:
            continue
        o = A.get(*g)
        o["verdict"] = o["verdict"] or i.get("verdict")
        o["summary"] = o["summary"] or md_clean(i.get("why"))
        if i.get("usd_month"):
            o["estimates"].append(fact(f"ESTIMATE: {i['usd_month']} a month", F_WORK, name))
        if i.get("cost"):
            o["costs"].append(fact(i["cost"], F_WORK, name))
        if i.get("hours"):
            o["hours"].append(fact(i["hours"], F_WORK, name))
        if i.get("why"):
            o["demand"].append(fact(i["why"], F_WORK, name))
        if i.get("claude"):
            o["dependencies"].append({**fact(f"Claude's part: {i['claude']}", F_WORK, name), "who": "claude"})
        if i.get("niche"):
            o["assumptions"].append(fact(i["niche"], F_WORK, name))
        for s in i.get("steps") or []:
            o["next"].append(fact(s, F_WORK, name))
        o["evidence"].append(ev(F_WORK, f"Business -> More work, rank {i.get('rank')}: {name}", name, i.get("why") or ""))
    plan = d.get("plan") or {}
    if "agency" in A.opps or plan:
        o = A.get("agency", "Local websites agency", "agency")
        for rung in plan.get("ladder") or []:
            if isinstance(rung, list) and len(rung) == 2:
                o["costs"].append({**fact(f"Price to the client: {rung[0]}: {rung[1]}", F_WORK, str(rung[0])), "side": "price"})
        if plan.get("pace"):
            o["assumptions"].append(fact(plan["pace"], F_WORK, "pace"))
        if plan.get("goal"):
            o["estimates"].append(fact(f"ESTIMATE (the plan's goal): {plan['goal']}", F_WORK, "goal"))
    for s in d.get("first") or []:
        if re.search(r"agency", s, re.I):
            A.get("agency", "Local websites agency", "agency")["next"].append(fact(s, F_WORK, s[:40]))


def from_door(A: Atlas):
    d = load(F_DOOR)
    if not isinstance(d, dict):
        return
    ideas = (d.get("ideas") or {})
    for r in ideas.get("rows") or []:
        name = str(r.get("name") or "")
        g = group_of(name)
        if not g:
            continue
        o = A.get(*g)
        o["summary"] = o["summary"] or md_clean(r.get("fits"))
        u, m = r.get("usd_hour"), r.get("month")
        if isinstance(m, list) and len(m) == 2:
            o["estimates"].append(fact(f"ESTIMATE: ${m[0]:,}-${m[1]:,} a month" + (f" (${u[0]}-${u[1]} an hour)" if isinstance(u, list) and len(u) == 2 else ""), F_DOOR, name))
        if r.get("first_dollar"):
            o["first_dollar"].append(fact(r["first_dollar"], F_DOOR, name))
        if r.get("risk"):
            o["risks"].append(fact(r["risk"], F_DOOR, name))
        if r.get("fits"):
            o["assumptions"].append(fact(f"Fit: {r['fits']}", F_DOOR, name))
        for url in (r.get("sources") or [])[:4]:
            if isinstance(url, str) and url.startswith("https://"):
                o["links"].append({"url": url, "title": re.sub(r"^https://(www\.)?", "", url).split("/")[0]})
        o["evidence"].append(ev(F_DOOR, f"Money door idea #{r.get('rank')} (searched {ideas.get('searched')})", name, r.get("risk") or ""))
        kit = (d.get("kits") or {}).get(r.get("id"))
        if isinstance(kit, dict):
            for s in kit.get("steps") or []:
                o["next"].append(fact(s, F_DOOR, str(s)[:40]))
            for s in kit.get("rules") or []:
                o["risks"].append(fact(f"Rule: {s}", F_DOOR, str(s)[:40]))
    for b in ((d.get("costs") or {}).get("next_buys") or []):
        if re.search(r"etsy", str(b.get("what") or ""), re.I):
            o = A.get("products", "Digital products and templates", "content")
            usd = b.get("usd")
            o["costs"].append(fact(f"{b.get('what')}: ${usd[0]}-${usd[1]} ({b.get('when')})" if isinstance(usd, list) else str(b.get("what")), F_DOOR, "Etsy listing fee"))


def from_machines_md(A: Atlas):
    t = text(F_MM)
    for ln in t.splitlines():
        m = re.match(r"\|\s*\*\*\d+\.\s*(.+?)\*\*\s*(\(.*?\))?\s*\|(.+)", ln)
        if not m:
            continue
        cells = [c.strip() for c in m.group(3).split("|")]
        if len(cells) < 6:
            continue
        title = m.group(1).strip()
        g = group_of(title)
        if not g:
            continue
        o = A.get(*g)
        cost, hours, m3, m12, risk, steps = cells[:6]
        o["costs"].append(fact(f"Startup: {cost}", F_MM, title))
        o["hours"].append(fact(f"{hours} hours a week", F_MM, title))
        o["estimates"].append(fact(f"ESTIMATE: {m3} a month at 3 months, {m12} at 12 months", F_MM, title))
        o["risks"].append(fact(risk, F_MM, title))
        for s in re.split(r"\s*\d\.\s+", steps):
            if s.strip():
                o["next"].append(fact(s.strip(), F_MM, title))
        o["evidence"].append(ev(F_MM, f"Money machines table: {title}", title, (m.group(2) or "").strip("()")))
        if m.group(2):
            o["summary"] = o["summary"] or md_clean(m.group(2).strip("()"))


def from_factory(A: Atlas):
    t = text(F_FACT)
    if not t:
        return
    o = A.get("agency", "Local websites agency", "agency")
    o["status"] = "built: concept sites, launch site, delivery tool; waiting on the owner's 3 steps"
    for ln in t.splitlines():
        m = re.match(r"\|\s*(\d+)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$", ln)
        if m:
            o["evidence"].append(ev(F_FACT, f"Website Factory 2, step {m.group(1)}: {md_clean(m.group(2))}", ln[:60], m.group(3)))
    sec = re.split(r"^## ", t, flags=re.M)
    for s in sec:
        head = s.splitlines()[0] if s else ""
        body = s.splitlines()[1:]
        if head.startswith("What the owner must do"):
            for ln in body:
                mm = re.match(r"\d+\.\s+(.+)", ln.strip())
                if mm:
                    o["dependencies"].append({**fact(f"Owner: {mm.group(1)}", F_FACT, mm.group(1)[:40]), "who": "owner"})
        if head.startswith("The $ path"):
            for ln in body:
                mm = re.match(r"-\s+(.+)", ln.strip())
                if not mm:
                    continue
                s2 = mm.group(1)
                if re.search(r"close|response|rule", s2, re.I):
                    o["assumptions"].append(fact(s2, F_FACT, s2[:40]))
                else:
                    o["estimates"].append(fact(f"ESTIMATE: {s2}", F_FACT, s2[:40]))
    m = re.search(r"\*\*([\d,]+) sites\*\*\s*\(([\d,]+) leads", t)
    if m:
        o["demand"].append(fact(f"{m.group(2)} local leads found in 16 towns; {m.group(1)} concept sites built from them", F_FACT, m.group(1) + " sites"))
    m = re.search(r"\*\*([\d,]+) with a phone\*\*", t)
    if m:
        o["demand"].append(fact(f"{m.group(1)} of the leads have a phone number (the first-call list)", F_FACT, m.group(1) + " with a phone"))


def parse_top25() -> list:
    out, cur = [], None
    for i, ln in enumerate(text(F_TOP).splitlines(), start=1):
        m = re.match(r"\s*(\d+)\.\s+\[(\w+)\]\s+(.+)", ln)
        if m:
            cur = {"n": int(m.group(1)), "cat": m.group(2), "title": m.group(3).strip(), "line": i, "body": [], "usd": None, "first": None,
                   "owner": None, "claude": None}
            out.append(cur)
            continue
        if cur is None:
            continue
        s = ln.strip()
        if s.startswith("$:"):
            parts = [x.strip() for x in s[2:].split("|")]
            cur["usd"] = parts[0]
            cur["owner"] = "owner:True" in s
            cur["claude"] = "claude_now:True" in s
        elif s.startswith("first:"):
            cur["first"] = s[6:].strip()
        elif s:
            cur["body"].append(s)
    return out


def from_top25(A: Atlas):
    for r in parse_top25():
        if r["cat"] not in ("business", "money"):
            continue
        is_fleet = r["cat"] == "money" and re.search(r"rapid|fleet|slot", r["title"], re.I)
        gid = "fleet" if is_fleet else {6: "insurance", 7: "mffu_questions", 19: "savers_match", 20: "close_2026", 25: "payout_plumbing"}.get(r["n"], f"top{r['n']}")
        title = "More MFFU accounts (the fleet)" if is_fleet else re.split(r":\s", r["title"], maxsplit=1)[0].strip()
        o = A.get(gid, title, "fleet" if is_fleet else "admin")
        if not is_fleet and title != r["title"]:
            o["subtitle"] = r["title"]
        o["summary"] = o["summary"] or (" ".join(r["body"]) or None)
        if r["usd"]:
            o["estimates"].append(fact(f"ESTIMATE: {r['usd']}", F_TOP, r["title"][:40]))
        if r["first"]:
            o["next"].append(fact(r["first"], F_TOP, r["first"][:40]))
        who = "owner" if r["owner"] else ("claude" if r["claude"] else None)
        if who:
            o["dependencies"].append({**fact("Needs the owner" if who == "owner" else "Claude can do it now", F_TOP, r["title"][:40]), "who": who})
        o["evidence"].append(ev(F_TOP, f"TOP25 idea #{r['n']} [{r['cat']}]", r["title"][:40], " ".join(r["body"])))
        o["related_top"] = r["n"]


def from_fleet(A: Atlas):
    d = load(F_FLEET)
    if not isinstance(d, dict):
        return
    nb = d.get("next_buy") or {}
    o = A.get("fleet", "More MFFU accounts (the fleet)", "fleet")
    if nb.get("what"):
        o["costs"].append(fact(f"{nb['what']}: ${nb.get('price'):,.0f} with code {nb.get('code')} (the owner's price)" if isinstance(nb.get("price"), (int, float)) else str(nb["what"]),
                               F_FLEET, "next_buy"))
        if nb.get("why"):
            o["estimates"].append(fact(f"ESTIMATE: {nb['why']}", F_FLEET, "next_buy"))
        if nb.get("from"):
            o["dependencies"].append({**fact(f"Paid from {nb['from']}", F_FLEET, "next_buy"), "who": "money"})
        if nb.get("when_med"):
            o["assumptions"].append(fact(f"ESTIMATE: buy date about {nb['when_med']} (8 in 10 runs {nb.get('when_p10')} to {nb.get('when_p90')})", F_FLEET, "next_buy"))
        o["evidence"].append(ev(F_FLEET, f"Fleet plan ({d.get('date')}): next buy", "next_buy", nb.get("why") or ""))
    o["summary"] = o["summary"] or "Each funded MFFU account is a slot that pays out; the next one is bought from kept payouts only."


def machines() -> list:
    """the money machines the task names: role from tools/money_engine.py ROLES, the site status from <app>/jarvis.json"""
    roles = {}
    try:
        tree = ast.parse(text(F_ENGINE))
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "ROLES" for t in node.targets):
                roles = ast.literal_eval(node.value)
    except (SyntaxError, ValueError):
        roles = {}
    out = []
    for mid in ("chrysos", "mercury", "oikos", "sibyl", "arbiter"):
        j = load(WEB / mid / "jarvis.json") or {}
        st = (j.get("status") or {}) if isinstance(j, dict) else {}
        out.append({"id": mid, "name": j.get("name") or mid.title(), "role": roles.get(mid), "site_status": st.get("label"),
                    "level": st.get("level"), "href": f"../../{mid}/", "src": rel(WEB / mid / "jarvis.json"),
                    "note": "The public site shows this machine's example data; its real output stays on the PC (money_out/, never published)."
                    if str(st.get("label") or "").lower().startswith("demo") else None,
                    "feeds": {"chrysos": "fleet", "mercury": "fleet", "oikos": "close_2026"}.get(mid)})
    return out


def relate(A: Atlas):
    ids = set(A.opps)
    for o in A.opps.values():
        blob = " ".join([o["summary"] or ""] + [x["text"] for k in ("demand", "assumptions", "dependencies", "next", "risks", "estimates", "costs") for x in o[k]])
        for other, rx in MENTIONS.items():
            if other != o["id"] and other in ids and re.search(rx, blob, re.I):
                o["related"].append(other)
        o["related"] = sorted(set(o["related"]))


def dedupe(lst: list) -> list:
    seen, out = set(), []
    for x in lst:
        k = x.get("text") or x.get("url") or json.dumps(x, sort_keys=True)
        if k in seen:
            continue
        seen.add(k)
        out.append(x)
    return out


def build() -> dict:
    A = Atlas()
    from_work(A)
    from_door(A)
    from_machines_md(A)
    from_factory(A)
    from_top25(A)
    from_fleet(A)
    relate(A)
    order = {k["id"]: i for i, k in enumerate(KINDS)}
    opps = []
    for o in A.opps.values():
        for k in ("estimates", "costs", "hours", "first_dollar", "demand", "assumptions", "dependencies", "risks", "next", "evidence", "links"):
            o[k] = dedupe(o[k])
        o.pop("related_top", None)
        o["n_evidence"] = len(o["evidence"])
        o["short"] = SHORT.get(o["id"]) or (o["title"] if len(o["title"]) <= 18 else o["title"][:17].rsplit(" ", 1)[0] + "…")
        o["dept"] = DEPT.get(o["kind"], "business")
        o["n_facts"] = sum(len(o[k]) for k in ("estimates", "costs", "hours", "first_dollar", "demand", "assumptions", "dependencies", "risks", "next"))
        o["files"] = sorted({e["file"] for e in o["evidence"]})
        opps.append(o)
    opps.sort(key=lambda o: (order.get(o["kind"], 9), -o["n_evidence"], o["id"]))
    srcs = [p for p in (F_WORK, F_DOOR, F_MM, F_FACT, F_TOP, F_FLEET, F_ENGINE) if p.exists()]
    dates = []
    for p, k in ((F_WORK, "updated"), (F_DOOR, "asof"), (F_FLEET, "date")):
        v = (load(p) or {}).get(k) if p.exists() else None
        if v and DATE.search(str(v)):
            dates.append(DATE.search(str(v)).group(1))
    for p in (F_FACT, F_TOP):
        m = DATE.search(rel(p))
        if m and p.exists():
            dates.append(m.group(1))
    return {"v": 1, "kind": "dp-opportunity", "asof": max(dates) if dates else None, "src": [rel(p) for p in srcs],
            "rule": "Every $ is an ESTIMATE in its source's own words, never a result. Real income is only what the money ledger records "
                    "(Capital Network). Each line names its file.",
            "kinds": KINDS, "opps": opps, "machines": machines(),
            "planner": {"key": "ren.planner.v2", "dept": "business", "doc": "renaissance/WC_UI.md + plancore.js normProject (read-modify-write, "
                        "backup first, the planner's own storage listener reloads an open Planner)"}}


if __name__ == "__main__":
    sys.exit(common.main(NAME, build))
