"""python3 shared/yellow.py picture.jpg ... : counts pixels that read as yellow, gold or beige (hue 35..75, visible colour)"""
import sys
import numpy as np
from PIL import Image
for p in sys.argv[1:]:
    a = np.asarray(Image.open(p).convert('RGB')).astype(float); mx, mn = a.max(2), a.min(2); d = mx - mn; r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.zeros_like(mx); k = d > 0; m = k & (mx == r); h[m] = (60 * ((g - b)[m] / d[m])) % 360; m = k & (mx == g) & (mx != r); h[m] = 60 * ((b - r)[m] / d[m] + 2); m = k & (mx == b) & (mx != r) & (mx != g); h[m] = 60 * ((r - g)[m] / d[m] + 4)
    y = (h > 35) & (h < 80) & (mx > 60) & (d / np.maximum(mx, 1) > .10); n = int(y.sum()); s = f'{p}: {n} yellowish of {y.size} ({n / y.size * 100:.3f}%)'
    if n: q = np.argwhere(y); i = np.argmax((d * y).ravel()); yy, xx = divmod(int(i), y.shape[1]); s += f' | rows {q[:, 0].min()}..{q[:, 0].max()} cols {q[:, 1].min()}..{q[:, 1].max()} strongest {a[yy, xx].astype(int).tolist()} at x{xx} y{yy}'
    print(s)
