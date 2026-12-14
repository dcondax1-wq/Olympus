"""24 more takes in OLYMPUS NIGHT (black, #16131e cards, violet outlines + glow, gold accents, mint) for the More pages that had no preview:
Payouts, PC health, Needs you (the Decide cards) and the More menu itself. Every number comes from files already in the repo:
the Dec 10 PC report numbers used by designs.py, docs/ACCOUNT_RULES.md (payout rules, 80% split, 5 sim payouts) and
tools/web_public/business/decisions.json (the open Decide cards). MFFU sim-funded accounts start at $0 (ATLAS shows its profit: $635)."""
D = []


def add(sub, num, name, line, html):
    D.append(dict(tab="more", sub=sub, n=num, name=name, line=line, html=html))


def S(inner):
    return f'<div class="s n"><div class="aur"></div>{inner}</div>'


def hd(l, r=""):
    return f'<header class="hd"><span>{l}</span><span>{r}</span></header>'


def ring(pct, size=120, col="#f1c14b", w=3, txt="", sub=""):
    da = f"{pct*100:.1f} {100-pct*100:.1f}"
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 42 42" aria-hidden="true"><circle cx="21" cy="21" r="15.9" fill="none" stroke="#2a1f3d" stroke-width="{w}"/>'
            f'<circle cx="21" cy="21" r="15.9" fill="none" stroke="{col}" stroke-width="{w}" stroke-dasharray="{da}" stroke-dashoffset="25" stroke-linecap="round"/>'
            f'<text x="21" y="{23 if not sub else 21}" text-anchor="middle" fill="#f2eefa" font-size="8" font-weight="300">{txt}</text>'
            + (f'<text x="21" y="27" text-anchor="middle" fill="#9d93b3" font-size="3.6">{sub}</text>' if sub else "") + '</svg>')


H1 = 'margin:0;font-size:40px;font-weight:200;letter-spacing:-.03em;line-height:1.08'
IC = {  # the same line icons more.html uses
    "jarvis": '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="3.5"/>',
    "lab": '<path d="M9.5 3.5h5M10.5 3.5v6L5 18.5a1.5 1.5 0 0 0 1.3 2.2h11.4a1.5 1.5 0 0 0 1.3-2.2l-5.5-9v-6"/><path d="M7.5 15h9"/>',
    "flow": '<path d="M4 7h11M4 12h16M4 17h8"/>',
    "journal": '<path d="M5 4.5h10.5a3 3 0 0 1 3 3v12H8a3 3 0 0 1-3-3z"/><path d="M5 16.5a3 3 0 0 1 3-3h10.5M9 8.5h5"/>',
    "money": '<circle cx="12" cy="12" r="8.5"/><path d="M14.8 9.2c-.5-.9-1.5-1.4-2.8-1.4-1.6 0-2.8.8-2.8 2.1 0 3 5.8 1.5 5.8 4.3 0 1.3-1.2 2.1-2.9 2.1-1.4 0-2.5-.6-3-1.6M12 6v1.8M12 16.3V18"/>',
    "kalshi": '<path d="M4 18 9 11l4 4 7-9"/>',
    "bell": '<path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 1.5h-15z"/><path d="M10 20.5a2 2 0 0 0 4 0"/>',
    "gear": '<circle cx="12" cy="12" r="3"/><path d="M12 3.5v2.2M12 18.3v2.2M3.5 12h2.2M18.3 12h2.2M6 6l1.6 1.6M16.4 16.4 18 18M6 18l1.6-1.6M16.4 7.6 18 6"/>',
}


def ic(k, size=26, col="currentColor"):
    return f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{col}" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{IC[k]}</svg>'


# ============================================================== MORE MENU (the page behind the More tab: JARVIS + tools + settings)
TOOLS = [("jarvis", "Full JARVIS", "Voice and the 3D core"), ("lab", "Research lab", "Oracle, backtests"), ("flow", "Order flow", "The book and the tape"),
         ("journal", "Trade journal", "Every trade, with the chart"), ("money", "Money & taxes", "Payouts, costs, receipts"), ("kalshi", "Kalshi", "The Kalshi bot")]

add("menu", 1, "Ask first", "JARVIS's glowing core and the ask box on top; the six tools as two-line tiles below.", S(f"""
{hd('MORE', 'JARVIS')}
<div class="a" style="left:95px;top:62px;width:200px;height:200px;border-radius:50%;background:radial-gradient(circle at 38% 32%,#d9b8ff 0,#9d59ee 28%,#3e255e 62%,#16131e 100%);box-shadow:0 0 70px rgba(157,89,238,.55),0 0 0 1px #4d2e76,inset 0 -20px 40px rgba(0,0,0,.5)"></div>
<div class="a" style="left:0;right:0;top:282px;text-align:center"><div style="font-size:30px;font-weight:300">Ask anything</div><div class="m" style="font-size:14px;margin-top:4px">I answer from your live PC report.</div></div>
<div class="card hi a" style="left:24px;right:24px;top:352px;height:52px;border-radius:26px;display:flex;align-items:center;justify-content:space-between;padding:0 8px 0 20px"><span class="m" style="font-size:16px">Ask anything…</span><span style="width:38px;height:38px;border-radius:50%;background:#f1c14b;display:flex;align-items:center;justify-content:center;color:#141414">{ic('jarvis',20)}</span></div>
<div class="a" style="left:24px;right:24px;top:424px;display:flex;gap:8px;flex-wrap:wrap"><span class="pill">Any trades today?</span><span class="pill">How close is ATLAS to payout?</span></div>
<div class="a" style="left:24px;right:24px;top:520px;display:grid;grid-template-columns:1fr 1fr;gap:10px">
{''.join(f'<div class="card" style="padding:14px"><div class="gold">{ic(k,22)}</div><div style="font-size:15px;margin-top:8px">{a}</div><div class="m" style="font-size:12px;margin-top:2px">{b}</div></div>' for k,a,b in TOOLS[1:5])}
</div>
"""))

add("menu", 2, "Door grid", "Eight doors as tilted glass tiles: tools and settings, one icon and one word each.", S(f"""
{hd('MORE', 'ALL DOORS')}
<h1 class="a" style="left:22px;top:60px;{H1}">Where to?</h1>
<div class="a" style="left:24px;right:24px;top:150px;display:grid;grid-template-columns:1fr 1fr;gap:16px;perspective:900px">
{''.join(f'<div class="card" style="height:132px;padding:16px;display:flex;flex-direction:column;justify-content:space-between;transform:rotateX(8deg) rotateY({-6 if i%2==0 else 6}deg);box-shadow:0 18px 30px rgba(157,89,238,.22),0 0 0 1px #4d2e76 inset"><span class="gold">{ic(k,32)}</span><span style="font-size:17px">{w}</span></div>' for i,(k,w) in enumerate([("jarvis","JARVIS"),("lab","Research"),("flow","Order flow"),("journal","Journal"),("money","Money"),("kalshi","Kalshi"),("bell","Alerts"),("gear","Settings")]))}
</div>
"""))

add("menu", 3, "Plain list", "No pictures: seven big plain rows with one line each, the way you would say it.", S(f"""
{hd('MORE', '')}
<h1 class="a" style="left:22px;top:60px;{H1}">Everything<br>else</h1>
<ul class="a list" style="left:24px;right:24px;top:180px">
 <li style="padding:15px 0"><span><div style="font-size:19px">JARVIS</div><div class="m" style="font-size:13px;margin-top:2px">Talk to it, ask it</div></span><span class="gold">›</span></li>
 <li style="padding:15px 0"><span><div style="font-size:19px">Money &amp; taxes</div><div class="m" style="font-size:13px;margin-top:2px">Payouts, costs, receipts</div></span><span class="gold">›</span></li>
 <li style="padding:15px 0"><span><div style="font-size:19px">Trade journal</div><div class="m" style="font-size:13px;margin-top:2px">Every trade, with the chart</div></span><span class="gold">›</span></li>
 <li style="padding:15px 0"><span><div style="font-size:19px">Order flow</div><div class="m" style="font-size:13px;margin-top:2px">The book and the tape</div></span><span class="gold">›</span></li>
 <li style="padding:15px 0"><span><div style="font-size:19px">Research lab</div><div class="m" style="font-size:13px;margin-top:2px">Oracle, backtests</div></span><span class="gold">›</span></li>
 <li style="padding:15px 0"><span><div style="font-size:19px">Kalshi</div><div class="m" style="font-size:13px;margin-top:2px">The Kalshi bot</div></span><span class="gold">›</span></li>
 <li style="padding:15px 0"><span><div style="font-size:19px">Settings</div><div class="m" style="font-size:13px;margin-top:2px">Names, alerts, the PC link</div></span><span class="gold">›</span></li>
</ul>
"""))

add("menu", 4, "Quick questions", "Four plain questions as big buttons at thumb height: tap one, JARVIS answers.", S(f"""
{hd('MORE', 'ASK')}
<h1 class="a" style="left:22px;top:60px;{H1}">What do you<br>want to know?</h1>
<div class="a" style="left:24px;right:24px;top:230px;display:flex;flex-direction:column;gap:12px">
 <div class="card hi" style="padding:20px;font-size:20px;font-weight:300">How is the money?<div class="m" style="font-size:13px;margin-top:4px">$2,802 sim profit, $0 cash</div></div>
 <div class="card" style="padding:20px;font-size:20px;font-weight:300">Any trades today?<div class="m" style="font-size:13px;margin-top:4px">All flat, bots wake 2:00 AM</div></div>
 <div class="card" style="padding:20px;font-size:20px;font-weight:300">How close is ATLAS to payout?<div class="m" style="font-size:13px;margin-top:4px">$715 to go</div></div>
 <div class="card" style="padding:20px;font-size:20px;font-weight:300">Is the PC OK?<div class="m" style="font-size:13px;margin-top:4px">Reported 8:30 PM</div></div>
</div>
<div class="a card" style="left:24px;right:24px;bottom:28px;height:52px;border-radius:26px;display:flex;align-items:center;padding:0 20px"><span class="m" style="font-size:16px">…or type your own</span></div>
"""))

add("menu", 5, "Orbit", "Your tools as moons around the JARVIS core: the closest is the one you open most.", S(f"""
{hd('MORE', 'TOOLS')}
<svg class="a" style="left:0;top:90px" width="390" height="520" viewBox="0 0 390 520" aria-hidden="true">
 <ellipse cx="195" cy="260" rx="170" ry="100" fill="none" stroke="#3e255e"/><ellipse cx="195" cy="260" rx="115" ry="64" fill="none" stroke="#4d2e76"/>
 <circle cx="195" cy="260" r="42" fill="#3e255e"/><circle cx="195" cy="260" r="42" fill="none" stroke="#9d59ee" stroke-width="2"/>
 <circle cx="195" cy="260" r="12" fill="#f1c14b"/>
 <circle cx="80" cy="260" r="20" fill="#16131e" stroke="#f1c14b"/><circle cx="310" cy="260" r="20" fill="#16131e" stroke="#f1c14b"/>
 <circle cx="195" cy="160" r="18" fill="#16131e" stroke="#9d59ee"/><circle cx="195" cy="360" r="18" fill="#16131e" stroke="#9d59ee"/>
 <circle cx="345" cy="190" r="15" fill="#16131e" stroke="#3e255e"/><circle cx="45" cy="330" r="15" fill="#16131e" stroke="#3e255e"/>
</svg>
<div class="a st" style="left:35px;width:90px;top:382px;text-align:center"><div class="k gold">Money</div>&amp; taxes</div>
<div class="a st" style="left:265px;width:90px;top:382px;text-align:center"><div class="k gold">Journal</div>every trade</div>
<div class="a st" style="left:150px;width:90px;top:204px;text-align:center"><div class="k">Order flow</div></div>
<div class="a st" style="left:150px;width:90px;top:478px;text-align:center"><div class="k">Research</div></div>
<div class="a st" style="left:300px;width:90px;top:300px;text-align:center"><div class="k">Kalshi</div></div>
<div class="a st" style="left:0;width:90px;top:446px;text-align:center"><div class="k">Alerts</div></div>
<div class="a" style="left:0;right:0;top:620px;text-align:center"><div style="font-size:26px;font-weight:300">JARVIS</div><div class="m" style="font-size:13px;margin-top:4px">tap the core to talk</div></div>
<div class="a m" style="left:24px;right:24px;bottom:28px;font-size:13px;display:flex;justify-content:space-between"><span>Alerts · On</span><span>All settings ›</span></div>
"""))


def tog(on=True):
    return (f'<span style="width:44px;height:26px;border-radius:13px;background:{"#f1c14b" if on else "#2a1f3d"};position:relative;display:inline-block">'
            f'<i style="position:absolute;top:3px;{"right" if on else "left"}:3px;width:20px;height:20px;border-radius:50%;background:{"#141414" if on else "#9d93b3"}"></i></span>')


add("menu", 6, "Settings sheet", "The settings that live on this page as one glass sheet: names, alerts, the PC link.", S(f"""
{hd('MORE', 'SETTINGS')}
<h1 class="a" style="left:22px;top:60px;{H1}">Yours</h1>
<div class="card hi a" style="left:24px;right:24px;top:140px;padding:6px 20px">
 <ul class="list">
  <li style="padding:18px 0;align-items:center"><span><div class="k">Your name</div><div style="margin-top:4px">For the greeting</div></span><span class="m">Not set</span></li>
  <li style="padding:18px 0;align-items:center"><span><div class="k">NQ bot</div><div style="margin-top:4px">Shown everywhere</div></span><span class="gold">Zlarior</span></li>
  <li style="padding:18px 0;align-items:center"><span><div class="k">Agency</div><div style="margin-top:4px">Until you pick one</div></span><span class="gold">Mercury</span></li>
  <li style="padding:18px 0;align-items:center"><span><div class="k">Trade alerts</div><div style="margin-top:4px">Telegram + the app</div></span>{tog(True)}</li>
 </ul></div>
<div class="a" style="left:24px;right:24px;top:560px"><div class="btn">All settings</div></div>
<p class="a m" style="left:24px;right:24px;top:640px;margin:0;font-size:13px;line-height:1.5">Names stay on this phone only. Nothing here changes a live bot.</p>
"""))

# ============================================================== PAYOUTS
add("payouts", 1, "Thermometer", "ATLAS's profit as a glowing tube: you are at $635, the first ask opens at $1,350, the max at $2,100.", S(f"""
{hd('PAYOUTS · ATLAS 25K', 'SIM FUNDED')}
<div class="k a" style="left:24px;top:84px">To the first payout</div>
<div class="big a gold glow" style="left:20px;top:108px;font-size:84px">$715</div>
<div class="m2 a" style="left:24px;top:206px;font-size:16px">profit now $635 · need $1,350</div>
<div class="a" style="left:60px;top:260px;width:40px;height:470px;border-radius:20px;background:#16131e;border:1px solid #4d2e76;box-shadow:0 0 30px rgba(157,89,238,.35),inset 0 0 12px #000;overflow:hidden">
 <div style="position:absolute;left:5px;right:5px;bottom:5px;height:{635/2100*100:.0f}%;border-radius:15px;background:linear-gradient(0deg,#9d59ee,#f1c14b);box-shadow:0 0 18px #f1c14b"></div></div>
<div class="a" style="left:116px;top:{260+470-470*1350/2100:.0f}px;right:24px;border-top:1px dashed #77db89"><div class="mint" style="margin-top:6px;font-size:18px">$1,350 · ask $250</div><div class="m" style="font-size:13px">the first, at MFFU's minimum</div></div>
<div class="a" style="left:116px;top:262px;right:24px;border-top:1px dashed #f1c14b"><div class="gold" style="margin-top:6px;font-size:18px">$2,100 · ask $1,000</div><div class="m" style="font-size:13px">the most one request can be</div></div>
<div class="a" style="left:116px;top:{260+470-470*635/2100-12:.0f}px;font-size:16px"><span class="gold">●</span> you are here · $635</div>
"""))


def coin(label, on, big=False):
    s = 74
    bg = "radial-gradient(circle at 35% 30%,#fff1c2,#f1c14b 45%,#8a6a14)" if on else "#16131e"
    bd = "none" if on else "1px dashed #4d2e76"
    sh = "0 0 28px rgba(241,193,75,.55),inset 0 -6px 10px rgba(0,0,0,.35)" if on else "none"
    col = "#141414" if on else "#9d93b3"
    return f'<div style="width:{s}px;height:{s}px;border-radius:50%;background:{bg};border:{bd};box-shadow:{sh};display:flex;align-items:center;justify-content:center;color:{col};font-weight:500;font-size:15px;margin:0 auto">{label}</div>'


add("payouts", 2, "Five coins", "The five sim payouts MFFU allows, as five coins: the first one lights up at $250.", S(f"""
{hd('PAYOUTS', '5 SIM PAYOUTS')}
<h1 class="a" style="left:22px;top:60px;{H1}">5 payouts,<br>then live.</h1>
<div class="a" style="left:24px;right:24px;top:200px;display:grid;grid-template-columns:repeat(3,1fr);gap:22px 8px">
 <div>{coin('$250', True)}<div class="m" style="text-align:center;font-size:12px;margin-top:8px">1st · at $1,350</div></div>
 <div>{coin('up to $1,000', False)}<div class="m" style="text-align:center;font-size:12px;margin-top:8px">2nd</div></div>
 <div>{coin('up to $1,000', False)}<div class="m" style="text-align:center;font-size:12px;margin-top:8px">3rd</div></div>
 <div style="grid-column:1/3;display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:0 0 0 0"><div>{coin('up to $1,000', False)}<div class="m" style="text-align:center;font-size:12px;margin-top:8px">4th</div></div><div>{coin('up to $1,000', False)}<div class="m" style="text-align:center;font-size:12px;margin-top:8px">5th</div></div></div>
 <div>{coin('LIVE', False)}<div class="m" style="text-align:center;font-size:12px;margin-top:8px">then</div></div>
</div>
<div class="card a" style="left:24px;right:24px;top:560px;padding:18px 20px"><div class="k">Most it can pay in all 5</div><div style="font-size:34px;font-weight:200;margin-top:6px" class="gold">$4,250</div><div class="m" style="font-size:13px;margin-top:4px">$250 + 4 × $1,000, before MFFU's 20%. Other sim accounts go dormant at live.</div></div>
"""))

add("payouts", 3, "What lands", "Ask $250, get $200: the 80% split drawn as a pipe from request to your bank.", S(f"""
{hd('PAYOUTS · THE FIRST ONE', '80% TO YOU')}
<div class="k a" style="left:24px;top:84px">You ask MFFU</div>
<div class="big a" style="left:20px;top:108px;font-size:64px">$250</div>
<div class="a" style="left:24px;right:24px;top:210px;height:28px;border-radius:14px;overflow:hidden;display:flex;box-shadow:0 0 24px rgba(157,89,238,.4)"><i style="flex:80;background:linear-gradient(90deg,#f1c14b,#77db89)"></i><i style="flex:20;background:#3e255e"></i></div><div class="a m" style="left:24px;top:248px;font-size:13px">80% to you</div><div class="a m" style="right:24px;top:248px;font-size:13px">20% MFFU</div>
<div class="a" style="left:24px;right:24px;top:322px;display:grid;grid-template-columns:1fr 1fr;gap:12px">
 <div class="card" style="padding:16px"><div class="k">MFFU keeps</div><div style="font-size:30px;font-weight:300;margin-top:6px;color:#c9c0dc">$50</div></div>
 <div class="card hi" style="padding:16px"><div class="k gold">To your bank</div><div class="mint" style="font-size:30px;font-weight:300;margin-top:6px">$200</div></div></div>
<div class="a m2" style="left:24px;right:24px;top:450px;font-size:15px;line-height:1.5">The max ask, <b style="color:#f2eefa">$1,000</b>, lands <b class="mint">$800</b>.</div>
<ul class="a list" style="left:24px;right:24px;top:530px"><li><span class="m2">Profit needed first</span><span>$1,350</span></li><li><span class="m2">Wait after first trade</span><span>48 hours</span></li><li><span class="m2">Traded days in the cycle</span><span>2+</span></li><li><span class="m2">Best day at most</span><span>50% of profit</span></li></ul>
"""))

add("payouts", 4, "Checklist", "What MFFU needs before the first ask, one line each. Today's money is the only red.", S(f"""
{hd('PAYOUTS · ATLAS 25K', 'FIRST ASK')}
<h1 class="a" style="left:22px;top:60px;{H1}">Not yet.<br><span class="gold">One thing left.</span></h1>
<ol class="a steps" style="left:24px;right:24px;top:200px">
 <li><b style="border-color:#ff8a7a;color:#ff8a7a">1</b><div><div>Profit of $1,350</div><div class="m">you have $635 · $715 to go</div></div><span class="red">open</span></li>
 <li><b>2</b><div><div>48 hours since the first funded trade</div><div class="m">funded since Nov 17</div></div><span class="mint">done</span></li>
 <li><b>3</b><div><div>2 or more traded days</div><div class="m">the bot checks the day you ask</div></div><span class="m">auto</span></li>
 <li><b>4</b><div><div>Best day no more than 50%</div><div class="m">trade more days if not (never a breach)</div></div><span class="m">auto</span></li>
 <li><b>5</b><div><div>Keep the $1,100 buffer in</div><div class="m">the $1,350 includes it</div></div><span class="m">auto</span></li>
</ol>
<div class="a" style="left:24px;right:24px;bottom:28px"><div class="gh">Tell me when it opens</div></div>
"""))

lanes = [("ATLAS 25K", "funded", 635 / 1350, "$715 to the $250 ask", True),
         ("Zlarior 50K", "eval", 1565 / 3000, "$1,435 to pass first", False),
         ("Zlarior 25K #2", "eval", 454 / 1500, "$1,046 to pass first", False),
         ("Rapid EOD 25K", "eval", 256 / 1500, "$1,244 to pass first", False),
         ("Rapid EOD 25K #2", "eval", 0.02, "$1,608 to pass first", False)]
lh = "".join(
    f'<div style="margin-bottom:24px"><div style="display:flex;justify-content:space-between;font-size:15px"><span>{nm}</span><span class="{"gold" if hi else "m"}" style="font-size:13px">{t}</span></div>'
    f'<div style="position:relative;height:18px;margin-top:8px;border-radius:9px;background:#16131e;border:1px solid #3e255e"><i style="position:absolute;left:0;top:0;bottom:0;width:{max(p,.03)*100:.0f}%;border-radius:9px;background:{"linear-gradient(90deg,#9d59ee,#f1c14b)" if hi else "#4d2e76"};box-shadow:{"0 0 14px rgba(241,193,75,.5)" if hi else "none"}"></i>'
    f'<i style="position:absolute;right:6px;top:3px;width:10px;height:10px;border-radius:50%;background:{"#f1c14b" if hi else "#3e255e"}"></i></div></div>'
    for nm, kind, p, t, hi in lanes)
add("payouts", 5, "Race", "Five lanes to the first payout line: ATLAS is out front, the evals must pass before they can ask.", S(f"""
{hd('PAYOUTS', 'WHO IS NEXT')}
<h1 class="a" style="left:22px;top:60px;{H1}">ATLAS is<br><span class="gold">first in line.</span></h1>
<div class="a" style="left:24px;right:24px;top:200px">{lh}</div>
<p class="a m" style="left:24px;right:24px;bottom:28px;margin:0;font-size:13px;line-height:1.5">Evals are practice money until they pass and are funded. Funded Builder 50K asks $500 first.</p>
"""))

add("payouts", 6, "Ask card", "One payout request as a glass card you could tap: amount, what lands, and why now or later.", S(f"""
{hd('PAYOUTS', 'WHEN IT OPENS')}
<div class="card hi a" style="left:24px;right:24px;top:96px;padding:24px 22px;transform:perspective(900px) rotateX(5deg);box-shadow:0 30px 50px rgba(157,89,238,.28)">
 <div class="k gold">Payout request · ATLAS 25K</div>
 <div class="big" style="font-size:72px;margin-top:12px">$250</div>
 <div class="m2" style="font-size:15px;margin-top:8px">lands as <b class="mint">$200</b> after MFFU's 20%</div>
 <div class="bar" style="margin-top:20px;height:6px"><i style="width:47%"></i></div>
 <div style="display:flex;justify-content:space-between;margin-top:8px;font-size:13px" class="m"><span>$635 profit</span><span>$1,350</span></div>
</div>
<div class="a" style="left:24px;right:24px;top:480px;display:grid;grid-template-columns:1fr 1fr;gap:10px"><div class="btn" style="opacity:.45">Ask now</div><div class="gh">Wait for $1,600</div></div>
<p class="a m2" style="left:24px;right:24px;top:570px;margin:0;font-size:15px;line-height:1.5">Your pick (Nov 23): take the small first payout so you can buy another account sooner. Waiting for $1,600 pays a bit more but the cash comes 2-3 days later.</p>
"""))

# ============================================================== PC HEALTH (sample report: Dec 10, 8:34 PM ET)
CHECKS = [("PC report", "reported 4 min ago", "mint"), ("NinjaTrader", "linked, bars arriving", "mint"),
          ("Price bars", "50 to 80 s after each 5-min close (normal)", "mint"), ("7-day rule", "last fill Wed Dec 9 · 6 days left", "mint"),
          ("Cloud watch", "checks every 30 min, pings you if quiet", "mint")]
HH = hd('PC · THU DEC 10', '8:34 PM ET')

add("pc", 1, "Heartbeat", "A pulse line and one sentence: the PC is alive and told us 4 minutes ago.", S(f"""
{HH}
<div class="k a" style="left:24px;top:84px">Your PC</div>
<h1 class="a mint glow" style="left:22px;top:110px;margin:0;font-size:84px;font-weight:200;letter-spacing:-.04em;line-height:1">Alive.</h1>
<div class="m2 a" style="left:24px;top:214px;font-size:17px">Reported 4 minutes ago.</div>
<svg class="a" style="left:0;top:290px" width="390" height="150" viewBox="0 0 390 150" aria-hidden="true"><path d="M0 80 H70 L85 80 L98 30 L112 125 L126 55 L138 80 H210 L225 80 L238 30 L252 125 L266 55 L278 80 H390" fill="none" stroke="#77db89" stroke-width="2.5" stroke-linejoin="round" style="filter:drop-shadow(0 0 6px #77db89)"/><path d="M0 80 H390" stroke="#2a1f3d" stroke-dasharray="3 6"/></svg>
<ul class="a list" style="left:24px;right:24px;top:480px"><li style="padding:17px 0"><span class="m2">NinjaTrader</span><span class="mint">linked</span></li><li style="padding:17px 0"><span class="m2">Price bars</span><span class="mint">arriving</span></li><li style="padding:17px 0"><span class="m2">Bots armed</span><span>6 · all flat</span></li><li style="padding:17px 0"><span class="m2">7-day rule</span><span class="mint">6 days left</span></li><li style="padding:17px 0"><span class="m2">Cloud watch</span><span class="mint">on</span></li></ul>
"""))

add("pc", 2, "Five lights", "Five checks as five glowing lights, one plain line each. All green is the whole answer.", S(f"""
{HH}
<h1 class="a" style="left:22px;top:60px;{H1}">5 of 5<br><span class="mint">are good.</span></h1>
<ul class="a lights" style="left:24px;right:24px;top:190px">
{''.join(f'<li style="padding:22px 0"><i style="background:#77db89;color:#77db89"></i><div>{a}<div class="m">{b}</div></div></li>' for a,b,c in CHECKS)}
</ul>
<p class="a m" style="left:24px;right:24px;bottom:28px;margin:0;font-size:13px">Sample: PC report of Thu Dec 10, 8:30 PM ET.</p>
"""))

add("pc", 3, "One word", "The same one-word style as Trading: 'Fine.' big, three small tiles under it.", S(f"""
{HH}
<div class="k a" style="left:24px;top:96px">PC &amp; connections</div>
<div class="big a mint glow" style="left:20px;top:124px;font-size:104px">Fine.</div>
<p class="a m2" style="left:24px;right:24px;top:262px;margin:0;font-size:17px;line-height:1.45">Nothing needs you. The PC reported 4 minutes ago and every bar is arriving.</p>
<div class="a" style="left:24px;right:24px;top:380px;display:grid;grid-template-columns:1fr 1fr;gap:10px">
 <div class="card" style="padding:16px"><div class="k">PC report</div><div style="font-size:28px;font-weight:300;margin-top:6px">4 min</div></div>
 <div class="card" style="padding:16px"><div class="k">Bars late by</div><div style="font-size:28px;font-weight:300;margin-top:6px">50-80 s</div><div class="m" style="font-size:12px">normal</div></div>
 <div class="card" style="padding:16px"><div class="k">Bots armed</div><div style="font-size:28px;font-weight:300;margin-top:6px">6</div></div>
 <div class="card" style="padding:16px"><div class="k">7-day rule</div><div class="mint" style="font-size:28px;font-weight:300;margin-top:6px">6 days</div></div>
</div>
<p class="a m" style="left:24px;right:24px;bottom:28px;margin:0;font-size:13px">Sample: PC report of Thu Dec 10, 8:30 PM ET.</p>
"""))

add("pc", 4, "7-day clock", "The one PC problem that costs money: 7 days with no trade. The clock, big, and what covers it.", S(f"""
{HH}
<div class="k a" style="left:24px;top:84px">MFFU closes quiet accounts after</div>
<div class="a" style="left:95px;top:120px">{ring(6/7, 200, '#77db89', 2.6, '6 days', 'left')}</div>
<div class="a" style="left:0;right:0;top:336px;text-align:center;font-size:15px" class="m2">Last fill Wed Dec 9 · MFFU's last day Wed Dec 16</div>
<div class="card hi a" style="left:24px;right:24px;top:410px;padding:18px 20px"><div class="k mint">Covered</div><div style="font-size:19px;margin-top:6px">Keep-alive places 1 micro if it gets quiet</div><div class="m" style="font-size:13px;margin-top:4px">Tue 3:30 PM · you do nothing</div></div>
<div class="a m2" style="left:24px;right:24px;top:560px;font-size:15px;line-height:1.5">If the PC is off, the cloud notices within 30 minutes and pings your phone. A closed account loses its sim profit (ATLAS: $635).</div>
"""))

add("pc", 5, "If it goes quiet", "Three traffic-light rows: what green, late and red mean, and the one thing to do for each.", S(f"""
{HH}
<h1 class="a" style="left:22px;top:60px;{H1}">What the<br>colours mean</h1>
<ul class="a lights" style="left:24px;right:24px;top:190px">
 <li><i style="background:#77db89;color:#77db89"></i><div>Green · report under 10 min<div class="m">Do nothing. You are here now.</div></div></li>
 <li><i style="background:#f1c14b;color:#f1c14b"></i><div>Gold · late, or bars slow<div class="m">Bars 50-80 s behind is normal. Past 9 min with no bar: restart NinjaTrader when home.</div></div></li>
 <li><i style="background:#ff8a7a;color:#ff8a7a"></i><div>Red · PC silent<div class="m">Cloud pings your phone. After 7 days with no trade MFFU can close the account.</div></div></li>
</ul>
<div class="card a" style="left:24px;right:24px;bottom:28px;padding:14px 18px;display:flex;justify-content:space-between;font-size:15px"><span><i class="dot" style="background:#77db89"></i>Now</span><span class="mint">Green</span></div>
"""))

add("pc", 6, "Control ring", "One glass ring with five segments, one per check, and the count in the middle.", S(f"""
{HH}
<div class="a" style="left:45px;top:80px;width:300px;height:300px;border-radius:50%;background:radial-gradient(circle,#16131e 58%,#000 60%);box-shadow:0 0 60px rgba(119,219,137,.25),0 0 0 1px #4d2e76"></div>
<svg class="a" style="left:45px;top:80px" width="300" height="300" viewBox="0 0 42 42" aria-hidden="true"><circle cx="21" cy="21" r="15.9" fill="none" stroke="#77db89" stroke-width="2.4" stroke-dasharray="17.6 2.4" stroke-dashoffset="19" style="filter:drop-shadow(0 0 1px #77db89)"/></svg>
<div class="a big" style="left:0;right:0;top:186px;text-align:center;font-size:96px">5/5</div><div class="a m" style="left:0;right:0;top:300px;text-align:center;font-size:13px">checks good</div>
<div class="a" style="left:24px;right:24px;top:420px;display:grid;grid-template-columns:1fr 1fr;gap:8px 16px;font-size:14px">
{''.join(f'<div><i class="dot" style="background:#77db89"></i>{a}</div>' for a,b,c in CHECKS)}
</div>
<p class="a m" style="left:24px;right:24px;bottom:28px;margin:0;font-size:13px">Sample: PC report of Thu Dec 10, 8:30 PM ET.</p>
"""))

# ============================================================== NEEDS YOU (the Decide cards; real open items, short)
add("decide", 1, "One card", "The top question alone, big, with Claude's advice and three buttons. Next card after you answer.", S(f"""
{hd('NEEDS YOU', '1 OF 12')}
<div class="card hi a" style="left:24px;right:24px;top:80px;padding:24px 22px;box-shadow:0 0 40px rgba(157,89,238,.3)">
 <div class="k gold">Fast entry</div>
 <div style="font-size:26px;font-weight:300;line-height:1.25;margin-top:12px">Send the orders on the minute's first trade, not 2 seconds later?</div>
 <div class="big mint" style="font-size:52px;margin-top:22px">+$100</div><div class="m" style="font-size:13px;margin-top:4px">a month, about</div>
 <div class="m2" style="font-size:14px;line-height:1.5;margin-top:16px">Claude says <b class="mint">yes</b>: free to try, easy to undo. We check ATLAS's next 8 fills.</div>
</div>
<div class="a" style="left:24px;right:24px;top:620px;display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px"><div class="btn">Yes</div><div class="gh">No</div><div class="gh">Later</div></div>
<p class="a m" style="left:24px;right:24px;bottom:28px;margin:0;font-size:13px;text-align:center">A tap only leaves a note. It never changes a live setting.</p>
"""))

add("decide", 2, "Card stack", "The open cards as a 3D stack: the top one readable, the next two peeking behind it.", S(f"""
{hd('NEEDS YOU', '12 OPEN')}
<div class="card a" style="left:44px;right:44px;top:100px;height:400px;opacity:.5;transform:perspective(900px) translateZ(-60px) translateY(-30px) rotateX(6deg)"></div>
<div class="card a" style="left:34px;right:34px;top:130px;height:400px;opacity:.75;transform:perspective(900px) translateZ(-30px) translateY(-14px) rotateX(4deg)"></div>
<div class="card hi a" style="left:24px;right:24px;top:160px;padding:22px;height:430px;box-shadow:0 30px 60px rgba(157,89,238,.35)">
 <div class="k gold">ATLAS first payout</div>
 <div style="font-size:26px;font-weight:300;line-height:1.25;margin-top:12px">Take the $250 at $1,350, or wait for $1,600 and ask $500?</div>
 <div class="m2" style="font-size:15px;line-height:1.5;margin-top:20px">Waiting pays about <b class="mint">$15 a month</b> more, but the first cash comes 2-3 trading days later.</div>
 <div class="m" style="font-size:14px;margin-top:14px">Your Nov 23 reason: cash sooner to buy accounts.</div>
</div>
<div class="a" style="left:24px;right:24px;top:640px;display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px"><div class="btn">Yes</div><div class="gh">No</div><div class="gh">Later</div></div>
"""))

add("decide", 3, "Money first", "All the cards sorted by what they could add a month, biggest first. Gold = Claude says yes.", S(f"""
{hd('NEEDS YOU', '$ A MONTH')}
<h1 class="a" style="left:22px;top:60px;{H1}">Biggest<br>first</h1>
<ul class="a list" style="left:24px;right:24px;top:180px">
 <li style="align-items:center;padding:14px 0"><span><div>Rapid EOD 50K, up to 2 re-buys</div><div class="m" style="font-size:12px">max $495 at risk</div></span><span class="gold" style="font-size:22px">+$2,282</span></li>
 <li style="align-items:center;padding:14px 0"><span><div>Buy Rapid EOD 50K now</div><div class="m" style="font-size:12px">Claude: later, LIT is in a dry spell</div></span><span class="m2" style="font-size:22px">+$2,183</span></li>
 <li style="align-items:center;padding:14px 0"><span><div>LIT also on funded ATLAS 25K</div><div class="m" style="font-size:12px">more risk · your call</div></span><span class="m2" style="font-size:22px">+$350</span></li>
 <li style="align-items:center;padding:14px 0"><span><div>2nd Rapid EOD 25K, $97.20</div><div class="m" style="font-size:12px">with a stop-buying rule</div></span><span class="m2" style="font-size:22px">+$238</span></li>
 <li style="align-items:center;padding:14px 0"><span><div>Fast entry</div><div class="m" style="font-size:12px">free to try</div></span><span class="gold" style="font-size:22px">+$100</span></li>
 <li style="align-items:center;padding:14px 0"><span><div>ATLAS only from 9:30 AM</div><div class="m" style="font-size:12px">safer evals, earns less</div></span><span class="red" style="font-size:22px">−$223</span></li>
</ul>
<p class="a m" style="left:24px;right:24px;bottom:28px;margin:0;font-size:13px">6 of 12 shown · a month, after fees, Jul-Oct-like market.</p>
"""))

add("decide", 4, "Yes pile, your call", "Two columns: the ones Claude says yes to, and the ones that are your call. Tap a pile to open it.", S(f"""
{hd('NEEDS YOU', '12 OPEN')}
<h1 class="a" style="left:22px;top:60px;{H1}">Two piles</h1>
<div class="a" style="left:24px;right:24px;top:150px;display:grid;grid-template-columns:1fr 1fr;gap:12px">
 <div class="card hi" style="padding:16px;min-height:460px"><div class="k mint">Claude says yes</div><div class="big mint" style="font-size:64px;margin-top:8px">5</div>
  <div class="m2" style="font-size:14px;line-height:1.6;margin-top:14px">Fast entry<br>Rapid 50K, 2 re-buys<br>ATLAS half size off-hours<br>Stop buying tripwire<br>Order flow on Sim</div></div>
 <div class="card" style="padding:16px;min-height:460px"><div class="k gold">Your call</div><div class="big gold" style="font-size:64px;margin-top:8px">7</div>
  <div class="m2" style="font-size:14px;line-height:1.6;margin-top:14px">Rapid 50K now<br>2nd Rapid 25K<br>LIT on funded 25K<br>ATLAS from 9:30<br>ATLAS first payout<br>50K first payout<br>Confirm purchases</div></div>
</div>
"""))

add("decide", 5, "Swipe", "A Tinder-style card: swipe left for No, right for Yes, up for Later. One thumb.", S(f"""
{hd('NEEDS YOU', '3 OF 12')}
<div class="card a" style="left:44px;right:44px;top:110px;height:480px;opacity:.55;transform:rotate(5deg)"></div>
<div class="card hi a" style="left:30px;right:30px;top:96px;height:480px;padding:24px;transform:rotate(-3deg);box-shadow:0 0 50px rgba(157,89,238,.4)">
 <div class="k gold">Stop buying tripwire</div>
 <div style="font-size:25px;font-weight:300;line-height:1.25;margin-top:12px">Stop buying new evals when LIT's last 40 trades add up below zero?</div>
 <div class="m2" style="font-size:15px;line-height:1.5;margin-top:20px">In a bad market it cut the loss by <b class="mint">70%</b>. In a good one it costs about <b>$31</b> a month.</div>
 <div class="mint" style="margin-top:22px;font-size:15px">Claude says yes</div>
</div>
<div class="a" style="left:24px;right:24px;top:640px;display:flex;justify-content:space-between;font-size:17px"><span class="red">← No</span><span class="gold">↑ Later</span><span class="mint">Yes →</span></div>
"""))

add("decide", 6, "Check the receipts", "The one question that is a fact, not a choice: are these your four MFFU purchases? Total $300.40.", S(f"""
{hd('NEEDS YOU', 'CONFIRM')}
<div class="k a" style="left:24px;top:84px">MFFU purchases since Oct 18</div>
<div class="big a gold glow" style="left:20px;top:108px;font-size:76px">$300.40</div>
<div class="card hi a" style="left:24px;right:24px;top:220px;padding:6px 18px"><ul class="list">
 <li><span>ATLAS Builder 25K</span><span class="m2">Oct 26 · $43</span></li>
 <li><span>Zlarior 25K #2</span><span class="m2">Nov 18 · $63</span></li>
 <li><span>Rapid EOD 25K</span><span class="m2">Nov 19 · $97.20</span></li>
 <li><span>Rapid EOD 25K #2</span><span class="m2">Dec 3 · $97.20</span></li>
</ul></div>
<p class="a m2" style="left:24px;right:24px;top:480px;margin:0;font-size:15px;line-height:1.5">No Rapid EOD 50K bought. These are Claude's best reading of the notes, not receipts: check your MFFU order emails.</p>
<div class="a" style="left:24px;right:24px;top:620px;display:grid;grid-template-columns:1fr 1fr;gap:10px"><div class="btn">That's right</div><div class="gh">Something's off</div></div>
"""))
