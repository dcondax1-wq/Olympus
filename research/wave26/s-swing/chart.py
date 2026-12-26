"""python -X utf8 research/wave26/s-swing/chart.py -> two pictures in research/design/wave-1226/s-swing/ (needs node + playwright)."""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab import *
OUT = os.path.join(ROOT, "research", "design", "wave-1226", "s-swing"); os.makedirs(OUT, exist_ok=True)
d = frame("NASDAQCOM", "NASDAQXCMP"); k = d.index >= START; ix = d.index[k]; r, rf = d.r.to_numpy()[k], d.rf.to_numpy()[k]
L = {"Simply hold": ("#338ced", np.ones(len(r))), "200-day rule": ("#e24d8b", weights("T1", 0, d)[k]), "Turn of the month": ("#9ca3af", weights("M1", 0, d)[k])}
W, H, x0, x1, y0, y1 = 1200, 760, 90, 960, 150, 660
yr = ix.year + ix.dayofyear / 366
X = lambda t: x0 + (t - 1972) / (2027 - 1972) * (x1 - x0)
Y = lambda v: y1 - (np.log10(v) - 3.6) / (6.6 - 3.6) * (y1 - y0)
css = "<style>body{margin:0;background:#0b0d12}text{font-family:system-ui,'DejaVu Sans',sans-serif;fill:#9ca3af;font-size:17px}.h{fill:#f2f4f7;font-size:30px;font-weight:650}.s{font-size:18px}.v{fill:#e8ebf0;font-weight:600}</style>"
m = lambda v: f"${v/1e6:.2f}M" if v >= 1e6 else f"${v/1e3:,.0f}k"
s = f'<svg width="{W}" height="{H}">'
s += '<text class="h" x="40" y="56">$10,000 in the Nasdaq since June 1972</text><text class="s" x="40" y="88">The 200-day rule ends higher only because of the early years. After tax it ends behind holding.</text>'
for v in (1e4, 1e5, 1e6): s += f'<line x1="{x0}" x2="{x1}" y1="{Y(v)}" y2="{Y(v)}" stroke="#252a34"/><text x="{x0-12}" y="{Y(v)+6}" text-anchor="end">{ {1e4:"$10k",1e5:"$100k",1e6:"$1M"}[v]}</text>'
for y in range(1980, 2027, 10): s += f'<text x="{X(y)}" y="{y1+30}" text-anchor="middle">{y}</text>'
ends = []
for n, (col, w) in L.items():
    e = 1e4 * np.cumprod(1 + growth(w, r, rf)); q = np.r_[np.arange(0, len(e), 10), len(e) - 1]
    s += f'<path d="M' + "L".join(f"{X(yr[i]):.1f} {Y(e[i]):.1f}" for i in q) + f'" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round"/>'
    ends.append([Y(e[-1]), n, col, e[-1]])
ends.sort()
for i in range(1, len(ends)): ends[i][0] = max(ends[i][0], ends[i - 1][0] + 50)
for y, n, col, v in ends: s += f'<circle cx="{x1+18}" cy="{y-5}" r="5" fill="{col}"/><text class="v" x="{x1+32}" y="{y}">{n}</text><text x="{x1+32}" y="{y+21}">{m(v)}</text>'
s += f'<text x="40" y="{H-28}" style="font-size:15px">Tested, not real money. FRED Nasdaq Composite to {ix[-1].date()}, trading costs in, before tax. Dividends counted from 2005. Log scale.</text></svg>'
F = json.load(open(os.path.join(HERE, "follow.json")))["publication"]
rows = sorted([(v["name"], v["year"], v["before"], v["after"], a) for a, v in F.items() if v["before"] is not None and a not in ("D3", "D4", "M5", "C1")], key=lambda z: -z[2])
H2 = 200 + 48 * len(rows) + 70; Z = lambda g: 830 + g * 100 * 20
t = f'<svg width="{W}" height="{H2}"><text class="h" x="40" y="56">Most edges faded once they were in a book</text><text class="s" x="40" y="88">Yearly gap to simply holding, before and after each rule was published</text>'
t += '<circle cx="48" cy="118" r="6" fill="#338ced"/><text x="62" y="124">before</text><circle cx="148" cy="118" r="6" fill="#e24d8b"/><text x="162" y="124">after</text>'
for g in (-.15, -.10, -.05, 0, .05, .10): t += f'<line x1="{Z(g)}" x2="{Z(g)}" y1="150" y2="{H2-80}" stroke="{"#5b6472" if g == 0 else "#20252e"}"/><text x="{Z(g)}" y="{H2-56}" text-anchor="middle">{"holding" if g == 0 else f"{g*100:+.0f}%"}</text>'
for i, (n, y, b, a, _) in enumerate(rows):
    yy = 176 + 48 * i
    t += f'<text x="40" y="{yy+6}" class="v" style="font-weight:500">{n.split(",")[0].split(" (")[0].split(":")[0]} <tspan fill="#9ca3af">{y}</tspan></text><line x1="{Z(a)}" x2="{Z(b)}" y1="{yy}" y2="{yy}" stroke="#3a4250" stroke-width="2"/><circle cx="{Z(b)}" cy="{yy}" r="7" fill="#338ced"/><circle cx="{Z(a)}" cy="{yy}" r="7" fill="#e24d8b"/>'
t += f'<text x="40" y="{H2-20}" style="font-size:15px">Tested on the Nasdaq Composite 1972 to 2026, costs in. Markets differ between the two spans, so part of this can be luck. Undated folk rules left out.</text></svg>'
js = """const {chromium}=require('playwright');const fs=require('fs');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1200,height:800},deviceScaleFactor:1.5});
for(const [f,o] of JSON.parse(process.argv[2])){await p.setContent(fs.readFileSync(f,'utf8'));const u=(await(await p.$('svg')).screenshot()).toString('base64');
const w=await p.evaluate(async u=>{const i=new Image();i.src='data:image/png;base64,'+u;await i.decode();const c=document.createElement('canvas');c.width=i.width;c.height=i.height;c.getContext('2d').drawImage(i,0,0);return c.toDataURL('image/webp',.88)},u);
fs.writeFileSync(o,Buffer.from(w.split(',')[1],'base64'))}await b.close()})()"""
with tempfile.TemporaryDirectory() as T:
    jobs = []
    for n, body in (("growth", s), ("faded", t)):
        open(f"{T}/{n}.html", "w").write(css + body); jobs.append([f"{T}/{n}.html", f"{OUT}/{n}.webp"])
    open(f"{T}/s.cjs", "w").write(js); subprocess.run(["node", f"{T}/s.cjs", json.dumps(jobs)], check=True)
print([(f, os.path.getsize(os.path.join(OUT, f))) for f in os.listdir(OUT)])
