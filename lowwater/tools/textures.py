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
g = 12; pts = []
for j in range(g):
    for i in range(g): pts.append(((i + .5 * (j % 2) + .5 + r.uniform(-.2, .2)) / g, (j + .5 + r.uniform(-.17, .17)) / g))
pts = np.array(pts); y, x = np.mgrid[0:N, 0:N] / N
d = np.stack([np.hypot((x - a + .5) % 1 - .5, ((y - b + .5) % 1 - .5) * 1.12) for a, b in pts])
o = np.argsort(d, 0); d1, d2 = np.take_along_axis(d, o[:1], 0)[0], np.take_along_axis(d, o[1:2], 0)[0]
e = np.clip((d2 - d1) * g * 1.9, 0, 1); h = 1 - (1 - e) ** 2.6; h += .10 * n[..., 1]
h = np.fft.ifft2(np.fft.fft2(h) * np.exp(-(F / 90) ** 2)).real
gx, gy = np.gradient(h, axis=1) * 9, np.gradient(h, axis=0) * 9
tone = r.random(len(pts))[o[0]]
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
