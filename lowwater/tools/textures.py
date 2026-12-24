"""Two small tiling textures: four octaves-bands of soft noise, and cobbles."""
import numpy as np
from PIL import Image
r = np.random.default_rng(5); N = 512
fx = np.fft.fftfreq(N) * N; F = np.hypot(*np.meshgrid(fx, fx))
def band(c, w, s):
    a = np.fft.ifft2(np.fft.fft2(np.random.default_rng(s).normal(size=(N, N))) * np.exp(-(np.log2(np.maximum(F, .5) / c) / w) ** 2) * (F > 0)).real
    a = a.argsort(None).argsort().reshape(N, N) / N ** 2           # flat histogram
    return .5 + (a - .5) * .9
n = np.stack([.65 * band(5, 1.0, 1) + .35 * band(18, 1.2, 2), .6 * band(9, .9, 3) + .4 * band(36, 1.2, 4), .5 * band(14, 1, 5) + .5 * band(60, 1.3, 6), band(3, .8, 7)], -1)
np.save('build/noise.npy', n)
Image.fromarray((np.clip(n, 0, 1) * 255).astype('uint8'), 'RGBA').save('build/noise.png')
# cobbles: jittered rows of rounded stones
from scipy.spatial import cKDTree
g = 24; pts = []; M = N * 2; big = np.tile(n, (2, 2, 1))
for j in range(g):
    for i in range(g): pts.append(((i + .5 * (j % 2) + .5 + r.uniform(-.30, .30)) / g % 1, (j + .5 + r.uniform(-.27, .27)) / g % 1))
pts = np.array(pts); y, x = np.mgrid[0:M, 0:M] / M
d, o = cKDTree(pts, boxsize=1).query(np.stack([x + (big[..., 0] - .5) * .006, y + (big[..., 1] - .5) * .006], -1) % 1, 7)
d = d - (r.uniform(-.24, .24, len(pts)) / g)[o]; k = np.argsort(d, -1); d = np.take_along_axis(d, k, -1); o = np.take_along_axis(o, k, -1); d1, d2 = d[..., 0], d[..., 1]        # big stones crowd small ones
e = np.clip((d2 - d1) * g * 1.9, 0, 1); h = 1 - (1 - e) ** 2.6; h += .10 * big[..., 1]
f2 = np.fft.fftfreq(M) * M; h = np.fft.ifft2(np.fft.fft2(h) * np.exp(-(np.hypot(*np.meshgrid(f2, f2)) / 180) ** 2)).real
gx, gy = np.gradient(h, axis=1) * 9, np.gradient(h, axis=0) * 9
tone = r.random(len(pts))[o[..., 0]]; y, x = np.mgrid[0:N, 0:N] / N
np.clip(gx, -.5, .5, gx); np.clip(gy, -.5, .5, gy)
Image.fromarray((np.stack([.5 - gx, .5 - gy, np.clip(h * (.75 + .35 * tone), 0, 1), tone], -1) * 255).astype('uint8'), 'RGBA').save('build/cobble.png')
# coursed stone: uneven rows of uneven blocks, one texture = 4 m square
def course(seed, rows=9):
    q = np.random.default_rng(seed); ys = np.cumsum(np.r_[0, q.uniform(.7, 1.3, rows)]); ys /= ys[-1]
    H, T = np.zeros((N, N)), np.zeros((N, N))
    wob = (n[..., 0] - .5) * .012; Y, X = (y + wob) % 1, (x + (n[..., 1] - .5) * .010) % 1
    for a, b in zip(ys, ys[1:]):
        k = q.integers(4, 7); xs = np.cumsum(np.r_[0, q.uniform(.6, 1.5, k)]); xs = xs / xs[-1]; off = q.random()
        for c, d in zip(xs, xs[1:]):
            u = (X - c - off) % 1; m = (Y >= a) & (Y < b) & (u < d - c)
            e = np.minimum(np.minimum(Y - a, b - Y), np.minimum(u, d - c - u)) * N / 11
            H[m] = np.clip(e[m], 0, 1) ** .5 * q.uniform(.75, 1); T[m] = q.random()
    return H, T
h, tone = course(3); h = np.fft.ifft2(np.fft.fft2(h + .22 * n[..., 1] + .1 * n[..., 2]) * np.exp(-(F / 110) ** 2)).real
gx, gy = np.clip(np.gradient(h, axis=1) * 5, -.5, .5), np.clip(np.gradient(h, axis=0) * 5, -.5, .5)
Image.fromarray((np.stack([.5 - gx, .5 - gy, np.clip(h * .85, 0, 1), tone], -1) * 255).astype('uint8'), 'RGBA').save('build/ashlar.png')
# grit: what you only see with your nose to it. Tool marks, pits and sand, 80 cm square
q = np.random.default_rng(8); y, x = np.mgrid[0:M, 0:M] / M; soft = lambda a, c: np.fft.ifft2(np.fft.fft2(a) * np.exp(-(np.hypot(*np.meshgrid(f2, f2)) / c) ** 2)).real
hue = lambda c, s: (lambda a: (a - a.mean()) / a.std())(np.fft.ifft2(np.fft.fft2(np.random.default_rng(s).normal(size=(M, M))) * np.exp(-(np.log2(np.maximum(np.hypot(*np.meshgrid(f2, f2)), .5) / c) / .9) ** 2)).real)
P = q.random((1500, 2)); lean = q.normal(0, 1, (1500, 2)) * .5; d, o = cKDTree(P, boxsize=1).query(np.stack([x + hue(40, 21) * .0015, y + hue(40, 22) * .0015], -1) % 1, 1)
at = np.stack([x, y], -1) - P[o]; at -= np.round(at); chip = d * 34 + (at * lean[o]).sum(-1) * 26                  # each blow of the chisel left a shallow, tilted dish
P = q.random((6000, 2)); P = P[hue(5, 29)[(P[:, 1] * M).astype(int), (P[:, 0] * M).astype(int)] * .9 + q.normal(size=6000) * .6 > 1.15]; rad = (q.pareto(1.7, len(P)) + 1) * .0009       # pits keep company
d, o = cKDTree(P, boxsize=1).query(np.stack([x + hue(90, 23) * .0014, y + hue(90, 24) * .0009], -1) % 1, 1)
pit = np.clip(1 - d / np.minimum(rad[o], .009), 0, 1) ** .6
sand = hue(300, 25) * .5 + hue(130, 26) * .5
h = soft(chip * .55 - pit * .75 + sand * .085, 330); gx, gy = np.clip(np.gradient(h, axis=1) * 2.6, -.5, .5), np.clip(np.gradient(h, axis=0) * 2.6, -.5, .5)
hollow = np.clip(.62 + sand * .10 - pit * .62 + (h - soft(h, 14)) * .55, 0, 1); fleck = np.clip(.5 + hue(210, 27) * .16 + hue(24, 28) * .12, 0, 1)
Image.fromarray((np.stack([.5 - gx, .5 - gy, hollow, fleck], -1) * 255).astype('uint8'), 'RGBA').save('build/grit.png')
