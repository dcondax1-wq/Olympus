"""The 30 new takes (Home 2-6, Trading 2-6, More: Activity/Bots/MFFU/Money 1-5).
Numbers are the real ones the live site showed on Thu Dec 10 (PC report 8:30 PM ET); MFFU sim/eval $ are not cash."""
from mtn import peak, ridge

HD = '<header class="hd"><span>THU · DEC 10</span><span>9:40 PM ET</span></header>'


def hd(left="THU · DEC 10", right="9:40 PM ET"):
    return f'<header class="hd"><span>{left}</span><span>{right}</span></header>'


# real numbers (live site, Dec 10 evening)
ACCTS = [  # name, kind, shown, to_go, progress 0-1, cushion
    ("Zlarior 50K", "eval", "$51,565", "$1,435 to pass", 1565 / 3000, "$1,486"),
    ("ATLAS 25K", "funded", "$635", "$715 to payout", 635 / 1350, "$752"),
    ("Zlarior 25K #2", "eval", "$25,454", "$1,046 to pass", 454 / 1500, "≈ $540"),
    ("Rapid EOD 25K", "eval", "$25,256", "$1,244 to pass", 256 / 1500, "≈ $880"),
    ("Rapid EOD 25K #2", "eval", "$24,892", "$1,608 to pass", 0.0, "≈ $880"),
]

D = []


def add(tab, num, name, line, html, sub=None):
    D.append(dict(tab=tab, sub=sub, n=num, name=name, line=line, html=html))


# ------------------------------------------------------------------ HOME
add("home", 2, "Summit", "The mountain is the page: one big number at the top, the closest payout under it.", f"""
{peak(390, 430, 195, 'dark', style='position:absolute;left:0;top:0')}
{HD}
<div class="k a" style="left:24px;top:300px">Open sim profit · 5 accounts</div>
<div class="big a" style="left:20px;top:324px;font-size:84px">$2,802</div>
<p class="a m2" style="left:24px;right:24px;top:420px;margin:0;font-size:16px;line-height:1.45">Practice money, not cash yet. The first real dollar is a payout.</p>
<div class="card a" style="left:24px;right:24px;top:494px;padding:18px 20px">
  <div class="k gold">Closest to real money</div>
  <div style="margin-top:8px;font-size:22px;font-weight:500">ATLAS · $715 to go</div>
  <div class="m" style="margin-top:4px;font-size:14px">At $1,350 profit you ask for the $250 first payout.</div>
  <div class="bar" style="margin-top:14px"><i style="width:47%;background:#f1c14b"></i></div>
  <div style="display:flex;justify-content:space-between;margin-top:8px;font-size:13px" class="m"><span>$635 now</span><span>$1,350</span></div>
</div>
<div class="a" style="left:24px;right:24px;top:690px;display:grid;grid-template-columns:1fr 1fr;gap:10px">
  <a class="btn">Needs you · 3</a><a class="gh">Open Trading</a>
</div>
<div class="a m" style="left:24px;right:24px;top:770px;font-size:13px;display:flex;justify-content:space-between"><span>6 bots armed · all flat</span><span>PC 8:30 PM</span></div>
""")

add("home", 3, "One sentence", "The whole day in one sentence, big. Three small numbers under it. Nothing else.", f"""
{HD}
<div class="k a" style="left:24px;top:96px">Olympus · tonight</div>
<h1 class="a" style="left:22px;right:22px;top:124px;margin:0;font-size:46px;font-weight:200;letter-spacing:-.03em;line-height:1.08">All five accounts are flat. The bots wake at <span class="gold">2:00 AM</span>.</h1>
<div class="a" style="left:24px;right:24px;top:440px;display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid #2a2d31;border-bottom:1px solid #2a2d31">
  <div style="padding:18px 0"><div class="k">Today</div><div style="font-size:26px;font-weight:300;margin-top:6px">$0</div></div>
  <div style="padding:18px 0 18px 14px;border-left:1px solid #2a2d31"><div class="k">December</div><div class="mint" style="font-size:26px;font-weight:300;margin-top:6px">+$927</div></div>
  <div style="padding:18px 0 18px 14px;border-left:1px solid #2a2d31"><div class="k">Needs you</div><div class="gold" style="font-size:26px;font-weight:300;margin-top:6px">3</div></div>
</div>
<p class="a m" style="left:24px;right:24px;top:560px;margin:0;font-size:14px;line-height:1.5">December = Zlarior's 4 closed sim trades. Sim / eval money is not cash until a payout.</p>
{ridge(390, 150, style='position:absolute;left:0;bottom:0')}
""")

peaks = []
xs = [39, 117, 195, 273, 351]
order = [ACCTS[0], ACCTS[1], ACCTS[2], ACCTS[3], ACCTS[4]]
for i, (nm, kind, shown, togo, p, cush) in enumerate(order):
    top = 360 - int(max(p, 0.04) * 250)
    col = "#f1c14b" if i == 0 else "#c3c7cd"
    peaks.append(f'<path d="M{xs[i]-46} 380 L{xs[i]} {top} L{xs[i]+46} 380 Z" fill="#1b1d21" stroke="#34373d"/>'
                 f'<circle cx="{xs[i]}" cy="{top}" r="4" fill="{col}"/>'
                 f'<text x="{xs[i]}" y="{top-12}" text-anchor="middle" fill="{col}" font-size="13" font-weight="600">{int(round(p*100))}%</text>')
labels = "".join(
    f'<div style="width:78px;text-align:center"><div style="font-size:12px;font-weight:600;line-height:1.3">{nm.replace("Rapid EOD", "Rapid")}</div><div class="m" style="font-size:12px;margin-top:2px">{togo.split(" to")[0]}</div></div>'
    for (nm, kind, shown, togo, p, cush) in order)
add("home", 4, "Five peaks", "Each account is a peak: its height is how far it has climbed to pass or payout.", f"""
{HD}
<div class="k a" style="left:24px;top:96px">Five climbs</div>
<h1 class="a" style="left:22px;right:22px;top:120px;margin:0;font-size:44px;font-weight:200;letter-spacing:-.03em;line-height:1.05">Zlarior 50K is <span class="gold">past halfway.</span></h1>
<svg class="a" style="left:0;top:250px" width="390" height="390" viewBox="0 0 390 390" aria-hidden="true">
<path d="M0 110 H390" stroke="#2c2f34" stroke-dasharray="2 6"/><text x="384" y="102" text-anchor="end" fill="#8c9199" font-size="12">pass / payout</text>
{''.join(peaks)}<path d="M0 380 H390" stroke="#2c2f34"/></svg>
<div class="a" style="left:0;right:0;top:640px;display:flex;justify-content:space-around">{labels}</div>
<p class="a m" style="left:24px;right:24px;top:740px;margin:0;font-size:13px;line-height:1.5">Amounts = still to go. ATLAS counts from $0 like MFFU shows it.</p>
""")

stars = "".join(f'<circle cx="{(i*73)%390}" cy="{(i*41)%300+10}" r="{1 if i%3 else 1.4}" fill="#c3c7cd" opacity="{0.25+0.5*((i*7)%5)/5:.2f}"/>' for i in range(46))
add("home", 5, "Night watch", "A night sky over the peak and the one time that matters next.", f"""
<svg class="a" style="left:0;top:0" width="390" height="844" aria-hidden="true">{stars}<circle cx="318" cy="96" r="20" fill="#d8dbe0" opacity=".9"/><circle cx="328" cy="90" r="18" fill="#101113"/></svg>
{peak(390, 380, 150, 'dark', glow=False, style='position:absolute;left:0;top:250px')}
{HD}
<div class="k a" style="left:24px;top:110px">Next entry window</div>
<div class="big a" style="left:18px;top:136px;font-size:104px">2:00<span style="font-size:40px;letter-spacing:0"> AM</span></div>
<p class="a m2" style="left:24px;top:256px;margin:0;font-size:16px">in 4 h 20 min · Zlarior looks for a sweep</p>
<ul class="a list" style="left:24px;right:24px;top:560px">
 <li><span>London open · LIT's main window</span><span class="m">3:00 AM</span></li>
 <li><span>NY open · ATLAS window</span><span class="m">9:30 AM</span></li>
 <li><span>Last LIT entry</span><span class="m">3:30 PM</span></li>
 <li><span class="gold">Keep-alive trade if quiet</span><span class="m">Tue 3:30 PM</span></li>
</ul>
<div class="a m" style="left:24px;bottom:28px;font-size:13px">6 armed · all flat · times ET</div>
""")

add("home", 6, "Three cards", "Only what needs your yes, as a stack of cards you answer one by one.", f"""
{peak(390, 300, 260, 'dark', style='position:absolute;left:0;top:0;opacity:.7')}
{HD}
<div class="k gold a" style="left:24px;top:96px">Needs you · 3</div>
<h1 class="a" style="left:22px;right:24px;top:120px;margin:0;font-size:40px;font-weight:200;letter-spacing:-.03em;line-height:1.08">One answer and you're free.</h1>
<div class="card a" style="left:48px;right:48px;top:296px;height:300px;opacity:.35"></div>
<div class="card a" style="left:36px;right:36px;top:306px;height:300px;opacity:.6"></div>
<div class="card a" style="left:24px;right:24px;top:318px;padding:22px 22px 20px;border-color:#3a3e44">
  <div class="k">1 of 3 · ATLAS payout</div>
  <div style="margin-top:12px;font-size:23px;line-height:1.25;font-weight:400">Ask for $250 at $1,350 profit, or wait and ask $500 at $1,600?</div>
  <div class="m" style="margin-top:12px;font-size:14px;line-height:1.45">ATLAS is at $635. Claude's research: take the $250 first.</div>
  <div style="margin-top:22px;display:grid;grid-template-columns:1fr 1fr;gap:10px"><a class="btn">$250 first</a><a class="gh">Wait to $1,600</a></div>
</div>
<ul class="a list" style="left:24px;right:24px;top:660px">
 <li><span>2 · Confirm eval fees $300.40</span><span class="m">›</span></li>
 <li><span>3 · Fast entry: send on first trade</span><span class="m">›</span></li>
</ul>
""")

# ------------------------------------------------------------------ TRADING
add("trading", 2, "Split screen", "Top half Zlarior, bottom half ATLAS. One big number each.", f"""
{hd('NQ 26,089', '9:40 PM ET')}
<div class="a" style="left:0;right:0;top:56px;height:382px;border-bottom:1px solid #2a2d31">
  {peak(390, 382, 300, 'dark', glow=False, style='position:absolute;left:0;top:0;opacity:.6')}
  <div class="k a" style="left:24px;top:28px">Zlarior · LIT · 2 evals</div>
  <div class="big a mint" style="left:20px;top:58px;font-size:88px">+$927</div>
  <div class="a m2" style="left:24px;top:162px;font-size:16px">December, 4 closed trades</div>
  <div class="a" style="left:24px;right:24px;top:300px;display:flex;justify-content:space-between;font-size:15px"><span>Flat · waits for a sweep</span><span class="m">2:00 AM</span></div>
</div>
<div class="a" style="left:0;right:0;top:438px;height:330px">
  <div class="k a" style="left:24px;top:28px">ATLAS · funded 25K</div>
  <div class="big a" style="left:20px;top:58px;font-size:88px">$635</div>
  <div class="a m2" style="left:24px;top:162px;font-size:16px">profit · $715 to the first payout</div>
  <div class="bar a" style="left:24px;right:24px;top:212px"><i style="width:47%;background:#f1c14b"></i></div>
  <div class="a" style="left:24px;right:24px;top:262px;display:flex;justify-content:space-between;font-size:15px"><span>Flat · NY window</span><span class="m">9:30 AM</span></div>
</div>
<div class="a m" style="left:24px;right:24px;bottom:28px;font-size:13px;display:flex;justify-content:space-between"><span>6 armed</span><span>Show me everything ›</span></div>
""")

rows = "".join(
    f'<div style="margin-bottom:26px"><div style="display:flex;justify-content:space-between;font-size:15px"><span>{nm}</span><span class="{"gold" if i==0 else "m2"}">{togo}</span></div>'
    f'<div class="bar" style="margin-top:9px;height:6px;border-radius:3px"><i style="width:{max(p,0.01)*100:.0f}%;{"background:#f1c14b" if i==0 else ""}"></i></div></div>'
    for i, (nm, kind, shown, togo, p, cush) in enumerate(ACCTS))
add("trading", 3, "Distance", "How far each account is from passing or its payout, longest bar first.", f"""
{hd('NQ 26,089', '9:40 PM ET')}
<div class="k a" style="left:24px;top:96px">Distance to the line</div>
<div class="big a" style="left:20px;top:122px;font-size:76px">$1,435</div>
<p class="a m2" style="left:24px;right:24px;top:206px;margin:0;font-size:16px">Zlarior 50K to pass. It is the closest eval.</p>
<div class="a" style="left:24px;right:24px;top:290px">{rows}</div>
{ridge(390, 110, style='position:absolute;left:0;bottom:0')}
""")

trades = [("Oct 28", "Z50", -437), ("Nov 16", "Z50", -129), ("Nov 17", "ATLAS", 1792), ("Nov 18", "ATLAS", -113),
          ("Dec 2", "Z50", 1014), ("Dec 2", "Z25", 338), ("Dec 2", "ATLAS", 676), ("Dec 3", "Z50", -213), ("Dec 3", "Z25", -213)]
bars = []
for i, (d, who, v) in enumerate(trades):
    x = 22 + i * 39
    h = abs(v) / 1792 * 170
    y = 200 - h if v > 0 else 200
    col = "#77db89" if v > 0 else "#ff8a7a"
    bars.append(f'<rect x="{x}" y="{y:.0f}" width="26" height="{max(h,3):.0f}" rx="3" fill="{col}" opacity=".85"/>'
                f'<text x="{x+13}" y="{(y-8) if v>0 else (y+h+18):.0f}" text-anchor="middle" fill="#b4b9c0" font-size="12">{("+" if v>0 else "−")}{abs(v)//1000 and str(round(abs(v)/1000,1))+"k" or abs(v)}</text>'
                f'<text x="{x+13}" y="380" text-anchor="middle" fill="#8c9199" font-size="12">{who}</text>')
add("trading", 4, "The tape", "Every live trade since Oct 28 as one bar. Green won, red lost. The truth in one look.", f"""
{hd('NQ 26,089', '9:40 PM ET')}
<div class="k a" style="left:24px;top:96px">9 live trades · since Oct 28</div>
<h1 class="a" style="left:22px;right:24px;top:120px;margin:0;font-size:42px;font-weight:200;letter-spacing:-.03em;line-height:1.08">Few trades. <span class="mint">Big wins</span> pay for the small losses.</h1>
<svg class="a" style="left:0;top:300px" width="390" height="400" viewBox="0 0 390 400" aria-hidden="true"><path d="M16 200 H374" stroke="#3a3e44"/>{''.join(bars)}</svg>
<div class="a" style="left:24px;right:24px;top:720px;display:grid;grid-template-columns:repeat(3,1fr)">
 <div><div class="k">Net (sim)</div><div class="mint" style="font-size:22px;margin-top:4px">+$2,715</div></div>
 <div><div class="k">Won</div><div style="font-size:22px;margin-top:4px">4 of 9</div></div>
 <div><div class="k">LIT PF</div><div style="font-size:22px;margin-top:4px">1.36</div></div>
</div>
""")

add("trading", 5, "Why waiting", "The bot's checklist, in plain words: what it needs before it trades.", f"""
{peak(390, 320, 110, 'dark', glow=False, style='position:absolute;left:0;top:0;opacity:.55')}
{hd('NQ 26,089', '9:40 PM ET')}
<div class="k a" style="left:24px;top:100px">Zlarior · waiting</div>
<div class="big a" style="left:20px;top:126px;font-size:68px;line-height:1">Needs a<br>sweep.</div>
<p class="a m2" style="left:24px;right:24px;top:282px;margin:0;font-size:16px;line-height:1.45">Window opens Fri 2:00 AM and closes 3:30 PM ET. One trade a day.</p>
<ol class="a steps" style="left:24px;right:24px;top:370px">
 <li><b>1</b><div><div>Price sweeps a level</div><div class="m">takes the stops above or below</div></div><span class="m">waiting</span></li>
 <li><b>2</b><div><div>An inducement</div><div class="m">a small trap move after the sweep</div></div><span class="m">—</span></li>
 <li><b>3</b><div><div>5-minute shift (CISD)</div><div class="m">the candle that turns it</div></div><span class="m">—</span></li>
 <li><b>4</b><div><div>Enter · stop 1 tick past the sweep</div><div class="m">one target, the VIX band</div></div><span class="m">—</span></li>
</ol>
<div class="a pill" style="left:24px;bottom:28px"><i style="background:#ff8a7a"></i>Price feed stale · 47 min</div>
""")

# half-ring gauge of cushions
add("trading", 6, "Thinnest cushion", "The one number that can end an account: the smallest room above the floor.", f"""
{hd('NQ 26,089', '9:40 PM ET')}
<div class="k a" style="left:24px;top:96px">Room above the floor</div>
<svg class="a" style="left:45px;top:140px" width="300" height="170" viewBox="0 0 300 170" aria-hidden="true">
 <path d="M20 150 A130 130 0 0 1 280 150" fill="none" stroke="#2a2d31" stroke-width="14" stroke-linecap="round"/>
 <path d="M20 150 A130 130 0 0 1 72 46" fill="none" stroke="#f1c14b" stroke-width="14" stroke-linecap="round"/>
</svg>
<div class="a" style="left:0;right:0;top:232px;text-align:center"><div class="big" style="font-size:72px">≈ $540</div><div class="m2" style="font-size:15px;margin-top:6px">Zlarior 25K #2 · day limit $600</div></div>
<ul class="a list" style="left:24px;right:24px;top:420px">
 <li><span>Zlarior 50K</span><span>$1,486</span></li>
 <li><span>ATLAS 25K funded</span><span>$752</span></li>
 <li><span>Rapid EOD 25K</span><span>≈ $880</span></li>
 <li><span>Rapid EOD 25K #2</span><span>≈ $880</span></li>
 <li><span class="m">All five together</span><span class="m">≈ $4,538</span></li>
</ul>
<p class="a m" style="left:24px;right:24px;top:720px;margin:0;font-size:13px;line-height:1.5">"≈" = from the PC's end-of-day closes. MFFU's own number can be lower.</p>
""")

# ------------------------------------------------------------------ MORE · ACTIVITY
add("more", 1, "River", "One line down the page, each dot a thing that happened, newest on top.", f"""
{hd('ACTIVITY', '222 EVENTS')}
<h1 class="a" style="left:22px;top:60px;margin:0;font-size:44px;font-weight:200;letter-spacing:-.03em">What happened</h1>
<ol class="a river" style="left:24px;right:24px;top:140px">
 <li><i class="gold-dot"></i><div class="k">Coming · Tue Dec 15</div><div>Keep-alive: 3 accounts trade 1 micro if still quiet</div></li>
 <li><i></i><div class="k">Today · 8:30 AM</div><div>CPI news passed · bots stood aside</div></li>
 <li><i class="mint-dot"></i><div class="k">Mon Dec 7 · Claude fixed it</div><div>7-day clock fixed, keep-alive ON</div></li>
 <li><i></i><div class="k">Mon Dec 7 · waiting on you</div><div>ATLAS first payout: $250 now or $500 later?</div></li>
 <li><i class="mint-dot"></i><div class="k">Wed Dec 2 · target hit</div><div>Zlarior 50K long <span class="mint">+$1,014</span></div></li>
 <li><i class="mint-dot"></i><div class="k">Wed Dec 2 · target hit</div><div>ATLAS long <span class="mint">+$676</span></div></li>
 <li><i class="mint-dot"></i><div class="k">Tue Nov 17 · target hit</div><div>ATLAS short <span class="mint">+$1,792</span></div></li>
</ol>
""", sub="activity")

add("more", 2, "Quiet day", "Opens on today only: a calm sentence when nothing happened, the next thing under it.", f"""
{peak(390, 420, 240, 'dark', style='position:absolute;left:0;top:300px')}
{hd('ACTIVITY · TODAY', '9:40 PM ET')}
<div class="big a" style="left:20px;top:96px;font-size:80px;line-height:1">Quiet<br>day.</div>
<p class="a m2" style="left:24px;right:24px;top:282px;margin:0;font-size:17px;line-height:1.5">0 trades · 1 news (CPI 8:30 AM, passed) · nothing broke that Claude didn't fix.</p>
<div class="card a" style="left:24px;right:24px;top:640px;padding:16px 18px;display:flex;justify-content:space-between;align-items:center">
 <div><div class="k gold">Next</div><div style="font-size:17px;margin-top:4px">Keep-alive · Tue 3:30 PM</div></div><span class="m" style="font-size:20px">›</span></div>
<div class="a m" style="left:24px;bottom:28px;font-size:13px">See all 222 events ›</div>
""", sub="activity")

add("more", 3, "Three piles", "Everything sorted into three piles with one big count each.", f"""
{hd('ACTIVITY', '30 DAYS')}
<h1 class="a" style="left:22px;top:60px;margin:0;font-size:40px;font-weight:200;letter-spacing:-.03em">Three piles</h1>
<div class="a" style="left:24px;right:24px;top:140px">
 <div class="pile"><div class="n gold">12</div><div><div style="font-size:19px">Waiting on you</div><div class="m">payout, fees, fast entry, Rapid 50K…</div></div></div>
 <div class="pile"><div class="n">3</div><div><div style="font-size:19px">Coming up</div><div class="m">keep-alive Tue · 7-day deadline Wed</div></div></div>
 <div class="pile"><div class="n mint">4</div><div><div style="font-size:19px">Wins</div><div class="m">+$3,820 sim in 30 days</div></div></div>
 <div class="pile"><div class="n red">1</div><div><div style="font-size:19px">Problem</div><div class="m">price feed stale on the PC</div></div></div>
</div>
{ridge(390, 110, style='position:absolute;left:0;bottom:0')}
""", sub="activity")

tiles = [("Dec 3", "Zlarior 25K #2", -213), ("Dec 3", "Zlarior 50K", -213), ("Dec 2", "Zlarior 50K", 1014), ("Dec 2", "ATLAS", 676),
         ("Dec 2", "Zlarior 25K #2", 338), ("Nov 18", "ATLAS", -113), ("Nov 17", "ATLAS", 1792), ("Nov 16", "Zlarior 50K", -129)]
tl = "".join(
    f'<div class="tile {"w" if v>0 else "l"}"><div class="k" style="font-size:12px">{d}</div><div style="font-size:26px;font-weight:300;margin-top:6px">{"+" if v>0 else "−"}${abs(v):,}</div><div class="m" style="font-size:12px;margin-top:4px">{who}</div></div>'
    for d, who, v in tiles)
add("more", 4, "Trade wall", "The last 8 live trades as tiles: green won, red lost.", f"""
{hd('ACTIVITY · TRADES', 'SIM / EVAL')}
<h1 class="a" style="left:22px;top:60px;margin:0;font-size:40px;font-weight:200;letter-spacing:-.03em">Last 8 trades</h1>
<div class="a" style="left:24px;right:24px;top:132px;display:grid;grid-template-columns:1fr 1fr;gap:10px">{tl}</div>
<p class="a m" style="left:24px;right:24px;bottom:28px;margin:0;font-size:13px;line-height:1.5">MFFU sim / eval accounts: not cash until a payout.</p>
""", sub="activity")

# calendar Nov 15 - Dec 19 (weeks Sun-Sat)
import datetime as _dt
marks = {(11, 16): -1, (11, 17): 1, (11, 18): -1, (12, 2): 1, (12, 3): -1, (12, 7): 0, (12, 10): 0}
cells = []
d0 = _dt.date(2026, 11, 15)
for i in range(35):
    d = d0 + _dt.timedelta(days=i)
    m = marks.get((d.month, d.day))
    cls = {1: "cw", -1: "cl", 0: "cn"}.get(m, "")
    today = " today" if (d.month, d.day) == (12, 10) else ""
    fut = " fut" if d > _dt.date(2026, 12, 10) else ""
    cells.append(f'<div class="cal-d {cls}{today}{fut}">{d.day}</div>')
add("more", 5, "Month dots", "A calendar: a green dot on a winning day, red on a losing day, gray on news or fixes.", f"""
{hd('ACTIVITY · CALENDAR', 'NOV – DEC')}
<h1 class="a" style="left:22px;top:60px;margin:0;font-size:40px;font-weight:200;letter-spacing:-.03em">5 trading days<br>in 4 weeks</h1>
<div class="a cal" style="left:24px;right:24px;top:190px">{''.join(f'<div class="k" style="text-align:center">{w}</div>' for w in 'SMTWTFS')}{''.join(cells)}</div>
<div class="a" style="left:24px;right:24px;top:540px;display:flex;gap:18px;font-size:13px" class="m"><span><i class="dot" style="background:#77db89"></i> won</span><span><i class="dot" style="background:#ff8a7a"></i> lost</span><span><i class="dot" style="background:#8c9199"></i> news / fix</span></div>
<div class="card a" style="left:24px;right:24px;top:600px;padding:16px 18px"><div class="k">Coming</div><div style="font-size:16px;margin-top:6px">Tue 15 keep-alive · Wed 16 7-day deadline</div></div>
""", sub="activity")

# ------------------------------------------------------------------ MORE · BOTS
add("more", 1, "Health lights", "Five lights for the machine. Green is fine; only what's not green has words.", f"""
{hd('BOTS · HEALTH', 'PC 8:30 PM')}
<div class="big a" style="left:20px;top:84px;font-size:64px;line-height:1">2 things<br>to fix.</div>
<ul class="a lights" style="left:24px;right:24px;top:250px">
 <li><i style="background:#77db89"></i><div>Bot server<div class="m">answering</div></div></li>
 <li><i style="background:#77db89"></i><div>NinjaTrader<div class="m">running</div></div></li>
 <li><i style="background:#f1c14b"></i><div>PC report<div class="m">47 min old</div></div></li>
 <li><i style="background:#ff8a7a"></i><div>Price feed stale<div class="m">re-add LE_BarFeed on the MNQ 5-minute chart</div></div></li>
 <li><i style="background:#ff8a7a"></i><div>'Connect on startup' is off<div class="m">NinjaTrader › Connections › Configure › tick it once</div></div></li>
</ul>
{ridge(390, 100, style='position:absolute;left:0;bottom:0')}
""", sub="bots")

add("more", 2, "The climb", "LIT's rules as steps up the mountain; the lit step is where the bot is now.", f"""
{hd('BOTS · ZLARIOR', 'LIT')}
<h1 class="a" style="left:22px;top:60px;margin:0;font-size:40px;font-weight:200;letter-spacing:-.03em;line-height:1.08">How Zlarior<br>takes a trade</h1>
<svg class="a" style="left:0;top:180px" width="390" height="560" viewBox="0 0 390 560" aria-hidden="true">
 <path d="M0 560 L0 470 L70 470 L70 380 L140 380 L140 290 L210 290 L210 200 L280 200 L280 110 L350 110 L350 30 L390 30 L390 560 Z" fill="#17181b" stroke="#2c2f34"/>
 <circle cx="35" cy="470" r="7" fill="#f1c14b"/><circle cx="35" cy="470" r="16" fill="#f1c14b" opacity=".2"/>
 <circle cx="105" cy="380" r="5" fill="#101113" stroke="#8c9199" stroke-width="2"/>
 <circle cx="175" cy="290" r="5" fill="#101113" stroke="#8c9199" stroke-width="2"/>
 <circle cx="245" cy="200" r="5" fill="#101113" stroke="#8c9199" stroke-width="2"/>
 <circle cx="315" cy="110" r="5" fill="#101113" stroke="#8c9199" stroke-width="2"/>
 <path d="M370 30 V2" stroke="#c3c7cd" stroke-width="1.5"/><path d="M370 2 L386 7 L370 13 Z" fill="#f1c14b"/>
</svg>
<div class="a st" style="left:24px;top:600px"><div class="k gold">Now</div>Window opens 2:00 AM</div>
<div class="a st" style="left:84px;top:510px"><div class="k">1</div>Sweep a level</div>
<div class="a st" style="left:154px;top:420px"><div class="k">2</div>Inducement</div>
<div class="a st" style="left:224px;top:330px"><div class="k">3</div>5m shift</div>
<div class="a st" style="left:236px;top:240px;text-align:right;right:24px"><div class="k">4</div>Stop 1 tick past</div>
<div class="a st" style="right:24px;top:150px;text-align:right"></div>
<div class="a m" style="left:24px;right:24px;bottom:28px;font-size:13px;line-height:1.45">Then one target: the VIX band, banked at 8R. One trade a day.</div>
""", sub="bots")

add("more", 3, "Live = backtest?", "One question answered big: is the live bot doing what the backtest says?", f"""
{peak(390, 360, 290, 'dark', glow=False, style='position:absolute;left:0;top:0;opacity:.55')}
{hd('BOTS · EXECUTION', 'OCT 19 – DEC 11')}
<div class="k a" style="left:24px;top:110px">Live vs backtest</div>
<div class="big a mint" style="left:20px;top:136px;font-size:96px">Yes.</div>
<p class="a m2" style="left:24px;right:24px;top:262px;margin:0;font-size:17px;line-height:1.45">2 of 2 trades matched the backtest twin.</p>
<div class="a" style="left:24px;right:24px;top:380px;display:grid;grid-template-columns:1fr 1fr;gap:10px">
 <div class="card" style="padding:16px"><div class="k">Slippage</div><div style="font-size:28px;font-weight:300;margin-top:6px">−$1.50</div></div>
 <div class="card" style="padding:16px"><div class="k">Latency</div><div style="font-size:28px;font-weight:300;margin-top:6px">4 s</div></div>
 <div class="card" style="padding:16px"><div class="k">Extra trades</div><div style="font-size:28px;font-weight:300;margin-top:6px">0</div></div>
 <div class="card" style="padding:16px"><div class="k">Missed</div><div style="font-size:28px;font-weight:300;margin-top:6px">4</div><div class="m" style="font-size:12px;margin-top:4px">2 while PC was on · −$580</div></div>
</div>
<p class="a m" style="left:24px;right:24px;bottom:28px;margin:0;font-size:13px;line-height:1.5">Missed trades would have lost $580, so missing them cost nothing.</p>
""", sub="bots")

add("more", 4, "Six numbers", "The bot's report card: six big numbers, live vs the backtest under each.", f"""
{hd('BOTS · ZLARIOR STATS', '6 LIVE TRADES')}
<h1 class="a" style="left:22px;top:60px;margin:0;font-size:40px;font-weight:200;letter-spacing:-.03em">Report card</h1>
<div class="a six" style="left:24px;right:24px;top:136px">
 <div><div class="k">Trades / week</div><div class="v">0.6</div><div class="m">backtest 2.56</div></div>
 <div><div class="k">Win rate</div><div class="v">33%</div><div class="m">backtest 50%</div></div>
 <div><div class="k">Profit factor</div><div class="v">1.36</div><div class="m">backtest 2.91</div></div>
 <div><div class="k">Per trade</div><div class="v mint">+$60</div><div class="m">net, after costs</div></div>
 <div><div class="k">Avg win / loss</div><div class="v">$676<span class="m" style="font-size:20px"> / $248</span></div><div class="m">2.7 to 1</div></div>
 <div><div class="k">Max drawdown</div><div class="v red">−$566</div><div class="m">backtest −$1,396</div></div>
</div>
<p class="a m" style="left:24px;right:24px;bottom:28px;margin:0;font-size:13px;line-height:1.5">Only 6 live trades: these swing a lot. Backtest = Jul–Oct 2026, costs in.</p>
""", sub="bots")

add("more", 5, "Passed on", "What the bot said no to this week, and why, as one ring.", f"""
{hd('BOTS · WEEK NOV 30 – DEC 4', '')}
<div class="k a" style="left:24px;top:84px">Setups looked at, not taken</div>
<svg class="a" style="left:95px;top:130px" width="200" height="200" viewBox="0 0 42 42" aria-hidden="true">
 <circle cx="21" cy="21" r="15.9" fill="none" stroke="#2a2d31" stroke-width="5"/>
 <circle cx="21" cy="21" r="15.9" fill="none" stroke="#c3c7cd" stroke-width="5" stroke-dasharray="33.3 66.7" stroke-dashoffset="25"/>
 <circle cx="21" cy="21" r="15.9" fill="none" stroke="#8c9199" stroke-width="5" stroke-dasharray="27.8 72.2" stroke-dashoffset="-8.3"/>
 <circle cx="21" cy="21" r="15.9" fill="none" stroke="#5d6168" stroke-width="5" stroke-dasharray="16.7 83.3" stroke-dashoffset="-36.1"/>
 <circle cx="21" cy="21" r="15.9" fill="none" stroke="#f1c14b" stroke-width="5" stroke-dasharray="11.1 88.9" stroke-dashoffset="-52.8"/>
</svg>
<div class="a" style="left:0;right:0;top:190px;text-align:center"><div class="big" style="font-size:52px">18</div><div class="m" style="font-size:13px;margin-top:8px">said no</div></div>
<ul class="a list" style="left:24px;right:24px;top:370px">
 <li><span><i class="dot" style="background:#c3c7cd"></i> No inducement</span><span>6</span></li>
 <li><span><i class="dot" style="background:#8c9199"></i> Push too small</span><span>5</span></li>
 <li><span><i class="dot" style="background:#5d6168"></i> Never filled</span><span>3</span></li>
 <li><span><i class="dot" style="background:#f1c14b"></i> Blocked by a day rule</span><span>2</span></li>
 <li><span class="m">Other</span><span class="m">2</span></li>
</ul>
<p class="a m2" style="left:24px;right:24px;top:660px;margin:0;font-size:15px;line-height:1.5">And it took <b style="color:#eef0f3">2 of 2</b> twin trades on both Zlarior accounts: none missed.</p>
""", sub="bots")

# ------------------------------------------------------------------ MORE · MFFU
lad = "".join(
    f'<div class="acc"><div style="display:flex;justify-content:space-between;align-items:baseline"><span style="font-size:17px">{nm}</span>'
    f'<span class="k" style="font-size:12px">{"SIM FUNDED" if kind=="funded" else "EVAL"}</span></div>'
    f'<div style="display:flex;justify-content:space-between;margin-top:4px;font-size:14px"><span class="m2">{shown}</span><span class="{"gold" if kind=="funded" else ""}">{togo}</span></div>'
    f'<div class="bar" style="margin-top:9px"><i style="width:{max(p,0.01)*100:.0f}%;{"background:#f1c14b" if kind=="funded" else ""}"></i></div></div>'
    for (nm, kind, shown, togo, p, cush) in ACCTS)
add("more", 1, "Fleet", "All five MFFU accounts on one screen, one line each.", f"""
{hd('MFFU', '5 ACCOUNTS')}
<h1 class="a" style="left:22px;top:60px;margin:0;font-size:40px;font-weight:200;letter-spacing:-.03em;line-height:1.08">4 evals,<br>1 funded</h1>
<div class="a" style="left:24px;right:24px;top:180px">{lad}</div>
<p class="a m" style="left:24px;right:24px;bottom:28px;margin:0;font-size:13px">Funded slots 1 of 5 (MFFU limit) · all flat</p>
""", sub="mffu")

add("more", 2, "Payout trail", "ATLAS's road to real money as a trail up the mountain: you are here.", f"""
{hd('MFFU · ATLAS 25K', 'SIM FUNDED')}
<h1 class="a" style="left:22px;top:60px;margin:0;font-size:40px;font-weight:200;letter-spacing:-.03em;line-height:1.08">Road to the<br>first payout</h1>
<svg class="a" style="left:0;top:170px" width="390" height="560" viewBox="0 0 390 560" aria-hidden="true">
 <path d="M0 560 L0 380 L60 300 L140 60 L210 180 L270 130 L390 300 L390 560 Z" fill="#17181b" stroke="#2c2f34"/>
 <path d="M60 520 L200 450 L90 360" fill="none" stroke="#c3c7cd" stroke-width="2"/>
 <path d="M90 360 L230 270 L140 170 L200 90" fill="none" stroke="#6b7078" stroke-width="2" stroke-dasharray="2 6" stroke-linecap="round"/>
 <circle cx="60" cy="520" r="5" fill="#8c9199"/>
 <circle cx="90" cy="360" r="16" fill="rgba(241,193,75,.22)"/><circle cx="90" cy="360" r="7" fill="#f1c14b"/>
 <circle cx="230" cy="270" r="6" fill="#101113" stroke="#c3c7cd" stroke-width="2"/>
 <circle cx="200" cy="90" r="6" fill="#101113" stroke="#c3c7cd" stroke-width="2"/>
</svg>
<div class="a st" style="left:80px;top:676px"><div class="k">Start · $0</div>Funded Nov</div>
<div class="a st" style="left:118px;top:514px"><div class="k gold">You are here</div>$635 profit</div>
<div class="a st" style="left:248px;top:428px"><div class="k">$1,350</div>Ask $250 (min)</div>
<div class="a st" style="left:218px;top:246px"><div class="k">$2,100</div>Ask $1,000 (max)</div>
<p class="a m" style="left:24px;right:24px;bottom:28px;margin:0;font-size:13px">5 sim payouts in all · then the account moves to live.</p>
""", sub="mffu")

add("more", 3, "Clocks", "MFFU's 7-day rule as two countdown rings, plus the plan if it stays quiet.", f"""
{hd('MFFU · 7-DAY RULE', 'KEEP-ALIVE ON')}
<h1 class="a" style="left:22px;top:60px;margin:0;font-size:40px;font-weight:200;letter-spacing:-.03em;line-height:1.08">6 days left.<br><span class="mint">Covered.</span></h1>
<div class="a" style="left:24px;right:24px;top:200px;display:grid;grid-template-columns:1fr 1fr;gap:14px">
 <div class="card" style="padding:18px;text-align:center"><svg width="120" height="120" viewBox="0 0 42 42" aria-hidden="true"><circle cx="21" cy="21" r="15.9" fill="none" stroke="#2a2d31" stroke-width="3"/><circle cx="21" cy="21" r="15.9" fill="none" stroke="#77db89" stroke-width="3" stroke-dasharray="85.7 14.3" stroke-dashoffset="25" stroke-linecap="round"/><text x="21" y="24" text-anchor="middle" fill="#eef0f3" font-size="9" font-weight="300">6 d</text></svg><div style="margin-top:8px;font-size:15px">ATLAS 25K</div><div class="m" style="font-size:12px">last fill Wed Dec 9</div></div>
 <div class="card" style="padding:18px;text-align:center"><svg width="120" height="120" viewBox="0 0 42 42" aria-hidden="true"><circle cx="21" cy="21" r="15.9" fill="none" stroke="#2a2d31" stroke-width="3"/><circle cx="21" cy="21" r="15.9" fill="none" stroke="#77db89" stroke-width="3" stroke-dasharray="85.7 14.3" stroke-dashoffset="25" stroke-linecap="round"/><text x="21" y="24" text-anchor="middle" fill="#eef0f3" font-size="9" font-weight="300">6 d</text></svg><div style="margin-top:8px;font-size:15px">Rapid EOD 25K</div><div class="m" style="font-size:12px">last fill Wed Dec 9</div></div>
</div>
<ul class="a list" style="left:24px;right:24px;top:470px">
 <li><span>MFFU's last day</span><span>Wed Dec 16</span></li>
 <li><span class="gold">Keep-alive: 1 micro if quiet</span><span>Tue 3:30 PM</span></li>
 <li><span class="m">You do nothing</span><span class="m">automatic</span></li>
</ul>
{ridge(390, 110, style='position:absolute;left:0;bottom:0')}
""", sub="mffu")

add("more", 4, "Together", "When one signal hits several accounts at once: the risk nobody sees on one card.", f"""
{hd('MFFU · SHARED SIGNALS', '2 OF 7')}
<h1 class="a" style="left:22px;top:60px;margin:0;font-size:40px;font-weight:200;letter-spacing:-.03em;line-height:1.08">One signal,<br>four accounts</h1>
<div class="card a" style="left:24px;right:24px;top:190px;padding:20px">
 <div class="k">Best · Wed Dec 2</div><div class="big mint" style="font-size:56px;margin-top:6px">+$2,367</div>
 <div class="m2" style="font-size:14px;margin-top:6px">ATLAS 25K · Rapid EOD 25K · Zlarior 25K #2 · Zlarior 50K</div>
 <div style="display:flex;gap:6px;margin-top:14px"><i class="chip w"></i><i class="chip w"></i><i class="chip w"></i><i class="chip w"></i><i class="chip"></i></div></div>
<div class="card a" style="left:24px;right:24px;top:430px;padding:20px">
 <div class="k">Worst · Thu Dec 3</div><div class="big red" style="font-size:56px;margin-top:6px">−$426</div>
 <div class="m2" style="font-size:14px;margin-top:6px">Zlarior 25K #2 · Zlarior 50K</div>
 <div style="display:flex;gap:6px;margin-top:14px"><i class="chip l"></i><i class="chip l"></i><i class="chip"></i><i class="chip"></i><i class="chip"></i></div></div>
<p class="a m2" style="left:24px;right:24px;top:676px;margin:0;font-size:15px;line-height:1.5">A bad day hits them together. Right now: <b style="color:#eef0f3">0 of 5</b> in a trade.</p>
""", sub="mffu")

add("more", 5, "What it cost", "The eval fees on one screen, waiting for your yes, against what the accounts hold.", f"""
{peak(390, 300, 200, 'dark', style='position:absolute;left:0;top:0;opacity:.6')}
{hd('MFFU · FEES', 'SINCE OCT 18')}
<div class="k a" style="left:24px;top:200px">Eval fees · waiting for your yes</div>
<div class="big a" style="left:20px;top:226px;font-size:84px">$300.40</div>
<ul class="a list" style="left:24px;right:24px;top:350px">
 <li><span>ATLAS Builder 25K · Oct 26</span><span>$43</span></li>
 <li><span>Zlarior 25K #2 · Nov 18</span><span>$63</span></li>
 <li><span>Rapid EOD 25K · Nov 19</span><span>$97.20</span></li>
 <li><span>Rapid EOD 25K #2 · Dec 3</span><span>$97.20</span></li>
</ul>
<p class="a m2" style="left:24px;right:24px;top:590px;margin:0;font-size:15px;line-height:1.5">Against it: <span class="mint">+$2,802</span> open sim profit. One $250 payout pays back most of it.</p>
<div class="a" style="left:24px;right:24px;top:690px;display:grid;grid-template-columns:1fr 1fr;gap:10px"><a class="btn">Yes, these</a><a class="gh">Fix a line</a></div>
""", sub="mffu")

# ------------------------------------------------------------------ MORE · MONEY
add("more", 1, "Honest zero", "Real money only, said plainly. The first real dollar and how far it is.", f"""
{peak(390, 400, 195, 'dark', style='position:absolute;left:0;top:380px')}
{hd('MONEY · REAL', 'DECEMBER')}
<div class="k a" style="left:24px;top:96px">In your bank from trading</div>
<div class="big a" style="left:18px;top:130px;font-size:140px">$0</div>
<p class="a m2" style="left:24px;right:24px;top:290px;margin:0;font-size:17px;line-height:1.5">No payout yet. The first one is ATLAS's <span class="gold">$250</span>, <b style="color:#eef0f3">$715 of sim profit away.</b></p>
<div class="a m" style="left:24px;right:24px;bottom:28px;font-size:13px;display:flex;justify-content:space-between"><span>Sim profit is not counted here</span><span>Add income ›</span></div>
""", sub="money")

add("more", 2, "Sim vs real", "Two columns: the practice money on the left in gray, real money on the right in gold.", f"""
{hd('MONEY', 'ALL TIME')}
<h1 class="a" style="left:22px;top:60px;margin:0;font-size:40px;font-weight:200;letter-spacing:-.03em;line-height:1.08">Two kinds<br>of money</h1>
<div class="a" style="left:24px;right:24px;top:200px;height:440px;display:grid;grid-template-columns:1fr 1fr;gap:12px;align-items:end">
 <div><div style="height:300px;border-radius:14px;background:repeating-linear-gradient(135deg,#1b1d21 0 8px,#17181b 8px 16px);border:1px solid #2c2f34"></div><div class="k" style="margin-top:12px">Sim · not cash</div><div style="font-size:30px;font-weight:300;margin-top:4px">+$2,802</div></div>
 <div><div style="height:4px;border-radius:2px;background:#f1c14b"></div><div class="k gold" style="margin-top:12px">Real · in bank</div><div class="gold" style="font-size:30px;font-weight:300;margin-top:4px">$0</div></div>
</div>
<p class="a m2" style="left:24px;right:24px;top:690px;margin:0;font-size:15px;line-height:1.5">Sim turns real only through a payout. Next: ATLAS $250 at $1,350.</p>
""", sub="money")

add("more", 3, "First $1,250", "The two payouts that turn ATLAS into real money, as two steps.", f"""
{hd('MONEY · PAYOUT PLAN', 'ATLAS 25K')}
<h1 class="a" style="left:22px;top:60px;margin:0;font-size:40px;font-weight:200;letter-spacing:-.03em;line-height:1.08">The first<br><span class="gold">$1,250</span></h1>
<svg class="a" style="left:0;top:230px" width="390" height="360" viewBox="0 0 390 360" aria-hidden="true">
 <path d="M24 320 H140 V200 H260 V80 H366" fill="none" stroke="#3a3e44" stroke-width="2"/>
 <path d="M24 320 H72" stroke="#f1c14b" stroke-width="3"/>
 <circle cx="72" cy="320" r="7" fill="#f1c14b"/>
</svg>
<div class="a st" style="left:24px;top:570px"><div class="k gold">Now</div>$635 sim</div>
<div class="a st" style="left:150px;top:446px"><div class="k">At $1,350</div><span style="font-size:22px">+$250</span><div class="m">MFFU's minimum</div></div>
<div class="a st" style="left:268px;top:326px"><div class="k">At $2,100</div><span style="font-size:22px">+$1,000</span><div class="m">the 25K max</div></div>
<p class="a m" style="left:24px;right:24px;bottom:28px;margin:0;font-size:13px">Owner rule: first at the minimum, then the max · 5 sim payouts.</p>
""", sub="money")

mon = "".join(f'<div style="display:flex;flex-direction:column;align-items:center;gap:6px"><div style="width:16px;height:{h}px;border-radius:4px;background:{c}"></div><span class="m" style="font-size:12px">{m}</span></div>'
              for m, h, c in [("J", 3, "#2a2d31"), ("F", 3, "#2a2d31"), ("M", 3, "#2a2d31"), ("A", 3, "#2a2d31"), ("M", 3, "#2a2d31"), ("J", 3, "#2a2d31"),
                              ("J", 3, "#2a2d31"), ("A", 3, "#2a2d31"), ("S", 3, "#2a2d31"), ("O", 3, "#2a2d31"), ("N", 3, "#2a2d31"), ("D", 3, "#f1c14b")])
add("more", 4, "Year so far", "Twelve months of real cash in and out; empty bars stay honest until money arrives.", f"""
{hd('MONEY · 2026', 'CASH ONLY')}
<div class="k a" style="left:24px;top:96px">Net cash flow · 2026</div>
<div class="big a" style="left:20px;top:122px;font-size:96px">$0</div>
<p class="a m2" style="left:24px;right:24px;top:236px;margin:0;font-size:16px;line-height:1.5">Nothing recorded yet. The money file didn't load on this phone.</p>
<div class="a" style="left:24px;right:24px;top:330px;height:220px;display:flex;justify-content:space-between;align-items:flex-end;border-bottom:1px solid #2a2d31;padding-bottom:10px">{mon}</div>
<div class="a" style="left:24px;right:24px;top:600px;display:grid;grid-template-columns:1fr 1fr;gap:10px">
 <div class="card" style="padding:16px"><div class="k">Payouts</div><div style="font-size:24px;font-weight:300;margin-top:6px">$0</div></div>
 <div class="card" style="padding:16px"><div class="k">Mercury</div><div style="font-size:24px;font-weight:300;margin-top:6px">$0</div></div>
</div>
<div class="a m" style="left:24px;bottom:28px;font-size:13px">+ Add income you received</div>
""", sub="money")

add("more", 5, "What if", "Backtest money next to real money: what LIT made on paper, clearly labelled not money.", f"""
{peak(390, 340, 120, 'dark', glow=False, style='position:absolute;left:0;top:0;opacity:.5')}
{hd('MONEY · ESTIMATE', 'NOT COUNTED')}
<div class="k a" style="left:24px;top:110px">LIT backtest · Jul–Oct 2026</div>
<div class="big a" style="left:20px;top:136px;font-size:76px">$2,670<span class="m" style="font-size:26px;letter-spacing:0"> /mo</span></div>
<p class="a m2" style="left:24px;right:24px;top:236px;margin:0;font-size:16px;line-height:1.5">On paper, costs in, the checking half. 2.56 trades a week, PF 2.91.</p>
<ul class="a list" style="left:24px;right:24px;top:360px">
 <li><span>Backtest Jan–Jun (picked on)</span><span>$5,562 /mo</span></li>
 <li><span>Backtest Jul–Oct (checked on)</span><span>$2,670 /mo</span></li>
 <li><span>Live Zlarior, December (sim)</span><span class="mint">+$927</span></li>
 <li><span class="gold">Real money so far</span><span class="gold">$0</span></li>
</ul>
<p class="a m" style="left:24px;right:24px;top:640px;margin:0;font-size:13px;line-height:1.5">Estimates are never added to a real total.</p>
""", sub="money")
