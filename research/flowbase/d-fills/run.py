"""One command. python run.py --smoke           : 1 second, a hand-made 10-event book with known answers (no data needed)
            python run.py --data <scratch dir>  : downloads the two free sample days, simulates, writes results.json + money.json (~3 minutes, 5 GB disk)
Needs g++, numpy, pyarrow. Raw records and per-order tables stay in the scratch dir (license)."""
import os, subprocess as sp, sys, tempfile, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); S = 10**9
DT = np.dtype([('ts','<u8'),('oid','<u8'),('px','<i4'),('sz','<i4'),('act','S1'),('side','S1'),('fl','u1'),('pad','u1',(5,))])
DAYS = {'nq': ('cme-nq-futures-order-book-mbo-1-day', 'nq-mbo-2026-08-24.parquet', 'NQU6', 1787522400), 'mnq': ('cme-mnq-futures-order-book-mbo-tick-data-1-day', 'mnq-mbo-2026-11-09.parquet', 'MNQZ6', 1794178800)}
def build(d): sp.check_call(['g++', '-O2', '-o', d + '/sim', H + '/sim.cpp'])
def smoke():
    with tempfile.TemporaryDirectory() as d:
        build(d); T0 = 1000 * S; ev = []
        def e(t, a, s, p, z, o, last=True): ev.append((T0 + int(t * S), o, p, z, a, s, 128 if last else 0, (0,) * 5))
        e(-1, 'A', 'B', 100, 2, 1); e(-1, 'A', 'A', 102, 1, 2); e(-1, 'A', 'A', 103, 50, 3); e(-1, 'A', 'B', 99, 50, 4); e(-1, 'A', 'B', 60, 50, 9)
        e(1, 'A', 'B', 100, 1, 5)                                                                       # joins behind us
        e(2, 'T', 'A', 100, 2, 90, False); e(2, 'F', 'B', 100, 2, 1, False); e(2, 'C', 'B', 100, 2, 1)     # the 2 ahead of us trade: we must NOT be filled
        e(3, 'T', 'A', 100, 1, 91, False); e(3, 'F', 'B', 100, 1, 5, False); e(3, 'C', 'B', 100, 1, 5)     # the order behind us trades: that was ours
        e(4, 'T', 'A', 99, 50, 92, False); e(4, 'F', 'B', 99, 50, 4, False); e(4, 'C', 'B', 99, 50, 4)     # next bid is 60
        e(5, 'T', 'A', 60, 1, 93, False); e(5, 'F', 'B', 60, 1, 9, False); e(5, 'M', 'B', 60, 49, 9)       # the sell stop at 69 is hit, fills at 60
        e(7, 'A', 'B', 61, 1, 10); np.array(ev, DT).tofile(d + '/x.bin'); print(sp.check_output([d + '/sim', d + '/x.bin', str(T0), '0.0834', d + '/x'], text=True).strip())
        g = np.fromfile(d + '/x.grid', 'f4').reshape(-1, 18); L = np.fromfile(d + '/x.limits', 'f4').reshape(-1, 17); s = np.fromfile(d + '/x.stops', 'f4').reshape(-1, 15)
        assert tuple(g[1, :2]) == (100, 102) and g[1, 4] == 1 and abs(g[1, 7] - ((102 + 4 * 103) / 5 - 101)) < 1e-4, 'market cost'
        b = L[(L[:, 0] == 0) & (L[:, 1] == 0) & (L[:, 3] == 0) & (L[:, 2] == 0)][0]; assert b[7] == 2 and abs(b[8] - 1.75) < 1e-3 and abs(b[10] - 2.75) < 1e-3, 'queue: ahead 2, touched at 2 s, filled only at 3 s'
        assert abs(b[14] - 3.75) < 1e-3, '10 micros need the trade-through at 4 s'
        z = s[(s[:, 0] == 32) & (s[:, 2] == 1) & (s[:, 6] == 0)][0]; assert z[3] == 69 and z[8] == 9, 'stop at 69 fills at 60'
        print('smoke ok: market, queue, trade-through, stop')
def full(d):
    for x in ('raw', 'bin', 'out'): os.makedirs(f'{d}/{x}', exist_ok=True)
    build(d)
    for k, (ds, f, sym, t0) in DAYS.items():
        p = f'{d}/raw/{k}.parquet'
        if not os.path.exists(p): sp.check_call(['curl', '-fsSL', '--retry', '4', '-o', p, f'https://huggingface.co/datasets/ticksstart/{ds}/resolve/main/{f}'])
        if not os.path.exists(f'{d}/bin/{k}.bin'): sp.check_call([sys.executable, '-I', H + '/convert.py', p, sym, f'{d}/bin/{k}.bin'])
    P = [sp.Popen([d + '/sim', f'{d}/bin/{k}.bin', f'{v[3]}000000000', '22.983', f'{d}/out/{k}']) for k, v in DAYS.items()]; assert not any(p.wait() for p in P)
    sp.check_call([sys.executable, '-W', 'ignore', H + '/analyze.py', d + '/out', H + '/results.json']); sp.check_call([sys.executable, H + '/money.py'])
if __name__ == '__main__': full(os.path.abspath(sys.argv[2])) if '--data' in sys.argv else smoke()
