"""desk/data.js: the record of ATLAS's three setups as it stood before each of the four days, how those trades really ended, and the day's goal line.
python3 -X utf8 desk/build_data.py      reads desk/history.json (every past trade: day, first stop in points, $ at 1 tick, how it ended; the engine's own re-run) and VIX_1d.csv, NQ_5m.csv"""
import json, statistics, os, math, csv
H = os.path.dirname(os.path.abspath(__file__)); DATA = '/home/user/olympus/data/'
rows = json.load(open(os.path.join(H, 'history.json')))
DAYS = ['2026-11-20', '2026-11-25', '2026-12-22', '2026-12-23']; TICK = .25; PV = 2
# ATLAS's real fills (engine/costs.py): 12 ticks worse at the entry, 10 at a stop or market exit, 0 at the goal; the backtest carries 1 of each
def real(x): return x[2] - (12 * TICK - TICK + (0 if x[3].startswith('TARGET') else 9 * TICK)) * PV
def cut(R):
    u = [real(x) for x in R]; how = [x[3] for x in R]; g = how.count('TARGET'); s = how.count('STOP'); e = how.count('BE')
    old = [real(x) for x in R if x[0] < '2026']; new = [real(x) for x in R if x[0] >= '2026']
    return dict(n=len(R), won=sum(v > 0 for v in u), avg=round(statistics.mean(u), 2), goal=g, exit=s, even=e, other=len(R) - g - s - e, old=[len(old), round(statistics.mean(old), 2)], new=[len(new), round(statistics.mean(new), 2)])
out = {}
for k, R in rows.items():
    out[k] = {}
    for d in DAYS:
        B = [x for x in R if x[0] < d]; A = [x for x in R if x[0] <= d]; c = cut(B); c['with'] = cut(A) if len(A) != len(B) else None
        c['usual'] = round((statistics.median(x[1] for x in B[-40:]) + TICK) * PV + 1.9)
        out[k][d] = c
vix = {r['date']: float(r['close']) for r in csv.DictReader(open(DATA + 'VIX_1d.csv'))}; T0 = {}
import datetime, zoneinfo; Z = zoneinfo.ZoneInfo('America/New_York')
want = {}
for d in DAYS:
    y = datetime.date.fromisoformat(d); want[int(datetime.datetime(y.year, y.month, y.day, tzinfo=Z).timestamp()) - 6 * 3600] = d
for r in csv.DictReader(open(DATA + 'NQ_5m.csv')):
    t = int(float(r['time']))
    if t in want: T0[want[t]] = float(r['open'])
line = {}
for d in DAYS:
    p = max(x for x in vix if x < d); line[d] = [T0[d], round(vix[p] / 100 / math.sqrt(252) * T0[d], 4), vix[p]]
doc = dict(record=out, line=line, lift=276.75, lifted=['2026-11-20', '2026-11-25'], since='Nov 2021')
open(os.path.join(H, 'data.js'), 'w').write('/* made by desk/build_data.py: the record before each day (with = after that day\'s own trade), how the trades ended, the goal line [6 PM open, VIX move, VIX] */\nwindow.DESK_DATA=' + json.dumps(doc, separators=(',', ':')) + ';\n')
for k in out:
    for d in DAYS: print(k, d, out[k][d])
print(line)
