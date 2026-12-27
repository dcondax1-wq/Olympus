"""The Agency's opening film, "One drop": python opening.py still T out.png W H SPP | film OUTFOLDER W H SPP FPS part of"""
import sys, os, math, time, numpy as np, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cy, set as S, post
from mathutils import Matrix
DUR = 7.0; ss = cy.smooth
END, ENDT, FOV1 = np.array([.2, -16.0, 8.6]), np.array([-2.6, 40.0, -6.7]), 49.0
def setup(w, h, spp):
    global END, ENDT, FOV1, cam, DROP, SHOP, ORDER, bead; sc = S.build(w, h, spp, S.near() if w > h else ()); cam = cy.camera(35, 2.0)
    if w > h: END, ENDT, FOV1 = np.array([.9, -7.5, 5.6]), np.array([-5.6, 24.0, 1.9]), 36.0       # the page's wide picture
    cam.data.clip_end = 1000; cam.data.sensor_height = 24; SHOP = S.SH[1]; f = lambda x, y, z: SHOP['fr'](np.array([[x, y, z]], float))[0]
    p = f(-.5, 3.9, 0); DROP = np.array([p[0], p[1], S.HILL * p[1]**2 - .002]); S.drop(DROP, 0); g = np.random.default_rng(8)
    d = [(np.linalg.norm(s['C'][:2] - SHOP['C'][:2]), s['i']) for s in S.SH]; ORDER = {i: 1.05 if i == 1 else 2.55 + 2.35 * (k / len(d))**.8 + g.uniform(-.08, .08) for k, (_, i) in enumerate(sorted(d))}; ORDER.update({2: 2.05, 0: 2.45})      # the two opposite wake first: they lie as a reflection on the shop's glass
    b = S.Batch('bead', cy.glass('water', ior=1.33)); b.ball(lambda L: L, (0, 0, 0), .013, n=20, m=12); bead = b.done(); cy.moving.append(bead)
    global RIM, MOON; RIM = cy.strip(DROP - SHOP['N'] * 3.2 + SHOP['R'] * 1.0 + np.array([0, 0, 1.9]), DROP, 1.6, .35, 1, (.55, .78, 1)); RIM.visible_camera = RIM.visible_glossy = False
    b = S.Batch('moon', S.M['lit']); v = DROP - (DROP + 0); a = f(-.50, 5.05, .42 - SHOP['C'][2] + DROP[2]); r = (DROP - a) * [1, 1, -1]; b.ball(lambda L: L, DROP + r / np.linalg.norm(r) * 3.0, .085, n=32, m=20); MOON = S.lamp_obj('moon', b, (.80, .91, 1)); MOON.visible_camera = MOON.visible_diffuse = False
    return sc
def pose(t):
    f = lambda x, y, z: SHOP['fr'](np.array([[x, y, z]], float))[0]
    a = f(-.50, 5.05, .42 - SHOP['C'][2] + DROP[2]); b = f(-.45, 7.4, 1.5); k = ss(1.2, 5.9, t); e = min(t, 1.6) * .05
    p0 = a + (DROP - a) * e; p1 = b
    m = ss(1.0, 3.6, t); p = p0 + (p1 - p0) * m * (1 - k) ; p = p * (1 - k) + END * k + np.array([-1.2, 0, .5]) * math.sin(math.pi * k)**2
    u = ss(1.25, 3.3, t); at = (DROP + (SHOP['N'] * -.10)) * (1 - u) + f(0, 0, 1.9) * u; v = ss(2.4, 5.8, t); at = at * (1 - v) + ENDT * v
    far = np.linalg.norm(f(0, 0, 1.5) - p); near = np.linalg.norm(DROP - p); cy.aim(cam, p, at, 0, near + (far * .97 - near) * ss(1.0, 2.2, t)); f0 = 46 if FOV1 > 40 else 34; fov = f0 + (FOV1 - f0) * k; cam.data.lens = 12 / math.tan(math.radians(fov) / 2); cam.data.dof.aperture_fstop = 1.6 + 2.4 * k
    h = 4.9 * (T0 - t)**2 + 1.2 * (T0 - t) if t < T0 else -1; bead.location = DROP + np.array([0, 0, h])
T0, HOLD, LIFT = .62, 6.3, .20
def lights(t):
    out = []; RIM.data.energy = 26 * ss(0, .5, t) * (1 - ss(1.1, 2.4, t)); MOON.color[3] = 14 * ss(.02, .45, t) * (1 - ss(1.5, 2.3, t))
    for s in S.SH: i = s['i']; a = ss(ORDER[i], ORDER[i] + (.7 if i == 1 else .45), t); S.light(i, a); out.append(a)
    g = np.random.default_rng(12)
    for (i, k) in S.UP: r = g.random(); q = g.uniform(.1, .9); o = 1.0 if i in (0, 2) else ORDER[i]; S.up(i, k, (ss(o + q, o + q + .4, t) * g.uniform(.45, 1)) if r < .42 else 0)
    S.drop(DROP, t - T0); return out
def look(q, z, M, tx, ty, a, t, fps=24, wet=True, grain=.006):       # light to picture: mist, rain, film curve
    H, W = z.shape; L = [(p, np.array([.42, .68, 1.0]) * .013, .02, None) for p in S.LAMPS] + [(s['fr'](np.array([[0, .3, 1.9]]))[0], np.array(s['col']) * .005 * v, .5, s['N']) for s, v in zip(S.SH, a) if v > .01]
    fog, tr = post.mist(M, tx, ty, W, H, z, L); q = q * tr[..., None] + fog * .55
    if wet: q = post.ground(q, z, M, tx, ty, S.LAMPS, t, amp=ss(2.0, 4.2, t)); q = post.rain(q, z, M, tx, ty, S.LAMPS, t, sh=.5 / fps, amp=.5 * ss(1.2, 2.6, t) + .7 * ss(3.2, 5.5, t))
    y = np.linspace(0, 1, H)[:, None, None]; q = q * (1 + LIFT * ss(4.0, 6.0, t) * np.clip((y - .55) / .25, 0, 1))        # the near road, lighter at the end: on a phone it went to plain black
    return post.finish(q, t, ss(-.05, .45, t), 1.5, grain=grain)
def picture(t, out, fps=24):
    a = lights(t); sc = bpy.context.scene; r = sc.render; W, H = r.resolution_x, r.resolution_y; tmp = out + '.exr'; k = 0
    if t >= HOLD:                                       # the last picture: nothing moves but the rain, so all of these share one clean render (no flicker)
        tmp = os.path.join(os.path.dirname(out), f'hold-{W}.exr')
        if not os.path.exists(tmp): n = sc.cycles.samples; sc.cycles.samples = n * 2; k = cy.shoot(pose, HOLD, tmp + '.tmp.exr', 0, fps); os.replace(tmp + '.tmp.exr', tmp); sc.cycles.samples = n
    else: k = cy.shoot(pose, t, tmp, .35, fps)
    pose(t); bpy.context.view_layer.update(); M = np.array(cam.matrix_world); ty = 12 / cam.data.lens; tx = ty * W / H; q, z = post.read(tmp)
    look(q, z, M, tx, ty, a, t, fps).save(out + '.png'); os.replace(out + '.png', out); t >= HOLD or os.remove(tmp); return k
if __name__ == '__main__':
    A = sys.argv
    if A[1] == 'still':
        sc = setup(int(A[4]), int(A[5]), int(A[6])); bd = [float(v) for v in os.environ.get('CROP', '').split(',') if v]        # CROP=x0,y0,x1,y1 (0..1, from below): only a part, for a look at true pixels
        if bd: r = sc.render; r.use_border = True; r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = bd
        [print(t, round(picture(float(t), A[3].replace('%', t))), 's', flush=True) for t in A[2].split(',')]
    else:
        D, w, h, spp, fps, i0, of = A[2], *map(int, A[3:9]); os.makedirs(D, exist_ok=True); setup(w, h, spp)
        for i in range(i0, round(DUR * fps), of):
            f = f'{D}/{i:04d}.png'
            if not os.path.exists(f): print(i, round(picture(i / fps, f), 1), flush=True)
