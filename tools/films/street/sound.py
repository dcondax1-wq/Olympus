"""The 20-second film's own sound, made from nothing: rain, a low room tone, one soft note per light, a phone that buzzes and rings. python sound.py OUT.wav"""
import sys, wave, numpy as np
R = 48000; T = 20.0; n = int(R * T); t = np.arange(n) / R; g = np.random.default_rng(2); L = np.zeros((n, 2)); from scipy.signal import butter, sosfilt, fftconvolve
f = lambda x, a, b=None: sosfilt(butter(2, a if b is None else (a, b), 'low' if b is None else 'band', fs=R, output='sos'), x, axis=0); sm = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(np.clip((x - a) / (b - a), 0, 1))
CUT, ON = 15.0, [3.75, 6.75, 8.55, 9.25, 9.75, 10.35]; out = 1 - .72 * sm(CUT - .02, CUT + .05, t)                      # behind the shop's window the rain is far away
rain = f(g.normal(0, 1, (n, 2)), 500, 7500) * .030 + f(g.normal(0, 1, (n, 2)), 60, 260) * .050
for _ in range(1500): i = g.integers(0, n - 3000); m = 2400; h = g.uniform(1800, 6500); p = g.random(); q = np.sin(2 * np.pi * h * t[:m]) * np.exp(-t[:m] * g.uniform(220, 700)) * g.uniform(.002, .012); rain[i:i + m, 0] += q * p; rain[i:i + m, 1] += q * (1 - p)
L += rain * out[:, None]
pad = sum(a * np.sin(2 * np.pi * h * t + p) for h, a, p in ((55, .5, 0), (82.4, .35, 1), (110, .25, 2), (164.8, .10, .5))) * (.6 + .4 * np.sin(2 * np.pi * .09 * t)); L += (pad * .035 * sm(0, 4, t) * (1 - .6 * sm(CUT - .3, CUT + .3, t)))[:, None]
wet = np.zeros((n, 2))
def note(at, hz, a, pan=.5, dec=1.6, soft=.012):
    i = int(at * R); m = min(n - i, int(4 * R)); x = t[:m]; y = sum(b * np.sin(2 * np.pi * hz * k * x) * np.exp(-x * dec * (1 + .5 * k)) for k, b in ((1, 1), (2, .28), (3, .10), (4.02, .05))) * np.minimum(x / soft, 1) * a; wet[i:i + m, 0] += y * (1 - pan); wet[i:i + m, 1] += y * pan
for at, hz, p in zip(ON, (220, 277.18, 329.63, 415.30, 440, 554.37), (.75, .25, .7, .3, .65, .6)): note(at, hz, .11, p); i = int(at * R); L[i:i + 900] += (f(g.normal(0, 1, 900), 900, 4000) * np.exp(-t[:900] * 260) * .05)[:, None]
for k, hz in enumerate((659.25, 830.6, 880, 1108.7, 1318.5, 1661.2)): note(10.9 + k * .32, hz, .035, .2 + .12 * k, 1.1, .03)
for at in (16.0, 18.2):                                                                                              # buzz on stone and a small bell
    e = sm(at, at + .04, t) * (1 - sm(at + 1.12, at + 1.22, t)); z = np.tanh(3 * np.sin(2 * np.pi * 163 * t)) * .5 + np.sin(2 * np.pi * 326 * t) * .3; L += (f(z * (1 + .3 * np.sin(2 * np.pi * 27 * t)), 120, 1500) * e * .055)[:, None]
    for k, hz in enumerate((1318.5, 1661.2, 1975.5, 1661.2, 1318.5, 1975.5)): note(at + .02 + k * .19, hz, .050, .5, 5.0, .004)
m = int(2.6 * R); ir = g.normal(0, 1, (m, 2)) * np.exp(-t[:m] * 2.4)[:, None]; ir = f(ir, 200, 5200); ir /= np.sqrt((ir**2).sum(0)); L += wet + .55 * np.stack([fftconvolve(wet[:, c], ir[:, c])[:n] for c in (0, 1)], 1)
L *= (sm(0, 1.2, t) * (1 - sm(19.3, 20, t)))[:, None]; L = np.tanh(L * 1.35 / max(np.abs(L).max(), .001) * .32); print('peak', round(float(np.abs(L).max()), 2), 'rms dB', round(20 * float(np.log10(np.sqrt((L**2).mean()))), 1))
w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((L * 32767).astype('<i2').tobytes()); w.close()
