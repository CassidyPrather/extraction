"""Sounds nobody recorded, made from noise and sines. python3 tools/sounds.py (from lowwater/)
What somebody did record is in ../assets/audio; tools/pack.gd says which."""
import os, subprocess, numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve
SR = 44100; rng = np.random.default_rng(1); os.makedirs('build/snd', exist_ok=True); [os.remove(f'build/snd/{f}') for f in os.listdir('build/snd')]
T = lambda s: np.arange(int(s * SR)) / SR
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f): return sosfilt(butter(2, f, fs=SR, output='sos'), x)
def hall(x, s=2.5, wet=.5, dark=2500):
    n = int(s * SR); ir = lp(rng.normal(size=n), dark) * np.exp(-np.arange(n) / SR * 5 / s); ir /= np.sqrt((ir ** 2).sum())
    y = fftconvolve(np.r_[x, np.zeros(n)], ir); return np.r_[x, np.zeros(len(y) - len(x))] + y * wet
# Outdoors there is no hall: only the far side answers, late and dull. (seconds, level, low-pass)
def air(x, back=((.09, .10, 3000), (.21, .07, 2200), (.37, .04, 1500))):
    y = np.r_[x, np.zeros(int((back[-1][0] + .05) * SR))]
    for d, g, c in back: i = int(d * SR); y[i:i + len(x)] += lp(x, c)[:len(y) - i] * g
    return y
def save(n, x, g=.85): wavfile.write(f'build/snd/{n}.wav', SR, (np.clip(x / np.abs(x).max() * g, -1, 1) * 32767).astype('int16'))
def saw(f, k=24, roll=1.2): 
    p = 2 * np.pi * np.cumsum(f) / SR; return sum(np.sin(p * i + i * i) / i ** roll for i in range(1, k))
# the dam's horn: two low notes, heard down a valley
t = T(5.5); e = np.clip(t / .35, 0, 1) * np.clip((5.2 - t) / .6, 0, 1); f = 73 * (1 - .04 * np.exp(-t * 5))
save('horn', air(lp(saw(f + .3 * np.sin(5 * t)) + .8 * saw(f * 1.335), 1300) * e, ((.31, .30, 800), (.83, .22, 600), (1.55, .13, 450), (2.3, .07, 350))))
# a Heron calls: hollow, rising, nearly a bird
def call(a, b, s, g=6): t = T(s); f = a + (b - a) * np.clip(t / s * 1.2, 0, 1) ** 1.6 + 7 * np.sin(2 * np.pi * g * t); return (np.sin(2 * np.pi * np.cumsum(f) / SR) + .5 * np.sin(4 * np.pi * np.cumsum(f) / SR + 1) + .25 * saw(f / 2, 9)) * np.sin(np.pi * np.clip(t / s, 0, 1)) ** .6
save('heron_see', air(np.r_[call(310, 520, .5), np.zeros(3000), call(330, 760, .9, 11)]))
save('heron_idle', air(np.r_[call(180, 150, 1.1, 4), np.zeros(9000), call(150, 168, .7, 4)]))
save('heron_hurt', air(np.r_[call(900, 340, .55, 23), call(420, 160, 1.2, 17)]))
t = T(2.6); save('heron_down', air(saw(220 * (28 / 220) ** np.clip(t / 2.0, 0, 1), 16) * np.exp(-t * .9) * np.clip(t / .03, 0, 1) * np.clip((2.6 - t) / .8, 0, 1)))
# a broken joint letting its steam go
t = T(2.6); r_ = np.random.default_rng(9); n = r_.normal(size=len(t)); save('hiss', (bp(n, 2600, 9000) * (1 + .25 * lp(r_.normal(size=len(t)), 14) * 20) + .35 * bp(n, 700, 2600)) * np.clip(t / .006, 0, 1) * (np.exp(-t * 5) + .45 * np.exp(-t * 1.3)) * np.clip((2.6 - t) / .8, 0, 1), .6)
# the lens winds up while it is looking at you: a second and a half is a whole number of every wave in it
t = T(1.5); save('lens', np.sin(2 * np.pi * 440 * t) * (.6 + .4 * np.sin(2 * np.pi * 8 * t)) + .4 * np.sin(2 * np.pi * 662 * t), .5)
# the lake catches you: a wall of water comes, breaks over your head, and then you are under it
t = T(5.0); n = rng.normal(size=len(t)); k = 1 / (1 + np.exp(-(t - 1.15) * 9))          # above, then below
x = (bp(n, 300, 6000) * .8 + lp(n, 300) * 2.2) * np.clip(t / .9, 0, 1) ** 2 * (1 - k) + lp(lp(n, 260), 260) * 4 * k * np.exp(-np.clip(t - 1.2, 0, 9) * .8)
for _ in range(46): i = int(rng.uniform(1.15, 3.6) * SR); u = T(rng.uniform(.05, .13)); f = rng.uniform(150, 520); x[i:i + len(u)] += np.sin(2 * np.pi * f * (1 + 2 * u) * u) * np.exp(-u * 30) * np.clip(u * 200, 0, 1) * rng.uniform(.1, .5)
save('swept', np.tanh(x * .9) * np.clip((5 - t) / 1.2, 0, 1))
# a heavy thing sets down: the ground's note, and the knock of what it is made of
t = T(1.2); n = rng.normal(size=len(t)); save('thud', (lp(n, 260) * np.exp(-t * 16) * 3 + np.sin(2 * np.pi * 58 * t) * np.exp(-t * 9) + bp(n, 300, 2400) * np.exp(-t / .012) * 1.6 + sum(a * np.sin(2 * np.pi * f * t + f) * np.exp(-t / d) for f, a, d in ((143, .7, .09), (261, .6, .06), (407, .4, .045), (688, .25, .03)))) * np.clip(t / .001, 0, 1))
def strike(f, s, ps, d): t = T(s); return sum(a * np.sin(2 * np.pi * f * r * t + r) * np.exp(-t * d * q) for r, a, q in ps) * np.clip(t * 900, 0, 1)
# The church bell. It is 1.25 m across, so it strikes near E4, which is in the key of the tunes.
# (ratio, level, seconds to die), as measured on real ones; each partial is a pair, not quite in tune.
B = ((.5, .30, 20), (1, .55, 13), (1.186, 1, 12), (1.5, .35, 6), (2, .75, 5), (2.02, .30, 4), (2.51, .30, 3.5), (2.98, .55, 4), (3.08, .28, 3.5), (4.10, .50, 3.0), (5.33, .40, 2.6), (6.68, .30, 2.2), (8.06, .28, 1.8), (8.30, .20, 1.8), (10.5, .18, 1.3), (12.6, .12, .9))
t = T(14); n = rng.normal(size=len(t)); x = 2.4 * bp(n, 1500, 7000) * np.exp(-t / .007) + .8 * bp(n, 500, 1800) * np.exp(-t / .018)
for i, (r, a, d) in enumerate(B): x += a * np.exp(-6.91 * t / (d * 1.2)) * (np.sin(2 * np.pi * 329.6 * r * t + i) + .45 * np.sin(2 * np.pi * (329.6 * r + .35 + .22 * i) * t + 2 * i))
save('churchbell', air(x * np.clip(t / .0008, 0, 1) * np.clip((14 - t) / 1.5, 0, 1), ((.13, .16, 3000), (.34, .10, 2000), (.8, .06, 1200))))
save('tick', np.r_[strike(2100, .05, ((1, 1, 1), (1.7, .6, 1)), 120), np.zeros(int(.30 * SR)), strike(1750, .05, ((1, 1, 1), (1.7, .6, 1)), 120), np.zeros(int(.30 * SR))], .35)
# brighter the harder it is blown, which is what makes it brass: the bell lets everything out up to a kilohertz or so
def brass(f, s):
    t = T(s); e = np.clip(t / .05, 0, 1) ** .7 * np.clip((s - t) / .14, 0, 1); p = 2 * np.pi * np.cumsum(f * (1 + .006 * np.sin(2 * np.pi * 5.4 * t) * np.clip(t * 2 - .4, 0, 1) - .02 * np.exp(-t / .025))) / SR
    tone = lambda c: sum(np.sin(p * i + i * i) * (f * i / (f * i + 200)) / (1 + (f * i / c) ** 2.4) for i in range(1, 25))
    return (tone(600) * e + tone(1500) * e ** 3 * (.75 + .25 * np.exp(-t / .12)) + bp(rng.normal(size=len(t)), 900, 5000) * .15 * np.exp(-t / .02)) * np.clip(t / .004, 0, 1)
for i, f in enumerate((233.1, 349.2, 466.2, 587.3)): save(f'cornet_{i + 1}', air(brass(f, 1.1), ((.16, .13, 1800), (.42, .09, 1200), (.95, .05, 800))))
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
    save(f'window_{k + 1}', air(hall(x, 1.1, .16, 5000)), .7)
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
# recorded, and put right: a gun that breaks open in a sixth of a second clacks then, not a third of a second later; a revolver throws no brass; and a shot from down the valley has lost its edge
def rec(p): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'../assets/audio/{p}.ogg', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4').astype(float)
def keep(n, x): save(n, x, np.abs(x).max())
for i in (1, 2, 3):
    x = rec(f'guns/shotgun_open_{i}'); a, b, f = int(.085 * SR), int(.30 * SR) + np.abs(x[int(.30 * SR):]).argmax() - int(.05 * SR), int(.005 * SR); u = np.linspace(0, 1, f); keep(f'open_{i}', np.r_[x[:a], x[a:a + f] * (1 - u) + x[b - f:b] * u, x[b:]])
for i in range(1, 7):
    x = rec(f'lake/shot_{i}'); k = np.clip((np.arange(len(x)) / SR - .45) / .05, 0, 1); keep(f'shot_{i}', x * (1 - k) + lp(lp(x, 3500), 3500) * k); keep(f'far_shot_{i}', lp(lp(rec(f'guns/distant_shot_{i}'), 1100), 1100))
# a small shut book lands: the clap of its cover, the air out from under it, and the pages after
r_ = np.random.default_rng(12); t = T(.42); n = r_.normal(size=len(t))
save('book', bp(n, 500, 3200) * np.exp(-t / .007) * 1.5 + (np.sin(2 * np.pi * 172 * t) + .6 * np.sin(2 * np.pi * 263 * t + 1)) * np.exp(-t / .028) * .8 + bp(n, 900, 5200) * np.clip((t - .035) / .01, 0, 1) * np.exp(-np.clip(t - .035, 0, 9) / .03) * .16)
# and a rubber ball: hollow, and up again
t = T(.34); f = 128 + 95 * np.exp(-t / .02); save('ball', np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .055) + .35 * np.sin(2 * np.pi * np.cumsum(f * 2.72) / SR) * np.exp(-t / .022) + .35 * bp(r_.normal(size=len(t)), 700, 3000) * np.exp(-t / .004))
# a knuckle on a pane: it rattles in its putty
t = T(.30); x = sum(np.sin(2 * np.pi * f * t + f) * np.exp(-t / d) * g for f, d, g in ((610, .030, 1), (1340, .022, .7), (2480, .014, .5), (3910, .009, .35))); b = np.r_[np.zeros(int(.024 * SR)), x][:len(x)]; save('hit_glass', x + .30 * b + .5 * bp(r_.normal(size=len(t)), 1500, 6000) * np.exp(-t / .003))
