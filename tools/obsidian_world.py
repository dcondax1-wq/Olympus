"""ZEUS Brain, the world layer (day-1220-brain; owner 12-20: "Everything we learn as Olympus as a whole, through trading, business,
everything stays in that Olympus or obsidian"). tools/obsidian_brain.py calls it; it adds what the brain did not hold yet:

    Markets/Scout <source>     the Scout crawler's facts (nq/hubs/crawler.json memory + the tracked research/zeus/scout_memory.json),
                               one note per source (Filings, Fed, Yields, NQ, Jobs and CPI, Earnings, Fed talk, Auctions), dated, linked to Days
    Markets/Hub <name>         each Data hub's learned stats (news reactions, liquidity touch odds per wall kind, gamma regime, twins,
                               day plan + grades, rates, earnings, cross-market, edge, order flow), linked
    ZEUS Markets               the index of both
    Findings/Findings <day>    the finder loop's ledger (research/findings/LEDGER.md), one note per day: FIXED / IDEA / CARD / REFUTED ...
    ZEUS Findings              the index (counts by kind, every day), linked to Days and Strategies
    Business/...               docs/MONEY_MACHINES.md (one note per machine), business/work.json (more work), the agency (counts only)
    ZEUS Business              the index (+ ZEUS Decisions, Decide cards)
    summary()                  tools/web_public/nq/hubs/brain_summary.json (PUBLIC: counts and plain sentences; no $, no account words,
                               no bot names, no URLs, no owner data; see public_text / leaks)
Rules (the brain's): deterministic (no clock: dates come from the files), every note goes through the brain's scrub(), every [[link]]
resolves (Day links only to days the brain makes), nothing outside vault/ is written here (snapshot_scout() is the one tracked file,
called by the builder's main and the cloud night, never by build()). The owner's personal data (ren.personal.*) is never read.
Tests: python -X utf8 -m tests.test_obsidian_world
"""
from __future__ import annotations

import json
import os
import re

SCOUT_FILE = os.path.join("tools", "web_public", "nq", "hubs", "crawler.json")
SCOUT_TRACKED = os.path.join("research", "zeus", "scout_memory.json")   # the facts outlive the crawler's own rolling memory
LEDGER = os.path.join("research", "findings", "LEDGER.md")
SUMMARY = os.path.join("tools", "web_public", "nq", "hubs", "brain_summary.json")
HUBS = os.path.join("tools", "web_public", "nq", "hubs")

# Scout sources: (note label, regex over a fact's src / a document's short name, plain words)
SCOUT = [
    ("Filings", r"^[A-Z]{1,6} (10-[QK]|20-F|6-K)\b", "The 10-Q / 10-K filings of the biggest NQ companies (SEC EDGAR): revenue, margins, cash."),
    ("Fed", r"^FOMC", "The Fed's statements and minutes (federalreserve.gov): the decision, the vote, what changed in the words."),
    ("Yields", r"^UST", "The Treasury's daily par yield curve: the 2-, 10- and 30-year yields and the curve's shape."),
    ("NQ", r"^NQ", "The week of NQ futures (CME bars, never a CFD): ranges, closes, what moved."),
    ("Jobs and CPI", r"^(BLS|CPI|JOBS|NFP|PPI)", "The Bureau of Labor Statistics releases: the jobs report and inflation."),
    ("Earnings", r"^EARNINGS", "Earnings releases (SEC 8-K item 2.02) and how NQ reacted overnight."),
    ("Fed talk", r"^FED SPEAK", "What Fed officials said in speeches (the Fed's own site)."),
    ("Auctions", r"^AUCTIONS", "US Treasury auctions (Fiscal Service): how strong the demand was."),
]

# Data hubs: (file id, note title, area words)
HUB_NOTES = [
    ("news", "News reactions"), ("liquidity", "Liquidity map"), ("gamma", "Gamma field"), ("twins", "Twins (trade memory)"),
    ("twin_days", "Twin days"), ("dayplan", "Day plan"), ("grades", "Grades (how the hubs did)"), ("rates", "Rates and Fed"),
    ("earnings", "Earnings radar"), ("intermarket", "Cross-market and regime"), ("edge", "Edge (setup context)"),
    ("orderflow", "Order flow"), ("bell", "Before the bell"),
]
NEWS_KIND = {"cpi": "CPI", "nfp": "Jobs report (NFP)", "ppi": "PPI", "fomc": "FOMC decision", "fomc_pc": "FOMC press conference",
             "claims": "Jobless claims", "ism_m": "ISM manufacturing", "ism_s": "ISM services", "retail": "Retail sales", "gdp": "GDP", "pce": "PCE"}

FIND_KINDS = [   # (kind, regex over an entry's text) the ledger's parts, in this order on the notes
    ("FIXED", r"\bFIX(ED)?\b"), ("IDEA", r"\bIDEA\b"), ("CARD", r"\bCARD\b"), ("REFUTED", r"\bREFUTED\b"), ("REJECTED", r"\bREJECTED\b"),
    ("WATCH", r"\bWATCH\b"), ("BRANCH", r"\bBRANCH\b"), ("FOUND", r"\b(FOUND|SURVIVORS?|NEW)\b"), ("OPEN", r"\bOPEN\b|\bOWNER\b"),
    ("SKIPPED", r"\bSKIPPED\b|\bskipped\b"),
]

AREAS = [("markets", "Markets"), ("trading", "Trading"), ("research", "Research"), ("business", "Business"), ("system", "System")]
AREA_OF = {   # top folder (or top note) -> area
    "Markets": "markets", "News": "markets", "ZEUS Markets": "markets", "ZEUS News": "markets",
    "Accounts": "trading", "Trades": "trading", "Days": "trading", "Weeks": "trading", "Months": "trading", "Strategies": "trading",
    "Lessons": "trading", "Rules": "trading", "ZEUS Trades": "trading", "ZEUS Weeks": "trading", "ZEUS Lessons": "trading", "ZEUS Rules": "trading",
    "Research": "research", "Families": "research", "Findings": "research", "ZEUS Findings": "research", "ZEUS Kalshi": "research",
    "Business": "business", "Decide": "business", "ZEUS Business": "business", "ZEUS Decisions": "business",
    "Kalshi Lab": "research", "Deep Field": "research", "Order flow": "research", "ZEUS Kalshi Lab": "research", "ZEUS Deep Field": "research",
    "ZEUS Order flow": "research",   # tools/obsidian_parts.py; Data hubs + JARVIS = system
}

# ------------------------------------------------------------------------------------------------ the public summary's words
_BOTS = [(re.compile(r"\bZlarior(?:\s*\(LIT\))?|\bLIT\b"), "the live strategy"), (re.compile(r"\bATLAS\b"), "the second strategy")]
_DROP = re.compile(r"(?i)\$|\bBLITZ\b|\b(accounts?|evals?|evaluations?|funded|payouts?|balances?|MFFU|prop firm|drawdown|P&L|pnl|owner|"
                   r"profit|losses? of|dollars?|usd|MNQ contracts?)\b|https?:|www\.|\.com\b|@")


def leaks(obj) -> list:
    """Every string in obj that must not be public (a $, an account word, a bot name, a URL, an email)."""
    out = []

    def walk(x):
        if isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        elif isinstance(x, str) and (_DROP.search(x) or re.search(r"\b(Zlarior|LIT|ATLAS)\b", x)):
            out.append(x)
    walk(obj)
    return out


def public_text(s: str, n: int = 220) -> str:
    """One plain public sentence, or '' when it cannot be said without a $ / account word / bot name / URL."""
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    s = re.sub(r"\[\[([^\]|]*\|)?([^\]]*)\]\]", r"\2", s)
    s = re.sub(r"\s*\([^()]*\$[^()]*\)", "", s)                     # "(... $154/MNQ)" goes
    for rx, rep in _BOTS:
        s = rx.sub(rep, s)
    parts = [p for p in re.split(r"(?<=[.!?;])\s+", s) if p and not _DROP.search(p)]
    s = " ".join(parts).strip(" ;")
    if not s or _DROP.search(s):
        return ""
    if len(s) > n:
        s = s[: n - 1].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    return s


def _day(s) -> str:
    m = re.match(r"^(20\d\d-\d\d-\d\d)", str(s or ""))
    return m.group(1) if m else ""


# ------------------------------------------------------------------------------------------------ the tracked Scout memory
def scout_memory(root: str) -> list:
    """The tracked snapshot + the crawler's live memory (live wins on the same id); sorted (first seen, id)."""
    tracked = (_json(os.path.join(root, SCOUT_TRACKED), {}) or {}).get("facts") or {}
    live = (_json(os.path.join(root, SCOUT_FILE), {}) or {}).get("memory") or []
    facts = {k: v for k, v in tracked.items() if isinstance(v, dict)}
    for m in live:
        if isinstance(m, dict) and m.get("id") and m.get("t"):
            old = facts.get(m["id"]) or {}
            facts[m["id"]] = {"id": m["id"], "first": old.get("first") or m.get("first") or m.get("d"), "d": m.get("d") or old.get("d"),
                              "k": m.get("k") or "", "src": m.get("src") or "", "t": m.get("t"), "v": m.get("v") or ""}
    return sorted(facts.values(), key=lambda f: (_day(f.get("first")), str(f.get("id"))))


def snapshot_scout(root: str) -> int:
    """research/zeus/scout_memory.json += the crawler's facts (so the brain keeps what the crawler forgets). Returns facts added / changed."""
    p = os.path.join(root, SCOUT_TRACKED)
    old = (_json(p, {}) or {}).get("facts") or {}
    new = {f["id"]: f for f in scout_memory(root)}
    n = sum(1 for k, v in new.items() if old.get(k) != v)
    if n:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"v": 1, "note": "the Scout crawler's facts, kept by tools/obsidian_world.snapshot_scout (the brain's memory)",
                       "facts": dict(sorted(new.items()))}, fh, indent=1, ensure_ascii=False)
            fh.write("\n")
        os.replace(p + ".tmp", p)
    return n


def _json(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _src_label(src: str) -> str:
    for lab, rx, _ in SCOUT:
        if re.search(rx, str(src or "")):
            return lab
    return ""


# ------------------------------------------------------------------------------------------------ the finder ledger
def ledger_entries(text: str) -> list:
    """research/findings/LEDGER.md -> [{day, text, kinds, n}] in file order (table rows, dated bullets, '## <day>' sections)."""
    out, year, last_m, sec_day, cur = [], 2026, 11, "", None

    def full(m_, d_):
        nonlocal year, last_m
        m_, d_ = int(m_), int(d_)
        if m_ < last_m and last_m - m_ > 6:
            year += 1
        last_m = m_
        return f"{year:04d}-{m_:02d}-{d_:02d}"

    for ln in (text or "").splitlines():
        s = ln.rstrip()
        mh = re.match(r"^#{2,4}\s+(20\d\d)-(\d\d)-(\d\d)\b", s)
        if mh:
            year, last_m = int(mh.group(1)), int(mh.group(2))
            sec_day, cur = f"{mh.group(1)}-{mh.group(2)}-{mh.group(3)}", None
            continue
        if re.match(r"^#", s):
            sec_day, cur = "", None
            continue
        mt = re.match(r"^\|\s*(20\d\d)-(\d\d)-(\d\d)\s*\|(.*)\|\s*$", s)
        if mt:
            year, last_m = int(mt.group(1)), int(mt.group(2))
            cells = [c.strip() for c in mt.group(4).split("|")]
            body = cells[0] + (f" (stake: {cells[1]})" if len(cells) > 1 and cells[1] else "") + (f" Status: {cells[2]}" if len(cells) > 2 else "")
            cur = {"day": f"{mt.group(1)}-{mt.group(2)}-{mt.group(3)}", "text": body}
            out.append(cur)
            continue
        mb = re.match(r"^- \s*(?:(20\d\d)-)?(\d\d)-(\d\d)\b\s*(.*)$", s)
        if mb:
            if mb.group(1):
                year, last_m = int(mb.group(1)), int(mb.group(2))
                d = f"{mb.group(1)}-{mb.group(2)}-{mb.group(3)}"
            else:
                d = full(mb.group(2), mb.group(3))
            cur = {"day": d, "text": mb.group(4).strip()}
            out.append(cur)
            continue
        if s.startswith("- ") and sec_day:
            cur = {"day": sec_day, "text": s[2:].strip()}
            out.append(cur)
            continue
        if cur and s.startswith("  ") and s.strip():
            cur["text"] += " " + s.strip()
            continue
        if not s.strip():
            cur = None
    for e in out:
        e["kinds"] = [k for k, rx in FIND_KINDS if re.search(rx, e["text"])]
    return out


# ------------------------------------------------------------------------------------------------ the layer
class World:
    def __init__(self, b, ob):
        self.b, self.ob = b, ob
        root = b.root
        self.facts = scout_memory(root)
        self.crawler = _json(os.path.join(root, SCOUT_FILE), {}) or {}
        self.hubs = {}
        for fid in ("news", "liquidity", "gamma", "twins", "twin_days", "dayplan", "today_grade", "scores", "rates", "earnings",
                    "intermarket", "edge", "orderflow", "bell", "index"):
            d = _json(os.path.join(root, HUBS, fid + ".json"), None)
            if isinstance(d, dict):
                self.hubs[fid] = d
        self.findings = ledger_entries(ob.read_text(os.path.join(root, LEDGER)))
        self.mm = ob.read_text(os.path.join(root, "docs", "MONEY_MACHINES.md"))
        self.work = _json(os.path.join(root, "tools", "web_public", "business", "work.json"), {}) or {}
        self.agency = _json(os.path.join(root, "tools", "web_public", "agency", "leads.json"), {}) or {}
        self.agency_card = _json(os.path.join(root, "tools", "web_public", "agency", "jarvis.json"), {}) or {}
        self.machines = self._machines()
        self.fdays = sorted({e["day"] for e in self.findings})
        self.scout_notes, self.hub_names = [], []

    # -- names before writing
    def days(self) -> set:
        """The days this layer adds Day notes for: when a Scout fact was first learned, when the finder logged something."""
        return {_day(f.get("first")) for f in self.facts if _day(f.get("first"))} | set(self.fdays)

    def fact_day(self, f) -> str:
        return _day(f.get("first"))

    # ================================================================ markets
    def markets(self):
        ob, b = self.ob, self.b
        docs = [d for d in (self.crawler.get("docs") or []) if isinstance(d, dict)]
        for lab, rx, plain in SCOUT:
            fs = [f for f in self.facts if re.search(rx, str(f.get("src") or ""))]
            ds = [d for d in docs if re.search(rx, str(d.get("short") or ""))]
            if not fs and not ds:
                continue
            name = f"Scout {lab}"
            lines = [ob.front(["zeus/markets", "markets/scout", f"source/{ob.tagify(lab)}"], type="scout", source=lab, facts=len(fs),
                              date=max([self.fact_day(f) for f in fs] or [""]) or None),
                     f"# Scout: {lab}", "", ob.callout("abstract", f"{len(fs)} facts kept · {len(ds)} documents read", [plain]), ""]
            if ds:
                rows = [[ob.unlink_md(d.get("short")), self._dl(d.get("date")), ob.unlink_md(ob.oneline(d.get("sub") or d.get("title"), 160)),
                         ob.unlink_md(ob.oneline(re.sub(r"https?://\S+", "", str(d.get("src") or "")), 60))] for d in sorted(ds, key=lambda d: (str(d.get("date")), str(d.get("id"))), reverse=True)]
                lines += ["## Documents read", "", ob.md_table(["Document", "Dated", "What", "From"], rows), ""]
            by = {}
            for f in fs:
                by.setdefault(self.fact_day(f) or "-", []).append(f)
            lines += ["## Facts, newest first", ""]
            for d in sorted(by, reverse=True):
                head = ob.link(f"Day {d}", d) if d in b.day_set else d
                lines += [f"### Learned {head}", ""] + [f"- **{ob.unlink_md(f.get('src'))}**: {ob.unlink_md(ob.oneline(f.get('t'), 400))}"
                                                        + (f" _({ob.unlink_md(f.get('v'))})_" if f.get("v") else "") for f in by[d]] + [""]
            catches = [c for c in (self.crawler.get("catches") or []) if isinstance(c, dict) and any(re.search(rx, str(d.get("short") or "")) for d in ds if d.get("id") == c.get("doc"))]
            if catches:
                lines += ["## Catches (what changed)", ""] + [ob.callout("tip", ob.unlink_md(ob.oneline(c.get("text"), 200)), [ob.unlink_md(c.get("why") or ""), f"Seen {c.get('t') or '-'}"]) + "\n" for c in catches]
            lines += [f"Back to {ob.link('ZEUS Markets')} · {ob.link('ZEUS Home')}"]
            self.scout_notes.append((lab, name, len(fs)))
            b.add("Markets", name, "\n".join(lines))
        for fid, title in HUB_NOTES:
            body = self._hub_body(fid)
            if body is None:
                continue
            name = f"Hub {title}"
            asof = _day(self._hub_asof(fid))
            lines = [ob.front(["zeus/markets", "markets/hub", f"hub/{ob.tagify(fid)}"], type="hub", hub=fid, date=asof or None),
                     f"# Data hub: {title}", ""] + body + ["", f"Back to {ob.link('ZEUS Markets')} · {ob.link('ZEUS Home')}"]
            self.hub_names.append((fid, title, name, asof))
            b.add("Markets", name, "\n".join(lines))
        self.markets_index()

    def _hub_asof(self, fid) -> str:
        if fid == "grades":
            return str((self.hubs.get("today_grade") or {}).get("day") or "")
        h = self.hubs.get(fid) or {}
        return str(h.get("asof") or h.get("day") or "")

    def _generic(self, h) -> list:
        ob = self.ob
        out = []
        if h.get("headline"):
            out += [ob.callout("info", "Headline", [ob.unlink_md(ob.oneline(h["headline"], 500))]), ""]
        sc = h.get("score") or {}
        if sc.get("tries"):
            out += [ob.callout("success", f"Proven: {sc.get('hits')} of {sc.get('tries')} right ({100 * sc['hits'] / sc['tries']:.0f}%)",
                               [ob.unlink_md(ob.oneline(sc.get("what"), 600))]), ""]
        st = [r for r in (h.get("stats") or []) if isinstance(r, dict) and r.get("k")]
        if st:
            out += ["## What it learned", "", ob.md_table(["Stat", "Value", "n"], [[ob.unlink_md(r["k"]), ob.unlink_md(r.get("v")), r.get("n", "")] for r in st]), ""]
        td = [r for r in (h.get("today") or []) if isinstance(r, dict) and r.get("k")]
        if td:
            out += ["## Its latest read", ""] + [f"- **{ob.unlink_md(r['k'])}**: {ob.unlink_md(r.get('v'))}" + (f" ({ob.unlink_md(ob.oneline(r.get('why'), 200))})" if r.get("why") else "") for r in td] + [""]
        if h.get("method"):
            out += [f"_Method: {ob.unlink_md(ob.oneline(h['method'], 400))}_", ""]
        if h.get("asof"):
            out += [f"_As of {h['asof']}._"]
        return out

    def _hub_body(self, fid):
        ob, H = self.ob, self.hubs
        if fid == "grades":
            g, s = H.get("today_grade"), H.get("scores")
            if not g and not s:
                return None
            out = []
            if s:
                out += [ob.callout("success", f"{s.get('right')} of {s.get('calls')} proven calls right", [ob.unlink_md(s.get("text") or "")]), "",
                        "## Day by day", "", ob.md_table(["Day", "Right", "Calls", "By hub"], [[self._dl(d.get("day")), d.get("right"), d.get("calls"),
                         ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in sorted((d.get("hubs") or {}).items()) if isinstance(v, list) and len(v) == 2)]
                        for d in sorted(s.get("days") or [], key=lambda d: str(d.get("day")), reverse=True) if isinstance(d, dict)]), ""]
            if g:
                out += [f"## The last graded day: {self._dl(g.get('day'))}", "", ob.unlink_md(g.get("text") or ""), ""]
                for hb in g.get("hubs") or []:
                    if isinstance(hb, dict):
                        out += [f"### {ob.unlink_md(hb.get('title'))}: {hb.get('right')} of {hb.get('calls')}", "",
                                ob.md_table(["Call", "Said", "Got", "Right"], [[ob.unlink_md(i.get("name")), ob.unlink_md(i.get("call")), ob.unlink_md(i.get("got")),
                                                                              "yes" if i.get("hit") else "no"] for i in hb.get("items") or [] if isinstance(i, dict)]), ""]
            return out
        h = H.get(fid)
        if not h:
            return None
        out = self._generic(h)
        if fid == "news":
            rows = []
            for k, v in (h.get("kinds") or {}).items():
                if not isinstance(v, dict):
                    continue
                c, m15, m60 = v.get("cont") or {}, v.get("mv15") or {}, v.get("mv60") or {}
                cal = ((h.get("score") or {}).get("by_kind_60") or {}).get(k) or {}
                rows.append([NEWS_KIND.get(k, k), v.get("n"), m15.get("med_pts", "-"), m60.get("med_pts", "-"),
                             f"{c.get('continues', '-')}% / {c.get('holds', '-')}% / {c.get('fades', '-')}%", v.get("settle_med", "-"),
                             f"{cal.get('in80_pct', '-')}%" if cal else "-"])
            if rows:
                out = ["## Each release, learned", "", ob.md_table(["Release", "Seen", "15-min move (pts)", "60-min move (pts)",
                                                                   "Continues / holds / fades", "Settles (min)", "80% band held"], rows), ""] + out
            out.append(f"\nEach release type also has its own note: {ob.link('ZEUS News')}.")
        elif fid == "liquidity":
            rows = [[k.get("kind"), k.get("n"), f"{100 * k['touch']:.0f}%" if isinstance(k.get("touch"), (int, float)) else "-",
                     f"{100 * k['touch_dist_only']:.0f}%" if isinstance(k.get("touch_dist_only"), (int, float)) else "-",
                     f"{100 * k['reject']:.0f}%" if isinstance(k.get("reject"), (int, float)) else "-"] for k in h.get("kinds") or [] if isinstance(k, dict)]
            if rows:
                out = ["## Touch odds per wall kind", "", ob.md_table(["Wall kind", "Seen", "Touched", "Distance alone says", "Rejected on first touch"], rows), ""] + out
            ds = h.get("draw_score") or {}
            if ds:
                out += ["", "## The draw call, by period", "", ob.md_table(["Period", "Reached", "Of", "Distance-only pick"], [[p, v.get("hits"), v.get("tries"), v.get("base_hits")]
                                                                                                                 for p, v in ds.items() if isinstance(v, dict)])]
        elif fid == "gamma":
            last = h.get("last") or {}
            out = [ob.callout("info", f"Regime: {last.get('sign', '-')} gamma on {last.get('date', '-')}",
                              [f"GEX {last.get('gex', '-')} bn per 1% move (percentile {last.get('pct', '-')}), DIX {last.get('dix', '-')}.",
                               f"{h.get('neg_days', '-')} negative-gamma days in the last {h.get('days', '-')}."]), "", f"_Source: {ob.unlink_md(h.get('src'))}._"] + out
        elif fid == "twin_days":
            v, sc = h.get("verdict") or {}, h.get("score") or {}
            out = [ob.callout("info", "Verdict", [ob.unlink_md(v.get("say") or "-")]), "",
                   f"Walk-forward since {sc.get('since', '-')}: the twins' majority call right {sc.get('hits', '-')} of {sc.get('tries', '-')} "
                   f"(always-up would get {sc.get('always_up', '-')}).", "",
                   "## Today's twins", "", ob.md_table(["Twin day", "Similarity", "Next session move"], [[t.get("d"), t.get("sim"), t.get("next_move")] for t in h.get("twins") or [] if isinstance(t, dict)])]
        elif fid == "twins":
            vd = h.get("verdict") or {}
            if vd:
                out += ["", "## Verdict per strategy", ""] + [f"- {self._bot(k)}: {ob.unlink_md(v)}" for k, v in sorted(vd.items())]
        elif fid == "rates":
            s, f = h.get("summary") or {}, h.get("fomc") or {}
            out = [ob.callout("info", f"Curve on {s.get('d', '-')}", [f"2-year {s.get('y2', '-')}%, 10-year {s.get('y10', '-')}%, 30-year {s.get('y30', '-')}%; "
                                                                     f"2s10s {s.get('s210', '-')} bp ({'inverted' if s.get('inverted') else 'normal'}); 10-year {s.get('bp10_wk', '-')} bp on the week."]), "",
                   ob.callout("note", f"Fed: {f.get('action', '-')} on {f.get('latest', '-')}", [f"Target {ob.unlink_md(f.get('range') or '-')}; next decision {f.get('next', '-')}.",
                                                                                               f"NQ moved about {(h.get('nq') or {}).get('abs_mv', '-')} pts from the 2 PM statement to the close on Fed days."]), ""] + out
        elif fid == "earnings":
            s = h.get("summary") or {}
            rows = [[c.get("tick"), c.get("prints"), c.get("abs_pct"), c.get("up"), c.get("next"), (c.get("big") or {}).get("d", "-")] for c in h.get("cos") or [] if isinstance(c, dict)]
            out = [ob.callout("info", f"{s.get('prints', '-')} earnings prints studied", [f"NQ's average overnight move after one: {s.get('abs_pct', '-')}% "
                                                                                          f"({s.get('x_base', '-')}x a normal night). Next: {(s.get('next') or {}).get('tick', '-')} on {(s.get('next') or {}).get('d', '-')}."]), "",
                   "## Each company", "", ob.md_table(["Company", "Prints", "Avg NQ move %", "Up nights", "Next", "Biggest"], rows), ""] + out
        return out

    def _bot(self, k) -> str:
        nm = {"LIT": "Zlarior (LIT)", "ATLAS": "ATLAS"}.get(str(k))
        return self.ob.link(nm) if nm and nm in self.b.names else str(k)

    def _dl(self, d) -> str:
        d = _day(d)
        return self.ob.link(f"Day {d}", d) if d and d in self.b.day_set else (d or "-")

    def markets_index(self):
        ob = self.ob
        lines = [ob.front(["zeus/markets"], type="markets"), "# ZEUS Markets", "",
                 ob.callout("abstract", "What Olympus learned about the market", [f"{len(self.facts)} Scout facts from {len(self.scout_notes)} sources · "
                                                                                  f"{len(self.hub_names)} Data hubs. Rebuilt every night."]), "",
                 "## Scout, the crawler (one note per source)", ""]
        lines += [f"- {ob.link(n, lab)}: {k} facts" for lab, n, k in self.scout_notes] or ["_No Scout facts yet._"]
        lines += ["", "## The Data hubs (what each learned)", ""]
        lines += [f"- {ob.link(n, t)}" + (f" (as of {a})" if a else "") for _, t, n, a in self.hub_names] or ["_No hub files yet._"]
        lines += ["", f"Release types: {ob.link('ZEUS News')} · Back to {ob.link('ZEUS Home')}"]
        self.b.add("", "ZEUS Markets", "\n".join(lines))

    # ================================================================ findings
    def findings_notes(self):
        ob, b = self.ob, self.b
        if not self.findings:
            return
        by = {}
        for e in self.findings:
            by.setdefault(e["day"], []).append(e)
        for d, es in by.items():
            cnt = {}
            for e in es:
                for k in e["kinds"]:
                    cnt[k] = cnt.get(k, 0) + 1
            ss = sorted({k for e in es for k in ob.strat_of(e["text"])})
            lines = [ob.front(["zeus/findings"] + [f"finding/{k.lower()}" for k in sorted(cnt)], type="findings", date=d, entries=len(es),
                              **{k.lower(): v for k, v in sorted(cnt.items())}),
                     f"# Findings {d}", "", f"{ob.link('Day ' + d, d)} · {ob.link('ZEUS Findings')}", "",
                     ob.callout("abstract", f"{len(es)} entries", [" · ".join(f"{k} {cnt[k]}" for k, _ in FIND_KINDS if k in cnt) or "no tagged parts"]), ""]
            for i, e in enumerate(es, 1):
                kinds = " ".join(f"`{k}`" for k in e["kinds"])
                kind = "success" if "FIXED" in e["kinds"] else "failure" if ({"REFUTED", "REJECTED"} & set(e["kinds"])) else \
                       "question" if ({"CARD", "OPEN"} & set(e["kinds"])) else "tip" if "IDEA" in e["kinds"] else "note"
                lines += [ob.callout(kind, f"{i}. {kinds}".strip(), [ob.unlink_md(e["text"][:4000])]), ""]
            if ss:
                lines += ["Strategies named: " + ", ".join(ob.link(ob.STRAT[k][0]) for k in ss), ""]
            b.add("Findings", f"Findings {d}", "\n".join(lines))
        tot = {}
        for e in self.findings:
            for k in e["kinds"]:
                tot[k] = tot.get(k, 0) + 1
        rows = []
        for d in sorted(by, reverse=True):
            c = {}
            for e in by[d]:
                for k in e["kinds"]:
                    c[k] = c.get(k, 0) + 1
            rows.append([ob.link(f"Findings {d}", d), len(by[d]), c.get("FIXED", 0), c.get("IDEA", 0), c.get("CARD", 0), c.get("REFUTED", 0) + c.get("REJECTED", 0)])
        lines = [ob.front(["zeus/findings"], type="findings-index", entries=len(self.findings), days=len(by)), "# ZEUS Findings", "",
                 ob.callout("abstract", f"{len(self.findings)} findings over {len(by)} days", [
                     "The finder loop's memory (research/findings/LEDGER.md): every round, what it found, fixed, refuted or put on a card.",
                     " · ".join(f"{k} {tot[k]}" for k, _ in FIND_KINDS if k in tot)]), "",
                 ob.md_table(["Day", "Entries", "Fixed", "Ideas", "Cards", "Refuted / rejected"], rows), "",
                 f"Also: {ob.link('ZEUS Lessons')} (what was tested and rejected) · {ob.link('ZEUS Decisions')} · Back to {ob.link('ZEUS Home')}"]
        b.add("", "ZEUS Findings", "\n".join(lines))

    # ================================================================ business
    def _machines(self) -> list:
        out = []
        for ln in self.mm.splitlines():
            m = re.match(r"^\|\s*\*\*(\d+)\.\s*([^*]+)\*\*\s*(.*)$", ln)
            if not m:
                continue
            cells = [c.strip() for c in ("**" + m.group(2) + "**" + m.group(3)).strip().strip("|").split("|")]
            if len(cells) < 7:
                continue
            title = re.sub(r"\*\*", "", cells[0]).strip()
            out.append({"n": int(m.group(1)), "name": m.group(2).strip().rstrip(":"), "title": title, "cost": cells[1], "hours": cells[2],
                        "m3": cells[3], "m12": cells[4], "risk": cells[5], "steps": cells[6]})
        return out

    def business(self):
        ob, b = self.ob, self.b
        mnames = []
        for m in self.machines:
            name = f"Machine {m['n']} {m['name']}"
            sec = ob.section(self.mm, rf"^{m['n']}\.\s")
            lines = [ob.front(["zeus/business", "business/machine"], type="machine", n=m["n"], source="docs/MONEY_MACHINES.md"),
                     f"# Money machine {m['n']}: {ob.unlink_md(m['name'])}", "", ob.unlink_md(m["title"]), "",
                     ob.md_table(["Startup cost", "Hours / week", "At 3 months", "At 12 months"], [[ob.unlink_md(m["cost"]), m["hours"], ob.unlink_md(m["m3"]), ob.unlink_md(m["m12"])]]), "",
                     ob.callout("warning", "Risk", [ob.unlink_md(m["risk"])]), "", "## First steps", "", ob.unlink_md(m["steps"]), ""]
            if sec:
                lines += ["## The plan in full", "", ob.callout("note", "docs/MONEY_MACHINES.md", [ob.unlink_md(sec)[:7000]], "-"), ""]
            lines += [f"Back to {ob.link('ZEUS Business')}"]
            mnames.append(b.add("Business", name, "\n".join(lines)))
        ideas = [i for i in (self.work.get("ideas") or []) if isinstance(i, dict)]
        if ideas:
            lines = [ob.front(["zeus/business"], type="work", date=self.work.get("updated"), ideas=len(ideas)), "# More work (next to the bots)", "",
                     ob.callout("info", "Ranked ways to earn", [ob.unlink_md(ob.oneline(self.work.get("_about"), 400))]), ""]
            if self.work.get("first"):
                lines += ["## First moves", ""] + [f"- {ob.unlink_md(x)}" for x in self.work["first"] if isinstance(x, str)] + [""]
            lines += ["## The ideas", "", ob.md_table(["#", "Idea", "Verdict", "$ a month", "Hours", "Cost"], [[i.get("rank"), ob.unlink_md(i.get("name")), i.get("verdict"),
                      ob.unlink_md(i.get("usd_month")), ob.unlink_md(i.get("hours")), ob.unlink_md(i.get("cost"))] for i in ideas]), ""]
            for i in ideas:
                if i.get("why"):
                    lines += [ob.callout("note", f"{i.get('rank')}. {ob.unlink_md(i.get('name'))}", [ob.unlink_md(ob.oneline(i.get("why"), 900))], "-"), ""]
            sc = [x for x in (self.work.get("scams") or []) if isinstance(x, list) and x]
            if sc:
                lines += ["## Scams to skip", ""] + [f"- **{ob.unlink_md(x[0])}**: {ob.unlink_md(x[1] if len(x) > 1 else '')}" for x in sc] + [""]
            lines += [f"Source: `research/writeups/more-work-2026-11-17.md` · Back to {ob.link('ZEUS Business')}"]
            b.add("Business", "More work", "\n".join(lines))
        ag = self.agency
        leads = [x for x in (ag.get("leads") or []) if isinstance(x, dict)]
        if ag or self.agency_card:
            meta = ag.get("meta") or {}
            tiers, cats = {}, {}
            for x in leads:
                tiers[str(x.get("tier") or "-")] = tiers.get(str(x.get("tier") or "-"), 0) + 1
                cats[str(x.get("trade_label") or x.get("category") or "-")] = cats.get(str(x.get("trade_label") or x.get("category") or "-"), 0) + 1
            pk = [p for p in (ag.get("packages") or []) if isinstance(p, dict)]
            lines = [ob.front(["zeus/business", "business/agency"], type="agency", leads=len(leads)), "# The website agency", "",
                     ob.callout("info", "Status", [ob.unlink_md(x) for x in (self.agency_card.get("lines") or []) if isinstance(x, str)]
                                + [f"{'Sample' if ag.get('sample') else 'Real'} lead list for {ob.unlink_md(meta.get('city') or '-')}: {len(leads)} leads "
                                   f"({', '.join(f'tier {k} {v}' for k, v in sorted(tiers.items()))})."]), ""]
            if pk:
                lines += ["## Packages", "", ob.md_table(["Package", "Setup", "Monthly", "Pitch"], [[ob.unlink_md(p.get("name")), ob.usd(p.get("setup")), ob.usd(p.get("monthly")),
                                                                                                 ob.unlink_md(ob.oneline(p.get("pitch"), 200))] for p in pk]), ""]
            if cats:
                lines += ["## Lead trades", "", " · ".join(f"{ob.unlink_md(k)} {v}" for k, v in sorted(cats.items(), key=lambda kv: (-kv[1], kv[0]))), ""]
            lines += [f"Business names, phones and sites stay in the agency app, not here. Back to {ob.link('ZEUS Business')}"]
            b.add("Business", "Agency", "\n".join(lines))
        dec = [i for i in (b.decisions.get("items") or []) if isinstance(i, dict)]
        opn = [i for i in dec if (i.get("status") or "open") == "open"]
        lines = [ob.front(["zeus/business"], type="business"), "# ZEUS Business", "",
                 ob.callout("abstract", "Money beyond the trading bots", [f"{len(self.machines)} money machines · {len(ideas)} more-work ideas · "
                                                                          f"{len(leads)} agency leads · {len(opn)} open decisions"]), "",
                 "## Money machines (docs/MONEY_MACHINES.md)", ""]
        lines += [f"- {ob.link(n, m['name'])}: {ob.unlink_md(m['m3'])} a month at 3 months, {ob.unlink_md(m['m12'])} at 12" for n, m in zip(mnames, self.machines)] or ["_none_"]
        lines += ["", "## More", ""]
        if ideas:
            lines.append(f"- {ob.link('More work')}: {len(ideas)} ranked ideas")
        if ag or self.agency_card:
            lines.append(f"- {ob.link('Agency')}: the website agency")
        lines += [f"- {ob.link('ZEUS Decisions')}: {len(opn)} open of {len(dec)}", "", f"Back to {ob.link('ZEUS Home')}"]
        b.add("", "ZEUS Business", "\n".join(lines))

    # ================================================================ hooks into the brain's notes
    def day_extra(self, d: str) -> list:
        ob, out = self.ob, []
        fs = [f for f in self.facts if self.fact_day(f) == d]
        if fs:
            out += ["## Markets learned (Scout)", ""]
            for f in fs:
                lab = _src_label(f.get("src"))
                src = ob.link(f"Scout {lab}", f.get("src")) if lab and any(n == f"Scout {lab}" for _, n, _ in self.scout_notes) else ob.unlink_md(f.get("src"))
                out.append(f"- {src}: {ob.unlink_md(ob.oneline(f.get('t'), 300))}")
            out.append("")
        es = [e for e in self.findings if e["day"] == d]
        if es:
            c = {}
            for e in es:
                for k in e["kinds"]:
                    c[k] = c.get(k, 0) + 1
            out += ["## Findings", "", f"- {ob.link('Findings ' + d, f'{len(es)} finder entries')}"
                    + (": " + ", ".join(f"{k} {c[k]}" for k, _ in FIND_KINDS if k in c) if c else ""), ""]
        return out

    def home_block(self) -> list:
        ob = self.ob
        dec = [i for i in (self.b.decisions.get("items") or []) if isinstance(i, dict)]
        out = ["## Markets, findings, business", "",
               f"- {ob.link('ZEUS Markets')}: {len(self.facts)} Scout facts ({len(self.scout_notes)} sources), {len(self.hub_names)} Data hubs"]
        if "ZEUS Findings" in self.b.names:                      # only when the ledger is there (every [[link]] resolves)
            out.append(f"- {ob.link('ZEUS Findings')}: {len(self.findings)} finder-loop findings over {len(self.fdays)} days")
        out += [f"- {ob.link('ZEUS Business')}: {len(self.machines)} money machines, the agency, {len(dec)} decisions", ""]
        return out

    # ================================================================ brain_summary.json (PUBLIC)
    def summary(self, notes: dict) -> dict:
        b = self.b
        asofs = [str(x) for x in (self.crawler.get("asof"), (self.hubs.get("index") or {}).get("asof"), (self.hubs.get("bell") or {}).get("asof"))
                 if re.match(r"^20\d\d-\d\d-\d\dT\d\d:\d\d(:\d\d)?[-+]\d\d:\d\d$", str(x or ""))]
        asof = max(asofs) if asofs else (f"{b.days[-1]}T00:00:00-05:00" if b.days else "")
        aday = _day(asof)
        lo = _shift(aday, -6) if aday else ""
        n, new7 = {}, {}
        for rel, text in notes.items():
            top = rel.replace(os.sep, "/").split("/")[0]
            area = AREA_OF.get(top[:-3] if top.endswith(".md") else top, "system")
            n[area] = n.get(area, 0) + 1
            m = re.search(r'^date: "(20\d\d-\d\d-\d\d)"', text, re.M) or re.search(r"(20\d\d-\d\d-\d\d)", os.path.basename(rel))
            if m and lo and lo <= m.group(1) <= aday:
                new7[area] = new7.get(area, 0) + 1
        areas = [{"id": a, "label": lab, "n": n.get(a, 0), "new7": new7.get(a, 0)} for a, lab in AREAS]
        newest, per = [], {}
        for f in sorted(self.facts, key=lambda f: (self.fact_day(f), str(f.get("id"))), reverse=True):
            t, lab = public_text(f.get("t")), _src_label(f.get("src")) or str(f.get("src") or "")
            if t and self.fact_day(f) and per.get(lab, 0) < 1:          # the newest fact of each source, so one source never fills the list
                per[lab] = per.get(lab, 0) + 1
                newest.append({"area": "markets", "text": t, "from": public_text(f"Scout: {lab}", 60) or "Scout", "day": self.fact_day(f)})
        hub_items = []
        for fid, title, _, a in self.hub_names:
            h = self.hubs.get(fid) or {}
            v = h.get("verdict")
            t = public_text(h.get("headline") or (v.get("say") if isinstance(v, dict) else ""))
            if fid == "grades":
                g = self.hubs.get("today_grade") or {}
                t = public_text(f"The market hubs called {g.get('right')} of {g.get('calls')} proven calls right on {g.get('day')}.") if g.get("calls") else ""
            if t and _day(a):
                hub_items.append({"area": "markets", "text": t, "from": f"Data hub: {title}", "day": _day(a)})
        fx = []
        for d in self.fdays[::-1][:4]:
            es = [e for e in self.findings if e["day"] == d]
            c = {}
            for e in es:
                for k in e["kinds"]:
                    c[k] = c.get(k, 0) + 1
            bits = [f"{c[k]} {w}" for k, w in (("FIXED", "fixed"), ("IDEA", "new idea" if c.get("IDEA") == 1 else "new ideas"), ("REFUTED", "refuted"),
                                               ("REJECTED", "rejected"), ("CARD", "put to a yes / no")) if c.get(k)]
            fx.append({"area": "research", "text": f"The finder loop logged {len(es)} {'entry' if len(es) == 1 else 'entries'}" + (f": {', '.join(bits)}." if bits else "."),
                       "from": "Finder loop ledger", "day": d})
        wr = []
        for w in sorted(b.W, key=lambda w: (w["date"], w["stem"]), reverse=True)[:6]:
            t = public_text(f"New research: {w['short']} ({w['verdict']}).", 160)
            if t and _day(w["date"]):
                wr.append({"area": "research", "text": t, "from": "Research write-ups", "day": w["date"]})
        pool = hub_items[:5] + newest[:5] + fx[:2] + wr[:2]
        pool.sort(key=lambda x: (x["day"], {"markets": 0, "research": 1}.get(x["area"], 2)), reverse=True)
        seen, out = set(), []
        for x in pool:
            if x["text"] not in seen:
                seen.add(x["text"])
                out.append(x)
        out = out[:12]
        lessons = []
        for nm, code, _, n26, _u in sorted([x for x in getattr(b.more, "lesson_summary", []) if x[3]], key=lambda x: (-x[3], x[1]))[:3]:
            from tools import obsidian_more as OM
            plain = (OM.LESSON.get(code) or OM.FLAG.get(code) or ("", ""))[1]
            t = public_text(f"{plain} {n26} of the 2026 losing trades had this reason.", 200)
            if t:
                lessons.append({"text": t, "day": aday})
        total = len(notes)
        nw = sum(a["new7"] for a in areas)
        head = f"Olympus' brain: {total:,} linked notes, {nw:,} new this week."
        mk = [x for x in out if x["area"] == "markets"]
        if mk:
            head += f" Latest: {mk[0]['text'].rstrip('.')}."
        head = public_text(head, 260) or f"Olympus' brain holds {total:,} linked notes."
        return {"v": 1, "asof": asof, "total": total, "areas": areas, "newest": out, "lessons": lessons, "headline": head}


def _shift(day: str, n: int) -> str:
    import datetime as _dt
    try:
        return (_dt.date.fromisoformat(day) + _dt.timedelta(days=n)).isoformat()
    except ValueError:
        return ""


def write_summary(root: str, summary: dict) -> bool:
    """tools/web_public/nq/hubs/brain_summary.json, rewritten only when its text changed (and never with a leak). True = written."""
    bad = leaks(summary)
    if bad:
        raise ValueError(f"brain_summary would leak: {bad[:2]}")
    p = os.path.join(root, SUMMARY)
    text = json.dumps(summary, indent=1, ensure_ascii=False) + "\n"
    try:
        with open(p, encoding="utf-8") as fh:
            if fh.read() == text:
                return False
    except OSError:
        pass
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(p + ".tmp", p)
    return True
