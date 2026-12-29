"""encode.py <in> <out>: the rendered layers as small webp files. Edges are grown outwards, so the live 3D shape never shows a seam; what a layer does not need is blurred away and costs nothing."""
import sys, os, json, math; import numpy as np; from scipy.ndimage import gaussian_filter; from PIL import Image, ImageFilter, ImageDraw, ImageEnhance
I, O = sys.argv[1], sys.argv[2]; tot = 0; G = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/geo.json'))['k']
WIN = {'phone': dict(house=(-.325, .325, -.525, .125), cam=(.34, .16, 24)), 'mac': dict(house=(-.32, .345, -.275, .345), cam=(.44, -.055, 23))}
def grow(im):                                                                       # push the colours past the edge
    a = np.asarray(im, 'f') / 255; al = a[..., 3:]; rgb = a[..., :3] * (al > .98); w = (al > .98).astype('f'); out = rgb.copy(); have = w.copy()
    for r in (1.2, 3, 8, 20, 50, 120):
        f = lambda x: gaussian_filter(x[..., 0], r, truncate=3)[..., None]
        W = f(w); C = np.concatenate([f(rgb[..., i:i + 1]) for i in range(3)], 2) / np.maximum(W, 1e-6); k = (have < .5) & (W > .02); out = np.where(k, C, out); have = np.where(k, 1, have)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype('uint8'))
def no_purple(im, k, sky=False):                                                    # the owner wants no purple: violet turns navy, plum turns slate; coral and blue stay
    a = np.asarray(im.convert('RGB'), 'f') / 255; h = a.shape[0]
    if sky:
        y0, y1 = sky; t = y1 - (y1 - y0) * (np.arange(h) + .5) / h; u = np.clip((t - .05) / .24, 0, 1); u = (u * u * (3 - 2 * u))[:, None, None]; a = a * (1 - u + u * np.array([.60, .86, .94], 'f') * (.74 if y0 > -.3 else .95))
    m = np.maximum(np.minimum(a[..., 0], a[..., 2]) - a[..., 1], 0); a = a.copy(); a[..., 1] += m * k; a[..., 2] -= m * .25 * k; return Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8'))
def green(im):                                                                      # no gold either: a lawn in the sun turns khaki, this keeps it grass
    a = np.asarray(im.convert('RGB'), 'f') / 255; y = np.clip(np.minimum(a[..., 0], a[..., 1]) - a[..., 2], 0, 1) * np.clip((a[..., 1] - a[..., 0] + .06) / .06, 0, 1)
    a = a.copy(); a[..., 0] -= y * .62; a[..., 1] -= y * .05; a[..., 2] += y * .20; return Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8'))
def roof(pose, size):                                                               # the slope, as this camera sees it
    A = G['A']; yaw, el, D = WIN[pose]['cam']; aim = (0, G['RY'] * .46, G['RZ'] * .5); eye = (aim[0] + D * math.sin(yaw), aim[1] + D * math.sin(el), aim[2] + D * math.cos(yaw)); x0, x1, y0, y1 = WIN[pose]['house']; P = []
    for u, v, h in ((-6.4, -.5, .2), (6.4, -.5, .2), (6.4, G['L'] + .7, .4), (-6.4, G['L'] + .7, .4)):
        p = (u, v * math.sin(A) + h * math.cos(A), -v * math.cos(A) + h * math.sin(A)); d = [a - b for a, b in zip(p, eye)]; X = d[0] * math.cos(yaw) - d[2] * math.sin(yaw); Z = -(d[0] * math.sin(yaw) + d[2] * math.cos(yaw)); P.append(((X / Z - x0) / (x1 - x0) * size[0], (y1 - d[1] / Z) / (y1 - y0) * size[1]))
    m = Image.new('L', size, 0); ImageDraw.Draw(m).polygon(P, fill=255); return m.filter(ImageFilter.MaxFilter(9))
for f in sorted(os.listdir(I)):
    if not f.endswith('.png'): continue
    pose, li, ly = f[:-4].split('-'); im = Image.open(f'{I}/{f}')
    if ly == 'back': im = im.convert('RGB'); im = green(ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.7)).enhance(1.06)) if li == 'day' else no_purple(im, .75, (-.36, .72) if pose == 'phone' else (-.27, .42)); q = 74
    else: im = grow(im.convert('RGBA')); im = no_purple(im, .65) if li == 'eve' else im; q = 76 if ly in ('full', 'lit') else 74
    if ly in ('felt', 'full'): im = Image.composite(im, im.resize((24, 24), 3).filter(ImageFilter.GaussianBlur(3)).resize(im.size, 3), roof(pose, im.size))
    n = f"{'wide' if pose == 'mac' else pose}-{'day' if li == 'day' else 'eve'}-{ly}.webp"; im.save(f'{O}/{n}', quality=q, method=6); b = os.path.getsize(f'{O}/{n}'); tot += b; print(n, im.size, b // 1024, 'KB')
print('total', tot // 1024, 'KB')
