"""MONEY home screen hero (renaissance/money.html): the last picture of money.py, still standing. 8 s, first frame = last frame.
The camera never moves, so money.js can draw the live ring of light round the coin: it reads CX, CY_, R printed by `python3 money_hs.py`
(centre and radius of the coin as parts of the picture's width). The coin sways 5 degrees; one light crosses the engraving once a loop."""
import money as M
from kit import *
DUR = 8.0; W0, H0 = 1206, 1626; FOVY = 30.25; EYE, AT = (0, 1.30, -9.0), (0, .38, 0)
def cam(t): return look(EYE, AT, 0)
def ang(t): return math.radians(-1 + 5 * math.sin(2 * math.pi * t / DUR))
def render(t, W, H, spp, sh):
    c = cam(t); F = Frame(t, W, H, spp, sh, cam, FOVY, 9.0, 0.0); F.p.nx = M.N; F.arr(A=M.REL); F.p.time = 0.0   # still water: the loop closes
    F.set('coin', a0=ang(t - sh / 2), a1=ang(t + sh / 2), tilt=0.0, cy=1.0, ice=(.13, .52, 1.0), vio=(.42, .08, 1.0), key=1.15, strip=lerp(-1.6, 1.8, (t / DUR) % 1), rough=.030, relief=4.2, neon=1.0, sx=1.0)
    F.trace('coin'); return F.finish(1.0, 1.5, .42, grain=.004)
if __name__ == '__main__':
    F = Frame(0, W0, H0, 1, 0, cam, FOVY, 9.0); P = np.array([[0, 1, -.092], [1, 1, -.092], [0, 0, -.092]], float); x, y, z = F.project(P, F.cm)
    print('CX', round(x[0] / W0, 4), 'CY', round(y[0] / W0, 4), 'R', round((x[1] - x[0]) / W0, 4), 'floor', round(y[2] / W0, 4))
