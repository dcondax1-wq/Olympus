"""Build the one-file phone preview page: out/index.html.
python research/wave1211/dash-previews/build.py
Inputs: prior/*.dc.html (the earlier Planner/Agency/JARVIS takes), designs.py (new takes),
live/*.jpg (screenshots of today's live Home and Trading, taken from tools/web_public/renaissance at 390x844)."""
import base64, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mtn import peak  # noqa: E402
import designs  # noqa: E402
import designs2  # noqa: E402

BASE_CSS = r"""
*{box-sizing:border-box}
.s{width:390px;height:844px;position:relative;overflow:hidden;background:#101113;color:#eef0f3;
 font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;-webkit-font-smoothing:antialiased}
.a{position:absolute}
a{color:#c3c7cd;text-decoration:none}
.hd{position:absolute;left:24px;right:24px;top:20px;display:flex;justify-content:space-between;font-size:12px;letter-spacing:.2em;color:#8c9199;z-index:2}
.k{font-size:12px;font-weight:600;letter-spacing:.2em;color:#8c9199;text-transform:uppercase}
.gold{color:#f1c14b}.mint{color:#77db89}.red{color:#ff8a7a}.m{color:#8c9199}.m2{color:#b4b9c0}
.big{font-weight:200;letter-spacing:-.045em;line-height:1;white-space:nowrap}
.btn{display:flex;align-items:center;justify-content:center;height:52px;border-radius:26px;background:#f1c14b;color:#141414;font-weight:600;font-size:16px}
.gh{display:flex;align-items:center;justify-content:center;height:52px;border-radius:26px;border:1px solid #3a3e44;color:#eef0f3;font-weight:500;font-size:16px}
.card{background:#16171a;border:1px solid #26292e;border-radius:18px}
.bar{height:4px;border-radius:2px;background:#2a2d31;overflow:hidden}.bar i{display:block;height:100%;background:#c3c7cd}
.list{margin:0;padding:0;list-style:none}
.list li{display:flex;justify-content:space-between;gap:12px;padding:13px 0;border-bottom:1px solid #22252a;font-size:15px}
.list li:last-child{border-bottom:0}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;vertical-align:0}
.steps{margin:0;padding:0;list-style:none}
.steps li{display:grid;grid-template-columns:34px 1fr auto;gap:10px;align-items:start;padding:12px 0;border-bottom:1px solid #22252a;font-size:16px}
.steps b{width:26px;height:26px;border-radius:50%;border:1px solid #3a3e44;display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:500}
.steps li:first-child b{border-color:#f1c14b;color:#f1c14b}
.steps .m{font-size:13px;margin-top:2px}
.pill{display:flex;align-items:center;gap:8px;padding:8px 14px;border-radius:20px;border:1px solid #3a3e44;font-size:13px;color:#c3c7cd}
.pill i{width:8px;height:8px;border-radius:50%}
.river{margin:0;padding:0 0 0 22px;list-style:none;border-left:1px solid #2c2f34}
.river li{position:relative;padding:0 0 22px;font-size:16px;line-height:1.35}
.river li>i{position:absolute;left:-28px;top:3px;width:11px;height:11px;border-radius:50%;background:#101113;border:2px solid #8c9199}
.river .gold-dot{background:#f1c14b;border-color:#f1c14b}.river .mint-dot{background:#77db89;border-color:#77db89}
.river .k{font-size:12px;margin-bottom:4px}
.pile{display:grid;grid-template-columns:92px 1fr;align-items:center;padding:18px 0;border-bottom:1px solid #22252a}
.pile .n{font-size:60px;font-weight:200;letter-spacing:-.04em;line-height:1}.pile .m{font-size:13px;margin-top:3px}
.tile{border-radius:16px;padding:14px 16px;border:1px solid #26292e;background:#16171a}
.tile.w{border-color:#2f4a36}.tile.w div:nth-child(2){color:#77db89}.tile.l div:nth-child(2){color:#ff8a7a}
.cal{display:grid;grid-template-columns:repeat(7,1fr);gap:10px 6px}
.cal-d{height:40px;display:flex;align-items:center;justify-content:center;border-radius:50%;font-size:14px;color:#b4b9c0;margin:0 auto;width:40px}
.cal-d.fut{color:#5d6168}.cal-d.today{border:1px solid #f1c14b;color:#f1c14b}
.cal-d.cw{background:#77db89;color:#0d0e10;font-weight:600}.cal-d.cl{background:#ff8a7a;color:#0d0e10;font-weight:600}.cal-d.cn{background:#2c2f34}
.lights{margin:0;padding:0;list-style:none}
.lights li{display:grid;grid-template-columns:28px 1fr;gap:6px;padding:15px 0;border-bottom:1px solid #22252a;font-size:17px}
.lights li i{width:14px;height:14px;border-radius:50%;margin-top:4px;box-shadow:0 0 12px currentColor}
.lights .m{font-size:13px;margin-top:3px;line-height:1.4}
.st{font-size:15px;line-height:1.3}.st .k{font-size:12px;margin-bottom:3px}.st .m{font-size:12px}
.six{display:grid;grid-template-columns:1fr 1fr;gap:26px 16px}
.six .v{font-size:40px;font-weight:200;letter-spacing:-.03em;margin-top:6px;white-space:nowrap}.six .m{font-size:13px;margin-top:2px}
.acc{padding:14px 0;border-bottom:1px solid #22252a}
.chip{display:block;flex:1;height:8px;border-radius:4px;background:#2a2d31}.chip.w{background:#77db89}.chip.l{background:#ff8a7a}

.s.n{background:#000;color:#f2eefa}
.n .aur{position:absolute;inset:0;background:radial-gradient(120% 55% at 50% -8%,rgba(157,89,238,.30),rgba(0,0,0,0) 62%),radial-gradient(80% 30% at 100% 100%,rgba(61,37,94,.35),rgba(0,0,0,0) 70%);pointer-events:none}
.n .card{background:#16131e;border:1px solid #3e255e;box-shadow:0 0 22px rgba(157,89,238,.16),inset 0 1px 0 rgba(255,255,255,.05)}
.n .card.hi{border-color:#4d2e76;box-shadow:0 0 34px rgba(157,89,238,.34),inset 0 1px 0 rgba(255,255,255,.07)}
.n .k,.n .hd{color:#a89cc2}.n .m{color:#9d93b3}.n .m2{color:#cfc6e2}
.n .gold{color:#f1c14b}.n .mint{color:#77db89}.n .red{color:#ff8a7a}
.n .glow{text-shadow:0 0 30px rgba(241,193,75,.35)}.n .mint.glow{text-shadow:0 0 30px rgba(119,219,137,.4)}
.n .bar{background:#241a35}.n .bar i{background:#f1c14b}
.n .btn{background:#f1c14b;box-shadow:0 0 22px rgba(241,193,75,.28)}.n .gh{border-color:#4d2e76;color:#f2eefa;background:#16131e}
.n .list li,.n .steps li,.n .lights li{border-bottom-color:#2a1f3d}
.n .steps b{border-color:#4d2e76}.n .pill{border-color:#4d2e76;color:#cfc6e2;background:#16131e}
"""

# placeholders in the earlier takes -> realistic content (no names, no real phone numbers)
PH = [
    ("My name is [YOUR NAME]", "This is Mercury"),
    ("I&#39;m [YOUR NAME] with [YOUR AGENCY]", "I&#39;m with Mercury"),
    ("Thanks,[YOUR NAME]", "Thanks,<br>Mercury"),
    ("[YOUR NAME]", "boss"), ("[YOUR AGENCY]", "Mercury"),
    ("[THEIR NUMBER]", "(555) 010-0142"),
    ("[YOUR NEXT TASK]", "Pick the payout"),
    ("[YOUR TASKS]", "3 open cards"), ("[YOUR TASK]", "Confirm the eval fees"),
    ("[TOP TASK 1]", "Answer the ATLAS payout card"), ("[TOP TASK 2]", "Confirm $300.40 eval fees"),
    ("[TOP TASK 3]", "Gym · 1 h"),
    ("[ONE TASK, ONE RESULT]", "ATLAS payout card answered"),
    ("[YOUR HABIT 1]", "Gym"), ("[YOUR HABIT 2]", "Read 20 min"), ("[YOUR HABIT 3]", "Journal the day"),
    ("[YOUR EVENT]", "Keep-alive check"), ("[TASK]", "Review Zlarior's week"),
    ("[LENGTH]", "15 min"), ("[TIME]", "6:00 PM"), ("[X h]", "9 h"), ("[X]", "25"), ("[n]", "2"),
]
LINES = ["ATLAS hits $1,350. Ask for the $250.", "Zlarior 50K passes the eval.",
         "Keep-alive covers the 7-day rule.", "Mercury signs its first client."]


def fix_prior(body):
    for i, line in enumerate(LINES):
        body = body.replace("[write a line]", line, 1)
    for a, b in PH:
        body = body.replace(a, b)
    # text >= 12 px
    body = re.sub(r"font-size:\s*(\d+(?:\.\d+)?)px", lambda m: "font-size: %spx" % (m.group(1) if float(m.group(1)) >= 12 else "12"), body)
    body = re.sub(r"font:\s*(\d+)\s+(\d+(?:\.\d+)?)px", lambda m: "font: %s %spx" % (m.group(1), m.group(2) if float(m.group(2)) >= 12 else "12"), body)

    def img(m):
        st = re.search(r'style="([^"]*)"', m.group(0)).group(1)
        w = int(re.search(r"width:\s*(\d+)px", st).group(1))
        h = int(re.search(r"height:\s*(\d+)px", st).group(1))
        st = re.sub(r"object-[a-z]+:[^;]*;?", "", st)
        return peak(w, h, 200, "photo", style=st)
    # no web fonts: Georgia is wider than Instrument Serif, so the long serif question in J07 gets a smaller size
    body = body.replace("font-size: 34px; line-height: 1.12\">Send", "font-size: 27px; line-height: 1.15\">Send")
    # 11px labels became 12px: give the two giant headlines under them a few px more room
    body = body.replace("top: 84px; margin: 0; font-size: 96px", "top: 88px; margin: 0; font-size: 96px")
    body = body.replace("top: 82px; margin: 0; font-family: 'Instrument Serif', Georgia, serif; font-weight: 400; font-size: 88px",
                        "top: 92px; margin: 0; font-family: 'Instrument Serif', Georgia, serif; font-weight: 400; font-size: 84px")
    return re.sub(r'<img src="MOUNTAIN_IMAGE"[^>]*>', img, body)


def load_prior(path):
    t = open(path, encoding="utf-8").read()
    title = re.search(r"<title>(.*?)</title>", t).group(1)
    css = "\n".join(re.findall(r"<style>(.*?)</style>", t, re.S))
    css = css.replace("body{margin:0}", "")
    css = re.sub(r"font-size:\s*(\d+)px", lambda m: "font-size:%spx" % max(12, int(m.group(1))), css)
    body = t.split("<x-dc>", 1)[1].split("</x-dc>", 1)[0]
    body = re.sub(r"<helmet>.*?</helmet>", "", body, flags=re.S)
    return title.split("·", 1)[1].strip(), css, fix_prior(body.strip())


def jpg(name):
    with open(os.path.join(HERE, "live", name), "rb") as f:
        return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()


ONE_LINERS = {
    "P": ["Today as a trail up the mountain: done below, next above.", "One next thing, with a big Start button.",
          "The week as stacked stones: each day a stone.", "Money as altitude: how high the accounts have climbed.",
          "Three things today; strike them through.", "A time ruler: the day as a ruler with free blocks.",
          "A short letter to yourself for tonight.", "A focus dial: one task, one timer.",
          "December as a ridge line: the month's shape.", "Habit moons: each habit a moon that fills."],
    "A": ["The agency's shop window: what clients see.", "Pipeline as a river: leads flowing to signed.",
          "One big number: $0 collected, the goal next to it.", "Lead cards you swipe through.",
          "Today's one call, with the script.", "The plan to first client, step by step.",
          "Pace: how fast to the $5,000 goal.", "Leads nearby as a radar.", "A wall of demo sites.",
          "A cold email, drafted and ready."],
    "J": ["A listening orb: tap and talk.", "Plain chat with JARVIS.", "A command palette: type what you want.",
          "The Brief: your evening in five lines.", "What JARVIS did today, as a log.", "One question, one big answer.",
          "Decide: yes/no cards, one at a time.", "Your tools orbiting the core.", "Name tags: what each bot is called.",
          "Voice mode, full screen."],
}


def build():
    items = []  # tab, sub, n, name, line, css, html
    items.append(dict(tab="home", sub=None, n=1, name="Today's timeline (live now)",
                      line="What's on your phone today: the timeline over the mountain, accounts to go, Needs you.",
                      css="img{display:block}", html=f'<img src="{jpg("home_live.jpg")}" width="390" height="844" alt="Live Home today">', live=True))
    items.append(dict(tab="trading", sub=None, n=1, name="Two bots, two words (live now)",
                      line="What's on your phone today. It says 'Wait.' with dashes because the PC report was 47 min old.",
                      css="img{display:block}", html=f'<img src="{jpg("trading_live.jpg")}" width="390" height="844" alt="Live Trading today">', live=True))
    for d in designs.D + designs2.D:
        items.append(dict(tab=d["tab"], sub=d["sub"], n=d["n"], name=d["name"], line=d["line"], css="", html=d["html"]))
    pdir = os.path.join(HERE, "prior")
    pl = [("planner", None, "P", ["Main.dc.html"] + sorted(f for f in os.listdir(pdir) if f.startswith("P"))),
          ("agency", None, "A", sorted(f for f in os.listdir(pdir) if f.startswith("A"))),
          ("more", "jarvis", "J", sorted(f for f in os.listdir(pdir) if f.startswith("J")))]
    for tab, sub, letter, files in pl:
        for i, f in enumerate(files):
            name, css, body = load_prior(os.path.join(pdir, f))
            items.append(dict(tab=tab, sub=sub, n=i + 1, name=name, line=ONE_LINERS[letter][i], css=css, html=body))
    items.sort(key=lambda x: (x["tab"], x["sub"] or "", x["n"]))

    tpls, meta = [], []
    for i, it in enumerate(items):
        inner = it["html"] if it["html"].lstrip().startswith(('<div style="width: 390px', '<div class="s n"')) else f'<div class="s">{it["html"]}</div>'
        tpls.append(f'<template id="t{i}"><style>{it["css"]}</style>{inner}</template>')
        meta.append(dict(t=it["tab"], s=it["sub"], n=it["n"], name=it["name"], line=it["line"], live=it.get("live", False)))
    page = open(os.path.join(HERE, "shell.html"), encoding="utf-8").read()
    page = (page.replace("/*BASE_CSS*/", json.dumps(BASE_CSS))
                .replace("/*META*/", json.dumps(meta, ensure_ascii=False))
                .replace("<!--TEMPLATES-->", "\n".join(tpls)))
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    out = os.path.join(HERE, "out", "index.html")
    open(out, "w", encoding="utf-8").write(page)
    from collections import Counter
    c = Counter((m["t"], m["s"]) for m in meta)
    print(out, os.path.getsize(out), "bytes")
    for k, v in sorted(c.items(), key=lambda kv: (kv[0][0], kv[0][1] or "")):
        print(k, v)


if __name__ == "__main__":
    build()
