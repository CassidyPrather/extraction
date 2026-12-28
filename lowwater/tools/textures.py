"""Two small tiling textures: four octaves-bands of soft noise, and cobbles."""
import math
import numpy as np
from PIL import Image
from kit import courses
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
# setts: courses of cut blocks 16 cm wide, their tops worn round, 2.56 m square
q = np.random.default_rng(12); y, x = np.mgrid[0:M, 0:M] / M; warp = lambda s, c=9: (lambda a: a / a.std())(np.fft.ifft2(np.fft.fft2(np.random.default_rng(s).normal(size=(M, M))) * np.exp(-(np.hypot(*np.meshgrid(f2, f2)) / c) ** 2)).real)
X, Y = (x + warp(41) * .0022) % 1, (y + warp(42) * .0022) % 1; h, tone = np.zeros((M, M)), np.zeros((M, M))
for a in range(16):
    k = q.integers(11, 14); xs = np.cumsum(np.r_[0, q.uniform(.70, 1.40, k)]); xs = xs / xs[-1]; off = q.random(); v = (Y * 16 - a) % 16; row = v < 1
    for c, d in zip(xs, xs[1:]):
        u = (X - c - off) % 1; m = row & (u < d - c); lean, W, r_ = q.normal(0, .16, 2), np.array([(d - c) * 1.28 - .006, .080 - .007]), q.uniform(.022, .045)
        ax, ay = (u[m] * 2.56 - W[0] - .006), (v[m] * .16 - .080); qx, qy = np.abs(ax) - W[0] + r_, np.abs(ay) - W[1] + r_          # metres in from the edge of a block with rubbed corners
        e = r_ - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0); crown = 1 - np.clip(1 - e / .034, 0, 1) ** 2.2
        h[m] = np.where(e > 0, crown, 0) * q.uniform(.78, .95) * (1 + lean[0] * ax + lean[1] * ay / .5); tone[m] = q.random()
h = np.fft.ifft2(np.fft.fft2(h + .035 * warp(43, 40)) * np.exp(-(np.hypot(*np.meshgrid(f2, f2)) / 170) ** 2)).real
gx, gy = np.clip(np.gradient(h, axis=1) * 6, -.5, .5), np.clip(np.gradient(h, axis=0) * 6, -.5, .5)
Image.fromarray((np.stack([.5 - gx, .5 - gy, np.clip(h, 0, 1), tone], -1) * 255).astype('uint8'), 'RGBA').save('build/sett.png'); y, x = np.mgrid[0:N, 0:N] / N
# coursed stone: uneven rows of uneven blocks, one texture = 4 m square, 2 mm to a pixel. The blocks lie where kit.courses says, as do the modelled ones that stand out of a wall
def masonry(seed=3, rows=9, W=2048):
    from scipy.ndimage import gaussian_filter, zoom
    q = np.random.default_rng(seed + 60); px = 4.0 / W; y, x = np.mgrid[0:W, 0:W] / W; low = lambda i: zoom(gaussian_filter(n[..., i], 14, mode='wrap'), W // N, order=1, mode='grid-wrap', grid_mode=True)
    rough = lambda s, c: (lambda a: a / a.std())(gaussian_filter(np.random.default_rng(s).normal(size=(W, W)), c, mode='wrap'))
    Y, X = (y + (low(0) - .5) * .012) % 1, (x + (low(1) - .5) * .010) % 1; edge, chips, peck, sand = rough(71, 9), rough(72, 22), rough(73, 3.2), rough(74, 1.1)
    H, T = np.zeros((W, W)), np.zeros((W, W)); mortar = .33 + .030 * rough(75, 4) + .016 * sand; H[:] = mortar
    for a, b, stones in courses(np.random.default_rng(seed), rows):
        for c, d, up, t in stones:
            u = (X - c) % 1; m = (Y >= a) & (Y < b) & (u < d - c); w, h_ = (d - c) * 2, (b - a) * 2; ax, ay = (u[m] - (d - c) / 2) * 4, (Y[m] - (a + b) / 2) * 4          # metres from the middle of the block
            r_, bit = q.uniform(.012, .030), q.choice([-1, 1, 0, 0]); qx, qy = np.abs(ax) - w + .0065 + r_, np.abs(ay) - h_ + .0065 + r_; e = r_ - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)
            e = e + .0011 * edge[m] - .016 * np.clip(chips[m] * bit - 1.5, 0, 1.1) * (.6 + .4 * edge[m])                          # an arris is never quite straight, and here and there a piece is off it
            arris = 1 - np.clip(1 - e / q.uniform(.012, .022), 0, 1) ** 2.4; margin = q.uniform(.026, .040); face = np.clip((e - margin) / .010, 0, 1); lean = q.normal(0, .05, 2); k = q.random()
            if k < .45: tool = .050 * face + .030 * face * peck[m]                                    # a drafted margin round a pecked face
            elif k < .75: g = math.radians(q.uniform(35, 60)) * q.choice([-1, 1]); tool = .020 * np.sin((ax * math.cos(g) + ay * math.sin(g)) * 2 * math.pi / .017 + edge[m] * .7) * face * np.clip(.6 + .5 * chips[m], 0, 1.2)          # boasted aslant
            else: tool = .022 * peck[m] + .020 * edge[m] * face                                    # rubbed by what has gone past it
            H[m] = np.where(e > 0, .34 + (.50 + .06 * up) * arris + tool + lean[0] * ax + lean[1] * ay + .010 * sand[m], H[m]); H[m] -= .24 * np.exp(-((e - .001) / .0035) ** 2) + .07 * np.exp(-np.maximum(e, 0) / .022); T[m] = t          # and a dark line where stone meets lime
    g = lambda ax: np.clip((np.roll(H, -1, ax) - np.roll(H, 1, ax)) / (2 * px) * .032, -.5, .5)
    return H, T, g(1), g(0)
h, tone, gx, gy = masonry()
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

# weathered timber, 2.4 m along the grain (x) by 60 cm round (y): long splits that taper out, fibres standing up, two knots the grain bends round
from scipy.ndimage import gaussian_filter, gaussian_filter1d as g1, map_coordinates
q = np.random.default_rng(31); LX, LY = 2.4, .6; y, x = np.mgrid[0:M, 0:M] / M; X, Y = x * LX, y * LY; wrap = lambda a, L: (a + L / 2) % L - L / 2
def slow(s, cx, cy): a = np.fft.ifft2(np.fft.fft2(np.random.default_rng(s).normal(size=(M, M))) * np.exp(-(np.abs(f2)[None] / cx) ** 2 - (np.abs(f2)[:, None] / cy) ** 2)).real; return (a - a.mean()) / a.std()
def fibre(s, along, across): a = g1(g1(np.random.default_rng(s).normal(size=(M, M)), along, axis=1, mode='wrap'), across, axis=0, mode='wrap'); return (a - a.mean()) / a.std()
bendy = slow(32, 3, 3) * .0055; ring = np.zeros((M, M)); eye = np.zeros((M, M))
for kx, ky, kr in ((.62, .17, .020), (1.83, .44, .015)):              # lines of grain pushed aside by a knot
    dx, dy = wrap(X - kx, LX), wrap(Y - ky, LY); near = np.exp(-(dx / (kr * 4.2)) ** 2 - (dy / (kr * 3.4)) ** 2); bendy = bendy - np.sign(dy) * near * kr * .85 * np.minimum(np.abs(dy) / (kr * .35), 1)
    r_ = np.hypot(dx * .62, dy) / kr; eye = np.maximum(eye, np.clip(1.25 - r_, 0, 1)); ring += np.where(r_ < 1.35, np.sin(r_ * 17) * np.clip(1.35 - r_, 0, 1), 0)
H = np.zeros((M, M)); dark = np.zeros((M, M))
for i in range(150):                                          # each split is a lens, opening where the timber dried last
    L = q.uniform(.12, 1.0) ** 1.3 * .95 if i < 46 else q.uniform(.04, .22); w = (q.uniform(.0016, .0050) if i < 46 else q.uniform(.0006, .0014)) * (L / .5) ** .4; cx, cy = q.random() * LX, q.random() * LY; ph = q.uniform(0, 6, 3)
    dx = wrap(X - cx, LX); t = np.clip(1 - (2 * dx / L) ** 2, 0, 1); dy = wrap(Y - cy - .0018 * np.sin(dx * 23 + ph[0]) - .0008 * np.sin(dx * 71 + ph[1]), LY)
    k = np.clip(1 - np.abs(dy) / np.maximum(w * t ** .8 * (1 + .3 * np.sin(dx * 47 + ph[2])), 1e-6), 0, 1) * (t > .001); H = np.minimum(H, -k ** .7 * w * 1.5); dark = np.maximum(dark, k ** .5 * min(1, w / .0014))
fib = fibre(33, 70, 1.1) * .45 + fibre(34, 130, 3.2) * .55 + fibre(35, 36, .7) * .25; plump = fibre(36, 170, 13)
H = H + fib * .00016 + plump * .00055 - np.clip(-fibre(37, 90, 2.0) - 1.2, 0, 1) * .0007
at = [(y * M - bendy / LY * M), x * M]; H, dark, fib = (map_coordinates(a, at, order=1, mode='grid-wrap') for a in (H, dark, fib))
H = H * (1 - eye) + (ring * .0007 + eye * .0015); dark = np.maximum(dark * (1 - eye), eye * .42 + .25 * ring * eye)
gx, gy = np.gradient(H, LX / M, axis=1), np.gradient(H, LY / M, axis=0)
Image.fromarray((np.stack([np.clip(.5 - gx * .5, 0, 1), np.clip(.5 - gy * .32, 0, 1), np.clip(1 - dark * .92, 0, 1), np.clip(.5 + fib * .17, 0, 1)], -1) * 255).astype('uint8'), 'RGBA').save('build/drift.png')

# lake mud that has dried: plates with a crack all round them, their edges curling up, and finer cracks across the big ones. Two and a half metres
LM, rng = 2.4, np.random.default_rng(47); Y, X = np.mgrid[0:M, 0:M] / M
def split(n, jitter, warp):                                   # distance to the nearest crack, in metres, and whose plate it is
    C = (np.stack(np.meshgrid(np.arange(n), np.arange(n), indexing='ij'), -1).reshape(-1, 2) + .5 + rng.uniform(-jitter, jitter, (n * n, 2))) / n; ids = rng.random(n * n)
    x, y = X + warp[0], Y + warp[1]; W = np.concatenate([C + (a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)]); d, i = cKDTree(W).query(np.stack([y, x], -1).reshape(-1, 2), k=3); P = W[i]; q = np.stack([y, x], -1).reshape(-1, 2)
    e = [np.abs(((q - (P[:, 0] + P[:, k]) / 2) * (P[:, k] - P[:, 0])).sum(1) / np.linalg.norm(P[:, k] - P[:, 0], axis=1)) for k in (1, 2)]; return (np.minimum(*e) * LM).reshape(M, M), ids[i[:, 0] % (n * n)].reshape(M, M)
def soft(n, s): a = gaussian_filter(rng.random((M, M)), M / n, mode='wrap'); return (a - a.mean()) / a.std() * s
wob = (soft(26, .0042) + soft(110, .0014), soft(26, .0042) + soft(110, .0014)); big, who = split(8, .42, wob); small, part = split(19, .40, wob); some = np.clip(soft(5, 1.2) + .3, 0, 1)
gap = np.maximum(np.clip(1.25 - big / (.0060 + .0035 * np.clip(soft(9, 1), -1, 1.5)), 0, 1), np.clip(1.2 - small / .0030, 0, 1) * some * .8)
H = .0045 * np.exp(-big / .022) + .0016 * np.exp(-small / .012) * some - .012 * gap + soft(60, .00035) + soft(200, .00016); gx, gy = np.gradient(H, LM / M, axis=1), np.gradient(H, LM / M, axis=0)
Image.fromarray((np.stack([np.clip(.5 - gx * .8, 0, 1), np.clip(.5 - gy * .8, 0, 1), 1 - gap, np.clip(.5 + .34 * (who - .5) + .22 * (part - .5) * some + soft(40, .05), 0, 1)], -1) * 255).astype('uint8'), 'RGBA').save('build/mud.png')

# a bough seen from outside: leaves hanging one over another, each with a rib, dark where one lies in the shade of the next. Two and a half metres, a leaf about a hand long
q = np.random.default_rng(53); L_, C_, T_, H_ = np.zeros((M, M)) + .2, np.zeros((M, M)) + .3, np.zeros((M, M)) + .5, np.zeros((M, M))
for i in range(3600):
    a = q.normal(-math.pi / 2, .85); L, w = q.uniform(26, 44), q.uniform(.40, .56); R = int(L * 1.35); cx, cy = q.integers(0, M, 2); v, u = np.mgrid[-R:R + 1, -R:R + 1]; s, t = (u * math.cos(a) + v * math.sin(a)) / L, (v * math.cos(a) - u * math.sin(a)) / L          # along it, -1 to 1, and across
    t = t + .10 * np.sin(s * 2 + q.normal()); half = w * np.clip(1 - ((s + .18) / 1.18) ** 2, 0, 1) ** .8 * np.where(s < -.18, np.clip(1 - ((s + .18) / .82) ** 2, 0, 1) ** .5, 1) * (s > -1) * (s < 1); e = np.abs(t) / np.maximum(half, 1e-6); on = (e < 1) & (half > 0)
    J, I = (cy + v) % M, (cx + u) % M; L_[J, I] *= 1 - .50 * np.clip(1.25 - np.hypot((s + .05) / 1.05, (t + .10) / (w + .10)), 0, .5) * 2          # what it hangs over is in its shade
    tone = q.random(); J, I = J[on], I[on]; e, s_ = e[on], s[on]; T_[J, I] = tone; H_[J, I] = (.10 * s_ + .16 * e - .10 * e ** 6); L_[J, I] = (.80 + .16 * s_ + .06 * (t[on] > 0)) * np.where(e < .07, .80, 1); C_[J, I] = i
gx, gy = np.gradient(gaussian_filter(H_, .8, mode='wrap'), axis=1), np.gradient(gaussian_filter(H_, .8, mode='wrap'), axis=0); same = gaussian_filter((np.abs(np.gradient(C_, axis=0)) + np.abs(np.gradient(C_, axis=1)) > 0) * 1.0, .7, mode='wrap') < .3
Image.fromarray((np.stack([np.clip(.5 - gx * 11 * same, 0, 1), np.clip(.5 - gy * 11 * same, 0, 1), np.clip(L_, 0, 1), T_], -1) * 255).astype('uint8'), 'RGBA').save('build/leaf.png')

# turf looked down on: blades fallen over one another, dark where they go in, a dead one here and there, clover between. A metre and three quarters, a blade about a hand long
q = np.random.default_rng(61); L_, C_, T_, H_ = np.zeros((M, M)) + .16, np.zeros((M, M)), np.zeros((M, M)) + .3, np.zeros((M, M)); lie = gaussian_filter(np.random.default_rng(62).normal(size=(M, M)), M / 9, mode='wrap'); lie = lie / lie.std(); thin_ = gaussian_filter(np.random.default_rng(63).normal(size=(M, M)), M / 14, mode='wrap'); thin_ = thin_ / thin_.std()
for i in range(15000):
    f = i / 15000; cx, cy = q.integers(0, M, 2)
    if q.random() < .30 * np.clip(thin_[cy, cx], 0, 1.6): continue          # and thinner in places, where the ground is seen
    if q.random() < .018:                                      # a clover: three leaves about a stalk
        a0 = q.random() * 6.28; r0 = q.uniform(5.5, 8.5)
        for j in range(3):
            a = a0 + j * 2.094; R = int(r0 * 1.3); v, u = np.mgrid[-R:R + 1, -R:R + 1]; d_ = np.hypot(u, v * 1.0) / r0; on = d_ < 1; J, I = int(cy + math.sin(a) * r0 * .95) + v, int(cx + math.cos(a) * r0 * .95) + u; J, I = J % M, I % M
            L_[J, I] *= 1 - .4 * (d_ < 1.25) * ~on; w_ = np.abs(d_ - .62) < .11; J, I = J[on], I[on]; L_[J, I] = np.where(w_[on], .66, .50 + .10 * d_[on]); T_[J, I] = .06; H_[J, I] = .5 + .05 * (1 - d_[on] ** 2); C_[J, I] = i * 4 + j
        continue
    a = lie[cy, cx] * .9 + q.normal(0, .62); L = q.uniform(40, 86) * (.7 + .3 * f); w = q.uniform(1.7, 3.1); bend = q.normal(0, .30); n = int(L * 1.2); s = np.linspace(0, 1, n); th = a + bend * s * 2; px, py = cx + np.cumsum(np.cos(th)) * L / n, cy + np.cumsum(np.sin(th)) * L / n; nx, ny = -np.sin(th), np.cos(th)
    tone = q.random(); ht = .25 + .75 * f
    for off in np.arange(-w - 1.6, w + 1.61, .55):
        half = w * (1 - s ** 2.2) ** .8 + .25; J, I = np.round(py + ny * off).astype(int) % M, np.round(px + nx * off).astype(int) % M; on = np.abs(off) <= half; e = np.clip(off / half, -1, 1); sh = ~on & (np.abs(off) < half + 1.6) & (s > .10)
        L_[J[sh], I[sh]] = np.minimum(L_[J[sh], I[sh]], L_[J[sh], I[sh]] * .90); J, I, s_, e_ = J[on], I[on], s[on], e[on]
        L_[J, I] = (.22 + .60 * s_ ** .55 * ht + .14 * f) * (1.0 + .13 * e_) * np.where(np.abs(e_) < .16, .86, 1); T_[J, I] = tone; H_[J, I] = .3 * f + .12 * s_ + .10 * (1 - e_ ** 2); C_[J, I] = i * 4 + 3
H_ = gaussian_filter(H_, .7, mode='wrap'); L_ = gaussian_filter(L_, .45, mode='wrap'); gx, gy = np.gradient(H_, axis=1), np.gradient(H_, axis=0)
Image.fromarray((np.stack([np.clip(.5 - gx * 2.4, 0, 1), np.clip(.5 - gy * 2.4, 0, 1), np.clip(L_, 0, 1), T_], -1) * 255).astype('uint8'), 'RGBA').save('build/turf.png')
