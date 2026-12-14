"""ORACLE's search index and daily briefing (dp-oracle, day-dp-d 2026-12-14, docs/DATAPORT.md; owner's brief §7: "an evidence-grounded
analyst across the Data Port ... search actual records, traverse the graph ... highlight only genuinely retrieved nodes").

    python tools/dp/oracle_build.py            write renaissance/dp/data/oracle_index.json + briefing.json
    python tools/dp/oracle_build.py --check    exit 1 when either file is not what the repo gives (stale)

oracle_index.json: one record per real entry of Olympus's own files, for the phone's extractive search (dp/oraclecore.js: BM25 + the
Knowledge Graph's links + date filters). Nothing is generated: every record's words are cut from its file. The vault notes themselves
(kgraph.json, ~1,000 notes + their links) are NOT copied here: the page reads kgraph.json, so the two never disagree. Records:
    writeup   research/writeups/*.md       front matter title / family / date / status (+ the verdict tools/writeups_index.py gives),
                                           summary, the section headings; `note` = the vault Research note made from it (its source:)
    report    research/*.md reports, research/**/RESULT*.md / RESULTS / VERDICT / CARD (not research/handoff/): first heading, the
                                           first paragraph, the headings
    ledger    research/findings/LEDGER.md  the finder loop's table rows (date, finding, $ / risk, status) and its dated notes
    strategy  STRATEGY.md                  each section (heading + first paragraph); the LIT part links the "Zlarior (LIT)" note
    rejected  docs/TESTED_AND_REJECTED.md  every "Tested and rejected" entry (date, what, numbers, where)
    decision  business/decisions.json      the Decide cards (question, why, impact, risk, status, added); `note` = its vault card
Each record: {id, kind, title, text, date ("" = undated), src (repo path), note (a kgraph.json note id, "" = none), status, refs}.
`sources` lists each source with its real record count and newest date (ORACLE's "Search Authorized" list and its stale check).

briefing.json: the newest learning, deterministic: every record (and dated vault note) from the newest record date and the two days
before it (widened to 7 days when that holds fewer than 8), newest first, at most 40. asof = that newest date (no wall clock).
common.publish drops every record that names the hidden bot or trips the privacy scan (account ids, emails, secrets).
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.dp import common as C  # noqa: E402

KGRAPH = os.path.join(ROOT, "tools", "web_public", "renaissance", "kgraph.json")
VAULT = os.path.join(ROOT, "vault", "ZEUS Brain")
DECISIONS = os.path.join(ROOT, "tools", "web_public", "business", "decisions.json")
LIT_NOTE = "Zlarior (LIT)"          # the vault's note for the strategy STRATEGY.md describes (its first part)
TEXT_MAX = 760
MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
ISO = re.compile(r"(20\d\d)-(\d\d)-(\d\d)")
DMY = re.compile(r"\b(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* (20\d\d)\b")
REPORT_NAMES = re.compile(r"^(RESULTS?|VERDICT|CARD|REPORT|FINAL_REPORT|SUMMARY)[^/]*\.md$", re.I)
DATED = ("writeup", "report", "ledger", "rejected", "decision")


# ------------------------------------------------------------------------------------------------ text helpers
def rel(p: str) -> str:
    return os.path.relpath(p, ROOT).replace(os.sep, "/")


def read(p: str) -> str:
    try:
        with open(p, encoding="utf-8") as fh:
            return fh.read().replace("\r\n", "\n")
    except (OSError, UnicodeDecodeError):
        return ""


def plain(s: str) -> str:
    """markdown -> plain words (links, emphasis, code marks, tags, list / quote / table marks out)"""
    s = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", s)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"^\s*(?:[-*+]|\d+\.|>+)\s+", "", s, flags=re.M)
    s = re.sub(r"\[![\w-]+\][-+]?", "", s)
    s = s.replace("**", "").replace("__", "").replace("`", "").replace("|", " ")
    return re.sub(r"\s+", " ", s).strip()


def clip(s: str, n: int = TEXT_MAX) -> str:
    s = s.strip()
    if len(s) <= n:
        return s
    cut = s[:n - 1]
    sp = cut.rfind(" ")
    return (cut[:sp] if sp > n * 0.6 else cut).rstrip(" ,;:-") + "…"


def iso(y, m, d) -> str:
    try:
        return date(int(y), int(m), int(d)).isoformat()
    except ValueError:
        return ""


def date_in(s: str) -> str:
    """the first real date in s: 2026-12-11 or 16 Oct 2026 ("" = none)"""
    m = ISO.search(s or "")
    if m:
        d = iso(*m.groups())
        if d:
            return d
    m = DMY.search(s or "")
    return iso(m.group(3), MONTHS[m.group(2).lower()[:3]], m.group(1)) if m else ""


def front(text: str):
    """(front-matter dict, body)"""
    meta = {}
    if text.startswith("---\n"):
        end = text.find("\n---", 3)
        if end > 0:
            for ln in text[4:end].splitlines():
                if ":" in ln and not ln.startswith(" "):
                    k, v = ln.split(":", 1)
                    meta[k.strip().lower()] = v.strip().strip('"')
            text = text[end + 4:].lstrip("\n")
    return meta, text


def first_para(body: str, skip_titles=True) -> str:
    """the first real paragraph (not a heading, table, code block, front matter or callout head)"""
    out, code = [], False
    for ln in body.split("\n"):
        s = ln.strip()
        if s.startswith("```"):
            code = not code
            if out:
                break
            continue
        if code:
            continue
        if not s:
            if out:
                break
            continue
        if s.startswith("#") or s.startswith("|") or s.startswith("<") or re.match(r"^>\s*\[!", s) or (skip_titles and s.startswith("---")):
            if out:
                break
            continue
        out.append(s)
    return plain(" ".join(out))


def headings(body: str, n: int = 10) -> list:
    hs = [plain(m.group(1)) for m in re.finditer(r"^#{2,3}\s+(.+)$", body, re.M)]
    return [h for h in hs if h][:n]


WRITEUP_NAMES = {os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "research", "writeups", "*.md"))}


def refs_in(s: str) -> list:
    """repo paths a record cites (research/..., docs/..., tools/..., or a bare write-up name such as atlas2-2026-11-26.md): kept so
    ORACLE can show them and follow a write-up to its vault note"""
    out = []
    for m in re.finditer(r"(?<![\w/.-])((?:(?:research|docs|tools|engine|data)/[\w./+-]+|[\w.+-]+)\.(?:md|json|py|csv))\b", s or ""):
        p = m.group(1).rstrip(".")
        if "/" not in p:
            if p not in WRITEUP_NAMES:
                continue
            p = "research/writeups/" + p
        if p not in out:
            out.append(p)
    return out[:6]


def rec(kind, rid, title, text, dt, src, note="", status="", refs=None):
    """one record; empty fields are left out (the page reads a missing field as empty)"""
    r = {"id": rid, "kind": kind, "title": clip(plain(title), 160), "text": clip(text), "src": src}
    for k, v in (("date", dt or ""), ("note", note or ""), ("status", clip(plain(status or ""), 300)), ("refs", refs or [])):
        if v:
            r[k] = v
    return r


# ------------------------------------------------------------------------------------------------ the vault links (real notes only)
def kgraph():
    try:
        with open(KGRAPH, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {"n": [], "e": [], "g": [], "asof": ""}


COLS = ["name", "title", "g", "deg", "x", "y", "summary", "date"]     # kgraph.json's row fields before dp-graph named them in "cols"


def note_rows(kg) -> list:
    """kgraph.json's rows as dicts, read by the field names in kg["cols"] (dp-graph: name, title, g, deg, x, y, summary, date, nid, c);
    without "cols", the first 8 fields in that order. A title "" means the same as the name."""
    cols = kg.get("cols") or COLS
    at = {c: i for i, c in enumerate(cols)}
    out = []
    for r in kg.get("n", []):
        get = (lambda k, d="", r=r: r[at[k]] if k in at and at[k] < len(r) and r[at[k]] is not None else d)
        name = str(get("name"))
        out.append({"name": name, "title": get("title") or name, "g": get("g", -1), "summary": get("summary"), "date": get("date")})
    return out


def research_notes(ids: set) -> dict:
    """research/writeups/<file>.md -> the vault Research note made from it (its front matter `source:`), only notes kgraph.json has"""
    out = {}
    for p in sorted(glob.glob(os.path.join(VAULT, "Research", "*.md"))):
        m = re.search(r'^source:\s*"?([^"\n]+)"?', read(p)[:1500], re.M)
        stem = os.path.basename(p)[:-3]
        if m and stem in ids:
            out[m.group(1).strip()] = stem
    return out


# ------------------------------------------------------------------------------------------------ the sources
def writeups(rnotes):
    from tools import writeups_index as WI
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "research", "writeups", "*.md"))):
        if os.path.basename(p).upper() == "INDEX.MD":
            continue
        meta, body = front(read(p))
        title = meta.get("title") or next((plain(m.group(1)) for m in re.finditer(r"^#\s+(.+)$", body, re.M)), "") or os.path.basename(p)[:-3]
        status = meta.get("status") or ""
        verdict = WI.verdict(status)
        status = status if status.lower().startswith(verdict) else (verdict + ": " + status if status else verdict)
        summ = meta.get("summary") or first_para(body)
        hs = headings(body, 8)
        text = " ".join(x for x in (summ, ("Sections: " + "; ".join(hs) + ".") if hs else "") if x)
        dt = date_in(meta.get("date", "")) or date_in(os.path.basename(p)) or date_in(title)
        out.append(rec("writeup", "w:" + os.path.basename(p)[:-3], title, text, dt, rel(p), rnotes.get(rel(p), ""),
                       status, refs_in(body[:4000])))
        if meta.get("family") and meta["family"] != "-":
            out[-1]["family"] = meta["family"]
    return out


def report_files():
    top = [p for p in sorted(glob.glob(os.path.join(ROOT, "research", "*.md"))) if not os.path.basename(p).startswith("DASHBOARD_")]
    lit = sorted(glob.glob(os.path.join(ROOT, "research", "lit", "*.md")))
    deep = []
    for dp, dns, fns in os.walk(os.path.join(ROOT, "research")):
        dns[:] = sorted(d for d in dns if not d.startswith(".") and d not in ("handoff", "writeups", "lit"))
        if os.path.normpath(dp) == os.path.join(ROOT, "research"):
            continue
        deep += [os.path.join(dp, f) for f in sorted(fns) if REPORT_NAMES.match(f)]
    return top + lit + sorted(deep)


def reports():
    out = []
    for p in report_files():
        meta, body = front(read(p))
        m = re.search(r"^#\s+(.+)$", body, re.M)
        r = rel(p)
        title = meta.get("title") or (plain(m.group(1)) if m else "") or r.split("/")[-2] + " " + os.path.basename(p)[:-3]
        para = first_para(body[m.end():] if m else body)
        hs = headings(body, 8)
        if not para and not hs:
            continue
        text = " ".join(x for x in (para, ("Sections: " + "; ".join(hs) + ".") if hs else "") if x)
        dt = date_in(meta.get("date", "")) or date_in(r) or date_in(title) or date_in(body[:300])
        status = meta.get("status") or next((plain(x) for x in re.findall(r"^\**(?:verdict|result)\**\s*[:-]\s*(.+)$", body[:3000], re.M | re.I)), "")
        out.append(rec("report", "r:" + r[len("research/"):-3], title, text, dt, r, "", status, refs_in(body[:3000])))
    return out


def md_year_date(s: str, year_hint: str = "2026") -> str:
    """'2026-11-24', '12-12 21:30 ET' (the ledger's short form: this year) -> an ISO date"""
    d = date_in(s[:40])
    if d:
        return d
    m = re.match(r"\s*(\d\d)-(\d\d)\b", s)
    return iso(year_hint, m.group(1), m.group(2)) if m else ""


def ledger():
    p = os.path.join(ROOT, "research", "findings", "LEDGER.md")
    out, k = [], 0
    for ln in read(p).split("\n"):
        if ln.startswith("|") and not re.match(r"^\|[\s|:-]+\|$", ln):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) < 4 or cells[0].lower() == "date":
                continue
            dt = md_year_date(cells[0])
            find, risk, status = plain(cells[1]), plain(cells[2]), plain(cells[3])
            k += 1
            out.append(rec("ledger", f"l:{k}", find, find + (" · $ / risk: " + risk if risk and risk != "-" else ""), dt, rel(p), "", status, refs_in(ln)))
        elif ln.startswith("- ") and re.match(r"- (?:20\d\d-)?\d\d-\d\d\b", ln):
            body = plain(ln[2:])
            dt = md_year_date(ln[2:])
            body2 = re.sub(r"^(?:20\d\d-)?\d\d-\d\d(?:\s+\d\d:\d\d\s*ET)?\s*", "", body)
            st = ""
            for w in ("REJECTED", "REFUTED", "FIXED", "SKIPPED", "SURVIVOR", "NEW", "FOUND"):
                if re.search(r"\b" + w + r"\b", body2[:200]):
                    st = w.lower()
                    break
            k += 1
            out.append(rec("ledger", f"l:{k}", body2[:1].upper() + body2[1:], body2, dt, rel(p), "", st, refs_in(ln)))
    return out


def strategy():
    p = os.path.join(ROOT, "STRATEGY.md")
    text = read(p)
    out, k = [], 0
    parts = re.split(r"^(#{1,3}\s+.+)$", text, flags=re.M)
    lit_part = True
    for i in range(1, len(parts), 2):
        head = plain(parts[i].lstrip("#"))
        if re.match(r"^##\s+Previous strategy", parts[i]):
            lit_part = False
        para = first_para(parts[i + 1] if i + 1 < len(parts) else "")
        if not para:
            continue
        k += 1
        out.append(rec("strategy", f"s:{k}", head, para, "", "STRATEGY.md", LIT_NOTE if lit_part else "", "live" if lit_part else "shadow",
                       refs_in(parts[i] + parts[i + 1][:2000])))
    return out


def rejected(rnotes):
    p = os.path.join(ROOT, "docs", "TESTED_AND_REJECTED.md")
    items, cur = [], None
    for ln in read(p).split("\n"):
        if ln.startswith("- "):
            cur = [ln[2:]]
            items.append(cur)
        elif cur is not None and ln.startswith("  ") and ln.strip():
            cur.append(ln.strip())
        elif not ln.strip():
            cur = None
    out = []
    for k, parts in enumerate(items, 1):
        raw = " ".join(parts)
        body = plain(raw)
        dt = date_in(body[:14]) or date_in(body[:240])
        what = re.sub(r"^\d{4}-\d{2}-\d{2}\s*", "", body)
        title = re.split(r"\s\(|:\s", what, maxsplit=1)[0]
        refs = refs_in(raw)
        note = next((rnotes[r] for r in refs if r in rnotes), "")
        st = "insufficient data" if re.search(r"INSUFFICIENT", raw) else ("already rejected" if re.search(r"ALREADY REJECTED|already rejected", raw) else "rejected")
        out.append(rec("rejected", f"x:{k}", title, what, dt, rel(p), note, st, refs))
    return out


def decisions(ids):
    try:
        with open(DECISIONS, encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return []
    out = []
    for i in d.get("items") or []:
        if not isinstance(i, dict) or not i.get("id"):
            continue
        parts = [("Why", i.get("why")), ("Impact", i.get("impact")), ("Risk", i.get("risk")), ("Claude recommends " + str(i.get("recommend") or "-"), i.get("recommend_why"))]
        text = " ".join(f"{a}: {plain(str(b))}" for a, b in parts if b)
        note = "Decide " + str(i["id"])
        out.append(rec("decision", "d:" + str(i["id"]), str(i.get("question") or i["id"]), text, date_in(str(i.get("added") or "")),
                       rel(DECISIONS), note if note in ids else "", str(i.get("status") or "open"), refs_in(str(i.get("source") or ""))))
    return out


SOURCES = [  # (kind, label, where): ORACLE's authorized sources, in this order
    ("note", "ZEUS Brain vault notes + links", "tools/web_public/renaissance/kgraph.json"),
    ("writeup", "Research write-ups", "research/writeups/"),
    ("report", "Research reports and results", "research/ (reports, RESULT / VERDICT / CARD files)"),
    ("rejected", "Tested and rejected", "docs/TESTED_AND_REJECTED.md"),
    ("ledger", "Findings ledger", "research/findings/LEDGER.md"),
    ("strategy", "The live strategy (LIT)", "STRATEGY.md"),
    ("decision", "Decide cards", "tools/web_public/business/decisions.json"),
]


def collect():
    kg = kgraph()
    ids = {r["name"] for r in note_rows(kg)}
    rnotes = research_notes(ids)
    recs = writeups(rnotes) + reports() + rejected(rnotes) + ledger() + strategy() + decisions(ids)
    seen, out = set(), []
    for r in recs:                     # ids unique (first wins), every note link a real kgraph note
        if r["id"] in seen:
            continue
        seen.add(r["id"])
        if r.get("note") and r["note"] not in ids:
            del r["note"]
        out.append(r)
    return kg, out


def sources_of(kg, recs):
    rows = []
    for kind, label, where in SOURCES:
        if kind == "note":
            dates = [r["date"] for r in note_rows(kg) if r["date"]]
            n = len(kg.get("n", []))
        else:
            mine = [r for r in recs if r["kind"] == kind]
            dates = [r["date"] for r in mine if r.get("date")]
            n = len(mine)
        rows.append({"kind": kind, "label": label, "where": where, "records": n, "newest": max(dates) if dates else ""})
    return rows


def build_index():
    kg, recs = collect()
    recs = C.clean(recs)               # the privacy / hidden-bot pass first, so counts and dates describe what ships
    dates = [r["date"] for r in recs if r.get("date")] + ([kg["asof"]] if kg.get("asof") else [])
    return {
        "v": 1, "kind": "olympus-oracle-index", "asof": max(dates) if dates else "",
        "note": "ORACLE's records: cut word for word from Olympus's own files (no generated text). The vault notes and their links are read from "
                "kgraph.json at run time. Built by tools/dp/oracle_build.py.",
        "src": [w for _k, _l, w in SOURCES],
        "kg": {"asof": kg.get("asof", ""), "src": kg.get("src", ""), "notes": len(kg.get("n", [])), "links": len(kg.get("e", [])) // 2},
        "sources": sources_of(kg, recs),
        "docs": recs,
    }


KIND_ORDER = {"rejected": 0, "writeup": 1, "report": 2, "decision": 3, "ledger": 4, "note": 5}
PER_KIND = {"rejected": 12, "writeup": 6, "report": 6, "decision": 5, "ledger": 4, "note": 6}


def build_briefing(index=None):
    """the newest learning of EACH source (its newest record date and the two days before; 7 days when that holds fewer than 3),
    so a busy ops log never hides the newest research. Newest first; asof = the newest date of all."""
    idx = index or build_index()
    kg = kgraph()
    recs = [r for r in idx["docs"] if r["kind"] in DATED and r.get("date")]
    linked = {r["note"] for r in recs if r.get("note")}
    groups = {k: lab for k, lab, _n in kg.get("g", [])}
    gkeys = [g[0] for g in kg.get("g", [])]
    for row in note_rows(kg):            # dated vault notes that are events (trades, days, news): not the ones a record already covers
        if not row["date"] or row["name"] in linked:
            continue
        gk = gkeys[row["g"]] if isinstance(row["g"], int) and 0 <= row["g"] < len(gkeys) else ""
        if gk not in ("trade", "day", "news"):
            continue
        r = {"id": "n:" + row["name"], "kind": "note", "title": row["title"], "text": row["summary"] or row["title"], "date": row["date"],
             "src": "vault/ZEUS Brain", "note": row["name"], "status": groups.get(gk, gk), "group": gk}
        recs.append(r)
    out, windows = [], {}
    for kind in KIND_ORDER:
        mine = [r for r in recs if r["kind"] == kind]
        if not mine:
            continue
        newest = max(r["date"] for r in mine)
        nd = date.fromisoformat(newest)
        lo = (nd - timedelta(days=2)).isoformat()
        win = [r for r in mine if lo <= r["date"] <= newest]
        if len(win) < 3:
            lo = (nd - timedelta(days=6)).isoformat()
            win = [r for r in mine if lo <= r["date"] <= newest]
        win.sort(key=lambda r: (r["date"], r["id"]), reverse=True)
        windows[kind] = {"from": lo, "to": newest, "records": len(win)}
        out += win[:PER_KIND[kind]]
    out.sort(key=lambda r: (r["date"], -KIND_ORDER.get(r["kind"], 9), r["id"]), reverse=True)
    asof = out[0]["date"] if out else ""
    return {"v": 1, "kind": "olympus-oracle-briefing", "asof": asof, "src": idx["src"], "windows": windows,
            "note": "The newest records of each source (its newest record date and the two days before it), newest first. "
                    "Built by tools/dp/oracle_build.py from oracle_index.json and kgraph.json.",
            "records": C.clean(out)}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    idx = build_index()
    docs = {"oracle_index": idx, "briefing": build_briefing(idx)}
    if "--check" in argv:
        bad = [n for n, d in docs.items() if not C.check(n, d)]
        print("oracle: " + ("in step (%d records, as of %s)" % (len(idx["docs"]), idx["asof"]) if not bad else "STALE: " + ", ".join(bad) + " -> python tools/dp/oracle_build.py"))
        return 1 if bad else 0
    for n, d in docs.items():
        changed = C.publish(n, d)
        print(f"{n}.json {'written' if changed else 'unchanged'}")
    print(f"oracle: {len(idx['docs'])} records, as of {idx['asof']}; sources " + ", ".join(f"{s['kind']} {s['records']}" for s in idx["sources"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
