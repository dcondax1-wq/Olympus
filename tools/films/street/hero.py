"""The Agency page's own first picture, from the opening's last one: python hero.py OUT tall|wide [size factor, samples]
OUT/hs-agency-<street|wide>.webp      the picture (= the film's last)     OUT/hs-agency-<..>.mp4   8 s, only the rain moves, goes on where the film ends
OUT/hs-agency-<glow|wide-glow>.webp   what each still dark window adds, for 'screen'; OUT/<tall|wide>.json = the list for GLOW / GLOW_WIDE in agencybot.js"""
import json, sys, subprocess, numpy as np, os, bpy
from multiprocessing import Pool
import opening as O, set as S, post, cy
from PIL import Image
from scipy.ndimage import gaussian_filter as blur
T, FPS = 7.0, 30
def cam(W, H): O.pose(T); bpy.context.view_layer.update(); ty = 12 / O.cam.data.lens; return np.array(O.cam.matrix_world), ty * W / H, ty
def rend(f, spp):
    if not os.path.exists(f): bpy.context.scene.cycles.samples = spp; cy.shoot(O.pose, T, f + '.tmp.exr', 0, 24); os.replace(f + '.tmp.exr', f)
    return post.read(f)
def one(i): return np.asarray(O.look(Q.copy(), Z, *C, A, T + i / FPS, FPS)).tobytes()
def fit(a, w): return a.resize((w, round(a.height * w / a.width) // 2 * 2), Image.LANCZOS)
if __name__ == '__main__':
    out, shape = sys.argv[1:3]; k = float(sys.argv[3]) if len(sys.argv) > 3 else 1; spp = int(sys.argv[4]) if len(sys.argv) > 4 else 160; os.makedirs(out + '/work', exist_ok=True)
    W, H, P, PH, n1, n2 = (1206, 2622, 1080, 2348, 'street', 'glow') if shape == 'tall' else (2400, 1250, 1600, 833, 'wide', 'wide-glow'); W, H = int(W * k) // 2 * 2, int(H * k) // 2 * 2; O.setup(W, H, spp); A = O.lights(T); C = cam(W, H)
    Q, Z = rend(f'{out}/work/{shape}-base.exr', spp); O.look(Q.copy(), Z, *C, A, T).save(f'{out}/hs-agency-{n1}.webp', quality=88, method=6); base = O.look(Q.copy(), Z, *C, A, T, wet=False, grain=0); base.save(f'{out}/work/{shape}-base.png'); print('picture', flush=True)
    vids = [w for w in json.load(open(os.path.dirname(os.path.abspath(__file__)) + f'/dark-{shape}.json'))]                     # the dark windows, nearest first (vis.py)
    dark = [o.color[3] for o in S.UP.values()]; keep = {q: o.color[3] for q, o in S.UP.items()}
    for s in S.SH: S.light(s['i'], 0)                                                                                          # everything off: only what one window adds, so no noise of the others
    for o in bpy.data.objects:
        if o.type == 'LIGHT': o.hide_render = True
        if o.name.startswith(('globe', 'moon')): o.color[3] = 0
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0; r = []; B = np.asarray(fit(base, P), float)
    for q in S.UP: S.up(*q, 0)
    for w in map(tuple, vids):
        S.up(*w, .85); q, _ = rend(f'{out}/work/{shape}-{w[0]}-{w[1]}.exr', max(24, spp // 3)); S.up(*w, 0); full = np.asarray(fit(O.look(Q + q, Z, *C, A, T, wet=False, grain=0), P), float); d = np.clip((full - B) / np.maximum(255 - B, 4), 0, 1) * 255
        d *= np.clip((d.max(2) - 1.5) / 4, 0, 1)[..., None]; m = blur((d.max(2) > 6).astype(float), 5) > .06; y, x = np.nonzero(m)
        if len(y) < 30: print('nothing to see', w); continue
        y0, y1, x0, x1 = y.min() // 4 * 4, min(d.shape[0], (y.max() + 8) // 4 * 4), x.min() // 4 * 4, min(P, (x.max() + 8) // 4 * 4); r.append((d[y0:y1, x0:x1], int(x0), int(y0)))
        print('window', w, x1 - x0, y1 - y0, flush=True)
    X = Y = h = 0; at = [None] * len(r)
    for i in sorted(range(len(r)), key=lambda i: -r[i][0].shape[0]):
        a = r[i][0]
        if X + a.shape[1] > P: X, Y, h = 0, Y + h + 4, 0
        at[i] = [X, Y, a.shape[1], a.shape[0], r[i][1], r[i][2]]; X += a.shape[1] + 4; h = max(h, a.shape[0])
    sh = np.zeros(((Y + h + 3) // 4 * 4, P, 3), np.uint8)
    for (a, *_), (x, y, w, h, *_) in zip(r, at): sh[y:y + h, x:x + w] = a
    Image.fromarray(sh).resize((P * 3 // 4, sh.shape[0] * 3 // 4), Image.LANCZOS).save(f'{out}/hs-agency-{n2}.webp', quality=88, method=6); json.dump(at, open(f'{out}/{shape}.json', 'w')); print('glow', len(at), flush=True)
    for q, v in keep.items(): S.UP[q].color[3] = v
    V, VH = (1080, 2348) if shape == 'tall' else (2400, 1250); p = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s {W}x{H} -r {FPS} -i - -vf scale={V}:{VH}:flags=lanczos,format=yuv420p -c:v libx264 -preset slow -crf 23 -maxrate 4M -bufsize 8M -movflags +faststart -an {out}/hs-agency-{n1}.mp4'.split(), stdin=subprocess.PIPE)
    with Pool(int(os.environ.get('POOL', 4))) as po:
        for b in po.imap(one, range(8 * FPS), 2): p.stdin.write(b)
    p.stdin.close(); p.wait(); print('loop', flush=True)
