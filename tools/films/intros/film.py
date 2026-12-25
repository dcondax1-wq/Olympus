"""film.py <name> sheet W H spp out.png t...   |   film.py <name> seg W H fps spp f0 f1 out.mkv"""
import importlib, subprocess, sys
from kit import sheet
if __name__ == '__main__':
    M = importlib.import_module(sys.argv[1]); a = sys.argv[3:]
    if sys.argv[2] == 'sheet': sheet(M.render, int(a[0]), int(a[1]), int(a[2]), a[3], [float(x) for x in a[4:]])
    else:
        W, H, fps, spp, x, y = map(int, a[:6]); p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le', '-c:v', 'libx264', '-profile:v', 'high10', '-preset', 'veryfast', '-crf', '8', '-threads', '1', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', a[6]], stdin=subprocess.PIPE)
        for i in range(x, y): p.stdin.write(M.render(i / fps, W, H, spp, .5 / fps).tobytes())
        p.stdin.close(); sys.exit(p.wait())
