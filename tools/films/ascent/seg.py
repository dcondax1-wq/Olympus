"""seg.py W H fps spp f0 f1 out.mkv : frames f0..f1-1 (at fps) into a near-lossless 10-bit clip"""
import subprocess, sys
import film as F
W, H, fps, spp, a, b = map(int, sys.argv[1:7]); out = sys.argv[7]; q = sys.argv[8] if len(sys.argv) > 8 else '10'
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le', '-c:v', 'libx264', '-profile:v', 'high10', '-preset', 'veryfast', '-crf', q, '-threads', '1', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', out], stdin=subprocess.PIPE)
for i in range(a, b): p.stdin.write(F.render(i / fps, W, H, spp if i / fps < F.T_IN else max(4, spp * 3 // 4), sh=.55 / fps).tobytes())
p.stdin.close(); sys.exit(p.wait())
