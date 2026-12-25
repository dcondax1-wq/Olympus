"""Home hero 'Summit': the last picture of the pink ASCENT film as a seamless loop (docs/HOME_WAVE_1225.md, lane h-home-a).
Same mountain, camera, light and colours as the film at 5 s after the drop; no title. Every motion closes on itself after T seconds:
rings make whole turns, snow and embers whole lives, aurora / cloud / camera sway round and back (mount_loop.ispc).
usage: loop_home.py W H fps spp f0 f1 out.mkv   |   loop_home.py W H still spp out.png [t ...]"""
import ctypes as C, math, os, subprocess, sys
import numpy as np
import film as F, looks as L
from film import *
T, U0 = 8.0, 5.0; TT = T_OUT + U0; KEEP = .70
LL = C.CDLL(os.path.join(HERE, 'libmount_loop.so')); w0 = 2 * math.pi / T
def osc(t, ph=0): return math.sin(w0 * t + ph) / w0
def cam(t):
    top = mount_data()['top']; k = 1 + .030 * (U0 - 1.2); an = math.radians(lerp(-38, -14, k) + .8 * U0 + .55 * math.sin(w0 * t)); D = lerp(3.4, 17.6, k) + .05 * math.cos(w0 * t); y = lerp(top[1] + .9, top[1] - .9, k)
    return look(np.array([top[0] + math.sin(an) * D, y, top[2] - math.cos(an) * D]), np.array([top[0], lerp(top[1] + .55, top[1] - 1.05, k), top[2]]))
def scene(t, W, H, spp, sh, rgb, dep):
    d = mount_data(); w = Mt(); a, b = cam(t - sh / 2), cam(t + sh / 2)
    for n, v in zip(('p0', 'r0', 'u0', 'f0', 'p1', 'r1', 'u1', 'f1'), (*a, *b)): set3(getattr(w, n), v)
    w.tany = math.tan(math.radians(47) / 2); w.tanx = w.tany * W / H; w.hm, w.hn, w.hext, w.hmax = d['h'].ctypes.data, HN, HEXT, float(d['h'].max()) + .02; w.nt, w.ntn = d['n'].ctypes.data, 1024; w.time = t
    core = d['top'] + [0, .62, 0]; set3(w.core, core); set3(w.ccol, (.52, .30, 1.0)); w.cpow = 17; w.scan, w.scanw, w.scanb = 9, .62, 0
    w.aur = 1.25; w.fogy, w.fogd = 2.75, 1.7; set3(w.fogc, (.021, .018, .058)); set3(w.vio, VIO); set3(w.ice, ICE); set3(w.teal, TEAL); w.star = .8; w.air = .0006; set3(w.moon, (.42, .58, 1.0)); w.moonp = .62
    R = []
    for i, (r, wd, c, br, tilt, az, turns) in enumerate([(1.02, .0085, VIO, 13, .62, .5, 3), (1.46, .0060, ICE, 11, -.50, 2.2, -2)]):
        z = az + TT * .06 + .06 * osc(t, i); n = unit(np.array([math.sin(tilt) * math.cos(z), math.cos(tilt), math.sin(tilt) * math.sin(z)])); a1 = unit(np.cross(n, [0, 0, 1.0])); R += [*a1, *np.cross(n, a1), r, wd, *c, br, (t * turns * w0 + i * 2) % (2 * math.pi), 2.0, 0, 0]
    ring = np.array(R, FP); w.nring, w.ring = 2, ring.ctypes.data; fm = np.zeros((1, 1), FP)
    LL.render_mount(C.byref(w), W, H, spp, C.c_uint32(int(round(t * 60)) + 5), ptr(rgb), ptr(dep)); w.apert, w.focus = 0.0, 10.0
    dots(rgb, dep, fm, core[None], np.array([.075]), np.array([[26., 17., 44.]]), t, sh, w, W, H, cam, coc=False)
    g = np.random.default_rng(8); n = 240; A, Rr, Y, Q = g.uniform(0, 6.283, n), g.gamma(2.0, .55, n) + .2, g.uniform(-2.5, 6.5, n), g.uniform(.3, 1, n); ph = g.random(n)
    def pos(tt): l = (tt / T + ph) % 1; q = Y - 2 + l * T * .55 * Q; an = A + l * T * .35 * Q; return core + np.stack([np.cos(an) * Rr, q - 1.0, np.sin(an) * Rr], 1), l
    (P0, l0), (P1, l1) = pos(t - sh / 2), pos(t + sh / 2); P1 = np.where((l1 < l0)[:, None], P0, P1); al = np.sin(np.pi * l0)**.7
    dots(rgb, dep, fm, P0, np.full(n, .0085), np.outer(Q * al * 1.3 / (1 + np.linalg.norm(P0 - core, axis=1)**2 * .10), VIO * 6 + ICE * 1.5), t, sh, w, W, H, cam, P1, coc=False)
    q0, ph2, sp_, sd = spindrift(); cyc = np.maximum(1, np.round(.26 * sp_ * T)) / T
    def drift(tt): a = (ph2 + tt * cyc) % 1; return q0 + np.stack([a * 1.9 * sp_ + .10 * np.sin(tt * 3 * w0 + sd * 40), .05 + a * .34 * (.4 + sd) + .06 * np.sin(tt * 2 * w0 + sd * 70), -a * .7 + .10 * np.cos(tt * 2 * w0 + sd * 55)], 1), a
    (S0, a0), (S1, a1_) = drift(t - sh / 2), drift(t + sh / 2); S1 = np.where((a1_ < a0)[:, None], S0, S1); al = np.sin(np.pi * a0)**1.3 * (.25 + .75 * sd) / (.22 + np.linalg.norm(S0 - core, axis=1)**1.6 * .30)
    dots(rgb, dep, fm, S0, .0034 + .0050 * sd**3, np.outer(al, np.array([.62, .50, 1.35]) * 1.7), t, sh, w, W, H, cam, S1, coc=False)
    x, y, z = project(core[None], cam(t), w.tanx, w.tany, W, H); return float(x[0]), float(y[0])
def frame(t, W, H, spp, sh, grain=.004):
    f = C.c_float; t = t % T; rgb, dep, _ = buffers(W, H); sx, sy = scene(t, W, H, spp, sh, rgb, dep); rgb[~np.isfinite(rgb)] = 0; fl = np.zeros(3, FP)
    out, lg = np.zeros((H, W, 3), np.uint16), np.zeros((3, H, W), np.uint16); seed = C.c_uint32(int(round(t * 60)) + 1)
    LP.finish(ptr(rgb), W, H, f(1.55), f(.46), f(.30), f(sx), f(sy), f(.32), f(grain), f(1), ptr(fl), seed, None, f(0), ptr(out), f(lens(TT)), f(hk_(TT)), None, ptr(lg))
    M = np.ascontiguousarray(L.matrix('synth')); LP.grade(ptr(lg), W, H, ptr(M), f(1), f(hk_(TT)), f(grain), seed, ptr(out), None); return out[:int(H * KEEP) // 2 * 2]
if __name__ == '__main__':
    W, H = int(sys.argv[1]), int(sys.argv[2]); spp = int(sys.argv[4])
    if sys.argv[3] == 'still':
        ims = [(frame(float(t), W, H, spp, .55 / 60) >> 8).astype(np.uint8) for t in (sys.argv[6:] or ['0'])]; Image.fromarray(np.concatenate(ims, 1)).save(sys.argv[5]); sys.exit()
    fps, a, b, out = int(sys.argv[3]), int(sys.argv[5]), int(sys.argv[6]), sys.argv[7]; h = int(H * KEEP) // 2 * 2
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{W}x{h}', '-r', str(fps), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le', '-c:v', 'libx264', '-profile:v', 'high10', '-preset', 'veryfast', '-crf', '8', '-threads', '1', out], stdin=subprocess.PIPE)
    for i in range(a, b): p.stdin.write(frame(i / fps, W, H, spp, .55 / fps).tobytes())
    p.stdin.close(); sys.exit(p.wait())
