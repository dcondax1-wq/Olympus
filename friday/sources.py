"""The records we already keep, read as events. Each reader takes the repo folder and yields events (or an Exception for a line that cannot be used: it is counted, not hidden).
Nothing here asks the network or the PC. Accounts are the short public keys the site already uses; no broker id is ever read out."""
import datetime as dt, functools, hashlib, json
from . import ROOT
from .journal import Bad, event

FUNDED = {"atlas25f": ("2026-11-18", "atlas25e")}                    # the public file keeps one key for ATLAS's test account and the funded account that followed it; they are two accounts
START = {"z50k": 50000, "z25k2": 25000, "atlas25f": 25000, "rapid25": 25000, "rapid2": 25000}
NAMES = {"z50k": "Zlarior 50K", "z25k2": "Zlarior 25K #2", "atlas25f": "ATLAS funded 25K", "atlas25e": "ATLAS 25K test (passed Nov 17)", "rapid25": "Rapid 25K", "rapid2": "Rapid 25K #2"}
PC_ROWS = {"zlarior": "z50k", "fresh25": "z25k2", "atlas": "atlas25f", "rapid1": "rapid25", "rapid2": "rapid2"}
BOTS = {"z50k": "Zlarior", "z25k2": "Zlarior", "atlas25f": "ATLAS", "rapid25": "Rapids", "rapid2": "Rapids"}
TRADES, REPORT, MISSED, LAB, CLOCK = "tools/web_public/trading/trades.json", "research/lab/last_report.json", "research/missedledger/ledger.json", "kalshilab/ledger", "research/kalshi_cloud/ledger.json"


def _json(root, f): return json.loads((root / f).read_text("utf-8"))
def _iso(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


@functools.lru_cache(8)
def version(root, strategy):
    """a strategy's version = the fingerprint of the settings it trades (nobody numbers them)"""
    f, k = ("live_model_lit.json", "lit") if strategy == "LIT" else ("second_model.json", "strategies")
    try: return hashlib.sha1(json.dumps(_json(root, f)[k], sort_keys=True).encode()).hexdigest()[:8]
    except (OSError, KeyError): return ""


def live_trades(root):
    """every real trade the PC uploaded (tools/trading_export.py). It gives the entry FILL of each account, and an exit that is worked back from the bot's own dollars, so no exit fill is made up here"""
    d = _json(root, TRADES)
    for t in d["trades"]:
        if t["src"] != "live": continue
        buy = t["side"] == "LONG"; sid = f"{t['m'] or t['bot']}@{t['t']}"
        day, before = FUNDED.get(t["ak"], ("", ""))
        k = dict(source=TRADES, env="live", acct=before if t["day"] < day else t["ak"], bot=t["bot"], strategy=t["m"] or t["bot"], instrument="MNQ", decision=sid)
        try:
            yield event("decision", t["t"], side="buy" if buy else "sell", qty=t["q"], stop=t["s"], target=t.get("tg"), **k)
            yield event("fill", t["t"], by="broker", fill=t["id"] + ":in", side="buy" if buy else "sell", qty=t["q"], price=t["e"], avg=True, time_is="the signal's minute", **k)
            yield event("close", t.get("xt") or t["t"], usd=t["usd"], reason=t["k"].strip(), qty=t["q"], book=t.get("book"), basis="broker" if t.get("book") is not None or t["k"].startswith(("HAND", "STOP (")) else "model", raw=t, **k)
        except Bad as e: yield e
    p = d.get("pc_truth") or {}
    for a, v in (p.get("a") or {}).items(): yield event("balance", p["t"], TRADES, "live", by="broker", acct=a, usd=round(START[a] + v["pnl"], 2), start=START[a])
    at = max(t["xt"] or t["t"] for t in d["trades"] if t["src"] == "live")
    for a, v in d["money"]["by_account"].items():
        yield event("report", at, TRADES, "live", acct=a, usd=v["usd"], trades=v["n"], says=v.get("pc_usd"), says_at=v.get("pc_t"), page="Trading page")


def pc_report(root):
    """the PC's last word: it was alive then, and this is what each account held"""
    d = _json(root, REPORT)
    yield event("beat", int(d["t"]), REPORT, "live", what="the PC's status post")
    for k, v in d["rows"].items():
        a = PC_ROWS[k]; yield event("balance", int(v["t"]), REPORT, "live", by="broker", acct=a, usd=float(v["balance"]), start=START[a], room=float(v["room"]))


def not_taken(root):
    """signals a strategy gave and an account did not trade, with the reason on file (tools/missed_ledger.py)"""
    lane = lambda s: next((a for w, a in (("Rapid #1", "rapid25"), ("Rapid #2", "rapid2"), ("25K #2", "z25k2"), ("50K", "z50k"), ("ATLAS 25K", "atlas25f")) if w in s), None)
    for r in _json(root, MISSED)["rows"]:
        if r["status"] != "taken" and (a := lane(r["lane"])):
            yield event("skip", r["entry_t"], MISSED, "live", acct=a, bot=r["bot"], strategy=r["member"], instrument="MNQ", decision=f"{r['member']}@{r['entry_t']}",
                        why=r["why"], cause=r["cause"] or r["status"], evidence=r["evidence"], would_have=r["twin_usd"])


def board(root):
    """what people wrote on the board. The owner's word that he traded is a claim until the broker's record shows the trade"""
    for l in (root / "data/board/shared.jsonl").read_text("utf-8").splitlines():
        r = json.loads(l); s = r["text"]
        if "traded by hand" in s or "did trade today" in s:
            yield event("manual", r["t"], "data/board/shared.jsonl", "live", by="owner", what="said all five accounts were traded by hand", confirmed=False, text=s)


def kalshi_lab(root):
    """the Kalshi paper lab's own ledger (a hash chain: a line that does not fit its neighbour is refused)"""
    for f in sorted((root / LAB).glob("signals-*.jsonl")):
        prev, pos, legs = None, {}, {}
        for l in f.read_text("utf-8").splitlines():
            r = json.loads(l); at = _iso(r["at"]); src = f"{LAB}/{f.name}"
            if prev is not None and r["prev"] != prev: yield Bad(f"{f.name} line {r['i']}: the chain is broken")
            prev = r["hash"]; g = r.get("sig") or r; k = dict(source=src, env="paper", venue="kalshi", acct="kalshi-lab", bot="Kalshi lab", strategy=g.get("strategy", ""), version=g.get("version", ""), seq=r["i"])
            if r["kind"] == "signal":
                k |= dict(instrument=f"{g['ticker']}:{g['side'].lower()}" if g.get("ticker") else "", decision=f"{g['id']}@{g['event']}")
                if g["decision"] == "PAPER": yield event("decision", at, side="buy", qty=g["qty"], entry=g["price"], fair=g["fair"], why=g["why"], deadline=g["closes"], raw=g, **k)
                else: yield event("skip", at, why=g["reason"] if "reason" in g else g["decision"], cause=g["decision"].lower(), fair=g["fair"], price=g["price"], raw=g, **k)
            elif r["kind"] == "open":
                pos[r["pos"]] = r
                for n, x in enumerate(r["legs"]):
                    yield event("fill", at, by="model", fill=f"{r['pos']}.{n}", side="buy", qty=r["qty"], price=x["avg"], fee=x["fee"] * r["qty"], decision=f"{r['sid']}@{r['event']}", instrument=f"{x['ticker']}:{x['side'].lower()}", **k)
            elif r["kind"] == "settle":
                for x, paid in zip(pos[r["pos"]]["legs"], r["results"]): yield event("settle", at, by="broker", instrument=x["ticker"], result=x["side"].lower() if paid == 1 else {"yes": "no", "no": "yes"}[x["side"].lower()], **k)
            elif r["kind"] == "mark": yield event("balance", at, by="model", usd=r["equity"], start=100.0, **k)
            elif r["kind"] == "outcome": yield event("report", at, by="model", forecast=r["fair"], price=r["price"], won=r["won"], sid=r["sid"], **k)


def kalshi_clock(root):
    """the gold / silver clock on fake money (tools/kalshi_cloud.py): bets, skips and results"""
    R = _json(root, CLOCK)["rows"]
    for r in R:
        k = dict(source=CLOCK, env="paper", venue="kalshi", acct="kalshi-clock", bot="Kalshi clock", strategy=r["leg"], decision=r.get("of") or r["key"], instrument=f"{r['ticker']}:{r['side']}" if r.get("side") else "")
        if r["kind"] == "bet":
            yield event("decision", r["open_t"], side="buy", qty=r["n"], entry=r["ask"], **k); yield event("fill", r["t"], by="model", fill=r["key"], side="buy", qty=r["n"], price=r["price"], fee=r["fee"], raw=r, **k)
        elif r["kind"] == "result":
            yield event("settle", r["t"], by="broker", result=r["market_result"], **{**k, "decision": "", "instrument": r["ticker"]}); yield event("close", r["t"], usd=r["pnl"], reason=r["result"], basis="fills", **k)
        else: yield event("skip", r.get("t") or r["open_t"], why=str(r.get("why") or r.get("reason") or "not written down"), cause="skip", raw=r, **k)


def bars(root):
    """how far our own price files reach"""
    for i in ("NQ", "ES"):
        for f in (root / "data").glob(f"{i}_5m.csv"):
            with open(f, "rb") as h: h.seek(-300, 2); t, *_, c, _v = h.read().decode().split()[-1].split(",")
            yield event("quote", int(t), f"data/{f.name}", "live", by="feed", instrument=i, price=float(c), last=True, bar_s=300)


def pc_days(root):
    """the PC's day folders (tools/data_pull.py puts them in data/pc_days, never in git). Its fill rows carry the exit fill the public file lacks. Absent = nothing to read"""
    from tools import live_trades as L
    for d in L.days(str(root / "data/pc_days")):
        for r in L._jsonl_gz(str(root / "data/pc_days" / d / "trades.jsonl.gz")): yield from ledger_row(r, f"data/pc_days/{d}")


def ledger_row(r, source):
    """one row of the PC bot's own ledger -> events. An exit row with exit_fill_px gives the exit fill."""
    from tools import live_trades as L
    a = L.acct_key(r.get("acct"), r.get("bot"))
    if not a or L.HIDDEN.search(f"{r.get('bot')} {r.get('src')}") or not r.get("entry_t") or r.get("mode") not in ENV: return
    m = L.ATLAS_KEYS.get(r.get("strategy"), r.get("strategy") or "LIT"); res = r.get("result") if isinstance(r.get("result"), dict) else {}
    k = dict(source=source, env=ENV[r["mode"]], acct=a, bot="ATLAS" if m != "LIT" else "LIT", strategy=m, instrument=res.get("instrument") or "MNQ", decision=f"{m}@{int(r['entry_t'])}", seen=r.get("t")); n = f"live.{a}.{int(r['entry_t'])}"
    try:
        if r.get("side") in ("buy", "sell"):
            yield event("decision", r["entry_t"], side=r["side"], qty=r["qty"], stop=r.get("stop"), target=r.get("target"), entry=r.get("entry"), raw=r, **k)
            if res.get("ok") is False: yield event("reject", r["t"], why=str(res.get("error") or res.get("reason") or "refused"), **k)
            elif px := L._fill({"result": res}): yield event("fill", r["t"], by="broker", fill=n + ":in", side=r["side"], qty=r["qty"], price=px, avg=True, **k)
        elif r.get("side") == "exit" and r.get("reason") != "NO TRADE":
            if r.get("exit_fill_px"): yield event("fill", r.get("exit_fill_t") or r["t"], by="broker", fill=n + ":out", side="sell" if r.get("dir", 1) == 1 else "buy", qty=r.get("exit_filled") or r["qty"], price=r["exit_fill_px"], avg=True, **k)
            yield event("close", r.get("exit_t") or r["t"], usd=r.get("pnl") or 0.0, reason=str(r.get("reason")).upper(), basis="fills" if r.get("pnl_src") in ("fill", "nt_realized") else "model", raw=r, **k)
    except Bad as e: yield e


ENV = {"live": "live", "paper": "paper", "sim": "sim"}
READERS = [live_trades, pc_report, not_taken, board, kalshi_lab, kalshi_clock, bars, pc_days]


def read(root=ROOT):
    """-> (events, {"reader": {"events", "refused", "missing"}}). A record that is not there is said, never skipped in silence"""
    out, note = [], {}
    for fn in READERS:
        try: got = list(fn(root))
        except FileNotFoundError as e: note[fn.__name__] = {"events": 0, "refused": [], "missing": str(e.filename).replace(str(root), "").lstrip("/")}; continue
        bad = [str(x) for x in got if isinstance(x, Exception)]; ok = [x for x in got if not isinstance(x, Exception)]
        out += ok; note[fn.__name__] = {"events": len(ok), "refused": bad, "missing": "" if ok else "nothing on file yet"}
    return out, note
