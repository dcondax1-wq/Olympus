"""s-orbdeep, after the hand-in: the news skip on one steady list. data/news/events.csv has no CPI or jobs dates before Oct 2023 and extra releases in autumn 2026;
research/quant/events/calendar_verified.csv has CPI, jobs and Fed days for the whole period. Writes news.json"""
import csv, json
import deep as X
from deep import *
R = list(csv.DictReader(open(os.path.join(ROOT, "research", "quant", "events", "calendar_verified.csv"), encoding="utf-8")))
if __name__ == "__main__":
    ek = next(k for k in R[0] if k.lower() in ("event", "kind", "type", "name")); dk = next(k for k in R[0] if "date" in k.lower() or k == "day")
    core = {dn(r[dk][:10]) for r in R if any(w in r[ek].upper() for w in ("CPI", "NFP", "FOMC", "PAYROLL", "JOB"))}
    old = set(X.nd); fomc = {dn(r["date"]) for r in csv.DictReader(open(os.path.join(ROOT, "data", "news", "events.csv"), encoding="utf-8")) if r["impact"] == "high" and "FOMC" in r["event"] and "minutes" not in r["event"]}
    o = {}
    for nm, s in (("the list the rule used", old), ("Fed, CPI and jobs days, whole period", core), ("Fed days only", fomc), ("no skip at all", set())):
        X.nd = s
        for cap in (250, None):
            b = book(m, BASE, shrink=cap); t = tab(b); a = [q for q in b if dn("2021-10-18") <= q["d"] <= dn("2026-12-17")]
            o[f"{nm} | {'125 points at most' if cap else 'no limit'}"] = {**t, "month": round(sum(q["usd"] for q in a) / 61.99), "dd": round(dd(np.array([q["usd"] for q in a])))}
            print(nm, cap, {k: v[:3] for k, v in t.items()}, o[f"{nm} | {'125 points at most' if cap else 'no limit'}"]["month"], o[f"{nm} | {'125 points at most' if cap else 'no limit'}"]["dd"])
    json.dump(o, open(os.path.join(HERE, "news.json"), "w"), indent=1)
