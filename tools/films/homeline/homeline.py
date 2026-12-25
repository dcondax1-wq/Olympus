"""homeline.py: Home's hero (home-c, 'Day line'): the opening film's LAST picture kept alive. Same mountain, same camera, no title.
Needs the film sources of branch night-1225-film (tools/films/ascent, `bash setup.sh`) next to it.
  python3 homeline.py still W H spp out.png          one picture
  python3 homeline.py seg W H fps spp f0 f1 out.mkv   frames as a near-lossless clip (the loop is LOOP s; frames past it are the overlap)"""
import math, subprocess, sys
import numpy as np
from PIL import Image
import film as F, looks as L
LOOP, T0 = 8.0, F.T_END - 1.35                    # the hold right before the film fades
_cam = F.cam_mount(T0); F.cam_mount = lambda t: _cam     # the camera has arrived: it stays
_unit = F.unit
F.title = lambda t, W, H: None
F.fade_ = lambda t: 1.0
_set = F.LM.render_mount
def _rm(w, W, H, spp, seed, rgb, dep):             # the two comets run whole turns per loop, their planes stay, so the seam is exact
    m = w._obj; n = m.nring * 16; a = np.ctypeslib.as_array((F.C.c_float * n).from_address(m.ring)); u = (m.time - T0) / LOOP
    a[12] = (F_[0] + 2 * math.pi * 3 * u) % (2 * math.pi); a[28] = (F_[1] - 2 * math.pi * 2 * u) % (2 * math.pi)
    a[0:6] = PL[0]; a[16:22] = PL[1]
    return _set(w, W, H, spp, seed, rgb, dep)
F_ = [(T0 * 1.1 * 2) % (2 * math.pi), (T0 * -.85 * 2 + 2) % (2 * math.pi)]; PL = []
for tilt, az in ((.62, .5), (-.50, 2.2)):
    n = _unit(np.array([math.sin(tilt) * math.cos(az + T0 * .06), math.cos(tilt), math.sin(tilt) * math.sin(az + T0 * .06)])); a1 = _unit(np.cross(n, [0, 0, 1.0])); PL.append(np.r_[a1, np.cross(n, a1)])
class _LM: pass
F.LM = _LM(); F.LM.render_mount = _rm
def frame(i, fps, W, H, spp): t = T0 + i / fps; return L.grade(F.render(t, W, H, spp, .55 / 60, log=True), 'synth', t)
if __name__ == '__main__':
    if sys.argv[1] == 'still':
        W, H, spp = map(int, sys.argv[2:5]); Image.fromarray((frame(0, 60, W, H, spp) >> 8).astype(np.uint8)).save(sys.argv[5])
    else:
        W, H, fps, spp, a, b = map(int, sys.argv[2:8])
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le', '-c:v', 'libx264', '-profile:v', 'high10', '-preset', 'veryfast', '-crf', '8', '-threads', '1', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', sys.argv[8]], stdin=subprocess.PIPE)
        for i in range(a, b): p.stdin.write(frame(i, fps, W, H, spp).tobytes())
        p.stdin.close(); sys.exit(p.wait())
