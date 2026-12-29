"""Step 1: my own trades from the words, saved before the book lane's files are opened."""
from sim import *
T = {r: run(signals(r), rule=r) for r in ('O5', 'IBX', 'OD')}; T['NOISE'] = noise()
A, Bk, C = book([T['O5'], T['IBX'], T['OD']]), book([T['O5'], T['IBX'], T['NOISE']]), book([T['O5'], T['IBX']])
if __name__ == '__main__':
    pd.concat(T.values()).to_csv(os.path.join(HERE, 'mine_rules.csv'), index=False); A.to_csv(os.path.join(HERE, 'mine_A.csv'), index=False); Bk.to_csv(os.path.join(HERE, 'mine_B.csv'), index=False)
    for nm, f in (*T.items(), ('BOOK A', A), ('BOOK B', Bk), ('BOOK C', C)):
        print(f"{nm:7}", 'skipped', f.attrs.get('skipped', '-'), '|', ' | '.join(f"{s} {st(f, s)['net']:+,}" for s in SP), '|', st(f, '2021-25'), st(f, '2026'))
