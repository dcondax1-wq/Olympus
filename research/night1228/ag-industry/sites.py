"""Random sample per trade: how good are their websites, and how often is 'no website' wrong? Home page once, robots.txt obeyed.
Prints and saves counts only (no shop is named). Run: python research/night1228/ag-industry/sites.py   (about a minute)"""
import collections, concurrent.futures as cf, datetime as dt, json, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
import count as C  # noqa: E402
from agency import bot  # noqa: E402
N_SITE, N_NONE, LIMIT = 32, 20, 42
MORE = {"roofing": 100, "remodeling": 70, "landscaping": 60, "hvac": 60}   # the closest contenders get a bigger sample
TODAY = dt.date(2026, 12, 28)


def main():
    part, of = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)      # two halves side by side: sites.py 0 2 & sites.py 1 2
    mine = list(C.T)[part::of]
    t0 = time.time()
    _, R = C.rows()
    rng = random.Random(1228)
    jobs = []
    for t in mine:
        x = [r for r in R if r["trade"] == t and r["phone"] and "MD" in (r["region"] or "")]
        a = [r for r in x if r["site"]]; b = [r for r in x if not r["site"]]
        rng.shuffle(a); rng.shuffle(b)
        jobs += [(t, "site", r) for r in a[:MORE.get(t, N_SITE)]] + [(t, "none", r) for r in b[:45 if t == "roofing" else N_NONE]]
    rng.shuffle(jobs)                                   # a cut-off run stays a fair sample of every trade

    def one(j):
        t, k, r = j
        if time.time() - t0 > LIMIT:
            return t, k, None
        if k == "site":
            return t, k, bot.check_site(r["site"][0], TODAY, get=lambda u: bot._get_page(u, 7), robots=lambda u: bot._robots_ok(u, 5))
        ph = "".join(c for c in str((r["phones"] or [""])[0]) if c.isdigit())[-10:]
        L = {"name": r["name"], "town": r["town"] or "", "phone10": ph}
        return t, k, bot.verify_guess(L, TODAY, get=lambda u: bot._get_page(u, 6), robots=lambda u: True if not u else bot._robots_ok(u, 4))
    with cf.ThreadPoolExecutor(64) as ex:
        out = list(ex.map(one, jobs))
    res = collections.OrderedDict()
    for t in mine:
        s = [c for a, k, c in out if a == t and k == "site" and c is not None]
        g = [c for a, k, c in out if a == t and k == "none" and c is not None]
        read = [c for c in s if c.get("up") is True and c.get("issues") is not None and c.get("why") != "the site turns away tools (it is up)"]
        down = sum(c.get("up") is False for c in s)
        has = lambda w: sum(any(w in i for i in c["issues"]) for c in read)
        res[t] = dict(sampled=len(s), readable=len(read), down_or_parked=down, not_for_phones=has("not built for phones"), not_secure=has("not secure"),
                      no_tap_to_call=has("no tap-to-call"), weak4plus=sum(c["need"] >= 4 for c in read), none_sampled=len(g), none_but_has=sum(bool(c["url"]) for c in g))
    json.dump(dict(day=str(TODAY), what="Maryland shops within 35 miles, random sample; weak4plus = the bot's need score 4+ of 10", trades=res),
              open(os.path.join(HERE, f"sites-{part}.json" if of > 1 else "sites.json"), "w"), indent=1)
    h = list(next(iter(res.values())))
    print("trade".ljust(16), *[x[:12].rjust(12) for x in h])
    for t, v in res.items():
        print(t.ljust(16), *[str(v[x]).rjust(12) for x in h])
    print(round(time.time() - t0), "s;", sum(c is None for _, _, c in out), "not reached in time")


if __name__ == "__main__":
    main()
