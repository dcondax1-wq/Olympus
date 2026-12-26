"""looks.jsonl + the verdict of reading both rules -> bets.json and results.json. python build.py sets.json [more sets.json]"""
import json
import math
import os
import sys
from collections import defaultdict
from datetime import date, datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
# REAL: no outcome loses. NEAR: same question, one rare named way to lose. BET: the rules differ, it can lose for a plain reason.
V = {
    "V1:KXVENEZUELALEADER-26DEC31": ("BET", "Kalshi does not mark this event as one-winner, and its rules let two people qualify (one sworn in, one serving). Two YES would pay $9 on a $10 set."),
    "V1:KXTSAXMASPEAKDAY-26": ("REAL", "Only one day can be the busiest; on a tie the YES holders share $1 and NO gets the rest, so the set still pays its minimum."),
    "V3:KXGOVTCUTS-28": ("REAL", "Spending $1000bn below the Q4 2024 level is also $250bn below it; same series, same quarters."),
    "V5:KXIMPEACH-29": ("NEAR", "Impeached before Jan 1 is also before Jan 20; only the later contract spells out that the president must be in office when it passes."),
    "V8:RSA1024-2027": ("REAL", "Both: verifiable prime factors of RSA-1024 first released before Jan 1 2028."),
    "V8:RSA1024-2028": ("REAL", "Both: verifiable prime factors of RSA-1024 first released before Jan 1 2029."),
    "V8:CRUZRUN-2026": ("REAL", "Kalshi asks for a public announcement reported by a source; every such announcement also counts on Polymarket."),
    "V8:BOOKERRUN-2026": ("REAL", "Same wording as Cruz."),
    "V8:LUTNICK-2026": ("REAL", "Kalshi needs him actually gone; that always counts on Polymarket, which also counts an announcement."),
    "V8:TRUMPVEN-2026": ("REAL", "Kalshi needs him to set foot in Venezuela; Polymarket counts any entry by land or sea."),
    "V8:SCOTUS-2029": ("REAL", "Both: the Senate confirms a new justice by Jan 20 2029; anything that counts on Polymarket counts on Kalshi."),
    "V8:GREENLAND-2026": ("REAL", "Both: Greenland holds a referendum in 2026 and a majority votes for independence."),
    "V8:CHICAGO-WILSON": ("REAL", "Both: he wins the 2027 Chicago mayoral election."),
    "V8:CHICAGO-QUIGLEY": ("REAL", "Both: he wins the 2027 Chicago mayoral election."),
    "V8:HEGSETH-2026": ("REAL", "Kalshi needs him actually gone; that always counts on Polymarket, which also counts an announcement."),
    "V8:TRUMPITALY-2026": ("REAL", "Kalshi needs him to set foot there; Polymarket counts any entry by land or sea."),
    "V8:TRUMPJAPAN-2026": ("REAL", "Kalshi needs him to set foot there; Polymarket counts any entry by land or sea."),
    "V8:OSTIUM-2026": ("REAL", "Kalshi's list of what a token launch needs is the stricter one."),
    "V8:PANDEMIC-2027": ("NEAR", "WHO 'identifies' on Kalshi, 'declares' on Polymarket."),
    "V8:PNP-2027": ("NEAR", "Kalshi accepts more bodies (any equivalent recognition body) than Polymarket's closed list."),
    "V8:SAXANH-2026": ("NEAR", "Kalshi also counts an act that forces an election within 60 days before the date is set; Polymarket needs the formal dissolution."),
    "V8:ARCTOKEN-2026": ("NEAR", "Kalshi counts any tradable token of the project, Polymarket only a governance token."),
    "V8:NOEM-2026": ("NEAR", "Kalshi needs her out of every post, Polymarket counts the announcement alone."),
    "V8:FACTORP-2027": ("BET", "Kalshi pays on one news report from one source; Polymarket needs a journal, an academy or two sources. A wrong report loses both legs."),
    "V8:ZELPUTIN-2026": ("BET", "Kalshi counts a phone call, Polymarket only a meeting in person."),
    "V8:HUANG-2026": ("BET", "Kalshi counts any charge in the US or Singapore, Polymarket only a US federal one."),
    "V8:OAICLIP-2026": ("NEAR", "Kalshi: first device made with Jony Ive; Polymarket: any OpenAI clip-on. Kalshi is the narrower one."),
    "V8:WOMAN-28": ("NEAR", "Kalshi asks how the winner describes herself, Polymarket simply whether the winner is a woman."),
    "V8:TOPAI-META": ("BET", "Different scoreboards: Kalshi reads Artificial Analysis, Polymarket reads the arena.ai text board."),
    "V8:TOPAI-ZAI": ("BET", "Different scoreboards: Kalshi reads Artificial Analysis, Polymarket reads the arena.ai text board."),
    "V8:BTC46-27DEC": ("BET", "Different price source and a different hour (Kalshi 5 PM CF index, Polymarket noon Binance)."),
}
SEN = ("NEAR", "Kalshi pays when a Republican is SWORN IN, Polymarket when he WINS: a winner who dies, resigns or is refused before Jan 2029 loses both legs.")


def main(files):
    sets = {x["id"]: x for f in files for x in json.load(open(f))}
    g = defaultdict(list)
    for line in open(os.path.join(HERE, "looks.jsonl")):
        r = json.loads(line)
        g[r["id"]].append(r)
    out = []
    for k, rs in g.items():
        z = sets.get(k)
        if not z:
            continue
        rs.sort(key=lambda r: r["utc"])
        ok = [r for r in rs if r["n"] > 0]
        v, why = V.get(k) or (SEN if k.startswith("V8:SENATE") else ("REAL" if k.startswith("V10") else "?", "Polymarket alone (control): same event, wider step or later date must pay when the narrower one does." if k.startswith("V10") else ""))
        if not ok:
            v, why = "GONE", "Seen in the listing, not there in the real books."
        row = {"id": k, "verdict": v, "why": why, "looks": len(rs), "looks_with_gap": len(ok), "first_look_utc": iso(rs[0]["utc"]), "last_look_utc": iso(rs[-1]["utc"]),
               "minutes_watched": round((rs[-1]["utc"] - rs[0]["utc"]) / 60, 1), "still_there_at_last_look": rs[-1]["n"] > 0, "locked_until": z["end"][:10]}
        if ok:
            r = ok[-1]
            days = max(1, (date.fromisoformat(z["end"][:10]) - datetime.fromtimestamp(r["utc"], timezone.utc).date()).days)
            row |= {"utc": iso(r["utc"]), "seconds_between_venues": r["spread_s"], "sets": r["n"], "min_payout_per_set": z["pay"], "cost_all_in": r["cost"], "fees": r["fees"], "profit": r["profit"],
                    "gap_per_set_first": r["edge1"], "days_locked": days, "return_pct": round(100 * r["profit"] / r["cost"], 3), "annual_pct": round(100 * r["profit"] / r["cost"] * 365 / days, 2)}
            c1 = z["pay"] - r["edge1"]                                      # the first price level only: a smaller, better-paid slice
            n1 = int(min(t[1] for t in r["tops"]))
            row["first_level"] = {"sets": n1, "profit": round(n1 * r["edge1"], 2), "cost": round(n1 * c1, 2), "annual_pct": round(100 * r["edge1"] / c1 * 365 / days, 1)}
            row["first_level_clears_bar"] = v == "REAL" and n1 * r["edge1"] >= 1 and row["first_level"]["annual_pct"] >= 8 and len(ok) >= 2
            row["worth_money"] = v == "REAL" and r["profit"] >= 1 and row["annual_pct"] >= 8 and len(ok) >= 2 and row["minutes_watched"] >= 3
        row["legs"] = [{"venue": "Kalshi" if x.get("venue", "K") == "K" else "Polymarket", "id": x.get("ticker") or x.get("mid"), "token": x.get("token"), "side": x["side"],
                        "best_ask": t and t[0], "size_at_best": t and t[1]} for x, t in zip(z["legs"], (ok or rs)[-1]["tops"])]
        out.append(row)
    rank = {"REAL": 0, "NEAR": 1, "BET": 2, "?": 3, "GONE": 4}
    out.sort(key=lambda r: (r["id"].startswith("V10"), rank[r["verdict"]], -(r.get("profit") or 0)))
    json.dump({"note": "Paper research. REAL = no outcome loses; NEAR = one rare named way to lose; BET = rules differ. Prices are real asks, all fees in, whole contracts. V8 and V10 need Polymarket, which is not open to US users.",
               "bets": out}, open(os.path.join(HERE, "bets.json"), "w"), indent=1)
    for r in out:
        print(r["verdict"], r["id"], f"{r['looks_with_gap']}/{r['looks']} looks over {r['minutes_watched']} min", {k: r.get(k) for k in ("sets", "profit", "cost_all_in", "annual_pct", "worth_money")})


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


if __name__ == "__main__":
    main(sys.argv[1:])
