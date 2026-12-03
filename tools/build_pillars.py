"""The FOUR PILLARS of the Olympus trading side (owner 2026-11-23 23:00 ET: "Orderflow and BLITZ alongside LIT and ATLAS are gonna make
us. Those are our 4 pillars"): LIT (Zlarior), ATLAS, BLITZ, ORDER FLOW. The static half of tools/web_public/pillars/ (the live half,
accounts / armed / today / 7-day clock / the day's thinking / tick days, comes from the PC's post in the browser: pillars/pillarscore.js).

    python tools/build_pillars.py           writes tools/web_public/pillars/pillars-data.json
    python tools/build_pillars.py --check   exit 1 when it is stale

Every number is read from a file in the repo and carries its source; nothing is typed in by hand except the words. Sources:
  LIT      research/lab/backtest_live.json periods (2026 H1 picked on / H2 check / 2021-25 reference) + tools/web_public/edge.json (last 40 sessions)
  ATLAS    research/second/atlas.json numbers (H1, H2, 2025, 2021-24) + edge.json
  BLITZ    research/writeups/blitz-review-2026-11-18.md span table (2026 Jan-Jun / Jul-Oct / 2021-25, $150 a trade, costs in)
  ORDER FLOW research/lab/orderflow.json (status, the 3 tick designs OF1-OF3, round-1 bar tests + round-2 LVN tests, each with spans)
Read only research; changes no bot, no model, no switch.
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tools", "web_public", "pillars", "pillars-data.json")
SRC = {
    "pillars": "research/lab/pillars.json",          # the lead's four-pillars research (status, spans, risks, next): the PRIMARY source
    "lit": "research/lab/backtest_live.json",
    "atlas": "research/second/atlas.json",
    "edge": "tools/web_public/edge.json",
    "blitz": "research/writeups/blitz-review-2026-11-18.md",
    "of": "research/lab/orderflow.json",
}
INSIGHTS = "research/learn/insights.json"        # "What the market taught us" (session day-marketlearn); until it lands: the SAMPLE fixture
INSIGHTS_FIXTURE = "tools/insights_fixture.json"
PILLAR_ALIAS = {"lit": "lit", "zlarior": "lit", "atlas": "atlas", "blitz": "blitz", "of": "of", "orderflow": "of", "order_flow": "of", "order flow": "of"}
STUDY_DAYS = 60                     # engine/tickrec.STUDY_DAYS: the order-flow study runs at 60 NQ tick days


def _load(rel):
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _n(v):
    try:
        f = float(str(v).replace(",", "").replace("$", "").replace("+", "").replace("%", "").replace("*", ""))
        return f if f == f else None
    except (TypeError, ValueError):
        return None


def sp(k, tpw, win, pf, usd_mo, maxdd=None, n=None):
    return {"k": k, "tpw": _n(tpw), "win": _n(win), "pf": _n(pf), "usd_mo": _n(usd_mo), "maxdd": -abs(_n(maxdd)) if _n(maxdd) is not None else None,
            "n": int(_n(n)) if _n(n) is not None else None}


def recent(bot):
    b = ((_load(SRC["edge"]) or {}).get("bots") or {}).get(bot)
    if not isinstance(b, dict):
        return None
    return sp(f"last {int(_n(b.get('sessions')) or 40)} sessions", b.get("tpw"), b.get("win"), b.get("pf"), b.get("usd_month"), None, b.get("n"))


def lit_spans():
    per = (_load(SRC["lit"]) or {}).get("periods") or {}
    out = []
    for key, label in (("2026 H1 (picked on)", "2026 H1"), ("2026 H2 (check)", "2026 H2"), ("2021-25 (reference)", "2021-25")):
        p = per.get(key)
        if isinstance(p, dict):
            out.append(sp(label, p.get("per_week"), p.get("win_pct"), p.get("pf"), p.get("per_month"), p.get("max_dd"), p.get("trades")))
    return out


def atlas_spans():
    num = (_load(SRC["atlas"]) or {}).get("numbers") or {}
    out = []
    for key, label in (("H1", "2026 H1"), ("H2", "2026 H2"), ("y2025", "2025"), ("y2124", "2021-24")):
        p = num.get(key)
        if isinstance(p, dict):
            out.append(sp(label, p.get("tpw"), p.get("win"), p.get("pf"), p.get("per_month"), p.get("max_dd"), p.get("trades")))
    return out


def blitz_spans():
    try:
        text = open(os.path.join(ROOT, SRC["blitz"]), encoding="utf-8").read()
    except OSError:
        return []
    out = []
    for label, rx in (("2026 H1", r"^\| 2026 Jan-Jun \|"), ("2026 H2", r"^\| 2026 Jul-Oct \|"), ("2021-25", r"^\| 2021-25 \(5m\) \|")):
        line = next((l for l in text.splitlines() if re.match(rx, l)), None)
        if not line:
            continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        # | Span | Trades | / week | Weeks with 2+ | Win % | Avg R | PF | Net | $ a month | Max DD |
        if len(c) >= 10:
            out.append(sp(label, c[2], c[4], c[6], c[8], c[9], c[1]))
    return out


def of_tests():
    d = _load(SRC["of"]) or {}
    rows = []
    def add(name, t, stage):
        if not isinstance(t, dict):
            return
        spans = []
        for k in ("2026 H1", "2026 H2", "2021-25"):
            v = t.get(k)
            if isinstance(v, dict):
                spans.append(sp(k, v.get("per_wk"), v.get("win%"), v.get("pf"), v.get("$/mo"), v.get("maxDD$"), v.get("n")))
            elif _n(v) is not None:                                   # a LIT-rule test: only the $ gained vs all-LIT in the span
                spans.append({"k": k, "tpw": None, "win": None, "pf": None, "usd_mo": None, "maxdd": None, "n": None, "net_vs_lit": _n(v)})
        rows.append({"id": "of_" + re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:50], "name": name, "stage": stage,
                     "verdict": "rejected" if "REJECT" in str(t.get("verdict", "")).upper() else "promising", "spans": spans,
                     "placebo_p": _n(t.get("placebo_p")), "holm_p": _n(t.get("holm_p"))})
    for name, t in (d.get("bar_tests") or {}).items():
        add(name, t, "round 1: bar proxies")
    for name, t in ((d.get("round2") or {}).get("standalone") or {}).items():
        add(name, t, "round 2: LVN stand-alone")
    return rows


SPAN_KEYS = (("2026H1", "2026 H1"), ("2026H2", "2026 H2"), ("2021-25", "2021-25"))


def research_pillars() -> dict:
    """research/lab/pillars.json (four-pillars-2026-11-23.md) by our ids: status, spans, basis, risks, next, accounts + the extras"""
    d = _load(SRC["pillars"]) or {}
    out = {}
    for p in d.get("pillars") or []:
        if not isinstance(p, dict):
            continue
        pid = "of" if p.get("id") == "orderflow" else p.get("id")
        spans = []
        for k, label in SPAN_KEYS:
            v = (p.get("spans") or {}).get(k)
            if isinstance(v, dict):
                spans.append(sp(label, v.get("tpw"), v.get("win"), v.get("pf"), v.get("usd_mo"), v.get("maxdd"), v.get("trades")))
        eh = p.get("edge_health") if isinstance(p.get("edge_health"), dict) else {}
        l40 = eh.get("last40") if isinstance(eh.get("last40"), dict) else None
        out[pid] = {"status": str(p.get("status") or ""), "spans": spans, "basis": str(p.get("basis") or ""),
                    "risks": [str(x) for x in p.get("risks") or []], "next": [str(x) for x in p.get("next") or []],
                    "accounts_note": [str(x) for x in p.get("accounts") or [] if str(x).lower() != "none"],
                    "light": eh.get("light"), "light_to": eh.get("data_to"),
                    "recent": sp(f"last 40 sessions · light {eh.get('light')}", l40.get("tpw"), l40.get("win"), l40.get("pf"), l40.get("usd_mo"), None, l40.get("trades")) if l40 else None,
                    "spans_note": str(p.get("spans_note") or ""), "readiness": p.get("readiness") if isinstance(p.get("readiness"), dict) else None,
                    "priors": p.get("priors") if isinstance(p.get("priors"), dict) else {}, "date": d.get("date")}
    return out


def lessons() -> tuple[dict, bool, str]:
    """{pillar: [{d, text, src}] newest first, <= 5 each}, sample?, source. Accepts {pillars: {id: [..]}}, {insights: [..]}, [..];
    a row's words in text / lesson / insight / title, its pillar in pillar / bot / strategy (lit, zlarior, atlas, blitz, orderflow)."""
    d, src, sample = _load(INSIGHTS), INSIGHTS, False
    if d is None:
        d, src, sample = _load(INSIGHTS_FIXTURE) or {}, INSIGHTS_FIXTURE, True
    rows = []
    if isinstance(d, dict) and isinstance(d.get("pillars"), dict):
        built = str(d.get("built") or "")[:10]
        for k, v in d["pillars"].items():
            if isinstance(v, dict):  # day-marketlearn shape: {name, lessons: [str], read: str, ...}
                rd = v.get("read")
                v = ([{"text": "Now: " + rd, "date": built, "source": "today's market read"}] if isinstance(rd, str) and rd else []) + \
                    [{"text": x, "date": built} for x in (v.get("lessons") or []) if isinstance(x, str)]
            for r in v if isinstance(v, list) else []:
                if isinstance(r, dict):
                    rows.append({**r, "pillar": k})
                elif isinstance(r, str):
                    rows.append({"pillar": k, "text": r})
    else:
        items = d if isinstance(d, list) else (d.get("insights") or d.get("rows") or d.get("items") or []) if isinstance(d, dict) else []
        rows = [r for r in items if isinstance(r, dict)]
    out = {"lit": [], "atlas": [], "blitz": [], "of": []}
    for r in rows:
        pid = PILLAR_ALIAS.get(str(r.get("pillar") or r.get("bot") or r.get("strategy") or "").strip().lower())
        text = str(r.get("text") or r.get("lesson") or r.get("insight") or r.get("title") or "").strip()
        if pid and text:
            out[pid].append({"d": str(r.get("date") or r.get("d") or "")[:10], "text": re.sub(r"[<>]", "", text)[:240],
                             "src": str(r.get("source") or r.get("src") or r.get("evidence") or "")[:120]})
    for k in out:
        out[k] = sorted(out[k], key=lambda x: x["d"], reverse=True)[:5]
    return out, sample, src


# ---------------- research per pillar (day-pillars4 2026-11-25: "more data, more research") ----------------
REJECTED = "docs/TESTED_AND_REJECTED.md"
IDEAMILL = "research/ideamill/summary.json"
OF_FILES = {"battery": "research/orderflow/battery_results.json", "study": "research/orderflow/results.json", "lab": "research/lab/orderflow.json"}
OF_LOOKS = 2                        # research/orderflow/PREREG_ticks.md: one first look, one final look after the backfill; no change after a look


def pillar_of(text: str, fam=None):
    """tools/web_public/pillars/pillarof.js pillarOf, in Python (the same rule, test-pinned): lit | atlas | blitz | of | None"""
    t = str(text or "")
    if re.search(r"order.?flow|\btick (data|recorder|profile|days?|study)|\breal ticks\b|\bcumulative delta\b|\bdelta (divergence|bars?)\b|footprint|\bLVN\b|\bCVD\b|absorption|stacked imbalance|block prints?", t, re.I):
        return "of"
    best, at = None, 10 ** 9
    for pid, rx in (("blitz", r"\bBLITZ\b|\bscalp"), ("atlas", r"\bATLAS\b|\bEMA pullback|\bMACD\b|\bS/R\b|account.?b\b"), ("lit", r"\bLIT\b|zlarior|\bCISD\b|\bsweep")):
        m = re.search(rx, t, re.I)
        if m and m.start() < at:
            at, best = m.start(), pid
    return best


def rejected_rows() -> dict:
    """docs/TESTED_AND_REJECTED.md, one row per bullet: {pillar: {"n": all rows for it, "rows": newest 12 [{d, title, text}]}} + "shared"."""
    try:
        text = open(os.path.join(ROOT, REJECTED), encoding="utf-8").read()
    except OSError:
        return {}
    out = {k: [] for k in ("lit", "atlas", "blitz", "of", "shared")}
    items, cur = [], None
    for line in text.splitlines():                    # a bullet can wrap onto the next lines: join them
        if line.startswith("- "):
            cur = [line[2:].strip()]; items.append(cur)
        elif cur is not None and line.strip() and not line.startswith("#"):
            cur.append(line.strip())
        else:
            cur = None
    for parts in items:
        body = " ".join(parts)
        m = re.match(r"\*\*(.+?)\*\*:?\s*(.*)", body)
        title, rest = (m.group(1), m.group(2)) if m else (re.split(r"[:(]", body, maxsplit=1)[0], body)
        dm = re.search(r"20\d\d-\d\d-\d\d", body)
        clean = lambda x, n: re.sub(r"[<>`*]", "", x).strip()[:n]  # noqa: E731
        # an idea mill or a whole-night edge hunt spans every pillar (find-tests 2026-12-02: the 11-30 hunt led with "Order flow" and was filed as ORDER FLOW)
        pid = "shared" if re.search(r"idea mill|edge hunt", title, re.I) else (pillar_of(title) or pillar_of(rest[:160]) or "shared")
        out[pid].append({"d": dm.group(0) if dm else "", "title": clean(re.sub(r"^20\d\d-\d\d-\d\d:?\s*", "", re.sub(r"\s*\(.*$", "", title)) or title, 110), "text": clean(rest, 300)})
    res = {}
    for k, v in out.items():
        v.sort(key=lambda x: x["d"], reverse=True)
        res[k] = {"n": len(v), "rows": v[:12]}
    return res


def idea_mill() -> dict | None:
    d = _load(IDEAMILL)
    if not isinstance(d, dict):
        return None
    c = d.get("counts") or {}
    fams = [f for f in d.get("families") or [] if isinstance(f, dict)]
    best = min(fams, key=lambda f: _n(f.get("simes_p")) if _n(f.get("simes_p")) is not None else 9, default=None)
    gates = sum(int(_n(c.get(k)) or 0) for k in ("G1_bh", "G2_dsr", "G3_holdouts", "G4_forward", "v3_stageA"))
    return {"made": str(d.get("made") or "")[:16], "data_end": str(d.get("data_end") or "")[:10], "ideas": int(_n(c.get("trials_total")) or 0),
            "scored": int(_n(c.get("scored")) or 0), "families": len(fams), "raw_p05": int(_n(c.get("raw_p_below_0.05")) or 0),
            "luck_p05": _n(c.get("expected_raw_p05_by_luck")), "passed": gates,
            "best": {"family": str(best.get("family") or ""), "p": _n(best.get("simes_p"))} if best else None, "src": IDEAMILL}


def of_progress() -> dict:
    """the order-flow research files (the PC's live tick count rides its post: lite.tr, read in the browser)"""
    bat, study, lab = (_load(OF_FILES[k]) or {} for k in ("battery", "study", "lab"))
    real = str(study.get("mode") or "").upper() == "REAL"
    r2 = lab.get("round2") if isinstance(lab.get("round2"), dict) else {}
    return {"tick_days_on_disk": int(_n(study.get("tick_days")) or 0), "study_mode": str(study.get("mode") or "none"), "looks_used": 1 if real else 0, "looks": OF_LOOKS,
            "battery_need": int(_n(bat.get("need")) or 0) or None, "battery_state": str(bat.get("state") or "")[:80], "battery_made": str(bat.get("made") or "")[:10],
            "proxy_tests": str(lab.get("status") or "")[:200], "round2_n": len(r2) if r2 else None, "src": ", ".join(OF_FILES.values())}


def build() -> dict:
    R = research_pillars()
    lit = R.get("lit", {}).get("spans") or lit_spans()
    atlas = R.get("atlas", {}).get("spans") or atlas_spans()
    blitz = R.get("blitz", {}).get("spans") or blitz_spans()
    ofd = _load(SRC["of"]) or {}
    tests = of_tests()
    g = lambda s, k: next((x for x in s if x["k"] == k), {})  # noqa: E731
    pf = lambda s, k: g(s, k).get("pf")  # noqa: E731
    designs = [{"id": k, "text": v} for k, v in (ofd.get("tick_designs") or {}).items()]
    gates = {"OF1": "Pass = more net $ than all LIT in both 2026 halves while keeping at least half the trades",
             "OF2": "Pass = more net $ than all LIT in both 2026 halves while keeping at least half the trades",
             "OF3": "Pass = PF >= 1.15 and net > 0 in each half, >= 0.5 trades a week, placebo p < 0.10"}
    pri = R.get("of", {}).get("priors") or {}
    for x in designs:
        x["gate"] = gates.get(x["id"], "")
        x["prior"] = str(pri.get(x["id"]) or "")
    pillars = [
        {"id": "lit", "name": "LIT", "alias": "Zlarior", "color": "#f1c14b", "bot": "lit", "state": "live",
         "status": "On the PC bot: MFFU Builder 50K eval + Builder 25K #2 eval",
         "edge": (f"Sweep, inducement, CISD; stop 1 tick beyond the sweep, one VIX-band target. PF {pf(lit, '2026 H1')} / {pf(lit, '2026 H2')} "
                  f"in the 2026 halves, {pf(lit, '2021-25')} over 2021-25 (barely positive before 2026)."),
         "spans": lit, "recent": R.get("lit", {}).get("recent") or recent("lit"), "src": SRC["pillars"] if R.get("lit") else f"{SRC['lit']} + {SRC['edge']}",
         "next": "Pass the Builder 50K eval, then the 25K #2; no rule change without the proof protocol (STATE.md, CLAUDE.md)."},
        {"id": "atlas", "name": "ATLAS", "alias": "EMA · MACD · S/R", "color": "#77db89", "bot": "atlas", "state": "live",
         "status": "On the PC bot: MFFU Builder 25K funded (3 small lobes, 1 trade a day each)",
         "edge": (f"Three small lobes that rarely trade together: London EMA pullback, MACD divergence at a sweep, NY level reclaim. "
                  f"At real fills: PF {pf(atlas, '2026 H1')} / {pf(atlas, '2026 H2')} in 2026, {pf(atlas, '2021-25') or pf(atlas, '2021-24')} over 2021-25."),
         "spans": atlas, "recent": R.get("atlas", {}).get("recent") or recent("atlas"), "src": SRC["pillars"] if R.get("atlas") else f"{SRC['atlas']} + {SRC['edge']}",
         "next": "First payout on the funded 25K: ask the max $1,000 at $2,100 profit (CLAUDE.md); keep the rules (358 tweaks found nothing better)."},
        {"id": "blitz", "name": "BLITZ", "alias": "the scalper", "color": "#9d59ee", "bot": "blitz", "state": "off",
         "status": "Built and switched off: paper only, meant for a Rapid eval (hidden on the dashboard since 2026-11-15)",
         "edge": (f"Rides a 1m band break for 30 minutes (checks every 30 min 11:00-15:30, 1.5 ATR stop, trail after +1R). "
                  f"PF {pf(blitz, '2026 H1')} / {pf(blitz, '2026 H2')} in 2026, {pf(blitz, '2021-25')} over 2021-25 ($150 a trade, costs in)."),
         "spans": blitz, "recent": None, "src": SRC["pillars"] if R.get("blitz") else SRC["blitz"],
         "chain": [
             {"key": "filter", "label": "Day filter", "help": "Trade a day only if yesterday's 09:30-16:00 range is at least 0.8 x the mean of the last 14."},
             {"key": "band", "label": "Noise band", "help": "Today's 09:30 open x (1 +/- sigma): sigma = the usual move for that minute over the last 14 sessions."},
             {"key": "check", "label": "30-min check", "help": "Only at the 1m closes 11:00, 11:30 ... 15:30: a close above the band = long, below = short."},
             {"key": "entry", "label": "Entry", "help": "Market at the next bar's open + 1 tick; max 6 a day, none after -3R; never against Zlarior or ATLAS."},
             {"key": "stop", "label": "Stop", "help": "The signal close -/+ 1.5 x ATR(14) of 5m bars; after +1R the stop trails 1.5R behind the best price."},
             {"key": "exit", "label": "30-min exit", "help": "Out at the close of the 30th bar after entry (the clock exit is where it earns), or flat by 15:55."}],
         "chain_src": "engine/blitz.py",
         "next": ("Stays OFF (owner switch). Its one paying use: next to Zlarior on a FUNDED 50K while LIT is flat (+$290-300 a month in 2026, "
                  "+$16 in 2021-25): needs the 50K funded first and new code (blitz-review-2026-11-18).")},
        {"id": "of", "name": "ORDER FLOW", "alias": "ticks, delta, absorption", "color": "#c9a7ff", "bot": None, "state": "notready",
         "status": f"Recording NQ ticks on the PC; the study runs at {STUDY_DAYS} tick days",
         "edge": ("Not proven yet: " + str(ofd.get("status") or "no result") + ". The real test needs tick data (who hit the bid / the ask)."),
         "spans": [], "recent": None, "src": f"{SRC['pillars']} + {SRC['of']}",
         "designs": designs, "tests": tests, "study_days": STUDY_DAYS, "trigger": ofd.get("tick_trigger") or "",
         "chain": [
             {"key": "record", "label": "Record ticks", "help": "NinjaTrader's tick recorder saves every NQ trade (price, size, side) on the PC."},
             {"key": "backfill", "label": "Backfill", "help": "Outside trading hours it asks NinjaTrader for older tick days, one at a time."},
             {"key": "days", "label": f"{STUDY_DAYS} tick days", "help": f"The study waits for {STUDY_DAYS} NQ tick days, so one lucky week cannot decide."},
             {"key": "study", "label": "Run OF1-OF3", "help": "research/orderflow/of_study.py runs the 3 pre-registered designs once (a 2nd, final look after the backfill)."},
             {"key": "verdict", "label": "Verdict", "help": "Each design has its pass rule written before the data: a pass goes to paper first, never straight to money."}],
         "chain_src": "research/writeups/orderflow-program-2026-11-23.md, engine/tickrec.py",
         "next": f"Keep the recorder on; at {STUDY_DAYS} tick days the PC runs OF1-OF3 by itself and posts one line (engine/tickrec autopilot)."},
    ]
    # the lead's research wins for the words it has: status, risks, next steps, the accounts it names, the basis of the numbers
    for p in pillars:
        r = R.get(p["id"])
        if not r:
            p.setdefault("risks", []); p["next"] = [p["next"]]; continue
        if r["status"]:
            p["status"] = r["status"]
        p["risks"], p["next"] = r["risks"], (r["next"] or [p["next"]])
        p["accounts_note"], p["basis"], p["research_date"] = r["accounts_note"], r["basis"], r["date"]
        if p["id"] == "of":
            p["spans_note"], p["readiness"] = r["spans_note"], r["readiness"]
            if r["readiness"] and r["readiness"].get("days_needed"):
                p["study_days"] = int(_n(r["readiness"]["days_needed"]) or STUDY_DAYS)
    L, lsample, lsrc = lessons()
    for p in pillars:
        p["lessons"] = L.get(p["id"], [])
    rj = rejected_rows()
    for p in pillars:
        p["rejected"] = rj.get(p["id"], {"n": 0, "rows": []})
    pillars[3]["progress"] = of_progress()
    return {"v": 2, "rejected_shared": rj.get("shared", {"n": 0, "rows": []}), "rejected_src": REJECTED, "mill": idea_mill(), "lessons_sample": lsample, "lessons_src": lsrc, "title": "The Four Pillars", "said": "Orderflow and BLITZ alongside LIT and ATLAS are gonna make us. Those are our 4 pillars.",
            "said_when": "2026-11-23 23:00 ET", "pillars": pillars, "sources": SRC}


def _public(doc):
    """the file is public: the bots the owner's switch hides (dashboard_view.json, engine/hidden_bots; default BLITZ) stay out"""
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    try:
        from engine import hidden_bots as HB
        return HB.scrub_public(doc)
    except ImportError:
        return doc


def main(argv) -> int:
    d = build()
    text = json.dumps(_public(d), separators=(",", ":"), ensure_ascii=False, sort_keys=True)
    if "--check" in argv:
        try:
            cur = open(OUT, encoding="utf-8").read()
        except OSError:
            cur = ""
        ok = cur.strip() == text
        print("pillars-data.json " + ("is fresh" if ok else "is STALE: run python tools/build_pillars.py"))
        return 0 if ok else 1
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"wrote {os.path.relpath(OUT, ROOT)}: " + ", ".join(f"{p['name']} {len(p['spans'])} spans" for p in d["pillars"])
          + f", {len(d['pillars'][3]['tests'])} order-flow tests")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
