"""python3 tools/clouds.py      A sky full of clouds, seen from below: build/clouds.png, tiling.
Red: how much cloud, to be cut off at a height that says how cloudy it is. Green: how much of an edge it has there on the sun's side.
A painted cloud has one hard edge, the lit one, and one lost edge: so the heaps are made first, and then drawn out, away from the sun, each into its own tail."""
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter, grey_opening, zoom

N = 2048; SUN = np.array([-.59, .81])          # along the wind, and across it, as shaders/sky.gdshaderinc lays it out
f = np.fft.fftfreq(N) * N; FX, FY = np.meshgrid(f, f)


def flat(a): return a.argsort(None, kind='stable').argsort().reshape(a.shape) / a.size


def field(seed, along, across, fall, top=400):
    """Clouds of noise so many to the tile along and across, and finer ones on them, each `fall` weaker than the last."""
    r = np.hypot(FX / along, FY / across); w = np.where(r > 0, np.maximum(r, 1) ** -fall * np.exp(-(np.minimum(r, 1) - 1) ** 2 * 6), 0) * np.exp(-(np.hypot(FX, FY) / top) ** 2)
    a = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).normal(size=(N, N))) * w).real; return a / a.std()


def bent(a, dx, dy):
    y, x = np.mgrid[0:N, 0:N].astype(np.float32); return map_coordinates(a, [y + dy, x + dx], order=1, mode='grid-wrap')


wx, wy = field(1, 3, 4, 1.6, 60) * 46, field(2, 3, 4, 1.6, 60) * 30
heap = bent(field(3, 4.5, 11, 1.65, 300), wx, wy); puff = 1 - np.abs(bent(field(4, 13, 21, 1.75, 300), wx * .6, wy * .6)) * 1.1; long = np.clip(field(6, 5, 7, 2.5, 60) * .4 + .45, 0, 1); where = field(5, 1.6, 2.4, 3)          # masses, the knobs on them, and whole parts of the sky with less
a = flat(heap + .42 * puff + .75 * where)
tail = a.copy(); step = 1.5
for k in range(1, 81): tail = np.maximum(tail, np.roll(a, (-int(round(SUN[1] * k * step)), -int(round(SUN[0] * k * step))), (0, 1)) - (k * step) * (.0095 - .0068 * long))          # on the far side from the sun it thins out slowly, one more than the other
y, x = np.mgrid[-6:7, -6:7]; whole = zoom(grey_opening(tail[::4, ::4], footprint=np.hypot(x, y) < 6.5, mode='wrap'), 4, order=1, mode='grid-wrap', grid_mode=True); tail = np.where(tail > whole, whole + (tail - whole) * .3, tail)          # no crumbs
tail = gaussian_filter(tail, 2.6, mode='wrap'); near = lambda d: np.roll(tail, (-int(round(SUN[1] * d)), -int(round(SUN[0] * d))), (0, 1))
edge = np.clip((tail - np.minimum(near(16), near(34))) / .10, 0, 1); edge = gaussian_filter(edge, 2.0, mode='wrap')
n = .5 + (flat(tail) - .5) * .9
Image.fromarray((np.stack([n, edge, n * 0, n * 0 + 1], -1) * 255 + .5).astype('uint8'), "RGBA").save('build/clouds.png')
