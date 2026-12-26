"""Builds the small files behind the meme coin page (tools/web_public/memelab/data/). Paper only: it reads results, it can trade nothing.

    python -X utf8 memelab/desk_build.py --fetch          pull every lane's branch into a temp folder, then build
    python -X utf8 memelab/desk_build.py                  build from this checkout (after the lanes are merged)
    python -X utf8 memelab/desk_build.py <folder>         build from a folder: a merged tree, or one sub-folder per lane (odds/, safe/, ...)

A missing input never stops it: that file then says {"connected": false, "needs": "..."} and the page shows "not connected yet".
No coin name, address or link leaves this script. Official .gov links are the only ones kept."""
import io, json, os, random, statistics, subprocess, sys, tarfile, tempfile, time
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(ROOT)
try:
    import engine  # noqa: E402,F401  (engine/__init__ installs engine.nowindow: git never opens a console on the PC)
except ImportError:
    pass
WEB = os.path.join(ROOT, "tools", "web_public", "memelab")
REPO = "https://github.com/dcondax1-wq/Olympus"
LANES = ("odds", "safe", "tests", "guard", "paper", "attention", "data", "all")
R = "research/memelab/"
STOPS = ((60, "1 minute"), (300, "5 minutes"), (3900, "1 hour"), (90300, "1 day"), (608700, "7 days"))   # the ages the odds lane looked at
ROBOT = "0xbdf938149ac6a781f94faa0ed45e6a0e984c6544"                                                    # odds/report.py: pools whose money is not real


class Inputs:
    def __init__(self, base):
        self.base, self.used = base, {}

    def path(self, rel, lane):
        for d in ("", lane, "all", *LANES):
            p = os.path.join(self.base, d, *rel.split("/"))
            if os.path.isfile(p):
                return p
        return None

    def text(self, rel, lane):
        p = self.path(rel, lane)
        if not p:
            return None
        self.used[rel] = p
        with open(p, encoding="utf-8") as f:
            return f.read()

    def json(self, rel, lane):
        t = self.text(rel, lane)
        try:
            return json.loads(t) if t else None
        except ValueError:
            print("unreadable, treated as missing:", rel)
            return None

    def lines(self, rel, lane):
        out = []
        for ln in (self.text(rel, lane) or "").splitlines():
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass                                             # a half-written last line
        return out


def fetch(into):
    for lane in LANES:
        r = subprocess.run(["git", "fetch", "-q", REPO, "night-1226-m-" + lane], cwd=ROOT, capture_output=True)
        if r.returncode:
            print("no branch yet:", lane)
            continue
        sha = subprocess.check_output(["git", "rev-parse", "FETCH_HEAD"], cwd=ROOT, text=True).strip()
        have = subprocess.check_output(["git", "ls-tree", "--name-only", sha, "memelab", "research/memelab"], cwd=ROOT, text=True).split()
        blob = subprocess.check_output(["git", "archive", sha, *have], cwd=ROOT)
        with tarfile.open(fileobj=io.BytesIO(blob)) as t:
            t.extractall(os.path.join(into, lane), filter="data")
        print(lane, sha[:9])


def gone(needs):
    return {"connected": False, "needs": needs}


def span(vals, seed=7, draws=4000):
    rng = random.Random(seed)
    m = sorted(statistics.fmean(rng.choices(vals, k=len(vals))) for _ in range(draws))
    return [round(m[int(draws * .025)], 2), round(m[int(draws * .975)], 2)]


# ---- what $100 became
KINDS = (("base", "Base", "Coins on Base, bought at one minute old"), ("ethereum", "Ethereum", "Coins on Ethereum, bought at one minute old"),
         ("graduated", "Solana, after launch", "The few that got through their launch, bought one minute after"))
AFTER = ((3600, "1 hour"), (86400, "1 day"), (604800, "7 days"))


def money(i):
    o, l = i.json(R + "odds.json", "odds"), i.json(R + "captain/listed_hold.json", "all")
    if not o and not l:
        return gone("the odds lane's result file")
    out = {"connected": True, "usd": 100, "after": [{"s": s, "name": n} for s, n in AFTER], "kinds": [], "bitcoin": {}, "listed": None, "ethereum_hour": None}
    if o:
        out["made"], out["answer"], out["pass_mark"] = o.get("made"), o.get("answer"), o.get("pass_mark")
        out["passes"] = sum(1 for p in o.get("passes", []) if p.get("pass"))
        out["bitcoin"] = {k: {"mean": round(v["mean"], 2), "median": round(v["median"], 2) if v.get("median") is not None else None, "n": v.get("n_moments")} for k, v in (o.get("bitcoin") or {}).items() if v.get("mean") is not None}
        by = {c["id"]: c for c in o.get("cohorts", [])}
        for cid, name, what in KINDS:
            c = by.get(cid)
            if not c:
                continue
            rows = []
            for after, _ in AFTER:
                x = next((x for x in c["odds"] if x["after_s"] == after and x["buy_age_s"] in (60, None) and not x.get("label") and not x.get("too_few")), None)
                m = ((x or {}).get("money") or {}).get("100")
                if not m:
                    continue
                kind_way = m.get("pool_buys_back") or {}
                rows.append({"after_s": after, "n": m["n"], "moments": x.get("moments"), "median": round(m["median"], 2), "mean": round(m["mean"], 2),
                             "range": [round(m["mean_lo"], 2), round(m["mean_hi"], 2)], "no_best_5pct": round(m["mean_without_best_5pct"], 2),
                             "zero": m["steps"][0]["k"], "ahead": m["got_more_back"], "steps": [[s["what"], s["k"]] for s in m["steps"]],
                             "median_kind": round(kind_way["median"], 2) if "median" in kind_way else None, "mean_kind": round(kind_way["mean"], 2) if "mean" in kind_way else None,
                             "unknown": (x.get("states", {}).get("unknown") or {}).get("k")})
            again = by.get(cid + "2")                                                    # a second draw of the same kind, if the odds lane made one
            for r in rows:
                x = next((x for x in (again or {}).get("odds", []) if x["after_s"] == r["after_s"] and x["buy_age_s"] == 60 and not x.get("label") and not x.get("too_few")), None)
                m = ((x or {}).get("money") or {}).get("100")
                r["second"] = {"n": m["n"], "median": round(m["median"], 2), "mean": round(m["mean"], 2)} if m else None
            out["kinds"].append({"id": cid, "name": name, "what": what, "births": c.get("births"), "bias": c.get("bias"), "first": c.get("first"), "last": c.get("last"), "rows": rows,
                                 "one_maker": c.get("one_maker") and {k: c["one_maker"].get(k) for k in ("births", "of")}})
        e = o.get("ethereum_hour") or {}
        w, x = e.get("why_it_went_up") or {}, next((x for x in e.get("rows", []) if x["sample"] == "second" and x["buy_age_s"] == 60 and x["pools"].startswith("v2")), None)
        if x and w.get("same_wallets"):                                                  # counts only: never a wallet, a pool or a way to find the next one
            out["ethereum_hour"] = {"n": x["n"], "median": round(x["median"], 2), "mean": round(x["mean"], 2), "range": [round(x["mean_lo"], 2), round(x["mean_hi"], 2)], "read": w["coins_with_buyers_read"], "same": w["same_wallets"]}
        out["not_known"], out["others"] = o.get("not_known", []), [{k: x.get(k) for k in ("who", "published", "counted", "says")} for x in o.get("by_others", [])]
    if l:
        v = [r["back_100"] for r in l["rows"]]
        out["listed"] = {"name": "Listed memes", "n": l["n"], "median": l["median_back_100"], "mean": l["mean_back_100"], "range": span(v), "zero": sum(1 for x in v if x <= 0), "ahead": l["ended_up"],
                         "btc": l["btc_mean_back_100"], "btc_median": l.get("btc_median_back_100"), "days": l.get("median_days"), "held_to": max(r["held_to"] for r in l["rows"]), "bought": [f(sorted(r["bought"] for r in l["rows"])) for f in (lambda x: x[0], lambda x: x[len(x) // 2], lambda x: x[-1])], "beat_btc": l["beat_btc"], "source": l.get("source"), "made": l.get("made"), "note": l.get("note"),
                         "rows": sorted([[r["back_100"], r["btc_back_100"], r["days"]] for r in l["rows"]], reverse=True)}
    return out


# ---- the living field: every recorded pool that held $100 or more at its first look. No name, no address.
def field(i):
    src = []
    for cid, name in (("base", "Base"), ("ethereum", "Ethereum")):
        rows = [r for r in i.lines("memelab/odds/cohorts/%s.jsonl" % cid, "odds") if r.get("hook") != ROBOT]
        src.append((name, [(r["pool"]["created"], r.get("early"), r["looks"]) for r in rows]))
    by, pools = {}, [p for p in i.lines("memelab/store/pools.jsonl", "data") if p.get("how") == "graduated"]
    store = os.path.dirname(i.path("memelab/store/pools.jsonl", "data") or "")
    snaps = os.path.join(store, "snaps")
    if pools and os.path.isdir(snaps):
        keep = {p["id"] for p in pools}
        for f in sorted(os.listdir(snaps)):
            for s in i.lines("memelab/store/snaps/" + f, "data"):
                if s.get("id") in keep:
                    by.setdefault(s["id"], []).append(s)
        src.append(("Solana, after launch", [(p["created"], None, by.get(p["id"], [])) for p in pools if p.get("created")]))
    kinds, coins, left = [], [], 0
    for name, rows in src:
        k = len(kinds)
        got = 0
        for born, early, looks in rows:
            looks = sorted((x for x in looks if x.get("t")), key=lambda x: x["t"])
            if not looks or not looks[0].get("liq") or looks[0]["liq"] < 100 or not looks[0].get("price") or looks[0]["t"] - born > 120:
                continue
            liq0, px0, liq, state = looks[0]["liq"], looks[0]["price"], [], []
            for age, _ in STOPS:
                seen = [x for x in looks if x["t"] - born <= age * 1.05 + 5]
                x = seen[-1]
                old = (x["t"] - born) < age * .5 and age > 300
                m = 0 if x.get("found") is False else x.get("liq")
                if old or m is None:                             # nobody looked near this age: say so, never guess
                    liq.append(None), state.append(3)
                    continue
                px = x.get("price")
                liq.append(round(m) if m >= 10 else round(m, 1))
                state.append(2 if m < 100 else 1 if m < liq0 * .5 or (px is not None and px < px0 * .1) else 0)
            if 3 in state[2:4]:                                  # no look at one hour or one day: a reading gap, not a death. Counted and left out.
                left += 1
                continue
            coins.append([k, born, early, liq, state])
            got += 1
        if got:
            kinds.append({"name": name, "n": got, "alive": [sum(1 for c in coins if c[0] == k and c[4][s] in (0, 1)) for s in range(len(STOPS))],
                          "seen": [sum(1 for c in coins if c[0] == k and c[4][s] != 3) for s in range(len(STOPS))],
                          "unseen": [sum(1 for c in coins if c[0] == k and c[4][s] == 3) for s in range(len(STOPS))]})
    if not coins:
        return gone("the recorded pools of the odds and data lanes")
    return {"connected": True, "stops": [n for _, n in STOPS], "kinds": kinds, "coins": coins, "first": min(c[1] for c in coins), "last": max(c[1] for c in coins),
            "alive": [sum(k["alive"][s] for k in kinds) for s in range(len(STOPS))], "danger": [sum(1 for c in coins if c[4][s] == 1) for s in range(len(STOPS))], "n": len(coins), "floor": 100, "left_out": left, "seen": [sum(1 for c in coins if c[4][s] != 3) for s in range(len(STOPS))],
            "words": {"dead": "under $100 left in the pool, or gone", "danger": "lost half its pool money, or 90% of its price", "note": "Every recorded pool that held $100 or more at one minute old. Pool money on some newer pools is an estimate."}}


# ---- the danger checker
def check(i):
    rules, s = i.json("memelab/safe/rules.json", "safe"), i.json(R + "safe.json", "safe")
    js = i.text("memelab/safe/score.js", "safe")
    if js:
        with open(os.path.join(OUT_JS, "score.js"), "w", encoding="utf-8", newline="\n") as f:
            f.write(js)                                          # the safe lane's own sums, copied as they are
    if not rules or not js:
        return gone("the safety lane's rules")
    res = None
    if s:
        h = s.get("hour") or {}
        m = h.get("main") or {}
        half = s.get("half_hour") or {}
        hm, auc = half.get("main") or {}, half.get("auc") or {}
        early = {"n": half["coins"], "minutes": round((half.get("after_s") or 1800) / 60), "flagged": hm.get("flagged"), "unflagged": hm.get("unflagged"), "all": hm.get("all"), "bands": half.get("bands"), "rank": auc.get("score"), "rank_range": auc.get("score_range95")} if half.get("coins") else None
        # the hour test was read more than once while coins came in: an earlier reading that said something else stays on the page
        old = (i.json(R + "safe.json", "all") or {}).get("hour") or {}
        try:
            kept = json.load(open(os.path.join(ROOT, "tools/web_public/memelab/data/check.json"), encoding="utf-8"))["result"]["earlier"]
        except (OSError, ValueError, KeyError, TypeError):
            kept = None
        earlier = {"n": old["coins"], "passed": bool(old.get("passed"))} if old.get("coins") and old["coins"] < (h.get("coins") or 0) else kept
        res = {"earlier": earlier, "rank_range": (h.get("auc") or {}).get("score_range95"), "early": early, "answer": s.get("answer"), "rank": (h.get("auc") or {}).get("score"), "passed": bool(s.get("passed")), "verdict": s.get("verdict"), "made": s.get("made_at"), "sample": (s.get("sample") or {}).get("text"), "n": h.get("coins") or 0, "p": m.get("p"),
               "pass_mark": s.get("pass_mark"), "flagged": m.get("flagged"), "unflagged": m.get("unflagged"), "all": m.get("all"), "bands": h.get("bands"), "enough": m.get("enough"), "levels": s.get("levels")}
    return {"connected": True, "rules": rules, "result": res}


# ---- the 12 rules and what killed them
def tested(i):
    t, g = i.json(R + "tests.json", "tests"), i.json(R + "guard.json", "guard")
    if not t:
        return gone("the test lane's result file")
    kills = {k["rule"]: k for k in (g or {}).get("kill_list", [])}
    rows = []
    for r in t["rules"]:
        k = kills.get(r["name"]) or {}
        rows.append({"id": r["id"], "name": r["name"], "plain": r["plain"], "n": r["all"]["trades"], "weeks": r["all"]["weeks"], "net": r["all"]["net"], "median": r["all"]["median"], "older": r["older"]["net"], "newer": r["newer"]["net"],
                     "btc": r["all"]["btc"], "no_best_5pct": r.get("no_best_5pct"), "luck": r.get("luck_counted"), "marks": r.get("marks"), "verdict": r["verdict"], "killed": k.get("verdict"), "by": k.get("killed_by", [])})
    return {"connected": True, "made": t["made"], "tested": len(rows), "passed": t["passed"], "made_money": t.get("made_money"), "usd": t["usd"], "cost": t["round_trip_cost"], "first_day": t["first_day"], "last_day": t["last_day"],
            "split": t["split"], "marks": t["pass_marks"], "coins": (t.get("universe") or {}).get("n"), "rows": rows, "red_team": bool(kills), "killed": sum(1 for r in rows if r["killed"] == "killed"),
            "survivors": [r["name"] for r in rows if r["killed"] == "survived"], "hold": {k: (t.get("hold_every_coin") or {}).get(k) for k in ("trades", "net", "median", "win", "btc", "btc_median", "up", "beat_btc", "months_middle", "to", "bought_by_year", "best", "net_at_price_elsewhere", "what")}}


# ---- does attention come before the price?
def attention(i):
    a = i.json(R + "attention.json", "attention")
    if not a:
        return gone("the attention lane's result file")
    j, k = a["around_a_view_jump"], a.get("luck") or {}
    return {"connected": True, "made": a.get("made"), "answer": a["answer"], "day_from": j["day_from"], "days": j["average_day_return_pct"], "n": j["n"], "passed": a.get("passed"), "tested": len(a.get("trades") or []),
            "luck_beats_best_pct": k.get("luck_beats_best_pct"), "tilt": a.get("tilt") or [], "boosts": (a.get("boosts") or {}).get("note")}


# ---- the paper desk (the paper lane's own state file; several spellings are read)
def num(*v):
    return next((x for x in v if isinstance(x, (int, float)) and not isinstance(x, bool)), None)


def paper(i):
    p = i.json(R + "paper_state.json", "paper")
    if not p:
        return gone("the first nightly paper run")
    names = {d.get("id"): str(d.get("name") or "")[:80] for d in p.get("desks") or []}
    def rows(x):
        out = []
        for r in (x if isinstance(x, list) else [])[:60]:
            sym, chain = str(r.get("symbol") or ""), r.get("chain")                        # a new coin has no trusted name: never print a piece of its address
            out.append({"name": "Coin on " + str(chain)[:16].capitalize() if chain else sym[:16] or "Coin", "desk": names.get(r.get("desk")), "in": num(r.get("usd"), r.get("cost")), "now": num(r.get("value"), r.get("back")),
                        "pnl": num(r.get("pnl")), "t": num(r.get("sold"), r.get("t"), r.get("bought")), "why": str(r.get("why") or "")[:90] or None, "unknown": r.get("state") == "unknown"})
        return out
    keep = ("id", "name", "why", "tag", "trades", "net", "net_tax10", "median", "without_best", "ahead", "dead", "unknown", "open", "missed", "stopped", "cash", "equity")
    lim, pr = p.get("limits") or {}, p.get("proof") or {}
    return {"connected": True, "at": p.get("at") or p.get("made"), "start": num(p.get("start")), "cash": num(p.get("cash")), "equity": num(p.get("equity")), "desks": [{k: d.get(k) for k in keep} for d in p.get("desks") or []],
            "limits": {k: num(lim.get(k)) for k in ("max_usd_a_coin", "max_open", "max_in_share", "stop_loss_share")}, "proof": {"trades": num(pr.get("trades")), "words": pr.get("words")}, "positions": rows(p.get("open") or p.get("positions")), "trades": rows(p.get("closed") or p.get("trades"))[::-1]}


# ---- house rules, the plan, the sources
def house(i):
    g = i.json(R + "guard.json", "guard")
    if not g:
        return gone("the red team's rules file")
    r, ex = g["rules"], (g.get("plan") or {}).get("example_only") or {}
    tot = ex.get("total")
    official = lambda u: u if urlparse(u or "").scheme == "https" and (urlparse(u).hostname or "").endswith(".gov") else None
    src = {k: {"by": v["by"], "url": official(v.get("url")), "date": v.get("date"), "read": v.get("read")} for k, v in r["sources"].items()}
    c = g.get("costs") or {}
    return {"connected": True, "made": r["made"], "not_advice": r["not_advice"], "one_line": r["one_line"], "never": r["never"], "scams": r["scams"], "tax": r["tax"], "facts": r["facts"], "facts_note": r.get("facts_note"),
            "plan": r["plan"], "plan_note": r.get("plan_note"), "sources": src, "shares": {k: ex[k] / tot for k in ("each", "day_stop", "pause_at")} if tot else None, "buys": ex.get("full_losses_until_done"),
            "costs": {"start": c.get("start"), "trips": c.get("trips"), "note": c.get("note"), "pools": [[p["liq"], p["left_new_coin"]] for p in c.get("pools", [])]}}


def sources(i, parts):
    rows = []
    s = i.json("memelab/store/sources.json", "data") or {}
    names = {"dexscreener": "DexScreener", "geckoterminal": "GeckoTerminal", "rugcheck": "RugCheck", "listed": "Exchange daily prices", "solana-chain": "Solana's own record", "base-chain": "Base's own record"}
    for k, v in s.items():
        rows.append({"name": names.get(k, k.replace("-", " ").replace("_", " ").capitalize())[:40], "ok": bool(v.get("ok")), "at": v.get("at"), "note": str(v.get("note") or "")[:220]})
    made = {"The odds": parts["money"].get("made"), "The 12 rules": parts["tests"].get("made"), "Attention": parts["attention"].get("made"), "The danger checker": ((parts["check"].get("result") or {}).get("made")), "House rules": parts["house"].get("made"), "Paper desk": parts["paper"].get("at")}
    return {"connected": True, "built": int(time.time()), "reads": rows, "results": [{"name": k, "made": v} for k, v in made.items()]}


OUT_JS = os.path.join(WEB, "js")


def build(base, out=None, out_js=None):
    global OUT_JS
    out = out or os.path.join(WEB, "data")
    OUT_JS = out_js or os.path.join(WEB, "js")
    os.makedirs(out, exist_ok=True), os.makedirs(OUT_JS, exist_ok=True)
    i, parts = Inputs(base), {}
    for name, fn in (("money", money), ("field", field), ("check", check), ("tests", tested), ("attention", attention), ("paper", paper), ("house", house)):
        try:
            parts[name] = fn(i)
        except (KeyError, TypeError, IndexError, ValueError, AttributeError) as e:      # another lane changed its shape: say "not connected", never half a table
            print("could not read", name, "->", type(e).__name__, e)
            parts[name] = gone("a file this page can read (%s changed its shape)" % name)
    parts["sources"] = sources(i, parts)
    total = 0
    for name, d in parts.items():
        t = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
        with open(os.path.join(out, name + ".json"), "w", encoding="utf-8", newline="\n") as f:
            f.write(t + "\n")
        total += len(t.encode())
        print("%-8s %-14s %6.1f KB" % (name, "ok" if d.get("connected") else "not connected", len(t.encode()) / 1024))
    print("total %.0f KB" % (total / 1024))
    assert total < 400 * 1024, "over 400 KB"
    return parts


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ROOT
    if arg == "--fetch":
        with tempfile.TemporaryDirectory() as tmp:
            fetch(tmp)
            build(tmp)
    else:
        build(os.path.abspath(arg))
