"""wave1211 bot-errors job 3: live trades (tools/web_public/trading/trades.json, src live) vs the backtest twin
(bt_trades_full.json from collect_bt.py) Nov 1 - Dec 3 2026. Rule fixed in DESIGN.md. Writes match.json (derived rows only)."""
import datetime as dt, json, os
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
bt = [x for x in json.load(open(os.path.join(HERE, "bt_trades_full.json")))["trades"] if "2026-11-01" <= x["day"] <= "2026-12-03"]
lv = [x for x in json.load(open(os.path.join(REPO, "tools/web_public/trading/trades.json")))["trades"] if x["src"] == "live" and x["day"] >= "2026-11-01"]
MEM = {"EMA": "EMA", "MACD": "MD", "SR": "SR", "S/R": "SR", "NY": "SR"}
hm = lambda t: dt.datetime.fromtimestamp(t, ET).strftime("%a %b %d %H:%M")
rows = []
used = set()
for l in lv:
    d = 1 if l["side"] == "LONG" else -1
    cands = [b for b in bt if b["dir"] == d and abs(b["entry_t"] - l["t"]) <= 1800]
    same = [b for b in cands if (b["bot"] == l["bot"] and (l["bot"] == "LIT" or MEM.get(l.get("m") or "", "") == b["member"]))]
    b = (same or cands or [None])[0]
    kind = "matched" if same else ("LABEL: live says %s, twin is %s %s" % (l["bot"], b["bot"], b["member"]) if b else "EXTRA (no twin)")
    if b: used.add((b["member"], b["entry_t"]))
    twin_usd = round(b["R"] * float(l["risk"]), 2) if b else None
    rows.append({"when": hm(l["t"]), "acct": l["an"], "live_bot": l["bot"] + (" " + l["m"] if l.get("m") else ""), "side": l["side"],
                 "live_R": l["r"], "live_usd": l["usd"], "live_exit": l["k"], "twin": (b["member"] + " " + b["exit_kind"]) if b else None,
                 "twin_R": b["R"] if b else None, "twin_usd_at_live_risk": twin_usd,
                 "diff_usd": round(l["usd"] - twin_usd, 2) if b else None, "kind": kind})
for b in bt:
    if (b["member"], b["entry_t"]) not in used:
        rows.append({"when": hm(b["entry_t"]), "acct": "-", "live_bot": "-", "side": "LONG" if b["dir"] > 0 else "SHORT",
                     "twin": b["member"] + " " + b["exit_kind"], "twin_R": b["R"], "risk_pts": b["risk"],
                     "exit": hm(b["exit_t"]), "kind": "twin only (no live row in the cloud's trades.json)"})
rows.sort(key=lambda r: dt.datetime.strptime("2026 " + r["when"], "%Y %a %b %d %H:%M"))
json.dump({"made": "2026-12-11", "window": "2026-11-01..2026-12-03", "n_live": len(lv), "n_twin": len(bt), "rows": rows},
          open(os.path.join(HERE, "match.json"), "w"), indent=1)
for r in rows:
    print(r["when"], "|", r["acct"], "|", r["live_bot"], r["side"], "|", r.get("live_R"), r.get("live_usd"), "|", r["twin"], r["twin_R"],
          r.get("twin_usd_at_live_risk"), "|", r.get("diff_usd"), "|", r["kind"], r.get("exit", ""))
