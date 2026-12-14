"""The Data tab's index (renaissance/data.html): one small file with the real counts and as-of dates of every data source the site
already publishes, so the phone reads ~5 KB instead of ~4 MB of source files.

    python tools/data_brain_build.py           # writes tools/web_public/renaissance/databrain.json
    python tools/data_brain_build.py --check   # in step with the published files? (exit 1 = stale: run it without --check)

Only published site files are read (tools/web_public/...), and only counts, dates and the sources' own one-line status come out:
no rows, no notes, no names. A source whose file is missing is left out (printed), never invented. Built: day-kgraph 2026-12-14.

Data Port home (day-dp-a 2026-12-14, docs/DATAPORT.md): also the home's count strip ("counts": notes, links and the vault's trade /
research / decision / strategy notes, all from kgraph.json; a count whose file or group is missing is null = shown as missing, never 0)
and, per source, the times the Source Health page shows: "observed" (the newest data inside the file), "processed" (the time the file
states it was built, UTC) and its schedule ("max_h" / "weekday" from tools/freshness.py, the site's own freshness limits; null = no
fixed schedule, it changes when the work changes). The page decides current / stale at view time. Deterministic: no wall clock.
"""
import collections
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
OUT = os.path.join(WEB, "renaissance", "databrain.json")
sys.path.insert(0, ROOT)
try:                                       # the site's freshness limits (tools/freshness.py); without it a source has no schedule
    from tools import freshness as FR
except Exception:  # noqa: BLE001
    FR = None


def load(rel):
    with open(os.path.join(WEB, rel), encoding="utf-8") as fh:
        return json.load(fh)


def day(s):
    """'2026-12-11 21:03 ET' / '2026-12-10T04:57:14Z' -> '2026-12-11'"""
    s = str(s or "")
    return s[:10] if len(s) >= 10 and s[4] == "-" and s[7] == "-" else ""


def clip(s, n=150):
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def n_(v):
    return f"{v:,}"


def count(v):
    """a count the source keeps as a number or as the list itself"""
    return len(v) if isinstance(v, (list, dict)) else int(v or 0)


KIND = {"app": "apps", "writeup": "write-ups", "run": "backtest runs", "rejected": "rejected ideas", "event": "events", "quiz": "quiz cards",
        "money": "money notes", "kalshi": "Kalshi notes", "term": "terms", "rule": "rules"}


# ------------------------------------------------------------------------------------------------ one function per source
def graph():
    d = load("renaissance/kgraph.json")
    return {"notes": len(d["n"]), "links": len(d["e"]) // 2, "groups": len(d["g"]), "asof": d.get("asof", ""),
            "g": [[label, c] for _k, label, c in sorted(d["g"], key=lambda g: -g[2])]}


# the home's count strip: what the knowledge base (the ZEUS Brain vault, published as kgraph.json) holds. Group keys as kgraph_build
# writes them ([key, label, count]); a group that is not there is null (missing), never 0.
STRIP = [("notes", "Notes", "notes in the ZEUS Brain vault"), ("links", "Links", "links between the vault's notes"),
         ("trade", "Trades", "trade notes in the vault"), ("research", "Research", "research notes in the vault"),
         ("decide", "Decisions", "decision notes in the vault"), ("strategy", "Strategies", "strategy notes in the vault")]


def strip():
    try:
        d = load("renaissance/kgraph.json")
    except (OSError, ValueError):
        d = None
    groups = {}
    if isinstance(d, dict):
        for g in d.get("g") or []:
            if isinstance(g, (list, tuple)) and len(g) >= 3:
                groups[str(g[0])] = g[2]
            elif isinstance(g, dict):
                groups[str(g.get("id") or g.get("key"))] = g.get("n", g.get("count"))
    out = []
    for key, label, what in STRIP:
        n = None
        if isinstance(d, dict):
            if key == "notes":
                n = len(d.get("n") or []) or None
            elif key == "links":
                e = d.get("e") or []
                n = (len(e) // 2 if e and not isinstance(e[0], (list, dict)) else len(e)) or None
            else:
                v = groups.get(key)
                n = int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None
        out.append({"id": key, "label": label, "n": n, "what": what, "src": "renaissance/kgraph.json"})
    return out


def utc(v):
    """a file's own stated time -> 'YYYY-MM-DDTHH:MMZ' (UTC); '' when it states none. A date alone stays a date."""
    if v in (None, "") or isinstance(v, bool):
        return ""
    if isinstance(v, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v.strip()):
        return v.strip()
    t = FR.parse_time(v) if FR else None
    if not t:
        return ""
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def stated(files):
    """the newest time the files state about themselves (freshness.TIME_KEYS, then a 'generated' stamp), as utc() writes it"""
    best = ("", 0.0)
    keys = tuple(getattr(FR, "TIME_KEYS", ())) + ("generated",)
    for f in files:
        try:
            d = load(f)
        except (OSError, ValueError):
            continue
        if not isinstance(d, dict):
            continue
        for k in keys:
            v = d.get(k)
            t = FR.parse_time(v) if (FR and v not in (None, "")) else None
            if t:
                if t > best[1]:
                    best = (utc(v), t)
                break
    return best[0]


def schedule(card):
    """the site's own freshness limit for the card's files (tools/freshness.py: max age in hours, weekday hours?), the processed time
    the file states about itself, and the schedule in words. No limit = no fixed schedule: it changes when the work changes."""
    table = {}
    try:
        table = FR.table() if FR else {}
    except Exception:  # noqa: BLE001
        table = {}
    table = {**NIGHTLY_OWN, **table}
    lim = next((table[f] for f in card.get("src", []) if f in table), None)
    if not card.get("processed"):
        card["processed"] = stated(card.get("src", []))
    card.setdefault("observed", "")
    if lim:
        h = float(lim["max_h"])
        card["max_h"], card["weekday"] = round(h, 1), bool(lim["weekday"])
        card["sched"] = ("nightly" if h <= 48 else "weekly" if h <= 7 * 24 else f"every {round(h / 24)} days") + (" (weekdays)" if lim["weekday"] else "")
    else:
        card["max_h"], card["weekday"], card["sched"] = None, False, "no fixed schedule: changes when the work changes"
    return card


# sources the freshness table does not list but that say themselves they are rebuilt every night
NIGHTLY_OWN = {"nq/hubs/index.json": {"max_h": 36.0, "weekday": True, "label": "Market Brain hubs (its own nightly block)"}}


def price():
    d = load("nq/data_health.json")
    files = d["files"]
    st = collections.Counter(f.get("status", "") for f in files)
    bad = st.get("red", 0)
    return {"id": "price", "title": "Price data", "icon": "candles", "what": "The NQ, ES, VIX and options bar files every bot and backtest reads",
            "big": [len(files), "files"],
            "stats": [["rows", n_(sum(int(f.get("rows") or 0) for f in files))], ["last session", d.get("last_session", "")],
                      ["red / amber / green", f"{st.get('red', 0)} / {st.get('amber', 0)} / {st.get('green', 0)}"]],
            "line": clip(d.get("say")), "state": "bad" if bad else ("warn" if st.get("amber") else "ok"),
            "asof": day(d.get("built")), "asof_kind": "checked", "href": "../nq/datahealth.html", "src": ["nq/data_health.json"],
            "observed": day(d.get("last_session") or d.get("to"))}


def archive_cov():
    d = load("aegis/data/coverage.json")
    cards = {c["label"]: c for c in d.get("cards", [])}
    five = cards.get("NQ 5m sessions (verified)", {}).get("value", "")
    of = cards.get("Full order-flow sessions", {}).get("value", "")
    done, _, total = five.partition(" complete / ")
    return {"id": "archive", "title": "Price history archive", "icon": "layers", "what": "Every NQ trading day since 2021, counted bar by bar in the cloud",
            "big": [int(done) if done.strip().isdigit() else five, f"of {n_(int(total)) if total.strip().isdigit() else total} days complete"],
            "stats": [["5m bars from", first_day(cards)], ["1m sessions", cards.get("NQ 1m sessions (verified)", {}).get("value", "").replace(" complete / ", " of ")],
                      ["order-flow days", of.replace(" trading days", "")]],
            "line": clip(d.get("verdict")), "state": "ok" if d.get("status") == "done" else "warn",
            "asof": day(d.get("generated")), "asof_kind": "counted", "href": "../aegis/ops.html", "src": ["aegis/data/coverage.json"],
            "observed": last_day(cards)}


def first_day(cards):
    for c in cards.values():
        m = re.search(r"(\d{4}-\d{2}-\d{2}) \.\.", c.get("note", ""))
        if m:
            return m.group(1)
    return ""


def last_day(cards):
    """the newest verified 5m session (the coverage note '2021-10-18 .. 2026-12-03; ...')"""
    m = re.search(r"\.\. (\d{4}-\d{2}-\d{2})", (cards.get("NQ 5m sessions (verified)") or {}).get("note", ""))
    return m.group(1) if m else ""


def search():
    d = load("jarvis/search-index.json")
    c = d.get("counts", {})
    top = sorted(c.items(), key=lambda kv: -kv[1])[:3]
    return {"id": "search", "title": "Search index", "icon": "search", "what": "What JARVIS searches when you ask: apps, write-ups, backtest runs, rules, terms",
            "big": [len(d.get("docs", [])), "documents"],
            "stats": [[KIND.get(k, k), n_(v)] for k, v in top],
            "line": f"{len(c)} kinds: " + ", ".join(KIND.get(k, k) for k in c), "state": "ok", "asof": "", "asof_kind": "", "href": "more.html", "src": ["jarvis/search-index.json"]}


def research():
    a = load("archive/index.json")
    h = load("research/hub.json")
    c = h.get("counts", {})
    return {"id": "research", "title": "Research library", "icon": "flask", "what": "Everything we tested: stored backtest runs, write-ups and every idea's verdict",
            "big": [count(a.get("runs")), "backtest runs"],
            "stats": [["write-ups", n_(count(a.get("writeups")))], ["ideas", n_(sum(c.values()))],
                      ["live / leads / rejected", f"{c.get('live', 0)} / {c.get('lead', 0)} / {c.get('rejected', 0)}"]],
            "line": f"{c.get('decide', 0)} ideas wait for a yes or no; {count(a.get('datasets'))} datasets behind the runs.", "state": "ok",
            "asof": max(day(a.get("built")), day(h.get("built"))), "asof_kind": "built", "href": "../archive/", "src": ["archive/index.json", "research/hub.json"]}


def orderflow():
    d = load("nq/of_days.json")
    r = load("nq/replay/index.json")
    days = [x[0] for x in d.get("days", [])]
    return {"id": "orderflow", "title": "Order-flow recordings", "icon": "wave", "what": "Recorded NQ sessions: who hit the bid or the ask, minute by minute (study days)",
            "big": [len(days), "study days"],
            "stats": [["from", min(days) if days else ""], ["to", max(days) if days else ""], ["replay days", str(len(r.get("days", [])))]],
            "line": "Replays: " + (r.get("from", "") + " to " + r.get("to", "") if r.get("days") else "none yet"), "state": "ok",
            "asof": max(days + [r.get("to", "")]) if days else r.get("to", ""), "asof_kind": "last day", "href": "../nq/orderflow.html",
            "src": ["nq/of_days.json", "nq/replay/index.json"], "observed": max(days + [r.get("to", "")]) if days else r.get("to", "")}


def hubs():
    d = load("nq/hubs/index.json")
    hub_ids = [h.get("id") if isinstance(h, dict) else str(h) for h in d.get("hubs", [])]
    nightly = d.get("nightly") or {}
    steps = (nightly.get("steps") or {}).get("hubs") or {}
    ok = sum(1 for v in steps.values() if isinstance(v, dict) and v.get("ok"))
    return {"id": "hubs", "title": "Market Brain hubs", "icon": "brain", "what": "The nightly hubs the bots read: day plan, news, liquidity, twins, intermarket, order flow, edge",
            "big": [len(hub_ids), "hubs"],
            "stats": [["rebuilt last night", f"{ok} of {len(steps) or len(hub_ids)}"], ["failed", str(len(nightly.get("failed") or []))]],
            "line": ", ".join(hub_ids), "state": "ok" if nightly.get("ok") and not nightly.get("failed") else "warn",
            "asof": day(d.get("asof")), "asof_kind": "rebuilt", "href": "../nq/market.html", "src": ["nq/hubs/index.json"],
            "observed": day(d.get("asof")), "processed": utc(nightly.get("finished") or d.get("asof"))}


def brain():
    d = load("brain/learn.json")
    j = d.get("journal", [])
    st = collections.Counter(x.get("status", "") for x in j)
    dates = [x.get("date", "") for x in j if x.get("date")]
    return {"id": "brain", "title": "The Brain", "icon": "spark", "what": "What each bot learned from its trades. Research only: nothing here changes a live rule",
            "big": [len(j), "lessons"],
            "stats": [[k or "other", str(v)] for k, v in st.most_common(3)],
            "line": clip(d.get("line")), "state": "ok", "asof": max(dates) if dates else day(d.get("built_from")), "asof_kind": "newest lesson",
            "href": "../brain/learned.html", "src": ["brain/learn.json"], "observed": max(dates) if dates else ""}


def city():
    d = load("datacity/city.json")
    s = d.get("summary", {})
    data, guard = s.get("data", {}), s.get("guard", {})
    gold = (guard.get("classes") or {}).get("gold", 0)
    return {"id": "city", "title": "Data City", "icon": "city", "what": "Every pattern idea tried on 5 years of NQ, as a city (now inside Cities and Hellas)",
            "big": [int(guard.get("tried") or 0), "ideas tried"],
            "stats": [["tested", n_(int(guard.get("tested") or 0))], ["gold", str(gold)], ["trading days", n_(int(data.get("days") or 0))]],
            "line": f"{n_(int(data.get('events') or 0))} market events, {data.get('first_day', '')} to {data.get('last_day', '')}.", "state": "ok",
            "asof": day(d.get("built")), "asof_kind": "built", "href": "../cities/", "src": ["datacity/city.json"], "observed": day(data.get("last_day") or d.get("last_day"))}


def journal():
    d = load("journal/edge.json")
    up = d.get("upto", {})
    return {"id": "journal", "title": "Trade journal", "icon": "book", "what": "Every backtest trade of the live rules (LIT and ATLAS), costs in. History, not money made",
            "big": [len(d.get("rows", [])), "trades"],
            "stats": [["LIT up to", up.get("lit", "")], ["ATLAS up to", up.get("atlas", "")]],
            "line": "", "state": "ok", "asof": day(d.get("built")), "asof_kind": "built", "href": "../journal/", "src": ["journal/edge.json"],
            "observed": max([day(v) for v in up.values() if day(v)] or [""])}


def decisions():
    d = load("business/decisions.json")
    st = collections.Counter(x.get("status", "") for x in d.get("items", []))
    return {"id": "decisions", "title": "Decisions", "icon": "check", "what": "Every yes / no the business asked, with what it would earn and the answer",
            "big": [len(d.get("items", [])), "decisions"],
            "stats": [["open", str(st.get("open", 0))], ["waiting", str(st.get("waiting", 0))], ["answered", str(st.get("yes", 0) + st.get("no", 0) + st.get("done", 0))]],
            "line": "", "state": "warn" if st.get("open") else "ok", "asof": day(d.get("updated")), "asof_kind": "updated", "href": "../board/",
            "src": ["business/decisions.json"]}


def catalog():
    d = load("pinakes/catalog.json")
    t = d.get("totals", {})
    return {"id": "catalog", "title": "Data catalogue", "icon": "table", "what": "Every table Olympus keeps, browsable and searchable (Pinakes)",
            "big": [int(t.get("tables") or 0), "tables"],
            "stats": [["rows", n_(int(t.get("rows") or 0))], ["districts", str(len(d.get("districts", [])))]],
            "line": ", ".join(f"{k} {v.get('tables', 0)}" for k, v in (d.get("counts") or {}).items()), "state": "ok",
            "asof": day(d.get("built")), "asof_kind": "built", "href": "../pinakes/", "src": ["pinakes/catalog.json"]}


SOURCES = [price, archive_cov, search, research, orderflow, hubs, brain, city, journal, decisions, catalog]


def build():
    try:
        g = graph()
    except (OSError, ValueError, KeyError, TypeError) as e:              # no graph published: the home says so, never zeros
        g, miss = None, [f"graph: {type(e).__name__}"]
    else:
        miss = []
    out = {"v": 1, "kind": "olympus-databrain", "note": "counts and dates of the site's published data (tools/data_brain_build.py)",
           "asof": "", "src": [], "graph": g, "counts": strip(), "cards": [], "missing": miss}
    for fn in SOURCES:
        try:
            out["cards"].append(schedule(fn()))
        except (OSError, ValueError, KeyError, TypeError) as e:          # a source not published here: left out, said so
            out["missing"].append(f"{fn.__name__}: {type(e).__name__}")
    out["asof"] = max([c.get("asof", "") for c in out["cards"]] + [(g or {}).get("asof", "")])
    out["src"] = sorted({"renaissance/kgraph.json", *(f for c in out["cards"] for f in c.get("src", []))})
    return out


def dumps(d):
    return json.dumps(d, ensure_ascii=False, separators=(",", ":"), sort_keys=False).replace('},{"id"', '},\n{"id"') + "\n"


def main(argv):
    d = build()
    text = dumps(d)
    if "--check" in argv:
        try:
            with open(OUT, encoding="utf-8") as fh:
                old = fh.read()
        except OSError:
            old = ""
        if old == text:
            print(f"databrain: in step with the site's data ({len(d['cards'])} sources)")
            return 0
        print("databrain: OUT OF DATE: run python tools/data_brain_build.py")
        return 1
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print(f"wrote {os.path.relpath(OUT, ROOT)}: {len(d['cards'])} sources, {sum(c['n'] is not None for c in d['counts'])} of {len(d['counts'])} counts, {len(text):,} bytes" + (f"; missing: {d['missing']}" if d["missing"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
