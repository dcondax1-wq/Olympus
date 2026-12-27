"""bets.json: rows of the backtested bets (last six weeks first), so they can be re-checked against the exchange.  python bets_out.py"""
from lib import *


def main():
    P = {}
    for n in ("ab", "c", "f", "g", "dsm"):
        for suf in ("_final", ""):
            f = f"{W}/bets_{n}{suf}.pkl"
            if os.path.exists(f): P[n, suf] = pickle.load(open(f, "rb"))
    if os.path.exists(f"{W}/bets_abroad.pkl"): P["abroad", "_final"] = pickle.load(open(f"{W}/bets_abroad.pkl", "rb"))
    out, seen = [], set()
    def add(name, B, cap=9999):
        for b in sorted(B, key=lambda b: -b["t"])[:cap]:
            k = (name, b["ticker"], b["side"])
            if k in seen or len(out) >= 1500: continue
            seen.add(k); out.append(dict(ticker=b["ticker"], side=b["side"], decided=dt.datetime.fromtimestamp(b["t"], dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), price=b["price"], fee=b["fee"], result="won" if b["won"] else "lost", day=b["day"], rule=name))
    FN = [(k, B) for (n, suf), d in P.items() if suf for k, B in d.items() if "resting" not in k]      # a resting bid is not a price paid at the ask: kept in its own result file
    for k, B in sorted(FN, key=lambda x: (not x[0].startswith("G calm favourite"), x[0][0] != "E")): add(k, B, 999 if k.startswith("G calm favourite") else 150)
    for k, B in P.get(("g", ""), {}).items(): add(k, B, 0 if "top two" in k else 999)
    json.dump(out, open(f"{HERE}/bets.json", "w"), indent=None, separators=(",", ":")); print(len(out), collections.Counter(b["rule"] for b in out))


if __name__ == "__main__": main()
