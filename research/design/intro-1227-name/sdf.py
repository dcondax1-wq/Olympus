"""OLYMPUS as a distance picture (cap height = 1, negative inside). python3 sdf.py FONT TRACK OUT [wght]
file: int32 w,h ; float32 px per cap height, x0, y0 (cap heights, of the first pixel) ; float32 w*h ; plus OUT.png to look at"""
import sys, struct, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt as edt, zoom
font, track, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
CAP = 1200  # working pixels per cap height
f = ImageFont.truetype(font, 1000)
if len(sys.argv) > 4: f.set_variation_by_axes([float(v) for v in sys.argv[4].split(',')])
b = f.getbbox('H', anchor='ls'); size = 1000 * CAP / (b[3] - b[1])
f = ImageFont.truetype(font, round(size))
if len(sys.argv) > 4: f.set_variation_by_axes([float(v) for v in sys.argv[4].split(',')])
W = 'OLYMPUS'; pad = 260; x = 0.; pos = []
for i, c in enumerate(W):
    pos.append(x)
    adv = f.getlength(W[i:i + 2]) - f.getlength(W[i + 1:i + 2]) if i < 6 else f.getlength(c)  # with kerning
    x += adv + track * CAP
im = Image.new('L', (int(x + 2 * pad), CAP + 2 * pad), 0); d = ImageDraw.Draw(im)
for c, p in zip(W, pos): d.text((pad + p, pad + CAP), c, 255, f, anchor='ls')
a = np.asarray(im) > 127; xs = np.where(a.any(0))[0]; a = a[:, max(0, xs[0] - pad):xs[-1] + pad]
s = np.where(a, -(edt(a) - .5), edt(~a) - .5).astype(np.float32)
k = 4; h, w = (s.shape[0] // k) * k, (s.shape[1] // k) * k
s = s[:h, :w].reshape(h // k, k, w // k, k).mean((1, 3)) / CAP
px = CAP / k; ww = (s < 0).any(0).nonzero()[0]; cx = (ww[0] + ww[-1] + 1) / 2
m = a[pad + 40]  # middle of the M is found by hand from its box
with open(out, 'wb') as o:
    o.write(struct.pack('<ii', s.shape[1], s.shape[0])); o.write(struct.pack('<fff', px, (-cx + .5) / px, (pad / k + CAP / k - .5) / px)); o.write(s.astype('<f4').tobytes())
print(out, s.shape, 'width in cap heights', round((ww[-1] + 1 - ww[0]) / px, 3))
Image.fromarray(np.uint8(np.clip(.5 - s * px / 2, 0, 1) * 255)).resize((s.shape[1] // 2, s.shape[0] // 2), 1).save(out + '.png')
