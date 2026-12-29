"""What a client sees: samples stay honest, forms check a phone, closed days stay closed. Fast, no network, no browser.
python -X utf8 tests/test_w26_v_client.py"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "tools", "web_public", "agency")
OLD = ("restaurant", "roofer", "detailer", "estate", "shed")
bad, n = [], 0


def read(*p):
    return open(os.path.join(*p), encoding="utf8").read()


def check(name, ok, why=""):
    global n
    n += 1
    if not ok:
        bad.append(name)
        print("FAIL", name, why)


def words(html):
    return re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", html))


pages = glob.glob(os.path.join(A, "demos", "*", "*.html"))
pages = [p for p in pages if os.path.basename(p) != "thumb.html"]
folders = {os.path.basename(os.path.dirname(p)) for p in pages}
check("25 sample sites", len(folders) == 25, str(sorted(folders)))
for p in pages:
    s, name = read(p), os.path.relpath(p, A)
    t = words(s)
    check(name + ": no word about the owner's other work", not re.search(r"olympus|jarvis|trading|\bbots?\b", t, re.I))
    check(name + ": no star rating", not re.search("[★⭐]|\\b[45]\\.\\d (from|out of|stars)", t))
    check(name + ": says it is a sample", "sample" in t.lower() or "data-strip" in s)
    check(name + ": never opens the owner's gallery", not re.search(r'href="\.\./(index\.html)?"', s))
for x in OLD:
    s = read(A, "demos", x, "index.html")
    if x != "estate":   # the loft sample never showed a rating
        check(x + ": rating is an empty slot", "Your star rating here" in s)
    check(x + ": three empty review slots", s.count("empty slot") >= 3, str(s.count("empty slot")))
    check(x + ": all samples goes to the client's page", "../../launch/work.html" in s)

for f in ("demo.js", "site.js"):
    s = read(A, "demos", f)
    check(f + ": 10 digits asked for", "We need all 10 digits" in s)
    check(f + ": closed days are refused", ("data-closed" in s or "data-days" in s) and "We are closed on" in s)
core = read(ROOT, "agency", "demos_six", "core", "core.js")
check("core.js: closed days and 10 digits", "We are closed on" in core and "We need all 10 digits" in core)
check("core.js: both spellings of town and phone", "ask.get('tel')" in core and "ask.get('city')" in core)

work = read(A, "launch", "work.html")
check("the work page shows them all", all("demos/%s/" % d in work for d in folders), str([d for d in folders if "demos/%s/" % d not in work]))
book = json.load(open(os.path.join(ROOT, "agency", "pricebook.json"), encoding="utf8"))
start = next(p for p in book["packages"] if p["id"] == "starter")
check("the prices page shows the starter price from the price book", any("${:,}".format(v) in read(A, "launch", "pricing.html") for v in start.values() if isinstance(v, int) and v >= 500))
check("the sample client page says its numbers are made up", "made-up numbers" in read(A, "portal", "client.js"))

print("%d passed, %d failed" % (n - len(bad), len(bad)))
sys.exit(1 if bad else 0)
