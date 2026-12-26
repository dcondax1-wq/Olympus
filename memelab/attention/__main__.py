"""python -m memelab.attention <views | events | run>
views  = read the daily page views (public, keyless) into the cache folder, never into git
events = count the events and write the split dates into rules.json; looks at no result
run    = the tests, written to research/memelab/attention.json and .md
Prices come from memelab.loader (MEMELAB_STORE)."""
import json
import os
import sys
import time

from memelab.attention import study as S
from memelab.attention import wiki

CACHE = os.environ.get("MEMELAB_VIEWS") or os.path.join(os.path.expanduser("~"), ".cache", "memelab_attention")


def load_views():
    out = {}
    for t in pages():
        with open(os.path.join(CACHE, name(t)), encoding="utf-8") as f:
            out[t] = {S.day("%s-%s-%s" % (d[:4], d[4:6], d[6:])): x for d, x in json.load(f)["views"].items()}
    return out


def name(title):
    return "".join(c if c.isalnum() else "_" for c in title) + ".json"


def pages():
    R = S.rules()
    return list(dict.fromkeys([*R["coins_own_page"].values(), *R["coins_joke_page"].values()]))


def views():
    os.makedirs(CACHE, exist_ok=True)
    last = time.strftime("%Y%m%d", time.gmtime(time.time() - 86400))
    for t in pages():
        p = os.path.join(CACHE, name(t))
        if os.path.exists(p):
            continue
        d = dict(title=t, read=time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()), views=wiki.views(t, "20190101", last))
        with open(p, "w", encoding="utf-8") as f:
            json.dump(d, f)
        print(t, len(d["views"]), "days", min(d["views"], default="-"), flush=True)


def events():
    R, co = S.rules(), S.load_coins(load_views())
    ev = S.events(co, R)
    own = [x for x in S.panel(co, R["coins_own_page"])]
    days = sorted(int(x[1] + i) for x in own for i in S.np.flatnonzero(S.np.isfinite(x[2])))
    R["split"] = {k: S.iso(S.split_day(v)) for k, v in ev.items()} | {"lead_lag": S.iso(days[len(days) // 2])}
    R["events_counted"] = {k: dict(events=len(v), weeks=len({S.week(e[2]) for e in v}), coins=len({e[0] for e in v})) for k, v in ev.items()}
    with open(os.path.join(S.HERE, "rules.json"), "w", encoding="utf-8") as f:
        json.dump(R, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print(json.dumps([R["split"], R["events_counted"]], indent=1))


if __name__ == "__main__":
    a = (sys.argv[1:] or ["help"])[0]
    if a == "run":
        from memelab.attention import report
        report.run(load_views())
    else:
        dict(views=views, events=events).get(a, lambda: print(__doc__))()
