"""The tie-break (rule written before the run): core remodelers win only if 200+ are callable in Maryland AND their web gap is 10+ points above roofing's.
core = kitchen / bath / basement / remodel / renovation in the category or the name (no carpenters, cabinet shops, handymen). Counts only.
Run both halves side by side: tiebreak.py roofing & tiebreak.py remodeling_core"""
import concurrent.futures as cf, datetime as dt, json, os, random, re, sys, time
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H); sys.path.insert(0, os.path.abspath(os.path.join(H, "..", "..", "..")))
import count as C  # noqa: E402
from agency import bot  # noqa: E402
CORE = re.compile(r"remodel|renovat|kitchen|bath|basement", re.I)
NOT = re.compile(r"cabinet|countertop|granite|refinish|miracle method|supply|showroom|plumb|insulation|bed bath", re.I)


def main(which):
    t0, today = time.time(), dt.date(2026, 12, 28)
    _, R = C.rows()
    x = [r for r in R if "MD" in (r["region"] or "") and r["phone"] and r["ac"] in C.MD_CODES]
    x = [r for r in x if r["trade"] == "roofing"] if which == "roofing" else \
        [r for r in x if r["trade"] == "remodeling" and CORE.search((r["tax"] or "") + " " + r["name"]) and not NOT.search(r["name"])]
    a = [r for r in x if r["site"]]; b = [r for r in x if not r["site"]]
    random.Random(77).shuffle(a); random.Random(77).shuffle(b)

    def site(r):
        return None if time.time() - t0 > 42 else bot.check_site(r["site"][0], today, get=lambda u: bot._get_page(u, 7), robots=lambda u: bot._robots_ok(u, 4))

    def none(r):
        ph = "".join(c for c in r["phones"][0] if c.isdigit())[-10:]
        return None if time.time() - t0 > 42 else bot.verify_guess({"name": r["name"], "town": r["town"] or "", "phone10": ph}, today, get=lambda u: bot._get_page(u, 6), robots=lambda u: bot._robots_ok(u, 4))
    with cf.ThreadPoolExecutor(64) as ex:
        fa, fb = [ex.submit(site, r) for r in a[:130]], [ex.submit(none, r) for r in b[:50]]
        s, g = [f.result() for f in fa], [f.result() for f in fb]
    s, g = [c for c in s if c], [c for c in g if c]
    read = [c for c in s if c.get("up") is True and "turns away" not in str(c.get("why"))]
    bad, weak = sum(c.get("up") is False for c in s), sum(c["need"] >= 4 for c in read)
    no = len(b) / len(x) * (1 - sum(bool(c["url"]) for c in g) / max(1, len(g)))
    gap = no + (1 - no) * (bad / len(s) + (1 - bad / len(s)) * weak / max(1, len(read)))
    out = dict(callable_md=len(x), within_20mi=sum(r["mi"] <= 20 for r in x), no_site_on_map=len(b), none_checked=len(g), none_but_has=sum(bool(c["url"]) for c in g), sites_checked=len(s), readable=len(read), down_or_parked=bad,
               weak4plus=weak, not_for_phones=sum(any("not built for phones" in i for i in c["issues"]) for c in read), no_tap_to_call=sum(any("tap-to-call" in i for i in c["issues"]) for c in read),
               web_gap_pct=round(100 * gap), shops_with_gap=round(gap * len(x)), secs=round(time.time() - t0))
    json.dump(out, open(os.path.join(H, f"tiebreak-{which}.json"), "w"), indent=1)
    print(which, out)


main(sys.argv[1])
