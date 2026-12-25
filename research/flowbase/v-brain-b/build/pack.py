"""Everything into ../figure.js: quantized, gzipped, base64 (works from a plain folder, no network)."""
import sys, json, gzip, base64, numpy as np
W, OUT = sys.argv[1], sys.argv[2]; b = np.load(f'{W}/body.npz'); br = np.load(f'{W}/brain.npz'); nv = np.load(f'{W}/nerves.npz'); buf = bytearray(); head = {}
def put(k, a, **m):
    while len(buf) % 4: buf.append(0)
    head[k] = dict(o=len(buf), n=int(a.size), t=a.dtype.str[1:], **m); buf.extend(a.tobytes())
def order(T, V):   # neighbours next to each other: kinder to the vertex cache and to gzip
    from scipy.spatial import cKDTree
    c = (V[T].mean(1) - V.min(0)) / np.ptp(V, 0).max(); q = (c * 1023).astype(np.int64); key = np.zeros(len(q), np.int64)
    for i in range(10):
        for a in range(3): key |= ((q[:, a] >> i) & 1) << (3 * i + a)
    T = T[np.argsort(key)]; u, first = np.unique(T.ravel(), return_index=True); o = u[np.argsort(first)]; mp = np.zeros(len(V), int); mp[o] = np.arange(len(o)); return mp[T], o
def quant(V): lo = V.min(0); sc = np.ptp(V, 0).max(); return np.round((V - lo) / sc * 65535).astype('<u2'), dict(lo=lo.round(6).tolist(), sc=float(sc))
i8 = lambda N: np.round(N * 127).astype('i1'); u8 = lambda x: np.round(np.clip(x, 0, 1) * 255).astype('u1')
T, o = order(b['T'], b['V']); q, m = quant(b['V'][o]); assert len(o) < 65536; J = {k: b['jh'][i].round(4).tolist() for i, k in enumerate(b['jn'])}; hand = {s: ((b['jh'][list(b['jn']).index(f'wrist.{s}')] + 2 * b['jh'][list(b['jn']).index(f'finger3-1.{s}')]) / 3).round(4).tolist() for s in 'LR'}
put('bodyP', np.c_[q, np.zeros(len(q), '<u2')], **m); put('bodyN', np.c_[i8(b['N'][o]), i8(np.clip(b['ao'][o], 0, 1))]); put('bodyI', T.astype('<u2'))
T, o = order(br['T'], br['V']); q, m = quant(br['V'][o]); put('brainP', np.c_[q, (br['reg'][o] * 256 + u8(br['edge'][o])).astype('<u2')], **m); put('brainN', np.c_[i8(br['N'][o]), (u8(br['depth'][o]) // 2).astype('i1')]); put('brainI', T.astype('<u2'))
q, m = quant(nv['P']); rs = 65535 / .006; put('nerveP', np.c_[q, np.round(nv['r'] * rs).astype('<u2')], **m); put('nerveS', np.round(nv['s'] / 2.2 * 65535).astype('<u2')); put('nerveL', nv['limb'].astype('u1')); put('nerveN', nv['ln'].astype('<u2')); 
reg = br['reg']; V = br['V']; cen = [V[(reg == i) & (V[:, 0] > (.004 if i != 10 else -1))].mean(0).round(4).tolist() for i in range(12)]
head['at'] = dict(eyes=[b['eyeL'].mean(0).round(4).tolist(), b['eyeR'].mean(0).round(4).tolist()], hands=[hand['L'], hand['R']], heart=nv['heart'].tolist(), stem=br['stem'].round(4).tolist(), brain=((V.min(0) + V.max(0)) / 2).round(4).tolist(), regions=cen)
z = gzip.compress(json.dumps(head).encode() + b'\0' + b' ' * 0 + bytes(buf), 9, mtime=0); open(OUT, 'w').write('window.FIGURE="' + base64.b64encode(z).decode() + '";\n'); print('raw', len(buf), 'file', len(z) * 4 // 3)
