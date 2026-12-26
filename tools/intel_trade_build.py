"""tools/intel_trade_build.py -- the small derived files behind the eleven trading hubs of the Data page (docs/projects/PLAN.md section 3, lane d-trade).

    python tools/intel_trade_build.py            write tools/web_public/renaissance/intel/data/trade-*.json
    python tools/intel_trade_build.py --check    build in memory, compare nothing, write nothing (exit 1 if a rule below is broken)

Reads files already in the repo, sends nothing, needs no network. Rules: no price bars, no account ids, no fills of the PC: one row a trade of the
TESTED record (R, minutes, context), one row a session (percent), one row a release (percent), one row an idea. The hidden paper bot is "the paper scalper".

trade-trades.json       LIT and ATLAS replayed on past futures bars (research/anatomy), costs in, one row a trade
trade-days.json         one row an NQ session: move %, range %, VIX of the evening before, trend of the 20 sessions before
trade-events.json       one row a US release: NQ's move 5 min / 60 min / to 16:00 ET, in percent, against the same clock time on days without a release
trade-research.json     the foundry's ideas with every number that killed them, and the graded claims of the order-flow study
trade-form.json         the two bots since the tested record ends (research/lab/edge_health.json), and their form by quarter
"""
from __future__ import annotations

import argparse
import bisect
import collections
import csv
import datetime as dt
import json
import math
import os
import re
import statistics as st
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tools", "web_public", "renaissance", "intel", "data")
ET = ZoneInfo("America/New_York")
HIDDEN = re.compile(r"blitz", re.I)


def p(*a):
    return os.path.join(ROOT, *a)


def jload(*a):
    with open(p(*a), encoding="utf-8") as f:
        return json.load(f)


def num(x, d=3):
    if isinstance(x, bool) or x is None:
        return None
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return round(x, d) if math.isfinite(x) else None


def clean(o):
    """the hidden paper bot never appears by name"""
    if isinstance(o, str):
        return HIDDEN.sub("the paper scalper", o)
    if isinstance(o, list):
        return [clean(x) for x in o]
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    return o


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def enum(rows, i, order=None):
    """replace column i by an index into a list of its values"""
    seen = collections.Counter(r[i] for r in rows if r[i] is not None)
    vals = [v for v in (order or []) if v in seen] + sorted((v for v in seen if v not in (order or [])), key=lambda v: -seen[v])
    ix = {v: k for k, v in enumerate(vals)}
    for r in rows:
        r[i] = ix.get(r[i])
    return vals


SESS = ["London 02-05", "London late 05-08", "NY pre 08-09:30", "NY AM 09:30-11:30", "NY lunch 11:30-13:30", "NY PM 13:30-16"]
VIXB = ["VIX <15", "VIX 15-20", "VIX 20-25", "VIX 25+"]


def trades(days):
    cols = ["bot", "day", "mod", "dow", "side", "exit", "r", "mins", "sess", "vixb", "vix", "mfe", "mae", "stop", "setup", "d1", "news", "eff", "tmfe"]
    rows = []
    for b, f in (("LIT", "trades_lit.json"), ("ATLAS", "trades_atlas.json")):
        d = jload("research", "anatomy", f)
        for x in d["rows"]:
            t = dict(zip(d["cols"], x))
            g = days.get(t["day"])
            rows.append([b, t["day"], t["mod"], t["dow"], t["side"], t["exit"], num(t["r"], 2), int(t["mins"] or 0), t["session"], t["vix_band"], num(t["vix"], 1), num(t["mfe_r"], 2), num(t["mae_r"], 2),
                         num(t["risk_pts"], 1), t.get("s_lvl_type") if b == "LIT" else t.get("s_setup"), t.get("d1"), 1 if t.get("news_day") else 0, g[4] if g else None, int(t.get("t_mfe") or 0)])
    rows.sort(key=lambda r: (r[1], r[2]))
    enums = {}
    for name, order in (("bot", ["LIT", "ATLAS"]), ("dow", ["Mon", "Tue", "Wed", "Thu", "Fri"]), ("side", ["long", "short"]), ("exit", None), ("sess", SESS), ("vixb", VIXB), ("setup", None), ("d1", ["with", "against"])):
        enums[name] = enum(rows, cols.index(name), order)
    a = jload("research", "anatomy", "trades_lit.json")
    return {"v": 1, "built": now(), "kind": "tested", "source": "research/anatomy/trades_lit.json + trades_atlas.json", "asof": max(r[1] for r in rows), "made": a.get("built"),
            "how": "The live rules replayed on past NQ futures bars, costs in. R = the result divided by the risk of that trade. Not fills, not account money.",
            "cols": cols, "enums": enums, "rows": rows}


def daily():
    vix = {r["date"]: float(r["close"]) for r in csv.DictReader(open(p("data", "VIX_1d.csv"), encoding="utf-8"))}
    vd = sorted(vix)
    bars = []
    for r in csv.DictReader(open(p("data", "NQ_1d.csv"), encoding="utf-8")):
        d = dt.datetime.fromtimestamp(int(float(r["time"])), dt.timezone.utc).strftime("%Y-%m-%d")
        bars.append((d, float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])))
    out = []
    for i, (d, o, h, l, c) in enumerate(bars):
        k = bisect.bisect_left(vd, d) - 1
        eff = None
        if i >= 21:                                        # known before the session: the 20 closes that came before it
            cl = [b[4] for b in bars[i - 21:i]]
            path = sum(abs(a - b) for a, b in zip(cl[1:], cl))
            eff = round((cl[-1] - cl[0]) / path, 3) if path else 0.0
        pc = bars[i - 1][4] if i else o
        out.append([d, round(100 * (c / pc - 1), 2), round(100 * (h - l) / o, 2), vix[vd[k]] if k >= 0 else None, eff, 1 if h > l and abs(c - o) / (h - l) >= 0.55 else 0])
    return out


def days_file(rows):
    return {"v": 1, "built": now(), "kind": "recorded", "source": "data/NQ_1d.csv + data/VIX_1d.csv", "asof": rows[-1][0],
            "how": "move = close to close, range = high to low as % of the open. vix = the VIX close of the evening before. eff = how straight the 20 sessions before were: +1 straight up, -1 straight down, 0 back and forth. trend = the day closed far from its open (55% of its range or more).",
            "cols": ["day", "move", "range", "vix", "eff", "trend"], "rows": rows}


KIND = [("cpi", re.compile(r"\bCPI\b")), ("nfp", re.compile(r"Payroll|jobs report", re.I)), ("ppi", re.compile(r"\bPPI\b")), ("fomc", re.compile(r"FOMC rate|rate decision", re.I))]
KNAME = {"cpi": "CPI (inflation)", "nfp": "Jobs report", "ppi": "PPI (producer prices)", "fomc": "Fed decision"}


def events():
    T, O, C = [], [], []
    with open(p("data", "NQ_5m.csv"), encoding="utf-8") as f:
        r = csv.reader(f)
        h = next(r)
        it, io, ic = h.index("time"), h.index("open"), h.index("close")
        for x in r:
            T.append(int(float(x[it]))); O.append(float(x[io])); C.append(float(x[ic]))
    ix = {t: i for i, t in enumerate(T)}

    def move(day, hm):
        y, m, d = map(int, day.split("-")); H, M = map(int, hm.split(":"))
        t = int(dt.datetime(y, m, d, H, M, tzinfo=ET).timestamp())
        e = int(dt.datetime(y, m, d, 15, 55, tzinfo=ET).timestamp())
        i = ix.get(t)
        if i is None:
            return None
        def to(s):
            j = ix.get(s)
            return None if j is None else round(100 * (C[j] / O[i] - 1), 3)
        a, b, c = to(t), to(t + 55 * 60), to(e)
        return None if a is None or b is None else [a, b, c]

    seen, rows = set(), []
    for r in csv.DictReader(open(p("data", "news", "events.csv"), encoding="utf-8")):
        k = next((k for k, rx in KIND if rx.search(r["event"])), None)
        if not k or (k, r["date"]) in seen:
            continue
        m = move(r["date"], r["time_et"])
        if m:
            seen.add((k, r["date"])); rows.append([k, r["date"], r["time_et"]] + m)
    rows.sort(key=lambda r: r[1])
    busy = {r[1] for r in rows}
    alld = sorted({dt.datetime.fromtimestamp(t, ET).strftime("%Y-%m-%d") for t in T})
    base = {}
    for hm in ("08:30", "14:00"):
        ms = [m for d in alld if d not in busy and rows and d >= rows[0][1] for m in [move(d, hm)] if m]
        sm = [m for m in ms if m[0] and m[1]]
        base[hm] = {"kept": sum((m[0] > 0) == (m[1] > 0) for m in sm), "kept_n": len(sm), "n": len(ms), "m5": round(st.median(abs(m[0]) for m in ms), 3), "m60": round(st.median(abs(m[1]) for m in ms), 3), "day": round(st.median(abs(m[2]) for m in ms if m[2] is not None), 3)}
    kinds = {}
    for k in KNAME:
        g = [r for r in rows if r[0] == k]
        if not g:
            continue
        hm = collections.Counter(r[2] for r in g).most_common(1)[0][0]
        same = [r for r in g if r[3] and r[4]]
        kinds[k] = {"name": KNAME[k], "n": len(g), "time": hm, "m5": round(st.median(abs(r[3]) for r in g), 3), "m60": round(st.median(abs(r[4]) for r in g), 3), "big60": round(max(abs(r[4]) for r in g), 3),
                    "up60": sum(r[4] > 0 for r in g), "kept": sum((r[3] > 0) == (r[4] > 0) for r in same), "kept_n": len(same), "base": hm}
    return {"v": 1, "built": now(), "kind": "recorded", "source": "data/news/events.csv (official release dates) + data/NQ_5m.csv (NQ futures)", "asof": rows[-1][1], "cols": ["kind", "day", "time", "m5", "m60", "day_end"],
            "how": "The move of NQ from the price at the release to 5 minutes later, 60 minutes later and 16:00 ET, in percent. Quiet = the same clock time on every day without one of these releases.",
            "kinds": kinds, "quiet": base, "rows": rows}


RULE = {"periods": "Loses in at least one period", "placebo_side": "No better than a random side", "placebo_time": "No better than a random time", "dsr": "Looks lucky after counting every try", "es": "Does not hold on the S&P future",
        "neighbours": "Falls apart when a setting moves a step", "month_share": "One month made most of the money"}


def research():
    f = jload("research", "foundry", "leaderboard.json")
    ideas, why = [], collections.Counter()
    for m in f["misses"] + f.get("survivors", []):
        by = {x["name"]: x for x in m["periods"]}
        per = [([num(by[k]["pf"], 2), by[k]["trades"], num(by[k]["net"], 0)] if k in by else None) for k in f["periods"]]
        failed = [RULE[k] for k in m.get("failed", []) if k in RULE]          # prop_fit is shown there, never a reason
        why.update(failed)
        ideas.append({"id": m["id"], "name": m["name"], "lane": m["lane"], "src": m.get("source"), "p": per, "dsr": num(m.get("dsr_wave"), 3), "pt": num(m.get("holm_p_time"), 3), "ps": num(m.get("holm_p_side"), 3),
                      "es": num((m.get("es") or {}).get("net_2021_25"), 0), "ok": len(RULE) - len(failed), "failed": failed, "variants": m.get("variants"), "verdict": m["verdict"]})
    k = jload("research", "flowbase", "KNOWLEDGE.json")
    claims = [{"id": c["id"], "region": c.get("region"), "claim": c["claim"], "grade": c["grade"], "status": c["status"], "market": c.get("market"), "n": c.get("n"), "effect": c.get("effect"), "so": c.get("so_what"), "money": c.get("money"),
               "at": c.get("asof"), "src": c.get("source")} for c in k["findings"] if c["grade"] == "A" or (c["grade"] == "B" and c.get("market") in ("NQ", "MNQ", "NQ, ES", "NQ/ES"))]
    return {"v": 1, "built": now(), "kind": "tested", "source": "research/foundry/leaderboard.json + research/flowbase/KNOWLEDGE.json", "asof": f["generated"], "foundry": {"tested": f["tested"], "survived": f["survived"], "tries": f["n_variants_total"], "lanes": len(f["lanes"]),
            "periods": f["periods"], "rules": list(RULE.values()), "why": why.most_common(), "ideas": ideas, "pending": f["pending"]}, "study": {"asof": k["asof"], "stats": k["stats"], "claims": claims}}


def win(w):
    """the last 20 / 40 / 60 sessions, beside what the same window looked like before"""
    return {k: {"now": v["now"], "r_avg": {a: b["median"] for a, b in v["dist"]["r_avg"].items()}} for k, v in w.items()}


def form(tr):
    e = jload("research", "lab", "edge_health.json")
    ix = {c: i for i, c in enumerate(tr["cols"])}
    q = collections.defaultdict(list)
    for r in tr["rows"]:
        q[(tr["enums"]["bot"][r[ix["bot"]]], r[ix["day"]][:4] + " Q" + str((int(r[ix["day"]][5:7]) + 2) // 3))].append(r[ix["r"]])
    quarters = {b: [[k[1], len(v), round(sum(v), 1), round(sum(v) / len(v), 3)] for k, v in sorted(q.items()) if k[0] == b] for b in ("LIT", "ATLAS")}
    return {"v": 1, "built": now(), "kind": "tested", "source": "research/lab/edge_health.json", "asof": (e["atlas"].get("card") or {}).get("data_to") or e.get("today"), "quarters": quarters,
            "lit": win(e["lit"]["windows"]), "atlas": win(e["atlas"]["windows"]), "atlas_card": e["atlas"].get("card"), "lit_light": e["light"].get("now"), "since": tr["asof"],
            "fresh": [[t["day"], t["exit"], num(t["r"], 2)] for t in e.get("fresh_trades", [])]}


def build():
    d = daily()
    t = trades({r[0]: r for r in d})
    return {"trade-days": days_file(d), "trade-trades": t, "trade-events": events(), "trade-research": research(), "trade-form": form(t)}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--check", action="store_true")
    a = a.parse_args()
    bad = 0
    os.makedirs(OUT, exist_ok=True)
    for name, o in build().items():
        s = json.dumps(clean(o), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        if HIDDEN.search(s) or re.search(r"[\w.]+@[\w.]+\.\w+|DEMO\d{4,}|MFFU[A-Z]*\d{4,}", s):
            print("REFUSED", name); bad = 1; continue
        print(f"{name}.json {len(s) // 1024} KB")
        if not a.check:
            with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8", newline="\n") as f:
                f.write(s + "\n")
    return bad


if __name__ == "__main__":
    sys.exit(main())
