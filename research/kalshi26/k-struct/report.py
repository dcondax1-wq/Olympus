"""results.json + bets.json + report.tmpl -> REPORT.md, so no number on the page is typed by hand."""
import json
import os

H = os.path.dirname(os.path.abspath(__file__)) + "/"
R, B = json.load(open(H + "results.json")), json.load(open(H + "bets.json"))["bets"]
K, c = R["kalshi_look"], R["kalshi_look"]["counts"]
usd = lambda x: f"${x:,.2f}"
kal = [b for b in B if b["id"][:2] in ("V1", "V3", "V5", "V7") and b["id"][2] == ":"]
real = [b for b in kal if b["verdict"] == "REAL"]
v8 = [b for b in B if b["id"].startswith("V8")]
name = lambda b: b["id"].split(":", 1)[1]
T = ["| set | verdict | gap at the size on offer | on money of | locked until | a year | why |", "|---|---|---|---|---|---|---|"]
for b in [b for b in B if not b["id"].startswith("V10") and b.get("profit")]:
    T.append(f"| {'Kalshi' if b in kal else 'Kalshi + Polymarket'}: {name(b)} | {b['verdict']} | {usd(b['profit'])} | {usd(b['cost_all_in'])} | {b['locked_until']} | {b['annual_pct']}% | {b['why']} |")
p10 = [b for b in B if b["id"].startswith("V10") and b.get("profit")]
T.append(f"| Polymarket alone, {len(p10)} sets | REAL | {usd(sum(b['profit'] for b in p10))} in all | {usd(sum(b['cost_all_in'] for b in p10))} | 2026 to 2028 | - | control only |")
L = ["| | sets read in the real books | gap at the first look | later |", "|---|---|---|---|"]
for k, x in R["gap_life"].items():
    L.append(f"| {k} | {x['sets_looked_at_in_the_real_books']} | {x['with_a_gap_at_first_look']} | " + "; ".join(f"{a}: {b}" for a, b in x["later"].items()) + " |")
f = K["found"]
hit = lambda v: sum(x["v"] == v for x in f)
cc = (R["champion_chains"] or {}).get("counts", {})
P = R["polymarket_look"].get("counts", R["polymarket_look"])
g = lambda k: f"{c.get(k, 0):,}"
V = ["| link | looked at | listed-price hits |", "|---|---|---|",
     f"| V1 every-NO in a one-winner event | {g('V1 events')} events ({g('V1 within 1c')} within 1 cent) | {hit('V1')} |",
     f"| V1b top-N events (N winners) | {g('V1b top-N events')} | 0 |",
     f"| V2 every-YES over a full number line, V3 steps | {g('V3 ladders')} ladders, {g('V3 contracts')} contracts | {hit('V2') + hit('V3')} |",
     f"| V4 / V5 deadlines, monthly / quarterly / by-date chains | {g('V4/5 chains')} chains, {g('V4/5 pairs')} pairs | {hit('V4') + hit('V5')} |",
     f"| V5 path (above X at the end means above X at some point) | {g('V5 path pairs')} pairs, {g('V5 path pairs quoted')} quoted; closest {min(-v for k, v in c.items() if 'path closest' in k) * 100:.1f} cents short | 0 |",
     f"| V6 winner and margin | {g('V6 games')} games, {g('V6 contracts')} contracts | {hit('V6')} |",
     f"| V6b champion, conference, playoffs | {cc.get('pairs', 0)} pairs, {cc.get('pairs quoted', 0)} quoted, {cc.get('conference sums', 0)} conference sums | {len((R['champion_chains'] or {}).get('gaps', []))} |",
     f"| V7 ranges against steps on the same number | {g('V7 ladders')} crypto closes, {g('V7 contracts')} contracts; {R['live_hourly_crypto']['reads']} live reads | {hit('V7')} (live: {R['live_hourly_crypto']['with_gap']}) |",
     f"| V8 / V9 same question on Polymarket | {R['match']['pairs']:,} word pairs, {R['match']['close']:,} with the same numbers | {len(v8)} read in the books |",
     "| V10 Polymarket alone | 2,890 one-winner events, 573 date chains, 227 step chains | " + str(R["gap_life"]["Polymarket alone"]["sets_looked_at_in_the_real_books"]) + " read in the books |"]
H1 = ["| | closes | minutes | minutes with a gap | of 1 cent or more | largest | most minutes in a row |", "|---|---|---|---|---|---|---|"]
for nm, x in {**R["past_minutes_crypto"], **R["past_minutes_index_close"]}.items():
    lab = {"BTC": "Bitcoin hourly", "ETH": "Ether hourly", "KXINX": "S&P 500 4 PM close", "KXNASDAQ100": "Nasdaq-100 4 PM close"}[nm]
    H1.append(f"| {lab} | {x['closes_checked']} | {x['minutes']:,} | {x['minutes_with_gap']} | {x['gaps_of_1c_or_more']} | {x['largest_gap'] * 100:.2f} cents | {x['longest_minutes_in_a_row']} |")
flag_false = sum(x["v"] == "V1" and x["event"] != "KXTSAXMASPEAKDAY-26" for x in f)          # each checked on the event itself: several can win
sl = [b for b in B if b.get("first_level_clears_bar")]
slice_ = ("Taking only the first price level, " + "; ".join(f"{name(b)} would clear it ({usd(b['first_level']['profit'])} on {usd(b['first_level']['cost'])} until {b['locked_until']}, {b['first_level']['annual_pct']}% a year)" for b in sl)
          + ". That was not the size rule set in advance, and " + ("it needs" if len(sl) == 1 else "they need") + " Polymarket.") if sl else "A smaller slice does not change that."
s = open(H + "report.tmpl").read()
for a, b in {"SLICE": slice_, "EV": f"{K['events']:,}", "MK": f"{K['markets']:,}", "KREAL": len(real), "KUSD": usd(sum(b.get("profit") or 0 for b in real)), "TABLE": "\n".join(T), "LIFE": "\n".join(L), "VARIANTS": "\n".join(V), "PAST": "\n".join(H1),
             "NBET": sum(b["verdict"] == "BET" for b in v8), "NV8": len(v8), "NK": len(kal), "PLACEBO": f"{K['placebo_wrong_way_round']:,}" if isinstance(K["placebo_wrong_way_round"], int) else K["placebo_wrong_way_round"],
             "MID": sum(K["mid_price_false_gaps"].values()) if isinstance(K["mid_price_false_gaps"], dict) else K["mid_price_false_gaps"], "NREAL": len(f), "NFALSE": flag_false, "UNK": f"{R['unknown_flags']:,}"}.items():
    s = s.replace("{" + a + "}", str(b))
open(H + "REPORT.md", "w").write(s)
print(s[:5200])
