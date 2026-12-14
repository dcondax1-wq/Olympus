"""Decision Network data (dp-strategy, Data Port Infinity 2026-12-14): every recorded decision with its alternatives, assumptions,
outcomes (HYPOTHETICAL = the study's estimate, ACTUAL = what was answered / happened) and lessons, and the links between decisions.

    python tools/dp/decision_build.py          -> tools/web_public/renaissance/dp/data/decision.json
    python tools/dp/decision_build.py --check  exit 1 when stale

Sources:
  tools/web_public/business/decisions.json   the Decide cards (question, why, options, impact by market, risk, recommendation,
                                             status, answered, closed note, superseded_by, source study)
  tools/web_public/business/accounts.json    "decisions": the owner steps the Business page lists (no alternatives recorded)
  docs/STATE_HISTORY.md, STATE.md            the owner's decisions taken in chat ("## Owner decisions <date>" sections, "<date> owner
                                             decisions: a; b; c" lines): decided, alternatives not recorded
Links: superseded_by and a card id named in another card's notes ("replaced by"), the same source study ("same evidence"), and
the same area ("same area", for the overview only). Records naming the hidden bot are dropped whole (tools/dp/common.py).
Deterministic: asof = the newest date in the records.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.dp import common  # noqa: E402

NAME = "decision"
F_DEC = ROOT / "tools" / "web_public" / "business" / "decisions.json"
F_ACC = ROOT / "tools" / "web_public" / "business" / "accounts.json"
F_HIST = ROOT / "docs" / "STATE_HISTORY.md"
F_STATE = ROOT / "STATE.md"
DATE = re.compile(r"(20\d\d-\d\d-\d\d)")
STATUS = {"open": "Open: waiting for the owner", "waiting": "Waiting on an outside answer", "later": "Later", "yes": "Decided: yes",
          "no": "Decided: no", "done": "Done / replaced", "superseded": "Superseded", "decided": "Decided in chat", "step": "Owner step"}
AREAS = [  # first match wins; the overview groups by these (a label, never a judgement)
    ("payout", "Payouts", r"payout"),
    ("fleet", "Buying accounts", r"\bbuy|rebuy|re-buy|purchase|eval now|refill|lucid|fundednext|budget|tripwire|second-50k|rapid-eod-50k"),
    ("rapid", "Rapid EOD", r"\brapid"),
    ("atlas", "ATLAS", r"\batlas"),
    ("zlarior", "Zlarior (LIT)", r"zlarior|\blit\b|lit-"),
    ("kalshi", "Kalshi (paper)", r"kalshi"),
    ("ops", "Operations", r"."),
]
MARKETS = [("jan_jun", "Jan-Jun 2026-like market"), ("jul_oct", "Jul-Oct 2026-like market"), ("y2021_25", "2021-25-like market")]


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


def short(q: str, n: int = 64) -> str:
    q = re.sub(r"\s+", " ", str(q or "")).strip()
    q = re.sub(r"^(Funded 25K|Card \d+):\s*", "", q)
    return q if len(q) <= n else q[: n - 1].rsplit(" ", 1)[0].rstrip(" .,;:-") + "…"


def area_of(*texts) -> str:
    t = " ".join(str(x or "") for x in texts).lower()
    for aid, _, rx in AREAS:
        if re.search(rx, t):
            return aid
    return "ops"


def date_of(s):
    m = DATE.search(str(s or ""))
    return m.group(1) if m else None


def files_of(src: str) -> list:
    """'research/writeups/a.md (Card 2); tools/x.py' -> the repo paths named (existing files only)"""
    out = []
    for part in re.split(r"[;,]\s*|\s+->\s+", str(src or "")):
        p = re.sub(r"\s*\(.*$", "", part.strip())
        if p and "/" in p and (ROOT / p).exists() and p not in out:
            out.append(p)
    return out


def cards() -> list:
    d = load(F_DEC) or {}
    out = []
    for i in d.get("items") or []:
        if not isinstance(i, dict) or not i.get("id"):
            continue
        st = str(i.get("status") or "open").lower()
        opts = [str(o) for o in (i.get("options") or [])]
        rec = str(i.get("recommend") or "").lower() or None
        options = [{"id": o, "label": o.upper() if len(o) <= 5 else o, "chosen": st == o, "recommended": rec == o} for o in opts]
        hypo = []
        by = i.get("usd_month_by") or {}
        for k, lab in MARKETS:
            v = by.get(k)
            if isinstance(v, (int, float)):
                hypo.append({"market": k, "label": lab, "usd_month": v})
        assumptions = []
        if i.get("why"):
            assumptions.append({"k": "Why it was asked", "text": i["why"]})
        if i.get("applies"):
            assumptions.append({"k": "What a yes changes", "text": i["applies"]})
        if i.get("risk"):
            assumptions.append({"k": "Risk (from the study)", "text": i["risk"]})
        if i.get("valued"):
            assumptions.append({"k": "How the $ was valued", "text": str(i["valued"])})
        if i.get("waiting_on"):
            assumptions.append({"k": "Waiting on", "text": str(i["waiting_on"])})
        answered = i.get("answered")
        actual = {"status": st, "label": STATUS.get(st, st), "date": date_of(answered), "how": str(answered) if answered else None,
                  "note": None}
        lesson = None                                  # only a retired card carries a lesson: why it was replaced / dropped
        if st in ("superseded", "done") and i.get("closed_note"):
            lesson = i["closed_note"]
        else:
            actual["note"] = i.get("closed_note") or i.get("answered_note") or i.get("answer") or None
        out.append({"id": i["id"], "kind": "card", "question": i.get("question"), "short": short(i.get("question")),
                    "area": area_of(i["id"], i.get("question")), "status": st, "status_label": STATUS.get(st, st),
                    "added": date_of(i.get("added")), "answered": date_of(answered), "options": options, "recommend": rec,
                    "recommend_why": i.get("recommend_why"), "assumptions": assumptions,
                    "hypo": hypo, "hypo_text": i.get("impact"), "hypo_usd": i.get("usd_month"),
                    "actual": actual, "lesson": lesson, "triaged": date_of(i.get("triage")), "next": i.get("next"), "revisit": i.get("revisit"),
                    "superseded_by": i.get("superseded_by"), "evidence": files_of(i.get("source")),
                    "src": {"file": rel(F_DEC), "id": i["id"]}})
    return out


def steps() -> list:
    d = load(F_ACC) or {}
    out = []
    for n, s in enumerate(d.get("decisions") or [], start=1):
        if not isinstance(s, str) or not s.strip():
            continue
        out.append({"id": f"step-{n}", "kind": "step", "question": s.strip(), "short": short(s.split(":")[0] if ":" in s[:40] else s),
                    "area": area_of(s), "status": "step", "status_label": STATUS["step"], "added": date_of(d.get("updated")), "answered": None,
                    "options": [], "recommend": None, "recommend_why": None, "assumptions": [], "hypo": [], "hypo_text": None, "hypo_usd": None,
                    "actual": {"status": "step", "label": "Not recorded as done", "date": None, "how": None, "note": None},
                    "lesson": None, "triaged": None, "next": None, "revisit": None, "superseded_by": None, "evidence": [rel(F_ACC)],
                    "src": {"file": rel(F_ACC), "id": f"decisions[{n - 1}]"}})
    return out


def chat() -> list:
    """owner decisions taken in chat: STATE_HISTORY '## Owner decisions <date>' sections (top-level bullets) and STATE.md
    '<date> ... owner decisions: a; b; c' lines. Alternatives are not recorded there: said so on the page."""
    out = []

    def add(day, txt, src, where):
        txt = re.sub(r"\s+", " ", txt).strip().rstrip(".")
        if len(txt) < 8:
            return
        out.append({"id": f"chat-{day}-{len(out) + 1}", "kind": "chat", "question": txt, "short": short(txt), "area": area_of(txt),
                    "status": "decided", "status_label": STATUS["decided"], "added": day, "answered": day, "options": [], "recommend": None,
                    "recommend_why": None, "assumptions": [], "hypo": [], "hypo_text": None, "hypo_usd": None,
                    "actual": {"status": "decided", "label": "Decided by the owner in chat", "date": day, "how": "chat", "note": None},
                    "lesson": None, "triaged": None, "next": None, "revisit": None, "superseded_by": None, "evidence": [src], "src": {"file": src, "id": where}})

    t = text(F_HIST)
    for sec in re.split(r"^## ", t, flags=re.M)[1:]:
        head, _, body = sec.partition("\n")
        if not re.match(r"Owner decisions", head):
            continue
        day = date_of(head)
        if not day:
            continue
        for ln in body.splitlines():
            if ln.startswith("## "):
                break
            m = re.match(r"- (.+)", ln)
            if m:
                add(day, m.group(1), rel(F_HIST), head.strip())
    for ln in text(F_STATE).splitlines():
        m = re.match(r"- (20\d\d-\d\d-\d\d)\b.{0,24}?owner decisions:\s*(.+)", ln)
        if m:
            for part in m.group(2).split(";"):
                add(m.group(1), part, rel(F_STATE), f"{m.group(1)} owner decisions")
    return out


def link(decs: list):
    ids = {d["id"] for d in decs}
    by_src: dict = {}
    for d in decs:
        d["related"] = []
        for f in d["evidence"]:
            if (f.startswith("research/") or f.startswith("docs/")) and f not in (rel(F_HIST), rel(F_STATE)):
                by_src.setdefault(f, []).append(d["id"])
    for d in decs:
        rel_ = {}
        sb = d.get("superseded_by")
        if sb in ids:
            rel_[sb] = "replaced by"
        notes = " ".join(str(x or "") for x in (d["actual"].get("note"), d.get("lesson"), d.get("next")))
        for o in ids:
            if o != d["id"] and o not in rel_ and re.search(r"(?<![\w-])" + re.escape(o) + r"(?![\w-])", notes):
                rel_[o] = "named in its notes"
        for f in d["evidence"]:
            for o in by_src.get(f, []):
                if o != d["id"] and o not in rel_:
                    rel_[o] = "same evidence"
        d["related"] = [{"id": k, "why": v} for k, v in sorted(rel_.items())]
    back = {}
    for d in decs:
        for r in d["related"]:
            if r["why"] == "replaced by":
                back.setdefault(r["id"], []).append(d["id"])
    for d in decs:
        have = {r["id"] for r in d["related"]}
        for o in back.get(d["id"], []):
            if o not in have:
                d["related"].append({"id": o, "why": "replaces"})
        d["related"].sort(key=lambda r: r["id"])


def build() -> dict:
    decs = common.clean(cards() + steps() + chat())          # hidden-bot / private records go BEFORE the links are drawn
    per_day: dict = {}
    for d in decs:                                           # chat ids numbered after the clean: no gap hints at a dropped record
        if d["kind"] == "chat":
            per_day[d["added"]] = per_day.get(d["added"], 0) + 1
            d["id"] = d["src"]["n"] = f"chat-{d['added']}-{per_day[d['added']]}"
            d["src"].pop("n", None)
    link(decs)
    dates = [x for d in decs for x in (d.get("added"), d.get("answered")) if x]
    for p, k in ((F_DEC, "updated"), (F_ACC, "updated")):
        v = date_of((load(p) or {}).get(k))
        if v:
            dates.append(v)
    counts = {}
    for d in decs:
        counts[d["status"]] = counts.get(d["status"], 0) + 1
    order = {"open": 0, "waiting": 1, "later": 2, "step": 3, "yes": 4, "no": 5, "decided": 6, "done": 7, "superseded": 8}
    decs.sort(key=lambda d: (order.get(d["status"], 9), -(int((d.get("added") or "0000-00-00").replace("-", ""))), d["id"]))
    return {"v": 1, "kind": "dp-decision", "asof": max(dates) if dates else None,
            "src": [rel(p) for p in (F_DEC, F_ACC, F_HIST, F_STATE) if p.exists()],
            "rule": "HYPOTHETICAL = the study's estimate before the decision (backtest / Monte Carlo, by market). ACTUAL = what was answered or "
                    "happened, from the record. Nothing here changes a live setting.",
            "areas": [{"id": a, "title": t} for a, t, _ in AREAS], "statuses": STATUS, "counts": counts, "decisions": decs}


if __name__ == "__main__":
    sys.exit(common.main(NAME, build))
