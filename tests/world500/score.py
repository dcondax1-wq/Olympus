"""Adds up the marks a person gave to the 500 answers (tests/world500/run.cjs).
  python tests/world500/score.py OUTDIR MARKS.tsv             the table, the kinds of misses by team, never a sentence
  python tests/world500/score.py OUTDIR --read [world|...]    the answers in short lines, for the person who marks
MARKS.tsv: id, mark, kind, team.  R right   H half   W wrong or no answer   D dull (a menu, a deflection, flat)   L too long   S same words as before"""
import collections, glob, json, os, sys
NAMES = {'R': 'right', 'H': 'half', 'W': 'wrong', 'D': 'dull', 'L': 'too long', 'S': 'same again'}
AREA = {'W': 'world', 'E': 'everyday', 'C': 'commands'}


def rows(out):
    r = [x for f in sorted(glob.glob(os.path.join(out, '*-*.json'))) for x in json.load(open(f, encoding='utf-8'))['rows']]
    return sorted(r, key=lambda x: ('WEC'.index(x['id'][0]), x['id']))


def read(out, only):
    for x in rows(out):
        if only and AREA[x['id'][0]] not in only:
            continue
        full, scr = x.get('full', ''), x.get('screen', '')
        t = full if full.startswith(scr[:40].rstrip('… ')) else scr + ' // ' + full
        bits = [b for b in (('GOES ' + x['moved']) if x.get('moved') else '', ('OPENS ' + ' '.join(x['opened'])[:80]) if x.get('opened') else '', ('links ' + ' '.join(h[:70] for h in x['hrefs'][:3])) if x.get('hrefs') else '',
                            ('taps ' + '/'.join(x['buttons'])) if x.get('buttons') else '', ('more ' + '/'.join(x['more'])) if x.get('more') else '', f"AI x{x['ai']}" if x.get('ai') else '', 'PRIVATE' if x.get('private') else '', 'limited' if x.get('limited') else '', f"{x.get('ms', 0) / 1000:.0f}s" if x.get('ms', 0) > 6000 else '') if b]
        print(f"{x['id']} {x['say']}  [{x['gold']}]\n   = {t[:330] or '(nothing)'}{' <' + str(len(full)) + '>' if len(full) > 330 else ''}  {{{x.get('intent', '')}{'/' + x['team'] if x.get('team') else ''}}} {' | '.join(bits)}")


def score(out, marks):
    m = {}
    for l in open(marks, encoding='utf-8'):
        p = l.rstrip('\n').split('\t')
        if len(p) > 1 and p[0] != 'id':
            m[p[0]] = (p + ['', ''])[1:4]
    R = [x for x in rows(out) if x['id'] in m]
    def line(name, L):
        c = collections.Counter(m[x['id']][0] for x in L)
        print(f"| {name} | {len(L)} | **{100 * c['R'] / len(L):.0f}%** | " + ' | '.join(str(c[k]) for k in 'RHWDLS') + ' |')
    print('| | asked | share right | ' + ' | '.join(NAMES.values()) + ' |\n|' + '---|' * 9)
    for a in 'WEC':
        L = [x for x in R if x['id'][0] == a]
        if L:
            line(AREA[a], L)
    line('all', R)
    print('\nBy kind of question: ' + ' · '.join(f"{k} {sum(m[x['id']][0] == 'R' for x in L)}/{len(L)}" for k, L in by(R, lambda x: x['kind']).items()))
    bad = [x for x in R if m[x['id']][0] != 'R']
    print('\nKinds of misses by team:')
    for t, L in sorted(by(bad, lambda x: m[x['id']][2] or '?').items(), key=lambda z: -len(z[1])):
        print(f"  {t} {len(L)}: " + ' · '.join(f'{k} {len(v)}' for k, v in sorted(by(L, lambda x: m[x['id']][1]).items(), key=lambda z: -len(z[1]))))


def by(L, k):
    d = collections.OrderedDict()
    for x in L:
        d.setdefault(k(x), []).append(x)
    return d


if __name__ == '__main__':
    if '--read' in sys.argv:
        read(sys.argv[1], sys.argv[3:])
    else:
        score(sys.argv[1], sys.argv[2])
