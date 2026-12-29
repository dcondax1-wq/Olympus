"""Every live-leg K8 bet with its times -> trades_K8.csv, and the money by month and by leg -> trades.json. $2.50 a bet, real +20 s price, fee in."""
import csv, json, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import *
R = [r for r in csv.DictReader(open(HERE + "/k8_bets.csv")) if r["live"] == "True"]; W = {"gold_0530_down": ("Gold", "DOWN", LD, 10, 15), "gold_1700_up": ("Gold", "UP", ET, 16, 45), "silver_1700_up": ("Silver", "UP", ET, 16, 45)}
rows, M, eq, top, dd = [], collections.defaultdict(list), 0., 0., 0.
for r in R:
    m, side, z, h, mi = W[r["leg"]]; o = D.datetime(*map(int, r["day"].split("-")), h, mi, tzinfo=z).astimezone(ET); pnl = float(r["pnl"]); won = r["won"] == "True"; n = int(float(r["n"]))
    rows.append([r["day"], m, side, (o + D.timedelta(seconds=20)).strftime("%H:%M:%S"), (o + D.timedelta(minutes=15)).strftime("%H:%M:%S"), r["price"], "1.00" if won else "0.00", n, r["pnl"], "BLOCK FIND" if r["day"] <= FIND[1] else "BLOCK NEW", r["src"]]); M[r["day"][:7]].append((won, pnl)); M[r["leg"]].append((won, pnl)); M["NEW" if r["day"] > FIND[1] else "FIND"].append((won, pnl)); M["ALL"].append((won, pnl)); eq += pnl; top = max(top, eq); dd = max(dd, top - eq)
rows.sort(key=lambda x: (x[0], x[3], x[1]))
with open(HERE + "/trades_K8.csv", "w", newline="") as fh: w = csv.writer(fh); w.writerow("day market side time_in_ET time_out_ET price_in price_out contracts net_usd block source".split()); w.writerows(rows)
o = {k: dict(bets=len(v), won=round(sum(a for a, _ in v) / len(v), 3), net=round(sum(b for _, b in v), 2), PF=round(sum(b for _, b in v if b > 0) / -sum(b for _, b in v if b < 0), 2)) for k, v in M.items()}
o["worst_drop_usd"] = round(dd, 2); json.dump(o, open(HERE + "/trades.json", "w"), indent=1)
for k, v in o.items(): print(k, v)
