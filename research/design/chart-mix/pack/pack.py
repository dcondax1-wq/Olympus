"""Pack the five charts (scratchpad/mix) into site/: index.html, app.css, data.js, app.js. Order of the files = the order in mix/index.html."""
import re, os
M = '/tmp/claude-0/s/145010101760/scratchpad/mix/'; O = os.path.dirname(os.path.abspath(__file__)) + '/site/'
os.makedirs(O, exist_ok=True)   # only ever writes its own four files again
h = open(M + 'index.html').read()
css = re.findall(r'<link rel="stylesheet" href="([^"]+)">', h); js = re.findall(r'<script src="([^"]+)"></script>', h)
DATA = {'shared/data.js', 'shared/nq_bars.js', 'shared/plans.js', 'shared/brain/history.js', 'desk/data.js', 'next/hist.js', 'detect/history.js', 'coach/data_coach.js'}
rd = lambda f: open(M + f, encoding='utf-8').read()
open(O + 'app.css', 'w').write('\n'.join(rd(f) for f in css))
def isdata(f): return f in DATA
# a data file may only move ahead of code when it needs none of it: all of these just fill window.*
d = [f for f in js if isdata(f)]; c = [f for f in js if not isdata(f)]
open(O + 'data.js', 'w').write('\n;\n'.join(rd(f) for f in d)); open(O + 'app.js', 'w').write('\n;\n'.join(rd(f) for f in c))
body = h[h.index('<body>'):h.index('<script src=')]
TITLE = 'Five playable charts'
SEARCH = ('A playable price chart with five tabs, running on recorded Nasdaq futures days. Desk reads every candle in plain words, Next shows what happened after price came to a level, '
          'Detective opens any candle to show the buying and selling inside it, Coach replays a trade with a dollar dial and a grade, and Teacher plays the day as a short film with lessons. '
          'Black page with ice blue light. Also called a candlestick chart, a market replay or a trading cockpit.')
assert len(SEARCH) < 600, len(SEARCH)
boot = '''<script>
/* one plain name per chart in the address (#desk, #next, #detect, #coach, #teach) */
{ const open0 = Mix.open, plain = (id) => { if (location.hash !== '#' + id) try { history.replaceState(null, '', '#' + id); } catch (e) { } };
  Mix.open = (id) => { open0(Mix.modes[id] ? id : 'desk'); if (Mix.noHash) plain(Mix.app.mode); };
  Mix.start(); Mix.noHash = true; plain(Mix.app.mode); }
</script>'''
open(O + 'index.html', 'w').write(f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{TITLE}</title>
<meta name="claude:search" content="{SEARCH}">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,user-scalable=no"><meta name="theme-color" content="#000000"><meta name="color-scheme" content="dark">
<link rel="stylesheet" href="app.css"></head>
{body}<script src="data.js"></script>
<script src="app.js"></script>
{boot}</body></html>
''')
for f in sorted(os.listdir(O)): print(f, os.path.getsize(O + f))
bad = re.findall(r'BLITZ|@gmail|demetr|dcondax|[A-Z]{2,}\d{6,}', open(O + 'app.js').read() + open(O + 'data.js').read() + open(O + 'index.html').read(), re.I)
print('private words:', bad[:5] or 'none')
