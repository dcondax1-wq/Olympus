"""Second look at the 'no website' listings: does the business answer at its own plain name, <name>.com?

  python tools/hubs/localmap_lookup.py control        how often the method finds a site for businesses KNOWN to have one (its hit rate)
  python tools/hubs/localmap_lookup.py down           opens every website that was broken in November again (about 5 minutes)
  python tools/hubs/localmap_lookup.py all            every listing without a website (about 15 minutes); writes the fixture localmap_build.py reads

A match is only counted when the home page shows the SAME phone number as the listing. One home page request per name, generic User-Agent,
no search engine. Saved: the listing id only (tools/hubs/fixtures/localmap_found.json), so those doors leave the map.
Then run python -m agency.leads_top --second-look and rebuild the call lists, so nobody is called with the wrong first line."""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import localmap_build as B  # noqa: E402

OUT = os.path.join(B.ROOT, "tools", "hubs", "fixtures", "localmap_found.json")
DROP = {"inc", "llc", "co", "corp", "ltd", "the", "pa", "pc"}


def names(n):
    n = re.sub(r"['’.]", "", str(n or "").lower().replace("&", " and "))
    w = re.findall(r"[a-z0-9]+", n)
    core = [x for x in w if x not in DROP]
    out = []
    for z in ("".join(core), "".join(w), "".join(x for x in core if x != "and")):
        if 5 <= len(z) <= 40 and z + ".com" not in out:
            out.append(z + ".com")
    return out


def look(r):
    """'match' (same phone on the page) | 'other' (a page, not provably theirs) | 'none'"""
    p, res = B.digits(r.get("phone")), "none"
    for d in names(r.get("name")):
        try:
            q = urllib.request.Request("https://" + d + "/", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(q, timeout=9) as h:
                page = h.read(900_000).decode("utf-8", "ignore")
        except Exception:      # no such name, no answer, no certificate: not a working site under this name
            continue
        if len(p) == 10 and p in re.sub(r"\D", "", page):
            return "match"
        res = "other"
    return res


def run(rows):
    socket.setdefaulttimeout(12)
    with cf.ThreadPoolExecutor(32) as ex:
        return list(ex.map(look, rows))


PARK = re.compile(r"domain (is )?(for sale|may be for sale|parked)|buy this domain|sedoparking|hugedomains|dan\.com|afternic|parkingcrew|account (has been )?suspended|coming soon|under construction", re.I)


def again(r):
    """'up' (a page opens) | 'hidden' (it answers but not to us: there is a site) | 'down' (no answer, an error page, for sale or empty)"""
    u = r["web"]["url"]
    u = u if "://" in u else "http://" + u
    for _ in range(2):
        for v in (u, re.sub("^http:", "https:", u)):
            try:
                with urllib.request.urlopen(urllib.request.Request(v, headers={"User-Agent": "Mozilla/5.0"}), timeout=12) as h:
                    page = h.read(400_000).decode("utf-8", "ignore")
                return "down" if len(page) < 700 or PARK.search(page[:60_000]) else "up"
            except urllib.error.HTTPError as e:
                if e.code in (401, 403, 406, 429):
                    return "hidden"
            except Exception:
                pass
    return "down"


def save(**kv):
    d = {"checked": "", "control": {"known": 1, "found": 1}, "looked": 1, "found": [], "down_checked": "", "down_looked": 0, "down_still": 0, "back_up": []}
    if os.path.exists(OUT):
        d.update(B.rj(OUT))
    d.update(kv)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=0)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "control"
    every = B.rows()
    today = time.strftime("%Y-%m-%d", time.gmtime())
    if mode == "down":
        ds = [r for r in B.doors(every, keep_found=True)[0] if r["web"]["verdict"] == "site_down" and r["web"].get("url")]
        with cf.ThreadPoolExecutor(20) as ex:
            got = list(ex.map(again, ds))
        save(down_checked=today, down_looked=len(ds), down_still=got.count("down"), back_up=sorted(r["id"] for r, x in zip(ds, got) if x != "down"))
        print("down again:", {k: got.count(k) for k in set(got)})
        return 0
    known = [r for r in every if (r.get("web") or {}).get("verdict") == "has_site" and len(B.digits(r.get("phone"))) == 10]
    got = run(known)
    ctl = {"known": len(known), "found": got.count("match")}
    print("control:", ctl, flush=True)
    if mode != "all":
        return 0
    ds = [r for r in B.doors(every, keep_found=True)[0] if r["web"]["verdict"] == "none"]
    ids = []
    for i in range(0, len(ds), 1000):
        part = ds[i:i + 1000]
        ids += [r["id"] for r, x in zip(part, run(part)) if x == "match"]
        print(i + len(part), len(ids), flush=True)
    save(checked=today, control=ctl, looked=len(ds), found=sorted(ids))
    return 0


if __name__ == "__main__":
    sys.exit(main())
