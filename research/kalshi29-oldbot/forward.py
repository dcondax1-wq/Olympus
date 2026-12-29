"""Fake-money log of the old bot's hourly rules, from Kalshi's own recorded quotes: every closed hour since the last run, the same frozen
rules as exam.py, nothing chosen afterwards. No key, no order. python forward.py   (a run may be late, the log stays complete)"""
import csv, datetime as D, json, os, tempfile, time
import exam, pull
HERE = os.path.dirname(os.path.abspath(__file__))
LOG, START = os.path.join(HERE, "paper.csv"), int(D.datetime(2026, 12, 29, 12, tzinfo=pull.ET).timestamp())      # first hour: noon ET Dec 29
BOOKS = {"L": ("KXBTCD", .97, .98), "LE": ("KXETHD", .97, .98), "H": ("KXBTCD", .90, .94)}
COLS = ["hour_et", "book", "ticker", "side", "price", "won", "pnl", "closes"]


def rows(): return list(csv.DictReader(open(LOG))) if os.path.exists(LOG) else []


def main():
    old = rows(); seen = max([int(r["closes"]) for r in old], default=START - 3600)
    end = int(time.time() - 300) // 3600 * 3600
    if end > seen:
        pull.A, pull.Z = (D.datetime.fromtimestamp(t, pull.ET) for t in (seen, end - 60))
        with tempfile.TemporaryDirectory() as d:
            pull.hourly(d + "/h.jsonl"); H = [json.loads(l) for l in open(d + "/h.jsonl")]
        new = []
        for c in range(seen + 3600, end + 1, 3600):
            for b, (s, lo, hi) in BOOKS.items():
                n, now, _ = exam.both([(x["c"], x["m"]) for x in H if x["s"] == s and x["c"] == c], None, lo, hi)
                x = now[0] if now else None
                new.append([D.datetime.fromtimestamp(c, pull.ET).strftime("%Y-%m-%d %H:%M"), b] + ([x["t"], x["side"], x["p"], int(x["won"]), round(x["pnl"], 2)] if x else ["no bet" if n else "no quotes", "", "", "", 0]) + [c])
        with open(LOG, "a", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            if not old: w.writerow(COLS)
            w.writerows(new)
    for b in BOOKS:
        r = [x for x in rows() if x["book"] == b and x["won"] != ""]
        print(b, len(r), "bets,", sum(x["won"] == "1" for x in r), "won, $%+.2f" % sum(float(x["pnl"]) for x in r))


if __name__ == "__main__": main()
