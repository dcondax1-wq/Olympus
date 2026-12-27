"""Wave 12-26, lane q-charts: the NQ chart, Market Brain, Replay, Order flow, Markets and hub words show today's file, in plain words.
No network, no browser, a few seconds. Run: python -X utf8 -m tests.test_w26_q_charts"""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "tools", "web_public")
BAD = []


def check(name, ok, got=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  -> {got}"))
    if not ok:
        BAD.append(name)


def read(p):
    return open(os.path.join(W, p), encoding="utf-8").read()


def node(code):
    r = subprocess.run(["node", "--input-type=module", "-e", code], cwd=W, capture_output=True, text=True, timeout=50)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def main():
    t = read("nq/terminal.js")
    check("terminal: gamma and levels come from the nightly hub files, not the November / Dec 2 ones",
          "pantheon.json" not in t and "liquidity_draws.json" not in t and "hubs/gamma.json" in t and "hubs/liquidity.json" in t)
    small = [x for x in re.findall(r"font\s*=\s*['\"`][^'\"`]*?(\d+(?:\.\d+)?)px", t) if float(x) < 13]
    check("terminal: no chart text under 13 px", not small, small)
    o = node("""
import fs from 'fs'; import { createRequire } from 'module'; const require = createRequire(process.cwd() + '/x.js');
const M = require('./nq/marketcore.js'), hubs = {}; for (const i of M.IDS) try { hubs[i] = JSON.parse(fs.readFileSync('nq/hubs/' + i + '.json')); } catch (e) {}
const v = M.view(JSON.parse(fs.readFileSync('nq/hubs/index.json')), hubs, {}), out = { heads: v.cards.map((c) => c.headline || '') };
fs.mkdirSync(process.env.TD, { recursive: true });
const load = async (p, n, cut) => { let s = fs.readFileSync(p, 'utf8'); if (cut) s = cut(s); fs.writeFileSync(process.env.TD + '/' + n, s); return import(process.env.TD + '/' + n); };
const S = await load('renaissance/hubs/strip.js', 'strip.mjs');
out.close = S.sayHead('Dealers lean lower: 27,882.75 (4h gap) is the most likely visit at 49%, 28,283 the other way at 48%. Rest.');
out.far = S.sayHead('Dealers lean lower: 27,882.75 (4h gap) is the most likely visit at 69%, 28,283 the other way at 48%. Rest.');
out.iso = S.sayHead('Next up: FOMC minutes 2026-12-30 14:00 ET - no reaction history for it in the repo.'); out.nil = S.sayHead(null);
const cut = (s) => s.slice(s.indexOf('const WHY'), s.indexOf('/** open the day where'));
const R = await load('nq/replay.js', 'say.mjs', cut);
const days = fs.readdirSync('nq/replay').filter((f) => /^20/.test(f)).map((f) => JSON.parse(fs.readFileSync('nq/replay/' + f)));
out.ev = days.flatMap((d) => (d.events || []).map((e) => R.sayEvent(e.text))); out.notes = days.flatMap((d) => (d.notes || []).map((n) => [n.text, R.sayNote(n.text)]));
console.log(JSON.stringify(out));
""")
    left = [h for h in o["heads"] if re.search(r"\d{4}-\d\d-\d\d|no newer bars here|/MNQ|\bpts\b", h)]
    check("Market Brain: headlines carry no file jargon, no computer dates", o["heads"] and not left, left)
    check("a 1-point gap is no lean; a 21-point gap still is", o["close"].startswith("No side stands out") and o["far"].startswith("Dealers lean lower"), o["close"])
    check("hub headlines: a date a person reads; an empty one stays empty", "Dec 30" in o["iso"] and "2026" not in o["iso"] and "repo" not in o["iso"] and o["nil"] is None, o["iso"])
    ev = [e for e in o["ev"] if re.search(r"ATR|CISD|inducement|LIT step|displacement", e)]
    check(f"Replay: all {len(o['ev'])} story lines in plain words", o["ev"] and not ev, ev[:3])
    bad = [b for a, b in o["notes"] if re.search(r"twin|gap [A-Z_]+|vs the", b)]
    check(f"Replay: all {len(o['notes'])} real-account notes in plain words", not bad, bad[:3])
    check("volatility hub: days already over are not in the days ahead", "f.d >= today" in read("renaissance/hubs/s_vol.js"))
    mk = read("nq/mkt.css")
    check("Markets: no text under 13 px", not [x for x in re.findall(r"font(?:-size)?:[^;}]*?(\d+(?:\.\d+)?)px", mk) if float(x) < 13])
    of = read("nq/ofstrip.js")
    check("footprint: the price scale fits the bars on screen", "windowNow(" in of and "if (quiet) return;" in of)
    H = os.path.join(ROOT, "tools", "web_public", "renaissance", "intel", "hubs")
    src = read("renaissance/intel/hubs/market-discoveries.js"); i, j = src.index("const OUT"), src.index("/** the feed")
    code = ("const cap=(s)=>s?s[0].toUpperCase()+s.slice(1):s,int=String;" + src[i:j].replace("export function", "function") + ";const W=await import(process.argv[1]);const A=JSON.parse((await import('fs')).readFileSync(process.argv[2],'utf8')).anomalies;"
            "console.log(JSON.stringify({d:A.map(deep),w:[W.where('data/news/events.csv (official release dates) + data/NQ_5m.csv (NQ futures)'),W.where('x/some_new.json'),W.where('Deep Field')]}))")
    r = subprocess.run(["node", "--input-type=module", "-e", code, "file://" + os.path.join(H, "_names.js"), os.path.join(ROOT, "tools", "web_public", "deepfield", "data", "unknown.json")], capture_output=True, text=True, encoding="utf-8", timeout=30)
    q = json.loads(r.stdout) if r.returncode == 0 else {"d": [], "w": [r.stderr[-200:]]}
    odd = [x["title"] for x in q["d"] if not re.match(r"[A-Z0-9].*[a-z]{3}", x["title"]) or re.search(r"\de-\d", x["title"] + x["meta"])]
    check(f"Market discoveries: all {len(q['d'])} findings are headed by words, not odds", q["d"] and not odd, odd[:3])
    check("sources are named in words", q["w"] == ["the official release dates and NQ 5-minute prices", "some new", "Deep Field"], q["w"])
    print("\nALL OK" if not BAD else f"\n{len(BAD)} FAILED")
    return 1 if BAD else 0


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        os.environ["TD"] = d
        sys.exit(main())
