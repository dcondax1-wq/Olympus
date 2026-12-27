"""The meme coin page (night-1226-m-desk): data shape, no hand-typed result, no coin links, the builder survives missing inputs. No network, a few seconds."""
import json, os, re, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public", "memelab")
sys.path.insert(0, os.path.join(ROOT, "memelab"))
import desk_build as B  # noqa: E402

NAMES = ("money", "field", "check", "tests", "attention", "paper", "house", "sources")


def rd(*p):
    with open(os.path.join(WEB, *p), encoding="utf-8") as f:
        return f.read()


def data(n):
    return json.loads(rd("data", n + ".json"))


def test_shape_and_size():
    size = 0
    for n in NAMES:
        d = data(n)
        size += os.path.getsize(os.path.join(WEB, "data", n + ".json"))
        assert d["connected"] is True or d["needs"], n
    assert size < 400 * 1024


def test_field_adds_up():
    f = data("field")
    if not f["connected"]:
        return
    assert f["n"] == len(f["coins"]) == sum(k["n"] for k in f["kinds"])
    for s in range(len(f["stops"])):
        assert f["alive"][s] == sum(1 for c in f["coins"] if c[4][s] in (0, 1)) and f["danger"][s] == sum(1 for c in f["coins"] if c[4][s] == 1)
    for kind, born, early, liq, state in f["coins"]:
        assert len(liq) == len(state) == len(f["stops"]) and liq[0] >= 100
        for m, st in zip(liq, state):
            assert (m is None) == (st == 3) and (st != 2 or m <= 100) and (st in (2, 3) or m >= 100)      # dead = under $100, never seen = no number


def test_money_is_honest():
    m = data("money")
    for k in m.get("kinds", []):
        for r in k["rows"]:
            assert sum(s[1] for s in r["steps"]) == r["n"] and r["steps"][0][1] == r["zero"]
            assert r["range"][0] <= r["mean"] <= r["range"][1] and r["no_best_5pct"] <= r["mean"]
    js = rd("js", "app.js")
    assert "r.mean > m.usd" in js and js.count("ot proven, sell taxes not counted.") == 2 and "Not proven, not a plan." in js and "without the best 5% it is" in js          # a plus is never shown alone


def test_no_typed_numbers():
    body = re.sub(r"<!--.*?-->", "", rd("index.html").split("<body>")[1], flags=re.S)
    assert not re.search(r"\d", re.sub(r"<[^>]+>", " ", body))
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", rd("js", "app.js"), flags=re.S)
    words = re.findall(r"'((?:[^'\\\n]|\\.)*)'", code)
    for w in words:
        assert not re.search(r"\$\s?\d", w), w
        for p in re.findall(r"\d+(?:\.\d+)?%", w):
            assert p in ("5%", "95%", "90%"), w                                       # names of the tests ("best 5%", "95% range", "down 90%"), not results


def test_no_links_no_buy_no_html():
    for n in ("index.html", "memelab.css", os.path.join("js", "app.js"), os.path.join("js", "field.js"), os.path.join("js", "score.js")):
        t = rd(n)
        assert not re.search(r"https?://(?!www\.w3\.org)", t), n
        assert not re.search(r"innerHTML|insertAdjacentHTML|outerHTML|document\.write|\beval\(", t), n
    for n in NAMES:
        t = rd("data", n + ".json")
        for u in re.findall(r"https?://[^\"\s]+", t):
            assert re.match(r"https://[a-z0-9.-]+\.gov/", u), u
        assert not re.search(r"0x[0-9a-fA-F]{40}|\b[1-9A-HJ-NP-Za-km-z]{40,44}\b", t), "an address in " + n
    page = rd("js", "app.js") + rd("index.html")
    assert not re.search(r"connect (your )?wallet|buy now|\bswap now\b", page, re.I)
    assert "never say a coin is safe" in page.lower()


def test_missing_and_broken_inputs():
    with tempfile.TemporaryDirectory() as t:
        p = B.build(os.path.join(t, "nothing"), os.path.join(t, "out"), os.path.join(t, "js"))
        assert all(p[n]["connected"] is False and p[n]["needs"] for n in NAMES if n != "sources")
        r = os.path.join(t, "in", "research", "memelab")
        os.makedirs(r)
        for n in ("odds", "tests", "guard", "safe", "paper_state"):
            with open(os.path.join(r, n + ".json"), "w") as f:
                f.write('{"half": ' if n == "odds" else '{"other": 1}')
        p = B.build(os.path.join(t, "in"), os.path.join(t, "out"), os.path.join(t, "js"))
        assert p["money"]["connected"] is False and p["tests"]["connected"] is False


def test_paper_state_is_read():
    with tempfile.TemporaryDirectory() as t:
        r = os.path.join(t, "research", "memelab")
        os.makedirs(r)
        with open(os.path.join(r, "paper_state.json"), "w") as f:
            json.dump({"at": 1798326545, "start": 1000, "cash": 975, "equity": 990, "desks": [{"id": "d", "name": "Desk", "trades": 1, "equity": 990}], "limits": {"max_open": 10}, "proof": {"trades": 467},
                       "open": [{"desk": "d", "coin": "ethereum:0x" + "a" * 40, "symbol": "0xaaaaaaaa", "chain": "ethereum", "usd": 25}, {"desk": "d", "symbol": "X" * 40, "chain": None, "usd": 10}], "closed": []}, f)
        p = B.build(t, os.path.join(t, "out"), os.path.join(t, "js"))["paper"]
        assert p["connected"] and p["cash"] == 975 and p["positions"][0]["name"] == "Coin on Ethereum" and p["positions"][1]["name"] == "X" * 16 and p["trades"] == [] and p["desks"][0]["equity"] == 990
        assert "0xaaaa" not in json.dumps(p)


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
