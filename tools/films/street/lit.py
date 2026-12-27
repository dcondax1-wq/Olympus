"""Shows the page's picture with its first N window lights on, painted as the page does it: python lit.py FOLDER tall|wide N out.jpg"""
import sys, json, numpy as np
from PIL import Image
D, s, n, o = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; a, b, P = ('street', 'glow', 1080) if s == 'tall' else ('wide', 'wide-glow', 1600)
i = Image.open(f'{D}/hs-agency-{a}.webp').convert('RGB'); i = i.resize((P, round(i.height * P / i.width)), Image.LANCZOS); x = np.asarray(i, float) / 255; G = json.load(open(f'{D}/{s}.json')); g = Image.open(f'{D}/hs-agency-{b}.webp').convert('RGB'); g = np.asarray(g.resize((P, round(g.height / .75)), Image.LANCZOS), float) / 255
for u, v, w, h, X, Y in G[:n]: q = g[v:v + h, u:u + w]; r = x[Y:Y + q.shape[0], X:X + q.shape[1]]; q = q[:r.shape[0], :r.shape[1]]; r[:] = 1 - (1 - r) * (1 - q)
Image.fromarray(np.uint8(x * 255 + .5)).save(o, quality=92)
