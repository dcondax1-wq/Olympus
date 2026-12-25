"""seglog.py W H fps spp f0 f1 out.mkv : frames f0..f1-1 as a 10-bit log master of the light itself (any colour scheme is graded from it later)"""
import subprocess, sys, os
import film as F
W, H, fps, spp, a, b = map(int, sys.argv[1:7]); out = sys.argv[7]; tmp = out + '.tmp.mkv'
if os.path.exists(out): sys.exit(0)                          # a stopped render picks up where it was
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'yuv444p10le', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '6', '-threads', '1', tmp], stdin=subprocess.PIPE)
for i in range(a, b):
    s = i / fps; p.stdin.write(F.shot(s, W, H, spp if F.TAU(s) < F.T_IN else max(4, spp * 3 // 4), sh=.55 / fps, log=True).tobytes())
p.stdin.close(); rc = p.wait()
if rc == 0: os.replace(tmp, out)
sys.exit(rc)
