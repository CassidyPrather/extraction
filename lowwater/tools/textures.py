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
