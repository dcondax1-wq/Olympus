"""pictures 611..1210 as one 10 s loop: the last 45 pictures melt into 566..610, the ones just before 611.  mkloop.py DIR W HCROP NAME"""
import subprocess, sys, os, numpy as np
d, W, H, name = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; A, N, B = 611, 600, 45
def rd(n):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{d}/{n:04d}.png', '-vf', f'crop={W}:{H}:0:0', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-'], capture_output=True).stdout
    return np.frombuffer(r, '<u2').reshape(H, W, 3)
C = ['-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv']
enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{W}x{H}', '-r', '60', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '14M', '-bufsize', '14M', '-g', '600', '-keyint_min', '600', '-sc_threshold', '0', '-x264-params', 'aq-mode=3', '-profile:v', 'high', *C, '-an', '-movflags', '+faststart', name + '.mp4'], stdin=subprocess.PIPE)
for i in range(N):
    p = rd(A + i); k = i - (N - B)
    if k >= 0:
        w = (k + 1) / (B + 1); w = w * w * (3 - 2 * w); p = np.rint(p * (1 - w) + rd(A - B + k).astype(np.float32) * w).astype('<u2')
    enc.stdin.write(p.tobytes())
enc.stdin.close(); enc.wait(); print(name, os.path.getsize(name + '.mp4'))
