"""python check.py FRAMES_FOLDER   what the eye would hate: flicker, jumps, pictures that are too grey, light edges, blown whites, forbidden warm colours"""
import sys, glob, numpy as np
from PIL import Image
fs = sorted(f for f in glob.glob(sys.argv[1] + '/*.png') if 'tmp' not in f); a = [np.asarray(Image.open(f).convert('RGB').resize((150, 326), Image.BOX), float) for f in fs]; bad = 0
L = [x @ [.2126, .7152, .0722] for x in a]; m = np.array([x.mean() for x in L]); d2 = np.abs(m[2:] - 2 * m[1:-1] + m[:-2]) if len(m) > 2 else np.zeros(1)
fine = np.array([np.abs(L[i + 1] - 2 * L[i] + L[i - 1]).mean() for i in range(1, len(L) - 1)]) if len(L) > 2 else np.zeros(1)
for i in np.where(d2 > np.median(d2) * 8 + .8)[0]: print(f'brightness jumps at picture {i + 1}: {d2[i]:.1f}'); bad += 1
for i in np.where(fine > np.median(fine) * 5 + 1.5)[0]: print(f'picture {i + 1} does not follow from its neighbours (jump or flicker): {fine[i]:.1f}'); bad += 1
for f, x, l in zip(fs, a, L):
    n = f.split('/')[-1]; p = np.percentile(l, 30); e = max(x[:, :2].mean(), x[:, -2:].mean(), x[-2:].mean())
    if p > 14: print(n, f'black is not black (darkest third {p:.0f} of 255)'); bad += 1
    if (l > 250).mean() > .12: print(n, 'too much pure white'); bad += 1
    if e > 60: print(n, f'light edge ({e:.0f})'); bad += 1
    r, g, b = x[..., 0], x[..., 1], x[..., 2]; w = ((r > 60) & (r > b * 1.35) & (g > b * 1.1)).mean()
    if w > .004: print(n, f'gold / orange tones in {w * 100:.1f}% of the picture'); bad += 1
print(len(fs), 'pictures,', bad, 'remarks; mean brightness', round(float(m.mean()), 1))
