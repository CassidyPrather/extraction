"""Stone picked off the fields and laid without mortar: the faces of the walls stone by stone, what has rolled off them, and what is left of a barn."""
import math
import numpy as np
from kit import *
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

HUES = np.array([rgb(c) for c in ('#91866d', '#857c6c', '#9c8f72', '#7d7768', '#a09579', '#8c7b63')])


def lumps(m, C, X, Y, Z, size, color, rng, rough=.16, blunt=.32):
    """Rough blocks, all at once: C (n,3) their middles, X Y Z (n,3) which way each lies, size (n,3). Eight corners each, none where a mason would have put it."""
    n = len(C)
    if not n: return
    q = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float); k = q[None] * (1 + rng.uniform(-rough * 1.6, rough * .5, (n, 8, 3))) * size[:, None] / 2
    V = C[:, None] + k[..., :1] * X[:, None] + k[..., 1:2] * Y[:, None] + k[..., 2:] * Z[:, None]; F = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    P = V[:, T]; f = norm(np.cross(P[:, :, 1] - P[:, :, 0], P[:, :, 2] - P[:, :, 0])); f = f * np.sign((f * (P.mean(2) - C[:, None])).sum(2, keepdims=True) + 1e-9); N = norm(f[:, :, None] * (1 - blunt) + norm(P - C[:, None, None]) * blunt)
    w = rng.uniform(.84, 1.12, (n, 8))[:, T] * np.interp(q[T][..., 1], [-1, 1], [.80, 1.06])          # paler where the light and the rain get at them
    m.tris(P.reshape(-1, 3, 3), N.reshape(-1, 3, 3), '#91866d', STONE, solid=False); m.C[-1] = (color[:, None, None] * w[..., None]).reshape(-1, 3, 3)


def tones(rng, n, dark=1.0):
    c = HUES[rng.integers(0, len(HUES), n)] * rng.uniform(.70, 1.12, (n, 1)) * dark; l = rng.random(n) < .12; c[l] = c[l] * .45 + rgb('#a8a878') * .55 * rng.uniform(.8, 1, (l.sum(), 1)); return c          # and lichen on one in eight


def face(m, L, at, top, rng, big=1.0, miss=.03):
    """One face of a wall: courses that never quite keep level, long stones and short, each standing out as far as it happened to. at(s, u) -> point and which way it faces, top(s) -> how high it is there."""
    S = []; u = -.12; hi = float(np.max(top(np.linspace(0, L, 60)))); f = .30
    while u < hi:
        h = f * rng.uniform(.62, 1.15) * big; f = max(.15, f * .90); s = -rng.uniform(0, .3)
        while s < L:
            w = rng.uniform(.15, .40) * rng.choice([1, 1, 1.45]) * big; a, b = max(s, 0), min(s + w, L)
            if b - a > .07 and u + h * .6 < min(float(top(a)), float(top(b))) + .03 and rng.random() > miss: S.append((a, b, u, u + h))
            s += w
        u += h
    if not S: return
    S = np.array(S); n = len(S); wave = lambda s: (noise(np.stack([s * .9, s * 0 + 3.3, s * 0 + big], -1)) - .5) * .16; a, b, y0, y1 = S.T; g = -.007; j = lambda e: rng.uniform(-e, e, n)
    Q = [(a + g + j(.020), y0 + g + wave(a) + j(.020)), (b - g + j(.020), y0 + g + wave(b) + j(.020)), (b - g + j(.018), y1 - g + wave(b) + j(.018)), (a + g + j(.018), y1 - g + wave(a) + j(.018))]; mid = sum(q[0] for q in Q) / 4, sum(q[1] for q in Q) / 4
    proud = rng.uniform(.020, .055, n); in_ = np.minimum(.024, .20 * np.minimum(b - a, y1 - y0)); D = np.hypot(*(np.array(Q[0]) - np.array(mid)))
    back, front = [], []
    for s, u in Q: P, N = at(s, u); back.append(P - N * .03); k = 1 - in_ / D * 1.5; P, N = at(mid[0] + (s - mid[0]) * k, mid[1] + (u - mid[1]) * k); front.append(P + N * (proud + j(.010))[:, None])
    N = at(*mid)[1]; N = norm(N + rng.normal(0, .10, (n, 3))); B, F = np.stack(back, 1), np.stack(front, 1); T, M = [F[:, [0, 1, 2]], F[:, [0, 2, 3]]], [np.repeat(N[:, None], 3, 1)] * 2
    for i in range(4):
        k = (i + 1) % 4; e = norm((B[:, i] + B[:, k]) / 2 - B.mean(1)); nb, nf = norm(e + N * .5), norm(e * .5 + N); T += [np.stack([B[:, i], B[:, k], F[:, k]], 1), np.stack([B[:, i], F[:, k], F[:, i]], 1)]; M += [np.stack([nb, nb, nf], 1), np.stack([nb, nf, nf], 1)]
    T, M = np.stack(T, 1), np.stack(M, 1); c = tones(rng, n) * np.interp(y0, [0, .5], [.80, 1])[:, None]; w = np.r_[1.0, 1.0, np.full(8, .82)]
    m.tris(T.reshape(-1, 3, 3), M.reshape(-1, 3, 3), '#91866d', STONE, solid=False); m.C[-1] = np.repeat((c[:, None] * w[None, :, None]).reshape(-1, 3)[:, None], 3, 1)


def fallen(m, X, Z, lies, rng, size=(.12, .34), heap=None):
    """Stones that have come down: at X, Z, each bedded in what it fell on. heap: how high each lies above that."""
    n = len(X); a = rng.random(n) * 6.28318; e = np.stack([rng.uniform(*size, n), rng.uniform(*size, n) * .72, rng.uniform(*size, n)], 1); y = np.array([float(lies(x, z)) for x, z in zip(X, Z)]) + e[:, 1] * .28 + (0 if heap is None else heap)
    Y = norm(np.stack([rng.normal(0, .28, n), np.ones(n), rng.normal(0, .28, n)], 1)); X_ = norm(np.cross(Y, np.stack([np.cos(a), a * 0, np.sin(a)], 1))); lumps(m, np.stack([X, y, Z], 1), X_, Y, np.cross(X_, Y), e, tones(rng, n), rng)


def quoins(m, x, z, y, h, e0, e1, rng):
    """The squared stones up a corner, long ways about: e0, e1 (x, z) run back along either wall."""
    u = 0; k = 0; C, X, Y, Z, S = [], [], [], [], []; e0, e1 = (np.array([e[0], 0, e[1]]) for e in (e0, e1))
    while u < h:
        t = rng.uniform(.24, .34); a, b = (.72, .40) if k % 2 else (.40, .72); a, b = a * rng.uniform(.9, 1.1), b * rng.uniform(.9, 1.1); C.append(np.array([x, y + u + t / 2, z]) + e0 * (a / 2 - .05) + e1 * (b / 2 - .05)); X.append(e0); Y.append((0, 1, 0)); Z.append(e1); S.append((a, t - .015, b)); u += t; k += 1
    n = len(C); lumps(m, np.array(C), np.array(X), np.array(Y, float), np.array(Z), np.array(S), HUES[2] * rng.uniform(.95, 1.25, (n, 1)), rng, .05, .22)


def reeds(m, lies, rng):
    """In the shallows along the home shore, where it's quiet: stems in beds, each with a leaf or two, and last summer's plumes gone silver-brown."""
    x = rng.uniform(-93, 93, 60000); z = rng.uniform(-104, -58, 60000); x, z = x[np.abs(x) > 12.5], z[np.abs(x) > 12.5]; y = lies(x, z); bed = fbm(np.stack([x * .085, x * 0 + 5, z * .05], -1), 2); k = (y > -.62) & (y < .16) & (bed + rng.normal(0, .02, len(x)) > .56 + .10 * np.abs(y + .2)); x, y, z = (v[k][:2600] for v in (x, y, z)); n = len(x)
    if not n: return
    lean = rng.normal(0, .10, (n, 2)) + (.10, .05); H = rng.uniform(1.15, 2.05, n); a = rng.random(n) * 6.28; w = np.stack([np.cos(a), a * 0, np.sin(a)], 1) * .0065; B = np.stack([x, y - .05, z], 1); up = lambda t: B + np.stack([lean[:, 0] * H * t ** 2, H * t, lean[:, 1] * H * t ** 2], 1)
    base = (rgb('#a08a4c') + (rgb('#7d8a48') - rgb('#a08a4c')) * rng.random(n)[:, None]) * rng.uniform(.75, 1.1, (n, 1)); T, C = [], []
    def strip(p, q, wp, wq, c, d): T.extend([np.stack([p - wp, p + wp, q + wq], 1), np.stack([p - wp, q + wq, q - wq], 1)]); C.extend([np.stack([c, c, d], 1), np.stack([c, d, d], 1)])
    strip(up(0), up(.55), w * 1.2, w, base * .55, base); strip(up(.55), up(1), w, w * .6, base, base * 1.1)
    for i in range(2):                                        # a leaf bends out and over
        t = rng.uniform(.25, .75, n)[:, None]; g = rng.random(n) * 6.28; o = np.stack([np.cos(g), g * 0, np.sin(g)], 1); L = rng.uniform(.35, .65, n)[:, None]; s = np.stack([-np.sin(g), g * 0, np.cos(g)], 1) * .013; p = up(t[:, 0]); q = p + o * L * .45 + (0, .5, 0) * L; e = p + o * L + (0, .38, 0) * L
        strip(p, q, s * .5, s, base * .8, base); T.append(np.stack([q - s, q + s, e], 1)); C.append(np.stack([base, base, base * 1.15], 1))
    k = rng.random(n) < .45; p, q, e = (v[k] for v in (up(.96), up(1.09), up(1.19))); s = np.stack([-np.sin(a), a * 0, np.cos(a)], 1)[k] * .030; c = np.broadcast_to(rgb('#8b7358'), p.shape) * rng.uniform(.8, 1.3, (len(p), 1)); q = q + (.03, 0, .02)
    T += [np.stack([p, q + s, e + (.07, -.03, .04)], 1), np.stack([p, e + (.07, -.03, .04), q - s], 1)]; C += [np.stack([c * .8, c, c * 1.2], 1), np.stack([c * .8, c * 1.2, c], 1)]
    T, C = np.concatenate(T), np.concatenate(C); T, C = np.concatenate([T, T[:, ::-1]]), np.concatenate([C, C[:, ::-1]]); f = norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])); m.tris(T, np.repeat(norm(f * .8 + (0, .55, 0) * np.sign(f[:, 1:2] + 1e-9) * (np.abs(f[:, 1:2]) > .5) + (0, .2, 0))[:, None], 3, 1), '#a08a4c', WEED, solid=False); m.C[-1] = C; print('reeds', n)


def post(m, x, z, lies, along, h=1.55, hung=True):
    """A gatepost: one long stone split off the hill and stood on end, no two sides alike, out of true by now; the two iron pins the gate hung on have wept down its face."""
    rng = np.random.default_rng(int(abs(x * 97 + z * 31)) + 3); w, d = rng.uniform(.17, .21), rng.uniform(.13, .17); seed = rng.uniform(0, 90); chop = rng.uniform(-.16, .16, 2); foot = min(float(lies(x + a, z + b)) for a in (-.2, .2) for b in (-.2, .2))
    def f(u, v):
        a = (1 - u) * 6.28318; c, s = np.cos(a), np.sin(a); sq = 1 / (np.abs(c) ** 5 + np.abs(s) ** 5) ** .2; r = np.where(v > .93, np.clip((1 - v) / .07, 0, 1) ** .5, 1) * (1.12 - .16 * np.minimum(v, .93)); y = np.minimum(v / .93, 1) * h + np.clip(v - .93, 0, 1) * .6 - .35 * (1 - np.minimum(v / .2, 1)); p = np.stack([c * sq * w * r, y, s * sq * d * r], -1)
        p[..., 1] += (chop[0] * p[..., 0] / w + chop[1] * p[..., 2] / d) * .5 * smooth(.6, .93, v); return p + (fbm(p * (4, 2.2, 4) + seed, 3) - .5)[..., None] * (.11, 0, .11)
    def col(V): t = smooth(.45, .0, V[..., 1] + .3 * (noise(V * 4 + seed) - .5))[..., None]; moss = (smooth(.55, .66, fbm(V * 3 + seed + 9, 3)) * smooth(h * .4, h, V[..., 1]) * .6)[..., None]; c = rgb('#90856f') * (.74 + .42 * fbm(V * 5 + seed, 3))[..., None]; return c * (1 - moss) + rgb('#8a8c58') * moss - c * t * .38
    with m.at((x, foot, z), yaw=math.degrees(math.atan2(-along[1], along[0])) + rng.normal(0, 5), pitch=rng.normal(0, 2.6), roll=rng.normal(0, 2.6)):
        m.grid(f, 14, 10, col, STONE, solid=True)
        if hung:
            for y in (h * .30, h * .76): m.tube([(-w * .8, y, .02), (-w - .075, y, .02), (-w - .085, y + .012, .02), (-w - .085, y + .10, .02)], .012, '#5a3a28', METAL, 6, solid=False)
