"""Sounds the library doesn't have, made from noise and sines. python3 tools/sounds.py (from lowwater/)"""
import os, numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve
SR = 44100; rng = np.random.default_rng(1); os.makedirs('build/snd', exist_ok=True)
T = lambda s: np.arange(int(s * SR)) / SR
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f): return sosfilt(butter(2, f, fs=SR, output='sos'), x)
def hall(x, s=2.5, wet=.5, dark=2500):
    n = int(s * SR); ir = lp(rng.normal(size=n), dark) * np.exp(-np.arange(n) / SR * 5 / s); ir /= np.sqrt((ir ** 2).sum())
    y = fftconvolve(np.r_[x, np.zeros(n)], ir); return np.r_[x, np.zeros(len(y) - len(x))] + y * wet
def loop(x, s=1.0):
    n = int(s * SR); w = np.linspace(0, 1, n); y = x[n:].copy(); y[-n:] = y[-n:] * np.sqrt(1 - w) + x[:n] * np.sqrt(w); return y
def save(n, x, g=.85): wavfile.write(f'build/snd/{n}.wav', SR, (np.clip(x / np.abs(x).max() * g, -1, 1) * 32767).astype('int16'))
def saw(f, k=24, roll=1.2): 
    p = 2 * np.pi * np.cumsum(f) / SR; return sum(np.sin(p * i + i * i) / i ** roll for i in range(1, k))
# the dam's horn: two low notes, heard down a valley
t = T(5.5); e = np.clip(t / .35, 0, 1) * np.clip((5.2 - t) / .6, 0, 1); f = 73 * (1 - .04 * np.exp(-t * 5))
save('horn', hall(lp(saw(f + .3 * np.sin(5 * t)) + .8 * saw(f * 1.335), 900) * e, 5, 1.3, 900))
# a Heron calls: hollow, rising, nearly a bird
def call(a, b, s, g=6): t = T(s); f = a + (b - a) * np.clip(t / s * 1.2, 0, 1) ** 1.6 + 7 * np.sin(2 * np.pi * g * t); return (np.sin(2 * np.pi * np.cumsum(f) / SR) + .5 * np.sin(4 * np.pi * np.cumsum(f) / SR + 1) + .25 * saw(f / 2, 9)) * np.sin(np.pi * np.clip(t / s, 0, 1)) ** .6
save('heron_see', hall(np.r_[call(310, 520, .5), np.zeros(3000), call(330, 760, .9, 11)], 2.2, .5))
save('heron_idle', hall(np.r_[call(180, 150, 1.1, 4), np.zeros(9000), call(150, 168, .7, 4)], 3, .7, 1500))
save('heron_hurt', hall(np.r_[call(900, 340, .55, 23), call(420, 160, 1.2, 17)], 2, .5))
t = T(1.6); save('heron_down', hall(np.r_[saw(np.linspace(220, 28, len(t)), 16) * np.exp(-t * .8)], 3, .6, 1200))
# the lens winds up while it is looking at you
t = T(2.0); save('lens', loop(np.sin(2 * np.pi * 440 * t) * (.6 + .4 * np.sin(2 * np.pi * 8 * t)) + .4 * np.sin(2 * np.pi * 662 * t), .5), .5)
# water
n = rng.normal(size=int(13 * SR)); sw = .7 + .3 * np.sin(2 * np.pi * T(13) / 6)
save('roar', loop(lp(n, 420) * 1.6 + bp(n, 500, 2600) * .35 * sw, 2.0), .8)
x = np.zeros(int(9 * SR))
for _ in range(60):
    i = rng.integers(0, len(x) - 9000); t = T(rng.uniform(.05, .16)); f = rng.uniform(260, 700); y = np.sin(2 * np.pi * f * (1 + t * 2.2) * t) * np.exp(-t * 38) * np.clip(t * 300, 0, 1) * rng.uniform(.2, 1); x[i:i + len(y)] += y
save('lap', loop(x + bp(rng.normal(size=len(x)), 200, 900) * .05 * (.5 + .5 * np.sin(2 * np.pi * T(9) / 3)), 1.0), .6)
t = T(.8); save('splash', bp(rng.normal(size=len(t)), 300, 5000) * np.exp(-t * 7) * np.clip(t * 90, 0, 1) + .5 * np.sin(2 * np.pi * (180 + 500 * t) * t) * np.exp(-t * 14))
t = T(.5); save('rope', bp(rng.normal(size=len(t)), 700, 3200) * np.sin(np.pi * t / .5) ** 2 * (.6 + .4 * np.sign(np.sin(2 * np.pi * 34 * t))), .5)
t = T(1.2); save('thud', lp(rng.normal(size=len(t)), 260) * np.exp(-t * 16) * 3 + np.sin(2 * np.pi * 58 * t) * np.exp(-t * 9))
def strike(f, s, ps, d): t = T(s); return sum(a * np.sin(2 * np.pi * f * r * t + r) * np.exp(-t * d * q) for r, a, q in ps) * np.clip(t * 900, 0, 1)
B = ((.5, .5, .4), (1, 1, 1), (1.19, .7, 1.3), (1.5, .5, 1.6), (2, .8, 1.5), (2.74, .4, 2.6), (4.1, .25, 4))
save('handbell', strike(1180, 1.6, ((1, 1, 1), (2.76, .6, 1.8), (5.4, .35, 3)), 3.0))
save('churchbell', hall(strike(196, 7, B, .55), 4, .5))
save('tick', np.r_[strike(2100, .05, ((1, 1, 1), (1.7, .6, 1)), 120), np.zeros(int(.45 * SR)), strike(1750, .05, ((1, 1, 1), (1.7, .6, 1)), 120), np.zeros(int(.45 * SR))], .35)
def brass(f, s): t = T(s); e = np.clip(t / .06, 0, 1) * np.clip((s - t) / .12, 0, 1); v = f * (1 + .006 * np.sin(2 * np.pi * 5.4 * t) * np.clip(t * 2, 0, 1)); return lp(saw(v, 18, .9), 600 + 1500 * .7) * e
for i, f in enumerate((233.1, 293.7, 349.2, 466.2)): save(f'cornet_{i + 1}', hall(brass(f, 1.1), 2, .3))
# a music-box tune for a window lighting: five endings, each a bit fuller than the last
def box(f, s=2.2): return strike(f, s, ((1, 1, 1), (2.0, .25, 1.6), (5.8, .18, 5)), 2.4)
N = dict(G4=392, A4=440, B4=493.9, D5=587.3, E5=659.3, Fs5=740, G5=784, A5=880, B5=987.8, D6=1174.7, D4=293.7, G3=196, E4=329.6, C5=523.3, C4=261.6)
tune = [('D5', 0), ('G5', 1), ('A5', 2), ('B5', 3), ('A5', 4.5), ('G5', 5), ('E5', 6), ('D5', 8), ('E5', 9), ('G5', 10), ('A5', 11), ('G5', 13)]
bass = [('G3', 0), ('D4', 1), ('B4', 2), ('C4', 3), ('E4', 4), ('G4', 5), ('C4', 6), ('G4', 7), ('G3', 8), ('D4', 9), ('C4', 10), ('E4', 11), ('G3', 12), ('D4', 13), ('G4', 14)]
for k in range(5):
    x = np.zeros(int(12 * SR))
    def put(n, b, g, f=1): i = int(b * .46 * SR); y = box(N[n] * f) * g; x[i:i + len(y)] += y[:len(x) - i]
    for n, b in tune: put(n, b, 1)
    if k >= 1: [put(n, b, .5) for n, b in bass]
    if k >= 2: [put(n, b + .5, .22, 2) for n, b in tune[::2]]
    if k >= 3: [put(n, b, .3, .5) for n, b in tune]
    if k >= 4: [put(n, b + .25, .2, 2) for n, b in bass]
    save(f'window_{k + 1}', hall(x, 3, .35, 5000), .7)
# a slow pad for the ride down
def pad(notes, s=16):
    t = T(s); x = 0
    for n in notes:
        for d in (-.35, .3): x = x + lp(saw(np.full(len(t), n + d), 10, 1.5), 900) * (.7 + .3 * np.sin(2 * np.pi * t / s * rng.integers(1, 4) + rng.random() * 6))
    return x * np.clip(t / 5, 0, 1) * np.clip((s - t) / 5, 0, 1)
seq = [(98, 146.8, 196, 246.9, 293.7), (82.4, 164.8, 196, 246.9, 370), (65.4, 130.8, 196, 293.7, 329.6), (73.4, 146.8, 220, 293.7, 370), (65.4, 130.8, 196, 246.9, 329.6), (98, 146.8, 196, 293.7, 440)]
x = np.zeros(int((6 * 11 + 16) * SR))
for i, c in enumerate(seq): p = pad(c); j = int(i * 11 * SR); x[j:j + len(p)] += p
for i, (n, b) in enumerate(tune[:8]): y = box(N[n] * .5, 4) * 3; j = int((14 + b * 5.2) * SR); x[j:j + len(y)] += y
save('descent', hall(x, 5, .5, 2500), .6)
print(sorted(os.listdir('build/snd')))
# gulls: a mew that jumps up and falls away, the laughing call, and a short bark
def mew(lo, top, end, s, rough=.25):
    t = T(s); u = t / s; f = np.where(u < .16, lo + (top - lo) * np.sin(u / .16 * np.pi / 2), top + (end - top) * np.clip((u - .16) / .84, 0, 1) ** 1.35) * (1 + .010 * np.sin(2 * np.pi * 27 * t + rng.uniform(0, 6)) + .006 * np.cumsum(rng.normal(size=len(t))) / 90)
    p = 2 * np.pi * np.cumsum(f) / SR; x = sum(a * np.sin(p * (i + 1) + i) for i, a in enumerate((.55, 1, .8, .55, .3, .22, .12, .07))); x = x * (1 - rough + rough * np.sin(p / 2)) + bp(rng.normal(size=len(t)), 1800, 5200) * .10
    return (bp(x, 900, 3600) + .35 * x) * np.clip(u / .05, 0, 1) * np.clip((1 - u) / .35, 0, 1) ** .8
gap = lambda s: np.zeros(int(s * SR))
laugh = lambda n, top: np.concatenate([q for i in range(n) for q in (mew(640, top * (1 - .025 * i), 700, .30 - .008 * i, .32) * (1 - .06 * i), gap(.05 + .006 * i))])
for i, x in enumerate((np.r_[mew(560, 1050, 640, .85), gap(.16), mew(600, 1120, 660, .62), gap(.10), laugh(7, 1130)], np.r_[mew(620, 1180, 690, .70), gap(.35), mew(600, 1100, 650, .85)], laugh(5, 1010), mew(590, 1090, 600, 1.0), np.r_[mew(500, 760, 560, .16, .5), gap(.11), mew(500, 780, 540, .17, .5), gap(.13), mew(500, 740, 520, .19, .5)])):
    save(f'gull_{i + 1}', hall(x, 2.6, .35, 3800), .7)
