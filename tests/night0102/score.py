"""Counts a person's marks: python3 tests/night0102/score.py OUTDIR MARKS.txt      MARKS: "M001 r" (r right, h half, w wrong) and for a miss "M001 w TEAM kind-of-miss"
Then the made websites against each other: how much of the wording and the look two trades share (the same page with another name = a template)."""
import collections, glob, json, os, re, sys
d, mf = sys.argv[1:3]; marks = {}
for l in open(mf):
    p = l.split()
    if len(p) >= 2 and not l.startswith('#'): marks[p[0]] = (p[1], p[2] if len(p) > 2 else '', p[3] if len(p) > 3 else '')
rows = {r['id']: r for f in sorted(glob.glob(d + '/*.json')) for r in json.load(open(f))['rows'] if 'id' in r}
tab = collections.defaultdict(collections.Counter); teams = collections.defaultdict(collections.Counter); bykind = collections.defaultdict(collections.Counter); foll = collections.Counter()
for i, (m, t, k) in marks.items():
    if i not in rows: print('marked but not asked', i); continue
    g = {'M': 'make', 'T': 'talk', 'C': 'commands'}[i[0]]
    for x in (g, 'all'): tab[x][m] += 1
    bykind[g + ' ' + rows[i].get('kind', '')][m] += 1
    if rows[i].get('step'): foll[m] += 1
    if t: teams[t][k] += 1
for x in ('make', 'talk', 'commands', 'all'):
    c = tab[x]; n = sum(c.values())
    if n: print(f'{x:9} asked {n:3}  right {c["r"]:3} ({100 * c["r"] // n}%)  half {c["h"]}  wrong {c["w"]}')
print('follow-ups', dict(foll)); print('by kind', {k: f'{v["r"]}/{sum(v.values())}' for k, v in bykind.items()})
for t, c in sorted(teams.items(), key=lambda x: -sum(x[1].values())): print(t, sum(c.values()), ' · '.join(f'{k} {n}' for k, n in c.most_common(12)))
print('not marked', [i for i in rows if i not in marks][:40])
S = {i: r['made'] for i, r in rows.items() if r.get('made') and r['made'].get('lines') and r.get('kind') == 'web' and r.get('step') == 0}
norm = lambda t: re.sub(r'[^a-z ]', '', t.lower()).strip(); out = []
for a in S:
    for b in S:
        if a < b:
            A, B = set(map(norm, S[a]['lines'])), set(map(norm, S[b]['lines'])); out.append((round(100 * len(A & B) / max(1, min(len(A), len(B)))), a, b, 'SAME LOOK' if S[a]['look'] == S[b]['look'] else ''))
print('shared sentences %, worst pairs', sorted(out, reverse=True)[:10]); print('looks', len({json.dumps(m['look']) for m in S.values()}), 'of', len(S))
